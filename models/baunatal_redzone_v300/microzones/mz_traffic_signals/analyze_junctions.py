#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Detailed junction geometry analyzer for traffic signal placement."""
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
furn = [(it["x"], it["z"], it["type"]) for it in cw["items"] if it["type"] in ("bollard","tactile_full","tactile_ribbed","tactile_blister","gully")]
sfp = os.path.join(MICROZONES_DIR, "mz_street_furniture", "street_furniture_plan.json")
if os.path.exists(sfp):
    for it in json.load(open(sfp))["items"]:
        furn.append((it["x"], it["z"], "sf_" + it.get("type","")))
# Also FSB header signs and lamps
import baunatal_core_fsb_utils as fsu
for ix_, iz_ in fx.REDZONE_TILES:
    p = os.path.join(fsu.FSB_CACHE, f"{ix_}_{iz_}.fsb")
    hdr, _ = fsu._read_fsb(p)
    tcx, tcz = float(hdr["cx"]), float(hdr["cz"])
    for o in hdr.get("objects", []):
        if o.get("k") == "lamp":
            furn.append((tcx + float(o["x"]), tcz + float(o["z"]), "fsb_lamp"))
for s in idx.header_signs:
    furn.append((s["wx"], s["wz"], "fsb_sign"))
# Existing sibling signal poles (approx from source)
sibling_poles = [
    # uf3 SDS/FEA
    (-350.0, -355.0), (-357.2, -348.2), (-346.2, -371.5), (-364.2, -365.5), (-365.2, -344.2),
    # uf2 FEA central
    (520.5, -320.0), (553.0, -311.0), (550.5, -318.0), (550.5, -305.0), (554.5, -309.0), (520.5, -305.0),
    # z4 Altenbauna
    (1188.5, -596.5), (1176.5, -576.5), (1203.5, -568.5), (1224.5, -593.5),
]
# Wayfinding towers/boards (ground poles) from plan
wf_poles = []
wfp = os.path.join(MICROZONES_DIR, "mz_wayfinding", "wayfinding_plan.json")
if os.path.exists(wfp):
    wf = json.load(open(wfp))
    for s in wf.get("streets", []): wf_poles.append((s["x"], s["z"], "wf"))
    for t in wf.get("towers", []): wf_poles.append((t["x"], t["z"], "wf_tower"))
    for p in wf.get("parkleit", []): wf_poles.append((p["x"], p["z"], "wf_park"))

JUNCS = [
    ("J01_ulmen_nordhoff_altritter", 1186.7, -584.1),
    ("J02_fea_langenberg_europaplatz", 830.5, -358.8),
    ("J03_birkenallee_altritter", 1090.6, -637.1),
    ("J04_kirchbaunaer_wiesental", 1038.4, -261.1),
    ("J05_kirchbaunaer_stadtmitte", 990.7, -27.8),
    ("J06_kirchbaunaer_mozart", 1079.0, 213.1),
    ("J07_fea_central_5arm", 525.7, -310.5),
    ("J08_fea_sds_west", -333.6, -361.3),
    ("J09_tha_rd_curve", 603.4, 215.1),
    ("J10_tha_kkw", 655.7, 193.1),
    ("J11_fea_kirch_arc", 393.3, -303.1),
    ("J12_fea_stadthalle", 708.1, -346.0),
    ("J12b_fea_nordhoff_cross", 742.0, -343.5),
    ("J13_alt_aquapark", 614.4, -711.0),
    ("J14_alt_rathaus", 886.7, -648.0),
    ("J15_rd_kkw_lindenhof", 569.0, 135.3),
    ("J16_kirchbaunaer_markt", 993.0, -150.7),
]

def clear_spot(x, z, pad_asph=0.68, furn_rad=1.2):
    if not mask.contains(x, z):
        return False, "mask"
    if 720 - 2.0 <= x <= 880 + 2.0 and 130 - 2.0 <= z <= 240 + 2.0:
        return False, "tha57"
    if 545 - 1.0 <= x <= 705 + 1.0 and -75 - 1.0 <= z <= 75 + 1.0:
        return False, "zob"
    mats = idx.mats_at(x, z)
    if 0 in mats:
        return False, "asph"
    if not mats:
        return False, "nomats"
    if idx.has_asphalt_pad(x, z, pad=pad_asph):
        return False, "pad"
    for ox, oz in ((0,0),(0.22,0),(-0.22,0),(0,0.22),(0,-0.22)):
        if bldg_hit(x+ox, z+oz):
            return False, "bldg"
    dmin_f = 999.0
    for fx0, fz0, _ in furn:
        d = math.hypot(x-fx0, z-fz0)
        if d < dmin_f: dmin_f = d
        if d < furn_rad:
            return False, "furn"
    for sx, sz in sibling_poles:
        if math.hypot(x-sx, z-sz) < 1.6:
            return False, "sibling"
    for sx, sz, _ in wf_poles:
        if math.hypot(x-sx, z-sz) < 1.2:
            return False, "wf"
    return True, (sorted(mats), round(dmin_f, 1))

for name, cx, cz in JUNCS:
    spots = []
    for r in np.arange(5.0, 18.0, 0.8):
        n = max(24, int(2 * math.pi * r / 0.75))
        for k in range(n):
            ang = 2 * math.pi * k / n
            x = cx + r * math.cos(ang); z = cz + r * math.sin(ang)
            ok, info = clear_spot(x, z)
            if ok:
                # check if a 3.5m boom from here points over asphalt
                spots.append((round(r,1), round(x,2), round(z,2), round(math.degrees(ang),1), info[0], info[1]))
    # group spots by angular sector (every 30 deg) keep min r
    best = {}
    for sp in spots:
        sec = int(round(sp[3] / 30.0)) % 12
        if sec not in best or sp[0] < best[sec][0]:
            best[sec] = sp
    print(f"\n=== {name} ({cx},{cz}) feasible={len(spots)} sectors={len(best)} ===")
    for sec in sorted(best):
        sp = best[sec]
        print(f"   ang={sp[3]:6.1f} r={sp[0]:4.1f} ({sp[1]:8.2f},{sp[2]:8.2f}) mats={sp[4]} df={sp[5]}m")
