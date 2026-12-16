#!/usr/bin/env python3
"""Find exact clear rectangular footprints (with 0.55m asphalt margin and 0.6m GLB/bldg margin)
inside the 5 target commercial/civic plaza zones."""
import json, math, os, sys
import numpy as np
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = os.path.dirname(os.path.dirname(BASE_DIR))
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
MZ_WF = os.path.join(os.path.dirname(BASE_DIR), "mz_wayfinding")
for _p in (os.path.join(os.path.dirname(BASE_DIR), "mz_street_furniture"), MZ_WF, REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import redzone_common as rc
import fsb_exact as fx
import baunatal_core_fsb_utils as fsu

idx = fx.ExactFSBIndex()
mask = rc.RedZoneMask()

# Load exact GLB vertices (world XZ) from all existing RedZone buildings for clearance check
glb_xy = []
lm = json.load(open(rc.LANDMARKS_JSON, "r", encoding="utf-8"))
for b in lm["buildings"]:
    bid = b.get("id", "")
    if bid == "bz_redzone_shopfronts_plazas": continue
    if "_tree_" in bid or "tree_" in bid.lower(): continue
    if not bid.startswith(("bz_","zob_","uf","baunatal_","theodor_heuss_allee_")): continue
    rel = b.get("glb") or f"landmarks/{bid}.glb"
    p = os.path.join(rc.LANDMARKS_DIR, os.path.basename(rel))
    if not os.path.exists(p): continue
    try:
        raw = open(p, "rb").read()
        jlen = struct.unpack_from("<I", raw, 12)[0]
        g = json.loads(raw[20:20+jlen].decode("utf-8", "replace"))
        bin_off = 20 + jlen + 8
        ex, ez = float(b.get("x", 0.0)), float(b.get("z", 0.0))
        sc = float(b.get("scale", 1.0))
        yaw = math.radians(float(b.get("yawDeg", 0.0)))
        ca, sa = math.cos(yaw), math.sin(yaw)
        for m in g.get("meshes", []):
            for pr in m.get("primitives", []):
                acc = g["accessors"][pr["attributes"]["POSITION"]]
                bv = g["bufferViews"][acc["bufferView"]]
                off = bin_off + bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
                cnt = acc["count"]
                arr = np.frombuffer(raw, dtype=np.float32, count=cnt*3, offset=off).reshape(-1, 3)
                sel = (arr[:, 1] > -0.5) & (arr[:, 1] < 25.0)
                if not np.any(sel): continue
                lx = arr[sel, 0] * sc; lz = arr[sel, 2] * sc
                wx = ex + lx * ca + lz * sa
                wz = ez - lx * sa + lz * ca
                glb_xy.append(np.column_stack([wx, wz]))
    except Exception:
        pass
glb_xy = np.vstack(glb_xy)
print("GLB footprint pts:", len(glb_xy), flush=True)

# FSB bldg occupancy
occ = np.load(os.path.join(MZ_WF, "fsb_bldg_occ.npz"))["occ"]
ometa = json.load(open(os.path.join(MZ_WF, "fsb_bldg_occ.json")))
OX0, OZ0, ORES = float(ometa["x0"]), float(ometa["z0"]), float(ometa["res"])
onz, onx = occ.shape

# FSB furniture points (lamps, signs) + crosswalk + wayfinding items
furn_pts = []
for ix, iz in fx.REDZONE_TILES:
    p = os.path.join(rc.FSB_CACHE, f"{ix}_{iz}.fsb")
    hdr, _ = fsu._read_fsb(p)
    tcx, tcz = float(hdr["cx"]), float(hdr["cz"])
    for o in hdr.get("objects", []):
        furn_pts.append((tcx + float(o["x"]), tcz + float(o["z"])))
    for s in hdr.get("signs", []):
        sx, sz = float(s["x"]), float(s["z"])
        furn_pts.append((tcx + sx if abs(sx)<=250 else sx, tcz + sz if abs(sz)<=250 else sz))
for fn in ["mz_crosswalks/mz_crosswalks_manifest.json", "mz_wayfinding/wayfinding_manifest.json"]:
    p = os.path.join(os.path.dirname(BASE_DIR), fn)
    if os.path.exists(p):
        d = json.load(open(p))
        for it in d.get("items", []):
            furn_pts.append((float(it.get("x",0)), float(it.get("z",0))))
furn_arr = np.array(furn_pts, dtype=np.float64) if furn_pts else np.zeros((0,2))
print("Furniture pts:", len(furn_arr), flush=True)

# Check exact footprint given center (cx,cz), length L (along u_dir), width W (along v_dir), yaw_deg
# yaw_deg measured as angle of length axis from +X toward +Z (world south)
def check_footprint(cx, cz, L, W, yaw_deg, asph_pad=0.55, glb_clear=0.60, bldg_clear=0.60, furn_clear=1.0):
    rad = math.radians(yaw_deg)
    ux, uz = math.cos(rad), math.sin(rad)
    vx, vz = -uz, ux
    # sample perimeter + interior grid
    pts = []
    for su in np.linspace(-0.5, 0.5, max(3, int(L/0.4)+1)):
        for sv in np.linspace(-0.5, 0.5, max(3, int(W/0.4)+1)):
            if su in (-0.5, 0.5) or sv in (-0.5, 0.5) or abs(su)<0.3:
                pts.append((cx + ux*su*L + vx*sv*W, cz + uz*su*L + vz*sv*W))
    # mask + excl
    for qx, qz in pts:
        if not mask.contains(qx, qz): return False, "mask"
        if 545.0 <= qx <= 705.0 and -75.0 <= qz <= 75.0: return False, "zob"
        if 720.0 <= qx <= 880.0 and 130.0 <= qz <= 240.0: return False, "tha57"
    # asphalt pad (exact)
    for qx, qz in pts:
        if idx.has_asphalt_pad(qx, qz, pad=asph_pad): return False, "asph"
    # FSB bldg occupancy
    for qx, qz in pts:
        ix = int(math.floor((qx - OX0)/ORES)); iz = int(math.floor((qz - OZ0)/ORES))
        if 0 <= ix < onx and 0 <= iz < onz and occ[iz, ix]:
            return False, "bldg"
    # GLB footprint clearance
    # bbox pre-filter
    r_max = 0.5*math.hypot(L, W) + glb_clear + 0.5
    sel = (np.abs(glb_xy[:,0] - cx) <= r_max) & (np.abs(glb_xy[:,1] - cz) <= r_max)
    if np.any(sel):
        sub = glb_xy[sel]
        du = np.abs((sub[:,0]-cx)*ux + (sub[:,1]-cz)*uz) - 0.5*L
        dv = np.abs((sub[:,0]-cx)*vx + (sub[:,1]-cz)*vz) - 0.5*W
        # distance to AABB in local frame
        dx_c = np.maximum(du, 0.0); dy_c = np.maximum(dv, 0.0)
        dist = np.where((du<=0)&(dv<=0), 0.0, np.hypot(dx_c, dy_c))
        # also if only one overlaps
        dist = np.where((du<=0)&(dv>0), dv, dist)
        dist = np.where((dv<=0)&(du>0), du, dist)
        if float(dist.min()) < glb_clear:
            return False, f"glb({dist.min():.2f})"
    # furniture clearance
    if len(furn_arr):
        sel = (np.abs(furn_arr[:,0] - cx) <= r_max) & (np.abs(furn_arr[:,1] - cz) <= r_max)
        if np.any(sel):
            sub = furn_arr[sel]
            d = np.hypot(sub[:,0]-cx, sub[:,1]-cz) - 0.5*max(L, W)
            if float(d.min()) < furn_clear:
                return False, f"furn({d.min():.2f})"
    return True, "ok"

def find_rects(name, x0, x1, z0, z1, L, W, yaws=(0, 90), step=1.0, max_n=20, glb_clear=0.6):
    found = []
    for yaw in yaws:
        for z in np.arange(z0, z1+0.01, step):
            for x in np.arange(x0, x1+0.01, step):
                ok, reason = check_footprint(x, z, L, W, yaw, asph_pad=0.55, glb_clear=glb_clear)
                if ok:
                    # must have FSB ground
                    hits = idx.hits_at(x, z)
                    if not hits: continue
                    mats = sorted({m for m,_,_ in hits if m != 0})
                    if not mats: continue
                    found.append((round(float(x),2), round(float(z),2), yaw, mats))
    # greedy dedup
    picked = []
    for x, z, yaw, mats in found:
        if all(math.hypot(x-px, z-pz) > max(L,W)*0.9 for px,pz,_,_ in picked):
            picked.append((x, z, yaw, mats))
            if len(picked) >= max_n: break
    print(f"\n=== {name} size {L}x{W}m -> {len(found)} raw, top {len(picked)} ===")
    for x, z, yaw, mats in picked[:12]:
        print(f"  ({x:7.2f}, {z:7.2f}) yaw={yaw} mats={mats} y={idx.hgt_at(x,z):.2f}")

# 1. Buying cart shelters (Einkaufswagenbox) 2.6m x 1.3m
find_rects("E-Center / Marktplatz sett plaza (cart shelter 2.6x1.3)", 848, 885, -225, -102, 2.6, 1.3)
find_rects("E-Center south apron (cart shelter 2.6x1.3)", 760, 975, -52, -29, 2.6, 1.3)
find_rects("Kirchbaunaer apron (cart shelter 2.6x1.3)", 965, 1035, -295, -255, 2.6, 1.3)
find_rects("Kirchbaunaer south paving (cart shelter 2.6x1.3)", 970, 1000, -335, -312, 2.6, 1.3)

# 2. Pylons/Totems 0.9m x 0.4m
find_rects("Europaplatz/Rathaus plaza (pylon 0.9x0.4)", 915, 1000, -350, -255, 0.9, 0.4, yaws=(0, 90, 45, 135), max_n=16)
find_rects("Europaplatz/Cineplex apron (pylon 0.9x0.4)", 920, 1020, -420, -345, 0.9, 0.4, yaws=(0, 90), max_n=12)
find_rects("AquaPark strips (pylon 0.9x0.4)", 600, 645, -710, -600, 0.9, 0.4, yaws=(0, 90), max_n=12)
find_rects("Marktplatz outer 605-632 (pylon 0.9x0.4)", 600, 650, -205, -160, 0.9, 0.4, max_n=8)
find_rects("Marktplatz outer 706-730 (pylon 0.9x0.4)", 705, 735, 30, 75, 0.9, 0.4, max_n=8)

# 3. Flagpole base 0.6x0.6 (single pole), need line of 4
find_rects("Europaplatz/Rathaus flagpole 0.6x0.6", 915, 995, -350, -250, 0.6, 0.6, yaws=(0,), max_n=20)
find_rects("E-Center/Marktplatz sett flagpole 0.6x0.6", 848, 885, -230, -100, 0.6, 0.6, yaws=(0,), max_n=16)

# 4. Cafe parasol base 0.7x0.7, planter 1.4x0.5, light column 0.45x0.45, EV charging 1.0x0.45
find_rects("EV charging 1.2x0.5 on Kirchbaunaer/E-Center", 760, 1035, -335, -28, 1.2, 0.5, yaws=(0, 90), max_n=16)
