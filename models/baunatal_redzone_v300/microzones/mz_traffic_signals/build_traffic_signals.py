#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_traffic_signals.py -- Blender 5.3 builder for Baunatal Red-Zone German
Peitschenmast Traffic Signal Cantilevers (Ampelanlagen) & Pedestrian Signal
Poles with yellow Anforderungstaster call boxes (bz_redzone_traffic_signals_de).

Landmarks ID: bz_redzone_traffic_signals_de
Output GLB  : models/baunatal_redzone_v300/microzones/mz_traffic_signals/exports/bz_redzone_traffic_signals_de.glb

Construction invariants:
  - Authentic German Peitschenmast galvanized steel mast with curved elbow,
    horizontal cantilever boom, diagonal tension strut, top weather tip, and
    concrete footing buried -0.95 m below min(gmin, ky).
  - Overhead cantilever boom & overhead 3-lens signal heads strictly >= 5.35 m
    above GM_ASPHALT (audited per vertex).
  - Every signal head has crisp matte black housing, dark backplate with white
    border rim, deep 3-sided sun visors (Ampelschirme), and glossy colored glass
    lenses with strictly emissiveFactor=[0,0,0] (lit vs smoky unlit glass).
  - Every pedestrian pole has two-aspect Ampelmann head using 4-cell atlas
    (lit red/green + smoky off), deep hoods, StVO Z350 crosswalk sign, and
    yellow Anforderungstaster push-button call box (DRUECKEN atlas panel).
  - Every base vertex strictly inside RedZoneMask, outside THA 5-7 and ZOB
    inner plaza, >= 0.50 m outside GM_ASPHALT (road_hits == 0 at < 5.20 m).

Run via:
  /home/user/.local/bin/drivesim-run blender -- blender --background -t 2 \
    --python-exit-code 1 --python .../mz_traffic_signals/build_traffic_signals.py
"""

import json
import math
import os
import struct
import sys
import time

import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MICROZONES_DIR = os.path.dirname(BASE_DIR)
REDZONE_DIR = os.path.dirname(MICROZONES_DIR)
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
CROSSWALK_DIR = os.path.join(MICROZONES_DIR, "mz_crosswalks")
for _p in (BASE_DIR, CROSSWALK_DIR, REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import redzone_common as rc
import fsb_exact as fx
import plan_traffic_signals as pts_mod

LID = "bz_redzone_traffic_signals_de"
ANCHOR_X, ANCHOR_Z = 389.25, -222.55
RADIUS = 2500.0

PLAN_JSON = os.path.join(BASE_DIR, "traffic_signals_plan.json")
TEX_DIR = os.path.join(BASE_DIR, "textures")
OUT_DIR = os.path.join(BASE_DIR, "exports")
OUT_GLB = os.path.join(OUT_DIR, f"{LID}.glb")
OUT_MANIFEST = os.path.join(BASE_DIR, "traffic_signals_manifest.json")

# Construction constants (metres)
FOOTING_BURY = 1.05         # >= 0.95 m buried below min(gmin, ky) incl. 0.22 m footprint ring
MAST_BASE_R = 0.105
MAST_TOP_R = 0.076
MAST_SHAFT_TOP = 6.22       # straight shaft top above y_ref
ELBOW_R = 0.62              # curved elbow radius
BOOM_Y = MAST_SHAFT_TOP + ELBOW_R   # 6.84 m boom centerline above y_ref
BOOM_R = 0.066
OVERHEAD_HEAD_DY = 6.52     # head center above y_ref -> bottom visor/backplate = 5.90 m
LOW_HEAD_DY = 3.08          # secondary low 3-lens head on mast
HEAD_W = 0.34
HEAD_D = 0.24
HEAD_H = 1.06
BACKPLATE_W = 0.56
BACKPLATE_H = 1.22
BACKPLATE_T = 0.022
LENS_R = 0.096
LENS_SPACING = 0.29
VISOR_LEN = 0.24
TENSION_START_Y = 5.42
TENSION_BOOM_OFF = 2.55

PED_POLE_R = 0.054
PED_POLE_H = 3.50
PED_HEAD_DY = 2.40
PED_BOX_W = 0.34
PED_BOX_H = 0.68
PED_BOX_D = 0.20
PED_LENS_SZ = 0.27
PED_BACK_W = 0.48
PED_BACK_H = 0.84
PED_SIGN_DY = 3.14          # StVO Z350 crosswalk sign center above y_ref
PED_SIGN_SZ = 0.60
TASTER_DY = 1.00            # yellow Anforderungstaster call box center above visible ground surface

EMIT_STATS = {"verts": 0, "tris": 0, "masts": 0, "ped_poles": 0, "heads": 0, "ped_heads": 0, "tasters": 0, "signs": 0}


def mast_shaft_radius(dy):
    """Galvanized tapered mast shaft radius at height dy above visible mast y_ref."""
    if dy <= 3.20:
        t = max(0.0, min(1.0, (dy - 0.06) / (3.20 - 0.06)))
        return MAST_BASE_R + (0.095 - MAST_BASE_R) * t
    t = max(0.0, min(1.0, (dy - 3.20) / (MAST_SHAFT_TOP - 3.20)))
    return 0.095 + (MAST_TOP_R - 0.095) * t


def ped_pole_radius(dy):
    """Galvanized tapered pedestrian pole radius at height dy above visible py_ref."""
    t = max(0.0, min(1.0, dy / PED_POLE_H))
    return PED_POLE_R + (0.044 - PED_POLE_R) * t


def visible_ground_y(idx, wx, wz, ring_pts=(0.35, 0.65)):
    """Visible FSB ground/sidewalk elevation at pole base (max non-asphalt surface).

    Game terrain TileManager::heightAt() (idx.hgt_at) is frequently 0.3-0.4 m
    LOWER than the rendered FSB sidewalk/paving slab; using min(ky,gmin) sank
    poles and ground-mounted Anforderungstaster boxes into the sidewalk.
    Sample the rendered FSB ground in two concentric 8-point rings (r=0.35 m and
    0.65 m) plus center, taking the maximum visible non-asphalt slab elevation
    so the footing cap seats flush on the sidewalk surface and never sinks
    under a sloped verge/kerb crest in driver eye-level views.
    """
    vals = [idx.max_ground_y(wx, wz)]
    for r in ring_pts:
        for k in range(8):
            a = k * math.pi / 4.0
            vals.append(idx.max_ground_y(wx + r * math.cos(a), wz + r * math.sin(a)))
    return float(max(vals))


# ==============================================================================
# Blender material builders
# ==============================================================================

def make_atlas_mat(name, png_filename, roughness=0.20, metallic=0.05):
    import bpy
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = float(metallic)
    bsdf.inputs["Roughness"].default_value = float(roughness)
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 0.0
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (0.0, 0.0, 0.0, 1.0)
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.62
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    tex = nt.nodes.new("ShaderNodeTexImage")
    img = bpy.data.images.load(os.path.join(TEX_DIR, png_filename), check_existing=True)
    img.name = png_filename
    img.colorspace_settings.name = "sRGB"
    img.pack()
    tex.image = img
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    return mat


def make_pbr_mat(name, stem, roughness=0.42, metallic=0.86, normal_strength=0.80, spec=0.45):
    import bpy
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = float(metallic)
    bsdf.inputs["Roughness"].default_value = float(roughness)
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = float(spec)
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 0.0
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
    d_path = os.path.join(TEX_DIR, stem + "_diff.jpg")
    tex_d = nt.nodes.new("ShaderNodeTexImage")
    tex_d.image = bpy.data.images.load(d_path, check_existing=True)
    tex_d.image.name = stem + "_diff.jpg"
    tex_d.image.colorspace_settings.name = "sRGB"
    tex_d.image.pack()
    nt.links.new(mp.outputs["Vector"], tex_d.inputs["Vector"])
    nt.links.new(tex_d.outputs["Color"], bsdf.inputs["Base Color"])
    n_path = os.path.join(TEX_DIR, stem + "_nor.jpg")
    if os.path.exists(n_path):
        tex_n = nt.nodes.new("ShaderNodeTexImage")
        tex_n.image = bpy.data.images.load(n_path, check_existing=True)
        tex_n.image.name = stem + "_nor.jpg"
        tex_n.image.colorspace_settings.name = "Non-Color"
        tex_n.image.pack()
        nt.links.new(mp.outputs["Vector"], tex_n.inputs["Vector"])
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = float(normal_strength)
        nt.links.new(tex_n.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    r_path = os.path.join(TEX_DIR, stem + "_rough.jpg")
    if os.path.exists(r_path):
        tex_r = nt.nodes.new("ShaderNodeTexImage")
        tex_r.image = bpy.data.images.load(r_path, check_existing=True)
        tex_r.image.name = stem + "_rough.jpg"
        tex_r.image.colorspace_settings.name = "Non-Color"
        tex_r.image.pack()
        nt.links.new(mp.outputs["Vector"], tex_r.inputs["Vector"])
        nt.links.new(tex_r.outputs["Color"], bsdf.inputs["Roughness"])
    return mat


def make_glass_lens_mat(name, rgb, roughness=0.14, metallic=0.0, spec=0.75):
    import bpy
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (float(rgb[0]), float(rgb[1]), float(rgb[2]), 1.0)
    bsdf.inputs["Roughness"].default_value = float(roughness)
    bsdf.inputs["Metallic"].default_value = float(metallic)
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = float(spec)
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 0.0
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (0.0, 0.0, 0.0, 1.0)
    return mat


def make_solid_mat(name, rgb, roughness=0.55, metallic=0.0, spec=0.35):
    import bpy
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (float(rgb[0]), float(rgb[1]), float(rgb[2]), 1.0)
    bsdf.inputs["Roughness"].default_value = float(roughness)
    bsdf.inputs["Metallic"].default_value = float(metallic)
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = float(spec)
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 0.0
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (0.0, 0.0, 0.0, 1.0)
    return mat


# ==============================================================================
# Local Blender Z-up geometry accumulator
#   world (wx, wy, wz): wx East, wy Up, wz South
#   local Blender (lx, ly, lz) = (wx - ax, -(wz - az), wy - ay)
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

    def add_face_w(self, pts_w, mat_name, uvs, smooth=False):
        idxs = []
        for p in pts_w:
            idxs.append(len(self.verts))
            self.verts.append(self.w2l(*p))
        self.faces.append(tuple(idxs))
        self.face_mats.append(str(mat_name))
        self.face_uvs.append(tuple((float(u), float(v)) for u, v in uvs))
        self.face_smooth.append(bool(smooth))
        EMIT_STATS["verts"] += len(pts_w)
        EMIT_STATS["tris"] += max(1, len(pts_w) - 2)

    def add_quad_dir(self, p0, p1, p2, p3, normal_hint_w, mat_name, uvs, smooth=False):
        lp = [self.w2l(*pp) for pp in (p0, p1, p2, p3)]
        lh = (normal_hint_w[0], -normal_hint_w[2], normal_hint_w[1])
        le1 = (lp[1][0] - lp[0][0], lp[1][1] - lp[0][1], lp[1][2] - lp[0][2])
        le2 = (lp[2][0] - lp[0][0], lp[2][1] - lp[0][1], lp[2][2] - lp[0][2])
        cx = le1[1] * le2[2] - le1[2] * le2[1]
        cy = le1[2] * le2[0] - le1[0] * le2[2]
        cz = le1[0] * le2[1] - le1[1] * le2[0]
        if cx * lh[0] + cy * lh[1] + cz * lh[2] >= 0.0:
            self.add_face_w([p0, p1, p2, p3], mat_name, uvs, smooth=smooth)
        else:
            # Reverse winding while preserving per-vertex UV pairing
            self.add_face_w([p0, p3, p2, p1], mat_name, [uvs[0], uvs[3], uvs[2], uvs[1]], smooth=smooth)

    def add_tri_dir(self, p0, p1, p2, normal_hint_w, mat_name, uvs, smooth=False):
        lp = [self.w2l(*pp) for pp in (p0, p1, p2)]
        lh = (normal_hint_w[0], -normal_hint_w[2], normal_hint_w[1])
        le1 = (lp[1][0] - lp[0][0], lp[1][1] - lp[0][1], lp[1][2] - lp[0][2])
        le2 = (lp[2][0] - lp[0][0], lp[2][1] - lp[0][1], lp[2][2] - lp[0][2])
        cx = le1[1] * le2[2] - le1[2] * le2[1]
        cy = le1[2] * le2[0] - le1[0] * le2[2]
        cz = le1[0] * le2[1] - le1[1] * le2[0]
        if cx * lh[0] + cy * lh[1] + cz * lh[2] >= 0.0:
            self.add_face_w([p0, p1, p2], mat_name, uvs, smooth=smooth)
        else:
            # Reverse winding while preserving per-vertex UV pairing
            self.add_face_w([p0, p2, p1], mat_name, [uvs[0], uvs[2], uvs[1]], smooth=smooth)


def emit_box(mb, center_w, bx, by, bz, hx, hy, hz, mat_name, uv_scale=1.0, skip_bottom=False):
    """Oriented box in world orthonormal right-handed basis (bx, by, bz)."""
    c = (float(center_w[0]), float(center_w[1]), float(center_w[2]))
    ex = (bx[0] * hx, bx[1] * hx, bx[2] * hx)
    ey = (by[0] * hy, by[1] * hy, by[2] * hy)
    ez = (bz[0] * hz, bz[1] * hz, bz[2] * hz)

    def P(sx, sy, sz):
        return (
            c[0] + sx * ex[0] + sy * ey[0] + sz * ez[0],
            c[1] + sx * ex[1] + sy * ey[1] + sz * ez[1],
            c[2] + sx * ex[2] + sy * ey[2] + sz * ez[2],
        )

    u = uv_scale
    faces = [
        (P(1, -1, -1), P(1, 1, -1), P(1, 1, 1), P(1, -1, 1), bx, [(0, 0), (u, 0), (u, u), (0, u)]),
        (P(-1, -1, -1), P(-1, 1, -1), P(-1, 1, 1), P(-1, -1, 1), (-bx[0], -bx[1], -bx[2]), [(0, 0), (u, 0), (u, u), (0, u)]),
        (P(-1, 1, -1), P(1, 1, -1), P(1, 1, 1), P(-1, 1, 1), by, [(0, 0), (u, 0), (u, u), (0, u)]),
        (P(-1, -1, -1), P(1, -1, -1), P(1, -1, 1), P(-1, -1, 1), (-by[0], -by[1], -by[2]), [(0, 0), (u, 0), (u, u), (0, u)]),
        (P(-1, -1, 1), P(1, -1, 1), P(1, 1, 1), P(-1, 1, 1), bz, [(0, 0), (u, 0), (u, u), (0, u)]),
        (P(-1, -1, -1), P(1, -1, -1), P(1, 1, -1), P(-1, 1, -1), (-bz[0], -bz[1], -bz[2]), [(0, 0), (u, 0), (u, u), (0, u)]),
    ]
    for p0, p1, p2, p3, nh, uvs in faces:
        if skip_bottom and nh == (-bz[0], -bz[1], -bz[2]):
            continue
        mb.add_quad_dir(p0, p1, p2, p3, nh, mat_name, uvs)


def emit_cylinder(mb, wx, wz, y_bot, y_top, r_bot, r_top, mat_name, segs=10, uv_scale=1.5, cap_bot=False, cap_top=True):
    """Vertical tapered cylinder at (wx, wz) from y_bot to y_top."""
    h = y_top - y_bot
    if h <= 1e-4:
        return
    for i in range(segs):
        a0 = 2.0 * math.pi * i / segs
        a1 = 2.0 * math.pi * (i + 1) / segs
        c0, s0 = math.cos(a0), math.sin(a0)
        c1, s1 = math.cos(a1), math.sin(a1)
        p0 = (wx + r_bot * c0, y_bot, wz + r_bot * s0)
        p1 = (wx + r_bot * c1, y_bot, wz + r_bot * s1)
        p2 = (wx + r_top * c1, y_top, wz + r_top * s1)
        p3 = (wx + r_top * c0, y_top, wz + r_top * s0)
        am = 0.5 * (a0 + a1)
        nh = (math.cos(am), 0.0, math.sin(am))
        u0 = i / float(segs) * 1.0
        u1 = (i + 1) / float(segs) * 1.0
        mb.add_quad_dir(p0, p1, p2, p3, nh, mat_name, [(u0, y_bot / uv_scale), (u1, y_bot / uv_scale), (u1, y_top / uv_scale), (u0, y_top / uv_scale)], smooth=True)
    if cap_top and r_top > 1e-4:
        ctr = (wx, y_top, wz)
        for i in range(segs):
            a0 = 2.0 * math.pi * i / segs
            a1 = 2.0 * math.pi * (i + 1) / segs
            p1 = (wx + r_top * math.cos(a0), y_top, wz + r_top * math.sin(a0))
            p2 = (wx + r_top * math.cos(a1), y_top, wz + r_top * math.sin(a1))
            mb.add_tri_dir(ctr, p1, p2, (0.0, 1.0, 0.0), mat_name, [(0.5, 0.5), (0.0, 0.0), (1.0, 0.0)])
    if cap_bot and r_bot > 1e-4:
        ctr = (wx, y_bot, wz)
        for i in range(segs):
            a0 = 2.0 * math.pi * i / segs
            a1 = 2.0 * math.pi * (i + 1) / segs
            p1 = (wx + r_bot * math.cos(a0), y_bot, wz + r_bot * math.sin(a0))
            p2 = (wx + r_bot * math.cos(a1), y_bot, wz + r_bot * math.sin(a1))
            mb.add_tri_dir(ctr, p1, p2, (0.0, -1.0, 0.0), mat_name, [(0.5, 0.5), (0.0, 0.0), (1.0, 0.0)])


def emit_tube(mb, pts_w, radii, mat_name, segs=8, uv_scale=1.5, cap_start=False, cap_end=True):
    """Sweep a circular tube along world polyline pts_w with per-point radii."""
    n = len(pts_w)
    if n < 2:
        return
    # Build frames along polyline using parallel transport
    tangents = []
    for i in range(n):
        if i == 0:
            d = (pts_w[1][0] - pts_w[0][0], pts_w[1][1] - pts_w[0][1], pts_w[1][2] - pts_w[0][2])
        elif i == n - 1:
            d = (pts_w[-1][0] - pts_w[-2][0], pts_w[-1][1] - pts_w[-2][1], pts_w[-1][2] - pts_w[-2][2])
        else:
            d = (pts_w[i + 1][0] - pts_w[i - 1][0], pts_w[i + 1][1] - pts_w[i - 1][1], pts_w[i + 1][2] - pts_w[i - 1][2])
        L = math.sqrt(d[0] ** 2 + d[1] ** 2 + d[2] ** 2) or 1.0
        tangents.append((d[0] / L, d[1] / L, d[2] / L))
    # initial normal perpendicular to tangent
    t0 = tangents[0]
    ref = (1.0, 0.0, 0.0) if abs(t0[0]) < 0.8 else (0.0, 0.0, 1.0)
    def norm(v):
        L = math.sqrt(v[0] ** 2 + v[1] ** 2 + v[2] ** 2) or 1.0
        return (v[0] / L, v[1] / L, v[2] / L)
    def cross(a, b):
        return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
    n0 = norm(cross(t0, ref))
    normals = [n0]
    for i in range(1, n):
        ti, tp = tangents[i], tangents[i - 1]
        prev_n = normals[-1]
        # project prev_n orthogonal to ti
        dot = prev_n[0] * ti[0] + prev_n[1] * ti[1] + prev_n[2] * ti[2]
        nn = norm((prev_n[0] - ti[0] * dot, prev_n[1] - ti[1] * dot, prev_n[2] - ti[2] * dot))
        normals.append(nn)
    rings = []
    for i in range(n):
        t = tangents[i]
        nn = normals[i]
        bb = norm(cross(t, nn))
        r = radii[i]
        ring = []
        for k in range(segs):
            ang = 2.0 * math.pi * k / segs
            cx, sx = math.cos(ang), math.sin(ang)
            px = pts_w[i][0] + r * (cx * nn[0] + sx * bb[0])
            py = pts_w[i][1] + r * (cx * nn[1] + sx * bb[1])
            pz = pts_w[i][2] + r * (cx * nn[2] + sx * bb[2])
            ring.append((px, py, pz))
        rings.append(ring)
    # Accumulate arc length for v coord
    cum = [0.0]
    for i in range(1, n):
        d = math.sqrt((pts_w[i][0] - pts_w[i - 1][0]) ** 2 + (pts_w[i][1] - pts_w[i - 1][1]) ** 2 + (pts_w[i][2] - pts_w[i - 1][2]) ** 2)
        cum.append(cum[-1] + d)
    for i in range(n - 1):
        r0, r1 = rings[i], rings[i + 1]
        for k in range(segs):
            k1 = (k + 1) % segs
            p0, p1 = r0[k], r0[k1]
            p2, p3 = r1[k1], r1[k]
            # outward normal approx around midpoint
            rad_dir = ((p0[0] + p1[0]) * 0.5 - 0.5 * (pts_w[i][0] + pts_w[i + 1][0]),
                       (p0[1] + p1[1]) * 0.5 - 0.5 * (pts_w[i][1] + pts_w[i + 1][1]),
                       (p0[2] + p1[2]) * 0.5 - 0.5 * (pts_w[i][2] + pts_w[i + 1][2]))
            u0 = k / float(segs)
            u1 = (k + 1) / float(segs)
            mb.add_quad_dir(p0, p1, p2, p3, rad_dir, mat_name,
                            [(u0, cum[i] / uv_scale), (u1, cum[i] / uv_scale), (u1, cum[i + 1] / uv_scale), (u0, cum[i + 1] / uv_scale)], smooth=True)
    if cap_end:
        ctr = pts_w[-1]
        t = tangents[-1]
        ring = rings[-1]
        for k in range(segs):
            p1 = ring[k]
            p2 = ring[(k + 1) % segs]
            mb.add_tri_dir(ctr, p1, p2, t, mat_name, [(0.5, 0.5), (0.0, 0.0), (1.0, 0.0)])
    if cap_start:
        ctr = pts_w[0]
        t = tangents[0]
        ring = rings[0]
        for k in range(segs):
            p1 = ring[k]
            p2 = ring[(k + 1) % segs]
            mb.add_tri_dir(ctr, p1, p2, (-t[0], -t[1], -t[2]), mat_name, [(0.5, 0.5), (0.0, 0.0), (1.0, 0.0)])


def emit_disc(mb, center_w, normal_w, up_w, radius, mat_name, uv_rect=None, segs=16, depth=0.012):
    """Circular lens disc slightly proud of front face along normal_w, UV-mapped into uv_rect [u0,v0,u1,v1]."""
    n = normal_w
    # right axis = cross(up, normal)? In right-handed world (wx East, wy Up, wz South):
    # cross(Up=(0,1,0), Normal=(nx,0,nz)) = (1*nz - 0, 0, -nx) = (nz, 0, -nx)
    rx, rz = n[2], -n[0]
    u = up_w
    u0, v0, u1, v1 = uv_rect if uv_rect else (0.0, 0.0, 1.0, 1.0)
    cx, cy, cz = center_w
    # front face polygon (CCW viewed from +n)
    pts = []
    for k in range(segs):
        ang = 2.0 * math.pi * k / segs
        ca, sa = math.cos(ang), math.sin(ang)
        px = cx + radius * (ca * rx + sa * u[0]) + n[0] * depth
        py = cy + radius * (sa * u[1]) + n[1] * depth
        pz = cz + radius * (ca * rz + sa * u[2]) + n[2] * depth
        pts.append((px, py, pz))
    ctr = (cx + n[0] * (depth + 0.006), cy + n[1] * (depth + 0.006), cz + n[2] * (depth + 0.006))
    for k in range(segs):
        k1 = (k + 1) % segs
        a0 = 2.0 * math.pi * k / segs
        a1 = 2.0 * math.pi * (k + 1) / segs
        uc = 0.5 * (u0 + u1)
        vc = 0.5 * (v0 + v1)
        ru = 0.5 * (u1 - u0)
        rv = 0.5 * (v1 - v0)
        uv0 = (uc + ru * math.cos(a0), vc + rv * math.sin(a0))
        uv1 = (uc + ru * math.cos(a1), vc + rv * math.sin(a1))
        uv_c = (uc, vc)
        mb.add_tri_dir(ctr, pts[k], pts[k1], n, mat_name, [uv_c, uv0, uv1], smooth=True)


def emit_signal_head(mb, cx, cy, cz, face_dir, state, mat_housing="TS_SignalBlackDE", mat_border="TS_SignWhiteDE"):
    """
    Emit crisp German 3-lens vertical signal head at world center (cx, cy, cz):
      - Backplate with crisp white border rim
      - Matte black housing
      - 3 vertical lenses (red top, amber mid, green bottom) with lit/off glass
      - Deep 3-sided black sun visors (Ampelschirme)
    face_dir: unit (fx, fz) in world XZ pointing toward approaching traffic.
    state: 'red' | 'amber' | 'green' (which lens is lit).
    """
    fx_d, fz_d = face_dir
    fl = math.hypot(fx_d, fz_d) or 1.0
    fx_d /= fl; fz_d /= fl
    nx, nz = fx_d, fz_d
    # viewer right when looking at front (n points toward viewer): right = (nz, 0, -nx)? Test: face South nz=+1 -> viewer looking north sees right = West (-1,0) -> (nz, 0, -nx) = (1,0,0)? Wait world wz South; if n points South (+1), viewer on South looking North sees East on their right? Facing North: East is right (+X). Hmm n=(0,0,1) South -> viewer stands South looking North (toward -Z), their right is East (+X) = (1,0,0). (nz, 0, -nx) = (1,0,0). Good!
    bx = (nz, 0.0, -nx)     # right
    by = (nx, 0.0, nz)      # outward normal (toward viewer)
    bz = (0.0, 1.0, 0.0)    # up

    # 1) Dark backplate behind housing, set at housing back face -0.02
    bp_c = (cx - nx * (HEAD_D * 0.5 + 0.015), cy, cz - nz * (HEAD_D * 0.5 + 0.015))
    emit_box(mb, bp_c, bx, by, bz, BACKPLATE_W * 0.5, BACKPLATE_T * 0.5, BACKPLATE_H * 0.5, mat_housing, uv_scale=0.8)

    # White retroreflective border strips on backplate front perimeter
    bp_front = (bp_c[0] + nx * (BACKPLATE_T * 0.5 + 0.004), bp_c[1], bp_c[2] + nz * (BACKPLATE_T * 0.5 + 0.004))
    bw_h = BACKPLATE_W * 0.5
    bh_h = BACKPLATE_H * 0.5
    rim_w = 0.024
    rim_t = 0.007
    # top & bottom strips
    for sy in (-1.0, 1.0):
        c_s = (bp_front[0] + bx[0] * 0.0, bp_front[1] + sy * (bh_h - rim_w * 0.5), bp_front[2])
        emit_box(mb, c_s, bx, by, bz, bw_h, rim_t, rim_w * 0.5, mat_border, uv_scale=0.4)
    # left & right strips
    for sx in (-1.0, 1.0):
        c_s = (bp_front[0] + bx[0] * sx * (bw_h - rim_w * 0.5), bp_front[1], bp_front[2] + bx[2] * sx * (bw_h - rim_w * 0.5))
        emit_box(mb, c_s, bx, by, bz, rim_w * 0.5, rim_t, bh_h, mat_border, uv_scale=0.4)

    # 2) Matte black signal housing
    emit_box(mb, (cx, cy, cz), bx, by, bz, HEAD_W * 0.5, HEAD_D * 0.5, HEAD_H * 0.5, mat_housing, uv_scale=1.0)

    # 3) Three lenses + deep sun visors
    lens_specs = [
        (LENS_SPACING, "TS_LensRedLitDE", "TS_LensRedOffDE", "red"),
        (0.0, "TS_LensAmberLitDE", "TS_LensAmberOffDE", "amber"),
        (-LENS_SPACING, "TS_LensGreenLitDE", "TS_LensGreenOffDE", "green"),
    ]
    front_x = cx + nx * (HEAD_D * 0.5)
    front_z = cz + nz * (HEAD_D * 0.5)
    for dy_l, mat_lit, mat_off, st in lens_specs:
        lc = (front_x, cy + dy_l, front_z)
        emit_disc(mb, lc, (nx, 0.0, nz), (0.0, 1.0, 0.0), LENS_R, mat_lit if state == st else mat_off,
                  uv_rect=(0.0, 0.0, 1.0, 1.0), segs=16, depth=0.006)
        # Deep 3-sided black sun visor (Ampelschirm) extending forward along n
        # Built as crisp thin double-sided plates (compact topology, clean silhouette)
        # Top shield
        vt_x = front_x + nx * (VISOR_LEN * 0.5)
        vt_z = front_z + nz * (VISOR_LEN * 0.5)
        vt_y = cy + dy_l + 0.112
        hw_v = 0.128
        hl_v = VISOR_LEN * 0.5
        vt_q = [
            (vt_x - bx[0] * hw_v - by[0] * hl_v, vt_y, vt_z - bx[2] * hw_v - by[2] * hl_v),
            (vt_x + bx[0] * hw_v - by[0] * hl_v, vt_y, vt_z + bx[2] * hw_v - by[2] * hl_v),
            (vt_x + bx[0] * hw_v + by[0] * hl_v, vt_y, vt_z + bx[2] * hw_v + by[2] * hl_v),
            (vt_x - bx[0] * hw_v + by[0] * hl_v, vt_y, vt_z - bx[2] * hw_v + by[2] * hl_v),
        ]
        mb.add_quad_dir(vt_q[0], vt_q[1], vt_q[2], vt_q[3], (0.0, 1.0, 0.0), mat_housing, [(0, 0), (0.3, 0), (0.3, 0.2), (0, 0.2)], smooth=False)
        # Side cheeks
        for sx in (-1.0, 1.0):
            vc_x = front_x + bx[0] * sx * 0.114 + nx * (VISOR_LEN * 0.47)
            vc_z = front_z + bx[2] * sx * 0.114 + nz * (VISOR_LEN * 0.47)
            vc_y = cy + dy_l + 0.008
            hl_s = VISOR_LEN * 0.47
            hu_s = 0.104
            vs_q = [
                (vc_x - bx[0] * sx * 0.0 - by[0] * hl_s, vc_y - hu_s, vc_z - by[2] * hl_s),
                (vc_x + by[0] * hl_s, vc_y - hu_s, vc_z + by[2] * hl_s),
                (vc_x + by[0] * hl_s, vc_y + hu_s, vc_z + by[2] * hl_s),
                (vc_x - by[0] * hl_s, vc_y + hu_s, vc_z - by[2] * hl_s),
            ]
            mb.add_quad_dir(vs_q[0], vs_q[1], vs_q[2], vs_q[3], (bx[0] * sx, 0.0, bx[2] * sx), mat_housing, [(0, 0), (0.3, 0), (0.3, 0.2), (0, 0.2)], smooth=False)
    EMIT_STATS["heads"] += 1


def emit_ped_head(mb, px, py, pz, face_dir, state, mat_ped="TS_PedAtlasDE", mat_housing="TS_SignalBlackDE", mat_border="TS_SignWhiteDE"):
    """
    Emit two-aspect German pedestrian signal head (Ampelmann) at (px, py, pz).
    Uses 4-cell atlas ts_ped_atlas.png:
      cell 0 (u 0.00..0.25): lit red standing
      cell 1 (u 0.25..0.50): lit green walking
      cell 2 (u 0.50..0.75): off red standing
      cell 3 (u 0.75..1.00): off green walking
    state: 'red' or 'green' (which aspect is lit).
    """
    fx_d, fz_d = face_dir
    fl = math.hypot(fx_d, fz_d) or 1.0
    fx_d /= fl; fz_d /= fl
    nx, nz = fx_d, fz_d
    bx = (nz, 0.0, -nx)
    by = (nx, 0.0, nz)
    bz = (0.0, 1.0, 0.0)

    # Backplate
    bp_c = (px - nx * (PED_BOX_D * 0.5 + 0.012), py, pz - nz * (PED_BOX_D * 0.5 + 0.012))
    emit_box(mb, bp_c, bx, by, bz, PED_BACK_W * 0.5, 0.011, PED_BACK_H * 0.5, mat_housing, uv_scale=0.8)
    # White border strips
    bp_front = (bp_c[0] + nx * (0.011 + 0.004), bp_c[1], bp_c[2] + nz * (0.011 + 0.004))
    bw_h, bh_h = PED_BACK_W * 0.5, PED_BACK_H * 0.5
    rim_w, rim_t = 0.020, 0.006
    for sy in (-1.0, 1.0):
        emit_box(mb, (bp_front[0], bp_front[1] + sy * (bh_h - rim_w * 0.5), bp_front[2]), bx, by, bz, bw_h, rim_t, rim_w * 0.5, mat_border, uv_scale=0.4)
    for sx in (-1.0, 1.0):
        emit_box(mb, (bp_front[0] + bx[0] * sx * (bw_h - rim_w * 0.5), bp_front[1], bp_front[2] + bx[2] * sx * (bw_h - rim_w * 0.5)), bx, by, bz, rim_w * 0.5, rim_t, bh_h, mat_border, uv_scale=0.4)

    # Black housing
    emit_box(mb, (px, py, pz), bx, by, bz, PED_BOX_W * 0.5, PED_BOX_D * 0.5, PED_BOX_H * 0.5, mat_housing, uv_scale=0.8)

    # Front lens quads (top red +0.165, bottom green -0.165)
    front_d = PED_BOX_D * 0.5 + 0.004
    lens_specs = [
        (+0.165, 0, 2, "red"),     # top: red standing
        (-0.165, 1, 3, "green"),   # bottom: green walking
    ]
    for dy_l, cell_lit, cell_off, st in lens_specs:
        cell = cell_lit if state == st else cell_off
        u0 = cell * 0.25 + 0.002
        u1 = (cell + 1) * 0.25 - 0.002
        v0, v1 = 0.002, 0.998
        hw = PED_LENS_SZ * 0.5
        cy_l = py + dy_l
        f_bl = (px + bx[0] * (-hw) + nx * front_d, cy_l - hw, pz + bx[2] * (-hw) + nz * front_d)
        f_br = (px + bx[0] * (+hw) + nx * front_d, cy_l - hw, pz + bx[2] * (+hw) + nz * front_d)
        f_tr = (px + bx[0] * (+hw) + nx * front_d, cy_l + hw, pz + bx[2] * (+hw) + nz * front_d)
        f_tl = (px + bx[0] * (-hw) + nx * front_d, cy_l + hw, pz + bx[2] * (-hw) + nz * front_d)
        mb.add_quad_dir(f_bl, f_br, f_tr, f_tl, by, mat_ped, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], smooth=False)
        # Deep hood visor above each lens (crisp thin double-sided plates)
        hl_p = 0.095
        hw_top = hw + 0.018
        vt_y = cy_l + hw + 0.015
        vt_cx = px + nx * (front_d + 0.095)
        vt_cz = pz + nz * (front_d + 0.095)
        vt_q = [
            (vt_cx - bx[0] * hw_top - by[0] * hl_p, vt_y, vt_cz - bx[2] * hw_top - by[2] * hl_p),
            (vt_cx + bx[0] * hw_top - by[0] * hl_p, vt_y, vt_cz + bx[2] * hw_top - by[2] * hl_p),
            (vt_cx + bx[0] * hw_top + by[0] * hl_p, vt_y, vt_cz + bx[2] * hw_top + by[2] * hl_p),
            (vt_cx - bx[0] * hw_top + by[0] * hl_p, vt_y, vt_cz - bx[2] * hw_top + by[2] * hl_p),
        ]
        mb.add_quad_dir(vt_q[0], vt_q[1], vt_q[2], vt_q[3], (0.0, 1.0, 0.0), mat_housing, [(0, 0), (0.2, 0), (0.2, 0.15), (0, 0.15)], smooth=False)
        for sx in (-1.0, 1.0):
            vs_x = px + bx[0] * sx * (hw + 0.006) + nx * (front_d + 0.085)
            vs_z = pz + bx[2] * sx * (hw + 0.006) + nz * (front_d + 0.085)
            vs_y = cy_l + 0.005
            hl_s = 0.085
            hu_s = hw + 0.006
            vs_q = [
                (vs_x - by[0] * hl_s, vs_y - hu_s, vs_z - by[2] * hl_s),
                (vs_x + by[0] * hl_s, vs_y - hu_s, vs_z + by[2] * hl_s),
                (vs_x + by[0] * hl_s, vs_y + hu_s, vs_z + by[2] * hl_s),
                (vs_x - by[0] * hl_s, vs_y + hu_s, vs_z - by[2] * hl_s),
            ]
            mb.add_quad_dir(vs_q[0], vs_q[1], vs_q[2], vs_q[3], (bx[0] * sx, 0.0, bx[2] * sx), mat_housing, [(0, 0), (0.2, 0), (0.2, 0.15), (0, 0.15)], smooth=False)
    EMIT_STATS["ped_heads"] += 1


def emit_stvo_plate(mb, px, py, pz, face_dir, size_w, size_h, uv_rect, mat_front="TS_SignsAtlasDE", mat_back="TS_SignalBlackDE", back_standoff=0.06):
    """Emit StVO Z350 / sign plate facing face_dir with dark metal back & rim."""
    fx_d, fz_d = face_dir
    fl = math.hypot(fx_d, fz_d) or 1.0
    fx_d /= fl; fz_d /= fl
    nx, nz = fx_d, fz_d
    bx = (nz, 0.0, -nx)
    by = (nx, 0.0, nz)
    bz = (0.0, 1.0, 0.0)
    hw, hh = size_w * 0.5, size_h * 0.5
    thick = 0.014
    s_back = float(back_standoff)
    s_front = s_back + thick
    u0, v0, u1, v1 = uv_rect

    def P(u_r, v_u, s_n):
        return (
            px + bx[0] * u_r + nx * s_n,
            py + v_u,
            pz + bx[2] * u_r + nz * s_n,
        )

    f_bl, f_br, f_tr, f_tl = P(-hw, -hh, s_front), P(+hw, -hh, s_front), P(+hw, +hh, s_front), P(-hw, +hh, s_front)
    b_bl, b_br, b_tr, b_tl = P(-hw, -hh, s_back), P(+hw, -hh, s_back), P(+hw, +hh, s_back), P(-hw, +hh, s_back)
    mb.add_quad_dir(f_bl, f_br, f_tr, f_tl, by, mat_front, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], smooth=False)
    mb.add_quad_dir(b_bl, b_br, b_tr, b_tl, (-nx, 0.0, -nz), mat_back, [(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
    mb.add_quad_dir(f_bl, f_br, b_br, b_bl, (0.0, -1.0, 0.0), mat_back, [(0, 0), (0.5, 0), (0.5, 0.05), (0, 0.05)])
    mb.add_quad_dir(f_tl, f_tr, b_tr, b_tl, (0.0, 1.0, 0.0), mat_back, [(0, 0), (0.5, 0), (0.5, 0.05), (0, 0.05)])
    mb.add_quad_dir(f_bl, f_tl, b_tl, b_bl, (-bx[0], 0.0, -bx[2]), mat_back, [(0, 0), (0.5, 0), (0.5, 0.05), (0, 0.05)])
    mb.add_quad_dir(f_br, f_tr, b_tr, b_br, bx, mat_back, [(0, 0), (0.5, 0), (0.5, 0.05), (0, 0.05)])
    EMIT_STATS["signs"] += 1


def emit_taster_box(mb, wx, wz, y_ref, face_dir, pole_radius=0.052, mat_atlas="TS_SignsAtlasDE", mat_yellow="TS_SignalYellowDE", mat_black="TS_SignalBlackDE"):
    """Emit German yellow Anforderungstaster push-button call box bolted FLUSH onto pole side.

    Box center is placed at offset = pole_radius + box_depth/2 - 0.01 m along the outward
    normal so the back face bites 0.01 m into the galvanized pole cylinder (zero gap).
    Center height is y_ref (visible local ground surface) + TASTER_DY (1.00 m).
    """
    fx_d, fz_d = face_dir
    fl = math.hypot(fx_d, fz_d) or 1.0
    fx_d /= fl; fz_d /= fl
    nx, nz = fx_d, fz_d
    bx = (nz, 0.0, -nx)
    by = (nx, 0.0, nz)
    bz = (0.0, 1.0, 0.0)
    box_w, box_h, box_d = 0.17, 0.25, 0.10
    c_n = float(pole_radius) + box_d * 0.5 - 0.01
    cx = wx + nx * c_n
    cz = wz + nz * c_n
    cy = y_ref + TASTER_DY
    # Yellow casing box (skip front face replaced by atlas plate proud 0.003m)
    emit_box(mb, (cx, cy, cz), bx, by, bz, box_w * 0.5, box_d * 0.5, box_h * 0.5, mat_yellow, uv_scale=1.0)
    # Front atlas panel (right cell u 0.502..0.998)
    hw, hh = box_w * 0.5 - 0.004, box_h * 0.5 - 0.004
    s_f = box_d * 0.5 + 0.003
    u0, v0, u1, v1 = 0.503, 0.005, 0.997, 0.995
    p_bl = (cx + bx[0] * (-hw) + nx * s_f, cy - hh, cz + bx[2] * (-hw) + nz * s_f)
    p_br = (cx + bx[0] * (+hw) + nx * s_f, cy - hh, cz + bx[2] * (+hw) + nz * s_f)
    p_tr = (cx + bx[0] * (+hw) + nx * s_f, cy + hh, cz + bx[2] * (+hw) + nz * s_f)
    p_tl = (cx + bx[0] * (-hw) + nx * s_f, cy + hh, cz + bx[2] * (-hw) + nz * s_f)
    mb.add_quad_dir(p_bl, p_br, p_tr, p_tl, by, mat_atlas, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], smooth=False)
    # 3D protruding black rubber bell push button in center of pad
    btn_c = (cx + nx * (s_f + 0.010), cy + 0.005, cz + nz * (s_f + 0.010))
    emit_box(mb, btn_c, bx, by, bz, 0.036, 0.010, 0.036, mat_black, uv_scale=0.3)
    EMIT_STATS["tasters"] += 1


def _road_pad_hit(idx, qx, qz, pad=0.50):
    d = pad * 0.70710678
    ROAD = (0, 1, 10, 13)
    for ox, oz in ((0.0, 0.0), (pad, 0.0), (-pad, 0.0), (0.0, pad), (0.0, -pad), (d, d), (-d, d), (d, -d), (-d, -d)):
        if any(m in ROAD for m, _y, _ in idx.hits_at(qx + ox, qz + oz)):
            return True
    return False


def _road_hit_any(idx, qx, qz):
    return any(m in (0, 1, 10, 13) for m, _y, _ in idx.hits_at(qx, qz))


def choose_face_dir(idx, mx, mz, boom_yaw_deg, boom_len=4.65, head_offsets=(2.05, 3.85)):
    """Pick face direction (+90 or -90 from boom axis) where approaching road has asphalt ahead of the overhead heads."""
    brad = math.radians(boom_yaw_deg)
    ux, uz = math.cos(brad), math.sin(brad)
    cands = []
    for delta in (-90.0, 90.0):
        frad = math.radians(boom_yaw_deg + delta)
        fx_d, fz_d = math.cos(frad), math.sin(frad)
        score = 0
        for ho in head_offsets:
            hx = mx + ux * ho
            hz = mz + uz * ho
            for dist in (2.0, 4.0, 7.0, 10.0, 14.0):
                if _road_hit_any(idx, hx + fx_d * dist, hz + fz_d * dist):
                    score += 1
        cands.append((score, fx_d, fz_d))
    cands.sort(key=lambda t: -t[0])
    return cands[0][1], cands[0][2]


def run_pre_audit(mb, idx, mask):
    wx = np.array([mb.ax + v[0] for v in mb.verts], dtype=np.float64)
    wy = np.array([mb.ay + v[2] for v in mb.verts], dtype=np.float64)
    wz = np.array([mb.az - v[1] for v in mb.verts], dtype=np.float64)
    n = len(wx)
    out_mask = 0
    for k in range(n):
        if not mask.contains(wx[k], wz[k], margin_px=0):
            out_mask += 1
    in_tha57 = int(np.sum((wx >= 720.0) & (wx <= 880.0) & (wz >= 130.0) & (wz <= 240.0)))
    in_zob = int(np.sum((wx >= 545.0) & (wx <= 705.0) & (wz >= -75.0) & (wz <= 75.0)))
    # Audits: vertices < 5.20 m above LOCAL ground must be clear of GM_ASPHALT by >= 0.50 m;
    # overhead vertices >= 5.20 m above local ground must clear GM_ASPHALT by >= 5.35 m.
    xz = np.round(np.column_stack([wx, wz]), 3)
    uniq, inv = np.unique(xz, axis=0, return_inverse=True)
    u_gmax = np.zeros(len(uniq), dtype=np.float64)
    u_asph = np.zeros(len(uniq), dtype=bool)
    u_pad50 = np.zeros(len(uniq), dtype=bool)
    u_road_y = np.zeros(len(uniq), dtype=np.float64)
    u_has_road = np.zeros(len(uniq), dtype=bool)
    for i, (qx, qz) in enumerate(uniq):
        qx, qz = float(qx), float(qz)
        hits = idx.hits_at(qx, qz)
        if hits:
            u_gmax[i] = max(hy for _, hy, _ in hits)
            rys = [hy for m, hy, _ in hits if m in (0, 1, 10, 13)]
            if rys:
                u_asph[i] = True
                u_has_road[i] = True
                u_road_y[i] = max(rys)
        else:
            u_gmax[i] = idx.hgt_at(qx, qz)
        if _road_pad_hit(idx, qx, qz, pad=0.50):
            u_pad50[i] = True
    v_gmax = u_gmax[inv]
    v_asph = u_asph[inv]
    v_pad50 = u_pad50[inv]
    v_has_road = u_has_road[inv]
    v_road_y = u_road_y[inv]
    low_mask = (wy - v_gmax) < 5.20
    road_hits_low = int(np.sum(v_asph & low_mask))
    pad50_hits_low = int(np.sum(v_pad50 & low_mask))
    hi_mask = ~low_mask
    min_clear = 999.0
    worst_pt = None
    for k in np.where(hi_mask & v_has_road)[0]:
        clr = float(wy[k] - v_road_y[k])
        if clr < min_clear:
            min_clear = clr
            worst_pt = (round(float(wx[k]), 2), round(float(wy[k]), 2), round(float(wz[k]), 2), round(float(v_road_y[k]), 2))
    print(
        f"[pre-audit] verts={n} out_mask={out_mask} tha57={in_tha57} zob={in_zob} "
        f"road_hits_low={road_hits_low} pad50_low={pad50_hits_low} min_overhead_clear={min_clear:.3f}m worst={worst_pt}",
        flush=True,
    )
    if out_mask or in_tha57 or in_zob or road_hits_low or pad50_hits_low:
        bad = [k for k in range(n) if low_mask[k] and not mask.contains(wx[k], wz[k])]
        print("  out_mask samples:", [(round(wx[k], 2), round(wz[k], 2)) for k in bad[:8]], flush=True)
        pbad = [k for k in range(n) if low_mask[k] and v_pad50[k]]
        print("  pad50_low samples:", [(round(float(wx[k]), 2), round(float(wy[k]), 2), round(float(wz[k]), 2), vert_mats[k] if 'vert_mats' in dir() else '') for k in pbad[:30]], flush=True)
        from collections import Counter
        print("  pad50_low grouped:", Counter((round(float(wx[k])), round(float(wz[k]))) for k in pbad).most_common(12), flush=True)
        return False
    if min_clear < 5.35:
        print(f"  OVERHEAD CLEARANCE VIOLATION: {min_clear:.3f} < 5.35 at {worst_pt}", flush=True)
        return False
    return True


def finalize_and_pack_glb(src_path, dst_path, max_mib=2.20):
    """Repack GLB preserving exact baseline SOF0 JPEG / lossless PNG textures, 0 Draco/WebP/SOF2."""
    with open(src_path, "rb") as f:
        data = f.read()
    magic, version, _ = struct.unpack_from("<III", data, 0)
    assert magic == 0x46546C67 and version == 2
    json_len, json_type = struct.unpack_from("<II", data, 12)
    assert json_type == 0x4E4F534A
    gltf = json.loads(data[20 : 20 + json_len].decode("utf-8"))
    bin_hdr = 20 + json_len
    bin_len, bin_type = struct.unpack_from("<II", data, bin_hdr)
    assert bin_type == 0x004E4942
    bin_data = data[bin_hdr + 8 : bin_hdr + 8 + bin_len]

    for key in ("extensionsUsed", "extensionsRequired"):
        if key in gltf:
            gltf[key] = [e for e in gltf[key] if e not in ("KHR_draco_mesh_compression", "EXT_texture_webp")]
            if not gltf[key]:
                del gltf[key]

    images = gltf.get("images", [])
    bvs = gltf.get("bufferViews", [])
    img_bv_to_idx = {im["bufferView"]: idx for idx, im in enumerate(images) if "bufferView" in im}

    tex_lookup = {
        "ts_ped_atlas": ("ts_ped_atlas.png", "image/png"),
        "ts_signs_atlas": ("ts_signs_atlas.png", "image/png"),
        "ts_galv_diff": ("ts_galv_diff.jpg", "image/jpeg"),
        "ts_galv_nor": ("ts_galv_nor.jpg", "image/jpeg"),
        "ts_galv_rough": ("ts_galv_rough.jpg", "image/jpeg"),
        "ts_blackmetal_diff": ("ts_blackmetal_diff.jpg", "image/jpeg"),
        "ts_blackmetal_nor": ("ts_blackmetal_nor.jpg", "image/jpeg"),
        "ts_blackmetal_rough": ("ts_blackmetal_rough.jpg", "image/jpeg"),
        "ts_concrete_diff": ("ts_concrete_diff.jpg", "image/jpeg"),
        "ts_concrete_nor": ("ts_concrete_nor.jpg", "image/jpeg"),
        "ts_concrete_rough": ("ts_concrete_rough.jpg", "image/jpeg"),
    }

    new_bin = bytearray()
    new_bvs = []
    for bv_idx, bv in enumerate(bvs):
        orig_off = bv.get("byteOffset", 0)
        orig_len = bv["byteLength"]
        raw = bin_data[orig_off : orig_off + orig_len]
        new_bv = dict(bv)
        if bv_idx in img_bv_to_idx:
            im = images[img_bv_to_idx[bv_idx]]
            iname = str(im.get("name", "")).lower()
            replaced = False
            for stem, (fname, mime) in tex_lookup.items():
                if stem in iname:
                    raw = open(os.path.join(TEX_DIR, fname), "rb").read()
                    im["mimeType"] = mime
                    im["name"] = fname
                    replaced = True
                    break
            if not replaced:
                if raw[:8] == b"\x89PNG\r\n\x1a\n":
                    im["mimeType"] = "image/png"
                elif raw[:2] == b"\xff\xd8":
                    assert b"\xff\xc2" not in raw
                    im["mimeType"] = "image/jpeg"
        while len(new_bin) % 4 != 0:
            new_bin.append(0)
        new_bv["byteOffset"] = len(new_bin)
        new_bv["byteLength"] = len(raw)
        new_bin.extend(raw)
        new_bvs.append(new_bv)
    while len(new_bin) % 4 != 0:
        new_bin.append(0)
    gltf["bufferViews"] = new_bvs
    gltf["buffers"][0]["byteLength"] = len(new_bin)
    json_bytes = json.dumps(gltf, separators=(",", ":"), ensure_ascii=True).encode("utf-8")
    while len(json_bytes) % 4 != 0:
        json_bytes += b" "
    total_out = 12 + 8 + len(json_bytes) + 8 + len(new_bin)
    assert total_out <= int(max_mib * 1048576), f"GLB exceeds {max_mib} MiB: {total_out/1048576.0:.3f}"
    os.makedirs(os.path.dirname(dst_path), exist_ok=True)
    tmp_path = dst_path + ".tmp"
    with open(tmp_path, "wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, total_out))
        f.write(struct.pack("<II", len(json_bytes), 0x4E4F534A))
        f.write(json_bytes)
        f.write(struct.pack("<II", len(new_bin), 0x004E4942))
        f.write(new_bin)
    os.replace(tmp_path, dst_path)
    return len(data), total_out


def main():
    t0 = time.time()
    with open(PLAN_JSON, "r", encoding="utf-8") as f:
        plan = json.load(f)
    idx = fx.ExactFSBIndex()
    mask = rc.RedZoneMask()
    ay = float(idx.hgt_at(ANCHOR_X, ANCHOR_Z))
    print(f"[build] FSB idx ready ({time.time()-t0:.1f}s) anchor=({ANCHOR_X},{ANCHOR_Z}) ay={ay:.4f}", flush=True)

    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)

    mats = {
        "TS_GalvSteelDE":     make_pbr_mat("TS_GalvSteelDE", "ts_galv", roughness=0.40, metallic=0.88, normal_strength=0.80, spec=0.50),
        "TS_SignalBlackDE":   make_pbr_mat("TS_SignalBlackDE", "ts_blackmetal", roughness=0.50, metallic=0.22, normal_strength=0.55, spec=0.35),
        "TS_ConcreteFootingDE": make_pbr_mat("TS_ConcreteFootingDE", "ts_concrete", roughness=0.86, metallic=0.0, normal_strength=0.70, spec=0.22),
        "TS_LensRedLitDE":    make_glass_lens_mat("TS_LensRedLitDE", (0.86, 0.055, 0.035), roughness=0.13, spec=0.80),
        "TS_LensAmberLitDE":  make_glass_lens_mat("TS_LensAmberLitDE", (0.96, 0.62, 0.035), roughness=0.13, spec=0.80),
        "TS_LensGreenLitDE":  make_glass_lens_mat("TS_LensGreenLitDE", (0.045, 0.72, 0.24), roughness=0.13, spec=0.80),
        "TS_LensRedOffDE":    make_glass_lens_mat("TS_LensRedOffDE", (0.11, 0.024, 0.022), roughness=0.16, spec=0.65),
        "TS_LensAmberOffDE":  make_glass_lens_mat("TS_LensAmberOffDE", (0.13, 0.09, 0.020), roughness=0.16, spec=0.65),
        "TS_LensGreenOffDE":  make_glass_lens_mat("TS_LensGreenOffDE", (0.022, 0.10, 0.045), roughness=0.16, spec=0.65),
        "TS_PedAtlasDE":      make_atlas_mat("TS_PedAtlasDE", "ts_ped_atlas.png", roughness=0.17, metallic=0.04),
        "TS_SignsAtlasDE":    make_atlas_mat("TS_SignsAtlasDE", "ts_signs_atlas.png", roughness=0.24, metallic=0.03),
        "TS_SignalYellowDE":  make_solid_mat("TS_SignalYellowDE", (0.94, 0.76, 0.045), roughness=0.34, metallic=0.05, spec=0.55),
        "TS_SignWhiteDE":     make_solid_mat("TS_SignWhiteDE", (0.90, 0.91, 0.89), roughness=0.32, metallic=0.05, spec=0.45),
    }

    mb = MeshAcc(ANCHOR_X, ay, ANCHOR_Z)
    placed_juncs = []
    z350_uv = (0.004, 0.004, 0.496, 0.996)  # left cell of ts_signs_atlas.png (StVO Z350)

    for jk, jit in enumerate(plan["junctions"]):
        m = jit["mast"]
        mx, mz = float(m["x"]), float(m["z"])
        boom_yaw = float(m["boom_yaw_deg"])
        boom_len = float(m["boom_len"])
        head_offsets = [float(v) for v in m["head_offsets"]]
        add_stvo = str(m.get("add_stvo") or "none")

        ky, gy, _ = idx.kerb_verge_y(mx, mz)
        # visible FSB sidewalk/curb ground surface (max non-asphalt slab elevation)
        y_ref = visible_ground_y(idx, mx, mz)
        # Footing still buried >= FOOTING_BURY below EVERY ground sample in the
        # 0.22 m footprint ring (identical to register_traffic_signals.py check).
        gvals = [idx.max_ground_y(mx, mz), ky, idx.hgt_at(mx, mz)]
        for ox, oz in ((0.22, 0), (-0.22, 0), (0, 0.22), (0, -0.22)):
            gvals.append(idx.max_ground_y(mx + ox, mz + oz))
        gmin = min(gvals)
        y_bot = min(gmin, ky) - FOOTING_BURY

        brad = math.radians(boom_yaw)
        ux, uz = math.cos(brad), math.sin(brad)
        # Perpendicular horizontal basis for boxes along boom/vertical
        bx_boom = (ux, 0.0, uz)          # along boom
        by_perp = (uz, 0.0, -ux)         # lateral (right-handed: bx cross up = (ux,0,uz) x (0,1,0) = (-uz,0,ux); let's ensure right-handed orthonormal)
        # Right-handed check in world (wx,wy,wz): X=(1,0,0),Y=(0,1,0),Z=(0,0,1) right-handed.
        # bx=(ux,0,uz), bz=(0,1,0): bx x bz = (0*0 - uz*1, uz*0 - ux*0, ux*1 - 0*0) = (-uz, 0, ux).
        by_rh = (-uz, 0.0, ux)
        bz_up = (0.0, 1.0, 0.0)

        # Face direction: choose correct perpendicular to boom facing approaching traffic
        if m.get('face_dir'):
            fx_d, fz_d = float(m['face_dir'][0]), float(m['face_dir'][1])
        else:
            fx_d, fz_d = choose_face_dir(idx, mx, mz, boom_yaw, boom_len, head_offsets)

        # Lit state for this approach: alternate RED / GREEN per junction index.
        # Explicit override so QA View 2 (kirchbaunaer_markt) demonstrates GREEN while
        # QA View 1 (ulmen_nordhoff_altritter) shows RED.
        main_state = "red" if (jk % 2 == 0) else "green"
        if jit["id"] in ("kirchbaunaer_markt",):
            main_state = "green"

        # 1) Concrete footing (buried -0.95m) + steel base flange
        emit_cylinder(mb, mx, mz, y_bot, y_ref + 0.035, 0.21, 0.20, "TS_ConcreteFootingDE", segs=10, uv_scale=1.0, cap_bot=True, cap_top=True)
        emit_cylinder(mb, mx, mz, y_ref + 0.035, y_ref + 0.060, 0.155, 0.150, "TS_GalvSteelDE", segs=10, uv_scale=0.8, cap_top=True)
        # 4 anchor bolts on flange
        for k_b in range(4):
            ba = math.pi * 0.25 + k_b * math.pi * 0.5
            bx_b = mx + 0.115 * math.cos(ba)
            bz_b = mz + 0.115 * math.sin(ba)
            emit_cylinder(mb, bx_b, bz_b, y_ref + 0.06, y_ref + 0.095, 0.016, 0.016, "TS_GalvSteelDE", segs=6, uv_scale=0.5, cap_top=True)

        # 2) Vertical tapered mast shaft + curved elbow + horizontal cantilever boom as single swept tube
        pts = []
        rads = []
        # vertical shaft from y_ref+0.06 to MAST_SHAFT_TOP (straight)
        pts.append((mx, y_ref + 0.06, mz)); rads.append(MAST_BASE_R)
        pts.append((mx, y_ref + 3.20, mz)); rads.append(0.095)
        pts.append((mx, y_ref + MAST_SHAFT_TOP, mz)); rads.append(MAST_TOP_R)
        # curved elbow from vertical to horizontal along (ux, uz), radius ELBOW_R
        n_el = 7
        for ie in range(1, n_el + 1):
            th = (math.pi * 0.5) * (ie / float(n_el))
            off = ELBOW_R * (1.0 - math.cos(th))
            yv = MAST_SHAFT_TOP + ELBOW_R * math.sin(th)
            rv = MAST_TOP_R - 0.010 * (ie / float(n_el))
            pts.append((mx + ux * off, y_ref + yv, mz + uz * off))
            rads.append(rv)
        # straight horizontal boom from elbow end (offset ELBOW_R) to boom_len + 0.10
        boom_start_off = ELBOW_R
        boom_end_off = boom_len + 0.08
        pts.append((mx + ux * 2.4, y_ref + BOOM_Y, mz + uz * 2.4)); rads.append(BOOM_R)
        pts.append((mx + ux * boom_end_off, y_ref + BOOM_Y, mz + uz * boom_end_off)); rads.append(0.048)
        emit_tube(mb, pts, rads, "TS_GalvSteelDE", segs=10, uv_scale=1.6, cap_start=False, cap_end=True)

        # Clean Peitschenmast: smooth continuous curved elbow into the boom — NO floating
        # finial spike and NO floating collar at offset 0.05 (elbow tube is already smooth).
        # Compact flush clamp sleeve seated ON the horizontal boom just past the elbow tangent.
        boom_sleeve_off = ELBOW_R + 0.10
        emit_cylinder(mb, mx + ux * boom_sleeve_off, mz + uz * boom_sleeve_off, y_ref + BOOM_Y - 0.066, y_ref + BOOM_Y + 0.066, BOOM_R + 0.006, BOOM_R + 0.006, "TS_GalvSteelDE", segs=10, uv_scale=0.6)

        # Diagonal tension strut from mast (y_ref+5.42) to boom (offset 2.50, y_ref+BOOM_Y-0.02)
        strut_p0 = (mx + fx_d * 0.0, y_ref + TENSION_START_Y, mz + fz_d * 0.0)
        strut_p1 = (mx + ux * TENSION_BOOM_OFF, y_ref + BOOM_Y - 0.02, mz + uz * TENSION_BOOM_OFF)
        emit_tube(mb, [strut_p0, strut_p1], [0.026, 0.024], "TS_GalvSteelDE", segs=8, uv_scale=1.0, cap_start=True, cap_end=True)
        # Collars at strut ends
        emit_cylinder(mb, mx, mz, y_ref + TENSION_START_Y - 0.06, y_ref + TENSION_START_Y + 0.06, 0.088, 0.088, "TS_GalvSteelDE", segs=10, uv_scale=0.5)
        # Flush boom clamp sleeve hugging the boom surface (no protruding vertical stub above boom)
        emit_cylinder(mb, mx + ux * TENSION_BOOM_OFF, mz + uz * TENSION_BOOM_OFF, y_ref + BOOM_Y - 0.068, y_ref + BOOM_Y + 0.068, BOOM_R + 0.004, BOOM_R + 0.004, "TS_GalvSteelDE", segs=10, uv_scale=0.5)

        # 3) Overhead signal heads mounted on boom at head_offsets
        for hi, hoff in enumerate(head_offsets):
            hx = mx + ux * hoff
            hz = mz + uz * hoff
            hy = y_ref + OVERHEAD_HEAD_DY
            # Hanger bracket connecting boom down to top/back of head housing
            # Boom center is at y_ref + BOOM_Y; head top ~ hy + HEAD_H/2 = y_ref + 7.05
            bracket_top = y_ref + BOOM_Y + 0.07
            bracket_bot = hy + HEAD_H * 0.5 - 0.02
            bh_c = 0.5 * (bracket_top + bracket_bot)
            bh_h = 0.5 * (bracket_top - bracket_bot)
            # Bracket centered at boom/head axis (hx, hz) — wraps boom and touches head top
            emit_box(mb, (hx, bh_c, hz), bx_boom, by_rh, bz_up, 0.055, 0.062, bh_h, "TS_SignalBlackDE", uv_scale=0.5)
            # Clamp collar around boom tube
            emit_cylinder(mb, hx, hz, y_ref + BOOM_Y - 0.070, y_ref + BOOM_Y + 0.070, BOOM_R + 0.005, BOOM_R + 0.005, "TS_GalvSteelDE", segs=8, uv_scale=0.5)
            # Signal head slightly offset toward viewer/face side? Center head at (hx - fx_d*0.02, hy, hz - fz_d*0.02) so bracket/housing overlap cleanly
            emit_signal_head(mb, hx - fx_d * 0.02, hy, hz - fz_d * 0.02, (fx_d, fz_d), main_state)

        # 4) Secondary low 3-lens signal head mounted on mast at LOW_HEAD_DY
        low_cx = mx + fx_d * 0.27
        low_cz = mz + fz_d * 0.27
        low_cy = y_ref + LOW_HEAD_DY
        # Mounting arm from mast center to head back
        arm_cx = mx + fx_d * 0.14
        arm_cz = mz + fz_d * 0.14
        arm_bx = (-fz_d, 0.0, fx_d)
        arm_by = (fx_d, 0.0, fz_d)
        emit_box(mb, (arm_cx, low_cy + 0.25, arm_cz), arm_bx, arm_by, bz_up, 0.055, 0.135, 0.055, "TS_GalvSteelDE", uv_scale=0.5)
        emit_box(mb, (arm_cx, low_cy - 0.25, arm_cz), arm_bx, arm_by, bz_up, 0.055, 0.135, 0.055, "TS_GalvSteelDE", uv_scale=0.5)
        emit_signal_head(mb, low_cx, low_cy, low_cz, (fx_d, fz_d), main_state)

        # 5) StVO sign plate on mast if requested (Z205 / Z350) at y_ref + 4.35 facing approaching traffic
        if add_stvo == "z350":
            emit_stvo_plate(mb, mx, y_ref + 4.35, mz, (fx_d, fz_d), 0.60, 0.60, z350_uv, mat_front="TS_SignsAtlasDE", back_standoff=0.122)
        elif add_stvo == "z205":
            # Use yellow/white diamond-ish plate built from TS_SignWhiteDE / yellow border? Use simple white bordered priority sign
            # Reuse white plate with dark inner diamond: crisp solid sign box
            sp_x = mx + fx_d * 0.135
            sp_z = mz + fz_d * 0.135
            sp_y = y_ref + 4.35
            rb_x = (fz_d, 0.0, -fx_d)
            rb_y = (fx_d, 0.0, fz_d)
            emit_box(mb, (sp_x, sp_y, sp_z), rb_x, rb_y, bz_up, 0.30, 0.014, 0.30, "TS_SignWhiteDE", uv_scale=0.5)
            # Yellow diamond rotated 45 deg on front face using 4 triangles
            d_s = 0.245
            up_o = bz_up
            right_o = rb_x
            f_off = (sp_x + fx_d * 0.018, sp_y, sp_z + fz_d * 0.018)
            # diamond vertices: top, right, bottom, left
            def dp(sr, su):
                return (f_off[0] + right_o[0] * sr + up_o[0] * su, f_off[1] + sr * 0.0 + su, f_off[2] + right_o[2] * sr)
            v_t, v_r, v_b, v_l = dp(0, d_s), dp(d_s, 0), dp(0, -d_s), dp(-d_s, 0)
            v_wt, v_wr, v_wb, v_wl = dp(0, 0.205), dp(0.205, 0), dp(0, -0.205), dp(-0.205, 0)
            # yellow outer diamond
            mb.add_tri_dir(v_t, v_r, v_wr, rb_y, "TS_SignalYellowDE", [(0.5, 1.0), (1.0, 0.5), (0.75, 0.5)])
            mb.add_tri_dir(v_t, v_wr, v_wt, rb_y, "TS_SignalYellowDE", [(0.5, 1.0), (0.75, 0.5), (0.5, 0.75)])
            mb.add_tri_dir(v_r, v_b, v_wb, rb_y, "TS_SignalYellowDE", [(1.0, 0.5), (0.5, 0.0), (0.5, 0.25)])
            mb.add_tri_dir(v_r, v_wb, v_wr, rb_y, "TS_SignalYellowDE", [(1.0, 0.5), (0.5, 0.25), (0.75, 0.5)])
            mb.add_tri_dir(v_b, v_l, v_wl, rb_y, "TS_SignalYellowDE", [(0.5, 0.0), (0.0, 0.5), (0.25, 0.5)])
            mb.add_tri_dir(v_b, v_wl, v_wb, rb_y, "TS_SignalYellowDE", [(0.5, 0.0), (0.25, 0.5), (0.5, 0.25)])
            mb.add_tri_dir(v_l, v_t, v_wt, rb_y, "TS_SignalYellowDE", [(0.0, 0.5), (0.5, 1.0), (0.5, 0.75)])
            mb.add_tri_dir(v_l, v_wt, v_wl, rb_y, "TS_SignalYellowDE", [(0.0, 0.5), (0.5, 0.75), (0.25, 0.5)])
            # white inner diamond cleanly proud slightly (0.004m further)
            f_off2 = (f_off[0] + fx_d * 0.004, f_off[1], f_off[2] + fz_d * 0.004)
            def dp2(sr, su):
                return (f_off2[0] + right_o[0] * sr, f_off2[1] + su, f_off2[2] + right_o[2] * sr)
            mb.add_quad_dir(dp2(0, 0.19), dp2(0.19, 0), dp2(0, -0.19), dp2(-0.19, 0), rb_y, "TS_SignWhiteDE", [(0.5, 1), (1, 0.5), (0.5, 0), (0, 0.5)])
            EMIT_STATS["signs"] += 1
        # Back bracket for mast sign
        if add_stvo == "z350":
            emit_box(mb, (mx + fx_d * 0.10, y_ref + 4.35, mz + fz_d * 0.10), (fz_d, 0.0, -fx_d), (fx_d, 0.0, fz_d), bz_up, 0.065, 0.032, 0.065, "TS_GalvSteelDE", uv_scale=0.4)
        elif add_stvo == "z205":
            emit_box(mb, (mx + fx_d * 0.115, y_ref + 4.35, mz + fz_d * 0.115), (fz_d, 0.0, -fx_d), (fx_d, 0.0, fz_d), bz_up, 0.065, 0.035, 0.065, "TS_GalvSteelDE", uv_scale=0.4)

        # 6) Yellow Anforderungstaster call box on mast at TASTER_DY facing sidewalk/lateral
        # Determine side direction: opposite to the dominant road asphalt direction from mast
        t_angs = [0, 45, 90, 135, 180, 225, 270, 315]
        # choose lateral side perpendicular to road (try boom_perp and face_dir perpendiculars): use fz_d,-fx_d or -fz_d,fx_d whichever has LESS asphalt nearby
        best_t = None
        for tx, tz in ((fz_d, -fx_d), (-fz_d, fx_d)):
            n_asph = 0
            for dd in (1.0, 2.0, 3.5, 5.0):
                if _road_hit_any(idx, mx + tx * dd, mz + tz * dd):
                    n_asph += 1
            if best_t is None or n_asph < best_t[0]:
                best_t = (n_asph, tx, tz)
        t_dx, t_dz = best_t[1], best_t[2]
        emit_taster_box(mb, mx, mz, y_ref, (t_dx, t_dz), pole_radius=mast_shaft_radius(TASTER_DY))

        # 7) Pedestrian signal poles for this junction
        ped_records = []
        for pi, p in enumerate(jit["peds"]):
            px, pz = float(p["x"]), float(p["z"])
            pyaw = float(p["yaw_deg"])
            prad = math.radians(pyaw)
            pfx, pfz = math.cos(prad), math.sin(prad)

            pky, pgy, _ = idx.kerb_verge_y(px, pz)
            py_ref = visible_ground_y(idx, px, pz)
            pgvals = [idx.max_ground_y(px, pz), pky, idx.hgt_at(px, pz)]
            for ox, oz in ((0.22, 0), (-0.22, 0), (0, 0.22), (0, -0.22)):
                pgvals.append(idx.max_ground_y(px + ox, pz + oz))
            pgmin = min(pgvals)
            py_bot = min(pgmin, pky) - FOOTING_BURY

            # Footing + galvanized ped pole up to py_ref + PED_POLE_H
            emit_cylinder(mb, px, pz, py_bot, py_ref + 0.03, 0.145, 0.14, "TS_ConcreteFootingDE", segs=10, uv_scale=1.0, cap_bot=True, cap_top=True)
            emit_cylinder(mb, px, pz, py_ref + 0.03, py_ref + PED_POLE_H, PED_POLE_R, 0.044, "TS_GalvSteelDE", segs=10, uv_scale=1.6, cap_top=True)
            # Cap finial
            emit_cylinder(mb, px, pz, py_ref + PED_POLE_H, py_ref + PED_POLE_H + 0.045, 0.052, 0.018, "TS_GalvSteelDE", segs=8, uv_scale=0.5, cap_top=True)

            # Pedestrian state alternates across poles/junctions
            if main_state == "green":
                p_state = "red"
            else:
                p_state = "green" if (pi % 2 == 0) else "red"
            # Ped signal head mounted on front of pole facing road (pfx, pfz)
            ph_cx = px + pfx * (PED_POLE_R + 0.015 + PED_BOX_D * 0.5)
            ph_cz = pz + pfz * (PED_POLE_R + 0.015 + PED_BOX_D * 0.5)
            ph_cy = py_ref + PED_HEAD_DY
            # Mounting strap/bracket around pole at top & bottom of head
            emit_box(mb, (px + pfx * 0.05, ph_cy + 0.22, pz + pfz * 0.05), (pfz, 0.0, -pfx), (pfx, 0.0, pfz), bz_up, 0.045, 0.05, 0.045, "TS_GalvSteelDE", uv_scale=0.4)
            emit_box(mb, (px + pfx * 0.05, ph_cy - 0.22, pz + pfz * 0.05), (pfz, 0.0, -pfx), (pfx, 0.0, pfz), bz_up, 0.045, 0.05, 0.045, "TS_GalvSteelDE", uv_scale=0.4)
            emit_ped_head(mb, ph_cx, ph_cy, ph_cz, (pfx, pfz), p_state)

            # StVO Z350 crosswalk sign above pedestrian head (py_ref + PED_SIGN_DY)
            emit_stvo_plate(mb, px, py_ref + PED_SIGN_DY, pz, (pfx, pfz), PED_SIGN_SZ, PED_SIGN_SZ, z350_uv, mat_front="TS_SignsAtlasDE", back_standoff=0.068)
            # Clamp bracket behind Z350
            emit_box(mb, (px + pfx * 0.035, py_ref + PED_SIGN_DY, pz + pfz * 0.035), (pfz, 0.0, -pfx), (pfx, 0.0, pfz), bz_up, 0.045, 0.033, 0.045, "TS_GalvSteelDE", uv_scale=0.4)

            # Yellow Anforderungstaster mounted on pole side facing pedestrian approach
            # Pick side perpendicular to road face: (pfz, -pfx) or (-pfz, pfx) — outside road
            best_td = None
            for tx, tz in ((pfz, -pfx), (-pfz, pfx)):
                n_asph = 0
                for dd in (1.0, 2.2, 4.0):
                    if _road_hit_any(idx, px + tx * dd, pz + tz * dd):
                        n_asph += 1
                if best_td is None or n_asph < best_td[0]:
                    best_td = (n_asph, tx, tz)
            emit_taster_box(mb, px, pz, py_ref, (best_td[1], best_td[2]), pole_radius=ped_pole_radius(TASTER_DY))
            EMIT_STATS["ped_poles"] += 1

            ped_records.append({
                "x": round(px, 3), "z": round(pz, 3), "y_ref": round(py_ref, 4), "y_bot": round(py_bot, 4),
                "yaw_deg": pyaw, "ped_state": p_state, "pole_top_rel": PED_POLE_H + 0.045,
            })
        EMIT_STATS["masts"] += 1

        placed_juncs.append({
            "id": jit["id"], "name": jit["name"], "center": jit["center"],
            "mast": {
                "x": round(mx, 3), "z": round(mz, 3), "y_ref": round(y_ref, 4), "y_bot": round(y_bot, 4),
                "boom_yaw_deg": boom_yaw, "boom_len": boom_len, "head_offsets": head_offsets,
                "face_dir": [round(fx_d, 5), round(fz_d, 5)], "main_state": main_state,
                "mast_top_rel": round(BOOM_Y + BOOM_R, 3),
                "max_road_y": float(m["max_road_y"]),
                "overhead_head_bottom_rel": round(OVERHEAD_HEAD_DY - BACKPLATE_H * 0.5, 3),
                "overhead_min_clearance_m": round((y_ref + OVERHEAD_HEAD_DY - BACKPLATE_H * 0.5) - float(m["max_road_y"]), 3),
            },
            "peds": ped_records,
        })
        print(
            f"[build] {jit['id']:30s} mast=({mx:8.2f},{mz:8.2f}) face=({fx_d:+.2f},{fz_d:+.2f}) state={main_state} "
            f"clr_min={placed_juncs[-1]['mast']['overhead_min_clearance_m']:.2f}m peds={len(ped_records)}",
            flush=True,
        )

    print(f"[build] mesh: verts={len(mb.verts)} faces={len(mb.faces)} stats={EMIT_STATS}", flush=True)
    ok_pre = run_pre_audit(mb, idx, mask)
    if not ok_pre:
        raise RuntimeError("Pre-export hard-gate audit failed!")

    mesh = bpy.data.meshes.new(LID + "_Mesh")
    mesh.from_pydata(mb.verts, [], mb.faces)
    uniq_mats = []
    mat_to_idx = {}
    for mn in mb.face_mats:
        if mn not in mat_to_idx:
            mat_to_idx[mn] = len(uniq_mats)
            uniq_mats.append(mn)
    for mn in uniq_mats:
        mesh.materials.append(mats[mn])
    uv_layer = mesh.uv_layers.new(name="UVMap")
    mesh.polygons.foreach_set("material_index", [mat_to_idx[mn] for mn in mb.face_mats])
    mesh.polygons.foreach_set("use_smooth", mb.face_smooth)
    loop_uvs = []
    for face_uvs in mb.face_uvs:
        for (u, v) in face_uvs:
            loop_uvs.extend((u, v))
    uv_layer.data.foreach_set("uv", loop_uvs)
    mesh.update()
    mesh.validate(clean_customdata=False)

    # Weld coincident vertices so smooth tubes/cylinders share vertices and the
    # exported GLB stays compact (<= 2.20 MiB) with clean smooth shading.
    import bmesh
    bm_weld = bmesh.new()
    bm_weld.from_mesh(mesh)
    n_before_weld = len(bm_weld.verts)
    bmesh.ops.remove_doubles(bm_weld, verts=list(bm_weld.verts), dist=0.0005)
    n_after_weld = len(bm_weld.verts)
    bm_weld.to_mesh(mesh)
    bm_weld.free()
    mesh.update()
    print(f"[build] vertex weld: {n_before_weld} -> {n_after_weld}", flush=True)

    obj = bpy.data.objects.new(LID, mesh)
    bpy.context.collection.objects.link(obj)

    os.makedirs(OUT_DIR, exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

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
    _, final_sz = finalize_and_pack_glb(raw_glb, OUT_GLB, max_mib=2.20)
    try:
        os.remove(raw_glb)
    except OSError:
        pass
    print(f"[build] exported {OUT_GLB}: final={final_sz/1048576.0:.4f} MiB (<= 2.20 MiB) ({time.time()-t0:.1f}s)", flush=True)

    manifest = {
        "id": LID,
        "module": "mz_traffic_signals",
        "title": "Baunatal Red-Zone German Peitschenmast Traffic Signal Cantilevers & Pedestrian Signal Poles",
        "anchor_xz": [ANCHOR_X, ANCHOR_Z],
        "anchor_y": round(ay, 5),
        "radius": RADIUS,
        "glb": f"landmarks/{LID}.glb",
        "glb_size_mib": round(final_sz / 1048576.0, 4),
        "counts": {
            "junctions": len(placed_juncs),
            "cantilever_masts": EMIT_STATS["masts"],
            "pedestrian_poles": EMIT_STATS["ped_poles"],
            "signal_heads": EMIT_STATS["heads"],
            "ped_signal_heads": EMIT_STATS["ped_heads"],
            "anforderungstaster": EMIT_STATS["tasters"],
            "stvo_signs": EMIT_STATS["signs"],
        },
        "vertices": n_after_weld,
        "vertices_unwelded": len(mb.verts),
        "triangles": int(sum(max(1, len(f) - 2) for f in mb.faces)),
        "materials": uniq_mats,
        "construction": {
            "footing_buried_below_min_ground_m": FOOTING_BURY,
            "boom_clearance_y_rel_m": BOOM_Y,
            "overhead_head_bottom_rel_m": round(OVERHEAD_HEAD_DY - BACKPLATE_H * 0.5, 3),
            "min_road_clearance_required_m": 5.35,
            "peitschenmast_finial": "none (smooth continuous curved elbow)",
            "anforderungstaster_center_rel_ground_m": TASTER_DY,
            "anforderungstaster_mount_offset_formula": "pole_radius + box_depth/2 - 0.01",
        },
        "junctions": placed_juncs,
    }
    with open(OUT_MANIFEST, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=1, ensure_ascii=True)
    print(f"[build] manifest: {OUT_MANIFEST}", flush=True)


if __name__ == "__main__":
    main()
