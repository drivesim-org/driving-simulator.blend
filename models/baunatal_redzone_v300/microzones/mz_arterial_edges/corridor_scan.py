#!/usr/bin/env python3
"""Scan exact FSB ground mats and existing-GLB clearance along candidate corridors."""
import math, os, sys
import numpy as np

REDZONE_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300"
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
MZ = os.path.join(REDZONE_DIR, "microzones/mz_arterial_edges")
for _p in (MZ, os.path.join(REDZONE_DIR, "microzones/mz_crosswalks"), REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import fsb_exact as fx

SCR = "/home/user/.gemini/antigravity/brain/dc538804-6411-49e8-a859-3df201100547/scratch/qa_arterial_edges"
idx = fx.ExactFSBIndex()
tris_npz = np.load(os.path.join(SCR, "existing_tris_rois.npz"))

# Load existing tris by ROI
EX_TRIS = {k: tris_npz[k] for k in tris_npz.files}
# Precompute 2D bboxes of existing tris
EX_BBOX = {}
for k, t in EX_TRIS.items():
    if len(t) == 0:
        EX_BBOX[k] = None
        continue
    xmin = t[:, :, 0].min(axis=1); xmax = t[:, :, 0].max(axis=1)
    zmin = t[:, :, 2].min(axis=1); zmax = t[:, :, 2].max(axis=1)
    EX_BBOX[k] = (xmin, xmax, zmin, zmax)

import json
cw = json.load(open(os.path.join(REDZONE_DIR, "microzones/mz_crosswalks/mz_crosswalks_manifest.json")))
GULLY = [(it["x"], it["z"]) for it in cw["items"] if it["type"] in ("gully", "bollard")]

def min_dist_existing(roi, x, z, max_d=1.0):
    """Exact 2D distance from point (x,z) to nearest existing triangle (bbox-filtered, conservative using segment distance)."""
    t = EX_TRIS[roi]
    bb = EX_BBOX[roi]
    if bb is None or len(t) == 0:
        return 99.0
    xmin, xmax, zmin, zmax = bb
    # filter tris within max_d of point bbox
    sel = (xmin <= x + max_d) & (xmax >= x - max_d) & (zmin <= z + max_d) & (zmax >= z - max_d)
    if not np.any(sel):
        return 99.0
    ts = t[sel][:, :, [0, 2]]  # (K,3,2)
    # point to each edge segment distance
    best = 1e9
    px, pz = np.array([x, z]), None
    for e in range(3):
        a = ts[:, e]; b = ts[:, (e + 1) % 3]
        ab = b - a
        l2 = (ab ** 2).sum(axis=1)
        l2 = np.where(l2 < 1e-12, 1e-12, l2)
        tpar = np.clip(((x - a[:, 0]) * ab[:, 0] + (z - a[:, 1]) * ab[:, 1]) / l2, 0.0, 1.0)
        cx = a[:, 0] + tpar * ab[:, 0]; cz = a[:, 1] + tpar * ab[:, 1]
        d = np.sqrt((x - cx) ** 2 + (z - cz) ** 2)
        best = min(best, float(d.min()))
    return best

def scan_corridor(name, roi, polyline, half_w=6.0, step=0.25, stride=4.0):
    """polyline: list of (x,z). Output lateral runs every stride metres."""
    # compute cumulative stations
    pts = []
    for i in range(len(polyline) - 1):
        x0, z0 = polyline[i]; x1, z1 = polyline[i + 1]
        dx, dz = x1 - x0, z1 - z0
        L = math.hypot(dx, dz)
        n = max(1, int(L / 0.5))
        for k in range(n):
            t = k / n
            pts.append((x0 + dx * t, z0 + dz * t, dx / L, dz / L))
    pts.append((polyline[-1][0], polyline[-1][1], pts[-1][2], pts[-1][3]))
    print(f"\n=== {name} [{roi}] stations~{len(pts)//2} ===")
    acc = 0.0
    next_print = 0.0
    for (x, z, tx, tz) in pts:
        if acc + 1e-9 < next_print:
            acc += 0.5
            continue
        next_print += stride
        nx, nz = -tz, tx  # positive s = left of travel
        # gather lateral runs
        runs = []
        cur = None
        for k in range(int(-half_w / step), int(half_w / step) + 1):
            s = k * step
            qx = x + nx * s; qz = z + nz * s
            h = idx.hits_at(qx, qz)
            ms = sorted(set(m for m, _, _ in h))
            if not ms:
                cat = "~"
            elif 0 in ms:
                cat = "#"
            else:
                free = True
                # check asphalt pad 0.25
                if idx.has_asphalt_pad(qx, qz, pad=0.25):
                    free = False
                d_ex = min_dist_existing(roi, qx, qz, max_d=0.6) if free else 99.0
                if d_ex < 0.45:
                    free = False
                for gx, gz in GULLY:
                    if (qx - gx) ** 2 + (qz - gz) ** 2 < 0.6 ** 2:
                        free = False
                if fx.in_tha57(qx, qz, pad=1.0) or (545 <= qx <= 705 and -75 <= qz <= 75):
                    free = False
                cat = "F" if free else "o"
            if cat in ("~", "o", "#"):
                if cur is not None:
                    runs.append(cur); cur = None
                continue
            # merge contiguous F / mat groups with same free state + mat
            key = (cat, ms[0] if len(ms) == 1 else -1)
            if cur is not None and cur[0] == key:
                cur[2] = s
            else:
                if cur is not None:
                    runs.append(cur)
                cur = [key, s, s]
        if cur is not None:
            runs.append(cur)
        rstr = " ".join(f"{'F' if k[0]=='F' else 'm' + str(k[0])}[{s0:+.1f}..{s1:+.1f}]" for k, s0, s1 in runs)
        print(f" ({x:7.1f},{z:7.1f}) t=({tx:+.2f},{tz:+.2f}) {rstr}")
        acc += 0.5

if __name__ == "__main__":
    # define corridors along candidate arterial edges from probe maps
    scan_corridor("FEA_W15_x234", "fea", [(234.5, -306.0), (234.0, -264.0), (233.0, -222.0)], half_w=4.5, stride=8.0)
    scan_corridor("BK_Kirchbaunaer_x1126", "birken", [(1127.0, -188.0), (1126.0, -168.0), (1124.5, -146.0)], half_w=4.5, stride=7.0)
    scan_corridor("BK_mid_x1056", "birken", [(1050.0, -300.0), (1056.0, -284.0), (1063.0, -264.0)], half_w=4.5, stride=5.0)
    scan_corridor("NH_south_x1170", "nordhoff", [(1177.0, -372.0), (1170.0, -356.0), (1164.0, -340.0)], half_w=4.5, stride=5.0)
    scan_corridor("AR_east_z678", "altenritter_e", [(1024.0, -678.0), (1070.0, -678.0)], half_w=4.5, stride=6.0)
    scan_corridor("AR_east6_z678", "altenritter_e", [(1120.0, -678.0), (1158.0, -678.0)], half_w=4.5, stride=6.0)
    scan_corridor("FEA_north_z314", "fea", [(408.0, -313.5), (455.0, -315.5), (502.0, -318.0)], half_w=4.5, stride=8.0)
    scan_corridor("FEA_center_x554", "fea", [(551.0, -268.0), (554.0, -245.0), (557.0, -224.0)], half_w=4.5, stride=7.0)
    scan_corridor("FEA_west_x225", "fea", [(224.5, -268.0), (225.0, -248.0), (225.5, -226.0)], half_w=4.5, stride=7.0)
    scan_corridor("FEA_embank_z271", "fea", [(730.0, -271.5), (746.0, -272.0), (764.0, -272.0)], half_w=4.5, stride=6.0)
    scan_corridor("BK_curve", "birken", [(1069.0, -234.0), (1076.0, -228.0), (1083.0, -221.5)], half_w=4.5, stride=4.0)
