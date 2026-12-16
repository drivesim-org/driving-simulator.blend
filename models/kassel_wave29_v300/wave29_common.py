#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Shared Blender architectural geometry helpers, materials & glTF exporter for Wave 29:
  - schwalmstadt_ziegenhain_water_fortress
  - felsberg_felsburg_castle_peak
  - bad_sooden_allendorf_gradierwerk

Zero baked stick-trees, zero static cars, baseline JPEG/PNG only, 0 Cyrillic.
"""

import os
import json
import math
import struct
import random
import bpy
import bmesh
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
TEX_DIR = os.path.join(SCRIPT_DIR, "textures")
TERRAIN_JSON = os.path.join(SCRIPT_DIR, "wave29_terrain_grids.json")
OBBS_JSON = os.path.join(SCRIPT_DIR, "wave29_obbs.json")
ROADS_RAILS_JSON = os.path.join(SCRIPT_DIR, "wave29_roads_rails.json")
GAME_LANDMARKS = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"

ANCHORS = {
    "schwalmstadt_ziegenhain_water_fortress": (-11420.0, 37975.0),
    "felsberg_felsburg_castle_peak":          (1425.0,  13035.0),
    "bad_sooden_allendorf_gradierwerk":       (39400.0, -2315.0),
}

MASKS = {
    "schwalmstadt_ziegenhain_water_fortress": {"minX": -11560.0, "maxX": -11275.0, "minZ": 37835.0, "maxZ": 38115.0},
    "felsberg_felsburg_castle_peak":          {"minX": 1345.0,   "maxX": 1545.0,   "minZ": 12930.0, "maxZ": 13135.0},
    "bad_sooden_allendorf_gradierwerk":       {"minX": 39260.0,  "maxX": 39525.0,  "minZ": -2505.0, "maxZ": -2155.0},
}

# Material indices (19 materials)
M_WHITE      = 0
M_OCHRE      = 1
M_ROSE       = 2
M_RUBBLE     = 3
M_BASALT     = 4
M_CREAM_TWR  = 5
M_FW_WHITE   = 6
M_FW_CREAM   = 7
M_RSLATE     = 8
M_RTILE      = 9
M_COPPER     = 10
M_OAK        = 11
M_SCHWARZ    = 12
M_COBBLE     = 13
M_MOAT       = 14
M_POOL       = 15
M_GLASS      = 16
M_DARK       = 17
M_GOLD       = 18
M_RED        = 19
M_ATLAS      = 20

# Sign atlas UV rectangles (u0, v0_bottom, u1, v1_top in OpenGL/Blender V-up coordinates)
SIGN_UVS = {
    "schloss_ziegenhain": (8/1024,  1 - 120/1024, 1016/1024, 1 - 8/1024),
    "museum_schwalm":     (8/1024,  1 - 248/1024, 1016/1024, 1 - 136/1024),
    "burg_felsburg":      (8/1024,  1 - 376/1024, 1016/1024, 1 - 264/1024),
    "rathaus_felsberg":   (8/1024,  1 - 504/1024, 1016/1024, 1 - 392/1024),
    "gradierwerk_bsa":    (8/1024,  1 - 632/1024, 1016/1024, 1 - 520/1024),
    "salzmuseum_bsa":     (8/1024,  1 - 760/1024,  504/1024, 1 - 648/1024),
    "werratal_therme":    (520/1024, 1 - 760/1024, 1016/1024, 1 - 648/1024),
    "clock_gold":         (16/1024, 1 - 1008/1024, 240/1024, 1 - 784/1024),
    "coat_hessen":        (286/1024, 1 - 996/1024, 482/1024, 1 - 796/1024),
    "kurhaus_bsa":        (520/1024, 1 - 998/1024, 1016/1024, 1 - 792/1024),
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


def _solid_mat(name, rgba, rough=0.55, metal=0.0, emit=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if emit > 0.0 and "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = rgba
        bsdf.inputs["Emission Strength"].default_value = emit
    return mat


def make_w29_materials():
    return [
        _img_mat("W29_White",       "w29_plaster_white.jpg", 0.84),
        _img_mat("W29_Ochre",       "w29_plaster_ochre.jpg", 0.84),
        _img_mat("W29_Rose",        "w29_plaster_rose.jpg",  0.84),
        _img_mat("W29_Rubble",      "w29_rubble_stone.jpg",  0.90),
        _img_mat("W29_Basalt",      "w29_basalt_stone.jpg",  0.92),
        _img_mat("W29_CreamTower",  "w29_cream_tower.jpg",   0.86),
        _img_mat("W29_FwWhite",     "w29_fachwerk_white.jpg",0.84),
        _img_mat("W29_FwCream",     "w29_fachwerk_cream.jpg",0.84),
        _img_mat("W29_RoofSlate",   "w29_roof_slate.jpg",    0.72),
        _img_mat("W29_RoofTile",    "w29_roof_tile.jpg",     0.78),
        _img_mat("W29_Copper",      "w29_copper.jpg",        0.46, metal=0.35),
        _img_mat("W29_Oak",         "w29_oak_timber.jpg",    0.88),
        _img_mat("W29_Schwarzdorn", "w29_schwarzdorn.jpg",   0.96),
        _img_mat("W29_Cobble",      "w29_cobble.jpg",        0.88),
        _img_mat("W29_MoatWater",   "w29_water_moat.jpg",    0.16, metal=0.10, spec=0.75),
        _img_mat("W29_PoolWater",   "w29_water_pool.jpg",    0.14, metal=0.05, spec=0.80),
        _solid_mat("W29_Glass",     (0.14, 0.24, 0.34, 1.0), 0.12, metal=0.20),
        _solid_mat("W29_DarkMetal", (0.14, 0.15, 0.17, 1.0), 0.45, metal=0.55),
        _solid_mat("W29_Gold",      (0.86, 0.68, 0.22, 1.0), 0.28, metal=0.85),
        _solid_mat("W29_FlagRed",   (0.76, 0.12, 0.14, 1.0), 0.72),
        _img_mat("W29_SignAtlas",   "w29_sign_atlas.png",    0.50),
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
            ca, sa = math.cos(ang), math.sin(ang)
            off = e1 * ca + e2 * sa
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


def add_recessed_window(ab, lr, face, pos, y0, y1, w, wall_coord, mat_frame, mat_glass, mat_sill, depth=0.22, proud_box=True, fast=False):
    hw = w * 0.5
    ft = 0.09
    if face == "N":
        c0 = lr.pt(pos - hw, wall_coord, y0)
        eu, en = lr.eu, -lr.ev
    elif face == "S":
        c0 = lr.pt(pos + hw, wall_coord, y0)
        eu, en = -lr.eu, lr.ev
    elif face == "E":
        c0 = lr.pt(wall_coord, pos - hw, y0)
        eu, en = lr.ev, lr.eu
    else:  # "W"
        c0 = lr.pt(wall_coord, pos + hw, y0)
        eu, en = -lr.ev, -lr.eu
    ez = lr.ez
    h = y1 - y0
    off_out = depth if proud_box else 0.04
    g_out = 0.03 if proud_box else -depth + 0.04
    # Outer frame trim around window (real 3D relief!)
    p00 = c0 + en * off_out; p10 = p00 + eu * w; p11 = p10 + ez * h; p01 = p00 + ez * h
    q00 = c0 + en * g_out;   q10 = q00 + eu * w; q11 = q10 + ez * h; q01 = q00 + ez * h
    ab.add_quad(q00, q10, q11, q01, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_glass)
    # 3D reveal jambs + sill shelf
    ab.add_quad(p00, q00, q01, p01, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_frame)
    ab.add_quad(q10, p10, p11, q11, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_frame)
    ab.add_quad(p01, q01, q11, p11, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_frame)
    ab.add_quad(q00, q10, p10, p00, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_sill)
    if fast:
        # Lightweight 3D front frame lip & center mullion strip (20 tris total instead of 80 tris!)
        b_w = 0.09
        ab.add_quad(p00 - eu * b_w, p10 + eu * b_w, p10 + eu * b_w + ez * b_w, p00 - eu * b_w + ez * b_w, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_sill)
        ab.add_quad(p01 - eu * b_w - ez * b_w, p11 + eu * b_w - ez * b_w, p11 + eu * b_w, p01 - eu * b_w, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_frame)
        ab.add_quad(p00 - eu * b_w, p00, p01, p01 - eu * b_w, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_frame)
        ab.add_quad(p10, p10 + eu * b_w, p11 + eu * b_w, p11, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_frame)
        mc = q00 + eu * (w * 0.5) + en * 0.02
        ab.add_quad(mc - eu * 0.04, mc + eu * 0.04, mc + eu * 0.04 + ez * h, mc - eu * 0.04 + ez * h, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_frame)
        return
    # Full 3D mullion beams & proud frame bars for hero monuments
    ab.add_beam(q00 + eu * (w * 0.5) + en * 0.03, q01 + eu * (w * 0.5) + en * 0.03, ft, ft, mat_frame)
    ab.add_beam(q00 + ez * (h * 0.55) + en * 0.03, q10 + ez * (h * 0.55) + en * 0.03, ft, ft, mat_frame)
    ab.add_beam(p00 + ez * 0.02, p10 + ez * 0.02, 0.14, 0.12, mat_sill)
    ab.add_beam(p01 - ez * 0.04, p11 - ez * 0.04, 0.11, 0.11, mat_frame)
    ab.add_beam(p00 + eu * 0.04, p01 + eu * 0.04, 0.10, 0.10, mat_frame)
    ab.add_beam(p10 - eu * 0.04, p11 - eu * 0.04, 0.10, 0.10, mat_frame)


def add_sign_plate(ab, center_pt, normal_v, up_v, w, h, sign_key, mat_atlas, mat_back, thick=0.08):
    n = normal_v.normalized()
    u = up_v.cross(n).normalized()
    v = n.cross(u).normalized()
    # +u = up x n already points left->right when viewed facing normal n!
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
    sl = math.hypot(hv + overhang, ridge_h) / 3.5
    ul = (u1 - u0) / 3.5
    ab.add_quad(a0, a1, r1, r0, [(0, 0), (ul, 0), (ul, sl), (0, sl)], mat_roof)
    ab.add_quad(b1, b0, r0, r1, [(0, 0), (ul, 0), (ul, sl), (0, sl)], mat_roof)
    # Gable triangles flush with building ends
    gu0, gu1 = uc - hu, uc + hu
    gv0, gv1 = vc - hv, vc + hv
    ab.add_tri(lr.pt(gu0, gv1, y_eave), lr.pt(gu0, gv0, y_eave), lr.pt(gu0, vc, ym),
               [(0, 0), (hv * 0.5, 0), (hv * 0.25, ridge_h * 0.25)], mat_gable)
    ab.add_tri(lr.pt(gu1, gv0, y_eave), lr.pt(gu1, gv1, y_eave), lr.pt(gu1, vc, ym),
               [(0, 0), (hv * 0.5, 0), (hv * 0.25, ridge_h * 0.25)], mat_gable)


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


def add_flagpole(ab, fr, wx, wz, h, stripe_mats, y_override=None):
    yb = y_override if y_override is not None else terrain_h(wx, wz, fr.zone)
    p0 = fr.pt(wx, wz, yb - 0.5)
    p1 = fr.pt(wx, wz, yb + h)
    ab.add_cyl(p0, p1, 0.09, 0.06, 6, M_WHITE)
    ab.add_cyl(p1, p1 + Vector((0, 0, 0.28)), 0.14, 0.04, 6, M_GOLD)
    fh = 1.45
    fw = 2.35
    ns = len(stripe_mats)
    sh = fh / ns
    for i, m in enumerate(stripe_mats):
        z_top = yb + h - 0.25 - i * sh
        z_bot = z_top - sh
        q0 = fr.pt(wx, wz, z_bot); q1 = fr.pt(wx + fw, wz + 0.35, z_bot)
        q2 = fr.pt(wx + fw, wz + 0.35, z_top); q3 = fr.pt(wx, wz, z_top)
        ab.add_quad(q0, q1, q2, q3, [(0, 0), (1, 0), (1, 1), (0, 1)], m)
        ab.add_quad(q1, q0, q3, q2, [(0, 0), (1, 0), (1, 1), (0, 1)], m)


def add_fachwerk_house(ab, fr, o, rng, shop_key=None, max_floors=3, skirt=5.5):
    lu, lv = o["lu"], o["lv"]
    deg = o["deg"]
    if lv > lu:
        lu, lv = lv, lu
        deg += 90.0
    hu, hv = max(3.6, min(lu * 0.5, 16.0)), max(3.2, min(lv * 0.5, 10.5))
    lr = LocalRot(fr, o["cx"], o["cz"], deg)
    y_min, y_max, y_avg = lr.min_max_h(-hu, hu, -hv, hv)
    floors = max(2, min(max_floors, int(round(max(6.2, o["h_med"]) / 3.1))))
    eave_h = floors * 2.95 + 0.55
    yb = y_avg
    m_base = M_RUBBLE if rng.random() < 0.65 else M_BASALT
    m_wall = rng.choice([M_FW_WHITE, M_FW_WHITE, M_FW_CREAM, M_WHITE, M_OCHRE, M_ROSE])
    m_roof = M_RTILE if rng.random() < 0.78 else M_RSLATE

    # Stone plinth cellar skirt + upper Fachwerk / plaster floors
    lr.box(ab, -hu, hu, -hv, hv, y_min - skirt, yb + 2.6, m_base, M_COBBLE, 4.2)
    # Slight authentic Hessian timber overhang (0.14 m) on upper stories
    lr.box(ab, -hu - 0.12, hu + 0.12, -hv - 0.12, hv + 0.12, yb + 2.55, yb + eave_h, m_wall, m_roof, 4.2)
    ridge_h = max(2.8, min(5.4, hv * 0.72))
    if rng.random() < 0.75:
        add_gabled_roof(ab, lr, hu + 0.12, hv + 0.12, yb + eave_h, ridge_h, m_roof, m_wall, 0.42)
    else:
        add_hipped_roof(ab, lr, hu + 0.12, hv + 0.12, yb + eave_h, ridge_h, m_roof, min(2.4, hu * 0.3), 0.42)

    # 3D recessed windows on long walls
    nw = max(2, min(5, int((hu * 2.0) / 3.8)))
    for fl in range(floors):
        wz0 = yb + 0.95 + fl * 2.95
        if fl == 0:
            wz0 = yb + 0.85
        for k in range(nw):
            u_pos = -hu * 0.72 + (k / max(1, nw - 1)) * (hu * 1.44) if nw > 1 else 0.0
            add_recessed_window(ab, lr, "S", u_pos, wz0, wz0 + 1.55, 1.15, hv + (0.12 if fl > 0 else 0.0), M_WHITE, M_GLASS, M_DARK, 0.18, proud_box=True, fast=True)
            add_recessed_window(ab, lr, "N", u_pos, wz0, wz0 + 1.55, 1.15, -(hv + (0.12 if fl > 0 else 0.0)), M_WHITE, M_GLASS, M_DARK, 0.18, proud_box=True, fast=True)

    if shop_key:
        add_sign_plate(ab, lr.pt(0.0, hv + 0.30, yb + 3.05), lr.ev, lr.ez, min(6.2, hu * 1.5), 1.25, shop_key, M_ATLAS, M_DARK, 0.08)


def export_w29_glb(ab, mats, obj_name, stem, jpeg_q=76):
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
    print(f"[EXPORT] {stem:44s}: {tris:6d} tris | {len(mats):2d} mats | {kb:7.1f} KB -> {glb_path}")
    return tris, kb
