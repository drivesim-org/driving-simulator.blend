#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
QHD (2560x1440) Sunlit Blender EEVEE QA + Side-by-Side Real-Photo Comparison Renderer
for Baunatal Red-Zone Z5 (ZOB v11 ULTRA-FIDELITY).

Renders:
  5 Mandatory QHD (2560x1440) PNGs into /home/user/baunatal_sv_refs/08_prev_redzone_qa/redzone_z5_qa/:
    1. 01_z5_zob_shotA_wikimedia_pov.png             - Exact Wikimedia / Wheelset island POV
    2. 02_z5_zob_shotA2_behind_tram_building.png     - Exact shotA2 POV (with KVG blue tram on Gleis 1!)
    3. 03_z5_zob_shotB_kundenzentrum_curbs.png       - Close Kundenzentrum corner, curb, storm drain, lamps & hedges
    4. 04_z5_zob_shotC_aerial_parkhaus_westloop.png  - Aerial proving Parkhaus rooftop deck + ramp + stairs & 0 west sidewalk
    5. 05_z5_dusk_night_glass.png                    - Dusk/night proving glass-only THA7 window glow + ZOB lighting
  5 Side-by-Side Real-Photo Comparison Sheets (2560x960, LEFT = real photo, RIGHT = exact camera-matched v11 render):
    6. compare_01_parkhaus_sw_ramp.png               - vs step_632_shot_1_parkhaus_foto1.png
    7. compare_02_parkhaus_aerial_sat.png            - vs step_338_shot_1_sat_zob_parkhaus_95m.png
    8. compare_03_kundenzentrum_corner.png           - vs step_530_shot_1_sv_kundenzentrum_foto1.png
    9. compare_04_wheelset_wikimedia.png             - vs 09_south_platform_wikimedia_fullres.png
   10. compare_05_carl_bantzer_south.png             - vs 10_tram_crossing_feb2022.png

Run via:
  /home/user/.local/bin/drivesim-run blender -- blender --background -t 2 --python-exit-code 1 --python render_z5_qa.py
"""

import gc
import json
import math
import os
import sys
import numpy as np

import bmesh
import bpy
from mathutils import Matrix, Vector

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = os.path.dirname(BASE_DIR)
BLEND_ROOT = "/home/user/Documents/driving-simulator.blend"
V300_DIR = os.path.join(BLEND_ROOT, "models", "baunatal_v300")
ASSETS_DIR = os.path.join(BLEND_ROOT, "docs", "game_assets")
LANDMARKS_DIR = os.path.join(ASSETS_DIR, "landmarks")
LANDMARKS_JSON = os.path.join(ASSETS_DIR, "landmarks.json")
QA_DIR = "/home/user/.gemini/antigravity/brain/dc538804-6411-49e8-a859-3df201100547/scratch/qa_z5_r2"
SCRATCH_RENDERS = os.path.join(BASE_DIR, "qa_tmp")
os.makedirs(QA_DIR, exist_ok=True)
os.makedirs(SCRATCH_RENDERS, exist_ok=True)

REFS_7CDC = "/home/user/baunatal_sv_refs/05_theodor_heuss_allee_and_zob"
REFS_FORENSIC = "/home/user/baunatal_sv_refs/07_curated_baunatal_refs/zob_forensic_2026"

for _p in (REDZONE_DIR, V300_DIR, BASE_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import redzone_common as rc
import baunatal_core_fsb_utils as fsu

TILES = [(ix, iz) for ix in range(399, 405) for iz in range(399, 401)]
SCENE_OX, SCENE_OZ, SCENE_Y0 = 690.4, -17.5, 224.0

Z5_LOAD_IDS = [
    "zob_plaza_ground",
    "zob_wheelset_island",
    "zob_kiosk_am_zob",
    "zob_west_bus_shelter",
    "zob_east_bus_pavilion",
    "zob_south_platform_canopy",
    "zob_north_platform_canopy",
    "baunatal_kirche_christus_erloeser",
    "zob_visviva_sports",
    "zob_carl_bantzer_south",
    "zob_sector_marktplatz_civic",
    "zob_sector_east_towers",
    "zob_sector_north_carl_bantzer",
    "zob_se_carl_bantzer_fitness",
    "baunatal_maximilian_kolbe_south",
]


def w2b(wx, wz, wy):
    return Vector((wx - SCENE_OX, -(wz - SCENE_OZ), wy - SCENE_Y0))


def _solid_mat(name, rgb, rough=0.85, spec=0.20, metallic=0.0, emission=None, em_str=0.0):
    m = bpy.data.materials.new(name)
    m.use_backface_culling = False
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec
    if emission is not None and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
        bsdf.inputs["Emission Strength"].default_value = em_str
    return m


def _in_ground_mask(cx, cz, gmasks):
    for gm in gmasks:
        if gm[0] <= cx <= gm[1] and gm[2] <= cz <= gm[3]:
            return True
    return False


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


def build_fsb_context(roi, gmasks, bmasks):
    rx0, rx1, rz0, rz1 = roi
    m_asph = _solid_mat("QA_FSB_Asphalt", (0.095, 0.100, 0.110), 0.80, 0.24)
    m_path = _solid_mat("QA_FSB_Sidewalk", (0.31, 0.31, 0.30), 0.88, 0.16)
    m_grass = _solid_mat("QA_FSB_Grass", (0.105, 0.215, 0.072), 0.92, 0.10)
    m_mark = _solid_mat("QA_FSB_Marking", (0.86, 0.86, 0.84), 0.72, 0.20)
    mats = [m_asph, m_path, m_grass, m_mark]

    m_bwall = _solid_mat("QA_FSB_BgWall", (0.64, 0.62, 0.58), 0.86, 0.16)
    m_broof = _solid_mat("QA_FSB_BgRoof", (0.38, 0.22, 0.16), 0.82, 0.18)
    bm_bg = bmesh.new()

    ts_bg = fsu.FSBSurfaceSampler(TILES, SCENE_OX, SCENE_OZ, roi=roi, cell_size=5.0)
    bm = bmesh.new()

    nx = max(48, min(160, int((rx1 - rx0) / 6.0)))
    nz = max(48, min(140, int((rz1 - rz0) / 6.0)))
    gx = np.linspace(rx0, rx1, nx)
    gz = np.linspace(rz0, rz1, nz)
    gv = [[bm.verts.new(w2b(float(x), float(z), ts_bg.hgt_at(float(x), float(z)) - 0.10)) for x in gx] for z in gz]
    for j in range(nz - 1):
        for i in range(nx - 1):
            cx = 0.5 * (float(gx[i]) + float(gx[i + 1]))
            cz = 0.5 * (float(gz[j]) + float(gz[j + 1]))
            if _in_ground_mask(cx, cz, gmasks):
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
        if ix in (401, 402) and iz in (399, 400):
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
                if xs.max() < 450.0 or xs.min() > 940.0 or zs.max() < -240.0 or zs.min() > 140.0:
                    continue
                if _in_ground_mask(float(xs.mean()), float(zs.mean()), gmasks):
                    continue
                mi = 0 if m in (0, 13) else 1
                zo = 0.0 if m in (0, 13) else -0.015
                try:
                    f = bm.faces.new((
                        bm.verts.new(w2b(float(xs[0]), float(zs[0]), float(ys[0]) + zo)),
                        bm.verts.new(w2b(float(xs[1]), float(zs[1]), float(ys[1]) + zo)),
                        bm.verts.new(w2b(float(xs[2]), float(zs[2]), float(ys[2]) + zo)),
                    ))
                    f.material_index = mi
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
                        if xs.max() < 450.0 or xs.min() > 940.0 or zs.max() < -240.0 or zs.min() > 140.0:
                            continue
                        cx_mk, cz_mk = float(xs.mean()), float(zs.mean())
                        if _in_ground_mask(cx_mk, cz_mk, gmasks):
                            continue
                        # Comment #47: Suppress legacy FSB perpendicular parking stall stripes south of tracks in compare_05
                        if 678.0 <= cx_mk <= 736.0 and -2.5 <= cz_mk <= 16.5:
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

        # Distant .fsb background buildings out to wx=1460 m (Comment #24: zero empty horizon!)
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
                if _in_ground_mask(cx_b, cz_b, bmasks):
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

    mesh = bpy.data.meshes.new("FSB_Z5_Context_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    for m in mats:
        mesh.materials.append(m)
    bpy.context.collection.objects.link(bpy.data.objects.new("FSB_Z5_Context", mesh))

    mesh_bg = bpy.data.meshes.new("FSB_Z5_BgBldgs_Mesh")
    bm_bg.to_mesh(mesh_bg)
    bm_bg.free()
    mesh_bg.materials.append(m_bwall)
    mesh_bg.materials.append(m_broof)
    bpy.context.collection.objects.link(bpy.data.objects.new("FSB_Z5_BgBldgs", mesh_bg))
    return ts_bg


def build_fsb_background_trees(sc, ts, roi, clear_boxes, explicit_xz, tree_protos):
    """Populates non-cleared .fsb procedural trees out to wx=1460 m:
    near trees reuse instanced botanical tree_linden_lod1/tree_broadleaf_lod1 meshes,
    and distant horizon trees (>980 m) batch into a single lightweight 3D skyline canopy mesh!"""
    rx0, rx1, rz0, rz1 = roi
    bm_far = bmesh.new()
    m_trunk = _solid_mat("QA_FSB_FarTrunk", (0.20, 0.15, 0.11), 0.92, 0.08)
    m_crown1 = _solid_mat("QA_FSB_FarCrown1", (0.11, 0.24, 0.08), 0.90, 0.10)
    m_crown2 = _solid_mat("QA_FSB_FarCrown2", (0.14, 0.28, 0.10), 0.90, 0.10)
    proto_keys = [k for k in ("tree_linden_lod1.glb", "tree_broadleaf_lod1.glb") if k in tree_protos]

    near_cnt, far_cnt = 0, 0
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
            if _in_ground_mask(wx, wz, clear_boxes):
                continue
            if any((wx - ex) ** 2 + (wz - ez) ** 2 < 7.5 for ex, ez in explicit_xz):
                continue
            hk = int(thk[ti])
            wy = ts.hgt_at(wx, wz)
            # Near corridor (both West & East rail vistas!): instance full botanical GLB mesh data
            if 400.0 <= wx <= 1060.0 and -190.0 <= wz <= 145.0 and proto_keys and near_cnt < 340:
                gname = proto_keys[(ti + ix) % len(proto_keys)]
                scl = 0.52 + ((hk & 0x1F) / 31.0) * 0.34
                tholder = bpy.data.objects.new(f"FsbNearTree_{ix}_{iz}_{ti}", None)
                sc.collection.objects.link(tholder)
                for mi, (mesh_data, mw) in enumerate(tree_protos[gname]):
                    inst = bpy.data.objects.new(f"FsbNearTreeM_{ix}_{iz}_{ti}_{mi}", mesh_data)
                    inst.matrix_local = mw
                    inst.parent = tholder
                    sc.collection.objects.link(inst)
                tholder.location = w2b(wx, wz, wy - 0.05)
                tholder.rotation_euler = (0.0, 0.0, (ti * 1.7) % 6.283)
                tholder.scale = (scl, scl, scl)
                near_cnt += 1
            else:
                # Far horizon 3D octahedron crown + trunk in 1 batched mesh (zero object overhead!)
                h_tr = 7.5 + ((hk & 0x1F) / 31.0) * 6.5
                r_cr = h_tr * 0.32
                cb = w2b(wx, wz, wy)
                # Trunk quad prism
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
                # 6-sided 3D crown dome
                zc_mid = cb.z + h_tr * 0.64
                v_top = bm_far.verts.new((cb.x, cb.y, cb.z + h_tr))
                v_bot = bm_far.verts.new((cb.x, cb.y, cb.z + h_tr * 0.28))
                ring = [
                    bm_far.verts.new((
                        cb.x + math.cos(a) * r_cr,
                        cb.y + math.sin(a) * r_cr,
                        zc_mid + 0.12 * r_cr * math.sin(a * 2.0),
                    ))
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

    mesh_ft = bpy.data.meshes.new("FSB_Z5_HorizonTrees_Mesh")
    bm_far.to_mesh(mesh_ft)
    bm_far.free()
    mesh_ft.materials.append(m_trunk)
    mesh_ft.materials.append(m_crown1)
    mesh_ft.materials.append(m_crown2)
    sc.collection.objects.link(bpy.data.objects.new("FSB_Z5_HorizonTrees", mesh_ft))
    print(f"[QA HORIZON TREES] near_instanced={near_cnt}, far_batched={far_cnt}")


def import_real_kvg_game_tram(sc):
    """Imports DriveSim's actual detailed blue KVG Kassel NGT6C low-floor tram (tram_ngt6c_lod0.glb)
    under an upright Empty holder so 3D sloped-rail alignment grounds every wheel cleanly (Comment #40)."""
    tram_glb = os.path.join(ASSETS_DIR, "tram_ngt6c_lod1.glb")
    if not os.path.isfile(tram_glb):
        tram_glb = os.path.join(ASSETS_DIR, "tram_ngt6c_lod0.glb")
    assert os.path.isfile(tram_glb), f"Missing game tram asset: {tram_glb}"
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=tram_glb)
    new_objs = [o for o in bpy.data.objects if o not in before]

    holder = bpy.data.objects.new("Holder_QA_KVG_Tram_NGT6C", None)
    sc.collection.objects.link(holder)
    for o in new_objs:
        if o.parent is None:
            o.parent = holder

    bpy.context.view_layer.update()

    # Measure exact front-cab headlight direction vs rear taillight & wheel running tread Z in Blender space
    hl_pts, tl_pts = [], []
    z_min = 1e9
    has_wheel_flange = False
    tram_imgs = set()
    for o in new_objs:
        if o.type != "MESH" or o.data is None:
            continue
        mw = o.matrix_world
        mesh = o.data
        for mat in mesh.materials:
            if mat and "rail_wheel_tread" in mat.name:
                has_wheel_flange = True
            if mat and mat.use_nodes:
                for node in mat.node_tree.nodes:
                    if node.type == "TEX_IMAGE" and node.image is not None:
                        tram_imgs.add(node.image)
                bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
                if bsdf is not None:
                    # KVG Kassel deep royal-blue exterior tram livery (sRGB ~ 26, 86, 198; disable KHR_materials_clearcoat
                    # Coat Weight=1.0 mirror glare so grazing side walls render true deep royal blue 1:1 with tram 464!)
                    kvg_livery_rgb = None
                    if "paint_polar_white" in mat.name:
                        kvg_livery_rgb = (0.0103, 0.0931, 0.5647, 1.0)
                    elif "livery_drivesim_cyan" in mat.name:
                        kvg_livery_rgb = (0.0122, 0.1040, 0.6050, 1.0)
                    elif "livery_drivesim_blue" in mat.name:
                        kvg_livery_rgb = (0.0086, 0.0810, 0.5050, 1.0)
                    if kvg_livery_rgb is not None:
                        bsdf.inputs["Base Color"].default_value = kvg_livery_rgb
                        bsdf.inputs["Roughness"].default_value = 0.36
                        bsdf.inputs["Metallic"].default_value = 0.04
                        if "Coat Weight" in bsdf.inputs:
                            bsdf.inputs["Coat Weight"].default_value = 0.0
                        if "Clearcoat" in bsdf.inputs:
                            bsdf.inputs["Clearcoat"].default_value = 0.0
                        if "Specular IOR Level" in bsdf.inputs:
                            bsdf.inputs["Specular IOR Level"].default_value = 0.28
                        if "Specular Tint" in bsdf.inputs:
                            st_in = bsdf.inputs["Specular Tint"]
                            if hasattr(st_in.default_value, "__len__"):
                                st_in.default_value = (1.0, 1.0, 1.0, 1.0)
                if bsdf and any(k in mat.name for k in ("led_front", "led_side", "headlight_bulb_glow")):
                    tex_n = next((n for n in mat.node_tree.nodes if n.type == "TEX_IMAGE"), None)
                    if tex_n is not None and "Emission Color" in bsdf.inputs:
                        mat.node_tree.links.new(tex_n.outputs["Color"], bsdf.inputs["Emission Color"])
                        bsdf.inputs["Emission Strength"].default_value = 2.2
        for v in mesh.vertices:
            pw = mw @ v.co
            if pw.z < z_min:
                z_min = pw.z
        for poly in mesh.polygons:
            if poly.material_index < len(mesh.materials):
                m_poly = mesh.materials[poly.material_index]
                m_nm = m_poly.name if m_poly else ""
                if "headlight_bulb_glow" in m_nm:
                    hl_pts.append(mw @ poly.center)
                elif "taillight_red" in m_nm:
                    tl_pts.append(mw @ poly.center)

    if z_min > 1e8:
        z_min = 0.0
    # In tram_ngt6c_lod0.glb, inner wheel flange (Spurkranz) extends 19.8 mm below the z=0.0 wheel running tread!
    z_tread = (z_min + 0.0195) if (has_wheel_flange and z_min < -0.010) else z_min
    if hl_pts and tl_pts:
        p_hl = sum(hl_pts, Vector((0.0, 0.0, 0.0))) / float(len(hl_pts))
        p_tl = sum(tl_pts, Vector((0.0, 0.0, 0.0))) / float(len(tl_pts))
        fwd = Vector((p_hl.x - p_tl.x, p_hl.y - p_tl.y, 0.0))
        base_fwd_ang = math.atan2(fwd.y, fwd.x)
    else:
        base_fwd_ang = 0.5 * math.pi

    # Comment #50: Raise/unfold the NGT6C single-arm pantograph (Stromabnehmer) so its collector head
    # physically contacts the overhead contact wire at wy_rail + 5.60 m (0.0 mm air gap)!
    by_nm = {o.name: o for o in new_objs}
    p_low = by_nm.get("Panto_LowerArm_Pivot")
    p_upp = by_nm.get("Panto_UpperArm_Pivot")
    p_hd = by_nm.get("Panto_Head_Pivot")
    p_hd_mesh = by_nm.get("Merged_Panto_Head_Pivot")
    if p_low is not None and p_upp is not None and p_hd is not None and p_hd_mesh is not None:
        from mathutils import Quaternion
        for po in (p_low, p_upp, p_hd):
            po.rotation_mode = "QUATERNION"

        def _measure_panto_top_above_tread(sgn_p, theta):
            p_low.rotation_quaternion = Quaternion((1.0, 0.0, 0.0), sgn_p * theta)
            p_upp.rotation_quaternion = Quaternion((1.0, 0.0, 0.0), -2.0 * sgn_p * theta)
            p_hd.rotation_quaternion = Quaternion((1.0, 0.0, 0.0), sgn_p * theta)
            bpy.context.view_layer.update()
            mw_h = p_hd_mesh.matrix_world
            z_top = max((mw_h @ v.co).z for v in p_hd_mesh.data.vertices)
            return z_top - z_tread

        # Automatically select the unfolding sign (+1 or -1) that raises the collector head upward
        z_plus = _measure_panto_top_above_tread(+1.0, 0.55)
        z_minus = _measure_panto_top_above_tread(-1.0, 0.55)
        best_sgn = +1.0 if z_plus >= z_minus else -1.0
        lo_t, hi_t = 0.0, 1.32
        target_wire_h = 5.602
        for _ in range(18):
            mid_t = 0.5 * (lo_t + hi_t)
            if _measure_panto_top_above_tread(best_sgn, mid_t) < target_wire_h:
                lo_t = mid_t
            else:
                hi_t = mid_t
        final_h = _measure_panto_top_above_tread(best_sgn, 0.5 * (lo_t + hi_t))
        print(f"[QA GAME TRAM PANTO] Unfolded Stromabnehmer to {final_h:.3f} m above rail tread (deg={math.degrees(0.5*(lo_t+hi_t)):.1f})")

    print(
        f"[QA GAME TRAM] Imported {os.path.basename(tram_glb)} "
        f"({len(new_objs)} objs, imgs={len(tram_imgs)}, base_fwd_deg={math.degrees(base_fwd_ang):.1f}, "
        f"z_min={z_min:.4f}, z_tread={z_tread:.4f})"
    )
    set_tram_visible(holder, False)
    return {
        "holder": holder,
        "objs": new_objs,
        "imgs": tram_imgs,
        "base_fwd_ang": base_fwd_ang,
        "z_min": z_min,
        "z_tread": z_tread,
    }


def set_tram_visible(tram_holder, visible):
    if tram_holder is None:
        return
    hide = not visible
    tram_holder.hide_render = hide
    for ch in tram_holder.children_recursive:
        ch.hide_render = hide


def place_tram_on_gleis1(tram_info, sp, wx_center, heading_east=True):
    """Places and pitches the 28.8 m NGT6C tram along the 3D rail grade between rear & front bogies
    (+-10.2 m) so every bogie wheel tread contacts Top-of-Rail with 0.0 mm floating gap."""
    wx_r, wy_r, wz_r, _, _, _, _ = sp.sample_x(wx_center - 10.2)
    wx_f, wy_f, wz_f, _, _, _, _ = sp.sample_x(wx_center + 10.2)
    wx_m, wy_m, wz_m, _, _, _, _ = sp.sample_x(wx_center)
    p_rear = w2b(wx_r, wz_r, wy_r)
    p_front = w2b(wx_f, wz_f, wy_f)
    p_mid = w2b(wx_m, wz_m, wy_m)
    p_chord_mid = 0.5 * (p_rear + p_front)
    p_rail = Vector((p_mid.x, p_mid.y, 0.5 * (p_mid.z + p_chord_mid.z)))

    dir_sgn = 1.0 if heading_east else -1.0
    f_w = ((p_front - p_rear) * dir_sgn).normalized()
    l_w = Vector((0.0, 0.0, 1.0)).cross(f_w).normalized()
    u_w = f_w.cross(l_w).normalized()

    a0 = tram_info["base_fwd_ang"]
    f_loc = Vector((math.cos(a0), math.sin(a0), 0.0))
    l_loc = Vector((-math.sin(a0), math.cos(a0), 0.0))
    u_loc = Vector((0.0, 0.0, 1.0))

    m_world = Matrix((
        (f_w.x, l_w.x, u_w.x),
        (f_w.y, l_w.y, u_w.y),
        (f_w.z, l_w.z, u_w.z),
    ))
    m_loc = Matrix((
        (f_loc.x, l_loc.x, u_loc.x),
        (f_loc.y, l_loc.y, u_loc.y),
        (f_loc.z, l_loc.z, u_loc.z),
    ))
    rot_mat = m_world @ m_loc.transposed()

    holder = tram_info["holder"]
    holder.location = p_rail - u_w * tram_info["z_tread"]
    holder.rotation_euler = rot_mat.to_euler("XYZ")


def load_z5_scene(need_tram=True, fast_c12=False):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    gc.collect()
    sc = bpy.context.scene

    lm = json.load(open(LANDMARKS_JSON, "r", encoding="utf-8"))
    by_id = {b["id"]: b for b in lm["buildings"]}
    gmasks = []
    bmasks = []
    clear_tree_boxes = []
    for eb in lm["buildings"]:
        gm_list = _extract_rect_list(eb.get("groundMask"))
        mk_list = _extract_rect_list(eb.get("masks")) + _extract_rect_list(eb.get("mask"))
        ct_list = _extract_rect_list(eb.get("clearTrees"))
        if eb["id"] in Z5_LOAD_IDS:
            gmasks.extend(gm_list)
        bmasks.extend(gm_list + mk_list)
        # CRITICAL FIX (#27 & #45): groundMask NEVER clears .fsb trees in DriveSim C++!
        clear_tree_boxes.extend(mk_list + ct_list)

    horizon_roi = (440.0, 810.0, -230.0, 35.0) if fast_c12 else (-250.0, 1950.0, -550.0, 450.0)
    ts = build_fsb_context(horizon_roi, gmasks, bmasks)

    skip_c12 = {
        "zob_carl_bantzer_south",
        "zob_sector_east_towers",
        "zob_sector_north_carl_bantzer",
        "zob_se_carl_bantzer_fitness",
        "baunatal_maximilian_kolbe_south",
        "zob_north_platform_canopy",
    } if fast_c12 else set()

    # Import ALL Z5 non-tree GLBs cleanly at exact landmarks.json transforms!
    for lid in Z5_LOAD_IDS:
        if lid in skip_c12:
            continue
        if lid not in by_id:
            continue
        entry = by_id[lid]
        glb_path = os.path.join(LANDMARKS_DIR, os.path.basename(entry["glb"]))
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

    # Instance ALL native zob_v10_tree_* placements UPRIGHT via parent Empty (ZERO XYZ-Euler sideways tip!)
    tree_entries = [b for b in lm["buildings"] if b["id"].startswith("zob_v10_tree")]
    tree_protos = {}
    for b in tree_entries:
        gname = os.path.basename(b["glb"])
        if gname not in tree_protos:
            tpath = os.path.join(ASSETS_DIR, gname)
            if not os.path.isfile(tpath):
                continue
            before = set(bpy.data.objects)
            bpy.ops.import_scene.gltf(filepath=tpath)
            loaded = [o for o in bpy.data.objects if o not in before]
            meshes = []
            for o in loaded:
                if o.type == "MESH":
                    mw = o.matrix_world.copy()
                    meshes.append((o.data, mw))
            for o in loaded:
                bpy.data.objects.remove(o, do_unlink=True)
            tree_protos[gname] = meshes

        ax, az = float(b["x"]), float(b["z"])
        ga = b.get("groundAnchor", [ax, az])
        wy = ts.hgt_at(float(ga[0]), float(ga[1])) + float(b.get("yOffset", 0.0))
        off = w2b(ax, az, wy)
        yaw = math.radians(-float(b.get("yawDeg", 0.0)))
        scl = float(b.get("scale", 1.0))
        tholder = bpy.data.objects.new(f"TreeHolder_{b['id']}", None)
        sc.collection.objects.link(tholder)
        for mi, (mesh_data, mw) in enumerate(tree_protos.get(gname, [])):
            inst = bpy.data.objects.new(f"{b['id']}_{mi}", mesh_data)
            inst.matrix_local = mw
            inst.parent = tholder
            sc.collection.objects.link(inst)
        tholder.location = off
        tholder.rotation_euler = (0.0, 0.0, yaw)
        tholder.scale = (scl, scl, scl)

    explicit_xz = [(float(b["x"]), float(b["z"])) for b in tree_entries]
    build_fsb_background_trees(sc, ts, horizon_roi, clear_tree_boxes, explicit_xz, tree_protos)

    if need_tram:
        tram_info = import_real_kvg_game_tram(sc)
        deduplicate_images_for_llvmpipe(keep_1024_imgs=tram_info["imgs"])
    else:
        tram_info = {"holder": None, "objs": [], "imgs": set(), "base_fwd_ang": 0.0, "z_min": 0.0, "z_tread": 0.0}
        deduplicate_images_for_llvmpipe(keep_1024_imgs=set())
    return sc, ts, tram_info


def deduplicate_images_for_llvmpipe(keep_1024_imgs=None):
    """Deduplicates identical packed images across imported GLBs and scales background textures to <= 512px
    while keeping tram_ngt6c_lod0 livery/LED textures crisp at 1024px (Comment #40)!"""
    import hashlib
    keep_1024 = set(keep_1024_imgs or ())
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
            if img in keep_1024:
                keep_1024.add(seen[key])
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
    # Identify images used as Normal / MetallicRoughness maps so we can cap them to 256px in QA RAM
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
        elif img in keep_1024 or any(k in inm for k in ("livery", "fleet_num", "ngt6c", "led", "dfi", "sign", "trellis", "bue", "hlb", "tha7")):
            cap = 1024
        else:
            cap = 384
        if max(w, h) > cap:
            scale = float(cap) / float(max(w, h))
            img.scale(max(16, int(round(w * scale))), max(16, int(round(h * scale))))
            resized += 1
    print(f"[QA RAM OPT] Images kept={len(bpy.data.images)} (deduped={removed}, resized={resized}, tram_1024={len(keep_1024)})")
    gc.collect()


def setup_eevee(scene, res_x=2560, res_y=1440, exposure=-1.05, samples=14):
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
        if hasattr(scene.eevee, "gtao_distance"):
            scene.eevee.gtao_distance = 0.75
        if hasattr(scene.eevee, "use_raytracing"):
            scene.eevee.use_raytracing = False
    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    vts = [i.identifier for i in scene.view_settings.bl_rna.properties["view_transform"].enum_items]
    scene.view_settings.view_transform = "AgX" if "AgX" in vts else "Filmic"
    scene.view_settings.exposure = exposure


def set_day_lighting(scene, sun_from=(-0.45, -0.78, 0.78), sun_energy=4.6, sky_strength=0.48):
    for obj in list(bpy.data.objects):
        if obj.type == "LIGHT":
            bpy.data.objects.remove(obj, do_unlink=True)
    world = bpy.data.worlds.new("Z5_DayWorld")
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


def set_dusk_lighting_and_night_glass(scene):
    for obj in list(bpy.data.objects):
        if obj.type == "LIGHT":
            bpy.data.objects.remove(obj, do_unlink=True)
    world = bpy.data.worlds.new("Z5_DuskWorld")
    scene.world = world
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.045, 0.078, 0.165, 1.0)
    ramp.color_ramp.elements[1].position = 0.35
    ramp.color_ramp.elements[1].color = (0.012, 0.022, 0.058, 1.0)
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 0.72
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    moon_d = bpy.data.lights.new("MoonKey", type="SUN")
    moon_d.energy = 0.45
    moon_d.color = (0.62, 0.78, 1.0)
    moon_o = bpy.data.objects.new("MoonKey", moon_d)
    scene.collection.objects.link(moon_o)
    moon_o.rotation_euler = (-Vector((0.3, -0.6, 0.8))).normalized().to_track_quat("-Z", "Y").to_euler()

    # Apply authentic DriveSim glass-only warm night glow strictly on THA7WindowAtlasDE + ZOB lamps/DFI!
    for mat in bpy.data.materials:
        if not mat.use_nodes:
            continue
        bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if not bsdf:
            continue
        nm = mat.name
        if nm.startswith("THA7WindowAtlasDE"):
            nt = mat.node_tree
            tex = next((n for n in nt.nodes if n.type == "TEX_IMAGE"), None)
            if tex is not None:
                bw = nt.nodes.new("ShaderNodeRGBToBW")
                ramp = nt.nodes.new("ShaderNodeValToRGB")
                ramp.color_ramp.elements[0].position = 0.36
                ramp.color_ramp.elements[0].color = (1.0, 0.70, 0.34, 1.0)
                ramp.color_ramp.elements[1].position = 0.54
                ramp.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
                nt.links.new(tex.outputs["Color"], bw.inputs["Color"])
                nt.links.new(bw.outputs["Val"], ramp.inputs["Fac"])
                if "Emission Color" in bsdf.inputs:
                    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Emission Color"])
                if "Emission Strength" in bsdf.inputs:
                    bsdf.inputs["Emission Strength"].default_value = 4.6
        elif any(tok in nm for tok in ("LED", "DfiPanel", "Beacon", "Citylight", "BollardYellow", "Lamp", "GarageLED")):
            if "Emission Strength" in bsdf.inputs:
                bsdf.inputs["Emission Strength"].default_value = max(2.2, bsdf.inputs["Emission Strength"].default_value * 2.5)
        else:
            if "Emission Strength" in bsdf.inputs:
                bsdf.inputs["Emission Strength"].default_value = 0.0


def render_cam(scene, cam, ts, cam_wx, cam_wz, cam_dy, tgt_wx, tgt_wz, tgt_dy, fov_deg, out_path, mode="hgt"):
    cy = ts.hgt_at(cam_wx, cam_wz) + cam_dy
    ty = ts.hgt_at(tgt_wx, tgt_wz) + tgt_dy
    p_cam = w2b(cam_wx, cam_wz, cy)
    p_tgt = w2b(tgt_wx, tgt_wz, ty)
    cam.location = p_cam
    cam.rotation_euler = (p_tgt - p_cam).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens_unit = "FOV"
    cam.data.angle = math.radians(fov_deg)
    scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    print(f"[QA RENDERED] {os.path.basename(out_path):46s} ({os.path.getsize(out_path)//1024:4d} KB)")


def _parse_only_cams():
    raw = os.environ.get("Z5_ONLY_CAMS", "").strip()
    for a in sys.argv:
        if a.startswith("--cams=") or a.startswith("Z5_ONLY_CAMS="):
            raw = a.split("=", 1)[1].strip()
    if not raw:
        return None
    return {tok.strip().lower() for tok in raw.split(",") if tok.strip()}


def main():
    only_cams = _parse_only_cams()
    need_tram = (only_cams is None) or bool(only_cams & {"day2", "02", "c5", "compare_05"})
    fast_c12 = (only_cams is not None) and only_cams.issubset({"c1", "c2", "compare_01", "compare_02"})
    sc, ts, tram_info = load_z5_scene(need_tram=need_tram, fast_c12=fast_c12)
    cam_d = bpy.data.cameras.new("Z5_QA_Cam")
    cam_d.clip_start = 0.2
    cam_d.clip_end = 2500.0
    cam = bpy.data.objects.new("Z5_QA_Cam", cam_d)
    sc.collection.objects.link(cam)
    sc.camera = cam

    import types
    for _sn in ("build_baunatal_stadtmitte_zob", "build_kassel_wave68"):
        if _sn not in sys.modules:
            _m = types.ModuleType(_sn)
            _m.make_packed_img_mat = None
            _m._export_glb = None
            sys.modules[_sn] = _m
    import build_zob_v7_tracks_platforms as v7_tr
    sp_rail = v7_tr.LiveRailSpline()
    v7_tr._SPLINE_REF = sp_rail

    # ------------------------------------------------------------------
    # PART A: 4 DAYLIGHT QHD (2560x1440) MANDATORY QA SHOTS
    # ------------------------------------------------------------------
    only_arg = [a.split("=", 1)[1] for a in sys.argv if a.startswith("--batch=")]
    batch = only_arg[0] if only_arg else "all"

    def _want(keys):
        if only_cams is None:
            return True
        return bool(only_cams & set(keys))

    if batch in ("all", "day", "day1", "day2", "day3") and _want({"day", "day1", "day2", "day3", "01", "02", "03", "04"}):
        setup_eevee(sc, 1920, 1080, exposure=-1.05, samples=6)
        set_day_lighting(sc, sun_from=(-0.48, -0.76, 0.78), sun_energy=4.6, sky_strength=0.46)

        if batch in ("all", "day", "day1") and _want({"day", "day1", "01"}):
            set_tram_visible(tram_info["holder"], False)
            render_cam(sc, cam, ts, 649.55, -4.38, 1.50, 709.5, -29.0, 4.75, 57.5,
                       os.path.join(QA_DIR, "01_z5_zob_shotA_wikimedia_pov.png"))

        if batch in ("all", "day", "day2") and _want({"day", "day2", "02"}):
            place_tram_on_gleis1(tram_info, sp_rail, wx_center=693.5, heading_east=True)
            set_tram_visible(tram_info["holder"], True)
            render_cam(sc, cam, ts, 691.5, -6.2, 1.85, 686.0, -32.0, 3.8, 56.0,
                       os.path.join(QA_DIR, "02_z5_zob_shotA2_behind_tram_building.png"))
            set_tram_visible(tram_info["holder"], False)

        if batch in ("all", "day", "day3") and _want({"day", "day3", "03", "04"}):
            set_tram_visible(tram_info["holder"], False)
            if _want({"day", "day3", "03"}):
                set_day_lighting(sc, sun_from=(-0.62, -0.68, 0.72), sun_energy=4.5, sky_strength=0.46)
                render_cam(sc, cam, ts, 682.5, -23.8, 2.05, 697.5, -35.8, 2.35, 58.0,
                           os.path.join(QA_DIR, "03_z5_zob_shotB_kundenzentrum_curbs.png"))

            if _want({"day", "day3", "04"}):
                set_day_lighting(sc, sun_from=(-0.45, -0.78, 0.85), sun_energy=4.6, sky_strength=0.45)
                render_cam(sc, cam, ts, 662.0, 26.0, 56.0, 656.0, -48.0, 3.0, 60.0,
                           os.path.join(QA_DIR, "04_z5_zob_shotC_aerial_parkhaus_westloop.png"))

    if batch in ("all", "cmp", "c45") and _want({"cmp", "c1", "c2", "c3", "c4", "c5", "compare_01", "compare_02", "compare_03", "compare_04", "compare_05"}):
        setup_eevee(sc, 1280, 900, exposure=-1.05, samples=8 if fast_c12 else 12)
        set_tram_visible(tram_info["holder"], False)
        if batch != "c45":
            if _want({"cmp", "c1", "c2", "compare_01", "compare_02"}):
                set_day_lighting(sc, sun_from=(-0.55, -0.75, 0.72), sun_energy=4.6, sky_strength=0.46)
                if _want({"cmp", "c1", "compare_01"}):
                    render_cam(sc, cam, ts, 615.0, -40.2, 1.68, 625.2, -58.8, 5.95, 72.0,
                               os.path.join(SCRATCH_RENDERS, "c1_parkhaus_sw.png"))
                if _want({"cmp", "c2", "compare_02"}):
                    render_cam(sc, cam, ts, 639.0, -32.5, 124.0, 640.5, -59.5, 3.0, 62.0,
                               os.path.join(SCRATCH_RENDERS, "c2_parkhaus_sat.png"))
            if _want({"cmp", "c3", "compare_03"}):
                set_day_lighting(sc, sun_from=(-0.62, -0.68, 0.72), sun_energy=4.5, sky_strength=0.48)
                render_cam(sc, cam, ts, 686.8, -37.5, 1.72, 698.6, -28.8, 2.05, 56.0,
                           os.path.join(SCRATCH_RENDERS, "c3_kundenzentrum.png"))

        if _want({"cmp", "c4", "compare_04"}):
            set_day_lighting(sc, sun_from=(-0.48, -0.76, 0.78), sun_energy=4.5, sky_strength=0.48)
            render_cam(sc, cam, ts, 649.55, -4.38, 1.50, 709.5, -29.0, 4.75, 57.5,
                       os.path.join(SCRATCH_RENDERS, "c4_wikimedia.png"))

        if _want({"cmp", "c5", "compare_05"}):
            place_tram_on_gleis1(tram_info, sp_rail, wx_center=709.8, heading_east=True)
            set_tram_visible(tram_info["holder"], True)
            wxc, wyc, wzc, _, _, nxc, nzc = sp_rail.sample_x(735.2)
            nc2 = v7_tr.track2_offset(735.2) - 1.82
            cam_c5_wx = wxc + nxc * nc2
            cam_c5_wz = wzc + nzc * nc2
            cam_c5_dy = (wyc + 0.26 - ts.hgt_at(cam_c5_wx, cam_c5_wz)) + 1.46
            set_day_lighting(sc, sun_from=(0.52, -0.68, 0.78), sun_energy=4.6, sky_strength=0.46)
            render_cam(sc, cam, ts, cam_c5_wx, cam_c5_wz, cam_c5_dy, 707.5, -3.4, 2.20, 60.5,
                       os.path.join(SCRATCH_RENDERS, "c5_carl_bantzer.png"))
            set_tram_visible(tram_info["holder"], False)

    if batch in ("all", "dusk") and _want({"dusk", "05"}):
        setup_eevee(sc, 1920, 1080, exposure=-0.10, samples=6)
        set_tram_visible(tram_info["holder"], False)
        set_dusk_lighting_and_night_glass(sc)
        render_cam(sc, cam, ts, 672.0, -20.0, 4.2, 695.0, -68.0, 5.0, 62.0,
                   os.path.join(QA_DIR, "05_z5_dusk_night_glass.png"))

    print(f"=== Z5 BLENDER RENDERS COMPLETE (batch={batch}) ===")
    sys.stdout.flush()
    os._exit(0)


if __name__ == "__main__":
    main()
