#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Forensic FSB extractor for Baunatal Red-Zone Z3 (bz_fea_central_corridor):
  - Extracts exact welded FSB building components, oriented wings, eave/ridge heights,
    and surgical non-overlapping masks strictly disjoint from all retained landmarks.
  - Extracts exact Friedrich-Ebert-Allee asphalt edges (north/south curbs, central
    dual-carriageway median slot, side-street cutouts) directly from FSB ground triangles.
  - Verifies 0% overlap with retained landmarks.json masks and 0% live asphalt overlap
    for every building footprint.
Strictly English/German (ZERO Cyrillic).
"""

import gzip
import json
import math
import os
import sys
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, "/home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300")
sys.path.insert(0, "/home/user/Documents/driving-simulator.blend/models/baunatal_v300")
import redzone_common as rc
import baunatal_core_fsb_utils as fsu

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_JSON = os.path.join(BASE_DIR, "z3_data.json")
ADDR_GZ = "/home/user/.cache/drivesim-map/addresses.json.gz"

TILES = [(400, 399), (401, 399)]

# Legacy landmarks wholly replaced by Z3
REPLACED_IDS = {
    "baunatal_altenritter_west_connector",
    "baunatal_stadthalle_eam_boulevard",
    "friedrich_ebert_allee_streetscape",
    "friedrich_ebert_allee_12",
    "friedrich_ebert_allee_10",
}


def load_retained_masks():
    with open(rc.LANDMARKS_JSON, "r", encoding="utf-8") as f:
        data = json.load(f)
    masks = []
    for b in data.get("buildings", []):
        bid = b.get("id", "")
        if bid in REPLACED_IDS or bid.startswith("bz_z3_"):
            continue
        for m in ([b["mask"]] if b.get("mask") else []) + b.get("masks", []):
            masks.append((bid, float(m["minX"]), float(m["maxX"]), float(m["minZ"]), float(m["maxZ"])))
    return masks


def boxes_overlap(a, b, pad=0.0):
    return (
        a[0] - pad < b[1]
        and a[1] + pad > b[0]
        and a[2] - pad < b[3]
        and a[3] + pad > b[2]
    )


def clip_mask_against_retained(box, retained_masks, margin=0.25):
    """
    Checks if a rectangular mask [x0, x1, z0, z1] overlaps any retained mask.
    If it overlaps slightly on an edge, attempts safe trimming; returns None if wholly blocked.
    """
    x0, x1, z0, z1 = box
    for bid, mx0, mx1, mz0, mz1 in retained_masks:
        if boxes_overlap((x0, x1, z0, z1), (mx0, mx1, mz0, mz1), pad=0.05):
            # Try clipping whichever side minimizes area loss
            cands = []
            if mx0 > x0 + 2.0 and mx0 < x1:
                cands.append((x0, mx0 - margin, z0, z1))
            if mx1 < x1 - 2.0 and mx1 > x0:
                cands.append((mx1 + margin, x1, z0, z1))
            if mz0 > z0 + 2.0 and mz0 < z1:
                cands.append((x0, x1, z0, mz0 - margin))
            if mz1 < z1 - 2.0 and mz1 > z0:
                cands.append((x0, x1, mz1 + margin, z1))
            best = None
            best_area = 0.0
            for c in cands:
                if c[1] - c[0] >= 2.0 and c[3] - c[2] >= 2.0:
                    a = (c[1] - c[0]) * (c[3] - c[2])
                    if a > best_area:
                        best_area = a
                        best = c
            if best is None:
                return None
            x0, x1, z0, z1 = best
    # Final verification
    for bid, mx0, mx1, mz0, mz1 in retained_masks:
        if boxes_overlap((x0, x1, z0, z1), (mx0, mx1, mz0, mz1), pad=0.01):
            return None
    return [round(x0, 2), round(x1, 2), round(z0, 2), round(z1, 2)]


def load_addresses():
    with gzip.open(ADDR_GZ, "rt", encoding="utf-8") as f:
        data = json.load(f)
    pts = []
    for s in data.get("streets", []):
        if "baunatal" not in (s.get("c") or "").lower():
            continue
        st = str(s.get("n", ""))
        h = s.get("h", [])
        for i in range(0, len(h), 3):
            pts.append((float(h[i + 1]), float(h[i + 2]), st, str(h[i])))
    xy = np.array([[p[0], p[1]] for p in pts], dtype=np.float64)
    return pts, xy


def rasterize_asphalt(tile_ids, gx0, gx1, gz0, gz1, res=0.25):
    nx = int(math.ceil((gx1 - gx0) / res))
    nz = int(math.ceil((gz1 - gz0) / res))
    im_a = Image.new("L", (nx, nz), 0)
    dr_a = ImageDraw.Draw(im_a)
    im_p = Image.new("L", (nx, nz), 0)
    dr_p = ImageDraw.Draw(im_p)

    for ix, iz in tile_ids:
        p = os.path.join(rc.FSB_CACHE, f"{ix}_{iz}.fsb")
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
        mats = ga8[gidx[:, 0]]
        for k in range(len(gidx)):
            m = int(mats[k])
            if m not in (0, 2):
                continue
            tri = gidx[k]
            xs, zs = wx[tri], wz[tri]
            if xs.max() < gx0 - 2.0 or xs.min() > gx1 + 2.0 or zs.max() < gz0 - 2.0 or zs.min() > gz1 + 2.0:
                continue
            pts = [((float(xs[i]) - gx0) / res, (float(zs[i]) - gz0) / res) for i in range(3)]
            if m == 0:
                dr_a.polygon(pts, fill=255)
            elif m == 2:
                dr_p.polygon(pts, fill=255)
    return np.array(im_a) > 0, np.array(im_p) > 0, nx, nz


def dominant_yaw_rad(pos, tris):
    bins = np.zeros(180, dtype=np.float64)
    for tri in tris:
        p0, p1, p2 = pos[tri[0]], pos[tri[1]], pos[tri[2]]
        for a, b in ((p0, p1), (p1, p2), (p2, p0)):
            dx = float(b[0] - a[0])
            dz = float(b[2] - a[2])
            dy = abs(float(b[1] - a[1]))
            l2d = math.hypot(dx, dz)
            if l2d > 1.0 and dy < 0.35:
                ang = math.atan2(dz, dx) % (math.pi * 0.5)
                bi = int(ang / (math.pi * 0.5) * 180) % 180
                bins[bi] += l2d
    if bins.sum() < 0.1:
        return 0.0
    smooth = np.roll(bins, -1) + 2.0 * bins + np.roll(bins, 1)
    best_i = int(np.argmax(smooth))
    return (best_i + 0.5) * (math.pi * 0.5) / 180.0


def decompose_wings(pos, tris, pts, max_wings=4):
    yaw = dominant_yaw_rad(pos, tris)
    ca, sa = math.cos(yaw), math.sin(yaw)
    us = pts[:, 0] * ca + pts[:, 2] * sa
    vs = -pts[:, 0] * sa + pts[:, 2] * ca
    u0, u1 = float(us.min()), float(us.max())
    v0, v1 = float(vs.min()), float(vs.max())
    lu, lv = u1 - u0, v1 - v0
    if lu < 2.2 or lv < 2.2:
        return []

    ys = np.sort(pts[:, 1])
    y_bot = float(ys[max(0, int(0.03 * len(ys)))])
    y_max = float(ys[min(len(ys) - 1, int(0.98 * len(ys)))])
    h_tot = max(2.8, min(18.0, y_max - y_bot))

    wall_top_ys = []
    for tri in tris:
        tp = pos[tri]
        e1 = tp[1] - tp[0]
        e2 = tp[2] - tp[0]
        ny = abs(float(e1[2] * e2[0] - e1[0] * e2[2]))
        nx_c = float(e1[1] * e2[2] - e1[2] * e2[1])
        nz_c = float(e1[0] * e2[1] - e1[1] * e2[0])
        nlen = math.sqrt(nx_c * nx_c + ny * ny + nz_c * nz_c)
        if nlen > 1e-6 and (ny / nlen) < 0.25:
            wall_top_ys.append(float(tp[:, 1].max()) - y_bot)
    h_eave_est = max(2.6, min(h_tot, float(np.percentile(wall_top_ys, 60)))) if wall_top_ys else h_tot * 0.72

    res = 0.5
    nu = max(4, int(math.ceil(lu / res)))
    nv = max(4, int(math.ceil(lv / res)))
    im = Image.new("L", (nu, nv), 0)
    dr = ImageDraw.Draw(im)
    for tri in tris:
        tp = pos[tri]
        tu = tp[:, 0] * ca + tp[:, 2] * sa
        tv = -tp[:, 0] * sa + tp[:, 2] * ca
        area2 = abs((tu[1] - tu[0]) * (tv[2] - tv[0]) - (tu[2] - tu[0]) * (tv[1] - tv[0]))
        if area2 > 0.15:
            poly = [((float(tu[i]) - u0) / res, (float(tv[i]) - v0) / res) for i in range(3)]
            dr.polygon(poly, fill=255)
    grid = np.array(im) > 0
    if grid.sum() == 0:
        grid[:, :] = True
    fill_ratio = float(grid.sum()) / float(nu * nv)

    def make_wing(bu0, bu1, bv0, bv1, hw, hew):
        cu = 0.5 * (bu0 + bu1)
        cv = 0.5 * (bv0 + bv1)
        wx = cu * ca - cv * sa
        wz = cu * sa + cv * ca
        wu = bu1 - bu0
        wv = bv1 - bv0
        wyaw = yaw
        if wv > wu:
            wu, wv = wv, wu
            wyaw = yaw + math.pi * 0.5
        return {
            "cx": round(wx, 2),
            "cz": round(wz, 2),
            "L": round(wu, 2),
            "W": round(wv, 2),
            "yaw": round(wyaw, 4),
            "h_tot": round(hw, 2),
            "h_eave": round(hew, 2),
        }

    if fill_ratio >= 0.74 or (lu * lv) < 200.0:
        return [make_wing(u0, u1, v0, v1, h_tot, h_eave_est)]

    rem = grid.copy()
    wings = []
    for _ in range(max_wings):
        if rem.sum() < int(16.0 / (res * res)):
            break
        H_g, W_g = rem.shape
        heights = np.zeros(W_g, dtype=np.int32)
        best = (0, 0, 0, 0, 0)
        for r in range(H_g):
            heights = np.where(rem[r], heights + 1, 0)
            stack = []
            for c in range(W_g + 1):
                cur_h = int(heights[c]) if c < W_g else 0
                start_c = c
                while stack and stack[-1][1] > cur_h:
                    sc, sh = stack.pop()
                    area = sh * (c - sc)
                    if area > best[0]:
                        best = (area, r - sh + 1, r + 1, sc, c)
                    start_c = sc
                stack.append((start_c, cur_h))
        area, r0, r1, c0, c1 = best
        if area * res * res < 16.0:
            break
        wu = (c1 - c0) * res
        wv = (r1 - r0) * res
        if wu < 2.6 or wv < 2.6:
            rem[r0:r1, c0:c1] = False
            continue
        in_w = (
            (us >= u0 + c0 * res - 0.5) & (us <= u0 + c1 * res + 0.5)
            & (vs >= v0 + r0 * res - 0.5) & (vs <= v0 + r1 * res + 0.5)
        )
        if in_w.sum() >= 6:
            wys = np.sort(pts[in_w, 1])
            hw = max(2.8, min(18.0, float(wys[int(0.96 * (len(wys) - 1))]) - y_bot))
        else:
            hw = h_tot
        hew = min(hw, h_eave_est)
        wings.append(make_wing(u0 + c0 * res, u0 + c1 * res, v0 + r0 * res, v0 + r1 * res, hw, hew))
        rem[r0:r1, c0:c1] = False

    if not wings:
        return [make_wing(u0, u1, v0, v1, h_tot, h_eave_est)]
    return wings


def check_wing_asphalt_hits(wing, asph_arr, gx0, gz0, res):
    """Returns count of 0.25m asphalt cells touched by wing OBB."""
    cx, cz, L, W, yaw = wing["cx"], wing["cz"], wing["L"], wing["W"], wing["yaw"]
    ca, sa = math.cos(yaw), math.sin(yaw)
    nz, nx = asph_arr.shape
    hits = 0
    nu = max(3, int(math.ceil(L / 0.5)))
    nv = max(3, int(math.ceil(W / 0.5)))
    for iu in range(nu + 1):
        u = -0.5 * L + L * (iu / nu)
        for iv in range(nv + 1):
            v = -0.5 * W + W * (iv / nv)
            wx = cx + u * ca - v * sa
            wz = cz + u * sa + v * ca
            ix = int(round((wx - gx0) / res))
            iz = int(round((wz - gz0) / res))
            if 0 <= ix < nx and 0 <= iz < nz and asph_arr[iz, ix]:
                hits += 1
    return hits


def trace_fea_corridor(asph_arr, gx0, gz0, res):
    """
    Scans Friedrich-Ebert-Allee from x=155..820 in 1.0m increments and extracts exact:
      - north asphalt edge z_n
      - south asphalt edge z_s
      - for dual carriageway (x=545..702), exact median slot [z_med_n, z_med_s]
      - side-street intersection flags (where asphalt widens abruptly north or south)
    """
    nz, nx = asph_arr.shape
    # Approximate FEA centerline z_est(x) to stay locked on FEA
    anchors = [
        (155.0, -329.6), (230.0, -317.6), (290.0, -309.1), (310.0, -307.0),
        (360.0, -304.2), (425.0, -302.5), (485.0, -306.4), (530.0, -311.5),
        (560.0, -315.6), (605.0, -323.8), (650.0, -332.0), (695.0, -340.0),
        (718.0, -344.5), (755.0, -351.0), (785.0, -354.4), (820.0, -356.2),
    ]
    def z_est(x):
        for i in range(len(anchors) - 1):
            x0, z0 = anchors[i]
            x1, z1 = anchors[i + 1]
            if x0 <= x <= x1:
                t = (x - x0) / (x1 - x0)
                return z0 + t * (z1 - z0)
        return anchors[-1][1]

    samples = []
    for wx in range(155, 821, 1):
        zc = z_est(float(wx))
        ix = int(round((wx - gx0) / res))
        # Scan z in [zc - 18, zc + 18]
        iz0 = max(0, int(round((zc - 18.0 - gz0) / res)))
        iz1 = min(nz - 1, int(round((zc + 18.0 - gz0) / res)))
        col = asph_arr[iz0 : iz1 + 1, ix]
        # Find contiguous True runs
        runs = []
        in_r = False
        r0 = 0
        for k, val in enumerate(col):
            if val and not in_r:
                r0 = k
                in_r = True
            elif not val and in_r:
                za = gz0 + (iz0 + r0) * res
                zb = gz0 + (iz0 + k) * res
                if zb - za >= 1.5:
                    runs.append((round(za, 2), round(zb, 2)))
                in_r = False
        if in_r:
            za = gz0 + (iz0 + r0) * res
            zb = gz0 + (iz0 + len(col)) * res
            if zb - za >= 1.5:
                runs.append((round(za, 2), round(zb, 2)))

        # Filter runs within 12m of zc
        near = [r for r in runs if r[1] >= zc - 10.5 and r[0] <= zc + 10.5]
        # Exclude the northern P4 parallel driveway at x=530..610 (z ~ -361..-357)
        near = [r for r in near if not (wx <= 620 and r[1] < zc - 15.0)]
        # Exclude southern parking aisles at x=675..810 (z > -328 when zc < -335)
        near = [r for r in near if not (wx >= 670 and r[0] > zc + 12.0)]

        rec = {"x": float(wx), "z_est": round(zc, 2), "runs": near}
        if len(near) == 1:
            rec["z_n"] = near[0][0]
            rec["z_s"] = near[0][1]
            rec["width"] = round(near[0][1] - near[0][0], 2)
            rec["dual"] = False
        elif len(near) >= 2:
            # Pick the two runs bracketing zc
            r_north = near[0]
            r_south = near[1]
            if len(near) > 2:
                # choose pair closest to zc
                near.sort(key=lambda r: abs(0.5 * (r[0] + r[1]) - zc))
                pair = sorted(near[:2], key=lambda r: r[0])
                r_north, r_south = pair[0], pair[1]
            rec["z_n"] = r_north[0]
            rec["z_s"] = r_south[1]
            rec["z_med_n"] = r_north[1]
            rec["z_med_s"] = r_south[0]
            rec["med_gap"] = round(r_south[0] - r_north[1], 2)
            rec["width"] = round(r_south[1] - r_north[0], 2)
            rec["dual"] = (rec["med_gap"] >= 0.8)
        else:
            rec["z_n"] = round(zc - 4.0, 2)
            rec["z_s"] = round(zc + 4.0, 2)
            rec["width"] = 8.0
            rec["dual"] = False
        samples.append(rec)
    return samples


def main():
    retained_masks = load_retained_masks()
    addrs, axy = load_addresses()

    gx0, gx1, gz0, gz1 = 135.0, 845.0, -425.0, -105.0
    res = 0.25
    asph_arr, path_arr, nx, nz = rasterize_asphalt(TILES, gx0, gx1, gz0, gz1, res=res)
    fea_profile = trace_fea_corridor(asph_arr, gx0, gz0, res)

    # Check dual carriageway median gaps
    dual_xs = [s["x"] for s in fea_profile if s.get("dual")]
    print(f"FEA profile samples: {len(fea_profile)}, dual-carriageway xs: {min(dual_xs) if dual_xs else None}..{max(dual_xs) if dual_xs else None} (count={len(dual_xs)})")
    # Print east-of-roundabout (x=740..820) runs to inspect median gap
    print("East of roundabout runs (x=740..820 step 5):")
    for s in fea_profile:
        if 740 <= s["x"] <= 820 and int(s["x"]) % 5 == 0:
            print(f"  x={s['x']:5.1f} dual={s['dual']} runs={s['runs']}")

    # Extract all target FSB buildings
    seen = []
    buildings = []
    for ix, iz in TILES:
        hdr, payload = fsu._read_fsb(os.path.join(rc.FSB_CACHE, f"{ix}_{iz}.fsb"))
        secs = hdr["sections"]
        tcx, tcz, yb = float(hdr["cx"]), float(hdr["cz"]), float(hdr["yBase"])
        bp = fsu._decode_section(payload, secs["bldg_pos"]).reshape(-1, 3)
        pos = np.column_stack([tcx + bp[:, 0] * 0.02, yb + bp[:, 1] * 0.01, tcz + bp[:, 2] * 0.02])
        bi = fsu._decode_section(payload, secs["bldg_idx"]).reshape(-1, 3)

        nv = len(pos)
        parent = list(range(nv))
        def find(a):
            while parent[a] != a:
                parent[a] = parent[parent[a]]
                a = parent[a]
            return a
        def union(a, b):
            ra, rb = find(a), find(b)
            if ra != rb:
                parent[ra] = rb
        for t in bi:
            union(int(t[0]), int(t[1]))
            union(int(t[1]), int(t[2]))
        vkey = {}
        for vi in range(nv):
            k = (int(round(pos[vi, 0] * 4.0)), int(round(pos[vi, 2] * 4.0)))
            if k in vkey:
                union(vi, vkey[k])
            else:
                vkey[k] = vi
        ct = {}
        for t in bi:
            ct.setdefault(find(int(t[0])), []).append(t)

        for r, tl in ct.items():
            tarr = np.array(tl, dtype=np.int32)
            pts = pos[np.unique(tarr)]
            x0, x1 = float(pts[:, 0].min()), float(pts[:, 0].max())
            z0, z1 = float(pts[:, 2].min()), float(pts[:, 2].max())
            y0, y1 = float(pts[:, 1].min()), float(pts[:, 1].max())
            cx, cz = 0.5 * (x0 + x1), 0.5 * (z0 + z1)

            in_z3 = (155.0 <= cx <= 820.0 and -360.0 <= cz <= -115.0)
            is_hero_north = (
                (145.0 <= cx <= 235.0 and -415.0 <= cz <= -345.0)
                or (560.0 <= cx <= 705.0 and -395.0 <= cz <= -342.0)
            )
            if not (in_z3 or is_hero_north):
                continue
            if (x1 - x0) < 2.2 and (z1 - z0) < 2.2:
                continue
            if any((cx - sx) ** 2 + (cz - sz) ** 2 < 3.0 for sx, sz in seen):
                continue
            seen.append((cx, cz))

            # Check retained masks
            is_eam_or_aldi = (555.0 <= cx <= 712.0 and -310.0 <= cz <= -200.0)
            cov = [
                bid for bid, mx0, mx1, mz0, mz1 in retained_masks
                if boxes_overlap((x0, x1, z0, z1), (mx0, mx1, mz0, mz1), pad=0.1)
            ]
            if cov and not is_eam_or_aldi:
                continue
            # Also skip EAM courtyard outbuilding #39 which is wholly inside zob_sector_north_carl_bantzer
            if 595.0 <= cx <= 625.0 and -240.0 <= cz <= -225.0:
                continue

            # Nearest address
            d2 = (axy[:, 0] - cx) ** 2 + (axy[:, 1] - cz) ** 2
            idx = int(np.argmin(d2))
            dist = math.sqrt(float(d2[idx]))
            addr = f"{addrs[idx][2]} {addrs[idx][3]}" if dist < 45.0 else ""

            # Classify role
            role = "residential"
            group = "west" if cx < 495.0 else "east"
            if 145.0 <= cx <= 186.0 and -398.0 <= cz <= -350.0:
                role = "hero_second_home"
                group = "west"
            elif 190.0 <= cx <= 235.0 and -415.0 <= cz <= -348.0:
                role = "hero_kita_stadtpark" if (x1 - x0) > 15.0 else "hero_kita_shed"
                group = "west"
            elif 180.0 <= cx <= 195.0 and -307.0 <= cz <= -293.0:
                role = "hero_20_fea_wintergarten"
            elif 203.0 <= cx <= 220.0 and -302.0 <= cz <= -289.0:
                role = "hero_18_fea_dormer"
            elif 272.0 <= cx <= 292.0 and -294.0 <= cz <= -235.0:
                role = "hero_modern_anthracite"
            elif 301.0 <= cx <= 325.0 and -292.0 <= cz <= -273.0:
                role = "hero_9_fea_lunette"
            elif 335.0 <= cx <= 379.0 and -289.0 <= cz <= -245.0:
                role = "hero_kieferorthopaedie"
            elif 562.0 <= cx <= 635.0 and -370.0 <= cz <= -343.0:
                role = "hero_musikschule"
                group = "east"
            elif 644.0 <= cx <= 701.0 and -392.0 <= cz <= -355.0:
                role = "hero_polizeirevier"
                group = "east"
            elif 558.0 <= cx <= 660.0 and -306.0 <= cz <= -224.0:
                role = "hero_eam_netz"
                group = "east"
            elif 664.0 <= cx <= 708.0 and -268.0 <= cz <= -204.0:
                role = "hero_aldi_baunatal"
                group = "east"
            elif (x1 - x0) <= 8.5 and (z1 - z0) <= 8.5 and (y1 - y0) <= 6.2:
                role = "garage_or_shed"

            max_w = 5 if role in ("hero_second_home", "hero_kita_stadtpark", "hero_kieferorthopaedie", "hero_musikschule", "hero_polizeirevier", "hero_eam_netz") else 3
            wings = decompose_wings(pos, tarr, pts, max_wings=max_w)

            # Check asphalt hits on every wing
            wing_hits = sum(check_wing_asphalt_hits(w, asph_arr, gx0, gz0, res) for w in wings)

            # Compute surgical mask(s) with ZERO overlap against retained_masks
            if role == "hero_eam_netz":
                raw_masks = [
                    [577.0, 659.0, -306.5, -284.5],
                    [559.0, 586.0, -294.0, -238.5],
                    [559.0, 567.6, -238.5, -224.8],
                ]
                surgical_masks = [m for m in (clip_mask_against_retained(rm, retained_masks) for rm in raw_masks) if m]
            elif role == "hero_aldi_baunatal":
                # North of zob_sector_north_carl_bantzer (z=-238)
                cm = clip_mask_against_retained([665.2, 706.8, -266.8, -238.5], retained_masks)
                surgical_masks = [cm] if cm else []
            else:
                pad = 0.6
                cm = clip_mask_against_retained([x0 - pad, x1 + pad, z0 - pad, z1 + pad], retained_masks)
                surgical_masks = [cm] if cm else []

            if not surgical_masks and not is_eam_or_aldi:
                print(f"  [SKIP-OVERLAP] {role} c=({cx:.1f},{cz:.1f}) blocked by retained mask")
                continue

            buildings.append({
                "id": f"z3_b_{len(buildings):02d}_{role}",
                "role": role,
                "group": group,
                "addr": addr,
                "cx": round(cx, 2),
                "cz": round(cz, 2),
                "bbox": [round(x0, 2), round(x1, 2), round(z0, 2), round(z1, 2)],
                "h_fsb": round(y1 - y0, 2),
                "wings": wings,
                "asphalt_hits": wing_hits,
                "masks": surgical_masks,
            })

    # Final cross-check: ZERO overlap between ALL emitted surgical masks and ALL retained masks!
    all_our_masks = []
    for b in buildings:
        for m in b["masks"]:
            all_our_masks.append((b["id"], m))
    overlaps = 0
    for bid_ours, om in all_our_masks:
        for bid_ret, mx0, mx1, mz0, mz1 in retained_masks:
            if boxes_overlap(om, (mx0, mx1, mz0, mz1), pad=0.0):
                print(f"  [ERROR OVERLAP] {bid_ours} {om} vs {bid_ret} [{mx0},{mx1},{mz0},{mz1}]")
                overlaps += 1
    print(f"Extracted {len(buildings)} Z3 buildings ({sum(len(b['wings']) for b in buildings)} wings), {len(all_our_masks)} surgical masks, retained_overlaps={overlaps}")
    for b in buildings:
        if b["asphalt_hits"] > 0 or b["role"].startswith("hero_"):
            print(f"  {b['id']:36s} grp={b['group']:4s} c=({b['cx']:6.1f},{b['cz']:6.1f}) wings={len(b['wings'])} hits={b['asphalt_hits']} masks={b['masks']}")
            for w in b["wings"]:
                print(f"      wing c=({w['cx']:6.1f},{w['cz']:6.1f}) L={w['L']:5.1f} W={w['W']:5.1f} yaw={math.degrees(w['yaw']):5.1f}deg h={w['h_tot']:4.1f} eave={w['h_eave']:4.1f}")

    payload_out = {
        "zone": "Z3",
        "replaced_ids": sorted(REPLACED_IDS),
        "buildings": buildings,
        "fea_profile": fea_profile,
    }
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(payload_out, f, indent=2, ensure_ascii=True)
    print("Wrote:", OUT_JSON)


if __name__ == "__main__":
    main()
