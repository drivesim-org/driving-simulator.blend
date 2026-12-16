#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Shared Blender architectural geometry helpers, materials & glTF exporter for Wave 38:
  - neukirchen_knuell_marktplatz
  - malsfeld_brauerei_fulda
  - kassel_harleshausen_west_jungfernkopf

Zero baked stick-trees, zero static vehicles/trains, baseline JPEG/PNG only, 0 Cyrillic.
"""

import os
import json
import math
import bpy
import bmesh
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
TEX_DIR = os.path.join(SCRIPT_DIR, "textures")
TERRAIN_JSON = os.path.join(SCRIPT_DIR, "wave38_terrain_grids.json")
OBBS_JSON = os.path.join(SCRIPT_DIR, "wave38_obbs.json")
ROADS_RAILS_JSON = os.path.join(SCRIPT_DIR, "wave38_roads_rails.json")
GAME_LANDMARKS = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"

ANCHORS = {
    "neukirchen_knuell_marktplatz":         (-3892.0, 42685.0),
    "malsfeld_brauerei_fulda":              ( 9915.0, 17810.0),
    "kassel_harleshausen_west_jungfernkopf":( 2520.0, -9275.0),
}

MASKS = {
    "neukirchen_knuell_marktplatz":         {"minX": -3985.0, "maxX": -3800.0, "minZ": 42595.0, "maxZ": 42760.0},
    "malsfeld_brauerei_fulda":              {"minX":  9780.0, "maxX": 10065.0, "minZ": 17675.0, "maxZ": 17925.0},
    "kassel_harleshausen_west_jungfernkopf":{"minX":  2400.0, "maxX":  2640.0, "minZ": -9360.0, "maxZ": -9180.0},
}

M_CREAM    = 0
M_OCHRE    = 1
M_BUFF_ST  = 2
M_RUBBLE   = 3
M_RED_ST   = 4
M_BRICK    = 5
M_FW_CRIM  = 6
M_FW_DARK  = 7
M_SHINGLE  = 8
M_RSLATE   = 9
M_RTILE    = 10
M_SOLAR    = 11
M_CLAD     = 12
M_COBBLE   = 13
M_CONC     = 14
M_GLASS    = 15
M_DARK     = 16
M_GOLD     = 17
M_COPPER   = 18
M_WATER    = 19
M_AWN_RED  = 20
M_ATLAS    = 21

SIGN_UVS = {
    "neukirchen_rathaus":   (  8/1024, 1 - 120/1024, 1016/1024, 1 -   8/1024),
    "neukirchen_maerchen":  (  8/1024, 1 - 248/1024, 1016/1024, 1 - 136/1024),
    "malsfeld_brauerei":    (  8/1024, 1 - 376/1024, 1016/1024, 1 - 264/1024),
    "malsfeld_rathaus":     (  8/1024, 1 - 504/1024, 1016/1024, 1 - 392/1024),
    "harleshausen_b251":    (  8/1024, 1 - 632/1024, 1016/1024, 1 - 520/1024),
    "harleshausen_schule":  (  8/1024, 1 - 760/1024,  504/1024, 1 - 648/1024),
    "nvv_bus_harleshausen": (520/1024, 1 - 760/1024, 1016/1024, 1 - 648/1024),
    "shop_baeckerei":       (520/1024, 1 - 892/1024, 1016/1024, 1 - 784/1024),
    "shop_apotheke":        (520/1024, 1 - 1008/1024, 1016/1024, 1 - 902/1024),
    "clock_gold":           ( 16/1024, 1 - 1008/1024,  240/1024, 1 - 784/1024),
    "clock_blue":           (272/1024, 1 - 1008/1024,  496/1024, 1 - 784/1024),
}


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def _img_mat(name, img_file, rough=0.82, metal=0.0, spec=0.35):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(os.path.join(TEX_DIR, img_file), check_existing=True)
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    return mat


def _solid_mat(name, rgba, rough=0.55, metal=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    return mat


def make_w38_materials():
    return [
        _img_mat("W38_Cream",      "w38_cream_white.jpg",    0.84),
        _img_mat("W38_Ochre",      "w38_ochre.jpg",          0.84),
        _img_mat("W38_BuffStone",  "w38_buff_sandstone.jpg", 0.86),
        _img_mat("W38_Rubble",     "w38_quarry_rubble.jpg",  0.90),
        _img_mat("W38_RedStone",   "w38_red_sandstone.jpg",  0.88),
        _img_mat("W38_RedBrick",   "w38_red_brick.jpg",      0.86),
        _img_mat("W38_FwCrimson",  "w38_fw_crimson.jpg",     0.84),
        _img_mat("W38_FwDark",     "w38_fw_dark.jpg",        0.84),
        _img_mat("W38_Shingle",    "w38_wood_shingle.jpg",   0.85),
        _img_mat("W38_RoofSlate",  "w38_roof_slate.jpg",     0.72),
        _img_mat("W38_RoofTile",   "w38_roof_tile.jpg",      0.78),
        _img_mat("W38_Solar",      "w38_solar_panel.jpg",    0.26, metal=0.25, spec=0.72),
        _img_mat("W38_MetalClad",  "w38_metal_cladding.jpg", 0.48, metal=0.35),
        _img_mat("W38_Cobble",     "w38_cobble.jpg",         0.88),
        _img_mat("W38_Concrete",   "w38_concrete.jpg",       0.86),
        _solid_mat("W38_Glass",    (0.14, 0.24, 0.34, 1.0),  0.12, metal=0.22),
        _solid_mat("W38_DarkMetal",(0.14, 0.15, 0.17, 1.0),  0.45, metal=0.55),
        _solid_mat("W38_Gold",     (0.86, 0.68, 0.22, 1.0),  0.28, metal=0.85),
        _solid_mat("W38_Copper",   (0.24, 0.54, 0.44, 1.0),  0.46, metal=0.45),
        _solid_mat("W38_Water",    (0.18, 0.42, 0.54, 1.0),  0.12, metal=0.10),
        _solid_mat("W38_Awning",   (0.72, 0.16, 0.16, 1.0),  0.76),
        _img_mat("W38_SignAtlas",  "w38_sign_atlas.png",     0.50),
    ]


class ArchBuilder:
    def __init__(self):
        self.bm = bmesh.new()
        self.uv = self.bm.loops.layers.uv.new("UVMap")

    def add_poly(self, pts, uvs, mat_idx, smooth=False):
        verts = [self.bm.verts.new(p) for p in pts]
        try:
            f = self.bm.faces.new(verts)
        except ValueError:
            return None
        f.material_index = mat_idx
        f.smooth = smooth
        for loop, uv_p in zip(f.loops, uvs):
            loop[self.uv].uv = uv_p
        return f

    def add_quad(self, p0, p1, p2, p3, uvs, mat_idx, smooth=False):
        return self.add_poly([p0, p1, p2, p3], uvs, mat_idx, smooth=smooth)

    def add_tri(self, p0, p1, p2, uvs, mat_idx, smooth=False):
        return self.add_poly([p0, p1, p2], uvs, mat_idx, smooth=smooth)

    def add_beam(self, p0, p1, w, h, mat_idx):
        d = p1 - p0
        L = d.length
        if L < 1e-4:
            return
        dn = d / L
        up = Vector((0, 0, 1)) if abs(dn.z) < 0.95 else Vector((1, 0, 0))
        side = dn.cross(up).normalized()
        up2 = side.cross(dn).normalized()
        hw, hh = w * 0.5, h * 0.5
        a = [p0 - side * hw - up2 * hh, p0 + side * hw - up2 * hh, p0 + side * hw + up2 * hh, p0 - side * hw + up2 * hh]
        b = [p1 - side * hw - up2 * hh, p1 + side * hw - up2 * hh, p1 + side * hw + up2 * hh, p1 - side * hw + up2 * hh]
        uvs = [(0, 0), (L * 0.35, 0), (L * 0.35, 1), (0, 1)]
        for i in range(4):
            j = (i + 1) % 4
            self.add_quad(a[i], b[i], b[j], a[j], uvs, mat_idx)
        self.add_quad(a[3], a[2], a[1], a[0], [(0, 0), (1, 0), (1, 1), (0, 1)], mat_idx)
        self.add_quad(b[0], b[1], b[2], b[3], [(0, 0), (1, 0), (1, 1), (0, 1)], mat_idx)

    def add_cyl(self, p0, p1, r0, r1, segs, mat_idx, smooth=True):
        self.add_textured_cyl(p0, p1, r0, r1, segs, mat_idx, mat_idx, uv_scale=3.0, smooth=smooth)

    def add_textured_cyl(self, p0, p1, r0, r1, segs, mat_side, mat_cap=None, uv_scale=4.0, smooth=True, cap_top=True, cap_bot=False):
        d = p1 - p0
        L = d.length
        if L < 1e-4:
            return
        dn = d / L
        up = Vector((1, 0, 0)) if abs(dn.z) > 0.95 else Vector((0, 0, 1))
        e1 = dn.cross(up).normalized()
        e2 = dn.cross(e1).normalized()
        ring0, ring1 = [], []
        for i in range(segs):
            ang = 2.0 * math.pi * i / segs
            off = e1 * math.cos(ang) + e2 * math.sin(ang)
            ring0.append(p0 + off * r0)
            ring1.append(p1 + off * r1)
        circ = max(1.0, 2.0 * math.pi * max(r0, r1, 0.25))
        u_tot = max(1.0, round(circ / uv_scale))
        v_tot = max(0.25, L / uv_scale)
        for i in range(segs):
            j = (i + 1) % segs
            ua, ub = (i / segs) * u_tot, ((i + 1) / segs) * u_tot
            if r1 < 0.05:
                self.add_tri(ring0[i], ring0[j], p1, [(ua, 0.0), (ub, 0.0), (0.5 * (ua + ub), v_tot)], mat_side, smooth=smooth)
            else:
                self.add_quad(ring0[i], ring0[j], ring1[j], ring1[i], [(ua, 0.0), (ub, 0.0), (ub, v_tot), (ua, v_tot)], mat_side, smooth=smooth)
        if mat_cap is None:
            mat_cap = mat_side
        if cap_top and r1 >= 0.05:
            uvs_t = [(0.5 + math.cos(2.0 * math.pi * i / segs) * r1 / uv_scale,
                      0.5 + math.sin(2.0 * math.pi * i / segs) * r1 / uv_scale) for i in range(segs)]
            self.add_poly(ring1, uvs_t, mat_cap, smooth=False)
        if cap_bot and r0 >= 0.05:
            uvs_b = [(0.5 + math.cos(2.0 * math.pi * i / segs) * r0 / uv_scale,
                      0.5 + math.sin(2.0 * math.pi * i / segs) * r0 / uv_scale) for i in range(segs)]
            self.add_poly(list(reversed(ring0)), list(reversed(uvs_b)), mat_cap, smooth=False)

    def add_lathe(self, base_pt, profile_rz, segs, mat_side, uv_scale=3.0, smooth=True):
        rings = []
        for r, dz in profile_rz:
            ring = [base_pt + Vector((math.cos(2.0 * math.pi * i / segs) * r,
                                      math.sin(2.0 * math.pi * i / segs) * r, dz)) for i in range(segs)]
            rings.append((r, dz, ring))
        for k in range(len(rings) - 1):
            r0, z0, ring0 = rings[k]
            r1, z1, ring1 = rings[k + 1]
            v0, v1 = z0 / uv_scale, z1 / uv_scale
            u_tot = max(1.0, 2.0 * math.pi * max(r0, r1, 0.3) / uv_scale)
            for i in range(segs):
                j = (i + 1) % segs
                ua, ub = (i / segs) * u_tot, ((i + 1) / segs) * u_tot
                if r1 < 0.05:
                    self.add_tri(ring0[i], ring0[j], base_pt + Vector((0, 0, z1)), [(ua, v0), (ub, v0), (0.5 * (ua + ub), v1)], mat_side, smooth=smooth)
                elif r0 < 0.05:
                    self.add_tri(base_pt + Vector((0, 0, z0)), ring1[j], ring1[i], [(0.5 * (ua + ub), v0), (ub, v1), (ua, v1)], mat_side, smooth=smooth)
                else:
                    self.add_quad(ring0[i], ring0[j], ring1[j], ring1[i], [(ua, v0), (ub, v0), (ub, v1), (ua, v1)], mat_side, smooth=smooth)


with open(TERRAIN_JSON, "r") as _tf:
    _TGRIDS = json.load(_tf)


def terrain_h(wx, wz, zone):
    tg = _TGRIDS[zone]
    fx = (wx - tg["x0"]) / tg["step"]
    fz = (wz - tg["z0"]) / tg["step"]
    nx, nz = tg["nx"], tg["nz"]
    ix = max(0, min(nx - 2, int(math.floor(fx))))
    iz = max(0, min(nz - 2, int(math.floor(fz))))
    tx = max(0.0, min(1.0, fx - ix))
    tz = max(0.0, min(1.0, fz - iz))
    H = tg["heights"]
    return ((H[iz][ix] * (1.0 - tx) + H[iz][ix + 1] * tx) * (1.0 - tz)
            + (H[iz + 1][ix] * (1.0 - tx) + H[iz + 1][ix + 1] * tx) * tz)


class LocalFrame:
    def __init__(self, anchor_x, anchor_z, zone):
        self.ax = anchor_x
        self.az = anchor_z
        self.zone = zone
        self.ay = terrain_h(anchor_x, anchor_z, zone)

    def pt(self, wx, wz, wy):
        return Vector((wx - self.ax, -(wz - self.az), wy - self.ay))

    def terrain_pt(self, wx, wz, extra_y=0.0):
        return self.pt(wx, wz, terrain_h(wx, wz, self.zone) + extra_y)


class LocalRot:
    def __init__(self, fr, cx, cz, deg=0.0):
        self.fr = fr
        self.cx = cx
        self.cz = cz
        rad = math.radians(deg)
        self.ux, self.uz = math.cos(rad), math.sin(rad)
        self.vx, self.vz = -math.sin(rad), math.cos(rad)
        self.eu = Vector((self.ux, -self.uz, 0.0)).normalized()
        self.ev = Vector((self.vx, -self.vz, 0.0)).normalized()
        self.ez = Vector((0.0, 0.0, 1.0))

    def wxz(self, u, v):
        return (self.cx + u * self.ux + v * self.vx,
                self.cz + u * self.uz + v * self.vz)

    def pt(self, u, v, wy):
        wx, wz = self.wxz(u, v)
        return self.fr.pt(wx, wz, wy)

    def min_max_h(self, u0, u1, v0, v1):
        hs = [terrain_h(*self.wxz(u, v), self.fr.zone)
              for u in (u0, 0.5 * (u0 + u1), u1)
              for v in (v0, 0.5 * (v0 + v1), v1)]
        return min(hs), max(hs), sum(hs) / len(hs)

    def box(self, ab, u0, u1, v0, v1, y0, y1, mat_wall, mat_top=None, uv_scale=4.0, skip_bot=True):
        if mat_top is None:
            mat_top = mat_wall
        p000 = self.pt(u0, v0, y0); p100 = self.pt(u1, v0, y0)
        p110 = self.pt(u1, v1, y0); p010 = self.pt(u0, v1, y0)
        p001 = self.pt(u0, v0, y1); p101 = self.pt(u1, v0, y1)
        p111 = self.pt(u1, v1, y1); p011 = self.pt(u0, v1, y1)
        du, dv, dy = abs(u1 - u0) / uv_scale, abs(v1 - v0) / uv_scale, abs(y1 - y0) / uv_scale
        ab.add_quad(p000, p100, p101, p001, [(0, 0), (du, 0), (du, dy), (0, dy)], mat_wall)
        ab.add_quad(p110, p010, p011, p111, [(0, 0), (du, 0), (du, dy), (0, dy)], mat_wall)
        ab.add_quad(p100, p110, p111, p101, [(0, 0), (dv, 0), (dv, dy), (0, dy)], mat_wall)
        ab.add_quad(p010, p000, p001, p011, [(0, 0), (dv, 0), (dv, dy), (0, dy)], mat_wall)
        ab.add_quad(p001, p101, p111, p011, [(0, 0), (du, 0), (du, dv), (0, dv)], mat_top)
        if not skip_bot:
            ab.add_quad(p010, p110, p100, p000, [(0, 0), (du, 0), (du, dv), (0, dv)], mat_top)


def add_recessed_window(ab, lr, face, pos, y0, y1, w, wall_coord, mat_frame, mat_glass, mat_sill, depth=0.22, fast=True):
    hw = w * 0.5
    if face == "N":
        c0 = lr.pt(pos - hw, wall_coord, y0); eu, en = lr.eu, -lr.ev
    elif face == "S":
        c0 = lr.pt(pos + hw, wall_coord, y0); eu, en = -lr.eu, lr.ev
    elif face == "E":
        c0 = lr.pt(wall_coord, pos - hw, y0); eu, en = lr.ev, lr.eu
    else:
        c0 = lr.pt(wall_coord, pos + hw, y0); eu, en = -lr.ev, -lr.eu
    ez = lr.ez; h = y1 - y0
    p00 = c0 + en * depth; p10 = p00 + eu * w; p11 = p10 + ez * h; p01 = p00 + ez * h
    q00 = c0 + en * 0.03;  q10 = q00 + eu * w; q11 = q10 + ez * h; q01 = q00 + ez * h
    ab.add_quad(q00, q10, q11, q01, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_glass)
    ab.add_quad(p00, q00, q01, p01, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_frame)
    ab.add_quad(q10, p10, p11, q11, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_frame)
    ab.add_quad(p01, q01, q11, p11, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_frame)
    ab.add_quad(q00, q10, p10, p00, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_sill)
    bw = 0.09
    ab.add_quad(p00 - eu * bw, p10 + eu * bw, p10 + eu * bw + ez * bw, p00 - eu * bw + ez * bw, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_sill)
    ab.add_quad(p01 - eu * bw - ez * bw, p11 + eu * bw - ez * bw, p11 + eu * bw, p01 - eu * bw, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_frame)
    ab.add_quad(p00 - eu * bw, p00, p01, p01 - eu * bw, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_frame)
    ab.add_quad(p10, p10 + eu * bw, p11 + eu * bw, p11, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_frame)
    mc = q00 + eu * (w * 0.5) + en * 0.02
    ab.add_quad(mc - eu * 0.04, mc + eu * 0.04, mc + eu * 0.04 + ez * h, mc - eu * 0.04 + ez * h, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_frame)
    if not fast:
        tc = q00 + ez * (h * 0.55) + en * 0.02
        ab.add_quad(tc, tc + eu * w, tc + eu * w + ez * 0.07, tc + ez * 0.07, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_frame)


def add_sign_plate(ab, center_pt, normal_v, up_v, w, h, sign_key, mat_atlas, mat_back, thick=0.08):
    n = normal_v.normalized()
    u = up_v.cross(n).normalized()
    v = n.cross(u).normalized()
    hw, hh = w * 0.5, h * 0.5
    p00 = center_pt - u * hw - v * hh + n * thick
    p10 = center_pt + u * hw - v * hh + n * thick
    p11 = center_pt + u * hw + v * hh + n * thick
    p01 = center_pt - u * hw + v * hh + n * thick
    b00 = p00 - n * thick; b10 = p10 - n * thick; b11 = p11 - n * thick; b01 = p01 - n * thick
    u0, v0, u1, v1 = SIGN_UVS[sign_key]
    ab.add_quad(p00, p10, p11, p01, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], mat_atlas)
    ab.add_quad(b10, b00, b01, b11, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_back)
    ab.add_quad(b00, b10, p10, p00, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_back)
    ab.add_quad(p01, p11, b11, b01, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_back)
    ab.add_quad(b01, b00, p00, p01, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_back)
    ab.add_quad(p11, p10, b10, b11, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_back)


def add_gabled_roof(ab, lr, hu, hv, y_eave, ridge_h, mat_roof, mat_gable, overhang=0.45, uc=0.0, vc=0.0):
    u0, u1 = uc - hu - overhang, uc + hu + overhang
    v0, v1 = vc - hv - overhang, vc + hv + overhang
    ym = y_eave + ridge_h
    a0 = lr.pt(u0, v0, y_eave); a1 = lr.pt(u1, v0, y_eave)
    b0 = lr.pt(u0, v1, y_eave); b1 = lr.pt(u1, v1, y_eave)
    r0 = lr.pt(u0, vc, ym);     r1 = lr.pt(u1, vc, ym)
    sl = math.hypot(hv + overhang, ridge_h) / 3.5; ul = (u1 - u0) / 3.5
    ab.add_quad(a0, a1, r1, r0, [(0, 0), (ul, 0), (ul, sl), (0, sl)], mat_roof)
    ab.add_quad(b1, b0, r0, r1, [(0, 0), (ul, 0), (ul, sl), (0, sl)], mat_roof)
    gu0, gu1, gv0, gv1 = uc - hu, uc + hu, vc - hv, vc + hv
    ab.add_tri(lr.pt(gu0, gv1, y_eave), lr.pt(gu0, gv0, y_eave), lr.pt(gu0, vc, ym), [(0, 0), (hv * 0.5, 0), (hv * 0.25, ridge_h * 0.25)], mat_gable)
    ab.add_tri(lr.pt(gu1, gv0, y_eave), lr.pt(gu1, gv1, y_eave), lr.pt(gu1, vc, ym), [(0, 0), (hv * 0.5, 0), (hv * 0.25, ridge_h * 0.25)], mat_gable)


def add_hipped_roof(ab, lr, hu, hv, y_eave, ridge_h, mat_roof, hip_inset=2.2, overhang=0.45, uc=0.0, vc=0.0):
    u0, u1 = uc - hu - overhang, uc + hu + overhang
    v0, v1 = vc - hv - overhang, vc + hv + overhang
    ru0 = min(uc, u0 + hip_inset); ru1 = max(uc, u1 - hip_inset)
    ym = y_eave + ridge_h
    p00 = lr.pt(u0, v0, y_eave); p10 = lr.pt(u1, v0, y_eave)
    p11 = lr.pt(u1, v1, y_eave); p01 = lr.pt(u0, v1, y_eave)
    r0 = lr.pt(ru0, vc, ym); r1 = lr.pt(ru1, vc, ym)
    ul = (u1 - u0) / 3.5; vl = (v1 - v0) / 3.5; sl = math.hypot(hv + overhang, ridge_h) / 3.5
    ab.add_quad(p00, p10, r1, r0, [(0, 0), (ul, 0), (ul * 0.8, sl), (ul * 0.2, sl)], mat_roof)
    ab.add_quad(p11, p01, r0, r1, [(0, 0), (ul, 0), (ul * 0.8, sl), (ul * 0.2, sl)], mat_roof)
    ab.add_tri(p01, p00, r0, [(0, 0), (vl, 0), (vl * 0.5, sl)], mat_roof)
    ab.add_tri(p10, p11, r1, [(0, 0), (vl, 0), (vl * 0.5, sl)], mat_roof)


def add_fachwerk_house(ab, fr, o, rng, crimson_prob=0.48, shingle_prob=0.18, max_floors=3, skirt=5.5):
    lu, lv, deg = o["lu"], o["lv"], o["deg"]
    if lv > lu:
        lu, lv = lv, lu; deg += 90.0
    hu, hv = max(3.4, min(lu * 0.5, 15.5)), max(3.0, min(lv * 0.5, 10.2))
    lr = LocalRot(fr, o["cx"], o["cz"], deg)
    y_min, y_max, y_avg = lr.min_max_h(-hu, hu, -hv, hv)
    floors = max(2, min(max_floors, int(round(max(6.2, o["h_med"]) / 3.05))))
    eave_h = floors * 2.95 + 0.50; yb = y_avg
    m_base = M_RED_ST if rng.random() < 0.55 else M_BUFF_ST
    r_val = rng.random()
    if r_val < crimson_prob:
        m_wall = M_FW_CRIM
    elif r_val < crimson_prob + shingle_prob:
        m_wall = M_SHINGLE
    else:
        m_wall = rng.choice([M_FW_DARK, M_FW_DARK, M_CREAM, M_OCHRE])
    m_roof = M_RTILE if rng.random() < 0.72 else M_RSLATE
    lr.box(ab, -hu, hu, -hv, hv, y_min - skirt, yb + 2.45, m_base, M_COBBLE, 4.2)
    lr.box(ab, -hu - 0.14, hu + 0.14, -hv - 0.14, hv + 0.14, yb + 2.40, yb + eave_h, m_wall, m_roof, 4.2)
    ridge_h = max(2.8, min(5.2, hv * 0.74))
    if rng.random() < 0.80:
        add_gabled_roof(ab, lr, hu + 0.14, hv + 0.14, yb + eave_h, ridge_h, m_roof, m_wall, 0.42)
    else:
        add_hipped_roof(ab, lr, hu + 0.14, hv + 0.14, yb + eave_h, ridge_h, m_roof, min(2.3, hu * 0.3), 0.42)
    nw = max(2, min(5, int((hu * 2.0) / 3.9)))
    for fl in range(floors):
        wz0 = yb + (0.85 if fl == 0 else 0.95 + fl * 2.95)
        for k in range(nw):
            u_pos = -hu * 0.72 + (k / max(1, nw - 1)) * (hu * 1.44) if nw > 1 else 0.0
            add_recessed_window(ab, lr, "S", u_pos, wz0, wz0 + 1.50, 1.12, hv + (0.14 if fl > 0 else 0.0), M_CREAM, M_GLASS, M_DARK, 0.18, fast=True)
            add_recessed_window(ab, lr, "N", u_pos, wz0, wz0 + 1.50, 1.12, -(hv + (0.14 if fl > 0 else 0.0)), M_CREAM, M_GLASS, M_DARK, 0.18, fast=True)


def add_kassel_urban_block(ab, fr, o, rng, has_shop=False, has_balcony=True, skirt=5.5):
    """Authentic 1920s-1960s Kassel urban apartment / Wolfhager Strasse commercial block."""
    lu, lv, deg = o["lu"], o["lv"], o["deg"]
    if lv > lu:
        lu, lv = lv, lu; deg += 90.0
    hu, hv = max(3.6, min(lu * 0.5, 20.0)), max(3.4, min(lv * 0.5, 11.5))
    lr = LocalRot(fr, o["cx"], o["cz"], deg)
    y_min, y_max, y_avg = lr.min_max_h(-hu, hu, -hv, hv)
    floors = max(2, min(4, int(round(max(6.4, o["h_med"]) / 3.15))))
    eave_h = floors * 3.05 + 0.60; yb = y_avg
    m_base = M_BRICK if rng.random() < 0.55 else M_BUFF_ST
    m_wall = rng.choice([M_CREAM, M_CREAM, M_OCHRE, M_BUFF_ST, M_BRICK])
    m_roof = M_RTILE if rng.random() < 0.58 else M_RSLATE
    lr.box(ab, -hu, hu, -hv, hv, y_min - skirt, yb + 2.85, m_base, M_CONC, 4.4)
    lr.box(ab, -hu, hu, -hv, hv, yb + 2.80, yb + eave_h, m_wall, m_roof, 4.4)
    # Stone stringcourse cornice
    lr.box(ab, -hu - 0.10, hu + 0.10, -hv - 0.10, hv + 0.10, yb + 2.75, yb + 2.95, M_CONC, M_CONC, 3.0)
    lr.box(ab, -hu - 0.14, hu + 0.14, -hv - 0.14, hv + 0.14, yb + eave_h - 0.18, yb + eave_h + 0.06, M_CONC, M_CONC, 3.0)
    ridge_h = max(2.6, min(4.8, hv * 0.65))
    if o["h_max"] - o["h_med"] < 1.6 and floors >= 3:
        # Flat modern parapet roof
        lr.box(ab, -hu - 0.08, hu + 0.08, -hv - 0.08, hv + 0.08, yb + eave_h, yb + eave_h + 0.55, M_CONC, M_RSLATE, 4.0)
    else:
        if rng.random() < 0.65:
            add_gabled_roof(ab, lr, hu, hv, yb + eave_h, ridge_h, m_roof, m_wall, 0.45)
        else:
            add_hipped_roof(ab, lr, hu, hv, yb + eave_h, ridge_h, m_roof, min(2.6, hu * 0.3), 0.45)
        # Authentic Wolfhager Strasse twin gabled roof dormers on wider blocks
        if hu >= 6.5:
            for du in (-hu * 0.36, hu * 0.36):
                lr.box(ab, du - 1.05, du + 1.05, hv - 1.3, hv + 0.12, yb + eave_h, yb + eave_h + 1.85, M_CREAM, m_roof, 3.0)
                add_gabled_roof(ab, lr, 1.05, 0.72, yb + eave_h + 1.85, 0.95, m_roof, M_CREAM, 0.16, uc=du, vc=hv - 0.58)
                add_recessed_window(ab, lr, "S", du, yb + eave_h + 0.35, yb + eave_h + 1.55, 1.15, hv + 0.12, M_CREAM, M_GLASS, M_DARK, 0.16, fast=True)
    nw = max(2, min(6, int((hu * 2.0) / 3.6)))
    for fl in range(floors):
        wz0 = yb + (0.75 if fl == 0 else 0.90 + fl * 3.05)
        if fl == 0 and has_shop and hu >= 5.5:
            # Ground-floor shopfront glazing & striped awning
            for k in range(max(2, nw - 1)):
                u_pos = -hu * 0.65 + (k / max(1, max(2, nw - 1) - 1)) * (hu * 1.30)
                add_recessed_window(ab, lr, "S", u_pos, yb + 0.35, yb + 2.45, 2.25, hv, M_DARK, M_GLASS, M_CONC, 0.24, fast=True)
            # Sloped shop awning
            a0 = lr.pt(-hu * 0.80, hv, yb + 2.78); a1 = lr.pt(hu * 0.80, hv, yb + 2.78)
            b0 = lr.pt(-hu * 0.80, hv + 1.35, yb + 2.28); b1 = lr.pt(hu * 0.80, hv + 1.35, yb + 2.28)
            ab.add_quad(a0, a1, b1, b0, [(0, 0), (4, 0), (4, 1), (0, 1)], M_AWN_RED)
            continue
        for k in range(nw):
            u_pos = -hu * 0.74 + (k / max(1, nw - 1)) * (hu * 1.48) if nw > 1 else 0.0
            add_recessed_window(ab, lr, "S", u_pos, wz0, wz0 + 1.55, 1.25, hv, M_CREAM, M_GLASS, M_DARK, 0.20, fast=True)
            add_recessed_window(ab, lr, "N", u_pos, wz0, wz0 + 1.55, 1.25, -hv, M_CREAM, M_GLASS, M_DARK, 0.20, fast=True)
        # End-wall recessed windows on E & W facades so zero blank side walls face streets!
        if hv >= 4.0:
            nw_end = 2 if hv >= 5.2 else 1
            for ke in range(nw_end):
                v_pos = (-hv * 0.44 + ke * hv * 0.88) if nw_end == 2 else 0.0
                add_recessed_window(ab, lr, "E", v_pos, wz0, wz0 + 1.55, 1.20, hu, M_CREAM, M_GLASS, M_DARK, 0.20, fast=True)
                add_recessed_window(ab, lr, "W", v_pos, wz0, wz0 + 1.55, 1.20, -hu, M_CREAM, M_GLASS, M_DARK, 0.20, fast=True)
        # Protruding 3D concrete balcony with dark metal railing on upper stories
        if has_balcony and fl >= 1 and hu >= 6.8 and (fl % 2 == 1):
            for bu in (-hu * 0.38, hu * 0.38):
                by = yb + fl * 3.05 + 0.02
                lr.box(ab, bu - 1.55, bu + 1.55, hv, hv + 1.15, by - 0.16, by + 0.04, M_CONC, M_CONC, 3.0)
                lr.box(ab, bu - 1.55, bu + 1.55, hv + 1.07, hv + 1.15, by + 0.04, by + 0.96, M_DARK, M_DARK, 2.0)
                lr.box(ab, bu - 1.55, bu - 1.47, hv, hv + 1.15, by + 0.04, by + 0.96, M_DARK, M_DARK, 2.0)
                lr.box(ab, bu + 1.47, bu + 1.55, hv, hv + 1.15, by + 0.04, by + 0.96, M_DARK, M_DARK, 2.0)


def export_w38_glb(ab, mats, obj_name, stem, jpeg_q=76):
    mesh = bpy.data.meshes.new(obj_name)
    ab.bm.to_mesh(mesh)
    ab.bm.free()
    for m in mats:
        mesh.materials.append(m)
    obj = bpy.data.objects.new(obj_name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

    tris = sum(max(1, len(p.vertices) - 2) for p in mesh.polygons)
    os.makedirs(GAME_LANDMARKS, exist_ok=True)
    glb_path = os.path.join(GAME_LANDMARKS, f"{stem}.glb")
    blend_path = os.path.join(SCRIPT_DIR, f"{stem}.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)

    bpy.ops.export_scene.gltf(
        filepath=glb_path,
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_image_format="JPEG",
        export_jpeg_quality=jpeg_q,
        export_draco_mesh_compression_enable=False,
    )
    kb = os.path.getsize(glb_path) / 1024.0
    print(f"[EXPORT] {stem:42s}: {tris:6d} tris | {len(mats):2d} mats | {kb:7.1f} KB -> {glb_path}")
    return tris, kb
