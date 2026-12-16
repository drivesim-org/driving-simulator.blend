#!/usr/bin/env python3
"""Print exact cell-center ASCII maps (x.5, z.5) for all clean_strips components."""
import json, os, sys
import numpy as np

REDZONE_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300"
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
MZ = os.path.join(REDZONE_DIR, "microzones/mz_arterial_edges")
for _p in (MZ, os.path.join(REDZONE_DIR, "microzones/mz_crosswalks"), REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import fsb_exact as fx

SCR = "/home/user/.gemini/antigravity/brain/dc538804-6411-49e8-a859-3df201100547/scratch/qa_arterial_edges"
ROIS = {
    "nordhoff": (1030, 1250, -640, -335),
    "birken": (900, 1130, -360, -140),
    "altenritter_e": (640, 1250, -720, -570),
    "fea": (180, 790, -405, -205),
}
grids = {k: np.load(os.path.join(SCR, f"grid1m_{k}.npy")) for k in ROIS}
covs = {k: np.load(os.path.join(SCR, f"cov1m_{k}.npy")) for k in ROIS}
data = json.load(open(os.path.join(SCR, "clean_strips.json")))

def dilate8(m):
    t = m.copy()
    t[1:] |= m[:-1]; t[:-1] |= m[1:]
    t[:, 1:] |= m[:, :-1]; t[:, :-1] |= m[:, 1:]
    t[1:, 1:] |= m[:-1, :-1]; t[:-1, :-1] |= m[1:, 1:]
    t[1:, :-1] |= m[:-1, 1:]; t[:-1, 1:] |= m[1:, :-1]
    return t

def map_comp(name, cidx):
    c = data[name][cidx]
    x0, x1, z0, z1 = ROIS[name]
    g = grids[name]; cov = covs[name]
    H, W = g.shape
    bx0, bx1, bz0, bz1 = c["bbox"]
    i0 = int(round(bx0 - x0 - 0.5)); i1 = int(round(bx1 - x0 - 0.5))
    j0 = int(round(bz0 - z0 - 0.5)); j1 = int(round(bz1 - z0 - 0.5))
    i0 = max(0, i0 - 1); i1 = min(W - 1, i1 + 1)
    j0 = max(0, j0 - 1); j1 = min(H - 1, j1 + 1)
    cov_d = dilate8(cov)
    cellset = set((round(x - x0 - 0.5), round(z - z0 - 0.5)) for x, z in c["cells_xz"])
    print(f"\n=== {name} C{cidx} n={c['n']} bbox={c['bbox']} L={c['L']} W={c['W']} axis={c['axis']} ===")
    print("      " + "".join(str(int(x0 + (i + 0.5)) % 10) for i in range(i0, i1 + 1)))
    for j in range(j0, j1 + 1):
        row = []
        for i in range(i0, i1 + 1):
            if (i, j) in cellset:
                ch = "*"
            elif g[j, i] == 0:
                ch = "#"
            elif g[j, i] == 255:
                ch = "~"
            elif cov_d[j, i]:
                ch = "o"
            elif cov[j, i]:
                ch = "c"
            else:
                ch = "."
            row.append(ch)
        print(f"{z0 + j + 0.5:7.1f} " + "".join(row))

if __name__ == "__main__":
    args = sys.argv[1:]
    if args:
        for a in args:
            nm, ci = a.split(":")
            map_comp(nm, int(ci))
    else:
        for nm, ci in [("nordhoff", 6), ("nordhoff", 7), ("nordhoff", 2), ("birken", 4), ("birken", 6), ("birken", 7), ("altenritter_e", 2), ("altenritter_e", 6), ("altenritter_e", 1), ("fea", 4), ("fea", 7), ("fea", 2), ("fea", 3), ("fea", 6), ("fea", 13), ("fea", 20)]:
            map_comp(nm, ci)
