#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Fast Full-World Blender EEVEE QA & Side-by-Side Street View Comparison Renderer for Z4 / UF1.
Loads:
  - Live .fsb terrain, Poly Haven PBR-shaded GM_ASPHALT roads, road lane/crosswalk markings,
    and .fsb background buildings (masked by ALL masks in landmarks.json!)
  - ALL landmarks.json GLBs in range (uf1_*, bz_z4_*, zob_sector_*, uf2_*/bz_z3_*, baunatal_*)
  - ALL native tree_*_lod1.glb placements (z4_tree_*, zob_v10_tree_*, etc.) + non-cleared .fsb trees
  - 256px in-memory normal/roughness texture cap for fast llvmpipe rendering
  - Clean exit via sys.stdout.flush(); os._exit(0)

Outputs 4 Side-by-Side JPEG comparison sheets into:
  /home/user/.gemini/antigravity/brain/dc538804-6411-49e8-a859-3df201100547/sbs_z4_v2/
    1. compare_01_nordhoff_scirocco.jpg           (vs step_97_shot_1_shot1.png)
    2. compare_02_kirchbaunaer_roundabout_11f.jpg (vs step_103_shot_2_shot2.png)
    3. compare_03_kirchbaunaer_stone_wall_shell.jpg (vs step_109_shot_1_shot1.png)
    4. compare_04_cineplex_rathaus_fea1.jpg       (vs step_139_shot_1_shot1.png)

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

OUT_DIR = "/home/user/.gemini/antigravity/brain/dc538804-6411-49e8-a859-3df201100547/sbs_z4_v2"
TMP_DIR = os.path.join(OUT_DIR, "_raw_renders")
SV_DIR = "/home/user/baunatal_sv_refs/04_northeast_scirocco_cineplex_altenbauna"
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(TMP_DIR, exist_ok=True)

for _p in (REDZONE_DIR, V300_DIR, BASE_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import redzone_common as rc
import baunatal_core_fsb_utils as fsu
import ultra_pbr_kit as upk

TILES = [(ix, iz) for ix in range(400, 404) for iz in range(398, 401)]
SCENE_OX, SCENE_OZ, SCENE_Y0 = 980.0, -340.0, 205.0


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
    clear_all = bmasks + clear_boxes

    # 1. Build FSB Terrain + Poly Haven PBR Asphalt + Markings + Masked Background Buildings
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
    gv = [[bm.verts.new(w2b(float(x), float(z), ts.hgt_at(float(x), float(z)) - 0.08)) for x in gx] for z in gz]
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
            if m not in (0, 1, 2, 7, 10, 12, 13, 14):
                continue
            tri = gidx[k]
            xs, ys, zs = wx[tri], wy[tri], wz[tri]
            if xs.max() < rx0 or xs.min() > rx1 or zs.max() < rz0 or zs.min() > rz1:
                continue
            mi = 0 if m in (0, 13) else 1
            zo = 0.0 if m in (0, 13) else -0.02
            try:
                f = bm.faces.new((
                    bm.verts.new(w2b(float(xs[0]), float(zs[0]), float(ys[0]) + zo)),
                    bm.verts.new(w2b(float(xs[1]), float(zs[1]), float(ys[1]) + zo)),
                    bm.verts.new(w2b(float(xs[2]), float(zs[2]), float(ys[2]) + zo)),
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
                    try:
                        f = bm.faces.new((
                            bm.verts.new(w2b(float(xs[0]), float(zs[0]), float(ys[0]))),
                            bm.verts.new(w2b(float(xs[1]), float(zs[1]), float(ys[1]))),
                            bm.verts.new(w2b(float(xs[2]), float(zs[2]), float(ys[2]))),
                        ))
                        f.material_index = 3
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

    # 2. Import ALL landmarks.json building/streetscape GLBs & tree_*_lod1.glb entries in ROI!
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
            if dist_view > 190.0:
                continue
        else:
            is_hero_z4 = lid.startswith(("uf1_", "bz_z4_", "uf2_fea_east", "uf2_fea_streetscape_east", "zob_sector_marktplatz", "zob_sector_east_towers"))
            max_d = 310.0 if is_hero_z4 else 195.0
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
            loaded_glbs += 1
            cap_images_in_memory(quiet=True)

    # 3. Also populate non-cleared .fsb procedural trees in ROI (instancing tree_linden_lod1 / tree_broadleaf_lod1 near cameras!)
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
            if proto_keys and near_fsb_trees < 130:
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
        elif any(k in inm for k in ("sign", "stvo", "tha7", "atlas", "sett", "alucobond", "autumn")):
            cap = 768
        else:
            cap = 256
        if max(w, h) > cap:
            s = float(cap) / float(max(w, h))
            img.scale(max(16, int(round(w * s))), max(16, int(round(h * s))))
            resized += 1
    if not quiet:
        print(f"[QA RAM CAP] Kept={len(bpy.data.images)}, resized_256={resized}")
    gc.collect()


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

    world = bpy.data.worlds.new("Z4_QA_Sky")
    sc.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.68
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

    sun_d = bpy.data.lights.new("Z4_Sun", type="SUN")
    sun_d.energy = 4.2
    sun_d.color = (1.0, 0.96, 0.90)
    sun_d.angle = math.radians(1.5)
    sun_o = bpy.data.objects.new("Z4_Sun", sun_d)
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
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 24)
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
            "name": "compare_01_nordhoff_scirocco",
            "ref": os.path.join(SV_DIR, "step_97_shot_1_shot1.png"),
            "cam_xz": (1113.2, -416.5),
            "cam_h": 2.45,
            "tgt_xz": (1088.0, -356.0),
            "tgt_h": 3.10,
            "lens": 18.2,
            "sun_az": 215.0,
            "sun_el": 27.0,
            "left_lbl": "GOOGLE STREET VIEW: Heinrich-Nordhoff-Str. (step_97_shot_1)",
            "right_lbl": "DRIVESIM 3.0.0 Z4/UF1: Block Median, Angled Bays, Nimet/Doener & Scirocco",
        },
        {
            "name": "compare_02_kirchbaunaer_roundabout_11f",
            "ref": os.path.join(SV_DIR, "step_103_shot_2_shot2.png"),
            "cam_xz": (1080.8, -337.0),
            "cam_h": 2.42,
            "tgt_xz": (1043.0, -353.5),
            "tgt_h": 4.85,
            "lens": 17.8,
            "sun_az": 225.0,
            "sun_el": 28.0,
            "left_lbl": "GOOGLE STREET VIEW: Kirchbaunaer/FEA Roundabout & 11F Tower (step_103_shot_2)",
            "right_lbl": "DRIVESIM 3.0.0 Z4/UF1: Granite Cobble Apron, White Curb & 11F Yellow/Red Tower",
        },
        {
            "name": "compare_03_kirchbaunaer_stone_wall_shell",
            "ref": os.path.join(SV_DIR, "step_109_shot_1_shot1.png"),
            "cam_xz": (1041.0, -245.5),
            "cam_h": 2.45,
            "tgt_xz": (1009.5, -193.0),
            "tgt_h": 3.25,
            "lens": 18.5,
            "sun_az": 205.0,
            "sun_el": 25.0,
            "left_lbl": "GOOGLE STREET VIEW: 9 Kirchbaunaer Str., Stone Wall & Shell (step_109_shot_1)",
            "right_lbl": "DRIVESIM 3.0.0 Z4/UF1: Stone Wall, Block Lay-By, Shell Station & 10F Brick Tower",
        },
        {
            "name": "compare_04_cineplex_rathaus_fea1",
            "ref": os.path.join(SV_DIR, "step_139_shot_1_shot1.png"),
            "cam_xz": (781.8, -352.6),
            "cam_h": 2.45,
            "tgt_xz": (902.0, -355.5),
            "tgt_h": 4.15,
            "lens": 18.4,
            "sun_az": 155.0,
            "sun_el": 26.0,
            "left_lbl": "GOOGLE STREET VIEW: 1 Friedrich-Ebert-Allee, Cineplex & Rathaus (step_139_shot_1)",
            "right_lbl": "DRIVESIM 3.0.0 Z4/UF1: Modernist Cineplex Pavilion, Lay-Bys/Trees & 5F Rathaus",
        },
    ]

    run_list = [shots[shot_idx]] if shot_idx is not None else shots
    vc_x = 0.5 * (run_list[0]["cam_xz"][0] + run_list[0]["tgt_xz"][0]) if shot_idx is not None else 960.0
    vc_z = 0.5 * (run_list[0]["cam_xz"][1] + run_list[0]["tgt_xz"][1]) if shot_idx is not None else -330.0
    roi = (max(580.0, vc_x - 340.0), min(1360.0, vc_x + 340.0), max(-620.0, vc_z - 320.0), min(20.0, vc_z + 320.0))

    sc, ts = build_full_world_scene(roi, vc_x, vc_z)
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
        cy = ts.surface_y(cx, cz, mode="road") + sh["cam_h"]
        ty = ts.surface_y(tx, tz, mode="max_ground") + sh["tgt_h"]
        cam_d.lens = sh["lens"]
        cam_o.location = w2b(cx, cz, cy)
        cam_o.rotation_euler = (w2b(tx, tz, ty) - cam_o.location).to_track_quat("-Z", "Y").to_euler()

        raw_png = os.path.join(TMP_DIR, f"{sh['name']}_raw.png")
        sc.render.filepath = raw_png
        bpy.ops.render.render(write_still=True)
        out_jpg = os.path.join(OUT_DIR, f"{sh['name']}.jpg")
        compose_sbs_jpeg(sh["ref"], raw_png, out_jpg, sh["left_lbl"], sh["right_lbl"])

    print("[DONE] Rendered all 4 Z4/UF1 Side-by-Side QA comparison sheets!")
    sys.stdout.flush()
    os._exit(0)


if __name__ == "__main__":
    main()
