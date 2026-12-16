#!/usr/bin/env python3
"""Super-fast slot scanner using clearance_rasters.npz (0.5m bitfield)."""
import json, math, os, sys
import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
npz = np.load(os.path.join(BASE_DIR, "clearance_rasters.npz"))
packed = npz["packed"]  # shape (2330, 3440)
X0, Z0, RES = float(npz["x0"]), float(npz["z0"]), float(npz["res"])
NZ, NX = packed.shape

# bits: 0=in_rz, 1=asph, 2=asph_pad05, 3=glb_blk, 4=bldg_blk, 5=furn_blk, 6=non_asph
in_rz = (packed & 1) > 0
asph = (packed & 2) > 0
asph_pad = (packed & 4) > 0
glb_blk = (packed & 8) > 0
bldg_blk = (packed & 16) > 0
furn_blk = (packed & 32) > 0
non_asph = (packed & 64) > 0

# Exclusions in raster coords
xs_c = X0 + (np.arange(NX) + 0.5) * RES
zs_c = Z0 + (np.arange(NZ) + 0.5) * RES
XG, ZG = np.meshgrid(xs_c, zs_c)
zob_box = (XG >= 545.0) & (XG <= 705.0) & (ZG >= -75.0) & (ZG <= 75.0)
tha_box = (XG >= 720.0) & (XG <= 880.0) & (ZG >= 130.0) & (ZG <= 240.0)

# Clean cell = in_rz & ~zob & ~tha & ~asph_pad & ~glb_blk & ~bldg_blk & ~furn_blk & non_asph
clean = in_rz & (~zob_box) & (~tha_box) & (~asph_pad) & (~glb_blk) & (~bldg_blk) & (~furn_blk) & non_asph
print(f"Clean 0.5m cells total: {int(clean.sum())}")

# Stamp test: check if a rectangle (center cx,cz, L along u, W along v, yaw_deg) is 100% inside clean
def check_rect(cx, cz, L, W, yaw_deg):
    rad = math.radians(yaw_deg)
    ux, uz = math.cos(rad), math.sin(rad)
    vx, vz = -uz, ux
    # sample at 0.35m spacing along boundary + interior grid (center + 2 lines)
    nu = max(2, int(math.ceil(L/0.35)))
    nv = max(2, int(math.ceil(W/0.35)))
    for iu in range(nu+1):
        su = -0.5 + iu/nu
        for iv in range(nv+1):
            sv = -0.5 + iv/nv
            qx = cx + ux*su*L + vx*sv*W
            qz = cz + uz*su*L + vz*sv*W
            ix = int(math.floor((qx - X0)/RES))
            iz = int(math.floor((qz - Z0)/RES))
            if not (0 <= ix < NX and 0 <= iz < NZ):
                return False
            if not clean[iz, ix]:
                return False
    return True

def scan(name, x0, x1, z0, z1, L, W, yaws=(0, 90), step=1.0, max_out=20, min_sep=None):
    if min_sep is None: min_sep = max(L, W) * 1.4
    found = []
    for yaw in yaws:
        for z in np.arange(z0, z1+0.001, step):
            for x in np.arange(x0, x1+0.001, step):
                if check_rect(float(x), float(z), L, W, yaw):
                    found.append((round(float(x), 2), round(float(z), 2), yaw))
    picked = []
    for item in found:
        x, z, yaw = item
        if all(math.hypot(x-px, z-pz) >= min_sep for px,pz,_ in picked):
            picked.append(item)
            if len(picked) >= max_out: break
    print(f"\n=== {name} ({L}x{W}m) raw={len(found)} picked={len(picked)} ===")
    for x, z, yaw in picked:
        print(f"  ({x:7.2f}, {z:7.2f}) yaw={yaw}")
    return picked

# 1. Cart shelters 2.5x1.35m (Einkaufswagenbox)
scan("Cart @ E-Center/Marktplatz sett plaza (848-885, -228..-100)", 848, 885, -228, -100, 2.5, 1.35, step=0.5)
scan("Cart @ E-Center south apron (760-975, -52..-29)", 760, 975, -52, -29, 2.5, 1.35, step=0.5)
scan("Cart @ Kirchbaunaer apron (965-1035, -295..-255)", 965, 1035, -295, -255, 2.5, 1.35, step=0.5)
scan("Cart @ Marktplatz outer 605-632 (-205..-160)", 600, 650, -205, -160, 2.5, 1.35, step=0.5)

# 2. Pylons 1.0x0.45m
scan("Pylon @ Europaplatz/Rathaus (915-1000, -350..-255)", 915, 1000, -350, -255, 1.0, 0.45, step=0.5, max_out=16)
scan("Pylon @ Europaplatz/Cineplex apron (925-1020, -415..-345)", 925, 1020, -415, -345, 1.0, 0.45, step=0.5, max_out=14)
scan("Pylon @ AquaPark strip (600-645, -705..-605)", 600, 645, -705, -605, 1.0, 0.45, step=0.5, max_out=14)
scan("Pylon @ Marktplatz outer 605-632 (-205..-160)", 600, 650, -205, -160, 1.0, 0.45, step=0.5, max_out=10)
scan("Pylon @ Marktplatz outer 706-730 z32-72", 705, 735, 30, 75, 1.0, 0.45, step=0.5, max_out=10)
scan("Pylon @ Marktplatz outer 648-666 z77-113", 645, 670, 75, 115, 1.0, 0.45, step=0.5, max_out=10)
scan("Pylon @ Kirchbaunaer 971-1028 z-290..-258", 970, 1030, -292, -255, 1.0, 0.45, step=0.5, max_out=14)

# 3. Flagpole base 0.55x0.55m (need row spacing ~1.6m)
scan("Flagpole @ Europaplatz/Rathaus (918-940, -350..-288)", 918, 940, -350, -288, 0.55, 0.55, yaws=(0,), step=0.5, max_out=20)
scan("Flagpole @ E-Center sett plaza (848-885, -228..-100)", 848, 885, -228, -100, 0.55, 0.55, yaws=(0,), step=0.5, max_out=20)

# 4. Cafe parasol 0.85x0.85m
scan("Parasol @ E-Center sett plaza (848-885, -228..-100)", 848, 885, -228, -100, 0.85, 0.85, yaws=(0,), step=0.5, max_out=16)
scan("Parasol @ Marktplatz outer 605-632 (-205..-160)", 600, 650, -205, -160, 0.85, 0.85, yaws=(0,), step=0.5, max_out=16)

# 5. Planters 1.4x0.55m
scan("Planter @ E-Center sett plaza (848-885, -228..-100)", 848, 885, -228, -100, 1.4, 0.55, yaws=(0, 90), step=0.5, max_out=16)
scan("Planter @ Marktplatz outer 605-632 (-205..-160)", 600, 650, -205, -160, 1.4, 0.55, yaws=(0, 90), step=0.5, max_out=16)

# 6. Light column 0.45x0.45m
scan("Light column @ Europaplatz/Rathaus", 918, 1000, -350, -255, 0.45, 0.45, yaws=(0,), step=0.5, max_out=16)
scan("Light column @ E-Center sett plaza", 848, 885, -228, -100, 0.45, 0.45, yaws=(0,), step=0.5, max_out=16)

# 7. EV charger 1.1x0.5m
scan("EV charger @ E-Center south / Kirchbaunaer", 760, 1035, -338, -28, 1.1, 0.5, yaws=(0, 90), step=0.5, max_out=20)
scan("EV charger @ AquaPark strip", 600, 645, -705, -605, 1.1, 0.5, yaws=(0, 90), step=0.5, max_out=14)
