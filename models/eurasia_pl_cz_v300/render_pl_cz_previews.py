#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Render 6 crisp rich-context QHD (2560x1440) EEVEE hero & driver-eye previews for the
Poland & Czechia 3.0.0 landmarks into eurasia_pl_cz_preview/.

CRITICAL: All context trees, vehicles, continuous motorways, river extensions,
and background city blocks are added STRICTLY IN-MEMORY for preview renders ONLY
and are NEVER saved back into any .blend or exported .glb file!
Uses Blender 5.3.1 MULTIPLE_SCATTERING sky, AgX tone mapping, exposure=-1.28.
Zero Cyrillic.
Run via:
  /home/user/.local/bin/drivesim-run blender -- blender --background -t 2 --python render_pl_cz_previews.py
"""

import math
import os
import random
import sys
import bpy
import bmesh
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)
from pl_cz_common import ArchBuilder, make_pbr_mat, make_solid_mat

ASSETS_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets"
BN_TEX_DIR = "/home/user/Documents/driving-simulator.blend/models/eurasia_baltics_north_v300/textures"
PREV_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/eurasia_pl_cz_preview"
os.makedirs(PREV_DIR, exist_ok=True)


class PreviewAssetPool:
    """Fast in-memory instancer for real DriveSim LOD1 trees & LOD2 vehicles (preview-only).
    Collapses 50-material vehicle shaders into ~15 shared opaque Principled BSDFs so
    Blender 5.3.1 software EEVEE compiles in <1s instead of timing out on llvmpipe."""

    def __init__(self):
        self.templates = {}
        self.shared_mats = {}
        self.coll = bpy.data.collections.new("PreviewAssets")
        bpy.context.scene.collection.children.link(self.coll)

    def _fast_mat(self, orig_mat, body_rgba=None):
        name = (orig_mat.name if orig_mat else "default").lower()
        if any(k in name for k in ("glass", "window", "windshield", "headlight")):
            key = ("glass", 0, 0, 0)
            rgba, rough, metal = (0.07, 0.11, 0.16, 1.0), 0.12, 0.28
        elif any(k in name for k in ("tire", "tyre", "rubber")):
            key = ("rubber", 0, 0, 0)
            rgba, rough, metal = (0.05, 0.05, 0.06, 1.0), 0.86, 0.0
        elif any(k in name for k in ("chrome", "alu", "silver", "wheel", "rim", "steel")):
            key = ("metal", 0, 0, 0)
            rgba, rough, metal = (0.64, 0.67, 0.70, 1.0), 0.30, 0.82
        elif "taillight" in name or "tail" in name:
            key = ("redlamp", 0, 0, 0)
            rgba, rough, metal = (0.68, 0.06, 0.06, 1.0), 0.25, 0.10
        elif body_rgba is not None and any(k in name for k in ("paint", "body", "car_color", "chassis_paint", "livery")):
            key = ("body", round(body_rgba[0], 2), round(body_rgba[1], 2), round(body_rgba[2], 2))
            rgba, rough, metal = body_rgba, 0.26, 0.22
        else:
            r, g, b = 0.45, 0.48, 0.52
            rough, metal = 0.42, 0.15
            if orig_mat and orig_mat.use_nodes and orig_mat.node_tree:
                for nd in orig_mat.node_tree.nodes:
                    if nd.type == "BSDF_PRINCIPLED":
                        bc = nd.inputs["Base Color"].default_value
                        r, g, b = float(bc[0]), float(bc[1]), float(bc[2])
                        rough = 0.32 if nd.inputs["Roughness"].default_value < 0.5 else 0.72
                        metal = 0.65 if nd.inputs["Metallic"].default_value > 0.4 else 0.10
                        break
            qr = round(r * 5.0) / 5.0
            qg = round(g * 5.0) / 5.0
            qb = round(b * 5.0) / 5.0
            key = ("solid", qr, qg, qb, round(rough, 1), round(metal, 1))
            rgba = (qr, qg, qb, 1.0)
        if key not in self.shared_mats:
            m = bpy.data.materials.new(f"FastCtx_{len(self.shared_mats)}")
            m.use_nodes = True
            bsdf = m.node_tree.nodes["Principled BSDF"]
            bsdf.inputs["Base Color"].default_value = rgba
            bsdf.inputs["Roughness"].default_value = rough
            bsdf.inputs["Metallic"].default_value = metal
            self.shared_mats[key] = m
        return self.shared_mats[key]

    def _load_template(self, glb_name):
        if glb_name in self.templates:
            return self.templates[glb_name]
        # Prefer solid LOD1 meshes over decimated distant LOD2 silhouettes
        actual_name = glb_name
        if glb_name.endswith("_lod2.glb"):
            cand = glb_name.replace("_lod2.glb", "_lod1.glb")
            if os.path.isfile(os.path.join(ASSETS_DIR, cand)):
                actual_name = cand
        path = os.path.join(ASSETS_DIR, actual_name)
        if not os.path.isfile(path):
            self.templates[glb_name] = []
            return []
        before = set(bpy.data.objects)
        try:
            bpy.ops.import_scene.gltf(filepath=path)
        except Exception as e:
            print(f"[WARN] Could not import {actual_name}: {e}", flush=True)
            self.templates[glb_name] = []
            return []
        added = [o for o in bpy.data.objects if o not in before]
        bpy.context.view_layer.update()

        is_tree = glb_name.startswith("tree_")
        palette = [
            (0.11, 0.17, 0.28, 1.0), (0.58, 0.61, 0.65, 1.0), (0.46, 0.11, 0.12, 1.0),
            (0.16, 0.18, 0.20, 1.0), (0.14, 0.28, 0.20, 1.0), (0.86, 0.87, 0.88, 1.0),
            (0.20, 0.32, 0.48, 1.0), (0.58, 0.46, 0.32, 1.0),
        ]
        body_rgba = None
        if not is_tree:
            if "semi_trailer" in glb_name or "box_truck" in glb_name:
                body_rgba = (0.88, 0.89, 0.90, 1.0)
            elif "bus_citaro" in glb_name:
                body_rgba = (0.82, 0.12, 0.12, 1.0)  # Warsaw ZTM crimson red bus!
            elif "bus_" in glb_name:
                body_rgba = (0.12, 0.34, 0.64, 1.0)
            elif "police" in glb_name:
                body_rgba = (0.82, 0.84, 0.86, 1.0)
            else:
                body_rgba = palette[sum(ord(c) for c in glb_name) % len(palette)]
        mesh_entries = []
        min_z = 1e9
        for o in added:
            if o.type == "MESH" and o.data is not None:
                mw = o.matrix_world.copy()
                for corner in o.bound_box:
                    wz = (mw @ Vector(corner)).z
                    if wz < min_z:
                        min_z = wz
                mesh_entries.append((o.data, mw))
        if min_z > 1e8:
            min_z = 0.0

        for o in added:
            bpy.data.objects.remove(o, do_unlink=True)

        if is_tree:
            baked = []
            for idx, (mdata, mw) in enumerate(mesh_entries):
                mcopy = mdata.copy()
                mcopy.transform(mw)
                for v in mcopy.vertices:
                    v.co.z -= min_z
                mcopy.update()
                baked.append((f"{glb_name}_{idx}", mcopy))
            self.templates[glb_name] = baked
            return baked

        # Merge all ~150 LOD1 sub-meshes (lug bolts, seals, doors) into ONE single fast mesh!
        bm = bmesh.new()
        merged_mats = []
        mat_to_idx = {}
        for mdata, mw in mesh_entries:
            slot_map = []
            for si in range(max(1, len(mdata.materials))):
                om = mdata.materials[si] if si < len(mdata.materials) else None
                fm = self._fast_mat(om, body_rgba)
                if fm not in mat_to_idx:
                    mat_to_idx[fm] = len(merged_mats)
                    merged_mats.append(fm)
                slot_map.append(mat_to_idx[fm])
            tmp = bmesh.new()
            tmp.from_mesh(mdata)
            bmesh.ops.transform(tmp, matrix=mw, verts=tmp.verts)
            for v in tmp.verts:
                v.co.z -= min_z
            v_map = [bm.verts.new(v.co) for v in tmp.verts]
            for f in tmp.faces:
                try:
                    nf = bm.faces.new([v_map[v.index] for v in f.verts])
                    nf.material_index = slot_map[f.material_index] if f.material_index < len(slot_map) else 0
                    nf.smooth = f.smooth
                except ValueError:
                    pass
            tmp.free()
        merged_mesh = bpy.data.meshes.new(f"Merged_{glb_name[:-4]}")
        bm.to_mesh(merged_mesh)
        bm.free()
        for fm in merged_mats:
            merged_mesh.materials.append(fm)
        merged_mesh.update()
        # Free raw unmerged imported meshes immediately to keep RAM tiny
        for mdata, _ in mesh_entries:
            if mdata.users == 0:
                bpy.data.meshes.remove(mdata)
        baked = [(f"{glb_name}_0", merged_mesh)]
        self.templates[glb_name] = baked
        return baked

    def spawn(self, glb_name, x, y, z=0.0, yaw_deg=0.0, scale=1.0):
        baked = self._load_template(glb_name)
        yaw = math.radians(yaw_deg)
        for tag, mcopy in baked:
            obj = bpy.data.objects.new(f"ctx_{tag}", mcopy)
            obj.location = (x, y, z)
            obj.rotation_euler = (0.0, 0.0, yaw)
            obj.scale = (scale, scale, scale)
            self.coll.objects.link(obj)

    def spawn_tir_semi(self, x_cab, y, z=0.0, yaw_deg=-90.0):
        """Spawn aligned tractor + semi-trailer facing yaw_deg (-90 = East +X, +90 = West -X)."""
        self.spawn("semi_tractor_lod2.glb", x_cab, y, z, yaw_deg=yaw_deg)
        rad = math.radians(yaw_deg)
        fwd_x = -math.sin(rad)
        fwd_y = math.cos(rad)
        tx = x_cab - fwd_x * 6.9
        ty = y - fwd_y * 6.9
        self.spawn("semi_trailer_lod2.glb", tx, ty, z, yaw_deg=yaw_deg)


def make_grass_tex_mat(name, diff_name, nor_name=None, rough=0.92, tint=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = rough
    diff_path = os.path.join(BN_TEX_DIR, diff_name)
    if os.path.isfile(diff_path):
        tex_d = nt.nodes.new("ShaderNodeTexImage")
        tex_d.image = bpy.data.images.load(diff_path, check_existing=True)
        if tint is not None:
            mix = nt.nodes.new("ShaderNodeMix")
            mix.data_type = "RGBA"
            mix.blend_type = "MULTIPLY"
            mix.inputs["Factor"].default_value = 0.42
            mix.inputs["B"].default_value = tint
            nt.links.new(tex_d.outputs["Color"], mix.inputs["A"])
            nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
        else:
            nt.links.new(tex_d.outputs["Color"], bsdf.inputs["Base Color"])
    else:
        bsdf.inputs["Base Color"].default_value = tint or (0.16, 0.25, 0.13, 1.0)
    if nor_name:
        np = os.path.join(BN_TEX_DIR, nor_name)
        if os.path.isfile(np):
            tex_n = nt.nodes.new("ShaderNodeTexImage")
            tex_n.image = bpy.data.images.load(np, check_existing=True)
            tex_n.image.colorspace_settings.name = "Non-Color"
            nmap = nt.nodes.new("ShaderNodeNormalMap")
            nmap.inputs["Strength"].default_value = 0.70
            nt.links.new(tex_n.outputs["Color"], nmap.inputs["Color"])
            nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def finalize_ctx_mesh(ab, mats, name):
    mesh = bpy.data.meshes.new(name)
    ab.bm.to_mesh(mesh)
    ab.bm.free()
    for m in mats:
        mesh.materials.append(m)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def add_tiled_plane(ab, x0, x1, y0, y1, z, mat_idx, tile=18.0):
    sx = max(1.0, abs(x1 - x0) / tile)
    sy = max(1.0, abs(y1 - y0) / tile)
    ab.add_quad((x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z),
                [(0, 0), (sx, 0), (sx, sy), (0, sy)], mat_idx)


def build_swiecko_context(pool):
    """Rich DE-PL Oder River valley, Brandenburg/Lubusz pine-oak forest, continuous A12/A2 & live TIR traffic."""
    ab = ArchBuilder()
    mats = [
        make_grass_tex_mat("CTX_Meadow", "ph_grass_diff.jpg", "ph_grass_nor.jpg", 0.93),                                  # 0
        make_grass_tex_mat("CTX_Forest", "ph_grass_diff.jpg", "ph_grass_nor.jpg", 0.95, (0.48, 0.54, 0.40, 1.0)),         # 1
        make_pbr_mat("CTX_Asphalt", "ph_asphalt", 0.80, 0.0, 0.75),                                                        # 2
        make_solid_mat("CTX_OderWater", (0.07, 0.17, 0.22, 1.0), 0.13, 0.08),                                             # 3
        make_solid_mat("CTX_White", (0.93, 0.93, 0.92, 1.0), 0.55, 0.0),                                                  # 4
        make_solid_mat("CTX_Galv", (0.62, 0.66, 0.70, 1.0), 0.36, 0.82),                                                  # 5
        make_pbr_mat("CTX_Conc", "ph_conc_wall", 0.86, 0.0, 0.80),                                                        # 6
        make_solid_mat("CTX_Lamp", (1.00, 0.93, 0.78, 1.0), 0.20, 0.0, (1.0, 0.92, 0.74, 1.0), 2.0),                      # 7
    ]
    C_GRS, C_FOR, C_ASP, C_WAT, C_WHT, C_GLV, C_CON, C_LMP = range(8)

    # Full continuous Oder River running North-South to horizon (x=-94..+12, y=-580..+580, z=-8.42)
    add_tiled_plane(ab, -94.0, 12.0, -580.0, -51.5, -8.42, C_WAT, 24.0)
    add_tiled_plane(ab, -94.0, 12.0, 51.5, 580.0, -8.42, C_WAT, 24.0)

    # West (DE Brandenburg) elevated plateau to horizon + riverbank slopes N/S of bridge
    add_tiled_plane(ab, -560.0, -111.5, -580.0, 580.0, -0.38, C_GRS, 24.0)
    add_tiled_plane(ab, -112.0, -92.0, -580.0, -51.5, -0.38, C_GRS, 20.0)
    add_tiled_plane(ab, -112.0, -92.0, 51.5, 580.0, -0.38, C_GRS, 20.0)
    ab.add_quad((-92.0, -580.0, -0.38), (-80.0, -580.0, -8.46), (-80.0, -51.5, -8.46), (-92.0, -51.5, -0.38), [(0, 0), (4, 0), (4, 30), (0, 30)], C_FOR)
    ab.add_quad((-92.0, 51.5, -0.38), (-80.0, 51.5, -8.46), (-80.0, 580.0, -8.46), (-92.0, 580.0, -0.38), [(0, 0), (4, 0), (4, 30), (0, 30)], C_FOR)

    # East (PL Lubusz) elevated plateau to horizon + riverbank slopes N/S of terminal
    add_tiled_plane(ab, 111.5, 580.0, -580.0, 580.0, -0.38, C_GRS, 24.0)
    add_tiled_plane(ab, 18.0, 112.0, -580.0, -49.5, -0.38, C_GRS, 22.0)
    add_tiled_plane(ab, 18.0, 112.0, 49.5, 580.0, -0.38, C_GRS, 22.0)
    ab.add_quad((4.0, -580.0, -8.46), (18.0, -580.0, -0.38), (18.0, -51.5, -0.38), (4.0, -51.5, -8.46), [(0, 0), (4, 0), (4, 30), (0, 30)], C_FOR)
    ab.add_quad((4.0, 51.5, -8.46), (18.0, 51.5, -0.38), (18.0, 580.0, -0.38), (4.0, 580.0, -8.46), [(0, 0), (4, 0), (4, 30), (0, 30)], C_FOR)

    # Continuous A12 (West to Frankfurt/Oder) & A2 (East to Poznan/Warsaw) 4-lane motorway
    for x0, x1 in ((-520.0, -111.8), (111.8, 520.0)):
        add_tiled_plane(ab, x0, x1, -13.0, 13.0, -0.02, C_ASP, 12.0)
        ab.add_box(x0, x1, -1.2, 1.2, -0.10, 0.16, C_CON, C_GRS, uv_scale=6.0)
        for ey in (-11.3, -1.9, 1.9, 11.3):
            ab.add_box(x0, x1, ey - 0.11, ey + 0.11, 0.0, 0.025, C_WHT, C_WHT)
        for gy in (-12.3, -1.0, 1.0, 12.3):
            ab.add_box(x0, x1, gy - 0.12, gy + 0.12, 0.52, 0.84, C_GLV, C_GLV, uv_scale=3.0)
        for dy in (-6.6, 6.6):
            for dx in range(int(x0) + 6, int(x1) - 6, 12):
                ab.add_box(dx, dx + 4.5, dy - 0.11, dy + 0.11, 0.0, 0.025, C_WHT, C_WHT)
    # Receding motorway light poles east along A2
    for lx in (142.0, 182.0, 224.0, 268.0):
        ab.add_cyl((lx, 0.0, 0.0), (lx, 0.0, 10.6), 0.15, 0.10, 8, C_GLV)
        for sy in (-1.0, 1.0):
            ab.add_beam((lx, 0.0, 10.2), (lx, sy * 2.8, 10.8), 0.11, 0.11, C_GLV)
            ab.add_box(lx - 0.25, lx + 0.25, sy * 2.3, sy * 3.1, 10.62, 10.76, C_LMP, C_GLV)

    finalize_ctx_mesh(ab, mats, "Swiecko_PreviewContext")

    # Dense Lubusz (PL) & Brandenburg (DE) riverside pine/birch/oak forests (streamlined for fast EEVEE)!
    rng = random.Random(401)
    forest = [
        "tree_conifer_lod1.glb", "tree_conifer_lod1.glb", "tree_conifer_lod1.glb",
        "tree_oak_lod1.glb", "tree_oak_lod1.glb", "tree_birch_lod1.glb",
    ]
    # East Polish bank forest framing North & South of the Swiecko border terminal & receding along A2
    for fx in range(26, 250, 22):
        for fy in (56, 76, -56, -76):
            jx = fx + rng.uniform(-4.0, 4.0)
            jy = fy + rng.uniform(-4.0, 4.0)
            pool.spawn(rng.choice(forest), jx, jy, -0.35, yaw_deg=rng.uniform(0, 360), scale=rng.uniform(1.05, 1.55))
    # Close border trees right behind the A2 corridor east of x=116
    for fx in range(118, 260, 24):
        for fy in (-26, 26):
            pool.spawn(rng.choice(forest), fx + rng.uniform(-3, 3), fy + rng.uniform(-3, 3), -0.35,
                       yaw_deg=rng.uniform(0, 360), scale=rng.uniform(1.00, 1.45))
    # West German bank riverside forest flanking A12 approach (keeping hero camera at (-66,-56) clear!)
    for fx in range(-180, -96, 24):
        for fy in (26, 48, -32, -56):
            if -120 <= fx <= -88 and -72 <= fy <= -22:
                continue
            pool.spawn(rng.choice(forest), fx + rng.uniform(-4, 4), fy + rng.uniform(-4, 4), -0.35,
                       yaw_deg=rng.uniform(0, 360), scale=rng.uniform(1.00, 1.48))
    # Riparian trees along East & West Oder slopes north & south of bridge
    for fy in list(range(32, 130, 22)) + list(range(-130, -56, 22)):
        pool.spawn(rng.choice(forest), 22.0 + rng.uniform(-2, 4), fy + rng.uniform(-3, 3), -0.35,
                   yaw_deg=rng.uniform(0, 360), scale=rng.uniform(1.00, 1.40))
        pool.spawn(rng.choice(forest), -98.0 + rng.uniform(-4, 2), fy + rng.uniform(-3, 3), -0.35,
                   yaw_deg=rng.uniform(0, 360), scale=rng.uniform(1.00, 1.40))

    # Authentic live DE <-> PL motorway traffic & parked TIR semi-trucks at Port Swiecko!
    # Eastbound (DE -> PL, y = -9.6 outer truck lane, y = -4.0 inner car lane; yaw=-90 = +X)
    # Keep (-15..+30, y=-6..-3) clear for clean driver-eye shot 02!
    pool.spawn_tir_semi(74.0, -9.8, 0.02, yaw_deg=-90.0)
    pool.spawn_tir_semi(-42.0, -9.2, 0.02, yaw_deg=-90.0)
    pool.spawn("box_truck_26t_lod1.glb", 126.0, -9.4, 0.02, yaw_deg=-90.0)
    pool.spawn("bora_lod1.glb", 42.0, -9.2, 0.02, yaw_deg=-90.0)
    pool.spawn("e39_lod1.glb", 82.0, -6.5, 0.02, yaw_deg=-90.0)
    pool.spawn("golf4_lod1.glb", -68.0, -4.2, 0.02, yaw_deg=-90.0)
    # Westbound (PL -> DE, y = +9.6 outer truck lane, y = +4.2 inner car lane; yaw=+90 = -X)
    pool.spawn_tir_semi(36.0, 9.2, 0.02, yaw_deg=90.0)
    pool.spawn_tir_semi(-28.0, 9.2, 0.02, yaw_deg=90.0)
    pool.spawn("bus_setra_lod1.glb", 86.0, 9.8, 0.02, yaw_deg=90.0)
    pool.spawn("a4_lod1.glb", 5.0, 4.4, 0.02, yaw_deg=90.0)
    pool.spawn("t4_lod1.glb", 58.0, 6.8, 0.02, yaw_deg=90.0)
    # Parked TIR semi-trucks & cars at North Straz Graniczna inspection apron & South MOP/Kantor lot!
    pool.spawn_tir_semi(62.0, 23.8, 0.01, yaw_deg=0.0)
    pool.spawn("box_truck_12t_lod1.glb", 86.0, 24.5, 0.01, yaw_deg=0.0)
    pool.spawn("e39t_lod1.glb", 48.0, 25.0, 0.01, yaw_deg=-90.0)
    pool.spawn_tir_semi(94.0, -34.0, 0.01, yaw_deg=180.0)
    pool.spawn("box_truck_26t_lod1.glb", 102.0, -34.0, 0.01, yaw_deg=180.0)
    pool.spawn("astrag_lod1.glb", 64.0, -27.5, 0.01, yaw_deg=-90.0)
    pool.spawn("a3_lod1.glb", 76.0, -27.5, 0.01, yaw_deg=-90.0)


def build_warsaw_context(pool):
    """Rich Warsaw Srodmiescie / Plac Defilad / ul. Marszalkowska context (urban blocks, trees, traffic)."""
    ab = ArchBuilder()
    mats = [
        make_pbr_mat("WCTX_Conc", "ph_conc_floor", 0.86, 0.0, 0.65),
        make_pbr_mat("WCTX_Asphalt", "ph_asphalt", 0.80, 0.0, 0.72),
        make_grass_tex_mat("WCTX_Park", "ph_grass_diff.jpg", "ph_grass_nor.jpg", 0.92),
        make_pbr_mat("WCTX_Plaster", "ph_cz_cream", 0.84, 0.0, 0.70, shared_nr_stem="ph_conc_wall"),
        make_solid_mat("WCTX_Glass", (0.14, 0.22, 0.30, 1.0), 0.14, 0.25),
        make_solid_mat("WCTX_Dark", (0.20, 0.22, 0.25, 1.0), 0.55, 0.25),
        make_solid_mat("WCTX_White", (0.92, 0.92, 0.90, 1.0), 0.60, 0.0),
    ]
    C_CON, C_ASP, C_PRK, C_PLS, C_GLS, C_DRK, C_WHT = range(7)

    # Urban ground plane + Park Swietokrzyski green lawn behind PKiN
    add_tiled_plane(ab, -560.0, 560.0, -560.0, 560.0, -0.55, C_CON, 26.0)
    add_tiled_plane(ab, -260.0, 48.0, 94.0, 260.0, -0.45, C_PRK, 18.0)
    add_tiled_plane(ab, -260.0, -102.0, -180.0, 180.0, -0.45, C_PRK, 18.0)

    # Extended ul. Marszalkowska North & South beyond landmark tile (y=-420..-94 & y=+94..+420)
    for y0, y1 in ((-420.0, -93.8), (93.8, 420.0)):
        add_tiled_plane(ab, 54.0, 84.0, y0, y1, -0.02, C_ASP, 12.0)
        for ax in (59.0, 79.0):
            for dy in range(int(y0) + 4, int(y1) - 4, 9):
                ab.add_box(ax - 0.10, ax + 0.10, dy, dy + 4.2, 0.0, 0.025, C_WHT, C_WHT)

    # Distant Warsaw Srodmiescie skyline & Sciana Wschodnia modernist towers (well clear of cameras!)
    bg_towers = [
        # West (Zloty Tarasy / Warsaw Financial Center / Varso side behind PKiN)
        (-190, -145, -130, -85, 86.0, C_GLS),
        (-185, -140, -55, -10, 118.0, C_GLS),
        (-195, -155, 30, 78, 92.0, C_PLS),
        (-145, -110, 115, 165, 58.0, C_PLS),
        # North (Swietokrzyska / Marszalkowska high-rises)
        (-70, -20, 155, 195, 68.0, C_PLS),
        (5, 46, 145, 190, 54.0, C_GLS),
        (102, 148, 125, 175, 76.0, C_GLS),
        # East (Sciana Wschodnia / Domy Towarowe Centrum across Marszalkowska, y>10 so hero cam clear)
        (104, 140, 22, 92, 34.0, C_PLS),
        (145, 176, 38, 86, 78.0, C_PLS),
        # South-West (Al. Jerozolimskie / Marriott / Centrum LIM silhouette)
        (-135, -85, -175, -125, 112.0, C_GLS),
        (-65, -15, -170, -130, 38.0, C_PLS),
    ]
    for x0, x1, y0, y1, h, m_id in bg_towers:
        ab.add_box(x0, x1, y0, y1, -0.6, h, m_id, C_DRK, uv_scale=8.0)
        ab.add_box(x0 - 0.35, x1 + 0.35, y0 - 0.35, y1 + 0.35, h - 1.2, h + 0.5, C_DRK, C_DRK)
        # Architectural floor spandrel bands & vertical curtain-wall mullions (NO primitive flat walls!)
        band_mat = C_DRK if m_id == C_GLS else C_GLS
        step_z = 4.2 if m_id == C_GLS else 3.8
        z_cur = 3.5
        while z_cur < h - 2.5:
            if m_id == C_GLS:
                # Curtain-wall aluminum floor spandrel rib
                ab.add_box(x0 - 0.22, x1 + 0.22, y0 - 0.22, y1 + 0.22, z_cur, z_cur + 0.75, C_DRK, C_DRK)
            else:
                # Continuous horizontal modernist ribbon window strip (Sciana Wschodnia style!)
                ab.add_box(x0 - 0.14, x1 + 0.14, y0 - 0.14, y1 + 0.14, z_cur, z_cur + 1.85, C_GLS, C_DRK)
            z_cur += step_z
        # Vertical pilasters/mullions along X & Y facades
        nx = max(3, int((x1 - x0) // 6.5))
        ny = max(3, int((y1 - y0) // 6.5))
        for i in range(1, nx):
            px = x0 + i * ((x1 - x0) / nx)
            ab.add_box(px - 0.28, px + 0.28, y0 - 0.26, y1 + 0.26, 0.0, h - 0.5, C_PLS if m_id == C_PLS else C_DRK, C_DRK)
        for j in range(1, ny):
            py = y0 + j * ((y1 - y0) / ny)
            ab.add_box(x0 - 0.26, x1 + 0.26, py - 0.28, py + 0.28, 0.0, h - 0.5, C_PLS if m_id == C_PLS else C_DRK, C_DRK)

    finalize_ctx_mesh(ab, mats, "Warsaw_PreviewContext")

    # Warsaw Park Swietokrzyski & Marszalkowska boulevard trees (real LOD1 trees, preview-only!)
    rng = random.Random(402)
    trees = ["tree_oak_lod1.glb", "tree_birch_lod1.glb", "tree_oak_lod1.glb"]
    for tx in range(-120, 46, 15):
        for ty in (104, 120, 138):
            pool.spawn(rng.choice(trees), tx + rng.uniform(-3, 3), ty + rng.uniform(-3, 3), -0.45,
                       yaw_deg=rng.uniform(0, 360), scale=rng.uniform(0.95, 1.35))
    for ty in (-82, -62, -16, 14, 42, 68, 92):
        pool.spawn(rng.choice(trees), 92.5, ty, -0.35, yaw_deg=rng.uniform(0, 360), scale=rng.uniform(0.9, 1.25))

    # Realistic Warsaw cars & red-yellow city bus on ul. Marszalkowska (solid LOD1!)
    pool.spawn("bus_citaro_lod1.glb", 81.2, 22.0, 0.02, yaw_deg=0.0)
    pool.spawn("bora_lod1.glb", 76.5, -14.0, 0.02, yaw_deg=0.0)
    pool.spawn("golf4_lod1.glb", 81.2, -32.0, 0.02, yaw_deg=0.0)
    pool.spawn("e39_lod1.glb", 56.8, -18.0, 0.02, yaw_deg=180.0)
    pool.spawn("a4_lod1.glb", 61.2, 16.0, 0.02, yaw_deg=180.0)
    pool.spawn("t4_lod1.glb", 56.8, 44.0, 0.02, yaw_deg=180.0)


def build_prague_context(pool):
    """Rich Prague Nusle Valley (Folimanka Park), hillside slopes, extended D1 deck & Czech traffic."""
    ab = ArchBuilder()
    mats = [
        make_grass_tex_mat("PCTX_Valley", "ph_grass_diff.jpg", "ph_grass_nor.jpg", 0.93),
        make_pbr_mat("PCTX_Asphalt", "ph_asphalt", 0.80, 0.0, 0.72),
        make_pbr_mat("PCTX_Conc", "ph_conc_wall", 0.86, 0.0, 0.80),
        make_solid_mat("PCTX_White", (0.92, 0.92, 0.90, 1.0), 0.60, 0.0),
    ]
    C_GRS, C_ASP, C_CON, C_WHT = range(4)

    z_val = -42.65
    add_tiled_plane(ab, -580.0, 580.0, -580.0, 580.0, z_val, C_GRS, 26.0)

    # North (Karlov) & South (Vysehrad/Pankrac) elevated plateau slopes meeting the bridge ends (y=+-126)
    for sy in (-1, 1):
        y_end = sy * 126.0
        y_far = sy * 480.0
        y_toe = sy * 92.0
        ya, yb = min(y_end, y_far), max(y_end, y_far)
        add_tiled_plane(ab, -240.0, 240.0, ya, yb, -0.45, C_GRS, 24.0)
        # Sloped valley hillside connecting bridge abutments (z=-0.45) down to Nusle valley floor (z=-42.65)
        if sy < 0:
            ab.add_quad((-240.0, y_end, -0.45), (240.0, y_end, -0.45), (240.0, y_toe, z_val), (-240.0, y_toe, z_val), [(0, 0), (16, 0), (16, 4), (0, 4)], C_GRS)
        else:
            ab.add_quad((240.0, y_end, -0.45), (-240.0, y_end, -0.45), (-240.0, y_toe, z_val), (240.0, y_toe, z_val), [(0, 0), (16, 0), (16, 4), (0, 4)], C_GRS)
        # Extended D1 Magistrala 6-lane asphalt highway continuing North & South
        add_tiled_plane(ab, -12.8, 12.8, ya, yb, -0.02, C_ASP, 12.0)
        ab.add_box(-0.75, 0.75, ya, yb, -0.05, 0.78, C_CON, C_CON, uv_scale=4.0)
        for lx in (-7.2, -4.0, 4.0, 7.2):
            for dy in range(int(ya) + 6, int(yb) - 6, 12):
                ab.add_box(lx - 0.10, lx + 0.10, dy, dy + 4.8, 0.0, 0.025, C_WHT, C_WHT)

    finalize_ctx_mesh(ab, mats, "Prague_PreviewContext")

    # Folimanka Park lush trees in Nusle Valley around tenements & hillsides
    rng = random.Random(403)
    trees = ["tree_oak_lod1.glb", "tree_birch_lod1.glb", "tree_conifer_lod1.glb"]
    for tx in range(-120, 125, 16):
        for ty in (-105, -42, 42, 105):
            if abs(tx) < 22:
                continue
            if -68 <= tx <= -24 and ((-92 <= ty <= -50) or (-26 <= ty <= 26) or (50 <= ty <= 92)):
                continue
            if 24 <= tx <= 68 and ((-92 <= ty <= -50) or (-26 <= ty <= 26) or (50 <= ty <= 92)):
                continue
            z_t = z_val if abs(ty) < 95 else -18.0
            pool.spawn(rng.choice(trees), tx + rng.uniform(-3, 3), ty + rng.uniform(-3, 3), z_t,
                       yaw_deg=rng.uniform(0, 360), scale=rng.uniform(0.95, 1.45))

    # Realistic Czech traffic on the 6-lane D1 Magistrala bridge deck (solid LOD1!)
    pool.spawn("bora_lod1.glb", -8.6, -18.0, 0.02, yaw_deg=180.0)
    pool.spawn("golf4_lod1.glb", -2.4, -44.0, 0.02, yaw_deg=180.0)
    pool.spawn("bus_setra_lod1.glb", -8.6, -86.0, 0.02, yaw_deg=180.0)
    pool.spawn("e39_lod1.glb", 5.6, -24.0, 0.02, yaw_deg=0.0)
    pool.spawn("t4_lod1.glb", 8.8, 12.0, 0.02, yaw_deg=0.0)
    pool.spawn("a4avant_lod1.glb", 2.4, 52.0, 0.02, yaw_deg=0.0)


def render_landmark_shots(blend_stem, ctx_fn, sun_rot_deg, sky_az_deg, shots, exposure=-1.28):
    bpy.ops.wm.open_mainfile(filepath=os.path.join(SCRIPT_DIR, f"{blend_stem}.blend"))
    pool = PreviewAssetPool()
    ctx_fn(pool)

    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.eevee.taa_render_samples = 16
    if hasattr(sc.eevee, "shadow_pool_size"):
        try:
            sc.eevee.shadow_pool_size = "256"
        except Exception:
            pass
    if hasattr(sc.eevee, "shadow_resolution_scale"):
        try:
            sc.eevee.shadow_resolution_scale = 0.5
        except Exception:
            pass
    sc.render.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.exposure = exposure

    w = bpy.data.worlds.new("SkyWorld")
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.24
    sky = nt.nodes.new("ShaderNodeTexSky")
    sky.sky_type = "MULTIPLE_SCATTERING"
    sky.sun_elevation = math.radians(28.0)
    sky.sun_rotation = math.radians(sky_az_deg)
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    sun_d = bpy.data.lights.new("Sun", type="SUN")
    sun_d.energy = 2.4
    sun_d.angle = math.radians(1.4)
    sun_o = bpy.data.objects.new("Sun", sun_d)
    sc.collection.objects.link(sun_o)
    sun_o.rotation_euler = tuple(math.radians(a) for a in sun_rot_deg)

    cam_d = bpy.data.cameras.new("Cam")
    cam_d.clip_start = 0.2
    cam_d.clip_end = 4000.0
    cam_o = bpy.data.objects.new("Cam", cam_d)
    sc.collection.objects.link(cam_o)
    sc.camera = cam_o

    for out_png, cam_pt, tgt_pt, lens in shots:
        sc.render.resolution_x = 2560
        sc.render.resolution_y = 1440
        cam_d.lens = lens
        c = Vector(cam_pt)
        t = Vector(tgt_pt)
        cam_o.location = c
        cam_o.rotation_euler = (t - c).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = os.path.join(PREV_DIR, out_png)
        print(f"[RENDER START] {out_png} ...", flush=True)
        bpy.ops.render.render(write_still=True)
        kb = os.path.getsize(sc.render.filepath) / 1024.0
        print(f"[RENDER] {out_png:46s} ({kb:7.1f} KB) -> {sc.render.filepath}", flush=True)


def main():
    # 1. DE-PL Swiecko A12/A2 Border Gateway (with Oder forest, border halls & live traffic!)
    render_landmark_shots(
        "pl_swiecko_a2_border_gateway",
        build_swiecko_context,
        sun_rot_deg=(54, 16, 125),
        sky_az_deg=210.0,
        shots=[
            ("01_pl_swiecko_a2_border_hero.png", (-66.0, -56.0, 24.0), (42.0, 2.0, 3.5), 24.0),
            ("02_pl_swiecko_a2_driver_view.png", (-12.0, -5.8, 3.2),   (44.0, -3.5, 5.2), 26.0),
        ],
    )

    # 2. Warsaw Palace of Culture and Science (PKiN) + Marszalkowska ZTM
    render_landmark_shots(
        "pl_warsaw_pkin_centrum",
        build_warsaw_context,
        sun_rot_deg=(52, 10, -48),
        sky_az_deg=135.0,
        shots=[
            ("03_pl_warsaw_pkin_hero.png", (208.0, -176.0, 64.0), (-26.0, 0.0, 118.0), 21.0),
            ("04_pl_warsaw_marszalkowska_ztm_driver.png", (78.5, -50.0, 3.2), (56.0, 5.0, 13.5), 22.0),
        ],
    )

    # 3. Prague Nusle Bridge (Nuselsky most) D1 Magistrala & Vysehrad Skyline
    render_landmark_shots(
        "cz_prague_nusle_vysehrad_gateway",
        build_prague_context,
        sun_rot_deg=(50, 14, -55),
        sky_az_deg=130.0,
        shots=[
            ("05_cz_prague_nusle_hero.png", (-102.0, -96.0, -4.0), (8.0, 10.0, -18.0), 24.0),
            ("06_cz_prague_nusle_d1_driver.png", (-5.2, 42.0, 3.2), (-5.2, -68.0, 4.5), 25.0),
        ],
    )


if __name__ == "__main__":
    main()
