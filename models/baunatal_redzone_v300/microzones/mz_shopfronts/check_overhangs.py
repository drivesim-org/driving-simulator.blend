#!/usr/bin/env python3
"""Check overhang clearance for parasol canopies (r=1.05m or 0.95m) and flag banners
(1.1m projection x 1.3m width) at chosen spots."""
import json, math, os, struct, sys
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

idx = fx.ExactFSBIndex()
mask = rc.RedZoneMask()
occ = np.load(os.path.join(MZ_WF, "fsb_bldg_occ.npz"))["occ"]
ometa = json.load(open(os.path.join(MZ_WF, "fsb_bldg_occ.json")))
OX0, OZ0, ORES = float(ometa["x0"]), float(ometa["z0"]), float(ometa["res"])
onz, onx = occ.shape

# Fast spatial-glb check using 0.5m occ grid from clearance_rasters + exact vertex check via cached GLBs
# Load all GLB footprint vertices once but only in our target bboxes (fast)
def load_glb_in_bbox(x0, x1, z0, z1):
    chunks = []
    lm = json.load(open(rc.LANDMARKS_JSON, "r", encoding="utf-8"))
    for b in lm["buildings"]:
        bid = b.get("id", "")
        if bid in ("bz_redzone_shopfronts_plazas",): continue
        if "_tree_" in bid or "tree_" in bid.lower(): continue
        if not bid.startswith(("bz_", "zob_", "uf", "baunatal_", "theodor_heuss_allee_")): continue
        rel = b.get("glb") or f"landmarks/{bid}.glb"
        p = os.path.join(rc.LANDMARKS_DIR, os.path.basename(rel))
        if not os.path.exists(p): p = os.path.join(rc.LANDMARKS_DIR, f"{bid}.glb")
        if not os.path.exists(p): continue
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
                cnt = int(acc["count"])
                arr = np.frombuffer(raw, dtype=np.float32, count=cnt*3, offset=off).reshape(-1, 3)
                sel = (arr[:, 1] > -0.5) & (arr[:, 1] < 26.0)
                if not np.any(sel): continue
                lx = arr[sel, 0] * sc; lz = arr[sel, 2] * sc
                wx = ex + lx * ca + lz * sa
                wz = ez - lx * sa + lz * ca
                inb = (wx >= x0-6) & (wx <= x1+6) & (wz >= z0-6) & (wz <= z1+6)
                if np.any(inb):
                    chunks.append(np.column_stack([wx[inb], wz[inb]]))
    return np.vstack(chunks) if chunks else np.zeros((0, 2))

glb_markt = load_glb_in_bbox(840, 890, -235, -140)
glb_west = load_glb_in_bbox(598, 650, -212, -165)
glb_europ = load_glb_in_bbox(905, 1010, -360, -325)

def check_circle(name, cx, cz, r, glb_pts):
    ok = True; reason = []
    for i in range(16):
        a = 2*math.pi*i/16
        for rr in (r*0.5, r):
            qx, qz = cx + rr*math.cos(a), cz + rr*math.sin(a)
            if not mask.contains(qx, qz): ok=False; reason.append("mask")
            if idx.has_asphalt_pad(qx, qz, pad=0.52): ok=False; reason.append("asph")
            if 545<=qx<=705 and -75<=qz<=75: ok=False; reason.append("zob")
            if 720<=qx<=880 and 130<=qz<=240: ok=False; reason.append("tha57")
            ix = int(math.floor((qx - OX0)/ORES)); iz = int(math.floor((qz - OZ0)/ORES))
            if 0<=ix<onx and 0<=iz<onz and occ[iz, ix]: ok=False; reason.append("bldg")
    dmin = float(np.min(np.hypot(glb_pts[:,0]-cx, glb_pts[:,1]-cz))) if len(glb_pts) else 99.0
    if dmin < r + 0.50: ok=False; reason.append(f"glb({dmin:.2f})")
    print(f"[{'OK' if ok else 'FAIL'}] {name:24s} ({cx},{cz}) r={r} dGLB={dmin:.2f} {set(reason)}")
    return ok

print("=== PARASOLS (r=1.05m canopy) ===")
for nm, x, z, g in [
    ("parasol_lane_1", 865.5, -160.0, glb_markt),
    ("parasol_lane_2", 865.5, -157.2, glb_markt),
    ("parasol_west_1", 626.5, -174.0, glb_west),
    ("parasol_west_2", 630.0, -174.0, glb_west),
]:
    check_circle(nm, x, z, 1.05, g)

def check_banner(name, cx, cz, dx, dz, width, proj, glb_pts):
    """Banner projects from pole along (dx,dz) up to proj, perpendicular width."""
    ok = True; reason = []
    tx, tz = -dz, dx  # perpendicular
    for s in np.linspace(0.1, proj, 8):
        for w in np.linspace(-0.5*width, 0.5*width, 6):
            qx = cx + dx*s + tx*w
            qz = cz + dz*s + tz*w
            if not mask.contains(qx, qz): ok=False; reason.append("mask")
            if idx.has_asphalt_pad(qx, qz, pad=0.52): ok=False; reason.append("asph")
            if 545<=qx<=705 and -75<=qz<=75: ok=False; reason.append("zob")
            if 720<=qx<=880 and 130<=qz<=240: ok=False; reason.append("tha57")
            ix = int(math.floor((qx - OX0)/ORES)); iz = int(math.floor((qz - OZ0)/ORES))
            if 0<=ix<onx and 0<=iz<onz and occ[iz, ix]: ok=False; reason.append("bldg")
    # distance to GLB of banner polygon verts
    dmin = 99.0
    if len(glb_pts):
        for s in (0.2, proj):
            for w in (-0.5*width, 0.5*width):
                qx = cx + dx*s + tx*w; qz = cz + dz*s + tz*w
                d = float(np.min(np.hypot(glb_pts[:,0]-qx, glb_pts[:,1]-qz)))
                dmin = min(dmin, d)
    if dmin < 0.50: ok=False; reason.append(f"glb({dmin:.2f})")
    print(f"[{'OK' if ok else 'FAIL'}] {name:24s} ({cx},{cz}) dir=({dx:.1f},{dz:.1f}) proj={proj} w={width} dGLBcorner={dmin:.2f} {set(reason)}")
    return ok

print("=== FLAG BANNERS ===")
# Europaplatz west row (x=922..929.5, z=-355.0): test directions +Z, -Z, +X, -X
for nm, x, z in [("flag_w1",922.0,-355.0),("flag_w2",924.5,-355.0),("flag_w3",927.0,-355.0),("flag_w4",929.5,-355.0)]:
    for dx, dz, lbl in [(0, 1, "+Z"), (0, -1, "-Z")]:
        check_banner(nm+"_"+lbl, x, z, dx, dz, 1.25, 1.05, glb_europ)
print("--- East row ---")
for nm, x, z in [("flag_e1",989.5,-352.5),("flag_e2",992.0,-352.5),("flag_e3",994.5,-352.5)]:
    for dx, dz, lbl in [(0, 1, "+Z"), (0, -1, "-Z")]:
        check_banner(nm+"_"+lbl, x, z, dx, dz, 1.25, 1.05, glb_europ)
print("--- E-Center lane ---")
for dx, dz, lbl in [(1, 0, "+X"), (-1, 0, "-X"), (0, 1, "+Z"), (0, -1, "-Z")]:
    check_banner("flag_lane_"+lbl, 865.5, -168.0, dx, dz, 1.25, 1.05, glb_markt)
