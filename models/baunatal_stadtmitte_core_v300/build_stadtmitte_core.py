#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
DriveSim 3.0.0 Photorealistic Baunatal Stadtmitte Core & Inner Courtyards (Innenhoefe) Builder.
Builds 6 cohesive, zero-conflict sector GLBs using:
  - Real oriented FSB/OSM building footprints & multi-wing L/U/T decompositions
  - Poly Haven CC0 PBR diffuse + normal textures (stucco, Klinker brick, clay tiles,
    dark slate, concrete, asphalt, interlocking pavers, cobblestone, granite, soil)
  - Mandatory THA-7 3D recessed German Window Kit (THA7WindowAtlasDE + SpandrelPanelDE)
  - Dedicated opaque matte ribbed-steel GarageDoorSteelDE (0.0 emissive)
  - Real German Innenhoefe: terrain-conforming paved parking courts with white stall
    markings, raised granite curbs, properly oriented backyard garage rows, walkways,
    trash enclosures (Muelltonnenboxen), bollards, benches & low hedge planters
  - -1.65 m concrete/brick foundation skirts on every building (0 floating bases!)
  - Strict hard gates: <= 3.45 MiB, 0 Draco, 0 WebP, 0 SOF2, 0 baked trees, 0 Cyrillic.

Run via:
  /home/user/.local/bin/drivesim-run blender -- blender --background -t 2 --python-exit-code 1 \
      --python build_stadtmitte_core.py -- <sector_id | all>
"""

import json
import math
import os
import random
import struct
import sys
import bpy
import bmesh
from mathutils import Vector

MODELS_ROOT = "/home/user/Documents/driving-simulator.blend/models"
BAUNATAL_V300 = os.path.join(MODELS_ROOT, "baunatal_v300")
SHARED_DIR = os.path.join(MODELS_ROOT, "shared")
for _p in (MODELS_ROOT, BAUNATAL_V300, SHARED_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import baunatal_core_fsb_utils as fsu
import tha7_window_kit as tha7

BASE_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_stadtmitte_core_v300"
TEX_DIR = os.path.join(BASE_DIR, "textures")
EXPORT_DIR = os.path.join(BASE_DIR, "exports")
DATA_JSON = os.path.join(BASE_DIR, "stadtmitte_core_data.json")
GAME_LANDMARKS_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"
os.makedirs(EXPORT_DIR, exist_ok=True)

Z_UP = Vector((0.0, 0.0, 1.0))

# UV cells for stadtmitte_signs_de.jpg (4x4 grid, OpenGL bottom-up v=0..1)
SIGN_CELLS = []
for _row_top in range(4):
    _v1 = 1.0 - _row_top * 0.25 - 0.012
    _v0 = 1.0 - (_row_top + 1) * 0.25 + 0.012
    for _col in range(4):
        _u0 = _col * 0.25 + 0.008
        _u1 = (_col + 1) * 0.25 - 0.008
        SIGN_CELLS.append((_u0, _v0, _u1, _v1))
RETAIL_SIGN_INDICES = list(range(0, 12))
PARKING_SIGN_IDX = 15


# ==============================================================================
# FAST MULTI-MATERIAL ARCH BUILDER
# ==============================================================================
class ArchBuilder:
    def __init__(self):
        self.verts = []
        self.faces = []
        self.uvs = []
        self.mats = []

    def add_quad(self, p0, p1, p2, p3, uv_list, mat_idx):
        b = len(self.verts)
        self.verts.extend([p0, p1, p2, p3])
        self.faces.append((b, b + 1, b + 2, b + 3))
        self.uvs.append(uv_list)
        self.mats.append(int(mat_idx))

    def add_tri(self, p0, p1, p2, uv_list, mat_idx):
        b = len(self.verts)
        self.verts.extend([p0, p1, p2])
        self.faces.append((b, b + 1, b + 2))
        self.uvs.append(uv_list)
        self.mats.append(int(mat_idx))

    def add_oriented_box(self, c, u, v, w, x0, x1, y0, y1, z0, z1, mat_idx, uv_scale=2.5, skip_bottom=True):
        """
        Right-handed oriented box in basis (u, v, w) with u x v = +w.
        Local coordinates: x along u, y along v, z along w.
        """
        def P(x, y, z):
            return c + u * x + v * y + w * z

        lx = abs(x1 - x0) / max(uv_scale, 0.1)
        ly = abs(y1 - y0) / max(uv_scale, 0.1)
        lz = abs(z1 - z0) / max(uv_scale, 0.1)
        # -v face (normal -v)
        self.add_quad(P(x0, y0, z0), P(x1, y0, z0), P(x1, y0, z1), P(x0, y0, z1),
                      [(0, 0), (lx, 0), (lx, lz), (0, lz)], mat_idx)
        # +v face (normal +v)
        self.add_quad(P(x1, y1, z0), P(x0, y1, z0), P(x0, y1, z1), P(x1, y1, z1),
                      [(0, 0), (lx, 0), (lx, lz), (0, lz)], mat_idx)
        # +u face (normal +u)
        self.add_quad(P(x1, y0, z0), P(x1, y1, z0), P(x1, y1, z1), P(x1, y0, z1),
                      [(0, 0), (ly, 0), (ly, lz), (0, lz)], mat_idx)
        # -u face (normal -u)
        self.add_quad(P(x0, y1, z0), P(x0, y0, z0), P(x0, y0, z1), P(x0, y1, z1),
                      [(0, 0), (ly, 0), (ly, lz), (0, lz)], mat_idx)
        # +w top face (normal +w)
        self.add_quad(P(x0, y0, z1), P(x1, y0, z1), P(x1, y1, z1), P(x0, y1, z1),
                      [(0, 0), (lx, 0), (lx, ly), (0, ly)], mat_idx)
        if not skip_bottom:
            self.add_quad(P(x0, y1, z0), P(x1, y1, z0), P(x1, y0, z0), P(x0, y0, z0),
                          [(0, 0), (lx, 0), (lx, ly), (0, ly)], mat_idx)

    def add_cyl(self, p0, p1, r0, r1, segs, mat_idx, cap_top=True):
        axis = p1 - p0
        h = axis.length
        if h < 1e-4:
            return
        w = axis / h
        ref = Vector((1.0, 0.0, 0.0)) if abs(w.x) < 0.8 else Vector((0.0, 1.0, 0.0))
        u = ref.cross(w).normalized()
        v = w.cross(u).normalized()
        ring0 = []
        ring1 = []
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            d = u * math.cos(a) + v * math.sin(a)
            ring0.append(p0 + d * r0)
            ring1.append(p1 + d * r1)
        for i in range(segs):
            j = (i + 1) % segs
            self.add_quad(ring0[i], ring0[j], ring1[j], ring1[i],
                          [(i / segs, 0.0), ((i + 1) / segs, 0.0), ((i + 1) / segs, 1.0), (i / segs, 1.0)], mat_idx)
        if cap_top and segs >= 3:
            c_top = p1
            for i in range(segs):
                j = (i + 1) % segs
                self.add_tri(c_top, ring1[i], ring1[j], [(0.5, 0.5), (1, 0), (1, 1)], mat_idx)

    def to_object(self, name, materials):
        mesh = bpy.data.meshes.new(name)
        bm = bmesh.new()
        bm_verts = [bm.verts.new(v) for v in self.verts]
        uv_layer = bm.loops.layers.uv.new("UVMap")
        for f_idx, (face_vi, f_uv, m_idx) in enumerate(zip(self.faces, self.uvs, self.mats)):
            try:
                f = bm.faces.new([bm_verts[vi] for vi in face_vi])
                f.material_index = m_idx
                f.smooth = False
                for loop, uv in zip(f.loops, f_uv):
                    loop[uv_layer].uv = uv
            except ValueError:
                pass
        bm.to_mesh(mesh)
        bm.free()
        mesh.update()
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.collection.objects.link(obj)
        for m in materials:
            obj.data.materials.append(m)
        return obj


# ==============================================================================
# POLY HAVEN CC0 PBR + THA-7 + GARAGEDOORSTEELDE MATERIAL PALETTE
# ==============================================================================
def _load_img(path, colorspace="sRGB"):
    img = bpy.data.images.load(path, check_existing=True)
    img.colorspace_settings.name = colorspace
    try:
        img.pack()
    except Exception:
        pass
    return img


def make_pbr_mat(name, diff_fn, nor_fn=None, normal_str=0.65, rough=0.82, metallic=0.0, spec=0.28):
    mat = bpy.data.materials.new(name)
    mat.use_backface_culling = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    diff_p = os.path.join(TEX_DIR, diff_fn)
    td = nt.nodes.new("ShaderNodeTexImage")
    td.image = _load_img(diff_p, "sRGB")
    nt.links.new(td.outputs["Color"], bsdf.inputs["Base Color"])

    if nor_fn:
        nor_p = os.path.join(TEX_DIR, nor_fn)
        if os.path.exists(nor_p):
            tn = nt.nodes.new("ShaderNodeTexImage")
            tn.image = _load_img(nor_p, "Non-Color")
            nm = nt.nodes.new("ShaderNodeNormalMap")
            nm.inputs["Strength"].default_value = normal_str
            nt.links.new(tn.outputs["Color"], nm.inputs["Color"])
            nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])

    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec
    return mat


def make_solid_mat(name, rgb, rough=0.60, metallic=0.0, spec=0.35):
    mat = bpy.data.materials.new(name)
    mat.use_backface_culling = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (rgb[0], rgb[1], rgb[2], 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec
    return mat


def build_material_palette():
    """Creates the shared DriveSim 3.0.0 Poly Haven PBR + THA-7 + opaque garage material palette."""
    mats = []
    M = {}

    def add(key, mat):
        M[key] = len(mats)
        mats.append(mat)

    # 1. Mandatory THA-7 photorealistic window atlas & opaque dark spandrel (0 emissive!)
    add("tha7_win", tha7.make_tha7_window_material(name="THA7WindowAtlasDE", roughness=0.22, spec=0.64))
    add("spandrel", tha7.make_spandrel_material(name="SpandrelPanelDE", color=(0.055, 0.062, 0.072), roughness=0.52, metallic=0.10))

    # 2. Dedicated opaque matte ribbed-steel garage door (strictly 0.0 emissive!)
    add("garage_door", make_pbr_mat("GarageDoorSteelDE", "garage_door_steel_de.jpg", None, rough=0.48, metallic=0.14, spec=0.38))

    # 3. Poly Haven CC0 Stucco Facade Palette (5 Hessian tones sharing 1 crisp stucco normal map!)
    add("stucco_cream",      make_pbr_mat("StuccoCreamPH",      "ph_stucco_cream.jpg",      "ph_stucco_nor.jpg", normal_str=0.55, rough=0.84, spec=0.22))
    add("stucco_white",      make_pbr_mat("StuccoWhitePH",      "ph_stucco_white.jpg",      "ph_stucco_nor.jpg", normal_str=0.55, rough=0.84, spec=0.22))
    add("stucco_ochre",      make_pbr_mat("StuccoOchrePH",      "ph_stucco_ochre.jpg",      "ph_stucco_nor.jpg", normal_str=0.58, rough=0.85, spec=0.20))
    add("stucco_grey",       make_pbr_mat("StuccoGreyPH",       "ph_stucco_grey.jpg",       "ph_stucco_nor.jpg", normal_str=0.58, rough=0.84, spec=0.22))
    add("stucco_terracotta", make_pbr_mat("StuccoTerracottaPH", "ph_stucco_terracotta.jpg", "ph_stucco_nor.jpg", normal_str=0.58, rough=0.85, spec=0.20))

    # 4. Poly Haven Klinker Brick, Roofs, Concrete, Courtyards
    add("brick",      make_pbr_mat("KlinkerBrickPH",  "ph_brick_diff.jpg",      "ph_brick_nor.jpg",      normal_str=0.80, rough=0.82, spec=0.24))
    add("clay_roof",  make_pbr_mat("ClayRoofTilesPH", "ph_clay_roof_diff.jpg",  "ph_clay_roof_nor.jpg",  normal_str=0.88, rough=0.76, spec=0.28))
    add("slate_roof", make_pbr_mat("SlateRoofPH",     "ph_slate_roof_diff.jpg", "ph_slate_roof_nor.jpg", normal_str=0.85, rough=0.68, spec=0.34))
    add("concrete",   make_pbr_mat("ConcreteWallPH",  "ph_concrete_diff.jpg",   "ph_concrete_nor.jpg",   normal_str=0.62, rough=0.86, spec=0.20))
    add("asphalt",    make_pbr_mat("CourtyardAsphPH", "ph_asphalt_diff.jpg",    "ph_asphalt_nor.jpg",    normal_str=0.72, rough=0.86, spec=0.20))
    add("paver",      make_pbr_mat("CourtyardPavePH", "ph_paver_diff.jpg",      "ph_paver_nor.jpg",      normal_str=0.72, rough=0.84, spec=0.20))
    add("cobble",     make_pbr_mat("MarktCobblePH",   "ph_cobble_diff.jpg",     "ph_cobble_nor.jpg",     normal_str=0.78, rough=0.84, spec=0.22))
    add("granite",    make_pbr_mat("GraniteCurbPH",   "ph_granite_diff.jpg",    None,                    rough=0.78, spec=0.24))
    add("dirt",       make_pbr_mat("PlanterSoilPH",   "ph_dirt_diff.jpg",       None,                    rough=0.94, spec=0.08))

    # 5. German Retail & Civic Signage Atlas
    add("signs",      make_pbr_mat("StadtmitteSignsDE", "stadtmitte_signs_de.jpg", None, rough=0.42, spec=0.38))

    # 6. Crisp Architectural Trim, Shopfront Glazing, Paint Markings, Planter Hedges (ZERO emissive!)
    add("anthracite", make_solid_mat("AnthraciteTrimDE",  (0.11, 0.12, 0.13), rough=0.46, metallic=0.22, spec=0.42))
    add("galv",       make_solid_mat("GalvanizedMetalDE", (0.56, 0.58, 0.60), rough=0.38, metallic=0.68, spec=0.55))
    add("white_pvc",  make_solid_mat("WhitePVCFrameDE",   (0.86, 0.87, 0.85), rough=0.44, metallic=0.02, spec=0.40))
    add("shop_glass", make_solid_mat("ShopfrontGlassDE",  (0.08, 0.13, 0.18), rough=0.14, metallic=0.12, spec=0.84))
    add("shop_back",  make_solid_mat("ShopInteriorWarm",  (0.32, 0.27, 0.21), rough=0.85, metallic=0.0,  spec=0.15))
    add("white_mark", make_solid_mat("WhiteStallMarkDE",  (0.90, 0.90, 0.88), rough=0.72, metallic=0.0,  spec=0.20))
    add("wood_slat",  make_solid_mat("TimberEnclosureDE", (0.30, 0.20, 0.12), rough=0.80, metallic=0.0,  spec=0.16))
    add("hedge_low",  make_solid_mat("TrimmedHedgeLowDE", (0.075, 0.155, 0.058), rough=0.92, metallic=0.0, spec=0.08))
    add("bin_blue",   make_solid_mat("WasteBinLidBlue",   (0.10, 0.28, 0.58), rough=0.52, metallic=0.0,  spec=0.30))
    add("bin_yellow", make_solid_mat("WasteBinLidYellow", (0.76, 0.60, 0.10), rough=0.52, metallic=0.0,  spec=0.30))

    return mats, M


# ==============================================================================
# LEAN-OR-FULL 3D RECESSED THA-7 WINDOW WRAPPER (GUARANTEED SHARP + BUDGET-SAFE)
# ==============================================================================
def add_facade_windows(
    ab,
    face_origin,
    u_dir,
    face_len,
    z_start,
    n_floors,
    floor_h,
    M,
    seed,
    kind="residential",
    has_balcony_floor=False,
    balcony_mat=None,
    has_stairwell=False,
    dense_mode=False,
):
    """
    Populates a facade with genuine 3D recessed THA-7 windows (THA7WindowAtlasDE) +
    projecting aluminum sills + optional stairwell shaft (SpandrelPanelDE) & balconies.
    u_dir must satisfy u_dir x Z_up = +outward_normal!
    """
    if face_len < 3.4 or n_floors < 1:
        return
    u_vec = Vector((u_dir.x, u_dir.y, 0.0)).normalized()
    n_out = u_vec.cross(Z_UP).normalized()

    # Crisp German window pitch (scaled cleanly for dense 70-128 building sectors to stay <= 3.45 MiB!)
    if dense_mode >= 2:
        pitch = 3.95
        max_cols = 5
    elif dense_mode == 1:
        pitch = 3.45
        max_cols = 6
    else:
        pitch = 2.85
        max_cols = 9
    margin = 0.85
    usable = face_len - 2.0 * margin
    if usable < 1.1:
        return
    n_cols = min(max_cols, max(1, int(round(usable / pitch))))
    col_step = usable / n_cols
    win_w = min(1.85 if dense_mode else 1.58, max(1.10, col_step * 0.56))
    win_h = min(1.42, max(1.12, floor_h * 0.50))

    stair_col = (n_cols // 2) if (has_stairwell and n_cols >= 3 and n_floors >= 3) else -1

    for fl in range(n_floors):
        zf0 = z_start + fl * floor_h + 0.88
        zf1 = zf0 + win_h
        for col in range(n_cols):
            xc = margin + (col + 0.5) * col_step
            x0 = xc - win_w * 0.5
            x1 = xc + win_w * 0.5

            if col == stair_col:
                if fl == 0:
                    d_w = min(1.45, col_step * 0.58)
                    dx0, dx1 = xc - d_w * 0.5, xc + d_w * 0.5
                    p_dl = face_origin + u_vec * dx0 + Z_UP * (z_start + 0.02) + n_out * 0.03
                    p_dr = face_origin + u_vec * dx1 + Z_UP * (z_start + 0.02) + n_out * 0.03
                    ab.add_quad(p_dl, p_dr, p_dr + Z_UP * 2.18, p_dl + Z_UP * 2.18,
                                [(0, 0), (1, 0), (1, 1), (0, 1)], M["spandrel"])
                    c_c = face_origin + u_vec * xc + Z_UP * (z_start + 2.38) + n_out * 0.58
                    ab.add_oriented_box(c_c, u_vec, n_out, Z_UP,
                                        -d_w * 0.72, d_w * 0.72, -0.60, 0.58, -0.09, 0.09,
                                        M["anthracite"], uv_scale=2.0, skip_bottom=False)
                else:
                    # Upper stairwell floor: opaque SpandrelPanelDE lower (38%) + THA-7 glazed upper (62%)!
                    z_sb = z_start + fl * floor_h + 0.06
                    z_st = z_start + (fl + 1) * floor_h - 0.14
                    if dense_mode >= 1:
                        z_sp = z_sb + 0.38 * (z_st - z_sb)
                        dg = 0.025
                        def pt_s(x, z, d_out):
                            return face_origin + u_vec * x + Z_UP * z + n_out * d_out
                        ab.add_quad(pt_s(x0, z_sb, dg), pt_s(x1, z_sb, dg), pt_s(x1, z_sp, dg), pt_s(x0, z_sp, dg),
                                    [(0, 0), (1, 0), (1, 1), (0, 1)], M["spandrel"])
                        v_key = tha7.pick_tha7_variant(seed, fl, col, win_w, z_st - z_sp, kind="stairwell")
                        u0, v0, u1, v1 = tha7.THA7_CELL_UVS[v_key]
                        ab.add_quad(pt_s(x0, z_sp, dg), pt_s(x1, z_sp, dg), pt_s(x1, z_st, dg), pt_s(x0, z_st, dg),
                                    [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], M["tha7_win"])
                        ab.add_quad(pt_s(x0, z_sp - 0.025, dg + 0.015), pt_s(x1, z_sp - 0.025, dg + 0.015),
                                    pt_s(x1, z_sp + 0.025, dg + 0.015), pt_s(x0, z_sp + 0.025, dg + 0.015),
                                    [(0, 0), (1, 0), (1, 1), (0, 1)], M["anthracite"])
                    else:
                        tha7.add_tha7_recessed_window(
                            ab,
                            origin=face_origin,
                            u_dir=u_vec,
                            x0=x0,
                            x1=x1,
                            z0=z_sb,
                            z1=z_st,
                            win_mat=M["tha7_win"],
                            reveal_mat=M["white_pvc"],
                            sill_mat=M["galv"],
                            seed=seed + fl * 17 + col,
                            floor_idx=fl,
                            col_idx=col,
                            kind="stairwell",
                            depth=0.14,
                            has_sill=False,
                            mode="surface",
                            spandrel_mat=M["spandrel"],
                            frame_mat=M["anthracite"],
                            n_bays_x=1,
                            n_bays_z=1,
                        )
                continue

            is_bal = (
                has_balcony_floor
                and fl >= 1
                and n_cols >= 3
                and ((col == 1) or (col == n_cols - 2 and dense_mode < 2))
            )
            if is_bal:
                zb0 = z_start + fl * floor_h + 0.12
                zb1 = zb0 + min(2.12, floor_h - 0.55)
                if dense_mode >= 1:
                    u0, v0, u1, v1 = tha7.THA7_CELL_UVS["win_balcony"]
                    p0 = face_origin + u_vec * x0 + Z_UP * zb0 + n_out * 0.025
                    p1 = face_origin + u_vec * x1 + Z_UP * zb0 + n_out * 0.025
                    ab.add_quad(p0, p1, p1 + Z_UP * (zb1 - zb0), p0 + Z_UP * (zb1 - zb0),
                                [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], M["tha7_win"])
                else:
                    tha7.add_tha7_recessed_window(
                        ab,
                        origin=face_origin,
                        u_dir=u_vec,
                        x0=x0,
                        x1=x1,
                        z0=zb0,
                        z1=zb1,
                        win_mat=M["tha7_win"],
                        reveal_mat=M["white_pvc"],
                        sill_mat=None,
                        variant="win_balcony",
                        seed=seed + fl * 31 + col,
                        floor_idx=fl,
                        col_idx=col,
                        kind="balcony",
                        depth=0.15,
                        has_sill=False,
                        mode="surface",
                        frame_mat=M["white_pvc"],
                        n_bays_x=1,
                        n_bays_z=1,
                    )
                bw = min(col_step * 0.86, 2.85)
                bd = 1.22
                bc = face_origin + u_vec * xc + Z_UP * (z_start + fl * floor_h) + n_out * (bd * 0.5)
                bmat = balcony_mat if balcony_mat is not None else M["stucco_white"]
                ab.add_oriented_box(bc, u_vec, n_out, Z_UP, -bw * 0.5, bw * 0.5, -bd * 0.5 - 0.08, bd * 0.5,
                                    -0.15, 0.04, M["concrete"], uv_scale=2.0, skip_bottom=False)
                ab.add_oriented_box(bc, u_vec, n_out, Z_UP, -bw * 0.5, bw * 0.5, bd * 0.5 - 0.10, bd * 0.5,
                                    0.04, 0.96, bmat, uv_scale=2.2)
                if dense_mode < 2:
                    ab.add_oriented_box(bc, u_vec, n_out, Z_UP, -bw * 0.5, -bw * 0.5 + 0.10, -bd * 0.5, bd * 0.5,
                                        0.04, 0.96, bmat, uv_scale=2.2)
                    ab.add_oriented_box(bc, u_vec, n_out, Z_UP, bw * 0.5 - 0.10, bw * 0.5, -bd * 0.5, bd * 0.5,
                                        0.04, 0.96, bmat, uv_scale=2.2)
                ab.add_oriented_box(bc, u_vec, n_out, Z_UP, -bw * 0.5 - 0.02, bw * 0.5 + 0.02, bd * 0.5 - 0.12, bd * 0.5 + 0.02,
                                    0.96, 1.04, M["anthracite"], uv_scale=2.0)
            else:
                if dense_mode >= 2:
                    # Ultra-clean 3-quad 3D shadow-reveal THA-7 window (12 verts/window for 128-building sectors!)
                    v_key = tha7.pick_tha7_variant(seed, fl, col, win_w, win_h, kind=kind)
                    u0, v0, u1, v1 = tha7.THA7_CELL_UVS[v_key]
                    dg = 0.025
                    dp = 0.095
                    def pt_w(x, z, d_out):
                        return face_origin + u_vec * x + Z_UP * z + n_out * d_out
                    ab.add_quad(pt_w(x0, zf0, dg), pt_w(x1, zf0, dg), pt_w(x1, zf1, dg), pt_w(x0, zf1, dg),
                                [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], M["tha7_win"])
                    # Top lintel shadow reveal
                    ab.add_quad(pt_w(x0, zf1, dp), pt_w(x0, zf1, dg), pt_w(x1, zf1, dg), pt_w(x1, zf1, dp),
                                [(0, 0), (0, 0.2), (1, 0.2), (1, 0)], M["anthracite"])
                    # Projecting sloped aluminum Fensterbank sill
                    ab.add_quad(pt_w(x0 - 0.04, zf0, dg), pt_w(x1 + 0.04, zf0, dg),
                                pt_w(x1 + 0.04, zf0 - 0.025, dp + 0.045), pt_w(x0 - 0.04, zf0 - 0.025, dp + 0.045),
                                [(0, 0), (1, 0), (1, 1), (0, 1)], M["galv"])
                elif dense_mode == 1:
                    # Crisp 6-quad 3D recessed THA-7 window (24 verts/window for 60-90 building sectors!)
                    v_key = tha7.pick_tha7_variant(seed, fl, col, win_w, win_h, kind=kind)
                    u0, v0, u1, v1 = tha7.THA7_CELL_UVS[v_key]
                    dg = 0.025
                    dp = 0.085
                    def pt_w(x, z, d_out):
                        return face_origin + u_vec * x + Z_UP * z + n_out * d_out
                    ab.add_quad(pt_w(x0, zf0, dg), pt_w(x1, zf0, dg), pt_w(x1, zf1, dg), pt_w(x0, zf1, dg),
                                [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], M["tha7_win"])
                    ab.add_quad(pt_w(x0, zf1, dp), pt_w(x0, zf1, dg), pt_w(x1, zf1, dg), pt_w(x1, zf1, dp),
                                [(0, 0), (0, 0.2), (1, 0.2), (1, 0)], M["white_pvc"])
                    ab.add_quad(pt_w(x0, zf0, dp), pt_w(x0, zf0, dg), pt_w(x0, zf1, dg), pt_w(x0, zf1, dp),
                                [(0, 0), (0.2, 0), (0.2, 1), (0, 1)], M["white_pvc"])
                    ab.add_quad(pt_w(x1, zf0, dg), pt_w(x1, zf0, dp), pt_w(x1, zf1, dp), pt_w(x1, zf1, dg),
                                [(0, 0), (0.2, 0), (0.2, 1), (0, 1)], M["white_pvc"])
                    ab.add_quad(pt_w(x0 - 0.04, zf0, dg), pt_w(x1 + 0.04, zf0, dg),
                                pt_w(x1 + 0.04, zf0 - 0.015, dp + 0.045), pt_w(x0 - 0.04, zf0 - 0.015, dp + 0.045),
                                [(0, 0), (1, 0), (1, 1), (0, 1)], M["galv"])
                    ab.add_quad(pt_w(x0 - 0.04, zf0 - 0.055, dp + 0.045), pt_w(x1 + 0.04, zf0 - 0.055, dp + 0.045),
                                pt_w(x1 + 0.04, zf0 - 0.015, dp + 0.045), pt_w(x0 - 0.04, zf0 - 0.015, dp + 0.045),
                                [(0, 0), (1, 0), (1, 1), (0, 1)], M["galv"])
                else:
                    tha7.add_tha7_recessed_window(
                        ab,
                        origin=face_origin,
                        u_dir=u_vec,
                        x0=x0,
                        x1=x1,
                        z0=zf0,
                        z1=zf1,
                        win_mat=M["tha7_win"],
                        reveal_mat=M["white_pvc"],
                        sill_mat=M["galv"],
                        seed=seed + fl * 23 + col,
                        floor_idx=fl,
                        col_idx=col,
                        kind=kind,
                        depth=0.15,
                        has_sill=True,
                        mode="surface",
                        frame_mat=M["white_pvc"],
                        n_bays_x=1,
                        n_bays_z=1,
                    )


# ==============================================================================
# STEPPED RETAIL PLINTH + SHOPFRONTS + SIGNAGE FASCIA + CANOPY (MARKTPLATZ!)
# ==============================================================================
def add_retail_shopfront_facade(ab, face_origin, u_dir, face_len, z_base, retail_h, M, rng):
    """Adds recessed glazed retail shopfronts, dark mullions, projecting canopy & German fascia sign."""
    if face_len < 4.5:
        return
    u_vec = Vector((u_dir.x, u_dir.y, 0.0)).normalized()
    n_out = u_vec.cross(Z_UP).normalized()

    # Recessed dark shopfront glazing band spanning ground floor (0.25 .. retail_h - 0.85)
    z_g0 = z_base + 0.28
    z_g1 = z_base + retail_h - 0.88
    x0 = 0.65
    x1 = face_len - 0.65
    # Warm subtle interior display backing (matte, 0 emissive) + dark reflective glass in front
    p_b0 = face_origin + u_vec * x0 + Z_UP * z_g0 + n_out * 0.02
    p_b1 = face_origin + u_vec * x1 + Z_UP * z_g0 + n_out * 0.02
    ab.add_quad(p_b0, p_b1, p_b1 + Z_UP * (z_g1 - z_g0), p_b0 + Z_UP * (z_g1 - z_g0),
                [(0, 0), (1, 0), (1, 1), (0, 1)], M["shop_glass"])

    # Vertical anthracite shopfront mullions every ~2.6 m
    n_bays = max(2, int(round((x1 - x0) / 2.6)))
    bay_w = (x1 - x0) / n_bays
    for bi in range(n_bays + 1):
        xm = x0 + bi * bay_w
        mc = face_origin + u_vec * xm + Z_UP * (0.5 * (z_g0 + z_g1)) + n_out * 0.05
        ab.add_oriented_box(mc, u_vec, n_out, Z_UP, -0.06, 0.06, -0.05, 0.07,
                            -0.5 * (z_g1 - z_g0), 0.5 * (z_g1 - z_g0), M["anthracite"], uv_scale=2.0)

    # Recessed fascia signboard band above shopfront (z_g1 + 0.12 .. z_g1 + 0.78)
    n_signs = min(3, max(1, int(face_len / 9.0)))
    sw = min(3.4, (x1 - x0) / n_signs - 0.9)
    sh = 0.72
    z_s0 = z_g1 + 0.10
    z_s1 = z_s0 + sh
    for si in range(n_signs):
        s_xc = x0 + (si + 0.5) * ((x1 - x0) / n_signs)
        s_idx = rng.choice(RETAIL_SIGN_INDICES)
        su0, sv0, su1, sv1 = SIGN_CELLS[s_idx]
        sc_box = face_origin + u_vec * s_xc + Z_UP * (0.5 * (z_s0 + z_s1)) + n_out * 0.07
        ab.add_oriented_box(sc_box, u_vec, n_out, Z_UP, -sw * 0.5 - 0.05, sw * 0.5 + 0.05, -0.07, 0.06,
                            -sh * 0.5 - 0.04, sh * 0.5 + 0.04, M["anthracite"], uv_scale=2.0)
        sp0 = face_origin + u_vec * (s_xc - sw * 0.5) + Z_UP * z_s0 + n_out * 0.14
        sp1 = face_origin + u_vec * (s_xc + sw * 0.5) + Z_UP * z_s0 + n_out * 0.14
        ab.add_quad(sp0, sp1, sp1 + Z_UP * sh, sp0 + Z_UP * sh,
                    [(su0, sv0), (su1, sv0), (su1, sv1), (su0, sv1)], M["signs"])

    # Projecting architectural steel/anthracite retail canopy (+1.25 m overhang)
    can_c = face_origin + u_vec * (0.5 * face_len) + Z_UP * (z_base + retail_h - 0.08) + n_out * 0.62
    ab.add_oriented_box(can_c, u_vec, n_out, Z_UP, -face_len * 0.48, face_len * 0.48, -0.62, 0.64,
                        -0.11, 0.09, M["anthracite"], uv_scale=3.0, skip_bottom=False)


# ==============================================================================
# PITCHED GABLE / HIP ROOF + 3D DORMERS (WITH THA-7 WINDOWS!) + CHIMNEYS
# ==============================================================================
def add_pitched_roof_with_dormers(
    ab,
    center,
    u_b,
    n_b,
    L,
    W,
    z_eave,
    roof_mat,
    wall_mat,
    M,
    rng,
    seed,
    hip=False,
    add_dormers=True,
    dense_mode=False,
):
    """
    Adds a realistic German pitched gable or hip roof with eaves overhang,
    galvanized gutter fascia, 3D box dormers (Gauben) with THA-7 windows, and Klinker chimney.
    """
    ov_l = 0.36
    ov_w = 0.42
    hl = L * 0.5 + ov_l
    hw = W * 0.5 + ov_w
    pitch_deg = rng.uniform(30.0, 38.0) if W <= 13.5 else rng.uniform(24.0, 30.0)
    ridge_h = min(4.6, max(1.9, (W * 0.5) * math.tan(math.radians(pitch_deg))))
    z_ridge = z_eave + ridge_h

    def P(x, y, z):
        return center + u_b * x + n_b * y + Z_UP * z

    slope_len = math.hypot(hw, ridge_h)
    uv_s = slope_len / 2.2
    uv_l = (2.0 * hl) / 2.2

    if hip and L > W + 1.5:
        rl = max(0.6, hl - hw * 0.72)
        # -n_b slope trapezoid (normal facing -n_b & +Z)
        ab.add_quad(P(-hl, -hw, z_eave), P(hl, -hw, z_eave), P(rl, 0.0, z_ridge), P(-rl, 0.0, z_ridge),
                    [(0, 0), (uv_l, 0), (uv_l * 0.8, uv_s), (uv_l * 0.2, uv_s)], roof_mat)
        # +n_b slope trapezoid
        ab.add_quad(P(hl, hw, z_eave), P(-hl, hw, z_eave), P(-rl, 0.0, z_ridge), P(rl, 0.0, z_ridge),
                    [(0, 0), (uv_l, 0), (uv_l * 0.8, uv_s), (uv_l * 0.2, uv_s)], roof_mat)
        # +u_b hip triangle
        ab.add_tri(P(hl, -hw, z_eave), P(hl, hw, z_eave), P(rl, 0.0, z_ridge),
                   [(0, 0), (uv_s, 0), (uv_s * 0.5, uv_s)], roof_mat)
        # -u_b hip triangle
        ab.add_tri(P(-hl, hw, z_eave), P(-hl, -hw, z_eave), P(-rl, 0.0, z_ridge),
                   [(0, 0), (uv_s, 0), (uv_s * 0.5, uv_s)], roof_mat)
        ridge_len_half = rl
    else:
        # Classic Hessian gable roof (Satteldach)
        # -n_b roof slope (facing -n_b / +Z)
        ab.add_quad(P(-hl, -hw, z_eave), P(hl, -hw, z_eave), P(hl, 0.0, z_ridge), P(-hl, 0.0, z_ridge),
                    [(0, 0), (uv_l, 0), (uv_l, uv_s), (0, uv_s)], roof_mat)
        # +n_b roof slope (facing +n_b / +Z)
        ab.add_quad(P(hl, hw, z_eave), P(-hl, hw, z_eave), P(-hl, 0.0, z_ridge), P(hl, 0.0, z_ridge),
                    [(0, 0), (uv_l, 0), (uv_l, uv_s), (0, uv_s)], roof_mat)
        # Gable end triangles flush with building walls (+/- L/2)
        gw_u = W / 2.5
        gh_u = ridge_h / 2.5
        ab.add_tri(P(L * 0.5, -W * 0.5, z_eave), P(L * 0.5, W * 0.5, z_eave), P(L * 0.5, 0.0, z_ridge),
                   [(0, 0), (gw_u, 0), (gw_u * 0.5, gh_u)], wall_mat)
        ab.add_tri(P(-L * 0.5, W * 0.5, z_eave), P(-L * 0.5, -W * 0.5, z_eave), P(-L * 0.5, 0.0, z_ridge),
                   [(0, 0), (gw_u, 0), (gw_u * 0.5, gh_u)], wall_mat)
        ridge_len_half = hl

    # Eaves soffit strips & galvanized gutters along +/- hw
    ab.add_oriented_box(center, u_b, n_b, Z_UP, -hl, hl, -hw - 0.06, -hw + 0.06, z_eave - 0.14, z_eave + 0.02, M["galv"], uv_scale=2.0)
    ab.add_oriented_box(center, u_b, n_b, Z_UP, -hl, hl, hw - 0.06, hw + 0.06, z_eave - 0.14, z_eave + 0.02, M["galv"], uv_scale=2.0)
    # Ridge cap beam
    ab.add_oriented_box(center, u_b, n_b, Z_UP, -ridge_len_half, ridge_len_half, -0.14, 0.14, z_ridge - 0.06, z_ridge + 0.12, roof_mat, uv_scale=2.0)

    # Klinker brick chimney with concrete cap
    ch_x = rng.uniform(-0.32 * L, 0.32 * L)
    ch_y = rng.choice([-1.0, 1.0]) * min(1.4, W * 0.16)
    ab.add_oriented_box(center, u_b, n_b, Z_UP, ch_x - 0.42, ch_x + 0.42, ch_y - 0.42, ch_y + 0.42,
                        z_eave + ridge_h * 0.35, z_ridge + 0.95, M["brick"], uv_scale=1.6)
    ab.add_oriented_box(center, u_b, n_b, Z_UP, ch_x - 0.50, ch_x + 0.50, ch_y - 0.50, ch_y + 0.50,
                        z_ridge + 0.95, z_ridge + 1.08, M["concrete"], uv_scale=1.6)

    # 3D Roof Dormers (Gauben) with THA-7 windows on longer pitched roofs!
    if add_dormers and L >= 9.5 and ridge_h >= 2.25:
        n_dorm = min(3 if not dense_mode else 2, max(1, int(L / 7.5)))
        dw = 1.85
        dh = min(1.55, ridge_h * 0.56)
        z_d0 = z_eave + 0.35
        for side_s in (-1.0, 1.0):
            # Dormer face sits around y = side_s * (W * 0.34)
            dy_f = side_s * (W * 0.34)
            dy_b = side_s * (W * 0.06)
            y_lo, y_hi = min(dy_f, dy_b), max(dy_f, dy_b)
            for di in range(n_dorm):
                dx = -L * 0.34 + (di + 0.5) * (L * 0.68 / n_dorm)
                # Dormer cheek box + overhanging slate/anthracite cap
                ab.add_oriented_box(center, u_b, n_b, Z_UP, dx - dw * 0.5, dx + dw * 0.5, y_lo, y_hi,
                                    z_d0, z_d0 + dh, M["stucco_grey"], uv_scale=2.0)
                ab.add_oriented_box(center, u_b, n_b, Z_UP, dx - dw * 0.5 - 0.14, dx + dw * 0.5 + 0.14,
                                    y_lo - 0.14, y_hi + 0.14, z_d0 + dh, z_d0 + dh + 0.14, M["anthracite"], uv_scale=2.0)
                # THA-7 dormer window on front face!
                d_u = -u_b if side_s > 0 else u_b
                d_orig = center + u_b * dx + n_b * dy_f + Z_UP * z_d0
                # Map single crisp THA-7 pane onto dormer front
                v_key = tha7.pick_tha7_variant(seed + 77, 5, di + (0 if side_s < 0 else 5), 1.25, 1.05, kind="residential")
                tu0, tv0, tu1, tv1 = tha7.THA7_CELL_UVS[v_key]
                n_do = d_u.cross(Z_UP).normalized()
                ww = dw * 0.68
                wh = dh * 0.68
                p0 = d_orig - d_u * (ww * 0.5) + Z_UP * (dh * 0.16) + n_do * 0.03
                p1 = d_orig + d_u * (ww * 0.5) + Z_UP * (dh * 0.16) + n_do * 0.03
                ab.add_quad(p0, p1, p1 + Z_UP * wh, p0 + Z_UP * wh,
                            [(tu0, tv0), (tu1, tv0), (tu1, tv1), (tu0, tv1)], M["tha7_win"])


# ==============================================================================
# COMPLETE MULTI-WING BUILDING BUILDER
# ==============================================================================
def build_building(ab, ts, bldg, M, zone_style, b_idx, dense_mode=False):
    rng = random.Random(int(abs(bldg["cx"] * 73 + bldg["cz"] * 131 + b_idx * 17)) & 0xFFFFFF)
    role = bldg["role"]
    stucco_pool = [M["stucco_cream"], M["stucco_white"], M["stucco_ochre"], M["stucco_grey"], M["stucco_terracotta"]]
    # Cohesive palette per building
    wall_mat = rng.choice(stucco_pool)
    if role == "mixed_use_retail":
        plinth_mat = M["brick"] if rng.random() < 0.60 else M["granite"]
        roof_mat = M["clay_roof"] if rng.random() < 0.55 else M["slate_roof"]
    elif role == "apartment_block":
        plinth_mat = M["brick"] if rng.random() < 0.35 else M["concrete"]
        roof_mat = M["slate_roof"] if rng.random() < 0.55 else M["clay_roof"]
    else:
        plinth_mat = M["concrete"] if rng.random() < 0.65 else M["brick"]
        roof_mat = M["clay_roof"] if rng.random() < 0.65 else M["slate_roof"]

    balcony_mat = M["stucco_white"] if wall_mat != M["stucco_white"] else M["stucco_grey"]

    for wi, w in enumerate(bldg["wings"]):
        cx, cz = float(w["cx"]), float(w["cz"])
        L, W, H = float(w["L"]), float(w["W"]), float(w["h"])
        yaw = float(w["yaw"])
        ca, sa = math.cos(yaw), math.sin(yaw)

        # Right-handed Blender basis: u_b x n_b = +Z_up
        u_b = Vector((ca, -sa, 0.0))
        n_b = Vector((sa, ca, 0.0))

        # Sample terrain across all 4 corners + center -> ZERO FLOATING ON SLOPES!
        sample_pts = [(cx, cz)]
        for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            wx = cx + sx * (L * 0.5) * ca - sz * (W * 0.5) * sa
            wz = cz + sx * (L * 0.5) * sa + sz * (W * 0.5) * ca
            sample_pts.append((wx, wz))
        hs = [ts.surface_y(px, pz) for px, pz in sample_pts]
        y_min = min(hs)
        y_max = max(hs)
        y_med = sorted(hs)[len(hs) // 2]

        c_loc = Vector((cx - ts.anc_wx, -(cz - ts.anc_wz), 0.0))
        z_skirt = (y_min - ts.anc_y) - 1.65  # Deep -1.65 m foundation skirt!
        # Ground reference sits near upper-median so downhill retail plinth isn't overly tall yet uphill never buries sills
        z_ground = (0.35 * y_med + 0.65 * y_max) - ts.anc_y

        # --- OUTBUILDING / DETACHED GARAGE ROW ---
        if role == "outbuilding_garage":
            gh = max(2.65, min(3.4, H))
            ab.add_oriented_box(c_loc, u_b, n_b, Z_UP, -L * 0.5, L * 0.5, -W * 0.5, W * 0.5,
                                z_skirt, z_ground + gh, M["concrete"], uv_scale=2.6)
            ab.add_oriented_box(c_loc, u_b, n_b, Z_UP, -L * 0.5 - 0.10, L * 0.5 + 0.10, -W * 0.5 - 0.10, W * 0.5 + 0.10,
                                z_ground + gh, z_ground + gh + 0.22, M["galv"], uv_scale=2.0)
            # Opaque matte GarageDoorSteelDE doors along long front facade (-n_b)
            n_bays = max(1, int(L // 2.85))
            bay_p = L / n_bays
            dw = min(2.42, bay_p - 0.42)
            dh = min(2.12, gh - 0.45)
            f_orig = c_loc - u_b * (L * 0.5) - n_b * (W * 0.5) + Z_UP * z_ground
            for bi in range(n_bays):
                xc = (bi + 0.5) * bay_p
                p0 = f_orig + u_b * (xc - dw * 0.5) + Z_UP * 0.06 - n_b * 0.03
                p1 = f_orig + u_b * (xc + dw * 0.5) + Z_UP * 0.06 - n_b * 0.03
                ab.add_quad(p0, p1, p1 + Z_UP * dh, p0 + Z_UP * dh,
                            [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], M["garage_door"])
            continue

        # --- DETERMINE FLOOR COUNT & ROOF STYLE ---
        use_flat_roof = (role == "apartment_block" and (H >= 13.5 or (W >= 15.0 and rng.random() < 0.65)))
        if role == "mixed_use_retail":
            retail_h = 3.75
            rem_h = max(3.0, H - retail_h - (0.0 if use_flat_roof else 2.2))
            n_upper = max(1, min(5, int(round(rem_h / 2.95))))
            floor_h = 2.95
            z_plinth_top = z_ground + retail_h
            z_eave = z_plinth_top + n_upper * floor_h + 0.35
            # Stepped retail plinth (0.12 m proud) extending cleanly down to -1.65 m skirt
            ab.add_oriented_box(c_loc, u_b, n_b, Z_UP, -L * 0.5 - 0.10, L * 0.5 + 0.10, -W * 0.5 - 0.10, W * 0.5 + 0.10,
                                z_skirt, z_plinth_top, plinth_mat, uv_scale=2.2)
            # Cornice belt above retail plinth
            ab.add_oriented_box(c_loc, u_b, n_b, Z_UP, -L * 0.5 - 0.18, L * 0.5 + 0.18, -W * 0.5 - 0.18, W * 0.5 + 0.18,
                                z_plinth_top - 0.18, z_plinth_top + 0.12, M["granite"], uv_scale=2.2)
            # Upper stepped stucco volume
            ab.add_oriented_box(c_loc, u_b, n_b, Z_UP, -L * 0.5, L * 0.5, -W * 0.5, W * 0.5,
                                z_plinth_top, z_eave, wall_mat, uv_scale=3.0)

            # Glazed shopfronts + canopies + German retail signs on primary long facades
            for f_orig, f_u, f_len in [
                (c_loc - u_b * (L * 0.5 + 0.10) - n_b * (W * 0.5 + 0.10), u_b, L + 0.20),
                (c_loc + u_b * (L * 0.5 + 0.10) + n_b * (W * 0.5 + 0.10), -u_b, L + 0.20),
            ]:
                add_retail_shopfront_facade(ab, f_orig, f_u, f_len, z_ground, retail_h, M, rng)

            # Upper THA-7 windows + balconies on all 4 facades
            faces_4 = [
                (c_loc - u_b * (L * 0.5) - n_b * (W * 0.5), u_b, L, True),
                (c_loc + u_b * (L * 0.5) + n_b * (W * 0.5), -u_b, L, True),
                (c_loc + u_b * (L * 0.5) - n_b * (W * 0.5), n_b, W, False),
                (c_loc - u_b * (L * 0.5) + n_b * (W * 0.5), -n_b, W, False),
            ]
            for fi, (fo, fu, flen, is_long) in enumerate(faces_4):
                add_facade_windows(
                    ab, fo, fu, flen, z_plinth_top + 0.15, n_upper, floor_h, M,
                    seed=b_idx * 97 + wi * 19 + fi * 7,
                    kind="office" if fi == 0 else "residential",
                    has_balcony_floor=(is_long and fi == 1 and n_upper >= 2),
                    balcony_mat=balcony_mat,
                    has_stairwell=False,
                    dense_mode=dense_mode,
                )
        else:
            # Residential pitched or multi-story apartment block
            floor_h = 2.88 if role == "apartment_block" else 2.75
            roof_allow = 0.4 if use_flat_roof else min(3.2, W * 0.28)
            n_floors = max(1, min(6 if role == "apartment_block" else 3, int(round(max(2.8, H - roof_allow) / floor_h))))
            z_plinth_top = z_ground + 0.58
            z_eave = z_plinth_top + n_floors * floor_h + 0.25

            # Solid foundation skirt + raised plinth (-1.65 m .. +0.58 m)
            ab.add_oriented_box(c_loc, u_b, n_b, Z_UP, -L * 0.5 - 0.06, L * 0.5 + 0.06, -W * 0.5 - 0.06, W * 0.5 + 0.06,
                                z_skirt, z_plinth_top, plinth_mat, uv_scale=2.2)
            # Main Poly Haven stucco body
            ab.add_oriented_box(c_loc, u_b, n_b, Z_UP, -L * 0.5, L * 0.5, -W * 0.5, W * 0.5,
                                z_plinth_top, z_eave, wall_mat, uv_scale=3.0)

            # Subtle architectural floor stringcourse belt on taller apartment blocks
            if role == "apartment_block" and n_floors >= 3:
                for fl_b in range(1, n_floors):
                    zb = z_plinth_top + fl_b * floor_h
                    ab.add_oriented_box(c_loc, u_b, n_b, Z_UP, -L * 0.5 - 0.05, L * 0.5 + 0.05, -W * 0.5 - 0.05, W * 0.5 + 0.05,
                                        zb - 0.08, zb + 0.08, M["granite"], uv_scale=3.0)

            faces_4 = [
                (c_loc - u_b * (L * 0.5) - n_b * (W * 0.5), u_b, L, True),
                (c_loc + u_b * (L * 0.5) + n_b * (W * 0.5), -u_b, L, True),
                (c_loc + u_b * (L * 0.5) - n_b * (W * 0.5), n_b, W, False),
                (c_loc - u_b * (L * 0.5) + n_b * (W * 0.5), -n_b, W, False),
            ]
            for fi, (fo, fu, flen, is_long) in enumerate(faces_4):
                add_facade_windows(
                    ab, fo, fu, flen, z_plinth_top + 0.05, n_floors, floor_h, M,
                    seed=b_idx * 101 + wi * 23 + fi * 11,
                    kind="residential",
                    has_balcony_floor=(is_long and fi == 1 and n_floors >= 2 and L >= 11.0),
                    balcony_mat=balcony_mat,
                    has_stairwell=(is_long and fi == 0 and role == "apartment_block" and L >= 12.0),
                    dense_mode=dense_mode,
                )

        # --- ROOF ---
        if use_flat_roof:
            # Gravel/concrete flat roof deck + raised anthracite parapet coping + rooftop mechanical penthouse
            ab.add_oriented_box(c_loc, u_b, n_b, Z_UP, -L * 0.5 - 0.10, L * 0.5 + 0.10, -W * 0.5 - 0.10, W * 0.5 + 0.10,
                                z_eave, z_eave + 0.42, M["anthracite"], uv_scale=2.5)
            ab.add_oriented_box(c_loc, u_b, n_b, Z_UP, -L * 0.5 + 0.25, L * 0.5 - 0.25, -W * 0.5 + 0.25, W * 0.5 - 0.25,
                                z_eave + 0.12, z_eave + 0.28, M["concrete"], uv_scale=4.0)
            if L >= 16.0 and W >= 9.0:
                ab.add_oriented_box(c_loc, u_b, n_b, Z_UP, -2.6, 2.6, -1.9, 1.9,
                                    z_eave + 0.25, z_eave + 2.15, M["stucco_grey"], uv_scale=2.5)
                ab.add_oriented_box(c_loc, u_b, n_b, Z_UP, -2.75, 2.75, -2.05, 2.05,
                                    z_eave + 2.15, z_eave + 2.35, M["anthracite"], uv_scale=2.5)
        else:
            add_pitched_roof_with_dormers(
                ab, c_loc, u_b, n_b, L, W, z_eave, roof_mat, wall_mat, M, rng,
                seed=b_idx * 53 + wi * 13,
                hip=(role == "mixed_use_retail" or (W >= 11.5 and rng.random() < 0.35)),
                add_dormers=(not dense_mode or L >= 13.0),
                dense_mode=dense_mode,
            )


# ==============================================================================
# REAL GERMAN INNER COURTYARDS (INNENHOEFE): PAVING, STALLS, GARAGES, PLANTERS!
# ==============================================================================
def add_terrain_slab(ab, ts, x0, z0, x1, z1, top_mat, curb_mat=None, z_lift=0.13, skirt_d=0.52, uv_tile=3.0, step=4.0):
    """Terrain-conforming courtyard surface slab with solid granite curb skirt (zero floating edges!)."""
    nx = max(1, int(math.ceil((x1 - x0) / step)))
    nz = max(1, int(math.ceil((z1 - z0) / step)))
    xs = [x0 + (x1 - x0) * i / nx for i in range(nx + 1)]
    zs = [z0 + (z1 - z0) * j / nz for j in range(nz + 1)]

    grid = []
    for j in range(nz + 1):
        row = []
        for i in range(nx + 1):
            wx, wz = xs[i], zs[j]
            wy = ts.surface_y(wx, wz) + z_lift
            row.append(Vector((wx - ts.anc_wx, -(wz - ts.anc_wz), wy - ts.anc_y)))
        grid.append(row)

    for j in range(nz):
        for i in range(nx):
            # Note: world +Z is Blender -Y, so CCW looking down from +Z is (i,j+1)->(i+1,j+1)->(i+1,j)->(i,j)!
            p00 = grid[j + 1][i]
            p10 = grid[j + 1][i + 1]
            p11 = grid[j][i + 1]
            p01 = grid[j][i]
            u0, u1 = (xs[i] - x0) / uv_tile, (xs[i + 1] - x0) / uv_tile
            v0, v1 = (zs[j + 1] - z0) / uv_tile, (zs[j] - z0) / uv_tile
            ab.add_quad(p00, p10, p11, p01, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], top_mat)

    if curb_mat is not None:
        # Solid border curb skirts descending -skirt_d below surface on all 4 edges
        dz = Vector((0.0, 0.0, skirt_d))
        # South edge (j = nz, facing -Y Blender)
        for i in range(nx):
            a, b = grid[nz][i], grid[nz][i + 1]
            ab.add_quad(a - dz, b - dz, b, a, [(0, 0), (1, 0), (1, 1), (0, 1)], curb_mat)
        # North edge (j = 0, facing +Y Blender)
        for i in range(nx):
            a, b = grid[0][i + 1], grid[0][i]
            ab.add_quad(a - dz, b - dz, b, a, [(0, 0), (1, 0), (1, 1), (0, 1)], curb_mat)
        # East edge (i = nx, facing +X Blender)
        for j in range(nz):
            a, b = grid[j + 1][nx], grid[j][nx]
            ab.add_quad(a - dz, b - dz, b, a, [(0, 0), (1, 0), (1, 1), (0, 1)], curb_mat)
        # West edge (i = 0, facing -X Blender)
        for j in range(nz):
            a, b = grid[j][0], grid[j + 1][0]
            ab.add_quad(a - dz, b - dz, b, a, [(0, 0), (1, 0), (1, 1), (0, 1)], curb_mat)


def add_courtyard_garage_row(ab, ts, cx, cz, n_bays, facing_dir, M):
    """
    Adds a realistic stepped-grade German backyard garage row (3..6 bays) with opaque matte
    ribbed-steel GarageDoorSteelDE doors facing STRICTLY along `facing_dir` (+X, -X, +Z, -Z)
    into the paved courtyard maneuvering drive! Each bay conforms to exact local drive elevation
    so ZERO garage doors ever hover above a sloping courtyard!
    """
    bay_w = 2.85
    L = n_bays * bay_w
    D = 5.4
    H = 2.68

    if facing_dir == "+Z":
        u_b, n_b = Vector((1.0, 0.0, 0.0)), Vector((0.0, 1.0, 0.0))
    elif facing_dir == "-Z":
        u_b, n_b = Vector((-1.0, 0.0, 0.0)), Vector((0.0, -1.0, 0.0))
    elif facing_dir == "+X":
        u_b, n_b = Vector((0.0, 1.0, 0.0)), Vector((-1.0, 0.0, 0.0))
    else:
        u_b, n_b = Vector((0.0, -1.0, 0.0)), Vector((1.0, 0.0, 0.0))

    c_loc = Vector((cx - ts.anc_wx, -(cz - ts.anc_wz), 0.0))
    dw = 2.42
    dh = 2.12

    # Build each bay individually stepped to exact front-apron asphalt elevation!
    for bi in range(n_bays):
        xc = -L * 0.5 + (bi + 0.5) * bay_w
        bay_c = c_loc + u_b * xc
        # Sample asphalt directly at the door threshold (-n_b * (D*0.5 + 0.35)) AND rear corners
        p_front = bay_c - n_b * (D * 0.5 + 0.35)
        p_back = bay_c + n_b * (D * 0.5)
        y_front = ts.surface_y(p_front.x + ts.anc_wx, -p_front.y + ts.anc_wz) + 0.13
        y_back = ts.surface_y(p_back.x + ts.anc_wx, -p_back.y + ts.anc_wz) + 0.13
        z_door_base = y_front - ts.anc_y
        z_bot = (min(y_front, y_back) - ts.anc_y) - 1.35
        z_roof = max(y_front, y_back) - ts.anc_y + H

        # Stucco/concrete bay shell (slightly overlapped along u by 0.02 m for watertight step seams)
        ab.add_oriented_box(bay_c, u_b, n_b, Z_UP, -bay_w * 0.5 - 0.02, bay_w * 0.5 + 0.02, -D * 0.5, D * 0.5,
                            z_bot, z_roof, M["stucco_grey"], uv_scale=2.5)
        # Galvanized roof fascia trim + gravel top deck
        ab.add_oriented_box(bay_c, u_b, n_b, Z_UP, -bay_w * 0.5 - 0.06, bay_w * 0.5 + 0.06, -D * 0.5 - 0.16, D * 0.5 + 0.08,
                            z_roof, z_roof + 0.20, M["galv"], uv_scale=2.2)
        ab.add_oriented_box(bay_c, u_b, n_b, Z_UP, -bay_w * 0.5 + 0.08, bay_w * 0.5 - 0.08, -D * 0.5 + 0.12, D * 0.5 - 0.12,
                            z_roof + 0.16, z_roof + 0.24, M["concrete"], uv_scale=3.0)

        # Recessed dark steel door surround + opaque matte GarageDoorSteelDE seated flush at z_door_base!
        f_orig = bay_c - n_b * (D * 0.5) + Z_UP * z_door_base
        fc = f_orig + Z_UP * (dh * 0.5 + 0.02) - n_b * 0.02
        ab.add_oriented_box(fc, u_b, n_b, Z_UP, -dw * 0.5 - 0.07, dw * 0.5 + 0.07, -0.04, 0.04,
                            -dh * 0.5 - 0.02, dh * 0.5 + 0.07, M["anthracite"], uv_scale=2.0)
        p0 = f_orig - u_b * (dw * 0.5) + Z_UP * 0.02 - n_b * 0.07
        p1 = f_orig + u_b * (dw * 0.5) + Z_UP * 0.02 - n_b * 0.07
        ab.add_quad(p0, p1, p1 + Z_UP * dh, p0 + Z_UP * dh,
                    [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], M["garage_door"])


def add_trash_enclosure(ab, ts, wx, wz, M):
    """Adds a neat German concrete + timber-slat Muelltonnenbox with 3 color-coded wheelie bin lids."""
    wy = ts.surface_y(wx, wz) + 0.13
    c = Vector((wx - ts.anc_wx, -(wz - ts.anc_wz), wy - ts.anc_y))
    ux, uy = Vector((1.0, 0.0, 0.0)), Vector((0.0, 1.0, 0.0))
    ab.add_oriented_box(c, ux, uy, Z_UP, -1.45, 1.45, -0.80, 0.80, -0.45, 0.08, M["concrete"], uv_scale=2.0)
    ab.add_oriented_box(c, ux, uy, Z_UP, -1.42, 1.42, 0.68, 0.78, 0.08, 1.28, M["wood_slat"], uv_scale=1.5)
    ab.add_oriented_box(c, ux, uy, Z_UP, -1.42, -1.32, -0.76, 0.76, 0.08, 1.28, M["wood_slat"], uv_scale=1.5)
    ab.add_oriented_box(c, ux, uy, Z_UP, 1.32, 1.42, -0.76, 0.76, 0.08, 1.28, M["wood_slat"], uv_scale=1.5)
    for ox, lid_m in ((-0.82, M["anthracite"]), (0.0, M["bin_blue"]), (0.82, M["bin_yellow"])):
        ab.add_oriented_box(c, ux, uy, Z_UP, ox - 0.28, ox + 0.28, -0.34, 0.34, 0.08, 0.96, M["anthracite"], uv_scale=1.0)
        ab.add_oriented_box(c, ux, uy, Z_UP, ox - 0.30, ox + 0.30, -0.36, 0.36, 0.96, 1.06, lid_m, uv_scale=1.0)


def add_raised_planter_hedge(ab, ts, wx, wz, pl_w, pl_d, M):
    """Adds a low granite raised planter box + coping rim + soil + stepped natural dark boxwood hedge (0 trees!)."""
    wy = ts.surface_y(wx, wz) + 0.13
    c = Vector((wx - ts.anc_wx, -(wz - ts.anc_wz), wy - ts.anc_y))
    ux, uy = Vector((1.0, 0.0, 0.0)), Vector((0.0, 1.0, 0.0))
    hw, hd = pl_w * 0.5, pl_d * 0.5
    # Granite stone planter body + clean concrete coping lip
    ab.add_oriented_box(c, ux, uy, Z_UP, -hw, hw, -hd, hd, -0.45, 0.34, M["granite"], uv_scale=1.8)
    ab.add_oriented_box(c, ux, uy, Z_UP, -hw - 0.04, hw + 0.04, -hd - 0.04, hd + 0.04, 0.34, 0.40, M["concrete"], uv_scale=2.0)
    ab.add_oriented_box(c, ux, uy, Z_UP, -hw + 0.14, hw - 0.14, -hd + 0.14, hd - 0.14, 0.36, 0.42, M["dirt"], uv_scale=1.6)
    # Two-tier sculpted dark boxwood shrub bed (beveled crown profile, never a crude neon brick!)
    ab.add_oriented_box(c, ux, uy, Z_UP, -hw + 0.22, hw - 0.22, -hd + 0.22, hd - 0.22, 0.40, 0.74, M["hedge_low"], uv_scale=1.4)
    ab.add_oriented_box(c, ux, uy, Z_UP, -hw + 0.34, hw - 0.34, -hd + 0.30, hd - 0.30, 0.74, 0.88, M["hedge_low"], uv_scale=1.4)


def add_bollard(ab, ts, wx, wz, M):
    wy = ts.surface_y(wx, wz) + 0.13
    p = Vector((wx - ts.anc_wx, -(wz - ts.anc_wz), wy - ts.anc_y))
    ab.add_cyl(p - Vector((0, 0, 0.20)), p + Vector((0, 0, 0.84)), 0.075, 0.068, 6, M["anthracite"])
    ab.add_cyl(p + Vector((0, 0, 0.66)), p + Vector((0, 0, 0.76)), 0.074, 0.074, 6, M["white_mark"], cap_top=False)


def add_parking_stripes(ab, ts, x0, z0, x1, z1, along_x, M, pitch=2.55):
    """Paints crisp white 2.55m German parking bay dividers cleanly +0.025 m above courtyard asphalt (2-seg for slopes!)."""
    lw = 0.055
    lift = 0.155
    if along_x:
        n_stalls = max(2, int((x1 - x0) // pitch))
        zm = 0.5 * (z0 + z1)
        for i in range(n_stalls + 1):
            lx = x0 + i * pitch
            if lx > x1 + 0.1:
                break
            for za, zb in ((z0, zm), (zm, z1)):
                ya = ts.surface_y(lx, za) + lift
                yb = ts.surface_y(lx, zb) + lift
                p0 = Vector((lx - lw - ts.anc_wx, -(zb - ts.anc_wz), yb - ts.anc_y))
                p1 = Vector((lx + lw - ts.anc_wx, -(zb - ts.anc_wz), yb - ts.anc_y))
                p2 = Vector((lx + lw - ts.anc_wx, -(za - ts.anc_wz), ya - ts.anc_y))
                p3 = Vector((lx - lw - ts.anc_wx, -(za - ts.anc_wz), ya - ts.anc_y))
                ab.add_quad(p0, p1, p2, p3, [(0, 0), (1, 0), (1, 1), (0, 1)], M["white_mark"])
    else:
        n_stalls = max(2, int((z1 - z0) // pitch))
        xm = 0.5 * (x0 + x1)
        for i in range(n_stalls + 1):
            lz = z0 + i * pitch
            if lz > z1 + 0.1:
                break
            for xa, xb in ((x0, xm), (xm, x1)):
                ya = ts.surface_y(xa, lz) + lift
                yb = ts.surface_y(xb, lz) + lift
                p0 = Vector((xa - ts.anc_wx, -(lz + lw - ts.anc_wz), ya - ts.anc_y))
                p1 = Vector((xb - ts.anc_wx, -(lz + lw - ts.anc_wz), yb - ts.anc_y))
                p2 = Vector((xb - ts.anc_wx, -(lz - lw - ts.anc_wz), yb - ts.anc_y))
                p3 = Vector((xa - ts.anc_wx, -(lz - lw - ts.anc_wz), ya - ts.anc_y))
                ab.add_quad(p0, p1, p2, p3, [(0, 0), (1, 0), (1, 1), (0, 1)], M["white_mark"])


def build_courtyard(ab, ts, ct, M, c_idx):
    """Builds a full, authentic German Innenhof (never a bare grass slab!)."""
    x0, x1 = float(ct["x0"]), float(ct["x1"])
    z0, z1 = float(ct["z0"]), float(ct["z1"])
    W_x = x1 - x0
    D_z = z1 - z0
    ctype = ct["type"]
    cx, cz = 0.5 * (x0 + x1), 0.5 * (z0 + z1)

    if ctype == "parking_and_garages":
        add_terrain_slab(ab, ts, x0, z0, x1, z1, M["asphalt"], curb_mat=M["granite"], z_lift=0.13, uv_tile=3.6, step=4.0)
        if W_x >= D_z:
            n_bays = max(3, min(6, int((W_x - 3.6) // 2.85)))
            add_courtyard_garage_row(ab, ts, cx - 0.8, z0 + 2.95, n_bays, "+Z", M)
            add_terrain_slab(ab, ts, x0 + 0.4, z1 - 1.65, x1 - 0.4, z1 - 0.15, M["paver"], curb_mat=M["granite"], z_lift=0.17, skirt_d=0.18, uv_tile=2.2, step=4.0)
            if D_z >= 15.5:
                add_parking_stripes(ab, ts, x0 + 1.8, z1 - 6.3, x1 - 3.8, z1 - 1.85, along_x=True, M=M)
            add_trash_enclosure(ab, ts, x1 - 1.8, z0 + 2.2, M)
            add_raised_planter_hedge(ab, ts, x0 + 2.2, z1 - 0.9, 3.2, 1.1, M)
            add_bollard(ab, ts, x0 + 0.6, z1 - 1.75, M)
            add_bollard(ab, ts, x1 - 0.6, z1 - 1.75, M)
        else:
            n_bays = max(3, min(6, int((D_z - 3.6) // 2.85)))
            add_courtyard_garage_row(ab, ts, x0 + 2.95, cz - 0.6, n_bays, "+X", M)
            add_terrain_slab(ab, ts, x1 - 1.65, z0 + 0.4, x1 - 0.15, z1 - 0.4, M["paver"], curb_mat=M["granite"], z_lift=0.17, skirt_d=0.18, uv_tile=2.2, step=4.0)
            if W_x >= 15.5:
                add_parking_stripes(ab, ts, x1 - 6.3, z0 + 1.8, x1 - 1.85, z1 - 3.8, along_x=False, M=M)
            add_trash_enclosure(ab, ts, x0 + 2.2, z1 - 1.8, M)
            add_raised_planter_hedge(ab, ts, x1 - 0.9, z0 + 2.2, 1.1, 3.2, M)
            add_bollard(ab, ts, x1 - 1.75, z0 + 0.6, M)
            add_bollard(ab, ts, x1 - 1.75, z1 - 0.6, M)

    elif ctype in ("civic_delivery_parking", "parking_court"):
        top_m = M["cobble"] if ctype == "civic_delivery_parking" else M["asphalt"]
        add_terrain_slab(ab, ts, x0, z0, x1, z1, top_m, curb_mat=M["granite"], z_lift=0.13, uv_tile=3.2, step=4.0)
        if W_x >= D_z:
            add_terrain_slab(ab, ts, x0 + 0.3, z0 + 0.2, x1 - 0.3, z0 + 1.85, M["paver"], curb_mat=M["granite"], z_lift=0.17, skirt_d=0.18, uv_tile=2.2, step=4.0)
            add_parking_stripes(ab, ts, x0 + 1.4, z1 - 4.9, x1 - 3.4, z1 - 0.45, along_x=True, M=M)
            add_trash_enclosure(ab, ts, x1 - 1.8, z1 - 1.4, M)
            add_raised_planter_hedge(ab, ts, x0 + 2.2, z0 + 1.0, 3.0, 1.1, M)
            for bx in (x0 + 0.6, cx, x1 - 0.6):
                add_bollard(ab, ts, bx, z0 + 2.0, M)
        else:
            add_terrain_slab(ab, ts, x0 + 0.2, z0 + 0.3, x0 + 1.85, z1 - 0.3, M["paver"], curb_mat=M["granite"], z_lift=0.17, skirt_d=0.18, uv_tile=2.2, step=4.0)
            add_parking_stripes(ab, ts, x1 - 4.9, z0 + 1.4, x1 - 0.45, z1 - 3.4, along_x=False, M=M)
            add_trash_enclosure(ab, ts, x1 - 1.6, z1 - 1.8, M)
            add_raised_planter_hedge(ab, ts, x0 + 1.0, z0 + 2.2, 1.1, 3.0, M)
            for bz in (z0 + 0.6, cz, z1 - 0.6):
                add_bollard(ab, ts, x0 + 2.0, bz, M)

        wy_s = ts.surface_y(x0 + 0.85, z1 - 0.85) + 0.13
        sp = Vector((x0 + 0.85 - ts.anc_wx, -(z1 - 0.85 - ts.anc_wz), wy_s - ts.anc_y))
        ab.add_cyl(sp - Vector((0, 0, 0.25)), sp + Vector((0, 0, 2.35)), 0.038, 0.038, 6, M["galv"])
        su0, sv0, su1, sv1 = SIGN_CELLS[PARKING_SIGN_IDX]
        ab.add_quad(sp + Vector((-0.34, -0.04, 1.85)), sp + Vector((0.34, -0.04, 1.85)),
                    sp + Vector((0.34, -0.04, 2.30)), sp + Vector((-0.34, -0.04, 2.30)),
                    [(su0, sv0), (su1, sv0), (su1, sv1), (su0, sv1)], M["signs"])
        ab.add_quad(sp + Vector((0.34, 0.04, 1.85)), sp + Vector((-0.34, 0.04, 1.85)),
                    sp + Vector((-0.34, 0.04, 2.30)), sp + Vector((0.34, 0.04, 2.30)),
                    [(su0, sv0), (su1, sv0), (su1, sv1), (su0, sv1)], M["signs"])

    else:
        top_m = M["cobble"] if "civic" in ctype else M["paver"]
        add_terrain_slab(ab, ts, x0, z0, x1, z1, top_m, curb_mat=M["granite"], z_lift=0.14, uv_tile=2.5, step=4.0)
        add_raised_planter_hedge(ab, ts, cx - min(2.6, W_x * 0.24), cz, min(2.8, W_x * 0.28), min(1.4, D_z * 0.24), M)
        add_raised_planter_hedge(ab, ts, cx + min(2.6, W_x * 0.24), cz, min(2.8, W_x * 0.28), min(1.4, D_z * 0.24), M)
        add_trash_enclosure(ab, ts, x1 - 1.8, z0 + 1.2, M)
        for bx, bz in ((x0 + 0.7, z0 + 0.7), (x1 - 0.7, z1 - 0.7), (x0 + 0.7, z1 - 0.7)):
            add_bollard(ab, ts, bx, bz, M)


# ==============================================================================
# BUILD + EXPORT + STRICT COMPACT/VALIDATE SINGLE SECTOR
# ==============================================================================
def finalize_and_validate_glb(src_path, dst_path, max_mb=3.45):
    """
    Re-encodes any non-baseline images cleanly (4:2:0 baseline JPEG, ZERO SOF2, ZERO WebP,
    ZERO Draco, ZERO PNG bloat) and verifies all DriveSim 3.0.0 hard gates!
    """
    import io
    from PIL import Image

    with open(src_path, "rb") as f:
        data = f.read()
    magic, version, _ = struct.unpack_from("<III", data, 0)
    assert magic == 0x46546C67 and version == 2, f"Invalid GLB v2: {src_path}"
    jlen, jtype = struct.unpack_from("<II", data, 12)
    assert jtype == 0x4E4F534A
    gltf = json.loads(data[20 : 20 + jlen].decode("utf-8"))

    # 1. Zero Draco & zero WebP
    for ext_k in ("extensionsUsed", "extensionsRequired"):
        for ext in gltf.get(ext_k, []):
            assert ext not in ("KHR_draco_mesh_compression", "EXT_texture_webp"), f"Forbidden ext {ext}"

    bh = 20 + jlen
    blen, btype = struct.unpack_from("<II", data, bh)
    assert btype == 0x004E4942
    bdata = data[bh + 8 : bh + 8 + blen]

    images = gltf.get("images", [])
    bvs = gltf.get("bufferViews", [])
    img_bv_map = {im["bufferView"]: idx for idx, im in enumerate(images) if "bufferView" in im}
    max_bytes = int(max_mb * 1024 * 1024)

    def repack(jpeg_q=80, max_pbr_side=512):
        new_bin = bytearray()
        new_bvs = []
        for bv_idx, bv in enumerate(bvs):
            off = bv.get("byteOffset", 0)
            ln = bv["byteLength"]
            raw = bdata[off : off + ln]
            nbv = dict(bv)
            if bv_idx in img_bv_map:
                im = images[img_bv_map[bv_idx]]
                iname = im.get("name", "")
                pil = Image.open(io.BytesIO(raw)).convert("RGB")
                # Keep THA-7 window atlas & signage at up to 1024; PBR maps at max_pbr_side
                cap = 1024 if ("tha7" in iname.lower() or "window" in iname.lower() or "sign" in iname.lower()) else max_pbr_side
                if max(pil.size) > cap:
                    pil.thumbnail((cap, cap), Image.Resampling.LANCZOS)
                buf = io.BytesIO()
                q_use = max(jpeg_q, 80) if ("tha7" in iname.lower() or "window" in iname.lower() or "sign" in iname.lower()) else jpeg_q
                pil.save(buf, format="JPEG", quality=q_use, optimize=True, progressive=False)
                raw = buf.getvalue()
                assert b"\xff\xc2" not in raw, f"Progressive SOF2 in {iname}"
                im["mimeType"] = "image/jpeg"
            while len(new_bin) % 4 != 0:
                new_bin.append(0)
            nbv["byteOffset"] = len(new_bin)
            nbv["byteLength"] = len(raw)
            new_bin.extend(raw)
            new_bvs.append(nbv)
        while len(new_bin) % 4 != 0:
            new_bin.append(0)
        gltf["bufferViews"] = new_bvs
        gltf["buffers"][0]["byteLength"] = len(new_bin)
        jbytes = json.dumps(gltf, separators=(",", ":"), ensure_ascii=True).encode("utf-8")
        while len(jbytes) % 4 != 0:
            jbytes += b" "
        return jbytes, new_bin

    # Try standard crisp settings first, then step down PBR resolution gently if needed
    chosen = None
    for jq, mside in ((82, 512), (76, 384), (72, 320), (68, 256)):
        jbytes, new_bin = repack(jq, mside)
        tot = 12 + 8 + len(jbytes) + 8 + len(new_bin)
        if tot <= max_bytes:
            chosen = (jbytes, new_bin, tot, jq, mside)
            break
    assert chosen is not None, f"GLB {dst_path} still exceeds {max_mb} MiB even at 256px PBR: {tot/(1024*1024):.2f} MiB"
    jbytes, new_bin, tot, jq, mside = chosen

    # Verify zero Cyrillic, zero SOF2, zero WebP, and 0 emissive on SpandrelPanelDE & GarageDoorSteelDE!
    jtxt = jbytes.decode("utf-8")
    assert not any("\u0400" <= ch <= "\u04ff" for ch in jtxt), f"Cyrillic detected in {dst_path}"
    for m in gltf.get("materials", []):
        mname = m.get("name", "")
        if mname in ("SpandrelPanelDE", "GarageDoorSteelDE"):
            ef = m.get("emissiveFactor", [0, 0, 0])
            assert max(ef) <= 1e-6, f"Non-zero emissive on {mname}: {ef}"

    os.makedirs(os.path.dirname(dst_path), exist_ok=True)
    tmp = dst_path + ".tmp"
    with open(tmp, "wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, tot))
        f.write(struct.pack("<II", len(jbytes), 0x4E4F534A))
        f.write(jbytes)
        f.write(struct.pack("<II", len(new_bin), 0x004E4942))
        f.write(new_bin)
    os.replace(tmp, dst_path)
    return len(data), tot, jq, mside


def build_sector(sd):
    sid = sd["id"]
    print(f"\n=== Building Sector: {sid} ({len(sd['buildings'])} bldgs, {len(sd['courtyards'])} courtyards) ===")
    bpy.ops.wm.read_factory_settings(use_empty=True)

    ax, az = float(sd["anchor"][0]), float(sd["anchor"][1])
    all_x = [ax]
    all_z = [az]
    for b in sd["buildings"]:
        all_x.extend([b["bbox"][0], b["bbox"][1]])
        all_z.extend([b["bbox"][2], b["bbox"][3]])
    for c in sd["courtyards"]:
        all_x.extend([c["x0"], c["x1"]])
        all_z.extend([c["z0"], c["z1"]])
    roi = (min(all_x) - 25.0, max(all_x) + 25.0, min(all_z) - 25.0, max(all_z) + 25.0)
    ts = fsu.FSBSurfaceSampler([tuple(t) for t in sd["tiles"]], ax, az, roi=roi, cell_size=5.0)

    mats, M = build_material_palette()
    ab = ArchBuilder()

    # 3-tier detail density keyed by total wing count so EVERY sector stays comfortably <= 3.45 MiB at high PBR res!
    n_wings = sum(len(b["wings"]) for b in sd["buildings"])
    dense_mode = 2 if n_wings >= 50 else (1 if n_wings >= 16 else 0)

    for bi, b in enumerate(sd["buildings"]):
        build_building(ab, ts, b, M, sd["zone_style"], bi, dense_mode=dense_mode)

    for ci, ct in enumerate(sd["courtyards"]):
        build_courtyard(ab, ts, ct, M, ci)

    obj = ab.to_object(sid, mats)
    n_verts = len(obj.data.vertices)
    n_polys = len(obj.data.polygons)
    print(f"  Mesh built: {n_verts:,} verts, {n_polys:,} faces (dense_mode={dense_mode})")

    blend_path = os.path.join(EXPORT_DIR, f"{sid}.blend")
    raw_glb = os.path.join(EXPORT_DIR, f"{sid}_raw.glb")
    final_glb = os.path.join(EXPORT_DIR, f"{sid}.glb")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)

    bpy.ops.export_scene.gltf(
        filepath=raw_glb,
        export_format="GLB",
        export_yup=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_image_format="JPEG",
        export_jpeg_quality=84,
        export_draco_mesh_compression_enable=False,
    )

    orig_sz, out_sz, jq, mside = finalize_and_validate_glb(raw_glb, final_glb, max_mb=3.45)
    if os.path.exists(raw_glb):
        os.remove(raw_glb)

    print(f"  EXPORTED & VERIFIED: {final_glb} ({out_sz / (1024*1024):.2f} MiB, q={jq}, pbr={mside}px)")
    return final_glb, out_sz, n_verts, n_polys


def main():
    argv = sys.argv
    target = argv[argv.index("--") + 1] if "--" in argv and len(argv) > argv.index("--") + 1 else "all"
    with open(DATA_JSON, "r", encoding="utf-8") as f:
        all_data = json.load(f)

    targets = list(all_data.keys()) if target == "all" else [target]
    summary = []
    for sid in targets:
        if sid not in all_data:
            raise KeyError(f"Unknown sector id: {sid}")
        glb_p, sz, nv, npol = build_sector(all_data[sid])
        summary.append((sid, sz, nv, npol))

    print("\n=== BUILD SUMMARY ===")
    for sid, sz, nv, npol in summary:
        print(f"  {sid:<42} {sz/(1024*1024):5.2f} MiB  verts={nv:7,d}  faces={npol:7,d}")


if __name__ == "__main__":
    main()
