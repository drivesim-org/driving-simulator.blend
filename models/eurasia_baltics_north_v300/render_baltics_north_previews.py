#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Render rich-environment QHD (2560x1440) Blender 5.3.1 EEVEE hero previews for:
  1. Riga Vansu Bridge + House of the Blackheads + St. Peter's Church (LV)
  2. Tallinn Viru Gate + Hanseatic Old Town + Town Hall Spire (EE)
  3. Kyiv Maidan Nezalezhnosti + 61 m Independence Monument + Khreshchatyk (UA)
  4. Re-render of Brest PL-BY M1/E30 Border Checkpoint (BY) with full Belarusian
     pine/birch forest, queued TIR semi-trucks & cars, customs parking terminal,
     inspection hangar, perimeter security fencing, and continuous M1 highway!

CRITICAL: All context trees, vehicles, pedestrians, background city blocks, and
horizon terrain are added STRICTLY IN-MEMORY for preview renders ONLY and are
NEVER saved back into any .blend or exported .glb file!
Uses MULTIPLE_SCATTERING sky, AgX, bg=0.22, sun=2.2, exposure=-1.35. Zero Cyrillic.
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
from bn_common import WIN_GRID_UVS, MeshBuilder, make_pbr_tex_mat, make_solid_mat

ASSETS_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets"
PH_CACHE = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/polyhaven_cache"
BN_TEX_DIR = os.path.join(SCRIPT_DIR, "textures")
BY_UA_DIR = "/home/user/Documents/driving-simulator.blend/models/eurasia_by_ua_v300"

PREV_BN_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/eurasia_baltics_north_preview"
PREV_BY_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/eurasia_by_ua_preview"
os.makedirs(PREV_BN_DIR, exist_ok=True)
os.makedirs(PREV_BY_DIR, exist_ok=True)


# ---------------------------------------------------------------------------
# Reusable Preview Asset Instancer (Real DriveSim LOD1 Trees & LOD2 Vehicles)
# ---------------------------------------------------------------------------
class PreviewAssetPool:
    """
    Imports each DriveSim .glb once into a hidden template collection, normalizes
    horizontal center to (0,0) and bottom to z=0, then spawns lightweight linked
    mesh instances anywhere in the preview scene with zero RAM blowup.
    """

    def __init__(self):
        self.templates = {}
        self.shared_mats = {}
        self.tpl_col = bpy.data.collections.new("_PreviewTemplates")
        bpy.context.scene.collection.children.link(self.tpl_col)
        # Keep templates parked deep underground & disabled from render
        self.tpl_col.hide_render = True
        self.tpl_col.hide_viewport = True
        self.inst_col = bpy.data.collections.new("_PreviewInstances")
        bpy.context.scene.collection.children.link(self.inst_col)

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
            rough, metal = 0.45, 0.12
            if orig_mat and orig_mat.use_nodes and orig_mat.node_tree:
                for nd in orig_mat.node_tree.nodes:
                    if nd.type == "BSDF_PRINCIPLED":
                        bc = nd.inputs["Base Color"].default_value
                        r, g, b = float(bc[0]), float(bc[1]), float(bc[2])
                        rough = 0.32 if nd.inputs["Roughness"].default_value < 0.5 else 0.75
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
        # Prefer crisp solid LOD1 meshes over decimated distant LOD2 silhouettes
        actual_name = glb_name
        if glb_name.endswith("_lod2.glb"):
            cand = glb_name.replace("_lod2.glb", "_lod1.glb")
            if os.path.isfile(os.path.join(ASSETS_DIR, cand)):
                actual_name = cand
        path = os.path.join(ASSETS_DIR, actual_name)
        if not os.path.isfile(path):
            print(f"[WARN] Missing preview asset: {path}")
            self.templates[glb_name] = []
            return []

        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=path)
        added = [o for o in bpy.data.objects if o not in before]
        bpy.context.view_layer.update()

        mesh_objs = [o for o in added if o.type == "MESH"]
        if not mesh_objs:
            self.templates[glb_name] = []
            return []

        # Compute exact world-space bounding box of imported meshes
        min_x = min_y = min_z = 1e9
        max_x = max_y = max_z = -1e9
        for o in mesh_objs:
            mw = o.matrix_world
            for corner in o.bound_box:
                p = mw @ Vector(corner)
                min_x = min(min_x, p.x); max_x = max(max_x, p.x)
                min_y = min(min_y, p.y); max_y = max(max_y, p.y)
                min_z = min(min_z, p.z); max_z = max(max_z, p.z)

        cx = 0.5 * (min_x + max_x)
        cy = 0.5 * (min_y + max_y)
        cz = min_z

        # Merge all ~150 LOD1 vehicle/human sub-meshes into ONE single fast mesh (prevents RAM/object explosion!)
        is_tree = glb_name.startswith("tree_")
        palette = [
            (0.11, 0.17, 0.28, 1.0), (0.58, 0.61, 0.65, 1.0), (0.46, 0.11, 0.12, 1.0),
            (0.16, 0.18, 0.20, 1.0), (0.14, 0.28, 0.20, 1.0), (0.86, 0.87, 0.88, 1.0),
            (0.20, 0.32, 0.48, 1.0), (0.58, 0.46, 0.32, 1.0),
        ]
        body_rgba = None
        if not is_tree and not glb_name.startswith("human_"):
            if "semi_trailer" in glb_name or "box_truck" in glb_name:
                body_rgba = (0.88, 0.89, 0.90, 1.0)
            elif "bus_" in glb_name or "tram_" in glb_name:
                body_rgba = (0.12, 0.34, 0.64, 1.0)
            else:
                body_rgba = palette[sum(ord(c) for c in glb_name) % len(palette)]

        shift = Vector((-cx, -cy, -cz))
        if is_tree:
            entries = []
            for o in mesh_objs:
                m = o.matrix_world.copy()
                m.translation = m.translation + shift
                entries.append((o.data, m))
            for o in added:
                bpy.data.objects.remove(o, do_unlink=True)
            self.templates[glb_name] = entries
            return entries

        bm = bmesh.new()
        merged_mats = []
        mat_to_idx = {}
        raw_meshes = []
        for o in mesh_objs:
            mdata = o.data
            raw_meshes.append(mdata)
            mw = o.matrix_world.copy()
            mw.translation = mw.translation + shift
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
            v_map = [bm.verts.new(v.co) for v in tmp.verts]
            for f in tmp.faces:
                try:
                    nf = bm.faces.new([v_map[v.index] for v in f.verts])
                    nf.material_index = slot_map[f.material_index] if f.material_index < len(slot_map) else 0
                    nf.smooth = f.smooth
                except ValueError:
                    pass
            tmp.free()

        for o in added:
            bpy.data.objects.remove(o, do_unlink=True)
        for mdata in raw_meshes:
            if mdata.users == 0:
                bpy.data.meshes.remove(mdata)

        merged_mesh = bpy.data.meshes.new(f"Merged_{glb_name[:-4]}")
        bm.to_mesh(merged_mesh)
        bm.free()
        for fm in merged_mats:
            merged_mesh.materials.append(fm)
        merged_mesh.update()
        from mathutils import Matrix
        entries = [(merged_mesh, Matrix.Identity(4))]
        self.templates[glb_name] = entries
        return entries

    def spawn(self, glb_name, x, y, z=0.0, yaw_deg=0.0, scale=1.0, tilt_x_deg=0.0):
        entries = self._load_template(glb_name)
        if not entries:
            return
        root = bpy.data.objects.new(f"Inst_{glb_name[:-4]}", None)
        root.location = (x, y, z)
        root.rotation_euler = (math.radians(tilt_x_deg), 0.0, math.radians(yaw_deg))
        root.scale = (scale, scale, scale)
        self.inst_col.objects.link(root)
        for idx, (mesh_data, rel_m) in enumerate(entries):
            child = bpy.data.objects.new(f"M_{glb_name[:-4]}_{idx}", mesh_data)
            child.parent = root
            child.matrix_basis = rel_m
            self.inst_col.objects.link(child)

    def spawn_tir_semi(self, x_cab, y, z=0.0, yaw_deg=-90.0):
        """
        Spawn full articulated European TIR semi-truck (tractor + trailer).
        yaw_deg=-90 faces +X (East); yaw_deg=+90 faces -X (West); yaw_deg=0 faces +Y.
        """
        rad = math.radians(yaw_deg)
        # Forward vector in Blender for yaw_deg (0 -> +Y, -90 -> +X, +90 -> -X)
        fx, fy = -math.sin(rad), math.cos(rad)
        self.spawn("semi_tractor_lod2.glb", x_cab, y, z, yaw_deg=yaw_deg, scale=1.0)
        # Trailer center sits 8.1 m behind tractor center along -forward
        self.spawn("semi_trailer_lod2.glb", x_cab - fx * 8.1, y - fy * 8.1, z, yaw_deg=yaw_deg, scale=1.0)


# ---------------------------------------------------------------------------
# Textured Ground / Context Building Helpers (Preview-Only)
# ---------------------------------------------------------------------------
def make_cached_tex_mat(name, diff_path, nor_path=None, rough=0.88, uv_tile=1.0, tint=None):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = rough
    if diff_path and os.path.isfile(diff_path):
        img = bpy.data.images.load(diff_path, check_existing=True)
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = img
        if uv_tile != 1.0:
            tc = nt.nodes.new("ShaderNodeTexCoord")
            mp = nt.nodes.new("ShaderNodeMapping")
            mp.inputs["Scale"].default_value = (uv_tile, uv_tile, 1.0)
            nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
            nt.links.new(mp.outputs["Vector"], tex.inputs["Vector"])
        if tint is not None:
            mix = nt.nodes.new("ShaderNodeMix")
            mix.data_type = "RGBA"
            mix.blend_type = "MULTIPLY"
            mix.inputs["Factor"].default_value = 1.0
            mix.inputs["B"].default_value = tint
            nt.links.new(tex.outputs["Color"], mix.inputs["A"])
            nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
        else:
            nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        if nor_path and os.path.isfile(nor_path):
            nimg = bpy.data.images.load(nor_path, check_existing=True)
            nimg.colorspace_settings.name = "Non-Color"
            ntex = nt.nodes.new("ShaderNodeTexImage")
            ntex.image = nimg
            nmap = nt.nodes.new("ShaderNodeNormalMap")
            nmap.inputs["Strength"].default_value = 0.75
            if uv_tile != 1.0:
                nt.links.new(mp.outputs["Vector"], ntex.inputs["Vector"])
            nt.links.new(ntex.outputs["Color"], nmap.inputs["Color"])
            nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_ctx_materials():
    """Materials shared by preview-only background city blocks, roads, and landscape."""
    return [
        make_cached_tex_mat("Ctx_Grass", os.path.join(PH_CACHE, "grass_ground_diffuse_1k.jpg"), os.path.join(PH_CACHE, "grass_ground_nor_gl_1k.jpg"), rough=0.94),         # 0
        make_cached_tex_mat("Ctx_ForestFloor", os.path.join(PH_CACHE, "forrest_ground_01_diffuse_1k.jpg"), os.path.join(PH_CACHE, "forrest_ground_01_nor_gl_1k.jpg"), rough=0.95),  # 1
        make_cached_tex_mat("Ctx_Asphalt", os.path.join(PH_CACHE, "asphalt_04_diffuse_1k.jpg"), os.path.join(PH_CACHE, "asphalt_04_nor_gl_1k.jpg"), rough=0.84),            # 2
        make_cached_tex_mat("Ctx_Cobble", os.path.join(PH_CACHE, "cobblestone_pavement_diffuse_1k.jpg"), os.path.join(PH_CACHE, "cobblestone_pavement_nor_gl_1k.jpg"), rough=0.85),  # 3
        make_cached_tex_mat("Ctx_CreamWall", os.path.join(BN_TEX_DIR, "ph_cream_plaster_diff.jpg"), os.path.join(BN_TEX_DIR, "ph_stucco_nor.jpg"), rough=0.80),              # 4
        make_cached_tex_mat("Ctx_OchreWall", os.path.join(BN_TEX_DIR, "ph_ochre_plaster_diff.jpg"), os.path.join(BN_TEX_DIR, "ph_stucco_nor.jpg"), rough=0.80),              # 5
        make_cached_tex_mat("Ctx_BrickWall", os.path.join(BN_TEX_DIR, "ph_riga_brick_diff.jpg"), os.path.join(BN_TEX_DIR, "ph_riga_brick_nor.jpg"), rough=0.82),             # 6
        make_cached_tex_mat("Ctx_ClayRoof", os.path.join(BN_TEX_DIR, "ph_clay_roof_diff.jpg"), os.path.join(BN_TEX_DIR, "ph_clay_roof_nor.jpg"), rough=0.76),                # 7
        make_cached_tex_mat("Ctx_SlateRoof", os.path.join(BN_TEX_DIR, "ph_slate_roof_diff.jpg"), os.path.join(BN_TEX_DIR, "ph_slate_roof_nor.jpg"), rough=0.70),             # 8
        make_cached_tex_mat("Ctx_Granite", os.path.join(BN_TEX_DIR, "ph_granite_diff.jpg"), os.path.join(BN_TEX_DIR, "ph_granite_nor.jpg"), rough=0.78),                     # 9
        make_cached_tex_mat("Ctx_WinDark", os.path.join(BN_TEX_DIR, "ph_window_dark.jpg"), None, rough=0.12),                                                                # 10
        make_solid_mat("Ctx_Water", (0.04, 0.11, 0.18, 1.0), rough=0.07, metal=0.15),                                                                                        # 11
        make_solid_mat("Ctx_GlassTower", (0.14, 0.24, 0.34, 1.0), rough=0.09, metal=0.45),                                                                                   # 12
        make_solid_mat("Ctx_GalvSteel", (0.64, 0.67, 0.70, 1.0), rough=0.36, metal=0.82),                                                                                    # 13
        make_solid_mat("Ctx_DarkSteel", (0.14, 0.17, 0.20, 1.0), rough=0.44, metal=0.72),                                                                                    # 14
        make_solid_mat("Ctx_WhitePaint", (0.93, 0.94, 0.94, 1.0), rough=0.70, metal=0.0),                                                                                    # 15
        make_solid_mat("Ctx_YellowPaint", (0.90, 0.72, 0.10, 1.0), rough=0.55, metal=0.0),                                                                                   # 16
        make_solid_mat("Ctx_ByGreen", (0.01, 0.36, 0.18, 1.0), rough=0.42, metal=0.15),                                                                                      # 17
        make_solid_mat("Ctx_HangarWall", (0.76, 0.78, 0.80, 1.0), rough=0.52, metal=0.32),                                                                                   # 18
        make_solid_mat("Ctx_Copper", (0.19, 0.42, 0.35, 1.0), rough=0.46, metal=0.65),                                                                                       # 19
        make_solid_mat("Ctx_Gold", (0.88, 0.70, 0.22, 1.0), rough=0.24, metal=0.90),                                                                                         # 20
        make_solid_mat("Ctx_LampGlow", (0.98, 0.94, 0.82, 1.0), rough=0.20, emit_rgba=(1.0, 0.94, 0.82, 1.0), emit_strength=1.8),                                            # 21
        make_solid_mat("Ctx_RoseWall", (0.78, 0.62, 0.54, 1.0), rough=0.82, metal=0.0),                                                                                      # 22
        make_solid_mat("Ctx_SageWall", (0.64, 0.70, 0.62, 1.0), rough=0.82, metal=0.0),                                                                                      # 23
    ]


(
    C_GRASS, C_FOREST, C_ASPHALT, C_COBBLE, C_CREAM, C_OCHRE, C_BRICK, C_CLAY, C_SLATE,
    C_GRANITE, C_WIN, C_WATER, C_GLASS, C_GALV, C_DARK, C_WHITE, C_YELLOW, C_BYGREEN,
    C_HANGAR, C_COPPER, C_GOLD, C_GLOW, C_ROSE, C_SAGE,
) = range(24)


def finalize_ctx_mesh(mb, mats, name="PreviewContext"):
    mesh = bpy.data.meshes.new(name)
    mb.bm.to_mesh(mesh)
    mb.bm.free()
    for m in mats:
        mesh.materials.append(m)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def add_bg_city_block(mb, x0, x1, y0, y1, z0, h, wall_mat, roof_mat, pitched=True, add_wins=True, rng=None):
    """Realistic multi-storey European urban background building with window bands & pitched roof."""
    mb.box(x0, x1, y0, y1, z0 - 1.5, z0 + h, wall_mat, roof_mat, 5.0)
    mb.box(x0 - 0.18, x1 + 0.18, y0 - 0.18, y1 + 0.18, z0 + h - 0.25, z0 + h + 0.15, C_WHITE, roof_mat, 3.0)
    if pitched:
        rh = min(5.5, 0.35 * min(x1 - x0, y1 - y0))
        mb.hipped_roof(x0, x1, y0, y1, z0 + h + 0.12, rh, roof_mat, hip_in=min(3.5, 0.25 * min(x1 - x0, y1 - y0)), overhang=0.45)
    if add_wins and h >= 7.0:
        n_fl = min(6, max(2, int((h - 2.0) / 3.4)))
        # Add clean dark window strips along visible facades (lightweight quad count!)
        for fl in range(n_fl):
            wz = z0 + 2.6 + fl * 3.3
            if wz + 1.1 > z0 + h:
                break
            # North (+Y) & South (-Y) facades
            nx = max(2, min(7, int((x1 - x0) / 4.2)))
            for k in range(nx):
                wx = x0 + 2.0 + (k + 0.5) * (x1 - x0 - 4.0) / nx
                uv = WIN_GRID_UVS[(k + fl) % 4]
                for sy, ny in ((y0 - 0.05, -1), (y1 + 0.05, 1)):
                    hw = 0.85
                    hh = 1.05
                    if ny < 0:
                        mb.quad((wx - hw, sy, wz - hh), (wx + hw, sy, wz - hh), (wx + hw, sy, wz + hh), (wx - hw, sy, wz + hh),
                                [(uv[0], uv[2]), (uv[1], uv[2]), (uv[1], uv[3]), (uv[0], uv[3])], C_WIN)
                    else:
                        mb.quad((wx + hw, sy, wz - hh), (wx - hw, sy, wz - hh), (wx - hw, sy, wz + hh), (wx + hw, sy, wz + hh),
                                [(uv[0], uv[2]), (uv[1], uv[2]), (uv[1], uv[3]), (uv[0], uv[3])], C_WIN)
            ny_cnt = max(2, min(6, int((y1 - y0) / 4.2)))
            for k in range(ny_cnt):
                wy = y0 + 2.0 + (k + 0.5) * (y1 - y0 - 4.0) / ny_cnt
                uv = WIN_GRID_UVS[(k + fl + 1) % 4]
                for sx, nx_dir in ((x0 - 0.05, -1), (x1 + 0.05, 1)):
                    hw = 0.85
                    hh = 1.05
                    if nx_dir < 0:
                        mb.quad((sx, wy + hw, wz - hh), (sx, wy - hw, wz - hh), (sx, wy - hw, wz + hh), (sx, wy + hw, wz + hh),
                                [(uv[0], uv[2]), (uv[1], uv[2]), (uv[1], uv[3]), (uv[0], uv[3])], C_WIN)
                    else:
                        mb.quad((sx, wy - hw, wz - hh), (sx, wy + hw, wz - hh), (sx, wy + hw, wz + hh), (sx, wy - hw, wz + hh),
                                [(uv[0], uv[2]), (uv[1], uv[2]), (uv[1], uv[3]), (uv[0], uv[3])], C_WIN)


def add_ground_tile(mb, x0, x1, y0, y1, z, mat_idx, tile_sz=18.0):
    u = (x1 - x0) / tile_sz
    v = (y1 - y0) / tile_sz
    mb.quad((x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z), [(0, 0), (u, 0), (u, v), (0, v)], mat_idx)


# ---------------------------------------------------------------------------
# 1. RIGA RICH ENVIRONMENT CONTEXT (Daugava + Old Riga + Pardaugava + Traffic)
# ---------------------------------------------------------------------------
def build_riga_preview_context(pool):
    mats = make_ctx_materials()
    mb = MeshBuilder()
    rng = random.Random(301)

    # Continuous Daugava River water extending East/West to horizon (y=-26.5..+26.5)
    add_ground_tile(mb, -480, 480, -26.5, 26.5, -3.62, C_WATER, 20.0)
    # Continuous granite river embankments beyond landmark bounds
    for x0, x1 in ((-480, -61.8), (65.8, 480)):
        mb.box(x0, x1, -28.0, -25.2, -5.0, 0.08, C_GRANITE, C_GRANITE, 4.5)
        mb.box(x0, x1, 25.2, 28.0, -5.0, 0.08, C_GRANITE, C_GRANITE, 4.5)
        add_ground_tile(mb, x0, x1, -37.0, -28.0, 0.04, C_ASPHALT, 10.0)
    # South Old Riga cobbled/urban terrain & North Pardaugava green park + embankment
    add_ground_tile(mb, -480, 480, -480, -37.0, -0.06, C_COBBLE, 10.0)
    add_ground_tile(mb, -480, 480, 28.0, 480, -0.06, C_GRASS, 16.0)
    # Pardaugava highway approach continuing North (+Y) from Vansu Bridge
    add_ground_tile(mb, -14.5, 2.5, 43.5, 260.0, 0.04, C_ASPHALT, 10.0)
    add_ground_tile(mb, -14.5, 2.5, -220.0, -39.5, 0.04, C_ASPHALT, 10.0)

    # Dense Old Riga historic riverfront & Old Town city blocks flanking & behind Blackheads/St. Peter's!
    wall_choices = [C_CREAM, C_OCHRE, C_BRICK, C_ROSE, C_SAGE]
    roof_choices = [C_CLAY, C_CLAY, C_SLATE]
    # Flanking riverfront facades East (+X) and West (-X) of the landmark
    riverfront_blocks = [
        (56, 78, -68, -42, 16.5), (80, 106, -66, -41, 18.2), (108, 136, -68, -42, 15.8), (138, 175, -72, -43, 19.0),
        (-86, -60, -68, -42, 17.0), (-114, -88, -66, -42, 15.5), (-148, -116, -70, -44, 18.5),
    ]
    for x0, x1, y0, y1, hh in riverfront_blocks:
        add_bg_city_block(mb, x0, x1, y0, y1, 0.0, hh, rng.choice(wall_choices), rng.choice(roof_choices), True, True, rng)

    # Multi-row Old Riga skyline stretching South behind Blackheads & St. Peter's (y = -78..-240)
    for row_i, y_front in enumerate((-78, -108, -142, -182)):
        for x0 in range(-180, 200, 28):
            w = rng.uniform(18.0, 25.0)
            d = rng.uniform(18.0, 24.0)
            hh = rng.uniform(13.5, 22.5) + (row_i * 1.2)
            add_bg_city_block(mb, x0, x0 + w, y_front - d, y_front, 0.0, hh,
                              rng.choice(wall_choices), rng.choice(roof_choices), True, (row_i < 2), rng)

    # Iconic Riga Dome Cathedral Baroque Spire silhouette (West Old Town background, x=-82, y=-96)
    dx, dy = -82.0, -96.0
    mb.box(dx - 7.5, dx + 7.5, dy - 7.5, dy + 7.5, 0.0, 32.0, C_BRICK, C_COPPER, 4.5)
    mb.lathe_smooth((dx, dy, 32.0), [(7.2, 0.0), (5.5, 5.0), (6.0, 9.0), (3.6, 14.0), (3.8, 19.0), (2.2, 24.0), (0.8, 30.0), (0.1, 35.0)], 16, C_COPPER, 4.0, True)
    # Distant St. James's green spire silhouette (East-South Old Town, x=+86, y=-102)
    jx, jy = 86.0, -102.0
    mb.box(jx - 5.2, jx + 5.2, jy - 5.2, jy + 5.2, 0.0, 28.0, C_BRICK, C_COPPER, 4.5)
    mb.lathe_smooth((jx, jy, 28.0), [(5.0, 0.0), (2.6, 12.0), (0.9, 24.0), (0.1, 31.0)], 14, C_COPPER, 4.0, True)
    # Iconic Latvian Academy of Sciences Stalinist high-rise silhouette far East-South (x=+165, y=-175)
    ax, ay = 165.0, -175.0
    mb.box(ax - 16, ax + 16, ay - 16, ay + 16, 0.0, 34.0, C_CREAM, C_CREAM, 5.0)
    mb.box(ax - 10, ax + 10, ay - 10, ay + 10, 34.0, 56.0, C_CREAM, C_CREAM, 5.0)
    mb.box(ax - 6, ax + 6, ay - 6, ay + 6, 56.0, 72.0, C_CREAM, C_CREAM, 4.0)
    mb.lathe_smooth((ax, ay, 72.0), [(4.5, 0.0), (1.8, 12.0), (0.2, 24.0)], 12, C_GOLD, 3.0, True)

    # Modern Pardaugava glass landmark tower (Saules Akmens / Swedbank) far North-East across the river
    mb.box(46.0, 74.0, 58.0, 82.0, 0.0, 52.0, C_GLASS, C_DARK, 6.0)
    mb.box(88.0, 126.0, 62.0, 92.0, 0.0, 24.0, C_CREAM, C_SLATE, 5.0)

    finalize_ctx_mesh(mb, mats, "Riga_PreviewContext")

    # Lush Riverside Linden/Birch/Oak Trees along Pardaugava park & Old Riga embankment (never blocking hero buildings!)
    tree_species = ["tree_linden_lod1.glb", "tree_oak_lod1.glb", "tree_birch_lod1.glb", "tree_broadleaf_lod1.glb"]
    # North Pardaugava embankment park (left & foreground flank)
    for tx, ty in [
        (-56, 36), (-44, 42), (-32, 34), (-22, 46), (14, 35), (26, 40), (38, 34), (52, 44), (68, 38), (85, 42),
        (-95, 36), (-76, 48), (-115, 42), (-62, 66), (-38, 68), (22, 62), (38, 56),
    ]:
        pool.spawn(rng.choice(tree_species), tx, ty, -0.05, yaw_deg=rng.uniform(0, 360), scale=rng.uniform(0.85, 1.25))
    # Old Riga waterfront boulevard trees flanking East & West of Ratslaukums
    for tx, ty in [(-54, -39), (-44, -40), (54, -39), (68, -40), (88, -39), (112, -40), (-74, -40), (-96, -39)]:
        pool.spawn(rng.choice(tree_species), tx, ty, -0.02, yaw_deg=rng.uniform(0, 360), scale=rng.uniform(0.80, 1.10))

    # Real DriveSim Traffic on Vansu Bridge Deck & 11. novembra krastmala!
    def v_deck_z(y):
        t = (y - 2.0) / 42.0
        return max(0.08, 2.75 + 0.95 * (1.0 - t * t) - (0.0 if abs(y) < 30.0 else (abs(y) - 30.0) * 0.16))

    # Bridge traffic (bx=-6: northbound x=-4.0/-1.8 yaw=0, southbound x=-8.2/-10.8 yaw=180)
    bridge_vehicles = [
        ("bus_citaro_lod2.glb", -2.2, -10.0, 0.0),
        ("a4_lod2.glb", -4.6, 6.0, 0.0),
        ("passat3bg_lod2.glb", -2.2, 22.0, 0.0),
        ("e39_lod2.glb", -9.8, 12.0, 180.0),
        ("golf4_lod2.glb", -7.6, -4.0, 180.0),
        ("minibus_sprinter_lod2.glb", -9.8, -22.0, 180.0),
    ]
    for glb, vx, vy, yaw in bridge_vehicles:
        pool.spawn(glb, vx, vy, v_deck_z(vy) + 0.02, yaw_deg=yaw)

    # Riverside Krastmala boulevard traffic (y=-34.5 eastbound yaw=-90, y=-30.5 westbound yaw=+90)
    for glb, vx, vy, yaw in [
        ("bus_setra_lod2.glb", 16.0, -34.5, -90.0),
        ("a4_lod2.glb", 36.0, -34.5, -90.0),
        ("astrag_lod2.glb", -32.0, -34.5, -90.0),
        ("e38_lod2.glb", 26.0, -30.5, 90.0),
        ("bora_lod2.glb", -24.0, -30.5, 90.0),
        ("t4_lod2.glb", 48.0, -30.5, 90.0),
    ]:
        pool.spawn(glb, vx, vy, 0.06, yaw_deg=yaw)


# ---------------------------------------------------------------------------
# 2. TALLINN RICH ENVIRONMENT CONTEXT (Old Town + Tammsaare Park + Tram)
# ---------------------------------------------------------------------------
def build_tallinn_preview_context(pool):
    mats = make_ctx_materials()
    mb = MeshBuilder()
    rng = random.Random(302)

    # Continuous Old Town cobble & Parnu mnt / Viru Ring asphalt extending to horizon
    add_ground_tile(mb, -360, 360, -16.0, 360, -0.06, C_COBBLE, 9.0)
    add_ground_tile(mb, -360, 360, -34.0, -15.5, -0.04, C_ASPHALT, 10.0)
    add_ground_tile(mb, -360, 360, -360, -34.0, -0.06, C_GRASS, 16.0)
    # Continuation of Viru Ring tram rails East & West
    for ry in (-23.8, -22.7, -21.2, -20.1):
        for x0, x1 in ((-220, -51.8), (51.8, 220)):
            mb.box(x0, x1, ry - 0.06, ry + 0.06, 0.0, 0.05, C_DARK, C_GALV, 2.0)

    # Dense Hanseatic Tallinn Old Town blocks wrapping behind & flanking Viru Gate!
    wall_choices = [C_CREAM, C_OCHRE, C_ROSE, C_SAGE, C_BRICK]
    roof_choices = [C_CLAY, C_CLAY, C_CLAY, C_SLATE]
    # Flanking East & West Old Town city blocks
    side_blocks = [
        (38, 60, -13, 10, 14.5), (62, 88, -14, 14, 16.8), (90, 122, -14, 18, 18.2),
        (22, 46, 12, 38, 15.2), (48, 76, 16, 42, 16.0), (78, 110, 18, 46, 17.5),
        (-56, -32, 6, 30, 14.0), (-84, -58, 4, 32, 16.2), (-115, -86, 6, 36, 17.0),
        (-48, -22, 32, 56, 15.8), (-78, -50, 34, 60, 16.5),
    ]
    for x0, x1, y0, y1, hh in side_blocks:
        add_bg_city_block(mb, x0, x1, y0, y1, 0.0, hh, rng.choice(wall_choices), rng.choice(roof_choices), True, True, rng)

    # Multi-row Old Town medieval rooftops rising subtly toward Toompea Hill behind Town Hall (y = +58..+210)
    for row_i, y_front in enumerate((58, 86, 118, 154)):
        z_hill = row_i * 2.2
        for x0 in range(-150, 165, 25):
            w = rng.uniform(16.0, 22.0)
            d = rng.uniform(16.0, 22.0)
            hh = rng.uniform(12.5, 19.5)
            add_bg_city_block(mb, x0, x0 + w, y_front, y_front + d, z_hill, hh,
                              rng.choice(wall_choices), rng.choice(roof_choices), True, (row_i < 2), rng)

    # Iconic Tallinn Old Town Gothic Spires in background skyline:
    # St. Nicholas Church spire (West-North, x=-42, y=+92) & St. Olaf's mega-spire (North-East, x=+44, y=+108)
    for sx, sy, base_h, spire_h in ((-42.0, 92.0, 28.0, 34.0), (44.0, 108.0, 32.0, 44.0), (-82.0, 115.0, 26.0, 26.0)):
        mb.box(sx - 5.2, sx + 5.2, sy - 5.2, sy + 5.2, 2.0, base_h, C_CREAM, C_COPPER, 4.0)
        mb.lathe_smooth((sx, sy, base_h), [(5.0, 0.0), (3.2, spire_h * 0.35), (1.3, spire_h * 0.72), (0.12, spire_h)], 14, C_COPPER, 4.0, True)

    # Classic modern/Art-Nouveau hotel & Viru Ring buildings framing South-East/West far behind camera & right edge
    add_bg_city_block(mb, 54, 86, -54, -36, 0.0, 22.0, C_CREAM, C_SLATE, False, True, rng)
    add_bg_city_block(mb, -92, -56, -54, -36, 0.0, 18.5, C_OCHRE, C_SLATE, True, True, rng)

    finalize_ctx_mesh(mb, mats, "Tallinn_PreviewContext")

    # Lush Musumagi Bastion & Tammsaare Park Trees framing West & East of Viru Gate (matching real Tallinn!)
    tree_species = ["tree_linden_lod1.glb", "tree_oak_lod1.glb", "tree_birch_lod1.glb", "tree_broadleaf_lod1.glb"]
    for tx, ty, tz in [
        # West Musumagi bastion grassy terrace (x=-44..-16, y=-13..0, z=1.05)
        (-17.5, -8.5, 1.02), (-25.5, -10.5, 1.02), (-33.0, -5.0, 1.02), (-40.0, -11.5, 1.02),
        (-36.5, 1.0, 0.95), (-48.0, -6.0, 0.0), (-58.0, -12.0, 0.0), (-68.0, -4.0, 0.0),
        # East Tammsaare park boulevard trees
        (40.0, -14.5, 0.0), (50.0, -12.0, 0.0), (62.0, -15.0, 0.0),
        # South Tammsaare park edge behind Viru Ring
        (-46.0, -40.0, 0.0), (-34.0, -39.0, 0.0), (14.0, -38.5, 0.0), (28.0, -39.5, 0.0), (42.0, -38.5, 0.0),
    ]:
        pool.spawn(rng.choice(tree_species), tx, ty, tz, yaw_deg=rng.uniform(0, 360), scale=rng.uniform(0.78, 1.15))

    # Real DriveSim TALLINN TRAM gliding along Viru Ring rails (y=-23.25) + boulevard traffic + Viru St pedestrians!
    pool.spawn("tram_ngt6c_lod2.glb", -4.0, -23.25, 0.04, yaw_deg=-90.0)
    for glb, vx, vy, yaw in [
        ("bus_citaro_lod2.glb", 26.0, -17.8, 90.0),
        ("a4_lod2.glb", 14.0, -29.5, -90.0),
        ("golf4_lod2.glb", -14.0, -29.5, -90.0),
        ("passat3bg_lod2.glb", 32.0, -29.5, -90.0),
        ("e39_lod2.glb", -20.0, -17.8, 90.0),
        ("astrag_lod2.glb", 4.0, -17.8, 90.0),
    ]:
        pool.spawn(glb, vx, vy, 0.02, yaw_deg=yaw)

    # Pedestrians strolling through Viru Gate along cobbled Viru Street!
    for glb, px, py, yaw in [
        ("human_male_jacket_lod2.glb", -1.8, -5.5, 10.0),
        ("human_female_coat_lod2.glb", -0.6, -6.2, 5.0),
        ("human_male_casual_lod2.glb", 3.2, 1.5, 175.0),
        ("human_female_dress_lod2.glb", 1.8, 13.5, 0.0),
        ("human_senior_coat_lod2.glb", -2.5, 16.0, 185.0),
    ]:
        pool.spawn(glb, px, py, 0.02, yaw_deg=yaw)


# ---------------------------------------------------------------------------
# 3. KYIV RICH ENVIRONMENT CONTEXT (Pechersk Hillside + Hotel Ukraine + Traffic)
# ---------------------------------------------------------------------------
def build_kyiv_preview_context(pool):
    mats = make_ctx_materials()
    mb = MeshBuilder()
    rng = random.Random(303)

    # Continuous 6-lane Khreshchatyk boulevard & Kyiv urban ground to horizon
    add_ground_tile(mb, -460, 460, -26.0, -4.0, -0.04, C_ASPHALT, 10.0)
    add_ground_tile(mb, -460, 460, -460, -26.0, -0.06, C_GRANITE, 12.0)
    add_ground_tile(mb, -460, 460, -4.0, 56.0, -0.04, C_GRANITE, 12.0)
    # Lush Pechersk / Instytutska sloped green hillside rising gently behind Maidan (y = +54..+260)!
    mb.quad((-460, 54, 0.0), (460, 54, 0.0), (460, 125, 16.0), (-460, 125, 16.0), [(0, 0), (35, 0), (35, 6), (0, 6)], C_GRASS)
    mb.quad((-460, 125, 16.0), (460, 125, 16.0), (460, 320, 22.0), (-460, 320, 22.0), [(0, 0), (35, 0), (35, 12), (0, 12)], C_GRASS)

    # Iconic 16-Storey Stalinist HOTEL UKRAINE crowning the Pechersk hill right behind Independence Monument!
    hx, hy, hz = 24.0, 114.0, 13.5
    # Central towering stepped cream-sandstone shaft + flanking wings (unmistakable Kyiv Maidan backdrop!)
    add_bg_city_block(mb, hx - 32, hx + 32, hy - 12, hy + 12, hz, 34.0, C_CREAM, C_SLATE, False, True, rng)
    add_bg_city_block(mb, hx - 16, hx + 16, hy - 11, hy + 11, hz + 34.0, 18.0, C_CREAM, C_SLATE, False, True, rng)
    mb.box(hx - 9.0, hx + 9.0, hy - 8.0, hy + 8.0, hz + 52.0, hz + 60.0, C_CREAM, C_SLATE, 4.0)
    mb.box(hx - 16.6, hx + 16.6, hy - 11.6, hy + 11.6, hz + 51.4, hz + 52.6, C_WHITE, C_SLATE, 3.0)

    # Flanking Grand Classical Khreshchatyk 6-7 storey blocks continuing East (+X) and West (-X)
    khresh_blocks = [
        (48, 86, -54, -30, 0.0, 24.5, C_OCHRE),
        (90, 132, -54, -30, 0.0, 25.5, C_CREAM),
        (136, 182, -54, -30, 0.0, 23.0, C_OCHRE),
        (-96, -58, -54, -30, 0.0, 23.5, C_CREAM),
        (-140, -100, -54, -30, 0.0, 25.0, C_OCHRE),
        # North side of Khreshchatyk East of Maidan (Trade Unions Building / European Square blocks!)
        (46, 84, 4, 34, 0.0, 22.5, C_CREAM),
        (88, 128, 4, 36, 0.0, 24.0, C_OCHRE),
        (132, 178, 4, 38, 0.0, 21.5, C_ROSE),
        # West of Conservatory
        (-94, -58, 12, 42, 0.0, 21.0, C_CREAM),
        (-136, -98, 12, 44, 0.0, 23.0, C_OCHRE),
    ]
    for x0, x1, y0, y1, z0, hh, wm in khresh_blocks:
        add_bg_city_block(mb, x0, x1, y0, y1, z0, hh, wm, C_SLATE, True, True, rng)

    # Upper Pechersk hillside historic blocks & golden-domed Kyiv Cathedral silhouette in far background
    for bx, by, bz, bh, wm in [
        (-54, 112, 13.0, 24.0, C_OCHRE), (-18, 118, 14.5, 22.0, C_CREAM),
        (76, 110, 12.5, 26.0, C_CREAM), (116, 116, 14.0, 24.0, C_ROSE),
        (-95, 116, 14.0, 25.0, C_CREAM), (156, 118, 14.0, 28.0, C_OCHRE),
    ]:
        add_bg_city_block(mb, bx - 16, bx + 16, by - 12, by + 12, bz, bh, wm, C_SLATE, True, True, rng)

    # Golden-domed Pechersk / St. Sophia style cathedral domes glinting on distant East ridge (x=+108, y=+155)
    cx, cy, cz = 108.0, 155.0, 18.0
    mb.box(cx - 12, cx + 12, cy - 10, cy + 10, cz, cz + 20.0, C_WHITE, C_COPPER, 4.5)
    for dx, dy, r_d, h_d in ((0, 0, 4.6, 12.0), (-7.5, -5, 2.6, 7.5), (7.5, -5, 2.6, 7.5), (-7.5, 5, 2.6, 7.5), (7.5, 5, 2.6, 7.5)):
        mb.cyl((cx + dx, cy + dy, cz + 20.0), (cx + dx, cy + dy, cz + 20.0 + h_d * 0.65), r_d * 0.85, r_d * 0.85, 14, C_WHITE, C_WHITE)
        mb.lathe_smooth((cx + dx, cy + dy, cz + 20.0 + h_d * 0.65), [(r_d * 0.9, 0.0), (r_d * 1.05, h_d * 0.25), (r_d * 0.5, h_d * 0.65), (0.08, h_d)], 16, C_GOLD, 2.0, True)

    finalize_ctx_mesh(mb, mats, "Kyiv_PreviewContext")

    # Iconic Kyiv Chestnut & Linden Trees carpeting the Pechersk hillside & lining Khreshchatyk promenade!
    tree_species = ["tree_linden_lod1.glb", "tree_oak_lod1.glb", "tree_broadleaf_lod1.glb", "tree_birch_lod1.glb"]
    # Pechersk green hillside trees behind Conservatory colonnade (y = +54..+102)
    for tx in range(-95, 125, 13):
        for ty in (56.0, 70.0, 86.0):
            if -6 < tx < 44 and ty > 82:
                continue  # keep Hotel Ukraine facade clear
            tz = max(0.0, (ty - 54.0) * (16.0 / 71.0)) - 0.3
            pool.spawn(rng.choice(tree_species), tx + rng.uniform(-3, 3), ty + rng.uniform(-3, 3), tz,
                       yaw_deg=rng.uniform(0, 360), scale=rng.uniform(0.95, 1.35))
    # Khreshchatyk boulevard chestnut trees along South promenade & East/West of plaza (never blocking gantry/monument!)
    for tx, ty in [
        (-52, -28.5), (-32, -28.5), (-14, -28.5), (6, -28.5), (50, -28.5), (68, -28.5),
        (-56, -1.5), (44, -1.5), (58, -1.5), (76, -1.5), (42, 24.0), (46, 38.0),
    ]:
        pool.spawn(rng.choice(tree_species), tx, ty, 0.16, yaw_deg=rng.uniform(0, 360), scale=rng.uniform(0.80, 1.08))

    # Bustling 6-Lane Khreshchatyk Traffic + Maidan Strolling Pedestrians!
    for glb, vx, vy, yaw in [
        # Eastbound lanes (y = -23.5, -20.2, -16.8, yaw = -90)
        ("bus_citaro_lod2.glb", -14.0, -23.5, -90.0),
        ("a4_lod2.glb", 8.0, -20.2, -90.0),
        ("e39_lod2.glb", -28.0, -20.2, -90.0),
        ("passat3bg_lod2.glb", 26.0, -16.8, -90.0),
        ("golf4_lod2.glb", -4.0, -16.8, -90.0),
        ("minibus_sprinter_lod2.glb", -52.0, -23.5, -90.0),
        # Westbound lanes (y = -13.2, -9.8, -6.5, yaw = +90)
        ("bus_setra_lod2.glb", 20.0, -6.5, 90.0),
        ("e38_lod2.glb", -2.0, -9.8, 90.0),
        ("bora_lod2.glb", -22.0, -13.2, 90.0),
        ("astrag_lod2.glb", 38.0, -9.8, 90.0),
        ("t4_lod2.glb", -46.0, -6.5, 90.0),
    ]:
        pool.spawn(glb, vx, vy, 0.02, yaw_deg=yaw)

    for glb, px, py, yaw in [
        ("human_male_jacket_lod2.glb", -12.0, 2.0, 45.0),
        ("human_female_coat_lod2.glb", -10.6, 2.5, 50.0),
        ("human_male_casual_lod2.glb", 11.5, 4.0, -120.0),
        ("human_female_dress_lod2.glb", 13.0, 3.2, -110.0),
        ("human_senior_coat_lod2.glb", 0.5, 9.5, 0.0),
    ]:
        pool.spawn(glb, px, py, 0.22, yaw_deg=yaw)


# ---------------------------------------------------------------------------
# 4. BREST M1/E30 KPP RICH ENVIRONMENT CONTEXT (Forest + TIR Queues + Hangar)
# ---------------------------------------------------------------------------
def build_brest_kpp_preview_context(pool):
    mats = make_ctx_materials()
    mb = MeshBuilder()
    rng = random.Random(304)

    # Textured rolling Belarusian meadow & forest-floor ground to horizon (replaces flat green plane!)
    add_ground_tile(mb, -480, 480, -480, 480, -0.18, C_GRASS, 22.0)
    # Darker woodland floor under dense pine forests flanking North & South of M1 highway
    add_ground_tile(mb, -420, 460, 44.0, 320.0, -0.14, C_FOREST, 18.0)
    add_ground_tile(mb, -420, 460, -320.0, -36.0, -0.14, C_FOREST, 18.0)

    # Continuous 4-lane M1/E30 highway extending West (to Poland/Bug River) & East (to Minsk!)
    for x0, x1 in ((-420.0, -55.8), (55.8, 460.0)):
        add_ground_tile(mb, x0, x1, -18.5, 18.5, -0.02, C_ASPHALT, 12.0)
        # Green central divider strip & white edge/lane lines
        mb.box(x0, x1, -1.85, 1.85, -0.05, 0.16, C_GRANITE, C_GRASS, 5.0)
        for ey in (-16.5, -2.1, 2.1, 16.5):
            mb.box(x0, x1, ey - 0.11, ey + 0.11, -0.01, 0.02, C_WHITE, C_WHITE, 2.0)
        # Guardrails along central median & highway edges
        for gy in (-1.65, 1.65, -17.8, 17.8):
            mb.beam((x0, gy, 0.68), (x1, gy, 0.68), 0.10, 0.28, C_GALV)
    # Repeating highway floodlights receding along the M1 highway to Minsk & Terespol
    for lx in (-86, -124, -164, 78, 114, 152, 192, 234):
        mb.lamp_post(lx, 0.0, 0.16, 11.2, (0, 1, 0), C_GALV, C_GLOW, dual=True)

    # Large North-East Belarusian Customs Inspection Hangar & TIR Truck Terminal Parking Lot (x=+12..+88, y=+22..+66)
    add_ground_tile(mb, 11.5, 92.0, 22.0, 68.0, -0.01, C_ASPHALT, 10.0)
    # Yellow customs TIR parking bay stripes
    for px in range(18, 76, 6):
        mb.box(px - 0.08, px + 0.08, 25.0, 38.0, 0.0, 0.025, C_YELLOW, C_YELLOW, 1.5)
    # Deep Customs X-Ray / Cargo Inspection Hangar (x=+36..+74, y=+42..+58)
    hx0, hx1, hy0, hy1 = 36.0, 74.0, 42.0, 58.0
    mb.box(hx0, hx1, hy0, hy1, -0.5, 9.2, C_HANGAR, C_SLATE, 4.5)
    mb.box(hx0 - 0.25, hx1 + 0.25, hy0 - 0.25, hy1 + 0.25, 8.6, 9.35, C_BYGREEN, C_DARK, 3.0)
    mb.hipped_roof(hx0, hx1, hy0, hy1, 9.30, 2.4, C_SLATE, hip_in=2.5, overhang=0.5)
    # 3 Tall roll-up TIR inspection bay doors on South facade (-Y)
    for bx in (44.0, 55.0, 66.0):
        mb.box(bx - 2.6, bx + 2.6, hy0 - 0.12, hy0 + 0.15, 0.0, 5.2, C_DARK, C_DARK, 2.0)
        mb.box(bx - 2.8, bx + 2.8, hy0 - 0.18, hy0 + 0.15, 5.15, 5.55, C_YELLOW, C_YELLOW, 1.5)

    # Border-Guard Steel Observation Watchtower (x=+22, y=+58, z=0..18.5 m)
    wx, wy = 22.0, 58.0
    for sx in (-1.6, 1.6):
        for sy in (-1.6, 1.6):
            mb.beam((wx + sx, wy + sy, 0.0), (wx + sx * 0.72, wy + sy * 0.72, 13.8), 0.18, 0.18, C_GALV)
    for lz in (3.5, 7.0, 10.5, 13.5):
        s = 1.6 - 0.45 * (lz / 13.8)
        mb.beam((wx - s, wy - s, lz), (wx + s, wy - s, lz), 0.12, 0.12, C_GALV)
        mb.beam((wx - s, wy + s, lz), (wx + s, wy + s, lz), 0.12, 0.12, C_GALV)
        mb.beam((wx - s, wy - s, lz), (wx - s, wy + s, lz), 0.12, 0.12, C_GALV)
        mb.beam((wx + s, wy - s, lz), (wx + s, wy + s, lz), 0.12, 0.12, C_GALV)
    mb.box(wx - 2.2, wx + 2.2, wy - 2.2, wy + 2.2, 13.6, 14.9, C_BYGREEN, C_DARK, 2.0)
    mb.box(wx - 2.1, wx + 2.1, wy - 2.1, wy + 2.1, 14.9, 16.5, C_GLASS, C_DARK, 2.0)
    mb.hipped_roof(wx - 2.4, wx + 2.4, wy - 2.4, wy + 2.4, 16.5, 1.4, C_BYGREEN, hip_in=1.2, overhang=0.45)

    # South-East Traveler Service / BelToll & Duty-Free Rest Area + Parking Apron (x=+40..+88, y=-54..-23)
    add_ground_tile(mb, 38.0, 92.0, -54.0, -22.5, -0.02, C_ASPHALT, 10.0)
    mb.box(48.0, 72.0, -48.0, -35.0, -0.5, 5.2, C_CREAM, C_CLAY, 4.0)
    mb.box(47.6, 72.4, -48.4, -34.6, 4.8, 5.35, C_BYGREEN, C_DARK, 3.0)
    mb.hipped_roof(48.0, 72.0, -48.0, -35.0, 5.30, 2.2, C_CLAY, hip_in=2.8, overhang=0.55)
    # Fuel/BelToll service canopy in front of rest building
    mb.box(50.0, 68.0, -34.5, -26.5, 4.5, 5.3, C_BYGREEN, C_WHITE, 3.0)
    for px in (54.0, 64.0):
        mb.box(px - 0.35, px + 0.35, -31.0, -30.0, 0.0, 4.55, C_WHITE, C_DARK, 1.5)

    # Border Compound Perimeter Security Fence (galvanized posts + horizontal security rails along North & South)
    def add_security_fence(p0, p1):
        v0, v1 = Vector((p0[0], p0[1], 0.0)), Vector((p1[0], p1[1], 0.0))
        dist = (v1 - v0).length
        n = max(2, int(dist / 4.0) + 1)
        for hz in (0.6, 1.4, 2.2, 2.75):
            mb.beam((p0[0], p0[1], hz), (p1[0], p1[1], hz), 0.06, 0.06, C_GALV)
        for i in range(n):
            p = v0.lerp(v1, i / (n - 1))
            mb.cyl((p.x, p.y, -0.2), (p.x, p.y, 2.85), 0.05, 0.05, 6, C_GALV)

    add_security_fence((-75, 36.5), (12, 36.5))
    add_security_fence((12, 36.5), (12, 68.0))
    add_security_fence((12, 68.0), (92, 68.0))
    add_security_fence((92, 68.0), (92, 21.5))
    add_security_fence((-75, -31.5), (38, -31.5))
    add_security_fence((38, -31.5), (38, -54.0))
    add_security_fence((38, -54.0), (92, -54.0))

    finalize_ctx_mesh(mb, mats, "Brest_KPP_PreviewContext")

    # DENSE BELARUSIAN BUG-VALLEY PINE & BIRCH FOREST framing the entire M1/E30 corridor to the horizon!
    forest_mix = [
        "tree_conifer_lod1.glb", "tree_conifer_lod1.glb", "tree_conifer_lod1.glb",
        "tree_conifer_lod1.glb", "tree_birch_lod1.glb", "tree_birch_lod1.glb", "tree_oak_lod1.glb",
    ]
    # North forest wall behind Admin Hall, TIR terminal, and receding East/West along M1
    for fx in range(-140, 250, 20):
        for fy in (44, 62, 84, 112):
            # Keep TIR parking yard & Hangar clear (x=10..96, y<71)
            if 9.0 <= fx <= 98.0 and fy < 72.0:
                continue
            # Keep directly behind admin hall slightly set back
            if -24.0 <= fx <= 14.0 and fy < 42.0:
                continue
            jx = fx + rng.uniform(-4.0, 4.0)
            jy = fy + rng.uniform(-4.0, 4.0)
            pool.spawn(rng.choice(forest_mix), jx, jy, -0.14, yaw_deg=rng.uniform(0, 360), scale=rng.uniform(0.95, 1.48))

    # South forest wall behind Brest Fortress Stele & South highway shoulder (keep camera sightline at (-48,-35) open!)
    for fx in range(-120, 250, 22):
        for fy in (-38, -58, -82):
            # Keep camera cone at (-48, -35) completely clear!
            if -72.0 <= fx <= -10.0 and fy > -60.0:
                continue
            # Keep South-East BelToll/Duty-Free compound clear (x=36..96, y=-58..-22)
            if 34.0 <= fx <= 96.0 and fy > -58.0:
                continue
            # Keep Brest stele foreground open
            if 6.0 <= fx <= 34.0 and fy > -42.0:
                continue
            jx = fx + rng.uniform(-4.0, 4.0)
            jy = fy + rng.uniform(-4.0, 4.0)
            pool.spawn(rng.choice(forest_mix), jx, jy, -0.14, yaw_deg=rng.uniform(0, 360), scale=rng.uniform(0.95, 1.45))

    # Accent silver birches & pines flanking the distant M1 motorway straight toward Minsk (x=+100..+260)
    for fx in range(105, 265, 24):
        for fy in (-26, 26):
            pool.spawn(rng.choice(forest_mix), fx + rng.uniform(-3, 3), fy + rng.uniform(-2, 2), -0.12,
                       yaw_deg=rng.uniform(0, 360), scale=rng.uniform(0.95, 1.35))

    # AUTHENTIC ACTIVE BORDER QUEUE: TIR Semi-Trucks, International Coaches, Vans & Passenger Cars!
    # Lane y=-15.0 (TIR Eastbound -> Belarus, yaw=-90)
    pool.spawn_tir_semi(-2.5, -15.0, 0.02, yaw_deg=-90.0)     # Under canopy inspection!
    pool.spawn_tir_semi(-26.5, -15.0, 0.02, yaw_deg=-90.0)    # Queued right behind!
    pool.spawn("box_truck_26t_lod2.glb", -48.0, -15.0, 0.02, yaw_deg=-90.0)
    pool.spawn_tir_semi(52.0, -15.0, 0.02, yaw_deg=-90.0)     # Cleared TIR heading onto M1 toward Minsk!

    # Lane y=-9.0 (Customs / Coaches Eastbound, yaw=-90)
    pool.spawn("bus_setra_lod2.glb", 2.0, -9.0, 0.02, yaw_deg=-90.0)
    pool.spawn("minibus_sprinter_lod2.glb", -15.5, -9.0, 0.02, yaw_deg=-90.0)
    pool.spawn("t4_lod2.glb", -30.0, -9.0, 0.02, yaw_deg=-90.0)
    pool.spawn("box_truck_12t_lod2.glb", 78.0, -9.0, 0.02, yaw_deg=-90.0)

    # Lane y=-3.0 (All Passports Cars Eastbound, yaw=-90)
    pool.spawn("passat3bg_lod2.glb", 16.5, -3.0, 0.02, yaw_deg=-90.0)
    pool.spawn("e39_lod2.glb", -2.0, -3.0, 0.02, yaw_deg=-90.0)
    pool.spawn("a4_lod2.glb", -13.5, -3.0, 0.02, yaw_deg=-90.0)
    pool.spawn("golf4_lod2.glb", -23.5, -3.0, 0.02, yaw_deg=-90.0)
    pool.spawn("e38_lod2.glb", 39.0, -5.5, 0.02, yaw_deg=-90.0)

    # Westbound lanes (toward Poland, yaw=+90)
    pool.spawn("astrag_lod2.glb", 1.5, 3.0, 0.02, yaw_deg=90.0)
    pool.spawn("bora_lod2.glb", 17.0, 3.0, 0.02, yaw_deg=90.0)
    pool.spawn("a4avant_lod2.glb", 35.0, 3.0, 0.02, yaw_deg=90.0)
    pool.spawn("box_truck_12t_lod2.glb", 18.0, 9.0, 0.02, yaw_deg=90.0)
    pool.spawn_tir_semi(15.0, 15.0, 0.02, yaw_deg=90.0)       # Westbound TIR awaiting export check!
    pool.spawn("box_truck_26t_lod2.glb", 44.0, 15.0, 0.02, yaw_deg=90.0)

    # Customs TIR Parking Lot & BelToll Rest Area parked vehicles!
    pool.spawn_tir_semi(26.0, 31.0, 0.01, yaw_deg=0.0)
    pool.spawn("semi_trailer_lod2.glb", 32.0, 31.0, 0.01, yaw_deg=0.0)
    pool.spawn("box_truck_7t5_lod2.glb", 44.0, 34.0, 0.01, yaw_deg=0.0)
    pool.spawn("kastenwagen_lod2.glb", 16.0, 29.0, 0.01, yaw_deg=-90.0)
    pool.spawn("offroad_4x4_lod2.glb", 11.0, 26.5, 0.01, yaw_deg=-90.0)
    pool.spawn("a3_lod2.glb", 54.0, -30.5, 0.01, yaw_deg=-90.0)
    pool.spawn("corsab_lod2.glb", 62.0, -30.5, 0.01, yaw_deg=-90.0)

    # Hi-vis Belarusian customs inspectors on duty beside the lanes & admin hall!
    for glb, px, py, yaw in [
        ("human_worker_hivis_lod2.glb", -6.5, -12.0, -45.0),
        ("human_worker_hivis_lod2.glb", 4.5, -6.0, -130.0),
        ("human_male_jacket_lod2.glb", -2.0, 21.8, 175.0),
        ("human_worker_hivis_lod2.glb", 8.5, 12.0, 90.0),
    ]:
        pool.spawn(glb, px, py, 0.24 if abs(py) < 19 else 0.16, yaw_deg=yaw)


# ---------------------------------------------------------------------------
# Universal EEVEE 5.3.1 QHD Renderer
# ---------------------------------------------------------------------------
def render_scene(blend_path, out_path, ctx_fn, cam_pos, tgt_pos, sun_from, lens=23.0, sun_elev_deg=32.0, sun_rot_deg=138.0):
    bpy.ops.wm.open_mainfile(filepath=blend_path)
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
    sc.render.resolution_x = 2560
    sc.render.resolution_y = 1440
    sc.render.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.exposure = -1.35

    w = bpy.data.worlds.new("SkyWorld")
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.22
    sky = nt.nodes.new("ShaderNodeTexSky")
    sky.sky_type = "MULTIPLE_SCATTERING"
    sky.sun_elevation = math.radians(sun_elev_deg)
    sky.sun_rotation = math.radians(sun_rot_deg)
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    sun_d = bpy.data.lights.new("Sun", type="SUN")
    sun_d.energy = 2.2
    sun_d.angle = math.radians(1.5)
    sun_o = bpy.data.objects.new("Sun", sun_d)
    sc.collection.objects.link(sun_o)
    sun_dir = (Vector(tgt_pos) - Vector(sun_from)).normalized()
    sun_o.rotation_euler = sun_dir.to_track_quat("-Z", "Y").to_euler()

    cam_d = bpy.data.cameras.new("Cam")
    cam_d.lens = lens
    cam_d.clip_end = 2500.0
    cam_o = bpy.data.objects.new("Cam", cam_d)
    sc.collection.objects.link(cam_o)
    sc.camera = cam_o
    cam_o.location = Vector(cam_pos)
    cam_o.rotation_euler = (Vector(tgt_pos) - Vector(cam_pos)).to_track_quat("-Z", "Y").to_euler()

    sc.render.filepath = out_path
    print(f"[PREVIEW START] {out_path} ...", flush=True)
    bpy.ops.render.render(write_still=True)
    print(f"[PREVIEW] {out_path} ({os.path.getsize(out_path) // 1024} KB)", flush=True)


def main(only=None):
    # 1. Riga Vansu Bridge + House of the Blackheads + St. Peter's Church (LV)
    if only is None or "01" in only:
        render_scene(
            os.path.join(SCRIPT_DIR, "lv_riga_vansu_oldtown.blend"),
            os.path.join(PREV_BN_DIR, "01_lv_riga_vansu_oldtown.png"),
            build_riga_preview_context,
            cam_pos=(-84.0, 66.0, 27.0),
            tgt_pos=(-2.0, -28.0, 27.0),
            sun_from=(-95.0, 105.0, 100.0),
            lens=22.0,
            sun_elev_deg=31.0,
            sun_rot_deg=142.0,
        )

    # 2. Tallinn Viru Gate + Hanseatic Old Town + Town Hall Spire (EE)
    if only is None or "02" in only:
        render_scene(
            os.path.join(SCRIPT_DIR, "ee_tallinn_viru_oldtown.blend"),
            os.path.join(PREV_BN_DIR, "02_ee_tallinn_viru_oldtown.png"),
            build_tallinn_preview_context,
            cam_pos=(-28.0, -58.0, 13.5),
            tgt_pos=(2.0, 12.0, 18.0),
            sun_from=(-85.0, -90.0, 92.0),
            lens=23.0,
            sun_elev_deg=30.0,
            sun_rot_deg=134.0,
        )

    # 3. Kyiv Maidan Nezalezhnosti + 61 m Independence Monument + Khreshchatyk (UA)
    if only is None or "03" in only:
        render_scene(
            os.path.join(SCRIPT_DIR, "ua_kyiv_maidan_independence.blend"),
            os.path.join(PREV_BN_DIR, "03_ua_kyiv_maidan_independence.png"),
            build_kyiv_preview_context,
            cam_pos=(-78.0, -20.0, 15.0),
            tgt_pos=(8.0, 16.0, 25.5),
            sun_from=(-110.0, -85.0, 105.0),
            lens=21.0,
            sun_elev_deg=34.0,
            sun_rot_deg=140.0,
        )

    # 4. Rich-Environment Re-Render of Brest PL-BY M1/E30 KPP Border Checkpoint (BY)
    if only is None or "brest" in only:
        render_scene(
            os.path.join(BY_UA_DIR, "by_brest_m1_border_gateway.blend"),
            os.path.join(PREV_BY_DIR, "01_by_brest_m1_border_gateway.png"),
            build_brest_kpp_preview_context,
            cam_pos=(-48.0, -35.0, 14.0),
            tgt_pos=(14.0, 4.0, 4.8),
            sun_from=(-95.0, -68.0, 88.0),
            lens=25.0,
            sun_elev_deg=31.0,
            sun_rot_deg=138.0,
        )


if __name__ == "__main__":
    only_arg = None
    if "--" in sys.argv:
        extra = sys.argv[sys.argv.index("--") + 1:]
        if extra:
            only_arg = set(extra)
    main(only_arg)
