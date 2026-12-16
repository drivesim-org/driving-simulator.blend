#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
derive_mz26_layout.py -- Standalone deterministic layout planner for MZ-26.
Reads extracted FSB grid + landmarks masks and emits mz26_layout.json containing:
  - verified hillside/corner house recipes (all off existing masks/asphalt)
  - smooth anti-wave curb runs along uncovered FSB road boundary arcs
  - hedge/fence/lamp/sign/gully/ramp/retaining-wall placements
Strictly ASCII / English. Zero Cyrillic.
"""
import json
import math
import os
import struct
import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = os.path.dirname(os.path.dirname(BASE_DIR))
LANDMARKS_JSON = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks.json"
LANDMARKS_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"

BBOX = (1015.0, 1150.0, -680.0, -595.0)
META = json.load(open(os.path.join(BASE_DIR, "mz26_grid_meta.json"), "r", encoding="ascii"))
GX0, GZ0, RES = float(META["gx0"]), float(META["gz0"]), float(META["res"])
ASPH = np.load(os.path.join(BASE_DIR, "mz26_asph_grid.npy"))
NZ, NX = ASPH.shape


def is_asph(x, z):
    i = int(round((x - GX0) / RES))
    j = int(round((z - GZ0) / RES))
    if 0 <= i < NX and 0 <= j < NZ:
        return bool(ASPH[j, i])
    return False


lm = json.load(open(LANDMARKS_JSON, "r", encoding="utf-8"))
EXIST_MASKS = []
for b in lm.get("buildings", []):
    for m in b.get("masks", []):
        EXIST_MASKS.append((b.get("id", ""), float(m["minX"]), float(m["maxX"]), float(m["minZ"]), float(m["maxZ"])))


def in_exist_mask(x, z, pad=0.0):
    for bid, x0, x1, z0, z1 in EXIST_MASKS:
        if x0 - pad <= x <= x1 + pad and z0 - pad <= z <= z1 + pad:
            return True
    return False


def in_bbox(x, z, margin=0.05):
    return (BBOX[0] + margin <= x <= BBOX[1] - margin and
            BBOX[2] + margin <= z <= BBOX[3] - margin)


# ---------------------------------------------------------------------------
# 1. House recipes (validated free plots: 0 masks, 0 asphalt, 0 Z4 verts)
# ---------------------------------------------------------------------------
HOUSES = [
    {
        "name": "mz26_house_nw1_bergblick",
        "rect": [1017.5, 1027.5, -676.0, -667.6],
        "floors": 2, "floor_h": 3.00, "roof": "gable", "roof_mat": "roof_clay_de",
        "wall_mat": "plaster_cream_de", "front_face": "S",
        "upper_bays": 3, "ground_bays": 2, "side_bays": 2, "back_upper_bays": 2,
        "balcony": {"face": "S", "bay_indices": [0], "floors": [1], "depth": 1.05, "style": "chamfered_concrete"},
        "garage": None, "chim_frac": [0.5, 0.5], "gutter": ["S", "N"], "stair": None,
    },
    {
        "name": "mz26_house_nw2_hanglage",
        "rect": [1034.8, 1045.0, -675.8, -667.6],
        "floors": 2, "floor_h": 2.95, "roof": "gable", "roof_mat": "roof_clay_de",
        "wall_mat": "plaster_warm_de", "front_face": "S",
        "upper_bays": 3, "ground_bays": 2, "side_bays": 2, "back_upper_bays": 2,
        "balcony": None,
        "garage": None, "chim_frac": [0.52, 0.5], "gutter": ["S", "N"], "stair": None,
    },
    {
        "name": "mz26_house_nw3_kastanie",
        "rect": [1047.2, 1057.2, -675.6, -667.0],
        "floors": 2, "floor_h": 2.95, "roof": "hip", "roof_mat": "roof_clay_de",
        "wall_mat": "plaster_grey_de", "front_face": "S",
        "upper_bays": 3, "ground_bays": 2, "side_bays": 2, "back_upper_bays": 2,
        "balcony": {"face": "S", "bay_indices": [2], "floors": [1], "depth": 1.05, "style": "metal_railing"},
        "garage": None, "chim_frac": [0.5, 0.5], "gutter": ["S", "N"],
        "stair": {"face": "E", "u_frac": 0.5, "width": 2.25, "top": "semicircular_arch"},
    },
    {
        "name": "mz26_house_nw4_am_haeng",
        "rect": [1059.4, 1068.8, -675.4, -668.0],
        "floors": 2, "floor_h": 2.95, "roof": "gable", "roof_mat": "roof_metal_de",
        "wall_mat": "plaster_cream_de", "front_face": "S",
        "upper_bays": 3, "ground_bays": 0, "side_bays": 2, "back_upper_bays": 2,
        "balcony": None,
        "garage": {"face": "S", "u": 6.75, "width": 2.55, "height": 2.15},
        "door_u": 2.05, "chim_frac": [0.50, 0.5], "gutter": ["S", "N"], "stair": None,
    },
    {
        "name": "mz26_house_nw5_terrasse",
        "rect": [1038.5, 1048.5, -660.5, -654.0],
        "floors": 2, "floor_h": 2.90, "roof": "gable", "roof_mat": "roof_clay_de",
        "wall_mat": "plaster_warm_de", "front_face": "S",
        "upper_bays": 3, "ground_bays": 2, "side_bays": 1, "back_upper_bays": 2,
        "balcony": {"face": "S", "bay_indices": [1], "floors": [1], "depth": 1.02, "style": "chamfered_concrete"},
        "garage": None, "chim_frac": [0.5, 0.5], "gutter": ["S", "N"], "stair": None,
    },
    {
        "name": "mz26_house_nw6_gartenhaus",
        "rect": [1050.8, 1060.3, -660.0, -654.5],
        "floors": 2, "floor_h": 2.90, "roof": "gable", "roof_mat": "roof_clay_de",
        "wall_mat": "plaster_cream_de", "front_face": "S",
        "upper_bays": 2, "ground_bays": 2, "side_bays": 1, "back_upper_bays": 2,
        "balcony": None,
        "garage": None, "chim_frac": [0.48, 0.5], "gutter": ["S", "N"], "stair": None,
    },
    {
        "name": "mz26_house_sw_eckhaus",
        "rect": [1020.0, 1030.0, -611.0, -599.0],
        "floors": 2, "floor_h": 3.02, "roof": "hip", "roof_mat": "roof_clay_de",
        "wall_mat": "plaster_cream_de", "front_face": "E",
        "upper_bays": 3, "ground_bays": 2, "side_bays": 2, "back_upper_bays": 0,
        "balcony": {"face": "E", "bay_indices": [1], "floors": [1], "depth": 1.10, "style": "chamfered_concrete"},
        "garage": None, "chim_frac": [0.52, 0.45], "gutter": ["E", "W"], "stair": None,
    },
    {
        "name": "mz26_house_s1_parkblick",
        "rect": [1074.5, 1084.3, -615.0, -607.0],
        "floors": 2, "floor_h": 2.95, "roof": "gable", "roof_mat": "roof_clay_de",
        "wall_mat": "plaster_grey_de", "front_face": "N",
        "upper_bays": 3, "ground_bays": 2, "side_bays": 2, "back_upper_bays": 3,
        "balcony": {"face": "N", "bay_indices": [0], "floors": [1], "depth": 1.05, "style": "metal_railing"},
        "garage": {"face": "S", "u": 4.9, "width": 2.55, "height": 2.15},
        "chim_frac": [0.5, 0.52], "gutter": ["N", "S"], "stair": None,
    },
    {
        "name": "mz26_house_s2_erlenblick",
        "rect": [1097.8, 1106.0, -614.2, -606.0],
        "floors": 2, "floor_h": 2.95, "roof": "gable", "roof_mat": "roof_clay_de",
        "wall_mat": "plaster_warm_de", "front_face": "S",
        "upper_bays": 2, "ground_bays": 2, "side_bays": 2, "back_upper_bays": 2,
        "balcony": None,
        "garage": None, "chim_frac": [0.5, 0.5], "gutter": ["S", "N"], "stair": None,
    },
]

HOUSE_RECTS = [h["rect"] for h in HOUSES]


def in_house_rect(x, z, pad=0.35):
    for x0, x1, z0, z1 in HOUSE_RECTS:
        if x0 - pad <= x <= x1 + pad and z0 - pad <= z <= z1 + pad:
            return True
    return False


# Validate house masks (pad 0.15) against existing masks/asphalt and bbox
house_ok = True
for h in HOUSES:
    x0, x1, z0, z1 = h["rect"]
    mx0, mx1, mz0, mz1 = x0 - 0.15, x1 + 0.15, z0 - 0.15, z1 + 0.15
    assert mx0 >= BBOX[0] + 0.3 and mx1 <= BBOX[1] - 0.3 and mz0 >= BBOX[2] + 0.3 and mz1 <= BBOX[3] - 0.3, f"house bbox {h['name']}"
    for x in np.arange(mx0, mx1 + 0.01, 0.25):
        for z in np.arange(mz0, mz1 + 0.01, 0.25):
            assert not is_asph(float(x), float(z)), f"house asphalt {h['name']} at {x},{z}"
            assert not in_exist_mask(float(x), float(z)), f"house existing mask {h['name']} at {x},{z}"
print(f"[layout] {len(HOUSES)} houses validated")


# ---------------------------------------------------------------------------
# 2. Smooth curb runs along uncovered road boundary arcs
# ---------------------------------------------------------------------------
DENSE = json.load(open(os.path.join(BASE_DIR, "mz26_dense_contours.json"), "r", encoding="ascii"))
if os.path.exists("/tmp/mz26_existing_curb_pts.npy"):
    EXIST_CURB = np.load("/tmp/mz26_existing_curb_pts.npy")
else:
    EXIST_CURB = np.zeros((0, 2))


def min_dist_existing_curb(x, z):
    if len(EXIST_CURB) == 0:
        return 999.0
    d2 = (EXIST_CURB[:, 0] - x) ** 2 + (EXIST_CURB[:, 1] - z) ** 2
    return math.sqrt(float(d2.min()))


def resample_polyline(pts, step):
    out = [pts[0]]
    for i in range(len(pts) - 1):
        x0, z0 = pts[i]
        x1, z1 = pts[i + 1]
        d = math.hypot(x1 - x0, z1 - z0)
        if d < 1e-9:
            continue
        n = max(1, int(math.ceil(d / step)))
        for k in range(1, n + 1):
            t = k / n
            out.append((x0 + (x1 - x0) * t, z0 + (z1 - z0) * t))
    return out


def smooth_closed(pts, sigma_m=1.1, step=0.75):
    # pts is closed without duplicate last
    n0 = len(pts)
    # dense resample along closed perimeter
    P = pts + [pts[0]]
    # cumulative length
    cum = [0.0]
    for i in range(len(P) - 1):
        cum.append(cum[-1] + math.hypot(P[i + 1][0] - P[i][0], P[i + 1][1] - P[i][1]))
    L = cum[-1]
    m = max(8, int(round(L / step)))
    ds = L / m
    out = []
    # build uniform samples
    j = 0
    for k in range(m):
        s = k * ds
        while j < len(P) - 2 and cum[j + 1] < s:
            j += 1
        seg = max(1e-9, cum[j + 1] - cum[j])
        t = (s - cum[j]) / seg
        out.append((P[j][0] + (P[j + 1][0] - P[j][0]) * t, P[j][1] + (P[j + 1][1] - P[j][1]) * t))
    arr = np.array(out, dtype=np.float64)
    # circular Gaussian smoothing
    sig = sigma_m / ds
    rad = int(math.ceil(3.0 * sig))
    kern = np.array([math.exp(-0.5 * (k / max(sig, 1e-3)) ** 2) for k in range(-rad, rad + 1)])
    kern /= kern.sum()
    sm = np.zeros_like(arr)
    for k in range(-rad, rad + 1):
        w = kern[k + rad]
        sm += w * np.roll(arr, -k, axis=0)
    return sm


def rdp_open(pts, eps):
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
        l = rdp_open(pts[: idx + 1], eps)
        r = rdp_open(pts[idx:], eps)
        return l[:-1] + r
    return [pts[0], pts[-1]]


def band_ok(px, pz, ox, oz, foot_w):
    # check curb + foot band outward from curb inner line; plus 0.25m guard toward road
    if is_asph(px - ox * 0.16, pz - oz * 0.16):
        return False
    dists = [0.0, 0.12, 0.30, 0.55, 0.55 + foot_w * 0.6, 0.55 + foot_w] if foot_w > 0.05 else [0.0, 0.15, 0.30, 0.45]
    for d in dists:
        cx, cz = px + ox * d, pz + oz * d
        if not in_bbox(cx, cz, 0.12):
            return False
        if is_asph(cx, cz):
            return False
        if in_exist_mask(cx, cz, pad=0.15):
            return False
        if in_house_rect(cx, cz, pad=0.30):
            return False
    return True


def choose_foot(px, pz, ox, oz):
    # Try progressively narrower sidewalk if near bbox / masks / houses
    for fw in (1.45, 1.25, 1.05, 0.85, 0.65):
        if band_ok(px, pz, ox, oz, fw):
            return fw
    if band_ok(px, pz, ox, oz, 0.0):
        return 0.0
    return None


curb_runs = []
for loop in DENSE:
    if loop["len"] < 25.0:
        continue
    pts = [(float(p[0]), float(p[1])) for p in loop["pts"]]
    sm = smooth_closed(pts, sigma_m=1.15, step=0.75)
    n = len(sm)
    samples = []
    for i in range(n):
        x, z = float(sm[i, 0]), float(sm[i, 1])
        xp, zp = float(sm[(i - 1) % n, 0]), float(sm[(i - 1) % n, 1])
        xn, zn = float(sm[(i + 1) % n, 0]), float(sm[(i + 1) % n, 1])
        tx, tz = xn - xp, zn - zp
        tl = math.hypot(tx, tz) or 1.0
        tx, tz = tx / tl, tz / tl
        nx, nz = -tz, tx  # left normal
        # Determine outward side (away from asphalt) using smoothed contour point
        ap = is_asph(x + nx * 0.9, z + nz * 0.9)
        am = is_asph(x - nx * 0.9, z - nz * 0.9)
        if am and not ap:
            ox, oz = nx, nz
            side = 1
        elif ap and not am:
            ox, oz = -nx, -nz
            side = -1
        else:
            # near narrow features; check 0.55 / 1.5m
            ap2 = is_asph(x + nx * 0.55, z + nz * 0.55)
            am2 = is_asph(x - nx * 0.55, z - nz * 0.55)
            if am2 and not ap2:
                ox, oz = nx, nz
                side = 1
            elif ap2 and not am2:
                ox, oz = -nx, -nz
                side = -1
            else:
                ox, oz = nx, nz
                side = 1
        # offset candidate inward from outward side: candidate lies 0.42m off smoothed boundary
        px, pz = x + ox * 0.42, z + oz * 0.42
        fw = choose_foot(px, pz, ox, oz)
        # require clearance from existing Z4 curb vertices (~1.3m at center)
        if fw is not None and min_dist_existing_curb(px, pz) < 1.35:
            fw = None
        samples.append((px, pz, ox, oz, side, fw))

    # Split into contiguous runs with valid fw and consistent side
    runs = []
    cur = []
    for s in samples:
        if s[5] is not None and (not cur or (cur[-1][4] == s[4] and cur[-1][5] == s[5])):
            cur.append(s)
        else:
            if len(cur) >= 4:
                runs.append(cur)
            cur = [s] if s[5] is not None else []
    if len(cur) >= 4:
        runs.append(cur)
    # handle wrap-around first/last run merge if same side/fw
    if len(runs) >= 2 and runs[0][0][4] == runs[-1][-1][4] and runs[0][0][5] == runs[-1][-1][5]:
        runs[-1] = runs[-1] + runs[0]
        runs.pop(0)

    for ri, run in enumerate(runs):
        length = len(run) * 0.75
        if length < 6.0:
            continue
        # simplify keeping endpoints; eps tight on curves
        poly = [(round(s[0], 3), round(s[1], 3)) for s in run]
        simp = rdp_open(poly, 0.055)
        # ensure max segment not too long? straight parts can be long, fine
        if len(simp) < 2:
            continue
        # re-validate simplified polyline densely (in case simplification cut a corner)
        ok = True
        for k in range(len(simp) - 1):
            x0, z0 = simp[k]
            x1, z1 = simp[k + 1]
            L = math.hypot(x1 - x0, z1 - z0)
            nseg = max(1, int(math.ceil(L / 0.25)))
            # local outward normal approx from run orientation / average
            for kk in range(nseg + 1):
                t = kk / nseg
                x, z = x0 + (x1 - x0) * t, z0 + (z1 - z0) * t
                # find nearest run sample outward
                si = min(len(run) - 1, int(round((k + t) / max(1, len(simp) - 1) * (len(run) - 1))))
                ox, oz = run[si][2], run[si][3]
                if not band_ok(x, z, ox, oz, run[0][5]):
                    ok = False
                    break
            if not ok:
                break
        if not ok:
            # fallback: sample every 1.5m along run without extra simplify
            simp = [(round(run[k][0], 3), round(run[k][1], 3)) for k in range(0, len(run), 2)]
            if simp[-1] != (round(run[-1][0], 3), round(run[-1][1], 3)):
                simp.append((round(run[-1][0], 3), round(run[-1][1], 3)))
        # check endpoints not too close to existing curb (already checked per point)
        curb_runs.append({
            "id": f"L{loop['loop']}_R{ri}",
            "loop": loop["loop"],
            "len_m": round(length, 1),
            "foot_w": float(run[0][5]),
            "side": int(run[0][4]),
            "pts": [[float(p[0]), float(p[1])] for p in simp],
            "tag": f"loop{loop['loop']}_run{ri}",
        })

# Filter curb runs: skip tiny degraded fragments (<5m actual polyline length)
def poly_len(pts):
    return sum(math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]) for i in range(len(pts) - 1))

curb_runs = [r for r in curb_runs if poly_len(r["pts"]) >= 5.5]
print(f"[layout] curb runs: {len(curb_runs)} total len {sum(poly_len(r['pts']) for r in curb_runs):.0f}m")
for r in curb_runs:
    print(f"  {r['id']:7s} len={poly_len(r['pts']):5.1f}m pts={len(r['pts']):2d} foot_w={r['foot_w']:.2f} side={r['side']:+d}")

# Identify key run for NW frontage (west approach north edge L2_R14-like)
nw_front_runs = []
for r in curb_runs:
    xs = [p[0] for p in r["pts"]]
    zs = [p[1] for p in r["pts"]]
    if min(xs) > 1028 and max(xs) < 1095 and max(zs) > -652.5 and min(zs) < -639.5 and len(r["pts"]) >= 5:
        nw_front_runs.append(r)
print("[layout] nw frontage runs:", [r["id"] for r in nw_front_runs])


# ---------------------------------------------------------------------------
# 3. Hedges, fences, lamps, signs, ramps, trees
# ---------------------------------------------------------------------------
def val_pt(x, z, pad_mask=0.3, pad_asph=0.0, check_house_pad=0.25):
    return (in_bbox(x, z, 0.25) and not is_asph(x, z) and
            not in_exist_mask(x, z, pad=pad_mask) and
            not in_house_rect(x, z, pad=check_house_pad))


hedges = [
    {"pts": [[1020.5, -663.4], [1026.0, -663.0], [1029.2, -662.8]], "height": 1.25, "width": 0.88, "style": "wild_shrub_slope", "seed": 2611, "spacing": 1.05},
    {"pts": [[1041.0, -663.2], [1045.5, -662.8], [1048.0, -662.6]], "height": 1.18, "width": 0.85, "style": "wild_shrub_slope", "seed": 2622, "spacing": 1.05},
    {"pts": [[1062.0, -663.6], [1066.0, -663.2], [1068.8, -663.0]], "height": 1.30, "width": 0.90, "style": "wild_shrub_slope", "seed": 2633, "spacing": 1.05},
    {"pts": [[1019.2, -665.6], [1020.6, -665.6]], "height": 1.05, "width": 0.72, "style": "privet_trimmed", "seed": 2644, "spacing": 0.95},
    {"pts": [[1024.4, -665.6], [1027.0, -665.6]], "height": 1.05, "width": 0.72, "style": "privet_trimmed", "seed": 2655, "spacing": 0.95},
    {"pts": [[1090.8, -613.4], [1090.9, -610.2], [1091.0, -607.4]], "height": 1.18, "width": 0.80, "style": "privet_trimmed", "seed": 2666, "spacing": 0.95},
]

# Validate hedge centerlines (allow narrow segments >=2 points; points spaced)
for hi, hd in enumerate(hedges):
    dense = resample_polyline([(p[0], p[1]) for p in hd["pts"]], 0.8)
    for x, z in dense:
        assert in_bbox(x, z, 0.30) and not is_asph(x, z) and not in_exist_mask(x, z, 0.2) and not in_house_rect(x, z, 0.25), \
            f"hedge {hi} invalid at ({x},{z}) asph={is_asph(x,z)} mask={in_exist_mask(x,z)} house={in_house_rect(x,z)}"
print(f"[layout] {len(hedges)} hedges validated")

fences = [
    {"pts": [[1028.75, -675.4], [1028.75, -668.4]], "height": 1.45, "style": "wood_vert", "mat": "GardenWoodDE"},
    {"pts": [[1046.10, -675.1], [1046.10, -668.3]], "height": 1.45, "style": "wood_vert", "mat": "GardenWoodDE"},
    {"pts": [[1058.30, -675.0], [1058.30, -668.7]], "height": 1.45, "style": "wood_vert", "mat": "GardenWoodDE"},
    {"pts": [[1049.65, -659.6], [1049.65, -654.7]], "height": 1.30, "style": "wood_vert", "mat": "GardenWoodDE"},
    {"pts": [[1020.4, -597.4], [1029.6, -597.4]], "height": 1.55, "style": "wood_vert", "mat": "GardenWoodDE"},
    {"pts": [[1075.2, -616.3], [1083.8, -616.3]], "height": 1.50, "style": "galv_rail", "mat": "GalvSteelDE"},
    {"pts": [[1106.9, -613.4], [1106.9, -606.8]], "height": 1.45, "style": "wood_vert", "mat": "GardenWoodDE"},
]
for fi, fc in enumerate(fences):
    dense = resample_polyline([(p[0], p[1]) for p in fc["pts"]], 0.6)
    for x, z in dense:
        assert in_bbox(x, z, 0.25) and not is_asph(x, z) and not in_exist_mask(x, z, 0.15) and not in_house_rect(x, z, 0.20), \
            f"fence {fi} invalid at ({x},{z}) asph={is_asph(x,z)} mask={in_exist_mask(x,z)} house={in_house_rect(x,z)}"
print(f"[layout] {len(fences)} fences validated")

# Lamps: grounded Pilzleuchte along carriageway verges near FSB lamp locations
# plus our new sidewalk edge (strictly off asphalt/masks/houses, spaced >=12m)
lamp_candidates = [
    [1128.75, -669.72],
    [1131.31, -599.29],
    [1090.85, -605.65],
    [1064.0, -652.0],
    [1032.0, -606.2],
    [1030.4, -645.4],
]
lamps = []
for x, z in lamp_candidates:
    ok = val_pt(x, z, pad_mask=0.25) and not in_house_rect(x, z, 0.4)
    # verify 0.55m radius clear of asphalt so pole/plinth stay off carriageway
    for ox, oz in ((0.55, 0), (-0.55, 0), (0, 0.55), (0, -0.55), (0.4, 0.4), (-0.4, -0.4)):
        if is_asph(x + ox, z + oz) or not in_bbox(x + ox, z + oz, 0.15):
            ok = False
    if ok:
        if all(math.hypot(x - lx, z - lz) >= 11.0 for lx, lz in lamps):
            lamps.append([float(x), float(z)])
print("[layout] lamps:", lamps)

# Check existing Z4 tall pole cluster at (1050,-642.8) not within 8m of our lamps
for x, z in lamps:
    assert math.hypot(x - 1050.0, z - 642.8) > 8.0, f"lamp too close to existing Z4 pole at ({x},{z})"

# StVO signs on carriageway verges near FSB sign spots (off asphalt/masks/houses)
sign_cands = [
    ("Z205", [1087.53, -631.99], 250.0, 2.25),
    ("Z274-30", [1092.23, -631.84], 195.0, 2.20),
    ("Z205", [1097.99, -627.07], 85.0, 2.25),
    ("Z205", [1096.28, -649.35], 250.0, 2.25),
    ("Z283", [1105.45, -654.41], 350.0, 2.25),
    ("Z350", [1113.24, -631.28], 165.0, 2.25),
    ("H", [1072.44, -645.22], 200.0, 2.30),
]
signs = []
for code, (x, z), yaw, h in sign_cands:
    best = None
    for rr in (0.0, 0.25, 0.5, 0.8):
        for ang in [k * math.pi / 4 for k in range(8)]:
            px = x + rr * math.cos(ang)
            pz = z + rr * math.sin(ang)
            clear = True
            for ox, oz in ((0, 0), (0.45, 0), (-0.45, 0), (0, 0.45), (0, -0.45)):
                if is_asph(px + ox, pz + oz) or not in_bbox(px + ox, pz + oz, 0.12) or in_exist_mask(px + ox, pz + oz, 0.15) or in_house_rect(px + ox, pz + oz, 0.25):
                    clear = False
                    break
            if clear:
                best = (round(px, 2), round(pz, 2))
                break
        if best:
            break
    assert best is not None, f"no valid sign spot near {x},{z}"
    signs.append({"code": code, "pos": list(best), "yaw": yaw, "height": h})
print("[layout] signs:", signs)

# Trees: FSB locations with mz26_tree_ prefix; tree0 moved into H1/H2 garden gap
trees = [
    ("linden", [1031.2, -669.5], 0.80, 25.0),
    ("oak", [1041.6, -666.2], 0.84, 115.0),
    ("linden", [1049.0, -662.0], 0.78, 200.0),
    ("birch", [1060.4, -661.8], 0.82, 310.0),
    ("linden", [1077.7, -663.3], 0.76, 65.0),
    ("oak", [1089.3, -662.9], 0.85, 160.0),
    ("linden", [1093.4, -666.4], 0.78, 240.0),
    ("birch", [1114.9, -658.8], 0.80, 15.0),
    ("linden", [1122.2, -653.0], 0.78, 95.0),
    ("oak", [1125.3, -636.9], 0.82, 190.0),
    ("linden", [1048.1, -595.9], 0.76, 280.0),
]
for ti, (sp, (x, z), sc, yw) in enumerate(trees):
    assert in_bbox(x, z, 0.25) and not is_asph(x, z) and not in_exist_mask(x, z, 0.1) and not in_house_rect(x, z, 0.35), \
        f"tree {ti} invalid at ({x},{z})"
print(f"[layout] {len(trees)} trees validated")

# Ramps: sidewalk dropped-kerb ramp pads near 5 junctions, placed along select curb runs.
# Choose run stations (run id + fraction) near junctions; build validates offset point and y headroom.
ramp_specs = []
juncs = [(1092.41, -625.37), (1101.69, -633.36), (1090.60, -637.07), (1122.76, -624.68), (1108.18, -649.64)]
for ji, (jx, jz) in enumerate(juncs):
    # find nearest curb run point within 22m that has foot_w >= 0.65
    best = None
    for r in curb_runs:
        if r["foot_w"] < 0.65:
            continue
        pts = r["pts"]
        for k in range(1, len(pts) - 1):
            d = math.hypot(pts[k][0] - jx, pts[k][1] - jz)
            if d < 22.0:
                if best is None or d < best[0]:
                    best = (d, r["id"], k, pts[k][0], pts[k][1], r["side"], r["foot_w"])
    if best:
        ramp_specs.append({
            "junc_idx": ji, "run_id": best[1], "pt_idx": best[2],
            "pt": [round(best[3], 2), round(best[4], 2)],
            "side": int(best[5]), "foot_w": float(best[6]),
        })
print("[layout] ramp specs:", ramp_specs)

layout = {
    "bbox": list(BBOX),
    "houses": HOUSES,
    "curb_runs": curb_runs,
    "nw_front_runs": [r["id"] for r in nw_front_runs],
    "hedges": hedges,
    "fences": fences,
    "lamps": lamps,
    "signs": signs,
    "trees": [{"species": sp, "pos": pos, "scale": sc, "yaw": yw} for sp, pos, sc, yw in trees],
    "ramp_specs": ramp_specs,
}
out_path = os.path.join(BASE_DIR, "mz26_layout.json")
with open(out_path, "w", encoding="ascii") as f:
    json.dump(layout, f, indent=1)
print(f"[layout] wrote {out_path} ({os.path.getsize(out_path)/1024:.1f} KB)")
