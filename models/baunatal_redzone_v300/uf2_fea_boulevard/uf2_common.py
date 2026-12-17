#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Shared Ultra-Fidelity 1:1 PBR Material & 3D Architectural Builder Library for UF-2
(Friedrich-Ebert-Allee Central Boulevard, Baunatal Red-Zone).
Backends:
  - Poly Haven photogrammetric diff + nor + rough maps via ultra_pbr_kit.py
  - Shared THA7WindowAtlasDE / SpandrelPanelDE / GarageDoorSteelDE (0.0 emission)
  - Deep 3D recessed windows (18-22 cm reveals, projecting sills, mullions, Rolladen)
  - Real 3D angled Raffstore venetian blind louvers inside deep reveals
  - Roof craftsmanship: 45-60 cm overhangs, soffits, ridge caps, gutters & downspouts, chimneys
  - Alpha-MASK double-sided botanical foliage hedges & natural shrub borders
  - Post-export glTF validator ensuring alphaMode='MASK', normalTexture retention,
    <= 3.45 MiB, 0 Draco, 0 WebP, 0 SOF2, 0 Cyrillic.
Strictly 0 Cyrillic anywhere in this module.
"""

import json
import math
import os
import random
import struct
import sys
import numpy as np

import bmesh
import bpy
from mathutils import Vector

UF2_DIR = os.path.dirname(os.path.abspath(__file__))
TEX_DIR = os.path.join(UF2_DIR, "textures")
EXPORT_DIR = os.path.join(UF2_DIR, "exports")
os.makedirs(EXPORT_DIR, exist_ok=True)

REDZONE_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300"
Z3_DATA_JSON = os.path.join(REDZONE_DIR, "z3_fea_central", "z3_data.json")
SHARED_DIR = "/home/user/Documents/driving-simulator.blend/models/shared"
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
GAME_LANDMARKS_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"

for _p in (REDZONE_DIR, SHARED_DIR, V300_DIR, UF2_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import redzone_common as rc
import ultra_pbr_kit as upk
import tha7_window_kit as twk
import baunatal_core_fsb_utils as fsu
from gen_uf2_textures import UF2_SIGN_UVS

UP = Vector((0.0, 0.0, 1.0))
TILES = [(400, 399), (401, 399)]
SKIRT_DEPTH = 1.85


# ==============================================================================
# MATERIAL HELPERS (FULL POLY HAVEN PBR + CLEAN glTF EXPORT!)
# ==============================================================================
def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def solid_mat(name, rgb, roughness=0.72, metallic=0.0, spec=0.32, double_sided=False):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.use_backface_culling = not double_sided
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = float(roughness)
    bsdf.inputs["Metallic"].default_value = float(metallic)
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = float(spec)
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 0.0
    return mat


def glass_blend_mat(name, rgb=(0.72, 0.84, 0.88), alpha=0.20, roughness=0.08, metallic=0.05, spec=0.88, double_sided=True):
    """Genuine transparent architectural glass material (glTF alphaMode='BLEND')."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.use_backface_culling = not double_sided
    if hasattr(mat, "blend_method"):
        mat.blend_method = "BLEND"
    if hasattr(mat, "surface_render_method"):
        try:
            mat.surface_render_method = "BLENDED"
        except Exception:
            pass
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*rgb, float(alpha))
    bsdf.inputs["Alpha"].default_value = float(alpha)
    bsdf.inputs["Roughness"].default_value = float(roughness)
    bsdf.inputs["Metallic"].default_value = float(metallic)
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = float(spec)
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 0.0
    return mat


def pbr_mat(
    name,
    diff_file,
    nor_file=None,
    rough_file=None,
    tint=None,
    roughness=0.84,
    metallic=0.0,
    normal_strength=0.85,
    max_dim=512,
    double_sided=False,
):
    """
    Create a clean glTF-native Principled BSDF material backed by Poly Haven PBR maps.
    Tints are pre-applied in sRGB space into cached 512px baseline JPEGs so TexImage connects
    DIRECTLY to Principled BSDF Base Color (clean glTF export, 0 ShaderNodeMix issues!).
    """
    if name in bpy.data.materials:
        return bpy.data.materials[name]

    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.use_backface_culling = not double_sided
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = float(metallic)
    bsdf.inputs["Roughness"].default_value = float(roughness)
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 0.0
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    # Base color
    d_path = upk.get_pbr_texture_path(diff_file, max_dim=max_dim, quality=84, tint=tint)
    tex_d = nt.nodes.new("ShaderNodeTexImage")
    img_d = bpy.data.images.load(d_path, check_existing=True)
    img_d.colorspace_settings.name = "sRGB"
    if not img_d.packed_file:
        img_d.pack()
    tex_d.image = img_d
    nt.links.new(tex_d.outputs["Color"], bsdf.inputs["Base Color"])

    # Normal map
    if nor_file and os.path.exists(os.path.join(upk.PBR_LIB, nor_file)):
        n_path = upk.get_pbr_texture_path(nor_file, max_dim=max_dim, quality=86)
        tex_n = nt.nodes.new("ShaderNodeTexImage")
        img_n = bpy.data.images.load(n_path, check_existing=True)
        img_n.colorspace_settings.name = "Non-Color"
        if not img_n.packed_file:
            img_n.pack()
        tex_n.image = img_n
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = float(normal_strength)
        nt.links.new(tex_n.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    # Roughness map (256px max_dim keeps metallicRoughness glTF textures lean while preserving crisp 512px diff + normal!)
    if rough_file and os.path.exists(os.path.join(upk.PBR_LIB, rough_file)):
        r_dim = min(256, max_dim)
        r_path = upk.get_pbr_texture_path(rough_file, max_dim=r_dim, quality=80)
        tex_r = nt.nodes.new("ShaderNodeTexImage")
        img_r = bpy.data.images.load(r_path, check_existing=True)
        img_r.colorspace_settings.name = "Non-Color"
        if not img_r.packed_file:
            img_r.pack()
        tex_r.image = img_r
        nt.links.new(tex_r.outputs["Color"], bsdf.inputs["Roughness"])

    return mat


def local_tex_mat(
    name,
    diff_fname,
    nor_fname=None,
    rough_fname=None,
    roughness=0.80,
    metallic=0.0,
    spec=0.28,
    normal_strength=0.90,
    alpha_mask=False,
    double_sided=False,
    src_dir=None,
):
    """Material backed by custom UF-2 texture in uf2_fea_boulevard/textures/ (or custom path)."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]

    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.use_backface_culling = not double_sided
    if alpha_mask:
        if hasattr(mat, "blend_method"):
            mat.blend_method = "CLIP"
        if hasattr(mat, "alpha_threshold"):
            mat.alpha_threshold = 0.45

    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = float(roughness)
    bsdf.inputs["Metallic"].default_value = float(metallic)
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = float(spec)
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 0.0
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    base_d = src_dir if src_dir is not None else TEX_DIR
    d_path = diff_fname if os.path.isabs(diff_fname) else os.path.join(base_d, diff_fname)
    tex_d = nt.nodes.new("ShaderNodeTexImage")
    img_d = bpy.data.images.load(d_path, check_existing=True)
    img_d.colorspace_settings.name = "sRGB"
    if not img_d.packed_file:
        img_d.pack()
    tex_d.image = img_d
    nt.links.new(tex_d.outputs["Color"], bsdf.inputs["Base Color"])
    if alpha_mask:
        nt.links.new(tex_d.outputs["Alpha"], bsdf.inputs["Alpha"])

    if nor_fname:
        n_path = nor_fname if os.path.isabs(nor_fname) else os.path.join(base_d, nor_fname)
        if os.path.exists(n_path):
            tex_n = nt.nodes.new("ShaderNodeTexImage")
            img_n = bpy.data.images.load(n_path, check_existing=True)
            img_n.colorspace_settings.name = "Non-Color"
            if not img_n.packed_file:
                img_n.pack()
            tex_n.image = img_n
            nmap = nt.nodes.new("ShaderNodeNormalMap")
            nmap.inputs["Strength"].default_value = float(normal_strength)
            nt.links.new(tex_n.outputs["Color"], nmap.inputs["Color"])
            nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    if rough_fname:
        r_path = rough_fname if os.path.isabs(rough_fname) else os.path.join(base_d, rough_fname)
        if os.path.exists(r_path):
            tex_r = nt.nodes.new("ShaderNodeTexImage")
            img_r = bpy.data.images.load(r_path, check_existing=True)
            img_r.colorspace_settings.name = "Non-Color"
            if not img_r.packed_file:
                img_r.pack()
            tex_r.image = img_r
            nt.links.new(tex_r.outputs["Color"], bsdf.inputs["Roughness"])

    return mat


# ==============================================================================
# EXACT WINDING BMesh ARCHITECTURAL BUILDER
# ==============================================================================
class ArchBuilder:
    def __init__(self):
        self.bm = bmesh.new()
        self.uv = self.bm.loops.layers.uv.new("UVMap")

    def add_quad(self, p0, p1, p2, p3, uvs, mat_idx, smooth=False):
        try:
            v0 = self.bm.verts.new(p0)
            v1 = self.bm.verts.new(p1)
            v2 = self.bm.verts.new(p2)
            v3 = self.bm.verts.new(p3)
            f = self.bm.faces.new((v0, v1, v2, v3))
            f.material_index = int(mat_idx)
            f.smooth = smooth
            for lp, uv in zip(f.loops, uvs):
                lp[self.uv].uv = uv
            return f
        except ValueError:
            return None

    def add_tri(self, p0, p1, p2, uvs, mat_idx, smooth=False):
        try:
            v0 = self.bm.verts.new(p0)
            v1 = self.bm.verts.new(p1)
            v2 = self.bm.verts.new(p2)
            f = self.bm.faces.new((v0, v1, v2))
            f.material_index = int(mat_idx)
            f.smooth = smooth
            for lp, uv in zip(f.loops, uvs):
                lp[self.uv].uv = uv
            return f
        except ValueError:
            return None

    def add_obox(self, c, u, n, x0, x1, y0, y1, z0, z1, mat_idx, uv=3.0, skip_bottom=True, skip_top=False, face_mats=None):
        """Oriented box in right-handed frame (u, n, UP) where n = u x UP. Outward CCW."""
        def pt(x, y, z):
            return c + u * x + n * y + UP * z

        fm = face_mats or {}
        dx, dy, dz = abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)
        self.add_quad(
            pt(x0, y1, z0), pt(x1, y1, z0), pt(x1, y1, z1), pt(x0, y1, z1),
            [(0.0, 0.0), (dx / uv, 0.0), (dx / uv, dz / uv), (0.0, dz / uv)],
            fm.get("+n", mat_idx),
        )
        self.add_quad(
            pt(x1, y0, z0), pt(x0, y0, z0), pt(x0, y0, z1), pt(x1, y0, z1),
            [(0.0, 0.0), (dx / uv, 0.0), (dx / uv, dz / uv), (0.0, dz / uv)],
            fm.get("-n", mat_idx),
        )
        self.add_quad(
            pt(x1, y1, z0), pt(x1, y0, z0), pt(x1, y0, z1), pt(x1, y1, z1),
            [(0.0, 0.0), (dy / uv, 0.0), (dy / uv, dz / uv), (0.0, dz / uv)],
            fm.get("+u", mat_idx),
        )
        self.add_quad(
            pt(x0, y0, z0), pt(x0, y1, z0), pt(x0, y1, z1), pt(x0, y0, z1),
            [(0.0, 0.0), (dy / uv, 0.0), (dy / uv, dz / uv), (0.0, dz / uv)],
            fm.get("-u", mat_idx),
        )
        if not skip_top:
            self.add_quad(
                pt(x0, y1, z1), pt(x1, y1, z1), pt(x1, y0, z1), pt(x0, y0, z1),
                [(0.0, 0.0), (dx / uv, 0.0), (dx / uv, dy / uv), (0.0, dy / uv)],
                fm.get("+z", mat_idx),
            )
        if not skip_bottom:
            self.add_quad(
                pt(x0, y0, z0), pt(x1, y0, z0), pt(x1, y1, z0), pt(x0, y1, z0),
                [(0.0, 0.0), (dx / uv, 0.0), (dx / uv, dy / uv), (0.0, dy / uv)],
                fm.get("-z", mat_idx),
            )

    def add_cyl(self, p0, p1, r0, r1, segs, mat_idx, cap_top=True, cap_bot=False):
        axis = p1 - p0
        L = axis.length
        if L < 1e-5:
            return
        z_ax = axis / L
        ref = Vector((1.0, 0.0, 0.0)) if abs(z_ax.x) < 0.85 else Vector((0.0, 1.0, 0.0))
        x_ax = z_ax.cross(ref).normalized()
        y_ax = z_ax.cross(x_ax).normalized()
        ring0, ring1 = [], []
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            d = x_ax * math.cos(a) + y_ax * math.sin(a)
            ring0.append(p0 + d * r0)
            ring1.append(p1 + d * r1)
        for i in range(segs):
            j = (i + 1) % segs
            self.add_quad(
                ring0[i], ring0[j], ring1[j], ring1[i],
                [(i / segs, 0.0), ((i + 1) / segs, 0.0), ((i + 1) / segs, L), (i / segs, L)],
                mat_idx, smooth=(segs >= 8),
            )
        if cap_top and r1 > 1e-4:
            for i in range(1, segs - 1):
                self.add_tri(ring1[0], ring1[i], ring1[i + 1], [(0, 0), (1, 0), (1, 1)], mat_idx)
        if cap_bot and r0 > 1e-4:
            for i in range(1, segs - 1):
                self.add_tri(ring0[0], ring0[i + 1], ring0[i], [(0, 0), (1, 0), (1, 1)], mat_idx)

    def add_sign_quad(self, p0, p1, p2, p3, sign_key, mat_idx):
        u0, v0, u1, v1 = UF2_SIGN_UVS[sign_key]
        self.add_quad(p0, p1, p2, p3, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], mat_idx)

    def to_object(self, name, materials):
        mesh = bpy.data.meshes.new(name + "_Mesh")
        self.bm.to_mesh(mesh)
        self.bm.free()
        for m in materials:
            mesh.materials.append(m)
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.collection.objects.link(obj)
        return obj


# ==============================================================================
# COORDINATE & COLLISION HELPERS
# ==============================================================================
def wing_basis(yaw):
    u = Vector((math.cos(yaw), -math.sin(yaw), 0.0)).normalized()
    n = Vector((u.y, -u.x, 0.0))
    return u, n


def w2l_xy(ts, wx, wz):
    return wx - ts.anc_wx, -(wz - ts.anc_wz)


def sample_wing_z(ts, cx, cz, L, W, yaw):
    ca, sa = math.cos(yaw), math.sin(yaw)
    hl, hw = L * 0.5, W * 0.5
    zs = []
    for sx, sz in [(0, 0), (-1, -1), (1, -1), (1, 1), (-1, 1)]:
        wx = cx + sx * hl * ca - sz * hw * sa
        wz = cz + sx * hl * sa + sz * hw * ca
        zs.append(ts.surface_y(wx, wz, mode="max_ground") - ts.anc_y)
    return min(zs), max(zs), zs[0]


def make_obb_record(cid, kind, cx, cz, L, W, yaw_rad, base_y, height):
    return {
        "id": cid,
        "kind": kind,
        "cx": round(float(cx), 2),
        "cz": round(float(cz), 2),
        "length": round(float(L), 2),
        "width": round(float(W), 2),
        "yawDeg": round(math.degrees(float(yaw_rad)), 2),
        "baseY": round(float(base_y), 2),
        "height": round(float(height), 2),
    }


# ==============================================================================
# ULTRA-FIDELITY 3D ARCHITECTURAL COMPONENTS
# ==============================================================================
def add_deep_window(
    ab, orig, udir, x0, x1, z0, z1,
    win_mat, frame_mat, sill_mat, wall_mat=None,
    seed=101, floor_idx=0, col_idx=0, kind="residential",
    depth=0.20, add_mullion=True, rolladen_mat=None, shutter_frac=0.0,
    spandrel_mat=None,
):
    """
    Lean-mesh, true deep 3D German architectural window (16-20cm reveal depth!):
    Emits ONLY visible exterior/inner-reveal quads (no hidden back faces flush against wall!)
    so vertex count stays 2.4x leaner while delivering identical crisp 3D reveals, projecting
    Fensterbank sills, 3D mullions, Rollladenkasten boxes, half-lowered Rolladen slats & glass!
    """
    u_vec = Vector((udir.x, udir.y, 0.0)).normalized()
    n_out = u_vec.cross(UP).normalized()
    w = x1 - x0
    h = z1 - z0
    if w < 0.25 or h < 0.25:
        return

    d_out = min(0.22, max(0.14, depth))
    fw = 0.065

    def wp(x, y, z):
        return orig + u_vec * x + n_out * y + UP * z

    xo0, xo1 = x0 - fw, x1 + fw
    zo0, zo1 = z0 - fw, z1 + fw

    # 1. Outer reveal frame front face (4 thin border strips forming exact frame opening!)
    ab.add_quad(wp(xo0, d_out, zo0), wp(x0, d_out, zo0), wp(x0, d_out, zo1), wp(xo0, d_out, zo1), [(0, 0), (0.1, 0), (0.1, 1), (0, 1)], frame_mat)
    ab.add_quad(wp(x1, d_out, zo0), wp(xo1, d_out, zo0), wp(xo1, d_out, zo1), wp(x1, d_out, zo1), [(0, 0), (0.1, 0), (0.1, 1), (0, 1)], frame_mat)
    ab.add_quad(wp(x0, d_out, z1), wp(x1, d_out, z1), wp(x1, d_out, zo1), wp(x0, d_out, zo1), [(0, 0), (1, 0), (1, 0.1), (0, 0.1)], frame_mat)
    ab.add_quad(wp(x0, d_out, zo0), wp(x1, d_out, zo0), wp(x1, d_out, z0), wp(x0, d_out, z0), [(0, 0), (1, 0), (1, 0.1), (0, 0.1)], frame_mat)

    # Outer side returns (4 quads back to wall y=0)
    ab.add_quad(wp(xo0, 0.0, zo0), wp(xo0, d_out, zo0), wp(xo0, d_out, zo1), wp(xo0, 0.0, zo1), [(0, 0), (0.2, 0), (0.2, 1), (0, 1)], frame_mat)
    ab.add_quad(wp(xo1, d_out, zo0), wp(xo1, 0.0, zo0), wp(xo1, 0.0, zo1), wp(xo1, d_out, zo1), [(0, 0), (0.2, 0), (0.2, 1), (0, 1)], frame_mat)
    ab.add_quad(wp(xo0, d_out, zo1), wp(xo1, d_out, zo1), wp(xo1, 0.0, zo1), wp(xo0, 0.0, zo1), [(0, 0), (1, 0), (1, 0.2), (0, 0.2)], frame_mat)

    # Inner deep reveal cheeks (left, right, top lintel soffit, bottom sill board — casts deep shadows!)
    ab.add_quad(wp(x0, d_out, z0), wp(x0, 0.02, z0), wp(x0, 0.02, z1), wp(x0, d_out, z1), [(0, 0), (0.2, 0), (0.2, 1), (0, 1)], frame_mat)
    ab.add_quad(wp(x1, 0.02, z0), wp(x1, d_out, z0), wp(x1, d_out, z1), wp(x1, 0.02, z1), [(0, 0), (0.2, 0), (0.2, 1), (0, 1)], frame_mat)
    ab.add_quad(wp(x0, 0.02, z1), wp(x1, 0.02, z1), wp(x1, d_out, z1), wp(x0, d_out, z1), [(0, 0), (1, 0), (1, 0.2), (0, 0.2)], frame_mat)
    ab.add_quad(wp(x0, d_out, z0), wp(x1, d_out, z0), wp(x1, 0.02, z0), wp(x0, 0.02, z0), [(0, 0), (1, 0), (1, 0.2), (0, 0.2)], sill_mat)

    # 2. Projecting aluminum/stone Fensterbank sill (+0.075m past reveal!)
    sx0, sx1 = xo0 - 0.04, xo1 + 0.04
    sy1 = d_out + 0.075
    sz0, sz1 = zo0 - 0.045, zo0
    ab.add_quad(wp(sx0, sy1, sz0), wp(sx1, sy1, sz0), wp(sx1, sy1, sz1), wp(sx0, sy1, sz1), [(0, 0), (1, 0), (1, 0.1), (0, 0.1)], sill_mat)
    ab.add_quad(wp(sx0, sy1, sz1), wp(sx1, sy1, sz1), wp(sx1, 0.0, sz1), wp(sx0, 0.0, sz1), [(0, 0), (1, 0), (1, 0.2), (0, 0.2)], sill_mat)
    ab.add_quad(wp(sx0, 0.0, sz0), wp(sx1, 0.0, sz0), wp(sx1, sy1, sz0), wp(sx0, sy1, sz0), [(0, 0), (1, 0), (1, 0.2), (0, 0.2)], sill_mat)
    ab.add_quad(wp(sx0, 0.0, sz0), wp(sx0, sy1, sz0), wp(sx0, sy1, sz1), wp(sx0, 0.0, sz1), [(0, 0), (0.2, 0), (0.2, 0.1), (0, 0.1)], sill_mat)
    ab.add_quad(wp(sx1, sy1, sz0), wp(sx1, 0.0, sz0), wp(sx1, 0.0, sz1), wp(sx1, sy1, sz1), [(0, 0), (0.2, 0), (0.2, 0.1), (0, 0.1)], sill_mat)

    # 3. Recessed glass plane & optional half-lowered Rolladen shutter slats
    z_glass_top = z1
    if rolladen_mat is not None and shutter_frac > 0.05:
        sh_h = h * min(0.75, shutter_frac)
        z_sh0 = z1 - sh_h
        z_glass_top = z_sh0 + 0.02
        ys = d_out * 0.56
        ab.add_quad(wp(x0, ys, z_sh0), wp(x1, ys, z_sh0), wp(x1, ys, z1), wp(x0, ys, z1),
                    [(0, 0), (w / 0.8, 0), (w / 0.8, sh_h / 0.8), (0, sh_h / 0.8)], rolladen_mat)
        ab.add_quad(wp(x0, ys + 0.02, z_sh0 - 0.03), wp(x1, ys + 0.02, z_sh0 - 0.03), wp(x1, ys + 0.02, z_sh0 + 0.01), wp(x0, ys + 0.02, z_sh0 + 0.01),
                    [(0, 0), (1, 0), (1, 0.1), (0, 0.1)], sill_mat)

    if z_glass_top > z0 + 0.12:
        v_key = twk.pick_tha7_variant(seed, floor_idx, col_idx, w, h, kind=kind)
        u0, v0, u1, v1 = twk.THA7_CELL_UVS[v_key]
        ab.add_quad(wp(x0, 0.024, z0), wp(x1, 0.024, z0), wp(x1, 0.024, z_glass_top), wp(x0, 0.024, z_glass_top),
                    [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], win_mat)

    # 4. 3D central vertical mullion (front + 2 side cheeks = 3 quads)
    if add_mullion and w >= 1.15:
        mx = 0.5 * (x0 + x1)
        ym = 0.068
        ab.add_quad(wp(mx - 0.026, ym, z0), wp(mx + 0.026, ym, z0), wp(mx + 0.026, ym, z1), wp(mx - 0.026, ym, z1), [(0, 0), (0.1, 0), (0.1, 1), (0, 1)], frame_mat)
        ab.add_quad(wp(mx - 0.026, 0.02, z0), wp(mx - 0.026, ym, z0), wp(mx - 0.026, ym, z1), wp(mx - 0.026, 0.02, z1), [(0, 0), (0.1, 0), (0.1, 1), (0, 1)], frame_mat)
        ab.add_quad(wp(mx + 0.026, ym, z0), wp(mx + 0.026, 0.02, z0), wp(mx + 0.026, 0.02, z1), wp(mx + 0.026, ym, z1), [(0, 0), (0.1, 0), (0.1, 1), (0, 1)], frame_mat)

    # 5. Optional exterior Rollladenkasten box at lintel top (4 visible faces!)
    if rolladen_mat is not None:
        rx0, rx1 = x0 - fw * 0.5, x1 + fw * 0.5
        ry1 = d_out + 0.04
        rz0, rz1 = z1 + fw * 0.4, z1 + fw * 0.4 + 0.24
        ab.add_quad(wp(rx0, ry1, rz0), wp(rx1, ry1, rz0), wp(rx1, ry1, rz1), wp(rx0, ry1, rz1), [(0, 0), (1, 0), (1, 0.3), (0, 0.3)], rolladen_mat)
        ab.add_quad(wp(rx0, ry1, rz1), wp(rx1, ry1, rz1), wp(rx1, 0.0, rz1), wp(rx0, 0.0, rz1), [(0, 0), (1, 0), (1, 0.3), (0, 0.3)], rolladen_mat)
        ab.add_quad(wp(rx0, 0.0, rz0), wp(rx0, ry1, rz0), wp(rx0, ry1, rz1), wp(rx0, 0.0, rz1), [(0, 0), (0.3, 0), (0.3, 0.3), (0, 0.3)], rolladen_mat)
        ab.add_quad(wp(rx1, ry1, rz0), wp(rx1, 0.0, rz0), wp(rx1, 0.0, rz1), wp(rx1, ry1, rz1), [(0, 0), (0.3, 0), (0.3, 0.3), (0, 0.3)], rolladen_mat)


def add_deep_raffstore_window(
    ab, orig, udir, x0, x1, z0, z1,
    louver_mat, wood_frame_mat, sill_mat, dark_backing_mat,
    depth=0.22, slat_pitch=0.095, reveal_mat=None, glass_mat=None, blind_frac=1.0,
):
    """
    TRUE 3D ANGLED DEEP BURGUNDY-CRIMSON RAFFSTORE VENETIAN BLIND LOUVERS inside a deep
    recessed plaster-cheek window reveal with dark bronze/anthracite frame & varied lowering height!
    """
    u_vec = Vector((udir.x, udir.y, 0.0)).normalized()
    n_out = u_vec.cross(UP).normalized()
    w = x1 - x0
    h = z1 - z0
    if w < 0.25 or h < 0.25:
        return

    d_out = min(0.24, max(0.18, depth))
    cheek_mat = reveal_mat if reveal_mat is not None else wood_frame_mat
    fw = 0.062

    def wp(x, y, z):
        return orig + u_vec * x + n_out * y + UP * z

    bw = 0.022
    xo0, xo1 = x0 - bw, x1 + bw
    zo0, zo1 = z0 - bw, z1 + bw

    ab.add_quad(wp(xo0, d_out, zo0), wp(x0, d_out, zo0), wp(x0, d_out, zo1), wp(xo0, d_out, zo1), [(0, 0), (0.05, 0), (0.05, 0.5), (0, 0.5)], cheek_mat)
    ab.add_quad(wp(x1, d_out, zo0), wp(xo1, d_out, zo0), wp(xo1, d_out, zo1), wp(x1, d_out, zo1), [(0, 0), (0.05, 0), (0.05, 0.5), (0, 0.5)], cheek_mat)
    ab.add_quad(wp(x0, d_out, z1), wp(x1, d_out, z1), wp(x1, d_out, zo1), wp(x0, d_out, zo1), [(0, 0), (0.5, 0), (0.5, 0.05), (0, 0.05)], cheek_mat)
    ab.add_quad(wp(x0, d_out, zo0), wp(x1, d_out, zo0), wp(x1, d_out, z0), wp(x0, d_out, z0), [(0, 0), (0.5, 0), (0.5, 0.05), (0, 0.05)], sill_mat)
    ab.add_quad(wp(xo0, 0.0, zo0), wp(xo0, d_out, zo0), wp(xo0, d_out, zo1), wp(xo0, 0.0, zo1), [(0, 0), (0.1, 0), (0.1, 0.5), (0, 0.5)], cheek_mat)
    ab.add_quad(wp(xo1, d_out, zo0), wp(xo1, 0.0, zo0), wp(xo1, 0.0, zo1), wp(xo1, d_out, zo1), [(0, 0), (0.1, 0), (0.1, 0.5), (0, 0.5)], cheek_mat)
    ab.add_quad(wp(xo0, d_out, zo1), wp(xo1, d_out, zo1), wp(xo1, 0.0, zo1), wp(xo0, 0.0, zo1), [(0, 0), (0.5, 0), (0.5, 0.1), (0, 0.1)], cheek_mat)

    # Inner deep plaster reveal cheeks (left, right, top lintel soffit, bottom sill) -> 22cm deep shadow box!
    ab.add_quad(wp(x0, d_out, z0), wp(x0, 0.02, z0), wp(x0, 0.02, z1), wp(x0, d_out, z1), [(0, 0), (0.1, 0), (0.1, 0.5), (0, 0.5)], cheek_mat)
    ab.add_quad(wp(x1, 0.02, z0), wp(x1, d_out, z0), wp(x1, d_out, z1), wp(x1, 0.02, z1), [(0, 0), (0.1, 0), (0.1, 0.5), (0, 0.5)], cheek_mat)
    ab.add_quad(wp(x0, 0.02, z1), wp(x1, 0.02, z1), wp(x1, d_out, z1), wp(x0, d_out, z1), [(0, 0), (0.5, 0), (0.5, 0.1), (0, 0.1)], cheek_mat)
    ab.add_quad(wp(x0, d_out, z0), wp(x1, d_out, z0), wp(x1, 0.02, z0), wp(x0, 0.02, z0), [(0, 0), (0.5, 0), (0.5, 0.1), (0, 0.1)], sill_mat)

    # Projecting dark bronze/anthracite aluminum sill
    sx0, sx1, sy1, sz0, sz1 = xo0 - 0.02, xo1 + 0.02, d_out + 0.048, zo0 - 0.038, zo0
    ab.add_quad(wp(sx0, sy1, sz0), wp(sx1, sy1, sz0), wp(sx1, sy1, sz1), wp(sx0, sy1, sz1), [(0, 0), (1, 0), (1, 0.1), (0, 0.1)], sill_mat)
    ab.add_quad(wp(sx0, sy1, sz1), wp(sx1, sy1, sz1), wp(sx1, 0.0, sz1), wp(sx0, 0.0, sz1), [(0, 0), (1, 0), (1, 0.2), (0, 0.2)], sill_mat)
    ab.add_quad(wp(sx0, 0.0, sz0), wp(sx1, 0.0, sz0), wp(sx1, sy1, sz0), wp(sx0, sy1, sz0), [(0, 0), (1, 0), (1, 0.2), (0, 0.2)], sill_mat)

    # Deep inset dark bronze/anthracite aluminum perimeter frame at y=0.055
    yf = 0.055
    gx0, gx1 = x0 + fw, x1 - fw
    gz0, gz1 = z0 + fw, z1 - fw
    ab.add_quad(wp(x0, yf, z0), wp(gx0, yf, z0), wp(gx0, yf, z1), wp(x0, yf, z1), [(0, 0), (0.1, 0), (0.1, 1), (0, 1)], wood_frame_mat)
    ab.add_quad(wp(gx1, yf, z0), wp(x1, yf, z0), wp(x1, yf, z1), wp(gx1, yf, z1), [(0, 0), (0.1, 0), (0.1, 1), (0, 1)], wood_frame_mat)
    ab.add_quad(wp(gx0, yf, gz1), wp(gx1, yf, gz1), wp(gx1, yf, z1), wp(gx0, yf, z1), [(0, 0), (1, 0), (1, 0.1), (0, 0.1)], wood_frame_mat)
    ab.add_quad(wp(gx0, yf, z0), wp(gx1, yf, z0), wp(gx1, yf, gz0), wp(gx0, yf, gz0), [(0, 0), (1, 0), (1, 0.1), (0, 0.1)], wood_frame_mat)
    if w >= 1.25:
        mx = 0.5 * (x0 + x1)
        if w >= 2.0:
            mx = x0 + w * 0.72
        ab.add_quad(wp(mx - 0.028, yf + 0.012, gz0), wp(mx + 0.028, yf + 0.012, gz0), wp(mx + 0.028, yf + 0.012, gz1), wp(mx - 0.028, yf + 0.012, gz1), [(0, 0), (0.1, 0), (0.1, 1), (0, 1)], wood_frame_mat)

    # Dark opaque interior backing / reflective dark glass behind louvers
    ab.add_quad(wp(gx0, 0.022, gz0), wp(gx1, 0.022, gz0), wp(gx1, 0.022, gz1), wp(gx0, 0.022, gz1), [(0, 0), (1, 0), (1, 1), (0, 1)], dark_backing_mat)

    # Varied lowering height: exterior Venetian blind drops from top lintel (z1) down by blind_frac*h
    bf = max(0.0, min(1.0, float(blind_frac)))
    if bf > 0.08:
        h_blind = (h - 0.14) * bf
        z_bbot = z1 - 0.04 - h_blind
        z_btop = z1 - 0.04
        y_louver_front = d_out - 0.072
        # Dark interior shadow slot directly behind the angled louver stack
        ab.add_quad(wp(gx0, 0.032, z_bbot), wp(gx1, 0.032, z_bbot), wp(gx1, 0.032, z_btop), wp(gx0, 0.032, z_btop),
                    [(0, 0), (1, 0), (1, 1), (0, 1)], louver_mat)
        # Lowered blind exposes dark reflective glass underneath (varied lowering heights!)
        if z_bbot > gz0 + 0.05:
            ab.add_quad(wp(gx0, 0.030, gz0), wp(gx1, 0.030, gz0), wp(gx1, 0.030, z_bbot), wp(gx0, 0.030, z_bbot),
                        [(0, 0), (1, 0), (1, 1), (0, 1)], glass_mat if glass_mat is not None else dark_backing_mat)
        # Crisp bottom weighted rail bar of the Raffstore blind
        ab.add_obox(orig + u_vec * (0.5 * (gx0 + gx1)) - n_out * (y_louver_front - 0.018) + UP * z_bbot,
                    u_vec, -n_out, -0.5 * (gx1 - gx0), 0.5 * (gx1 - gx0), -0.020, 0.020, -0.022, 0.022, wood_frame_mat, uv=1.0, skip_bottom=False)

        # REAL 3D angled deep burgundy-crimson Venetian blind louver slats with crisp shadow gaps!
        n_slats = max(8, min(26, int(round(h_blind / slat_pitch))))
        dz = h_blind / float(n_slats)
        for k in range(n_slats):
            zs_bot = z_bbot + 0.015 + k * dz
            zs_top = zs_bot + dz * 0.80
            y_top, y_bot = 0.062, y_louver_front
            # Angled slat face (pitch downward toward street -> catches sky & casts crisp horizontal blind ribs)
            ab.add_quad(wp(gx0 + 0.008, y_bot, zs_bot), wp(gx1 - 0.008, y_bot, zs_bot),
                        wp(gx1 - 0.008, y_top, zs_top), wp(gx0 + 0.008, y_top, zs_top),
                        [(0, 0), (w, 0), (w, 0.14), (0, 0.14)], louver_mat)
            # Slat bottom edge thickness strip (dark crimson micro-ridge!)
            ab.add_quad(wp(gx0 + 0.008, y_bot, zs_bot - 0.013), wp(gx1 - 0.008, y_bot, zs_bot - 0.013),
                        wp(gx1 - 0.008, y_bot, zs_bot), wp(gx0 + 0.008, y_bot, zs_bot),
                        [(0, 0), (1, 0), (1, 0.05), (0, 0.05)], louver_mat)


def add_deep_wood_glass_window(
    ab, orig, udir, x0, x1, z0, z1,
    glass_mat, wood_frame_mat, sill_mat, reveal_mat,
    depth=0.20, add_mullion=True, asym_mullion_frac=None,
):
    """
    Deep recessed plaster-cheek window with warm honey-oak wood sash frames & dark sky-reflective
    architectural glass (ZERO white PVC THA7 Rolladen shutter headers — built for Musikschule hero facade!).
    """
    u_vec = Vector((udir.x, udir.y, 0.0)).normalized()
    n_out = u_vec.cross(UP).normalized()
    w = x1 - x0
    h = z1 - z0
    if w < 0.25 or h < 0.25:
        return

    d_out = min(0.24, max(0.18, depth))
    bw = 0.026
    fw = 0.070

    def wp(x, y, z):
        return orig + u_vec * x + n_out * y + UP * z

    xo0, xo1 = x0 - bw, x1 + bw
    zo0, zo1 = z0 - bw, z1 + bw

    # Crisp plaster reveal surround & deep inner plaster cheeks
    ab.add_quad(wp(xo0, d_out, zo0), wp(x0, d_out, zo0), wp(x0, d_out, zo1), wp(xo0, d_out, zo1), [(0, 0), (0.05, 0), (0.05, 0.5), (0, 0.5)], reveal_mat)
    ab.add_quad(wp(x1, d_out, zo0), wp(xo1, d_out, zo0), wp(xo1, d_out, zo1), wp(x1, d_out, zo1), [(0, 0), (0.05, 0), (0.05, 0.5), (0, 0.5)], reveal_mat)
    ab.add_quad(wp(x0, d_out, z1), wp(x1, d_out, z1), wp(x1, d_out, zo1), wp(x0, d_out, zo1), [(0, 0), (0.5, 0), (0.5, 0.05), (0, 0.05)], reveal_mat)
    ab.add_quad(wp(x0, d_out, zo0), wp(x1, d_out, zo0), wp(x1, d_out, z0), wp(x0, d_out, z0), [(0, 0), (0.5, 0), (0.5, 0.05), (0, 0.05)], sill_mat)
    ab.add_quad(wp(xo0, 0.0, zo0), wp(xo0, d_out, zo0), wp(xo0, d_out, zo1), wp(xo0, 0.0, zo1), [(0, 0), (0.1, 0), (0.1, 0.5), (0, 0.5)], reveal_mat)
    ab.add_quad(wp(xo1, d_out, zo0), wp(xo1, 0.0, zo0), wp(xo1, 0.0, zo1), wp(xo1, d_out, zo1), [(0, 0), (0.1, 0), (0.1, 0.5), (0, 0.5)], reveal_mat)
    ab.add_quad(wp(xo0, d_out, zo1), wp(xo1, d_out, zo1), wp(xo1, 0.0, zo1), wp(xo0, 0.0, zo1), [(0, 0), (0.5, 0), (0.5, 0.1), (0, 0.1)], reveal_mat)
    ab.add_quad(wp(x0, d_out, z0), wp(x0, 0.02, z0), wp(x0, 0.02, z1), wp(x0, d_out, z1), [(0, 0), (0.1, 0), (0.1, 0.5), (0, 0.5)], reveal_mat)
    ab.add_quad(wp(x1, 0.02, z0), wp(x1, d_out, z0), wp(x1, d_out, z1), wp(x1, 0.02, z1), [(0, 0), (0.1, 0), (0.1, 0.5), (0, 0.5)], reveal_mat)
    ab.add_quad(wp(x0, 0.02, z1), wp(x1, 0.02, z1), wp(x1, d_out, z1), wp(x0, d_out, z1), [(0, 0), (0.5, 0), (0.5, 0.1), (0, 0.1)], reveal_mat)
    ab.add_quad(wp(x0, d_out, z0), wp(x1, d_out, z0), wp(x1, 0.02, z0), wp(x0, 0.02, z0), [(0, 0), (0.5, 0), (0.5, 0.1), (0, 0.1)], sill_mat)

    # Projecting dark bronze Fensterbank sill
    sx0, sx1, sy1, sz0, sz1 = xo0 - 0.02, xo1 + 0.02, d_out + 0.048, zo0 - 0.036, zo0
    ab.add_quad(wp(sx0, sy1, sz0), wp(sx1, sy1, sz0), wp(sx1, sy1, sz1), wp(sx0, sy1, sz1), [(0, 0), (1, 0), (1, 0.1), (0, 0.1)], sill_mat)
    ab.add_quad(wp(sx0, sy1, sz1), wp(sx1, sy1, sz1), wp(sx1, 0.0, sz1), wp(sx0, 0.0, sz1), [(0, 0), (1, 0), (1, 0.2), (0, 0.2)], sill_mat)
    ab.add_quad(wp(sx0, 0.0, sz0), wp(sx1, 0.0, sz0), wp(sx1, sy1, sz0), wp(sx0, sy1, sz0), [(0, 0), (1, 0), (1, 0.2), (0, 0.2)], sill_mat)

    # Warm honey-oak 3D recessed wood sash perimeter frame (y = 0.055)
    yf = 0.058
    gx0, gx1 = x0 + fw, x1 - fw
    gz0, gz1 = z0 + fw, z1 - fw
    if gx1 <= gx0 + 0.08 or gz1 <= gz0 + 0.08:
        gx0, gx1 = x0 + 0.04, x1 - 0.04
        gz0, gz1 = z0 + 0.04, z1 - 0.04
    ab.add_quad(wp(x0, yf, z0), wp(gx0, yf, z0), wp(gx0, yf, z1), wp(x0, yf, z1), [(0, 0), (0.1, 0), (0.1, 1), (0, 1)], wood_frame_mat)
    ab.add_quad(wp(gx1, yf, z0), wp(x1, yf, z0), wp(x1, yf, z1), wp(gx1, yf, z1), [(0, 0), (0.1, 0), (0.1, 1), (0, 1)], wood_frame_mat)
    ab.add_quad(wp(gx0, yf, gz1), wp(gx1, yf, gz1), wp(gx1, yf, z1), wp(gx0, yf, z1), [(0, 0), (1, 0), (1, 0.1), (0, 0.1)], wood_frame_mat)
    ab.add_quad(wp(gx0, yf, z0), wp(gx1, yf, z0), wp(gx1, yf, gz0), wp(gx0, yf, gz0), [(0, 0), (1, 0), (1, 0.1), (0, 0.1)], wood_frame_mat)

    # Dark sky-reflective glass pane at y=0.024
    ab.add_quad(wp(gx0, 0.024, gz0), wp(gx1, 0.024, gz0), wp(gx1, 0.024, gz1), wp(gx0, 0.024, gz1),
                [(0, 0), (1, 0), (1, 1), (0, 1)], glass_mat)

    # Optional honey-oak vertical casement mullion (central or asymmetric casement bar as in wide landscape window!)
    if add_mullion and w >= 1.15:
        mfrac = asym_mullion_frac if asym_mullion_frac is not None else (0.76 if w >= 2.1 else 0.50)
        mx = x0 + w * mfrac
        ym = 0.068
        ab.add_quad(wp(mx - 0.032, ym, gz0), wp(mx + 0.032, ym, gz0), wp(mx + 0.032, ym, gz1), wp(mx - 0.032, ym, gz1), [(0, 0), (0.1, 0), (0.1, 1), (0, 1)], wood_frame_mat)
        ab.add_quad(wp(mx - 0.032, 0.024, gz0), wp(mx - 0.032, ym, gz0), wp(mx - 0.032, ym, gz1), wp(mx - 0.032, 0.024, gz1), [(0, 0), (0.1, 0), (0.1, 1), (0, 1)], wood_frame_mat)
        ab.add_quad(wp(mx + 0.032, ym, gz0), wp(mx + 0.032, 0.024, gz0), wp(mx + 0.032, 0.024, gz1), wp(mx + 0.032, ym, gz1), [(0, 0), (0.1, 0), (0.1, 1), (0, 1)], wood_frame_mat)


def add_multipane_window(
    ab, orig, udir, x0, x1, z0, z1,
    glass_mat, frame_mat, sill_mat, reveal_mat,
    depth=0.20, cols=2, rows=2,
):
    """
    Crisp German multi-pane white-framed Sprossenfenster for #9 FEA residential gable:
    deep recessed reveal, projecting sill, outer sash frame + 3D inner white cross muntins!
    """
    u_vec = Vector((udir.x, udir.y, 0.0)).normalized()
    n_out = u_vec.cross(UP).normalized()
    w = x1 - x0
    h = z1 - z0
    if w < 0.35 or h < 0.35:
        return
    d_out = min(0.22, max(0.15, depth))
    bw = 0.032
    fw = 0.058

    def wp(x, y, z):
        return orig + u_vec * x + n_out * y + UP * z

    xo0, xo1 = x0 - bw, x1 + bw
    zo0, zo1 = z0 - bw, z1 + bw
    # Reveal surround & cheeks
    ab.add_quad(wp(xo0, d_out, zo0), wp(x0, d_out, zo0), wp(x0, d_out, zo1), wp(xo0, d_out, zo1), [(0, 0), (0.05, 0), (0.05, 0.5), (0, 0.5)], reveal_mat)
    ab.add_quad(wp(x1, d_out, zo0), wp(xo1, d_out, zo0), wp(xo1, d_out, zo1), wp(x1, d_out, zo1), [(0, 0), (0.05, 0), (0.05, 0.5), (0, 0.5)], reveal_mat)
    ab.add_quad(wp(x0, d_out, z1), wp(x1, d_out, z1), wp(x1, d_out, zo1), wp(x0, d_out, zo1), [(0, 0), (0.5, 0), (0.5, 0.05), (0, 0.05)], reveal_mat)
    ab.add_quad(wp(x0, d_out, zo0), wp(x1, d_out, zo0), wp(x1, d_out, z0), wp(x0, d_out, z0), [(0, 0), (0.5, 0), (0.5, 0.05), (0, 0.05)], sill_mat)
    ab.add_quad(wp(xo0, 0.0, zo0), wp(xo0, d_out, zo0), wp(xo0, d_out, zo1), wp(xo0, 0.0, zo1), [(0, 0), (0.1, 0), (0.1, 0.5), (0, 0.5)], reveal_mat)
    ab.add_quad(wp(xo1, d_out, zo0), wp(xo1, 0.0, zo0), wp(xo1, 0.0, zo1), wp(xo1, d_out, zo1), [(0, 0), (0.1, 0), (0.1, 0.5), (0, 0.5)], reveal_mat)
    ab.add_quad(wp(xo0, d_out, zo1), wp(xo1, d_out, zo1), wp(xo1, 0.0, zo1), wp(xo0, 0.0, zo1), [(0, 0), (0.5, 0), (0.5, 0.1), (0, 0.1)], reveal_mat)
    ab.add_quad(wp(x0, d_out, z0), wp(x0, 0.02, z0), wp(x0, 0.02, z1), wp(x0, d_out, z1), [(0, 0), (0.1, 0), (0.1, 0.5), (0, 0.5)], reveal_mat)
    ab.add_quad(wp(x1, 0.02, z0), wp(x1, d_out, z0), wp(x1, d_out, z1), wp(x1, 0.02, z1), [(0, 0), (0.1, 0), (0.1, 0.5), (0, 0.5)], reveal_mat)
    ab.add_quad(wp(x0, 0.02, z1), wp(x1, 0.02, z1), wp(x1, d_out, z1), wp(x0, d_out, z1), [(0, 0), (0.5, 0), (0.5, 0.1), (0, 0.1)], reveal_mat)
    ab.add_quad(wp(x0, d_out, z0), wp(x1, d_out, z0), wp(x1, 0.02, z0), wp(x0, 0.02, z0), [(0, 0), (0.5, 0), (0.5, 0.1), (0, 0.1)], sill_mat)
    # Projecting sill
    sx0, sx1, sy1, sz0, sz1 = xo0 - 0.04, xo1 + 0.04, d_out + 0.072, zo0 - 0.045, zo0
    ab.add_quad(wp(sx0, sy1, sz0), wp(sx1, sy1, sz0), wp(sx1, sy1, sz1), wp(sx0, sy1, sz1), [(0, 0), (1, 0), (1, 0.1), (0, 0.1)], sill_mat)
    ab.add_quad(wp(sx0, sy1, sz1), wp(sx1, sy1, sz1), wp(sx1, 0.0, sz1), wp(sx0, 0.0, sz1), [(0, 0), (1, 0), (1, 0.2), (0, 0.2)], sill_mat)
    ab.add_quad(wp(sx0, 0.0, sz0), wp(sx1, 0.0, sz0), wp(sx1, sy1, sz0), wp(sx0, sy1, sz0), [(0, 0), (1, 0), (1, 0.2), (0, 0.2)], sill_mat)
    # White outer sash frame at y=0.058
    yf = 0.060
    gx0, gx1 = x0 + fw, x1 - fw
    gz0, gz1 = z0 + fw, z1 - fw
    ab.add_quad(wp(x0, yf, z0), wp(gx0, yf, z0), wp(gx0, yf, z1), wp(x0, yf, z1), [(0, 0), (0.1, 0), (0.1, 1), (0, 1)], frame_mat)
    ab.add_quad(wp(gx1, yf, z0), wp(x1, yf, z0), wp(x1, yf, z1), wp(gx1, yf, z1), [(0, 0), (0.1, 0), (0.1, 1), (0, 1)], frame_mat)
    ab.add_quad(wp(gx0, yf, gz1), wp(gx1, yf, gz1), wp(gx1, yf, z1), wp(gx0, yf, z1), [(0, 0), (1, 0), (1, 0.1), (0, 0.1)], frame_mat)
    ab.add_quad(wp(gx0, yf, z0), wp(gx1, yf, z0), wp(gx1, yf, gz0), wp(gx0, yf, gz0), [(0, 0), (1, 0), (1, 0.1), (0, 0.1)], frame_mat)
    # Dark reflective glass pane at y=0.024
    ab.add_quad(wp(gx0, 0.024, gz0), wp(gx1, 0.024, gz0), wp(gx1, 0.024, gz1), wp(gx0, 0.024, gz1),
                [(0, 0), (1, 0), (1, 1), (0, 1)], glass_mat)
    # Crisp 3D white Sprossen (vertical & horizontal cross muntins)
    ym = 0.066
    mt = 0.020
    for ci in range(1, int(cols)):
        mx = gx0 + (gx1 - gx0) * (ci / float(cols))
        ab.add_quad(wp(mx - mt, ym, gz0), wp(mx + mt, ym, gz0), wp(mx + mt, ym, gz1), wp(mx - mt, ym, gz1), [(0, 0), (0.1, 0), (0.1, 1), (0, 1)], frame_mat)
    for ri in range(1, int(rows)):
        mz = gz0 + (gz1 - gz0) * (ri / float(rows))
        ab.add_quad(wp(gx0, ym, mz - mt), wp(gx1, ym, mz - mt), wp(gx1, ym, mz + mt), wp(gx0, ym, mz + mt), [(0, 0), (1, 0), (1, 0.1), (0, 0.1)], frame_mat)


def add_crafted_gable_roof(
    ab, c, u, n, hl, hw, z_eave, z_ridge, z_ground,
    roof_mat, wall_mat, trim_mat, gutter_mat,
    eave_ov=0.52, gable_ov=0.45, add_gable_walls=True, ridge_along_n=False,
    add_downspouts=True, chimney_mat=None,
):
    """
    Authentic German pitched gable roof with deep overhangs (Dachueberstand),
    visible soffits, bargeboards (Ortgang), 3D ridge cap (Firstziegel),
    3D half-round gutters (Regenrinne), vertical corner downspouts (Fallrohr),
    and optional brick chimney with metal flashing & cap.
    """
    if ridge_along_n:
        u2, n2 = n, -u
        add_crafted_gable_roof(
            ab, c, u2, n2, hw, hl, z_eave, z_ridge, z_ground,
            roof_mat, wall_mat, trim_mat, gutter_mat,
            eave_ov=eave_ov, gable_ov=gable_ov, add_gable_walls=add_gable_walls,
            ridge_along_n=False, add_downspouts=add_downspouts, chimney_mat=chimney_mat,
        )
        return

    def pt(x, y, z):
        return c + u * x + n * y + UP * z

    dh = max(1.2, z_ridge - z_eave)
    slope_drop = dh * (eave_ov / max(hw, 0.8))
    z_ov = z_eave - slope_drop
    t_deck = 0.17

    if add_gable_walls:
        ab.add_tri(
            pt(hl, hw, z_eave), pt(hl, -hw, z_eave), pt(hl, 0.0, z_ridge),
            [(0.0, 0.0), (2 * hw / 3.2, 0.0), (hw / 3.2, dh / 3.2)], wall_mat,
        )
        ab.add_tri(
            pt(-hl, -hw, z_eave), pt(-hl, hw, z_eave), pt(-hl, 0.0, z_ridge),
            [(0.0, 0.0), (2 * hw / 3.2, 0.0), (hw / 3.2, dh / 3.2)], wall_mat,
        )

    xl, xr = -hl - gable_ov, hl + gable_ov
    yf, yb = hw + eave_ov, -hw - eave_ov
    r_len = xr - xl
    s_len = math.hypot(yf, z_ridge - z_ov)
    uv_s = 2.4

    # Top tile slopes
    ab.add_quad(
        pt(xl, yf, z_ov + t_deck), pt(xr, yf, z_ov + t_deck),
        pt(xr, 0.0, z_ridge + t_deck), pt(xl, 0.0, z_ridge + t_deck),
        [(0, 0), (r_len / uv_s, 0), (r_len / uv_s, s_len / uv_s), (0, s_len / uv_s)], roof_mat,
    )
    ab.add_quad(
        pt(xr, yb, z_ov + t_deck), pt(xl, yb, z_ov + t_deck),
        pt(xl, 0.0, z_ridge + t_deck), pt(xr, 0.0, z_ridge + t_deck),
        [(0, 0), (r_len / uv_s, 0), (r_len / uv_s, s_len / uv_s), (0, s_len / uv_s)], roof_mat,
    )
    # Soffit undersides
    ab.add_quad(pt(xr, yf, z_ov), pt(xl, yf, z_ov), pt(xl, 0.0, z_ridge), pt(xr, 0.0, z_ridge), [(0, 0), (1, 0), (1, 1), (0, 1)], trim_mat)
    ab.add_quad(pt(xl, yb, z_ov), pt(xr, yb, z_ov), pt(xr, 0.0, z_ridge), pt(xl, 0.0, z_ridge), [(0, 0), (1, 0), (1, 1), (0, 1)], trim_mat)
    # Eaves fascia boards
    ab.add_quad(pt(xl, yf, z_ov), pt(xr, yf, z_ov), pt(xr, yf, z_ov + t_deck), pt(xl, yf, z_ov + t_deck), [(0, 0), (r_len, 0), (r_len, 0.2), (0, 0.2)], trim_mat)
    ab.add_quad(pt(xr, yb, z_ov), pt(xl, yb, z_ov), pt(xl, yb, z_ov + t_deck), pt(xr, yb, z_ov + t_deck), [(0, 0), (r_len, 0), (r_len, 0.2), (0, 0.2)], trim_mat)
    # Thick Ortgang bargeboards on both gables
    for sx in (-1.0, 1.0):
        x_end = xr if sx > 0 else xl
        if sx > 0:
            ab.add_quad(pt(x_end, yf, z_ov), pt(x_end, 0.0, z_ridge), pt(x_end, 0.0, z_ridge + t_deck), pt(x_end, yf, z_ov + t_deck), [(0, 0), (1, 0), (1, 1), (0, 1)], trim_mat)
            ab.add_quad(pt(x_end, 0.0, z_ridge), pt(x_end, yb, z_ov), pt(x_end, yb, z_ov + t_deck), pt(x_end, 0.0, z_ridge + t_deck), [(0, 0), (1, 0), (1, 1), (0, 1)], trim_mat)
        else:
            ab.add_quad(pt(x_end, 0.0, z_ridge), pt(x_end, yf, z_ov), pt(x_end, yf, z_ov + t_deck), pt(x_end, 0.0, z_ridge + t_deck), [(0, 0), (1, 0), (1, 1), (0, 1)], trim_mat)
            ab.add_quad(pt(x_end, yb, z_ov), pt(x_end, 0.0, z_ridge), pt(x_end, 0.0, z_ridge + t_deck), pt(x_end, yb, z_ov + t_deck), [(0, 0), (1, 0), (1, 1), (0, 1)], trim_mat)

    # 3D ridge cap tile beam (Firstziegel)
    ab.add_obox(c, u, n, xl - 0.03, xr + 0.03, -0.14, 0.14, z_ridge + t_deck - 0.04, z_ridge + t_deck + 0.14, trim_mat, uv=1.0, skip_bottom=False)

    # 3D semicircular roof gutters & corner downspouts (Fallrohre!)
    if add_downspouts:
        p_f0 = pt(xl, yf + 0.06, 0.0)
        p_f1 = pt(xr, yf + 0.06, 0.0)
        upk.add_gutter_and_downspout(ab.bm, ab.uv, (p_f0.x, p_f0.y), (p_f1.x, p_f1.y), z_ov + 0.05, z_ground, gutter_mat, downspout_end=1)
        p_b0 = pt(xr, yb - 0.06, 0.0)
        p_b1 = pt(xl, yb - 0.06, 0.0)
        upk.add_gutter_and_downspout(ab.bm, ab.uv, (p_b0.x, p_b0.y), (p_b1.x, p_b1.y), z_ov + 0.05, z_ground, gutter_mat, downspout_end=1)

    if chimney_mat is not None and hl >= 4.0:
        cx_ch = hl * 0.28
        cy_ch = hw * 0.22
        ab.add_obox(c + u * cx_ch + n * cy_ch, u, n, -0.38, 0.38, -0.38, 0.38, z_eave + dh * 0.45, z_ridge + 0.85, chimney_mat, uv=1.2)
        ab.add_obox(c + u * cx_ch + n * cy_ch, u, n, -0.46, 0.46, -0.46, 0.46, z_ridge + 0.85, z_ridge + 0.96, trim_mat, uv=1.0, skip_bottom=False)


def add_crafted_hipped_roof(
    ab, c, u, n, hl, hw, z_eave, z_ridge, z_ground,
    roof_mat, trim_mat, gutter_mat, eave_ov=0.50, add_downspouts=True,
):
    """German hipped roof (Walmdach) with solid soffit, ridge cap, gutters & corner downspouts."""
    if hw > hl:
        add_crafted_hipped_roof(ab, c, n, -u, hw, hl, z_eave, z_ridge, z_ground,
                                roof_mat, trim_mat, gutter_mat, eave_ov=eave_ov, add_downspouts=add_downspouts)
        return

    def pt(x, y, z):
        return c + u * x + n * y + UP * z

    dh = max(1.0, z_ridge - z_eave)
    xl, xr = -hl - eave_ov, hl + eave_ov
    yb, yf = -hw - eave_ov, hw + eave_ov
    r_half = max(0.25, (hl - hw) * 0.85) if hl > hw else 0.25
    z_ov = z_eave - 0.16
    t_deck = 0.15
    uv_s = 2.4

    ab.add_quad(pt(xl, yf, z_ov + t_deck), pt(xr, yf, z_ov + t_deck), pt(r_half, 0.0, z_ridge + t_deck), pt(-r_half, 0.0, z_ridge + t_deck),
                [(0, 0), ((xr - xl) / uv_s, 0), ((xr - xl) * 0.7 / uv_s, (yf + dh) / uv_s), ((xr - xl) * 0.3 / uv_s, (yf + dh) / uv_s)], roof_mat)
    ab.add_quad(pt(xr, yb, z_ov + t_deck), pt(xl, yb, z_ov + t_deck), pt(-r_half, 0.0, z_ridge + t_deck), pt(r_half, 0.0, z_ridge + t_deck),
                [(0, 0), ((xr - xl) / uv_s, 0), ((xr - xl) * 0.7 / uv_s, (yf + dh) / uv_s), ((xr - xl) * 0.3 / uv_s, (yf + dh) / uv_s)], roof_mat)
    ab.add_tri(pt(xr, yf, z_ov + t_deck), pt(xr, yb, z_ov + t_deck), pt(r_half, 0.0, z_ridge + t_deck),
               [(0, 0), ((yf - yb) / uv_s, 0), ((yf - yb) * 0.5 / uv_s, (xr - r_half + dh) / uv_s)], roof_mat)
    ab.add_tri(pt(xl, yb, z_ov + t_deck), pt(xl, yf, z_ov + t_deck), pt(-r_half, 0.0, z_ridge + t_deck),
               [(0, 0), ((yf - yb) / uv_s, 0), ((yf - yb) * 0.5 / uv_s, (xr - r_half + dh) / uv_s)], roof_mat)
    ab.add_obox(c, u, n, xl, xr, yb, yf, z_ov, z_ov + t_deck, trim_mat, uv=2.0, skip_bottom=False, skip_top=True)
    ab.add_obox(c, u, n, -r_half - 0.08, r_half + 0.08, -0.12, 0.12, z_ridge + t_deck - 0.03, z_ridge + t_deck + 0.12, trim_mat, uv=1.0, skip_bottom=False)

    if add_downspouts:
        p_f0, p_f1 = pt(xl, yf + 0.06, 0.0), pt(xr, yf + 0.06, 0.0)
        upk.add_gutter_and_downspout(ab.bm, ab.uv, (p_f0.x, p_f0.y), (p_f1.x, p_f1.y), z_ov + 0.05, z_ground, gutter_mat, downspout_end=1)
        p_b0, p_b1 = pt(xr, yb - 0.06, 0.0), pt(xl, yb - 0.06, 0.0)
        upk.add_gutter_and_downspout(ab.bm, ab.uv, (p_b0.x, p_b0.y), (p_b1.x, p_b1.y), z_ov + 0.05, z_ground, gutter_mat, downspout_end=1)


def add_windows_all_4_sides(
    ab, c, u, n, hl, hw, z_base, h_wall, n_floors, M, seed=101,
    win_kind="residential", pitch=2.85, win_w=1.35, win_h=1.38,
    reveal_mat_key="WHITE_FRAME", add_rolladen=False, rolladen_mat_key=None,
    skip_sides=(), depth=0.18,
):
    """Populates deep 3D recessed THA7WindowAtlasDE windows cleanly across all 4 building facades."""
    if n_floors < 1 or h_wall < 2.1:
        return
    fl_h = h_wall / float(n_floors)
    win_h_use = min(win_h, fl_h - 0.85)
    if win_h_use < 0.65:
        return
    sides = [
        ("+n", c + n * hw - u * hl, u, 2.0 * hl),
        ("-n", c - n * hw + u * hl, -u, 2.0 * hl),
        ("+u", c + u * hl + n * hw, -n, 2.0 * hw),
        ("-u", c - u * hl - n * hw, n, 2.0 * hw),
    ]
    rng = random.Random(seed)
    for s_idx, (sname, orig, udir, slen) in enumerate(sides):
        if sname in skip_sides or slen < 2.4:
            continue
        n_cols = max(1, int(math.floor((slen - 1.1) / pitch)))
        span = slen - 1.2
        step = span / float(n_cols)
        for fi in range(n_floors):
            z0 = z_base + fi * fl_h + max(0.55, (fl_h - win_h_use) * 0.45)
            z1 = z0 + win_h_use
            for ci in range(n_cols):
                xc = 0.6 + (ci + 0.5) * step
                ww = min(win_w, step - 0.45)
                if ww < 0.55:
                    continue
                sh_f = 0.0
                if add_rolladen and rolladen_mat_key and rng.random() < 0.32:
                    sh_f = rng.choice([0.25, 0.38, 0.50])
                add_deep_window(
                    ab, orig, udir, xc - ww * 0.5, xc + ww * 0.5, z0, z1,
                    M["WIN_THA7"], M[reveal_mat_key], M["ALUM_SILL"],
                    seed=seed + s_idx * 37, floor_idx=fi, col_idx=ci, kind=win_kind,
                    depth=depth, add_mullion=(ww >= 1.15),
                    rolladen_mat=(M[rolladen_mat_key] if (add_rolladen and rolladen_mat_key) else None),
                    shutter_frac=sh_f,
                )


def add_framed_solar_pv_rows(ab, c, u, n, x0, x1, y0, y1, z_roof, mat_pv, mat_frame, n_rows=4, tilt_h=0.46):
    """Adds realistic tilted dark-blue PV solar arrays mounted on aluminum rails & A-frame struts."""
    span_y = y1 - y0
    if span_y < 2.0 or (x1 - x0) < 2.0:
        return
    pitch = span_y / float(n_rows)
    panel_d = pitch * 0.68
    for r in range(n_rows):
        ya = y0 + r * pitch + 0.15 * pitch
        yb = ya + panel_d
        p0 = c + u * x0 + n * ya + UP * (z_roof + 0.12)
        p1 = c + u * x1 + n * ya + UP * (z_roof + 0.12)
        p2 = c + u * x1 + n * yb + UP * (z_roof + 0.12 + tilt_h)
        p3 = c + u * x0 + n * yb + UP * (z_roof + 0.12 + tilt_h)
        u_rep = (x1 - x0) / 3.2
        v_rep = panel_d / 2.0
        # Top photovoltaic glass face (+Z normal)
        ab.add_quad(p0, p3, p2, p1, [(0, 0), (0, v_rep), (u_rep, v_rep), (u_rep, 0)], mat_pv)
        # Aluminum perimeter edge rails (front & back)
        ab.add_obox(c + u * (0.5 * (x0 + x1)) + n * ya + UP * (z_roof + 0.09), u, n,
                    -0.5 * (x1 - x0), 0.5 * (x1 - x0), -0.04, 0.04, 0.0, 0.06, mat_frame, uv=1.0, skip_bottom=False)
        ab.add_obox(c + u * (0.5 * (x0 + x1)) + n * yb + UP * (z_roof + 0.09 + tilt_h), u, n,
                    -0.5 * (x1 - x0), 0.5 * (x1 - x0), -0.04, 0.04, 0.0, 0.06, mat_frame, uv=1.0, skip_bottom=False)
        # Periodic vertical aluminum support struts (3-4 per row keeps geometry lean!)
        n_st = max(2, min(4, int((x1 - x0) / 8.5)))
        for si in range(n_st + 1):
            xs = x0 + (x1 - x0) * (si / float(n_st))
            ab.add_cyl(c + u * xs + n * yb + UP * z_roof, c + u * xs + n * yb + UP * (z_roof + 0.12 + tilt_h), 0.03, 0.03, 4, mat_frame)


def add_german_entrance(ab, orig, udir, x_center, z_ground, door_w, door_h, M, canopy=True, steps=2):
    """Adds a realistic German Hauseingang: recessed glazed door, concrete steps, handrail & canopy."""
    u_vec = Vector((udir.x, udir.y, 0.0)).normalized()
    n_out = u_vec.cross(UP).normalized()
    # Recessed door panel with glass upper window
    add_deep_window(
        ab, orig, u_vec, x_center - door_w * 0.5, x_center + door_w * 0.5,
        z_ground + 0.05, z_ground + door_h,
        M["WIN_THA7"], M["ANTHRACITE"], M["ALUM_SILL"],
        seed=901, kind="residential", depth=0.18, add_mullion=False,
    )
    # Concrete entrance steps
    for si in range(steps):
        d_s = 0.35 + (steps - 1 - si) * 0.34
        z_s = z_ground + 0.02 - si * 0.16
        ab.add_obox(orig + u_vec * x_center + UP * (z_s - 0.16), u_vec, n_out,
                    -door_w * 0.68, door_w * 0.68, 0.0, d_s, 0.0, 0.16, M["PLINTH"], uv=1.5, skip_bottom=False)
    if canopy:
        # Cantilevered dark-framed glass canopy with 2 diagonal stainless tie rods
        zc = z_ground + door_h + 0.14
        ab.add_obox(orig + u_vec * x_center + UP * zc, u_vec, n_out,
                    -door_w * 0.72, door_w * 0.72, 0.0, 1.15, 0.0, 0.08, M["ANTHRACITE"], uv=1.0, skip_bottom=False)
        for sx in (-door_w * 0.58, door_w * 0.58):
            ab.add_cyl(orig + u_vec * (x_center + sx) + n_out * 0.02 + UP * (zc + 0.68),
                       orig + u_vec * (x_center + sx) + n_out * 1.02 + UP * (zc + 0.06), 0.016, 0.016, 5, M["ALUM_SILL"])


def _emit_leaf_quad(bm, uv_layer, center, u_vec, v_vec, hu, hv, mat_idx, rng):
    """Emit one double-sided botanical alpha-MASK leaf card with varied UV orientation."""
    v0 = bm.verts.new(center - u_vec * hu - v_vec * hv)
    v1 = bm.verts.new(center + u_vec * hu - v_vec * hv)
    v2 = bm.verts.new(center + u_vec * hu + v_vec * hv)
    v3 = bm.verts.new(center - u_vec * hu + v_vec * hv)
    uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    rot = int(rng.random() * 4.0) % 4
    if rot == 1:
        uvs = [(1.0, 0.0), (1.0, 1.0), (0.0, 1.0), (0.0, 0.0)]
    elif rot == 2:
        uvs = [(1.0, 1.0), (0.0, 1.0), (0.0, 0.0), (1.0, 0.0)]
    elif rot == 3:
        uvs = [(0.0, 1.0), (0.0, 0.0), (1.0, 0.0), (1.0, 1.0)]
    try:
        f = bm.faces.new((v0, v1, v2, v3))
        f.material_index = int(mat_idx)
        for lp, uv in zip(f.loops, uvs):
            lp[uv_layer].uv = uv
    except ValueError:
        pass


def add_organic_trimmed_hedge_z5(
    bm, uv_layer, p0_xy, p1_xy, z_fn,
    width=0.80, height=1.18, core_mat_idx=None, leaf_mat_idx=1,
    seed=1, leaf_card_size=0.52, inner_mat_idx=None, mulch_mat_idx=None,
):
    """
    Z5-standard zero-core organic trimmed Formhecke hedge along p0->p1:
      - ZERO solid opaque core/prism/box geometry (100% alphaMode=MASK leaf cards)
      - Dense multi-layered outer skin + darkened inner cross/longitudinal leaf cards
      - Organic crown clusters, ground-hugging base skirt & both end caps
      - Optional thin dark soil/bark mulch ribbon at ground contact (+0.024 m)
    """
    rng = random.Random(seed)
    pts = [tuple(map(float, p0_xy)), tuple(map(float, p1_xy))]
    if math.hypot(pts[1][0] - pts[0][0], pts[1][1] - pts[0][1]) > 1e-4:
        return _add_organic_hedge_cards(
            bm, uv_layer, pts, z_fn,
            width=width, height=height, leaf_mat_idx=leaf_mat_idx,
            inner_mat_idx=inner_mat_idx, seed=seed, card_size=leaf_card_size,
            wild_variation=0.0, mulch_mat_idx=mulch_mat_idx,
        )


def _add_organic_hedge_cards(
    bm, uv_layer, pts_xz, z_fn,
    width=0.80, height=1.18, leaf_mat_idx=1, inner_mat_idx=None,
    seed=101, card_size=0.52, wild_variation=0.0, mulch_mat_idx=None,
):
    """
    Emit dense multi-layered zero-core alphaMode=MASK leaf cards along a local XY polyline.
    Layers: outer side/crown skin, crown shoulders, organic sprigs, inner darkened
    longitudinal/cross/diagonal leaf cards, base skirt, and end caps.
    """
    UPV = Vector((0.0, 0.0, 1.0))
    clean = [pts_xz[0]]
    for p in pts_xz[1:]:
        if math.hypot(p[0] - clean[-1][0], p[1] - clean[-1][1]) > 1e-4:
            clean.append(p)
    if len(clean) < 2:
        return
    segs = []
    L_tot = 0.0
    for i in range(len(clean) - 1):
        x0, y0 = clean[i]
        x1, y1 = clean[i + 1]
        L = math.hypot(x1 - x0, y1 - y0)
        if L > 1e-6:
            segs.append((x0, y0, x1, y1, L, L_tot))
            L_tot += L
    if L_tot < 0.18:
        return

    def _pt_at(s_q):
        n_sg = len(segs)
        for idx_s in range(n_sg):
            x0, y0, x1, y1, L, s0 = segs[idx_s]
            if s_q <= s0 + L or idx_s == n_sg - 1:
                t = max(0.0, min(1.0, (s_q - s0) / L))
                return x0 + t * (x1 - x0), y0 + t * (y1 - y0), (x1 - x0) / L, (y1 - y0) / L
        x0, y0, x1, y1, L, _ = segs[-1]
        return x1, y1, (x1 - x0) / L, (y1 - y0) / L

    rng = random.Random(seed)
    natural = (wild_variation >= 0.06 or width >= 1.35)
    step_s = max(0.30, card_size * (0.62 if natural else 0.58))
    n_st = max(2, int(math.ceil(L_tot / step_s)))
    ds = L_tot / n_st

    def _add_card(center, u_vec, v_vec, hu, hv, mat_idx):
        _emit_leaf_quad(bm, uv_layer, center, u_vec, v_vec, hu, hv, mat_idx, rng)

    for k in range(n_st):
        s = (k + 0.5) * ds
        cx, cy, ux, uy = _pt_at(s)
        nx, ny = -uy, ux
        z0 = z_fn(cx, cy)
        wf = 1.0 + wild_variation * (0.26 * math.sin(s * 1.15 + 0.7) + 0.22 * (rng.random() * 2.0 - 1.0))
        hf = 1.0 + wild_variation * (0.46 * math.sin(s * 0.92 + 2.1) + 0.26 * (rng.random() * 2.0 - 1.0))
        w_s = max(0.72 * width, min(1.28 * width, width * wf))
        h_s = max(0.74 * height, min(1.28 * height, height * hf))
        U = Vector((ux, uy, 0.0))
        N = Vector((nx, ny, 0.0))
        C = Vector((cx, cy, z0))

        n_v = max(2, int(math.ceil(h_s / max(0.26, card_size * 0.68))))
        # 1) Outer skin: both sides across full height
        for side in (-1.0, 1.0):
            for iv in range(n_v):
                fra = (iv + 0.5) / n_v + rng.uniform(-0.08, 0.08)
                zh = h_s * max(0.08, min(0.95, fra))
                lat_jit = rng.uniform(-0.09, 0.09) * w_s if natural else rng.uniform(-0.03, 0.03) * w_s
                lat = side * w_s * 0.46 + lat_jit
                along_jit = rng.uniform(-0.12, 0.12) * card_size
                pos = C + U * along_jit + N * lat + UPV * zh
                yaw = rng.uniform(-0.62, 0.62) if natural else rng.uniform(-0.32, 0.32)
                cu = (U * math.cos(yaw) + N * math.sin(yaw)).normalized()
                cv_raw = UPV + N * (side * rng.uniform(-0.42, 0.42) * (1.3 if natural else 0.8)) + U * rng.uniform(-0.30, 0.30)
                cv = (cv_raw - cu * cv_raw.dot(cu)).normalized()
                hs_u = card_size * rng.uniform(0.44, 0.60)
                hs_v = card_size * rng.uniform(0.42, 0.58)
                _add_card(pos, cu, cv, hs_u, hs_v, leaf_mat_idx)

        # 2) Crown top card + shoulder cards breaking top edge
        pos_top = C + U * rng.uniform(-0.12, 0.12) * card_size + N * rng.uniform(-w_s * 0.24, w_s * 0.24) + UPV * (h_s + rng.uniform(-0.02, 0.04))
        ang = rng.uniform(0.0, math.tau)
        cu = Vector((math.cos(ang), math.sin(ang), rng.uniform(-0.22, 0.22))).normalized()
        cv_raw = Vector((-math.sin(ang), math.cos(ang), rng.uniform(-0.26, 0.26)))
        cv = (cv_raw - cu * cv_raw.dot(cu)).normalized()
        _add_card(pos_top, cu, cv, card_size * rng.uniform(0.46, 0.62), card_size * rng.uniform(0.44, 0.58), leaf_mat_idx)
        if natural or (k % 2 == 0):
            side_sh = -1.0 if (k % 4 < 2) else 1.0
            pos_sh = C + N * (side_sh * w_s * 0.34 + rng.uniform(-0.05, 0.05)) + U * rng.uniform(-0.12, 0.12) * card_size + UPV * (h_s * 0.92 + rng.uniform(-0.03, 0.04))
            yaw_sh = rng.uniform(-0.75, 0.75)
            cu_sh = (U * math.cos(yaw_sh) + N * math.sin(yaw_sh)).normalized()
            cv_sh_raw = UPV + N * (side_sh * rng.uniform(0.30, 0.85)) + U * rng.uniform(-0.3, 0.3)
            cv_sh = (cv_sh_raw - cu_sh * cv_sh_raw.dot(cu_sh)).normalized()
            _add_card(pos_sh, cu_sh, cv_sh, card_size * rng.uniform(0.42, 0.56), card_size * rng.uniform(0.40, 0.54), leaf_mat_idx)

        # 3) Inner darkened alpha-MASK leaf cards (longitudinal side backing + cross + diagonal)
        if inner_mat_idx is not None:
            # 3a) Cross-plane card perpendicular to hedge axis (blocks sightline through hedge)
            pos_cr = C + N * rng.uniform(-0.06, 0.06) + U * rng.uniform(-0.08, 0.08) + UPV * (h_s * 0.46)
            yaw_cr = rng.uniform(-0.28, 0.28)
            cu_cr = (N * math.cos(yaw_cr) - U * math.sin(yaw_cr)).normalized()
            cv_cr_raw = UPV + U * rng.uniform(-0.16, 0.16)
            cv_cr = (cv_cr_raw - cu_cr * cv_cr_raw.dot(cu_cr)).normalized()
            _add_card(pos_cr, cu_cr, cv_cr, w_s * 0.42, h_s * 0.46, inner_mat_idx)
            # 3b) Longitudinal darkened side backing every 2nd station on both sides
            if k % 2 == 0:
                for side_in in (-1.0, 1.0):
                    pos_in = C + N * (side_in * w_s * 0.27 + rng.uniform(-0.04, 0.04)) + U * rng.uniform(-0.10, 0.10) * card_size + UPV * (h_s * rng.uniform(0.36, 0.64))
                    cu_in = (U * math.cos(rng.uniform(-0.22, 0.22)) + N * math.sin(rng.uniform(-0.22, 0.22))).normalized()
                    cv_in_raw = UPV + N * (side_in * rng.uniform(-0.18, 0.18))
                    cv_in = (cv_in_raw - cu_in * cv_in_raw.dot(cu_in)).normalized()
                    _add_card(pos_in, cu_in, cv_in, card_size * rng.uniform(0.54, 0.68), card_size * rng.uniform(0.48, 0.62), inner_mat_idx)
            # 3c) Angled diagonal interior card every 3rd station
            if k % 3 == 0:
                pos_dg = C + N * rng.uniform(-w_s * 0.16, w_s * 0.16) + U * rng.uniform(-0.12, 0.12) * card_size + UPV * (h_s * rng.uniform(0.28, 0.68))
                ang_dg = rng.uniform(0.0, math.pi)
                cu_dg = (U * math.cos(ang_dg) + N * math.sin(ang_dg)).normalized()
                cv_dg_raw = UPV + U * rng.uniform(-0.45, 0.45) + N * rng.uniform(-0.25, 0.25)
                cv_dg = (cv_dg_raw - cu_dg * cv_dg_raw.dot(cu_dg)).normalized()
                _add_card(pos_dg, cu_dg, cv_dg, card_size * rng.uniform(0.42, 0.56), card_size * rng.uniform(0.42, 0.56), inner_mat_idx)

        # 4) Ground-hugging base skirt leaf card
        pos_sk = C + N * rng.uniform(-w_s * 0.44, w_s * 0.44) + U * rng.uniform(-0.12, 0.12) * card_size + UPV * max(0.10, h_s * rng.uniform(0.16, 0.30))
        side_sk = -1.0 if (k % 2 == 0) else 1.0
        cu_sk = (U * math.cos(rng.uniform(-0.4, 0.4)) + N * math.sin(rng.uniform(-0.4, 0.4))).normalized()
        cv_sk_raw = UPV * rng.uniform(0.55, 0.85) + N * (side_sk * rng.uniform(0.35, 0.75))
        cv_sk = (cv_sk_raw - cu_sk * cv_sk_raw.dot(cu_sk)).normalized()
        _add_card(pos_sk, cu_sk, cv_sk, card_size * rng.uniform(0.40, 0.52), card_size * rng.uniform(0.34, 0.46), leaf_mat_idx)

    # 5) Organic sprigs breaking top/side outline at random positions along length
    n_sprigs = int(round(n_st * (0.55 if wild_variation >= 0.15 else (0.32 if wild_variation >= 0.06 else 0.12))))
    for _ in range(n_sprigs):
        s = rng.uniform(0.0, L_tot)
        cx, cy, ux, uy = _pt_at(s)
        nx, ny = -uy, ux
        z0 = z_fn(cx, cy)
        U = Vector((ux, uy, 0.0))
        N = Vector((nx, ny, 0.0))
        side = -1.0 if rng.random() < 0.5 else 1.0
        pos = Vector((cx, cy, z0 + height * rng.uniform(0.56, 1.03))) + N * (side * width * rng.uniform(0.28, 0.45)) + U * rng.uniform(-0.16, 0.16)
        ang = rng.uniform(0.0, math.tau)
        tilt = rng.uniform(0.25, 0.85)
        cu = Vector((math.cos(ang), math.sin(ang), 0.0))
        cv = Vector((-math.sin(ang) * math.sin(tilt), math.cos(ang) * math.sin(tilt), math.cos(tilt))).normalized()
        _add_card(pos, cu, cv, card_size * rng.uniform(0.40, 0.56), card_size * rng.uniform(0.40, 0.56), leaf_mat_idx)

    # 6) Both true end caps (2 layers: outer leaf_mat + inner darkened inner_mat)
    n_cw = max(2, int(math.ceil(width / max(0.26, card_size * 0.60))))
    n_ch = max(2, int(math.ceil(height / max(0.30, card_size * 0.72))))
    for end_idx, sgn in ((0, -1.0), (-1, 1.0)):
        ex, ey, eux, euy = _pt_at(0.01 if end_idx == 0 else L_tot - 0.01)
        if end_idx == 0:
            ex, ey = clean[0]
            eux, euy = segs[0][2] - segs[0][0], segs[0][3] - segs[0][1]
            el = segs[0][4]
            eux, euy = eux / el, euy / el
        else:
            ex, ey = clean[-1]
            eux, euy = segs[-1][2] - segs[-1][0], segs[-1][3] - segs[-1][1]
            el = segs[-1][4]
            eux, euy = eux / el, euy / el
        ez = z_fn(ex, ey)
        Ue = Vector((eux, euy, 0.0))
        Ne = Vector((-euy, eux, 0.0))
        Ce = Vector((ex, ey, ez))
        for iw in range(n_cw):
            tw = ((iw + 0.5) / n_cw - 0.5) * width * 0.88
            for ih in range(n_ch):
                zh = (ih + 0.5) / n_ch * height * 0.94
                # Outer end card
                pos = Ce + Ue * (sgn * (0.04 + rng.uniform(0.0, 0.06))) + Ne * (tw + rng.uniform(-0.05, 0.05)) + UPV * (zh + rng.uniform(-0.05, 0.05))
                yaw = rng.uniform(-0.42, 0.42)
                cu = (Ne * math.cos(yaw) + Ue * math.sin(yaw)).normalized()
                cv_raw = UPV + Ue * (sgn * rng.uniform(-0.35, 0.35))
                cv = (cv_raw - cu * cv_raw.dot(cu)).normalized()
                _add_card(pos, cu, cv, card_size * rng.uniform(0.44, 0.60), card_size * rng.uniform(0.44, 0.60), leaf_mat_idx)
                # Inner darkened end card slightly inset
                if inner_mat_idx is not None:
                    pos_i = Ce - Ue * (sgn * rng.uniform(0.04, 0.10)) + Ne * (tw * 0.82 + rng.uniform(-0.04, 0.04)) + UPV * (zh + rng.uniform(-0.04, 0.04))
                    cu_i = (Ne * math.cos(yaw + 0.3) + Ue * math.sin(yaw + 0.3)).normalized()
                    cv_i = (UPV - cu_i * UPV.dot(cu_i)).normalized()
                    _add_card(pos_i, cu_i, cv_i, card_size * rng.uniform(0.46, 0.62), card_size * rng.uniform(0.46, 0.62), inner_mat_idx)

    # 7) Thin dark soil/bark mulch ribbon at ground contact (+0.024 m) when requested
    if mulch_mat_idx is not None and mulch_mat_idx >= 0:
        n_mq = max(1, int(math.ceil(L_tot / 2.2)))
        mw = width * (0.60 if wild_variation >= 0.15 else 0.68)
        prev_l = prev_r = None
        cum_m = 0.0
        prev_s = 0.0
        for mi in range(n_mq + 1):
            s = L_tot * mi / float(n_mq)
            cx, cy, ux, uy = _pt_at(min(L_tot - 1e-4, max(1e-4, s)))
            U = Vector((ux, uy, 0.0))
            N = Vector((-uy, ux, 0.0))
            pl = Vector((cx, cy, 0.0)) - N * (mw * 0.5)
            pr = Vector((cx, cy, 0.0)) + N * (mw * 0.5)
            zl = z_fn(pl.x, pl.y) + 0.024
            zr = z_fn(pr.x, pr.y) + 0.024
            pl.z = zl
            pr.z = zr
            if mi > 0:
                cum_m += max(0.2, s - prev_s)
                try:
                    va = bm.verts.new(prev_l)
                    vb = bm.verts.new(pr)
                    vc = bm.verts.new(prev_r)
                    vd = bm.verts.new(pl)
                    f = bm.faces.new((va, vb, vd, vc))
                    f.material_index = int(mulch_mat_idx)
                    u_sc = mw / 1.8
                    for lp, uv in zip(f.loops, [(0.0, prev_s / 1.8), (u_sc, prev_s / 1.8), (u_sc, s / 1.8), (0.0, s / 1.8)]):
                        lp[uv_layer].uv = uv
                except ValueError:
                    pass
            prev_l, prev_r = pl, pr
            prev_s = s


def add_organic_shrub_mound(
    bm, uv_layer, cx, cy, z0,
    radius_x=0.95, radius_y=0.85, height=1.15,
    leaf_mat_idx=1, inner_mat_idx=None, seed=101, card_size=0.58,
    mulch_mat_idx=None, z_ground_local=None, core_mat_idx=None,
):
    """
    True multi-lobe 3D botanical shrub mound built 100% from alphaMode=MASK leaf cards:
      - ZERO solid opaque cone/prism/box core geometry
      - Ground-hugging skirt ring + dense mid-outer + upper dome + crown cap + sprigs
      - Crossed darkened inner alpha-MASK leaf cards providing shaded interior depth
      - Optional thin dark soil/bark mulch disc at ground contact (+0.024 m)
    """
    rng = random.Random(seed)
    UPV = Vector((0.0, 0.0, 1.0))

    def _emit_card_xyz(pos, az, tilt_up, hs_u, hs_v, mat_idx, jitter_roll=0.0):
        az_r = az + jitter_roll
        n_out = Vector((
            math.cos(az_r) * math.cos(tilt_up),
            math.sin(az_r) * math.cos(tilt_up),
            math.sin(tilt_up),
        )).normalized()
        ref = UPV if abs(n_out.z) < 0.90 else Vector((1.0, 0.0, 0.0))
        cu = ref.cross(n_out).normalized()
        cv = n_out.cross(cu).normalized()
        _emit_leaf_quad(bm, uv_layer, pos, cu, cv, hs_u, hs_v, mat_idx, rng)

    k_sc = ((radius_x + radius_y) / 3.4) * (0.58 / max(0.32, float(card_size)))
    k_sc = max(0.55, min(2.2, k_sc))
    n_skirt = max(8, int(round(9.0 * k_sc)))
    n_mid = max(10, int(round(14.0 * k_sc)))
    n_upper = max(9, int(round(12.0 * k_sc)))
    n_crown = 5
    n_sprig = max(3, int(round(4.0 * k_sc)))
    n_inner = max(8, int(round(12.0 * k_sc)))

    # 1. Ground-hugging lower foliage skirt (cards right down to ground z0)
    for i in range(n_skirt):
        az = (i / float(n_skirt)) * math.tau + rng.uniform(-0.25, 0.25)
        rf = rng.uniform(0.50, 0.88)
        px = cx + math.cos(az) * radius_x * rf
        py = cy + math.sin(az) * radius_y * rf
        pz = z0 + height * rng.uniform(0.12, 0.34)
        _emit_card_xyz(
            Vector((px, py, pz)), az, rng.uniform(0.18, 0.56),
            card_size * rng.uniform(0.48, 0.64), card_size * rng.uniform(0.40, 0.56),
            leaf_mat_idx, jitter_roll=rng.uniform(-0.45, 0.45),
        )

    # 2. Mid-outer dome shell (dense overlapping foliage clusters)
    for i in range(n_mid):
        az = (i / float(n_mid)) * math.tau + rng.uniform(-0.32, 0.32)
        el = rng.uniform(0.18, 0.78)
        rf = rng.uniform(0.52, 0.86)
        px = cx + math.cos(az) * radius_x * rf * math.cos(el * 0.72)
        py = cy + math.sin(az) * radius_y * rf * math.cos(el * 0.72)
        pz = z0 + height * (0.28 + 0.58 * math.sin(el))
        _emit_card_xyz(
            Vector((px, py, pz)), az, el * rng.uniform(0.75, 1.15),
            card_size * rng.uniform(0.48, 0.64), card_size * rng.uniform(0.44, 0.60),
            leaf_mat_idx, jitter_roll=rng.uniform(-0.55, 0.55),
        )

    # 3. Upper dome shell
    for i in range(n_upper):
        az = (i / float(n_upper)) * math.tau + rng.uniform(-0.35, 0.35)
        el = rng.uniform(0.62, 1.35)
        rf = rng.uniform(0.30, 0.70)
        px = cx + math.cos(az) * radius_x * rf * math.cos(el)
        py = cy + math.sin(az) * radius_y * rf * math.cos(el)
        pz = z0 + height * (0.52 + 0.42 * math.sin(el))
        _emit_card_xyz(
            Vector((px, py, pz)), az, el * rng.uniform(0.80, 1.20),
            card_size * rng.uniform(0.46, 0.62), card_size * rng.uniform(0.42, 0.58),
            leaf_mat_idx, jitter_roll=rng.uniform(-0.50, 0.50),
        )

    # 4. Crown cap rosette blanketing apex
    for i in range(n_crown):
        az = rng.uniform(0.0, math.tau)
        rr = rng.uniform(0.0, 0.42)
        px = cx + math.cos(az) * radius_x * rr
        py = cy + math.sin(az) * radius_y * rr
        pz = z0 + height * rng.uniform(0.80, 0.96)
        _emit_card_xyz(
            Vector((px, py, pz)), az, rng.uniform(0.95, 1.38),
            card_size * rng.uniform(0.46, 0.60), card_size * rng.uniform(0.42, 0.56),
            leaf_mat_idx, jitter_roll=rng.uniform(-1.2, 1.2),
        )

    # 5. Organic sprig cards poking out of upper rim
    for i in range(n_sprig):
        az = (i / float(n_sprig)) * math.tau + rng.uniform(-0.4, 0.4)
        el = rng.uniform(0.45, 1.10)
        rf = rng.uniform(0.62, 0.98)
        px = cx + math.cos(az) * radius_x * rf * math.cos(el)
        py = cy + math.sin(az) * radius_y * rf * math.cos(el)
        pz = z0 + height * rng.uniform(0.62, 0.98)
        _emit_card_xyz(
            Vector((px, py, pz)), az, el + rng.uniform(-0.4, 0.4),
            card_size * rng.uniform(0.40, 0.54), card_size * rng.uniform(0.36, 0.50),
            leaf_mat_idx, jitter_roll=rng.uniform(-0.8, 0.8),
        )

    # 6. Darkened inner alpha-MASK leaf cards (crossed radial & upright planes for interior depth)
    if inner_mat_idx is not None:
        for i in range(n_inner):
            az = (i / float(n_inner)) * math.tau + rng.uniform(-0.3, 0.3)
            if i % 3 == 0:
                # Upright cross card centered in shrub interior
                rf = rng.uniform(0.0, 0.25)
                px = cx + math.cos(az) * radius_x * rf
                py = cy + math.sin(az) * radius_y * rf
                pz = z0 + height * rng.uniform(0.30, 0.56)
                cu = Vector((math.cos(az), math.sin(az), rng.uniform(-0.15, 0.15))).normalized()
                cv_raw = UPV + Vector((math.cos(az + 1.57), math.sin(az + 1.57), 0.0)) * rng.uniform(-0.25, 0.25)
                cv = (cv_raw - cu * cv_raw.dot(cu)).normalized()
                _emit_leaf_quad(
                    bm, uv_layer, Vector((px, py, pz)), cu, cv,
                    min(radius_x, radius_y) * rng.uniform(0.48, 0.66),
                    height * rng.uniform(0.28, 0.40),
                    inner_mat_idx, rng,
                )
            else:
                # Angled interior shell card
                el = rng.uniform(0.15, 1.05)
                rf = rng.uniform(0.18, 0.52)
                px = cx + math.cos(az) * radius_x * rf * math.cos(el)
                py = cy + math.sin(az) * radius_y * rf * math.cos(el)
                pz = z0 + height * (0.22 + 0.60 * math.sin(max(0.1, el)))
                _emit_card_xyz(
                    Vector((px, py, pz)), az, el * rng.uniform(0.6, 1.1),
                    card_size * rng.uniform(0.46, 0.60), card_size * rng.uniform(0.42, 0.58),
                    inner_mat_idx, jitter_roll=rng.uniform(-0.6, 0.6),
                )

    # 7. Optional thin dark soil/bark mulch disc at ground contact (+0.024 m)
    if mulch_mat_idx is not None and mulch_mat_idx >= 0 and z_ground_local is not None:
        n_seg = 8
        mrx, mry = radius_x * 0.52, radius_y * 0.52
        c_pt = Vector((cx, cy, z_ground_local + 0.024))
        ring = []
        for j in range(n_seg):
            a = j * math.tau / n_seg
            ring.append((math.cos(a) * mrx, math.sin(a) * mry))
        for j in range(n_seg):
            x0, y0 = ring[j]
            x1, y1 = ring[(j + 1) % n_seg]
            p0 = Vector((cx + x0, cy + y0, c_pt.z))
            p1 = Vector((cx + x1, cy + y1, c_pt.z))
            # Orient CCW when viewed from above (+Z): cross(p0-c, p1-c) must have +Z
            if x0 * y1 - y0 * x1 >= 0.0:
                tri_u = [c_pt, p0, p1]
                uvs = [(0.5, 0.5), (0.5 + x0 * 0.5, 0.5 + y0 * 0.5), (0.5 + x1 * 0.5, 0.5 + y1 * 0.5)]
            else:
                tri_u = [c_pt, p1, p0]
                uvs = [(0.5, 0.5), (0.5 + x1 * 0.5, 0.5 + y1 * 0.5), (0.5 + x0 * 0.5, 0.5 + y0 * 0.5)]
            try:
                vs = [bm.verts.new(p) for p in tri_u]
                f = bm.faces.new(vs)
                f.material_index = int(mulch_mat_idx)
                for lp, uv in zip(f.loops, uvs):
                    lp[uv_layer].uv = uv
            except ValueError:
                pass


# ==============================================================================
# GLB EXPORT + COMPACTION + ALPHA-MASK & PBR NORMAL VERIFICATION
# ==============================================================================
def _patch_glb_alpha_mask_and_audit(
    glb_path,
    mask_mat_prefixes=("UF2_PrivetLeaf", "UF2_PrivetInner", "UF2_ShrubLeaf", "UF2_ShrubInner", "UF2_AutumnLeaf", "UF2_AutumnInner", "UF2_StVOSigns"),
    blend_mat_prefixes=("UF2_WintergartenGlass", "UF2_BusShelterGlass"),
):
    """
    Ensure every botanical foliage & cutout sign material explicitly sets
    alphaMode='MASK', alphaCutoff=0.45, doubleSided=True, and every transparent
    architectural/shelter glass material explicitly sets alphaMode='BLEND' with low alpha,
    while reporting normalTexture & metallicRoughnessTexture counts.
    """
    with open(glb_path, "rb") as f:
        data = f.read()
    jlen = struct.unpack_from("<I", data, 12)[0]
    gltf = json.loads(data[20 : 20 + jlen].decode("utf-8"))
    bin_off = 20 + jlen
    bin_chunk = data[bin_off:]

    changed = False
    n_norm = 0
    n_mr = 0
    n_mask = 0
    n_blend = 0
    for m in gltf.get("materials", []):
        mn = m.get("name", "")
        if "normalTexture" in m:
            n_norm += 1
        pbr = m.setdefault("pbrMetallicRoughness", {})
        if "metallicRoughnessTexture" in pbr:
            n_mr += 1
        if any(mn.startswith(px) for px in mask_mat_prefixes):
            if m.get("alphaMode") != "MASK" or abs(float(m.get("alphaCutoff", 0.5)) - 0.45) > 0.01:
                m["alphaMode"] = "MASK"
                m["alphaCutoff"] = 0.45
                changed = True
            if mn.startswith(("UF2_PrivetLeaf", "UF2_PrivetInner", "UF2_ShrubLeaf", "UF2_ShrubInner", "UF2_AutumnLeaf", "UF2_AutumnInner")) and not m.get("doubleSided", False):
                m["doubleSided"] = True
                changed = True
            if "InnerDark" in mn:
                bcf = list(pbr.get("baseColorFactor", [1.0, 1.0, 1.0, 1.0]))
                if len(bcf) < 4:
                    bcf = [1.0, 1.0, 1.0, 1.0]
                if bcf[0] > 0.48 or bcf[1] > 0.48 or bcf[2] > 0.48:
                    # Multiplicative darkening factor for shaded interior foliage depth
                    bcf = [0.36, 0.38, 0.34, 1.0]
                    pbr["baseColorFactor"] = bcf
                    changed = True
            n_mask += 1
        elif any(mn.startswith(px) for px in blend_mat_prefixes):
            bcf = list(pbr.get("baseColorFactor", [0.72, 0.84, 0.88, 0.20]))
            if len(bcf) < 4:
                bcf = [0.72, 0.84, 0.88, 0.20]
            if bcf[3] > 0.32 or bcf[3] < 0.08:
                bcf[3] = 0.20
            pbr["baseColorFactor"] = bcf
            m["alphaMode"] = "BLEND"
            m["doubleSided"] = True
            if "alphaCutoff" in m:
                del m["alphaCutoff"]
            changed = True
            n_blend += 1
        # Enforce 0.0 emission everywhere!
        if "emissiveFactor" in m:
            if any(float(v) > 0.0 for v in m["emissiveFactor"]):
                m["emissiveFactor"] = [0.0, 0.0, 0.0]
                changed = True

    if changed:
        jbytes = json.dumps(gltf, separators=(",", ":"), ensure_ascii=True).encode("utf-8")
        while len(jbytes) % 4 != 0:
            jbytes += b" "
        total = 12 + 8 + len(jbytes) + len(bin_chunk)
        tmp = glb_path + ".tmp"
        with open(tmp, "wb") as f:
            f.write(struct.pack("<III", 0x46546C67, 2, total))
            f.write(struct.pack("<II", len(jbytes), 0x4E4F534A))
            f.write(jbytes)
            f.write(bin_chunk)
        os.replace(tmp, glb_path)

    return {"normal_mats": n_norm, "rough_mats": n_mr, "mask_mats": n_mask}


def export_uf2_glb(name, ab, mats, extra_stats=None, jpeg_quality=84, max_opaque_side=512, max_alpha_side=1024):
    obj = ab.to_object(name, mats)
    n_verts = len(obj.data.vertices)
    n_polys = len(obj.data.polygons)
    print(f"  [{name}] built {n_verts} verts, {n_polys} polys, {len(mats)} materials.")

    blend_path = os.path.join(EXPORT_DIR, f"{name}.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)

    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

    raw_glb = os.path.join(EXPORT_DIR, f"{name}_raw.glb")
    final_glb = os.path.join(GAME_LANDMARKS_DIR, f"{name}.glb")

    bpy.ops.export_scene.gltf(
        filepath=raw_glb,
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_apply=True,
    )

    # Try preferred quality first; if ever > 3.42 MiB, step down texture budget cleanly so strictly <= 3.45 MiB
    orig_sz, final_sz = 0, 0
    for op_s, al_s, jq in [
        (max_opaque_side, max_alpha_side, jpeg_quality),
        (384, min(768, max_alpha_side), min(78, jpeg_quality)),
        (256, 512, 74),
    ]:
        try:
            orig_sz, final_sz = fsu.compact_and_validate_glb(
                raw_glb, final_glb, max_mb=3.43,
                max_opaque_side=op_s, max_alpha_side=al_s, jpeg_quality=jq,
            )
            break
        except AssertionError:
            if op_s == 256:
                raise
    pbr_info = _patch_glb_alpha_mask_and_audit(final_glb)
    ok, rep = rc.validate_glb_hard_gates(final_glb, max_mib=3.45)
    print(
        f"  [{name}] {final_glb}: {rep['size_mib']:.3f} MiB (raw {orig_sz/1048576:.2f} MiB), "
        f"imgs={rep['image_count']}, normal_mats={pbr_info['normal_mats']}, rough_mats={pbr_info['rough_mats']}, "
        f"mask_mats={pbr_info['mask_mats']}, hard_gates_ok={ok}, errors={rep['errors']}"
    )
    assert ok, f"Hard gate failure for {name}: {rep['errors']}"
    out = {
        "id": name,
        "glb": final_glb,
        "blend": blend_path,
        "size_mib": rep["size_mib"],
        "verts": n_verts,
        "polys": n_polys,
        "materials": len(mats),
        "pbr": pbr_info,
        "hard_gates": rep,
    }
    if extra_stats:
        out.update(extra_stats)
    return out
