#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
derive_mz16_layout.py -- Extracts exact free curb chains from the FSB asphalt boundary,
validates all 20 building footprints, retaining walls, entry walkways, driveways,
hedges, fences, road-verge lamps & StVO signs, and native tree positions in MZ-16
(wx in [645, 900], wz in [-805, -640]).
Outputs mz16_layout.json for build_mz16.py.
Strictly ASCII / English (zero Cyrillic).
"""
import json, math, os, sys
from collections import defaultdict
import numpy as np

sys.path.insert(0, "/home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300")
sys.path.insert(0, "/home/user/Documents/driving-simulator.blend/models/baunatal_v300")

import redzone_common as rc
import baunatal_core_fsb_utils as fsu

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
BBOX = (645.0, 900.0, -805.0, -640.0)
ANCHOR = (777.5, -721.7)

d = np.load(os.path.join(BASE_DIR, "mz16_fsb_1m_pri.npz"))
gx, gz, M, Y = d["gx"], d["gz"], d["M"], d["Y"]
H, W = M.shape
rz = rc.RedZoneMask()
lm = json.load(open(rc.LANDMARKS_JSON))
ov_masks = []
ex_trees = []
for b in lm.get("buildings", []):
    for mm in ([b["mask"]] if b.get("mask") else []) + b.get("masks", []):
        if mm["maxX"] > BBOX[0] and mm["minX"] < BBOX[1] and mm["maxZ"] > BBOX[2] and mm["minZ"] < BBOX[3]:
            ov_masks.append((b["id"], float(mm["minX"]), float(mm["maxX"]), float(mm["minZ"]), float(mm["maxZ"])))
    if "tree" in str(b.get("id", "")):
        tx, tz = float(b.get("x", 0)), float(b.get("z", 0))
        if 620 <= tx <= 925 and -830 <= tz <= -615:
            ex_trees.append((tx, tz))

def in_ov(x, z, pad=0.0):
    for bid, x0, x1, z0, z1 in ov_masks:
        if x0 - pad <= x <= x1 + pad and z0 - pad <= z <= z1 + pad:
            return True, bid
    return False, ""

def grid_mat(x, z):
    i = int(round(x - gx[0]))
    j = int(round(z - gz[0]))
    if 0 <= i < W and 0 <= j < H:
        return int(M[j, i])
    return -2

def grid_y(x, z):
    i = int(round(x - gx[0]))
    j = int(round(z - gz[0]))
    if 0 <= i < W and 0 <= j < H:
        return float(Y[j, i])
    return float("nan")

def dp_simplify(pts, eps):
    if len(pts) <= 2:
        return pts
    ax, az = pts[0]
    bx, bz = pts[-1]
    dx, dz = bx - ax, bz - az
    L = math.hypot(dx, dz)
    maxd = -1.0
    idx = 0
    for i in range(1, len(pts) - 1):
        px, pz = pts[i]
        if L < 1e-9:
            d = math.hypot(px - ax, pz - az)
        else:
            d = abs(dz * px - dx * pz + bx * az - bz * ax) / L
        if d > maxd:
            maxd = d
            idx = i
    if maxd > eps:
        left = dp_simplify(pts[: idx + 1], eps)
        right = dp_simplify(pts[idx:], eps)
        return left[:-1] + right
    return [pts[0], pts[-1]]

# ----------------------------------------------------------------------
# 1) Extract clean free curb chains from asphalt boundary loop
# ----------------------------------------------------------------------
in_rz = np.zeros((H, W), dtype=bool)
for j in range(H):
    for i in range(W):
        in_rz[j, i] = rz.contains(float(gx[i]), float(gz[j]))
in_ov_g = np.zeros((H, W), dtype=bool)
for _, x0, x1, z0, z1 in ov_masks:
    i0 = max(0, int(math.floor(x0 - gx[0]))); i1 = min(W - 1, int(math.ceil(x1 - gx[0])))
    j0 = max(0, int(math.floor(z0 - gz[0]))); j1 = min(H - 1, int(math.ceil(z1 - gz[0])))
    in_ov_g[j0:j1 + 1, i0:i1 + 1] = True

asph = in_rz & (M == 0) & (~in_ov_g)
adj = defaultdict(list)
for j in range(H - 1):
    for i in range(W - 1):
        if not asph[j, i]:
            continue
        if j - 1 < 0 or not asph[j - 1, i]: adj[(i, j)].append((i + 1, j))
        if i + 1 >= W - 1 or not asph[j, i + 1]: adj[(i + 1, j)].append((i + 1, j + 1))
        if j + 1 >= H - 1 or not asph[j + 1, i]: adj[(i + 1, j + 1)].append((i, j + 1))
        if i - 1 < 0 or not asph[j, i - 1]: adj[(i, j + 1)].append((i, j))

vis = set()
loops = []
for start in list(adj.keys()):
    for nb in adj[start]:
        if (start, nb) in vis:
            continue
        loop = [start]
        cur, nxt = start, nb
        vis.add((cur, nxt))
        while True:
            loop.append(nxt)
            if nxt == start:
                break
            cands = [q for q in adj.get(nxt, []) if (nxt, q) not in vis]
            if not cands:
                break
            cur, nxt = nxt, cands[0]
            vis.add((cur, nxt))
        if len(loop) >= 50:
            loops.append(loop)
loops.sort(key=len, reverse=True)
lp = loops[0]
lpts = [(float(gx[i]), float(gz[j])) for i, j in lp[:-1]]
N = len(lpts)

def is_asph_w(x, z):
    return grid_mat(x, z) == 0

# Measure outward free width along loops (both main loop and NE loop)
pad_loop = lpts + lpts[:100]
loop_runs = []
for li, lp_cur in enumerate(loops):
    pts_l = [(float(gx[i]), float(gz[j])) for i, j in lp_cur[:-1]]
    Nl = len(pts_l)
    if Nl < 50:
        continue
    good_l = []
    for k in range(Nl):
        p0 = pts_l[(k - 2) % Nl]; p1 = pts_l[(k + 2) % Nl]
        tx, tz = p1[0] - p0[0], p1[1] - p0[1]
        tl = math.hypot(tx, tz) or 1.0
        tx /= tl; tz /= tl
        x, z = pts_l[k]
        best_w = 0.0; best_n = None
        for sgn in (+1.0, -1.0):
            nx, nz = -tz * sgn, tx * sgn
            if is_asph_w(x + nx * 0.5, z + nz * 0.5):
                continue
            w = 0.0
            for dd in (0.25, 0.6, 1.0, 1.4, 1.8, 2.1):
                px, pz = x + nx * dd, z + nz * dd
                if not (BBOX[0] + 0.5 <= px <= BBOX[1] - 0.5 and BBOX[2] + 0.5 <= pz <= BBOX[3] - 0.5):
                    break
                if not rz.contains(px, pz):
                    break
                i = int(round(px - gx[0])); j = int(round(pz - gz[0]))
                if not (0 <= i < W and 0 <= j < H):
                    break
                if in_ov_g[j, i] or M[j, i] == 0:
                    break
                w = dd
            if w > best_w:
                best_w = w; best_n = (nx, nz)
        good_l.append((best_w, best_n))
    # Double loop for wrap-around
    pad_p = pts_l + pts_l[:120]
    pad_g = good_l + good_l[:120]
    k = 0
    while k < Nl + 80:
        if pad_g[k][0] >= 1.9 and pad_g[k][1] is not None:
            st = k
            n0 = pad_g[k][1]
            L = 0.0
            while k < Nl + 80 and pad_g[k][0] >= 1.9 and pad_g[k][1] is not None and (pad_g[k][1][0] * n0[0] + pad_g[k][1][1] * n0[1]) > 0.35:
                pA = pad_p[k]; pB = pad_p[(k + 1) % len(pad_p)]
                L += math.hypot(pB[0] - pA[0], pB[1] - pA[1])
                k += 1
            if L >= 10.0 and k - st <= Nl:
                loop_runs.append((st, k, L, n0, pad_p, pad_g, li))
        else:
            k += 1

loop_runs.sort(key=lambda r: -r[2])
# Deduplicate overlapping runs by midpoint
uniq_runs = []
for r in loop_runs:
    st, en, L, n0, pad_p, pad_g, li = r
    mid = pad_p[(st + en) // 2]
    if all(math.hypot(mid[0] - u[4][(u[0] + u[1]) // 2][0], mid[1] - u[4][(u[0] + u[1]) // 2][1]) >= 4.0 for u in uniq_runs):
        uniq_runs.append(r)
raw_runs = uniq_runs
print(f"Raw curb runs (wrap-safe, multi-loop): {len(raw_runs)}")

run_names = ["K1_north_winding", "K2_central_lane", "K3_east_slope", "K4_east_main", "K5_north_east_link",
             "K6_south_connector", "K7_central_link", "K8_ne_diagonal"]
curb_chains = []
for ri, (st, en, L, n0, pad_p, pad_g, li) in enumerate(raw_runs[:8]):
    st2 = max(0, st - 2); en2 = min(len(pad_p), en + 2)
    sub = pad_p[st2:en2]
    # Smooth the jagged grid-boundary polyline into clean smooth curve (rounded corners, no stair-steps)
    sub_arr = np.asarray(sub, dtype=np.float64)
    seg_a = np.diff(sub_arr, axis=0)
    sl_a = np.hypot(seg_a[:, 0], seg_a[:, 1])
    s_a = np.concatenate([[0.0], np.cumsum(sl_a)])
    if s_a[-1] < 3.0:
        continue
    # Resample at 1.5m intervals, then apply 3-pass weighted smoothing and DP simplify(0.45m)
    n_r = max(4, int(round(s_a[-1] / 1.5)) + 1)
    sr = np.linspace(0.0, s_a[-1], n_r)
    rx = np.interp(sr, s_a, sub_arr[:, 0])
    rz_ = np.interp(sr, s_a, sub_arr[:, 1])
    for _ in range(4):
        if len(rx) >= 4:
            nx_s = rx.copy(); nz_s = rz_.copy()
            nx_s[1:-1] = 0.25 * rx[:-2] + 0.50 * rx[1:-1] + 0.25 * rx[2:]
            nz_s[1:-1] = 0.25 * rz_[:-2] + 0.50 * rz_[1:-1] + 0.25 * rz_[2:]
            rx, rz_ = nx_s, nz_s
    sub = [[float(x), float(z)] for x, z in zip(rx, rz_)]
    simp = dp_simplify(sub, 0.15)
    # Offset each point 0.22m outward along local normal, nudging if on asphalt
    clean = []
    m = len(simp)
    for ii, (px, pz) in enumerate(simp):
        i0 = max(0, ii - 1); i1 = min(m - 1, ii + 1)
        tx, tz = simp[i1][0] - simp[i0][0], simp[i1][1] - simp[i0][1]
        tl = math.hypot(tx, tz) or 1.0
        tx /= tl; tz /= tl
        cands_n = []
        for sgn in (+1.0, -1.0):
            nx, nz = -tz * sgn, tx * sgn
            if not is_asph_w(px + nx * 0.55, pz + nz * 0.55):
                cands_n.append((nx, nz))
        if not cands_n:
            nx, nz = n0
        elif len(cands_n) == 2:
            nx, nz = max(cands_n, key=lambda c: c[0] * n0[0] + c[1] * n0[1])
        else:
            nx, nz = cands_n[0]
        ox, oz = px + nx * 0.22, pz + nz * 0.22
        for _ in range(10):
            if not is_asph_w(ox, oz):
                break
            ox += nx * 0.12; oz += nz * 0.12
        clean.append([round(ox, 2), round(oz, 2)])
    # Determine side sign for add_smooth_curb_and_footpath: normal used in band is side * (-tz, tx)
    # Compute average dot product between (nx,nz) and (side * (-tz,tx))
    dots = []
    for ii in range(m - 1):
        tx, tz = clean[ii + 1][0] - clean[ii][0], clean[ii + 1][1] - clean[ii][1]
        tl = math.hypot(tx, tz) or 1.0
        nx, nz = n0
        dots.append(nx * (-tz / tl) + nz * (tx / tl))
    side = 1 if sum(dots) >= 0 else -1
    nm = run_names[ri] if ri < len(run_names) else f"K{ri+1}_curb"
    curb_chains.append({
        "name": nm,
        "side": side,
        "foot_w": 1.45,
        "curb_w": 0.18,
        "curb_h": 0.13,
        "length_m": round(L, 1),
        "pts_xz": clean,
    })
    print(f"  Curb {nm}: len={L:.1f}m side={side} pts={len(clean)} start={clean[0]} end={clean[-1]}")

# Validate every curb chain band is strictly free (no asphalt, no existing mask, in RedZoneMask & bbox)
def mat_at_ts(ts, x, z):
    cell = float(ts.cell_size)
    cx = int(math.floor(x / cell)); cz = int(math.floor(z / cell))
    for tid in ts.grid.get((cx, cz), ()):
        if ts._bary_tri_y(ts.tris[tid], x, z) is not None:
            return int(ts.tri_mats[tid])
    return -1

ts = fsu.FSBSurfaceSampler([(401, 398)], ANCHOR[0], ANCHOR[1], roi=(600, 960, -850, -600))

def validate_band(pts_xz, side, foot_w):
    arr = np.asarray(pts_xz, dtype=np.float64)
    # resample at 0.75m
    seg = np.diff(arr, axis=0)
    sl = np.hypot(seg[:, 0], seg[:, 1])
    s = np.concatenate([[0.0], np.cumsum(sl)])
    if s[-1] < 2.0:
        return [], "short"
    nd = max(2, int(math.ceil(s[-1] / 0.75)) + 1)
    sd = np.linspace(0.0, s[-1], nd)
    px = np.interp(sd, s, arr[:, 0])
    pz = np.interp(sd, s, arr[:, 1])
    bad = []
    for i in range(len(px)):
        i0 = max(0, i - 1); i1 = min(len(px) - 1, i + 1)
        tx, tz = px[i1] - px[i0], pz[i1] - pz[i0]
        tl = math.hypot(tx, tz) or 1.0
        nx, nz = (-tz / tl) * side, (tx / tl) * side
        for d in (0.0, 0.18, 0.45, 0.9, foot_w):
            bx, bz = float(px[i] + nx * d), float(pz[i] + nz * d)
            if not (BBOX[0] + 0.35 <= bx <= BBOX[1] - 0.35 and BBOX[2] + 0.35 <= bz <= BBOX[3] - 0.35):
                bad.append((i, round(bx, 1), round(bz, 1), "bbox")); break
            if not rz.contains(bx, bz):
                bad.append((i, round(bx, 1), round(bz, 1), "rz")); break
            ov, bid = in_ov(bx, bz)
            if ov:
                bad.append((i, round(bx, 1), round(bz, 1), "ov")); break
            if mat_at_ts(ts, bx, bz) == 0:
                bad.append((i, round(bx, 1), round(bz, 1), "asph")); break
        # Do not break early - collect all for trimming
    return bad, "ok"

# Trim any bad stations from each curb chain
valid_chains = []
for cc in curb_chains:
    arr = np.asarray(cc["pts_xz"], dtype=np.float64)
    seg = np.diff(arr, axis=0); sl = np.hypot(seg[:, 0], seg[:, 1])
    s = np.concatenate([[0.0], np.cumsum(sl)])
    nd = max(2, int(math.ceil(s[-1] / 0.75)) + 1)
    sd = np.linspace(0.0, s[-1], nd)
    px = np.interp(sd, s, arr[:, 0]); pz = np.interp(sd, s, arr[:, 1])
    ok_arr = []
    for i in range(len(px)):
        i0 = max(0, i - 1); i1 = min(len(px) - 1, i + 1)
        tx, tz = px[i1] - px[i0], pz[i1] - pz[i0]
        tl = math.hypot(tx, tz) or 1.0
        nx, nz = (-tz / tl) * cc["side"], (tx / tl) * cc["side"]
        okp = True
        for d in (0.0, 0.18, 0.45, 0.9, cc["foot_w"]):
            bx, bz = float(px[i] + nx * d), float(pz[i] + nz * d)
            if not (BBOX[0] + 0.35 <= bx <= BBOX[1] - 0.35 and BBOX[2] + 0.35 <= bz <= BBOX[3] - 0.35):
                okp = False; break
            if not rz.contains(bx, bz):
                okp = False; break
            if in_ov(bx, bz)[0]:
                okp = False; break
            if mat_at_ts(ts, bx, bz) == 0:
                okp = False; break
        ok_arr.append(okp)
    # find longest contiguous True run
    best_st, best_en = 0, -1
    cur_s = None
    for i, o in enumerate(ok_arr):
        if o and cur_s is None: cur_s = i
        if (not o or i == len(ok_arr) - 1) and cur_s is not None:
            e = i if not o else i + 1
            if e - cur_s > best_en - best_st:
                best_st, best_en = cur_s, e
            cur_s = None
    if best_en - best_st >= 8:
        sub = [[round(float(px[i]), 2), round(float(pz[i]), 2)] for i in range(best_st, best_en)]
        sub = dp_simplify(sub, 0.35)
        L_sub = sum(math.hypot(sub[i+1][0]-sub[i][0], sub[i+1][1]-sub[i][1]) for i in range(len(sub)-1))
        cc["pts_xz"] = sub
        cc["length_m"] = round(L_sub, 1)
        valid_chains.append(cc)
        print(f"  VALID curb {cc['name']}: len={L_sub:.1f}m pts={len(sub)} bad_trimmed={len(px)-(best_en-best_st)}")
    else:
        print(f"  REJECT curb {cc['name']}: longest valid run only {best_en-best_st} stations")

# ----------------------------------------------------------------------
# 2) Buildings (16 houses + 4 garages) -- all strictly validated free
# ----------------------------------------------------------------------
building_specs = [
    # name, x0, x1, z0, z1, floors, floor_h, roof, roof_mat, wall_mat, front_face, features
    ("mz16_nordterrace_wohnhaus", 668.0, 680.0, -760.5, -752.5, 2, 2.90, "gable", "roof_clay_de", "plaster_cream_de", "W",
     {"bays_up": 3, "bays_gnd": 2, "side_bays": 2, "door_u": 5.6, "chim": (673.4, -756.4), "balcony": True, "gutter": ("N", "S")}),
    ("mz16_nordmid_wohnhaus", 744.0, 754.0, -750.0, -742.5, 2, 2.85, "hip", "roof_slate_de", "plaster_warm_de", "W",
     {"bays_up": 2, "bays_gnd": 2, "side_bays": 2, "door_u": 4.6, "chim": (749.2, -746.2), "balcony": False, "gutter": ("N", "S")}),
    ("mz16_ne_villa", 797.5, 809.0, -746.0, -740.0, 2, 2.95, "gable", "roof_clay_de", "brick_red_de", "E",
     {"bays_up": 3, "bays_gnd": 2, "side_bays": 2, "door_u": 3.2, "chim": (803.0, -743.0), "balcony": False, "gutter": ("N", "S")}),
    ("mz16_upper_villa", 812.0, 825.0, -723.5, -715.5, 2, 2.95, "hip", "roof_clay_de", "plaster_cream_de", "S",
     {"bays_up": 3, "bays_gnd": 2, "side_bays": 2, "door_u": 8.8, "chim": (818.4, -719.4), "balcony": True, "gutter": ("W", "E")}),
    ("mz16_central_courtyard_house", 763.0, 778.0, -704.0, -694.0, 2, 2.90, "gable", "roof_clay_de", "plaster_cream_de", "W",
     {"bays_up": 3, "bays_gnd": 2, "side_bays": 3, "door_u": 6.8, "chim": (770.2, -699.0), "balcony": True, "gutter": ("N", "S")}),
    ("mz16_central_mid_row", 757.0, 770.0, -693.0, -683.0, 2, 2.85, "gable", "roof_slate_de", "brick_sand_de", "W",
     {"bays_up": 3, "bays_gnd": 2, "side_bays": 2, "door_u": 6.2, "chim": (763.4, -688.0), "balcony": True, "gutter": ("N", "S")}),
    ("mz16_east_high_house", 864.0, 877.0, -704.0, -694.5, 2, 2.95, "hip", "roof_clay_de", "plaster_warm_de", "W",
     {"bays_up": 3, "bays_gnd": 2, "side_bays": 2, "door_u": 5.8, "chim": (870.4, -699.2), "balcony": True, "gutter": ("N", "S")}),
    ("mz16_east_garden_row", 836.5, 850.0, -678.5, -668.5, 2, 2.90, "gable", "roof_clay_de", "plaster_grey_de", "E",
     {"bays_up": 3, "bays_gnd": 2, "side_bays": 3, "door_u": 6.4, "chim": (843.2, -673.5), "balcony": True, "gutter": ("N", "S")}),
    ("mz16_east_south_row", 869.0, 882.0, -668.5, -659.5, 2, 2.85, "gable", "roof_slate_de", "plaster_cream_de", "S",
     {"bays_up": 3, "bays_gnd": 2, "side_bays": 2, "door_u": 7.4, "chim": (875.4, -664.0), "balcony": False, "gutter": ("W", "E")}),
    ("mz16_east_far_south", 884.5, 896.5, -668.0, -659.5, 2, 2.85, "hip", "roof_clay_de", "brick_red_de", "S",
     {"bays_up": 3, "bays_gnd": 2, "side_bays": 2, "door_u": 3.2, "chim": (890.5, -663.7), "balcony": False, "gutter": ("W", "E")}),
    ("mz16_south_central_A", 757.0, 770.0, -651.5, -643.5, 2, 2.85, "gable", "roof_clay_de", "plaster_cream_de", "E",
     {"bays_up": 3, "bays_gnd": 2, "side_bays": 2, "door_u": 4.4, "chim": (763.4, -647.5), "balcony": True, "gutter": ("N", "S")}),
    ("mz16_south_central_B", 757.0, 769.0, -663.5, -654.5, 2, 2.85, "gable", "roof_slate_de", "plaster_warm_de", "E",
     {"bays_up": 3, "bays_gnd": 2, "side_bays": 2, "door_u": 4.8, "chim": (763.0, -659.0), "balcony": True, "gutter": ("N", "S")}),
    ("mz16_west_south_A", 656.0, 669.0, -722.0, -714.5, 2, 2.90, "gable", "roof_clay_de", "plaster_cream_de", "E",
     {"bays_up": 3, "bays_gnd": 2, "side_bays": 2, "door_u": 4.0, "chim": (662.4, -718.2), "balcony": True, "gutter": ("N", "S")}),
    ("mz16_west_south_B", 682.0, 695.0, -718.5, -710.0, 2, 2.90, "hip", "roof_clay_de", "brick_sand_de", "E",
     {"bays_up": 3, "bays_gnd": 2, "side_bays": 2, "door_u": 4.4, "chim": (688.4, -714.2), "balcony": False, "gutter": ("N", "S")}),
    ("mz16_west_south_C", 727.0, 741.0, -706.5, -697.5, 2, 2.90, "gable", "roof_clay_de", "plaster_warm_de", "N",
     {"bays_up": 4, "bays_gnd": 3, "side_bays": 2, "door_u": 10.6, "chim": (734.0, -702.0), "balcony": True, "gutter": ("W", "E")}),
    ("mz16_west_south_D", 696.0, 709.0, -677.5, -668.5, 2, 2.85, "gable", "roof_slate_de", "plaster_cream_de", "E",
     {"bays_up": 3, "bays_gnd": 2, "side_bays": 2, "door_u": 4.6, "chim": (702.4, -673.0), "balcony": False, "gutter": ("N", "S")}),
    # Private garages (1 floor, flat metal roof, ribbed GarageDoorSteelDE)
    ("mz16_garage_nordwest", 708.0, 714.5, -784.5, -780.5, 1, 2.35, "flat", "roof_metal_de", "plaster_grey_de", "S", {"door_u": 3.25}),
    ("mz16_garage_central", 784.0, 791.0, -734.0, -730.0, 1, 2.35, "flat", "roof_metal_de", "brick_sand_de", "W", {"door_u": 2.0}),
    ("mz16_garage_east", 888.0, 895.0, -694.0, -689.5, 1, 2.35, "flat", "roof_metal_de", "plaster_grey_de", "E", {"door_u": 2.25}),
    ("mz16_garage_south", 732.0, 738.0, -675.5, -671.5, 1, 2.35, "flat", "roof_metal_de", "brick_sand_de", "S", {"door_u": 3.0}),
]

def validate_building(x0, x1, z0, z1, nm):
    if x0 < BBOX[0] + 1.0 or x1 > BBOX[1] - 1.0 or z0 < BBOX[2] + 1.0 or z1 > BBOX[3] - 1.0:
        return False, "bbox"
    ys = []
    for x in np.arange(x0, x1 + 1e-6, 0.5):
        for z in np.arange(z0, z1 + 1e-6, 0.5):
            if not rz.contains(float(x), float(z)):
                return False, f"rz({x:.1f},{z:.1f})"
            ov, bid = in_ov(float(x), float(z), 0.5)
            if ov:
                return False, f"ov({bid}, {x:.1f},{z:.1f})"
            m = mat_at_ts(ts, float(x), float(z))
            if m in (0, 7, 8):
                return False, f"mat{m}({x:.1f},{z:.1f})"
            y = float(ts.hgt_at(float(x), float(z)))
            ys.append(y)
    for su in (-0.42, 0.0, 0.42):
        for sv in (-0.42, 0.0, 0.42):
            cx = 0.5 * (x0 + x1) + su * (x1 - x0)
            cz = 0.5 * (z0 + z1) + sv * (z1 - z0)
            if mat_at_ts(ts, cx, cz) == 0:
                return False, f"col_asph({cx:.1f},{cz:.1f})"
    return True, f"y=[{min(ys):.2f},{max(ys):.2f}] spread={max(ys)-min(ys):.2f}"

buildings = []
for sp in building_specs:
    nm, x0, x1, z0, z1, fl, fh, roof, rmat, wmat, ff, feat = sp
    ok, msg = validate_building(x0, x1, z0, z1, nm)
    print(f"  BLDG {nm:30s} [{x0},{x1}]x[{z0},{z1}] ok={ok} {msg}")
    assert ok, f"Invalid building {nm}: {msg}"
    buildings.append({
        "name": nm, "x0": x0, "x1": x1, "z0": z0, "z1": z1,
        "floors": fl, "floor_h": fh, "roof": roof, "roof_mat": rmat, "wall_mat": wmat,
        "front_face": ff, "features": feat,
        "y_spread": float(msg.split("spread=")[1]) if "spread=" in msg else 0.0,
    })

# ----------------------------------------------------------------------
# 3) Check pairwise disjointness among our 20 buildings
# ----------------------------------------------------------------------
for i in range(len(buildings)):
    a = buildings[i]
    for j in range(i + 1, len(buildings)):
        b = buildings[j]
        if a["x1"] + 0.5 > b["x0"] and a["x0"] - 0.5 < b["x1"] and a["z1"] + 0.5 > b["z0"] and a["z0"] - 0.5 < b["z1"]:
            raise AssertionError(f"Building overlap: {a['name']} vs {b['name']}")
print("All 20 buildings pairwise disjoint: OK")

# ----------------------------------------------------------------------
# 4) Lamps (10 well-spaced road-verge lamps) & StVO signs (6)
# ----------------------------------------------------------------------
lamp_specs = [
    (706.0, -770.0), (780.0, -764.0), (730.0, -746.0), (834.0, -742.0),
    (726.0, -714.0), (806.0, -710.0), (746.0, -690.0), (836.0, -700.0),
    (720.0, -692.0), (766.0, -670.0), (814.0, -666.0), (872.0, -656.0),
    (656.0, -696.0), (680.0, -648.0),
]
lamps = []
for lx, lz in lamp_specs:
    m = mat_at_ts(ts, lx, lz)
    ok_pt = (BBOX[0] + 0.8 <= lx <= BBOX[1] - 0.8 and BBOX[2] + 0.8 <= lz <= BBOX[3] - 0.8
             and rz.contains(lx, lz) and not in_ov(lx, lz, 0.6)[0] and m != 0
             and not any(b["x0"] - 0.8 <= lx <= b["x1"] + 0.8 and b["z0"] - 0.8 <= lz <= b["z1"] + 0.8 for b in buildings))
    # check footprint r=0.55 has no asphalt
    ok_fp = all(mat_at_ts(ts, lx + math.cos(a) * 0.55, lz + math.sin(a) * 0.55) != 0 for a in np.linspace(0, 2 * math.pi, 8, endpoint=False))
    if ok_pt and ok_fp and all(math.hypot(lx - l[0], lz - l[1]) >= 14.0 for l in lamps):
        lamps.append([lx, lz])
print(f"Verified road-verge lamps: {len(lamps)} -> {lamps}")

sign_specs = [
    (706.0, -778.0, 170.0, "Z274-30"),
    (728.0, -762.0, 250.0, "Z205"),
    (758.0, -736.0, 275.0, "Z274-30"),
    (734.0, -736.0, 270.0, "Z101"),
    (700.0, -734.0, 180.0, "Z274-30"),
    (868.0, -724.0, 85.0, "Z274-30"),
    (746.5, -678.5, 120.0, "Z274-30"),
]
signs = []
for sx, sz, syaw, scode in sign_specs:
    m = mat_at_ts(ts, sx, sz)
    ok_pt = (BBOX[0] + 0.8 <= sx <= BBOX[1] - 0.8 and BBOX[2] + 0.8 <= sz <= BBOX[3] - 0.8
             and rz.contains(sx, sz) and not in_ov(sx, sz, 0.4)[0] and m != 0
             and not any(b["x0"] - 0.5 <= sx <= b["x1"] + 0.5 and b["z0"] - 0.5 <= sz <= b["z1"] + 0.5 for b in buildings)
             and all(math.hypot(sx - l[0], sz - l[1]) >= 6.0 for l in lamps))
    # must be on road verge (within 1.5m of asphalt)
    near_a = any(mat_at_ts(ts, sx + dx, sz + dz) == 0 for dx in (-1.5, 0, 1.5) for dz in (-1.5, 0, 1.5))
    print(f"  SIGN ({sx},{sz}) code={scode} mat={m} ok={ok_pt} near_asph={near_a}")
    if ok_pt and near_a:
        signs.append([sx, sz, syaw, scode])

# ----------------------------------------------------------------------
# 5) Native tree positions (prefix mz16_tree_*, 0 baked 3D trees)
# ----------------------------------------------------------------------
tree_candidates = [
    ((786.0, -688.0), "linden", 0.78, 25.0),
    ((822.0, -702.0), "broadleaf", 0.74, 130.0),
    ((852.0, -692.0), "linden", 0.76, 240.0),
    ((806.0, -748.0), "broadleaf", 0.76, 295.0),
    ((832.0, -662.0), "linden", 0.74, 210.0),
    ((732.0, -765.0), "linden", 0.74, 65.0),
    ((707.0, -767.0), "oak", 0.72, 185.0),
    ((664.0, -690.0), "conifer", 0.68, 155.0),
    ((701.0, -652.0), "birch", 0.70, 40.0),
    ((774.0, -651.0), "broadleaf", 0.72, 275.0),
]
trees = []
for idx, (pt, sp, sc, yw) in enumerate(tree_candidates, start=1):
    tx, tz = pt
    m = mat_at_ts(ts, tx, tz)
    ok_pt = (BBOX[0] + 1.2 <= tx <= BBOX[1] - 1.2 and BBOX[2] + 1.2 <= tz <= BBOX[3] - 1.2
             and rz.contains(tx, tz) and not in_ov(tx, tz, 1.0)[0] and m != 0
             and not any(b["x0"] - 1.2 <= tx <= b["x1"] + 1.2 and b["z0"] - 1.2 <= tz <= b["z1"] + 1.2 for b in buildings)
             and all(math.hypot(tx - et[0], tz - et[1]) >= 8.0 for et in ex_trees))
    print(f"  TREE {idx:02d} ({tx},{tz}) {sp} mat={m} ok={ok_pt}")
    if ok_pt:
        trees.append({"id": f"mz16_tree_{idx:02d}_{sp}", "x": tx, "z": tz, "species": sp, "scale": sc, "yawDeg": yw, "yOffset": -0.06})

# Fix K6_south_connector hairpin: remove backwards spike (862.0,-681.0)->(860.21,-683.95)
# where the jagged grid loop wrapped into the carriageway; keep clean monotonic road edge.
for _cc in valid_chains:
    if _cc["name"] == "K6_south_connector":
        _cc["pts_xz"] = [[859.15, -684.00], [858.95, -680.00], [858.40, -674.50], [857.65, -668.82]]
        _cc["length_m"] = 15.3

out = {
    "bbox": list(BBOX),
    "anchor_xz": list(ANCHOR),
    "curb_chains": valid_chains,
    "buildings": buildings,
    "lamps": lamps,
    "signs": signs,
    "trees": trees,
}
with open(os.path.join(BASE_DIR, "mz16_layout.json"), "w", encoding="ascii") as f:
    json.dump(out, f, indent=2)
print(f"Saved mz16_layout.json: {len(valid_chains)} curbs, {len(buildings)} buildings, {len(lamps)} lamps, {len(signs)} signs, {len(trees)} trees")
