#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Shared AAA Smooth-Shaded 3D Craft Geometry & PBR Material Toolkit for DriveSim 3.0.0.

Provides:
  - CraftFrame: orthonormal (org, fwd, rt, up) frame with safe outward-winding checks
  - CraftBuilder: welded smooth-loft mesh builder (works standalone OR inside ArchBuilder!)
  - NACA cambered airfoil wing & curved Sharklet lofter
  - Beveled aircraft/GSE tire + alloy hub wheel generator
  - Crisp PBR Principled BSDF image material builder (albedo + normal + roughness)
  - Strict GLB quality-gate auditor (<= 3.45 MiB, 0 SOF2, 0 WebP, 0 Draco, 0 Cyrillic)
"""

import os
import re
import json
import math
import struct
import bpy
import bmesh
from mathutils import Vector


class CraftFrame:
    """Local craft coordinate frame: +X forward/bow, +Y right/starboard, +Z up."""
    def __init__(self, org: Vector, heading_deg: float = 0.0):
        self.org = Vector(org)
        rad = math.radians(heading_deg)
        self.fwd = Vector((math.cos(rad), math.sin(rad), 0.0)).normalized()
        self.rt = Vector((self.fwd.y, -self.fwd.x, 0.0)).normalized()
        self.up = Vector((0.0, 0.0, 1.0))

    @classmethod
    def from_axes(cls, org: Vector, fwd: Vector, rt: Vector, up: Vector = None):
        obj = cls.__new__(cls)
        obj.org = Vector(org)
        obj.fwd = Vector(fwd).normalized()
        obj.rt = Vector(rt).normalized()
        obj.up = Vector((0.0, 0.0, 1.0)) if up is None else Vector(up).normalized()
        return obj

    def pt(self, x: float, y: float, z: float) -> Vector:
        return self.org + self.fwd * x + self.rt * y + self.up * z

    def vec(self, dx: float, dy: float, dz: float) -> Vector:
        return self.fwd * dx + self.rt * dy + self.up * dz


def naca_airfoil_pts(n_half=9, thickness=0.12, camber=0.02, p_camber=0.4):
    """
    Returns closed-loop perimeter points [(xc, zc), ...] in normalized chord [0..1]
    ordered from TE (1,0) -> upper surface -> LE (0,0) -> lower surface -> near TE.
    """
    # Cosine spacing for smooth rounded leading edge
    betas = [math.pi * i / n_half for i in range(n_half + 1)]
    xs = [0.5 * (1.0 + math.cos(b)) for b in betas]  # 1.0 (TE) -> 0.0 (LE)

    def yt(x):
        xc = max(0.0, min(1.0, x))
        return 5.0 * thickness * (
            0.2969 * math.sqrt(xc)
            - 0.1260 * xc
            - 0.3516 * xc * xc
            + 0.2843 * xc * xc * xc
            - 0.1036 * xc * xc * xc * xc
        )

    def yc(x):
        if camber <= 1e-6:
            return 0.0
        if x < p_camber:
            return camber / (p_camber * p_camber) * (2.0 * p_camber * x - x * x)
        return camber / ((1.0 - p_camber) ** 2) * ((1.0 - 2.0 * p_camber) + 2.0 * p_camber * x - x * x)

    upper = [(x, yc(x) + yt(x)) for x in xs]
    lower = [(x, yc(x) - yt(x)) for x in reversed(xs[1:-1])]
    return upper + lower


class CraftBuilder:
    """Welded smooth-normal bmesh builder compatible with both standalone scenes and ArchBuilder."""

    def __init__(self, bm=None, uv_layer=None):
        if bm is not None:
            self.bm = bm
            self.uv = uv_layer if uv_layer is not None else bm.loops.layers.uv.verify()
            self._owns_bm = False
        else:
            self.bm = bmesh.new()
            self.uv = self.bm.loops.layers.uv.new("UVMap")
            self._owns_bm = True

    def add_quad_outward(self, p0, p1, p2, p3, outward_hint, uvs, mat_idx, smooth=False):
        n = (p1 - p0).cross(p3 - p0)
        if n.dot(outward_hint) < 0.0:
            p0, p1, p2, p3 = p0, p3, p2, p1
            uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
        v0 = self.bm.verts.new(p0)
        v1 = self.bm.verts.new(p1)
        v2 = self.bm.verts.new(p2)
        v3 = self.bm.verts.new(p3)
        try:
            f = self.bm.faces.new((v0, v1, v2, v3))
        except ValueError:
            return None
        f.material_index = mat_idx
        f.smooth = smooth
        for lp, uv in zip(f.loops, uvs):
            lp[self.uv].uv = uv
        return f

    def add_tri_outward(self, p0, p1, p2, outward_hint, uvs, mat_idx, smooth=False):
        n = (p1 - p0).cross(p2 - p0)
        if n.dot(outward_hint) < 0.0:
            p1, p2 = p2, p1
            uvs = [uvs[0], uvs[2], uvs[1]]
        v0 = self.bm.verts.new(p0)
        v1 = self.bm.verts.new(p1)
        v2 = self.bm.verts.new(p2)
        try:
            f = self.bm.faces.new((v0, v1, v2))
        except ValueError:
            return None
        f.material_index = mat_idx
        f.smooth = smooth
        for lp, uv in zip(f.loops, uvs):
            lp[self.uv].uv = uv
        return f

    def add_loft_welded(self, rings_pts, rings_uvs, mat_idx, smooth=True, close_loop=True,
                        centers=None, cap_start=False, cap_end=False,
                        cap_start_uv=(0.5, 0.5), cap_end_uv=(0.5, 0.5),
                        flip_winding=False):
        """
        Lofts a multi-station smooth tubular or open surface with SHARED vertices across rings,
        producing silky-smooth interpolated normals in both Blender and glTF PBR engines.
        """
        n_rings = len(rings_pts)
        if n_rings < 2:
            return
        n_seg = len(rings_pts[0])
        v_rings = [[self.bm.verts.new(p) for p in ring] for ring in rings_pts]

        # Auto-determine consistent outward winding from the middle station if centers provided
        invert = flip_winding
        if centers is not None and n_rings >= 2:
            mid = n_rings // 2
            si = min(mid, n_rings - 2)
            c_mid = 0.5 * (centers[si] + centers[si + 1])
            votes = 0.0
            for k in range(n_seg - (0 if close_loop else 1)):
                k1 = (k + 1) % n_seg
                p00 = rings_pts[si][k]
                p01 = rings_pts[si][k1]
                p10 = rings_pts[si + 1][k]
                fc = 0.25 * (p00 + p01 + p10 + rings_pts[si + 1][k1])
                n = (p01 - p00).cross(p10 - p00)
                votes += n.dot(fc - c_mid)
            if votes < 0.0:
                invert = not invert

        seg_count = n_seg if close_loop else (n_seg - 1)
        for si in range(n_rings - 1):
            r0, r1 = v_rings[si], v_rings[si + 1]
            u0, u1 = rings_uvs[si], rings_uvs[si + 1]
            for k in range(seg_count):
                k1 = (k + 1) % n_seg
                if not invert:
                    verts = (r0[k], r0[k1], r1[k1], r1[k])
                    uvs = (u0[k], u0[k1], u1[k1], u1[k])
                else:
                    verts = (r0[k1], r0[k], r1[k], r1[k1])
                    uvs = (u0[k1], u0[k], u1[k], u1[k1])
                try:
                    f = self.bm.faces.new(verts)
                    f.material_index = mat_idx
                    f.smooth = smooth
                    for lp, uv in zip(f.loops, uvs):
                        lp[self.uv].uv = uv
                except ValueError:
                    pass

        if cap_start:
            # Duplicate cap ring verts so hard crease stays crisp between wall and flat end cap
            pts = rings_pts[0]
            c_pt = sum(pts, Vector((0, 0, 0))) / len(pts)
            axis_out = (pts[0] - rings_pts[1][0]) if centers is None else (centers[0] - centers[1])
            vc = self.bm.verts.new(c_pt)
            cv = [self.bm.verts.new(p) for p in pts]
            for k in range(n_seg):
                k1 = (k + 1) % n_seg
                p0, p1 = pts[k], pts[k1]
                n = (p0 - c_pt).cross(p1 - c_pt)
                tri = (vc, cv[k], cv[k1]) if n.dot(axis_out) >= 0 else (vc, cv[k1], cv[k])
                try:
                    f = self.bm.faces.new(tri)
                    f.material_index = mat_idx
                    f.smooth = False
                    for lp in f.loops:
                        lp[self.uv].uv = cap_start_uv
                except ValueError:
                    pass

        if cap_end:
            pts = rings_pts[-1]
            c_pt = sum(pts, Vector((0, 0, 0))) / len(pts)
            axis_out = (pts[0] - rings_pts[-2][0]) if centers is None else (centers[-1] - centers[-2])
            vc = self.bm.verts.new(c_pt)
            cv = [self.bm.verts.new(p) for p in pts]
            for k in range(n_seg):
                k1 = (k + 1) % n_seg
                p0, p1 = pts[k], pts[k1]
                n = (p0 - c_pt).cross(p1 - c_pt)
                tri = (vc, cv[k], cv[k1]) if n.dot(axis_out) >= 0 else (vc, cv[k1], cv[k])
                try:
                    f = self.bm.faces.new(tri)
                    f.material_index = mat_idx
                    f.smooth = False
                    for lp in f.loops:
                        lp[self.uv].uv = cap_end_uv
                except ValueError:
                    pass

    def add_smooth_cyl(self, p0: Vector, p1: Vector, r0: float, r1: float, segs: int,
                       mat_idx: int, uv_box=(0.0, 0.0, 1.0, 1.0), cap0=True, cap1=True,
                       smooth=True, radial_cap_uv=False):
        axis = p1 - p0
        L = axis.length
        if L < 1e-6:
            return
        t = axis / L
        ref = Vector((1, 0, 0)) if abs(t.x) < 0.85 else Vector((0, 1, 0))
        bx = (ref - t * ref.dot(t)).normalized()
        by = t.cross(bx).normalized()
        u0, v0, u1, v1 = uv_box

        ring0, ring1 = [], []
        uvs0, uvs1 = [], []
        for s in range(segs):
            ang = 2.0 * math.pi * s / segs
            d = bx * math.cos(ang) + by * math.sin(ang)
            ring0.append(p0 + d * r0)
            ring1.append(p1 + d * r1)
            f = s / segs
            uvs0.append((u0 + (u1 - u0) * f, v0))
            uvs1.append((u0 + (u1 - u0) * f, v1))

        # Welded barrel with seam duplicated so UVs wrap cleanly from u0 -> u1 without stretch
        v_r0 = [self.bm.verts.new(p) for p in ring0]
        v_r1 = [self.bm.verts.new(p) for p in ring1]
        for s in range(segs):
            sn = (s + 1) % segs
            ua = u0 + (u1 - u0) * (s / segs)
            ub = u0 + (u1 - u0) * ((s + 1) / segs)
            try:
                f = self.bm.faces.new((v_r0[s], v_r0[sn], v_r1[sn], v_r1[s]))
                f.material_index = mat_idx
                f.smooth = smooth
                for lp, uv in zip(f.loops, [(ua, v0), (ub, v0), (ub, v1), (ua, v1)]):
                    lp[self.uv].uv = uv
            except ValueError:
                pass

        uc, vc_uv = 0.5 * (u0 + u1), 0.5 * (v0 + v1)
        ru, rv = 0.48 * (u1 - u0), 0.48 * (v1 - v0)
        for do_cap, ring_c, ctr, out_dir in [(cap0, ring0, p0, -t), (cap1, ring1, p1, t)]:
            if not do_cap:
                continue
            vc_v = self.bm.verts.new(ctr)
            cv = [self.bm.verts.new(p) for p in ring_c]
            for s in range(segs):
                sn = (s + 1) % segs
                p_a, p_b = ring_c[s], ring_c[sn]
                a0 = 2.0 * math.pi * s / segs
                a1 = 2.0 * math.pi * (s + 1) / segs
                if radial_cap_uv:
                    uv_c = (uc, vc_uv)
                    uv_a = (uc + math.cos(a0) * ru, vc_uv + math.sin(a0) * rv)
                    uv_b = (uc + math.cos(a1) * ru, vc_uv + math.sin(a1) * rv)
                else:
                    uv_c = uv_a = uv_b = (uc, vc_uv)
                n = (p_a - ctr).cross(p_b - ctr)
                if n.dot(out_dir) >= 0:
                    tri, uvs = (vc_v, cv[s], cv[sn]), (uv_c, uv_a, uv_b)
                else:
                    tri, uvs = (vc_v, cv[sn], cv[s]), (uv_c, uv_b, uv_a)
                try:
                    f = self.bm.faces.new(tri)
                    f.material_index = mat_idx
                    f.smooth = False
                    for lp, uv in zip(f.loops, uvs):
                        lp[self.uv].uv = uv
                except ValueError:
                    pass

    def add_box_uv(self, fr: CraftFrame, x0, x1, y0, y1, z0, z1, mat_idx,
                   uv_box=(0.0, 0.0, 1.0, 1.0), face_uvs=None, skip_faces=()):
        """Crisp flat-shaded oriented box with exact per-face UV region mapping."""
        p = lambda x, y, z: fr.pt(x, y, z)
        u0, v0, u1, v1 = uv_box
        def get_uv(fname):
            b = face_uvs.get(fname, uv_box) if face_uvs else uv_box
            return [(b[0], b[1]), (b[2], b[1]), (b[2], b[3]), (b[0], b[3])]

        faces = [
            ("front",  p(x1, y0, z0), p(x1, y1, z0), p(x1, y1, z1), p(x1, y0, z1),  fr.fwd),
            ("back",   p(x0, y1, z0), p(x0, y0, z0), p(x0, y0, z1), p(x0, y1, z1), -fr.fwd),
            ("right",  p(x0, y1, z0), p(x1, y1, z0), p(x1, y1, z1), p(x0, y1, z1),  fr.rt),
            ("left",   p(x1, y0, z0), p(x0, y0, z0), p(x0, y0, z1), p(x1, y0, z1), -fr.rt),
            ("top",    p(x0, y0, z1), p(x1, y0, z1), p(x1, y1, z1), p(x0, y1, z1),  fr.up),
            ("bottom", p(x0, y1, z0), p(x1, y1, z0), p(x1, y0, z0), p(x0, y0, z0), -fr.up),
        ]
        for fname, a, b, c, d, hint in faces:
            if fname in skip_faces:
                continue
            self.add_quad_outward(a, b, c, d, hint, get_uv(fname), mat_idx, smooth=False)

    def add_beveled_wheel(self, center: Vector, axle_dir: Vector, radius: float, half_w: float,
                          segs: int, mat_idx: int, uv_hub=(0.51, 0.01, 0.99, 0.49)):
        """Beveled rubber tire with rounded shoulders & radially mapped multi-spoke silver alloy rim."""
        ax = axle_dir.normalized()
        ref = Vector((1, 0, 0)) if abs(ax.x) < 0.85 else Vector((0, 0, 1))
        bx = (ref - ax * ref.dot(ax)).normalized()
        by = ax.cross(bx).normalized()

        # Tire cross-section profile along axle: (offset_along_ax, radial_scale)
        prof = [
            (-half_w * 0.92, 0.52),
            (-half_w * 1.00, 0.78),
            (-half_w * 0.92, 0.96),
            (-half_w * 0.62, 1.00),
            ( half_w * 0.62, 1.00),
            ( half_w * 0.92, 0.96),
            ( half_w * 1.00, 0.78),
            ( half_w * 0.92, 0.52),
        ]
        u0, v0, u1, v1 = uv_hub
        uc, vc = 0.5 * (u0 + u1), 0.5 * (v0 + v1)
        # Map tire tread dark perimeter ring (radius ~0.46 of UV box)
        rings_pts, rings_uvs, ctrs = [], [], []
        for off_a, r_s in prof:
            c = center + ax * off_a
            ctrs.append(c)
            rp, ru = [], []
            for s in range(segs):
                ang = 2.0 * math.pi * s / segs
                d = bx * math.cos(ang) + by * math.sin(ang)
                rp.append(c + d * (radius * r_s))
                # Map outer rubber sidewall/tread near edge of tire UV region
                rad_uv = 0.46 * (u1 - u0) * (0.55 + 0.42 * r_s)
                ru.append((uc + math.cos(ang) * rad_uv, vc + math.sin(ang) * rad_uv))
            rings_pts.append(rp)
            rings_uvs.append(ru)
        self.add_loft_welded(rings_pts, rings_uvs, mat_idx, smooth=True, close_loop=True, centers=ctrs)

        # Recessed silver alloy wheel hub caps on both outer faces (mapped radially to hub center!)
        r_hub = radius * 0.52
        rad_uv_hub = 0.25 * (u1 - u0)
        for side_s in (-1.0, 1.0):
            c_face = center + ax * (side_s * half_w * 0.80)
            vc_v = self.bm.verts.new(c_face)
            rim_pts = [c_face + (bx * math.cos(2.0 * math.pi * s / segs) + by * math.sin(2.0 * math.pi * s / segs)) * r_hub for s in range(segs)]
            rim_v = [self.bm.verts.new(p) for p in rim_pts]
            for s in range(segs):
                sn = (s + 1) % segs
                a0 = 2.0 * math.pi * s / segs
                a1 = 2.0 * math.pi * (s + 1) / segs
                uva = (uc + math.cos(a0) * rad_uv_hub, vc + math.sin(a0) * rad_uv_hub)
                uvb = (uc + math.cos(a1) * rad_uv_hub, vc + math.sin(a1) * rad_uv_hub)
                n = (rim_pts[s] - c_face).cross(rim_pts[sn] - c_face)
                if n.dot(ax * side_s) >= 0:
                    tri, uvs = (vc_v, rim_v[s], rim_v[sn]), ((uc, vc), uva, uvb)
                else:
                    tri, uvs = (vc_v, rim_v[sn], rim_v[s]), ((uc, vc), uvb, uva)
                try:
                    f = self.bm.faces.new(tri)
                    f.material_index = mat_idx
                    f.smooth = False
                    for lp, uv in zip(f.loops, uvs):
                        lp[self.uv].uv = uv
                except ValueError:
                    pass

    def add_airfoil_wing(self, fr: CraftFrame, stations, mat_idx,
                         uv_box=(0.505, 0.505, 0.995, 0.995),
                         n_half=8, thickness=0.125, camber=0.022,
                         cap_tip=True):
        """
        Lofts a multi-station smooth NACA cambered airfoil surface (wing, horizontal stabilizer,
        or vertical fin).
        Each station is a dict:
          {"le": Vector_in_frame, "chord": float, "thick_scale": float,
           "chord_dir": Vector (default -fwd), "thick_dir": Vector (default +up), "span_t": float}
        """
        u0, v0, u1, v1 = uv_box
        af_base = naca_airfoil_pts(n_half=n_half, thickness=thickness, camber=camber)
        rings_pts, rings_uvs, ctrs = [], [], []
        for st in stations:
            le = st["le"]
            ch = st["chord"]
            ts = st.get("thick_scale", 1.0)
            cdir = st.get("chord_dir", -fr.fwd).normalized()
            tdir = st.get("thick_dir", fr.up).normalized()
            sp_t = st.get("span_t", 0.0)
            pts, uvs = [], []
            for xc, zc in af_base:
                pts.append(le + cdir * (xc * ch) + tdir * (zc * ch * ts))
                # u along span (root->tip), v along chord (TE=v0 -> LE=v1)
                uvs.append((u0 + (u1 - u0) * sp_t, v0 + (v1 - v0) * (1.0 - xc)))
            rings_pts.append(pts)
            rings_uvs.append(uvs)
            ctrs.append(le + cdir * (0.45 * ch))

        self.add_loft_welded(rings_pts, rings_uvs, mat_idx, smooth=True, close_loop=True,
                             centers=ctrs, cap_start=False, cap_end=cap_tip,
                             cap_end_uv=(u1 - 0.02 * (u1 - u0), 0.5 * (v0 + v1)))


def make_pbr_image_mat(name, diff_path, nor_path=None, rough_path=None,
                       roughness=0.38, metallic=0.08, spec=0.55,
                       normal_strength=0.9, double_sided=False, alpha=1.0):
    """Creates a clean packed PBR Principled BSDF material using baseline JPEG maps."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.use_backface_culling = not double_sided
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    bsdf = nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec
    if alpha < 0.999 and "Alpha" in bsdf.inputs:
        bsdf.inputs["Alpha"].default_value = alpha
        if hasattr(mat, "blend_method"):
            mat.blend_method = "BLEND"

    if diff_path and os.path.exists(diff_path):
        t_diff = nodes.new("ShaderNodeTexImage")
        t_diff.image = bpy.data.images.load(diff_path, check_existing=True)
        t_diff.image.pack()
        links.new(t_diff.outputs["Color"], bsdf.inputs["Base Color"])

    if nor_path and os.path.exists(nor_path):
        t_nor = nodes.new("ShaderNodeTexImage")
        t_nor.image = bpy.data.images.load(nor_path, check_existing=True)
        t_nor.image.colorspace_settings.name = "Non-Color"
        t_nor.image.pack()
        n_map = nodes.new("ShaderNodeNormalMap")
        n_map.inputs["Strength"].default_value = normal_strength
        links.new(t_nor.outputs["Color"], n_map.inputs["Color"])
        links.new(n_map.outputs["Normal"], bsdf.inputs["Normal"])

    if rough_path and os.path.exists(rough_path):
        t_rgh = nodes.new("ShaderNodeTexImage")
        t_rgh.image = bpy.data.images.load(rough_path, check_existing=True)
        t_rgh.image.colorspace_settings.name = "Non-Color"
        t_rgh.image.pack()
        links.new(t_rgh.outputs["Color"], bsdf.inputs["Roughness"])

    return mat


def make_pbr_solid_mat(name, rgb, roughness=0.40, metallic=0.10, spec=0.50,
                       double_sided=False, alpha=1.0, emission=None, emission_strength=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.use_backface_culling = not double_sided
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec
    if alpha < 0.999 and "Alpha" in bsdf.inputs:
        bsdf.inputs["Alpha"].default_value = alpha
        if hasattr(mat, "blend_method"):
            mat.blend_method = "BLEND"
    if emission is not None and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat


def export_craft_glb(cb: CraftBuilder, mats, obj_name: str, glb_path: str, blend_path: str = None):
    """Exports a CraftBuilder bmesh cleanly to GLB with baseline JPEG textures (0 WebP, 0 Draco)."""
    mesh = bpy.data.meshes.new(obj_name + "_Mesh")
    cb.bm.to_mesh(mesh)
    if cb._owns_bm:
        cb.bm.free()

    used = sorted({p.material_index for p in mesh.polygons})
    remap = {old: new for new, old in enumerate(used)}
    for idx in used:
        mesh.materials.append(mats[idx])
    for p in mesh.polygons:
        p.material_index = remap[p.material_index]
    mesh.update()

    tris = sum(len(p.vertices) - 2 for p in mesh.polygons)
    obj = bpy.data.objects.new(obj_name, mesh)
    bpy.context.collection.objects.link(obj)

    if blend_path:
        os.makedirs(os.path.dirname(blend_path), exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=blend_path)

    os.makedirs(os.path.dirname(glb_path), exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.gltf(
        filepath=glb_path,
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_apply=True,
    )
    return tris, len(mesh.materials)


def verify_glb_quality(glb_path: str, max_mib: float = 3.45):
    """Strict DriveSim 3.0.0 GLB quality gate verification."""
    data = open(glb_path, "rb").read()
    size_mib = len(data) / (1024.0 * 1024.0)
    assert data[:4] == b"glTF", f"Not a valid GLB: {glb_path}"
    jlen = struct.unpack("<I", data[12:16])[0]
    jbytes = data[20:20 + jlen]
    jstr = jbytes.decode("utf-8")
    j = json.loads(jstr)

    # Extract BIN chunk
    bin_off = 20 + jlen
    bin_len = struct.unpack("<I", data[bin_off:bin_off + 4])[0]
    bin_data = data[bin_off + 8:bin_off + 8 + bin_len]

    sof2_imgs = []
    webp_imgs = []
    for idx, im in enumerate(j.get("images", [])):
        mime = im.get("mimeType", "")
        if "webp" in mime.lower():
            webp_imgs.append(im.get("name", f"img_{idx}"))
        bv_idx = im.get("bufferView")
        if bv_idx is not None:
            bv = j["bufferViews"][bv_idx]
            off = bv.get("byteOffset", 0)
            ln = bv["byteLength"]
            raw = bin_data[off:off + ln]
            if b"\xff\xc2" in raw and ("jpeg" in mime.lower() or raw[:2] == b"\xff\xd8"):
                sof2_imgs.append(im.get("name", f"img_{idx}"))

    draco = "KHR_draco_mesh_compression" in j.get("extensionsUsed", []) or "KHR_draco_mesh_compression" in j.get("extensionsRequired", [])
    cyrillic = bool(re.search(r"[\u0400-\u04FF]", jstr))
    tris = 0
    for m in j.get("meshes", []):
        for prim in m.get("primitives", []):
            if "indices" in prim:
                tris += j["accessors"][prim["indices"]]["count"] // 3
            elif "POSITION" in prim.get("attributes", {}):
                tris += j["accessors"][prim["attributes"]["POSITION"]]["count"] // 3

    ok = (size_mib <= max_mib) and (not sof2_imgs) and (not webp_imgs) and (not draco) and (not cyrillic)
    res = {
        "path": glb_path,
        "mib": round(size_mib, 3),
        "tris": tris,
        "mats": len(j.get("materials", [])),
        "images": len(j.get("images", [])),
        "sof2": len(sof2_imgs),
        "webp": len(webp_imgs),
        "draco": draco,
        "cyrillic": cyrillic,
        "ok": ok,
    }
    print(f"[GLB-GATE] {'PASS' if ok else 'FAIL'} | {os.path.basename(glb_path):36s} | "
          f"{size_mib:.3f} MiB | {tris:6d} tris | {res['mats']:2d} mats | {res['images']:2d} imgs | "
          f"SOF2={res['sof2']} WebP={res['webp']} Draco={draco} Cyr={cyrillic}")
    if not ok:
        raise RuntimeError(f"GLB quality gate FAILED for {glb_path}: {res}")
    return res
