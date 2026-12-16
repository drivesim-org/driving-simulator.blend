#!/usr/bin/env python3
"""ASCII exact-FSB + existing-GLB coverage maps around candidate sites."""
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
covs = {k: np.load(os.path.join(SCR, f"cov1m_{k}.npy")) for k in ROIS}
idx = fx.ExactFSBIndex()

def cov_at(roi, wx, wz):
    x0, x1, z0, z1 = ROIS[roi]
    i = int(np.floor(wx - x0)); j = int(np.floor(wz - z0))
    c = covs[roi]
    if 0 <= j < c.shape[0] and 0 <= i < c.shape[1]:
        return bool(c[j, i])
    return False

def draw_box(title, roi, xa, xb, za, zb, step=1.0):
    print(f"\n=== {title} [{roi}] x={xa}..{xb} z={za}..{zb} step={step} ===")
    zs = np.arange(za, zb + 1e-6, step)
    xs = np.arange(xa, xb + 1e-6, step)
    # ASCII header: tens of x (for step=1) or 2-digit labels (for step=2)
    hdr = []
    for x in xs:
        if step >= 2.0:
            hdr.append(str(int(round(x)) % 100))
        else:
            hdr.append(str(int(round(x)) % 10))
    print("        " + (" " * 4) if step >= 2 else "        ", end="")
    if step >= 2.0:
        print(" ".join(hdr[:len(hdr)]))
    else:
        print("".join(hdr))
    for z in zs:
        row = []
        for x in xs:
            hits = idx.hits_at(float(x), float(z))
            mats = {m for m, _, _ in hits}
            if 0 in mats:
                row.append("#")
            elif not hits:
                row.append("~")
            elif cov_at(roi, float(x), float(z)):
                row.append("o")
            else:
                row.append(".")
        if step >= 2.0:
            print(f"{z:7.1f} " + "  ".join(row))
        else:
            print(f"{z:7.1f} " + "".join(row))
    print(f"        (x0={xa}, dx={step})")

if __name__ == "__main__":
    boxes = json.loads(sys.argv[1]) if len(sys.argv) > 1 else [
        ("NH_C0_junction", "nordhoff", 1170, 1222, -616, -590, 1.0),
        ("NH_C1_verge", "nordhoff", 1140, 1200, -450, -416, 2.0),
        ("NH_C6_median", "nordhoff", 1104, 1128, -458, -428, 1.0),
        ("NH_C7_south", "nordhoff", 1160, 1184, -376, -336, 1.0),
        ("BK_C4_east", "birken", 1118, 1134, -192, -142, 1.0),
        ("BK_C6_C5", "birken", 1038, 1068, -308, -258, 1.0),
        ("BK_C7_curve", "birken", 1060, 1088, -240, -214, 1.0),
    ]
    for b in boxes:
        draw_box(*b)
