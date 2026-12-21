#!/usr/bin/env python3
"""Cycle 7 asset planner for KS-014:
- Additional recessed non-hero ground-floor shop bays concentrated in C_north (headroom) and F_east
  -> build/c7_nonhero_shops.json
"""
import json, math, os, sys
from collections import defaultdict

TOOLS_DIR = "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/tools"
for _p in (TOOLS_DIR,
           "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_redzone_v300",
           "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_v300"):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import kassel_builder_kit as kbk
from mapkit import MapScene

SECTOR = "KS-014"
SDIR = "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/sectors/KS-014"
BUILD_DIR = os.path.join(SDIR, "build")
gt = kbk.load_sector_gt(SECTOR)
sc = MapScene(name="tmp_c7", tiles=[[408, 385], [408, 386], [409, 385], [409, 386]],
              anchor_xz=(4385.0, -7055.0), radius=290.0)
c2 = json.load(open(os.path.join(BUILD_DIR, "c2_assets.json")))
c4_wings = json.load(open(os.path.join(BUILD_DIR, "c4_wings.json")))
c5_wings = json.load(open(os.path.join(BUILD_DIR, "c5_wings.json")))
c6_wings = json.load(open(os.path.join(BUILD_DIR, "c6_wings.json")))
c5_dedup = json.load(open(os.path.join(BUILD_DIR, "c5_dedup.json")))
skip_dups = set(c5_dedup.get("skip_dups", {}).keys())
shop_ids = set(c2["shops"].keys())
exist_bays = set(json.load(open(os.path.join(BUILD_DIR, "c5_nonhero_shops.json"))).keys())
exist_bays |= set(json.load(open(os.path.join(BUILD_DIR, "c6_nonhero_shops.json"))).keys())
ARCH_EXCL = {"way/42302824", "way/50301693", "way/38047669", "way/37827088", "way/304365269", "way/36257888"}

def block_of(x, z):
    if x >= 4710.0:
        return "C_north" if z >= -7100.0 else "F_east"
    if z >= -7155.0:
        if x < 4490.0:
            return "A_bebel"
        if z >= -7135.0:
            return "B_frieden"
        return "E_elfE"
    return "D_elfW" if x < 4550.0 else "E_elfE"

bays = {}
for b in gt["buildings"]:
    bid = b["id"]
    if bid in skip_dups or bid in c4_wings or bid in c5_wings or bid in c6_wings:
        continue
    if bid in exist_bays or bid in ARCH_EXCL or bid in shop_ids:
        continue
    if b.get("building_type") == "church" or "friedenskirche" in (b.get("name") or "").lower():
        continue
    if b.get("shop_name"):
        continue
    if (b.get("building_type") or "").lower() not in ("apartments", "yes"):
        continue
    area = float(b.get("area_m2") or 0.0)
    h = float(b.get("height_m") or 0.0)
    if area < 88.0 or h < 8.5:
        continue
    blk = block_of(b["cx"], b["cz"])
    if blk not in ("C_north", "F_east"):
        continue
    try:
        c_raw, _m = kbk.oriented_rect_from_poly(b["polygon_world"])
    except Exception:
        continue
    cx = sum(p[0] for p in c_raw) / 4.0; cz = sum(p[1] for p in c_raw) / 4.0
    bestL = 0.0; best_mid = None; best_n = None
    for ei in range(4):
        a = c_raw[ei]; bb = c_raw[(ei + 1) % 4]
        dx, dz = bb[0] - a[0], bb[1] - a[1]
        L = math.hypot(dx, dz)
        if L < 8.5:
            continue
        ux, uz = dx / L, dz / L; nx, nz = -uz, ux
        mx, mz = (a[0] + bb[0]) / 2.0, (a[1] + bb[1]) / 2.0
        if (mx - cx) * nx + (mz - cz) * nz < 0:
            nx, nz = -nx, -nz
        ok = True
        for frac in (0.15, 0.35, 0.5, 0.65, 0.85):
            for dd in (0.3, 1.25):
                if sc.is_asphalt(a[0] + ux * L * frac + nx * dd, a[1] + uz * L * frac + nz * dd):
                    ok = False; break
            if not ok:
                break
        if ok and L > bestL:
            bestL = L; best_mid = [round(mx, 1), round(mz, 1)]; best_n = [round(nx, 2), round(nz, 2)]
    if bestL >= 9.0:
        vis = area * (1.45 if blk == "C_north" else 1.0)
        bays[bid] = {"blk": blk, "area": round(area, 1), "L": round(bestL, 1),
                     "mid": best_mid, "n": best_n, "vis": round(vis, 1)}

# cap per block
sel = []
cap = {"C_north": 14, "F_east": 6}
used = defaultdict(int)
for bid, v in sorted(bays.items(), key=lambda kv: -kv[1]["vis"]):
    if used[v["blk"]] < cap[v["blk"]]:
        sel.append((bid, v)); used[v["blk"]] += 1
out = dict(sel)
with open(os.path.join(BUILD_DIR, "c7_nonhero_shops.json"), "w", encoding="utf-8") as f:
    json.dump(out, f, indent=1)
print(f"Wrote {len(out)} c7_nonhero_shops entries (C_north={used['C_north']}, F_east={used['F_east']})")
for bid, v in sel:
    print(" ", v["blk"], bid, v["area"], "L", v["L"], "mid", v["mid"], "n", v["n"])
