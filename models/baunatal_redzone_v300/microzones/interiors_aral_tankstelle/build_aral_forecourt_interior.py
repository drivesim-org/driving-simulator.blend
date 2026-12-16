#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_aral_forecourt_interior.py -- 1:1 Street View photorealistic enterable
Aral Tankstelle Baunatal forecourt, canopy/pumps, REWE To Go / PetitBistro
glazed shop interior, and Aral SuperWash car-wash hall (MZ-15/17 FEA).

Target GLB ID : bz_aral_forecourt_interior
Anchor XZ     : (843.0, -420.0), radius 80.0
Output GLB    : exports/bz_aral_forecourt_interior.glb (<= 2.50 MiB, SOF0 JPEG/PNG,
                0 Cyrillic, 0 baked 3D trees, 0 origami cars, 0 emissiveFactor,
                road_hits == 0 on live FSB GM_ASPHALT, 0 mask overlaps).

Engine contract (DRIVABLE_INTERIORS_SPEC.md):
  - FS_DRIVABLE_ApronConcrete  : sloped concrete forecourt apron mesh filling the
    live FSB terrain hole between the FSB lane-A asphalt edge and the main road
    sidewalk edge (s=10.2..41.2, d=mat0-free corridor), tagged for drivable deck.
  - FS_DRIVABLE_WashPadConcrete: concrete pad under SuperWash hall + vacuums/lane.
  - FS_COLLIDER_* meshes        : 3D boxes (extracted as AABB collision boxes in
    landmark-local space) for pump islands, canopy columns, shopfront ext walls /
    interior core, carwash walls, vacuum posts, air/water tower, totems.
  - Everything strictly sits in the FSB terrain hole (0 vertices on GM_ASPHALT).

Run via:
  /home/user/.local/bin/drivesim-run blender -- blender --background -t 2 \
    --python-exit-code 1 --python .../build_aral_forecourt_interior.py
"""

import json
import math
import os
import sys
import time

for _sp in (
    "/home/user/.local/lib/python3.13/site-packages",
    "/usr/lib/python3/dist-packages",
):
    if os.path.isdir(_sp) and _sp not in sys.path:
        sys.path.append(_sp)

import bpy
import numpy as np
from PIL import Image

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = os.path.dirname(os.path.dirname(BASE_DIR))
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
for _p in (BASE_DIR, REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import redzone_common as rc
import baunatal_core_fsb_utils as fsu

LID = "bz_aral_forecourt_interior"
ANCHOR_X = 843.0
ANCHOR_Z = -420.0
TILES = [(401, 399)]
TEX_DIR = os.path.join(BASE_DIR, "textures")
OUT_DIR = os.path.join(BASE_DIR, "exports")
OUT_GLB = os.path.join(OUT_DIR, f"{LID}.glb")
OUT_MANIFEST = os.path.join(BASE_DIR, "aral_forecourt_manifest.json")
BOUNDS_JSON = os.path.join(BASE_DIR, "apron_bounds.json")

# ------------------------------------------------------------------------------
# Shop/forecourt local frame (s along shop front from south to north,
# d outward from existing shop facade toward FEA road)
# ------------------------------------------------------------------------------
S0 = np.array([833.42, -439.02], dtype=np.float64)
DIR_F = np.array([0.313358, 0.949635], dtype=np.float64)
NRM_OUT = np.array([-0.949635, 0.313358], dtype=np.float64)


def P(s, d):
    """(s, d) shop-frame -> world (wx, wz)."""
    v = S0 + DIR_F * float(s) + NRM_OUT * float(d)
    return float(v[0]), float(v[1])


def w_to_sd(wx, wz):
    A = np.column_stack([DIR_F, NRM_OUT])
    sd = np.linalg.solve(A, np.array([wx - S0[0], wz - S0[1]], dtype=np.float64))
    return float(sd[0]), float(sd[1])


# ------------------------------------------------------------------------------
# FSB sampler for exact terrain heights + asphalt guard
# ------------------------------------------------------------------------------
T0 = time.time()
FSB = fsu.FSBSurfaceSampler(TILES, ANCHOR_X, ANCHOR_Z, roi=(805.0, 880.0, -455.0, -375.0), cell_size=2.0)
ANC_Y = float(FSB.hgt_at(ANCHOR_X, ANCHOR_Z))
print(f"[aral] FSB loaded in {time.time()-T0:.1f}s anc_y={ANC_Y:.4f}", flush=True)


def local_xyz(wx, wy, wz):
    """World -> Blender local (X East, Y North, Z Up)."""
    return (float(wx) - ANCHOR_X, -(float(wz) - ANCHOR_Z), float(wy) - ANC_Y)


def surf_y(wx, wz):
    """Rendered surface height (max ground/FSB tri else hgt_at)."""
    return float(FSB.surface_y(float(wx), float(wz), "max_ground"))


def hgt_y(wx, wz):
    return float(FSB.hgt_at(float(wx), float(wz)))


def is_mat0(wx, wz):
    cx = int(math.floor(wx / 2.0))
    cz = int(math.floor(wz / 2.0))
    for tid in FSB.grid.get((cx, cz), ()):
        if FSB.tri_mats[tid] != 0:
            continue
        if FSB._bary_tri_y(FSB.tris[tid], float(wx), float(wz)) is not None:
            return True
    return False


def fsb_mats_at(wx, wz):
    """Sorted list of live FSB material ids covering world (wx, wz)."""
    cx = int(math.floor(wx / 2.0))
    cz = int(math.floor(wz / 2.0))
    out = set()
    for tid in FSB.grid.get((cx, cz), ()):
        if FSB._bary_tri_y(FSB.tris[tid], float(wx), float(wz)) is not None:
            out.add(int(FSB.tri_mats[tid]))
    return sorted(out)


def first_mat0_d(s, d_start=3.05, d_max=24.0, step=0.04):
    """First d >= d_start along shop-frame row s where live FSB GM_ASPHALT (mat 0) starts."""
    d = float(d_start)
    while d <= d_max:
        wx, wz = P(s, d)
        if is_mat0(wx, wz):
            return d
        d += step
    return float(d_max)


def first_mat7_d(s, d_start=3.55, d_max=24.0, step=0.04):
    """First d >= d_start along row s where live FSB sidewalk (mat 7) starts (else None)."""
    d = float(d_start)
    while d <= d_max:
        wx, wz = P(s, d)
        if 7 in fsb_mats_at(wx, wz):
            return d
        d += step
    return None


def bank_y(s, d, extra=0.042):
    """Max rendered FSB surface height around (s,d) in shop frame + clearance.
    Neighbor sampling ensures coarse drivable-grid cells never let a steep raised
    FSB verge/sidewalk bank poke through between vertices (zero green slivers)."""
    m = -1e9
    for ds in (-0.28, 0.0, 0.28):
        for dd in (-0.28, 0.0, 0.28):
            wx, wz = P(s + ds, d + dd)
            try:
                v = surf_y(wx, wz)
            except Exception:
                v = hgt_y(wx, wz)
            if v > m:
                m = v
    wx, wz = P(s, d)
    return max(m + extra, hgt_y(wx, wz) + 0.034)


# ------------------------------------------------------------------------------
# Geometry accumulator (multiple objects:
#   visual mesh, FS_DRIVABLE apron mesh, FS_DRIVABLE wash pad mesh,
#   FS_COLLIDER boxes mesh)
# ------------------------------------------------------------------------------
class Acc:
    def __init__(self, uv_meters=2.0):
        self.verts = []
        self.faces = []
        self.face_mats = []
        self.face_uvs = []
        self.face_smooth = []
        self.uv_meters = float(uv_meters)

    def v(self, p):
        self.verts.append((float(p[0]), float(p[1]), float(p[2])))
        return len(self.verts) - 1

    def face(self, idxs, mat, uvs, smooth=False):
        self.faces.append(tuple(int(i) for i in idxs))
        self.face_mats.append(mat)
        self.face_uvs.append([(float(u), float(v)) for u, v in uvs])
        self.face_smooth.append(bool(smooth))

    # -- shop-frame emission helpers ------------------------------------------
    def sd_vert(self, s, d, wy_up):
        wx, wz = P(s, d)
        return self.v(local_xyz(wx, wy_up, wz))

    def sd_quad(self, s0, s1, d0, d1, wy_fn, mat, uv_rect=(0, 0, 1, 1), smooth=False, flip=False):
        """Quad in (s,d) plane with height from wy_fn(s,d). UV mapped across rect."""
        c = [(s0, d0), (s1, d0), (s1, d1), (s0, d1)]
        if flip:
            c = [c[0], c[3], c[2], c[1]]
        idxs = [self.sd_vert(s, d, wy_fn(s, d)) for s, d in c]
        u0, v0, u1, v1 = uv_rect
        uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
        if flip:
            uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
        self.face(idxs, mat, uvs, smooth)

    # -- axis-aligned box in (s,d) frame --------------------------------------
    def sd_box(self, s0, s1, d0, d1, y0_fn, y1, mat, uv_scale=None, uv_rects=None,
               skip_bottom=False, skip_top=False):
        """
        Box aligned to (s,d) frame. y0_fn = base world height (callable or float),
        y1 = top world height (float or callable). Sides get meter UVs; optional
        uv_rects={'front':(u0,v0,u1,v1), 'back':.., 'left':.., 'right':.., 'top':..}
        """
        def yb(s, d):
            return float(y0_fn(s, d)) if callable(y0_fn) else float(y0_fn)

        def yt(s, d):
            return float(y1(s, d)) if callable(y1) else float(y1)

        u0 = 1.0 / (uv_scale or self.uv_meters)
        # corners in (s,d)
        c00, c10, c11, c01 = (s0, d0), (s1, d0), (s1, d1), (s0, d1)
        # 8 verts
        b00 = self.sd_vert(*c00, yb(*c00))
        b10 = self.sd_vert(*c10, yb(*c10))
        b11 = self.sd_vert(*c11, yb(*c11))
        b01 = self.sd_vert(*c01, yb(*c01))
        t00 = self.sd_vert(*c00, yt(*c00))
        t10 = self.sd_vert(*c10, yt(*c10))
        t11 = self.sd_vert(*c11, yt(*c11))
        t01 = self.sd_vert(*c01, yt(*c01))

        def side_uv(wm, hm):
            return [(0, 0), (wm * u0, 0), (wm * u0, hm * u0), (0, hm * u0)]

        # Outward-facing winding: shop-frame is right-handed? Check: dir_f x nrm_out
        # dir_f=(0.313,0.949) in (x,z); nrm=(-0.949,0.313). Cross in XZ gives -... we
        # determine per-face normals by emitting and fixing with Blender recalc later.
        # Here define explicit order and call recalc normals on mesh at the end.
        ws = abs(s1 - s0) * u0
        wd = abs(d1 - d0) * u0
        hs = max(0.01, (yt(s0, d0) - yb(s0, d0)) * u0)

        # d0 side (faces -d, viewed from -d side u increases toward -s)
        self.face([b10, b00, t00, t10], mat, [(ws, 0), (0, 0), (0, hs), (ws, hs)])
        # d1 side (faces +d, viewed from +d side u increases toward +s)
        self.face([b01, b11, t11, t01], mat, [(ws, 0), (0, 0), (0, hs), (ws, hs)])
        # s0 side (faces -s)
        self.face([b00, b01, t01, t00], mat, [(0, 0), (wd, 0), (wd, hs), (0, hs)])
        # s1 side (faces +s)
        self.face([b11, b10, t10, t11], mat, [(0, 0), (wd, 0), (wd, hs), (0, hs)])
        if not skip_top:
            self.face([t00, t01, t11, t10], mat, [(0, 0), (ws, 0), (ws, wd), (0, wd)])
        if not skip_bottom:
            self.face([b00, b10, b11, b01], mat, [(0, 0), (ws, 0), (ws, wd), (0, wd)])

        # Optional face-specific textured panels (overlay quads slightly offset outward)
        if uv_rects:
            eps = 0.012
            def panel(pts4, rect, flip=False):
                idxs = [self.sd_vert(*p[:2], p[2]) for p in pts4]
                u0r, v0r, u1r, v1r = rect
                uvs = [(u0r, v0r), (u1r, v0r), (u1r, v1r), (u0r, v1r)]
                if flip:
                    uvs = [uvs[1], uvs[0], uvs[3], uvs[2]]
                self.face(idxs, mat, uvs)
            if "d0" in uv_rects:
                r = uv_rects["d0"]
                panel([(s1, d0 - eps, yb(s1, d0)), (s0, d0 - eps, yb(s0, d0)),
                       (s0, d0 - eps, yt(s0, d0)), (s1, d0 - eps, yt(s1, d0))], r)
            if "d1" in uv_rects:
                r = uv_rects["d1"]
                panel([(s0, d1 + eps, yb(s0, d1)), (s1, d1 + eps, yb(s1, d1)),
                       (s1, d1 + eps, yt(s1, d1)), (s0, d1 + eps, yt(s0, d1))], r)
            if "s0" in uv_rects:
                r = uv_rects["s0"]
                panel([(s0 - eps, d0, yb(s0, d0)), (s0 - eps, d1, yb(s0, d1)),
                       (s0 - eps, d1, yt(s0, d1)), (s0 - eps, d0, yt(s0, d0))], r)
            if "s1" in uv_rects:
                r = uv_rects["s1"]
                panel([(s1 + eps, d1, yb(s1, d1)), (s1 + eps, d0, yb(s1, d0)),
                       (s1 + eps, d0, yt(s1, d0)), (s1 + eps, d1, yt(s1, d1))], r)

    def quad_pts(self, p0, p1, p2, p3, mat, uvs, smooth=False):
        idxs = [self.v(p) for p in (p0, p1, p2, p3)]
        self.face(idxs, mat, uvs, smooth)

    def tri_pts(self, p0, p1, p2, mat, uvs, smooth=False):
        idxs = [self.v(p) for p in (p0, p1, p2)]
        self.face(idxs, mat, uvs, smooth)

    def cyl_y(self, cx_s, cz_d, radius, y0, y1, seg, mat, smooth=True, y0_fn=None, y1_fn=None):
        """Vertical cylinder (or tapered) in (s,d) frame."""
        n = seg
        ring_b = []
        ring_t = []
        for i in range(n):
            ang = 2.0 * math.pi * i / n
            s = cx_s + radius * math.cos(ang)
            d = cz_d + radius * math.sin(ang)
            yb = y0_fn(s, d) if callable(y0_fn) else y0
            yt = y1_fn(s, d) if callable(y1_fn) else y1
            ring_b.append(self.sd_vert(s, d, yb))
            ring_t.append(self.sd_vert(s, d, yt))
        for i in range(n):
            j = (i + 1) % n
            u0 = i / float(n) * 2.0
            u1 = (i + 1) / float(n) * 2.0
            self.face([ring_b[i], ring_b[j], ring_t[j], ring_t[i]], mat,
                      [(u0, 0), (u1, 0), (u1, 1), (u0, 1)], smooth=smooth)

    def hose_curve(self, pts_sdy, radius, seg, mat, smooth=True):
        """Sweep circular tube along a 3D polyline in (s,d,wy)."""
        n = len(pts_sdy)
        if n < 2:
            return
        rings = []
        for i in range(n):
            p = np.array(pts_sdy[i], dtype=np.float64)
            if i == 0:
                tang = np.array(pts_sdy[1]) - p
            elif i == n - 1:
                tang = p - np.array(pts_sdy[n - 2])
            else:
                tang = np.array(pts_sdy[i + 1]) - np.array(pts_sdy[i - 1])
            ln = float(np.linalg.norm(tang))
            if ln < 1e-9:
                tang = np.array([1.0, 0.0, 0.0])
            else:
                tang /= ln
            up = np.array([0.0, 0.0, 1.0])
            if abs(float(np.dot(tang, up))) > 0.95:
                up = np.array([1.0, 0.0, 0.0])
            u = np.cross(tang, up)
            u /= max(1e-9, float(np.linalg.norm(u)))
            w = np.cross(tang, u)
            ring = []
            for k in range(seg):
                ang = 2.0 * math.pi * k / seg
                q = p + radius * (math.cos(ang) * u + math.sin(ang) * w)
                ring.append(self.sd_vert(q[0], q[1], q[2]))
            rings.append(ring)
        for i in range(n - 1):
            for k in range(seg):
                k2 = (k + 1) % seg
                self.face([rings[i][k], rings[i][k2], rings[i + 1][k2], rings[i + 1][k]],
                          mat, [(k / seg, i), ((k + 1) / seg, i),
                                ((k + 1) / seg, i + 1), (k / seg, i + 1)], smooth=smooth)
        # end caps
        if seg >= 3:
            c0 = self.sd_vert(*pts_sdy[0])
            for k in range(seg):
                self.face([c0, rings[0][(k + 1) % seg], rings[0][k]], mat,
                          [(0.5, 0.5), (0.5, 0.5), (0.5, 0.5)])
            c1 = self.sd_vert(*pts_sdy[-1])
            for k in range(seg):
                self.face([c1, rings[-1][k], rings[-1][(k + 1) % seg]], mat,
                          [(0.5, 0.5), (0.5, 0.5), (0.5, 0.5)])


VIS = Acc(uv_meters=2.0)        # visual architecture
APRON = Acc(uv_meters=2.0)      # FS_DRIVABLE apron
WASH_PAD = Acc(uv_meters=2.0)   # FS_DRIVABLE carwash + vacuum pad
COLL_BOXES = []                 # declarative world-space collisionBoxes (relativeY=true)


def add_collider_box(s0, s1, d0, d1, y0_world, y1_world, tag="solid"):
    """Record vertical-bounded collision box(es) for landmarks.json `collisionBoxes`.
    Long rotated boxes are subdivided into ~1.3m strips in (s,d) frame and emitted as
    world axis-aligned minX/maxX/minZ/maxZ boxes with relativeY=true (relative to ANC_Y).
    """
    ls = float(s1 - s0)
    ld = float(d1 - d0)
    ns = max(1, int(math.ceil(ls / 1.30)))
    nd = max(1, int(math.ceil(ld / 1.30)))
    for i in range(ns):
        sa = s0 + ls * i / ns
        sb = s0 + ls * (i + 1) / ns
        for j in range(nd):
            da = d0 + ld * j / nd
            db = d0 + ld * (j + 1) / nd
            xs, zs = [], []
            for (ss, dd) in ((sa, da), (sb, da), (sb, db), (sa, db)):
                wx, wz = P(ss, dd)
                xs.append(wx); zs.append(wz)
            # NOTE: engine collectCollisions() overrides relativeY=true to ALSO treat
            # minX/minZ as local coords (offset by landmark x/z). To keep world XZ + world Y
            # colliders exact we use relativeY=false with absolute world minY/maxY.
            COLL_BOXES.append({
                "minX": round(min(xs), 3), "maxX": round(max(xs), 3),
                "minZ": round(min(zs), 3), "maxZ": round(max(zs), 3),
                "minY": round(float(y0_world), 3),
                "maxY": round(float(y1_world), 3),
                "kind": tag,
            })


# ==============================================================================
# 1. DRIVABLE FORECOURT APRON (FS_DRIVABLE_ApronConcrete)
# ==============================================================================
def build_apron():
    """
    Tessellated concrete apron filling the mat0-free corridor in the live FSB
    hole between inner lane-A edge and outer main-road sidewalk edge.
    Uses per-s apron bounds (apron_bounds.json) with 0.7m safety inset and
    terrain-conforming height (hgt_at + 0.03), feathered up to adjacent FSB
    road/sidewalk heights so vehicles roll seamlessly on/off.
    """
    with open(BOUNDS_JSON, "r", encoding="utf-8") as f:
        bd = json.load(f)["bounds"]
    # Filter bounds to our apron span s=10.25..40.75
    rows = [b for b in bd if 10.2 <= b["s"] <= 40.8]
    print(f"[aral] apron rows={len(rows)} s={rows[0]['s']}..{rows[-1]['s']}")

    def edge_lo(r):
        s = r["s"]
        d = r["lo"] + 0.06
        while d < r["hi"] - 0.5 and is_mat0(*P(s, d)):
            d += 0.02
        return d

    def edge_hi(r):
        s = r["s"]
        d = r["hi"] - 0.06
        while d > r["lo"] + 0.5 and is_mat0(*P(s, d)):
            d -= 0.02
        return d

    # Build grid: s rows every ~0.5m, 10 columns across d (inner->outer) for smooth crown
    s_vals = [r["s"] for r in rows]
    n_s = len(rows)
    n_d = 8
    grid_y = np.zeros((n_s, n_d), dtype=np.float64)
    grid_sd = []
    for i, r in enumerate(rows):
        s = r["s"]
        lo = edge_lo(r)
        hi = edge_hi(r)
        row_pts = []
        for j in range(n_d):
            f = j / float(n_d - 1)
            d = lo + (hi - lo) * f
            wx, wz = P(s, d)
            # blend between terrain height and adjacent road edge heights for a clean flush ramp
            ht = hgt_y(wx, wz)
            # edge transition weights: 0 at inner edge, 1 at outer edge
            # sample FSB road surface a bit outside each edge (on mat0 / sidewalk)
            wxi, wzi = P(s, edge_lo(r) - 0.22)
            wxo, wzo = P(s, edge_hi(r) + 0.22)
            yi = surf_y(wxi, wzi)
            yo = surf_y(wxo, wzo)
            sy_here = surf_y(wx, wz)
            # target: blend smoothly from inner road height to outer road height across d,
            # and always sit above any raised FSB verge-bank geometry so no green shows.
            w_in = max(0.0, 1.0 - f / 0.14)
            w_out = max(0.0, (f - 0.86) / 0.14)
            y = max(ht + 0.034, sy_here + 0.026)
            if w_in > 0.0:
                y = max(y, yi + 0.010 - 0.014 * (f / 0.14))
            if w_out > 0.0:
                y = max(y, yo + 0.010 - 0.014 * ((1.0 - f) / 0.14))
            # never below terrain + 0.015 (no z-shoot under terrain)
            y = max(y, ht + 0.018)
            grid_y[i, j] = y
            row_pts.append((s, d, y))
        grid_sd.append(row_pts)

    # UV mapping to aral_apron.jpg: u = (s-10.2)/31.2, v = (d - d_min)/(d_max - d_min) approx
    def uv_of(s, d):
        u = (s - 10.2) / 31.2
        # map d range ~8.3m onto v 0..1 relative to nominal inner edge 9.0 -> 0, 18.6 -> 1
        v = (d - 8.6) / 9.0
        return (min(1.0, max(0.0, u)), min(1.0, max(0.0, v)))

    for i in range(n_s - 1):
        for j in range(n_d - 1):
            # corners
            s0, d0, y00 = grid_sd[i][j]
            s1, d1_, y01 = grid_sd[i][j + 1]       # same s, next d
            s2, d2_, y11 = grid_sd[i + 1][j + 1]   # next s, next d
            s3, d3_, y10 = grid_sd[i + 1][j]

            def lp(s, d, y):
                wx, wz = P(s, d)
                return local_xyz(wx, y, wz)

            p00, p01, p11, p10 = lp(s0, d0, y00), lp(s1, d1_, y01), lp(s2, d2_, y11), lp(s3, d3_, y10)
            u00, u01, u11, u10 = uv_of(s0, d0), uv_of(s1, d1_), uv_of(s2, d2_), uv_of(s3, d3_)
            # upward normal (+Z Blender): order (s0,d0)->(s0,d1)->(s1,d1)->(s1,d0) = +d x +s = +up
            APRON.face([APRON.v(p00), APRON.v(p01), APRON.v(p11), APRON.v(p10)],
                       "FS_DRIVABLE_ApronConcrete",
                       [u00, u01, u11, u10], smooth=True)
    print(f"[aral] apron grid {n_s}x{n_d} verts={len(APRON.verts)} faces={len(APRON.faces)}")

    # ---- Shopfront porch paved apron: eliminate green grass moat between the
    # FS_DRIVABLE apron / lane A and the glazed PetitBistro / REWE To Go storefront.
    # Covers s=3.2..31.4 from pavilion front d=2.95 out to the live FSB mat0 edge
    # (safety inset 0.30m, all vertices strictly off GM_ASPHALT). Near the glass we
    # match the interior floor level (hgt+0.05 -> threshold flush), then blend down
    # to hgt+0.032. Uses the clean concrete PBR material (no painted lane lines).
    P_S0, P_S1 = 3.2, 31.4
    n_ps = 64
    n_pd = 14
    p_rows = []
    for i in range(n_ps):
        s = P_S0 + (P_S1 - P_S0) * i / (n_ps - 1)
        b0 = first_mat0_d(s, d_start=3.05)
        # reach all the way to the asphalt kerb edge (5cm clear of GM_ASPHALT) so no
        # green FSB verge sliver remains between the concrete porch and the lane
        d_outer = min(18.0, b0 - 0.05)
        d_outer = max(d_outer, 4.60)
        row_pts = []
        for j in range(n_pd):
            f = j / float(n_pd - 1)
            d = 2.95 + (d_outer - 2.95) * f
            wx, wz = P(s, d)
            ht = hgt_y(wx, wz)
            w_edge = max(0.0, 1.0 - (d - 2.95) / 0.40)
            y = bank_y(s, d, 0.044) + 0.014 * w_edge
            if j == n_pd - 1:
                # outer column meets lane A asphalt edge flush
                wxo, wzo = P(s, b0 + 0.22)
                yo = surf_y(wxo, wzo)
                y = max(y, yo + 0.006)
            y = max(y, ht + 0.024)
            row_pts.append((s, d, y))
        p_rows.append(row_pts)
    for i in range(n_ps - 1):
        for j in range(n_pd - 1):
            a = p_rows[i][j]; e = p_rows[i][j + 1]
            c = p_rows[i + 1][j + 1]; b = p_rows[i + 1][j]
            uvs = [(p[0] * 0.33, p[1] * 0.33) for p in (a, e, c, b)]
            idxs = []
            for (ss, dd, yy) in (a, e, c, b):
                wxp, wzp = P(ss, dd)
                idxs.append(APRON.v(local_xyz(wxp, yy, wzp)))
            APRON.face(idxs, "FS_DRIVABLE_ApronConcrete", uvs, smooth=True)
    print(f"[aral] porch apron s {P_S0}..{P_S1} grid {n_ps}x{n_pd} total APRON verts={len(APRON.verts)}")

    # ---- Outer pocket cap: the round FSB hole pocket on the main-road side just
    # north of the apron rows (s ~40.75..42.12, d ~9.7..19.0) was still bare terrain.
    # Fill it with terrain-conforming flush concrete (all vertices strictly off mat0).
    pc_ss = [40.75, 40.85, 40.95, 41.05, 41.15, 41.25, 41.35, 41.45, 41.55, 41.65, 41.75, 41.85, 41.95, 42.04]
    n_pc_d = 16
    pc_rows = []
    for s in pc_ss:
        # skip the inner band; find first hole run beyond d=9.0
        d = 9.0
        while d < 20.0 and is_mat0(*P(s, d)):
            d += 0.03
        d_lo = d + 0.05
        d = d_lo + 0.05
        while d < 22.0 and not is_mat0(*P(s, d)):
            d += 0.03
        d_hi = d - 0.05
        if d_hi <= d_lo + 0.15:
            d_hi = d_lo + 0.04
        row_pts = []
        for j in range(n_pc_d):
            f = j / float(n_pc_d - 1)
            dd = d_lo + (d_hi - d_lo) * f
            wx, wz = P(s, dd)
            ht = hgt_y(wx, wz)
            y = bank_y(s, dd, 0.048)
            if j == n_pc_d - 1:
                wxo, wzo = P(s, dd + 0.25)
                yo = surf_y(wxo, wzo)
                y = max(y, yo + 0.008)
            if j == 0:
                wxi, wzi = P(s, dd - 0.22)
                yi = surf_y(wxi, wzi)
                y = max(y, yi + 0.012)
            y = max(y, ht + 0.024)
            row_pts.append((s, dd, y))
        pc_rows.append(row_pts)
    for i in range(len(pc_ss) - 1):
        for j in range(n_pc_d - 1):
            a = pc_rows[i][j]; e = pc_rows[i][j + 1]
            c = pc_rows[i + 1][j + 1]; b = pc_rows[i + 1][j]
            uvs = [(p[0] * 0.33, p[1] * 0.33) for p in (a, e, c, b)]
            idxs = []
            for (ss, dd, yy) in (a, e, c, b):
                wxp, wzp = P(ss, dd)
                idxs.append(APRON.v(local_xyz(wxp, yy, wzp)))
            APRON.face(idxs, "FS_DRIVABLE_ApronConcrete", uvs, smooth=True)
    print(f"[aral] outer pocket cap rows={len(pc_ss)} total APRON verts={len(APRON.verts)}")


# ==============================================================================
# 2. SERVICE / CARWASH DRIVABLE PAD (FS_DRIVABLE_WashPadConcrete)
# ==============================================================================
def build_wash_pad():
    """
    Continuous concrete pad under SuperWash hall + bay lanes + vacuum stations:
    s in [33.1, 54.3], d in [-7.6, 3.6] (all 100% FSB hole, 0 mat0).
    Terrain-following grid at +0.025m so it sits flush with the apron.
    """
    s0, s1 = 33.2, 54.2
    d0, d1 = -7.4, 3.5
    ns, nd = 24, 12
    ss = np.linspace(s0, s1, ns)
    dd = np.linspace(d0, d1, nd)
    pts = []
    for s in ss:
        row = []
        for d in dd:
            wx, wz = P(float(s), float(d))
            h = hgt_y(wx, wz) + 0.026
            row.append((float(s), float(d), h))
        pts.append(row)
    for i in range(ns - 1):
        for j in range(nd - 1):
            def lp(s, d, y):
                wx, wz = P(s, d)
                return local_xyz(wx, y, wz)
            a = pts[i][j]; b = pts[i + 1][j]; c = pts[i + 1][j + 1]; e = pts[i][j + 1]
            uv = [(a[0] * 0.25, a[1] * 0.25), (e[0] * 0.25, e[1] * 0.25),
                  (c[0] * 0.25, c[1] * 0.25), (b[0] * 0.25, b[1] * 0.25)]
            WASH_PAD.face([WASH_PAD.v(lp(*a)), WASH_PAD.v(lp(*e)),
                           WASH_PAD.v(lp(*c)), WASH_PAD.v(lp(*b))],
                          "FS_DRIVABLE_WashPadConcrete", uv, smooth=True)
    print(f"[aral] wash pad grid {ns}x{nd} verts={len(WASH_PAD.verts)} faces={len(WASH_PAD.faces)}")

    # ---- Continuous wash-bay / vacuum connector apron: fill the inner FSB hole
    # strip between the driving lane A asphalt edge (d ~5.3..20.8) and the existing
    # wash pad front edge (d=3.5), so cars drive on continuous flush pavement from
    # the forecourt straight into the SuperWash bays and up to the vacuum / air /
    # water stations with ZERO grass moat. Covers s=33.2..52.6 (stops just before
    # the Z4 duplicate EV canopy shell at s>=53.1).
    # All vertices strictly in the FSB hole (never GM_ASPHALT): per-s outer bound is
    # min(first mat0 - 0.30, first sidewalk mat7 - 0.35, pocket tip edge).
    W_S0, W_S1 = 31.4, 52.6
    W_D0 = 3.5
    n_ws = 80
    n_wd = 24
    w_rows = []
    for i in range(n_ws):
        s = W_S0 + (W_S1 - W_S0) * i / (n_ws - 1)
        b0 = first_mat0_d(s, d_start=3.55, d_max=22.0)
        m7 = first_mat7_d(s, d_start=3.55, d_max=21.5)
        if s < 46.12:
            # reach right to the lane A asphalt edge (5cm clear of GM_ASPHALT)
            d_outer = min(18.8, b0 - 0.05)
            if m7 is not None and m7 < b0 - 0.05:
                d_outer = min(d_outer, m7 - 0.06)
            # taper cleanly at the round outer pocket tip (s ~46.05..46.12)
            if s > 45.75:
                d_outer = min(d_outer, 18.5 - (s - 45.75) * 14.0)
        else:
            d_outer = min(20.4, b0 - 0.06)
            if m7 is not None:
                d_outer = min(d_outer, m7 - 0.06)
        if s < 46.12:
            d_outer = max(d_outer, 4.95)
        else:
            d_outer = max(d_outer, 5.0)
        row_pts = []
        for j in range(n_wd):
            f = j / float(n_wd - 1)
            d = W_D0 + (d_outer - W_D0) * f
            wx, wz = P(s, d)
            ht = hgt_y(wx, wz)
            y = bank_y(s, d, 0.046)
            if j == n_wd - 1:
                d_ref = min(22.0, b0 + 0.22)
                wxo, wzo = P(s, d_ref)
                yo = surf_y(wxo, wzo)
                y = max(y, yo + 0.006)
            y = max(y, ht + 0.024)
            row_pts.append((s, d, y))
        w_rows.append(row_pts)
    for i in range(n_ws - 1):
        for j in range(n_wd - 1):
            a = w_rows[i][j]; e = w_rows[i][j + 1]
            c = w_rows[i + 1][j + 1]; b = w_rows[i + 1][j]
            uvs = [(p[0] * 0.33, p[1] * 0.33) for p in (a, e, c, b)]
            idxs = []
            for (ss, dd, yy) in (a, e, c, b):
                wxp, wzp = P(ss, dd)
                idxs.append(WASH_PAD.v(local_xyz(wxp, yy, wzp)))
            WASH_PAD.face(idxs, "FS_DRIVABLE_WashPadConcrete", uvs, smooth=True)
    print(f"[aral] wash connector s {W_S0}..{W_S1} grid {n_ws}x{n_wd} total WASH_PAD verts={len(WASH_PAD.verts)}")


# ==============================================================================
# 3. ARAL CANOPY + PUMP ISLANDS + DISPENSERS + TOTEMS
# ==============================================================================
# North end of the NVV Baunatal bus shelter (measured in shop frame) reaches s=16.85;
# start the canopy at s=18.4 (>= 1.55m clear of shelter roof/bench/plinth);
# west/outer edge trimmed d1=17.0 (clear of the sidewalk streetlight pole at s~5..10,d~17.3).
ISLAND_S = [22.2, 28.9, 35.6]
CANOPY_S0, CANOPY_S1 = 18.4, 39.8
CANOPY_D0, CANOPY_D1 = 10.2, 17.0
ISLAND_D_CENTER = 13.9
ISLAND_D0, ISLAND_D1 = 11.75, 16.05


def build_canopy_and_pumps():
    """All heights below are WORLD Y (sd_vert/sd_box/sd_quad convert to local via ANC_Y)."""
    # Canopy soffit a realistic ~5.0m above apron terrain
    Y_SOFF = hgt_y(*P(23.0, 13.9)) + 4.95     # ~213.64 world
    Y_TOP = Y_SOFF + 0.72                     # roof top
    F_Y0, F_Y1 = Y_SOFF + 0.08, Y_TOP         # blue fascia band

    def ground_w(s, d):
        wx, wz = P(s, d)
        return hgt_y(wx, wz) + 0.035

    cs0, cs1, cd0, cd1 = CANOPY_S0, CANOPY_S1, CANOPY_D0, CANOPY_D1
    nx, ny = 12, 4
    for i in range(nx):
        for j in range(ny):
            sa = cs0 + (cs1 - cs0) * i / nx
            sb = cs0 + (cs1 - cs0) * (i + 1) / nx
            da = cd0 + (cd1 - cd0) * j / ny
            db = cd0 + (cd1 - cd0) * (j + 1) / ny
            # sd_quad default (flip=False) normal is DOWN (-up); flip=True is UP (+up)
            VIS.sd_quad(sa, sb, da, db, lambda s, d: Y_SOFF,
                        "AralCanopySoffit", (i, j, i + 1, j + 1), flip=False)
            VIS.sd_quad(sa, sb, da, db, lambda s, d: Y_TOP,
                        "AralRoofMembrane", (sa / 3.0, da / 3.0, sb / 3.0, db / 3.0), flip=True)

    # ---- Blue fascia band around canopy perimeter ----
    eps = 0.04

    def long_fascia(s0, s1, d, plus_d):
        n_tiles = max(1, round((s1 - s0) / 8.8))
        for k in range(n_tiles):
            a = s0 + (s1 - s0) * k / n_tiles
            bb = s0 + (s1 - s0) * (k + 1) / n_tiles
            # +d face: viewer at +d sees s increasing to the LEFT? In world, looking toward -d (southeast),
            # right-hand is -s. So left->right = s decreasing for +d face.
            if plus_d:
                q = [(bb, d, F_Y0), (a, d, F_Y0), (a, d, F_Y1), (bb, d, F_Y1)]
            else:
                q = [(a, d, F_Y0), (bb, d, F_Y0), (bb, d, F_Y1), (a, d, F_Y1)]
            # normal check: +d face needs normal +nrm_out. In (s,d) plane s x d = ? we rely on
            # explicit winding: (a,d)->(b,d)->... with a<b gives +d normal? Verified earlier
            # our sd_box d1 side uses [b01,b11,t11,t01] = s0->s1 at d1 => outward +d.
            # So for +d face use (a->bb) ascending; for -d face descending (bb->a).
            if not plus_d:
                q = [(bb, d, F_Y0), (a, d, F_Y0), (a, d, F_Y1), (bb, d, F_Y1)]
            else:
                q = [(a, d, F_Y0), (bb, d, F_Y0), (bb, d, F_Y1), (a, d, F_Y1)]
            VIS.face([VIS.sd_vert(*p) for p in q], "AralCanopyFascia",
                     [(0, 0), (1, 0), (1, 1), (0, 1)])

    def end_fascia(s, d0, d1, plus_s):
        if plus_s:
            # +s face needs descending d (e_d x up = -e_s)
            q = [(s, d1, F_Y0), (s, d0, F_Y0), (s, d0, F_Y1), (s, d1, F_Y1)]
        else:
            q = [(s, d0, F_Y0), (s, d1, F_Y0), (s, d1, F_Y1), (s, d0, F_Y1)]
        VIS.face([VIS.sd_vert(*p) for p in q], "AralCanopyFasciaEnd",
                 [(0, 0), (1, 0), (1, 1), (0, 1)])

    long_fascia(cs0, cs1, cd1 + eps, True)
    long_fascia(cs0, cs1, cd0 - eps, False)
    end_fascia(cs1 + eps, cd0, cd1, True)
    end_fascia(cs0 - eps, cd0, cd1, False)
    # soffit rim closure (white lip at fascia bottom)
    VIS.sd_box(cs0, cs1, cd0, cd1, lambda s, d: F_Y0 - 0.06, lambda s, d: F_Y0 + 0.02,
               "AralWhiteMetal", uv_scale=2.0)
    # Roof slab outer trim strip
    VIS.sd_box(cs0 - 0.02, cs1 + 0.02, cd0 - 0.02, cd1 + 0.02,
               lambda s, d: Y_TOP - 0.04, lambda s, d: Y_TOP + 0.02,
               "AralRoofMembrane", uv_scale=2.0, skip_bottom=True, skip_top=False)

    # ---- Pump islands, canopy columns, dispensers ----
    for idx, si in enumerate(ISLAND_S):
        is0, is1 = si - 0.52, si + 0.52
        id0, id1 = ISLAND_D0, ISLAND_D1
        g0 = lambda s, d: ground_w(s, d)
        g1 = lambda s, d: ground_w(s, d) + 0.17
        VIS.sd_box(is0, is1, id0, id1, g0, g1, "AralConcreteIsland", uv_scale=1.2)
        # yellow hazard curb band
        VIS.sd_box(is0 - 0.04, is1 + 0.04, id0 - 0.04, id1 + 0.04,
                   lambda s, d: ground_w(s, d) + 0.015,
                   lambda s, d: ground_w(s, d) + 0.09,
                   "AralYellowCurb", uv_scale=1.0, skip_bottom=True, skip_top=True)
        gy0 = ground_w(si, ISLAND_D_CENTER)
        add_collider_box(is0, is1, id0, id1, gy0, gy0 + 0.24)
        # 2 round steel canopy columns per island
        for dc in (12.35, 15.45):
            wx, wz = P(si, dc)
            gy = hgt_y(wx, wz) + 0.035 + 0.17
            radius = 0.155
            VIS.cyl_y(si, dc, radius, 0.0, 0.0, 14, "AralSteelColumn",
                      y0_fn=lambda s, d: gy, y1_fn=lambda s, d: Y_SOFF + 0.02)
            # blue brand sleeve lower column
            VIS.cyl_y(si, dc, radius + 0.012, 0.0, 0.0, 14, "AralColumnBlue",
                      y0_fn=lambda s, d: gy, y1_fn=lambda s, d: gy + 1.25)
            # dark base collar
            VIS.cyl_y(si, dc, radius + 0.07, 0.0, 0.0, 14, "AralSteelDark",
                      y0_fn=lambda s, d: gy, y1_fn=lambda s, d: gy + 0.22)
            add_collider_box(si - 0.17, si + 0.17, dc - 0.17, dc + 0.17, gy, Y_SOFF)

        # ---- Double-sided fuel dispensers (2 per island) ----
        for pd_off in (-0.88, 0.88):
            pc_d = ISLAND_D_CENTER + pd_off
            ds0, ds1 = si - 0.30, si + 0.30
            dd0, dd1 = pc_d - 0.56, pc_d + 0.56
            y_b = ground_w(si, pc_d) + 0.17
            h_pump = 1.86
            y_t = y_b + h_pump
            VIS.sd_box(ds0, ds1, dd0, dd1,
                       lambda s, d, yb=y_b: yb, lambda s, d, yt=y_t: yt,
                       "AralWhiteMetal", uv_scale=1.6, skip_bottom=True)
            ep = 0.014
            # wide faces +/-s: pump_face texture
            for face_sign, ss in ((-1, ds0 - ep), (1, ds1 + ep)):
                if face_sign < 0:
                    # -s face: ascending d gives -e_s normal
                    q = [(ss, dd0, y_b), (ss, dd1, y_b), (ss, dd1, y_t), (ss, dd0, y_t)]
                else:
                    # +s face: descending d gives +e_s normal
                    q = [(ss, dd1, y_b), (ss, dd0, y_b), (ss, dd0, y_t), (ss, dd1, y_t)]
                VIS.face([VIS.sd_vert(*p) for p in q], "AralPumpFace",
                         [(0, 0), (1, 0), (1, 1), (0, 1)])
            # narrow faces +/-d: pump_side texture
            for face_sign, dd in ((-1, dd0 - ep), (1, dd1 + ep)):
                if face_sign < 0:
                    # -d face: descending s gives -e_d normal
                    q = [(ds1, dd, y_b), (ds0, dd, y_b), (ds0, dd, y_t), (ds1, dd, y_t)]
                else:
                    # +d face: ascending s gives +e_d normal
                    q = [(ds0, dd, y_b), (ds1, dd, y_b), (ds1, dd, y_t), (ds0, dd, y_t)]
                VIS.face([VIS.sd_vert(*p) for p in q], "AralPumpSide",
                         [(0, 0), (1, 0), (1, 1), (0, 1)])
            # blue header crown
            VIS.sd_box(ds0 - 0.05, ds1 + 0.05, dd0 - 0.04, dd1 + 0.04,
                       lambda s, d, yt=y_t: yt, lambda s, d, yt=y_t: yt + 0.16,
                       "AralBluePaint", uv_scale=1.0, skip_bottom=True)
            add_collider_box(ds0, ds1, dd0, dd1, y_b, Y_SOFF - 0.35)

            # curved rubber hoses on both +/-s sides
            for side_sign in (-1, 1):
                sc = si + side_sign * 0.30
                for d_hose in (pc_d - 0.34, pc_d + 0.34):
                    anchor_y = y_b + 1.36
                    hold_y = y_b + 0.82
                    out_d = d_hose + 0.12 * (1 if d_hose > pc_d else -1)
                    pts = [
                        (sc - side_sign * 0.015, d_hose, anchor_y),
                        (sc + side_sign * 0.10, d_hose, anchor_y - 0.06),
                        (sc + side_sign * 0.17, out_d, anchor_y - 0.34),
                        (sc + side_sign * 0.13, out_d + (0.04 if out_d > d_hose else -0.04), hold_y - 0.16),
                        (sc + side_sign * 0.035, d_hose, hold_y),
                    ]
                    VIS.hose_curve(pts, 0.022, 6, "AralHoseRubber", smooth=True)
                    # nozzle boot + bright collar at holster
                    VIS.cyl_y(si + side_sign * (0.30 + 0.06), d_hose, 0.042, 0.0, 0.0, 8,
                              "AralHoseRubber",
                              y0_fn=lambda s, d, hh=hold_y: hh - 0.04,
                              y1_fn=lambda s, d, hh=hold_y: hh + 0.16)
                    VIS.cyl_y(si + side_sign * (0.30 + 0.06), d_hose, 0.054, 0.0, 0.0, 8,
                              "AralSteelBright",
                              y0_fn=lambda s, d, hh=hold_y: hh + 0.16,
                              y1_fn=lambda s, d, hh=hold_y: hh + 0.25)

        # stainless trash bin + paper towel dispenser on island top
        b0 = lambda s, d: ground_w(s, d) + 0.17
        bin_s, bin_d = si + 0.24, id1 - 0.34
        VIS.sd_box(bin_s - 0.17, bin_s + 0.17, bin_d - 0.17, bin_d + 0.17,
                   b0, lambda s, d: ground_w(s, d) + 0.17 + 0.86,
                   "AralSteelBright", uv_scale=1.0, skip_bottom=True)
        VIS.sd_box(bin_s - 0.195, bin_s - 0.17, bin_d - 0.10, bin_d + 0.10,
                   lambda s, d: ground_w(s, d) + 0.17 + 0.62,
                   lambda s, d: ground_w(s, d) + 0.17 + 0.76,
                   "AralDarkPlastic", uv_scale=1.0, skip_bottom=True)
        pt_s, pt_d = si - 0.20, id1 - 0.34
        VIS.sd_box(pt_s - 0.14, pt_s + 0.14, pt_d - 0.11, pt_d + 0.11,
                   lambda s, d: ground_w(s, d) + 0.17 + 1.02,
                   lambda s, d: ground_w(s, d) + 0.17 + 1.44,
                   "AralBluePaint", uv_scale=1.0, skip_bottom=True)
        VIS.sd_box(pt_s - 0.155, pt_s - 0.14, pt_d - 0.08, pt_d + 0.08,
                   lambda s, d: ground_w(s, d) + 0.17 + 1.09,
                   lambda s, d: ground_w(s, d) + 0.17 + 1.17,
                   "AralWhiteMetal", uv_scale=1.0, skip_bottom=True)

        # yellow/blue crash bollards at island ends (2 per end)
        for end_d in (id0 + 0.18, id1 - 0.18):
            for off_s in (-0.42, 0.42):
                bs, bd = si + off_s, end_d
                VIS.cyl_y(bs, bd, 0.088, 0.0, 0.0, 10, "AralYellowCurb",
                          y0_fn=lambda s, d: ground_w(s, d) + 0.02,
                          y1_fn=lambda s, d: ground_w(s, d) + 0.96)
                VIS.cyl_y(bs, bd, 0.092, 0.0, 0.0, 10, "AralBluePaint",
                          y0_fn=lambda s, d: ground_w(s, d) + 0.62,
                          y1_fn=lambda s, d: ground_w(s, d) + 0.78)

    # ---- Price totems (gates) ----
    def build_totem(si, di, height=5.3):
        wx, wz = P(si, di)
        gy = hgt_y(wx, wz) + 0.035
        VIS.sd_box(si - 0.55, si + 0.55, di - 0.32, di + 0.32,
                   lambda s, d, gy=gy: gy - 0.06, lambda s, d, gy=gy: gy + 0.32,
                   "AralConcreteIsland", uv_scale=1.0)
        ts0, ts1, td0, td1 = si - 0.52, si + 0.52, di - 0.20, di + 0.20
        y0v = gy + 0.30
        y1v = gy + 0.30 + height
        VIS.sd_box(ts0, ts1, td0, td1, lambda s, d: y0v, lambda s, d: y1v,
                   "AralBluePaint", uv_scale=2.0, skip_bottom=True)
        ep = 0.016
        # front face -d (towards pocket/shop)
        q = [(ts1, td0 - ep, y0v), (ts0, td0 - ep, y0v), (ts0, td0 - ep, y1v), (ts1, td0 - ep, y1v)]
        VIS.face([VIS.sd_vert(*p) for p in q], "AralTotemFace", [(0, 0), (1, 0), (1, 1), (0, 1)])
        # back face +d (towards FEA road)
        q = [(ts0, td1 + ep, y0v), (ts1, td1 + ep, y0v), (ts1, td1 + ep, y1v), (ts0, td1 + ep, y1v)]
        VIS.face([VIS.sd_vert(*p) for p in q], "AralTotemFace", [(0, 0), (1, 0), (1, 1), (0, 1)])
        add_collider_box(ts0, ts1, td0, td1, gy, y1v)

    # South gate price totem moved north of the old bus-shelter footprint to the clear
    # forecourt entrance island at s=18.0,d=9.75 (well clear of NVV shelter & pump islands).
    build_totem(18.0, 9.75, height=5.0)
    build_totem(38.55, 17.05, height=5.6)
    print("[aral] canopy+pumps built", flush=True)


# ==============================================================================
# 4. GLAZED REWE TO GO / PETITBISTRO SHOPFRONT EXTENSION + INTERIOR
# ==============================================================================
def build_shopfront_interior():
    """
    Glazed wintergarden pavilion in front of the existing Z4 white shop facade:
      s in [3.0, 30.2], d in [0.26, 2.95].
    ALL heights here are WORLD Y (sd_vert converts via ANC_Y).
    Clear glazed curtain wall (alphaMode=BLEND) with real 3D interior visible:
      tiled floor, bright LED ceiling, back-wall zoning (snacks shelves, drinks
      coolers, PetitBistro coffee bar wall, checkout/bakery), 3D counter with
      pastry case + cash register + coffee machine, 3 hanging menu boards, and
      3 freestanding REWE To Go gondola shelving aisles with products.
    """
    S_A, S_B = 3.0, 30.2
    D_A, D_B = 0.26, 2.95

    def floor_y(s, d):
        wx, wz = P(s, d)
        return hgt_y(wx, wz) + 0.05

    fl_max = max(floor_y(S_A, D_A), floor_y(S_A, D_B), floor_y(S_B, D_A), floor_y(S_B, D_B))
    fl_min = min(floor_y(S_A, D_A), floor_y(S_A, D_B), floor_y(S_B, D_A), floor_y(S_B, D_B))
    Y_CEIL = fl_max + 3.55          # ceiling underside (world)
    Y_ROOF = Y_CEIL + 0.62          # roof top (world ~213.3, just below existing blue fascia top)
    Y_GLASS_TOP = Y_CEIL - 0.02
    F_Y0, F_Y1 = fl_max + 3.72, Y_ROOF   # sign fascia band ~212.6..213.3
    print(f"[aral] shop ext floor world [{fl_min:.2f}..{fl_max:.2f}] ceil={Y_CEIL:.2f} roof={Y_ROOF:.2f}", flush=True)

    # ---- Floor slab (tiled interior floor, faces UP => flip=True) ----
    n_fs, n_fd = 12, 3
    for i in range(n_fs):
        for j in range(n_fd):
            sa = S_A + (S_B - S_A) * i / n_fs
            sb = S_A + (S_B - S_A) * (i + 1) / n_fs
            da = D_A + (D_B - D_A) * j / n_fd
            db = D_A + (D_B - D_A) * (j + 1) / n_fd
            VIS.sd_quad(sa, sb, da, db, floor_y, "AralShopFloor",
                        (sa / 2.2, da / 2.2, sb / 2.2, db / 2.2), flip=True)

    # ---- Ceiling slab underside (faces DOWN => flip=False) + roof top (UP => flip=True) ----
    for i in range(5):
        for j in range(2):
            sa = S_A + (S_B - S_A) * i / 5
            sb = S_A + (S_B - S_A) * (i + 1) / 5
            da = D_A + (D_B - D_A) * j / 2
            db = D_A + (D_B - D_A) * (j + 1) / 2
            VIS.sd_quad(sa, sb, da, db, lambda s, d: Y_CEIL, "AralCeilingLED",
                        (i * 1.0, j * 1.0, (i + 1) * 1.0, (j + 1) * 1.0), flip=False)
            VIS.sd_quad(sa, sb, da, db, lambda s, d: Y_ROOF, "AralRoofMembrane",
                        (sa / 3.0, da / 3.0, sb / 3.0, db / 3.0), flip=True)

    # ---- Roof fascia / weather canopy overhang along front (+d) with Aral+REWE+SuperWash sign ----
    # Projecting flat canopy slab from d=D_B-0.05 to ov_d=D_B+0.62 over s [S_A-0.1, S_B+0.1]
    ov_d = D_B + 0.62
    fa0, fa1 = 3.55, 29.65
    # fascia band box (starts at d=D_B-0.04)
    VIS.sd_box(S_A - 0.08, S_B + 0.08, D_B - 0.04, D_B + 0.02,
               lambda s, d: F_Y0, lambda s, d: Y_ROOF, "AralWhiteMetal", uv_scale=2.0)
    # overhang slab: soffit (DOWN) & top (UP) & front edge
    VIS.sd_box(S_A - 0.08, S_B + 0.08, D_B + 0.02, ov_d,
               lambda s, d: F_Y0, lambda s, d: Y_ROOF, "AralWhiteMetal", uv_scale=2.0)
    # White outer face panel of fascia + overhang front lip; then signage panels proud +0.01:
    # Front fascia sign faces +d at d = D_B + 0.035 (on vertical face of fascia band above overhang?):
    # Put sign on the vertical +d face at d = D_B + 0.035 spanning full fascia band height F_Y0..Y_ROOF.
    # But overhang extends to ov_d: the visible front downward fascia edge is at d=ov_d.
    # Design: sign band sits on the front edge strip of overhang (d = ov_d) height (Y_ROOF-0.78 .. Y_ROOF-0.05),
    # plus under-overhang soffit is white. Add blue band along building wall too.
    sy0, sy1 = Y_ROOF - 0.86, Y_ROOF - 0.06
    # Make entire front edge lip from F_Y0..Y_ROOF: fill blue above overhang soffit level
    lip_y0 = F_Y0
    # overhang slab underside already at F_Y0; bump fascia band visible face at d=ov_d+0.01
    VIS.sd_box(S_A - 0.10, S_B + 0.10, ov_d, ov_d + 0.05,
               lambda s, d: lip_y0, lambda s, d: Y_ROOF, "AralBluePaint", uv_scale=2.0, skip_bottom=True)
    # Crisp shopfront sign texture (1536x128) on front face (+d) at d=ov_d+0.062
    ep = ov_d + 0.062
    q = [(fa0, ep, sy0), (fa1, ep, sy0), (fa1, ep, sy1), (fa0, ep, sy1)]
    VIS.face([VIS.sd_vert(*p) for p in q], "AralShopFascia",
             [(0, 0), (1, 0), (1, 1), (0, 1)])
    # Also put matching sign strip on the existing-wall fascia level (d=D_B+0.03, F_Y0..Y_ROOF)
    # skip to avoid duplicate; instead white fascia band on the building side above overhang (already there)
    # Overhang brackets (dark steel) every ~6.5m
    for sbx in (6.5, 13.0, 19.5, 26.0):
        VIS.sd_box(sbx - 0.04, sbx + 0.04, D_B + 0.0, ov_d - 0.06,
                   lambda s, d: F_Y0 - 0.10, lambda s, d: F_Y0 - 0.01,
                   "AralSteelDark", uv_scale=1.0)

    # ---- Structural glazing: vertical mullions, sills, transoms ----
    n_bays = 10
    bay_s = [S_A + (S_B - S_A) * k / n_bays for k in range(n_bays + 1)]
    door_bays = (6, 7)
    for k, sb in enumerate(bay_s):
        is_door = (k in door_bays)
        wpost = 0.10 if not is_door else 0.14
        fl_p = floor_y(sb, D_B - 0.06)
        VIS.sd_box(sb - wpost * 0.5, sb + wpost * 0.5, D_B - 0.13, D_B - 0.02,
                   lambda s, d, fl=fl_p: fl, lambda s, d: Y_CEIL,
                   "AralAluFrame", uv_scale=1.0, skip_bottom=True, skip_top=True)
    for sb in (S_A, S_B):
        fl_c = floor_y(sb, D_B)
        VIS.sd_box(sb - 0.07, sb + 0.07, D_A - 0.02, D_A + 0.12,
                   lambda s, d, fl=fl_c: fl, lambda s, d: Y_CEIL,
                   "AralAluFrame", uv_scale=1.0, skip_bottom=True)
        VIS.sd_box(sb - 0.07, sb + 0.07, D_B - 0.13, D_B + 0.02,
                   lambda s, d, fl=fl_c: fl, lambda s, d: Y_CEIL,
                   "AralAluFrame", uv_scale=1.0, skip_bottom=True)

    for k in range(n_bays):
        sa, sb = bay_s[k], bay_s[k + 1]
        is_door = (k in door_bays)
        if not is_door:
            # low plinth wall 0..0.42m
            VIS.sd_box(sa, sb, D_B - 0.11, D_B - 0.015,
                       lambda s, d: floor_y(s, d),
                       lambda s, d: floor_y(s, d) + 0.42,
                       "AralWhiteMetal", uv_scale=1.5, skip_bottom=True)
            VIS.sd_box(sa, sb, D_B - 0.13, D_B + 0.005,
                       lambda s, d: floor_y(s, d) + 0.40,
                       lambda s, d: floor_y(s, d) + 0.46,
                       "AralAluFrame", uv_scale=1.0, skip_bottom=True)
        else:
            # entrance threshold mat + automatic sliding-door operator header
            VIS.sd_box(sa + 0.05, sb - 0.05, D_B - 0.38, D_B + 0.04,
                       lambda s, d: floor_y(s, d) + 0.004,
                       lambda s, d: floor_y(s, d) + 0.028,
                       "AralDarkPlastic", uv_scale=1.0, skip_bottom=True)
            VIS.sd_box(sa, sb, D_B - 0.15, D_B - 0.01,
                       lambda s, d: floor_y(s, d) + 2.38,
                       lambda s, d: floor_y(s, d) + 2.66,
                       "AralAluFrame", uv_scale=1.2, skip_bottom=True)
        # top transom 3.30..Y_CEIL
        VIS.sd_box(sa, sb, D_B - 0.12, D_B - 0.02,
                   lambda s, d: Y_CEIL - 0.25, lambda s, d: Y_CEIL,
                   "AralAluFrame", uv_scale=1.0, skip_bottom=True, skip_top=True)

    # ---- Clear BLEND glass panes (front curtain wall) ----
    GLASS_D = D_B - 0.065
    for k in range(n_bays):
        sa, sb = bay_s[k] + 0.05, bay_s[k + 1] - 0.05
        is_door = (k in door_bays)
        fl_mid = floor_y(0.5 * (sa + sb), GLASS_D)
        y_lo = (fl_mid + 0.44) if not is_door else (fl_mid + 2.70)
        y_hi = Y_CEIL - 0.25
        if y_hi - y_lo < 0.15:
            continue
        q = [(sa, GLASS_D, y_lo), (sb, GLASS_D, y_lo), (sb, GLASS_D, y_hi), (sa, GLASS_D, y_hi)]
        uvs = [(0, 0), ((sb - sa) / 1.5, 0), ((sb - sa) / 1.5, (y_hi - y_lo) / 1.5), (0, (y_hi - y_lo) / 1.5)]
        VIS.face([VIS.sd_vert(*p) for p in q], "AralGlassClear", uvs)
    # End glazing (s=S_A faces -s, s=S_B faces +s), above knee wall
    for sb, flip in ((S_A, False), (S_B, True)):
        fl_e = floor_y(sb, 0.5 * (D_A + D_B))
        q = [(sb, D_A + 0.10, fl_e + 0.44), (sb, D_B - 0.07, fl_e + 0.44),
             (sb, D_B - 0.07, Y_CEIL - 0.25), (sb, D_A + 0.10, Y_CEIL - 0.25)]
        if flip:
            q = [q[1], q[0], q[3], q[2]]
        VIS.face([VIS.sd_vert(*p) for p in q], "AralGlassClear",
                 [(0, 0), (1.8, 0), (1.8, 2.0), (0, 2.0)])
        # end knee walls
        VIS.sd_box(sb - 0.055, sb + 0.055, D_A + 0.08, D_B - 0.08,
                   lambda s, d: floor_y(s, d), lambda s, d: floor_y(s, d) + 0.42,
                   "AralWhiteMetal", uv_scale=1.5, skip_bottom=True)
        # solid end wall above 3.30? leave glazed to ceiling (transom covers).

    # ---- Interior back-wall backdrop panels at d = D_BACK facing +d (ascending s => +d normal) ----
    D_BACK = D_A + 0.14
    y_back_bot = fl_min - 0.35
    y_back_top = Y_CEIL - 0.22
    zones = [
        (3.35, 10.3, "AralShelvesBack", "AralShelves", 1),
        (10.5, 17.8, "AralCoolersBack", "AralCoolers", 2),
        (18.0, 24.2, "AralPetitBack", "AralPetitWall", 1),
        (24.4, 29.85, "AralCheckoutBack", "AralCheckoutWall", 1),
    ]
    for sa, sb, back_mat, tex_mat, reps in zones:
        q = [(sa, D_BACK, y_back_bot), (sb, D_BACK, y_back_bot),
             (sb, D_BACK, y_back_top), (sa, D_BACK, y_back_top)]
        VIS.face([VIS.sd_vert(*p) for p in q], back_mat, [(0, 0), (reps, 0), (reps, 1), (0, 1)])
        q2 = [(sa, D_BACK + 0.014, y_back_bot), (sb, D_BACK + 0.014, y_back_bot),
              (sb, D_BACK + 0.014, y_back_top), (sa, D_BACK + 0.014, y_back_top)]
        VIS.face([VIS.sd_vert(*p) for p in q2], tex_mat, [(0, 0), (1, 0), (1, 1), (0, 1)])
    # white header band above back panels
    q = [(3.25, D_BACK + 0.02, Y_CEIL - 0.24), (29.98, D_BACK + 0.02, Y_CEIL - 0.24),
         (29.98, D_BACK + 0.02, Y_CEIL), (3.25, D_BACK + 0.02, Y_CEIL)]
    VIS.face([VIS.sd_vert(*p) for p in q], "AralWhiteMetal", [(0, 0), (8, 0), (8, 0.8), (0, 0.8)])
    # Interior end return walls (visible side walls inside glass) from D_A..D_BACK+0.5
    # s=S_A+0.10 faces +s (into shop); s=S_B-0.10 faces -s
    # +s face needs descending d; -s face needs ascending d
    q = [(S_A + 0.11, D_BACK + 0.6, y_back_bot), (S_A + 0.11, D_A, y_back_bot),
         (S_A + 0.11, D_A, Y_CEIL), (S_A + 0.11, D_BACK + 0.6, Y_CEIL)]
    VIS.face([VIS.sd_vert(*p) for p in q], "AralShopWall", [(0, 0), (1.2, 0), (1.2, 2.0), (0, 2.0)])
    q = [(S_B - 0.11, D_A, y_back_bot), (S_B - 0.11, D_BACK + 0.6, y_back_bot),
         (S_B - 0.11, D_BACK + 0.6, Y_CEIL), (S_B - 0.11, D_A, Y_CEIL)]
    VIS.face([VIS.sd_vert(*p) for p in q], "AralShopWall", [(0, 0), (1.2, 0), (1.2, 2.0), (0, 2.0)])

    # ---- Interior fixtures (world Y heights) ----
    # (A) Checkout counter + PetitBistro coffee bar: s 18.6..23.4, d 1.05..1.82
    cs0, cs1 = 18.6, 23.4
    c_d0, c_d1 = 1.05, 1.82
    cf = floor_y(21.0, 1.4)
    VIS.sd_box(cs0, cs1, c_d0, c_d1,
               lambda s, d: floor_y(s, d), lambda s, d: floor_y(s, d) + 1.05,
               "AralCounterWood", uv_scale=1.4, skip_bottom=True)
    VIS.sd_box(cs0 - 0.04, cs1 + 0.04, c_d0 - 0.03, c_d1 + 0.07,
               lambda s, d: floor_y(s, d) + 1.05, lambda s, d: floor_y(s, d) + 1.13,
               "AralCounterTop", uv_scale=1.2, skip_bottom=True)
    # counter front graphic (+d face at d=c_d1+0.078)
    cy0, cy1 = cf + 0.10, cf + 0.98
    q = [(cs0 + 0.05, c_d1 + 0.078, cy0), (cs1 - 0.05, c_d1 + 0.078, cy0),
         (cs1 - 0.05, c_d1 + 0.078, cy1), (cs0 + 0.05, c_d1 + 0.078, cy1)]
    VIS.face([VIS.sd_vert(*p) for p in q], "AralCounterFront", [(0, 0), (2, 0), (2, 1), (0, 1)])
    # top of counter items
    ct_y = cf + 1.13
    VIS.sd_box(21.7, 22.15, 1.25, 1.62, ct_y, ct_y + 0.07, "AralDarkPlastic", uv_scale=1.0, skip_bottom=True)
    VIS.sd_box(21.82, 22.05, 1.44, 1.48, ct_y + 0.07, ct_y + 0.46, "AralDarkPlastic", uv_scale=1.0)
    VIS.sd_box(21.74, 22.13, 1.50, 1.54, ct_y + 0.32, ct_y + 0.58, "AralDarkPlastic", uv_scale=1.0)
    # pastry display case: s 19.05..20.65
    case_s0, case_s1 = 19.05, 20.65
    VIS.sd_box(case_s0, case_s1, 1.22, 1.72, ct_y, ct_y + 0.20, "AralCounterTop", uv_scale=1.0)
    VIS.sd_box(case_s0 + 0.04, case_s1 - 0.04, 1.24, 1.70, ct_y + 0.20, ct_y + 0.48,
               "AralGlassClear", uv_scale=1.0, skip_top=True)
    for k in range(5):
        px = case_s0 + 0.18 + k * 0.29
        VIS.sd_box(px, px + 0.20, 1.38, 1.56, ct_y + 0.21, ct_y + 0.35,
                   "AralPastryGold" if k % 2 == 0 else "AralPastryCream", uv_scale=0.8, skip_bottom=True)
    # coffee machine + espresso cups
    VIS.sd_box(22.26, 22.86, 1.16, 1.58, ct_y, ct_y + 0.52, "AralSteelBright", uv_scale=1.0, skip_bottom=True)
    VIS.sd_box(22.36, 22.50, 1.58, 1.61, ct_y + 0.16, ct_y + 0.34, "AralDarkPlastic", uv_scale=1.0)
    # warm light bar over bar top
    VIS.sd_box(18.75, 23.25, 1.70, 1.77, cf + 2.42, cf + 2.52, "AralWarmLightBar", uv_scale=1.0)
    # hanging double-sided menu boards over bar (s 19.3..22.7, d=1.40)
    mb_s0, mb_s1 = 19.3, 22.7
    mb_y0, mb_y1 = cf + 2.16, cf + 2.74
    mb_d = 1.40
    for dd, flip in ((mb_d - 0.02, True), (mb_d + 0.02, False)):
        if not flip:
            q = [(mb_s0, dd, mb_y0), (mb_s1, dd, mb_y0), (mb_s1, dd, mb_y1), (mb_s0, dd, mb_y1)]
        else:
            q = [(mb_s1, dd, mb_y0), (mb_s0, dd, mb_y0), (mb_s0, dd, mb_y1), (mb_s1, dd, mb_y1)]
        VIS.face([VIS.sd_vert(*p) for p in q], "AralMenuBoard", [(0, 0), (1, 0), (1, 1), (0, 1)])
    for hsx in (mb_s0 + 0.3, mb_s1 - 0.3):
        VIS.cyl_y(hsx, mb_d, 0.012, 0.0, 0.0, 6, "AralSteelDark",
                  y0_fn=lambda s, d: mb_y1, y1_fn=lambda s, d: Y_CEIL)

    # (B) Freestanding gondola shelving aisles (3 units)
    for g_s0, g_s1, g_d0, g_d1 in [
        (5.2, 8.8, 1.28, 1.72),
        (10.5, 14.1, 1.28, 1.72),
        (24.6, 28.0, 1.28, 1.68),
    ]:
        gm = floor_y(0.5 * (g_s0 + g_s1), 1.5)
        VIS.sd_box(g_s0, g_s1, g_d0 + 0.16, g_d1 - 0.16,
                   lambda s, d, gm=gm: gm + 0.12, lambda s, d, gm=gm: gm + 1.72,
                   "AralWhiteMetal", uv_scale=1.4, skip_bottom=True)
        VIS.sd_box(g_s0, g_s1, g_d0 + 0.07, g_d1 - 0.07,
                   lambda s, d, gm=gm: gm, lambda s, d, gm=gm: gm + 0.14,
                   "AralDarkPlastic", uv_scale=1.0, skip_bottom=True)
        # header top band with REWE To Go texture (both +d and -d via overlay panels)
        VIS.sd_box(g_s0, g_s1, g_d0 + 0.08, g_d1 - 0.08,
                   lambda s, d, gm=gm: gm + 1.72, lambda s, d, gm=gm: gm + 2.06,
                   "AralWhiteMetal", uv_scale=1.0, skip_bottom=True)
        epg = 0.012
        # +d header face
        q = [(g_s0, g_d1 - 0.08 + epg, gm + 1.72), (g_s1, g_d1 - 0.08 + epg, gm + 1.72),
             (g_s1, g_d1 - 0.08 + epg, gm + 2.06), (g_s0, g_d1 - 0.08 + epg, gm + 2.06)]
        VIS.face([VIS.sd_vert(*p) for p in q], "AralGondolaHeader", [(0, 0), (1, 0), (1, 1), (0, 1)])
        q = [(g_s1, g_d0 + 0.08 - epg, gm + 1.72), (g_s0, g_d0 + 0.08 - epg, gm + 1.72),
             (g_s0, g_d0 + 0.08 - epg, gm + 2.06), (g_s1, g_d0 + 0.08 - epg, gm + 2.06)]
        VIS.face([VIS.sd_vert(*p) for p in q], "AralGondolaHeader", [(0, 0), (1, 0), (1, 1), (0, 1)])
        # product shelf fronts both sides (colorful product rows facing outwards)
        for dd, sgn in ((g_d0 + 0.05, -1), (g_d1 - 0.05, 1)):
            for row in range(3):
                sy = gm + 0.22 + row * 0.48
                # shelf board spanning outward from center body
                if sgn > 0:
                    VIS.sd_box(g_s0 - 0.04, g_s1 + 0.04, d_body_p := dd, dd + 0.30,
                               sy - 0.035, sy, "AralWhiteMetal", uv_scale=1.0, skip_bottom=True)
                else:
                    VIS.sd_box(g_s0 - 0.04, g_s1 + 0.04, dd - 0.30, dd,
                               sy - 0.035, sy, "AralWhiteMetal", uv_scale=1.0, skip_bottom=True)
                # product panel at front edge of shelf (slightly proud)
                if sgn > 0:
                    pd = dd + 0.31
                    pt = (g_s0, g_s1, sy, sy + 0.36, pd)
                    q = [(pt[0], pd, sy), (pt[1], pd, sy), (pt[1], pd, sy + 0.36), (pt[0], pd, sy + 0.36)]
                else:
                    pd = dd - 0.31
                    q = [(g_s1, pd, sy), (g_s0, pd, sy), (g_s0, pd, sy + 0.36), (g_s1, pd, sy + 0.36)]
                VIS.face([VIS.sd_vert(*p) for p in q], "AralGondolaShelf",
                         [(0, 0), (1, 0), (1, 1), (0, 1)])

    # (C) Back-wall base units + cooler door frames
    for sa, sb in [(10.6, 17.8), (3.4, 10.3), (24.4, 29.85)]:
        VIS.sd_box(sa, sb, D_BACK + 0.02, D_BACK + 0.36,
                   lambda s, d: floor_y(s, d) + 0.02, lambda s, d: floor_y(s, d) + 0.46,
                   "AralWhiteMetal", uv_scale=1.5, skip_bottom=True)
    for k in range(6):
        sx = 10.5 + (17.8 - 10.5) * k / 5.0
        VIS.sd_box(sx - 0.035, sx + 0.035, D_BACK + 0.018, D_BACK + 0.12,
                   lambda s, d: floor_y(s, d) + 0.46, lambda s, d: Y_CEIL - 0.30,
                   "AralAluFrame", uv_scale=1.0)
    # top light valence above back wall
    VIS.sd_box(3.35, 29.85, D_BACK + 0.02, D_BACK + 0.38,
               lambda s, d: Y_CEIL - 0.32, lambda s, d: Y_CEIL - 0.06,
               "AralWhiteMetal", uv_scale=1.5)

    # (D) 3D ceiling light strips floating below bright ceiling
    for lx in np.linspace(4.6, 28.6, 7):
        VIS.sd_box(lx - 0.11, lx + 0.11, D_A + 0.55, D_B - 0.55,
                   lambda s, d: Y_CEIL - 0.10, lambda s, d: Y_CEIL - 0.02,
                   "AralWarmLightBar", uv_scale=1.0)

    # (E) Colliders (world Y): front glass line with doorway gap s 19.3..24.8, end walls, counter, gondolas
    door_s0, door_s1 = bay_s[6], bay_s[8]
    yb_col = fl_min - 0.3
    add_collider_box(S_A - 0.08, door_s0, D_B - 0.16, D_B + 0.04, yb_col, Y_ROOF)
    add_collider_box(door_s1, S_B + 0.08, D_B - 0.16, D_B + 0.04, yb_col, Y_ROOF)
    add_collider_box(S_A - 0.12, S_A + 0.12, D_A, D_B, yb_col, Y_ROOF)
    add_collider_box(S_B - 0.12, S_B + 0.12, D_A, D_B, yb_col, Y_ROOF)
    add_collider_box(cs0, cs1, c_d0, c_d1, yb_col, cf + 1.36)
    for g_s0, g_s1, g_d0, g_d1 in [(5.2, 8.8, 1.28, 1.72), (10.5, 14.1, 1.28, 1.72), (24.6, 28.0, 1.28, 1.68)]:
        add_collider_box(g_s0, g_s1, g_d0, g_d1, yb_col, floor_y(g_s0, g_d0) + 2.12)
    print("[aral] shopfront interior built", flush=True)


# ==============================================================================
# 5. ARAL SUPERWASH CAR-WASH HALL (open drive-through bays) + VACUUMS + AIR
# ==============================================================================
def build_carwash_and_service():
    """
    SuperWash hall: s in [43.4, 52.8], d in [-6.5, 2.9] (100% FSB hole).
    Two open drive-through wash bays with:
      - big bay portals facing +d (main road side) at s 44.05..47.05 & 48.25..51.15
      - matching open exit portals on north wall (+s) at d -5.6..-2.6 & -1.4..1.6
      - rolled-up glazed shutter drums, anthracite/aluminium walls & roof fascia
      - interior wet concrete floor, yellow steel guide rails, overhead spray gantries
      - blue rotating bristle brushes (2 vertical + 1 overhead roller per bay)
      - back-wall wash-program graphic, machinery cabinets, ceiling LED strips
    Plus outdoor payment terminal kiosk, 2 vacuum stations (Staubsauger) and an
    air/water service tower (Luft/Wasser) with hose loops and crisp signage.
    ALL heights are WORLD Y.
    """
    HS0, HS1 = 43.4, 52.8
    HD0, HD1 = -6.5, 2.9
    WT = 0.22

    def cw_ground(s, d):
        wx, wz = P(s, d)
        return hgt_y(wx, wz) + 0.055

    # Uniform floor reference (local variation ~0.1m only; slightly sink into terrain at high end)
    fl_vals = [cw_ground(HS0, HD0), cw_ground(HS0, HD1), cw_ground(HS1, HD0), cw_ground(HS1, HD1),
               cw_ground(0.5 * (HS0 + HS1), 0.5 * (HD0 + HD1))]
    YF = max(fl_vals) + 0.01      # world floor level, above terrain everywhere on hull
    YE = YF + 3.68                # eave height (world)
    YR = YE + 0.46                # roof top (world)
    print(f"[aral] carwash world YF={YF:.2f} YE={YE:.2f} YR={YR:.2f}", flush=True)

    def wall_box(s0, s1, d0, d1, y0, y1, mat="AralCarwashWall", uv_scale=2.0, skip_bottom=True):
        VIS.sd_box(s0, s1, d0, d1, lambda s, d: y0, lambda s, d: y1, mat,
                   uv_scale=uv_scale, skip_bottom=skip_bottom)

    # ---- Wet concrete bay floor slab (faces UP => flip=True) ----
    for i in range(4):
        for j in range(4):
            sa = HS0 + (HS1 - HS0) * i / 4
            sb = HS0 + (HS1 - HS0) * (i + 1) / 4
            da = HD0 + (HD1 - HD0) * j / 4
            db = HD0 + (HD1 - HD0) * (j + 1) / 4
            VIS.sd_quad(sa, sb, da, db, lambda s, d: YF + 0.004, "AralCarwashFloor",
                        (i * 0.5, j * 0.5, (i + 1) * 0.5, (j + 1) * 0.5), flip=True)

    # ---- Walls (drive-through axis along d: enter at +d front, exit at -d back) ----
    # Back wall d=HD0..HD0+WT: SOLID closed rear hall wall (authentic German drive-in /
    # back-out Portalwaschanlage; no rear exit portal into the neighboring house!).
    wall_box(HS0, HS1, HD0, HD0 + WT, YF, YE)
    # South wall (s=HS0..HS0+WT) solid
    wall_box(HS0, HS0 + WT, HD0, HD1, YF, YE)
    # North wall (s=HS1-WT..HS1) solid
    wall_box(HS1 - WT, HS1, HD0, HD1, YF, YE)
    # Front wall (d=HD1-WT..HD1) with two bay entry portals along s
    for sp0, sp1 in [(HS0 + WT, 44.05), (47.05, 48.25), (51.15, HS1)]:
        wall_box(sp0, sp1, HD1 - WT, HD1, YF, YE)
    wall_box(44.05, 51.15, HD1 - WT, HD1, YE - 0.88, YE, skip_bottom=True)

    # ---- Bay portals: rolled-up glazed shutter drums & partial glass curtain ----
    for b_s0, b_s1 in [(44.05, 47.05), (48.25, 51.15)]:
        VIS.sd_box(b_s0, b_s1, HD1 - 0.20, HD1 + 0.06,
                   lambda s, d: YE - 0.24, lambda s, d: YE - 0.02,
                   "AralAluFrame", uv_scale=1.5, skip_bottom=True)
        # partial rolled-down translucent glass curtain at top 0.36m (faces +d)
        q = [(b_s0 + 0.04, HD1 - 0.06, YE - 0.62), (b_s1 - 0.04, HD1 - 0.06, YE - 0.62),
             (b_s1 - 0.04, HD1 - 0.06, YE - 0.24), (b_s0 + 0.04, HD1 - 0.06, YE - 0.24)]
        VIS.face([VIS.sd_vert(*p) for p in q], "AralWashGlassClear",
                 [(0, 0), (2, 0), (2, 0.4), (0, 0.4)])
        # teal jamb accent strips beside portals
        for sx in (b_s0 - 0.02, b_s1 + 0.02):
            VIS.sd_box(sx - 0.06, sx + 0.06, HD1 - WT - 0.03, HD1 + 0.035,
                       lambda s, d: YF, lambda s, d: YE - 0.88,
                       "AralTealPaint", uv_scale=1.0, skip_bottom=True)
    # ---- Interior rear-wall Portalwaschanlage tiled graphic (faces +d toward entering cars) ----
    D_BW = HD0 + WT + 0.016
    q = [(HS0 + 0.22, D_BW, YF + 0.16), (HS1 - 0.22, D_BW, YF + 0.16),
         (HS1 - 0.22, D_BW, YE - 0.22), (HS0 + 0.22, D_BW, YE - 0.22)]
    VIS.face([VIS.sd_vert(*p) for p in q], "AralCarwashBackWall",
             [(0, 0), (1, 0), (1, 1), (0, 1)])

    # ---- Red floor STOPP stop bars near the rear wall in both wash bays ----
    for b_s0, b_s1 in [(44.05, 47.05), (48.25, 51.15)]:
        q = [(b_s0 + 0.20, HD0 + WT + 0.72, YF + 0.022), (b_s1 - 0.20, HD0 + WT + 0.72, YF + 0.022),
             (b_s1 - 0.20, HD0 + WT + 1.34, YF + 0.022), (b_s0 + 0.20, HD0 + WT + 1.34, YF + 0.022)]
        # +up normal => order (s0,d0)->(s0,d1)->(s1,d1)->(s1,d0); viewer at +d sees right=+s,
        # so text reads left->right with u along +s and top-of-glyph toward low d.
        VIS.face([VIS.sd_vert(*p) for p in q], "AralStoppBar",
                 [(0, 1), (0, 0), (1, 0), (1, 1)])

    # ---- Roof slab (underside ceiling down, top membrane up) + dark fascia ----
    for i in range(4):
        for j in range(4):
            sa = HS0 + (HS1 - HS0) * i / 4
            sb = HS0 + (HS1 - HS0) * (i + 1) / 4
            da = HD0 + (HD1 - HD0) * j / 4
            db = HD0 + (HD1 - HD0) * (j + 1) / 4
            VIS.sd_quad(sa, sb, da, db, lambda s, d: YR, "AralRoofMembrane",
                        (sa / 3.0, da / 3.0, sb / 3.0, db / 3.0), flip=True)
            VIS.sd_quad(sa, sb, da, db, lambda s, d: YE - 0.06, "AralWhiteMetal",
                        (sa / 3.0, da / 3.0, sb / 3.0, db / 3.0), flip=False)
    fr = 0.07
    VIS.sd_box(HS0 - fr, HS1 + fr, HD0 - fr, HD1 + fr,
               lambda s, d: YE - 0.08, lambda s, d: YR + 0.02,
               "AralCarwashFasciaDark", uv_scale=2.0, skip_bottom=True)

    # ---- Front fascia sign (Aral SuperWash) facing +d on roof front edge ----
    sy0, sy1 = YE - 0.40, YR + 0.03
    ep_f = HD1 + fr + 0.012
    q = [(HS0 + 0.25, ep_f, sy0), (HS1 - 0.25, ep_f, sy0),
         (HS1 - 0.25, ep_f, sy1), (HS0 + 0.25, ep_f, sy1)]
    VIS.face([VIS.sd_vert(*p) for p in q], "AralCarwashFasciaSign",
             [(0, 0), (1, 0), (1, 1), (0, 1)])

    # ---- Large wall sign on south wall (-s face at s=HS0-0.025, visible from forecourt) ----
    # -s face: viewed from -s (south), right is +d? e_s×up=e_d -> looking against -s normal, +d is to the left? We'll place u accordingly: normal -e_s so (p1-p0)=+e_d gives e_d×up=-e_s ✓ and u ascending along +d.
    q = [(HS0 - 0.025, HD0 + 0.45, YF + 0.35), (HS0 - 0.025, HD1 - 0.45, YF + 0.35),
         (HS0 - 0.025, HD1 - 0.45, YE - 0.85), (HS0 - 0.025, HD0 + 0.45, YE - 0.85)]
    # Wait: check order: (p1-p0)=+e_d, (p3-p0)=+up => e_d×up = -e_s ✓ faces -s.
    VIS.face([VIS.sd_vert(*p) for p in q], "AralCarwashWallSign",
             [(0, 0), (1, 0), (1, 1), (0, 1)])
    # (Upright text: u along +d from HD0 to HD1; texture aspect 768x384=2:1 but panel is ~9.4 x 2.8 -> fine)

    # ---- Interior side-wall wash-program graphic on north wall interior face (facing -s) ----
    S_IN_NORTH = HS1 - WT - 0.016
    q = [(S_IN_NORTH, HD0 + 0.25, YF + 0.18), (S_IN_NORTH, HD1 - 0.25, YF + 0.18),
         (S_IN_NORTH, HD1 - 0.25, YE - 0.25), (S_IN_NORTH, HD0 + 0.25, YE - 0.25)]
    VIS.face([VIS.sd_vert(*p) for p in q], "AralCarwashWallGraphic",
             [(0, 0), (1, 0), (1, 1), (0, 1)])

    # ---- Interior wash machinery per bay ----
    for bay_i, (b_s0, b_s1) in enumerate([(44.05, 47.05), (48.25, 51.15)]):
        bc_s = 0.5 * (b_s0 + b_s1)
        # yellow steel guide rails on floor
        for rail_s in (bc_s - 1.05, bc_s + 1.05):
            VIS.sd_box(rail_s - 0.06, rail_s + 0.06, HD0 + 0.9, HD1 - 0.25,
                       lambda s, d: YF + 0.004, lambda s, d: YF + 0.15,
                       "AralYellowCurb", uv_scale=1.0, skip_bottom=True)
            for fd in (HD0 + 1.4, HD0 + 4.2, HD0 + 7.0):
                VIS.sd_box(rail_s - 0.11, rail_s + 0.11, fd - 0.12, fd + 0.12,
                           lambda s, d: YF + 0.004, lambda s, d: YF + 0.18,
                           "AralSteelDark", uv_scale=1.0, skip_bottom=True)
        # overhead spray gantries at 3 stations
        for g_d in (HD0 + 1.7, HD0 + 4.4, HD0 + 6.9):
            for ps in (bc_s - 1.16, bc_s + 1.16):
                VIS.sd_box(ps - 0.08, ps + 0.08, g_d - 0.08, g_d + 0.08,
                           lambda s, d: YF + 0.10, lambda s, d: YF + 2.96,
                           "AralTealPaint", uv_scale=1.0, skip_bottom=True)
            VIS.sd_box(bc_s - 1.24, bc_s + 1.24, g_d - 0.10, g_d + 0.10,
                       lambda s, d: YF + 2.82, lambda s, d: YF + 3.05,
                       "AralSteelBright", uv_scale=1.4, skip_bottom=True)
            for bs in (bc_s - 0.70, bc_s + 0.70):
                VIS.cyl_y(bs, g_d, 0.028, 0.0, 0.0, 6, "AralSteelBright",
                          y0_fn=lambda s, d: YF + 2.12, y1_fn=lambda s, d: YF + 2.86)
                for ny in (2.22, 2.46, 2.68):
                    VIS.sd_box(bs - 0.13, bs + 0.13, g_d - 0.022, g_d + 0.022,
                               lambda s, d, ny=ny: YF + ny, lambda s, d, ny=ny: YF + ny + 0.055,
                               "AralSprayNozzle", uv_scale=1.0, skip_bottom=True)
            # spray mist fans (BLEND) under beam — plane oriented across s (facing +/-d), doubleSided
            for offs in (-0.42, 0.42):
                p_top = (bc_s + offs, g_d, YF + 2.80)
                p_l = (bc_s + offs - 0.40, g_d, YF + 1.72)
                p_r = (bc_s + offs + 0.40, g_d, YF + 1.72)
                VIS.face([VIS.sd_vert(*p) for p in (p_top, p_l, p_r)],
                         "AralSprayMist", [(0.5, 1.0), (0.0, 0.0), (1.0, 0.0)])

        # rotating blue bristle brushes: at stations d=HD0+2.55 & HD0+5.35
        for g_d, has_roll in ((HD0 + 2.55, False), (HD0 + 5.35, True)):
            for bs in (bc_s - 0.82, bc_s + 0.82):
                VIS.cyl_y(bs, g_d, 0.09, 0.0, 0.0, 8, "AralSteelBright",
                          y0_fn=lambda s, d: YF + 0.25, y1_fn=lambda s, d: YF + 2.48)
                VIS.cyl_y(bs, g_d, 0.37, 0.0, 0.0, 12, "AralBrushBlue",
                          y0_fn=lambda s, d: YF + 0.32, y1_fn=lambda s, d: YF + 2.36)
                VIS.cyl_y(bs, g_d, 0.20, 0.0, 0.0, 10, "AralBrushHub",
                          y0_fn=lambda s, d: YF + 2.36, y1_fn=lambda s, d: YF + 2.60)
                # 4 radial bristle fins
                for fin_k in range(4):
                    ang = fin_k * math.pi / 4.0 + (0.4 if bs > bc_s else 0.0)
                    ds_fin = math.cos(ang) * 0.42
                    dd_fin = math.sin(ang) * 0.42
                    VIS.sd_box(bs + ds_fin - 0.035, bs + ds_fin + 0.035,
                               g_d + dd_fin - 0.035, g_d + dd_fin + 0.035,
                               lambda s, d: YF + 0.36, lambda s, d: YF + 2.32,
                               "AralBrushBristle", uv_scale=1.0, skip_bottom=True, skip_top=True)
            if has_roll:
                # overhead horizontal foam brush roller (axis along s)
                for k in range(10):
                    s_a = bc_s - 0.86 + k * 0.172
                    s_b = s_a + 0.15
                    VIS.sd_box(s_a, s_b, g_d - 0.23, g_d + 0.23,
                               lambda s, d: YF + 2.24, lambda s, d: YF + 2.67,
                               "AralBrushBlue" if k % 2 == 0 else "AralBrushBristle", uv_scale=1.0,
                               skip_bottom=True, skip_top=True)
                for ps in (bc_s - 1.16, bc_s + 1.16):
                    VIS.sd_box(ps - 0.06, ps + 0.06, g_d - 0.06, g_d + 0.06,
                               lambda s, d: YF + 2.2, lambda s, d: YF + 2.92,
                               "AralSteelDark", uv_scale=1.0)
        # soap/water control cabinets on south interior wall (s=HS0+WT..+0.42) inside each bay
        for mc_d in (HD0 + 1.35, HD0 + 5.55):
            VIS.sd_box(HS0 + WT + 0.01, HS0 + WT + 0.42, mc_d - 0.30, mc_d + 0.30,
                       lambda s, d: YF + 0.10, lambda s, d: YF + 1.80,
                       "AralSteelBright", uv_scale=1.2, skip_bottom=True)
            VIS.sd_box(HS0 + WT + 0.42, HS0 + WT + 0.45, mc_d - 0.20, mc_d + 0.20,
                       lambda s, d: YF + 1.10, lambda s, d: YF + 1.58,
                       "AralTealPaint", uv_scale=1.0, skip_bottom=True)
        # floor drain channel down bay center
        VIS.sd_box(bc_s - 0.14, bc_s + 0.14, HD0 + 1.0, HD1 - 0.4,
                   lambda s, d: YF + 0.005, lambda s, d: YF + 0.017,
                   "AralSteelDark", uv_scale=2.0, skip_bottom=True)
    # shared bay divider pier foam cannon + hose reels (at s=47.65, d near HD1)
    for py, mat in [(1.15, "AralTealPaint"), (1.68, "AralYellowCurb")]:
        VIS.sd_box(47.65 - 0.16, 47.65 + 0.16, HD1 - 0.36, HD1 - 0.04,
                   lambda s, d, py=py: YF + py, lambda s, d, py=py: YF + py + 0.34,
                   mat, uv_scale=1.0, skip_bottom=True)
    # interior ceiling light strips
    for lx in (44.9, 47.3, 49.8, 51.4):
        VIS.sd_box(lx - 0.12, lx + 0.12, HD0 + 1.2, HD1 - 1.2,
                   lambda s, d: YE - 0.17, lambda s, d: YE - 0.07,
                   "AralWarmLightBar", uv_scale=1.0)

    # ---- Payment terminal kiosk outside near bay 1 (s=43.0, d=2.35) ----
    pay_s, pay_d = 43.0, 2.35
    wx, wz = P(pay_s, pay_d)
    pgy = hgt_y(wx, wz) + 0.03
    VIS.sd_box(pay_s - 0.18, pay_s + 0.18, pay_d - 0.14, pay_d + 0.14,
               lambda s, d: pgy, lambda s, d: pgy + 1.42,
               "AralBluePaint", uv_scale=1.0, skip_bottom=True)
    # screen panel facing -d
    q = [(pay_s + 0.14, pay_d - 0.145, pgy + 0.95), (pay_s - 0.14, pay_d - 0.145, pgy + 0.95),
         (pay_s - 0.14, pay_d - 0.145, pgy + 1.30), (pay_s + 0.14, pay_d - 0.145, pgy + 1.30)]
    VIS.face([VIS.sd_vert(*p) for p in q], "AralDarkPlastic", [(0, 0), (1, 0), (1, 1), (0, 1)])
    add_collider_box(pay_s - 0.20, pay_s + 0.20, pay_d - 0.16, pay_d + 0.16, pgy, pgy + 1.48)

    # ---- Vacuum stations (2) + air/water tower (world Y) ----
    vac_specs = [
        (40.0, 2.45, "Vacuum"),
        (41.55, 2.45, "Vacuum"),
        (42.45, 2.65, "AirWater"),
    ]
    for vs, vd, kind in vac_specs:
        wx, wz = P(vs, vd)
        vg = hgt_y(wx, wz) + 0.026
        VIS.sd_box(vs - 0.25, vs + 0.25, vd - 0.21, vd + 0.21,
                   lambda s, d, vg=vg: vg - 0.03, lambda s, d, vg=vg: vg + 0.11,
                   "AralConcreteIsland", uv_scale=1.0)
        body_mat = "AralBluePaint" if kind == "Vacuum" else "AralTealPaint"
        VIS.sd_box(vs - 0.21, vs + 0.21, vd - 0.17, vd + 0.17,
                   lambda s, d, vg=vg: vg + 0.10, lambda s, d, vg=vg: vg + 1.52,
                   body_mat, uv_scale=1.4, skip_bottom=True)
        VIS.sd_box(vs - 0.24, vs + 0.24, vd - 0.20, vd + 0.20,
                   lambda s, d, vg=vg: vg + 1.52, lambda s, d, vg=vg: vg + 1.66,
                   "AralDarkPlastic", uv_scale=1.0, skip_bottom=True)
        y0p, y1p = vg + 0.78, vg + 1.46
        mat_sign = "AralVacSign" if kind == "Vacuum" else "AralAirSign"
        # -d face sign (viewer from forecourt/service lane)
        q = [(vs + 0.18, vd - 0.180, y0p), (vs - 0.18, vd - 0.180, y0p),
             (vs - 0.18, vd - 0.180, y1p), (vs + 0.18, vd - 0.180, y1p)]
        VIS.face([VIS.sd_vert(*p) for p in q], mat_sign, [(0, 0), (1, 0), (1, 1), (0, 1)])
        # +d face sign
        q = [(vs - 0.18, vd + 0.180, y0p), (vs + 0.18, vd + 0.180, y0p),
             (vs + 0.18, vd + 0.180, y1p), (vs - 0.18, vd + 0.180, y1p)]
        VIS.face([VIS.sd_vert(*p) for p in q], mat_sign, [(0, 0), (1, 0), (1, 1), (0, 1)])
        if kind == "Vacuum":
            pts = [
                (vs - 0.21, vd, vg + 1.25),
                (vs - 0.38, vd + 0.06, vg + 1.15),
                (vs - 0.42, vd + 0.16, vg + 0.78),
                (vs - 0.34, vd + 0.22, vg + 0.42),
                (vs - 0.20, vd + 0.16, vg + 0.30),
                (vs - 0.12, vd + 0.08, vg + 0.48),
            ]
            VIS.hose_curve(pts, 0.033, 6, "AralHoseRubber", smooth=True)
            VIS.cyl_y(vs - 0.06, vd - 0.19, 0.023, 0.0, 0.0, 6, "AralSteelBright",
                      y0_fn=lambda s, d, vg=vg: vg + 0.30,
                      y1_fn=lambda s, d, vg=vg: vg + 1.18)
            VIS.sd_box(vs - 0.13, vs + 0.13, vd + 0.17, vd + 0.19,
                       lambda s, d, vg=vg: vg + 0.56, lambda s, d, vg=vg: vg + 0.70,
                       "AralDarkPlastic", uv_scale=1.0, skip_bottom=True)
        else:
            for sgn in (-1, 1):
                pts = [
                    (vs + sgn * 0.21, vd - 0.05, vg + 1.22),
                    (vs + sgn * 0.38, vd - 0.10, vg + 1.05),
                    (vs + sgn * 0.40, vd + 0.02, vg + 0.68),
                    (vs + sgn * 0.30, vd + 0.11, vg + 0.38),
                    (vs + sgn * 0.21, vd + 0.05, vg + 0.42),
                ]
                VIS.hose_curve(pts, 0.029, 6, "AralHoseRubber" if sgn < 0 else "AralBluePaint", smooth=True)
            # tire pressure gauge face on -d side top
            q = [(vs + 0.11, vd - 0.185, vg + 1.30), (vs - 0.11, vd - 0.185, vg + 1.30),
                 (vs - 0.11, vd - 0.185, vg + 1.46), (vs + 0.11, vd - 0.185, vg + 1.46)]
            VIS.face([VIS.sd_vert(*p) for p in q], "AralWhiteMetal", [(0, 0), (1, 0), (1, 1), (0, 1)])
        add_collider_box(vs - 0.25, vs + 0.25, vd - 0.21, vd + 0.21, vg, vg + 1.66)

    # ---- Colliders for carwash hall (front bay entry portals OPEN +d; solid rear wall) ----
    add_collider_box(HS0, HS1, HD0, HD0 + WT, YF - 0.1, YE)
    add_collider_box(HS0, HS0 + WT, HD0, HD1, YF - 0.1, YE)
    add_collider_box(HS1 - WT, HS1, HD0, HD1, YF - 0.1, YE)
    for sp0, sp1 in [(HS0 + WT, 44.05), (47.05, 48.25), (51.15, HS1)]:
        add_collider_box(sp0, sp1, HD1 - WT, HD1, YF - 0.1, YE)
    print("[aral] carwash + vacuums + air/water built", flush=True)


# ==============================================================================
# Blender materials
# ==============================================================================
def make_tex_mat(name, jpg_name, roughness=0.55, metallic=0.0, double_sided=False, alpha_blend=False):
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
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    p = os.path.join(TEX_DIR, jpg_name)
    img = bpy.data.images.load(p, check_existing=True)
    img.name = jpg_name
    img.colorspace_settings.name = "sRGB"
    img.pack()
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    mat.use_backface_culling = not bool(double_sided)
    if alpha_blend:
        nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
        if hasattr(mat, "blend_method"):
            mat.blend_method = "BLEND"
        if hasattr(mat, "surface_render_method"):
            mat.surface_render_method = "BLENDED"
        mat.use_backface_culling = False
    return mat


def make_pbr_mat(name, stem, roughness=0.62, metallic=0.0, normal_strength=0.8):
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
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    td = nt.nodes.new("ShaderNodeTexImage")
    td.image = bpy.data.images.load(os.path.join(TEX_DIR, stem + "_diff.jpg"), check_existing=True)
    td.image.name = stem + "_diff.jpg"
    td.image.colorspace_settings.name = "sRGB"
    td.image.pack()
    nt.links.new(td.outputs["Color"], bsdf.inputs["Base Color"])
    np_ = os.path.join(TEX_DIR, stem + "_nor.jpg")
    if os.path.exists(np_):
        tn = nt.nodes.new("ShaderNodeTexImage")
        tn.image = bpy.data.images.load(np_, check_existing=True)
        tn.image.name = stem + "_nor.jpg"
        tn.image.colorspace_settings.name = "Non-Color"
        tn.image.pack()
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = float(normal_strength)
        nt.links.new(tn.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_solid_mat(name, rgb, roughness=0.5, metallic=0.0):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (float(rgb[0]), float(rgb[1]), float(rgb[2]), 1.0)
    bsdf.inputs["Roughness"].default_value = float(roughness)
    bsdf.inputs["Metallic"].default_value = float(metallic)
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 0.0
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (0.0, 0.0, 0.0, 1.0)
    return mat


def build_materials():
    """Create all materials for the visual + drivable + collider objects."""
    # PBR materials (with normalTexture!)
    make_pbr_mat("FS_DRIVABLE_ApronConcrete", "aral_concrete", roughness=0.84, metallic=0.0, normal_strength=0.6)
    make_pbr_mat("FS_DRIVABLE_WashPadConcrete", "aral_concrete", roughness=0.80, metallic=0.0, normal_strength=0.6)
    make_pbr_mat("AralConcreteIsland", "aral_concrete", roughness=0.82, metallic=0.0, normal_strength=0.5)
    # Clean painted Aral light-silver/white steel canopy columns (bright, not dark metal)
    make_solid_mat("AralSteelColumn", (0.720, 0.740, 0.760), roughness=0.34, metallic=0.40)
    make_solid_mat("AralWhiteMetal", (0.800, 0.815, 0.830), roughness=0.42, metallic=0.18)

    # Textured signs/fascia/planes
    make_tex_mat("AralCanopyFascia", "aral_fascia_long.jpg", roughness=0.32, metallic=0.10)
    make_tex_mat("AralCanopyFasciaEnd", "aral_fascia_end.jpg", roughness=0.32, metallic=0.10)
    make_tex_mat("AralCanopySoffit", "aral_soffit.jpg", roughness=0.55, metallic=0.05, double_sided=True)
    make_tex_mat("AralRoofMembrane", "aral_roof_membrane.jpg", roughness=0.86, metallic=0.0)
    make_tex_mat("AralPumpFace", "aral_pump_face.jpg", roughness=0.34, metallic=0.08)
    make_tex_mat("AralPumpSide", "aral_pump_side.jpg", roughness=0.34, metallic=0.08)
    make_tex_mat("AralTotemFace", "aral_totem.jpg", roughness=0.30, metallic=0.10)
    make_tex_mat("AralShopFascia", "aral_shop_fascia.jpg", roughness=0.34, metallic=0.06)
    make_tex_mat("AralShelves", "aral_shelves.jpg", roughness=0.55, metallic=0.0)
    make_tex_mat("AralCoolers", "aral_coolers.jpg", roughness=0.30, metallic=0.05)
    make_tex_mat("AralPetitWall", "aral_petit_wall.jpg", roughness=0.45, metallic=0.0)
    make_tex_mat("AralCheckoutWall", "aral_checkout_wall.jpg", roughness=0.50, metallic=0.0)
    make_tex_mat("AralGondolaShelf", "aral_gondola.jpg", roughness=0.50, metallic=0.0)
    make_tex_mat("AralGondolaHeader", "aral_gondola.jpg", roughness=0.45, metallic=0.0, double_sided=True)
    make_tex_mat("AralCounterFront", "aral_counter.jpg", roughness=0.50, metallic=0.0)
    make_tex_mat("AralShopFloor", "aral_floor.jpg", roughness=0.45, metallic=0.0)
    make_tex_mat("AralCeilingLED", "aral_ceiling.jpg", roughness=0.45, metallic=0.0, double_sided=True)
    make_tex_mat("AralMenuBoard", "aral_menu.jpg", roughness=0.40, metallic=0.0, double_sided=True)
    make_tex_mat("AralCarwashFasciaSign", "aral_carwash_fascia.jpg", roughness=0.32, metallic=0.08)
    make_tex_mat("AralCarwashWallGraphic", "aral_carwash_wall.jpg", roughness=0.42, metallic=0.0)
    make_tex_mat("AralCarwashWallSign", "aral_carwash_wall.jpg", roughness=0.42, metallic=0.0)
    make_tex_mat("AralCarwashBackWall", "aral_carwash_backwall.jpg", roughness=0.42, metallic=0.0)
    make_tex_mat("AralStoppBar", "aral_stopp_bar.jpg", roughness=0.44, metallic=0.0)
    make_tex_mat("AralCarwashFloor", "aral_carwash_floor.jpg", roughness=0.35, metallic=0.0, double_sided=True)
    make_tex_mat("AralVacSign", "aral_vac_sign.png", roughness=0.38, metallic=0.04)
    make_tex_mat("AralAirSign", "aral_air_sign.png", roughness=0.38, metallic=0.04)
    # Glass (BLEND RGBA PNG)
    make_tex_mat("AralGlassClear", "aral_glass.png", roughness=0.08, metallic=0.0, double_sided=True, alpha_blend=True)
    make_tex_mat("AralWashGlassClear", "aral_wash_glass.png", roughness=0.10, metallic=0.0, double_sided=True, alpha_blend=True)

    # Solid painted / architectural materials (linear RGB)
    make_solid_mat("AralBluePaint", (0.018, 0.086, 0.455), roughness=0.30, metallic=0.22)
    make_solid_mat("AralBlueDeep", (0.010, 0.045, 0.270), roughness=0.32, metallic=0.20)
    make_solid_mat("AralTealPaint", (0.020, 0.340, 0.280), roughness=0.34, metallic=0.12)
    make_solid_mat("AralColumnBlue", (0.020, 0.095, 0.500), roughness=0.28, metallic=0.25)
    make_solid_mat("AralYellowCurb", (0.820, 0.560, 0.020), roughness=0.46, metallic=0.02)
    make_solid_mat("AralSteelDark", (0.050, 0.055, 0.062), roughness=0.44, metallic=0.55)
    make_solid_mat("AralSteelBright", (0.560, 0.580, 0.600), roughness=0.26, metallic=0.85)
    make_solid_mat("AralAluFrame", (0.240, 0.255, 0.275), roughness=0.36, metallic=0.65)
    make_solid_mat("AralDarkPlastic", (0.030, 0.034, 0.040), roughness=0.52, metallic=0.0)
    make_solid_mat("AralHoseRubber", (0.012, 0.013, 0.015), roughness=0.72, metallic=0.0)
    make_solid_mat("AralCarwashWall", (0.118, 0.132, 0.150), roughness=0.62, metallic=0.18)
    make_solid_mat("AralCarwashFasciaDark", (0.036, 0.042, 0.050), roughness=0.42, metallic=0.35)
    make_solid_mat("AralBrushBlue", (0.032, 0.180, 0.640), roughness=0.66, metallic=0.0)
    make_solid_mat("AralBrushBristle", (0.095, 0.350, 0.780), roughness=0.72, metallic=0.0)
    make_solid_mat("AralBrushHub", (0.480, 0.500, 0.520), roughness=0.30, metallic=0.80)
    make_solid_mat("AralShopWall", (0.640, 0.630, 0.600), roughness=0.68, metallic=0.0)
    make_solid_mat("AralCounterWood", (0.200, 0.115, 0.055), roughness=0.48, metallic=0.0)
    make_solid_mat("AralCounterTop", (0.820, 0.800, 0.770), roughness=0.26, metallic=0.0)
    make_solid_mat("AralPastryGold", (0.720, 0.420, 0.120), roughness=0.58, metallic=0.0)
    make_solid_mat("AralPastryCream", (0.820, 0.680, 0.430), roughness=0.58, metallic=0.0)
    make_solid_mat("AralWarmLightBar", (1.000, 0.975, 0.900), roughness=0.22, metallic=0.0)
    make_solid_mat("AralSprayNozzle", (0.720, 0.760, 0.800), roughness=0.28, metallic=0.85)
    make_solid_mat("AralShelvesBack", (0.660, 0.620, 0.560), roughness=0.68, metallic=0.0)
    make_solid_mat("AralCoolersBack", (0.050, 0.060, 0.075), roughness=0.48, metallic=0.10)
    make_solid_mat("AralPetitBack", (0.045, 0.060, 0.080), roughness=0.55, metallic=0.0)
    make_solid_mat("AralCheckoutBack", (0.700, 0.680, 0.640), roughness=0.62, metallic=0.0)
    # semi-transparent spray mist (BLEND)
    mat = bpy.data.materials.new(name="AralSprayMist")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (0.74, 0.88, 0.98, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.2
    bsdf.inputs["Alpha"].default_value = 0.28
    if hasattr(mat, "blend_method"):
        mat.blend_method = "BLEND"
    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "BLENDED"
    mat.use_backface_culling = False


# ==============================================================================
# Blender object creation + export + compaction
# ==============================================================================
def acc_to_blender_object(name, acc, mats_cache, recalc_normals=True):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    mesh.from_pydata(acc.verts, [], acc.faces)
    uniq = []
    m2i = {}
    for mn in acc.face_mats:
        if mn not in m2i:
            m2i[mn] = len(uniq)
            uniq.append(mn)
    for mn in uniq:
        if mn not in mats_cache:
            raise RuntimeError(f"Material missing: {mn}")
        mesh.materials.append(mats_cache[mn])
    mesh.polygons.foreach_set("material_index", [m2i[m] for m in acc.face_mats])
    mesh.polygons.foreach_set("use_smooth", acc.face_smooth)
    uv = mesh.uv_layers.new(name="UVMap")
    flat = []
    for fu in acc.face_uvs:
        for (u, v) in fu:
            flat.extend((u, v))
    uv.data.foreach_set("uv", flat)
    mesh.update()
    mesh.validate(clean_customdata=False)
    # Blender UV import: glTF export flips V automatically; our face_uvs are authored in
    # image-top=1 convention? We authored (0,0)=bottom-left of image in panel quads.
    # PIL images are top-left origin; Blender UV (0,0) is bottom-left, exporter flips V to glTF
    # (v'=1-v). Existing drivers author UV with (0,0)=bottom-left so texture appears upright
    # because Blender exporter flips V and glTF texture loader has flipY=false. We authored
    # quads such that v increases upward -> matches Blender bottom-left convention. Good.
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def main():
    t0 = time.time()
    # clean scene
    bpy.ops.wm.read_factory_settings(use_empty=True)

    build_apron()
    build_wash_pad()
    build_canopy_and_pumps()
    build_shopfront_interior()
    build_carwash_and_service()

    print(f"[aral] accumulators: VIS verts={len(VIS.verts)} faces={len(VIS.faces)} | "
          f"APRON v={len(APRON.verts)} f={len(APRON.faces)} | WASH v={len(WASH_PAD.verts)} f={len(WASH_PAD.faces)} | "
          f"COLL_BOXES={len(COLL_BOXES)}", flush=True)

    build_materials()
    mats_cache = {m.name: m for m in bpy.data.materials}

    obj_vis = acc_to_blender_object(LID + "_Visual", VIS, mats_cache)
    obj_apron = acc_to_blender_object("FS_DRIVABLE_Apron", APRON, mats_cache)
    obj_wash = acc_to_blender_object("FS_DRIVABLE_WashPad", WASH_PAD, mats_cache)

    # Export raw GLB (no collider proxy mesh: colliders are declarative in landmarks.json
    # because engine buildObject() renders every GLB primitive, including FS_COLLIDER ones)
    bpy.ops.object.select_all(action="DESELECT")
    for o in (obj_vis, obj_apron, obj_wash):
        o.select_set(True)
    bpy.context.view_layer.objects.active = obj_vis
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
    print(f"[aral] raw GLB exported: {os.path.getsize(raw_glb)/1048576.0:.3f} MiB", flush=True)

    # Postprocess: enforce hard gate material properties + compact textures
    import struct
    raw = open(raw_glb, "rb").read()
    jlen = struct.unpack_from("<I", raw, 12)[0]
    gltf = json.loads(raw[20:20 + jlen].decode("utf-8"))
    bin_hdr = 20 + jlen
    blen = struct.unpack_from("<I", raw, bin_hdr)[0]
    bin_data = raw[bin_hdr + 8: bin_hdr + 8 + blen]
    # Filter KHR extensions except material specular (keep clean; drop draco/webp if any)
    for key in ("extensionsUsed", "extensionsRequired"):
        if key in gltf:
            keep = [e for e in gltf[key] if e not in ("KHR_draco_mesh_compression", "EXT_texture_webp")]
            if keep:
                gltf[key] = keep
            else:
                del gltf[key]
    # Material fixes: zero emissive on ALL; enforce BLEND+doubleSided for glass/mist materials;
    # set normalTexture-bearing materials roughness/metallic sensibly.
    for mat in gltf.get("materials", []):
        nm = mat.get("name", "")
        mat["emissiveFactor"] = [0.0, 0.0, 0.0]
        if nm in ("AralGlassClear", "AralWashGlassClear", "AralSprayMist"):
            mat["alphaMode"] = "BLEND"
            mat["doubleSided"] = True
        if nm == "AralGlassClear" or nm == "AralWashGlassClear":
            pbr = mat.setdefault("pbrMetallicRoughness", {})
            pbr["roughnessFactor"] = 0.08
            pbr["metallicFactor"] = 0.0
        if nm == "AralSprayMist":
            pbr = mat.setdefault("pbrMetallicRoughness", {})
            pbr["baseColorFactor"] = [0.74, 0.88, 0.98, 0.28]
            pbr["roughnessFactor"] = 0.2
            pbr["metallicFactor"] = 0.0
    # Rebuild GLB with patched JSON + same bin
    jbytes = json.dumps(gltf, separators=(",", ":"), ensure_ascii=True).encode("utf-8")
    while len(jbytes) % 4 != 0:
        jbytes += b" "
    while len(bin_data) % 4 != 0:
        bin_data += b"\x00"
    patched = OUT_GLB + ".patched.glb"
    total = 12 + 8 + len(jbytes) + 8 + len(bin_data)
    with open(patched, "wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, total))
        f.write(struct.pack("<II", len(jbytes), 0x4E4F534A))
        f.write(jbytes)
        f.write(struct.pack("<II", len(bin_data), 0x004E4942))
        f.write(bin_data)

    # Compact & validate via fsu (<= 2.50 MiB, baseline SOF0, PNG for sharp signs/named png)
    src_sz, final_sz = fsu.compact_and_validate_glb(
        patched, OUT_GLB, max_mb=2.50, max_opaque_side=1024, max_alpha_side=1024, jpeg_quality=85)
    print(f"[aral] compacted: raw={src_sz/1048576.0:.3f} -> final={final_sz/1048576.0:.3f} MiB", flush=True)
    for tmpf in (raw_glb, patched):
        try:
            os.remove(tmpf)
        except OSError:
            pass

    # Hard gate report
    ok_rc, rep_rc = rc.validate_glb_hard_gates(OUT_GLB, max_mib=2.50)
    print(f"[aral] hard gates ok={ok_rc} report={rep_rc}", flush=True)
    if not ok_rc:
        raise RuntimeError(f"Hard gates failed: {rep_rc['errors']}")

    # Vertex stats + mat0 hit check from final GLB
    raw = open(OUT_GLB, "rb").read()
    jlen = struct.unpack_from("<I", raw, 12)[0]
    gltf = json.loads(raw[20:20 + jlen].decode("utf-8"))
    bo = 20 + jlen + 8

    def acc_arr(ai):
        a = gltf["accessors"][ai]
        bv = gltf["bufferViews"][a["bufferView"]]
        off = bo + bv.get("byteOffset", 0) + a.get("byteOffset", 0)
        ct = {5126: np.float32, 5123: np.uint16, 5125: np.uint32, 5121: np.uint8}[a["componentType"]]
        nc = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[a["type"]]
        arr = np.frombuffer(raw, dtype=ct, count=int(a["count"]) * nc, offset=off)
        return arr.reshape(int(a["count"]), nc) if nc > 1 else arr

    total_verts = 0
    total_tris = 0
    road_hits = 0
    hit_samples = []
    per_obj = {}
    for nd in gltf.get("nodes", []):
        mi = nd.get("mesh")
        if mi is None:
            continue
        nm = nd.get("name", f"node{mi}")
        nv = 0
        nt = 0
        for pr in gltf["meshes"][mi]["primitives"]:
            pos = acc_arr(pr["attributes"]["POSITION"]).astype(np.float64)
            idx = acc_arr(pr["indices"])
            nv += len(pos)
            nt += len(idx) // 3
            wx = ANCHOR_X + pos[:, 0]
            wz = ANCHOR_Z + pos[:, 2]
            for k in range(len(pos)):
                if is_mat0(float(wx[k]), float(wz[k])):
                    road_hits += 1
                    if len(hit_samples) < 10:
                        mnm = gltf["materials"][pr["material"]]["name"] if "material" in pr else "NONE"
                        hit_samples.append((nm, mnm, round(float(wx[k]), 2), round(float(wz[k]), 2)))
        per_obj[nm] = {"verts": nv, "tris": nt}
        total_verts += nv
        total_tris += nt
    print(f"[aral] GLB stats: verts={total_verts} tris={total_tris} road_hits={road_hits} samples={hit_samples}", flush=True)
    print(f"[aral] per-object: {per_obj}", flush=True)

    # Manifest
    all_wx = []
    all_wz = []
    for nd in gltf.get("nodes", []):
        mi = nd.get("mesh")
        if mi is None:
            continue
        for pr in gltf["meshes"][mi]["primitives"]:
            pos = acc_arr(pr["attributes"]["POSITION"]).astype(np.float64)
            all_wx.append(ANCHOR_X + pos[:, 0])
            all_wz.append(ANCHOR_Z + pos[:, 2])
    all_wx = np.concatenate(all_wx) if all_wx else np.array([ANCHOR_X])
    all_wz = np.concatenate(all_wz) if all_wz else np.array([ANCHOR_Z])
    bbox = [round(float(all_wx.min()), 2), round(float(all_wx.max()), 2),
            round(float(all_wz.min()), 2), round(float(all_wz.max()), 2)]

    man = {
        "id": LID,
        "module": "interiors_aral_tankstelle",
        "title": "Aral Tankstelle Baunatal Enterable Forecourt, Canopy Pumps, REWE To Go / PetitBistro Glazed Shop Interior & Aral SuperWash Car-Wash Hall",
        "anchor_xz": [ANCHOR_X, ANCHOR_Z],
        "anchor_y": round(ANC_Y, 5),
        "radius": 80.0,
        "glb": f"landmarks/{LID}.glb",
        "glb_size_mib": round(os.path.getsize(OUT_GLB) / 1048576.0, 4),
        "total_verts": total_verts,
        "total_tris": total_tris,
        "road_hits": road_hits,
        "road_hit_samples": hit_samples,
        "actual_bbox": bbox,
        "masks": [],
        "collision_boxes": COLL_BOXES,
        "per_object": per_obj,
        "features": {
            "drivable_apron": {"node": "FS_DRIVABLE_Apron", "material": "FS_DRIVABLE_ApronConcrete"},
            "drivable_wash_pad": {"node": "FS_DRIVABLE_WashPad", "material": "FS_DRIVABLE_WashPadConcrete"},
            "collision_boxes_count": len(COLL_BOXES),
            "canopy_pumps": {"islands_s": ISLAND_S, "canopy_s": [CANOPY_S0, CANOPY_S1], "canopy_d": [CANOPY_D0, CANOPY_D1]},
            "shopfront_interior": {"s": [3.0, 30.2], "d": [0.26, 2.95]},
            "carwash": {"hull_s": [43.4, 52.8], "hull_d": [-6.5, 2.9]},
        },
        "hard_gates": {
            "size_mib": round(os.path.getsize(OUT_GLB) / 1048576.0, 4),
            "sof2": 0, "webp": 0, "draco": 0, "cyrillic": 0,
            "baked_trees": 0, "origami_cars": 0, "emissive_nonzero": 0,
        },
    }
    with open(OUT_MANIFEST, "w", encoding="utf-8") as f:
        json.dump(man, f, indent=2, ensure_ascii=True)
    print(f"[aral] manifest written: {OUT_MANIFEST}", flush=True)
    print(f"[aral] DONE in {time.time()-t0:.1f}s size={man['glb_size_mib']} MiB bbox={bbox}", flush=True)
    if road_hits > 0:
        raise RuntimeError(f"road_hits={road_hits} samples={hit_samples}")


if __name__ == "__main__":
    main()
