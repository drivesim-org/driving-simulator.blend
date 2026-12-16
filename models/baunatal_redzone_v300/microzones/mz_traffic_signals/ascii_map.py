#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ASCII map debugger for candidate signal junctions (FSB ground mats + building + mask)."""
import json, math, os, sys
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
occ = np.load(os.path.join(MICROZONES_DIR, "mz_wayfinding", "fsb_bldg_occ.npz"))["occ"]
meta = json.load(open(os.path.join(MICROZONES_DIR, "mz_wayfinding", "fsb_bldg_occ.json")))
OX0, OZ0, ORES = float(meta["x0"]), float(meta["z0"]), float(meta["res"])
def bldg_hit(x, z):
    ix = int(math.floor((x - OX0) / ORES)); iz = int(math.floor((z - OZ0) / ORES))
    return bool(occ[iz, ix]) if 0 <= ix < occ.shape[1] and 0 <= iz < occ.shape[0] else False

cw = json.load(open(os.path.join(CW_DIR, "mz_crosswalks_manifest.json")))
furn = [(it["x"], it["z"], it["type"]) for it in cw["items"] if it["type"] in ("bollard","tactile_full","tactile_ribbed","tactile_blister")]
sfp = os.path.join(MICROZONES_DIR, "mz_street_furniture", "street_furniture_plan.json")
if os.path.exists(sfp):
    for it in json.load(open(sfp))["items"]:
        furn.append((it["x"], it["z"], "sf"))

sites = [
    ("J01_ulmen_nordhoff", 1186.7, -584.1),
    ("J02_fea_langenberg", 830.5, -358.8),
    ("J03_birken_altritter", 1090.6, -637.1),
    ("J04_kirch_wiesental", 1038.4, -261.1),
    ("J05_kirch_stadtmitte", 984.9, -12.6),
    ("J06_kirch_mozart", 1079.0, 213.1),
    ("J07_fea_5arm", 525.7, -310.5),
    ("J08_sds_west", -333.6, -361.3),
    ("J09_tha_rd_curve", 603.4, 215.1),
    ("J10_tha_kkw", 655.7, 193.1),
    ("J11_fea_kirch_arc", 393.3, -303.1),
    ("J12_fea_stadthalle", 708.1, -346.0),
    ("J13_alt_aquapark", 614.4, -711.0),
    ("J14_alt_rathaus", 886.7, -648.0),
    ("J15_rd_kkw", 569.0, 135.3),
]
for name, cx, cz in sites:
    print(f"\n===== {name} ({cx},{cz}) =====")
    R = 14.0; step = 2.0
    for dz in range(-int(R), int(R)+1, int(step)):
        row = []
        for dx in range(-int(R), int(R)+1, int(step)):
            x = cx + dx; z = cz + dz
            if 720 <= x <= 880 and 130 <= z <= 240:
                ch = 'T'
            elif 545 <= x <= 705 and -75 <= z <= 75:
                ch = 'Z'
            elif not mask.contains(x, z):
                ch = '-'
            elif any(math.hypot(x-fx0, z-fz0) < 1.0 for fx0,fz0,_ in furn):
                ch = 'F'
            elif idx.has_asphalt(x, z):
                ch = '#'
            elif bldg_hit(x, z):
                ch = 'B'
            else:
                mats = idx.mats_at(x, z)
                if 8 in mats or 9 in mats: ch = ':'
                elif 2 in mats or 7 in mats or 3 in mats: ch = '.'
                else: ch = ' '
            row.append(ch)
        print('  ' + ''.join(row))
