#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Shared Blender 5.3.1 PBR materials, geometry builders, terrain grid interpolation,
and glTF 2.0 (baseline JPEG, 0 Draco, 0 WebP, 0 Cyrillic) exporter for Wave 105.
"""

import os
import json
import math
import bpy
import bmesh
from mathutils import Vector

W105_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave105_v300"
TEX_DIR = os.path.join(W105_DIR, "textures")
GLB_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"
TGRID_JSON = os.path.join(W105_DIR, "wave105_terrain_grids.json")
OBBS_JSON = os.path.join(W105_DIR, "wave105_obbs.json")

ANCHORS = {
    "rosenthal_roda_kirche":                   (-43402.0, 30524.2),
    "waldkappel_schemmern_kirche":             ( 29217.0, 15353.2),
    "frankenberg_haubern_kirche":              (-35248.0, 22414.0),
    "lichtenfels_fuerstenberg_michaeliskirche": (-39823.0,  9463.0),
}

MASKS = {
    "rosenthal_roda_kirche": {
        "minX": -43512.0, "maxX": -43292.0, "minZ": 30414.0, "maxZ": 30634.0
    },
    "waldkappel_schemmern_kirche": {
        "minX": 29107.0, "maxX": 29327.0, "minZ": 15243.0, "maxZ": 15463.0
    },
    "frankenberg_haubern_kirche": {
        "minX": -35358.0, "maxX": -35138.0, "minZ": 22304.0, "maxZ": 22524.0
    },
    "lichtenfels_fuerstenberg_michaeliskirche": {
        "minX": -39933.0, "maxX": -39713.0, "minZ": 9353.0, "maxZ": 9573.0
    },
}

# Material indices
M_CREAM       = 0
M_WHITE       = 1
M_LIMESTONE   = 2
M_REDSAND     = 3
M_QUARRY_GREY = 4
M_QUARRY_BUF  = 5
M_QUARRY_RED  = 6
M_FW_DARK     = 7
M_FW_RED      = 8
M_RSLATE      = 9
M_RCHARCOAL   = 10
M_RCLAY       = 11
M_RBROWN      = 12
M_GLASS       = 13
M_STAINED     = 14
M_DARK        = 15
M_TIMBER      = 16
M_BRONZE      = 17
M_GOLD        = 18
M_CONC        = 19
M_ATLAS       = 20

SIGN_UVS = {
    "roda":             (0.0, 0.5, 0.75, 1.0),
    "schemmern":        (0.5, 1.0, 0.75, 1.0),
    "haubern":          (0.0, 0.5, 0.50, 0.75),
    "fuerstenberg":     (0.5, 1.0, 0.50, 0.75),
    "clock_gold":       (0.0, 0.25, 0.0, 0.25),
    "fuerstenberg_mem": (0.25, 0.50, 0.0, 0.25),
}

_TGRIDS = None


def _load_tgrids():
    global _TGRIDS
    if _TGRIDS is None:
        with open(TGRID_JSON, "r") as f:
            _TGRIDS = json.load(f)
    return _TGRIDS


def terrain_h(wx, wz, zone):
    g = _load_tgrids()[zone]
    fx = (wx - g["x0"]) / g["step"]
    fz = (wz - g["z0"]) / g["step"]
    nx, nz = g["nx"], g["nz"]
    ix = max(0, min(nx - 2, int(math.floor(fx))))
    iz = max(0, min(nz - 2, int(math.floor(fz))))
    tx = max(0.0, min(1.0, fx - ix))
    tz = max(0.0, min(1.0, fz - iz))
    h = g["heights"]
    h00 = h[iz][ix]
    h10 = h[iz][ix + 1]
    h01 = h[iz + 1][ix]
    h11 = h[iz + 1][ix + 1]
    return (h00 * (1 - tx) + h10 * tx) * (1 - tz) + (h01 * (1 - tx) + h11 * tx) * tz


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def _img_mat(name, jpg, rough=0.82, metal=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(os.path.join(TEX_DIR, jpg), check_existing=True)
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    return m


def _col_mat(name, rgba, rough=0.6, metal=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    return m


def make_w105_materials():
    return [
        _img_mat("W105_PlasterCream",   "plaster_cream.jpg",   0.86),
        _img_mat("W105_PlasterWhite",   "plaster_white.jpg",   0.82),
        _img_mat("W105_LimestonePale",  "limestone_pale.jpg",  0.86),
        _img_mat("W105_RedSandstone",   "red_sandstone.jpg",   0.86),
        _img_mat("W105_QuarryGrey",     "quarry_grey.jpg",     0.91),
        _img_mat("W105_QuarryBuff",     "quarry_buff.jpg",     0.90),
        _img_mat("W105_QuarryRed",      "quarry_red.jpg",      0.90),
        _img_mat("W105_FachwerkDark",   "fachwerk_dark.jpg",   0.85),
        _img_mat("W105_FachwerkRed",    "fachwerk_red.jpg",    0.84),
        _img_mat("W105_RoofSlate",      "roof_slate.jpg",      0.72),
        _img_mat("W105_RoofCharcoal",   "roof_charcoal.jpg",   0.74),
        _img_mat("W105_RoofClay",       "roof_clay.jpg",       0.78),
        _img_mat("W105_RoofRedBrown",   "roof_redbrown.jpg",   0.79),
        _col_mat("W105_Glass",  (0.14, 0.21, 0.30, 1.0), 0.14, 0.12),
        _img_mat("W105_Stained",        "stained_glass.jpg",   0.18, 0.10),
        _col_mat("W105_Dark",   (0.14, 0.16, 0.19, 1.0), 0.48, 0.45),
        _col_mat("W105_Timber", (0.29, 0.19, 0.12, 1.0), 0.82, 0.0),
        _col_mat("W105_Bronze", (0.48, 0.36, 0.20, 1.0), 0.36, 0.78),
        _col_mat("W105_Gold",   (0.84, 0.66, 0.22, 1.0), 0.26, 0.85),
        _col_mat("W105_Conc",   (0.76, 0.75, 0.72, 1.0), 0.84, 0.0),
        _img_mat("W105_Atlas",          "sign_atlas.jpg",      0.62),
    ]


class LocalFrame:
    def __init__(self, ax, az, zone):
        self.ax = ax
        self.az = az
        self.zone = zone
        self.ay = terrain_h(ax, az, zone)

    def pt(self, wx, wz, wy):
        return Vector((wx - self.ax, -(wz - self.az), wy - self.ay))


class LocalRot:
    def __init__(self, fr, cx, cz, deg):
        self.fr = fr
        self.cx = cx
        self.cz = cz
        r = math.radians(deg)
        self.c = math.cos(r)
        self.s = math.sin(r)
        self.eu = Vector((self.c, -self.s, 0.0))
        self.ev = Vector((-self.s, -self.c, 0.0))
        self.ez = Vector((0.0, 0.0, 1.0))

    def wxz(self, u, v):
        return (self.cx + u * self.c - v * self.s, self.cz + u * self.s + v * self.c)

    def pt(self, u, v, wy):
        wx, wz = self.wxz(u, v)
        return self.fr.pt(wx, wz, wy)

    def min_max_h(self, u0, u1, v0, v1):
        hs = []
        for u in (u0, 0.5 * (u0 + u1), u1):
            for v in (v0, 0.5 * (v0 + v1), v1):
                wx, wz = self.wxz(u, v)
                hs.append(terrain_h(wx, wz, self.fr.zone))
        return min(hs), max(hs), sum(hs) / len(hs)

    def box(self, ab, u0, u1, v0, v1, y0, y1, m_wall, m_top=None, uv_scale=4.0):
        if m_top is None:
            m_top = m_wall
        p000 = self.pt(u0, v0, y0); p100 = self.pt(u1, v0, y0)
        p110 = self.pt(u1, v1, y0); p010 = self.pt(u0, v1, y0)
        p001 = self.pt(u0, v0, y1); p101 = self.pt(u1, v0, y1)
        p111 = self.pt(u1, v1, y1); p011 = self.pt(u0, v1, y1)
        lu, lv, lh = max(0.01, abs(u1 - u0)), max(0.01, abs(v1 - v0)), max(0.01, abs(y1 - y0))
        su, sv, sh = lu / uv_scale, lv / uv_scale, lh / uv_scale
        ab.add_quad(p010, p110, p111, p011, [(0, 0), (su, 0), (su, sh), (0, sh)], m_wall)
        ab.add_quad(p100, p000, p001, p101, [(0, 0), (su, 0), (su, sh), (0, sh)], m_wall)
        ab.add_quad(p110, p100, p101, p111, [(0, 0), (sv, 0), (sv, sh), (0, sh)], m_wall)
        ab.add_quad(p000, p010, p011, p001, [(0, 0), (sv, 0), (sv, sh), (0, sh)], m_wall)
        ab.add_quad(p011, p111, p101, p001, [(0, 0), (su, 0), (su, sv), (0, sv)], m_top)


class ArchBuilder:
    def __init__(self):
        self.bm = bmesh.new()
        self.uv = self.bm.loops.layers.uv.new("UVMap")

    def add_quad(self, p0, p1, p2, p3, uvs, mat):
        vs = [self.bm.verts.new(p) for p in (p0, p1, p2, p3)]
        try:
            f = self.bm.faces.new(vs)
        except ValueError:
            return
        f.material_index = mat
        for lp, uv in zip(f.loops, uvs):
            lp[self.uv].uv = uv

    def add_tri(self, p0, p1, p2, uvs, mat):
        vs = [self.bm.verts.new(p) for p in (p0, p1, p2)]
        try:
            f = self.bm.faces.new(vs)
        except ValueError:
            return
        f.material_index = mat
        for lp, uv in zip(f.loops, uvs):
            lp[self.uv].uv = uv

    def add_beam(self, p0, p1, w, h, mat):
        d = p1 - p0
        L = d.length
        if L < 1e-4:
            return
        t = d / L
        up = Vector((0, 0, 1)) if abs(t.z) < 0.92 else Vector((1, 0, 0))
        side = t.cross(up).normalized()
        nrm = side.cross(t).normalized()
        hw, hh = w * 0.5, h * 0.5
        c0 = [p0 - side * hw - nrm * hh, p0 + side * hw - nrm * hh, p0 + side * hw + nrm * hh, p0 - side * hw + nrm * hh]
        c1 = [p1 - side * hw - nrm * hh, p1 + side * hw - nrm * hh, p1 + side * hw + nrm * hh, p1 - side * hw + nrm * hh]
        for i in range(4):
            j = (i + 1) % 4
            self.add_quad(c0[i], c0[j], c1[j], c1[i], [(0, 0), (1, 0), (1, 1), (0, 1)], mat)
        self.add_quad(c0[3], c0[2], c0[1], c0[0], [(0, 0), (1, 0), (1, 1), (0, 1)], mat)
        self.add_quad(c1[0], c1[1], c1[2], c1[3], [(0, 0), (1, 0), (1, 1), (0, 1)], mat)

    def add_textured_cyl(self, p0, p1, r0, r1, segs, mat_side, mat_cap=None):
        d = p1 - p0
        L = d.length
        if L < 1e-4:
            return
        ax = d / L
        ref = Vector((0, 0, 1)) if abs(ax.z) < 0.92 else Vector((1, 0, 0))
        u = ax.cross(ref).normalized()
        v = ax.cross(u).normalized()
        ring0, ring1 = [], []
        for i in range(segs):
            a = 2 * math.pi * i / segs
            ca, sa = math.cos(a), math.sin(a)
            ring0.append(p0 + (u * ca + v * sa) * r0)
            ring1.append(p1 + (u * ca + v * sa) * r1)
        for i in range(segs):
            j = (i + 1) % segs
            self.add_quad(ring0[i], ring0[j], ring1[j], ring1[i],
                          [(i / segs, 0), ((i + 1) / segs, 0), ((i + 1) / segs, L / 3.0), (i / segs, L / 3.0)], mat_side)
        if mat_cap is not None and r1 > 1e-4:
            for i in range(segs):
                j = (i + 1) % segs
                self.add_tri(p1, ring1[i], ring1[j], [(0.5, 0.5), (1, 0), (1, 1)], mat_cap)

    def add_lathe(self, base_pt, profile, segs, mat, uv_scale=3.0, smooth=False, phase=0.0):
        rings = []
        for rad, dz in profile:
            pts = []
            for i in range(segs):
                a = phase + 2 * math.pi * i / segs
                pts.append(base_pt + Vector((rad * math.cos(a), rad * math.sin(a), dz)))
            rings.append((rad, dz, pts))
        for k in range(len(rings) - 1):
            r0, z0, p0 = rings[k]
            r1, z1, p1 = rings[k + 1]
            v0, v1 = z0 / uv_scale, z1 / uv_scale
            for i in range(segs):
                j = (i + 1) % segs
                u0 = (i / segs) * max(1.0, 2 * math.pi * max(r0, r1) / uv_scale)
                u1 = ((i + 1) / segs) * max(1.0, 2 * math.pi * max(r0, r1) / uv_scale)
                vs = [self.bm.verts.new(p) for p in (p0[i], p0[j], p1[j], p1[i])]
                try:
                    f = self.bm.faces.new(vs)
                    f.material_index = mat
                    f.smooth = smooth
                    for lp, uv in zip(f.loops, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]):
                        lp[self.uv].uv = uv
                except ValueError:
                    pass


def add_sign_plate(ab, center, normal, up, width, height, key, mat_face=M_ATLAS, mat_back=M_DARK, thick=0.08):
    n = normal.normalized()
    u = up.normalized()
    r = u.cross(n).normalized()
    hw, hh = width * 0.5, height * 0.5
    u0, u1, v0, v1 = SIGN_UVS[key]
    fp = [center + n * thick - r * hw - u * hh, center + n * thick + r * hw - u * hh,
          center + n * thick + r * hw + u * hh, center + n * thick - r * hw + u * hh]
    bp = [p - n * thick for p in fp]
    ab.add_quad(fp[0], fp[1], fp[2], fp[3], [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], mat_face)
    ab.add_quad(bp[1], bp[0], bp[3], bp[2], [(0, 0), (1, 0), (1, 1), (0, 1)], mat_back)
    for i in range(4):
        j = (i + 1) % 4
        ab.add_quad(bp[i], bp[j], fp[j], fp[i], [(0, 0), (1, 0), (1, 1), (0, 1)], mat_back)


def add_recessed_window(ab, lr, face, pos, y0, y1, w, wall_coord, m_frame, m_glass, m_sill, depth=0.22, fast=False, m_mullion=None, arched=False):
    if m_mullion is None:
        m_mullion = m_frame
    hw = w * 0.5
    if face == "S":
        c = lr.pt(pos, wall_coord, 0.5 * (y0 + y1)); n = lr.ev; r = lr.eu
    elif face == "N":
        c = lr.pt(pos, wall_coord, 0.5 * (y0 + y1)); n = -lr.ev; r = -lr.eu
    elif face == "E":
        c = lr.pt(wall_coord, pos, 0.5 * (y0 + y1)); n = lr.eu; r = -lr.ev
    else:
        c = lr.pt(wall_coord, pos, 0.5 * (y0 + y1)); n = -lr.eu; r = lr.ev
    u = lr.ez
    hh = 0.5 * (y1 - y0)
    gp = [c + n * 0.03 - r * hw - u * hh, c + n * 0.03 + r * hw - u * hh,
          c + n * 0.03 + r * hw + u * hh, c + n * 0.03 - r * hw + u * hh]
    ab.add_quad(gp[0], gp[1], gp[2], gp[3], [(0, 0), (1, 0), (1, 1), (0, 1)], m_glass)
    fw = 0.11 if not fast else 0.09
    out = n * (0.04 + depth * 0.35)
    ab.add_beam(gp[0] + out, gp[3] + out, fw, depth * 0.55, m_frame)
    ab.add_beam(gp[1] + out, gp[2] + out, fw, depth * 0.55, m_frame)
    if arched:
        segs = 6
        arch_c = c + u * (hh - hw * 0.15)
        for k in range(segs):
            a0 = math.pi * k / segs
            a1 = math.pi * (k + 1) / segs
            p0 = arch_c + r * (hw * math.cos(a0)) + u * (hw * 0.58 * math.sin(a0))
            p1 = arch_c + r * (hw * math.cos(a1)) + u * (hw * 0.58 * math.sin(a1))
            ab.add_tri(arch_c + n * 0.03, p0 + n * 0.03, p1 + n * 0.03, [(0.5, 0.5), (1, 0), (1, 1)], m_glass)
            ab.add_beam(p0 + out, p1 + out, fw * 1.20, depth * 0.62, m_frame)
    else:
        ab.add_beam(gp[3] + out, gp[2] + out, fw, depth * 0.55, m_frame)
    ab.add_beam(gp[0] - r * 0.08 + n * (0.06 + depth * 0.42), gp[1] + r * 0.08 + n * (0.06 + depth * 0.42), 0.13, depth * 0.72, m_sill)
    if not fast:
        ab.add_beam(c + n * 0.055 - u * hh, c + n * 0.055 + u * hh, 0.052, 0.06, m_mullion)
        ab.add_beam(c + n * 0.055 - r * hw, c + n * 0.055 + r * hw, 0.052, 0.06, m_mullion)
        if hh > 0.85:
            for frac in (-0.50, 0.50):
                ab.add_beam(c + n * 0.055 - r * hw + u * (hh * frac), c + n * 0.055 + r * hw + u * (hh * frac), 0.046, 0.055, m_mullion)


def add_gothic_tracery_window(ab, lr, face, pos, y0, y1, w, wall_coord, m_frame, m_glass=M_GLASS, m_mullion=None, depth=0.26, with_oculus=True):
    """3D Pointed-arch Gothic lancet window with central stone mullion & top tracery oculus."""
    if m_mullion is None:
        m_mullion = m_frame
    hw = w * 0.5
    if face == "S":
        c = lr.pt(pos, wall_coord, 0.5 * (y0 + y1)); n = lr.ev; r = lr.eu
    elif face == "N":
        c = lr.pt(pos, wall_coord, 0.5 * (y0 + y1)); n = -lr.ev; r = -lr.eu
    elif face == "E":
        c = lr.pt(wall_coord, pos, 0.5 * (y0 + y1)); n = lr.eu; r = -lr.ev
    else:
        c = lr.pt(wall_coord, pos, 0.5 * (y0 + y1)); n = -lr.eu; r = lr.ev
    u = lr.ez
    h_tot = y1 - y0
    h_arch = min(w * 0.78, h_tot * 0.34)
    y_spr = y1 - h_arch
    c_bot = c - u * (h_tot * 0.5)
    c_spr = c_bot + u * (y_spr - y0)
    c_top = c_bot + u * h_tot

    # Lower rectangular glass
    gp = [c_bot + n * 0.03 - r * hw, c_bot + n * 0.03 + r * hw,
          c_spr + n * 0.03 + r * hw, c_spr + n * 0.03 - r * hw]
    ab.add_quad(gp[0], gp[1], gp[2], gp[3], [(0, 0), (1, 0), (1, 1), (0, 1)], m_glass)

    # Pointed arch glass & molded stone voussoirs
    out = n * (0.06 + depth * 0.36)
    ab.add_beam(gp[0] + out, gp[3] + out, 0.16, depth * 0.65, m_frame)
    ab.add_beam(gp[1] + out, gp[2] + out, 0.16, depth * 0.65, m_frame)
    ab.add_beam(gp[0] - r * 0.10 + n * (0.08 + depth * 0.48), gp[1] + r * 0.10 + n * (0.08 + depth * 0.48), 0.18, depth * 0.80, m_frame)

    segs = 5
    pts_l, pts_r = [], []
    for k in range(segs + 1):
        t = k / segs
        # Quadratic bezier from spring point to pointed apex
        xl = -hw * ((1 - t) ** 1.35)
        xr = +hw * ((1 - t) ** 1.35)
        z_off = h_arch * math.sin(t * math.pi * 0.5)
        pts_l.append(c_spr + r * xl + u * z_off)
        pts_r.append(c_spr + r * xr + u * z_off)
    for k in range(segs):
        ab.add_tri(c_spr + n * 0.03, pts_l[k] + n * 0.03, pts_l[k + 1] + n * 0.03, [(0.5, 0), (0, 1), (0.5, 1)], m_glass)
        ab.add_tri(c_spr + n * 0.03, pts_r[k + 1] + n * 0.03, pts_r[k] + n * 0.03, [(0.5, 0), (0.5, 1), (1, 1)], m_glass)
        ab.add_beam(pts_l[k] + out, pts_l[k + 1] + out, 0.17, depth * 0.68, m_frame)
        ab.add_beam(pts_r[k] + out, pts_r[k + 1] + out, 0.17, depth * 0.68, m_frame)

    # Central stone mullion + twin sub-arches + tracery oculus
    m_out = n * (0.08 + depth * 0.18)
    ab.add_beam(c_bot + m_out, c_spr + u * (h_arch * 0.35) + m_out, 0.09, 0.12, m_mullion)
    for sgn in (-1, 1):
        ab.add_beam(c_spr + m_out, c_spr + r * (sgn * hw * 0.5) + u * (h_arch * 0.38) + m_out, 0.07, 0.09, m_mullion)
        ab.add_beam(c_spr + r * (sgn * hw * 0.5) + u * (h_arch * 0.38) + m_out, c_spr + r * (sgn * hw) + m_out, 0.07, 0.09, m_mullion)
    if with_oculus:
        oc_c = c_spr + u * (h_arch * 0.60) + m_out
        oc_r = min(hw * 0.34, h_arch * 0.24)
        for k in range(8):
            a0 = 2 * math.pi * k / 8
            a1 = 2 * math.pi * (k + 1) / 8
            ab.add_beam(oc_c + r * (oc_r * math.cos(a0)) + u * (oc_r * math.sin(a0)),
                        oc_c + r * (oc_r * math.cos(a1)) + u * (oc_r * math.sin(a1)), 0.065, 0.09, m_mullion)
    # Horizontal glazing bars
    for frac in (0.33, 0.66):
        yp = c_bot + u * ((y_spr - y0) * frac) + n * 0.065
        ab.add_beam(yp - r * hw, yp + r * hw, 0.045, 0.055, M_DARK)


def add_gabled_roof(ab, lr, hu, hv, y_eave, h_ridge, m_roof, m_gable, overhang=0.45, uc=0.0, vc=0.0):
    ou, ov = hu + overhang, hv + overhang
    p_sw = lr.pt(uc - ou, vc + ov, y_eave - 0.18)
    p_se = lr.pt(uc + ou, vc + ov, y_eave - 0.18)
    p_ne = lr.pt(uc + ou, vc - ov, y_eave - 0.18)
    p_nw = lr.pt(uc - ou, vc - ov, y_eave - 0.18)
    r_w  = lr.pt(uc - ou, vc, y_eave + h_ridge)
    r_e  = lr.pt(uc + ou, vc, y_eave + h_ridge)
    su = (2 * ou) / 4.2
    sl = math.hypot(ov, h_ridge) / 4.2
    ab.add_quad(p_sw, p_se, r_e, r_w, [(0, 0), (su, 0), (su, sl), (0, sl)], m_roof)
    ab.add_quad(p_ne, p_nw, r_w, r_e, [(0, 0), (su, 0), (su, sl), (0, sl)], m_roof)
    gw = (2 * hv) / 4.0
    gh = h_ridge / 4.0
    ab.add_tri(lr.pt(uc - hu, vc - hv, y_eave), lr.pt(uc - hu, vc + hv, y_eave), lr.pt(uc - hu, vc, y_eave + h_ridge),
               [(0, 0), (gw, 0), (gw * 0.5, gh)], m_gable)
    ab.add_tri(lr.pt(uc + hu, vc + hv, y_eave), lr.pt(uc + hu, vc - hv, y_eave), lr.pt(uc + hu, vc, y_eave + h_ridge),
               [(0, 0), (gw, 0), (gw * 0.5, gh)], m_gable)


def add_hipped_roof(ab, lr, hu, hv, y_eave, h_ridge, m_roof, hip_in=2.2, overhang=0.45, uc=0.0, vc=0.0):
    ou, ov = hu + overhang, hv + overhang
    hi = min(hip_in, hu * 0.72)
    p_sw = lr.pt(uc - ou, vc + ov, y_eave - 0.18)
    p_se = lr.pt(uc + ou, vc + ov, y_eave - 0.18)
    p_ne = lr.pt(uc + ou, vc - ov, y_eave - 0.18)
    p_nw = lr.pt(uc - ou, vc - ov, y_eave - 0.18)
    r_w  = lr.pt(uc - hu + hi, vc, y_eave + h_ridge)
    r_e  = lr.pt(uc + hu - hi, vc, y_eave + h_ridge)
    su, sl = (2 * ou) / 4.2, math.hypot(ov, h_ridge) / 4.2
    ab.add_quad(p_sw, p_se, r_e, r_w, [(0, 0), (su, 0), (su, sl), (0, sl)], m_roof)
    ab.add_quad(p_ne, p_nw, r_w, r_e, [(0, 0), (su, 0), (su, sl), (0, sl)], m_roof)
    sv = (2 * ov) / 4.2
    ab.add_tri(p_nw, p_sw, r_w, [(0, 0), (sv, 0), (sv * 0.5, sl)], m_roof)
    ab.add_tri(p_se, p_ne, r_e, [(0, 0), (sv, 0), (sv * 0.5, sl)], m_roof)


def add_village_house(ab, fr, o, rng, max_floors=3, skirt=7.5, waldeck_slate=False):
    lu, lv, deg = o["lu"], o["lv"], o["deg"]
    if lv > lu:
        lu, lv = lv, lu
        deg += 90.0
    hu = max(2.8, min(14.0, lu * 0.48))
    hv = max(2.5, min(9.5, lv * 0.48))
    lr = LocalRot(fr, o["cx"], o["cz"], deg)
    y_min, _, y_avg = lr.min_max_h(-hu, hu, -hv, hv)
    floors = max(1, min(max_floors, int(round((o["h_med"] - 2.2) / 3.0))))
    h_wall = max(3.6, min(9.8, 1.4 + floors * 2.8))
    h_ridge = max(2.5, min(5.8, hv * 0.86))

    if waldeck_slate:
        m_wall = rng.choice([M_FW_DARK, M_FW_DARK, M_RSLATE, M_CREAM, M_WHITE])
        m_base = rng.choice([M_QUARRY_GREY, M_QUARRY_BUF, M_REDSAND])
        m_roof = rng.choice([M_RCLAY, M_RCHARCOAL, M_RSLATE, M_RBROWN])
    else:
        m_wall = rng.choice([M_FW_DARK, M_FW_DARK, M_FW_RED, M_CREAM, M_WHITE])
        m_base = rng.choice([M_REDSAND, M_QUARRY_BUF, M_QUARRY_GREY])
        m_roof = rng.choice([M_RCLAY, M_RCLAY, M_RBROWN, M_RSLATE])

    if m_wall in (M_FW_DARK, M_FW_RED) and floors >= 2:
        y_mid = y_avg + 2.75
        lr.box(ab, -hu, hu, -hv, hv, y_min - skirt, y_mid, m_base, M_CONC, 3.8)
        lr.box(ab, -hu - 0.14, hu + 0.14, -hv - 0.14, hv + 0.14, y_mid - 0.05, y_avg + h_wall, m_wall, m_roof, 4.0)
        whu, whv = hu + 0.14, hv + 0.14
    else:
        lr.box(ab, -hu, hu, -hv, hv, y_min - skirt, y_avg + 1.0, m_base, M_CONC, 3.8)
        lr.box(ab, -hu, hu, -hv, hv, y_avg + 0.95, y_avg + h_wall, m_wall, m_roof, 4.0)
        whu, whv = hu, hv

    if rng.random() < 0.80:
        add_gabled_roof(ab, lr, whu, whv, y_avg + h_wall, h_ridge, m_roof, m_wall, 0.38)
    else:
        add_hipped_roof(ab, lr, whu, whv, y_avg + h_wall, h_ridge * 0.92, m_roof, min(2.0, whu * 0.45), 0.38)

    nu = max(1, min(3, int((2 * whu) // 4.5)))
    nv = max(1, min(2, int((2 * whv) // 4.8)))
    for fl in range(floors):
        wy0 = y_avg + 1.2 + fl * 2.75
        if wy0 + 1.35 > y_avg + h_wall - 0.25:
            break
        for i in range(nu):
            pu = -whu + (i + 0.5) * (2 * whu / nu)
            add_recessed_window(ab, lr, "S", pu, wy0, wy0 + 1.32, 1.08, whv, M_WHITE, M_GLASS, M_DARK, 0.14, fast=True)
            add_recessed_window(ab, lr, "N", pu, wy0, wy0 + 1.32, 1.08, -whv, M_WHITE, M_GLASS, M_DARK, 0.14, fast=True)
        for j in range(nv):
            pv = -whv + (j + 0.5) * (2 * whv / nv)
            add_recessed_window(ab, lr, "E", pv, wy0, wy0 + 1.32, 1.04, whu, M_WHITE, M_GLASS, M_DARK, 0.14, fast=True)
            add_recessed_window(ab, lr, "W", pv, wy0, wy0 + 1.32, 1.04, -whu, M_WHITE, M_GLASS, M_DARK, 0.14, fast=True)


def export_w105_glb(ab, mats, obj_name, glb_stem, jpeg_q=76):
    mesh = bpy.data.meshes.new(obj_name)
    ab.bm.to_mesh(mesh)
    ab.bm.free()
    for m in mats:
        mesh.materials.append(m)
    obj = bpy.data.objects.new(obj_name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    tris = sum(len(p.vertices) - 2 for p in mesh.polygons)

    blend_path = os.path.join(W105_DIR, f"{glb_stem}.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)

    glb_path = os.path.join(GLB_DIR, f"{glb_stem}.glb")
    bpy.ops.export_scene.gltf(
        filepath=glb_path,
        export_format="GLB",
        export_image_format="JPEG",
        export_image_quality=jpeg_q,
        export_draco_mesh_compression_enable=False,
        export_normals=True,
        export_texcoords=True,
        export_materials="EXPORT",
    )
    kb = os.path.getsize(glb_path) / 1024.0
    print(f"[EXPORT] {glb_stem:44s}: {tris:6d} tris | {len(mats)} mats | {kb:7.1f} KB -> {glb_path}")
    return tris, kb
