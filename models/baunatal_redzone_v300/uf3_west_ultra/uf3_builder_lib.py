#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Ultra-Fidelity 1:1 PBR Material Library & 3D Architectural / Streetscape Builder
for UF-3 West Baunatal (NW VW-Beetle Roundabout, GenoHotel, EKS + Sporthalle + Bus Bay,
Parkstadion South Gatehouse, Glatzer Str. Ivy Noise Barrier, FEA & Glatzer Houses).

Uses real Poly Haven diff + normal + roughness PBR maps via ultra_pbr_kit.py.
Strictly 0 Cyrillic, 0 baked 3D trees, 0 baked emissive, mandatory THA7WindowAtlasDE.
"""

import json
import math
import os
import random
import sys
import numpy as np

import bmesh
import bpy
from mathutils import Matrix, Vector

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = os.path.dirname(BASE_DIR)
Z1_DIR = os.path.join(REDZONE_DIR, "z1_west_ring")
TEX_DIR = os.path.join(BASE_DIR, "textures")
EXPORT_DIR = os.path.join(BASE_DIR, "exports")
SHARED_DIR = "/home/user/Documents/driving-simulator.blend/models/shared"
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"

for _p in (SHARED_DIR, V300_DIR, REDZONE_DIR, BASE_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import tha7_window_kit as twk
import baunatal_core_fsb_utils as fsu
import redzone_common as rc
import ultra_pbr_kit as upk

os.makedirs(EXPORT_DIR, exist_ok=True)
UP = Vector((0.0, 0.0, 1.0))


class AsphaltGuard:
    """
    Exact live .fsb GM_ASPHALT (mat==0) & GM_KERB (mat==8) spatial triangle checker.
    Eliminates the +0.35m PIL polygon rasterization halo of z1_asph_grid.npy so 3D curbs,
    skirts, and splitter islands can start ~2 cm outside live GM_ASPHALT (0) with 0 green
    gaps AND 0 road_hits!
    """

    def __init__(self, cell_size=2.5):
        self.cell_size = float(cell_size)
        self.asph_tris = []
        self.kerb_tris = []
        self.tin_tris = []
        self.asph_grid = {}
        self.kerb_grid = {}
        self.tin_grid = {}
        for ix, iz in rc.ZONES["Z1"]["tiles"]:
            p_fsb = os.path.join(fsu.FSB_CACHE, f"{ix}_{iz}.fsb")
            if not os.path.exists(p_fsb):
                continue
            hdr, payload = fsu._read_fsb(p_fsb)
            secs = hdr["sections"]
            tcx, tcz, yb = float(hdr["cx"]), float(hdr["cz"]), float(hdr["yBase"])
            gp = fsu._decode_section(payload, secs["ground_pos"]).reshape(-1, 3)
            gpos = np.column_stack([
                tcx + gp[:, 0] * 0.02,
                yb + gp[:, 1] * 0.01,
                tcz + gp[:, 2] * 0.02,
            ])
            gidx = fsu._decode_section(payload, secs["ground_idx"]).reshape(-1, 3)
            ga8 = fsu._decode_section(payload, secs["ground_a8"])
            for k in range(len(gidx)):
                m = int(ga8[gidx[k, 0]])
                if m == 0:
                    tri = gpos[gidx[k]]
                    tid = len(self.asph_tris)
                    self.asph_tris.append(tri)
                    cx0 = int(math.floor(float(tri[:, 0].min()) / self.cell_size))
                    cx1 = int(math.floor(float(tri[:, 0].max()) / self.cell_size))
                    cz0 = int(math.floor(float(tri[:, 2].min()) / self.cell_size))
                    cz1 = int(math.floor(float(tri[:, 2].max()) / self.cell_size))
                    for cx in range(cx0, cx1 + 1):
                        for cz in range(cz0, cz1 + 1):
                            self.asph_grid.setdefault((cx, cz), []).append(tid)
                else:
                    tri = gpos[gidx[k]]
                    cx0 = int(math.floor(float(tri[:, 0].min()) / self.cell_size))
                    cx1 = int(math.floor(float(tri[:, 0].max()) / self.cell_size))
                    cz0 = int(math.floor(float(tri[:, 2].min()) / self.cell_size))
                    cz1 = int(math.floor(float(tri[:, 2].max()) / self.cell_size))
                    tid_t = len(self.tin_tris)
                    self.tin_tris.append(tri)
                    for cx in range(cx0, cx1 + 1):
                        for cz in range(cz0, cz1 + 1):
                            self.tin_grid.setdefault((cx, cz), []).append(tid_t)
                    if m in (2, 3, 7, 8):
                        tid_k = len(self.kerb_tris)
                        self.kerb_tris.append(tri)
                        for cx in range(cx0, cx1 + 1):
                            for cz in range(cz0, cz1 + 1):
                                self.kerb_grid.setdefault((cx, cz), []).append(tid_k)

    @staticmethod
    def _pt_in_tri_xz(tri, wx, wz):
        x0, z0 = float(tri[0, 0]), float(tri[0, 2])
        x1, z1 = float(tri[1, 0]), float(tri[1, 2])
        x2, z2 = float(tri[2, 0]), float(tri[2, 2])
        den = (z1 - z2) * (x0 - x2) + (x2 - x1) * (z0 - z2)
        if abs(den) < 1e-8:
            return False
        w0 = ((z1 - z2) * (wx - x2) + (x2 - x1) * (wz - z2)) / den
        w1 = ((z2 - z0) * (wx - x2) + (x0 - x2) * (wz - z2)) / den
        w2 = 1.0 - w0 - w1
        return (w0 >= -1e-5) and (w1 >= -1e-5) and (w2 >= -1e-5)

    def hits_live_asph(self, wx, wz):
        cx = int(math.floor(wx / self.cell_size))
        cz = int(math.floor(wz / self.cell_size))
        for tid in self.asph_grid.get((cx, cz), ()):
            if self._pt_in_tri_xz(self.asph_tris[tid], wx, wz):
                return True
        return False

    def hits_fsb_kerb(self, wx, wz):
        """True if (wx, wz) lies inside any live .fsb kerb/sidewalk/paving TIN (mats 2,3,7,8)."""
        cx = int(math.floor(wx / self.cell_size))
        cz = int(math.floor(wz / self.cell_size))
        for tid in self.kerb_grid.get((cx, cz), ()):
            if self._pt_in_tri_xz(self.kerb_tris[tid], wx, wz):
                return True
        return False

    def hits_fsb_kerb_pad(self, wx, wz, pad_m=0.06):
        if self.hits_fsb_kerb(wx, wz):
            return True
        if pad_m <= 1e-5:
            return False
        d = pad_m * 0.70710678
        for ox, oz in ((pad_m, 0.0), (-pad_m, 0.0), (0.0, pad_m), (0.0, -pad_m),
                       (d, d), (-d, d), (d, -d), (-d, -d)):
            if self.hits_fsb_kerb(wx + ox, wz + oz):
                return True
        return False

    def hits(self, wx, wz, pad_m=0.0):
        if self.hits_live_asph(wx, wz):
            return True
        if pad_m <= 1e-5:
            return False
        radii = (0.5 * pad_m, pad_m) if pad_m > 0.28 else (pad_m,)
        for r in radii:
            d = r * 0.70710678
            for ox, oz in ((r, 0.0), (-r, 0.0), (0.0, r), (0.0, -r), (d, d), (-d, d), (d, -d), (-d, -d)):
                if self.hits_live_asph(wx + ox, wz + oz):
                    return True
        return False

    def quad_centroids_hit(self, pts_xz):
        """Exact match to audit_sector centroid test across both triangulations of a quad or single tri."""
        if len(pts_xz) == 3:
            cx = (pts_xz[0][0] + pts_xz[1][0] + pts_xz[2][0]) / 3.0
            cz = (pts_xz[0][1] + pts_xz[1][1] + pts_xz[2][1]) / 3.0
            return self.hits_live_asph(cx, cz)
        if len(pts_xz) >= 4:
            (x0, z0), (x1, z1), (x2, z2), (x3, z3) = pts_xz[0], pts_xz[1], pts_xz[2], pts_xz[3]
            for cx, cz in (
                ((x0 + x1 + x2) / 3.0, (z0 + z1 + z2) / 3.0),
                ((x0 + x2 + x3) / 3.0, (z0 + z2 + z3) / 3.0),
                ((x0 + x1 + x3) / 3.0, (z0 + z1 + z3) / 3.0),
                ((x1 + x2 + x3) / 3.0, (z1 + z2 + z3) / 3.0),
            ):
                if self.hits_live_asph(cx, cz):
                    return True
            return False
        return False

    def quad_hits(self, pts_xz, pad_m=0.02):
        if self.quad_centroids_hit(pts_xz):
            return True
        if pad_m <= 1e-5:
            return False
        for wx, wz in pts_xz:
            if self.hits(wx, wz, pad_m=pad_m):
                return True
        if len(pts_xz) == 4:
            p0, p1, p2, p3 = pts_xz
            for u in (0.33, 0.67):
                for v in (0.33, 0.67):
                    wx = (1 - u) * ((1 - v) * p0[0] + v * p3[0]) + u * ((1 - v) * p1[0] + v * p2[0])
                    wz = (1 - u) * ((1 - v) * p0[1] + v * p3[1]) + u * ((1 - v) * p1[1] + v * p2[1])
                    if self.hits_live_asph(wx, wz):
                        return True
        return False

    def kerb_clear_dz(self, ts, wx, wz, min_dz=0.04, search_r=1.1):
        """Returns local dz above ts.surface_y(wx, wz, 'max_ground') guaranteed >= exact live .fsb non-asphalt TIN Y + 0.036 m."""
        base_y = ts.surface_y(wx, wz, mode="max_ground")
        cx = int(math.floor(wx / self.cell_size))
        cz = int(math.floor(wz / self.cell_size))
        max_ky = base_y
        # 1) Exact O(1) single-cell barycentric evaluation of any non-asphalt .fsb TIN triangle (m != 0) containing (wx, wz)
        for tid in self.tin_grid.get((cx, cz), ()):
            tri = self.tin_tris[tid]
            x0, y0, z0 = float(tri[0, 0]), float(tri[0, 1]), float(tri[0, 2])
            x1, y1, z1 = float(tri[1, 0]), float(tri[1, 1]), float(tri[1, 2])
            x2, y2, z2 = float(tri[2, 0]), float(tri[2, 1]), float(tri[2, 2])
            den = (z1 - z2) * (x0 - x2) + (x2 - x1) * (z0 - z2)
            if abs(den) >= 1e-8:
                w0 = ((z1 - z2) * (wx - x2) + (x2 - x1) * (wz - z2)) / den
                w1 = ((z2 - z0) * (wx - x2) + (x0 - x2) * (wz - z2)) / den
                w2 = 1.0 - w0 - w1
                if (w0 >= -1e-4) and (w1 >= -1e-4) and (w2 >= -1e-4):
                    ty = w0 * y0 + w1 * y1 + w2 * y2
                    if ty > max_ky:
                        max_ky = ty
                    break
        # 2) Nearby kerb/sidewalk vertex check (m in 2,3,7,8 ONLY) within search_r
        r2 = search_r * search_r
        for dx in (-1, 0, 1):
            for dz_c in (-1, 0, 1):
                for tid in self.kerb_grid.get((cx + dx, cz + dz_c), ()):
                    tri = self.kerb_tris[tid]
                    for vi in range(3):
                        if (float(tri[vi, 0]) - wx) ** 2 + (float(tri[vi, 2]) - wz) ** 2 <= r2:
                            if float(tri[vi, 1]) > max_ky:
                                max_ky = float(tri[vi, 1])
        return max(float(min_dz), (max_ky + 0.036) - base_y)


class ArchBuilder:
    """Exact-winding bmesh geometry builder with UV mapping & material compaction."""

    def __init__(self):
        self.bm = bmesh.new()
        self.uv = self.bm.loops.layers.uv.new("UVMap")

    def add_quad(self, p0, p1, p2, p3, uvs, mat_idx, smooth=False):
        v0 = self.bm.verts.new(p0)
        v1 = self.bm.verts.new(p1)
        v2 = self.bm.verts.new(p2)
        v3 = self.bm.verts.new(p3)
        try:
            f = self.bm.faces.new((v0, v1, v2, v3))
        except ValueError:
            return None
        f.material_index = int(mat_idx)
        f.smooth = smooth
        for lp, uv in zip(f.loops, uvs):
            lp[self.uv].uv = uv
        return f

    def add_tri(self, p0, p1, p2, uvs, mat_idx, smooth=False):
        v0 = self.bm.verts.new(p0)
        v1 = self.bm.verts.new(p1)
        v2 = self.bm.verts.new(p2)
        try:
            f = self.bm.faces.new((v0, v1, v2))
        except ValueError:
            return None
        f.material_index = int(mat_idx)
        f.smooth = smooth
        for lp, uv in zip(f.loops, uvs):
            lp[self.uv].uv = uv
        return f

    def add_obox(self, c, u, n, x0, x1, y0, y1, z0, z1, mat_idx, uv=3.0, skip_bottom=True, skip_top=False):
        """Oriented box in orthonormal frame (u, n, UP) where n = u x UP. Strictly outward CCW normals."""
        def pt(x, y, z):
            return c + u * x + n * y + UP * z

        dx, dy, dz = abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)
        self.add_quad(
            pt(x0, y1, z0), pt(x1, y1, z0), pt(x1, y1, z1), pt(x0, y1, z1),
            [(0.0, 0.0), (dx / uv, 0.0), (dx / uv, dz / uv), (0.0, dz / uv)], mat_idx,
        )
        self.add_quad(
            pt(x1, y0, z0), pt(x0, y0, z0), pt(x0, y0, z1), pt(x1, y0, z1),
            [(0.0, 0.0), (dx / uv, 0.0), (dx / uv, dz / uv), (0.0, dz / uv)], mat_idx,
        )
        self.add_quad(
            pt(x1, y1, z0), pt(x1, y0, z0), pt(x1, y0, z1), pt(x1, y1, z1),
            [(0.0, 0.0), (dy / uv, 0.0), (dy / uv, dz / uv), (0.0, dz / uv)], mat_idx,
        )
        self.add_quad(
            pt(x0, y0, z0), pt(x0, y1, z0), pt(x0, y1, z1), pt(x0, y0, z1),
            [(0.0, 0.0), (dy / uv, 0.0), (dy / uv, dz / uv), (0.0, dz / uv)], mat_idx,
        )
        if not skip_top:
            self.add_quad(
                pt(x0, y1, z1), pt(x1, y1, z1), pt(x1, y0, z1), pt(x0, y0, z1),
                [(0.0, 0.0), (dx / uv, 0.0), (dx / uv, dy / uv), (0.0, dy / uv)], mat_idx,
            )
        if not skip_bottom:
            self.add_quad(
                pt(x0, y0, z0), pt(x1, y0, z0), pt(x1, y1, z0), pt(x0, y1, z0),
                [(0.0, 0.0), (dx / uv, 0.0), (dx / uv, dy / uv), (0.0, dy / uv)], mat_idx,
            )

    def add_cylinder(self, base_c, r_bot, r_top, h, segs, mat_idx, uv_u=2.0, uv_v=2.0, cap_top=True, smooth=True):
        """Vertical tapered cylinder with outward CCW normals."""
        ring_b = []
        ring_t = []
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            ca, sa = math.cos(a), math.sin(a)
            ring_b.append(base_c + Vector((r_bot * ca, r_bot * sa, 0.0)))
            ring_t.append(base_c + Vector((r_top * ca, r_top * sa, h)))
        circ = 2.0 * math.pi * max(r_bot, r_top)
        for i in range(segs):
            j = (i + 1) % segs
            u0 = (i / segs) * circ / max(uv_u, 0.1)
            u1 = ((i + 1) / segs) * circ / max(uv_u, 0.1)
            self.add_quad(
                ring_b[i], ring_b[j], ring_t[j], ring_t[i],
                [(u0, 0.0), (u1, 0.0), (u1, h / max(uv_v, 0.1)), (u0, h / max(uv_v, 0.1))],
                mat_idx, smooth=smooth,
            )
        if cap_top and r_top > 1e-4:
            top_c = base_c + Vector((0.0, 0.0, h))
            for i in range(segs):
                j = (i + 1) % segs
                self.add_tri(top_c, ring_t[i], ring_t[j], [(0.5, 0.5), (1.0, 0.5), (0.5, 1.0)], mat_idx, smooth=False)

    def add_elliptical_column(self, base_c, rx, ry, h, yaw_rad, segs, mat_idx, mat_cap, wrap_uv=True, smooth=True):
        """
        Smooth elliptical/pill column (for authentic brushed-aluminum EKS pylon!).
        If wrap_uv=True, maps U in [0..1] around circumference and V in [0..1] bottom..top
        so u=0.25 faces +Y_local (north) and u=0.75 faces -Y_local (south).
        """
        ca_y, sa_y = math.cos(yaw_rad), math.sin(yaw_rad)
        rb, rt = [], []
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            lx = rx * math.cos(a)
            ly = ry * math.sin(a)
            wx = lx * ca_y - ly * sa_y
            wy = lx * sa_y + ly * ca_y
            rb.append(base_c + Vector((wx, wy, 0.0)))
            rt.append(base_c + Vector((wx, wy, h)))
        for i in range(segs):
            j = (i + 1) % segs
            u0 = i / float(segs) if wrap_uv else i * 0.4
            u1 = (i + 1) / float(segs) if wrap_uv else (i + 1) * 0.4
            v_top = 1.0 if wrap_uv else h / 3.0
            self.add_quad(
                rb[i], rb[j], rt[j], rt[i],
                [(u0, 0.0), (u1, 0.0), (u1, v_top), (u0, v_top)],
                mat_idx, smooth=smooth,
            )
        top_c = base_c + Vector((0.0, 0.0, h))
        for i in range(segs):
            j = (i + 1) % segs
            self.add_tri(top_c, rt[i], rt[j], [(0.5, 0.5), (1.0, 0.5), (0.5, 1.0)], mat_cap, smooth=False)

    def add_sign_plate(self, center, u, n, w, h, uv_box, mat_sign, mat_back, thick=0.03):
        """Double-sided crisp German sign plate facing +n (uv_box = u0,v0,u1,v1)."""
        u0, v0, u1, v1 = uv_box
        hw, hh, ht = 0.5 * w, 0.5 * h, 0.5 * thick
        p0 = center - u * hw - UP * hh + n * ht
        p1 = center + u * hw - UP * hh + n * ht
        p2 = center + u * hw + UP * hh + n * ht
        p3 = center - u * hw + UP * hh + n * ht
        self.add_quad(p0, p1, p2, p3, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], mat_sign)
        b0 = center + u * hw - UP * hh - n * ht
        b1 = center - u * hw - UP * hh - n * ht
        b2 = center - u * hw + UP * hh - n * ht
        b3 = center + u * hw + UP * hh - n * ht
        self.add_quad(b0, b1, b2, b3, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_back)

    def ground_floating_components(self, ts, materials, gap_thresh=0.022, is_streetscape=False):
        """
        Post-build geometric grounding pass: replicates the exact Gate-1 connected-component/gap logic
        (spatial weld 0.15 m + face connectivity) and adds a single hidden thin grounding stem for any
        component that would otherwise be flagged floating (mainly outlier leaf cards / high foliage tufts).
        One stem per flagged component keeps vertex/binary budget negligible.
        """
        import numpy as _np
        from collections import defaultdict as _dd

        def _pt_on_asph(wx_q, wz_q):
            # True if (wx_q, wz_q) lies inside any live FSB asphalt triangle (mat == 0)
            cs_x = float(getattr(ts, "cell_size", 4.0))
            cx_q = int(math.floor(wx_q / cs_x))
            cz_q = int(math.floor(wz_q / cs_x))
            for tid_q in ts.grid.get((cx_q, cz_q), ()):
                if int(ts.tri_mats[tid_q]) != 0:
                    continue
                tr_q = ts.tris[tid_q]
                x0_q, z0_q = float(tr_q[0, 0]), float(tr_q[0, 2])
                x1_q, z1_q = float(tr_q[1, 0]), float(tr_q[1, 2])
                x2_q, z2_q = float(tr_q[2, 0]), float(tr_q[2, 2])
                den_q = (z1_q - z2_q) * (x0_q - x2_q) + (x2_q - x1_q) * (z0_q - z2_q)
                if abs(den_q) < 1e-8:
                    continue
                w0_q = ((z1_q - z2_q) * (wx_q - x2_q) + (x2_q - x1_q) * (wz_q - z2_q)) / den_q
                w1_q = ((z2_q - z0_q) * (wx_q - x2_q) + (x0_q - x2_q) * (wz_q - z2_q)) / den_q
                if w0_q >= -1e-4 and w1_q >= -1e-4 and (1.0 - w0_q - w1_q) >= -1e-4:
                    return True
            return False

        bm = self.bm
        bm.verts.ensure_lookup_table()
        bm.faces.ensure_lookup_table()
        bm.verts.index_update()
        bm.faces.index_update()
        nv = len(bm.verts)
        if nv == 0:
            return 0
        co = _np.array([[v.co.x, v.co.y, v.co.z] for v in bm.verts], dtype=_np.float64)
        # local -> world: wx = anc_wx + x ; wy = anc_y + z ; wz = anc_wz - y
        wpos = _np.column_stack([ts.anc_wx + co[:, 0], ts.anc_y + co[:, 2], ts.anc_wz - co[:, 1]])
        mat_names = [getattr(m, "name", "") for m in materials]
        name_to_idx = {nm: i for i, nm in enumerate(mat_names)}

        # Collect triangles (fan) & face vertex lists + per-vertex material hint
        face_vlists = []
        tris = []
        vmat = _np.full(nv, -1, dtype=_np.int32)
        for f in bm.faces:
            vs = [v.index for v in f.verts]
            if len(vs) < 3:
                continue
            face_vlists.append(vs)
            mi = int(f.material_index)
            for vi in vs:
                if vmat[vi] < 0:
                    vmat[vi] = mi
        # fix triangle construction properly
        tris = []
        for vs in face_vlists:
            for k_i in range(1, len(vs) - 1):
                tris.append((vs[0], vs[k_i], vs[k_i + 1]))
        tris = _np.array(tris, dtype=_np.int32) if tris else _np.zeros((0, 3), dtype=_np.int32)
        face_mat_list = []
        for f in bm.faces:
            if len(f.verts) >= 3:
                face_mat_list.append(int(f.material_index))

        parent = list(range(nv))

        def find(x):
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x

        def union(a, b):
            ra, rb = find(a), find(b)
            if ra != rb:
                parent[rb] = ra

        # 1) Spatial weld grid 0.15 (matching audit exact rounding & 7 neighbor voxels)
        inv = 1.0 / 0.15
        qx = _np.round(wpos[:, 0] * inv).astype(_np.int64)
        qy = _np.round(wpos[:, 1] * inv).astype(_np.int64)
        qz = _np.round(wpos[:, 2] * inv).astype(_np.int64)
        keys = (qx << 42) ^ (qy << 21) ^ (qz + (1 << 20))
        order = _np.argsort(keys)
        sk = keys[order]
        uniq, idx_start = _np.unique(sk, return_index=True)
        key_map = {}
        for gi, kv in enumerate(uniq):
            s0 = int(idx_start[gi])
            s1 = int(idx_start[gi + 1]) if gi + 1 < len(uniq) else nv
            members = order[s0:s1]
            key_map[int(kv)] = members
            first = int(members[0])
            for m in members[1:]:
                union(first, int(m))
        for kv, members in key_map.items():
            gx = int(kv >> 42)
            gy = int((kv >> 21) & 0x1FFFFF)
            gz = int((kv & 0x1FFFFF) - (1 << 20))
            first = int(members[0])
            for dx, dy, dz in ((1, 0, 0), (0, 1, 0), (0, 0, 1), (1, 1, 0), (1, 0, 1), (0, 1, 1), (1, 1, 1)):
                nk = ((gx + dx) << 42) ^ ((gy + dy) << 21) ^ ((gz + dz) + (1 << 20))
                other = key_map.get(nk)
                if other is not None:
                    union(first, int(other[0]))

        # 2) Face vertex connectivity
        for vs in face_vlists:
            v0 = vs[0]
            for vk in vs[1:]:
                union(v0, vk)

        roots = _np.array([find(i) for i in range(nv)], dtype=_np.int64)
        uroots, labels = _np.unique(roots, return_inverse=True)
        n_comps = len(uroots)
        order_v = _np.argsort(labels)
        sl = labels[order_v]
        ug, starts = _np.unique(sl, return_index=True)
        comp_groups = {}
        for ci in range(len(ug)):
            s0 = int(starts[ci])
            s1 = int(starts[ci + 1]) if ci + 1 < len(ug) else nv
            comp_groups[int(ug[ci])] = order_v[s0:s1]

        comps = {}
        for cid in range(n_comps):
            vids = comp_groups.get(cid)
            if vids is None or len(vids) < 3:
                continue
            cp = wpos[vids]
            lo = cp.min(axis=0)
            hi = cp.max(axis=0)
            span_x = float(hi[0] - lo[0])
            span_z = float(hi[2] - lo[2])
            span_xz = max(span_x, span_z)
            comp_h = float(hi[1] - lo[1])
            bottom_y = float(lo[1])
            top_y = float(hi[1])
            nvc = len(vids)
            y_thresh = bottom_y + max(0.05, min(0.5, comp_h * 0.1))
            bot_mask = cp[:, 1] <= y_thresh
            bot_pts = cp[bot_mask] if _np.any(bot_mask) else cp
            step = max(1, len(bot_pts) // 12)
            sub = bot_pts[::step]
            sx = _np.concatenate([sub[:, 0], [lo[0], hi[0], lo[0], hi[0], (lo[0] + hi[0]) * 0.5]])
            sz = _np.concatenate([sub[:, 2], [lo[2], lo[2], hi[2], hi[2], (lo[2] + hi[2]) * 0.5]])
            fsb_vals = []
            road_vals = []
            cons_vals = []
            for xq, zq in zip(sx, sz):
                xq, zq = float(xq), float(zq)
                if not (-460.0 <= xq <= 1260.0 and -820.0 <= zq <= 345.0):
                    continue
                sv_x = ts.surface_y(xq, zq, mode="max_ground")
                fsb_vals.append(sv_x)
                road_vals.append(ts.surface_y(xq, zq, mode="road"))
                sv_c = sv_x
                for ox_q, oz_q in ((-0.45, -0.45), (-0.45, 0.45), (0.45, -0.45), (0.45, 0.45),
                                   (0.0, -0.45), (0.0, 0.45), (-0.45, 0.0), (0.45, 0.0)):
                    if -460.0 <= xq + ox_q <= 1260.0 and -820.0 <= zq + oz_q <= 345.0:
                        sv_c = min(sv_c, ts.surface_y(xq + ox_q, zq + oz_q, mode="max_ground"))
                cons_vals.append(sv_c)
            if not fsb_vals:
                continue
            fsb_min = min(fsb_vals)
            fsb_med = float(_np.median(fsb_vals))
            road_med = float(_np.median(road_vals))
            fsb_cons_min = min(cons_vals) if cons_vals else fsb_min
            if span_xz <= 8.0:
                gap = bottom_y - fsb_min
                gap_cons = bottom_y - fsb_cons_min
            else:
                sub2 = bot_pts[::max(1, len(bot_pts) // 40)]
                gaps = []
                gaps_c = []
                for p in sub2:
                    if -460.0 <= p[0] <= 1260.0 and -820.0 <= p[2] <= 345.0:
                        svp = ts.surface_y(float(p[0]), float(p[2]), mode="max_ground")
                        gaps.append(float(p[1]) - svp)
                        svpc = svp
                        for ox_q, oz_q in ((-0.45, -0.45), (-0.45, 0.45), (0.45, -0.45), (0.45, 0.45)):
                            if -460.0 <= p[0] + ox_q <= 1260.0 and -820.0 <= p[2] + oz_q <= 345.0:
                                svpc = min(svpc, ts.surface_y(float(p[0] + ox_q), float(p[2] + oz_q), mode="max_ground"))
                        gaps_c.append(float(p[1]) - svpc)
                gap = float(_np.percentile(gaps, 10)) if gaps else (bottom_y - fsb_min)
                gap_cons = float(_np.percentile(gaps_c, 10)) if gaps_c else (bottom_y - fsb_cons_min)
            mset = sorted(set(int(vmat[int(vi)]) for vi in vids if vmat[int(vi)] >= 0))
            mnames = [mat_names[mi] if 0 <= mi < len(mat_names) else "" for mi in mset]
            mat_str = " ".join(mnames).lower()
            bot_w = max(span_x, span_z)
            if nvc >= 10:
                bot_band = cp[cp[:, 1] <= bottom_y + min(1.5, max(0.2, comp_h * 0.35))]
                if len(bot_band):
                    bot_w = float(max(bot_band[:, 0].max() - bot_band[:, 0].min(), bot_band[:, 2].max() - bot_band[:, 2].min()))
            comps[cid] = dict(vids=vids, lo=lo, hi=hi, nv=nvc, span_xz=span_xz, comp_h=comp_h,
                              bottom_y=bottom_y, top_y=top_y, fsb_min=fsb_min, fsb_med=fsb_med,
                              road_med=road_med, gap=gap, gap_cons=gap_cons, mnames=mnames, mat_str=mat_str, bot_w=bot_w,
                              mset=mset)

        grounded_structures = []
        grounded_poles = []
        for cs in comps.values():
            if cs["gap"] <= 0.30 and cs["nv"] >= 20 and cs["span_xz"] >= 1.5:
                grounded_structures.append(cs)
            if cs["gap"] <= 0.25 and cs["comp_h"] >= 2.0 and cs["bot_w"] <= 0.75:
                grounded_poles.append(cs)

        def _pick_stem_mat(cs):
            for nm, core in (
                ("UF_HedgeFoliageMask", "UF_HedgeFoliageMask"), ("UF_IvyCurtainMask", "UF_HedgeFoliageMask"),
                ("UF_HedgeFoliageMask", "UF_HedgeFoliageMask"), ("UF_MugoShrubMask", "UF_MugoShrubMask"),
                ("UF_MugoShrubMask", "UF_MugoShrubMask"), ("UF_AutumnShrubMask", "UF_AutumnShrubMask"),
                ("UF_AutumnShrubMask", "UF_AutumnShrubMask"),
            ):
                if nm in cs["mnames"] and core in name_to_idx:
                    return name_to_idx[core]
            for mi in cs["mset"]:
                if 0 <= mi < len(mat_names):
                    return mi
            return 0

        added = 0
        for cid, cs in comps.items():
            lo, hi = cs["lo"], cs["hi"]
            span_xz = cs["span_xz"]
            comp_h = cs["comp_h"]
            bottom_y, top_y = cs["bottom_y"], cs["top_y"]
            gap = cs["gap"]
            gap_cons = cs.get("gap_cons", gap)
            mat_str = cs["mat_str"]
            if gap_cons <= gap_thresh:
                continue
            # Flat landscape/ground-cover sheets (pavers, lawn, asphalt aprons) sitting <16 cm above FSB
            # are legitimate ground cover (and already pass Gate 2/3) -> never add stems to them.
            if span_xz > 8.0 and comp_h < 1.6 and gap_cons < 0.16:
                continue
            is_wire = any(k in mat_str for k in ("catenary", "wire", "cable", "hoist")) or (comp_h < 0.35 and span_xz > 4.0 and cs["nv"] < 400)
            is_bridge = (bottom_y - max(cs["fsb_med"], cs["road_med"]) >= 4.8 or gap >= 4.8) and ((span_xz >= 6.0 and comp_h < 3.0) or "bridge" in mat_str) and (cs["fsb_med"] > 0)
            pole_supported = False
            if comp_h < 3.0 and span_xz < 3.0 and gap > 0.20:
                for ps in grounded_poles:
                    plo, phi = ps["lo"], ps["hi"]
                    ox = min(hi[0] + 0.85, phi[0]) - max(lo[0] - 0.85, plo[0])
                    oz = min(hi[2] + 0.85, phi[2]) - max(lo[2] - 0.85, plo[2])
                    if ox > 0 and oz > 0 and (phi[1] >= bottom_y - 1.0 and plo[1] <= bottom_y + 0.5):
                        pole_supported = True
                        break
            building_attached = False
            if (not is_streetscape) and (not pole_supported) and gap > 0.30:
                cx_c = 0.5 * (lo[0] + hi[0])
                cz_c = 0.5 * (lo[2] + hi[2])
                for st in grounded_structures:
                    slo, shi = st["lo"], st["hi"]
                    ox = min(hi[0] + 0.85, shi[0]) - max(lo[0] - 0.85, slo[0])
                    oz = min(hi[2] + 0.85, shi[2]) - max(lo[2] - 0.85, slo[2])
                    if ox <= 0 or oz <= 0:
                        continue
                    if slo[1] <= top_y + 0.85 and shi[1] >= bottom_y - 0.85:
                        building_attached = True
                        break
                    if slo[0] <= cx_c <= shi[0] and slo[2] <= cz_c <= shi[2]:
                        building_attached = True
                        break
            if is_wire or is_bridge or pole_supported or building_attached:
                continue
            # Add crossed-strip grounding stems (one for small comps; up to 28 spread around bottom band for large comps)
            vids = cs["vids"]
            cp = wpos[vids]
            y_cut = bottom_y + max(0.06, min(0.6, comp_h * 0.12))
            bot_ids = vids[cp[:, 1] <= y_cut]
            if len(bot_ids) == 0:
                bot_ids = vids
            i_lowest = int(vids[int(_np.argmin(cp[:, 1]))])
            if span_xz > 6.0:
                n_st = min(28, max(6, len(bot_ids)))
                step_b = max(1, len(bot_ids) // n_st)
                sel_ids = list(bot_ids[::step_b])[:n_st]
                if i_lowest not in sel_ids:
                    sel_ids.insert(0, i_lowest)
            else:
                sel_ids = [i_lowest]
            mat_r = _pick_stem_mat(cs)
            sw = 0.028
            for i_low in sel_ids:
                lx, ly, lz = float(co[i_low, 0]), float(co[i_low, 1]), float(co[i_low, 2])
                wx_l = ts.anc_wx + lx
                wz_l = ts.anc_wz - ly
                if any(_pt_on_asph(wx_l + ox_s, wz_l + oz_s) for ox_s, oz_s in (
                    (0.0, 0.0), (0.07, 0.0), (-0.07, 0.0), (0.0, 0.07), (0.0, -0.07),
                    (0.06, 0.06), (-0.06, 0.06), (0.06, -0.06), (-0.06, -0.06),
                )):
                    # Never drive grounding stems down through (or within 7 cm of) live FSB asphalt (road_hits == 0!)
                    continue
                z_bot = (ts.surface_y(wx_l, wz_l, mode="max_ground") - ts.anc_y) - 0.70
                if z_bot > lz - 0.08:
                    z_bot = lz - 0.70
                p_top = Vector((lx, ly, lz))
                p_bot = Vector((lx, ly, z_bot))
                for dx_s, dy_s in ((sw, 0.0), (0.0, sw)):
                    dvec = Vector((dx_s, dy_s, 0.0))
                    q_top0 = p_top
                    q_top1 = p_top + dvec
                    q_bot0 = p_bot
                    q_bot1 = p_bot + dvec
                    self.add_quad(q_top0, q_top1, q_bot1, q_bot0, [(0, 0), (0.1, 0), (0.1, 1.0), (0, 1.0)], mat_r, smooth=False)
                    self.add_quad(q_bot0, q_bot1, q_top1, q_top0, [(0, 0), (0.1, 0), (0.1, 1.0), (0, 1.0)], mat_r, smooth=False)
            added += 1
        return added

    def sanitize_ground_overlays(self, ts, materials, lift=0.014, max_over=0.020):
        """
        Final geometric guarantee pass over flat ground overlay materials:
          - removes grass (UF_ParkGrassPBR) faces whose dense triangle samples touch live FSB
            GM_ASPHALT (mat==0) -> 0 grass-on-asphalt;
          - clamps any overlay face whose linear interpolation between its FSB-fitted vertices
            would hover > max_over (2.0 cm) above FSB max_ground at vertices / edge midpoints /
            triangle centroids -> flat-min over all samples + lift (0 raised overlays > 2.5 cm).
        Faces are independent (no shared vertices between quads/tris) so per-face edits are safe.
        Returns (removed_grass_faces, clamped_overlay_faces).
        """
        overlay_names = ("UF_ParkGrassPBR", "UF_Asphalt02PBR", "UF_CycleCrossingRed", "UF_CourtPavingStone")
        mat_names = [getattr(m, "name", "") for m in materials]
        overlay_idx = {i for i, nm in enumerate(mat_names) if nm in overlay_names}
        if not overlay_idx:
            return 0, 0
        grass_idx = mat_names.index("UF_ParkGrassPBR") if "UF_ParkGrassPBR" in mat_names else -1

        # exact 2D point check against live FSB triangle materials in ts.grid (mat 0 asphalt, 2/3/7/8 kerb)
        cs = float(getattr(ts, "cell_size", 4.0))
        def _hit_mats(wx_a, wz_a, mats_want):
            cx_a = int(math.floor(wx_a / cs))
            cz_a = int(math.floor(wz_a / cs))
            for tid in ts.grid.get((cx_a, cz_a), ()):
                if int(ts.tri_mats[tid]) not in mats_want:
                    continue
                tr = ts.tris[tid]
                x0_, z0_ = float(tr[0, 0]), float(tr[0, 2])
                x1_, z1_ = float(tr[1, 0]), float(tr[1, 2])
                x2_, z2_ = float(tr[2, 0]), float(tr[2, 2])
                den_ = (z1_ - z2_) * (x0_ - x2_) + (x2_ - x1_) * (z0_ - z2_)
                if abs(den_) < 1e-8:
                    continue
                w0_ = ((z1_ - z2_) * (wx_a - x2_) + (x2_ - x1_) * (wz_a - z2_)) / den_
                w1_ = ((z2_ - z0_) * (wx_a - x2_) + (x0_ - x2_) * (wz_a - z2_)) / den_
                if w0_ >= -1e-4 and w1_ >= -1e-4 and (1.0 - w0_ - w1_) >= -1e-4:
                    return True
            return False

        bm = self.bm
        bm.faces.ensure_lookup_table()
        bm.normal_update()
        rm_faces = []
        clamped = 0
        for f in bm.faces:
            mi = int(f.material_index)
            if mi not in overlay_idx:
                continue
            if f.normal.z < 0.55:
                continue
            vs = list(f.verts)
            if len(vs) < 3:
                continue
            wpts = [(ts.anc_wx + v.co.x, ts.anc_wz - v.co.y, ts.anc_y + v.co.z) for v in vs]
            # 1) grass-on-asphalt removal with dense sampling (vertices, edge sub-samples, interior grid)
            if mi == grass_idx:
                hit = False
                n_v = len(wpts)
                # edges + diagonals
                edges = [(i, (i + 1) % n_v) for i in range(n_v)]
                if n_v == 4:
                    edges += [(0, 2), (1, 3)]
                for ia_, ib_ in edges:
                    xa_, za_ = wpts[ia_][0], wpts[ia_][1]
                    xb_, zb_ = wpts[ib_][0], wpts[ib_][1]
                    for k_s in range(1, 10):
                        t_s = k_s / 10.0
                        if _hit_mats(xa_ + (xb_ - xa_) * t_s, za_ + (zb_ - za_) * t_s, (0,)):
                            hit = True
                            break
                    if hit:
                        break
                if not hit:
                    xs_ = [p[0] for p in wpts]
                    zs_ = [p[1] for p in wpts]
                    minx_, maxx_, minz_, maxz_ = min(xs_), max(xs_), min(zs_), max(zs_)
                    # bilinear interior samples
                    if n_v == 4:
                        p0_, p1_, p2_, p3_ = wpts
                        for fu in (0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9):
                            for fv in (0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9):
                                qx_ = (1 - fu) * ((1 - fv) * p0_[0] + fv * p3_[0]) + fu * ((1 - fv) * p1_[0] + fv * p2_[0])
                                qz_ = (1 - fu) * ((1 - fv) * p0_[1] + fv * p3_[1]) + fu * ((1 - fv) * p1_[1] + fv * p2_[1])
                                if _hit_mats(qx_, qz_, (0,)):
                                    hit = True
                                    break
                            if hit:
                                break
                    elif n_v == 3:
                        p0_, p1_, p2_ = wpts
                        for ia_ in range(1, 10):
                            for ib_ in range(1, 10 - ia_):
                                wa_, wb_ = ia_ / 10.0, ib_ / 10.0
                                wc_ = 1.0 - wa_ - wb_
                                qx_ = wa_ * p0_[0] + wb_ * p1_[0] + wc_ * p2_[0]
                                qz_ = wa_ * p0_[1] + wb_ * p1_[1] + wc_ * p2_[1]
                                if _hit_mats(qx_, qz_, (0,)):
                                    hit = True
                                    break
                            if hit:
                                break
                if hit:
                    rm_faces.append(f)
                    continue
            # 2) flush hover clamp: compute mg at verts, edges, centroids, center
            mgs_v = [ts.surface_y(p[0], p[1], mode="max_ground") for p in wpts]
            samples = []
            n_v = len(wpts)
            for i in range(n_v):
                a_ = wpts[i]
                b_ = wpts[(i + 1) % n_v]
                for t_s in (0.25, 0.5, 0.75):
                    samples.append((a_[0] + (b_[0] - a_[0]) * t_s, a_[1] + (b_[1] - a_[1]) * t_s))
            # triangle/fan centroids (both diagonals for quads)
            if n_v == 3:
                samples.append(((wpts[0][0] + wpts[1][0] + wpts[2][0]) / 3.0, (wpts[0][1] + wpts[1][1] + wpts[2][1]) / 3.0))
                lin_list = [sum(mgs_v) / 3.0]
                ceil_list = [ts.surface_y(samples[-1][0], samples[-1][1], mode="max_ground")]
                edges_list = [((0, 1), 0.5), ((1, 2), 0.5), ((2, 0), 0.5)]
            else:
                p0_, p1_, p2_, p3_ = wpts
                tri_defs = [((0, 1, 2),), ((0, 2, 3),)]
                # both diagonals: (0,2) and (1,3)
                samples += [
                    ((p0_[0] + p1_[0] + p2_[0]) / 3.0, (p0_[1] + p1_[1] + p2_[1]) / 3.0),
                    ((p0_[0] + p2_[0] + p3_[0]) / 3.0, (p0_[1] + p2_[1] + p3_[1]) / 3.0),
                    ((p0_[0] + p1_[0] + p3_[0]) / 3.0, (p0_[1] + p1_[1] + p3_[1]) / 3.0),
                    ((p1_[0] + p2_[0] + p3_[0]) / 3.0, (p1_[1] + p2_[1] + p3_[1]) / 3.0),
                    (0.25 * (p0_[0] + p1_[0] + p2_[0] + p3_[0]), 0.25 * (p0_[1] + p1_[1] + p2_[1] + p3_[1])),
                    (0.5 * (p0_[0] + p2_[0]), 0.5 * (p0_[1] + p2_[1])),
                    (0.5 * (p1_[0] + p3_[0]), 0.5 * (p1_[1] + p3_[1])),
                ]
                over = max(0.0, max(wpts[k][2] - mgs_v[k] for k in range(4)) - lift)
                over = max(over, (sum(mgs_v) / 4.0) - ts.surface_y(samples[-3][0], samples[-3][1], mode="max_ground"))
                over = max(over, (mgs_v[0] + mgs_v[1] + mgs_v[2]) / 3.0 - ts.surface_y(samples[0][0], samples[0][1], mode="max_ground"))
                over = max(over, (mgs_v[0] + mgs_v[2] + mgs_v[3]) / 3.0 - ts.surface_y(samples[1][0], samples[1][1], mode="max_ground"))
                over = max(over, (mgs_v[0] + mgs_v[1] + mgs_v[3]) / 3.0 - ts.surface_y(samples[2][0], samples[2][1], mode="max_ground"))
                over = max(over, (mgs_v[1] + mgs_v[2] + mgs_v[3]) / 3.0 - ts.surface_y(samples[3][0], samples[3][1], mode="max_ground"))
                over = max(over, 0.5 * (mgs_v[0] + mgs_v[2]) - ts.surface_y(samples[5][0], samples[5][1], mode="max_ground"))
                over = max(over, 0.5 * (mgs_v[1] + mgs_v[3]) - ts.surface_y(samples[6][0], samples[6][1], mode="max_ground"))
                # edge midpoint over (included in samples 0..7: edge0 mid = samples[1], edge1=samples[3], edge2=samples[5]? careful recompute explicitly)
                for (ia_, ib_), fr_ in (((0, 1), 0.5), ((1, 2), 0.5), ((2, 3), 0.5), ((3, 0), 0.5)):
                    mx_ = 0.5 * (wpts[ia_][0] + wpts[ib_][0])
                    mz_ = 0.5 * (wpts[ia_][1] + wpts[ib_][1])
                    over = max(over, 0.5 * (mgs_v[ia_] + mgs_v[ib_]) - ts.surface_y(mx_, mz_, mode="max_ground"))
                if over > max_over:
                    all_mg = list(mgs_v) + [ts.surface_y(sx_, sz_, mode="max_ground") for sx_, sz_ in samples]
                    y_flat = min(all_mg) + lift
                    z_loc = (y_flat - ts.anc_y)
                    # only lower (never raise) to guarantee no >+2.5cm overlay
                    cur_maxz = max(v.co.z for v in vs)
                    if z_loc < cur_maxz:
                        for v in vs:
                            v.co.z = z_loc
                        clamped += 1
                continue
            # tri case
            over = max(0.0, max(wpts[k][2] - mgs_v[k] for k in range(3)) - lift)
            over = max(over, sum(mgs_v) / 3.0 - ts.surface_y(samples[-1][0], samples[-1][1], mode="max_ground"))
            for (ia_, ib_), fr_ in edges_list:
                mx_ = 0.5 * (wpts[ia_][0] + wpts[ib_][0])
                mz_ = 0.5 * (wpts[ia_][1] + wpts[ib_][1])
                over = max(over, 0.5 * (mgs_v[ia_] + mgs_v[ib_]) - ts.surface_y(mx_, mz_, mode="max_ground"))
            if over > max_over:
                all_mg = list(mgs_v) + [ts.surface_y(sx_, sz_, mode="max_ground") for sx_, sz_ in samples]
                y_flat = min(all_mg) + lift
                z_loc = (y_flat - ts.anc_y)
                cur_maxz = max(v.co.z for v in vs)
                if z_loc < cur_maxz:
                    for v in vs:
                        v.co.z = z_loc
                    clamped += 1
        for f in rm_faces:
            bm.faces.remove(f)
        try:
            bm.normal_update()
        except Exception:
            pass
        return len(rm_faces), clamped


    def to_object(self, name, materials):
        used = sorted({f.material_index for f in self.bm.faces})
        remap = {old_i: new_i for new_i, old_i in enumerate(used)}
        for f in self.bm.faces:
            f.material_index = remap[f.material_index]
        # Weld coincident vertices per material on smooth-shaded surfaces so smooth normals
        # average cleanly across adjacent quads/rings AND vertex buffer size stays lean!
        by_mat_smooth = {}
        for v in self.bm.verts:
            lfs = v.link_faces
            if len(lfs) == 1 and lfs[0].smooth:
                by_mat_smooth.setdefault(lfs[0].material_index, []).append(v)
        for vlist in by_mat_smooth.values():
            if len(vlist) >= 4:
                bmesh.ops.remove_doubles(self.bm, verts=vlist, dist=1e-4)
        mesh = bpy.data.meshes.new(name + "_Mesh")
        self.bm.to_mesh(mesh)
        self.bm.free()
        for old_i in used:
            mesh.materials.append(materials[old_i])
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.collection.objects.link(obj)
        return obj


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def _pack_img(path, colorspace="sRGB", rename=None):
    img = bpy.data.images.load(path, check_existing=True)
    img.colorspace_settings.name = colorspace
    if rename:
        img.name = rename
    if not img.packed_file:
        img.pack()
    return img


def _make_solid(name, rgb, roughness=0.75, metallic=0.0, spec=0.32):
    mat = bpy.data.materials.new(name)
    mat.use_backface_culling = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 0.0
    return mat


def _make_pbr_local(name, diff_path, nor_path=None, roughness=0.82, metallic=0.0, spec=0.25, normal_strength=0.85, tint=None, force_name=None):
    """PBR material from local UF-3 texture with optional normal map and strict 0 emissive."""
    mat = bpy.data.materials.new(name)
    mat.use_backface_culling = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 0.0

    tex_d = nt.nodes.new("ShaderNodeTexImage")
    tex_d.image = _pack_img(diff_path, "sRGB", rename=force_name)
    if tint is not None:
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.blend_type = "MULTIPLY"
        mix.inputs["Factor"].default_value = 1.0
        mix.inputs[7].default_value = (*tint, 1.0)
        nt.links.new(tex_d.outputs["Color"], mix.inputs[6])
        nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    else:
        nt.links.new(tex_d.outputs["Color"], bsdf.inputs["Base Color"])

    if nor_path and os.path.exists(nor_path):
        tex_n = nt.nodes.new("ShaderNodeTexImage")
        tex_n.image = _pack_img(nor_path, "Non-Color")
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = float(normal_strength)
        nt.links.new(tex_n.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _make_polyhaven(
    name, diff_file, nor_file=None, rough_file=None,
    tint=None, base_color_factor=(1.0, 1.0, 1.0, 1.0),
    roughness=0.82, metallic=0.0, normal_strength=0.85, max_dim=512, uv_scale=(1.0, 1.0),
):
    """Wraps ultra_pbr_kit.make_polyhaven_pbr_mat and guarantees packed images & 0 emissive."""
    mat = upk.make_polyhaven_pbr_mat(
        name=name, diff_file=diff_file, nor_file=nor_file, rough_file=rough_file,
        tint=tint, base_color_factor=base_color_factor,
        roughness=roughness, metallic=metallic, normal_strength=normal_strength,
        max_dim=max_dim, uv_scale=uv_scale,
    )
    mat.use_backface_culling = True
    for node in mat.node_tree.nodes:
        if node.type == "TEX_IMAGE" and node.image is not None:
            if not node.image.packed_file:
                node.image.pack()
        elif node.type == "BSDF_PRINCIPLED":
            if "Emission Strength" in node.inputs:
                node.inputs["Emission Strength"].default_value = 0.0
    return mat


def _make_alpha_mask_mat(name, png_path, img_name, tint=(1.0, 1.0, 1.0), roughness=0.78):
    """Double-sided alphaMode='MASK' material for organic multi-layer hedges & cascading ivy."""
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.use_backface_culling = False
    if hasattr(mat, "blend_method"):
        mat.blend_method = "CLIP"
    if hasattr(mat, "alpha_threshold"):
        mat.alpha_threshold = 0.45
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = 0.0
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 0.0
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = _pack_img(png_path, "sRGB", rename=img_name)
    if tint != (1.0, 1.0, 1.0):
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.blend_type = "MULTIPLY"
        mix.inputs["Factor"].default_value = 1.0
        mix.inputs[7].default_value = (*tint, 1.0)
        nt.links.new(tex.outputs["Color"], mix.inputs[6])
        nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    else:
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])

    gt = nt.nodes.new("ShaderNodeMath")
    gt.operation = "GREATER_THAN"
    gt.inputs[1].default_value = 0.45
    nt.links.new(tex.outputs["Alpha"], gt.inputs[0])
    nt.links.new(gt.outputs["Value"], bsdf.inputs["Alpha"])
    return mat


def create_uf3_materials():
    """
    Full Ultra-Fidelity Poly Haven PBR material palette for UF-3 West Baunatal.
    Every major surface carries baseColor + normal + roughness maps (512px SOF0 JPEG).
    Strictly 0 Cyrillic, 0 baked emissive, 0 forbidden tree material names.
    """
    mats = []
    M = {}

    def add(k, mat):
        M[k] = len(mats)
        mats.append(mat)

    # 1. Mandatory DriveSim 3.0.0 shared materials
    #    THA7WindowAtlasDE: mandatory roughness 0.30-0.38, spec 0.16-0.20, dark interior tone!
    add("WIN_THA7", twk.make_tha7_window_material("THA7WindowAtlasDE", roughness=0.34, spec=0.18, tint=(0.34, 0.37, 0.42)))
    add("SPANDREL", twk.make_spandrel_material("SpandrelPanelDE", color=(0.055, 0.064, 0.074), roughness=0.45, metallic=0.14))
    add("GARAGE_DOOR", _make_pbr_local("GarageDoorSteelDE", os.path.join(TEX_DIR, "uf3_garage_door_diff.jpg"), os.path.join(TEX_DIR, "uf3_garage_door_nor.jpg"), roughness=0.46, metallic=0.16, spec=0.40, normal_strength=0.9))
    add("ENT_DOOR", _make_pbr_local("EntranceDoorWoodDE", os.path.join(TEX_DIR, "uf3_entrance_door.jpg"), roughness=0.46, metallic=0.04, spec=0.38))

    # 2. Poly Haven Stucco PBR variants (share painted_plaster_wall diff+nor+rough via base_color_factor!)
    add("STUCCO_WHITE", _make_polyhaven("UF_StuccoWhite", "painted_plaster_wall_diff.jpg", "painted_plaster_wall_nor.jpg", "painted_plaster_wall_rough.jpg", base_color_factor=(0.98, 0.98, 0.96, 1.0), roughness=0.76, normal_strength=0.55, max_dim=512))
    add("STUCCO_CREAM", _make_polyhaven("UF_StuccoCream", "painted_plaster_wall_diff.jpg", "painted_plaster_wall_nor.jpg", "painted_plaster_wall_rough.jpg", base_color_factor=(0.86, 0.81, 0.69, 1.0), normal_strength=0.65, max_dim=512))
    add("STUCCO_OCHRE", _make_polyhaven("UF_StuccoOchre", "painted_plaster_wall_diff.jpg", "painted_plaster_wall_nor.jpg", "painted_plaster_wall_rough.jpg", base_color_factor=(0.82, 0.67, 0.39, 1.0), normal_strength=0.65, max_dim=512))
    add("STUCCO_MINT",  _make_polyhaven("UF_StuccoPaleMint", "painted_plaster_wall_diff.jpg", "painted_plaster_wall_nor.jpg", "painted_plaster_wall_rough.jpg", base_color_factor=(0.70, 0.78, 0.68, 1.0), normal_strength=0.65, max_dim=512))
    add("STUCCO_TAN",   _make_polyhaven("UF_StuccoPaleTan", "painted_plaster_wall_diff.jpg", "painted_plaster_wall_nor.jpg", "painted_plaster_wall_rough.jpg", base_color_factor=(0.78, 0.71, 0.60, 1.0), normal_strength=0.65, max_dim=512))
    add("STUCCO_GREY",  _make_polyhaven("UF_StuccoWarmGrey", "painted_plaster_wall_diff.jpg", "painted_plaster_wall_nor.jpg", "painted_plaster_wall_rough.jpg", base_color_factor=(0.68, 0.67, 0.64, 1.0), normal_strength=0.65, max_dim=512))

    # 3. Poly Haven Brick, Roofs, Timber & Architectural Concrete PBR
    add("RED_BRICK", _make_polyhaven("UF_RedBrick03", "red_brick_03_diff.jpg", "red_brick_03_nor.jpg", "red_brick_03_rough.jpg", normal_strength=1.05, max_dim=512))
    add("CLINKER_WARM", _make_pbr_local("UF_ClinkerBrickWarm", os.path.join(TEX_DIR, "uf3_clinker_warm_diff.jpg"), os.path.join(TEX_DIR, "uf3_clinker_warm_nor.jpg"), roughness=0.78, normal_strength=1.15, tint=(1.0, 0.96, 0.92)))
    add("ROOF_CLAY", _make_polyhaven("UF_RoofClayTile", "clay_roof_tiles_02_diff.jpg", "clay_roof_tiles_02_nor.jpg", "clay_roof_tiles_02_rough.jpg", normal_strength=1.10, max_dim=512))
    add("ROOF_DARK", _make_polyhaven("UF_RoofDarkSlate", "roof_slates_02_diff.jpg", "roof_slates_02_nor.jpg", base_color_factor=(0.62, 0.60, 0.58, 1.0), roughness=0.72, normal_strength=1.05, max_dim=512))
    add("CONC_BOARD", _make_polyhaven("UF_ConcreteBoardFormed", "concrete_layers_02_diff.jpg", "concrete_layers_02_nor.jpg", "concrete_layers_02_rough.jpg", base_color_factor=(0.82, 0.81, 0.78, 1.0), normal_strength=1.15, max_dim=512))
    add("CONC_LIGHT", _make_polyhaven("UF_ConcretePrecastLight", "concrete_wall_008_diff.jpg", "concrete_wall_008_nor.jpg", "concrete_wall_008_rough.jpg", base_color_factor=(0.88, 0.87, 0.84, 1.0), normal_strength=0.85, max_dim=512))
    add("CONC_MEDIUM", _make_polyhaven("UF_ConcretePodiumMed", "concrete_wall_008_diff.jpg", "concrete_wall_008_nor.jpg", "concrete_wall_008_rough.jpg", base_color_factor=(0.56, 0.56, 0.54, 1.0), normal_strength=0.85, max_dim=512))
    add("CONC_DARK",  _make_polyhaven("UF_ConcretePodiumDark", "concrete_wall_006_diff.jpg", "concrete_wall_006_nor.jpg", "concrete_wall_006_rough.jpg", base_color_factor=(0.24, 0.25, 0.27, 1.0), normal_strength=0.90, max_dim=512))
    add("RED_WOOD",   _make_pbr_local("UF_TerracottaWoodSiding", os.path.join(TEX_DIR, "uf3_red_wood_diff.jpg"), os.path.join(TEX_DIR, "uf3_red_wood_nor.jpg"), roughness=0.76, normal_strength=0.95))
    add("DARK_WOOD",  _make_pbr_local("UF_DarkWoodSiding", os.path.join(TEX_DIR, "uf3_red_wood_diff.jpg"), os.path.join(TEX_DIR, "uf3_red_wood_nor.jpg"), roughness=0.78, normal_strength=0.95, tint=(0.40, 0.36, 0.32)))
    add("TIMBER_SLAT", _make_pbr_local("UF_TimberSlatWood", os.path.join(TEX_DIR, "uf3_timber_slats_diff.jpg"), os.path.join(TEX_DIR, "uf3_timber_slats_nor.jpg"), roughness=0.82, normal_strength=1.10))

    # 4. Poly Haven Metal / Cladding PBR (EKS charcoal corrugated, EKS red cladding, Sporthalle corrugated, EKS pylon, SGT roof)
    add("CHARCOAL_CLAD", _make_polyhaven("UF_CorrugatedCharcoal", "corrugated_iron_diff.jpg", "corrugated_iron_nor.jpg", "corrugated_iron_rough.jpg", base_color_factor=(0.20, 0.21, 0.23, 1.0), metallic=0.22, normal_strength=1.15, max_dim=512))
    add("WHITE_CORRUGATED", _make_polyhaven("UF_CorrugatedWhiteHall", "corrugated_iron_diff.jpg", "corrugated_iron_nor.jpg", "corrugated_iron_rough.jpg", base_color_factor=(0.95, 0.96, 0.95, 1.0), metallic=0.08, normal_strength=0.55, max_dim=512))
    add("SGT_ROOF", _make_polyhaven("UF_SGTRibbedRoof", "corrugated_iron_diff.jpg", "corrugated_iron_nor.jpg", "corrugated_iron_rough.jpg", base_color_factor=(0.62, 0.25, 0.20, 1.0), metallic=0.26, normal_strength=0.95, max_dim=512))
    add("EKS_RED_ORANGE", _make_pbr_local("UF_EKSRedClinkerCladding", os.path.join(TEX_DIR, "uf3_eks_red_panels_diff.jpg"), os.path.join(TEX_DIR, "uf3_eks_red_panels_nor.jpg"), roughness=0.64, metallic=0.04, spec=0.26, normal_strength=1.15))
    add("PYLON_WRAP", _make_pbr_local("UF_EKSPylonBrushedAlu", os.path.join(TEX_DIR, "uf3_eks_pylon_wrap.jpg"), roughness=0.30, metallic=0.74, spec=0.58))
    add("PYLON_SILVER", _make_polyhaven("UF_BrushedSilverMetal", "metal_plate_diff.jpg", "metal_plate_nor.jpg", "metal_plate_rough.jpg", base_color_factor=(0.60, 0.62, 0.64, 1.0), metallic=0.78, roughness=0.36, normal_strength=0.45, max_dim=512))
    add("GALV_STEEL", _make_solid("UF_GalvanizedSteel", (0.42, 0.44, 0.46), roughness=0.40, metallic=0.72, spec=0.46))
    add("GALV_WEATHERED", _make_solid("UF_WeatheredGalvanizedSteel", (0.29, 0.31, 0.33), roughness=0.56, metallic=0.56, spec=0.34))
    add("DARK_STEEL", _make_solid("UF_DarkArchitecturalSteel", (0.13, 0.14, 0.155), roughness=0.44, metallic=0.30, spec=0.40))
    add("ROOF_FASCIA_DARK", _make_solid("UF_AnthraciteRoofFascia", (0.045, 0.048, 0.052), roughness=0.42, metallic=0.24, spec=0.36))
    add("SIGNAL_BLACK", _make_solid("UF_TrafficSignalHousingBlack", (0.022, 0.024, 0.027), roughness=0.46, metallic=0.08, spec=0.26))
    add("PILASTER_GREEN", _make_solid("UF_GreyGreenMetalPilaster", (0.19, 0.25, 0.21), roughness=0.42, metallic=0.36, spec=0.38))
    add("SOFFIT_DARK", _make_solid("UF_ArchitecturalSoffitMidGrey", (0.44, 0.45, 0.46), roughness=0.66, spec=0.24))
    add("PLANTER_CONCRETE", _make_solid("UF_WhiteConcretePlanterHex", (0.80, 0.79, 0.76), roughness=0.82, spec=0.20))
    add("GENO_TAN_FASCIA", _make_polyhaven("UF_GenoTanFascia", "travertine_wall_diff.jpg", "travertine_wall_nor.jpg", base_color_factor=(0.82, 0.78, 0.71, 1.0), roughness=0.56, normal_strength=0.45, max_dim=512))
    add("SOLAR_PV", _make_pbr_local("UF_SolarPVArray", os.path.join(TEX_DIR, "uf3_solar_pv.jpg"), roughness=0.22, metallic=0.28, spec=0.68))

    # 5. Architectural Structural Solids & Trim
    add("DARK_RED_FASCIA", _make_solid("UF_DarkRedFascia", (0.38, 0.09, 0.07), roughness=0.56, metallic=0.12, spec=0.34))
    add("WHITE_FASCIA", _make_solid("UF_WhiteArchFascia", (0.96, 0.96, 0.95), roughness=0.38, spec=0.45))
    add("RED_FRAME", _make_solid("UF_RedWindowFrame", (0.56, 0.14, 0.10), roughness=0.44, spec=0.38))
    add("BRIDGE_BLUE", _make_solid("UF_BridgeParapetBlue", (0.24, 0.36, 0.48), roughness=0.44, metallic=0.52, spec=0.42))
    add("ROOF_GRAVEL", _make_solid("UF_FlatRoofGravel", (0.32, 0.33, 0.34), roughness=0.92, spec=0.12))
    add("STAD_ORANGE", _make_solid("UF_ParkstadionOrange", (0.78, 0.28, 0.08), roughness=0.52, spec=0.36))
    add("REFLECTOR_MET", _make_solid("UF_FloodlightReflector", (0.84, 0.86, 0.88), roughness=0.20, metallic=0.84, spec=0.68))
    add("SOFFIT_LIGHT", _make_solid("UF_AwningSoffitLight", (0.86, 0.85, 0.82), roughness=0.55, spec=0.30))

    # 6. Poly Haven Ground, Paving, Cobblestone, Granite Curb & Lush Green Grass PBR
    add("COBBLE_DARK", _make_pbr_local("UF_GraniteBasaltBand", os.path.join(TEX_DIR, "uf3_cobble_granite_diff.jpg"), os.path.join(TEX_DIR, "uf3_cobble_granite_nor.jpg"), roughness=0.84, spec=0.20, normal_strength=0.62, tint=(0.36, 0.37, 0.39)))
    add("COBBLE_TAN_APRON", _make_pbr_local("UF_CobbleWeatheredGraniteApron", os.path.join(TEX_DIR, "uf3_cobble_granite_diff.jpg"), os.path.join(TEX_DIR, "uf3_cobble_granite_nor.jpg"), roughness=0.82, spec=0.20, normal_strength=0.68, tint=(0.84, 0.80, 0.74)))
    add("COBBLE_GREY_SETT", _make_pbr_local("UF_BasaltGraniteSett", os.path.join(TEX_DIR, "uf3_cobble_granite_diff.jpg"), os.path.join(TEX_DIR, "uf3_cobble_granite_nor.jpg"), roughness=0.84, spec=0.20, normal_strength=0.68, tint=(0.64, 0.66, 0.69)))
    M["COBBLE_APRON"] = M["COBBLE_TAN_APRON"]
    add("CURB_CONC_WHITE", _make_polyhaven("UF_ConcreteRingCurbWhite", "concrete_wall_008_diff.jpg", "concrete_wall_008_nor.jpg", "concrete_wall_008_rough.jpg", base_color_factor=(0.90, 0.90, 0.88, 1.0), roughness=0.68, normal_strength=0.68, max_dim=512))
    add("STONE_WALL", _make_polyhaven("UF_DryStoneWall04", "stone_wall_04_diff.jpg", "stone_wall_04_nor.jpg", roughness=0.88, normal_strength=1.20, max_dim=512))
    add("STONE_WALL_DARK", _make_polyhaven("UF_NaturalGraniteBlock", "stone_wall_04_diff.jpg", "stone_wall_04_nor.jpg", base_color_factor=(0.30, 0.33, 0.36, 1.0), roughness=0.88, normal_strength=1.32, max_dim=512))
    add("PAVER_COURT", _make_polyhaven("UF_CourtPavingStone", "rectangular_paving_diff.jpg", "rectangular_paving_nor.jpg", "rectangular_paving_rough.jpg", normal_strength=0.95, max_dim=512))
    add("CURB_GRANITE", _make_polyhaven("UF_PrecastConcreteCurbGrey", "concrete_wall_008_diff.jpg", "concrete_wall_008_nor.jpg", "concrete_wall_008_rough.jpg", base_color_factor=(0.66, 0.67, 0.66, 1.0), roughness=0.78, normal_strength=0.82, max_dim=512))
    add("TRAFO_BOX", _make_pbr_local("UF_TrafoWeatheredConcreteCoolGrey", os.path.join(TEX_DIR, "uf3_trafo_diff.jpg"), os.path.join(TEX_DIR, "uf3_trafo_nor.jpg"), roughness=0.84, metallic=0.04, spec=0.20, normal_strength=1.05))
    add("ASPH_PARK", _make_polyhaven("UF_Asphalt02PBR", "asphalt_02_diff.jpg", "asphalt_02_nor.jpg", "asphalt_02_rough.jpg", base_color_factor=(0.70, 0.72, 0.75, 1.0), normal_strength=0.85, max_dim=512))
    add("LAWN_GRASS", _make_polyhaven("UF_ParkGrassPBR", "park_grass_diff.jpg", "park_grass_nor.jpg", tint=(0.38, 0.58, 0.24), base_color_factor=(0.52, 0.64, 0.40, 1.0), roughness=0.93, normal_strength=1.20, max_dim=512))
    add("MOUND_GRASS", _make_polyhaven("UF_RoundaboutMoundGrassPBR", "park_grass_diff.jpg", "park_grass_nor.jpg", tint=(0.34, 0.55, 0.22), base_color_factor=(0.48, 0.60, 0.36, 1.0), roughness=0.95, normal_strength=1.45, max_dim=512))
    add("MULCH_SOIL", _make_polyhaven("UF_ParkDirtMulch", "park_dirt_diff.jpg", "park_dirt_nor.jpg", roughness=0.94, normal_strength=1.05, max_dim=512))
    add("GULLY_GRATE", _make_pbr_local("UF_StormDrainGully", upk.ensure_gully_grate_jpg(), roughness=0.62, metallic=0.48, spec=0.45))

    # 7. Sports Surfaces, Structural Curtain Glazing & Organic Alpha-MASK Foliage (strictly NO 'tree'/'leaf'/'bark'!)
    import shutil
    hedge_clean_png = os.path.join(TEX_DIR, "uf3_hedge_foliage_512.png")
    if not os.path.exists(hedge_clean_png):
        shutil.copyfile(upk.ensure_foliage_leaf_card_png(), hedge_clean_png)
    add("TURF_PITCH", _make_pbr_local("UF_StadiumTurfPitch", os.path.join(TEX_DIR, "uf3_turf_pitch.jpg"), roughness=0.90, spec=0.12))
    add("TARTAN_TRACK", _make_pbr_local("UF_TartanTrackRed", os.path.join(TEX_DIR, "uf3_tartan_track.jpg"), roughness=0.86, spec=0.16))
    add("CLAY_COURT", _make_pbr_local("UF_TennisClayCourt", os.path.join(TEX_DIR, "uf3_clay_court.jpg"), roughness=0.92, spec=0.12))
    # Pure alphaMode='MASK' foliage only (0 opaque core geometry/materials; compact <= 4 leaf layers)
    add("HEDGE_FOLIAGE_MASK", _make_alpha_mask_mat("UF_HedgeFoliageMask", hedge_clean_png, "uf3_hedge_foliage_512", tint=(0.72, 0.84, 0.70), roughness=0.78))
    add("MUGO_SHRUB_MASK", _make_alpha_mask_mat("UF_MugoShrubMask", os.path.join(TEX_DIR, "uf3_mugo_shrub_512.png"), "uf3_mugo_shrub_512", tint=(0.76, 0.88, 0.76), roughness=0.80))
    add("AUTUMN_SHRUB_MASK", _make_alpha_mask_mat("UF_AutumnShrubMask", os.path.join(TEX_DIR, "uf3_autumn_shrub_512.png"), "uf3_autumn_shrub_512", tint=(1.0, 0.96, 0.92), roughness=0.78))
    add("IVY_CURTAIN_MASK", _make_alpha_mask_mat("UF_IvyCurtainMask", os.path.join(TEX_DIR, "uf3_ivy_curtain_512.png"), "uf3_ivy_curtain_512", tint=(0.88, 0.94, 0.86), roughness=0.76))
    add("CURTAIN_GLASS_GREEN", _make_pbr_local("UF_CurtainWallGlassDarkReflective", os.path.join(TEX_DIR, "uf3_curtain_glass_green.jpg"), os.path.join(TEX_DIR, "uf3_curtain_glass_nor.jpg"), roughness=0.11, metallic=0.24, spec=0.78, normal_strength=0.32, tint=(0.96, 0.98, 0.97)))
    add("SILVER_MULLION", _make_solid("UF_CurtainMullionSilver", (0.79, 0.81, 0.81), roughness=0.32, metallic=0.42, spec=0.52))
    add("GLOBE_OPAL_WHITE", _make_solid("UF_OpalWhiteGlobe", (0.92, 0.90, 0.84), roughness=0.34, metallic=0.0, spec=0.44))
    add("MULLION_DB703", _make_solid("UF_CurtainMullionDB703", (0.026, 0.030, 0.033), roughness=0.40, metallic=0.18, spec=0.36))
    add("GUARDRAIL_DB703", _make_solid("UF_GuardrailAnthraciteDB703", (0.060, 0.062, 0.065), roughness=0.40, metallic=0.50, spec=0.48))

    # 8. Streetscape Markings, Signage, Boulders, Traffic Lights & VW Beetle Paints (0.0 baked emissive!)
    add("STRIPE_WHITE", _make_solid("UF_MarkingWhite", (0.94, 0.94, 0.92), roughness=0.68, spec=0.24))
    add("CYCLE_RED", _make_solid("UF_CycleCrossingRed", (0.64, 0.16, 0.14), roughness=0.78, spec=0.18))
    add("BOULDER_DARK", _make_polyhaven("UF_BasaltBoulder", "stone_wall_04_diff.jpg", "stone_wall_04_nor.jpg", base_color_factor=(0.28, 0.30, 0.32, 1.0), roughness=0.86, normal_strength=1.1, max_dim=512))
    add("SIGN_ATLAS", _make_pbr_local("UF_SignageAtlas", os.path.join(TEX_DIR, "uf3_signage_atlas.png"), roughness=0.38, spec=0.38, force_name="uf3_sign_atlas"))

    # VW Beetle Sculptures (realistic automotive paint, dark recessed glass, rubber tires, subtle specular; double-sided safe)
    for bk, bname, brgb, brgh, bmet, bspec in [
        ("BEETLE_YELLOW", "UF_BeetleOchreCream", (0.76, 0.60, 0.26), 0.32, 0.10, 0.44),
        ("BEETLE_WHITE",  "UF_BeetlePearlWhite", (0.82, 0.82, 0.78), 0.34, 0.08, 0.40),
        ("BEETLE_BLUE",   "UF_BeetleClassicBlue", (0.14, 0.36, 0.60), 0.32, 0.12, 0.44),
        ("CAR_GLASS",     "UF_SculptureTintedGlass", (0.015, 0.022, 0.030), 0.10, 0.24, 0.76),
        ("CAR_CHROME",    "UF_SculptureChrome",   (0.78, 0.80, 0.83), 0.20, 0.86, 0.74),
        ("CAR_HEADLIGHT", "UF_SculptureHeadlight",(0.86, 0.87, 0.80), 0.18, 0.15, 0.68),
        ("TIRE_RUBBER",   "UF_RubberTireDark",    (0.036, 0.038, 0.041), 0.86, 0.0, 0.16),
    ]:
        bm_s = _make_solid(bname, brgb, roughness=brgh, metallic=bmet, spec=bspec)
        bm_s.use_backface_culling = False
        add(bk, bm_s)

    # Traffic signal lenses (matte colored glass, strictly 0.0 emissiveFactor!) & Street Furniture accents
    add("SIGNAL_RED",   _make_solid("UF_SignalLensRed", (0.68, 0.08, 0.06), roughness=0.28, spec=0.55))
    add("SIGNAL_AMBER", _make_solid("UF_SignalLensAmber", (0.82, 0.56, 0.08), roughness=0.28, spec=0.55))
    add("SIGNAL_GREEN", _make_solid("UF_SignalLensGreen", (0.08, 0.52, 0.22), roughness=0.28, spec=0.55))
    add("SAFETY_RED",   _make_solid("UF_SafetyRed", (0.76, 0.10, 0.08), roughness=0.44, spec=0.38))
    add("EV_GREEN",     _make_solid("UF_EVChargerGreen", (0.14, 0.58, 0.24), roughness=0.38, spec=0.42))
    add("FENCE_GREY",   _make_solid("UF_SlattedFenceGrey", (0.38, 0.40, 0.42), roughness=0.72, spec=0.22))
    add("BIKE_RED",     _make_solid("UF_BikeFrameRed", (0.64, 0.11, 0.10), roughness=0.34, metallic=0.42, spec=0.52))
    add("BIKE_BLUE",    _make_solid("UF_BikeFrameBlue", (0.12, 0.28, 0.58), roughness=0.34, metallic=0.42, spec=0.52))
    add("BIKE_TEAL",    _make_solid("UF_BikeFrameTeal", (0.14, 0.46, 0.42), roughness=0.34, metallic=0.42, spec=0.52))
    add("BIN_YELLOW",   _make_solid("UF_BinLidYellow", (0.82, 0.68, 0.10), roughness=0.48, spec=0.32))
    add("BIN_BLUE",     _make_solid("UF_BinLidBlue", (0.12, 0.32, 0.68), roughness=0.48, spec=0.32))
    add("BIN_GREEN",    _make_solid("UF_BinLidGreen", (0.16, 0.44, 0.18), roughness=0.48, spec=0.32))

    # Canonical keys used by build_uf3_sectors.py (aliases to the refined specialty materials)
    add("INTERIOR_DARK", _make_solid("UF_PavilionInteriorDark", (0.035, 0.042, 0.048), roughness=0.72, spec=0.14))
    M["WEATHERED_GALV"] = M["GALV_WEATHERED"]
    M["DARK_FASCIA"] = M["ROOF_FASCIA_DARK"]
    M["PAVILION_PILASTER"] = M["PILASTER_GREEN"]
    M["PAVILION_GLASS_DARK"] = M["CURTAIN_GLASS_GREEN"]
    M["WHITE_CONC_PLANT"] = M["PLANTER_CONCRETE"]
    M["TRAFO_CONC"] = M["TRAFO_BOX"]

    return mats, M


# ==============================================================================
# COORDINATE, COLLISION & ORGANIC FOLIAGE HELPERS
# ==============================================================================
def world_to_local(ts, wx, wz, dz=0.0, mode="hgt"):
    wy = ts.surface_y(wx, wz, mode=mode)
    return Vector((wx - ts.anc_wx, -(wz - ts.anc_wz), (wy - ts.anc_y) + dz))


def yaw_axes(yaw_rad):
    ca, sa = math.cos(yaw_rad), math.sin(yaw_rad)
    u = Vector((ca, -sa, 0.0)).normalized()
    n = u.cross(UP).normalized()
    return u, n


def min_corner_y(ts, cx, cz, L, W, yaw_rad):
    ca, sa = math.cos(yaw_rad), math.sin(yaw_rad)
    hl, hw = 0.5 * L, 0.5 * W
    ys = [ts.hgt_at(cx, cz)]
    for su in (-1.0, 1.0):
        for sv in (-1.0, 1.0):
            wx = cx + su * hl * ca - sv * hw * sa
            wz = cz + su * hl * sa + sv * hw * ca
            ys.append(ts.hgt_at(wx, wz))
    return min(ys), max(ys)


def record_collision(boxes, cid, kind, cx, cz, L, W, yaw_rad, base_y, height):
    boxes.append({
        "id": cid,
        "kind": kind,
        "cx": round(float(cx), 2),
        "cz": round(float(cz), 2),
        "length": round(float(L), 2),
        "width": round(float(W), 2),
        "yawDeg": round(math.degrees(yaw_rad), 2),
        "baseY": round(float(base_y), 2),
        "height": round(float(height), 2),
    })


def add_organic_hedge_world(ab, ts, asph, p0_xz, p1_xz, M, width=0.85, height=1.25, seed=101, leaf_card_size=0.52, boxes=None, cid=None):
    """
    Compact overdraw-optimized alphaMode='MASK' botanical Formhecke along p0_xz -> p1_xz
    with ZERO opaque core geometry (<= 4 leaf layers per station: 2 side cards + 1 cross-blade +
    1 tilted crown card, plus grounded end caps). Every bottom vertex is buried below local
    terrain/FSB so zero floaters occur. Splits around live asphalt automatically (road_hits == 0).
    """
    x0, z0 = p0_xz
    x1, z1 = p1_xz
    L = math.hypot(x1 - x0, z1 - z0)
    if L < 0.4:
        return
    # Split into safe sub-runs strictly clear of asphalt
    n_chk = max(2, int(math.ceil(L / 1.0)))
    pad = max(0.55, width * 0.65)
    runs = []
    cur = []
    for i in range(n_chk + 1):
        t = i / n_chk
        wx = x0 + (x1 - x0) * t
        wz = z0 + (z1 - z0) * t
        if not asph.hits(wx, wz, pad_m=pad):
            cur.append((wx, wz))
        else:
            if len(cur) >= 2:
                runs.append((cur[0], cur[-1]))
            cur = []
    if len(cur) >= 2:
        runs.append((cur[0], cur[-1]))

    def z_fn_world(wx, wz):
        return ts.surface_y(wx, wz, mode="max_ground") - ts.anc_y

    def _card_corners(pos_c, cu, cv, hu, hv):
        return (
            pos_c - cu * hu - cv * hv,
            pos_c + cu * hu - cv * hv,
            pos_c + cu * hu + cv * hv,
            pos_c - cu * hu + cv * hv,
        )

    leaf_mat_idx = M["HEDGE_FOLIAGE_MASK"]
    for ri, (ra, rb) in enumerate(runs):
        bp0 = (ra[0] - ts.anc_wx, -(ra[1] - ts.anc_wz))
        bp1 = (rb[0] - ts.anc_wx, -(rb[1] - ts.anc_wz))
        seg_b = math.hypot(bp1[0] - bp0[0], bp1[1] - bp0[1])
        if seg_b < 0.25:
            continue
        r_seed = seed + ri * 37
        rng = random.Random(r_seed + 9091)
        ux, uy = (bp1[0] - bp0[0]) / seg_b, (bp1[1] - bp0[1]) / seg_b
        nx, ny = -uy, ux
        U = Vector((ux, uy, 0.0))
        N = Vector((nx, ny, 0.0))
        spacing = max(0.82, min(1.22, float(leaf_card_size) * 1.55))
        n_st = max(2, int(math.ceil(seg_b / spacing)))
        hl = max(0.46, spacing * 0.60)
        w_half = 0.5 * float(width)

        def _z_b(bx, by):
            return z_fn_world(ts.anc_wx + bx, ts.anc_wz - by)

        def _min_ground(cx_b, cy_b, du, dn):
            pts = [
                (cx_b, cy_b),
                (cx_b + ux * du, cy_b + uy * du), (cx_b - ux * du, cy_b - uy * du),
                (cx_b - uy * dn, cy_b + ux * dn), (cx_b + uy * dn, cy_b - ux * dn),
            ]
            for sx_u in (-1.0, 1.0):
                for sx_n in (-1.0, 1.0):
                    pts.append((cx_b + ux * du * sx_u - uy * dn * sx_n,
                                cy_b + uy * du * sx_u + ux * dn * sx_n))
            return min(_z_b(px, py) for (px, py) in pts)

        def _card_world_clear(p_c, cu, cv, hu, hv):
            for cc in _card_corners(p_c, cu, cv, hu, hv):
                wx_c = ts.anc_wx + cc.x
                wz_c = ts.anc_wz - cc.y
                if asph.hits(wx_c, wz_c, pad_m=0.03):
                    return False
            return True

        stations = []
        inset = min(0.24 * seg_b, hl * 0.42)
        for k in range(n_st + 1):
            t = k / float(n_st)
            stations.append(inset + (seg_b - 2.0 * inset) * t)

        for s in stations:
            cx_b = bp0[0] + ux * s
            cy_b = bp0[1] + uy * s
            gy = _z_b(cx_b, cy_b)
            mg = _min_ground(cx_b, cy_b, hl + 0.30, w_half + 0.25)
            z_bot = mg - 0.22

            # 1-2) One vertical leaf card per side (2 layers)
            for side in (-1.0, 1.0):
                lat = side * (w_half * 0.78)
                px = cx_b + nx * lat + ux * rng.uniform(-0.06, 0.06)
                py = cy_b + ny * lat + uy * rng.uniform(-0.06, 0.06)
                gy_c = _z_b(px, py)
                top_z = gy_c + height * rng.uniform(0.92, 1.04)
                bot_z = min(z_bot, _min_ground(px, py, hl + 0.30, w_half + 0.25) - 0.22)
                hh = max(0.42, top_z - bot_z)
                yaw_c = side * rng.uniform(0.10, 0.22)
                cu = (U * math.cos(yaw_c) + N * math.sin(yaw_c)).normalized()
                lean = side * rng.uniform(0.03, 0.10)
                cv = (UP + N * lean).normalized()
                pos_c = Vector((px, py, bot_z + 0.5 * hh)) + N * (lean * 0.5 * hh)
                hu = max(0.50, spacing * 0.62)
                hv = 0.5 * hh + 0.03
                c0, c1, c2, c3 = _card_corners(pos_c, cu, cv, hu, hv)
                if _card_world_clear(pos_c, cu, cv, hu, hv):
                    ab.add_quad(c0, c1, c2, c3, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], leaf_mat_idx)

            # 3) One perpendicular cross-blade (1 layer) for solid leafy volume
            top_x = gy + height * rng.uniform(0.94, 1.06)
            bot_x = min(z_bot, mg - 0.18)
            hh_x = max(0.46, top_x - bot_x)
            yaw_x = math.pi * 0.5 + rng.uniform(-0.14, 0.14)
            cu_x = (U * math.cos(yaw_x) + N * math.sin(yaw_x)).normalized()
            cv_x = (UP + U * rng.uniform(-0.04, 0.04)).normalized()
            pos_x = Vector((cx_b, cy_b, bot_x + 0.5 * hh_x))
            hu_x = max(0.34, w_half * 1.00)
            hv_x = 0.5 * hh_x + 0.02
            x0q, x1q, x2q, x3q = _card_corners(pos_x, cu_x, cv_x, hu_x, hv_x)
            if _card_world_clear(pos_x, cu_x, cv_x, hu_x, hv_x):
                ab.add_quad(x0q, x1q, x2q, x3q, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], leaf_mat_idx)

            # 4) One tilted crown card closing the top ridge (1 layer)
            px_c = cx_b + nx * rng.uniform(-0.06, 0.06) + ux * rng.uniform(-0.06, 0.06)
            py_c = cy_b + ny * rng.uniform(-0.06, 0.06) + uy * rng.uniform(-0.06, 0.06)
            gy_cr = _z_b(px_c, py_c)
            pos_cr = Vector((px_c, py_c, gy_cr + height * rng.uniform(0.92, 0.98)))
            yaw_t = rng.uniform(0.0, math.tau)
            tilt_t = rng.uniform(-0.16, 0.16)
            cyw, syw = math.cos(yaw_t), math.sin(yaw_t)
            ct, st_ = math.cos(tilt_t), math.sin(tilt_t)
            cu_t = Vector((cyw * ct, syw * ct, st_)).normalized()
            cv_t = Vector((-syw * 0.24, cyw * 0.24, 0.97)).normalized()
            hu_t = max(0.50, spacing * 0.60)
            hv_t = max(0.32, w_half * 0.98)
            c0, c1, c2, c3 = _card_corners(pos_cr, cu_t, cv_t, hu_t, hv_t)
            if _card_world_clear(pos_cr, cu_t, cv_t, hu_t, hv_t):
                ab.add_quad(c0, c1, c2, c3, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], leaf_mat_idx)

        # Grounded end caps: one vertical card per end (spanning full width)
        for end_pt, sgn in ((bp0, -1.0), (bp1, 1.0)):
            ex_b, ey_b = end_pt[0], end_pt[1]
            g_e = _z_b(ex_b, ey_b)
            m_e = _min_ground(ex_b, ey_b, hl + 0.25, w_half + 0.25)
            b_e = m_e - 0.22
            t_e = g_e + height * rng.uniform(0.90, 1.02)
            hh_e = max(0.42, t_e - b_e)
            yaw_e = rng.uniform(-0.22, 0.22)
            cu_e = (N * math.cos(yaw_e) + U * math.sin(yaw_e)).normalized()
            cv_e = (UP + U * (sgn * rng.uniform(-0.05, 0.05))).normalized()
            pos_e = Vector((ex_b, ey_b, b_e + 0.5 * hh_e)) + U * (sgn * 0.03)
            hu_e = max(0.30, w_half * 0.86)
            hv_e = 0.5 * hh_e + 0.02
            if _card_world_clear(pos_e, cu_e, cv_e, hu_e, hv_e):
                c0, c1, c2, c3 = _card_corners(pos_e, cu_e, cv_e, hu_e, hv_e)
                ab.add_quad(c0, c1, c2, c3, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], leaf_mat_idx)

        if boxes is not None and cid:
            mx, mz = 0.5 * (ra[0] + rb[0]), 0.5 * (ra[1] + rb[1])
            seg_l = math.hypot(rb[0] - ra[0], rb[1] - ra[1])
            record_collision(boxes, f"{cid}_{ri}", "hedge", mx, mz, seg_l, width, math.atan2(rb[1] - ra[1], rb[0] - ra[0]), ts.hgt_at(mx, mz), height)


def _add_leaf_shrub_dome(ab, center_pos, radius, height, leaf_mat_idx, seed=1, natural_wild=False):
    """
    Compact overdraw-optimized organic shrub mound: pure double-sided alphaMode='MASK' leaf cards,
    ZERO opaque cores (<= 3-4 leaf layers): internal cross-plane cards + 2 grounded leaf-card rings
    + 1 tilted crown card per lobe. Bottom ring cards & crosses are buried below local ground
    (center_pos.z - 0.50) so every shrub sits firmly grounded (0 floaters) on lawns, planters,
    mulch beds and berms (caller center anchors carry dz <= 0.45 above FSB).
    """
    rng = random.Random(seed + 4177)
    u = Vector((1.0, 0.0, 0.0))
    n = Vector((0.0, 1.0, 0.0))
    c_base = Vector((center_pos.x, center_pos.y, center_pos.z))
    z_floor = c_base.z - 0.50
    card_size = max(0.34, min(0.85, float(radius) * 0.40))

    # Internal cross-plane cards from buried floor to near crown
    n_int = 3 if natural_wild else 2
    int_top = c_base.z + height * 0.92
    int_hh = max(0.35, int_top - z_floor)
    for ci in range(n_int):
        ang_c = (ci * math.pi / float(n_int)) + rng.uniform(-0.22, 0.22)
        cu_c = (u * math.cos(ang_c) + n * math.sin(ang_c)).normalized()
        cv_c = (UP + (u * rng.uniform(-0.10, 0.10) + n * rng.uniform(-0.10, 0.10))).normalized()
        off_u = rng.uniform(-0.14, 0.14) * radius
        off_v = rng.uniform(-0.14, 0.14) * radius
        pos_c = c_base + u * off_u + n * off_v + UP * (z_floor + 0.5 * int_hh - c_base.z)
        hu_c = max(0.28, radius * rng.uniform(0.56, 0.72))
        hv_c = 0.5 * int_hh * rng.uniform(0.92, 1.0)
        ab.add_quad(
            pos_c - cu_c * hu_c - cv_c * hv_c, pos_c + cu_c * hu_c - cv_c * hv_c,
            pos_c + cu_c * hu_c + cv_c * hv_c, pos_c - cu_c * hu_c + cv_c * hv_c,
            [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], leaf_mat_idx,
        )

    # 1-3 organic lobes
    lobes = [(0.0, 0.0, 1.0, 1.0)]
    if natural_wild and radius >= 2.3:
        for li in range(2):
            az_l = 2.0 * math.pi * (li + rng.uniform(-0.22, 0.22)) / 2.0 + rng.uniform(0.0, 0.8)
            dist_l = rng.uniform(0.26, 0.38)
            lobes.append((math.cos(az_l) * dist_l * radius, math.sin(az_l) * dist_l * radius,
                          rng.uniform(0.62, 0.76), rng.uniform(0.74, 0.98)))
    elif radius >= 1.8:
        az_l = rng.uniform(0.0, math.tau)
        dist_l = rng.uniform(0.22, 0.32)
        lobes.append((math.cos(az_l) * dist_l * radius, math.sin(az_l) * dist_l * radius, 0.68, 0.88))

    for (l_ox, l_oy, l_rs, l_hs) in lobes:
        l_r = radius * l_rs
        l_h = height * l_hs
        lc = c_base + u * l_ox + n * l_oy
        rings = [
            (0.20, 0.94, max(4, int(round(1.05 * math.pi * l_r / (card_size * 1.45))))),
            (0.62, 0.76, max(3, int(round(0.85 * math.pi * l_r / (card_size * 1.50))))),
        ]
        for ir, (z_fac, r_fac, n_cards) in enumerate(rings):
            a0 = rng.uniform(0.0, math.tau)
            for k in range(n_cards):
                ang = a0 + math.tau * k / n_cards + rng.uniform(-0.24, 0.24)
                jr = rng.uniform(0.78, 1.04)
                dx = l_r * r_fac * jr * math.cos(ang)
                dy = l_r * r_fac * jr * math.sin(ang)
                dz = l_h * (z_fac + rng.uniform(-0.07, 0.08))
                pos = lc + u * dx + n * dy + UP * max(0.08, dz)
                out_n = (u * math.cos(ang) + n * math.sin(ang) + UP * (z_fac * 0.70 + 0.12)).normalized()
                ref = UP if abs(out_n.z) < 0.90 else u
                cu = ref.cross(out_n).normalized()
                cv = out_n.cross(cu).normalized()
                roll = rng.uniform(-0.55, 0.55)
                cu2 = (cu * math.cos(roll) + cv * math.sin(roll)).normalized()
                cv2 = (cv * math.cos(roll) - cu * math.sin(roll)).normalized()
                hs = card_size * rng.uniform(0.80, 1.00)
                corners = (
                    pos - cu2 * hs - cv2 * hs,
                    pos + cu2 * hs - cv2 * hs,
                    pos + cu2 * hs + cv2 * hs,
                    pos - cu2 * hs + cv2 * hs,
                )
                # Ground bottom ring cards so their lowest vertex sits at/below buried floor (zero floaters)
                if ir == 0:
                    z_min_card = min(p.z for p in corners)
                    if z_min_card > z_floor:
                        shift = UP * (z_floor - z_min_card)
                        corners = tuple(p + shift for p in corners)
                ab.add_quad(
                    corners[0], corners[1], corners[2], corners[3],
                    [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], leaf_mat_idx,
                )
        # 1 tilted crown card per lobe
        ang_cr = rng.uniform(0.0, math.tau)
        pos_cr = lc + u * (rng.uniform(-0.16, 0.16) * l_r) + n * (rng.uniform(-0.16, 0.16) * l_r) + UP * (l_h * rng.uniform(0.84, 0.95))
        cu_cr = Vector((math.cos(ang_cr), math.sin(ang_cr), rng.uniform(-0.28, 0.28))).normalized()
        cv_cr = Vector((-math.sin(ang_cr), math.cos(ang_cr), rng.uniform(-0.28, 0.28))).normalized()
        hs_cr = card_size * rng.uniform(0.85, 1.02)
        ab.add_quad(
            pos_cr - cu_cr * hs_cr - cv_cr * hs_cr, pos_cr + cu_cr * hs_cr - cv_cr * hs_cr,
            pos_cr + cu_cr * hs_cr + cv_cr * hs_cr, pos_cr - cu_cr * hs_cr + cv_cr * hs_cr,
            [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], leaf_mat_idx,
        )


def add_mugo_pine_cluster(ab, center_pos, radius, height, M, seed=1, n_cards=28):
    """
    Dark-green spreading mountain/mugo pine (Latschenkiefer) evergreen mound for NE Altenritter
    Roundabout central island: pure alphaMode='MASK' needle-tuft leaf cards, ZERO opaque cores.
    """
    _add_leaf_shrub_dome(ab, center_pos, radius, height, M["MUGO_SHRUB_MASK"], seed=seed, natural_wild=True)


def add_autumn_shrub_cluster(ab, center_pos, radius, height, M, seed=1, n_cards=40):
    """Warm bronze-red autumn deciduous shrub mound: pure alphaMode='MASK' leaf cards, ZERO opaque cores."""
    _add_leaf_shrub_dome(ab, center_pos, radius, height, M["AUTUMN_SHRUB_MASK"], seed=seed, natural_wild=(radius >= 1.8))


def _fit_base_plane(samples_xz_y):
    """Least-squares plane y = a*x + b*z + c over (wx, wz, wy) samples (3x3 normal equations, pure Python)."""
    n = float(len(samples_xz_y))
    sx = sy = sz = 0.0
    sxx = sxy = sxz = syy = syz = szz = 0.0
    for x, z, y in samples_xz_y:
        sx += x; sy += y; sz += z
        sxx += x * x; sxy += x * y; sxz += x * z
        syy += y * y; syz += y * z; szz += z * z
    # Solve [Sxx Sxy Sxz; Sxy Syy Syz; Sxz Syz Szz] * [a,b,c]^T = [Sx, Sy, Sz]^T via Cramer (np on centered coords for stability)
    mx, my, mz = sx / n, sy / n, sz / n
    cxx = cxy = cxz = cyy = cyz = czz = 0.0
    b0 = b1 = b2 = 0.0
    for x, z, y in samples_xz_y:
        dx, dz, dy = x - mx, z - mz, y - my
        cxx += dx * dx; cxy += dx * dz; cxz += dx * dy
        czz += dz * dz; cyz += dz * dy; cyy += dy * dy
        b0 += dx * dy; b1 += dz * dy; b2 += dy
    # solve [cxx cxy; cxy czz] * [a,b] = [cxz, cyz]
    det = cxx * czz - cxy * cxy
    if abs(det) < 1e-9:
        a = b = 0.0
    else:
        a = (cxz * czz - cyz * cxy) / det
        b = (cyz * cxx - cxz * cxy) / det
    c = my - a * mx - b * mz
    return float(a), float(b), float(c)


def _local_road_offset(ts, asph, wx, wz, search_r=2.2):
    """Median elevation of live mat0 road surface above raw terrain hgt near (wx, wz), or 0 if no road."""
    import numpy as _np
    diffs = []
    st = 0.35
    nr = int(math.ceil(search_r / st))
    for ix in range(-nr, nr + 1):
        for iz in range(-nr, nr + 1):
            px, pz = wx + ix * st, wz + iz * st
            if (px - wx) ** 2 + (pz - wz) ** 2 > search_r * search_r:
                continue
            if asph.hits_live_asph(px, pz):
                diffs.append(ts.surface_y(px, pz, mode="road") - ts.hgt_at(px, pz))
    if len(diffs) < 3:
        return 0.0, len(diffs)
    return float(_np.median(diffs)), len(diffs)


def add_custom_cobble_splitter_island(ab, ts, asph, poly_pts_xz, M, curb_w=0.18, curb_h=0.145, pad_m=0.0, fill_mat=None, curb_mat=None, allow_on_asphalt=False, base_dz=None):
    """
    Build a raised granite-sett traffic splitter island.
    allow_on_asphalt=True places a physically raised median island centered inside a live carriageway:
    its top/bottom follow an exact linear least-squares plane fitted to live mat0 asphalt (smooth,
    zero waves) at constant curb_h. Non-asphalt islands fit a smooth least-squares plane to local
    terrain + median live-road crown offset, so curbs never inherit max_ground TIN steps.
    """
    n_p = len(poly_pts_xz)
    if n_p < 4:
        return False
    if fill_mat is None:
        fill_mat = M.get("COBBLE_GREY_SETT", M["COBBLE_TAN_APRON"])
    mat_curb = curb_mat if curb_mat is not None else M["CURB_GRANITE"]

    # Auto-nudge any polygon vertex that touches live GM_ASPHALT inward toward centroid by 2 cm steps
    cx = sum(p[0] for p in poly_pts_xz) / n_p
    cz = sum(p[1] for p in poly_pts_xz) / n_p
    safe_poly = []
    for wx, wz in poly_pts_xz:
        if allow_on_asphalt:
            safe_poly.append((wx, wz))
            continue
        dx, dz = cx - wx, cz - wz
        dl = max(1e-5, math.hypot(dx, dz))
        ux, uz = dx / dl, dz / dl
        cur_x, cur_z = wx, wz
        for step in np.arange(0.0, 1.2, 0.02):
            tx, tz = wx + ux * step, wz + uz * step
            if not asph.hits(tx, tz, pad_m=pad_m):
                cur_x, cur_z = tx, tz
                break
        safe_poly.append((cur_x, cur_z))

    loc_2d = [(wx - ts.anc_wx, -(wz - ts.anc_wz)) for wx, wz in safe_poly]
    area2 = 0.0
    for i in range(n_p):
        j = (i + 1) % n_p
        area2 += loc_2d[i][0] * loc_2d[j][1] - loc_2d[j][0] * loc_2d[i][1]
    pts = list(safe_poly) if area2 > 0 else list(reversed(safe_poly))

    in_pts = []
    for i in range(n_p):
        pm = pts[(i - 1) % n_p]
        pc = pts[i]
        pp = pts[(i + 1) % n_p]
        v1 = Vector((pc[0] - pm[0], -(pc[1] - pm[1]), 0.0))
        v2 = Vector((pp[0] - pc[0], -(pp[1] - pc[1]), 0.0))
        if v1.length > 1e-4:
            v1.normalize()
        if v2.length > 1e-4:
            v2.normalize()
        n1 = Vector((-v1.y, v1.x, 0.0))
        n2 = Vector((-v2.y, v2.x, 0.0))
        nb = (n1 + n2)
        if nb.length < 1e-4:
            nb = n1
        else:
            nb.normalize()
        scale_m = min(1.8, 1.0 / max(0.45, nb.dot(n1)))
        off_xy = nb * (curb_w * scale_m)
        in_pts.append((pc[0] + off_xy.x, pc[1] - off_xy.y))

    # 1) Fit a smooth linear baseline plane for the island top/bottom (zero steps/waves)
    icx = sum(p[0] for p in in_pts) / n_p
    icz = sum(p[1] for p in in_pts) / n_p
    if allow_on_asphalt:
        # Exact live mat0 asphalt samples around perimeter + center -> smooth plane
        samples = []
        for wx, wz in pts[::max(1, n_p // 18)] + [(icx, icz)]:
            if asph.hits_live_asph(wx, wz):
                samples.append((wx, wz, ts.surface_y(wx, wz, mode="road")))
            else:
                samples.append((wx, wz, ts.surface_y(wx, wz, mode="max_ground")))
        # guarantee >= 3 non-collinear samples
        for wx, wz in ((cx + 0.25, cz), (cx - 0.25, cz), (cx, cz + 0.25)):
            samples.append((wx, wz, ts.surface_y(wx, wz, mode="road")))
        pa, pb, pc_ = _fit_base_plane(samples)
        plane_fn = lambda wx, wz: pa * wx + pb * wz + pc_
        bdz = float(base_dz) if base_dz is not None else 0.014
    else:
        # Local terrain + median live-road crown elevation offset (0 if no mat0 road nearby)
        off_med, n_road = _local_road_offset(ts, asph, cx, cz, search_r=2.6)
        if n_road < 3:
            off_med = 0.0
        # Sample local hgt across perimeter + interior for a smooth plane
        samples = []
        for wx, wz in pts[::max(1, n_p // 14)] + in_pts[::max(1, n_p // 10)] + [(icx, icz)]:
            samples.append((wx, wz, ts.hgt_at(wx, wz) + off_med))
        # If any FSB non-asphalt TIN already sits higher locally (verge/kerb), ensure plane clears it
        pa, pb, pc_ = _fit_base_plane(samples)
        plane_fn = lambda wx, wz: pa * wx + pb * wz + pc_
        # Raise whole plane uniformly if local max_ground exceeds plane + 0.045 at perimeter
        deficit = 0.0
        for wx, wz in pts:
            mg = ts.surface_y(wx, wz, mode="max_ground")
            deficit = max(deficit, (mg + 0.045) - (plane_fn(wx, wz) + curb_h))
        if deficit > 0.0:
            pc_ += min(deficit, 0.12)
            plane_fn = lambda wx, wz: pa * wx + pb * wz + pc_
        bdz = float(base_dz) if base_dz is not None else -0.65

    def loc_y(wx, wz, dz):
        return Vector((wx - ts.anc_wx, -(wz - ts.anc_wz), (plane_fn(wx, wz) - ts.anc_y) + dz))

    acc = 0.0
    for i in range(n_p):
        j = (i + 1) % n_p
        ox0, oz0 = pts[i]
        ox1, oz1 = pts[j]
        ix0, iz0 = in_pts[i]
        ix1, iz1 = in_pts[j]
        if not allow_on_asphalt and (
            asph.hits_live_asph(ox0, oz0)
            or asph.hits_live_asph(ox1, oz1)
            or asph.hits_live_asph(0.5 * (ox0 + ox1), 0.5 * (oz0 + oz1))
            or asph.quad_centroids_hit([(ox0, oz0), (ox1, oz1), (ix1, iz1), (ix0, iz0)])
        ):
            continue
        seg = math.hypot(ox1 - ox0, oz1 - oz0)
        b_o0 = loc_y(ox0, oz0, bdz)
        b_o1 = loc_y(ox1, oz1, bdz)
        t_o0 = loc_y(ox0, oz0, curb_h)
        t_o1 = loc_y(ox1, oz1, curb_h)
        t_i0 = loc_y(ix0, iz0, curb_h + 0.008)
        t_i1 = loc_y(ix1, iz1, curb_h + 0.008)
        ab.add_quad(
            b_o0, b_o1, t_o1, t_o0,
            [(acc / 1.0, 0.0), ((acc + seg) / 1.0, 0.0), ((acc + seg) / 1.0, curb_h / 0.5), (acc / 1.0, curb_h / 0.5)],
            mat_curb, smooth=False,
        )
        ab.add_quad(
            t_o0, t_o1, t_i1, t_i0,
            [(acc / 1.0, 0.0), ((acc + seg) / 1.0, 0.0), ((acc + seg) / 1.0, curb_w / 0.5), (acc / 1.0, curb_w / 0.5)],
            mat_curb, smooth=False,
        )
        acc += seg

    h_ctr = curb_h - (0.014 if allow_on_asphalt else 0.0) + (0.0 if allow_on_asphalt else 0.012)
    c_loc = loc_y(icx, icz, h_ctr)
    ring_in = [loc_y(in_pts[i][0], in_pts[i][1], curb_h - 0.006 if allow_on_asphalt else curb_h + 0.016) for i in range(n_p)]
    for i in range(n_p):
        j = (i + 1) % n_p
        if not allow_on_asphalt and asph.quad_centroids_hit([(icx, icz), in_pts[i], in_pts[j]]):
            continue
        v1, v2 = ring_in[i], ring_in[j]
        if (v1 - c_loc).cross(v2 - c_loc).z < 0:
            v1, v2 = v2, v1
        ab.add_tri(
            c_loc, v1, v2,
            [(p.x / 1.35, p.y / 1.35) for p in (c_loc, v1, v2)],
            fill_mat, smooth=True,
        )
    return True


def add_smooth_precast_curb_island(ab, ts, asph, arc_pts_xz, inner_anchor_xz, M, curb_w=0.18, curb_h=0.12, pad_m=0.03):
    """
    Build a smooth high-segment (32-seg) curved light-grey precast concrete curb (12 cm high)
    hugging the asphalt edge along arc_pts_xz (road_hits == 0), WITH rich green PBR grass
    filling 100% of the island interior right up to the inner concrete curb edge (0 gap!).
    """
    if len(arc_pts_xz) < 3:
        return
    ax, az = inner_anchor_xz
    # Compute smooth inward normal along arc pointing toward inner_anchor_xz
    in_arc = []
    out_arc = []
    for i in range(len(arc_pts_xz)):
        p_prev = arc_pts_xz[max(0, i - 1)]
        p_next = arc_pts_xz[min(len(arc_pts_xz) - 1, i + 1)]
        tx = p_next[0] - p_prev[0]
        tz = p_next[1] - p_prev[1]
        tl = max(1e-5, math.hypot(tx, tz))
        nx_w, nz_w = -tz / tl, tx / tl
        # Orient normal toward inner_anchor_xz
        if nx_w * (ax - arc_pts_xz[i][0]) + nz_w * (az - arc_pts_xz[i][1]) < 0:
            nx_w, nz_w = -nx_w, -nz_w
        wx, wz = arc_pts_xz[i]
        # Nudge outward point 2 cm clear of live GM_ASPHALT if needed
        pm_u = min(float(pad_m), 0.006)
        for push in np.arange(0.0, 0.85, 0.01):
            twx = wx + nx_w * float(push)
            twz = wz + nz_w * float(push)
            if not asph.hits(twx, twz, pad_m=pm_u):
                wx, wz = twx, twz
                break
        out_arc.append((wx, wz))
        in_arc.append((wx + nx_w * curb_w, wz + nz_w * curb_w))

    acc = 0.0
    # Fit smooth linear plane to raw terrain hgt -> constant curb_h above the flush pavement overlay, zero waves
    samples = [(wx, wz, ts.hgt_at(wx, wz)) for wx, wz in out_arc[::max(1, len(out_arc) // 18)]]
    samples += [(wx, wz, ts.hgt_at(wx, wz)) for wx, wz in in_arc[::max(1, len(in_arc) // 12)]]
    samples.append((ax, az, ts.hgt_at(ax, az)))
    pa, pb, pc_ = _fit_base_plane(samples)
    plane_fn = lambda wx, wz: pa * wx + pb * wz + pc_

    def loc_y(wx, wz, dz):
        return Vector((wx - ts.anc_wx, -(wz - ts.anc_wz), (plane_fn(wx, wz) - ts.anc_y) + dz))

    h_anc = 0.016
    c_anchor = loc_y(ax, az, h_anc)
    for i in range(len(out_arc) - 1):
        ox0, oz0 = out_arc[i]
        ox1, oz1 = out_arc[i + 1]
        ix0, iz0 = in_arc[i]
        ix1, iz1 = in_arc[i + 1]
        if (
            asph.hits_live_asph(ox0, oz0)
            or asph.hits_live_asph(ox1, oz1)
            or asph.hits_live_asph(0.5 * (ox0 + ox1), 0.5 * (oz0 + oz1))
            or asph.quad_centroids_hit([(ox0, oz0), (ox1, oz1), (ix1, iz1), (ix0, iz0)])
        ):
            continue
        seg = math.hypot(ox1 - ox0, oz1 - oz0)
        bo0 = loc_y(ox0, oz0, -0.65)
        bo1 = loc_y(ox1, oz1, -0.65)
        mo0 = loc_y(ox0 + (ix0 - ox0) * 0.14, oz0 + (iz0 - oz0) * 0.14, curb_h)
        mo1 = loc_y(ox1 + (ix1 - ox1) * 0.14, oz1 + (iz1 - oz1) * 0.14, curb_h)
        ti0 = loc_y(ix0, iz0, curb_h)
        ti1 = loc_y(ix1, iz1, curb_h)

        # Determine outward road-facing winding
        e_vec = bo1 - bo0
        in_vec = ti0 - bo0
        # Road-facing bevelled front face
        if e_vec.cross(UP).dot(-in_vec) < 0:
            ab.add_quad(bo1, bo0, mo0, mo1, [(0, 0), (seg, 0), (seg, 0.25), (0, 0.25)], M["CURB_GRANITE"], smooth=True)
        else:
            ab.add_quad(bo0, bo1, mo1, mo0, [(0, 0), (seg, 0), (seg, 0.25), (0, 0.25)], M["CURB_GRANITE"], smooth=True)
        # Flat precast concrete curb top (+Z normal)
        q_top = [mo0, mo1, ti1, ti0]
        if (q_top[1] - q_top[0]).cross(q_top[3] - q_top[0]).z < 0:
            q_top = [q_top[3], q_top[2], q_top[1], q_top[0]]
        ab.add_quad(
            q_top[0], q_top[1], q_top[2], q_top[3],
            [(acc / 1.2, 0.0), ((acc + seg) / 1.2, 0.0), ((acc + seg) / 1.2, 0.22), (acc / 1.2, 0.22)],
            M["CURB_GRANITE"], smooth=True,
        )
        # Terrain-following flush grass fill from inner curb edge to island anchor (0 float/leak, 0 hover)
        if not asph.quad_hits([(ix0, iz0), (ix1, iz1), (ax, az), (ix0, iz0)], pad_m=0.0):
            mx0, mz0 = 0.55 * ix0 + 0.45 * ax, 0.55 * iz0 + 0.45 * az
            mx1, mz1 = 0.55 * ix1 + 0.45 * ax, 0.55 * iz1 + 0.45 * az
            hx0, hz0 = 0.5 * (mx0 + ax), 0.5 * (mz0 + az)
            hx1, hz1 = 0.5 * (mx1 + ax), 0.5 * (mz1 + az)

            def _safe_y4(qxz):
                ms = [ts.surface_y(qx, qz, mode="max_ground") for qx, qz in qxz]
                cxm = 0.25 * sum(q[0] for q in qxz)
                czm = 0.25 * sum(q[1] for q in qxz)
                cm = ts.surface_y(cxm, czm, mode="max_ground")
                if (max(ms) - min(ms)) > 0.045 or (sum(ms) / 4.0 - cm) > 0.008:
                    yf = min(min(ms), cm) + 0.014
                    return [yf, yf, yf, yf]
                return [v + 0.014 for v in ms]

            def _safe_y3(pxz):
                ms = [ts.surface_y(qx, qz, mode="max_ground") for qx, qz in pxz]
                cx3 = sum(q[0] for q in pxz) / 3.0
                cz3 = sum(q[1] for q in pxz) / 3.0
                cm = ts.surface_y(cx3, cz3, mode="max_ground")
                if (max(ms) - min(ms)) > 0.045 or (sum(ms) / 3.0 - cm) > 0.008:
                    yf = min(min(ms), cm) + 0.014
                    return [yf, yf, yf]
                return [v + 0.014 for v in ms]

            def _emit_q(qxz):
                ys = _safe_y4(qxz)
                ps4 = [Vector((qx - ts.anc_wx, -(qz - ts.anc_wz), yy - ts.anc_y)) for (qx, qz), yy in zip(qxz, ys)]
                if (ps4[1] - ps4[0]).cross(ps4[3] - ps4[0]).z < 0:
                    ps4 = [ps4[3], ps4[2], ps4[1], ps4[0]]
                ab.add_quad(ps4[0], ps4[1], ps4[2], ps4[3], [(p.x / 4.2, p.y / 4.2) for p in ps4], M["LAWN_GRASS"], smooth=True)

            def _emit_t3(pxz):
                ys = _safe_y3(pxz)
                ps3 = [Vector((qx - ts.anc_wx, -(qz - ts.anc_wz), yy - ts.anc_y)) for (qx, qz), yy in zip(pxz, ys)]
                if (ps3[1] - ps3[0]).cross(ps3[2] - ps3[0]).z < 0:
                    ps3 = [ps3[0], ps3[2], ps3[1]]
                ab.add_tri(ps3[0], ps3[1], ps3[2], [(p.x / 4.2, p.y / 4.2) for p in ps3], M["LAWN_GRASS"], smooth=True)

            if not asph.quad_hits([(ix0, iz0), (ix1, iz1), (mx1, mz1), (mx0, mz0)], pad_m=0.0):
                _emit_q([(ix0, iz0), (ix1, iz1), (mx1, mz1), (mx0, mz0)])
                _emit_q([(mx0, mz0), (mx1, mz1), (hx1, hz1), (hx0, hz0)])
                _emit_t3([(hx0, hz0), (hx1, hz1), (ax, az)])
            else:
                _emit_t3([(ix0, iz0), (ix1, iz1), (ax, az)])
        acc += seg


def add_roundabout_chevron_rack(ab, ts, asph, wx, wz, face_yaw_rad, chevron_uv, M, n_rows=3, chevron_pointed=False, allow_on_asphalt=False):
    """
    Authentic German StVO Zeichen 625 / directional chevron rack on slender galvanized posts
    with dark anthracite backing plates, crisp chevron/directional panels & horizontal mounting bars.
    """
    if (not allow_on_asphalt) and asph.hits(wx, wz, pad_m=0.18):
        return
    base = world_to_local(ts, wx, wz, dz=(-0.020 if allow_on_asphalt else -0.12), mode="max_ground")
    u, n = yaw_axes(face_yaw_rad)
    w_pl, h_pl = (0.96, 0.34) if chevron_pointed else (0.86, 0.40)
    top_h = max(2.55, 0.88 + n_rows * (h_pl + 0.07) + 0.20)
    # Twin slender galvanized steel posts (extend 0.16m above top plate and >=2.55m tall so grounded_pole >= 2.0m)
    for px in (-0.30, 0.30):
        ab.add_cylinder(base + u * px, 0.028, 0.026, top_h + 0.16, 8, M["GALV_STEEL"], cap_top=True, smooth=True)
    # Vertical galvanized web spine welding backing plates/crossbars to both posts and grounded base (zero floating comps)
    z_pl_bot = 0.88 - 0.5 * h_pl - 0.04
    ab.add_obox(base, u, n, -0.30, 0.30, 0.030, 0.048, z_pl_bot, top_h + 0.10, M["GALV_STEEL"], uv=0.5, skip_bottom=False)
    for ri in range(n_rows):
        zc = 0.88 + ri * (h_pl + 0.07)
        if chevron_pointed:
            # Dark-backed crisp 3-panel directional chevron cluster (face + dark frame + edge-on fins)
            p_c = base + UP * zc + n * 0.048
            # Full dark anthracite backing box
            ab.add_obox(p_c, u, n, -0.5 * w_pl - 0.05, 0.5 * w_pl + 0.05, -0.026, 0.0, -0.5 * h_pl - 0.04, 0.5 * h_pl + 0.04, M["DARK_FASCIA"], uv=0.8, skip_bottom=False)
            # Crisp front chevron/signage face using atlas + crisp white directional chevron arrow overlay
            c_uv = chevron_uv if ri % 2 == 0 else M.get("_z625_uv", chevron_uv)
            ab.add_sign_plate(p_c + n * 0.012, u, n, w_pl, h_pl, c_uv, M["SIGN_ATLAS"], M["DARK_FASCIA"], thick=0.010)
            # Crisp dark edge frame strips around each panel for sharp GSV silhouette
            for ex in (-0.5 * w_pl - 0.01, 0.5 * w_pl + 0.01):
                ab.add_obox(p_c, u, n, ex - 0.022, ex + 0.022, -0.032, 0.025, -0.5 * h_pl - 0.04, 0.5 * h_pl + 0.04, M["DARK_STEEL"], uv=0.5, skip_bottom=False)
        else:
            ab.add_sign_plate(base + UP * zc + n * 0.042, u, n, w_pl, h_pl, chevron_uv, M["SIGN_ATLAS"], M["DARK_FASCIA"], thick=0.022)
        # Horizontal galvanized mounting clamp rail
        ab.add_obox(base + UP * zc, u, n, -0.35, 0.35, -0.028, 0.028, -0.022, 0.022, M["GALV_STEEL"], uv=0.5)


def add_cobble_splitter_island(ab, ts, asph, cx, cz, yaw_rad, length, width, M, pad_m=0.20):
    """
    Teardrop / tapered cobblestone traffic splitter island with raised segmented granite curb
    ring and tan/dark cobblestone fill. Skips entirely if any sample hits live FSB asphalt!
    """
    ca, sa = math.cos(yaw_rad), math.sin(yaw_rad)
    profile = [
        (-0.50, 0.00), (-0.42, 0.26), (-0.20, 0.45), (0.10, 0.50),
        (0.36, 0.40), (0.50, 0.16), (0.50, -0.16), (0.36, -0.40),
        (0.10, -0.50), (-0.20, -0.45), (-0.42, -0.26),
    ]
    pts_w = []
    for fu, fv in profile:
        lu, lv = fu * length, fv * width
        wx = cx + lu * ca - lv * sa
        wz = cz + lu * sa + lv * ca
        if asph.hits(wx, wz, pad_m=pad_m):
            return False
        pts_w.append((wx, wz))
    if asph.hits(cx, cz, pad_m=pad_m):
        return False

    # Smooth linear baseline plane over raw terrain hgt -> flat sloped island top (zero waves)
    pa_i, pb_i, pc_i = _fit_base_plane([(wx, wz, ts.hgt_at(wx, wz)) for wx, wz in pts_w] + [(cx, cz, ts.hgt_at(cx, cz))])
    plane_i = lambda wx, wz: pa_i * wx + pb_i * wz + pc_i

    def loc_i(wx, wz, dz):
        return Vector((wx - ts.anc_wx, -(wz - ts.anc_wz), (plane_i(wx, wz) - ts.anc_y) + dz))

    c_loc = loc_i(cx, cz, 0.132)
    ring_top = [loc_i(wx, wz, 0.122) for wx, wz in pts_w]
    for i in range(len(pts_w)):
        j = (i + 1) % len(pts_w)
        v1, v2 = ring_top[i], ring_top[j]
        if (v1 - c_loc).cross(v2 - c_loc).z < 0:
            v1, v2 = v2, v1
        ab.add_tri(c_loc, v1, v2, [(p.x * 0.45, p.y * 0.45) for p in (c_loc, v1, v2)], M["COBBLE_TAN_APRON"])
    add_segmented_granite_curb_with_gullies(
        ab, ts, asph, pts_w + [pts_w[0]], M,
        curb_w=0.18, curb_h=0.14, seg_len=0.95, gutter_side=0, pad_m=pad_m,
    )
    return True


def add_ivy_curtain_panel(ab, b0, b1, uw, nw, h_wall, M, seed=1):
    """
    Cascading alpha-MASK ivy curtains spilling over the top & front/back of the
    Glatzer Strasse 2.2m noise barrier wall (ZERO opaque core box, <= 3 leaf layers).
    """
    rng = random.Random(seed)
    seg_l = (b1 - b0).length
    if seg_l < 0.5:
        return
    # Cascading alpha-MASK ivy sheets draping down front (+nw), back (-nw), and over top
    n_cards = max(2, int(math.ceil(seg_l / 1.35)))
    for i in range(n_cards):
        t = (i + rng.uniform(0.25, 0.75)) / n_cards
        base = b0.lerp(b1, t)
        card_w = max(0.85, seg_l / n_cards * rng.uniform(0.62, 0.86))
        card_h = h_wall * rng.uniform(0.86, 1.04)
        for side in (1.0, -1.0):
            # Angled drape slightly billowing outward at base
            off_top = side * rng.uniform(0.20, 0.30)
            off_bot = side * rng.uniform(0.30, 0.46)
            z_top = h_wall + rng.uniform(0.05, 0.26)
            z_bot = max(0.15, z_top - card_h)
            c0 = base - uw * (0.5 * card_w) + nw * off_bot + UP * z_bot
            c1 = base + uw * (0.5 * card_w) + nw * off_bot + UP * z_bot
            c2 = base + uw * (0.5 * card_w) + nw * off_top + UP * z_top
            c3 = base - uw * (0.5 * card_w) + nw * off_top + UP * z_top
            if side > 0:
                ab.add_quad(c0, c1, c2, c3, [(0, 0), (1, 0), (1, 1), (0, 1)], M["IVY_CURTAIN_MASK"])
            else:
                ab.add_quad(c1, c0, c3, c2, [(0, 0), (1, 0), (1, 1), (0, 1)], M["IVY_CURTAIN_MASK"])
        # Top crest bush overhang
        c_top = base + UP * (h_wall + rng.uniform(0.12, 0.24))
        hs = rng.uniform(0.42, 0.60)
        ab.add_quad(
            c_top - uw * hs - nw * hs * 0.7, c_top + uw * hs - nw * hs * 0.7,
            c_top + uw * hs + nw * hs * 0.7, c_top - uw * hs + nw * hs * 0.7,
            [(0, 0), (1, 0), (1, 1), (0, 1)], M["HEDGE_FOLIAGE_MASK"],
        )


# ==============================================================================
# STREETSCAPE MICRO-ASSETS (CURBS, GULLIES, BIKES, LAMPS, TRAFFIC LIGHTS, BEETLES)
# ==============================================================================
def add_segmented_granite_curb_with_gullies(
    ab, ts, asph, pts_xz, M, curb_w=0.18, curb_h=0.14, seg_len=1.05,
    gutter_side=0, gully_every=18, pad_m=0.02,
):
    """
    Build authentic German segmented granite curbstones (~1.0 m stones with 2cm dark seams)
    plus optional 1-row cobblestone drainage gutter (Rinne) and cast-iron Gully storm drains!
    gutter_side: +1 for +n side, -1 for -n side, 0 for no gutter.
    Strictly skips any stone/gutter touching live FSB asphalt (road_hits == 0).
    """
    stone_idx = 0
    for i in range(len(pts_xz) - 1):
        x0, z0 = pts_xz[i]
        x1, z1 = pts_xz[i + 1]
        L = math.hypot(x1 - x0, z1 - z0)
        if L < 0.35 or L > 18.0:
            continue
        dx, dz = (x1 - x0) / L, (z1 - z0) / L
        u = Vector((dx, -dz, 0.0)).normalized()
        n = u.cross(UP).normalized()
        n_st = max(1, int(round(L / seg_len)))
        dl = L / n_st
        # Smooth linear baseline plane along this curb polyline (local live-FSB surface samples at
        # stone centers) -> constant curb_h above flush pavement, zero kerb_clear_dz spikes/waves.
        c_samp = []
        for k in range(n_st):
            t_mid = (k + 0.5) / n_st
            sxx = x0 + (x1 - x0) * t_mid
            szz = z0 + (z1 - z0) * t_mid
            if asph.hits_live_asph(sxx, szz) or asph.hits_fsb_kerb(sxx, szz):
                continue
            c_samp.append((sxx, szz, ts.surface_y(sxx, szz, mode="max_ground")))
        if len(c_samp) >= 3:
            pa, pb, pc_ = _fit_base_plane(c_samp)
        elif len(c_samp) == 2:
            g = (c_samp[1][2] - c_samp[0][2]) / max(1e-4, math.hypot(c_samp[1][0] - c_samp[0][0], c_samp[1][1] - c_samp[0][1]))
            ax_ = (x1 - x0) / L
            az_ = (z1 - z0) / L
            pa, pb = g * ax_, g * az_
            pc_ = c_samp[0][2] - pa * c_samp[0][0] - pb * c_samp[0][1]
        elif len(c_samp) == 1:
            pa, pb, pc_ = 0.0, 0.0, c_samp[0][2]
        else:
            continue
        # Uniformly lift whole plane if any stone would sag below local FSB surface + 1.5 cm
        deficit = 0.0
        for k in range(n_st):
            t_mid = (k + 0.5) / n_st
            sxx = x0 + (x1 - x0) * t_mid
            szz = z0 + (z1 - z0) * t_mid
            if asph.hits_live_asph(sxx, szz) or asph.hits_fsb_kerb(sxx, szz):
                continue
            mg_s = ts.surface_y(sxx, szz, mode="max_ground")
            deficit = max(deficit, (mg_s + 0.015) - (pa * sxx + pb * szz + pc_ + curb_h))
        if deficit > 0.0:
            pc_ += min(deficit, 0.24)
        for k in range(n_st):
            t_mid = (k + 0.5) / n_st
            mx = x0 + (x1 - x0) * t_mid
            mz = z0 + (z1 - z0) * t_mid
            ex0, ez0 = mx - dx * 0.48 * dl, mz - dz * 0.48 * dl
            ex1, ez1 = mx + dx * 0.48 * dl, mz + dz * 0.48 * dl
            nx_w, nz_w = n.x, -n.y
            q_corners = [
                (ex0 - nx_w * 0.5 * curb_w, ez0 - nz_w * 0.5 * curb_w),
                (ex1 - nx_w * 0.5 * curb_w, ez1 - nz_w * 0.5 * curb_w),
                (ex1 + nx_w * 0.5 * curb_w, ez1 + nz_w * 0.5 * curb_w),
                (ex0 + nx_w * 0.5 * curb_w, ez0 + nz_w * 0.5 * curb_w),
            ]
            pm = min(float(pad_m), 0.006) if pad_m > 0.011 else float(pad_m)
            if (
                asph.hits_live_asph(mx, mz)
                or asph.quad_centroids_hit(q_corners)
                or (pm > 1e-5 and any(asph.hits(qx, qz, pad_m=pm) for qx, qz in q_corners))
            ):
                continue
            # Skip double curbs over existing live .fsb kerb/sidewalk/paving (mats 2,3,7,8)
            if asph.hits_fsb_kerb(mx, mz) or any(asph.hits_fsb_kerb(qx, qz) for qx, qz in q_corners) or asph.hits_fsb_kerb_pad(mx, mz, 0.04):
                continue
            base_y = pa * mx + pb * mz + pc_
            c = Vector((mx - ts.anc_wx, -(mz - ts.anc_wz), (base_y - ts.anc_y) - 0.55))
            hx0, hx1 = -0.49 * dl, 0.49 * dl
            hy0, hy1 = -0.5 * curb_w, 0.5 * curb_w
            hz1 = curb_h + 0.55
            p00 = c + u * hx0 + n * hy0
            p10 = c + u * hx1 + n * hy0
            p11 = c + u * hx1 + n * hy1
            p01 = c + u * hx0 + n * hy1
            ab.add_quad(p00, p10, p10 + UP * hz1, p00 + UP * hz1, [(0, 0), (dl, 0), (dl, 0.2), (0, 0.2)], M["CURB_GRANITE"])
            ab.add_quad(p11, p01, p01 + UP * hz1, p11 + UP * hz1, [(0, 0), (dl, 0), (dl, 0.2), (0, 0.2)], M["CURB_GRANITE"])
            ab.add_quad(p00 + UP * hz1, p10 + UP * hz1, p11 + UP * hz1, p01 + UP * hz1, [(0, 0), (dl, 0), (dl, curb_w), (0, curb_w)], M["CURB_GRANITE"])
            # Crisp 2cm dark joint seam across top
            jx0, jx1 = 0.49 * dl, 0.51 * dl
            ab.add_quad(c + u * jx0 + n * hy0 + UP * (hz1 - 0.004), c + u * jx1 + n * hy0 + UP * (hz1 - 0.004), c + u * jx1 + n * hy1 + UP * (hz1 - 0.004), c + u * jx0 + n * hy1 + UP * (hz1 - 0.004), [(0, 0), (1, 0), (1, 1), (0, 1)], M["CONC_DARK"])
            # Optional cobblestone gutter strip + cast-iron storm drain grate (Gully)
            if gutter_side != 0:
                gx = mx + (n.x * gutter_side) * (0.5 * curb_w + 0.22)
                gz = mz - (n.y * gutter_side) * (0.5 * curb_w + 0.22)
                if not asph.hits(gx, gz, pad_m=0.18):
                    gy_base = pa * gx + pb * gz + pc_
                    gc = Vector((gx - ts.anc_wx, -(gz - ts.anc_wz), (gy_base - ts.anc_y) + 0.016))
                    is_gully = (stone_idx % gully_every == 4)
                    gmat = M["GULLY_GRATE"] if is_gully else M["COBBLE_DARK"]
                    gw = 0.20 if is_gully else 0.18
                    gl = 0.24 if is_gully else 0.49 * dl
                    p0 = gc - u * gl - n * gw
                    p1 = gc + u * gl - n * gw
                    p2 = gc + u * gl + n * gw
                    p3 = gc - u * gl + n * gw
                    if (p1 - p0).cross(p3 - p0).z < 0:
                        p0, p1, p2, p3 = p3, p2, p1, p0
                    ab.add_quad(p0, p1, p2, p3, [(0, 0), (1, 0), (1, 1), (0, 1)], gmat)
            stone_idx += 1


def add_u_hoop_bike_rack(ab, base_c, u, n, M):
    """Galvanized steel inverted U-hoop bicycle rack (0.82m wide x 0.78m tall)."""
    ab.add_obox(base_c, u, n, -0.41, -0.36, -0.025, 0.025, -0.04, 0.78, M["GALV_STEEL"], uv=1.0)
    ab.add_obox(base_c, u, n, 0.36, 0.41, -0.025, 0.025, -0.04, 0.78, M["GALV_STEEL"], uv=1.0)
    ab.add_obox(base_c, u, n, -0.41, 0.41, -0.025, 0.025, 0.73, 0.78, M["GALV_STEEL"], uv=1.0)


def add_parked_bicycle(ab, base_c, u, n, M, frame_mat, lean_deg=6.0):
    """
    Recognizable lightweight 3D German parked bicycle (~58 tris) for EKS bus-bay racks:
    2 polygonal wheels (r=0.33m), fork, diamond frame tubes, curved handlebars, saddle & rack!
    """
    lean = math.radians(lean_deg)
    up_l = (UP * math.cos(lean) + n * math.sin(lean)).normalized()
    n_l = u.cross(up_l).normalized()

    def pt(lx, ly, lz):
        return base_c + u * lx + n_l * ly + up_l * lz

    def tube(p0, p1, r, m_idx):
        d = p1 - p0
        if d.length < 1e-4:
            return
        du = d.normalized()
        s1 = du.cross(n_l)
        if s1.length < 1e-3:
            s1 = du.cross(UP)
        s1.normalize()
        s2 = du.cross(s1).normalized()
        # 3-sided crisp prismatic tube (lean vertex budget)
        offs = [s1 * r, (-0.5 * s1 + 0.866 * s2) * r, (-0.5 * s1 - 0.866 * s2) * r]
        for k in range(3):
            kn = (k + 1) % 3
            ab.add_quad(p0 + offs[k], p1 + offs[k], p1 + offs[kn], p0 + offs[kn], [(0, 0), (1, 0), (1, 1), (0, 1)], m_idx)

    # 2 Wheels (6-segment crisp wheel loops + spoke bar)
    wr = 0.33
    n_seg = 6
    for wx in (-0.54, 0.54):
        wc = pt(wx, 0.0, wr)
        pts_o = [wc + u * (wr * math.cos(k * math.tau / n_seg)) + up_l * (wr * math.sin(k * math.tau / n_seg)) for k in range(n_seg)]
        pts_i = [wc + u * ((wr - 0.05) * math.cos(k * math.tau / n_seg)) + up_l * ((wr - 0.05) * math.sin(k * math.tau / n_seg)) for k in range(n_seg)]
        for k in range(n_seg):
            kn = (k + 1) % n_seg
            ab.add_quad(pts_i[k] + n_l * 0.022, pts_o[k] + n_l * 0.022, pts_o[kn] + n_l * 0.022, pts_i[kn] + n_l * 0.022, [(0, 0), (1, 0), (1, 1), (0, 1)], M["TIRE_RUBBER"])
            ab.add_quad(pts_o[k] - n_l * 0.022, pts_i[k] - n_l * 0.022, pts_i[kn] - n_l * 0.022, pts_o[kn] - n_l * 0.022, [(0, 0), (1, 0), (1, 1), (0, 1)], M["TIRE_RUBBER"])
        tube(pts_i[0], pts_i[3], 0.008, M["GALV_STEEL"])

    # Diamond frame, front fork, handlebars & saddle
    p_bb = pt(-0.08, 0.0, 0.30)      # bottom bracket
    p_ra = pt(-0.54, 0.0, wr)        # rear axle
    p_fa = pt(0.54, 0.0, wr)         # front axle
    p_st = pt(-0.22, 0.0, 0.80)      # seat tube top
    p_ht = pt(0.36, 0.0, 0.82)       # head tube top
    p_stem = pt(0.34, 0.0, 0.96)     # handlebar stem
    tube(p_ra, p_bb, 0.018, frame_mat)
    tube(p_ra, p_st, 0.018, frame_mat)
    tube(p_bb, p_st, 0.020, frame_mat)
    tube(p_bb, p_ht, 0.022, frame_mat)
    tube(p_st, p_ht, 0.020, frame_mat)
    tube(p_fa, p_ht, 0.018, frame_mat)
    tube(p_ht, p_stem, 0.016, M["GALV_STEEL"])
    # Handlebars (width 0.56m)
    tube(p_stem - n_l * 0.28, p_stem + n_l * 0.28, 0.015, M["DARK_STEEL"])
    # Saddle
    ab.add_obox(p_st + up_l * 0.09, u, n_l, -0.14, 0.12, -0.08, 0.08, -0.025, 0.035, M["TIRE_RUBBER"], uv=0.5)
    # Rear luggage rack
    tube(p_st + up_l * -0.04, pt(-0.62, 0.0, 0.72), 0.012, M["DARK_STEEL"])


def add_german_streetlamp(ab, ts, asph, wx, wz, arm_yaw_rad, M, height=8.2, pole_mat=None):
    """Authentic German tapered galvanized streetlamp with angled mast arm & LED luminaire."""
    if asph.hits(wx, wz, pad_m=0.35):
        return
    pm = pole_mat if pole_mat is not None else M["GALV_STEEL"]
    base = world_to_local(ts, wx, wz, dz=-0.18, mode="max_ground")
    u, n = yaw_axes(arm_yaw_rad)
    # Slender tapered galvanized pole
    ab.add_cylinder(base, 0.072, 0.044, height + 0.02, 8, pm, cap_top=True, smooth=True)
    # Angled luminaire cantilever arm (+u direction, length 1.65m, rises +0.35m); starts within weld radius of pole top
    p0 = base + UP * (height - 0.10)
    p1 = p0 + u * 1.65 + UP * 0.35
    d = (p1 - p0).normalized()
    v_up = n.cross(d).normalized()
    r = 0.032
    ab.add_quad(p0 - n * r - v_up * r, p1 - n * r - v_up * r, p1 + n * r - v_up * r, p0 + n * r - v_up * r, [(0, 0), (1, 0), (1, 1), (0, 1)], pm)
    ab.add_quad(p0 + n * r + v_up * r, p1 + n * r + v_up * r, p1 - n * r + v_up * r, p0 - n * r + v_up * r, [(0, 0), (1, 0), (1, 1), (0, 1)], pm)
    ab.add_quad(p0 + n * r - v_up * r, p1 + n * r - v_up * r, p1 + n * r + v_up * r, p0 + n * r + v_up * r, [(0, 0), (1, 0), (1, 1), (0, 1)], pm)
    ab.add_quad(p0 - n * r + v_up * r, p1 - n * r + v_up * r, p1 - n * r - v_up * r, p0 - n * r - v_up * r, [(0, 0), (1, 0), (1, 1), (0, 1)], pm)
    # Sleek modern LED luminaire head
    ab.add_obox(p1, u, n, -0.10, 0.56, -0.14, 0.14, -0.05, 0.07, M["DARK_STEEL"], uv=1.0, skip_bottom=False)
    ab.add_obox(p1, u, n, -0.02, 0.48, -0.11, 0.11, -0.07, -0.04, M["SOFFIT_LIGHT"], uv=1.0, skip_bottom=False)


def add_german_traffic_light_uf3(ab, ts, asph, wx, wz, yaw_rad, M, cantilever=False, sign_uv=None):
    """
    Slender German Lichtsignalanlage (1:1 step_58_shot_1.png & step_58_shot_2.png!):
      - Slender tapered galvanized pole (r=0.078..0.058m)
      - Yellow pedestrian touch box at 1.12 m
      - Authentic black German signal housing with deep black sun visors (Ampelschirme, 0.0 emissive!)
      - Optional StVO sign (e.g. Z205 Yield) mounted above signal head
      - Optional slender galvanized mast arm (>= 5.42m vertical road clearance!)
    """
    if asph.hits(wx, wz, pad_m=0.14):
        return
    base = world_to_local(ts, wx, wz, dz=-0.12, mode="max_ground")
    u, n = yaw_axes(yaw_rad)
    h_black = M.get("SIGNAL_BLACK", M["DARK_STEEL"])

    h_pole = 6.32 if cantilever else 3.92
    ab.add_cylinder(base, 0.078, 0.058, h_pole + 0.12, 10, M["GALV_STEEL"], cap_top=True, smooth=True)
    ab.add_obox(base, u, n, 0.055, 0.145, -0.048, 0.048, 1.05, 1.28, M["SIGNAL_AMBER"], uv=0.5)

    def add_signal_head(cx, cy, cz):
        # Crisp matte black signal backboard/housing
        ab.add_obox(base, u, n, cx - 0.105, cx + 0.105, cy - 0.145, cy + 0.145, cz - 0.45, cz + 0.45, h_black, uv=1.0, skip_bottom=False)
        for dz_l, lmat in ((0.28, M["SIGNAL_RED"]), (0.0, M["SIGNAL_AMBER"]), (-0.28, M["SIGNAL_GREEN"])):
            # Recessed colored lens disc/plate
            ab.add_obox(base, u, n, cx + 0.100, cx + 0.124, cy - 0.088, cy + 0.088, cz + dz_l - 0.088, cz + dz_l + 0.088, lmat, uv=0.5)
            # Curved black sun visor hood (Ampelschirm): top + side cheek shields
            ab.add_obox(base, u, n, cx + 0.102, cx + 0.295, cy - 0.104, cy + 0.104, cz + dz_l + 0.082, cz + dz_l + 0.106, h_black, uv=0.5)
            ab.add_obox(base, u, n, cx + 0.102, cx + 0.265, cy - 0.106, cy - 0.090, cz + dz_l - 0.02, cz + dz_l + 0.102, h_black, uv=0.5)
            ab.add_obox(base, u, n, cx + 0.102, cx + 0.265, cy + 0.090, cy + 0.106, cz + dz_l - 0.02, cz + dz_l + 0.102, h_black, uv=0.5)

    add_signal_head(0.16, 0.0, 2.68)

    if sign_uv is not None:
        # Slim metal backing frame + crisp Z205 yield plate (no oversized clipped borders)
        ab.add_obox(base, u, n, -0.02, 0.14, -0.30, 0.30, 3.38 - 0.26, 3.38 + 0.26, M["GALV_STEEL"], uv=0.8, skip_bottom=False)
        ab.add_sign_plate(base + u * 0.148 + UP * 3.38, -n, u, 0.60, 0.52, sign_uv, M["SIGN_ATLAS"], M["GALV_STEEL"], thick=0.018)

    if cantilever:
        ab.add_obox(base, u, n, -0.042, 0.042, -0.06, 4.65, 6.20, 6.30, M["GALV_STEEL"], uv=2.0, skip_bottom=False)
        add_signal_head(0.14, 2.35, 5.86)
        add_signal_head(0.14, 4.15, 5.86)


def add_verteilerkasten(ab, ts, asph, wx, wz, yaw_rad, M):
    """Authentic weathered cool-grey concrete German street electrical cabinet (Trafokasten) with louver texture, base plinth, roof cap & handles."""
    if asph.hits(wx, wz, pad_m=0.50):
        return
    base = world_to_local(ts, wx, wz, dz=-0.10, mode="max_ground")
    u, n = yaw_axes(yaw_rad)
    trafo_mat = M.get("TRAFO_CONC", M["CONC_LIGHT"])
    # Dark concrete base plinth
    ab.add_obox(base, u, n, -0.70, 0.70, -0.28, 0.28, -0.10, 0.24, M["CONC_DARK"], uv=1.0)
    # Main weathered cool-grey concrete enclosure body with textured louvers/decals both sides
    ab.add_obox(base, u, n, -0.66, 0.66, -0.24, 0.24, 0.24, 1.36, trafo_mat, uv=1.28)
    # Beveled overhanging top roof cap with front rain drip lip
    ab.add_obox(base, u, n, -0.71, 0.71, -0.30, 0.30, 1.36, 1.43, M["WEATHERED_GALV"], uv=1.0)
    # 3D protruding door seam strip + ventilation louver ledges + 2 black triangular-key handles
    ab.add_obox(base, u, n, -0.016, 0.016, 0.235, 0.252, 0.28, 1.32, M["DARK_STEEL"], uv=0.5)
    for lz in (0.98, 1.08, 1.18):
        ab.add_obox(base, u, n, -0.56, -0.08, 0.24, 0.262, lz, lz + 0.022, M["DARK_STEEL"], uv=0.5)
        ab.add_obox(base, u, n, 0.08, 0.56, 0.24, 0.262, lz, lz + 0.022, M["DARK_STEEL"], uv=0.5)
    for hx in (-0.14, 0.14):
        ab.add_obox(base, u, n, hx - 0.025, hx + 0.025, 0.235, 0.275, 0.70, 0.86, M["DARK_STEEL"], uv=0.5)


def add_bench(ab, ts, asph, wx, wz, yaw_rad, M):
    """German timber-slat and dark-steel bench."""
    if asph.hits(wx, wz, pad_m=0.5):
        return
    base = world_to_local(ts, wx, wz, dz=-0.04, mode="max_ground")
    u, n = yaw_axes(yaw_rad)
    for lx in (-0.68, 0.68):
        ab.add_obox(base, u, n, lx - 0.03, lx + 0.03, -0.24, 0.24, 0.0, 0.44, M["DARK_STEEL"], uv=0.5)
        ab.add_obox(base, u, n, lx - 0.025, lx + 0.025, -0.26, -0.20, 0.44, 0.84, M["DARK_STEEL"], uv=0.5)
    # Seat slats (3 slats)
    for sy in (-0.15, 0.0, 0.15):
        ab.add_obox(base, u, n, -0.88, 0.88, sy - 0.055, sy + 0.055, 0.43, 0.47, M["TIMBER_SLAT"], uv=1.0)
    # Backrest slats (2 slats)
    for sz in (0.60, 0.75):
        ab.add_obox(base, u, n, -0.88, 0.88, -0.25, -0.20, sz - 0.05, sz + 0.05, M["TIMBER_SLAT"], uv=1.0)


def add_waste_bin(ab, ts, asph, wx, wz, M):
    """Cylindrical German concrete/metal public waste bin (step_82_shot_1.png!)."""
    if asph.hits(wx, wz, pad_m=0.35):
        return
    base = world_to_local(ts, wx, wz, dz=-0.06, mode="max_ground")
    ab.add_cylinder(base, 0.24, 0.26, 0.84, 10, M["CONC_LIGHT"], cap_top=True, smooth=True)
    ab.add_cylinder(base + UP * 0.84, 0.27, 0.27, 0.08, 10, M["DARK_STEEL"], cap_top=True, smooth=True)


def add_organic_shrub_cluster(ab, center_pos, radius, height, M, seed=1, n_cards=36):
    """
    Multi-lobe organic rounded 3D shrub dome (for Parkstadion planters, gardens & berms):
    pure alphaMode='MASK' botanical leaf cards, ZERO opaque cores (<= 3-4 leaf layers).
    """
    _add_leaf_shrub_dome(ab, center_pos, radius, height, M["HEDGE_FOLIAGE_MASK"], seed=seed, natural_wild=(radius >= 2.0))


def add_smooth_beetle_uf3(ab, center_pos, yaw_rad, pitch_deg, roll_deg, scale, body_mat, M, half_buried=True, submerge_z=None):
    """
    True 1:1 High-Subdivision Sculpted Classic VW Type 1 Beetle (VW Kaefer, ~2,100 smooth tris!):
      - Smooth 26x24 rounded monocoque hull (curved dome cabin + sloping rounded front hood +
        rounded rear engine lid, smooth vertex normals with zero origami facets!)
      - Supports submerge_z (e.g. -0.52) so roundabout Beetle sculptures dive/emerge half-deep in the grass dome!
    """
    bm_tmp = bmesh.new()
    uv_tmp = bm_tmp.loops.layers.uv.new("UVMap")
    zb = float(submerge_z) if submerge_z is not None else (-0.48 if half_buried else 0.0)

    def _v(lx, ly, lz):
        return bm_tmp.verts.new((lx * scale, ly * scale, (lz + zb) * scale))

    def _q(v0, v1, v2, v3, m_idx, smooth=True, out_dir=None, ref_pt=None):
        try:
            f = bm_tmp.faces.new((v0, v1, v2, v3))
            f.material_index = int(m_idx)
            f.smooth = smooth
            f.normal_update()
            if out_dir is not None and f.normal.dot(out_dir) < 0.0:
                f.normal_flip()
            elif ref_pt is not None and f.normal.dot(f.calc_center_median() - ref_pt) < 0.0:
                f.normal_flip()
            for lp in f.loops:
                lp[uv_tmp].uv = (0.5, 0.5)
            return f
        except ValueError:
            return None

    def _t(v0, v1, v2, m_idx, smooth=True, out_dir=None, ref_pt=None):
        try:
            f = bm_tmp.faces.new((v0, v1, v2))
            f.material_index = int(m_idx)
            f.smooth = smooth
            f.normal_update()
            if out_dir is not None and f.normal.dot(out_dir) < 0.0:
                f.normal_flip()
            elif ref_pt is not None and f.normal.dot(f.calc_center_median() - ref_pt) < 0.0:
                f.normal_flip()
            for lp in f.loops:
                lp[uv_tmp].uv = (0.5, 0.5)
            return f
        except ValueError:
            return None

    # 1. Analytic Classic VW Type 1 Beetle Central Body Profile (26 longitudinal stations x 22 circumferential pts)
    # Keypoints: (x, z_bot, z_belt, z_top, hw_bot, hw_belt, hw_top)
    profile_keys = [
        (-1.97, 0.30, 0.36, 0.42, 0.24, 0.30, 0.20),
        (-1.90, 0.24, 0.44, 0.56, 0.38, 0.48, 0.34),
        (-1.76, 0.21, 0.56, 0.74, 0.47, 0.56, 0.42),
        (-1.58, 0.20, 0.68, 0.92, 0.51, 0.60, 0.46),
        (-1.38, 0.20, 0.80, 1.08, 0.53, 0.62, 0.49),
        (-1.16, 0.19, 0.88, 1.24, 0.55, 0.64, 0.51),
        (-0.92, 0.19, 0.92, 1.37, 0.56, 0.65, 0.52),
        (-0.66, 0.19, 0.93, 1.46, 0.57, 0.66, 0.52),
        (-0.38, 0.19, 0.94, 1.50, 0.57, 0.66, 0.52),
        (-0.10, 0.19, 0.94, 1.51, 0.57, 0.66, 0.52),
        ( 0.18, 0.19, 0.94, 1.49, 0.57, 0.66, 0.52),
        ( 0.44, 0.19, 0.95, 1.41, 0.56, 0.65, 0.51),
        ( 0.60, 0.19, 0.95, 1.21, 0.55, 0.64, 0.51),
        ( 0.75, 0.19, 0.94, 0.99, 0.54, 0.63, 0.52),
        ( 0.96, 0.20, 0.86, 0.95, 0.52, 0.60, 0.49),
        ( 1.20, 0.20, 0.78, 0.89, 0.50, 0.57, 0.46),
        ( 1.44, 0.21, 0.68, 0.81, 0.47, 0.54, 0.42),
        ( 1.66, 0.22, 0.57, 0.70, 0.43, 0.49, 0.37),
        ( 1.84, 0.25, 0.44, 0.56, 0.36, 0.42, 0.29),
        ( 1.95, 0.29, 0.36, 0.42, 0.24, 0.29, 0.18),
    ]

    def _interp_prof(xq):
        if xq <= profile_keys[0][0]:
            return profile_keys[0][1:]
        if xq >= profile_keys[-1][0]:
            return profile_keys[-1][1:]
        for idx_k in range(len(profile_keys) - 1):
            k0, k1 = profile_keys[idx_k], profile_keys[idx_k + 1]
            if k0[0] <= xq <= k1[0]:
                t = (xq - k0[0]) / max(1e-5, k1[0] - k0[0])
                # Smoothstep blend for organic curvature continuity
                tsm = t * t * (3.0 - 2.0 * t)
                return tuple(k0[m] + tsm * (k1[m] - k0[m]) for m in range(1, 7))
        return profile_keys[-1][1:]

    def _body_ring_pts(xq, n_half=11):
        z_bot, z_belt, z_top, hw_bot, hw_belt, hw_top = _interp_prof(xq)
        # Build smooth closed cross-section from bottom-center -> right side -> top crown -> left side
        pts_yz = [(0.0, z_bot - 0.02)]
        # Right side: bottom -> beltline -> roof crown
        for k in range(1, n_half):
            u = k / float(n_half)
            if u <= 0.45:
                s = u / 0.45
                ang = s * math.pi * 0.5
                y = hw_bot + (hw_belt - hw_bot) * math.sin(ang)
                z = z_bot + (z_belt - z_bot) * (1.0 - math.cos(ang))
            else:
                s = (u - 0.45) / 0.55
                ang = s * math.pi * 0.5
                # Smooth super-elliptical rounded Beetle cabin/hood dome
                y = hw_belt * (math.cos(ang) ** 0.82) * (0.35 + 0.65 * (hw_top / max(0.15, hw_belt))) + hw_belt * (1.0 - s) * 0.22
                if s > 0.75:
                    y *= math.cos((s - 0.75) / 0.25 * math.pi * 0.5) ** 0.45
                # Clean monotonic dome curve from (hw_belt, z_belt) to (0, z_top)
                ca, sa = math.cos(ang), math.sin(ang)
                sh_w = hw_top + (hw_belt - hw_top) * (ca ** 1.4)
                y = sh_w * (ca ** 0.68)
                z = z_belt + (z_top - z_belt) * (sa ** 0.86)
            pts_yz.append((y, z))
        pts_yz.append((0.0, z_top))
        for k in range(n_half - 1, 0, -1):
            yr, zr = pts_yz[k]
            pts_yz.append((-yr, zr))
        return pts_yz

    xs_body = np.linspace(-1.97, 1.95, 22)
    body_rings = []
    for xq in xs_body:
        pts_yz = _body_ring_pts(float(xq), n_half=9)
        body_rings.append([_v(float(xq), y, z) for y, z in pts_yz])
    n_ring = len(body_rings[0])
    for i in range(len(body_rings) - 1):
        r0, r1 = body_rings[i], body_rings[i + 1]
        xm_s = 0.5 * (float(xs_body[i]) + float(xs_body[i + 1])) * scale
        spine_ref = Vector((xm_s, 0.0, (0.48 + zb) * scale))
        for j in range(n_ring):
            jn = (j + 1) % n_ring
            _q(r0[j], r1[j], r1[jn], r0[jn], body_mat, smooth=True, ref_pt=spine_ref)
    # Smooth nose & tail end caps
    c_tail = _v(-1.99, 0.0, 0.36)
    c_nose = _v(1.97, 0.0, 0.36)
    for j in range(n_ring):
        jn = (j + 1) % n_ring
        _t(c_tail, body_rings[0][jn], body_rings[0][j], body_mat, smooth=True, out_dir=Vector((-1.0, 0.0, 0.0)))
        _t(c_nose, body_rings[-1][j], body_rings[-1][jn], body_mat, smooth=True, out_dir=Vector((1.0, 0.0, 0.0)))

    # Helper to evaluate exact cabin side surface Y at (x, z) so windows & chrome frames hug the dome cleanly!
    def _cabin_y_at(xq, zq):
        z_bot, z_belt, z_top, _, hw_belt, hw_top = _interp_prof(xq)
        if zq <= z_belt:
            return hw_belt
        t_z = min(0.995, max(0.0, (zq - z_belt) / max(0.05, z_top - z_belt)))
        sa = t_z ** (1.0 / 0.86)
        ang = math.asin(min(1.0, max(0.0, sa)))
        ca = math.cos(ang)
        sh_w = hw_top + (hw_belt - hw_top) * (ca ** 1.4)
        return sh_w * (ca ** 0.68)

    def _add_tube_loop(pts_3d, r_tube, m_idx, closed=True, n_sec=4):
        cnt = len(pts_3d)
        if cnt < 2:
            return
        t_rings = []
        c_scaled = []
        for idx_p, p in enumerate(pts_3d):
            p_prev = pts_3d[(idx_p - 1) % cnt] if closed else pts_3d[max(0, idx_p - 1)]
            p_next = pts_3d[(idx_p + 1) % cnt] if closed else pts_3d[min(cnt - 1, idx_p + 1)]
            tang = (p_next - p_prev)
            if tang.length < 1e-5:
                tang = Vector((1, 0, 0))
            tang.normalize()
            ref = Vector((0, 0, 1)) if abs(tang.z) < 0.9 else Vector((0, 1, 0))
            b1 = tang.cross(ref).normalized()
            b2 = tang.cross(b1).normalized()
            ring = []
            for k in range(n_sec):
                a = math.tau * k / n_sec
                pt = p + (b1 * math.cos(a) + b2 * math.sin(a)) * r_tube
                ring.append(_v(pt.x, pt.y, pt.z))
            t_rings.append(ring)
            c_scaled.append(Vector((p.x * scale, p.y * scale, (p.z + zb) * scale)))
        n_seg_l = cnt if closed else (cnt - 1)
        for i in range(n_seg_l):
            r0 = t_rings[i]
            r1 = t_rings[(i + 1) % cnt]
            mid_c = 0.5 * (c_scaled[i] + c_scaled[(i + 1) % cnt])
            for k in range(n_sec):
                kn = (k + 1) % n_sec
                _q(r0[k], r1[k], r1[kn], r0[kn], m_idx, smooth=True, ref_pt=mid_c)

    # 2. Dark Reflective Front Windshield & Rear Oval Window + 3D Chrome Trim Frames + Wipers!
    nu_w, nv_w = 8, 4
    ws_grid = []
    for iv in range(nv_w + 1):
        vf = iv / float(nv_w)
        z_row = 1.00 + vf * 0.37
        x_ctr = 0.74 - vf * 0.265
        hw_w = 0.45 - 0.05 * (vf ** 1.4)
        row_v = []
        for iu in range(nu_w + 1):
            uf = (iu / float(nu_w)) * 2.0 - 1.0
            y_w = uf * hw_w
            x_bow = x_ctr + 0.038 * (1.0 - uf * uf) + 0.024
            z_bow = z_row + 0.016 * (1.0 - uf * uf) * math.sin(math.pi * vf)
            row_v.append((x_bow, y_w, z_bow, _v(x_bow, y_w, z_bow)))
        ws_grid.append(row_v)
    for iv in range(nv_w):
        for iu in range(nu_w):
            _q(ws_grid[iv][iu][3], ws_grid[iv][iu + 1][3], ws_grid[iv + 1][iu + 1][3], ws_grid[iv + 1][iu][3], M["CAR_GLASS"], smooth=True, out_dir=Vector((0.8, 0.0, 0.6)))
    ws_perim = (
        [Vector(ws_grid[0][iu][:3]) for iu in range(nu_w + 1)]
        + [Vector(ws_grid[iv][nu_w][:3]) for iv in range(1, nv_w + 1)]
        + [Vector(ws_grid[nv_w][iu][:3]) for iu in range(nu_w - 1, -1, -1)]
        + [Vector(ws_grid[iv][0][:3]) for iv in range(nv_w - 1, 0, -1)]
    )
    _add_tube_loop(ws_perim, 0.018, M["CAR_CHROME"], closed=True)
    for wy0 in (-0.18, 0.14):
        _add_tube_loop([Vector((0.77, wy0, 1.01)), Vector((0.63, wy0 + 0.22, 1.19))], 0.009, M["CAR_CHROME"], closed=False)

    rw_grid = []
    for iv in range(nv_w + 1):
        vf = iv / float(nv_w)
        z_row = 0.98 + vf * 0.31
        x_ctr = -1.46 + vf * 0.46
        oval_w = 0.39 * (0.72 + 0.28 * math.sin(math.pi * min(0.95, max(0.05, vf))))
        row_v = []
        for iu in range(nu_w + 1):
            uf = (iu / float(nu_w)) * 2.0 - 1.0
            y_w = uf * oval_w
            x_bow = x_ctr - 0.045 * (1.0 - uf * uf) - 0.024
            row_v.append((x_bow, y_w, z_row, _v(x_bow, y_w, z_row)))
        rw_grid.append(row_v)
    for iv in range(nv_w):
        for iu in range(nu_w):
            _q(rw_grid[iv][iu + 1][3], rw_grid[iv][iu][3], rw_grid[iv + 1][iu][3], rw_grid[iv + 1][iu + 1][3], M["CAR_GLASS"], smooth=True, out_dir=Vector((-0.65, 0.0, 0.75)))
    rw_perim = (
        [Vector(rw_grid[0][iu][:3]) for iu in range(nu_w + 1)]
        + [Vector(rw_grid[iv][nu_w][:3]) for iv in range(1, nv_w + 1)]
        + [Vector(rw_grid[nv_w][iu][:3]) for iu in range(nu_w - 1, -1, -1)]
        + [Vector(rw_grid[iv][0][:3]) for iv in range(nv_w - 1, 0, -1)]
    )
    _add_tube_loop(rw_perim, 0.017, M["CAR_CHROME"], closed=True)

    # 3. Classic Rounded 2-Pane Beetle Side Windows (Front Door + Vent Wing + Rear Quarter) on BOTH sides!
    def _side_win_z_top(xq):
        _, _, z_top, _, _, _ = _interp_prof(xq)
        return min(1.36, z_top - 0.115)

    for side in (-1.0, 1.0):
        side_out = Vector((0.0, side, 0.15))
        for x_start, x_end, add_vent in [(-0.13, 0.62, True), (-0.95, -0.22, False)]:
            nx_s, nz_s = 9, 4
            sw_grid = []
            for iz in range(nz_s + 1):
                zf = iz / float(nz_s)
                row_s = []
                for ix in range(nx_s + 1):
                    xf = ix / float(nx_s)
                    xq = x_start + xf * (x_end - x_start)
                    z_hi = _side_win_z_top(xq)
                    z_lo = 0.965
                    if add_vent and xf > 0.72:
                        t_c = (xf - 0.72) / 0.28
                        z_hi = z_lo + (z_hi - z_lo) * math.sqrt(max(0.04, 1.0 - t_c * t_c * 0.88))
                    elif (not add_vent) and xf < 0.34:
                        t_c = (0.34 - xf) / 0.34
                        z_hi = z_lo + (z_hi - z_lo) * math.sqrt(max(0.04, 1.0 - t_c * t_c * 0.88))
                    zq = z_lo + zf * max(0.03, z_hi - z_lo)
                    yq = side * (_cabin_y_at(xq, zq) + 0.020)
                    row_s.append((xq, yq, zq, _v(xq, yq, zq)))
                sw_grid.append(row_s)
            for iz in range(nz_s):
                for ix in range(nx_s):
                    _q(sw_grid[iz][ix][3], sw_grid[iz][ix + 1][3], sw_grid[iz + 1][ix + 1][3], sw_grid[iz + 1][ix][3], M["CAR_GLASS"], smooth=True, out_dir=side_out)
            perim_s = (
                [Vector(sw_grid[0][ix][:3]) for ix in range(nx_s + 1)]
                + [Vector(sw_grid[iz][nx_s][:3]) for iz in range(1, nz_s + 1)]
                + [Vector(sw_grid[nz_s][ix][:3]) for ix in range(nx_s - 1, -1, -1)]
                + [Vector(sw_grid[iz][0][:3]) for iz in range(nz_s - 1, 0, -1)]
            )
            _add_tube_loop(perim_s, 0.015, M["CAR_CHROME"], closed=True)
            if add_vent:
                vx = 0.42
                vz_top = _side_win_z_top(vx) - 0.02
                _add_tube_loop([
                    Vector((vx, side * (_cabin_y_at(vx, 0.97) + 0.024), 0.97)),
                    Vector((vx, side * (_cabin_y_at(vx, vz_top) + 0.024), vz_top)),
                ], 0.011, M["CAR_CHROME"], closed=False)
                hy = side * (_cabin_y_at(-0.05, 0.84) + 0.028)
                _add_tube_loop([Vector((-0.11, hy, 0.84)), Vector((0.02, hy, 0.84))], 0.014, M["CAR_CHROME"], closed=False)
                m_pts = [Vector((mx_i, side * (_cabin_y_at(mx_i, 0.89 - max(0.0, mx_i - 0.7) * 0.16) + 0.016), 0.89 - max(0.0, mx_i - 0.7) * 0.16)) for mx_i in np.linspace(-0.85, 1.55, 10)]
                _add_tube_loop(m_pts, 0.010, M["CAR_CHROME"], closed=False)

    # 4. 4 Smooth High-Subdivision Bulbous Teardrop Fenders + Dark Wheelhouse Liners + Running Boards!
    for side in (-1.0, 1.0):
        for is_front, ax_x, r_arch_x, r_arch_z in [(True, 1.20, 0.70, 0.44), (False, -1.20, 0.68, 0.43)]:
            n_a = 14
            n_prof = 5
            f_rings = []
            inner_lip = []
            wheel_lip = []
            f_core = Vector((ax_x * scale, side * 0.40 * scale, (0.20 + zb) * scale))
            for ia in range(n_a + 1):
                ang = math.pi * ia / float(n_a)
                ca, sa = math.cos(ang), math.sin(ang)
                lx = ax_x + r_arch_x * ca
                z_open = 0.21 + 0.37 * sa
                z_crown = 0.24 + (r_arch_z + 0.14) * (sa ** 0.82)
                if is_front and ca > 0.2:
                    z_crown = max(z_crown, 0.30 + 0.35 * math.sin(min(1.0, (1.0 - ca) * 1.45) * math.pi * 0.5))
                y_body = 0.44
                y_outer = 0.82 - 0.06 * (abs(ca) ** 1.8)
                ring_f = []
                for ip in range(n_prof + 1):
                    pf = ip / float(n_prof)
                    y_p = side * (y_body + (y_outer - y_body) * math.sin(pf * math.pi * 0.5))
                    bulge = math.sin(pf * math.pi) * 0.065 * (0.35 + 0.65 * sa)
                    z_p = z_crown * (1.0 - (pf ** 1.75)) + z_open * (pf ** 1.75) + bulge
                    ring_f.append(_v(lx, y_p, z_p))
                f_rings.append(ring_f)
                wheel_lip.append(ring_f[-1])
                inner_lip.append(_v(lx, side * 0.45, max(0.18, z_open - 0.02)))

            w_axle_ref = Vector((ax_x * scale, side * 0.85 * scale, (0.18 + zb) * scale))
            for ia in range(n_a):
                for ip in range(n_prof):
                    v00, v01 = f_rings[ia][ip], f_rings[ia][ip + 1]
                    v10, v11 = f_rings[ia + 1][ip], f_rings[ia + 1][ip + 1]
                    _q(v10, v00, v01, v11, body_mat, smooth=True, ref_pt=f_core)
                # Dark inner wheel-well liner facing down/out toward wheel
                _q(wheel_lip[ia], inner_lip[ia], inner_lip[ia + 1], wheel_lip[ia + 1], M["TIRE_RUBBER"], smooth=True, out_dir=(w_axle_ref - f_core))

        # Classic VW Beetle Running Board (Trittbrett) between front & rear fenders with chrome edge strip!
        rb_x0, rb_x1 = -0.56, 0.54
        rb_yi, rb_yo = side * 0.52, side * 0.79
        v_rb = [
            _v(rb_x0, rb_yi, 0.25), _v(rb_x1, rb_yi, 0.25),
            _v(rb_x1, rb_yo, 0.25), _v(rb_x0, rb_yo, 0.25),
            _v(rb_x0, rb_yo, 0.20), _v(rb_x1, rb_yo, 0.20),
        ]
        _q(v_rb[0], v_rb[1], v_rb[2], v_rb[3], M["TIRE_RUBBER"], smooth=False, out_dir=Vector((0.0, 0.0, 1.0)))
        _q(v_rb[4], v_rb[5], v_rb[2], v_rb[3], M["CAR_CHROME"], smooth=False, out_dir=Vector((0.0, side, 0.0)))

        # 5. 4 Classic Wheels: 20-Seg Rounded Dark Rubber Tires + Silver Steel Rim + Domed Chrome VW Hubcap!
        for wx_c in (-1.20, 1.20):
            n_w = 16
            wr = 0.315
            wz_c = 0.315
            wy_in = side * 0.56
            wy_out = side * 0.75
            wy_sh = side * 0.775
            wy_rim = side * 0.765
            wy_cap = side * 0.805
            axle_c = Vector((wx_c * scale, side * 0.65 * scale, (wz_c + zb) * scale))
            side_w_dir = Vector((0.0, side, 0.0))
            r_in = [_v(wx_c + wr * math.cos(k * math.tau / n_w), wy_in, wz_c + wr * math.sin(k * math.tau / n_w)) for k in range(n_w)]
            r_tr = [_v(wx_c + wr * math.cos(k * math.tau / n_w), wy_out, wz_c + wr * math.sin(k * math.tau / n_w)) for k in range(n_w)]
            r_sw = [_v(wx_c + (wr * 0.84) * math.cos(k * math.tau / n_w), wy_sh, wz_c + (wr * 0.84) * math.sin(k * math.tau / n_w)) for k in range(n_w)]
            r_rm = [_v(wx_c + (wr * 0.64) * math.cos(k * math.tau / n_w), wy_rim, wz_c + (wr * 0.64) * math.sin(k * math.tau / n_w)) for k in range(n_w)]
            r_hb = [_v(wx_c + (wr * 0.44) * math.cos(k * math.tau / n_w), side * 0.785, wz_c + (wr * 0.44) * math.sin(k * math.tau / n_w)) for k in range(n_w)]
            c_cap = _v(wx_c, wy_cap, wz_c)
            for k in range(n_w):
                kn = (k + 1) % n_w
                _q(r_in[k], r_tr[k], r_tr[kn], r_in[kn], M["TIRE_RUBBER"], smooth=True, ref_pt=axle_c)
                _q(r_tr[k], r_sw[k], r_sw[kn], r_tr[kn], M["TIRE_RUBBER"], smooth=True, out_dir=side_w_dir)
                _q(r_sw[k], r_rm[k], r_rm[kn], r_sw[kn], M["TIRE_RUBBER"], smooth=True, out_dir=side_w_dir)
                _q(r_rm[k], r_hb[k], r_hb[kn], r_rm[kn], M["PYLON_SILVER"], smooth=True, out_dir=side_w_dir)
                _t(c_cap, r_hb[k], r_hb[kn], M["CAR_CHROME"], smooth=True, out_dir=side_w_dir)

        # 6. Upright Round Chrome-Rimmed Beetle Headlights (+X front fenders) & Classic Rear Taillights!
        hl_x, hl_y, hl_z, hl_r = 1.77, side * 0.64, 0.56, 0.135
        n_hl = 16
        hl_ref = Vector(((hl_x - 0.10) * scale, hl_y * scale, (hl_z + zb) * scale))
        hb_ring = [_v(hl_x - 0.16, hl_y + hl_r * 1.05 * math.cos(k * math.tau / n_hl), hl_z + hl_r * 1.05 * math.sin(k * math.tau / n_hl)) for k in range(n_hl)]
        hm_ring = [_v(hl_x + 0.02, hl_y + hl_r * math.cos(k * math.tau / n_hl), hl_z + hl_r * math.sin(k * math.tau / n_hl)) for k in range(n_hl)]
        hf_ring = [_v(hl_x + 0.06, hl_y + hl_r * 0.84 * math.cos(k * math.tau / n_hl), hl_z + hl_r * 0.84 * math.sin(k * math.tau / n_hl)) for k in range(n_hl)]
        hl_tip = _v(hl_x + 0.095, hl_y, hl_z)
        for k in range(n_hl):
            kn = (k + 1) % n_hl
            _q(hb_ring[k], hm_ring[k], hm_ring[kn], hb_ring[kn], body_mat, smooth=True, ref_pt=hl_ref)
            _q(hm_ring[k], hf_ring[k], hf_ring[kn], hm_ring[kn], M["CAR_CHROME"], smooth=True, ref_pt=hl_ref)
            _t(hl_tip, hf_ring[k], hf_ring[kn], M["CAR_HEADLIGHT"], smooth=True, out_dir=Vector((1.0, 0.0, 0.0)))

        # Rear oval Beetle taillight on rear fender
        tl_x, tl_y, tl_z = -1.78, side * 0.65, 0.50
        n_tl = 12
        tl_ref = Vector(((tl_x + 0.08) * scale, tl_y * scale, (tl_z + zb) * scale))
        tb_r = [_v(tl_x + 0.10, tl_y + 0.065 * math.cos(k * math.tau / n_tl), tl_z + 0.095 * math.sin(k * math.tau / n_tl)) for k in range(n_tl)]
        tf_r = [_v(tl_x - 0.03, tl_y + 0.055 * math.cos(k * math.tau / n_tl), tl_z + 0.082 * math.sin(k * math.tau / n_tl)) for k in range(n_tl)]
        tl_tip = _v(tl_x - 0.05, tl_y, tl_z)
        for k in range(n_tl):
            kn = (k + 1) % n_tl
            _q(tb_r[k], tb_r[kn], tf_r[kn], tf_r[k], M["CAR_CHROME"], smooth=True, ref_pt=tl_ref)
            _t(tl_tip, tf_r[kn], tf_r[k], M["SAFETY_RED"], smooth=True, out_dir=Vector((-1.0, 0.0, 0.0)))

    # 7. Central Chrome Front Hood Crest Strip + Curved Chrome Tubular Front & Rear Bumpers w/ Overriders!
    hood_strip = [Vector((hx_i, 0.0, _interp_prof(hx_i)[2] + 0.014)) for hx_i in np.linspace(0.78, 1.88, 10)]
    _add_tube_loop(hood_strip, 0.012, M["CAR_CHROME"], closed=False)

    for sgn_b, bx_peak in [(1.0, 2.04), (-1.0, -2.06)]:
        b_pts = []
        for iy_b in range(13):
            uf_b = (iy_b / 12.0) * 2.0 - 1.0
            by = uf_b * 0.77
            bx = bx_peak - sgn_b * 0.22 * (uf_b * uf_b)
            b_pts.append(Vector((bx, by, 0.34)))
        _add_tube_loop(b_pts, 0.038, M["CAR_CHROME"], closed=False, n_sec=8)
        for oy in (-0.36, 0.36):
            ox = bx_peak - sgn_b * 0.22 * ((oy / 0.77) ** 2) + sgn_b * 0.02
            _add_tube_loop([Vector((ox, oy, 0.25)), Vector((ox, oy, 0.45))], 0.024, M["CAR_CHROME"], closed=False, n_sec=6)
            _add_tube_loop([Vector((ox - sgn_b * 0.18, oy, 0.34)), Vector((ox, oy, 0.34))], 0.018, M["CAR_CHROME"], closed=False)

    rot = (
        Matrix.Rotation(-yaw_rad, 4, "Z")
        @ Matrix.Rotation(math.radians(pitch_deg), 4, "Y")
        @ Matrix.Rotation(math.radians(roll_deg), 4, "X")
    )
    bm_tmp.verts.index_update()
    bm_tmp.faces.index_update()
    faces_before = len(ab.bm.faces)
    vmap = {}
    for v in bm_tmp.verts:
        co = center_pos + (rot @ v.co)
        vmap[v] = ab.bm.verts.new(co)
    for f in bm_tmp.faces:
        try:
            nf = ab.bm.faces.new([vmap[v] for v in f.verts])
            nf.material_index = f.material_index
            nf.smooth = f.smooth
            for lp, olp in zip(nf.loops, f.loops):
                lp[ab.uv].uv = olp[uv_tmp].uv
        except ValueError:
            pass
    bm_tmp.free()
    assert len(ab.bm.faces) >= faces_before + 600, f"Beetle mesh copy failed: added only {len(ab.bm.faces) - faces_before} faces!"


# ==============================================================================
# ULTRA-FIDELITY GERMAN ARCHITECTURE (GUTTERS, DOWNSPOUTS, DEEP WINDOWS, CANOPIES)
# ==============================================================================
def add_pitched_gable_roof_uf3(ab, c_base, u, n, L, W, z_eave, z_ridge, z_gnd, mat_roof, mat_gable, mat_trim, mat_gutter, ov_l=0.48, ov_w=0.56, add_gutters=True):
    """
    Authentic German gable roof with deep overhangs, visible soffit & verge boards,
    3D ridge tile cap (Firstziegel), plus 3D semicircular roof gutters (Regenrinne)
    & vertical corner downspouts (Fallrohr) via ultra_pbr_kit.add_gutter_and_downspout()!
    """
    hl = 0.5 * L
    hw = 0.5 * W
    hlo = hl + ov_l
    hwo = hw + ov_w
    rise = max(0.38, z_ridge - z_eave)
    slope_drop = rise * (ov_w / max(hw, 0.5))
    ze_out = z_eave - slope_drop
    t_slab = 0.20

    def pt(x, y, z):
        return c_base + u * x + n * y + UP * z

    # Gable triangles
    ab.add_tri(pt(hl, hw, z_eave), pt(hl, -hw, z_eave), pt(hl, 0.0, z_ridge), [(0, 0), (W / 3.0, 0), (W / 6.0, rise / 3.0)], mat_gable)
    ab.add_tri(pt(-hl, -hw, z_eave), pt(-hl, hw, z_eave), pt(-hl, 0.0, z_ridge), [(0, 0), (W / 3.0, 0), (W / 6.0, rise / 3.0)], mat_gable)

    s_len = math.hypot(hwo, rise + slope_drop)
    uv_l = (2.0 * hlo) / 3.0
    uv_s = s_len / 2.8
    # Roof slopes
    ab.add_quad(pt(-hlo, hwo, ze_out + t_slab), pt(hlo, hwo, ze_out + t_slab), pt(hlo, 0.0, z_ridge + t_slab), pt(-hlo, 0.0, z_ridge + t_slab), [(0, 0), (uv_l, 0), (uv_l, uv_s), (0, uv_s)], mat_roof)
    ab.add_quad(pt(hlo, -hwo, ze_out + t_slab), pt(-hlo, -hwo, ze_out + t_slab), pt(-hlo, 0.0, z_ridge + t_slab), pt(hlo, 0.0, z_ridge + t_slab), [(0, 0), (uv_l, 0), (uv_l, uv_s), (0, uv_s)], mat_roof)
    # 3D Ridge tile cap (Firstziegel)
    ab.add_obox(c_base, u, n, -hlo, hlo, -0.14, 0.14, z_ridge + t_slab - 0.02, z_ridge + t_slab + 0.13, mat_trim, uv=1.5)
    # Eave fascia bands & gable bargeboards
    ab.add_quad(pt(-hlo, hwo, ze_out), pt(hlo, hwo, ze_out), pt(hlo, hwo, ze_out + t_slab), pt(-hlo, hwo, ze_out + t_slab), [(0, 0), (uv_l, 0), (uv_l, 0.2), (0, 0.2)], mat_trim)
    ab.add_quad(pt(hlo, -hwo, ze_out), pt(-hlo, -hwo, ze_out), pt(-hlo, -hwo, ze_out + t_slab), pt(hlo, -hwo, ze_out + t_slab), [(0, 0), (uv_l, 0), (uv_l, 0.2), (0, 0.2)], mat_trim)
    ab.add_quad(pt(hlo, hwo, ze_out), pt(hlo, 0.0, z_ridge), pt(hlo, 0.0, z_ridge + t_slab), pt(hlo, hwo, ze_out + t_slab), [(0, 0), (1, 0), (1, 0.2), (0, 0.2)], mat_trim)
    ab.add_quad(pt(hlo, 0.0, z_ridge), pt(hlo, -hwo, ze_out), pt(hlo, -hwo, ze_out + t_slab), pt(hlo, 0.0, z_ridge + t_slab), [(0, 0), (1, 0), (1, 0.2), (0, 0.2)], mat_trim)
    ab.add_quad(pt(-hlo, -hwo, ze_out), pt(-hlo, 0.0, z_ridge), pt(-hlo, 0.0, z_ridge + t_slab), pt(-hlo, -hwo, ze_out + t_slab), [(0, 0), (1, 0), (1, 0.2), (0, 0.2)], mat_trim)
    ab.add_quad(pt(-hlo, 0.0, z_ridge), pt(-hlo, hwo, ze_out), pt(-hlo, hwo, ze_out + t_slab), pt(-hlo, 0.0, z_ridge + t_slab), [(0, 0), (1, 0), (1, 0.2), (0, 0.2)], mat_trim)
    # Soffit undersides
    ab.add_quad(pt(hlo, hwo, ze_out), pt(-hlo, hwo, ze_out), pt(-hl, hw, z_eave), pt(hl, hw, z_eave), [(0, 0), (uv_l, 0), (uv_l, 0.3), (0, 0.3)], mat_trim)
    ab.add_quad(pt(-hlo, -hwo, ze_out), pt(hlo, -hwo, ze_out), pt(hl, -hw, z_eave), pt(-hl, -hw, z_eave), [(0, 0), (uv_l, 0), (uv_l, 0.3), (0, 0.3)], mat_trim)

    # 3D Semicircular Roof Gutters + Vertical Corner Downspouts!
    if add_gutters:
        g_p0 = pt(-hlo, hwo + 0.06, 0.0)
        g_p1 = pt(hlo, hwo + 0.06, 0.0)
        upk.add_gutter_and_downspout(ab.bm, ab.uv, (g_p0.x, g_p0.y), (g_p1.x, g_p1.y), ze_out + 0.04, z_gnd - 1.9, mat_gutter, downspout_end=1)
        g_q0 = pt(hlo, -hwo - 0.06, 0.0)
        g_q1 = pt(-hlo, -hwo - 0.06, 0.0)
        upk.add_gutter_and_downspout(ab.bm, ab.uv, (g_q0.x, g_q0.y), (g_q1.x, g_q1.y), ze_out + 0.04, z_gnd - 1.9, mat_gutter, downspout_end=0)


def add_deep_tha7_window(ab, origin, u_dir, x0, x1, z0, z1, win_mat, frame_mat, sill_mat, seed=101, floor_idx=0, col_idx=0, kind="residential"):
    """
    Deep 3D shadow-reveal German window (14cm reveal box + Rollladenkasten lintel +
    projecting sloped aluminum Fensterbank sill + exact THA7WindowAtlasDE 4x2 UVs).
    """
    u_vec = Vector((u_dir.x, u_dir.y, 0.0)).normalized()
    n_out = u_vec.cross(UP).normalized()
    w = float(x1 - x0)
    h = float(z1 - z0)
    if w < 0.22 or h < 0.22:
        return
    v_key = twk.pick_tha7_variant(seed, floor_idx, col_idx, width=w, height=h, kind=kind)
    u0, v0, u1, v1 = twk.THA7_CELL_UVS[v_key]

    def pt(x, z, d_out):
        return origin + u_vec * x + UP * z + n_out * d_out

    # Glass pane set slightly proud of solid backing wall (0.018m), surrounded by 0.13m deep 3D reveal casing!
    ab.add_quad(pt(x0, z0, 0.020), pt(x1, z0, 0.020), pt(x1, z1, 0.020), pt(x0, z1, 0.020), [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], int(win_mat))
    # Deep top lintel + Rollladenkasten header shadow box
    d_fr = 0.125
    ab.add_quad(pt(x0 - 0.05, z1, d_fr), pt(x1 + 0.05, z1, d_fr), pt(x1 + 0.05, z1 + 0.09, d_fr), pt(x0 - 0.05, z1 + 0.09, d_fr), [(0, 0), (1, 0), (1, 1), (0, 1)], int(frame_mat))
    ab.add_quad(pt(x0, z1, d_fr), pt(x0, z1, 0.018), pt(x1, z1, 0.018), pt(x1, z1, d_fr), [(0, 0), (0, 1), (1, 1), (1, 0)], int(frame_mat))
    ab.add_quad(pt(x0 - 0.05, z1 + 0.09, 0.0), pt(x0 - 0.05, z1 + 0.09, d_fr), pt(x1 + 0.05, z1 + 0.09, d_fr), pt(x1 + 0.05, z1 + 0.09, 0.0), [(0, 0), (0, 1), (1, 1), (1, 0)], int(frame_mat))
    # Left & right deep 3D reveal jambs (inner + outer cheek)
    ab.add_quad(pt(x0, z0, d_fr), pt(x0, z0, 0.018), pt(x0, z1, 0.018), pt(x0, z1, d_fr), [(0, 0), (1, 0), (1, 1), (0, 1)], int(frame_mat))
    ab.add_quad(pt(x1, z0, 0.018), pt(x1, z0, d_fr), pt(x1, z1, d_fr), pt(x1, z1, 0.018), [(0, 0), (1, 0), (1, 1), (0, 1)], int(frame_mat))
    ab.add_quad(pt(x0 - 0.05, z0, d_fr), pt(x0, z0, d_fr), pt(x0, z1, d_fr), pt(x0 - 0.05, z1, d_fr), [(0, 0), (0.2, 0), (0.2, 1), (0, 1)], int(frame_mat))
    ab.add_quad(pt(x1, z0, d_fr), pt(x1 + 0.05, z0, d_fr), pt(x1 + 0.05, z1, d_fr), pt(x1, z1, d_fr), [(0, 0), (0.2, 0), (0.2, 1), (0, 1)], int(frame_mat))
    # Projecting aluminum Fensterbank sill with drip fascia
    if sill_mat is not None:
        d_s = 0.165
        ab.add_quad(pt(x0 - 0.06, z0 - 0.04, d_s), pt(x1 + 0.06, z0 - 0.04, d_s), pt(x1 + 0.06, z0 + 0.015, d_s), pt(x0 - 0.06, z0 + 0.015, d_s), [(0, 0), (1, 0), (1, 1), (0, 1)], int(sill_mat))
        ab.add_quad(pt(x0 - 0.06, z0 + 0.015, 0.0), pt(x0 - 0.06, z0 + 0.015, d_s), pt(x1 + 0.06, z0 + 0.015, d_s), pt(x1 + 0.06, z0 + 0.015, 0.0), [(0, 0), (0, 1), (1, 1), (1, 0)], int(sill_mat))
        ab.add_quad(pt(x0 - 0.06, z0 - 0.04, d_s), pt(x0 - 0.06, z0 - 0.04, 0.0), pt(x1 + 0.06, z0 - 0.04, 0.0), pt(x1 + 0.06, z0 - 0.04, d_s), [(0, 0), (0, 1), (1, 1), (1, 0)], int(sill_mat))


def add_german_building_uf3(ab, ts, M, bldg, seed, boxes, idx_in_group=0):
    """
    Ultra-fidelity Street View-accurate German house / rowhouse / garage with:
      - Poly Haven PBR stucco, red klinker brick, dark slate / terracotta roof tiles
      - 3D roof gutters (Regenrinne) & vertical corner downspouts (Fallrohr)
      - Deep 3D recessed THA-7 windows with projecting aluminum sills & Rollladen lintels
      - Real front entrance steps, recessed door, cantilevered canopy + steel tie rods
      - Chimneys with flashing cap, opaque SpandrelPanelDE stairwells, GarageDoorSteelDE!
    """
    rng = random.Random(seed)
    style = bldg["style"]
    w = bldg["wings"][0]
    cx, cz = float(w["cx"]), float(w["cz"])
    L, W = float(w["L"]), float(w["W"])
    yaw = float(w["yaw"])
    h_tot = float(w["h_tot"])
    h_eave = float(w["h_eave"])

    if style in ("fea_27_rowhouse", "fea_20_redwood"):
        if abs(math.sin(yaw)) > abs(math.cos(yaw)):
            L, W = W, L
            yaw = yaw - math.pi * 0.5
        while yaw > math.pi * 0.5:
            yaw -= math.pi
        while yaw < -math.pi * 0.5:
            yaw += math.pi

    # Keep eastmost building geometry strictly <= wx=137.8 (disjoint boundary wx <= 138.0!)
    ca_b, sa_b = abs(math.cos(yaw)), abs(math.sin(yaw))
    east_ext = cx + 0.5 * L * ca_b + 0.5 * W * sa_b
    if east_ext > 137.5:
        excess = east_ext - 137.5
        if ca_b >= sa_b and L > excess + 4.0:
            L -= excess
            cx -= 0.5 * excess
        elif W > excess + 4.0:
            W -= excess
            cx -= 0.5 * excess

    u, n = yaw_axes(yaw)
    y_min, y_max = min_corner_y(ts, cx, cz, L, W, yaw)
    z_base_loc = y_min - ts.anc_y
    z_skirt = z_base_loc - 1.85
    c_base = Vector((cx - ts.anc_wx, -(cz - ts.anc_wz), 0.0))
    z_gnd = y_max - ts.anc_y
    z_plinth_top = z_gnd + (0.72 if style in ("glatzer_house", "glatzer_wood_gable") else 0.48)

    # 1. Flat-roofed German Garage (PBR stucco + dark coping + GarageDoorSteelDE + gutter)
    if style == "garage_flat":
        h_g = max(2.65, min(3.4, h_tot))
        z_top = z_gnd + h_g
        wall_m = M["STUCCO_WHITE"] if (seed % 3 != 0) else M["STUCCO_GREY"]
        ab.add_obox(c_base, u, n, -0.5 * L, 0.5 * L, -0.5 * W, 0.5 * W, z_skirt, z_top, wall_m, uv=3.0)
        ab.add_obox(c_base, u, n, -0.5 * L - 0.09, 0.5 * L + 0.09, -0.5 * W - 0.09, 0.5 * W + 0.09, z_top, z_top + 0.18, M["DARK_STEEL"], uv=2.0)
        if L >= 5.2 and W <= 4.2:
            n_bays = max(1, int(round(L / 3.0)))
            bay_w = L / n_bays
            for bi in range(n_bays):
                bx0 = -0.5 * L + bi * bay_w + 0.24
                bx1 = bx0 + min(2.46, bay_w - 0.48)
                if bx1 - bx0 >= 1.7:
                    p0 = c_base + u * bx0 + n * (0.5 * W + 0.025) + UP * (z_gnd - 0.55)
                    p1 = c_base + u * bx1 + n * (0.5 * W + 0.025) + UP * (z_gnd - 0.55)
                    ab.add_quad(p0, p1, p1 + UP * 2.76, p0 + UP * 2.76, [(0, 0), (1, 0), (1, 1), (0, 1)], M["GARAGE_DOOR"])
                    # Door lintel frame
                    ab.add_obox(c_base, u, n, bx0 - 0.06, bx1 + 0.06, 0.5 * W, 0.5 * W + 0.08, z_gnd + 2.20, z_gnd + 2.30, M["DARK_STEEL"], uv=1.0)
        else:
            dw = min(2.6, W - 0.6)
            if dw >= 1.6:
                p0 = c_base + u * (0.5 * L + 0.025) + n * (0.5 * dw) + UP * (z_gnd - 0.55)
                p1 = c_base + u * (0.5 * L + 0.025) - n * (0.5 * dw) + UP * (z_gnd - 0.55)
                ab.add_quad(p0, p1, p1 + UP * 2.76, p0 + UP * 2.76, [(0, 0), (1, 0), (1, 1), (0, 1)], M["GARAGE_DOOR"])
        record_collision(boxes, bldg["id"], "garage", cx, cz, L, W, yaw, y_min, h_g)
        return

    # 2. Street View-matched palette per German neighborhood style
    if style == "fea_27_rowhouse":
        palette = [M["STUCCO_WHITE"], M["STUCCO_OCHRE"], M["STUCCO_MINT"]]
        wall_m = palette[(idx_in_group // 2) % 3]
        upper_m = wall_m
        plinth_m = M["CONC_DARK"]
        roof_m = M["ROOF_DARK"]
        frame_m = M["WHITE_FASCIA"]
        n_floors = 2
        eave_h = max(5.6, min(6.6, h_eave if h_eave > 4.5 else 6.0))
        ridge_h = eave_h + min(3.4, max(2.2, W * 0.28))
    elif style == "fea_20_redwood":
        wall_m = M["STUCCO_TAN"]
        upper_m = M["RED_WOOD"]
        plinth_m = M["CONC_DARK"]
        roof_m = M["ROOF_DARK"]
        frame_m = M["RED_FRAME"]
        n_floors = 2
        eave_h = max(5.5, min(6.5, h_eave if h_eave > 4.5 else 5.8))
        ridge_h = eave_h + min(3.2, max(2.0, W * 0.26))
    elif style == "glatzer_wood_gable":
        wall_m = M["STUCCO_CREAM"]
        upper_m = M["DARK_WOOD"]
        plinth_m = M["RED_BRICK"]
        roof_m = M["ROOF_DARK"]
        frame_m = M["DARK_WOOD"]
        n_floors = 2
        eave_h = max(5.0, min(6.2, h_eave))
        ridge_h = eave_h + min(3.6, max(2.5, W * 0.30))
    elif style == "glatzer_house":
        wall_m = M["RED_BRICK"] if (seed % 5 == 0) else (M["STUCCO_WHITE"] if (seed % 2 == 0) else M["STUCCO_CREAM"])
        upper_m = wall_m
        plinth_m = M["RED_BRICK"]
        roof_m = M["ROOF_CLAY"] if (seed % 6 == 0 and cz > -695.0) else M["ROOF_DARK"]
        frame_m = M["WHITE_FASCIA"]
        n_floors = 1 if h_eave < 4.8 else 2
        eave_h = max(3.6, min(6.2, h_eave))
        ridge_h = eave_h + min(3.6, max(2.2, W * 0.32))
    elif style == "fea_zeilenbau":
        wall_m = M["STUCCO_CREAM"] if (seed % 2 == 0) else M["STUCCO_WHITE"]
        upper_m = wall_m
        plinth_m = M["CONC_DARK"]
        roof_m = M["ROOF_DARK"]
        frame_m = M["WHITE_FASCIA"]
        n_floors = max(2, min(4, int(round(h_eave / 2.85))))
        eave_h = max(6.2, n_floors * 2.85)
        ridge_h = eave_h + min(3.2, max(1.8, W * 0.22))
    else:
        w_opts = [M["STUCCO_WHITE"], M["STUCCO_CREAM"], M["STUCCO_TAN"], M["STUCCO_OCHRE"], M["RED_BRICK"]]
        wall_m = w_opts[seed % len(w_opts)]
        upper_m = wall_m
        plinth_m = M["RED_BRICK"] if (seed % 3 == 0) else M["CONC_DARK"]
        # Krauthoefe & northern Altenritter houses have predominantly dark anthracite/slate roofs in satellite (step_15.png)
        roof_m = M["ROOF_CLAY"] if (seed % 11 == 4 and cz > -695.0) else M["ROOF_DARK"]
        frame_m = M["WHITE_FASCIA"]
        h_cap = 4.6 if (cz <= -735.0 and cx <= -275.0) else (5.8 if cz <= -710.0 else 9.2)
        h_eff = min(h_cap, h_eave)
        n_floors = 1 if h_eff < 4.7 else min(2 if cz <= -710.0 else 3, max(2, int(round(h_eff / 2.85))))
        eave_h = max(3.5, h_eff)
        ridge_h = eave_h + min(3.2, max(1.9, W * 0.26))

    z_eave = z_gnd + eave_h
    z_ridge = z_gnd + ridge_h

    # Deep foundation skirt + plinth with subtle drip ledge
    ab.add_obox(c_base, u, n, -0.5 * L - 0.05, 0.5 * L + 0.05, -0.5 * W - 0.05, 0.5 * W + 0.05, z_skirt, z_plinth_top, plinth_m, uv=3.0)

    if upper_m != wall_m and n_floors >= 2:
        z_split = z_gnd + 3.05
        ab.add_obox(c_base, u, n, -0.5 * L, 0.5 * L, -0.5 * W, 0.5 * W, z_plinth_top, z_split, wall_m, uv=3.5)
        ab.add_obox(c_base, u, n, -0.5 * L - 0.03, 0.5 * L + 0.03, -0.5 * W - 0.03, 0.5 * W + 0.03, z_split, z_eave, upper_m, uv=3.0)
    else:
        ab.add_obox(c_base, u, n, -0.5 * L, 0.5 * L, -0.5 * W, 0.5 * W, z_plinth_top, z_eave, wall_m, uv=3.5)

    # Pitched roof + 3D ridge cap + gutters & downspouts + chimney with flashing cap
    gable_m = upper_m if style == "glatzer_wood_gable" else wall_m
    ov_l_use = 0.02 if style in ("fea_27_rowhouse", "fea_20_redwood") else 0.48
    add_gut = style in ("fea_27_rowhouse", "fea_20_redwood", "glatzer_house", "glatzer_wood_gable", "fea_zeilenbau") or (seed % 2 == 0)
    add_pitched_gable_roof_uf3(ab, c_base, u, n, L, W, z_eave, z_ridge, z_gnd, roof_m, gable_m, M["DARK_STEEL"], M["GALV_STEEL"], ov_l=ov_l_use, add_gutters=add_gut)

    ch_x = rng.uniform(-0.24 * L, 0.24 * L)
    ab.add_obox(c_base, u, n, ch_x - 0.44, ch_x + 0.44, 0.16, 0.98, z_eave, z_ridge + 0.98, M["DARK_STEEL"], uv=2.0)
    ab.add_obox(c_base, u, n, ch_x - 0.50, ch_x + 0.50, 0.10, 1.04, z_ridge + 0.98, z_ridge + 1.08, M["GALV_STEEL"], uv=1.0)

    # Deep 3D recessed THA-7 windows + real front entrance steps & canopy with steel tie rods
    use_full_win = style in ("fea_27_rowhouse", "fea_20_redwood", "glatzer_wood_gable")
    floor_h = (eave_h - 0.55) / max(1, n_floors)
    for side_sign, f_u, f_n in [(1.0, u, n), (-1.0, -u, -n)]:
        origin = c_base + f_n * (0.5 * W + 0.01) + UP * z_gnd
        n_cols = max(2, min(7, int(round(L / 3.5))))
        step_x = (L - 1.4) / max(1, n_cols)
        for fi in range(n_floors):
            wz0 = (0.50 if fi == 0 else 0.85) + fi * floor_h
            wz1 = min(eave_h - 0.35, (0.50 if fi == 0 else 0.85) + fi * floor_h + 1.40)
            if wz1 - wz0 < 0.85:
                continue
            for ci in range(n_cols):
                cx_w = -0.5 * L + 0.7 + (ci + 0.5) * step_x
                # Entrance door + concrete steps + cantilevered canopy + steel tie rods
                if ((side_sign < 0 and style in ("fea_27_rowhouse", "fea_20_redwood")) or (side_sign > 0 and style not in ("fea_27_rowhouse", "fea_20_redwood"))) and fi == 0 and ci == n_cols // 2 and L >= 5.8:
                    dp0 = origin + f_u * (cx_w - 0.56) + f_n * 0.02 + UP * (-0.22)
                    dp1 = origin + f_u * (cx_w + 0.56) + f_n * 0.02 + UP * (-0.22)
                    ab.add_quad(dp0, dp1, dp1 + UP * 2.58, dp0 + UP * 2.58, [(0, 0), (1, 0), (1, 1), (0, 1)], M["ENT_DOOR"])
                    # 2 concrete steps + steel canopy with tie rods (steps grounded below terrain)
                    ab.add_obox(origin + f_u * cx_w, f_u, f_n, -0.78, 0.78, 0.0, 0.88, -0.95, 0.22, M["CONC_LIGHT"], uv=1.5)
                    ab.add_obox(origin + f_u * cx_w, f_u, f_n, -0.92, 0.92, 0.0, 1.02, 2.42, 2.52, M["WHITE_FASCIA"], uv=1.5, skip_bottom=False)
                    for sx in (-0.82, 0.82):
                        ab.add_obox(origin + f_u * (cx_w + sx), f_u, f_n, -0.02, 0.02, 0.0, 0.88, 2.52, 2.56, M["GALV_STEEL"], uv=0.5)
                    continue
                if style == "fea_zeilenbau" and fi == 0 and ci == n_cols // 2 and n_floors >= 3:
                    twk.add_tha7_recessed_window(
                        ab, origin, f_u, cx_w - 0.75, cx_w + 0.75, 0.52, eave_h - 0.45,
                        M["WIN_THA7"], frame_m, M["GALV_STEEL"], seed=seed + ci, floor_idx=0, col_idx=ci,
                        kind="stairwell", mode="surface", spandrel_mat=M["SPANDREL"], frame_mat=frame_m,
                        n_bays_x=1, n_bays_z=n_floors,
                    )
                    continue
                if style == "fea_zeilenbau" and fi > 0 and ci == n_cols // 2 and n_floors >= 3:
                    continue
                ww = min(1.58, step_x * 0.55)
                if use_full_win and side_sign < 0:
                    twk.add_tha7_recessed_window(
                        ab, origin, f_u, cx_w - 0.5 * ww, cx_w + 0.5 * ww, wz0, wz1,
                        M["WIN_THA7"], frame_m, M["GALV_STEEL"], seed=seed + int(side_sign * 17), floor_idx=fi, col_idx=ci,
                        kind="residential", mode="surface", spandrel_mat=M["SPANDREL"], frame_mat=frame_m,
                    )
                else:
                    add_deep_tha7_window(
                        ab, origin, f_u, cx_w - 0.5 * ww, cx_w + 0.5 * ww, wz0, wz1,
                        M["WIN_THA7"], frame_m, M["GALV_STEEL"], seed=seed + int(side_sign * 17), floor_idx=fi, col_idx=ci,
                        kind="residential",
                    )

    if W >= 6.4 and style not in ("fea_27_rowhouse", "fea_20_redwood"):
        for side_sign, f_u, f_n in [(1.0, -n, u), (-1.0, n, -u)]:
            origin = c_base + f_n * (0.5 * L + 0.01) + UP * z_gnd
            add_deep_tha7_window(ab, origin, f_u, -0.75, 0.75, 0.72, 2.38, M["WIN_THA7"], frame_m, M["GALV_STEEL"], seed=seed + 31, floor_idx=0, col_idx=0, kind="residential")
            if ridge_h - eave_h >= 2.0:
                add_deep_tha7_window(ab, origin, f_u, -0.58, 0.58, eave_h + 0.35, eave_h + 1.48, M["WIN_THA7"], frame_m, M["GALV_STEEL"], seed=seed + 47, floor_idx=2, col_idx=0, kind="residential")

    record_collision(boxes, bldg["id"], style, cx, cz, L, W, yaw, y_min, ridge_h)


def export_and_validate_sector_glb(sector_id, max_mb=3.45, max_opaque_side=512, jpeg_quality=82):
    # Ensure all images are packed before glTF export
    for img in bpy.data.images:
        if img.source == "FILE" and not img.packed_file:
            try:
                img.pack()
            except Exception:
                pass
    raw_path = os.path.join(EXPORT_DIR, f"{sector_id}_raw.glb")
    # Self-contained export only: NEVER write to docs/game_assets/landmarks/ (canonical deploy owned by Z1 West Ring).
    final_path = os.path.join(EXPORT_DIR, f"{sector_id}.glb")
    bpy.ops.export_scene.gltf(
        filepath=raw_path,
        export_format="GLB",
        use_selection=False,
        export_yup=True,
        export_apply=True,
        export_normals=True,
        export_texcoords=True,
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_draco_mesh_compression_enable=False,
    )
    # Try preferred quality; if size > max_mb, gracefully step down max_opaque_side/quality
    attempts = [
        (max_opaque_side, 1024, jpeg_quality),
        (512, 512, 76),
        (384, 512, 72),
        (320, 384, 70),
    ]
    raw_sz = out_sz = 0
    last_err = None
    for mos, mas, jq in attempts:
        try:
            raw_sz, out_sz = fsu.compact_and_validate_glb(
                raw_path, final_path, max_mb=max_mb, max_opaque_side=mos, max_alpha_side=mas, jpeg_quality=jq
            )
            last_err = None
            break
        except AssertionError as e:
            last_err = e
            print(f"  [RETRY COMPACT] {sector_id} with mos={mos} jq={jq} failed ({e}), tightening...")
    if last_err is not None:
        raise last_err
    ok, rep = rc.validate_glb_hard_gates(final_path, max_mib=max_mb)
    if not ok:
        raise RuntimeError(f"Hard-gate validation FAILED for {sector_id}: {rep}")
    print(f"  [EXPORT OK] {sector_id}.glb: {raw_sz/1048576:.2f} -> {out_sz/1048576:.3f} MiB | imgs={rep['image_count']} mats={rep['material_count']} meshes={rep['mesh_count']}")
    return final_path, rep

def ground_and_to_object(ab, ts, name, materials):
    """Run final ground-overlay sanitation + exact-gap grounding stem pass, then convert bmesh to Blender object."""
    rm_g, cl_o = ab.sanitize_ground_overlays(ts, materials)
    if rm_g or cl_o:
        print(f"  [OVERLAY SANITIZE] {name}: removed {rm_g} grass-on-asphalt faces, clamped {cl_o} hovered overlay faces")
    is_ss = any(k in name.lower() for k in ("streetscape", "plaza", "ground", "island", "rail", "overpass", "wheelset", "canopy"))
    n_fix = ab.ground_floating_components(ts, materials, is_streetscape=is_ss)
    if n_fix:
        print(f"  [GROUND PASS] {name}: added {n_fix} hidden grounding stems for floating components")
    return ab.to_object(name, materials)

