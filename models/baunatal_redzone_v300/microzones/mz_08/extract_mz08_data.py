#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
extract_mz08_data.py -- Extract exact FSB road edges, curb elevations and
building footprints for Microzone MZ-08 (North Altenritter Str. West curve).

Outputs microzones/mz_08/mz08_data.json (ASCII only).

Run:
  python3 /home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300/microzones/mz_08/extract_mz08_data.py
"""
import json
import math
import os
import sys

import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = os.path.dirname(os.path.dirname(BASE_DIR))
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
for _p in (BASE_DIR, REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import baunatal_core_fsb_utils as fsu
from mapkit.terrain_math import is_asphalt

TILES = [(400, 398)]
ANCHOR = (180.086, -731.13)


def gauss_smooth_1d(vals, sigma=1.6):
    arr = np.asarray(vals, dtype=np.float64)
    n = len(arr)
    out = np.empty(n)
    for i in range(n):
        d = np.arange(n) - i
        w = np.exp(-0.5 * (d / sigma) ** 2)
        out[i] = float((w * arr).sum() / w.sum())
    return out


def clear_of_asphalt(ts, x, z, step=0.06, max_tries=40):
    zz = float(z)
    for _ in range(max_tries):
        if not is_asphalt(ts, float(x), zz):
            return zz
        zz += step
    return zz


def extract_road_south_edge(ts, x0, x1, dx, center_fn, margin=0.26, sigma=2.0):
    """Extract smooth polyline along the south (max-z) edge of a road run."""
    xs = list(np.arange(x0, x1 + 1e-6, dx))
    raw = []
    for x in xs:
        zc = float(center_fn(x))
        # Find longest asphalt run containing zc
        zs = np.arange(zc - 4.5, zc + 4.5, 0.10)
        hits = [float(z) for z in zs if is_asphalt(ts, float(x), float(z))]
        if not hits:
            raw.append(None)
            continue
        raw.append(max(hits))
    # fill gaps
    last = None
    for i in range(len(raw)):
        if raw[i] is None:
            raw[i] = last
        else:
            last = raw[i]
    first = None
    for i in range(len(raw) - 1, -1, -1):
        if raw[i] is None:
            raw[i] = first
        else:
            first = raw[i]
    raw = np.array(raw, dtype=np.float64)
    sm = gauss_smooth_1d(raw, sigma=sigma)
    safe = np.maximum(sm + margin, raw + margin * 0.75)
    pts = []
    for i, x in enumerate(xs):
        z = clear_of_asphalt(ts, x, safe[i], step=0.05, max_tries=30)
        pts.append((round(float(x), 3), round(float(z), 3)))
    # final verify every station and midpoints
    bad = 0
    for i in range(len(pts)):
        x, z = pts[i]
        if is_asphalt(ts, x, z):
            bad += 1
        if i + 1 < len(pts):
            xm = 0.5 * (x + pts[i + 1][0])
            zm = 0.5 * (z + pts[i + 1][1])
            if is_asphalt(ts, xm, zm):
                bad += 1
    assert bad == 0, f"Asphalt hits on extracted edge polyline: {bad}"
    return pts


def extract_road_north_edge(ts, x0, x1, dx, center_fn, margin=0.26, sigma=2.0):
    """Extract smooth polyline along the north (min-z) edge of a road run."""
    xs = list(np.arange(x0, x1 + 1e-6, dx))
    raw = []
    for x in xs:
        zc = float(center_fn(x))
        zs = np.arange(zc - 4.5, zc + 4.5, 0.10)
        hits = [float(z) for z in zs if is_asphalt(ts, float(x), float(z))]
        if not hits:
            raw.append(None)
            continue
        raw.append(min(hits))
    last = None
    for i in range(len(raw)):
        if raw[i] is None:
            raw[i] = last
        else:
            last = raw[i]
    first = None
    for i in range(len(raw) - 1, -1, -1):
        if raw[i] is None:
            raw[i] = first
        else:
            first = raw[i]
    raw = np.array(raw, dtype=np.float64)
    sm = gauss_smooth_1d(raw, sigma=sigma)
    safe = np.minimum(sm - margin, raw - margin * 0.75)
    pts = []
    for i, x in enumerate(xs):
        z = safe[i]
        for _ in range(30):
            if not is_asphalt(ts, float(x), z):
                break
            z -= 0.05
        pts.append((round(float(x), 3), round(float(z), 3)))
    bad = 0
    for i in range(len(pts)):
        x, z = pts[i]
        if is_asphalt(ts, x, z):
            bad += 1
        if i + 1 < len(pts):
            xm = 0.5 * (x + pts[i + 1][0])
            zm = 0.5 * (z + pts[i + 1][1])
            if is_asphalt(ts, xm, zm):
                bad += 1
    assert bad == 0, f"Asphalt hits on extracted edge polyline: {bad}"
    return pts




def exact_fsb_hits(fsb, wx, wz):
    """Exact FSB ground triangles covering (wx, wz) -> {mat_id: max_y}."""
    cell = float(fsb.cell_size)
    cx = int(math.floor(wx / cell))
    cz = int(math.floor(wz / cell))
    out = {}
    for tid in fsb.grid.get((cx, cz), ()):
        y = fsb._bary_tri_y(fsb.tris[tid], wx, wz)
        if y is not None:
            m = int(fsb.tri_mats[tid])
            if m not in out or y > out[m]:
                out[m] = float(y)
    return out


def point_on_asphalt(fsb, wx, wz):
    return 0 in exact_fsb_hits(fsb, wx, wz)


def _pad_on_asphalt(fsb, wx, wz, pad=0.003):
    if point_on_asphalt(fsb, wx, wz):
        return True
    d = pad * 0.7071
    for ox, oz in ((pad, 0.0), (-pad, 0.0), (0.0, pad), (0.0, -pad),
                   (d, d), (-d, d), (d, -d), (-d, -d)):
        if point_on_asphalt(fsb, wx + ox, wz + oz):
            return True
    return False


def _out_normals(pts_arr, side):
    n = len(pts_arr)
    out = []
    for i in range(n):
        i0 = max(0, i - 1)
        i1 = min(n - 1, i + 1)
        tx = float(pts_arr[i1, 0] - pts_arr[i0, 0])
        tz = float(pts_arr[i1, 1] - pts_arr[i0, 1])
        tl = math.hypot(tx, tz) or 1.0
        out.append((-tz / tl * float(side), tx / tl * float(side)))
    return out


def refine_tight_edge(fsb, pts_xz, side, margin=0.010, max_seg=1.0):
    """Refine a road edge inward to the exact live GM_ASPHALT boundary, then
    place the curb line `margin` metres outside (zero grass gap, zero road hits).
    Returns a densified (<= max_seg) polyline verified 0 hits on asphalt pad.
    """
    pts = np.asarray(pts_xz, dtype=np.float64)
    n = len(pts)
    out = []
    for i in range(n):
        i0 = max(0, i - 1)
        i1 = min(n - 1, i + 1)
        tx = pts[i1, 0] - pts[i0, 0]
        tz = pts[i1, 1] - pts[i0, 1]
        tl = math.hypot(tx, tz) or 1.0
        nx, nz = -tz / tl * float(side), tx / tl * float(side)
        wx, wz = float(pts[i, 0]), float(pts[i, 1])
        if point_on_asphalt(fsb, wx, wz):
            out.append((wx + nx * margin, wz + nz * margin))
            continue
        t_on = None
        t_off = None
        for k in range(1, 260):
            t = -0.01 * k
            if point_on_asphalt(fsb, wx + nx * t, wz + nz * t):
                t_on = t
                t_off = t + 0.01
                break
        if t_on is None:
            out.append((wx, wz))
            continue
        lo, hi = t_on, t_off
        for _ in range(20):
            mid = 0.5 * (lo + hi)
            if point_on_asphalt(fsb, wx + nx * mid, wz + nz * mid):
                lo = mid
            else:
                hi = mid
        t_new = hi + margin
        out.append((wx + nx * t_new, wz + nz * t_new))
    arr = np.asarray(out, dtype=np.float64)
    # Densify along polyline to <= max_seg spacing
    dense = [tuple(arr[0])]
    for i in range(len(arr) - 1):
        x0, z0 = float(arr[i, 0]), float(arr[i, 1])
        x1, z1 = float(arr[i + 1, 0]), float(arr[i + 1, 1])
        seg = math.hypot(x1 - x0, z1 - z0)
        k = max(1, int(math.ceil(seg / max_seg)))
        for j in range(1, k + 1):
            tt = j / float(k)
            dense.append((x0 + (x1 - x0) * tt, z0 + (z1 - z0) * tt))
    arr = np.asarray(dense, dtype=np.float64)
    # Iteratively push any station/segment that touches live asphalt slightly outward
    for _pass in range(24):
        nrm = _out_normals(arr, side)
        n_pts = len(arr)
        pushed = 0
        for i in range(n_pts):
            wx, wz = float(arr[i, 0]), float(arr[i, 1])
            nx, nz = nrm[i]
            if _pad_on_asphalt(fsb, wx, wz, pad=0.002):
                arr[i, 0] = wx + nx * 0.02
                arr[i, 1] = wz + nz * 0.02
                pushed += 1
            if i + 1 < n_pts:
                xm = 0.5 * (float(arr[i, 0]) + float(arr[i + 1, 0]))
                zm = 0.5 * (float(arr[i, 1]) + float(arr[i + 1, 1]))
                if point_on_asphalt(fsb, xm, zm):
                    arr[i, 0] += nx * 0.012
                    arr[i, 1] += nz * 0.012
                    arr[i + 1, 0] += nrm[i + 1][0] * 0.012
                    arr[i + 1, 1] += nrm[i + 1][1] * 0.012
                    pushed += 1
        if pushed == 0:
            break
    nrm = _out_normals(arr, side)
    bad = 0
    for i in range(len(arr)):
        if _pad_on_asphalt(fsb, float(arr[i, 0]), float(arr[i, 1]), pad=0.0015):
            bad += 1
    if bad:
        raise AssertionError(f"Tight edge still touches asphalt at {bad} stations")
    return [[round(float(x), 3), round(float(z), 3)] for x, z in arr]


def interp_edge(pts):
    arr = sorted(pts, key=lambda q: q[0])

    def fn(x):
        if x <= arr[0][0]:
            return arr[0][2]
        if x >= arr[-1][0]:
            return arr[-1][2]
        for i in range(len(arr) - 1):
            if arr[i][0] <= x <= arr[i + 1][0]:
                t = (x - arr[i][0]) / (arr[i + 1][0] - arr[i][0])
                return arr[i][2] * (1 - t) + arr[i + 1][2] * t
        return arr[-1][2]
    return fn


def main():
    ts = fsu.FSBSurfaceSampler(TILES, ANCHOR[0], ANCHOR[1], roi=(15.0, 330.0, -820.0, -665.0), cell_size=4.0)

    bp_path = "/home/user/.gemini/antigravity/brain/dc538804-6411-49e8-a859-3df201100547/scratch/mz_specs/unmodeled_11_blueprints.json"
    bp = json.load(open(bp_path, "r", encoding="utf-8"))
    mz = [m for m in bp["microzones"] if m["id"] == "MZ-08"][0]
    cl = {rd["edge_id"]: rd["points"] for rd in mz["road_centerlines"]}

    # 1) South edge of private road 172764 (extended west to junction fillet x=143.8..266)
    c172 = interp_edge(cl[172764])
    k1_pts = extract_road_south_edge(ts, 143.8, 266.0, 2.0, c172, margin=0.26, sigma=1.8)

    # 2) South edge of main L 3219 (west segment x=137.4..280, helper scans on narrow band for west junction)
    c3219 = interp_edge(cl[30671] + cl[30670])
    k3_pts = extract_road_south_edge(ts, 148.0, 280.0, 2.0, c3219, margin=0.24, sigma=2.0)

    def scan_south_band(x0, x1, dx, z_line_fn, half_win=0.75):
        xs = list(np.arange(x0, x1 + 1e-6, dx))
        raw = []
        for x in xs:
            zc = float(z_line_fn(x))
            zs = np.arange(zc - half_win, zc + half_win + 1e-6, 0.04)
            hits = [float(z) for z in zs if is_asphalt(ts, float(x), float(z))]
            if hits:
                raw.append((round(float(x), 3), round(float(max(hits)), 3)))
        return raw

    def z_line_k2e_west(x):
        return -711.3 - 0.2594 * (x - 137.4)

    k3_west_ext = scan_south_band(137.4, 147.6, 0.8, z_line_k2e_west, half_win=0.70)
    # Verify extension is clear of live asphalt at +0.012 offset after boundary snap
    k3_raw_pts = list(k3_west_ext) + [tuple(p) for p in k3_pts if p[0] > 147.9]

    # 3) South edge of L 3219 west curve (x=58..133, extended to junction mouth)
    c62938 = interp_edge(cl[62938] + cl[30670])
    k2_pts = extract_road_south_edge(ts, 58.0, 133.0, 2.0, c62938, margin=0.24, sigma=1.8)

    # 4) North edge of Altenbauner Strasse (extended east to junction x=225)
    def c_alt(x):
        return -793.0 + (x - 110.0) * 0.135
    k4_pts = extract_road_north_edge(ts, 106.0, 225.0, 2.0, c_alt, margin=0.24, sigma=2.0)

    # Curb elevations at extracted stations
    def elev_table(pts):
        out = []
        for x, z in pts:
            out.append({
                "x": x, "z": z,
                "hgt": round(ts.hgt_at(x, z), 3),
                "max_ground": round(ts.surface_y(x, z, mode="max_ground"), 3),
                "road_y": round(ts.surface_y(x, z, mode="road"), 3),
            })
        return out

    lm = json.load(open("/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks.json", "r", encoding="utf-8"))
    existing_masks = []
    for b in lm.get("buildings", []):
        for m in ([b["mask"]] if b.get("mask") else []) + b.get("masks", []):
            if m["minX"] < 312 and m["maxX"] > 25 and m["minZ"] < -675 and m["maxZ"] > -810:
                existing_masks.append({"id": b["id"], **m})

    data = {
        "microzone": "MZ-08",
        "id": "bz_mz08_altenritter_nw",
        "anchor_xz": list(ANCHOR),
        "bbox": [25.0, 310.0, -810.0, -675.0],
        "mask_box": mz["mask_box"],
        "k1_172764_south_edge": k1_pts,
        "k2_L3219_west_south_edge": k2_pts,
        "k3_L3219_east_south_edge": k3_pts,
        "k4_altenbauner_north_edge": k4_pts,
        "k1_tight_edge": refine_tight_edge(ts, k1_pts, +1, margin=0.010),
        "k2w_tight_edge": refine_tight_edge(ts, k2_pts, +1, margin=0.010),
        "k2e_tight_edge": refine_tight_edge(ts, k3_raw_pts, +1, margin=0.010),
        "k3_tight_edge": refine_tight_edge(ts, k4_pts, -1, margin=0.010),
        "k1_elevations": elev_table(k1_pts),
        "k2_elevations": elev_table(k2_pts),
        "k3_elevations": elev_table(k3_pts),
        "k4_elevations": elev_table(k4_pts),
        "fsb_kerb_y": mz["fsb_kerb_y"],
        "fsb_buildings": mz["buildings"],
        "existing_masks_near": existing_masks,
    }
    out = os.path.join(BASE_DIR, "mz08_data.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1, ensure_ascii=True)
    print(f"[extract_mz08] saved {out}")
    for nm in ("k1_172764_south_edge", "k2_L3219_west_south_edge", "k3_L3219_east_south_edge", "k4_altenbauner_north_edge"):
        p = data[nm]
        print(f"  {nm}: {len(p)} pts  start={p[0]}  end={p[-1]}")
    for nm in ("k1_tight_edge", "k2w_tight_edge", "k2e_tight_edge", "k3_tight_edge"):
        print(f"  {nm}: {len(data[nm])} pts  start={data[nm][0]}  end={data[nm][-1]}")
    print(f"  existing masks near: {len(existing_masks)}")


if __name__ == "__main__":
    main()
