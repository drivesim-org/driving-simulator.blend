#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Subagent W6-A Full-World Blender EEVEE Side-by-Side QA Comparison Renderer.
Loads:
  - Live .fsb terrain, Poly Haven PBR-shaded GM_ASPHALT roads, lane markings,
    and .fsb background buildings (masked by ALL masks in landmarks.json!)
  - ALL landmarks.json GLBs in ROI (including upgraded bz_z4_altenritter_altenbauna.glb
    and bz_z4_altenbauna_streetscape.glb!)
  - ALL native tree_*_lod1.glb placements (including z4_ne_tree_*, z4_tree_*, etc.)
  - 256px in-memory normal/roughness texture cap for fast llvmpipe rendering
  - Clean exit via sys.stdout.flush(); os._exit(0)

Outputs 3 mandatory Side-by-Side JPEG comparison sheets into:
  /home/user/.gemini/antigravity/brain/dc538804-6411-49e8-a859-3df201100547/sbs_z4_altenbauna/
    1. compare_01_kirchbaunaer15_carport_tower.jpg (vs step_121_shot_1_shot1.png)
    2. compare_02_im_wiesental_park_curb.jpg       (vs step_115_shot_2_shot2.png [1 Im Wiesental])
    3. compare_03_altenritter_east_junction.jpg    (vs step_88_shot_1.png)
  (Plus optional --shot=3 internal raw render of NE Altenbauna VW Beetle junction / Baunataler Hof!)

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

OUT_DIR = "/home/user/.gemini/antigravity/brain/dc538804-6411-49e8-a859-3df201100547/sbs_z4_altenbauna"
QA_R2_DIR = "/home/user/.gemini/antigravity/brain/dc538804-6411-49e8-a859-3df201100547/scratch/qa_w6a_r2"
TMP_DIR = os.path.join(OUT_DIR, "_raw_renders")
SV_DIR = "/home/user/baunatal_sv_refs/04_northeast_scirocco_cineplex_altenbauna"
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(QA_R2_DIR, exist_ok=True)
os.makedirs(TMP_DIR, exist_ok=True)

for _p in (REDZONE_DIR, V300_DIR, BASE_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import redzone_common as rc
import baunatal_core_fsb_utils as fsu
import ultra_pbr_kit as upk

TILES = [(ix, iz) for ix in range(400, 404) for iz in range(398, 402)]
SCENE_OX, SCENE_OZ, SCENE_Y0 = 1040.0, -340.0, 205.0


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


def cap_images_in_memory(quiet=False):
    """Deduplicate identical packed images & cap normal/roughness maps to 256px in memory."""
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
    for old_img in remap:
        try:
            bpy.data.images.remove(old_img)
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
        elif any(k in inm for k in ("sign", "stvo", "tha7", "atlas", "paving", "fachwerk")):
            cap = 512
        else:
            cap = 256
        if max(w, h) > cap:
            s = float(cap) / float(max(w, h))
            img.scale(max(16, int(round(w * s))), max(16, int(round(h * s))))
            resized += 1
    if not quiet:
        print(f"[QA RAM CAP] Kept={len(bpy.data.images)}, resized_256={resized}")
    gc.collect()


def build_full_world_scene(roi, view_cx, view_cz):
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
    # Mask unmasked 1 Im Wiesental FSB shell (replaced by w1_cx=1048.2, w1_cz=-162.6 in W6-A!)
    bmasks.append((1035.0, 1061.0, -175.0, -150.5))
    clear_all = bmasks + clear_boxes

    m_asph = upk.make_polyhaven_pbr_mat(
        "QA_FSB_AsphaltPBR", "asphalt_02_diff.jpg", "asphalt_02_nor.jpg", "asphalt_02_rough.jpg",
        base_color_factor=(0.35, 0.36, 0.38, 1.0), roughness=0.78, normal_strength=0.55, max_dim=256,
    )
    m_asph.use_backface_culling = False
    m_path = _solid_mat("QA_FSB_Sidewalk", (0.44, 0.43, 0.41), 0.86, 0.16)
    m_grass = upk.make_polyhaven_pbr_mat(
        "QA_FSB_GrassPBR", "park_grass_diff.jpg", "park_grass_nor.jpg", None,
        base_color_factor=(0.44, 0.56, 0.32, 1.0), roughness=0.92, normal_strength=0.55, max_dim=256,
    )
    m_grass.use_backface_culling = False
    m_mark = _solid_mat("QA_FSB_Marking", (0.88, 0.88, 0.86), 0.70, 0.22)

    m_bwall = _solid_mat("QA_FSB_BgWall", (0.68, 0.66, 0.62), 0.86, 0.16)
    m_broof = _solid_mat("QA_FSB_BgRoof", (0.34, 0.26, 0.22), 0.82, 0.18)

    ts = fsu.FSBSurfaceSampler(TILES, SCENE_OX, SCENE_OZ, roi=roi, cell_size=5.0)
    bm = bmesh.new()
    uv_l = bm.loops.layers.uv.new("UVMap")
    bm_bg = bmesh.new()

    nx = max(36, min(120, int((rx1 - rx0) / 8.0)))
    nz = max(36, min(120, int((rz1 - rz0) / 8.0)))
    gx = np.linspace(rx0, rx1, nx)
    gz = np.linspace(rz0, rz1, nz)
    gv = [[bm.verts.new(w2b(float(x), float(z), ts.hgt_at(float(x), float(z)) - 1.15)) for x in gx] for z in gz]
    for j in range(nz - 1):
        for i in range(nx - 1):
            f = bm.faces.new((gv[j + 1][i], gv[j + 1][i + 1], gv[j][i + 1], gv[j][i]))
            f.material_index = 2
            for lp in f.loops:
                v = lp.vert.co
                lp[uv_l].uv = (v.x / 6.0, v.y / 6.0)

    for ix, iz in TILES:
        p = os.path.join(rc.FSB_CACHE, f"{ix}_{iz}.fsb")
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
            tri = gidx[k]
            xs, ys, zs = wx[tri], wy[tri], wz[tri]
            if xs.max() < rx0 or xs.min() > rx1 or zs.max() < rz0 or zs.min() > rz1:
                continue
            cx_g, cz_g = float(xs.mean()), float(zs.mean())
            is_wies_driveway = 1010.0 <= cx_g <= 1046.8 and -143.0 <= cz_g <= -123.0
            is_paved_merge = (
                (981.0 <= cx_g <= 996.5 and -122.5 <= cz_g <= -76.5)
                or is_wies_driveway
                or (1145.0 <= cx_g <= 1171.0 and -526.0 <= cz_g <= -476.0)
            )
            is_road_shoulder = (
                (977.5 <= cx_g <= 995.8 and -126.0 <= cz_g <= -46.0)
                or (1003.5 <= cx_g <= 1062.0 and -147.5 <= cz_g <= -134.5)
                or (1134.0 <= cx_g <= 1176.0 and -530.0 <= cz_g <= -456.0)
            )
            if m in (0, 13) or is_paved_merge:
                mi, zo = 0, 0.0
            elif m in (2, 7, 9, 10, 11, 12, 14) or is_road_shoulder:
                mi, zo = 1, -0.015
            else:
                mi, zo = 2, -0.025
            try:
                # Flatten .fsb's raised +18cm curb-shelf across the Im Wiesental driveway entrance so asphalt sweeps seamlessly left (#112/#113!)
                if is_wies_driveway and m != 0:
                    ys_use = [min(float(ys[vi]), ts.surface_y(float(xs[vi]), float(zs[vi]), mode="road") + 0.002) for vi in range(3)]
                else:
                    ys_use = [float(ys[0]) + zo, float(ys[1]) + zo, float(ys[2]) + zo]
                f = bm.faces.new((
                    bm.verts.new(w2b(float(xs[0]), float(zs[0]), ys_use[0])),
                    bm.verts.new(w2b(float(xs[1]), float(zs[1]), ys_use[1])),
                    bm.verts.new(w2b(float(xs[2]), float(zs[2]), ys_use[2])),
                ))
                f.material_index = mi
                for lp in f.loops:
                    v = lp.vert.co
                    lp[uv_l].uv = (v.x / 4.0, v.y / 4.0)
            except ValueError:
                pass

        if "mark_pos" in secs and "mark_idx" in secs:
            mp = fsu._decode_section(payload, secs["mark_pos"]).reshape(-1, 3)
            mi_arr = fsu._decode_section(payload, secs["mark_idx"]).reshape(-1, 3)
            if len(mi_arr) > 0:
                mwx = tcx + mp[:, 0] * 0.02
                mwy = yb + mp[:, 1] * 0.01 + 0.025
                mwz = tcz + mp[:, 2] * 0.02
                for tri in mi_arr:
                    xs, ys, zs = mwx[tri], mwy[tri], mwz[tri]
                    if xs.max() < rx0 or xs.min() > rx1 or zs.max() < rz0 or zs.min() > rz1:
                        continue
                    cx_m, cz_m = float(xs.mean()), float(zs.mean())
                    # Suppress bogus auto-generated driveway paint arc on unmarked 30-zone Im Wiesental (#112!)
                    if 1013.5 <= cx_m <= 1063.0 and -149.5 <= cz_m <= -134.5:
                        continue
                    # Suppress ALL outer white Sperrflaeche gore stripes & painted island outline ahead of the z=-501.6 bullnose (#116!), preserving lane lines & arrows!
                    if -527.0 <= cz_m <= -475.0:
                        if cz_m <= -501.6:
                            u_l_m = (cz_m - (-522.0)) / (-501.6 - (-522.0))
                            xc_m = 1168.52 + u_l_m * (1156.42 - 1168.52)
                            if abs(cx_m - xc_m) <= 2.35:
                                continue
                        else:
                            xc_m_ahead = 1156.42 + (cz_m - (-501.6)) * (-10.4 / 25.0)
                            if abs(cx_m - xc_m_ahead) <= 3.30:
                                continue
                    try:
                        f = bm.faces.new((
                            bm.verts.new(w2b(float(xs[0]), float(zs[0]), float(ys[0]))),
                            bm.verts.new(w2b(float(xs[1]), float(zs[1]), float(ys[1]))),
                            bm.verts.new(w2b(float(xs[2]), float(zs[2]), float(ys[2]))),
                        ))
                        f.material_index = 3
                    except ValueError:
                        pass

    # Add missing Kirchbaunaer Str. white carriageway centerline + turn-lane arrows at z=-120..-50 (#107!)
    if rx0 <= 991.5 <= rx1 and rz0 <= -80.0 <= rz1:
        def _add_mark_quad(x_a, z_a, x_b, z_b, half_w):
            dx_m, dz_m = x_b - x_a, z_b - z_a
            dl_m = max(1e-4, math.hypot(dx_m, dz_m))
            nx_m, nz_m = -dz_m / dl_m * half_w, dx_m / dl_m * half_w
            ya = ts.surface_y(x_a, z_a, mode="road") + 0.026
            yb_m = ts.surface_y(x_b, z_b, mode="road") + 0.026
            try:
                f_m = bm.faces.new((
                    bm.verts.new(w2b(x_a - nx_m, z_a - nz_m, ya)),
                    bm.verts.new(w2b(x_a + nx_m, z_a + nz_m, ya)),
                    bm.verts.new(w2b(x_b + nx_m, z_b + nz_m, yb_m)),
                    bm.verts.new(w2b(x_b - nx_m, z_b - nz_m, yb_m)),
                ))
                f_m.material_index = 3
            except ValueError:
                pass

        # Continuous solid white lane line in foreground z=-118..-80 (exact #107!), then standard lane dashes z=-77..-49!
        for z_s0, z_s1 in [(-118.0, -80.5), (-76.5, -72.0), (-68.5, -64.0), (-60.5, -56.0), (-52.5, -48.5)]:
            xa0 = 991.2 - (z_s0 + 115.0) * (1.45 / 65.0)
            xa1 = 991.2 - (z_s1 + 115.0) * (1.45 / 65.0)
            _add_mark_quad(xa0, z_s0, xa1, z_s1, 0.075)
        # Right-lane left-turn arrow (x~988.3, z=-73..-68) & Left-lane straight+left arrow (x~991.4, z=-75..-69)!
        _add_mark_quad(988.45, -73.2, 988.32, -69.2, 0.08)
        _add_mark_quad(988.35, -69.5, 989.05, -68.4, 0.09)
        _add_mark_quad(991.45, -74.5, 991.30, -69.0, 0.08)
        _add_mark_quad(991.35, -71.2, 991.95, -70.0, 0.08)

        if "bldg_pos" in secs and "bldg_idx" in secs:
            bp = fsu._decode_section(payload, secs["bldg_pos"]).reshape(-1, 3)
            bidx = fsu._decode_section(payload, secs["bldg_idx"]).reshape(-1, 3)
            bwx = tcx + bp[:, 0] * 0.02
            bwy = yb + bp[:, 1] * 0.01
            bwz = tcz + bp[:, 2] * 0.02
            for tri in bidx:
                xs, ys, zs = bwx[tri], bwy[tri], bwz[tri]
                if xs.max() < rx0 or xs.min() > rx1 or zs.max() < rz0 or zs.min() > rz1:
                    continue
                if _tri_masked(xs, zs, bmasks):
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

    mesh = bpy.data.meshes.new("FSB_Context_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    for m in (m_asph, m_path, m_grass, m_mark):
        mesh.materials.append(m)
    sc.collection.objects.link(bpy.data.objects.new("FSB_Context", mesh))

    mesh_bg = bpy.data.meshes.new("FSB_BgBldgs_Mesh")
    bm_bg.to_mesh(mesh_bg)
    bm_bg.free()
    mesh_bg.materials.append(m_bwall)
    mesh_bg.materials.append(m_broof)
    sc.collection.objects.link(bpy.data.objects.new("FSB_BgBldgs", mesh_bg))

    tree_protos = {}
    explicit_trees_xz = []
    loaded_glbs = 0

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
        dist_view = math.hypot(ax - view_cx, az - view_cz)
        if is_tree:
            if dist_view > 210.0:
                continue
        else:
            is_w6a = lid in ("bz_z4_altenritter_altenbauna", "bz_z4_altenbauna_streetscape")
            is_hero_neighbor = lid.startswith(("uf1_", "bz_z4_", "zob_sector_east_towers", "zob_sector_marktplatz_civic", "baunatal_maximilian_kolbe", "bz_z7_mozart"))
            max_d = 560.0 if is_w6a else (380.0 if is_hero_neighbor else 210.0)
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
            # Strip stale legacy faces in frozen neighbor GLBs (using true Blender world transform mo.matrix_world!)
            # ONLY where W6-A provides forensic 1:1 rebuilt ensembles (#109/#110/#111, #114, #115, #118/#120).
            # NOTE: uf1_hotel_scirocco_corners.glb is NEVER stripped so its newly rebuilt #119 high-rise renders directly!
            if lid in ("bz_z4_nordhoff_scirocco", "bz_z4_streetscape_roundabouts", "zob_sector_east_towers", "zob_sector_marktplatz_civic", "bz_z4_rathaus_shell_kirchbaunaer", "baunatal_maximilian_kolbe_south"):
                bpy.context.view_layer.update()
                for mo in new_objs:
                    if mo.type == "MESH" and mo.data is not None:
                        mw_o = mo.matrix_world.copy()
                        bm_t = bmesh.new()
                        bm_t.from_mesh(mo.data)
                        del_fs = []
                        for f_t in bm_t.faces:
                            vw_f = mw_o @ f_t.calc_center_median()
                            wx_f = SCENE_OX + float(vw_f.x)
                            wz_f = SCENE_OZ - float(vw_f.y)
                            if lid == "bz_z4_nordhoff_scirocco":
                                if 1161.0 <= wx_f <= 1197.5 and -496.5 <= wz_f <= -452.5:
                                    del_fs.append(f_t)
                            elif lid == "bz_z4_streetscape_roundabouts":
                                if 1142.0 <= wx_f <= 1160.0 and -503.0 <= wz_f <= -473.0:
                                    del_fs.append(f_t)
                            elif lid == "baunatal_maximilian_kolbe_south":
                                # Eliminate far-left phantom 8-story grey/teal apartment block above left hedge in Shot 1 (#109)!
                                if wx_f >= 995.0:
                                    del_fs.append(f_t)
                            elif lid == "bz_z4_rathaus_shell_kirchbaunaer":
                                # Strip distant-vista proxy block sitting directly on top of 15 Kirchbaunaer carport (#109/#110/#114)!
                                if 958.0 <= wx_f <= 981.0 and -106.0 <= wz_f <= -86.0:
                                    del_fs.append(f_t)
                            elif lid == "zob_sector_east_towers":
                                if (
                                    (780.0 <= wx_f <= 976.5 and -108.0 <= wz_f <= 188.0)
                                    or (982.0 <= wx_f <= 1205.0 and -132.0 <= wz_f <= 185.0)
                                ):
                                    del_fs.append(f_t)
                            elif lid == "zob_sector_marktplatz_civic":
                                if 982.0 <= wx_f <= 1020.0 and -182.0 <= wz_f <= -152.0:
                                    del_fs.append(f_t)
                        if del_fs:
                            bmesh.ops.delete(bm_t, geom=del_fs, context="FACES")
                            bm_t.to_mesh(mo.data)
                            mo.data.update()
                        bm_t.free()
            loaded_glbs += 1
            cap_images_in_memory(quiet=True)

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
            if math.hypot(wx - view_cx, wz - view_cz) > 195.0:
                continue
            if _pt_in_masks(wx, wz, clear_all):
                continue
            if any((wx - ex) ** 2 + (wz - ez) ** 2 < 9.0 for ex, ez in explicit_trees_xz):
                continue
            if proto_keys and near_fsb_trees < 120:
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

    print(f"[W6-A QA SCENE] Loaded {loaded_glbs} landmark GLBs, {len(explicit_trees_xz)} explicit trees, {near_fsb_trees} FSB trees.")
    cap_images_in_memory()
    return sc, ts


def setup_eevee_and_sky(sc):
    engines = [i.identifier for i in sc.render.bl_rna.properties["engine"].enum_items]
    sc.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
    if hasattr(sc, "eevee"):
        if hasattr(sc.eevee, "taa_render_samples"):
            sc.eevee.taa_render_samples = 14
        if hasattr(sc.eevee, "shadow_pool_size"):
            try:
                sc.eevee.shadow_pool_size = "256"
            except Exception:
                pass
        if hasattr(sc.eevee, "shadow_resolution_scale"):
            sc.eevee.shadow_resolution_scale = 0.5
        if hasattr(sc.eevee, "use_shadows"):
            sc.eevee.use_shadows = True
        if hasattr(sc.eevee, "use_gtao"):
            sc.eevee.use_gtao = False
        if hasattr(sc.eevee, "use_raytracing"):
            sc.eevee.use_raytracing = False

    sc.render.resolution_x = 1600
    sc.render.resolution_y = 1000
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    vts = [i.identifier for i in sc.view_settings.bl_rna.properties["view_transform"].enum_items]
    sc.view_settings.view_transform = "AgX" if "AgX" in vts else "Filmic"
    if sc.view_settings.view_transform == "AgX":
        try:
            sc.view_settings.look = "AgX - Medium High Contrast"
        except Exception:
            pass
    sc.view_settings.exposure = -0.92

    world = bpy.data.worlds.new("W6A_QA_Sky")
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
        sky.sun_elevation = math.radians(28.0)
    if hasattr(sky, "sun_rotation"):
        sky.sun_rotation = math.radians(215.0)
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    sun_d = bpy.data.lights.new("W6A_Sun", type="SUN")
    sun_d.energy = 4.2
    sun_d.color = (1.0, 0.96, 0.90)
    sun_d.angle = math.radians(1.5)
    sun_o = bpy.data.objects.new("W6A_Sun", sun_d)
    sc.collection.objects.link(sun_o)
    return sun_o


def compose_sbs_jpeg(ref_path, ren_path, out_jpg, title_left, title_right):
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
    ren = Image.open(ren_path).convert("RGB")
    canvas.paste(fit_cover(ref, W_HALF, H), (0, 0))
    canvas.paste(fit_cover(ren, W_HALF, H), (W_HALF + 8, 0))

    dr = ImageDraw.Draw(canvas)
    dr.rectangle([W_HALF, 0, W_HALF + 8, H], fill=(242, 242, 242))
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 22)
    except Exception:
        font = ImageFont.load_default()
    for lx, txt, bg_c in [
        (20, title_left, (24, 34, 52)),
        (W_HALF + 28, title_right, (20, 62, 40)),
    ]:
        bb = dr.textbbox((0, 0), txt, font=font)
        tw = bb[2] - bb[0] + 28
        dr.rounded_rectangle([lx, 14, lx + tw, 54], radius=8, fill=bg_c)
        dr.text((lx + 14, 20), txt, font=font, fill=(248, 248, 244))

    canvas.save(out_jpg, format="JPEG", quality=90, progressive=False, optimize=True)
    print(f"[W6-A SBS] Wrote {out_jpg}")


def main():
    shot_idx = None
    for arg in sys.argv:
        if arg.startswith("--shot="):
            shot_idx = int(arg.split("=", 1)[1])

    shots = [
        {
            "name": "compare_01_kirchbaunaer15_carport_tower",
            "ref": os.path.join(SV_DIR, "step_121_shot_1_shot1.png"),
            "cam_xz": (989.55, -108.5),
            "cam_h": 2.42,
            "tgt_xz": (986.8, -18.0),
            "tgt_h": 3.30,
            "lens": 18.5,
            "sun_az": 152.0,
            "sun_el": 28.0,
            "left_lbl": "GOOGLE STREET VIEW: 15 Kirchbaunaer Str. (step_121_shot_1)",
            "right_lbl": "DRIVESIM 3.0.0 W6-A: Wave Carport, Leitbaken Merge, Stepped Blocks & 11F Tower",
            "sbs": True,
        },
        {
            "name": "compare_02_im_wiesental_park_curb",
            "ref": os.path.join(SV_DIR, "step_115_shot_2_shot2.png"),
            "cam_xz": (1041.2, -141.25),
            "cam_h": 2.42,
            "tgt_xz": (991.5, -146.8),
            "tgt_h": 3.95,
            "lens": 18.0,
            "sun_az": 150.0,
            "sun_el": 33.0,
            "left_lbl": "GOOGLE STREET VIEW: 1 Im Wiesental Park & Block Sidewalk (step_115_shot_2)",
            "right_lbl": "DRIVESIM 3.0.0 W6-A: Seamless Block Curbs, Flat-Roof Park Pavilion & 11F Skyline",
            "sbs": True,
        },
        {
            "name": "compare_03_altenritter_east_junction",
            "ref": os.path.join(SV_DIR, "step_88_shot_1.png"),
            "cam_xz": (1166.6, -515.6),
            "cam_h": 2.45,
            "tgt_xz": (1119.5, -408.0),
            "tgt_h": 4.55,
            "lens": 18.0,
            "sun_az": 248.0,
            "sun_el": 34.0,
            "nne_fill": True,
            "left_lbl": "GOOGLE STREET VIEW: 4 Heinrich-Nordhoff-Str. / Altenbauna Approach (step_88_shot_1)",
            "right_lbl": "DRIVESIM 3.0.0 W6-A: Basalt Splitter Island, Parking Forecourt, 1F+4F #4 & Rathaus",
            "sbs": True,
        },
        {
            "name": "bonus_04_altenbauna_vw_junction_check",
            "ref": "/home/user/baunatal_sv_refs/08_prev_redzone_qa/redzone_z4_qa/03_z4_car_pov_altenbauna_vw_junction.png",
            "cam_xz": (1224.0, -583.0),
            "cam_h": 1.75,
            "tgt_xz": (1152.0, -612.0),
            "tgt_h": 4.50,
            "lens": 19.0,
            "sun_az": 140.0,
            "sun_el": 32.0,
            "left_lbl": "PREV Z4 DRAFT: Bare Mint-Green Margins & Flat Houses",
            "right_lbl": "DRIVESIM 3.0.0 W6-A: 1:1 PBR Houses, Flush Curbs, Traffic Signals & Trees",
            "sbs": False,
        },
    ]

    run_list = [shots[shot_idx]] if shot_idx is not None else shots[:3]
    for sh in run_list:
        vc_x = 0.5 * (sh["cam_xz"][0] + sh["tgt_xz"][0])
        vc_z = 0.5 * (sh["cam_xz"][1] + sh["tgt_xz"][1])
        roi = (
            max(680.0, vc_x - 320.0),
            min(1340.0, vc_x + 320.0),
            max(-780.0, vc_z - 300.0),
            min(260.0, vc_z + 300.0),
        )
        sc, ts = build_full_world_scene(roi, vc_x, vc_z)
        sun_o = setup_eevee_and_sky(sc)

        cam_d = bpy.data.cameras.new("QA_Cam")
        cam_d.sensor_width = 36.0
        cam_d.clip_start = 0.25
        cam_d.clip_end = 1400.0
        cam_o = bpy.data.objects.new("QA_Cam", cam_d)
        sc.collection.objects.link(cam_o)
        sc.camera = cam_o

        el = math.radians(sh["sun_el"])
        az = math.radians(sh["sun_az"])
        sdir = Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), -math.sin(el)))
        sun_o.rotation_euler = sdir.to_track_quat("-Z", "Y").to_euler()
        if sh.get("nne_fill"):
            # Dedicated diffuse-only NNE backdrop illumination targeting z4_b113 (uf1_hotel_scirocco_corners.glb)
            # so its precast concrete panels read as light warm grey (sRGB ~ 168,165,160) with zero specular glare (#119)!
            fill_p = bpy.data.lights.new("W6A_NNE_BackdropBounce", type="POINT")
            fill_p.energy = 460000.0
            fill_p.color = (1.0, 0.98, 0.95)
            if hasattr(fill_p, "specular_factor"):
                fill_p.specular_factor = 0.0
            if hasattr(fill_p, "shadow_soft_size"):
                fill_p.shadow_soft_size = 22.0
            for sh_attr in ("use_shadow", "use_shadows"):
                if hasattr(fill_p, sh_attr):
                    setattr(fill_p, sh_attr, False)
            fill_po = bpy.data.objects.new("W6A_NNE_BackdropBounce", fill_p)
            fill_po.location = w2b(1058.0, -404.0, ts.surface_y(1058.0, -404.0, mode="max_ground") + 22.0)
            sc.collection.objects.link(fill_po)

        cx, cz = sh["cam_xz"]
        tx, tz = sh["tgt_xz"]
        cy = ts.surface_y(cx, cz, mode="road") + sh["cam_h"]
        ty = ts.surface_y(tx, tz, mode="max_ground") + sh["tgt_h"]
        cam_d.lens = sh["lens"]
        cam_o.location = w2b(cx, cz, cy)
        cam_o.rotation_euler = (w2b(tx, tz, ty) - cam_o.location).to_track_quat("-Z", "Y").to_euler()

        raw_png = os.path.join(TMP_DIR, f"{sh['name']}_raw.png")
        sc.render.filepath = raw_png
        bpy.ops.render.render(write_still=True)
        out_jpg = os.path.join(OUT_DIR if sh["sbs"] else TMP_DIR, f"{sh['name']}.jpg")
        compose_sbs_jpeg(sh["ref"], raw_png, out_jpg, sh["left_lbl"], sh["right_lbl"])
        if sh["sbs"]:
            import shutil
            r2_jpg = os.path.join(QA_R2_DIR, f"{sh['name']}.jpg")
            shutil.copy2(out_jpg, r2_jpg)
            r2_raw = os.path.join(QA_R2_DIR, f"{sh['name']}_raw.jpg")
            try:
                Image.open(raw_png).convert("RGB").save(r2_raw, format="JPEG", quality=88, progressive=False, optimize=True)
            except Exception:
                pass
        else:
            import shutil
            r2_jpg = os.path.join(QA_R2_DIR, f"{sh['name']}.jpg")
            shutil.copy2(out_jpg, r2_jpg)

    print("[W6-A QA DONE] Finished rendering requested shots!")
    sys.stdout.flush()
    os._exit(0)


if __name__ == "__main__":
    main()
