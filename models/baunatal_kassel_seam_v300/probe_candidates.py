#!/usr/bin/env python3
"""
Zoomed inspection of candidate sector boxes across all 5 seam zones:
  S1: Altenbauna North (compare Baunsberg/Dachsbergstrasse vs Baunsberg Tram/Birkenallee North)
  S2: Mattenberg North-East (Kronenackerstrasse / Mattenbergstrasse / Tram Altenbaunaer Str.)
  S3: Brueckenhof Surroundings (around kassel_brueckenhof_crossing, strict exclusion hole)
  S4: Oberzwehren East (Altenbaunaer Strasse / Tram Keilsbergstrasse / Korbacher Str.)
  S5: Niederzwehren South (Frankfurter Strasse B3 / Tram Brueder-Grimm-Strasse)
"""
import glob, gzip, json, math, os, struct
from collections import defaultdict, deque
import numpy as np

MAP_DIR = "/home/user/.cache/drivesim-map"
LANDMARKS_JSON = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks.json"

DTYPE_MAP = {
    "u8": np.uint8, "i8": np.int8,
    "u16": np.uint16, "i16": np.int16,
    "u32": np.uint32, "i32": np.int32,
    "f32": np.float32,
}

def decode_section(payload, info):
    tname = info["t"]
    dt = np.dtype(DTYPE_MAP[tname])
    B = dt.itemsize
    n = int(info["n"])
    off = int(info["off"])
    coding = int(info.get("c", 0))
    stride = int(info.get("s", 1))
    raw = payload[off: off + n * B]
    if n == 0 or coding == 0:
        return np.frombuffer(raw, dtype=dt).copy()
    groups = 1 if coding == 3 else stride
    per = n // groups
    arr_u8 = np.frombuffer(raw, dtype=np.uint8)
    out = np.zeros(n, dtype=dt)
    for c in range(groups):
        base = c * B * per
        v = arr_u8[base: base + per].astype(np.uint32)
        if B > 1:
            v |= arr_u8[base + per: base + 2 * per].astype(np.uint32) << 8
        if B > 2:
            v |= (arr_u8[base + 2 * per: base + 3 * per].astype(np.uint32) << 16)
            v |= (arr_u8[base + 3 * per: base + 4 * per].astype(np.uint32) << 24)
        if coding == 1:
            out[c::stride] = v.astype(dt)
        elif coding == 2:
            uz = ((v >> 1) ^ (-(v & 1).astype(np.int64))).astype(np.int64)
            out[c::stride] = np.cumsum(uz, dtype=np.int64).astype(dt)
        elif coding == 3:
            uz = ((v >> 1) ^ (-(v & 1).astype(np.int64))).astype(np.int64)
            rows = per // stride
            grid = uz.reshape((rows, stride))
            grid = np.cumsum(np.cumsum(grid, axis=1), axis=0)
            out[:] = grid.ravel().astype(dt)
    return out

def read_fsb(path):
    with open(path, "rb") as f:
        data = f.read()
    if data[:2] == b"\x1f\x8b":
        data = gzip.decompress(data)
    jlen = struct.unpack_from("<I", data, 4)[0]
    return json.loads(data[8:8 + jlen].decode("utf-8")), data[8 + jlen:]

with open(LANDMARKS_JSON) as f:
    lm = json.load(f)
masks = []
for b in lm["buildings"]:
    for m in ([b["mask"]] if b.get("mask") else []) + b.get("masks", []):
        masks.append((m["minX"], m["maxX"], m["minZ"], m["maxZ"], b["id"]))

def is_masked(x0, x1, z0, z1, pad=6.0):
    for mx0, mx1, mz0, mz1, lid in masks:
        if x1 >= mx0 - pad and x0 <= mx1 + pad and z1 >= mz0 - pad and z0 <= mz1 + pad:
            return lid
    return None

cands = [
    ("S1A_Altenbauna_Baunsberg_Dachsberg", 830, 1230, -1130, -750),
    ("S1B_Altenbauna_North_Birkenallee_A44", 1180, 1740, -1620, -1125),
    ("S2_Mattenberg_Kronenacker_Altenbaunaer", 2520, 3180, -2560, -2140),
    ("S3_Brueckenhof_Surroundings", 2760, 3600, -3380, -2870),
    ("S4_Oberzwehren_East_Keilsberg", 3630, 4170, -3060, -2520),
    ("S5_Niederzwehren_South_B3", 4190, 4790, -3470, -2950),
]

tiles_dir = os.path.join(MAP_DIR, "tiles")
tile_cache = {}

def get_tile_bldgs(ix, iz):
    if (ix, iz) in tile_cache:
        return tile_cache[(ix, iz)]
    tp = os.path.join(tiles_dir, f"{ix}_{iz}.fsb")
    if not os.path.exists(tp):
        tile_cache[(ix, iz)] = []
        return []
    hdr, payload = read_fsb(tp)
    secs = hdr.get("sections", {})
    pos_k = next((k for k in ("bldgPos", "bldgP", "bldg_pos") if k in secs), None)
    idx_k = next((k for k in ("bldgIdx", "bldgI", "bldg_idx") if k in secs), None)
    if not pos_k or not idx_k:
        tile_cache[(ix, iz)] = []
        return []
    pos_raw = decode_section(payload, secs[pos_k])
    idx = decode_section(payload, secs[idx_k]).astype(np.int64)
    pos = pos_raw.reshape((-1, 3)).astype(np.float64)
    if secs[pos_k]["t"] != "f32":
        pos[:, 0] = float(hdr["cx"]) + pos[:, 0] * 0.02
        pos[:, 1] = float(hdr.get("yBase", 0.0)) + pos[:, 1] * 0.01
        pos[:, 2] = float(hdr["cz"]) + pos[:, 2] * 0.02
    tris = idx.reshape((-1, 3))
    v_map = {}
    adj = defaultdict(list)
    for ti, (a, b, c) in enumerate(tris):
        for vi in (a, b, c):
            k = (int(round(pos[vi, 0] * 4.0)), int(round(pos[vi, 2] * 4.0)))
            v_map.setdefault(k, []).append(ti)
    for tl in v_map.values():
        if len(tl) > 1:
            t0 = tl[0]
            for tk in tl[1:]:
                adj[t0].append(tk); adj[tk].append(t0)
    vis = [False] * len(tris)
    bldgs = []
    for i in range(len(tris)):
        if vis[i]: continue
        comp = []; q = deque([i]); vis[i] = True
        while q:
            cur = q.popleft(); comp.append(cur)
            for nb in adj[cur]:
                if not vis[nb]: vis[nb] = True; q.append(nb)
        pts = pos[np.unique(tris[comp].ravel())]
        x0, x1 = float(pts[:, 0].min()), float(pts[:, 0].max())
        z0, z1 = float(pts[:, 2].min()), float(pts[:, 2].max())
        y0, y1 = float(pts[:, 1].min()), float(pts[:, 1].max())
        if (x1 - x0) >= 3.0 and (z1 - z0) >= 3.0 and (y1 - y0) >= 2.3:
            bldgs.append((x0, x1, z0, z1, y0, y1, (x1-x0)*(z1-z0)))
    tile_cache[(ix, iz)] = bldgs
    return bldgs

for name, x0, x1, z0, z1 in cands:
    ix0, ix1 = int(math.floor(x0 / 500.0)) + 400, int(math.floor(x1 / 500.0)) + 400
    iz0, iz1 = int(math.floor(z0 / 500.0)) + 400, int(math.floor(z1 / 500.0)) + 400
    unm = []
    for ix in range(ix0, ix1 + 1):
        for iz in range(iz0, iz1 + 1):
            for b in get_tile_bldgs(ix, iz):
                bcx, bcz = 0.5*(b[0]+b[1]), 0.5*(b[2]+b[3])
                if x0 <= bcx <= x1 and z0 <= bcz <= z1:
                    if not is_masked(b[0], b[1], b[2], b[3], pad=6.0):
                        unm.append(b)
    big = [b for b in unm if b[6] >= 140 and (b[5]-b[4]) >= 5.5]
    med = [b for b in unm if 65 <= b[6] < 140 and (b[5]-b[4]) >= 4.5]
    gar = [b for b in unm if b[6] < 120 and (b[5]-b[4]) < 4.5]
    tall = [b for b in unm if (b[5]-b[4]) >= 11.0]
    print(f"{name:40s} total={len(unm):3d}  big(>140m2)={len(big):2d}  med={len(med):2d}  gar/shed={len(gar):2d}  tall(>=11m)={len(tall):2d}")
