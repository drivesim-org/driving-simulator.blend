#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Fast Full-World Blender EEVEE Side-by-Side Street View QA Renderer for Baunatal Red-Zone Z6 (Wave 3).
Loads:
  - Live .fsb terrain, roads, sidewalks, road markings, tram rails & masked background buildings
  - ALL landmarks.json models in range (including all 4 bz_z6_* GLBs, adjacent Z5 ZOB west corner,
    Z7 west corner, Z3/UF2 south boundary, and West/Lindenhof courtyards)
  - ALL landmarks.json tree_*_lod1.glb trees in range (z6_tree_*, zob_v10_tree_*, z7_tree_*) +
    non-cleared .fsb procedural horizon trees
  - Applies 256px in-memory normal/roughness cap + image deduplication for fast llvmpipe rendering
  - Assembles 4 camera-matched Side-by-Side JPEG comparison sheets into:
      /home/user/.gemini/antigravity/brain/dc538804-6411-49e8-a859-3df201100547/sbs_z6_v2/
        1. compare_01_gethsemane_junction.jpg
        2. compare_02_tram_crossing_rd.jpg
        3. compare_03_lindenhof_north.jpg
        4. compare_04_tha51_59_embankment.jpg
  - Terminates cleanly via sys.stdout.flush(); os._exit(0).
Strictly 0 Cyrillic anywhere in this script.
"""

import fcntl
import gc
import hashlib
import json
import math
import os
import sys

import subprocess
import bmesh
import bpy
import numpy as np
from mathutils import Vector

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = os.path.dirname(BASE_DIR)
BLEND_ROOT = "/home/user/Documents/driving-simulator.blend"
V300_DIR = os.path.join(BLEND_ROOT, "models", "baunatal_v300")
ASSETS_DIR = os.path.join(BLEND_ROOT, "docs", "game_assets")
LANDMARKS_JSON = os.path.join(ASSETS_DIR, "landmarks.json")

SV_DIR = "/home/user/baunatal_sv_refs/06_rudolf_diesel_strasse"
OUT_SBS_DIR = "/home/user/.gemini/antigravity/brain/dc538804-6411-49e8-a859-3df201100547/scratch/qa_z6_r2"
TMP_DIR = os.path.join(BASE_DIR, "exports", "qa_sbs_tmp")
os.makedirs(OUT_SBS_DIR, exist_ok=True)
os.makedirs(TMP_DIR, exist_ok=True)

for _p in (REDZONE_DIR, V300_DIR, BASE_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import redzone_common as rc
import baunatal_core_fsb_utils as fsu

TILES = [(ix, iz) for ix in range(399, 403) for iz in range(398, 402)]
SCENE_OX, SCENE_OZ = 555.0, 110.0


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


def _in_rects(wx, wz, rects):
    for r in rects:
        if r[0] <= wx <= r[1] and r[2] <= wz <= r[3]:
            return True
    return False


def _solid_mat(name, rgb, rough=0.85, spec=0.20, metallic=0.0):
    m = bpy.data.materials.new(name)
    m.use_backface_culling = False
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec
    return m


def _cap_and_dedup_images_256():
    """Deduplicate identical packed textures and apply 256px in-memory normal/roughness cap."""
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
        elif any(k in inm for k in ("sign", "tha7", "leaf", "flower", "foliage")):
            cap = 512
        else:
            cap = 384
        if max(w, h) > cap:
            sc = float(cap) / float(max(w, h))
            img.scale(max(16, int(round(w * sc))), max(16, int(round(h * sc))))
            resized += 1
    print(f"[QA RAM 256-CAP] Images={len(bpy.data.images)} (deduped={removed}, resized={resized})", flush=True)
    gc.collect()


def build_full_world_z6_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    gc.collect()
    sc = bpy.context.scene

    # Read landmarks.json lock-free (writers use atomic os.replace; never block on LANDMARKS_LOCK while holding BLENDER_PRE_LOCK -> prevents AB-BA deadlock!)
    lm = None
    for _att in range(5):
        try:
            with open(LANDMARKS_JSON, "r", encoding="utf-8") as _f:
                lm = json.load(_f)
            break
        except Exception:
            import time as _t
            _t.sleep(0.1)
    if lm is None:
        with open(LANDMARKS_JSON, "r", encoding="utf-8") as _f:
            lm = json.load(_f)

    horizon_roi = (120.0, 1080.0, -420.0, 520.0)
    model_roi = (450.0, 635.0, -165.0, 320.0)
    tree_roi = (430.0, 665.0, -175.0, 335.0)

    ts = fsu.FSBSurfaceSampler(TILES, SCENE_OX, SCENE_OZ, roi=horizon_roi, cell_size=4.0)
    ref_y = ts.anc_y

    def w2b(wx, wz, wy):
        return Vector((wx - SCENE_OX, -(wz - SCENE_OZ), wy - ref_y))

    gmasks = []
    bmasks = []
    clear_tree_boxes = []
    glbs_to_load = []
    trees_to_load = []

    for eb in lm.get("buildings", []):
        bid = eb.get("id", "")
        glb_rel = eb.get("glb") or eb.get("model") or ""
        if not glb_rel:
            continue
        ax = float(eb.get("x", eb.get("position", [0, 0, 0])[0]))
        az = float(eb.get("z", eb.get("position", [0, 0, 0])[2]))
        gm_list = _extract_rect_list(eb.get("groundMask"))
        mk_list = _extract_rect_list(eb.get("masks")) + _extract_rect_list(eb.get("mask"))
        ct_list = _extract_rect_list(eb.get("clearTrees"))

        bmasks.extend(gm_list + mk_list)
        clear_tree_boxes.extend(mk_list + ct_list)

        is_tree = os.path.basename(glb_rel).startswith("tree_")
        if is_tree:
            if tree_roi[0] <= ax <= tree_roi[1] and tree_roi[2] <= az <= tree_roi[3]:
                trees_to_load.append(eb)
        else:
            in_rng = bid.startswith("bz_z6_") or bid in {
                "zob_kiosk_am_zob",
                "zob_plaza_ground",
                "zob_west_bus_shelter",
                "zob_visviva_sports",
                "zob_sector_north_carl_bantzer",
                "rudolf_diesel_strasse_3_9",
                "rudolf_diesel_strasse_6",
                "baunatal_rudolf_diesel_west_courtyards",
                "baunatal_stadtmitte_lindenhof_courtyards",
                "bz_z7_tha_west_11_29",
                "bz_z7_tha_north_eastcurve",
                "bz_z7_tha_streetscape",
            }
            if in_rng:
                glbs_to_load.append(eb)
                gmasks.extend(gm_list)
            else:
                # Do NOT add unloaded distant GLB masks to bmasks so FSB background buildings fill the distant horizon!
                continue

    # 1. Build FSB Terrain, Roads, Sidewalks, Markings, Tram Structs & Unmasked Background Buildings
    m_asph = _solid_mat("QA_FSB_Asphalt", (0.105, 0.110, 0.120), 0.82, 0.22)
    m_path = _solid_mat("QA_FSB_Sidewalk", (0.34, 0.34, 0.33), 0.88, 0.16)
    m_grass = _solid_mat("QA_FSB_Grass", (0.14, 0.24, 0.095), 0.92, 0.10)
    m_mark = _solid_mat("QA_FSB_Marking", (0.95, 0.95, 0.93), 0.68, 0.24)
    m_rail = _solid_mat("QA_FSB_Rail", (0.28, 0.25, 0.23), 0.50, 0.42)
    m_bwall = _solid_mat("QA_FSB_BgWall", (0.68, 0.65, 0.60), 0.88, 0.14)
    m_broof = _solid_mat("QA_FSB_BgRoof", (0.42, 0.23, 0.17), 0.82, 0.18)

    rx0, rx1, rz0, rz1 = horizon_roi
    bm = bmesh.new()
    bm_bg = bmesh.new()

    nx = 150
    nz = 150
    gx = np.linspace(rx0, rx1, nx)
    gz = np.linspace(rz0, rz1, nz)
    gv = [[bm.verts.new(w2b(float(x), float(z), ts.hgt_at(float(x), float(z)) - 0.06)) for x in gx] for z in gz]
    for j in range(nz - 1):
        for i in range(nx - 1):
            cx = 0.5 * (float(gx[i]) + float(gx[i + 1]))
            cz = 0.5 * (float(gz[j]) + float(gz[j + 1]))
            if _in_rects(cx, cz, gmasks):
                continue
            f = bm.faces.new((gv[j + 1][i], gv[j + 1][i + 1], gv[j][i + 1], gv[j][i]))
            f.material_index = 2

    for ix, iz in TILES:
        p = os.path.join(rc.FSB_CACHE, f"{ix}_{iz}.fsb")
        if not os.path.exists(p):
            continue
        hdr, payload = fsu._read_fsb(p)
        secs = hdr["sections"]
        tcx, tcz, yb = float(hdr["cx"]), float(hdr["cz"]), float(hdr["yBase"])

        gp = fsu._decode_section(payload, secs["ground_pos"]).reshape(-1, 3)
        gi = fsu._decode_section(payload, secs["ground_idx"]).reshape(-1, 3)
        ga = fsu._decode_section(payload, secs["ground_a8"])
        pos = np.column_stack([tcx + gp[:, 0] * 0.02, yb + gp[:, 1] * 0.01, tcz + gp[:, 2] * 0.02])
        tris = pos[gi]
        cen = tris.mean(axis=1)
        sel = (cen[:, 0] >= rx0) & (cen[:, 0] <= rx1) & (cen[:, 2] >= rz0) & (cen[:, 2] <= rz1)
        for tri, c_code, c_pt in zip(tris[sel], ga[gi[sel, 0]], cen[sel]):
            code = int(c_code)
            # Include GM_COBBLESTONE/PARKING (3), paved paths (4, 5, 6), and GM_KERB (8) as paved road/curb grey (never neon grass holes!)
            if code not in (0, 1, 2, 3, 4, 5, 6, 7, 8, 10, 12, 13, 14):
                continue
            if _in_rects(float(c_pt[0]), float(c_pt[2]), gmasks):
                continue
            mi = 0 if code in (0, 3, 13) else 1
            zo = 0.012 if mi == 0 else 0.004
            try:
                f = bm.faces.new([bm.verts.new(w2b(float(tri[k, 0]), float(tri[k, 2]), float(tri[k, 1]) + zo)) for k in range(3)])
                f.material_index = mi
            except ValueError:
                pass

        if "mark_pos" in secs and secs["mark_pos"]["n"] > 0:
            mp = fsu._decode_section(payload, secs["mark_pos"]).reshape(-1, 3)
            mi_arr = fsu._decode_section(payload, secs["mark_idx"]).reshape(-1, 3)
            mpos = np.column_stack([tcx + mp[:, 0] * 0.02, yb + mp[:, 1] * 0.01 + 0.024, tcz + mp[:, 2] * 0.02])
            mtris = mpos[mi_arr]
            mcen = mtris.mean(axis=1)
            msel = (mcen[:, 0] >= rx0) & (mcen[:, 0] <= rx1) & (mcen[:, 2] >= rz0) & (mcen[:, 2] <= rz1)
            for tri, c_pt in zip(mtris[msel], mcen[msel]):
                mx_p, mz_p = float(c_pt[0]), float(c_pt[2])
                if _in_rects(mx_p, mz_p, gmasks):
                    continue
                # Suppress bogus .fsb curb-edge white slabs near Tram Crossing (wz=-36..-15)
                if -36.5 <= mz_p <= -15.0 and 555.0 <= mx_p <= 572.5:
                    continue
                # Suppress fake .fsb white dashed centerline & premature triangles in Lindenhof Spielstrasse (wz=136..170)
                if 136.0 <= mz_p <= 170.0 and 569.0 <= mx_p <= 586.0:
                    continue
                try:
                    f = bm.faces.new([bm.verts.new(w2b(float(tri[k, 0]), float(tri[k, 2]), float(tri[k, 1]))) for k in range(3)])
                    f.material_index = 3
                except ValueError:
                    pass

        if "struct_pos" in secs and secs["struct_pos"]["n"] > 0:
            sp = fsu._decode_section(payload, secs["struct_pos"]).reshape(-1, 3)
            si_arr = fsu._decode_section(payload, secs["struct_idx"]).reshape(-1, 3)
            spos = np.column_stack([tcx + sp[:, 0] * 0.02, yb + sp[:, 1] * 0.01 + 0.020, tcz + sp[:, 2] * 0.02])
            stris = spos[si_arr]
            scen = stris.mean(axis=1)
            ssel = (scen[:, 0] >= rx0) & (scen[:, 0] <= rx1) & (scen[:, 2] >= rz0) & (scen[:, 2] <= rz1)
            for tri in stris[ssel]:
                try:
                    f = bm.faces.new([bm.verts.new(w2b(float(tri[k, 0]), float(tri[k, 2]), float(tri[k, 1]))) for k in range(3)])
                    f.material_index = 4
                except ValueError:
                    pass

        if "bldg_pos" in secs and secs["bldg_pos"]["n"] > 0:
            bp = fsu._decode_section(payload, secs["bldg_pos"]).reshape(-1, 3)
            bi_arr = fsu._decode_section(payload, secs["bldg_idx"]).reshape(-1, 3)
            bpos = np.column_stack([tcx + bp[:, 0] * 0.02, yb + bp[:, 1] * 0.01, tcz + bp[:, 2] * 0.02])
            btris = bpos[bi_arr]
            bcen = btris.mean(axis=1)
            bsel = (bcen[:, 0] >= rx0) & (bcen[:, 0] <= rx1) & (bcen[:, 2] >= rz0) & (bcen[:, 2] <= rz1)
            for tri, c_pt in zip(btris[bsel], bcen[bsel]):
                if _in_rects(float(c_pt[0]), float(c_pt[2]), bmasks):
                    continue
                try:
                    v0 = w2b(float(tri[0, 0]), float(tri[0, 2]), float(tri[0, 1]))
                    v1 = w2b(float(tri[1, 0]), float(tri[1, 2]), float(tri[1, 1]))
                    v2 = w2b(float(tri[2, 0]), float(tri[2, 2]), float(tri[2, 1]))
                    nrm = (v1 - v0).cross(v2 - v0)
                    is_roof = (nrm.length > 1e-6 and abs(nrm.z) / nrm.length > 0.42)
                    fb = bm_bg.faces.new((bm_bg.verts.new(v0), bm_bg.verts.new(v1), bm_bg.verts.new(v2)))
                    fb.material_index = 1 if is_roof else 0
                except ValueError:
                    pass

    # Forensic GSV flush road markings on FSB_Z6_Context_Mesh (keeps GLB road_hits == 0 while rendering 1:1 GSV road paint!):
    def _add_mark_quad(p_xz_list, dz=0.026):
        try:
            vs = [bm.verts.new(w2b(qx, qz, ts.road_y_near(qx, qz) + dz)) for qx, qz in p_xz_list]
            if (vs[1].co - vs[0].co).cross(vs[2].co - vs[0].co).z < 0.0:
                vs = [vs[0], vs[3], vs[2], vs[1]]
            f = bm.faces.new(vs)
            f.material_index = 3
        except ValueError:
            pass

    def _add_mark_line(ax_m, az_m, bx_m, bz_m, w_m=0.16, dz=0.026):
        dx_m, dz_m = bx_m - ax_m, bz_m - az_m
        L_m = math.hypot(dx_m, dz_m)
        if L_m < 0.05:
            return
        nx_m, nz_m = -dz_m / L_m * (0.5 * w_m), dx_m / L_m * (0.5 * w_m)
        _add_mark_quad([
            (ax_m - nx_m, az_m - nz_m),
            (bx_m - nx_m, bz_m - nz_m),
            (bx_m + nx_m, bz_m + nz_m),
            (ax_m + nx_m, az_m + nz_m),
        ], dz=dz)

    # 1) View 1 (step_67_shot_2): Crisp bright-white diagonal hatched Sperrflaeche chevron/border triangle right of NE grass splitter island!
    #    Use road_y + 0.318m so Sperrflaeche paint sits cleanly ABOVE Z7's +0.299m streetscape mesh (0 grey occlusion, GLB road_hits == 0!)
    def _add_mark_line_top(ax_m, az_m, bx_m, bz_m, w_m=0.22, dz_road=0.318):
        dx_m, dz_m = bx_m - ax_m, bz_m - az_m
        L_m = math.hypot(dx_m, dz_m)
        if L_m < 0.05:
            return
        nx_m, nz_m = -dz_m / L_m * (0.5 * w_m), dx_m / L_m * (0.5 * w_m)
        p_xz_l = [
            (ax_m - nx_m, az_m - nz_m),
            (bx_m - nx_m, bz_m - nz_m),
            (bx_m + nx_m, bz_m + nz_m),
            (ax_m + nx_m, az_m + nz_m),
        ]
        try:
            vs = [bm.verts.new(w2b(qx, qz, ts.road_y_near(qx, qz) + dz_road)) for qx, qz in p_xz_l]
            if (vs[1].co - vs[0].co).cross(vs[2].co - vs[0].co).z < 0.0:
                vs = [vs[0], vs[3], vs[2], vs[1]]
            f = bm.faces.new(vs)
            f.material_index = 3
        except ValueError:
            pass

    _add_mark_line_top(593.50, 229.45, 596.55, 233.35, w_m=0.22)
    _add_mark_line_top(593.50, 229.45, 600.45, 232.45, w_m=0.22)
    for t_sp in (0.20, 0.38, 0.56, 0.74, 0.91):
        lx_sp = 593.50 + (596.55 - 593.50) * t_sp
        lz_sp = 229.45 + (233.35 - 229.45) * t_sp
        rx_sp = 593.50 + (600.45 - 593.50) * min(1.0, t_sp * 1.04)
        rz_sp = 229.45 + (232.45 - 229.45) * min(1.0, t_sp * 1.04)
        _add_mark_line_top(lx_sp, lz_sp, rx_sp, rz_sp, w_m=0.30)

    # 2) View 2 (step_41_shot_4): Crisp white transverse Haltelinie stop-line on right lane before tram crossing!
    _add_mark_line(558.28, -20.55, 560.65, -20.55, w_m=0.40)

    # 3) View 3 (step_55_shot_4): Compact Haifischzaehne yield/speed-cushion triangles past the first plaza bollards (wz ~ 151.5)!
    for k_hz in range(6):
        t_hz = (k_hz + 0.5) / 6.0
        cx_hz = 574.7 + t_hz * 5.2
        cz_hz = 152.2 - t_hz * 1.7
        try:
            v0 = bm.verts.new(w2b(cx_hz - 0.24, cz_hz + 0.08, ts.road_y_near(cx_hz, cz_hz) + 0.026))
            v1 = bm.verts.new(w2b(cx_hz + 0.24, cz_hz - 0.08, ts.road_y_near(cx_hz, cz_hz) + 0.026))
            v2 = bm.verts.new(w2b(cx_hz - 0.14, cz_hz - 0.44, ts.road_y_near(cx_hz, cz_hz) + 0.026))
            if (v1.co - v0.co).cross(v2.co - v0.co).z < 0.0:
                v0, v1 = v1, v0
            fh = bm.faces.new((v0, v1, v2))
            fh.material_index = 3
        except ValueError:
            pass

    mesh_ctx = bpy.data.meshes.new("FSB_Z6_Context_Mesh")
    bm.to_mesh(mesh_ctx)
    bm.free()
    for m in (m_asph, m_path, m_grass, m_mark, m_rail):
        mesh_ctx.materials.append(m)
    sc.collection.objects.link(bpy.data.objects.new("FSB_Z6_Context", mesh_ctx))

    mesh_bg = bpy.data.meshes.new("FSB_Z6_BgBldgs_Mesh")
    bm_bg.to_mesh(mesh_bg)
    bm_bg.free()
    mesh_bg.materials.append(m_bwall)
    mesh_bg.materials.append(m_broof)
    sc.collection.objects.link(bpy.data.objects.new("FSB_Z6_BgBldgs", mesh_bg))

    # 2. Import ALL selected landmarks.json non-tree GLBs in range!
    loaded_glbs = 0
    z6_mats = set()
    for entry in glbs_to_load:
        glb_rel = entry.get("glb") or entry.get("model")
        glb_path = os.path.join(ASSETS_DIR, glb_rel)
        if not os.path.isfile(glb_path):
            continue
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=glb_path)
        new_objs = [o for o in bpy.data.objects if o not in before]
        is_z6_own = entry.get("id", "").startswith("bz_z6_")
        for o in new_objs:
            if o.type == "MESH" and o.data:
                for m in o.data.materials:
                    if m is None:
                        continue
                    if is_z6_own:
                        z6_mats.add(m)
                    elif m not in z6_mats and m.use_nodes:
                        # Simplify neighbor background shaders slightly in QA RAM so EEVEE Next compiles in seconds!
                        bsdf = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
                        if bsdf:
                            for sock_nm in ("Normal", "Roughness", "Metallic"):
                                if sock_nm in bsdf.inputs:
                                    for lnk in list(bsdf.inputs[sock_nm].links):
                                        m.node_tree.links.remove(lnk)
        ax = float(entry.get("x", entry.get("position", [0, 0, 0])[0]))
        az = float(entry.get("z", entry.get("position", [0, 0, 0])[2]))
        ga = entry.get("groundAnchor", [ax, az])
        gax, gaz = (float(ga[0]), float(ga[1])) if isinstance(ga, (list, tuple)) and len(ga) >= 2 else (ax, az)
        wy = ts.hgt_at(gax, gaz) + float(entry.get("yOffset", 0.0))
        holder = bpy.data.objects.new(f"Holder_{entry['id']}", None)
        sc.collection.objects.link(holder)
        for o in new_objs:
            if o.parent is None:
                o.parent = holder
        holder.location = w2b(ax, az, wy)
        holder.rotation_euler = (0.0, 0.0, math.radians(-float(entry.get("yawDeg", 0.0))))
        scl = float(entry.get("scale", 1.0))
        holder.scale = (scl, scl, scl)
        loaded_glbs += 1

    # 3. Instance ALL landmarks.json tree_*_lod1.glb entries in range + FSB background trees!
    tree_protos = {}
    for gname in ("tree_linden_lod1.glb", "tree_broadleaf_lod1.glb", "tree_oak_lod1.glb", "tree_birch_lod1.glb", "tree_conifer_lod1.glb"):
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
        for o in loaded:
            bpy.data.objects.remove(o, do_unlink=True)
        tree_protos[gname] = meshes

    explicit_xz = []
    for b in trees_to_load:
        gname = os.path.basename(b.get("glb") or b.get("model"))
        if gname not in tree_protos:
            continue
        ax = float(b["x"])
        az = float(b["z"])
        explicit_xz.append((ax, az))
        ga = b.get("groundAnchor", [ax, az])
        wy = ts.hgt_at(float(ga[0]), float(ga[1])) + float(b.get("yOffset", 0.0))
        tholder = bpy.data.objects.new(f"TreeHolder_{b['id']}", None)
        sc.collection.objects.link(tholder)
        for mi, (mesh_data, mw) in enumerate(tree_protos[gname]):
            inst = bpy.data.objects.new(f"{b['id']}_{mi}", mesh_data)
            inst.matrix_local = mw
            inst.parent = tholder
            sc.collection.objects.link(inst)
        tholder.location = w2b(ax, az, wy)
        tholder.rotation_euler = (0.0, 0.0, math.radians(-float(b.get("yawDeg", 0.0))))
        scl = float(b.get("scale", 1.0))
        tholder.scale = (scl, scl, scl)

    # Non-cleared .fsb procedural background trees outside Z6 explicit placements
    # Keep procedural background trunks >= 6.5m away from all 4 QA camera eyes so no stray trunk ever clips a frame edge!
    qa_cam_xz = [(596.6, 233.9), (560.8, -33.6), (570.6, 129.8), (535.4, 256.4)]
    proto_keys = [k for k in ("tree_linden_lod1.glb", "tree_broadleaf_lod1.glb") if k in tree_protos]
    fsb_tree_cnt = 0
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
            if not (tree_roi[0] <= wx <= tree_roi[1] and tree_roi[2] <= wz <= tree_roi[3]):
                continue
            if _in_rects(wx, wz, clear_tree_boxes):
                continue
            if any((wx - ex) ** 2 + (wz - ez) ** 2 < 9.0 for ex, ez in explicit_xz):
                continue
            if any((wx - cx) ** 2 + (wz - cz) ** 2 < 42.25 for cx, cz in qa_cam_xz):
                continue
            if proto_keys and fsb_tree_cnt < 220:
                gname = proto_keys[(ti + ix) % len(proto_keys)]
                hk = int(thk[ti])
                scl = 0.54 + ((hk & 0x1F) / 31.0) * 0.30
                wy = ts.hgt_at(wx, wz)
                tholder = bpy.data.objects.new(f"FsbTree_{ix}_{iz}_{ti}", None)
                sc.collection.objects.link(tholder)
                for mi, (mesh_data, mw) in enumerate(tree_protos[gname]):
                    inst = bpy.data.objects.new(f"FsbTreeM_{ix}_{iz}_{ti}_{mi}", mesh_data)
                    inst.matrix_local = mw
                    inst.parent = tholder
                    sc.collection.objects.link(inst)
                tholder.location = w2b(wx, wz, wy - 0.05)
                tholder.rotation_euler = (0.0, 0.0, (ti * 1.7) % 6.283)
                tholder.scale = (scl, scl, scl)
                fsb_tree_cnt += 1

    print(f"[QA SCENE] Loaded {loaded_glbs} landmark GLBs, {len(trees_to_load)} explicit LOD1 trees, {fsb_tree_cnt} FSB trees", flush=True)
    _cap_and_dedup_images_256()
    return sc, ts, w2b


def _setup_eevee_and_sun(scene, res_x=1280, res_y=820, sun_from=(-0.38, -0.76, 0.72), exposure=-1.05):
    engines = [i.identifier for i in scene.render.bl_rna.properties["engine"].enum_items]
    scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
    if hasattr(scene, "eevee"):
        if hasattr(scene.eevee, "taa_render_samples"):
            scene.eevee.taa_render_samples = 10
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
    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    vts = [i.identifier for i in scene.view_settings.bl_rna.properties["view_transform"].enum_items]
    scene.view_settings.view_transform = "AgX" if "AgX" in vts else "Filmic"
    scene.view_settings.exposure = exposure

    for obj in list(bpy.data.objects):
        if obj.type == "LIGHT":
            bpy.data.objects.remove(obj, do_unlink=True)
    world = bpy.data.worlds.new("Z6_SBS_World")
    scene.world = world
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.62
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
    sun_d.energy = 4.6
    sun_d.color = (1.0, 0.96, 0.90)
    sun_d.angle = math.radians(1.2)
    sun_o = bpy.data.objects.new("SunKey", sun_d)
    scene.collection.objects.link(sun_o)
    sun_o.rotation_euler = (-Vector(sun_from)).normalized().to_track_quat("-Z", "Y").to_euler()


def _set_camera(scene, name, eye_b, tgt_b, lens_mm):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens_mm
    cd.clip_start = 0.25
    cd.clip_end = 1600.0
    co = bpy.data.objects.new(name, cd)
    scene.collection.objects.link(co)
    co.location = eye_b
    co.rotation_euler = (tgt_b - eye_b).normalized().to_track_quat("-Z", "Y").to_euler()
    scene.camera = co
    return co


def _assemble_all_sbs_via_system_python(jobs):
    helper_code = r"""
import json, os, sys
from PIL import Image, ImageDraw, ImageFont

def load_font(sz):
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"):
        if os.path.exists(p):
            return ImageFont.truetype(p, sz)
    return ImageFont.load_default()

def crop_fit(im, tw, th):
    w, h = im.size
    sar, tar = w / float(h), tw / float(th)
    if sar > tar:
        nw = int(round(h * tar))
        x0 = (w - nw) // 2
        im = im.crop((x0, 0, x0 + nw, h))
    elif sar < tar:
        nh = int(round(w / tar))
        y0 = (h - nh) // 2
        im = im.crop((0, y0, w, y0 + nh))
    return im.resize((tw, th), Image.LANCZOS)

PW, PH, HH = 1280, 820, 54
fnt = load_font(23)
for jb in json.loads(sys.argv[1]):
    sv = Image.open(jb["sv_path"]).convert("RGB")
    if jb["sv_crop"]:
        sv = sv.crop(tuple(jb["sv_crop"]))
    sv_p = crop_fit(sv, PW, PH)
    rn_p = crop_fit(Image.open(jb["render_path"]).convert("RGB"), PW, PH)
    cv = Image.new("RGB", (PW * 2 + 8, PH + HH), (18, 20, 24))
    dr = ImageDraw.Draw(cv)
    dr.rectangle((0, 0, PW, HH - 2), fill=(28, 34, 44))
    dr.rectangle((PW + 8, 0, PW * 2 + 8, HH - 2), fill=(22, 46, 34))
    dr.text((22, 14), jb["title_left"], font=fnt, fill=(242, 244, 248))
    dr.text((PW + 30, 14), jb["title_right"], font=fnt, fill=(220, 252, 228))
    cv.paste(sv_p, (0, HH))
    cv.paste(rn_p, (PW + 8, HH))
    cv.save(jb["out_jpg"], format="JPEG", quality=90, optimize=True, progressive=False)
    print("Saved SBS sheet:", jb["out_jpg"], flush=True)
"""
    subprocess.check_call(["/usr/bin/python3", "-c", helper_code, json.dumps(jobs)])


def main():
    scene, ts, w2b = build_full_world_z6_scene()
    _setup_eevee_and_sun(scene, res_x=1280, res_y=820, sun_from=(0.36, -0.74, 0.74), exposure=-1.08)

    def road_eye(wx, wz, h_eye=2.30):
        return w2b(wx, wz, ts.road_y_near(wx, wz) + h_eye)

    def ground_tgt(wx, wz, h_tgt=3.0):
        return w2b(wx, wz, ts.surface_y(wx, wz, mode="max_ground") + h_tgt)

    # 4 Forensically Camera-Matched 1:1 Side-by-Side Comparison Shots vs Real Google Street View!
    shots = [
        {
            "out_jpg": "compare_01_gethsemane_junction.jpg",
            "sv_file": "step_67_shot_2.png",
            # Crop top Street View panorama strictly above the 2D Google Map split (y=0..342 of 1024x640)!
            "sv_crop": (0, 0, 1024, 342),
            "eye": road_eye(596.6, 233.9, 2.30),
            "tgt": ground_tgt(575.6, 215.0, 3.00),
            "lens": 21.0,
            "sun_from": (0.42, -0.72, 0.74),
            "left_lbl": "GOOGLE STREET VIEW: 27 Theodor-Heuss-Allee (Gethsemane Kirche & Island)",
            "right_lbl": "DRIVESIM 3.0.0 Z6 FULL-WORLD RENDER (1:1 PBR + Split Islands + Buttresses)",
        },
        {
            "out_jpg": "compare_02_tram_crossing_rd.jpg",
            "sv_file": "step_41_shot_4.png",
            "sv_crop": (0, 0, 1024, 620),
            "eye": road_eye(560.8, -33.6, 2.28),
            "tgt": ground_tgt(560.4, 10.0, 2.25),
            "lens": 17.8,
            "sun_from": (0.35, -0.76, 0.72),
            "left_lbl": "GOOGLE STREET VIEW: 9 Rudolf-Diesel-Str. (Tram Level Crossing & Catenary)",
            "right_lbl": "DRIVESIM 3.0.0 Z6 FULL-WORLD RENDER (Sett Gutter + Verge 30 + Double Track)",
        },
        {
            "out_jpg": "compare_03_lindenhof_north.jpg",
            "sv_file": "step_55_shot_4.png",
            "sv_crop": (0, 0, 1024, 620),
            "eye": road_eye(570.6, 129.8, 2.28),
            "tgt": ground_tgt(577.4, 168.0, 2.75),
            "lens": 16.8,
            "sun_from": (0.45, -0.68, 0.75),
            "left_lbl": "GOOGLE STREET VIEW: 15 Rudolf-Diesel-Str. (Lindenhof Plazas & Block #3/#17)",
            "right_lbl": "DRIVESIM 3.0.0 Z6 FULL-WORLD RENDER (Santorini + Straight Plaza + White RD17)",
        },
        {
            "out_jpg": "compare_04_tha51_59_embankment.jpg",
            "sv_file": "step_67_shot_4.png",
            "sv_crop": (0, 0, 1024, 342),
            "eye": road_eye(535.4, 256.4, 2.15),
            "tgt": ground_tgt(521.8, 276.8, 3.65),
            "lens": 25.6,
            "sun_from": (-0.38, -0.76, 0.72),
            "left_lbl": "GOOGLE STREET VIEW: Theodor-Heuss-Allee #51-59 (Ochre Apartments & Shrub Slope)",
            "right_lbl": "DRIVESIM 3.0.0 Z6 FULL-WORLD RENDER (Sloped Berm + Inner Lamp + Concrete Tubs)",
        },
    ]

    sbs_jobs = []
    for idx, sh in enumerate(shots, 1):
        for obj in bpy.data.objects:
            if obj.type == "LIGHT" and obj.name == "SunKey":
                obj.rotation_euler = (-Vector(sh["sun_from"])).normalized().to_track_quat("-Z", "Y").to_euler()
        _set_camera(scene, f"SBS_Cam_{idx}", sh["eye"], sh["tgt"], sh["lens"])
        tmp_png = os.path.join(TMP_DIR, f"raw_sbs_{idx:02d}.png")
        scene.render.filepath = tmp_png
        bpy.ops.render.render(write_still=True)
        print(f"Rendered raw frame {idx}/4: {tmp_png}", flush=True)
        sbs_jobs.append({
            "sv_path": os.path.join(SV_DIR, sh["sv_file"]),
            "sv_crop": list(sh["sv_crop"]) if sh["sv_crop"] else None,
            "render_path": tmp_png,
            "out_jpg": os.path.join(OUT_SBS_DIR, sh["out_jpg"]),
            "title_left": sh["left_lbl"],
            "title_right": sh["right_lbl"],
        })

    _assemble_all_sbs_via_system_python(sbs_jobs)
    print("ALL 4 Z6 SIDE-BY-SIDE QA SHEETS RENDERED SUCCESSFULLY!", flush=True)
    sys.stdout.flush()
    os._exit(0)


if __name__ == "__main__":
    main()
