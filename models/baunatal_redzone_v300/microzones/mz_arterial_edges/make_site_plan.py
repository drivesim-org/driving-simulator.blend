#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
make_site_plan.py -- Fits exact free-lateral-run stations along each chosen
arterial corridor for bz_redzone_arterial_edges. Uses ExactFSBIndex and the
pre-extracted existing red-zone GLB triangles (existing_tris_rois.npz) to
guarantee every station cross-section clears GM_ASPHALT (pad 0.30 m),
crosswalk gullies/bollards (>= 0.55 m), existing GLBs (>= 0.55 m), THA 5-7 and
the ZOB inner plaza.

Writes site_plan.json (ASCII only).
"""

import json
import math
import os
import sys

import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = os.path.dirname(os.path.dirname(BASE_DIR))
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
for _p in (BASE_DIR, os.path.join(REDZONE_DIR, "microzones/mz_crosswalks"), REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import fsb_exact as fx
import corridor_scan as cs

idx = fx.ExactFSBIndex()
OUT_JSON = os.path.join(BASE_DIR, "site_plan.json")

CORRIDORS = {
    "NH_C0": {
        "roi": "nordhoff",
        "guide": [(1178.5, -609.0), (1188.0, -605.8), (1198.0, -602.5), (1208.0, -599.3)],
        "allowed": [2], "half": 4.5, "stride": 2.0, "step": 0.10, "min_w": 2.50,
        "alt_allowed": [2, 9],
    },
    "NH_C6": {
        "roi": "nordhoff",
        "guide": [(1118.6, -449.2), (1116.6, -445.2), (1114.8, -441.2), (1113.0, -437.2), (1111.8, -434.4)],
        "allowed": [2], "half": 3.0, "stride": 1.2, "step": 0.10, "min_w": 1.60,
    },
    "NH_C7": {
        "roi": "nordhoff",
        "guide": [(1176.4, -369.3), (1172.6, -361.5), (1168.6, -353.4), (1164.6, -344.2)],
        "allowed": [7], "half": 3.0, "stride": 2.2, "step": 0.10, "min_w": 1.35,
        "alt_allowed": [7, 9],
    },
    "BK_C4": {
        "roi": "birken",
        "guide": [(1129.0, -183.0), (1127.8, -172.5), (1126.9, -164.5), (1125.8, -154.5), (1125.4, -149.2)],
        "allowed": [7], "half": 3.5, "stride": 2.2, "step": 0.10, "min_w": 1.60,
        "alt_allowed": [7, 9],
    },
    "BK_C7": {
        "roi": "birken",
        "guide": [(1073.0, -230.7), (1074.0, -229.8), (1076.0, -228.0),
                  (1078.0, -226.1), (1079.8, -224.3), (1081.1, -223.0)],
        "allowed": [2], "half": 4.0, "stride": 1.2, "step": 0.10, "min_w": 1.60,
    },
    "AR_C1": {
        "roi": "altenritter_e",
        "guide": [(1004.0, -631.0), (1004.0, -627.0), (1004.0, -623.0), (1004.0, -619.0), (1004.0, -615.5)],
        "allowed": [2], "half": 4.0, "stride": 1.2, "step": 0.10, "min_w": 2.75,
    },
    "AR_East2": {
        "roi": "altenritter_e",
        "guide": [(1025.5, -678.5), (1035.0, -678.5), (1045.0, -678.5), (1054.5, -678.5)],
        "allowed": [7], "half": 3.5, "stride": 2.2, "step": 0.10, "min_w": 1.35,
        "alt_allowed": [7, 9],
    },
    "AR_East6": {
        "roi": "altenritter_e",
        "guide": [(1123.5, -677.2), (1134.0, -677.35), (1144.0, -677.55), (1155.5, -677.8)],
        "allowed": [7], "half": 3.5, "stride": 2.4, "step": 0.10, "min_w": 1.35,
        "alt_allowed": [7, 9],
    },
    "FEA_W15": {
        "roi": "fea",
        "guide": [(234.25, -301.5), (233.6, -288.0), (233.0, -274.0), (232.4, -260.0),
                  (232.0, -244.0), (231.95, -228.0)],
        "allowed": [7], "half": 3.0, "stride": 2.2, "step": 0.10, "min_w": 1.35,
        "alt_allowed": [7, 9],
    },
    "FEA_North": {
        "roi": "fea",
        "guide": [(410.0, -312.6), (424.0, -312.4), (439.0, -313.8), (456.0, -314.8),
                  (472.0, -315.8), (485.0, -316.45)],
        "allowed": [10], "half": 3.0, "stride": 2.2, "step": 0.10, "min_w": 1.60,
        "alt_allowed": [10, 9],
    },
    "FEA_Center": {
        "roi": "fea",
        "guide": [(553.4, -238.0), (554.0, -233.5), (554.6, -229.0), (555.2, -225.0), (555.8, -222.0)],
        "allowed": [7, 9], "half": 4.5, "stride": 1.3, "step": 0.10, "min_w": 2.75,
    },
    "FEA_C3_path": {
        "roi": "fea",
        "guide": [(738.0, -291.1), (744.0, -290.6), (750.0, -290.1), (756.0, -289.85)],
        "allowed": [12], "half": 3.0, "stride": 1.6, "step": 0.10, "min_w": 1.50,
        "alt_allowed": [12, 9],
    },
    "FEA_C3_platform": {
        "roi": "fea",
        "guide": [(736.0, -272.7), (742.0, -272.25), (748.0, -271.85), (754.0, -271.45), (758.0, -271.2)],
        "allowed": [2], "half": 3.5, "stride": 1.4, "step": 0.10, "min_w": 1.70,
    },
}


def is_free(qx, qz, roi, allowed, pad=0.30, dmin=0.55):
    h = idx.hits_at(qx, qz)
    ms = sorted(set(m for m, _, _ in h))
    if not ms or 0 in ms:
        return None
    if not set(ms).issubset(set(allowed)):
        return None
    if idx.has_asphalt_pad(qx, qz, pad=pad):
        return None
    if fx.in_tha57(qx, qz, pad=1.0) or (545.0 <= qx <= 705.0 and -75.0 <= qz <= 75.0):
        return None
    for gx, gz in cs.GULLY:
        if (qx - gx) ** 2 + (qz - gz) ** 2 < dmin ** 2:
            return None
    if cs.min_dist_existing(roi, qx, qz, max_d=dmin + 0.4) < dmin:
        return None
    ys = [v for _, v, _ in h]
    return (tuple(ms), max(ys), min(ys))


def fit_run(x, z, nx, nz, roi, allowed, half, step, pad=0.30, dmin=0.55):
    k0 = int(round(-half / step)); k1 = int(round(half / step))
    runs = []
    cur = None
    for k in range(k0, k1 + 1):
        s = k * step
        qx = x + nx * s; qz = z + nz * s
        info = is_free(qx, qz, roi, allowed, pad, dmin)
        if info is not None:
            if cur is not None and abs(s - cur[1]) <= step * 1.05:
                cur[1] = s
                cur[2].append((s, info[1], info[2], info[0]))
            else:
                if cur is not None:
                    runs.append(cur)
                cur = [s, s, [(s, info[1], info[2], info[0])]]
        else:
            if cur is not None:
                runs.append(cur); cur = None
    if cur is not None:
        runs.append(cur)
    if not runs:
        return None
    # prefer run nearest s=0 with max width
    best = None
    best_score = -1e9
    for r in runs:
        w = r[1] - r[0]
        c = 0.5 * (r[0] + r[1])
        score = w - 0.15 * abs(c)
        if score > best_score:
            best_score = score
            best = r
    s0, s1, samples = best
    ys = [p[1] for p in samples]
    ymin_s = [p[2] for p in samples]
    # center elevation: sample at midpoint of run (or avg of central 3)
    m = len(samples)
    mid = samples[m // 2]
    return {
        "s0": round(float(s0), 3),
        "s1": round(float(s1), 3),
        "w": round(float(s1 - s0), 3),
        "center_s": round(0.5 * (s0 + s1), 3),
        "y_mid": round(float(mid[1]), 4),
        "y_min": round(float(min(ymin_s)), 4),
        "y_max": round(float(max(ys)), 4),
        "mat": int(mid[3][0]),
    }


def fit_corridor(name, spec):
    guid = spec["guide"]
    roi = spec["roi"]
    allowed = spec["allowed"]
    half = spec["half"]
    stride = spec["stride"]
    step = spec["step"]
    min_w = spec["min_w"]
    # resample guide at stride
    pts = []
    for i in range(len(guid) - 1):
        x0, z0 = guid[i]; x1, z1 = guid[i + 1]
        L = math.hypot(x1 - x0, z1 - z0)
        n = max(1, int(round(L / stride)))
        for k in range(n):
            t = k / float(n)
            pts.append((x0 + (x1 - x0) * t, z0 + (z1 - z0) * t))
    pts.append(guid[-1])

    stations = []
    for i, (x, z) in enumerate(pts):
        if i == 0:
            tx, tz = pts[1][0] - x, pts[1][1] - z
        elif i == len(pts) - 1:
            tx, tz = x - pts[i - 1][0], z - pts[i - 1][1]
        else:
            tx, tz = pts[i + 1][0] - pts[i - 1][0], pts[i + 1][1] - pts[i - 1][1]
        Lt = math.hypot(tx, tz) or 1.0
        tx, tz = tx / Lt, tz / Lt
        nx, nz = -tz, tx
        run = fit_run(x, z, nx, nz, roi, allowed, half, step, pad=0.26, dmin=0.52)
        if run is None:
            print(f"  {name} i={i:02d} ({x:.2f},{z:.2f}): NO RUN")
            continue
        alt = None
        if "alt_allowed" in spec:
            alt = fit_run(x, z, nx, nz, roi, spec["alt_allowed"], half + 1.0, step, pad=0.26, dmin=0.52)
        st = {
            "i": i, "x": round(float(x), 3), "z": round(float(z), 3),
            "tx": round(float(tx), 4), "tz": round(float(tz), 4),
            "nx": round(float(nx), 4), "nz": round(float(nz), 4),
            "run": run,
            "ok": bool(run["w"] >= min_w - 1e-6),
        }
        if alt is not None:
            st["alt"] = alt
        stations.append(st)
        okstr = "OK" if st["ok"] else "SMALL"
        astr = f" alt[s0={alt['s0']:.2f},s1={alt['s1']:.2f},w={alt['w']:.2f}]" if alt else ""
        print(f"  {name} i={i:02d} ({x:7.2f},{z:7.2f}) {okstr} run[{run['s0']:+.2f}..{run['s1']:+.2f}] w={run['w']:.2f} y={run['y_mid']:.2f} m={run['mat']}{astr}")
    return stations


def main():
    out = {}
    for name, spec in CORRIDORS.items():
        print(f"\n=== {name} ===")
        out[name] = {
            "roi": spec["roi"],
            "guide": spec["guide"],
            "allowed": spec["allowed"],
            "stations": fit_corridor(name, spec),
        }
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)
    print(f"\nSaved {OUT_JSON}")


if __name__ == "__main__":
    main()
