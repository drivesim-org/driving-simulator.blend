#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
UF-2 Full Friedrich-Ebert-Allee Streetscape Builder (x=155..820, 0 baked 3D trees, 0 ground road_hits!):
Exports 2 ultra-fidelity Poly Haven PBR GLBs (each strictly <= 3.45 MiB):
  1. uf2_fea_streetscape_west.glb (x=155..520, anchor=(330.0, -310.0)):
       - 0.10m exact asphalt-safe granite curbs + 1-row dark cobblestone gutter (Rinne) +
         cast-iron storm drain grates (Gully) — ZERO green gap between road & curb!
       - Cool-grey rectangular block pavers (#9-#17 & Johannes-Gutenberg-Str footpath) +
         weathered asphalt sidewalk + mowed Poly Haven grass verges
       - Multi-layer organic alpha-MASK privet hedges (TWO-TIER lush #9 corner hedge +
         footpath hedges + #11-#17 hedges — NEVER flat green bricks!)
       - Opposing crimson-red cantilevered glass bus shelters (curved dark roof, glass panels,
         wooden bench, timetable vitrine, orange bin, H totem)
       - #20/#18 dark woven PVC fence w/ posts & Biotonne, hexagonal planter, Second Home totem
       - Diamond granite-curb tree pits (0 baked trees), red-white footpath bollard, path lamp,
         Biotonne, white street sign, 4.5m C-Platz mesh fence, boulders, tapered LED lamps & StVO!
  2. uf2_fea_streetscape_east.glb (x=520..820, anchor=(645.0, -328.0)):
       - FIXED LOW BEVELLED GRANITE-CURB BEIGE BLOCK CENTRAL MEDIAN (tracks exact 1m road edge,
         smooth bevelled Flachbord slope, ZERO 30cm concrete wall, ZERO green trench gap, flush
         cast-iron manhole covers!)
       - Wide 3.8m warm sandy-beige rectangular block sidewalks + dark granite gutter + bevelled
         curbs + Gully grates + herringbone driveway crossings
       - Flush square grass tree pits with rounded curved inverted-U steel tree guards (0 baked trees!)
       - FIXED EAM landscaping: feathery organic alpha-MASK shrub border along west-mid (x=582..621.8),
         brick entrance path (x=622..624.5), clean sloped grass berm along EAST wing (x=625..660) &
         west corner (x=556..582), plus Musikschule front lawn!
       - Rudolf-Diesel-Str / P4 signalized junction: REAL 3D German cantilevered & pole traffic
         lights (add_german_traffic_light!), flush red cycle crossings w/ dashed borders & bike
         stencils, triangular block-paved splitter island, StVO signs, utility cabinets & LED lamps!

Run strictly via:
  /home/user/.local/bin/drivesim-run blender -- blender --background -t 2 --python-exit-code 1 \
      --python /home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300/uf2_fea_boulevard/build_uf2_streetscape.py
"""

import json
import math
import os
import random
import sys
import numpy as np

for _sp in ("/home/user/.local/lib/python3.13/site-packages", "/usr/lib/python3/dist-packages"):
    if os.path.isdir(_sp) and _sp not in sys.path:
        sys.path.append(_sp)

from PIL import Image, ImageDraw
from mathutils import Vector

UF2_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = os.path.dirname(UF2_DIR)
for _p in (UF2_DIR, REDZONE_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import uf2_common as uc
import ultra_pbr_kit as upk
import redzone_common as rc
import redzone_curb_smooth as rcs
import baunatal_core_fsb_utils as fsu

UP = uc.UP

# Registry of built corridor station tops (anc_wx, anc_wz, wx, side, sgn, z_edge, d2, vg_local, sw_local,
# y_lip, y_curb_top, y_vm, y_sw_far) so roadside props (streetlamps) seat on the actual rendered UF2 ribbon.
SIDEWALK_TOPS = []


# ==============================================================================
# EXACT ANALYTICAL .FSB GM_ASPHALT GUARD + SLICE SCANNER (ZERO ROAD HITS, ZERO GAPS!)
# ==============================================================================
def _pt_seg_dist2_2d(px, pz, ax, az, bx, bz):
    dx, dz = bx - ax, bz - az
    l2 = dx * dx + dz * dz
    if l2 < 1e-12:
        return (px - ax) ** 2 + (pz - az) ** 2
    t = ((px - ax) * dx + (pz - az) * dz) / l2
    if t < 0.0:
        t = 0.0
    elif t > 1.0:
        t = 1.0
    qx, qz = ax + t * dx, az + t * dz
    return (px - qx) ** 2 + (pz - qz) ** 2


def _pt_in_tri_2d(px, pz, x0, z0, x1, z1, x2, z2, eps=1e-4):
    den = (z1 - z2) * (x0 - x2) + (x2 - x1) * (z0 - z2)
    if abs(den) < 1e-10:
        return False
    w0 = ((z1 - z2) * (px - x2) + (x2 - x1) * (pz - z2)) / den
    w1 = ((z2 - z0) * (px - x2) + (x0 - x2) * (pz - z2)) / den
    w2 = 1.0 - w0 - w1
    return w0 >= -eps and w1 >= -eps and w2 >= -eps


class AsphaltGuard:
    """
    Exact analytical 2D XZ query engine over live .fsb GM_ASPHALT (mat == 0) triangles,
    PLUS exact local .fsb non-asphalt (GM_KERB=8, GM_VERGE=9, GM_SIDEWALK=2) height envelope
    so custom 3D curbs & medians hug GM_ASPHALT at 2.2 cm (0 road_hits) while enveloping
    +2.8 cm above every local .fsb kerb/verge ridge (ZERO green stripes!).
    """
    def __init__(self, gx0=135.0, gx1=835.0, gz0=-440.0, gz1=-170.0, cell_size=2.0):
        self.cell_size = float(cell_size)
        self.tris = []
        self.grid = {}
        self.other_tris = []
        self.other_grid = {}
        for ix, iz in uc.TILES:
            hdr, payload = fsu._read_fsb(os.path.join(rc.FSB_CACHE, f"{ix}_{iz}.fsb"))
            secs = hdr["sections"]
            tcx, tcz, yb = float(hdr["cx"]), float(hdr["cz"]), float(hdr["yBase"])
            gp = fsu._decode_section(payload, secs["ground_pos"]).reshape(-1, 3)
            wx = tcx + gp[:, 0] * 0.02
            wy = yb + gp[:, 1] * 0.01
            wz = tcz + gp[:, 2] * 0.02
            gidx = fsu._decode_section(payload, secs["ground_idx"]).reshape(-1, 3)
            ga8 = fsu._decode_section(payload, secs["ground_a8"])
            mats_g = ga8[gidx[:, 0]]
            for k in range(len(gidx)):
                m_id = int(mats_g[k])
                tri = gidx[k]
                xs, ys, zs = wx[tri], wy[tri], wz[tri]
                xmin, xmax = float(xs.min()), float(xs.max())
                zmin, zmax = float(zs.min()), float(zs.max())
                if xmax < gx0 or xmin > gx1 or zmax < gz0 or zmin > gz1:
                    continue
                cx0 = int(math.floor(xmin / self.cell_size))
                cx1 = int(math.floor(xmax / self.cell_size))
                cz0 = int(math.floor(zmin / self.cell_size))
                cz1 = int(math.floor(zmax / self.cell_size))
                if m_id in (0, 10, 1, 13):
                    tid = len(self.tris)
                    self.tris.append((
                        float(xs[0]), float(zs[0]),
                        float(xs[1]), float(zs[1]),
                        float(xs[2]), float(zs[2]),
                        xmin, xmax, zmin, zmax,
                    ))
                    for cx in range(cx0, cx1 + 1):
                        for cz in range(cz0, cz1 + 1):
                            self.grid.setdefault((cx, cz), []).append(tid)
                else:
                    oid = len(self.other_tris)
                    self.other_tris.append((
                        xmin, xmax, zmin, zmax, float(ys.max()),
                        float(xs[0]), float(zs[0]), float(ys[0]),
                        float(xs[1]), float(zs[1]), float(ys[1]),
                        float(xs[2]), float(zs[2]), float(ys[2]),
                    ))
                    for cx in range(cx0, cx1 + 1):
                        for cz in range(cz0, cz1 + 1):
                            self.other_grid.setdefault((cx, cz), []).append(oid)

    def max_non_asphalt_y(self, wx, z_a, z_b, x_pad=0.65, z_pad=0.10, fallback_y=None):
        """Return exact peak world Y of all .fsb non-asphalt (mat != 0) triangles overlapping [wx+-x_pad] x [z_a..z_b]."""
        xa, xb = wx - x_pad, wx + x_pad
        za, zb = min(z_a, z_b) - z_pad, max(z_a, z_b) + z_pad
        cx0 = int(math.floor(xa / self.cell_size))
        cx1 = int(math.floor(xb / self.cell_size))
        cz0 = int(math.floor(za / self.cell_size))
        cz1 = int(math.floor(zb / self.cell_size))
        best_y = -1e9
        seen = set()
        for cx in range(cx0, cx1 + 1):
            for cz in range(cz0, cz1 + 1):
                for oid in self.other_grid.get((cx, cz), ()):
                    if oid in seen:
                        continue
                    seen.add(oid)
                    t = self.other_tris[oid]
                    if t[1] < xa or t[0] > xb or t[3] < za or t[2] > zb:
                        continue
                    # Evaluate triangle vertex heights inside or bordering query window + exact point height
                    if t[4] > best_y:
                        # Interpolate at clamped query points so steep bank far vertex doesn't overshoot by metres
                        for qz in (za + z_pad, 0.5 * (za + zb), zb - z_pad):
                            den = (t[9] - t[12]) * (t[5] - t[11]) + (t[11] - t[8]) * (t[6] - t[12])
                            if abs(den) > 1e-9:
                                w0 = ((t[9] - t[12]) * (wx - t[11]) + (t[11] - t[8]) * (qz - t[12])) / den
                                w1 = ((t[12] - t[6]) * (wx - t[11]) + (t[5] - t[11]) * (qz - t[12])) / den
                                w2 = 1.0 - w0 - w1
                                if w0 >= -0.15 and w1 >= -0.15 and w2 >= -0.15:
                                    w0c, w1c, w2c = max(0.0, w0), max(0.0, w1), max(0.0, w2)
                                    sw = w0c + w1c + w2c
                                    if sw > 1e-6:
                                        yv = (w0c * t[7] + w1c * t[10] + w2c * t[13]) / sw
                                        if yv > best_y:
                                            best_y = yv
                        for vx_i, vz_i, vy_i in ((t[5], t[6], t[7]), (t[8], t[9], t[10]), (t[11], t[12], t[13])):
                            if xa - 0.35 <= vx_i <= xb + 0.35 and za - 0.18 <= vz_i <= zb + 0.18:
                                if vy_i > best_y:
                                    best_y = vy_i
        if best_y < -1e8:
            return fallback_y if fallback_y is not None else 0.0
        return best_y

    def dist_to_asphalt(self, wx, wz, max_r=1.6):
        cr = int(math.ceil(max_r / self.cell_size))
        cx = int(math.floor(wx / self.cell_size))
        cz = int(math.floor(wz / self.cell_size))
        best_d2 = max_r * max_r
        seen = set()
        for dx in range(-cr, cr + 1):
            for dz in range(-cr, cr + 1):
                for tid in self.grid.get((cx + dx, cz + dz), ()):
                    if tid in seen:
                        continue
                    seen.add(tid)
                    x0, z0, x1, z1, x2, z2, xmin, xmax, zmin, zmax = self.tris[tid]
                    bx = 0.0 if xmin <= wx <= xmax else (xmin - wx if wx < xmin else wx - xmax)
                    bz = 0.0 if zmin <= wz <= zmax else (zmin - wz if wz < zmin else wz - zmax)
                    if bx * bx + bz * bz >= best_d2:
                        continue
                    if _pt_in_tri_2d(wx, wz, x0, z0, x1, z1, x2, z2, eps=1e-4):
                        return 0.0
                    d2 = min(
                        _pt_seg_dist2_2d(wx, wz, x0, z0, x1, z1),
                        _pt_seg_dist2_2d(wx, wz, x1, z1, x2, z2),
                        _pt_seg_dist2_2d(wx, wz, x2, z2, x0, z0),
                    )
                    if d2 < best_d2:
                        best_d2 = d2
        return math.sqrt(best_d2)

    def hit_box(self, wx, wz, pad=0.15):
        return self.dist_to_asphalt(wx, wz, max_r=pad + 0.45) < pad

    def push_clear_z(self, wx, z_start, sgn_z, min_clear=0.028, max_push=1.35):
        """Nudge z along sgn_z (+1 or -1) until exact 2D clearance from GM_ASPHALT >= min_clear."""
        z = float(z_start)
        pushed = 0.0
        for _ in range(36):
            d = self.dist_to_asphalt(wx, z, max_r=min_clear + 0.45)
            if d >= min_clear:
                return True, z
            step = max(0.004, (min_clear - d) + 0.002)
            z += sgn_z * step
            pushed += step
            if pushed > max_push:
                return False, z
        return self.dist_to_asphalt(wx, z, max_r=min_clear + 0.45) >= min_clear, z

    def exact_fea_slice(self, wx, z_center_est, half_span=14.0):
        """Return exact analytical contiguous GM_ASPHALT z-intervals at world x."""
        z_lo, z_hi = z_center_est - half_span, z_center_est + half_span
        cx = int(math.floor(wx / self.cell_size))
        cz0 = int(math.floor(z_lo / self.cell_size))
        cz1 = int(math.floor(z_hi / self.cell_size))
        segs = []
        seen = set()
        for cz in range(cz0, cz1 + 1):
            for tid in self.grid.get((cx, cz), ()):
                if tid in seen:
                    continue
                seen.add(tid)
                x0, z0, x1, z1, x2, z2, xmin, xmax, zmin, zmax = self.tris[tid]
                if wx < xmin - 1e-7 or wx > xmax + 1e-7 or zmax < z_lo or zmin > z_hi:
                    continue
                zc = []
                for xa, za, xb, zb in ((x0, z0, x1, z1), (x1, z1, x2, z2), (x2, z2, x0, z0)):
                    if (xa <= wx <= xb) or (xb <= wx <= xa):
                        if abs(xb - xa) < 1e-8:
                            zc.extend([za, zb])
                        else:
                            t = (wx - xa) / (xb - xa)
                            zc.append(za + t * (zb - za))
                if len(zc) >= 2:
                    segs.append((min(zc), max(zc)))
        if not segs:
            return []
        segs.sort()
        merged = [list(segs[0])]
        for a, b in segs[1:]:
            if a <= merged[-1][1] + 0.02:
                merged[-1][1] = max(merged[-1][1], b)
            else:
                merged.append([a, b])
        return [(a, b) for a, b in merged]


# ==============================================================================
# SHARED STREETSCAPE GEOMETRY HELPERS
# ==============================================================================
def add_lush_organic_hedge(
    ab, ts, pts_xz, width, height, leaf_mat, inner_mat, seed=101,
    card_size=0.58, wild_variation=0.0, mulch_mat=None,
):
    """
    Zero-core multi-layer organic alpha-MASK hedge along pts_xz:
      - ZERO solid opaque box/prism/ellipsoid core geometry (100% alphaMode=MASK leaf cards)
      - Outer leaf skin + darkened inner intersecting leaf-card layers + organic sprigs
        + both end caps + optional thin dark soil/bark mulch ribbon at ground contact.
    """
    def z_fn_local(lx, ly):
        wx = ts.anc_wx + lx
        wz = ts.anc_wz - ly
        return ts.surface_y(wx, wz, mode="max_ground") - ts.anc_y

    pts_local = [uc.w2l_xy(ts, px, pz) for px, pz in pts_xz]
    uc._add_organic_hedge_cards(
        ab.bm, ab.uv, pts_local, z_fn_local,
        width=width, height=height, leaf_mat_idx=leaf_mat, inner_mat_idx=inner_mat,
        seed=seed, card_size=card_size, wild_variation=wild_variation,
        mulch_mat_idx=mulch_mat,
    )


def add_lush_shrub_mounds(
    ab, ts, ag, pts_xz, rx=0.95, ry=0.85, height=1.15,
    leaf_mat=1, inner_mat=None, seed=501, card_size=0.58, pad=0.75, mulch_mat=None,
):
    """Places overlapping multi-lobe 3D botanical shrub domes strictly outside mat=0 asphalt (ZERO solid cores)."""
    rng = random.Random(seed)
    placed = 0
    for i, (wx, wz) in enumerate(pts_xz):
        if ag is not None and ag.hit_box(wx, wz, pad=pad):
            continue
        if ag is not None and ag.dist_to_asphalt(wx, wz, max_r=max(rx, ry) * 1.05 + 0.30) < max(rx, ry) * 0.88:
            continue
        z0 = ts.surface_y(wx, wz, mode="max_ground") - ts.anc_y
        lx, ly = uc.w2l_xy(ts, wx, wz)
        uc.add_organic_shrub_mound(
            ab.bm, ab.uv, lx, ly, z0,
            radius_x=rx * rng.uniform(0.84, 1.18),
            radius_y=ry * rng.uniform(0.84, 1.16),
            height=height * rng.uniform(0.82, 1.18),
            leaf_mat_idx=leaf_mat, inner_mat_idx=inner_mat,
            seed=seed + i * 37, card_size=card_size,
            mulch_mat_idx=mulch_mat, z_ground_local=z0,
        )
        placed += 1
    return placed


def add_profile_ribbon(ab, ts, stations, mat_seg_list, uv_scale_list, cap_ends=False, cap_mat=0):
    """
    Build a multi-strip cross-section ribbon across consecutive world stations.
    stations: list of (s_dist, [(lx, ly, lz), ...]) where every station has N_p profile points.
    mat_seg_list: list of length N_p - 1 giving material index for each cross-section segment.
    uv_scale_list: list of length N_p - 1 giving UV repeat scale (metres per tile).
    Outward normal points UP (+Z) when profile runs left->right looking forward along station order!
    """
    if len(stations) < 2:
        return
    n_p = len(stations[0][1])
    for i in range(len(stations) - 1):
        s0, prof0 = stations[i]
        s1, prof1 = stations[i + 1]
        for k in range(n_p - 1):
            a0 = Vector(prof0[k])
            b0 = Vector(prof0[k + 1])
            b1 = Vector(prof1[k + 1])
            a1 = Vector(prof1[k])
            w_seg = (b0 - a0).length
            uv_s = uv_scale_list[k]
            u0, u1 = 0.0, max(0.15, w_seg / uv_s)
            v0, v1 = s0 / uv_s, s1 / uv_s
            ab.add_quad(a0, b0, b1, a1, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], mat_seg_list[k])


def add_sleek_german_led_lamp(ab, ts, wx, wz, side, pole_mat, head_mat):
    """
    Authentic Baunatal FEA tapered brushed-aluminum LED streetlamp (step_58_shot_4 & step_50_shot_3):
    tapered pole (~7.8m) with short upward-canted slim neck (~1.15m) & flat rectangular LED luminaire!
    """
    zl = ts.surface_y(wx, wz, mode="max_ground") - ts.anc_y
    # Anchor base to the actual rendered UF2 corridor ribbon height at this station so the
    # base collar is never buried under the sidewalk/verge ribbon (zero air gap around shaft!).
    best_cover = None
    best_dx = 1e9
    for rec in SIDEWALK_TOPS:
        if rec["anc_wx"] != ts.anc_wx or rec["anc_wz"] != ts.anc_wz:
            continue
        dx = abs(rec["wx"] - wx)
        if dx > 1.2:
            continue
        z_a = rec["z_edge"]
        z_b = rec["z_edge"] + rec["sgn"] * (rec["d2"] + rec["vg_local"] + rec["sw_local"])
        lo, hi = (z_a, z_b) if z_a <= z_b else (z_b, z_a)
        if not (lo - 0.45 <= wz <= hi + 0.45):
            continue
        if dx < best_dx:
            best_dx = dx
            best_cover = rec
    if best_cover is not None:
        off = (wz - best_cover["z_edge"]) * best_cover["sgn"]
        d2_b = best_cover["d2"]
        vg_b = best_cover["vg_local"]
        y_cover = best_cover["y_curb_top"]
        if off >= d2_b + vg_b - 0.02:
            y_cover = max(best_cover["y_sw_far"], best_cover["y_curb_top"])
        elif off >= d2_b:
            y_cover = best_cover.get("y_vm", best_cover["y_curb_top"])
        zl = max(zl, y_cover) + 0.004
    lx, ly = uc.w2l_xy(ts, wx, wz)
    cl = Vector((lx, ly, 0.0))
    arm_dir = Vector((0.0, -1.0, 0.0)) if side == "north" else Vector((0.0, 1.0, 0.0))
    # Concrete base collar + sleek tapered mast (shaft buried deep inside collar => ZERO air gap!)
    ab.add_cyl(cl + UP * (zl - 0.55), cl + UP * (zl + 0.14), 0.125, 0.105, 8, pole_mat)
    ab.add_cyl(cl + UP * (zl - 0.15), cl + UP * (zl + 0.24), 0.098, 0.090, 8, pole_mat)
    ab.add_cyl(cl + UP * (zl - 0.20), cl + UP * (zl + 3.70), 0.090, 0.068, 8, pole_mat)
    ab.add_cyl(cl + UP * (zl + 3.68), cl + UP * (zl + 7.25), 0.068, 0.048, 8, pole_mat)
    # Short gentle upward-tilted swan neck (matches step_50_shot_3 & step_58_shot_4!)
    p_knee = cl + UP * (zl + 7.22)
    p_tip = cl + arm_dir * 1.08 + UP * (zl + 7.68)
    ab.add_cyl(p_knee, p_tip, 0.044, 0.034, 6, pole_mat)
    # Slim flat LED luminaire housing
    u_l = Vector((1.0, 0.0, 0.0))
    ab.add_obox(p_tip + arm_dir * 0.18, u_l, arm_dir, -0.15, 0.15, -0.32, 0.32, -0.045, 0.045, head_mat, uv=1.0, skip_bottom=False)


def add_sign_post(ab, ts, ag, wx, wz, sign_key, yaw_deg, pole_mat, signs_mat, back_mat,
                  w=0.62, h=0.62, pole_h=2.35, sub_key=None, sub_h=0.28):
    if ag.hit_box(wx, wz, pad=0.22):
        return False
    zs = ts.surface_y(wx, wz, mode="max_ground") - ts.anc_y
    lx, ly = uc.w2l_xy(ts, wx, wz)
    cs = Vector((lx, ly, 0.0))
    u_s, n_s = uc.wing_basis(math.radians(yaw_deg))
    ab.add_cyl(cs + UP * (zs - 0.20), cs + UP * (zs + pole_h + h * 0.52), 0.036, 0.034, 6, pole_mat)
    # Rear mounting clamps
    for dz_c in (-h * 0.25, h * 0.25):
        ab.add_obox(cs + UP * (zs + pole_h + dz_c), u_s, n_s, -0.055, 0.055, -0.045, 0.045, -0.025, 0.025, pole_mat, uv=1.0)
    z0s, z1s = zs + pole_h - h * 0.5, zs + pole_h + h * 0.5
    ab.add_sign_quad(
        cs - u_s * (w * 0.5) + n_s * 0.048 + UP * z0s,
        cs + u_s * (w * 0.5) + n_s * 0.048 + UP * z0s,
        cs + u_s * (w * 0.5) + n_s * 0.048 + UP * z1s,
        cs - u_s * (w * 0.5) + n_s * 0.048 + UP * z1s,
        sign_key, signs_mat,
    )
    ab.add_quad(
        cs + u_s * (w * 0.5) + n_s * 0.032 + UP * z0s,
        cs - u_s * (w * 0.5) + n_s * 0.032 + UP * z0s,
        cs - u_s * (w * 0.5) + n_s * 0.032 + UP * z1s,
        cs + u_s * (w * 0.5) + n_s * 0.032 + UP * z1s,
        [(0, 0), (1, 0), (1, 1), (0, 1)], back_mat,
    )
    if sub_key is not None:
        sz1 = z0s - 0.05
        sz0 = sz1 - sub_h
        ab.add_sign_quad(
            cs - u_s * (w * 0.48) + n_s * 0.048 + UP * sz0,
            cs + u_s * (w * 0.48) + n_s * 0.048 + UP * sz0,
            cs + u_s * (w * 0.48) + n_s * 0.048 + UP * sz1,
            cs - u_s * (w * 0.48) + n_s * 0.048 + UP * sz1,
            sub_key, signs_mat,
        )
        ab.add_quad(
            cs + u_s * (w * 0.48) + n_s * 0.032 + UP * sz0,
            cs - u_s * (w * 0.48) + n_s * 0.032 + UP * sz0,
            cs - u_s * (w * 0.48) + n_s * 0.032 + UP * sz1,
            cs + u_s * (w * 0.48) + n_s * 0.032 + UP * sz1,
            [(0, 0), (1, 0), (1, 1), (0, 1)], back_mat,
        )
    return True


def add_gully_grate(ab, ts, ag, wx, wz, yaw_rad, gully_mat, curb_mat):
    """Add a realistic 0.52m x 0.34m cast-iron German street storm drain grate (Gully) flush in the gutter."""
    if ag.hit_box(wx, wz, pad=0.33):
        return False
    yg = ts.surface_y(wx, wz, mode="max_ground") - ts.anc_y + 0.022
    lx, ly = uc.w2l_xy(ts, wx, wz)
    cg = Vector((lx, ly, yg))
    u, n = uc.wing_basis(yaw_rad)
    hl, hw = 0.25, 0.15
    ab.add_quad(
        cg - u * hl + n * hw, cg + u * hl + n * hw,
        cg + u * hl - n * hw, cg - u * hl - n * hw,
        [(0, 0), (1, 0), (1, 1), (0, 1)], gully_mat,
    )
    return True


def add_splitter_sign_stack(ab, ts, ag, wx, wz, yaw_deg, pole_mat, signs_mat, back_mat, force=False):
    """
    Vertical 3-sign StVO stack on eastern Europaplatz splitter island (step_75_shot_3!):
      - Top:    blue square Zeichen 350 Pedestrian Crossing (0.66 x 0.66 m)
      - Middle: red-blue circular Zeichen 283 No-Stopping (0.60 x 0.60 m)
      - Bottom: blue circular Zeichen 222 Keep-Right arrow (0.60 x 0.60 m)
    """
    if (not force) and ag.hit_box(wx, wz, pad=0.35):
        return False
    zs = ts.surface_y(wx, wz, mode="max_ground") - ts.anc_y + 0.05
    lx, ly = uc.w2l_xy(ts, wx, wz)
    cs = Vector((lx, ly, 0.0))
    u_s, n_s = uc.wing_basis(math.radians(yaw_deg))
    ab.add_cyl(cs + UP * (zs - 0.35), cs + UP * (zs + 3.16), 0.042, 0.038, 8, pole_mat)
    specs = [
        ("z350_walk",   0.68, 0.68, 2.74),
        ("z283_nostop", 0.62, 0.62, 2.04),
        ("z222",        0.62, 0.62, 1.36),
    ]
    for skey, w, h, zc in specs:
        for dz_c in (-h * 0.24, h * 0.24):
            ab.add_obox(cs + UP * (zs + zc + dz_c), u_s, n_s, -0.060, 0.060, -0.050, 0.050, -0.024, 0.024, pole_mat, uv=1.0, skip_bottom=False)
        z0s, z1s = zs + zc - h * 0.5, zs + zc + h * 0.5
        ab.add_sign_quad(
            cs - u_s * (w * 0.5) + n_s * 0.054 + UP * z0s,
            cs + u_s * (w * 0.5) + n_s * 0.054 + UP * z0s,
            cs + u_s * (w * 0.5) + n_s * 0.054 + UP * z1s,
            cs - u_s * (w * 0.5) + n_s * 0.054 + UP * z1s,
            skey, signs_mat,
        )
        ab.add_quad(
            cs + u_s * (w * 0.5) + n_s * 0.036 + UP * z0s,
            cs - u_s * (w * 0.5) + n_s * 0.036 + UP * z0s,
            cs - u_s * (w * 0.5) + n_s * 0.036 + UP * z1s,
            cs + u_s * (w * 0.5) + n_s * 0.036 + UP * z1s,
            [(0, 0), (1, 0), (1, 1), (0, 1)], back_mat,
        )
    return True


def add_back_facing_double_signpost(ab, ts, ag, wx, wz, yaw_deg, pole_mat, signs_mat, clamp_mat):
    """
    Galvanized steel post with two stacked rounded-corner rectangular grey metal sign backs
    & horizontal galvanized mounting rails/clamps standing in the left brick lay-by / verge
    (matching compare_04 left foreground x_screen ~ 7% 1:1!).
    """
    if ag.hit_box(wx, wz, pad=0.36):
        return False
    zs = ts.surface_y(wx, wz, mode="max_ground") - ts.anc_y
    lx, ly = uc.w2l_xy(ts, wx, wz)
    cs = Vector((lx, ly, 0.0))
    u_s, n_s = uc.wing_basis(math.radians(yaw_deg))
    ab.add_cyl(cs + UP * (zs - 0.22), cs + UP * (zs + 2.74), 0.038, 0.036, 10, pole_mat)

    plates = [
        (0.58, 0.92, 2.02, "z314_p",      (0.20, 0.72)),
        (0.58, 0.38, 1.58, "p_arrow_sub", (0.18,)),
    ]
    for w, h, z0r, fkey, rails in plates:
        z0s, z1s = zs + z0r, zs + z0r + h
        # 3D pressed galvanized metal plate box (-n_s faces camera; +n_s faces oncoming traffic)
        ab.add_obox(cs + UP * (0.5 * (z0s + z1s)), u_s, n_s, -w * 0.5, w * 0.5, -0.056, -0.028, -h * 0.5, h * 0.5, clamp_mat, uv=1.0, skip_bottom=False)
        # Camera-facing (-n_s) side: realistic dark galvanized grey metal back with pressed ribs!
        ab.add_sign_quad(
            cs + u_s * (w * 0.5) - n_s * 0.059 + UP * z0s,
            cs - u_s * (w * 0.5) - n_s * 0.059 + UP * z0s,
            cs - u_s * (w * 0.5) - n_s * 0.059 + UP * z1s,
            cs + u_s * (w * 0.5) - n_s * 0.059 + UP * z1s,
            "sign_back_metal", signs_mat,
        )
        # Traffic-facing (+n_s) side carries the blue P / arrow StVO graphic
        ab.add_sign_quad(
            cs - u_s * (w * 0.48) + n_s * 0.060 + UP * (z0s + 0.02),
            cs + u_s * (w * 0.48) + n_s * 0.060 + UP * (z0s + 0.02),
            cs + u_s * (w * 0.48) + n_s * 0.060 + UP * (z1s - 0.02),
            cs - u_s * (w * 0.48) + n_s * 0.060 + UP * (z1s - 0.02),
            fkey, signs_mat,
        )
        for rz in rails:
            zc_r = z0s + rz
            # Horizontal galvanized mounting rail & U-clamp brackets on camera-facing back (-n_s)
            ab.add_obox(cs + UP * zc_r, u_s, n_s, -w * 0.46, w * 0.46, -0.078, -0.060, -0.022, 0.022, pole_mat, uv=1.0, skip_bottom=False)
            ab.add_obox(cs + UP * zc_r, u_s, n_s, -0.065, 0.065, -0.084, -0.026, -0.030, 0.030, clamp_mat, uv=1.0, skip_bottom=False)
            for sx_c in (-0.40 * w, 0.40 * w):
                ab.add_obox(cs + u_s * sx_c + UP * zc_r, u_s, n_s, -0.030, 0.030, -0.074, -0.056, -0.026, 0.026, clamp_mat, uv=1.0, skip_bottom=False)
    ab.add_obox(cs + UP * (zs + 1.38), u_s, n_s, -0.078, 0.078, -0.092, -0.024, -0.036, 0.036, clamp_mat, uv=1.0, skip_bottom=False)
    return True


def add_sidewalk_poster_placard(ab, ts, ag, wx, wz, yaw_deg, poster_key, signs_mat, frame_mat, w=0.60, h=0.85, z_off=0.07):
    """Compact dark-blue vertical sidewalk poster placard (0.60 x 0.85 m) mounted at foreground tree-pit U-guard!"""
    if ag.hit_box(wx, wz, pad=0.40):
        return False
    zs = ts.surface_y(wx, wz, mode="max_ground") - ts.anc_y
    lx, ly = uc.w2l_xy(ts, wx, wz)
    cs = Vector((lx, ly, 0.0))
    u_p, n_p = uc.wing_basis(math.radians(yaw_deg))
    z0p, z1p = zs + z_off, zs + z_off + h
    ab.add_obox(cs, u_p, n_p, -w * 0.5, w * 0.5, -0.016, 0.016, z0p, z1p, frame_mat, uv=1.0, skip_bottom=False)
    ab.add_sign_quad(
        cs - u_p * (w * 0.5) + n_p * 0.019 + UP * z0p,
        cs + u_p * (w * 0.5) + n_p * 0.019 + UP * z0p,
        cs + u_p * (w * 0.5) + n_p * 0.019 + UP * z1p,
        cs - u_p * (w * 0.5) + n_p * 0.019 + UP * z1p,
        poster_key, signs_mat,
    )
    ab.add_sign_quad(
        cs + u_p * (w * 0.5) - n_p * 0.019 + UP * z0p,
        cs - u_p * (w * 0.5) - n_p * 0.019 + UP * z0p,
        cs - u_p * (w * 0.5) - n_p * 0.019 + UP * z1p,
        cs + u_p * (w * 0.5) - n_p * 0.019 + UP * z1p,
        poster_key, signs_mat,
    )
    return True


def add_utility_cabinet(ab, ts, ag, wx, wz, yaw_deg, plinth_mat, body_mat, trim_mat):
    """German Telekom/EAM grey fiberglass Verteilerkasten street utility cabinet on concrete plinth."""
    if ag.hit_box(wx, wz, pad=0.55):
        return False
    z0 = ts.surface_y(wx, wz, mode="max_ground") - ts.anc_y
    lx, ly = uc.w2l_xy(ts, wx, wz)
    c = Vector((lx, ly, 0.0))
    u, n = uc.wing_basis(math.radians(yaw_deg))
    ab.add_obox(c, u, n, -0.58, 0.58, -0.24, 0.24, z0 - 0.25, z0 + 0.26, plinth_mat, uv=1.2)
    ab.add_obox(c, u, n, -0.55, 0.55, -0.22, 0.22, z0 + 0.26, z0 + 1.24, body_mat, uv=1.5)
    ab.add_obox(c, u, n, -0.57, 0.57, -0.24, 0.24, z0 + 1.24, z0 + 1.32, trim_mat, uv=1.0, skip_bottom=False)
    return True


# ==============================================================================
# CURB + GUTTER + SIDEWALK BUILDER (ZERO GREEN GAP, ZERO ASPHALT HITS!)
# ==============================================================================
def build_seamless_sidewalk_corridor(
    ab, ts, ag, prof, x0, x1, side,
    gutter_mat, curb_mat, sw_mat, verge_mat=None,
    sw_width=3.6, verge_width=0.0, sw_uv=2.0,
    gully_mat=None, gully_spacing=24, skip_x_ranges=(), step_x=1.0,
):
    """
    Builds a continuous terrain-conforming street edge hugging live .fsb GM_ASPHALT
    at strictly 2.8-3.3 cm clearance (0 road_hits, ZERO flat mint-green .fsb gaps,
    and ZERO broken diagonal gaps across parking lay-by flares!).
    """
    runs = []
    cur = []
    gullies_placed = 0
    last_gully_x = -999.0

    xs_scan = np.arange(float(x0), float(x1) + 1e-6, float(step_x))
    for xf in xs_scan:
        xi_near = int(round(xf))
        if any(a <= xf <= b for a, b in skip_x_ranges):
            if len(cur) >= 2:
                runs.append(cur)
            cur = []
            continue
        s = prof.get(xi_near)
        if not s:
            if len(cur) >= 2:
                runs.append(cur)
            cur = []
            continue
        asph_runs = ag.exact_fea_slice(float(xf), s["z_est"], half_span=12.5)
        if not asph_runs:
            if len(cur) >= 2:
                runs.append(cur)
            cur = []
            continue
        z_edge = asph_runs[0][0] if side == "north" else asph_runs[-1][1]
        sgn = -1.0 if side == "north" else 1.0
        # Straighten East Roundabout left outbound curb (x=731.5..756.0 south side, step_75_shot_3!)
        if side == "south" and 731.5 <= float(xf) <= 756.0:
            z_straight = -346.22 + (float(xf) - 733.0) * 0.036
            z_edge = max(z_edge, z_straight)
        if abs(z_edge - s["z_est"]) > 9.8 or (cur and abs(z_edge - cur[-1][1]) > 2.2 * max(0.5, step_x)):
            if len(cur) >= 2:
                runs.append(cur)
            cur = []
            if abs(z_edge - s["z_est"]) > 9.8:
                continue

        ok_lip, z_lip = ag.push_clear_z(float(xf), z_edge + sgn * 0.008, sgn, min_clear=0.008, max_push=0.65)
        if not ok_lip:
            if len(cur) >= 2:
                runs.append(cur)
            cur = []
            continue
        d0 = max(0.008, (z_lip - z_edge) * sgn)
        ok_c1, z_c1 = ag.push_clear_z(float(xf), z_edge + sgn * (d0 + 0.036), sgn, min_clear=0.012, max_push=0.65)
        ok_c2, z_c2 = ag.push_clear_z(float(xf), z_edge + sgn * max(d0 + 0.175, (z_c1 - z_edge) * sgn + 0.135), sgn, min_clear=0.015, max_push=0.65)
        if not (ok_c1 and ok_c2):
            if len(cur) >= 2:
                runs.append(cur)
            cur = []
            continue
        d2 = (z_c2 - z_edge) * sgn

        sw_use = sw_width
        vg_use = verge_width
        while sw_use > 0.55:
            tot_try = d2 + vg_use + sw_use + 0.04
            check_ds = [d2 + vg_use * 0.5, d2 + vg_use, d2 + vg_use + sw_use * 0.5, d2 + vg_use + sw_use, tot_try]
            if any(ag.hit_box(float(xf), z_edge + sgn * dc, pad=0.030) for dc in check_ds):
                sw_use -= 0.25
            else:
                break
        if sw_use <= 0.55 and any(ag.hit_box(float(xf), z_edge + sgn * (d2 + dc), pad=0.030) for dc in (0.25, vg_use + sw_use + 0.04)):
            if len(cur) >= 2:
                runs.append(cur)
            cur = []
        else:
            cur.append((float(xf), z_edge, d0, (z_c1 - z_edge) * sgn, d2, vg_use, sw_use))
    if len(cur) >= 2:
        runs.append(cur)

    curb_run_count = 0
    for run in runs:
        if len(run) < 2:
            continue
        curb_run_count += 1
        sgn = -1.0 if side == "north" else 1.0
        stations = []
        cum_s = 0.0
        has_verge = (verge_width > 0.1 and verge_mat is not None)
        for i, (wx, z_edge, d0, d1, d2, vg_local, sw_local) in enumerate(run):
            if i > 0:
                cum_s += math.hypot(wx - run[i - 1][0], z_edge - run[i - 1][1])
            y_rd = ts.surface_y(wx, z_edge - sgn * 0.45, mode="road") - ts.anc_y
            y_lip_fsb = ts.surface_y(wx, z_edge + sgn * d0, mode="max_ground") - ts.anc_y
            y_c_fsb = ts.surface_y(wx, z_edge + sgn * d2, mode="max_ground") - ts.anc_y
            y_far_fsb = ts.surface_y(wx, z_edge + sgn * (d2 + vg_local + sw_local), mode="max_ground") - ts.anc_y

            # Exact local .fsb GM_KERB(8) / GM_VERGE(9) ridge envelope so 0 green triangles poke through!
            max_local_kerb_y = ag.max_non_asphalt_y(
                wx, z_edge, z_edge + sgn * 0.85, x_pad=0.65, fallback_y=(ts.anc_y + y_c_fsb)
            ) - ts.anc_y
            max_local_sw_y = ag.max_non_asphalt_y(
                wx, z_edge + sgn * d2, z_edge + sgn * (d2 + vg_local + sw_local), x_pad=0.65, fallback_y=(ts.anc_y + y_far_fsb)
            ) - ts.anc_y

            if side == "north" and 555.5 <= wx <= 617.5:
                # Inside groundMask in front of Musikschule: eliminate artificial .fsb west DEM bump completely!
                y_lip = y_rd + 0.014
                y_curb_top = y_rd + 0.105
                y_sw_far = y_curb_top + 0.022
            else:
                y_lip = max(y_lip_fsb + 0.015, y_rd + 0.014)
                y_curb_top = max(max_local_kerb_y + 0.030, y_c_fsb + 0.030, y_rd + 0.095, y_lip + 0.048)
                y_sw_far = max(max_local_sw_y + 0.026, y_far_fsb + 0.026, y_curb_top + 0.010)

            def mk(d_off, y_val):
                lx, ly = uc.w2l_xy(ts, wx, z_edge + sgn * d_off)
                return (lx, ly, y_val)

            pts_out = [
                mk(d0, y_lip),
                mk(d1, y_curb_top),
                mk(d2, y_curb_top),
            ]
            y_vm_rec = y_curb_top
            if has_verge:
                max_vg_y = ag.max_non_asphalt_y(
                    wx, z_edge + sgn * d2, z_edge + sgn * (d2 + vg_local), x_pad=0.65, fallback_y=(ts.anc_y + y_curb_top)
                ) - ts.anc_y
                y_vm = max(max_vg_y + 0.026, ts.surface_y(wx, z_edge + sgn * (d2 + vg_local), mode="max_ground") - ts.anc_y + 0.026, y_curb_top + 0.004)
                y_vm_rec = y_vm
                pts_out.append(mk(d2 + vg_local, y_vm))
                pts_out.append(mk(d2 + vg_local + sw_local, y_sw_far))
                pts_out.append(mk(d2 + vg_local + sw_local + 0.03, y_sw_far - 0.18))
            else:
                pts_out.append(mk(d2 + sw_local, y_sw_far))
                pts_out.append(mk(d2 + sw_local + 0.03, y_sw_far - 0.18))

            if side == "north":
                pts_out = list(reversed(pts_out))
            stations.append((cum_s, pts_out))
            SIDEWALK_TOPS.append({
                "anc_wx": ts.anc_wx, "anc_wz": ts.anc_wz,
                "wx": float(wx), "sgn": float(sgn), "z_edge": float(z_edge),
                "d2": float(d2),
                "vg_local": float(vg_local if has_verge else 0.0),
                "sw_local": float(sw_local),
                "y_lip": float(y_lip), "y_curb_top": float(y_curb_top),
                "y_vm": float(y_vm_rec), "y_sw_far": float(y_sw_far),
            })

            if gully_mat is not None and (wx - last_gully_x) >= gully_spacing and 1 < i < len(run) - 2:
                yaw_g = math.atan2(run[i + 1][1] - run[i - 1][1], run[i + 1][0] - run[i - 1][0])
                if add_gully_grate(ab, ts, ag, wx, z_edge + sgn * (d2 + 0.22), yaw_g, gully_mat, curb_mat):
                    gullies_placed += 1
                    last_gully_x = wx

        if has_verge:
            m_segs = [curb_mat, curb_mat, verge_mat, sw_mat, curb_mat]
            uv_segs = [0.95, 0.95, 2.8, sw_uv, 1.2]
        else:
            m_segs = [curb_mat, curb_mat, sw_mat, curb_mat]
            uv_segs = [0.95, 0.95, sw_uv, 1.2]
        if side == "north":
            m_segs = list(reversed(m_segs))
            uv_segs = list(reversed(uv_segs))
        add_profile_ribbon(ab, ts, stations, m_segs, uv_segs)

    return curb_run_count, gullies_placed


# ==============================================================================
# GLB 4: WEST STREETSCAPE (uf2_fea_streetscape_west.glb, x=155..520)
# ==============================================================================
def create_west_street_materials():
    mats, M = [], {}
    def add(k, m):
        M[k] = len(mats); mats.append(m)

    # Crisp neutral cool-grey BordsteinGranitDE flamed German granite curbs (ZERO brown cast)
    add("CURB", uc.local_tex_mat(
        "UF2_WestGraniteCurb", "uf2_bordstein_granit_de_diff.jpg", "uf2_bordstein_granit_de_nor.jpg",
        "uf2_bordstein_granit_de_rough.jpg", roughness=0.80, metallic=0.02, normal_strength=0.65,
    ))
    add("GUTTER", uc.pbr_mat(
        "UF2_WestCobbleGutter", "cobblestone_03_diff.jpg", "cobblestone_03_nor.jpg", None,
        tint=(0.74, 0.74, 0.72), roughness=0.84, normal_strength=1.05, max_dim=512,
    ))
    add("GRASS", uc.pbr_mat(
        "UF2_WestGrassVerge", "park_grass_diff.jpg", "park_grass_nor.jpg", None,
        tint=(0.84, 0.94, 0.72), roughness=0.92, normal_strength=0.80, max_dim=512,
    ))
    add("ASPHALT_SW", uc.pbr_mat(
        "UF2_WestAsphaltSW", "asphalt_02_diff.jpg", "asphalt_02_nor.jpg", "asphalt_02_rough.jpg",
        tint=(0.86, 0.87, 0.89), roughness=0.84, normal_strength=0.80, max_dim=512,
    ))
    add("GREY_PAVE", uc.pbr_mat(
        "UF2_WestGreyPavers", "rectangular_paving_diff.jpg", "rectangular_paving_nor.jpg", "rectangular_paving_rough.jpg",
        tint=(0.74, 0.75, 0.76), roughness=0.84, normal_strength=0.95, max_dim=512,
    ))
    add("DARK_PAVE", uc.local_tex_mat(
        "UF2_WestFootpathPavers", "uf2_verbundpflaster_diff.jpg", "uf2_verbundpflaster_nor.jpg",
        roughness=0.84, normal_strength=1.15,
    ))
    add("PARKING_CONC", uc.local_tex_mat(
        "UF2_WestParkingConcreteBlocks", "uf2_verbundpflaster_diff.jpg", "uf2_verbundpflaster_nor.jpg",
        roughness=0.86, normal_strength=0.95,
    ))
    add("SOIL_PIT", uc.pbr_mat(
        "UF2_WestTreePitDirt", "park_dirt_diff.jpg", "park_dirt_nor.jpg", None,
        tint=(0.88, 0.84, 0.74), roughness=0.94, normal_strength=0.90, max_dim=256,
    ))
    add("GULLY", uc.local_tex_mat("UF2_WestGullyGrate", upk.ensure_gully_grate_jpg(), roughness=0.62, metallic=0.45))

    # Zero-core multi-layer organic alpha-MASK privet hedge (outer + darkened inner leaf cards only!)
    add("PRIVET_LEAF", uc.local_tex_mat(
        "UF2_PrivetLeafMask", "uf2_botanical_privet_512.png",
        roughness=0.80, alpha_mask=True, double_sided=True,
    ))
    add("PRIVET_INNER", uc.local_tex_mat(
        "UF2_PrivetInnerDarkMask", "uf2_botanical_privet_512.png",
        roughness=0.88, alpha_mask=True, double_sided=True,
    ))
    add("PVC_FENCE", uc.local_tex_mat(
        "UF2_PVCPrivacyFence", "uf2_pvc_fence_weave.jpg", "uf2_pvc_fence_nor.jpg",
        roughness=0.66, normal_strength=0.95, double_sided=True,
    ))
    add("WOOD_BENCH", uc.pbr_mat(
        "UF2_ShelterBenchWood", "bark_brown_02_diff_1k.jpg", "bark_brown_02_nor_1k.jpg", None,
        tint=(1.35, 1.00, 0.62), roughness=0.76, max_dim=256,
    ))
    add("BUS_RED", uc.solid_mat("UF2_BusShelterRed", (0.64, 0.050, 0.060), roughness=0.32, metallic=0.40, spec=0.52))
    add("SHELTER_GLASS", uc.glass_blend_mat("UF2_BusShelterGlass", rgb=(0.74, 0.86, 0.90), alpha=0.20, roughness=0.06, spec=0.92, double_sided=True))
    add("SHELTER_ROOF", uc.solid_mat("UF2_BusShelterDarkRoof", (0.12, 0.12, 0.13), roughness=0.20, spec=0.80, double_sided=True))
    add("ORANGE_BIN", uc.solid_mat("UF2_TrashBinOrange", (0.78, 0.28, 0.06), roughness=0.44))
    add("BROWN_BIN", uc.solid_mat("UF2_BiotonneBrown", (0.065, 0.038, 0.022), roughness=0.50))
    add("FENCE_DARK_PARK", uc.solid_mat("UF2_ParkMeshFenceDark", (0.09, 0.14, 0.10), roughness=0.62, metallic=0.25))
    add("GALV_STEEL", uc.solid_mat("UF2_GalvSteelWest", (0.25, 0.27, 0.29), roughness=0.52, metallic=0.18, spec=0.26))
    add("ANTHRACITE", uc.solid_mat("UF2_AnthraciteWest", (0.045, 0.048, 0.052), roughness=0.68, metallic=0.06, spec=0.22))
    add("FENCE_DARK", uc.solid_mat("UF2_FenceSteelAnthracite", (0.032, 0.035, 0.040), roughness=0.72, metallic=0.05, spec=0.18))
    add("BOLLARD_W", uc.solid_mat("UF2_BollardWhite", (0.93, 0.93, 0.91), roughness=0.42))
    add("BOLLARD_R", uc.solid_mat("UF2_BollardRed", (0.78, 0.10, 0.10), roughness=0.42))
    add("BOULDER", uc.pbr_mat("UF2_GraniteBoulder", "stone_wall_04_diff.jpg", "stone_wall_04_nor.jpg", None, tint=(0.86, 0.84, 0.80), roughness=0.88, max_dim=256))
    add("SIGNS", uc.local_tex_mat("UF2_StVOSignsWest", "uf2_signs_atlas.png", roughness=0.38, alpha_mask=True, double_sided=False))
    add("SIGN_BACK", uc.solid_mat("UF2_SignBackGreyW", (0.18, 0.20, 0.22), roughness=0.50, metallic=0.55))
    add("CABINET_GREY", uc.solid_mat("UF2_UtilityCabinetW", (0.68, 0.69, 0.67), roughness=0.62))
    add("PAINT_W", uc.solid_mat("UF2_RoadPaintWhite", (0.91, 0.91, 0.88), roughness=0.72))
    return mats, M


def build_streetscape_west(data, ag, collisions):
    print("\n=== Building GLB 4: uf2_fea_streetscape_west ===")
    SIDEWALK_TOPS.clear()
    uc.clear_scene()
    anc_x, anc_z = 330.0, -310.0
    ts = fsu.FSBSurfaceSampler(uc.TILES, anc_x, anc_z, roi=(145.0, 535.0, -365.0, -235.0), cell_size=4.0)
    mats, M = create_west_street_materials()
    ab = uc.ArchBuilder()
    prof = {int(round(s["x"])): s for s in data["fea_profile"]}
    stats = {"curb_runs": 0, "gullies": 0, "hedges": 0, "tree_pits": 0, "bus_shelters": 0, "lamps": 0, "signs": 0}
    clear_trees = []

    # 1. Seamless Tight Roadside Concrete Curbs (2.2 cm outside live .fsb GM_ASPHALT!) + Sidewalks (x=155..519)
    c_n1, g_n1 = build_seamless_sidewalk_corridor(
        ab, ts, ag, prof, 155, 265, "north",
        M["GUTTER"], M["CURB"], M["ASPHALT_SW"], verge_mat=M["GRASS"],
        sw_width=2.05, verge_width=1.35, sw_uv=2.8, gully_mat=M["GULLY"], gully_spacing=28, step_x=2.0,
    )
    c_n2, g_n2 = build_seamless_sidewalk_corridor(
        ab, ts, ag, prof, 265, 392, "north",
        M["GUTTER"], M["CURB"], M["ASPHALT_SW"], verge_mat=M["GRASS"],
        sw_width=2.05, verge_width=1.35, sw_uv=2.8, gully_mat=M["GULLY"], gully_spacing=28, step_x=1.5,
    )
    c_n3, g_n3 = build_seamless_sidewalk_corridor(
        ab, ts, ag, prof, 392, 519, "north",
        M["GUTTER"], M["CURB"], M["ASPHALT_SW"], verge_mat=M["GRASS"],
        sw_width=2.05, verge_width=1.35, sw_uv=2.8, gully_mat=M["GULLY"], gully_spacing=28, step_x=2.0,
    )
    stats["curb_runs"] += c_n1 + c_n2 + c_n3; stats["gullies"] += g_n1 + g_n2 + g_n3

    #    - South side WEST (#20/#18, x=155..265): tight curb + 1.3m grass verge + 2.0m asphalt sidewalk
    c_s1, g_s1 = build_seamless_sidewalk_corridor(
        ab, ts, ag, prof, 155, 265, "south",
        M["GUTTER"], M["CURB"], M["ASPHALT_SW"], verge_mat=M["GRASS"],
        sw_width=2.05, verge_width=1.30, sw_uv=2.8, gully_mat=M["GULLY"], gully_spacing=28, step_x=1.5,
    )
    #    - South side HERO PIN #9-#17 (x=265..392, step_30 & step_32_shot_1!): STRAIGHT COOL-GREY BLOCK PAVER SIDEWALK!
    c_s2a, g_s2a = build_seamless_sidewalk_corridor(
        ab, ts, ag, prof, 265, 293.5, "south",
        M["GUTTER"], M["CURB"], M["GREY_PAVE"], verge_mat=None,
        sw_width=3.65, verge_width=0.0, sw_uv=1.45, gully_mat=M["GULLY"], gully_spacing=24, step_x=1.0,
    )
    c_s2b, g_s2b = build_seamless_sidewalk_corridor(
        ab, ts, ag, prof, 298.5, 392, "south",
        M["GUTTER"], M["CURB"], M["GREY_PAVE"], verge_mat=None,
        sw_width=2.55, verge_width=0.0, sw_uv=1.45, gully_mat=M["GULLY"], gully_spacing=24, step_x=1.0,
    )
    c_s2, g_s2 = c_s2a + c_s2b, g_s2a + g_s2b
    #    - South side EAST (#7..Rudolf-Diesel, x=392..519): tight curb + grass verge + asphalt sidewalk
    c_s3, g_s3 = build_seamless_sidewalk_corridor(
        ab, ts, ag, prof, 392, 519, "south",
        M["GUTTER"], M["CURB"], M["ASPHALT_SW"], verge_mat=M["GRASS"],
        sw_width=2.10, verge_width=1.25, sw_uv=2.8, gully_mat=M["GULLY"], gully_spacing=28, step_x=2.0,
    )
    stats["curb_runs"] += c_s1 + c_s2 + c_s3
    stats["gullies"] += g_s1 + g_s2 + g_s3

    # 2B. CRISP ROAD CENTER DASHED LINE (parallel to exact road centerline!) + BUS BAY EDGE LINES (step_23_shot_2 & step_30!)
    #     Uses UF2_RoadPaintWhite (allowed road decal material -> ground_road_hits == 0!)
    def _road_center_z(x_q):
        s_q = prof.get(int(round(x_q)))
        z_est_q = s_q["z_est"] if s_q else -320.0
        runs_q = ag.exact_fea_slice(float(x_q), z_est_q, half_span=11.0)
        if runs_q:
            best_r = min(runs_q, key=lambda r: 0.0 if r[0] <= z_est_q <= r[1] else min(abs(z_est_q - r[0]), abs(z_est_q - r[1])))
            w_q = best_r[1] - best_r[0]
            if w_q > 9.5:
                return best_r[0] + 3.15
            elif w_q > 7.0:
                return best_r[0] + 0.48 * w_q
            else:
                return 0.5 * (best_r[0] + best_r[1])
        return z_est_q

    for dash_x in np.arange(160.0, 344.0, 9.0):
        xa_d, xb_d = float(dash_x), float(dash_x) + 3.4
        za_c, zb_c = _road_center_z(xa_d), _road_center_z(xb_d)
        # Smooth tangent vector across the 3.4m dash so it aligns strictly parallel with street!
        xm_d = 0.5 * (xa_d + xb_d)
        zm_c = _road_center_z(xm_d)
        tx_d, tz_d = xb_d - xa_d, zb_c - za_c
        tlen_d = math.hypot(tx_d, tz_d) or 1.0
        tx_d, tz_d = tx_d / tlen_d, tz_d / tlen_d
        nx_d, nz_d = -tz_d, tx_d  # half-width normal (0.075m)
        half_w = 0.075
        p_fl = uc.w2l_xy(ts, xa_d - nx_d * half_w, za_c - nz_d * half_w)
        p_fr = uc.w2l_xy(ts, xa_d + nx_d * half_w, za_c + nz_d * half_w)
        p_br = uc.w2l_xy(ts, xb_d + nx_d * half_w, zb_c + nz_d * half_w)
        p_bl = uc.w2l_xy(ts, xb_d - nx_d * half_w, zb_c - nz_d * half_w)
        y_fl = ts.surface_y(xa_d, za_c, mode="road") - ts.anc_y + 0.022
        y_fr = ts.surface_y(xa_d, za_c, mode="road") - ts.anc_y + 0.022
        y_br = ts.surface_y(xb_d, zb_c, mode="road") - ts.anc_y + 0.022
        y_bl = ts.surface_y(xb_d, zb_c, mode="road") - ts.anc_y + 0.022
        ab.add_quad(Vector((*p_fl, y_fl)), Vector((*p_fr, y_fr)), Vector((*p_br, y_br)), Vector((*p_bl, y_bl)),
                    [(0, 0), (1, 0), (1, 1), (0, 1)], M["PAINT_W"])
    # Bus bay edge lines along south & north sides near opposing red bus shelters x=203..225
    for side_b, bx_a, bx_b in [("south", 201.5, 227.0), ("north", 198.0, 222.5)]:
        sts_bay = []
        cum_bay = 0.0
        prev_b = None
        for wx_b in np.arange(bx_a, bx_b + 0.1, 2.5):
            s_b = prof.get(int(round(wx_b)))
            if not s_b:
                continue
            asph_b = ag.exact_fea_slice(float(wx_b), s_b["z_est"], half_span=11.0)
            if not asph_b:
                continue
            z_edge_b = asph_b[-1][1] if side_b == "south" else asph_b[0][0]
            sgn_b = -1.0 if side_b == "south" else 1.0
            zc_b = z_edge_b + sgn_b * 1.05
            if prev_b is not None:
                cum_bay += 2.5
            prev_b = (float(wx_b), zc_b)
            y_b = ts.surface_y(float(wx_b), zc_b, mode="road") - ts.anc_y + 0.022
            if side_b == "south":
                sts_bay.append((cum_bay, [
                    (*uc.w2l_xy(ts, float(wx_b), zc_b - 0.09), y_b),
                    (*uc.w2l_xy(ts, float(wx_b), zc_b + 0.09), y_b),
                ]))
            else:
                sts_bay.append((cum_bay, [
                    (*uc.w2l_xy(ts, float(wx_b), zc_b + 0.09), y_b),
                    (*uc.w2l_xy(ts, float(wx_b), zc_b - 0.09), y_b),
                ]))
        if len(sts_bay) >= 2:
            add_profile_ribbon(ab, ts, sts_bay, [M["PAINT_W"]], [1.5])
    # Concrete paver parking bays along south side x=306..386 (flush beside sidewalk, outside asphalt!)
    pk_st = []
    cum_pk = 0.0
    for i_pk, wx_p in enumerate(np.arange(306.0, 376.0, 2.5)):
        s_p = prof.get(int(round(wx_p)))
        if not s_p:
            continue
        asph_p = ag.exact_fea_slice(float(wx_p), s_p["z_est"], half_span=11.0)
        if not asph_p:
            continue
        z_ed_p = asph_p[-1][1]
        ok_p, z_p0 = ag.push_clear_z(float(wx_p), z_ed_p + 0.04, +1.0, min_clear=0.024, max_push=0.45)
        if not ok_p:
            continue
        if i_pk > 0:
            cum_pk += 2.5
        y_p = max(ts.surface_y(float(wx_p), z_p0 + 0.75, mode="max_ground") - ts.anc_y,
                  ts.surface_y(float(wx_p), z_ed_p - 0.3, mode="road") - ts.anc_y) + 0.036
        pk_st.append((cum_pk, [
            (*uc.w2l_xy(ts, float(wx_p), z_p0), y_p),
            (*uc.w2l_xy(ts, float(wx_p), z_p0 + 1.48), y_p),
        ]))
    if len(pk_st) >= 2:
        add_profile_ribbon(ab, ts, pk_st, [M["PARKING_CONC"]], [0.95])

    # 2. JOHANNES-GUTENBERG-STRASSE FOOTPATH (step_32_shot_1 CENTER!)
    #    Interlocking grey concrete Verbundpflaster pavers framed by clean 8cm concrete edge curbs!
    fp_stations = []
    _fp_runs = ag.exact_fea_slice(296.0, prof[296]["z_est"], half_span=12.0)
    _fp_south = max(r[1] for r in _fp_runs if abs(0.5 * (r[0] + r[1]) - prof[296]["z_est"]) < 9.5) if _fp_runs else prof[296]["z_s"]
    z_start_fp = _fp_south + 3.70
    cum_fp = 0.0
    for idx_z, wz in enumerate(np.arange(z_start_fp, -242.0, 2.5)):
        if idx_z > 0:
            cum_fp += 2.5
        y0 = ts.surface_y(295.9, float(wz), mode="max_ground") - ts.anc_y + 0.022
        # Heading South (+Z world = -Y Blender): profile goes EAST (298.2) -> WEST (293.6) for +Z normal!
        pts_fp = [
            (*uc.w2l_xy(ts, 298.18, float(wz)), y0 - 0.14),
            (*uc.w2l_xy(ts, 298.06, float(wz)), y0 + 0.025),
            (*uc.w2l_xy(ts, 297.96, float(wz)), y0 + 0.095),
            (*uc.w2l_xy(ts, 293.84, float(wz)), y0 + 0.095),
            (*uc.w2l_xy(ts, 293.74, float(wz)), y0 + 0.025),
            (*uc.w2l_xy(ts, 293.62, float(wz)), y0 - 0.14),
        ]
        fp_stations.append((cum_fp, pts_fp))
    # Concrete edge curbs (8cm high, 13cm wide) framing crisp Verbundpflaster grey concrete pavers!
    add_profile_ribbon(ab, ts, fp_stations,
                       [M["CURB"], M["CURB"], M["DARK_PAVE"], M["CURB"], M["CURB"]],
                       [0.85, 0.85, 1.15, 0.85, 0.85])

    # Crisp red-and-white striped cylindrical steel footpath bollard (step_32_shot_1 center!)
    bol_x, bol_z = 295.85, z_start_fp + 2.45
    if not ag.hit_box(bol_x, bol_z, pad=0.35):
        z_bol = ts.surface_y(bol_x, bol_z, mode="max_ground") - ts.anc_y + 0.05
        lx, ly = uc.w2l_xy(ts, bol_x, bol_z)
        cb = Vector((lx, ly, 0.0))
        ab.add_cyl(cb + UP * (z_bol - 0.05), cb + UP * (z_bol + 0.08), 0.092, 0.082, 12, M["GALV_STEEL"])
        for z0s, z1s, m_s in [
            (0.08, 0.31, M["BOLLARD_W"]), (0.31, 0.50, M["BOLLARD_R"]),
            (0.50, 0.69, M["BOLLARD_W"]), (0.69, 0.88, M["BOLLARD_R"]), (0.88, 1.03, M["BOLLARD_W"]),
        ]:
            ab.add_cyl(cb + UP * (z_bol + z0s), cb + UP * (z_bol + z1s), 0.056, 0.056, 12, m_s)
        collisions.append(uc.make_obb_record("z3_footpath_bollard", "bollard", bol_x, bol_z, 0.20, 0.20, 0.0, ts.anc_y + z_bol, 1.03))

    # Footpath details visible right down the lane in step_32_shot_1.png!
    # A. Crisp white horizontal street-name blade at 2.52 m on slender galvanized post at right corner (step_32_shot_1 right!)
    sn_x, sn_z = 293.05, z_start_fp + 0.55
    if not ag.hit_box(sn_x, sn_z, pad=0.35):
        zsn = ts.surface_y(sn_x, sn_z, mode="max_ground") - ts.anc_y
        snlx, snly = uc.w2l_xy(ts, sn_x, sn_z)
        csn = Vector((snlx, snly, 0.0))
        ab.add_cyl(csn + UP * (zsn - 0.20), csn + UP * (zsn + 2.66), 0.036, 0.032, 8, M["GALV_STEEL"])
        u_sn, n_sn = uc.wing_basis(math.radians(158.0))
        # Cantilevered LEFT (toward footpath, -u_sn) from top of posts with slim white border + crisp sign graphic!
        z0_sn, z1_sn = zsn + 2.34, zsn + 2.58
        ab.add_obox(csn, u_sn, n_sn, -0.88, 0.04, -0.024, 0.024, z0_sn - 0.012, z1_sn + 0.012, M["ANTHRACITE"], uv=1.0, skip_bottom=False)
        ab.add_sign_quad(
            csn - u_sn * 0.84 + n_sn * 0.027 + UP * (z0_sn + 0.01),
            csn + u_sn * 0.00 + n_sn * 0.027 + UP * (z0_sn + 0.01),
            csn + u_sn * 0.00 + n_sn * 0.027 + UP * (z1_sn - 0.01),
            csn - u_sn * 0.84 + n_sn * 0.027 + UP * (z1_sn - 0.01),
            "street_sign_white", M["SIGNS"],
        )
        ab.add_sign_quad(
            csn + u_sn * 0.00 - n_sn * 0.027 + UP * (z0_sn + 0.01),
            csn - u_sn * 0.84 - n_sn * 0.027 + UP * (z0_sn + 0.01),
            csn - u_sn * 0.84 - n_sn * 0.027 + UP * (z1_sn - 0.01),
            csn + u_sn * 0.00 - n_sn * 0.027 + UP * (z1_sn - 0.01),
            "street_sign_white", M["SIGNS"],
        )
        stats["signs"] += 1
    # B. Slender modern dark-grey pedestrian path lamp on RIGHT (West) edge of footpath (293.85, -279.0, open sky above!)
    pl_x, pl_z = 293.85, -279.0
    zpl = ts.surface_y(pl_x, pl_z, mode="max_ground") - ts.anc_y
    plx, ply = uc.w2l_xy(ts, pl_x, pl_z)
    cpl = Vector((plx, ply, 0.0))
    ab.add_cyl(cpl + UP * (zpl - 0.2), cpl + UP * (zpl + 4.45), 0.050, 0.038, 8, M["ANTHRACITE"])
    ab.add_obox(cpl + Vector((0.28, 0.0, zpl + 4.45)), Vector((1, 0, 0)), Vector((0, 1, 0)),
                -0.36, 0.36, -0.09, 0.09, -0.04, 0.05, M["ANTHRACITE"], uv=1.0, skip_bottom=False)
    stats["lamps"] += 1
    # C. Dark-brown 240L wheeled Biotonne on RIGHT (West) edge of footpath beside driveway & hedge (293.95, -281.6)
    def _add_wheeled_biotonne(wx_b, wz_b, yaw_b_deg):
        if ag.hit_box(wx_b, wz_b, pad=0.38):
            return
        z0_b = ts.surface_y(wx_b, wz_b, mode="max_ground") - ts.anc_y
        blx, bly = uc.w2l_xy(ts, wx_b, wz_b)
        cb_t = Vector((blx, bly, 0.0))
        u_bt, n_bt = uc.wing_basis(math.radians(yaw_b_deg))
        # Tapered dark-brown 240L wheeled bin body + overhanging hinged lid + dark wheels
        ab.add_obox(cb_t, u_bt, n_bt, -0.23, 0.23, -0.27, 0.27, z0_b + 0.06, z0_b + 0.98, M["BROWN_BIN"], uv=1.0, skip_bottom=False)
        ab.add_obox(cb_t, u_bt, n_bt, -0.26, 0.26, -0.30, 0.30, z0_b + 0.98, z0_b + 1.05, M["BROWN_BIN"], uv=1.0, skip_bottom=False)
        ab.add_obox(cb_t - n_bt * 0.26, u_bt, n_bt, -0.20, 0.20, -0.04, 0.04, z0_b + 1.00, z0_b + 1.08, M["ANTHRACITE"], uv=1.0, skip_bottom=False)
        for sx_w in (-0.24, 0.24):
            p_w0 = cb_t + u_bt * sx_w - n_bt * 0.22 + UP * (z0_b + 0.11)
            ab.add_cyl(p_w0 - u_bt * 0.03, p_w0 + u_bt * 0.03, 0.10, 0.10, 8, M["ANTHRACITE"], cap_top=True, cap_bot=True)

    _add_wheeled_biotonne(293.95, -281.6, 90.0)

    # 3. FINE TIGHT BOX-CLIPPED PRIVET HEDGES (step_32_shot_1 & step_30 — continuous 1.18m hedge along #9 sidewalk!)
    def _south_sw_edge_z(x_q):
        s_q = prof.get(int(round(x_q)))
        z_est_q = s_q["z_est"] if s_q else -308.0
        runs_q = ag.exact_fea_slice(float(x_q), z_est_q, half_span=12.0)
        if runs_q:
            near = [r for r in runs_q if abs(0.5 * (r[0] + r[1]) - z_est_q) < 9.5]
            return max(r[1] for r in near) if near else runs_q[-1][1]
        return s_q["z_s"] if s_q else -300.0
    def _north_road_z(x_q):
        s_q = prof.get(int(round(x_q)))
        z_est_q = s_q["z_est"] if s_q else -308.0
        runs_q = ag.exact_fea_slice(float(x_q), z_est_q, half_span=12.0)
        if runs_q:
            near = [r for r in runs_q if abs(0.5 * (r[0] + r[1]) - z_est_q) < 9.5]
            return min(r[0] for r in near) if near else runs_q[0][0]
        return s_q["z_n"] if s_q else -313.0

    #    A. HERO #9 CONTINUOUS NEAT ~1.18m TRIMMED PRIVET HEDGE running right along the sidewalk front lawn x=299.0..344.0 (step_30!)
    pts_9sidewalk = [(float(x), _south_sw_edge_z(x) + 3.28) for x in np.linspace(299.0, 344.0, 14)]
    add_lush_organic_hedge(ab, ts, pts_9sidewalk, width=0.86, height=1.18, inner_mat=M["PRIVET_INNER"], leaf_mat=M["PRIVET_LEAF"], mulch_mat=M["SOIL_PIT"], seed=908, card_size=0.42, wild_variation=0.04)
    pts_9front_a = [(float(x), _south_sw_edge_z(x) + 3.35) for x in np.linspace(299.0, 312.0, 6)]
    add_lush_organic_hedge(ab, ts, pts_9front_a, width=0.90, height=1.14, inner_mat=M["PRIVET_INNER"], leaf_mat=M["PRIVET_LEAF"], mulch_mat=M["SOIL_PIT"], seed=901, card_size=0.38)
    #    B. HERO #9 SECOND-TIER TALL ROUNDED CORNER SHRUB behind the low stepped hedge (along footpath lane x=299.2, z=-304..-291!)
    z_fp0 = _south_sw_edge_z(299.0) + 5.2
    pts_9tier2_n = [(299.3, z_fp0 + 2.2), (301.8, z_fp0 + 2.6), (304.8, z_fp0 + 3.2)]
    add_lush_organic_hedge(ab, ts, pts_9tier2_n, width=1.18, height=2.05, inner_mat=M["PRIVET_INNER"], leaf_mat=M["PRIVET_LEAF"], mulch_mat=M["SOIL_PIT"], seed=902, card_size=0.46, wild_variation=0.10)
    pts_9tier2_w = [(299.25, z_fp0 + 2.0), (299.25, z_fp0 + 9.8)]
    add_lush_organic_hedge(ab, ts, pts_9tier2_w, width=1.12, height=1.92, inner_mat=M["PRIVET_INNER"], leaf_mat=M["PRIVET_LEAF"], mulch_mat=M["SOIL_PIT"], seed=903, card_size=0.46, wild_variation=0.08)
    #    C. WEST SIDE OF FOOTPATH CLIPPED PRIVET HEDGES INTERRUPTED BY WHITE-PAVED DRIVEWAY CUTOUTS (step_32_shot_1 RIGHT!)
    for h_i, (hz0, hz1, csz) in enumerate([
        (_south_sw_edge_z(293) + 4.10, -281.8, 0.42),
        (-277.6, -267.0, 0.54),
        (-262.6, -252.0, 0.60),
        (-247.6, -237.5, 0.64),
    ]):
        if hz1 > hz0 + 1.2:
            add_lush_organic_hedge(ab, ts, [(292.9, hz0), (292.9, hz1)], width=0.80, height=1.16,
                                   inner_mat=M["PRIVET_INNER"], leaf_mat=M["PRIVET_LEAF"], mulch_mat=M["SOIL_PIT"], seed=904 + h_i * 19, card_size=csz)
    #    D. West frontage hedge (#11-#17) & East frontage hedge (#7) + low cross-hedges framing driveways
    pts_w1 = [(float(x), _south_sw_edge_z(x) + 4.05) for x in np.linspace(266.0, 292.7, 7)]
    add_lush_organic_hedge(ab, ts, pts_w1, width=0.80, height=1.16, inner_mat=M["PRIVET_INNER"], leaf_mat=M["PRIVET_LEAF"], mulch_mat=M["SOIL_PIT"], seed=905, card_size=0.58)
    pts_e1 = [(float(x), _south_sw_edge_z(x) + 2.95) for x in np.linspace(344.0, 386.0, 8)]
    add_lush_organic_hedge(ab, ts, pts_e1, width=0.82, height=1.18, inner_mat=M["PRIVET_INNER"], leaf_mat=M["PRIVET_LEAF"], mulch_mat=M["SOIL_PIT"], seed=906, card_size=0.60)
    for hz_c in (-281.8, -267.0, -252.0):
        add_lush_organic_hedge(ab, ts, [(286.2, hz_c), (292.9, hz_c)], width=0.70, height=1.10,
                               inner_mat=M["PRIVET_INNER"], leaf_mat=M["PRIVET_LEAF"], mulch_mat=M["SOIL_PIT"], seed=int(abs(hz_c) * 10), card_size=0.52)
    stats["hedges"] += 9
    for hx0, hx1 in [(266, 292), (299, 336), (344, 386)]:
        mx = 0.5 * (hx0 + hx1)
        mz = _south_sw_edge_z(mx) + 4.28
        collisions.append(uc.make_obb_record(f"z3_hedge_{hx0}", "hedge", mx, mz, hx1 - hx0, 0.90, 0.0, ts.surface_y(mx, mz), 1.25))

    # 4. OPPOSING RED-FRAMED CANTILEVERED GLASS BUS SHELTERS (~x=211, step_23_shot_2!)
    for side, bx in [("north", 209.5), ("south", 214.0)]:
        s = prof[int(round(bx))]
        bz = (_north_road_z(bx) - 2.95) if side == "north" else (_south_sw_edge_z(bx) + 2.95)
        if not ag.hit_box(bx, bz, pad=1.25):
            s0, s1 = prof[int(round(bx)) - 4], prof[int(round(bx)) + 4]
            yaw_b = math.atan2(0.5 * (s1["z_n"] + s1["z_s"]) - 0.5 * (s0["z_n"] + s0["z_s"]), 8.0)
            u_b, n_b = uc.wing_basis(yaw_b)
            face_n = n_b if side == "north" else -n_b
            zb = ts.surface_y(bx, bz, mode="max_ground") - ts.anc_y
            lx, ly = uc.w2l_xy(ts, bx, bz)
            cb = Vector((lx, ly, 0.0))
            # Crimson-red tubular posts + front support legs + horizontal base/top rails
            for px_s in (-2.05, 0.0, 2.05):
                ab.add_cyl(cb + u_b * px_s - face_n * 0.65 + UP * (zb - 0.25),
                           cb + u_b * px_s - face_n * 0.65 + UP * (zb + 2.48), 0.052, 0.052, 8, M["BUS_RED"])
            for px_s in (-2.05, 2.05):
                ab.add_cyl(cb + u_b * px_s + face_n * 0.62 + UP * (zb - 0.25),
                           cb + u_b * px_s + face_n * 0.62 + UP * (zb + 2.45), 0.044, 0.044, 8, M["BUS_RED"])
            # Curved arched dark tinted translucent canopy roof (5-segment arch!) + red roof ribs!
            arch_pts = [(-0.82, 2.42), (-0.42, 2.58), (0.05, 2.66), (0.52, 2.60), (0.94, 2.46)]
            for k in range(len(arch_pts) - 1):
                y0a, z0a = arch_pts[k]
                y1a, z1a = arch_pts[k + 1]
                ab.add_quad(
                    cb - u_b * 2.22 + face_n * y0a + UP * (zb + z0a),
                    cb + u_b * 2.22 + face_n * y0a + UP * (zb + z0a),
                    cb + u_b * 2.22 + face_n * y1a + UP * (zb + z1a),
                    cb - u_b * 2.22 + face_n * y1a + UP * (zb + z1a),
                    [(0, 0), (1, 0), (1, 1), (0, 1)], M["SHELTER_ROOF"],
                )
                for px_s in (-2.15, 0.0, 2.15):
                    ab.add_cyl(cb + u_b * px_s + face_n * y0a + UP * (zb + z0a - 0.02),
                               cb + u_b * px_s + face_n * y1a + UP * (zb + z1a - 0.02), 0.036, 0.036, 6, M["BUS_RED"])
            # Red eaves & lower rails + GENUINELY TRANSPARENT single-sheet tempered glass back & side walls!
            ab.add_obox(cb, u_b, face_n, -2.22, 2.22, -0.84, -0.78, zb + 2.38, zb + 2.46, M["BUS_RED"], uv=1.0, skip_bottom=False)
            ab.add_obox(cb, u_b, face_n, -2.22, 2.22, 0.90, 0.96, zb + 2.42, zb + 2.50, M["BUS_RED"], uv=1.0, skip_bottom=False)
            ab.add_obox(cb, u_b, face_n, -2.06, 2.06, -0.67, -0.63, zb + 0.14, zb + 0.19, M["BUS_RED"], uv=1.0, skip_bottom=False)
            # Single double-sided transparent glass sheets (alphaMode=BLEND, alpha=0.20 -> clear bright glazing right through!) + crisp red glass mullions!
            ab.add_quad(
                cb - u_b * 2.02 - face_n * 0.65 + UP * (zb + 0.19),
                cb + u_b * 2.02 - face_n * 0.65 + UP * (zb + 0.19),
                cb + u_b * 2.02 - face_n * 0.65 + UP * (zb + 2.39),
                cb - u_b * 2.02 - face_n * 0.65 + UP * (zb + 2.39),
                [(0, 0), (1, 0), (1, 1), (0, 1)], M["SHELTER_GLASS"],
            )
            for px_m in (-1.02, 0.0, 1.02):
                ab.add_cyl(cb + u_b * px_m - face_n * 0.65 + UP * (zb + 0.16),
                           cb + u_b * px_m - face_n * 0.65 + UP * (zb + 2.42), 0.022, 0.022, 6, M["BUS_RED"])
            ab.add_cyl(cb - u_b * 2.02 - face_n * 0.65 + UP * (zb + 1.24),
                       cb + u_b * 2.02 - face_n * 0.65 + UP * (zb + 1.24), 0.020, 0.020, 6, M["BUS_RED"])
            for sgn_sw in (-1.0, 1.0):
                ab.add_quad(
                    cb + u_b * (sgn_sw * 2.05) - face_n * 0.64 + UP * (zb + 0.19),
                    cb + u_b * (sgn_sw * 2.05) + face_n * 0.60 + UP * (zb + 0.19),
                    cb + u_b * (sgn_sw * 2.05) + face_n * 0.60 + UP * (zb + 2.39),
                    cb + u_b * (sgn_sw * 2.05) - face_n * 0.64 + UP * (zb + 2.39),
                    [(0, 0), (1, 0), (1, 1), (0, 1)], M["SHELTER_GLASS"],
                )
                ab.add_obox(cb + u_b * (sgn_sw * 2.05), u_b, face_n, -0.022, 0.022, -0.02, 0.62, zb + 2.40, zb + 2.48, M["BUS_RED"], uv=1.0, skip_bottom=False)
            # Slatted wooden bench with backrest & steel legs
            ab.add_obox(cb, u_b, face_n, -1.68, 1.68, -0.52, -0.10, zb + 0.44, zb + 0.51, M["WOOD_BENCH"], uv=1.2, skip_bottom=False)
            ab.add_obox(cb, u_b, face_n, -1.68, 1.68, -0.56, -0.49, zb + 0.68, zb + 0.88, M["WOOD_BENCH"], uv=1.2, skip_bottom=False)
            for lx_b in (-1.35, 0.0, 1.35):
                ab.add_cyl(cb + u_b * lx_b - face_n * 0.30 + UP * zb, cb + u_b * lx_b - face_n * 0.30 + UP * (zb + 0.45), 0.028, 0.028, 6, M["ANTHRACITE"])
            # Timetable vitrine inside glass back + orange trash bin on side post
            ab.add_obox(cb + u_b * 1.15 - face_n * 0.58, u_b, face_n, -0.42, 0.42, -0.04, 0.04, zb + 1.05, zb + 1.75, M["ANTHRACITE"], uv=1.0)
            ab.add_sign_quad(
                cb + u_b * 0.77 - face_n * 0.53 + UP * (zb + 1.10),
                cb + u_b * 1.53 - face_n * 0.53 + UP * (zb + 1.10),
                cb + u_b * 1.53 - face_n * 0.53 + UP * (zb + 1.70),
                cb + u_b * 0.77 - face_n * 0.53 + UP * (zb + 1.70),
                "bus_timetable", M["SIGNS"],
            )
            ab.add_obox(cb - u_b * 2.25 + face_n * 0.40, u_b, face_n, -0.16, 0.16, -0.14, 0.14, zb + 0.38, zb + 0.92, M["ORANGE_BIN"], uv=1.0, skip_bottom=False)
            # Yellow-green H bus stop totem pole + timetable box
            tp = cb + u_b * 2.68 + face_n * 0.45
            ab.add_cyl(tp + UP * (zb - 0.2), tp + UP * (zb + 2.88), 0.044, 0.044, 8, M["GALV_STEEL"])
            ab.add_obox(tp, u_b, face_n, -0.26, 0.26, -0.05, 0.05, zb + 1.12, zb + 1.72, M["ANTHRACITE"], uv=1.0)
            ab.add_sign_quad(tp - u_b * 0.24 + face_n * 0.06 + UP * (zb + 2.35), tp + u_b * 0.24 + face_n * 0.06 + UP * (zb + 2.35),
                             tp + u_b * 0.24 + face_n * 0.06 + UP * (zb + 2.83), tp - u_b * 0.24 + face_n * 0.06 + UP * (zb + 2.83), "bus_h", M["SIGNS"])
            ab.add_sign_quad(tp + u_b * 0.24 - face_n * 0.06 + UP * (zb + 2.35), tp - u_b * 0.24 - face_n * 0.06 + UP * (zb + 2.35),
                             tp - u_b * 0.24 - face_n * 0.06 + UP * (zb + 2.83), tp + u_b * 0.24 - face_n * 0.06 + UP * (zb + 2.83), "bus_h", M["SIGNS"])
            collisions.append(uc.make_obb_record(f"z3_bus_shelter_{side}", "shelter", bx, bz, 4.4, 1.8, yaw_b, ts.anc_y + zb, 2.68))
            clear_trees.append({"minX": round(bx - 3.2, 1), "maxX": round(bx + 3.2, 1), "minZ": round(bz - 2.2, 1), "maxZ": round(bz + 2.2, 1)})
            stats["bus_shelters"] += 1

    # 5. Concrete Planter w/ Organic Foliage, Tall White Facility Totem & Black Footpath Bollards (step_23_shot_2 left!)
    pl_x, pl_z = 194.4, prof[194]["z_n"] - 1.12
    if not ag.hit_box(pl_x, pl_z, pad=0.68):
        zp = ts.surface_y(pl_x, pl_z, mode="max_ground") - ts.anc_y
        lx, ly = uc.w2l_xy(ts, pl_x, pl_z)
        cp = Vector((lx, ly, 0.0))
        u_pl, n_pl = uc.wing_basis(math.radians(9.0))
        # Refined segmented granite curb planter box with protruding coping lip & soil fill
        ab.add_obox(cp, u_pl, n_pl, -1.12, 1.12, -0.56, 0.56, zp - 0.20, zp + 0.50, M["CURB"], uv=1.2)
        ab.add_obox(cp, u_pl, n_pl, -1.16, 1.16, -0.60, 0.60, zp + 0.48, zp + 0.56, M["CURB"], uv=1.0, skip_bottom=False)
        ab.add_obox(cp, u_pl, n_pl, -1.04, 1.04, -0.48, 0.48, zp + 0.54, zp + 0.58, M["SOIL_PIT"], uv=1.4, skip_bottom=False)
        add_lush_organic_hedge(ab, ts, [(pl_x - 0.82, pl_z - 0.08), (pl_x + 0.82, pl_z + 0.08)], width=0.82, height=0.82,
                               inner_mat=M["PRIVET_INNER"], leaf_mat=M["PRIVET_LEAF"], mulch_mat=None, seed=198, card_size=0.34, wild_variation=0.20)
        collisions.append(uc.make_obb_record("z3_second_home_planter", "planter", pl_x, pl_z, 2.3, 1.2, math.radians(9.0), ts.anc_y + zp, 0.72))
    # Tall bright-white vertical Kita Stadtpark monolith facing Camera 02 (yaw=99.4 deg so +n points straight at camera!)
    tt_x, tt_z = 198.2, prof[198]["z_n"] - 2.65
    if not ag.hit_box(tt_x, tt_z, pad=0.6):
        ztt = ts.surface_y(tt_x, tt_z, mode="max_ground") - ts.anc_y
        lx, ly = uc.w2l_xy(ts, tt_x, tt_z)
        ct = Vector((lx, ly, 0.0))
        u_tt, n_tt = uc.wing_basis(math.radians(64.4))
        ab.add_obox(ct, u_tt, n_tt, -0.40, 0.40, -0.085, 0.085, ztt - 0.2, ztt + 0.14, M["CURB"], uv=1.0, skip_bottom=False)
        ab.add_obox(ct, u_tt, n_tt, -0.38, 0.38, -0.060, 0.060, ztt + 0.14, ztt + 2.10, M["BOLLARD_W"], uv=1.0, skip_bottom=False)
        ab.add_obox(ct, u_tt, n_tt, -0.42, 0.42, -0.090, 0.090, ztt + 2.10, ztt + 2.17, M["GALV_STEEL"], uv=1.0, skip_bottom=False)
        ab.add_sign_quad(ct - u_tt * 0.37 + n_tt * 0.062 + UP * (ztt + 0.18), ct + u_tt * 0.37 + n_tt * 0.062 + UP * (ztt + 0.18),
                         ct + u_tt * 0.37 + n_tt * 0.062 + UP * (ztt + 2.08), ct - u_tt * 0.37 + n_tt * 0.062 + UP * (ztt + 2.08), "second_home_totem", M["SIGNS"])
        ab.add_sign_quad(ct + u_tt * 0.37 - n_tt * 0.062 + UP * (ztt + 0.18), ct - u_tt * 0.37 - n_tt * 0.062 + UP * (ztt + 0.18),
                         ct - u_tt * 0.37 - n_tt * 0.062 + UP * (ztt + 2.08), ct + u_tt * 0.37 - n_tt * 0.062 + UP * (ztt + 2.08), "second_home_totem", M["SIGNS"])
    # Slender black/dark-green footpath bollards & park gate posts on left foreground lawn/path (step_23_shot_2!)
    for bol_lx, bol_lz, bol_h in [
        (201.0, prof[201]["z_n"] - 2.55, 0.95),
        (203.2, prof[203]["z_n"] - 3.65, 0.95),
        (199.8, prof[200]["z_n"] - 6.60, 1.25),
        (201.6, prof[202]["z_n"] - 6.50, 1.25),
    ]:
        if not ag.hit_box(bol_lx, bol_lz, pad=0.5):
            zbl = ts.surface_y(bol_lx, bol_lz, mode="max_ground") - ts.anc_y
            blx, bly = uc.w2l_xy(ts, bol_lx, bol_lz)
            ab.add_cyl(Vector((blx, bly, zbl - 0.1)), Vector((blx, bly, zbl + bol_h)), 0.048, 0.045, 8, M["ANTHRACITE"])
    # Lush park background shrubs behind left bus shelter lawn so Stadtpark background has deep closed forest understory (step_23_shot_2 left!)
    add_lush_shrub_mounds(
        ab, ts, ag,
        [(float(x_ps), prof[int(round(x_ps))]["z_n"] - 7.8) for x_ps in np.linspace(198.0, 274.0, 12)],
        rx=2.95, ry=2.35, height=3.35, inner_mat=M["PRIVET_INNER"], leaf_mat=M["PRIVET_LEAF"], mulch_mat=M["SOIL_PIT"], seed=2320, card_size=0.94, pad=1.2,
    )

    # 6. 1.82m Dark Anthracite Woven PVC Privacy Fence — ENDS CLEANLY AT TREE TRUNK / BIOTONNE (x=189.6..199.6 OPEN!)
    for f_idx, (fx0, fx1) in enumerate([(166.0, 189.6), (199.6, 222.6)]):
        pvc_pts = [(float(x), _south_sw_edge_z(x) + 3.88) for x in np.linspace(fx0, fx1, max(3, int((fx1 - fx0) / 2.4) + 1))
                   if not ag.hit_box(float(x), _south_sw_edge_z(x) + 3.88, pad=0.35)]
        for i in range(len(pvc_pts) - 1):
            ax_f, az_f = pvc_pts[i]
            bx_f, bz_f = pvc_pts[i + 1]
            if math.hypot(bx_f - ax_f, bz_f - az_f) > 3.6:
                continue
            flen = math.hypot(bx_f - ax_f, bz_f - az_f)
            yaw_f = math.atan2(bz_f - az_f, bx_f - ax_f)
            u_f, n_f = uc.wing_basis(yaw_f)
            mx, mz = 0.5 * (ax_f + bx_f), 0.5 * (az_f + bz_f)
            zf = ts.surface_y(mx, mz, mode="max_ground") - ts.anc_y
            lx, ly = uc.w2l_xy(ts, mx, mz)
            cf = Vector((lx, ly, 0.0))
            # Low concrete/metal base strip + fine horizontal dark-anthracite woven-PVC privacy fence slats (Doppelstabmattenzaun Sichtschutzstreifen)
            ab.add_obox(cf, u_f, n_f, -flen * 0.5, flen * 0.5, -0.05, 0.05, zf - 0.35, zf + 0.12, M["CURB"], uv=1.2)
            ab.add_obox(cf, u_f, n_f, -flen * 0.5, flen * 0.5, -0.032, 0.032, zf + 0.14, zf + 1.80, M["PVC_FENCE"], uv=2.15)
            # Crisp dark anthracite top & bottom steel rails + intermediate dark tension bars (ZERO bright silver grid!)
            ab.add_obox(cf, u_f, n_f, -flen * 0.5, flen * 0.5, -0.048, 0.048, zf + 1.80, zf + 1.85, M["FENCE_DARK"], uv=1.0)
            ab.add_obox(cf, u_f, n_f, -flen * 0.5, flen * 0.5, -0.044, 0.044, zf + 0.13, zf + 0.17, M["FENCE_DARK"], uv=1.0)
            for zc_bar in (zf + 0.68, zf + 1.32):
                ab.add_obox(cf, u_f, n_f, -flen * 0.5, flen * 0.5, -0.040, 0.040, zc_bar, zc_bar + 0.032, M["FENCE_DARK"], uv=1.0)
            # Vertical dark anthracite metal fence posts at endpoints & midpoint (~2.1m spacing!)
            n_posts_f = max(2, int(round(flen / 2.15)))
            for pi_f in range(n_posts_f + 1):
                ux_p = -flen * 0.5 + flen * (pi_f / float(n_posts_f))
                ab.add_obox(cf + u_f * ux_p, u_f, n_f, -0.052, 0.052, -0.062, 0.062, zf - 0.35, zf + 1.90, M["FENCE_DARK"], uv=1.0, skip_bottom=False)
        if len(pvc_pts) >= 2:
            ab.add_obox(Vector((*uc.w2l_xy(ts, pvc_pts[-1][0], pvc_pts[-1][1]), 0.0)), Vector((1, 0, 0)), Vector((0, -1, 0)),
                        -0.05, 0.05, -0.055, 0.055, ts.surface_y(*pvc_pts[-1], mode="max_ground") - ts.anc_y - 0.35,
                        ts.surface_y(*pvc_pts[-1], mode="max_ground") - ts.anc_y + 1.88, M["ANTHRACITE"], uv=1.0)
            mx, mz = 0.5 * (pvc_pts[0][0] + pvc_pts[-1][0]), 0.5 * (pvc_pts[0][1] + pvc_pts[-1][1])
            collisions.append(uc.make_obb_record(f"z3_pvc_fence_{f_idx}", "fence", mx, mz, fx1 - fx0, 0.18, 0.0, ts.surface_y(mx, mz), 1.88))

    # Dropped-curb paved driveway apron bridging road curb across verge & sidewalk at x=[189.6..199.6]!
    dw_st = []
    cum_dw = 0.0
    for i_dw, x_dw in enumerate(np.linspace(189.6, 199.6, 7)):
        s_dw = prof[int(round(x_dw))]
        asph_dw = ag.exact_fea_slice(float(x_dw), s_dw["z_est"], half_span=10.0)
        if not asph_dw:
            continue
        z_ed = asph_dw[-1][1]
        ok_d, z_d0 = ag.push_clear_z(float(x_dw), z_ed + 0.015, +1.0, min_clear=0.015, max_push=0.5)
        if not ok_d:
            continue
        if i_dw > 0:
            cum_dw += 1.66
        y_rd_d = ts.surface_y(float(x_dw), z_ed - 0.35, mode="road") - ts.anc_y
        y_bk_d = max(ag.max_non_asphalt_y(float(x_dw), z_ed, z_ed + 4.4) - ts.anc_y,
                     ts.surface_y(float(x_dw), z_ed + 4.4, mode="max_ground") - ts.anc_y) + 0.036
        dw_st.append((cum_dw, [
            (*uc.w2l_xy(ts, float(x_dw), z_d0), y_rd_d + 0.018),
            (*uc.w2l_xy(ts, float(x_dw), z_d0 + 0.20), y_rd_d + 0.052),
            (*uc.w2l_xy(ts, float(x_dw), z_d0 + 4.35), y_bk_d),
        ]))
    if len(dw_st) >= 2:
        add_profile_ribbon(ab, ts, dw_st, [M["CURB"], M["GREY_PAVE"]], [0.9, 1.5])

    # Dark-brown 240L wheeled Biotonne standing IMMEDIATELY LEFT (East, x=190.25) of verge tree at driveway edge (step_23_shot_3!)
    _add_wheeled_biotonne(190.25, _south_sw_edge_z(190) + 1.55, 12.0)
    # Tall galvanized streetlamp pole at #18/#20 driveway curb (set cleanly by #18 fence corner for step_23_shot_3 & step_23_shot_2!)
    if not ag.hit_box(199.5, _south_sw_edge_z(200) + 3.80, pad=0.65):
        add_sleek_german_led_lamp(ab, ts, 199.5, _south_sw_edge_z(200) + 3.80, "south", M["GALV_STEEL"], M["ANTHRACITE"])
        stats["lamps"] += 1

    # Lush tall garden shrubs behind #20 wooden shed to thicken willow/conifer screening (step_23_shot_3 right!)
    add_lush_shrub_mounds(
        ab, ts, ag,
        [(166.5, -298.8), (169.8, -298.2), (173.2, -297.8), (176.6, -297.8)],
        rx=1.85, ry=1.55, height=2.45, inner_mat=M["PRIVET_INNER"], leaf_mat=M["PRIVET_LEAF"], mulch_mat=M["SOIL_PIT"], seed=2023, card_size=0.46, pad=0.9,
    )

    # 7. Rectangular & Trapezoidal Granite-Curb Tree Pits Framing Parking Bays (x=299..425, 0 baked trees!) + Foreground Blue P Sign!
    def _box_corners_clear(cx_b, cz_b, yaw_deg_b, hx_b, hz_b, pad_b=0.065):
        rad_b = math.radians(yaw_deg_b)
        ca_b, sa_b = math.cos(rad_b), math.sin(rad_b)
        for sx_b in np.linspace(-hx_b, hx_b, 5):
            for sz_b in np.linspace(-hz_b, hz_b, 5):
                wx_c = cx_b + float(sx_b) * ca_b - float(sz_b) * sa_b
                wz_c = cz_b + float(sx_b) * sa_b + float(sz_b) * ca_b
                if ag.hit_box(wx_c, wz_c, pad=pad_b):
                    return False
        return True

    west_tree_pits = []
    # Foreground hero rectangular tree pit + blue P parking sign right in front of #9 FEA (step_30.png foreground right, clear of footpath FOV!)
    fg_tx = 303.4
    fg_slices = [ag.exact_fea_slice(float(qx), prof[303]["z_est"], half_span=11.0) for qx in np.linspace(fg_tx - 1.55, fg_tx + 1.55, 7)]
    fg_slices = [sl for sl in fg_slices if sl]
    if fg_slices:
        fg_zs_ed = max(sl[-1][1] for sl in fg_slices)
        fg_tz = fg_zs_ed + 0.86
        for _ in range(24):
            if _box_corners_clear(fg_tx, fg_tz, -5.5, 1.48, 0.76, pad_b=0.065):
                break
            fg_tz += 0.08
        if _box_corners_clear(fg_tx, fg_tz, -5.5, 1.48, 0.76, pad_b=0.060):
            west_tree_pits.append({"x": round(fg_tx, 2), "z": round(fg_tz, 2), "side": "south", "zone": "west_pit"})
            zfg = max(ag.max_non_asphalt_y(fg_tx, fg_zs_ed, fg_tz + 0.8) - ts.anc_y,
                      ts.surface_y(fg_tx, fg_tz, mode="max_ground") - ts.anc_y)
            flx, fly = uc.w2l_xy(ts, fg_tx, fg_tz)
            cfg = Vector((flx, fly, 0.0))
            u_fg, n_fg = uc.wing_basis(math.radians(-5.5))
            ab.add_obox(cfg, u_fg, n_fg, -1.48, 1.48, -0.76, 0.76, zfg - 0.16, zfg + 0.095, M["CURB"], uv=1.2)
            ab.add_obox(cfg, u_fg, n_fg, -1.30, 1.30, -0.58, 0.58, zfg - 0.02, zfg + 0.102, M["GRASS"], uv=1.5)
            stats["tree_pits"] += 1
            # Blue P parking signpost right behind the foreground tree pit facing West (yaw=+95 deg, step_30.png!)
            if add_sign_post(ab, ts, ag, fg_tx + 2.35, fg_tz + 0.22, "z314_p", 95.0,
                             M["GALV_STEEL"], M["SIGNS"], M["SIGN_BACK"], w=0.52, h=0.52, pole_h=2.18, sub_key="p_arrow_sub"):
                stats["signs"] += 1

    for side in ("south", "north"):
        for tx in range(318, 424, 18):
            if side == "south" and (290 <= tx <= 306 or 386 <= tx <= 401):
                continue
            s = prof[tx]
            tp_slices = [ag.exact_fea_slice(float(qx), s["z_est"], half_span=11.0) for qx in np.linspace(tx - 1.40, tx + 1.40, 5)]
            tp_slices = [sl for sl in tp_slices if sl]
            if not tp_slices:
                continue
            z_ed_tp = min(sl[0][0] for sl in tp_slices) if side == "north" else max(sl[-1][1] for sl in tp_slices)
            sgn_tp = 1.0 if side == "south" else -1.0
            tz = z_ed_tp + sgn_tp * 0.95
            for _ in range(10):
                if _box_corners_clear(float(tx), tz, -5.0, 1.32, 0.68, pad_b=0.048):
                    break
                tz += sgn_tp * 0.08
            if not _box_corners_clear(float(tx), tz, -5.0, 1.32, 0.68, pad_b=0.045):
                continue
            west_tree_pits.append({"x": round(float(tx), 2), "z": round(float(tz), 2), "side": side, "zone": "west_pit"})
            zt = max(ag.max_non_asphalt_y(float(tx), z_ed_tp, tz) - ts.anc_y,
                     ts.surface_y(tx, tz, mode="max_ground") - ts.anc_y)
            lx, ly = uc.w2l_xy(ts, tx, tz)
            ct = Vector((lx, ly, 0.0))
            u_t, n_t = uc.wing_basis(math.radians(-5.0))
            ab.add_obox(ct, u_t, n_t, -1.32, 1.32, -0.68, 0.68, zt - 0.14, zt + 0.088, M["CURB"], uv=1.2)
            ab.add_obox(ct, u_t, n_t, -1.14, 1.14, -0.50, 0.50, zt - 0.02, zt + 0.094, M["GRASS"], uv=1.4)
            stats["tree_pits"] += 1

    # 8. Unbroken Natural Park Forest Understory Shrubs + Recessed C-Platz Mesh Fence (step_30.png left!)
    pts_park_wall = [(float(x), _north_road_z(x) - (4.35 + 0.55 * math.sin(x * 0.25))) for x in np.linspace(284.0, 404.0, 14)]
    add_lush_organic_hedge(ab, ts, pts_park_wall, width=2.25, height=1.82, inner_mat=M["PRIVET_INNER"], leaf_mat=M["PRIVET_LEAF"], mulch_mat=M["SOIL_PIT"],
                           seed=3005, card_size=0.94, wild_variation=0.32)
    park_bush_pts = [(291.5, _north_road_z(292) - 5.2), (296.5, _north_road_z(296) - 5.3), (302.0, _north_road_z(302) - 5.4)] + [
        (float(x), _north_road_z(x) - 6.8) for x in np.linspace(286.0, 398.0, 16)
    ]
    stats["hedges"] += add_lush_shrub_mounds(
        ab, ts, ag, park_bush_pts, rx=3.15, ry=2.45, height=3.55,
        inner_mat=M["PRIVET_INNER"], leaf_mat=M["PRIVET_LEAF"], mulch_mat=M["SOIL_PIT"], seed=3001, card_size=0.98, pad=1.2,
    )

    bs_pts = [(float(x), prof[x]["z_n"] - 13.8) for x in range(252, 413, 8) if not ag.hit_box(x, prof[x]["z_n"] - 13.8, pad=0.6)]
    for i, (bx, bz) in enumerate(bs_pts):
        zf = ts.surface_y(bx, bz, mode="max_ground") - ts.anc_y
        lx, ly = uc.w2l_xy(ts, bx, bz)
        ab.add_cyl(Vector((lx, ly, zf - 0.35)), Vector((lx, ly, zf + 4.45)), 0.036, 0.036, 6, M["FENCE_DARK_PARK"])
        if i + 1 < len(bs_pts):
            bx2, bz2 = bs_pts[i + 1]
            zf2 = ts.surface_y(bx2, bz2, mode="max_ground") - ts.anc_y
            lx2, ly2 = uc.w2l_xy(ts, bx2, bz2)
            for hz in (0.15, 2.20, 4.40):
                ab.add_cyl(Vector((lx, ly, zf + hz)), Vector((lx2, ly2, zf2 + hz)), 0.016, 0.016, 4, M["FENCE_DARK_PARK"])
    if len(bs_pts) >= 2:
        mx, mz = 0.5 * (bs_pts[0][0] + bs_pts[-1][0]), 0.5 * (bs_pts[0][1] + bs_pts[-1][1])
        collisions.append(uc.make_obb_record("z3_cplatz_ballstop_fence", "fence", mx, mz, 160.0, 0.25, 0.0, ts.surface_y(mx, mz), 4.55))

    for b_idx, (bx_r, off_z, r_b) in enumerate([(446.5, -2.5, 0.62), (452.0, -2.4, 0.54), (457.5, -2.6, 0.68)]):
        bz_r = prof[int(round(bx_r))]["z_n"] + off_z
        if not ag.hit_box(bx_r, bz_r, pad=0.7):
            zb = ts.surface_y(bx_r, bz_r, mode="max_ground") - ts.anc_y
            lx, ly = uc.w2l_xy(ts, bx_r, bz_r)
            ab.add_cyl(Vector((lx, ly, zb - 0.18)), Vector((lx, ly, zb + r_b * 0.78)), r_b, r_b * 0.56, 8, M["BOULDER"])
            collisions.append(uc.make_obb_record(f"z3_skatepark_boulder_{b_idx}", "boulder", bx_r, bz_r, r_b * 1.8, r_b * 1.8, 0.0, ts.anc_y + zb, r_b * 0.8))

    # Utility cabinets (Verteilerkasten) & StVO signs
    for ux, side in [(262.0, "south"), (492.0, "south")]:
        uz = (_south_sw_edge_z(ux) + 3.85) if side == "south" else (_north_road_z(ux) - 3.85)
        add_utility_cabinet(ab, ts, ag, ux, uz, 0.0, M["CURB"], M["CABINET_GREY"], M["ANTHRACITE"])

    if add_sign_post(ab, ts, ag, 442.0, _south_sw_edge_z(442) + 1.5, "z314_p", 90.0, M["GALV_STEEL"], M["SIGNS"], M["SIGN_BACK"], w=0.58, h=0.58, pole_h=2.30, sub_key="p_arrow_sub"):
        stats["signs"] += 1
    if add_sign_post(ab, ts, ag, 478.0, _south_sw_edge_z(478) + 1.4, "z306_prio", -90.0, M["GALV_STEEL"], M["SIGNS"], M["SIGN_BACK"], w=0.62, h=0.62, pole_h=2.35):
        stats["signs"] += 1

    # Sleek German tapered LED streetlamps (strictly clear of #9 pin footpath camera sightline!)
    for lx_w in range(175, 515, 34):
        if 290 <= lx_w <= 305:
            continue
        side = "north" if (lx_w // 34) % 2 == 0 else "south"
        s = prof.get(lx_w)
        if not s:
            continue
        lz_w = (_north_road_z(lx_w) - 3.35) if side == "north" else (_south_sw_edge_z(lx_w) + 3.45)
        if not ag.hit_box(lx_w, lz_w, pad=0.65):
            add_sleek_german_led_lamp(ab, ts, float(lx_w), lz_w, side, M["GALV_STEEL"], M["ANTHRACITE"])
            stats["lamps"] += 1

    # Clear random procedural FSB trees strictly from paved west sidewalks, verges & narrow Johannes-Gutenberg footpath!
    for cx0 in range(155, 515, 30):
        cx1 = min(519, cx0 + 30)
        sm = prof.get((cx0 + cx1) // 2)
        if sm:
            if sm and (cx0 + cx1) // 2 in prof:
                xm_c = float((cx0 + cx1) // 2)
                clear_trees.append({"minX": float(cx0), "maxX": float(cx1), "minZ": round(_north_road_z(xm_c) - 4.1, 1), "maxZ": round(_south_sw_edge_z(xm_c) + 4.1, 1)})
    clear_trees.append({"minX": 284.5, "maxX": 302.5, "minZ": -303.5, "maxZ": -105.0})

    res = uc.export_uf2_glb("uf2_fea_streetscape_west", ab, mats, stats)
    res["clear_trees"] = clear_trees
    res["tree_pits"] = west_tree_pits
    return res


# ==============================================================================
# GLB 5: EAST BOULEVARD STREETSCAPE (uf2_fea_streetscape_east.glb, x=520..820)
# ==============================================================================
def create_east_street_materials():
    mats, M = [], {}
    def add(k, m):
        M[k] = len(mats); mats.append(m)

    # Crisp neutral cool-grey BordsteinGranitDE flamed German granite curbs (ZERO brown cast)
    add("CURB", uc.local_tex_mat(
        "UF2_EastGraniteCurb", "uf2_bordstein_granit_de_diff.jpg", "uf2_bordstein_granit_de_nor.jpg",
        "uf2_bordstein_granit_de_rough.jpg", roughness=0.80, metallic=0.02, normal_strength=0.65,
    ))
    add("GUTTER", uc.pbr_mat(
        "UF2_EastCobbleGutter", "cobblestone_03_diff.jpg", "cobblestone_03_nor.jpg", None,
        tint=(0.68, 0.68, 0.66), roughness=0.84, normal_strength=1.05, max_dim=512,
    ))
    add("BEIGE_PAVE", uc.pbr_mat(
        "UF2_EastBeigePavers", "rectangular_paving_diff.jpg", "rectangular_paving_nor.jpg", "rectangular_paving_rough.jpg",
        tint=(1.12, 1.08, 0.96), roughness=0.82, normal_strength=1.12, max_dim=512,
    ))
    add("MEDIAN_BLOCK", uc.local_tex_mat(
        "UF2_EastMedianBlocks", "uf2_median_beige_pavers.jpg", "rectangular_paving_nor.jpg",
        roughness=0.82, normal_strength=1.15,
    ))
    pbr_pv_nor = upk.get_pbr_texture_path("rectangular_paving_nor.jpg", max_dim=512, quality=86)
    add("SPLITTER_PAVE", uc.local_tex_mat(
        "UF2_EastSplitterPavers", "uf2_splitter_pavers_diff.jpg", pbr_pv_nor, None,
        roughness=0.82, normal_strength=1.10,
    ))
    add("SPLITTER_DECAL", uc.local_tex_mat(
        "UF2_SplitterFlushDecal", "uf2_splitter_wide_decal.jpg", pbr_pv_nor, None,
        roughness=0.80, normal_strength=1.05,
    ))
    add("GREY_BLOCK_PAVE", uc.local_tex_mat(
        "UF2_EastGreyBlockPave", "uf2_verbundpflaster_diff.jpg", "uf2_verbundpflaster_nor.jpg", None,
        roughness=0.82, normal_strength=1.08,
    ))
    add("ASPHALT_FILL", uc.pbr_mat(
        "UF2_EastAsphaltShoulder", "asphalt_02_diff.jpg", "asphalt_02_nor.jpg", None,
        tint=(0.62, 0.64, 0.68), roughness=0.80, normal_strength=0.65, max_dim=256,
    ))
    add("BRICK_PATH", uc.pbr_mat(
        "UF2_EAMEntryPavers", "rectangular_paving_diff.jpg", "rectangular_paving_nor.jpg", None,
        tint=(0.88, 0.72, 0.62), roughness=0.84, normal_strength=0.95, max_dim=256,
    ))
    add("GRASS", uc.pbr_mat(
        "UF2_EastGrassBerm", "park_grass_diff.jpg", "park_grass_nor.jpg", None,
        tint=(0.80, 0.88, 0.56), roughness=0.92, normal_strength=0.82, max_dim=512,
    ))
    pbr_gr_nor = upk.get_pbr_texture_path("park_grass_nor.jpg", max_dim=256, quality=84)
    add("MEADOW_GRASS", uc.local_tex_mat(
        "UF2_EastMeadowGrass", "uf2_meadow_grass_diff.jpg", pbr_gr_nor, None,
        roughness=0.93, normal_strength=0.88,
    ))
    add("TREE_PIT_GRASS", uc.pbr_mat(
        "UF2_EastTreePitGrass", "park_grass_diff.jpg", "park_grass_nor.jpg", None,
        tint=(0.76, 0.86, 0.56), roughness=0.92, normal_strength=0.85, max_dim=256,
    ))
    add("GULLY", uc.local_tex_mat("UF2_EastGullyGrate", upk.ensure_gully_grate_jpg(), roughness=0.62, metallic=0.45))
    add("MANHOLE", uc.local_tex_mat("UF2_EastManhole", "uf2_manhole_castiron.jpg", roughness=0.65, metallic=0.42))

    # Zero-core feathery wild organic alpha-MASK shrub border for EAM #3 FEA (outer + darkened inner cards only!)
    add("SHRUB_LEAF", uc.local_tex_mat(
        "UF2_ShrubLeafMask", "uf2_botanical_shrub_512.png",
        roughness=0.78, alpha_mask=True, double_sided=True,
    ))
    add("SHRUB_INNER", uc.local_tex_mat(
        "UF2_ShrubInnerDarkMask", "uf2_botanical_shrub_512.png",
        roughness=0.88, alpha_mask=True, double_sided=True,
    ))
    add("MULCH", uc.pbr_mat(
        "UF2_EastMulchSoil", "park_dirt_diff.jpg", "park_dirt_nor.jpg", None,
        tint=(0.56, 0.52, 0.45), roughness=0.94, normal_strength=0.85, max_dim=256,
    ))

    # Traffic lights, StVO signs, cycle crossings, street furniture (0.0 emission everywhere!)
    add("GALV_STEEL", uc.solid_mat("UF2_GalvSteelEast", (0.25, 0.27, 0.29), roughness=0.52, metallic=0.18, spec=0.26))
    add("ANTHRACITE", uc.solid_mat("UF2_AnthraciteEast", (0.11, 0.12, 0.14), roughness=0.44, metallic=0.28))
    add("TL_RED", uc.solid_mat("UF2_TrafficLensRed", (0.72, 0.08, 0.07), roughness=0.22, spec=0.78))
    add("TL_AMBER", uc.solid_mat("UF2_TrafficLensAmber", (0.86, 0.58, 0.06), roughness=0.22, spec=0.78))
    add("TL_GREEN", uc.solid_mat("UF2_TrafficLensGreen", (0.07, 0.64, 0.24), roughness=0.22, spec=0.78))
    add("CYCLE_RED", uc.solid_mat("UF2_CycleCrossingRed", (0.58, 0.15, 0.14), roughness=0.82, spec=0.16))
    add("PAINT_W", uc.solid_mat("UF2_RoadPaintWhite", (0.91, 0.91, 0.88), roughness=0.72))
    add("SIGNS", uc.local_tex_mat("UF2_StVOSignsEast", "uf2_signs_atlas.png", roughness=0.38, alpha_mask=True, double_sided=False))
    add("SIGN_BACK", uc.solid_mat("UF2_SignBackGreyE", (0.18, 0.20, 0.22), roughness=0.50, metallic=0.55))
    add("CABINET_GREY", uc.solid_mat("UF2_UtilityCabinetE", (0.68, 0.69, 0.67), roughness=0.62))
    return mats, M


def _add_rounded_u_guard(ab, center, u_dir, n_dir, z_base, pole_mat, half_w=0.54, height=0.60, r_tube=0.030):
    """Smooth bent tubular galvanized steel inverted-U tree guard (step_58_shot_1 & 4!)."""
    r_bend = 0.14
    pts = [
        (-half_w, -0.05),
        (-half_w, height - r_bend),
    ]
    for k in range(1, 4):
        a = math.pi - k * (math.pi * 0.5 / 4.0)
        pts.append((-half_w + r_bend + r_bend * math.cos(a), height - r_bend + r_bend * math.sin(a)))
    pts.append((-half_w + r_bend, height))
    pts.append((half_w - r_bend, height))
    for k in range(1, 4):
        a = math.pi * 0.5 - k * (math.pi * 0.5 / 4.0)
        pts.append((half_w - r_bend + r_bend * math.cos(a), height - r_bend + r_bend * math.sin(a)))
    pts.append((half_w, height - r_bend))
    pts.append((half_w, -0.05))
    for k in range(len(pts) - 1):
        p0 = center + u_dir * pts[k][0] + UP * (z_base + pts[k][1])
        p1 = center + u_dir * pts[k + 1][0] + UP * (z_base + pts[k + 1][1])
        ab.add_cyl(p0, p1, r_tube, r_tube, 6, pole_mat, cap_top=False, cap_bot=False)


def build_streetscape_east(data, ag, collisions):
    print("\n=== Building GLB 5: uf2_fea_streetscape_east ===")
    SIDEWALK_TOPS.clear()
    uc.clear_scene()
    anc_x, anc_z = 645.0, -328.0
    ts = fsu.FSBSurfaceSampler(uc.TILES, anc_x, anc_z, roi=(505.0, 832.0, -382.0, -280.0), cell_size=4.0)
    mats, M = create_east_street_materials()
    ab = uc.ArchBuilder()
    prof = {int(round(s["x"])): s for s in data["fea_profile"]}
    stats = {"curb_runs": 0, "gullies": 0, "hedges": 0, "tree_pits": 0, "traffic_lights": 0, "lamps": 0, "signs": 0}
    clear_trees = []
    def _e_south_z(x_q):
        s_q = prof.get(int(round(x_q)))
        z_est_q = s_q["z_est"] if s_q else -345.0
        runs_q = ag.exact_fea_slice(float(x_q), z_est_q, half_span=14.0)
        if runs_q:
            near = [r for r in runs_q if abs(r[1] - z_est_q) < 10.5]
            return max(r[1] for r in near) if near else runs_q[-1][1]
        return s_q["z_s"] if s_q else -320.0
    def _e_north_z(x_q):
        s_q = prof.get(int(round(x_q)))
        z_est_q = s_q["z_est"] if s_q else -345.0
        runs_q = ag.exact_fea_slice(float(x_q), z_est_q, half_span=14.0)
        if runs_q:
            near = [r for r in runs_q if abs(r[0] - z_est_q) < 10.5]
            return min(r[0] for r in near) if near else runs_q[0][0]
        return s_q["z_n"] if s_q else -360.0

    # 1. NARROWED (~1.32 m!) REAL-WORLD CENTRAL BEIGE MEDIAN & SPLITTER ISLAND (x=552..670.5, 683.5..706.5, 735.15..770.2)!
    #    - Outer shoulders of wide .fsb median gap are covered seamlessly with ASPHALT_FILL at >=2.2cm clear of mat=0
    #      AND >= +2.5cm above local .fsb GM_KERB/GM_VERGE/GM_SIDEWALK -> 0 road_hits AND ZERO green stripes!
    #    - Central raised BEIGE_PAVE median is narrowed to its real ~1.32 m width (half_w = 0.66 m), matching step_58_shot_1!
    median_segments = [
        (552.0,  670.5,  1.00, 0.048, 0.044, 1.25, "MEDIAN_BLOCK",  True,  True,  0.65),
        (683.5,  694.5,  1.00, 0.048, 0.044, 1.15, "MEDIAN_BLOCK",  True,  False, 0.65),
        (694.5,  707.2,  0.75, 0.052, 0.046, 0.85, "SPLITTER_PAVE", True,  False, 0.92),
    ]
    for mx0, mx1, step_m, crown_h, curb_h, min_gap, pmat_k, add_caps, add_mh, max_half_w in median_segments:
        med_stations = []
        med_xs_zs = []
        cum_m = 0.0
        prev_c = None
        for xf in np.arange(mx0, mx1 + 1e-6, step_m):
            s = prof.get(int(round(xf)))
            z_est_m = s["z_est"] if s else -349.5
            asph_runs = ag.exact_fea_slice(float(xf), z_est_m, half_span=12.5)
            if len(asph_runs) < 2:
                continue
            best_pair = None
            for ri in range(len(asph_runs) - 1):
                g_try = asph_runs[ri + 1][0] - asph_runs[ri][1]
                zc_try = 0.5 * (asph_runs[ri][1] + asph_runs[ri + 1][0])
                if min_gap <= g_try <= 6.8 and abs(zc_try - z_est_m) < 8.8:
                    best_pair = (asph_runs[ri][1], asph_runs[ri + 1][0])
                    break
            if best_pair is None:
                continue
            z_mn, z_ms = best_pair
            ok_n, z_t_n = ag.push_clear_z(float(xf), z_mn + 0.007, +1.0, min_clear=0.007, max_push=0.35)
            ok_s, z_t_s = ag.push_clear_z(float(xf), z_ms - 0.007, -1.0, min_clear=0.007, max_push=0.35)
            if not (ok_n and ok_s) or (z_t_s - z_t_n) < 0.030:
                continue

            zc = 0.5 * (z_t_n + z_t_s)
            if prev_c is not None:
                cum_m += math.hypot(float(xf) - prev_c[0], zc - prev_c[1])
            prev_c = (float(xf), zc)

            y_rn = ts.surface_y(float(xf), z_mn - 0.45, mode="road") - ts.anc_y
            y_rs = ts.surface_y(float(xf), z_ms + 0.45, mode="road") - ts.anc_y
            y_env = ag.max_non_asphalt_y(float(xf), z_mn, z_ms, x_pad=0.65, fallback_y=(ts.anc_y + max(y_rn, y_rs))) - ts.anc_y

            def mp(z_val, y_val):
                lx, ly = uc.w2l_xy(ts, float(xf), z_val)
                return (lx, ly, y_val)

            w_avail = z_t_s - z_t_n
            use_narrow = (max_half_w is not None and w_avail > 2.0 * max_half_w + 0.24)
            if max_half_w is not None:
                hw_med = min(max_half_w, 0.5 * w_avail - 0.02)
            else:
                hw_med = 0.5 * w_avail

            z_m0 = zc - hw_med if use_narrow else z_t_n
            z_m1 = zc + hw_med if use_narrow else z_t_s
            med_xs_zs.append((float(xf), z_t_n, z_t_s, zc, y_env))

            y_asph_cov = max(y_env + 0.018, 0.5 * (y_rn + y_rs) + 0.014)
            y_lip_n = max(y_rn + 0.003, ag.max_non_asphalt_y(float(xf), z_mn, z_t_n + 0.06, x_pad=0.4, fallback_y=(ts.anc_y + y_rn)) - ts.anc_y + 0.008)
            y_lip_s = max(y_rs + 0.003, ag.max_non_asphalt_y(float(xf), z_t_s - 0.06, z_ms, x_pad=0.4, fallback_y=(ts.anc_y + y_rs)) - ts.anc_y + 0.008)
            y_base_med = y_asph_cov if use_narrow else max(y_env + 0.016, 0.5 * (y_lip_n + y_lip_s))
            y_top_curb = y_base_med + curb_h
            y_top_crown = y_base_med + crown_h

            wm = z_m1 - z_m0
            b_sh = min(0.028 if pmat_k == "SPLITTER_PAVE" else 0.038, wm * 0.10)
            b_pv = min(0.058 if pmat_k == "SPLITTER_PAVE" else 0.145, wm * 0.16)
            pts_m = [
                mp(z_t_n, y_lip_n),
                mp(z_m0, y_base_med),
                mp(z_m0 + b_sh, y_top_curb),
                mp(z_m0 + b_pv, y_top_crown),
                mp(z_m1 - b_pv, y_top_crown),
                mp(z_m1 - b_sh, y_top_curb),
                mp(z_m1, y_base_med),
                mp(z_t_s, y_lip_s),
            ]
            med_stations.append((cum_m, pts_m))

        if len(med_stations) >= 2:
            pmat = M[pmat_k]
            p_uv = 0.62 if pmat_k == "SPLITTER_PAVE" else (1.35 if pmat_k == "MEDIAN_BLOCK" else 1.25)
            add_profile_ribbon(
                ab, ts, med_stations,
                [M["ASPHALT_FILL"], M["CURB"], M["CURB"], pmat, M["CURB"], M["CURB"], M["ASPHALT_FILL"]],
                [2.5, 0.85, 0.85, p_uv, 0.85, 0.85, 2.5],
            )
            if add_caps:
                for end_idx in (0, -1):
                    _, p_end = med_stations[end_idx]
                    ym_bot = min(p_end[1][2], p_end[6][2]) - 0.02
                    p_bot_n = Vector((p_end[1][0], p_end[1][1], ym_bot))
                    p_bot_s = Vector((p_end[6][0], p_end[6][1], ym_bot))
                    p_top_n = Vector(p_end[2])
                    p_top_s = Vector(p_end[5])
                    if end_idx == 0:
                        ab.add_quad(p_bot_n, p_bot_s, p_top_s, p_top_n, [(0, 0), (1, 0), (1, 0.2), (0, 0.2)], M["CURB"])
                    else:
                        ab.add_quad(p_bot_s, p_bot_n, p_top_n, p_top_s, [(0, 0), (1, 0), (1, 0.2), (0, 0.2)], M["CURB"])

            if add_mh:
                for m_i in range(18, len(med_xs_zs) - 10, 34):
                    mx_c, _, _, mz_c, y_env_c = med_xs_zs[m_i]
                    ym = y_env_c + 0.022 + crown_h + 0.005
                    lx, ly = uc.w2l_xy(ts, mx_c, mz_c)
                    rm = 0.34
                    ab.add_quad(
                        Vector((lx - rm, ly - rm, ym)), Vector((lx + rm, ly - rm, ym)),
                        Vector((lx + rm, ly + rm, ym)), Vector((lx - rm, ly + rm, ym)),
                        [(0, 0), (1, 0), (1, 1), (0, 1)], M["MANHOLE"],
                    )
            clear_trees.append({
                "minX": round(med_xs_zs[0][0], 1), "maxX": round(med_xs_zs[-1][0], 1),
                "minZ": round(min(p[1] for p in med_xs_zs), 1), "maxZ": round(max(p[2] for p in med_xs_zs), 1),
            })

    # ------------------------------------------------------------------
    # EAST EUROPAPLATZ SPLITTER ISLANDS & LEFT ZEBRA CROSSWALK (compare_04)
    # Smooth tapered splitter noses built with redzone_curb_smooth + fsb_kerb + 0.03;
    # flush dark-asphalt fill bridges the sunken FSB median gap under zebra (ZERO green sliver / ZERO grey-white wedge).
    # ------------------------------------------------------------------
    def _gap_at_x(x_val):
        asph_runs = ag.exact_fea_slice(float(x_val), -348.5, half_span=11.5)
        best = None
        best_dist = 1e9
        z_pred = -347.95 - (float(x_val) - 738.0) * 0.115
        for ri in range(len(asph_runs) - 1):
            z_mn, z_ms = asph_runs[ri][1], asph_runs[ri + 1][0]
            g = z_ms - z_mn
            if 0.10 <= g <= 3.2:
                zc = 0.5 * (z_mn + z_ms)
                d_pred = abs(zc - z_pred)
                if d_pred < best_dist:
                    best_dist = d_pred
                    best = (z_mn, z_ms, zc)
        return best

    def _add_oriented_quad(p0, p1, p2, p3, uvs, mat, outward):
        nrm = (p1 - p0).cross(p2 - p0)
        if nrm.dot(outward) < 0.0:
            p1, p3 = p3, p1
            uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
        ab.add_quad(p0, p1, p2, p3, uvs, mat)

    def _gauss_smooth_1d(vals, sigma_idx=1.6):
        vals = np.asarray(vals, dtype=np.float64)
        n = len(vals)
        if n < 3:
            return vals.copy()
        out = np.empty(n, dtype=np.float64)
        inv = 0.5 / (sigma_idx * sigma_idx)
        for i in range(n):
            d2 = (np.arange(n) - i) ** 2
            w = np.exp(-d2 * inv)
            w[np.abs(np.arange(n) - i) > 4.0 * sigma_idx] = 0.0
            out[i] = float(np.dot(w, vals) / max(float(w.sum()), 1e-9))
        return out

    def _build_smooth_splitter(x0, x1, hw_max, nose_len_start=0.0, nose_len_end=0.0, step_x=0.30, min_gap_w=0.20):
        xs = list(np.arange(float(x0), float(x1) - 1e-6, float(step_x))) + [float(x1)]
        raw = []
        for xf in xs:
            gp = _gap_at_x(xf)
            if gp is None:
                continue
            z_mn, z_ms, _ = gp
            ok_n, z_tn = ag.push_clear_z(xf, z_mn + 0.010, +1.0, min_clear=0.012, max_push=0.30)
            ok_s, z_ts = ag.push_clear_z(xf, z_ms - 0.010, -1.0, min_clear=0.012, max_push=0.30)
            if (not ok_n) or (not ok_s):
                continue
            w_avail = z_ts - z_tn
            if w_avail < min_gap_w:
                continue
            hw_avail = 0.5 * w_avail
            hw = min(hw_max, hw_avail)
            if nose_len_start > 1e-3 and xf < x0 + nose_len_start:
                tn = max(0.0, min(1.0, (xf - x0) / nose_len_start))
                hw *= max(0.0, math.sin(0.5 * math.pi * tn)) ** 0.75
            if nose_len_end > 1e-3 and xf > x1 - nose_len_end:
                te = max(0.0, min(1.0, (x1 - xf) / nose_len_end))
                hw *= max(0.0, math.sin(0.5 * math.pi * te)) ** 0.75
            if hw < 0.055:
                continue
            zc = 0.5 * (z_tn + z_ts)
            road_n = ts.surface_y(xf, z_mn + 0.10, mode="road")
            road_s = ts.surface_y(xf, z_ms - 0.10, mode="road")
            road_yw = 0.5 * (road_n + road_s)
            kerb_yw = ag.max_non_asphalt_y(xf, z_tn - 0.05, z_ts + 0.05, x_pad=0.45, fallback_y=road_yw)
            raw.append([xf, z_tn, z_ts, zc, hw, road_yw, kerb_yw])
        if len(raw) < 2:
            return
        arr = np.array(raw, dtype=np.float64)
        s_idx = np.arange(len(arr)) * float(step_x)
        arr[:, 3] = _gauss_smooth_1d(arr[:, 3], 2.0)
        arr[:, 4] = np.minimum(_gauss_smooth_1d(arr[:, 4], 1.3), 0.5 * (arr[:, 2] - arr[:, 1]) - 0.005)
        arr[:, 4] = np.maximum(arr[:, 4], 0.05)
        # Smooth road elevation via redzone_curb_smooth (Gaussian + SG + curvature clamp)
        pts_cl = [(float(arr[i, 0]), float(arr[i, 3])) for i in range(len(arr))]
        prof_sm = rcs.smooth_curb_profile(ts, pts_cl, curb_h=0.045, sigma_m=1.6, max_curv=0.015)
        y_road_anc = prof_sm["y_road"] - ts.anc_y
        kerb_anc = arr[:, 6] - ts.anc_y
        # fsb_kerb + 0.03 envelope, smoothed & curvature-clamped so NO wave & NO .fsb kerb poke-through
        top_cand = np.maximum(y_road_anc + 0.045, kerb_anc + 0.030)
        top_sm = rcs._gaussian_smooth_arc(s_idx, top_cand, 1.6)
        top_sm = rcs._savitzky_golay_5(s_idx, top_sm, passes=2)
        top_sm = rcs._clamp_curvature(s_idx, top_sm, max_curv=0.014, max_iters=250)
        top_sm = np.maximum(top_sm, np.maximum(y_road_anc + 0.038, kerb_anc + 0.027))
        top_sm = np.maximum(top_sm, kerb_anc + 0.026)
        spl_st = []
        cum_s = 0.0
        prev_xy = None
        kerb_w = 0.075
        for i in range(len(arr)):
            xf, z_tn, z_ts, zc, hw, _, _ = arr[i]
            if prev_xy is not None:
                cum_s += math.hypot(xf - prev_xy[0], zc - prev_xy[1])
            prev_xy = (xf, zc)
            z0 = max(z_tn, zc - hw)
            z1 = min(z_ts, zc + hw)
            if z1 - z0 < 0.06:
                continue
            kw = min(kerb_w, 0.32 * (z1 - z0))
            y_top = float(top_sm[i])
            y_lip = float(y_road_anc[i] - 0.010)
            def sp(zv, yv):
                lx, ly = uc.w2l_xy(ts, float(xf), float(zv))
                return (lx, ly, yv)
            spl_st.append((cum_s, [
                sp(z_tn, y_lip),
                sp(z0, y_top - 0.018),
                sp(z0 + kw, y_top),
                sp(z1 - kw, y_top),
                sp(z1, y_top - 0.018),
                sp(z_ts, y_lip),
            ]))
        if len(spl_st) < 2:
            return
        add_profile_ribbon(
            ab, ts, spl_st,
            [M["CURB"], M["CURB"], M["SPLITTER_PAVE"], M["CURB"], M["CURB"]],
            [0.6, 0.55, 0.55, 0.55, 0.6],
        )
        # Closed vertical end caps at nose & tail
        for end_idx, outward in ((0, Vector((-1.0, 0.0, 0.0))), (-1, Vector((1.0, 0.0, 0.0)))):
            _, pe = spl_st[end_idx]
            yb = min(float(pe[0][2]), float(pe[5][2])) - 0.22
            for kq in range(5):
                a_t = Vector(pe[kq])
                b_t = Vector(pe[kq + 1])
                a_b = Vector((a_t.x, a_t.y, yb))
                b_b = Vector((b_t.x, b_t.y, yb))
                _add_oriented_quad(a_b, b_b, b_t, a_t, [(0, 0), (1, 0), (1, 0.4), (0, 0.4)], M["CURB"], outward)

    # Foreground central splitter nose (x=745.25..761.8) & far tail beyond zebra (x=735.05..739.85)
    _build_smooth_splitter(745.25, 761.80, hw_max=1.25, nose_len_start=2.4, nose_len_end=1.2, step_x=0.30, min_gap_w=0.16)
    _build_smooth_splitter(735.05, 739.85, hw_max=1.05, nose_len_start=0.9, nose_len_end=1.5, step_x=0.30, min_gap_w=0.16)

    # 1B. FLUSH DARK-ASPHALT FILL ACROSS CENTRAL MEDIAN GAP UNDER EAST ZEBRA (x=739.9..744.6)
    #     Strictly outside mat0 asphalt (>=1.2cm clear => 0 road_hits); covers sunken .fsb GM_VERGE bank
    #     so left zebra reads as clean continuous asphalt with ZERO green sliver and ZERO grey-white wedge!
    fill_st = []
    for xf_f in np.arange(739.90, 745.66, 0.35):
        gp_f = _gap_at_x(float(xf_f))
        if gp_f is None:
            continue
        z_mn_f, z_ms_f, _ = gp_f
        ok_nf, z_tnf = ag.push_clear_z(float(xf_f), z_mn_f + 0.010, +1.0, min_clear=0.012, max_push=0.25)
        ok_sf, z_tsf = ag.push_clear_z(float(xf_f), z_ms_f - 0.010, -1.0, min_clear=0.012, max_push=0.25)
        if (not ok_nf) or (not ok_sf) or (z_tsf - z_tnf) < 0.10:
            continue
        y_rn_f = ts.surface_y(float(xf_f), z_mn_f + 0.10, mode="road")
        y_rs_f = ts.surface_y(float(xf_f), z_ms_f - 0.10, mode="road")
        y_mid_f = 0.5 * (y_rn_f + y_rs_f) + 0.012
        y_en_f = max(y_rn_f + 0.008, min(y_mid_f, y_rn_f + 0.022)) - ts.anc_y
        y_es_f = max(y_rs_f + 0.008, min(y_mid_f, y_rs_f + 0.022)) - ts.anc_y
        lxn, lyn = uc.w2l_xy(ts, float(xf_f), z_tnf)
        lxs, lys = uc.w2l_xy(ts, float(xf_f), z_tsf)
        fill_st.append((0.0, [(lxn, lyn, y_en_f), (lxs, lys, y_es_f)]))
    if len(fill_st) >= 2:
        f_st2 = []
        cum_f = 0.0
        for i_f in range(len(fill_st)):
            if i_f > 0:
                cum_f += 0.35
            f_st2.append((cum_f, fill_st[i_f][1]))
        add_profile_ribbon(ab, ts, f_st2, [M["ASPHALT_FILL"]], [1.6])

    # 1C. CRISP CORNER-MATCHED ZEBRA CROSSWALK STRIPES ACROSS BOTH LANES AT EAST ROUNDABOUT APPROACH (step_75_shot_3!)
    #     Every vertex sits exactly +0.022m above local FSB road height (Gate 3 hover <=0.022m, 0 road_hits!)
    for wz_st in [-354.65, -353.65, -352.65, -351.65, -350.65, -349.70, -346.72, -345.82, -344.92]:
        x_st0, x_st1 = 740.15, 744.35
        if -348.55 < wz_st < -347.35:
            continue
        corners = [
            (x_st0, wz_st + 0.24),
            (x_st0, wz_st - 0.24),
            (x_st1, wz_st - 0.24),
            (x_st1, wz_st + 0.24),
        ]
        pts_z = []
        for cx_p, cz_p in corners:
            lxp, lyp = uc.w2l_xy(ts, cx_p, cz_p)
            yp = ts.surface_y(cx_p, cz_p, mode="road") - ts.anc_y + 0.022
            pts_z.append(Vector((lxp, lyp, yp)))
        ab.add_quad(pts_z[0], pts_z[1], pts_z[2], pts_z[3], [(0, 0), (1, 0), (1, 1), (0, 1)], M["PAINT_W"])

    # 2. WIDE BEIGE RECTANGULAR BLOCK SIDEWALKS & REVERSED EAST-APPROACH LEAF-STREWN GRASS VERGE + GREY PAVER SIDEWALK!
    c_en, g_en = build_seamless_sidewalk_corridor(
        ab, ts, ag, prof, 548, 776, "north",
        M["GUTTER"], M["CURB"], M["BEIGE_PAVE"], verge_mat=None,
        sw_width=3.85, verge_width=0.0, sw_uv=1.55, gully_mat=M["GULLY"], gully_spacing=22,
        skip_x_ranges=[(701, 734)], step_x=0.5,
    )
    c_es1, g_es1 = build_seamless_sidewalk_corridor(
        ab, ts, ag, prof, 548, 700, "south",
        M["GUTTER"], M["CURB"], M["BEIGE_PAVE"], verge_mat=None,
        sw_width=3.85, verge_width=0.0, sw_uv=1.55, gully_mat=M["GULLY"], gully_spacing=22, step_x=1.0,
    )
    # P3 Europaplatz south side (x=731.5..776.0):
    # Asphalt -> granite curb -> 1.42m clean green meadow grass verge -> 3.15m neutral grey block-paver sidewalk!
    c_es2, g_es2 = build_seamless_sidewalk_corridor(
        ab, ts, ag, prof, 731.5, 776, "south",
        M["GUTTER"], M["CURB"], M["GREY_BLOCK_PAVE"], verge_mat=M["MEADOW_GRASS"],
        sw_width=3.15, verge_width=1.42, sw_uv=1.35, gully_mat=M["GULLY"], gully_spacing=22, step_x=0.5,
    )
    stats["curb_runs"] += c_en + c_es1 + c_es2; stats["gullies"] += g_en + g_es1 + g_es2

    # 3. FLUSH SQUARE GRASS TREE PITS + CURVED TUBULAR INVERTED-U GALVANIZED TREE GUARDS (step_58_shot_1 & 4, step_75_shot_1!)
    east_tree_pits = []
    for side in ("north", "south"):
        pit_xs = ([562, 578, 591, 608.8, 624, 638, 654, 666, 764, 775] if side == "north"
                  else [562, 578, 594, 607.2, 626, 642, 658, 764, 775])
        for tx in pit_xs:
            if 671 <= tx <= 688:
                continue
            s = prof.get(int(round(tx)))
            if not s:
                continue
            asph_r = ag.exact_fea_slice(float(tx), s["z_est"], half_span=12.0)
            if not asph_r:
                continue
            z_ed = asph_r[0][0] if side == "north" else asph_r[-1][1]
            tz = (z_ed - 1.65) if side == "north" else (z_ed + 1.65)
            if ag.hit_box(float(tx), tz, pad=1.22):
                continue
            east_tree_pits.append({"x": round(float(tx), 2), "z": round(float(tz), 2), "side": side, "zone": "east_pit"})
            s0, s1 = prof.get(int(round(tx)) - 2, s), prof.get(int(round(tx)) + 2, s)
            yaw_t = math.atan2(0.5 * (s1["z_n"] + s1["z_s"]) - 0.5 * (s0["z_n"] + s0["z_s"]), 4.0)
            u_t, n_t = uc.wing_basis(yaw_t)
            zt = max(ag.max_non_asphalt_y(float(tx), z_ed, tz, x_pad=1.0) - ts.anc_y,
                     ts.surface_y(float(tx), tz, mode="max_ground") - ts.anc_y) + 0.025
            lx, ly = uc.w2l_xy(ts, float(tx), tz)
            ct = Vector((lx, ly, 0.0))
            ab.add_obox(ct, u_t, n_t, -1.16, 1.16, -0.94, 0.94, zt - 0.16, zt + 0.032, M["CURB"], uv=1.4)
            ab.add_obox(ct, u_t, n_t, -1.02, 1.02, -0.80, 0.80, zt + 0.00, zt + 0.038, M["TREE_PIT_GRASS"], uv=1.6)
            road_n = n_t if side == "north" else -n_t
            _add_rounded_u_guard(ab, ct + road_n * 0.64, u_t, road_n, zt + 0.028, M["GALV_STEEL"], half_w=0.56, height=0.60, r_tube=0.028)
            if side == "south" and 605.0 <= tx <= 611.0:
                if add_sidewalk_poster_placard(ab, ts, ag, float(tx) - 0.55, float(tz), 90.0, "blue_poster", M["SIGNS"], M["ANTHRACITE"], w=0.66, h=0.92, z_off=0.06):
                    stats["signs"] += 1
            stats["tree_pits"] += 1

    # 3B. EUROPAPLATZ ROUNDABOUT CENTRAL ISLAND (cx=720.39, cz=-344.92, step_64 & step_75_shot_3!)
    #     Proud granite-sett truck overrun apron + bevelled granite curbs + crowned grass mound + organic shrubs + chevron boards!
    rcx, rcz = 720.39, -344.92
    n_rb = 40
    rb_radii = []
    for k in range(n_rb):
        ang = k * math.tau / n_rb
        r_safe = 7.4
        for rt in np.arange(5.0, 9.8, 0.06):
            if ag.hit_box(rcx + math.cos(ang) * rt, rcz + math.sin(ang) * rt, pad=0.04):
                r_safe = max(5.2, rt - 0.05)
                break
        rb_radii.append(r_safe)
    rb_r_use = []
    for k in range(n_rb):
        r_sm = min(rb_radii[k], 0.5 * (rb_radii[(k - 1) % n_rb] + rb_radii[(k + 1) % n_rb]))
        ang = k * math.tau / n_rb
        while r_sm > 4.5 and ag.hit_box(rcx + math.cos(ang) * r_sm, rcz + math.sin(ang) * r_sm, pad=0.035):
            r_sm -= 0.04
        rb_r_use.append(r_sm)
    zc_rb = max(ag.max_non_asphalt_y(rcx, rcz - 4.0, rcz + 4.0, x_pad=4.0) - ts.anc_y,
                ts.surface_y(rcx, rcz, mode="max_ground") - ts.anc_y)
    v_ctr = Vector((*uc.w2l_xy(ts, rcx, rcz), zc_rb + 0.56))
    rings = [[], [], [], [], []]  # toe, outer_curb, inner_apron, inner_curb, grass_edge
    for k in range(n_rb):
        ang = k * math.tau / n_rb
        ro = rb_r_use[k]
        wx_o, wz_o = rcx + math.cos(ang) * ro, rcz + math.sin(ang) * ro
        yr_o = max(ts.surface_y(wx_o, wz_o, mode="road") - ts.anc_y,
                   ag.max_non_asphalt_y(wx_o, wz_o - 0.3, wz_o + 0.3, x_pad=0.3, fallback_y=ts.anc_y) - ts.anc_y)
        for ri, (dr_in, dy_up) in enumerate([
            (0.0, 0.016), (0.26, 0.088), (2.25, 0.205), (2.46, 0.295), (2.60, 0.310),
        ]):
            rk = max(1.0, ro - dr_in)
            rings[ri].append(Vector((*uc.w2l_xy(ts, rcx + math.cos(ang) * rk, rcz + math.sin(ang) * rk), yr_o + dy_up)))
    ring_mats = [M["CURB"], M["GUTTER"], M["CURB"], M["GRASS"]]
    for k in range(n_rb):
        nk = (k + 1) % n_rb
        for ri in range(4):
            ab.add_quad(rings[ri][nk], rings[ri][k], rings[ri + 1][k], rings[ri + 1][nk],
                        [(0, 0), (1.1, 0), (1.1, 1.4), (0, 1.4)], ring_mats[ri])
        ab.add_tri(rings[4][nk], rings[4][k], v_ctr, [(0, 0), (1, 0), (0.5, 1)], M["GRASS"])
    rb_shrub_pts = [(rcx, rcz)] + [(rcx + math.cos(a) * 3.0, rcz + math.sin(a) * 3.0) for a in np.linspace(0, math.tau, 6, endpoint=False)]
    add_lush_shrub_mounds(ab, ts, ag, rb_shrub_pts, rx=1.20, ry=1.10, height=0.92, inner_mat=M["SHRUB_INNER"], leaf_mat=M["SHRUB_LEAF"], mulch_mat=M["MULCH"], seed=7203, card_size=0.44, pad=1.2)
    # Roundabout directional chevron boards & keep-right signs facing approaching East, West & North arms (step_75_shot_3!)
    for ch_ang_deg, ch_yaw in [(6.0, -90.0), (186.0, 90.0), (-84.0, 180.0)]:
        ar_c = math.radians(ch_ang_deg)
        ch_x = rcx + math.cos(ar_c) * 4.55
        ch_z = rcz + math.sin(ar_c) * 4.55
        if add_sign_post(ab, ts, ag, ch_x, ch_z, "rbt_chevron", ch_yaw, M["GALV_STEEL"], M["SIGNS"], M["SIGN_BACK"], w=0.95, h=0.46, pole_h=1.18):
            stats["signs"] += 1
    collisions.append(uc.make_obb_record("z3_europaplatz_roundabout_island", "roundabout_island", rcx, rcz, 15.6, 15.6, 0.0, ts.anc_y + zc_rb, 0.95))
    clear_trees.append({"minX": round(rcx - 10.5, 1), "maxX": round(rcx + 10.5, 1), "minZ": round(rcz - 10.5, 1), "maxZ": round(rcz + 10.5, 1)})

    # North throat raised beige block splitter island (z=-369.5..-361.2, x~721.6, step_64!)
    nspl = []
    for wz_n in np.arange(-369.5, -361.0, 0.85):
        free_xs = [float(x) for x in np.arange(718.5, 725.0, 0.15) if not ag.hit_box(float(x), float(wz_n), pad=0.14)]
        if len(free_xs) >= 4:
            nspl.append((0.5 * (min(free_xs) + max(free_xs)), float(wz_n), 0.5 * (max(free_xs) - min(free_xs))))
    if len(nspl) >= 2:
        ns_st = []
        cum_ns = 0.0
        for i, (sx, sz, shw) in enumerate(nspl):
            if i > 0:
                cum_ns += math.hypot(sx - nspl[i - 1][0], sz - nspl[i - 1][1])
            yr = ts.surface_y(sx, sz, mode="road") - ts.anc_y
            yt = max(ts.surface_y(sx, sz, mode="max_ground") - ts.anc_y + 0.014, yr + 0.068)
            hw_u = max(0.28, min(1.15, shw - 0.08))
            ns_st.append((cum_ns, [
                (*uc.w2l_xy(ts, sx + hw_u, sz), yr + 0.006),
                (*uc.w2l_xy(ts, sx + hw_u - 0.14, sz), yt),
                (*uc.w2l_xy(ts, sx - hw_u + 0.14, sz), yt),
                (*uc.w2l_xy(ts, sx - hw_u, sz), yr + 0.006),
            ]))
        add_profile_ribbon(ab, ts, ns_st, [M["CURB"], M["BEIGE_PAVE"], M["CURB"]], [0.9, 1.8, 0.9])

    # P3 Europaplatz precast concrete retaining wall & organic shrub slope on south sidewalk (x=740..775, step_75_shot_1 & 2!)
    p3_wall_pts = []
    p3_shrub_pts = []
    for wx_p in np.arange(740.0, 775.5, 2.5):
        s_p = prof.get(int(round(wx_p)))
        if not s_p:
            continue
        asph_p = ag.exact_fea_slice(float(wx_p), s_p["z_est"], half_span=12.0)
        if not asph_p:
            continue
        # Main FEA south edge is the second-from-north run (or first >= -349)
        fea_s = next((r[1] for r in asph_p if -352.0 <= r[0] <= -340.0), asph_p[0][1])
        zw_try = fea_s + 5.75
        zs_try = fea_s + 4.75
        if not ag.hit_box(float(wx_p), zw_try, pad=0.45):
            p3_wall_pts.append((float(wx_p), zw_try))
        if not ag.hit_box(float(wx_p), zs_try, pad=0.65):
            p3_shrub_pts.append((float(wx_p), zs_try))
    for i in range(len(p3_wall_pts) - 1):
        ax_w, az_w = p3_wall_pts[i]
        bx_w, bz_w = p3_wall_pts[i + 1]
        if math.hypot(bx_w - ax_w, bz_w - az_w) > 4.0:
            continue
        mx_w, mz_w = 0.5 * (ax_w + bx_w), 0.5 * (az_w + bz_w)
        wlen = math.hypot(bx_w - ax_w, bz_w - az_w)
        u_w, n_w = uc.wing_basis(math.atan2(bz_w - az_w, bx_w - ax_w))
        zw0 = ts.surface_y(mx_w, mz_w, mode="max_ground") - ts.anc_y
        ab.add_obox(Vector((*uc.w2l_xy(ts, mx_w, mz_w), 0.0)), u_w, n_w, -wlen * 0.49, wlen * 0.49, -0.13, 0.13, zw0 - 0.45, zw0 + 1.02, M["CURB"], uv=1.8)
    stats["hedges"] += add_lush_shrub_mounds(ab, ts, ag, p3_shrub_pts, rx=1.00, ry=0.86, height=0.68, inner_mat=M["SHRUB_INNER"], leaf_mat=M["SHRUB_LEAF"], mulch_mat=None, seed=7502, card_size=0.50, pad=1.00)

    # 4. FIXED EAM #3 LANDSCAPING (EXACT REAL-WORLD MATCH TO step_58_shot_1, step_58_shot_2 & step_50_shot_4!)
    #    A. FEATHERY MULTI-LOBE NATURAL ORGANIC ALPHA-MASK SHRUB BORDER RIGHT BEHIND BEIGE SIDEWALK (x=584..621.6!)
    #       Notice at x=598..621, sidewalk back edge is prof[x]['z_s'] + 4.30 (~ -314..-316), and EAM brick wall is z=-305.2!
    eam_sw_shrubs = []
    eam_mid_shrubs = []
    for x_es in np.linspace(584.0, 621.4, 24):
        s_es = prof.get(int(round(x_es)))
        if not s_es:
            continue
        zf_s = _e_south_z(x_es) + 4.95
        zm_s = min(-306.4, _e_south_z(x_es) + 6.65)
        eam_sw_shrubs.append((float(x_es), zf_s))
        if zm_s > zf_s + 0.8:
            eam_mid_shrubs.append((float(x_es), zm_s))
    stats["hedges"] += add_lush_shrub_mounds(ab, ts, ag, eam_sw_shrubs, rx=1.28, ry=1.18, height=1.42, inner_mat=M["SHRUB_INNER"], leaf_mat=M["SHRUB_LEAF"], mulch_mat=M["MULCH"], seed=5801, card_size=0.40, pad=0.80)
    stats["hedges"] += add_lush_shrub_mounds(ab, ts, ag, eam_mid_shrubs, rx=1.38, ry=1.28, height=1.54, inner_mat=M["SHRUB_INNER"], leaf_mat=M["SHRUB_LEAF"], mulch_mat=M["MULCH"], seed=5802, card_size=0.44, pad=0.80)
    # Continuous mowed green grass bed under EAM shrubs linking beige sidewalk cleanly to EAM brick plinth!
    eb_st = []
    cum_eb = 0.0
    for i, bx_e in enumerate(np.linspace(582.0, 622.2, 16)):
        s_eb = prof.get(int(round(bx_e)))
        if not s_eb:
            continue
        zf_eb = _e_south_z(bx_e) + 4.28
        zb_eb = -305.3
        if zb_eb <= zf_eb + 0.5 or ag.hit_box(float(bx_e), zf_eb, pad=0.35):
            continue
        if i > 0:
            cum_eb += 40.2 / 15.0
        yf_eb = ts.surface_y(float(bx_e), zf_eb, mode="max_ground") - ts.anc_y + 0.018
        yb_eb = ts.surface_y(float(bx_e), zb_eb, mode="max_ground") - ts.anc_y + 0.10
        eb_st.append((cum_eb, [
            (*uc.w2l_xy(ts, float(bx_e), zf_eb), yf_eb),
            (*uc.w2l_xy(ts, float(bx_e), zb_eb), yb_eb),
        ]))
    if len(eb_st) >= 2:
        add_profile_ribbon(ab, ts, eb_st, [M["GRASS"]], [3.4])

    #    B. Brick-paved EAM side entrance walkway at x=[622.2..624.8] connecting sidewalk to EAM (visible in step_58_shot_1!)
    pw_z0 = _e_south_z(623) + 4.25
    pw_z1 = -305.4
    if pw_z1 > pw_z0:
        ypw = ts.surface_y(623.5, 0.5 * (pw_z0 + pw_z1), mode="max_ground") - ts.anc_y + 0.025
        p00 = Vector((*uc.w2l_xy(ts, 622.2, pw_z1), ypw))
        p10 = Vector((*uc.w2l_xy(ts, 624.8, pw_z1), ypw))
        p11 = Vector((*uc.w2l_xy(ts, 624.8, pw_z0), ypw))
        p01 = Vector((*uc.w2l_xy(ts, 622.2, pw_z0), ypw))
        ab.add_quad(p00, p10, p11, p01, [(0, 0), (1.3, 0), (1.3, (pw_z1 - pw_z0) / 1.8), (0, (pw_z1 - pw_z0) / 1.8)], M["BRICK_PATH"])

    #    C. CLEAN MOWED SLOPED GREEN GRASS BERM along EAM EAST WING (x=625.5..659.5, step_58_shot_1 midground right!)
    #       AND WEST CORNER BERM (x=554..582, step_50_shot_4 right!)
    for bx0, bx1, peak_h in [(625.5, 659.5, 0.52), (554.0, 581.5, 0.72)]:
        b_stations = []
        cum_b = 0.0
        for i, bx in enumerate(np.linspace(bx0, bx1, 14)):
            s = prof.get(int(round(bx)))
            if not s:
                continue
            z_front = _e_south_z(bx) + 4.30
            z_back = -305.4 if bx > 580.0 else (_e_south_z(bx) + 10.5)
            if z_back <= z_front + 1.0 or ag.hit_box(float(bx), z_front, pad=0.35):
                continue
            if i > 0:
                cum_b += (bx1 - bx0) / 13.0
            y_f = ts.surface_y(float(bx), z_front, mode="max_ground") - ts.anc_y + 0.02
            y_m = ts.surface_y(float(bx), 0.5 * (z_front + z_back), mode="max_ground") - ts.anc_y + peak_h
            y_b = ts.surface_y(float(bx), z_back, mode="max_ground") - ts.anc_y + 0.14
            b_stations.append((cum_b, [
                (*uc.w2l_xy(ts, float(bx), z_front), y_f - 0.12),
                (*uc.w2l_xy(ts, float(bx), z_front + 0.15), y_f),
                (*uc.w2l_xy(ts, float(bx), 0.55 * z_front + 0.45 * z_back), y_m),
                (*uc.w2l_xy(ts, float(bx), z_back), y_b),
            ]))
        if len(b_stations) >= 2:
            add_profile_ribbon(ab, ts, b_stations, [M["GRASS"], M["GRASS"], M["GRASS"]], [3.2, 3.2, 3.2])

    #    D. FLAT SUMMER GRASS LAWN IN FRONT OF MUSIKSCHULE FLUSH WITH NORTH BEIGE SIDEWALK & HORIZONTAL PLINTH (step_58_shot_4!)
    ms_stations = []
    cum_ms = 0.0
    y_musik_plinth_base = ts.surface_y(596.0, -325.2, mode="road") - ts.anc_y + 0.15
    for i, mx in enumerate(range(554, 637, 2)):
        s = prof.get(mx)
        if not s:
            continue
        asph_ms = ag.exact_fea_slice(float(mx), s["z_est"], half_span=12.0)
        z_ed_ms = asph_ms[0][0] if asph_ms else s["z_n"]
        z_s_edge = z_ed_ms - 3.82
        z_n_edge = -348.2
        if z_n_edge >= z_s_edge - 1.0 or ag.hit_box(float(mx), z_s_edge, pad=0.25):
            continue
        if i > 0:
            cum_ms += 2.0
        y_rd_ms = ts.surface_y(float(mx), z_ed_ms + 0.45, mode="road") - ts.anc_y
        y_s = y_rd_ms + 0.128
        y_n = min(y_s + 0.035, y_musik_plinth_base)
        ms_stations.append((cum_ms, [
            (*uc.w2l_xy(ts, float(mx), z_n_edge - 0.15), y_n - 0.45),
            (*uc.w2l_xy(ts, float(mx), z_n_edge), y_n),
            (*uc.w2l_xy(ts, float(mx), z_s_edge), y_s),
        ]))
    if len(ms_stations) >= 2:
        add_profile_ribbon(ab, ts, ms_stations, [M["MEADOW_GRASS"], M["MEADOW_GRASS"]], [2.0, 2.6])

    # Low clipped green forecourt hedges in front of Polizeirevier white utility signs (step_75_shot_3 right!)
    pol_fg_shrubs = [(float(x_pf), -358.8) for x_pf in np.linspace(696.0, 712.0, 9)]
    stats["hedges"] += add_lush_shrub_mounds(ab, ts, ag, pol_fg_shrubs, rx=0.95, ry=0.75, height=0.68,
                                             inner_mat=M["SHRUB_INNER"], leaf_mat=M["SHRUB_LEAF"], mulch_mat=M["MULCH"], seed=7509, card_size=0.38, pad=1.0)

    # 5. RUDOLF-DIESEL-STRASSE / P4 SIGNALIZED JUNCTION (x=518..556, step_50_shot_1/3/4 & step_58_shot_3!)
    #    A. Flush red-painted asphalt cycle crossings (+0.016m paint overlay!) + white dashed borders & bike stencils!
    #       Every corner vertex is sampled at its OWN local FSB road height (+0.016..0.020m) => Gate 3 hover <=0.020m!
    def _add_cycle_crossing(pts_c, half_w=1.08, n_dashes=9, bike_xy=None):
        # Dense resample along polyline (~1.1m segments) so cross-slope dips are tracked per-vertex
        dense = []
        for i_seg in range(len(pts_c) - 1):
            ax_c, az_c = pts_c[i_seg]
            bx_c, bz_c = pts_c[i_seg + 1]
            seg_l = math.hypot(bx_c - ax_c, bz_c - az_c)
            n_sub = max(2, int(math.ceil(seg_l / 1.1)))
            for k_s in range(n_sub):
                if i_seg > 0 and k_s == 0:
                    continue
                t_s = k_s / float(n_sub)
                dense.append((ax_c + t_s * (bx_c - ax_c), az_c + t_s * (bz_c - az_c)))
        dense.append(pts_c[-1])
        stations = []
        cum = 0.0
        prev_d = None
        for cx, cz in dense:
            if prev_d is not None:
                cum += math.hypot(cx - prev_d[0], cz - prev_d[1])
            prev_d = (cx, cz)
            # Perpendicular lateral unit vector
            stations.append((cum, cx, cz))
        st_prof = []
        for idx_s, (cum_s, cx, cz) in enumerate(stations):
            i0 = max(0, idx_s - 1)
            i1 = min(len(stations) - 1, idx_s + 1)
            tx_c = stations[i1][1] - stations[i0][1]
            tz_c = stations[i1][2] - stations[i0][2]
            tl_c = math.hypot(tx_c, tz_c) or 1.0
            nx_c, nz_c = -tz_c / tl_c, tx_c / tl_c
            x_l, z_l = cx - nx_c * half_w, cz - nz_c * half_w
            x_r, z_r = cx + nx_c * half_w, cz + nz_c * half_w
            y_l = ts.surface_y(x_l, z_l, mode="road") - ts.anc_y + 0.016
            y_r = ts.surface_y(x_r, z_r, mode="road") - ts.anc_y + 0.016
            lxl, lyl = uc.w2l_xy(ts, x_l, z_l)
            lxr, lyr = uc.w2l_xy(ts, x_r, z_r)
            st_prof.append((cum_s, [(lxl, lyl, y_l), (lxr, lyr, y_r)]))
        add_profile_ribbon(ab, ts, st_prof, [M["CYCLE_RED"]], [2.0])
        for k in range(n_dashes):
            t = (k + 0.35) / float(n_dashes)
            px = pts_c[0][0] + t * (pts_c[-1][0] - pts_c[0][0])
            pz = pts_c[0][1] + t * (pts_c[-1][1] - pts_c[0][1])
            for dz_e in (-half_w - 0.12, half_w + 0.12):
                corners_d = [(px - 0.44, pz + dz_e - 0.14), (px + 0.44, pz + dz_e - 0.14),
                             (px + 0.44, pz + dz_e + 0.14), (px - 0.44, pz + dz_e + 0.14)]
                qd = []
                for qx, qz in corners_d:
                    yq = ts.surface_y(qx, qz, mode="road") - ts.anc_y + 0.019
                    lxq, lyq = uc.w2l_xy(ts, qx, qz)
                    qd.append(Vector((lxq, lyq, yq)))
                ab.add_quad(qd[0], qd[1], qd[2], qd[3], [(0, 0), (1, 0), (1, 1), (0, 1)], M["PAINT_W"])
        if bike_xy is not None:
            bx_c, bz_c = bike_xy
            corners_b = [(bx_c - 0.85, bz_c - 0.65), (bx_c + 0.85, bz_c - 0.65),
                         (bx_c + 0.85, bz_c + 0.65), (bx_c - 0.85, bz_c + 0.65)]
            qb = []
            for qx, qz in corners_b:
                yq = ts.surface_y(qx, qz, mode="road") - ts.anc_y + 0.021
                lxq, lyq = uc.w2l_xy(ts, qx, qz)
                qb.append(Vector((lxq, lyq, yq)))
            ab.add_sign_quad(qb[0], qb[1], qb[2], qb[3], "cycle_bike", M["SIGNS"])

    # West-end cycle crossing x <= 549.5 is owned by Z2 (removed duplicate UF2 crossing here to stop z-fighting).
    # Note: Europaplatz Roundabout white zebra crosswalks are already present in native .fsb mark_pos!

    #    B. Triangular Block-Paved Splitter Island in Rudolf-Diesel-Strasse South Throat (step_50_shot_1!)
    #       Probe non-asphalt pocket cleanly around x=[535..546], z=[-304..-290] so ground_road_hits == 0!
    spl_pts = []
    for wz_s in np.arange(-302.5, -290.5, 1.0):
        # Scan x across Rudolf-Diesel throat for non-asphalt island center
        free_xs = [wx_s for wx_s in np.arange(532.0, 548.0, 0.25) if not ag.hit_box(float(wx_s), float(wz_s), pad=0.25)]
        # Keep only interior pocket (asphalt exists BOTH west and east of it!)
        asph_xs = [wx_s for wx_s in np.arange(524.0, 554.0, 0.5) if ag.hit_box(float(wx_s), float(wz_s), pad=0.10)]
        if free_xs and asph_xs:
            ax_min, ax_max = min(asph_xs), max(asph_xs)
            inner = [x for x in free_xs if ax_min + 2.0 < x < ax_max - 2.0]
            if len(inner) >= 4:
                spl_pts.append((0.5 * (min(inner) + max(inner)), float(wz_s), 0.5 * (max(inner) - min(inner))))
    if len(spl_pts) >= 2:
        spl_st = []
        cum_s = 0.0
        for i, (sx, sz, shw) in enumerate(spl_pts):
            if i > 0:
                cum_s += math.hypot(sx - spl_pts[i - 1][0], sz - spl_pts[i - 1][1])
            yr = ts.surface_y(sx, sz, mode="road") - ts.anc_y
            yt = max(ts.surface_y(sx, sz, mode="max_ground") - ts.anc_y + 0.015, yr + 0.075)
            hw_u = max(0.35, min(1.40, shw - 0.12))
            # Heading South (+Z world = -Y Blender): profile East -> West for +Z normal!
            spl_st.append((cum_s, [
                (*uc.w2l_xy(ts, sx + hw_u, sz), yr + 0.008),
                (*uc.w2l_xy(ts, sx + hw_u - 0.16, sz), yt),
                (*uc.w2l_xy(ts, sx - hw_u + 0.16, sz), yt),
                (*uc.w2l_xy(ts, sx - hw_u, sz), yr + 0.008),
            ]))
        add_profile_ribbon(ab, ts, spl_st, [M["CURB"], M["BEIGE_PAVE"], M["CURB"]], [0.9, 1.8, 0.9])
        # Keep-right sign + yield sign on splitter island nose (step_50_shot_1!)
        sx0, sz0, _ = spl_pts[0]
        if add_sign_post(ab, ts, ag, sx0, sz0 + 0.6, "z222", 0.0, M["GALV_STEEL"], M["SIGNS"], M["SIGN_BACK"], w=0.58, h=0.58, pole_h=1.65):
            stats["signs"] += 1

    #    C. REAL 3D GERMAN TRAFFIC LIGHTS (Lichtsignalanlagen via ultra_pbr_kit.add_german_traffic_light!)
    #       Cantilevered arms sit at +5.25..5.75m (strictly >= 5.0m overhead clearance over roadway!),
    #       and every pole base sits strictly outside mat=0 asphalt (ground_road_hits == 0)!
    tl_specs = [
        # (wx, wz, yaw_deg, cantilever) — yaw_deg: +X local faces approaching traffic!
        # Eastbound approach (West side of junction, facing West = 180 deg, cantilever arm extends +Y = North over EB lane!)
        (516.0, -303.4, 180.0, True),
        # Eastbound secondary pole on central median tip (facing West = 180 deg, step_50_shot_4!)
        (553.0, 0.5 * (prof[553]["z_med_n"] + prof[553]["z_med_s"]), 180.0, False),
        # Eastbound secondary pole on south sidewalk east of junction (facing West = 180 deg, step_50_shot_4!)
        (550.5, -303.9, 180.0, False),
        # Westbound approach (East side of junction on north sidewalk, facing East = 0 deg, cantilever arm extends +Y = South? Wait: local +Y at yaw=0 is Blender +Y = North! So use yaw=0 for facing East & place cantilever on south or use pole!)
        (550.5, -320.6, 0.0, False),
        # Westbound secondary pole on median tip (facing East = 0 deg, step_58_shot_3!)
        (554.5, 0.5 * (prof[554]["z_med_n"] + prof[554]["z_med_s"]), 0.0, False),
        # Westbound far-side pole on north sidewalk west of junction (facing East = 0 deg)
        (516.0, -316.0, 0.0, False),
    ]
    for tx_l, tz_l, yaw_d, cant in tl_specs:
        if ag.hit_box(tx_l, tz_l, pad=0.25):
            continue
        ztl = ts.surface_y(tx_l, tz_l, mode="max_ground") - ts.anc_y
        if abs(tx_l - 550.5) < 0.01 and abs(tz_l + 303.9) < 0.01:
            ztl = 213.405 - ts.anc_y
        lx, ly = uc.w2l_xy(ts, tx_l, tz_l)
        upk.add_german_traffic_light(
            ab.bm, ab.uv, (lx, ly, ztl), math.radians(yaw_d),
            M["GALV_STEEL"], M["ANTHRACITE"], M["TL_RED"], M["TL_AMBER"], M["TL_GREEN"],
            cantilever=cant,
        )
        stats["traffic_lights"] += 1

    # 6. StVO SIGNAGE, SPLITTER ISLAND 3-SIGN STACK, LEFT FOREGROUND BACK-FACING SIGNPOST, CABINETS & LED STREETLAMPS
    if add_splitter_sign_stack(ab, ts, ag, 738.20, -347.62, -90.0, M["GALV_STEEL"], M["SIGNS"], M["SIGN_BACK"], force=True):
        stats["signs"] += 3
    if add_back_facing_double_signpost(ab, ts, ag, 751.25, -345.05, 95.0, M["GALV_STEEL"], M["SIGNS"], M["ANTHRACITE"]):
        stats["signs"] += 2

    sign_list = [
        (547.0, _e_north_z(547) - 4.8, "p4_sign", 0.0, 0.85, 1.25, 2.25, None),
        (541.5, _e_north_z(541) - 5.2, "z30_zone", 0.0, 0.56, 0.56, 2.20, None),
        (556.0, 0.5 * (prof[556]["z_med_n"] + prof[556]["z_med_s"]), "z222", 90.0, 0.58, 0.58, 1.65, None),
        (556.0, 0.5 * (prof[556]["z_med_n"] + prof[556]["z_med_s"]), "z283_nostop", -90.0, 0.56, 0.56, 2.28, None),
        (668.0, 0.5 * (prof[668]["z_med_n"] + prof[668]["z_med_s"]), "z222", -90.0, 0.58, 0.58, 1.75, None),
        (685.5, 0.5 * (prof[686]["z_med_n"] + prof[686]["z_med_s"]), "z222", 90.0, 0.58, 0.58, 1.75, None),
        (685.5, 0.5 * (prof[686]["z_med_n"] + prof[686]["z_med_s"]), "z283_nostop", 90.0, 0.56, 0.56, 2.38, None),
        (696.0, _e_north_z(696) - 4.2, "p2_sign", -85.0, 0.54, 1.05, 1.85, None),
        (674.0, _e_north_z(674) - 3.0, "z350_walk", -90.0, 0.62, 0.62, 2.45, None),
        (704.0, -341.0, "z222", 90.0, 0.56, 0.56, 1.45, None),
        (703.0, -334.0, "z215_rbt", 90.0, 0.60, 0.60, 2.15, "z205_yield"),
        (735.65, -347.20, "z222", 90.0, 0.56, 0.56, 1.38, None),
        (743.55, -356.05, "z350_walk", -90.0, 0.66, 0.66, 2.30, None),
        (742.60, -360.15, "p2_sign", -86.0, 0.56, 1.12, 1.82, None),
        (733.20, -356.35, "z205_yield", -90.0, 0.62, 0.62, 2.42, "z215_rbt"),
        (632.0, _e_south_z(632) + 1.5, "z314_p", 90.0, 0.58, 0.58, 2.25, "p_arrow_sub"),
        (578.0, _e_north_z(578) - 1.5, "z314_p", -90.0, 0.58, 0.58, 2.25, "p_arrow_sub"),
    ]
    for sx, sz, sk, syaw, sw, sh, sph, subk in sign_list:
        if add_sign_post(ab, ts, ag, sx, sz, sk, syaw, M["GALV_STEEL"], M["SIGNS"], M["SIGN_BACK"], w=sw, h=sh, pole_h=sph, sub_key=subk):
            stats["signs"] += 1

    # Utility cabinets & sleek street waste bins along boulevard (NO false knee-high grey sign/bin on Musikschule lawn!)
    for ux, side in [(562.0, "north"), (656.0, "south")]:
        uz = (_e_north_z(ux) - 4.0) if side == "north" else (_e_south_z(ux) + 4.0)
        add_utility_cabinet(ab, ts, ag, ux, uz, 0.0, M["CURB"], M["CABINET_GREY"], M["ANTHRACITE"])
    for bx_w, side in [(614.0, "south"), (650.0, "south")]:
        bz_w = (_e_south_z(bx_w) + 3.6) if side == "south" else (_e_north_z(bx_w) - 3.6)
        if not ag.hit_box(bx_w, bz_w, pad=0.45):
            zw = ts.surface_y(bx_w, bz_w, mode="max_ground") - ts.anc_y
            lx, ly = uc.w2l_xy(ts, bx_w, bz_w)
            cw = Vector((lx, ly, 0.0))
            ab.add_cyl(cw + UP * (zw - 0.1), cw + UP * (zw + 1.05), 0.032, 0.032, 6, M["GALV_STEEL"])
            ab.add_obox(cw + Vector((0.0, 0.0, zw + 0.65)), Vector((1, 0, 0)), Vector((0, 1, 0)),
                        -0.18, 0.18, -0.14, 0.14, -0.26, 0.26, M["ANTHRACITE"], uv=1.0, skip_bottom=False)

    # Hero galvanized streetlamp pole in front of Musikschule at x_screen ~ 20% (wx=596.3, step_58_shot_4!) + small white pole plaque!
    ms_lamp_x = 596.3
    asph_ml = ag.exact_fea_slice(ms_lamp_x, prof[596]["z_est"], half_span=12.0)
    if asph_ml:
        ms_lamp_z = asph_ml[0][0] - 3.82
        if not ag.hit_box(ms_lamp_x, ms_lamp_z, pad=0.65):
            add_sleek_german_led_lamp(ab, ts, ms_lamp_x, ms_lamp_z, "north", M["GALV_STEEL"], M["ANTHRACITE"])
            zml = ts.surface_y(ms_lamp_x, ms_lamp_z, mode="max_ground") - ts.anc_y
            mllx, mlly = uc.w2l_xy(ts, ms_lamp_x, ms_lamp_z)
            ab.add_obox(Vector((mllx, mlly, 0.0)), Vector((1, 0, 0)), Vector((0, -1, 0)),
                        -0.06, 0.06, 0.04, 0.08, zml + 1.85, zml + 2.42, M["PAINT_W"], uv=1.0, skip_bottom=False)
            stats["lamps"] += 1

    # Single streetlamp pole on East Roundabout inbound approach (step_75_shot_3 right-center! Replaces awkward 1.4m twin pair)
    for tlx_e, tlz_e in [(745.2, -356.55)]:
        if not ag.hit_box(tlx_e, tlz_e, pad=0.60):
            add_sleek_german_led_lamp(ab, ts, tlx_e, tlz_e, "north", M["GALV_STEEL"], M["ANTHRACITE"])
            stats["lamps"] += 1

    # Sleek tapered German LED streetlamps on BOTH sides of East Boulevard (strictly x <= 776!)
    for lx_w in [556, 576, 624, 658, 690, 710, 735, 766]:
        s = prof.get(lx_w)
        if not s:
            continue
        for side in ("north", "south"):
            if side == "north" and lx_w == 735:
                continue
            asph_l = ag.exact_fea_slice(float(lx_w), s["z_est"], half_span=14.0)
            if not asph_l:
                continue
            z_ed_l = asph_l[0][0] if side == "north" else asph_l[-1][1]
            lz_w = (z_ed_l - 3.65) if side == "north" else (z_ed_l + 3.65)
            if not ag.hit_box(lx_w, lz_w, pad=0.65):
                add_sleek_german_led_lamp(ab, ts, float(lx_w), lz_w, side, M["GALV_STEEL"], M["ANTHRACITE"])
                stats["lamps"] += 1

    # Clear random procedural FSB trees strictly from paved east sidewalks & medians
    for cx0 in range(548, 774, 30):
        cx1 = min(776, cx0 + 30)
        sm = prof.get((cx0 + cx1) // 2)
        if sm:
            xm_e = float((cx0 + cx1) // 2)
            clear_trees.append({"minX": float(cx0), "maxX": float(cx1), "minZ": round(_e_north_z(xm_e) - 4.4, 1), "maxZ": round(_e_south_z(xm_e) + 4.4, 1)})

    res = uc.export_uf2_glb("uf2_fea_streetscape_east", ab, mats, stats)
    res["clear_trees"] = clear_trees
    res["tree_pits"] = east_tree_pits
    return res


def main():
    with open(uc.Z3_DATA_JSON, "r", encoding="utf-8") as f:
        data = json.load(f)
    print("Building exact analytical .fsb GM_ASPHALT triangle guard...")
    ag = AsphaltGuard()

    colls = []
    r4 = build_streetscape_west(data, ag, colls)
    r5 = build_streetscape_east(data, ag, colls)
    out_p = os.path.join(uc.EXPORT_DIR, "street_summary.json")
    with open(out_p, "w", encoding="utf-8") as f:
        json.dump({"glbs": [r4, r5], "collisions": colls}, f, indent=2, ensure_ascii=True)
    print("Wrote streetscape summary ->", out_p)


if __name__ == "__main__":
    main()
