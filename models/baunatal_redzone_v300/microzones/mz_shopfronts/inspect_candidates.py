#!/usr/bin/env python3
"""Inspect exact clean pockets + nearby GLB buildings for 5 target plaza zones."""
import json, math, os, sys
import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
npz = np.load(os.path.join(BASE_DIR, "clearance_rasters.npz"))
packed = npz["packed"]
X0, Z0, RES = float(npz["x0"]), float(npz["z0"]), float(npz["res"])
NZ, NX = packed.shape
in_rz = (packed & 1) > 0
asph = (packed & 2) > 0
asph_pad = (packed & 4) > 0
glb_blk = (packed & 8) > 0
bldg_blk = (packed & 16) > 0
furn_blk = (packed & 32) > 0
non_asph = (packed & 64) > 0
xs_c = X0 + (np.arange(NX) + 0.5) * RES
zs_c = Z0 + (np.arange(NZ) + 0.5) * RES
XG, ZG = np.meshgrid(xs_c, zs_c)
zob_box = (XG >= 545.0) & (XG <= 705.0) & (ZG >= -75.0) & (ZG <= 75.0)
tha_box = (XG >= 720.0) & (XG <= 880.0) & (ZG >= 130.0) & (ZG <= 240.0)
clean = in_rz & (~zob_box) & (~tha_box) & (~asph_pad) & (~glb_blk) & (~bldg_blk) & (~furn_blk) & non_asph

def show_pocket(name, x0, x1, z0, z1, step=1.0):
    print(f"\n=== {name} [{x0}..{x1}, {z0}..{z1}] ===")
    print("   x:", " ".join(f"{int(x):3d}"[-3:] for x in np.arange(x0, x1+0.1, step)))
    for z in np.arange(z0, z1+0.1, step):
        row = []
        for x in np.arange(x0, x1+0.1, step):
            ix = int((x-X0)/RES); iz = int((z-Z0)/RES)
            if 0<=ix<NX and 0<=iz<NZ:
                row.append("." if clean[iz,ix] else "#")
            else:
                row.append("?")
        print(f"z={z:6.0f}: " + "  ".join(row))

# 1. Herkules E-Center / Marktplatz sett plaza 850..884, -230..-140
show_pocket("E-Center/Marktplatz sett plaza", 852, 884, -226, -145, 2.0)
# 2. E-Center south apron 870..970, -52..-34
show_pocket("E-Center south apron", 885, 965, -52, -36, 2.0)
# 3. Marktplatz outer 600..650, -206..-170
show_pocket("Marktplatz outer west", 602, 648, -206, -170, 2.0)
# 4. Europaplatz/Rathaus 915..940, -355..-330 and 970..1005, -355..-335
show_pocket("Europaplatz/Rathaus west pocket", 914, 940, -356, -334, 2.0)
show_pocket("Europaplatz/Rathaus east pocket", 974, 1002, -356, -336, 2.0)
# 5. AquaPark strip 608..644, -708..-684
show_pocket("AquaPark strip", 608, 644, -708, -684, 2.0)
# 6. Kirchbaunaer 968..1028, -294..-262
show_pocket("Kirchbaunaer apron", 968, 1028, -294, -262, 3.0)

# Also list nearby buildings around each pocket for QA context
lm = json.load(open("/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks.json"))
print("\n=== Nearby legacy landmarks for QA context ===")
targets = [
    ("E-Center/Marktplatz", 866, -170),
    ("E-Center South", 915, -44),
    ("Marktplatz outer", 625, -185),
    ("Europaplatz/Rathaus", 960, -345),
    ("AquaPark", 626, -696),
    ("Kirchbaunaer", 995, -278),
]
for nm, cx, cz in targets:
    print(f"-- {nm} ({cx},{cz}) --")
    for b in lm["buildings"]:
        bid = b["id"]
        if "_tree_" in bid or "tree_" in bid.lower(): continue
        if not bid.startswith(("bz_","zob_","uf","baunatal_","theodor_heuss_allee_")): continue
        ex, ez = float(b.get("x",0)), float(b.get("z",0))
        if abs(ex-cx) < 120 and abs(ez-cz) < 120:
            print(f"   {bid:42s} anchor=({ex:7.1f},{ez:7.1f}) glb={b.get('glb')}")
