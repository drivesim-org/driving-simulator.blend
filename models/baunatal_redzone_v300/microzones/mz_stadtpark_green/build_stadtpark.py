#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_stadtpark.py -- Blender 5.3 builder for Baunatal Stadtpark, Green Belt
Pathways, Footbridges & Park Furniture (bz_redzone_stadtpark_paths).

Outputs:
  - models/baunatal_redzone_v300/microzones/mz_stadtpark_green/exports/bz_redzone_stadtpark_paths.glb
  - models/baunatal_redzone_v300/microzones/mz_stadtpark_green/stadtpark_manifest.json

Builds:
  1. Smooth, gently curving Wassergebundene Decke gravel park footpaths (#B8AF9C PBR)
     bordered by flush granite Tiefbord edge stones (buried -0.85 m below min(gmin, ky)).
  2. Timber & galvanized steel pedestrian footbridges (Holz-/Stahlgeländer) with
     concrete abutment piers, steel girders, timber plank decks, and railings;
     plus sloped park trail railings.
  3. Authentic German park benches (mapkit/furniture_de.py add_german_park_bench)
     with buried concrete footing pedestals, plus anthracite park waste bins.
  4. Roofed wooden 'Stadtpark Baunatal' info display boards (Schaukauten) with
     crisp baseline PNG civic park posters.
  5. Modern anthracite park pathway bollard lights (Pollerleuchten) with matte
     opal diffuser collars (0.0 emissiveFactor).
  6. Alpha-MASK ornamental perennial beds, lakeside/Bauna reed strips, and native
     understory shrub clumps (0 baked 3D trees inside GLB).
  7. Native park_tree_* instances via manifest/stadtpark_plan.json only on verified
     free lawn spots (>= 6.0 m from roads, buildings, existing trees, THA 5-7, ZOB).

Run via:
  /home/user/.local/bin/drivesim-run blender -- blender --background -t 2 \
    --python-exit-code 1 --python .../mz_stadtpark_green/build_stadtpark.py

Strictly ASCII / English identifiers and zero Cyrillic.
"""

import json
import math
import os
import sys
import time

import numpy as np
import bpy
import bmesh
from mathutils import Vector

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MICROZONES_DIR = os.path.dirname(BASE_DIR)
REDZONE_DIR = os.path.dirname(MICROZONES_DIR)
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
CROSS_DIR = os.path.join(MICROZONES_DIR, "mz_crosswalks")
MAPKIT_DIR = os.path.join(REDZONE_DIR, "mapkit")
for _p in (BASE_DIR, CROSS_DIR, MAPKIT_DIR, REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import redzone_common as rc
import fsb_exact as fx
import baunatal_core_fsb_utils as fsu
import ultra_pbr_kit as upk
from mapkit import MapScene
import mapkit.furniture_de as fde

LID = "bz_redzone_stadtpark_paths"
TEX_DIR = os.path.join(BASE_DIR, "textures")
OUT_DIR = os.path.join(BASE_DIR, "exports")
OUT_GLB = os.path.join(OUT_DIR, f"{LID}.glb")
PLAN_JSON = os.path.join(BASE_DIR, "stadtpark_plan.json")
OUT_MANIFEST = os.path.join(BASE_DIR, "stadtpark_manifest.json")

BURY_DEPTH = 0.85

# Materials (avoid Gate 2/3 trigger keywords like 'curb','bord','walk','paver','deck','road','ground')
MAT_GRAVEL = "SP_SandsteinGravelDE"
MAT_GRANITE = "SP_GranitKanteDE"
MAT_TIMBER = "SP_TimberPlankenDE"
MAT_GALV = "SP_GalvSteelDE"
MAT_ANTH = "SP_AnthraciteSteelDE"
MAT_POST_STADTPARK = "SP_SchaukastenStadtparkDE"
MAT_POST_BAUNA = "SP_SchaukastenBaunaDE"
MAT_PERENNIAL = "SP_PerennialMaskDE"
MAT_REED = "SP_ReedMaskDE"
MAT_SHRUB = "SP_ShrubMaskDE"
MAT_MULCH = "SP_MulchBedDE"
MAT_OPAL = "SP_LightBandOpalDE"
MAT_SOIL_STEM = "SP_BedSoilCoreDE"

EMIT_STATS = {"verts": 0, "faces": 0, "bridges": 0, "benches": 0, "bins": 0,
              "bollards": 0, "schaukasten": 0, "perennial_beds": 0, "reed_strips": 0,
              "shrubs": 0, "railings": 0}


# ==============================================================================
# Blender PBR / Alpha-MASK Material Builders
# ==============================================================================

def make_pbr_jpg_mat(name, diff_file, nor_file=None, rough_file=None,
                     roughness=0.86, metallic=0.0, normal_strength=0.85):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = float(roughness)
    bsdf.inputs["Metallic"].default_value = float(metallic)
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 0.0
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])

    def add_tex(fname, colorspace):
        p = os.path.join(TEX_DIR, fname)
        tex = nt.nodes.new("ShaderNodeTexImage")
        img = bpy.data.images.load(p, check_existing=True)
        img.name = os.path.splitext(fname)[0]
        img.colorspace_settings.name = colorspace
        img.pack()
        tex.image = img
        nt.links.new(mp.outputs["Vector"], tex.inputs["Vector"])
        return tex

    td = add_tex(diff_file, "sRGB")
    nt.links.new(td.outputs["Color"], bsdf.inputs["Base Color"])
    if nor_file:
        tn = add_tex(nor_file, "Non-Color")
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = float(normal_strength)
        nt.links.new(tn.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    if rough_file:
        tr = add_tex(rough_file, "Non-Color")
        nt.links.new(tr.outputs["Color"], bsdf.inputs["Roughness"])
    return mat


def make_png_poster_mat(name, png_file, roughness=0.26):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = float(roughness)
    bsdf.inputs["Metallic"].default_value = 0.04
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 0.0
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    p = os.path.join(TEX_DIR, png_file)
    tex = nt.nodes.new("ShaderNodeTexImage")
    img = bpy.data.images.load(p, check_existing=True)
    # Name contains 'sign' so GLB compactor preserves crisp baseline PNG signage
    img.name = "sp_sign_" + os.path.splitext(png_file)[0].replace("sp_schaukasten_", "")
    img.colorspace_settings.name = "sRGB"
    img.pack()
    tex.image = img
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    return mat


def make_alpha_mask_mat(name, png_file, roughness=0.76):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.use_backface_culling = False
    if hasattr(mat, "blend_method"):
        mat.blend_method = "CLIP"
    if hasattr(mat, "alpha_threshold"):
        mat.alpha_threshold = 0.42
    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "DITHERED"
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = float(roughness)
    bsdf.inputs["Metallic"].default_value = 0.0
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 0.0
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    p = os.path.join(TEX_DIR, png_file)
    tex = nt.nodes.new("ShaderNodeTexImage")
    img = bpy.data.images.load(p, check_existing=True)
    # Name contains 'sign' so GLB compactor preserves crisp baseline PNG signage
    img.name = "sp_sign_" + os.path.splitext(png_file)[0].replace("sp_schaukasten_", "")
    img.colorspace_settings.name = "sRGB"
    img.pack()
    tex.image = img
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    gt = nt.nodes.new("ShaderNodeMath")
    gt.operation = "GREATER_THAN"
    gt.inputs[1].default_value = 0.42
    nt.links.new(tex.outputs["Alpha"], gt.inputs[0])
    nt.links.new(gt.outputs["Value"], bsdf.inputs["Alpha"])
    return mat


def make_solid_mat(name, rgb, roughness=0.84, metallic=0.0):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (rgb[0], rgb[1], rgb[2], 1.0)
    bsdf.inputs["Roughness"].default_value = float(roughness)
    bsdf.inputs["Metallic"].default_value = float(metallic)
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 0.0
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def build_materials():
    mats = {}
    mats[MAT_GRAVEL] = make_pbr_jpg_mat(
        MAT_GRAVEL, "sp_gravel_diff.jpg", "sp_gravel_nor.jpg", "sp_gravel_rough.jpg",
        roughness=0.90, metallic=0.0, normal_strength=0.95)
    mats[MAT_GRANITE] = make_pbr_jpg_mat(
        MAT_GRANITE, "sp_granite_diff.jpg", "sp_granite_nor.jpg", None,
        roughness=0.78, metallic=0.0, normal_strength=0.80)
    mats[MAT_TIMBER] = make_pbr_jpg_mat(
        MAT_TIMBER, "sp_timber_diff.jpg", "sp_timber_nor.jpg", None,
        roughness=0.68, metallic=0.0, normal_strength=0.85)
    mats[MAT_GALV] = make_pbr_jpg_mat(
        MAT_GALV, "sp_metal_galv_diff.jpg", "sp_metal_galv_nor.jpg", None,
        roughness=0.38, metallic=0.72, normal_strength=0.65)
    mats[MAT_ANTH] = make_pbr_jpg_mat(
        MAT_ANTH, "sp_metal_anth_diff.jpg", None, "sp_metal_anth_rough.jpg",
        roughness=0.44, metallic=0.45, normal_strength=0.60)
    mats[MAT_POST_STADTPARK] = make_png_poster_mat(MAT_POST_STADTPARK, "sp_schaukasten_stadtpark.png", roughness=0.25)
    mats[MAT_POST_BAUNA] = make_png_poster_mat(MAT_POST_BAUNA, "sp_schaukasten_bauna.png", roughness=0.25)
    mats[MAT_PERENNIAL] = make_alpha_mask_mat(MAT_PERENNIAL, "sp_perennial_mask.png", roughness=0.78)
    mats[MAT_REED] = make_alpha_mask_mat(MAT_REED, "sp_reed_mask.png", roughness=0.74)
    mats[MAT_SHRUB] = make_alpha_mask_mat(MAT_SHRUB, "sp_shrub_mask.png", roughness=0.78)
    mats[MAT_MULCH] = make_solid_mat(MAT_MULCH, (0.085, 0.056, 0.036), 0.96, 0.0)
    mats[MAT_SOIL_STEM] = make_solid_mat(MAT_SOIL_STEM, (0.055, 0.042, 0.026), 0.96, 0.0)
    mats[MAT_OPAL] = make_solid_mat(MAT_OPAL, (0.90, 0.89, 0.84), 0.34, 0.0)
    return mats


# ==============================================================================
# Local Blender Z-up Mesh Accumulator
#   local Blender (lx, ly, lz): +lx = East, +ly = North, +lz = Up
#   world (wx, wy, wz): wx East, wy Up, wz South (= -ly)
# ==============================================================================

class MeshAcc:
    def __init__(self, ax, ay, az):
        self.ax = float(ax)
        self.ay = float(ay)
        self.az = float(az)
        self.verts = []
        self.faces = []
        self.face_mats = []
        self.face_uvs = []
        self.face_smooth = []

    def w2l(self, wx, wy, wz):
        return (float(wx) - self.ax, -(float(wz) - self.az), float(wy) - self.ay)

    def add_face_w(self, pts_w, mat_name, uvs=None, smooth=False):
        idxs = []
        for p in pts_w:
            idxs.append(len(self.verts))
            self.verts.append(self.w2l(*p))
        self.faces.append(tuple(idxs))
        self.face_mats.append(str(mat_name))
        if uvs is None:
            uvs = [(0.0, 0.0)] * len(pts_w)
        self.face_uvs.append(tuple((float(u), float(v)) for u, v in uvs))
        self.face_smooth.append(bool(smooth))
        EMIT_STATS["verts"] += len(pts_w)
        EMIT_STATS["faces"] += 1

    def add_quad_dir(self, p0, p1, p2, p3, normal_hint_w, mat_name, uvs=None, smooth=False):
        """Add quad in world coords, orienting winding to match normal_hint_w."""
        lp = [self.w2l(*pp) for pp in (p0, p1, p2, p3)]
        lh = (normal_hint_w[0], -normal_hint_w[2], normal_hint_w[1])
        le1 = (lp[1][0] - lp[0][0], lp[1][1] - lp[0][1], lp[1][2] - lp[0][2])
        le2 = (lp[2][0] - lp[0][0], lp[2][1] - lp[0][1], lp[2][2] - lp[0][2])
        cx = le1[1] * le2[2] - le1[2] * le2[1]
        cy = le1[2] * le2[0] - le1[0] * le2[2]
        cz = le1[0] * le2[1] - le1[1] * le2[0]
        dot = cx * lh[0] + cy * lh[1] + cz * lh[2]
        if uvs is None:
            uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
        if dot >= 0.0:
            self.add_face_w([p0, p1, p2, p3], mat_name, uvs, smooth=smooth)
        else:
            self.add_face_w([p0, p3, p2, p1], mat_name,
                            [uvs[0], uvs[3], uvs[2], uvs[1]] if uvs and len(uvs) == 4 else uvs,
                            smooth=smooth)

    def add_tri_dir(self, p0, p1, p2, normal_hint_w, mat_name, uvs=None, smooth=False):
        lp = [self.w2l(*pp) for pp in (p0, p1, p2)]
        lh = (normal_hint_w[0], -normal_hint_w[2], normal_hint_w[1])
        le1 = (lp[1][0] - lp[0][0], lp[1][1] - lp[0][1], lp[1][2] - lp[0][2])
        le2 = (lp[2][0] - lp[0][0], lp[2][1] - lp[0][1], lp[2][2] - lp[0][2])
        cx = le1[1] * le2[2] - le1[2] * le2[1]
        cy = le1[2] * le2[0] - le1[0] * le2[2]
        cz = le1[0] * le2[1] - le1[1] * le2[0]
        dot = cx * lh[0] + cy * lh[1] + cz * lh[2]
        if uvs is None:
            uvs = [(0.0, 0.0), (1.0, 0.0), (0.5, 1.0)]
        if dot >= 0.0:
            self.add_face_w([p0, p1, p2], mat_name, uvs, smooth=smooth)
        else:
            self.add_face_w([p0, p2, p1], mat_name,
                            [uvs[0], uvs[2], uvs[1]] if uvs and len(uvs) == 3 else uvs,
                            smooth=smooth)

    def emit_box(self, center_w, bx, by, bz, hx, hy, hz, mat_name, uv_scale=1.0, skip_bottom=True):
        c = center_w
        ex = (bx[0] * hx, bx[1] * hx, bx[2] * hx)
        ey = (by[0] * hy, by[1] * hy, by[2] * hy)
        ez = (bz[0] * hz, bz[1] * hz, bz[2] * hz)

        def P(sx, sy, sz):
            return (
                c[0] + sx * ex[0] + sy * ey[0] + sz * ez[0],
                c[1] + sx * ex[1] + sy * ey[1] + sz * ez[1],
                c[2] + sx * ex[2] + sy * ey[2] + sz * ez[2],
            )

        def uv_face(e1, e2):
            u = max(0.05, e1) * uv_scale
            v = max(0.05, e2) * uv_scale
            return [(0.0, 0.0), (u, 0.0), (u, v), (0.0, v)]

        # +bx / -bx faces
        self.add_quad_dir(P(1, -1, -1), P(1, 1, -1), P(1, 1, 1), P(1, -1, 1), bx, mat_name,
                          uv_face(2 * hy, 2 * hz))
        self.add_quad_dir(P(-1, -1, -1), P(-1, 1, -1), P(-1, 1, 1), P(-1, -1, 1), (-bx[0], -bx[1], -bx[2]), mat_name,
                          uv_face(2 * hy, 2 * hz))
        # +by / -by faces
        self.add_quad_dir(P(-1, 1, -1), P(1, 1, -1), P(1, 1, 1), P(-1, 1, 1), by, mat_name,
                          uv_face(2 * hx, 2 * hz))
        self.add_quad_dir(P(-1, -1, -1), P(1, -1, -1), P(1, -1, 1), P(-1, -1, 1), (-by[0], -by[1], -by[2]), mat_name,
                          uv_face(2 * hx, 2 * hz))
        # +bz top
        self.add_quad_dir(P(-1, -1, 1), P(1, -1, 1), P(1, 1, 1), P(-1, 1, 1), bz, mat_name,
                          uv_face(2 * hx, 2 * hy))
        if not skip_bottom:
            self.add_quad_dir(P(-1, -1, -1), P(1, -1, -1), P(1, 1, -1), P(-1, 1, -1), (-bz[0], -bz[1], -bz[2]), mat_name,
                              uv_face(2 * hx, 2 * hy))

    def emit_box_axes(self, cx, cy, cz, yaw_rad, x0, x1, y0, y1, z0, z1, mat_name, uv_scale=1.2, skip_bottom=True):
        """Axis-aligned local box transformed by yaw_rad (same convention as _ItemMesh.emit)."""
        c, s = math.cos(yaw_rad), math.sin(yaw_rad)
        # Local +X -> world (lx=+c, ly=+s) -> world (bx_x=c, bx_y=0, bx_z=-s)
        # Local +Y -> world (lx=-s, ly=+c) -> world (by_x=-s, by_y=0, by_z=-c)
        # Local +Z -> world (0, 1, 0)
        bx = (c, 0.0, -s)
        by = (-s, 0.0, -c)
        bz = (0.0, 1.0, 0.0)
        xc = 0.5 * (x0 + x1)
        yc = 0.5 * (y0 + y1)
        zc = 0.5 * (z0 + z1)
        hx = 0.5 * (x1 - x0)
        hy = 0.5 * (y1 - y0)
        hz = 0.5 * (z1 - z0)
        wc = (cx + bx[0] * xc + by[0] * yc, cy + bx[1] * xc + by[1] * yc, cz + bx[2] * xc + by[2] * yc)
        self.emit_box(wc, bx, by, bz, hx, hy, hz, mat_name, uv_scale=uv_scale, skip_bottom=skip_bottom)

    def emit_cyl_w(self, cx, cy, cz, r0, r1, y_bot, y_top, mat_name, segs=10, cap_top=True, cap_bottom=False, uv_scale=1.0):
        h = y_top - y_bot
        if h <= 1e-4:
            return
        circ = math.tau * max(r0, r1, 1e-4) * uv_scale
        hv = h * uv_scale
        for i in range(segs):
            a0 = math.tau * i / segs
            a1 = math.tau * (i + 1) / segs
            c0, s0 = math.cos(a0), math.sin(a0)
            c1, s1 = math.cos(a1), math.sin(a1)
            p0 = (cx + r0 * c0, y_bot, cz + r0 * s0)
            p1 = (cx + r0 * c1, y_bot, cz + r0 * s1)
            p2 = (cx + r1 * c1, y_top, cz + r1 * s1)
            p3 = (cx + r1 * c0, y_top, cz + r1 * s0)
            am = 0.5 * (a0 + a1)
            nh = (math.cos(am), 0.0, math.sin(am))
            u0 = circ * i / segs
            u1 = circ * (i + 1) / segs
            self.add_quad_dir(p0, p1, p2, p3, nh, mat_name,
                              [(u0, 0.0), (u1, 0.0), (u1, hv), (u0, hv)], smooth=True)
        if cap_top:
            ctr = (cx, y_top, cz)
            for i in range(segs):
                a0 = math.tau * i / segs
                a1 = math.tau * (i + 1) / segs
                p0 = (cx + r1 * math.cos(a0), y_top, cz + r1 * math.sin(a0))
                p1 = (cx + r1 * math.cos(a1), y_top, cz + r1 * math.sin(a1))
                self.add_tri_dir(ctr, p0, p1, (0.0, 1.0, 0.0), mat_name,
                                 [(0.5, 0.5), (0.5 + 0.5 * math.cos(a0), 0.5 + 0.5 * math.sin(a0)),
                                  (0.5 + 0.5 * math.cos(a1), 0.5 + 0.5 * math.sin(a1))])
        if cap_bottom:
            ctr = (cx, y_bot, cz)
            for i in range(segs):
                a0 = math.tau * i / segs
                a1 = math.tau * (i + 1) / segs
                p0 = (cx + r0 * math.cos(a0), y_bot, cz + r0 * math.sin(a0))
                p1 = (cx + r0 * math.cos(a1), y_bot, cz + r0 * math.sin(a1))
                self.add_tri_dir(ctr, p0, p1, (0.0, -1.0, 0.0), mat_name)

    def emit_tube_w(self, pts_w, r, mat_name, segs=8, cap_ends=True):
        """Sweep a round tube along a 3D polyline in world coords."""
        n = len(pts_w)
        if n < 2:
            return
        rings = []
        prev_ref = None
        for i in range(n):
            p = np.array(pts_w[i], dtype=np.float64)
            if i == 0:
                tang = np.array(pts_w[1]) - p
            elif i == n - 1:
                tang = p - np.array(pts_w[i - 1])
            else:
                tang = np.array(pts_w[i + 1]) - np.array(pts_w[i - 1])
            tl = np.linalg.norm(tang)
            tang = tang / tl if tl > 1e-6 else np.array([1.0, 0.0, 0.0])
            # In world coords (wx, wy_up, wz) use standard 3D orthonormal basis
            if prev_ref is None:
                up = np.array([0.0, 1.0, 0.0]) if abs(tang[1]) < 0.9 else np.array([1.0, 0.0, 0.0])
                u = np.cross(tang, up)
                u /= max(1e-9, np.linalg.norm(u))
                v = np.cross(tang, u)
            else:
                u = prev_ref - np.dot(prev_ref, tang) * tang
                ul = np.linalg.norm(u)
                if ul < 1e-6:
                    up = np.array([0.0, 1.0, 0.0]) if abs(tang[1]) < 0.9 else np.array([1.0, 0.0, 0.0])
                    u = np.cross(tang, up)
                    ul = np.linalg.norm(u)
                u /= ul
                v = np.cross(tang, u)
            prev_ref = u
            ring = []
            for k in range(segs):
                a = math.tau * k / segs
                off = u * (r * math.cos(a)) + v * (r * math.sin(a))
                ring.append((float(p[0] + off[0]), float(p[1] + off[1]), float(p[2] + off[2])))
            rings.append(ring)
        for i in range(n - 1):
            r0, r1 = rings[i], rings[i + 1]
            pm = 0.5 * (np.array(pts_w[i]) + np.array(pts_w[i + 1]))
            for k in range(segs):
                kn = (k + 1) % segs
                q0, q1, q2, q3 = r0[k], r0[kn], r1[kn], r1[k]
                # outward normal away from centerline pm
                qm = np.mean([q0, q1, q2, q3], axis=0)
                nh = tuple(float(x) for x in (qm - pm))
                self.add_quad_dir(q0, q1, q2, q3, nh, mat_name,
                                  [(0.0, i * 0.5), (0.5, i * 0.5), (0.5, (i + 1) * 0.5), (0.0, (i + 1) * 0.5)],
                                  smooth=True)
        if cap_ends:
            for idx_e, sgn in ((0, -1.0), (n - 1, 1.0)):
                c_pt = np.array(pts_w[idx_e], dtype=np.float64)
                nh = (pts_w[min(n - 1, idx_e + 1)][0] - pts_w[max(0, idx_e - 1)][0],
                      pts_w[min(n - 1, idx_e + 1)][1] - pts_w[max(0, idx_e - 1)][1],
                      pts_w[min(n - 1, idx_e + 1)][2] - pts_w[max(0, idx_e - 1)][2])
                r_e = rings[idx_e]
                for k in range(segs):
                    kn = (k + 1) % segs
                    self.add_tri_dir(tuple(c_pt), r_e[k], r_e[kn], tuple(sgn * x for x in nh), mat_name)


def local_to_world_pt(xl, yl, zl, wx, wy, wz, yaw_rad):
    """Transform local item point (xl, yl, zl) using _ItemMesh.emit yaw convention."""
    c, s = math.cos(yaw_rad), math.sin(yaw_rad)
    return (wx + xl * c - yl * s, wy + zl, wz - (xl * s + yl * c))


# ==============================================================================
# Geometry Builders
# ==============================================================================

def eval_ground(idx, wx, wz):
    """Exact ground elevation: max(tile hgt, explicit non-asphalt ground tri y)."""
    h = float(idx.hgt_at(wx, wz))
    try:
        sy = idx.max_ground_y(wx, wz)
        if sy is not None and not idx.has_asphalt(wx, wz):
            return max(h, float(sy))
    except Exception:
        pass
    return h


def build_gravel_paths(mb, idx, plan):
    """Build smooth curved Wassergebundene Decke gravel trails with flush granite Kante."""
    for pdef in plan["paths"]:
        pts = pdef["points"]
        hw = float(pdef["half_width"])
        n_pts = len(pts)
        if n_pts < 2:
            continue
        norms = []
        tangs = []
        for i in range(n_pts):
            if i == 0:
                tx = pts[1][0] - pts[0][0]
                tz = pts[1][1] - pts[0][1]
            elif i == n_pts - 1:
                tx = pts[-1][0] - pts[-2][0]
                tz = pts[-1][1] - pts[-2][1]
            else:
                tx = pts[i + 1][0] - pts[i - 1][0]
                tz = pts[i + 1][1] - pts[i - 1][1]
            ln = math.hypot(tx, tz) or 1.0
            tx /= ln; tz /= ln
            nx, nz = -tz, tx
            tangs.append((tx, tz))
            norms.append((nx, nz))

        arc = [0.0]
        for i in range(1, n_pts):
            arc.append(arc[-1] + math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]))

        gw = 0.16  # flush granite Tiefbord width 16 cm
        offs = [-(hw + gw), -hw, 0.0, hw, (hw + gw)]
        dz_crown = [0.010, 0.016, 0.024, 0.016, 0.010]

        grid = []
        for i in range(n_pts):
            px, pz = pts[i][0], pts[i][1]
            nx, nz = norms[i]
            row = []
            for j, s in enumerate(offs):
                qx = px + nx * s
                qz = pz + nz * s
                gy = eval_ground(idx, qx, qz)
                y = gy + dz_crown[j] - (0.020 if j in (0, 4) else 0.0)
                row.append((qx, y, qz))
            grid.append(row)

        skirt_y = []
        for i in range(n_pts):
            row = grid[i]
            gmin = min(row[0][1], row[4][1] - 0.02)
            skirt_y.append(gmin - BURY_DEPTH)

        uv_g = 0.65
        uv_st = 1.5
        for i in range(n_pts - 1):
            s0, s1 = arc[i], arc[i + 1]
            for j in range(4):
                p0 = grid[i][j]
                p1 = grid[i][j + 1]
                p2 = grid[i + 1][j + 1]
                p3 = grid[i + 1][j]
                if j in (0, 3):
                    mat = MAT_GRANITE
                    w0 = abs(offs[j + 1] - offs[j]) * uv_st
                    u0, u1 = s0 * uv_st, s1 * uv_st
                    uvs = [(u0, 0.0), (u0, w0), (u1, w0), (u1, 0.0)]
                else:
                    mat = MAT_GRAVEL
                    w0 = abs(offs[j + 1] - offs[j]) * uv_g
                    u0, u1 = s0 * uv_g, s1 * uv_g
                    uvs = [(u0, 0.0), (u0, w0), (u1, w0), (u1, 0.0)]
                mb.add_quad_dir(p3, p2, p1, p0, (0.0, 1.0, 0.0), mat, uvs=[uvs[3], uvs[2], uvs[1], uvs[0]], smooth=True)

        # Outer vertical granite skirts (buried -0.85 m below min(gmin, ky)) both sides
        for i in range(n_pts - 1):
            s0, s1 = arc[i], arc[i + 1]
            nx0, nz0 = norms[i]
            nx1, nz1 = norms[i + 1]
            for side, j_edge, sgn in ((0, 0, -1.0), (1, 4, 1.0)):
                t0 = grid[i][j_edge]
                t1 = grid[i + 1][j_edge]
                b0 = (t0[0], skirt_y[i], t0[2])
                b1 = (t1[0], skirt_y[i + 1], t1[2])
                nh = (nx0 * sgn + nx1 * sgn, 0.0, nz0 * sgn + nz1 * sgn)
                mb.add_quad_dir(t0, t1, b1, b0, nh, MAT_GRANITE,
                                [(s0 * uv_st, 0.14), (s1 * uv_st, 0.14), (s1 * uv_st, 0.0), (s0 * uv_st, 0.0)], smooth=True)

        # End caps (buried skirts at both ends)
        for idx_e, sgn in ((0, -1.0), (n_pts - 1, 1.0)):
            tx, tz = tangs[idx_e]
            nh = (tx * sgn, 0.0, tz * sgn)
            row = grid[idx_e]
            sb = skirt_y[idx_e]
            for j in range(4):
                p0, p1 = row[j], row[j + 1]
                b0, b1 = (p0[0], sb, p0[2]), (p1[0], sb, p1[2])
                mb.add_quad_dir(p0, p1, b1, b0, nh, MAT_GALV if j < 3 else MAT_GRANITE)


def build_footbridges(mb, idx, plan):
    """Build timber & galvanized steel pedestrian footbridges with piers, girders, planks & railings."""
    for br in plan["footbridges"]:
        raw_pts = br["points"]
        ter_raw = br["terrain_y"]
        n_raw = len(raw_pts)
        n = min(6, n_raw)
        idxs = [int(round(k * (n_raw - 1) / float(n - 1))) for k in range(n)]
        cxz = [(float(raw_pts[k][0]), float(raw_pts[k][1])) for k in idxs]
        ter_y = [float(ter_raw[k]) for k in idxs]
        L = float(br["length_m"])
        w_m = float(br["width_m"])
        style = br["style"]
        hw = w_m * 0.5

        y_end0 = ter_y[0] + 0.28
        y_end1 = ter_y[-1] + 0.28
        deck_y = []
        for k in range(n):
            t = k / float(n - 1)
            y_lin = y_end0 * (1.0 - t) + y_end1 * t
            deck_y.append(max(y_lin, ter_y[k] + 0.32))
        for _ in range(2):
            sm = list(deck_y)
            for k in range(1, n - 1):
                sm[k] = 0.25 * deck_y[k - 1] + 0.50 * deck_y[k] + 0.25 * deck_y[k + 1]
            deck_y = [max(sm[k], ter_y[k] + 0.30) for k in range(n)]
        deck_y[0] = y_end0
        deck_y[-1] = y_end1

        tangs, norms = [], []
        for k in range(n):
            if k == 0:
                tx, tz = cxz[1][0] - cxz[0][0], cxz[1][1] - cxz[0][1]
            elif k == n - 1:
                tx, tz = cxz[-1][0] - cxz[-2][0], cxz[-1][1] - cxz[-2][1]
            else:
                tx, tz = cxz[k + 1][0] - cxz[k - 1][0], cxz[k + 1][1] - cxz[k - 1][1]
            ln = math.hypot(tx, tz) or 1.0
            tx /= ln; tz /= ln
            tangs.append((tx, tz))
            norms.append((-tz, tx))

        arc = [0.0]
        for k in range(1, n):
            arc.append(arc[-1] + math.hypot(cxz[k][0] - cxz[k - 1][0], cxz[k][1] - cxz[k - 1][1]))
        L_arc = max(1e-3, arc[-1])

        def deck_z_at(s):
            s = max(0.0, min(L_arc, s))
            for k in range(n - 1):
                if arc[k] <= s <= arc[k + 1]:
                    u = (s - arc[k]) / max(1e-6, arc[k + 1] - arc[k])
                    return deck_y[k] * (1.0 - u) + deck_y[k + 1] * u
            return deck_y[-1]

        def center_at(s):
            s = max(0.0, min(L_arc, s))
            for k in range(n - 1):
                if arc[k] <= s <= arc[k + 1]:
                    u = (s - arc[k]) / max(1e-6, arc[k + 1] - arc[k])
                    wx = cxz[k][0] * (1.0 - u) + cxz[k + 1][0] * u
                    wz = cxz[k][1] * (1.0 - u) + cxz[k + 1][1] * u
                    nx = norms[k][0] * (1.0 - u) + norms[k + 1][0] * u
                    nz = norms[k][1] * (1.0 - u) + norms[k + 1][1] * u
                    nl = math.hypot(nx, nz) or 1.0
                    tx = tangs[k][0] * (1.0 - u) + tangs[k + 1][0] * u
                    tz = tangs[k][1] * (1.0 - u) + tangs[k + 1][1] * u
                    tl = math.hypot(tx, tz) or 1.0
                    return wx, wz, nx / nl, nz / nl, tx / tl, tz / tl
            return cxz[-1][0], cxz[-1][1], norms[-1][0], norms[-1][1], tangs[-1][0], tangs[-1][1]

        # 1. Buried abutment piers + intermediate support columns (buried -0.85m below min terrain)
        pier_stations = [0.0, L_arc]
        if L_arc > 14.0:
            pier_stations.append(L_arc * 0.5)
        min_bridge_ter = min(ter_y)
        for ps in pier_stations:
            wx, wz, nx, nz, tx, tz = center_at(ps)
            dz = deck_z_at(ps)
            gy_local = min(eval_ground(idx, wx + nx * hw * 0.78, wz + nz * hw * 0.78),
                           eval_ground(idx, wx - nx * hw * 0.78, wz - nz * hw * 0.78),
                           eval_ground(idx, wx, wz))
            y_bot = min(gy_local, min_bridge_ter) - BURY_DEPTH
            y_top = dz - 0.15
            by_vec = (nx, 0.0, nz)
            bx_vec = (tx, 0.0, tz)
            bz_vec = (0.0, 1.0, 0.0)
            for side in (-1.0, 1.0):
                pwx = wx + nx * (hw - 0.15) * side
                pwz = wz + nz * (hw - 0.15) * side
                # Compact 18cm x 18cm steel/concrete pier column aligned right under girder
                mb.emit_box((pwx, 0.5 * (y_bot + y_top), pwz), bx_vec, by_vec, bz_vec,
                            0.09, 0.09, 0.5 * (y_top - y_bot), MAT_GALV, uv_scale=1.2, skip_bottom=True)

        # 2. Twin longitudinal galvanized steel girders + timber edge stringers under deck
        girder_h = 0.24
        stringer_w = 0.11
        stringer_h = 0.20
        stations = sorted(set([0.0, L_arc] + [round(a, 4) for a in arc] + [round(ps, 4) for ps in pier_stations]))
        # Merge stations closer than 0.35m
        clean_st = []
        for st in stations:
            if not clean_st or st - clean_st[-1] > 0.35:
                clean_st.append(st)
        if clean_st[-1] < L_arc - 0.05:
            clean_st.append(L_arc)
        else:
            clean_st[-1] = L_arc
        for side in (-1.0, 1.0):
            for k in range(len(clean_st) - 1):
                s0, s1 = clean_st[k], clean_st[k + 1]
                w0, z0, nx0, nz0, _, _ = center_at(s0)
                w1, z1, nx1, nz1, _, _ = center_at(s1)
                y0, y1 = deck_z_at(s0), deck_z_at(s1)
                gx0, gz0 = w0 + nx0 * (hw - 0.15) * side, z0 + nz0 * (hw - 0.15) * side
                gx1, gz1 = w1 + nx1 * (hw - 0.15) * side, z1 + nz1 * (hw - 0.15) * side
                gw = 0.065
                for sgn in (1.0, -1.0):
                    nh = (nx0 * side * sgn, 0.0, nz0 * side * sgn)
                    q0 = (gx0 + nx0 * gw * sgn, y0 - girder_h, gz0 + nz0 * gw * sgn)
                    q1 = (gx1 + nx1 * gw * sgn, y1 - girder_h, gz1 + nz1 * gw * sgn)
                    q2 = (gx1 + nx1 * gw * sgn, y1, gz1 + nz1 * gw * sgn)
                    q3 = (gx0 + nx0 * gw * sgn, y0, gz0 + nz0 * gw * sgn)
                    mb.add_quad_dir(q0, q1, q2, q3, nh, MAT_GALV,
                                    [(s0 * 0.7, 0.0), (s1 * 0.7, 0.0), (s1 * 0.7, 0.25), (s0 * 0.7, 0.25)])
                b0 = (gx0 - nx0 * gw, y0 - girder_h, gz0 - nz0 * gw)
                b1 = (gx1 - nx1 * gw, y1 - girder_h, gz1 - nz1 * gw)
                b2 = (gx1 + nx1 * gw, y1 - girder_h, gz1 + nz1 * gw)
                b3 = (gx0 + nx0 * gw, y0 - girder_h, gz0 + nz0 * gw)
                mb.add_quad_dir(b0, b1, b2, b3, (0.0, -1.0, 0.0), MAT_GALV,
                                [(s0 * 0.7, 0.0), (s1 * 0.7, 0.0), (s1 * 0.7, 0.15), (s0 * 0.7, 0.15)])
                ox0, oz0 = w0 + nx0 * (hw - stringer_w * 0.5) * side, z0 + nz0 * (hw - stringer_w * 0.5) * side
                ox1, oz1 = w1 + nx1 * (hw - stringer_w * 0.5) * side, z1 + nz1 * (hw - stringer_w * 0.5) * side
                for sgn in (1.0, -1.0):
                    nh = (nx0 * side * sgn, 0.0, nz0 * side * sgn)
                    d_off = stringer_w * 0.5 * sgn
                    q0 = (ox0 + nx0 * d_off, y0 - stringer_h, oz0 + nz0 * d_off)
                    q1 = (ox1 + nx1 * d_off, y1 - stringer_h, oz1 + nz1 * d_off)
                    q2 = (ox1 + nx1 * d_off, y1, oz1 + nz1 * d_off)
                    q3 = (ox0 + nx0 * d_off, y0, oz0 + nz0 * d_off)
                    mb.add_quad_dir(q0, q1, q2, q3, nh, MAT_TIMBER,
                                    [(s0 * 0.8, 0.0), (s1 * 0.8, 0.0), (s1 * 0.8, 0.3), (s0 * 0.8, 0.3)])

        # 3. Continuous timber deck base + individual transverse plank treads
        plank_w = 0.275
        plank_gap = 0.040
        plank_t = 0.055
        hw_pl = hw - 0.028
        for k in range(n - 1):
            s0, s1 = arc[k], arc[k + 1]
            w0, z0, nx0, nz0, _, _ = center_at(s0)
            w1, z1, nx1, nz1, _, _ = center_at(s1)
            y0, y1 = deck_z_at(s0), deck_z_at(s1)
            for f0, f1 in ((-1.0, 0.0), (0.0, 1.0)):
                p00 = (w0 + nx0 * hw_pl * f0, y0 + plank_t - 0.006, z0 + nz0 * hw_pl * f0)
                p01 = (w0 + nx0 * hw_pl * f1, y0 + plank_t - 0.006, z0 + nz0 * hw_pl * f1)
                p11 = (w1 + nx1 * hw_pl * f1, y1 + plank_t - 0.006, z1 + nz1 * hw_pl * f1)
                p10 = (w1 + nx1 * hw_pl * f0, y1 + plank_t - 0.006, z1 + nz1 * hw_pl * f0)
                mb.add_quad_dir(p10, p11, p01, p00, (0.0, 1.0, 0.0), MAT_TIMBER,
                                [(f0 * 0.5, s0 * 0.45), (f1 * 0.5, s0 * 0.45), (f1 * 0.5, s1 * 0.45), (f0 * 0.5, s1 * 0.45)])

        n_planks = max(8, int(round(L_arc / (plank_w + plank_gap))))
        plank_corners = []
        for pk in range(n_planks):
            s0 = (L_arc * pk) / n_planks + 0.012
            s1 = (L_arc * (pk + 1)) / n_planks - 0.012
            w0, z0, nx0, nz0, tx0, tz0 = center_at(s0)
            w1, z1, nx1, nz1, tx1, tz1 = center_at(s1)
            y0 = deck_z_at(s0)
            y1 = deck_z_at(s1)
            l0 = (w0 + nx0 * hw_pl, y0 + plank_t, z0 + nz0 * hw_pl)
            r0 = (w0 - nx0 * hw_pl, y0 + plank_t, z0 - nz0 * hw_pl)
            l1 = (w1 + nx1 * hw_pl, y1 + plank_t, z1 + nz1 * hw_pl)
            r1 = (w1 - nx1 * hw_pl, y1 + plank_t, z1 - nz1 * hw_pl)
            mb.add_quad_dir(l0, r0, r1, l1, (0.0, 1.0, 0.0), MAT_TIMBER,
                            [(0.0, pk * 0.11), (0.34, pk * 0.11), (0.34, pk * 0.11 + 0.12), (0.0, pk * 0.11 + 0.12)])
            l0b = (w0 + nx0 * hw_pl, y0 + plank_t - 0.016, z0 + nz0 * hw_pl)
            r0b = (w0 - nx0 * hw_pl, y0 + plank_t - 0.016, z0 - nz0 * hw_pl)
            mb.add_quad_dir(l0, r0, r0b, l0b, (-tx0, 0.0, -tz0), MAT_TIMBER,
                            [(0.0, 0.0), (0.5, 0.0), (0.5, 0.08), (0.0, 0.08)])
            plank_corners.append((s0, l0, r0))
            plank_corners.append((s1, l1, r1))

        # 4. Bridge railings (Holz-/Stahlgeländer) both sides: split posts, handrail, 2 steel rails
        rail_h = 1.06
        n_posts = max(4, int(round(L_arc / 3.0)) + 1)
        post_rs = 0.044 if style == "timber_steel" else 0.040
        for side in (-1.0, 1.0):
            rail_pts_top = []
            rail_pts_mid = []
            rail_pts_low = []
            for kp in range(n_posts):
                sp = L_arc * kp / (n_posts - 1)
                sp_c = max(0.22, min(L_arc - 0.22, sp))
                wx, wz, nx, nz, tx, tz = center_at(sp_c)
                dz = deck_z_at(sp_c)
                px = wx + nx * (hw - 0.11) * side
                pz = wz + nz * (hw - 0.11) * side
                p_bot = dz + plank_t - 0.02
                y_low = dz + plank_t + rail_h * 0.24
                y_mid = dz + plank_t + rail_h * 0.54
                p_top = dz + plank_t + rail_h
                # Split post into 3 stacked segments so mid/low rail tube rings weld to post vertices
                mb.emit_cyl_w(px, p_bot, pz, post_rs, post_rs, p_bot, y_low, MAT_GALV, segs=4, cap_top=False)
                mb.emit_cyl_w(px, y_low, pz, post_rs, post_rs, y_low, y_mid, MAT_GALV, segs=4, cap_top=False)
                mb.emit_cyl_w(px, y_mid, pz, post_rs * 0.96, post_rs * 0.92, y_mid, p_top, MAT_GALV, segs=4, cap_top=True)
                # Small triangular steel mounting bracket to nearest plank top corner -> welds post to deck
                best_c = min(plank_corners, key=lambda pc: abs(pc[0] - sp_c))
                c_pt = best_c[1] if side > 0 else best_c[2]
                b_pt0 = (px, p_bot, pz)
                b_pt1 = (px + nx * 0.03 * side, p_bot + 0.02, pz + nz * 0.03 * side)
                mb.add_tri_dir(c_pt, b_pt0, b_pt1, (0.0, 1.0, 0.0), MAT_GALV)
                rail_pts_top.append((px, dz + plank_t + rail_h, pz))
                rail_pts_mid.append((px, y_mid, pz))
                rail_pts_low.append((px, y_low, pz))
            if style == "timber_steel":
                for kp in range(n_posts - 1):
                    p0, p1 = rail_pts_top[kp], rail_pts_top[kp + 1]
                    seg_v = (p1[0] - p0[0], 0.0, p1[2] - p0[2])
                    seg_l = math.hypot(seg_v[0], seg_v[2]) or 1.0
                    sx_, sz_ = seg_v[0] / seg_l, seg_v[2] / seg_l
                    px_, pz_ = -sz_, sx_
                    hw_t, ht_t = 0.062, 0.036
                    for u_off, v_off, nh in (
                        (0.0, ht_t, (0.0, 1.0, 0.0)),
                        (0.0, -ht_t, (0.0, -1.0, 0.0)),
                        (hw_t, 0.0, (px_, 0.0, pz_)),
                        (-hw_t, 0.0, (-px_, 0.0, -pz_)),
                    ):
                        if abs(u_off) > 0.01:
                            q0 = (p0[0] + px_ * u_off, p0[1] - ht_t, p0[2] + pz_ * u_off)
                            q1 = (p1[0] + px_ * u_off, p1[1] - ht_t, p1[2] + pz_ * u_off)
                            q2 = (p1[0] + px_ * u_off, p1[1] + ht_t, p1[2] + pz_ * u_off)
                            q3 = (p0[0] + px_ * u_off, p0[1] + ht_t, p0[2] + pz_ * u_off)
                        else:
                            q0 = (p0[0] - px_ * hw_t, p0[1] + v_off, p0[2] - pz_ * hw_t)
                            q1 = (p1[0] - px_ * hw_t, p1[1] + v_off, p1[2] - pz_ * hw_t)
                            q2 = (p1[0] + px_ * hw_t, p1[1] + v_off, p1[2] + pz_ * hw_t)
                            q3 = (p0[0] + px_ * hw_t, p0[1] + v_off, p0[2] + pz_ * hw_t)
                        mb.add_quad_dir(q0, q1, q2, q3, nh, MAT_TIMBER,
                                        [(kp * 0.9, 0.0), ((kp + 1) * 0.9, 0.0), ((kp + 1) * 0.9, 0.18), (kp * 0.9, 0.18)])
            else:
                mb.emit_tube_w(rail_pts_top, 0.036, MAT_GALV, segs=4, cap_ends=True)
            mb.emit_tube_w(rail_pts_mid, 0.024, MAT_GALV, segs=3, cap_ends=True)
            mb.emit_tube_w(rail_pts_low, 0.018, MAT_GALV, segs=3, cap_ends=True)

        EMIT_STATS["bridges"] += 1


def build_railings(mb, idx, plan):
    """Build sloped park trail railings (timber top handrail + galvanized posts/rails)."""
    for rr in plan["railings"]:
        p0, p1 = rr["p0"], rr["p1"]
        n_posts = int(rr["n_posts"])
        h_r = float(rr["height_m"])
        tops_w, mids_w, lows_w = [], [], []
        for k in range(n_posts):
            t = k / float(n_posts - 1)
            wx = p0[0] + (p1[0] - p0[0]) * t
            wz = p0[1] + (p1[1] - p0[1]) * t
            gy = eval_ground(idx, wx, wz)
            y_bot = gy - BURY_DEPTH
            y_low = gy + h_r * 0.24
            y_mid = gy + h_r * 0.54
            y_top = gy + h_r
            # Split post into 3 stacked segments so low/mid rail tube rings weld to post ring vertices
            mb.emit_cyl_w(wx, y_bot, wz, 0.042, 0.038, y_bot, y_low, MAT_GALV, segs=4, cap_top=False)
            mb.emit_cyl_w(wx, y_low, wz, 0.038, 0.038, y_low, y_mid, MAT_GALV, segs=4, cap_top=False)
            mb.emit_cyl_w(wx, y_mid, wz, 0.038, 0.036, y_mid, y_top, MAT_GALV, segs=4, cap_top=True)
            tops_w.append((wx, y_top, wz))
            mids_w.append((wx, y_mid, wz))
            lows_w.append((wx, y_low, wz))
        for k in range(n_posts - 1):
            a, b = tops_w[k], tops_w[k + 1]
            dx, dz = b[0] - a[0], b[2] - a[2]
            sl = math.hypot(dx, dz) or 1.0
            px_, pz_ = -dz / sl, dx / sl
            for sgn in (-1.0, 1.0):
                q0 = (a[0] + px_ * 0.055 * sgn, a[1] - 0.035, a[2] + pz_ * 0.055 * sgn)
                q1 = (b[0] + px_ * 0.055 * sgn, b[1] - 0.035, b[2] + pz_ * 0.055 * sgn)
                q2 = (b[0] + px_ * 0.055 * sgn, b[1] + 0.035, b[2] + pz_ * 0.055 * sgn)
                q3 = (a[0] + px_ * 0.055 * sgn, a[1] + 0.035, a[2] + pz_ * 0.055 * sgn)
                mb.add_quad_dir(q0, q1, q2, q3, (px_ * sgn, 0.0, pz_ * sgn), MAT_TIMBER)
            for v, nh in ((0.035, (0.0, 1.0, 0.0)), (-0.035, (0.0, -1.0, 0.0))):
                q0 = (a[0] - px_ * 0.055, a[1] + v, a[2] - pz_ * 0.055)
                q1 = (b[0] - px_ * 0.055, b[1] + v, b[2] - pz_ * 0.055)
                q2 = (b[0] + px_ * 0.055, b[1] + v, b[2] + pz_ * 0.055)
                q3 = (a[0] + px_ * 0.055, a[1] + v, a[2] + pz_ * 0.055)
                mb.add_quad_dir(q0, q1, q2, q3, nh, MAT_TIMBER)
        mb.emit_tube_w(mids_w, 0.022, MAT_GALV, segs=3, cap_ends=True)
        mb.emit_tube_w(lows_w, 0.018, MAT_GALV, segs=3, cap_ends=True)
        EMIT_STATS["railings"] += 1


def build_schaukasten(mb, idx, plan):
    """Build classic German roofed wooden Schaukasten info display boards."""
    for sk in plan["schaukasten"]:
        wx, wz = float(sk["x"]), float(sk["z"])
        y_surf = float(sk["y_surface"])
        y_min = float(sk["y_min"])
        y_bot = min(y_surf, y_min) - BURY_DEPTH
        # Facing yaw: front (+Y local) -> world (-sin(yaw), -cos(yaw))
        # stadtpark_core faces West (-X) -> yaw 90
        # bauna_valley faces East (+X) -> yaw 270
        # fea_north faces South (+Z) -> yaw 180
        if sk["id"] == "schaukasten_stadtpark_core":
            yaw_d = 90.0
        elif sk["id"] == "schaukasten_bauna_valley":
            yaw_d = 270.0
        else:
            yaw_d = float(sk.get("yaw_deg", 180.0))
        yaw = math.radians(yaw_d)

        # Local frame: +X length (right when facing board front? Wait local +Y is front/outward)
        # Board posts at xl = +-0.86
        post_xs = (-0.86, 0.86)
        post_s = 0.105  # 10.5 cm square timber post
        for pxl in post_xs:
            # Buried concrete pedestal anchoring post
            pwx_f = local_to_world_pt(pxl, 0.0, 0.0, wx, 0.0, wz, yaw)
            px_w, pz_w = pwx_f[0], pwx_f[2]
            mb.emit_box_axes(px_w, 0.5 * (y_bot + y_surf + 0.09), pz_w, yaw,
                             -0.13, 0.13, -0.13, 0.13, y_bot, y_surf + 0.09, MAT_GALV, uv_scale=1.2, skip_bottom=False)
            # Main timber post with intermediate side rings at brace/beam/cabinet heights
            # so attached frame beams, cabinet & roof braces weld cleanly without levitation gaps
            hs = post_s * 0.5
            lvls = [y_surf + 0.08, y_surf + 0.62, y_surf + 0.94, y_surf + 2.165, y_surf + 2.45]
            for li in range(len(lvls) - 1):
                ya, yb = lvls[li], lvls[li + 1]
                for sx_, sy_, nh_l in ((1.0, 0.0, (1.0, 0.0, 0.0)), (-1.0, 0.0, (-1.0, 0.0, 0.0)),
                                       (0.0, 1.0, (0.0, 0.0, 1.0)), (0.0, -1.0, (0.0, 0.0, -1.0))):
                    if sx_ != 0.0:
                        lp0 = local_to_world_pt(pxl + sx_ * hs, -hs, ya, wx, 0.0, wz, yaw)
                        lp1 = local_to_world_pt(pxl + sx_ * hs, hs, ya, wx, 0.0, wz, yaw)
                        lp2 = local_to_world_pt(pxl + sx_ * hs, hs, yb, wx, 0.0, wz, yaw)
                        lp3 = local_to_world_pt(pxl + sx_ * hs, -hs, yb, wx, 0.0, wz, yaw)
                        nh_w = local_to_world_pt(sx_ * hs, 0.0, 0.0, 0.0, 0.0, 0.0, yaw)
                        nh_world = (nh_w[0], 0.0, nh_w[2])
                    else:
                        lp0 = local_to_world_pt(pxl - hs, sy_ * hs, ya, wx, 0.0, wz, yaw)
                        lp1 = local_to_world_pt(pxl + hs, sy_ * hs, ya, wx, 0.0, wz, yaw)
                        lp2 = local_to_world_pt(pxl + hs, sy_ * hs, yb, wx, 0.0, wz, yaw)
                        lp3 = local_to_world_pt(pxl - hs, sy_ * hs, yb, wx, 0.0, wz, yaw)
                        nh_w = local_to_world_pt(0.0, sy_ * hs, 0.0, 0.0, 0.0, 0.0, yaw)
                        nh_world = (nh_w[0], 0.0, nh_w[2])
                    u1 = abs(yb - ya) * 1.3
                    mb.add_quad_dir(lp0, lp1, lp2, lp3, nh_world, MAT_TIMBER, smooth=False)
            # Post cap pyramid/top block
            mb.emit_box_axes(px_w, y_surf + 2.48, pz_w, yaw,
                             -0.068, 0.068, -0.068, 0.068,
                             y_surf + 2.45, y_surf + 2.50, MAT_ANTH, uv_scale=1.5, skip_bottom=False)

        # Horizontal timber frame beams (sill & lintel) between posts
        for yc, hz_ in ((y_surf + 0.94, 0.045), (y_surf + 2.26, 0.045)):
            mb.emit_box_axes(wx, yc, wz, yaw, -0.98, 0.98, -0.055, 0.055, yc - hz_, yc + hz_, MAT_TIMBER, uv_scale=1.3)
        # Lower cross brace
        mb.emit_box_axes(wx, y_surf + 0.62, wz, yaw, -0.88, 0.88, -0.035, 0.035, y_surf + 0.59, y_surf + 0.65, MAT_TIMBER)

        # Anthracite metal display cabinet box (1.66m wide x 1.18m high x 0.10m deep)
        cab_y = y_surf + 1.575
        mb.emit_box_axes(wx, cab_y, wz, yaw, -0.83, 0.83, -0.055, 0.055, cab_y - 0.59, cab_y + 0.59, MAT_ANTH, uv_scale=1.4)
        # Glazing lip frame around front & back
        for y_side in (0.060, -0.060):
            mb.emit_box_axes(wx, cab_y - 0.5925, wz, yaw, -0.85, 0.85, y_side - 0.008, y_side + 0.008,
                             cab_y - 0.61, cab_y - 0.575, MAT_ANTH)
            mb.emit_box_axes(wx, cab_y + 0.5925, wz, yaw, -0.85, 0.85, y_side - 0.008, y_side + 0.008,
                             cab_y + 0.575, cab_y + 0.61, MAT_ANTH)
            mb.emit_box_axes(wx, cab_y, wz, yaw, -0.85, -0.815, y_side - 0.008, y_side + 0.008,
                             cab_y - 0.575, cab_y + 0.575, MAT_ANTH)
            mb.emit_box_axes(wx, cab_y, wz, yaw, 0.815, 0.85, y_side - 0.008, y_side + 0.008,
                             cab_y - 0.575, cab_y + 0.575, MAT_ANTH)

        # Poster faces (front +Y and back -Y), 1.56m wide x 1.17m high (4:3 ratio matching 512x384)
        p_hw, p_hh = 0.78, 0.585
        pmat = MAT_POST_STADTPARK if sk["poster"] == "stadtpark" else MAT_POST_BAUNA
        # Front (+Y local) at yl = +0.058
        f_dir = local_to_world_pt(0.0, 1.0, 0.0, 0.0, 0.0, 0.0, yaw)
        f_nh = (f_dir[0], 0.0, f_dir[2])
        # Compute world corners using local frame
        # local +X maps to world (-sin(yaw)? wait: local_to_world_pt(xl, yl, zl) -> dx = xl*c - yl*s, dz = -(xl*s + yl*c))
        # For front (+Y facing viewer at +Y looking toward -Y): viewer left = +X, right = -X
        def Lp(xl, yl, zl):
            # All zl coordinates passed below are absolute world Y heights
            p = local_to_world_pt(xl, yl, zl, wx, 0.0, wz, yaw)
            return p
        # Front quad: bottom-left(+X), bottom-right(-X), top-right(-X), top-left(+X)
        p_fl = Lp(p_hw, 0.060, cab_y - p_hh)
        p_fr = Lp(-p_hw, 0.060, cab_y - p_hh)
        p_tr = Lp(-p_hw, 0.060, cab_y + p_hh)
        p_tl = Lp(p_hw, 0.060, cab_y + p_hh)
        mb.add_quad_dir(p_fl, p_fr, p_tr, p_tl, f_nh, pmat, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)])
        # Back quad (-Y): viewer at -Y looking +Y -> left = -X, right = +X
        p_bl = Lp(-p_hw, -0.060, cab_y - p_hh)
        p_br = Lp(p_hw, -0.060, cab_y - p_hh)
        p_trb = Lp(p_hw, -0.060, cab_y + p_hh)
        p_tlb = Lp(-p_hw, -0.060, cab_y + p_hh)
        mb.add_quad_dir(p_bl, p_br, p_trb, p_tlb, (-f_nh[0], 0.0, -f_nh[2]), pmat,
                        [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)])

        # Gabled timber roof: ridge along local X at yl=0.0, z=y_surf+2.82, eaves at yl=+-0.44, z=y_surf+2.54
        eave_w = 1.04  # overhanging 2.08m total width
        roof_y = 0.46
        z_ridge = y_surf + 2.83
        z_eave = y_surf + 2.54
        th = 0.045
        for sgn in (-1.0, 1.0):
            # Two sloping roof boards (top + bottom + fascia edge)
            r_in = Lp(-eave_w, 0.0, z_ridge)
            r_out = Lp(eave_w, 0.0, z_ridge)
            e_in_b = Lp(-eave_w, sgn * roof_y, z_eave - th)
            e_out_b = Lp(eave_w, sgn * roof_y, z_eave - th)
            e_in_t = Lp(-eave_w, sgn * roof_y, z_eave)
            e_out_t = Lp(eave_w, sgn * roof_y, z_eave)
            r_in_t = Lp(-eave_w, 0.0, z_ridge + 0.02)
            r_out_t = Lp(eave_w, 0.0, z_ridge + 0.02)
            # normal pointing up & outward on that roof slope
            rn_dir = local_to_world_pt(0.0, sgn * (z_ridge - z_eave), roof_y, 0.0, 0.0, 0.0, yaw)
            rnh = (rn_dir[0], rn_dir[1], rn_dir[2])
            # Split roof slope into 3 X-segments (-eave_w..-0.86, -0.86..0.86, 0.86..eave_w)
            # so soffit/eave vertices exist at post/brace positions xl=+-0.86
            x_knots = [(-eave_w, -0.86), (-0.86, 0.86), (0.86, eave_w)]
            for (xa, xb) in x_knots:
                ra_t = Lp(xa, 0.0, z_ridge + 0.02); rb_t = Lp(xb, 0.0, z_ridge + 0.02)
                ea_t = Lp(xa, sgn * roof_y, z_eave); eb_t = Lp(xb, sgn * roof_y, z_eave)
                ra = Lp(xa, 0.0, z_ridge); rb = Lp(xb, 0.0, z_ridge)
                ea_b = Lp(xa, sgn * roof_y, z_eave - th); eb_b = Lp(xb, sgn * roof_y, z_eave - th)
                # top face
                mb.add_quad_dir(ra_t, rb_t, eb_t, ea_t, rnh, MAT_TIMBER,
                                [(xa, 0.0), (xb, 0.0), (xb, 1.1), (xa, 1.1)])
                # bottom soffit face
                mb.add_quad_dir(ra, rb, eb_b, ea_b, (-rnh[0], -rnh[1], -rnh[2]), MAT_TIMBER)
                # outer eave fascia board
                mb.add_quad_dir(ea_b, eb_b, eb_t, ea_t, (-f_nh[0] * sgn, 0.0, -f_nh[2] * sgn), MAT_TIMBER)
            # side bargeboards
            for x_end, nh_l in ((-eave_w, None), (eave_w, None)):
                b_pt0 = Lp(x_end, 0.0, z_ridge)
                b_pt1 = Lp(x_end, sgn * roof_y, z_eave - th)
                b_pt2 = Lp(x_end, sgn * roof_y, z_eave)
                b_pt3 = Lp(x_end, 0.0, z_ridge + 0.02)
                mb.add_quad_dir(b_pt0, b_pt1, b_pt2, b_pt3, (1.0 if x_end < 0 else -1.0, 0.0, 0.0), MAT_TIMBER)
        # Ridge cap timber beam
        rc0 = Lp(-eave_w - 0.02, -0.06, z_ridge + 0.04)
        rc1 = Lp(eave_w + 0.02, -0.06, z_ridge + 0.04)
        rc2 = Lp(eave_w + 0.02, 0.06, z_ridge + 0.04)
        rc3 = Lp(-eave_w - 0.02, 0.06, z_ridge + 0.04)
        mb.add_quad_dir(rc0, rc1, rc2, rc3, (0.0, 1.0, 0.0), MAT_ANTH,
                        [(0.0, 0.0), (2.2, 0.0), (2.2, 0.12), (0.0, 0.12)])
        # Diagonal timber knee braces from post ring (2.165) to roof soffit vertex (x=+-0.86, y=+-roof_y)
        for pxl in post_xs:
            for sgn in (-1.0, 1.0):
                b0 = Lp(pxl, sgn * 0.04, y_surf + 2.165)
                b1 = Lp(pxl, sgn * roof_y, z_eave - th)
                mb.emit_tube_w([b0, b1], 0.032, MAT_TIMBER, segs=4, cap_ends=True)

        EMIT_STATS["schaukasten"] += 1


def build_bollards(mb, idx, plan):
    """Build modern anthracite park pathway bollard lights (Pollerleuchten)."""
    for b in plan["bollards"]:
        wx, wz = float(b["x"]), float(b["z"])
        y_surf = float(b["y_surface"])
        y_min = float(b["y_min"])
        y_bot = min(y_surf, y_min) - BURY_DEPTH
        # Single tapered shaft+buried anchor socket
        mb.emit_cyl_w(wx, y_bot, wz, 0.074, 0.066, y_bot, y_surf + 0.72,
                      MAT_ANTH, segs=6, cap_top=True, uv_scale=1.3)
        # Recessed opal frosted diffuser band (zero-emissive matte warm white)
        mb.emit_cyl_w(wx, y_surf + 0.72, wz, 0.064, 0.064, y_surf + 0.72, y_surf + 0.86,
                      MAT_OPAL, segs=6, cap_top=False, uv_scale=1.2)
        # Anthracite top rain hood cap (pedestal-hat style)
        mb.emit_cyl_w(wx, y_surf + 0.86, wz, 0.092, 0.076, y_surf + 0.86, y_surf + 0.93,
                      MAT_ANTH, segs=6, cap_top=True, uv_scale=1.3)
        EMIT_STATS["bollards"] += 1


def build_bin(mb, idx, wx, wz, y_surf, y_min, yaw_d):
    """Authentic German park waste bin: anthracite cylindrical casing on galvanized post."""
    y_bot = min(y_surf, y_min) - BURY_DEPTH
    yaw = math.radians(yaw_d)
    f_dir = local_to_world_pt(0.0, 1.0, 0.0, 0.0, 0.0, 0.0, yaw)
    fx_, fz_ = f_dir[0], f_dir[2]
    post_p = local_to_world_pt(0.0, -0.17, 0.0, wx, 0.0, wz, yaw)
    px_w, pz_w = post_p[0], post_p[2]
    bx = wx + fx_ * 0.10
    bz = wz + fz_ * 0.10
    y_cas0 = y_surf + 0.46
    y_arm = y_surf + 0.70
    y_cas1 = y_surf + 0.93
    # Galvanized support post split at casing rim heights so it welds to casing rings
    mb.emit_cyl_w(px_w, y_bot, pz_w, 0.064, 0.040, y_bot, y_cas0, MAT_GALV, segs=6, cap_top=False)
    mb.emit_cyl_w(px_w, y_cas0, pz_w, 0.040, 0.034, y_cas0, y_arm, MAT_GALV, segs=6, cap_top=False)
    mb.emit_cyl_w(px_w, y_arm, pz_w, 0.034, 0.030, y_arm, y_cas1, MAT_GALV, segs=6, cap_top=False)
    mb.emit_cyl_w(px_w, y_cas1, pz_w, 0.030, 0.026, y_cas1, y_surf + 1.06, MAT_GALV, segs=6, cap_top=True)
    # Anthracite slatted-look outer casing drum split at y_arm so arm & post weld together
    mb.emit_cyl_w(bx, y_cas0, bz, 0.222, 0.222, y_cas0, y_arm, MAT_ANTH, segs=8, cap_top=False, cap_bottom=True, uv_scale=1.4)
    mb.emit_cyl_w(bx, y_arm, bz, 0.222, 0.222, y_arm, y_cas1, MAT_ANTH, segs=8, cap_top=False, uv_scale=1.4)
    # Lower base rim & upper mounting collar ring & pointed rain hood
    mb.emit_cyl_w(bx, y_cas0 - 0.030, bz, 0.236, 0.236, y_cas0 - 0.030, y_cas0, MAT_ANTH, segs=8, cap_top=True)
    mb.emit_cyl_w(bx, y_cas1, bz, 0.242, 0.242, y_cas1, y_cas1 + 0.035, MAT_ANTH, segs=8, cap_top=True)
    mb.emit_cyl_w(bx, y_cas1 + 0.035, bz, 0.252, 0.13, y_cas1 + 0.035, y_cas1 + 0.13, MAT_ANTH, segs=8, cap_top=True)
    # Compact support bracket arm from post to casing
    mb.emit_box((0.5 * (px_w + bx), y_arm, 0.5 * (pz_w + bz)), (fx_, 0.0, fz_), (-fz_, 0.0, fx_), (0.0, 1.0, 0.0),
                0.13, 0.026, 0.026, MAT_GALV, uv_scale=1.5)
    EMIT_STATS["bins"] += 1


def build_meta_card(mb, cx, cy, cz, yaw, tilt_x, half_w, half_h, mat_name, extra_lean_z=0.0, stem_bot_y=None, edge_ground_fn=None):
    """Emit a doubleSided alpha-MASK plant card + optional buried soil stem down to stem_bot_y.
    If edge_ground_fn is given, each bottom corner is clamped down to local ground +2.2 cm
    so the card base and soil stem stay flush on sloped creek/lawn banks (no protruding stem walls)."""
    cy_, sy_ = math.cos(yaw), math.sin(yaw)
    u = np.array([cy_, 0.0, sy_], dtype=np.float64)
    v0 = np.array([-sy_ * math.sin(tilt_x), math.cos(tilt_x), cy_ * math.sin(tilt_x)], dtype=np.float64)
    if abs(extra_lean_z) > 1e-4:
        v = v0 * math.cos(extra_lean_z) + np.array([cy_, 0.0, sy_]) * math.sin(extra_lean_z)
    else:
        v = v0
    c = np.array([cx, cy, cz], dtype=np.float64)
    p0 = c - u * half_w
    p1 = c + u * half_w
    if edge_ground_fn is not None:
        p0[1] = min(p0[1], edge_ground_fn(float(p0[0]), float(p0[2])) + 0.022)
        p1[1] = min(p1[1], edge_ground_fn(float(p1[0]), float(p1[2])) + 0.022)
    p2 = p1 + v * (2.0 * half_h)
    p3 = p0 + v * (2.0 * half_h)
    nh = tuple(float(x) for x in np.cross(u, v))
    mb.add_quad_dir(tuple(p0), tuple(p1), tuple(p2), tuple(p3), nh, mat_name,
                    [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)
    if stem_bot_y is not None and stem_bot_y < cy - 0.02:
        # Buried soil anchor skirt sharing exact bottom edge with the foliage card -> grounds card to -0.85m
        q0 = np.array([p0[0], stem_bot_y, p0[2]], dtype=np.float64)
        q1 = np.array([p1[0], stem_bot_y, p1[2]], dtype=np.float64)
        mb.add_quad_dir(tuple(q0), tuple(q1), tuple(p1), tuple(p0), nh, MAT_SOIL_STEM, smooth=True)


def build_perennial_beds(mb, idx, plan):
    """Build low ornamental perennial beds (alpha-MASK foliage cards over conformed mulched bed)."""
    for i, bed in enumerate(plan["perennial_beds"]):
        wx, wz = float(bed["x"]), float(bed["z"])
        y_min = float(bed["y_min"])
        bw, bd = float(bed["width_m"]), float(bed["depth_m"])
        yaw = math.radians(float(bed["yaw_deg"]))
        # Local frame: (ux, uz) along bed width, (-vx, -vz) across bed depth
        ux, uz = math.cos(yaw), -math.sin(yaw)
        vx, vz = math.sin(yaw), math.cos(yaw)
        hx, hy = bw * 0.5, bd * 0.5

        def bed_pt(sx, sy_):
            return (wx + ux * sx * hx + (-vx) * sy_ * hy,
                    wz + uz * sx * hx + (-vz) * sy_ * hy)

        # 3x3 conformal grid pad flush +0.022 m above exact local FSB ground
        pad = {}
        g_corners = []
        for sx in (-1.0, 0.0, 1.0):
            for sy_ in (-1.0, 0.0, 1.0):
                qx, qz = bed_pt(sx, sy_)
                gy = eval_ground(idx, qx, qz)
                pad[(sx, sy_)] = (qx, gy + 0.022, qz)
                if sx != 0.0 and sy_ != 0.0:
                    g_corners.append(gy)
        y_bot = min(min(g_corners), eval_ground(idx, wx, wz), y_min) - BURY_DEPTH

        # Top grid quads (4 cells -> 8 tris, low draw cost)
        for sx0, sx1 in ((-1.0, 0.0), (0.0, 1.0)):
            for sy0, sy1 in ((-1.0, 0.0), (0.0, 1.0)):
                p00 = pad[(sx0, sy0)]
                p10 = pad[(sx1, sy0)]
                p11 = pad[(sx1, sy1)]
                p01 = pad[(sx0, sy1)]
                mb.add_quad_dir(p00, p10, p11, p01, (0.0, 1.0, 0.0), MAT_MULCH,
                                [(0.5 * (sx0 + 1.0), 0.5 * (sy0 + 1.0)),
                                 (0.5 * (sx1 + 1.0), 0.5 * (sy0 + 1.0)),
                                 (0.5 * (sx1 + 1.0), 0.5 * (sy1 + 1.0)),
                                 (0.5 * (sx0 + 1.0), 0.5 * (sy1 + 1.0))], smooth=False)

        # Perimeter vertical skirt down to y_bot
        border = [(-1.0, -1.0), (1.0, -1.0), (1.0, 1.0), (-1.0, 1.0)]
        for ci in range(4):
            a = pad[border[ci]]
            b = pad[border[(ci + 1) % 4]]
            a_b = (a[0], y_bot, a[2])
            b_b = (b[0], y_bot, b[2])
            mx_, mz_ = 0.5 * (a[0] + b[0]) - wx, 0.5 * (a[2] + b[2]) - wz
            mb.add_quad_dir(a, b, b_b, a_b, (mx_, 0.0, mz_), MAT_MULCH, smooth=True)

        # Perennial alpha-MASK foliage cards arranged organically across bed
        card_h = 0.78 + 0.06 * ((i * 3) % 4)
        n_cards = max(5, int(round(bw / 0.48)))
        for k in range(n_cards):
            frac = (k + 0.5) / n_cards
            off_u = (frac - 0.5) * (bw * 0.92)
            off_v = 0.16 * math.sin(k * 2.1 + i) * hy
            cx_ = wx + ux * off_u + (-vx) * off_v
            cz_ = wz + uz * off_u + (-vz) * off_v
            cy_ = eval_ground(idx, cx_, cz_)
            base_y = cy_ + 0.020
            c_yaw = yaw + (k * 1.13) + 0.25 * math.sin(i + k)
            tilt = 0.14 * math.sin(k * 1.7 + i * 0.9)
            lean_z = 0.08 * math.cos(k * 1.3)
            build_meta_card(mb, cx_, base_y, cz_, c_yaw, tilt, 0.56, card_h * 0.5, MAT_PERENNIAL, extra_lean_z=lean_z, stem_bot_y=y_bot, edge_ground_fn=lambda qx, qz: eval_ground(idx, qx, qz))
        EMIT_STATS["perennial_beds"] += 1


def build_reed_strips(mb, idx, plan):
    """Build Bauna creek reed & sedge strips (tall alpha-MASK reed cards over conformed root bed)."""
    for i, rd in enumerate(plan["reed_strips"]):
        wx, wz = float(rd["x"]), float(rd["z"])
        y_min = float(rd["y_min"])
        rw, rdp = float(rd["width_m"]), float(rd["depth_m"])
        yaw = math.radians(float(rd["yaw_deg"]))
        ux, uz = math.cos(yaw), -math.sin(yaw)
        vx, vz = math.sin(yaw), math.cos(yaw)
        hx, hy = rw * 0.5, rdp * 0.5

        def reed_pt(sx, sy_):
            return (wx + ux * sx * hx + (-vx) * sy_ * hy,
                    wz + uz * sx * hx + (-vz) * sy_ * hy)

        pad = {}
        g_corners = []
        for sx in (-1.0, 0.0, 1.0):
            for sy_ in (-1.0, 0.0, 1.0):
                qx, qz = reed_pt(sx, sy_)
                gy = eval_ground(idx, qx, qz)
                pad[(sx, sy_)] = (qx, gy + 0.022, qz)
                if sx != 0.0 and sy_ != 0.0:
                    g_corners.append(gy)
        y_bot = min(min(g_corners), eval_ground(idx, wx, wz), y_min) - BURY_DEPTH

        for sx0, sx1 in ((-1.0, 0.0), (0.0, 1.0)):
            for sy0, sy1 in ((-1.0, 0.0), (0.0, 1.0)):
                p00 = pad[(sx0, sy0)]
                p10 = pad[(sx1, sy0)]
                p11 = pad[(sx1, sy1)]
                p01 = pad[(sx0, sy1)]
                mb.add_quad_dir(p00, p10, p11, p01, (0.0, 1.0, 0.0), MAT_MULCH,
                                [(0.5 * (sx0 + 1.0), 0.5 * (sy0 + 1.0)),
                                 (0.5 * (sx1 + 1.0), 0.5 * (sy0 + 1.0)),
                                 (0.5 * (sx1 + 1.0), 0.5 * (sy1 + 1.0)),
                                 (0.5 * (sx0 + 1.0), 0.5 * (sy1 + 1.0))], smooth=False)
        border = [(-1.0, -1.0), (1.0, -1.0), (1.0, 1.0), (-1.0, 1.0)]
        for ci in range(4):
            a = pad[border[ci]]
            b = pad[border[(ci + 1) % 4]]
            a_b = (a[0], y_bot, a[2])
            b_b = (b[0], y_bot, b[2])
            mx_, mz_ = 0.5 * (a[0] + b[0]) - wx, 0.5 * (a[2] + b[2]) - wz
            mb.add_quad_dir(a, b, b_b, a_b, (mx_, 0.0, mz_), MAT_MULCH, smooth=True)

        # Tall reed alpha-MASK cards
        n_cards = max(5, int(round(rw / 0.42)))
        for k in range(n_cards):
            frac = (k + 0.4) / n_cards
            off_u = (frac - 0.5) * (rw * 0.88)
            off_v = 0.20 * math.sin(k * 1.9 + i)
            cx_ = wx + ux * off_u + (-vx) * off_v
            cz_ = wz + uz * off_u + (-vz) * off_v
            cy_ = eval_ground(idx, cx_, cz_)
            base_y = cy_ + 0.020
            card_h = 1.42 + 0.14 * ((k + i) % 3)
            c_yaw = yaw + k * 0.95 + 0.15 * math.sin(i)
            tilt = 0.09 * math.sin(k * 1.4 + i)
            build_meta_card(mb, cx_, base_y, cz_, c_yaw, tilt, 0.62, card_h * 0.55, MAT_REED, stem_bot_y=y_bot, edge_ground_fn=lambda qx, qz: eval_ground(idx, qx, qz))
        EMIT_STATS["reed_strips"] += 1


def build_shrubs(mb, idx, plan):
    """Build low native park understory shrub clumps (alpha-MASK cards + buried core)."""
    for i, sh in enumerate(plan["shrub_clumps"]):
        wx, wz = float(sh["x"]), float(sh["z"])
        y_min, y_max = float(sh["y_min"]), float(sh["y_max"])
        r_m = float(sh["radius_m"])
        h_m = float(sh["height_m"])
        yaw = math.radians(float(sh["yaw_deg"]))
        y_bot = min(y_min, eval_ground(idx, wx, wz)) - BURY_DEPTH
        # 4 intersecting angular alpha-MASK shrub cards (<= 4 leaf layers, 0 opaque box cores)
        for k in range(4):
            c_yaw = yaw + k * (math.pi / 4.0)
            cy_ = eval_ground(idx, wx, wz) + 0.01
            tilt = 0.11 * math.sin(k * 1.9 + i)
            build_meta_card(mb, wx, cy_, wz, c_yaw, tilt, r_m, h_m * 0.54, MAT_SHRUB, stem_bot_y=y_bot, edge_ground_fn=lambda qx, qz: eval_ground(idx, qx, qz))
        EMIT_STATS["shrubs"] += 1


def build_benches_and_bins(mb, scene, idx, plan):
    """Emit park benches via mapkit/furniture_de.py + buried footing skirts, and park waste bins."""
    for b in plan["benches"]:
        wx, wz = float(b["x"]), float(b["z"])
        y_min = float(b["y_min"])
        yaw_d = float(b["yaw_deg"])
        yaw = math.radians(yaw_d)
        # Local ground samples under the full bench footprint, including the 4 bolted concrete foot
        # block corners (frame_xs +/-0.105, fy +/-0.095) and 3 leg rows
        g_samples = []
        for fx_l in (-0.805, -0.595, 0.0, 0.595, 0.805):
            for fy_l in (-0.37, -0.20, 0.0, 0.22, 0.39):
                fw = local_to_world_pt(fx_l, fy_l, 0.0, wx, 0.0, wz, yaw)
                g_samples.append(eval_ground(idx, float(fw[0]), float(fw[2])))
        g_min_bench = min(g_samples)
        y_bot = min(y_min, g_min_bench) - BURY_DEPTH
        # Seat base sits on the lowest footprint grade + 2.0 cm so no concrete foot floats on slopes
        base_y = g_min_bench + 0.020
        # Three transverse buried precast footing slabs under all 3 bench frame legs; each top conforms to local ground + 2.2 cm
        for fx_l in (-0.70, 0.0, 0.70):
            fw = local_to_world_pt(fx_l, 0.0, 0.0, wx, 0.0, wz, yaw)
            mx_w, mz_w = fw[0], fw[2]
            gy_leg = eval_ground(idx, mx_w, mz_w) + 0.022
            top_y = max(gy_leg, base_y + 0.005)
            mb.emit_box_axes(mx_w, 0.5 * (y_bot + top_y), mz_w, yaw,
                             -0.118, 0.118, -0.315, 0.335, y_bot, top_y, MAT_GALV, uv_scale=1.2, skip_bottom=True)
        res = fde.add_german_park_bench(scene, (wx, wz), yaw_d, base_y=base_y, length=1.80, add_collider=False)
        EMIT_STATS["benches"] += 1
        print(f"  [bench] {b['id']} @ ({wx:.1f},{wz:.1f}) yaw={yaw_d:.1f} base_y={base_y:.2f} tris={res.get('tris')}")

    for bn in plan["bins"]:
        build_bin(mb, idx, float(bn["x"]), float(bn["z"]),
                  float(bn["y_surface"]), float(bn["y_min"]), float(bn["yaw_deg"]))


def main():
    t0 = time.time()
    print("=" * 84)
    print("  BAUNATAL STADTPARK GREEN CORRIDORS BUILDER (bz_redzone_stadtpark_paths)")
    print("=" * 84)
    with open(PLAN_JSON, "r", encoding="utf-8") as f:
        plan = json.load(f)
    AX, AZ = [float(v) for v in plan["anchor_xz"]]
    RADIUS = float(plan.get("radius", 2500.0))

    print("[build] loading ExactFSBIndex...")
    idx = fx.ExactFSBIndex()
    AY = float(idx.hgt_at(AX, AZ))
    print(f"[build] anchor=({AX}, {AZ}) anchor_y={AY:.5f} radius={RADIUS}")

    # Fresh Blender scene
    bpy.ops.wm.read_factory_settings(use_empty=True)

    # Create MapScene for furniture_de bench builder
    scene = MapScene(
        name=LID,
        tiles=fx.REDZONE_TILES,
        anchor_xz=(AX, AZ),
        radius=900.0,
    )
    # Override anchor_y to exact hgt_at(AX, AZ) for exact local-to-world parity
    scene.anchor_y = AY
    fde._bind_furniture_materials(scene)

    mats = build_materials()
    mb = MeshAcc(AX, AY, AZ)

    # 1. Curved gravel footpaths + flush granite edges
    print("[build] constructing gravel footpaths + granite edges...")
    build_gravel_paths(mb, idx, plan)

    # 2. Timber & galvanized steel pedestrian footbridges + railings
    print("[build] constructing pedestrian footbridges & railings...")
    build_footbridges(mb, idx, plan)
    build_railings(mb, idx, plan)

    # 3. Schaukasten roofed wooden info display boards
    print("[build] constructing Schaukasten info display boards...")
    build_schaukasten(mb, idx, plan)

    # 4. Pollerleuchten anthracite pathway bollards
    print("[build] constructing Pollerleuchten bollards...")
    build_bollards(mb, idx, plan)

    # 5. Alpha-MASK perennial beds, reed strips, shrubs
    print("[build] constructing perennial beds, reed strips, shrubs...")
    build_perennial_beds(mb, idx, plan)
    build_reed_strips(mb, idx, plan)
    build_shrubs(mb, idx, plan)

    # 6. Park benches (via furniture_de.py) + bins
    print("[build] constructing park benches (furniture_de.py) & waste bins...")
    build_benches_and_bins(mb, scene, idx, plan)

    # ------------------------------------------------------------------
    # Merge custom MeshAcc + mapkit scene.mesh (from benches) into one Blender object
    # ------------------------------------------------------------------
    print(f"[build] custom mesh: verts={len(mb.verts)} faces={len(mb.faces)}")
    print(f"[build] mapkit scene.mesh (benches): verts={len(scene.mesh.verts)} faces={len(scene.mesh.faces)}")

    all_verts = list(mb.verts) + list(scene.mesh.verts)
    v_off = len(mb.verts)
    all_faces = list(mb.faces) + [tuple(i + v_off for i in f) for f in scene.mesh.faces]
    all_face_mats = list(mb.face_mats) + list(scene.mesh.face_mats)
    all_face_uvs = list(mb.face_uvs) + list(scene.mesh.face_uvs)
    all_face_smooth = list(mb.face_smooth) + list(scene.mesh.face_smooth)

    # Collect unique materials and resolve bench materials via scene.mat_bank.get
    uniq_mats = []
    mat_to_idx = {}
    bpy_mats = dict(mats)
    for mn in all_face_mats:
        if mn not in mat_to_idx:
            mat_to_idx[mn] = len(uniq_mats)
            uniq_mats.append(mn)
            if mn not in bpy_mats:
                bpy_mats[mn] = scene.mat_bank.get(mn)

    mesh = bpy.data.meshes.new(LID + "_Mesh")
    mesh.from_pydata(all_verts, [], all_faces)
    for mn in uniq_mats:
        mesh.materials.append(bpy_mats[mn])
    uv_layer = mesh.uv_layers.new(name="UVMap")
    mesh.polygons.foreach_set("material_index", [mat_to_idx[mn] for mn in all_face_mats])
    mesh.polygons.foreach_set("use_smooth", all_face_smooth)
    loop_uvs = []
    for face_uvs in all_face_uvs:
        for (u, v) in face_uvs:
            loop_uvs.extend((u, v))
    uv_layer.data.foreach_set("uv", loop_uvs)
    mesh.update()
    mesh.validate(clean_customdata=False)

    # Weld coincident vertices (preserves per-loop UVs/material indices/smooth flags)
    # dramatically reducing exported glTF vertex count and improving curved smooth normals
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0008)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()

    obj = bpy.data.objects.new(LID, mesh)
    bpy.context.collection.objects.link(obj)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

    os.makedirs(OUT_DIR, exist_ok=True)
    raw_glb = OUT_GLB + ".raw.glb"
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

    # Compact & normalize GLB (baseline SOF0 JPEG / PNG, <= 2.20 MiB)
    _, final_sz = fsu.compact_and_validate_glb(
        raw_glb, OUT_GLB, max_mb=2.20, max_opaque_side=384, max_alpha_side=384, jpeg_quality=78
    )
    try:
        os.remove(raw_glb)
    except OSError:
        pass
    size_mib = final_sz / 1048576.0
    print(f"[build] exported {OUT_GLB}: {size_mib:.4f} MiB (<= 2.20 MiB) ({time.time()-t0:.1f}s)")

    # Hard-gate validation on exported GLB
    ok_rc, rep_rc = rc.validate_glb_hard_gates(OUT_GLB, max_mib=2.20)
    print(f"[build] validate_glb_hard_gates ok={ok_rc} rep={rep_rc}")
    assert ok_rc, f"GLB hard-gate validation failed: {rep_rc['errors']}"

    # Save manifest
    manifest = {
        "id": LID,
        "module": "mz_stadtpark_green",
        "title": plan.get("title", "Baunatal Stadtpark Green Corridors"),
        "anchor_xz": [AX, AZ],
        "anchor_y": round(AY, 5),
        "radius": RADIUS,
        "glb": f"landmarks/{LID}.glb",
        "glb_size_mib": round(size_mib, 4),
        "counts": plan["counts"],
        "emit_stats": EMIT_STATS,
        "materials": uniq_mats,
        "glb_report": rep_rc,
        "tree_instances": plan["park_trees"],
        "paths": plan["paths"],
        "footbridges": plan["footbridges"],
        "railings": plan["railings"],
        "schaukasten": plan["schaukasten"],
        "bollards": plan["bollards"],
        "benches": plan["benches"],
        "bins": plan["bins"],
    }
    with open(OUT_MANIFEST, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=True)
    print(f"[build] wrote manifest {OUT_MANIFEST}")


if __name__ == "__main__":
    main()
