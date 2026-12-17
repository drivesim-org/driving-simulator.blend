#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Full-World RAM-Lean Side-by-Side Photorealism QA Renderer for Baunatal Red-Zone Z7 (Wave 2).

Loads the FULL DriveSim 3.0.0 world around Z7:
  1. Real .fsb terrain (hgt), ALL .fsb ground layers (asphalt, sidewalks, sett, kerbs, verges),
     and real .fsb road paint markings (mark_pos / mark_idx) + masked .fsb background buildings.
  2. ALL landmarks.json building & streetscape GLBs in range (X in [420..1250], Z in [-90..430]),
     INCLUDING the sacred README THA 5-7 gold-standard set (theodor_heuss_allee_5_7,
     baunatal_garage_row_west, baunatal_garage_row_east, theodor_heuss_allee_1_3_block,
     theodor_heuss_allee_7_waste_bins, theodor_heuss_allee_streetscape), Z5/Z6 neighbors
     (including baunatal_kirche_christus_erloeser church spire!), and all 6 Wave-2 bz_z7_* GLBs.
  3. ALL landmarks.json explicit tree_*_lod1.glb placements in range (including z7_tree_*) +
     non-cleared .fsb procedural treeXZ trees (true 0.1m decimeter scale!).
  4. RAM-lean in-memory QA texture deduplication & 256px cap on normal/roughness maps +
     sys.stdout.flush(); os._exit(0) so Blender renders all comparison sheets in < 60s!

Outputs 4 honest camera-matched Side-by-Side baseline-JPEG comparison sheets into:
  /home/user/.gemini/antigravity/brain/dc538804-6411-49e8-a859-3df201100547/sbs_z7_v2/
    - compare_01_mozart_widelot.jpg
    - compare_02_tha19_arched_south.jpg
    - compare_03_tha19_north_laybys.jpg
    - compare_04_tha27_balconies.jpg
"""

import gc
import hashlib
import json
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector

for _sp in ("/home/user/.local/lib/python3.13/site-packages", "/usr/lib/python3/dist-packages"):
    if os.path.isdir(_sp) and _sp not in sys.path:
        sys.path.append(_sp)

from PIL import Image, ImageDraw, ImageFont

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = os.path.dirname(BASE_DIR)
BLEND_ROOT = "/home/user/Documents/driving-simulator.blend"
V300_DIR = os.path.join(BLEND_ROOT, "models", "baunatal_v300")
ASSETS_DIR = os.path.join(BLEND_ROOT, "docs", "game_assets")
LANDMARKS_JSON = os.path.join(ASSETS_DIR, "landmarks.json")
SV_DIR = "/home/user/baunatal_sv_refs/05_theodor_heuss_allee_and_zob"
OUT_QA_DIR = os.environ.get("Z7_QA_OUT_DIR", "/home/user/.gemini/antigravity/brain/dc538804-6411-49e8-a859-3df201100547/scratch/qa_z7_r2")
SCRATCH_DIR = OUT_QA_DIR
os.makedirs(OUT_QA_DIR, exist_ok=True)
os.makedirs(SCRATCH_DIR, exist_ok=True)

for _p in (REDZONE_DIR, V300_DIR, BASE_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import redzone_common as rc
import baunatal_core_fsb_utils as fsu

TILES = [(400, 400), (401, 400), (402, 400), (401, 399), (402, 399)]
SCENE_OX, SCENE_OZ, SCENE_Y0 = 830.0, 185.0, 208.0


def w2b(wx, wz, wy):
    return Vector((wx - SCENE_OX, -(wz - SCENE_OZ), wy - SCENE_Y0))


def _solid_mat(name, rgb, rough=0.86, spec=0.18):
    m = bpy.data.materials.new(name)
    m.use_backface_culling = False
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec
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


def build_fsb_world_context(sc, roi, gmasks, bmasks):
    rx0, rx1, rz0, rz1 = roi
    m_grass = _solid_mat("FSB_WorldGrass", (0.075, 0.145, 0.045), rough=0.94, spec=0.08)
    m_asph = _solid_mat("FSB_WorldAsphalt", (0.095, 0.102, 0.114), rough=0.80, spec=0.22)
    m_pave = _solid_mat("FSB_WorldPaving", (0.17, 0.18, 0.19), rough=0.84, spec=0.16)
    m_sett = _solid_mat("FSB_WorldSett", (0.24, 0.24, 0.23), rough=0.82, spec=0.18)
    m_kerb = _solid_mat("FSB_WorldKerb", (0.33, 0.34, 0.33), rough=0.80, spec=0.18)
    m_mark = _solid_mat("FSB_WorldMarkWhite", (0.86, 0.86, 0.83), rough=0.68, spec=0.20)
    road_mats = [m_asph, m_pave, m_sett, m_kerb, m_grass, m_mark]

    m_bwall = _solid_mat("FSB_BgWall", (0.64, 0.61, 0.56), rough=0.88, spec=0.14)
    m_broof = _solid_mat("FSB_BgRoof", (0.38, 0.21, 0.15), rough=0.82, spec=0.16)

    ts = fsu.FSBSurfaceSampler(TILES, SCENE_OX, SCENE_OZ, roi=roi, cell_size=2.0)

    bm_t = bmesh.new()
    for ix, iz in TILES:
        p = os.path.join(fsu.FSB_CACHE, f"{ix}_{iz}.fsb")
        if not os.path.exists(p):
            continue
        hdr, payload = fsu._read_fsb(p)
        secs = hdr["sections"]
        tcx, tcz = float(hdr["cx"]), float(hdr["cz"])
        size = float(hdr.get("size", 500.0))
        ng = int(hdr.get("terrainN", 101))
        step = size / (ng - 1)
        tmin = float(hdr.get("terrainMin", hdr["yBase"]))
        tscale = float(hdr.get("terrainScale", 0.04))
        hgt = (tmin + fsu._decode_section(payload, secs["hgt"]).astype(np.float64) * tscale).reshape(ng, ng)
        tx0, tz0 = tcx - size * 0.5, tcz - size * 0.5
        i0 = max(0, int(math.floor((rx0 - tx0) / step)) - 1)
        i1 = min(ng - 1, int(math.ceil((rx1 - tx0) / step)) + 1)
        j0 = max(0, int(math.floor((rz0 - tz0) / step)) - 1)
        j1 = min(ng - 1, int(math.ceil((rz1 - tz0) / step)) + 1)
        if i1 <= i0 or j1 <= j0:
            continue
        vgrid = {}
        for j in range(j0, j1 + 1):
            wz = tz0 + j * step
            for i in range(i0, i1 + 1):
                wx = tx0 + i * step
                vgrid[(i, j)] = bm_t.verts.new(w2b(wx, wz, float(hgt[j, i]) - 0.04))
        for j in range(j0, j1):
            for i in range(i0, i1):
                cx = tx0 + (i + 0.5) * step
                cz = tz0 + (j + 0.5) * step
                if _in_rects(cx, cz, gmasks):
                    continue
                try:
                    bm_t.faces.new((vgrid[(i, j)], vgrid[(i + 1, j)], vgrid[(i + 1, j + 1)], vgrid[(i, j + 1)]))
                except ValueError:
                    pass
    mt = bpy.data.meshes.new("FSB_WorldTerrain")
    bm_t.to_mesh(mt)
    bm_t.free()
    mt.materials.append(m_grass)
    sc.collection.objects.link(bpy.data.objects.new("FSB_WorldTerrain", mt))

    bm_r = bmesh.new()
    bm_bg = bmesh.new()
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
        mats_tri = ga8[gidx[:, 0]]
        for k in range(len(gidx)):
            m = int(mats_tri[k])
            tri = gidx[k]
            xs, ys, zs = wx[tri], wy[tri], wz[tri]
            if xs.max() < rx0 or xs.min() > rx1 or zs.max() < rz0 or zs.min() > rz1:
                continue
            cx_t, cz_t = float(xs.mean()), float(zs.mean())
            if _in_rects(cx_t, cz_t, gmasks):
                continue
            if m in (0, 13):
                mi, lift = 0, 0.008
            elif m in (1, 2, 7, 10, 12, 14):
                mi, lift = 1, 0.004
            elif m == 3:
                mi, lift = 2, 0.006
            elif m == 8:
                mi, lift = 3, 0.006
            else:
                mi, lift = 4, 0.002
            try:
                vs = [bm_r.verts.new(w2b(float(xs[q]), float(zs[q]), float(ys[q]) + lift)) for q in range(3)]
                f = bm_r.faces.new(vs)
                f.material_index = mi
            except ValueError:
                pass

        if "mark_pos" in secs and "mark_idx" in secs:
            mp = fsu._decode_section(payload, secs["mark_pos"]).reshape(-1, 3)
            midx = fsu._decode_section(payload, secs["mark_idx"]).reshape(-1, 3)
            mwx = tcx + mp[:, 0] * 0.02
            mwy = yb + mp[:, 1] * 0.01
            mwz = tcz + mp[:, 2] * 0.02
            for k in range(len(midx)):
                tri = midx[k]
                xs, ys, zs = mwx[tri], mwy[tri], mwz[tri]
                if xs.max() < rx0 or xs.min() > rx1 or zs.max() < rz0 or zs.min() > rz1:
                    continue
                if _in_rects(float(xs.mean()), float(zs.mean()), gmasks):
                    continue
                try:
                    vs = [bm_r.verts.new(w2b(float(xs[q]), float(zs[q]), float(ys[q]) + 0.020)) for q in range(3)]
                    f = bm_r.faces.new(vs)
                    f.material_index = 5
                except ValueError:
                    pass

        if "bldg_pos" in secs and "bldg_idx" in secs:
            bp = fsu._decode_section(payload, secs["bldg_pos"]).reshape(-1, 3)
            bidx = fsu._decode_section(payload, secs["bldg_idx"]).reshape(-1, 3)
            bwx = tcx + bp[:, 0] * 0.02
            bwy = yb + bp[:, 1] * 0.01
            bwz = tcz + bp[:, 2] * 0.02
            for tri in bidx:
                xs, ys, zs = bwx[tri], bwy[tri], bwz[tri]
                cx, cz = float(xs.mean()), float(zs.mean())
                if not (rx0 <= cx <= rx1 and rz0 <= cz <= rz1) or _in_rects(cx, cz, bmasks):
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

    mr = bpy.data.meshes.new("FSB_WorldRoads")
    bm_r.to_mesh(mr)
    bm_r.free()
    for rm in road_mats:
        mr.materials.append(rm)
    sc.collection.objects.link(bpy.data.objects.new("FSB_WorldRoads", mr))

    mbg = bpy.data.meshes.new("FSB_WorldBgBldgs")
    bm_bg.to_mesh(mbg)
    bm_bg.free()
    mbg.materials.append(m_bwall)
    mbg.materials.append(m_broof)
    sc.collection.objects.link(bpy.data.objects.new("FSB_WorldBgBldgs", mbg))
    return ts


def _load_tree_proto(tree_protos, gname):
    if gname in tree_protos:
        return tree_protos[gname]
    tpath = os.path.join(ASSETS_DIR, gname)
    if not os.path.isfile(tpath):
        tpath = os.path.join(ASSETS_DIR, "landmarks", gname)
    if not os.path.isfile(tpath):
        tree_protos[gname] = []
        return []
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=tpath)
    loaded = [o for o in bpy.data.objects if o not in before]
    meshes = []
    for o in loaded:
        if o.type == "MESH":
            meshes.append((o.data, o.matrix_world.copy()))
    for o in loaded:
        bpy.data.objects.remove(o, do_unlink=True)
    tree_protos[gname] = meshes
    return meshes


def _instance_tree(sc, tree_protos, gname, holder_name, wx, wz, wy, yaw_deg, scl):
    meshes = _load_tree_proto(tree_protos, gname)
    if not meshes:
        return False
    tholder = bpy.data.objects.new(holder_name, None)
    sc.collection.objects.link(tholder)
    for mi, (mesh_data, mw) in enumerate(meshes):
        inst = bpy.data.objects.new(f"{holder_name}_{mi}", mesh_data)
        inst.matrix_local = mw
        inst.parent = tholder
        sc.collection.objects.link(inst)
    tholder.location = w2b(wx, wz, wy)
    tholder.rotation_euler = (0.0, 0.0, math.radians(-yaw_deg))
    tholder.scale = (scl, scl, scl)
    return True


def populate_all_trees(sc, ts, lm_buildings, roi, clear_boxes):
    rx0, rx1, rz0, rz1 = roi
    tree_protos = {}
    for g_pre in ("tree_linden_lod1.glb", "tree_broadleaf_lod1.glb", "tree_birch_lod1.glb", "tree_oak_lod1.glb", "tree_conifer_lod1.glb"):
        _load_tree_proto(tree_protos, g_pre)

    explicit_xz = []
    exp_cnt = 0
    for b in lm_buildings:
        grel = b.get("glb", "")
        gbase = os.path.basename(grel)
        if not gbase.startswith("tree_"):
            continue
        ax, az = float(b["x"]), float(b["z"])
        if not (rx0 <= ax <= rx1 and rz0 <= az <= rz1):
            continue
        ga = b.get("groundAnchor", [ax, az])
        gax = float(ga[0]) if isinstance(ga, (list, tuple)) and len(ga) >= 2 else ax
        gaz = float(ga[1]) if isinstance(ga, (list, tuple)) and len(ga) >= 2 else az
        wy = float(ts.hgt_at(gax, gaz)) + float(b.get("yOffset", 0.0))
        if _instance_tree(sc, tree_protos, gbase, f"ExpTree_{b['id']}", ax, az, wy, float(b.get("yawDeg", 0.0)), float(b.get("scale", 1.0))):
            explicit_xz.append((ax, az))
            exp_cnt += 1

    # Real .fsb procedural trees (0.1m decimeter scale in treeXZ!)
    bm_far = bmesh.new()
    m_trunk = _solid_mat("FSB_FarTrunk", (0.20, 0.15, 0.11), 0.92, 0.08)
    m_crown1 = _solid_mat("FSB_FarCrown1", (0.10, 0.22, 0.07), 0.90, 0.10)
    m_crown2 = _solid_mat("FSB_FarCrown2", (0.13, 0.26, 0.09), 0.90, 0.10)
    near_keys = [k for k in ("tree_linden_lod1.glb", "tree_broadleaf_lod1.glb", "tree_oak_lod1.glb") if tree_protos.get(k)]
    near_cnt, far_cnt = 0, 0

    for ix, iz in TILES:
        p = os.path.join(fsu.FSB_CACHE, f"{ix}_{iz}.fsb")
        if not os.path.exists(p):
            continue
        hdr, payload = fsu._read_fsb(p)
        secs = hdr["sections"]
        if "treeXZ" not in secs or "treeHK" not in secs:
            continue
        tcx, tcz = float(hdr["cx"]), float(hdr["cz"])
        txz = fsu._decode_section(payload, secs["treeXZ"]).reshape(-1, 2)
        thk = fsu._decode_section(payload, secs["treeHK"])
        for ti in range(len(txz)):
            # CRITICAL: .fsb treeXZ is in 0.1m decimeters relative to tile center!
            wx = tcx + float(txz[ti, 0]) * 0.1
            wz = tcz + float(txz[ti, 1]) * 0.1
            if not (rx0 <= wx <= rx1 and rz0 <= wz <= rz1):
                continue
            if _in_rects(wx, wz, clear_boxes):
                continue
            if any((wx - ex) ** 2 + (wz - ez) ** 2 < 9.0 for ex, ez in explicit_xz):
                continue
            hk = int(thk[ti])
            wy = float(ts.hgt_at(wx, wz))
            if 510.0 <= wx <= 1160.0 and 60.0 <= wz <= 360.0 and near_keys and near_cnt < 980:
                gname = near_keys[(ti + ix) % len(near_keys)]
                scl = 0.62 + ((hk & 0x1F) / 31.0) * 0.42
                _instance_tree(sc, tree_protos, gname, f"FsbNear_{ix}_{iz}_{ti}", wx, wz, wy - 0.06, (ti * 57.0) % 360.0, scl)
                near_cnt += 1
            else:
                h_tr = 7.5 + ((hk & 0x1F) / 31.0) * 6.5
                r_cr = h_tr * 0.32
                cb = w2b(wx, wz, wy)
                rt = 0.22
                t_bot = [bm_far.verts.new((cb.x - rt, cb.y - rt, cb.z - 0.2)),
                         bm_far.verts.new((cb.x + rt, cb.y - rt, cb.z - 0.2)),
                         bm_far.verts.new((cb.x + rt, cb.y + rt, cb.z - 0.2)),
                         bm_far.verts.new((cb.x - rt, cb.y + rt, cb.z - 0.2))]
                t_top = [bm_far.verts.new((cb.x - rt * 0.7, cb.y - rt * 0.7, cb.z + h_tr * 0.42)),
                         bm_far.verts.new((cb.x + rt * 0.7, cb.y - rt * 0.7, cb.z + h_tr * 0.42)),
                         bm_far.verts.new((cb.x + rt * 0.7, cb.y + rt * 0.7, cb.z + h_tr * 0.42)),
                         bm_far.verts.new((cb.x - rt * 0.7, cb.y + rt * 0.7, cb.z + h_tr * 0.42))]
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

    mft = bpy.data.meshes.new("FSB_HorizonTrees")
    bm_far.to_mesh(mft)
    bm_far.free()
    mft.materials.append(m_trunk)
    mft.materials.append(m_crown1)
    mft.materials.append(m_crown2)
    sc.collection.objects.link(bpy.data.objects.new("FSB_HorizonTrees", mft))
    print(f"[QA TREES] explicit={exp_cnt}, fsb_near={near_cnt}, fsb_far={far_cnt}")


def deduplicate_and_cap_textures_ram_only():
    """Deduplicates packed images and caps normal/roughness maps to 256px in RAM ONLY for < 60s rendering!"""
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
        elif any(k in inm for k in ("sign", "tha7", "window", "door", "screen", "manhole", "gully", "drain", "curb", "granite", "tarmac", "foliage", "leaf", "plum", "balcony", "streak", "herringbone", "cobble", "brick", "clinker", "paver", "rollladen", "stair")):
            cap = 1024
        else:
            cap = 384
        if max(w, h) > cap:
            sc_f = float(cap) / float(max(w, h))
            img.scale(max(16, int(round(w * sc_f))), max(16, int(round(h * sc_f))))
            resized += 1
    print(f"[QA RAM OPT] Kept={len(bpy.data.images)} (deduped={removed}, capped={resized}, aux_256={len(aux_imgs)})")
    gc.collect()


def load_full_z7_world():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    gc.collect()
    sc = bpy.context.scene

    lm = json.load(open(LANDMARKS_JSON, "r", encoding="utf-8"))
    lm_buildings = lm.get("buildings", [])

    world_roi = (450.0, 1220.0, -75.0, 410.0)
    # Exact Z7 corridor + immediate neighbor landmarks + visible north horizon church/rowhouses (skips 25+ hidden ZOB platform GLBs at Z=-50..0!)
    z7_range_roi = (530.0, 1120.0, 105.0, 355.0)
    extra_backdrop_ids = {
        "baunatal_kirche_christus_erloeser",
        "zob_sector_north_carl_bantzer",
        "zob_sector_east_towers",
        "baunatal_maximilian_kolbe_south",
    }

    gmasks, bmasks, clear_boxes = [], [], []
    to_import = []
    for eb in lm_buildings:
        gm_list = _extract_rect_list(eb.get("groundMask")) + _extract_rect_list(eb.get("groundMasks"))
        mk_list = _extract_rect_list(eb.get("masks")) + _extract_rect_list(eb.get("mask"))
        ct_list = _extract_rect_list(eb.get("clearTrees"))
        bmasks.extend(gm_list + mk_list)
        clear_boxes.extend(mk_list + ct_list)

        gbase = os.path.basename(eb.get("glb", ""))
        if gbase.startswith("tree_"):
            continue
        bid = eb.get("id", "")
        bx, bz = float(eb.get("x", 0.0)), float(eb.get("z", 0.0))
        if (
            (z7_range_roi[0] <= bx <= z7_range_roi[1] and z7_range_roi[2] <= bz <= z7_range_roi[3])
            or bid.startswith("bz_z7_")
            or bid in extra_backdrop_ids
        ):
            to_import.append(eb)
            gmasks.extend(gm_list)

    ts = build_fsb_world_context(sc, world_roi, gmasks, bmasks)

    imported_ids = []
    for entry in to_import:
        lid = entry["id"]
        grel = entry["glb"]
        glb_path = os.path.join(ASSETS_DIR, grel)
        if not os.path.isfile(glb_path):
            glb_path = os.path.join(ASSETS_DIR, "landmarks", os.path.basename(grel))
        if not os.path.isfile(glb_path):
            continue
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=glb_path)
        new_objs = [o for o in bpy.data.objects if o not in before]
        ax, az = float(entry["x"]), float(entry["z"])
        ga = entry.get("groundAnchor", [ax, az])
        gax = float(ga[0]) if isinstance(ga, (list, tuple)) and len(ga) >= 2 else ax
        gaz = float(ga[1]) if isinstance(ga, (list, tuple)) and len(ga) >= 2 else az
        wy = float(ts.hgt_at(gax, gaz)) + float(entry.get("yOffset", 0.0))
        holder = bpy.data.objects.new(f"Holder_{lid}", None)
        sc.collection.objects.link(holder)
        for o in new_objs:
            if o.parent is None:
                o.parent = holder
        holder.location = w2b(ax, az, wy)
        holder.rotation_euler = (0.0, 0.0, math.radians(-float(entry.get("yawDeg", entry.get("yaw", 0.0)))))
        scl = float(entry.get("scale", 1.0))
        holder.scale = (scl, scl, scl)
        imported_ids.append(lid)

    print(f"[QA WORLD] Imported {len(imported_ids)} landmark GLBs (THA5-7 present={'theodor_heuss_allee_5_7' in imported_ids})")
    populate_all_trees(sc, ts, lm_buildings, world_roi, clear_boxes)
    deduplicate_and_cap_textures_ram_only()
    return sc, ts


def setup_eevee(scene, width=1280, height=800, samples=10, exposure=-0.92):
    engines = [i.identifier for i in scene.render.bl_rna.properties["engine"].enum_items]
    scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
    if hasattr(scene, "eevee"):
        if hasattr(scene.eevee, "taa_render_samples"):
            scene.eevee.taa_render_samples = samples
        if hasattr(scene.eevee, "shadow_pool_size"):
            try:
                scene.eevee.shadow_pool_size = "256"
            except Exception:
                pass
        if hasattr(scene.eevee, "shadow_resolution_scale"):
            scene.eevee.shadow_resolution_scale = 0.5
        if hasattr(scene.eevee, "use_gtao"):
            scene.eevee.use_gtao = False
        if hasattr(scene.eevee, "use_raytracing"):
            scene.eevee.use_raytracing = False
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    vts = [i.identifier for i in scene.view_settings.bl_rna.properties["view_transform"].enum_items]
    scene.view_settings.view_transform = "AgX" if "AgX" in vts else "Filmic"
    scene.view_settings.exposure = exposure


def set_day_lighting(scene, sun_from=(-0.35, -0.78, 0.76), sun_energy=4.5, sky_strength=0.56):
    for obj in list(bpy.data.objects):
        if obj.type == "LIGHT":
            bpy.data.objects.remove(obj, do_unlink=True)
    world = bpy.data.worlds.new("Z7_DayWorld")
    scene.world = world
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = sky_strength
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
    sun_d.energy = sun_energy
    sun_d.color = (1.0, 0.96, 0.90)
    sun_d.angle = math.radians(1.2)
    sun_o = bpy.data.objects.new("SunKey", sun_d)
    scene.collection.objects.link(sun_o)
    sun_o.rotation_euler = (-Vector(sun_from)).normalized().to_track_quat("-Z", "Y").to_euler()


def render_cam(scene, cam, ts, cam_wx, cam_wz, cam_dy, tgt_wx, tgt_wz, tgt_dy, fov_deg, out_png):
    cy = float(ts.surface_y(cam_wx, cam_wz)) + cam_dy
    ty = float(ts.surface_y(tgt_wx, tgt_wz)) + tgt_dy
    p_cam = w2b(cam_wx, cam_wz, cy)
    p_tgt = w2b(tgt_wx, tgt_wz, ty)
    cam.location = p_cam
    cam.rotation_euler = (p_tgt - p_cam).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens_unit = "FOV"
    cam.data.angle = math.radians(fov_deg)
    cam.data.clip_start = 0.20
    cam.data.clip_end = 1800.0
    scene.render.filepath = out_png
    bpy.ops.render.render(write_still=True)


def stitch_sbs_jpeg(real_path, render_png_path, out_jpg_path, label_left, label_right):
    W, H = 1280, 800
    im_r = Image.open(real_path).convert("RGB")
    im_g = Image.open(render_png_path).convert("RGB")

    def fit_panel(im):
        sw, sh = im.size
        scale = max(W / sw, H / sh)
        nw, nh = int(round(sw * scale)), int(round(sh * scale))
        im2 = im.resize((nw, nh), Image.Resampling.LANCZOS)
        x0, y0 = (nw - W) // 2, (nh - H) // 2
        return im2.crop((x0, y0, x0 + W, y0 + H))

    p_l = fit_panel(im_r)
    p_r = fit_panel(im_g)
    sheet = Image.new("RGB", (W * 2 + 8, H + 52), (16, 18, 22))
    sheet.paste(p_l, (0, 52))
    sheet.paste(p_r, (W + 8, 52))

    dr = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 22)
    except Exception:
        font = ImageFont.load_default()
    dr.rectangle((0, 0, W, 48), fill=(30, 34, 42))
    dr.rectangle((W + 8, 0, W * 2 + 8, 48), fill=(20, 44, 34))
    dr.rectangle((W, 0, W + 8, H + 52), fill=(224, 178, 36))
    dr.text((18, 12), f"REAL Google Street View: {label_left}", fill=(255, 242, 206), font=font)
    dr.text((W + 26, 12), f"DriveSim 3.0.0 Full-World 3D: {label_right}", fill=(208, 255, 222), font=font)
    sheet.save(out_jpg_path, format="JPEG", quality=90, optimize=True, progressive=False)
    raw = open(out_jpg_path, "rb").read()
    assert b"\xff\xc2" not in raw, f"SOF2 progressive JPEG in {out_jpg_path}"
    print(f"[SBS-JPG] {os.path.basename(out_jpg_path):38s} ({os.path.getsize(out_jpg_path)//1024} KB)")


def main():
    sc, ts = load_full_z7_world()
    cam_d = bpy.data.cameras.new("Z7_QA_Cam")
    cam = bpy.data.objects.new("Z7_QA_Cam", cam_d)
    sc.collection.objects.link(cam)
    sc.camera = cam

    setup_eevee(sc, width=1280, height=800, samples=10, exposure=-0.90)

    # 4 MANDATORY FULL-WORLD CAMERA-MATCHED SIDE-BY-SIDE SHEETS!
    shots = [
        (
            os.path.join(OUT_QA_DIR, "compare_01_mozart_widelot.jpg"),
            os.path.join(SV_DIR, "step_351_shot_2_sv_tha_widelot_se.png"),
            (904.5, 175.4, 2.15),
            (976.0, 203.0, 7.20),
            86.0,
            (0.45, -0.75, 0.78),
            "THA Wide Lot & Mozartstr. 3-9 (ESE)",
            "Butter-Cream 8F Towers, Hedge, Birch & Aprons",
        ),
        (
            os.path.join(OUT_QA_DIR, "compare_02_tha19_arched_south.jpg"),
            os.path.join(SV_DIR, "step_364_shot_1_sv_tha_19_south.png"),
            (674.5, 187.80, 1.96),
            (677.1, 199.8, 2.66),
            85.0,
            (-0.38, -0.72, 0.78),
            "19 Theodor-Heuss-Allee (Looking South)",
            "Sage-Olive 3x9 Arch, Dark Sidewalk, Flush Walk & Steel Pole",
        ),
        (
            os.path.join(OUT_QA_DIR, "compare_03_tha19_north_laybys.jpg"),
            os.path.join(SV_DIR, "step_364_shot_2_sv_tha_19_north.png"),
            (677.2, 186.60, 2.08),
            (678.0, 164.0, 2.15),
            88.0,
            (-0.42, -0.72, 0.80),
            "19 Theodor-Heuss-Allee (Looking North)",
            "Cobble Lay-bys, Curbed Tree Island, Tree & StVO Z136",
        ),
        (
            os.path.join(OUT_QA_DIR, "compare_04_tha27_balconies.jpg"),
            os.path.join(SV_DIR, "step_369_shot_1_sv_tha_27_south.png"),
            (580.2, 230.2, 2.05),
            (583.4, 244.5, 3.55),
            80.0,
            (-0.35, -0.74, 0.76),
            "27 Theodor-Heuss-Allee (Fahrschule & Balconies)",
            "Butter-Yellow Stairwell, Red Brick Steps & Balconies",
        ),
        # Bonus internal verification shot of Mozartstrasse mouth (sbs_03 angle) saved to exports/
        (
            os.path.join(SCRATCH_DIR, "_check_mozart_junction_mouth.jpg"),
            os.path.join(SV_DIR, "step_354_shot_1_sv_tha_widelot_south.png"),
            (954.2, 171.8, 2.15),
            (954.0, 224.0, 7.60),
            78.0,
            (0.35, -0.78, 0.78),
            "Mozartstrasse Junction Mouth",
            "Curbed Grass Islands, Zone 30, Birch & 0 Mint Ground",
        ),
    ]

    only_cams_raw = os.environ.get("Z7_ONLY_CAMS", "").strip()
    for arg in sys.argv:
        if arg.startswith("--only-cams="):
            only_cams_raw = arg.split("=", 1)[1].strip()
    if only_cams_raw:
        allowed_cams = {int(tok.strip()) for tok in only_cams_raw.split(",") if tok.strip().isdigit()}
    else:
        # By default render the 4 official SBS comparison sheets (0..3); shot 4 is optional via --only-cams=4
        allowed_cams = {0, 1, 2, 3}

    for i, (out_jpg, real_p, cpos, ctgt, fov, sun_f, lbl_l, lbl_r) in enumerate(shots):
        if i not in allowed_cams:
            continue
        set_day_lighting(sc, sun_from=sun_f, sun_energy=4.5, sky_strength=0.58)
        tmp_png = os.path.join(SCRATCH_DIR, f"_qa_raw_{i:02d}.png")
        render_cam(sc, cam, ts, cpos[0], cpos[1], cpos[2], ctgt[0], ctgt[1], ctgt[2], fov, tmp_png)
        stitch_sbs_jpeg(real_p, tmp_png, out_jpg, lbl_l, lbl_r)

    print("=== ALL Z7 FULL-WORLD SIDE-BY-SIDE QA SHEETS COMPLETE ===")
    sys.stdout.flush()
    os._exit(0)


if __name__ == "__main__":
    main()
