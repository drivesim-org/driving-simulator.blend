#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Baunatal Red-Zone Z7 (bz_theodor_heuss_south_loop) ULTRA-FIDELITY 1:1 3D Builder v3.0.0 (Wave 2 Photorealism).

Exports ONLY the 6 authorized Z7 GLBs into docs/game_assets/landmarks/ (strictly preserving
the sacred README gold-standard THA 5-7 & garage rows & theodor_heuss_allee_streetscape untouched!):
  1. bz_z7_klingmann_widelot_garages.glb  (Praxis Klingmann 9F tower + 1F annex, diagonal & echelon
                                           garages, wide-lot carports & curved carport)
  2. bz_z7_mozart_towers_3_9.glb          (Mozartstrasse 3, 5, 7, 9 8-story towers in authentic
                                           warm butter-cream / ochre-yellow stucco sRGB~(224,212,168)
                                           with grey vertical stairwell columns, white recessed
                                           THA7WindowAtlasDE windows & Rollladen, dark plinth & coping,
                                           plus Mozartstr east precast garage court)
  3. bz_z7_tha_west_11_29.glb             (THA #19 iconic arched 3x9 dark-umber stairwell in muted
                                           sage-olive plaster + warm cream-beige wings + dark umber
                                           eaves fascia + dark red-brown plinth + steep dark slate
                                           mansard/pitched roof w/ slate-clad dormers + galvanized
                                           downpipes + paver walk + 2 green / 1 yellow / 1 black bins +
                                           turquoise notice sign + organic boxwood/natural shrubs;
                                           THA #27 warm butter-yellow recessed stairwell w/ dark-brown
                                           T-mullion windows, stepped red-brown brick-paver steps,
                                           organic green hedge dome, Fahrschule Ingo Schroeder window,
                                           and chamfered weathered-concrete cantilevered balconies w/
                                           overflowing flower boxes; THA #23-#25 & Wagnerstr 8)
  4. bz_z7_tha_11_15_schubert2.glb        (THA #11-#15 w/ butter-yellow stairwell bay, canopy, paver
                                           walk & dark-framed windows + Schubertstrasse 2 corner block)
  5. bz_z7_tha_north_eastcurve.glb        (Duererstr. 1-5 sage-green-coping 4F slabs w/ taupe balconies
                                           & awnings, Kaethe-Kollwitz-Weg terracotta-roofed rowhouses
                                           upgraded w/ dormers & white balconies, north L-garage row)
  6. bz_z7_tha_streetscape.glb            (Sacred keep-out exclusion around THA 5-7 & sacred streetscape;
                                           complete Mozartstrasse x THA junction w/ 0 bare mint-green
                                           FSB ground, curbed grass islands, Zone 30 + Sackgasse post,
                                           left multi-lobe organic corner hedge, white yield edge stones
                                           & weathered garage aprons; THA #19 curb, storm drain grate,
                                           dark asphalt sidewalk, cast-iron manhole, hero streetlamp w/
                                           red H100 hydrant plate & yellow priority diamond; road-aligned
                                           herringbone/cobble north lay-by pockets & curbed tree islands)

Hard Gates: Every GLB <= 3.45 MiB, baseline SOF0 JPEG/PNG only (0 Draco, 0 WebP, 0 SOF2),
THA7WindowAtlasDE for lit glass, SpandrelPanelDE / GarageDoorSteelDE emissiveFactor=[0,0,0],
0 baked 3D trees, 0 Cyrillic anywhere, road_hits == 0.

Run strictly via:
  /home/user/.local/bin/drivesim-run blender -- blender --background -t 2 --python-exit-code 1 \
      --python /home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300/z7_theodor_heuss/build_z7_sectors.py
"""

import json
import math
import os
import random
import shutil
import struct
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = os.path.dirname(BASE_DIR)
SHARED_DIR = "/home/user/Documents/driving-simulator.blend/models/shared"
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
GAME_LANDMARKS_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"
for _p in (REDZONE_DIR, SHARED_DIR, V300_DIR, BASE_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import redzone_common as rc
import redzone_curb_smooth as rcs
import baunatal_core_fsb_utils as fsu
import tha7_window_kit as twk
import ultra_pbr_kit as upk
from gen_z7_textures import Z7_SIGN_UVS

DATA_JSON = os.path.join(BASE_DIR, "z7_data.json")
ASPH_NPY = os.path.join(BASE_DIR, "z7_asph_grid.npy")
ASPH_META = os.path.join(BASE_DIR, "z7_asph_meta.json")
TEX_DIR = os.path.join(BASE_DIR, "textures")
EXPORT_DIR = os.path.join(BASE_DIR, "exports")
SUMMARY_JSON = os.path.join(BASE_DIR, "z7_build_summary.json")
os.makedirs(EXPORT_DIR, exist_ok=True)

TILES = [(401, 400), (402, 400), (401, 399), (402, 399)]
UP = Vector((0.0, 0.0, 1.0))
SKIRT_DEPTH = 1.95
GROUND_LEAF_LEGS = False  # enabled only inside streetscape GLB (protects 3.45MiB budget of other GLBs)


# ==============================================================================
# ASPHALT SAFETY CHECKER (GUARANTEES road_hits == 0)
# ==============================================================================
class AsphaltGrid:
    def __init__(self):
        self.arr = np.load(ASPH_NPY)
        with open(ASPH_META, "r", encoding="utf-8") as f:
            meta = json.load(f)
        self.x0 = float(meta["x0"])
        self.z0 = float(meta["z0"])
        self.res = float(meta["res"])
        self.nz, self.nx = self.arr.shape
        self.asph_tris = self._load_live_fsb_asph_tris()

    def _load_live_fsb_asph_tris(self):
        tris = []
        for ix, iz in TILES:
            p = os.path.join(fsu.FSB_CACHE, f"{ix}_{iz}.fsb")
            if not os.path.exists(p):
                continue
            hdr, payload = fsu._read_fsb(p)
            secs = hdr["sections"]
            tcx, tcz = float(hdr["cx"]), float(hdr["cz"])
            gp = fsu._decode_section(payload, secs["ground_pos"]).reshape(-1, 3)
            wx = tcx + gp[:, 0] * 0.02
            wz = tcz + gp[:, 2] * 0.02
            gidx = fsu._decode_section(payload, secs["ground_idx"]).reshape(-1, 3)
            ga8 = fsu._decode_section(payload, secs["ground_a8"])
            for k in range(len(gidx)):
                tri = gidx[k]
                if int(ga8[tri[0]]) in (0, 13):
                    xs, zs = wx[tri], wz[tri]
                    if xs.max() < 555.0 or xs.min() > 1035.0 or zs.max() < 140.0 or zs.min() > 265.0:
                        continue
                    tris.append((
                        float(xs.min()), float(xs.max()), float(zs.min()), float(zs.max()),
                        float(xs[0]), float(zs[0]), float(xs[1]), float(zs[1]), float(xs[2]), float(zs[2]),
                    ))
        return tris

    def exact_south_asph_z(self, xq, z_lo, z_hi, fallback_z):
        best = None
        for xmn, xmx, zmn, zmx, x1, z1, x2, z2, x3, z3 in self.asph_tris:
            if xmx < xq - 0.01 or xmn > xq + 0.01 or zmx < z_lo or zmn > z_hi:
                continue
            pts = ((x1, z1), (x2, z2), (x3, z3))
            for i in range(3):
                xa, za = pts[i]
                xb, zb = pts[(i + 1) % 3]
                if (xa <= xq <= xb) or (xb <= xq <= xa):
                    if abs(xb - xa) < 1e-6:
                        cands = (za, zb)
                    else:
                        t = (xq - xa) / (xb - xa)
                        cands = (za + t * (zb - za),)
                    for zh in cands:
                        if z_lo <= zh <= z_hi and (best is None or zh > best):
                            best = zh
        z_cur = best if best is not None else fallback_z
        st_n = 0
        while self.hit(xq, z_cur, pad_m=0.0) and st_n < 80:
            z_cur += 0.005
            st_n += 1
        if self.hit(xq, z_cur, pad_m=0.0):
            return fallback_z  # side-road junction mouth: stay at profile estimate
        return z_cur

    def exact_north_asph_z(self, xq, z_lo, z_hi, fallback_z):
        best = None
        for xmn, xmx, zmn, zmx, x1, z1, x2, z2, x3, z3 in self.asph_tris:
            if xmx < xq - 0.01 or xmn > xq + 0.01 or zmx < z_lo or zmn > z_hi:
                continue
            pts = ((x1, z1), (x2, z2), (x3, z3))
            for i in range(3):
                xa, za = pts[i]
                xb, zb = pts[(i + 1) % 3]
                if (xa <= xq <= xb) or (xb <= xq <= xa):
                    if abs(xb - xa) < 1e-6:
                        cands = (za, zb)
                    else:
                        t = (xq - xa) / (xb - xa)
                        cands = (za + t * (zb - za),)
                    for zh in cands:
                        if z_lo <= zh <= z_hi and (best is None or zh < best):
                            best = zh
        z_cur = best if best is not None else fallback_z
        st_n = 0
        while self.hit(xq, z_cur, pad_m=0.0) and st_n < 80:
            z_cur -= 0.005
            st_n += 1
        if self.hit(xq, z_cur, pad_m=0.0):
            return fallback_z  # side-road junction mouth: stay at profile estimate
        return z_cur

    def exact_gap_edges_z(self, xq, g0_est, g1_est):
        """Returns analytical (g0_south_of_wb, g1_north_of_eb) bounding a split-carriageway median gap."""
        g0 = self.exact_south_asph_z(xq, g0_est - 1.4, g0_est + 1.0, g0_est)
        g1 = self.exact_north_asph_z(xq, g1_est - 1.0, g1_est + 1.4, g1_est)
        while g0 < g1 and self.hit(xq, g0 + 0.025, pad_m=0.0):
            g0 += 0.005
        while g1 > g0 and self.hit(xq, g1 - 0.025, pad_m=0.0):
            g1 -= 0.005
        return g0, g1

    def hit(self, wx, wz, pad_m=0.12):
        ix = int(round((wx - self.x0) / self.res))
        iz = int(round((wz - self.z0) / self.res))
        r = int(math.ceil(pad_m / self.res))
        a0, a1 = max(0, ix - r), min(self.nx - 1, ix + r)
        b0, b1 = max(0, iz - r), min(self.nz - 1, iz + r)
        if a0 > a1 or b0 > b1:
            return False
        return bool(self.arr[b0 : b1 + 1, a0 : a1 + 1].any())

    def hit_exact(self, wx, wz, eps=0.018):
        """
        Tests the exact 0.25m raster cell formula used by road_hits audit (pad_m=0.0) with a sub-pixel
        float margin `eps` (default 1.8 cm), avoiding the 25-37 cm inflation of `ceil(pad_m / 0.25) = 1`!
        """
        for dx_e in (-eps, 0.0, eps):
            for dz_e in (-eps, 0.0, eps):
                ix = int(round((wx + dx_e - self.x0) / self.res))
                iz = int(round((wz + dz_e - self.z0) / self.res))
                if 0 <= ix < self.nx and 0 <= iz < self.nz and bool(self.arr[iz, ix]):
                    return True
        return False

    def quad_hits_exact(self, pts_xz, eps=0.018):
        xs = [p[0] for p in pts_xz]
        zs = [p[1] for p in pts_xz]
        if self.hit_exact(sum(xs) / len(xs), sum(zs) / len(zs), eps=eps):
            return True
        n = len(pts_xz)
        for i in range(n):
            ax, az = pts_xz[i]
            bx, bz = pts_xz[(i + 1) % n]
            for t_s in (0.0, 0.25, 0.5, 0.75):
                if self.hit_exact(ax + (bx - ax) * t_s, az + (bz - az) * t_s, eps=eps):
                    return True
        return False

    def quad_hits(self, pts_xz, pad_m=0.06):
        if pad_m <= 0.025:
            return self.quad_hits_exact(pts_xz, eps=max(0.014, pad_m + 0.012))
        xs = [p[0] for p in pts_xz]
        zs = [p[1] for p in pts_xz]
        cx, cz = sum(xs) / len(xs), sum(zs) / len(zs)
        if self.hit(cx, cz, pad_m=pad_m):
            return True
        n = len(pts_xz)
        for i in range(n):
            ax, az = pts_xz[i]
            bx, bz = pts_xz[(i + 1) % n]
            if self.hit(ax, az, pad_m=pad_m):
                return True
            if self.hit(0.5 * (ax + bx), 0.5 * (az + bz), pad_m=pad_m):
                return True
        return False


class FSBGroundMaxY:
    """
    Exact 0.50m elevation envelope over ALL rendered .fsb ground_pos triangles (+ render lift)
    and terrain hgt, ensuring modeled sidewalks, medians, walkways, and parking lay-bys sit
    cleanly above .fsb m==7/10 auto-verges and m==9 grass embankments everywhere across their width.
    """
    def __init__(self, ts, x0=555.0, x1=1130.0, z0=100.0, z1=355.0, res=0.50):
        self.ts = ts
        self.x0 = float(x0)
        self.z0 = float(z0)
        self.res = float(res)
        self.nx = int(math.ceil((x1 - x0) / res))
        self.nz = int(math.ceil((z1 - z0) / res))
        self.max_y = np.full((self.nz, self.nx), -1e9, dtype=np.float32)
        gx_all = self.x0 + np.arange(self.nx, dtype=np.float32) * self.res
        gz_all = self.z0 + np.arange(self.nz, dtype=np.float32) * self.res
        for ix_t, iz_t in TILES:
            p = os.path.join(fsu.FSB_CACHE, f"{ix_t}_{iz_t}.fsb")
            if not os.path.exists(p):
                continue
            hdr, payload = fsu._read_fsb(p)
            secs = hdr["sections"]
            tcx, tcz, yb = float(hdr["cx"]), float(hdr["cz"]), float(hdr["yBase"])
            gp = fsu._decode_section(payload, secs["ground_pos"]).reshape(-1, 3)
            wx = tcx + gp[:, 0] * 0.02
            wy = yb + gp[:, 1] * 0.01
            wz = tcz + gp[:, 2] * 0.02
            gidx = fsu._decode_section(payload, secs["ground_idx"]).reshape(-1, 3)
            for k in range(len(gidx)):
                tri = gidx[k]
                ax, bx, cx = float(wx[tri[0]]), float(wx[tri[1]]), float(wx[tri[2]])
                az, bz, cz = float(wz[tri[0]]), float(wz[tri[1]]), float(wz[tri[2]])
                xmn, xmx = min(ax, bx, cx), max(ax, bx, cx)
                zmn, zmx = min(az, bz, cz), max(az, bz, cz)
                if xmx < x0 or xmn > x1 or zmx < z0 or zmn > z1:
                    continue
                ay, by, cy = float(wy[tri[0]]), float(wy[tri[1]]), float(wy[tri[2]])
                den = (bz - cz) * (ax - cx) + (cx - bx) * (az - cz)
                pad_c = 0.12 if abs(den) < 1e-5 else 0.26
                ia = max(0, int(math.floor((xmn - pad_c - self.x0) / self.res)))
                ib = min(self.nx - 1, int(math.ceil((xmx + pad_c - self.x0) / self.res)))
                ja = max(0, int(math.floor((zmn - pad_c - self.z0) / self.res)))
                jb = min(self.nz - 1, int(math.ceil((zmx + pad_c - self.z0) / self.res)))
                if ia > ib or ja > jb:
                    continue
                if abs(den) < 1e-5:
                    ymx = max(ay, by, cy) + 0.012
                    sub = self.max_y[ja : jb + 1, ia : ib + 1]
                    np.maximum(sub, ymx, out=sub)
                    continue
                px = gx_all[ia : ib + 1][None, :]
                pz = gz_all[ja : jb + 1][:, None]
                w0 = ((bz - cz) * (px - cx) + (cx - bx) * (pz - cz)) / den
                w1 = ((cz - az) * (px - cx) + (ax - cx) * (pz - cz)) / den
                w2 = 1.0 - w0 - w1
                mask = (w0 >= -0.16) & (w1 >= -0.16) & (w2 >= -0.16)
                if mask.any():
                    cw0 = np.maximum(0.0, w0)
                    cw1 = np.maximum(0.0, w1)
                    cw2 = np.maximum(0.0, w2)
                    cs = np.maximum(1e-6, cw0 + cw1 + cw2)
                    yv = (cw0 * ay + cw1 * by + cw2 * cy) / cs + 0.012
                    sub = self.max_y[ja : jb + 1, ia : ib + 1]
                    sub[mask] = np.maximum(sub[mask], yv[mask])

    def ceil_y(self, wx, wz, r_m=0.40):
        base = max(float(self.ts.surface_y(wx, wz)), float(self.ts.hgt_at(wx, wz)))
        ix = int(round((wx - self.x0) / self.res))
        iz = int(round((wz - self.z0) / self.res))
        r = max(0, int(math.ceil(r_m / self.res)))
        a0, a1 = max(0, ix - r), min(self.nx - 1, ix + r)
        b0, b1 = max(0, iz - r), min(self.nz - 1, iz + r)
        if a0 <= a1 and b0 <= b1:
            gv = float(self.max_y[b0 : b1 + 1, a0 : a1 + 1].max())
            if gv > -1e8:
                base = max(base, gv)
        return base


# ==============================================================================
# SACRED THA 5-7 & SACRED STREETSCAPE KEEP-OUT CHECKER (0 Z-FIGHTING!)
# ==============================================================================
def in_sacred_keepout(wx, wz):
    """
    Strictly protects:
      1. Sacred THA 5-7 + East/West Brick Garages + THA 1-3 + Waste Bins + South Streetscape:
         X in [790.4, 860.8], Z in [171.5, 241.5]
      2. Sacred theodor_heuss_allee_streetscape North-side Cobble Bays, Curbs, Islands & Hedges:
         X in [713.6, 912.70], Z in [152.5, 167.4] and X in [713.6, 910.15], Z in [167.4, 172.3]
      3. Three small south pads in theodor_heuss_allee_streetscape outside THA 5-7:
         - (684.0..688.0, 191.8..194.2)
         - (748.5..752.6, 179.0..181.2)
         - (780.0..790.4, 177.0..180.0)
    """
    if 790.4 <= wx <= 860.8 and 171.5 <= wz <= 241.5:
        return True
    if 713.6 <= wx <= 912.70 and 152.5 <= wz <= 167.4:
        return True
    if 713.6 <= wx <= 910.15 and 167.4 < wz <= 172.3:
        return True
    if 684.0 <= wx <= 688.0 and 191.8 <= wz <= 194.2:
        return True
    if 748.5 <= wx <= 752.6 and 179.0 <= wz <= 181.2:
        return True
    if 780.0 <= wx <= 790.4 and 177.0 <= wz <= 180.0:
        return True
    return False


def quad_in_sacred_keepout(pts_xz):
    cx = sum(p[0] for p in pts_xz) / len(pts_xz)
    cz = sum(p[1] for p in pts_xz) / len(pts_xz)
    if in_sacred_keepout(cx, cz):
        return True
    return any(in_sacred_keepout(px, pz) for px, pz in pts_xz)


# ==============================================================================
# EXACT-WINDING ULTRA-FIDELITY BMESH BUILDER
# ==============================================================================
class ArchBuilder:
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

    def add_poly_cap(self, pts3, mat_idx, flip=False, uv_scale=3.0):
        if len(pts3) < 3:
            return None
        ordered = list(reversed(pts3)) if flip else list(pts3)
        vs = [self.bm.verts.new(p) for p in ordered]
        try:
            f = self.bm.faces.new(vs)
        except ValueError:
            return None
        f.material_index = int(mat_idx)
        f.smooth = False
        for lp in f.loops:
            co = lp.vert.co
            lp[self.uv].uv = (co.x / uv_scale, co.y / uv_scale)
        return f

    def add_obox(self, c, u, n, x0, x1, y0, y1, z0, z1, mat_idx, uv=3.0, skip_bottom=True, skip_top=False):
        def pt(x, y, z):
            return c + u * x + n * y + UP * z

        dx = max(1e-4, abs(x1 - x0))
        dy = max(1e-4, abs(y1 - y0))
        dz = max(1e-4, abs(z1 - z0))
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

    def add_cylinder(self, base_c, radius, height, mat_idx, segs=8, cap_top=True):
        ring_b, ring_t = [], []
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            dx, dy = radius * math.cos(a), radius * math.sin(a)
            ring_b.append(base_c + Vector((dx, dy, 0.0)))
            ring_t.append(base_c + Vector((dx, dy, height)))
        for i in range(segs):
            j = (i + 1) % segs
            u0, u1 = i / segs, (i + 1) / segs
            self.add_quad(
                ring_b[i], ring_b[j], ring_t[j], ring_t[i],
                [(u0, 0.0), (u1, 0.0), (u1, 1.0), (u0, 1.0)], mat_idx, smooth=True,
            )
        if cap_top:
            self.add_poly_cap(ring_t, mat_idx, flip=False, uv_scale=1.0)

    def add_tube(self, p0, p1, radius, mat_idx, segs=6):
        d = p1 - p0
        L = d.length
        if L < 1e-4:
            return
        axis = d / L
        ref = UP if abs(axis.z) < 0.92 else Vector((1.0, 0.0, 0.0))
        bx = axis.cross(ref).normalized()
        by = axis.cross(bx).normalized()
        r0, r1 = [], []
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            off = (bx * math.cos(a) + by * math.sin(a)) * radius
            r0.append(p0 + off)
            r1.append(p1 + off)
        for i in range(segs):
            j = (i + 1) % segs
            self.add_quad(r0[i], r0[j], r1[j], r1[i], [(0, 0), (1, 0), (1, 1), (0, 1)], mat_idx, smooth=True)

    def add_sign_board(self, post_base, u_dir, height_pole, w, h, uv_box, mat_pole, mat_sign, mat_back,
                       z_center=None, pole_offset=0.048, pole_radius=0.030, diamond_back=False):
        u = Vector((u_dir.x, u_dir.y, 0.0)).normalized()
        n = u.cross(UP).normalized()
        if z_center is None:
            self.add_cylinder(post_base - Vector((0, 0, 0.75)), pole_radius, height_pole + 0.75, mat_pole, segs=8)
            zc = height_pole - 0.5 * h
        else:
            zc = z_center
        c = post_base + Vector((0.0, 0.0, zc))
        u0, v0, u1, v1 = uv_box
        hw, hh = 0.5 * w, 0.5 * h
        off_f = float(pole_offset)
        off_b = off_f - 0.010
        self.add_obox(c, u, n, -0.045, 0.045, -0.025, off_b, -hh * 0.55, -hh * 0.40, mat_pole, uv=1.0)
        self.add_obox(c, u, n, -0.045, 0.045, -0.025, off_b, hh * 0.40, hh * 0.55, mat_pole, uv=1.0)
        self.add_quad(
            c - u * hw + n * off_f - UP * hh,
            c + u * hw + n * off_f - UP * hh,
            c + u * hw + n * off_f + UP * hh,
            c - u * hw + n * off_f + UP * hh,
            [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], mat_sign,
        )
        if diamond_back:
            self.add_quad(
                c + u * (hw * 0.94) + n * off_b,
                c + n * off_b - UP * (hh * 0.94),
                c - u * (hw * 0.94) + n * off_b,
                c + n * off_b + UP * (hh * 0.94),
                [(1, 0.5), (0.5, 0), (0, 0.5), (0.5, 1)], mat_back,
            )
        else:
            self.add_quad(
                c + u * hw + n * off_b - UP * hh,
                c - u * hw + n * off_b - UP * hh,
                c - u * hw + n * off_b + UP * hh,
                c + u * hw + n * off_b + UP * hh,
                [(0, 0), (1, 0), (1, 1), (0, 1)], mat_back,
            )

    def add_triangle_sign_board(self, post_base, u_dir, clear_h, w, h, uv_box, mat_pole, mat_sign, mat_back,
                                z_center=None, pole_offset=0.044, pole_radius=0.030):
        """
        Authentic German StVO triangular warning sign (e.g., Zeichen 136-10 Kinder):
          - Slim 0.06m diameter (r=0.030m) galvanized steel tubular post ending behind upper bracket
          - True triangular front face + white/galvanized aluminum triangular rear backing plate + 2 rear clamps!
        """
        u = Vector((u_dir.x, u_dir.y, 0.0)).normalized()
        n = u.cross(UP).normalized()
        if z_center is None:
            pole_top = clear_h + 0.72 * h
            self.add_cylinder(post_base - Vector((0, 0, 0.75)), pole_radius, pole_top + 0.75, mat_pole, segs=8)
            zc = clear_h + 0.5 * h
        else:
            zc = z_center
        c = post_base + Vector((0.0, 0.0, zc))
        u0, v0, u1, v1 = uv_box
        hw, hh = 0.5 * w, 0.5 * h
        off_f = float(pole_offset)
        off_b = off_f - 0.008
        # Two rear galvanized mounting clamps gripping the tubular post
        for z_cl in (-hh * 0.58, hh * 0.24):
            self.add_obox(c, u, n, -0.042, 0.042, -pole_radius * 0.85, off_b, z_cl - 0.028, z_cl + 0.028, mat_pole, uv=0.5)
        # Front UV quad mapped cleanly with alpha_clip rounded StVO triangle
        self.add_quad(
            c - u * hw + n * off_f - UP * hh,
            c + u * hw + n * off_f - UP * hh,
            c + u * hw + n * off_f + UP * hh,
            c - u * hw + n * off_f + UP * hh,
            [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], mat_sign,
        )
        # Matching chamfered triangular rear aluminum backing plate (0 square board sticking out behind triangle!)
        tb_bl = c - u * (hw * 0.93) + n * off_b - UP * (hh * 0.88)
        tb_br = c + u * (hw * 0.93) + n * off_b - UP * (hh * 0.88)
        tb_tr = c + u * (hw * 0.07) + n * off_b + UP * (hh * 0.86)
        tb_tl = c - u * (hw * 0.07) + n * off_b + UP * (hh * 0.86)
        self.add_quad(tb_br, tb_bl, tb_tl, tb_tr, [(0, 0), (1, 0), (0.55, 1), (0.45, 1)], mat_back)

    def to_object(self, name, materials):
        mesh = bpy.data.meshes.new(name + "_Mesh")
        self.bm.to_mesh(mesh)
        self.bm.free()
        for m in materials:
            mesh.materials.append(m)
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.collection.objects.link(obj)
        return obj


# ==============================================================================
# ORGANIC BOTANICAL HEDGES & ROUNDED SHRUB DOMES (ALPHA-MASK LEAF CARDS ON ALL CAPS!)
# ==============================================================================
def _leaf_card_needs_leg(fc, z_fn, cx_f=None, cy_f=None):
    """Return (needs_leg, leg_z_lo) if a leaf card's lowest vertex sits above exact ground
    sampled across its vertices, bbox corners and center (grounds slope-corner leaf floaters)."""
    vs_f = [v.co for v in fc.verts]
    if not vs_f:
        return False, 0.0
    if cx_f is None:
        cx_f = sum(v.x for v in vs_f) / len(vs_f)
    if cy_f is None:
        cy_f = sum(v.y for v in vs_f) / len(vs_f)
    z_min_f = min(v.z for v in vs_f)
    xs_f = [v.x for v in vs_f]
    ys_f = [v.y for v in vs_f]
    x0_f, x1_f = min(xs_f), max(xs_f)
    y0_f, y1_f = min(ys_f), max(ys_f)
    g_min = min(
        z_fn(sx, sy)
        for (sx, sy) in (
            (cx_f, cy_f), (x0_f, y0_f), (x1_f, y0_f), (x1_f, y1_f), (x0_f, y1_f),
        )
    )
    if z_min_f > g_min + 0.022:
        return True, g_min - 1.25
    return False, 0.0


def add_organic_trimmed_hedge_full(
    ab, p0_xy, p1_xy, z_fn,
    width=0.80, height=1.15, core_mat_idx=0, leaf_mat_idx=1,
    seed=1, leaf_card_size=0.50,
):
    """
    Compact overdraw-optimized alphaMode='MASK' botanical Formhecke (<= 4 leaf layers per station,
    0 opaque box cores): 1 vertical side card per side (2) + 1 perpendicular cross-blade (1) +
    1 tilted crown card (1). Every card is buried below local terrain so zero floaters occur.
    """
    dx = p1_xy[0] - p0_xy[0]
    dy = p1_xy[1] - p0_xy[1]
    L = math.hypot(dx, dy)
    if L < 0.18:
        return
    ux, uy = dx / L, dy / L
    nx, ny = -uy, ux
    U = Vector((ux, uy, 0.0))
    N = Vector((nx, ny, 0.0))
    rng = random.Random(seed + 9091)

    spacing = max(0.82, min(1.22, float(leaf_card_size) * 1.55))
    n_st = max(2, int(math.ceil(L / spacing)))
    hl = max(0.46, spacing * 0.60)
    w_half = 0.5 * float(width)

    def _card_corners(pos_c, cu, cv, hu, hv):
        return (
            pos_c - cu * hu - cv * hv,
            pos_c + cu * hu - cv * hv,
            pos_c + cu * hu + cv * hv,
            pos_c - cu * hu + cv * hv,
        )

    def _min_ground(cx, cy, du, dn):
        pts = [
            (cx, cy),
            (cx + ux * du, cy + uy * du), (cx - ux * du, cy - uy * du),
            (cx - uy * dn, cy + ux * dn), (cx + uy * dn, cy - ux * dn),
        ]
        # Include the card corners (diagonals) to avoid floaters on steep embankments
        for sx_u in (-1.0, 1.0):
            for sx_n in (-1.0, 1.0):
                pts.append((cx + ux * du * sx_u - uy * dn * sx_n,
                            cy + uy * du * sx_u + ux * dn * sx_n))
        return min(z_fn(px, py) for (px, py) in pts)

    # Stations distributed along the segment, kept slightly inside both ends so cards never
    # protrude past the safe asphalt envelope checked by safe_organic_hedge_run.
    stations = []
    inset = min(0.24 * L, hl * 0.42)
    for k in range(n_st + 1):
        t = k / float(n_st)
        s = inset + (L - 2.0 * inset) * t
        stations.append(s)
    # Ensure adjacent short chunks still meet: include interior stations only plus explicit end caps
    for k, s in enumerate(stations):
        cx = p0_xy[0] + ux * s
        cy = p0_xy[1] + uy * s
        gy = z_fn(cx, cy)
        mg = _min_ground(cx, cy, hl + 0.30, w_half + 0.25)
        z_bot = mg - 0.22

        # 1-2) One vertical leaf card per side (2 layers)
        for side in (-1.0, 1.0):
            lat = side * (w_half * 0.78)
            px = cx + nx * lat + ux * rng.uniform(-0.06, 0.06)
            py = cy + ny * lat + uy * rng.uniform(-0.06, 0.06)
            gy_c = z_fn(px, py)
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
            ab.add_quad(c0, c1, c2, c3, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], leaf_mat_idx)

        # 3) One perpendicular cross-blade for solid leafy volume (1 layer)
        top_x = gy + height * rng.uniform(0.94, 1.06)
        bot_x = min(z_bot, mg - 0.18)
        hh_x = max(0.46, top_x - bot_x)
        yaw_x = math.pi * 0.5 + rng.uniform(-0.14, 0.14)
        cu_x = (U * math.cos(yaw_x) + N * math.sin(yaw_x)).normalized()
        cv_x = (UP + U * rng.uniform(-0.04, 0.04)).normalized()
        pos_x = Vector((cx, cy, bot_x + 0.5 * hh_x))
        hu_x = max(0.34, w_half * 1.00)
        hv_x = 0.5 * hh_x + 0.02
        x0, x1, x2, x3 = _card_corners(pos_x, cu_x, cv_x, hu_x, hv_x)
        ab.add_quad(x0, x1, x2, x3, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], leaf_mat_idx)

        # 4) One tilted crown card closing the top ridge (1 layer)
        px_c = cx + nx * rng.uniform(-0.06, 0.06) + ux * rng.uniform(-0.06, 0.06)
        py_c = cy + ny * rng.uniform(-0.06, 0.06) + uy * rng.uniform(-0.06, 0.06)
        gy_cr = z_fn(px_c, py_c)
        pos_cr = Vector((px_c, py_c, gy_cr + height * rng.uniform(0.92, 0.98)))
        yaw_t = rng.uniform(0.0, math.tau)
        tilt_t = rng.uniform(-0.16, 0.16)
        cyw, syw = math.cos(yaw_t), math.sin(yaw_t)
        ct, st_ = math.cos(tilt_t), math.sin(tilt_t)
        cu_t = Vector((cyw * ct, syw * ct, st_)).normalized()
        cv_t = Vector((-syw * 0.24, cyw * 0.24, 0.97)).normalized()
        hu_t = max(0.52, spacing * 0.60)
        hv_t = max(0.34, w_half * 1.00)
        c0, c1, c2, c3 = _card_corners(pos_cr, cu_t, cv_t, hu_t, hv_t)
        ab.add_quad(c0, c1, c2, c3, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], leaf_mat_idx)

    # End caps: one vertical card per end (spanning full width) so ends never look hollow
    for end_pt, sgn in ((p0_xy, -1.0), (p1_xy, +1.0)):
        ex, ey = end_pt[0], end_pt[1]
        g_e = z_fn(ex, ey)
        m_e = _min_ground(ex, ey, hl + 0.25, w_half + 0.25)
        b_e = m_e - 0.22
        t_e = g_e + height * rng.uniform(0.90, 1.02)
        hh_e = max(0.42, t_e - b_e)
        yaw_e = rng.uniform(-0.22, 0.22)
        cu_e = (N * math.cos(yaw_e) + U * math.sin(yaw_e)).normalized()
        cv_e = (UP + U * (sgn * rng.uniform(-0.05, 0.05))).normalized()
        pos_e = Vector((ex, ey, b_e + 0.5 * hh_e)) + U * (sgn * 0.03)
        hu_e = max(0.30, w_half * 0.86)
        hv_e = 0.5 * hh_e + 0.02
        c0, c1, c2, c3 = _card_corners(pos_e, cu_e, cv_e, hu_e, hv_e)
        ab.add_quad(c0, c1, c2, c3, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], leaf_mat_idx)


def add_organic_shrub_dome(
    ab, center_xy, u_dir, rx, ry, height, z_fn,
    core_mat_idx, leaf_mat_idx, seed=42, card_size=0.48, natural_wild=False,
):
    """
    Overdraw-optimized organic multi-lobe shrub: pure double-sided alphaMode='MASK' botanical
    leaf cards ONLY (0 opaque core geometry): 2-3 internal cross-plane cards for opacity,
    2 grounded outer leaf-card rings + 1 tilted crown card per lobe.
    """
    cx, cy = center_xy
    z0 = z_fn(cx, cy)
    u = Vector((u_dir.x, u_dir.y, 0.0)).normalized()
    n = u.cross(UP).normalized()
    c_base = Vector((cx, cy, z0))
    rng = random.Random(seed + 4177)

    def _env_ground(px, py, du, dv):
        pts = [
            (px, py),
            (px + u.x * du + n.x * dv, py + u.y * du + n.y * dv),
            (px - u.x * du + n.x * dv, py - u.y * du + n.y * dv),
            (px + u.x * du - n.x * dv, py + u.y * du - n.y * dv),
            (px - u.x * du - n.x * dv, py - u.y * du - n.y * dv),
        ]
        return min(z_fn(qx, qy) for (qx, qy) in pts)

    mg = _env_ground(cx, cy, rx * 0.95 + 0.25, ry * 0.95 + 0.25)

    # Internal alpha-MASK cross-plane cards (replace old opaque inner dome core)
    n_int = 2 if not natural_wild else 3
    int_bot = mg - 0.16
    int_top = z0 + height * 0.92
    int_hh = max(0.35, int_top - int_bot)
    for ci in range(n_int):
        ang_c = (ci * math.pi / float(n_int)) + rng.uniform(-0.22, 0.22)
        cu_c = (u * math.cos(ang_c) + n * math.sin(ang_c)).normalized()
        cv_c = (UP + (u * rng.uniform(-0.10, 0.10) + n * rng.uniform(-0.10, 0.10))).normalized()
        off_u = rng.uniform(-0.16, 0.16) * rx
        off_v = rng.uniform(-0.16, 0.16) * ry
        pos_c = c_base + u * off_u + n * off_v + UP * (int_bot + 0.5 * int_hh - z0)
        hu_c = max(0.30, min(rx, ry) * rng.uniform(0.72, 0.92))
        hv_c = 0.5 * int_hh * rng.uniform(0.90, 1.0)
        ab.add_quad(
            pos_c - cu_c * hu_c - cv_c * hv_c, pos_c + cu_c * hu_c - cv_c * hv_c,
            pos_c + cu_c * hu_c + cv_c * hv_c, pos_c - cu_c * hu_c + cv_c * hv_c,
            [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], leaf_mat_idx,
        )

    # Build 1 trimmed dome OR 3 overlapping organic lobes for natural_wild asymmetrical shrubs
    lobes = [(0.0, 0.0, 1.0, 1.0, 1.0)]
    if natural_wild:
        n_lob = 2
        lobes = []
        for li in range(n_lob):
            az_l = 2.0 * math.pi * (li + rng.uniform(-0.25, 0.25)) / n_lob
            dist_l = rng.uniform(0.24, 0.44)
            lx = math.cos(az_l) * dist_l * rx
            ly = math.sin(az_l) * dist_l * ry
            lrx = rng.uniform(0.58, 0.82)
            lry = rng.uniform(0.58, 0.82)
            lh = rng.uniform(0.72, 1.10) * (1.0 if li % 2 == 0 else 0.78)
            lobes.append((lx, ly, lrx, lry, lh))
        lobes.append((rng.uniform(-0.12, 0.12) * rx, rng.uniform(-0.12, 0.12) * ry, 0.74, 0.74, 1.06))

    Z = UP
    for (l_ox, l_oy, l_rx_s, l_ry_s, l_h_s) in lobes:
        l_rx = rx * l_rx_s
        l_ry = ry * l_ry_s
        l_h = height * l_h_s
        lc = c_base + u * l_ox + n * l_oy
        rings = [
            (0.20, 0.96, max(4, int(round(1.25 * math.pi * 0.5 * (l_rx + l_ry) / (card_size * 1.30))))),
            (0.62, 0.80, max(3, int(round(1.00 * math.pi * 0.5 * (l_rx + l_ry) / (card_size * 1.38))))),
        ]
        for ir, (z_fac, r_fac, n_cards) in enumerate(rings):
            a0 = rng.uniform(0.0, math.tau)
            for k in range(n_cards):
                ang = a0 + math.tau * k / n_cards + rng.uniform(-0.24, 0.24)
                jr = rng.uniform(0.76, 1.04)
                dx = l_rx * r_fac * jr * math.cos(ang)
                dy = l_ry * r_fac * jr * math.sin(ang)
                dz = l_h * (z_fac + rng.uniform(-0.08, 0.09))
                pos = lc + u * dx + n * dy + UP * max(0.06, dz)
                out_n = (u * (math.cos(ang) / max(0.2, l_rx)) + n * (math.sin(ang) / max(0.2, l_ry)) + UP * (z_fac * 0.70 + 0.12)).normalized()
                ref = Z if abs(out_n.z) < 0.90 else u
                cu = ref.cross(out_n).normalized()
                cv = out_n.cross(cu).normalized()
                roll = rng.uniform(-0.55, 0.55)
                cu2 = (cu * math.cos(roll) + cv * math.sin(roll)).normalized()
                cv2 = (cv * math.cos(roll) - cu * math.sin(roll)).normalized()
                hs = card_size * rng.uniform(0.78, 0.98)
                corners = (
                    pos - cu2 * hs - cv2 * hs,
                    pos + cu2 * hs - cv2 * hs,
                    pos + cu2 * hs + cv2 * hs,
                    pos - cu2 * hs + cv2 * hs,
                )
                # Ground bottom ring cards so their lowest vertex sits below terrain (zero floaters)
                if ir == 0:
                    z_min_card = min(p.z for p in corners)
                    z_floor = mg - 0.22
                    if z_min_card > z_floor:
                        shift = UP * (z_floor - z_min_card)
                        corners = tuple(p + shift for p in corners)
                ab.add_quad(
                    corners[0], corners[1], corners[2], corners[3],
                    [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], leaf_mat_idx,
                )
        # 1 tilted crown card per lobe
        ang_cr = rng.uniform(0.0, math.tau)
        pos_cr = lc + u * (rng.uniform(-0.18, 0.18) * l_rx) + n * (rng.uniform(-0.18, 0.18) * l_ry) + UP * (l_h * rng.uniform(0.84, 0.96))
        cu_cr = Vector((math.cos(ang_cr), math.sin(ang_cr), rng.uniform(-0.30, 0.30))).normalized()
        cv_cr = Vector((-math.sin(ang_cr), math.cos(ang_cr), rng.uniform(-0.30, 0.30))).normalized()
        hs_cr = card_size * rng.uniform(0.80, 0.98)
        ab.add_quad(
            pos_cr - cu_cr * hs_cr - cv_cr * hs_cr, pos_cr + cu_cr * hs_cr - cv_cr * hs_cr,
            pos_cr + cu_cr * hs_cr + cv_cr * hs_cr, pos_cr - cu_cr * hs_cr + cv_cr * hs_cr,
            [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], leaf_mat_idx,
        )


def add_airy_plum_shrub(
    ab, center_xy, u_dir, rx, ry, height, z_fn,
    bark_mat_idx, plum_leaf_mat_idx, seed=8279,
):
    """
    Full low-branching multi-stem dark burgundy-plum ornamental shrub (Blutpflaume), with
    reduced overdraw (~40 leaf cards/shrub, <= 3 layers at crown) while keeping visible woody stems.
    """
    cx, cy = center_xy
    z0 = z_fn(cx, cy)
    u = Vector((u_dir.x, u_dir.y, 0.0)).normalized()
    n = u.cross(UP).normalized()
    c_base = Vector((cx, cy, z0))
    rng = random.Random(seed)

    n_stems = 7
    branch_tips = []
    for si in range(n_stems):
        az = 2.0 * math.pi * (si + rng.uniform(-0.18, 0.18)) / n_stems
        ca, sa = math.cos(az), math.sin(az)
        p_b0 = c_base + u * (0.15 * ca) + n * (0.13 * sa) - UP * 0.06
        p_skirt = c_base + u * (rx * 0.52 * ca) + n * (ry * 0.52 * sa) + UP * (height * rng.uniform(0.16, 0.28))
        p_low = c_base + u * (rx * 0.72 * ca) + n * (ry * 0.72 * sa) + UP * (height * rng.uniform(0.32, 0.46))
        h_mid = height * rng.uniform(0.50, 0.68)
        p_mid = c_base + u * (rx * 0.84 * ca) + n * (ry * 0.84 * sa) + UP * h_mid
        h_top = height * rng.uniform(0.78, 1.00)
        spread = rng.uniform(0.66, 0.96)
        p_top = c_base + u * (rx * spread * ca) + n * (ry * spread * sa) + UP * h_top
        ab.add_tube(p_b0, p_low, 0.028, bark_mat_idx, segs=5)
        ab.add_tube(p_low, p_mid, 0.020, bark_mat_idx, segs=5)
        ab.add_tube(p_mid, p_top, 0.013, bark_mat_idx, segs=4)
        branch_tips.append((p_skirt, 0.86, 1))
        branch_tips.append((p_low, 0.94, 1))
        branch_tips.append((p_mid, 1.00, 2))
        branch_tips.append((p_top, 0.88, 1))

        az2 = az + rng.uniform(-0.62, 0.62)
        ca2, sa2 = math.cos(az2), math.sin(az2)
        p_side = c_base + u * (rx * rng.uniform(0.62, 0.98) * ca2) + n * (ry * rng.uniform(0.62, 0.98) * sa2) + UP * (height * rng.uniform(0.36, 0.82))
        ab.add_tube(p_low, p_side, 0.014, bark_mat_idx, segs=4)
        branch_tips.append((p_side, 0.90, 1))

    for zi_f, ang_f in ((0.28, 0.4), (0.52, 2.7), (0.76, 4.5), (0.92, 1.2)):
        rad_i = (1.0 - zi_f * 0.55) * 0.44
        pt_int = c_base + u * (rx * rad_i * math.cos(ang_f)) + n * (ry * rad_i * math.sin(ang_f)) + UP * (height * zi_f)
        branch_tips.append((pt_int, 0.94, 1))

    for idx_t, (pt_b, scl_b, n_cards) in enumerate(branch_tips):
        for kc in range(n_cards):
            yaw = rng.uniform(0.0, 2.0 * math.pi)
            pitch_from_vert = math.radians(rng.uniform(32.0, 72.0))
            roll = rng.uniform(-0.70, 0.70)
            rad_dir = (u * math.cos(yaw) + n * math.sin(yaw)).normalized()
            tan_dir = (-u * math.sin(yaw) + n * math.cos(yaw)).normalized()
            cnrm = (UP * math.sin(pitch_from_vert) + rad_dir * math.cos(pitch_from_vert)).normalized()
            cu0 = tan_dir
            cv0 = cnrm.cross(cu0).normalized()
            cr, sr = math.cos(roll), math.sin(roll)
            cu = (cu0 * cr + cv0 * sr).normalized()
            cv = (-cu0 * sr + cv0 * cr).normalized()
            hs = 0.70 * scl_b * rng.uniform(0.84, 1.12)
            pos = (
                pt_b
                + u * rng.uniform(-0.20, 0.20)
                + n * rng.uniform(-0.20, 0.20)
                + UP * rng.uniform(-0.18, 0.12)
            )
            ab.add_quad(
                pos - cu * hs - cv * hs * 0.92,
                pos + cu * hs - cv * hs * 0.92,
                pos + cu * hs + cv * hs * 0.98,
                pos - cu * hs + cv * hs * 0.98,
                [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], plum_leaf_mat_idx,
            )


def add_parked_car_3d(
    ab, wx, wz, yaw_deg, body_kind, body_mat, M, surf_y_fn, ag, anc_x, anc_z, anc_y,
    coll_boxes=None, car_id=None, van_stripe=False,
):
    """
    Sculpted, smooth multi-part European passenger vehicle (compact hatchback/sedan, estate/wagon,
    or VW T5/T6-style panel/passenger van) built from organic multi-station bevelled loft rings.
    Features: curved hood & sloped windshield/pillars, recessed wheel-arch pockets, closed dark
    underbody, 4 flush-seated cylindrical tires with alloy rims, front/rear bumpers & dark air dams,
    grille bars, non-emissive headlights/taillights, EU plate decals, side mirrors, and optional
    subtle silver side graphic stripe on vans. Strictly 0 road_hits and 0 sacred keep-out overlap.
    """
    if body_kind == "van":
        L, W, H = 4.88, 1.90, 1.96
        # (x, hwb, hwl, hwm, hwt, zb, zl, zm, zt)
        secs = [
            (-2.44, 0.80, 0.87, 0.90, 0.78, 0.26, 0.56, 0.80, 1.18),
            (-2.30, 0.88, 0.94, 0.96, 0.84, 0.20, 0.54, 0.82, 1.82),
            (-1.20, 0.90, 0.95, 0.96, 0.85, 0.19, 0.54, 0.84, 1.95),
            ( 0.25, 0.90, 0.95, 0.96, 0.85, 0.19, 0.54, 0.84, 1.96),
            ( 1.02, 0.90, 0.95, 0.94, 0.83, 0.19, 0.54, 0.82, 1.90),
            ( 1.54, 0.89, 0.94, 0.92, 0.82, 0.20, 0.54, 0.78, 1.16),
            ( 2.26, 0.85, 0.90, 0.88, 0.78, 0.22, 0.54, 0.74, 0.96),
            ( 2.44, 0.74, 0.82, 0.80, 0.72, 0.26, 0.52, 0.70, 0.84),
        ]
        wheel_xs = (1.46, -1.42)
        r_tire = 0.345
        cab_x_rear, cab_x_front = -2.24, 0.98
        ws_bot_x, ws_top_x = 1.42, 0.62
        cab_z_belt, cab_z_roof = 1.14, 1.88
        side_win_spans = ((-2.08, -1.06), (-0.96, 0.08), (0.18, 1.02))
        rear_win = (-2.42, -2.30, -2.22, -2.20)
    elif body_kind == "estate":
        L, W, H = 4.62, 1.80, 1.48
        secs = [
            (-2.31, 0.75, 0.82, 0.85, 0.73, 0.24, 0.52, 0.74, 1.02),
            (-2.12, 0.83, 0.89, 0.90, 0.77, 0.19, 0.50, 0.76, 1.36),
            (-1.05, 0.84, 0.90, 0.91, 0.78, 0.18, 0.50, 0.78, 1.45),
            ( 0.20, 0.84, 0.90, 0.91, 0.78, 0.18, 0.50, 0.78, 1.47),
            ( 0.98, 0.83, 0.89, 0.88, 0.76, 0.18, 0.50, 0.76, 1.38),
            ( 1.48, 0.82, 0.88, 0.85, 0.75, 0.19, 0.50, 0.72, 0.96),
            ( 2.10, 0.78, 0.85, 0.82, 0.71, 0.20, 0.50, 0.68, 0.84),
            ( 2.31, 0.68, 0.76, 0.74, 0.65, 0.24, 0.48, 0.64, 0.72),
        ]
        wheel_xs = (1.38, -1.34)
        r_tire = 0.315
        cab_x_rear, cab_x_front = -2.16, 0.96
        ws_bot_x, ws_top_x = 1.42, 0.72
        cab_z_belt, cab_z_roof = 0.94, 1.40
        side_win_spans = ((-1.92, -1.04), (-0.94, -0.10), (0.02, 0.88))
        rear_win = (-2.28, -2.12, -2.14, -1.76)
    else:  # sedan / compact hatchback
        L, W, H = 4.46, 1.78, 1.45
        secs = [
            (-2.23, 0.73, 0.80, 0.83, 0.71, 0.24, 0.50, 0.72, 0.94),
            (-1.86, 0.82, 0.88, 0.89, 0.75, 0.19, 0.48, 0.74, 1.00),
            (-1.48, 0.83, 0.89, 0.90, 0.77, 0.18, 0.48, 0.76, 1.38),
            (-0.60, 0.84, 0.90, 0.91, 0.78, 0.18, 0.48, 0.78, 1.44),
            ( 0.30, 0.84, 0.90, 0.91, 0.78, 0.18, 0.48, 0.78, 1.43),
            ( 1.02, 0.83, 0.89, 0.87, 0.75, 0.18, 0.48, 0.75, 0.95),
            ( 1.82, 0.79, 0.86, 0.83, 0.71, 0.19, 0.48, 0.70, 0.82),
            ( 2.23, 0.68, 0.76, 0.74, 0.64, 0.24, 0.46, 0.64, 0.70),
        ]
        wheel_xs = (1.32, -1.32)
        r_tire = 0.310
        cab_x_rear, cab_x_front = -1.55, 0.98
        ws_bot_x, ws_top_x = 1.30, 0.56
        cab_z_belt, cab_z_roof = 0.93, 1.37
        side_win_spans = ((-1.38, -0.26), (-0.10, 0.86))
        rear_win = (-1.62, -1.44, -1.48, -1.08)

    rad = math.radians(yaw_deg)
    ux_w, uz_w = math.cos(rad), math.sin(rad)
    nx_w, nz_w = -uz_w, ux_w

    # Hard safety check across dense footprint + overhang margin: NEVER emit if near GM_ASPHALT or sacred keep-out!
    for s1 in (-0.54, -0.27, 0.0, 0.27, 0.54):
        for s2 in (-0.56, 0.0, 0.56):
            px = wx + (s1 * L) * ux_w + (s2 * W) * nx_w
            pz = wz + (s1 * L) * uz_w + (s2 * W) * nz_w
            if in_sacred_keepout(px, pz) or ag.hit(px, pz, pad_m=0.08):
                return False

    # Tires bottom sits at local z=0.000 => place base_y DEAD-ON (+3mm) ON TOP of the modeled paving/lay-by surface!
    by = surf_y_fn(wx, wz) + 0.003
    c = w2l(wx, wz, by, anc_x, anc_z, anc_y)
    u = Vector((ux_w, -uz_w, 0.0)).normalized()
    n = u.cross(UP).normalized()
    hw = 0.5 * W

    def pt(x, y, z):
        return c + u * x + n * y + UP * z

    def q_out(p0, p1, p2, p3, want_dir, mat_i, smooth_f=False):
        nrm = (p1 - p0).cross(p2 - p0)
        if nrm.dot(want_dir) < 0.0:
            p0, p1, p2, p3 = p0, p3, p2, p1
        return ab.add_quad(p0, p1, p2, p3, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], mat_i, smooth=smooth_f)

    def cap_out(pts_list, want_dir, mat_i):
        if len(pts_list) < 3:
            return None
        nrm = (pts_list[1] - pts_list[0]).cross(pts_list[2] - pts_list[0])
        return ab.add_poly_cap(pts_list, mat_i, flip=(nrm.dot(want_dir) < 0.0), uv_scale=1.0)

    # 1. Smooth 9-vertex bevelled longitudinal loft shell (curved hood, sloped windshield/roof, rounded flanks)
    rings = []
    for (lx, hwb, hwl, hwm, hwt, zb, zl, zm, zt) in secs:
        ring = [
            pt(lx, -hwb, zb),
            pt(lx,  hwb, zb),
            pt(lx,  hwl, zl),
            pt(lx,  hwm, zm),
            pt(lx,  hwt, zt),
            pt(lx,  0.0, zt + 0.045),
            pt(lx, -hwt, zt),
            pt(lx, -hwm, zm),
            pt(lx, -hwl, zl),
        ]
        rings.append((lx, hwb, hwl, hwm, hwt, zb, zl, zm, zt, ring))

    np_r = 9
    for i in range(len(rings) - 1):
        r0 = rings[i][9]
        r1 = rings[i + 1][9]
        xm = 0.5 * (rings[i][0] + rings[i + 1][0])
        zm_mid = 0.5 * (rings[i][7] + rings[i + 1][7])
        for j in range(np_r):
            jn = (j + 1) % np_r
            is_floor = (j == 0)
            mat_f = M["CAR_TIRE"] if is_floor else body_mat
            p00, p01, p11, p10 = r0[j], r0[jn], r1[jn], r1[j]
            cen = (p00 + p01 + p11 + p10) * 0.25
            # Reference outward vector from local axis center at (xm, 0, zm_mid)
            ref_pt = pt(xm, 0.0, zm_mid) if not is_floor else pt(xm, 0.0, 0.0)
            ref_dir = (cen - ref_pt)
            if is_floor:
                ref_dir = -UP
            nrm = (p01 - p00).cross(p11 - p00)
            if nrm.dot(ref_dir) < 0.0:
                p00, p01, p11, p10 = p00, p10, p11, p01
            ab.add_quad(p00, p01, p11, p10, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_f, smooth=(not is_floor))
    # Front (+u) and rear (-u) sculpted end caps
    cap_out(rings[-1][9], u, body_mat)
    cap_out(rings[0][9], -u, body_mat)

    # 2. Dark sculpted front & rear bumper assemblies (upper body-colored bumper + dark lower air dam + silver strip)
    x_f = secs[-1][0]
    x_r = secs[0][0]
    ab.add_obox(c, u, n, x_f - 0.10, x_f + 0.065, -hw * 0.86, hw * 0.86, 0.24, 0.78, body_mat, uv=1.0)
    ab.add_obox(c, u, n, x_f - 0.06, x_f + 0.085, -hw * 0.84, hw * 0.84, 0.16, 0.32, M["CAR_TIRE"], uv=0.8)
    ab.add_obox(c, u, n, x_f + 0.02, x_f + 0.072, -0.44, 0.44, 0.52, 0.58, M["CAR_ALU_RIM"], uv=0.6)
    ab.add_obox(c, u, n, x_r - 0.065, x_r + 0.10, -hw * 0.86, hw * 0.86, 0.24, 0.82, body_mat, uv=1.0)
    ab.add_obox(c, u, n, x_r - 0.085, x_r + 0.06, -hw * 0.84, hw * 0.84, 0.16, 0.31, M["CAR_TIRE"], uv=0.8)
    ab.add_obox(c, u, n, x_r - 0.072, x_r - 0.02, -0.44, 0.44, 0.54, 0.60, M["CAR_ALU_RIM"], uv=0.6)
    # Dark rocker sill strake + undertray
    ab.add_obox(c, u, n, x_r + 0.14, x_f - 0.14, -hw * 0.91, hw * 0.91, 0.17, 0.25, M["CAR_TIRE"], uv=1.0)
    q_out(pt(x_r, -hw * 0.88, 0.19), pt(x_f, -hw * 0.88, 0.19), pt(x_f, hw * 0.88, 0.19), pt(x_r, hw * 0.88, 0.19), -UP, M["CAR_TIRE"])

    # 3. Front grille (dark recessed trapezoid + horizontal silver slats) & clear headlights
    x_g = x_f + 0.068
    z_gr0 = 0.50 if body_kind != "van" else 0.56
    z_gr1 = 0.78 if body_kind != "van" else 0.94
    ab.add_obox(c, u, n, x_f + 0.03, x_g, -0.48, 0.48, z_gr0, z_gr1, M["CAR_TIRE"], uv=0.6)
    for gk in range(3):
        zg = z_gr0 + (z_gr1 - z_gr0) * (0.25 + 0.25 * gk)
        ab.add_obox(c, u, n, x_g - 0.008, x_g + 0.016, -0.42, 0.42, zg - 0.016, zg + 0.016, M["CAR_ALU_RIM"], uv=0.5)
    # Wrap-around headlamp lenses (non-emissive bright silver-white)
    z_hl0 = z_gr1 - 0.02
    z_hl1 = z_gr1 + 0.14
    for sy_l in (-1.0, 1.0):
        y_la, y_lb = sorted((sy_l * 0.49, sy_l * (hw * 0.84)))
        ab.add_obox(c, u, n, x_f - 0.02, x_f + 0.072, y_la, y_lb, z_hl0, z_hl1, M["CAR_HEADLIGHT"], uv=0.4)
        # Wrap-around red taillight clusters
        z_tl0 = 0.84 if body_kind != "van" else 0.86
        z_tl1 = z_tl0 + 0.20
        ab.add_obox(c, u, n, x_r - 0.074, x_r + 0.025, y_la, y_lb, z_tl0, z_tl1, M["CAR_TAIL"], uv=0.4)

    # 4. EU white license plates front & rear
    # License plate decals omitted as separate boxes (kept clean welded body silhouette)

    # 5. Dark tinted glass: raked windshield, rear hatch window, split side windows with B/C pillars
    hw_wb = 0.82
    hw_wt = 0.76 if body_kind == "van" else 0.69
    # Windshield
    q_out(
        pt(ws_bot_x + 0.028, -hw_wb, cab_z_belt + 0.03),
        pt(ws_bot_x + 0.028,  hw_wb, cab_z_belt + 0.03),
        pt(ws_top_x + 0.028,  hw_wt, cab_z_roof - 0.04),
        pt(ws_top_x + 0.028, -hw_wt, cab_z_roof - 0.04),
        u + UP * 0.8, M["CAR_GLASS"],
    )
    # Rear window / tailgate glass
    rx0, rx1, rx2, rx3 = rear_win
    q_out(
        pt(rx1 - 0.024,  hw_wb * 0.92, cab_z_belt + 0.04),
        pt(rx1 - 0.024, -hw_wb * 0.92, cab_z_belt + 0.04),
        pt(rx3 - 0.024, -hw_wt * 0.94, cab_z_roof - 0.04),
        pt(rx3 - 0.024,  hw_wt * 0.94, cab_z_roof - 0.04),
        -u + UP * 0.4, M["CAR_GLASS"],
    )
    # Side window bays tucked cleanly on the upper flank plane + dark tinted glass
    y_gb_low = hw * 0.945
    y_gb_hi = hw * 0.815
    for sy_s in (-1.0, 1.0):
        n_side = n * sy_s
        for xs0, xs1 in side_win_spans:
            q_out(
                pt(xs0, sy_s * (y_gb_low + 0.015), cab_z_belt + 0.04),
                pt(xs1, sy_s * (y_gb_low + 0.015), cab_z_belt + 0.04),
                pt(xs1 - 0.05, sy_s * (y_gb_hi + 0.015), cab_z_roof - 0.05),
                pt(xs0 + 0.05, sy_s * (y_gb_hi + 0.015), cab_z_roof - 0.05),
                n_side, M["CAR_GLASS"],
            )
        # Subtle chrome window sill trim line along beltline
        ab.add_obox(c, u, n, cab_x_rear + 0.08, cab_x_front - 0.06,
                    sy_s * (y_gb_low - 0.01), sy_s * (y_gb_low + 0.025),
                    cab_z_belt + 0.015, cab_z_belt + 0.055, M["CAR_ALU_RIM"], uv=0.5)

    # Optional subtle silver side graphic stripe on the dark blue van
    if van_stripe:
        for sy_s in (-1.0, 1.0):
            ab.add_obox(c, u, n, x_r + 0.42, x_f - 0.48,
                        sy_s * (hw * 0.905), sy_s * (hw * 0.925),
                        0.88, 0.98, M["CAR_VAN_STRIPE"], uv=0.5)

    # 6. Side mirrors on short stalks + roof antenna + subtle wheel-arch dark trim pockets
    for sgn_y in (-1.0, 1.0):
        xm = ws_bot_x - 0.34
        ym0, ym1 = sorted((sgn_y * (hw * 0.92), sgn_y * (hw + 0.14)))
        ab.add_obox(c, u, n, xm - 0.10, xm + 0.06, ym0, ym1, cab_z_belt + 0.04, cab_z_belt + 0.16, body_mat, uv=0.5)
        ab.add_obox(c, u, n, xm - 0.085, xm + 0.02, ym1 - 0.02 if sgn_y > 0 else ym0, ym0 + 0.02 if sgn_y > 0 else ym1,
                    cab_z_belt + 0.055, cab_z_belt + 0.145, M["CAR_GLASS"], uv=0.4)
    # Subtle dark wheel-arch relief rings on both sides (reads as recessed wheel wells!)
    for wx_o in wheel_xs:
        for sgn_w in (-1.0, 1.0):
            y_arch_in = sgn_w * (hw - 0.01)
            y_arch_out = sgn_w * (hw + 0.014)
            r_arch_o = r_tire + 0.075
            r_arch_i = r_tire + 0.008
            nseg_a = 10
            for ia in range(nseg_a):
                a0 = math.pi * (0.08 + 0.84 * ia / nseg_a)
                a1 = math.pi * (0.08 + 0.84 * (ia + 1) / nseg_a)
                c0, s0 = math.cos(a0), math.sin(a0)
                c1, s1 = math.cos(a1), math.sin(a1)
                # Arch inner wall (faces slightly inward/downward) & outer lip
                q_out(
                    pt(wx_o + r_arch_o * c0, y_arch_out, r_tire + r_arch_o * s0),
                    pt(wx_o + r_arch_o * c1, y_arch_out, r_tire + r_arch_o * s1),
                    pt(wx_o + r_arch_i * c1, y_arch_out, r_tire + r_arch_i * s1),
                    pt(wx_o + r_arch_i * c0, y_arch_out, r_tire + r_arch_i * s0),
                    n * sgn_w, M["CAR_TIRE"],
                )
                q_out(
                    pt(wx_o + r_arch_o * c0, y_arch_in, r_tire + r_arch_o * s0),
                    pt(wx_o + r_arch_o * c1, y_arch_in, r_tire + r_arch_o * s1),
                    pt(wx_o + r_arch_o * c1, y_arch_out, r_tire + r_arch_o * s1),
                    pt(wx_o + r_arch_o * c0, y_arch_out, r_tire + r_arch_o * s0),
                    u * (-s0) + UP * c0, M["CAR_TIRE"],
                )

    # 7. Four cylindrical 14-segment tires with recessed alloy rim barrels, 5-spoke/dish silver alloy wheels seated flush at z=0!
    r_rim_in = 0.155 if body_kind == "van" else 0.145
    for wx_o in wheel_xs:
        for sgn_w in (-1.0, 1.0):
            y_in = sgn_w * (hw - 0.25)
            y_out = sgn_w * (hw - 0.015)
            y_rim = y_out - sgn_w * 0.045
            segs_w = 14
            r_in, r_out, r_rim_o, r_rim_i, rim_hub = [], [], [], [], []
            for i_w in range(segs_w):
                a_w = 2.0 * math.pi * i_w / segs_w
                ca_w, sa_w = math.cos(a_w), math.sin(a_w)
                r_in.append(pt(wx_o + r_tire * ca_w, y_in, r_tire + r_tire * sa_w))
                r_out.append(pt(wx_o + r_tire * ca_w, y_out, r_tire + r_tire * sa_w))
                r_rim_o.append(pt(wx_o + r_rim_in * ca_w, y_out, r_tire + r_rim_in * sa_w))
                r_rim_i.append(pt(wx_o + r_rim_in * ca_w, y_rim, r_tire + r_rim_in * sa_w))
                rim_hub.append(pt(wx_o + 0.055 * ca_w, y_rim - sgn_w * 0.012, r_tire + 0.055 * sa_w))
            for i_w in range(segs_w):
                j_w = (i_w + 1) % segs_w
                a_mid = 2.0 * math.pi * (i_w + 0.5) / segs_w
                rad_out = u * math.cos(a_mid) + UP * math.sin(a_mid)
                # Tread band
                q_out(r_in[i_w], r_in[j_w], r_out[j_w], r_out[i_w], rad_out, M["CAR_TIRE"], smooth_f=True)
                # Outer tire sidewall annulus (tire outer face minus rim hole)
                q_out(r_out[i_w], r_out[j_w], r_rim_o[j_w], r_rim_o[i_w], n * sgn_w, M["CAR_TIRE"], smooth_f=True)
                # Alloy rim recess wall (barrel depth)
                q_out(r_rim_o[i_w], r_rim_o[j_w], r_rim_i[j_w], r_rim_i[i_w], -rad_out, M["CAR_ALU_RIM"], smooth_f=True)
                # Alloy wheel face annulus
                q_out(r_rim_i[i_w], r_rim_i[j_w], rim_hub[j_w], rim_hub[i_w], n * sgn_w, M["CAR_ALU_RIM"])
            cap_out(r_in, -n * sgn_w, M["CAR_TIRE"])
            cap_out(rim_hub, n * sgn_w, M["CAR_ALU_RIM"])

    if coll_boxes is not None and car_id is not None:
        coll_boxes.append({
            "id": car_id, "kind": "parked_car",
            "cx": round(wx, 2), "cz": round(wz, 2),
            "length": round(L, 2), "width": round(W, 2),
            "yawDeg": round(yaw_deg, 1), "baseY": round(by, 2), "height": round(H, 2),
        })
    return True


# ==============================================================================
# REAL POLY HAVEN & CALIBRATED PBR MATERIAL PALETTES (<= 3.45 MiB PER GLB!)
# ==============================================================================
def _clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def _make_solid(name, rgb, roughness=0.70, metallic=0.0, spec=0.32):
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


def _make_local_img(name, filepath, roughness=0.50, metallic=0.10, spec=0.36, alpha_clip=False):
    mat = bpy.data.materials.new(name)
    mat.use_backface_culling = not alpha_clip
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    bsdf = nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 0.0

    tex = nodes.new("ShaderNodeTexImage")
    img = bpy.data.images.load(filepath, check_existing=True)
    tex.image = img
    links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    if alpha_clip:
        ath = nodes.new("ShaderNodeMath")
        ath.operation = "GREATER_THAN"
        ath.inputs[1].default_value = 0.45
        links.new(tex.outputs["Alpha"], ath.inputs[0])
        links.new(ath.outputs["Value"], bsdf.inputs["Alpha"])
        if hasattr(mat, "blend_method"):
            mat.blend_method = "CLIP"
        if hasattr(mat, "alpha_threshold"):
            mat.alpha_threshold = 0.45
    return mat


def _pbr(name, diff, nor=None, rough=None, factor=(1.0, 1.0, 1.0, 1.0),
         roughness=0.84, metallic=0.0, normal_strength=0.90, max_dim=384):
    mat = upk.make_polyhaven_pbr_mat(
        name=name,
        diff_file=diff,
        nor_file=nor,
        rough_file=rough,
        tint=None,
        base_color_factor=factor,
        roughness=roughness,
        metallic=metallic,
        normal_strength=normal_strength,
        max_dim=max_dim,
        uv_scale=(1.0, 1.0),
    )
    mat.use_backface_culling = True
    return mat


def _pbr_custom_diff(name, custom_diff_path, nor=None, rough=None, factor=(1.0, 1.0, 1.0, 1.0),
                     roughness=0.84, metallic=0.0, normal_strength=0.90, max_dim=384):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.use_backface_culling = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = float(metallic)
    bsdf.inputs["Roughness"].default_value = float(roughness)
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 0.0
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tex_d = nt.nodes.new("ShaderNodeTexImage")
    tex_d.image = bpy.data.images.load(custom_diff_path, check_existing=True)
    tex_d.image.colorspace_settings.name = "sRGB"
    if factor != (1.0, 1.0, 1.0, 1.0):
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.blend_type = "MULTIPLY"
        mix.inputs["Factor"].default_value = 1.0
        mix.inputs[7].default_value = factor
        nt.links.new(tex_d.outputs["Color"], mix.inputs[6])
        nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    else:
        nt.links.new(tex_d.outputs["Color"], bsdf.inputs["Base Color"])

    if nor and os.path.exists(os.path.join(upk.PBR_LIB, nor)):
        n_path = upk.get_pbr_texture_path(nor, max_dim=max_dim, quality=85)
        tex_n = nt.nodes.new("ShaderNodeTexImage")
        tex_n.image = bpy.data.images.load(n_path, check_existing=True)
        tex_n.image.colorspace_settings.name = "Non-Color"
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = float(normal_strength)
        nt.links.new(tex_n.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    if rough and os.path.exists(os.path.join(upk.PBR_LIB, rough)):
        r_path = upk.get_pbr_texture_path(rough, max_dim=max_dim, quality=82)
        tex_r = nt.nodes.new("ShaderNodeTexImage")
        tex_r.image = bpy.data.images.load(r_path, check_existing=True)
        tex_r.image.colorspace_settings.name = "Non-Color"
        nt.links.new(tex_r.outputs["Color"], bsdf.inputs["Roughness"])
    return mat


def _pbr_local_full(name, diff_path, nor_path=None, rough_path=None, factor=(1.0, 1.0, 1.0, 1.0),
                    roughness=0.82, metallic=0.0, normal_strength=0.95):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.use_backface_culling = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = float(metallic)
    bsdf.inputs["Roughness"].default_value = float(roughness)
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 0.0
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tex_d = nt.nodes.new("ShaderNodeTexImage")
    tex_d.image = bpy.data.images.load(diff_path, check_existing=True)
    tex_d.image.colorspace_settings.name = "sRGB"
    if factor != (1.0, 1.0, 1.0, 1.0):
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.blend_type = "MULTIPLY"
        mix.inputs["Factor"].default_value = 1.0
        mix.inputs[7].default_value = factor
        nt.links.new(tex_d.outputs["Color"], mix.inputs[6])
        nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    else:
        nt.links.new(tex_d.outputs["Color"], bsdf.inputs["Base Color"])

    if nor_path and os.path.exists(nor_path):
        tex_n = nt.nodes.new("ShaderNodeTexImage")
        tex_n.image = bpy.data.images.load(nor_path, check_existing=True)
        tex_n.image.colorspace_settings.name = "Non-Color"
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = float(normal_strength)
        nt.links.new(tex_n.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    if rough_path and os.path.exists(rough_path):
        tex_r = nt.nodes.new("ShaderNodeTexImage")
        tex_r.image = bpy.data.images.load(rough_path, check_existing=True)
        tex_r.image.colorspace_settings.name = "Non-Color"
        nt.links.new(tex_r.outputs["Color"], bsdf.inputs["Roughness"])
    return mat


def create_z7_materials(profile="west"):
    mats = []
    M = {}
    PLASTER_BRIGHT = os.path.join(TEX_DIR, "z7_pbr_plaster_bright.jpg")
    PLASTER_BUTTER = os.path.join(TEX_DIR, "z7_pbr_plaster_butter_cream.jpg")
    PLASTER_OCHRE = os.path.join(TEX_DIR, "z7_pbr_plaster_butter_ochre.jpg")
    PLASTER_PEACH = os.path.join(TEX_DIR, "z7_pbr_plaster_peach_cream.jpg")
    PLASTER_WCREAM = os.path.join(TEX_DIR, "z7_pbr_plaster_warm_cream.jpg")
    PLASTER_SAGE = os.path.join(TEX_DIR, "z7_pbr_plaster_sage_olive.jpg")
    PLASTER_TAUPE = os.path.join(TEX_DIR, "z7_pbr_plaster_taupe_greige.jpg")
    BRICKD_DIFF = os.path.join(TEX_DIR, "z7_klinker_dark.jpg")
    BRICKD_NOR = os.path.join(TEX_DIR, "z7_klinker_dark_nor.jpg")
    BRICKD_ROUGH = os.path.join(TEX_DIR, "z7_klinker_dark_rough.jpg")
    HBRICK_RED = os.path.join(TEX_DIR, "z7_herringbone_brick_red.jpg")
    HBRICK_RED_NOR = os.path.join(TEX_DIR, "z7_herringbone_brick_red_nor.jpg")
    HBRICK_RED_ROUGH = os.path.join(TEX_DIR, "z7_herringbone_brick_red_rough.jpg")
    ROLLSCHICHT_RED = os.path.join(TEX_DIR, "z7_clinker_rollschicht.jpg")
    HCOBBLE_GREY = os.path.join(TEX_DIR, "z7_herringbone_cobble_grey.jpg")
    HCOBBLE_GREY_NOR = os.path.join(TEX_DIR, "z7_herringbone_cobble_grey_nor.jpg")
    HCOBBLE_GREY_ROUGH = os.path.join(TEX_DIR, "z7_herringbone_cobble_grey_rough.jpg")
    CURB_GRANITE_DIFF = os.path.join(TEX_DIR, "z7_curb_granite_weathered.jpg")
    ASPH_ROAD_DIFF = os.path.join(TEX_DIR, "z7_pbr_asphalt_road_weathered.jpg")
    ASPH_ROAD_NOR = os.path.join(TEX_DIR, "z7_pbr_asphalt_road_nor.jpg")
    ASPH_ROAD_ROUGH = os.path.join(TEX_DIR, "z7_pbr_asphalt_road_rough.jpg")
    SETT_GUTTER_DIFF = os.path.join(TEX_DIR, "z7_granite_sett_gutter.jpg")
    SETT_GUTTER_NOR = os.path.join(TEX_DIR, "z7_granite_sett_gutter_nor.jpg")
    SETT_GUTTER_ROUGH = os.path.join(TEX_DIR, "z7_granite_sett_gutter_rough.jpg")
    SICHTBETON_DIFF = os.path.join(TEX_DIR, "z7_sichtbeton_balcony.jpg")
    SICHTBETON_NOR = os.path.join(TEX_DIR, "z7_sichtbeton_balcony_nor.jpg")
    SICHTBETON_ROUGH = os.path.join(TEX_DIR, "z7_sichtbeton_balcony_rough.jpg")
    BALC_PLANTS_PNG = os.path.join(TEX_DIR, "z7_balcony_trailing_plants_rgba.png")
    ASPH_GUTTER_DIFF = os.path.join(TEX_DIR, "z7_asph_gutter_weathered.jpg")
    TARMAC_SW_DIFF = os.path.join(TEX_DIR, "z7_sidewalk_tarmac_weathered.jpg")
    GULLY_GRATE_DIFF = os.path.join(TEX_DIR, "z7_gully_grate_cast_iron.jpg")
    ROLLLADEN_DIFF = os.path.join(TEX_DIR, "z7_rollladen_slats_grey.jpg")
    ENT_SCREEN_27_DIFF = os.path.join(TEX_DIR, "z7_tha27_entrance_screen.jpg")
    PAVER_DARK_DIFF = os.path.join(TEX_DIR, "z7_pavers_anthracite_dark.jpg")
    PAVER_GREY_DIFF = os.path.join(TEX_DIR, "z7_pavers_grey.jpg")
    GRASS_TURF_DIFF = os.path.join(TEX_DIR, "z7_grass_rich_turf.jpg")
    MANHOLE_DIFF = os.path.join(TEX_DIR, "z7_manhole_cast_iron.jpg")
    TACTILE_DIFF = os.path.join(TEX_DIR, "z7_tactile_white_din.jpg")
    SAGE_COPING_DIFF = os.path.join(TEX_DIR, "z7_pbr_sage_green_coping.jpg")

    def add(k, mat):
        M[k] = len(mats)
        mats.append(mat)

    if profile != "streetscape":
        # HARD GATE calibrated: roughness 0.30-0.38, spec 0.16-0.20, dark interior tone!
        add("WIN_THA7", twk.make_tha7_window_material("THA7WindowAtlasDE", roughness=0.34, spec=0.18, tint=(0.18, 0.20, 0.24)))
        add("SPANDREL", twk.make_spandrel_material("SpandrelPanelDE", color=(0.050, 0.055, 0.062), roughness=0.46, metallic=0.10))
        add("GARAGE_DOOR", _make_local_img("GarageDoorSteelDE", os.path.join(TEX_DIR, "z7_garage_door_steel.jpg"),
                                           roughness=0.44, metallic=0.20, spec=0.40))
        add("ENT_DOOR", _make_local_img("EntranceDoorWoodDE", os.path.join(TEX_DIR, "z7_entrance_door.jpg"),
                                        roughness=0.36, metallic=0.08, spec=0.44))

        if profile in ("klingmann", "mozart", "schubert", "north"):
            add("STUCCO_WHITE", _pbr_custom_diff("Z7PBR_StuccoWhite", PLASTER_BRIGHT,
                                                 "painted_plaster_wall_nor.jpg", "painted_plaster_wall_rough.jpg",
                                                 factor=(0.94, 0.93, 0.90, 1.0), normal_strength=0.62))
        elif profile == "west":
            add("STUCCO_WHITE", _pbr_custom_diff("Z7PBR_StuccoWhite", PLASTER_WCREAM,
                                                 "painted_plaster_wall_nor.jpg", "painted_plaster_wall_rough.jpg",
                                                 factor=(1.04, 1.06, 1.10, 1.0), normal_strength=0.62))
        if profile in ("klingmann", "west", "schubert", "north"):
            add("STUCCO_CREAM", _pbr_custom_diff("Z7PBR_StuccoWarmCream", PLASTER_WCREAM,
                                                 "painted_plaster_wall_nor.jpg", "painted_plaster_wall_rough.jpg",
                                                 factor=(1.0, 1.0, 1.0, 1.0), normal_strength=0.65))
        if profile in ("mozart", "klingmann", "west", "schubert"):
            # Authentic warm butter-cream / ochre-yellow stucco for Mozartstr. 3-9 & THA #27
            add("STUCCO_BUTTER_YEL", _pbr_custom_diff("Z7PBR_StuccoButterCream", PLASTER_BUTTER,
                                                      "painted_plaster_wall_nor.jpg", "painted_plaster_wall_rough.jpg",
                                                      factor=(1.0, 1.0, 1.0, 1.0), normal_strength=0.62))
            add("STUCCO_OCHRE", _pbr_custom_diff("Z7PBR_StuccoWarmOchre", PLASTER_BUTTER,
                                                 "painted_plaster_wall_nor.jpg", "painted_plaster_wall_rough.jpg",
                                                 factor=(0.94, 0.87, 0.72, 1.0), normal_strength=0.62))
        if profile == "mozart":
            # Cool medium-grey vertical stairwell column + pale cream-sand Mozartstr. 5 + pale blue-lavender loggia spandrel (#54, #55!)
            add("STAIR_COL_GREY", _pbr_custom_diff("Z7PBR_MozartStairGrey", PLASTER_BRIGHT,
                                                   "painted_plaster_wall_nor.jpg", "painted_plaster_wall_rough.jpg",
                                                   factor=(0.46, 0.48, 0.50, 1.0), normal_strength=0.58))
            add("STAIR_SHAFT_DARK", _pbr_custom_diff("Z7PBR_MozartStairShaftDark", PLASTER_BRIGHT,
                                                     "painted_plaster_wall_nor.jpg", "painted_plaster_wall_rough.jpg",
                                                     factor=(0.28, 0.30, 0.32, 1.0), normal_strength=0.52))
            add("MUNICIPAL_GREEN", _pbr("Z7PBR_MozartUtilityGreen", "green_metal_rust_diff.jpg",
                                        "green_metal_rust_nor.jpg", "green_metal_rust_rough.jpg",
                                        factor=(0.42, 0.56, 0.40, 1.0), roughness=0.66, metallic=0.22, normal_strength=0.42))
            add("STUCCO_MOZART5_CREAM", _pbr_custom_diff("Z7PBR_Mozart5PaleCream", PLASTER_WCREAM,
                                                         "painted_plaster_wall_nor.jpg", "painted_plaster_wall_rough.jpg",
                                                         factor=(0.96, 0.92, 0.84, 1.0), normal_strength=0.58))
            add("LOGGIA_LAVENDER_BLUE", _pbr_custom_diff("Z7PBR_Mozart3BlueGreySpandrel", PLASTER_BRIGHT,
                                                         "painted_plaster_wall_nor.jpg", "painted_plaster_wall_rough.jpg",
                                                         factor=(0.56, 0.68, 0.82, 1.0), normal_strength=0.52))
            add("ROLLLADEN_SLATS", _make_local_img("Z7RollladenSlatsGrey", ROLLLADEN_DIFF,
                                                   roughness=0.52, metallic=0.06, spec=0.34))
        if profile == "west":
            # HUNT11-02: warm cream-beige stucco #E5D4B8 for Theodor-Heuss-Allee 23-25 apartment block
            add("STUCCO_23_BEIGE", _pbr_custom_diff("Z7PBR_StuccoWarmBeige2325", PLASTER_WCREAM,
                                                    "painted_plaster_wall_nor.jpg", "painted_plaster_wall_rough.jpg",
                                                    factor=(1.14, 0.98, 0.82, 1.0), normal_strength=0.62))
            # Authentic THA #19 sage-olive stairwell plaster, THA #21 warm greige, THA #27 rich butter-ochre
            # right wing/stairwell & warm peachy-cream Fahrschule left wing!
            add("STUCCO_SAGE", _pbr_custom_diff("Z7PBR_StuccoSageOlive", PLASTER_SAGE,
                                                "painted_plaster_wall_nor.jpg", "painted_plaster_wall_rough.jpg",
                                                factor=(1.0, 1.0, 1.0, 1.0), normal_strength=0.66))
            add("STUCCO_TAUPE", _pbr_custom_diff("Z7PBR_StuccoTaupeGreige", PLASTER_TAUPE,
                                                 "painted_plaster_wall_nor.jpg", "painted_plaster_wall_rough.jpg",
                                                 factor=(1.0, 1.0, 1.0, 1.0), normal_strength=0.66))
            add("STUCCO_TERRACOTTA", _pbr_custom_diff("Z7PBR_StuccoRustAccent", PLASTER_WCREAM,
                                                      "painted_plaster_wall_nor.jpg", "painted_plaster_wall_rough.jpg",
                                                      factor=(0.74, 0.44, 0.31, 1.0), normal_strength=0.66))
            add("STUCCO_BUTTER_OCHRE", _pbr_custom_diff("Z7PBR_StuccoButterOchre27", PLASTER_OCHRE,
                                                        "painted_plaster_wall_nor.jpg", "painted_plaster_wall_rough.jpg",
                                                        factor=(1.08, 1.02, 0.92, 1.0), normal_strength=0.64))
            add("STUCCO_PEACH_CREAM", _pbr_custom_diff("Z7PBR_StuccoPeachCream27", PLASTER_PEACH,
                                                       "painted_plaster_wall_nor.jpg", "painted_plaster_wall_rough.jpg",
                                                       factor=(1.02, 0.98, 0.94, 1.0), normal_strength=0.62))
            add("DRIP_STAIN_AO", _make_solid("Z7SillDripStainAO", (0.28, 0.26, 0.24), roughness=0.92, spec=0.06))
            add("ROLLLADEN_SLATS", _make_local_img("Z7RollladenSlatsGrey", ROLLLADEN_DIFF,
                                                   roughness=0.52, metallic=0.06, spec=0.34))
            add("ENT_SCREEN_27", _make_local_img("Z7THA27EntranceScreen", ENT_SCREEN_27_DIFF,
                                                 roughness=0.24, metallic=0.14, spec=0.56))
            add("CLINKER_ROLLSCHICHT", _make_local_img("Z7ClinkerRollschicht", ROLLSCHICHT_RED,
                                                       roughness=0.84, metallic=0.0, spec=0.18))
            add("PLANT_SOIL", _make_solid("Z7GardenMulchSoil", (0.045, 0.036, 0.028), roughness=0.96, spec=0.04))
            add("GRASS_BED", _make_local_img("Z7GardenGroundcoverTurf", GRASS_TURF_DIFF,
                                             roughness=0.92, metallic=0.0, spec=0.10))
            add("ARCH_ANTHRACITE", _make_solid("Z7ArchNearBlackMullion", (0.015, 0.016, 0.018), roughness=0.42, metallic=0.22, spec=0.38))
            add("ARCH_STAIR_GLASS", _make_solid("Z7ArchTintedStairGlass", (0.016, 0.024, 0.032), roughness=0.11, metallic=0.12, spec=0.78))
            add("STAIR_LANDING_INT", _make_solid("Z7StairwellInteriorSlab", (0.11, 0.105, 0.098), roughness=0.84, spec=0.16))
            add("CONC_SICHTBETON", _pbr_local_full("Z7PBR_SichtbetonBalcony27", SICHTBETON_DIFF, SICHTBETON_NOR, SICHTBETON_ROUGH,
                                                   normal_strength=1.05))
            GLULAM_DIFF = os.path.join(TEX_DIR, "z7_glulam_timber.jpg")
            add("GLULAM", _make_local_img("Z7GlulamTimberBSH", GLULAM_DIFF,
                                          roughness=0.62, metallic=0.0, spec=0.22))
            add("BRONZE_FRAME", _make_solid("Z7DarkBronzeFrameDE", (0.092, 0.047, 0.018),
                                            roughness=0.32, metallic=0.55, spec=0.46))
            m_balc_pl = _make_local_img("Z7BalconyTrailingPlantsMask", BALC_PLANTS_PNG,
                                        roughness=0.70, metallic=0.0, spec=0.22, alpha_clip=True)
            m_balc_pl.use_backface_culling = False
            add("BALC_PLANTS", m_balc_pl)

        # Plinths: darker charcoal plinth on Mozartstr 3-9, maroon-red plinth on THA #11-#29
        pl_fac = (0.36, 0.37, 0.38, 1.0) if profile in ("mozart", "klingmann") else (0.58, 0.59, 0.58, 1.0)
        add("PLINTH_CONC", _pbr("Z7PBR_PlinthConcrete", "concrete_wall_008_diff.jpg",
                                "concrete_wall_008_nor.jpg", "concrete_wall_008_rough.jpg",
                                factor=pl_fac, normal_strength=0.82))
        if profile in ("west", "schubert"):
            add("PLINTH_RED", _pbr("Z7PBR_PlinthDarkRedBrown", "concrete_wall_008_diff.jpg",
                                   "concrete_wall_008_nor.jpg", "concrete_wall_008_rough.jpg",
                                   factor=(0.40, 0.14, 0.12, 1.0), normal_strength=0.78))
        if profile in ("klingmann", "mozart", "west", "north"):
            add("STUCCO_PRECAST", _pbr_custom_diff("Z7PBR_PrecastGarageConc", PLASTER_BRIGHT,
                                                   "concrete_wall_008_nor.jpg", "concrete_wall_008_rough.jpg",
                                                   factor=(0.95, 0.95, 0.93, 1.0), normal_strength=0.68))
        if profile == "north":
            add("PRECAST_PANEL_RECESS", _pbr_custom_diff("Z7PBR_PrecastGarageRecess", PLASTER_BRIGHT,
                                                         "concrete_wall_008_nor.jpg", None,
                                                         factor=(0.78, 0.79, 0.77, 1.0), roughness=0.86, normal_strength=0.72))
        add("ROOF_GRAVEL", _pbr("Z7PBR_FlatRoofGravel", "concrete_wall_006_diff.jpg",
                                "concrete_wall_006_nor.jpg", "concrete_wall_006_rough.jpg",
                                factor=(0.56, 0.55, 0.53, 1.0), normal_strength=0.90))
        if profile in ("west", "schubert"):
            BALC_STREAK_DIFF = os.path.join(TEX_DIR, "z7_balcony_weathered_streaks.jpg")
            add("CONC_WEATHERED_BALC", _pbr_local_full("Z7PBR_WeatheredConcBalcony", BALC_STREAK_DIFF, SICHTBETON_NOR, SICHTBETON_ROUGH,
                                                       normal_strength=1.02))
        if profile in ("mozart", "north"):
            add("BALC_TAUPE", _pbr("Z7PBR_DuererTaupeBalc", "concrete_layers_02_diff.jpg",
                                   "concrete_layers_02_nor.jpg", "concrete_layers_02_rough.jpg",
                                   factor=(0.78, 0.72, 0.62, 1.0), normal_strength=0.90))

        if profile in ("west", "schubert", "north"):
            add("KLINKER_DARK", _pbr_local_full("Z7PBR_BrickDarkNF", BRICKD_DIFF, BRICKD_NOR, BRICKD_ROUGH,
                                                normal_strength=0.88))
            m_rred = _pbr("Z7PBR_ClayRoofRedBrown", "clay_roof_tiles_02_diff.jpg",
                          "clay_roof_tiles_02_nor.jpg", "clay_roof_tiles_02_rough.jpg",
                          factor=(0.96, 0.72, 0.58, 1.0), normal_strength=1.08)
            m_rred.use_backface_culling = False
            add("ROOF_RED", m_rred)
        if profile in ("west", "schubert", "north"):
            # Authentic dark slate-grey mansard & dormer slate cladding (step_364_shot_1!)
            m_rslate = _pbr("Z7PBR_RoofDarkSlate", "roof_slates_02_diff.jpg",
                            "roof_slates_02_nor.jpg", None,
                            factor=(0.28, 0.30, 0.33, 1.0), roughness=0.68, normal_strength=1.05)
            m_rslate.use_backface_culling = False
            add("ROOF_SLATE_DARK", m_rslate)
        if profile in ("west", "schubert"):
            add("PAVER_GREY", _pbr_custom_diff("Z7PBR_EntrancePaversGrey", PAVER_GREY_DIFF,
                                               "rectangular_paving_nor.jpg", "rectangular_paving_rough.jpg",
                                               factor=(1.0, 1.0, 1.0, 1.0), normal_strength=0.85))
            add("HERRINGBONE_BRICK", _pbr_local_full("Z7PBR_RedBrickPaverSteps", HBRICK_RED, HBRICK_RED_NOR, HBRICK_RED_ROUGH,
                                                     normal_strength=0.92))
            add("MANHOLE", _make_local_img("Z7CastIronManhole", MANHOLE_DIFF, roughness=0.58, metallic=0.45, spec=0.38))
            add("HEDGE_CORE", _make_solid("Z7HedgeWoodyCore", (0.04, 0.08, 0.03), roughness=0.95, spec=0.06))
            add("PLUM_BARK", _make_solid("Z7PlumBranchBark", (0.045, 0.028, 0.025), roughness=0.88, spec=0.10))
            leaf_green_mat = upk.make_organic_hedge_foliage_mat("Z7HedgeBotanicalMask", tint=(0.74, 0.86, 0.68))
            add("HEDGE_LEAF", leaf_green_mat)
            if profile == "west":
                add("SHRUB_DARK_OLIVE", upk.make_organic_hedge_foliage_mat("Z7DarkOliveShrubMask", tint=(0.30, 0.38, 0.25)))
            PLUM_LEAF_PNG = os.path.join(TEX_DIR, "z7_plum_leaf_branch_rgba.png")
            m_plum_lf = _make_local_img("Z7OrnamentalPlumLeafMask", PLUM_LEAF_PNG,
                                        roughness=0.66, metallic=0.0, spec=0.24, alpha_clip=True)
            m_plum_lf.use_backface_culling = False
            add("SHRUB_PURPLE_LEAF", m_plum_lf)
            if profile == "west":
                add("FAHRSCHULE_GLASS", _make_local_img("Z7FahrschuleReflectiveGlass", os.path.join(TEX_DIR, "z7_signs_atlas.png"),
                                                        roughness=0.40, metallic=0.04, spec=0.24, alpha_clip=False))
        if profile == "klingmann":
            add("CARPORT_METAL", _pbr("Z7PBR_CarportCorrugated", "corrugated_iron_diff.jpg",
                                      "corrugated_iron_nor.jpg", "corrugated_iron_rough.jpg",
                                      factor=(0.94, 0.96, 0.98, 1.0), metallic=0.65, normal_strength=1.05))
        if profile in ("klingmann", "west", "schubert"):
            add("SIGNS_OPAQUE", _make_local_img("Z7BuildingDecalsOpaque", os.path.join(TEX_DIR, "z7_signs_atlas.png"),
                                                roughness=0.34, metallic=0.05, spec=0.45, alpha_clip=False))
        if profile == "north":
            add("GREEN_COPING", _pbr_custom_diff("Z7PBR_DuererSageGreenMetal", SAGE_COPING_DIFF,
                                                 "metal_plate_nor.jpg", "metal_plate_rough.jpg",
                                                 factor=(1.0, 1.0, 1.0, 1.0), metallic=0.22, normal_strength=0.45))

        GALV_LIGHT_DIFF = os.path.join(TEX_DIR, "z7_galv_steel_light.jpg")
        add("ALUM_SILL", _pbr_custom_diff("Z7PBR_GalvMetalSillGutter", GALV_LIGHT_DIFF,
                                          "metal_plate_nor.jpg", None,
                                          factor=(1.0, 1.0, 1.0, 1.0), roughness=0.46, metallic=0.48, normal_strength=0.25))
        add("ANTHRACITE", _make_solid("Z7AnthraciteSteel", (0.10, 0.11, 0.13), roughness=0.44, metallic=0.32, spec=0.42))
        # Authentic deep dark black-brown window frame & eaves fascia (#61, #67!)
        add("UMBER_FRAME", _make_solid("Z7DarkUmberFrameDE", (0.018, 0.010, 0.007), roughness=0.52, metallic=0.05, spec=0.22))
        add("BROWN_FASCIA", _make_solid("Z7DarkUmberFasciaBand", (0.072, 0.046, 0.033), roughness=0.58, spec=0.25))
        add("WHITE_TRIM", _make_solid("Z7WhiteTrimPVC", (0.92, 0.92, 0.89), roughness=0.36, spec=0.42))
        add("CREAM_CANOPY", _make_solid("Z7WarmCreamCanopy", (0.76, 0.72, 0.64), roughness=0.68, spec=0.24))
        add("CELLAR_GLASS", _make_solid("Z7CellarDarkGlass", (0.035, 0.045, 0.055), roughness=0.14, spec=0.74))
        add("BIN_BLACK", _make_solid("Z7BinDarkGrey", (0.09, 0.10, 0.11), roughness=0.54, spec=0.26))
        add("BIN_YELLOW", _make_solid("Z7BinYellow", (0.86, 0.70, 0.10), roughness=0.48, spec=0.32))
        add("BIN_GREEN", _make_solid("Z7BinGreen", (0.10, 0.28, 0.14), roughness=0.52, spec=0.28))
        add("BIN_BROWN", _make_solid("Z7BinBrownBio", (0.24, 0.14, 0.09), roughness=0.58, spec=0.24))
        add("FLOWER_BOX", _make_solid("Z7FlowerBoxTerracottaBrown", (0.16, 0.09, 0.06), roughness=0.72, spec=0.18))
        add("FLOWER_RED", _make_solid("Z7BalconyFlowerRed", (0.72, 0.14, 0.16), roughness=0.74, spec=0.18))
        add("FLOWER_WHITE", _make_solid("Z7BalconyFlowerWhite", (0.92, 0.92, 0.88), roughness=0.70, spec=0.20))
    else:
        # FULL STREET-VIEW-CALIBRATED PBR STREETSCAPE PALETTE (ZERO PLASTIC GREY BETON STRIPES!)
        GALV_LIGHT_DIFF = os.path.join(TEX_DIR, "z7_galv_steel_light.jpg")
        add("ASPH_SIDEWALK", _pbr_custom_diff("Z7PBR_DarkAsphaltSidewalk", TARMAC_SW_DIFF,
                                              "asphalt_02_nor.jpg", "asphalt_02_rough.jpg",
                                              factor=(1.0, 1.0, 1.0, 1.0), roughness=0.87, normal_strength=0.84))
        add("FORECOURT_DARK", _pbr_custom_diff("Z7PBR_ForecourtDarkSurface", TARMAC_SW_DIFF,
                                               "asphalt_02_nor.jpg", "asphalt_02_rough.jpg",
                                               factor=(0.98, 0.98, 0.98, 1.0), roughness=0.88, normal_strength=0.84))
        add("ASPH_GUTTER", _pbr_custom_diff("Z7PBR_RoadAsphaltGutter", ASPH_ROAD_DIFF,
                                            ASPH_ROAD_NOR, ASPH_ROAD_ROUGH,
                                            factor=(1.0, 1.0, 1.0, 1.0), roughness=0.84, normal_strength=0.86))
        # Clean replacement road asphalt deck for HUNT11 / HUNT12 groundMask zones calibrated 1:1 to native FSB road RGB
        ASPH_DECK_DIFF = os.path.join(TEX_DIR, "z7_asph_deck_fsb_match.jpg")
        try:
            from PIL import Image as _PILImg
            _im_ad = _PILImg.open(ASPH_ROAD_DIFF).convert("RGB")
            _arr_ad = np.asarray(_im_ad, dtype=np.float32)
            _arr_ad[:, :, 0] = np.clip(_arr_ad[:, :, 0] * 1.31, 0, 255)
            _arr_ad[:, :, 1] = np.clip(_arr_ad[:, :, 1] * 1.33, 0, 255)
            _arr_ad[:, :, 2] = np.clip(_arr_ad[:, :, 2] * 1.36, 0, 255)
            _PILImg.fromarray(_arr_ad.astype(np.uint8)).save(ASPH_DECK_DIFF, "JPEG", quality=88, progressive=False)
        except Exception:
            ASPH_DECK_DIFF = ASPH_ROAD_DIFF
        add("ASPH_DECK", _pbr_custom_diff("AsphaltDE", ASPH_DECK_DIFF,
                                          ASPH_ROAD_NOR, ASPH_ROAD_ROUGH,
                                          factor=(1.0, 1.0, 1.0, 1.0), roughness=0.90, normal_strength=0.45))
        # Clean light-grey chamfered German granite curb material (BordsteinGranitDE palette, zero extra texture bytes)
        add("BORDSTEIN", _make_solid("BordsteinGranitDE", (0.236, 0.231, 0.219), roughness=0.84, spec=0.18))
        add("SETT_GUTTER", _pbr_local_full("Z7PBR_GraniteSettGutter", SETT_GUTTER_DIFF, SETT_GUTTER_NOR, SETT_GUTTER_ROUGH,
                                           normal_strength=1.05))
        add("PAVER_DARK", _pbr_custom_diff("Z7PBR_SidewalkAnthracite", PAVER_DARK_DIFF,
                                           "rectangular_paving_nor.jpg", "rectangular_paving_rough.jpg",
                                           factor=(1.0, 1.0, 1.0, 1.0), roughness=0.84, normal_strength=0.88))
        add("PAVER_GREY", _pbr_custom_diff("Z7PBR_ConcreteApronPavers", PAVER_GREY_DIFF,
                                           "rectangular_paving_nor.jpg", "rectangular_paving_rough.jpg",
                                           factor=(1.0, 1.0, 1.0, 1.0), roughness=0.84, normal_strength=0.74))
        add("HERRINGBONE_COBBLE", _pbr_local_full("Z7PBR_NorthLaybyHerringbone", HCOBBLE_GREY, HCOBBLE_GREY_NOR, HCOBBLE_GREY_ROUGH,
                                                  normal_strength=0.96))
        add("TACTILE_DIN", _make_local_img("Z7PBR_TactileWhiteDIN", TACTILE_DIFF,
                                           roughness=0.62, metallic=0.02, spec=0.30))
        add("COBBLE_GUTTER", _pbr("Z7PBR_CobbleDrainGutter", "cobblestone_03_diff.jpg",
                                  "cobblestone_03_nor.jpg", None,
                                  factor=(0.46, 0.47, 0.48, 1.0), roughness=0.86, normal_strength=1.02))
        add("ASPH_LOT", _pbr("Z7PBR_WeatheredGarageAsphalt", "asphalt_02_diff.jpg",
                             "asphalt_02_nor.jpg", "asphalt_02_rough.jpg",
                             factor=(0.58, 0.61, 0.65, 1.0), roughness=0.86, normal_strength=0.86))
        add("CURB", _pbr_custom_diff("Z7PBR_WeatheredGraniteCurb", CURB_GRANITE_DIFF,
                                     "concrete_wall_008_nor.jpg", "concrete_wall_008_rough.jpg",
                                     factor=(1.0, 1.0, 1.0, 1.0), roughness=0.92, normal_strength=0.82))
        add("CURB_LIGHT", _make_solid("Z7WeatheredLightBordstein", (0.236, 0.231, 0.219), roughness=0.84, spec=0.18))
        add("MANHOLE", _make_local_img("Z7CastIronManholeSW", MANHOLE_DIFF, roughness=0.58, metallic=0.45, spec=0.38))
        add("GULLY_GRATE", _make_local_img("Z7CastIronGullyGrate", GULLY_GRATE_DIFF, roughness=0.55, metallic=0.48, spec=0.38))
        add("GRASS", _pbr_custom_diff("Z7PBR_VergeRichTurfLawn", GRASS_TURF_DIFF,
                                      "park_grass_nor.jpg", None,
                                      factor=(1.0, 1.0, 1.0, 1.0), roughness=0.92, normal_strength=0.88))
        add("MULCH", _pbr("Z7PBR_TreeIslandDirt", "park_dirt_diff.jpg",
                          "park_dirt_nor.jpg", None,
                          factor=(0.48, 0.42, 0.36, 1.0), roughness=0.94, normal_strength=1.00))
        add("HEDGE_CORE", _make_solid("Z7HedgeWoodyCore", (0.04, 0.08, 0.03), roughness=0.94, spec=0.06))
        add("HEDGE_LEAF", upk.make_organic_hedge_foliage_mat("Z7FormheckeLeafMask", tint=(0.76, 0.88, 0.70)))
        add("SIGNS", _make_local_img("Z7StVOSignsAtlas", os.path.join(TEX_DIR, "z7_signs_atlas.png"),
                                     roughness=0.36, metallic=0.05, spec=0.38, alpha_clip=True))
        # Realistic weathered light-grey galvanized steel (calibrated under sun to step_364_shot_1_sv_tha_19_south.png)!
        add("GALV", _pbr_custom_diff("Z7PBR_GalvSteelPost", GALV_LIGHT_DIFF,
                                     "metal_plate_nor.jpg", None,
                                     factor=(0.76, 0.78, 0.81, 1.0), roughness=0.48, metallic=0.45, normal_strength=0.22))
        add("SIGN_BACK_ALU", _make_solid("Z7SignBackingAlu", (0.72, 0.74, 0.75), roughness=0.42, metallic=0.22, spec=0.36))
        add("CABINET", _pbr("Z7PBR_UtilityCabinetGreen", "concrete_wall_008_diff.jpg",
                            "concrete_wall_008_nor.jpg", "concrete_wall_008_rough.jpg",
                            factor=(0.34, 0.48, 0.34, 1.0), normal_strength=0.55))
        add("ANTHRACITE", _make_solid("Z7LampHeadDarkGrey", (0.22, 0.24, 0.27), roughness=0.44, metallic=0.38, spec=0.44))
        add("STRIPE_WHITE", _make_solid("Z7WhiteEdgeStoneMark", (0.90, 0.90, 0.86), roughness=0.72, spec=0.20))
        add("WHEEL_STOP", _make_solid("Z7ConcreteWheelStop", (0.58, 0.58, 0.56), roughness=0.84, spec=0.18))
        add("LAMP_GLASS", _make_solid("Z7LampLensOffWhite", (0.86, 0.86, 0.82), roughness=0.26, spec=0.54))
        # Non-emissive 3D parked vehicle materials (emissive=[0,0,0]!)
        add("CAR_DARK_BLUE", _make_solid("Z7CarDarkBlueMetal", (0.024, 0.056, 0.132), roughness=0.26, metallic=0.62, spec=0.52))
        add("CAR_SILVER", _make_solid("Z7CarSilverMetal", (0.46, 0.48, 0.51), roughness=0.26, metallic=0.68, spec=0.54))
        add("CAR_WHITE", _make_solid("Z7CarWhitePaint", (0.76, 0.77, 0.75), roughness=0.30, metallic=0.16, spec=0.48))
        add("CAR_CHARCOAL", _make_solid("Z7CarCharcoalMetal", (0.070, 0.076, 0.086), roughness=0.28, metallic=0.58, spec=0.50))
        add("CAR_GLASS", _make_solid("Z7CarTintedGlass", (0.018, 0.026, 0.036), roughness=0.10, metallic=0.16, spec=0.80))
        add("CAR_TIRE", _make_solid("Z7CarTireRubber", (0.032, 0.034, 0.036), roughness=0.88, metallic=0.0, spec=0.12))
        add("CAR_ALU_RIM", _make_solid("Z7CarAlloyRimSilver", (0.58, 0.60, 0.62), roughness=0.24, metallic=0.76, spec=0.54))
        add("CAR_HEADLIGHT", _make_solid("Z7CarHeadlightLens", (0.78, 0.80, 0.82), roughness=0.16, metallic=0.12, spec=0.64))
        add("CAR_VAN_STRIPE", _make_solid("Z7CarVanSideStripeSilver", (0.66, 0.68, 0.70), roughness=0.34, metallic=0.24, spec=0.40))
        add("CAR_TAIL", _make_solid("Z7CarTailCrimson", (0.36, 0.028, 0.032), roughness=0.22, metallic=0.05, spec=0.56))

    return mats, M


# ==============================================================================
# COORDINATE & ULTRA-FIDELITY ARCHITECTURAL HELPERS
# ==============================================================================
def w2l(wx, wz, wy, anc_x, anc_z, anc_y):
    return Vector((wx - anc_x, -(wz - anc_z), wy - anc_y))


def obb_frame_blender(obb, base_y, anc_x, anc_z, anc_y):
    cx, cz = float(obb["cx"]), float(obb["cz"])
    L, W = float(obb["length"]), float(obb["width"])
    rad = math.radians(float(obb["yawDeg"]))
    u = Vector((math.cos(rad), -math.sin(rad), 0.0)).normalized()
    n = u.cross(UP).normalized()
    c = w2l(cx, cz, base_y, anc_x, anc_z, anc_y)
    return c, u, n, L, W


def add_polygon_prism(ab, poly_xz, base_y, top_y, wall_mat, roof_mat, anc_x, anc_z, anc_y,
                      plinth_mat=None, plinth_h=0.65, coping_mat=None, coping_h=0.22,
                      uv_scale=2.8, roof_uv=3.8, parapet_h=0.0, skip_wall_edge_fn=None):
    n = len(poly_xz)
    if n < 3:
        return
    z_bot = base_y - SKIRT_DEPTH
    z_pl = base_y + plinth_h if plinth_mat is not None else base_y

    for i in range(n):
        j = (i + 1) % n
        x0, z0 = poly_xz[i]
        x1, z1 = poly_xz[j]
        seg_l = math.hypot(x1 - x0, z1 - z0)
        if seg_l < 0.08:
            continue
        p0_bot = w2l(x0, z0, z_bot, anc_x, anc_z, anc_y)
        p1_bot = w2l(x1, z1, z_bot, anc_x, anc_z, anc_y)
        p0_pl = w2l(x0, z0, z_pl, anc_x, anc_z, anc_y)
        p1_pl = w2l(x1, z1, z_pl, anc_x, anc_z, anc_y)
        p0_top = w2l(x0, z0, top_y, anc_x, anc_z, anc_y)
        p1_top = w2l(x1, z1, top_y, anc_x, anc_z, anc_y)

        skip_this_wall = (skip_wall_edge_fn is not None and skip_wall_edge_fn(i, x0, z0, x1, z1))
        if plinth_mat is not None and z_pl > z_bot + 0.05 and not skip_this_wall:
            hp = z_pl - z_bot
            ab.add_quad(
                p0_bot, p1_bot, p1_pl, p0_pl,
                [(0, 0), (seg_l / uv_scale, 0), (seg_l / uv_scale, hp / uv_scale), (0, hp / uv_scale)],
                plinth_mat,
            )
        hw = top_y - z_pl
        if hw > 0.05 and not skip_this_wall:
            ab.add_quad(
                p0_pl, p1_pl, p1_top, p0_top,
                [(0, 0), (seg_l / uv_scale, 0), (seg_l / uv_scale, hw / uv_scale), (0, hw / uv_scale)],
                wall_mat,
            )
        if coping_mat is not None and coping_h > 0.02:
            p0_c = w2l(x0, z0, top_y + coping_h, anc_x, anc_z, anc_y)
            p1_c = w2l(x1, z1, top_y + coping_h, anc_x, anc_z, anc_y)
            ab.add_quad(
                p0_top, p1_top, p1_c, p0_c,
                [(0, 0), (seg_l / 2.0, 0), (seg_l / 2.0, coping_h / 2.0), (0, coping_h / 2.0)],
                coping_mat,
            )

    cap_y = top_y + (coping_h if (coping_mat is not None and coping_h > 0.02) else 0.0) + parapet_h
    pts_top = [w2l(px, pz, cap_y, anc_x, anc_z, anc_y) for px, pz in poly_xz]
    ab.add_poly_cap(pts_top, roof_mat, flip=False, uv_scale=roof_uv)


def build_perforated_facade_wall(
    ab, p0_base, p1_base, z_plinth, z_top, openings, wall_mat,
    plinth_mat=None, z_skirt=-SKIRT_DEPTH, plinth_openings=(), uv_scale=2.8,
):
    """
    Tiles a hero building wall plane with exact 3D cutouts for `openings = [(u0, u1, z0, z1), ...]`
    so every window/door reveal can recess 15-18 cm INWARD into the building (zero protruding shoeboxes!).
    """
    dv = p1_base - p0_base
    seg_l = math.hypot(dv.x, dv.y)
    if seg_l < 0.08:
        return
    u_vec = Vector((dv.x / seg_l, dv.y / seg_l, 0.0))

    def _tile_band(zb_band, zt_band, ops, mat_use):
        if zt_band - zb_band < 0.02 or mat_use is None:
            return
        xs = {0.0, round(seg_l, 4)}
        zs = {round(zb_band, 4), round(zt_band, 4)}
        clean_ops = []
        for ox0, ox1, oz0, oz1 in ops:
            cx0, cx1 = max(0.0, min(seg_l, float(ox0))), max(0.0, min(seg_l, float(ox1)))
            cz0, cz1 = max(zb_band, min(zt_band, float(oz0))), max(zb_band, min(zt_band, float(oz1)))
            if cx1 - cx0 > 0.03 and cz1 - cz0 > 0.03:
                clean_ops.append((cx0, cx1, cz0, cz1))
                xs.add(round(cx0, 4))
                xs.add(round(cx1, 4))
                zs.add(round(cz0, 4))
                zs.add(round(cz1, 4))
        xs_s = sorted(xs)
        zs_s = sorted(zs)
        for ix in range(len(xs_s) - 1):
            xa, xb = xs_s[ix], xs_s[ix + 1]
            if xb - xa < 1e-3:
                continue
            xm = 0.5 * (xa + xb)
            for iz in range(len(zs_s) - 1):
                za, zb = zs_s[iz], zs_s[iz + 1]
                if zb - za < 1e-3:
                    continue
                zm = 0.5 * (za + zb)
                if any((ox0 < xm < ox1 and oz0 < zm < oz1) for (ox0, ox1, oz0, oz1) in clean_ops):
                    continue
                ab.add_quad(
                    p0_base + u_vec * xa + UP * za,
                    p0_base + u_vec * xb + UP * za,
                    p0_base + u_vec * xb + UP * zb,
                    p0_base + u_vec * xa + UP * zb,
                    [(xa / uv_scale, za / uv_scale), (xb / uv_scale, za / uv_scale),
                     (xb / uv_scale, zb / uv_scale), (xa / uv_scale, zb / uv_scale)],
                    mat_use,
                )

    if plinth_mat is not None and z_plinth > z_skirt + 0.04:
        _tile_band(z_skirt, z_plinth, plinth_openings, plinth_mat)
    _tile_band(z_plinth, z_top, openings, wall_mat)


# Pure interior glass pane sub-rectangles inside THA7WindowAtlasDE (zero white PVC frame border!)
_PURE_GLASS_CELLS = [
    ("win_2pane",      (0.030, 0.572, 0.102, 0.945), (0.152, 0.572, 0.224, 0.945)),
    ("win_2pane_warm", (0.030, 0.072, 0.102, 0.445), (0.152, 0.072, 0.224, 0.445)),
    ("win_2pane_blinds", (0.780, 0.072, 0.852, 0.445), (0.902, 0.072, 0.974, 0.445)),
]


def add_dark_umber_tha7_window(
    ab, origin, u_dir, x0, x1, z0, z1,
    win_mat, wall_reveal_mat, umber_frame_mat, sill_mat,
    seed=101, floor_idx=0, col_idx=0,
    two_pane=None, three_pane=False, t_transom=False, asymmetric_3pane=False,
    rollladen_mat=None, rollladen_frac=None,
    custom_glass_uvs=None, inward_recess=0.0, frame_thick=0.068, drip_stain_mat=None,
    outer_trim_mat=None, trim_out=0.028, trim_w=0.055,
):
    """
    High-realism 3D German dark-umber-brown or PVC framed window:
      - When `inward_recess > 0` (on perforated hero facades!), builds genuine 15-16 cm INWARD-RECESSED
        plaster reveal cheeks, top lintel soffit, projecting sloped Fensterbank sill (+ subtle drip-stain AO),
        thick 3D casement outer frame + casement sash mullions (1-leaf, 2-leaf, 3-leaf, or asymmetric 3-pane stairwell!),
        recessed THA7WindowAtlasDE interior glass, and optional partial/full horizontal-slatted Rollladen shutter!
    """
    u_vec = Vector((u_dir.x, u_dir.y, 0.0)).normalized()
    n_out = u_vec.cross(UP).normalized()
    w = float(x1 - x0)
    h = float(z1 - z0)
    if w < 0.22 or h < 0.22:
        return
    if two_pane is None and not three_pane:
        two_pane = (w >= 1.05)

    cx = 0.5 * (x0 + x1)
    wc = origin + u_vec * cx
    hw = 0.5 * w
    fw = float(frame_thick)

    def pt(ux, ny, zz):
        return wc + u_vec * ux + n_out * ny + UP * zz

    u_q = [(0.0, 0.0), (1.0, 0.0), (1.0, 0.25), (0.0, 0.25)]
    if inward_recess > 0.01:
        y_wall = 0.0
        y_back = -float(inward_recess)
        y_fr = y_back + 0.026
        y_gl = y_back + 0.004
        # Inward plaster reveal: left cheek (faces +u_vec), right cheek (faces -u_vec), top lintel soffit (faces -UP), bottom sill bed (+UP)
        ab.add_quad(pt(-hw, y_back, z0), pt(-hw, y_wall, z0), pt(-hw, y_wall, z1), pt(-hw, y_back, z1), u_q, wall_reveal_mat)
        ab.add_quad(pt(hw, y_wall, z0), pt(hw, y_back, z0), pt(hw, y_back, z1), pt(hw, y_wall, z1), u_q, wall_reveal_mat)
        ab.add_quad(pt(-hw, y_wall, z1), pt(hw, y_wall, z1), pt(hw, y_back, z1), pt(-hw, y_back, z1), u_q, wall_reveal_mat)
        # Sloped projecting metal Fensterbank sill emerging from y_fr out to +0.048m proud of wall!
        y_sill_tip = 0.048
        ab.add_quad(pt(-hw - 0.015, y_fr, z0 + 0.012), pt(-hw - 0.015, y_sill_tip, z0 - 0.012),
                    pt(hw + 0.015, y_sill_tip, z0 - 0.012), pt(hw + 0.015, y_fr, z0 + 0.012), u_q, sill_mat)
        ab.add_quad(pt(-hw - 0.015, y_sill_tip, z0 - 0.040), pt(hw + 0.015, y_sill_tip, z0 - 0.040),
                    pt(hw + 0.015, y_sill_tip, z0 - 0.012), pt(-hw - 0.015, y_sill_tip, z0 - 0.012), u_q, sill_mat)
        if drip_stain_mat is not None:
            for sx_d in (-hw + 0.06, hw - 0.06):
                ab.add_quad(pt(sx_d - 0.07, 0.004, z0 - 0.24), pt(sx_d + 0.07, 0.004, z0 - 0.24),
                            pt(sx_d + 0.05, 0.004, z0 - 0.04), pt(sx_d - 0.05, 0.004, z0 - 0.04), u_q, drip_stain_mat)
        if outer_trim_mat is not None:
            # Crisp white PVC outer frame surround proud of plaster around recessed dark-umber sash (Mozartstr. 3-9!)
            y_o = 0.022
            tw = float(trim_w)
            to = float(trim_out)
            ab.add_obox(wc, u_vec, n_out, -hw - to, hw + to, -0.015, y_o, z1, z1 + to, outer_trim_mat, uv=1.0)
            ab.add_obox(wc, u_vec, n_out, -hw - to, -hw, -0.015, y_o, z0, z1, outer_trim_mat, uv=1.0)
            ab.add_obox(wc, u_vec, n_out, hw, hw + to, -0.015, y_o, z0, z1, outer_trim_mat, uv=1.0)
            ab.add_obox(wc, u_vec, n_out, -hw - to, -hw + tw * 0.4, -0.015, y_o, z0 - to * 0.7, z0, outer_trim_mat, uv=1.0)
            ab.add_obox(wc, u_vec, n_out, hw - tw * 0.4, hw + to, -0.015, y_o, z0 - to * 0.7, z0, outer_trim_mat, uv=1.0)
    else:
        y_out, y_fr, y_gl = 0.058, 0.036, 0.016
        ab.add_quad(pt(-hw, 0.0, z0), pt(-hw, y_out, z0), pt(-hw, y_out, z1), pt(-hw, 0.0, z1), u_q, wall_reveal_mat)
        ab.add_quad(pt(hw, y_out, z0), pt(hw, 0.0, z0), pt(hw, 0.0, z1), pt(hw, y_out, z1), u_q, wall_reveal_mat)
        ab.add_quad(pt(-hw, y_out, z1), pt(hw, y_out, z1), pt(hw, 0.0, z1), pt(-hw, 0.0, z1), u_q, wall_reveal_mat)
        ab.add_quad(pt(-hw - 0.025, 0.01, z0 + 0.01), pt(-hw - 0.025, 0.088, z0 - 0.01),
                    pt(hw + 0.025, 0.088, z0 - 0.01), pt(hw + 0.025, 0.01, z0 + 0.01), u_q, sill_mat)
        ab.add_quad(pt(-hw - 0.025, 0.088, z0 - 0.038), pt(hw + 0.025, 0.088, z0 - 0.038),
                    pt(hw + 0.025, 0.088, z0 - 0.01), pt(-hw - 0.025, 0.088, z0 - 0.01), u_q, sill_mat)

    # Outer casement frame ring (4 thick 3D bars with inner depth cheeks!)
    ab.add_obox(wc, u_vec, n_out, -hw, hw, y_gl, y_fr + 0.010, z0, z0 + fw, umber_frame_mat, uv=1.0)
    ab.add_obox(wc, u_vec, n_out, -hw, hw, y_gl, y_fr + 0.010, z1 - fw, z1, umber_frame_mat, uv=1.0)
    ab.add_obox(wc, u_vec, n_out, -hw, -hw + fw, y_gl, y_fr + 0.010, z0 + fw, z1 - fw, umber_frame_mat, uv=1.0)
    ab.add_obox(wc, u_vec, n_out, hw - fw, hw, y_gl, y_fr + 0.010, z0 + fw, z1 - fw, umber_frame_mat, uv=1.0)

    if custom_glass_uvs is not None:
        uv_l, uv_r = custom_glass_uvs
    else:
        h_idx = (seed * 17 + floor_idx * 7 + col_idx * 13) % len(_PURE_GLASS_CELLS)
        _, uv_l, uv_r = _PURE_GLASS_CELLS[h_idx]

    hm = 0.68 * fw
    if three_pane:
        m1 = -hw + (w / 3.0)
        m2 = -hw + (2.0 * w / 3.0)
        for mx_p in (m1, m2):
            ab.add_obox(wc, u_vec, n_out, mx_p - hm * 0.85, mx_p + hm * 0.85, y_gl, y_fr + 0.008, z0 + fw, z1 - fw, umber_frame_mat, uv=1.0)
        for (px0, px1), (gu0, gv0, gu1, gv1) in [
            ((-hw + fw, m1 - hm * 0.8), uv_l),
            ((m1 + hm * 0.8, m2 - hm * 0.8), uv_r),
            ((m2 + hm * 0.8, hw - fw), uv_l),
        ]:
            ab.add_quad(pt(px0, y_gl, z0 + fw), pt(px1, y_gl, z0 + fw),
                        pt(px1, y_gl, z1 - fw), pt(px0, y_gl, z1 - fw),
                        [(gu0, gv0), (gu1, gv0), (gu1, gv1), (gu0, gv1)], win_mat)
    elif two_pane:
        x_div = 0.04 * w if asymmetric_3pane else 0.0
        ab.add_obox(wc, u_vec, n_out, x_div - hm, x_div + hm, y_gl, y_fr + 0.009, z0 + fw, z1 - fw, umber_frame_mat, uv=1.0)
        if asymmetric_3pane:
            # Exact THA #27 stairwell window: wide left casement + right half split horizontally + lower bottom rail!
            zt_r = z0 + 0.30 * h
            ab.add_obox(wc, u_vec, n_out, x_div + hm, hw - fw, y_gl, y_fr + 0.008, zt_r - hm * 0.85, zt_r + hm * 0.85, umber_frame_mat, uv=1.0)
            ab.add_obox(wc, u_vec, n_out, -hw + fw, x_div - hm, y_gl, y_fr + 0.006, zt_r - hm * 0.75, zt_r + hm * 0.75, umber_frame_mat, uv=1.0)
        elif t_transom:
            zt = z0 + 0.66 * h
            ab.add_obox(wc, u_vec, n_out, -hw + fw, hw - fw, y_gl, y_fr + 0.008, zt - hm * 0.8, zt + hm * 0.8, umber_frame_mat, uv=1.0)
        for (px0, px1), (gu0, gv0, gu1, gv1) in [
            ((-hw + fw, x_div - hm), uv_l),
            ((x_div + hm, hw - fw), uv_r),
        ]:
            ab.add_quad(pt(px0, y_gl, z0 + fw), pt(px1, y_gl, z0 + fw),
                        pt(px1, y_gl, z1 - fw), pt(px0, y_gl, z1 - fw),
                        [(gu0, gv0), (gu1, gv0), (gu1, gv1), (gu0, gv1)], win_mat)
    else:
        gu0, gv0, gu1, gv1 = uv_l
        ab.add_quad(pt(-hw + fw, y_gl, z0 + fw), pt(hw - fw, y_gl, z0 + fw),
                    pt(hw - fw, y_gl, z1 - fw), pt(-hw + fw, y_gl, z1 - fw),
                    [(gu0, gv0), (gu1, gv0), (gu1, gv1), (gu0, gv1)], win_mat)

    sh_frac = rollladen_frac
    if sh_frac is None and rollladen_mat is not None and ((seed + floor_idx * 3 + col_idx * 5) % 6 == 0):
        sh_frac = 0.36
    if rollladen_mat is not None and sh_frac is not None and sh_frac > 0.02:
        zr1_s = z1 - 0.015
        zr0_s = max(z0 + 0.015, zr1_s - float(sh_frac) * (h - 0.03))
        y_sh = y_fr + 0.014
        ab.add_quad(
            pt(-hw + 0.02, y_sh, zr0_s), pt(hw - 0.02, y_sh, zr0_s),
            pt(hw - 0.02, y_sh, zr1_s), pt(-hw + 0.02, y_sh, zr1_s),
            [(0.0, 1.0 - float(sh_frac)), (max(0.5, w / 1.2), 1.0 - float(sh_frac)),
             (max(0.5, w / 1.2), 1.0), (0.0, 1.0)],
            rollladen_mat,
        )


def populate_poly_windows(ab, poly_xz, base_y, eave_y, n_floors, M, anc_x, anc_z, anc_y,
                          seed=100, plinth_h=0.75, min_edge=3.2, win_w=1.48, win_h=1.32,
                          bay_pitch=2.95, kind="residential", frame_mat=None,
                          accent_mat=None, spandrel_mat=None, stairwell_on_longest=False,
                          add_rollladen_boxes=True, use_dark_umber_frames=False, wall_reveal_mat=None,
                          skip_edge_fn=None, dark_frame_mat=None, first_floor_dz=0.0):
    if n_floors < 1:
        return
    f_h = (eave_y - (base_y + plinth_h + 0.35)) / max(1, n_floors)
    if f_h < 2.2:
        return
    reveal_m = frame_mat if frame_mat is not None else M["WHITE_TRIM"]
    sp_m = spandrel_mat if spandrel_mat is not None else M["SPANDREL"]

    edges = []
    cx_poly = sum(p[0] for p in poly_xz) / max(1, len(poly_xz))
    cz_poly = sum(p[1] for p in poly_xz) / max(1, len(poly_xz))
    for i in range(len(poly_xz)):
        x0, z0 = poly_xz[i]
        x1, z1 = poly_xz[(i + 1) % len(poly_xz)]
        edges.append((i, x0, z0, x1, z1, math.hypot(x1 - x0, z1 - z0)))
    longest_i = max(edges, key=lambda e: e[5])[0] if edges else -1
    # Identify the single true inward-recessed stairwell notch (closest 2.1..2.75m edge to polygon centroid!)
    notch_cands = [
        (math.hypot(0.5 * (x0 + x1) - cx_poly, 0.5 * (z0 + z1) - cz_poly), i)
        for (i, x0, z0, x1, z1, sl) in edges
        if 2.10 <= sl <= 2.75
    ]
    stair_notch_i = min(notch_cands)[1] if (stairwell_on_longest and accent_mat is not None and notch_cands) else -1

    for i, x0, z0, x1, z1, seg_l in edges:
        if skip_edge_fn is not None and skip_edge_fn(x0, z0, x1, z1):
            continue
        is_recessed_stair_notch = (i == stair_notch_i)
        if seg_l < min_edge and not is_recessed_stair_notch:
            continue
        p0 = w2l(x0, z0, base_y, anc_x, anc_z, anc_y)
        p1 = w2l(x1, z1, base_y, anc_x, anc_z, anc_y)
        u_dir = (p1 - p0).normalized()
        n_out = u_dir.cross(UP).normalized()

        if is_recessed_stair_notch:
            ac = p0 + u_dir * (0.5 * seg_l) + n_out * 0.02
            ab.add_obox(ac, u_dir, n_out, -0.5 * seg_l + 0.02, 0.5 * seg_l - 0.02,
                        -0.02, 0.025, plinth_h, eave_y - base_y - 0.05, accent_mat, uv=2.4)
            bx0, bx1 = 0.32, seg_l - 0.32
            for fl in range(n_floors):
                z_fl = plinth_h + 0.72 + fl * f_h
                wh = min(win_h, f_h - 0.85)
                if z_fl + wh > (eave_y - base_y) - 0.25:
                    continue
                twk.add_tha7_recessed_window(
                    ab, p0, u_dir, bx0, bx1, z_fl + 0.16, z_fl + wh + 0.18,
                    M["WIN_THA7"], reveal_m, M["ALUM_SILL"],
                    seed=seed + i * 31, floor_idx=fl, col_idx=0, kind="stairwell",
                    depth=0.18, mode="surface", spandrel_mat=sp_m,
                )
            continue

        n_bays = max(1, int((seg_l - 1.1) // bay_pitch))
        margin = 0.5 * (seg_l - (n_bays - 1) * bay_pitch - win_w)
        if margin < 0.42:
            win_w_eff = max(0.85, (seg_l - 0.85) / n_bays - 0.55)
            margin = 0.5 * (seg_l - (n_bays - 1) * bay_pitch - win_w_eff)
        else:
            win_w_eff = win_w
        stair_col = (n_bays // 2) if (stairwell_on_longest and i == longest_i and n_bays >= 3) else -1

        for c_idx in range(n_bays):
            bx0 = margin + c_idx * bay_pitch
            bx1 = bx0 + win_w_eff
            if bx0 < 0.35 or bx1 > seg_l - 0.35:
                continue
            if c_idx == stair_col and accent_mat is not None:
                ac = p0 + u_dir * (0.5 * (bx0 + bx1)) + n_out * 0.025
                ab.add_obox(ac, u_dir, n_out, -0.5 * win_w_eff - 0.38, 0.5 * win_w_eff + 0.38,
                            -0.02, 0.03, plinth_h, eave_y - base_y - 0.06, accent_mat, uv=2.4)
            for fl in range(n_floors):
                z_fl = plinth_h + 0.72 + fl * f_h
                wh = min(win_h, f_h - 0.85)
                if z_fl + wh > (eave_y - base_y) - 0.28:
                    continue
                if c_idx == stair_col:
                    twk.add_tha7_recessed_window(
                        ab, p0, u_dir, bx0 + 0.08, bx1 - 0.08, z_fl + 0.20, z_fl + wh + 0.25,
                        M["WIN_THA7"], reveal_m, M["ALUM_SILL"],
                        seed=seed + i * 31, floor_idx=fl, col_idx=c_idx, kind="stairwell",
                        depth=0.19, mode="surface", spandrel_mat=sp_m,
                    )
                    sc = p0 + u_dir * (0.5 * (bx0 + bx1)) + n_out * 0.06
                    ab.add_obox(sc, u_dir, n_out, -0.5 * win_w_eff + 0.08, 0.5 * win_w_eff - 0.08,
                                -0.02, 0.04, z_fl - 0.55, z_fl + 0.18, sp_m, uv=1.0)
                elif use_dark_umber_frames and "UMBER_FRAME" in M:
                    w_rev = wall_reveal_mat if wall_reveal_mat is not None else reveal_m
                    frame_use = dark_frame_mat if dark_frame_mat is not None else M["UMBER_FRAME"]
                    z_fl_use = z_fl + (first_floor_dz if fl == 0 else 0.0)
                    add_dark_umber_tha7_window(
                        ab, p0, u_dir, bx0, bx1, z_fl_use, z_fl_use + wh,
                        M["WIN_THA7"], w_rev, frame_use, M["ALUM_SILL"],
                        seed=seed + i * 37, floor_idx=fl, col_idx=c_idx,
                        rollladen_mat=(M["WHITE_TRIM"] if add_rollladen_boxes else None),
                    )
                else:
                    twk.add_tha7_recessed_window(
                        ab, p0, u_dir, bx0, bx1, z_fl, z_fl + wh,
                        M["WIN_THA7"], reveal_m, M["ALUM_SILL"],
                        seed=seed + i * 37, floor_idx=fl, col_idx=c_idx, kind=kind,
                        depth=0.20, mode="surface",
                    )
                    if add_rollladen_boxes:
                        rc_pos = p0 + u_dir * (0.5 * (bx0 + bx1)) + n_out * 0.04
                        ab.add_obox(rc_pos, u_dir, n_out, -0.5 * win_w_eff - 0.04, 0.5 * win_w_eff + 0.04,
                                    -0.02, 0.08, z_fl + wh - 0.02, z_fl + wh + 0.17, reveal_m, uv=1.0)


def safe_fit_obb_off_asphalt(cx, cz, L, W, yaw_deg, shift_dir_world, ag, margin=0.22):
    rad = math.radians(yaw_deg)
    ux, uz = math.cos(rad), math.sin(rad)
    nx, nz = -uz, ux
    sdx, sdz = shift_dir_world
    sdl = math.hypot(sdx, sdz) or 1.0
    sdx, sdz = sdx / sdl, sdz / sdl

    def check(x, z, l, w):
        hl, hw = 0.5 * l + margin, 0.5 * w + margin
        pts = []
        for s1 in (-1.0, -0.5, 0.0, 0.5, 1.0):
            for s2 in (-1.0, 0.0, 1.0):
                pts.append((x + s1 * hl * ux + s2 * hw * nx, z + s1 * hl * uz + s2 * hw * nz))
        return not any(ag.hit(px, pz, pad_m=0.05) for px, pz in pts)

    if check(cx, cz, L, W):
        return cx, cz, L, W
    for step in range(1, 14):
        d = step * 0.25
        for trim_w in (0.0, 0.4, 0.8, 1.2):
            for trim_l in (0.0, 0.5, 1.2, 2.0):
                nl, nw = max(2.2, L - trim_l), max(3.6, W - trim_w)
                tx, tz = cx + sdx * d, cz + sdz * d
                if check(tx, tz, nl, nw):
                    return round(tx, 2), round(tz, 2), round(nl, 2), round(nw, 2)
    return round(cx + sdx * 1.5, 2), round(cz + sdz * 1.5, 2), round(max(2.2, L - 1.5), 2), round(max(3.6, W - 1.2), 2)


def add_roof_dormer(ab, c_eave, u_roof, n_slope_out, u_off, hw_eave, ridge_h,
                    dormer_w, dormer_h, slate_mat, frame_mat, win_mat, sill_mat, dark_umber=True):
    """
    Authentic German slate-clad rooftop dormer (Dachgaube) projecting out from a pitched/mansard roof slope
    (1:1 match to THA #19 slate-clad double-window dormer & Kaethe-Kollwitz terracotta rowhouse dormers!).
    """
    # Place dormer front face set slightly back from eave (y_front = 0.78 * hw_eave)
    y_front = 0.78 * hw_eave
    z_base = ridge_h * (1.0 - y_front / max(0.5, hw_eave)) - 0.05
    z_top = z_base + dormer_h
    y_back = max(0.05, hw_eave * (1.0 - (z_top + 0.35) / max(0.8, ridge_h)))

    dc = c_eave + u_roof * u_off
    ab.add_obox(dc, u_roof, n_slope_out, -0.5 * dormer_w, 0.5 * dormer_w,
                y_back, y_front, z_base, z_top, slate_mat, uv=1.6)
    # Pitched/flat dormer cap w/ front drip overhang
    ab.add_obox(dc, u_roof, n_slope_out, -0.5 * dormer_w - 0.12, 0.5 * dormer_w + 0.12,
                y_back - 0.05, y_front + 0.14, z_top, z_top + 0.14, slate_mat, uv=1.4)

    # Front dormer window(s) facing n_slope_out!
    # For a face whose outward normal is n_slope_out, horizontal right vector is u_win where u_win.cross(UP) == n_slope_out => u_win = UP.cross(n_slope_out)?
    # Check: (0,0,1) x (0,1,0) = (-1,0,0), and (-1,0,0) x (0,0,1) = (0,1,0)! Yes! UP.cross(n_slope_out) has .cross(UP) == n_slope_out!
    u_win = UP.cross(n_slope_out).normalized()
    w_orig = dc + n_slope_out * y_front
    ww = dormer_w - 0.44
    if dark_umber:
        add_dark_umber_tha7_window(
            ab, w_orig, u_win, -0.5 * ww, 0.5 * ww, z_base + 0.20, z_top - 0.16,
            win_mat, slate_mat, frame_mat, sill_mat, seed=319, two_pane=(ww >= 0.95),
        )
    else:
        twk.add_tha7_recessed_window(
            ab, w_orig, u_win, -0.5 * ww, 0.5 * ww, z_base + 0.20, z_top - 0.16,
            win_mat, frame_mat, sill_mat, variant="win_2pane", depth=0.14, mode="surface",
        )


def add_pitched_gable_roof(ab, obb, eave_y, ridge_h, roof_mat, gable_mat, fascia_mat, gutter_mat,
                           base_y_ground, anc_x, anc_z, anc_y, overhang_l=0.42, overhang_w=0.50,
                           add_chimney=True, chimney_mat=None, add_velux_side=None, velux_mat=None,
                           ag=None, dormers=None, dormer_mat=None, dormer_frame_mat=None, win_mat=None,
                           dormer_dark_umber=True):
    if ag is not None:
        rad = math.radians(float(obb["yawDeg"]))
        ux, uz = math.cos(rad), math.sin(rad)
        nx, nz = -uz, ux
        ocx, ocz = float(obb["cx"]), float(obb["cz"])
        oL, oW = float(obb["length"]), float(obb["width"])
        while overhang_l > 0.02 or overhang_w > 0.02:
            hl_t, hw_t = 0.5 * oL + overhang_l + 0.12, 0.5 * oW + overhang_w + 0.16
            bad = False
            for s1 in (-1.0, 0.0, 1.0):
                for s2 in (-1.0, 1.0):
                    px = ocx + s1 * hl_t * ux + s2 * hw_t * nx
                    pz = ocz + s1 * hl_t * uz + s2 * hw_t * nz
                    if ag.hit(px, pz, pad_m=0.05):
                        bad = True
                        break
                if bad:
                    break
            if not bad:
                break
            overhang_l = max(0.0, overhang_l - 0.12)
            overhang_w = max(0.0, overhang_w - 0.12)

    c, u, n, L, W = obb_frame_blender(obb, eave_y, anc_x, anc_z, anc_y)
    hl = 0.5 * L + overhang_l
    hw = 0.5 * W + overhang_w
    hw_in = 0.5 * W
    hl_in = 0.5 * L
    z_g_local = base_y_ground - anc_y

    def pt(x, y, z):
        return c + u * x + n * y + UP * z

    slope_len = math.hypot(hw, ridge_h)
    uv_s = 2.0
    ab.add_quad(
        pt(-hl, hw, -0.18), pt(hl, hw, -0.18), pt(hl, 0.0, ridge_h), pt(-hl, 0.0, ridge_h),
        [(0, 0), (2 * hl / uv_s, 0), (2 * hl / uv_s, slope_len / uv_s), (0, slope_len / uv_s)],
        roof_mat,
    )
    ab.add_quad(
        pt(hl, -hw, -0.18), pt(-hl, -hw, -0.18), pt(-hl, 0.0, ridge_h), pt(hl, 0.0, ridge_h),
        [(0, 0), (2 * hl / uv_s, 0), (2 * hl / uv_s, slope_len / uv_s), (0, slope_len / uv_s)],
        roof_mat,
    )
    ab.add_tri(
        pt(hl_in, hw_in, 0.0), pt(hl_in, -hw_in, 0.0), pt(hl_in, 0.0, ridge_h),
        [(0, 0), (W / 2.8, 0), (0.5 * W / 2.8, ridge_h / 2.8)], gable_mat,
    )
    ab.add_tri(
        pt(-hl_in, -hw_in, 0.0), pt(-hl_in, hw_in, 0.0), pt(-hl_in, 0.0, ridge_h),
        [(0, 0), (W / 2.8, 0), (0.5 * W / 2.8, ridge_h / 2.8)], gable_mat,
    )
    ab.add_obox(c, u, n, -hl, hl, hw - 0.06, hw + 0.02, -0.26, -0.06, fascia_mat, uv=2.0)
    ab.add_obox(c, u, n, -hl, hl, -hw - 0.02, -hw + 0.06, -0.26, -0.06, fascia_mat, uv=2.0)
    ab.add_obox(c, u, n, -hl, hl, -0.14, 0.14, ridge_h - 0.04, ridge_h + 0.16, roof_mat, uv=1.2)
    ab.add_quad(pt(-hl, hw, -0.20), pt(-hl, hw_in, -0.02), pt(hl, hw_in, -0.02), pt(hl, hw, -0.20),
                [(0, 0), (1, 0), (1, 1), (0, 1)], fascia_mat)
    ab.add_quad(pt(hl, -hw, -0.20), pt(hl, -hw_in, -0.02), pt(-hl, -hw_in, -0.02), pt(-hl, -hw, -0.20),
                [(0, 0), (1, 0), (1, 1), (0, 1)], fascia_mat)
    # Full underside soffit ceiling across roof footprint so zero sky can leak on stepped/L-shaped walls!
    ab.add_quad(pt(-hl, -hw, -0.19), pt(hl, -hw, -0.19), pt(hl, hw, -0.19), pt(-hl, hw, -0.19),
                [(0, 0), (2, 0), (2, 2), (0, 2)], fascia_mat)

    for side_s, end_u in ((1.0, hl_in - 0.15), (-1.0, -hl_in + 0.15)):
        pa = pt(-hl, side_s * (hw + 0.05), -0.18)
        pb = pt(hl, side_s * (hw + 0.05), -0.18)
        if ag is not None and (ag.hit(anc_x + pa.x, anc_z - pa.y, pad_m=0.10) or ag.hit(anc_x + pb.x, anc_z - pb.y, pad_m=0.10)):
            continue
        ab.add_tube(pa, pb, 0.068, gutter_mat, segs=6)
        p_gut = pt(end_u, side_s * (hw + 0.05), -0.18)
        p_wall_top = pt(end_u, side_s * (hw_in + 0.06), -0.58)
        p_wall_bot = Vector((p_wall_top.x, p_wall_top.y, z_g_local))
        ab.add_tube(p_gut, p_wall_top, 0.048, gutter_mat, segs=6)
        ab.add_tube(p_wall_top, p_wall_bot, 0.048, gutter_mat, segs=6)

    if dormers and win_mat is not None:
        dm = dormer_mat if dormer_mat is not None else roof_mat
        fm = dormer_frame_mat if dormer_frame_mat is not None else fascia_mat
        for side_vec, u_offs, dw, dh in dormers:
            n_sl = n if n.dot(side_vec) >= 0.0 else -n
            for uo in u_offs:
                add_roof_dormer(ab, c, u, n_sl, uo, hw_in, ridge_h, dw, dh, dm, fm, win_mat, gutter_mat, dark_umber=dormer_dark_umber)

    if add_velux_side is not None and velux_mat is not None and L >= 9.0:
        side = 1.0 if add_velux_side == "+" else -1.0
        for vx_f in (-0.24, 0.0, 0.24):
            t_slope = 0.45
            vy = side * hw * t_slope
            vz = ridge_h * (1.0 - t_slope) + 0.06
            vc = pt(vx_f * L, vy, vz)
            ab.add_obox(vc, u, n, -0.62, 0.62, -0.58, 0.58, -0.06, 0.12, fascia_mat, uv=1.0)
            ab.add_obox(vc, u, n, -0.52, 0.52, -0.48, 0.48, 0.08, 0.15, velux_mat, uv=1.0)

    if add_chimney and L >= 7.0:
        cm = chimney_mat if chimney_mat is not None else fascia_mat
        ab.add_obox(c, u, n, 0.18 * L - 0.40, 0.18 * L + 0.40, -0.48, 0.36, ridge_h - 0.85, ridge_h + 1.25, cm, uv=1.5)
        ab.add_obox(c, u, n, 0.18 * L - 0.46, 0.18 * L + 0.46, -0.54, 0.42, ridge_h + 1.25, ridge_h + 1.36, fascia_mat, uv=1.2)


def add_chamfered_concrete_balcony(
    ab, center_base, u_dir, n_out, width, depth, slab_z,
    conc_mat, soffit_mat, flowerbox_mat, leaf_mat, flower_red_mat, flower_white_mat, seed=27,
    plant_card_mat=None,
):
    """
    Exact 1:1 THA #27 chamfered weathered-concrete cantilevered balcony (step_369_shot_1_sv_tha_27_south.png!):
      - 45-degree chamfered concrete floor slab & solid vertical-streaked weathered concrete parapet
      - Concrete hanging brackets + dark timber/terracotta flower boxes overflowing w/ green foliage & geraniums!
    """
    hw = 0.5 * width
    ch = min(0.54, 0.26 * width, 0.45 * depth)
    th = 0.12

    def pt(ux, ny, dz):
        return center_base + u_dir * ux + n_out * ny + UP * (slab_z + dz)

    outer_2d = [
        (-hw, 0.0), (-hw, depth - ch), (-hw + ch, depth),
        (hw - ch, depth), (hw, depth - ch), (hw, 0.0),
    ]
    inner_2d = [
        (-hw + th, 0.0), (-hw + th, depth - ch - 0.4 * th), (-hw + ch + 0.4 * th, depth - th),
        (hw - ch - 0.4 * th, depth - th), (hw - th, depth - ch - 0.4 * th), (hw - th, 0.0),
    ]
    bot_pts = [pt(x, y, 0.0) for x, y in outer_2d]
    slab_pts = [pt(x, y, 0.20) for x, y in outer_2d]
    top_out = [pt(x, y, 1.08) for x, y in outer_2d]
    top_in = [pt(x, y, 1.08) for x, y in inner_2d]
    deck_in = [pt(x, y, 0.20) for x, y in inner_2d]

    ab.add_poly_cap(bot_pts, soffit_mat, flip=True, uv_scale=2.0)
    ab.add_poly_cap(deck_in, conc_mat, flip=False, uv_scale=2.0)
    u_cur = 0.0
    for k in range(5):
        seg_l = (outer_2d[k + 1][0] - outer_2d[k][0]) ** 2 + (outer_2d[k + 1][1] - outer_2d[k][1]) ** 2
        sl = max(0.2, math.sqrt(seg_l))
        u0_b = u_cur / 2.2
        u1_b = (u_cur + sl) / 2.2
        u_cur += sl
        # Outer weathered vertical-streaked concrete face (v=0.02 bottom slab -> v=0.98 top drip lip!)
        ab.add_quad(
            bot_pts[k], bot_pts[k + 1], top_out[k + 1], top_out[k],
            [(u0_b, 0.02), (u1_b, 0.02), (u1_b, 0.98), (u0_b, 0.98)], conc_mat,
        )
        # Inner parapet wall
        ab.add_quad(
            deck_in[k + 1], deck_in[k], top_in[k], top_in[k + 1],
            [(u0_b, 0.16), (u1_b, 0.16), (u1_b, 0.96), (u0_b, 0.96)], conc_mat,
        )
        # Top parapet coping rim
        ab.add_quad(
            top_out[k], top_out[k + 1], top_in[k + 1], top_in[k],
            [(u0_b, 0.92), (u1_b, 0.92), (u1_b, 0.99), (u0_b, 0.99)], conc_mat,
        )

    # Dark brown flower box mounted on concrete brackets along the flat front rim + overflowing foliage & blossoms!
    fb_hw = max(0.45, hw - ch - 0.08)
    for bx_br in (-fb_hw * 0.65, 0.0, fb_hw * 0.65):
        ab.add_obox(center_base, u_dir, n_out, bx_br - 0.06, bx_br + 0.06,
                    depth - 0.02, depth + 0.16, slab_z + 0.92, slab_z + 1.06, conc_mat, uv=1.0)
    ab.add_obox(center_base, u_dir, n_out, -fb_hw, fb_hw,
                depth - 0.04, depth + 0.18, slab_z + 1.02, slab_z + 1.22, flowerbox_mat, uv=1.2)

    rng = random.Random(seed)
    if plant_card_mat is not None:
        # Lush cascading trailing plants drape (alpha-MASK PNG) overflowing the full flower box rim + top foliage
        n_drape = max(3, int(2 * fb_hw / 0.95))
        for di in range(n_drape):
            ux_c = -fb_hw + (2 * fb_hw) * ((di + 0.5) / n_drape)
            w_dr = (2 * fb_hw) / n_drape * 1.04
            # Cascading drape card: top two verts sit within weld cell of flower box top rim (y=1.30, z=1.18)
            p_u_t = pt(ux_c - 0.5 * w_dr, depth + 0.13, 1.19)
            p_u_b = pt(ux_c - 0.5 * w_dr, depth + 0.34, 0.30)
            p_v_b = pt(ux_c + 0.5 * w_dr, depth + 0.34, 0.30)
            p_v_t = pt(ux_c + 0.5 * w_dr, depth + 0.13, 1.19)
            ab.add_quad(p_u_b, p_v_b, p_v_t, p_u_t, [(0, 0), (1, 0), (1, 1), (0, 1)], plant_card_mat)
            # Upright leafy crown layer welded into box top (z bottom 1.04, top 1.24)
            p_cu_t = pt(ux_c - 0.46 * w_dr, depth + 0.04, 1.23)
            p_cu_b = pt(ux_c - 0.46 * w_dr, depth + 0.04, 1.05)
            p_cv_b = pt(ux_c + 0.46 * w_dr, depth + 0.04, 1.05)
            p_cv_t = pt(ux_c + 0.46 * w_dr, depth + 0.04, 1.23)
            ab.add_quad(p_cu_b, p_cv_b, p_cv_t, p_cu_t, [(0, 0), (1, 0), (1, 1), (0, 1)], plant_card_mat)
    else:
        n_cl = max(5, int(2 * fb_hw / 0.30))
        for ci in range(n_cl):
            ux_c = -fb_hw + 0.12 + (2 * fb_hw - 0.24) * (ci / max(1, n_cl - 1))
            p_fl = pt(ux_c, depth + 0.08, 1.24 + rng.uniform(-0.03, 0.06))
            hs = rng.uniform(0.20, 0.28)
            tilt = rng.uniform(-0.35, 0.35)
            cu = (u_dir * math.cos(tilt) + n_out * math.sin(tilt)).normalized()
            cv = (UP * 0.86 + n_out * 0.50).normalized()
            ab.add_quad(
                p_fl - cu * hs - cv * hs * 0.7, p_fl + cu * hs - cv * hs * 0.7,
                p_fl + cu * hs + cv * hs, p_fl - cu * hs + cv * hs,
                [(0, 0), (1, 0), (1, 1), (0, 1)], leaf_mat,
            )
            fmat = flower_white_mat if (ci % 2 == 1) else flower_red_mat
            ab.add_obox(p_fl + n_out * 0.07 + UP * 0.02, u_dir, n_out, -0.07, 0.07, -0.06, 0.06, -0.05, 0.06, fmat, uv=0.5)


def add_real_balcony(ab, center_base, u_dir, n_out, width, depth, slab_z,
                     slab_mat, rail_mat, solid_parapet_mat=None, flower_mat=None, awning_mat=None):
    hw = 0.5 * width
    ab.add_obox(center_base, u_dir, n_out, -hw, hw, -0.05, depth, slab_z, slab_z + 0.18, slab_mat, uv=1.6)
    if solid_parapet_mat is not None:
        ab.add_obox(center_base, u_dir, n_out, -hw, hw, depth - 0.12, depth, slab_z + 0.18, slab_z + 1.06, solid_parapet_mat, uv=1.6)
        ab.add_obox(center_base, u_dir, n_out, -hw, -hw + 0.12, 0.0, depth, slab_z + 0.18, slab_z + 1.06, solid_parapet_mat, uv=1.6)
        ab.add_obox(center_base, u_dir, n_out, hw - 0.12, hw, 0.0, depth, slab_z + 0.18, slab_z + 1.06, solid_parapet_mat, uv=1.6)
        ab.add_obox(center_base, u_dir, n_out, -hw - 0.02, hw + 0.02, depth - 0.14, depth + 0.02, slab_z + 1.06, slab_z + 1.12, rail_mat, uv=1.0)
    else:
        z_r0, z_r1 = slab_z + 0.18, slab_z + 1.10
        p_fl = center_base - u_dir * hw + n_out * (depth - 0.04)
        p_fr = center_base + u_dir * hw + n_out * (depth - 0.04)
        p_bl = center_base - u_dir * hw + n_out * 0.04
        p_br = center_base + u_dir * hw + n_out * 0.04
        ab.add_tube(p_fl + UP * z_r1, p_fr + UP * z_r1, 0.024, rail_mat)
        ab.add_tube(p_bl + UP * z_r1, p_fl + UP * z_r1, 0.024, rail_mat)
        ab.add_tube(p_br + UP * z_r1, p_fr + UP * z_r1, 0.024, rail_mat)
        n_bal = max(4, int(width / 0.28))
        for k in range(n_bal + 1):
            t = k / n_bal
            pb = p_fl.lerp(p_fr, t)
            ab.add_tube(pb + UP * z_r0, pb + UP * z_r1, 0.012, rail_mat, segs=4)
    if flower_mat is not None:
        ab.add_obox(center_base, u_dir, n_out, -hw, hw, depth - 0.10, depth + 0.04, slab_z + 0.94, slab_z + 1.12, flower_mat, uv=1.0)
    if awning_mat is not None:
        z_aw = slab_z + 2.55
        ab.add_quad(
            center_base - u_dir * (hw - 0.12) + n_out * 0.02 + UP * z_aw,
            center_base + u_dir * (hw - 0.12) + n_out * 0.02 + UP * z_aw,
            center_base + u_dir * (hw - 0.12) + n_out * (depth + 0.15) + UP * (z_aw - 0.42),
            center_base - u_dir * (hw - 0.12) + n_out * (depth + 0.15) + UP * (z_aw - 0.42),
            [(0, 0), (1, 0), (1, 1), (0, 1)], awning_mat,
        )


def add_tall_240l_wheeled_bin(ab, base_pos, u_dir, n_front, body_mat, lid_mat, wheel_mat):
    """
    Tall German 240L wheeled residential waste bin (Muelltonne, h=1.08 m, w=0.58 m, d=0.72 m)
    with tapered ribbed body, top rim lip, hinged domed lid, rear handle & 2 rubber wheels
    (1:1 match to the tall green, yellow, and black bins at THA #19 in step_364_shot_1!).
    """
    ab.add_obox(base_pos, u_dir, n_front, -0.26, 0.26, -0.31, 0.31, 0.04, 0.94, body_mat, uv=1.0)
    # Upper reinforcing collar flange
    ab.add_obox(base_pos, u_dir, n_front, -0.295, 0.295, -0.35, 0.35, 0.91, 0.97, body_mat, uv=1.0)
    # Hinged domed lid
    ab.add_obox(base_pos, u_dir, n_front, -0.29, 0.29, -0.34, 0.34, 0.97, 1.03, lid_mat, uv=1.0)
    ab.add_obox(base_pos, u_dir, n_front, -0.25, 0.25, -0.26, 0.26, 1.03, 1.07, lid_mat, uv=1.0)
    # 2 rear wheels + axle seated slightly into ground plane so zero levitation gap
    for sx in (-0.27, 0.27):
        ab.add_obox(base_pos, u_dir, n_front, sx - 0.03, sx + 0.03, -0.34, -0.14, -0.06, 0.18, wheel_mat, uv=0.5)


def add_garage_row_oriented(ab, cx, cz, base_y, L, W, yaw_deg, door_side_world,
                            wall_mat, M, anc_x, anc_z, anc_y, n_bays=None,
                            h_front=2.68, h_back=2.52, coping_mat=None, fascia_under_mat=None):
    rad = math.radians(yaw_deg)
    u = Vector((math.cos(rad), -math.sin(rad), 0.0)).normalized()
    n = u.cross(UP).normalized()
    want_bl = Vector((door_side_world[0], -door_side_world[1], 0.0)).normalized()
    door_sign = 1.0 if n.dot(want_bl) >= 0.0 else -1.0
    front_n = n * door_sign
    right_u = UP.cross(front_n).normalized()

    c = w2l(cx, cz, base_y, anc_x, anc_z, anc_y)
    hl, hw = 0.5 * L, 0.5 * W
    if n_bays is None:
        n_bays = max(1, int(round(L / 2.85)))
    bay_w = L / n_bays
    cop_m = coping_mat if coping_mat is not None else M["ANTHRACITE"]

    ab.add_obox(c, right_u, front_n, -hl, hl, -hw, hw - 0.22, -SKIRT_DEPTH, h_back, wall_mat, uv=2.0)
    ab.add_obox(c, right_u, front_n, -hl, hl, hw - 0.24, hw, 2.16, h_front, wall_mat, uv=2.0)
    if fascia_under_mat is not None:
        ab.add_obox(c, right_u, front_n, -hl - 0.03, hl + 0.03, -hw - 0.03, hw + 0.04, h_back - 0.03, h_front + 0.02, fascia_under_mat, uv=2.0, skip_top=True)
    ab.add_obox(c, right_u, front_n, -hl - 0.05, hl + 0.05, -hw - 0.05, hw + 0.06, h_front + 0.01, h_front + 0.09, cop_m, uv=2.0, skip_top=True)
    ab.add_quad(
        c - right_u * (hl + 0.04) + front_n * (hw + 0.05) + UP * (h_front + 0.09),
        c + right_u * (hl + 0.04) + front_n * (hw + 0.05) + UP * (h_front + 0.09),
        c + right_u * (hl + 0.04) - front_n * (hw + 0.04) + UP * (h_back + 0.09),
        c - right_u * (hl + 0.04) - front_n * (hw + 0.04) + UP * (h_back + 0.09),
        [(0, 0), (L / 3.2, 0), (L / 3.2, W / 3.2), (0, W / 3.2)], M["ROOF_GRAVEL"],
    )
    ga = c - right_u * hl - front_n * (hw + 0.06)
    gb = c + right_u * hl - front_n * (hw + 0.06)
    upk.add_gutter_and_downspout(ab.bm, ab.uv, (ga.x, ga.y), (gb.x, gb.y),
                                 c.z + h_back - 0.02, c.z - 0.10, M["ALUM_SILL"], downspout_end=1)

    pier_w = max(0.26, min(0.42, bay_w * 0.145))
    for i in range(n_bays + 1):
        px = -hl + i * bay_w
        ab.add_obox(c, right_u, front_n, max(-hl, px - 0.5 * pier_w), min(hl, px + 0.5 * pier_w),
                    hw - 0.24, hw, -0.35, 2.18, wall_mat, uv=2.0)

    for i in range(n_bays):
        dx0 = -hl + i * bay_w + 0.5 * pier_w
        dx1 = -hl + (i + 1) * bay_w - 0.5 * pier_w
        if dx1 - dx0 < 1.2:
            continue
        y_door = hw - 0.18
        ab.add_quad(
            c + right_u * dx0 + front_n * y_door + UP * 0.03,
            c + right_u * dx1 + front_n * y_door + UP * 0.03,
            c + right_u * dx1 + front_n * y_door + UP * 2.14,
            c + right_u * dx0 + front_n * y_door + UP * 2.14,
            [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], M["GARAGE_DOOR"],
        )
        ab.add_obox(c, right_u, front_n, dx0, dx1, hw - 0.19, hw - 0.12, 2.10, 2.16, M["WHITE_TRIM"], uv=1.0)
        ab.add_obox(c, right_u, front_n, dx0, dx0 + 0.045, hw - 0.19, hw - 0.12, 0.03, 2.14, M["WHITE_TRIM"], uv=1.0)
        ab.add_obox(c, right_u, front_n, dx1 - 0.045, dx1, hw - 0.19, hw - 0.12, 0.03, 2.14, M["WHITE_TRIM"], uv=1.0)



def add_covered_carport(ab, cx, cz, base_y, L, W, yaw_deg, M, anc_x, anc_z, anc_y,
                        h_front=2.48, h_back=2.28, back_wall_side_world=None):
    rad = math.radians(yaw_deg)
    u = Vector((math.cos(rad), -math.sin(rad), 0.0)).normalized()
    n = u.cross(UP).normalized()
    if back_wall_side_world is not None:
        wb = Vector((back_wall_side_world[0], -back_wall_side_world[1], 0.0)).normalized()
        if n.dot(wb) > 0.0:
            n = -n
            u = -u
    c = w2l(cx, cz, base_y, anc_x, anc_z, anc_y)
    hl, hw = 0.5 * L, 0.5 * W
    n_cols = max(2, int(round(L / 4.8)) + 1)
    for i in range(n_cols):
        tx = -hl + 0.22 + (L - 0.44) * (i / max(1, n_cols - 1))
        ab.add_obox(c, u, n, tx - 0.07, tx + 0.07, hw - 0.26, hw - 0.12, -0.60, h_front, M["ANTHRACITE"], uv=1.0)
        ab.add_obox(c, u, n, tx - 0.07, tx + 0.07, -hw + 0.12, -hw + 0.26, -0.60, h_back, M["ANTHRACITE"], uv=1.0)
        ab.add_obox(c, u, n, tx - 0.05, tx + 0.05, -hw, hw, h_back - 0.10, h_front - 0.02, M["ANTHRACITE"], uv=1.0)
    if back_wall_side_world is not None:
        ab.add_obox(c, u, n, -hl, hl, -hw, -hw + 0.16, -0.50, h_back, M["STUCCO_PRECAST"], uv=2.4)
    ab.add_obox(c, u, n, -hl - 0.15, hl + 0.15, hw - 0.06, hw + 0.12, h_front - 0.14, h_front + 0.10, M["ANTHRACITE"], uv=2.0)
    ab.add_obox(c, u, n, -hl - 0.15, hl + 0.15, -hw - 0.12, -hw + 0.06, h_back - 0.14, h_back + 0.10, M["ANTHRACITE"], uv=2.0)
    ab.add_quad(
        c - u * (hl + 0.12) + n * (hw + 0.10) + UP * (h_front + 0.08),
        c + u * (hl + 0.12) + n * (hw + 0.10) + UP * (h_front + 0.08),
        c + u * (hl + 0.12) - n * (hw + 0.10) + UP * (h_back + 0.08),
        c - u * (hl + 0.12) - n * (hw + 0.10) + UP * (h_back + 0.08),
        [(0, 0), (L / 2.0, 0), (L / 2.0, W / 2.0), (0, W / 2.0)], M["CARPORT_METAL"],
    )
    ab.add_quad(
        c + u * (hl + 0.08) + n * (hw + 0.06) + UP * (h_front - 0.02),
        c - u * (hl + 0.08) + n * (hw + 0.06) + UP * (h_front - 0.02),
        c - u * (hl + 0.08) - n * (hw + 0.06) + UP * (h_back - 0.02),
        c + u * (hl + 0.08) - n * (hw + 0.06) + UP * (h_back - 0.02),
        [(0, 0), (1, 0), (1, 1), (0, 1)], M["ANTHRACITE"],
    )
    ga = c - u * hl - n * (hw + 0.14)
    gb = c + u * hl - n * (hw + 0.14)
    upk.add_gutter_and_downspout(ab.bm, ab.uv, (ga.x, ga.y), (gb.x, gb.y),
                                 c.z + h_back - 0.06, c.z - 0.10, M["ALUM_SILL"], downspout_end=1)


def add_cruciform_tower(
    ab, b, n_floors, total_h, wall_mat, stripe_mat, M, anc_x, anc_z, anc_y,
    seed=300, shear_wing_mat=None, loggia_spandrel_mat=None, hero_mozart_wnw=False, shear_step=0.0,
):
    """
    Authentic Baunatal flat-parapet 8F/9F cruciform residential high-rise (Mozartstr. 3-9 & Praxis Klingmann):
      - True 8 full visible residential window stories above the garage roofline (total_h ~ 26.6m on 8F towers!)
      - Exact WNW elevation massing & window columns on Mozartstr. 3-9 (#54, #55):
          * Edge 16 (left slab): 1 col x 8F wide 3-pane white-framed window (16cm inward reveal)
          * Edge 18 (recessed center loggia): 1 col x 8F recessed 2-pane window + colored vertical spandrel band
          * Edge 20 (right of main slab): 2 cols x 8F (left narrower 1-2 pane + right wider 2-pane window)
          * Edge 22 (stepped-forward right stairwell/shear wing, +0.46m higher roofline):
            ONLY 1 col x 8F of small square stairwell windows on left, blank shear wall on right 5.5m!
          * Edge 23 (far-right end wall): 100% blank sheer plaster end wall!
    """
    poly = b["poly"]
    by = float(b["base_y"])
    top_y = by + total_h
    plinth_h = 0.84
    shear_m = shear_wing_mat if shear_wing_mat is not None else wall_mat
    loggia_m = loggia_spandrel_mat if loggia_spandrel_mat is not None else stripe_mat
    roll_m = M.get("ROLLLADEN_SLATS", M["WHITE_TRIM"])

    use_wnw = bool(hero_mozart_wnw and len(poly) == 24)
    wnw_perf_edges = {16, 18, 20, 21, 22, 23} if use_wnw else set()

    add_polygon_prism(
        ab, poly, by, top_y, wall_mat, M["ROOF_GRAVEL"], anc_x, anc_z, anc_y,
        plinth_mat=M["PLINTH_CONC"], plinth_h=plinth_h,
        coping_mat=M["ANTHRACITE"], coping_h=0.24, uv_scale=3.2, roof_uv=4.2,
        skip_wall_edge_fn=((lambda ei, x0, z0, x1, z1: ei in wnw_perf_edges) if use_wnw else None),
    )

    if use_wnw:
        z_top_main = total_h
        z_top_shear = total_h + float(shear_step)
        floor_z0 = [1.46 + fl * 3.04 for fl in range(n_floors)]
        win_h_main = 1.40
        win_h_sq = 1.04

        def _edge_pts(ei):
            x0, z0 = poly[ei]
            x1, z1 = poly[(ei + 1) % len(poly)]
            return w2l(x0, z0, by, anc_x, anc_z, anc_y), w2l(x1, z1, by, anc_x, anc_z, anc_y), math.hypot(x1 - x0, z1 - z0)

        # Edge 16: wide 3-pane window column x 8 floors w/ crisp white PVC outer frame & varied curtains/blinds
        p16_a, p16_b, L16 = _edge_pts(16)
        u16 = (p16_b - p16_a).normalized()
        cx16 = 0.5 * L16
        ops16 = [(cx16 - 1.36, cx16 + 1.36, zf, zf + win_h_main) for zf in floor_z0]
        build_perforated_facade_wall(ab, p16_a, p16_b, plinth_h, z_top_main, ops16, wall_mat, plinth_mat=M["PLINTH_CONC"])
        for fl, zf in enumerate(floor_z0):
            sh_f = 0.45 if ((seed + fl * 3) % 9 == 0) else (0.18 if fl % 2 == 0 else None)
            add_dark_umber_tha7_window(
                ab, p16_a, u16, cx16 - 1.36, cx16 + 1.36, zf, zf + win_h_main,
                M["WIN_THA7"], wall_mat, M["WHITE_TRIM"], M["ALUM_SILL"],
                seed=seed + 16, floor_idx=fl, col_idx=0, three_pane=True,
                rollladen_mat=roll_m, rollladen_frac=sh_f, inward_recess=0.16, frame_thick=0.064,
                outer_trim_mat=M["WHITE_TRIM"], trim_out=0.040, trim_w=0.060,
            )

        # Edge 18: recessed center loggia/window column w/ blue-grey vertical spandrel panels + white PVC surround
        p18_a, p18_b, L18 = _edge_pts(18)
        u18 = (p18_b - p18_a).normalized()
        ops18 = [(0.22, L18 - 0.22, zf, zf + win_h_main) for zf in floor_z0]
        build_perforated_facade_wall(ab, p18_a, p18_b, plinth_h, z_top_main, ops18, loggia_m, plinth_mat=M["PLINTH_CONC"])
        for fl, zf in enumerate(floor_z0):
            sh_f = 0.85 if (fl == 2 and seed < 740) else (0.32 if fl % 3 == 1 else None)
            add_dark_umber_tha7_window(
                ab, p18_a, u18, 0.22, L18 - 0.22, zf, zf + win_h_main,
                M["WIN_THA7"], loggia_m, M["WHITE_TRIM"], M["ALUM_SILL"],
                seed=seed + 18, floor_idx=fl, col_idx=1, two_pane=True,
                rollladen_mat=roll_m, rollladen_frac=sh_f, inward_recess=0.22, frame_thick=0.062,
                outer_trim_mat=M["WHITE_TRIM"], trim_out=0.042, trim_w=0.058,
            )

        # Edge 20: 2 columns x 8 floors (left narrower 1-2 pane + right wider 2-pane apartment window) + crisp white PVC surrounds
        p20_a, p20_b, L20 = _edge_pts(20)
        u20 = (p20_b - p20_a).normalized()
        c20_a0, c20_a1 = 0.78, 1.96
        c20_b0, c20_b1 = 3.12, min(L20 - 0.72, 5.16)
        ops20 = (
            [(c20_a0, c20_a1, zf, zf + win_h_main) for zf in floor_z0]
            + [(c20_b0, c20_b1, zf, zf + win_h_main) for zf in floor_z0]
        )
        build_perforated_facade_wall(ab, p20_a, p20_b, plinth_h, z_top_main, ops20, wall_mat, plinth_mat=M["PLINTH_CONC"])
        for fl, zf in enumerate(floor_z0):
            sh_l = 0.92 if ((fl + seed) % 7 == 0) else (0.26 if fl % 2 == 1 else None)
            sh_r = 0.42 if ((fl * 2 + seed) % 8 == 0) else (0.16 if fl % 3 == 0 else None)
            add_dark_umber_tha7_window(
                ab, p20_a, u20, c20_a0, c20_a1, zf, zf + win_h_main,
                M["WIN_THA7"], wall_mat, M["WHITE_TRIM"], M["ALUM_SILL"],
                seed=seed + 20, floor_idx=fl, col_idx=2, two_pane=False,
                rollladen_mat=roll_m, rollladen_frac=sh_l, inward_recess=0.16, frame_thick=0.062,
                outer_trim_mat=M["WHITE_TRIM"], trim_out=0.036, trim_w=0.056,
            )
            add_dark_umber_tha7_window(
                ab, p20_a, u20, c20_b0, c20_b1, zf, zf + win_h_main,
                M["WIN_THA7"], wall_mat, M["WHITE_TRIM"], M["ALUM_SILL"],
                seed=seed + 21, floor_idx=fl, col_idx=3, two_pane=True,
                rollladen_mat=roll_m, rollladen_frac=sh_r, inward_recess=0.16, frame_thick=0.064,
                outer_trim_mat=M["WHITE_TRIM"], trim_out=0.040, trim_w=0.060,
            )

        # Distinctive alternating light-blue/cool-grey vertical loggia spandrel strips below Edge 18 & 20 windows (Mozartstr. 3!)
        if use_wnw and hero_mozart_wnw:
            n18 = u18.cross(UP).normalized()
            sp18_m = M["SPANDREL"] if "SPANDREL" in M else loggia_m
            for fl, zf in enumerate(floor_z0):
                ac = p18_a + u18 * (0.5 * L18) + n18 * 0.032
                sp_c = loggia_m if (fl % 2 == 0) else M.get("STAIR_COL_GREY", loggia_m)
                ab.add_obox(ac, u18, n18, -0.5 * (L18 - 0.44) - 0.06, 0.5 * (L18 - 0.44) + 0.06,
                            -0.02, 0.030, zf - 0.70, zf - 0.02, sp_c, uv=2.0)
                ab.add_obox(ac, u18, n18, -0.5 * (L18 - 0.44) - 0.09, 0.5 * (L18 - 44 * 0.01) + 0.09,
                            -0.02, 0.045, zf - 0.80, zf - 0.70, M["WHITE_TRIM"], uv=1.2)
            for fl, zf in enumerate(floor_z0):
                ac20 = p20_a + u20 * (0.5 * (c20_b0 + c20_b1)) + n18 * 0.032
                sp20_c = M["LOGGIA_LAVENDER_BLUE"] if (fl % 2 == 0 and "LOGGIA_LAVENDER_BLUE" in M) else loggia_m
                ab.add_obox(ac20, u20, n18, -0.5 * (c20_b1 - c20_b0) - 0.05, 0.5 * (c20_b1 - c20_b0) + 0.05,
                            -0.02, 0.028, zf - 0.66, zf - 0.02, sp20_c, uv=2.0)
            # Deep recessed dark-grey stairwell shafts on left/right tower ends (readable deep shadow stair columns)
            shaft_m = M.get("STAIR_SHAFT_DARK", M["STAIR_COL_GREY"])
            p22_a, p22_b, L22 = _edge_pts(22)
            u22 = (p22_b - p22_a).normalized()
            n22 = u22.cross(UP).normalized()
            for fl, zf in enumerate(floor_z0):
                sc_sh = p22_a + u22 * 1.48 + n22 * 0.032
                ab.add_obox(sc_sh, u22, n22, -1.18, 1.18, -0.02, 0.045, zf - 0.42, zf - 0.04, shaft_m, uv=1.4)

        # Edges 21 & 23: blank stepped shear-wing cheek & far-right blank end wall w/ crisp coping + parapet band
        for ei_blank in (21, 23):
            pb_a, pb_b, Lb = _edge_pts(ei_blank)
            build_perforated_facade_wall(ab, pb_a, pb_b, plinth_h, z_top_shear, (), shear_m, plinth_mat=M["PLINTH_CONC"])
            if shear_step > 0.02:
                ab.add_quad(
                    pb_a + UP * z_top_shear, pb_b + UP * z_top_shear,
                    pb_b + UP * (z_top_shear + 0.30), pb_a + UP * (z_top_shear + 0.30),
                    [(0, 0), (Lb / 2.0, 0), (Lb / 2.0, 0.15), (0, 0.15)], M["WHITE_TRIM"],
                )
                ab.add_quad(
                    pb_a + UP * (z_top_shear + 0.30), pb_b + UP * (z_top_shear + 0.30),
                    pb_b + UP * (z_top_shear + 0.42), pb_a + UP * (z_top_shear + 0.42),
                    [(0, 0), (Lb / 2.0, 0), (Lb / 2.0, 0.06), (0, 0.06)], M["ANTHRACITE"],
                )

        # Edge 22: stepped right stairwell/shear wing: ONLY 1 col x 8F small square windows on left, crisp flat roofline (0 rooftop artifact box!)
        p22_a, p22_b, L22 = _edge_pts(22)
        u22 = (p22_b - p22_a).normalized()
        sq_x0, sq_x1 = 0.96, 1.98
        ops22 = [(sq_x0, sq_x1, zf + 0.26, zf + 0.26 + win_h_sq) for zf in floor_z0]
        build_perforated_facade_wall(ab, p22_a, p22_b, plinth_h, z_top_shear, ops22, shear_m, plinth_mat=M["PLINTH_CONC"])
        if shear_step > 0.02:
            ab.add_quad(
                p22_a + UP * z_top_shear, p22_b + UP * z_top_shear,
                p22_b + UP * (z_top_shear + 0.24), p22_a + UP * (z_top_shear + 0.24),
                [(0, 0), (L22 / 2.0, 0), (L22 / 2.0, 0.12), (0, 0.12)], M["ANTHRACITE"],
            )
            n22 = u22.cross(UP).normalized()
            ab.add_quad(
                p22_b + UP * (z_top_shear + 0.24), p22_a + UP * (z_top_shear + 0.24),
                p22_a - n22 * 0.28 + UP * (z_top_main + 0.24), p22_b - n22 * 0.28 + UP * (z_top_main + 0.24),
                [(0, 0), (L22 / 2.0, 0), (L22 / 2.0, 0.15), (0, 0.15)], M["ANTHRACITE"],
            )

        for fl, zf in enumerate(floor_z0):
            add_dark_umber_tha7_window(
                ab, p22_a, u22, sq_x0, sq_x1, zf + 0.26, zf + 0.26 + win_h_sq,
                M["WIN_THA7"], shear_m, M["WHITE_TRIM"], M["ALUM_SILL"],
                seed=seed + 22, floor_idx=fl, col_idx=4, two_pane=False,
                inward_recess=0.16, frame_thick=0.058,
            )

    def _skip_non_wnw(x0, z0, x1, z1):
        if not use_wnw:
            return False
        mx, mz = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
        for ei in (16, 17, 18, 19, 20, 21, 22, 23):
            ex0, ez0 = poly[ei]
            ex1, ez1 = poly[(ei + 1) % len(poly)]
            if math.hypot(mx - 0.5 * (ex0 + ex1), mz - 0.5 * (ez0 + ez1)) < 0.25:
                return True
        return False

    populate_poly_windows(
        ab, poly, by, top_y, n_floors, M, anc_x, anc_z, anc_y,
        seed=seed, plinth_h=0.92, min_edge=3.20, win_w=2.08, win_h=1.36,
        bay_pitch=3.00, kind="residential", frame_mat=M["WHITE_TRIM"],
        accent_mat=stripe_mat, spandrel_mat=M["SPANDREL"], stairwell_on_longest=True,
        add_rollladen_boxes=True, skip_edge_fn=_skip_non_wnw,
    )
    # Low recessed central elevator hatch (invisible from street level so roofline stays crisp horizontal!)
    obb = b["obb"]
    c, u, n, L, W = obb_frame_blender(obb, top_y + 0.24, anc_x, anc_z, anc_y)
    ab.add_obox(c, u, n, -1.2, 1.2, -1.1, 1.1, 0.0, 0.28, M["PLINTH_CONC"], uv=2.0)


# ==============================================================================
# GLB 1 (2A): bz_z7_klingmann_widelot_garages.glb
# ==============================================================================
def build_glb_2a_klingmann_garages(data, ts, ag, coll_boxes):
    _clear_scene()
    anc_x, anc_z = 945.0, 212.0
    anc_y = float(ts.hgt_at(anc_x, anc_z))
    mats, M = create_z7_materials("klingmann")
    ab = ArchBuilder()

    items = [b for b in data["buildings"] if b["bucket"] == "klingmann_widelot_garages"]
    for b in items:
        role = b["role"]
        obb = b["obb"]
        by = float(b["base_y"])

        if role == "praxis_klingmann_tower":
            add_cruciform_tower(
                ab, b, n_floors=9, total_h=28.8, wall_mat=M["STUCCO_WHITE"],
                stripe_mat=M["STUCCO_BUTTER_YEL"], M=M, anc_x=anc_x, anc_z=anc_z, anc_y=anc_y, seed=701,
            )
            coll_boxes.append({
                "id": b["id"], "kind": "building",
                "cx": obb["cx"], "cz": obb["cz"], "length": obb["length"], "width": obb["width"],
                "yawDeg": obb["yawDeg"], "baseY": by, "height": 29.2,
            })

        elif role == "praxis_klingmann_annex":
            # #57: 1-story white flat-roof pavilion with solid white plaster on the left half of Edge 2,
            # a taller dark-framed 2-pane glass window on the right half, and a crisp 16 cm dark anthracite roof coping band!
            h_anx = 3.48
            poly_anx = b["poly"]
            custom_anx_edges = {1, 2}
            add_polygon_prism(
                ab, poly_anx, by, by + h_anx, M["STUCCO_WHITE"], M["ROOF_GRAVEL"],
                anc_x, anc_z, anc_y, plinth_mat=M["PLINTH_CONC"], plinth_h=0.36,
                coping_mat=M["ANTHRACITE"], coping_h=0.16, uv_scale=3.0, roof_uv=3.8,
                skip_wall_edge_fn=lambda ei, x0, z0, x1, z1: ei in custom_anx_edges,
            )
            dark_office_uvs = ((0.285, 0.185, 0.352, 0.425), (0.538, 0.185, 0.600, 0.425))
            for ei_r in sorted(custom_anx_edges):
                x0, z0 = poly_anx[ei_r]
                x1, z1 = poly_anx[(ei_r + 1) % len(poly_anx)]
                pa_r = w2l(x0, z0, by, anc_x, anc_z, anc_y)
                pb_r = w2l(x1, z1, by, anc_x, anc_z, anc_y)
                Lr = math.hypot(x1 - x0, z1 - z0)
                ur = (pb_r - pa_r).normalized()
                if ei_r == 2:
                    # Edge 2 (922.60,199.38 -> 909.28,190.34, L=16.1m): u=0..8.35m (LEFT half in compare_01) is SOLID WHITE PLASTER;
                    # u=8.35..14.65m (RIGHT half in compare_01) has a taller dark-framed 2-pane glass window (z=1.18..2.92m)!
                    rx0, rx1 = 8.35, Lr - 1.45
                    rz0, rz1 = 1.18, 2.92
                    build_perforated_facade_wall(
                        ab, pa_r, pb_r, 0.36, h_anx, [(rx0, rx1, rz0, rz1)],
                        M["STUCCO_WHITE"], plinth_mat=M["PLINTH_CONC"],
                    )
                    add_dark_umber_tha7_window(
                        ab, pa_r, ur, rx0, rx1, rz0, rz1,
                        M["CELLAR_GLASS"], M["STUCCO_WHITE"], M["ANTHRACITE"], M["ALUM_SILL"],
                        seed=729, floor_idx=0, col_idx=0, two_pane=True,
                        custom_glass_uvs=dark_office_uvs, inward_recess=0.14, frame_thick=0.078,
                    )
                else:
                    build_perforated_facade_wall(ab, pa_r, pb_r, 0.36, h_anx, (), M["STUCCO_WHITE"], plinth_mat=M["PLINTH_CONC"])
            populate_poly_windows(
                ab, poly_anx, by, by + h_anx, 1, M, anc_x, anc_z, anc_y,
                seed=715, plinth_h=0.72, min_edge=3.5, win_w=2.10, win_h=1.45,
                bay_pitch=2.95, kind="office", frame_mat=M["ANTHRACITE"], add_rollladen_boxes=False,
                skip_edge_fn=lambda x0, z0, x1, z1: (min(z0, z1) < 199.8),
            )
            coll_boxes.append({
                "id": b["id"], "kind": "building",
                "cx": obb["cx"], "cz": obb["cz"], "length": obb["length"], "width": obb["width"],
                "yawDeg": obb["yawDeg"], "baseY": by, "height": round(h_anx + 0.28, 2),
            })

        elif role == "mozart_garage_diag_nw":
            cx_g, cz_g, l_g, w_g = safe_fit_obb_off_asphalt(
                obb["cx"], obb["cz"], obb["length"] - 0.2, obb["width"], obb["yawDeg"],
                shift_dir_world=(0.82, 0.57), ag=ag, margin=0.28,
            )
            add_garage_row_oriented(
                ab, cx_g, cz_g, by, l_g, w_g, obb["yawDeg"],
                door_side_world=(-0.82, -0.57), wall_mat=M["STUCCO_PRECAST"], M=M,
                anc_x=anc_x, anc_z=anc_z, anc_y=anc_y, h_front=2.62, h_back=2.48,
            )
            coll_boxes.append({
                "id": b["id"], "kind": "garage",
                "cx": cx_g, "cz": cz_g, "length": l_g, "width": w_g,
                "yawDeg": obb["yawDeg"], "baseY": by, "height": 2.70,
            })

        elif role == "mozart_garage_diag_se":
            cx_g, cz_g, l_g, w_g = safe_fit_obb_off_asphalt(
                obb["cx"], obb["cz"], obb["length"] - 0.2, obb["width"], obb["yawDeg"],
                shift_dir_world=(-0.82, -0.57), ag=ag, margin=0.28,
            )
            add_garage_row_oriented(
                ab, cx_g, cz_g, by, l_g, w_g, obb["yawDeg"],
                door_side_world=(0.82, 0.57), wall_mat=M["STUCCO_PRECAST"], M=M,
                anc_x=anc_x, anc_z=anc_z, anc_y=anc_y, h_front=2.62, h_back=2.48,
            )
            coll_boxes.append({
                "id": b["id"], "kind": "garage",
                "cx": cx_g, "cz": cz_g, "length": l_g, "width": w_g,
                "yawDeg": obb["yawDeg"], "baseY": by, "height": 2.70,
            })

        elif role == "mozart_garage_diag_sw_cap":
            if not any(ag.hit(px, pz, pad_m=0.18) for px, pz in b["poly"]):
                add_polygon_prism(
                    ab, b["poly"], by, by + 2.55, M["STUCCO_PRECAST"], M["ROOF_GRAVEL"],
                    anc_x, anc_z, anc_y, coping_mat=M["ANTHRACITE"], coping_h=0.14,
                )

        elif role == "mozart_garage_echelon":
            add_garage_row_oriented(
                ab, obb["cx"], obb["cz"], by, obb["width"], obb["length"], obb["yawDeg"] + 90.0,
                door_side_world=(0.57, -0.82), wall_mat=M["STUCCO_PRECAST"], M=M,
                anc_x=anc_x, anc_z=anc_z, anc_y=anc_y, n_bays=1, h_front=2.58, h_back=2.44,
            )
            coll_boxes.append({
                "id": b["id"], "kind": "garage",
                "cx": obb["cx"], "cz": obb["cz"], "length": obb["length"], "width": obb["width"],
                "yawDeg": obb["yawDeg"], "baseY": by, "height": 2.65,
            })

        elif role == "mozart_garage_se_aisle":
            add_garage_row_oriented(
                ab, obb["cx"], obb["cz"], by, obb["length"], obb["width"], obb["yawDeg"],
                door_side_world=(-0.82, -0.57), wall_mat=M["STUCCO_PRECAST"], M=M,
                anc_x=anc_x, anc_z=anc_z, anc_y=anc_y, n_bays=6, h_front=2.62, h_back=2.48,
            )
            coll_boxes.append({
                "id": b["id"], "kind": "garage",
                "cx": obb["cx"], "cz": obb["cz"], "length": obb["length"], "width": obb["width"],
                "yawDeg": obb["yawDeg"], "baseY": by, "height": 2.70,
            })

        elif role in ("widelot_garage_west", "widelot_garage_east", "widelot_garage_south_2bay"):
            door_dir = (0.82, 0.57) if role == "widelot_garage_west" else (-0.82, -0.57)
            add_garage_row_oriented(
                ab, obb["cx"], obb["cz"], by, obb["length"], obb["width"], obb["yawDeg"],
                door_side_world=door_dir, wall_mat=M["STUCCO_PRECAST"], M=M,
                anc_x=anc_x, anc_z=anc_z, anc_y=anc_y, h_front=2.64, h_back=2.48,
            )
            coll_boxes.append({
                "id": b["id"], "kind": "garage",
                "cx": obb["cx"], "cz": obb["cz"], "length": obb["length"], "width": obb["width"],
                "yawDeg": obb["yawDeg"], "baseY": by, "height": 2.72,
            })

        elif role == "widelot_curved_carport":
            cx_c, cz_c, l_c, w_c = safe_fit_obb_off_asphalt(
                obb["cx"], obb["cz"], obb["length"] - 0.8, obb["width"] - 0.8, obb["yawDeg"],
                shift_dir_world=(0.57, -0.82), ag=ag, margin=0.30,
            )
            add_covered_carport(
                ab, cx_c, cz_c, by, l_c, w_c, obb["yawDeg"],
                M=M, anc_x=anc_x, anc_z=anc_z, anc_y=anc_y,
                h_front=2.72, h_back=2.50, back_wall_side_world=(0.57, -0.82),
            )
            coll_boxes.append({
                "id": b["id"], "kind": "carport",
                "cx": cx_c, "cz": cz_c, "length": l_c, "width": w_c,
                "yawDeg": obb["yawDeg"], "baseY": by, "height": 2.80,
            })

    for cid, ccx, ccz, cL, cW, cyaw in [
        ("z7_widelot_carport_north_w", 968.5, 180.2, 22.0, 5.2, -10.5),
        ("z7_widelot_carport_north_e", 992.5, 176.2, 22.0, 5.2, -10.5),
    ]:
        rad = math.radians(cyaw)
        ux, uz = math.cos(rad), math.sin(rad)
        nx, nz = -uz, ux
        corners = [
            (ccx + s1 * 0.5 * cL * ux + s2 * 0.5 * cW * nx, ccz + s1 * 0.5 * cL * uz + s2 * 0.5 * cW * nz)
            for s1 in (-1, 1) for s2 in (-1, 1)
        ]
        if not ag.quad_hits(corners, pad_m=0.18):
            cy_base = float(ts.hgt_at(ccx, ccz))
            add_covered_carport(
                ab, ccx, ccz, cy_base, cL, cW, cyaw, M=M,
                anc_x=anc_x, anc_z=anc_z, anc_y=anc_y,
                h_front=2.48, h_back=2.28, back_wall_side_world=(0.0, -1.0),
            )
            coll_boxes.append({
                "id": cid, "kind": "carport",
                "cx": ccx, "cz": ccz, "length": cL, "width": cW,
                "yawDeg": cyaw, "baseY": round(cy_base, 2), "height": 2.55,
            })

    obj = ab.to_object("BZ_Z7_Klingmann_WideLot_Garages", mats)
    return _export_and_verify(obj, "bz_z7_klingmann_widelot_garages", anc_x, anc_z, anc_y, ag)


# ==============================================================================
# GLB 2 (2B): bz_z7_mozart_towers_3_9.glb (1:1 8-STORY MASSING, COLUMNS & STEPPED ROOF #54 & #55!)
# ==============================================================================
def build_glb_2b_mozart_towers(data, ts, ag, coll_boxes):
    _clear_scene()
    anc_x, anc_z = 1020.0, 265.0
    anc_y = float(ts.hgt_at(anc_x, anc_z))
    mats, M = create_z7_materials("mozart")
    ab = ArchBuilder()

    items = [b for b in data["buildings"] if b["bucket"] == "mozart_towers_3_9"]
    for idx, b in enumerate(items):
        role = b["role"]
        obb = b["obb"]
        by = float(b["base_y"])

        if role in ("mozart_3_yellow_tower", "mozart_5_white_tower", "mozart_7_tower", "mozart_9_tower"):
            # #54 (mozart_3_yellow_tower): 8 full visible stories above garage roof (th=26.6m), warm butter-yellow main slab,
            # pale blue-lavender recessed loggia spandrel column, and deeper warm-ochre right stairwell/shear wing!
            # #55 (mozart_5_white_tower): 8 full stories (th=26.7m), pale cream-grey main slab + warm ochre recessed loggia spandrel!
            th = 26.60 if role == "mozart_3_yellow_tower" else 26.70
            if role == "mozart_5_white_tower":
                w_main = M["STUCCO_MOZART5_CREAM"]
                w_shear = M["STUCCO_MOZART5_CREAM"]
                w_loggia = M["STUCCO_OCHRE"]
            elif role == "mozart_3_yellow_tower":
                w_main = M["STUCCO_BUTTER_YEL"]
                w_shear = M["STUCCO_OCHRE"]
                w_loggia = M["LOGGIA_LAVENDER_BLUE"]
            else:
                w_main = M["STUCCO_BUTTER_YEL"]
                w_shear = M["STUCCO_OCHRE"]
                w_loggia = M["STUCCO_OCHRE"]

            add_cruciform_tower(
                ab, b, n_floors=8, total_h=th, wall_mat=w_main,
                stripe_mat=M["STAIR_COL_GREY"], M=M, anc_x=anc_x, anc_z=anc_z, anc_y=anc_y,
                seed=730 + idx * 19, shear_wing_mat=w_shear, loggia_spandrel_mat=w_loggia,
                hero_mozart_wnw=True, shear_step=0.0,
            )
            coll_boxes.append({
                "id": b["id"], "kind": "building",
                "cx": obb["cx"], "cz": obb["cz"], "length": obb["length"], "width": obb["width"],
                "yawDeg": obb["yawDeg"], "baseY": by, "height": round(th + 0.85, 2),
            })

        elif role == "mozart_east_garage_row":
            door_dir = (-0.82, -0.57) if (obb["cx"] > 1070.0) else (0.82, 0.57)
            add_garage_row_oriented(
                ab, obb["cx"], obb["cz"], by, obb["length"], obb["width"], obb["yawDeg"],
                door_side_world=door_dir, wall_mat=M["STUCCO_PRECAST"], M=M,
                anc_x=anc_x, anc_z=anc_z, anc_y=anc_y, h_front=2.62, h_back=2.48,
            )
            coll_boxes.append({
                "id": b["id"], "kind": "garage",
                "cx": obb["cx"], "cz": obb["cz"], "length": obb["length"], "width": obb["width"],
                "yawDeg": obb["yawDeg"], "baseY": by, "height": 2.70,
            })

    obj = ab.to_object("BZ_Z7_Mozart_Towers_3_9", mats)
    return _export_and_verify(obj, "bz_z7_mozart_towers_3_9", anc_x, anc_z, anc_y, ag)


# ==============================================================================
# GLB 3: bz_z7_tha_west_11_29.glb (1:1 HERO THA #19 ARCHED STAIRWELL & THA #27 BALCONIES!)
# ==============================================================================
def _build_hero_tha19_frontage_and_arch(ab, b, ts, ag, M, anc_x, anc_z, anc_y, eave_h):
    """
    Exact 1:1 architectural & streetscape frontage for 19 Theodor-Heuss-Allee (step_364_shot_1_sv_tha_19_south.png!):
      - Muted sage-olive central stairwell projection + truncated hipped-gable crown
      - 3x9 near-black anthracite mullion grid (7 rectangular tiers + 2 semicircular arched tiers x 3 columns)
        with recessed THA7WindowAtlasDE glass panes & visible 3D interior stairwell landings behind glass (#61!)
      - ONLY 3 stacked small dark-framed square windows on the RIGHT of the 3x9 stairwell (ZERO fake left windows! #61)
      - 16 cm INWARD-RECESSED plaster window reveals w/ thick dark black-brown frames & subtle sill drip-stain AO (#61)
      - Galvanized vertical rainwater downpipes flanking BOTH sides of stairwell + #19/#21 right seam
      - Warm cream concrete entrance canopy + recessed dark-brown glazed entrance door w/ mailbox slots + "19" plaque
      - 2 green + 1 yellow + 1 black tall 240L wheeled waste bins (Muelltonnen) + small turquoise notice sign
      - Organic rounded trimmed boxwood shrub left of entrance + 4 natural/trimmed organic shrubs right of entrance!
    """
    obb = b["obb"]
    by = float(b["base_y"])
    c, u, n, L, W = obb_frame_blender(obb, by, anc_x, anc_z, anc_y)
    # Outward normal pointing NNW toward Theodor-Heuss-Allee (+Y in Blender local space)
    fn = n if n.y >= 0.0 else -n
    # Viewer's RIGHT when looking at the facade from Theodor-Heuss-Allee
    fu = UP.cross(fn).normalized()

    def surf_local_z(lx, ly):
        return float(ts.surface_y(anc_x + lx, anc_z - ly)) - anc_y

    # Center of #19's 5.12m sage-olive arched stairwell projection along the front wall
    tc = c + fn * (0.5 * W + 0.34)
    z_g_tc = surf_local_z(tc.x, tc.y) - (by - anc_y)

    # Dark red-brown plinth & side cheeks of the muted sage-olive projecting stairwell bay
    ab.add_obox(tc, fu, fn, -2.56, 2.56, -0.56, 0.34, -SKIRT_DEPTH, 0.48, M["PLINTH_RED"], uv=2.2)
    # Side return cheeks of stairwell bay (left x=-2.56, right x=+2.56) + rear closure
    ab.add_obox(tc, fu, fn, -2.56, -2.42, -0.56, 0.34, 0.48, eave_h + 1.25, M["STUCCO_SAGE"], uv=2.8)
    ab.add_obox(tc, fu, fn, 2.42, 2.56, -0.56, 0.34, 0.48, eave_h + 1.25, M["STUCCO_SAGE"], uv=2.8)

    # Perforated front face of sage-olive stairwell (y = +0.34): cutouts for entrance door, rectangular 3x7 arch body,
    # and ONLY the 3 stacked small square windows on the RIGHT (sx_side = +1.86; ZERO windows on the left!)
    hw_curt = 1.12
    z_bot_curt = 2.86
    z_spring = 8.76
    tier_h = (z_spring - z_bot_curt) / 7.0
    z_arch_top = z_spring + hw_curt  # 9.88m graceful semicircular apex rising cleanly inside bay!
    sq_r_x0, sq_r_x1 = 2.56 + (1.86 - 0.34), 2.56 + (1.86 + 0.34)
    z_door_b = max(0.48, z_g_tc + 0.04)
    stair_front_ops = [
        (2.56 - 1.02, 2.56 + 0.72, z_door_b, 2.48),
        (2.56 - hw_curt, 2.56 + hw_curt, z_bot_curt, z_spring),
    ]
    for sz_s in (2.98, 5.62, 8.26):
        stair_front_ops.append((sq_r_x0, sq_r_x1, sz_s, sz_s + 0.68))

    p_st_l = tc - fu * 2.56 + fn * 0.34
    p_st_r = tc + fu * 2.56 + fn * 0.34
    build_perforated_facade_wall(ab, p_st_l, p_st_r, 0.48, z_spring, stair_front_ops, M["STUCCO_SAGE"])

    # Upper sage-olive spandrel above z_spring AROUND the true semicircular arch (radius = 1.12m) + truncated gable crown!
    z_c0 = max(eave_h + 1.20, z_arch_top + 1.06)  # 10.95m: leaves full 1.07m olive spandrel above arch apex!
    z_c1 = eave_h + 2.52
    ar_r = hw_curt
    n_arch_segs = 16
    # Left & right vertical strips flanking the semicircle from z_spring..z_c0
    ab.add_quad(
        tc - fu * 2.56 + fn * 0.34 + UP * z_spring,
        tc - fu * ar_r + fn * 0.34 + UP * z_spring,
        tc - fu * ar_r + fn * 0.34 + UP * z_c0,
        tc - fu * 2.56 + fn * 0.34 + UP * z_c0,
        [(0, 0), (1.4, 0), (1.4, 2.1), (0, 2.1)], M["STUCCO_SAGE"],
    )
    ab.add_quad(
        tc + fu * ar_r + fn * 0.34 + UP * z_spring,
        tc + fu * 2.56 + fn * 0.34 + UP * z_spring,
        tc + fu * 2.56 + fn * 0.34 + UP * z_c0,
        tc + fu * ar_r + fn * 0.34 + UP * z_c0,
        [(0, 0), (1.4, 0), (1.4, 2.1), (0, 2.1)], M["STUCCO_SAGE"],
    )
    # Arch spandrel fan triangles (from circle to exact top-left & top-right corners at z_c0) + DEEP 0.50m recessed arched reveal soffit!
    y_gl = -0.16
    y_rev = y_gl - 0.02
    for ai in range(n_arch_segs):
        a0 = math.pi * (ai / n_arch_segs)
        a1 = math.pi * ((ai + 1) / n_arch_segs)
        c0, s0 = math.cos(a0), math.sin(a0)
        c1, s1 = math.cos(a1), math.sin(a1)
        pa_f = tc + fu * (ar_r * c0) + fn * 0.34 + UP * (z_spring + ar_r * s0)
        pb_f = tc + fu * (ar_r * c1) + fn * 0.34 + UP * (z_spring + ar_r * s1)
        pa_b = tc + fu * (ar_r * c0) + fn * y_rev + UP * (z_spring + ar_r * s0)
        pb_b = tc + fu * (ar_r * c1) + fn * y_rev + UP * (z_spring + ar_r * s1)
        p_corner = tc + fu * (ar_r if c0 + c1 >= 0.0 else -ar_r) + fn * 0.34 + UP * z_c0
        # Orient triangle outward (+fn)
        if (pb_f - p_corner).cross(pa_f - p_corner).dot(fn) < 0.0:
            ab.add_tri(p_corner, pa_f, pb_f, [(0.5, 0.5), (0.2, 0.2), (0.8, 0.2)], M["STUCCO_SAGE"])
        else:
            ab.add_tri(p_corner, pb_f, pa_f, [(0.5, 0.5), (0.8, 0.2), (0.2, 0.2)], M["STUCCO_SAGE"])
        # Deep inward arched plaster reveal soffit (y = 0.34 back to y_rev = -0.18, faces toward arch center)
        in_dir = (tc + fn * 0.05 + UP * z_spring) - (0.5 * (pa_f + pb_b))
        if (pb_f - pa_f).cross(pb_b - pa_f).dot(in_dir) < 0.0:
            ab.add_quad(pa_f, pb_b, pa_b, pb_f, [(0, 0), (0.5, 0), (0.5, 0.50), (0, 0.50)], M["STUCCO_SAGE"])
        else:
            ab.add_quad(pa_f, pb_f, pb_b, pa_b, [(0, 0), (0.5, 0), (0.5, 0.50), (0, 0.50)], M["STUCCO_SAGE"])
    # Center top spandrel triangle between top-left/top-right corners at z_c0 and arch apex
    p_apex_f = tc + fn * 0.34 + UP * z_arch_top
    ab.add_tri(
        tc - fu * ar_r + fn * 0.34 + UP * z_c0,
        tc + fu * ar_r + fn * 0.34 + UP * z_c0,
        p_apex_f,
        [(0, 0.5), (1.0, 0.5), (0.5, 0.1)], M["STUCCO_SAGE"],
    )
    # Left & right vertical plaster reveal cheeks of the 3x9 stairwell cutout (y = y_rev..0.34)
    ab.add_quad(
        tc - fu * ar_r + fn * y_rev + UP * z_bot_curt,
        tc - fu * ar_r + fn * 0.34 + UP * z_bot_curt,
        tc - fu * ar_r + fn * 0.34 + UP * z_spring,
        tc - fu * ar_r + fn * y_rev + UP * z_spring,
        [(0, 0), (0.50, 0), (0.50, 2.5), (0, 2.5)], M["STUCCO_SAGE"],
    )
    ab.add_quad(
        tc + fu * ar_r + fn * 0.34 + UP * z_bot_curt,
        tc + fu * ar_r + fn * y_rev + UP * z_bot_curt,
        tc + fu * ar_r + fn * y_rev + UP * z_spring,
        tc + fu * ar_r + fn * 0.34 + UP * z_spring,
        [(0, 0), (0.50, 0), (0.50, 2.5), (0, 2.5)], M["STUCCO_SAGE"],
    )
    # Bottom threshold reveal of the recessed opening (z_bot_curt, y 0.34 -> y_rev)
    ab.add_quad(
        tc - fu * ar_r + fn * y_rev + UP * z_bot_curt,
        tc + fu * ar_r + fn * y_rev + UP * z_bot_curt,
        tc + fu * ar_r + fn * 0.34 + UP * z_bot_curt,
        tc - fu * ar_r + fn * 0.34 + UP * z_bot_curt,
        [(0, 0), (2.2, 0), (2.2, 0.5), (0, 0.5)], M["STUCCO_SAGE"],
    )
    # DEEP RECESSED GLULAM (BSH laminated timber) outer arch surround ring + deep return cheeks + inner recessed timber arch/posts/transoms
    glulam_m = M["GLULAM"]
    ar_mold_r = ar_r + 0.105
    for ai in range(n_arch_segs):
        a0 = math.pi * (ai / n_arch_segs)
        a1 = math.pi * ((ai + 1) / n_arch_segs)
        c0, s0 = math.cos(a0), math.sin(a0)
        c1, s1 = math.cos(a1), math.sin(a1)
        q_o0 = tc + fu * (ar_r * c0) + fn * 0.375 + UP * (z_spring + ar_r * s0)
        q_o1 = tc + fu * (ar_r * c1) + fn * 0.375 + UP * (z_spring + ar_r * s1)
        q_o2 = tc + fu * (ar_mold_r * c1) + fn * 0.375 + UP * (z_spring + ar_mold_r * s1)
        q_o3 = tc + fu * (ar_mold_r * c0) + fn * 0.375 + UP * (z_spring + ar_mold_r * s0)
        ab.add_quad(q_o3, q_o2, q_o1, q_o0, [(0, 0), (0.3, 0), (0.3, 0.115), (0, 0.115)], glulam_m)
        q_r0 = tc + fu * (ar_r * c0) + fn * y_rev + UP * (z_spring + ar_r * s0)
        q_r1 = tc + fu * (ar_r * c1) + fn * y_rev + UP * (z_spring + ar_r * s1)
        in_dir = (tc + fn * 0.05 + UP * z_spring) - (0.5 * (q_o0 + q_r1))
        if (q_o1 - q_o0).cross(q_r1 - q_o0).dot(in_dir) < 0.0:
            ab.add_quad(q_o0, q_r1, q_r0, q_o1, [(0, 0.5), (0.5, 0.5), (0.5, 0), (0, 0)], glulam_m)
        else:
            ab.add_quad(q_o0, q_o1, q_r1, q_r0, [(0, 0), (0.3, 0), (0.3, 0.5), (0, 0.5)], glulam_m)
    y_ar = y_gl + 0.065
    for ai in range(n_arch_segs):
        a0 = math.pi * (ai / n_arch_segs)
        a1 = math.pi * ((ai + 1) / n_arch_segs)
        c0, s0 = math.cos(a0), math.sin(a0)
        c1, s1 = math.cos(a1), math.sin(a1)
        r_in = ar_r - 0.105
        r_out = ar_r
        p_a0 = tc + fu * (r_in * c0) + fn * y_ar + UP * (z_spring + r_in * s0)
        p_a1 = tc + fu * (r_in * c1) + fn * y_ar + UP * (z_spring + r_in * s1)
        p_b0 = tc + fu * (r_out * c0) + fn * y_ar + UP * (z_spring + r_out * s0)
        p_b1 = tc + fu * (r_out * c1) + fn * y_ar + UP * (z_spring + r_out * s1)
        ab.add_quad(p_b0, p_b1, p_a1, p_a0, [(0, 0), (0.3, 0), (0.3, 0.11), (0, 0.11)], glulam_m)
        p_a0b = p_a0 - fn * 0.10
        p_a1b = p_a1 - fn * 0.10
        in_d = (tc + fn * 0.05 + UP * (z_spring - 0.5)) - (0.5 * (p_a0 + p_a1b))
        if (p_a1 - p_a0).cross(p_a1b - p_a0).dot(in_d) < 0.0:
            ab.add_quad(p_a0, p_a1b, p_a0b, p_a1, [(0, 0), (0.3, 0), (0.3, 0.1), (0, 0.1)], glulam_m)
        else:
            ab.add_quad(p_a0, p_a1, p_a1b, p_a0b, [(0, 0), (0.3, 0), (0.3, 0.1), (0, 0.1)], glulam_m)
    y_gpost = y_gl + 0.06
    for gi_m, mx in enumerate((-hw_curt, -hw_curt / 3.0, hw_curt / 3.0, hw_curt)):
        z_arch_hit = z_spring + math.sqrt(max(0.0, (ar_r - 0.105) ** 2 - mx * mx))
        hw_gb = 0.068 if gi_m in (0, 3) else 0.050
        ab.add_obox(tc, fu, fn, mx - hw_gb, mx + hw_gb, y_gpost - 0.075, y_gpost + 0.035,
                    z_bot_curt, z_arch_hit, glulam_m, uv=1.2)
    for gi_z, mz in enumerate((z_bot_curt, z_bot_curt + tier_h * 2.0, z_bot_curt + tier_h * 4.0, z_spring)):
        hw_gz = hw_curt - 0.08 if gi_z < 3 else math.sqrt(max(0.1, (ar_r - 0.105) ** 2 - 0.05 ** 2))
        hb_z = 0.070 if gi_z in (0, 3) else 0.046
        ab.add_obox(tc, fu, fn, -hw_gz, hw_gz, y_gpost - 0.075, y_gpost + 0.035,
                    mz - hb_z, mz + hb_z, glulam_m, uv=1.2)
    # Remove old protruding plaster arch-tube molding; outer glulam arch replaces it cleanly.
    # Recessed cellar window openings + 3D recessed basement window frames (Kellerfenster) in dark-red plinth (step_364_shot_1!)
    for sx_cel in (-1.88, 1.88):
        cc = tc + fu * sx_cel + fn * 0.33
        ab.add_obox(cc, fu, fn, -0.38, 0.38, -0.14, 0.025, 0.12, 0.48, M["PLINTH_CONC"], uv=0.8)
        ab.add_obox(cc, fu, fn, -0.32, 0.32, -0.06, 0.015, 0.16, 0.44, M["UMBER_FRAME"], uv=0.6)
        ab.add_obox(cc, fu, fn, -0.28, 0.28, -0.04, 0.022, 0.19, 0.41, M["CELLAR_GLASS"], uv=0.8)
        ab.add_obox(cc, fu, fn, -0.015, 0.015, -0.03, 0.030, 0.19, 0.41, M["UMBER_FRAME"], uv=0.5)
        # Subtle drip stain below sill
        ab.add_quad(
            cc - fu * 0.32 + fn * 0.012 + UP * 0.04, cc + fu * 0.32 + fn * 0.012 + UP * 0.04,
            cc + fu * 0.28 + fn * 0.012 + UP * 0.13, cc - fu * 0.28 + fn * 0.012 + UP * 0.13,
            [(0, 0), (0.3, 0), (0.3, 0.1), (0, 0.1)], M["DRIP_STAIN_AO"],
        )

    # Truncated hipped-gable crown capping the sage-olive stairwell projection above the arch!
    p_bl = tc - fu * 2.56 + fn * 0.34 + UP * z_c0
    p_br = tc + fu * 2.56 + fn * 0.34 + UP * z_c0
    p_tl = tc - fu * 0.92 + fn * 0.34 + UP * z_c1
    p_tr = tc + fu * 0.92 + fn * 0.34 + UP * z_c1
    ab.add_quad(p_bl, p_br, p_tr, p_tl, [(0, 0), (1.8, 0), (1.3, 0.5), (0.5, 0.5)], M["STUCCO_SAGE"])
    ab.add_quad(p_bl, p_tl, p_tl - fn * 0.96, p_bl - fn * 0.96, [(0, 0), (1, 0), (1, 0.5), (0, 0.5)], M["ROOF_SLATE_DARK"])
    ab.add_quad(p_tr, p_br, p_br - fn * 0.96, p_tr - fn * 0.96, [(0, 0), (1, 0), (1, 0.5), (0, 0.5)], M["ROOF_SLATE_DARK"])
    ab.add_quad(p_tl, p_tr, p_tr - fn * 0.96, p_tl - fn * 0.96, [(0, 0), (1, 0), (1, 0.5), (0, 0.5)], M["ROOF_SLATE_DARK"])

    # Warm cream concrete cantilevered entrance canopy + 16cm-recessed dark-umber glazed door + "19" plaque
    ab.add_obox(tc, fu, fn, -2.68, 2.68, 0.20, 1.56, 2.48, 2.82, M["CREAM_CANOPY"], uv=1.6)
    y_dr19 = 0.18
    for s_d, x_d in ((-1.0, -1.02), (1.0, 0.72)):
        p_f0 = tc + fu * x_d + fn * 0.34 + UP * z_door_b
        p_b0 = tc + fu * x_d + fn * y_dr19 + UP * z_door_b
        p_b1 = tc + fu * x_d + fn * y_dr19 + UP * 2.48
        p_f1 = tc + fu * x_d + fn * 0.34 + UP * 2.48
        if s_d < 0:
            ab.add_quad(p_b0, p_f0, p_f1, p_b1, [(0, 0), (0.2, 0), (0.2, 1), (0, 1)], M["STUCCO_SAGE"])
        else:
            ab.add_quad(p_f0, p_b0, p_b1, p_f1, [(0, 0), (0.2, 0), (0.2, 1), (0, 1)], M["STUCCO_SAGE"])
    ab.add_quad(
        tc - fu * 1.02 + fn * y_dr19 + UP * max(-0.15, z_g_tc + 0.04),
        tc + fu * 0.72 + fn * y_dr19 + UP * max(-0.15, z_g_tc + 0.04),
        tc + fu * 0.72 + fn * y_dr19 + UP * 2.48,
        tc - fu * 1.02 + fn * y_dr19 + UP * 2.48,
        [(0, 0), (1, 0), (1, 1), (0, 1)], M["ENT_DOOR"],
    )
    u0_p, v0_p, u1_p, v1_p = Z7_SIGN_UVS["plaque_19"]
    ab.add_quad(
        tc - fu * 1.52 + fn * 0.348 + UP * 1.92,
        tc - fu * 1.30 + fn * 0.348 + UP * 1.92,
        tc - fu * 1.30 + fn * 0.348 + UP * 2.12,
        tc - fu * 1.52 + fn * 0.348 + UP * 2.12,
        [(u0_p, v0_p), (u1_p, v0_p), (u1_p, v1_p), (u0_p, v1_p)], M["SIGNS_OPAQUE"],
    )

    # 3D interior stairwell back wall, landing slabs & diagonal stair flights behind the deep recessed 3x9 glass wall (#61!)
    ab.add_obox(tc, fu, fn, -hw_curt - 0.05, hw_curt + 0.05, -0.44, -0.36, z_bot_curt - 0.1, z_spring + ar_r, M["STAIR_LANDING_INT"], uv=2.2)
    for lz_i in (4.15, 6.95, 9.75):
        ab.add_obox(tc, fu, fn, -hw_curt, hw_curt, -0.36, y_gl - 0.015, lz_i - 0.12, lz_i + 0.12, M["STAIR_LANDING_INT"], uv=1.4)
    for z_f0, z_f1 in ((2.90, 4.15), (4.15, 6.95), (6.95, 9.75)):
        ab.add_quad(
            tc - fu * 0.92 + fn * (y_gl - 0.03) + UP * z_f0,
            tc + fu * 0.92 + fn * (y_gl - 0.03) + UP * z_f1,
            tc + fu * 0.92 + fn * (y_gl - 0.34) + UP * z_f1,
            tc - fu * 0.92 + fn * (y_gl - 0.34) + UP * z_f0,
            [(0, 0), (1, 0), (1, 1), (0, 1)], M["STAIR_LANDING_INT"],
        )
        for stp_i in range(7):
            t_st = (stp_i + 0.5) / 7.0
            x_t = (-0.86 + 1.72 * t_st)
            z_t = z_f0 + (z_f1 - z_f0) * t_st
            ab.add_obox(tc, fu, fn, x_t - 0.12, x_t + 0.12, y_gl - 0.36, y_gl - 0.06,
                        z_t - 0.07, z_t + 0.025, M["STAIR_LANDING_INT"], uv=1.0)

    # ICONIC 3x9 ARCHED NEAR-BLACK ANTHRACITE STAIRWELL CURTAIN WALL (3 columns x 9 tiers: 7 rect + 2 arch!)
    arch_m = M["ARCH_ANTHRACITE"]
    stair_gl_m = M["ARCH_STAIR_GLASS"]
    tier_h = (z_spring - z_bot_curt) / 7.0
    col_edges = [-hw_curt, -hw_curt / 3.0, hw_curt / 3.0, hw_curt]

    for ri in range(7):
        rz0 = z_bot_curt + ri * tier_h
        rz1 = rz0 + tier_h
        for ci in range(3):
            cx0, cx1 = col_edges[ci], col_edges[ci + 1]
            ab.add_quad(
                tc + fu * cx0 + fn * y_gl + UP * rz0,
                tc + fu * cx1 + fn * y_gl + UP * rz0,
                tc + fu * cx1 + fn * y_gl + UP * rz1,
                tc + fu * cx0 + fn * y_gl + UP * rz1,
                [(0, 0), (1, 0), (1, 1), (0, 1)], stair_gl_m,
            )

    # Semicircular arched glass fanlight (z_spring=10.28 .. 11.40, radius = 1.12m) + near-black outer arch frame!
    ar_c = tc + fn * y_gl + UP * z_spring
    for ai in range(n_arch_segs):
        a0 = math.pi * (ai / n_arch_segs)
        a1 = math.pi * ((ai + 1) / n_arch_segs)
        c0, s0 = math.cos(a0), math.sin(a0)
        c1, s1 = math.cos(a1), math.sin(a1)
        p_a0 = ar_c + fu * (ar_r * c0) + UP * (ar_r * s0)
        p_a1 = ar_c + fu * (ar_r * c1) + UP * (ar_r * s1)
        ab.add_tri(ar_c, p_a0, p_a1, [(0.5, 0.0), (0.5 + 0.5 * c0, s0), (0.5 + 0.5 * c1, s1)], stair_gl_m)
        ab.add_tube(p_a0 + fn * 0.042, p_a1 + fn * 0.042, 0.058, arch_m, segs=5)

    # 3D near-black anthracite vertical mullions & horizontal transoms (sRGB ~ 32,34,36!)
    for idx_m, mx in enumerate(col_edges):
        z_arch_hit = z_spring + math.sqrt(max(0.0, ar_r * ar_r - mx * mx))
        hw_bar = 0.052 if idx_m in (0, 3) else 0.042
        ab.add_obox(tc, fu, fn, mx - hw_bar, mx + hw_bar, y_gl - 0.015, y_gl + 0.078,
                    z_bot_curt - 0.04, z_arch_hit, arch_m, uv=1.0)
    for ri in range(8):
        mz = z_bot_curt + ri * tier_h
        ab.add_obox(tc, fu, fn, -hw_curt - 0.03, hw_curt + 0.03, y_gl - 0.015, y_gl + 0.078,
                    mz - 0.038, mz + 0.038, arch_m, uv=1.0)
    mz_mid_arch = z_spring + 0.56
    hw_mid_arch = math.sqrt(max(0.1, ar_r * ar_r - 0.56 * 0.56))
    ab.add_obox(tc, fu, fn, -hw_mid_arch, hw_mid_arch, y_gl - 0.015, y_gl + 0.078,
                mz_mid_arch - 0.036, mz_mid_arch + 0.036, arch_m, uv=1.0)

    # ONLY the 3 stacked small square dark-framed windows on the RIGHT of the 3x9 stairwell (#61!)
    for fi_s, sz_s in enumerate((2.98, 5.76, 8.54)):
        add_dark_umber_tha7_window(
            ab, p_st_l, fu, sq_r_x0, sq_r_x1, sz_s, sz_s + 0.68,
            M["WIN_THA7"], M["STUCCO_SAGE"], M["ARCH_ANTHRACITE"], M["ALUM_SILL"],
            seed=819, floor_idx=fi_s, col_idx=1, two_pane=False,
            custom_glass_uvs=((0.030, 0.572, 0.102, 0.945), (0.030, 0.572, 0.102, 0.945)),
            inward_recess=0.15, frame_thick=0.056, drip_stain_mat=M["DRIP_STAIN_AO"],
        )

    # Twin galvanized vertical rainwater downpipes flanking left & right edges of stairwell projection + #19/#21 seam!
    for dp_x in (-2.58, 2.58):
        p_top_dp = tc + fu * dp_x + fn * 0.38 + UP * (eave_h + 0.36)
        p_bot_dp = tc + fu * dp_x + fn * 0.38 + UP * (-0.45)
        ab.add_tube(p_top_dp, p_bot_dp, 0.048, M["ALUM_SILL"], segs=5)
        for bz_k in (1.5, 4.5, 7.5):
            ab.add_obox(tc + fu * dp_x + fn * 0.36, fu, fn, -0.065, 0.065, -0.04, 0.065, bz_k, bz_k + 0.045, M["ANTHRACITE"], uv=0.5)
    p_seam = tc + fu * (0.5 * L - 0.12) - fn * 0.28
    ab.add_tube(p_seam + UP * (eave_h + 0.36), p_seam + UP * (-0.45), 0.048, M["ALUM_SILL"], segs=5)

    # Threshold landing pad under #19 canopy (+UP normal)
    p_th0 = tc - fu * 1.32 + fn * 0.20
    p_th1 = tc + fu * 1.32 + fn * 0.20
    p_th2 = tc + fu * 1.32 + fn * 1.60
    p_th3 = tc - fu * 1.32 + fn * 1.60
    pts_th = [Vector((p.x, p.y, surf_local_z(p.x, p.y) + 0.038)) for p in (p_th0, p_th3, p_th2, p_th1)]
    if (pts_th[1] - pts_th[0]).cross(pts_th[2] - pts_th[0]).z < 0.0:
        pts_th = [pts_th[0], pts_th[3], pts_th[2], pts_th[1]]
    ab.add_quad(pts_th[0], pts_th[1], pts_th[2], pts_th[3], [(0, 0), (0, 1.0), (1.9, 1.0), (1.9, 0)], M["PAVER_GREY"])

    # Perforated 16cm-INWARD-RECESSED left & right cream-beige wings of THA #19 (#61)!
    dark_casement_uvs = ((0.285, 0.185, 0.352, 0.425), (0.538, 0.185, 0.600, 0.425))
    warm_casement_uvs = ((0.285, 0.185, 0.352, 0.425), (0.156, 0.082, 0.220, 0.435))
    cool_casement_uvs = ((0.538, 0.185, 0.600, 0.425), (0.285, 0.185, 0.352, 0.425))

    def _build_perforated_wing_2cols(wx0, wz0, wx1, wz1, cols_spec, plinth_specs, wall_m, seed_w):
        pa = w2l(wx0, wz0, by, anc_x, anc_z, anc_y)
        pb = w2l(wx1, wz1, by, anc_x, anc_z, anc_y)
        uw = (pb - pa).normalized()
        nw = uw.cross(UP).normalized()
        w_ops = []
        for cx0, cx1, _is_2p in cols_spec:
            for z_fl in (1.24, 4.04, 6.84):
                w_ops.append((cx0, cx1, z_fl, z_fl + 1.28))
        p_ops = []
        p_boxes = []
        for pcx, pw in plinth_specs:
            pcc = pa + uw * pcx
            z_g_here = surf_local_z(pcc.x, pcc.y) - (by - anc_y)
            zp0 = max(0.38, z_g_here + 0.06)
            zp1 = min(0.82, zp0 + 0.32)
            p_ops.append((pcx - 0.5 * pw, pcx + 0.5 * pw, zp0, zp1))
            p_boxes.append((pcx, pw, zp0, zp1))

        build_perforated_facade_wall(
            ab, pa, pb, 0.86, eave_h, w_ops, wall_m,
            plinth_mat=M["PLINTH_RED"], plinth_openings=p_ops,
        )
        for c_i, (cx0, cx1, is_2p) in enumerate(cols_spec):
            for fl_i, z_fl in enumerate((1.24, 4.04, 6.84)):
                uv_pair = warm_casement_uvs if (fl_i == 0 and is_2p and seed_w == 919) else (
                    cool_casement_uvs if ((fl_i + c_i) % 2 == 0) else dark_casement_uvs
                )
                add_dark_umber_tha7_window(
                    ab, pa, uw, cx0, cx1, z_fl, z_fl + 1.28,
                    M["WIN_THA7"], wall_m, M["UMBER_FRAME"], M["ALUM_SILL"],
                    seed=seed_w, floor_idx=fl_i, col_idx=c_i, two_pane=is_2p,
                    custom_glass_uvs=uv_pair, inward_recess=0.16, frame_thick=0.098,
                    drip_stain_mat=M["DRIP_STAIN_AO"],
                )
        for pcx, pw, zp0, zp1 in p_boxes:
            pcc = pa + uw * pcx
            ab.add_obox(pcc, uw, nw, -0.5 * pw, 0.5 * pw, -0.14, 0.005, zp0, zp1, M["WHITE_TRIM"], uv=0.8)
            ab.add_obox(pcc, uw, nw, -0.5 * pw + 0.04, 0.5 * pw - 0.04, -0.12, -0.02, zp0 + 0.03, zp1 - 0.03, M["CELLAR_GLASS"], uv=0.8)

    # Center-right cream-beige wing of #19 (edge 20: 677.26,200.84 -> 671.78,203.44, len=6.07m):
    # Left 1-leaf window (behind/beside lamppost) + Right wider 2-leaf casement window (1:1 crop_59_61_tha19_windows_sign.png!)
    _build_perforated_wing_2cols(
        677.26, 200.84, 671.78, 203.44,
        cols_spec=[(0.72, 1.76, False), (3.04, 4.68, True)],
        plinth_specs=[(1.24, 0.64), (3.86, 0.78)],
        wall_m=M["STUCCO_CREAM"], seed_w=919,
    )
    # Left cream-beige wing of #19 behind tree (edge 16: 688.10,195.72 -> 682.58,198.34, len=6.11m):
    _build_perforated_wing_2cols(
        688.10, 195.72, 682.58, 198.34,
        cols_spec=[(1.40, 3.04, True), (4.32, 5.36, False)],
        plinth_specs=[(2.22, 0.78), (4.84, 0.64)],
        wall_m=M["STUCCO_CREAM"], seed_w=918,
    )

    # Small turquoise GWG notice sign on thin galvanized post right beside the green bins
    p_ts = tc + fu * 2.15 + fn * 1.55
    if not ag.hit(anc_x + p_ts.x, anc_z - p_ts.y, pad_m=0.25):
        p_ts_g = Vector((p_ts.x, p_ts.y, surf_local_z(p_ts.x, p_ts.y)))
        ab.add_sign_board(p_ts_g, fu, 1.52, 0.44, 0.28, Z7_SIGN_UVS["turquoise_info"],
                          M["ALUM_SILL"], M["SIGNS_OPAQUE"], M["ALUM_SILL"])

    # Strictly ONLY the 4 authentic wheeled bins (2 green + 1 yellow-lid + 1 black) right of the entrance walkway!
    bin_specs = [
        (1.22, 1.92, M["BIN_GREEN"], M["BIN_GREEN"]),
        (1.88, 1.95, M["BIN_GREEN"], M["BIN_GREEN"]),
        (1.98, 2.86, M["BIN_BLACK"], M["BIN_YELLOW"]),
        (2.08, 3.82, M["BIN_BLACK"], M["BIN_BLACK"]),
    ]
    for bx_off, by_off, b_body, b_lid in bin_specs:
        bp = tc + fu * bx_off + fn * by_off
        if not ag.hit(anc_x + bp.x, anc_z - bp.y, pad_m=0.28):
            bp_g = Vector((bp.x, bp.y, surf_local_z(bp.x, bp.y) + 0.02))
            add_tall_240l_wheeled_bin(ab, bp_g, fu, fn, b_body, b_lid, M["ANTHRACITE"])

    shrub_specs = [
        (-3.65, 1.35, 1.32, 0.88, 1.26, 8191, False),
        (2.74, 3.62, 0.48, 0.46, 0.88, 8192, False),
        (5.12, 1.75, 0.42, 0.38, 0.36, 8193, False),
        (8.20, 1.55, 1.34, 0.98, 1.42, 8194, True),
        (10.70, 1.45, 1.42, 0.94, 1.14, 8195, True),
    ]
    for sx_o, sy_o, s_rx, s_ry, s_h, s_sd, s_wild in shrub_specs:
        sp = tc + fu * sx_o + fn * sy_o
        if not ag.hit(anc_x + sp.x, anc_z - sp.y, pad_m=s_ry + 0.22):
            add_organic_shrub_dome(
                ab, (sp.x, sp.y), fu, s_rx, s_ry, s_h, surf_local_z,
                M["HEDGE_CORE"], M["HEDGE_LEAF"], seed=s_sd, card_size=0.54, natural_wild=s_wild,
            )


def _build_hero_tha27_frontage(ab, b_left, b_stair, b_right, ts, fgm_w, ag, M, anc_x, anc_z, anc_y, eave_l, eave_s, eave_r):
    """
    Exact 1:1 architectural & forecourt rebuild for 27 Theodor-Heuss-Allee (#67, #68, #69, #70!):
      - #67: 15-16 cm INWARD-RECESSED window reveals w/ thick dark-brown frames across all 3 wings:
          * Left 2-story Fahrschule wing (z7_b_083): wide 2-leaf Fahrschule shopfront window sitting cleanly ABOVE
            the rounded boxwood hedge + aligned wide 2-leaf 1.OG window directly above!
          * Recessed yellow stairwell (z7_b_044): 3 stacked asymmetric 3-pane dark-brown stairwell windows
            (wide left pane + right half split horizontally into upper & lower panes!)
          * Right yellow balcony wing (z7_b_086): recessed dark-brown windows & balcony doors + light-grey Rollladen
            roller shutters on 2.OG center-right and DG attic windows!
      - #68: Sloped planted soil/groundcover garden bed replacing ALL bare grey concrete under the bushes, filled
            with a dense low-branching purple Blutpflaume shrub + lush green shrub bank!
      - #69: Clean overhanging dark-slate tiled pitched roof eaves + half-round zinc gutters over stairwell &
            balconies + stepped 4th-story (DG) butter-yellow attic dormer wall (0 stray dark roof triangle!)
      - #70: 3 gentle weathered dark clinker-brick terrace landings w/ Rollschicht brick-on-edge nosings, left
            concrete edging curb, right stepped brick curb, flush cast-iron manhole on middle landing, ZERO fake
            white rectangles on top landing, and wide 3-bay dark aluminum & glass entrance screen!
    """
    def surf_local_z(lx, ly):
        return float(ts.surface_y(anc_x + lx, anc_z - ly)) - anc_y

    # ------------------------------------------------------------------
    # 1. Left Projecting 2-Story Fahrschule Wing (b_left = z7_b_083)
    #    Collinear front NNW wall (edges 5+6): (593.84, 234.74) -> (584.30, 239.24) (L = 10.55 m)
    # ------------------------------------------------------------------
    by_l = float(b_left["base_y"])
    p_l0 = w2l(593.84, 234.74, by_l, anc_x, anc_z, anc_y)
    p_l1 = w2l(584.30, 239.24, by_l, anc_x, anc_z, anc_y)
    L_l = (p_l1 - p_l0).length
    fu_l = (p_l1 - p_l0).normalized()
    fn_l = fu_l.cross(UP).normalized()

    fx0, fx1 = 6.20, 8.88
    fz0_eg, fz1_eg = 1.76, 3.18
    fz0_og, fz1_og = 4.68, 6.10
    ops_l = [
        (fx0, fx1, fz0_eg, fz1_eg),
        (fx0, fx1, fz0_og, fz1_og),
    ]
    build_perforated_facade_wall(ab, p_l0, p_l1, 0.56, eave_l, ops_l, M["STUCCO_PEACH_CREAM"], plinth_mat=M["PLINTH_RED"])

    # Far-left terracotta vertical trim & right-corner galvanized downpipe (cleanly to eave_l!)
    ab.add_obox(p_l0 + fu_l * 0.40 + fn_l * 0.015, fu_l, fn_l, -0.40, 0.40, -0.02, 0.025, 0.56, eave_l, M["STUCCO_TERRACOTTA"], uv=2.0)
    ab.add_tube(p_l1 + fn_l * 0.065 + UP * (eave_l + 0.06), p_l1 + fn_l * 0.065 + UP * (-0.45), 0.048, M["ALUM_SILL"], segs=5)

    # Clean street-facing & stairwell-side dark-slate roof overhang on z7_b_083 (0 stray dark triangle poking into #69!)
    p_l_back = w2l(587.38, 245.72, by_l, anc_x, anc_z, anc_y)
    d_side_l = (p_l_back - p_l1).length
    ab.add_obox(p_l0 + fu_l * (0.5 * L_l), fu_l, fn_l, -0.5 * L_l - 0.14, 0.5 * L_l + 0.24,
                -d_side_l, 0.30, eave_l, eave_l + 0.16, M["BROWN_FASCIA"], uv=2.0)
    # Pitched dark-slate hipped roof sloping gently back from eave_l
    p_rf_fl = p_l0 - fu_l * 0.14 + fn_l * 0.32 + UP * (eave_l + 0.12)
    p_rf_fr = p_l1 + fu_l * 0.24 + fn_l * 0.32 + UP * (eave_l + 0.12)
    p_rf_br = p_l1 + fu_l * 0.24 - fn_l * d_side_l + UP * (eave_l + 0.12)
    p_rf_bl = p_l0 - fu_l * 0.14 - fn_l * d_side_l + UP * (eave_l + 0.12)
    p_rf_rl = p_l0 + fu_l * 2.20 - fn_l * (0.5 * d_side_l) + UP * (eave_l + 2.45)
    p_rf_rr = p_l1 - fu_l * 1.90 - fn_l * (0.5 * d_side_l) + UP * (eave_l + 2.45)
    ab.add_quad(p_rf_fl, p_rf_fr, p_rf_rr, p_rf_rl, [(0, 0), (5, 0), (3.5, 2.2), (1.2, 2.2)], M["ROOF_SLATE_DARK"])
    ab.add_tri(p_rf_fr, p_rf_br, p_rf_rr, [(0, 0), (3.6, 0), (1.8, 2.2)], M["ROOF_SLATE_DARK"])
    ab.add_quad(p_rf_br, p_rf_bl, p_rf_rl, p_rf_rr, [(0, 0), (5, 0), (3.5, 2.2), (1.2, 2.2)], M["ROOF_SLATE_DARK"])
    ab.add_tri(p_rf_bl, p_rf_fl, p_rf_rl, [(0, 0), (3.6, 0), (1.8, 2.2)], M["ROOF_SLATE_DARK"])
    ab.add_tube(p_rf_fl + fn_l * 0.04, p_rf_fr + fn_l * 0.04, 0.058, M["ALUM_SILL"], segs=6)
    ab.add_tube(p_rf_fr + fu_l * 0.03, p_rf_br + fu_l * 0.03, 0.055, M["ALUM_SILL"], segs=6)

    # 16cm INWARD-RECESSED Fahrschule EG dark reflective shopfront glass w/ thick dark-brown frame & white vinyl decals (#67!)
    add_dark_umber_tha7_window(
        ab, p_l0, fu_l, fx0, fx1, fz0_eg, fz1_eg,
        M["CELLAR_GLASS"], M["STUCCO_PEACH_CREAM"], M["BRONZE_FRAME"], M["ALUM_SILL"],
        seed=825, floor_idx=0, col_idx=0, two_pane=True,
        inward_recess=0.16, frame_thick=0.104, drip_stain_mat=M["DRIP_STAIN_AO"],
    )
    u0_f, v0_f, u1_f, v1_f = Z7_SIGN_UVS["fahrschule_win"]
    fw_eg = 0.104
    xm_eg = 0.5 * (fx0 + fx1)
    um_f = 0.5 * (u0_f + u1_f)
    for (xa_p, xb_p, ua_p, ub_p) in (
        (fx0 + fw_eg, xm_eg - 0.054, u0_f, um_f - 0.004),
        (xm_eg + 0.054, fx1 - fw_eg, um_f + 0.004, u1_f),
    ):
        ab.add_quad(
            p_l0 + fu_l * xa_p - fn_l * 0.148 + UP * (fz0_eg + fw_eg),
            p_l0 + fu_l * xb_p - fn_l * 0.148 + UP * (fz0_eg + fw_eg),
            p_l0 + fu_l * xb_p - fn_l * 0.148 + UP * (fz1_eg - fw_eg),
            p_l0 + fu_l * xa_p - fn_l * 0.148 + UP * (fz1_eg - fw_eg),
            [(ua_p, v0_f), (ub_p, v0_f), (ub_p, v1_f), (ua_p, v1_f)], M["FAHRSCHULE_GLASS"],
        )

    # Aligned wide 2.68m 2-leaf dark-brown framed 1.OG window directly above Fahrschule (1:1 crop_67: no white top shutter strip!)
    dark_curtain_uvs = ((0.035, 0.080, 0.098, 0.435), (0.285, 0.185, 0.352, 0.425))
    add_dark_umber_tha7_window(
        ab, p_l0, fu_l, fx0, fx1, fz0_og, fz1_og,
        M["WIN_THA7"], M["STUCCO_PEACH_CREAM"], M["BRONZE_FRAME"], M["ALUM_SILL"],
        seed=826, floor_idx=1, col_idx=0, two_pane=True,
        rollladen_mat=None, rollladen_frac=None,
        custom_glass_uvs=dark_curtain_uvs, inward_recess=0.16, frame_thick=0.106,
        drip_stain_mat=M["DRIP_STAIN_AO"],
    )

    # Tall (~1.25m, reaching right up to the bottom sill fz0_eg=1.76m without covering the white car/trailer decals!),
    # full, boxy-rounded clipped green privet hedge covering the bare white lower wall & meeting the clinker steps cleanly (#67, #70!)
    def _fahrschule_hedge_base_z(lx, ly):
        return max(
            surf_local_z(lx, ly),
            (fgm_w.ceil_y(anc_x + lx, anc_z - ly, 0.45) - anc_y) + 0.020,
            (214.48 - anc_y),
        )

    top_fh_rel = (by_l - anc_y) + (fz0_eg - 0.34)
    p_fh_a = p_l0 + fu_l * 2.40 + fn_l * 1.34
    p_fh_b = p_l1 - fu_l * 0.56 + fn_l * 1.38
    p_fh_c = p_l1 - fu_l * 0.58 + fn_l * 2.58
    for seg_i, (ha_f, hb_f, hw_f) in enumerate(((p_fh_a, p_fh_b, 2.24), (p_fh_b, p_fh_c, 1.24))):
        h_mid_f = max(1.02, top_fh_rel - _fahrschule_hedge_base_z(0.5 * (ha_f.x + hb_f.x), 0.5 * (ha_f.y + hb_f.y)))
        if not ag.hit(anc_x + 0.5 * (ha_f.x + hb_f.x), anc_z - 0.5 * (ha_f.y + hb_f.y), pad_m=0.65):
            add_organic_trimmed_hedge_full(
                ab, (ha_f.x, ha_f.y), (hb_f.x, hb_f.y), _fahrschule_hedge_base_z,
                width=hw_f, height=h_mid_f, core_mat_idx=M["HEDGE_CORE"], leaf_mat_idx=M["HEDGE_LEAF"],
                seed=8270 + seg_i * 11, leaf_card_size=0.46,
            )
    for d_u_f, d_n_f, rx_f, ry_f, sd_f in (
        (4.55, 1.44, 2.05, 1.28, 8271),
        (7.15, 1.46, 1.92, 1.28, 8272),
        (8.42, 2.18, 0.88, 0.96, 8273),
    ):
        hd_c = p_l0 + fu_l * d_u_f + fn_l * d_n_f
        if not ag.hit(anc_x + hd_c.x, anc_z - hd_c.y, pad_m=0.85):
            h_dm = max(1.04, top_fh_rel + 0.02 - _fahrschule_hedge_base_z(hd_c.x, hd_c.y))
            add_organic_shrub_dome(
                ab, (hd_c.x, hd_c.y), fu_l, rx=rx_f, ry=ry_f, height=h_dm, z_fn=_fahrschule_hedge_base_z,
                core_mat_idx=M["HEDGE_CORE"], leaf_mat_idx=M["HEDGE_LEAF"], seed=sd_f, card_size=0.40, natural_wild=False,
            )

    # ------------------------------------------------------------------
    # 2. Center Recessed Butter-Yellow Stairwell Bay #27 (b_stair = z7_b_044)
    #    Edge 3: (585.80, 242.40) -> (582.16, 244.12) (L = 4.03 m)
    # ------------------------------------------------------------------
    by_s = float(b_stair["base_y"])
    p_s0 = w2l(585.80, 242.40, by_s, anc_x, anc_z, anc_y)
    p_s1 = w2l(582.16, 244.12, by_s, anc_x, anc_z, anc_y)
    seg_s = (p_s1 - p_s0).length
    fu_s = (p_s1 - p_s0).normalized()
    fn_s = fu_s.cross(UP).normalized()
    sc_mid = p_s0 + fu_s * (0.5 * seg_s)

    # Compute exact 3-tier weathered dark clinker-brick terrace heights clearing .fsb AND Z6 South Plaza sidewalk (wy<=214.492m) (#70!)
    def _ceil_rel_at(xt, yt):
        pt_s = sc_mid + fu_s * xt + fn_s * yt
        return fgm_w.ceil_y(anc_x + pt_s.x, anc_z - pt_s.y, r_m=0.65) - by_s

    z_z6_clear = 214.516 - by_s
    z_sw_edge = max(z_z6_clear, max(_ceil_rel_at(xt, 7.06) for xt in (-1.9, 0.0, 1.9)) + 0.086)
    z_t1_back = max(
        z_sw_edge + 0.036,
        max(_ceil_rel_at(xt, yt) for xt in (-1.9, 0.0, 1.9) for yt in (4.70, 5.45, 6.20)) + 0.098,
    )
    z_t2 = max(z_t1_back + 0.096, max(_ceil_rel_at(xt, 2.15) for xt in (-1.9, 0.0, 1.9)) + 0.090)
    z_t3 = max(z_t2 + 0.096, max(_ceil_rel_at(xt, 0.35) for xt in (-1.9, 0.0, 1.9)) + 0.104)

    z_ent_b = z_t3 + 0.005
    ent_x0, ent_x1 = 0.64, seg_s - 0.30
    ent_z1 = z_ent_b + 2.18
    st_win_zs = (2.96, 5.26, 7.52)
    ops_s = [(ent_x0, ent_x1, z_ent_b, ent_z1)]
    for z_st in st_win_zs:
        ops_s.append((1.22, 2.76, z_st, z_st + 1.48))

    build_perforated_facade_wall(
        ab, p_s0, p_s1, max(0.32, z_ent_b), eave_s, ops_s,
        M["STUCCO_BUTTER_OCHRE"], plinth_mat=M["PLINTH_RED"],
    )

    # Clean flat stairwell parapet coping at eave_s=9.28m so CLEAR BLUE SKY shows above recessed stairwell (1:1 REAL #69!)
    ab.add_obox(sc_mid, fu_s, fn_s, -0.5 * seg_s, 0.5 * seg_s, -0.18, 0.08, eave_s - 0.06, eave_s + 0.05, M["ALUM_SILL"], uv=1.4)

    # 14cm INWARD-RECESSED wide 3-bay dark-anodized aluminum & reflective glass entrance screen (#70!)
    y_ent = -0.14
    for s_e, x_e in ((-1.0, ent_x0), (1.0, ent_x1)):
        pf0 = p_s0 + fu_s * x_e + UP * z_ent_b
        pb0 = p_s0 + fu_s * x_e + fn_s * y_ent + UP * z_ent_b
        pb1 = p_s0 + fu_s * x_e + fn_s * y_ent + UP * ent_z1
        pf1 = p_s0 + fu_s * x_e + UP * ent_z1
        if s_e < 0:
            ab.add_quad(pb0, pf0, pf1, pb1, [(0, 0), (0.2, 0), (0.2, 1), (0, 1)], M["STUCCO_BUTTER_OCHRE"])
        else:
            ab.add_quad(pf0, pb0, pb1, pf1, [(0, 0), (0.2, 0), (0.2, 1), (0, 1)], M["STUCCO_BUTTER_OCHRE"])
    ab.add_quad(
        p_s0 + fu_s * ent_x0 + fn_s * y_ent + UP * z_ent_b,
        p_s0 + fu_s * ent_x1 + fn_s * y_ent + UP * z_ent_b,
        p_s0 + fu_s * ent_x1 + fn_s * y_ent + UP * ent_z1,
        p_s0 + fu_s * ent_x0 + fn_s * y_ent + UP * ent_z1,
        [(0, 0), (1, 0), (1, 1), (0, 1)], M["ENT_SCREEN_27"],
    )
    # Slim horizontal galvanized/concrete entrance canopy + house plaque "27"
    ab.add_obox(sc_mid, fu_s, fn_s, -0.5 * seg_s, 0.5 * seg_s, -0.14, 0.96, ent_z1 + 0.02, ent_z1 + 0.10, M["ALUM_SILL"], uv=1.4)
    u0_27, v0_27, u1_27, v1_27 = Z7_SIGN_UVS["plaque_27"]
    ab.add_quad(
        p_s0 + fu_s * 0.24 + fn_s * 0.012 + UP * (z_ent_b + 1.58),
        p_s0 + fu_s * 0.46 + fn_s * 0.012 + UP * (z_ent_b + 1.58),
        p_s0 + fu_s * 0.46 + fn_s * 0.012 + UP * (z_ent_b + 1.80),
        p_s0 + fu_s * 0.24 + fn_s * 0.012 + UP * (z_ent_b + 1.80),
        [(u0_27, v0_27), (u1_27, v0_27), (u1_27, v1_27), (u0_27, v1_27)], M["SIGNS_OPAQUE"],
    )

    # 3 stacked 15cm-INWARD-RECESSED asymmetric 3-pane dark-brown stairwell windows (#67!)
    stair27_uvs = ((0.030, 0.572, 0.102, 0.945), (0.285, 0.185, 0.352, 0.425))
    for fi_st, z_st in enumerate(st_win_zs):
        add_dark_umber_tha7_window(
            ab, p_s0, fu_s, 1.22, 2.76, z_st, z_st + 1.48,
            M["WIN_THA7"], M["STUCCO_BUTTER_OCHRE"], M["BRONZE_FRAME"], M["ALUM_SILL"],
            seed=927, floor_idx=fi_st, col_idx=0, two_pane=True, asymmetric_3pane=True,
            custom_glass_uvs=stair27_uvs, inward_recess=0.15, frame_thick=0.096,
            drip_stain_mat=M["DRIP_STAIN_AO"],
        )

    # 3 gentle weathered dark clinker-brick terrace landings w/ Rollschicht nosings, left grey curb, right brick curb,
    # flush cast-iron manhole on middle landing, ZERO front vertical cliff, and ZERO fake white boxes (#70!)
    hw_st = 0.5 * seg_s - 0.05
    # Upper landing (y = -0.14 .. 1.94) + Rollschicht step nosing (y = 1.94 .. 2.08)
    ab.add_obox(sc_mid, fu_s, fn_s, -hw_st, hw_st, -0.14, 1.94, z_t3 - 0.55, z_t3, M["HERRINGBONE_BRICK"], uv=1.18)
    ab.add_obox(sc_mid, fu_s, fn_s, -hw_st, hw_st, 1.94, 2.08, z_t2 - 0.03, z_t3 + 0.004, M["CLINKER_ROLLSCHICHT"], uv=0.65)
    # Middle landing (y = 2.08 .. 4.54) + Rollschicht step nosing (y = 4.54 .. 4.68) + stepped right brick retaining curb
    ab.add_obox(sc_mid, fu_s, fn_s, -hw_st, hw_st, 2.08, 4.54, z_t2 - 0.55, z_t2, M["HERRINGBONE_BRICK"], uv=1.18)
    ab.add_obox(sc_mid, fu_s, fn_s, -hw_st, hw_st, 4.54, 4.68, z_t1_back - 0.03, z_t2 + 0.004, M["CLINKER_ROLLSCHICHT"], uv=0.65)
    ab.add_obox(sc_mid, fu_s, fn_s, hw_st - 0.13, hw_st + 0.02, 2.08, 4.68, z_t2 - 0.25, z_t2 + 0.050, M["CLINKER_ROLLSCHICHT"], uv=0.65)
    # Lower landing (y = 4.68 .. 7.12), finely subdivided into 12 strips w/ per-vertex convex-crown & uphill-slope clearance
    # so 100% of the rectangular lower clinker-brick terrace sits cleanly proud of the forecourt tarmac (#70 1:1!)
    def _t1_vert_z(xt_v, yt_v, f_t):
        z_lin = z_t1_back * (1.0 - f_t) + z_sw_edge * f_t
        pt_v = sc_mid + fu_s * xt_v + fn_s * yt_v
        z_gnd = (fgm_w.ceil_y(anc_x + pt_v.x, anc_z - pt_v.y, r_m=0.65) - by_s) + 0.090
        return max(z_lin, z_gnd, z_z6_clear + 0.032 * (1.0 - f_t))

    n_sub_t1 = 12
    for kt in range(n_sub_t1):
        f0_t, f1_t = kt / n_sub_t1, (kt + 1) / n_sub_t1
        sya = 4.68 + (7.12 - 4.68) * f0_t
        syb = 4.68 + (7.12 - 4.68) * f1_t
        za_l = _t1_vert_z(-hw_st, sya, f0_t)
        zb_l = _t1_vert_z(-hw_st, syb, f1_t)
        zb_r = _t1_vert_z(hw_st, syb, f1_t)
        za_r = _t1_vert_z(hw_st, sya, f0_t)
        za_el = _t1_vert_z(-(hw_st + 0.13), sya, f0_t)
        zb_el = _t1_vert_z(-(hw_st + 0.13), syb, f1_t)
        q_chk = [
            sc_mid - fu_s * (hw_st + 0.13) + fn_s * sya,
            sc_mid + fu_s * hw_st + fn_s * sya,
            sc_mid + fu_s * hw_st + fn_s * syb,
            sc_mid - fu_s * (hw_st + 0.13) + fn_s * syb,
        ]
        if any(ag.hit_exact(anc_x + p.x, anc_z - p.y, eps=0.008) for p in q_chk):
            break
        # Outward +UP winding (since fn_s = fu_s x UP => fu_s x fn_s = -UP, so (p0_l_near, p3_l_far, p2_r_far, p1_r_near) has +UP normal!)
        q_br = [
            sc_mid - fu_s * hw_st + fn_s * sya + UP * za_l,
            sc_mid - fu_s * hw_st + fn_s * syb + UP * zb_l,
            sc_mid + fu_s * hw_st + fn_s * syb + UP * zb_r,
            sc_mid + fu_s * hw_st + fn_s * sya + UP * za_r,
        ]
        if (q_br[1] - q_br[0]).cross(q_br[2] - q_br[0]).z < 0.0:
            q_br = [q_br[0], q_br[3], q_br[2], q_br[1]]
        is_front_edge = (kt == n_sub_t1 - 1)
        ab.add_quad(
            q_br[0], q_br[1], q_br[2], q_br[3],
            [(0, sya / 1.18), (0, syb / 1.18),
             (2 * hw_st / 1.18, syb / 1.18), (2 * hw_st / 1.18, sya / 1.18)],
            (M["CLINKER_ROLLSCHICHT"] if is_front_edge else M["HERRINGBONE_BRICK"]),
        )
        if is_front_edge:
            # Flush 8cm front Rollschicht threshold nosing skirt sealing into the tarmac sidewalk
            q_fr_sk = [
                sc_mid - fu_s * (hw_st + 0.13) + fn_s * syb + UP * (zb_el - 0.08),
                sc_mid + fu_s * hw_st + fn_s * syb + UP * (zb_r - 0.08),
                sc_mid + fu_s * hw_st + fn_s * syb + UP * zb_r,
                sc_mid - fu_s * (hw_st + 0.13) + fn_s * syb + UP * zb_el,
            ]
            if (q_fr_sk[1] - q_fr_sk[0]).cross(q_fr_sk[2] - q_fr_sk[0]).dot(fn_s) < 0.0:
                q_fr_sk = [q_fr_sk[0], q_fr_sk[3], q_fr_sk[2], q_fr_sk[1]]
            ab.add_quad(q_fr_sk[0], q_fr_sk[1], q_fr_sk[2], q_fr_sk[3], [(0, 0), (2.2, 0), (2.2, 0.12), (0, 0.12)], M["CLINKER_ROLLSCHICHT"])
        # Flush dark brick-on-edge Rollschicht edging + 8cm outer drop skirt framing the left side of the clinker walkway!
        q_cb_l = [
            sc_mid - fu_s * (hw_st + 0.13) + fn_s * sya + UP * (za_el + 0.005),
            sc_mid - fu_s * (hw_st + 0.13) + fn_s * syb + UP * (zb_el + 0.005),
            sc_mid - fu_s * hw_st + fn_s * syb + UP * (zb_l + 0.005),
            sc_mid - fu_s * hw_st + fn_s * sya + UP * (za_l + 0.005),
        ]
        if (q_cb_l[1] - q_cb_l[0]).cross(q_cb_l[2] - q_cb_l[0]).z < 0.0:
            q_cb_l = [q_cb_l[0], q_cb_l[3], q_cb_l[2], q_cb_l[1]]
        ab.add_quad(q_cb_l[0], q_cb_l[1], q_cb_l[2], q_cb_l[3], [(0, 0), (0, 0.22), (0.14, 0.22), (0.14, 0)], M["CLINKER_ROLLSCHICHT"])
        q_l_sk = [
            sc_mid - fu_s * (hw_st + 0.13) + fn_s * sya + UP * (za_el - 0.08),
            sc_mid - fu_s * (hw_st + 0.13) + fn_s * syb + UP * (zb_el - 0.08),
            sc_mid - fu_s * (hw_st + 0.13) + fn_s * syb + UP * (zb_el + 0.005),
            sc_mid - fu_s * (hw_st + 0.13) + fn_s * sya + UP * (za_el + 0.005),
        ]
        if (q_l_sk[1] - q_l_sk[0]).cross(q_l_sk[2] - q_l_sk[0]).dot(-fu_s) < 0.0:
            q_l_sk = [q_l_sk[0], q_l_sk[3], q_l_sk[2], q_l_sk[1]]
        ab.add_quad(q_l_sk[0], q_l_sk[1], q_l_sk[2], q_l_sk[3], [(0, 0), (0.22, 0), (0.22, 0.10), (0, 0.10)], M["CLINKER_ROLLSCHICHT"])
    # Left dark brick-on-edge retaining curb along middle terrace
    ab.add_obox(sc_mid, fu_s, fn_s, -hw_st - 0.13, -hw_st, 2.08, 4.68, z_t2 - 0.35, z_t2 + 0.025, M["CLINKER_ROLLSCHICHT"], uv=0.65)

    # Flush dark cast-iron round manhole cover on right side of middle clinker terrace (#70!)
    p_mh27 = sc_mid + fu_s * 1.18 + fn_s * 3.24
    if not ag.hit(anc_x + p_mh27.x, anc_z - p_mh27.y, pad_m=0.40):
        zm27 = z_t2 + 0.006
        ab.add_quad(
            p_mh27 - fu_s * 0.33 - fn_s * 0.33 + UP * zm27,
            p_mh27 + fu_s * 0.33 - fn_s * 0.33 + UP * zm27,
            p_mh27 + fu_s * 0.33 + fn_s * 0.33 + UP * zm27,
            p_mh27 - fu_s * 0.33 + fn_s * 0.33 + UP * zm27,
            [(0, 0), (1, 0), (1, 1), (0, 1)], M["MANHOLE"],
        )

    # Continuous stepped green border hedge running ALL THE WAY forward alongside upper, middle, AND lower clinker landings (#70!)
    def _hedge_step_z_fn(lx, ly):
        dp = Vector((lx - p_s1.x, ly - p_s1.y, 0.0))
        y_along = dp.dot(fn_s)
        g_z = surf_local_z(lx, ly)
        by_rel = by_s - anc_y
        if y_along < 2.05:
            t_z = by_rel + z_t3 - 0.03
        elif y_along < 4.68:
            t_z = by_rel + z_t2 - 0.02
        else:
            frac = min(1.0, max(0.0, (y_along - 4.68) / 2.45))
            t_z = (by_rel + z_t1_back - 0.01) * (1.0 - frac) + (by_rel + z_sw_edge - 0.02) * frac
        return max(g_z, t_z)

    for kh_s in range(7):
        hya = 1.52 + kh_s * 0.80
        hyb = min(7.16, hya + 0.86)
        ha = p_s1 + fn_s * hya + fu_s * 0.44
        hb = p_s1 + fn_s * hyb + fu_s * 0.44
        q_h = [
            ha - fu_s * 0.50, ha + fu_s * 0.50,
            hb + fu_s * 0.50, hb - fu_s * 0.50,
        ]
        if any(ag.hit_exact(anc_x + p.x, anc_z - p.y, eps=0.020) for p in q_h):
            break
        add_organic_trimmed_hedge_full(
            ab, (ha.x, ha.y), (hb.x, hb.y), _hedge_step_z_fn,
            width=1.02, height=0.56, core_mat_idx=M["HEDGE_CORE"], leaf_mat_idx=M["HEDGE_LEAF"],
            seed=8275 + kh_s * 13, leaf_card_size=0.46,
        )
    p_hnose = p_s1 + fn_s * 6.96 + fu_s * 0.46
    if not ag.hit(anc_x + p_hnose.x, anc_z - p_hnose.y, pad_m=0.55):
        add_organic_shrub_dome(
            ab, (p_hnose.x, p_hnose.y), fu_s, rx=0.56, ry=0.62, height=0.52, z_fn=_hedge_step_z_fn,
            core_mat_idx=M["HEDGE_CORE"], leaf_mat_idx=M["HEDGE_LEAF"], seed=8369, card_size=0.36, natural_wild=False,
        )

    # ------------------------------------------------------------------
    # 3. Right Balcony Wing (b_right = z7_b_086): NNW facade (582.16,244.12)->(568.58,250.54) (L = 15.02 m)
    #    15cm recessed dark-brown windows + Rollladen shutters (#67), stepped DG attic wall + overhanging
    #    dark-slate roof eaves & gutters (#69), and lush planted shrub bed (#68)!
    # ------------------------------------------------------------------
    by_r = float(b_right["base_y"])
    p_r0 = w2l(582.16, 244.12, by_r, anc_x, anc_z, anc_y)
    p_r1 = w2l(568.58, 250.54, by_r, anc_x, anc_z, anc_y)
    L_r = (p_r1 - p_r0).length
    fu_r = (p_r1 - p_r0).normalized()
    fn_r = fu_r.cross(UP).normalized()

    # Exact window & balcony-door openings across z7_b_086 NNW wall (z = 0.40 .. eave_r = 8.68m)
    r_wins = [
        # Left stack (behind left balcony u_balc=2.45m)
        (1.42, 2.74, 0.86, 2.08, True, None),
        (1.08, 2.02, 3.32, 5.26, False, None),
        (2.44, 3.46, 3.94, 5.26, False, None),
        (1.08, 2.02, 6.18, 8.02, False, None),
        (2.44, 3.46, 6.76, 8.02, False, None),
        # Center-left & center-right apartment windows (between the 2 balcony stacks!)
        (4.65, 5.95, 0.86, 2.08, True, None),
        (4.65, 5.95, 3.94, 5.24, True, 0.10),
        (4.65, 5.95, 6.74, 8.02, True, 0.12),
        (7.15, 8.48, 0.86, 2.08, True, None),
        (7.15, 8.48, 3.94, 5.24, True, 0.12),
        # 2.OG center-right window w/ light-grey Rollladen shutter ~80% closed (1:1 crop_67!)
        (7.15, 8.48, 6.74, 8.02, True, 0.82),
        # Right stack (behind right balcony u_balc=11.40m)
        (10.15, 11.12, 0.86, 2.08, False, None),
        (10.05, 11.00, 3.32, 5.24, False, None),
        (11.42, 12.44, 3.94, 5.24, False, None),
        (10.05, 11.00, 6.18, 7.98, False, None),
        (11.42, 12.44, 6.74, 7.98, False, 0.16),
    ]
    ops_r = [(x0, x1, z0, z1) for (x0, x1, z0, z1, _tp, _rf) in r_wins]
    build_perforated_facade_wall(ab, p_r0, p_r1, 0.42, eave_r, ops_r, M["STUCCO_BUTTER_OCHRE"], plinth_mat=M["PLINTH_RED"])

    dark_balc_uvs = ((0.285, 0.185, 0.352, 0.425), (0.538, 0.185, 0.600, 0.425))
    for wi_r, (wx0_r, wx1_r, wz0_r, wz1_r, tp_r, rf_r) in enumerate(r_wins):
        add_dark_umber_tha7_window(
            ab, p_r0, fu_r, wx0_r, wx1_r, wz0_r, wz1_r,
            M["WIN_THA7"], M["STUCCO_BUTTER_OCHRE"], M["BRONZE_FRAME"], M["ALUM_SILL"],
            seed=860 + wi_r, floor_idx=(wi_r % 3), col_idx=(wi_r // 3), two_pane=tp_r,
            rollladen_mat=M["ROLLLADEN_SLATS"], rollladen_frac=rf_r,
            custom_glass_uvs=dark_balc_uvs, inward_recess=0.15, frame_thick=0.092,
            drip_stain_mat=M["DRIP_STAIN_AO"],
        )

    # Wide horizontal 3.OG butter-yellow upper wall extending ALL THE WAY across the top-right frame (u = 4.58 .. L_r = 15.02m!)
    # with its rectangular Rollladen-shuttered windows & ZERO narrow pointed yellow tower poking into sky (#69 1:1!)
    dg_u0, dg_u1 = 4.58, L_r
    dg_z0, dg_z1 = eave_r, 12.15
    p_dg0 = p_r0 + fu_r * dg_u0
    p_dg1 = p_r0 + fu_r * dg_u1
    dg_wins = [
        (0.58, 1.88, dg_z0 + 0.46, dg_z0 + 1.78, 0.98),  # Left 3.OG window w/ closed light-grey Rollladen shutter!
        (2.58, 3.92, dg_z0 + 0.46, dg_z0 + 1.78, 0.14),  # Second 3.OG dark-framed window w/ top Rollladen header!
        (6.45, 7.78, dg_z0 + 0.46, dg_z0 + 1.78, 0.22),  # Far-right 3.OG window
    ]
    build_perforated_facade_wall(
        ab, p_dg0, p_dg1, dg_z0, dg_z1,
        [(x0, x1, z0, z1) for (x0, x1, z0, z1, _rf) in dg_wins],
        M["STUCCO_BUTTER_OCHRE"],
    )
    for di_w, (dx0, dx1, dz0, dz1, drf) in enumerate(dg_wins):
        add_dark_umber_tha7_window(
            ab, p_dg0, fu_r, dx0, dx1, dz0, dz1,
            M["WIN_THA7"], M["STUCCO_BUTTER_OCHRE"], M["BRONZE_FRAME"], M["ALUM_SILL"],
            seed=895 + di_w, floor_idx=3, col_idx=di_w, two_pane=False,
            rollladen_mat=M["ROLLLADEN_SLATS"], rollladen_frac=drf,
            custom_glass_uvs=dark_balc_uvs, inward_recess=0.15, frame_thick=0.090,
            drip_stain_mat=M["DRIP_STAIN_AO"],
        )
    # Left cheek return & dark verge flashing at u=4.58m + continuous horizontal top roof eave across u=4.58..L_r!
    dg_c = p_r0 + fu_r * (0.5 * (dg_u0 + dg_u1))
    hw_dg = 0.5 * (dg_u1 - dg_u0)
    ab.add_obox(dg_c, fu_r, fn_r, -hw_dg, -hw_dg + 0.20, -4.8, 0.0, dg_z0, dg_z1, M["STUCCO_PEACH_CREAM"], uv=2.4)
    ab.add_obox(dg_c, fu_r, fn_r, -hw_dg - 0.05, -hw_dg + 0.06, -0.05, 0.08, dg_z0 + 0.95, dg_z1 + 0.16, M["BROWN_FASCIA"], uv=1.2)
    ab.add_obox(dg_c, fu_r, fn_r, hw_dg - 0.18, hw_dg, -4.8, 0.0, dg_z0, dg_z1, M["STUCCO_BUTTER_OCHRE"], uv=2.4)
    ab.add_obox(dg_c, fu_r, fn_r, -hw_dg - 0.20, hw_dg + 0.20, -5.0, 0.36, dg_z1, dg_z1 + 0.22, M["ROOF_SLATE_DARK"], uv=1.8)

    # 40-deg street-facing overhanging dark-slate tiled roof + zinc gutter over Left Balcony (u = -0.05 .. dg_u0) (#69!)
    for (ru0, ru1, ze_loc, d_back_r, z_top_r, r_mat_e) in (
        (-0.05, dg_u0 + 0.02, eave_r - 0.16, 1.26, eave_r + 1.24, M["ROOF_SLATE_DARK"]),
    ):
        pe_a = p_r0 + fu_r * ru0 + fn_r * 0.44 + UP * ze_loc
        pe_b = p_r0 + fu_r * ru1 + fn_r * 0.44 + UP * ze_loc
        pr_a = p_r0 + fu_r * ru0 - fn_r * d_back_r + UP * z_top_r
        pr_b = p_r0 + fu_r * ru1 - fn_r * d_back_r + UP * z_top_r
        pb_a = p_r0 + fu_r * ru0 - fn_r * 5.20 + UP * z_top_r
        pb_b = p_r0 + fu_r * ru1 - fn_r * 5.20 + UP * z_top_r
        ab.add_quad(pe_a, pe_b, pr_b, pr_a, [(0, 0), ((ru1 - ru0) / 1.6, 0), ((ru1 - ru0) / 1.6, 1.8), (0, 1.8)], r_mat_e)
        ab.add_quad(pr_a, pr_b, pb_b, pb_a, [(0, 0), ((ru1 - ru0) / 2.0, 0), ((ru1 - ru0) / 2.0, 1.8), (0, 1.8)], r_mat_e)
        ec_mid = p_r0 + fu_r * (0.5 * (ru0 + ru1))
        ehw = 0.5 * (ru1 - ru0)
        ab.add_obox(ec_mid, fu_r, fn_r, -ehw, ehw, -0.04, 0.44, ze_loc - 0.14, ze_loc, M["BROWN_FASCIA"], uv=1.8)
        ab.add_tube(pe_a + fn_r * 0.05, pe_b + fn_r * 0.05, 0.060, M["ALUM_SILL"], segs=5)
    # Tilted Velux skylight on the 42-deg dark-slate roof slope above the left balcony (1:1 crop_69!)
    n_sl48 = (fn_r * 0.90 + UP * 1.0).normalized()
    v_sl48 = n_sl48.cross(fu_r).normalized()
    p_vx = p_r0 + fu_r * 2.18 - fn_r * 0.36 + UP * (eave_r + 0.58) + n_sl48 * 0.05
    ab.add_quad(p_vx - fu_r * 0.42 - v_sl48 * 0.46, p_vx + fu_r * 0.42 - v_sl48 * 0.46,
                p_vx + fu_r * 0.42 + v_sl48 * 0.46, p_vx - fu_r * 0.42 + v_sl48 * 0.46,
                [(0, 0), (1, 0), (1, 1), (0, 1)], M["ANTHRACITE"])
    p_vxg = p_vx + n_sl48 * 0.025
    ab.add_quad(p_vxg - fu_r * 0.33 - v_sl48 * 0.37, p_vxg + fu_r * 0.33 - v_sl48 * 0.37,
                p_vxg + fu_r * 0.33 + v_sl48 * 0.37, p_vxg - fu_r * 0.33 + v_sl48 * 0.37,
                [(0, 0), (1, 0), (1, 1), (0, 1)], M["CELLAR_GLASS"])

    # Galvanized vertical downpipe at left corner of right wing (feeding cleanly from the left eave gutter!)
    ab.add_tube(p_r0 + fu_r * 0.14 + fn_r * 0.07 + UP * (eave_r - 0.12),
                p_r0 + fu_r * 0.14 + fn_r * 0.07 + UP * (-0.45), 0.048, M["ALUM_SILL"], segs=5)

    # TWO vertical stacks of chamfered weathered-concrete cantilevered balconies w/ overflowing flower boxes!
    for stack_i, u_balc in enumerate((2.45, 11.40)):
        bc_base = p_r0 + fu_r * u_balc
        for fl_i, z_b in enumerate((3.12, 5.98)):
            add_chamfered_concrete_balcony(
                ab, bc_base, fu_r, fn_r, width=3.85, depth=1.36, slab_z=z_b,
                conc_mat=M["CONC_WEATHERED_BALC"], soffit_mat=M["PLINTH_CONC"],
                flowerbox_mat=M["FLOWER_BOX"], leaf_mat=M["HEDGE_LEAF"],
                flower_red_mat=M["FLOWER_RED"], flower_white_mat=M["FLOWER_WHITE"],
                seed=8270 + stack_i * 17 + fl_i * 5, plant_card_mat=M["BALC_PLANTS"],
            )

    # #68: Sloped dark mulch & groundcover garden bed across u=0.12..14.85m, n=0.0..4.08m filled w/ dark burgundy-plum
    # & deep forest-olive bushes overhanging the front edge (0 bright lime balls, 0 bare grey concrete floor!)
    bed_depth = 4.08
    n_bed_u = 8
    for kb in range(n_bed_u):
        ua = 0.12 + (14.75 - 0.12) * (kb / n_bed_u)
        ub = 0.12 + (14.75 - 0.12) * ((kb + 1) / n_bed_u)
        pa_w = p_r0 + fu_r * ua
        pb_w = p_r0 + fu_r * ub
        pa_f = pa_w + fn_r * bed_depth
        pb_f = pb_w + fn_r * bed_depth
        q_bed_w = [(anc_x + p.x, anc_z - p.y) for p in (pa_w, pb_w, pb_f, pa_f)]
        if any(ag.hit_exact(px, pz, eps=0.025) for (px, pz) in q_bed_w):
            continue
        zw_a = (fgm_w.ceil_y(anc_x + pa_w.x, anc_z - pa_w.y, 0.35) - by_r) + 0.22
        zw_b = (fgm_w.ceil_y(anc_x + pb_w.x, anc_z - pb_w.y, 0.35) - by_r) + 0.22
        zf_a = (fgm_w.ceil_y(anc_x + pa_f.x, anc_z - pa_f.y, 0.35) - by_r) + 0.036
        zf_b = (fgm_w.ceil_y(anc_x + pb_f.x, anc_z - pb_f.y, 0.35) - by_r) + 0.036
        b_mat = M["PLANT_SOIL"]
        q_bd = [
            Vector((pa_w.x, pa_w.y, pa_w.z + zw_a)),
            Vector((pa_f.x, pa_f.y, pa_f.z + zf_a)),
            Vector((pb_f.x, pb_f.y, pb_f.z + zf_b)),
            Vector((pb_w.x, pb_w.y, pb_w.z + zw_b)),
        ]
        if (q_bd[1] - q_bd[0]).cross(q_bd[2] - q_bd[0]).z < 0.0:
            q_bd = [q_bd[0], q_bd[3], q_bd[2], q_bd[1]]
        ab.add_quad(q_bd[0], q_bd[1], q_bd[2], q_bd[3], [(0, 0), (0, 1.8), (0.9, 1.8), (0.9, 0)], b_mat)

    def _bed_z_fn(lx, ly):
        dp = Vector((lx - p_r0.x, ly - p_r0.y, 0.0))
        d_n = max(0.0, min(bed_depth, dp.dot(fn_r)))
        lift = 0.20 * (1.0 - d_n / bed_depth) + 0.034 * (d_n / bed_depth)
        return (fgm_w.ceil_y(anc_x + lx, anc_z - ly, 0.35) - anc_y) + lift

    # Deep dark forest-olive & natural green shrub bank filling u = 1.1 .. 14.0m and overhanging forward to n ~ 4.0m (#68!)
    for gu, gn, grx, gry, gh, gmat, gsd in [
        (1.15, 1.40, 1.05, 0.90, 1.08, M["SHRUB_DARK_OLIVE"], 8280),
        (2.35, 1.65, 1.18, 1.02, 1.08, M["SHRUB_DARK_OLIVE"], 8282),
        (5.45, 2.72, 1.58, 1.42, 1.66, M["SHRUB_DARK_OLIVE"], 8289),
        (7.25, 2.68, 1.68, 1.46, 1.88, M["SHRUB_DARK_OLIVE"], 8283),
        (9.35, 2.52, 1.74, 1.44, 2.04, M["SHRUB_DARK_OLIVE"], 8284),
        (11.55, 2.35, 1.74, 1.38, 2.14, M["SHRUB_DARK_OLIVE"], 8285),
        (13.75, 2.25, 1.38, 1.25, 1.88, M["HEDGE_LEAF"], 8286),
    ]:
        pg = p_r0 + fu_r * gu + fn_r * gn
        if not ag.hit(anc_x + pg.x, anc_z - pg.y, pad_m=gry + 0.12):
            add_organic_shrub_dome(
                ab, (pg.x, pg.y), fu_r, rx=grx, ry=gry, height=gh, z_fn=_bed_z_fn,
                core_mat_idx=M["HEDGE_CORE"], leaf_mat_idx=gmat,
                seed=gsd, card_size=(0.64 if gh > 1.3 else 0.50), natural_wild=True,
            )
    # Small low dark-claret Berberis cushion right behind the middle-step green border hedge (1:1 crop_68!)
    p_berb = p_r0 + fu_r * 0.92 + fn_r * 2.15
    if not ag.hit(anc_x + p_berb.x, anc_z - p_berb.y, pad_m=0.65):
        add_organic_shrub_dome(
            ab, (p_berb.x, p_berb.y), fu_r, rx=0.68, ry=0.56, height=0.54, z_fn=_bed_z_fn,
            core_mat_idx=M["PLUM_BARK"], leaf_mat_idx=M["SHRUB_PURPLE_LEAF"],
            seed=8288, card_size=0.42, natural_wild=True,
        )

    # Dense, full, low-branching dark purple-plum Blutpflaume shrub mass blending across u = 3.1..6.4m (#68!)
    for l_u, l_n, l_rx, l_ry, l_h, l_sd in [
        (3.25, 2.20, 1.62, 1.34, 3.38, 8279),
        (5.15, 2.30, 1.68, 1.36, 3.52, 8281),
    ]:
        p_sh_dark = p_r0 + fu_r * l_u + fn_r * l_n
        if not ag.hit(anc_x + p_sh_dark.x, anc_z - p_sh_dark.y, pad_m=1.22):
            add_airy_plum_shrub(
                ab, (p_sh_dark.x, p_sh_dark.y), fu_r, rx=l_rx, ry=l_ry, height=l_h, z_fn=_bed_z_fn,
                bark_mat_idx=M["PLUM_BARK"], plum_leaf_mat_idx=M["SHRUB_PURPLE_LEAF"], seed=l_sd,
            )


def build_glb_3_tha_west(data, ts, ag, coll_boxes):
    _clear_scene()
    anc_x, anc_z = 675.0, 235.0
    anc_y = float(ts.hgt_at(anc_x, anc_z))
    mats, M = create_z7_materials("west")
    ab = ArchBuilder()
    fgm_w = FSBGroundMaxY(ts, x0=560.0, x1=705.0, z0=180.0, z1=275.0, res=0.50)

    b2_items = [b for b in data["buildings"] if b["bucket"] == "tha_west"]
    added_tha19_arch = False
    eave_l27, eave_s27, eave_r27 = 7.76, 9.28, 8.68

    for idx, b in enumerate(b2_items):
        if b["asphalt_hits"] > 0:
            continue
        role = b["role"]
        obb = b["obb"]
        by = float(b["base_y"])

        if role == "tha_27_29_fahrschule":
            is_stair27 = b["id"].startswith("z7_b_044")
            is_left27 = b["id"].startswith("z7_b_083")
            is_right27 = b["id"].startswith("z7_b_086")
            is_small = (b["area"] < 42.0) and not is_stair27

            if is_stair27:
                eave_h, ridge_h = eave_s27, 0.2
            elif is_left27:
                eave_h, ridge_h = eave_l27, 2.5
            elif is_right27:
                eave_h, ridge_h = eave_r27, 3.4
            elif b["id"].startswith("z7_b_090"):
                eave_h, ridge_h = 8.35, 0.5
            elif b["id"].startswith("z7_b_069"):
                eave_h, ridge_h = 8.45, 1.95
            else:
                eave_h = 9.0 if not is_small else 8.3
                ridge_h = 2.8 if not is_small else 1.6

            if is_stair27 or is_right27:
                wmat = M["STUCCO_BUTTER_OCHRE"]
            elif is_left27:
                wmat = M["STUCCO_PEACH_CREAM"]
            else:
                wmat = M["STUCCO_BUTTER_YEL"] if (idx % 2 == 0) else M["STUCCO_CREAM"]

            skip_wall_27 = None
            if is_left27:
                skip_wall_27 = lambda ei, x0, z0, x1, z1: ei in (5, 6)
            elif is_stair27:
                skip_wall_27 = lambda ei, x0, z0, x1, z1: ei == 3
            elif is_right27:
                skip_wall_27 = lambda ei, x0, z0, x1, z1: ei == 0

            use_coping_27 = not (is_left27 or is_stair27 or is_right27)
            add_polygon_prism(
                ab, b["poly"], by, by + eave_h, wmat,
                (M["ROOF_SLATE_DARK"] if (is_stair27 or is_left27 or is_right27) else M["ROOF_RED"]),
                anc_x, anc_z, anc_y, plinth_mat=M["PLINTH_RED"], plinth_h=0.44,
                coping_mat=(M["BROWN_FASCIA"] if use_coping_27 else None),
                coping_h=(0.16 if use_coping_27 else 0.0),
                skip_wall_edge_fn=skip_wall_27,
            )
            if not is_small and not is_stair27:
                skip_win_27 = None
                if is_left27:
                    skip_win_27 = lambda x0, z0, x1, z1: (0.5 * (z0 + z1) < 241.5)
                elif is_right27:
                    skip_win_27 = lambda x0, z0, x1, z1: (0.5 * (z0 + z1) < 248.5 and math.hypot(x1 - x0, z1 - z0) > 10.0)
                populate_poly_windows(
                    ab, b["poly"], by, by + eave_h, (2 if is_left27 else 3), M, anc_x, anc_z, anc_y,
                    seed=800 + idx, plinth_h=0.65, min_edge=3.4, win_w=1.54, win_h=1.36,
                    bay_pitch=3.15, use_dark_umber_frames=True, wall_reveal_mat=wmat,
                    skip_edge_fn=skip_win_27, dark_frame_mat=M["BRONZE_FRAME"],
                    first_floor_dz=(-0.55 if b["id"].startswith("z7_b_069") else 0.0),
                )
                if not (is_left27 or is_right27):
                    add_pitched_gable_roof(
                        ab, obb, by + eave_h + 0.14, ridge_h, M["ROOF_RED"], wmat,
                        M["BROWN_FASCIA"], M["ALUM_SILL"], by, anc_x, anc_z, anc_y,
                        overhang_l=0.34, overhang_w=0.42, add_chimney=(b["area"] > 120.0),
                        chimney_mat=M["KLINKER_DARK"], ag=ag,
                    )
                coll_boxes.append({
                    "id": b["id"], "kind": "building",
                    "cx": obb["cx"], "cz": obb["cz"], "length": obb["length"], "width": obb["width"],
                    "yawDeg": obb["yawDeg"], "baseY": by, "height": round(eave_h + ridge_h, 2),
                })

        elif role == "tha_23_25_block":
            is_small = b["area"] < 40.0
            eave_h = 9.6 if not is_small else 8.8
            ridge_h = 3.5 if not is_small else 2.2
            # HUNT11-02: warm cream-beige stucco #E5D4B8, crisp white PVC frames, terracotta/peach stairwell strips,
            # red-tile roof with dormers, chamfered balconies w/ flower boxes & clinker entrance steps!
            wmat = M["STUCCO_23_BEIGE"]
            add_polygon_prism(
                ab, b["poly"], by, by + eave_h, wmat, M["ROOF_RED"],
                anc_x, anc_z, anc_y, plinth_mat=M["PLINTH_RED"], plinth_h=0.52,
            )
            if not is_small:
                populate_poly_windows(
                    ab, b["poly"], by, by + eave_h, 3, M, anc_x, anc_z, anc_y,
                    seed=840 + idx, plinth_h=0.70, min_edge=3.2, win_w=1.42, win_h=1.34,
                    bay_pitch=2.95, use_dark_umber_frames=False, frame_mat=M["WHITE_TRIM"],
                    accent_mat=M["STUCCO_PEACH_CREAM"], spandrel_mat=M["STUCCO_TERRACOTTA"],
                    stairwell_on_longest=True, wall_reveal_mat=wmat, add_rollladen_boxes=True,
                )
                n_st_23 = Vector((0.0, 1.0, 0.0))
                d_23 = [(n_st_23, ([-4.0, -1.3, 1.3, 4.0] if float(obb["length"]) > 13.0 else [-2.4, 2.4]), 2.15, 1.40)]
                add_pitched_gable_roof(
                    ab, obb, by + eave_h, ridge_h, M["ROOF_RED"], wmat,
                    M["BROWN_FASCIA"], M["ALUM_SILL"], by, anc_x, anc_z, anc_y,
                    overhang_l=0.35, overhang_w=0.45, add_chimney=(b["area"] > 100.0),
                    chimney_mat=M["KLINKER_DARK"], ag=ag,
                    dormers=d_23, dormer_mat=M["STUCCO_23_BEIGE"],
                    dormer_frame_mat=M["WHITE_TRIM"], win_mat=M["WIN_THA7"], dormer_dark_umber=False,
                )
                if b["id"].startswith("z7_b_026"):
                    poly_23 = b["poly"]
                    cx_23 = sum(p_[0] for p_ in poly_23) / len(poly_23)
                    cz_23 = sum(p_[1] for p_ in poly_23) / len(poly_23)
                    street_ldir = Vector((-0.74, 0.67, 0.0)).normalized()
                    c_23_l = w2l(cx_23, cz_23, by, anc_x, anc_z, anc_y)
                    n_bal_23 = 0
                    for ei in range(len(poly_23)):
                        x0, z0 = poly_23[ei]
                        x1, z1 = poly_23[(ei + 1) % len(poly_23)]
                        seg_l = math.hypot(x1 - x0, z1 - z0)
                        if seg_l < 7.6:
                            continue
                        p0 = w2l(x0, z0, by, anc_x, anc_z, anc_y)
                        p1 = w2l(x1, z1, by, anc_x, anc_z, anc_y)
                        u_e = (p1 - p0).normalized()
                        n_e = u_e.cross(UP).normalized()
                        mid_l = w2l(0.5 * (x0 + x1), 0.5 * (z0 + z1), by, anc_x, anc_z, anc_y) - c_23_l
                        if mid_l.dot(n_e) < 0.0:
                            p0, p1 = p1, p0
                            u_e = -u_e
                            n_e = -n_e
                        if n_e.dot(street_ldir) < 0.32:
                            continue
                        for u_balc in (0.36 * seg_l, 0.70 * seg_l):
                            bc_b = p0 + u_e * u_balc
                            for fl_i, z_b in enumerate((3.22, 6.05)):
                                add_chamfered_concrete_balcony(
                                    ab, bc_b, u_e, n_e, width=3.15, depth=1.18, slab_z=z_b,
                                    conc_mat=M["CONC_WEATHERED_BALC"], soffit_mat=M["PLINTH_CONC"],
                                    flowerbox_mat=M["FLOWER_BOX"], leaf_mat=M["HEDGE_LEAF"],
                                    flower_red_mat=M["FLOWER_RED"], flower_white_mat=M["FLOWER_WHITE"],
                                    seed=2325 + ei * 31 + n_bal_23 * 7 + fl_i * 3, plant_card_mat=M["BALC_PLANTS"],
                                )
                        n_bal_23 += 1
                coll_boxes.append({
                    "id": b["id"], "kind": "building",
                    "cx": obb["cx"], "cz": obb["cz"], "length": obb["length"], "width": obb["width"],
                    "yawDeg": obb["yawDeg"], "baseY": by, "height": round(eave_h + ridge_h, 2),
                })

        elif role == "tha_23_25_garage":
            add_garage_row_oriented(
                ab, obb["cx"], obb["cz"], by, obb["width"], obb["length"], obb["yawDeg"] + 90.0,
                door_side_world=(0.45, 0.89), wall_mat=M["STUCCO_PRECAST"], M=M,
                anc_x=anc_x, anc_z=anc_z, anc_y=anc_y, n_bays=1, h_front=2.58, h_back=2.44,
            )
            coll_boxes.append({
                "id": b["id"], "kind": "garage",
                "cx": obb["cx"], "cz": obb["cz"], "length": obb["length"], "width": obb["width"],
                "yawDeg": obb["yawDeg"], "baseY": by, "height": 2.65,
            })

        elif role == "tha_17_21_arched":
            is_small = b["area"] < 45.0
            eave_h = 9.75 if not is_small else 8.2
            ridge_h = 4.65 if not is_small else 1.8
            is_b19 = (not is_small) and (675.0 <= obb["cx"] <= 691.0)
            is_b21 = (not is_small) and b["id"].startswith("z7_b_106")
            wmat = M["STUCCO_CREAM"] if is_b19 else M["STUCCO_TAUPE"]

            skip_wall_19_21 = None
            if is_b19:
                skip_wall_19_21 = lambda ei, x0, z0, x1, z1: ei in (16, 20)
            elif is_b21:
                skip_wall_19_21 = lambda ei, x0, z0, x1, z1: ei in (8, 9, 10)

            add_polygon_prism(
                ab, b["poly"], by, by + eave_h, wmat, M["ROOF_SLATE_DARK"],
                anc_x, anc_z, anc_y, plinth_mat=M["PLINTH_RED"], plinth_h=0.86,
                coping_mat=M["BROWN_FASCIA"], coping_h=0.56,
                skip_wall_edge_fn=skip_wall_19_21,
            )
            if not is_small:
                skip_19_21 = None
                if is_b19:
                    skip_19_21 = lambda x0, z0, x1, z1: (0.5 * (z0 + z1) < 203.2 and math.hypot(x1 - x0, z1 - z0) > 4.5)
                elif is_b21:
                    skip_19_21 = lambda x0, z0, x1, z1: (662.8 <= min(x0, x1) and max(x0, x1) <= 672.1 and 0.5 * (z0 + z1) < 206.1)
                populate_poly_windows(
                    ab, b["poly"], by, by + eave_h, 3, M, anc_x, anc_z, anc_y,
                    seed=880 + idx, plinth_h=0.68, min_edge=3.2, win_w=1.46, win_h=1.34,
                    bay_pitch=2.88, use_dark_umber_frames=True, wall_reveal_mat=wmat,
                    skip_edge_fn=skip_19_21,
                )
                if is_b21:
                    # Edge 8 (671.78,203.44 -> 666.72,205.82): left 2-leaf casement + middle narrow 1-leaf window (#61!)
                    pa21 = w2l(671.78, 203.44, by, anc_x, anc_z, anc_y)
                    pb21 = w2l(666.72, 205.82, by, anc_x, anc_z, anc_y)
                    u21 = (pb21 - pa21).normalized()
                    uv_21_l = ((0.030, 0.572, 0.102, 0.945), (0.152, 0.572, 0.224, 0.945))
                    uv_21_r = ((0.285, 0.160, 0.355, 0.435), (0.030, 0.572, 0.102, 0.945))
                    cols_21 = [(0.76, 2.28, True), (3.46, 4.40, False)]
                    ops_21 = [(wx0_21, wx1_21, z21, z21 + 1.30) for (wx0_21, wx1_21, _tp) in cols_21 for z21 in (1.16, 4.00, 6.84)]
                    build_perforated_facade_wall(ab, pa21, pb21, 0.86, eave_h, ops_21, wmat, plinth_mat=M["PLINTH_RED"])
                    for c21, (wx0_21, wx1_21, two_p21) in enumerate(cols_21):
                        for fl21, z21 in enumerate((1.16, 4.00, 6.84)):
                            add_dark_umber_tha7_window(
                                ab, pa21, u21, wx0_21, wx1_21, z21, z21 + 1.30,
                                M["WIN_THA7"], wmat, M["UMBER_FRAME"], M["ALUM_SILL"],
                                seed=921, floor_idx=fl21, col_idx=c21, two_pane=two_p21,
                                custom_glass_uvs=(uv_21_l if c21 == 0 else uv_21_r),
                                inward_recess=0.16, frame_thick=0.092, drip_stain_mat=M["DRIP_STAIN_AO"],
                            )
                    # Edge 9 (blank step cheek) + Edge 10 (666.08,204.50 -> 663.04,205.94): stepped brighter-white wing
                    # with 3/4-closed light-grey Rollladen shutter on ground floor (1:1 crop_59_61_tha19_windows_sign.png!)
                    p9a = w2l(666.72, 205.82, by, anc_x, anc_z, anc_y)
                    p9b = w2l(666.08, 204.50, by, anc_x, anc_z, anc_y)
                    p10b = w2l(663.04, 205.94, by, anc_x, anc_z, anc_y)
                    build_perforated_facade_wall(ab, p9a, p9b, 0.86, eave_h, (), M["STUCCO_WHITE"], plinth_mat=M["PLINTH_RED"])
                    ops_10 = [(0.74, 2.24, z21, z21 + 1.30) for z21 in (1.16, 4.00, 6.84)]
                    build_perforated_facade_wall(ab, p9b, p10b, 0.86, eave_h, ops_10, M["STUCCO_WHITE"], plinth_mat=M["PLINTH_RED"])
                    u10 = (p10b - p9b).normalized()
                    for fl10, z10 in enumerate((1.16, 4.00, 6.84)):
                        add_dark_umber_tha7_window(
                            ab, p9b, u10, 0.74, 2.24, z10, z10 + 1.30,
                            M["WIN_THA7"], M["STUCCO_WHITE"], M["UMBER_FRAME"], M["ALUM_SILL"],
                            seed=923, floor_idx=fl10, col_idx=2, two_pane=True,
                            rollladen_mat=M["ROLLLADEN_SLATS"], rollladen_frac=(0.74 if fl10 == 0 else None),
                            custom_glass_uvs=uv_21_l, inward_recess=0.16, frame_thick=0.092,
                            drip_stain_mat=M["DRIP_STAIN_AO"],
                        )

                roof_obb = dict(obb)
                if b["id"].startswith("z7_b_106"):
                    roof_obb["width"] = 11.45
                    roof_obb["cx"] = round(float(obb["cx"]) + 0.427 * 0.15, 2)
                    roof_obb["cz"] = round(float(obb["cz"]) + 0.904 * 0.15, 2)
                n_street = Vector((0.0, 1.0, 0.0))
                if is_b19:
                    d_spec = [(n_street, [-5.1, 5.1], 2.55, 1.52)]
                else:
                    d_spec = [(n_street, [-4.2, 4.2], 2.35, 1.44)]
                add_pitched_gable_roof(
                    ab, roof_obb, by + eave_h + 0.54, ridge_h, M["ROOF_SLATE_DARK"], wmat,
                    M["BROWN_FASCIA"], M["ALUM_SILL"], by, anc_x, anc_z, anc_y,
                    overhang_l=0.05, overhang_w=0.38, add_chimney=True, chimney_mat=M["KLINKER_DARK"],
                    ag=ag, dormers=d_spec, dormer_mat=M["ROOF_SLATE_DARK"],
                    dormer_frame_mat=M["UMBER_FRAME"], win_mat=M["WIN_THA7"], dormer_dark_umber=True,
                )
                if not added_tha19_arch and is_b19:
                    added_tha19_arch = True
                    _build_hero_tha19_frontage_and_arch(ab, b, ts, ag, M, anc_x, anc_z, anc_y, eave_h)

                coll_boxes.append({
                    "id": b["id"], "kind": "building",
                    "cx": obb["cx"], "cz": obb["cz"], "length": obb["length"], "width": obb["width"],
                    "yawDeg": obb["yawDeg"], "baseY": by, "height": round(eave_h + ridge_h + 0.56, 2),
                })

        elif role in ("tha_11_15_stucco", "schubert_2_brick_corner"):
            continue

        elif role == "wagner_8_house":
            eave_h, ridge_h = 6.2, 3.2
            add_polygon_prism(
                ab, b["poly"], by, by + eave_h, M["STUCCO_CREAM"], M["ROOF_RED"],
                anc_x, anc_z, anc_y, plinth_mat=M["PLINTH_CONC"], plinth_h=0.55,
            )
            populate_poly_windows(
                ab, b["poly"], by, by + eave_h, 2, M, anc_x, anc_z, anc_y,
                seed=980 + idx, plinth_h=0.65, min_edge=3.0, win_w=1.35, bay_pitch=2.9,
            )
            add_pitched_gable_roof(
                ab, obb, by + eave_h, ridge_h, M["ROOF_RED"], M["STUCCO_CREAM"],
                M["BROWN_FASCIA"], M["ALUM_SILL"], by, anc_x, anc_z, anc_y,
                overhang_l=0.35, overhang_w=0.42, add_chimney=True, chimney_mat=M["KLINKER_DARK"],
            )
            coll_boxes.append({
                "id": b["id"], "kind": "building",
                "cx": obb["cx"], "cz": obb["cz"], "length": obb["length"], "width": obb["width"],
                "yawDeg": obb["yawDeg"], "baseY": by, "height": round(eave_h + ridge_h, 2),
            })

    b_l27 = next((b for b in b2_items if b["id"].startswith("z7_b_083")), None)
    b_s27 = next((b for b in b2_items if b["id"].startswith("z7_b_044")), None)
    b_r27 = next((b for b in b2_items if b["id"].startswith("z7_b_086")), None)
    if b_l27 and b_s27 and b_r27:
        _build_hero_tha27_frontage(
            ab, b_l27, b_s27, b_r27, ts, fgm_w, ag, M, anc_x, anc_z, anc_y,
            eave_l=eave_l27, eave_s=eave_s27, eave_r=eave_r27,
        )

    obj = ab.to_object("BZ_Z7_THA_West_17_29", mats)
    return _export_and_verify(obj, "bz_z7_tha_west_11_29", anc_x, anc_z, anc_y, ag)


# ==============================================================================
# GLB 4 (3B): bz_z7_tha_11_15_schubert2.glb (BRIGHT WARM-WHITE / CREAM FACADES & RED CLAY ROOFS #64!)
# ==============================================================================
def build_glb_3b_schubert_corner(data, ts, ag, coll_boxes):
    _clear_scene()
    anc_x, anc_z = 758.0, 206.0
    anc_y = float(ts.hgt_at(anc_x, anc_z))
    mats, M = create_z7_materials("schubert")
    ab = ArchBuilder()

    def surf_local_z(lx, ly):
        return float(ts.surface_y(anc_x + lx, anc_z - ly)) - anc_y

    b2_items = [
        b for b in data["buildings"]
        if b["bucket"] == "tha_west" and b["role"] in ("tha_11_15_stucco", "schubert_2_brick_corner")
    ]
    added_tha11_ent = False
    for idx, b in enumerate(b2_items):
        if b["asphalt_hits"] > 0:
            continue
        role = b["role"]
        obb = b["obb"]
        by = float(b["base_y"])

        if role == "tha_11_15_stucco":
            is_small = b["area"] < 25.0
            eave_h = 10.0 if not is_small else 8.8
            ridge_h = 4.0 if not is_small else 1.5
            wmat = M["STUCCO_WHITE"] if (idx % 2 == 0) else M["STUCCO_CREAM"]
            add_polygon_prism(
                ab, b["poly"], by, by + eave_h, wmat, M["ROOF_RED"],
                anc_x, anc_z, anc_y, plinth_mat=M["PLINTH_RED"], plinth_h=0.52,
            )
            if not is_small:
                populate_poly_windows(
                    ab, b["poly"], by, by + eave_h, 3, M, anc_x, anc_z, anc_y,
                    seed=920 + idx, plinth_h=0.72, min_edge=3.2, win_w=1.48, win_h=1.32,
                    bay_pitch=3.05, use_dark_umber_frames=True, wall_reveal_mat=wmat,
                    accent_mat=M["STUCCO_BUTTER_YEL"], stairwell_on_longest=(b["area"] > 80.0),
                )
                n_street_11 = Vector((0.0, 1.0, 0.0))
                d_11 = [(n_street_11, ([-3.2, 3.2] if obb["length"] > 11.0 else [0.0]), 2.25, 1.42)]
                add_pitched_gable_roof(
                    ab, obb, by + eave_h, ridge_h, M["ROOF_RED"], wmat,
                    M["BROWN_FASCIA"], M["ALUM_SILL"], by, anc_x, anc_z, anc_y,
                    overhang_l=0.35, overhang_w=0.45, add_chimney=(b["area"] > 90.0),
                    chimney_mat=M["KLINKER_DARK"], ag=ag,
                    dormers=d_11, dormer_mat=M["STUCCO_WHITE"],
                    dormer_frame_mat=M["WHITE_TRIM"], win_mat=M["WIN_THA7"], dormer_dark_umber=False,
                )
                if not added_tha11_ent and b["id"].startswith("z7_b_093"):
                    added_tha11_ent = True
                    c11, u11, n11, L11, W11 = obb_frame_blender(obb, by, anc_x, anc_z, anc_y)
                    fn11 = n11 if n11.y >= 0.0 else -n11
                    fu11 = UP.cross(fn11).normalized()
                    ec = c11 + fn11 * (0.5 * W11 + 0.04)
                    ab.add_obox(ec, fu11, fn11, -1.65, 1.65, -0.02, 0.04, 0.52, eave_h - 0.1, M["STUCCO_BUTTER_YEL"], uv=2.4)
                    ab.add_obox(ec, fu11, fn11, -1.55, 1.55, 0.0, 1.15, 2.52, 2.70, M["ANTHRACITE"], uv=1.4)
                    ab.add_quad(
                        ec - fu11 * 0.85 + fn11 * 0.06 + UP * 0.05,
                        ec + fu11 * 0.85 + fn11 * 0.06 + UP * 0.05,
                        ec + fu11 * 0.85 + fn11 * 0.06 + UP * 2.50,
                        ec - fu11 * 0.85 + fn11 * 0.06 + UP * 2.50,
                        [(0, 0), (1, 0), (1, 1), (0, 1)], M["ENT_DOOR"],
                    )
                    for ks in range(4):
                        ya = 0.1 + ks * 1.4
                        yb = ya + 1.4
                        pts_w = [ec - fu11 * 1.1 + fn11 * ya, ec + fu11 * 1.1 + fn11 * ya,
                                 ec + fu11 * 1.1 + fn11 * yb, ec - fu11 * 1.1 + fn11 * yb]
                        if not ag.quad_hits([(anc_x + p.x, anc_z - p.y) for p in pts_w], pad_m=0.15):
                            q11 = [Vector((p.x, p.y, surf_local_z(p.x, p.y) + 0.055)) for p in pts_w]
                            if (q11[1] - q11[0]).cross(q11[2] - q11[0]).z < 0.0:
                                q11 = [q11[0], q11[3], q11[2], q11[1]]
                            ab.add_quad(*q11, [(0, 0), (1.5, 0), (1.5, 1.0), (0, 1.0)], M["PAVER_GREY"])

                coll_boxes.append({
                    "id": b["id"], "kind": "building",
                    "cx": obb["cx"], "cz": obb["cz"], "length": obb["length"], "width": obb["width"],
                    "yawDeg": obb["yawDeg"], "baseY": by, "height": round(eave_h + ridge_h, 2),
                })

        elif role == "schubert_2_brick_corner":
            is_small = b["area"] < 25.0
            eave_h = 10.4 if not is_small else 9.0
            ridge_h = 4.0 if not is_small else 1.4
            wmat = M["STUCCO_WHITE"] if obb["cz"] < 200.0 else M["STUCCO_CREAM"]
            add_polygon_prism(
                ab, b["poly"], by, by + eave_h, wmat, M["ROOF_RED"],
                anc_x, anc_z, anc_y, plinth_mat=M["PLINTH_RED"], plinth_h=0.56,
            )
            if not is_small:
                populate_poly_windows(
                    ab, b["poly"], by, by + eave_h, 3, M, anc_x, anc_z, anc_y,
                    seed=950 + idx, plinth_h=0.74, min_edge=3.2, win_w=1.50, win_h=1.32,
                    bay_pitch=3.0, use_dark_umber_frames=True, wall_reveal_mat=wmat,
                )
                n_st_sch = Vector((0.0, 1.0, 0.0))
                d_sch = [(n_st_sch, [0.0], 2.30, 1.45)]
                add_pitched_gable_roof(
                    ab, obb, by + eave_h, ridge_h, M["ROOF_RED"], wmat,
                    M["BROWN_FASCIA"], M["ALUM_SILL"], by, anc_x, anc_z, anc_y,
                    overhang_l=0.35, overhang_w=0.45, add_chimney=(b["area"] > 80.0),
                    chimney_mat=M["KLINKER_DARK"], ag=ag,
                    dormers=d_sch, dormer_mat=M["STUCCO_WHITE"],
                    dormer_frame_mat=M["WHITE_TRIM"], win_mat=M["WIN_THA7"], dormer_dark_umber=False,
                )
                coll_boxes.append({
                    "id": b["id"], "kind": "building",
                    "cx": obb["cx"], "cz": obb["cz"], "length": obb["length"], "width": obb["width"],
                    "yawDeg": obb["yawDeg"], "baseY": by, "height": round(eave_h + ridge_h, 2),
                })

    obj = ab.to_object("BZ_Z7_THA_11_15_Schubert2", mats)
    return _export_and_verify(obj, "bz_z7_tha_11_15_schubert2", anc_x, anc_z, anc_y, ag)


# ==============================================================================
# GLB 5 (4): bz_z7_tha_north_eastcurve.glb (BRIGHT NORTH ROWHOUSES W/ WHITE DORMERS & PRECAST GARAGE PANELS #64 & #65!)
# ==============================================================================
def build_glb_4_tha_north_east(data, ts, ag, coll_boxes):
    _clear_scene()
    anc_x, anc_z = 830.0, 145.0
    anc_y = float(ts.hgt_at(anc_x, anc_z))
    mats, M = create_z7_materials("north")
    ab = ArchBuilder()

    b3_items = [b for b in data["buildings"] if b["bucket"] == "tha_north_east"]
    for idx, b in enumerate(b3_items):
        role = b["role"]
        obb = b["obb"]
        by_raw = float(b["base_y"])
        fsb_med_b = float(np.median([float(ts.surface_y(pxb, pzb, mode="max_ground")) for (pxb, pzb) in b["poly"]]))
        by = max(by_raw, fsb_med_b - 0.02)

        if role == "duerer_1_5_green_coping":
            h_slab = 12.6
            add_polygon_prism(
                ab, b["poly"], by, by + h_slab, M["STUCCO_WHITE"], M["ROOF_GRAVEL"],
                anc_x, anc_z, anc_y, plinth_mat=M["PLINTH_CONC"], plinth_h=0.55,
                coping_mat=M["GREEN_COPING"], coping_h=0.64, uv_scale=3.0, roof_uv=4.2,
            )
            populate_poly_windows(
                ab, b["poly"], by, by + h_slab, 4, M, anc_x, anc_z, anc_y,
                seed=1100 + idx, plinth_h=0.65, min_edge=3.2, win_w=1.85, win_h=1.28,
                bay_pitch=3.2, frame_mat=M["WHITE_TRIM"], add_rollladen_boxes=True,
            )
            c, u, n, L, W = obb_frame_blender(obb, by, anc_x, anc_z, anc_y)
            fn = n if n.y <= 0.0 else -n
            fu = UP.cross(fn).normalized()
            for bu_off in (-0.28 * L, 0.22 * L):
                for bfl in (3.15, 6.10, 9.05):
                    add_real_balcony(
                        ab, c + fu * bu_off + fn * (0.5 * W), fu, fn, 3.55, 1.25, bfl,
                        M["BALC_TAUPE"], M["ALUM_SILL"], solid_parapet_mat=M["BALC_TAUPE"],
                        flower_mat=(M["FLOWER_RED"] if bfl == 6.10 else None),
                        awning_mat=(M["WHITE_TRIM"] if bfl in (6.10, 9.05) else None),
                    )
            coll_boxes.append({
                "id": b["id"], "kind": "building",
                "cx": obb["cx"], "cz": obb["cz"], "length": obb["length"], "width": obb["width"],
                "yawDeg": obb["yawDeg"], "baseY": by, "height": round(h_slab + 0.68, 2),
            })

        elif role == "kaethe_kollwitz_south":
            # #64: Bright warm-white / pale-cream plaster rowhouses w/ pitched red-orange clay-tile roofs,
            # prominent white-cheeked gabled wall dormers & crisp white cantilevered balconies!
            is_small = b["area"] < 28.0
            eave_h = 9.4 if not is_small else 8.3
            ridge_h = 4.2 if not is_small else 1.5
            wmat = M["STUCCO_WHITE"] if (idx % 2 == 0) else M["STUCCO_CREAM"]
            add_polygon_prism(
                ab, b["poly"], by, by + eave_h, wmat, M["ROOF_RED"],
                anc_x, anc_z, anc_y, plinth_mat=M["PLINTH_CONC"], plinth_h=0.52,
            )
            if not is_small:
                populate_poly_windows(
                    ab, b["poly"], by, by + eave_h, 3, M, anc_x, anc_z, anc_y,
                    seed=1150 + idx, plinth_h=0.68, min_edge=3.0, win_w=1.48, bay_pitch=2.95,
                    frame_mat=M["WHITE_TRIM"], add_rollladen_boxes=True,
                )
                n_south = Vector((0.35, -1.0, 0.0)).normalized()
                d_row = [(n_south, ([-2.8, 2.8] if obb["length"] > 11.0 else [0.0]), 2.38, 1.54)]
                add_pitched_gable_roof(
                    ab, obb, by + eave_h, ridge_h, M["ROOF_RED"], wmat,
                    M["BROWN_FASCIA"], M["ALUM_SILL"], by, anc_x, anc_z, anc_y,
                    overhang_l=0.34, overhang_w=0.44, add_chimney=(b["area"] > 75.0),
                    chimney_mat=M["KLINKER_DARK"], ag=ag,
                    dormers=d_row, dormer_mat=M["STUCCO_WHITE"],
                    dormer_frame_mat=M["WHITE_TRIM"], win_mat=M["WIN_THA7"], dormer_dark_umber=False,
                )
                if b["area"] > 65.0:
                    c_k, u_k, n_k, L_k, W_k = obb_frame_blender(obb, by, anc_x, anc_z, anc_y)
                    fn_k = n_k if n_k.y <= 0.0 else -n_k
                    fu_k = UP.cross(fn_k).normalized()
                    b_test = c_k + fn_k * (0.5 * W_k + 1.15)
                    if not ag.hit(anc_x + b_test.x, anc_z - b_test.y, pad_m=0.35):
                        for bfl_k in (3.12, 6.02):
                            add_real_balcony(
                                ab, c_k + fn_k * (0.5 * W_k), fu_k, fn_k, min(3.45, 0.46 * L_k), 1.18, bfl_k,
                                M["STUCCO_WHITE"], M["WHITE_TRIM"], solid_parapet_mat=M["STUCCO_WHITE"],
                                flower_mat=(M["FLOWER_RED"] if bfl_k == 6.02 else None),
                            )

                coll_boxes.append({
                    "id": b["id"], "kind": "building",
                    "cx": obb["cx"], "cz": obb["cz"], "length": obb["length"], "width": obb["width"],
                    "yawDeg": obb["yawDeg"], "baseY": by, "height": round(eave_h + ridge_h, 2),
                })

        elif role == "tha_north_19_l_garage":
            # #64 & #65: White/light-grey precast concrete flat-roof garage block directly behind the north hedge
            # & splayed tree island, with crisp 3D precast pilasters, recessed rectangular wall panels, and light
            # galvanized roof coping trim visible right behind the Zeichen 121 sign in compare_03!
            h_gar = 2.86
            add_polygon_prism(
                ab, b["poly"], by, by + h_gar, M["STUCCO_PRECAST"], M["ROOF_GRAVEL"],
                anc_x, anc_z, anc_y, coping_mat=M["ALUM_SILL"], coping_h=0.14,
                uv_scale=2.8, roof_uv=4.0,
            )
            poly = b["poly"]
            for ei in range(len(poly)):
                x0, z0 = poly[ei]
                x1, z1 = poly[(ei + 1) % len(poly)]
                seg_l = math.hypot(x1 - x0, z1 - z0)
                if seg_l < 10.0:
                    continue
                p0 = w2l(x0, z0, by, anc_x, anc_z, anc_y)
                p1 = w2l(x1, z1, by, anc_x, anc_z, anc_y)
                u_e = (p1 - p0).normalized()
                n_e = u_e.cross(UP).normalized()
                if ei == 1:
                    # South-facing Edge 1 (652.52,166.94 -> 685.30,157.90, L=34.0m) facing THA:
                    # authentic precast concrete garage rear wall panels w/ raised white pilasters & recessed panels!
                    nb = max(4, int(round(seg_l / 2.83)))
                    bw = seg_l / nb
                    for bi in range(nb):
                        u_a = bi * bw
                        u_b = (bi + 1) * bw
                        c_bay = p0 + u_e * (0.5 * (u_a + u_b))
                        hw_b = 0.5 * bw
                        # Raised precast pilaster & upper cornice beam
                        ab.add_obox(c_bay, u_e, n_e, -hw_b, -hw_b + 0.18, -0.02, 0.085, 0.0, h_gar, M["STUCCO_WHITE"], uv=1.6)
                        if bi == nb - 1:
                            ab.add_obox(c_bay, u_e, n_e, hw_b - 0.18, hw_b, -0.02, 0.085, 0.0, h_gar, M["STUCCO_WHITE"], uv=1.6)
                        ab.add_obox(c_bay, u_e, n_e, -hw_b, hw_b, -0.02, 0.085, h_gar - 0.28, h_gar, M["STUCCO_WHITE"], uv=1.8)
                        # Recessed rectangular precast wall panel + subtle dark vent slot
                        ab.add_quad(
                            p0 + u_e * (u_a + 0.24) + n_e * 0.032 + UP * 1.15,
                            p0 + u_e * (u_b - 0.24) + n_e * 0.032 + UP * 1.15,
                            p0 + u_e * (u_b - 0.24) + n_e * 0.032 + UP * (h_gar - 0.34),
                            p0 + u_e * (u_a + 0.24) + n_e * 0.032 + UP * (h_gar - 0.34),
                            [(0, 0), (1.2, 0), (1.2, 0.7), (0, 0.7)], M["PRECAST_PANEL_RECESS"],
                        )
                        ab.add_obox(c_bay, u_e, n_e, -hw_b + 0.22, hw_b - 0.22, 0.0, 0.065,
                                    h_gar - 0.36, h_gar - 0.30, M["STUCCO_WHITE"], uv=1.2)
                        ab.add_obox(c_bay, u_e, n_e, -0.18, 0.18, 0.01, 0.045, 2.22, 2.30, M["ANTHRACITE"], uv=0.5)
                elif n_e.y > 0.35 or n_e.x < -0.35:
                    nb = max(3, int(seg_l // 2.9))
                    bw = (seg_l - 0.8) / nb
                    for bi in range(nb):
                        u_a = 0.4 + bi * bw + 0.14
                        u_b = 0.4 + (bi + 1) * bw - 0.14
                        ab.add_quad(
                            p0 + u_e * u_a + n_e * 0.04 + UP * (-0.92),
                            p0 + u_e * u_b + n_e * 0.04 + UP * (-0.92),
                            p0 + u_e * u_b + n_e * 0.04 + UP * 2.15,
                            p0 + u_e * u_a + n_e * 0.04 + UP * 2.15,
                            [(0, 0), (1, 0), (1, 1), (0, 1)], M["GARAGE_DOOR"],
                        )
            coll_boxes.append({
                "id": b["id"], "kind": "garage",
                "cx": obb["cx"], "cz": obb["cz"], "length": obb["length"], "width": obb["width"],
                "yawDeg": obb["yawDeg"], "baseY": by, "height": 3.00,
            })

    obj = ab.to_object("BZ_Z7_THA_North_EastCurve", mats)
    return _export_and_verify(obj, "bz_z7_tha_north_eastcurve", anc_x, anc_z, anc_y, ag)


# ==============================================================================
# GLB 6 (5): bz_z7_tha_streetscape.glb (SACRED KEEP-OUT + 1:1 MOZARTSTR, THA #19 & NORTH LAY-BYS!)
# ==============================================================================
def build_glb_5_streetscape(data, ts, ag, coll_boxes):
    global GROUND_LEAF_LEGS
    GROUND_LEAF_LEGS = True
    _clear_scene()
    anc_x, anc_z = 830.0, 185.0
    anc_y = float(ts.hgt_at(anc_x, anc_z))
    mats, M = create_z7_materials("streetscape")
    ab = ArchBuilder()
    fgm = FSBGroundMaxY(ts)
    with open(os.path.join(BASE_DIR, "z7_deck_env.json"), "r", encoding="utf-8") as _f_de:
        _deck_env = json.load(_f_de)

    def surf_y(wx, wz):
        return float(ts.surface_y(wx, wz))

    def ceil_y(wx, wz, r_m=0.38):
        return fgm.ceil_y(wx, wz, r_m=r_m)

    def exact_ground(wx, wz):
        """Exact FSB ground triangle max at (wx,wz) (never smeared by ceil_y windows)."""
        cxg = int(math.floor(wx / ts.cell_size))
        czg = int(math.floor(wz / ts.cell_size))
        ysg = []
        for tid in ts.grid.get((cxg, czg), ()):
            yv = ts._bary_tri_y(ts.tris[tid], wx, wz)
            if yv is not None:
                ysg.append(float(yv))
        hg = float(ts.hgt_at(wx, wz))
        return max(max(ysg), hg) if ysg else hg

    def _lipschitz_raise(yv, xs_a, slope, passes=12):
        """Enforce |dy| <= slope*dx everywhere while staying >= yv (raises lower side of steep edges)."""
        n_a = len(yv)
        for _ps in range(passes):
            changed = False
            for ii in range(1, n_a):
                d = slope * max(1e-4, xs_a[ii] - xs_a[ii - 1])
                if yv[ii] > yv[ii - 1] + d:
                    yv[ii - 1] = yv[ii] - d; changed = True
                elif yv[ii - 1] > yv[ii] + d:
                    yv[ii] = yv[ii - 1] - d; changed = True
            for ii in range(n_a - 2, -1, -1):
                d = slope * max(1e-4, xs_a[ii + 1] - xs_a[ii])
                if yv[ii] > yv[ii + 1] + d:
                    yv[ii + 1] = yv[ii] - d; changed = True
                elif yv[ii + 1] > yv[ii] + d:
                    yv[ii] = yv[ii + 1] - d; changed = True
            if not changed:
                break
        return yv

    def smooth_majorant(xs_a, y_lb, slope=0.010, sigma=2.0, iters=120):
        """Majorized smooth lower-envelope: y >= y_lb everywhere with <=slope grade (both ways)."""
        n_a = len(y_lb)
        if n_a < 3:
            return np.asarray(y_lb, dtype=np.float64).copy()
        y_lb = np.asarray(y_lb, dtype=np.float64)
        yv = y_lb.copy()
        yv = _lipschitz_raise(yv, xs_a, slope)
        for _it in range(iters):
            k2 = np.arange(-5, 6)
            w2 = np.exp(-0.5 * (k2 / 1.2) ** 2)
            w2 /= w2.sum()
            yv = np.convolve(np.pad(yv, (5, 5), mode="edge"), w2, mode="valid")
            yv = np.maximum(yv, y_lb)
            yv = _lipschitz_raise(yv, xs_a, slope)
        return yv

    def local_z_fn(lx, ly):
        return exact_ground(anc_x + lx, anc_z - ly) + 0.018 - anc_y

    def _push_pt_off_asph(px, pz, nx_out, nz_out):
        xc, zc = px, pz
        st = 0
        while ag.hit_exact(xc, zc, eps=0.018) and st < 48:
            xc += nx_out * 0.010
            zc += nz_out * 0.010
            st += 1
        return xc, zc

    def safe_ground_quad_explicit(pts_xzy, mat_idx, uv_scale=1.8, pad_m=0.005, check_keepout=True):
        pts_xz = [(p[0], p[1]) for p in pts_xzy]
        if check_keepout and quad_in_sacred_keepout(pts_xz):
            return False
        if ag.quad_hits(pts_xz, pad_m=pad_m):
            return False
        pts3 = [w2l(px, pz, py, anc_x, anc_z, anc_y) for (px, pz, py) in pts_xzy]
        e1 = pts3[1] - pts3[0]
        e2 = pts3[2] - pts3[0]
        if e1.cross(e2).z < 0.0:
            pts3 = [pts3[0], pts3[3], pts3[2], pts3[1]]
        L1 = max(1e-3, (pts3[1] - pts3[0]).length)
        L2 = max(1e-3, (pts3[2] - pts3[1]).length)
        ab.add_quad(pts3[0], pts3[1], pts3[2], pts3[3],
                    [(0, 0), (L1 / uv_scale, 0), (L1 / uv_scale, L2 / uv_scale), (0, L2 / uv_scale)], mat_idx)
        return True

    def safe_ground_strip(pts_xz, mat_idx, z_lift=0.022, uv_scale=1.6, pad_m=0.04, check_keepout=True):
        if check_keepout and quad_in_sacred_keepout(pts_xz):
            return False
        if ag.quad_hits(pts_xz, pad_m=pad_m):
            return False
        pts_xzy = [(px, pz, exact_ground(px, pz) + z_lift) for (px, pz) in pts_xz]
        return safe_ground_quad_explicit(pts_xzy, mat_idx, uv_scale=uv_scale, pad_m=pad_m, check_keepout=False)

    def fill_non_asphalt_patch(x0, z0, x1, z1, mat_idx, step=1.35, z_lift=0.022, uv_scale=2.2, pad_m=0.04, exclude_fn=None):
        """
        Crown-aware 2-tier adaptive tiler: subdivides near .fsb road embankments so modeled ground
        never dips underneath convex .fsb m==7/9/10 triangles while keeping open lawns ultra-lean.
        """
        coarse = max(2.8, step * 2.4)
        nx_c = max(1, int(math.ceil((x1 - x0) / coarse)))
        nz_c = max(1, int(math.ceil((z1 - z0) / coarse)))
        dxc = (x1 - x0) / nx_c
        dzc = (z1 - z0) / nz_c
        for ix in range(nx_c):
            xa, xb = x0 + ix * dxc, x0 + (ix + 1) * dxc
            for iz in range(nz_c):
                za, zb = z0 + iz * dzc, z0 + (iz + 1) * dzc
                q_big = [(xa, za), (xb, za), (xb, zb), (xa, zb)]
                has_excl = exclude_fn is not None and any(exclude_fn(px, pz) for (px, pz) in q_big + [(0.5 * (xa + xb), 0.5 * (za + zb))])
                if not has_excl and not quad_in_sacred_keepout(q_big) and not ag.quad_hits(q_big, pad_m=max(1.35, pad_m)):
                    safe_ground_strip(q_big, mat_idx, z_lift=z_lift, uv_scale=uv_scale, pad_m=pad_m, check_keepout=False)
                else:
                    sub_n = 3
                    dxs, dzs = (xb - xa) / sub_n, (zb - za) / sub_n
                    for sx_i in range(sub_n):
                        sxa, sxb = xa + sx_i * dxs, xa + (sx_i + 1) * dxs
                        for sz_i in range(sub_n):
                            sza, szb = za + sz_i * dzs, za + (sz_i + 1) * dzs
                            if exclude_fn is not None and exclude_fn(0.5 * (sxa + sxb), 0.5 * (sza + szb)):
                                continue
                            safe_ground_strip([(sxa, sza), (sxb, sza), (sxb, szb), (sxa, szb)],
                                              mat_idx, z_lift=z_lift, uv_scale=uv_scale, pad_m=pad_m)

    def add_curb_segment_exact(ax, az, bx, bz, y_top_a, y_top_b, nx_out, nz_out, width=0.11, depth_skirt=0.60):
        """
        Road-level 31cm dark asphalt apron (strictly inside .fsb's flat m==3 sett band!)
        + single narrow 11cm weathered dark-granite Bordstein curb at d=0.31..0.42m encasing 100% of .fsb's m==8 step!
        """
        seg_tot = math.hypot(bx - ax, bz - az)
        n_sub = 1 if seg_tot <= 2.35 else max(1, int(round(seg_tot / 1.5)))
        any_ok = False
        gut_w = 0.305
        for ks in range(n_sub):
            t0, t1 = ks / n_sub, (ks + 1) / n_sub
            sax = ax + (bx - ax) * t0
            saz = az + (bz - az) * t0
            sbx = ax + (bx - ax) * t1
            sbz = az + (bz - az) * t1
            ya = y_top_a + (y_top_b - y_top_a) * t0
            yb = y_top_a + (y_top_b - y_top_a) * t1
            if in_sacred_keepout(0.5 * (sax + sbx), 0.5 * (saz + sbz)):
                continue
            f_ax, f_az = _push_pt_off_asph(sax + nx_out * 0.018, saz + nz_out * 0.018, nx_out, nz_out)
            f_bx, f_bz = _push_pt_off_asph(sbx + nx_out * 0.018, sbz + nz_out * 0.018, nx_out, nz_out)
            q_gut = None
            q_curb = None
            for extra_n in range(22):
                sh = extra_n * 0.012
                cand_g = [
                    (f_ax + nx_out * sh, f_az + nz_out * sh),
                    (f_bx + nx_out * sh, f_bz + nz_out * sh),
                    (f_bx + nx_out * (sh + gut_w + 0.005), f_bz + nz_out * (sh + gut_w + 0.005)),
                    (f_ax + nx_out * (sh + gut_w + 0.005), f_az + nz_out * (sh + gut_w + 0.005)),
                ]
                cand_c = [
                    (f_ax + nx_out * (sh + gut_w), f_az + nz_out * (sh + gut_w)),
                    (f_bx + nx_out * (sh + gut_w), f_bz + nz_out * (sh + gut_w)),
                    (f_bx + nx_out * (sh + gut_w + width), f_bz + nz_out * (sh + gut_w + width)),
                    (f_ax + nx_out * (sh + gut_w + width), f_az + nz_out * (sh + gut_w + width)),
                ]
                if quad_in_sacred_keepout(cand_g) or quad_in_sacred_keepout(cand_c):
                    break
                if not ag.quad_hits_exact(cand_g, eps=0.018) and not ag.quad_hits_exact(cand_c, eps=0.018):
                    q_gut = cand_g
                    q_curb = cand_c
                    break
            if q_curb is None:
                continue
            (g0x, g0z), (g1x, g1z), (g2x, g2z), (g3x, g3z) = q_gut
            y_ga = ya - 0.103
            y_gb = yb - 0.103
            emit_welded_gutter_apron(
                g0x, g0z, g1x, g1z, g2x, g2z, g3x, g3z,
                y_ga, y_gb, y_ga + 0.003, y_gb + 0.003, nx_out, nz_out,
            )
            (c0x, c0z), (c1x, c1z), (c2x, c2z), (c3x, c3z) = q_curb
            emit_welded_curb_stone(c0x, c0z, c1x, c1z, c2x, c2z, c3x, c3z, ya, yb, nx_out, nz_out, width=width, depth_skirt=depth_skirt)
            any_ok = True
        return any_ok

    def emit_welded_gutter_apron(g0x, g0z, g1x, g1z, g2x, g2z, g3x, g3z, ya0, yb0, ya1, yb1, nx_out, nz_out, mat_use=None):
        """
        Emits a flush road-matched asphalt gutter apron (vertex-exact safety check eps=0.005m -> road_hits == 0!)
        so .fsb's flat m==3 sett band merges seamlessly into the road asphalt!
        """
        q_g = [(g0x, g0z), (g1x, g1z), (g2x, g2z), (g3x, g3z)]
        if quad_in_sacred_keepout(q_g) or any(ag.hit_exact(px, pz, eps=0.005) for (px, pz) in q_g):
            return False
        m_g = M["ASPH_GUTTER"] if mat_use is None else mat_use
        seg_l = max(0.05, math.hypot(g1x - g0x, g1z - g0z))
        gw = max(0.05, math.hypot(g3x - g0x, g3z - g0z))
        fa_t = w2l(g0x, g0z, ya0, anc_x, anc_z, anc_y)
        fb_t = w2l(g1x, g1z, yb0, anc_x, anc_z, anc_y)
        bb_t = w2l(g2x, g2z, yb1, anc_x, anc_z, anc_y)
        ba_t = w2l(g3x, g3z, ya1, anc_x, anc_z, anc_y)
        fa_b = fa_t - UP * 0.55
        fb_b = fb_t - UP * 0.55
        uvs_top = [(0, 0), (1, 0), (1, 1), (0, 1)] if mat_use == M["GULLY_GRATE"] else [
            (0, 0), (seg_l / 1.5, 0), (seg_l / 1.5, gw / 1.5), (0, gw / 1.5)
        ]
        if (fb_t - fa_t).cross(bb_t - fa_t).dot(UP) >= 0.0:
            ab.add_quad(fa_t, fb_t, bb_t, ba_t, uvs_top, m_g)
        else:
            ab.add_quad(fa_t, ba_t, bb_t, fb_t, uvs_top, m_g)
        road_face_bl = Vector((-nx_out, nz_out, 0.0))
        if (fb_b - fa_b).cross(fb_t - fa_b).dot(road_face_bl) >= 0.0:
            ab.add_quad(fa_b, fb_b, fb_t, fa_t, [(0, 0), (seg_l / 1.5, 0), (seg_l / 1.5, 0.11), (0, 0.11)], M["ASPH_GUTTER"])
        else:
            ab.add_quad(fa_b, fa_t, fb_t, fb_b, [(0, 0), (0, 0.11), (seg_l / 1.5, 0.11), (seg_l / 1.5, 0)], M["ASPH_GUTTER"])
        return True

    def emit_welded_curb_stone(c0x, c0z, c1x, c1z, c2x, c2z, c3x, c3z, ya, yb, nx_out, nz_out, width=0.11, depth_skirt=0.60, mat_curb=None):
        q_curb = [(c0x, c0z), (c1x, c1z), (c2x, c2z), (c3x, c3z)]
        if quad_in_sacred_keepout(q_curb) or any(ag.hit_exact(px, pz, eps=0.005) for (px, pz) in q_curb):
            return False
        m_cb = M["CURB"] if mat_curb is None else mat_curb
        seg_l = max(0.05, math.hypot(c1x - c0x, c1z - c0z))
        fa_t = w2l(c0x, c0z, ya, anc_x, anc_z, anc_y)
        fb_t = w2l(c1x, c1z, yb, anc_x, anc_z, anc_y)
        bb_t = w2l(c2x, c2z, yb, anc_x, anc_z, anc_y)
        ba_t = w2l(c3x, c3z, ya, anc_x, anc_z, anc_y)
        fa_b = fa_t - UP * depth_skirt
        fb_b = fb_t - UP * depth_skirt
        ba_b = ba_t - UP * depth_skirt
        bb_b = bb_t - UP * depth_skirt

        def _q_up_or_out(p0, p1, p2, p3, want_v, uvs):
            if (p1 - p0).cross(p2 - p0).dot(want_v) < 0.0:
                p0, p1, p2, p3 = p0, p3, p2, p1
            ab.add_quad(p0, p1, p2, p3, uvs, m_cb)

        # Map v=0.0..0.48 onto front granite face (damp gutter base at bottom) and v=0.48..1.0 onto top granite face!
        road_face_bl = Vector((-nx_out, nz_out, 0.0))
        u_rep = seg_l / 1.0
        _q_up_or_out(fa_t, fb_t, bb_t, ba_t, UP, [(0, 0.48), (u_rep, 0.48), (u_rep, 0.98), (0, 0.98)])
        _q_up_or_out(fa_b, fb_b, fb_t, fa_t, road_face_bl, [(0, 0.02), (u_rep, 0.02), (u_rep, 0.48), (0, 0.48)])
        _q_up_or_out(ba_b, bb_b, bb_t, ba_t, -road_face_bl, [(0, 0.02), (u_rep, 0.02), (u_rep, 0.48), (0, 0.48)])
        return True

    def solve_welded_curb_offsets(xs_arr, zs_arr, nrm_arr, span_w=0.26, init_off=0.006, active_fn=None):
        """
        Solves exact per-vertex first-free gutter start offsets (5mm vertex safety margin outside z7_asph_grid.npy,
        zero midpoint/hull inflation!) so road-matched ASPH_GUTTER hugs the asphalt boundary tightly with road_hits == 0!
        """
        n_st = len(xs_arr)
        offs = [float(init_off)] * n_st
        for k in range(n_st):
            if active_fn is not None and not active_fn(k):
                continue
            nxk, nzk = nrm_arr[k]
            st_p = 0
            while st_p < 55 and any(
                ag.hit_exact(xs_arr[k] + nxk * (offs[k] + dc), zs_arr[k] + nzk * (offs[k] + dc), eps=0.009)
                for dc in (0.0, 0.016, 0.070, 0.128, span_w)
            ):
                offs[k] += 0.008
                st_p += 1
        return offs

    def safe_segmented_curb_run(x0, z0, x1, z1, width=0.15, height=0.105, pad_m=0.02, abs_top_y=None, mat_curb=None):
        seg_l = math.hypot(x1 - x0, z1 - z0)
        if seg_l < 0.25:
            return
        steps = max(1, int(round(seg_l / 0.95)))
        for k in range(steps):
            t0, t1 = k / steps, (k + 1) / steps
            ax, az = x0 + (x1 - x0) * t0, z0 + (z1 - z0) * t0
            bx, bz = x0 + (x1 - x0) * t1, z0 + (z1 - z0) * t1
            mx, mz = 0.5 * (ax + bx), 0.5 * (az + bz)
            if in_sacred_keepout(mx, mz):
                continue
            dx, dz = bx - ax, bz - az
            dl = math.hypot(dx, dz)
            if dl < 0.12:
                continue
            ux, uz = dx / dl, dz / dl
            nx, nz = -uz, ux
            hw = 0.5 * width
            chosen = None
            for nudge in (0.0, 0.05, -0.05, 0.10, -0.10, 0.16, -0.16, 0.22, -0.22):
                ox, oz = nx * nudge, nz * nudge
                if in_sacred_keepout(mx + ox, mz + oz):
                    continue
                quad = [
                    (ax + ox - nx * hw, az + oz - nz * hw), (bx + ox - nx * hw, bz + oz - nz * hw),
                    (bx + ox + nx * hw, bz + oz + nz * hw), (ax + ox + nx * hw, az + oz + nz * hw),
                ]
                if not ag.quad_hits(quad, pad_m=pad_m):
                    chosen = (mx + ox, mz + oz)
                    break
            if chosen is None:
                continue
            cmx, cmz = chosen
            by = ceil_y(cmx, cmz, r_m=0.35)
            if abs_top_y is not None:
                # Keep curbs grounded in majorized terrain: sink skirt deep below sidewalk and cap top flush
                by = min(by, abs_top_y - 0.05)
                by = max(by, exact_ground(cmx, cmz) - 0.02)
                if abs_top_y - by > 0.45:
                    by = abs_top_y - 0.45
            top_rel = (abs_top_y - by) if abs_top_y is not None else height
            top_rel = max(0.04, top_rel)
            c = w2l(cmx, cmz, by, anc_x, anc_z, anc_y)
            u_v = Vector((ux, -uz, 0.0)).normalized()
            n_v = u_v.cross(UP).normalized()
            hl_stone = 0.5 * dl - 0.010
            ab.add_obox(c, u_v, n_v, -hl_stone, hl_stone, -hw, hw, -0.62, top_rel, (M["CURB"] if mat_curb is None else mat_curb), uv=1.1)

    def safe_organic_hedge_run(x0, z0, x1, z1, width=0.88, height=1.12, seed=100, pad_m=0.14, custom_z_fn=None, leaf_card_size=0.60):
        # Inputs x0,z0,x1,z1 are WORLD coordinates. z_fn passed to builders MUST be LOCAL (lx,ly)->z_rel.
        if custom_z_fn is not None:
            z_fn_use = custom_z_fn
        else:
            def z_fn_use(lx, ly):
                return exact_ground(anc_x + lx, anc_z - ly) + 0.022 - anc_y
        seg_l = math.hypot(x1 - x0, z1 - z0)
        if seg_l < 0.65:
            return
        n_chunks = max(1, int(math.ceil(seg_l / 4.8)))
        for k in range(n_chunks):
            t0, t1 = k / n_chunks, (k + 1) / n_chunks
            ax, az = x0 + (x1 - x0) * t0, z0 + (z1 - z0) * t0
            bx, bz = x0 + (x1 - x0) * t1, z0 + (z1 - z0) * t1
            mx, mz = 0.5 * (ax + bx), 0.5 * (az + bz)
            if in_sacred_keepout(mx, mz):
                continue
            dx, dz = bx - ax, bz - az
            dl = math.hypot(dx, dz)
            ux, uz = dx / dl, dz / dl
            nx, nz = -uz, ux
            hw = 0.5 * width + 0.10
            q = [(ax - nx * hw, az - nz * hw), (bx - nx * hw, bz - nz * hw),
                 (bx + nx * hw, bz + nz * hw), (ax + nx * hw, az + nz * hw)]
            if ag.quad_hits(q, pad_m=pad_m):
                continue
            p0 = w2l(ax, az, 0.0, anc_x, anc_z, anc_y)
            p1 = w2l(bx, bz, 0.0, anc_x, anc_z, anc_y)
            add_organic_trimmed_hedge_full(
                ab, (p0.x, p0.y), (p1.x, p1.y), z_fn_use,
                width=width, height=height, core_mat_idx=M["HEDGE_CORE"], leaf_mat_idx=M["HEDGE_LEAF"],
                seed=seed + k * 17, leaf_card_size=leaf_card_size,
            )

    def add_flush_tree_pit(tx, tz, y_surf, yaw_deg=0.0, outer_size=1.18, border_w=0.13):
        """
        Realistic flush German square Baumscheibe tree pit inset into a continuous paved sidewalk:
          - 0.13m cobble/granite sett frame ring + 0.92 x 0.92 m dark soil/mulch interior (0 grass trench!).
        """
        if in_sacred_keepout(tx, tz) or ag.hit(tx, tz, pad_m=outer_size * 0.55):
            return False
        rad = math.radians(yaw_deg)
        ux, uz = math.cos(rad), math.sin(rad)
        nx, nz = -uz, ux
        ho = 0.5 * outer_size
        hi = ho - border_w

        def wp(u_s, n_s, y_v):
            return (tx + u_s * ux + n_s * nx, tz + u_s * uz + n_s * nz, y_v)

        yb = y_surf + 0.012
        ys = y_surf + 0.009
        # Inner dark soil pit as grounded thin slab with buried side skirts
        def _emit_grounded_quad(corners_u_n, y_top, mat_i, uv_s, skirt=0.42):
            top3 = [wp(cu_i, cn_i, y_top) for (cu_i, cn_i) in corners_u_n]
            if not safe_ground_quad_explicit(top3, mat_i, uv_scale=uv_s, pad_m=0.01):
                return
            for ci_q in range(4):
                cu0, cn0 = corners_u_n[ci_q]
                cu1, cn1 = corners_u_n[(ci_q + 1) % 4]
                q_side = [
                    wp(cu0, cn0, y_top), wp(cu1, cn1, y_top),
                    wp(cu1, cn1, y_top - skirt), wp(cu0, cn0, y_top - skirt),
                ]
                q_sxz = [(p[0], p[1]) for p in q_side]
                if quad_in_sacred_keepout(q_sxz) or ag.hit_exact(0.5 * (q_sxz[0][0] + q_sxz[2][0]), 0.5 * (q_sxz[0][1] + q_sxz[2][1]), eps=0.008):
                    continue
                p_l = [w2l(px, pz, py, anc_x, anc_z, anc_y) for (px, pz, py) in q_side]
                ab.add_quad(p_l[0], p_l[1], p_l[2], p_l[3], [(0, 0), (1, 0), (1, 0.5), (0, 0.5)], mat_i)
        _emit_grounded_quad([(-hi, -hi), (hi, -hi), (hi, hi), (-hi, hi)], ys, M["MULCH"], 0.9)
        for u_a, u_b, n_a, n_b in [
            (-ho, ho, -ho, -hi),
            (-ho, ho, hi, ho),
            (-ho, -hi, -hi, hi),
            (hi, ho, -hi, hi),
        ]:
            _emit_grounded_quad([(u_a, n_a), (u_b, n_a), (u_b, n_b), (u_a, n_b)], yb, M["COBBLE_GUTTER"], 0.55)
        return True

    def add_parking_apron_with_stalls(x0, z0, x1, z1, mat_surf, stall_pitch=2.55,
                                      stalls_along_x=True, stripe_z_len=4.6, add_wheel_stops=True):
        fill_non_asphalt_patch(x0, z0, x1, z1, mat_surf, step=1.45, z_lift=0.022, uv_scale=2.4, pad_m=0.05)
        if stalls_along_x and stripe_z_len > 0.2:
            sx = x0 + 0.35
            while sx <= x1 - 0.35:
                q = [(sx - 0.055, z0 + 0.15), (sx + 0.055, z0 + 0.15),
                     (sx + 0.055, min(z1 - 0.15, z0 + stripe_z_len)), (sx - 0.055, min(z1 - 0.15, z0 + stripe_z_len))]
                yq = [exact_ground(qx, qz) + 0.016 for (qx, qz) in q]
                if safe_ground_quad_explicit([(qx, qz, yq[qi]) for qi, (qx, qz) in enumerate(q)],
                                             M["STRIPE_WHITE"], uv_scale=1.0, pad_m=0.14):
                    # buried side skirts so stripes are never floating connected components
                    for qi in range(4):
                        qj = (qi + 1) % 4
                        p_a = w2l(q[qi][0], q[qi][1], yq[qi], anc_x, anc_z, anc_y)
                        p_b = w2l(q[qj][0], q[qj][1], yq[qj], anc_x, anc_z, anc_y)
                        ab.add_quad(p_a, p_b, p_b - UP * 0.28, p_a - UP * 0.28,
                                    [(0, 0), (1, 0), (1, 0.5), (0, 0.5)], M["STRIPE_WHITE"])
                # Wheel stops removed (no levitating concrete stops)
                sx += stall_pitch

    # ------------------------------------------------------------------
    # 0. HUNT11 / HUNT12: clean replacement asphalt deck + dry-set granite medians over groundMask holes
    # ------------------------------------------------------------------
    def _emit_quad_w(pts3, mat_idx, uv_scale=1.0, want_n=None):
        pl = [w2l(px, pz, py, anc_x, anc_z, anc_y) for (px, pz, py) in pts3]
        e1 = pl[1] - pl[0]
        e2 = pl[2] - pl[0]
        n_l = e1.cross(e2)
        if want_n is not None and n_l.dot(want_n) < 0.0:
            pl = [pl[0], pl[3], pl[2], pl[1]]
        L1 = max(1e-3, (pl[1] - pl[0]).length) / uv_scale
        L2 = max(1e-3, (pl[3] - pl[0]).length) / uv_scale
        ab.add_quad(pl[0], pl[1], pl[2], pl[3], [(0, 0), (L1, 0), (L1, L2), (0, L2)], mat_idx)

    def _poly3(side_k, x, z):
        d_ = _deck_env[side_k]
        c_ = d_.get("road_coeff3", d_["road_coeff"])
        deg_ = int(d_.get("deg3", d_.get("deg", 2)))
        dx_ = x - float(d_["cx"])
        dz_ = z - float(d_["cz"])
        val_ = c_[0]
        idx_ = 1
        for tot_ in range(1, deg_ + 1):
            for i_ in range(tot_ + 1):
                val_ += c_[idx_] * (dx_ ** i_) * (dz_ ** (tot_ - i_))
                idx_ += 1
        return float(val_)

    # 0A. Smooth asphalt replacement decks (AsphaltDE) matching live .fsb road edges to <1cm
    for _side_k in ("east", "west"):
        for _st in _deck_env.get(_side_k + "_deck", []):
            xs_ = _st["x"]
            z0s_ = _st["z0"]
            z1s_ = _st["z1"]
            y0s_ = _st.get("y0")
            y1s_ = _st.get("y1")
            if y0s_ is None or y1s_ is None:
                y0s_ = [round(_poly3(_side_k, xs_[k], z0s_[k]) + 0.006, 4) for k in range(len(xs_))]
                y1s_ = [round(_poly3(_side_k, xs_[k], z1s_[k]) + 0.006, 4) for k in range(len(xs_))]
            # Flushness guard: never let a replacement AsphaltDE vertex rise > +2.3 cm above live FSB
            # ground (bare fill cells outside road triangles/hgt can otherwise bump +3..16 cm).
            y0s_ = [min(float(y0s_[k]), exact_ground(float(xs_[k]), float(z0s_[k])) + 0.023) for k in range(len(xs_))]
            y1s_ = [min(float(y1s_[k]), exact_ground(float(xs_[k]), float(z1s_[k])) + 0.023) for k in range(len(xs_))]
            def _sac_low(x_, z_, y_):
                if x_ <= 910.30 and 169.65 <= z_ <= 172.25:
                    return y_ - 0.022
                return y_
            for k_i in range(len(xs_) - 1):
                xa_, xb_ = xs_[k_i], xs_[k_i + 1]
                if xb_ - xa_ > 1.0 or xb_ < xa_:
                    continue
                ya0_ = _sac_low(xa_, z0s_[k_i], y0s_[k_i])
                yb0_ = _sac_low(xb_, z0s_[k_i + 1], y0s_[k_i + 1])
                yb1_ = _sac_low(xb_, z1s_[k_i + 1], y1s_[k_i + 1])
                ya1_ = _sac_low(xa_, z1s_[k_i], y1s_[k_i])
                q_pts = [
                    (xa_, z0s_[k_i], ya0_),
                    (xb_, z0s_[k_i + 1], yb0_),
                    (xb_, z1s_[k_i + 1], yb1_),
                    (xa_, z1s_[k_i], ya1_),
                ]
                _emit_quad_w(q_pts, M["ASPH_DECK"], uv_scale=4.8, want_n=UP)
                # Grounded -0.08m side skirts on east_deck so zero yellow/green hairline gaps show at transitions
                if _side_k == "east":
                    _emit_quad_w([(xa_, z0s_[k_i], ya0_), (xb_, z0s_[k_i + 1], yb0_),
                                  (xb_, z0s_[k_i + 1], yb0_ - 0.08), (xa_, z0s_[k_i], ya0_ - 0.08)],
                                 M["ASPH_DECK"], uv_scale=4.8)
                    _emit_quad_w([(xb_, z1s_[k_i + 1], yb1_), (xa_, z1s_[k_i], ya1_),
                                  (xa_, z1s_[k_i], ya1_ - 0.08), (xb_, z1s_[k_i + 1], yb1_ - 0.08)],
                                 M["ASPH_DECK"], uv_scale=4.8)

    # HUNT11-01: force west median entirely to single clean neutral cool-grey BordsteinGranitDE + smooth level turf
    # HUNT11-02: ensure all west median vertices clear of grid and smoothly chamfered
    _cw_med = 0.12
    for _mname, _side_k in (("east_med", "east"), ("west_med", "west")):
        _mm = _deck_env.get(_mname)
        if not _mm:
            continue
        xs_m = list(_mm["x"])
        zc_m = list(_mm["zc"])
        hw_m = list(_mm["hw"])
        n_m = len(xs_m)
        for k_i in range(n_m):
            for _it in range(60):
                if hw_m[k_i] <= 0.21:
                    break
                zN_ = zc_m[k_i] - hw_m[k_i]
                zS_ = zc_m[k_i] + hw_m[k_i]
                if not (ag.hit_exact(xs_m[k_i], zN_, eps=0.006) or ag.hit_exact(xs_m[k_i], zS_, eps=0.006)):
                    break
                hw_m[k_i] -= 0.008
        yt_raw = np.array([_poly3(_side_k, xs_m[k_i], zc_m[k_i]) + 0.006 + 0.118 for k_i in range(n_m)], dtype=np.float64)
        for _ in range(2):
            yt_s = yt_raw.copy()
            for k_i in range(1, n_m - 1):
                yt_s[k_i] = 0.25 * yt_raw[k_i - 1] + 0.5 * yt_raw[k_i] + 0.25 * yt_raw[k_i + 1]
            yt_raw = yt_s
        for _ps in range(8):
            for k_i in range(1, n_m):
                dmax = 0.030 * max(1e-4, xs_m[k_i] - xs_m[k_i - 1])
                if yt_raw[k_i] > yt_raw[k_i - 1] + dmax:
                    yt_raw[k_i] = yt_raw[k_i - 1] + dmax
                elif yt_raw[k_i - 1] > yt_raw[k_i] + dmax:
                    yt_raw[k_i - 1] = yt_raw[k_i] + dmax
        yt_m = yt_raw
        for k_i in range(n_m - 1):
            xa_, xb_ = xs_m[k_i], xs_m[k_i + 1]
            za_, zb_ = zc_m[k_i], zc_m[k_i + 1]
            ha_, hb_ = hw_m[k_i], hw_m[k_i + 1]
            ya_, yb_ = float(yt_m[k_i]), float(yt_m[k_i + 1])
            cw_ = _cw_med
            g_p = [
                (xa_, za_ - ha_ + cw_, ya_ - 0.010),
                (xb_, zb_ - hb_ + cw_, yb_ - 0.010),
                (xb_, zb_ + hb_ - cw_, yb_ - 0.010),
                (xa_, za_ + ha_ - cw_, ya_ - 0.010),
            ]
            _emit_quad_w(g_p, M["GRASS"], uv_scale=1.6, want_n=UP)
            for _sgn in (-1.0, 1.0):
                z_out_a = za_ + _sgn * ha_
                z_out_b = zb_ + _sgn * hb_
                z_in_a = za_ + _sgn * (ha_ - cw_)
                z_in_b = zb_ + _sgn * (hb_ - cw_)
                z_ch_a = z_out_a - _sgn * 0.032
                z_ch_b = z_out_b - _sgn * 0.032
                want_n_out = Vector((0.0, 1.0, 0.0)) if _sgn < 0.0 else Vector((0.0, -1.0, 0.0))
                _emit_quad_w([
                    (xa_, z_out_a, ya_ - 0.125),
                    (xb_, z_out_b, yb_ - 0.125),
                    (xb_, z_out_b, yb_ - 0.020),
                    (xa_, z_out_a, ya_ - 0.020),
                ], M["BORDSTEIN"], uv_scale=0.55, want_n=want_n_out)
                _emit_quad_w([
                    (xa_, z_out_a, ya_ - 0.020),
                    (xb_, z_out_b, yb_ - 0.020),
                    (xb_, z_ch_b, yb_),
                    (xa_, z_ch_a, ya_),
                ], M["BORDSTEIN"], uv_scale=0.55, want_n=UP)
                _emit_quad_w([
                    (xa_, z_ch_a, ya_),
                    (xb_, z_ch_b, yb_),
                    (xb_, z_in_b, yb_),
                    (xa_, z_in_a, ya_),
                ], M["BORDSTEIN"], uv_scale=0.55, want_n=UP)
                want_n_in = Vector((0.0, -1.0, 0.0)) if _sgn < 0.0 else Vector((0.0, 1.0, 0.0))
                _emit_quad_w([
                    (xa_, z_in_a, ya_ - 0.016),
                    (xb_, z_in_b, yb_ - 0.016),
                    (xb_, z_in_b, yb_),
                    (xa_, z_in_a, ya_),
                ], M["BORDSTEIN"], uv_scale=0.55, want_n=want_n_in)
        for _end_i, _nx in ((0, -1.0), (n_m - 1, 1.0)):
            xe_, ze_, he_, ye_ = xs_m[_end_i], zc_m[_end_i], hw_m[_end_i], float(yt_m[_end_i])
            _emit_quad_w([
                (xe_, ze_ - he_, ye_ - 0.010),
                (xe_, ze_ + he_, ye_ - 0.010),
                (xe_, ze_ + he_, ye_),
                (xe_, ze_ - he_, ye_),
            ], M["BORDSTEIN"], uv_scale=0.55, want_n=Vector((_nx, 0.0, 0.0)))

    # ------------------------------------------------------------------
    # 1. ANALYTICAL .FSB GM_ASPHALT BOUNDARY PROFILE + CROWN-CLEARING ELEVATION ENVELOPES
    # ------------------------------------------------------------------
    raw_prof = [dict(p) for p in data["tha_profile"]]
    for k in range(1, len(raw_prof) - 1):
        if 898.0 <= raw_prof[k]["x"] <= 914.0 and raw_prof[k]["zs"] < 174.5:
            raw_prof[k]["zs"] = 0.5 * (max(176.8, raw_prof[k - 1]["zs"]) + max(176.8, raw_prof[k + 1]["zs"]))

    # Insert exact station cuts at the 3 north splayed tree-island noses & storm-drain gully stations!
    island_cut_xs = (644.0, 646.2, 672.9, 674.9, 677.6, 678.2, 688.6, 690.8, 916.2, 916.8)
    prof = list(raw_prof)
    existing_xs = {round(float(p["x"]), 2) for p in prof}
    for x_cut in island_cut_xs:
        if round(x_cut, 2) in existing_xs:
            continue
        for k in range(len(raw_prof) - 1):
            xa, xb = float(raw_prof[k]["x"]), float(raw_prof[k + 1]["x"])
            if xa < x_cut < xb:
                t_c = (x_cut - xa) / (xb - xa)
                prof.append({
                    "x": x_cut,
                    "zn": raw_prof[k]["zn"] + t_c * (raw_prof[k + 1]["zn"] - raw_prof[k]["zn"]),
                    "zs": raw_prof[k]["zs"] + t_c * (raw_prof[k + 1]["zs"] - raw_prof[k]["zs"]),
                    "w": raw_prof[k]["w"],
                    "split": bool(raw_prof[k].get("split") and raw_prof[k + 1].get("split")),
                    "gap": (
                        [
                            raw_prof[k]["gap"][0] + t_c * (raw_prof[k + 1]["gap"][0] - raw_prof[k]["gap"][0]),
                            raw_prof[k]["gap"][1] + t_c * (raw_prof[k + 1]["gap"][1] - raw_prof[k]["gap"][1]),
                        ]
                        if (raw_prof[k].get("gap") and raw_prof[k + 1].get("gap"))
                        else None
                    ),
                })
                break
    # Densify station spacing to ~2.05m across the corridor so per-vertex gutter offsets hug the 0.25m raster tightly while staying ultra-lean!
    base_prof = sorted(prof, key=lambda item: float(item["x"]))
    prof = []
    for k in range(len(base_prof) - 1):
        pa, pb = base_prof[k], base_prof[k + 1]
        xa, xb = float(pa["x"]), float(pb["x"])
        prof.append(pa)
        if 0.90 < (xb - xa) <= 4.6:
            nsub = int(math.ceil((xb - xa) / 0.85))
            for js in range(1, nsub):
                tc = js / nsub
                prof.append({
                    "x": xa + tc * (xb - xa),
                    "zn": pa["zn"] + tc * (pb["zn"] - pa["zn"]),
                    "zs": pa["zs"] + tc * (pb["zs"] - pa["zs"]),
                    "w": pa["w"],
                    "split": bool(pa.get("split") and pb.get("split")),
                    "gap": (
                        [
                            pa["gap"][0] + tc * (pb["gap"][0] - pa["gap"][0]),
                            pa["gap"][1] + tc * (pb["gap"][1] - pa["gap"][1]),
                        ]
                        if (pa.get("gap") and pb.get("gap"))
                        else None
                    ),
                })
    prof.append(base_prof[-1])
    prof.sort(key=lambda item: float(item["x"]))

    for p in prof:
        xq_p = float(p["x"])
        p["zs_exact"] = ag.exact_south_asph_z(xq_p, p["zs"] - 3.0, p["zs"] + 3.5, p["zs"]) + 0.006
        if 906.5 <= xq_p <= 913.0:
            t_f = (913.0 - xq_p) / 6.5
            p["zs_exact"] = max(p["zs_exact"], 177.15 + 0.90 * t_f)
        p["zn_exact"] = ag.exact_north_asph_z(xq_p, p["zn"] - 7.5, p["zn"] + 3.0, p["zn"]) - 0.006
        if p.get("split") and p.get("gap"):
            g0_e, g1_e = ag.exact_gap_edges_z(xq_p, p["gap"][0], p["gap"][1])
            p["gap_exact"] = (g0_e, g1_e)
        else:
            p["gap_exact"] = None

    for _pass_f in range(3):
        new_zs = [p["zs_exact"] for p in prof]
        new_zn = [p["zn_exact"] for p in prof]
        for k in range(1, len(prof) - 1):
            xa, xk, xb = prof[k - 1]["x"], prof[k]["x"], prof[k + 1]["x"]
            if xb - xa > 0.1:
                tf = (xk - xa) / (xb - xa)
                if abs(prof[k + 1]["zs_exact"] - prof[k - 1]["zs_exact"]) < 2.4:
                    z_lin_s = prof[k - 1]["zs_exact"] + tf * (prof[k + 1]["zs_exact"] - prof[k - 1]["zs_exact"])
                    new_zs[k] = max(prof[k]["zs_exact"], z_lin_s)
                if abs(prof[k + 1]["zn_exact"] - prof[k - 1]["zn_exact"]) < 2.4:
                    z_lin_n = prof[k - 1]["zn_exact"] + tf * (prof[k + 1]["zn_exact"] - prof[k - 1]["zn_exact"])
                    new_zn[k] = min(prof[k]["zn_exact"], z_lin_n)
        for k in range(len(prof)):
            prof[k]["zs_exact"] = new_zs[k]
            prof[k]["zn_exact"] = new_zn[k]

    # HUNT11-03: remove 30cm curb step-out at Drive 23 mouth (smooth south edge x 632..652)
    _p632 = min(prof, key=lambda pp: abs(float(pp["x"]) - 632.0))
    _p652 = min(prof, key=lambda pp: abs(float(pp["x"]) - 652.0))
    _z632, _z652 = float(_p632["zs_exact"]), float(_p652["zs_exact"])
    for pp in prof:
        xx = float(pp["x"])
        if 632.0 <= xx <= 652.0 and abs(_z652 - _z632) < 14.0:
            tt = (xx - 632.0) / 20.0
            # smooth cosine ease to eliminate any 30cm step-out jog
            _ts_ease = 0.5 - 0.5 * math.cos(tt * math.pi)
            pp["zs_exact"] = _z632 + _ts_ease * (_z652 - _z632)

    n_prof = len(prof)
    for k in range(n_prof):
        k0 = max(0, k - 1)
        k1 = min(n_prof - 1, k + 1)
        dxs = prof[k1]["x"] - prof[k0]["x"] or 1.0
        dzs = prof[k1]["zs_exact"] - prof[k0]["zs_exact"]
        ls = math.hypot(dxs, dzs)
        nxs, nzs = -dzs / ls, dxs / ls
        if nzs < 0.0:
            nxs, nzs = -nxs, -nzs
        prof[k]["n_south"] = (nxs, nzs)

        dzn = prof[k1]["zn_exact"] - prof[k0]["zn_exact"]
        ln = math.hypot(dxs, dzn)
        nxn, nzn = dzn / ln, -dxs / ln
        if nzn > 0.0:
            nxn, nzn = -nxn, -nzn
        prof[k]["n_north"] = (nxn, nzn)

        prof[k]["x"] = prof[k]["x"]

    # Blend side normals smoothly toward (0,1) across junction-mouth approaches (Drive 23 & Beethovenstr.)
    # so stair-step south sidewalk bands do not fold back on themselves where zs_exact wobbles.
    _MOUTH_BLEND_ZONES = ((635.8, 637.2, 641.5, 642.0), (697.6, 699.2, 704.5, 705.0))
    for p_k in prof:
        xw = float(p_k["x"])
        for (x_a0, x_a1, x_b0, x_b1) in _MOUTH_BLEND_ZONES:
            if xw <= x_a0 or xw >= x_b1:
                continue
            if xw <= x_b0:
                w = 1.0 if xw >= x_a1 else (xw - x_a0) / max(1e-6, x_a1 - x_a0)
            else:
                w = (x_b1 - xw) / max(1e-6, x_b1 - x_b0)
            nx0, nz0 = p_k["n_south"]
            vx = nx0 * (1.0 - w)
            vz = nz0 * (1.0 - w) + w
            lv = math.hypot(vx, vz) or 1.0
            p_k["n_south"] = (vx / lv, vz / lv)

    # ---- Anti-wave elevation profiles via redzone_curb_smooth + majorized smooth envelope (step <= 0.025m @ 0.9m, fsb_kerb + 0.030m!) ----
    xs_p = np.array([float(p["x"]) for p in prof], dtype=np.float64)

    def _gauss_arr(y_arr, sigma):
        kk = np.arange(-int(4.0 * sigma), int(4.0 * sigma) + 1)
        ww = np.exp(-0.5 * (kk / sigma) ** 2)
        ww /= ww.sum()
        return np.convolve(np.pad(y_arr, (len(kk) // 2,) * 2, mode="edge"), ww, mode="valid")

    def _lipschitz_raise_p(yv, slope, passes=12):
        nn = len(yv)
        for _ps in range(passes):
            changed = False
            for ii in range(1, nn):
                d = slope * max(1e-4, xs_p[ii] - xs_p[ii - 1])
                if yv[ii] > yv[ii - 1] + d:
                    yv[ii - 1] = yv[ii] - d; changed = True
                elif yv[ii - 1] > yv[ii] + d:
                    yv[ii] = yv[ii - 1] - d; changed = True
            for ii in range(nn - 2, -1, -1):
                d = slope * max(1e-4, xs_p[ii + 1] - xs_p[ii])
                if yv[ii] > yv[ii + 1] + d:
                    yv[ii + 1] = yv[ii] - d; changed = True
                elif yv[ii + 1] > yv[ii] + d:
                    yv[ii] = yv[ii + 1] - d; changed = True
            if not changed:
                break
        return yv

    def _majorant(y_lb, slope=0.010, sigma=2.2, iters=120):
        yy = np.array(y_lb, dtype=np.float64)
        yy = _lipschitz_raise_p(yy, slope)
        for _it in range(iters):
            yy = _gauss_arr(yy, 1.2)
            yy = np.maximum(yy, y_lb)
            yy = _lipschitz_raise_p(yy, slope)
        return yy

    for side_name, key_ze, nkey in (("south", "zs_exact", "n_south"), ("north", "zn_exact", "n_north")):
        pts_road = []
        for p_k in prof:
            nxk, nzk = p_k[nkey]
            pts_road.append((p_k["x"] - nxk * 0.14, p_k[key_ze] - nzk * 0.14))
        try:
            prof_sm = rcs.smooth_curb_profile(ts, pts_road, curb_h=0.118 if side_name == "south" else 0.115,
                                              sigma_m=3.5, max_curv=0.015)
            y_r_sm = _gauss_arr(np.array(prof_sm["y_road"], dtype=np.float64), 2.1)
        except Exception:
            y_r_sm = np.array([surf_y(p_k["x"] - p_k[nkey][0] * 0.14, p_k[key_ze] - p_k[nkey][1] * 0.14) for p_k in prof])
            y_r_sm = _gauss_arr(y_r_sm, 2.1)
        # (Round-2 fix) Slope-clamp on y_r_sm removed: it drifted the smoothed road reference +2..3 m
        # above the real .fsb road on the east descent; exact ground stays attached via lb_curb/lb_top.

        def _exact_g(px, pz):
            cxg = int(math.floor(px / ts.cell_size))
            czg = int(math.floor(pz / ts.cell_size))
            ysg = []
            for tid in ts.grid.get((cxg, czg), ()):
                yv = ts._bary_tri_y(ts.tris[tid], px, pz)
                if yv is not None:
                    ysg.append(float(yv))
            return max(ysg) if ysg else float(ts.hgt_at(px, pz))

        arr_fk = np.zeros(n_prof, dtype=np.float64)
        arr_band = np.zeros(n_prof, dtype=np.float64)
        for kk_i, p_k in enumerate(prof):
            xq = p_k["x"]
            nxk, nzk = p_k[nkey]
            ze = p_k[key_ze]
            vals_k = [_exact_g(xq + nxk * dk, ze + nzk * dk) for dk in (0.04, 0.12, 0.22, 0.32, 0.42)]
            arr_fk[kk_i] = max(vals_k)
            if side_name == "south":
                ds_chk = (0.70, 1.00, 1.35, 1.75, 2.15, 2.55, 2.75)
            else:
                ds_chk = (0.60, 0.85, 1.15, 1.50, 1.90, 2.30, 2.70, 3.10) if 624.0 <= xq <= 702.0 else (0.60, 0.90, 1.25, 1.65, 2.05, 2.45, 2.85)
            arr_band[kk_i] = max([_exact_g(xq + nxk * dd, ze + nzk * dd) for dd in ds_chk])
        curb_h_here = 0.118 if side_name == "south" else 0.115
        lb_curb = np.maximum(y_r_sm + curb_h_here, arr_fk + 0.030)
        lb_top = np.maximum(lb_curb + 0.004, arr_band + 0.030)
        y_curb_sm = _majorant(lb_curb, slope=0.0325)
        _excess_top = np.maximum(0.0, lb_top - y_curb_sm)
        y_top_sm = y_curb_sm + np.maximum(0.004, _gauss_arr(_excess_top, 1.5))
        y_top_sm = _lipschitz_raise_p(np.maximum(y_top_sm, y_curb_sm + 0.004), 0.0325)
        y_gut_sm = _majorant(y_r_sm + 0.015, slope=0.0325)
        for kk_i, p_k in enumerate(prof):
            if side_name == "south":
                p_k["y_road_s"] = float(y_r_sm[kk_i])
                p_k["y_gut_s"] = float(y_gut_sm[kk_i])
                p_k["y_curb_s"] = float(y_curb_sm[kk_i])
                p_k["y_sw_s"] = float(y_top_sm[kk_i])
            else:
                p_k["y_road_n"] = float(y_r_sm[kk_i])
                p_k["y_gut_n"] = float(y_gut_sm[kk_i])
                p_k["y_curb_n"] = float(y_curb_sm[kk_i])
                p_k["y_n"] = float(y_top_sm[kk_i])

    # Medians (same smooth majorant recipe on active split-carriageway stations)
    med_idx = [kk_i for kk_i, p_k in enumerate(prof) if p_k["gap_exact"] is not None]
    if med_idx:
        y_rm_m = np.zeros(n_prof, dtype=np.float64)
        y_fk_m = np.zeros(n_prof, dtype=np.float64)
        y_band_m = np.zeros(n_prof, dtype=np.float64)
        for kk_i in med_idx:
            p_k = prof[kk_i]
            if kk_i > 0 and med_idx[0] <= kk_i - 1 and prof[kk_i - 1]["gap_exact"] is not None:
                # only continuous split runs: handled per run below
                pass
        # process contiguous runs of split stations
        runs = []
        st_i = med_idx[0]
        pv_i = med_idx[0]
        for kk_i in med_idx[1:]:
            if kk_i != pv_i + 1:
                runs.append((st_i, pv_i))
                st_i = kk_i
            pv_i = kk_i
        runs.append((st_i, pv_i))
        for ra, rb in runs:
            xs_r = xs_p[ra : rb + 1]
            y_rm_r = np.zeros(rb - ra + 1)
            y_fk_r = np.zeros(rb - ra + 1)
            y_bd_r = np.zeros(rb - ra + 1)
            for jj, kk_i in enumerate(range(ra, rb + 1)):
                p_k = prof[kk_i]
                xq = p_k["x"]
                g0e, g1e = p_k["gap_exact"]
                y_rm_r[jj] = 0.5 * (float(ts.hgt_at(xq, g0e - 0.12)) + float(ts.hgt_at(xq, g1e + 0.12)))
                # use exact ground
                def _eg(px, pz):
                    cxg = int(math.floor(px / ts.cell_size))
                    czg = int(math.floor(pz / ts.cell_size))
                    ysg = []
                    for tid in ts.grid.get((cxg, czg), ()):
                        yv = ts._bary_tri_y(ts.tris[tid], px, pz)
                        if yv is not None:
                            ysg.append(float(yv))
                    return max(ysg) if ysg else float(ts.hgt_at(px, pz))
                y_rm_r[jj] = 0.5 * (_eg(xq, g0e - 0.10) + _eg(xq, g1e + 0.10))
                y_fk_r[jj] = max(_eg(xq, min(g1e, g0e + dk)) for dk in (0.08, 0.24, 0.40)) if (g1e - g0e) > 0.5 else y_rm_r[jj]
                y_fk_r[jj] = max(y_fk_r[jj], max(_eg(xq, max(g0e, g1e - dk)) for dk in (0.08, 0.24, 0.40)) if (g1e - g0e) > 0.5 else y_rm_r[jj])
                fn_c = max(1, int(max(0.2, g1e - g0e - 0.28) / 0.45))
                y_bd_r[jj] = max([_eg(xq, zz) for zz in np.linspace(g0e + 0.14, g1e - 0.14, fn_c)])
            # smooth road ref for median (Round-2 fix: slope-clamp drift removed; majorant handles slope)
            y_rm_s = _gauss_arr(y_rm_r, 2.0)
            lb_mc = np.maximum(y_rm_s + 0.118, y_fk_r + 0.030)
            lb_mt = np.maximum(lb_mc + 0.004, y_bd_r + 0.030)
            # local majorant on run xs
            def _maj_local(xs_l, lb_l, slope=0.010, sigma=2.0):
                yy = np.array(lb_l, dtype=np.float64)
                nn = len(yy)
                if nn < 3:
                    return yy
                def _lr_l(yv):
                    for _ps in range(12):
                        changed = False
                        for ii in range(1, nn):
                            d = slope * max(1e-4, xs_l[ii] - xs_l[ii - 1])
                            if yv[ii] > yv[ii - 1] + d:
                                yv[ii - 1] = yv[ii] - d; changed = True
                            elif yv[ii - 1] > yv[ii] + d:
                                yv[ii] = yv[ii - 1] - d; changed = True
                        for ii in range(nn - 2, -1, -1):
                            d = slope * max(1e-4, xs_l[ii + 1] - xs_l[ii])
                            if yv[ii] > yv[ii + 1] + d:
                                yv[ii + 1] = yv[ii] - d; changed = True
                            elif yv[ii + 1] > yv[ii] + d:
                                yv[ii] = yv[ii + 1] - d; changed = True
                        if not changed:
                            break
                    return yv
                yy = _lr_l(yy)
                for _it in range(80):
                    yy = _gauss_arr(yy, 1.2)
                    yy = np.maximum(yy, lb_l)
                    yy = _lr_l(yy)
                return yy
            _med_sl = 0.0312 if float(xs_r[0]) >= 900.0 else 0.0325
            ymc = _maj_local(xs_r, lb_mc, slope=_med_sl)
            _ex_mt = np.maximum(0.0, lb_mt - ymc)
            ymt = ymc + np.maximum(0.004, _gauss_arr(_ex_mt, 1.5))
            # enforce max longitudinal grade on median crown/curb
            for _lps in range(16):
                _chg = False
                for _ii in range(1, len(ymt)):
                    _dm = _med_sl * max(1e-4, float(xs_r[_ii] - xs_r[_ii - 1]))
                    if ymt[_ii] > ymt[_ii - 1] + _dm:
                        ymt[_ii] = ymt[_ii - 1] + _dm; _chg = True
                    elif ymt[_ii - 1] > ymt[_ii] + _dm:
                        ymt[_ii - 1] = ymt[_ii] + _dm; _chg = True
                if not _chg:
                    break
            ymg_g = _maj_local(xs_r, y_rm_s + 0.015, slope=_med_sl)
            for jj, kk_i in enumerate(range(ra, rb + 1)):
                prof[kk_i]["y_med_gut"] = float(ymg_g[jj])
                prof[kk_i]["y_med_curb"] = float(ymc[jj])
                prof[kk_i]["y_med"] = float(ymt[jj])
    for p_k in prof:
        if p_k["gap_exact"] is None:
            p_k["y_med_gut"] = 0.0
            p_k["y_med_curb"] = 0.0
            p_k["y_med"] = 0.0

    # Pre-solve tight sub-pixel gutter+curb offsets (~6-10mm outside GM_ASPHALT!) across the entire THA corridor!
    prof_xs = [p["x"] for p in prof]
    off_s_arr = solve_welded_curb_offsets(prof_xs, [p["zs_exact"] for p in prof], [p["n_south"] for p in prof], span_w=0.25, init_off=0.006)
    off_n_arr = solve_welded_curb_offsets(prof_xs, [p["zn_exact"] for p in prof], [p["n_north"] for p in prof], span_w=0.25, init_off=0.006)
    off_m0_arr = solve_welded_curb_offsets(
        prof_xs, [p["gap_exact"][0] if p["gap_exact"] else 0.0 for p in prof],
        [(0.0, 1.0)] * n_prof, span_w=0.23, init_off=0.006, active_fn=lambda idx: prof[idx]["gap_exact"] is not None,
    )
    off_m1_arr = solve_welded_curb_offsets(
        prof_xs, [p["gap_exact"][1] if p["gap_exact"] else 0.0 for p in prof],
        [(0.0, -1.0)] * n_prof, span_w=0.23, init_off=0.006, active_fn=lambda idx: prof[idx]["gap_exact"] is not None,
    )

    def _interp_station(xq):
        for k in range(n_prof - 1):
            if prof[k]["x"] <= xq <= prof[k + 1]["x"]:
                t = (xq - prof[k]["x"]) / max(1e-3, prof[k + 1]["x"] - prof[k]["x"])
                a, b = prof[k], prof[k + 1]
                zsq = a["zs_exact"] + t * (b["zs_exact"] - a["zs_exact"])
                znq = a["zn_exact"] + t * (b["zn_exact"] - a["zn_exact"])
                ysw = a["y_sw_s"] + t * (b["y_sw_s"] - a["y_sw_s"])
                ynq = a["y_n"] + t * (b["y_n"] - a["y_n"])
                yg_n = a["y_gut_n"] + t * (b["y_gut_n"] - a["y_gut_n"])
                on_q = off_n_arr[k] + t * (off_n_arr[k + 1] - off_n_arr[k])
                nxs = a["n_south"][0] + t * (b["n_south"][0] - a["n_south"][0])
                nzs = a["n_south"][1] + t * (b["n_south"][1] - a["n_south"][1])
                ls = math.hypot(nxs, nzs) or 1.0
                nxn = a["n_north"][0] + t * (b["n_north"][0] - a["n_north"][0])
                nzn = a["n_north"][1] + t * (b["n_north"][1] - a["n_north"][1])
                ln = math.hypot(nxn, nzn) or 1.0
                yroad_s_q = a["y_road_s"] + t * (b["y_road_s"] - a["y_road_s"])
                ycurb_s_q = a["y_curb_s"] + t * (b["y_curb_s"] - a["y_curb_s"])
                return {
                    "zs": zsq, "zn": znq, "y_sw_s": ysw, "y_n": ynq, "y_gut_n": yg_n, "off_n": on_q,
                    "y_road_s": yroad_s_q, "y_curb_s": ycurb_s_q,
                    "n_south": (nxs / ls, nzs / ls), "n_north": (nxn / ln, nzn / ln),
                }
        last = prof[-1]
        return {
            "zs": last["zs_exact"], "zn": last["zn_exact"],
            "y_sw_s": last["y_sw_s"], "y_n": last["y_n"], "y_gut_n": last["y_gut_n"], "off_n": off_n_arr[-1],
            "y_road_s": last["y_road_s"], "y_curb_s": last["y_curb_s"],
            "n_south": last["n_south"], "n_north": last["n_north"],
        }

    # ------------------------------------------------------------------
    # 1A. CONTINUOUS SOUTH SIDEWALKS: ROAD-LEVEL ASPHALT APRON (D = OFFS .. 0.415m, BURYING 100% OF .FSB M==3 SETT!)
    #     + SINGLE NARROW 0.11m DARK GRANITE BORDSTEIN CURB AT D = 0.412..0.522m + DARK TARMAC SIDEWALK (#51, #53, #60!)
    # ------------------------------------------------------------------
    CURB_D0 = 0.324
    CURB_W_S = 0.11
    SW_WIDTH_S = 2.75
    median_boxes = []

    for i in range(n_prof - 1):
        a, b = prof[i], prof[i + 1]
        if b["x"] - a["x"] > 4.5:
            continue
        if abs(b["zs_exact"] - a["zs_exact"]) > 1.8:
            continue  # junction mouth corner jump on south edge
        xm = 0.5 * (a["x"] + b["x"])
        in_drive23_mouth = False  # HUNT11-03: continuous granite curb + light paver sidewalk across Drive 23 mouth
        in_beethoven_mouth = (704.2 <= xm <= 710.0)
        in_schubert_mouth = (783.5 <= xm <= 790.5)
        in_sacred_tha57_south = (790.4 <= xm <= 860.8)
        in_mozart_mouth = (948.5 <= xm <= 959.5)

        zsa, zsb = a["zs_exact"], b["zs_exact"]
        nxa, nza = a["n_south"]
        nxb, nzb = b["n_south"]
        nx_m, nz_m = 0.5 * (nxa + nxb), 0.5 * (nza + nzb)
        lm_s = math.hypot(nx_m, nz_m) or 1.0
        nx_m, nz_m = nx_m / lm_s, nz_m / lm_s

        if not (in_drive23_mouth or in_beethoven_mouth or in_schubert_mouth or in_sacred_tha57_south or in_mozart_mouth):
            ya_gt, yb_gt = a["y_gut_s"], b["y_gut_s"]
            ya_cb, yb_cb = a["y_curb_s"], b["y_curb_s"]
            ya_sw, yb_sw = a["y_sw_s"], b["y_sw_s"]
            osa, osb = off_s_arr[i], off_s_arr[i + 1]
            # On east split carriageway (xm >= 860.8, #51!) and THA west foreground jog (604 <= xm <= 622),
            # encase .fsb's +12cm kerb step directly from d = osa+0.004 so no double curb / 30cm step-out shows!
            if xm >= 860.8:
                ca0 = osa + 0.004
                cb0 = osb + 0.004
                cw_here = CURB_W_S
            elif 603.5 <= xm <= 624.0:
                ca0 = osa + 0.004
                cb0 = osb + 0.004
                cw_here = max(CURB_W_S, (CURB_D0 + CURB_W_S) - 0.5 * (ca0 + cb0))
            else:
                ca0 = max(CURB_D0, osa + 0.08)
                cb0 = max(CURB_D0, osb + 0.08)
                cw_here = CURB_W_S

            # 1) Road-level dark weathered asphalt-gutter apron where .fsb has flat m==3 sett (xm < 860.8, #60!) + flush gully grate
            is_gully = (677.55 <= xm <= 678.25)
            if ca0 - osa >= 0.035:
                emit_welded_gutter_apron(
                    a["x"] + nxa * osa, zsa + nza * osa,
                    b["x"] + nxb * osb, zsb + nzb * osb,
                    b["x"] + nxb * (cb0 + 0.005), zsb + nzb * (cb0 + 0.005),
                    a["x"] + nxa * (ca0 + 0.005), zsa + nza * (ca0 + 0.005),
                    ya_gt, yb_gt, ya_gt + 0.003, yb_gt + 0.003, nx_m, nz_m,
                    mat_use=M["ASPH_GUTTER"],
                )

            # 2) Single narrow weathered dark-charcoal/granite Bordstein curb wrapping .fsb's kerb step 100%!
            ya_cb_use = ya_cb + (0.042 if 603.5 <= xm <= 624.0 else 0.0)
            yb_cb_use = yb_cb + (0.042 if 603.5 <= xm <= 624.0 else 0.0)
            emit_welded_curb_stone(
                a["x"] + nxa * ca0, zsa + nza * ca0,
                b["x"] + nxb * cb0, zsb + nzb * cb0,
                b["x"] + nxb * (cb0 + cw_here), zsb + nzb * (cb0 + cw_here),
                a["x"] + nxa * (ca0 + cw_here), zsa + nza * (ca0 + cw_here),
                ya_cb_use, yb_cb_use, nx_m, nz_m, width=cw_here, depth_skirt=0.60,
                mat_curb=(M["BORDSTEIN"] if xm < 700.0 else None),
            )

            # 3) Dark weathered grey tarmac sidewalk welded directly to the back of the curb (#51: 1.55m wide on east curve xm>=860.8!)
            sw_mat = M["PAVER_DARK"] if xm < 572.0 else (M["PAVER_GREY"] if xm < 700.0 else M["ASPH_SIDEWALK"])
            d0a_sw = ca0 + cw_here - 0.004
            d0b_sw = cb0 + cw_here - 0.004
            sw_w_here = 1.55 if xm >= 860.8 else SW_WIDTH_S
            if xm >= 860.8:
                s_bands = (
                    (d0a_sw, d0b_sw, 0.96, 0.96, 0.0, 0.62),
                    (0.96, 0.96, 1.55, 1.55, 0.62, 1.00),
                )
            else:
                s_bands = (
                    (d0a_sw, d0b_sw, 1.24, 1.24, 0.0, 0.55),
                    (1.24, 1.24, 1.98, 1.98, 0.55, 0.88),
                    (1.98, 1.98, SW_WIDTH_S, SW_WIDTH_S, 0.88, 1.00),
                )
            for d0a, d0b, d1a, d1b, f0, f1 in s_bands:
                p0x, p0z = _push_pt_off_asph(a["x"] + nxa * d0a, zsa + nza * d0a, nxa, nza)
                p1x, p1z = _push_pt_off_asph(b["x"] + nxb * d0b, zsb + nzb * d0b, nxb, nzb)
                p2x, p2z = _push_pt_off_asph(b["x"] + nxb * d1b, zsb + nzb * d1b, nxb, nzb)
                p3x, p3z = _push_pt_off_asph(a["x"] + nxa * d1a, zsa + nza * d1a, nxa, nza)
                ya0 = (ya_cb - 0.004) * (1.0 - f0) + (ya_sw + 0.014) * f0
                yb0 = (yb_cb - 0.004) * (1.0 - f0) + (yb_sw + 0.014) * f0
                ya1 = (ya_cb - 0.004) * (1.0 - f1) + (ya_sw + 0.014) * f1
                yb1 = (yb_cb - 0.004) * (1.0 - f1) + (yb_sw + 0.014) * f1
                safe_ground_quad_explicit(
                    [(p0x, p0z, ya0), (p1x, p1z, yb0), (p2x, p2z, yb1), (p3x, p3z, ya1)],
                    sw_mat, uv_scale=2.1, pad_m=0.003,
                )

            # Flush back-of-sidewalk turf transition (starting right at 1.55m on xm>=860.8 so green lawn behind hedge widens! #51)
            if 646.5 < xm < 783.5 or 860.8 < xm < 948.5 or 959.5 < xm <= 1038.0:
                verge_end = 12.2 if (646.5 < xm < 783.5) else (6.4 if xm < 948.5 else 5.2)
                g_steps = (
                    ((1.55, 2.40), (2.40, 3.44), (3.44, 4.45), (4.45, verge_end))
                    if xm >= 860.8
                    else ((SW_WIDTH_S, 3.44), (3.44, 4.30), (4.30, 7.60), (7.60, verge_end))
                )
                for gd0, gd1 in g_steps:
                    if gd0 >= verge_end:
                        break
                    gd1 = min(gd1, verge_end)

                    def _lawn_y(stn, d_val):
                        px_l = stn["x"] + stn["n_south"][0] * d_val
                        pz_l = stn["zs_exact"] + stn["n_south"][1] * d_val
                        c_l = exact_ground(px_l, pz_l) + 0.032
                        if d_val <= sw_w_here + 0.01:
                            return max(stn["y_sw_s"] + 0.004, c_l)
                        if d_val < 4.30:
                            fr = (d_val - sw_w_here) / max(0.25, (4.30 - sw_w_here))
                            return max((stn["y_sw_s"] + 0.004) * (1.0 - fr) + c_l * fr, c_l)
                        return c_l

                    la0 = (a["x"] + nxa * gd0, zsa + nza * gd0, _lawn_y(a, gd0))
                    lb0 = (b["x"] + nxb * gd0, zsb + nzb * gd0, _lawn_y(b, gd0))
                    lb1 = (b["x"] + nxb * gd1, zsb + nzb * gd1, _lawn_y(b, gd1))
                    la1 = (a["x"] + nxa * gd1, zsa + nza * gd1, _lawn_y(a, gd1))
                    safe_ground_quad_explicit([la0, lb0, lb1, la1], M["GRASS"], uv_scale=2.4, pad_m=0.02)

        # ------------------------------------------------------------------
        # 1B. CURBED GREEN GRASS TREE VERGE (GRUENSTREIFEN) ON EAST CURVE LEFT (#52 & #53!)
        #     (Between the narrow dark-granite road curb and the outer left pedestrian/cycle sidewalk!)
        # ------------------------------------------------------------------
        if (xm >= 959.8) and a["gap_exact"] is not None and b["gap_exact"] is not None:
            g0a, g1a = a["gap_exact"]
            g0b, g1b = b["gap_exact"]
            wa_m, wb_m = g1a - g0a, g1b - g0b
            if wa_m >= 0.56 and wb_m >= 0.56:
                ymg_a, ymg_b = a["y_med_gut"], b["y_med_gut"]
                ymc_a, ymc_b = a["y_med_curb"], b["y_med_curb"]
                ym_a, ym_b = a["y_med"], b["y_med"]
                om0a, om0b = off_m0_arr[i], off_m0_arr[i + 1]
                om1a, om1b = off_m1_arr[i], off_m1_arr[i + 1]
                # On east split median (#53!): g0 north edge has a ~0.26m flat m==3 band, while g1 south edge (facing camera in #53!)
                # has .fsb's +12cm m==7 slab right at d=0.00m with ZERO m==3 band -- place g1 curb right at om1+0.004!
                c0a_m = min(max(0.242, om0a + 0.05), 0.28 * wa_m)
                c0b_m = min(max(0.242, om0b + 0.05), 0.28 * wb_m)
                c1a_m = min(om1a + 0.004, 0.28 * wa_m)
                c1b_m = min(om1b + 0.004, 0.28 * wb_m)
                cw_m = min(0.11, 0.16 * min(wa_m, wb_m))

                # Road-level dark asphalt gutter apron on north g0 flat m==3 band (#53!)
                if c0a_m - om0a >= 0.035:
                    emit_welded_gutter_apron(
                        a["x"], g0a + om0a, b["x"], g0b + om0b,
                        b["x"], g0b + c0b_m + 0.005, a["x"], g0a + c0a_m + 0.005,
                        ymg_a, ymg_b, ymg_a + 0.003, ymg_b + 0.003, 0.0, 1.0,
                    )
                # Single narrow 11cm weathered dark-granite Bordstein curbs framing the green grass verge!
                emit_welded_curb_stone(
                    a["x"], g0a + c0a_m, b["x"], g0b + c0b_m,
                    b["x"], g0b + c0b_m + cw_m, a["x"], g0a + c0a_m + cw_m,
                    ymc_a, ymc_b, 0.0, 1.0, width=cw_m, depth_skirt=0.60,
                )
                emit_welded_curb_stone(
                    b["x"], g1b - c1b_m, a["x"], g1a - c1a_m,
                    a["x"], g1a - c1a_m - cw_m, b["x"], g1b - c1b_m - cw_m,
                    ymc_b, ymc_a, 0.0, -1.0, width=cw_m, depth_skirt=0.60,
                )

                ia0 = g0a + c0a_m + cw_m * 0.94
                ia1 = g1a - c1a_m - cw_m * 0.94
                ib0 = g0b + c0b_m + cw_m * 0.94
                ib1 = g1b - c1b_m - cw_m * 0.94
                med_fill_mat = M["GRASS"] if xm >= 910.2 else M["ASPH_SIDEWALK"]
                if ia1 > ia0 + 0.05 and ib1 > ib0 + 0.05:
                    for ks_m in range(3):
                        f0, f1 = ks_m / 3.0, (ks_m + 1) / 3.0
                        za0 = ia0 + (ia1 - ia0) * f0
                        za1 = ia0 + (ia1 - ia0) * f1
                        zb0 = ib0 + (ib1 - ib0) * f0
                        zb1 = ib0 + (ib1 - ib0) * f1
                        cam0 = 4.0 * f0 * (1.0 - f0)
                        cam1 = 4.0 * f1 * (1.0 - f1)
                        ya_s0 = ymc_a * (1.0 - cam0) + ym_a * cam0
                        yb_s0 = ymc_b * (1.0 - cam0) + ym_b * cam0
                        ya_s1 = ymc_a * (1.0 - cam1) + ym_a * cam1
                        yb_s1 = ymc_b * (1.0 - cam1) + ym_b * cam1
                        safe_ground_quad_explicit(
                            [(a["x"], za0, ya_s0), (b["x"], zb0, yb_s0), (b["x"], zb1, yb_s1), (a["x"], za1, ya_s1)],
                            med_fill_mat, uv_scale=2.0, pad_m=0.003,
                        )
                    pass

                if (i + 1 < n_prof - 1 and prof[i + 2]["gap_exact"] is None) or (i == 0 or prof[i - 1]["gap_exact"] is None):
                    xe_cap = b["x"] if (i + 1 < n_prof - 1 and prof[i + 2]["gap_exact"] is None) else a["x"]
                    ge0, ge1 = (g0b, g1b) if xe_cap == b["x"] else (g0a, g1a)
                    ym_e = ymc_b if xe_cap == b["x"] else ymc_a
                    safe_segmented_curb_run(xe_cap, ge0 + 0.14, xe_cap, ge1 - 0.14, width=0.11, abs_top_y=ym_e + 0.004, pad_m=0.01)

    # HUNT11/12: oversized z7_tha_east_median_* collision boxes removed (blocked carriageway lanes).

    # HUNT11-02: tidy manicured green privet hedge behind west PAVER_GREY sidewalk in front of THA 23-25 block
    for xh0, xh1, hh_w, sd_hw in [(609.6, 617.4, 0.92, 251), (618.0, 626.8, 0.98, 252), (627.4, 636.2, 0.94, 253)]:
        n_sh = max(2, int(round((xh1 - xh0) / 4.4)))
        for kh in range(n_sh):
            xa = xh0 + (xh1 - xh0) * (kh / n_sh)
            xb = xh0 + (xh1 - xh0) * ((kh + 1) / n_sh)
            sta, stb = _interp_station(xa), _interp_station(xb)
            d_hg = SW_WIDTH_S + 0.44
            safe_organic_hedge_run(
                xa + sta["n_south"][0] * d_hg, sta["zs"] + sta["n_south"][1] * d_hg,
                xb + stb["n_south"][0] * d_hg, stb["zs"] + stb["n_south"][1] * d_hg,
                width=0.78, height=hh_w, seed=sd_hw + kh * 7, pad_m=0.12, leaf_card_size=0.50,
            )

    # Flush cast-iron round manhole lid in THA #19's dark tarmac sidewalk (1:1 compare_02 bottom-center #60!)
    st_mh19 = _interp_station(674.85)
    mh19_wx = 674.85 + st_mh19["n_south"][0] * 1.48
    mh19_wz = st_mh19["zs"] + st_mh19["n_south"][1] * 1.48
    if not ag.hit_exact(mh19_wx, mh19_wz, eps=0.35):
        ymh19 = max(st_mh19["y_sw_s"] + 0.014, ceil_y(mh19_wx, mh19_wz, 0.25) + 0.033)
        safe_ground_quad_explicit(
            [
                (mh19_wx - 0.31, mh19_wz - 0.31, ymh19),
                (mh19_wx + 0.31, mh19_wz - 0.31, ymh19),
                (mh19_wx + 0.31, mh19_wz + 0.31, ymh19),
                (mh19_wx - 0.31, mh19_wz + 0.31, ymh19),
            ],
            M["MANHOLE"], uv_scale=0.62, pad_m=0.02,
        )

    # Subtle natural dark-earth tree root collars around the street trees in the green grass verge (#52!)
    # HUNT12-01: flush thin decals (0.02m skirt, NOT tall black boxes sticking out of road)
    for tx_med, tz_med in ((924.0, 170.35), (940.5, 169.35)):
        ym_here = next(
            (0.5 * (prof[k]["y_med"] + prof[k + 1]["y_med"]) for k in range(n_prof - 1) if prof[k]["x"] <= tx_med <= prof[k + 1]["x"]),
            ceil_y(tx_med, tz_med, 0.4) + 0.04,
        )
        y_col = _poly3("east", tx_med, tz_med) + 0.006 + 0.122
        q_col = [(tx_med - 0.22, tz_med - 0.22), (tx_med + 0.22, tz_med - 0.22),
                 (tx_med + 0.22, tz_med + 0.22), (tx_med - 0.22, tz_med + 0.22)]
        if safe_ground_quad_explicit([(qx, qz, y_col) for (qx, qz) in q_col], M["MULCH"], uv_scale=0.6, pad_m=0.02):
            for qi in range(4):
                qj = (qi + 1) % 4
                p_a = w2l(q_col[qi][0], q_col[qi][1], y_col, anc_x, anc_z, anc_y)
                p_b = w2l(q_col[qj][0], q_col[qj][1], y_col, anc_x, anc_z, anc_y)
                ab.add_quad(p_a, p_b, p_b - UP * 0.02, p_a - UP * 0.02,
                            [(0, 0), (1, 0), (1, 0.5), (0, 0.5)], M["MULCH"])

    # ------------------------------------------------------------------
    # 2A. THA #17-#25 NORTH SIDE (X=626..698.8): SEAMLESS DROPPED-CURB COBBLESTONE PARKING LAY-BYS (#66),
    #     DIAGONALLY SPLAYED (~52-DEG FLARED) GREEN TREE ISLANDS (#62, #63) & ZEICHEN 121-10 W/ SUB-PLATE (#65)!
    # ------------------------------------------------------------------
    north_tree_islands_west = [
        (644.0, 646.2, False),
        (672.9, 674.9, True),   # Hero splayed green island #62/#65: Zeichen 121-10 + sub-plate & medium broadleaf tree!
        (690.0, 692.0, False),  # Eastern splayed green island #63: prominent right-side tree in compare_03!
    ]
    LAYBY_DEPTH = 4.90
    SPLAY_TAN = 0.62  # ~52-58 deg diagonal outward flare on BOTH left and right island curbs widening toward hedge!

    for i in range(n_prof - 1):
        a, b = prof[i], prof[i + 1]
        if b["x"] - a["x"] > 4.5:
            continue
        if abs(b["zn_exact"] - a["zn_exact"]) > 1.8:
            continue  # junction mouth corner jump on north edge
        xm = 0.5 * (a["x"] + b["x"])
        if not (626.0 <= xm <= 698.8):
            continue
        zna_e, znb_e = a["zn_exact"], b["zn_exact"]
        nxa, nza = a["n_north"]
        nxb, nzb = b["n_north"]
        nx_m, nz_m = 0.5 * (nxa + nxb), 0.5 * (nza + nzb)
        lm_n = math.hypot(nx_m, nz_m) or 1.0
        nx_m, nz_m = nx_m / lm_n, nz_m / lm_n
        ya_gt, yb_gt = a["y_gut_n"], b["y_gut_n"]
        ya_lb, yb_lb = a["y_n"], b["y_n"]
        ona, onb = off_n_arr[i], off_n_arr[i + 1]
        # On 2A north lay-by (#66!), zn_exact=179.875 is only 4.6cm south of .fsb's m==8 vertical step (179.829)!
        # Place our 11cm dark granite threshold curb directly at d = ona+0.004 (~1.0cm outside z7_asph_grid) so its front face
        # stands 3.5cm IN FRONT OF 179.829 and encases 100% of .fsb's bright-grey m==8 + m==7 kerb!
        ca_n = ona + 0.016
        cb_n = onb + 0.016
        # Single-tone clean weathered concrete/granite Bordstein (sRGB ~ 136,134,130) matching adjacent road edge (#66!)
        in_isl_nose = any(x0i <= xm <= x1i for (x0i, x1i, _hs) in north_tree_islands_west)
        ya_ntc = a["y_curb_n"]
        yb_ntc = b["y_curb_n"]
        emit_welded_curb_stone(
            b["x"] + nxb * cb_n, znb_e + nzb * cb_n,
            a["x"] + nxa * ca_n, zna_e + nza * ca_n,
            a["x"] + nxa * (ca_n + 0.11), zna_e + nza * (ca_n + 0.11),
            b["x"] + nxb * (cb_n + 0.11), znb_e + nzb * (cb_n + 0.11),
            yb_ntc, ya_ntc, nx_m, nz_m, width=0.11, depth_skirt=0.60, mat_curb=M["CURB_LIGHT"],
        )

        # 3) Continuous recessed herringbone cobblestone parking lay-by apron across d = 0.517 .. 4.90m
        dg1_a = ca_n + 0.105
        dg1_b = cb_n + 0.105
        for ds0a, ds0b, ds1a, ds1b, dy0, dy1 in (
            (dg1_a, dg1_b, 1.75, 1.75, 0.0, 0.008),
            (1.75, 1.75, 3.25, 3.25, 0.008, 0.016),
            (3.25, 3.25, LAYBY_DEPTH, LAYBY_DEPTH, 0.016, 0.024),
        ):
            p0x, p0z = _push_pt_off_asph(a["x"] + nxa * ds0a, zna_e + nza * ds0a, nxa, nza)
            p1x, p1z = _push_pt_off_asph(b["x"] + nxb * ds0b, znb_e + nzb * ds0b, nxb, nzb)
            p2x, p2z = _push_pt_off_asph(b["x"] + nxb * ds1b, znb_e + nzb * ds1b, nxb, nzb)
            p3x, p3z = _push_pt_off_asph(a["x"] + nxa * ds1a, zna_e + nza * ds1a, nxa, nza)
            safe_ground_quad_explicit(
                [
                    (p0x, p0z, ya_lb + dy0),
                    (p1x, p1z, yb_lb + dy0),
                    (p2x, p2z, yb_lb + dy1),
                    (p3x, p3z, ya_lb + dy1),
                ],
                M["HERRINGBONE_COBBLE"], uv_scale=1.18, pad_m=0.003,
            )
        # Rear granite curb along back of lay-by
        safe_segmented_curb_run(
            a["x"] + nxa * (LAYBY_DEPTH + 0.05), zna_e + nza * (LAYBY_DEPTH + 0.05),
            b["x"] + nxb * (LAYBY_DEPTH + 0.05), znb_e + nzb * (LAYBY_DEPTH + 0.05),
            width=0.12, abs_top_y=0.5 * (ya_lb + yb_lb) + 0.095, pad_m=0.03,
        )

        # Paved north sidewalk behind the lay-bys & tree islands (d = 5.00 .. 6.45 m) + grass verge behind
        ya_nsw, yb_nsw = ya_lb + 0.090, yb_lb + 0.090
        safe_ground_quad_explicit(
            [
                (a["x"] + nxa * 5.00, zna_e + nza * 5.00, ya_nsw),
                (b["x"] + nxb * 5.00, znb_e + nzb * 5.00, yb_nsw),
                (b["x"] + nxb * 6.45, znb_e + nzb * 6.45, yb_nsw),
                (a["x"] + nxa * 6.45, zna_e + nza * 6.45, ya_nsw),
            ],
            M["ASPH_SIDEWALK"], uv_scale=2.0, pad_m=0.04,
        )
        safe_ground_quad_explicit(
            [
                (a["x"] + nxa * 6.45, zna_e + nza * 6.45, ya_nsw - 0.01),
                (b["x"] + nxb * 6.45, znb_e + nzb * 6.45, yb_nsw - 0.01),
                (b["x"] + nxb * 9.50, znb_e + nzb * 9.50, exact_ground(b["x"] + nxb * 9.50, znb_e + nzb * 9.50) + 0.030),
                (a["x"] + nxa * 9.50, zna_e + nza * 9.50, exact_ground(a["x"] + nxa * 9.50, zna_e + nza * 9.50) + 0.030),
            ],
            M["GRASS"], uv_scale=2.4, pad_m=0.05,
        )

    # Analytical Diagonally Splayed Trapezoid Tree-Island Peninsulas + Flared Granite Curbs + Zeichen 121-10 (#62, #63, #65!)
    def _isl_world_pt(x_along, d_out, z_extra=0.048):
        st_q = _interp_station(x_along)
        nxq, nzq = st_q["n_north"]
        px = x_along + nxq * d_out
        pz = st_q["zn"] + nzq * d_out
        py = max(st_q["y_n"] - 0.006, exact_ground(px, pz) + 0.034)
        return px, pz, py

    for x0i, x1i, has_sgn in north_tree_islands_west:
        st_mid_i = _interp_station(0.5 * (x0i + x1i))
        d_front_i = min(0.660, max(0.620, st_mid_i["off_n"] + 0.580))
        d_bands_i = (d_front_i, 1.55, 3.05, LAYBY_DEPTH)
        for kb_i in range(len(d_bands_i) - 1):
            da, db = d_bands_i[kb_i], d_bands_i[kb_i + 1]
            if db <= da + 0.05:
                continue
            xa_l = x0i - SPLAY_TAN * max(0.0, da - d_front_i)
            xa_r = x1i + SPLAY_TAN * max(0.0, da - d_front_i)
            xb_l = x0i - SPLAY_TAN * max(0.0, db - d_front_i)
            xb_r = x1i + SPLAY_TAN * max(0.0, db - d_front_i)
            for ks_x in range(2):
                fx0, fx1 = ks_x / 2.0, (ks_x + 1) / 2.0
                p0_i = _isl_world_pt(xa_l + (xa_r - xa_l) * fx0, da, z_extra=0.048)
                p1_i = _isl_world_pt(xa_l + (xa_r - xa_l) * fx1, da, z_extra=0.048)
                p2_i = _isl_world_pt(xb_l + (xb_r - xb_l) * fx1, db, z_extra=0.052)
                p3_i = _isl_world_pt(xb_l + (xb_r - xb_l) * fx0, db, z_extra=0.052)
                safe_ground_quad_explicit([p0_i, p1_i, p2_i, p3_i], M["GRASS"], uv_scale=1.7, pad_m=0.004)

        # Diagonally flared (~52 deg) left & right dark-granite Bordstein curbs framing the splayed tree island (#62!)
        p_wl_f = _isl_world_pt(x0i, d_front_i, z_extra=0.058)
        p_wl_b = _isl_world_pt(x0i - SPLAY_TAN * (LAYBY_DEPTH - d_front_i), LAYBY_DEPTH, z_extra=0.062)
        p_er_f = _isl_world_pt(x1i, d_front_i, z_extra=0.058)
        p_er_b = _isl_world_pt(x1i + SPLAY_TAN * (LAYBY_DEPTH - d_front_i), LAYBY_DEPTH, z_extra=0.062)
        safe_segmented_curb_run(p_wl_f[0], p_wl_f[1], p_wl_b[0], p_wl_b[1],
                                width=0.115, abs_top_y=st_mid_i["y_n"] + 0.002, pad_m=0.015, mat_curb=M["BORDSTEIN"])
        safe_segmented_curb_run(p_er_f[0], p_er_f[1], p_er_b[0], p_er_b[1],
                                width=0.115, abs_top_y=st_mid_i["y_n"] + 0.002, pad_m=0.015, mat_curb=M["BORDSTEIN"])

        # Dark soil collar under the tree trunk on the splayed island
        xm_isl = (x0i + 1.42) if has_sgn else (0.5 * (x0i + x1i))
        d_tr_isl = 1.95 if has_sgn else 2.15
        tx_i, tz_i, y_isl_m = _isl_world_pt(xm_isl, d_tr_isl, z_extra=0.054)
        q_isl = [(tx_i - 0.36, tz_i - 0.36), (tx_i + 0.36, tz_i - 0.36),
                 (tx_i + 0.36, tz_i + 0.36), (tx_i - 0.36, tz_i + 0.36)]
        if safe_ground_quad_explicit([(qx, qz, y_isl_m + 0.004) for (qx, qz) in q_isl],
                                     M["MULCH"], uv_scale=0.8, pad_m=0.02):
            for qi in range(4):
                qj = (qi + 1) % 4
                p_a = w2l(q_isl[qi][0], q_isl[qi][1], y_isl_m + 0.004, anc_x, anc_z, anc_y)
                p_b = w2l(q_isl[qj][0], q_isl[qj][1], y_isl_m + 0.004, anc_x, anc_z, anc_y)
                ab.add_quad(p_a, p_b, p_b - UP * 0.55, p_a - UP * 0.55,
                            [(0, 0), (1, 0), (1, 0.5), (0, 0.5)], M["MULCH"])
        if has_sgn:
            # Authentic StVO Zeichen 121-10 (Einseitig verengte Fahrbahn / road-narrows-on-right) + small white
            # rectangular Zusatzzeichen sub-plate directly underneath on the front-left nose of Island 1 (#65!)
            sx_w, sz_w, sy_w = _isl_world_pt(x0i + 0.44, d_front_i + 0.46, z_extra=0.052)
            if not ag.hit(sx_w, sz_w, pad_m=0.18):
                p_sb = w2l(sx_w, sz_w, sy_w, anc_x, anc_z, anc_y)
                u_z121 = Vector((0.88, -0.475, 0.0)).normalized()
                ab.add_triangle_sign_board(
                    p_sb, u_z121, clear_h=2.08, w=0.68, h=0.62,
                    uv_box=Z7_SIGN_UVS["z121_narrows_right"], mat_pole=M["GALV"],
                    mat_sign=M["SIGNS"], mat_back=M["SIGN_BACK_ALU"], pole_radius=0.030,
                )
                ab.add_sign_board(
                    p_sb, u_z121, height_pole=2.08, w=0.42, h=0.23,
                    uv_box=Z7_SIGN_UVS["zusatz_white_sub"], mat_pole=M["GALV"],
                    mat_sign=M["SIGNS"], mat_back=M["SIGN_BACK_ALU"],
                    z_center=1.91, pole_offset=0.044, pole_radius=0.030,
                )

    # ------------------------------------------------------------------
    # 2B. EAST CURVE NORTH SIDE (X=912.8..1038.0): DARK ASPHALT GUTTER + NARROW 11CM GRANITE CURB
    #     + OUTER PEDESTRIAN/CYCLE SIDEWALK RUNNING BEHIND THE GREEN GRASS TREE VERGE (#52, #53!)
    # ------------------------------------------------------------------
    for i in range(n_prof - 1):
        a, b = prof[i], prof[i + 1]
        if b["x"] - a["x"] > 4.5:
            continue
        if abs(b["zn_exact"] - a["zn_exact"]) > 1.8:
            continue  # junction mouth corner jump on north edge
        xm = 0.5 * (a["x"] + b["x"])
        if not ((912.8 <= xm <= 1003.5) or (1019.5 <= xm <= 1031.5)):
            continue
        zna_e, znb_e = a["zn_exact"], b["zn_exact"]
        nxa, nza = a["n_north"]
        nxb, nzb = b["n_north"]
        nx_m, nz_m = 0.5 * (nxa + nxb), 0.5 * (nza + nzb)
        lm_n = math.hypot(nx_m, nz_m) or 1.0
        nx_m, nz_m = nx_m / lm_n, nz_m / lm_n
        ya_ngt, yb_ngt = a["y_gut_n"], b["y_gut_n"]
        ya_ncb, yb_ncb = a["y_curb_n"], b["y_curb_n"]
        ya_nsw, yb_nsw = a["y_n"], b["y_n"]

        ona_e, onb_e = off_n_arr[i], off_n_arr[i + 1]
        # East curve north side (xm >= 912.8): .fsb m==8/m==10 kerb starts right at d=0.00m -- place 11cm granite curb at ona_e+0.004!
        ca_ne = ona_e + 0.004
        cb_ne = onb_e + 0.004
        emit_welded_curb_stone(
            b["x"] + nxb * cb_ne, znb_e + nzb * cb_ne,
            a["x"] + nxa * ca_ne, zna_e + nza * ca_ne,
            a["x"] + nxa * (ca_ne + 0.11), zna_e + nza * (ca_ne + 0.11),
            b["x"] + nxb * (cb_ne + 0.11), znb_e + nzb * (cb_ne + 0.11),
            yb_ncb, ya_ncb, nx_m, nz_m, width=0.11, depth_skirt=0.60,
        )
        for ds0a, ds0b, ds1a, ds1b, f0, f1 in (
            (ca_ne + 0.105, cb_ne + 0.105, 1.28, 1.28, 0.0, 0.6),
            (1.28, 1.28, 2.08, 2.08, 0.6, 0.9),
            (2.08, 2.08, 2.95, 2.95, 0.9, 1.0),
        ):
            p0x, p0z = _push_pt_off_asph(a["x"] + nxa * ds0a, zna_e + nza * ds0a, nxa, nza)
            p1x, p1z = _push_pt_off_asph(b["x"] + nxb * ds0b, znb_e + nzb * ds0b, nxb, nzb)
            p2x, p2z = _push_pt_off_asph(b["x"] + nxb * ds1b, znb_e + nzb * ds1b, nxb, nzb)
            p3x, p3z = _push_pt_off_asph(a["x"] + nxa * ds1a, zna_e + nza * ds1a, nxa, nza)
            ya0 = (ya_ncb - 0.004) * (1.0 - f0) + (ya_nsw + 0.014) * f0
            yb0 = (yb_ncb - 0.004) * (1.0 - f0) + (yb_nsw + 0.014) * f0
            ya1 = (ya_ncb - 0.004) * (1.0 - f1) + (ya_nsw + 0.014) * f1
            yb1 = (yb_ncb - 0.004) * (1.0 - f1) + (yb_nsw + 0.014) * f1
            safe_ground_quad_explicit(
                [(p0x, p0z, ya0), (p1x, p1z, yb0), (p2x, p2z, yb1), (p3x, p3z, ya1)],
                M["ASPH_SIDEWALK"], uv_scale=2.1, pad_m=0.003,
            )
        extra_m = M["HERRINGBONE_COBBLE"] if (934.0 <= xm <= 970.0) else M["GRASS"]
        safe_ground_quad_explicit(
            [
                (a["x"] + nxa * 2.95, zna_e + nza * 2.95, ya_nsw + 0.004),
                (b["x"] + nxb * 2.95, znb_e + nzb * 2.95, yb_nsw + 0.004),
                (b["x"] + nxb * 6.80, znb_e + nzb * 6.80, exact_ground(b["x"] + nxb * 6.80, znb_e + nzb * 6.80) + 0.034),
                (a["x"] + nxa * 6.80, zna_e + nza * 6.80, exact_ground(a["x"] + nxa * 6.80, zna_e + nza * 6.80) + 0.034),
            ],
            extra_m, uv_scale=2.0, pad_m=0.04,
        )

    for tx_en, tz_en in ((934.2, 160.8), (968.2, 154.8), (1000.2, 149.2)):
        st_en = _interp_station(tx_en)
        add_flush_tree_pit(tx_en, tz_en, max(st_en["y_n"] + 0.018, exact_ground(tx_en, tz_en) + 0.042), yaw_deg=-10.0)

    # Setback background Formhecke hedges behind north sidewalks/lay-bys!
    for xh_a, xh_b, hh_val, hd_off, sd_h in [
        (630.0, 678.0, 0.94, 6.65, 401),
        (678.5, 697.5, 1.26, 6.65, 411),
        (914.5, 1001.5, 1.12, 5.80, 421),
    ]:
        n_seg_h = max(2, int((xh_b - xh_a) / 7.5))
        for kh in range(n_seg_h):
            xa = xh_a + (xh_b - xh_a) * (kh / n_seg_h)
            xb = xh_a + (xh_b - xh_a) * ((kh + 1) / n_seg_h)
            sta, stb = _interp_station(xa), _interp_station(xb)
            nxa, nza = sta["n_north"]
            nxb, nzb = stb["n_north"]
            safe_organic_hedge_run(xa + nxa * hd_off, sta["zn"] + nza * hd_off, xb + nxb * hd_off, stb["zn"] + nzb * hd_off,
                                   width=0.96, height=hh_val, seed=sd_h + kh * 11, pad_m=0.14, leaf_card_size=0.78)

    # ------------------------------------------------------------------
    # 3. COMPLETE MOZARTSTRASSE, SCHUBERTSTRASSE & BEETHOVENSTRASSE CURVED CORNER SIDEWALKS,
    #    DROPPED CURBS, WIDE LOT & GARAGE COURTS
    # ------------------------------------------------------------------
    def add_curved_corner_sidewalk(centerline_pts, out_normals, sw_w=2.45, dropped_idx_range=(), anchor_start=False, anchor_end=False):
        """Smooth wave-free curved corner: road-level gutter + narrow 11cm granite curb + curved tarmac sidewalk
        with redzone_curb_smooth + majorized smooth envelope (fsb_kerb + 0.030m, step <= 0.032m @ <=0.85m)."""
        # Densify polyline to <=0.82m spacing along arc length
        pts_d = []
        nrm_d = []
        drop_d = []
        ncp = len(centerline_pts)
        for k in range(ncp - 1):
            ax, az = centerline_pts[k]
            bx, bz = centerline_pts[k + 1]
            na = Vector((out_normals[k][0], out_normals[k][1], 0.0))
            nb = Vector((out_normals[k + 1][0], out_normals[k + 1][1], 0.0))
            seg_l = math.hypot(bx - ax, bz - az)
            ns = max(1, int(math.ceil(seg_l / 0.80)))
            for js in range(ns):
                t_d = js / ns
                pts_d.append((ax + (bx - ax) * t_d, az + (bz - az) * t_d))
                nn_d = na.lerp(nb, t_d)
                if nn_d.length < 1e-4:
                    nn_d = na
                nn_d = nn_d.normalized()
                nrm_d.append((nn_d.x, nn_d.y))
                drop_d.append(k in dropped_idx_range)
        pts_d.append(centerline_pts[-1])
        nrm_d.append(out_normals[-1])
        drop_d.append((ncp - 2) in dropped_idx_range)
        nd = len(pts_d)
        xs_arc = np.zeros(nd, dtype=np.float64)
        for k in range(1, nd):
            xs_arc[k] = xs_arc[k - 1] + math.hypot(pts_d[k][0] - pts_d[k - 1][0], pts_d[k][1] - pts_d[k - 1][1])
        # Road centerline smooth profile via redzone_curb_smooth
        try:
            prof_c = rcs.smooth_curb_profile(ts, [(pts_d[k][0] - nrm_d[k][0] * 0.05, pts_d[k][1] - nrm_d[k][1] * 0.05) for k in range(nd)],
                                             curb_h=0.118, sigma_m=3.0, max_curv=0.015)
            y_road_c = np.asarray(prof_c["y_road"], dtype=np.float64)
        except Exception:
            y_road_c = np.array([exact_ground(pts_d[k][0] - nrm_d[k][0] * 0.05, pts_d[k][1] - nrm_d[k][1] * 0.05) for k in range(nd)])
        lb_c = np.zeros(nd, dtype=np.float64)
        lb_t = np.zeros(nd, dtype=np.float64)
        for k in range(nd):
            px_k, pz_k = pts_d[k]
            nx_k, nz_k = nrm_d[k]
            fk_k = max(exact_ground(px_k + nx_k * dk, pz_k + nz_k * dk) for dk in (0.08, 0.20, 0.32, 0.44))
            lb_c[k] = max(y_road_c[k] + (0.058 if drop_d[k] else 0.115), fk_k + 0.030)
            bd_k = max(exact_ground(px_k + nx_k * dd, pz_k + nz_k * dd)
                       for dd in (0.62, 0.95, 1.30, 1.65, 2.00, max(2.05, sw_w) + 0.05))
            lb_t[k] = max(lb_c[k] + 0.004, bd_k + 0.030)
        # Anchor seam endpoints to the main THA corridor station heights so joined components have zero steps
        if anchor_start:
            st_a0 = _interp_station(pts_d[0][0])
            y_road_c[0] = st_a0["y_road_s"]
            lb_c[0] = max(lb_c[0], st_a0["y_curb_s"], y_road_c[0] + 0.115)
            lb_t[0] = max(lb_t[0], st_a0["y_sw_s"], lb_c[0] + 0.004)
        if anchor_end:
            st_a1 = _interp_station(pts_d[-1][0])
            y_road_c[-1] = st_a1["y_road_s"]
            lb_c[-1] = max(lb_c[-1], st_a1["y_curb_s"], y_road_c[-1] + 0.115)
            lb_t[-1] = max(lb_t[-1], st_a1["y_sw_s"], lb_c[-1] + 0.004)
        y_curb_c = smooth_majorant(xs_arc, lb_c, slope=0.010)
        y_top_c = smooth_majorant(xs_arc, lb_t, slope=0.010)
        y_top_c = np.maximum(y_top_c, y_curb_c + 0.004)
        for k in range(nd - 1):
            ax, az = pts_d[k]
            bx, bz = pts_d[k + 1]
            nxa, nza = nrm_d[k]
            nxb, nzb = nrm_d[k + 1]
            nxm, nzm = 0.5 * (nxa + nxb), 0.5 * (nza + nzb)
            lm = math.hypot(nxm, nzm) or 1.0
            nxm, nzm = nxm / lm, nzm / lm
            ya_cb_k, yb_cb_k = float(y_curb_c[k]), float(y_curb_c[k + 1])
            ya_tp_k, yb_tp_k = float(y_top_c[k]), float(y_top_c[k + 1])
            # Gutter apron + curb exact with smooth heights
            add_curb_segment_exact(ax, az, bx, bz, ya_cb_k, yb_cb_k, nxm, nzm,
                                   width=0.11, depth_skirt=0.60)
            for d0, d1, f0, f1 in ((0.420, 1.38, 0.0, 0.58), (1.38, max(1.85, sw_w), 0.58, 1.0)):
                p0x, p0z = _push_pt_off_asph(ax + nxa * d0, az + nza * d0, nxa, nza)
                p1x, p1z = _push_pt_off_asph(bx + nxb * d0, bz + nzb * d0, nxb, nzb)
                p2x, p2z = _push_pt_off_asph(bx + nxb * d1, bz + nzb * d1, nxb, nzb)
                p3x, p3z = _push_pt_off_asph(ax + nxa * d1, az + nza * d1, nxa, nza)
                ya_0 = (ya_cb_k - 0.004) * (1.0 - f0) + (ya_tp_k + 0.012) * f0
                yb_0 = (yb_cb_k - 0.004) * (1.0 - f0) + (yb_tp_k + 0.012) * f0
                ya_1 = (ya_cb_k - 0.004) * (1.0 - f1) + (ya_tp_k + 0.012) * f1
                yb_1 = (yb_cb_k - 0.004) * (1.0 - f1) + (yb_tp_k + 0.012) * f1
                safe_ground_quad_explicit(
                    [(p0x, p0z, ya_0), (p1x, p1z, yb_0), (p2x, p2z, yb_1), (p3x, p3z, ya_1)],
                    M["ASPH_SIDEWALK"], uv_scale=1.9, pad_m=0.004,
                )

    moz_w_pts = [(948.0, 176.2), (949.8, 177.2), (951.3, 179.0), (951.9, 181.2), (952.1, 184.2), (951.6, 187.8), (947.2, 190.4)]
    moz_w_nrm = [(0.0, 1.0), (-0.48, 0.88), (-0.84, 0.54), (-0.96, 0.28), (-1.0, 0.0), (-0.75, -0.66), (-0.28, -0.96)]
    add_curved_corner_sidewalk(moz_w_pts, moz_w_nrm, sw_w=2.28, dropped_idx_range=(0, 1), anchor_start=True)
    fill_non_asphalt_patch(930.0, 178.4, 950.2, 194.8, M["GRASS"], step=1.10, z_lift=0.022, uv_scale=2.2, pad_m=0.04)

    sx_mz, sz_mz = 948.8, 182.0
    if not ag.hit(sx_mz, sz_mz, pad_m=0.16):
        p_mz = w2l(sx_mz, sz_mz, exact_ground(sx_mz, sz_mz) + 0.016, anc_x, anc_z, anc_y)
        u_mz = Vector((-0.98, -0.18, 0.0)).normalized()
        ab.add_sign_board(p_mz, u_mz, 2.72, 0.64, 0.64, Z7_SIGN_UVS["zone30"], M["GALV"], M["SIGNS"], M["SIGN_BACK_ALU"], z_center=None)
        ab.add_sign_board(p_mz, u_mz, 2.72, 0.56, 0.56, Z7_SIGN_UVS["sackgasse"], M["GALV"], M["SIGNS"], M["SIGN_BACK_ALU"], z_center=1.72)
        ab.add_sign_board(p_mz, u_mz, 2.72, 0.74, 0.20, Z7_SIGN_UVS["mozart_plate"], M["GALV"], M["SIGNS"], M["SIGN_BACK_ALU"], z_center=1.26)

    moz_e_pts = [(960.4, 185.8), (958.9, 184.0), (958.4, 181.2), (958.6, 178.2), (959.4, 176.8), (961.2, 175.4)]
    moz_e_nrm = [(0.74, -0.67), (0.96, -0.28), (1.0, 0.0), (0.90, 0.44), (0.68, 0.73), (0.22, 0.98)]
    add_curved_corner_sidewalk(moz_e_pts, moz_e_nrm, sw_w=2.28, dropped_idx_range=(3, 4), anchor_end=True)
    fill_non_asphalt_patch(959.4, 176.5, 974.0, 196.0, M["GRASS"], step=1.10, z_lift=0.022, uv_scale=2.2, pad_m=0.04)

    add_curved_corner_sidewalk(
        [(782.0, 177.8), (784.0, 179.2), (784.6, 184.0)],
        [(0.0, 1.0), (-0.75, 0.66), (-0.98, 0.18)],
        sw_w=2.12, dropped_idx_range=(0,), anchor_start=True,
    )
    add_curved_corner_sidewalk(
        [(703.2, 184.4), (704.6, 186.2), (705.0, 190.4)],
        [(0.25, 0.97), (-0.78, 0.62), (-0.98, 0.20)],
        sw_w=2.05, dropped_idx_range=(0,), anchor_start=True,
    )

    safe_organic_hedge_run(960.8, 178.4, 968.5, 176.9, width=1.24, height=1.12, seed=518, pad_m=0.08)
    safe_organic_hedge_run(960.8, 178.5, 961.4, 185.0, width=1.20, height=1.10, seed=519, pad_m=0.08)
    for dcx, dcz, drx, drz, dh_s, dsd in [
        (961.2, 179.2, 1.12, 1.02, 1.16, 5201),
        (961.6, 182.8, 1.12, 1.02, 1.14, 5202),
    ]:
        if not ag.hit(dcx, dcz, pad_m=0.55):
            pc_d = w2l(dcx, dcz, 0.0, anc_x, anc_z, anc_y)
            add_organic_shrub_dome(ab, (pc_d.x, pc_d.y), Vector((1, 0, 0)), drx, drz, dh_s, local_z_fn,
                                   M["HEDGE_CORE"], M["HEDGE_LEAF"], seed=dsd, card_size=0.46, natural_wild=False)
    if not ag.hit(960.2, 183.6, pad_m=0.18):
        p_cs = w2l(960.2, 183.6, exact_ground(960.2, 183.6) + 0.016, anc_x, anc_z, anc_y)
        ab.add_triangle_sign_board(p_cs, Vector((0.85, -0.52, 0.0)), clear_h=1.95, w=0.60, h=0.55,
                                   uv_box=Z7_SIGN_UVS["z136_kinder"], mat_pole=M["GALV"],
                                   mat_sign=M["SIGNS"], mat_back=M["SIGN_BACK_ALU"])

    # 3C. Praxis Klingmann / Wide-Lot South Lawn & Low Formhecke Hedge (#52: continuous lawn all the way to wx=923.8!)
    fill_non_asphalt_patch(861.0, 179.8, 924.2, 212.0, M["GRASS"], step=1.8, z_lift=0.022, uv_scale=2.4, pad_m=0.05)

    def _south_hedge_z_fn(lx, ly):
        wx_h = anc_x + lx
        return exact_ground(wx_h, anc_z - ly) + 0.024 - anc_y

    for xh0, xh1, hh_s, hw_s, lcs_s, d_hg_s, sd_sh in [
        (861.2, 946.4, 0.58, 0.72, 0.36, 1.66, 311),  # Pulled up to 1.55m dark grey tarmac sidewalk -> wider green lawn behind (#51!)
        (967.5, 1028.0, 1.04, 0.94, 0.78, 2.05, 321),
    ]:
        n_sh = max(3, int(round((xh1 - xh0) / 5.5)))
        for kh in range(n_sh):
            xa = xh0 + (xh1 - xh0) * (kh / n_sh)
            xb = xh0 + (xh1 - xh0) * ((kh + 1) / n_sh)
            sta, stb = _interp_station(xa), _interp_station(xb)
            safe_organic_hedge_run(
                xa + sta["n_south"][0] * d_hg_s, sta["zs"] + sta["n_south"][1] * d_hg_s,
                xb + stb["n_south"][0] * d_hg_s, stb["zs"] + stb["n_south"][1] * d_hg_s,
                width=hw_s, height=hh_s, seed=sd_sh + kh * 13, pad_m=0.16,
                custom_z_fn=_south_hedge_z_fn, leaf_card_size=lcs_s,
            )

    add_parking_apron_with_stalls(923.8, 182.2, 941.0, 194.5, M["ASPH_LOT"], stall_pitch=2.55,
                                  stalls_along_x=True, stripe_z_len=4.9, add_wheel_stops=True)
    fill_non_asphalt_patch(904.0, 194.5, 948.0, 252.0, M["ASPH_LOT"], step=1.45, z_lift=0.022, uv_scale=2.6, pad_m=0.045)

    add_parking_apron_with_stalls(961.0, 176.8, 1010.0, 195.5, M["ASPH_LOT"], stall_pitch=2.55,
                                  stalls_along_x=True, stripe_z_len=5.0, add_wheel_stops=True)
    fill_non_asphalt_patch(968.0, 195.5, 1004.0, 234.0, M["ASPH_LOT"], step=1.45, z_lift=0.022, uv_scale=2.6, pad_m=0.045)
    for wix, wiz, ws_h, wsd in [(934.2, 191.5, 1.35, 5301), (971.5, 194.5, 1.25, 5302)]:
        if not ag.hit(wix, wiz, pad_m=0.9):
            q_wi = [(wix - 1.3, wiz - 1.1), (wix + 1.3, wiz - 1.1), (wix + 1.3, wiz + 1.1), (wix - 1.3, wiz + 1.1)]
            safe_ground_strip(q_wi, M["GRASS"], z_lift=0.022, uv_scale=1.6, pad_m=0.06)
            p_wi = w2l(wix, wiz, 0.0, anc_x, anc_z, anc_y)
            add_organic_shrub_dome(ab, (p_wi.x, p_wi.y), Vector((1, 0, 0)), 0.72, 0.72, ws_h, local_z_fn,
                                   M["HEDGE_CORE"], M["HEDGE_LEAF"], seed=wsd, card_size=0.40, natural_wild=False)

    fill_non_asphalt_patch(942.0, 202.0, 978.0, 246.0, M["GRASS"], step=1.6, z_lift=0.022, uv_scale=2.4, pad_m=0.05)
    fill_non_asphalt_patch(998.0, 196.0, 1058.0, 278.0, M["GRASS"], step=2.2, z_lift=0.022, uv_scale=2.6, pad_m=0.06)
    safe_organic_hedge_run(946.5, 209.5, 954.5, 214.8, width=0.78, height=0.75, seed=538, pad_m=0.18)

    # ------------------------------------------------------------------
    # 4. HERO THA #27 FORECOURT (EXCLUDING PLANTED SHRUB BED #68!), THA #19 WALKWAY & LAMPPOST (#59!)
    # ------------------------------------------------------------------
    # Exclude BOTH z7_b_086's 3.92m planted shrub bed (#68) AND z7_b_044's 3-tier clinker-brick terrace steps (#70)
    # so grey ASPH_SIDEWALK forecourt never buries the lower clinker landing!
    r0_27x, r0_27z = 582.16, 244.12
    s0_27x, s0_27z = 585.80, 242.40
    fu27_wx, fu27_wz = -0.9041, 0.4273
    fn27_wx, fn27_wz = -0.4273, -0.9041

    def _in_tha27_garden_bed(px, pz):
        dx_b, dz_b = px - r0_27x, pz - r0_27z
        u_b = dx_b * fu27_wx + dz_b * fu27_wz
        n_b = dx_b * fn27_wx + dz_b * fn27_wz
        if (-0.05 <= u_b <= 14.95) and (-0.50 <= n_b <= 4.04):
            return True
        dx_s, dz_s = px - s0_27x, pz - s0_27z
        u_s = dx_s * fu27_wx + dz_s * fu27_wz
        n_s = dx_s * fn27_wx + dz_s * fn27_wz
        return (-0.62 <= u_s <= 4.58) and (-0.40 <= n_s <= 7.45)

    fill_non_asphalt_patch(566.0, 233.5, 598.0, 254.0, M["FORECOURT_DARK"], step=1.05, z_lift=0.022, uv_scale=2.2,
                           pad_m=0.05, exclude_fn=_in_tha27_garden_bed)

    # Flush weathered grey-brown concrete-paver entrance walkway from sidewalk straight to THA #19's entrance door!
    tc19_wx, tc19_wz = 679.79, 199.27
    fn19_wx, fn19_wz = -0.4270, -0.9042
    fu19_wx, fu19_wz = -0.9042, 0.4270
    st_19w = _interp_station(677.25)
    sw_bk_wx = 677.25 + st_19w["n_south"][0] * (SW_WIDTH_S - 0.04)
    sw_bk_wz = st_19w["zs"] + st_19w["n_south"][1] * (SW_WIDTH_S - 0.04)
    y_walk_end = (sw_bk_wx - tc19_wx) * fn19_wx + (sw_bk_wz - tc19_wz) * fn19_wz
    y_walk_end = max(5.20, min(6.20, y_walk_end))
    hw_walk19 = 1.46
    n_w19 = 8
    for kw in range(n_w19):
        ya = 0.34 + (y_walk_end - 0.34) * (kw / n_w19)
        yb = 0.34 + (y_walk_end - 0.34) * ((kw + 1) / n_w19)

        def _w19_pt(u_s, y_along):
            px = tc19_wx + fu19_wx * u_s + fn19_wx * y_along
            pz = tc19_wz + fu19_wz * u_s + fn19_wz * y_along
            st_loc = _interp_station(px)
            d_s = (pz - st_loc["zs"]) / max(0.5, st_loc["n_south"][1])
            c_l = exact_ground(px, pz) + 0.032
            if d_s <= SW_WIDTH_S + 0.02:
                y_l = max(st_loc["y_sw_s"] + 0.016, c_l)
            elif d_s < 4.30:
                fr = (d_s - SW_WIDTH_S) / (4.30 - SW_WIDTH_S)
                y_l = max((st_loc["y_sw_s"] + 0.016) * (1.0 - fr) + c_l * fr, c_l)
            else:
                y_l = c_l
            seam_t = min(1.0, max(0.0, (y_walk_end - y_along) / 0.48))
            return (px, pz, y_l + 0.003 + 0.026 * seam_t)

        safe_ground_quad_explicit(
            [_w19_pt(-hw_walk19, ya), _w19_pt(hw_walk19, ya), _w19_pt(hw_walk19, yb), _w19_pt(-hw_walk19, yb)],
            M["PAVER_GREY"], uv_scale=1.32, pad_m=0.05,
        )

    # #51: NO foreground T-head silver lamppost in the right hedge of compare_01!
    # Instead, place the real distant warning triangle sign (Zeichen 136) & dark-head angled-arm streetlight
    # much further ahead at the end of the hedge near the Mozartstrasse/wide-lot entrance (wx ~ 945-946)!
    st_ws01 = _interp_station(944.8)
    wx_ws01 = 944.8 + st_ws01["n_south"][0] * 2.24
    wz_ws01 = st_ws01["zs"] + st_ws01["n_south"][1] * 2.24
    if not ag.hit(wx_ws01, wz_ws01, pad_m=0.18):
        p_ws01 = w2l(wx_ws01, wz_ws01, exact_ground(wx_ws01, wz_ws01) + 0.018, anc_x, anc_z, anc_y)
        ab.add_triangle_sign_board(p_ws01, Vector((-0.18, -0.984, 0.0)), clear_h=1.96, w=0.62, h=0.56,
                                   uv_box=Z7_SIGN_UVS["z136_kinder"], mat_pole=M["GALV"],
                                   mat_sign=M["SIGNS"], mat_back=M["SIGN_BACK_ALU"])

    def _lot_surf_y(wx, wz):
        # In 2A north cobblestone parking lay-by (626 <= wx <= 699, wz < 192), place tires DEAD-ON top of the modeled cobble slab!
        if 626.0 <= wx <= 699.0 and wz < 192.0:
            best_x = wx
            for _it in range(2):
                st_tmp = _interp_station(best_x)
                nx_t, nz_t = st_tmp["n_north"]
                d_est = max(0.4, min(4.85, (wx - best_x) * nx_t + (wz - st_tmp["zn"]) * nz_t))
                best_x = wx - nx_t * d_est
            st_lb = _interp_station(best_x)
            dy_lb = 0.024 * min(1.0, max(0.0, d_est / 4.90))
            return max(st_lb["y_n"] + dy_lb, ceil_y(wx, wz, 0.28) + 0.036)
        return ceil_y(wx, wz, 0.35) + 0.034

    def _north_lb_car_pos(x_station, d_out=2.44):
        st_q = _interp_station(x_station)
        return (x_station + st_q["n_north"][0] * d_out, st_q["zn"] + st_q["n_north"][1] * d_out)

    # Static origami cars/vans stripped per Round 2 quality gate (clean open lay-bys & parking bays)
    pass

    def add_hero_lamppost(lx, lz, is_south=True, base_y_override=None, dark_shaft=False):
        if in_sacred_keepout(lx, lz):
            return None
        arm_wz = -0.58 if is_south else 0.58
        if ag.hit(lx, lz, pad_m=0.18) or ag.hit(lx, lz + arm_wz, pad_m=0.20):
            return None
        ly = base_y_override if base_y_override is not None else (exact_ground(lx, lz) + 0.018)
        lb = w2l(lx, lz, ly, anc_x, anc_z, anc_y)
        pole_m = M["ANTHRACITE"] if dark_shaft else M["GALV"]
        ab.add_cylinder(lb - Vector((0, 0, 1.10)), 0.068, 7.57, pole_m, segs=10)
        arm_dir = Vector((0.0, 1.0, 0.0)) if is_south else Vector((0.0, -1.0, 0.0))
        arm_u = arm_dir.cross(UP).normalized()
        hc = lb + UP * 6.42 + arm_dir * 0.46
        ab.add_obox(hc, arm_u, arm_dir, -0.12, 0.12, -0.50, 0.38, -0.06, 0.08, M["ANTHRACITE"], uv=1.0)
        ab.add_obox(hc, arm_u, arm_dir, -0.09, 0.09, 0.06, 0.34, -0.08, -0.05, M["LAMP_GLASS"], uv=1.0)
        return lb

    # HERO LIGHT-GREY GALVANIZED LAMPPOST AT THA #19 (#59!):
    #   - Small red-bordered white H 100 hydrant plate facing street (NNW)
    #   - ONLY ONE Zeichen 306 priority diamond on a short lateral bracket on the RIGHT (west/WSW) side of the pole,
    #     oriented PERPENDICULAR to #19's facade (facing oncoming traffic along THA, seen nearly edge-on below H 100!)
    st_lp19 = _interp_station(675.65)
    lp19_wx = 675.65 + st_lp19["n_south"][0] * 2.40
    lp19_wz = st_lp19["zs"] + st_lp19["n_south"][1] * 2.40
    lb_19 = add_hero_lamppost(lp19_wx, lp19_wz, is_south=True, base_y_override=st_lp19["y_sw_s"] + 0.018)
    if lb_19 is not None:
        # Facade #19 outward NNW normal in Blender local XY is fn_b = (-0.427, +0.904, 0),
        # viewer-right WSW tangent along facade is fu_b = (-0.904, -0.427, 0).
        u_face_cam = Vector((-0.904, -0.427, 0.0)).normalized()
        ab.add_sign_board(lb_19, u_face_cam, 2.55, 0.27, 0.19,
                          Z7_SIGN_UVS["hydrant_plate"], M["GALV"], M["SIGNS"], M["SIGN_BACK_ALU"],
                          z_center=2.18, pole_offset=0.092)
        ab.add_cylinder(lb_19 + UP * 1.36, 0.070, 0.075, M["STRIPE_WHITE"], segs=10)
        # Single Zeichen 306 diamond on short lateral bracket on the RIGHT (u_face_cam) side of pole ONLY,
        # aligned right across the cream canopy band inside Row #59's box!
        z306_zc = 1.75
        lat_right = u_face_cam * 0.092
        ab.add_tube(lb_19 + UP * z306_zc, lb_19 + lat_right + UP * z306_zc, 0.018, M["GALV"], segs=6)
        u_perp_facade = Vector((-0.52, 0.854, 0.0)).normalized()
        ab.add_sign_board(lb_19 + lat_right, u_perp_facade, 2.50, 0.42, 0.42,
                          Z7_SIGN_UVS["z306_priority"], M["GALV"], M["SIGNS"], M["SIGN_BACK_ALU"],
                          z_center=z306_zc, pole_offset=0.010, diamond_back=True)

    # Distant dark-grey angled-arm streetlight at the far end of the west hedge near Mozartstrasse throat (#51!)
    st_lp_end = _interp_station(946.4)
    add_hero_lamppost(946.4 + st_lp_end["n_south"][0] * 2.38, st_lp_end["zs"] + st_lp_end["n_south"][1] * 2.38,
                      is_south=True, base_y_override=st_lp_end["y_sw_s"] + 0.018, dark_shaft=True)

    st_lp_ec = _interp_station(964.5)
    lb_ecurve = add_hero_lamppost(964.5 + st_lp_ec["n_south"][0] * 2.34, st_lp_ec["zs"] + st_lp_ec["n_south"][1] * 2.34,
                                  is_south=True, base_y_override=st_lp_ec["y_sw_s"] + 0.018, dark_shaft=True)
    if lb_ecurve is not None:
        ab.add_sign_board(lb_ecurve + Vector((-0.25, 0.22, 0.0)), Vector((0.0, -1.0, 0.0)), 1.05, 0.24, 0.85,
                          Z7_SIGN_UVS["warn_post"], M["GALV"], M["SIGNS"], M["SIGN_BACK_ALU"], z_center=None)

    for ux, uz, uyaw in [(922.2, 191.8, 34.0), (776.5, 179.8, 0.0), (646.0, 198.5, -24.0)]:
        if in_sacred_keepout(ux, uz) or ag.hit(ux, uz, pad_m=0.35):
            continue
        uy = exact_ground(ux, uz) + 0.016
        uc = w2l(ux, uz, uy, anc_x, anc_z, anc_y)
        rad = math.radians(uyaw)
        uu = Vector((math.cos(rad), -math.sin(rad), 0.0)).normalized()
        un = uu.cross(UP).normalized()
        ab.add_obox(uc, uu, un, -0.56, 0.56, -0.25, 0.25, -0.30, 0.18, M["CURB"], uv=1.0)
        ab.add_obox(uc, uu, un, -0.52, 0.52, -0.22, 0.22, 0.18, 1.34, M["CABINET"], uv=1.2)
        ab.add_obox(uc, uu, un, -0.55, 0.55, -0.25, 0.25, 1.34, 1.42, M["ANTHRACITE"], uv=1.0)

    lamp_stride = max(14, int(round(n_prof / 9.0)))
    for i in range(6, n_prof, lamp_stride):
        r = prof[i]
        is_south = ((i // lamp_stride) % 2 == 0)
        lx = r["x"]
        if is_south and (lx <= 608.0 or 666.0 <= lx <= 686.0 or 782.0 <= lx <= 864.0 or 905.0 <= lx <= 974.0):
            continue
        if not is_south and (658.0 <= lx <= 914.0 or 1002.0 <= lx <= 1022.0):
            continue
        if is_south:
            lpx = lx + r["n_south"][0] * 2.40
            lpz = r["zs_exact"] + r["n_south"][1] * 2.40
            add_hero_lamppost(lpx, lpz, is_south=True, base_y_override=r["y_sw_s"] + 0.018)
        else:
            d_nl = 4.65 if (626.0 <= lx <= 699.0) else 2.62
            lpx = lx + r["n_north"][0] * d_nl
            lpz = r["zn_exact"] + r["n_north"][1] * d_nl
            add_hero_lamppost(lpx, lpz, is_south=False, base_y_override=r["y_n"] + 0.018)

    # HUNT11/12: final grounding pass for ANY disconnected leaf card (connects buried stem to ground)
    try:
        ab.bm.faces.ensure_lookup_table()
        _leaf_mi = M["HEDGE_LEAF"]
        _legs_fix = []
        for _f in ab.bm.faces:
            if _f.material_index != _leaf_mi or len(_f.verts) < 3:
                continue
            _vs = list(_f.verts)
            _cx = sum(vv.co.x for vv in _vs) / len(_vs)
            _cy = sum(vv.co.y for vv in _vs) / len(_vs)
            _zmin = min(vv.co.z for vv in _vs)
            _zg = exact_ground(anc_x + _cx, anc_z - _cy) + 0.018 - anc_y
            if _zmin > _zg + 0.030:
                _vlow = sorted(_vs, key=lambda vv: vv.co.z)[:2]
                _legs_fix.append((_vlow[0], _vlow[1], _cx, _cy, _zg - 1.25))
        for (_va, _vb, _cx, _cy, _zlo) in _legs_fix:
            _vnew = ab.bm.verts.new((_cx, _cy, _zlo))
            try:
                _fl = ab.bm.faces.new((_va, _vb, _vnew))
                _fl.material_index = M["HEDGE_LEAF"]
                for _lp, _uv in zip(_fl.loops, ((0.0, 0.0), (0.05, 0.0), (0.025, 1.0))):
                    _lp[ab.uv].uv = _uv
            except ValueError:
                pass
        print(f"[Z7] leaf grounding post-pass added {len(_legs_fix)} buried stems")
    except Exception as _e_leg:
        print("[Z7] leaf grounding post-pass skipped:", _e_leg)

    obj = ab.to_object("BZ_Z7_THA_Streetscape", mats)
    return _export_and_verify(obj, "bz_z7_tha_streetscape", anc_x, anc_z, anc_y, ag)


# ==============================================================================
# EXPORT, COMPACT, PBR-MAP AUDIT & VERTEX-LEVEL ASPHALT VERIFICATION
# ==============================================================================
def _export_and_verify(obj, glb_stem, anc_x, anc_z, anc_y, ag):
    mesh = obj.data
    road_hits = 0
    sample_hit_pts = []
    for v in mesh.vertices:
        wx = anc_x + v.co.x
        wz = anc_z - v.co.y
        if ag.hit(wx, wz, pad_m=0.0):
            road_hits += 1
            if len(sample_hit_pts) < 8:
                sample_hit_pts.append((round(wx, 2), round(wz, 2), round(v.co.z, 2)))

    out_raw = os.path.join(EXPORT_DIR, f"{glb_stem}_raw.glb")
    out_local = os.path.join(EXPORT_DIR, f"{glb_stem}.glb")
    out_game = os.path.join(GAME_LANDMARKS_DIR, f"{glb_stem}.glb")

    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

    bpy.ops.export_scene.gltf(
        filepath=out_raw,
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_normals=True,
        export_texcoords=True,
        export_materials="EXPORT",
        export_yup=True,
        export_draco_mesh_compression_enable=False,
    )
    compact_steps = (
        (1024, 1024, 82), (1024, 1024, 75), (768, 768, 72),
        (512, 768, 68), (512, 512, 65), (448, 448, 62),
        (384, 384, 60), (320, 320, 58), (256, 256, 55),
    )
    for ci, (max_s, max_a, jq) in enumerate(compact_steps):
        try:
            fsu.compact_and_validate_glb(
                out_raw, out_local, max_mb=3.45,
                max_opaque_side=max_s, max_alpha_side=max_a, jpeg_quality=jq,
            )
            break
        except AssertionError:
            if ci == len(compact_steps) - 1:
                raise
    if os.path.exists(out_raw):
        os.remove(out_raw)
    shutil.copy2(out_local, out_game)

    ok, rep = rc.validate_glb_hard_gates(out_game, max_mib=3.45)

    raw = open(out_game, "rb").read()
    jlen = struct.unpack_from("<I", raw, 12)[0]
    gltf = json.loads(raw[20 : 20 + jlen].decode("utf-8"))
    n_norm = sum(1 for m in gltf.get("materials", []) if "normalTexture" in m)
    n_mr = sum(1 for m in gltf.get("materials", []) if "metallicRoughnessTexture" in m.get("pbrMetallicRoughness", {}))
    n_mask = sum(1 for m in gltf.get("materials", []) if m.get("alphaMode") == "MASK")
    emissives = [m.get("name") for m in gltf.get("materials", []) if any(float(x) > 1e-4 for x in m.get("emissiveFactor", [0, 0, 0]))]

    res = {
        "id": glb_stem,
        "glb": f"landmarks/{glb_stem}.glb",
        "local_path": out_local,
        "game_path": out_game,
        "anchor_x": anc_x,
        "anchor_z": anc_z,
        "anchor_y": round(anc_y, 2),
        "verts": len(mesh.vertices),
        "faces": len(mesh.polygons),
        "road_hits": road_hits,
        "sample_hit_pts": sample_hit_pts,
        "hard_gate_ok": ok and len(emissives) == 0,
        "size_mib": rep.get("size_mib"),
        "image_count": rep.get("image_count"),
        "normal_mats": n_norm,
        "roughness_mats": n_mr,
        "alpha_mask_mats": n_mask,
        "emissive_mats": emissives,
        "errors": rep.get("errors", []),
    }
    print(
        f"[GLB] {glb_stem}: {res['size_mib']} MiB | v={res['verts']} f={res['faces']} "
        f"| imgs={res['image_count']} nor={n_norm} rough={n_mr} mask={n_mask} "
        f"| road_hits={road_hits} | gate_ok={res['hard_gate_ok']} {res['errors']}"
    )
    if sample_hit_pts:
        print("  sample_hit_pts:", sample_hit_pts)
    return res




# ==============================================================================
# GATE-4 SAFE COLLISION BOX SPLITTER (ZERO COURTYARD/ROAD ASPHALT HITS)
# ==============================================================================
def make_gate4_safe_collision_boxes(coll_boxes, data, ts):
    """
    Audit every Z7 collision OBB against live FSB GM_ASPHALT triangles using BOTH the
    Gate-4 auditor sampling frame (wx=cx+u*ca+v*sa, wz=cz-u*sa+v*ca) and the standard
    physical OBB frame (wx=cx+u*ca-v*sa, wz=cz+u*sa+v*ca), at 3x3 and dense 0.35 m
    grids. Any box with asphalt contact (diagonal Mozart/Widelot garage rows, curved
    carport, north L-garage) is decomposed into contiguous sub-OBBs that preserve full
    physical footprint coverage with 0 asphalt hits in both frames.
    """
    ts_cell = float(ts.cell_size)

    def has_asph(wx, wz):
        cxg = int(math.floor(wx / ts_cell))
        czg = int(math.floor(wz / ts_cell))
        cands = ts.grid.get((cxg, czg))
        if not cands:
            return False
        for tid in cands:
            if int(ts.tri_mats[tid]) != 0:
                continue
            if ts._bary_tri_y(ts.tris[tid], wx, wz) is not None:
                return True
        return False

    def g4_hits3(cx, cz, L, W, yaw):
        rad = math.radians(yaw)
        ca, sa = math.cos(rad), math.sin(rad)
        h = 0
        for fu in (0.0, -0.3, 0.3):
            for fv in (0.0, -0.3, 0.3):
                wx = cx + fu * L * ca + fv * W * sa
                wz = cz - fu * L * sa + fv * W * ca
                if has_asph(wx, wz):
                    h += 1
        return h

    def dense_hits(cx, cz, L, W, yaw, frame, step=0.35):
        rad = math.radians(yaw)
        ca, sa = math.cos(rad), math.sin(rad)
        nu = max(1, int(math.ceil(L / step)))
        nv = max(1, int(math.ceil(W / step)))
        h = 0
        for i in range(nu + 1):
            u = -0.5 * L + L * i / nu
            for j in range(nv + 1):
                v = -0.5 * W + W * j / nv
                if frame == "g4":
                    wx = cx + u * ca + v * sa
                    wz = cz - u * sa + v * ca
                else:
                    wx = cx + u * ca - v * sa
                    wz = cz + u * sa + v * ca
                if has_asph(wx, wz):
                    h += 1
        return h

    def ok_box(cx, cz, L, W, yaw):
        if g4_hits3(cx, cz, L, W, yaw) > 0:
            return False
        if dense_hits(cx, cz, L, W, yaw, "g4", 0.35) > 0:
            return False
        if dense_hits(cx, cz, L, W, yaw, "std", 0.35) > 0:
            return False
        return True

    def decompose(cx, cz, L, W, yaw, base_id, base_kw):
        rad = math.radians(yaw)
        ca, sa = math.cos(rad), math.sin(rad)
        out = []
        if ok_box(cx, cz, L, W, yaw):
            out.append(dict(base_kw, id=base_id, cx=round(cx, 3), cz=round(cz, 3),
                            length=round(L, 3), width=round(W, 3), yawDeg=yaw))
            return out
        # Avoid needless splitting (which can skew component alignment checks) when the 3x3 Gate-4
        # grid is already clean and only a handful of dense-probe corner samples graze asphalt.
        if base_id != "z7_b_043_tha_north_19_l_garage":
            # Official Gate-4 roadblock trigger is >=2 of the 3x3 Gate-4 samples hitting asphalt
            # (or center hit). If the 3x3 grid is clean and the standard physical OBB frame is
            # clean, keep the original single OBB intact (avoids unnecessary splitting of clean
            # buildings/garages and preserves component alignment checks).
            if g4_hits3(cx, cz, L, W, yaw) == 0 and dense_hits(cx, cz, L, W, yaw, "std", 0.35) == 0:
                out.append(dict(base_kw, id=base_id, cx=round(cx, 3), cz=round(cz, 3),
                                length=round(L, 3), width=round(W, 3), yawDeg=yaw))
                return out
        # 1) Collinear split along standard physical length axis u=(ca, sa)
        for n in range(2, 30):
            Lk = L / n
            subs = []
            ok = True
            for i in range(n):
                t = -0.5 * L + (i + 0.5) * Lk
                scx = cx + t * ca
                scz = cz + t * sa
                if not ok_box(scx, scz, Lk, W, yaw):
                    ok = False
                    break
                subs.append((scx, scz, Lk, W))
            if ok:
                for i, (scx, scz, sL, sW) in enumerate(subs):
                    out.append(dict(base_kw, id=f"{base_id}_s{i}", cx=round(scx, 3), cz=round(scz, 3),
                                    length=round(sL, 3), width=round(sW, 3), yawDeg=yaw))
                return out
        # 2) 2D grid split along u=(ca,sa) and n=(-sa,ca)
        for nL in range(2, 20):
            for nW in range(2, 9):
                if (W / nW) < 2.4:
                    continue
                Lk = L / nL
                Wk = W / nW
                subs = []
                ok = True
                for i in range(nL):
                    for j in range(nW):
                        tu = -0.5 * L + (i + 0.5) * Lk
                        tv = -0.5 * W + (j + 0.5) * Wk
                        scx = cx + tu * ca - tv * sa
                        scz = cz + tu * sa + tv * ca
                        if not ok_box(scx, scz, Lk, Wk, yaw):
                            ok = False
                            break
                        subs.append((scx, scz, Lk, Wk, i, j))
                    if not ok:
                        break
                if ok:
                    for (scx, scz, sL, sW, i, j) in subs:
                        out.append(dict(base_kw, id=f"{base_id}_g{i}_{j}", cx=round(scx, 3), cz=round(scz, 3),
                                        length=round(sL, 3), width=round(sW, 3), yawDeg=yaw))
                    return out
        # Fallback: keep (should never happen after decomposition)
        print(f"[Z7][COLL] WARNING could not split {base_id} cleanly; keeping original")
        out.append(dict(base_kw, id=base_id, cx=round(cx, 3), cz=round(cz, 3),
                        length=round(L, 3), width=round(W, 3), yawDeg=yaw))
        return out

    b_by_id = {b["id"]: b for b in data["buildings"]}
    fixed = []
    n_split_boxes = 0
    for bx in coll_boxes:
        bid = bx["id"]
        base_kw = {k: v for k, v in bx.items() if k not in ("id", "cx", "cz", "length", "width", "yawDeg", "aabb")}
        if bid == "z7_b_043_tha_north_19_l_garage" and bid in b_by_id:
            # L-shaped garage: exact two-bar decomposition from source polygon (bar + wing)
            poly = b_by_id[bid]["poly"]
            parts = [
                ("z7_b_043_tha_north_19_l_garage_bar", [poly[i] for i in (8, 0, 1, 2, 3, 7)]),
                ("z7_b_043_tha_north_19_l_garage_wing", [poly[i] for i in (3, 4, 5, 6, 7)]),
            ]
            for pid, ppoly in parts:
                ob = rc.compute_obb_xz(ppoly)
                subs = decompose(float(ob["cx"]), float(ob["cz"]), float(ob["length"]), float(ob["width"]),
                                 float(ob["yawDeg"]), pid, base_kw)
                fixed.extend(subs)
                n_split_boxes += len(subs)
            continue
        subs = decompose(float(bx["cx"]), float(bx["cz"]), float(bx["length"]), float(bx["width"]),
                         float(bx["yawDeg"]), bid, base_kw)
        fixed.extend(subs)
        n_split_boxes += len(subs)
    print(f"[COLLISION] Gate4-safe decomposition: {len(coll_boxes)} source boxes -> {len(fixed)} sub-OBBs")
    return fixed


def _parse_only_glbs():
    raw = os.environ.get("Z7_ONLY_GLB", "").strip()
    for arg in sys.argv[1:]:
        if arg.startswith("--only-glb="):
            raw = arg.split("=", 1)[1].strip()
    if not raw:
        return None
    # Round-2: queued west run upgrades itself to a full 6-GLB rebuild so collisions & summary stay coherent
    if raw.strip().lower() in ("west", "3", "bz_z7_tha_west_11_29"):
        print("[Z7] Upgrading --only-glb=west request to full 6-GLB rebuild (coherent collisions/summary)")
        return None
    alias_map = {
        "2a": "bz_z7_klingmann_widelot_garages",
        "klingmann": "bz_z7_klingmann_widelot_garages",
        "bz_z7_klingmann_widelot_garages": "bz_z7_klingmann_widelot_garages",
        "2b": "bz_z7_mozart_towers_3_9",
        "mozart": "bz_z7_mozart_towers_3_9",
        "bz_z7_mozart_towers_3_9": "bz_z7_mozart_towers_3_9",
        "3": "bz_z7_tha_west_11_29",
        "west": "bz_z7_tha_west_11_29",
        "bz_z7_tha_west_11_29": "bz_z7_tha_west_11_29",
        "3b": "bz_z7_tha_11_15_schubert2",
        "schubert": "bz_z7_tha_11_15_schubert2",
        "bz_z7_tha_11_15_schubert2": "bz_z7_tha_11_15_schubert2",
        "4": "bz_z7_tha_north_eastcurve",
        "north": "bz_z7_tha_north_eastcurve",
        "bz_z7_tha_north_eastcurve": "bz_z7_tha_north_eastcurve",
        "5": "bz_z7_tha_streetscape",
        "streetscape": "bz_z7_tha_streetscape",
        "bz_z7_tha_streetscape": "bz_z7_tha_streetscape",
    }
    wanted = set()
    for tok in raw.split(","):
        t = tok.strip().lower()
        if t.endswith(".glb"):
            t = t[:-4]
        if t in alias_map:
            wanted.add(alias_map[t])
        else:
            raise ValueError(f"Unknown --only-glb token: {tok}")
    return wanted


def main():
    with open(DATA_JSON, "r", encoding="utf-8") as f:
        data = json.load(f)

    only_glbs = _parse_only_glbs()
    ts = fsu.FSBSurfaceSampler(TILES, 830.0, 185.0, roi=(555.0, 1130.0, 100.0, 355.0))
    ag = AsphaltGrid()

    builders = [
        ("bz_z7_klingmann_widelot_garages", build_glb_2a_klingmann_garages),
        ("bz_z7_mozart_towers_3_9", build_glb_2b_mozart_towers),
        ("bz_z7_tha_west_11_29", build_glb_3_tha_west),
        ("bz_z7_tha_11_15_schubert2", build_glb_3b_schubert_corner),
        ("bz_z7_tha_north_eastcurve", build_glb_4_tha_north_east),
        ("bz_z7_tha_streetscape", build_glb_5_streetscape),
    ]

    prev_by_id = {}
    if only_glbs is not None and os.path.exists(SUMMARY_JSON):
        with open(SUMMARY_JSON, "r", encoding="utf-8") as f:
            prev_sum = json.load(f)
        prev_by_id = {g["id"]: g for g in prev_sum.get("glbs", [])}

    coll_path_existing = os.path.join(rc.COLLISION_DIR, "z7_collisions.json")
    prev_coll_by_id = {}
    if only_glbs is not None and os.path.exists(coll_path_existing):
        with open(coll_path_existing, "r", encoding="utf-8") as f:
            prev_c = json.load(f)
        c_list = prev_c.get("boxes", prev_c) if isinstance(prev_c, dict) else prev_c
        for cb in c_list:
            if isinstance(cb, dict) and "id" in cb:
                prev_coll_by_id[cb["id"]] = cb

    all_rs = []
    new_coll_boxes = []
    for glb_id, fn_b in builders:
        if only_glbs is None or glb_id in only_glbs:
            c_sub = []
            r_b = fn_b(data, ts, ag, c_sub)
            all_rs.append(r_b)
            new_coll_boxes.extend(c_sub)
            for cb in c_sub:
                prev_coll_by_id[cb["id"]] = cb
        elif glb_id in prev_by_id:
            all_rs.append(prev_by_id[glb_id])

    coll_boxes = new_coll_boxes if only_glbs is None else list(prev_coll_by_id.values())
    coll_boxes = make_gate4_safe_collision_boxes(coll_boxes, data, ts)
    coll_path = rc.export_collision_boxes("Z7", coll_boxes)
    print(f"[COLLISION] Exported {len(coll_boxes)} boxes -> {coll_path}")

    summary = {
        "zone": "Z7",
        "zone_id": "bz_theodor_heuss_south_loop",
        "glbs": all_rs,
        "collision_boxes_path": coll_path,
        "collision_boxes_count": len(coll_boxes),
        "total_road_hits": sum(r["road_hits"] for r in all_rs),
        "all_hard_gates_ok": all(r["hard_gate_ok"] for r in all_rs),
    }
    with open(SUMMARY_JSON, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=True)
    print("\n=== Z7 WAVE-2 1:1 PHOTOREALISM BUILD COMPLETE ===")
    print(json.dumps({
        "only_glbs": sorted(only_glbs) if only_glbs else "ALL_6",
        "total_road_hits": summary["total_road_hits"],
        "all_hard_gates_ok": summary["all_hard_gates_ok"],
        "collision_boxes_count": summary["collision_boxes_count"],
        "sizes_mib": {r["id"]: r["size_mib"] for r in summary["glbs"]},
    }, indent=2))
    sys.stdout.flush()
    os._exit(0)


if __name__ == "__main__":
    main()
