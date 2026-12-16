#!/usr/bin/env python3
"""ASCII map of FSB materials + redzone mask + GLB occupancy for site selection."""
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

# Load GLB footprint occupancy at 2m
lm = json.load(open(rc.LANDMARKS_JSON, "r", encoding="utf-8"))
glb_pts = []
for b in lm["buildings"]:
    bid = b.get("id", "")
    if bid == "bz_redzone_shopfronts_plazas": continue
    if not any(bid.startswith(p) for p in ("bz_","zob_","uf","baunatal_","theodor_heuss_allee_")): continue
    rel = b.get("glb") or f"landmarks/{bid}.glb"
    p = os.path.join(rc.LANDMARKS_DIR, os.path.basename(rel))
    if not os.path.exists(p): continue
    try:
        raw = open(p, "rb").read()
        jlen = struct.unpack_from("<I", raw, 12)[0]
        g = json.loads(raw[20:20+jlen].decode("utf-8", "replace"))
        bin_off = 20 + jlen + 8
        ax, az = float(b.get("x", 0.0)), float(b.get("z", 0.0))
        for m in g.get("meshes", []):
            for pr in m.get("primitives", []):
                acc = g["accessors"][pr["attributes"]["POSITION"]]
                bv = g["bufferViews"][acc["bufferView"]]
                off = bin_off + bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
                cnt = acc["count"]
                arr = np.frombuffer(raw, dtype=np.float32, count=cnt*3, offset=off).reshape(-1, 3)
                sel = (arr[:,1] > -1.5) & (arr[:,1] < 60.0)
                if np.any(sel):
                    glb_pts.append(arr[sel][:, [0,2]] + np.array([ax, az]))
    except Exception: pass
glb_pts = np.vstack(glb_pts) if glb_pts else np.zeros((0,2))
print("GLB pts:", len(glb_pts))

# Build 2m occupancy grid of glb_pts
gx0, gz0, gres = -460.0, -820.0, 2.0
gw, gh = 860, 583
occ = np.zeros((gh, gw), dtype=np.uint8)
if len(glb_pts):
    ix = np.floor((glb_pts[:,0] - gx0)/gres).astype(np.int32)
    iz = np.floor((glb_pts[:,1] - gz0)/gres).astype(np.int32)
    ok = (ix>=0)&(ix<gw)&(iz>=0)&(iz<gh)
    occ[iz[ok], ix[ok]] = 1
np.save(os.path.join(BASE_DIR, "glb_occ_2m.npy"), occ)

def render_map(name, x0, x1, z0, z1, step=2.0):
    W = int(round((x1-x0)/step))
    H = int(round((z1-z0)/step))
    print(f"\n=== {name} x=[{x0},{x1}] z=[{z0},{z1}] step={step} ===")
    print("Legend: '#'=glb_occ, 'A'=asphalt, 'P'=paving/sett/sidewalk, 'g'=grass/verge, '='=other, ' '=out of mask")
    hdr = "      " + "".join(str(int((x0+i*step)//100)%10) if (i%5==0) else " " for i in range(W))
    print(hdr)
    for j in range(H):
        z = z0 + j*step
        row = []
        for i in range(W):
            x = x0 + i*step
            if not mask.contains(x, z):
                row.append(" ")
                continue
            if occ[min(gh-1,max(0,int((z-gz0)/gres))), min(gw-1,max(0,int((x-gx0)/gres)))]:
                row.append("#")
                continue
            ms = idx.mats_at(x, z)
            if 0 in ms: row.append("A")
            elif ms & {2,3,7,8,10,12}: row.append("P")
            elif 9 in ms: row.append("g")
            elif ms: row.append("=")
            else: row.append(" ")
        print(f"{z:6.0f}|" + "".join(row))

if __name__ == "__main__":
    sites = {
        "ecenter_marktplatz": (760, 980, -230, -30, 4.0),
        "europaplatz_rathaus": (780, 1020, -460, -230, 4.0),
        "aquapark": (450, 620, -740, -610, 3.0),
        "kirchbaunaer": (860, 1120, -360, -140, 4.0),
    }
    for k,(x0,x1,z0,z1,st) in sites.items():
        render_map(k, x0, x1, z0, z1, st)
