#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Shared Blender 5.3.1 PolyHaven PBR materials, smooth vertex-welded architectural
geometry builders, and DriveSim 3.0.0 GLB exporter (<= 3.45 MiB, baseline JPEG,
0 Draco, 0 WebP, 0 SOF2, 0 Cyrillic) for Northern Baltics + Kyiv landmarks.
"""

import math
import os
import bpy
import bmesh
from mathutils import Vector

MODEL_DIR = "/home/user/Documents/driving-simulator.blend/models/eurasia_baltics_north_v300"
TEX_DIR = os.path.join(MODEL_DIR, "textures")
GLB_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks_eurasia/baltics_north"
os.makedirs(GLB_DIR, exist_ok=True)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_pbr_tex_mat(name, diff_jpg, nor_jpg=None, rough=0.80, metal=0.0, nor_strength=0.90):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal

    tex_d = nt.nodes.new("ShaderNodeTexImage")
    tex_d.image = bpy.data.images.load(os.path.join(TEX_DIR, diff_jpg), check_existing=True)
    tex_d.image.colorspace_settings.name = "sRGB"
    nt.links.new(tex_d.outputs["Color"], bsdf.inputs["Base Color"])

    if nor_jpg is not None:
        tex_n = nt.nodes.new("ShaderNodeTexImage")
        tex_n.image = bpy.data.images.load(os.path.join(TEX_DIR, nor_jpg), check_existing=True)
        tex_n.image.colorspace_settings.name = "Non-Color"
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = nor_strength
        nt.links.new(tex_n.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def make_solid_mat(name, rgba, rough=0.55, metal=0.0, emit_rgba=None, emit_strength=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if emit_rgba is not None and emit_strength > 0.0 and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = emit_rgba
        bsdf.inputs["Emission Strength"].default_value = emit_strength
    return m


WIN_GRID_UVS = [
    (0.01, 0.49, 0.51, 0.99),
    (0.51, 0.99, 0.51, 0.99),
    (0.01, 0.49, 0.01, 0.49),
    (0.51, 0.99, 0.01, 0.49),
]


class MeshBuilder:
    def __init__(self):
        self.bm = bmesh.new()
        self.uv = self.bm.loops.layers.uv.new("UVMap")

    def quad(self, p0, p1, p2, p3, uvs, mat, smooth=False):
        vs = [self.bm.verts.new(Vector(p)) for p in (p0, p1, p2, p3)]
        try:
            f = self.bm.faces.new(vs)
        except ValueError:
            return
        f.material_index = mat
        f.smooth = smooth
        for lp, uv in zip(f.loops, uvs):
            lp[self.uv].uv = uv

    def tri(self, p0, p1, p2, uvs, mat, smooth=False):
        vs = [self.bm.verts.new(Vector(p)) for p in (p0, p1, p2)]
        try:
            f = self.bm.faces.new(vs)
        except ValueError:
            return
        f.material_index = mat
        f.smooth = smooth
        for lp, uv in zip(f.loops, uvs):
            lp[self.uv].uv = uv

    def box(self, x0, x1, y0, y1, z0, z1, m_wall, m_top=None, uv_scale=4.0, skip_bottom=True):
        if m_top is None:
            m_top = m_wall
        if x1 < x0:
            x0, x1 = x1, x0
        if y1 < y0:
            y0, y1 = y1, y0
        if z1 < z0:
            z0, z1 = z1, z0
        lx, ly, lz = max(0.01, x1 - x0), max(0.01, y1 - y0), max(0.01, z1 - z0)
        sx, sy, sz = lx / uv_scale, ly / uv_scale, lz / uv_scale
        p000 = (x0, y0, z0); p100 = (x1, y0, z0); p110 = (x1, y1, z0); p010 = (x0, y1, z0)
        p001 = (x0, y0, z1); p101 = (x1, y0, z1); p111 = (x1, y1, z1); p011 = (x0, y1, z1)
        self.quad(p000, p100, p101, p001, [(0, 0), (sx, 0), (sx, sz), (0, sz)], m_wall)
        self.quad(p110, p010, p011, p111, [(0, 0), (sx, 0), (sx, sz), (0, sz)], m_wall)
        self.quad(p100, p110, p111, p101, [(0, 0), (sy, 0), (sy, sz), (0, sz)], m_wall)
        self.quad(p010, p000, p001, p011, [(0, 0), (sy, 0), (sy, sz), (0, sz)], m_wall)
        self.quad(p001, p101, p111, p011, [(0, 0), (sx, 0), (sx, sy), (0, sy)], m_top)
        if not skip_bottom:
            self.quad(p010, p110, p100, p000, [(0, 0), (sx, 0), (sx, sy), (0, sy)], m_top)

    def beam(self, p0, p1, w, h, mat, uv_scale=3.0):
        v0, v1 = Vector(p0), Vector(p1)
        d = v1 - v0
        L = d.length
        if L < 1e-4:
            return
        t = d / L
        up = Vector((0, 0, 1)) if abs(t.z) < 0.94 else Vector((1, 0, 0))
        side = t.cross(up).normalized()
        nrm = side.cross(t).normalized()
        hw, hh = w * 0.5, h * 0.5
        c0 = [v0 - side * hw - nrm * hh, v0 + side * hw - nrm * hh, v0 + side * hw + nrm * hh, v0 - side * hw + nrm * hh]
        c1 = [v1 - side * hw - nrm * hh, v1 + side * hw - nrm * hh, v1 + side * hw + nrm * hh, v1 - side * hw + nrm * hh]
        sl = L / uv_scale
        for i in range(4):
            j = (i + 1) % 4
            sw = (w if i % 2 == 0 else h) / uv_scale
            self.quad(c0[i], c0[j], c1[j], c1[i], [(0, 0), (sw, 0), (sw, sl), (0, sl)], mat)
        self.quad(c0[3], c0[2], c0[1], c0[0], [(0, 0), (1, 0), (1, 1), (0, 1)], mat)
        self.quad(c1[0], c1[1], c1[2], c1[3], [(0, 0), (1, 0), (1, 1), (0, 1)], mat)

    def cyl(self, p0, p1, r0, r1, segs, mat_side, mat_cap=None, uv_scale=3.0, smooth=True):
        """Vertex-welded smooth cylinder/cone for crisp curved columns, cables & towers."""
        v0, v1 = Vector(p0), Vector(p1)
        d = v1 - v0
        L = d.length
        if L < 1e-4:
            return
        ax = d / L
        ref = Vector((0, 0, 1)) if abs(ax.z) < 0.94 else Vector((1, 0, 0))
        u = ax.cross(ref).normalized()
        v = ax.cross(u).normalized()
        ring0, ring1 = [], []
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            ca, sa = math.cos(a), math.sin(a)
            ring0.append(self.bm.verts.new(v0 + (u * ca + v * sa) * r0))
            ring1.append(self.bm.verts.new(v1 + (u * ca + v * sa) * r1))
        circ = max(1.0, 2.0 * math.pi * max(r0, r1) / uv_scale)
        sl = L / uv_scale
        for i in range(segs):
            j = (i + 1) % segs
            try:
                f = self.bm.faces.new((ring0[i], ring0[j], ring1[j], ring1[i]))
                f.material_index = mat_side
                f.smooth = smooth
                for lp, uv in zip(f.loops, [(i / segs * circ, 0), ((i + 1) / segs * circ, 0), ((i + 1) / segs * circ, sl), (i / segs * circ, sl)]):
                    lp[self.uv].uv = uv
            except ValueError:
                pass
        if mat_cap is not None and r1 > 1e-4:
            vc = self.bm.verts.new(v1)
            for i in range(segs):
                j = (i + 1) % segs
                try:
                    f = self.bm.faces.new((vc, ring1[i], ring1[j]))
                    f.material_index = mat_cap
                    for lp, uv in zip(f.loops, [(0.5, 0.5), (1, 0), (1, 1)]):
                        lp[self.uv].uv = uv
                except ValueError:
                    pass

    def lathe_smooth(self, base_pt, profile, segs, mat, uv_scale=3.0, smooth=True, phase=0.0, flute_amp=0.0, flute_n=0):
        """Shared-vertex smooth lathe (circular towers, conical tile roofs, fluted marble columns, copper onion spires)."""
        bp = Vector(base_pt)
        rings = []
        for rad, dz in profile:
            verts = []
            for i in range(segs):
                a = phase + 2.0 * math.pi * i / segs
                r_eff = rad
                if flute_amp != 0.0 and flute_n > 0 and rad > 0.15:
                    r_eff = rad + flute_amp * math.cos(flute_n * a)
                verts.append(self.bm.verts.new(bp + Vector((r_eff * math.cos(a), r_eff * math.sin(a), dz))))
            rings.append((rad, dz, verts))
        for k in range(len(rings) - 1):
            r0, z0, p0 = rings[k]
            r1, z1, p1 = rings[k + 1]
            v0, v1 = z0 / uv_scale, z1 / uv_scale
            circ = max(1.0, 2.0 * math.pi * max(r0, r1) / uv_scale)
            for i in range(segs):
                j = (i + 1) % segs
                u0 = (i / segs) * circ
                u1 = ((i + 1) / segs) * circ
                try:
                    f = self.bm.faces.new((p0[i], p0[j], p1[j], p1[i]))
                    f.material_index = mat
                    f.smooth = smooth
                    for lp, uv in zip(f.loops, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]):
                        lp[self.uv].uv = uv
                except ValueError:
                    pass

    def sign_plate(self, center, normal, up, width, height, uv_rect, mat_atlas, mat_back, thick=0.10):
        c = Vector(center)
        n = Vector(normal).normalized()
        u = Vector(up).normalized()
        r = u.cross(n).normalized()
        hw, hh = width * 0.5, height * 0.5
        u0, u1, v0, v1 = uv_rect
        fp = [
            c + n * thick - r * hw - u * hh,
            c + n * thick + r * hw - u * hh,
            c + n * thick + r * hw + u * hh,
            c + n * thick - r * hw + u * hh,
        ]
        bp = [p - n * thick for p in fp]
        self.quad(fp[0], fp[1], fp[2], fp[3], [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], mat_atlas)
        self.quad(bp[1], bp[0], bp[3], bp[2], [(0, 0), (1, 0), (1, 1), (0, 1)], mat_back)
        for i in range(4):
            j = (i + 1) % 4
            self.quad(bp[i], bp[j], fp[j], fp[i], [(0, 0), (1, 0), (1, 1), (0, 1)], mat_back)

    def disc_medallion(self, center, normal, up, radius, depth, uv_rect, mat_atlas, mat_rim, segs=24):
        c = Vector(center)
        n = Vector(normal).normalized()
        u = Vector(up).normalized()
        r = u.cross(n).normalized()
        u0, u1, v0, v1 = uv_rect
        uc, vc = 0.5 * (u0 + u1), 0.5 * (v0 + v1)
        ru, rv = 0.48 * (u1 - u0), 0.48 * (v1 - v0)
        front_c = c + n * depth
        ring_f, ring_b, uvs = [], [], []
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            ca, sa = math.cos(a), math.sin(a)
            off = r * (radius * ca) + u * (radius * sa)
            ring_f.append(front_c + off)
            ring_b.append(c + off)
            uvs.append((uc + ru * ca, vc + rv * sa))
        for i in range(segs):
            j = (i + 1) % segs
            self.tri(front_c, ring_f[i], ring_f[j], [(uc, vc), uvs[i], uvs[j]], mat_atlas)
            self.quad(ring_b[i], ring_b[j], ring_f[j], ring_f[i], [(0, 0), (1, 0), (1, 1), (0, 1)], mat_rim, smooth=True)

    def rect_window(self, center, normal, up, w, h, m_frame, m_glass, m_sill, depth=0.18, mullions=True, pediment=False, uv_rect=(0.0, 1.0, 0.0, 1.0)):
        c = Vector(center)
        n = Vector(normal).normalized()
        u = Vector(up).normalized()
        r = u.cross(n).normalized()
        hw, hh = w * 0.5, h * 0.5
        u0, u1, v0, v1 = uv_rect
        gp = [
            c + n * 0.03 - r * hw - u * hh,
            c + n * 0.03 + r * hw - u * hh,
            c + n * 0.03 + r * hw + u * hh,
            c + n * 0.03 - r * hw + u * hh,
        ]
        self.quad(gp[0], gp[1], gp[2], gp[3], [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], m_glass)
        out = n * (0.04 + depth * 0.45)
        fw = 0.11
        self.beam(gp[0] + out, gp[3] + out, fw, depth * 0.78, m_frame)
        self.beam(gp[1] + out, gp[2] + out, fw, depth * 0.78, m_frame)
        self.beam(gp[3] + out - r * 0.06, gp[2] + out + r * 0.06, fw * 1.15, depth * 0.80, m_frame)
        self.beam(gp[0] - r * 0.10 + n * (0.07 + depth * 0.50), gp[1] + r * 0.10 + n * (0.07 + depth * 0.50), 0.15, depth * 0.90, m_sill)
        if pediment:
            self.beam(gp[3] - r * 0.14 + u * 0.16 + n * (0.09 + depth * 0.55),
                      gp[2] + r * 0.14 + u * 0.16 + n * (0.09 + depth * 0.55), 0.18, depth * 0.95, m_sill)
        if mullions:
            self.beam(c + n * 0.06 - u * hh, c + n * 0.06 + u * hh, 0.05, 0.065, m_frame)
            self.beam(c + n * 0.06 - r * hw + u * (hh * 0.25), c + n * 0.06 + r * hw + u * (hh * 0.25), 0.05, 0.065, m_frame)

    def arched_window(self, center, normal, up, w, h, m_frame, m_glass, m_sill, depth=0.24, mullions=True, segs=8, uv_rect=(0.0, 1.0, 0.0, 1.0)):
        c = Vector(center)
        n = Vector(normal).normalized()
        u = Vector(up).normalized()
        r = u.cross(n).normalized()
        hw, hh = w * 0.5, h * 0.5
        u0, u1, v0, v1 = uv_rect
        vmid = v0 + (v1 - v0) * 0.70
        arch_r = min(hw, h * 0.36)
        rect_top = hh - arch_r
        gp = [
            c + n * 0.03 - r * hw - u * hh,
            c + n * 0.03 + r * hw - u * hh,
            c + n * 0.03 + r * hw + u * rect_top,
            c + n * 0.03 - r * hw + u * rect_top,
        ]
        self.quad(gp[0], gp[1], gp[2], gp[3], [(u0, v0), (u1, v0), (u1, vmid), (u0, vmid)], m_glass)
        arch_c = c + u * rect_top
        out = n * (0.05 + depth * 0.45)
        fw = 0.12
        self.beam(gp[0] + out, gp[3] + out, fw, depth * 0.78, m_frame)
        self.beam(gp[1] + out, gp[2] + out, fw, depth * 0.78, m_frame)
        self.beam(gp[0] - r * 0.10 + n * (0.08 + depth * 0.50), gp[1] + r * 0.10 + n * (0.08 + depth * 0.50), 0.15, depth * 0.90, m_sill)
        uc, ru, rv = 0.5 * (u0 + u1), 0.5 * (u1 - u0), v1 - vmid
        for k in range(segs):
            a0, a1 = math.pi * k / segs, math.pi * (k + 1) / segs
            p0 = arch_c + r * (hw * math.cos(a0)) + u * (arch_r * math.sin(a0))
            p1 = arch_c + r * (hw * math.cos(a1)) + u * (arch_r * math.sin(a1))
            self.tri(arch_c + n * 0.03, p0 + n * 0.03, p1 + n * 0.03,
                     [(uc, vmid), (uc + ru * math.cos(a0), vmid + rv * math.sin(a0)), (uc + ru * math.cos(a1), vmid + rv * math.sin(a1))], m_glass)
            self.beam(p0 + out, p1 + out, fw * 1.1, depth * 0.80, m_frame)
        if mullions:
            self.beam(c + n * 0.06 - u * hh, arch_c + n * 0.06 + u * arch_r, 0.055, 0.07, m_frame)
            self.beam(arch_c + n * 0.06 - r * hw, arch_c + n * 0.06 + r * hw, 0.055, 0.07, m_frame)

    def hipped_roof(self, x0, x1, y0, y1, z_eave, h_ridge, m_roof, hip_in=2.0, overhang=0.45):
        ox0, ox1, oy0, oy1 = x0 - overhang, x1 + overhang, y0 - overhang, y1 + overhang
        cx, cy = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
        lx, ly = x1 - x0, y1 - y0
        p_sw = (ox0, oy0, z_eave - 0.15); p_se = (ox1, oy0, z_eave - 0.15)
        p_ne = (ox1, oy1, z_eave - 0.15); p_nw = (ox0, oy1, z_eave - 0.15)
        if lx >= ly:
            hi = min(hip_in, lx * 0.42)
            rw, re = (x0 + hi, cy, z_eave + h_ridge), (x1 - hi, cy, z_eave + h_ridge)
            su, sv = (ox1 - ox0) / 3.8, (oy1 - oy0) / 3.8
            sl = math.hypot((oy1 - oy0) * 0.5, h_ridge) / 3.8
            self.quad(p_sw, p_se, re, rw, [(0, 0), (su, 0), (su, sl), (0, sl)], m_roof)
            self.quad(p_ne, p_nw, rw, re, [(0, 0), (su, 0), (su, sl), (0, sl)], m_roof)
            self.tri(p_nw, p_sw, rw, [(0, 0), (sv, 0), (sv * 0.5, sl)], m_roof)
            self.tri(p_se, p_ne, re, [(0, 0), (sv, 0), (sv * 0.5, sl)], m_roof)
        else:
            hi = min(hip_in, ly * 0.42)
            rs, rn = (cx, y0 + hi, z_eave + h_ridge), (cx, y1 - hi, z_eave + h_ridge)
            su, sv = (ox1 - ox0) / 3.8, (oy1 - oy0) / 3.8
            sl = math.hypot((ox1 - ox0) * 0.5, h_ridge) / 3.8
            self.quad(p_se, p_ne, rn, rs, [(0, 0), (sv, 0), (sv, sl), (0, sl)], m_roof)
            self.quad(p_nw, p_sw, rs, rn, [(0, 0), (sv, 0), (sv, sl), (0, sl)], m_roof)
            self.tri(p_sw, p_se, rs, [(0, 0), (su, 0), (su * 0.5, sl)], m_roof)
            self.tri(p_ne, p_nw, rn, [(0, 0), (su, 0), (su * 0.5, sl)], m_roof)

    def gabled_roof_y(self, x0, x1, y0, y1, z_eave, h_ridge, m_roof, m_gable, overhang=0.45):
        """Gabled roof with ridge running along Y (front/back triangular gables facing -Y/+Y)."""
        ox0, ox1, oy0, oy1 = x0 - overhang, x1 + overhang, y0 - overhang, y1 + overhang
        cx = 0.5 * (x0 + x1)
        rs, rn = (cx, oy0, z_eave + h_ridge), (cx, oy1, z_eave + h_ridge)
        p_sw, p_se = (ox0, oy0, z_eave - 0.16), (ox1, oy0, z_eave - 0.16)
        p_ne, p_nw = (ox1, oy1, z_eave - 0.16), (ox0, oy1, z_eave - 0.16)
        sy = (oy1 - oy0) / 3.8
        sl = math.hypot((ox1 - ox0) * 0.5, h_ridge) / 3.8
        self.quad(p_se, p_ne, rn, rs, [(0, 0), (sy, 0), (sy, sl), (0, sl)], m_roof)
        self.quad(p_nw, p_sw, rs, rn, [(0, 0), (sy, 0), (sy, sl), (0, sl)], m_roof)
        gx = (x1 - x0) / 3.8
        gh = h_ridge / 3.8
        self.tri((x0, y0, z_eave), (x1, y0, z_eave), (cx, y0, z_eave + h_ridge), [(0, 0), (gx, 0), (gx * 0.5, gh)], m_gable)
        self.tri((x1, y1, z_eave), (x0, y1, z_eave), (cx, y1, z_eave + h_ridge), [(0, 0), (gx, 0), (gx * 0.5, gh)], m_gable)

    def lamp_post(self, x, y, z, h, arm_dir, m_pole, m_lamp, dual=False):
        self.cyl((x, y, z), (x, y, z + h), 0.13, 0.08, 10, m_pole, m_pole)
        self.cyl((x, y, z), (x, y, z + 0.60), 0.20, 0.16, 10, m_pole, m_pole)
        dirs = [Vector(arm_dir).normalized()]
        if dual:
            dirs.append(-dirs[0])
        for d in dirs:
            p_tip = Vector((x, y, z + h + 0.30)) + d * 1.65
            self.beam((x, y, z + h - 0.15), p_tip, 0.08, 0.08, m_pole)
            self.beam(p_tip - d * 0.20 - Vector((0, 0, 0.08)), p_tip + d * 0.32 - Vector((0, 0, 0.08)), 0.30, 0.12, m_lamp)


def export_landmark_glb(mb, mats, obj_name, glb_stem, jpeg_q=78):
    mesh = bpy.data.meshes.new(obj_name)
    mb.bm.to_mesh(mesh)
    mb.bm.free()
    for m in mats:
        mesh.materials.append(m)
    obj = bpy.data.objects.new(obj_name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    tris = sum(max(1, len(p.vertices) - 2) for p in mesh.polygons)

    blend_path = os.path.join(MODEL_DIR, f"{glb_stem}.blend")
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
    sz_bytes = os.path.getsize(glb_path)
    mb_sz = sz_bytes / (1024.0 * 1024.0)
    print(f"[EXPORT] {glb_stem:38s}: {tris:6d} tris | {len(mats):2d} mats | {mb_sz:.2f} MB ({sz_bytes} B) -> {glb_path}")
    if mb_sz > 3.45:
        raise RuntimeError(f"{glb_stem}.glb exceeds 3.45 MiB budget ({mb_sz:.2f} MB)!")
    return tris, mb_sz
