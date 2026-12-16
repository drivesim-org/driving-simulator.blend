#!/usr/bin/env python3
"""Quick spatial explorer for Baunatal commercial plazas & forecourts."""
import json, math, os, struct, sys
import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = os.path.dirname(os.path.dirname(BASE_DIR))
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
for _p in (os.path.join(os.path.dirname(BASE_DIR), "mz_street_furniture"), REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import redzone_common as rc
import fsb_exact as fx

idx = fx.ExactFSBIndex()
mask = rc.RedZoneMask()

lm = json.load(open(rc.LANDMARKS_JSON, "r", encoding="utf-8"))
obstacles = []  # (bid, x, z)
for b in lm["buildings"]:
    bid = b.get("id", "")
    if bid == "bz_redzone_shopfronts_plazas":
        continue
    if not any(bid.startswith(p) for p in ("bz_","zob_","uf","baunatal_","theodor_heuss_allee_")):
        continue
    rel = b.get("glb") or f"landmarks/{bid}.glb"
    p = os.path.join(rc.LANDMARKS_DIR, os.path.basename(rel))
    if not os.path.exists(p):
        continue
    try:
        raw = open(p, "rb").read()
        jlen = struct.unpack_from("<I", raw, 12)[0]
        g = json.loads(raw[20:20+jlen].decode("utf-8", "replace"))
        bin_off = 20 + jlen + 8
        ax, az = float(b.get("x", 0.0)), float(b.get("z", 0.0))
        pts = []
        for m in g.get("meshes", []):
            for pr in m.get("primitives", []):
                acc = g["accessors"][pr["attributes"]["POSITION"]]
                bv = g["bufferViews"][acc["bufferView"]]
                off = bin_off + bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
                cnt = acc["count"]
                arr = np.frombuffer(raw, dtype=np.float32, count=cnt*3, offset=off).reshape(-1, 3)
                pts.append(arr[:, [0,2]] + np.array([ax, az]))
        if pts:
            P = np.vstack(pts)
            obstacles.append((bid, P))
    except Exception:
        pass
print("Loaded obstacle GLBs:", len(obstacles))

# FSB objects/signs/lamps
fsb_objs = []
for ix, iz in fx.REDZONE_TILES:
    p = os.path.join(rc.FSB_CACHE, f"{ix}_{iz}.fsb")
    import baunatal_core_fsb_utils as fsu
    hdr, _ = fsu._read_fsb(p)
    tcx, tcz = float(hdr["cx"]), float(hdr["cz"])
    for o in hdr.get("objects", []):
        fsb_objs.append((o.get("k",""), tcx + float(o["x"]), tcz + float(o["z"])))
    for s in hdr.get("signs", []):
        sx, sz = float(s["x"]), float(s["z"])
        wx = tcx + sx if abs(sx) <= 250.0 else sx
        wz = tcz + sz if abs(sz) <= 250.0 else sz
        fsb_objs.append(("sign", wx, wz))
print("FSB objs/signs:", len(fsb_objs))

def summarize(name, x0, x1, z0, z1, step=2.0):
    asph = mask_ok = grass = bldg = 0
    mats = {}
    for x in np.arange(x0, x1+0.01, step):
        for z in np.arange(z0, z1+0.01, step):
            if not mask.contains(x, z):
                continue
            mask_ok += 1
            ms = idx.mats_at(x, z)
            for m in ms:
                mats[m] = mats.get(m, 0) + 1
            if 0 in ms: asph += 1
    print(f"[{name}] box=({x0},{x1},{z0},{z1}) inMask={mask_ok} asphalt={asph} mats={dict(sorted(mats.items()))}")

# 1. Herkules E-Center / Marktplatz civic
summarize("E-Center/MarktplatzCivic", 766, 972, -224, -36)
# 2. Europaplatz / Cineplex / Rathaus
summarize("Europaplatz/Cineplex", 780, 1010, -455, -275)
# 3. Marktplatz outer perimeter
summarize("Marktplatz outer", 650, 1020, -260, 80)
# 4. AquaPark forecourt
summarize("AquaPark", 450, 590, -740, -610)
# 5. Kirchbaunaer strip
summarize("Kirchbaunaer", 840, 1120, -360, -130)
