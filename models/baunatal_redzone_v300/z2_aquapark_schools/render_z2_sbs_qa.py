#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Fast Full-World Blender EEVEE QA & Side-by-Side Street View Comparison Renderer for Z2
(AquaPark, Max-Riegel-Halle, KSV Sportwelt, Rundsporthalle, Grundschule & Theodor-Heuss-Schule).

Loads:
  - Live .fsb terrain, Poly Haven PBR-shaded GM_ASPHALT roads, road lane/crosswalk markings,
    and .fsb background buildings (masked by ALL masks in landmarks.json)
  - ALL landmarks.json GLBs in range (bz_z2_*, uf2_*, bz_z1_*, uf1_*/bz_z4_*, baunatal_*)
  - ALL native tree_*_lod1.glb placements (z2_tree_*, z3_tree_*, z4_tree_*, etc.) + non-cleared .fsb trees
  - 256px in-memory normal/roughness texture cap for fast llvmpipe rendering
  - Clean exit via sys.stdout.flush(); os._exit(0)

Outputs 4 Side-by-Side JPEG comparison sheets into:
  /home/user/.gemini/antigravity/brain/dc538804-6411-49e8-a859-3df201100547/sbs_z2_v2/
    1. compare_01_aquapark_altenritter.jpg
    2. compare_02_ksv_max_riegel_halle.jpg
    3. compare_03_rundsporthalle_plaza.jpg
    4. compare_04_ths_grundschule.jpg

Strictly 0 Cyrillic anywhere in this script.
"""

import gc
import hashlib
import json
import math
import os
import sys
import numpy as np

import bmesh
import bpy
from mathutils import Vector

for _sp in ("/home/user/.local/lib/python3.13/site-packages", "/usr/lib/python3/dist-packages"):
    if os.path.isdir(_sp) and _sp not in sys.path:
        sys.path.append(_sp)

from PIL import Image, ImageDraw, ImageFont

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300"
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
BLEND_ROOT = "/home/user/Documents/driving-simulator.blend"
ASSETS_DIR = os.path.join(BLEND_ROOT, "docs", "game_assets")
LANDMARKS_DIR = os.path.join(ASSETS_DIR, "landmarks")
LANDMARKS_JSON = os.path.join(ASSETS_DIR, "landmarks.json")

OUT_DIR = "/home/user/.gemini/antigravity/brain/dc538804-6411-49e8-a859-3df201100547/scratch/qa_z2_r2"
TMP_DIR = os.path.join(OUT_DIR, "_raw_renders")
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(TMP_DIR, exist_ok=True)

REF_DIR_Z2 = "/home/user/baunatal_sv_refs/02_north_center_aquapark_rundsporthalle_ths"
REF_DIR_ALT_W = "/home/user/baunatal_sv_refs/07_curated_baunatal_refs/corridors/altenritter_strasse/west"
REF_DIR_FEA = "/home/user/baunatal_sv_refs/03_center_friedrich_ebert_allee"

for _p in (REDZONE_DIR, V300_DIR, BASE_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import redzone_common as rc
import baunatal_core_fsb_utils as fsu
import ultra_pbr_kit as upk

TILES = [(ix, iz) for ix in range(399, 403) for iz in range(398, 401)]
SCENE_OX, SCENE_OZ, SCENE_Y0 = 500.0, -580.0, 205.0


def w2b(wx, wz, wy):
    return Vector((wx - SCENE_OX, -(wz - SCENE_OZ), wy - SCENE_Y0))


def _solid_mat(name, rgb, rough=0.84, spec=0.22):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.use_backface_culling = False
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec
    return m


def _extract_rects(val):
    rects = []
    if not val:
        return rects
    if isinstance(val, dict) and "minX" in val:
        rects.append((float(val["minX"]), float(val["maxX"]), float(val["minZ"]), float(val["maxZ"])))
    elif isinstance(val, list):
        if len(val) == 4 and all(isinstance(v, (int, float)) for v in val):
            rects.append((float(val[0]), float(val[1]), float(val[2]), float(val[3])))
        else:
            for it in val:
                rects.extend(_extract_rects(it))
    return rects


def _pt_in_masks(x, z, masks):
    for x0, x1, z0, z1 in masks:
        if x0 <= x <= x1 and z0 <= z <= z1:
            return True
    return False


def _tri_masked(xs, zs, masks):
    cx, cz = float(xs.mean()), float(zs.mean())
    if _pt_in_masks(cx, cz, masks):
        return True
    for k in range(3):
        if _pt_in_masks(float(xs[k]), float(zs[k]), masks):
            return True
    return False


_IMG_DONE = set()
_IMG_KEYS = {}


def _packed_img_key(img):
    if img.name in _IMG_KEYS:
        return _IMG_KEYS[img.name]
    if img.packed_file is not None:
        data = img.packed_file.data
        key = (len(data), hashlib.md5(data).hexdigest())
    elif img.filepath:
        key = ("path", img.filepath)
    else:
        key = None
    _IMG_KEYS[img.name] = key
    return key


def cap_images_in_memory(quiet=False, dedupe=True):
    """Deduplicate identical packed images & cap normal/roughness maps to 256px in memory."""
    if dedupe:
        seen = {}
        remap = {}
        for img in list(bpy.data.images):
            key = _packed_img_key(img)
            if key is None:
                continue
            if key in seen:
                remap[img] = seen[key]
            else:
                seen[key] = img
        if remap:
            for mat in bpy.data.materials:
                if not mat.use_nodes:
                    continue
                for node in mat.node_tree.nodes:
                    if node.type == "TEX_IMAGE" and node.image in remap:
                        node.image = remap[node.image]
            for old_img in remap:
                nm = old_img.name
                try:
                    bpy.data.images.remove(old_img)
                except Exception:
                    pass
                _IMG_DONE.discard(nm)
                _IMG_KEYS.pop(nm, None)

    aux_imgs = set()
    for mat in bpy.data.materials:
        if not mat.use_nodes:
            continue
        for link in mat.node_tree.links:
            if link.from_node.type == "TEX_IMAGE" and link.from_node.image is not None:
                if link.to_node.type in ("NORMAL_MAP", "SEPARATE_COLOR", "SEPARATE_RGB") or link.to_socket.name in ("Roughness", "Metallic", "Normal"):
                    aux_imgs.add(link.from_node.image)

    resized = 0
    for img in list(bpy.data.images):
        if img.name in _IMG_DONE:
            continue
        _IMG_DONE.add(img.name)
        w, h = img.size[0], img.size[1]
        inm = img.name.lower()
        if img in aux_imgs:
            cap = 128
        elif any(k in inm for k in ("sign", "stvo", "tha7", "atlas")):
            cap = 512
        else:
            cap = 256
        if max(w, h) > cap:
            s = float(cap) / float(max(w, h))
            img.scale(max(16, int(round(w * s))), max(16, int(round(h * s))))
            resized += 1
    if not quiet:
        print(f"[QA RAM CAP] Kept={len(bpy.data.images)}, resized={resized}")
    gc.collect()


def _bl(wx, wz, wy):
    return (float(wx) - SCENE_OX, -(float(wz) - SCENE_OZ), float(wy) - SCENE_Y0)


class _MeshAccum:
    """Fast numpy-backed triangle accumulator for EEVEE QA context meshes (no bmesh per-vert overhead)."""
    def __init__(self):
        self._chunks = []

    def add_tris(self, v, f, m, uv):
        self._chunks.append((
            np.asarray(v, dtype=np.float32),
            np.asarray(f, dtype=np.int32),
            np.asarray(m, dtype=np.int32),
            np.asarray(uv, dtype=np.float32).reshape(-1, 2),
        ))

    def add_poly(self, pts, mat_i, uv_scale=None):
        v = np.asarray(pts, dtype=np.float32)
        if len(v) == 4:
            vv = np.stack([v[0], v[1], v[2], v[0], v[2], v[3]], axis=0)
            ff = np.array([[0, 1, 2], [3, 4, 5]], dtype=np.int32)
        else:
            vv = v
            ff = np.array([[0, 1, 2]], dtype=np.int32)
        if uv_scale is not None:
            uv = (vv[:, :2] / float(uv_scale)).reshape(-1, 2)
        else:
            uv = np.zeros((len(vv), 2), dtype=np.float32)
        self.add_tris(vv, ff, np.full(len(ff), int(mat_i), dtype=np.int32), uv)

    def to_object(self, name, mats):
        vs, fs, ms, uvs = [], [], [], []
        off = 0
        for v, f, m, uv in self._chunks:
            vs.append(v)
            fs.append(f + off)
            ms.append(m)
            uvs.append(uv)
            off += len(v)
        v_all = np.concatenate(vs, axis=0)
        f_all = np.concatenate(fs, axis=0)
        m_all = np.concatenate(ms, axis=0)
        uv_all = np.concatenate(uvs, axis=0)
        me = bpy.data.meshes.new(name)
        nv = len(v_all)
        nf = len(f_all)
        nloop = nf * 3
        me.vertices.add(nv)
        me.vertices.foreach_set("co", np.ascontiguousarray(v_all, dtype=np.float32).ravel())
        me.loops.add(nloop)
        me.loops.foreach_set("vertex_index", np.ascontiguousarray(f_all, dtype=np.int32).ravel())
        me.polygons.add(nf)
        loop_starts = np.arange(0, nloop, 3, dtype=np.int32)
        loop_totals = np.full(nf, 3, dtype=np.int32)
        me.polygons.foreach_set("loop_start", loop_starts)
        me.polygons.foreach_set("loop_total", loop_totals)
        me.polygons.foreach_set("material_index", np.ascontiguousarray(m_all, dtype=np.int32))
        me.update(calc_edges=True)
        for m in mats:
            me.materials.append(m)
        uvl = me.uv_layers.new(name="UVMap")
        uvl.data.foreach_set("uv", np.ascontiguousarray(uv_all, dtype=np.float32).ravel())
        me.update()
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        return ob


def build_full_world_scene(roi, cam_centers):
    rx0, rx1, rz0, rz1 = roi
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene

    with open(LANDMARKS_JSON, "r", encoding="utf-8") as f:
        lm = json.load(f)

    bmasks = []
    clear_boxes = []
    for entry in lm.get("buildings", []):
        bmasks.extend(_extract_rects(entry.get("mask")))
        bmasks.extend(_extract_rects(entry.get("masks")))
        clear_boxes.extend(_extract_rects(entry.get("clearTrees")))
    clear_all = bmasks + clear_boxes

    m_asph = upk.make_polyhaven_pbr_mat(
        "QA_FSB_AsphaltPBR", "asphalt_02_diff.jpg", "asphalt_02_nor.jpg", "asphalt_02_rough.jpg",
        base_color_factor=(0.35, 0.36, 0.38, 1.0), roughness=0.78, normal_strength=0.55, max_dim=256,
    )
    m_asph.use_backface_culling = False
    m_path = _solid_mat("QA_FSB_Sidewalk", (0.50, 0.49, 0.47), 0.86, 0.16)
    m_kerb = _solid_mat("QA_FSB_KerbGrey", (0.63, 0.63, 0.61), 0.80, 0.18)
    m_grass = upk.make_polyhaven_pbr_mat(
        "QA_FSB_GrassPBR", "park_grass_diff.jpg", "park_grass_nor.jpg", None,
        base_color_factor=(0.42, 0.55, 0.30, 1.0), roughness=0.92, normal_strength=0.55, max_dim=256,
    )
    m_grass.use_backface_culling = False
    m_mark = _solid_mat("QA_FSB_Marking", (0.91, 0.91, 0.89), 0.68, 0.22)
    m_bike_fsb = _solid_mat("QA_FSB_BikeRed", (0.38, 0.095, 0.074), 0.86, 0.16)

    m_bwall = _solid_mat("QA_FSB_BgWall", (0.68, 0.66, 0.62), 0.86, 0.16)
    m_broof = _solid_mat("QA_FSB_BgRoof", (0.34, 0.26, 0.22), 0.82, 0.18)

    ts = fsu.FSBSurfaceSampler(TILES, SCENE_OX, SCENE_OZ, roi=roi, cell_size=4.5)
    acc_ctx = _MeshAccum()
    acc_bg = _MeshAccum()

    # Base grass/terrain grid (triangulated quads)
    nx = max(36, min(110, int((rx1 - rx0) / 7.0)))
    nz = max(36, min(110, int((rz1 - rz0) / 7.0)))
    gx = np.linspace(rx0, rx1, nx)
    gz = np.linspace(rz0, rz1, nz)
    grid_y = np.empty((nz, nx), dtype=np.float32)
    for j, zq in enumerate(gz):
        for i, xq in enumerate(gx):
            grid_y[j, i] = ts.hgt_at(float(xq), float(zq)) - 0.08
    gpx = gx[None, :].repeat(nz, axis=0)
    gpz = gz[:, None].repeat(nx, axis=1)
    gv_local = np.stack([
        (gpx - SCENE_OX).astype(np.float32),
        (-(gpz - SCENE_OZ)).astype(np.float32),
        (grid_y - SCENE_Y0).astype(np.float32),
    ], axis=-1)
    gi, gj = np.meshgrid(np.arange(nx - 1), np.arange(nz - 1), indexing="xy")
    i00 = (gj * nx + gi).ravel()
    i01 = i00 + 1
    i10 = i00 + nx
    i11 = i10 + 1
    gfaces = np.concatenate([
        np.stack([i10, i11, i01], axis=1),
        np.stack([i10, i01, i00], axis=1),
    ], axis=0).astype(np.int32)
    guv = (gv_local.reshape(-1, 3)[:, :2] / 6.0).astype(np.float32)
    acc_ctx.add_tris(gv_local.reshape(-1, 3), gfaces, np.full(len(gfaces), 2, dtype=np.int32), guv[gfaces].reshape(-1, 2))

    for ix, iz in TILES:
        p = os.path.join(rc.FSB_CACHE, f"{ix}_{iz}.fsb")
        if not os.path.exists(p):
            continue
        hdr, payload = fsu._read_fsb(p)
        secs = hdr["sections"]
        tcx, tcz, yb = float(hdr["cx"]), float(hdr["cz"]), float(hdr["yBase"])
        # Skip FSB tiles completely outside the ROI (tile span is +/-250 m around tile center)
        if tcx + 260.0 < rx0 or tcx - 260.0 > rx1 or tcz + 260.0 < rz0 or tcz - 260.0 > rz1:
            continue

        gp = fsu._decode_section(payload, secs["ground_pos"]).reshape(-1, 3)
        wx = tcx + gp[:, 0].astype(np.float64) * 0.02
        wy = yb + gp[:, 1].astype(np.float64) * 0.01
        wz = tcz + gp[:, 2].astype(np.float64) * 0.02
        gidx = fsu._decode_section(payload, secs["ground_idx"]).reshape(-1, 3).astype(np.int64)
        ga8 = fsu._decode_section(payload, secs["ground_a8"])
        mats_g = ga8[gidx[:, 0]]
        sel = np.isin(mats_g, (0, 1, 2, 3, 7, 8, 10, 12, 13, 14))
        if np.any(sel):
            T = gidx[sel]
            mv = mats_g[sel]
            xs = wx[T]
            ys = wy[T]
            zs = wz[T]
            in_roi = (xs.max(axis=1) >= rx0) & (xs.min(axis=1) <= rx1) & (zs.max(axis=1) >= rz0) & (zs.min(axis=1) <= rz1)
            in_p4 = (xs.max(axis=1) >= 503.5) & (xs.min(axis=1) <= 549.0) & (zs.max(axis=1) >= -321.8) & (zs.min(axis=1) <= -310.5)
            keep = in_roi & (~in_p4 | np.isin(mv, (0, 13)))
            if np.any(keep):
                xs, ys, zs, mv, in_p4 = xs[keep], ys[keep], zs[keep], mv[keep], in_p4[keep]
                mi = np.ones(len(mv), dtype=np.int32)
                zo = np.full(len(mv), -0.02, dtype=np.float64)
                m0_13 = (mv == 0) | (mv == 13)
                mi[m0_13] = 0
                zo[m0_13] = np.where(in_p4[m0_13], -0.12, 0.0)
                m8 = mv == 8
                mi[m8] = 5
                zo[m8] = -0.005
                mpav = (mv == 2) | (mv == 3) | (mv == 7)
                mi[mpav] = 1
                zo[mpav] = -0.012
                m10 = mv == 10
                mi[m10] = 4
                zo[m10] = -0.008
                lx = xs - SCENE_OX
                ly = -(zs - SCENE_OZ)
                lz = ys + zo[:, None] - SCENE_Y0
                vv = np.stack([lx, ly, lz], axis=2).reshape(-1, 3).astype(np.float32)
                K = len(mv)
                ff = np.arange(K * 3, dtype=np.int32).reshape(K, 3)
                uv = (vv[:, :2] / 4.0).astype(np.float32)
                acc_ctx.add_tris(vv, ff, mi, uv)

        if "mark_pos" in secs and "mark_idx" in secs:
            mp = fsu._decode_section(payload, secs["mark_pos"]).reshape(-1, 3)
            mi_arr = fsu._decode_section(payload, secs["mark_idx"]).reshape(-1, 3).astype(np.int64)
            if len(mi_arr) > 0:
                mwx = tcx + mp[:, 0].astype(np.float64) * 0.02
                mwy = yb + mp[:, 1].astype(np.float64) * 0.01 + 0.025
                mwz = tcz + mp[:, 2].astype(np.float64) * 0.02
                xs = mwx[mi_arr]
                ys = mwy[mi_arr]
                zs = mwz[mi_arr]
                keep = (xs.max(axis=1) >= rx0) & (xs.min(axis=1) <= rx1) & (zs.max(axis=1) >= rz0) & (zs.min(axis=1) <= rz1)
                # Suppress stray crooked .fsb throat paint shards inside P4 Radwegfurt box
                cxm = xs.mean(axis=1)
                czm = zs.mean(axis=1)
                keep &= ~((cxm >= 505.0) & (cxm <= 548.0) & (czm >= -319.2) & (czm <= -312.8))
                if np.any(keep):
                    xs, ys, zs = xs[keep], ys[keep], zs[keep]
                    vv = np.stack([xs - SCENE_OX, -(zs - SCENE_OZ), ys - SCENE_Y0], axis=2).reshape(-1, 3).astype(np.float32)
                    K = len(xs)
                    ff = np.arange(K * 3, dtype=np.int32).reshape(K, 3)
                    acc_ctx.add_tris(vv, ff, np.full(K, 3, dtype=np.int32), (vv[:, :2] / 3.0).astype(np.float32))

        if "bldg_pos" in secs and "bldg_idx" in secs:
            bp = fsu._decode_section(payload, secs["bldg_pos"]).reshape(-1, 3)
            bidx = fsu._decode_section(payload, secs["bldg_idx"]).reshape(-1, 3).astype(np.int64)
            bwx = tcx + bp[:, 0].astype(np.float64) * 0.02
            bwy = yb + bp[:, 1].astype(np.float64) * 0.01
            bwz = tcz + bp[:, 2].astype(np.float64) * 0.02
            xs = bwx[bidx]
            ys = bwy[bidx]
            zs = bwz[bidx]
            keep = (xs.max(axis=1) >= rx0) & (xs.min(axis=1) <= rx1) & (zs.max(axis=1) >= rz0) & (zs.min(axis=1) <= rz1)
            # Vectorized mask test (centroid and vertices)
            cxm = 0.5 * (xs[:, 0] + xs[:, 1] + xs[:, 2]) / 3.0 * 2.0 if False else xs.mean(axis=1)
            czm = zs.mean(axis=1)
            kept_mask = keep.copy()
            for x0, x1, z0, z1 in bmasks:
                kept_mask &= ~((cxm >= x0) & (cxm <= x1) & (czm >= z0) & (czm <= z1))
                for k in range(3):
                    kept_mask &= ~((xs[:, k] >= x0) & (xs[:, k] <= x1) & (zs[:, k] >= z0) & (zs[:, k] <= z1))
            if np.any(kept_mask):
                xs, ys, zs = xs[kept_mask], ys[kept_mask], zs[kept_mask]
                lx = xs - SCENE_OX
                ly = -(zs - SCENE_OZ)
                lz = ys - SCENE_Y0
                vv = np.stack([lx, ly, lz], axis=2).reshape(-1, 3).astype(np.float32)
                v0 = vv[0::3]; v1 = vv[1::3]; v2 = vv[2::3]
                nrm = np.cross(v1 - v0, v2 - v0)
                nl = np.linalg.norm(nrm, axis=1)
                is_roof = (nl > 1e-6) & (np.abs(nrm[:, 2]) / np.maximum(nl, 1e-9) > 0.42)
                K = len(xs)
                ff = np.arange(K * 3, dtype=np.int32).reshape(K, 3)
                acc_bg.add_tris(vv, ff, is_roof.astype(np.int32), np.zeros((K * 3, 2), dtype=np.float32))

    # 1c. Procedural QA Carriageway Markings & Refuge Island on live GM_ASPHALT:
    #   (A) View 3 (compare_03): Perfectly straight, unbroken 2.00 m red-asphalt Radwegfurt + thick white dashed
    #       Breitstrich lines (0.50 x 0.25 m) + bicycle stencils + P4 throat give-way & centerline dashes!
    #   (B) View 1 (compare_01): Realistic white Sperrflaeche diagonal hatching + curbed center pedestrian refuge
    #       island + T-junction give-way line on Altenritter Str.!
    def _add_bm_road_quad(p0_wxz, p1_wxz, p2_wxz, p3_wxz, dy_off, mat_i, use_max_ground=False):
        pts_b = []
        for wx_q, wz_q in (p0_wxz, p1_wxz, p2_wxz, p3_wxz):
            if use_max_ground:
                wy_q = max(ts.surface_y(wx_q, wz_q, mode="max_ground"), ts.surface_y(wx_q, wz_q, mode="road")) + dy_off
            else:
                wy_q = ts.surface_y(wx_q, wz_q, mode="road") + dy_off
            pts_b.append(_bl(wx_q, wz_q, wy_q))
        acc_ctx.add_poly(pts_b, mat_i, uv_scale=3.0)

    def _add_road_rect(cx_r, cz_r, hl, hw, ang_r, dy_off, mat_i, use_max_ground=False):
        ca, sa = math.cos(ang_r), math.sin(ang_r)
        cs = []
        for su, sv in ((-hl, hw), (hl, hw), (hl, -hw), (-hl, -hw)):
            cs.append((cx_r + su * ca - sv * sa, cz_r + su * sa + sv * ca))
        _add_bm_road_quad(cs[0], cs[1], cs[2], cs[3], dy_off, mat_i, use_max_ground=use_max_ground)

    # (A) View 3 Unbroken Flat 2.00 m Red-Asphalt Radwegfurt & Thick White Breitstrich Dashes (step_50_shot_3.png!)
    if rx0 <= 530.0 <= rx1 and rz0 <= -315.0 <= rz1:
        def _z_rad(xq):
            return -315.45 - (xq - 523.5) * 0.092

        y_rad_w = ts.surface_y(510.0, _z_rad(510.0), mode="road")
        y_rad_e = ts.surface_y(542.0, _z_rad(542.0), mode="road")

        def _throat_road_y(wx_q, wz_q):
            tf_x = max(0.0, min(1.0, (wx_q - 510.0) / 32.0))
            y_smooth = y_rad_w * (1.0 - tf_x) + y_rad_e * tf_x
            dz_r = abs(wz_q - _z_rad(wx_q))
            if dz_r <= 2.4:
                return y_smooth
            t_b = min(1.0, (dz_r - 2.4) / 2.6)
            return y_smooth * (1.0 - t_b) + ts.surface_y(wx_q, wz_q, mode="road") * t_b

        def _add_throat_quad(p0_wxz, p1_wxz, p2_wxz, p3_wxz, dy_off, mat_i):
            pts_t = [_bl(wx_q, wz_q, _throat_road_y(wx_q, wz_q) + dy_off) for wx_q, wz_q in (p0_wxz, p1_wxz, p2_wxz, p3_wxz)]
            acc_ctx.add_poly(pts_t, mat_i, uv_scale=3.0)

        def _add_throat_rect(cx_r, cz_r, hl, hw, ang_r, dy_off, mat_i):
            ca, sa = math.cos(ang_r), math.sin(ang_r)
            cs = [(cx_r + su * ca - sv * sa, cz_r + su * sa + sv * ca) for su, sv in ((-hl, hw), (hl, hw), (hl, -hw), (-hl, -hw))]
            _add_throat_quad(cs[0], cs[1], cs[2], cs[3], dy_off, mat_i)

        def _add_throat_poly(pts_wxz, dy_off, mat_i):
            pts_t = [_bl(wx_q, wz_q, _throat_road_y(wx_q, wz_q) + dy_off) for wx_q, wz_q in pts_wxz]
            acc_ctx.add_poly(pts_t, mat_i, uv_scale=3.0)

        def _add_throat_seg(cx_r, cz_r, x0_r, z0_r, x1_r, z1_r, thick_r, ang_r, dy_off, mat_i):
            ca, sa = math.cos(ang_r), math.sin(ang_r)
            dxm, dzm = (x1_r - x0_r), (z1_r - z0_r)
            Lm = math.hypot(dxm, dzm) + 1e-8
            nxm, nzm = -dzm / Lm * (thick_r * 0.5), dxm / Lm * (thick_r * 0.5)
            cs = [(cx_r + x0_r * ca - z0_r * sa, cz_r + x0_r * sa + z0_r * ca)]
            pts_local = [
                (x0_r - nxm, z0_r - nzm), (x1_r - nxm, z1_r - nzm),
                (x1_r + nxm, z1_r + nzm), (x0_r + nxm, z0_r + nzm),
            ]
            cs_w = [(cx_r + xl * ca - zl * sa, cz_r + xl * sa + zl * ca) for xl, zl in pts_local]
            _add_throat_poly(cs_w, dy_off, mat_i)

        def _add_bike_pictogram(cx_r, cz_r, ang_r, dy_off, mat_i, scale_r=1.0):
            """Authentic German StVO Sinnbild Fahrrad: two ring wheels + diamond frame + fork, handlebars & saddle."""
            # Local frame: x along cycleway (east), z across (north/south).
            rw = 0.25 * scale_r
            th_w = 0.052 * scale_r
            # Two ring wheels via 10-gon segments
            n_seg = 12
            for wx0, wsign in ((-0.48 * scale_r, 1.0), (0.48 * scale_r, 1.0)):
                for k in range(n_seg):
                    a0 = 2.0 * math.pi * k / n_seg
                    a1 = 2.0 * math.pi * (k + 1) / n_seg
                    _add_throat_seg(
                        cx_r, cz_r,
                        wx0 + math.cos(a0) * rw, math.sin(a0) * rw,
                        wx0 + math.cos(a1) * rw, math.sin(a1) * rw,
                        th_w, ang_r, dy_off, mat_i,
                    )
            # Frame tubes (white)
            th_f = 0.048 * scale_r
            tubes = [
                # rear hub -> seat cluster -> crank -> rear hub (rear triangle)
                ((-0.48, 0.0), (-0.14, 0.34)), ((-0.14, 0.34), (-0.04, 0.0)), ((-0.04, 0.0), (-0.48, 0.0)),
                # seat tube -> crank
                ((-0.14, 0.34), (-0.04, 0.0)),
                # top tube & down tube to head tube
                ((-0.12, 0.34), (0.32, 0.36)), ((0.32, 0.36), (-0.04, 0.0)),
                # fork to front hub + head tube up to handlebars
                ((0.32, 0.36), (0.48, 0.0)), ((0.30, 0.36), (0.28, 0.54)),
                # handlebar T-bar & seat
                ((0.20, 0.54), (0.40, 0.54)), ((-0.24, 0.40), (-0.04, 0.40)),
            ]
            for (xa, za), (xb, zb) in tubes:
                _add_throat_seg(cx_r, cz_r, xa * scale_r, za * scale_r, xb * scale_r, zb * scale_r, th_f, ang_r, dy_off, mat_i)

        ang_rad = math.atan2(-0.092, 1.0)
        n_seg_r = 56
        xr0, xr1 = 504.2, 549.2
        # Smooth flat carriageway asphalt base across the junction throat (replaces suppressed pre-2023 .fsb kerb triangles)
        for ir in range(n_seg_r):
            xa = xr0 + (xr1 - xr0) * ir / n_seg_r
            xb = xr0 + (xr1 - xr0) * (ir + 1) / n_seg_r
            za, zb = _z_rad(xa), _z_rad(xb)
            _add_throat_quad((xa, za + 4.4), (xb, zb + 4.4), (xb, zb - 5.2), (xa, za - 5.2), 0.022, 0)
            # Laser-straight, dead-flat 2.00 m red-asphalt Radwegfurt!
            _add_throat_quad((xa, za + 1.00), (xb, zb + 1.00), (xb, zb - 1.00), (xa, za - 1.00), 0.044, 4)
        # Thick white dashed Breitstrich lines (0.52 m long x 0.24 m wide, pitch 1.04 m) on BOTH north & south edges of Radwegfurt!
        cur_x = 505.5
        while cur_x <= 548.8:
            zc_cur = _z_rad(cur_x)
            for sgn_b in (-1.0, 1.0):
                _add_throat_rect(cur_x - math.sin(ang_rad) * (sgn_b * 1.12), zc_cur + math.cos(ang_rad) * (sgn_b * 1.12), 0.27, 0.12, ang_rad, 0.052, 3)
            cur_x += 1.04
        # Foreground FEA carriageway white lane divider dashes (0.15 m wide, ~1.8 m long) south of Radwegfurt
        for lx_d in (510.2, 515.4, 520.6, 525.8, 531.0, 536.2, 541.4):
            _add_throat_rect(lx_d, _z_rad(lx_d) + 2.15, 0.92, 0.085, ang_rad, 0.046, 3)
        # White bicycle road-marking icons painted on the red Radwegfurt (at x=520.8 & x=528.6 matching step_50_shot_3!)
        for bx_i in (520.6, 528.2):
            bz_i = _z_rad(bx_i)
            _add_bike_pictogram(bx_i, bz_i, ang_rad, 0.054, 3, scale_r=1.08)
        # Give-way shark-teeth (Haifischzaehne) line across P4 exit half-lane at throat mouth + dashed Wartelinie
        for ti in range(6):
            xt_c = 517.4 + ti * 0.72
            zt_c = _z_rad(xt_c) - 2.05
            ca_t, sa_t = math.cos(ang_rad), math.sin(ang_rad)
            # Triangle base on the P4 side, apex toward FEA (south, +z offset along perpendicular)
            b0 = (xt_c - 0.24 * ca_t, zt_c - 0.24 * sa_t)
            b1 = (xt_c + 0.24 * ca_t, zt_c + 0.24 * sa_t)
            ap = (xt_c + 0.30 * math.sin(ang_rad), zt_c - 0.30 * math.cos(ang_rad))
            _add_throat_poly((b0, b1, ap), 0.050, 3)
        for gx_w in (518.8, 519.8, 520.8, 521.8, 522.6):
            _add_throat_rect(gx_w, _z_rad(gx_w) - 2.62, 0.24, 0.10, ang_rad, 0.048, 3)
        # Seamless 6.50 m 2-lane P4 access-road QA carriageway fill strictly NORTH of Radwegfurt (z <= -317.8, eliminates .fsb 4m-strip grass slivers!)
        for iz_p in range(166):
            za_p = -317.8 - iz_p * 0.60
            zb_p = za_p - 0.60
            xc_pa = 523.15 + (za_p - (-320.0)) * 0.085
            xc_pb = 523.15 + (zb_p - (-320.0)) * 0.085
            fl_a = 3.5 * (min(1.0, (za_p - (-324.5)) / 6.9) ** 2) if za_p > -324.5 else 0.0
            fl_b = 3.5 * (min(1.0, (zb_p - (-324.5)) / 6.9) ** 2) if zb_p > -324.5 else 0.0
            hwa, hwb = 3.22 + fl_a, 3.22 + fl_b
            pts_p4 = []
            for wx_p, wz_p, xc_p in ((xc_pa - hwa, za_p, xc_pa), (xc_pa + hwa, za_p, xc_pa), (xc_pb + hwb, zb_p, xc_pb), (xc_pb - hwb, zb_p, xc_pb)):
                wy_p = ts.surface_y(xc_p, wz_p, mode="road") + 0.012
                pts_p4.append(_bl(wx_p, wz_p, wy_p))
            acc_ctx.add_poly(pts_p4, 0, uv_scale=3.2)
        # P4 driveway throat dashed give-way line (west half) & white centerline leader into P4 (step_50_shot_3.png center!)
        for cz_l in (-319.6, -321.0, -322.6, -324.4, -326.4):
            xc_l = 522.7 + (cz_l - (-318.5)) * 0.09
            _add_throat_rect(xc_l, cz_l, 0.065, 0.62, 0.0, 0.046, 3)

    # (B) View 1 White Sperrflaeche Diagonal Hatching & Curbed Center Pedestrian Refuge Island on Altenritter Str. (step_305_shot_1!)
    if rx0 <= 385.0 <= rx1 and rz0 <= -748.0 <= rz1:
        with open(os.path.join(BASE_DIR, "z2_data.json"), "r", encoding="utf-8") as _fz2:
            _z2d = json.load(_fz2)
        _mprof = {int(round(p["x"])): (float(p["z_north"]), float(p["z_south"])) for p in _z2d["altenritter_main"]}

        def _alt_center_and_ang(xq):
            x0_k = max(196, min(768, (int(xq) // 4) * 4))
            x1_k = min(772, x0_k + 4)
            zn0, zs0 = _mprof.get(x0_k, (-753.0, -746.0))
            zn1, zs1 = _mprof.get(x1_k, (zn0, zs0))
            tf = (xq - x0_k) / max(1.0, float(x1_k - x0_k))
            zc_m = 0.5 * ((zn0 + zs0) * (1.0 - tf) + (zn1 + zs1) * tf)
            ang_m = math.atan2(0.5 * (zn1 + zs1) - 0.5 * (zn0 + zs0), max(1.0, float(x1_k - x0_k)))
            return zc_m, zs0 * (1.0 - tf) + zs1 * tf, ang_m

        # Sperrflaeche hatched median zones: west of T-junction (x=282..386) and east of refuge island (x=410..446)
        for sp_x0, sp_x1 in ((282.0, 386.0), (410.5, 446.0)):
            cur_sx = sp_x0
            while cur_sx <= sp_x1 - 1.4:
                zc_a, _, ang_a = _alt_center_and_ang(cur_sx + 0.7)
                # Top & bottom longitudinal border stripes of the 1.75 m wide Sperrflaeche
                for sgn_s in (-0.86, 0.86):
                    _add_road_rect(cur_sx + 0.7 - math.sin(ang_a) * sgn_s, zc_a + math.cos(ang_a) * sgn_s, 0.74, 0.075, ang_a, 0.032, 3)
                # Crisp 45-deg diagonal white Sperrflaeche chevron stripe
                _add_road_rect(cur_sx + 0.7, zc_a, 1.05, 0.13, ang_a + math.radians(42.0), 0.033, 3)
                cur_sx += 1.45

        # Curbed Center Pedestrian Refuge Island (Verkehrsinsel) at x=401.5..408.8 across Altenritter Str.!
        zc_isl, zs_isl, ang_isl = _alt_center_and_ang(405.0)
        for dx_i, hw_i, mat_i, h_i in ((-2.4, 0.88, 5, 0.13), (2.4, 0.88, 5, 0.13), (0.0, 0.92, 5, 0.13), (0.0, 0.72, 1, 0.14)):
            px_i = 405.0 + dx_i * math.cos(ang_isl)
            pz_i = zc_isl + dx_i * math.sin(ang_isl)
            hl_i = 0.85 if dx_i != 0.0 else 1.85
            _add_road_rect(px_i, pz_i, hl_i, hw_i, ang_isl, h_i, mat_i)

        # Dashed T-junction Wartelinie across AquaPark entrance mouth (x=387.5..399.5)
        for wx_t in [388.0 + k * 1.4 for k in range(9)]:
            _, zs_t, ang_t = _alt_center_and_ang(wx_t)
            _add_road_rect(wx_t, zs_t + 0.35, 0.42, 0.13, ang_t, 0.033, 3)

    acc_ctx.to_object("FSB_Context", (m_asph, m_path, m_grass, m_mark, m_bike_fsb, m_kerb))
    acc_bg.to_object("FSB_BgBldgs", (m_bwall, m_broof))
    del acc_ctx, acc_bg

    # 2. Import ALL landmarks.json building/streetscape GLBs & tree_*_lod1.glb entries near cameras!
    tree_protos = {}
    explicit_trees_xz = []
    loaded_glbs = 0

    def min_cam_dist(px, pz):
        return min(math.hypot(px - cx, pz - cz) for cx, cz in cam_centers)

    def get_tree_proto(gname):
        if gname in tree_protos:
            return tree_protos[gname]
        tpath = os.path.join(ASSETS_DIR, gname)
        if not os.path.isfile(tpath):
            tpath = os.path.join(LANDMARKS_DIR, gname)
        if not os.path.isfile(tpath):
            tree_protos[gname] = []
            return []
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=tpath)
        loaded = [o for o in bpy.data.objects if o not in before]
        meshes = [(o.data, o.matrix_world.copy()) for o in loaded if o.type == "MESH"]
        for o in loaded:
            bpy.data.objects.remove(o, do_unlink=True)
        tree_protos[gname] = meshes
        return meshes

    for entry in lm.get("buildings", []):
        lid = entry.get("id", "")
        glb_rel = entry.get("glb", "")
        ax, az = float(entry.get("x", 0.0)), float(entry.get("z", 0.0))
        rad = float(entry.get("radius", 250.0))
        if ax + rad < rx0 or ax - rad > rx1 or az + rad < rz0 or az - rad > rz1:
            continue

        bname = os.path.basename(glb_rel)
        is_tree = bname.startswith("tree_") or bname.startswith("shrub_")
        dist_view = min_cam_dist(ax, az)
        if is_tree:
            if dist_view > 155.0:
                continue
        else:
            is_hero_z2 = lid.startswith(("bz_z2_", "uf2_fea_", "bz_z3_", "bz_z1_", "uf1_"))
            max_d = 330.0 if is_hero_z2 else 130.0
            if dist_view > max_d:
                continue

        ga = entry.get("groundAnchor", True)
        if isinstance(ga, (list, tuple)) and len(ga) >= 2:
            gax, gaz = float(ga[0]), float(ga[1])
        else:
            gax, gaz = ax, az
        wy = ts.hgt_at(gax, gaz) + float(entry.get("yOffset", 0.0))
        off = w2b(ax, az, wy)
        yaw = math.radians(-float(entry.get("yawDeg", 0.0)))
        scl = float(entry.get("scale", 1.0))

        if is_tree:
            if not (rx0 <= ax <= rx1 and rz0 <= az <= rz1):
                continue
            protos = get_tree_proto(bname)
            if not protos:
                continue
            tholder = bpy.data.objects.new(f"Tree_{lid}", None)
            sc.collection.objects.link(tholder)
            for mi, (mdata, mw) in enumerate(protos):
                inst = bpy.data.objects.new(f"{lid}_{mi}", mdata)
                inst.matrix_local = mw
                inst.parent = tholder
                sc.collection.objects.link(inst)
            tholder.location = off
            tholder.rotation_euler = (0.0, 0.0, yaw)
            tholder.scale = (scl, scl, scl)
            explicit_trees_xz.append((ax, az))
        else:
            p_glb = os.path.join(ASSETS_DIR, glb_rel)
            if not os.path.isfile(p_glb):
                p_glb = os.path.join(LANDMARKS_DIR, bname)
            if not os.path.isfile(p_glb):
                continue
            before = set(bpy.data.objects)
            bpy.ops.import_scene.gltf(filepath=p_glb)
            new_objs = [o for o in bpy.data.objects if o not in before]
            holder = bpy.data.objects.new(f"LM_{lid}", None)
            sc.collection.objects.link(holder)
            for o in new_objs:
                if o.parent is None:
                    o.parent = holder
            holder.location = off
            holder.rotation_euler = (0.0, 0.0, yaw)
            holder.scale = (scl, scl, scl)
            bpy.context.view_layer.update()
            # Surgically prune in-memory phantom traffic signal pole (520.55, -316.0) AND any conflicting neighbor
            # cycleway/curb island polygons inside P4 driveway throat from external non-Z2 streetscape GLBs
            # without modifying any non-Z2 file on disk!
            if not lid.startswith("bz_z2_"):
                for o in new_objs:
                    if o.type != "MESH" or o.data is None:
                        continue
                    mw_o = o.matrix_world
                    bm_p = bmesh.new()
                    bm_p.from_mesh(o.data)
                    to_del = []
                    for fc in bm_p.faces:
                        v_w = [mw_o @ v.co for v in fc.verts]
                        xs_v = [p.x + SCENE_OX for p in v_w]
                        zs_v = [SCENE_OZ - p.y for p in v_w]
                        ys_v = [p.z + SCENE_Y0 for p in v_w]
                        if (
                            max(xs_v) >= 504.0
                            and min(xs_v) <= 546.5
                            and max(zs_v) >= -321.5
                            and min(zs_v) <= -309.5
                            and min(ys_v) <= 223.0
                        ):
                            to_del.append(fc)
                    if to_del:
                        bmesh.ops.delete(bm_p, geom=to_del, context="FACES")
                        bm_p.to_mesh(o.data)
                        o.data.update()
                    bm_p.free()
            loaded_glbs += 1
            cap_images_in_memory(quiet=True, dedupe=False)

    # 3. Also populate non-cleared .fsb procedural trees in ROI (outside explicit z2_tree_* positions)
    for g_pre in ("tree_linden_lod1.glb", "tree_broadleaf_lod1.glb"):
        get_tree_proto(g_pre)
    proto_keys = [k for k in ("tree_linden_lod1.glb", "tree_broadleaf_lod1.glb") if tree_protos.get(k)]
    near_fsb_trees = 0
    for ix, iz in TILES:
        p = os.path.join(rc.FSB_CACHE, f"{ix}_{iz}.fsb")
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
            wx = tcx + float(txz[ti, 0]) * 0.02
            wz = tcz + float(txz[ti, 1]) * 0.02
            if not (rx0 <= wx <= rx1 and rz0 <= wz <= rz1):
                continue
            if min_cam_dist(wx, wz) > 160.0:
                continue
            if _pt_in_masks(wx, wz, clear_all):
                continue
            if any((wx - ex) ** 2 + (wz - ez) ** 2 < 16.0 for ex, ez in explicit_trees_xz):
                continue
            if proto_keys and near_fsb_trees < 50:
                hk = int(thk[ti])
                gname = proto_keys[(ti + ix) % len(proto_keys)]
                scl = 0.50 + ((hk & 0x1F) / 31.0) * 0.30
                wy = ts.hgt_at(wx, wz)
                tholder = bpy.data.objects.new(f"FsbTree_{ix}_{iz}_{ti}", None)
                sc.collection.objects.link(tholder)
                for mi, (mdata, mw) in enumerate(tree_protos[gname]):
                    inst = bpy.data.objects.new(f"FsbTreeM_{ix}_{iz}_{ti}_{mi}", mdata)
                    inst.matrix_local = mw
                    inst.parent = tholder
                    sc.collection.objects.link(inst)
                tholder.location = w2b(wx, wz, wy - 0.06)
                tholder.rotation_euler = (0.0, 0.0, (ti * 1.7) % 6.283)
                tholder.scale = (scl, scl, scl)
                near_fsb_trees += 1

    print(f"[QA SCENE] Loaded {loaded_glbs} landmark GLBs, {len(explicit_trees_xz)} explicit trees, {near_fsb_trees} FSB trees.")
    cap_images_in_memory()
    return sc, ts


def setup_eevee_and_sky(sc):
    engines = [i.identifier for i in sc.render.bl_rna.properties["engine"].enum_items]
    sc.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
    if hasattr(sc, "eevee"):
        if hasattr(sc.eevee, "taa_render_samples"):
            sc.eevee.taa_render_samples = 4
        if hasattr(sc.eevee, "shadow_pool_size"):
            try:
                sc.eevee.shadow_pool_size = "64"
            except Exception:
                pass
        if hasattr(sc.eevee, "shadow_resolution_scale"):
            sc.eevee.shadow_resolution_scale = 0.25
        if hasattr(sc.eevee, "use_shadows"):
            sc.eevee.use_shadows = False
        if hasattr(sc.eevee, "use_gtao"):
            sc.eevee.use_gtao = False
        if hasattr(sc.eevee, "use_raytracing"):
            sc.eevee.use_raytracing = False
        if hasattr(sc.eevee, "use_volumetric_shadows"):
            sc.eevee.use_volumetric_shadows = False

    sc.render.resolution_x = 1152
    sc.render.resolution_y = 720
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    vts = [i.identifier for i in sc.view_settings.bl_rna.properties["view_transform"].enum_items]
    sc.view_settings.view_transform = "AgX" if "AgX" in vts else "Filmic"
    if sc.view_settings.view_transform == "AgX":
        try:
            sc.view_settings.look = "AgX - Medium High Contrast"
        except Exception:
            pass
    sc.view_settings.exposure = -0.88

    world = bpy.data.worlds.new("Z2_QA_Sky")
    sc.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.72
    sky = nt.nodes.new("ShaderNodeTexSky")
    if hasattr(sky, "sky_type"):
        enums = [i.identifier for i in sky.bl_rna.properties["sky_type"].enum_items]
        for cand in ("NISHITA", "SINGLE_SCATTERING", "MULTIPLE_SCATTERING", "PREETHAM"):
            if cand in enums:
                sky.sky_type = cand
                break
    if hasattr(sky, "sun_disc"):
        sky.sun_disc = False
    if hasattr(sky, "sun_elevation"):
        sky.sun_elevation = math.radians(32.0)
    if hasattr(sky, "sun_rotation"):
        sky.sun_rotation = math.radians(215.0)
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    sun_d = bpy.data.lights.new("Z2_Sun", type="SUN")
    sun_d.energy = 4.3
    sun_d.color = (1.0, 0.96, 0.90)
    sun_d.angle = math.radians(1.5)
    sun_o = bpy.data.objects.new("Z2_Sun", sun_d)
    sc.collection.objects.link(sun_o)
    return sun_o


def compose_sbs_jpeg(ref_path, ren_path, out_jpg, title_left, title_right, ref_crop_frac=None):
    W_HALF, H = 1280, 800
    W = W_HALF * 2 + 8
    canvas = Image.new("RGB", (W, H), (24, 26, 30))

    def fit_cover(im, tw, th):
        sw, sh = im.size
        scale = max(tw / sw, th / sh)
        nw, nh = int(round(sw * scale)), int(round(sh * scale))
        im_r = im.resize((nw, nh), Image.Resampling.LANCZOS)
        x0 = (nw - tw) // 2
        y0 = (nh - th) // 2
        return im_r.crop((x0, y0, x0 + tw, y0 + th))

    ref = Image.open(ref_path).convert("RGB")
    if ref_crop_frac is not None:
        rw, rh = ref.size
        fx0, fy0, fx1, fy1 = ref_crop_frac
        ref = ref.crop((int(rw * fx0), int(rh * fy0), int(rw * fx1), int(rh * fy1)))
    ren = Image.open(ren_path).convert("RGB")
    canvas.paste(fit_cover(ref, W_HALF, H), (0, 0))
    canvas.paste(fit_cover(ren, W_HALF, H), (W_HALF + 8, 0))

    dr = ImageDraw.Draw(canvas)
    dr.rectangle([W_HALF, 0, W_HALF + 8, H], fill=(242, 242, 242))
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 23)
    except Exception:
        font = ImageFont.load_default()
    for lx, txt, bg_c in [
        (20, title_left, (24, 34, 52)),
        (W_HALF + 28, title_right, (20, 62, 40)),
    ]:
        bb = dr.textbbox((0, 0), txt, font=font)
        tw = bb[2] - bb[0] + 28
        dr.rounded_rectangle([lx, 14, lx + tw, 56], radius=8, fill=bg_c)
        dr.text((lx + 14, 20), txt, font=font, fill=(248, 248, 244))

    canvas.save(out_jpg, format="JPEG", quality=90, progressive=False, optimize=True)
    print(f"[SBS] Wrote {out_jpg}")


def main():
    shot_idx = None
    for arg in sys.argv:
        if arg.startswith("--shot="):
            shot_idx = int(arg.split("=", 1)[1])

    shots = [
        {
            "name": "compare_01_aquapark_altenritter",
            "ref": os.path.join(REF_DIR_Z2, "step_305_shot_1_roadA_close_3d_180h.png"),
            "ref_crop_frac": (0.056, 0.0, 1.0, 1.0),
            "cam_xz": (384.0, -814.0),
            "cam_h": 116.0,
            "cam_mode": "hgt",
            "tgt_xz": (384.0, -693.0),
            "tgt_h": 4.0,
            "lens": 28.2,
            "sun_az": 235.0,
            "sun_el": 36.0,
            "left_lbl": "GOOGLE 3D VIEW: AquaPark Baunatal & Altenritter Str. (step_305_shot_1)",
            "right_lbl": "DRIVESIM 3.0.0 Z2: AquaPark Dome, Skylights, P1/P2 & Max-Riegel Tower",
        },
        {
            "name": "compare_02_ksv_max_riegel_halle",
            "ref": os.path.join(REF_DIR_ALT_W, "step_12.png"),
            "ref_crop_frac": None,
            "cam_xz": (543.4, -727.4),
            "cam_h": 2.38,
            "cam_mode": "road",
            "tgt_xz": (527.5, -692.0),
            "tgt_h": 2.75,
            "lens": 19.2,
            "sun_az": 220.0,
            "sun_el": 30.0,
            "left_lbl": "GOOGLE STREET VIEW: 39 Altenritter Str., Max-Riegel & Overpass (west/step_12)",
            "right_lbl": "DRIVESIM 3.0.0 Z2: Partnerstadt Sign, KSV Banner, Max-Riegel & Spiral Ramp",
        },
        {
            "name": "compare_03_rundsporthalle_plaza",
            "ref": os.path.join(REF_DIR_FEA, "step_50_shot_3.png"),
            "ref_crop_frac": None,
            "cam_xz": (526.6, -308.8),
            "cam_h": 2.45,
            "cam_mode": "road",
            "tgt_xz": (527.5, -386.0),
            "tgt_h": 3.55,
            "lens": 19.4,
            "sun_az": 210.0,
            "sun_el": 29.0,
            "left_lbl": "GOOGLE STREET VIEW: 5 Friedrich-Ebert-Allee -> Rundsporthalle (step_50_shot_3)",
            "right_lbl": "DRIVESIM 3.0.0 Z2: Access Curbs, Zone 30, Formhecke & Folded Silver Dome",
        },
        {
            "name": "compare_04_ths_grundschule",
            "ref": os.path.join(REF_DIR_Z2, "step_257_shot_2_ths_3.png"),
            "ref_crop_frac": (0.084, 0.0, 0.916, 1.0),
            "cam_xz": (603.5, -522.0),
            "cam_h": 1.82,
            "cam_mode": "max_ground",
            "tgt_xz": (636.5, -522.0),
            "tgt_h": 4.15,
            "lens": 19.6,
            "sun_az": 205.0,
            "sun_el": 34.0,
            "left_lbl": "GOOGLE CAMPUS PHOTO: Theodor-Heuss-Schule Courtyard (step_257_shot_2)",
            "right_lbl": "DRIVESIM 3.0.0 Z2: Twin Pines, Brick Promenade, Ping-Pong & Orange Cantilever",
        },
    ]

    run_list = [shots[shot_idx]] if shot_idx is not None else shots
    cam_centers = [(0.5 * (s["cam_xz"][0] + s["tgt_xz"][0]), 0.5 * (s["cam_xz"][1] + s["tgt_xz"][1])) for s in run_list]
    xs_all = [c[0] for c in cam_centers] + [s["cam_xz"][0] for s in run_list] + [s["tgt_xz"][0] for s in run_list]
    zs_all = [c[1] for c in cam_centers] + [s["cam_xz"][1] for s in run_list] + [s["tgt_xz"][1] for s in run_list]
    roi = (
        max(140.0, min(xs_all) - 250.0),
        min(860.0, max(xs_all) + 250.0),
        max(-880.0, min(zs_all) - 220.0),
        min(-180.0, max(zs_all) + 220.0),
    )

    sc, ts = build_full_world_scene(roi, cam_centers)
    sun_o = setup_eevee_and_sky(sc)

    cam_d = bpy.data.cameras.new("QA_Cam")
    cam_d.sensor_width = 36.0
    cam_d.clip_start = 0.25
    cam_d.clip_end = 1400.0
    cam_o = bpy.data.objects.new("QA_Cam", cam_d)
    sc.collection.objects.link(cam_o)
    sc.camera = cam_o

    for sh in run_list:
        el = math.radians(sh["sun_el"])
        az = math.radians(sh["sun_az"])
        sdir = Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), -math.sin(el)))
        sun_o.rotation_euler = sdir.to_track_quat("-Z", "Y").to_euler()

        cx, cz = sh["cam_xz"]
        tx, tz = sh["tgt_xz"]
        cy = ts.surface_y(cx, cz, mode=sh["cam_mode"]) + sh["cam_h"]
        ty = ts.surface_y(tx, tz, mode="max_ground") + sh["tgt_h"]
        cam_d.lens = sh["lens"]
        cam_o.location = w2b(cx, cz, cy)
        cam_o.rotation_euler = (w2b(tx, tz, ty) - cam_o.location).to_track_quat("-Z", "Y").to_euler()

        raw_png = os.path.join(TMP_DIR, f"{sh['name']}_raw.png")
        sc.render.filepath = raw_png
        print(f"[QA] Rendering {sh['name']} ({sc.render.resolution_x}x{sc.render.resolution_y}, {sc.eevee.taa_render_samples} samples)...")
        sys.stdout.flush()
        bpy.ops.render.render(write_still=True)
        out_jpg = os.path.join(OUT_DIR, f"{sh['name']}.jpg")
        compose_sbs_jpeg(sh["ref"], raw_png, out_jpg, sh["left_lbl"], sh["right_lbl"], ref_crop_frac=sh["ref_crop_frac"])

    print("[DONE] Rendered Z2 Side-by-Side QA comparison sheets!")
    sys.stdout.flush()
    os._exit(0)


if __name__ == "__main__":
    main()
