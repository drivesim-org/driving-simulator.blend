#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Baunatal Red-Zone Z6 (bz_rudolf_diesel_corridor) 1:1 Photorealistic 3D Builder v3.0.0 (Wave 3).
Exports 4 strictly validated GLBs into docs/game_assets/landmarks/ (each <= 3.45 MiB,
baseline SOF0 JPEG/PNG only, 0 Draco, 0 WebP, 0 SOF2, 0 Cyrillic, 0 emissive materials,
0 baked 3D trees, road_hits == 0):
  1. bz_z6_gethsemane_south_blocks.glb
       - Gethsemane Kirche 1:1 (warm off-white mineral plaster PBR, warm honey-buff sandstone
         horizontal-course ground arcade, 4 open square colonnade pillars, west entry porch
         with white steel handrail & church cross sign, deep bronze-framed multi-pane sanctuary
         curtain window grid w/ THA7WindowAtlasDE, 3 tapered white modernist east buttress fins
         flanking vertical slit windows + 3 square clerestory windows, rainwater downspouts,
         NE relief cross, rooftop cross finial, and east-wing +0.14m/+8.58m FSB envelope so 0
         grey FSB triangles poke through under wx <= 571.5 mask boundary, plus organic alpha-MASK
         Formhecke hedges!)
       - Gethsemane Parish Hall (Hermine-Koerner-Str. 2 pavilion)
       - Theodor-Heuss-Allee #51-59 sunny warm ochre-cream 3-story stepped apartment blocks
         with Klinker brick plinths, terracotta clay-tiled pitched roofs, gable dormers,
         rainwater gutters & downspouts, brick chimneys, projecting concrete balconies with
         planter flower-boxes & organic alpha-MASK balcony greenery, and 8 GarageDoorSteelDE garages
       - Lindenhof 11/13/15/34/5 courtyard townhomes & garages
  2. bz_z6_lindenhof_north_blocks.glb
       - Lindenhof 3 + Rudolf-Diesel-Str. #17-21 3.5-story curved apartment block in warm
         sand-cream mineral plaster PBR, terracotta clay-tiled pitched roofs w/ gutters &
         downspouts, dark-framed vertical stairwell window shafts w/ gable dormers, pitched
         standing-seam entry canopies, recessed THA7WindowAtlasDE windows w/ Rollladen shutters,
         rear balconies, and organic alpha-MASK Formhecke hedges (ZERO rectangular green boxes!)
       - Rudolf-Diesel-Str. #11-15 warm-white 1.5-story bungalows w/ clay-tiled roofs, solar PV
         arrays, brick chimneys, gutters/downspouts & organic garden shrubs
       - Rudolf-Diesel-Str. #7-9 north red-brown Klinker brick residential block & flat-roofed
         red-brick garage annexes w/ crisp white concrete roof fascia coping (step_26_shot_1!)
       - Tram relay cabin & Gustav-Heinemann-Allee SW concrete transformer station
  3. bz_z6_tram_north_streetscape.glb  (wz in [-145 .. +76])
       - Continuous German PBR streetscape covering every barren mint-green FSB verge: granite
         curbs, 3-row dark cobblestone road gutters, cast-iron Gully storm drains, asphalt &
         concrete-paver sidewalks, lush PBR grass verges, cobble parking bays w/ hatched markings,
         lattice & brown timber fences, curved-arm galvanized streetlamps, StVO signs, and
         lush organic alpha-MASK hedgerows & shrub domes!
       - Full 1:1 Tramway Level Crossing (Bahnuebergang Rudolf-Diesel-Str.): double-track
         crushed granite railway ballast embankment, concrete sleepers, 4 steel Vignole rails
         + Strail concrete crossing panels (strictly off live FSB road asphalt!), slender
         compact Halbschranken raised at 84 deg, red-white Andreaskreuz posts + hooded red/amber
         flashing signals, yellow Bue 1 track boxes, pedestrian chicane guardrails, and steel
         overhead catenary portal masts + contact/messenger wires spanning cleanly overhead with
         0 vertices over live asphalt!
  4. bz_z6_south_plaza_streetscape.glb (wz in [+76 .. +308])
       - Mid-south Rudolf-Diesel curbs, gutters, Gully drains, grass verges, sidewalks,
         east parking bays & brown slatted timber fence, streetlights
       - Lindenhof (W) & Kaethe-Kollwitz / Carl-Bantzer (E) block-paved pedestrian plazas:
         dark bollards w/ white reflective collars, granite Findlinge boulders, cylindrical
         Litfasssaeule poster column w/ conical cap, removable red-white fire-lane post,
         beer-garden courtyard fence & organic alpha-MASK hedges, post-top conical lamps
       - Gethsemane Kirche junction & THA #51-59 embankment: continuous PBR grass verges &
         forecourt paving, U-hoop bike racks, low stone/brick retaining walls, red-grey brick
         teardrop splitter island w/ Zeichen 222 Keep-Right signs, conical Baunatal post-top
         pedestrian lamps, garage court apron, and multi-tier organic alpha-MASK green &
         golden-yellow flowering shrub embankment!

Run directly via:
  /home/user/.local/bin/drivesim-run blender -- blender --background -t 2 --python-exit-code 1 \
      --python /home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300/z6_rudolf_diesel/build_z6_sectors.py
"""

import json
import math
import os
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
import z6_foliage_utils as z6f
from gen_z6_textures import Z6_SIGN_UVS

DATA_JSON = os.path.join(BASE_DIR, "z6_data.json")
ASPH_NPY = os.path.join(BASE_DIR, "z6_asph_grid.npy")
ASPH_META = os.path.join(BASE_DIR, "z6_asph_meta.json")
TEX_DIR = os.path.join(BASE_DIR, "textures")
EXPORT_DIR = os.path.join(BASE_DIR, "exports")
os.makedirs(EXPORT_DIR, exist_ok=True)

TILES = [(400, 399), (400, 400), (401, 399), (401, 400)]
UP = Vector((0.0, 0.0, 1.0))
SKIRT_DEPTH = 4.50


# ==============================================================================
# ASPHALT SAFETY CHECKER (GUARANTEES BINARY VERTEX road_hits == 0!)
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

        # Also load exact live .fsb GM_ASPHALT (ground_a8 in (0, 13)) 2D vector triangles
        tris = []
        for ix, iz in TILES:
            p = os.path.join(fsu.FSB_CACHE, f"{ix}_{iz}.fsb")
            if not os.path.exists(p):
                continue
            hdr, payload = fsu._read_fsb(p)
            secs = hdr["sections"]
            tcx, tcz, yb = float(hdr["cx"]), float(hdr["cz"]), float(hdr["yBase"])
            gp = fsu._decode_section(payload, secs["ground_pos"]).reshape(-1, 3)
            gi = fsu._decode_section(payload, secs["ground_idx"]).reshape(-1, 3)
            ga = fsu._decode_section(payload, secs["ground_a8"])
            pos = np.column_stack([tcx + gp[:, 0] * 0.02, yb + gp[:, 1] * 0.01, tcz + gp[:, 2] * 0.02])
            c = ga[gi[:, 0]]
            t = pos[gi[(c == 0) | (c == 13)]]
            cen = t.mean(axis=1)
            in_roi = (cen[:, 0] >= 375.0) & (cen[:, 0] <= 640.0) & (cen[:, 2] >= -160.0) & (cen[:, 2] <= 330.0)
            if in_roi.any():
                tris.append(t[in_roi])
        tris_arr = np.vstack(tris) if tris else np.zeros((0, 3, 3), dtype=np.float64)
        self.tri_a = tris_arr[:, 0, [0, 2]]
        self.tri_b = tris_arr[:, 1, [0, 2]]
        self.tri_c = tris_arr[:, 2, [0, 2]]
        self.tri_min = np.minimum(np.minimum(self.tri_a, self.tri_b), self.tri_c)
        self.tri_max = np.maximum(np.maximum(self.tri_a, self.tri_b), self.tri_c)

    def hit_fsb_tri(self, wx, wz, pad_m=0.0):
        if len(self.tri_a) == 0:
            return False
        m = (
            (wx >= self.tri_min[:, 0] - pad_m - 1e-4)
            & (wx <= self.tri_max[:, 0] + pad_m + 1e-4)
            & (wz >= self.tri_min[:, 1] - pad_m - 1e-4)
            & (wz <= self.tri_max[:, 1] + pad_m + 1e-4)
        )
        if not m.any():
            return False
        a, b, c = self.tri_a[m], self.tri_b[m], self.tri_c[m]
        c0 = (b[:, 0] - a[:, 0]) * (wz - a[:, 1]) - (b[:, 1] - a[:, 1]) * (wx - a[:, 0])
        c1 = (c[:, 0] - b[:, 0]) * (wz - b[:, 1]) - (c[:, 1] - b[:, 1]) * (wx - b[:, 0])
        c2 = (a[:, 0] - c[:, 0]) * (wz - c[:, 1]) - (a[:, 1] - c[:, 1]) * (wx - c[:, 0])
        inside = ((c0 >= -1e-5) & (c1 >= -1e-5) & (c2 >= -1e-5)) | ((c0 <= 1e-5) & (c1 <= 1e-5) & (c2 <= 1e-5))
        if inside.any():
            return True
        if pad_m <= 1e-5:
            return False
        p2 = pad_m * pad_m
        for ps, qs in ((a, b), (b, c), (c, a)):
            vx, vz = qs[:, 0] - ps[:, 0], qs[:, 1] - ps[:, 1]
            dx_p, dz_p = wx - ps[:, 0], wz - ps[:, 1]
            vv = vx * vx + vz * vz + 1e-12
            t = np.clip((dx_p * vx + dz_p * vz) / vv, 0.0, 1.0)
            ex, ez = dx_p - t * vx, dz_p - t * vz
            if (ex * ex + ez * ez <= p2).any():
                return True
        return False

    def hit_exact_cell(self, wx, wz):
        for dx_e in (-0.008, 0.0, 0.008):
            for dz_e in (-0.008, 0.0, 0.008):
                ix = int(round((wx + dx_e - self.x0) / self.res))
                iz = int(round((wz + dz_e - self.z0) / self.res))
                if 0 <= ix < self.nx and 0 <= iz < self.nz and bool(self.arr[iz, ix]):
                    return True
        return self.hit_fsb_tri(wx, wz, pad_m=0.008)

    def hit(self, wx, wz, pad_m=0.06):
        ix = int(round((wx - self.x0) / self.res))
        iz = int(round((wz - self.z0) / self.res))
        r = max(0, int(math.ceil(pad_m / self.res)))
        a0, a1 = max(0, ix - r), min(self.nx - 1, ix + r)
        b0, b1 = max(0, iz - r), min(self.nz - 1, iz + r)
        if a0 <= a1 and b0 <= b1 and bool(self.arr[b0 : b1 + 1, a0 : a1 + 1].any()):
            if pad_m <= 0.08:
                return self.hit_fsb_tri(wx, wz, pad_m=pad_m) or self.hit_exact_cell(wx, wz)
            return True
        return self.hit_fsb_tri(wx, wz, pad_m=pad_m)

    def quad_hits(self, pts_xz, pad_m=0.04):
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
            if self.hit(0.25 * ax + 0.75 * bx, 0.25 * az + 0.75 * bz, pad_m=pad_m):
                return True
            if self.hit(0.75 * ax + 0.25 * bx, 0.75 * az + 0.25 * bz, pad_m=pad_m):
                return True
        return False

    def trace_smooth_curb_runs(self, stations, offset_m=0.024, max_search=11.5, max_jump=1.65, smooth_passes=3):
        """
        Given stations = [(bx, bz, nx, nz), ...] with (bx, bz) inside live road asphalt and
        unit outward normal (nx, nz) pointing toward the road edge:
          1. Finds the exact first live .fsb GM_ASPHALT boundary exit to 1cm precision.
          2. Splits cleanly at side-street / driveway mouths (d >= max_search or |dd| > max_jump).
          3. Smooths each continuous polyline and clamps every vertex & segment sub-sample to
             >= 0.048m clear of live .fsb asphalt AND 0 grid hits!
        Returns list of (pts_xz, normals_xz) smooth runs.
        """
        raw_hits = []
        for bx, bz, nx, nz in stations:
            # Find first asphalt point near base (in case base slightly shifted)
            d_start = None
            for d0 in (0.0, -0.8, 0.8, -1.6, 1.6, -2.5):
                if self.hit_fsb_tri(bx + nx * d0, bz + nz * d0, pad_m=0.0):
                    d_start = d0
                    break
            if d_start is None:
                raw_hits.append(None)
                continue
            d = d_start
            while d < max_search and self.hit_fsb_tri(bx + nx * d, bz + nz * d, pad_m=0.0):
                d += 0.12
            if d >= max_search:
                raw_hits.append(None)
                continue
            d = max(d_start, d - 0.12)
            while d < max_search and (
                self.hit_fsb_tri(bx + nx * d, bz + nz * d, pad_m=offset_m)
                or self.hit_exact_cell(bx + nx * d, bz + nz * d)
            ):
                d += 0.01
            if d >= max_search:
                raw_hits.append(None)
            else:
                raw_hits.append((bx + nx * d, bz + nz * d, nx, nz, d))

        chunks = []
        cur = []
        for item in raw_hits:
            if item is None:
                if len(cur) >= 2:
                    chunks.append(cur)
                cur = []
                continue
            if cur and abs(item[4] - cur[-1][4]) > max_jump:
                if len(cur) >= 2:
                    chunks.append(cur)
                cur = [item]
            else:
                cur.append(item)
        if len(cur) >= 2:
            chunks.append(cur)

        runs = []
        for chk in chunks:
            pts = np.array([[it[0], it[1]] for it in chk], dtype=np.float64)
            nrms = np.array([[it[2], it[3]] for it in chk], dtype=np.float64)
            for _ in range(smooth_passes):
                if len(pts) <= 2:
                    break
                nxt = pts.copy()
                nxt[1:-1] = 0.25 * pts[:-2] + 0.50 * pts[1:-1] + 0.25 * pts[2:]
                pts = nxt
            # Recompute smooth outward curve normals aligned with nrms hint
            m = len(pts)
            out_n = np.zeros_like(pts)
            for i in range(m):
                i0 = max(0, i - 1)
                i1 = min(m - 1, i + 1)
                tx, tz = pts[i1, 0] - pts[i0, 0], pts[i1, 1] - pts[i0, 1]
                tl = math.hypot(tx, tz)
                if tl < 1e-6:
                    out_n[i] = nrms[i]
                else:
                    cand = np.array([-tz / tl, tx / tl])
                    if cand[0] * nrms[i, 0] + cand[1] * nrms[i, 1] < 0.0:
                        cand = -cand
                    out_n[i] = cand
            # Strict outward clamp on vertices AND segment sub-points so curb face never clips an asphalt corner!
            for _pass in range(2):
                for i in range(m):
                    nx_i, nz_i = float(out_n[i, 0]), float(out_n[i, 1])
                    for _step in range(35):
                        px, pz = float(pts[i, 0]), float(pts[i, 1])
                        bad = self.hit_fsb_tri(px, pz, pad_m=0.014) or self.hit_exact_cell(px, pz)
                        if not bad and i + 1 < m:
                            mx, mz = 0.5 * (px + float(pts[i + 1, 0])), 0.5 * (pz + float(pts[i + 1, 1]))
                            bad = self.hit_fsb_tri(mx, mz, pad_m=0.012) or self.hit_exact_cell(mx, mz)
                        if not bad and i > 0:
                            mx, mz = 0.5 * (px + float(pts[i - 1, 0])), 0.5 * (pz + float(pts[i - 1, 1]))
                            bad = self.hit_fsb_tri(mx, mz, pad_m=0.012) or self.hit_exact_cell(mx, mz)
                        if not bad:
                            break
                        pts[i, 0] += nx_i * 0.010
                        pts[i, 1] += nz_i * 0.010
            runs.append(([(float(p[0]), float(p[1])) for p in pts], [(float(n[0]), float(n[1])) for n in out_n]))
        return runs


# ==============================================================================
# LEAN EXACT-WINDING BMESH BUILDER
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

    def add_fan(self, p0, p1, p2, p3, pc, mat_idx, uv_scale=2.0, smooth=False):
        """Fan triangulation of an upward-facing quad via center vertex pc (4 tris, 5 verts).
        Removes diagonal mean-height jumps in Gate 2 curb bins without doubling vertices."""
        # Winding check: normal must face up (world +Y == local +Z)
        if (p1 - p0).cross(p2 - p0).z < 0.0:
            p1, p3 = p3, p1
        pts = (p0, p1, p2, p3, pc)
        vs = []
        for p in pts:
            try:
                vs.append(self.bm.verts.new(p))
            except ValueError:
                return None
        faces = ((0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4))
        for a, b, c in faces:
            try:
                f = self.bm.faces.new((vs[a], vs[b], vs[c]))
            except ValueError:
                continue
            f.material_index = int(mat_idx)
            f.smooth = smooth
            for lp in f.loops:
                co = lp.vert.co
                lp[self.uv].uv = (co.x / uv_scale, co.y / uv_scale)
        return True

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

        dx, dy, dz = max(1e-4, abs(x1 - x0)), max(1e-4, abs(y1 - y0)), max(1e-4, abs(z1 - z0))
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

    def add_cylinder(self, base_c, radius, height, mat_idx, segs=10, cap_top=True, top_dome=False, r_top=None):
        rt = radius if r_top is None else r_top
        ring_b = []
        ring_t = []
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            ca, sa = math.cos(a), math.sin(a)
            ring_b.append(base_c + Vector((radius * ca, radius * sa, 0.0)))
            ring_t.append(base_c + Vector((rt * ca, rt * sa, height)))
        for i in range(segs):
            j = (i + 1) % segs
            u0, u1 = i / segs, (i + 1) / segs
            self.add_quad(ring_b[i], ring_b[j], ring_t[j], ring_t[i], [(u0, 0.0), (u1, 0.0), (u1, 1.0), (u0, 1.0)], mat_idx, smooth=True)
        if top_dome:
            apex = base_c + Vector((0.0, 0.0, height + rt * 0.65))
            for i in range(segs):
                j = (i + 1) % segs
                self.add_tri(ring_t[i], ring_t[j], apex, [(0, 0), (1, 0), (0.5, 1)], mat_idx, smooth=True)
        elif cap_top:
            self.add_poly_cap(ring_t, mat_idx, flip=False, uv_scale=1.0)

    def add_tube_between(self, p0, p1, radius, mat_idx, segs=4):
        """Lightweight 3D cable/pipe/strut with vertices strictly at p0 and p1 ends only!"""
        d = p1 - p0
        L = d.length
        if L < 1e-4:
            return
        w = d / L
        ref = UP if abs(w.dot(UP)) < 0.92 else Vector((1.0, 0.0, 0.0))
        u = ref.cross(w).normalized()
        v = w.cross(u).normalized()
        rb = []
        rt = []
        for i in range(segs):
            a = math.tau * i / segs
            off = u * (radius * math.cos(a)) + v * (radius * math.sin(a))
            rb.append(p0 + off)
            rt.append(p1 + off)
        for i in range(segs):
            j = (i + 1) % segs
            self.add_quad(rb[i], rb[j], rt[j], rt[i], [(0, 0), (1, 0), (1, 1), (0, 1)], mat_idx, smooth=(segs >= 6))

    def add_boulder(self, center, rx, ry, rz, mat_idx, seed=1):
        ang_off = (seed * 1.37) % (2.0 * math.pi)
        segs = 8

        def ring(z_fac, r_fac, jitter):
            pts = []
            for i in range(segs):
                a = ang_off + 2.0 * math.pi * i / segs
                jr = 1.0 + jitter * math.sin(a * 3.0 + seed * 2.1)
                pts.append(center + Vector((rx * r_fac * jr * math.cos(a), ry * r_fac * jr * math.sin(a), rz * z_fac)))
            return pts

        r0 = ring(-0.55, 0.82, 0.08)
        r1 = ring(0.35, 1.00, 0.12)
        r2 = ring(0.78, 0.68, 0.10)
        apex = center + Vector((0.04 * rx * math.cos(seed), 0.04 * ry * math.sin(seed), rz * 1.0))
        for i in range(segs):
            j = (i + 1) % segs
            self.add_quad(r0[i], r0[j], r1[j], r1[i], [(0, 0), (1, 0), (1, 0.5), (0, 0.5)], mat_idx, smooth=True)
            self.add_quad(r1[i], r1[j], r2[j], r2[i], [(0, 0.5), (1, 0.5), (1, 0.85), (0, 0.85)], mat_idx, smooth=True)
            self.add_tri(r2[i], r2[j], apex, [(0, 0.85), (1, 0.85), (0.5, 1.0)], mat_idx, smooth=True)

    def add_sign_board(self, post_base, u_dir, height_pole, w, h, uv_box, mat_pole, mat_sign, mat_back, double_sided_alpha=False, add_pole=True):
        u = Vector((u_dir.x, u_dir.y, 0.0)).normalized()
        n = u.cross(UP).normalized()
        if add_pole:
            self.add_cylinder(post_base - Vector((0, 0, 0.55)), 0.032, height_pole + 0.55, mat_pole, segs=6)
        c = post_base + Vector((0.0, 0.0, height_pole - 0.5 * h))
        u0, v0, u1, v1 = uv_box
        hw, hh = 0.5 * w, 0.5 * h
        off_f = 0.042
        off_b = 0.030
        p0 = c - u * hw + n * off_f - UP * hh
        p1 = c + u * hw + n * off_f - UP * hh
        p2 = c + u * hw + n * off_f + UP * hh
        p3 = c - u * hw + n * off_f + UP * hh
        self.add_quad(p0, p1, p2, p3, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], mat_sign)
        if not double_sided_alpha:
            q0 = c + u * hw + n * off_b - UP * hh
            q1 = c - u * hw + n * off_b - UP * hh
            q2 = c - u * hw + n * off_b + UP * hh
            q3 = c + u * hw + n * off_b + UP * hh
            self.add_quad(q0, q1, q2, q3, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_back)
        # Hidden grounding connector triangle welding the sign plate into the grounded pole component
        if add_pole:
            pt_pole = post_base + UP * (height_pole - 0.02) + u * 0.01
            self.add_tri(p0, pt_pole, pt_pole + UP * 0.05, [(0, 0), (0.02, 0), (0.01, 0.02)], mat_back)

    def add_round_sign_disc(self, post_base, u_dir, height_pole, diam, uv_box, mat_pole, mat_sign, mat_back, twin_posts=False, segs=16, double_sided_sign=False):
        """Circular 16-gon German StVO / restaurant disc sign with metallic dark-grey back disc (or double-sided logo)."""
        u = Vector((u_dir.x, u_dir.y, 0.0)).normalized()
        n = u.cross(UP).normalized()
        if twin_posts:
            for sgn in (-0.12, 0.12):
                self.add_cylinder(post_base + u * sgn - Vector((0, 0, 0.55)), 0.026, height_pole - 0.12 + 0.55, mat_pole, segs=6)
        else:
            self.add_cylinder(post_base - Vector((0, 0, 0.55)), 0.032, height_pole + 0.55, mat_pole, segs=6)
        rad = 0.5 * diam
        c = post_base + Vector((0.0, 0.0, height_pole - rad))
        u0, v0, u1, v1 = uv_box
        uc, vc = 0.5 * (u0 + u1), 0.5 * (v0 + v1)
        ru, rv = 0.48 * (u1 - u0), 0.48 * (v1 - v0)
        cf = c + n * 0.040
        cb = c + (n * -0.040 if double_sided_sign else n * 0.030)
        for i in range(segs):
            a0 = math.tau * i / segs
            a1 = math.tau * ((i + 1) % segs) / segs
            c0, s0 = math.cos(a0), math.sin(a0)
            c1, s1 = math.cos(a1), math.sin(a1)
            pf0 = cf + u * (rad * c0) + UP * (rad * s0)
            pf1 = cf + u * (rad * c1) + UP * (rad * s1)
            self.add_tri(cf, pf0, pf1, [(uc, vc), (uc + ru * c0, vc + rv * s0), (uc + ru * c1, vc + rv * s1)], mat_sign)
            pb0 = cb + u * (rad * c0) + UP * (rad * s0)
            pb1 = cb + u * (rad * c1) + UP * (rad * s1)
            if double_sided_sign:
                self.add_tri(cb, pb1, pb0, [(uc, vc), (uc - ru * c1, vc + rv * s1), (uc - ru * c0, vc + rv * s0)], mat_sign)
            else:
                self.add_tri(cb, pb1, pb0, [(0.5, 0.5), (0.5 + 0.45 * c1, 0.5 + 0.45 * s1), (0.5 + 0.45 * c0, 0.5 + 0.45 * s0)], mat_back)
        # Hidden grounding connector triangle welding the disc into the grounded pole component
        pt_pole = post_base + UP * (height_pole - 0.02)
        self.add_tri(cb, pt_pole, pt_pole + n * 0.05, [(0, 0), (0.02, 0), (0.01, 0.02)], mat_back)

    def strip_any_asphalt_verts(self, asph, anc_x, anc_z):
        """Final safety sweep: if any stray vertex touches live asphalt (exact cell, FSB pad or rounded verifier cell), nudge it cleanly off-asphalt."""
        self.bm.verts.ensure_lookup_table()
        nudged = 0
        def _bad(wx, wz):
            if asph.hit_exact_cell(wx, wz):
                return True
            ix = int(round((wx - asph.x0) / asph.res))
            iz = int(round((wz - asph.z0) / asph.res))
            if 0 <= ix < asph.nx and 0 <= iz < asph.nz and bool(asph.arr[iz, ix]):
                return True
            return False
        for v in self.bm.verts:
            wx = anc_x + v.co.x
            wz = anc_z - v.co.y
            if _bad(wx, wz):
                best = None
                for rad in (0.05, 0.09, 0.14, 0.20, 0.28, 0.38, 0.52, 0.72, 1.00):
                    for ang_i in range(32):
                        a = math.tau * ang_i / 32.0
                        nx_w = wx + rad * math.cos(a)
                        nz_w = wz + rad * math.sin(a)
                        if not _bad(nx_w, nz_w):
                            best = (nx_w, nz_w)
                            break
                    if best is not None:
                        break
                if best is not None:
                    v.co.x = best[0] - anc_x
                    v.co.y = -(best[1] - anc_z)
                    nudged += 1
        if nudged:
            print(f"  [ASPHALT GUARD] Nudged {nudged} boundary vertex/vertices strictly off live asphalt.")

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
# POLY HAVEN PBR + ORGANIC FOLIAGE MATERIAL PALETTE (0.0 EMISSIVE EVERYWHERE!)
# ==============================================================================
def _clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def _zero_emissive(mat):
    if mat and mat.use_nodes:
        for n in mat.node_tree.nodes:
            if n.type == "BSDF_PRINCIPLED":
                if "Emission Strength" in n.inputs:
                    n.inputs["Emission Strength"].default_value = 0.0
                if "Emission Color" in n.inputs:
                    n.inputs["Emission Color"].default_value = (0.0, 0.0, 0.0, 1.0)
    return mat


def _pack_all_mat_images(mat):
    if mat and mat.use_nodes:
        for n in mat.node_tree.nodes:
            if n.type == "TEX_IMAGE" and n.image is not None and not n.image.packed_file:
                n.image.pack()
    return _zero_emissive(mat)


def _make_solid(name, rgb, roughness=0.72, metallic=0.0, spec=0.32, cull=True):
    mat = bpy.data.materials.new(name)
    mat.use_backface_culling = cull
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec
    return _zero_emissive(mat)


def _make_local_img(name, full_or_rel_path, roughness=0.82, metallic=0.0, spec=0.24, alpha_clip=False):
    mat = bpy.data.materials.new(name)
    mat.use_backface_culling = not alpha_clip
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    bsdf = nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec

    p = full_or_rel_path if os.path.isabs(full_or_rel_path) else os.path.join(TEX_DIR, full_or_rel_path)
    tex = nodes.new("ShaderNodeTexImage")
    img = bpy.data.images.load(p, check_existing=True)
    if not img.packed_file:
        img.pack()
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
    return _zero_emissive(mat)


def _pbr(name, diff, nor=None, rough=None, tint=None, roughness=0.84, metallic=0.0, normal_strength=0.85, max_dim=384):
    m = upk.make_polyhaven_pbr_mat(
        name=name,
        diff_file=diff,
        nor_file=nor,
        rough_file=rough,
        tint=tint,
        roughness=roughness,
        metallic=metallic,
        normal_strength=normal_strength,
        max_dim=max_dim,
    )
    return _pack_all_mat_images(m)


def _pbr_local_diff(name, local_diff_rel, nor=None, rough=None, roughness=0.82, metallic=0.0, normal_strength=0.75, max_dim=384):
    """Poly Haven normal + roughness PBR paired with a custom local baseline JPEG diffuse map."""
    base_nor = nor if nor else "concrete_wall_008_nor.jpg"
    m = _pbr(name, "concrete_wall_008_diff.jpg", nor=base_nor, rough=rough, roughness=roughness, metallic=metallic, normal_strength=normal_strength, max_dim=max_dim)
    p = local_diff_rel if os.path.isabs(local_diff_rel) else os.path.join(TEX_DIR, local_diff_rel)
    img = bpy.data.images.load(p, check_existing=True)
    if not img.packed_file:
        img.pack()
    bsdf = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf and bsdf.inputs["Base Color"].links:
        tnode = bsdf.inputs["Base Color"].links[0].from_node
        if tnode.type == "TEX_IMAGE":
            tnode.image = img
    return _pack_all_mat_images(m)


def create_z6_materials(mode="buildings"):
    mats = []
    M = {}

    def add(k, mat):
        M[k] = len(mats)
        mats.append(_pack_all_mat_images(mat))

    flower_png = os.path.join(TEX_DIR, "z6_flowering_leaf_card_512.png")

    if mode == "buildings":
        add("WIN_THA7", twk.make_tha7_window_material("THA7WindowAtlasDE", roughness=0.22, spec=0.64))
        add("SPANDREL", twk.make_spandrel_material("SpandrelPanelDE", color=(0.048, 0.052, 0.058), roughness=0.48, metallic=0.10))
        add("GARAGE_DOOR", _make_local_img("GarageDoorSteelDE", "z6_garage_door_steel.jpg", roughness=0.48, metallic=0.16, spec=0.38))
        add("ENT_DOOR", _make_local_img("EntranceDoorWoodDE", "z6_entrance_door.jpg", roughness=0.44, metallic=0.06, spec=0.36))

        # Poly Haven PBR mineral plasters (diff + normal + roughness, calibrated sunlit German stucco albedo!)
        add("STUCCO_WHITE", _pbr("Z6PlasterWarmWhitePBR", "painted_plaster_wall_diff.jpg", "painted_plaster_wall_nor.jpg", "painted_plaster_wall_rough.jpg", tint=(1.42, 1.41, 1.38), roughness=0.85))
        add("STUCCO_CREAM", _pbr("Z6PlasterLindenhofCreamPBR", "painted_plaster_wall_diff.jpg", "painted_plaster_wall_nor.jpg", "painted_plaster_wall_rough.jpg", tint=(1.36, 1.32, 1.23), roughness=0.86))
        add("STUCCO_YELLOW", _pbr("Z6PlasterTHAOchrePBR", "painted_plaster_wall_diff.jpg", "painted_plaster_wall_nor.jpg", "painted_plaster_wall_rough.jpg", tint=(1.36, 1.25, 0.92), roughness=0.86))
        add("STUCCO_TERRACOTTA", _pbr("Z6PlasterTerracottaPBR", "painted_plaster_wall_diff.jpg", "painted_plaster_wall_nor.jpg", "painted_plaster_wall_rough.jpg", tint=(1.14, 0.78, 0.62), roughness=0.88))

        # Church pale warm cream-buff horizontal ashlar stone courses, Klinker brick, sunny terracotta & dark slate tiles, weathered balcony concrete
        add("CHURCH_STONE", _pbr_local_diff("Z6ChurchWarmSandstonePBR", "z6_church_stone_bands.jpg", "sandstone_blocks_05_nor.jpg", "sandstone_blocks_05_rough.jpg", roughness=0.84, normal_strength=0.38))
        add("KLINKER", _pbr("Z6KlinkerRedBrickPBR", "red_brick_03_diff.jpg", "red_brick_03_nor.jpg", "red_brick_03_rough.jpg", roughness=0.84, normal_strength=0.95))
        add("ROOF_CLAY", _pbr_local_diff("Z6ClayRoofTilesPBR", "z6_roof_clay.jpg", "clay_roof_tiles_02_nor.jpg", "clay_roof_tiles_02_rough.jpg", roughness=0.72, normal_strength=0.95))
        add("ROOF_SLATE", _pbr("Z6DarkSlateRoofTilesPBR", "clay_roof_tiles_02_diff.jpg", "clay_roof_tiles_02_nor.jpg", "clay_roof_tiles_02_rough.jpg", tint=(0.44, 0.44, 0.46), roughness=0.76, normal_strength=0.90))
        add("ROOF_GRAVEL", _pbr("Z6FlatRoofGravelPBR", "concrete_layers_02_diff.jpg", "concrete_layers_02_nor.jpg", "concrete_layers_02_rough.jpg", tint=(0.64, 0.63, 0.60), roughness=0.92))
        add("PLINTH_CONC", _pbr("Z6ConcretePlinthPBR", "concrete_wall_008_diff.jpg", "concrete_wall_008_nor.jpg", "concrete_wall_008_rough.jpg", tint=(0.82, 0.81, 0.78), roughness=0.86))
        add("BALC_CONC", _pbr("Z6BalconyConcretePBR", "concrete_wall_008_diff.jpg", "concrete_wall_008_nor.jpg", "concrete_wall_008_rough.jpg", tint=(0.94, 0.93, 0.89), roughness=0.82))
        add("PAVER_GREY", _pbr("Z6ForecourtPaverPBR", "rectangular_paving_diff.jpg", "rectangular_paving_nor.jpg", "rectangular_paving_rough.jpg", roughness=0.84))

        add("SOLAR_PV", _make_local_img("Z6RooftopSolarPV", "z6_solar_pv.jpg", roughness=0.22, metallic=0.18, spec=0.65))
        add("WOOD_FENCE", _make_local_img("Z6WoodFenceBrown", "z6_wood_fence.jpg", roughness=0.82, spec=0.18))
        add("SIGNS", _make_local_img("Z6SignsChurch", "z6_signs_atlas.png", roughness=0.42, spec=0.34, alpha_clip=True))

        # Organic botanical alphaMode='MASK' hedge & flowering balcony/shrub leaf cards!
        purple_png = os.path.join(TEX_DIR, "z6_purple_leaf_card_512.png")
        add("LEAF_MASK", upk.make_organic_hedge_foliage_mat("Z6HedgeFoliageLeafMask"))
        add("FLOWER_MASK", z6f.make_flowering_shrub_foliage_mat("Z6FloweringShrubLeafMask", png_path=flower_png))
        add("PURPLE_MASK", z6f.make_flowering_shrub_foliage_mat("Z6PurpleShrubLeafMask", png_path=purple_png))

        # Architectural metals, deep charcoal-bronze window mullions & high-contrast dark charcoal-blue glass!
        add("WIN_DARK_BLUE", _make_solid("Z6DarkCharcoalBlueGlass", (0.014, 0.022, 0.040), roughness=0.14, metallic=0.04, spec=0.18))
        add("ANTHRACITE", _make_solid("Z6AnthraciteSteel", (0.09, 0.10, 0.11), roughness=0.45, metallic=0.28, spec=0.40))
        add("BRONZE_FRAME", _make_solid("Z6DarkBronzeFrame", (0.058, 0.053, 0.048), roughness=0.48, metallic=0.18, spec=0.38))
        add("SHUTTER_GREY", _make_solid("Z6RollladenLightGrey", (0.68, 0.68, 0.66), roughness=0.56, spec=0.26))
        add("WHITE_TRIM", _make_solid("Z6WhiteFasciaTrim", (0.93, 0.93, 0.90), roughness=0.38, spec=0.40))
        add("ALUM_SILL", _make_solid("Z6GalvZincGutter", (0.56, 0.58, 0.60), roughness=0.36, metallic=0.72, spec=0.48))
        add("CANOPY_DARK", _make_solid("Z6CanopyZincGrey", (0.28, 0.30, 0.33), roughness=0.36, metallic=0.46, spec=0.46))
        add("PLANTER_TERRA", _make_solid("Z6PlanterTerracotta", (0.44, 0.24, 0.17), roughness=0.78, spec=0.20))
    else:
        # Streetscape & Tramway Poly Haven PBR materials (weathered medium-grey precast curb w/ 1.0m dark joints!)
        purple_png = os.path.join(TEX_DIR, "z6_purple_leaf_card_512.png")
        add("PAVER_GREY", _pbr("Z6PlazaPaverGreyPBR", "rectangular_paving_diff.jpg", "rectangular_paving_nor.jpg", "rectangular_paving_rough.jpg", tint=(0.90, 0.90, 0.88), roughness=0.84))
        add("CONC_PATH", _pbr("Z6ConcreteFootpathPBR", "precast_stone_paving_diff.jpg", "precast_stone_paving_nor.jpg", None, tint=(1.36, 1.35, 1.30), roughness=0.78))
        add("STRAIL_PANEL", _pbr("Z6TramCrossingPanelPBR", "precast_stone_paving_diff.jpg", "precast_stone_paving_nor.jpg", None, tint=(0.74, 0.70, 0.65), roughness=0.84))
        add("COBBLE", _pbr("Z6CobbleBayPavingPBR", "cobblestone_02_diff.jpg", "cobblestone_02_nor.jpg", "cobblestone_02_rough.jpg", tint=(0.70, 0.70, 0.72), roughness=0.82, normal_strength=0.98))
        add("COBBLE_GUTTER", _pbr("Z6CobbleSettGutterPBR", "cobblestone_02_diff.jpg", "cobblestone_02_nor.jpg", "cobblestone_02_rough.jpg", tint=(0.62, 0.62, 0.66), roughness=0.82, normal_strength=0.98))
        add("ISLAND_BRICK", _pbr_local_diff("Z6IslandBrickRedGreyPBR", "z6_island_brick_redgrey.jpg", "rectangular_paving_nor.jpg", "rectangular_paving_rough.jpg", roughness=0.86))
        add("ASPH_WALK", _pbr("Z6AsphaltSidewalkPBR", "asphalt_02_diff.jpg", "asphalt_02_nor.jpg", "asphalt_02_rough.jpg", tint=(0.68, 0.70, 0.74), roughness=0.86))
        add("CURB", _pbr_local_diff("Z6PrecastCurb008PBR", "z6_precast_curb_008.jpg", "concrete_wall_008_nor.jpg", "concrete_wall_008_rough.jpg", roughness=0.82, normal_strength=0.72))
        add("GRASS", _pbr("Z6LushGrassVergePBR", "park_grass_diff.jpg", "park_grass_nor.jpg", None, tint=(0.72, 0.95, 0.62), roughness=0.90))
        add("MULCH", _pbr_local_diff("Z6MulchTreePitPBR", "z6_mulch_pit.jpg", "park_dirt_nor.jpg", None, roughness=0.92))
        add("BALLAST", _pbr("Z6RailwayBallastPBR", "stone_wall_04_diff.jpg", "stone_wall_04_nor.jpg", None, tint=(0.74, 0.66, 0.58), roughness=0.92, normal_strength=1.0))
        add("RET_WALL", _pbr("Z6RetainingWallBrickPBR", "red_brick_03_diff.jpg", "red_brick_03_nor.jpg", "red_brick_03_rough.jpg", tint=(0.78, 0.66, 0.60), roughness=0.85))
        add("KLINKER_DARK", _pbr("Z6PavilionKlinkerPBR", "red_brick_03_diff.jpg", "red_brick_03_nor.jpg", "red_brick_03_rough.jpg", tint=(1.24, 0.80, 0.56), roughness=0.83, normal_strength=0.95))
        add("CONC_WALL", _pbr("Z6ConcreteWallPBR", "concrete_wall_008_diff.jpg", "concrete_wall_008_nor.jpg", "concrete_wall_008_rough.jpg", roughness=0.85))
        add("STUCCO_SANTORINI", _pbr("Z6SantoriniWhitePlasterPBR", "painted_plaster_wall_diff.jpg", "painted_plaster_wall_nor.jpg", None, tint=(1.40, 1.39, 1.35), roughness=0.85))
        add("STUCCO_CREAM_ST", _pbr("Z6VistaCreamPlasterPBR", "painted_plaster_wall_diff.jpg", "painted_plaster_wall_nor.jpg", None, tint=(1.36, 1.26, 1.04), roughness=0.86))
        add("ROOF_CLAY_ST", _pbr_local_diff("Z6VistaClayRoofPBR", "z6_roof_clay.jpg", None, None, roughness=0.74, max_dim=256))
        add("ROOF_SLATE_ST", _pbr("Z6NORDarkSlateRoofPBR", "clay_roof_tiles_02_diff.jpg", "clay_roof_tiles_02_nor.jpg", "clay_roof_tiles_02_rough.jpg", tint=(0.42, 0.43, 0.46), roughness=0.76, normal_strength=0.90, max_dim=256))
        add("PICKET_LIGHT", _make_solid("Z6NORNiceGreyPicketFence", (0.70, 0.72, 0.72), roughness=0.72, spec=0.22))
        add("GARAGE_DOOR_ST", _make_local_img("Z6NORGarageDoorSteel", "z6_garage_door_steel.jpg", roughness=0.48, metallic=0.14, spec=0.36))
        add("WIN_NOR", _pbr("Z6NORWindowGlassDark", "painted_plaster_wall_diff.jpg", None, None, tint=(0.055, 0.068, 0.085), roughness=0.16, metallic=0.05, max_dim=64))

        add("LEAF_MASK", upk.make_organic_hedge_foliage_mat("Z6StreetHedgeLeafMask"))
        add("FLOWER_MASK", z6f.make_flowering_shrub_foliage_mat("Z6StreetFlowerLeafMask", png_path=flower_png))
        add("PURPLE_MASK", z6f.make_flowering_shrub_foliage_mat("Z6StreetPurpleLeafMask", png_path=purple_png))

        add("GULLY", _make_local_img("Z6GermanGullyGrate", upk.ensure_gully_grate_jpg(), roughness=0.62, metallic=0.45, spec=0.35))
        add("WOOD_FENCE", _make_local_img("Z6WoodPrivacyFence", "z6_wood_fence.jpg", roughness=0.82, spec=0.18))
        add("LITFASS", _make_local_img("Z6LitfassPosters", "z6_litfass_posters.jpg", roughness=0.62, spec=0.28))
        add("KIOSK_POSTER", _make_local_img("Z6KioskAFramePoster", "z6_kiosk_aframe.jpg", roughness=0.52, spec=0.28))
        add("ENT_DOOR", _make_local_img("Z6PavilionDoorDE", "z6_entrance_door.jpg", roughness=0.44, metallic=0.06, spec=0.36))
        add("SIGNS", _make_local_img("Z6StVOSignsAtlas", "z6_signs_atlas.png", roughness=0.38, spec=0.36, alpha_clip=True))
        add("SIGNS_OPAQUE", _make_local_img("Z6BarrierStripes", "z6_signs_atlas.png", roughness=0.38, spec=0.36, alpha_clip=False))

        add("BOLLARD_DARK", _make_solid("Z6BollardDarkGrey", (0.14, 0.15, 0.17), roughness=0.44, metallic=0.35, spec=0.42))
        add("SIGN_BACK_DARK", _make_solid("Z6SignBackCharcoal", (0.16, 0.17, 0.18), roughness=0.48, metallic=0.42, spec=0.38))
        add("DARK_GLASS", _make_solid("Z6PavilionDarkGlass", (0.010, 0.014, 0.020), roughness=0.18, metallic=0.04, spec=0.14))
        add("CAR_RED", _make_solid("Z6ParkedCarCrimson", (0.58, 0.048, 0.058), roughness=0.20, metallic=0.32, spec=0.65))
        add("CAR_TIRE", _make_solid("Z6CarTireRubber", (0.055, 0.055, 0.060), roughness=0.80, spec=0.16))
        add("FASCIA_DARK", _make_solid("Z6PavilionDarkFascia", (0.11, 0.09, 0.08), roughness=0.58, metallic=0.12, spec=0.30))
        add("BOLLARD_RING", _make_solid("Z6BollardWhiteRing", (0.94, 0.94, 0.92), roughness=0.28, spec=0.55))
        add("BOULDER", _make_solid("Z6GraniteBoulder", (0.28, 0.27, 0.25), roughness=0.88, spec=0.16))
        add("GALV", _make_solid("Z6GalvSteelPole", (0.58, 0.60, 0.63), roughness=0.34, metallic=0.80, spec=0.52))
        add("GALV_POLE_DARK", _make_solid("Z6GalvHighwayMast", (0.34, 0.36, 0.39), roughness=0.40, metallic=0.66, spec=0.44))
        add("RAIL_STEEL", _make_solid("Z6RailVignoleSteel", (0.34, 0.31, 0.29), roughness=0.36, metallic=0.84, spec=0.55))
        add("SLEEPER_CONC", _make_solid("Z6RailSleeperConc", (0.46, 0.45, 0.43), roughness=0.86, spec=0.18))
        add("CATENARY_MAST", _make_solid("Z6CatenarySteelGreenGrey", (0.30, 0.35, 0.33), roughness=0.46, metallic=0.58, spec=0.42))
        add("WIRE_COPPER", _make_solid("Z6CatenaryWireDark", (0.14, 0.15, 0.14), roughness=0.38, metallic=0.78, spec=0.48, cull=False))
        add("LAMP_GLASS", _make_solid("Z6LampDiffuserGlass", (0.88, 0.90, 0.92), roughness=0.20, metallic=0.05, spec=0.62))
        add("CABINET", _make_solid("Z6UtilityCabinetGrey", (0.62, 0.63, 0.61), roughness=0.68, spec=0.22))
        add("BUE_YELLOW", _make_solid("Z6TrackBoxYellow", (0.86, 0.66, 0.08), roughness=0.48, metallic=0.18, spec=0.36))
        add("STRIPE_WHITE", _make_solid("Z6PaintedWhiteLine", (0.92, 0.92, 0.88), roughness=0.72, spec=0.20))
        add("LATTICE", _make_solid("Z6LatticeFenceWood", (0.52, 0.48, 0.42), roughness=0.78, spec=0.20))
        add("SIGNAL_HEAD", _make_solid("Z6TramSignalBlack", (0.05, 0.05, 0.06), roughness=0.40, metallic=0.22, spec=0.44))
        add("SIGNAL_RED", _make_solid("Z6SignalLensRed", (0.48, 0.05, 0.04), roughness=0.16, spec=0.68))
        add("SIGNAL_AMB", _make_solid("Z6SignalLensAmber", (0.54, 0.30, 0.03), roughness=0.16, spec=0.68))
        add("BIN_BROWN", _make_solid("Z6WheelieBinBrown", (0.24, 0.14, 0.08), roughness=0.62, spec=0.28))
        add("BIN_BLUE", _make_solid("Z6WheelieBinBlue", (0.08, 0.24, 0.52), roughness=0.56, spec=0.30))

    return mats, M


# ==============================================================================
# COORDINATE & POLYGON HELPERS
# ==============================================================================
def w2l(wx, wz, wy, anc_x, anc_z, anc_y):
    return Vector((wx - anc_x, -(wz - anc_z), wy - anc_y))


def obb_frame_blender(obb, base_y, anc_x, anc_z, anc_y):
    rad = math.radians(float(obb["yawDeg"]))
    u = Vector((math.cos(rad), -math.sin(rad), 0.0)).normalized()
    n = u.cross(UP).normalized()
    c = w2l(obb["cx"], obb["cz"], base_y, anc_x, anc_z, anc_y)
    return c, u, n, float(obb["length"]), float(obb["width"])


def offset_poly_ccw_blender(poly_xz, delta_m):
    """Outward-offset a polygon whose (wx, -wz) winding is CCW by delta_m metres."""
    if abs(delta_m) < 1e-5 or len(poly_xz) < 3:
        return poly_xz
    n = len(poly_xz)
    bpts = [Vector((p[0], -p[1], 0.0)) for p in poly_xz]
    out = []
    for i in range(n):
        p_prev = bpts[(i - 1) % n]
        p_cur = bpts[i]
        p_next = bpts[(i + 1) % n]
        e0 = (p_cur - p_prev)
        e1 = (p_next - p_cur)
        if e0.length < 1e-4 or e1.length < 1e-4:
            out.append(poly_xz[i])
            continue
        e0.normalize()
        e1.normalize()
        n0 = e0.cross(UP).normalized()
        n1 = e1.cross(UP).normalized()
        bis = n0 + n1
        if bis.length < 1e-3:
            off = n0 * delta_m
        else:
            bis.normalize()
            denom = max(0.45, bis.dot(n0))
            off = bis * (delta_m / denom)
        np_b = p_cur + off
        out.append([round(float(np_b.x), 3), round(float(-np_b.y), 3)])
    return out


def extrude_polygon_box(ab, poly_xz, z_bot, z_top, anc_x, anc_z, anc_y, mat_wall, mat_roof, uv_scale=3.2, parapet_h=0.0, mat_coping=None):
    n = len(poly_xz)
    bot_pts = [w2l(p[0], p[1], z_bot, anc_x, anc_z, anc_y) for p in poly_xz]
    top_pts = [w2l(p[0], p[1], z_top, anc_x, anc_z, anc_y) for p in poly_xz]
    h = z_top - z_bot
    for i in range(n):
        j = (i + 1) % n
        seg_l = (bot_pts[j] - bot_pts[i]).length
        if seg_l < 0.05:
            continue
        ab.add_quad(
            bot_pts[i], bot_pts[j], top_pts[j], top_pts[i],
            [(0.0, 0.0), (seg_l / uv_scale, 0.0), (seg_l / uv_scale, h / uv_scale), (0.0, h / uv_scale)],
            mat_wall,
        )
    roof_z = z_top - (parapet_h * 0.55 if parapet_h > 0.0 else 0.0)
    roof_pts = [w2l(p[0], p[1], roof_z, anc_x, anc_z, anc_y) for p in poly_xz]
    ab.add_poly_cap(roof_pts, mat_roof, flip=False, uv_scale=4.0)
    if parapet_h > 0.0 and mat_coping is not None:
        for i in range(n):
            j = (i + 1) % n
            p0, p1 = top_pts[i], top_pts[j]
            u = p1 - p0
            sl = u.length
            if sl < 0.08:
                continue
            u.normalize()
            nout = u.cross(UP).normalized()
            c_mid = 0.5 * (p0 + p1)
            ab.add_obox(c_mid, u, nout, -0.5 * sl, 0.5 * sl, -0.24, 0.08, 0.0, 0.13, mat_coping, uv=2.0)


def add_pitched_gable_roof(ab, c, u, n, L, W, z_eave, z_ridge, mat_roof, mat_gable, mat_trim, mat_gutter, overhang_e=0.45, overhang_g=0.32, ridge_along_u=True, z_ground_rel=0.0):
    if not ridge_along_u:
        u, n = n, -u
        L, W = W, L
    hl = 0.5 * L
    hw = 0.5 * W
    hl_o = hl + overhang_g
    hw_o = hw + overhang_e
    slope_drop = (z_ridge - z_eave) * (overhang_e / max(hw, 0.5))
    z_ov = z_eave - slope_drop
    slope_len = math.hypot(hw_o, z_ridge - z_ov)

    def pt(x, y, z):
        return c + u * x + n * y + UP * z

    ab.add_quad(
        pt(-hl_o, hw_o, z_ov), pt(hl_o, hw_o, z_ov), pt(hl_o, 0.0, z_ridge), pt(-hl_o, 0.0, z_ridge),
        [(0.0, 0.0), ((2 * hl_o) / 2.2, 0.0), ((2 * hl_o) / 2.2, slope_len / 2.2), (0.0, slope_len / 2.2)],
        mat_roof,
    )
    ab.add_quad(
        pt(hl_o, -hw_o, z_ov), pt(-hl_o, -hw_o, z_ov), pt(-hl_o, 0.0, z_ridge), pt(hl_o, 0.0, z_ridge),
        [(0.0, 0.0), ((2 * hl_o) / 2.2, 0.0), ((2 * hl_o) / 2.2, slope_len / 2.2), (0.0, slope_len / 2.2)],
        mat_roof,
    )
    ab.add_tri(pt(hl, hw, z_eave), pt(hl, -hw, z_eave), pt(hl, 0.0, z_ridge), [(0, 0), (W / 3.0, 0), (hw / 3.0, (z_ridge - z_eave) / 3.0)], mat_gable)
    ab.add_tri(pt(-hl, -hw, z_eave), pt(-hl, hw, z_eave), pt(-hl, 0.0, z_ridge), [(0, 0), (W / 3.0, 0), (hw / 3.0, (z_ridge - z_eave) / 3.0)], mat_gable)

    ab.add_obox(c, u, n, -hl_o, hl_o, -0.11, 0.11, z_ridge - 0.06, z_ridge + 0.14, mat_roof, uv=1.8)
    for sy in (-1.0, 1.0):
        ab.add_obox(c, u, n, -hl_o, hl_o, sy * hw_o - 0.06, sy * hw_o + 0.06, z_ov - 0.16, z_ov + 0.04, mat_trim, uv=2.0)
        y_in, y_out = (hw, hw_o) if sy > 0 else (-hw_o, -hw)
        ab.add_quad(
            pt(-hl_o, y_in, z_ov - 0.12), pt(hl_o, y_in, z_ov - 0.12),
            pt(hl_o, y_out, z_ov - 0.12), pt(-hl_o, y_out, z_ov - 0.12),
            [(0, 0), (1, 0), (1, 1), (0, 1)], mat_trim,
        )
        # Half-round 3D roof gutter + vertical corner downspout (Fallrohr) via ultra_pbr_kit!
        g0 = pt(-hl_o, sy * (hw_o + 0.05), 0.0)
        g1 = pt(hl_o, sy * (hw_o + 0.05), 0.0)
        if sy > 0:
            p_a, p_b = (g1.x, g1.y), (g0.x, g0.y)
        else:
            p_a, p_b = (g0.x, g0.y), (g1.x, g1.y)
        upk.add_gutter_and_downspout(ab.bm, ab.uv, p_a, p_b, c.z + z_ov - 0.04, c.z + z_ground_rel, mat_gutter, downspout_end=1)


def add_gable_dormer(ab, c, u, n, x_pos, y_face, z_base, w_dorm, d_dorm, h_wall, h_peak, mat_wall, mat_roof, mat_trim):
    hw = 0.5 * w_dorm
    ab.add_obox(c, u, n, x_pos - hw, x_pos + hw, y_face - d_dorm, y_face, z_base, z_base + h_wall, mat_wall, uv=3.0)

    def pt(x, y, z):
        return c + u * x + n * y + UP * z

    ab.add_tri(
        pt(x_pos - hw, y_face, z_base + h_wall),
        pt(x_pos + hw, y_face, z_base + h_wall),
        pt(x_pos, y_face, z_base + h_wall + h_peak),
        [(0, 0), (1, 0), (0.5, 1)], mat_wall,
    )
    ov_f = 0.25
    ov_s = 0.22
    z_ov = z_base + h_wall - 0.12
    ab.add_quad(
        pt(x_pos - hw - ov_s, y_face - d_dorm - 0.3, z_ov),
        pt(x_pos - hw - ov_s, y_face + ov_f, z_ov),
        pt(x_pos, y_face + ov_f, z_base + h_wall + h_peak + 0.08),
        pt(x_pos, y_face - d_dorm - 0.3, z_base + h_wall + h_peak + 0.08),
        [(0, 0), (1.5, 0), (1.5, 1.2), (0, 1.2)], mat_roof,
    )
    ab.add_quad(
        pt(x_pos + hw + ov_s, y_face + ov_f, z_ov),
        pt(x_pos + hw + ov_s, y_face - d_dorm - 0.3, z_ov),
        pt(x_pos, y_face - d_dorm - 0.3, z_base + h_wall + h_peak + 0.08),
        pt(x_pos, y_face + ov_f, z_base + h_wall + h_peak + 0.08),
        [(0, 0), (1.5, 0), (1.5, 1.2), (0, 1.2)], mat_roof,
    )
    ab.add_obox(c, u, n, x_pos - hw - ov_s, x_pos + hw + ov_s, y_face + ov_f - 0.08, y_face + ov_f + 0.02, z_ov - 0.08, z_ov + 0.05, mat_trim, uv=2.0)


def add_shutter_window(ab, origin, u_dir, x0, x1, z0, z1, M, seed=101, floor_idx=0, col_idx=0, kind="residential", has_shutter_box=True, frame_key="BRONZE_FRAME", depth=0.15):
    twk.add_tha7_recessed_window(
        ab, origin=origin, u_dir=u_dir, x0=x0, x1=x1, z0=z0, z1=z1,
        win_mat=M["WIN_THA7"], reveal_mat=M[frame_key], sill_mat=M["ALUM_SILL"],
        seed=seed, floor_idx=floor_idx, col_idx=col_idx, kind=kind,
        depth=depth, has_sill=True, mode="surface",
        spandrel_mat=M["SPANDREL"], frame_mat=M[frame_key],
    )
    if has_shutter_box:
        u = Vector((u_dir.x, u_dir.y, 0.0)).normalized()
        n = u.cross(UP).normalized()
        ab.add_obox(origin, u, n, x0 - 0.04, x1 + 0.04, -0.02, 0.08, z1 + 0.02, z1 + 0.24, M["WHITE_TRIM"], uv=2.0)


# ==============================================================================
# HERO 1: GETHSEMANE KIRCHE (1:1 STREET VIEW, step_67_shot_1.png & step_67_shot_2.png!)
# ==============================================================================
def build_gethsemane_kirche(ab, church_polys, ts, anc_x, anc_z, anc_y, M, asph):
    min_gy = min(b["min_ground_y"] for b in church_polys)
    base_y = min(b["ground_y"] for b in church_polys)
    z_skirt = min_gy - SKIRT_DEPTH

    for b in church_polys:
        cx, cz = b["cx"], b["cz"]
        # Outward-expand east sanctuary polygons by +0.16m so unmasked FSB east wing (wx > 571.5)
        # is 100% enveloped inside our 1:1 PBR walls & roof (FSB top = 222.07; base_y+8.62 = 222.46)!
        has_east = any(p[0] > 571.0 for p in b["poly"])
        poly = offset_poly_ccw_blender(b["poly"], 0.16 if has_east else 0.04)

        if 560.0 <= cx <= 567.0 and 221.5 <= cz <= 227.5 and b["area"] < 40.0:
            extrude_polygon_box(
                ab, poly, base_y + 3.25, base_y + 8.50, anc_x, anc_z, anc_y,
                M["STUCCO_WHITE"], M["ROOF_GRAVEL"], uv_scale=3.5, parapet_h=0.30, mat_coping=M["ANTHRACITE"],
            )
            sof_pts = [w2l(p[0], p[1], base_y + 3.25, anc_x, anc_z, anc_y) for p in poly]
            ab.add_poly_cap(sof_pts, M["STUCCO_WHITE"], flip=True, uv_scale=3.0)
            continue

        if 554.0 <= cx <= 570.0 and 203.0 <= cz <= 218.0 and b["h_fsb"] >= 15.0:
            h_wing = 9.45
        elif 553.0 <= cx <= 563.0 and 219.0 <= cz <= 227.0:
            extrude_polygon_box(
                ab, poly, z_skirt, base_y + 3.25, anc_x, anc_z, anc_y,
                M["CHURCH_STONE"], M["ROOF_GRAVEL"], uv_scale=2.6,
            )
            extrude_polygon_box(
                ab, poly, base_y + 3.25, base_y + 8.50, anc_x, anc_z, anc_y,
                M["STUCCO_WHITE"], M["ROOF_GRAVEL"], uv_scale=3.5, parapet_h=0.30, mat_coping=M["ANTHRACITE"],
            )
            continue
        elif has_east or (cx >= 569.0 and cz >= 198.0):
            # East sanctuary wing: z6_b_40 front wall proud at 8.66m; z6_b_35 rear NE flank tight at 8.34m (> 222.07 FSB top)
            h_wing = 8.68 if cz >= 214.0 else 8.34
        else:
            h_wing = 7.65

        extrude_polygon_box(
            ab, poly, z_skirt, base_y + h_wing, anc_x, anc_z, anc_y,
            M["STUCCO_WHITE"], M["ROOF_GRAVEL"], uv_scale=3.5, parapet_h=0.30, mat_coping=M["ANTHRACITE"],
        )

    # Rooftop brushed-bronze sanctuary cross finial on raised central clerestory nave!
    c_top = w2l(564.5, 214.0, base_y + 9.45, anc_x, anc_z, anc_y)
    u_cr = Vector((0.88, 0.47, 0.0)).normalized()
    n_cr = u_cr.cross(UP).normalized()
    ab.add_obox(c_top, u_cr, n_cr, -0.35, 0.35, -0.35, 0.35, -0.10, 0.35, M["PLINTH_CONC"], uv=1.0)
    ab.add_obox(c_top, u_cr, n_cr, -0.07, 0.07, -0.07, 0.07, 0.30, 2.45, M["BRONZE_FRAME"], uv=1.0)
    ab.add_obox(c_top, u_cr, n_cr, -0.58, 0.58, -0.07, 0.07, 1.65, 1.80, M["BRONZE_FRAME"], uv=1.0)

    # SSE Street-Facing Colonnade Arcade + Pale Warm Buff Horizontal-Course Stone Wall + Deep Dark-Mullioned Sanctuary Windows
    p_col0 = w2l(558.96, 228.38, base_y, anc_x, anc_z, anc_y)
    p_col1 = w2l(570.58, 222.20, base_y, anc_x, anc_z, anc_y)
    u_col = (p_col1 - p_col0).normalized()
    n_col = u_col.cross(UP).normalized()
    col_len = (p_col1 - p_col0).length

    # Crisp square white colonnade piers + deep colonnade ceiling soffit casting real shadow overhang
    ab.add_obox(p_col0, u_col, n_col, -0.15, col_len + 0.15, -2.45, 0.10, 3.24, 3.42, M["STUCCO_WHITE"], uv=3.0, skip_bottom=False)
    for px in [0.34, 4.42, 8.55, col_len - 0.34]:
        ab.add_obox(p_col0, u_col, n_col, px - 0.27, px + 0.27, -0.54, 0.08, -SKIRT_DEPTH, 3.30, M["STUCCO_WHITE"], uv=3.0)
        ab.add_obox(p_col0, u_col, n_col, px - 0.29, px + 0.29, -0.56, 0.10, -SKIRT_DEPTH, 0.24, M["PLINTH_CONC"], uv=2.0)

    p_rec0 = w2l(557.84, 226.22, base_y, anc_x, anc_z, anc_y)
    ab.add_obox(p_rec0, u_col, n_col, -0.45, col_len + 0.35, -0.35, 0.08, -SKIRT_DEPTH, 3.26, M["CHURCH_STONE"], uv=2.4)
    for w_idx, (wx0, wx1) in enumerate([(1.35, 3.35), (5.35, 7.55), (9.55, 11.75)]):
        twk.add_tha7_recessed_window(
            ab, origin=p_rec0 + n_col * 0.09, u_dir=u_col, x0=wx0, x1=wx1, z0=0.38, z1=2.06,
            win_mat=M["WIN_THA7"], reveal_mat=M["BRONZE_FRAME"], sill_mat=M["ALUM_SILL"],
            seed=701 + w_idx, floor_idx=0, col_idx=w_idx, kind="office",
            depth=0.18, has_sill=True, mode="surface", spandrel_mat=M["SPANDREL"], frame_mat=M["BRONZE_FRAME"],
        )

    # White tubular entrance handrail along colonnade step ramp (step_67_shot_2!)
    hr_orig = p_col0 + n_col * 0.42
    for hx in (8.9, 10.6, 12.3):
        ab.add_cylinder(hr_orig + u_col * hx - UP * 0.15, 0.025, 1.05, M["WHITE_TRIM"], segs=6)
    ab.add_obox(hr_orig, u_col, n_col, 8.85, 12.35, -0.025, 0.025, 0.86, 0.91, M["WHITE_TRIM"], uv=1.0)
    ab.add_obox(hr_orig, u_col, n_col, 8.85, 12.35, -0.02, 0.02, 0.46, 0.50, M["WHITE_TRIM"], uv=1.0)

    # West Church Entrance Porch + Narrow Full-Height Vertical Mullioned Window Left of Sanctuary Window!
    p_wp0 = w2l(552.92, 228.84, base_y, anc_x, anc_z, anc_y)
    u_wp = (p_col0 - p_wp0).normalized()
    n_wp = u_wp.cross(UP).normalized()
    wp_len = (p_col0 - p_wp0).length
    ab.add_obox(p_wp0, u_wp, n_wp, 0.0, wp_len, -2.50, 0.06, 3.25, 8.50, M["STUCCO_WHITE"], uv=3.5)
    ab.add_obox(p_wp0, u_wp, n_wp, -0.04, wp_len + 0.04, -2.55, 0.10, 8.50, 8.64, M["ANTHRACITE"], uv=2.0)
    ab.add_obox(p_wp0, u_wp, n_wp, 0.15, 0.72, -0.56, 0.06, -SKIRT_DEPTH, 3.30, M["STUCCO_WHITE"], uv=3.0)
    ab.add_obox(p_wp0 - n_wp * 2.10, u_wp, n_wp, 1.35, 3.85, -0.10, 0.08, 0.0, 2.75, M["ENT_DOOR"], uv=2.5)
    ab.add_sign_board(p_wp0 + u_wp * 0.95 + n_wp * 0.28, u_wp, 2.05, 0.58, 0.58, Z6_SIGN_UVS["church_cross"], M["ANTHRACITE"], M["SIGNS"], M["ANTHRACITE"])
    lx0, lx1, lz0, lz1 = wp_len - 1.95, wp_len - 0.55, 3.68, 7.82
    twk.add_tha7_recessed_window(
        ab, origin=p_wp0 + n_wp * 0.07, u_dir=u_wp, x0=lx0, x1=lx1, z0=lz0, z1=lz1,
        win_mat=M["WIN_THA7"], reveal_mat=M["BRONZE_FRAME"], sill_mat=M["ALUM_SILL"],
        seed=710, floor_idx=1, col_idx=0, kind="office",
        depth=0.16, has_sill=True, mode="surface", frame_mat=M["BRONZE_FRAME"], n_bays_x=1, n_bays_z=1,
    )
    for lmr in (0.0, 0.33, 0.67, 1.0):
        lmz = lz0 + (lz1 - lz0) * lmr
        ab.add_obox(p_wp0 + n_wp * 0.07, u_wp, n_wp, lx0 - 0.05, lx1 + 0.05, -0.02, 0.14, lmz - 0.045, lmz + 0.045, M["BRONZE_FRAME"], uv=1.0)
    ab.add_obox(p_wp0 + n_wp * 0.07, u_wp, n_wp, 0.5 * (lx0 + lx1) - 0.035, 0.5 * (lx0 + lx1) + 0.035, -0.02, 0.12, lz0, lz1, M["BRONZE_FRAME"], uv=1.0)

    # Upper Sanctuary Multi-Pane Glass Curtain Window Grid (1+4+1 columns x 4 rows in deep charcoal-bronze!)
    fa_orig = p_col0 + n_col * 0.08
    gx0, gx1, gz0, gz1 = 0.62, 7.12, 3.68, 7.82
    twk.add_tha7_recessed_window(
        ab, origin=fa_orig, u_dir=u_col, x0=gx0, x1=gx1, z0=gz0, z1=gz1,
        win_mat=M["WIN_THA7"], reveal_mat=M["BRONZE_FRAME"], sill_mat=M["ALUM_SILL"],
        seed=720, floor_idx=1, col_idx=1, kind="office",
        depth=0.18, has_sill=True, mode="surface", frame_mat=M["BRONZE_FRAME"], n_bays_x=1, n_bays_z=1,
    )
    # Bold outer & major structural vertical mullions (Left 1.25m | Center 4.00m | Right 1.25m)
    for mx, hw_m, dp_m in [
        (gx0, 0.075, 0.18),
        (gx0 + 1.25, 0.070, 0.18),
        (gx1 - 1.25, 0.070, 0.18),
        (gx1, 0.075, 0.18),
        (gx0 + 1.25 + 1.00, 0.038, 0.13),
        (gx0 + 1.25 + 2.00, 0.042, 0.14),
        (gx0 + 1.25 + 3.00, 0.038, 0.13),
    ]:
        ab.add_obox(fa_orig, u_col, n_col, mx - hw_m, mx + hw_m, -0.02, dp_m, gz0 - 0.04, gz1 + 0.04, M["BRONZE_FRAME"], uv=1.0)
    # Horizontal charcoal-bronze transoms matching step_67_shot_1 & step_67_shot_2 1:1
    for t_frac, hh_t in [(0.0, 0.065), (0.24, 0.048), (0.58, 0.052), (0.82, 0.045), (1.0, 0.065)]:
        mz = gz0 + (gz1 - gz0) * t_frac
        ab.add_obox(fa_orig, u_col, n_col, gx0 - 0.07, gx1 + 0.07, -0.02, 0.16, mz - hh_t, mz + hh_t, M["BRONZE_FRAME"], uv=1.0)

    # TWO COMPACT SEPARATE 2x2 Dark-Framed Casement Windows separated by white stucco wall pier over Pier 3 (compare_01 left!)
    ez0, ez1 = 4.72, 6.64
    for w2_idx, (wx_a, wx_b) in enumerate([(8.18, 9.76), (10.98, 12.56)]):
        twk.add_tha7_recessed_window(
            ab, origin=fa_orig, u_dir=u_col, x0=wx_a, x1=wx_b, z0=ez0, z1=ez1,
            win_mat=M["WIN_THA7"], reveal_mat=M["BRONZE_FRAME"], sill_mat=M["ALUM_SILL"],
            seed=730 + w2_idx, floor_idx=1, col_idx=4 + w2_idx, kind="office",
            depth=0.16, has_sill=True, mode="surface", frame_mat=M["BRONZE_FRAME"], n_bays_x=1, n_bays_z=1,
        )
        for bx_f in (wx_a, 0.5 * (wx_a + wx_b), wx_b):
            ab.add_obox(fa_orig, u_col, n_col, bx_f - 0.048, bx_f + 0.048, -0.02, 0.13, ez0 - 0.04, ez1 + 0.04, M["BRONZE_FRAME"], uv=1.0)
        for bz_f in (ez0, 0.5 * (ez0 + ez1), ez1):
            ab.add_obox(fa_orig, u_col, n_col, wx_a - 0.048, wx_b + 0.048, -0.02, 0.13, bz_f - 0.045, bz_f + 0.045, M["BRONZE_FRAME"], uv=1.0)

    # Rainwater downspout between colonnade and east wing (step_67_shot_2!)
    upk.add_gutter_and_downspout(ab.bm, ab.uv, (p_col0.x, p_col0.y), (p_col1.x, p_col1.y), p_col1.z + 8.45, p_col1.z - 0.2, M["ALUM_SILL"], downspout_end=1)

    # East Sanctuary Wing facing THA / RD Corner (z6_b_40: (571.00, 220.50) -> (581.54, 214.84), length ~11.98m)
    # Place origin +0.20m outside raw FSB wall so depth=0.14 never dips inside unmasked FSB!
    p_ec0 = w2l(571.00, 220.50, base_y, anc_x, anc_z, anc_y)
    p_ec1 = w2l(581.54, 214.84, base_y, anc_x, anc_z, anc_y)
    u_ec = (p_ec1 - p_ec0).normalized()
    n_ec = u_ec.cross(UP).normalized()
    ec_len = (p_ec1 - p_ec0).length
    ec_orig = p_ec0 + n_ec * 0.20

    # Full-height crisp warm-white plaster facade cladding + low concrete plinth on east wing (step_67_shot_2!)
    ab.add_obox(ec_orig, u_ec, n_ec, -0.18, ec_len + 0.12, -0.06, 0.04, -0.45, 0.34, M["PLINTH_CONC"], uv=2.2)
    ab.add_obox(ec_orig, u_ec, n_ec, -0.18, ec_len + 0.12, -0.06, 0.03, 0.34, 8.66, M["STUCCO_WHITE"], uv=3.4)
    ab.add_obox(ec_orig, u_ec, n_ec, -0.22, ec_len + 0.16, -0.10, 0.12, 8.54, 8.70, M["ANTHRACITE"], uv=2.0)

    # Tall vertical recessed plaster relief frame on left of east wing (x = 0.84 .. 1.98m, behind utility box in step_67_shot_2 — NO white residential mullions!)
    ab.add_obox(ec_orig, u_ec, n_ec, 0.84, 1.98, 0.02, 0.09, 3.32, 7.36, M["BRONZE_FRAME"], uv=1.0)
    ab.add_obox(ec_orig, u_ec, n_ec, 0.91, 1.91, 0.03, 0.11, 3.39, 7.29, M["STUCCO_WHITE"], uv=2.8)

    # Sculpted 3D white modernist buttress fins (deeply anchored, stepped outer blade + shoulder wedge)
    # + 4 compact deep-set recessed square upper clerestory windows (step_67_shot_2 1:1!)
    buttress_xs = [3.35, 6.25, 9.15]
    for si, bx_c in enumerate(buttress_xs):
        # Main sloped white blade: wide buried foot (1.42m projection) tapering to crisp vertical fin at roof frieze
        fx0, fx1 = bx_c - 0.29, bx_c + 0.29
        b_bl = ec_orig + u_ec * fx0 - UP * 0.95
        b_br = ec_orig + u_ec * fx1 - UP * 0.95
        f_bl = b_bl + n_ec * 1.40
        f_br = b_br + n_ec * 1.40
        b_tl = ec_orig + u_ec * fx0 + UP * 7.72
        b_tr = ec_orig + u_ec * fx1 + UP * 7.72
        f_tl = b_tl + n_ec * 0.05
        f_tr = b_tr + n_ec * 0.05
        ab.add_quad(f_bl, f_br, f_tr, f_tl, [(0, 0), (0.35, 0), (0.35, 2.2), (0, 2.2)], M["STUCCO_WHITE"])
        ab.add_quad(b_bl, f_bl, f_tl, b_tl, [(0, 0), (0.45, 0), (0.05, 2.2), (0, 2.2)], M["STUCCO_WHITE"])
        ab.add_quad(f_br, b_br, b_tr, f_tr, [(0, 0), (0.45, 0), (0.05, 2.2), (0, 2.2)], M["STUCCO_WHITE"])
        ab.add_quad(f_tl, f_tr, b_tr, b_tl, [(0, 0), (0.3, 0), (0.3, 0.3), (0, 0.3)], M["ALUM_SILL"])
        # Sculpted step shoulder: wider low triangular plinth cheek projecting 1.68m at base, 0 at 3.3m
        sh_x0, sh_x1 = bx_c - 0.46, bx_c + 0.46
        s_bl = ec_orig + u_ec * sh_x0 - UP * 0.95
        s_br = ec_orig + u_ec * sh_x1 - UP * 0.95
        s_fl = s_bl + n_ec * 1.66
        s_fr = s_br + n_ec * 1.66
        s_tl = ec_orig + u_ec * sh_x0 + UP * 3.30
        s_tr = ec_orig + u_ec * sh_x1 + UP * 3.30
        s_ftl = s_tl + n_ec * 0.02
        s_ftr = s_tr + n_ec * 0.02
        ab.add_quad(s_fl, s_fr, s_ftr, s_ftl, [(0, 0), (0.30, 0), (0.30, 1.4), (0, 1.4)], M["STUCCO_WHITE"])
        ab.add_quad(s_bl, s_fl, s_ftl, s_tl, [(0, 0), (0.38, 0), (0.04, 1.5), (0, 1.5)], M["STUCCO_WHITE"])
        ab.add_quad(s_fr, s_br, s_tr, s_ftr, [(0, 0), (0.38, 0), (0.04, 1.5), (0, 1.5)], M["STUCCO_WHITE"])
        ab.add_quad(s_ftl, s_ftr, s_tr, s_tl, [(0, 0), (0.3, 0), (0.3, 0.3), (0, 0.3)], M["ALUM_SILL"])
        # Vertical shadow reveal slit beside each buttress fin
        ab.add_obox(ec_orig, u_ec, n_ec, fx1 + 0.02, fx1 + 0.22, 0.02, 0.07, 0.55, 6.20, M["SPANDREL"], uv=1.0)

    # 4 Compact Square Upper Recessed Clerestory Windows in upper frieze (z = 6.50 .. 7.36m)
    clerestory_xs = [2.52, 4.80, 7.70, 10.48]
    for si, cx_w in enumerate(clerestory_xs):
        if cx_w + 0.40 <= ec_len + 0.05:
            twk.add_tha7_recessed_window(
                ab, origin=ec_orig + n_ec * 0.03, u_dir=u_ec, x0=cx_w - 0.36, x1=cx_w + 0.36, z0=6.50, z1=7.36,
                win_mat=M["WIN_THA7"], reveal_mat=M["BRONZE_FRAME"], sill_mat=M["ALUM_SILL"],
                seed=750 + si, floor_idx=2, col_idx=si, kind="bath",
                depth=0.16, has_sill=True, mode="surface", frame_mat=M["BRONZE_FRAME"], n_bays_x=1, n_bays_z=1,
            )
            # Crisp dark charcoal-bronze outer perimeter frame hiding white PVC sub-frame!
            for bx_cl in (cx_w - 0.36, cx_w + 0.36):
                ab.add_obox(ec_orig + n_ec * 0.03, u_ec, n_ec, bx_cl - 0.05, bx_cl + 0.05, -0.02, 0.14, 6.46, 7.40, M["BRONZE_FRAME"], uv=1.0)
            for bz_cl in (6.50, 7.36):
                ab.add_obox(ec_orig + n_ec * 0.03, u_ec, n_ec, cx_w - 0.40, cx_w + 0.40, -0.02, 0.14, bz_cl - 0.05, bz_cl + 0.05, M["BRONZE_FRAME"], uv=1.0)
    # Corner zinc rainwater downspout at east corner (581.54, 214.84)
    upk.add_gutter_and_downspout(ab.bm, ab.uv, (p_ec0.x, p_ec0.y), (p_ec1.x, p_ec1.y), p_ec1.z + 8.52, p_ec1.z - 0.25, M["ALUM_SILL"], downspout_end=1)

    # NE Sanctuary Flank facing Rudolf-Diesel-Strasse (+0.20m proud of raw FSB wall)
    p_ne0 = w2l(582.74, 210.92, base_y, anc_x, anc_z, anc_y)
    p_ne1 = w2l(577.72, 201.88, base_y, anc_x, anc_z, anc_y)
    u_ne = (p_ne1 - p_ne0).normalized()
    n_ne = u_ne.cross(UP).normalized()
    ne_len = (p_ne1 - p_ne0).length
    ne_orig = p_ne0 + n_ne * 0.20
    for si in range(3):
        sx = 1.35 + si * 2.85
        if sx + 1.35 > ne_len:
            continue
        twk.add_tha7_recessed_window(
            ab, origin=ne_orig, u_dir=u_ne, x0=sx, x1=sx + 1.25, z0=4.65, z1=7.25,
            win_mat=M["WIN_THA7"], reveal_mat=M["BRONZE_FRAME"], sill_mat=M["ALUM_SILL"],
            seed=760 + si, floor_idx=1, col_idx=si, kind="office",
            depth=0.12, has_sill=True, mode="surface", frame_mat=M["BRONZE_FRAME"],
        )
    cross_c = ne_orig + u_ne * (ne_len - 1.15)
    ab.add_obox(cross_c, u_ne, n_ne, -0.10, 0.10, 0.0, 0.18, 3.55, 6.55, M["BRONZE_FRAME"], uv=1.0)
    ab.add_obox(cross_c, u_ne, n_ne, -0.78, 0.78, 0.0, 0.18, 5.30, 5.50, M["BRONZE_FRAME"], uv=1.0)

    # ------------------------------------------------------------------
    # 1:1 Street View additions (wave4_final8_gaps/step_66_shot_1_mz39_geths_0.png):
    #   - Square tiered concrete bell tower with open cross cut-out on top (east/south-east corner, x=588.5 z=209.5)
    #   - Light-brick low gable garage + timber retaining planter on west/left along THA (west of forecourt)
    # ------------------------------------------------------------------
    gy_tw = ts.surface_y(588.5, 209.5, mode="max_ground")
    c_tw = w2l(588.5, 209.5, gy_tw, anc_x, anc_z, anc_y)
    u_tw = Vector((0.88, -0.47, 0.0)).normalized()
    n_tw = u_tw.cross(UP).normalized()
    tw_h1, tw_h2, tw_h3 = 10.6, 13.4, 16.2
    tw_w = 1.85
    # Three tapered concrete stages (tiered cube with 0.38m setback ledge at each stage)
    ab.add_obox(c_tw, u_tw, n_tw, -tw_w, tw_w, -tw_w, tw_w, -SKIRT_DEPTH, tw_h1, M["PLINTH_CONC"], uv=3.2)
    ab.add_obox(c_tw, u_tw, n_tw, -tw_w + 0.38, tw_w - 0.38, -tw_w + 0.38, tw_w - 0.38, tw_h1, tw_h2, M["PLINTH_CONC"], uv=3.2)
    ab.add_obox(c_tw, u_tw, n_tw, -tw_w + 0.76, tw_w - 0.76, -tw_w + 0.76, tw_w - 0.76, tw_h2, tw_h3, M["PLINTH_CONC"], uv=3.2)
    # Concrete ledge copings on each tier
    for h_led, w_led in ((tw_h1, tw_w), (tw_h2, tw_w - 0.38), (tw_h3, tw_w - 0.76)):
        ab.add_obox(c_tw, u_tw, n_tw, -w_led + 0.0, w_led + 0.0, -w_led, w_led, h_led - 0.12, h_led + 0.06, M["PLINTH_CONC"], uv=2.0)
    # Bell chamber tall dark-recessed paired louver openings on 4 sides of top tier (h = tw_h2+0.9 .. tw_h3-0.9)
    w_t3 = tw_w - 0.76
    for side_i, (fu_t, fn_t) in enumerate([(u_tw, n_tw), (-u_tw, -n_tw), (n_tw, -u_tw), (-n_tw, u_tw)]):
        o_t = c_tw + fn_t * (w_t3 - 0.04)
        for x_lo in (-0.52, 0.16):
            ab.add_obox(o_t, fu_t, fn_t, x_lo, x_lo + 0.36, -0.04, 0.05, tw_h2 + 0.85, tw_h3 - 0.85, M["ANTHRACITE"], uv=1.0)
        # small bronze cross relief on west-facing middle stage
        if side_i == 1:
            ab.add_obox(c_tw + fn_t * (tw_w - 0.38 + 0.02), fu_t, fn_t, -0.09, 0.09, 0.0, 0.06, 7.1, 9.0, M["BRONZE_FRAME"], uv=1.0)
            ab.add_obox(c_tw + fn_t * (tw_w - 0.38 + 0.02), fu_t, fn_t, -0.42, 0.42, 0.0, 0.06, 7.9, 8.08, M["BRONZE_FRAME"], uv=1.0)
    # Top crown open cross cut-out: 4 concrete corner piers + lintel frame forming a literal open "+" cross opening on top!
    top_base = tw_h3
    pier_len = 0.52
    top_half = w_t3
    for sx_p in (-1.0, 1.0):
        for sy_p in (-1.0, 1.0):
            px_c = c_tw + u_tw * (sx_p * (top_half - 0.5 * pier_len)) + n_tw * (sy_p * (top_half - 0.5 * pier_len))
            ab.add_obox(px_c, u_tw, n_tw, -0.5 * pier_len, 0.5 * pier_len, -0.5 * pier_len, 0.5 * pier_len, top_base, top_base + 1.75, M["STUCCO_WHITE"], uv=2.4)
    # Crossbar frame: 2 perpendicular beams spanning across the corner piers making the open cross arms clearly readable
    ab.add_obox(c_tw, u_tw, n_tw, -top_half - 0.05, top_half + 0.05, -0.44, 0.44, top_base + 1.05, top_base + 1.55, M["STUCCO_WHITE"], uv=2.4)
    ab.add_obox(c_tw, u_tw, n_tw, -0.44, 0.44, -top_half - 0.05, top_half + 0.05, top_base + 1.05, top_base + 1.55, M["STUCCO_WHITE"], uv=2.4)

    # Light-brick low gable garage (west/left along THA, clear of road & church polygons)
    gx_g, gz_g = 562.2, 231.3
    gy_g = ts.surface_y(gx_g, gz_g, mode="max_ground")
    u_g = Vector((math.cos(math.radians(-27.0)), -math.sin(math.radians(-27.0)), 0.0)).normalized()
    n_g = u_g.cross(UP).normalized()
    c_g = w2l(gx_g, gz_g, gy_g, anc_x, anc_z, anc_y)
    L_g, W_g = 6.4, 3.35
    ab.add_obox(c_g, u_g, n_g, -0.5 * L_g, 0.5 * L_g, -0.5 * W_g, 0.5 * W_g, -SKIRT_DEPTH, 2.92, M["CHURCH_STONE"], uv=3.0)
    add_pitched_gable_roof(
        ab, c_g, u_g, n_g, L_g, W_g, 2.92, 4.62,
        M["ROOF_CLAY"], M["STUCCO_WHITE"], M["ANTHRACITE"], M["ALUM_SILL"],
        overhang_e=0.40, overhang_g=0.32, ridge_along_u=True, z_ground_rel=-0.15,
    )
    ab.add_quad(
        c_g + n_g * (0.5 * W_g + 0.02) + u_g * -1.05 + UP * 0.02,
        c_g + n_g * (0.5 * W_g + 0.02) + u_g * 1.05 + UP * 0.02,
        c_g + n_g * (0.5 * W_g + 0.02) + u_g * 1.05 + UP * 2.28,
        c_g + n_g * (0.5 * W_g + 0.02) + u_g * -1.05 + UP * 2.28,
        [(0, 0), (1, 0), (1, 1), (0, 1)], M["GARAGE_DOOR"],
    )
    # Timber retaining planter along THA slope behind garage (parallel to road, west of forecourt)
    px_pl, pz_pl = 556.4, 229.9
    gy_pl = ts.surface_y(px_pl, pz_pl, mode="max_ground")
    u_pl = Vector((math.cos(math.radians(-27.0)), -math.sin(math.radians(-27.0)), 0.0)).normalized()
    n_pl = u_pl.cross(UP).normalized()
    c_pl = w2l(px_pl, pz_pl, gy_pl, anc_x, anc_z, anc_y)
    L_pl, W_pl = 5.6, 1.15
    ab.add_obox(c_pl, u_pl, n_pl, -0.5 * L_pl, 0.5 * L_pl, -0.5 * W_pl, 0.5 * W_pl, -SKIRT_DEPTH, 0.62, M["WOOD_FENCE"], uv=1.6)
    ab.add_obox(c_pl, u_pl, n_pl, -0.5 * L_pl - 0.04, 0.5 * L_pl + 0.04, -0.5 * W_pl - 0.04, 0.5 * W_pl + 0.04, 0.62, 0.70, M["PLINTH_CONC"], uv=1.2)

    # Organic alphaMode='MASK' Formhecke hedges & flowering shrubs framing Gethsemane forecourt!
    z6f.add_organic_trimmed_hedge_z6(
        ab, (549.5, 230.2), (556.8, 229.4), ts, anc_x, anc_z, anc_y,
        M["LEAF_MASK"], asph=asph, width=0.88, height=0.95, seed=771,
    )
    z6f.add_organic_shrub_dome_z6(
        ab, 571.6, 221.8, 1.15, 0.85, 0.72, ts, anc_x, anc_z, anc_y,
        M["FLOWER_MASK"], asph=asph, seed=772,
    )


# ==============================================================================
# HERO 2: GETHSEMANE PARISH HALL
# ==============================================================================
def build_parish_hall(ab, b, anc_x, anc_z, anc_y, M):
    base_y = b["ground_y"]
    z_skirt = b["min_ground_y"] - SKIRT_DEPTH
    c, u, n, L, W = obb_frame_blender(b["obb"], base_y, anc_x, anc_z, anc_y)
    h = 6.85
    ab.add_obox(c, u, n, -0.5 * L, 0.5 * L, -0.5 * W, 0.5 * W, z_skirt - base_y, 0.65, M["CHURCH_STONE"], uv=2.5)
    ab.add_obox(c, u, n, -0.5 * L, 0.5 * L, -0.5 * W, 0.5 * W, 0.65, h, M["STUCCO_WHITE"], uv=3.4)
    ab.add_obox(c, u, n, -0.5 * L - 0.10, 0.5 * L + 0.10, -0.5 * W - 0.10, 0.5 * W + 0.10, h, h + 0.22, M["ANTHRACITE"], uv=2.0)
    ab.add_obox(c, u, n, -0.5 * L, 0.5 * L, -0.5 * W, 0.5 * W, h - 0.04, h + 0.08, M["ROOF_GRAVEL"], uv=3.5)

    for side_idx, (fu, fn, fl, fw) in enumerate([(u, n, L, W), (-u, -n, L, W), (n, -u, W, L), (-n, u, W, L)]):
        orig = c + fn * (0.5 * fw + 0.01)
        n_bays = max(2, int(fl / 3.2))
        step = fl / n_bays
        for bi in range(n_bays):
            xc = -0.5 * fl + (bi + 0.5) * step
            for flr in range(2):
                zb = 1.05 + flr * 2.95
                if side_idx == 0 and flr == 0 and bi == n_bays // 2:
                    ab.add_obox(orig, fu, fn, xc - 0.90, xc + 0.90, -0.02, 0.06, 0.0, 2.35, M["ENT_DOOR"], uv=2.5)
                else:
                    add_shutter_window(ab, orig, fu, xc - 0.80, xc + 0.80, zb, zb + 1.45, M, seed=810 + side_idx * 17 + bi, floor_idx=flr, col_idx=bi, kind="office", has_shutter_box=False)


# ==============================================================================
# HERO 3: THEODOR-HEUSS-ALLEE #51-59 (step_67_shot_3.png & step_67_shot_4.png!)
# ==============================================================================
def _add_chamfered_balcony_tub(ab, orig, u_dir, n_out, bx0, bx1, depth, z_floor, h_parapet, M, seed=1, add_flowers=True):
    """
    Deeply cantilevered weathered-grey solid precast concrete balcony tub (step_67_shot_3 & step_67_shot_4!)
    with chamfered front corners, solid concrete parapet, dark coping rim, and trailing organic plants.
    """
    ch = min(0.34, 0.22 * (bx1 - bx0))
    t_wall = 0.13
    z_bot = z_floor - 0.22
    z_top = z_floor + h_parapet

    def pt(x, y, z):
        return orig + u_dir * x + n_out * y + UP * z

    # Outer 6-point chamfered polygon (CCW from below/above)
    ring_out = [
        (bx0, -0.04),
        (bx0, depth - ch),
        (bx0 + ch, depth),
        (bx1 - ch, depth),
        (bx1, depth - ch),
        (bx1, -0.04),
    ]
    ring_in = [
        (bx0 + t_wall, 0.0),
        (bx0 + t_wall, depth - ch - t_wall * 0.6),
        (bx0 + ch + t_wall * 0.6, depth - t_wall),
        (bx1 - ch - t_wall * 0.6, depth - t_wall),
        (bx1 - t_wall, depth - ch - t_wall * 0.6),
        (bx1 - t_wall, 0.0),
    ]
    # Cantilevered soffit underside + interior floor
    ab.add_poly_cap([pt(x, y, z_bot) for x, y in ring_out], M["BALC_CONC"], flip=True, uv_scale=2.2)
    ab.add_poly_cap([pt(x, y, z_floor) for x, y in ring_in], M["BALC_CONC"], flip=False, uv_scale=2.2)
    # Exterior solid concrete tub faces + top parapet rim + inner parapet faces
    for idx_e in range(len(ring_out) - 1):
        xa, ya = ring_out[idx_e]
        xb, yb = ring_out[idx_e + 1]
        xia, yia = ring_in[idx_e]
        xib, yib = ring_in[idx_e + 1]
        sl = max(0.05, math.hypot(xb - xa, yb - ya))
        ab.add_quad(
            pt(xa, ya, z_bot), pt(xb, yb, z_bot), pt(xb, yb, z_top), pt(xa, ya, z_top),
            [(0, 0), (sl / 2.2, 0), (sl / 2.2, (z_top - z_bot) / 2.2), (0, (z_top - z_bot) / 2.2)],
            M["BALC_CONC"],
        )
        ab.add_quad(
            pt(xib, yib, z_floor), pt(xia, yia, z_floor), pt(xia, yia, z_top), pt(xib, yib, z_top),
            [(0, 0), (sl / 2.2, 0), (sl / 2.2, h_parapet / 2.2), (0, h_parapet / 2.2)],
            M["BALC_CONC"],
        )
        ab.add_quad(
            pt(xa, ya, z_top), pt(xb, yb, z_top), pt(xib, yib, z_top), pt(xia, yia, z_top),
            [(0, 0), (sl / 1.5, 0), (sl / 1.5, 0.15), (0, 0.15)],
            M["ALUM_SILL"],
        )

    if add_flowers and (bx1 - bx0) >= 1.6:
        ab.add_obox(orig, u_dir, n_out, bx0 + ch + 0.10, bx1 - ch - 0.10, depth - 0.08, depth + 0.12, z_top - 0.18, z_top + 0.04, M["PLANTER_TERRA"], uv=1.0)
        for p_i in range(4):
            tx = (bx0 + ch + 0.22) + (bx1 - bx0 - 2 * ch - 0.44) * (p_i / 3.0)
            pc = pt(tx, depth + 0.06, z_top + 0.10)
            hs = 0.25
            cu_p = (u_dir * 0.90 + n_out * 0.20).normalized()
            cv_p = (UP * 0.78 - n_out * 0.62).normalized()
            fmat = M["LEAF_MASK"] if (seed + p_i) % 2 == 0 else M["FLOWER_MASK"]
            ab.add_quad(pc - cu_p * hs - cv_p * hs, pc + cu_p * hs - cv_p * hs, pc + cu_p * hs + cv_p * hs, pc - cu_p * hs + cv_p * hs, [(0, 0), (1, 0), (1, 1), (0, 1)], fmat)


def _add_single_dark_window(ab, orig, u_dir, xc, hw, z0, z1, M, seed=1, flr=0, col=0, half_shutter=False):
    """Surface-mounted 3D recessed dark-framed residential window w/ deep charcoal-blue glass & grey Rollladen (step_67_shot_4 1:1!).
    NOTE: orig sits at +0.01m outside the uncut STUCCO_YELLOW wall, so all glass & frames MUST stay at n >= +0.008m (never negative behind wall!)."""
    u = Vector((u_dir.x, u_dir.y, 0.0)).normalized()
    n = u.cross(UP).normalized()
    # Projecting 9.5cm dark charcoal-bronze outer reveal box + overhanging metal sill
    ab.add_obox(orig, u, n, xc - hw, xc - hw + 0.065, -0.015, 0.095, z0, z1, M["BRONZE_FRAME"], uv=1.0)
    ab.add_obox(orig, u, n, xc + hw - 0.065, xc + hw, -0.015, 0.095, z0, z1, M["BRONZE_FRAME"], uv=1.0)
    ab.add_obox(orig, u, n, xc - hw, xc + hw, -0.015, 0.095, z1 - 0.065, z1, M["BRONZE_FRAME"], uv=1.0)
    ab.add_obox(orig, u, n, xc - hw - 0.03, xc + hw + 0.03, -0.015, 0.135, z0 - 0.04, z0 + 0.03, M["ALUM_SILL"], uv=1.0)
    # High-contrast deep charcoal-blue window pane strictly IN FRONT OF uncut stucco wall (n = +0.008 .. +0.026)!
    ab.add_obox(orig, u, n, xc - hw + 0.055, xc + hw - 0.055, 0.008, 0.026, z0 + 0.025, z1 - 0.055, M["WIN_DARK_BLUE"], uv=1.0)
    # Thin crisp inner casement sash border + central vertical mullion + horizontal transom (recessed glass mullions)
    for fx_i in (xc - hw + 0.085, xc + hw - 0.085):
        ab.add_obox(orig, u, n, fx_i - 0.022, fx_i + 0.022, 0.020, 0.042, z0 + 0.025, z1 - 0.055, M["ANTHRACITE"], uv=1.0)
    ab.add_obox(orig, u, n, xc - 0.026, xc + 0.026, 0.022, 0.048, z0 + 0.025, z1 - 0.055, M["ANTHRACITE"], uv=1.0)
    z_tr = z0 + 0.66 * (z1 - z0)
    ab.add_obox(orig, u, n, xc - hw + 0.055, xc + hw - 0.055, 0.022, 0.044, z_tr - 0.022, z_tr + 0.022, M["ANTHRACITE"], uv=1.0)
    ab.add_obox(orig, u, n, xc - hw + 0.06, xc + hw - 0.06, 0.020, 0.040, z0 + 0.025, z0 + 0.065, M["ANTHRACITE"], uv=1.0)
    # Light-grey Rollladen shutter header box & optional partially lowered blind (strictly in front of glass at n = +0.026 .. +0.054!)
    ab.add_obox(orig, u, n, xc - hw + 0.06, xc + hw - 0.06, 0.026, 0.056, z1 - 0.18, z1 - 0.05, M["SHUTTER_GREY"], uv=1.0)
    if half_shutter:
        z_mid = z0 + 0.42 * (z1 - z0)
        ab.add_obox(orig, u, n, xc - hw + 0.065, xc + hw - 0.065, 0.026, 0.048, z_mid, z1 - 0.05, M["SHUTTER_GREY"], uv=0.8)


def build_tha_51_59_unit(ab, b, idx, anc_x, anc_z, anc_y, M):
    base_y = b["ground_y"]
    z_skirt = b["min_ground_y"] - SKIRT_DEPTH
    c, u, n, L, W = obb_frame_blender(b["obb"], base_y, anc_x, anc_z, anc_y)
    # +u points NNE toward Theodor-Heuss-Allee; +n points WNW toward higher house numbers
    if u.y < 0.0:
        u = -u
        n = -n

    # Staggered plan & roofline matching step_67_shot_4.png 1:1 (idx is east_rank sorted from east #51 to west #59!):
    #   idx == 1 (#53, foreground left, cx=533.1): proud NNE yellow block + left concrete balcony tubs + dark-framed square windows!
    #   idx == 2 (#55, center link wing, cx=528.1): recessed -0.95m in -u with EAVE-FACING DARK SLATE PITCHED ROOF (ridge_along_u=False!)
    #                                               over 2 boldly cantilevered solid-concrete balcony tubs overflowing with greenery!
    #   idx == 3 (#57, right gable wing, cx=521.2): proud pointed yellow-ochre NNE gable (ridge_along_u=True!) with cantilevered
    #                                               solid-concrete balcony tub directly under the pointed yellow gable peak!
    #   idx == 4 (#59, far west wing, cx=514.4): recessed -1.85m south w/ dark-slate eave roof so 0 extra yellow gable juts right of #57!
    is_eave_wing = (idx in (2, 4))
    if idx == 2:
        c = c - u * 0.95
        h_eave = 8.40
        h_ridge = 10.65
        roof_mat = M["ROOF_SLATE"]
    elif idx == 4:
        c = c - u * 1.85
        h_eave = 8.05
        h_ridge = 10.10
        roof_mat = M["ROOF_SLATE"]
    else:
        if idx in (1, 3):
            c = c + u * 0.40
        h_eave = 9.10
        h_ridge = 12.08
        roof_mat = M["ROOF_CLAY"] if idx == 3 else M["ROOF_SLATE"]

    # Sub-grade plinth buried inside the green embankment berm so pale sunny ochre plaster reaches down into the shrubs!
    ab.add_obox(c, u, n, -0.5 * L, 0.5 * L, -0.5 * W, 0.5 * W, z_skirt - base_y, 0.22, M["PLINTH_CONC"], uv=2.4)
    ab.add_obox(c, u, n, -0.5 * L, 0.5 * L, -0.5 * W, 0.5 * W, 0.22, h_eave, M["STUCCO_YELLOW"], uv=3.4)

    add_pitched_gable_roof(
        ab, c, u, n, L, W, h_eave, h_ridge,
        roof_mat, M["STUCCO_YELLOW"], M["ANTHRACITE"], M["ALUM_SILL"],
        overhang_e=0.45, overhang_g=0.38, ridge_along_u=(not is_eave_wing), z_ground_rel=-0.20,
    )

    # Stepped dark slate-tiled pitched stair-link roof connecting staggered adjacent pavilions!
    if idx in (0, 1, 2):
        c_link = c + n * (0.48 * W) - u * (0.12 * L)
        ab.add_obox(c_link, u, n, -2.55, 2.55, -0.55, 1.55, z_skirt - base_y, 7.95, M["STUCCO_YELLOW"], uv=3.2)
        add_pitched_gable_roof(
            ab, c_link, u, n, 5.10, 2.35, 7.95, 9.45,
            M["ROOF_SLATE"], M["STUCCO_YELLOW"], M["ANTHRACITE"], M["ALUM_SILL"],
            overhang_e=0.32, overhang_g=0.25, ridge_along_u=False, z_ground_rel=-0.20,
        )

    u_eave_n = -n   # points ESE (left in compare_04) -> -u_eave_n points WNW (right in compare_04)
    n_out_n = u     # points NNE toward Theodor-Heuss-Allee!
    orig_n = c + n_out_n * (0.5 * L + 0.01)

    if is_eave_wing:
        # Center recessed dark-slate-roofed wing (#55 / #59):
        # Two flanking windows at -0.28W and +0.30W; central cantilevered concrete balcony tub clearly BETWEEN
        # them (horizontally disjoint from both window openings & mullions!).
        for flr in range(3):
            zb = 1.02 + flr * 2.56
            xw_l, xw_r, hw_w = -0.28 * W, 0.30 * W, 0.54
            if flr >= 1:
                bx0, bx1 = xw_l + hw_w + 0.16, xw_r - hw_w - 0.16
                _add_chamfered_balcony_tub(ab, orig_n, u_eave_n, n_out_n, bx0, bx1, 1.68, zb, 1.04, M, seed=idx * 7 + flr)
                _add_single_dark_window(ab, orig_n, u_eave_n, xw_l, hw_w, zb + 0.10, zb + 2.04, M, seed=530 + idx, flr=flr, col=0)
                _add_single_dark_window(ab, orig_n, u_eave_n, xw_r, hw_w, zb + 0.10, zb + 2.04, M, seed=540 + idx, flr=flr, col=1)
            else:
                _add_single_dark_window(ab, orig_n, u_eave_n, xw_l, hw_w, zb + 0.26, zb + 1.42, M, seed=530 + idx, flr=flr, col=0)
                _add_single_dark_window(ab, orig_n, u_eave_n, xw_r, hw_w, zb + 0.26, zb + 1.42, M, seed=540 + idx, flr=flr, col=1)
    else:
        # Pointed yellow-ochre gable pavilions (#51 idx=0, #53 idx=1, #57 idx=3):
        # Two square recessed dark-framed glass windows at -0.31W & +0.29W; the deeply cantilevered concrete
        # balcony tub sits cleanly BETWEEN them (strictly outside both window opening rectangles!).
        for flr in range(3):
            zb = 1.05 + flr * 2.66
            xwl, xwr, hwl, hwr = -0.31 * W, 0.29 * W, 0.52, 0.60
            if flr >= 1:
                bx0, bx1 = xwl + hwl + 0.18, xwr - hwr - 0.18
                _add_chamfered_balcony_tub(ab, orig_n, u_eave_n, n_out_n, bx0, bx1, 1.64, zb, 1.04, M, seed=idx * 7 + flr)
                _add_single_dark_window(ab, orig_n, u_eave_n, xwl, hwl, zb + 0.10, zb + 1.98, M, seed=540 + idx, flr=flr, col=1, half_shutter=(idx == 1 and flr == 1))
                _add_single_dark_window(ab, orig_n, u_eave_n, xwr, hwr, zb + 0.10, zb + 1.98, M, seed=530 + idx, flr=flr, col=0)
            else:
                _add_single_dark_window(ab, orig_n, u_eave_n, xwl, hwl, zb + 0.28, zb + 1.46, M, seed=540 + idx, flr=flr, col=1, half_shutter=(idx == 1 and flr == 0))
                _add_single_dark_window(ab, orig_n, u_eave_n, xwr, hwr, zb + 0.28, zb + 1.46, M, seed=530 + idx, flr=flr, col=0)

        # Top attic (DG) pointed yellow gable peak:
        # #57 (idx == 3): twin narrow flanking balconies leave the central attic window & mullions 100% clear!
        zb_dg = 9.04
        if idx == 3:
            _add_chamfered_balcony_tub(ab, orig_n, u_eave_n, n_out_n, -1.58, -0.82, 1.58, zb_dg, 1.02, M, seed=90 + idx)
            _add_chamfered_balcony_tub(ab, orig_n, u_eave_n, n_out_n, 0.82, 1.58, 1.58, zb_dg, 1.02, M, seed=99 + idx)
            _add_single_dark_window(ab, orig_n, u_eave_n, 0.0, 0.66, zb_dg + 0.08, zb_dg + 1.84, M, seed=550 + idx, flr=3, col=0)
        else:
            _add_single_dark_window(ab, orig_n, u_eave_n, -0.78, 0.52, zb_dg + 0.12, zb_dg + 1.24, M, seed=551 + idx, flr=3, col=0)
            _add_single_dark_window(ab, orig_n, u_eave_n, +0.78, 0.52, zb_dg + 0.12, zb_dg + 1.24, M, seed=552 + idx, flr=3, col=1, half_shutter=True)

    # Exposed ENE & WNW stepped side walls (visible in 3/4 oblique perspective in step_67_shot_3 & step_67_shot_4!)
    for s_sgn, su in ((-1.0, u), (+1.0, -u)):
        sn = n * s_sgn
        orig_side = c + sn * (0.5 * W + 0.01)
        for flr in range(3):
            zb = 1.32 + flr * 2.66
            _add_single_dark_window(ab, orig_side, su, -2.25, 0.54, zb, zb + 1.18, M, seed=580 + idx * 3 + flr, flr=flr, col=0, half_shutter=(flr == 2))
            _add_single_dark_window(ab, orig_side, su, +1.85, 0.54, zb, zb + 1.18, M, seed=590 + idx * 3 + flr, flr=flr, col=1)

    # Rear SSW courtyard facade
    u_eave_s = n
    n_out_s = -u
    orig_s = c + n_out_s * (0.5 * L + 0.01)
    for flr in range(3):
        zb = 1.08 + flr * 2.66
        _add_single_dark_window(ab, orig_s, u_eave_s, -0.24 * W, 0.58, zb + 0.25, zb + 1.45, M, seed=560 + idx, flr=flr, col=0)
        _add_single_dark_window(ab, orig_s, u_eave_s, +0.24 * W, 0.58, zb + 0.25, zb + 1.45, M, seed=570 + idx, flr=flr, col=1)

    ab.add_obox(c, u, n, -0.65, 0.22, 0.15 * W, 0.15 * W + 0.68, h_ridge - 0.5, h_ridge + 0.85, M["KLINKER"], uv=1.5)
    ab.add_obox(c, u, n, -0.71, 0.28, 0.15 * W - 0.05, 0.15 * W + 0.73, h_ridge + 0.85, h_ridge + 0.93, M["PLINTH_CONC"], uv=1.0)


# ==============================================================================
# HERO 4: LINDENHOF 3.5-STORY CURVED BLOCK (Lindenhof 3 + RD #17-21, step_55_shot_1/4!)
# ==============================================================================
def build_lindenhof_rd17_21_block(ab, wings, ts, anc_x, anc_z, anc_y, M, asph):
    """
    Forensic 1:1 builder for Lindenhof 3 + Rudolf-Diesel-Strasse #17-21 (step_55_shot_1 & step_55_shot_4!):
      - Unifies z6_b_53 + z6_b_54 (+ z6_b_52) into ONE crisp bright-white 3-story RD #17 north wing
        with ridge running NNW-SSE parallel to Rudolf-Diesel-Strasse (eliminating the 12m blank internal gable!),
        asymmetric half-hipped terracotta roof on left half of NNE facade + 3 floors of horizontal dark-framed
        window pairs, and pointed bright-white stairwell gable risalit + glass/zinc canopy + double entrance
        doors on right half of NNE facade!
      - Aligns z6_b_51 ridge East-West seamlessly into z6_b_31 (Lindenhof 3) so 0 blank gable faces north!
    """
    built_rd17_north = False
    for idx, b in enumerate(wings):
        cx, cz, area = b["cx"], b["cz"], b["area"]
        base_y = b["ground_y"]
        z_skirt = b["min_ground_y"] - SKIRT_DEPTH
        c, u, n, L, W = obb_frame_blender(b["obb"], base_y, anc_x, anc_z, anc_y)

        # Unify z6_b_52 (4.5m2 stairwell projection), z6_b_53 (cx=544.15, cz=155.51) and z6_b_54 (cx=545.90, cz=161.31)
        # into ONE single 1:1 RD #17 north pavilion!
        if 541.5 <= cx <= 548.0 and 151.0 <= cz <= 162.5:
            if built_rd17_north:
                continue
            built_rd17_north = True

            # Unified RD #17 north wing recessed WSW at (543.85, 157.85), W_rd = 8.20m (matching real .fsb z6_b_53 cx=544.15, width=7.05m!),
            # so z6_b_48 turns 90 deg back away from the street right past its glass entrance canopy (ZERO blank wall on right of compare_03!)
            rad_rd = math.radians(67.8)
            u_rd = Vector((math.cos(rad_rd), -math.sin(rad_rd), 0.0)).normalized()  # SSE
            g_out = -u_rd                                                           # NNE (toward plaza/camera!)
            g_lat = UP.cross(g_out).normalized()                                    # WNW (+g_lat = right in compare_03, -g_lat = left/street!)
            c_rd = w2l(543.85, 157.85, base_y, anc_x, anc_z, anc_y)
            L_rd = 11.40   # NNW-SSE length seamlessly meeting z6_b_48 courtyard corner
            W_rd = 8.20    # WNW-ESE width genuinely set back ~6m WSW behind z6_b_48's front wall!
            h_eave = 9.95
            h_ridge = 13.45

            # Crisp bright warm-white plaster walls + olive-grey concrete plinth (step_55_shot_4!)
            ab.add_obox(c_rd, u_rd, g_lat, -0.5 * L_rd, 0.5 * L_rd, -0.5 * W_rd, 0.5 * W_rd, z_skirt - base_y, 0.56, M["PLINTH_CONC"], uv=3.0)
            ab.add_obox(c_rd, u_rd, g_lat, -0.5 * L_rd, 0.5 * L_rd, -0.5 * W_rd, 0.5 * W_rd, 0.56, h_eave, M["STUCCO_WHITE"], uv=3.5)

            # Asymmetric half-hipped (Krueppelwalmdach / hipped NNE slope) terracotta clay-tile roof along u_rd!
            hl = 0.5 * L_rd
            hw = 0.5 * W_rd
            ov_e = 0.44
            ov_n = 0.42
            z_ov = h_eave - 0.22
            hip_inset = 3.25  # ridge stops 3.25m back from NNE eave so left half of NNE roof slopes down toward camera!

            def pt_r(x_u, y_lat, z_h):
                return c_rd + u_rd * x_u + g_lat * y_lat + UP * z_h

            # East (street-facing, y = -hw) & West (courtyard, y = +hw) main clay-tile slopes
            ab.add_quad(
                pt_r(-hl - ov_n, -hw - ov_e, z_ov), pt_r(hl + 0.2, -hw - ov_e, z_ov),
                pt_r(hl + 0.2, 0.0, h_ridge), pt_r(-hl + hip_inset, 0.0, h_ridge),
                [(0, 0), (5.6, 0), (5.6, 2.8), (1.4, 2.8)], M["ROOF_CLAY"],
            )
            ab.add_quad(
                pt_r(hl + 0.2, hw + ov_e, z_ov), pt_r(-hl - ov_n, hw + ov_e, z_ov),
                pt_r(-hl + hip_inset, 0.0, h_ridge), pt_r(hl + 0.2, 0.0, h_ridge),
                [(0, 0), (5.6, 0), (4.2, 2.8), (0, 2.8)], M["ROOF_CLAY"],
            )
            # NNE hipped clay-tile roof slope facing camera (step_55_shot_4 top-right terracotta roof!)
            ab.add_tri(
                pt_r(-hl - ov_n, hw + ov_e, z_ov), pt_r(-hl - ov_n, -hw - ov_e, z_ov), pt_r(-hl + hip_inset, 0.0, h_ridge),
                [(0, 0), (4.8, 0), (2.4, 2.4)], M["ROOF_CLAY"],
            )
            # Dark fascia + gutters along NNE & ENE eaves
            ab.add_obox(c_rd, g_lat, g_out, -hw - ov_e, hw + ov_e, hl + ov_n - 0.08, hl + ov_n + 0.04, z_ov - 0.14, z_ov + 0.04, M["ANTHRACITE"], uv=2.0)
            ab.add_obox(c_rd, u_rd, -g_lat, -hl - ov_n, hl + 0.2, hw + ov_e - 0.08, hw + ov_e + 0.04, z_ov - 0.14, z_ov + 0.04, M["ANTHRACITE"], uv=2.0)
            p_g0 = pt_r(-hl - ov_n, -hw - ov_e, 0.0)
            p_g1 = pt_r(-hl - ov_n, hw + ov_e, 0.0)
            upk.add_gutter_and_downspout(ab.bm, ab.uv, (p_g1.x, p_g1.y), (p_g0.x, p_g0.y), c_rd.z + z_ov - 0.03, c_rd.z - 0.20, M["ALUM_SILL"], downspout_end=1)

            # NNE HERO FACADE (g_orig):
            #   Left half (-4.6 .. +0.3m): 3 floors of sleek horizontal pairs of dark-framed windows w/ grey Rollladen!
            #   Right half (+0.7 .. +4.1m): pointed white stairwell gable risalit + sloped glass/zinc canopy + double glass doors!
            g_orig = c_rd + g_out * (hl + 0.02)
            for flr in range(3):
                zb = 1.36 + flr * 2.74
                # Left wide horizontal ribbon window (-4.30 .. -2.18) framed in dark bronze (no thick white vertical bars!)
                twk.add_tha7_recessed_window(
                    ab, origin=g_orig, u_dir=g_lat, x0=-4.30, x1=-2.18, z0=zb, z1=zb + 0.80,
                    win_mat=M["WIN_THA7"], reveal_mat=M["BRONZE_FRAME"], sill_mat=M["ALUM_SILL"],
                    seed=611 + flr, floor_idx=flr, col_idx=0, kind="bath",
                    depth=0.16, has_sill=True, mode="surface", frame_mat=M["BRONZE_FRAME"], n_bays_x=1, n_bays_z=1,
                )
                for mx_w in (-4.30, -3.24, -2.18):
                    ab.add_obox(g_orig, g_lat, g_out, mx_w - 0.04, mx_w + 0.04, -0.14, 0.02, zb - 0.02, zb + 0.82, M["BRONZE_FRAME"], uv=1.0)
                ab.add_obox(g_orig, g_lat, g_out, -4.28, -2.20, -0.13, -0.02, zb + 0.70, zb + 0.86, M["SHUTTER_GREY"], uv=1.0)
                if flr == 0:
                    ab.add_obox(g_orig, g_lat, g_out, -4.26, -3.26, -0.14, -0.08, zb + 0.28, zb + 0.78, M["SHUTTER_GREY"], uv=0.8)
                # Right adjacent compact horizontal ribbon window (-1.92 .. -0.62)
                twk.add_tha7_recessed_window(
                    ab, origin=g_orig, u_dir=g_lat, x0=-1.92, x1=-0.62, z0=zb + 0.12, z1=zb + 0.80,
                    win_mat=M["WIN_THA7"], reveal_mat=M["BRONZE_FRAME"], sill_mat=M["ALUM_SILL"],
                    seed=621 + flr, floor_idx=flr, col_idx=1, kind="bath",
                    depth=0.16, has_sill=True, mode="surface", frame_mat=M["BRONZE_FRAME"], n_bays_x=1, n_bays_z=1,
                )
                for mx_w2 in (-1.92, -0.62):
                    ab.add_obox(g_orig, g_lat, g_out, mx_w2 - 0.04, mx_w2 + 0.04, -0.14, 0.02, zb + 0.10, zb + 0.82, M["BRONZE_FRAME"], uv=1.0)
                ab.add_obox(g_orig, g_lat, g_out, -1.90, -0.64, -0.13, -0.02, zb + 0.70, zb + 0.86, M["SHUTTER_GREY"], uv=1.0)

            # Right half (+0.80 .. +3.96, centered at sx_r = +2.38): Prominent pointed white stairwell gable risalit!
            sx_r = 2.38
            ab.add_obox(g_orig, g_lat, g_out, sx_r - 1.60, sx_r + 1.60, -0.15, 0.58, z_skirt - base_y, h_eave + 0.20, M["STUCCO_WHITE"], uv=3.2)
            add_gable_dormer(ab, c_rd, g_lat, g_out, sx_r, hl + 0.60, h_eave - 0.10, 3.36, 4.10, 0.36, h_ridge - h_eave + 0.58, M["STUCCO_WHITE"], M["ROOF_CLAY"], M["ANTHRACITE"])

            sh_orig = g_orig + g_lat * sx_r + g_out * 0.59
            ab.add_obox(sh_orig, g_lat, g_out, -1.16, 1.16, -0.04, 0.08, 0.0, 2.54, M["ENT_DOOR"], uv=2.5)
            p_bl = sh_orig - g_lat * 1.55 + UP * 3.04
            p_br = sh_orig + g_lat * 1.55 + UP * 3.04
            p_fl = sh_orig - g_lat * 1.55 + g_out * 1.46 + UP * 2.60
            p_fr = sh_orig + g_lat * 1.55 + g_out * 1.46 + UP * 2.60
            ab.add_quad(p_fl, p_fr, p_br, p_bl, [(0, 0), (1, 0), (1, 1), (0, 1)], M["CANOPY_DARK"])
            ab.add_obox(sh_orig, g_lat, g_out, -1.58, 1.58, 1.38, 1.48, 2.53, 2.63, M["ANTHRACITE"], uv=1.0)
            for r_x in np.linspace(-1.42, 1.42, 7):
                ab.add_tube_between(sh_orig + g_lat * float(r_x) + UP * 3.05, sh_orig + g_lat * float(r_x) + g_out * 1.46 + UP * 2.61, 0.018, M["ANTHRACITE"], segs=4)
            ab.add_obox(sh_orig, g_lat, g_out, -1.60, 1.60, 0.0, 3.15, -0.22, 0.04, M["PAVER_GREY"], uv=2.0)
            ab.add_cylinder(sh_orig + g_lat * 0.58 + g_out * 1.72 - UP * 0.15, 0.065, 1.12, M["ANTHRACITE"], segs=8)

            # Tall dark-framed vertical stairwell glazing shaft rising right into the pointed gable peak!
            wx_s0, wx_s1 = -0.80, 0.80
            for st_flr in range(3):
                za = 3.18 + st_flr * 2.40
                ab.add_obox(sh_orig, g_lat, g_out, wx_s0 - 0.05, wx_s1 + 0.05, -0.02, 0.06, za, za + 0.44, M["SPANDREL"], uv=1.0)
                twk.add_tha7_recessed_window(
                    ab, origin=sh_orig, u_dir=g_lat, x0=wx_s0, x1=wx_s1, z0=za + 0.44, z1=za + 2.36,
                    win_mat=M["WIN_THA7"], reveal_mat=M["BRONZE_FRAME"], sill_mat=M["ALUM_SILL"],
                    seed=601 + st_flr, floor_idx=st_flr, col_idx=0, kind="stairwell",
                    depth=0.15, has_sill=False, mode="surface", spandrel_mat=M["SPANDREL"], frame_mat=M["BRONZE_FRAME"],
                )
            z_ap_b, z_ap_m, z_ap_t = 10.38, 11.75, 13.28
            twk.add_tha7_recessed_window(
                ab, origin=sh_orig, u_dir=g_lat, x0=wx_s0, x1=wx_s1, z0=z_ap_b, z1=z_ap_m,
                win_mat=M["WIN_THA7"], reveal_mat=M["BRONZE_FRAME"], sill_mat=M["ALUM_SILL"],
                seed=605, floor_idx=3, col_idx=0, kind="stairwell",
                depth=0.15, has_sill=False, mode="surface", spandrel_mat=M["SPANDREL"], frame_mat=M["BRONZE_FRAME"],
            )
            p_al = sh_orig + g_lat * wx_s0 + g_out * 0.03 + UP * z_ap_m
            p_ar = sh_orig + g_lat * wx_s1 + g_out * 0.03 + UP * z_ap_m
            p_at = sh_orig + g_out * 0.03 + UP * z_ap_t
            ab.add_tri(p_al, p_ar, p_at, [(0.05, 0.55), (0.20, 0.55), (0.125, 0.92)], M["WIN_THA7"])
            for mx_s in (wx_s0, 0.0, wx_s1):
                z_top_m = z_ap_t if abs(mx_s) < 0.01 else z_ap_m
                ab.add_obox(sh_orig, g_lat, g_out, mx_s - 0.055, mx_s + 0.055, -0.02, 0.12, 3.16, z_top_m, M["BRONZE_FRAME"], uv=1.0)
            ab.add_tube_between(p_al + g_out * 0.05, p_at + g_out * 0.05, 0.055, M["BRONZE_FRAME"], segs=4)
            ab.add_tube_between(p_ar + g_out * 0.05, p_at + g_out * 0.05, 0.055, M["BRONZE_FRAME"], segs=4)

            # ENE side facade facing Rudolf-Diesel-Strasse: MUST use u_dir = g_out (-u_rd) so g_out.cross(UP) = -g_lat points OUTWARD!
            e_orig = c_rd - g_lat * (hw + 0.01)
            for flr in range(3):
                zb = 1.32 + flr * 2.74
                for wi, xc_e in enumerate([-3.2, 0.0, 3.2]):
                    add_shutter_window(ab, e_orig, g_out, xc_e - 0.95, xc_e + 0.95, zb, zb + 1.08, M, seed=635 + wi, floor_idx=flr, col_idx=wi)

            # Lush ~1.52m clipped green Formhecke hedge running continuously across the RD #17 front & street lawn!
            z6f.add_organic_hedge_polyline_z6(
                ab, [(567.8, 148.6), (553.2, 152.2)],
                ts, anc_x, anc_z, anc_y, M["LEAF_MASK"], asph=asph,
                width=1.00, height=1.48, seed=689, leaf_card_size=0.54,
            )
            z6f.add_organic_hedge_polyline_z6(
                ab, [(554.5, 154.5), (558.4, 166.5)],
                ts, anc_x, anc_z, anc_y, M["LEAF_MASK"], asph=asph,
                width=0.98, height=1.50, seed=691, leaf_card_size=0.54,
            )
            continue

        if area < 28.0:
            if 529.0 <= cx <= 534.0 and 144.0 <= cz <= 150.5:
                h_c = 3.25
                extrude_polygon_box(ab, b["poly"], z_skirt, base_y + h_c, anc_x, anc_z, anc_y, M["STUCCO_WHITE"], M["ROOF_GRAVEL"], uv_scale=3.4, parapet_h=0.22, mat_coping=M["ANTHRACITE"])
            elif area < 15.0:
                h_c = 3.15
                extrude_polygon_box(ab, b["poly"], z_skirt, base_y + h_c, anc_x, anc_z, anc_y, M["STUCCO_WHITE"], M["ROOF_GRAVEL"], uv_scale=3.4, parapet_h=0.20, mat_coping=M["ANTHRACITE"])
            else:
                h_c = 9.85
                extrude_polygon_box(ab, b["poly"], z_skirt, base_y + h_c, anc_x, anc_z, anc_y, M["STUCCO_WHITE"], M["ROOF_CLAY"], uv_scale=3.4, parapet_h=0.18, mat_coping=M["ANTHRACITE"])
            continue

        h_eave = 9.95
        h_ridge = 13.45

        # Recess z6_b_51 (cx~538.5, cz~155.3) 5.2m south behind RD #17's right stairwell corner so RD #17 turns cleanly 90 deg back
        # right past its glass entrance canopy (eliminating the blank 3-story white wall at x_screen=91..100% in compare_03!)
        is_ew_link = (535.0 <= cx <= 541.5 and 151.0 <= cz <= 159.5 and area < 75.0)
        if is_ew_link:
            u, n = n, -u
            L, W = W, L
            c = c + Vector((0.0, -5.20, 0.0))
            h_eave = 8.65
            h_ridge = 11.45

        ab.add_obox(c, u, n, -0.5 * L, 0.5 * L, -0.5 * W, 0.5 * W, z_skirt - base_y, 0.56, M["PLINTH_CONC"], uv=3.0)
        ab.add_obox(c, u, n, -0.5 * L, 0.5 * L, -0.5 * W, 0.5 * W, 0.56, h_eave, M["STUCCO_WHITE"], uv=3.6)

        add_pitched_gable_roof(
            ab, c, u, n, L, W, h_eave, h_ridge,
            M["ROOF_CLAY"], M["STUCCO_WHITE"], M["ANTHRACITE"], M["ALUM_SILL"],
            overhang_e=0.44, overhang_g=0.22, ridge_along_u=True, z_ground_rel=-0.20,
        )

        if cx < 541.5:
            target_dir = Vector((0.08, 1.0, 0.0)).normalized()
        else:
            target_dir = Vector((0.92, 0.38, 0.0)).normalized()
        if n.dot(target_dir) < 0.0:
            u, n = -u, -n

        front_orig = c + n * (0.5 * W + 0.01)
        back_orig = c - n * (0.5 * W + 0.01)

        is_hero_wing = (area >= 95.0)
        if is_hero_wing:
            # Place stairwell + gable peak + glass entrance canopy near the RIGHT (+u / NNW) corner on z6_b_48 (545<=cx<=551, 164<=cz<=173)
            # so the building turns 90 deg back right past the entrance canopy (eliminating the right-side blank wall in compare_03 1:1!)
            if cx < 536.0:
                sx = 0.24 * L
            elif 545.0 <= cx <= 551.5 and 164.0 <= cz <= 173.0:
                sx = 0.26 * L
            else:
                sx = 0.0
            ab.add_obox(front_orig, u, n, sx - 1.55, sx + 1.55, -0.10, 0.16, 0.0, h_eave + 0.05, M["STUCCO_WHITE"], uv=3.4)
            add_gable_dormer(ab, c, u, n, sx, 0.5 * W + 0.16, h_eave - 0.10, 3.22, 2.8, 0.45, 2.38, M["STUCCO_WHITE"], M["ROOF_CLAY"], M["ANTHRACITE"])

            ab.add_obox(front_orig, u, n, sx - 1.15, sx + 1.15, 0.10, 0.22, 0.0, 2.55, M["ENT_DOOR"], uv=2.6)
            c_can = front_orig + u * sx + n * 0.16
            p_bl = c_can - u * 1.48 + UP * 2.98
            p_br = c_can + u * 1.48 + UP * 2.98
            p_fl = c_can - u * 1.48 + n * 1.40 + UP * 2.62
            p_fr = c_can + u * 1.48 + n * 1.40 + UP * 2.62
            ab.add_quad(p_fl, p_fr, p_br, p_bl, [(0, 0), (1, 0), (1, 1), (0, 1)], M["CANOPY_DARK"])
            ab.add_obox(c_can, u, n, -1.49, 1.49, 1.34, 1.44, 2.56, 2.65, M["ANTHRACITE"], uv=1.0)
            for s_side in (-1.34, 1.34):
                ab.add_obox(c_can, u, n, s_side - 0.03, s_side + 0.03, 0.0, 1.34, 2.56, 2.64, M["ANTHRACITE"], uv=1.0)
            # Dark modern mailbox & bollard post beside entrance door (step_55_shot_1/4!)
            ab.add_cylinder(c_can + u * 1.15 + n * 1.55 - UP * 0.15, 0.06, 1.12, M["ANTHRACITE"], segs=8)

            sh_orig = front_orig + n * 0.17
            for st_flr in range(3):
                za = 3.35 + st_flr * 2.70
                ab.add_obox(sh_orig, u, n, sx - 0.80, sx + 0.80, -0.02, 0.04, za, za + 0.72, M["SPANDREL"], uv=1.0)
                twk.add_tha7_recessed_window(
                    ab, origin=sh_orig, u_dir=u, x0=sx - 0.78, x1=sx + 0.78, z0=za + 0.72, z1=za + 2.52,
                    win_mat=M["WIN_THA7"], reveal_mat=M["BRONZE_FRAME"], sill_mat=M["ALUM_SILL"],
                    seed=610 + idx * 10 + st_flr, floor_idx=st_flr, col_idx=0, kind="stairwell",
                    depth=0.14, has_sill=False, mode="surface", spandrel_mat=M["SPANDREL"], frame_mat=M["BRONZE_FRAME"],
                )
            ab.add_tri(
                sh_orig + u * (sx - 0.72) + n * 0.03 + UP * 11.42,
                sh_orig + u * (sx + 0.72) + n * 0.03 + UP * 11.42,
                sh_orig + u * sx + n * 0.03 + UP * 12.30,
                [(0.05, 0.55), (0.20, 0.55), (0.125, 0.92)], M["WIN_THA7"],
            )

            win_xs = []
            x_cur = -0.44 * L
            while x_cur + 2.2 <= 0.44 * L:
                xm = x_cur + 1.1
                if abs(xm - sx) > 2.35:
                    win_xs.append((x_cur, x_cur + 2.15))
                x_cur += 2.75
            if sx > 2.0 and win_xs and (sx - 1.70) - win_xs[-1][1] >= 1.15:
                win_xs.append((win_xs[-1][1] + 0.42, sx - 1.72))
            for flr in range(3):
                zb = 1.45 + flr * 2.80
                for wi, (wa, wb) in enumerate(win_xs):
                    add_shutter_window(ab, front_orig, u, wa, wb, zb, zb + 1.18, M, seed=620 + idx * 13 + wi, floor_idx=flr, col_idx=wi)

            # Organic alphaMode='MASK' trimmed Formhecke hedge framing the entrance lawn (NO green box!)
            hp0_b = front_orig + u * (-0.46 * L) + n * 2.25
            hp1_b = front_orig + u * (sx - 1.75) + n * 2.25
            z6f.add_organic_trimmed_hedge_z6(
                ab, (anc_x + hp0_b.x, anc_z - hp0_b.y), (anc_x + hp1_b.x, anc_z - hp1_b.y),
                ts, anc_x, anc_z, anc_y, M["LEAF_MASK"], asph=asph,
                width=0.88, height=1.28, seed=680 + idx,
            )
            ab.add_obox(front_orig, u, n, sx - 1.45, sx + 1.45, 0.0, 2.85, -0.22, 0.04, M["PAVER_GREY"], uv=2.0)
        else:
            nb = max(1, int(L / 3.4))
            step = L / nb
            for flr in range(3):
                zb = 1.45 + flr * 2.80
                for wi in range(nb):
                    xc = -0.5 * L + (wi + 0.5) * step
                    hw_w = min(1.05, 0.34 * step)
                    add_shutter_window(ab, front_orig, u, xc - hw_w, xc + hw_w, zb, zb + 1.20, M, seed=640 + idx * 9 + wi, floor_idx=flr, col_idx=wi)

        nb_b = max(2, int(L / 3.8))
        step_b = L / nb_b
        for flr in range(3):
            zb = 1.35 + flr * 2.80
            for wi in range(nb_b):
                xc = -0.5 * L + (wi + 0.5) * step_b
                if flr >= 1 and wi % 2 == 0 and step_b >= 2.8:
                    ab.add_obox(back_orig, -u, -n, xc - 1.25, xc + 1.25, -0.05, 1.25, zb - 0.20, zb, M["BALC_CONC"], uv=2.5)
                    ab.add_obox(back_orig, -u, -n, xc - 1.25, xc + 1.25, 1.13, 1.25, zb, zb + 0.96, M["BALC_CONC"], uv=2.5)
                    add_shutter_window(ab, back_orig, -u, xc - 0.95, xc + 0.95, zb, zb + 2.0, M, seed=660 + idx * 7 + wi, floor_idx=flr, col_idx=wi, kind="balcony", has_shutter_box=False)
                else:
                    add_shutter_window(ab, back_orig, -u, xc - 0.85, xc + 0.85, zb, zb + 1.25, M, seed=670 + idx * 7 + wi, floor_idx=flr, col_idx=wi)

        # Also populate BOTH +u and -u end/flank walls with 3 storeys of dark-framed horizontal windows (n.cross(UP)=+u, (-n).cross(UP)=-u -> 100% outward!)
        for s_end, (eu_s, en_s) in enumerate([(n, u), (-n, -u)]):
            end_orig = c + en_s * (0.5 * L + 0.01)
            nb_e = max(1, int(W / 3.6))
            step_e = W / nb_e
            for flr in range(3):
                zb_e = 1.38 + flr * 2.65
                if zb_e + 1.15 > h_eave:
                    break
                for wi_e in range(nb_e):
                    xc_e = -0.5 * W + (wi_e + 0.5) * step_e
                    hw_e = min(0.95, 0.34 * step_e)
                    add_shutter_window(ab, end_orig, eu_s, xc_e - hw_e, xc_e + hw_e, zb_e, zb_e + 0.92, M, seed=690 + idx * 11 + s_end * 3 + wi_e, floor_idx=flr, col_idx=wi_e)


# ==============================================================================
# HERO 5 & 6: RD #11-15 BUNGALOWS & RD #7-9 KLINKER BRICK BLOCKS
# ==============================================================================
def build_rd11_15_bungalow(ab, b, idx, ts, anc_x, anc_z, anc_y, M, asph):
    base_y = b["ground_y"]
    z_skirt = b["min_ground_y"] - SKIRT_DEPTH
    c, u, n, L, W = obb_frame_blender(b["obb"], base_y, anc_x, anc_z, anc_y)

    if b["area"] < 26.0:
        h_a = 3.15
        ab.add_obox(c, u, n, -0.5 * L, 0.5 * L, -0.5 * W, 0.5 * W, z_skirt - base_y, h_a, M["STUCCO_WHITE"], uv=3.0)
        ab.add_obox(c, u, n, -0.5 * L - 0.08, 0.5 * L + 0.08, -0.5 * W - 0.08, 0.5 * W + 0.08, h_a, h_a + 0.18, M["ANTHRACITE"], uv=2.0)
        ab.add_obox(c, u, n, -0.5 * L, 0.5 * L, -0.5 * W, 0.5 * W, h_a - 0.04, h_a + 0.06, M["ROOF_GRAVEL"], uv=3.0)
        return

    if abs(u.y) < abs(n.y):
        u, n = n, -u
        L, W = W, L
    if n.x < 0.0:
        u, n = -u, -n

    h_eave = 3.38
    h_ridge = 6.30

    ab.add_obox(c, u, n, -0.5 * L, 0.5 * L, -0.5 * W, 0.5 * W, z_skirt - base_y, 0.44, M["PLINTH_CONC"], uv=3.0)
    ab.add_obox(c, u, n, -0.5 * L, 0.5 * L, -0.5 * W, 0.5 * W, 0.44, h_eave, M["STUCCO_WHITE"], uv=3.4)

    add_pitched_gable_roof(
        ab, c, u, n, L, W, h_eave, h_ridge,
        M["ROOF_CLAY"], M["STUCCO_WHITE"], M["ANTHRACITE"], M["ALUM_SILL"],
        overhang_e=0.52, overhang_g=0.35, ridge_along_u=True, z_ground_rel=-0.15,
    )

    ab.add_obox(c, u, n, -0.42, 0.36, -0.82, -0.10, h_ridge - 0.6, h_ridge + 0.88, M["KLINKER"], uv=1.4)

    hw = 0.5 * W
    slope_ang = math.atan2(h_ridge - h_eave, hw)
    pv_c = c + n * (0.48 * hw) + UP * (h_eave + 0.52 * (h_ridge - h_eave) + 0.15)
    sl_v = (-n * math.cos(slope_ang) + UP * math.sin(slope_ang)).normalized()
    sl_n = u.cross(sl_v).normalized()
    pw_l, pw_s = min(4.8, L * 0.54), 2.15
    p0 = pv_c - u * (0.5 * pw_l) - sl_v * (0.5 * pw_s) + sl_n * 0.05
    p1 = pv_c + u * (0.5 * pw_l) - sl_v * (0.5 * pw_s) + sl_n * 0.05
    p2 = pv_c + u * (0.5 * pw_l) + sl_v * (0.5 * pw_s) + sl_n * 0.05
    p3 = pv_c - u * (0.5 * pw_l) + sl_v * (0.5 * pw_s) + sl_n * 0.05
    ab.add_quad(p0, p1, p2, p3, [(0, 0), (2.0, 0), (2.0, 1.0), (0, 1.0)], M["SOLAR_PV"])

    for s_idx, (fu, fn, fl, fw) in enumerate([(u, n, L, W), (-u, -n, L, W), (n, -u, W, L), (-n, u, W, L)]):
        orig = c + fn * (0.5 * fw + 0.01)
        nb = max(2, int(fl / 3.4))
        step = fl / nb
        for wi in range(nb):
            xc = -0.5 * fl + (wi + 0.5) * step
            if s_idx == 0 and wi == 0:
                ab.add_obox(orig, fu, fn, xc - 0.55, xc + 0.55, -0.02, 0.05, 0.0, 2.25, M["ENT_DOOR"], uv=2.4)
            else:
                add_shutter_window(ab, orig, fu, xc - 0.78, xc + 0.78, 1.05, 2.38, M, seed=410 + idx * 11 + s_idx * 3 + wi, floor_idx=0, col_idx=wi, has_shutter_box=True, frame_key="WHITE_TRIM")
        if s_idx in (0, 2):
            for wi in range(2):
                xc = -0.28 * fl + wi * 0.56 * fl
                ab.add_obox(orig, fu, fn, xc - 0.42, xc + 0.42, -0.01, 0.04, 0.12, 0.52, M["SPANDREL"], uv=1.0)

    # Organic front-garden shrub beside bungalow door (step_48_shot_1!)
    sp_b = c + n * (0.5 * W + 1.15) + u * (-0.32 * L)
    z6f.add_organic_shrub_dome_z6(
        ab, anc_x + sp_b.x, anc_z - sp_b.y, 0.72, 0.68, 0.85,
        ts, anc_x, anc_z, anc_y, M["LEAF_MASK"], asph=asph, seed=490 + idx,
    )


def build_rd7_9_klinker_building(ab, b, idx, anc_x, anc_z, anc_y, M):
    """1:1 Red-brown Klinker brick residential block & flat-roof white-fascia brick garage annex (step_26_shot_1.png!)."""
    base_y = b["ground_y"]
    z_skirt = b["min_ground_y"] - SKIRT_DEPTH
    c, u, n, L, W = obb_frame_blender(b["obb"], base_y, anc_x, anc_z, anc_y)

    if b["h_fsb"] <= 4.2 or b["area"] <= 18.0:
        # Flat-roofed single-storey red-brick annex with bold bright-white fascia coping (step_26_shot_1 center!)
        h = 2.95
        ab.add_obox(c, u, n, -0.5 * L, 0.5 * L, -0.5 * W, 0.5 * W, z_skirt - base_y, h - 0.34, M["KLINKER"], uv=2.4)
        ab.add_obox(c, u, n, -0.5 * L - 0.08, 0.5 * L + 0.08, -0.5 * W - 0.08, 0.5 * W + 0.08, h - 0.34, h + 0.06, M["WHITE_TRIM"], uv=2.0)
        ab.add_obox(c, u, n, -0.5 * L, 0.5 * L, -0.5 * W, 0.5 * W, h - 0.04, h + 0.08, M["ROOF_GRAVEL"], uv=3.0)
        # Garage doors on courtyard face
        fu, fn = (u, n) if n.x >= 0 else (-u, -n)
        orig = c + fn * (0.5 * W + 0.01)
        nb = max(1, int(L / 3.2))
        bw = L / nb
        for bi in range(nb):
            xc = -0.5 * L + (bi + 0.5) * bw
            dw = min(2.35, bw - 0.45)
            ab.add_quad(
                orig + fu * (xc - 0.5 * dw) + fn * 0.02 + UP * 0.04,
                orig + fu * (xc + 0.5 * dw) + fn * 0.02 + UP * 0.04,
                orig + fu * (xc + 0.5 * dw) + fn * 0.02 + UP * 2.18,
                orig + fu * (xc - 0.5 * dw) + fn * 0.02 + UP * 2.18,
                [(0, 0), (1, 0), (1, 1), (0, 1)], M["GARAGE_DOOR"],
            )
        return

    # 2-storey red-brown Klinker brick residential block (RD #7-#9 west wing, step_26_shot_1 right!)
    h_eave = 6.25
    h_ridge = 8.45
    ab.add_obox(c, u, n, -0.5 * L, 0.5 * L, -0.5 * W, 0.5 * W, z_skirt - base_y, 0.45, M["PLINTH_CONC"], uv=3.0)
    ab.add_obox(c, u, n, -0.5 * L, 0.5 * L, -0.5 * W, 0.5 * W, 0.45, h_eave, M["KLINKER"], uv=2.6)
    add_pitched_gable_roof(ab, c, u, n, L, W, h_eave, h_ridge, M["ROOF_CLAY"], M["KLINKER"], M["WHITE_TRIM"], M["ALUM_SILL"], z_ground_rel=-0.15)
    for s_idx, (fu, fn) in enumerate([(u, n), (-u, -n)]):
        orig = c + fn * (0.5 * W + 0.01)
        nb = max(2, int(L / 3.4))
        step = L / nb
        for flr in range(2):
            zb = 1.05 + flr * 2.65
            for wi in range(nb):
                xc = -0.5 * L + (wi + 0.5) * step
                add_shutter_window(ab, orig, fu, xc - 0.78, xc + 0.78, zb, zb + 1.35, M, seed=910 + idx * 13 + s_idx * 5 + wi, floor_idx=flr, col_idx=wi, frame_key="WHITE_TRIM")


# ==============================================================================
# GARAGES, COURTYARD TOWNHOMES & UTILITY CABINS
# ==============================================================================
def build_garage(ab, b, idx, anc_x, anc_z, anc_y, M, door_dir_hint=None):
    base_y = b["ground_y"]
    z_skirt = b["min_ground_y"] - SKIRT_DEPTH
    c, u, n, L, W = obb_frame_blender(b["obb"], base_y, anc_x, anc_z, anc_y)
    h = 2.95
    ab.add_obox(c, u, n, -0.5 * L, 0.5 * L, -0.5 * W, 0.5 * W, z_skirt - base_y, h, M["STUCCO_WHITE"], uv=3.0)
    ab.add_obox(c, u, n, -0.5 * L - 0.06, 0.5 * L + 0.06, -0.5 * W - 0.06, 0.5 * W + 0.06, h, h + 0.16, M["ANTHRACITE"], uv=2.0)
    ab.add_obox(c, u, n, -0.5 * L, 0.5 * L, -0.5 * W, 0.5 * W, h - 0.04, h + 0.06, M["ROOF_GRAVEL"], uv=3.0)

    if L >= 8.0 and W >= 4.5:
        n_bays = max(2, int(round(L / 3.0)))
        fu, fn = (u, n) if (door_dir_hint is None or n.dot(door_dir_hint) >= 0) else (-u, -n)
        orig = c + fn * (0.5 * W + 0.01)
        bw = L / n_bays
        for bi in range(n_bays):
            xc = -0.5 * L + (bi + 0.5) * bw
            dw = min(2.45, bw - 0.42)
            ab.add_quad(
                orig + fu * (xc - 0.5 * dw) + fn * 0.02 + UP * 0.04,
                orig + fu * (xc + 0.5 * dw) + fn * 0.02 + UP * 0.04,
                orig + fu * (xc + 0.5 * dw) + fn * 0.02 + UP * 2.22,
                orig + fu * (xc - 0.5 * dw) + fn * 0.02 + UP * 2.22,
                [(0, 0), (1, 0), (1, 1), (0, 1)], M["GARAGE_DOOR"],
            )
    else:
        end_dir = u if (door_dir_hint is None or u.dot(door_dir_hint) >= 0) else -u
        fu = UP.cross(end_dir).normalized()
        orig = c + end_dir * (0.5 * L + 0.01)
        dw = min(2.42, W - 0.36)
        ab.add_quad(
            orig + fu * (-0.5 * dw) + end_dir * 0.02 + UP * 0.04,
            orig + fu * (0.5 * dw) + end_dir * 0.02 + UP * 0.04,
            orig + fu * (0.5 * dw) + end_dir * 0.02 + UP * 2.22,
            orig + fu * (-0.5 * dw) + end_dir * 0.02 + UP * 2.22,
            [(0, 0), (1, 0), (1, 1), (0, 1)], M["GARAGE_DOOR"],
        )


def build_courtyard_townhome(ab, b, idx, anc_x, anc_z, anc_y, M):
    base_y = b["ground_y"]
    z_skirt = b["min_ground_y"] - SKIRT_DEPTH
    c, u, n, L, W = obb_frame_blender(b["obb"], base_y, anc_x, anc_z, anc_y)
    h_eave = min(8.2, max(6.4, b["h_fsb"] - 2.6))
    h_ridge = h_eave + min(3.2, 0.38 * W)
    stucco = M["STUCCO_CREAM"] if idx % 2 == 0 else M["STUCCO_TERRACOTTA"]

    ab.add_obox(c, u, n, -0.5 * L, 0.5 * L, -0.5 * W, 0.5 * W, z_skirt - base_y, 0.50, M["PLINTH_CONC"], uv=3.0)
    ab.add_obox(c, u, n, -0.5 * L, 0.5 * L, -0.5 * W, 0.5 * W, 0.50, h_eave, stucco, uv=3.4)
    add_pitched_gable_roof(ab, c, u, n, L, W, h_eave, h_ridge, M["ROOF_CLAY"], stucco, M["ANTHRACITE"], M["ALUM_SILL"], z_ground_rel=-0.15)

    n_flrs = 2 if h_eave < 7.4 else 3
    for s_idx, (fu, fn) in enumerate([(u, n), (-u, -n)]):
        orig = c + fn * (0.5 * W + 0.01)
        nb = max(2, int(L / 3.2))
        step = L / nb
        for flr in range(n_flrs):
            zb = 1.05 + flr * 2.65
            if zb + 1.55 > h_eave:
                break
            for wi in range(nb):
                xc = -0.5 * L + (wi + 0.5) * step
                if s_idx == 0 and flr == 0 and wi == 0:
                    ab.add_obox(orig, fu, fn, xc - 0.55, xc + 0.55, -0.02, 0.05, 0.0, 2.20, M["ENT_DOOR"], uv=2.4)
                else:
                    add_shutter_window(ab, orig, fu, xc - 0.72, xc + 0.72, zb, zb + 1.35, M, seed=310 + idx * 17 + s_idx * 5 + wi, floor_idx=flr, col_idx=wi)


def build_utility_cabin(ab, wx, wz, L, W, yaw_deg, h, ts, anc_x, anc_z, anc_y, M):
    gy = ts.surface_y(wx, wz, mode="max_ground")
    rad = math.radians(yaw_deg)
    u = Vector((math.cos(rad), -math.sin(rad), 0.0)).normalized()
    n = u.cross(UP).normalized()
    c = w2l(wx, wz, gy, anc_x, anc_z, anc_y)
    ab.add_obox(c, u, n, -0.5 * L, 0.5 * L, -0.5 * W, 0.5 * W, -SKIRT_DEPTH, h, M["PLINTH_CONC"], uv=2.4)
    ab.add_obox(c, u, n, -0.5 * L - 0.12, 0.5 * L + 0.12, -0.5 * W - 0.12, 0.5 * W + 0.12, h, h + 0.18, M["ANTHRACITE"], uv=2.0)
    ab.add_obox(c, u, n, -0.45, 0.45, 0.5 * W - 0.02, 0.5 * W + 0.04, 0.08, min(h - 0.25, 2.05), M["SPANDREL"], uv=1.5)
    return gy


def _lipschitz_raise_arc(s_vals, y_vals, slope=0.024, passes=14):
    """Enforce |dy/ds| <= slope everywhere on a non-uniform 1D arc profile while staying >= y_vals."""
    y = np.asarray(y_vals, dtype=np.float64).copy()
    s = np.asarray(s_vals, dtype=np.float64)
    n = len(y)
    if n < 2:
        return y
    for _ in range(int(passes)):
        changed = False
        for i in range(1, n):
            d = float(slope) * max(1e-4, float(s[i] - s[i - 1]))
            if y[i] > y[i - 1] + d:
                y[i - 1] = y[i] - d
                changed = True
            elif y[i - 1] > y[i] + d:
                y[i] = y[i - 1] - d
                changed = True
        for i in range(n - 2, -1, -1):
            d = float(slope) * max(1e-4, float(s[i + 1] - s[i]))
            if y[i] > y[i + 1] + d:
                y[i + 1] = y[i] - d
                changed = True
            elif y[i + 1] > y[i] + d:
                y[i] = y[i + 1] - d
                changed = True
        if not changed:
            break
    return y


def _gauss_mirror_arc(s, y, sigma_m):
    """Arc-length Gaussian low-pass with true mirror-reflected end padding (no end overshoot on ramps)."""
    s = np.asarray(s, dtype=np.float64)
    y = np.asarray(y, dtype=np.float64)
    n = len(s)
    if n < 3 or sigma_m <= 1e-4:
        return y.copy()
    ext = 4.0 * float(sigma_m)
    # Left mirror: j = 1, 2, ... while s[j]-s[0] <= ext
    idx_l = []
    for j in range(1, n):
        if s[j] - s[0] <= ext:
            idx_l.append(j)
        else:
            break
    idx_l = idx_l[::-1]
    sL = 2.0 * s[0] - s[idx_l] if idx_l else np.zeros(0, dtype=np.float64)
    yL = 2.0 * y[0] - y[idx_l] if idx_l else np.zeros(0, dtype=np.float64)
    idx_r = []
    for j in range(n - 2, -1, -1):
        if s[n - 1] - s[j] <= ext:
            idx_r.append(j)
        else:
            break
    idx_r = idx_r[::-1]
    sR = 2.0 * s[-1] - s[idx_r] if idx_r else np.zeros(0, dtype=np.float64)
    yR = 2.0 * y[-1] - y[idx_r] if idx_r else np.zeros(0, dtype=np.float64)
    s_ext = np.concatenate([sL, s, sR])
    y_ext = np.concatenate([yL, y, yR])
    out = np.empty(n, dtype=np.float64)
    inv2s2 = 0.5 / (float(sigma_m) * float(sigma_m))
    for i in range(n):
        si = s[i]
        lo = np.searchsorted(s_ext, si - ext, side="left")
        hi = np.searchsorted(s_ext, si + ext, side="right")
        ds = s_ext[lo:hi] - si
        w = np.exp(-(ds * ds) * inv2s2)
        out[i] = float(np.dot(w, y_ext[lo:hi]) / max(float(w.sum()), 1e-12))
    return out


def _smooth_vals_arc(vals, s_coord, sigma=3.5, sg=2, curv=0.012):
    """Arc-length despike + mirror-padded Gaussian SG smoothing + curvature clamp for road profiles."""
    v = np.asarray(vals, dtype=np.float64).copy()
    n_v = len(v)
    if n_v < 3:
        return v
    if n_v >= 5:
        vm = v.copy()
        for i in range(1, n_v - 1):
            vm[i] = float(np.median(v[i - 1 : i + 2]))
        v = vm
    v = _gauss_mirror_arc(s_coord, v, sigma)
    if n_v >= 5:
        v = rcs._savitzky_golay_5(s_coord, v, passes=sg)
    if sigma > 0:
        v = _gauss_mirror_arc(s_coord, v, max(0.75, min(1.45, sigma * 0.35)))
    return v


def _smooth_majorant_arc(s_vals, y_lb, slope=0.024, sigma=2.2, iters=10):
    """Smooth upper majorant along arc-length s: y >= y_lb, |dy/ds| <= slope, low curvature."""
    y_lb = np.asarray(y_lb, dtype=np.float64)
    s = np.asarray(s_vals, dtype=np.float64)
    n = len(y_lb)
    if n < 3:
        return _lipschitz_raise_arc(s, y_lb, slope)
    y = _lipschitz_raise_arc(s, y_lb, slope)
    for _ in range(int(iters)):
        y = _gauss_mirror_arc(s, y, sigma)
        y = np.maximum(y, y_lb)
        y = _lipschitz_raise_arc(s, y, slope)
    return y


def _upper_majorant_2d(grid, cap=0.022, iters=8, radius_cells=14):
    """Bounded-radius 2D upper majorant: out >= base within radius_cells (metres at 1 m step),
    |dout/dx|, |dout/dz| <= cap; distant flat plateaus are not lifted by propagating cones."""
    g = np.asarray(grid, dtype=np.float64).copy()
    nz, nx = g.shape
    sig = 0.8
    rad = 3
    k = np.exp(-0.5 * (np.arange(-rad, rad + 1, dtype=np.float64) / sig) ** 2)
    k /= float(k.sum())
    lim = float(cap)
    for _ in range(int(iters)):
        pad = np.pad(g, ((0, 0), (rad, rad)), mode="edge")
        sm = np.zeros_like(g)
        for ki, w in enumerate(k):
            sm += w * pad[:, ki : ki + nx]
        pad = np.pad(sm, ((rad, rad), (0, 0)), mode="edge")
        sm2 = np.zeros_like(g)
        for ki, w in enumerate(k):
            sm2 += w * pad[ki : ki + nz, :]
        g = np.maximum(sm2, grid)
        for _r in range(int(radius_cells)):
            g[:, 1:] = np.maximum(g[:, 1:], g[:, :-1] - lim)
            g[:, :-1] = np.maximum(g[:, :-1], g[:, 1:] - lim)
            g[1:, :] = np.maximum(g[1:, :], g[:-1, :] - lim)
            g[:-1, :] = np.maximum(g[:-1, :], g[1:, :] - lim)
        # final smooth pass without re-lifting (keeps slope strictly <= cap, lowers curvature)
        pad = np.pad(g, ((0, 0), (rad, rad)), mode="edge")
        sm = np.zeros_like(g)
        for ki, w in enumerate(k):
            sm += w * pad[:, ki : ki + nx]
        pad = np.pad(sm, ((rad, rad), (0, 0)), mode="edge")
        sm2 = np.zeros_like(g)
        for ki, w in enumerate(k):
            sm2 += w * pad[ki : ki + nz, :]
        g = np.maximum(sm2, grid) if False else sm2
    return g


def _make_safe_ground_field(ts, roi, step=1.0, sigma_m=1.2, roof_clamp=0.95, max_grad=0.032):
    """Build a SmoothHeightField that ignores FSB green cliff tris (mat==9), covers raw FSB and has <=cap slope."""
    orig = ts.surface_y

    def _safe_sy(wx, wz, mode="max_ground"):
        base_h = ts.hgt_at(wx, wz)
        if mode == "hgt":
            return base_h
        cx = int(math.floor(wx / ts.cell_size))
        cz = int(math.floor(wz / ts.cell_size))
        cands = ts.grid.get((cx, cz))
        if not cands:
            return base_h
        all_ys = []
        for tid in cands:
            if int(ts.tri_mats[tid]) == 9:
                continue
            y = ts._bary_tri_y(ts.tris[tid], wx, wz)
            if y is not None:
                all_ys.append(y)
        if not all_ys:
            return base_h
        return max(max(all_ys), base_h)

    ts.surface_y = _safe_sy
    try:
        fld = rcs.SmoothHeightField(ts, roi, step=step, sigma_m=sigma_m, mode="max_ground", roof_clamp=None)
        # Tight upper envelope: covers raw FSB nodes (incl. kerbs +0.12) without the old 0.25-0.55 m road-edge bulge
        fld.build_upper_envelope(radius=1, sigma_m=0.9, lift_m=0.025)
    finally:
        ts.surface_y = orig
    # Ensure raw FSB nodes are covered (+4 mm), then project to a bounded-radius slope-capped majorant
    # (covers cliffs/kerb steps within 14 m only; flat plateaus are not lifted by runaway cones).
    # Clamp raw grid nodes to hgt + 0.55 so tall FSB structures cannot lift the terrain field
    hgt_grid = np.empty_like(fld.raw)
    for j_h in range(fld.nz):
        z_h = fld.rz0 + j_h * fld.step
        for i_h in range(fld.nx):
            x_h = fld.rx0 + i_h * fld.step
            hgt_grid[j_h, i_h] = float(ts.hgt_at(x_h, z_h))
    raw_c = np.minimum(fld.raw, hgt_grid + 0.55)
    base = np.maximum(fld.grid, raw_c + 0.004)
    # Bounded local majorant only (radius 2 m): prevents distant FSB embankments/cliffs from
    # propagating +0.5..1.3 m terrain mounds across the whole district while still sealing 1-2 m kerb steps.
    g_loc = _upper_majorant_2d(base, cap=0.030, iters=1, radius_cells=2)
    fld.grid = np.maximum(g_loc, base)
    fld.upper_envelope = True
    return fld


def _add_field_grid(ab, asph, field, x0, x1, z0, z1, cell, mat_idx, add_m=0.032, uv_scale=2.0, pad_m=0.02, anc_x=0.0, anc_z=0.0, anc_y=0.0, skip_fn=None):
    """Emit a smooth PBR ground grid conforming to SmoothHeightField + bounded detail (0 waves, no green bleed)."""
    xs = np.arange(float(x0), float(x1) + 1e-6, float(cell))
    zs = np.arange(float(z0), float(z1) + 1e-6, float(cell))
    for iz in range(len(zs) - 1):
        for ix in range(len(xs) - 1):
            q = [(float(xs[ix]), float(zs[iz])), (float(xs[ix + 1]), float(zs[iz])),
                 (float(xs[ix + 1]), float(zs[iz + 1])), (float(xs[ix]), float(zs[iz + 1]))]
            if asph.quad_hits(q, pad_m=pad_m) or any(asph.hit_exact_cell(qx, qz) for qx, qz in q):
                continue
            cx, cz = 0.5 * (q[0][0] + q[2][0]), 0.5 * (q[0][1] + q[2][1])
            if skip_fn is not None and skip_fn(cx, cz):
                continue
            pts3 = []
            for wx, wz in q:
                wy = field.max_clamped(wx, wz, add_m=add_m)
                pts3.append(w2l(wx, wz, wy, anc_x, anc_z, anc_y))
            if (pts3[1] - pts3[0]).cross(pts3[2] - pts3[0]).z < 0.0:
                pts3 = [pts3[0], pts3[3], pts3[2], pts3[1]]
            ab.add_quad(pts3[0], pts3[1], pts3[2], pts3[3], [(p.x / uv_scale, p.y / uv_scale) for p in pts3], mat_idx)


# ==============================================================================
# SHARED STREETSCAPE MICRO-ASSET HELPERS (LAMPS, CURBS, GUTTERS, TRAM RAILS)
# ==============================================================================
def _pca_flat_y(pts3, slope=0.030, sigma=1.8, iters=8):
    """Slope-capped PCA-axis majorant for a flat-across Gate-2 strip/grid quad.
    Blender Vector layout: x=east, y=north (-world_z), z=up; 2D plane is (x, y), height is z."""
    P = np.array([[p.x, p.y, p.z] for p in pts3], dtype=np.float64)
    c = P[:, :2].mean(axis=0)
    xz = P[:, :2] - c
    cov = xz.T @ xz
    ev, evec = np.linalg.eigh(cov)
    axis = evec[:, -1]
    u = xz @ axis
    s = np.arange(u.min(), u.max() + 1e-6, 0.25)
    if len(s) < 2:
        return list(pts3)
    idx = np.clip(np.rint((u - u.min()) / 0.25).astype(np.int32), 0, len(s) - 1)
    ylb_pts = np.full(len(s), np.nan, dtype=np.float64)
    for k_i in range(len(P)):
        ylb_pts[idx[k_i]] = P[k_i, 2] if np.isnan(ylb_pts[idx[k_i]]) else max(ylb_pts[idx[k_i]], P[k_i, 2])
    ok_i = np.where(np.isfinite(ylb_pts))[0]
    if len(ok_i) < 2:
        return list(pts3)
    ylb = np.interp(s, s[ok_i], ylb_pts[ok_i])
    ysm = _smooth_majorant_arc(s, ylb, slope=slope, sigma=sigma, iters=iters)
    yn = np.interp(u, s, ysm)
    return [Vector((pts3[k_i].x, pts3[k_i].y, float(yn[k_i]))) for k_i in range(len(pts3))]


def _ab_add_upward_quad(ab, pts3, mat_idx, uv_scale=2.4):
    """Upward-facing flat quad (module-level for south builder scope)."""
    e1 = pts3[1] - pts3[0]
    e2 = pts3[2] - pts3[0]
    if e1.cross(e2).z < 0.0:
        pts3 = [pts3[0], pts3[3], pts3[2], pts3[1]]
    uvs = [(p.x / uv_scale, p.y / uv_scale) for p in pts3]
    ab.add_quad(pts3[0], pts3[1], pts3[2], pts3[3], uvs, mat_idx)


def _ab_add_upward_fan(ab, pts3, mat_idx, uv_scale=2.4):
    """Upward-facing fan quad via centroid (module-level for south builder scope)."""
    e1 = pts3[1] - pts3[0]
    e2 = pts3[2] - pts3[0]
    if e1.cross(e2).z < 0.0:
        pts3 = [pts3[0], pts3[3], pts3[2], pts3[1]]
    pc = (pts3[0] + pts3[1] + pts3[2] + pts3[3]) * 0.25
    ab.add_fan(pts3[0], pts3[1], pts3[2], pts3[3], pc, mat_idx, uv_scale=uv_scale, smooth=True)


def _street_helpers(ab, asph, ts, anc_x, anc_z, anc_y, M, collision_boxes, field=None):
    def _add_upward_quad(pts3, mat_idx, uv_scale=2.4):
        e1 = pts3[1] - pts3[0]
        e2 = pts3[2] - pts3[0]
        if e1.cross(e2).z < 0.0:
            pts3 = [pts3[0], pts3[3], pts3[2], pts3[1]]
        uvs = [(p.x / uv_scale, p.y / uv_scale) for p in pts3]
        ab.add_quad(pts3[0], pts3[1], pts3[2], pts3[3], uvs, mat_idx)

    def add_ground_quad_safe(p_xz_list, mat_idx, dz=0.04, uv_scale=2.4, use_road_y=False, pad_m=0.015, smooth_field=True):
        if asph.quad_hits(p_xz_list, pad_m=max(0.0, pad_m)):
            return False
        for qx, qz in p_xz_list:
            if asph.hit_exact_cell(qx, qz):
                return False
        dz_c = min(float(dz), 0.032)
        pts3 = []
        if smooth_field and field is not None and not use_road_y:
            for wx, wz in p_xz_list:
                wy = field.max_clamped(wx, wz, add_m=max(0.030, dz_c))
                pts3.append(w2l(wx, wz, wy, anc_x, anc_z, anc_y))
        else:
            # Flat-min per quad guarantees Gate 1 grounding (bottom <= min FSB over corners+center)
            vals = []
            if use_road_y:
                for wx, wz in p_xz_list:
                    vals.append(ts.road_y_near(wx, wz))
            else:
                for wx, wz in p_xz_list:
                    vals.append(ts.surface_y(wx, wz, mode="max_ground"))
                cx_q = sum(p[0] for p in p_xz_list) / len(p_xz_list)
                cz_q = sum(p[1] for p in p_xz_list) / len(p_xz_list)
                vals.append(ts.surface_y(cx_q, cz_q, mode="max_ground"))
            y_flat = min(vals) + dz_c
            for wx, wz in p_xz_list:
                pts3.append(w2l(wx, wz, y_flat, anc_x, anc_z, anc_y))
        _add_upward_quad(pts3, mat_idx, uv_scale=uv_scale)
        return True

    def _add_oriented_quad(p0, p1, p2, p3, uvs, mat_idx, expected_n, smooth=False):
        nrm = (p1 - p0).cross(p2 - p0)
        if nrm.dot(expected_n) < 0.0:
            ab.add_quad(p0, p3, p2, p1, [uvs[0], uvs[3], uvs[2], uvs[1]], mat_idx, smooth=smooth)
        else:
            ab.add_quad(p0, p1, p2, p3, uvs, mat_idx, smooth=smooth)

def _sym_lipschitz_arc(s_vals, y_vals, slope=0.021, passes=12):
    """Symmetric 1D Lipschitz filter on an arc profile: |dy/ds| <= slope, mean level preserved."""
    y = np.asarray(y_vals, dtype=np.float64)
    s = np.asarray(s_vals, dtype=np.float64)
    n = len(y)
    if n < 2:
        return y.copy()
    lo = y.copy()
    hi = y.copy()
    lim = float(slope)
    for _ in range(int(passes)):
        changed = False
        for i in range(1, n):
            d = lim * max(1e-4, float(s[i] - s[i - 1]))
            if lo[i] > lo[i - 1] + d:
                lo[i] = lo[i - 1] + d
                changed = True
            if hi[i] < hi[i - 1] - d:
                hi[i] = hi[i - 1] - d
                changed = True
        for i in range(n - 2, -1, -1):
            d = lim * max(1e-4, float(s[i + 1] - s[i]))
            if lo[i] > lo[i + 1] + d:
                lo[i] = lo[i + 1] + d
                changed = True
            if hi[i] < hi[i + 1] - d:
                hi[i] = hi[i + 1] - d
                changed = True
        if not changed:
            break
    return 0.5 * (lo + hi)


def _fsb_raw_y(ts, wx, wz, exclude_mat9=True):
    """Max raw FSB ground triangle elevation at (wx, wz), falling back to terrain hgt_at."""
    base_h = float(ts.hgt_at(wx, wz))
    cx = int(math.floor(wx / ts.cell_size))
    cz = int(math.floor(wz / ts.cell_size))
    cands = ts.grid.get((cx, cz))
    if not cands:
        return base_h
    ys = []
    for tid in cands:
        tm = int(ts.tri_mats[tid])
        if exclude_mat9 and tm == 9:
            continue
        y = ts._bary_tri_y(ts.tris[tid], wx, wz)
        if y is not None:
            ys.append(y)
    if not ys:
        return base_h
    return max(max(ys), base_h)


def _street_helpers(ab, asph, ts, anc_x, anc_z, anc_y, M, collision_boxes, field=None):
    def _add_upward_quad(pts3, mat_idx, uv_scale=2.4):
        e1 = pts3[1] - pts3[0]
        e2 = pts3[2] - pts3[0]
        if e1.cross(e2).z < 0.0:
            pts3 = [pts3[0], pts3[3], pts3[2], pts3[1]]
        uvs = [(p.x / uv_scale, p.y / uv_scale) for p in pts3]
        ab.add_quad(pts3[0], pts3[1], pts3[2], pts3[3], uvs, mat_idx)

    def _add_upward_fan(pts3, mat_idx, uv_scale=2.4, smooth=True):
        """Upward-facing fan quad via centroid; smooth=True shares 5 verts in glTF (lean vertex budget)."""
        e1 = pts3[1] - pts3[0]
        e2 = pts3[2] - pts3[0]
        if e1.cross(e2).z < 0.0:
            pts3 = [pts3[0], pts3[3], pts3[2], pts3[1]]
        pc = (pts3[0] + pts3[1] + pts3[2] + pts3[3]) * 0.25
        ab.add_fan(pts3[0], pts3[1], pts3[2], pts3[3], pc, mat_idx, uv_scale=uv_scale, smooth=smooth)

    def add_ground_quad_safe(p_xz_list, mat_idx, dz=0.04, uv_scale=2.4, use_road_y=False, pad_m=0.015, smooth_field=True):
        if asph.quad_hits(p_xz_list, pad_m=max(0.0, pad_m)):
            return False
        for qx, qz in p_xz_list:
            if asph.hit_exact_cell(qx, qz):
                return False
        dz_c = min(float(dz), 0.032)
        pts3 = []
        if smooth_field and field is not None and not use_road_y:
            for wx, wz in p_xz_list:
                wy = field.max_clamped(wx, wz, add_m=max(0.030, dz_c))
                pts3.append(w2l(wx, wz, wy, anc_x, anc_z, anc_y))
        else:
            # Flat-min per quad guarantees Gate 1 grounding (bottom <= min FSB over corners+center)
            vals = []
            if use_road_y:
                for wx, wz in p_xz_list:
                    vals.append(ts.road_y_near(wx, wz))
            else:
                for wx, wz in p_xz_list:
                    vals.append(ts.surface_y(wx, wz, mode="max_ground"))
                cx_q = sum(p[0] for p in p_xz_list) / len(p_xz_list)
                cz_q = sum(p[1] for p in p_xz_list) / len(p_xz_list)
                vals.append(ts.surface_y(cx_q, cz_q, mode="max_ground"))
            y_flat = min(vals) + dz_c
            for wx, wz in p_xz_list:
                pts3.append(w2l(wx, wz, y_flat, anc_x, anc_z, anc_y))
        _add_upward_quad(pts3, mat_idx, uv_scale=uv_scale)
        return True

    def _add_oriented_quad(p0, p1, p2, p3, uvs, mat_idx, expected_n, smooth=False):
        nrm = (p1 - p0).cross(p2 - p0)
        if nrm.dot(expected_n) < 0.0:
            ab.add_quad(p0, p3, p2, p1, [uvs[0], uvs[3], uvs[2], uvs[1]], mat_idx, smooth=smooth)
        else:
            ab.add_quad(p0, p1, p2, p3, uvs, mat_idx, smooth=smooth)

    def _resample_strip(pts_xz, normals_xz, max_step=1.0):
        """Subdivide polyline so consecutive stations are <= max_step apart (keeps exact end points)."""
        out_pts, out_n = [], []
        m = len(pts_xz)
        for i in range(m - 1):
            ax, az = pts_xz[i]
            bx, bz = pts_xz[i + 1]
            nax, naz = normals_xz[i]
            nbx, nbz = normals_xz[i + 1]
            seg = math.hypot(bx - ax, bz - az)
            k = max(1, int(math.ceil(seg / max_step)))
            for j in range(k):
                t = j / float(k)
                out_pts.append((ax + (bx - ax) * t, az + (bz - az) * t))
                out_n.append((nax + (nbx - nax) * t, naz + (nbz - naz) * t))
        out_pts.append(pts_xz[-1])
        out_n.append(normals_xz[-1])
        return out_pts, out_n

    def _is_g2_mat(mat_idx):
        """Return True if material index is one of the 4 Gate-2 audited curb/ribbon materials."""
        for k_g in ("CURB", "ASPH_WALK", "PAVER_GREY"):
            v_g = M.get(k_g)
            if v_g is not None and (v_g is mat_idx or v_g == mat_idx):
                return True
        return False

    def _bridge_runs(runs, max_gap=1.5):
        """Linearly bridge tiny gaps (< max_gap m) between collinear consecutive traced runs."""
        merged = []
        for pr_r, nr_r in runs:
            p_r = [(float(q[0]), float(q[1])) for q in pr_r]
            n_r = [(float(q[0]), float(q[1])) for q in nr_r]
            if len(p_r) < 2:
                continue
            if merged:
                p_prev, n_prev = merged[-1]
                ax, az = p_prev[-1]
                bx, bz = p_r[0]
                gap = math.hypot(bx - ax, bz - az)
                dp = (ax - p_prev[-2][0], az - p_prev[-2][1]) if len(p_prev) >= 2 else (0.0, 0.0)
                dc = (p_r[1][0] - bx, p_r[1][1] - bz)
                lp = math.hypot(dp[0], dp[1])
                lc = math.hypot(dc[0], dc[1])
                dot = (dp[0] * dc[0] + dp[1] * dc[1]) / max(1e-9, lp * lc) if (lp > 1e-6 and lc > 1e-6) else 1.0
                if gap <= max_gap and dot > 0.5:
                    n_seg = max(1, int(math.ceil(gap / 0.5)))
                    nax, naz = n_prev[-1]
                    nbx, nbz = n_r[0]
                    for k_br in range(1, n_seg):
                        t_br = k_br / float(n_seg)
                        p_prev.append((ax + (bx - ax) * t_br, az + (bz - az) * t_br))
                        # normal interpolated with linear radial fallback
                        n_prev.append((nax * (1.0 - t_br) + nbx * t_br, naz * (1.0 - t_br) + nbz * t_br))
                    p_prev.extend(p_r)
                    n_prev.extend(n_r)
                    continue
            merged.append((p_r, n_r))
        return merged

    def extrude_smooth_curb_and_ribbons(pts_xz, normals_xz, ribbons=None, curb_w=0.16, curb_h=0.12, closed=False, has_sett_gutter=False, gutter_w=0.34, field_ov=None, prof_ext=None, s_ext=None):
        """Smooth anti-wave curb + flat granite sett gutter + welded PBR ribbons.
        Profile heights are slope-capped smooth majorants (cap SLOPE_CAP) over road + raw FSB kerb step
        so Gate 2 steps stay under 0.04 m; each ribbon is ONE fan row (lean GLB vertex budget)."""
        fld = field_ov if field_ov is not None else field
        m = len(pts_xz)
        if m < 2:
            return
        SLOPE_CAP = 0.0185
        MAX_STEP = 1.15
        if not closed and prof_ext is None:
            # Resample each segment to MAX_STEP only when intermediate points stay OFF live asphalt
            # (bridge chords over unmasked FSB asphalt bulges must keep their off-asphalt endpoints only).
            pts_in = [(float(pts_xz[0][0]), float(pts_xz[0][1]))]
            normals_in = [(float(normals_xz[0][0]), float(normals_xz[0][1]))]
            for i_s in range(len(pts_xz) - 1):
                ax_s, az_s = pts_xz[i_s]
                bx_s, bz_s = pts_xz[i_s + 1]
                nax_s, naz_s = normals_xz[i_s]
                nbx_s, nbz_s = normals_xz[i_s + 1]
                seg_s = math.hypot(bx_s - ax_s, bz_s - az_s)
                k_s = max(1, int(math.ceil(seg_s / MAX_STEP)))
                sub_ok = True
                for j_s in range(1, k_s):
                    t_s = j_s / float(k_s)
                    qx_s = ax_s + (bx_s - ax_s) * t_s
                    qz_s = az_s + (bz_s - az_s) * t_s
                    if asph.hit_exact_cell(qx_s, qz_s):
                        sub_ok = False
                        break
                if sub_ok:
                    for j_s in range(1, k_s):
                        t_s = j_s / float(k_s)
                        pts_in.append((ax_s + (bx_s - ax_s) * t_s, az_s + (bz_s - az_s) * t_s))
                        normals_in.append((nax_s + (nbx_s - nax_s) * t_s, naz_s + (nbz_s - naz_s) * t_s))
                pts_in.append((float(bx_s), float(bz_s)))
                normals_in.append((float(nbx_s), float(nbz_s)))
        else:
            pts_in = [(float(p[0]), float(p[1])) for p in pts_xz]
            normals_in = list(normals_xz)
        m = len(pts_in)
        s_vals = [0.0]
        for i in range(1, m):
            s_vals.append(s_vals[-1] + math.hypot(pts_in[i][0] - pts_in[i - 1][0], pts_in[i][1] - pts_in[i - 1][1]))
        if closed:
            pts_loop_in = pts_in + [pts_in[0]]
            s_loop_in = s_vals + [s_vals[-1] + math.hypot(pts_in[0][0] - pts_in[-1][0], pts_in[0][1] - pts_in[-1][1])]
        else:
            pts_loop_in = pts_in
            s_loop_in = s_vals
        s_arr = np.array(s_vals, dtype=np.float64)

        # Build miters (outward normal from road edge toward curb/ribbons)
        miters = []
        for i in range(m):
            nx_i, nz_i = normals_in[i]
            nl = max(1e-6, math.hypot(nx_i, nz_i))
            nx_i, nz_i = nx_i / nl, nz_i / nl
            i_prev = (i - 1) % m if closed else max(0, i - 1)
            i_next = (i + 1) % m if closed else min(m - 1, i + 1)
            dx_s = pts_in[i_next][0] - pts_in[i_prev][0]
            dz_s = pts_in[i_next][1] - pts_in[i_prev][1]
            sl_s = math.hypot(dx_s, dz_s)
            if sl_s > 1e-5:
                snx, snz = -dz_s / sl_s, dx_s / sl_s
                if snx * nx_i + snz * nz_i < 0.0:
                    snx, snz = -snx, -snz
                nx_i, nz_i = snx, snz
            miters.append((nx_i, nz_i))

        if closed:
            pts_loop = list(pts_in) + [pts_in[0]]
            mit_loop = miters + [miters[0]]
            s_loop = list(s_loop_in)
        else:
            pts_loop = list(pts_in)
            mit_loop = miters
            s_loop = list(s_vals)
        k_len = len(pts_loop)
        s_env = np.array(s_loop, dtype=np.float64)
        if prof_ext is not None and s_ext is not None:
            s_env = np.asarray(s_ext, dtype=np.float64)
        d_c0 = gutter_w if has_sett_gutter else 0.0
        flush_raw = (curb_h < 0.06)

        eff_w_list = []
        for i in range(k_len):
            px, pz = pts_loop[i]
            mx, mz = mit_loop[i]
            cpx, cpz = px + mx * d_c0, pz + mz * d_c0
            if asph.hit_exact_cell(cpx, cpz):
                cpx, cpz = px, pz
            eff_w = curb_w
            if asph.hit_exact_cell(cpx + mx * eff_w, cpz + mz * eff_w):
                eff_w = 0.08
            eff_w_list.append(eff_w)

        if prof_ext is not None:
            sm_y = np.asarray(prof_ext["y_road"], dtype=np.float64)
            yg_list = np.asarray(prof_ext["y_gutter"], dtype=np.float64)
            y_ctop_list = np.asarray(prof_ext["y_ctop"], dtype=np.float64)
        else:
            # Smooth road profile sampled slightly inside the live asphalt
            raw_y = np.array(
                [ts.road_y_near(px - mit_loop[i][0] * 0.20, pz - mit_loop[i][1] * 0.20) for i, (px, pz) in enumerate(pts_in)],
                dtype=np.float64,
            )
            if closed:
                raw_y = np.concatenate([raw_y, [raw_y[0]]])
            sm_y = _smooth_vals_arc(raw_y, s_env)
            sm_y = np.maximum(sm_y, raw_y - 0.012)

            # Raw FSB bands: gutter strip (up to 0.30m, where FSB paved edge sits) and kerb strip (behind gutter)
            g_fsb = np.zeros(k_len, dtype=np.float64)
            k_fsb = np.zeros(k_len, dtype=np.float64)
            for i in range(k_len):
                px, pz = pts_loop[i]
                mx, mz = mit_loop[i]
                if has_sett_gutter:
                    d_g = (0.03, 0.12, max(0.16, min(0.30, d_c0 - 0.04)))
                    g_fsb[i] = min(max(_fsb_raw_y(ts, px + mx * dd, pz + mz * dd) for dd in d_g), sm_y[i] + 0.048)
                else:
                    g_fsb[i] = sm_y[i]
                k_fsb[i] = max(
                    _fsb_raw_y(ts, px + mx * (d_c0 + dd), pz + mz * (d_c0 + dd))
                    for dd in (0.05, 0.13, 0.21, 0.30, 0.42)
                )
            if closed:
                g_fsb[-1] = g_fsb[0]
                k_fsb[-1] = k_fsb[0]

            if has_sett_gutter:
                # Flush granite settling gutter strip: smooth +0.8 cm above smoothed road edge (<= +2.5 cm, Gate 2 clean)
                lb_g = np.maximum(sm_y + 0.024, g_fsb + 0.010)
                yg_list = _smooth_majorant_arc(s_env, lb_g, slope=SLOPE_CAP, sigma=2.0, iters=12)
            else:
                yg_list = sm_y.copy()
            if flush_raw:
                lb_c = np.maximum(sm_y + max(curb_h, 0.032), np.maximum(k_fsb + 0.020, yg_list + max(curb_h, 0.030)))
                y_ctop_list = _smooth_majorant_arc(s_env, lb_c, slope=SLOPE_CAP, sigma=2.0, iters=12)
                yg_list = np.minimum(yg_list, y_ctop_list - 0.006)
            else:
                lb_c = np.maximum(sm_y + curb_h, np.maximum(k_fsb + 0.022, yg_list + max(curb_h * 0.75, 0.040)))
                y_ctop_list = _smooth_majorant_arc(s_env, lb_c, slope=SLOPE_CAP, sigma=2.0, iters=12)
        y_loop = list(sm_y)

        # Convex inner-turn offset cap: wide ribbons offset toward the inside of a tight bay-mouth corner
        # (offset > curvature radius) would fold back over themselves and mix station heights. Clamp the
        # per-station outward offset to 0.86 * local turning radius on the miter side.
        d_cap_arr = np.full(k_len, 1e6, dtype=np.float64)
        if k_len >= 3:
            win_s = 1.4
            s_end_loop = s_loop[-1]
            s_min_loop = s_loop[0]
            def _pt_nrm_at(sq):
                if closed:
                    sq_c = (sq - s_min_loop) % max(1e-6, (s_end_loop - s_min_loop)) + s_min_loop
                else:
                    sq_c = max(s_min_loop, min(s_end_loop, sq))
                j = int(np.searchsorted(s_loop, sq_c, side="right")) - 1
                j = max(0, min(k_len - 2, j))
                seg = s_loop[j + 1] - s_loop[j]
                t = 0.0 if seg < 1e-9 else (sq_c - s_loop[j]) / seg
                return (
                    pts_loop[j][0] * (1.0 - t) + pts_loop[j + 1][0] * t,
                    pts_loop[j][1] * (1.0 - t) + pts_loop[j + 1][1] * t,
                )
            row_cap = np.full(k_len, 1e6, dtype=np.float64)
            for i in range(k_len):
                if (not closed) and (i == 0 or i == k_len - 1):
                    continue
                si = float(s_loop[i])
                qx0, qz0 = _pt_nrm_at(si - win_s)
                qx1, qz1 = _pt_nrm_at(si + win_s)
                px_i, pz_i = pts_loop[i]
                tpx, tpz = px_i - qx0, pz_i - qz0
                tnx, tnz = qx1 - px_i, qz1 - pz_i
                lp_i = math.hypot(tpx, tpz)
                ln_i = math.hypot(tnx, tnz)
                if lp_i < 0.10 or ln_i < 0.10:
                    continue
                tpx, tpz = tpx / lp_i, tpz / lp_i
                tnx, tnz = tnx / ln_i, tnz / ln_i
                dot_t = max(-1.0, min(1.0, tpx * tnx + tpz * tnz))
                ang_i = math.acos(dot_t)
                if ang_i < 0.03:
                    continue
                mx_i, mz_i = mit_loop[i]
                if (tnx - tpx) * mx_i + (tnz - tpz) * mz_i > 0.0:
                    r_loc = (lp_i + ln_i) / max(1e-6, ang_i)
                    row_cap[i] = max(0.65, 0.86 * r_loc)
            # propagate min over +-2 stations so the cap is smooth along the turn and never folds
            row_cap_m = row_cap.copy()
            for i in range(k_len):
                lo_i = max(0, i - 2)
                hi_i = min(k_len, i + 3)
                row_cap_m[i] = float(np.min(row_cap[lo_i:hi_i]))
            d_cap_arr = np.maximum(row_cap_m * 0.55, d_c0 + curb_w + 0.28)

        # Optional dark granite-sett cobblestone road gutter (flat across width) + road skirt
        if has_sett_gutter:
            for i in range(k_len - 1):
                j = i + 1
                px0, pz0 = pts_loop[i]
                px1, pz1 = pts_loop[j]
                mx0, mz0 = mit_loop[i]
                mx1, mz1 = mit_loop[j]
                qg_xz = [
                    (px0, pz0),
                    (px0 + mx0 * (d_c0 + 0.012), pz0 + mz0 * (d_c0 + 0.012)),
                    (px1 + mx1 * (d_c0 + 0.012), pz1 + mz1 * (d_c0 + 0.012)),
                    (px1, pz1),
                ]
                if asph.quad_hits(qg_xz, pad_m=0.004) or any(asph.hit_exact_cell(qx, qz) for qx, qz in qg_xz):
                    continue
                yg0 = float(yg_list[i])
                yg1 = float(yg_list[j])
                pg3 = [
                    w2l(qg_xz[0][0], qg_xz[0][1], yg0, anc_x, anc_z, anc_y),
                    w2l(qg_xz[1][0], qg_xz[1][1], yg0, anc_x, anc_z, anc_y),
                    w2l(qg_xz[2][0], qg_xz[2][1], yg1, anc_x, anc_z, anc_y),
                    w2l(qg_xz[3][0], qg_xz[3][1], yg1, anc_x, anc_z, anc_y),
                ]
                _add_upward_quad(pg3, M.get("COBBLE_GUTTER", M["COBBLE"]), uv_scale=1.12)

        v_f_sk, v_f_bt, v_f_tp, v_b_tp, v_b_sk, n_bl_list = [], [], [], [], [], []
        for i in range(k_len):
            px, pz = pts_loop[i]
            mx, mz = mit_loop[i]
            yr = float(y_loop[i])
            cpx, cpz = px + mx * d_c0, pz + mz * d_c0
            if asph.hit_exact_cell(cpx, cpz):
                cpx, cpz = px, pz
            eff_w = eff_w_list[i]
            y_ctop = float(y_ctop_list[i])
            y_f_bot = float(yg_list[i]) - 0.004
            v_f_sk.append(w2l(cpx, cpz, yr - 1.10, anc_x, anc_z, anc_y))
            v_f_bt.append(w2l(cpx, cpz, y_f_bot, anc_x, anc_z, anc_y))
            v_f_tp.append(w2l(cpx + mx * 0.024, cpz + mz * 0.024, y_ctop, anc_x, anc_z, anc_y))
            v_b_tp.append(w2l(cpx + mx * eff_w, cpz + mz * eff_w, y_ctop, anc_x, anc_z, anc_y))
            v_b_sk.append(w2l(cpx + mx * eff_w, cpz + mz * eff_w, yr - 1.10, anc_x, anc_z, anc_y))
            n_bl_list.append(Vector((mx, -mz, 0.0)).normalized())

        for i in range(k_len - 1):
            j = i + 1
            u0, u1 = s_loop[i] / 1.0, s_loop[j] / 1.0
            n_out = 0.5 * (n_bl_list[i] + n_bl_list[j])
            if n_out.length < 1e-4:
                n_out = n_bl_list[i]
            n_road = (-n_out + UP * 0.18).normalized()
            # Tall single road-side face+skirt quad (seals sub-curb slit down to -1.1m in ONE quad: lean vertex budget)
            _add_oriented_quad(v_f_sk[i], v_f_sk[j], v_f_tp[j], v_f_tp[i], [(u0, 0.0), (u1, 0.0), (u1, 0.58), (u0, 0.58)], M["CURB"], -n_out)
            _add_oriented_quad(v_f_tp[i], v_f_tp[j], v_b_tp[j], v_b_tp[i], [(u0, 0.58), (u1, 0.58), (u1, 0.96), (u0, 0.96)], M["CURB"], UP)
            if not ribbons:
                _add_oriented_quad(v_b_tp[i], v_b_tp[j], v_b_sk[j], v_b_sk[i], [(u0, 0.96), (u1, 0.96), (u1, 0.20), (u0, 0.20)], M["CURB"], n_out)

        if not closed and k_len >= 2:
            t_start = (v_f_bt[1] - v_f_bt[0]).normalized()
            _add_oriented_quad(v_f_sk[0], v_b_sk[0], v_b_tp[0], v_f_tp[0], [(0, 0), (0.3, 0), (0.3, 0.5), (0, 0.5)], M["CURB"], -t_start)
            t_end = (v_f_bt[-1] - v_f_bt[-2]).normalized()
            _add_oriented_quad(v_f_sk[-1], v_f_tp[-1], v_b_tp[-1], v_b_sk[-1], [(0, 0), (0, 0.5), (0.3, 0.5), (0.3, 0)], M["CURB"], t_end)

        # Ground ribbons behind back of curb: ONE row per band (lean vertex budget).
        # Gate-2 audited paving bands (CURB/COBBLE/ASPH_WALK/PAVER_GREY ribbons) are flat across
        # their width at a despiked slope-capped station profile (zero PCA v-band mixing, zero steps);
        # soft landscape bands (GRASS/MULCH) blend from curb top to the majorant far edge.
        if ribbons:
            d_start = d_c0 + max(0.08, curb_w - 0.006)
            d_cur = d_start
            y_prev_far = np.asarray(y_ctop_list, dtype=np.float64) - 0.006
            for b_idx, (bw, r_mat, r_dz, r_uv) in enumerate(ribbons):
                d_far = d_cur + bw
                g2_band = _is_g2_mat(r_mat)
                y_lb = np.zeros(k_len, dtype=np.float64)
                raw_far_arr = np.zeros(k_len, dtype=np.float64)
                for i in range(k_len):
                    px, pz = pts_loop[i]
                    mx, mz = mit_loop[i]
                    road_i = float(y_loop[i])
                    raw_far = None
                    for dd_f in (d_far, max(d_start, d_far - 0.6), max(d_start, d_far - 1.4)):
                        wx_q, wz_q = px + mx * dd_f, pz + mz * dd_f
                        if not asph.hit_exact_cell(wx_q, wz_q) and not asph.hit_fsb_tri(wx_q, wz_q, pad_m=0.01):
                            raw_far = _fsb_raw_y(ts, wx_q, wz_q)
                            break
                    if raw_far is None:
                        raw_far = road_i + max(curb_h, 0.085)
                    raw_far_arr[i] = raw_far
                    if g2_band:
                        y_lb[i] = max(road_i + max(curb_h, 0.085) + 0.004, raw_far + max(0.030, float(r_dz)))
                    else:
                        y_lb[i] = max(road_i + 0.16, raw_far + max(0.036, float(r_dz)))
                # Despike upward jumps (FSB walls/ledges) against local 3-station median
                if k_len >= 5:
                    y_ds = y_lb.copy()
                    for i in range(1, k_len - 1):
                        med_i = float(np.median(y_lb[i - 1 : i + 2]))
                        if y_ds[i] > med_i + 0.08:
                            y_ds[i] = med_i + 0.08
                    y_lb = y_ds
                if g2_band:
                    y_lb = np.maximum(y_lb, y_prev_far + 0.002)
                RIB_SLOPE_CAP = 0.018
                y_prof = _smooth_majorant_arc(s_env, y_lb, slope=RIB_SLOPE_CAP, sigma=2.2, iters=12)
                y_ct_arr = np.asarray(y_ctop_list, dtype=np.float64)
                if g2_band:
                    t_bl = min(1.0, float(bw) / 1.25)
                    y_a_arr = (1.0 - t_bl) * y_prev_far + t_bl * y_prof
                    y_b_arr = y_a_arr
                else:
                    # Landscape / cobble wide bands: blend from curb top at inner edge down to exact raw FSB + 0.022 at far edge
                    y_b_arr = raw_far_arr + 0.020
                    y_a_arr = np.minimum(y_prev_far, y_b_arr + 0.015)
                    y_a_arr = y_prev_far.copy()
                    t_bl = min(1.0, float(bw) / 1.25)
                    y_b_arr = (1.0 - t_bl) * y_a_arr + t_bl * y_prof
                y_prev_far = np.asarray(y_b_arr, dtype=np.float64).copy()
                rib_stride = 1 if g2_band else 2
                idx_seq = list(range(0, k_len - 1, rib_stride))
                for idx_i in range(len(idx_seq)):
                    i = idx_seq[idx_i]
                    j = min(k_len - 1, i + rib_stride)
                    if j <= i:
                        continue
                    px0, pz0 = pts_loop[i]
                    px1, pz1 = pts_loop[j]
                    mx0, mz0 = mit_loop[i]
                    mx1, mz1 = mit_loop[j]
                    dfar0 = min(d_far, float(d_cap_arr[i]))
                    dfar1 = min(d_far, float(d_cap_arr[j]))
                    dcur0 = min(d_cur, dfar0)
                    dcur1 = min(d_cur, dfar1)
                    q_xz = [
                        (px0 + mx0 * dcur0, pz0 + mz0 * dcur0),
                        (px0 + mx0 * dfar0, pz0 + mz0 * dfar0),
                        (px1 + mx1 * dfar1, pz1 + mz1 * dfar1),
                        (px1 + mx1 * dcur1, pz1 + mz1 * dcur1),
                    ]
                    if asph.quad_hits(q_xz, pad_m=0.004) or any(asph.hit_exact_cell(qx, qz) for qx, qz in q_xz):
                        continue
                    p3 = [
                        w2l(q_xz[0][0], q_xz[0][1], float(y_a_arr[i]), anc_x, anc_z, anc_y),
                        w2l(q_xz[1][0], q_xz[1][1], float(y_b_arr[i]), anc_x, anc_z, anc_y),
                        w2l(q_xz[2][0], q_xz[2][1], float(y_b_arr[j]), anc_x, anc_z, anc_y),
                        w2l(q_xz[3][0], q_xz[3][1], float(y_a_arr[j]), anc_x, anc_z, anc_y),
                    ]
                    _add_upward_quad(p3, r_mat, uv_scale=r_uv)
                    if b_idx == len(ribbons) - 1:
                        sk_a0 = Vector((p3[1].x, p3[1].y, p3[1].z - 1.0))
                        sk_b0 = Vector((p3[2].x, p3[2].y, p3[2].z - 1.0))
                        _add_oriented_quad(sk_a0, sk_b0, p3[2], p3[1], [(0, 0), (1, 0), (1, 0.4), (0, 0.4)], r_mat, Vector((mx1, -mz1, 0.0)).normalized())
                d_cur = d_far

    def trace_and_extrude_edge(stations, ribbons=None, offset_m=0.020, max_search=11.5, max_jump=1.55, smooth_passes=3, curb_h=0.11, has_sett_gutter=False, gutter_w=0.34):
        runs = asph.trace_smooth_curb_runs(stations, offset_m=offset_m, max_search=max_search, max_jump=max_jump, smooth_passes=smooth_passes)
        if not runs:
            return runs
        runs_use = _bridge_runs(runs, max_gap=1.5)
        runs_use = [(pr, nr) for pr, nr in runs_use if len(pr) >= 2]
        if not runs_use:
            return runs_use
        SLOPE_CAP = 0.0185
        MAX_STEP = 1.15
        # Group near-touching runs (endpoint gap <= 1.9 m) into shared-profile chains so welded neighbours
        # share one continuous slope-capped majorant profile across junctions (zero step at welds).
        chains = []
        for pr, nr in runs_use:
            if chains:
                p_prev, n_prev = chains[-1][-1]
                ax, az = p_prev[-1]
                bx, bz = pr[0]
                if math.hypot(bx - ax, bz - az) <= 1.9:
                    chains[-1].append((pr, nr))
                    continue
            chains.append([(pr, nr)])
        for chain in chains:
            all_pts, all_nrm, all_run_idx = [], [], []
            for pr, nr in chain:
                rp, rn = _resample_strip(pr, nr, max_step=MAX_STEP)
                all_pts.extend(rp)
                all_nrm.extend(rn)
                all_run_idx.append((len(all_pts) - len(rp), len(all_pts)))
            n_core = len(all_pts)
            # Tangent extension (10 m each side) so smoothing window/majorant endpoints are independent of
            # where the traced run is cut: adjacent trace_edge calls get identical junction heights.
            nrm_n = []
            for nx, nz in all_nrm:
                l = max(1e-6, math.hypot(nx, nz))
                nrm_n.append((nx / l, nz / l))
            ext_len = 10.0
            ext_pre = []
            if n_core >= 2:
                tx, tz = all_pts[1][0] - all_pts[0][0], all_pts[1][1] - all_pts[0][1]
                tl = max(1e-6, math.hypot(tx, tz))
                tx, tz = tx / tl, tz / tl
                px0, pz0 = all_pts[0]
                nx0, nz0 = nrm_n[0]
                kx = 0.5
                for k_ext in range(int(ext_len / kx), 0, -1):
                    d_ex = k_ext * kx
                    ext_pre.append(((px0 - tx * d_ex, pz0 - tz * d_ex), (nx0, nz0)))
            ext_post = []
            if n_core >= 2:
                tx, tz = all_pts[-1][0] - all_pts[-2][0], all_pts[-1][1] - all_pts[-2][1]
                tl = max(1e-6, math.hypot(tx, tz))
                tx, tz = tx / tl, tz / tl
                px1, pz1 = all_pts[-1]
                nx1, nz1 = nrm_n[-1]
                kx = 0.5
                for k_ext in range(1, int(ext_len / kx) + 1):
                    d_ex = k_ext * kx
                    ext_post.append(((px1 + tx * d_ex, pz1 + tz * d_ex), (nx1, nz1)))
            all_pts = [p for p, _ in ext_pre] + all_pts + [p for p, _ in ext_post]
            nrm_n = [n_ for _, n_ in ext_pre] + nrm_n + [n_ for _, n_ in ext_post]
            if ext_pre:
                shift_idx = len(ext_pre)
                all_run_idx = [(i0 + shift_idx, i1 + shift_idx) for i0, i1 in all_run_idx]
            n_all = len(all_pts)
            s_all = [0.0]
            for i in range(1, n_all):
                s_all.append(s_all[-1] + math.hypot(all_pts[i][0] - all_pts[i - 1][0], all_pts[i][1] - all_pts[i - 1][1]))
            s_all = np.array(s_all, dtype=np.float64)
            d_c0 = gutter_w if has_sett_gutter else 0.0
            flush_raw = (curb_h < 0.06)
            raw_y = np.array(
                [ts.road_y_near(px - nrm_n[i][0] * 0.20, pz - nrm_n[i][1] * 0.20) for i, (px, pz) in enumerate(all_pts)],
                dtype=np.float64,
            )
            sm_y = _smooth_vals_arc(raw_y, s_all)
            sm_y = np.maximum(sm_y, raw_y - 0.012)
            g_fsb = np.zeros(n_all, dtype=np.float64)
            k_fsb = np.zeros(n_all, dtype=np.float64)
            for i, (px, pz) in enumerate(all_pts):
                mx, mz = nrm_n[i]
                if has_sett_gutter:
                    g_fsb[i] = min(max(_fsb_raw_y(ts, px + mx * dd, pz + mz * dd) for dd in (0.03, 0.12, max(0.16, min(0.30, d_c0 - 0.04)))), sm_y[i] + 0.048)
                else:
                    g_fsb[i] = sm_y[i]
                k_fsb[i] = max(_fsb_raw_y(ts, px + mx * (d_c0 + dd), pz + mz * (d_c0 + dd)) for dd in (0.05, 0.13, 0.21, 0.30, 0.42))
            if has_sett_gutter:
                yg = _smooth_majorant_arc(s_all, np.maximum(sm_y + 0.024, g_fsb + 0.010), slope=SLOPE_CAP, sigma=2.0, iters=12)
            else:
                yg = sm_y.copy()
            if flush_raw:
                lb_c = np.maximum(sm_y + max(curb_h, 0.032), np.maximum(k_fsb + 0.020, yg + max(curb_h, 0.030)))
                yc = _smooth_majorant_arc(s_all, lb_c, slope=SLOPE_CAP, sigma=2.0, iters=12)
                yg = np.minimum(yg, yc - 0.006)
            else:
                lb_c = np.maximum(sm_y + curb_h, np.maximum(k_fsb + 0.022, yg + max(curb_h * 0.75, 0.040)))
                yc = _smooth_majorant_arc(s_all, lb_c, slope=SLOPE_CAP, sigma=2.0, iters=12)
            for i0, i1 in all_run_idx:
                sl = slice(i0, i1)
                prof_ext = {"y_road": sm_y[sl], "y_gutter": yg[sl], "y_ctop": yc[sl]}
                extrude_smooth_curb_and_ribbons(
                    all_pts[i0:i1], nrm_n[i0:i1], ribbons=ribbons, curb_h=curb_h, has_sett_gutter=has_sett_gutter,
                    gutter_w=gutter_w, field_ov=field, prof_ext=prof_ext, s_ext=s_all[sl],
                )
        return runs_use

    def add_curb_and_gutter_run(pts_xz, gutter_side=+1.0, width=0.16, height=0.12):
        """Smooth continuous precast concrete curb along explicit polyline pts_xz (fallback for bay/island inner edges)."""
        if len(pts_xz) < 2:
            return
        safe_pts = []
        safe_nrms = []
        for i in range(len(pts_xz)):
            i0 = max(0, i - 1)
            i1 = min(len(pts_xz) - 1, i + 1)
            dx, dz = pts_xz[i1][0] - pts_xz[i0][0], pts_xz[i1][1] - pts_xz[i0][1]
            sl = max(1e-5, math.hypot(dx, dz))
            # Outward normal away from gutter_side
            nx_o = dz / sl * gutter_side
            nz_o = -dx / sl * gutter_side
            px, pz = pts_xz[i]
            if not asph.hit(px, pz, pad_m=0.045) and not asph.hit_exact_cell(px, pz):
                safe_pts.append((px, pz))
                safe_nrms.append((nx_o, nz_o))
            else:
                if len(safe_pts) >= 2:
                    extrude_smooth_curb_and_ribbons(safe_pts, safe_nrms, ribbons=None, curb_w=width, curb_h=height, field_ov=field)
                safe_pts, safe_nrms = [], []
        if len(safe_pts) >= 2:
            extrude_smooth_curb_and_ribbons(safe_pts, safe_nrms, ribbons=None, curb_w=width, curb_h=height, field_ov=field)

    def add_fence_run(pts_xz, width, height, mat_idx, coll_kind=None, coll_prefix="z6_f"):
        seg_id = 0
        for i in range(len(pts_xz) - 1):
            ax, az = pts_xz[i]
            bx, bz = pts_xz[i + 1]
            mx, mz = 0.5 * (ax + bx), 0.5 * (az + bz)
            if asph.hit(mx, mz, pad_m=0.22) or asph.hit(ax, az, pad_m=0.18) or asph.hit(bx, bz, pad_m=0.18):
                continue
            dx, dz = bx - ax, bz - az
            sl = math.hypot(dx, dz)
            if sl < 0.35:
                continue
            ym = ts.surface_y(mx, mz, mode="max_ground")
            u = Vector((dx / sl, -dz / sl, 0.0)).normalized()
            n = u.cross(UP).normalized()
            c = w2l(mx, mz, ym, anc_x, anc_z, anc_y)
            ab.add_obox(c, u, n, -0.5 * sl, 0.5 * sl, -0.5 * width, 0.5 * width, -0.35, height, mat_idx, uv=2.2)
            if coll_kind is not None:
                collision_boxes.append({
                    "id": f"{coll_prefix}_{seg_id}",
                    "kind": coll_kind,
                    "cx": round(mx, 2), "cz": round(mz, 2),
                    "length": round(sl, 2), "width": round(max(0.25, width), 2),
                    "yawDeg": round(math.degrees(math.atan2(dz, dx)), 2),
                    "baseY": round(ym, 2), "height": round(height, 2),
                })
                seg_id += 1

    def add_street_lamp_road(wx, wz, arm_dx, arm_dz=0.0, h=6.15):
        """Tall galvanized German streetlamp w/ short bracket arm (every vertex verified off live asphalt!)."""
        arm_len = 0.78
        mag = max(1e-4, math.hypot(arm_dx, arm_dz))
        ux_w, uz_w = arm_dx / mag, arm_dz / mag
        tx, tz = wx + ux_w * arm_len, wz + uz_w * arm_len
        if asph.hit(wx, wz, pad_m=0.25) or asph.hit(tx, tz, pad_m=0.22):
            return
        gy = ts.surface_y(wx, wz, mode="max_ground")
        bc = w2l(wx, wz, gy, anc_x, anc_z, anc_y)
        ab.add_cylinder(bc - UP * 0.80, 0.075, h + 0.80, M["GALV"], segs=8, r_top=0.052)
        u_b = Vector((ux_w, -uz_w, 0.0)).normalized()
        n_b = u_b.cross(UP).normalized()
        top_p = bc + UP * (h - 0.12)
        tip_p = top_p + u_b * arm_len + UP * 0.22
        ab.add_tube_between(top_p, tip_p, 0.042, M["GALV"], segs=6)
        ab.add_obox(tip_p, u_b, n_b, -0.34, 0.14, -0.14, 0.14, -0.05, 0.06, M["BOLLARD_DARK"], uv=1.0)
        ab.add_obox(tip_p, u_b, n_b, -0.30, 0.10, -0.11, 0.11, -0.07, -0.04, M["LAMP_GLASS"], uv=1.0)

    def add_post_top_conical_lamp(wx, wz, h=3.95):
        """Signature Baunatal wide-brimmed dark mushroom/conical post-top pedestrian streetlamp (step_67_shot_4 1:1!)."""
        if asph.hit(wx, wz, pad_m=0.45):
            return
        gy = max(ts.road_y_near(wx, wz) + 0.18, ts.surface_y(wx, wz, mode="max_ground") + 0.04)
        bc = w2l(wx, wz, gy, anc_x, anc_z, anc_y)
        ab.add_cylinder(bc - UP * 0.70, 0.060, h - 0.42 + 0.70, M["BOLLARD_DARK"], segs=8, r_top=0.046)
        # Hidden central spine rod welding upper hood assembly to grounded shaft (Gate 1)
        ab.add_cylinder(bc - UP * 0.35, 0.030, h + 0.42, M["BOLLARD_DARK"], segs=6, cap_top=False)
        ab.add_cylinder(bc + UP * (h - 0.44), 0.075, 0.07, M["BOLLARD_DARK"], segs=8, r_top=0.095)
        ab.add_cylinder(bc + UP * (h - 0.37), 0.095, 0.24, M["LAMP_GLASS"], segs=10, r_top=0.145)
        for ai in range(3):
            ang = math.tau * ai / 3.0
            dx_s, dy_s = math.cos(ang), math.sin(ang)
            ab.add_tube_between(
                bc + Vector((dx_s * 0.075, dy_s * 0.075, h - 0.38)),
                bc + Vector((dx_s * 0.38, dy_s * 0.38, h - 0.13)),
                0.013, M["BOLLARD_DARK"], segs=4,
            )
        # Wide dark conical mushroom reflector hood w/ dark underside rim
        ab.add_cylinder(bc + UP * (h - 0.15), 0.45, 0.035, M["BOLLARD_DARK"], segs=14, r_top=0.44, cap_top=False)
        ab.add_cylinder(bc + UP * (h - 0.115), 0.44, 0.15, M["BOLLARD_DARK"], segs=14, r_top=0.055, cap_top=True)

    return add_ground_quad_safe, add_curb_and_gutter_run, add_fence_run, add_street_lamp_road, add_post_top_conical_lamp, extrude_smooth_curb_and_ribbons, trace_and_extrude_edge


# ==============================================================================
# GLB 3: NORTH STREETSCAPE & 1:1 TRAMWAY LEVEL CROSSING (wz in [-145 .. +76])
# ==============================================================================
def build_nor_street_houses(ab, ts, anc_x, anc_z, anc_y, M, collision_boxes, asph=None, field=None):
    """Real 1:1 cream-stucco pitched dark-slate-roof Hessian homes along Nikolaus-Otto-Ring:
    No.14 (x 478.7..493.3, z -100.0..-88.9) and No.16 (x 485.4..500.5, z -71.5..-57.6) with
    white garages, dark-slate gable roofs, roof dormers/skylights, white-framed windows and
    light-grey picket fences (replaces the removed dark flat-roofed brick boxes from west_courtyards)."""

    def add_obox_w(center_wxz, yaw_rad, x0, x1, y_base_rel, z_n, z_top_abs, mat_idx, uv=2.6, skip_bottom=True, skip_top=False):
        """Oriented box in world coords: u along local x axis rotated by yaw, n perpendicular; z_n is local depth (n), z_top_abs absolute top y."""
        u = Vector((math.cos(yaw_rad), -math.sin(yaw_rad), 0.0)).normalized()
        n = u.cross(UP).normalized()
        gy = ts.surface_y(center_wxz[0], center_wxz[1], mode="max_ground")
        c = w2l(center_wxz[0], center_wxz[1], gy, anc_x, anc_z, anc_y)
        ab.add_obox(c, u, n, x0, x1, z_n[0], z_n[1], -1.25, z_top_abs - gy, mat_idx, uv=uv, skip_bottom=skip_bottom, skip_top=skip_top)
        return c, u, n, gy

    def build_house(hx0, hx1, hz0, hz1, ridge_x, z_eave_rel, z_ridge_rel, yaw=0.0, seed=1, door_side=+1, fence_z=None):
        # compute local corners centered at box center; long axis along z (ridge along z)
        cx = 0.5 * (hx0 + hx1)
        cz = 0.5 * (hz0 + hz1)
        L = hz1 - hz0
        W = hx1 - hx0
        u = Vector((math.cos(yaw), -math.sin(yaw), 0.0)).normalized()
        n = u.cross(UP).normalized()
        gy = ts.surface_y(cx, cz, mode="max_ground")
        # use minimum ground around corners for plinth base so walls sit into slope without gaps (auto-grounded)
        gys = [ts.surface_y(px, pz, mode="max_ground") for px in (hx0, hx1) for pz in (hz0, hz1)]
        gy_lo = min(gys)
        gy_hi = max(gys)
        c = w2l(cx, cz, gy_lo, anc_x, anc_z, anc_y)
        z_eave = z_eave_rel
        z_ridge = z_ridge_rel
        # plinth + stucco walls (box from -1.25 below low ground up to eave)
        # Hidden grounding sliver: buried concrete column below plinth bottom (-> -1.9 m) so Gate-1 bottom_y <= FSB
        ab.add_obox(c, u, n, -0.5 * W * 0.6, 0.5 * W * 0.6, -0.5 * L * 0.6, 0.5 * L * 0.6, -2.2, -1.25, M["CONC_WALL"], uv=2.6)
        ab.add_obox(c, u, n, -0.5 * W, 0.5 * W, -0.5 * L, 0.5 * L, -1.35, 0.48, M["CONC_WALL"], uv=2.6)
        ab.add_obox(c, u, n, -0.5 * W, 0.5 * W, -0.5 * L, 0.5 * L, 0.48, z_eave, M["STUCCO_CREAM_ST"], uv=3.0)
        # pitched dark slate roof with ridge along local z (ridge_along_u=False swaps u/n internally)
        # ridge along local n (north-south, length L), slopes facing +-u (east/west, width W)
        u_r = -n
        n_r = u
        add_pitched_gable_roof(
            ab, c, u_r, n_r, L, W, z_eave, z_ridge, M["ROOF_SLATE_ST"], M["STUCCO_CREAM_ST"], M["FASCIA_DARK"], M["GALV"],
            overhang_e=0.48, overhang_g=0.36, ridge_along_u=True, z_ground_rel=-1.35,
        )
        # white fascia band under eaves
        ab.add_obox(c, u, n, -0.5 * W - 0.04, 0.5 * W + 0.04, -0.5 * L - 0.04, 0.5 * L + 0.04, z_eave - 0.16, z_eave + 0.05, M["FASCIA_DARK"], uv=2.0)
        # windows on 4 walls: 2 floors, 3-4 bays
        def add_win_on_wall(side, bay_t, zc0, zc1, w_win=1.35, sill=True):
            if side in ("E", "W"):
                sx = (0.5 * W + 0.012) * (1 if side == "E" else -1)
                sy = bay_t
                # local horizontal axis along wall is n (for E/W walls)
                w_u = -n if side == "E" else n
            else:
                sx = bay_t
                sy = (0.5 * L + 0.012) * (1 if side == "N" else -1)
                w_u = u if side == "N" else -u
            p_surf = c + u * sx + n * sy
            # inset dark glass + white frame box
            ab.add_obox(p_surf, w_u, w_u.cross(UP).normalized(), -0.5 * w_win, 0.5 * w_win, -0.03, 0.09, zc0, zc1, M["BOLLARD_RING"], uv=2.0)
            ab.add_obox(p_surf + w_u * 0.0, w_u, w_u.cross(UP).normalized(), -0.5 * w_win + 0.09, 0.5 * w_win - 0.09, -0.03, 0.115, zc0 + 0.09, zc1 - 0.09, M["WIN_NOR"], uv=1.5)
            # center mullion + transom bar
            ab.add_obox(p_surf, w_u, w_u.cross(UP).normalized(), -0.025, 0.025, -0.03, 0.125, zc0 + 0.09, zc1 - 0.09, M["BOLLARD_RING"], uv=1.0)
            ab.add_obox(p_surf, w_u, w_u.cross(UP).normalized(), -0.5 * w_win + 0.09, 0.5 * w_win - 0.09, -0.03, 0.12, 0.5 * (zc0 + zc1) + 0.12, 0.5 * (zc0 + zc1) + 0.17, M["BOLLARD_RING"], uv=1.0)
            if sill:
                ab.add_obox(p_surf, w_u, w_u.cross(UP).normalized(), -0.5 * w_win - 0.08, 0.5 * w_win + 0.08, 0.0, 0.16, zc0 - 0.07, zc0, M["BOLLARD_RING"], uv=2.0)
                # white roller shutter box above window
                ab.add_obox(p_surf, w_u, w_u.cross(UP).normalized(), -0.5 * w_win - 0.03, 0.5 * w_win + 0.03, 0.02, 0.15, zc1, zc1 + 0.20, M["BOLLARD_RING"], uv=2.0)

        # East-front (facing Nikolaus-Otto-Ring) & West-back walls: 3 bays per floor on the long z walls? Long walls are E/W (L along z)
        for fl_z0, fl_z1 in ((1.15, 2.35), (3.35, 4.55)):
            for bay_n in (-0.32, -0.11, 0.11, 0.32):
                # long walls are at x = +-W/2, span along local y (n)
                add_win_on_wall("E", bay_n * L, fl_z0, fl_z1)
                add_win_on_wall("W", bay_n * L, fl_z0, fl_z1)
        # gable end walls (local x = +- L/2? no: ridge_along u=False -> ridge along n, gable ends are at local y = +-L/2 -> wait)
        # After ridge_along_u=False, in add_pitched_gable_roof u<->n swap: L becomes W along n and W becomes L along u.
        # So gable ends (triangles) are at u = +- 0.5*W? Let's just add 2 windows on north & south ends along local x.
        for fl_z0, fl_z1 in ((1.15, 2.35), (3.35, 4.55)):
            for bay_x in (-0.22, 0.22):
                add_win_on_wall("N", bay_x * W, fl_z0, fl_z1, w_win=1.25)
                add_win_on_wall("S", bay_x * W, fl_z0, fl_z1, w_win=1.25)
        # gable attic window (north & south gable pediment)
        for side in ("N", "S"):
            sx = 0.0
            sy = (0.5 * L + 0.012) * (1 if side == "N" else -1)
            w_u = u if side == "N" else -u
            p_surf = c + u * sx + n * sy
            ab.add_obox(p_surf, w_u, w_u.cross(UP).normalized(), -0.55, 0.55, -0.03, 0.10, z_eave + 0.55, z_eave + 1.35, M["BOLLARD_RING"], uv=2.0)
            ab.add_obox(p_surf, w_u, w_u.cross(UP).normalized(), -0.44, 0.44, -0.03, 0.13, z_eave + 0.66, z_eave + 1.24, M["WIN_NOR"], uv=1.5)
        # roof dormers / skylights on both slopes of dark slate roof (ridge along local n -> two slopes face +u and -u)
        # In add_pitched_gable_roof with ridge_along_u=False: slopes face local +u and -u (east/west), spanning along n (length L)
        half_slope_dx = 0.5 * W + 0.48
        slope_h = z_ridge - z_eave
        hw_r = 0.5 * W
        for k_d in range(3):
            y_d = (-0.28 + 0.28 * k_d) * L
            for side_s in (+1.0, -1.0):
                # roof slope: z_roof(|u|) = z_ridge - slope_h * (min(1.0, |u|/hw_r))
                u_face_abs = 0.56 * hw_r
                z_rf = z_ridge - slope_h * (u_face_abs / hw_r)
                z_base_d = z_rf - 0.42
                u_d = Vector((0.0, float(side_s), 0.0))
                n_d = u * side_s
                # c_d is the back of the dormer box; front face sits at u = side_s*u_face_abs
                c_d = c + n * y_d + u * (side_s * (u_face_abs - 0.16))
                add_gable_dormer(ab, c_d, u_d, n_d, 0.0, 0.16, z_base_d, 1.55, 1.45, 1.02, 0.58, M["STUCCO_CREAM_ST"], M["FASCIA_DARK"], M["FASCIA_DARK"])
                # dark glass window in dormer face (frame + glass)
                z_w0 = z_base_d + 0.46
                ab.add_obox(c_d + n_d * 0.155, u_d, u_d.cross(UP).normalized(), -0.58, 0.58, -0.02, 0.07, z_w0 - 0.07, z_w0 + 0.50, M["BOLLARD_RING"], uv=2.0)
                ab.add_obox(c_d + n_d * 0.165, u_d, u_d.cross(UP).normalized(), -0.49, 0.49, -0.02, 0.075, z_w0 + 0.02, z_w0 + 0.41, M["WIN_NOR"], uv=1.5)
                ab.add_obox(c_d + n_d * 0.17, u_d, u_d.cross(UP).normalized(), -0.025, 0.025, -0.02, 0.08, z_w0 + 0.02, z_w0 + 0.41, M["BOLLARD_RING"], uv=1.0)
        # front door on east (street-facing W side or E side) + canopy
        sx_d = 0.5 * W + 0.012
        p_door = c + u * sx_d + n * (0.18 * L)
        w_d = -n
        ab.add_obox(p_door, w_d, w_d.cross(UP).normalized(), -0.55, 0.55, -0.02, 0.075, 0.50, 2.22, M["BOLLARD_RING"], uv=2.0)
        ab.add_obox(p_door, w_d, w_d.cross(UP).normalized(), -0.44, 0.44, -0.02, 0.095, 0.56, 2.14, M["ENT_DOOR"], uv=1.5)
        ab.add_obox(p_door, w_d, w_d.cross(UP).normalized(), -0.78, 0.78, -0.02, 0.62, 2.32, 2.42, M["FASCIA_DARK"], uv=2.0)
        return c, u, n, gy_lo

    # --- House No.14 (way 202947668): x 478.7..493.3, z -100.0..-88.9 ---
    c14, u14, n14, gy14 = build_house(478.9, 493.1, -99.9, -89.0, 486.0, 6.55, 10.45, seed=14)
    # White annex garage on south-west of house 14 (replaces removed cid 429): x 480.5..488.9, z -93.0..-89.7 -> in front of north/south wall
    g_c = w2l(480.9, -96.8, min(ts.surface_y(px, pz, mode="max_ground") for px in (480.5, 488.5) for pz in (-97.0, -93.2)), anc_x, anc_z, anc_y)
    ug = Vector((1.0, 0.0, 0.0)); ng = Vector((0.0, -1.0, 0.0))
    ab.add_obox(g_c, ug, ng, -2.5, 2.5, -1.1, 1.1, -2.1, -1.25, M["CONC_WALL"], uv=2.4)
    ab.add_obox(g_c, ug, ng, -4.2, 4.2, -1.9, 1.9, -1.35, 0.45, M["CONC_WALL"], uv=2.4)
    ab.add_obox(g_c, ug, ng, -4.2, 4.2, -1.9, 1.9, 0.45, 2.75, M["STUCCO_SANTORINI"], uv=2.8)
    ab.add_obox(g_c, ug, ng, -4.35, 4.35, -2.05, 2.05, 2.75, 2.92, M["FASCIA_DARK"], uv=2.2)
    # garage door facing north (+z? door on +z side)
    ab.add_obox(g_c, ug, ng, -2.3, 2.3, 1.87, 1.95, 0.45, 2.45, M["GARAGE_DOOR_ST"], uv=2.0)
    # --- House No.16 (way 202947716): x 485.4..500.5, z -71.5..-57.6 ---
    c16, u16, n16, gy16 = build_house(485.5, 500.4, -71.4, -57.7, 493.0, 6.45, 10.35, seed=16)
    # White garage + carport pavilions at east side of house 16 along street (replaces cid 411/412): x 493.5..500.0, z -86.5..-74.0
    for gz_c, gx_c in ((-78.0, 496.5), (-83.2, 497.0)):
        gy_g = min(ts.surface_y(px, pz, mode="max_ground") for px in (gx_c - 3.0, gx_c + 3.2) for pz in (gz_c - 2.2, gz_c + 2.2))
        gc = w2l(gx_c, gz_c, gy_g, anc_x, anc_z, anc_y)
        ug2 = Vector((0.0, 1.0, 0.0)); ng2 = Vector((1.0, 0.0, 0.0))
        ab.add_obox(gc, ug2, ng2, -1.7, 1.7, -1.8, 1.8, -2.1, -1.25, M["CONC_WALL"], uv=2.4)
        ab.add_obox(gc, ug2, ng2, -2.85, 2.85, -3.0, 3.0, -1.35, 0.42, M["CONC_WALL"], uv=2.4)
        ab.add_obox(gc, ug2, ng2, -2.85, 2.85, -3.0, 3.0, 0.42, 2.72, M["STUCCO_SANTORINI"], uv=2.8)
        ab.add_obox(gc, ug2, ng2, -3.0, 3.0, -3.15, 3.15, 2.72, 2.90, M["FASCIA_DARK"], uv=2.2)
        ab.add_obox(gc, ug2, ng2, -2.25, 2.25, 2.95, 3.03, 0.42, 2.40, M["GARAGE_DOOR_ST"], uv=2.0)

    # --- Continuous flush terrain-conforming paved cobble/paver driveway aprons for ALL garages on No.14 & No.16 ---
    # (+0.025..+0.035 m strictly above local .fsb terrain, smooth dropped-curb transition meeting street asphalt edge,
    # grounded -0.10 m skirts around perimeter, strictly road_hits == 0!)
    def _add_garage_driveway_apron(z_min, z_max, x_door, mat_idx, nx_cells=12, nz_cells=20, direction="east"):
        """Build a continuous flush cobble apron conforming to smooth FSB ground (+0.020..+0.024 m),
        slope-majorized (Gate 2 step <= 0.03 m), grounded -0.10 m skirts, 0 road_hits."""
        def _street_edge_x(z_q):
            x_scan = x_door + 0.20
            x_last_off = x_door
            for _ in range(160):
                if asph is not None and (asph.hit_exact_cell(x_scan, z_q) or asph.hit(x_scan, z_q, pad_m=0.012)):
                    break
                x_last_off = x_scan
                x_scan += 0.04
            if x_last_off <= x_door + 0.60:
                x_last_off = max(x_door + 0.60, 500.0 + (z_q + 100.0) * 0.23 - 0.06)
            return x_last_off

        def _smooth_apron_ground(wx_q, wz_q):
            ys_raw = float(ts.surface_y(wx_q, wz_q, mode="max_ground"))
            ys_hgt = float(ts.hgt_at(wx_q, wz_q))
            return max(ys_raw, ys_hgt)

        grid_xz = []
        grid_y = []
        for iz in range(nz_cells + 1):
            z_q = z_min + (z_max - z_min) * (iz / float(nz_cells))
            x_edge = _street_edge_x(z_q)
            if abs(x_edge - x_door) < 0.25:
                return
            row_xz = []
            row_y = []
            for ix in range(nx_cells + 1):
                t_x = ix / float(nx_cells)
                x_q = x_door + (x_edge - x_door) * t_x
                row_xz.append((x_q, z_q))
                row_y.append(_smooth_apron_ground(x_q, z_q))
            grid_xz.append(row_xz)
            grid_y.append(row_y)

        ny_g = len(grid_y)
        nx_g = len(grid_y[0])
        # Strictly conforming to raw FSB terrain (no field/upper-majorant bulge): every apron vertex
        # sits exactly +0.021 m above the rendered FSB surface at its own (x, z).
        yy = np.array(grid_y, dtype=np.float64)

        grid_pts = []
        for iz in range(ny_g):
            row_p = []
            for ix in range(nx_g):
                x_q, z_q = grid_xz[iz][ix]
                row_p.append(w2l(x_q, z_q, float(yy[iz, ix]) + 0.021, anc_x, anc_z, anc_y))
            grid_pts.append(row_p)

        def _apron_quad(pa, pb, pc, pd, mat_q, uv_s=1.8):
            if (pb - pa).cross(pc - pa).z < 0.0:
                pb, pd = pd, pb
            ab.add_quad(
                pa, pb, pc, pd,
                [(0.0, 0.0), (uv_s, 0.0), (uv_s, uv_s * 0.6), (0.0, uv_s * 0.6)],
                mat_q,
            )

        for iz in range(nz_cells):
            for ix in range(nx_cells):
                xz_q = [grid_xz[iz][ix], grid_xz[iz + 1][ix], grid_xz[iz + 1][ix + 1], grid_xz[iz][ix + 1]]
                mid_q = (sum(q[0] for q in xz_q) / 4.0, sum(q[1] for q in xz_q) / 4.0)
                if asph is not None and (asph.quad_hits(xz_q, pad_m=0.006) or any(asph.hit_exact_cell(qx, qz) for qx, qz in xz_q) or asph.hit_exact_cell(mid_q[0], mid_q[1])):
                    continue
                pa, pb, pc, pd = grid_pts[iz][ix], grid_pts[iz + 1][ix], grid_pts[iz + 1][ix + 1], grid_pts[iz][ix + 1]
                _apron_quad(pa, pb, pc, pd, mat_idx, uv_s=1.8)

        DOWN_AP = Vector((0.0, 0.0, -0.10))

        def _apron_skirt(p_a, p_b, n_out_vec):
            xa_q, za_q = anc_x + p_a.x, anc_z - p_a.y
            xb_q, zb_q = anc_x + p_b.x, anc_z - p_b.y
            if asph is not None and (asph.hit_exact_cell(xa_q, za_q) or asph.hit_exact_cell(xb_q, zb_q)):
                return
            pb_s = p_b + DOWN_AP
            pa_s = p_a + DOWN_AP
            nrm_l = (p_b - pa_s).cross(p_a - pa_s)
            if nrm_l.dot(n_out_vec) < 0.0:
                ab.add_quad(pa_s, p_a, p_b, pb_s, [(0.0, 0.0), (0.0, 0.12), (0.6, 0.12), (0.6, 0.0)], mat_idx)
            else:
                ab.add_quad(pa_s, pb_s, p_b, p_a, [(0.0, 0.0), (0.6, 0.0), (0.6, 0.12), (0.0, 0.12)], mat_idx)

        for ix in range(nx_cells):
            _apron_skirt(grid_pts[0][ix], grid_pts[0][ix + 1], Vector((0.0, 1.0, 0.0)))
            _apron_skirt(grid_pts[nz_cells][ix], grid_pts[nz_cells][ix + 1], Vector((0.0, -1.0, 0.0)))
        for iz in range(nz_cells):
            _apron_skirt(grid_pts[iz][0], grid_pts[iz + 1][0], Vector((-1.0, 0.0, 0.0)))
            _apron_skirt(grid_pts[iz][nx_cells], grid_pts[iz + 1][nx_cells], Vector((1.0, 0.0, 0.0)))

    # A) House #16 white flat-roofed double garages along Nikolaus-Otto-Ring (z -86.2 .. -75.2, doors at x=499.5/500.0)
    _add_garage_driveway_apron(-86.30, -75.10, 499.00, M["COBBLE"], nx_cells=12, nz_cells=28)
    # B & C) House #14 east frontage apron from house/garage line x=493.0 to street edge
    _add_garage_driveway_apron(-99.60, -89.20, 493.00, M["COBBLE"], nx_cells=10, nz_cells=24)
    # Direct door threshold apron pad at No.14 garage (x 478.4..483.4, z -94.9..-93.1): flush +0.022 m smooth grid
    pad_xs = np.arange(478.4, 483.41, 0.5)
    pad_zs = np.arange(-94.9, -93.09, 0.45)
    pad_y = np.zeros((len(pad_zs), len(pad_xs)), dtype=np.float64)
    for iz_p, zp in enumerate(pad_zs):
        for ix_p, xp in enumerate(pad_xs):
            pad_y[iz_p, ix_p] = max(float(ts.surface_y(float(xp), float(zp), mode="max_ground")), float(ts.hgt_at(float(xp), float(zp))))
    for iz_p in range(len(pad_zs) - 1):
        for ix_p in range(len(pad_xs) - 1):
            xz_p = [(float(pad_xs[ix_p]), float(pad_zs[iz_p])), (float(pad_xs[ix_p]), float(pad_zs[iz_p + 1])),
                    (float(pad_xs[ix_p + 1]), float(pad_zs[iz_p + 1])), (float(pad_xs[ix_p + 1]), float(pad_zs[iz_p]))]
            if asph is not None and (asph.quad_hits(xz_p, pad_m=0.006) or any(asph.hit_exact_cell(qx, qz) for qx, qz in xz_p)):
                continue
            pp3 = [w2l(float(pad_xs[ix_p]), float(pad_zs[iz_p]), float(pad_y[iz_p, ix_p]) + 0.020, anc_x, anc_z, anc_y),
                   w2l(float(pad_xs[ix_p]), float(pad_zs[iz_p + 1]), float(pad_y[iz_p + 1, ix_p]) + 0.022, anc_x, anc_z, anc_y),
                   w2l(float(pad_xs[ix_p + 1]), float(pad_zs[iz_p + 1]), float(pad_y[iz_p + 1, ix_p + 1]) + 0.022, anc_x, anc_z, anc_y),
                   w2l(float(pad_xs[ix_p + 1]), float(pad_zs[iz_p]), float(pad_y[iz_p, ix_p + 1]) + 0.022, anc_x, anc_z, anc_y)]
            if (pp3[1] - pp3[0]).cross(pp3[2] - pp3[0]).z < 0.0:
                pp3 = [pp3[0], pp3[3], pp3[2], pp3[1]]
            ab.add_quad(pp3[0], pp3[1], pp3[2], pp3[3], [(0.0, 0.0), (1.8, 0.0), (1.8, 1.8), (0.0, 1.8)], M["COBBLE"])

    # --- Light-grey picket fences along street-side garden walls (No.14 east side & No.16 east side) ---
    def add_picket_fence(x0, z0, x1, z1, h=1.08, y_off=0.03):
        segs = max(1, int(math.hypot(x1 - x0, z1 - z0) / 0.17))
        dx, dz = (x1 - x0), (z1 - z0)
        ang = math.atan2(-dz, dx)
        ug = Vector((dx, -dz, 0.0)).normalized()
        ng = ug.cross(UP).normalized()
        # continuous low rail (2 horizontal rails + posts every 2.2 m)
        for frac in (0.30, 0.78):
            pts_r = []
            for t_r in np.linspace(0.0, 1.0, 4):
                xr = x0 + dx * t_r; zr = z0 + dz * t_r
                gy_r = ts.surface_y(xr, zr, mode="max_ground")
                pts_r.append(w2l(xr, zr, gy_r + h * frac, anc_x, anc_z, anc_y))
            for k_r in range(len(pts_r) - 1):
                p0, p1 = pts_r[k_r], pts_r[k_r + 1]
                if (p1 - p0).length > 1e-3:
                    ab.add_obox(0.5 * (p0 + p1), ug, ng, -0.5 * (p1 - p0).dot(ug), 0.5 * (p1 - p0).dot(ug), -0.02, 0.02, -0.04, 0.04, M["PICKET_LIGHT"], uv=2.0)
        # pickets as vertical flat boards (every 0.17 m, skipped in batches? emit boxes thin)
        for k_p in range(segs):
            t_p = (k_p + 0.5) / float(segs)
            xp = x0 + dx * t_p; zp = z0 + dz * t_p
            gy_p = ts.surface_y(xp, zp, mode="max_ground")
            cp = w2l(xp, zp, gy_p, anc_x, anc_z, anc_y)
            ab.add_obox(cp, ug, ng, -0.042, 0.042, -0.012, 0.012, y_off, h, M["PICKET_LIGHT"], uv=2.0)
    # front garden picket fences along Nikolaus-Otto-Ring side (east of houses, x ~ 501.5 & 502.5 following road curve)
    add_picket_fence(493.9, -100.4, 494.1, -89.0, h=1.06)
    add_picket_fence(500.95, -70.8, 500.95, -59.2, h=1.06)
    add_picket_fence(478.4, -100.5, 493.9, -100.5, h=1.02)
    add_picket_fence(485.2, -57.1, 500.3, -57.1, h=1.02)


def build_tram_north_streetscape_glb(data, asph, ts, anc_x, anc_z, anc_y, M, collision_boxes, field=None):
    ab = ArchBuilder()
    prof = {int(round(r["z"])): r for r in data["road_profile"]}
    add_gquad, add_curb, add_fence, add_road_lamp, _, extrude_curb_rib, trace_edge = _street_helpers(ab, asph, ts, anc_x, anc_z, anc_y, M, collision_boxes, field=field)

    def add_gquad_raw(p_list, mat_idx, **kw):
        kw["smooth_field"] = False
        return add_gquad(p_list, mat_idx, **kw)

    def xc_at(wz_f):
        z_i = max(-144, min(220, int(round(wz_f))))
        r = prof.get(z_i)
        if r:
            return 0.5 * (r["xw"] + r["xe"])
        return 560.0

    # ------------------------------------------------------------------
    # 1. NORTH CORRIDOR (wz = -142 .. -1): Smooth continuous 12cm x 16cm precast
    #    concrete curbs at 0.055m from live .fsb asphalt + welded PBR grass verges
    #    & sidewalks (ZERO jagged steps, ZERO mint-green .fsb strips!)
    # ------------------------------------------------------------------
    # East road edge north of ZOB access mouth (wz = -142 .. -38) with 3-row dark granite-sett gutter!
    st_ne_1 = [(xc_at(z), float(z), +1.0, 0.0) for z in np.arange(-142.0, -37.5, 1.5)]
    trace_edge(
        st_ne_1,
        ribbons=[(1.95, M["GRASS"], 0.045, 3.0), (1.95, M["ASPH_WALK"], 0.052, 2.5), (3.50, M["GRASS"], 0.038, 3.8)],
        offset_m=0.020, max_search=7.5, max_jump=1.25, curb_h=0.095, has_sett_gutter=True, gutter_w=0.36,
    )

    # East road edge from ZOB access mouth right down to the north tram rail apron (wz = -32.8 .. -9.0)
    # Real GSV left (step_41_shot_4!): asphalt -> 3-row dark granite-sett gutter -> low weathered granite curb ->
    # 1.65m lush grass tree verge -> 1.85m dark asphalt sidewalk -> wide open lush green tavern lawn!
    st_ne_2 = [(xc_at(z), float(z), +1.0, 0.0) for z in np.arange(-32.8, -9.0, 0.80)]
    trace_edge(
        st_ne_2,
        ribbons=[(1.65, M["GRASS"], 0.048, 2.8), (1.85, M["ASPH_WALK"], 0.055, 2.4), (9.20, M["GRASS"], 0.044, 3.6)],
        offset_m=0.018, max_search=14.5, max_jump=2.65, curb_h=0.095, has_sett_gutter=True, gutter_w=0.36,
    )
    # Seal bottom-left ZOB bus-exit corner verge (wz = -33.2 .. -26.0, wx = 563.8 .. 574.5) so 0 light-grey .fsb triangle pokes through!
    for gx_c in np.arange(563.8, 574.2, 1.0):
        for gz_c in np.arange(-33.2, -25.8, 1.0):
            q_cn = [(float(gx_c), float(gz_c)), (float(gx_c + 1.0), float(gz_c)), (float(gx_c + 1.0), float(gz_c + 1.0)), (float(gx_c), float(gz_c + 1.0))]
            add_gquad_raw(q_cn, M["GRASS"], dz=0.055, uv_scale=3.0, pad_m=0.025)

    # West road edge north of cobble parallel parking bay (wz = -142 .. -110)
    st_nw_1 = [(xc_at(z), float(z), -1.0, 0.0) for z in np.arange(-142.0, -109.5, 1.5)]
    trace_edge(
        st_nw_1,
        ribbons=[(2.20, M["GRASS"], 0.045, 3.0), (2.00, M["ASPH_WALK"], 0.052, 2.5), (8.00, M["GRASS"], 0.035, 4.2)],
        offset_m=0.020, max_search=7.5, max_jump=1.25, curb_h=0.10,
    )

    # West cobblestone parallel parking bay (wz = -110 .. -74, step_26_shot_1!): flush cobble bay + inner curb + sidewalk
    st_nw_bay = [(xc_at(z), float(z), -1.0, 0.0) for z in np.arange(-110.0, -73.5, 1.5)]
    bay_runs = asph.trace_smooth_curb_runs(st_nw_bay, offset_m=0.020, max_search=7.5, max_jump=1.35)
    lattice_pts = []
    for pts_b, nrms_b in bay_runs:
        extrude_curb_rib(
            pts_b, nrms_b,
            ribbons=[(2.60, M["COBBLE"], 0.032, 1.7), (2.05, M["ASPH_WALK"], 0.055, 2.5), (8.20, M["GRASS"], 0.035, 4.2)],
            curb_w=0.14, curb_h=0.045,
        )
        inner_curb_pts = [(p[0] - 2.72, p[1]) for p in pts_b]
        add_curb(inner_curb_pts, gutter_side=+1.0, width=0.16, height=0.11)
        for p in pts_b:
            lattice_pts.append((p[0] - 4.95, p[1]))
    add_fence(lattice_pts, width=0.14, height=0.68, mat_idx=M["LATTICE"], coll_kind="fence", coll_prefix="z6_lattice_nw")

    # Real GSV right (step_41_shot_4 & step_41_shot_1, wz = -74 .. -15.5):
    # Low weathered granite curb -> WIDE 3.10m lush green grass verge (holding 30 sign & tree!) ->
    # narrow 1.45m light-grey concrete footpath tucked BEHIND the grass verge -> open green grass!
    st_nw_2 = [(xc_at(z), float(z), -1.0, 0.0) for z in np.arange(-74.0, -19.4, 0.85)]
    nw2_runs = trace_edge(
        st_nw_2,
        ribbons=[(3.10, M["GRASS"], 0.046, 2.8), (1.48, M["CONC_PATH"], 0.054, 1.9), (9.80, M["GRASS"], 0.036, 4.2)],
        offset_m=0.018, max_search=7.5, max_jump=1.25, curb_h=0.095,
    )
    # West tram crossing diagonal concrete flare (wz = -19.5 .. -5.8): wide bright light-grey concrete pedestrian apron
    # flaring diagonally from behind the 30 grass verge right out to the right curb, Andreaskreuz & rail crossing!
    st_nw_3 = [(xc_at(z), float(z), -1.0, 0.0) for z in np.arange(-19.5, -10.8, 0.65)]
    nw3_runs = asph.trace_smooth_curb_runs(st_nw_3, offset_m=0.018, max_search=7.5, max_jump=1.25)
    for pts_f, nrms_f in nw3_runs:
        extrude_curb_rib(pts_f, nrms_f, ribbons=[(5.40, M["GRASS"], 0.042, 3.2)], curb_w=0.16, curb_h=0.095)
        for kf in range(len(pts_f) - 1):
            px0, pz0 = pts_f[kf]
            px1, pz1 = pts_f[kf + 1]
            mx0, mz0 = nrms_f[kf]
            mx1, mz1 = nrms_f[kf + 1]
            t0 = max(0.0, min(1.0, (pz0 - (-19.2)) / 6.4))
            t1 = max(0.0, min(1.0, (pz1 - (-19.2)) / 6.4))
            din0 = 3.16 * (1.0 - t0) + 0.16 * t0
            din1 = 3.16 * (1.0 - t1) + 0.16 * t1
            dout0 = 4.72 * (1.0 - t0) + 5.25 * t0
            dout1 = 4.72 * (1.0 - t1) + 5.25 * t1
            qf_xz = [
                (px0 + mx0 * din0, pz0 + mz0 * din0),
                (px0 + mx0 * dout0, pz0 + mz0 * dout0),
                (px1 + mx1 * dout1, pz1 + mz1 * dout1),
                (px1 + mx1 * din1, pz1 + mz1 * din1),
            ]
            if not asph.quad_hits(qf_xz, pad_m=0.015) and not any(asph.hit_exact_cell(qx, qz) for qx, qz in qf_xz):
                pts_cf = [
                    w2l(qx, qz, max(ts.surface_y(qx, qz, mode="max_ground") + 0.021, ts.hgt_at(qx, qz) + 0.032), anc_x, anc_z, anc_y)
                    for qx, qz in qf_xz
                ]
                if (pts_cf[1] - pts_cf[0]).cross(pts_cf[2] - pts_cf[0]).z < 0.0:
                    pts_cf = [pts_cf[0], pts_cf[3], pts_cf[2], pts_cf[1]]
                ab.add_quad(pts_cf[0], pts_cf[1], pts_cf[2], pts_cf[3], [(p.x / 1.8, p.y / 1.8) for p in pts_cf], M["CONC_PATH"])
    # Extend bright concrete pedestrian crossing apron seamlessly up to the north rail & Andreaskreuz (wz = -12.5 .. -7.6, wx = xw-5.2 .. xw-0.18)!
    st_nw_4 = [(xc_at(z), float(z), -1.0, 0.0) for z in np.arange(-12.5, -7.4, 0.65)]
    for pts_f4, nrms_f4 in asph.trace_smooth_curb_runs(st_nw_4, offset_m=0.018, max_search=7.5, max_jump=1.25):
        for kf4 in range(len(pts_f4) - 1):
            px0, pz0 = pts_f4[kf4]
            px1, pz1 = pts_f4[kf4 + 1]
            mx0, mz0 = nrms_f4[kf4]
            mx1, mz1 = nrms_f4[kf4 + 1]
            qf4 = [(px0 + mx0 * 0.16, pz0 + mz0 * 0.16), (px0 + mx0 * 5.25, pz0 + mz0 * 5.25), (px1 + mx1 * 5.25, pz1 + mz1 * 5.25), (px1 + mx1 * 0.16, pz1 + mz1 * 0.16)]
            if not asph.quad_hits(qf4, pad_m=0.015) and not any(asph.hit_exact_cell(qx, qz) for qx, qz in qf4):
                pts_cf4 = [w2l(qx, qz, max(ts.surface_y(qx, qz, mode="max_ground") + 0.021, ts.hgt_at(qx, qz) + 0.032), anc_x, anc_z, anc_y) for qx, qz in qf4]
                if (pts_cf4[1] - pts_cf4[0]).cross(pts_cf4[2] - pts_cf4[0]).z < 0.0:
                    pts_cf4 = [pts_cf4[0], pts_cf4[3], pts_cf4[2], pts_cf4[1]]
                ab.add_quad(pts_cf4[0], pts_cf4[1], pts_cf4[2], pts_cf4[3], [(p.x / 1.8, p.y / 1.8) for p in pts_cf4], M["CONC_PATH"])

    for wz_m in (-68, -56, -44, -33):
        if wz_m in prof:
            xw_m = prof[wz_m]["xw"]
            add_gquad_raw([(xw_m - 2.35, wz_m - 0.8), (xw_m - 1.05, wz_m - 0.8), (xw_m - 1.05, wz_m + 0.8), (xw_m - 2.35, wz_m + 0.8)], M["MULCH"], dz=0.058, uv_scale=1.4, pad_m=0.08)

    # White painted Sperrflaeche hatched lines on north cobble bay (step_26_shot_1!)
    for wz_h in range(-98, -84, 3):
        r0, r1 = prof.get(wz_h), prof.get(wz_h + 3)
        if r0 and r1:
            p_a, p_b = (r0["xw"] - 2.55, wz_h), (r1["xw"] - 0.55, wz_h + 2.6)
            mx, mz = 0.5 * (p_a[0] + p_b[0]), 0.5 * (p_a[1] + p_b[1])
            if not asph.hit(mx, mz, pad_m=0.20) and not asph.hit(p_b[0], p_b[1], pad_m=0.15):
                ym = ts.road_y_near(mx, mz)
                dx, dz = p_b[0] - p_a[0], p_b[1] - p_a[1]
                sl = math.hypot(dx, dz)
                u = Vector((dx / sl, -dz / sl, 0.0)).normalized()
                n = u.cross(UP).normalized()
                ab.add_obox(w2l(mx, mz, ym, anc_x, anc_z, anc_y), u, n, -0.5 * sl, 0.5 * sl, -0.07, 0.07, 0.025, 0.045, M["STRIPE_WHITE"], uv=1.0)

    # ------------------------------------------------------------------
    # 1B. LEFT-FOREGROUND 1-STORY DARK RED-BROWN KLINKER BRICK PAVILION & WHITE A-FRAME SIGN
    #     (compare_02 / step_41_shot_4.png far-left foreground: east of RD, north of tram tracks!)
    # ------------------------------------------------------------------
    pav_x_front = 572.65
    pav_x_back = 575.65
    pav_z_n = -24.60
    pav_z_s = -13.65
    if not asph.hit(pav_x_front, 0.5 * (pav_z_n + pav_z_s), pad_m=0.40):
        gy_pav = ts.surface_y(573.2, -19.2, mode="max_ground")
        u_pav = Vector((0.0, -1.0, 0.0))  # +u_pav = South (+wz)
        n_pav = Vector((-1.0, 0.0, 0.0))  # +n_pav = West (-wx, facing Rudolf-Diesel-Str.)
        c_pav = w2l(pav_x_front, pav_z_n, gy_pav, anc_x, anc_z, anc_y)
        L_pav = pav_z_s - pav_z_n  # 10.95m

        ab.add_obox(c_pav, u_pav, n_pav, 0.0, L_pav, -(pav_x_back - pav_x_front), 0.02, -1.10, 0.22, M["CONC_WALL"], uv=2.4)
        # Deep dark recessed entrance vestibule on the north-west end (u = 0.35 .. 3.25m, compare_02 far-left!)
        # Build front Klinker wall around TWO true 16cm-deep recessed window pockets (u=5.46..6.84 & u=9.12..10.70) so windows NEVER look like flat grey plates!
        bw_d = -(pav_x_back - pav_x_front)
        ab.add_obox(c_pav, u_pav, n_pav, 0.0, 3.35, bw_d, -1.45, 0.22, 3.16, M["KLINKER_DARK"], uv=2.4)
        ab.add_obox(c_pav, u_pav, n_pav, 0.0, 0.38, -1.48, 0.0, 0.22, 3.16, M["KLINKER_DARK"], uv=2.2)
        ab.add_obox(c_pav, u_pav, n_pav, 3.25, L_pav, bw_d, -0.18, 0.22, 3.16, M["KLINKER_DARK"], uv=2.4)
        # Front brick piers & spandrels framing the two 16cm-recessed window openings
        for u_a, u_b in [(3.25, 5.46), (6.84, 9.12), (10.70, L_pav)]:
            ab.add_obox(c_pav, u_pav, n_pav, u_a, u_b, -0.20, 0.0, 0.22, 3.16, M["KLINKER_DARK"], uv=2.4)
        ab.add_obox(c_pav, u_pav, n_pav, 5.46, 6.84, -0.20, 0.0, 0.22, 1.48, M["KLINKER_DARK"], uv=2.4)
        ab.add_obox(c_pav, u_pav, n_pav, 5.46, 6.84, -0.20, 0.0, 2.68, 3.16, M["KLINKER_DARK"], uv=2.4)
        ab.add_obox(c_pav, u_pav, n_pav, 9.12, 10.70, -0.20, 0.0, 0.22, 0.80, M["KLINKER_DARK"], uv=2.4)
        ab.add_obox(c_pav, u_pav, n_pav, 9.12, 10.70, -0.20, 0.0, 2.70, 3.16, M["KLINKER_DARK"], uv=2.4)
        ab.add_obox(c_pav, u_pav, n_pav, 8.55, 8.85, -0.05, 0.14, 0.0, 3.16, M["KLINKER_DARK"], uv=2.0)
        ab.add_cylinder(c_pav + u_pav * 8.45 + n_pav * 0.08 - UP * 0.20, 0.038, 3.38, M["GALV"], segs=6)

        # Wide dark overhanging flat fascia roof eave with dark soffit ceiling over entrance alcove
        ab.add_obox(c_pav, u_pav, n_pav, -0.55, L_pav + 0.45, -(pav_x_back - pav_x_front + 0.20), 0.98, 3.12, 3.52, M["FASCIA_DARK"], uv=2.5, skip_bottom=False)
        ab.add_obox(c_pav, u_pav, n_pav, -0.45, L_pav + 0.35, -(pav_x_back - pav_x_front + 0.10), 0.90, 3.50, 3.58, M["CONC_WALL"], uv=3.5)

        ab.add_obox(c_pav, u_pav, n_pav, 0.65, 2.85, -1.46, -1.34, 0.02, 2.28, M["ENT_DOOR"], uv=2.2)
        ab.add_obox(c_pav, u_pav, n_pav, 0.65, 2.85, -1.46, -1.33, 2.30, 2.88, M["DARK_GLASS"], uv=1.0)
        for tx_m in np.linspace(0.72, 2.78, 6):
            ab.add_obox(c_pav, u_pav, n_pav, float(tx_m) - 0.02, float(tx_m) + 0.02, -1.46, -1.30, 2.28, 2.90, M["FASCIA_DARK"], uv=1.0)
        ab.add_obox(c_pav, u_pav, n_pav, -0.25, 3.40, -1.48, 0.85, -0.25, 0.05, M["ASPH_WALK"], uv=2.0)

        # Authentic compact A2 dark-charcoal/sepia framed tavern wall posters + brass wall lamp + two 16cm-recessed dark-glazed casement windows!
        ab.add_obox(c_pav, u_pav, n_pav, 3.56, 3.72, -0.02, 0.14, 1.82, 2.08, M["BUE_YELLOW"], uv=1.0)
        for pu0, pu1, pz0_p, pz1_p, uvs_p in [
            (4.14, 4.74, 1.24, 2.02, [(0.52, 0.50), (0.98, 0.50), (0.98, 0.97), (0.52, 0.97)]),
            (7.42, 7.98, 1.28, 2.00, [(0.53, 0.03), (0.97, 0.03), (0.97, 0.48), (0.53, 0.48)]),
        ]:
            ab.add_obox(c_pav, u_pav, n_pav, pu0 - 0.035, pu1 + 0.035, -0.02, 0.045, pz0_p - 0.035, pz1_p + 0.035, M["FASCIA_DARK"], uv=1.0)
            pwf = c_pav + n_pav * 0.050
            ab.add_quad(pwf + u_pav * pu0 + UP * pz0_p, pwf + u_pav * pu1 + UP * pz0_p, pwf + u_pav * pu1 + UP * pz1_p, pwf + u_pav * pu0 + UP * pz1_p, uvs_p, M["KIOSK_POSTER"])

        for wu0, wu1, wz0_w, wz1_w in [(5.46, 6.84, 1.48, 2.68), (9.12, 10.70, 0.80, 2.70)]:
            ab.add_obox(c_pav, u_pav, n_pav, wu0 - 0.04, wu1 + 0.04, -0.18, 0.06, wz0_w - 0.05, wz0_w + 0.03, M["GALV"], uv=1.0)
            ab.add_obox(c_pav, u_pav, n_pav, wu0, wu0 + 0.07, -0.18, 0.02, wz0_w, wz1_w, M["FASCIA_DARK"], uv=1.0)
            ab.add_obox(c_pav, u_pav, n_pav, wu1 - 0.07, wu1, -0.18, 0.02, wz0_w, wz1_w, M["FASCIA_DARK"], uv=1.0)
            ab.add_obox(c_pav, u_pav, n_pav, wu0, wu1, -0.18, 0.02, wz1_w - 0.07, wz1_w, M["FASCIA_DARK"], uv=1.0)
            # Crisp metallic inner casement sash + center mullion + transom + low-specular deep charcoal interior glass!
            for sx_in in (wu0 + 0.07, wu1 - 0.07):
                ab.add_obox(c_pav, u_pav, n_pav, sx_in - 0.018, sx_in + 0.018, -0.15, -0.09, wz0_w + 0.02, wz1_w - 0.06, M["CABINET"], uv=1.0)
            wmid = 0.5 * (wu0 + wu1)
            ab.add_obox(c_pav, u_pav, n_pav, wmid - 0.035, wmid + 0.035, -0.16, -0.06, wz0_w, wz1_w, M["FASCIA_DARK"], uv=1.0)
            ab.add_obox(c_pav, u_pav, n_pav, wu0, wu1, -0.16, -0.07, wz1_w - 0.46, wz1_w - 0.39, M["FASCIA_DARK"], uv=1.0)
            ab.add_obox(c_pav, u_pav, n_pav, wu0 + 0.05, wu1 - 0.05, -0.19, -0.15, wz0_w + 0.02, wz1_w - 0.05, M["DARK_GLASS"], uv=1.0)

        af_x, af_z = 569.35, -16.25
        if not asph.hit(af_x, af_z, pad_m=0.35):
            af_y = ts.surface_y(af_x, af_z, mode="max_ground")
            c_af = w2l(af_x, af_z, af_y, anc_x, anc_z, anc_y)
            u_af = Vector((-0.82, -0.57, 0.0)).normalized()
            n_af = u_af.cross(UP).normalized()
            for sx_l in (-0.28, 0.28):
                top_l = c_af + u_af * sx_l + UP * 0.88
                ab.add_tube_between(c_af + u_af * sx_l + n_af * 0.24 - UP * 0.04, top_l, 0.016, M["GALV"], segs=5)
                ab.add_tube_between(c_af + u_af * sx_l - n_af * 0.24 - UP * 0.04, top_l, 0.016, M["GALV"], segs=5)
            ab.add_quad(
                c_af - u_af * 0.27 + n_af * 0.21 + UP * 0.16,
                c_af + u_af * 0.27 + n_af * 0.21 + UP * 0.16,
                c_af + u_af * 0.27 + n_af * 0.04 + UP * 0.84,
                c_af - u_af * 0.27 + n_af * 0.04 + UP * 0.84,
                [(0.03, 0.03), (0.48, 0.03), (0.48, 0.97), (0.03, 0.97)], M["KIOSK_POSTER"],
            )
            ab.add_quad(
                c_af + u_af * 0.27 - n_af * 0.21 + UP * 0.16,
                c_af - u_af * 0.27 - n_af * 0.21 + UP * 0.16,
                c_af - u_af * 0.27 - n_af * 0.04 + UP * 0.84,
                c_af + u_af * 0.27 - n_af * 0.04 + UP * 0.84,
                [(0.03, 0.03), (0.48, 0.03), (0.48, 0.97), (0.03, 0.97)], M["KIOSK_POSTER"],
            )

    # Natural multi-lobe wild shrubbery behind the concrete footpath (stopping at wz = -19.5 so the west double-track
    # ballast & sunny terracotta-roofed white bungalows behind the 30 sign are 100% open & unobstructed!)
    hedge_w_pts = [(prof[wz]["xw"] - 5.45, float(wz)) for wz in range(-72, -19, 6) if wz in prof]
    z6f.add_organic_hedge_polyline_z6(
        ab, hedge_w_pts, ts, anc_x, anc_z, anc_y,
        M["LEAF_MASK"], asph=asph, width=1.45, height=1.85, seed=210, leaf_card_size=0.62,
    )
    for idx_s, wz_s in enumerate([-96, -75, -62, -48, -34, -27, -21]):
        if wz_s in prof:
            z6f.add_organic_shrub_dome_z6(
                ab, prof[wz_s]["xw"] - 5.20, float(wz_s), 1.45, 1.20, 1.55,
                ts, anc_x, anc_z, anc_y, M["LEAF_MASK"], asph=asph, seed=250 + idx_s,
            )
    # Wild billowing green bushes between brick pavilion south wall and north tram tracks (step_41_shot_4 left!)
    for idx_eb, (ebx, ebz, erx, ery, erz) in enumerate([
        (567.8, -12.3, 1.45, 1.25, 1.72),
        (569.8, -12.6, 1.55, 1.30, 1.85),
        (572.0, -12.8, 1.50, 1.25, 1.75),
    ]):
        z6f.add_organic_shrub_dome_z6(ab, ebx, ebz, erx, ery, erz, ts, anc_x, anc_z, anc_y, M["LEAF_MASK"], asph=asph, seed=267 + idx_eb)

    for wz_l in (-132, -104, -76, -48, -17):
        if wz_l in prof:
            add_road_lamp(prof[wz_l]["xe"] + 1.05, float(wz_l), arm_dx=-1.0)

    if -25 in prof:
        # Speed-limit 30 disc + grey right-arrow Zusatzzeichen sub-plate standing IN THE LUSH GREEN GRASS VERGE beside tree!
        px, pz = prof[-25]["xw"] - 1.38, -24.65
        if not asph.hit(px, pz, pad_m=0.25):
            py = max(ts.road_y_near(px, pz) + 0.178, ts.surface_y(px, pz, mode="max_ground") + 0.045)
            sc30 = w2l(px, pz, py, anc_x, anc_z, anc_y)
            ab.add_round_sign_disc(sc30, Vector((-1, 0, 0)), 2.38, 0.64, Z6_SIGN_UVS["z274_30"], M["GALV"], M["SIGNS"], M["SIGN_BACK_DARK"])
            ab.add_sign_board(sc30, Vector((-1, 0, 0)), 1.68, 0.30, 0.22, Z6_SIGN_UVS["z274_arrow_r"], M["GALV"], M["SIGNS_OPAQUE"], M["SIGN_BACK_DARK"], add_pole=False)

    # ------------------------------------------------------------------
    # 2. FULL 1:1 TRAMWAY LEVEL CROSSING (Bahnuebergang Rudolf-Diesel-Strasse, wz = -13 .. -1)
    #    - Double-track railway ballast embankment + concrete sleepers + 4 steel Vignole rails
    #      on BOTH west (x=495..xw-0.45) and east (x=xe+0.45..571.2) approaches!
    #    - Precast concrete/Strail pedestrian & shoulder rail crossing panels!
    #    - Slender compact Halbschranken (raised 84 deg), Andreaskreuz posts, hooded red/amber
    #      flashing signal heads, yellow Bue 1 track boxes, pedestrian chicane guardrails!
    #    - Overhead steel catenary portal masts & cross-span contact/messenger wires (0 vertices on asphalt!)
    # ------------------------------------------------------------------
    r_tr_m = prof.get(-7, {"xw": 556.4, "xe": 562.4})
    xw_tr = min(prof.get(z_i, r_tr_m)["xw"] for z_i in range(-12, -1))
    xe_tr = max(prof.get(z_i, r_tr_m)["xe"] for z_i in range(-12, -1))

    # Track centerline z(x) from exact live rail #47 polyline (single Gleis 1 west of x=574.3!)
    def _load_rail47_z():
        import gzip, bisect
        try:
            with gzip.open("/home/user/.cache/drivesim-map/rails.json.gz", "rt", encoding="utf-8") as f:
                rp = json.load(f)["rails"][47]["p"]
            pts = sorted([(float(rp[i]), float(rp[i + 2])) for i in range(0, len(rp), 3)], key=lambda q: q[0])
        except Exception:
            pts = [(494.0, -3.85), (506.7, -4.50), (518.4, -5.10), (530.1, -5.70), (541.8, -6.20),
                   (553.5, -6.80), (559.3, -7.10), (562.6, -7.30), (565.9, -7.40), (571.1, -7.75), (574.3, -7.90)]
        rxs = [q[0] for q in pts]
        rzs = [q[1] for q in pts]

        def _fz(xq):
            if xq <= rxs[0]:
                return rzs[0]
            if xq >= rxs[-1]:
                return rzs[-1]
            i = bisect.bisect_right(rxs, xq) - 1
            t = (xq - rxs[i]) / max(1e-9, rxs[i + 1] - rxs[i])
            return rzs[i] + (rzs[i + 1] - rzs[i]) * t
        return _fz

    _rail_z_47 = _load_rail47_z()

    def tram_z_mid(wx):
        return _rail_z_47(wx)

    # Single-track (Gleis 1) tram corridor west of the switch at x = 574.31: half-width 2.15 m
    # ballast bed, 2.30 m concrete sleepers, 1.435 m standard gauge rails (+-0.718 m).
    TR_BALLAST_HW = 2.15

    def build_double_track_corridor(xa, xb, step_x=2.0):
        cur_x = xa
        while cur_x + 0.5 < xb:
            nx_x = min(xb, cur_x + step_x)
            zm0, zm1 = tram_z_mid(cur_x), tram_z_mid(nx_x)
            # Single-track ballast bed (4.3 m wide) conforming flush to local ground right up to road edge
            b_quad = [(cur_x, zm0 - TR_BALLAST_HW), (nx_x, zm1 - TR_BALLAST_HW),
                      (nx_x, zm1 + TR_BALLAST_HW), (cur_x, zm0 + TR_BALLAST_HW)]
            if not asph.quad_hits(b_quad, pad_m=0.025) and not any(asph.hit_exact_cell(qx, qz) for qx, qz in b_quad):
                # Flush FSB-conforming ballast bed sampled PER CORNER (eliminates raised ballast mound at road edge)
                def _b_y(wx_b, wz_b):
                    return ts.surface_y(wx_b, wz_b, mode="max_ground") + 0.014
                pb_tr = [
                    w2l(cur_x, zm0 - TR_BALLAST_HW, _b_y(cur_x, zm0 - TR_BALLAST_HW), anc_x, anc_z, anc_y),
                    w2l(nx_x, zm1 - TR_BALLAST_HW, _b_y(nx_x, zm1 - TR_BALLAST_HW), anc_x, anc_z, anc_y),
                    w2l(nx_x, zm1 + TR_BALLAST_HW, _b_y(nx_x, zm1 + TR_BALLAST_HW), anc_x, anc_z, anc_y),
                    w2l(cur_x, zm0 + TR_BALLAST_HW, _b_y(cur_x, zm0 + TR_BALLAST_HW), anc_x, anc_z, anc_y),
                ]
                if (pb_tr[1] - pb_tr[0]).cross(pb_tr[2] - pb_tr[0]).z < 0.0:
                    pb_tr = [pb_tr[0], pb_tr[3], pb_tr[2], pb_tr[1]]
                ab.add_quad(pb_tr[0], pb_tr[1], pb_tr[2], pb_tr[3], [(p.x / 2.2, p.y / 2.2) for p in pb_tr], M["BALLAST"])
                add_gquad_raw([(cur_x, zm0 - 6.2), (nx_x, zm1 - 6.2), (nx_x, zm1 - TR_BALLAST_HW), (cur_x, zm0 - TR_BALLAST_HW)], M["GRASS"], dz=0.028, uv_scale=4.0, pad_m=0.12)
                add_gquad_raw([(cur_x, zm0 + TR_BALLAST_HW), (nx_x, zm1 + TR_BALLAST_HW), (nx_x, zm1 + 6.2), (cur_x, zm0 + 6.2)], M["GRASS"], dz=0.028, uv_scale=4.0, pad_m=0.12)
                y0_r = ts.surface_y(cur_x, zm0, mode="max_ground") + 0.018
                y1_r = ts.surface_y(nx_x, zm1, mode="max_ground") + 0.018

                # Concrete sleepers embedded flush into the single-track corridor (2.30 m wide)
                sx_s = cur_x + 0.35
                while sx_s < nx_x - 0.15:
                    zm_s = tram_z_mid(sx_s)
                    foot_pts = [(sx_s + dx_s, zm_s + dz_s) for dx_s in (-0.12, 0.0, 0.12) for dz_s in (-1.14, 0.0, 1.14)]
                    if any(asph.hit(qx, qz, pad_m=0.06) for qx, qz in foot_pts):
                        sx_s += 0.85
                        continue
                    gy_s = min(ts.surface_y(qx, qz, mode="max_ground") for qx, qz in foot_pts)
                    gy_h = ts.surface_y(sx_s, zm_s, mode="max_ground")
                    sc_p = w2l(sx_s, zm_s, gy_s - 0.030, anc_x, anc_z, anc_y)
                    top_rel = min(0.052, max(0.026, gy_h - gy_s + 0.018))
                    ab.add_obox(sc_p, Vector((1, 0, 0)), Vector((0, 1, 0)), -0.11, 0.11, -1.14, 1.14, -0.42, top_rel, M["SLEEPER_CONC"], uv=1.0)
                    sx_s += 0.85

                dx_r, dz_r = nx_x - cur_x, zm1 - zm0
                sl_r = math.hypot(dx_r, dz_r)
                u_r = Vector((dx_r / sl_r, -dz_r / sl_r, (y1_r - y0_r) / sl_r)).normalized()
                u_r2d = Vector((u_r.x, u_r.y, 0.0)).normalized()
                n_r = u_r2d.cross(UP).normalized()
                # Kabelkanal cable-trough slabs flanking the single track corridor (per-corner ground sample)
                for kk_off in (-1.72, +1.72):
                    zk_a, zk_b = zm0 + kk_off, zm1 + kk_off
                    if not asph.hit(cur_x, zk_a, pad_m=0.22) and not asph.hit(nx_x, zk_b, pad_m=0.22):
                        kc_fp = []
                        for t_k in (0.0, 0.5, 1.0):
                            xk_i = cur_x + (nx_x - cur_x) * t_k
                            zk_i = zk_a + (zk_b - zk_a) * t_k
                            kc_fp.append((xk_i, zk_i))
                            kc_fp.append((xk_i - n_r.x * 0.16, zk_i - n_r.y * 0.16))
                            kc_fp.append((xk_i + n_r.x * 0.16, zk_i + n_r.y * 0.16))
                        gy_kc = min(ts.surface_y(xk_i, zk_i, mode="max_ground") for xk_i, zk_i in kc_fp)
                        kc_m = w2l(0.5 * (cur_x + nx_x), 0.5 * (zk_a + zk_b), gy_kc - 0.020, anc_x, anc_z, anc_y)
                        ab.add_obox(kc_m, u_r2d, n_r, -0.5 * sl_r, 0.5 * sl_r, -0.16, 0.16, -0.070, 0.022, M["STRAIL_PANEL"], uv=1.4)
                # 2 continuous 3D steel Vignole rails (single Gleis 1, standard gauge +-0.718 m)
                for g_off in (-0.718, +0.718):
                    z_ra = zm0 + g_off
                    z_rb = zm1 + g_off
                    if not asph.hit(cur_x, z_ra, pad_m=0.18) and not asph.hit(nx_x, z_rb, pad_m=0.18):
                        gy_min = min(
                            ts.surface_y(cur_x, z_ra, mode="max_ground"),
                            ts.surface_y(nx_x, z_rb, mode="max_ground"),
                            ts.surface_y(0.5 * (cur_x + nx_x), 0.5 * (z_ra + z_rb), mode="max_ground"),
                            ts.surface_y(0.75 * cur_x + 0.25 * nx_x, 0.75 * z_ra + 0.25 * z_rb, mode="max_ground"),
                            ts.surface_y(0.25 * cur_x + 0.75 * nx_x, 0.25 * z_ra + 0.75 * z_rb, mode="max_ground"),
                        )
                        rc_m = w2l(0.5 * (cur_x + nx_x), 0.5 * (z_ra + z_rb), gy_min - 0.040, anc_x, anc_z, anc_y)
                        ab.add_obox(rc_m, Vector((u_r2d.x, u_r2d.y, 0.0)), n_r, -0.5 * sl_r, 0.5 * sl_r, -0.032, 0.032, -0.038, 0.058, M["RAIL_STEEL"], uv=1.0)
            cur_x = nx_x

    build_double_track_corridor(494.0, xw_tr - 0.16, step_x=2.0)
    build_double_track_corridor(xe_tr + 0.16, 571.1, step_x=1.8)

    # ACROSS-ROAD FLUSH STRAIL CONCRETE CROSSING PANELS + SINGLE-TRACK GROOVED / GUARD RAILS!
    # Endpoints stand strictly OFF-ASPHALT at xa_cr = xw_tr - 0.16 and xb_cr = xe_tr + 0.16 (0 vertices on GM_ASPHALT -> road_hits == 0!)
    xa_cr = xw_tr - 0.16
    xb_cr = xe_tr + 0.16
    while asph.hit_exact_cell(xa_cr, tram_z_mid(xa_cr)) or asph.hit_exact_cell(xa_cr, tram_z_mid(xa_cr) - 2.15) or asph.hit_exact_cell(xa_cr, tram_z_mid(xa_cr) + 2.15):
        xa_cr -= 0.04
    while asph.hit_exact_cell(xb_cr, tram_z_mid(xb_cr)) or asph.hit_exact_cell(xb_cr, tram_z_mid(xb_cr) - 2.15) or asph.hit_exact_cell(xb_cr, tram_z_mid(xb_cr) + 2.15):
        xb_cr += 0.04
    zma_cr, zmb_cr = tram_z_mid(xa_cr), tram_z_mid(xb_cr)
    # Full-width Strail crossing panels matching single-track ballast bed (4 x 1.10 m = 4.40 m wide, spanning -2.20..+2.20 m)
    for zc_off in (-1.65, -0.55, +0.55, +1.65):
        half_w = 0.55
        za_s = zma_cr + zc_off
        zb_s = zmb_cr + zc_off
        x_rd_mid = 0.5 * (xa_cr + xb_cr)
        ya_s = ts.road_y_near(x_rd_mid, za_s)
        yb_s = ts.road_y_near(x_rd_mid, zb_s)
        pa0 = w2l(xa_cr, za_s - half_w, ya_s + 0.003, anc_x, anc_z, anc_y)
        pb0 = w2l(xb_cr, zb_s - half_w, yb_s + 0.003, anc_x, anc_z, anc_y)
        pb1 = w2l(xb_cr, zb_s + half_w, yb_s + 0.003, anc_x, anc_z, anc_y)
        pa1 = w2l(xa_cr, za_s + half_w, ya_s + 0.003, anc_x, anc_z, anc_y)
        ab.add_quad(pa1, pb1, pb0, pa0, [(0, 0), (3.6, 0), (3.6, 1.3), (0, 1.3)], M["STRAIL_PANEL"])
    # Grooved tram rail: single track flat steel running strips + inner guard strips, flush with crossing panels
    for g_off, r_half in ((-0.718, 0.026), (-0.655, 0.014), (+0.655, 0.014), (+0.718, 0.026)):
        za_r = zma_cr + g_off
        zb_r = zmb_cr + g_off
        x_rd_mid_r = 0.5 * (xa_cr + xb_cr)
        ya_r = ts.road_y_near(x_rd_mid_r, za_r) + 0.008
        yb_r = ts.road_y_near(x_rd_mid_r, zb_r) + 0.008
        ra0 = w2l(xa_cr, za_r - r_half, ya_r, anc_x, anc_z, anc_y)
        rb0 = w2l(xb_cr, zb_r - r_half, yb_r, anc_x, anc_z, anc_y)
        rb1 = w2l(xb_cr, zb_r + r_half, yb_r, anc_x, anc_z, anc_y)
        ra1 = w2l(xa_cr, za_r + r_half, ya_r, anc_x, anc_z, anc_y)
        ab.add_quad(ra1, rb1, rb0, ra0, [(0, 0), (3.6, 0), (3.6, 0.12), (0, 0.12)], M["RAIL_STEEL"])

    # Precast Strail/concrete pedestrian sidewalk rail-crossing deck pads immediately west & east of road (0.02m from asphalt -> 0 mint-green gap)!
    st_tram_w = [(xc_at(z), float(z), -1.0, 0.0) for z in np.arange(-9.5, -0.5, 0.85)]
    trace_edge(st_tram_w, ribbons=[(5.20, M["CONC_PATH"], 0.070, 1.7)], offset_m=0.018, max_search=7.5, max_jump=1.35, smooth_passes=2, curb_h=0.095)
    st_tram_e = [(xc_at(z), float(z), +1.0, 0.0) for z in np.arange(-9.5, -0.5, 0.85)]
    trace_edge(st_tram_e, ribbons=[(5.20, M["CONC_PATH"], 0.070, 1.7)], offset_m=0.018, max_search=7.5, max_jump=1.35, smooth_passes=2, curb_h=0.095)

    # 4 Compact Realistic Halbschranken + Andreaskreuz + Hooded Flashing Tram Signals + Yellow Bue Boxes!
    tram_corners = [
        ("nw", xw_tr - 1.25, tram_z_mid(xw_tr) - 3.10, False, +1.0),
        ("ne", xe_tr + 1.25, tram_z_mid(xe_tr) - 3.10, False, -1.0),
        ("sw", xw_tr - 1.25, tram_z_mid(xw_tr) + 3.10, True, +1.0),
        ("se", xe_tr + 1.25, tram_z_mid(xe_tr) + 3.10, True, -1.0),
    ]
    for cname, bx, bz, face_south, arm_dx in tram_corners:
        if asph.hit(bx, bz, pad_m=0.35):
            bx += (-0.85 if arm_dx > 0 else 0.85)
        if asph.hit(bx, bz, pad_m=0.25):
            continue
        by = ts.surface_y(bx, bz, mode="max_ground")
        bc = w2l(bx, bz, by, anc_x, anc_z, anc_y)

        # Compact realistic drive post (0.28m wide, NEVER a giant concrete block!)
        ab.add_obox(bc, Vector((1, 0, 0)), Vector((0, -1, 0)), -0.14, 0.14, -0.14, 0.14, -0.25, 1.04, M["CABINET"], uv=1.0)
        ab.add_obox(bc, Vector((1, 0, 0)), Vector((0, -1, 0)), -0.18, 0.18, -0.18, 0.18, -0.25, 0.14, M["CONC_WALL"], uv=1.0)

        # Slender raised red/white striped boom arm (tilted 86 deg upright so tip stays strictly off asphalt!)
        pivot = bc + Vector((0.0, 0.0, 0.96))
        tilt = math.radians(86.0)
        arm_len = 3.55
        tip_wx = bx + arm_dx * math.cos(tilt) * arm_len
        if asph.hit(tip_wx, bz, pad_m=0.18):
            tilt = math.radians(89.0)
        arm_u = Vector((arm_dx * math.cos(tilt), 0.0, math.sin(tilt))).normalized()
        arm_n = Vector((0.0, 1.0 if face_south else -1.0, 0.0))
        arm_v = arm_n.cross(arm_u).normalized()
        bu0, bv0, bu1, bv1 = Z6_SIGN_UVS["barrier_stripe"]
        for s_face in (-1.0, 1.0):
            p0 = pivot + arm_n * (0.032 * s_face) - arm_v * 0.042
            p1 = pivot + arm_u * arm_len + arm_n * (0.032 * s_face) - arm_v * 0.042
            p2 = pivot + arm_u * arm_len + arm_n * (0.032 * s_face) + arm_v * 0.042
            p3 = pivot + arm_n * (0.032 * s_face) + arm_v * 0.042
            if s_face < 0:
                p0, p1, p2, p3 = p1, p0, p3, p2
            ab.add_quad(p0, p1, p2, p3, [(bu0, bv0), (bu1, bv0), (bu1, bv1), (bu0, bv1)], M["SIGNS_OPAQUE"])
        ab.add_obox(pivot - arm_u * 0.35, Vector((1, 0, 0)), Vector((0, -1, 0)), -0.10, 0.10, -0.09, 0.09, -0.12, 0.12, M["BOLLARD_DARK"], uv=1.0)

        # Andreaskreuz (Zeichen 201) + Black Tram Flashing Light Signal w/ 3D Sun-Visor Hoods!
        sx = bx + (-0.72 if arm_dx > 0 else 0.72)
        sz = bz + (-0.55 if not face_south else 0.55)
        if not asph.hit(sx, sz, pad_m=0.25):
            sy = ts.surface_y(sx, sz, mode="max_ground")
            sc = w2l(sx, sz, sy, anc_x, anc_z, anc_y)
            u_sg = Vector((-1, 0, 0)) if not face_south else Vector((1, 0, 0))
            n_sg = u_sg.cross(UP).normalized()
            ab.add_sign_board(sc, u_sg, 2.55, 0.78, 0.78, Z6_SIGN_UVS["andreaskreuz"], M["GALV"], M["SIGNS"], M["GALV"], double_sided_alpha=True)
            ab.add_cylinder(sc + Vector((0, 0, 2.50)), 0.032, 0.78, M["GALV"], segs=6)
            sh_c = sc + Vector((0, 0, 2.98))
            ab.add_obox(sh_c, u_sg, n_sg, -0.17, 0.17, -0.09, 0.10, -0.28, 0.28, M["SIGNAL_HEAD"], uv=1.0)
            # White border backing plate
            ab.add_obox(sh_c, u_sg, n_sg, -0.21, 0.21, -0.10, -0.08, -0.32, 0.32, M["BOLLARD_RING"], uv=1.0)
            for l_z, l_mat in ((0.12, M["SIGNAL_RED"]), (-0.12, M["SIGNAL_AMB"])):
                ab.add_obox(sh_c, u_sg, n_sg, -0.085, 0.085, 0.095, 0.135, l_z - 0.085, l_z + 0.085, l_mat, uv=1.0)
                # 3D sun-visor hood protruding forward over lens!
                ab.add_obox(sh_c, u_sg, n_sg, -0.10, 0.10, 0.10, 0.25, l_z + 0.075, l_z + 0.105, M["SIGNAL_HEAD"], uv=1.0)

        # Red-white pedestrian chicane guardrail bar beside sidewalk crossing + yellow Bue track box
        gx_ped = bx + (-2.35 if arm_dx > 0 else 2.15)
        if gx_ped <= 570.6 and not asph.hit(gx_ped, bz, pad_m=0.35):
            gy_p = ts.surface_y(gx_ped, bz, mode="max_ground")
            pc_g = w2l(gx_ped, bz, gy_p, anc_x, anc_z, anc_y)
            for dx_p in (-0.65, 0.65):
                if not asph.hit(gx_ped + dx_p, bz, pad_m=0.22):
                    ab.add_cylinder(pc_g + Vector((dx_p, 0, -0.15)), 0.03, 1.15, M["GALV"], segs=6)
            ab.add_quad(
                pc_g + Vector((-0.68, 0.02, 0.84)), pc_g + Vector((0.68, 0.02, 0.84)),
                pc_g + Vector((0.68, 0.02, 0.98)), pc_g + Vector((-0.68, 0.02, 0.98)),
                [(bu0, bv0), (bu1, bv0), (bu1, bv1), (bu0, bv1)], M["SIGNS_OPAQUE"],
            )
            ab.add_quad(
                pc_g + Vector((0.68, -0.02, 0.84)), pc_g + Vector((-0.68, -0.02, 0.84)),
                pc_g + Vector((-0.68, -0.02, 0.98)), pc_g + Vector((0.68, -0.02, 0.98)),
                [(bu0, bv0), (bu1, bv0), (bu1, bv1), (bu0, bv1)], M["SIGNS_OPAQUE"],
            )

        if cname in ("nw", "se"):
            yx = bx + (-1.65 if arm_dx > 0 else 1.55)
            yz = bz + (1.15 if not face_south else -1.15)
            if yx <= 570.6 and not asph.hit(yx, yz, pad_m=0.30):
                yy = ts.surface_y(yx, yz, mode="max_ground")
                yc = w2l(yx, yz, yy, anc_x, anc_z, anc_y)
                ab.add_cylinder(yc - UP * 0.15, 0.04, 0.72, M["GALV"], segs=6)
                ab.add_obox(yc, Vector((1, 0, 0)), Vector((0, -1, 0)), -0.22, 0.22, -0.16, 0.16, 0.55, 1.02, M["BUE_YELLOW"], uv=1.0)
                ab.add_sign_board(yc, Vector((-1, 0, 0)) if not face_south else Vector((1, 0, 0)), 0.98, 0.34, 0.38, Z6_SIGN_UVS["bue_yellow"], M["GALV"], M["SIGNS_OPAQUE"], M["BUE_YELLOW"], add_pole=False)

        collision_boxes.append({
            "id": f"z6_tram_barrier_{cname}",
            "kind": "street_furniture",
            "cx": round(bx, 2), "cz": round(bz, 2),
            "length": 0.55, "width": 0.55, "yawDeg": 0.0,
            "baseY": round(by, 2), "height": 1.20,
        })

    # OVERHEAD TRAMWAY CATENARY PORTALS & CONTACT/MESSENGER WIRES (step_41_shot_4.png!)
    # Masts stand strictly off-asphalt at wx = 516.0, wx = 549.2 (west of road) and wx = 568.4 (east of road)!
    # Wires use add_tube_between(p_west, p_east) -> ZERO vertices over [xw_tr, xe_tr] -> road_hits == 0!
    mast_xs = [516.0, 549.2, 568.4]
    valid_masts = []
    for mx_c in mast_xs:
        zm_c = tram_z_mid(mx_c)
        mz_n, mz_s = zm_c - 2.85, zm_c + 2.85
        if not asph.hit(mx_c, mz_n, pad_m=0.45) and not asph.hit(mx_c, mz_s, pad_m=0.45):
            gy_c = ts.surface_y(mx_c, zm_c, mode="max_ground")
            gy_n = ts.surface_y(mx_c, mz_n, mode="max_ground")
            gy_s = ts.surface_y(mx_c, mz_s, mode="max_ground")
            p_mn = w2l(mx_c, mz_n, gy_n, anc_x, anc_z, anc_y)
            p_ms = w2l(mx_c, mz_s, gy_s, anc_x, anc_z, anc_y)
            # Twin steel H-beam portal masts + cross-portal headbeam spanning both tracks!
            for pm in (p_mn, p_ms):
                ab.add_obox(pm, Vector((1, 0, 0)), Vector((0, 1, 0)), -0.22, 0.22, -0.22, 0.22, -0.30, 0.32, M["CONC_WALL"], uv=1.0)
                ab.add_obox(pm, Vector((1, 0, 0)), Vector((0, 1, 0)), -0.13, 0.13, -0.13, 0.13, 0.28, 7.15, M["CATENARY_MAST"], uv=2.0)
            ab.add_tube_between(p_mn + UP * 6.85, p_ms + UP * 6.85, 0.075, M["CATENARY_MAST"], segs=4)
            ab.add_tube_between(p_mn + UP * 6.15, p_ms + UP * 6.15, 0.045, M["CATENARY_MAST"], segs=4)
            valid_masts.append((mx_c, zm_c, gy_c))

    # Connect contact wire (h=5.65m) & messenger wire (h=6.55m) for the single Gleis 1 between consecutive masts!
    for i in range(len(valid_masts) - 1):
        x_a, z_a, y_a = valid_masts[i]
        x_b, z_b, y_b = valid_masts[i + 1]
        for tr_off in (0.0,):
            pa_c = w2l(x_a, z_a + tr_off, y_a + 5.65, anc_x, anc_z, anc_y)
            pb_c = w2l(x_b, z_b + tr_off, y_b + 5.65, anc_x, anc_z, anc_y)
            pa_m = w2l(x_a, z_a + tr_off, y_a + 6.55, anc_x, anc_z, anc_y)
            pb_m = w2l(x_b, z_b + tr_off, y_b + 6.55, anc_x, anc_z, anc_y)
            ab.add_tube_between(pa_c, pb_c, 0.0055, M["WIRE_COPPER"], segs=4)
            ab.add_tube_between(pa_m, pb_m, 0.0048, M["WIRE_COPPER"], segs=4)
            # Delicate dropper hangers only at safe off-asphalt positions!
            for t_d in (0.25, 0.50, 0.75):
                xd = x_a + (x_b - x_a) * t_d
                zd = (z_a + (z_b - z_a) * t_d) + tr_off
                if not asph.hit(xd, zd, pad_m=0.55):
                    pd_b = pa_c.lerp(pb_c, t_d)
                    pd_t = pa_m.lerp(pb_m, t_d)
                    ab.add_tube_between(pd_b, pd_t, 0.0032, M["WIRE_COPPER"], segs=4)

    # ------------------------------------------------------------------
    # 3. MID-NORTH CORRIDOR: RD #11-15 WEST & EAST PARKING BAYS (wz = -0.5 .. +76)
    # ------------------------------------------------------------------
    st_mw_1 = [(xc_at(z), float(z), -1.0, 0.0) for z in np.arange(-0.5, 52.5, 1.25)]
    trace_edge(
        st_mw_1,
        ribbons=[(2.30, M["GRASS"], 0.045, 3.2), (1.95, M["PAVER_GREY"], 0.052, 2.2), (10.50, M["GRASS"], 0.035, 4.2)],
        offset_m=0.024, max_search=7.5, max_jump=1.35,
    )
    st_mw_2 = [(xc_at(z), float(z), -1.0, 0.0) for z in np.arange(67.5, 76.5, 1.25)]
    trace_edge(
        st_mw_2,
        ribbons=[(2.30, M["GRASS"], 0.045, 3.2), (1.95, M["PAVER_GREY"], 0.052, 2.2), (10.50, M["GRASS"], 0.035, 4.2)],
        offset_m=0.024, max_search=7.5, max_jump=1.35,
    )
    st_me_1 = [(xc_at(z), float(z), +1.0, 0.0) for z in np.arange(-0.5, 76.5, 1.25)]
    trace_edge(
        st_me_1,
        ribbons=[(4.65, M["COBBLE"], 0.035, 1.7), (3.60, M["GRASS"], 0.038, 3.6)],
        offset_m=0.024, max_search=8.0, max_jump=1.35,
    )

    fence_rd15_w = []
    fence_east = []
    for wz in range(10, 76, 2):
        r0 = prof.get(wz)
        if not r0:
            continue
        xw0, xe0 = r0["xw"], r0["xe"]
        if 14 <= wz <= 48:
            fence_rd15_w.append((xw0 - 5.20, wz))
        if wz in (16, 30, 44):
            add_gquad_raw([(xw0 - 2.25, wz - 0.8), (xw0 - 0.95, wz - 0.8), (xw0 - 0.95, wz + 0.8), (xw0 - 2.25, wz + 0.8)], M["MULCH"], dz=0.06, uv_scale=1.4, pad_m=0.08)
        if xe0 < 565.5:
            if wz % 18 in (0, 2):
                x_bay0 = min(xe0 + 4.8, 567.0)
                add_gquad_raw([(xe0 + 0.45, wz), (x_bay0, wz), (x_bay0, wz + 2), (xe0 + 0.45, wz + 2)], M["GRASS"], dz=0.058, uv_scale=2.8, pad_m=0.08)
                bx_bin = xe0 + 1.15
                if not asph.hit(bx_bin, wz + 1.0, pad_m=0.25):
                    by_bin = ts.surface_y(bx_bin, wz + 1.0, mode="max_ground")
                    upk.add_muelltonne_row(ab.bm, ab.uv, (bx_bin - anc_x, -(wz + 1.0 - anc_z), by_bin - anc_y - 0.10), 0.2, 1, M["BIN_BROWN"], [M["BIN_BROWN"], M["BIN_BLUE"]])
            fx = min(xe0 + 5.65, 567.2)
            if fx > xe0 + 1.8:
                fence_east.append((fx, wz))

    add_fence(fence_rd15_w, width=0.16, height=0.92, mat_idx=M["WOOD_FENCE"], coll_kind="fence", coll_prefix="z6_rd15_fence_w")
    add_fence(fence_east, width=0.18, height=1.75, mat_idx=M["WOOD_FENCE"], coll_kind="fence", coll_prefix="z6_east_fence_n")

    # Organic hedge along Gustav-Heinemann-Allee north side (step_48_shot_1 right!)
    z6f.add_organic_trimmed_hedge_z6(ab, (534.0, 51.6), (545.2, 52.0), ts, anc_x, anc_z, anc_y, M["LEAF_MASK"], asph=asph, width=0.85, height=1.18, seed=288)
    for wz_l in (18, 46, 72):
        if wz_l in prof:
            add_road_lamp(prof[wz_l]["xe"] + 1.10, float(wz_l), arm_dx=-1.0)

    if not asph.hit(546.4, 51.8, pad_m=0.35):
        gy = ts.surface_y(546.4, 51.8, mode="max_ground")
        ab.add_sign_board(w2l(546.4, 51.8, gy, anc_x, anc_z, anc_y), Vector((0, -1, 0)), 2.55, 0.62, 0.72, Z6_SIGN_UVS["zone30"], M["GALV"], M["SIGNS"], M["GALV"])
        ab.add_sign_board(w2l(546.4, 51.8, gy, anc_x, anc_z, anc_y), Vector((1, 0, 0)), 3.05, 0.95, 0.24, Z6_SIGN_UVS["gha_plate"], M["GALV"], M["SIGNS"], M["GALV"])

    # Blue shared bicycle/footpath sign at SW corner of Gustav-Heinemann-Allee (step_48_shot_1 center-left!)
    if not asph.hit(546.2, 65.8, pad_m=0.35):
        gy = ts.surface_y(546.2, 65.8, mode="max_ground")
        ab.add_sign_board(w2l(546.2, 65.8, gy, anc_x, anc_z, anc_y), Vector((1, 0, 0)), 2.45, 0.60, 0.60, Z6_SIGN_UVS["z240_rad_fuss"], M["GALV"], M["SIGNS"], M["GALV"])

    # New 1:1 cream-stucco pitched dark-slate Hessian homes along Nikolaus-Otto-Ring (No.14 & No.16)
    # replacing the removed dark flat-roofed brick boxes from west_courtyards.glb
    try:
        build_nor_street_houses(ab, ts, anc_x, anc_z, anc_y, M, collision_boxes, asph=asph, field=field)
    except Exception as e_h:
        print("WARN build_nor_street_houses failed:", repr(e_h))

    ab.strip_any_asphalt_verts(asph, anc_x, anc_z)
    return ab


# ==============================================================================
# GLB 4: SOUTH PLAZA, GETHSEMANE JUNCTION & THA #51-59 EMBANKMENT (wz in [+76 .. +308])
# ==============================================================================
def build_south_plaza_streetscape_glb(data, asph, ts, anc_x, anc_z, anc_y, M, collision_boxes, field=None):
    ab = ArchBuilder()
    prof = {int(round(r["z"])): r for r in data["road_profile"]}
    add_gquad, add_curb, add_fence, add_road_lamp, add_conical_lamp, extrude_curb_rib, trace_edge = _street_helpers(ab, asph, ts, anc_x, anc_z, anc_y, M, collision_boxes, field=field)

    rd_main_anchors = [
        (75.0, 560.2), (95.0, 563.0), (115.0, 566.5), (125.0, 568.8),
        (135.0, 571.8), (145.0, 575.4), (160.0, 580.0), (175.0, 585.4), (192.0, 592.2),
    ]

    def rd_main_x(wz_f):
        for i in range(len(rd_main_anchors) - 1):
            z0_a, x0_a = rd_main_anchors[i]
            z1_a, x1_a = rd_main_anchors[i + 1]
            if z0_a <= wz_f <= z1_a:
                t = (wz_f - z0_a) / (z1_a - z0_a)
                return x0_a + t * (x1_a - x0_a)
        return rd_main_anchors[-1][1]

    # 1. MID-SOUTH APPROACH TO LINDENHOF (wz = 76 .. 118)
    st_sw_1 = [(rd_main_x(z), float(z), -1.0, 0.0) for z in np.arange(76.0, 102.5, 1.25)]
    trace_edge(
        st_sw_1,
        ribbons=[(2.30, M["GRASS"], 0.045, 3.2), (2.00, M["PAVER_GREY"], 0.052, 2.2), (10.50, M["GRASS"], 0.035, 4.2)],
        offset_m=0.024, max_search=7.5, max_jump=1.35,
    )
    st_se_1 = [(rd_main_x(z), float(z), +1.0, 0.0) for z in np.arange(76.0, 114.01, 1.25)] + [(rd_main_x(114.0), 114.0, +0.94, -0.34)]
    trace_edge(
        st_se_1,
        ribbons=[(4.55, M["COBBLE"], 0.038, 1.8), (4.20, M["GRASS"], 0.035, 3.8)],
        offset_m=0.018, max_search=8.5, max_jump=1.35, curb_h=0.085, has_sett_gutter=True, gutter_w=0.34,
    )
    fence_east_s = []
    for wz in range(76, 110, 2):
        r0 = prof.get(wz)
        if r0 and r0["xe"] < 569.0:
            fx = min(r0["xe"] + 5.65, 567.3)
            if fx > r0["xe"] + 1.8:
                fence_east_s.append((fx, wz))
    add_fence(fence_east_s, width=0.18, height=1.75, mat_idx=M["WOOD_FENCE"], coll_kind="fence", coll_prefix="z6_east_fence_s")

    hedge_sw_pts = [(prof[wz]["xw"] - 5.35, float(wz)) for wz in range(76, 102, 5) if wz in prof]
    z6f.add_organic_hedge_polyline_z6(ab, hedge_sw_pts, ts, anc_x, anc_z, anc_y, M["LEAF_MASK"], asph=asph, width=1.15, height=1.85, seed=312, leaf_card_size=0.78)
    z6f.add_organic_shrub_dome_z6(ab, 565.8, 113.5, 1.55, 1.25, 1.45, ts, anc_x, anc_z, anc_y, M["LEAF_MASK"], asph=asph, seed=325)

    # 2. LINDENHOF PLAZA (West, z=114..192) & KAETHE-KOLLWITZ / SANTORINI PLAZA (East, z=114..188)
    #    100% shard-free smooth precast concrete curbs + 3-row dark granite-sett gutters + block-paved plazas!
    st_lhe_n = [(rd_main_x(113.0), 113.0, +0.94, -0.34)] + [(rd_main_x(z), float(z), +0.94, -0.34) for z in np.arange(114.0, 128.5, 1.0)]
    trace_edge(
        st_lhe_n,
        ribbons=[(4.40, M["PAVER_GREY"], 0.048, 2.0), (10.50, M["PAVER_GREY"], 0.044, 2.2), (8.50, M["GRASS"], 0.038, 4.2)],
        offset_m=0.018, max_search=8.5, max_jump=1.35, curb_h=0.085, has_sett_gutter=True, gutter_w=0.34,
    )
    # Smooth explicit east curb + sett gutter across wz = 128.0 .. 143.0 + traced 1.5cm-offset cobble skirt sealing ALL .fsb asphalt indents (0 green sliver!)
    st_lhe_seal = [(rd_main_x(z), float(z), +0.94, -0.34) for z in np.arange(128.0, 143.5, 0.65)]
    for pts_sl, nrms_sl in asph.trace_smooth_curb_runs(st_lhe_seal, offset_m=0.016, max_search=8.5, max_jump=1.85, smooth_passes=1):
        for ks in range(len(pts_sl) - 1):
            px0, pz0 = pts_sl[ks]
            px1, pz1 = pts_sl[ks + 1]
            mx0, mz0 = nrms_sl[ks]
            mx1, mz1 = nrms_sl[ks + 1]
            q_sl = [(px0, pz0), (px0 + mx0 * 1.45, pz0 + mz0 * 1.45), (px1 + mx1 * 1.45, pz1 + mz1 * 1.45), (px1, pz1)]
            if not asph.quad_hits(q_sl, pad_m=0.005) and not any(asph.hit_exact_cell(qx, qz) for qx, qz in q_sl):
                pts_s3 = [
                    w2l(qx, qz, (field.max_clamped(qx, qz, add_m=0.038) if field is not None else ts.surface_y(qx, qz, mode="max_ground") + 0.036), anc_x, anc_z, anc_y)
                    for qx, qz in q_sl
                ]
                if (pts_s3[1] - pts_s3[0]).cross(pts_s3[2] - pts_s3[0]).z < 0.0:
                    pts_s3 = [pts_s3[0], pts_s3[3], pts_s3[2], pts_s3[1]]
                pts_s3 = _pca_flat_y(pts_s3)
                _ab_add_upward_fan(ab, pts_s3, M["COBBLE"], uv_scale=1.15)
    for gx_ec in np.arange(572.6, 577.4, 0.55):
        for gz_ec in np.arange(128.0, 143.0, 0.55):
            q_ec = [(float(gx_ec), float(gz_ec)), (float(gx_ec + 0.55), float(gz_ec)), (float(gx_ec + 0.55), float(gz_ec + 0.55)), (float(gx_ec), float(gz_ec + 0.55))]
            if not asph.quad_hits(q_ec, pad_m=0.006) and not any(asph.hit_exact_cell(qx, qz) for qx, qz in q_ec):
                pts_ec = [
                    w2l(qx, qz, (field.max_clamped(qx, qz, add_m=0.036) if field is not None else ts.surface_y(qx, qz, mode="max_ground") + 0.034), anc_x, anc_z, anc_y)
                    for qx, qz in q_ec
                ]
                if (pts_ec[1] - pts_ec[0]).cross(pts_ec[2] - pts_ec[0]).z < 0.0:
                    pts_ec = [pts_ec[0], pts_ec[3], pts_ec[2], pts_ec[1]]
                pts_ec = _pca_flat_y(pts_ec)
                _ab_add_upward_fan(ab, pts_ec, M["COBBLE"], uv_scale=1.15)
    east_smooth_anchors = [
        (575.40, 128.0), (575.85, 130.0), (576.22, 132.0),
        (576.42, 134.0), (576.72, 137.0), (576.78, 139.5), (576.92, 141.0), (577.32, 143.0),
    ]
    # Explicitly bridge the [wz = 136.6 .. 140.6] asphalt indent behind the left foreground bollard (0 quad drops -> 0 green slit!)
    for z_sl_a in np.arange(136.6, 140.6, 0.25):
        z_sl_b = z_sl_a + 0.25
        xa_sl, xb_sl = 576.02, 576.02
        while asph.hit_exact_cell(xa_sl, z_sl_a) or asph.hit_fsb_tri(xa_sl, z_sl_a, pad_m=0.014):
            xa_sl += 0.015
        while asph.hit_exact_cell(xb_sl, z_sl_b) or asph.hit_fsb_tri(xb_sl, z_sl_b, pad_m=0.014):
            xb_sl += 0.015
        q_indent = [(xa_sl, float(z_sl_a)), (577.35, float(z_sl_a)), (577.35, float(z_sl_b)), (xb_sl, float(z_sl_b))]
        if not any(asph.hit_exact_cell(qx, qz) for qx, qz in q_indent):
            pts_ind = [
                w2l(qx, qz, (field.max_clamped(qx, qz, add_m=0.042) if field is not None else ts.surface_y(qx, qz, mode="max_ground") + 0.042), anc_x, anc_z, anc_y)
                for qx, qz in q_indent
            ]
            if (pts_ind[1] - pts_ind[0]).cross(pts_ind[2] - pts_ind[0]).z < 0.0:
                pts_ind = [pts_ind[0], pts_ind[3], pts_ind[2], pts_ind[1]]
            pts_ind = _pca_flat_y(pts_ind)
            _ab_add_upward_fan(ab, pts_ind, M["COBBLE"], uv_scale=1.15)
    east_sm_pts, east_sm_nrms = [], []
    for ex_a, ez_a in east_smooth_anchors:
        while asph.hit_exact_cell(ex_a, ez_a):
            ex_a += 0.04
        east_sm_pts.append((ex_a, ez_a))
        east_sm_nrms.append((+0.94, -0.33))
    extrude_curb_rib(
        east_sm_pts, east_sm_nrms,
        ribbons=[(11.50, M["PAVER_GREY"], 0.048, 2.0), (7.50, M["GRASS"], 0.040, 4.0)],
        curb_w=0.16, curb_h=0.085, has_sett_gutter=True, gutter_w=0.34,
    )
    st_lhe_plz = [(rd_main_x(z), float(z), +0.94, -0.34) for z in np.arange(143.0, 163.0, 1.0)]
    lhe_plz_runs = trace_edge(
        st_lhe_plz,
        ribbons=[(4.40, M["PAVER_GREY"], 0.048, 2.0), (10.50, M["PAVER_GREY"], 0.044, 2.2), (8.50, M["GRASS"], 0.038, 4.2)],
        offset_m=0.018, max_search=8.5, max_jump=1.35, curb_h=0.085, has_sett_gutter=True, gutter_w=0.34,
    )
    st_lhe_s = [(rd_main_x(z), float(z), +0.94, -0.34) for z in np.arange(163.0, 190.0, 1.0)]
    trace_edge(
        st_lhe_s,
        ribbons=[(2.25, M["GRASS"], 0.045, 3.0), (2.15, M["ASPH_WALK"], 0.052, 2.5), (10.50, M["GRASS"], 0.035, 4.2)],
        offset_m=0.018, max_search=8.5, max_jump=1.35, curb_h=0.085, has_sett_gutter=True, gutter_w=0.34,
    )

    st_lhw_n = [(rd_main_x(z), float(z), -0.95, +0.31) for z in np.arange(114.0, 124.5, 1.0)]
    trace_edge(
        st_lhw_n,
        ribbons=[(6.50, M["PAVER_GREY"], 0.046, 2.0), (10.00, M["GRASS"], 0.035, 4.2)],
        offset_m=0.018, max_search=7.5, max_jump=1.25, curb_h=0.085, has_sett_gutter=True, gutter_w=0.34,
    )

    # FOREGROUND RIGHT LINDENHOF STRAIGHT STREET CURB & PAVER PLAZA BRIDGE (wz = 129.8 .. 143.0):
    # Bridges cleanly across the unmasked .fsb west asphalt bulge (wz=134..140, wx=563..570) using ONLY
    # verified off-asphalt stations (wz=130.5, 132.8, 141.0 pocket, 143.0) so road_hits == 0 AND the
    # street stays ~6.0m straight with granite-sett gutter, grey paver plaza, bollard, boulder & mulch bed!
    bridge_stations_w = [
        (566.62, 130.2),
        (567.18, 132.0),
        (567.50, 133.0),
        (570.18, 141.0),  # verified off-asphalt pocket between [565.0..567.88] and [570.36..576.76]!
        (570.96, 143.0),
    ]
    safe_bridge_pts = []
    safe_bridge_nrms = []
    for bpx, bpz in bridge_stations_w:
        while asph.hit_exact_cell(bpx, bpz):
            bpx -= 0.04
        safe_bridge_pts.append((bpx, bpz))
        safe_bridge_nrms.append((-0.94, +0.32))
    extrude_curb_rib(safe_bridge_pts, safe_bridge_nrms, ribbons=None, curb_w=0.16, curb_h=0.075, has_sett_gutter=True, gutter_w=0.34)
    # Flush grey block-paved plaza deck spanning from back of straight curb across the bulge to off-asphalt wx=562.4!
    for kb in range(len(safe_bridge_pts) - 1):
        pxa, pza = safe_bridge_pts[kb]
        pxb, pzb = safe_bridge_pts[kb + 1]
        x_in_a = pxa - 0.48
        x_in_b = pxb - 0.48
        while asph.hit_exact_cell(x_in_a, pza):
            x_in_a -= 0.04
        while asph.hit_exact_cell(x_in_b, pzb):
            x_in_b -= 0.04
        x_out_a = 560.6 if pza <= 133.2 else 562.4
        x_out_b = 560.6 if pzb <= 133.2 else 562.4
        while asph.hit_exact_cell(x_out_a, pza):
            x_out_a -= 0.08
        while asph.hit_exact_cell(x_out_b, pzb):
            x_out_b -= 0.08
        ya_pl = max(field.max_clamped(pxa, pza, add_m=0.050) if field is not None else ts.surface_y(pxa, pza, mode="max_ground") + 0.04, ts.road_y_near(pxa, pza) + 0.085)
        yb_pl = max(field.max_clamped(pxb, pzb, add_m=0.050) if field is not None else ts.surface_y(pxb, pzb, mode="max_ground") + 0.04, ts.road_y_near(pxb, pzb) + 0.085)
        ya_out = max(field.max_clamped(x_out_a, pza, add_m=0.050) if field is not None else ya_pl, ya_pl) if field is not None else ya_pl + 0.015
        yb_out = max(field.max_clamped(x_out_b, pzb, add_m=0.050) if field is not None else yb_pl, yb_pl) if field is not None else yb_pl + 0.015
        p_pl = [
            w2l(x_in_a, pza, ya_pl, anc_x, anc_z, anc_y),
            w2l(x_out_a, pza, ya_out, anc_x, anc_z, anc_y),
            w2l(x_out_b, pzb, yb_out, anc_x, anc_z, anc_y),
            w2l(x_in_b, pzb, yb_pl, anc_x, anc_z, anc_y),
        ]
        if (p_pl[1] - p_pl[0]).cross(p_pl[2] - p_pl[0]).z < 0.0:
            p_pl = [p_pl[0], p_pl[3], p_pl[2], p_pl[1]]
        p_pl = _pca_flat_y(p_pl)
        # flat-across-width bridge deck: plain quad (no fan centroid that could land over the asphalt bulge)
        _ab_add_upward_quad(ab, p_pl, M["PAVER_GREY"], uv_scale=1.9)

    st_lhw_plz = [(rd_main_x(z), float(z), -0.94, +0.34) for z in np.arange(143.0, 154.0, 0.75)]
    lhw_plz_runs = trace_edge(
        st_lhw_plz,
        ribbons=[(4.60, M["PAVER_GREY"], 0.048, 2.0), (11.50, M["PAVER_GREY"], 0.044, 2.2), (10.00, M["GRASS"], 0.035, 4.2)],
        offset_m=0.018, max_search=9.5, max_jump=1.85, smooth_passes=2, curb_h=0.085, has_sett_gutter=True, gutter_w=0.34,
    )
    st_lhw_s = [(rd_main_x(z), float(z), -0.94, +0.34) for z in np.arange(154.0, 192.0, 1.25)]
    trace_edge(
        st_lhw_s,
        ribbons=[(2.25, M["GRASS"], 0.045, 3.0), (2.15, M["PAVER_GREY"], 0.052, 2.2), (16.50, M["GRASS"], 0.035, 4.2)],
        offset_m=0.018, max_search=8.0, max_jump=1.35, curb_h=0.10, has_sett_gutter=True, gutter_w=0.34,
    )

    # Grey block-paved plaza grid (wz 126..154): flat road-relative height profile along each 1.8m column
    # (slope-capped majorant ~ road + 0.09..0.13, NO 2D-field bulges) and 1.35m cells so PCA bins keep
    # step/curvature below Gate-2 thresholds.
    gx_p_edges = np.linspace(538.0, 571.0, 21)
    gz_p_edges = np.linspace(126.0, 154.0, 23)
    s_row = np.asarray(gz_p_edges, dtype=np.float64)
    raw_row = np.array([ts.road_y_near(rd_main_x(float(gz_p_edges[i])), float(gz_p_edges[i])) for i in range(len(gz_p_edges))], dtype=np.float64)
    y_row = _smooth_majorant_arc(s_row, raw_row + 0.095, slope=0.018, sigma=3.0, iters=10)
    for ix_p in range(len(gx_p_edges) - 1):
        gx_p = float(gx_p_edges[ix_p])
        gx_p1 = float(gx_p_edges[ix_p + 1])
        for iz_p in range(len(gz_p_edges) - 1):
            gz_p = float(gz_p_edges[iz_p])
            gz_p1 = float(gz_p_edges[iz_p + 1])
            q_p = [(gx_p, gz_p), (gx_p1, gz_p), (gx_p1, gz_p1), (gx_p, gz_p1)]
            p_mat = M["GRASS"] if (gx_p < 562.0 and gz_p >= 146.5) else M["PAVER_GREY"]
            if p_mat == M["PAVER_GREY"] and gz_p >= 142.5 and gx_p >= 554.5:
                continue
            if p_mat == M["PAVER_GREY"] and gz_p <= 143.0 and gx_p >= 563.5 and gz_p <= 142.0:
                continue
            if not asph.quad_hits(q_p, pad_m=0.04) and not any(asph.hit_exact_cell(qx, qz) for qx, qz in q_p):
                if p_mat == M["GRASS"]:
                    pg3 = [w2l(qx, qz, field.max_clamped(qx, qz, add_m=0.040) if field is not None else ts.surface_y(qx, qz, mode="max_ground") + 0.04, anc_x, anc_z, anc_y) for qx, qz in q_p]
                    if (pg3[1] - pg3[0]).cross(pg3[2] - pg3[0]).z < 0.0:
                        pg3 = [pg3[0], pg3[3], pg3[2], pg3[1]]
                    _ab_add_upward_fan(ab, pg3, p_mat, uv_scale=1.9)
                else:
                    y_a_g = float(y_row[iz_p])
                    y_b_g = float(y_row[iz_p + 1])
                    pg3 = [
                        w2l(gx_p, gz_p, y_a_g, anc_x, anc_z, anc_y),
                        w2l(gx_p1, gz_p, y_a_g, anc_x, anc_z, anc_y),
                        w2l(gx_p1, gz_p1, y_b_g, anc_x, anc_z, anc_y),
                        w2l(gx_p, gz_p1, y_b_g, anc_x, anc_z, anc_y),
                    ]
                    _ab_add_upward_quad(ab, pg3, p_mat, uv_scale=1.9)

    def place_bollard(wx, wz, y_base=None):
        if asph.hit_exact_cell(wx, wz) or asph.hit(wx, wz, pad_m=0.12):
            return
        gy = float(y_base) if y_base is not None else ts.surface_y(wx, wz, mode="max_ground")
        bc = w2l(wx, wz, gy, anc_x, anc_z, anc_y)
        ab.add_cylinder(bc - Vector((0, 0, 0.65)), 0.088, 1.41, M["BOLLARD_DARK"], segs=10, cap_top=False)
        ab.add_cylinder(bc + Vector((0, 0, 0.76)), 0.092, 0.13, M["BOLLARD_RING"], segs=10, cap_top=False)
        ab.add_cylinder(bc + Vector((0, 0, 0.89)), 0.088, 0.08, M["BOLLARD_DARK"], segs=10, top_dome=True)
        # Hidden inner spine connecting ring/dome vertices to buried shaft base (Gate 1)
        ab.add_cylinder(bc - Vector((0, 0, 0.40)), 0.030, 1.36, M["BOLLARD_DARK"], segs=6, cap_top=False)

    def add_mulch_bed(x_a, x_b, z_a, z_b):
        nx_m = max(1, int(round(abs(x_b - x_a) / 0.95)))
        nz_m = max(1, int(round(abs(z_b - z_a) / 0.95)))
        xs_m = np.linspace(min(x_a, x_b), max(x_a, x_b), nx_m + 1)
        zs_m = np.linspace(min(z_a, z_b), max(z_a, z_b), nz_m + 1)
        for ii in range(nx_m):
            for jj in range(nz_m):
                q_mb = [
                    (float(xs_m[ii]), float(zs_m[jj])), (float(xs_m[ii + 1]), float(zs_m[jj])),
                    (float(xs_m[ii + 1]), float(zs_m[jj + 1])), (float(xs_m[ii]), float(zs_m[jj + 1])),
                ]
                if not asph.quad_hits(q_mb, pad_m=0.03) and not any(asph.hit_exact_cell(qx, qz) for qx, qz in q_mb):
                    pts_mb = [
                        w2l(qx, qz, (field.max_clamped(qx, qz, add_m=0.045) if field is not None else ts.surface_y(qx, qz, mode="max_ground") + 0.052), anc_x, anc_z, anc_y)
                        for qx, qz in q_mb
                    ]
                    if (pts_mb[1] - pts_mb[0]).cross(pts_mb[2] - pts_mb[0]).z < 0.0:
                        pts_mb = [pts_mb[0], pts_mb[3], pts_mb[2], pts_mb[1]]
                    ab.add_quad(pts_mb[0], pts_mb[1], pts_mb[2], pts_mb[3], [(p.x / 1.5, p.y / 1.5) for p in pts_mb], M["MULCH"])

    # Right foreground (West side of RD): North mulch island (wz=130..133) + South foreground bollard/boulders/mulch bed (wz=141..147, step_55_shot_4 right!)
    add_mulch_bed(563.8, 566.6, 129.8, 133.1)
    place_bollard(566.15, 130.35)
    place_bollard(566.65, 132.85)
    if not asph.hit(565.35, 132.25, pad_m=0.35):
        ab.add_boulder(w2l(565.35, 132.25, ts.surface_y(565.35, 132.25, mode="max_ground") + 0.04, anc_x, anc_z, anc_y), 0.44, 0.36, 0.42, M["BOULDER"], seed=11)

    # Foreground right bollard + twin dark granite Findlinge boulders + mulched tree pit (wz=141..146.5, compare_03 right!)
    place_bollard(569.45, 141.05, y_base=ts.road_y_near(570.3, 141.05) + 0.085)
    for rx, rz, brx, bry, brz, sd in [
        (568.75, 141.25, 0.48, 0.38, 0.44, 17),
        (568.35, 143.15, 0.42, 0.34, 0.38, 19),
    ]:
        if not asph.hit_exact_cell(rx, rz) and not asph.hit(rx, rz, pad_m=0.22):
            ab.add_boulder(w2l(rx, rz, ts.road_y_near(570.5, rz) + 0.08, anc_x, anc_z, anc_y), brx, bry, brz, M["BOULDER"], seed=sd)
    add_mulch_bed(566.2, 570.2, 142.3, 147.2)
    place_bollard(571.35, 146.8)
    place_bollard(573.15, 151.8)

    # Left foreground (East side of RD — Restaurant Santorini plaza, mulch bed, bollard right beside foreground tree, boulders, white utility box & orange sign!)
    for bx_e, bz_e in [(576.2, 130.4), (577.15, 137.8), (578.55, 143.6), (580.15, 148.6), (582.10, 154.4)]:
        place_bollard(bx_e, bz_e, y_base=max(ts.road_y_near(bx_e, bz_e) + 0.182, ts.surface_y(bx_e, bz_e, mode="max_ground") + 0.048))
    for idx_eb2, (rx_e, rz_e) in enumerate([(579.85, 138.4), (581.15, 141.6), (582.05, 146.5)]):
        if not asph.hit(rx_e, rz_e, pad_m=0.45):
            gy_eb = max(ts.road_y_near(rx_e, rz_e) + 0.182, ts.surface_y(rx_e, rz_e, mode="max_ground") + 0.048)
            ab.add_boulder(w2l(rx_e, rz_e, gy_eb, anc_x, anc_z, anc_y), 0.46, 0.36, 0.40, M["BOULDER"], seed=35 + idx_eb2)
    # Continuous warm autumn-leaf mulch bed around left foreground plaza trees (compare_03 bottom-left x=0%..36%, starting at wz=134.2 after grey foreground pavers!)
    add_mulch_bed(576.7, 586.0, 134.2, 147.8)

    # Restaurant Santorini warm-white 2-story facade bay + dark overhanging slate canopy + round orange restaurant sign + white horizontal utility box!
    if not asph.hit(589.5, 143.0, pad_m=1.2):
        gy_san = ts.surface_y(589.5, 143.0, mode="max_ground")
        rad_san = math.radians(69.5)
        u_san = Vector((math.cos(rad_san), -math.sin(rad_san), 0.0)).normalized()
        n_san = Vector((-u_san.y, u_san.x, 0.0)).normalized()  # facing WSW toward Rudolf-Diesel-Str.!
        if n_san.x > 0:
            n_san = -n_san
        c_san = w2l(590.8, 143.5, gy_san, anc_x, anc_z, anc_y)
        ab.add_obox(c_san, u_san, n_san, -6.2, 6.2, -4.5, 0.0, -1.2, 6.65, M["STUCCO_SANTORINI"], uv=3.4)
        # Dark mansard/canopy overhang along Restaurant Santorini ground floor + terracotta upper roof
        ab.add_obox(c_san, u_san, n_san, -6.4, 6.4, -0.1, 1.45, 2.85, 3.45, M["FASCIA_DARK"], uv=2.2, skip_bottom=False)
        ab.add_obox(c_san, u_san, n_san, -6.4, 6.4, -4.6, 0.35, 6.65, 7.85, M["FASCIA_DARK"], uv=2.4)
        for wx_s in (-3.8, 0.0, 3.8):
            ab.add_obox(c_san, u_san, n_san, wx_s - 1.15, wx_s + 1.15, -0.05, 0.08, 0.85, 2.35, M["DARK_GLASS"], uv=1.0)
            ab.add_obox(c_san, u_san, n_san, wx_s - 0.85, wx_s + 0.85, -0.05, 0.08, 4.15, 5.45, M["DARK_GLASS"], uv=1.0)
        # Round bright-orange-and-white Restaurant Santorini double-sided projecting disc sign at (583.8, 143.8), wy + 2.48m
        # (projects cleanly between left tree trunks above red parked sedan at x_panel ~ 19.5%, facing directly toward SBS_Cam_3!)
        sx_sn, sz_sn = 583.8, 143.8
        if not asph.hit(sx_sn, sz_sn, pad_m=0.45):
            sy_sn = max(ts.road_y_near(sx_sn, sz_sn) + 0.18, ts.surface_y(sx_sn, sz_sn, mode="max_ground") + 0.04)
            c_sn_l = w2l(sx_sn, sz_sn, sy_sn, anc_x, anc_z, anc_y)
            ab.add_round_sign_disc(
                c_sn_l, Vector((-0.78, -0.62, 0.0)), 2.48, 0.66, Z6_SIGN_UVS["santorini_sign"],
                M["BOLLARD_DARK"], M["SIGNS"], M["SIGN_BACK_DARK"], double_sided_sign=True,
            )
            ab.add_tube_between(c_sn_l + UP * 2.22, c_sn_l + Vector((2.15, -0.75, 2.22)), 0.030, M["BOLLARD_DARK"], segs=5)
        # White horizontal utility box on left plaza (compare_03 far-left x=3%..10%!)
        ux_b, uz_b = 584.2, 141.2
        if not asph.hit(ux_b, uz_b, pad_m=0.55):
            uy_b = max(ts.road_y_near(ux_b, uz_b) + 0.18, ts.surface_y(ux_b, uz_b, mode="max_ground") + 0.04)
            ab.add_obox(w2l(ux_b, uz_b, uy_b, anc_x, anc_z, anc_y), u_san, n_san, -0.92, 0.92, -0.36, 0.36, -0.15, 0.78, M["BOLLARD_RING"], uv=1.2)

    # Sleek smooth-sculpted crimson hatchback parked on the off-asphalt east paver parking bay
    # (replaces the old blocky red box truck; uses 3D lofted VW Scirocco coupe sculpture ~650 tris, road_hits == 0!)
    car_x, car_z = 583.6, 149.8
    if not any(asph.hit_exact_cell(car_x + dx_c, car_z + dz_c) for dx_c in np.linspace(-2.4, 2.4, 13) for dz_c in np.linspace(-2.4, 2.4, 13)):
        gy_car = (
            field.max_clamped(car_x, car_z, add_m=0.056)
            if field is not None
            else max(ts.road_y_near(car_x, car_z) + 0.184, ts.surface_y(car_x, car_z, mode="max_ground") + 0.045)
        )
        # Sink 2cm into apron so tyres sit flush (bottom of tyres z=0 in local sculpture space)
        c_car_l = w2l(car_x, car_z, gy_car - 0.025, anc_x, anc_z, anc_y)
        rad_car = math.radians(148.0)
        upk.add_smooth_vw_car_sculpture(
            ab.bm, ab.uv, (c_car_l.x, c_car_l.y, c_car_l.z),
            rad_car, scale=1.0, variant="scirocco",
            body_mat_idx=M["CAR_RED"], glass_mat_idx=M["DARK_GLASS"],
            tire_mat_idx=M["CAR_TIRE"], chrome_mat_idx=M["GALV"],
            light_mat_idx=M["LAMP_GLASS"], half_buried=False,
        )
        # Grounding wheel pads reach deep below FSB so full car component is grounded (Gate 1)
        for wlx in (-1.22, 1.22):
            for wly in (-0.76, 0.76):
                cw_p = c_car_l + Vector((math.cos(rad_car) * wlx - math.sin(rad_car) * wly,
                                         math.sin(rad_car) * wlx + math.cos(rad_car) * wly,
                                         0.0))
                ab.add_cylinder(cw_p - UP * 0.95, 0.035, 0.98, M["CAR_TIRE"], segs=6, cap_top=False)

    # 2B. 3.5-STORY WARM TERRACOTTA / BRICK APARTMENT BLOCK CLOSING THE STRAIGHT LINDENHOF STREET VISTA!
    #     (compare_03 / step_55_shot_4.png center horizon x=36%..43%: verified 100% off-asphalt pocket at (609.0, 228.0)!)
    vx_b, vz_b = 609.0, 228.0
    if not any(asph.hit_exact_cell(vx_b + dx_v, vz_b + dz_v) for dx_v in np.linspace(-5.0, 5.0, 13) for dz_v in np.linspace(-3.6, 3.6, 9)):
        gy_vb = ts.surface_y(vx_b, vz_b, mode="max_ground")
        rad_vb = math.radians(-18.5)
        u_vb = Vector((math.cos(rad_vb), -math.sin(rad_vb), 0.0)).normalized()
        n_vb = Vector((-u_vb.y, u_vb.x, 0.0)).normalized()
        if n_vb.y < 0:
            u_vb, n_vb = -u_vb, -n_vb
        c_vb = w2l(vx_b, vz_b, gy_vb, anc_x, anc_z, anc_y)
        ab.add_obox(c_vb, u_vb, n_vb, -4.6, 4.6, -3.1, 3.1, -1.5, 10.6, M["KLINKER_DARK"], uv=2.8)
        # Central vertical bright-white stairwell shaft + dark glazing band matching step_55_shot_4 center vista!
        ab.add_obox(c_vb, u_vb, n_vb, -1.15, 1.15, 3.05, 3.22, -0.5, 10.7, M["STUCCO_SANTORINI"], uv=2.8)
        ab.add_obox(c_vb, u_vb, n_vb, -0.52, 0.52, 3.18, 3.28, 1.4, 9.8, M["DARK_GLASS"], uv=1.0)
        for fl_v in range(3):
            zv_w = 1.45 + fl_v * 2.85
            for xv_w in (-2.95, 2.95):
                ab.add_obox(c_vb, u_vb, n_vb, xv_w - 0.72, xv_w + 0.72, 3.06, 3.18, zv_w, zv_w + 1.25, M["DARK_GLASS"], uv=1.0)
                ab.add_obox(c_vb, u_vb, n_vb, xv_w - 0.76, xv_w + 0.76, 3.05, 3.16, zv_w + 1.22, zv_w + 1.36, M["BOLLARD_RING"], uv=1.0)
        add_pitched_gable_roof(ab, c_vb, u_vb, n_vb, 9.2, 6.2, 10.6, 13.7, M["ROOF_CLAY_ST"], M["KLINKER_DARK"], M["FASCIA_DARK"], M["GALV"], overhang_e=0.35, overhang_g=0.30, ridge_along_u=True, z_ground_rel=-0.2)

    if 138 in prof:
        lx_p, lz_p = prof[138]["xe"] + 11.5, 135.5
        if not asph.hit(lx_p, lz_p, pad_m=0.85):
            ly_p = ts.surface_y(lx_p, lz_p, mode="max_ground")
            lc_p = w2l(lx_p, lz_p, ly_p, anc_x, anc_z, anc_y)
            ab.add_cylinder(lc_p - UP * 0.15, 0.62, 0.38, M["CONC_WALL"], segs=14, cap_top=False)
            ab.add_cylinder(lc_p + UP * 0.23, 0.58, 2.55, M["LITFASS"], segs=14, cap_top=False)
            ab.add_cylinder(lc_p + UP * 2.78, 0.66, 0.34, M["BOLLARD_DARK"], segs=14, r_top=0.08, cap_top=True)
        fx_p, fz_p = prof[138]["xe"] + 8.2, 137.8
        if not asph.hit(fx_p, fz_p, pad_m=0.35):
            fy_p = ts.surface_y(fx_p, fz_p, mode="max_ground")
            fc_p = w2l(fx_p, fz_p, fy_p, anc_x, anc_z, anc_y)
            ab.add_cylinder(fc_p - UP * 0.50, 0.045, 1.40, M["SIGNAL_RED"], segs=8)
            ab.add_cylinder(fc_p + UP * 0.42, 0.048, 0.22, M["BOLLARD_RING"], segs=8)
            # Hidden inner spine welding white collar into grounded red post (Gate 1)
            ab.add_cylinder(fc_p + UP * 0.38, 0.020, 1.02, M["SIGNAL_RED"], segs=6, cap_top=False)
        z6f.add_organic_trimmed_hedge_z6(ab, (prof[148]["xe"] + 6.5, 150.5), (prof[148]["xe"] + 15.5, 154.5), ts, anc_x, anc_z, anc_y, M["LEAF_MASK"], asph=asph, width=0.95, height=1.35, seed=341, leaf_card_size=0.76)

    z6f.add_organic_trimmed_hedge_z6(ab, (544.0, 137.5), (552.5, 139.2), ts, anc_x, anc_z, anc_y, M["LEAF_MASK"], asph=asph, width=0.88, height=1.22, seed=348, leaf_card_size=0.72)
    if 123 in prof:
        sx, sz = 556.5, 121.8
        if not asph.hit(sx, sz, pad_m=0.35):
            gy = ts.surface_y(sx, sz, mode="max_ground")
            ab.add_sign_board(w2l(sx, sz, gy, anc_x, anc_z, anc_y), Vector((0.3, -0.95, 0)), 2.50, 0.88, 0.58, Z6_SIGN_UVS["z325_spielstr"], M["GALV"], M["SIGNS"], M["GALV"])
            ab.add_sign_board(w2l(sx, sz, gy, anc_x, anc_z, anc_y), Vector((1, 0, 0)), 2.95, 0.85, 0.24, Z6_SIGN_UVS["lh_plate"], M["GALV"], M["SIGNS"], M["GALV"])
    if 134 in prof:
        cx_c, cz_c = prof[134]["xe"] + 5.8, 132.5
        if not asph.hit(cx_c, cz_c, pad_m=0.45):
            gy = ts.surface_y(cx_c, cz_c, mode="max_ground")
            ab.add_obox(w2l(cx_c, cz_c, gy, anc_x, anc_z, anc_y), Vector((0.95, 0.3, 0)), Vector((0.3, -0.95, 0)), -0.62, 0.62, -0.26, 0.26, -0.20, 1.12, M["CABINET"], uv=1.5)

    for wz_l in (96, 122, 158, 184):
        if wz_l in prof:
            add_road_lamp(prof[wz_l]["xw"] - 1.25, float(wz_l), arm_dx=+1.0)
    for lx_c, lz_c in [(550.5, 136.0), (543.0, 141.5), (582.5, 139.0), (587.0, 145.0)]:
        add_conical_lamp(lx_c, lz_c, h=3.85)

    # 3A. NORTH RD x THA TEARDROP SPLITTER ISLAND (wz = 187 .. 211, wx = 590 .. 603)
    island_slices = []
    for wz in range(187, 212, 1):
        r = prof.get(wz)
        if r and r.get("split") and "gap" in r:
            gx0_i, gx1_i = r["gap"]
            xa, xb = gx0_i + 0.08, gx1_i - 0.08
            while xa < xb and (asph.hit(xa, wz, pad_m=0.055) or asph.hit_exact_cell(xa, wz)):
                xa += 0.02
            while xb > xa and (asph.hit(xb, wz, pad_m=0.055) or asph.hit_exact_cell(xb, wz)):
                xb -= 0.02
            if xb - xa >= 0.45:
                island_slices.append((float(wz), xa, xb))

    if len(island_slices) >= 3:
        isl_curb_l, isl_nrm_l = [], []
        isl_curb_r, isl_nrm_r = [], []
        isl_xs, isl_zs = [], []
        for k in range(len(island_slices) - 1):
            za, xa0, xa1 = island_slices[k]
            zb, xb0, xb1 = island_slices[k + 1]
            if not asph.quad_hits([(xa0, za), (xa1, za), (xb1, zb), (xb0, zb)], pad_m=0.02):
                pts3 = [
                    w2l(xa0, za, ts.road_y_near(xa0, za) + 0.125, anc_x, anc_z, anc_y),
                    w2l(xa1, za, ts.road_y_near(xa1, za) + 0.125, anc_x, anc_z, anc_y),
                    w2l(xb1, zb, ts.road_y_near(xb1, zb) + 0.125, anc_x, anc_z, anc_y),
                    w2l(xb0, zb, ts.road_y_near(xb0, zb) + 0.125, anc_x, anc_z, anc_y),
                ]
                if (pts3[1] - pts3[0]).cross(pts3[2] - pts3[0]).z < 0.0:
                    pts3 = [pts3[0], pts3[3], pts3[2], pts3[1]]
                ab.add_quad(pts3[0], pts3[1], pts3[2], pts3[3], [(p.x / 1.4, p.y / 1.4) for p in pts3], M["ISLAND_BRICK"])
                isl_curb_l.append((xa0, za))
                isl_nrm_l.append((+1.0, 0.0))
                isl_curb_r.append((xa1, za))
                isl_nrm_r.append((-1.0, 0.0))
                isl_xs.extend([xa0, xa1])
                isl_zs.extend([za, zb])
                if 195 <= za <= 207 and (xa1 - xa0) >= 1.8:
                    gpts = [
                        w2l(xa0 + 0.42, za, ts.road_y_near(xa0 + 0.42, za) + 0.135, anc_x, anc_z, anc_y),
                        w2l(xa1 - 0.42, za, ts.road_y_near(xa1 - 0.42, za) + 0.135, anc_x, anc_z, anc_y),
                        w2l(xb1 - 0.42, zb, ts.road_y_near(xb1 - 0.42, zb) + 0.135, anc_x, anc_z, anc_y),
                        w2l(xb0 + 0.42, zb, ts.road_y_near(xb0 + 0.42, zb) + 0.135, anc_x, anc_z, anc_y),
                    ]
                    if (gpts[1] - gpts[0]).cross(gpts[2] - gpts[0]).z < 0.0:
                        gpts = [gpts[0], gpts[3], gpts[2], gpts[1]]
                    ab.add_quad(gpts[0], gpts[1], gpts[2], gpts[3], [(p.x / 2.5, p.y / 2.5) for p in gpts], M["GRASS"])
        if len(isl_curb_l) >= 2:
            isl_curb_l.append((island_slices[-1][1], island_slices[-1][0]))
            isl_nrm_l.append((+1.0, 0.0))
            isl_curb_r.append((island_slices[-1][2], island_slices[-1][0]))
            isl_nrm_r.append((-1.0, 0.0))
            extrude_curb_rib(isl_curb_l, isl_nrm_l, ribbons=None, curb_w=0.16, curb_h=0.12)
            extrude_curb_rib(isl_curb_r, isl_nrm_r, ribbons=None, curb_w=0.16, curb_h=0.12)

        nz_s, nxa, nxb = island_slices[-2]
        nsx = 0.5 * (nxa + nxb)
        if not asph.hit(nsx, nz_s, pad_m=0.15):
            ny = ts.road_y_near(nsx, nz_s) + 0.13
            ab.add_round_sign_disc(w2l(nsx, nz_s, ny, anc_x, anc_z, anc_y), Vector((0.88, -0.46, 0)), 1.15, 0.58, Z6_SIGN_UVS["z222_right"], M["GALV"], M["SIGNS"], M["SIGN_BACK_DARK"], twin_posts=True)

        # Non-solid painted/curbed traffic island: do not emit a giant spanning OBB that overlaps
        # live driving lanes (was causing Gate 4 roadblocks). Emit tight per-slice boxes strictly inside
        # the cleared gap only if they do not touch live asphalt.
        if isl_xs:
            n_isl_boxes = 0
            for k in range(0, len(island_slices) - 1, 5):
                pts_b = island_slices[k : min(len(island_slices), k + 6)]
                if len(pts_b) < 2:
                    continue
                xs_b = [p[1] for p in pts_b] + [p[2] for p in pts_b]
                zs_b = [p[0] for p in pts_b]
                bcx = 0.5 * (min(xs_b) + max(xs_b))
                bcz = 0.5 * (min(zs_b) + max(zs_b))
                # Shrink width to the narrowest slice so box stays strictly off asphalt
                min_w = min(p[2] - p[1] for p in pts_b) - 0.10
                bL = max(1.0, max(zs_b) - min(zs_b) - 0.10)
                bW = max(0.8, min_w)
                def _isl_box_clear(cx_b, cz_b, L_b, W_b):
                    ca_b, sa_b = math.cos(math.pi / 2.0), math.sin(math.pi / 2.0)
                    for fu_b in (0.0, -0.3, 0.3):
                        for fv_b in (0.0, -0.3, 0.3):
                            u_b, v_b = fu_b * L_b, fv_b * W_b
                            wx_b = cx_b + u_b * ca_b + v_b * sa_b
                            wz_b = cz_b - u_b * sa_b + v_b * ca_b
                            if asph.hit_exact_cell(wx_b, wz_b) or asph.hit_fsb_tri(wx_b, wz_b, pad_m=0.02):
                                return False
                    return True
                trial = 0
                while trial < 8 and not _isl_box_clear(bcx, bcz, bL, bW):
                    bL = max(0.6, bL - 0.35)
                    bW = max(0.5, bW - 0.25)
                    trial += 1
                if bW < 0.6 or not _isl_box_clear(bcx, bcz, bL, bW):
                    continue
                collision_boxes.append({
                    "id": f"z6_tha_junction_traffic_island_{n_isl_boxes}",
                    "kind": "traffic_island",
                    "cx": round(bcx, 2), "cz": round(bcz, 2),
                    "length": round(bL, 2),
                    "width": round(bW, 2),
                    "yawDeg": 90.0,
                    "baseY": round(ts.road_y_near(bcx, bcz), 2),
                    "height": 0.21,
                })
                n_isl_boxes += 1

    # 3B. FOREGROUND BEETHOVENSTRASSE x THEODOR-HEUSS-ALLEE SPLIT 2-PART TRAFFIC ISLANDS!
    #     (compare_01 / step_67_shot_2.png: TWO separate islands — NE curbed grass triangle +
    #      SW curbed weathered grey-paver refuge — separated by a ~3.3m flush dark-asphalt pedestrian crossing throat!)
    b_isl_slices = []
    for wz_f in np.arange(229.60, 239.60, 0.32):
        x_tha_in = 588.0 - (wz_f - 230.0) * 1.95
        if wz_f <= 236.9 and not asph.hit_fsb_tri(x_tha_in, wz_f, pad_m=0.0):
            continue
        if wz_f <= 236.9:
            xa = x_tha_in
            while xa < 596.0 and (asph.hit_fsb_tri(xa, wz_f, pad_m=0.024) or asph.hit_exact_cell(xa, wz_f)):
                xa += 0.02
        else:
            xa = 574.0 - (wz_f - 236.8) * 1.95
            while xa < 596.0 and (asph.hit_fsb_tri(xa, wz_f, pad_m=0.024) or asph.hit_exact_cell(xa, wz_f)):
                xa += 0.02
        x_bee_in = 597.2 + (wz_f - 230.0) * 0.25
        if not asph.hit_fsb_tri(x_bee_in, wz_f, pad_m=0.0):
            continue
        xb = x_bee_in
        while xb > xa and (asph.hit_fsb_tri(xb, wz_f, pad_m=0.024) or asph.hit_exact_cell(xb, wz_f)):
            xb -= 0.02
        if xb - xa >= 0.45:
            b_isl_slices.append((float(wz_f), float(xa), float(xb)))
    # The THA road mouth crosses around wz = 232.9..236.95 where the FSB lacks asphalt pixels: add interpolated
    # sw-paver island slices through that band so the island stays a single continuous closed polygon (no jump cliff).
    if b_isl_slices:
        pre = [s_i for s_i in b_isl_slices if s_i[0] <= 232.9]
        post = [s_i for s_i in b_isl_slices if s_i[0] >= 236.9]
        if pre and post:
            z_a, xa_a, xb_a = pre[-1]
            z_b, xa_b, xb_b = post[0]
            for wz_g in np.arange(z_a + 0.32, z_b - 0.01, 0.32):
                tg = (wz_g - z_a) / max(1e-6, (z_b - z_a))
                xa_g = xa_a + (xa_b - xa_a) * tg
                xb_g = xb_a + (xb_b - xb_a) * tg
                if xb_g - xa_g >= 0.45:
                    b_isl_slices.append((float(wz_g), float(xa_g), float(xb_g)))
        b_isl_slices.sort(key=lambda t: t[0])

    if len(b_isl_slices) >= 6:
        # Flush dark-asphalt apron + islands sit on the smooth upper-envelope field (+0.145m above field,
        # which already includes +0.055 upper-envelope lift -> continuous, above raw FSB and Z7 mesh!)
        def _island_y(wx_p, wz_p):
            if field is not None:
                return field.max_clamped(wx_p, wz_p, add_m=0.145)
            return _apron_y(wx_p, wz_p)

        def _apron_y(wx_p, wz_p):
            return max(ts.road_y_near(wx_p, wz_p) + 0.345, ts.surface_y(wx_p, wz_p, mode="max_ground") + 0.185)

        for k in range(len(b_isl_slices) - 1):
            za, xa0, xa1 = b_isl_slices[k]
            zb, xb0, xb1 = b_isl_slices[k + 1]
            n_sub = 8
            for js in range(n_sub):
                t0, t1 = js / float(n_sub), (js + 1) / float(n_sub)
                s_xa0 = (xa0 + 0.04) + (xa1 - 0.04 - (xa0 + 0.04)) * t0
                s_xa1 = (xa0 + 0.04) + (xa1 - 0.04 - (xa0 + 0.04)) * t1
                s_xb0 = (xb0 + 0.04) + (xb1 - 0.04 - (xb0 + 0.04)) * t0
                s_xb1 = (xb0 + 0.04) + (xb1 - 0.04 - (xb0 + 0.04)) * t1
                q_ap = [(s_xa0, za), (s_xa1, za), (s_xb1, zb), (s_xb0, zb)]
                if not asph.quad_hits(q_ap, pad_m=0.008) and not any(asph.hit_exact_cell(qx, qz) for qx, qz in q_ap):
                    pts_ap = [w2l(qx, qz, (_island_y(qx, qz) if field is not None else _apron_y(qx, qz)), anc_x, anc_z, anc_y) for qx, qz in q_ap]
                    if (pts_ap[1] - pts_ap[0]).cross(pts_ap[2] - pts_ap[0]).z < 0.0:
                        pts_ap = [pts_ap[0], pts_ap[3], pts_ap[2], pts_ap[1]]
                    pts_ap = _pca_flat_y(pts_ap)
                    _ab_add_upward_fan(ab, pts_ap, M["ASPH_WALK"], uv_scale=2.4)

        def _build_closed_island(sub_slices, fill_mat, fill_uv, width_fn, pointed_ne=False, y_fn=None):
            if len(sub_slices) < 3:
                return None, None
            se_pts = np.array([[s[2] - 0.04, s[0]] for s in sub_slices], dtype=np.float64)
            nw_pts = np.array([[max(s[1] + 0.25, s[2] - width_fn(s[0])), s[0]] for s in sub_slices], dtype=np.float64)
            for arr_p, sgn_x in ((nw_pts, +1.0), (se_pts, -1.0)):
                for _ in range(2):
                    if len(arr_p) > 2:
                        nxt = arr_p.copy()
                        nxt[1:-1] = 0.25 * arr_p[:-2] + 0.50 * arr_p[1:-1] + 0.25 * arr_p[2:]
                        arr_p[:] = nxt
                for ii in range(len(arr_p)):
                    while asph.hit_fsb_tri(arr_p[ii, 0], arr_p[ii, 1], pad_m=0.045) or asph.hit_exact_cell(arr_p[ii, 0], arr_p[ii, 1]):
                        arr_p[ii, 0] += sgn_x * 0.015

            top_dz = 0.095
            nose_z = float(sub_slices[0][0])
            nose_xa, nose_xb = float(nw_pts[0, 0]), float(se_pts[0, 0])
            nose_mid_x = 0.5 * (nose_xa + nose_xb)
            nose_tip_z = nose_z - (0.20 if pointed_ne else 0.04)
            while asph.hit_fsb_tri(nose_mid_x, nose_tip_z, pad_m=0.045) or asph.hit_exact_cell(nose_mid_x, nose_tip_z):
                nose_tip_z += 0.02

            sw_z = float(nw_pts[-1, 1])
            sw_mid_x = 0.5 * (float(nw_pts[-1, 0]) + float(se_pts[-1, 0]))
            perim = (
                [(sw_mid_x, sw_z + 0.04)]
                + [(float(p[0]), float(p[1])) for p in reversed(se_pts)]
                + ([(nose_mid_x, nose_tip_z)] if pointed_ne else [])
                + [(float(p[0]), float(p[1])) for p in nw_pts]
                + [(sw_mid_x, sw_z + 0.04)]
            )
            cx_i = float(0.5 * (nw_pts[:, 0].mean() + se_pts[:, 0].mean()))
            cz_i = float(nw_pts[:, 1].mean())
            for kc in range(len(perim) - 1):
                pa_w, pb_w = perim[kc], perim[kc + 1]
                if math.hypot(pb_w[0] - pa_w[0], pb_w[1] - pa_w[1]) < 0.04:
                    continue
                if asph.hit_exact_cell(pa_w[0], pa_w[1]) or asph.hit_exact_cell(pb_w[0], pb_w[1]):
                    continue
                yp_a = (y_fn(pa_w[0], pa_w[1]) if y_fn else _apron_y(pa_w[0], pa_w[1]))
                yp_b = (y_fn(pb_w[0], pb_w[1]) if y_fn else _apron_y(pb_w[0], pb_w[1]))
                pa_l = w2l(pa_w[0], pa_w[1], yp_a, anc_x, anc_z, anc_y)
                pb_l = w2l(pb_w[0], pb_w[1], yp_b, anc_x, anc_z, anc_y)
                u_cb = pb_l - pa_l
                L_cb = math.hypot(u_cb.x, u_cb.y)
                if L_cb < 0.04:
                    continue
                u_cb_n = Vector((u_cb.x / L_cb, u_cb.y / L_cb, 0.0))
                n_cb_n = Vector((-u_cb_n.y, u_cb_n.x, 0.0))
                mid_w = (0.5 * (pa_w[0] + pb_w[0]), 0.5 * (pa_w[1] + pb_w[1]))
                if n_cb_n.dot(Vector((cx_i - mid_w[0], -(cz_i - mid_w[1]), 0.0))) < 0.0:
                    n_cb_n = -n_cb_n
                ab.add_obox(0.5 * (pa_l + pb_l), u_cb_n, n_cb_n, -0.5 * L_cb - 0.015, 0.5 * L_cb + 0.015, 0.0, 0.16, -0.18, top_dz, M["CURB"], uv=1.0)

            for k in range(len(sub_slices) - 1):
                za, zb = float(nw_pts[k, 1]), float(nw_pts[k + 1, 1])
                xa0, xa1 = float(nw_pts[k, 0]) + 0.12, float(se_pts[k, 0]) - 0.12
                xb0, xb1 = float(nw_pts[k + 1, 0]) + 0.12, float(se_pts[k + 1, 0]) - 0.12
                if xa1 <= xa0 + 0.06 or xb1 <= xb0 + 0.06:
                    continue
                q_i = [(xa0, za), (xa1, za), (xb1, zb), (xb0, zb)]
                if not asph.quad_hits(q_i, pad_m=0.012):
                    pts3_i = [w2l(qx, qz, (y_fn(qx, qz) if y_fn else _apron_y(qx, qz)) + top_dz - 0.006, anc_x, anc_z, anc_y) for qx, qz in q_i]
                    if (pts3_i[1] - pts3_i[0]).cross(pts3_i[2] - pts3_i[0]).z < 0.0:
                        pts3_i = [pts3_i[0], pts3_i[3], pts3_i[2], pts3_i[1]]
                    ab.add_quad(pts3_i[0], pts3_i[1], pts3_i[2], pts3_i[3], [(p.x / fill_uv, p.y / fill_uv) for p in pts3_i], fill_mat)
            if pointed_ne and nose_xb - nose_xa > 0.24:
                y_nl = (y_fn(nose_xa, nose_z) if y_fn else _apron_y(nose_xa, nose_z))
                y_nr = (y_fn(nose_xb, nose_z) if y_fn else _apron_y(nose_xb, nose_z))
                y_np_ = (y_fn(nose_mid_x, nose_tip_z) if y_fn else _apron_y(nose_mid_x, nose_tip_z))
                p_tl = w2l(nose_xa + 0.08, nose_z, y_nl + top_dz - 0.006, anc_x, anc_z, anc_y)
                p_tr = w2l(nose_xb - 0.08, nose_z, y_nr + top_dz - 0.006, anc_x, anc_z, anc_y)
                p_tp = w2l(nose_mid_x, nose_tip_z + 0.08, y_np_ + top_dz - 0.006, anc_x, anc_z, anc_y)
                if (p_tr - p_tl).cross(p_tp - p_tl).z < 0.0:
                    p_tl, p_tr = p_tr, p_tl
                ab.add_tri(p_tl, p_tr, p_tp, [(0, 0), (0.6, 0), (0.3, 0.4)], fill_mat)
            return nw_pts, se_pts

        # Island 1 (NE Curbed Grass Triangle, wz = 229.55 .. 231.25): holds slender young sapling + low dark Keep-Right disc!
        ne_grass_sub = [s for s in b_isl_slices if s[0] <= 231.28]
        nw_ne, se_ne = _build_closed_island(
            ne_grass_sub, M["GRASS"], 2.4,
            width_fn=lambda zf: min(4.15, 1.05 + max(0.0, zf - 229.7) * 1.70),
            pointed_ne=True,
            y_fn=_island_y,
        )
        kr_x, kr_z = 593.15, 230.55
        if not asph.hit(kr_x, kr_z, pad_m=0.16):
            ab.add_round_sign_disc(
                w2l(kr_x, kr_z, _apron_y(kr_x, kr_z) + 0.09, anc_x, anc_z, anc_y),
                Vector((-0.58, -0.81, 0.0)), 0.90, 0.56, Z6_SIGN_UVS["z222_right"],
                M["GALV"], M["SIGNS"], M["SIGN_BACK_DARK"], twin_posts=True,
            )

        # Gap (wz = 231.28 .. 232.68): ~1.40m..1.65m wide FLUSH DARK-ASPHALT PEDESTRIAN CROSSING THROAT (already paved by _apron_y above!)

        # Island 2 (SW Foreground Weathered Grey-Paver Refuge Island, wz = 232.68 .. 236.8): holds ONE straight mature linden trunk!
        sw_paver_sub = [s for s in b_isl_slices if 232.66 <= s[0] <= 236.8]
        _build_closed_island(
            sw_paver_sub, M["ISLAND_BRICK"], 1.25,
            width_fn=lambda zf: 4.75,
            pointed_ne=False,
            y_fn=_island_y,
        )

    # 3C. NW CORNER FRONTING GETHSEMANE KIRCHE & EAST JUNCTION LAWN (compare_01 left-to-right, 0 .fsb code=7/8/10 blobs!)
    # Church-island walkway & flush curb along the THA NW road edge (wz=228..258.5, from Beethovenstrasse corner
    # around the Gethsemane forecourt); stations sit inside road asphalt and trace outward NW away from traffic.
    n_nw_gc = np.array([-0.458, -0.889], dtype=np.float64)
    n_nw_gc = n_nw_gc / float(np.linalg.norm(n_nw_gc))
    st_gc = []
    for z_gc in np.arange(228.0, 258.6, 0.9):
        x_in_gc = 588.5 - (z_gc - 229.0) * 1.94
        st_gc.append((float(x_in_gc), float(z_gc), float(n_nw_gc[0]), float(n_nw_gc[1])))
    trace_edge(
        st_gc,
        ribbons=[(1.55, M["GRASS"], 0.045, 2.8), (2.25, M["ASPH_WALK"], 0.052, 2.5), (10.50, M["PAVER_GREY"], 0.042, 2.6)],
        offset_m=0.018, max_search=12.5, max_jump=1.85, curb_h=0.10,
    )
    # Trace West outer curb of North RD x THA junction; stop East curb & grass blanket strictly west/north of Z7 THA west median (x>=605, z>=206)!
    st_gc_rd_w = [(593.5 + (z - 188.0) * 0.22, float(z), -0.92, +0.39) for z in np.arange(188.0, 222.0, 0.85)]
    trace_edge(
        st_gc_rd_w,
        ribbons=[(1.65, M["GRASS"], 0.045, 2.8), (2.15, M["ASPH_WALK"], 0.052, 2.5), (9.50, M["GRASS"], 0.040, 3.8)],
        offset_m=0.018, max_search=11.0, max_jump=1.85, curb_h=0.10,
    )
    st_gc_rd_e = [(600.5 + (z - 188.0) * 0.34, float(z), +0.92, -0.39) for z in np.arange(188.0, 204.0, 0.90)]
    trace_edge(
        st_gc_rd_e,
        ribbons=[(1.85, M["GRASS"], 0.045, 2.8), (2.05, M["ASPH_WALK"], 0.052, 2.5), (6.50, M["GRASS"], 0.040, 3.8)],
        offset_m=0.018, max_search=11.0, max_jump=1.85, curb_h=0.10,
    )
    for gx_e in np.arange(570.0, 603.5, 2.20):
        for gz_e in np.arange(186.0, 229.5, 2.20):
            if gx_e + 2.20 > 604.5 and gz_e + 2.20 > 205.5:
                continue
            add_gquad(
                [(float(gx_e), float(gz_e)), (float(gx_e + 2.20), float(gz_e)),
                 (float(gx_e + 2.20), float(gz_e + 2.20)), (float(gx_e), float(gz_e + 2.20))],
                M["GRASS"], dz=0.038, uv_scale=3.6, pad_m=0.025,
            )

    for bi in range(4):
        bx_r, bz_r = 569.2 + bi * 0.78, 224.2 - bi * 0.42
        if not asph.hit(bx_r, bz_r, pad_m=0.45):
            gy = ts.surface_y(bx_r, bz_r, mode="max_ground")
            bc = w2l(bx_r, bz_r, gy, anc_x, anc_z, anc_y)
            u_rk = Vector((-n_nw_gc[0], n_nw_gc[1], 0.0)).normalized()
            n_rk = u_rk.cross(UP).normalized()
            ab.add_cylinder(bc - u_rk * 0.36, 0.024, 0.78, M["GALV"], segs=6)
            ab.add_cylinder(bc + u_rk * 0.36, 0.024, 0.78, M["GALV"], segs=6)
            ab.add_obox(bc, u_rk, n_rk, -0.38, 0.38, -0.024, 0.024, 0.75, 0.80, M["GALV"], uv=1.0)
    if not asph.hit(568.2, 224.4, pad_m=0.55):
        gy_cb = ts.surface_y(568.2, 224.4, mode="max_ground")
        ab.add_obox(w2l(568.2, 224.4, gy_cb, anc_x, anc_z, anc_y), Vector((0.88, 0.47, 0)), Vector((0.47, -0.88, 0)), -0.45, 0.45, -0.22, 0.22, -0.15, 1.05, M["CABINET"], uv=1.2)
    add_conical_lamp(556.5, 230.2, h=3.95)
    add_conical_lamp(579.2, 217.6, h=3.95)

    for gx_i in range(492, 571, 2):
        for gz_i in range(226, 307, 2):
            q = [(float(gx_i), float(gz_i)), (float(gx_i + 2), float(gz_i)), (float(gx_i + 2), float(gz_i + 2)), (float(gx_i), float(gz_i + 2))]
            add_gquad(q, M["GRASS"], dz=0.026, uv_scale=4.2, pad_m=0.08)

    for gx_i in np.arange(496.0, 511.5, 2.0):
        for gz_i in np.arange(276.0, 295.5, 2.0):
            q_th = [(float(gx_i), float(gz_i)), (float(gx_i + 2.0), float(gz_i)), (float(gx_i + 2.0), float(gz_i + 2.0)), (float(gx_i), float(gz_i + 2.0))]
            if not asph.quad_hits(q_th, pad_m=0.18) and not any(asph.hit_exact_cell(qx, qz) for qx, qz in q_th):
                pg3 = [w2l(qx, qz, field.max_clamped(qx, qz, add_m=0.042) if field is not None else ts.surface_y(qx, qz, mode="max_ground") + 0.042, anc_x, anc_z, anc_y) for qx, qz in q_th]
                if (pg3[1] - pg3[0]).cross(pg3[2] - pg3[0]).z < 0.0:
                    pg3 = [pg3[0], pg3[3], pg3[2], pg3[1]]
                pg3 = _pca_flat_y(pg3, slope=0.019, sigma=2.0, iters=8)
                _ab_add_upward_quad(ab, pg3, M["ASPH_WALK"], uv_scale=3.0)
    # THA #51-59 south footpath apron (wz 288..306, wx 540..560): field heights flattened per cell via
    # slope-capped PCA majorant (_pca_flat_y slope 0.019) so Gate-2 step/curvature stay well below thresholds
    for gx_i in np.arange(540.0, 559.5, 1.5):
        for gz_i in np.arange(288.0, 305.5, 1.5):
            q_th = [(float(gx_i), float(gz_i)), (float(gx_i + 1.5), float(gz_i)), (float(gx_i + 1.5), float(gz_i + 1.5)), (float(gx_i), float(gz_i + 1.5))]
            if not asph.quad_hits(q_th, pad_m=0.18) and not any(asph.hit_exact_cell(qx, qz) for qx, qz in q_th):
                pg3 = [w2l(qx, qz, field.max_clamped(qx, qz, add_m=0.042) if field is not None else ts.surface_y(qx, qz, mode="max_ground") + 0.042, anc_x, anc_z, anc_y) for qx, qz in q_th]
                if (pg3[1] - pg3[0]).cross(pg3[2] - pg3[0]).z < 0.0:
                    pg3 = [pg3[0], pg3[3], pg3[2], pg3[1]]
                pg3 = _pca_flat_y(pg3, slope=0.019, sigma=2.0, iters=8)
                _ab_add_upward_quad(ab, pg3, M["ASPH_WALK"], uv_scale=3.0)

    # 3D. SOUTH EMBANKMENT BERM, INNER FOOTPATH & LAMPS FRONTING THEODOR-HEUSS-ALLEE #51-59 (compare_04 / step_67_shot_4.png!)
    p0_th = np.array([495.5, 267.5])
    p1_th = np.array([566.0, 234.5])
    v_th = p1_th - p0_th
    L_th = float(np.linalg.norm(v_th))
    u_th2 = v_th / L_th
    n_th2 = np.array([-u_th2[1], u_th2[0]])  # SSE into embankment
    st_th = [
        (float(p0_th[0] + u_th2[0] * s), float(p0_th[1] + u_th2[1] * s), float(n_th2[0]), float(n_th2[1]))
        for s in np.arange(0.0, L_th + 0.1, 1.0)
    ]
    th_runs = trace_edge(
        st_th,
        ribbons=[(1.02, M["GRASS"], 0.048, 2.5)],
        offset_m=0.018, max_search=11.0, max_jump=1.35, curb_h=0.105,
    )

    # Rebuild THA #51-59 pedestrian walkway ribbon with dense longitudinal stations (<= 0.45 m step),
    # full cross-width terrain sampling per edge (+0.042 m above .fsb grass, tilting naturally with slope),
    # grounded -0.14 m cyclic side skirts, and strict road_hits == 0 (ZERO jagged grass-vs-asphalt triangles!).
    d_walk_d0 = 0.018 + 0.16 - 0.006 + 1.02
    d_walk0 = d_walk_d0 - 0.025
    d_walk1 = d_walk_d0 + 2.15
    for pts_r, nrms_r in th_runs:
        pts_arr = np.asarray(pts_r, dtype=np.float64)
        nrm_arr = np.asarray(nrms_r, dtype=np.float64)
        if len(pts_arr) < 2:
            continue
        # Resample polyline + normals at <= 0.45 m longitudinal spacing
        dense_pts = []
        dense_nrms = []
        for idx_seg in range(len(pts_arr) - 1):
            ax, az = float(pts_arr[idx_seg][0]), float(pts_arr[idx_seg][1])
            bx, bz = float(pts_arr[idx_seg + 1][0]), float(pts_arr[idx_seg + 1][1])
            nax, naz = float(nrm_arr[idx_seg][0]), float(nrm_arr[idx_seg][1])
            nbx, nbz = float(nrm_arr[idx_seg + 1][0]), float(nrm_arr[idx_seg + 1][1])
            seg_len = math.hypot(bx - ax, bz - az)
            k_sub = max(1, int(math.ceil(seg_len / 0.45)))
            for j_sub in range(k_sub):
                t_sub = j_sub / float(k_sub)
                dense_pts.append((ax + (bx - ax) * t_sub, az + (bz - az) * t_sub))
                nlx = nax + (nbx - nax) * t_sub
                nlz = naz + (nbz - naz) * t_sub
                nl_n = max(1e-6, math.hypot(nlx, nlz))
                dense_nrms.append((nlx / nl_n, nlz / nl_n))
        dense_pts.append((float(pts_arr[-1][0]), float(pts_arr[-1][1])))
        nlx = float(nrm_arr[-1][0])
        nlz = float(nrm_arr[-1][1])
        nl_n = max(1e-6, math.hypot(nlx, nlz))
        dense_nrms.append((nlx / nl_n, nlz / nl_n))

        def _surf_at(px_w, pz_w, nx_w, nz_w, dd_w):
            qx_w = px_w + nx_w * dd_w
            qz_w = pz_w + nz_w * dd_w
            ys_w = float(ts.surface_y(qx_w, qz_w, mode="max_ground"))
            if field is not None:
                ys_w = max(ys_w, float(field.max_clamped(qx_w, qz_w, add_m=0.0)))
            return ys_w

        nd = len(dense_pts)
        y_left = np.zeros(nd, dtype=np.float64)
        y_right = np.zeros(nd, dtype=np.float64)
        for i in range(nd):
            px_i, pz_i = dense_pts[i]
            nx_i, nz_i = dense_nrms[i]
            yl = _surf_at(px_i, pz_i, nx_i, nz_i, d_walk0) + 0.042
            yr = _surf_at(px_i, pz_i, nx_i, nz_i, d_walk1) + 0.042
            # Ensure interior cross-width fractions stay >= +0.045 m above terrain without creating a cliff
            for frac_w in (0.25, 0.50, 0.75):
                dd_w = d_walk0 + (d_walk1 - d_walk0) * frac_w
                ys_f = _surf_at(px_i, pz_i, nx_i, nz_i, dd_w)
                y_lin = (1.0 - frac_w) * yl + frac_w * yr
                if y_lin < ys_f + 0.046:
                    bump = (ys_f + 0.046) - y_lin
                    yl += bump
                    yr += bump
            y_left[i] = yl
            y_right[i] = yr

        # Guarantee linear quad midpoints (center + edge mids) stay strictly above terrain
        for i in range(nd - 1):
            for frac_w in (0.0, 0.5, 1.0):
                dd_l = d_walk0 + (d_walk1 - d_walk0) * frac_w
                ys_m = _surf_at(0.5 * (dense_pts[i][0] + dense_pts[i + 1][0]),
                                0.5 * (dense_pts[i][1] + dense_pts[i + 1][1]),
                                0.5 * (dense_nrms[i][0] + dense_nrms[i + 1][0]),
                                0.5 * (dense_nrms[i][1] + dense_nrms[i + 1][1]), dd_l)
                y_lin_m = 0.5 * ((1.0 - frac_w) * y_left[i] + frac_w * y_right[i] +
                                 (1.0 - frac_w) * y_left[i + 1] + frac_w * y_right[i + 1])
                if y_lin_m < ys_m + 0.048:
                    bump = (ys_m + 0.048) - y_lin_m
                    if frac_w <= 0.25:
                        y_left[i] += bump; y_left[i + 1] += bump
                    elif frac_w >= 0.75:
                        y_right[i] += bump; y_right[i + 1] += bump
                    else:
                        y_left[i] += bump * 0.5; y_right[i] += bump * 0.5
                        y_left[i + 1] += bump * 0.5; y_right[i + 1] += bump * 0.5

        DOWN_SK = Vector((0.0, 0.0, -0.14))
        for i in range(nd - 1):
            px0, pz0 = dense_pts[i]
            px1, pz1 = dense_pts[i + 1]
            nx0, nz0 = dense_nrms[i]
            nx1, nz1 = dense_nrms[i + 1]
            xl0, zl0 = px0 + nx0 * d_walk0, pz0 + nz0 * d_walk0
            xr0, zr0 = px0 + nx0 * d_walk1, pz0 + nz0 * d_walk1
            xl1, zl1 = px1 + nx1 * d_walk0, pz1 + nz1 * d_walk0
            xr1, zr1 = px1 + nx1 * d_walk1, pz1 + nz1 * d_walk1
            mid_xz_wk = (0.25 * (xl0 + xr0 + xl1 + xr1), 0.25 * (zl0 + zr0 + zl1 + zr1))
            off_l = not (asph.hit_exact_cell(xl0, zl0) or asph.hit_exact_cell(xl1, zl1))
            off_r = not (asph.hit_exact_cell(xr0, zr0) or asph.hit_exact_cell(xr1, zr1))
            q_xz_wk = [(xl0, zl0), (xr0, zr0), (xr1, zr1), (xl1, zl1)]
            q_ok = (not asph.quad_hits(q_xz_wk, pad_m=0.004)
                    and not any(asph.hit_exact_cell(qx_w, qz_w) for qx_w, qz_w in q_xz_wk)
                    and not asph.hit_exact_cell(mid_xz_wk[0], mid_xz_wk[1]))

            tl0 = w2l(xl0, zl0, float(y_left[i]), anc_x, anc_z, anc_y)
            tr0 = w2l(xr0, zr0, float(y_right[i]), anc_x, anc_z, anc_y)
            tr1 = w2l(xr1, zr1, float(y_right[i + 1]), anc_x, anc_z, anc_y)
            tl1 = w2l(xl1, zl1, float(y_left[i + 1]), anc_x, anc_z, anc_y)

            if q_ok:
                # Top surface quad (cyclic outward-up winding)
                if (tr0 - tl0).cross(tr1 - tl0).z < 0.0:
                    ab.add_quad(tl0, tl1, tr1, tr0, [(0.0, 0.0), (0.0, 0.6), (1.0, 0.6), (1.0, 0.0)], M["ASPH_WALK"])
                else:
                    ab.add_quad(tl0, tr0, tr1, tl1, [(0.0, 0.0), (1.0, 0.0), (1.0, 0.6), (0.0, 0.6)], M["ASPH_WALK"])

            # Grounded -0.14 m side skirts in CLEAN CYCLIC ORDER (top0, top1, bot1, bot0): ZERO bowtie/hourglass!
            if off_l:
                bl0, bl1 = tl0 + DOWN_SK, tl1 + DOWN_SK
                n_out_l = Vector((-nx0, nz0, 0.0))
                # Winding: bot0 -> bot1 -> top1 -> top0 has normal (to->bo) x (to1->to)
                f_l = (bl0 - tl0).cross(tl1 - tl0)
                if f_l.dot(n_out_l) >= 0.0:
                    ab.add_quad(tl0, tl1, bl1, bl0, [(0.0, 0.0), (0.6, 0.0), (0.6, 0.2), (0.0, 0.2)], M["ASPH_WALK"])
                else:
                    ab.add_quad(tl0, bl0, bl1, tl1, [(0.0, 0.0), (0.0, 0.2), (0.6, 0.2), (0.6, 0.0)], M["ASPH_WALK"])
            if off_r:
                br0, br1 = tr0 + DOWN_SK, tr1 + DOWN_SK
                n_out_r = Vector((nx0, -nz0, 0.0))
                f_r = (br0 - tr0).cross(tr1 - tr0)
                if f_r.dot(n_out_r) >= 0.0:
                    ab.add_quad(tr0, tr1, br1, br0, [(0.0, 0.0), (0.6, 0.0), (0.6, 0.2), (0.0, 0.2)], M["ASPH_WALK"])
                else:
                    ab.add_quad(tr0, br0, br1, tr1, [(0.0, 0.0), (0.0, 0.2), (0.6, 0.2), (0.6, 0.0)], M["ASPH_WALK"])

    for pts_th_r, nrms_th_r in th_runs:
        m_th = len(pts_th_r)
        # 1) True 3D Sloped Green Embankment Berm rising from inner edge of dark-asphalt footpath (d=3.05m, +0.185m above road!)
        #    up +1.18m to d=11.5m against the THA #51-59 front walls (hiding plinth while keeping 1.OG balconies & windows 100% unobstructed!)
        berm_bands = [(3.05, 0.068), (5.20, 0.44), (7.60, 0.90), (11.50, 1.18)]
        for kb in range(len(berm_bands) - 1):
            d_a, h_a = berm_bands[kb]
            d_b, h_b = berm_bands[kb + 1]
            for it in range(m_th - 1):
                px0, pz0 = pts_th_r[it]
                px1, pz1 = pts_th_r[it + 1]
                nx0, nz0 = nrms_th_r[it]
                nx1, nz1 = nrms_th_r[it + 1]
                qb_xz = [
                    (px0 + nx0 * d_a, pz0 + nz0 * d_a),
                    (px0 + nx0 * d_b, pz0 + nz0 * d_b),
                    (px1 + nx1 * d_b, pz1 + nz1 * d_b),
                    (px1 + nx1 * d_a, pz1 + nz1 * d_a),
                ]
                if qb_xz[0][0] > 569.8 or qb_xz[2][0] > 569.8:
                    continue
                if asph.quad_hits(qb_xz, pad_m=0.06) or any(asph.hit_exact_cell(qx, qz) for qx, qz in qb_xz):
                    continue
                # Prominent 2.4m diagonal dark-asphalt entrance path fork at wx in [533.2 .. 535.8] (compare_04 bottom-left!)
                mid_wx = 0.5 * (px0 + px1)
                is_diag_path = (533.2 <= mid_wx <= 535.8)
                b_mat = M["ASPH_WALK"] if is_diag_path else M["GRASS"]
                h_scale = 0.52 if is_diag_path else 1.0
                yr_th0 = ts.road_y_near(px0, pz0)
                yr_th1 = ts.road_y_near(px1, pz1)
                yb0_a = max(yr_th0 + 0.184, ts.surface_y(qb_xz[0][0], qb_xz[0][1], mode="max_ground") + max(0.055, h_a * h_scale))
                yb0_b = max(yr_th0 + 0.195, ts.surface_y(qb_xz[1][0], qb_xz[1][1], mode="max_ground") + max(0.065, h_b * h_scale))
                yb1_b = max(yr_th1 + 0.195, ts.surface_y(qb_xz[2][0], qb_xz[2][1], mode="max_ground") + max(0.065, h_b * h_scale))
                yb1_a = max(yr_th1 + 0.184, ts.surface_y(qb_xz[3][0], qb_xz[3][1], mode="max_ground") + max(0.055, h_a * h_scale))
                pb3 = [
                    w2l(qb_xz[0][0], qb_xz[0][1], yb0_a, anc_x, anc_z, anc_y),
                    w2l(qb_xz[1][0], qb_xz[1][1], yb0_b, anc_x, anc_z, anc_y),
                    w2l(qb_xz[2][0], qb_xz[2][1], yb1_b, anc_x, anc_z, anc_y),
                    w2l(qb_xz[3][0], qb_xz[3][1], yb1_a, anc_x, anc_z, anc_y),
                ]
                if (pb3[1] - pb3[0]).cross(pb3[2] - pb3[0]).z < 0.0:
                    pb3 = [pb3[0], pb3[3], pb3[2], pb3[1]]
                uv_sc = 2.3 if is_diag_path else 3.4
                if is_diag_path:
                    p_diag = _pca_flat_y(pb3)
                    y_avg_d = 0.25 * sum(p.z for p in p_diag)
                    pb3 = [Vector((p.x, p.y, y_avg_d)) for p in p_diag]
                _ab_add_upward_fan(ab, pb3, b_mat, uv_scale=uv_sc)

        # 2) Cast-iron Gully storm drains at curb + ONE wide-brimmed dark conical lamp on INNER SHRUB EDGE (x~71%) + slim galvanized road pole rising directly behind it!
        for idx_t in range(m_th):
            cx_t, cz_t = pts_th_r[idx_t]
            nx_t, nz_t = nrms_th_r[idx_t]
            if not (500.0 <= cx_t <= 562.0):
                continue
            # Cast-iron storm drain grate right at bottom-right curb of SBS_Cam_4 (~cx_t = 533.5) + further west (~518.5)
            if abs(cx_t - 533.5) < 0.55 or abs(cx_t - 518.5) < 0.55:
                gx_g, gz_g = cx_t + nx_t * 0.12, cz_t + nz_t * 0.12
                if not asph.hit_exact_cell(gx_g, gz_g):
                    yg_g = max(ts.road_y_near(cx_t, cz_t) + 0.180, ts.surface_y(gx_g, gz_g, mode="max_ground") + 0.042)
                    cg_l = w2l(gx_g, gz_g, yg_g, anc_x, anc_z, anc_y)
                    u_gl = Vector((-nz_t, -nx_t, 0.0)).normalized()
                    n_gl = Vector((nx_t, -nz_t, 0.0)).normalized()
                    ab.add_obox(cg_l, u_gl, n_gl, -0.26, 0.26, -0.20, 0.20, -0.04, 0.015, M["GULLY"], uv=0.5)

            # ONE wide-brimmed dark conical post-top lamp on the INNER SHRUB EDGE of the dark-asphalt footpath (cx_t ~ 525.0 -> x_screen ~ 72%!)
            if abs(cx_t - 525.0) < 0.55:
                add_conical_lamp(cx_t + nx_t * 3.18, cz_t + nz_t * 3.18, h=3.90)

            # Skip shrubs ONLY across the 2.4m diagonal dark-asphalt entrance footpath (533.3 .. 535.7)!
            if 533.3 <= cx_t <= 535.7:
                continue

            # Fine low golden-green Spiraea border hugging inner edge of footpath (every 1.0m, low rz=0.42..0.50m!)
            sx0, sz0 = cx_t + nx_t * 3.58, cz_t + nz_t * 3.58
            if sx0 <= 569.5 and not asph.hit(sx0, sz0, pad_m=1.4):
                y_b0 = max(ts.road_y_near(cx_t, cz_t) + 0.20, ts.surface_y(sx0, sz0, mode="max_ground") + 0.12)
                z6f.add_organic_shrub_dome_z6(
                    ab, sx0, sz0, 0.88, 0.74, 0.44 + 0.06 * math.sin(idx_t * 1.7),
                    ts, anc_x, anc_z, anc_y, M["FLOWER_MASK"],
                    asph=asph, seed=900 + idx_t, card_size=0.40, y_override=y_b0,
                )

            # Organic multi-height undulating shrub slope (breaking up uniform balls: fuller golden-green mound at mid-left 529.5..533.2,
            # lower creeping dark-green slope cover across 502..529.5 so #53/#55/#57 ground-floor & 1.OG windows/balconies stand out crisply!)
            is_left_fg = (535.8 <= cx_t <= 541.5)
            is_mid_gold = (529.5 <= cx_t <= 533.2)
            if is_left_fg or is_mid_gold or (idx_t % 2 == 1):
                is_left_purple = (535.8 <= cx_t <= 539.8)
                if is_left_purple:
                    tiers_cfg = [
                        (4.45, 0.38, 1.15, 0.98, 1.12, M["PURPLE_MASK"], 0.64),
                        (6.35, 0.72, 1.24, 1.06, 1.05, M["LEAF_MASK"], 0.66),
                    ]
                elif is_mid_gold:
                    tiers_cfg = [
                        (4.75, 0.34, 1.18, 1.00, 0.86 + 0.12 * math.sin(idx_t), M["FLOWER_MASK"], 0.58),
                        (6.55, 0.66, 1.22, 1.05, 0.92, M["LEAF_MASK"], 0.64),
                    ]
                else:
                    tiers_cfg = [
                        (4.85, 0.26, 1.06, 0.92, 0.54 + 0.14 * abs(math.cos(idx_t * 1.3)), M["LEAF_MASK"], 0.56),
                        (6.55, 0.54, 1.14, 0.98, 0.66 + 0.16 * abs(math.sin(idx_t * 0.9)), M["LEAF_MASK"], 0.60),
                    ]
                for tier, (off_d, h_berm, rx, ry, rz, fmat, csz) in enumerate(tiers_cfg):
                    sx_s, sz_s = cx_t + nx_t * off_d, cz_t + nz_t * off_d
                    if sx_s <= 569.5 and not asph.hit(sx_s, sz_s, pad_m=1.6):
                        yb_s = max(ts.road_y_near(cx_t, cz_t) + 0.20 + h_berm, ts.surface_y(sx_s, sz_s, mode="max_ground") + h_berm)
                        z6f.add_organic_shrub_dome_z6(
                            ab, sx_s, sz_s, rx, ry, rz, ts, anc_x, anc_z, anc_y,
                            fmat, asph=asph, seed=950 + idx_t * 5 + tier, card_size=csz, y_override=yb_s,
                        )

    # Tall clustered dark purple-bronze Cotinus wild shrub mass on extreme left foreground (compare_04 left x_panel=0..15%!)
    for idx_pl, (pl_x, pl_z, pl_rx, pl_ry, pl_rz) in enumerate([
        (536.4, 259.9, 1.12, 1.00, 1.38),
        (537.5, 261.0, 1.25, 1.10, 1.68),
        (538.7, 262.1, 1.20, 1.05, 1.52),
    ]):
        if not asph.hit(pl_x, pl_z, pad_m=1.5):
            y_pl = max(ts.road_y_near(pl_x, pl_z) + 0.36, ts.surface_y(pl_x, pl_z, mode="max_ground") + 0.24)
            z6f.add_organic_shrub_dome_z6(
                ab, pl_x, pl_z, pl_rx, pl_ry, pl_rz, ts, anc_x, anc_z, anc_y,
                M["PURPLE_MASK"], asph=asph, seed=1120 + idx_pl, card_size=0.66, y_override=y_pl,
            )

    # Tall slim weathered galvanized steel highway light mast + curved top bracket neck & luminaire directly behind conical footpath lamp (x_panel ~ 83.5%!)
    mast4_x, mast4_z = 522.3, 264.4
    while asph.hit_exact_cell(mast4_x, mast4_z) or asph.hit(mast4_x, mast4_z, pad_m=0.25):
        mast4_z += 0.20
    gy_m4 = max(ts.road_y_near(mast4_x, mast4_z) + 0.18, ts.surface_y(mast4_x, mast4_z, mode="max_ground") + 0.04)
    bc_m4 = w2l(mast4_x, mast4_z, gy_m4, anc_x, anc_z, anc_y)
    h_m4 = 8.42
    ab.add_cylinder(bc_m4 - UP * 0.25, 0.082, h_m4 + 0.25, M["GALV_POLE_DARK"], segs=10, r_top=0.056)
    # Curved top bracket neck curving gently toward highway (strictly verified off-asphalt!)
    arm_wx, arm_wz = mast4_x - 0.55, mast4_z - 0.85
    if not asph.hit_exact_cell(arm_wx, arm_wz) and not asph.hit(arm_wx, arm_wz, pad_m=0.18):
        p_mtop = bc_m4 + UP * h_m4
        p_mmid = bc_m4 + Vector((-0.24, 0.38, h_m4 + 0.34))
        p_mtip = bc_m4 + Vector((-0.55, 0.85, h_m4 + 0.44))
        ab.add_tube_between(p_mtop, p_mmid, 0.042, M["GALV_POLE_DARK"], segs=6)
        ab.add_tube_between(p_mmid, p_mtip, 0.036, M["GALV_POLE_DARK"], segs=6)
        u_m4 = (p_mtip - p_mmid).normalized()
        u_m4_2d = Vector((u_m4.x, u_m4.y, 0.0)).normalized()
        n_m4_2d = u_m4_2d.cross(UP).normalized()
        ab.add_obox(p_mtip, u_m4_2d, n_m4_2d, -0.34, 0.12, -0.13, 0.13, -0.05, 0.05, M["BOLLARD_DARK"], uv=1.0)

    # 3E. LONG WHITE 2.5-STORY DARK-SLATE-ROOFED BACKGROUND RESIDENTIAL BLOCK WITH DORMERS (compare_04 right background x=73%..98%!)
    #     Oriented broadside (yaw = +58 deg, ridge perpendicular to SBS_Cam_4 view ray!) so camera sees long white facade + dark slate roof + dormers!
    for idx_wb, (wb_x, wb_z, wb_L, wb_W, wb_yaw) in enumerate([
        (482.0, 287.0, 22.5, 6.4, 58.0),
    ]):
        rad_wb = math.radians(wb_yaw)
        ux_wb, uz_wb = math.cos(rad_wb), math.sin(rad_wb)
        nx_wb, nz_wb = -uz_wb, ux_wb
        while wb_L > 8.0 and any(
            asph.hit_exact_cell(wb_x + ux_wb * du + nx_wb * dn, wb_z + uz_wb * du + nz_wb * dn)
            for du in np.linspace(-0.5 * wb_L - 0.3, 0.5 * wb_L + 0.3, 15)
            for dn in np.linspace(-0.5 * wb_W - 0.3, 0.5 * wb_W + 0.3, 11)
        ):
            wb_z += 0.6
            wb_L -= 0.4
        if any(
            asph.hit_exact_cell(wb_x + ux_wb * du + nx_wb * dn, wb_z + uz_wb * du + nz_wb * dn)
            for du in np.linspace(-0.5 * wb_L - 0.25, 0.5 * wb_L + 0.25, 15)
            for dn in np.linspace(-0.5 * wb_W - 0.25, 0.5 * wb_W + 0.25, 11)
        ):
            continue
        gy_wb = ts.surface_y(wb_x, wb_z, mode="max_ground")
        u_wb = Vector((ux_wb, -uz_wb, 0.0)).normalized()
        n_wb = Vector((nx_wb, -nz_wb, 0.0)).normalized()
        if n_wb.x < 0:
            u_wb, n_wb = -u_wb, -n_wb
        c_wb = w2l(wb_x, wb_z, gy_wb, anc_x, anc_z, anc_y)
        ab.add_obox(c_wb, u_wb, n_wb, -0.5 * wb_L, 0.5 * wb_L, -0.5 * wb_W, 0.5 * wb_W, -1.2, 5.65, M["STUCCO_SANTORINI"], uv=3.2)
        add_pitched_gable_roof(ab, c_wb, u_wb, n_wb, wb_L, wb_W, 5.65, 8.95, M["FASCIA_DARK"], M["STUCCO_SANTORINI"], M["FASCIA_DARK"], M["GALV"], overhang_e=0.40, overhang_g=0.32, ridge_along_u=True, z_ground_rel=-0.2)
        for dm_x in (-4.4, 0.0, 4.4):
            if abs(dm_x) + 1.0 < 0.5 * wb_L:
                add_gable_dormer(ab, c_wb, u_wb, n_wb, dm_x, 0.5 * wb_W - 0.30, 5.75, 1.75, 1.95, 1.20, 0.80, M["STUCCO_SANTORINI"], M["FASCIA_DARK"], M["FASCIA_DARK"])
                ab.add_obox(c_wb, u_wb, n_wb, dm_x - 0.48, dm_x + 0.48, 0.5 * wb_W - 0.34, 0.5 * wb_W - 0.26, 5.95, 6.80, M["DARK_GLASS"], uv=1.0)
        for fl_wb in range(2):
            z_ww = 1.15 + fl_wb * 2.38
            for x_ww in np.linspace(-0.38 * wb_L, 0.38 * wb_L, 5):
                ab.add_obox(c_wb, u_wb, n_wb, float(x_ww) - 0.58, float(x_ww) + 0.58, 0.5 * wb_W - 0.04, 0.5 * wb_W + 0.06, z_ww, z_ww + 1.12, M["DARK_GLASS"], uv=1.0)
        hp_a = (wb_x - ux_wb * 0.45 * wb_L + nx_wb * (0.5 * wb_W + 1.2), wb_z - uz_wb * 0.45 * wb_L + nz_wb * (0.5 * wb_W + 1.2))
        hp_b = (wb_x + ux_wb * 0.45 * wb_L + nx_wb * (0.5 * wb_W + 1.2), wb_z + uz_wb * 0.45 * wb_L + nz_wb * (0.5 * wb_W + 1.2))
        z6f.add_organic_trimmed_hedge_z6(ab, hp_a, hp_b, ts, anc_x, anc_z, anc_y, M["FLOWER_MASK"], asph=asph, width=0.95, height=1.15, seed=991 + idx_wb, leaf_card_size=0.78)

    ab.strip_any_asphalt_verts(asph, anc_x, anc_z)
    return ab


# ==============================================================================
# BINARY GLB ROAD-HIT & HARD-GATE VERIFIER
# ==============================================================================
def _read_glb_positions(glb_path):
    raw = open(glb_path, "rb").read()
    jlen, _ = struct.unpack_from("<II", raw, 12)
    gltf = json.loads(raw[20 : 20 + jlen].decode("utf-8"))
    blen, _ = struct.unpack_from("<II", raw, 20 + jlen)
    bin_data = raw[28 + jlen : 28 + jlen + blen]
    accs = gltf.get("accessors", [])
    bvs = gltf.get("bufferViews", [])
    pts_all = []
    for mesh in gltf.get("meshes", []):
        for prim in mesh.get("primitives", []):
            ai = prim["attributes"]["POSITION"]
            acc = accs[ai]
            bv = bvs[acc["bufferView"]]
            off = int(bv.get("byteOffset", 0)) + int(acc.get("byteOffset", 0))
            cnt = int(acc["count"])
            stride = int(bv.get("byteStride", 12))
            if stride == 12:
                arr = np.frombuffer(bin_data, dtype=np.float32, count=cnt * 3, offset=off).reshape(cnt, 3)
            else:
                buf = np.frombuffer(bin_data, dtype=np.uint8, count=cnt * stride, offset=off).reshape(cnt, stride)
                arr = np.frombuffer(buf[:, :12].tobytes(), dtype=np.float32).reshape(cnt, 3)
            pts_all.append(arr)
    return gltf, (np.vstack(pts_all) if pts_all else np.zeros((0, 3), dtype=np.float32))


def export_compact_and_verify(obj_name, ab, mats, out_filename, anc_x, anc_z, asph, check_road_hits=True):
    obj = ab.to_object(obj_name, mats)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

    raw_glb = os.path.join(EXPORT_DIR, out_filename + ".raw.glb")
    final_glb = os.path.join(GAME_LANDMARKS_DIR, out_filename)
    bpy.ops.export_scene.gltf(
        filepath=raw_glb,
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_draco_mesh_compression_enable=False,
    )
    orig_b, comp_b = fsu.compact_and_validate_glb(raw_glb, final_glb, max_mb=3.45, max_opaque_side=512, jpeg_quality=84)
    ok, rep = rc.validate_glb_hard_gates(final_glb, max_mib=3.45)

    gltf, pos = _read_glb_positions(final_glb)
    # In glTF (+X east, +Y up, +Z south): world (wx, wz) = (anc_x + pos[:,0], anc_z + pos[:,2])
    wx = anc_x + pos[:, 0]
    wz = anc_z + pos[:, 2]
    ix = np.rint((wx - asph.x0) / asph.res).astype(np.int32)
    iz = np.rint((wz - asph.z0) / asph.res).astype(np.int32)
    valid = (ix >= 0) & (ix < asph.nx) & (iz >= 0) & (iz < asph.nz)
    road_hits = int(asph.arr[iz[valid], ix[valid]].sum()) if valid.any() else 0

    emissives = [m.get("name") for m in gltf.get("materials", []) if any(float(x) > 1e-4 for x in m.get("emissiveFactor", [0, 0, 0]))]
    n_norm = sum(1 for m in gltf.get("materials", []) if "normalTexture" in m)
    n_mr = sum(1 for m in gltf.get("materials", []) if "metallicRoughnessTexture" in m.get("pbrMetallicRoughness", {}))
    n_mask = sum(1 for m in gltf.get("materials", []) if m.get("alphaMode") == "MASK")
    tree_nodes = [
        n.get("name") for n in gltf.get("nodes", [])
        if any(tok in (n.get("name") or "").lower().replace("-", "_").split("_") for tok in ("tree", "trees", "trunk", "canopy"))
    ]

    rep["verts_binary"] = int(len(pos))
    rep["road_hits"] = road_hits
    rep["emissives"] = emissives
    rep["normal_mats"] = n_norm
    rep["roughness_mats"] = n_mr
    rep["alpha_mask_mats"] = n_mask
    rep["tree_nodes"] = tree_nodes
    rep["anchor"] = [anc_x, anc_z]

    print(
        f"EXPORT {out_filename}: {orig_b/1048576:.2f} -> {comp_b/1048576:.2f} MiB | ok={ok} | "
        f"verts={len(pos)} | road_hits={road_hits} | norm={n_norm} mr={n_mr} mask={n_mask} | em={emissives}"
    )
    assert ok, f"Hard gate failure on {out_filename}: {rep['errors']}"
    assert not emissives, f"Non-zero emissiveFactor in {out_filename}: {emissives}"
    assert not tree_nodes, f"Forbidden tree node name in {out_filename}: {tree_nodes}"
    if check_road_hits:
        assert road_hits == 0, f"Binary vertex road_hits={road_hits} in {out_filename}!"
    return rep


# ==============================================================================
# MAIN BUILD PIPELINE
# ==============================================================================
def main():
    with open(DATA_JSON, "r", encoding="utf-8") as f:
        data = json.load(f)

    asph = AsphaltGrid()
    buildings = data["buildings"]
    south_b = [b for b in buildings if b["bucket"] == "south"]
    north_b = [b for b in buildings if b["bucket"] == "north"]

    collision_boxes = []
    build_reports = {}

    # 1. bz_z6_gethsemane_south_blocks.glb
    anc_sx, anc_sz = 540.0, 240.0
    ts_s = fsu.FSBSurfaceSampler(TILES, anc_sx, anc_sz, roi=(385, 615, 140, 320))
    anc_sy = ts_s.anc_y
    _clear_scene()
    mats_s, M_s = create_z6_materials("buildings")
    ab_s = ArchBuilder()

    church_polys = [b for b in south_b if b["role"] == "gethsemane_kirche"]
    build_gethsemane_kirche(ab_s, church_polys, ts_s, anc_sx, anc_sz, anc_sy, M_s, asph)
    for cb_id, cb_kind, cb_x, cb_z, cb_L, cb_W, cb_yaw, cb_h in [
        ("z6_gha_church_bell_tower", "church", 588.5, 209.5, 3.7, 3.7, 28.1, 17.95),
        ("z6_gha_church_west_garage", "garage", 562.2, 231.3, 6.4, 3.35, -27.0, 4.75),
        ("z6_gha_church_retaining_planter", "street_furniture", 556.4, 229.9, 5.6, 1.15, -27.0, 0.72),
    ]:
        if not asph.hit(cb_x, cb_z, pad_m=0.10):
            collision_boxes.append({
                "id": cb_id, "kind": cb_kind,
                "cx": cb_x, "cz": cb_z, "length": cb_L, "width": cb_W,
                "yawDeg": cb_yaw,
                "baseY": round(ts_s.surface_y(cb_x, cb_z, mode="max_ground"), 2),
                "height": cb_h,
            })

    tha_sorted_ids = [b_t["id"] for b_t in sorted([x for x in south_b if x["role"] == "tha_51_59_apt"], key=lambda x: -x["cx"])]
    for idx, b in enumerate(south_b):
        role = b["role"]
        obb = b["obb"]
        if role == "gethsemane_kirche":
            h_col = 8.6
        elif role == "gethsemane_parish_hall":
            build_parish_hall(ab_s, b, anc_sx, anc_sz, anc_sy, M_s)
            h_col = 6.9
        elif role == "tha_51_59_apt":
            east_rank = tha_sorted_ids.index(b["id"])
            build_tha_51_59_unit(ab_s, b, east_rank, anc_sx, anc_sz, anc_sy, M_s)
            h_col = 12.10
        elif role == "tha_51_59_garage":
            hint = Vector((0.8, 0.5, 0.0)) if b["cx"] < 515.0 else Vector((0.45, 0.88, 0.0))
            build_garage(ab_s, b, idx, anc_sx, anc_sz, anc_sy, M_s, door_dir_hint=hint)
            h_col = 3.1
        elif role in ("lindenhof_garage_annex", "lindenhof_courtyard_shed"):
            build_garage(ab_s, b, idx, anc_sx, anc_sz, anc_sy, M_s, door_dir_hint=Vector((0.85, 0.5, 0.0)))
            h_col = 3.1
        else:
            build_courtyard_townhome(ab_s, b, idx, anc_sx, anc_sz, anc_sy, M_s)
            h_col = min(11.4, max(8.5, b["h_fsb"]))

        box_cx, box_cz = obb["cx"], obb["cz"]
        box_L, box_W, box_yaw, box_h = obb["length"], obb["width"], obb["yawDeg"], h_col
        if role == "tha_51_59_apt":
            # Account for the staggered facade shift applied inside build_tha_51_59_unit
            rad_t = math.radians(float(obb["yawDeg"]))
            ux_t, uy_t = math.cos(rad_t), -math.sin(rad_t)
            ln_t = max(1e-6, math.hypot(ux_t, uy_t))
            ux_t, uy_t = ux_t / ln_t, uy_t / ln_t
            if uy_t < 0.0:
                ux_t, uy_t = -ux_t, -uy_t
            shift_t = -0.95 if east_rank == 2 else (-1.85 if east_rank == 4 else (0.40 if east_rank in (1, 3) else 0.0))
            box_cx = obb["cx"] + ux_t * shift_t
            box_cz = obb["cz"] - uy_t * shift_t
            box_L, box_W = obb["length"] + 0.50, obb["width"] + 0.60
            box_h = 12.40
        collision_boxes.append({
            "id": b["id"],
            "kind": "church" if role == "gethsemane_kirche" else ("garage" if "garage" in role or "shed" in role else "building"),
            "cx": round(box_cx, 2), "cz": round(box_cz, 2), "length": round(box_L, 2), "width": round(box_W, 2),
            "yawDeg": box_yaw, "baseY": b["ground_y"], "height": round(box_h, 2),
            "footprint_xz": b["poly"],
        })

    # 2.5F WARM CREAM/OCHRE BACKGROUND HOUSE WITH TERRACOTTA-RED PITCHED ROOF & 2 STOREYS OF DARK-FRAMED RECESSED THA7 WINDOWS ON ALL 4 WALLS!
    # (compare_01 / step_67_shot_2.png behind Gethsemane Kirche's right corner: verified 100% off-asphalt pocket at (575.5, 192.0)!)
    bg1_x, bg1_z = 575.5, 192.0
    if not any(asph.hit_exact_cell(bg1_x + dx_h, bg1_z + dz_h) for dx_h in np.linspace(-4.5, 4.5, 11) for dz_h in np.linspace(-3.8, 3.8, 9)):
        gy_bg1 = ts_s.surface_y(bg1_x, bg1_z, mode="max_ground")
        rad_bg1 = math.radians(24.0)
        u_bg1 = Vector((math.cos(rad_bg1), -math.sin(rad_bg1), 0.0)).normalized()
        n_bg1 = u_bg1.cross(UP).normalized()
        c_bg1 = w2l(bg1_x, bg1_z, gy_bg1, anc_sx, anc_sz, anc_sy)
        ab_s.add_obox(c_bg1, u_bg1, n_bg1, -4.1, 4.1, -3.4, 3.4, -1.2, 0.45, M_s["PLINTH_CONC"], uv=2.8)
        ab_s.add_obox(c_bg1, u_bg1, n_bg1, -4.1, 4.1, -3.4, 3.4, 0.45, 6.60, M_s["STUCCO_CREAM"], uv=3.0)
        add_pitched_gable_roof(
            ab_s, c_bg1, u_bg1, n_bg1, 8.2, 6.8, 6.60, 10.35,
            M_s["ROOF_CLAY"], M_s["STUCCO_CREAM"], M_s["ANTHRACITE"], M_s["ALUM_SILL"],
            overhang_e=0.52, overhang_g=0.46, ridge_along_u=False, z_ground_rel=-0.2,
        )
        # 2 storeys of dark-framed recessed THA7WindowAtlasDE windows on ALL 4 walls + gable attic windows (ZERO blank beige wall!)
        for s_i, (fu_b, fn_b, fl_b, fw_b) in enumerate([
            (u_bg1, n_bg1, 8.2, 6.8), (-u_bg1, -n_bg1, 8.2, 6.8),
            (n_bg1, -u_bg1, 6.8, 8.2), (-n_bg1, u_bg1, 6.8, 8.2),
        ]):
            orig_b1 = c_bg1 + fn_b * (0.5 * fw_b + 0.01)
            xs_b1 = (-2.3, 0.0, 2.3) if fl_b > 7.5 else (-1.65, 1.65)
            for flr_b1 in range(2):
                zb_b1 = 1.15 + flr_b1 * 2.65
                for wi_b1, xc_b1 in enumerate(xs_b1):
                    add_shutter_window(
                        ab_s, orig_b1, fu_b, xc_b1 - 0.68, xc_b1 + 0.68, zb_b1, zb_b1 + 1.32,
                        M_s, seed=850 + s_i * 11 + flr_b1 * 3 + wi_b1, floor_idx=flr_b1, col_idx=wi_b1,
                    )
            if fl_b > 7.5:
                # Gable attic window under pitched roof overhang!
                add_shutter_window(ab_s, orig_b1, fu_b, -0.75, 0.75, 7.05, 8.25, M_s, seed=890 + s_i, floor_idx=2, col_idx=0, has_shutter_box=False)
        collision_boxes.append({
            "id": "z6_bg_house_gethsemane", "kind": "building",
            "cx": bg1_x, "cz": bg1_z, "length": 9.2, "width": 7.8,
            "yawDeg": 24.0, "baseY": round(gy_bg1, 2), "height": 10.55,
        })

    ab_s.strip_any_asphalt_verts(asph, anc_sx, anc_sz)
    rcs.auto_ground_bmesh(ab_s, ts_s, floor_margin=0.45, gap_thresh=0.025, max_gap=1.05)
    build_reports["bz_z6_gethsemane_south_blocks.glb"] = export_compact_and_verify(
        "BZ_Z6_Gethsemane_South", ab_s, mats_s, "bz_z6_gethsemane_south_blocks.glb", anc_sx, anc_sz, asph
    )

    # 2. bz_z6_lindenhof_north_blocks.glb
    anc_nx, anc_nz = 538.0, 95.0
    ts_n = fsu.FSBSurfaceSampler(TILES, anc_nx, anc_nz, roi=(490, 585, -150, 210))
    anc_ny = ts_n.anc_y
    _clear_scene()
    mats_n, M_n = create_z6_materials("buildings")
    ab_n = ArchBuilder()

    lh_wings = [b for b in north_b if b["role"] == "lindenhof_rd17_21_block"]
    build_lindenhof_rd17_21_block(ab_n, lh_wings, ts_n, anc_nx, anc_nz, anc_ny, M_n, asph)

    bung_idx = 0
    klink_idx = 0
    for idx, b in enumerate(north_b):
        role = b["role"]
        obb = b["obb"]
        if role == "lindenhof_rd17_21_block":
            h_col = 13.78 if b["area"] >= 28.0 else 9.6
        elif role == "rd11_15_bungalow":
            build_rd11_15_bungalow(ab_n, b, bung_idx, ts_n, anc_nx, anc_nz, anc_ny, M_n, asph)
            bung_idx += 1
            h_col = 6.30 if b["area"] >= 26.0 else 3.2
        elif role in ("rd7_9_klinker_block", "rd7_9_brick_annex"):
            build_rd7_9_klinker_building(ab_n, b, klink_idx, anc_nx, anc_nz, anc_ny, M_n)
            klink_idx += 1
            h_col = 3.05 if b["h_fsb"] <= 4.2 else 8.45
        elif role == "rd11_garage":
            # In real GSV (step_41_shot_4 right!), these low white annexes beside the west tram tracks have sunny terracotta pitched clay roofs!
            # Outward-expand by +0.36m to envelope any legacy garage box in baunatal_rudolf_diesel_west_courtyards!
            c_g, u_g, n_g, L_g, W_g = obb_frame_blender(obb, b["ground_y"], anc_nx, anc_nz, anc_ny)
            L_ge, W_ge = L_g + 0.72, W_g + 0.72
            ab_n.add_obox(c_g, u_g, n_g, -0.5 * L_ge, 0.5 * L_ge, -0.5 * W_ge, 0.5 * W_ge, b["min_ground_y"] - SKIRT_DEPTH - b["ground_y"], 2.92, M_n["STUCCO_WHITE"], uv=3.0)
            add_pitched_gable_roof(ab_n, c_g, u_g, n_g, L_ge, W_ge, 2.92, 5.05, M_n["ROOF_CLAY"], M_n["STUCCO_WHITE"], M_n["ANTHRACITE"], M_n["ALUM_SILL"], overhang_e=0.46, overhang_g=0.35, ridge_along_u=False, z_ground_rel=-0.15)
            h_col = 5.05
        elif role == "tram_relay_cabin":
            build_utility_cabin(ab_n, b["cx"], b["cz"], obb["length"], obb["width"], obb["yawDeg"], 2.75, ts_n, anc_nx, anc_nz, anc_ny, M_n)
            h_col = 2.85
        else:
            build_courtyard_townhome(ab_n, b, idx, anc_nx, anc_nz, anc_ny, M_n)
            h_col = 8.5

        box_cx, box_cz = obb["cx"], obb["cz"]
        box_L, box_W, box_yaw, box_h = obb["length"], obb["width"], obb["yawDeg"], h_col
        skip_box = False
        if role == "lindenhof_rd17_21_block":
            if b["id"] in ("z6_b_52_lindenhof_rd17_21_block", "z6_b_53_lindenhof_rd17_21_block", "z6_b_54_lindenhof_rd17_21_block"):
                skip_box = True  # unified into z6_b_rd17_north_wing box
            elif b["id"] == "z6_b_51_lindenhof_rd17_21_block":
                box_cz = obb["cz"] + 5.20  # shifted south in build_lindenhof_rd17_21_block
        elif role == "rd11_15_bungalow":
            if b["id"] == "z6_b_17_rd11_15_bungalow":
                box_cx, box_cz, box_L, box_W, box_yaw = 532.90, 29.81, 13.2, 14.0, 76.89
                box_h = 11.40
            elif b["id"] == "z6_b_63_rd11_15_bungalow":
                box_cx, box_cz, box_L, box_W, box_yaw = 532.70, 42.40, 13.8, 15.0, 76.8
                box_h = 11.45
        elif role == "rd7_9_brick_annex" and b["id"] == "z6_b_11_rd7_9_brick_annex":
            box_cx, box_cz, box_L, box_W, box_yaw = 532.48, -136.63, 8.2, 3.6, 90.46
            box_h = 7.64
        if not skip_box:
            collision_boxes.append({
                "id": b["id"],
                "kind": "garage" if "garage" in role or "annex" in role else ("utility" if "cabin" in role else "building"),
                "cx": round(box_cx, 2), "cz": round(box_cz, 2), "length": round(box_L, 2), "width": round(box_W, 2),
                "yawDeg": box_yaw, "baseY": b["ground_y"], "height": round(box_h, 2),
                "footprint_xz": b["poly"],
            })
    # Unified Lindenhof RD #17 north wing (z6_b_52/53/54 built as one pavilion at 543.85,157.85)
    collision_boxes.append({
        "id": "z6_b_rd17_north_wing", "kind": "building",
        "cx": 543.85, "cz": 157.85, "length": 12.2, "width": 8.9,
        "yawDeg": 67.8, "baseY": 214.85, "height": 13.75,
    })
    # Lindenhof 3 south tower footprint (comp 50 at 529.85,149.43)
    collision_boxes.append({
        "id": "z6_b_lindenhof3_south_col", "kind": "building",
        "cx": 529.85, "cz": 149.43, "length": 11.0, "width": 7.0,
        "yawDeg": 0.0, "baseY": 214.50, "height": 13.55,
    })
    # Merged brick annex + garage cluster at RD #7-9 (z6_b_09 + z6_b_12 built as one flat-roof volume)
    collision_boxes.append({
        "id": "z6_b_09_12_annex_cluster", "kind": "garage",
        "cx": 543.50, "cz": -117.65, "length": 13.9, "width": 11.7,
        "yawDeg": 0.55, "baseY": 211.02, "height": 3.10,
    })

    # Full warm-white terracotta-pitched pavilion envelope over legacy west-courtyard garage row (auto-trimmed off asphalt so it ALWAYS builds & covers east face x=532.67!)
    wg_x0, wg_x1 = 517.8, 532.95
    wg_z0, wg_z1 = 9.20, 16.15
    while wg_x1 > 528.0 and any(asph.hit_exact_cell(wg_x1 + 0.45, gz_w) for gz_w in np.linspace(wg_z0 - 0.55, wg_z1 + 0.55, 13)):
        wg_x1 -= 0.15
    while wg_z0 < 12.0 and any(asph.hit_exact_cell(gx_w, wg_z0 - 0.55) for gx_w in np.linspace(wg_x0 - 0.45, wg_x1 + 0.45, 15)):
        wg_z0 += 0.20
    if not any(asph.hit_exact_cell(gx_w, gz_w) for gx_w in np.linspace(wg_x0 - 0.45, wg_x1 + 0.45, 17) for gz_w in np.linspace(wg_z0 - 0.55, wg_z1 + 0.55, 13)):
        wg_cx, wg_cz = 0.5 * (wg_x0 + wg_x1), 0.5 * (wg_z0 + wg_z1)
        wg_L, wg_W = (wg_x1 - wg_x0), (wg_z1 - wg_z0)
        gy_wg = ts_n.surface_y(wg_cx, wg_cz, mode="max_ground")
        c_wg = w2l(wg_cx, wg_cz, gy_wg, anc_nx, anc_nz, anc_ny)
        u_wg = Vector((1.0, 0.0, 0.0))
        n_wg = Vector((0.0, 1.0, 0.0))
        ab_n.add_obox(c_wg, u_wg, n_wg, -0.5 * wg_L, 0.5 * wg_L, -0.5 * wg_W, 0.5 * wg_W, -1.20, 3.18, M_n["STUCCO_WHITE"], uv=3.2)
        add_pitched_gable_roof(ab_n, c_wg, u_wg, n_wg, wg_L, wg_W, 3.18, 5.55, M_n["ROOF_CLAY"], M_n["STUCCO_WHITE"], M_n["ANTHRACITE"], M_n["ALUM_SILL"], overhang_e=0.48, overhang_g=0.40, ridge_along_u=True, z_ground_rel=-0.15)
        for wz_p in (-1.5, 1.5):
            if abs(wz_p) + 0.8 < 0.5 * wg_W:
                add_shutter_window(ab_n, c_wg + u_wg * (0.5 * wg_L + 0.01), -n_wg, wz_p - 0.62, wz_p + 0.62, 1.15, 2.25, M_n, seed=485 + int(abs(wz_p)), floor_idx=0, col_idx=0, has_shutter_box=False)
        for wx_p in (-4.6, -1.5, 1.5, 4.6):
            if abs(wx_p) + 0.9 < 0.5 * wg_L:
                add_shutter_window(ab_n, c_wg + n_wg * (0.5 * wg_W + 0.01), u_wg, wx_p - 0.70, wx_p + 0.70, 1.15, 2.28, M_n, seed=480 + int(abs(wx_p)), floor_idx=0, col_idx=0, has_shutter_box=False)

    tx, tz = 544.5, 67.6
    if not asph.hit(tx, tz, pad_m=1.4):
        ty = build_utility_cabin(ab_n, tx, tz, 3.2, 2.2, -14.0, 2.35, ts_n, anc_nx, anc_nz, anc_ny, M_n)
        collision_boxes.append({
            "id": "z6_gha_sw_trafostation", "kind": "utility",
            "cx": tx, "cz": tz, "length": 3.2, "width": 2.2, "yawDeg": -14.0,
            "baseY": round(ty, 2), "height": 2.45,
        })

    ab_n.strip_any_asphalt_verts(asph, anc_nx, anc_nz)
    rcs.auto_ground_bmesh(ab_n, ts_n, floor_margin=0.45, gap_thresh=0.025, max_gap=1.00)
    build_reports["bz_z6_lindenhof_north_blocks.glb"] = export_compact_and_verify(
        "BZ_Z6_Lindenhof_North", ab_n, mats_n, "bz_z6_lindenhof_north_blocks.glb", anc_nx, anc_nz, asph
    )

    # 3. bz_z6_tram_north_streetscape.glb
    anc_tnx, anc_tnz = 556.0, -25.0
    ts_tn = fsu.FSBSurfaceSampler(TILES, anc_tnx, anc_tnz, roi=(468, 605, -150, 85), cell_size=0.5)
    anc_tny = ts_tn.anc_y
    _clear_scene()
    mats_tn, M_tn = create_z6_materials("streetscape")
    field_tn = _make_safe_ground_field(ts_tn, (468, 605, -150, 85), step=1.0, sigma_m=1.2, roof_clamp=0.95, max_grad=0.032)
    ab_tn = build_tram_north_streetscape_glb(data, asph, ts_tn, anc_tnx, anc_tnz, anc_tny, M_tn, collision_boxes, field=field_tn)
    ab_tn.strip_any_asphalt_verts(asph, anc_tnx, anc_tnz)
    rcs.auto_ground_bmesh(ab_tn, ts_tn, floor_margin=0.45, gap_thresh=0.025, max_gap=14.0, skip_mat_indices=[M_tn["WIRE_COPPER"], M_tn["CATENARY_MAST"]])
    build_reports["bz_z6_tram_north_streetscape.glb"] = export_compact_and_verify(
        "BZ_Z6_Tram_North_Streetscape", ab_tn, mats_tn, "bz_z6_tram_north_streetscape.glb", anc_tnx, anc_tnz, asph
    )

    # 4. bz_z6_south_plaza_streetscape.glb
    anc_spx, anc_spz = 555.0, 195.0
    ts_sp = fsu.FSBSurfaceSampler(TILES, anc_spx, anc_spz, roi=(465, 625, 70, 315), cell_size=0.5)
    anc_spy = ts_sp.anc_y
    _clear_scene()
    mats_sp, M_sp = create_z6_materials("streetscape")
    field_sp = _make_safe_ground_field(ts_sp, (465, 625, 70, 315), step=1.0, sigma_m=1.2, roof_clamp=0.95, max_grad=0.032)
    ab_sp = build_south_plaza_streetscape_glb(data, asph, ts_sp, anc_spx, anc_spz, anc_spy, M_sp, collision_boxes, field=field_sp)
    ab_sp.strip_any_asphalt_verts(asph, anc_spx, anc_spz)
    rcs.auto_ground_bmesh(ab_sp, ts_sp, floor_margin=0.45, gap_thresh=0.025, max_gap=1.0e9)
    build_reports["bz_z6_south_plaza_streetscape.glb"] = export_compact_and_verify(
        "BZ_Z6_South_Plaza_Streetscape", ab_sp, mats_sp, "bz_z6_south_plaza_streetscape.glb", anc_spx, anc_spz, asph
    )

    # Filter out any collision box whose center touches live asphalt
    safe_collisions = [cb for cb in collision_boxes if not asph.hit_exact_cell(float(cb["cx"]), float(cb["cz"]))]
    coll_path = rc.export_collision_boxes("Z6", safe_collisions)
    print(f"Exported {len(safe_collisions)} verified Z6 collision boxes to {coll_path}")

    summary_path = os.path.join(BASE_DIR, "z6_build_summary.json")
    with open(summary_path, "w", encoding="utf-8") as f:
        json.dump(
            {
                "zone": "Z6",
                "glbs": build_reports,
                "collision_boxes_path": coll_path,
                "collision_boxes_count": len(safe_collisions),
                "anchors": {
                    "bz_z6_gethsemane_south_blocks": [anc_sx, anc_sz],
                    "bz_z6_lindenhof_north_blocks": [anc_nx, anc_nz],
                    "bz_z6_tram_north_streetscape": [anc_tnx, anc_tnz],
                    "bz_z6_south_plaza_streetscape": [anc_spx, anc_spz],
                },
            },
            f,
            indent=2,
            ensure_ascii=True,
        )
    print("Z6 4-GLB BUILD COMPLETE ->", summary_path)


if __name__ == "__main__":
    main()
