#!/usr/bin/env python3
"""Exact 0.5m ASCII maps for candidate median/pad sites (exact FSB hits)."""
import os, sys, math
import numpy as np

REDZONE_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300"
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
MZ = os.path.join(REDZONE_DIR, "microzones/mz_arterial_edges")
for _p in (MZ, os.path.join(REDZONE_DIR, "microzones/mz_crosswalks"), REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import fsb_exact as fx, corridor_scan as cs

idx = fx.ExactFSBIndex()

def map_exact(title, roi, xa, xb, za, zb, step=0.5):
    print(f"\n=== {title} [{roi}] x={xa}..{xb} z={za}..{zb} step={step} ===")
    xs = np.arange(xa, xb + 1e-6, step)
    # header with x mod 10 every 1m
    hdr = "".join(str(int(round(x)) % 10) if abs(x - round(x)) < 1e-6 else " " for x in xs)
    print("        " + hdr)
    for z in np.arange(za, zb + 1e-6, step):
        row = []
        for x in xs:
            h = idx.hits_at(float(x), float(z))
            ms = sorted(set(m for m, _, _ in h))
            if not ms:
                ch = "~"
            elif 0 in ms:
                ch = "#"
            else:
                # quick free check at pad 0.25 + existing >=0.5 + gully >=0.55
                d_ex = cs.min_dist_existing(roi, float(x), float(z), max_d=0.7)
                pad_hit = idx.has_asphalt_pad(float(x), float(z), pad=0.25)
                g_ok = all((x - gx) ** 2 + (z - gz) ** 2 >= 0.55 ** 2 for gx, gz in cs.GULLY)
                if not pad_hit and d_ex >= 0.5 and g_ok:
                    ch = str(ms[0]) if len(ms) == 1 else "F"
                else:
                    ch = "o"
            row.append(ch)
        print(f"{z:7.1f} " + "".join(row))

if __name__ == "__main__":
    map_exact("NH_C6_median", "nordhoff", 1104, 1136, -458, -428, 0.5)
    map_exact("NH_C0_junction", "nordhoff", 1170, 1224, -616, -588, 0.5)
    map_exact("AR_C1_pad", "altenritter_e", 994, 1016, -636, -610, 0.5)
    map_exact("BK_C7_curve", "birken", 1062, 1090, -238, -218, 0.5)
    map_exact("FEA_embank_C3", "fea", 726, 772, -302, -266, 0.5)
    map_exact("NH_C1_diag", "nordhoff", 1142, 1200, -452, -416, 1.0)
