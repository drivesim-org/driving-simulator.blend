#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_glass_atriums.py -- Blender builder for bz_baunatal_glass_interiors.glb

Builds visible, high-depth parallax glass-atrium interiors + open entrance
vestibules right on the street facades of Baunatal's three iconic modern glass
landmarks (anchored at (855.0, -355.0), y from FSB):
  1. Cineplex Baunatal Lobby & Entrance (Friedrich-Ebert-Allee, MZ-17)
     - West glass lobby bay (u -18.50..11.30): glowing movie-poster lightboxes,
       ticket/popcorn concession counter with glowing menus, grand lobby
       staircase with steel handrails & lit risers, warm recessed downlights,
       cobalt-blue & red cinema neon accents.
     - East open sliding-glass entrance vestibule (u 6.95..14.05, 2.3m deep)
       with red carpet runner, bright ticket backdrop, stone entrance steps
       and east upper poster lightboxes flanking the existing CINEPLEX sign.
  2. Rathaus Baunatal Foyer & Buergerservice (West colonnade, MZ-17/21)
     - Ground-floor glazed Buergerservice atrium bay (2.16m deep, 3.36m tall)
       with warm oak slat walls, limestone floor, interior columns, wood
       reception counters, service signs, grand central staircase with steel
       handrail and glowing upper portal, pendant lamps & downlights.
     - Protruding revolving/sliding glass entrance vestibule with canopy and
       broad stone steps.
     - Illuminated upper-floor lit office bays along F1..F3 glazing (backdrop
       with blinds, desks, shelves and interior depth boxes) behind new clear
       glass curtain panels with bronze mullions.
  3. AquaPark Baunatal Indoor Pool Atrium (Altenritter Str., Z2)
     - Deep 2.3m North Gallery glass-fronted indoor pool atrium bay:
       turquoise illuminated pool with lane lines & floating lane ropes,
       mosaic inner walls + coping, stainless pool ladders, two intertwined
       curving indoor waterslide tubes (orange + yellow), palm-court loungers
       with striped towels, potted decorative palms, palm mural & AQUAPARK
       BAUNATAL signs, warm perforated acoustic ceiling beams & pendant lamps.
     - Open sliding-glass pool entrance portal with stone steps.

Output: exports/bz_baunatal_glass_interiors_raw.glb -> compacted to
docs/game_assets/landmarks/bz_baunatal_glass_interiors.glb (<= 2.50 MiB,
SOF0 JPEG / PNG only, zero Cyrillic, zero baked trees, zero origami cars,
zero masks).

Run via:
  /home/user/.local/bin/drivesim-run blender -- blender --background -t 2 \
    --python-exit-code 1 --python .../interiors_glass_atriums/build_glass_atriums.py
"""

import json
import math
import os
import sys
import time

import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = os.path.dirname(os.path.dirname(BASE_DIR))
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
for _p in (BASE_DIR, REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import baunatal_core_fsb_utils as fsu

LID = "bz_baunatal_glass_interiors"
TEX_DIR = os.path.join(BASE_DIR, "textures")
UV_JSON = os.path.join(TEX_DIR, "atrium_atlas_uv.json")
OUT_DIR = os.path.join(BASE_DIR, "exports")
OUT_RAW = os.path.join(OUT_DIR, LID + "_raw.glb")
OUT_FINAL = os.path.join(OUT_DIR, LID + ".glb")
DST_FINAL = os.path.join("/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks", LID + ".glb")
MANIFEST_JSON = os.path.join(BASE_DIR, "atrium_manifest.json")

ANCHOR_X, ANCHOR_Z = 590.0, -545.0
RADIUS = 620.0
TILES_Z4 = [(401, 398), (402, 398), (401, 399), (402, 399), (401, 400), (402, 400)]
TILES_Z2 = [(400, 398), (400, 399), (401, 398), (401, 399), (402, 398), (402, 399)]

# Site frames (world wx East, wy Up, wz South)
# Cineplex front curtain plane: c + u*tan + dn*nout
C_C = (802.1484762, -368.54898279)
C_TAN = (0.99818766, -0.06017797)
C_NR = (0.06017797, 0.99818766)  # outward toward FEA (+z)
# Rathaus main front plane: p0 + u*t + o*n
R_K = 0.02453
R_NL = math.hypot(R_K, 1.0)
R_T = (1.0 / R_NL, R_K / R_NL)
R_N = (R_K / R_NL, -1.0 / R_NL)  # outward toward street (-z)
R_P0 = (912.0, R_K * 912.0 - 311.163)
# AquaPark North Gallery front: p0 + u*uq + dn*nq
A_YAW = math.radians(-1.4)
A_U = (math.cos(A_YAW), math.sin(A_YAW))
A_N = (math.sin(A_YAW), -math.cos(A_YAW))  # outward toward street (-z)
A_P0 = (390.5, -707.2)

UPW = (0.0, 1.0, 0.0)


def cine_w(u, dn, y):
    return (C_C[0] + u * C_TAN[0] + dn * C_NR[0], y, C_C[1] + u * C_TAN[1] + dn * C_NR[1])


def rath_w(u, o, y):
    return (R_P0[0] + u * R_T[0] + o * R_N[0], y, R_P0[1] + u * R_T[1] + o * R_N[1])


def aqua_w(u, dn, y):
    return (A_P0[0] + u * A_U[0] + dn * A_N[0], y, A_P0[1] + u * A_U[1] + dn * A_N[1])


C_BX = (C_TAN[0], 0.0, C_TAN[1])
C_BZ = (C_NR[0], 0.0, C_NR[1])
R_BX = (R_T[0], 0.0, R_T[1])
R_BZ = (R_N[0], 0.0, R_N[1])
A_BX = (A_U[0], 0.0, A_U[1])
A_BZ = (A_N[0], 0.0, A_N[1])


def neg(v):
    return (-v[0], -v[1], -v[2])


# ==============================================================================
# Mesh accumulator (world coords -> Blender local coordinates)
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
        self.tri_count = 0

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
        self.tri_count += max(1, len(pts_w) - 2)

    def add_quad_dir(self, p0, p1, p2, p3, normal_hint_w, mat_name, uvs=None, smooth=False):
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
            self.add_face_w([p0, p3, p2, p1], mat_name, [uvs[0], uvs[3], uvs[2], uvs[1]], smooth=smooth)


def tile_uv(u0, u1, v0, v1, scale_u, scale_v=None):
    if scale_v is None:
        scale_v = scale_u
    return [(u0 / scale_u, v0 / scale_v), (u1 / scale_u, v0 / scale_v),
            (u1 / scale_u, v1 / scale_v), (u0 / scale_u, v1 / scale_v)]


def emit_box(mb, center_w, bx, by, bz, hx, hy, hz, mat_name, uv_scale=1.0, faces=None):
    """Oriented box with orthonormal world vectors bx/by/bz and half extents."""
    c = center_w
    ex = (bx[0] * hx, bx[1] * hx, bx[2] * hx)
    ey = (by[0] * hy, by[1] * hy, by[2] * hy)
    ez = (bz[0] * hz, bz[1] * hz, bz[2] * hz)

    def P(sx, sy, sz):
        return (c[0] + sx * ex[0] + sy * ey[0] + sz * ez[0],
                c[1] + sx * ex[1] + sy * ey[1] + sz * ez[1],
                c[2] + sx * ex[2] + sy * ey[2] + sz * ez[2])

    all_faces = [
        ("+x", (P(1, -1, -1), P(1, 1, -1), P(1, 1, 1), P(1, -1, 1), bx, 2 * hz, 2 * hy)),
        ("-x", (P(-1, -1, -1), P(-1, 1, -1), P(-1, 1, 1), P(-1, -1, 1), neg(bx), 2 * hz, 2 * hy)),
        ("+y", (P(-1, 1, -1), P(1, 1, -1), P(1, 1, 1), P(-1, 1, 1), by, 2 * hx, 2 * hz)),
        ("-y", (P(-1, -1, -1), P(1, -1, -1), P(1, -1, 1), P(-1, -1, 1), neg(by), 2 * hx, 2 * hz)),
        ("+z", (P(-1, -1, 1), P(1, -1, 1), P(1, 1, 1), P(-1, 1, 1), bz, 2 * hx, 2 * hy)),
        ("-z", (P(-1, -1, -1), P(1, -1, -1), P(1, 1, -1), P(-1, 1, -1), neg(bz), 2 * hx, 2 * hy)),
    ]
    for tag, (p0, p1, p2, p3, nh, w1, w2) in all_faces:
        if faces is not None and tag not in faces:
            continue
        mb.add_quad_dir(p0, p1, p2, p3, nh, mat_name,
                        tile_uv(0.0, w1, 0.0, w2, uv_scale, uv_scale))


def emit_tube_path(mb, pts, r, mat_name, segs=8, uv_scale=1.0, r_end=None, cap_ends=False):
    """Swept circular tube along a 3D world polyline with parallel-transport frames."""
    n = len(pts)
    if n < 2:
        return
    # tangents
    tans = []
    for i in range(n):
        if i == 0:
            d = (pts[1][0] - pts[0][0], pts[1][1] - pts[0][1], pts[1][2] - pts[0][2])
        elif i == n - 1:
            d = (pts[-1][0] - pts[-2][0], pts[-1][1] - pts[-2][1], pts[-1][2] - pts[-2][2])
        else:
            d = (pts[i + 1][0] - pts[i - 1][0], pts[i + 1][1] - pts[i - 1][1], pts[i + 1][2] - pts[i - 1][2])
        dl = math.sqrt(d[0] ** 2 + d[1] ** 2 + d[2] ** 2) or 1.0
        tans.append((d[0] / dl, d[1] / dl, d[2] / dl))
    # initial normal
    t0 = tans[0]
    if abs(t0[1]) < 0.9:
        ref = (0.0, 1.0, 0.0)
    else:
        ref = (1.0, 0.0, 0.0)
    nvec = (t0[1] * ref[2] - t0[2] * ref[1], t0[2] * ref[0] - t0[0] * ref[2], t0[0] * ref[1] - t0[1] * ref[0])
    nl = math.sqrt(sum(x * x for x in nvec)) or 1.0
    nvec = tuple(x / nl for x in nvec)
    frames = []
    s_acc = 0.0
    slist = [0.0]
    for i in range(n):
        ti = tans[i]
        if i > 0:
            # parallel transport normal
            dot = nvec[0] * ti[0] + nvec[1] * ti[1] + nvec[2] * ti[2]
            nvec = (nvec[0] - dot * ti[0], nvec[1] - dot * ti[1], nvec[2] - dot * ti[2])
            nl = math.sqrt(sum(x * x for x in nvec)) or 1.0
            nvec = tuple(x / nl for x in nvec)
            ds = math.sqrt((pts[i][0] - pts[i - 1][0]) ** 2 + (pts[i][1] - pts[i - 1][1]) ** 2 + (pts[i][2] - pts[i - 1][2]) ** 2)
            s_acc += ds
            slist.append(s_acc)
        bvec = (ti[1] * nvec[2] - ti[2] * nvec[1], ti[2] * nvec[0] - ti[0] * nvec[2], ti[0] * nvec[1] - ti[1] * nvec[0])
        frames.append((nvec, bvec))
    rings = []
    for i in range(n):
        ti = tans[i]
        nv, bv = frames[i]
        rr = r if r_end is None else (r + (r_end - r) * i / float(n - 1))
        ring = []
        for k in range(segs):
            a = 2.0 * math.pi * k / segs
            ca, sa = math.cos(a), math.sin(a)
            ox = rr * (ca * nv[0] + sa * bv[0])
            oy = rr * (ca * nv[1] + sa * bv[1])
            oz = rr * (ca * nv[2] + sa * bv[2])
            ring.append((pts[i][0] + ox, pts[i][1] + oy, pts[i][2] + oz))
        rings.append(ring)
    for i in range(n - 1):
        ti = tans[i]
        for k in range(segs):
            k2 = (k + 1) % segs
            am = 2.0 * math.pi * (k + 0.5) / segs
            nv, bv = frames[i]
            ca, sa = math.cos(am), math.sin(am)
            nh = (ca * nv[0] + sa * bv[0], ca * nv[1] + sa * bv[1], ca * nv[2] + sa * bv[2])
            mb.add_quad_dir(rings[i][k], rings[i][k2], rings[i + 1][k2], rings[i + 1][k],
                            nh, mat_name,
                            [(k / segs, slist[i] / uv_scale), ((k + 1) / segs, slist[i] / uv_scale),
                             ((k + 1) / segs, slist[i + 1] / uv_scale), (k / segs, slist[i + 1] / uv_scale)],
                            smooth=True)
    if cap_ends:
        for idx_c, sgn in ((0, -1.0), (n - 1, 1.0)):
            ti = tans[idx_c]
            nh = (ti[0] * sgn, ti[1] * sgn, ti[2] * sgn)
            ring = rings[idx_c]
            c = pts[idx_c]
            for k in range(segs):
                k2 = (k + 1) % segs
                mb.add_quad_dir(c, ring[k], ring[k2], c, nh, mat_name, [(0.5, 0.5), (0, 0), (1, 0), (0.5, 0.5)])


def emit_tube(mb, p0, p1, radius, mat_name, segs=6, uv_scale=1.0):
    emit_tube_path(mb, [p0, p1], radius, mat_name, segs=segs, uv_scale=uv_scale)


def emit_cyl(mb, wx, wz, y0, y1, r0, r1, mat_name, segs=10, uv_scale=1.0, cap_top=True):
    pts = [(wx, y0, wz), (wx, y1, wz)]
    emit_tube_path(mb, pts, r0, mat_name, segs=segs, uv_scale=uv_scale, r_end=r1)
    if cap_top:
        nh = (0.0, 1.0, 0.0)
        ring = []
        for k in range(segs):
            a = 2.0 * math.pi * k / segs
            ring.append((wx + r1 * math.cos(a), y1, wz + r1 * math.sin(a)))
        for k in range(segs):
            k2 = (k + 1) % segs
            mb.add_quad_dir((wx, y1, wz), ring[k2], ring[k], (wx, y1, wz), nh, mat_name,
                            [(0.5, 0.5), (0.5 + 0.5 * math.cos(2 * math.pi * (k + 1) / segs), 0.5 + 0.5 * math.sin(2 * math.pi * (k + 1) / segs)),
                             (0.5 + 0.5 * math.cos(2 * math.pi * k / segs), 0.5 + 0.5 * math.sin(2 * math.pi * k / segs)), (0.5, 0.5)])


def emit_disc_h(mb, wx, wy, wz, r, mat_name, segs=10, face_up=False, v=0.5):
    nh = (0.0, 1.0 if face_up else -1.0, 0.0)
    ring = []
    for k in range(segs):
        a = 2.0 * math.pi * k / segs
        ring.append((wx + r * math.cos(a), wy, wz + r * math.sin(a)))
    for k in range(segs):
        k2 = (k + 1) % segs
        if face_up:
            mb.add_quad_dir((wx, wy, wz), ring[k], ring[k2], (wx, wy, wz), nh, mat_name,
                            [(0.5, v), (0.5 + 0.5 * math.cos(2 * math.pi * k / segs), v + 0.45 * math.sin(2 * math.pi * k / segs)),
                             (0.5 + 0.5 * math.cos(2 * math.pi * k2 / segs), v + 0.45 * math.sin(2 * math.pi * k2 / segs)), (0.5, v)])
        else:
            mb.add_quad_dir((wx, wy, wz), ring[k2], ring[k], (wx, wy, wz), nh, mat_name,
                            [(0.5, v), (0.5 + 0.5 * math.cos(2 * math.pi * k2 / segs), v + 0.45 * math.sin(2 * math.pi * k2 / segs)),
                             (0.5 + 0.5 * math.cos(2 * math.pi * k / segs), v + 0.45 * math.sin(2 * math.pi * k / segs)), (0.5, v)])


def emit_sphere(mb, cw, r, mat_name, segs=8, rings=4, v0=0.02, v1=0.98):
    cx, cy, cz = cw
    for j in range(rings):
        th0 = math.pi * j / rings
        th1 = math.pi * (j + 1) / rings
        for k in range(segs):
            a0 = 2.0 * math.pi * k / segs
            a1 = 2.0 * math.pi * (k + 1) / segs
            def pt(th, a):
                return (cx + r * math.sin(th) * math.cos(a), cy + r * math.cos(th), cz + r * math.sin(th) * math.sin(a))
            p0 = pt(th0, a0); p1 = pt(th0, a1); p2 = pt(th1, a1); p3 = pt(th1, a0)
            am = 0.5 * (a0 + a1); tm = 0.5 * (th0 + th1)
            nh = (math.sin(tm) * math.cos(am), math.cos(tm), math.sin(tm) * math.sin(am))
            uvs = [(k / segs, 1.0 - j / rings), ((k + 1) / segs, 1.0 - j / rings),
                   ((k + 1) / segs, 1.0 - (j + 1) / rings), (k / segs, 1.0 - (j + 1) / rings)]
            uv2 = [(u0 * (v1 - v0) + v0, vv) for (u0, vv) in uvs]
            if j == 0:
                mb.add_quad_dir(p0, p1, p2, p0, nh, mat_name, uv2, smooth=True)
            elif j == rings - 1:
                mb.add_quad_dir(p0, p1, p1, p3, nh, mat_name, uv2, smooth=True)
            else:
                mb.add_quad_dir(p0, p1, p2, p3, nh, mat_name, uv2, smooth=True)


# ==============================================================================
# Material helpers
# ==============================================================================

def make_img_mat(name, tex_file, roughness=0.55, metallic=0.0, double_sided=False,
                 emissive=0.0, emissive_tex=False):
    import bpy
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
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    tex = nt.nodes.new("ShaderNodeTexImage")
    p = os.path.join(TEX_DIR, tex_file)
    img = bpy.data.images.load(p, check_existing=True)
    img.name = tex_file
    img.colorspace_settings.name = "sRGB"
    img.pack()
    tex.image = img
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    if emissive > 0.0:
        if "Emission Color" in bsdf.inputs:
            if emissive_tex:
                nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
                bsdf.inputs["Emission Strength"].default_value = float(emissive)
            else:
                bsdf.inputs["Emission Color"].default_value = (emissive, emissive * 0.88, emissive * 0.62, 1.0)
                bsdf.inputs["Emission Strength"].default_value = 1.0
    mat.use_backface_culling = not bool(double_sided)
    return mat


def make_solid_mat(name, rgb, roughness=0.6, metallic=0.0, emission=None, double_sided=False):
    import bpy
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
    if emission is not None and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (emission[0], emission[1], emission[2], 1.0)
        bsdf.inputs["Emission Strength"].default_value = 1.0
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    mat.use_backface_culling = not bool(double_sided)
    return mat


def make_glass_mat(name="Atrium_GlassDE"):
    import bpy
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.08
    bsdf.inputs["Metallic"].default_value = 0.10
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    tex = nt.nodes.new("ShaderNodeTexImage")
    p = os.path.join(TEX_DIR, "atrium_glass.png")
    img = bpy.data.images.load(p, check_existing=True)
    img.name = "atrium_glass.png"
    img.colorspace_settings.name = "sRGB"
    img.pack()
    tex.image = img
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
    if hasattr(mat, "blend_method"):
        mat.blend_method = "BLEND"
    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "BLENDED"
    mat.use_backface_culling = False
    return mat


# ==============================================================================
# Atlas helpers
# ==============================================================================

def atlas_uv(uv_data, key, pad=0.004):
    u0, v0, u1, v1 = uv_data[key]
    return (u0 + pad, v0 + pad, u1 - pad, v1 - pad)


def emit_atlas(mb, pt_fn, u_c, d, y_c, w, h, key, uv_data, out_w, mat="Atrium_AtlasGlowDE", pad=0.004, bx=None, flip_u=False):
    """Atlas card parallel to facade at coordinate d, centered at (u_c, y_c).

    flip_u=True keeps text reading left-to-right from outside when the viewer's
    screen-right corresponds to decreasing facade coordinate u (Rathaus and
    AquaPark front planes face North, unlike Cineplex which faces South).
    """
    u0, v0, u1, v1 = atlas_uv(uv_data, key, pad)
    bx_ = bx if bx is not None else (out_w[2], 0.0, -out_w[0])
    # tangent along facade: if bx provided use it; compute from pt_fn via two points
    p_c = pt_fn(u_c, d, y_c)
    # determine tangent by finite difference
    pu = pt_fn(u_c + 0.5, d, y_c)
    pn = pt_fn(u_c, d + 0.5, y_c)
    tx = (pu[0] - p_c[0]) * 2.0
    tz = (pu[2] - p_c[2]) * 2.0
    hw, hh = w * 0.5, h * 0.5
    p0 = (p_c[0] - tx * hw, y_c - hh, p_c[2] - tz * hw)
    p1 = (p_c[0] + tx * hw, y_c - hh, p_c[2] + tz * hw)
    p2 = (p_c[0] + tx * hw, y_c + hh, p_c[2] + tz * hw)
    p3 = (p_c[0] - tx * hw, y_c + hh, p_c[2] - tz * hw)
    if flip_u:
        uvs = [(u1, v0), (u0, v0), (u0, v1), (u1, v1)]
    else:
        uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    mb.add_quad_dir(p0, p1, p2, p3, out_w, mat, uvs)


def emit_atlas_box(mb, pt_fn, u_c, d0, d1, y0, y1, w, h, key, uv_data, out_w, frame_mat, frame_w=0.06, bx=None, flip_u=False):
    """Framed illuminated-lightbox plate protruding slightly from d0 to d1."""
    emit_atlas(mb, pt_fn, u_c, d1, 0.5 * (y0 + y1), w, h, key, uv_data, out_w, flip_u=flip_u)
    # thin dark frame border (4 slim strips) slightly behind face
    bx_ = bx if bx is not None else (out_w[2], 0.0, -out_w[0])
    c_mid = pt_fn(u_c, 0.5 * (d0 + d1), 0.5 * (y0 + y1))
    depth = max(0.01, abs(d1 - d0))
    # backing plate
    emit_box(mb, pt_fn(u_c, d0 + (d1 - d0) * 0.35, 0.5 * (y0 + y1)), bx_, UPW, out_w, w * 0.5 + frame_w, h * 0.5 + frame_w, depth * 0.35, frame_mat, uv_scale=1.2)


# ==============================================================================
def emit_tri_dir(mb, p0, p1, p2, normal_hint_w, mat_name, uvs):
    lp = [mb.w2l(*pp) for pp in (p0, p1, p2)]
    lh = (normal_hint_w[0], -normal_hint_w[2], normal_hint_w[1])
    le1 = (lp[1][0] - lp[0][0], lp[1][1] - lp[0][1], lp[1][2] - lp[0][2])
    le2 = (lp[2][0] - lp[0][0], lp[2][1] - lp[0][1], lp[2][2] - lp[0][2])
    cx = le1[1] * le2[2] - le1[2] * le2[1]
    cy = le1[2] * le2[0] - le1[0] * le2[2]
    cz = le1[0] * le2[1] - le1[1] * le2[0]
    dot = cx * lh[0] + cy * lh[1] + cz * lh[2]
    if dot >= 0.0:
        mb.add_face_w([p0, p1, p2], mat_name, uvs)
    else:
        mb.add_face_w([p0, p2, p1], mat_name, [uvs[0], uvs[2], uvs[1]])


def emit_sphere(mb, cw, r, mat_name, segs=8, rings=4, v0=0.02, v1=0.98):
    cx, cy, cz = cw

    def pt(th, a):
        return (cx + r * math.sin(th) * math.cos(a), cy + r * math.cos(th), cz + r * math.sin(th) * math.sin(a))

    for j in range(rings):
        th0 = math.pi * j / rings
        th1 = math.pi * (j + 1) / rings
        for k in range(segs):
            a0 = 2.0 * math.pi * k / segs
            a1 = 2.0 * math.pi * (k + 1) / segs
            am = 0.5 * (a0 + a1)
            tm = 0.5 * (th0 + th1)
            nh = (math.sin(tm) * math.cos(am), math.cos(tm), math.sin(tm) * math.sin(am))
            ua, ub = v0 + (v1 - v0) * (k / segs), v0 + (v1 - v0) * ((k + 1) / segs)
            va, vb = 1.0 - j / rings, 1.0 - (j + 1) / rings
            if j == 0:
                p0 = pt(th0, a0)
                p1 = pt(th1, a0)
                p2 = pt(th1, a1)
                emit_tri_dir(mb, p0, p1, p2, nh, mat_name, [(ua, va), (ua, vb), (ub, vb)])
            elif j == rings - 1:
                p0 = pt(th0, a0)
                p1 = pt(th0, a1)
                p2 = pt(th1, a1)
                emit_tri_dir(mb, p0, p1, p2, nh, mat_name, [(ua, va), (ub, va), (ub, vb)])
            else:
                p0 = pt(th0, a0)
                p1 = pt(th0, a1)
                p2 = pt(th1, a1)
                p3 = pt(th1, a0)
                mb.add_quad_dir(p0, p1, p2, p3, nh, mat_name, [(ua, va), (ub, va), (ub, vb), (ua, vb)], smooth=True)


# ==============================================================================
# 1. CINEPLEX BAUNATAL LOBBY & ENTRANCE
# ==============================================================================

def build_cineplex(mb, uv):
    OUT = C_BZ
    IN = neg(C_BZ)
    UP = UPW
    P = cine_w
    GLASS = "Atrium_GlassDE"
    DARK = "Atrium_FrameDarkDE"
    STEEL = "Atrium_SteelDE"
    WOOD = "Atrium_WoodDE"
    STONE = "Atrium_StoneDE"
    REDM = "Atrium_CarpetRedDE"
    LAMP = "Atrium_LampWarmDE"
    NRED = "Atrium_NeonRedDE"
    NBLU = "Atrium_NeonBlueDE"
    W = 2.2

    # ---------------- A) WEST MAIN LOBBY BAY ----------------
    uL, uR = -18.50, 11.30
    yF, yC = 210.58, 217.52
    dBack, dGlass = 0.24, 0.92

    # floor slab + red carpet + wood apron
    mb.add_quad_dir(P(uL, dBack, yF), P(uR, dBack, yF), P(uR, dGlass + 0.02, yF), P(uL, dGlass + 0.02, yF),
                    UP, REDM, [(0, 0), (5, 0), (5, 1), (0, 1)])
    mb.add_quad_dir(P(uL, dGlass - 0.14, yF + 0.002), P(uR, dGlass - 0.14, yF + 0.002),
                    P(uR, dGlass + 0.02, yF + 0.002), P(uL, dGlass + 0.02, yF + 0.002),
                    UP, WOOD, tile_uv(uL, uR, 0.0, 0.16, W))
    emit_box(mb, P(0.5 * (uL + uR), dGlass + 0.03, yF - 0.03), C_BX, UP, C_BZ, (uR - uL) * 0.5, 0.045, 0.05, DARK, 1.0)
    # ceiling slab
    mb.add_quad_dir(P(uL, dBack, yC), P(uR, dBack, yC), P(uR, dGlass, yC), P(uL, dGlass, yC),
                    neg(UP), DARK, [(0, 0), (6, 0), (6, 1), (0, 1)])
    # back wall + warm cove strip
    mb.add_quad_dir(P(uL, dBack, yF), P(uR, dBack, yF), P(uR, dBack, yC), P(uL, dBack, yC),
                    OUT, "Atrium_BackdropDarkDE", tile_uv(uL, uR, yF, yC, 2.0))
    emit_box(mb, P(0.5 * (uL + uR), dBack + 0.04, yC - 0.16), C_BX, UP, C_BZ, (uR - uL) * 0.48, 0.05, 0.035, LAMP, 1.0)

    # ---- front glass + mullions ----
    def glass_quad(u0, u1, y0, y1, d):
        mb.add_quad_dir(P(u0, d, y0), P(u1, d, y0), P(u1, d, y1), P(u0, d, y1), OUT, GLASS,
                        [(u0 / 2.5, y0 / 3.0), (u1 / 2.5, y0 / 3.0), (u1 / 2.5, y1 / 3.0), (u0 / 2.5, y1 / 3.0)])
    glass_quad(uL + 0.05, 6.88, yF + 0.05, 212.89, dGlass)
    glass_quad(uL + 0.05, 6.88, 212.91, 215.19, dGlass)
    glass_quad(uL + 0.05, 6.88, 215.21, yC - 0.04, dGlass)
    glass_quad(6.88, uR - 0.05, 212.86, 215.19, dGlass)
    glass_quad(6.88, uR - 0.05, 215.21, yC - 0.04, dGlass)
    for mu in (uL, -14.85, -11.20, -7.50, -3.85, -0.18, 3.50, 6.88, 10.55, uR):
        emit_box(mb, P(mu, dGlass, 0.5 * (yF + yC)), C_BX, UP, C_BZ, 0.03, (yC - yF) * 0.5 + 0.01, 0.035, DARK, 1.0)
    for ty in (212.90, 215.20):
        emit_box(mb, P(0.5 * (uL + uR), dGlass, ty), C_BX, UP, C_BZ, (uR - uL) * 0.5, 0.025, 0.035, DARK, 1.0)
    emit_box(mb, P(0.5 * (uL + uR), dGlass, yC - 0.02), C_BX, UP, C_BZ, (uR - uL) * 0.5 + 0.03, 0.04, 0.055, DARK, 1.0)
    emit_box(mb, P(0.5 * (uL + uR), dGlass, yF + 0.025), C_BX, UP, C_BZ, (uR - uL) * 0.5 + 0.03, 0.03, 0.05, DARK, 1.0)

    # ---- recessed ceiling downlights ----
    for k in range(14):
        uu = -17.2 + k * 2.10
        pc = P(uu, 0.56, yC - 0.012)
        emit_disc_h(mb, pc[0], pc[1], pc[2], 0.15, LAMP, segs=10, face_up=False)

    # ---- LEFT: GRAND LOBBY STAIRCASE (u -11.10 .. -17.75) ----
    st_u0, st_u1 = -11.10, -17.75
    st_d0, st_d1 = 0.34, 0.86
    n_steps = 17
    rise = 0.215
    run = (st_u0 - st_u1) / n_steps
    for i in range(n_steps):
        uu_a = st_u0 - i * run
        uu_b = uu_a - run
        y_top = yF + (i + 1) * rise
        uu_c = 0.5 * (uu_a + uu_b)
        emit_box(mb, P(uu_c, 0.5 * (st_d0 + st_d1), y_top - 0.03), C_BX, UP, C_BZ, run * 0.5, 0.03, (st_d1 - st_d0) * 0.5, STONE, 1.0)
        emit_box(mb, P(uu_a - 0.008, 0.5 * (st_d0 + st_d1), y_top - 0.075), C_BX, UP, C_BZ, 0.012, 0.032, (st_d1 - st_d0) * 0.44, LAMP, 1.0)
        emit_box(mb, P(uu_c, 0.5 * (st_d0 + st_d1), yF + (i + 1) * rise * 0.5 - 0.02), C_BX, UP, C_BZ,
                 run * 0.5, (i + 1) * rise * 0.5 - 0.04, (st_d1 - st_d0) * 0.5 - 0.02, WOOD, 1.0, faces=("-y", "+z", "-z"))
    rail_pts = []
    for i in range(0, n_steps + 1, 2):
        uu = st_u0 - i * run
        rail_pts.append(P(uu, st_d1 - 0.03, yF + i * rise + 0.96))
    emit_tube_path(mb, rail_pts, 0.032, STEEL, segs=6)
    rail_pts2 = [(p[0], p[1] - 0.42, p[2]) for p in rail_pts]
    emit_tube_path(mb, rail_pts2, 0.022, STEEL, segs=5)
    for i in range(0, n_steps + 1, 3):
        uu = st_u0 - i * run
        y_base = yF + i * rise
        emit_tube(mb, P(uu, st_d1 - 0.03, y_base), P(uu, st_d1 - 0.03, y_base + 0.98), 0.024, STEEL, segs=6)
    yLand = yF + n_steps * rise
    emit_box(mb, P(-18.05, 0.60, yLand - 0.05), C_BX, UP, C_BZ, 0.32, 0.05, 0.28, WOOD, 1.0)
    mb.add_quad_dir(P(-18.40, dBack + 0.03, yLand), P(-17.74, dBack + 0.03, yLand), P(-17.74, dBack + 0.03, yLand + 1.9), P(-18.40, dBack + 0.03, yLand + 1.9),
                    OUT, LAMP, [(0, 0), (1, 0), (1, 1), (0, 1)])
    for fx in (-18.40, -17.74):
        emit_box(mb, P(fx, dBack + 0.05, yLand + 0.96), C_BX, UP, C_BZ, 0.045, 0.96, 0.04, DARK, 1.0)
    emit_box(mb, P(-18.07, dBack + 0.05, yLand + 1.91), C_BX, UP, C_BZ, 0.38, 0.045, 0.04, DARK, 1.0)

    # ---- CENTER-LEFT: POSTER LIGHTBOX GALLERY (u -10.75..-4.75) ----
    poster_lower = [("poster_8", -9.9), ("poster_9", -8.45), ("poster_10", -7.0), ("poster_11", -5.55)]
    for key, pu in poster_lower:
        emit_atlas_box(mb, P, pu, dBack + 0.02, dBack + 0.09, 210.98, 212.78, 1.26, 1.75, key, uv, OUT, DARK, frame_w=0.05)
    poster_upper = [("poster_4", -9.95), ("poster_5", -8.25), ("poster_6", -6.55), ("poster_7", -4.85)]
    for key, pu in poster_upper:
        emit_atlas_box(mb, P, pu, dBack + 0.02, dBack + 0.10, 213.45, 215.62, 1.48, 2.10, key, uv, OUT, DARK, frame_w=0.06)
    emit_atlas_box(mb, P, -8.7, dBack + 0.02, dBack + 0.11, yC - 1.28, yC - 0.48, 3.3, 0.80, "marquee_red", uv, OUT, DARK, frame_w=0.05)
    emit_atlas_box(mb, P, -5.05, dBack + 0.02, dBack + 0.11, yC - 1.28, yC - 0.48, 3.3, 0.80, "marquee_blue", uv, OUT, DARK, frame_w=0.05)

    # ---- CENTER: TICKET & POPCORN CONCESSION BAR (u -4.15..+0.55) ----
    c_u0, c_u1 = -4.15, 0.55
    c_d0, c_d1 = 0.30, 0.66
    c_ha, c_hb = yF, 211.66
    emit_box(mb, P(0.5 * (c_u0 + c_u1), 0.5 * (c_d0 + c_d1), 0.5 * (c_ha + c_hb - 0.04)), C_BX, UP, C_BZ,
             (c_u1 - c_u0) * 0.5, (c_hb - 0.04 - c_ha) * 0.5, (c_d1 - c_d0) * 0.5, REDM, 1.0)
    emit_box(mb, P(0.5 * (c_u0 + c_u1), c_d1 - 0.01, 0.5 * (c_ha + c_hb - 0.04)), C_BX, UP, C_BZ,
             (c_u1 - c_u0) * 0.5 - 0.03, (c_hb - c_ha) * 0.36, 0.015, NBLU, 1.0, faces=("+z", "+x", "-x"))
    emit_box(mb, P(0.5 * (c_u0 + c_u1), 0.5 * (c_d0 + c_d1), c_hb - 0.025), C_BX, UP, C_BZ,
             (c_u1 - c_u0) * 0.5 + 0.04, 0.025, (c_d1 - c_d0) * 0.5 + 0.05, STONE, 1.0)
    emit_box(mb, P(0.5 * (c_u0 + c_u1), c_d1 + 0.018, c_hb - 0.05), C_BX, UP, C_BZ,
             (c_u1 - c_u0) * 0.5, 0.018, 0.02, NRED, 1.0)
    mb.add_quad_dir(P(c_u0 + 0.15, c_d1 - 0.06, c_hb + 0.02), P(c_u1 - 0.15, c_d1 - 0.06, c_hb + 0.02),
                    P(c_u1 - 0.15, c_d1 - 0.06, c_hb + 0.64), P(c_u0 + 0.15, c_d1 - 0.06, c_hb + 0.64),
                    OUT, GLASS, [(0, 0), (2, 0), (2, 1), (0, 1)])
    for gu in (c_u0 + 0.16, 0.5 * (c_u0 + c_u1), c_u1 - 0.16):
        emit_box(mb, P(gu, c_d1 - 0.06, c_hb + 0.34), C_BX, UP, C_BZ, 0.02, 0.34, 0.02, STEEL, 1.0)
    emit_box(mb, P(-2.85, 0.46, c_hb + 0.30), C_BX, UP, C_BZ, 0.36, 0.30, 0.18, STEEL, 1.0)
    emit_box(mb, P(-2.85, 0.645, c_hb + 0.30), C_BX, UP, C_BZ, 0.28, 0.22, 0.012, "Atrium_SlideYellowDE", 1.0, faces=("+z",))
    emit_box(mb, P(-2.85, 0.645, c_hb + 0.62), C_BX, UP, C_BZ, 0.30, 0.03, 0.04, NRED, 1.0)
    for mu in (-1.25, 0.15):
        emit_box(mb, P(mu, 0.44, c_hb + 0.16), C_BX, UP, C_BZ, 0.18, 0.13, 0.04, DARK, 1.0)
        emit_box(mb, P(mu, 0.49, c_hb + 0.16), C_BX, UP, C_BZ, 0.15, 0.10, 0.008, LAMP, 1.0, faces=("+z",))
        emit_box(mb, P(mu, 0.44, c_hb + 0.03), C_BX, UP, C_BZ, 0.04, 0.03, 0.04, DARK, 1.0)
    for ci in range(3):
        emit_box(mb, P(-1.95 + ci * 0.22, 0.42, c_hb + 0.09), C_BX, UP, C_BZ, 0.075, 0.09, 0.06, "Atrium_SlideYellowDE", 1.0)
    menu_specs = [("menu_0", -2.95, 215.05), ("menu_1", -1.05, 215.05), ("menu_2", -2.95, 214.02), ("menu_3", -1.05, 214.02)]
    for key, mu, my in menu_specs:
        emit_atlas_box(mb, P, mu, dBack + 0.02, dBack + 0.09, my - 0.37, my + 0.37, 1.98, 0.74, key, uv, OUT, DARK, frame_w=0.05)
    emit_atlas_box(mb, P, -2.0, dBack + 0.02, dBack + 0.10, yC - 1.30, yC - 0.74, 2.24, 0.56, "popcorn_sign", uv, OUT, DARK, frame_w=0.045)
    for nu, nm in ((-4.42, NRED), (0.84, NBLU)):
        emit_box(mb, P(nu, dBack + 0.05, 214.95), C_BX, UP, C_BZ, 0.035, 1.55, 0.035, nm, 1.0)

    # ---- RIGHT: LOBBY ACCENT TOTEMS, NEON SIGN, STANCHIONS (u 1.6..6.8) ----
    emit_atlas_box(mb, P, 2.15, dBack + 0.02, dBack + 0.09, 211.05, 213.05, 1.28, 1.85, "poster_3", uv, OUT, DARK, frame_w=0.05)
    emit_atlas_box(mb, P, 2.15, dBack + 0.02, dBack + 0.10, 214.10, 216.18, 1.36, 1.98, "poster_6", uv, OUT, DARK, frame_w=0.06)
    emit_atlas_box(mb, P, 5.95, dBack + 0.02, dBack + 0.09, 211.05, 213.05, 1.28, 1.85, "poster_1", uv, OUT, DARK, frame_w=0.05)
    emit_atlas_box(mb, P, 5.95, dBack + 0.02, dBack + 0.10, 214.10, 216.18, 1.36, 1.98, "poster_0", uv, OUT, DARK, frame_w=0.06)
    emit_atlas_box(mb, P, 4.05, dBack + 0.02, dBack + 0.12, 213.35, 215.40, 0.90, 1.80, "neon_cineplex", uv, OUT, DARK, frame_w=0.05)
    st_us = [2.6, 3.85, 5.1, 6.35]
    for su in st_us:
        p_base = P(su, 0.74, yF)
        emit_cyl(mb, p_base[0], p_base[2], yF, yF + 0.94, 0.035, 0.03, "Atrium_BrassDE", segs=8)
        emit_sphere(mb, P(su, 0.74, yF + 0.98), 0.055, "Atrium_BrassDE", segs=8, rings=4)
        emit_box(mb, P(su, 0.74, yF + 0.015), C_BX, UP, C_BZ, 0.14, 0.015, 0.14, "Atrium_BrassDE", 1.0)
    for si in range(len(st_us) - 1):
        ua, ub = st_us[si] + 0.05, st_us[si + 1] - 0.05
        rpts = []
        for k in range(7):
            t = k / 6.0
            uu = ua + (ub - ua) * t
            yy = yF + 0.90 - 0.22 * math.sin(math.pi * t)
            rpts.append(P(uu, 0.74, yy))
        emit_tube_path(mb, rpts, 0.022, NRED, segs=5)
    for nu, nm in ((-18.28, NRED), (-14.65, NBLU), (-11.02, NRED), (-7.40, NBLU), (-3.72, NRED), (-0.05, NBLU), (3.45, NRED), (6.75, NBLU)):
        emit_box(mb, P(nu, dBack + 0.07, 0.5 * (yF + yC)), C_BX, UP, C_BZ, 0.035, (yC - yF) * 0.5, 0.045, nm, 1.0)
    emit_atlas_box(mb, P, -16.45, dBack + 0.02, dBack + 0.09, 215.85, 217.30, 1.05, 1.35, "poster_2", uv, OUT, DARK, frame_w=0.04)
    emit_atlas_box(mb, P, -15.15, dBack + 0.02, dBack + 0.09, 215.85, 217.30, 1.05, 1.35, "poster_11", uv, OUT, DARK, frame_w=0.04)

    # ---------------- B) EAST OPEN ENTRANCE VESTIBULE ----------------
    vu0, vu1 = 6.95, 14.05
    vdBack, vdFront = 0.16, 2.36
    vyF, vyC = 210.54, 212.68
    mb.add_quad_dir(P(vu0, vdBack - 0.04, vyF), P(vu1, vdBack - 0.04, vyF), P(vu1, vdFront + 0.04, vyF), P(vu0, vdFront + 0.04, vyF),
                    UP, STONE, tile_uv(vu0, vu1, vdBack, vdFront, 2.0))
    emit_box(mb, P(10.52, 1.24, vyF + 0.012), C_BX, UP, C_BZ, 0.72, 0.010, 1.14, REDM, 1.0)
    emit_box(mb, P(10.50, vdFront + 0.03, vyF - 0.025), C_BX, UP, C_BZ, (vu1 - vu0) * 0.5 + 0.05, 0.035, 0.045, DARK, 1.0)
    mb.add_quad_dir(P(vu0, vdBack, vyF), P(vu1, vdBack, vyF), P(vu1, vdBack, vyC), P(vu0, vdBack, vyC),
                    OUT, "Atrium_BackdropDarkDE", tile_uv(vu0, vu1, vyF, vyC, 2.0))
    emit_box(mb, P(9.35, vdBack + 0.04, 211.42), C_BX, UP, C_BZ, 0.92, 0.48, 0.035, LAMP, 1.0)
    emit_box(mb, P(9.35, vdBack + 0.09, 211.42), C_BX, UP, C_BZ, 0.98, 0.54, 0.02, DARK, 1.0, faces=("-y", "+y", "+x", "-x"))
    emit_box(mb, P(9.35, vdBack + 0.07, 210.94), C_BX, UP, C_BZ, 0.95, 0.02, 0.10, STEEL, 1.0)
    emit_atlas(mb, P, 9.45, vdBack + 0.075, 212.24, 2.24, 0.56, "marquee_red", uv, OUT)
    emit_atlas_box(mb, P, 12.55, vdBack + 0.03, vdBack + 0.10, 210.82, 212.52, 1.15, 1.62, "poster_1", uv, OUT, DARK, frame_w=0.045)
    emit_atlas_box(mb, P, 7.85, vdBack + 0.03, vdBack + 0.10, 210.82, 212.52, 1.15, 1.62, "poster_2", uv, OUT, DARK, frame_w=0.045)
    emit_box(mb, P(9.45, vdBack + 0.05, 211.82), C_BX, UP, C_BZ, 1.32, 0.025, 0.03, NRED, 1.0)
    emit_box(mb, P(10.50, 0.5 * (vdBack + vdFront + 0.10), vyC + 0.05), C_BX, UP, C_BZ, (vu1 - vu0) * 0.5 + 0.06, 0.055, (vdFront + 0.10 - vdBack) * 0.5 + 0.09, DARK, 1.0)
    emit_box(mb, P(10.50, vdFront + 0.05, vyC + 0.05), C_BX, UP, C_BZ, (vu1 - vu0) * 0.5 + 0.08, 0.075, 0.03, NRED, 1.0)
    for k in range(4):
        uu = 7.9 + k * 1.72
        pc = P(uu, 1.20, vyC - 0.012)
        emit_disc_h(mb, pc[0], pc[1], pc[2], 0.14, LAMP, segs=10, face_up=False)
    for su in (vu0, vu1):
        mb.add_quad_dir(P(su, vdBack, vyF + 0.05), P(su, vdFront - 0.04, vyF + 0.05), P(su, vdFront - 0.04, vyC - 0.02), P(su, vdBack, vyC - 0.02),
                        (C_BX if su == vu0 else neg(C_BX)), GLASS, [(0, 0), (1.3, 0), (1.3, 1), (0, 1)])
        for sd in (vdBack + 0.03, 0.5 * (vdBack + vdFront), vdFront - 0.04):
            emit_box(mb, P(su, sd, 0.5 * (vyF + vyC)), C_BX, UP, C_BZ, 0.03, 0.5 * (vyC - vyF), 0.03, DARK, 1.0)
    for gu0, gu1 in ((vu0 + 0.06, 8.55), (12.45, vu1 - 0.06)):
        mb.add_quad_dir(P(gu0, vdFront, vyF + 0.06), P(gu1, vdFront, vyF + 0.06), P(gu1, vdFront, 212.10), P(gu0, vdFront, 212.10),
                        OUT, GLASS, [(0, 0), (1.2, 0), (1.2, 1), (0, 1)])
    mb.add_quad_dir(P(vu0 + 0.06, vdFront, 212.14), P(vu1 - 0.06, vdFront, 212.14), P(vu1 - 0.06, vdFront, vyC - 0.02), P(vu0 + 0.06, vdFront, vyC - 0.02),
                    OUT, GLASS, [(0, 0), (3.0, 0), (3.0, 0.4), (0, 0.4)])
    for pu in (vu0 + 0.02, 8.55, 10.52, 12.45, vu1 - 0.02):
        emit_box(mb, P(pu, vdFront, 0.5 * (vyF + vyC - 0.05)), C_BX, UP, C_BZ, 0.035, 0.5 * (vyC - vyF) - 0.03, 0.04, DARK, 1.0)
    emit_box(mb, P(10.50, vdFront, 212.12), C_BX, UP, C_BZ, (vu1 - vu0) * 0.5 - 0.02, 0.035, 0.04, DARK, 1.0)
    emit_box(mb, P(10.50, vdFront, 211.04), C_BX, UP, C_BZ, 1.86, 0.025, 0.03, STEEL, 1.0)
    for lu0, lu1, ld in ((8.62, 9.55, vdFront - 0.055), (11.45, 12.38, vdFront - 0.055)):
        emit_box(mb, P(0.5 * (lu0 + lu1), ld, 0.5 * (vyF + 0.08 + 212.08)), C_BX, UP, C_BZ, (lu1 - lu0) * 0.5 - 0.02, 0.5 * (212.08 - vyF - 0.08), 0.014, GLASS, 1.0)
        for sk in (lu0 + 0.02, lu1 - 0.02):
            emit_box(mb, P(sk, ld, 0.5 * (vyF + 0.08 + 212.08)), C_BX, UP, C_BZ, 0.022, 0.5 * (212.08 - vyF - 0.08), 0.022, STEEL, 1.0)
        emit_box(mb, P(0.5 * (lu0 + lu1), ld, 212.08), C_BX, UP, C_BZ, (lu1 - lu0) * 0.5, 0.022, 0.022, STEEL, 1.0)
        hu = lu1 - 0.10 if lu0 < 10.0 else lu0 + 0.10
        emit_box(mb, P(hu, ld + 0.03, 211.05), C_BX, UP, C_BZ, 0.018, 0.30, 0.018, STEEL, 1.0)
    emit_box(mb, P(10.50, vdFront, vyF + 0.015), C_BX, UP, C_BZ, 0.95, 0.012, 0.06, STEEL, 1.0)

    # ---- ENTRANCE STONE STEPS DOWN TO SIDEWALK (u 7.55..13.45) ----
    steps_spec = [(210.30, 2.56, 3.02), (210.07, 3.02, 3.48), (209.84, 3.48, 3.94)]
    for sy, sd0, sd1 in steps_spec:
        emit_box(mb, P(10.50, 0.5 * (sd0 + sd1), sy - 0.065), C_BX, UP, C_BZ, 2.95, 0.065, 0.5 * (sd1 - sd0), STONE, uv_scale=1.6)
    emit_box(mb, P(10.50, 0.5 * (2.56 + 3.88), 209.56), C_BX, UP, C_BZ, 2.97, 0.28, 0.5 * (3.88 - 2.56), STONE, uv_scale=1.6)
    for su in (7.85, 13.15):
        pts = [P(su, 2.62, 210.72), P(su, 3.42, 210.36), P(su, 3.88, 210.06)]
        emit_tube_path(mb, pts, 0.028, STEEL, segs=6)
        emit_tube(mb, P(su, 3.84, 209.60), P(su, 3.84, 210.06), 0.024, STEEL, segs=6)

    # ---- EAST TIER1 POSTER LIGHTBOXES & TIER0 NEON BARS (below CINEPLEX sign) ----
    for pu, key in ((15.85, "poster_3"), (18.25, "poster_7"), (20.65, "poster_10")):
        emit_atlas_box(mb, P, pu, 0.05, 0.11, 213.06, 215.06, 1.42, 2.00, key, uv, OUT, DARK, frame_w=0.055)
    for nu, nm in ((15.35, NRED), (18.05, NBLU), (20.95, NRED)):
        emit_box(mb, P(nu, 0.085, 211.72), C_BX, UP, C_BZ, 0.11, 0.98, 0.03, nm, 1.0)

    # ---- GROUNDED STRUCTURAL LOBBY FRAME ----
    # Continuous steel mullion columns at dn=0.70 (inside the lobby glass, clear of the
    # outer shell vertex planes at dn 0.33 / 0.53 / 0.86) reaching buried footing y=209.10,
    # tied together by segmented top/base beams into one grounded structural component
    # spanning u -18.42..21.36, y 209.10..217.48. Grounds all lobby bays, posters and
    # pendant fixtures for Gate 1.
    fr_dn = 0.70
    fr_u = [-18.42, -15.70, -12.95, -10.20, -7.45, -4.70, -1.95, 0.80, 3.55, 6.30, 6.98,
            9.50, 12.20, 14.06, 16.50, 18.95, 21.36]
    fr_y0, fr_y1 = 209.10, 217.48
    for fu in fr_u:
        emit_box(mb, P(fu, fr_dn, 0.5 * (fr_y0 + fr_y1)), C_BX, UP, C_BZ,
                 0.045, 0.5 * (fr_y1 - fr_y0), 0.05, DARK, 1.0)
    for bi in range(len(fr_u) - 1):
        ua, ub = fr_u[bi], fr_u[bi + 1]
        uc, hx = 0.5 * (ua + ub), 0.5 * (ub - ua) + 0.055
        for by, hby in ((217.40, 0.07), (213.55, 0.055), (209.20, 0.07)):
            emit_box(mb, P(uc, fr_dn, by), C_BX, UP, C_BZ, hx, hby, 0.045, STEEL, 1.0)


# ==============================================================================
# 2. RATHAUS BAUNATAL FOYER & BUERGERSERVICE
# ==============================================================================

def build_rathaus(mb, uv, ts):
    OUT = R_BZ
    IN = neg(R_BZ)
    UP = UPW
    P = rath_w
    GLASS = "Atrium_GlassDE"
    DARK = "Atrium_FrameDarkDE"
    BRONZE = "Atrium_FrameBronzeDE"
    STEEL = "Atrium_SteelDE"
    WOOD = "Atrium_WoodDE"
    STONE = "Atrium_StoneDE"
    LAMP = "Atrium_LampWarmDE"
    ATG = "Atrium_AtlasGlowDE"
    CSTONE = "Atrium_PaintWhiteDE"
    W = 2.2

    # =============== GROUND-FLOOR BUERGERSERVICE ATRIUM BAY ===============
    yF, yCeil = 207.62, 210.96
    dBack, dFront = 0.30, 2.42

    def build_gf_wing(u0, u1, main=False):
        mb.add_quad_dir(P(u0, dBack - 0.03, yF - 0.04), P(u1, dBack - 0.03, yF - 0.04), P(u1, dFront + 0.02, yF - 0.04), P(u0, dFront + 0.02, yF - 0.04),
                        UP, STONE, tile_uv(u0, u1, dBack, dFront, 2.4))
        mb.add_quad_dir(P(u0, dBack, yF), P(u1, dBack, yF), P(u1, dFront, yF), P(u0, dFront, yF),
                        UP, STONE, tile_uv(u0, u1, dBack, dFront, 2.4))
        mb.add_quad_dir(P(u0, dFront - 0.42, yF + 0.004), P(u1, dFront - 0.42, yF + 0.004), P(u1, dFront, yF + 0.004), P(u0, dFront, yF + 0.004),
                        UP, WOOD, tile_uv(u0, u1, 0.0, 0.42, W))
        mb.add_quad_dir(P(u0, dBack, yCeil), P(u1, dBack, yCeil), P(u1, dFront, yCeil), P(u0, dFront, yCeil),
                        neg(UP), "Atrium_AcousticDE", tile_uv(u0, u1, dBack, dFront, 2.2))
        mb.add_quad_dir(P(u0, dBack, yF), P(u1, dBack, yF), P(u1, dBack, yF + 0.95), P(u0, dBack, yF + 0.95),
                        OUT, STONE, tile_uv(u0, u1, 0.0, 0.95, 2.4))
        mb.add_quad_dir(P(u0, dBack, yF + 0.95), P(u1, dBack, yF + 0.95), P(u1, dBack, yCeil), P(u0, dBack, yCeil),
                        OUT, WOOD, tile_uv(u0, u1, 0.0, yCeil - yF - 0.95, W))
        # base plinth wall around front & sides down to buried foundation
        emit_box(mb, P(0.5 * (u0 + u1), dFront + 0.04, yF - 0.36), R_BX, UP, R_BZ, (u1 - u0) * 0.5 + 0.05, 0.40, 0.07, STONE, 1.6)
        for su in (u0, u1):
            emit_box(mb, P(su, 0.5 * (dBack + dFront), yF - 0.36), R_BX, UP, R_BZ, 0.04, 0.40, (dFront - dBack) * 0.5 + 0.04, STONE, 1.6)
        # front glass curtain wall (split around main entrance vestibule if main)
        if main:
            v_u0, v_u1 = -1.40, 4.95
            pieces = [(u0 + 0.03, v_u0, yF + 0.03, yCeil - 0.04),
                      (v_u1, u1 - 0.03, yF + 0.03, yCeil - 0.04),
                      (v_u0, v_u1, 210.42, yCeil - 0.04)]
        else:
            pieces = [(u0 + 0.03, u1 - 0.03, yF + 0.03, yCeil - 0.04)]
        for gu0, gu1, gy0, gy1 in pieces:
            mb.add_quad_dir(P(gu0, dFront, gy0), P(gu1, dFront, gy0), P(gu1, dFront, gy1), P(gu0, dFront, gy1),
                            OUT, GLASS, [(gu0 / 3.0, gy0 / 3.4), (gu1 / 3.0, gy0 / 3.4), (gu1 / 3.0, gy1 / 3.4), (gu0 / 3.0, gy1 / 3.4)])
        nm_ = max(2, int(round((u1 - u0) / 2.25)))
        for k in range(nm_ + 1):
            mu = u0 + k * (u1 - u0) / nm_
            if main and (v_u0 + 0.05 < mu < v_u1 - 0.05):
                continue
            emit_box(mb, P(mu, dFront, 0.5 * (yF + yCeil)), R_BX, UP, R_BZ, 0.04, 0.5 * (yCeil - yF) + 0.03, 0.05, BRONZE, 1.0)
        if main:
            for mu in (v_u0, v_u1):
                emit_box(mb, P(mu, dFront, 0.5 * (yF + yCeil)), R_BX, UP, R_BZ, 0.065, 0.5 * (yCeil - yF) + 0.03, 0.06, BRONZE, 1.0)
        for ty in (yF + 1.35, yCeil - 0.03):
            emit_box(mb, P(0.5 * (u0 + u1), dFront, ty), R_BX, UP, R_BZ, (u1 - u0) * 0.5 + 0.04, 0.035, 0.05, BRONZE, 1.0)
        emit_box(mb, P(0.5 * (u0 + u1), dFront, yF + 0.02), R_BX, UP, R_BZ, (u1 - u0) * 0.5 + 0.04, 0.035, 0.055, BRONZE, 1.0)
        # side return glass screens
        for su in (u0, u1):
            mb.add_quad_dir(P(su, dBack, yF + 0.03), P(su, dFront, yF + 0.03), P(su, dFront, yCeil - 0.03), P(su, dBack, yCeil - 0.03),
                            (R_BX if su == u0 else neg(R_BX)), GLASS, [(0, 0), (1.0, 0), (1.0, 1.27), (0, 1.27)])
            for sd in (dBack + 0.04, dFront - 0.04):
                emit_box(mb, P(su, sd, 0.5 * (yF + yCeil)), R_BX, UP, R_BZ, 0.04, 0.5 * (yCeil - yF), 0.04, BRONZE, 1.0)
        # ceiling downlights
        n_dl = max(3, int(round((u1 - u0) / 1.55)))
        for k in range(n_dl):
            uu = u0 + (k + 0.5) * (u1 - u0) / n_dl
            pc = P(uu, 1.35, yCeil - 0.015)
            emit_disc_h(mb, pc[0], pc[1], pc[2], 0.16, LAMP, segs=10, face_up=False)
            pc2 = P(uu, 0.70, yCeil - 0.015)
            emit_disc_h(mb, pc2[0], pc2[1], pc2[2], 0.11, LAMP, segs=8, face_up=False)

    # West GF wing (u -17.80..-11.10)
    build_gf_wing(-17.80, -11.10, main=False)
    for cu, key in ((-15.85, "office_bg_0"), (-13.05, "office_bg_1")):
        emit_atlas_box(mb, P, cu, dBack + 0.02, dBack + 0.08, yF + 1.12, yF + 2.86, 2.05, 1.74, key, uv, OUT, BRONZE, frame_w=0.05, flip_u=True)
    emit_box(mb, P(-14.45, 1.30, yF + 1.62), R_BX, UP, R_BZ, 0.19, 1.62, 0.19, WOOD, 1.0)
    emit_box(mb, P(-14.45, 1.30, yF + 0.06), R_BX, UP, R_BZ, 0.23, 0.06, 0.23, BRONZE, 1.0)
    emit_box(mb, P(-14.45, 1.80, yF + 0.47), R_BX, UP, R_BZ, 1.45, 0.045, 0.24, WOOD, 1.0)
    for bu in (-15.65, -13.25):
        emit_box(mb, P(bu, 1.80, yF + 0.23), R_BX, UP, R_BZ, 0.04, 0.23, 0.20, BRONZE, 1.0)

    # Main GF wing (u -6.90..+8.80)
    m_u0, m_u1 = -6.90, 8.80
    build_gf_wing(m_u0, m_u1, main=True)

    # stone floor inlay path from vestibule
    mb.add_quad_dir(P(1.25, 0.30, yF + 0.008), P(2.25, 0.30, yF + 0.008), P(2.25, 2.40, yF + 0.008), P(1.25, 2.40, yF + 0.008),
                    UP, STONE, tile_uv(0.0, 1.0, 0.0, 2.1, 2.4))

    # big glowing signs on wood back wall
    emit_atlas_box(mb, P, 1.55, dBack + 0.02, dBack + 0.11, 209.86, 210.72, 4.35, 0.86, "sign_buergerservice", uv, OUT, BRONZE, frame_w=0.05, flip_u=True)
    emit_atlas_box(mb, P, -4.65, dBack + 0.02, dBack + 0.10, 210.02, 210.78, 4.00, 0.75, "sign_rathaus", uv, OUT, BRONZE, frame_w=0.05, flip_u=True)
    for key, su in (("sign_info", -1.15), ("sign_standesamt", 0.55), ("sign_stadtkasse", 2.25), ("sign_buergeramt", 3.95)):
        emit_atlas_box(mb, P, su, dBack + 0.02, dBack + 0.07, 209.16, 209.58, 1.50, 0.38, key, uv, OUT, BRONZE, frame_w=0.03, flip_u=True)

    # Burgerservice reception counter
    rk_u0, rk_u1 = -2.00, 4.90
    rk_d0, rk_d1 = 0.32, 0.86
    rk_top = yF + 1.10
    emit_box(mb, P(0.5 * (rk_u0 + rk_u1), 0.5 * (rk_d0 + rk_d1), 0.5 * (yF + rk_top - 0.04)), R_BX, UP, R_BZ,
             (rk_u1 - rk_u0) * 0.5, (rk_top - 0.04 - yF) * 0.5, (rk_d1 - rk_d0) * 0.5, WOOD, 1.0)
    emit_box(mb, P(0.5 * (rk_u0 + rk_u1), 0.5 * (rk_d0 + rk_d1), rk_top - 0.025), R_BX, UP, R_BZ,
             (rk_u1 - rk_u0) * 0.5 + 0.05, 0.025, (rk_d1 - rk_d0) * 0.5 + 0.05, STONE, 1.0)
    emit_box(mb, P(0.5 * (rk_u0 + rk_u1), rk_d1 + 0.058, yF + 0.07), R_BX, UP, R_BZ, (rk_u1 - rk_u0) * 0.5, 0.035, 0.02, "Atrium_BrassDE", 1.0)
    mb.add_quad_dir(P(rk_u0 + 0.2, rk_d1 - 0.04, rk_top + 0.02), P(rk_u1 - 0.2, rk_d1 - 0.04, rk_top + 0.02),
                    P(rk_u1 - 0.2, rk_d1 - 0.04, rk_top + 0.62), P(rk_u0 + 0.2, rk_d1 - 0.04, rk_top + 0.62),
                    OUT, GLASS, [(0, 0), (2.4, 0), (2.4, 1), (0, 1)])
    for gu in (-1.8, -0.1, 1.6, 3.3, 4.7):
        emit_box(mb, P(gu, rk_d1 - 0.04, rk_top + 0.31), R_BX, UP, R_BZ, 0.018, 0.31, 0.018, BRONZE, 1.0)
    for mu in (-1.05, 1.85, 3.94):
        emit_box(mb, P(mu, 0.58, rk_top + 0.17), R_BX, UP, R_BZ, 0.20, 0.13, 0.035, DARK, 1.0)
        emit_box(mb, P(mu, 0.62, rk_top + 0.17), R_BX, UP, R_BZ, 0.17, 0.105, 0.008, LAMP, 1.0, faces=("+z",))
        emit_box(mb, P(mu, 0.58, rk_top + 0.03), R_BX, UP, R_BZ, 0.04, 0.03, 0.04, DARK, 1.0)
    for lu in (-2.0, 0.55, 2.95, 4.85):
        emit_sphere(mb, P(lu, 0.64, rk_top + 0.34), 0.085, LAMP, segs=8, rings=4)
        p_l = P(lu, 0.64, rk_top)
        emit_cyl(mb, p_l[0], p_l[2], rk_top, rk_top + 0.28, 0.015, 0.012, "Atrium_BrassDE", segs=6)

    # ---- GRAND CENTRAL STAIRCASE (u -2.55 .. -6.55) ----
    s_u0, s_u1 = -2.55, -6.55
    s_d0, s_d1 = 0.58, 2.02
    n_steps = 10
    rise = 0.182
    run = (s_u0 - s_u1) / n_steps
    for i in range(n_steps):
        ua = s_u0 - i * run
        ub = ua - run
        yt = yF + (i + 1) * rise
        uc = 0.5 * (ua + ub)
        emit_box(mb, P(uc, 0.5 * (s_d0 + s_d1), yt - 0.03), R_BX, UP, R_BZ, run * 0.5, 0.03, (s_d1 - s_d0) * 0.5, STONE, 1.0)
        emit_box(mb, P(ua - 0.008, 0.5 * (s_d0 + s_d1), yt - 0.075), R_BX, UP, R_BZ, 0.012, 0.032, (s_d1 - s_d0) * 0.44, LAMP, 1.0)
        emit_box(mb, P(uc, 0.5 * (s_d0 + s_d1), yF + (i + 1) * rise * 0.5 - 0.03), R_BX, UP, R_BZ, run * 0.5, (i + 1) * rise * 0.5 - 0.05, (s_d1 - s_d0) * 0.5 - 0.03, WOOD, 1.0, faces=("-y", "+z", "-z"))
    for hd in (s_d1 - 0.02, s_d0 + 0.02):
        rp = []
        for i in range(0, n_steps + 1, 2):
            uu = s_u0 - i * run
            rp.append(P(uu, hd, yF + i * rise + 0.95))
        emit_tube_path(mb, rp, 0.032, STEEL, segs=6)
        rp2 = [(p[0], p[1] - 0.42, p[2]) for p in rp]
        emit_tube_path(mb, rp2, 0.02, STEEL, segs=5)
        for i in range(0, n_steps + 1, 2):
            uu = s_u0 - i * run
            yb = yF + i * rise
            emit_tube(mb, P(uu, hd, yb), P(uu, hd, yb + 0.97), 0.024, STEEL, segs=6)
    yLand = yF + n_steps * rise
    emit_box(mb, P(-6.72, 1.30, yLand - 0.05), R_BX, UP, R_BZ, 0.26, 0.05, 0.72, WOOD, 1.0)
    mb.add_quad_dir(P(-6.86, 0.90, yLand), P(-6.86, 1.80, yLand), P(-6.86, 1.80, yLand + 1.38), P(-6.86, 0.90, yLand + 1.38),
                    R_BX, LAMP, [(0, 0), (1, 0), (1, 1), (0, 1)])
    for fy in (yLand, yLand + 1.38):
        emit_box(mb, P(-6.84, 1.35, fy), R_BX, UP, R_BZ, 0.04, 0.035, 0.50, BRONZE, 1.0)
    for fd in (0.85, 1.85):
        emit_box(mb, P(-6.84, fd, yLand + 0.69), R_BX, UP, R_BZ, 0.04, 0.035, 0.70, BRONZE, 1.0)

    # ---- RIGHT ZONE: bench, plant, columns, pendant ----
    emit_box(mb, P(6.95, 1.68, yF + 0.44), R_BX, UP, R_BZ, 1.32, 0.04, 0.22, WOOD, 1.0)
    for bu in (5.85, 8.05):
        emit_box(mb, P(bu, 1.68, yF + 0.21), R_BX, UP, R_BZ, 0.04, 0.21, 0.18, BRONZE, 1.0)
    p_pl = P(8.15, 0.85, yF)
    emit_cyl(mb, p_pl[0], p_pl[2], yF, yF + 0.52, 0.22, 0.27, BRONZE, segs=10)
    for fi in range(7):
        ang = fi * (2 * math.pi / 7.0) + 0.3
        tip = (p_pl[0] + math.cos(ang) * 0.34, yF + 1.32 + 0.12 * math.sin(fi * 1.7), p_pl[2] + math.sin(ang) * 0.28)
        mid = (p_pl[0] + math.cos(ang) * 0.18, yF + 1.05, p_pl[2] + math.sin(ang) * 0.15)
        emit_tube_path(mb, [(p_pl[0], yF + 0.50, p_pl[2]), mid, tip], 0.035, "Atrium_PalmGreenDE", segs=5, r_end=0.008)
    for cu in (-3.0, 2.6, 7.3):
        cd = 1.42
        emit_box(mb, P(cu, cd, 0.5 * (yF + 0.12 + yCeil - 0.08)), R_BX, UP, R_BZ, 0.19, 0.5 * (yCeil - 0.08 - yF - 0.12), 0.19, WOOD, 1.0)
        emit_box(mb, P(cu, cd, yF + 0.07), R_BX, UP, R_BZ, 0.23, 0.07, 0.23, BRONZE, 1.0)
        emit_box(mb, P(cu, cd, yCeil - 0.05), R_BX, UP, R_BZ, 0.23, 0.05, 0.23, BRONZE, 1.0)
    emit_box(mb, P(1.55, 0.90, 209.92), R_BX, UP, R_BZ, 2.85, 0.04, 0.07, LAMP, 1.0)
    for pu in (-1.1, 1.55, 4.2):
        emit_tube(mb, P(pu, 0.90, 209.96), P(pu, 0.90, yCeil), 0.012, STEEL, segs=5)

    # =============== MAIN ENTRANCE VESTIBULE ===============
    v_u0, v_u1 = -1.40, 4.95
    v_d0, v_d1 = 2.44, 3.92
    v_yF, v_yC = 207.56, 210.28
    emit_box(mb, P(0.5 * (v_u0 + v_u1), 0.5 * (v_d0 + v_d1), v_yF - 0.03), R_BX, UP, R_BZ, (v_u1 - v_u0) * 0.5 + 0.02, 0.035, (v_d1 - v_d0) * 0.5, STONE, 1.8)
    emit_box(mb, P(0.5 * (v_u0 + v_u1), 0.5 * (v_d0 + v_d1), v_yF - 0.34), R_BX, UP, R_BZ, (v_u1 - v_u0) * 0.5 + 0.02, 0.33, (v_d1 - v_d0) * 0.5, STONE, 1.8)
    emit_box(mb, P(0.5 * (v_u0 + v_u1), 0.5 * (v_d0 - 0.04 + v_d1 + 0.14), v_yC + 0.055), R_BX, UP, R_BZ,
             (v_u1 - v_u0) * 0.5 + 0.10, 0.055, (v_d1 + 0.14 - v_d0 + 0.04) * 0.5, BRONZE, 1.0)
    emit_box(mb, P(0.5 * (v_u0 + v_u1), v_d1 + 0.11, v_yC + 0.055), R_BX, UP, R_BZ, (v_u1 - v_u0) * 0.5 + 0.12, 0.075, 0.025, "Atrium_BrassDE", 1.0)
    for k in range(4):
        uu = v_u0 + (k + 0.5) * (v_u1 - v_u0) / 4.0
        pc = P(uu, 0.5 * (v_d0 + v_d1), v_yC - 0.008)
        emit_disc_h(mb, pc[0], pc[1], pc[2], 0.14, LAMP, segs=10, face_up=False)
    for su in (v_u0, v_u1):
        for sd in (v_d0 + 0.02, 0.5 * (v_d0 + v_d1), v_d1 - 0.02):
            emit_box(mb, P(su, sd, 0.5 * ((v_yF - 0.45) + v_yC)), R_BX, UP, R_BZ, 0.04, 0.5 * (v_yC - (v_yF - 0.45)), 0.04, BRONZE, 1.0)
        mb.add_quad_dir(P(su, v_d0 + 0.03, v_yF + 0.03), P(su, v_d1 - 0.03, v_yF + 0.03), P(su, v_d1 - 0.03, v_yC - 0.02), P(su, v_d0 + 0.03, v_yC - 0.02),
                        (R_BX if su == v_u0 else neg(R_BX)), GLASS, [(0, 0), (0.9, 0), (0.9, 1.5), (0, 1.5)])
    for gu0, gu1 in ((v_u0 + 0.05, -0.45), (3.95, v_u1 - 0.05)):
        mb.add_quad_dir(P(gu0, v_d1, v_yF + 0.05), P(gu1, v_d1, v_yF + 0.05), P(gu1, v_d1, v_yC - 0.03), P(gu0, v_d1, v_yC - 0.03),
                        OUT, GLASS, [(0, 0), (1.0, 0), (1.0, 1.5), (0, 1.5)])
    mb.add_quad_dir(P(v_u0 + 0.05, v_d1, v_yC - 0.45), P(v_u1 - 0.05, v_d1, v_yC - 0.45), P(v_u1 - 0.05, v_d1, v_yC - 0.03), P(v_u0 + 0.05, v_d1, v_yC - 0.03),
                    OUT, GLASS, [(0, 0), (2.8, 0), (2.8, 0.25), (0, 0.25)])
    for pu in (v_u0 + 0.02, -0.45, 1.75, 3.95, v_u1 - 0.02):
        emit_box(mb, P(pu, v_d1, 0.5 * ((v_yF - 0.45) + v_yC)), R_BX, UP, R_BZ, 0.04, 0.5 * (v_yC - (v_yF - 0.45)), 0.045, BRONZE, 1.0)
    emit_box(mb, P(0.5 * (v_u0 + v_u1), v_d1, v_yC - 0.44), R_BX, UP, R_BZ, (v_u1 - v_u0) * 0.5 - 0.02, 0.035, 0.045, BRONZE, 1.0)
    emit_box(mb, P(0.5 * (v_u0 + v_u1), v_d1, v_yF + 0.02), R_BX, UP, R_BZ, (v_u1 - v_u0) * 0.5 - 0.02, 0.025, 0.045, BRONZE, 1.0)
    for lu0, lu1 in ((-0.42, 0.50), (3.00, 3.92)):
        ld = v_d1 - 0.055
        emit_box(mb, P(0.5 * (lu0 + lu1), ld, 0.5 * (v_yF + 0.06 + v_yC - 0.45)), R_BX, UP, R_BZ, (lu1 - lu0) * 0.5 - 0.02, 0.5 * (v_yC - 0.45 - v_yF - 0.06), 0.012, GLASS, 1.0)
        for sk in (lu0 + 0.02, lu1 - 0.02):
            emit_box(mb, P(sk, ld, 0.5 * (v_yF + 0.06 + v_yC - 0.45)), R_BX, UP, R_BZ, 0.022, 0.5 * (v_yC - 0.45 - v_yF - 0.06), 0.022, BRONZE, 1.0)
        emit_box(mb, P(0.5 * (lu0 + lu1), ld, v_yC - 0.46), R_BX, UP, R_BZ, (lu1 - lu0) * 0.5, 0.022, 0.022, BRONZE, 1.0)
        hu = lu1 - 0.10 if lu0 < 1.0 else lu0 + 0.10
        emit_box(mb, P(hu, ld + 0.03, v_yF + 1.05), R_BX, UP, R_BZ, 0.016, 0.28, 0.016, STEEL, 1.0)
    for i in range(2):
        sy = v_yF - 0.05 - i * 0.11
        sd0 = v_d1 + 0.04 + i * 0.40
        sd1 = sd0 + 0.42
        emit_box(mb, P(1.75, 0.5 * (sd0 + sd1), sy - 0.06), R_BX, UP, R_BZ, 3.05, 0.06, 0.5 * (sd1 - sd0), STONE, 1.8)
    emit_box(mb, P(1.75, 0.5 * (v_d1 + 0.04 + v_d1 + 0.86), 206.98), R_BX, UP, R_BZ, 3.07, 0.42, 0.41, STONE, 1.8)
    for su in (-0.85, 4.40):
        pts = [P(su, v_d1 + 0.04, v_yF + 0.90), P(su, v_d1 + 0.50, v_yF + 0.52), P(su, v_d1 + 0.86, v_yF + 0.22)]
        emit_tube_path(mb, pts, 0.028, STEEL, segs=6)
        emit_tube(mb, P(su, v_d1 + 0.82, 206.72), P(su, v_d1 + 0.82, v_yF + 0.22), 0.024, STEEL, segs=6)
    emit_atlas_box(mb, P, -1.02, v_d1 + 0.02, v_d1 + 0.06, v_yF + 1.25, v_yF + 1.49, 0.96, 0.24, "sign_buergeramt", uv, OUT, BRONZE, frame_w=0.03, flip_u=True)

    # =============== UPPER-FLOOR ILLUMINATED OFFICE BAYS ===============
    def build_office_bay(u0, u1, y0, y1, seed=0):
        d0, d1 = 0.26, 0.40
        nwin = max(1, int(round((u1 - u0) / 2.25)))
        for k in range(nwin):
            ua = u0 + k * (u1 - u0) / nwin
            ub = u0 + (k + 1) * (u1 - u0) / nwin
            key = "office_bg_%d" % ((k + seed * 3) % 4)
            uu0, vv0, uu1, vv1 = atlas_uv(uv, key, 0.002)
            mb.add_quad_dir(P(ua, d0, y0 + 0.03), P(ub, d0, y0 + 0.03), P(ub, d0, y1 - 0.03), P(ua, d0, y1 - 0.03),
                            OUT, ATG, [(uu1, vv0), (uu0, vv0), (uu0, vv1), (uu1, vv1)])
            um = 0.5 * (ua + ub)
            emit_box(mb, P(um, d0 + 0.09, y1 - 0.12), R_BX, UP, R_BZ, (ub - ua) * 0.42, 0.028, 0.06, LAMP, 1.0)
            var_i = (k + seed * 3) % 4
            if var_i == 0:
                emit_box(mb, P(um - 0.10, d0 + 0.12, y0 + 0.27), R_BX, UP, R_BZ, (ub - ua) * 0.30, 0.13, 0.08, WOOD, 1.0)
                emit_box(mb, P(um - 0.48, d0 + 0.12, y0 + 0.56), R_BX, UP, R_BZ, 0.12, 0.08, 0.04, DARK, 1.0)
            elif var_i == 1:
                emit_box(mb, P(um + 0.25, d0 + 0.10, y0 + 0.42), R_BX, UP, R_BZ, 0.28, 0.34, 0.06, DARK, 1.0)
                emit_box(mb, P(um + 0.25, d0 + 0.16, y0 + 0.48), R_BX, UP, R_BZ, 0.22, 0.20, 0.010, "Atrium_LampCyanDE", 1.0, faces=("+z",))
            elif var_i == 2:
                emit_box(mb, P(um, d0 + 0.12, y0 + 0.22), R_BX, UP, R_BZ, (ub - ua) * 0.34, 0.10, 0.08, WOOD, 1.0)
                for ch_u in (um - 0.32, um + 0.32):
                    emit_box(mb, P(ch_u, d0 + 0.12, y0 + 0.40), R_BX, UP, R_BZ, 0.11, 0.16, 0.05, "Atrium_FrameBronzeDE", 1.0)
            else:
                emit_box(mb, P(um - 0.30, d0 + 0.10, y0 + 0.40), R_BX, UP, R_BZ, 0.26, 0.30, 0.06, WOOD, 1.0)
                emit_box(mb, P(um + 0.36, d0 + 0.12, y0 + 0.28), R_BX, UP, R_BZ, 0.18, 0.16, 0.06, "Atrium_PalmGreenDE", 1.0)
                emit_box(mb, P(um + 0.36, d0 + 0.12, y0 + 0.12), R_BX, UP, R_BZ, 0.07, 0.06, 0.06, "Atrium_FrameBronzeDE", 1.0)
            emit_box(mb, P(um, d0 + 0.15, y0 + 0.02), R_BX, UP, R_BZ, (ub - ua) * 0.5, 0.03, 0.16, CSTONE, 1.0)
            emit_box(mb, P(um, d0 + 0.15, y1 - 0.02), R_BX, UP, R_BZ, (ub - ua) * 0.5, 0.03, 0.16, CSTONE, 1.0)
        mb.add_quad_dir(P(u0 + 0.02, d1, y0 + 0.02), P(u1 - 0.02, d1, y0 + 0.02), P(u1 - 0.02, d1, y1 - 0.02), P(u0 + 0.02, d1, y1 - 0.02),
                        OUT, GLASS, [(u0 / 3.0, y0 / 3.4), (u1 / 3.0, y0 / 3.4), (u1 / 3.0, y1 / 3.4), (u0 / 3.0, y1 / 3.4)])
        nm_ = max(2, int(round((u1 - u0) / 1.48)))
        for k in range(nm_ + 1):
            mu = u0 + k * (u1 - u0) / nm_
            emit_box(mb, P(mu, d1 + 0.012, 0.5 * (y0 + y1)), R_BX, UP, R_BZ, 0.028, 0.5 * (y1 - y0) + 0.01, 0.026, BRONZE, 1.0)
        for ry in (y0 + 0.02, y1 - 0.02):
            emit_box(mb, P(0.5 * (u0 + u1), d1 + 0.012, ry), R_BX, UP, R_BZ, (u1 - u0) * 0.5, 0.026, 0.030, BRONZE, 1.0)
        for su in (u0, u1):
            emit_box(mb, P(su, 0.5 * (d0 + d1), 0.5 * (y0 + y1)), R_BX, UP, R_BZ, 0.025, 0.5 * (y1 - y0), 0.5 * (d1 - d0), CSTONE, 1.0)

    build_office_bay(-16.90, -11.25, 212.46, 214.11, seed=0)
    build_office_bay(-6.85, 4.90, 212.46, 214.11, seed=1)
    build_office_bay(4.95, 11.40, 212.46, 214.11, seed=2)
    build_office_bay(14.30, 23.20, 212.46, 214.11, seed=3)
    build_office_bay(-17.40, -8.50, 215.96, 217.62, seed=4)
    build_office_bay(-8.45, 0.50, 215.96, 217.62, seed=5)
    build_office_bay(0.55, 9.50, 215.96, 217.62, seed=6)
    build_office_bay(14.30, 23.80, 215.96, 217.62, seed=7)
    build_office_bay(-17.40, -8.50, 219.46, 221.12, seed=8)
    build_office_bay(-8.45, 0.50, 219.46, 221.12, seed=9)
    build_office_bay(0.55, 9.50, 219.46, 221.12, seed=10)
    build_office_bay(14.30, 23.80, 219.46, 221.12, seed=11)

    # ---- GROUNDED STRUCTURAL BRONZE FACADE FRAME ----
    # Continuous bronze mullion columns at o=0.20 (within the o<=0.30 porch-clear
    # plane, clear of outer shell vertices at o<=0.09 except u=24.2 far east) from
    # buried footing y=203.70 to y=221.14, tied by segmented beams into one grounded
    # structural component spanning u -17.80..23.80. Grounds all upper-floor office
    # bays, palms, frames and lamps for Gate 1.
    fr_o = 0.20
    fr_u = [-17.80, -15.30, -12.00, -9.00, -6.85, -3.40, 0.05, 3.50, 6.90, 10.20,
            13.50, 16.30, 19.10, 22.00, 23.80]
    fr_y0, fr_y1 = 203.70, 221.14
    for fu in fr_u:
        emit_box(mb, P(fu, fr_o, 0.5 * (fr_y0 + fr_y1)), R_BX, UP, R_BZ,
                 0.045, 0.5 * (fr_y1 - fr_y0), 0.05, BRONZE, 1.0)
    for bi in range(len(fr_u) - 1):
        ua, ub = fr_u[bi], fr_u[bi + 1]
        uc, hx = 0.5 * (ua + ub), 0.5 * (ub - ua) + 0.055
        for by, hby in ((221.06, 0.07), (217.75, 0.05), (213.80, 0.05), (204.00, 0.28)):
            emit_box(mb, P(uc, fr_o, by), R_BX, UP, R_BZ, hx, hby, 0.045, BRONZE, 1.0)


# ==============================================================================
# 3. AQUAPARK BAUNATAL INDOOR POOL ATRIUM
# ==============================================================================

def build_aquapark(mb, uv):
    OUT = A_BZ
    IN = neg(A_BZ)
    UP = UPW
    P = aqua_w
    GLASS = "Atrium_GlassDE"
    DARK = "Atrium_FrameDarkDE"
    STEEL = "Atrium_SteelDE"
    DECK = "Atrium_DeckDE"
    TILE = "Atrium_PoolTileDE"
    WATER = "Atrium_PoolWaterDE"
    COPE = "Atrium_PoolCopingDE"
    LAMP = "Atrium_LampWarmDE"
    CYAN = "Atrium_LampCyanDE"
    SLDO = "Atrium_SlideOrangeDE"
    SLDY = "Atrium_SlideYellowDE"
    GREEN = "Atrium_PalmGreenDE"
    TRUNK = "Atrium_PalmTrunkDE"
    AT = "Atrium_AtlasDE"
    ACOU = "Atrium_AcousticDE"
    WOOD = "Atrium_WoodDE"
    STONE = "Atrium_StoneDE"
    WHITE = "Atrium_PaintWhiteDE"
    BLUE = "Atrium_PoolBlueDE"

    uL, uR = -25.40, 25.40
    dBack, dGlass = 6.22, 8.46
    yFloor, yCeil, yTop = 213.22, 218.34, 218.40

    # ---- floor deck + stone base plinth ----
    mb.add_quad_dir(P(uL, dBack, yFloor), P(uR, dBack, yFloor), P(uR, dGlass + 0.02, yFloor), P(uL, dGlass + 0.02, yFloor),
                    UP, DECK, tile_uv(uL, uR, dBack, dGlass + 0.02, 2.2))
    emit_box(mb, P(0.5 * (uL + uR), dGlass + 0.06, yFloor - 0.58), A_BX, UP, A_BZ, (uR - uL) * 0.5 + 0.05, 0.60, 0.045, STONE, 2.0)
    for su in (uL, uR):
        emit_box(mb, P(su, 0.5 * (dBack + dGlass), yFloor - 0.58), A_BX, UP, A_BZ, 0.045, 0.60, (dGlass - dBack) * 0.5 + 0.04, STONE, 2.0)

    # ---- back wall: mosaic wainscot + white middle + acoustic top ----
    mb.add_quad_dir(P(uL, dBack, yFloor), P(uR, dBack, yFloor), P(uR, dBack, yFloor + 1.50), P(uL, dBack, yFloor + 1.50),
                    OUT, TILE, tile_uv(uL, uR, 0.0, 1.50, 1.5))
    mb.add_quad_dir(P(uL, dBack, yFloor + 1.50), P(uR, dBack, yFloor + 1.50), P(uR, dBack, yFloor + 3.42), P(uL, dBack, yFloor + 3.42),
                    OUT, WHITE, tile_uv(uL, uR, 0.0, 1.92, 2.0))
    mb.add_quad_dir(P(uL, dBack, yFloor + 3.42), P(uR, dBack, yFloor + 3.42), P(uR, dBack, yTop - 0.04), P(uL, dBack, yTop - 0.04),
                    OUT, ACOU, tile_uv(uL, uR, 0.0, 1.76, 2.2))
    mural_us = [-23.55, -19.65, -10.35, -6.45, -2.55, 1.35, 5.25, 9.15]
    for mu in mural_us:
        emit_atlas(mb, P, mu, dBack + 0.03, 215.50, 3.30, 1.65, "mural_palms", uv, OUT, mat="Atrium_AtlasDE", flip_u=True)
    emit_atlas_box(mb, P, 0.0, dBack + 0.02, dBack + 0.12, yTop - 1.18, yTop - 0.24, 5.10, 0.96, "aqua_title", uv, OUT, DARK, frame_w=0.05, flip_u=True)
    for key, du in (("depth_180", -17.30), ("depth_130", -16.20), ("depth_090", -15.10)):
        emit_atlas_box(mb, P, du, dBack + 0.02, dBack + 0.08, 216.00, 216.53, 1.06, 0.53, key, uv, OUT, DARK, frame_w=0.035, flip_u=True)
    for i, ku in enumerate((-4.6, -1.9, 0.8, 3.5)):
        emit_atlas_box(mb, P, ku, dBack + 0.02, dBack + 0.08, 216.06, 216.52, 0.42, 0.42, "lane_%d" % (i + 1), uv, OUT, DARK, frame_w=0.02, flip_u=True)
    emit_atlas_box(mb, P, 16.85, dBack + 0.02, dBack + 0.09, 214.30, 215.15, 1.05, 1.05, "wave_emblem", uv, OUT, DARK, frame_w=0.035, flip_u=True)
    emit_atlas_box(mb, P, 14.50, dBack + 0.02, dBack + 0.09, 216.02, 216.62, 1.60, 0.60, "pool_25m", uv, OUT, DARK, frame_w=0.03, flip_u=True)
    emit_atlas_box(mb, P, 21.00, dBack + 0.02, dBack + 0.09, 214.78, 215.33, 4.40, 0.55, "aqua_sub", uv, OUT, DARK, frame_w=0.035, flip_u=True)

    # ---- POOL BASIN ----
    pu0, pu1 = -14.60, 14.60
    pd0, pd1 = 6.46, 8.04
    yWater = 213.04
    rim = 0.15
    emit_box(mb, P(0.5 * (pu0 + pu1), pd0 - rim * 0.5, 213.27), A_BX, UP, A_BZ, (pu1 - pu0) * 0.5 + rim, 0.055, rim * 0.5, COPE, 1.0)
    emit_box(mb, P(0.5 * (pu0 + pu1), pd1 + rim * 0.5, 213.27), A_BX, UP, A_BZ, (pu1 - pu0) * 0.5 + rim, 0.055, rim * 0.5, COPE, 1.0)
    emit_box(mb, P(pu0 - rim * 0.5, 0.5 * (pd0 + pd1), 213.27), A_BX, UP, A_BZ, rim * 0.5, 0.055, (pd1 - pd0) * 0.5, COPE, 1.0)
    emit_box(mb, P(pu1 + rim * 0.5, 0.5 * (pd0 + pd1), 213.27), A_BX, UP, A_BZ, rim * 0.5, 0.055, (pd1 - pd0) * 0.5, COPE, 1.0)
    mb.add_quad_dir(P(pu0, pd0, 213.24), P(pu1, pd0, 213.24), P(pu1, pd0, 212.78), P(pu0, pd0, 212.78), OUT, TILE, tile_uv(pu0, pu1, 0, 0.46, 1.2))
    mb.add_quad_dir(P(pu0, pd1, 213.24), P(pu1, pd1, 213.24), P(pu1, pd1, 212.78), P(pu0, pd1, 212.78), IN, TILE, tile_uv(pu0, pu1, 0, 0.46, 1.2))
    mb.add_quad_dir(P(pu0, pd0, 213.24), P(pu0, pd1, 213.24), P(pu0, pd1, 212.78), P(pu0, pd0, 212.78), neg(A_BX), TILE, tile_uv(pd0, pd1, 0, 0.46, 1.2))
    mb.add_quad_dir(P(pu1, pd0, 213.24), P(pu1, pd1, 213.24), P(pu1, pd1, 212.78), P(pu1, pd0, 212.78), A_BX, TILE, tile_uv(pd0, pd1, 0, 0.46, 1.2))
    uv_w = [(0.0, 0.08), (1.0, 0.08), (1.0, 0.92), (0.0, 0.92)]
    mb.add_quad_dir(P(pu0 + 0.04, pd0 + 0.03, yWater), P(pu1 - 0.04, pd0 + 0.03, yWater), P(pu1 - 0.04, pd1 - 0.03, yWater), P(pu0 + 0.04, pd1 - 0.03, yWater),
                    UP, WATER, uv_w)

    # ---- FLOATING LANE ROPES ----
    rope_ds = (6.855, 7.645)
    n_floats = 66
    for ri, rd in enumerate(rope_ds):
        anchor_pts = []
        for k in range(n_floats):
            uu = pu0 + 0.30 + k * ((pu1 - pu0 - 0.60) / (n_floats - 1))
            if k % 5 == 0:
                mat = WHITE
            else:
                mat = SLDY if (k + ri) % 2 == 0 else SLDO
            emit_box(mb, P(uu, rd, yWater + 0.045), A_BX, UP, A_BZ, 0.10, 0.035, 0.055, mat, 1.0)
            anchor_pts.append(P(uu, rd, yWater + 0.045))
        # Continuous stainless lane-rope anchor cable running down to pool basin footing
        # (y=212.0, hidden below opaque water) ties every float along the lane into one
        # grounded structural component.
        cable_pts = [P(pu0 + 0.30 - 0.06, rd, 212.0)] + anchor_pts + [P(pu1 - 0.30 + 0.06, rd, 212.0)]
        emit_tube_path(mb, cable_pts, 0.012, STEEL, segs=4)

    # ---- STAINLESS POOL LADDERS ----
    def build_ladder(lu, ld=6.62, drop=0.0):
        for sgn in (-0.21, 0.21):
            pts = [P(lu + sgn, ld + 0.10, 213.32),
                   P(lu + sgn, ld + 0.08, 214.05),
                   P(lu + sgn, ld - 0.02, 214.22),
                   P(lu + sgn, ld - 0.16, 214.10),
                   P(lu + sgn, ld - 0.18, 213.18),
                   P(lu + sgn, ld - 0.18, 212.86 - drop)]
            emit_tube_path(mb, pts, 0.024, STEEL, segs=6)
        for ry in (213.16, 212.98, 212.84 - drop):
            emit_tube(mb, P(lu - 0.21, ld - 0.18, ry), P(lu + 0.21, ld - 0.18, ry), 0.018, STEEL, segs=5)
        for sgn in (-0.21, 0.21):
            emit_box(mb, P(lu + sgn, ld + 0.10, 213.33), A_BX, UP, A_BZ, 0.045, 0.012, 0.045, STEEL, 1.0)
    for lu in (-8.2, 0.4, 8.6):
        build_ladder(lu, drop=0.08 if abs(lu - 0.4) < 0.01 else 0.0)

    # ---- CURVING INDOOR WATERSLIDE TUBES ----
    def slide_tube(u_start, u_end, n_seg, dn_center, dn_amp, dn_freq, phase, y_top, y_bot, r, mat):
        pts = []
        for i in range(n_seg):
            t = i / float(n_seg - 1)
            uu = u_start + (u_end - u_start) * t
            yy = y_top + (y_bot - y_top) * (t ** 0.92)
            dd = dn_center + dn_amp * math.sin(t * 2.0 * math.pi * dn_freq + phase)
            pts.append(P(uu, dd, yy))
        emit_tube_path(mb, pts, r, mat, segs=10, uv_scale=1.2)
        for i in range(4, n_seg - 1, 6):
            p = pts[i]
            q = pts[i + 1]
            tv = (q[0] - p[0], q[1] - p[1], q[2] - p[2])
            tl = math.sqrt(sum(x * x for x in tv)) or 1.0
            off = 0.10 / tl
            p2 = (p[0] + tv[0] * off, p[1] + tv[1] * off, p[2] + tv[2] * off)
            emit_tube_path(mb, [pts[i], p2], r + 0.045, STEEL, segs=10)
        for i in (6, 18, 30):
            if i >= len(pts):
                continue
            p = pts[i]
            emit_tube(mb, (p[0], yFloor - 1.10, p[2]), (p[0], p[1] - r * 0.8, p[2]), 0.035, STEEL, segs=6)
        return pts

    slide_tube(-24.60, -14.70, 46, 7.22, 0.42, 2.5, 0.0, 217.32, 213.72, 0.36, SLDO)
    slide_tube(-24.40, -14.90, 42, 7.22, 0.42, 2.2, 2.1, 216.88, 213.96, 0.30, SLDY)
    emit_box(mb, P(-24.75, 7.25, 217.18), A_BX, UP, A_BZ, 0.30, 0.16, 0.72, SLDO, 1.0)
    emit_box(mb, P(-24.75, 7.25, 217.37), A_BX, UP, A_BZ, 0.34, 0.03, 0.76, WHITE, 1.0)
    slide_tube(16.30, 21.90, 34, 7.22, 0.40, 1.6, 0.7, 217.26, 213.74, 0.34, SLDY)
    slide_tube(16.80, 22.10, 30, 7.24, 0.34, 1.4, 3.6, 216.84, 214.02, 0.26, SLDO)

    # ---- PALM-COURT LOUNGERS ----
    def build_lounger(cu, cd, towel_key="towel_teal"):
        y0 = yFloor + 0.26
        emit_box(mb, P(cu, cd, y0), A_BX, UP, A_BZ, 0.34, 0.030, 0.72, WHITE, 1.0)
        for k in range(4):
            t = k / 3.0
            bd = cd - 0.70 - t * 0.06
            by = y0 + 0.04 + t * 0.36
            emit_box(mb, P(cu, bd - t * 0.16, by), A_BX, UP, A_BZ, 0.32, 0.032, 0.13, WHITE, 1.0)
        for sgn_u in (-0.30, 0.30):
            for sgn_d in (-0.55, 0.62):
                emit_tube(mb, P(cu + sgn_u, cd + sgn_d, yFloor - 0.24), P(cu + sgn_u, cd + sgn_d, y0 - 0.01), 0.022, STEEL, segs=5)
        u0, v0, u1, v1 = atlas_uv(uv, towel_key, 0.01)
        mb.add_quad_dir(P(cu - 0.29, cd - 0.55, y0 + 0.034), P(cu - 0.29, cd + 0.66, y0 + 0.034),
                        P(cu + 0.29, cd + 0.66, y0 + 0.034), P(cu + 0.29, cd - 0.55, y0 + 0.034),
                        UP, AT, [(u0, v0), (u0, v1), (u1, v1), (u1, v0)])
        mb.add_quad_dir(P(cu - 0.27, cd - 0.60, y0 + 0.09), P(cu - 0.27, cd - 0.90, y0 + 0.42),
                        P(cu + 0.27, cd - 0.90, y0 + 0.42), P(cu + 0.27, cd - 0.60, y0 + 0.09),
                        OUT, AT, [(u0, v0), (u0, v1), (u1, v1), (u1, v0)])

    build_lounger(-15.95, 7.28, towel_key="towel_teal")
    build_lounger(-17.45, 7.28, towel_key="towel_orange")
    build_lounger(15.05, 7.22, towel_key="towel_teal")
    build_lounger(16.65, 7.22, towel_key="towel_orange")
    build_lounger(18.25, 7.22, towel_key="towel_teal")
    build_lounger(19.85, 7.22, towel_key="towel_orange")

    # ---- POTTED DECORATIVE PALMS ----
    def build_palm(cu, cd, h_trunk=1.55, n_fronds=9, seed=1):
        base = P(cu, cd, yFloor)
        emit_cyl(mb, base[0], base[2], yFloor - 0.22, yFloor + 0.48, 0.22, 0.29, SLDO if seed % 2 == 0 else STONE, segs=10)
        emit_cyl(mb, base[0], base[2], yFloor + 0.48, yFloor + 0.54, 0.30, 0.30, WHITE, segs=10)
        tp = []
        for i in range(6):
            t = i / 5.0
            tp.append(P(cu + 0.10 * math.sin(t * 2.2 + seed), cd + 0.04 * math.cos(t * 2.6 + seed), yFloor + 0.52 + h_trunk * t))
        emit_tube_path(mb, tp, 0.085, TRUNK, segs=7, r_end=0.055)
        top = tp[-1]
        for fi in range(n_fronds):
            ang = fi * (2.0 * math.pi / n_fronds) + seed * 0.7
            ln = 0.68 + 0.14 * math.sin(fi * 1.9 + seed)
            dx, dz = math.cos(ang), math.sin(ang)
            p0 = top
            p1 = (top[0] + dx * ln * 0.45, top[1] + 0.22, top[2] + dz * ln * 0.18)
            p2 = (top[0] + dx * ln * 0.82, top[1] + 0.18, top[2] + dz * ln * 0.26)
            p3 = (top[0] + dx * ln * 0.98, top[1] - 0.14, top[2] + dz * ln * 0.29)
            emit_tube_path(mb, [p0, p1, p2, p3], 0.075, GREEN, segs=5, r_end=0.012)
        emit_sphere(mb, (top[0], top[1] - 0.08, top[2]), 0.115, TRUNK, segs=6, rings=3)
    build_palm(-24.30, 6.62, 1.50, 8, 1)
    build_palm(-18.90, 6.62, 1.45, 8, 2)
    build_palm(14.95, 6.62, 1.48, 8, 3)
    build_palm(21.15, 6.62, 1.55, 9, 4)
    build_palm(23.95, 8.02, 1.42, 8, 5)
    build_palm(-24.30, 7.92, 1.42, 8, 6)

    # ---- WARM ACOUSTIC CEILING BEAMS + LIGHTING ----
    for bd in (6.70, 7.30, 7.90):
        emit_box(mb, P(0.5 * (uL + uR), bd, 218.10), A_BX, UP, A_BZ, (uR - uL) * 0.5, 0.12, 0.10, ACOU, 2.0)
    for k in range(11):
        bu = uL + 2.4 + k * 4.60
        emit_box(mb, P(bu, 0.5 * (dBack + dGlass), 218.12), A_BX, UP, A_BZ, 0.11, 0.14, (dGlass - dBack) * 0.5, WOOD, 1.8)
    for cd in (7.00, 7.60):
        for k in range(4):
            ua = -20.0 + k * 11.8
            emit_box(mb, P(ua, cd, 218.25), A_BX, UP, A_BZ, 4.8, 0.025, 0.045, LAMP, 1.0)
    emit_box(mb, P(0.5 * (pu0 + pu1), pd0 - 0.19, yFloor + 0.06), A_BX, UP, A_BZ, (pu1 - pu0) * 0.5, 0.035, 0.022, CYAN, 1.0)
    for k in range(6):
        lu = -20.0 + k * 8.0
        pc = P(lu, 7.25, 216.75)
        emit_tube(mb, P(lu, 7.25, 216.88), P(lu, 7.25, 218.0), 0.012, STEEL, segs=5)
        emit_sphere(mb, pc, 0.25, LAMP, segs=10, rings=5)
        emit_cyl(mb, pc[0], pc[2], 216.95, 217.06, 0.32, 0.16, DARK, segs=10, cap_top=False)

    # ---- FRONT CURTAIN WALL ----
    du0, du1 = -11.55, -7.05
    glass_y0 = 213.26
    pieces = [(uL + 0.04, du0, glass_y0, yTop - 0.02), (du1, uR - 0.04, glass_y0, yTop - 0.02)]
    for gu0, gu1, gy0, gy1 in pieces:
        mb.add_quad_dir(P(gu0, dGlass, gy0), P(gu1, dGlass, gy0), P(gu1, dGlass, gy1), P(gu0, dGlass, gy1),
                        OUT, GLASS, [(gu0 / 2.6, gy0 / 3.2), (gu1 / 2.6, gy0 / 3.2), (gu1 / 2.6, gy1 / 3.2), (gu0 / 2.6, gy1 / 3.2)])
    mb.add_quad_dir(P(du0, dGlass, 216.42), P(du1, dGlass, 216.42), P(du1, dGlass, yTop - 0.02), P(du0, dGlass, yTop - 0.02),
                    OUT, GLASS, [(0, 0), (1.7, 0), (1.7, 0.6), (0, 0.6)])
    n_mull = 22
    for k in range(n_mull + 1):
        mu = uL + k * (uR - uL) / n_mull
        if du0 - 0.08 < mu < du1 + 0.08:
            continue
        emit_box(mb, P(mu, dGlass, 0.5 * (212.25 + yTop)), A_BX, UP, A_BZ, 0.045, 0.5 * (yTop - 212.25), 0.05, DARK, 1.0)
    for mu in (du0, -9.30, du1):
        emit_box(mb, P(mu, dGlass + 0.01, 0.5 * (212.25 + 216.42)), A_BX, UP, A_BZ, 0.06, 0.5 * (216.42 - 212.25), 0.06, DARK, 1.0)
    emit_box(mb, P(-9.30, dGlass + 0.01, 216.42), A_BX, UP, A_BZ, (du1 - du0) * 0.5, 0.055, 0.06, DARK, 1.0)
    emit_box(mb, P(0.5 * (uL + uR), dGlass, 217.02), A_BX, UP, A_BZ, (uR - uL) * 0.5, 0.04, 0.055, DARK, 1.0)
    emit_box(mb, P(0.5 * (uL + uR), dGlass + 0.02, yTop - 0.02), A_BX, UP, A_BZ, (uR - uL) * 0.5 + 0.08, 0.10, 0.08, DARK, 1.0)
    emit_box(mb, P(0.5 * (uL + uR), 0.5 * (dBack + dGlass + 0.10), yTop + 0.075), A_BX, UP, A_BZ, (uR - uL) * 0.5 + 0.10, 0.055, (dGlass + 0.10 - dBack) * 0.5, DARK, 1.0)
    emit_box(mb, P(0.5 * (uL + uR), dGlass + 0.10, yTop + 0.075), A_BX, UP, A_BZ, (uR - uL) * 0.5 + 0.12, 0.075, 0.025, CYAN, 1.0)
    emit_box(mb, P(0.5 * (uL + du0), dGlass + 0.01, 213.10), A_BX, UP, A_BZ, (du0 - uL) * 0.5, 0.17, 0.06, STONE, 1.6)
    emit_box(mb, P(0.5 * (du1 + uR), dGlass + 0.01, 213.10), A_BX, UP, A_BZ, (uR - du1) * 0.5, 0.17, 0.06, STONE, 1.6)
    for su, nh in ((uL, A_BX), (uR, neg(A_BX))):
        mb.add_quad_dir(P(su, dBack, yFloor), P(su, dGlass, yFloor), P(su, dGlass, yTop - 0.02), P(su, dBack, yTop - 0.02),
                        nh, GLASS, [(0, 0), (1.0, 0), (1.0, 1.4), (0, 1.4)])
        for sd in (dBack + 0.04, 0.5 * (dBack + dGlass), dGlass - 0.04):
            emit_box(mb, P(su, sd, 0.5 * (yFloor + yTop)), A_BX, UP, A_BZ, 0.045, 0.5 * (yTop - yFloor), 0.045, DARK, 1.0)

    # ---- POOL ENTRANCE PORTAL (open sliding glass doors u -10.45..-8.15) ----
    open_u0, open_u1 = -10.45, -8.15
    for gu0, gu1 in ((du0 + 0.06, open_u0 - 0.40), (open_u1 + 0.40, du1 - 0.06)):
        mb.add_quad_dir(P(gu0, dGlass, 213.26), P(gu1, dGlass, 213.26), P(gu1, dGlass, 216.38), P(gu0, dGlass, 216.38),
                        OUT, GLASS, [(0, 0), (0.6, 0), (0.6, 1.2), (0, 1.2)])
    for lu0, lu1 in ((du0 + 0.06, open_u0 - 0.04), (open_u1 + 0.04, du1 - 0.06)):
        ld = dGlass - 0.06
        emit_box(mb, P(0.5 * (lu0 + lu1), ld, 0.5 * (213.28 + 216.36)), A_BX, UP, A_BZ, (lu1 - lu0) * 0.5 - 0.02, 0.5 * (216.36 - 213.28), 0.016, GLASS, 1.0)
        for sk in (lu0 + 0.025, lu1 - 0.025):
            emit_box(mb, P(sk, ld, 0.5 * (213.28 + 216.36)), A_BX, UP, A_BZ, 0.026, 0.5 * (216.36 - 213.28), 0.026, DARK, 1.0)
        emit_box(mb, P(0.5 * (lu0 + lu1), ld, 216.36), A_BX, UP, A_BZ, (lu1 - lu0) * 0.5, 0.026, 0.026, DARK, 1.0)
        emit_box(mb, P(0.5 * (lu0 + lu1), ld, 213.28), A_BX, UP, A_BZ, (lu1 - lu0) * 0.5, 0.026, 0.026, DARK, 1.0)
    for su in (open_u0, open_u1):
        emit_box(mb, P(su, dGlass + 0.02, 0.5 * (213.26 + 216.42)), A_BX, UP, A_BZ, 0.035, 0.5 * (216.42 - 213.26), 0.04, DARK, 1.0)
    emit_box(mb, P(-9.30, dGlass, 213.24), A_BX, UP, A_BZ, 1.65, 0.035, 0.14, STONE, 1.6)
    emit_box(mb, P(-9.30, dGlass + 0.30, 213.02), A_BX, UP, A_BZ, 1.72, 0.09, 0.22, STONE, 1.6)
    emit_box(mb, P(-9.30, dGlass + 0.72, 212.88), A_BX, UP, A_BZ, 1.74, 0.09, 0.22, STONE, 1.6)
    emit_box(mb, P(-9.30, dGlass + 0.44, 212.12), A_BX, UP, A_BZ, 1.76, 0.72, 0.40, STONE, 1.6)
    for su in (-10.85, -7.75):
        pts = [P(su, dGlass + 0.06, 214.42), P(su, dGlass + 0.60, 214.06), P(su, dGlass + 1.02, 213.72)]
        emit_tube_path(mb, pts, 0.028, STEEL, segs=6)
        emit_tube(mb, P(su, dGlass + 0.98, 212.30), P(su, dGlass + 0.98, 213.72), 0.024, STEEL, segs=6)
    emit_atlas_box(mb, P, -11.15, dGlass + 0.03, dGlass + 0.08, 214.55, 215.25, 0.70, 0.70, "wave_emblem", uv, OUT, DARK, frame_w=0.03, flip_u=True)



def main():
    t0 = time.time()
    with open(UV_JSON, "r", encoding="utf-8") as f:
        uv = json.load(f)

    ts = fsu.FSBSurfaceSampler(TILES_Z4, ANCHOR_X, ANCHOR_Z, roi=(780, 950, -420, -270), cell_size=4.5)
    gY = float(ts.hgt_at(ANCHOR_X, ANCHOR_Z))
    print(f"[build] FSB Z4 sampler: anc_y({ANCHOR_X},{ANCHOR_Z})={gY:.4f}", flush=True)

    mb = MeshAcc(ANCHOR_X, gY, ANCHOR_Z)
    build_cineplex(mb, uv)
    build_rathaus(mb, uv, ts)
    build_aquapark(mb, uv)
    print(f"[build] mesh accumulated: verts={len(mb.verts)} faces={len(mb.faces)} tris={mb.tri_count}", flush=True)

    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)

    mats = {
        "Atrium_AtlasDE": make_img_mat("Atrium_AtlasDE", "atrium_atlas.png", roughness=0.34, metallic=0.0),
        "Atrium_AtlasGlowDE": make_img_mat("Atrium_AtlasGlowDE", "atrium_atlas.png", roughness=0.34, metallic=0.0, emissive=0.62, emissive_tex=True),
        "Atrium_WoodDE": make_img_mat("Atrium_WoodDE", "atrium_wood.jpg", roughness=0.60, metallic=0.0),
        "Atrium_StoneDE": make_img_mat("Atrium_StoneDE", "atrium_stone.jpg", roughness=0.52, metallic=0.0),
        "Atrium_DeckDE": make_img_mat("Atrium_DeckDE", "atrium_deck.jpg", roughness=0.72, metallic=0.0),
        "Atrium_PoolTileDE": make_img_mat("Atrium_PoolTileDE", "atrium_pooltiles.jpg", roughness=0.22, metallic=0.04),
        "Atrium_PoolWaterDE": make_img_mat("Atrium_PoolWaterDE", "atrium_poolwater.jpg", roughness=0.08, metallic=0.06),
        "Atrium_AcousticDE": make_img_mat("Atrium_AcousticDE", "atrium_acoustic.jpg", roughness=0.66, metallic=0.0),
        "Atrium_GlassDE": make_glass_mat("Atrium_GlassDE"),
        "Atrium_BackdropDarkDE": make_solid_mat("Atrium_BackdropDarkDE", (0.075, 0.085, 0.115), roughness=0.80, metallic=0.05),
        "Atrium_CarpetRedDE": make_solid_mat("Atrium_CarpetRedDE", (0.42, 0.055, 0.075), roughness=0.92, metallic=0.0),
        "Atrium_PaintWhiteDE": make_solid_mat("Atrium_PaintWhiteDE", (0.92, 0.90, 0.84), roughness=0.68, metallic=0.0),
        "Atrium_PoolCopingDE": make_solid_mat("Atrium_PoolCopingDE", (0.86, 0.93, 0.93), roughness=0.42, metallic=0.0),
        "Atrium_PoolBlueDE": make_solid_mat("Atrium_PoolBlueDE", (0.10, 0.56, 0.72), roughness=0.34, metallic=0.04),
        "Atrium_FrameDarkDE": make_solid_mat("Atrium_FrameDarkDE", (0.07, 0.08, 0.10), roughness=0.34, metallic=0.42),
        "Atrium_FrameBronzeDE": make_solid_mat("Atrium_FrameBronzeDE", (0.26, 0.20, 0.14), roughness=0.34, metallic=0.58),
        "Atrium_SteelDE": make_solid_mat("Atrium_SteelDE", (0.74, 0.77, 0.80), roughness=0.26, metallic=0.85),
        "Atrium_BrassDE": make_solid_mat("Atrium_BrassDE", (0.86, 0.67, 0.24), roughness=0.26, metallic=0.82),
        "Atrium_LampWarmDE": make_solid_mat("Atrium_LampWarmDE", (1.00, 0.93, 0.76), roughness=0.30, metallic=0.0, emission=(0.24, 0.205, 0.14)),
        "Atrium_LampCyanDE": make_solid_mat("Atrium_LampCyanDE", (0.50, 0.93, 1.00), roughness=0.28, metallic=0.0, emission=(0.09, 0.23, 0.24)),
        "Atrium_NeonRedDE": make_solid_mat("Atrium_NeonRedDE", (0.95, 0.15, 0.11), roughness=0.30, metallic=0.0, emission=(0.24, 0.035, 0.03)),
        "Atrium_NeonBlueDE": make_solid_mat("Atrium_NeonBlueDE", (0.15, 0.33, 0.95), roughness=0.30, metallic=0.0, emission=(0.04, 0.09, 0.24)),
        "Atrium_SlideOrangeDE": make_solid_mat("Atrium_SlideOrangeDE", (0.94, 0.40, 0.08), roughness=0.26, metallic=0.0),
        "Atrium_SlideYellowDE": make_solid_mat("Atrium_SlideYellowDE", (0.97, 0.80, 0.10), roughness=0.26, metallic=0.0),
        "Atrium_PalmGreenDE": make_solid_mat("Atrium_PalmGreenDE", (0.11, 0.40, 0.16), roughness=0.72, metallic=0.0),
        "Atrium_PalmTrunkDE": make_solid_mat("Atrium_PalmTrunkDE", (0.34, 0.23, 0.12), roughness=0.85, metallic=0.0),
    }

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

    obj = bpy.data.objects.new(LID, mesh)
    bpy.context.collection.objects.link(obj)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

    os.makedirs(OUT_DIR, exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=OUT_RAW,
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_apply=True,
    )
    _, final_sz = fsu.compact_and_validate_glb(OUT_RAW, OUT_FINAL, max_mb=2.50, max_opaque_side=512, max_alpha_side=512, jpeg_quality=84)
    try:
        os.remove(OUT_RAW)
    except OSError:
        pass
    # copy final into shared landmarks dir
    import shutil
    tmp_dst = DST_FINAL + ".tmp"
    shutil.copyfile(OUT_FINAL, tmp_dst)
    os.replace(tmp_dst, DST_FINAL)
    # save .blend next to exports for reproducibility
    try:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT_DIR, LID + ".blend"))
    except Exception as exc:
        print("[build] save_as_mainfile skipped:", exc)
    print(f"[build] exported {OUT_FINAL}: final={final_sz / 1048576.0:.4f} MiB (<= 2.50 MiB) ({time.time() - t0:.1f}s)", flush=True)

    # compute world bbox
    xs = [v[0] + ANCHOR_X for v in mb.verts]
    zs = [-v[1] + ANCHOR_Z for v in mb.verts]
    ys = [v[2] + gY for v in mb.verts]
    manifest = {
        "id": LID,
        "module": "interiors_glass_atriums",
        "title": "Baunatal Glass-Atrium Interiors: Cineplex Lobby & Entrance, Rathaus Buergerservice Foyer & Lit Office Bays, AquaPark Indoor Pool Atrium",
        "anchor_xz": [ANCHOR_X, ANCHOR_Z],
        "anchor_y": round(gY, 5),
        "radius": RADIUS,
        "glb": f"landmarks/{LID}.glb",
        "glb_size_mib": round(final_sz / 1048576.0, 4),
        "vertices": len(mb.verts),
        "triangles": int(mb.tri_count),
        "bbox_world": {
            "x": [round(min(xs), 2), round(max(xs), 2)],
            "y": [round(min(ys), 2), round(max(ys), 2)],
            "z": [round(min(zs), 2), round(max(zs), 2)],
        },
        "materials": uniq_mats,
        "sites": {
            "cineplex": {
                "lobby_bay_u_range": [-18.50, 11.30],
                "lobby_bay_depth_dn": [0.20, 0.92],
                "lobby_bay_y_range": [210.58, 217.60],
                "entrance_vestibule_u_range": [6.95, 14.05],
                "entrance_vestibule_depth_dn": [0.16, 2.36],
                "entrance_vestibule_y_range": [210.54, 212.68],
                "steps_u_range": [7.55, 13.45],
                "steps_depth_dn": [2.50, 3.88],
                "frame_world_c": [C_C[0], C_C[1]],
                "frame_tan": [C_TAN[0], C_TAN[1]],
                "frame_out_normal": [C_NR[0], C_NR[1]],
            },
            "rathaus": {
                "gf_west_wing_u_range": [-17.80, -11.10],
                "gf_main_wing_u_range": [-6.90, 8.80],
                "gf_depth_o": [0.26, 2.42],
                "gf_y_range": [207.62, 210.96],
                "vestibule_u_range": [-1.40, 4.95],
                "vestibule_depth_o": [2.44, 3.92],
                "vestibule_y_range": [207.56, 210.28],
                "upper_bays_depth_o": [0.26, 0.56],
                "upper_rows_y": [[212.46, 214.11], [215.96, 217.62], [219.46, 221.12]],
                "frame_world_p0": [R_P0[0], R_P0[1]],
                "frame_tan": [R_T[0], R_T[1]],
                "frame_out_normal": [R_N[0], R_N[1]],
            },
            "aquapark": {
                "pool_bay_u_range": [-25.40, 25.40],
                "pool_bay_depth_dn": [6.18, 8.42],
                "pool_bay_y_range": [213.22, 218.40],
                "pool_basin_u_range": [-14.60, 14.60],
                "pool_basin_depth_dn": [6.46, 8.04],
                "water_y": 213.10,
                "entrance_door_u_range": [-11.55, -7.05],
                "steps_depth_dn": [8.66, 9.36],
                "frame_world_p0": [A_P0[0], A_P0[1]],
                "frame_u": [A_U[0], A_U[1]],
                "frame_out_normal": [A_N[0], A_N[1]],
            },
        },
    }
    with open(MANIFEST_JSON, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=1, ensure_ascii=True)
    print(f"[build] manifest: {MANIFEST_JSON}", flush=True)


if __name__ == "__main__":
    main()
