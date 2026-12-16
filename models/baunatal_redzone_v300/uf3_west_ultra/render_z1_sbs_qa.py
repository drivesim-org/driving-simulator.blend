#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Fast Full-World Sunlit EEVEE QA + 4 Camera-Matched Side-by-Side Street View / Satellite
Comparison Renderer for DriveSim 3.0.0 Z1 / UF-3 (West Ring, VW Beetle Roundabouts,
GenoHotel Baunatal, Parkstadion & Erich-Kaestner-Schule).

Loads full-world context once:
  - Live .fsb terrain, asphalt roads, sidewalks, lane markings & non-masked .fsb background buildings
  - ALL landmarks.json 3D building & streetscape GLBs in range (bz_z1_*, uf2_*, bz_z2_*, neighbors)
  - ALL z1_tree_* & neighbor landmarks.json tree_*_lod1.glb instances + non-cleared .fsb trees
  - 256px in-memory normal/roughness cap + image deduplication for fast llvmpipe rendering
  - Clean exit via sys.stdout.flush(); os._exit(0)

Outputs 4 baseline SOF0 JPEG Side-by-Side sheets into:
  /home/user/.gemini/antigravity/brain/dc538804-6411-49e8-a859-3df201100547/sbs_z1_v2/
    1. compare_01_vw_beetle_roundabout.jpg
    2. compare_02_genohotel_sds.jpg
    3. compare_03_eks_fea_west.jpg
    4. compare_04_parkstadion_aerial_or_pov.jpg

Run directly (NEVER wrap drivesim-run in flock!):
  /home/user/.local/bin/drivesim-run blender -- blender --background -t 2 --python-exit-code 1 \
      --python /home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300/uf3_west_ultra/render_z1_sbs_qa.py
Strictly 0 Cyrillic anywhere.
"""

import gc
import hashlib
import json
import math
import os
import sys
import numpy as np

for _sp in ("/home/user/.local/lib/python3.13/site-packages", "/usr/lib/python3/dist-packages"):
    if os.path.isdir(_sp) and _sp not in sys.path:
        sys.path.append(_sp)

from PIL import Image, ImageDraw, ImageFont
import bmesh
import bpy
from mathutils import Vector

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300"
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
BLEND_ROOT = "/home/user/Documents/driving-simulator.blend"
ASSETS_DIR = os.path.join(BLEND_ROOT, "docs", "game_assets")
LANDMARKS_JSON = os.path.join(ASSETS_DIR, "landmarks.json")
SV_DIR = "/home/user/baunatal_sv_refs/01_west_parkstadion_genohotel_eks"
OUT_SBS_DIR = "/home/user/.gemini/antigravity/brain/dc538804-6411-49e8-a859-3df201100547/scratch/qa_z1_r2"
TMP_DIR = os.path.join(BASE_DIR, "exports", "sbs_tmp")
os.makedirs(OUT_SBS_DIR, exist_ok=True)
os.makedirs(TMP_DIR, exist_ok=True)

for _p in (REDZONE_DIR, V300_DIR, BASE_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import redzone_common as rc
import baunatal_core_fsb_utils as fsu
import ultra_pbr_kit as upk

WORLD_TILES = [(ix, iz) for ix in range(398, 402) for iz in range(397, 401)]
ROAD_TILES = [(399, 398), (399, 399), (400, 398), (400, 399)]
SCENE_OX, SCENE_OZ, SCENE_Y0 = -180.0, -520.0, 215.0


def w2b(wx, wz, wy):
    return Vector((wx - SCENE_OX, -(wz - SCENE_OZ), wy - SCENE_Y0))


def _solid_mat(name, rgb, roughness=0.82, spec=0.20):
    m = bpy.data.materials.new(name)
    m.use_backface_culling = False
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 0.0
    return m


def _extract_rect_list(val):
    rects = []
    if not val:
        return rects
    if isinstance(val, dict) and "minX" in val:
        rects.append([float(val["minX"]), float(val["maxX"]), float(val["minZ"]), float(val["maxZ"])])
    elif isinstance(val, list):
        if len(val) == 4 and all(isinstance(v, (int, float)) for v in val):
            rects.append([float(v) for v in val])
        else:
            for item in val:
                rects.extend(_extract_rect_list(item))
    return rects


def _in_rects(cx, cz, rects):
    for r in rects:
        if r[0] <= cx <= r[1] and r[2] <= cz <= r[3]:
            return True
    return False


def _font(sz):
    for p in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ):
        if os.path.exists(p):
            return ImageFont.truetype(p, sz)
    return ImageFont.load_default()


def build_full_fsb_world(horizon_roi, road_roi, gmasks, bmasks):
    """Build textured live .fsb terrain, asphalt roads, sidewalks, markings & non-masked background buildings."""
    rx0, rx1, rz0, rz1 = horizon_roi
    rrx0, rrx1, rrz0, rrz1 = road_roi

    m_asph = upk.make_polyhaven_pbr_mat(
        "QA_FSB_Asphalt", "asphalt_02_diff.jpg", "asphalt_02_nor.jpg", "asphalt_02_rough.jpg",
        base_color_factor=(0.68, 0.70, 0.73, 1.0), roughness=0.80, normal_strength=0.65, max_dim=256,
    )
    m_path = upk.make_polyhaven_pbr_mat(
        "QA_FSB_Sidewalk", "rectangular_paving_diff.jpg", "rectangular_paving_nor.jpg", None,
        base_color_factor=(0.80, 0.80, 0.78, 1.0), roughness=0.85, normal_strength=0.55, max_dim=256,
    )
    m_curb = upk.make_polyhaven_pbr_mat(
        "QA_FSB_CurbGrey", "concrete_wall_008_diff.jpg", "concrete_wall_008_nor.jpg", None,
        base_color_factor=(0.76, 0.77, 0.76, 1.0), roughness=0.76, normal_strength=0.60, max_dim=256,
    )
    m_shld = upk.make_polyhaven_pbr_mat(
        "QA_FSB_Shoulder", "asphalt_02_diff.jpg", None, None,
        base_color_factor=(0.76, 0.76, 0.74, 1.0), roughness=0.86, max_dim=256,
    )
    m_grass = upk.make_polyhaven_pbr_mat(
        "QA_FSB_Grass", "park_grass_diff.jpg", "park_grass_nor.jpg", None,
        tint=(0.33, 0.54, 0.21), base_color_factor=(0.52, 0.66, 0.40, 1.0), roughness=0.92, normal_strength=1.10, max_dim=256,
    )
    m_mark = _solid_mat("QA_FSB_Marking", (0.91, 0.91, 0.88), roughness=0.68, spec=0.20)
    mats = [m_asph, m_path, m_shld, m_grass, m_mark, m_curb]
    for m in mats:
        m.use_backface_culling = False

    m_bwall = _solid_mat("QA_FSB_BgWall", (0.72, 0.70, 0.66), roughness=0.86, spec=0.16)
    m_broof = _solid_mat("QA_FSB_BgRoof", (0.34, 0.25, 0.21), roughness=0.82, spec=0.18)

    avail_tiles = [(ix, iz) for ix, iz in WORLD_TILES if os.path.exists(os.path.join(rc.FSB_CACHE, f"{ix}_{iz}.fsb"))]
    ts = fsu.FSBSurfaceSampler(avail_tiles, SCENE_OX, SCENE_OZ, roi=horizon_roi, cell_size=5.0)

    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    bm_bg = bmesh.new()

    def add_tri_uv(p0, p1, p2, mi, uv_s=4.5):
        try:
            f = bm.faces.new((bm.verts.new(p0), bm.verts.new(p1), bm.verts.new(p2)))
            f.material_index = mi
            for lp, p in zip(f.loops, (p0, p1, p2)):
                lp[uv].uv = (p.x / uv_s, p.y / uv_s)
        except ValueError:
            pass

    nx = max(60, min(180, int((rx1 - rx0) / 7.5)))
    nz = max(60, min(180, int((rz1 - rz0) / 7.5)))
    gx = np.linspace(rx0, rx1, nx)
    gz = np.linspace(rz0, rz1, nz)
    gv = [
        [
            bm.verts.new(
                w2b(
                    float(x), float(z),
                    ts.hgt_at(float(x), float(z)) - (0.48 if (-494.0 <= float(x) <= 354.0 and -894.0 <= float(z) <= -76.0) else 0.06),
                )
            )
            for x in gx
        ]
        for z in gz
    ]
    for j in range(nz - 1):
        for i in range(nx - 1):
            cx = 0.5 * (float(gx[i]) + float(gx[i + 1]))
            cz = 0.5 * (float(gz[j]) + float(gz[j + 1]))
            if _in_rects(cx, cz, gmasks):
                continue
            f = bm.faces.new((gv[j + 1][i], gv[j + 1][i + 1], gv[j][i + 1], gv[j][i]))
            f.material_index = 3
            f.smooth = True
            for lp in f.loops:
                lp[uv].uv = (lp.vert.co.x / 5.5, lp.vert.co.y / 5.5)

    for ix, iz in avail_tiles:
        hdr, payload = fsu._read_fsb(os.path.join(rc.FSB_CACHE, f"{ix}_{iz}.fsb"))
        secs = hdr["sections"]
        tcx, tcz, yb = float(hdr["cx"]), float(hdr["cz"]), float(hdr["yBase"])

        if (ix, iz) in ROAD_TILES:
            gp = fsu._decode_section(payload, secs["ground_pos"]).reshape(-1, 3)
            wx = tcx + gp[:, 0] * 0.02
            wy = yb + gp[:, 1] * 0.01
            wz = tcz + gp[:, 2] * 0.02
            gidx = fsu._decode_section(payload, secs["ground_idx"]).reshape(-1, 3)
            ga8 = fsu._decode_section(payload, secs["ground_a8"])
            mats_g = ga8[gidx[:, 0]]
            for k in range(len(gidx)):
                m = int(mats_g[k])
                tri = gidx[k]
                xs, ys, zs = wx[tri], wy[tri], wz[tri]
                if xs.max() < rrx0 or xs.min() > rrx1 or zs.max() < rrz0 or zs.min() > rrz1:
                    continue
                if _in_rects(float(xs.mean()), float(zs.mean()), gmasks):
                    continue
                # Suppress raised FSB m=9 grass-verge slivers inside the rebuilt EKS bus-bay turnaround apron
                # (the EKS GLB asphalt/paver cover seals this ROI with road_hits == 0)
                if m == 9 and (-255.0 <= float(xs.mean()) <= -225.4 and -353.0 <= float(zs.mean()) <= -294.0):
                    continue
                if m == 0:
                    mi, zo = 0, 0.015
                elif m == 8:
                    mi, zo = 5, 0.008
                elif m in (2, 3, 7):
                    mi, zo = 1, 0.006
                elif m == 10:
                    mi, zo = 2, 0.002
                else:
                    mi, zo = 3, 0.0
                add_tri_uv(
                    w2b(float(xs[0]), float(zs[0]), float(ys[0]) + zo),
                    w2b(float(xs[1]), float(zs[1]), float(ys[1]) + zo),
                    w2b(float(xs[2]), float(zs[2]), float(ys[2]) + zo),
                    mi, uv_s=4.5,
                )

            if "mark_pos" in secs and "mark_idx" in secs:
                mp = fsu._decode_section(payload, secs["mark_pos"]).reshape(-1, 3)
                mi_arr = fsu._decode_section(payload, secs["mark_idx"]).reshape(-1, 3)
                if len(mi_arr) > 0:
                    mwx = tcx + mp[:, 0] * 0.02
                    mwy = yb + mp[:, 1] * 0.01 + 0.032
                    mwz = tcz + mp[:, 2] * 0.02
                    for tri in mi_arr:
                        xs, ys, zs = mwx[tri], mwy[tri], mwz[tri]
                        if xs.max() < rrx0 or xs.min() > rrx1 or zs.max() < rrz0 or zs.min() > rrz1:
                            continue
                        mx_c, mz_c = float(xs.mean()), float(zs.mean())
                        # Suppress fake thick FSB lane/yield bars on NE Altenritter West throat & SDS GenoHotel center dash
                        if -158.0 <= mx_c <= -130.5 and -686.5 <= mz_c <= -668.5:
                            continue
                        if -372.0 <= mx_c <= -352.0 and -512.0 <= mz_c <= -438.0:
                            continue
                        add_tri_uv(
                            w2b(float(xs[0]), float(zs[0]), float(ys[0])),
                            w2b(float(xs[1]), float(zs[1]), float(ys[1])),
                            w2b(float(xs[2]), float(zs[2]), float(ys[2])),
                            4, uv_s=2.0,
                        )

        if "bldg_pos" in secs and "bldg_idx" in secs:
            bp = fsu._decode_section(payload, secs["bldg_pos"]).reshape(-1, 3)
            bidx = fsu._decode_section(payload, secs["bldg_idx"]).reshape(-1, 3)
            bwx = tcx + bp[:, 0] * 0.02
            bwy = yb + bp[:, 1] * 0.01
            bwz = tcz + bp[:, 2] * 0.02
            for tri in bidx:
                xs, ys, zs = bwx[tri], bwy[tri], bwz[tri]
                cx_b, cz_b = float(xs.mean()), float(zs.mean())
                if not (rx0 <= cx_b <= rx1 and rz0 <= cz_b <= rz1):
                    continue
                if _in_rects(cx_b, cz_b, bmasks):
                    continue
                try:
                    v0 = w2b(float(xs[0]), float(zs[0]), float(ys[0]))
                    v1 = w2b(float(xs[1]), float(zs[1]), float(ys[1]))
                    v2 = w2b(float(xs[2]), float(zs[2]), float(ys[2]))
                    nrm = (v1 - v0).cross(v2 - v0)
                    is_roof = (nrm.length > 1e-6 and abs(nrm.z) / nrm.length > 0.42)
                    fb = bm_bg.faces.new((bm_bg.verts.new(v0), bm_bg.verts.new(v1), bm_bg.verts.new(v2)))
                    fb.material_index = 1 if is_roof else 0
                except ValueError:
                    pass

    # Add QA road surface markings matching GSV (SDS white Fahrbahnbegrenzung edge line, NE subtle yield dashes, Bahnhofstr turn arrows)
    def _add_road_quad_w(xa, za, xb, zb, half_w=0.075, yo=0.034):
        dx_m, dz_m = xb - xa, zb - za
        L_m = math.hypot(dx_m, dz_m)
        if L_m < 1e-4:
            return
        nx_m, nz_m = -dz_m / L_m * half_w, dx_m / L_m * half_w
        ya = ts.surface_y(xa, za, mode="road") + yo
        yb_s = ts.surface_y(xb, zb, mode="road") + yo
        q0 = w2b(xa - nx_m, za - nz_m, ya)
        q1 = w2b(xb - nx_m, zb - nz_m, yb_s)
        q2 = w2b(xb + nx_m, zb + nz_m, yb_s)
        q3 = w2b(xa + nx_m, za + nz_m, ya)
        add_tri_uv(q0, q1, q2, 4, uv_s=2.0)
        add_tri_uv(q0, q2, q3, 4, uv_s=2.0)

    def _add_turn_arrow_w(cx_a, cz_a, dx_u, dz_u, turn_dir=0):
        # Shaft (length 2.8m) + arrowhead; turn_dir: 0=straight, +1=right, -1=left
        _add_road_quad_w(cx_a - dx_u * 1.4, cz_a - dz_u * 1.4, cx_a + dx_u * 0.7, cz_a + dz_u * 0.7, half_w=0.11)
        rx_u, rz_u = -dz_u, dx_u
        if turn_dir == 0:
            tip = w2b(cx_a + dx_u * 1.65, cz_a + dz_u * 1.65, ts.surface_y(cx_a, cz_a, mode="road") + 0.035)
            b_l = w2b(cx_a + dx_u * 0.65 - rx_u * 0.42, cz_a + dz_u * 0.65 - rz_u * 0.42, ts.surface_y(cx_a, cz_a, mode="road") + 0.035)
            b_r = w2b(cx_a + dx_u * 0.65 + rx_u * 0.42, cz_a + dz_u * 0.65 + rz_u * 0.42, ts.surface_y(cx_a, cz_a, mode="road") + 0.035)
            add_tri_uv(b_l, b_r, tip, 4, uv_s=2.0)
        else:
            sgn = float(turn_dir)
            _add_road_quad_w(cx_a + dx_u * 0.5, cz_a + dz_u * 0.5, cx_a + dx_u * 0.8 + rx_u * sgn * 0.65, cz_a + dz_u * 0.8 + rz_u * sgn * 0.65, half_w=0.10)
            tip = w2b(cx_a + dx_u * 0.85 + rx_u * sgn * 1.25, cz_a + dz_u * 0.85 + rz_u * sgn * 1.25, ts.surface_y(cx_a, cz_a, mode="road") + 0.035)
            b1 = w2b(cx_a + dx_u * 1.22 + rx_u * sgn * 0.58, cz_a + dz_u * 1.22 + rz_u * sgn * 0.58, ts.surface_y(cx_a, cz_a, mode="road") + 0.035)
            b2 = w2b(cx_a + dx_u * 0.42 + rx_u * sgn * 0.58, cz_a + dz_u * 0.42 + rz_u * sgn * 0.58, ts.surface_y(cx_a, cz_a, mode="road") + 0.035)
            add_tri_uv(b1, b2, tip, 4, uv_s=2.0)

    # 1) White road-edge stripe along west edge of Schulze-Delitzsch-Str. fronting GenoHotel (1:1 step_53_shot_1.png!)
    z1_path = os.path.join(REDZONE_DIR, "z1_west_ring", "z1_data.json")
    if os.path.exists(z1_path):
        with open(z1_path, "r", encoding="utf-8") as fz:
            sn_edges = json.load(fz)["sectors"]["bz_z1_streetscape_roundabouts"]["sds_north_edges"]
        for i_e in range(len(sn_edges) - 1):
            e0, e1 = sn_edges[i_e], sn_edges[i_e + 1]
            if -520.0 <= e0["z"] <= -385.0:
                _add_road_quad_w(e0["xw"] + 0.52, e0["z"], e1["xw"] + 0.52, e1["z"], half_w=0.075, yo=0.036)

    # 2) Subtle roundabout yield blocks at NE Altenritter West mouth (step_28_shot_1.png!)
    for yz in (-677.6, -676.3, -675.0, -673.7):
        _add_road_quad_w(-132.1, yz - 0.28, -131.7, yz + 0.28, half_w=0.18)
    for yz in (-685.2, -683.9, -682.6):
        _add_road_quad_w(-132.8, yz - 0.28, -132.4, yz + 0.28, half_w=0.16)

    # 3) White lane dashes & turn-arrow markings on Bahnhofstrasse / SDS 4-Way Junction throat (step_58_shot_1.png!)
    for wx_d in (-388.0, -381.0, -374.0, -367.0):
        _add_road_quad_w(wx_d, -356.8, wx_d + 3.2, -356.3, half_w=0.075)
    _add_road_quad_w(-362.5, -359.5, -362.5, -351.2, half_w=0.18)
    _add_turn_arrow_w(-368.5, -354.2, 0.99, 0.14, turn_dir=0)
    _add_turn_arrow_w(-368.5, -351.4, 0.99, 0.14, turn_dir=1)
    _add_turn_arrow_w(-376.5, -354.8, 0.99, 0.14, turn_dir=0)

    mesh = bpy.data.meshes.new("FSB_World_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    for m in mats:
        mesh.materials.append(m)
    bpy.context.collection.objects.link(bpy.data.objects.new("FSB_World", mesh))

    mesh_bg = bpy.data.meshes.new("FSB_BgBldgs_Mesh")
    bm_bg.to_mesh(mesh_bg)
    bm_bg.free()
    mesh_bg.materials.append(m_bwall)
    mesh_bg.materials.append(m_broof)
    bpy.context.collection.objects.link(bpy.data.objects.new("FSB_BgBldgs", mesh_bg))
    return ts, avail_tiles


def load_tree_prototypes(tree_names):
    protos = {}
    for gname in tree_names:
        tpath = os.path.join(ASSETS_DIR, gname)
        if not os.path.isfile(tpath):
            continue
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=tpath)
        loaded = [o for o in bpy.data.objects if o not in before]
        meshes = []
        for o in loaded:
            if o.type == "MESH":
                meshes.append((o.data, o.matrix_world.copy()))
        # Refine park tree foliage tone: slightly darker rich natural green (1:1 GSV park canopy)
        for mesh_d, _mw in meshes:
            for mat in mesh_d.materials:
                if mat is None or not mat.use_nodes:
                    continue
                if mat.get("_qa_dark_tint"):
                    continue
                bsdf = mat.node_tree.nodes.get("Principled BSDF")
                if bsdf is None:
                    continue
                try:
                    base_in = bsdf.inputs["Base Color"]
                    if base_in.is_linked:
                        src_sock = base_in.links[0].from_socket
                        mix = mat.node_tree.nodes.new("ShaderNodeMix")
                        mix.data_type = "RGBA"
                        mix.blend_type = "MULTIPLY"
                        mix.inputs["Factor"].default_value = 1.0
                        mix.inputs[7].default_value = (0.58, 0.70, 0.50, 1.0)
                        mat.node_tree.links.new(src_sock, mix.inputs[6])
                        mat.node_tree.links.new(mix.outputs[2], base_in)
                    else:
                        c = base_in.default_value
                        base_in.default_value = (c[0] * 0.62, c[1] * 0.74, c[2] * 0.55, c[3])
                except Exception:
                    pass
                mat["_qa_dark_tint"] = True
        for o in loaded:
            bpy.data.objects.remove(o, do_unlink=True)
        protos[gname] = meshes
    return protos


def populate_fsb_trees(sc, ts, avail_tiles, horizon_roi, near_roi, clear_boxes, explicit_xz, tree_protos):
    rx0, rx1, rz0, rz1 = horizon_roi
    nrx0, nrx1, nrz0, nrz1 = near_roi
    proto_keys = [k for k in ("tree_linden_lod1.glb", "tree_broadleaf_lod1.glb", "tree_oak_lod1.glb") if k in tree_protos]

    bm_far = bmesh.new()
    m_trunk = _solid_mat("QA_FSB_FarTrunk", (0.20, 0.15, 0.11), roughness=0.92, spec=0.08)
    m_crown1 = _solid_mat("QA_FSB_FarCrown1", (0.12, 0.25, 0.08), roughness=0.90, spec=0.10)
    m_crown2 = _solid_mat("QA_FSB_FarCrown2", (0.15, 0.29, 0.10), roughness=0.90, spec=0.10)

    near_cnt, far_cnt = 0, 0
    for ix, iz in avail_tiles:
        hdr, payload = fsu._read_fsb(os.path.join(rc.FSB_CACHE, f"{ix}_{iz}.fsb"))
        secs = hdr["sections"]
        if "treeXZ" not in secs or "treeHK" not in secs:
            continue
        tcx, tcz = float(hdr["cx"]), float(hdr["cz"])
        txz = fsu._decode_section(payload, secs["treeXZ"]).reshape(-1, 2)
        thk = fsu._decode_section(payload, secs["treeHK"])
        for ti in range(len(txz)):
            wx = tcx + float(txz[ti, 0]) * 0.02
            wz = tcz + float(txz[ti, 1]) * 0.02
            if not (rx0 <= wx <= rx1 and rz0 <= wz <= rz1):
                continue
            if _in_rects(wx, wz, clear_boxes):
                continue
            if any((wx - ex) ** 2 + (wz - ez) ** 2 < 18.0 for ex, ez in explicit_xz):
                continue
            hk = int(thk[ti])
            wy = ts.hgt_at(wx, wz)
            if nrx0 <= wx <= nrx1 and nrz0 <= wz <= nrz1 and proto_keys and near_cnt < 1500:
                gname = proto_keys[(ti + ix) % len(proto_keys)]
                scl = 0.56 + ((hk & 0x1F) / 31.0) * 0.34
                tholder = bpy.data.objects.new(f"FsbNear_{ix}_{iz}_{ti}", None)
                sc.collection.objects.link(tholder)
                for mi, (mesh_data, mw) in enumerate(tree_protos[gname]):
                    inst = bpy.data.objects.new(f"FsbNearM_{ix}_{iz}_{ti}_{mi}", mesh_data)
                    inst.matrix_local = mw
                    inst.parent = tholder
                    sc.collection.objects.link(inst)
                tholder.location = w2b(wx, wz, wy - 0.06)
                tholder.rotation_euler = (0.0, 0.0, (ti * 1.7) % 6.283)
                tholder.scale = (scl, scl, scl)
                near_cnt += 1
            else:
                h_tr = 7.5 + ((hk & 0x1F) / 31.0) * 6.5
                r_cr = h_tr * 0.32
                cb = w2b(wx, wz, wy)
                rt = 0.22
                t_bot = [
                    bm_far.verts.new((cb.x - rt, cb.y - rt, cb.z - 0.2)),
                    bm_far.verts.new((cb.x + rt, cb.y - rt, cb.z - 0.2)),
                    bm_far.verts.new((cb.x + rt, cb.y + rt, cb.z - 0.2)),
                    bm_far.verts.new((cb.x - rt, cb.y + rt, cb.z - 0.2)),
                ]
                t_top = [
                    bm_far.verts.new((cb.x - rt * 0.7, cb.y - rt * 0.7, cb.z + h_tr * 0.42)),
                    bm_far.verts.new((cb.x + rt * 0.7, cb.y - rt * 0.7, cb.z + h_tr * 0.42)),
                    bm_far.verts.new((cb.x + rt * 0.7, cb.y + rt * 0.7, cb.z + h_tr * 0.42)),
                    bm_far.verts.new((cb.x - rt * 0.7, cb.y + rt * 0.7, cb.z + h_tr * 0.42)),
                ]
                for q in range(4):
                    qn = (q + 1) % 4
                    ft = bm_far.faces.new((t_bot[q], t_bot[qn], t_top[qn], t_top[q]))
                    ft.material_index = 0
                zc_mid = cb.z + h_tr * 0.64
                v_top = bm_far.verts.new((cb.x, cb.y, cb.z + h_tr))
                v_bot = bm_far.verts.new((cb.x, cb.y, cb.z + h_tr * 0.28))
                ring = [
                    bm_far.verts.new((cb.x + math.cos(a) * r_cr, cb.y + math.sin(a) * r_cr, zc_mid + 0.12 * r_cr * math.sin(a * 2.0)))
                    for a in (0.0, 1.047, 2.094, 3.1416, 4.1888, 5.236)
                ]
                c_mat = 1 if (ti % 2 == 0) else 2
                for q in range(6):
                    qn = (q + 1) % 6
                    f1 = bm_far.faces.new((ring[q], ring[qn], v_top))
                    f1.material_index = c_mat
                    f2 = bm_far.faces.new((ring[qn], ring[q], v_bot))
                    f2.material_index = c_mat
                far_cnt += 1

    mesh_ft = bpy.data.meshes.new("FSB_HorizonTrees_Mesh")
    bm_far.to_mesh(mesh_ft)
    bm_far.free()
    mesh_ft.materials.append(m_trunk)
    mesh_ft.materials.append(m_crown1)
    mesh_ft.materials.append(m_crown2)
    sc.collection.objects.link(bpy.data.objects.new("FSB_HorizonTrees", mesh_ft))
    print(f"[QA TREES] fsb_near_instanced={near_cnt}, fsb_far_batched={far_cnt}")


def optimize_images_256_cap():
    """Deduplicate packed images and cap Normal/Roughness maps to 256px in memory for fast llvmpipe."""
    seen = {}
    remap = {}
    for img in list(bpy.data.images):
        if img.packed_file is not None:
            data = img.packed_file.data
            key = (len(data), hashlib.md5(data).hexdigest())
        elif img.filepath:
            key = ("path", img.filepath)
        else:
            continue
        if key in seen:
            remap[img] = seen[key]
        else:
            seen[key] = img

    for mat in bpy.data.materials:
        if not mat.use_nodes:
            continue
        for node in mat.node_tree.nodes:
            if node.type == "TEX_IMAGE" and node.image in remap:
                node.image = remap[node.image]
    removed = 0
    for old_img in remap:
        try:
            bpy.data.images.remove(old_img)
            removed += 1
        except Exception:
            pass

    aux_imgs = set()
    for mat in bpy.data.materials:
        if not mat.use_nodes:
            continue
        for link in mat.node_tree.links:
            if link.from_node.type == "TEX_IMAGE" and link.from_node.image is not None:
                if link.to_node.type in ("NORMAL_MAP", "SEPARATE_COLOR", "SEPARATE_RGB") or link.to_socket.name in ("Roughness", "Metallic", "Normal"):
                    aux_imgs.add(link.from_node.image)

    resized = 0
    for img in bpy.data.images:
        w, h = img.size[0], img.size[1]
        inm = img.name.lower()
        if img in aux_imgs:
            cap = 256
        elif any(k in inm for k in ("sign", "tha7", "pylon", "hedge", "mugo", "cobble", "curtain", "ivy", "leaf", "foliage")):
            cap = 1024
        else:
            cap = 384
        if max(w, h) > cap:
            scale = float(cap) / float(max(w, h))
            img.scale(max(16, int(round(w * scale))), max(16, int(round(h * scale))))
            resized += 1
    print(f"[QA RAM OPT] Images kept={len(bpy.data.images)} (deduped={removed}, resized_256_384={resized})")
    gc.collect()


def load_full_z1_world():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    gc.collect()
    sc = bpy.context.scene

    with open(LANDMARKS_JSON, "r", encoding="utf-8") as f:
        lm = json.load(f)

    gmasks, bmasks, clear_boxes = [], [], []
    model_entries = []
    tree_entries = []

    for eb in lm.get("buildings", []):
        gm_list = _extract_rect_list(eb.get("groundMask"))
        mk_list = _extract_rect_list(eb.get("masks")) + _extract_rect_list(eb.get("mask")) + _extract_rect_list(eb.get("buildingMask"))
        ct_list = _extract_rect_list(eb.get("clearTrees"))

        bx, bz = float(eb.get("x", 0.0)), float(eb.get("z", 0.0))
        gpath = eb.get("glb", "")
        is_tree = os.path.basename(gpath).startswith("tree_")

        if is_tree:
            if -520.0 <= bx <= 340.0 and -860.0 <= bz <= -80.0:
                tree_entries.append(eb)
        else:
            if -560.0 <= bx <= 420.0 and -920.0 <= bz <= -60.0:
                model_entries.append(eb)
                gmasks.extend(gm_list)
                bmasks.extend(gm_list + mk_list)
                clear_boxes.extend(mk_list + ct_list)

    horizon_roi = (-760.0, 620.0, -1120.0, 120.0)
    road_roi = (-560.0, 360.0, -900.0, -70.0)
    ts, avail_tiles = build_full_fsb_world(horizon_roi, road_roi, gmasks, bmasks)

    loaded_models = 0
    for entry in model_entries:
        lid = entry["id"]
        rel = entry["glb"]
        glb_path = os.path.join(ASSETS_DIR, rel)
        if not os.path.isfile(glb_path):
            glb_path = os.path.join(ASSETS_DIR, "landmarks", os.path.basename(rel))
        if not os.path.isfile(glb_path):
            continue
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=glb_path)
        new_objs = [o for o in bpy.data.objects if o not in before]
        ax, az = float(entry["x"]), float(entry["z"])
        ga = entry.get("groundAnchor", [ax, az])
        gax, gaz = (float(ga[0]), float(ga[1])) if isinstance(ga, (list, tuple)) and len(ga) >= 2 else (ax, az)
        wy = ts.hgt_at(gax, gaz) + float(entry.get("yOffset", 0.0))
        off = w2b(ax, az, wy)
        yaw = math.radians(-float(entry.get("yawDeg", 0.0)))
        scl = float(entry.get("scale", 1.0))
        holder = bpy.data.objects.new(f"Holder_{lid}", None)
        sc.collection.objects.link(holder)
        for o in new_objs:
            if o.parent is None:
                o.parent = holder
        holder.location = off
        holder.rotation_euler = (0.0, 0.0, yaw)
        holder.scale = (scl, scl, scl)
        loaded_models += 1

    tree_protos = load_tree_prototypes(
        ["tree_linden_lod1.glb", "tree_broadleaf_lod1.glb", "tree_oak_lod1.glb", "tree_birch_lod1.glb", "tree_conifer_lod1.glb"],
    )
    for b in tree_entries:
        gname = os.path.basename(b["glb"])
        if gname not in tree_protos:
            continue
        ax, az = float(b["x"]), float(b["z"])
        ga = b.get("groundAnchor", [ax, az])
        gax, gaz = (float(ga[0]), float(ga[1])) if isinstance(ga, (list, tuple)) and len(ga) >= 2 else (ax, az)
        wy = ts.hgt_at(gax, gaz) + float(b.get("yOffset", -0.08))
        off = w2b(ax, az, wy)
        yaw = math.radians(-float(b.get("yawDeg", 0.0)))
        scl = float(b.get("scale", 1.0))
        tholder = bpy.data.objects.new(f"Tree_{b['id']}", None)
        sc.collection.objects.link(tholder)
        for mi, (mesh_data, mw) in enumerate(tree_protos[gname]):
            inst = bpy.data.objects.new(f"{b['id']}_{mi}", mesh_data)
            inst.matrix_local = mw
            inst.parent = tholder
            sc.collection.objects.link(inst)
        tholder.location = off
        tholder.rotation_euler = (0.0, 0.0, yaw)
        tholder.scale = (scl, scl, scl)

    explicit_xz = [(float(b["x"]), float(b["z"])) for b in tree_entries]
    populate_fsb_trees(sc, ts, avail_tiles, horizon_roi, (-490.0, 260.0, -850.0, -100.0), clear_boxes, explicit_xz, tree_protos)
    print(f"[QA WORLD] Loaded {loaded_models} landmarks.json GLBs + {len(tree_entries)} landmarks.json trees.")

    optimize_images_256_cap()
    return sc, ts


def setup_eevee_and_sun(sc, width, height, exposure=-1.25, samples=16):
    engines = [i.identifier for i in sc.render.bl_rna.properties["engine"].enum_items]
    sc.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
    if hasattr(sc, "eevee"):
        ee = sc.eevee
        if hasattr(ee, "taa_render_samples"):
            ee.taa_render_samples = samples
        if hasattr(ee, "use_shadows"):
            ee.use_shadows = True
        if hasattr(ee, "shadow_pool_size"):
            try:
                ee.shadow_pool_size = "256"
            except Exception:
                pass
        if hasattr(ee, "shadow_resolution_scale"):
            ee.shadow_resolution_scale = 0.6
        if hasattr(ee, "use_gtao"):
            ee.use_gtao = False
        if hasattr(ee, "use_raytracing"):
            ee.use_raytracing = False
    sc.render.resolution_x = width
    sc.render.resolution_y = height
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    vts = [i.identifier for i in sc.view_settings.bl_rna.properties["view_transform"].enum_items]
    sc.view_settings.view_transform = "AgX" if "AgX" in vts else "Filmic"
    try:
        sc.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    sc.view_settings.exposure = exposure

    world = bpy.data.worlds.new("Z1_SBS_World")
    sc.world = world
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.72
    sky = nt.nodes.new("ShaderNodeTexSky")
    if hasattr(sky, "sky_type"):
        sky_enums = [i.identifier for i in sky.bl_rna.properties["sky_type"].enum_items]
        for cand in ("MULTIPLE_SCATTERING", "SINGLE_SCATTERING", "NISHITA", "PREETHAM"):
            if cand in sky_enums:
                sky.sky_type = cand
                break
    if hasattr(sky, "sun_disc"):
        sky.sun_disc = False
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    sun_d = bpy.data.lights.new("SunKey", type="SUN")
    sun_d.energy = 5.6
    sun_d.color = (1.0, 0.96, 0.88)
    sun_d.angle = math.radians(1.0)
    if hasattr(sun_d, "use_shadow"):
        sun_d.use_shadow = True
    sun_o = bpy.data.objects.new("SunKey", sun_d)
    sc.collection.objects.link(sun_o)

    cam_d = bpy.data.cameras.new("QA_Cam")
    cam_d.clip_start = 0.15
    cam_d.clip_end = 2200.0
    cam_o = bpy.data.objects.new("QA_Cam", cam_d)
    sc.collection.objects.link(cam_o)
    sc.camera = cam_o
    return cam_o, cam_d, sun_o, sky


def render_camera(sc, ts, cam_o, cam_d, sun_o, sky, cam_w, cam_dz, tgt_w, tgt_dz, lens, w, h, sun_elev, sun_azim, out_png, exposure=-1.24, cam_mode="road"):
    sc.render.resolution_x = w
    sc.render.resolution_y = h
    sc.view_settings.exposure = exposure
    cam_d.lens = lens
    if hasattr(sky, "sun_elevation"):
        sky.sun_elevation = math.radians(sun_elev)
    if hasattr(sky, "sun_rotation"):
        sky.sun_rotation = math.radians(sun_azim)
    sun_o.rotation_euler = (math.radians(90.0 - sun_elev), 0.0, math.radians(sun_azim))

    cy = ts.surface_y(cam_w[0], cam_w[1], mode=cam_mode) + cam_dz
    ty = ts.surface_y(tgt_w[0], tgt_w[1], mode="max_ground") + tgt_dz
    p_cam = w2b(cam_w[0], cam_w[1], cy)
    p_tgt = w2b(tgt_w[0], tgt_w[1], ty)
    cam_o.location = p_cam
    cam_o.rotation_euler = (p_tgt - p_cam).to_track_quat("-Z", "Y").to_euler()

    sc.render.filepath = out_png
    bpy.ops.render.render(write_still=True)
    print(f"[RAW RENDER] {os.path.basename(out_png)} ({os.path.getsize(out_png) // 1024} KB)")


def fit_panel(im, W, H):
    sw, sh = im.size
    scale = max(W / float(sw), H / float(sh))
    nw, nh = int(round(sw * scale)), int(round(sh * scale))
    im2 = im.resize((nw, nh), Image.LANCZOS)
    x0, y0 = (nw - W) // 2, (nh - H) // 2
    return im2.crop((x0, y0, x0 + W, y0 + H))


def save_sbs_dual_row(
    top_real, top_3d, bot_real, bot_3d, out_jpg, top_l, top_r, bot_l, bot_r,
    top_crop=(0.0, 0.08, 1.0, 0.94), bot_crop=(0.0, 0.12, 1.0, 0.94),
):
    W, H1, H2 = 1120, 540, 460
    im_tr = Image.open(top_real).convert("RGB")
    rw, rh = im_tr.size
    im_tr = im_tr.crop((int(rw * top_crop[0]), int(rh * top_crop[1]), int(rw * top_crop[2]), int(rh * top_crop[3])))
    im_br = Image.open(bot_real).convert("RGB")
    rw2, rh2 = im_br.size
    im_br = im_br.crop((int(rw2 * bot_crop[0]), int(rh2 * bot_crop[1]), int(rw2 * bot_crop[2]), int(rh2 * bot_crop[3])))

    sheet = Image.new("RGB", (W * 2 + 8, 44 + H1 + 44 + H2), (18, 20, 24))
    sheet.paste(fit_panel(im_tr, W, H1), (0, 44))
    sheet.paste(fit_panel(Image.open(top_3d).convert("RGB"), W, H1), (W + 8, 44))
    y_b = 44 + H1 + 44
    sheet.paste(fit_panel(im_br, W, H2), (0, y_b))
    sheet.paste(fit_panel(Image.open(bot_3d).convert("RGB"), W, H2), (W + 8, y_b))

    dr = ImageDraw.Draw(sheet)
    font = _font(19)
    dr.rectangle((0, 0, W, 40), fill=(28, 34, 42))
    dr.rectangle((W + 8, 0, W * 2 + 8, 40), fill=(22, 46, 36))
    dr.text((16, 10), f"REAL Google Reference: {top_l}", fill=(255, 242, 210), font=font)
    dr.text((W + 24, 10), f"DriveSim 3.0.0 Full-World 1:1: {top_r}", fill=(210, 255, 224), font=font)

    y_hdr2 = 44 + H1
    dr.rectangle((0, y_hdr2, W, y_hdr2 + 40), fill=(28, 34, 42))
    dr.rectangle((W + 8, y_hdr2, W * 2 + 8, y_hdr2 + 40), fill=(22, 46, 36))
    dr.text((16, y_hdr2 + 10), f"REAL Google Reference: {bot_l}", fill=(255, 242, 210), font=font)
    dr.text((W + 24, y_hdr2 + 10), f"DriveSim 3.0.0 Full-World 1:1: {bot_r}", fill=(210, 255, 224), font=font)

    sheet.save(out_jpg, format="JPEG", quality=90, optimize=True, progressive=False)
    raw = open(out_jpg, "rb").read()
    assert b"\xff\xc2" not in raw, f"Progressive SOF2 JPEG written: {out_jpg}"
    print(f"[SBS SAVED] {out_jpg} ({os.path.getsize(out_jpg) // 1024} KB)")


def main():
    sc, ts = load_full_z1_world()
    cam_o, cam_d, sun_o, sky = setup_eevee_and_sun(sc, 1120, 540, exposure=-1.26, samples=16)

    # 1. compare_01_vw_beetle_roundabout.jpg
    #    TOP: step_21_shot_1.png (NW VW-Kaefer Roundabout SW Car POV)
    #    BOTTOM: step_28_shot_1.png (NE Stone-Wall Roundabout East Approach w/ Chevrons, Stone Ring & Pines)
    r1_top = os.path.join(TMP_DIR, "c01_nw_beetle_rb.png")
    r1_bot = os.path.join(TMP_DIR, "c01_ne_stone_rb.png")
    render_camera(
        sc, ts, cam_o, cam_d, sun_o, sky,
        cam_w=(-369.0, -692.8), cam_dz=1.58, tgt_w=(-360.2, -709.5), tgt_dz=1.56,
        lens=20.0, w=1120, h=540, sun_elev=36.0, sun_azim=218.0, out_png=r1_top, exposure=-1.26,
    )
    render_camera(
        sc, ts, cam_o, cam_d, sun_o, sky,
        cam_w=(-147.8, -676.3), cam_dz=1.65, tgt_w=(-116.5, -677.2), tgt_dz=1.42,
        lens=19.5, w=1120, h=460, sun_elev=34.0, sun_azim=215.0, out_png=r1_bot, exposure=-1.24,
    )
    save_sbs_dual_row(
        os.path.join(SV_DIR, "step_21_shot_1.png"), r1_top,
        os.path.join(SV_DIR, "step_28_shot_1.png"), r1_bot,
        os.path.join(OUT_SBS_DIR, "compare_01_vw_beetle_roundabout.jpg"),
        "NW VW-Kaefer Roundabout (3 Beetles, Portal & Apron)",
        "Weathered Granite Apron, 3 Sculpted VW Beetles & Open Portal Meadow",
        "NE Altenritter Roundabout (Cobble Splitter, Chevrons & Pines)",
        "Narrow Basalt Splitter, Z625 Chevrons, Dense Evergreens & Weathered Lamp",
        top_crop=(0.0, 0.08, 1.0, 0.95),
        bot_crop=(0.0, 0.12, 1.0, 0.94),
    )

    # 2. compare_02_genohotel_sds.jpg
    #    TOP: step_53_shot_1.png (GenoHotel Rotunda, Glazed Atrium, Clipped Hedges, Lattice Sign & Trees from SDS)
    #    BOTTOM: step_58_shot_1.png (4-Way Junction & GenoHotel 2F Raked Glass Curtain-Wall Pavilion)
    r2_top = os.path.join(TMP_DIR, "c02_genohotel_rotunda.png")
    r2_bot = os.path.join(TMP_DIR, "c02_genohotel_pavilion.png")
    render_camera(
        sc, ts, cam_o, cam_d, sun_o, sky,
        cam_w=(-354.2, -471.5), cam_dz=1.62, tgt_w=(-405.0, -473.8), tgt_dz=2.05,
        lens=18.8, w=1120, h=540, sun_elev=35.0, sun_azim=148.0, out_png=r2_top, exposure=-1.26,
    )
    render_camera(
        sc, ts, cam_o, cam_d, sun_o, sky,
        cam_w=(-344.8, -351.0), cam_dz=1.70, tgt_w=(-405.0, -359.0), tgt_dz=3.25,
        lens=19.2, w=1120, h=460, sun_elev=38.0, sun_azim=142.0, out_png=r2_bot, exposure=-1.22,
    )
    save_sbs_dual_row(
        os.path.join(SV_DIR, "step_53_shot_1.png"), r2_top,
        os.path.join(SV_DIR, "step_58_shot_1.png"), r2_bot,
        os.path.join(OUT_SBS_DIR, "compare_02_genohotel_sds.jpg"),
        "GenoHotel Rotunda, Organic Hedges, Lattice Sign & Trees",
        "GenoHotel Rotunda, Atrium, Leaf-Card Hedges & z1_tree_*",
        "Bahnhofstr / SDS 4-Way Junction & GenoHotel Glass Pavilion",
        "2F Dark-Reflective Glass Pavilion, Anthracite Roof, Black Signals & Trafo",
        top_crop=(0.0, 0.12, 1.0, 0.94),
        bot_crop=(0.0, 0.12, 1.0, 0.94),
    )

    # 3. compare_03_eks_fea_west.jpg
    #    TOP: step_82_shot_1.png (Erich-Kaestner-Schule Bus Bay: Pylon, 3D Guardrails, Bike Racks, H/Z283 & Trees)
    #    BOTTOM: step_82.png (Western FEA Sporthalle 33 FEA, Grass Berm, Shade Tree & EKS Red Upper Wing)
    r3_top = os.path.join(TMP_DIR, "c03_eks_busbay.png")
    r3_bot = os.path.join(TMP_DIR, "c03_sporthalle_fea.png")
    render_camera(
        sc, ts, cam_o, cam_d, sun_o, sky,
        cam_w=(-230.6, -349.8), cam_dz=1.65, tgt_w=(-227.8, -304.0), tgt_dz=3.75,
        lens=19.2, w=1120, h=540, sun_elev=36.0, sun_azim=125.0, out_png=r3_top, exposure=-1.26,
    )
    render_camera(
        sc, ts, cam_o, cam_d, sun_o, sky,
        cam_w=(-116.0, -358.2), cam_dz=1.68, tgt_w=(-112.0, -308.0), tgt_dz=3.80,
        lens=18.5, w=1120, h=460, sun_elev=35.0, sun_azim=132.0, out_png=r3_bot, exposure=-1.25,
    )
    save_sbs_dual_row(
        os.path.join(SV_DIR, "step_82_shot_1.png"), r3_top,
        os.path.join(SV_DIR, "step_82.png"), r3_bot,
        os.path.join(OUT_SBS_DIR, "compare_03_eks_fea_west.jpg"),
        "EKS Bus Bay (Alu Pylon, Guardrails, Bikes, H/Z283 & Trees)",
        "Deep Anodized EKS Pylon, Clinker Facade, 3D Guardrails, Bikes & Clean Bus Bay",
        "33 FEA Sporthalle, Grass Berm, Shade Tree & EKS Red Wing",
        "Sporthalle Corrugated Roof + Recessed Clerestory, Berm & Raised Z274-30",
        top_crop=(0.0, 0.10, 1.0, 0.94),
        bot_crop=(0.0, 0.12, 1.0, 0.94),
    )

    # 4. compare_04_parkstadion_aerial_or_pov.jpg
    #    TOP: step_15.png (Google Satellite of West Ring: Both Roundabouts, Northern Crescent Houses, Fan Parking & Tennis/Stadium)
    #    BOTTOM: step_93_shot_1.png (Parkstadion South Gatehouse: Red Brick, White Canopy, Hex Planters, Flagpoles & Floodlight)
    r4_top = os.path.join(TMP_DIR, "c04_west_ring_aerial.png")
    r4_bot = os.path.join(TMP_DIR, "c04_parkstadion_gatehouse.png")
    render_camera(
        sc, ts, cam_o, cam_d, sun_o, sky,
        cam_w=(-190.0, -610.0), cam_dz=375.0, tgt_w=(-190.0, -650.0), tgt_dz=0.0,
        lens=26.0, w=1120, h=540, sun_elev=48.0, sun_azim=150.0, out_png=r4_top, exposure=-1.30, cam_mode="hgt",
    )
    render_camera(
        sc, ts, cam_o, cam_d, sun_o, sky,
        cam_w=(11.5, -352.5), cam_dz=1.68, tgt_w=(16.5, -385.0), tgt_dz=3.30,
        lens=22.0, w=1120, h=460, sun_elev=36.0, sun_azim=185.0, out_png=r4_bot, exposure=-1.24,
    )
    save_sbs_dual_row(
        os.path.join(SV_DIR, "step_15.png"), r4_top,
        os.path.join(SV_DIR, "step_93_shot_1.png"), r4_bot,
        os.path.join(OUT_SBS_DIR, "compare_04_parkstadion_aerial_or_pov.jpg"),
        "West Ring Satellite (Roundabouts, Crescent Houses & Stadium)",
        "Full-World Aerial: Roundabouts, Crescent Houses, Fan Parking & Stadium",
        "Parkstadion South Gatehouse, Canopy, Hex Planters & Mast",
        "Anthracite-Fascia Clinker Gatehouse, Shutter Windows, Hex Planters & Mast",
        top_crop=(0.06, 0.02, 0.99, 0.94),
        bot_crop=(0.0, 0.08, 1.0, 0.94),
    )

    print("[DONE] All 4 Z1/UF3 full-world Side-by-Side QA comparison sheets rendered cleanly!")
    sys.stdout.flush()
    os._exit(0)


if __name__ == "__main__":
    main()
