#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Probe candidate Baunatal signalized junctions for FSB road/kerb layout."""
import json
import math
import os
import sys
import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MICROZONES_DIR = os.path.dirname(BASE_DIR)
REDZONE_DIR = os.path.dirname(MICROZONES_DIR)
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
CW_DIR = os.path.join(MICROZONES_DIR, "mz_crosswalks")
for p in (BASE_DIR, CW_DIR, REDZONE_DIR, V300_DIR):
    if p not in sys.path:
        sys.path.insert(0, p)

import redzone_common as rc
import fsb_exact as fx

idx = fx.ExactFSBIndex()
mask = rc.RedZoneMask()

# Load building occupancy from mz_wayfinding
occ = np.load(os.path.join(MICROZONES_DIR, "mz_wayfinding", "fsb_bldg_occ.npz"))["occ"]
occ_meta = json.load(open(os.path.join(MICROZONES_DIR, "mz_wayfinding", "fsb_bldg_occ.json")))
OX0, OZ0, ORES = float(occ_meta["x0"]), float(occ_meta["z0"]), float(occ_meta["res"])

def bldg_hit(wx, wz):
    ix = int(math.floor((wx - OX0) / ORES))
    iz = int(math.floor((wz - OZ0) / ORES))
    return bool(occ[iz, ix]) if 0 <= ix < occ.shape[1] and 0 <= iz < occ.shape[0] else False

# Load crosswalk manifest furniture (bollards, tactiles) and street furniture
cw = json.load(open(os.path.join(CW_DIR, "mz_crosswalks_manifest.json")))
furn = []
for it in cw["items"]:
    if it["type"] in ("bollard", "tactile_full", "tactile_ribbed", "tactile_blister"):
        furn.append((it["x"], it["z"], it["type"]))
sf_path = os.path.join(MICROZONES_DIR, "mz_street_furniture", "street_furniture_plan.json")
if os.path.exists(sf_path):
    sf = json.load(open(sf_path))
    for it in sf["items"]:
        furn.append((it["x"], it["z"], "sf_" + it["type"]))
print("Furniture count:", len(furn))

# Candidate real intersections (from w/*.json.gz signals + wayfinding + crosswalk sites)
sites = [
    ("ulmen_nordhoff_altritter", 1186.7, -584.1),
    ("fea_europa_langenberg", 830.5, -358.8),
    ("birkenallee_altritter", 1090.6, -637.1),
    ("kirchbaunaer_stadtmitte", 984.9, -12.6),
    ("kirchbaunaer_wiesental_markt", 1038.4, -261.1),
    ("kirchbaunaer_mozart", 1079.0, 213.1),
    ("fea_central_5arm", 525.7, -310.5),
    ("fea_rudolfdiesel_ped", 561.5, -319.5),
    ("fea_sds_west", -333.6, -361.3),
    ("theodorheuss_rd_curve", 603.4, 215.1),
    ("theodorheuss_w_west", 655.7, 193.1),
    ("fea_kirch_arc", 393.3, -303.1),
    ("fea_east_stadt", 717.7, -265.1),
    ("kirchbaunaer_nordhoff", 1062.4, -322.8),
]

for name, cx, cz in sites:
    # find clear kerb/verge points within r 8..38m that are >= 0.50m outside asphalt, not building
    spots = []
    for r in np.arange(6.0, 42.0, 1.0):
        n = max(16, int(2 * math.pi * r / 0.8))
        for k in range(n):
            ang = 2 * math.pi * k / n
            x = cx + r * math.cos(ang)
            z = cz + r * math.sin(ang)
            if not mask.contains(x, z):
                continue
            if 720 - 3 <= x <= 880 + 3 and 130 - 3 <= z <= 240 + 3:
                continue
            if 545 - 3 <= x <= 705 + 3 and -75 - 3 <= z <= 75 + 3:
                continue
            mats = idx.mats_at(x, z)
            if not (8 in mats or 9 in mats or 7 in mats or 2 in mats):
                continue
            if idx.has_asphalt_pad(x, z, pad=0.52):
                continue
            if bldg_hit(x, z) or bldg_hit(x + 0.3, z) or bldg_hit(x - 0.3, z) or bldg_hit(x, z + 0.3) or bldg_hit(x, z - 0.3):
                continue
            # furniture distance
            dmin_f = min((math.hypot(x - fx0, z - fz0) for fx0, fz0, _ in furn), default=999.0)
            if dmin_f < 1.0:
                continue
            spots.append((r, x, z, sorted(mats), dmin_f))
            if len(spots) >= 30:
                break
        if len(spots) >= 30:
            break
    print(f"\n=== {name} ({cx},{cz}) : {len(spots)} clear kerb spots ===")
    # group by angle octant and distance band
    for sp in spots[:12]:
        r, x, z, mats, df = sp
        print(f"  r={r:4.1f} ({x:8.2f},{z:8.2f}) mats={mats} d_furn={df:.1f}m ang={math.degrees(math.atan2(z-cz, x-cx)):6.1f}")
