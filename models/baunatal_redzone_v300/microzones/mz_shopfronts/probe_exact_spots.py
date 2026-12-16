#!/usr/bin/env python3
"""Print detailed diagnostics for candidate spots: FSB mats, ground y, asphalt clearance,
nearest GLB dist, mask, ZOB/THA57 exclusion."""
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

# Load full exact GLB xy from clearance raster? Better: fast query from nearest GLB using saved 0.5m occ grid
# but let's compute exact min distance to GLB verts from the few relevant GLBs around each spot
# Build spatial index of GLB pts loaded once from existing glb files near target bboxes
def load_glb_in_bbox(x0, x1, z0, z1):
    chunks = []
    lm = json.load(open(rc.LANDMARKS_JSON, "r", encoding="utf-8"))
    for b in lm["buildings"]:
        bid = b.get("id", "")
        if bid == "bz_redzone_shopfronts_plazas": continue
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
                inb = (wx >= x0-5) & (wx <= x1+5) & (wz >= z0-5) & (wz <= z1+5)
                if np.any(inb):
                    chunks.append(np.column_stack([wx[inb], wz[inb]]))
    return np.vstack(chunks) if chunks else np.zeros((0, 2))

def check_spot(name, cx, cz, L, W, yaw=0.0, glb_pts=None):
    rad = math.radians(yaw); ux, uz = math.cos(rad), math.sin(rad); vx, vz = -uz, ux
    corners = []
    for su in (-0.5, 0.0, 0.5):
        for sv in (-0.5, 0.0, 0.5):
            corners.append((cx + ux*su*L + vx*sv*W, cz + uz*su*L + vz*sv*W))
    # Check mask
    in_mask = all(mask.contains(qx, qz) for qx, qz in corners)
    # Check asphalt
    road_hits = sum(1 for qx, qz in corners if idx.has_asphalt(qx, qz))
    asph_pad55 = sum(1 for qx, qz in corners if idx.has_asphalt_pad(qx, qz, pad=0.55))
    # FSB bldg
    bldg = False
    for qx, qz in corners:
        ix = int(math.floor((qx - OX0)/ORES)); iz = int(math.floor((qz - OZ0)/ORES))
        if 0 <= ix < onx and 0 <= iz < onz and occ[iz, ix]: bldg = True
    # Nearest GLB vertex to footprint rectangle
    dglb = 99.0
    if glb_pts is not None and len(glb_pts):
        du = np.abs((glb_pts[:,0]-cx)*ux + (glb_pts[:,1]-cz)*uz) - 0.5*L
        dv = np.abs((glb_pts[:,0]-cx)*vx + (glb_pts[:,1]-cz)*vz) - 0.5*W
        dist = np.where((du<=0)&(dv<=0), 0.0, np.hypot(np.maximum(du,0), np.maximum(dv,0)))
        dist = np.where((du<=0)&(dv>0), dv, dist)
        dist = np.where((dv<=0)&(du>0), du, dist)
        dglb = float(dist.min())
    mats = sorted(idx.mats_at(cx, cz))
    gy = float(idx.max_ground_y(cx, cz))
    ok = in_mask and road_hits==0 and asph_pad55==0 and (not bldg) and dglb >= 0.50
    print(f"[{'OK' if ok else 'FAIL'}] {name:32s} ({cx:6.1f},{cz:7.1f}) {L:.1f}x{W:.1f} yaw={yaw:3.0f} mask={in_mask} asph={road_hits} pad55={asph_pad55} bldg={bldg} dGLB={dglb:.2f}m mats={mats} gy={gy:.2f}")
    return ok

# Preload GLB pts in target zones
glb_south = load_glb_in_bbox(920, 975, -60, -30)
glb_markt = load_glb_in_bbox(840, 890, -235, -140)
glb_west = load_glb_in_bbox(598, 650, -212, -165)
glb_europ = load_glb_in_bbox(905, 1010, -360, -325)
glb_aqua = load_glb_in_bbox(600, 648, -712, -680)
glb_kirch = load_glb_in_bbox(960, 1035, -300, -255)
glb_zobout = load_glb_in_bbox(700, 740, 25, 80)

print("=== TEST PROPOSED SPOTS ===")
# E-Center south apron (cart 2.5x1.35)
check_spot("cart_e_south_a", 941.0, -47.0, 2.5, 1.35, 0, glb_south)
check_spot("cart_e_south_b", 954.5, -47.5, 2.5, 1.35, 0, glb_south)
check_spot("pylon_e_south", 948.0, -46.8, 1.0, 0.45, 0, glb_south)
check_spot("ev_e_south", 963.0, -49.0, 1.1, 0.5, 0, glb_south)
check_spot("ev_e_south_hoop", 961.5, -49.0, 1.1, 0.5, 0, glb_south)
# E-Center / Marktplatz sett lane (x~875.5, z -228..-148)
check_spot("cart_markt_lane", 876.0, -207.0, 2.5, 1.35, 90, glb_markt)
check_spot("pylon_ecenter_lane", 875.5, -220.0, 1.0, 0.45, 90, glb_markt)
check_spot("light_lane_1", 875.5, -190.0, 0.45, 0.45, 0, glb_markt)
check_spot("light_lane_2", 875.5, -162.0, 0.45, 0.45, 0, glb_markt)
check_spot("planter_lane_1", 875.5, -176.0, 1.4, 0.55, 90, glb_markt)
check_spot("flag_lane_1", 865.5, -168.0, 0.55, 0.55, 0, glb_markt)
check_spot("parasol_lane_1", 865.5, -160.0, 0.85, 0.85, 0, glb_markt)
# Marktplatz outer west (z=-174 horizontal strip, x=604 vertical strip)
check_spot("pylon_markt_west", 613.0, -174.0, 1.0, 0.45, 0, glb_west)
check_spot("light_markt_1", 604.0, -200.0, 0.45, 0.45, 0, glb_west)
check_spot("light_markt_2", 638.0, -174.0, 0.45, 0.45, 0, glb_west)
check_spot("parasol_markt_1", 626.0, -174.0, 0.85, 0.85, 0, glb_west)
check_spot("parasol_markt_2", 629.5, -174.0, 0.85, 0.85, 0, glb_west)
check_spot("planter_markt_1", 621.0, -174.0, 1.4, 0.55, 0, glb_west)
check_spot("planter_markt_2", 634.0, -174.0, 1.4, 0.55, 0, glb_west)
check_spot("cart_markt_west", 608.5, -174.0, 2.5, 1.35, 0, glb_west)
# Europaplatz/Rathaus west & east pockets
check_spot("flag_europ_w1", 922.0, -355.0, 0.55, 0.55, 0, glb_europ)
check_spot("flag_europ_w2", 924.5, -355.0, 0.55, 0.55, 0, glb_europ)
check_spot("flag_europ_w3", 927.0, -355.0, 0.55, 0.55, 0, glb_europ)
check_spot("flag_europ_w4", 929.5, -355.0, 0.55, 0.55, 0, glb_europ)
check_spot("pylon_rathaus_w", 934.0, -354.0, 1.0, 0.45, 0, glb_europ)
check_spot("light_rathaus_w", 918.0, -355.0, 0.45, 0.45, 0, glb_europ)
check_spot("flag_europ_e1", 988.0, -352.5, 0.55, 0.55, 0, glb_europ)
check_spot("flag_europ_e2", 990.5, -352.5, 0.55, 0.55, 0, glb_europ)
check_spot("flag_europ_e3", 993.0, -352.5, 0.55, 0.55, 0, glb_europ)
check_spot("flag_europ_e4", 995.5, -352.5, 0.55, 0.55, 0, glb_europ)
check_spot("pylon_cineplex_e", 999.0, -352.5, 1.0, 0.45, 0, glb_europ)
check_spot("light_europ_e", 986.0, -354.5, 0.45, 0.45, 0, glb_europ)
check_spot("ev_europ_east", 983.0, -340.0, 1.1, 0.5, 90, glb_europ)
# AquaPark strip
check_spot("pylon_aquapark", 629.0, -701.8, 1.0, 0.45, 0, glb_aqua)
check_spot("ev_aquapark", 620.0, -692.0, 1.1, 0.5, 90, glb_aqua)
check_spot("light_aquapark_1", 612.0, -691.0, 0.45, 0.45, 0, glb_aqua)
check_spot("light_aquapark_2", 614.0, -685.0, 0.45, 0.45, 0, glb_aqua)
check_spot("pylon_aquapark_2", 638.5, -700.2, 1.0, 0.45, 0, glb_aqua)
# Kirchbaunaer apron
check_spot("cart_kirch_1", 971.0, -276.0, 2.5, 1.35, 0, glb_kirch)
check_spot("cart_kirch_2", 980.0, -276.0, 2.5, 1.35, 0, glb_kirch)
check_spot("pylon_kirch", 993.0, -285.0, 1.0, 0.45, 90, glb_kirch)
check_spot("ev_kirch", 1004.0, -275.0, 1.1, 0.5, 0, glb_kirch)
check_spot("light_kirch_1", 967.0, -276.0, 0.45, 0.45, 0, glb_kirch)
check_spot("light_kirch_2", 1023.0, -290.0, 0.45, 0.45, 0, glb_kirch)
# Marktplatz outer near ZOB east (x=706..735, z=30..75)
check_spot("pylon_zob_markt", 728.0, 32.0, 1.0, 0.45, 0, glb_zobout)
check_spot("pylon_zob_markt2", 667.0, 77.0, 1.0, 0.45, 0, glb_zobout)
