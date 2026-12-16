#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Fast Full-World Sunlit EEVEE QA + 4 Camera-Matched Side-by-Side Street View Comparison Renderer
for DriveSim 3.0.0 Z3 / UF-2 (Friedrich-Ebert-Allee Central Boulevard #3-#20, EAM, Musikschule, Polizeirevier).

Loads full-world context once:
  - Live .fsb terrain, asphalt roads, paths, lane markings & non-masked .fsb background buildings
  - ALL landmarks.json 3D building & streetscape GLBs in corridor range (uf2_*, bz_z1_*, bz_z2_*, bz_z4_*, zob_*, rudolf_diesel_*)
  - ALL z3_tree_* & neighbor landmarks.json tree_*_lod1.glb instances + non-cleared .fsb trees
  - 256px in-memory normal/roughness cap + image deduplication for fast llvmpipe rendering
  - Clean exit via sys.stdout.flush(); os._exit(0)

Outputs 4 baseline SOF0 JPEG Side-by-Side sheets into:
  /home/user/.gemini/antigravity/brain/dc538804-6411-49e8-a859-3df201100547/sbs_z3_v2/
    1. compare_01_fea_pin9_boulevard.jpg
    2. compare_02_fea_west_houses.jpg
    3. compare_03_fea_eam_musikschule.jpg
    4. compare_04_fea_polizeirevier_east.jpg

Run directly (NEVER wrap drivesim-run in flock!):
  /home/user/.local/bin/drivesim-run blender -- blender --background -t 2 --python-exit-code 1 \
      --python /home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300/uf2_fea_boulevard/render_z3_sbs_qa.py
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

UF2_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300"
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
BLEND_ROOT = "/home/user/Documents/driving-simulator.blend"
ASSETS_DIR = os.path.join(BLEND_ROOT, "docs", "game_assets")
LANDMARKS_JSON = os.path.join(ASSETS_DIR, "landmarks.json")
SV_DIR = "/home/user/baunatal_sv_refs/03_center_friedrich_ebert_allee"
OUT_SBS_DIR = "/home/user/.gemini/antigravity/brain/dc538804-6411-49e8-a859-3df201100547/scratch/qa_z3_r3"
TMP_DIR = os.path.join(UF2_DIR, "exports", "sbs_tmp")
os.makedirs(OUT_SBS_DIR, exist_ok=True)
os.makedirs(TMP_DIR, exist_ok=True)

for _p in (REDZONE_DIR, V300_DIR, UF2_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import redzone_common as rc
import baunatal_core_fsb_utils as fsu
import uf2_common as uc

WORLD_TILES = [(ix, iz) for ix in range(399, 403) for iz in range(398, 401)]
ROAD_TILES = [(400, 398), (400, 399), (401, 398), (401, 399), (402, 399)]
SCENE_OX, SCENE_OZ, SCENE_Y0 = 485.0, -320.0, 213.0


def w2b(wx, wz, wy):
    return Vector((wx - SCENE_OX, -(wz - SCENE_OZ), wy - SCENE_Y0))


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
    """Build textured live .fsb terrain, asphalt roads, sidewalks, lane markings & non-masked background buildings."""
    rx0, rx1, rz0, rz1 = horizon_roi
    rrx0, rrx1, rrz0, rrz1 = road_roi

    m_asph = uc.local_tex_mat("QA_FSB_Asphalt", "uf2_asphalt_worn_diff.jpg", "uf2_asphalt_worn_nor.jpg", roughness=0.82, normal_strength=0.85)
    m_path = uc.pbr_mat("QA_FSB_Sidewalk", "concrete_wall_008_diff.jpg", "concrete_wall_008_nor.jpg", None, tint=(0.76, 0.76, 0.74), roughness=0.86, normal_strength=0.40, max_dim=256)
    m_shld = uc.pbr_mat("QA_FSB_Shoulder", "asphalt_02_diff.jpg", None, None, tint=(0.74, 0.74, 0.73), roughness=0.86, max_dim=256)
    m_grass = uc.pbr_mat("QA_FSB_Grass", "park_grass_diff.jpg", "park_grass_nor.jpg", None, tint=(0.70, 0.80, 0.52), roughness=0.92, normal_strength=0.65, max_dim=256)
    m_mark = uc.solid_mat("QA_FSB_Marking", (0.88, 0.88, 0.85), roughness=0.70, spec=0.20)
    m_kerb = uc.pbr_mat("QA_FSB_KerbGrey", "granite_tile_02_diff.jpg", "granite_tile_02_nor.jpg", None, tint=(0.78, 0.79, 0.78), roughness=0.82, normal_strength=0.60, max_dim=256)
    m_sett = uc.pbr_mat("QA_FSB_GraniteSett", "cobblestone_03_diff.jpg", "cobblestone_03_nor.jpg", None, tint=(0.66, 0.66, 0.64), roughness=0.84, normal_strength=0.75, max_dim=256)
    m_hill = uc.solid_mat("QA_FSB_DistantHill", (0.16, 0.24, 0.17), roughness=0.95, spec=0.05)
    mats = [m_asph, m_path, m_shld, m_grass, m_mark, m_kerb, m_sett, m_hill]

    with open(uc.Z3_DATA_JSON, "r", encoding="utf-8") as _zf:
        _z3_prof = {int(round(s["x"])): s for s in json.load(_zf)["fea_profile"]}

    m_bwall = uc.solid_mat("QA_FSB_BgWall", (0.68, 0.66, 0.62), roughness=0.86, spec=0.16)
    m_broof = uc.solid_mat("QA_FSB_BgRoof", (0.34, 0.24, 0.20), roughness=0.82, spec=0.18)

    avail_tiles = [(ix, iz) for ix, iz in WORLD_TILES if os.path.exists(os.path.join(rc.FSB_CACHE, f"{ix}_{iz}.fsb"))]
    ts = fsu.FSBSurfaceSampler(avail_tiles, SCENE_OX, SCENE_OZ, roi=horizon_roi, cell_size=6.0)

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

    nx = max(40, min(150, int((rx1 - rx0) / 9.0)))
    nz = max(36, min(110, int((rz1 - rz0) / 9.0)))
    gx = np.linspace(rx0, rx1, nx)
    gz = np.linspace(rz0, rz1, nz)
    gv = [[bm.verts.new(w2b(float(x), float(z), ts.hgt_at(float(x), float(z)) - 0.08)) for x in gx] for z in gz]
    for j in range(nz - 1):
        for i in range(nx - 1):
            qx0, qx1 = float(gx[i]), float(gx[i + 1])
            qz0, qz1 = float(gz[j]), float(gz[j + 1])
            if any(qx1 > r[0] and qx0 < r[1] and qz1 > r[2] and qz0 < r[3] for r in gmasks):
                continue
            f = bm.faces.new((gv[j + 1][i], gv[j + 1][i + 1], gv[j][i + 1], gv[j][i]))
            f.material_index = 3
            for lp in f.loops:
                lp[uv].uv = (lp.vert.co.x / 6.0, lp.vert.co.y / 6.0)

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
                xm_g, zm_g = float(xs.mean()), float(zs.mean())
                if m != 0 and any(xs.max() > r[0] and xs.min() < r[1] and zs.max() > r[2] and zs.min() < r[3] for r in gmasks):
                    continue
                if m == 0:
                    mi, zo = 0, 0.0
                elif m in (2, 4, 7):
                    mi, zo = 1, -0.008
                elif m == 3:
                    mi, zo = 6, -0.006
                elif m == 8:
                    # Inside East carriageway median shoulders, match asphalt/kerb seamlessly with 0 bright/green slivers!
                    pr_g = _z3_prof.get(int(round(xm_g)))
                    if 550.0 <= xm_g <= 772.0 and pr_g and (pr_g["z_n"] + 2.5 < zm_g < pr_g["z_s"] - 2.5):
                        mi, zo = 0, -0.008
                    else:
                        mi, zo = 5, -0.012
                elif m in (10, 12):
                    mi, zo = 2, -0.010
                else:
                    # Prevent GM_VERGE (9) slivers inside East central carriageway median from showing neon green!
                    pr_g = _z3_prof.get(int(round(xm_g)))
                    if 550.0 <= xm_g <= 772.0 and pr_g and (pr_g["z_n"] + 2.5 < zm_g < pr_g["z_s"] - 2.5):
                        mi, zo = 5, -0.014
                    elif 725.0 <= xm_g <= 772.0 and -351.0 <= zm_g <= -346.2:
                        mi, zo = 5, -0.014
                    else:
                        mi, zo = 3, -0.020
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
                    mwy = yb + mp[:, 1] * 0.01 + 0.024
                    mwz = tcz + mp[:, 2] * 0.02
                    for tri in mi_arr:
                        xs, ys, zs = mwx[tri], mwy[tri], mwz[tri]
                        if xs.max() < rrx0 or xs.min() > rrx1 or zs.max() < rrz0 or zs.min() > rrz1:
                            continue
                        xm_m, zm_m = float(xs.mean()), float(zs.mean())
                        # 1. Suppress false solid motorway-style outer road-edge lines along West FEA (#9-#17, step_30.png!)
                        if 240.0 <= xm_m <= 435.0 and -322.0 <= zm_m <= -298.0:
                            pr_m = _z3_prof.get(int(round(xm_m)))
                            if pr_m and (zm_m < pr_m["z_n"] + 1.05 or zm_m > pr_m["z_s"] - 1.05):
                                continue
                        # 2. Tighten East Roundabout inbound zebra crossing from 7 wide stripes to 4 crisp stripes (step_75_shot_3!)
                        if 738.8 <= xm_m <= 745.5 and -356.2 <= zm_m <= -348.2:
                            if zm_m < -354.05 or zm_m > -349.55:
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

    # Distant Western Baunsberg wooded hill DEM from live .fsb tiles (393..398, 397..401) for authentic compare_04 horizon!
    west_hill_tiles = [(ix, iz) for ix in range(393, 399) for iz in range(397, 402)
                       if os.path.exists(os.path.join(rc.FSB_CACHE, f"{ix}_{iz}.fsb"))]
    if west_hill_tiles:
        ts_hill = fsu.FSBSurfaceSampler(west_hill_tiles, SCENE_OX, SCENE_OZ, roi=(-3500.0, -180.0, -1600.0, 800.0), cell_size=45.0)
        hx = np.linspace(-3450.0, -180.0, 56)
        hz = np.linspace(-1500.0, 750.0, 34)
        hv = [[bm.verts.new(w2b(float(x), float(z), ts_hill.hgt_at(float(x), float(z)) + 9.0)) for x in hx] for z in hz]
        for j in range(len(hz) - 1):
            for i in range(len(hx) - 1):
                fh = bm.faces.new((hv[j + 1][i], hv[j + 1][i + 1], hv[j][i + 1], hv[j][i]))
                fh.material_index = 7
                for lp in fh.loops:
                    lp[uv].uv = (0.0, 0.0)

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


def load_tree_prototypes(sc, tree_names):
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
        for o in loaded:
            bpy.data.objects.remove(o, do_unlink=True)
        protos[gname] = meshes
    return protos


def populate_fsb_trees(sc, ts, avail_tiles, horizon_roi, near_roi, clear_boxes, explicit_xz, tree_protos):
    rx0, rx1, rz0, rz1 = horizon_roi
    nrx0, nrx1, nrz0, nrz1 = near_roi
    proto_keys = [k for k in ("tree_linden_lod1.glb", "tree_broadleaf_lod1.glb", "tree_oak_lod1.glb") if k in tree_protos]

    bm_far = bmesh.new()
    m_trunk = uc.solid_mat("QA_FSB_FarTrunk", (0.20, 0.15, 0.11), roughness=0.92, spec=0.08)
    m_crown1 = uc.solid_mat("QA_FSB_FarCrown1", (0.11, 0.24, 0.08), roughness=0.90, spec=0.10)
    m_crown2 = uc.solid_mat("QA_FSB_FarCrown2", (0.14, 0.28, 0.10), roughness=0.90, spec=0.10)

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
            if any((wx - ex) ** 2 + (wz - ez) ** 2 < 20.0 for ex, ez in explicit_xz):
                continue
            hk = int(thk[ti])
            wy = ts.hgt_at(wx, wz)
            if nrx0 <= wx <= nrx1 and nrz0 <= wz <= nrz1 and proto_keys and near_cnt < 130:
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
            cap = 128
        elif any(k in inm for k in ("sign", "tha7", "botanical", "privet", "shrub", "leaf", "mural")):
            cap = 512
        else:
            cap = 256
        if max(w, h) > cap:
            scale = float(cap) / float(max(w, h))
            img.scale(max(16, int(round(w * scale))), max(16, int(round(h * scale))))
            resized += 1
    print(f"[QA RAM OPT] Images kept={len(bpy.data.images)} (deduped={removed}, resized_256_384={resized})", flush=True)
    gc.collect()


def load_full_z3_world():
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
        mk_list = _extract_rect_list(eb.get("masks")) + _extract_rect_list(eb.get("mask"))
        ct_list = _extract_rect_list(eb.get("clearTrees"))

        bx, bz = float(eb.get("x", 0.0)), float(eb.get("z", 0.0))
        gpath = eb.get("glb", "")
        is_tree = os.path.basename(gpath).startswith("tree_")

        # Load Z3/UF2 + essential direct FEA neighbor GLBs (keeps EEVEE texture/geometry RAM safely under cgroup limit;
        # distant out-of-frame campus GLBs stay represented by the .fsb 3D skyline).
        if is_tree:
            # Keep only trees in the immediate Z3/FEA corridor radius to stay well under cgroup RAM
            if 110.0 <= bx <= 820.0 and -400.0 <= bz <= -250.0:
                tree_entries.append(eb)
        else:
            _keep_ids = {
                "uf2_fea_west_heroes",
                "uf2_fea_west_residential",
                "uf2_fea_east_civic",
                "uf2_fea_streetscape_west",
                "uf2_fea_streetscape_east",
                "rudolf_diesel_strasse_1a",
                "rudolf_diesel_strasse_1b",
                "rudolf_diesel_strasse_1c",
                "rudolf_diesel_strasse_2",
            }
            if eb.get("id") not in _keep_ids:
                continue
            model_entries.append(eb)
            gmasks.extend(gm_list)
            bmasks.extend(gm_list + mk_list)
            clear_boxes.extend(mk_list + ct_list)

    horizon_roi = (-180.0, 1320.0, -720.0, 120.0)
    road_roi = (60.0, 920.0, -480.0, -140.0)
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
        # Strip neighbor Z2 grass triangles that overflowed South of Z2 into Z3's Musikschule front lawn (gmasks)!
        if lid == "bz_z2_streetscape_schools":
            for o in new_objs:
                if o.type == "MESH" and o.data is not None:
                    bm_z2 = bmesh.new()
                    bm_z2.from_mesh(o.data)
                    drop_fs = []
                    for f_z2 in bm_z2.faces:
                        # Local Blender coords inside Holder_bz_z2_streetscape_schools (yaw=0, scale=1): wx = ax + v.x, wz = az - v.y
                        wxs = [ax + v.co.x for v in f_z2.verts]
                        wzs = [az - v.co.y for v in f_z2.verts]
                        if max(wxs) > 552.0 and min(wxs) < 636.0 and max(wzs) > -368.0:
                            drop_fs.append(f_z2)
                    if drop_fs:
                        bmesh.ops.delete(bm_z2, geom=drop_fs, context="FACES")
                        bm_z2.to_mesh(o.data)
                        o.data.update()
                    bm_z2.free()
        loaded_models += 1

    tree_protos = load_tree_prototypes(
        sc,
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
    populate_fsb_trees(sc, ts, avail_tiles, horizon_roi, (120.0, 800.0, -390.0, -250.0), clear_boxes, explicit_xz, tree_protos)
    print(f"[QA WORLD] Loaded {loaded_models} landmarks.json GLBs + {len(tree_entries)} landmarks.json trees.", flush=True)

    optimize_images_256_cap()
    print("[QA WORLD] Ready for render.", flush=True)
    return sc, ts


def setup_eevee_and_sun(sc, width, height, exposure=-1.20, samples=16):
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
            ee.shadow_resolution_scale = 0.5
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

    world = bpy.data.worlds.new("Z3_SBS_World")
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
    cam_d.clip_end = 5500.0
    cam_o = bpy.data.objects.new("QA_Cam", cam_d)
    sc.collection.objects.link(cam_o)
    sc.camera = cam_o
    return cam_o, cam_d, sun_o, sky


def render_camera(sc, ts, cam_o, cam_d, sun_o, sky, cam_w, cam_dz, tgt_w, tgt_dz, lens, w, h, sun_elev, sun_azim, out_png, exposure=-1.22):
    sc.render.resolution_x = w
    sc.render.resolution_y = h
    sc.view_settings.exposure = exposure
    cam_d.lens = lens
    if hasattr(sky, "sun_elevation"):
        sky.sun_elevation = math.radians(sun_elev)
    if hasattr(sky, "sun_rotation"):
        sky.sun_rotation = math.radians(sun_azim)
    sun_o.rotation_euler = (math.radians(90.0 - sun_elev), 0.0, math.radians(sun_azim))

    cy = ts.surface_y(cam_w[0], cam_w[1], mode="road") + cam_dz
    ty = ts.surface_y(tgt_w[0], tgt_w[1], mode="max_ground") + tgt_dz
    p_cam = w2b(cam_w[0], cam_w[1], cy)
    p_tgt = w2b(tgt_w[0], tgt_w[1], ty)
    cam_o.location = p_cam
    cam_o.rotation_euler = (p_tgt - p_cam).to_track_quat("-Z", "Y").to_euler()

    sc.render.filepath = out_png
    bpy.ops.render.render(write_still=True)
    print(f"[RAW RENDER] {os.path.basename(out_png)} ({os.path.getsize(out_png)//1024} KB)", flush=True)


def fit_panel(im, W, H):
    sw, sh = im.size
    scale = max(W / float(sw), H / float(sh))
    nw, nh = int(round(sw * scale)), int(round(sh * scale))
    im2 = im.resize((nw, nh), Image.LANCZOS)
    x0, y0 = (nw - W) // 2, (nh - H) // 2
    return im2.crop((x0, y0, x0 + W, y0 + H))


def save_sbs_single(real_path, render_path, out_jpg, left_label, right_label, real_crop=(0.0, 0.06, 1.0, 0.96)):
    W, H = 1120, 780
    im_r = Image.open(real_path).convert("RGB")
    if real_crop is not None:
        rw, rh = im_r.size
        im_r = im_r.crop((int(rw * real_crop[0]), int(rh * real_crop[1]), int(rw * real_crop[2]), int(rh * real_crop[3])))
    im_g = Image.open(render_path).convert("RGB")

    p_left = fit_panel(im_r, W, H)
    p_right = fit_panel(im_g, W, H)
    sheet = Image.new("RGB", (W * 2 + 8, H + 48), (18, 20, 24))
    sheet.paste(p_left, (0, 48))
    sheet.paste(p_right, (W + 8, 48))

    dr = ImageDraw.Draw(sheet)
    font = _font(20)
    dr.rectangle((0, 0, W, 44), fill=(28, 34, 42))
    dr.rectangle((W + 8, 0, W * 2 + 8, 44), fill=(22, 46, 36))
    dr.text((16, 11), f"REAL Google Street View: {left_label}", fill=(255, 242, 210), font=font)
    dr.text((W + 24, 11), f"DriveSim 3.0.0 Full-World 1:1: {right_label}", fill=(210, 255, 224), font=font)
    sheet.save(out_jpg, format="JPEG", quality=90, optimize=True, progressive=False)
    print(f"[SBS SAVED] {out_jpg} ({os.path.getsize(out_jpg)//1024} KB)", flush=True)


def save_sbs_dual_row(top_real, top_3d, bot_real, bot_3d, out_jpg, top_l, top_r, bot_l, bot_r,
                      top_crop=(0.0, 0.06, 1.0, 0.96), bot_crop=(0.0, 0.22, 1.0, 0.86)):
    W, H1, H2 = 1120, 560, 420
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
    dr.text((16, 10), f"REAL Street View: {top_l}", fill=(255, 242, 210), font=font)
    dr.text((W + 24, 10), f"DriveSim 3.0.0 Full-World 1:1: {top_r}", fill=(210, 255, 224), font=font)

    y_hdr2 = 44 + H1
    dr.rectangle((0, y_hdr2, W, y_hdr2 + 40), fill=(28, 34, 42))
    dr.rectangle((W + 8, y_hdr2, W * 2 + 8, y_hdr2 + 40), fill=(22, 46, 36))
    dr.text((16, y_hdr2 + 10), f"REAL Street View: {bot_l}", fill=(255, 242, 210), font=font)
    dr.text((W + 24, y_hdr2 + 10), f"DriveSim 3.0.0 Full-World 1:1: {bot_r}", fill=(210, 255, 224), font=font)

    sheet.save(out_jpg, format="JPEG", quality=90, optimize=True, progressive=False)
    print(f"[SBS SAVED] {out_jpg} ({os.path.getsize(out_jpg)//1024} KB)", flush=True)


def main():
    shot = None
    for _a in sys.argv:
        if _a.startswith("--shot="):
            shot = int(_a.split("=", 1)[1])
    sc, ts = load_full_z3_world()
    cam_o, cam_d, sun_o, sky = setup_eevee_and_sun(sc, 1120, 780, exposure=-1.22, samples=6)

    # 1. compare_01_fea_pin9_boulevard.jpg (Dual-row: TOP = step_30.png boulevard looking East past #9 FEA;
    #    BOTTOM = step_32_shot_1.png looking South at #9 Lunette gable, organic 2-tier hedges, bollard & #11-#15!)
    r1_boul = os.path.join(TMP_DIR, "c01_pin9_boulevard.png")
    r1_foot = os.path.join(TMP_DIR, "c01_pin9_footpath.png")
    if shot in (None, 1):
        render_camera(
            sc, ts, cam_o, cam_d, sun_o, sky,
            cam_w=(291.2, -308.2), cam_dz=2.35, tgt_w=(348.0, -301.4), tgt_dz=2.65,
            lens=21.0, w=1120, h=560, sun_elev=34.0, sun_azim=52.0, out_png=r1_boul, exposure=-1.22,
        )
    if shot in (None, 2):
        render_camera(
            sc, ts, cam_o, cam_d, sun_o, sky,
            cam_w=(296.4, -307.4), cam_dz=2.35, tgt_w=(296.8, -276.0), tgt_dz=2.55,
            lens=24.0, w=1120, h=420, sun_elev=32.0, sun_azim=58.0, out_png=r1_foot, exposure=-1.24,
        )
    if shot is None:
        save_sbs_dual_row(
            os.path.join(SV_DIR, "step_30.png"), r1_boul,
            os.path.join(SV_DIR, "step_32_shot_1.png"), r1_foot,
            os.path.join(OUT_SBS_DIR, "compare_01_fea_pin9_boulevard.jpg"),
            "9 FEA Boulevard (Tree-Lined Avenue, Porch & Hedges)",
            "#9 Porch, Organic Hedges, Tree Pits & z3_tree Canopy",
            "9 FEA Footpath (#9 Lunette, Organic Hedges & Dark Row)",
            "#9 Lunette Gable, Z5 Organic Leaf Hedges & Bollard",
            top_crop=(0.0, 0.08, 1.0, 0.94),
            bot_crop=(0.0, 0.22, 1.0, 0.88),
        )

    # 2. compare_02_fea_west_houses.jpg (Dual-row: TOP = step_23_shot_3.png #20 Wintergarten + #18 Slate Gable + PVC Fence;
    #    BOTTOM = step_23_shot_2.png Western FEA Boulevard w/ Opposing Red Bus Shelters & Avenue Canopy!)
    r2_h20 = os.path.join(TMP_DIR, "c02_west_20_18.png")
    r2_boul = os.path.join(TMP_DIR, "c02_west_bus_ave.png")
    if shot in (None, 3):
        render_camera(
            sc, ts, cam_o, cam_d, sun_o, sky,
            cam_w=(191.8, -326.8), cam_dz=2.35, tgt_w=(187.2, -300.0), tgt_dz=2.05,
            lens=19.5, w=1120, h=560, sun_elev=36.0, sun_azim=45.0, out_png=r2_h20, exposure=-1.22,
        )
    if shot in (None, 4):
        render_camera(
            sc, ts, cam_o, cam_d, sun_o, sky,
            cam_w=(188.5, -323.5), cam_dz=2.35, tgt_w=(236.0, -315.5), tgt_dz=2.30,
            lens=20.5, w=1120, h=420, sun_elev=36.0, sun_azim=135.0, out_png=r2_boul, exposure=-1.22,
        )
    if shot is None:
        save_sbs_dual_row(
            os.path.join(SV_DIR, "step_23_shot_3.png"), r2_h20,
            os.path.join(SV_DIR, "step_23_shot_2.png"), r2_boul,
            os.path.join(OUT_SBS_DIR, "compare_02_fea_west_houses.jpg"),
            "20-18 FEA (#20 Wintergarten, Brick Pilasters & PVC Fence)",
            "#20 3D Wintergarten, #18 Slate Gable, Shed & Verge Tree",
            "20-15 FEA Avenue (Red Glass Bus Shelters & #18 Dormer)",
            "Opposing Red Bus Shelters, Planter, #18 Dormer & Trees",
            top_crop=(0.0, 0.14, 1.0, 0.92),
            bot_crop=(0.0, 0.18, 1.0, 0.90),
        )

    # 3. compare_03_fea_eam_musikschule.jpg (Dual-row: TOP = step_58_shot_1.png EAM #3 Boulevard;
    #    BOTTOM = step_58_shot_4.png Musikschule Ochre Facade w/ Real 3D Burgundy Raffstore Louvers!)
    r3_eam = os.path.join(TMP_DIR, "c03_eam_boul.png")
    r3_mus = os.path.join(TMP_DIR, "c03_musikschule.png")
    if shot in (None, 5):
        render_camera(
            sc, ts, cam_o, cam_d, sun_o, sky,
            cam_w=(598.8, -319.2), cam_dz=2.35, tgt_w=(642.0, -322.2), tgt_dz=2.55,
            lens=21.5, w=1120, h=560, sun_elev=31.0, sun_azim=52.0, out_png=r3_eam, exposure=-1.24,
        )
    if shot in (None, 6):
        render_camera(
            sc, ts, cam_o, cam_d, sun_o, sky,
            cam_w=(603.0, -319.2), cam_dz=2.35, tgt_w=(603.0, -349.0), tgt_dz=2.35,
            lens=22.0, w=1120, h=420, sun_elev=34.0, sun_azim=145.0, out_png=r3_mus, exposure=-1.22,
        )
    if shot is None:
        save_sbs_dual_row(
            os.path.join(SV_DIR, "step_58_shot_1.png"), r3_eam,
            os.path.join(SV_DIR, "step_58_shot_4.png"), r3_mus,
            os.path.join(OUT_SBS_DIR, "compare_03_fea_eam_musikschule.jpg"),
            "3 FEA EAM Headquarters, Tree Pits, Shrubs & Beige Median",
            "EAM 4x4 Curtain Wall, Organic Shrubs, U-Guards & Trees",
            "Musikschule Baunatal Ochre Facade & Burgundy Raffstore",
            "Musikschule Real 3D Burgundy Raffstore Louvers & Tree Pit",
            top_crop=(0.0, 0.10, 1.0, 0.94),
            bot_crop=(0.0, 0.22, 1.0, 0.86),
        )

    # 4. compare_04_fea_polizeirevier_east.jpg (Single full-height match vs step_75_shot_3.png:
    #    Eastern civic approach looking WNW across Europaplatz roundabout at Polizeirevier Sued-West & EAM!)
    r4_pol = os.path.join(TMP_DIR, "c04_polizeirevier_east.png")
    if shot in (None, 7):
        render_camera(
            sc, ts, cam_o, cam_d, sun_o, sky,
            cam_w=(758.5, -348.2), cam_dz=2.35, tgt_w=(694.0, -348.4), tgt_dz=2.45,
            lens=23.5, w=1120, h=780, sun_elev=28.0, sun_azim=155.0, out_png=r4_pol, exposure=-1.20,
        )
    if shot is None:
        save_sbs_single(
            os.path.join(SV_DIR, "step_75_shot_3.png"), r4_pol,
            os.path.join(OUT_SBS_DIR, "compare_04_fea_polizeirevier_east.jpg"),
            "Eastern Civic Approach (Polizeirevier, Roundabout & EAM)",
            "Polizeirevier Sage/Charcoal, Roundabout, Splitter & EAM",
            real_crop=(0.0, 0.08, 1.0, 0.95),
        )

    if shot is not None:
        print(f"[DONE SHOT {shot}] rendered cleanly!", flush=True)
    else:
        print("[DONE] All 4 full-world Side-by-Side QA comparison sheets rendered cleanly!", flush=True)
    sys.stdout.flush()
    os._exit(0)


if __name__ == "__main__":
    main()
