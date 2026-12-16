#!/usr/bin/env python3
"""
Detailed spatial audit of unmodeled HVBG LoD2 buildings, streets, tram rails,
and existing landmark masks across the Baunatal-Kassel Seam Corridor.
"""
import glob
import gzip
import json
import math
import os
import struct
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
    hdr = json.loads(data[8:8 + jlen].decode("utf-8"))
    return hdr, data[8 + jlen:]


def load_existing_masks():
    with open(LANDMARKS_JSON, "r", encoding="utf-8") as f:
        lm = json.load(f)
    masks = []
    entries = []
    for b in lm["buildings"]:
        bx, bz = b["x"], b["z"]
        b_masks = []
        if "mask" in b and b["mask"]:
            b_masks.append(b["mask"])
        for m in b.get("masks", []):
            b_masks.append(m)
        for m in b_masks:
            masks.append((m["minX"], m["maxX"], m["minZ"], m["maxZ"], b["id"]))
        if 200 <= bx <= 5600 and -4200 <= bz <= -400:
            entries.append((b["id"], bx, bz, b.get("radius", 0), b_masks))
    return masks, entries


def is_masked(x, z, masks, pad=4.0):
    for x0, x1, z0, z1, lid in masks:
        if (x0 - pad) <= x <= (x1 + pad) and (z0 - pad) <= z <= (z1 + pad):
            return lid
    return None


def tile_key_for_xz(x, z):
    # Check existing FSB tile center formula from a sample tile
    return None


def main():
    masks, entries = load_existing_masks()
    print("=== EXISTING LANDMARKS IN SEAM REGION (x: 200..5600, z: -4200..-400) ===")
    for lid, bx, bz, rad, bms in sorted(entries, key=lambda e: (e[2], e[1])):
        if bms:
            xs0 = min(m["minX"] for m in bms); xs1 = max(m["maxX"] for m in bms)
            zs0 = min(m["minZ"] for m in bms); zs1 = max(m["maxZ"] for m in bms)
            ms = f"n={len(bms)} [{xs0:.0f}..{xs1:.0f}, {zs0:.0f}..{zs1:.0f}]"
        else:
            ms = "no mask"
        print(f"  {lid:44s} ({bx:7.1f}, {bz:7.1f}) r={rad:5.0f}  {ms}")

    # Find all tiles intersecting x in [400..5500], z in [-3800..-400]
    tiles_dir = os.path.join(MAP_DIR, "tiles")
    # Derive tile ix, iz mapping from tile 401_400 (which we know is around x=812, z=170)
    hdr0, _ = read_fsb(os.path.join(tiles_dir, "401_400.fsb"))
    print(f"\nTile 401_400: cx={hdr0['cx']}, cz={hdr0['cz']}, size={hdr0['size']}")
    # So ix = 400 + floor(x/500)? Let's verify!
    # If cx=750, cz=250 for 401_400 -> ix = int(math.floor(x / 500)) + 400? Let's check exact formula:
    base_ix = 401 - int(round((hdr0["cx"] - 250) / 500))
    base_iz = 400 - int(round((hdr0["cz"] - 250) / 500))
    print(f"Formula: cx = (ix - {base_ix})*500 + 250, cz = (iz - {base_iz})*500 + 250")

    zones = [
        ("Z1_Altenbauna_North", 600, 1650, -1850, -680),
        ("Z2_Mattenberg_West_South", 2050, 3120, -2800, -1850),
        ("Z3_Oberzwehren_Brueckenhof", 2650, 4200, -3580, -2250),
        ("Z4_Niederzwehren_South_B3", 4100, 5400, -3550, -2250),
    ]

    for zname, x0, x1, z0, z1 in zones:
        ix0 = int(math.floor(x0 / 500.0)) + base_ix
        ix1 = int(math.floor(x1 / 500.0)) + base_ix
        iz0 = int(math.floor(z0 / 500.0)) + base_iz
        iz1 = int(math.floor(z1 / 500.0)) + base_iz

        unmodeled = []
        masked_cnt = 0
        for ix in range(ix0, ix1 + 1):
            for iz in range(iz0, iz1 + 1):
                tp = os.path.join(tiles_dir, f"{ix}_{iz}.fsb")
                if not os.path.exists(tp):
                    continue
                hdr, payload = read_fsb(tp)
                secs = hdr.get("sections", {})
                pos_k = next((k for k in ("bldgPos", "bldgP", "bldg_pos") if k in secs), None)
                idx_k = next((k for k in ("bldgIdx", "bldgI", "bldg_idx") if k in secs), None)
                if not pos_k or not idx_k:
                    continue
                pos_raw = decode_section(payload, secs[pos_k])
                idx = decode_section(payload, secs[idx_k]).astype(np.int64)
                pos = pos_raw.reshape((-1, 3)).astype(np.float64)
                if secs[pos_k]["t"] != "f32":
                    pos[:, 0] = float(hdr["cx"]) + pos[:, 0] * 0.02
                    pos[:, 1] = float(hdr.get("yBase", 0.0)) + pos[:, 1] * 0.01
                    pos[:, 2] = float(hdr["cz"]) + pos[:, 2] * 0.02
                tris = idx.reshape((-1, 3))
                cx_t = (pos[tris[:, 0], 0] + pos[tris[:, 1], 0] + pos[tris[:, 2], 0]) / 3.0
                cz_t = (pos[tris[:, 0], 2] + pos[tris[:, 1], 2] + pos[tris[:, 2], 2]) / 3.0
                m = (cx_t >= x0) & (cx_t <= x1) & (cz_t >= z0) & (cz_t <= z1)
                sel = tris[m]
                if len(sel) == 0:
                    continue
                v_map = {}
                adj = defaultdict(list)
                for ti, (a, b, c) in enumerate(sel):
                    for vi in (a, b, c):
                        k = (int(round(pos[vi, 0] * 4.0)), int(round(pos[vi, 2] * 4.0)))
                        v_map.setdefault(k, []).append(ti)
                for tl in v_map.values():
                    if len(tl) > 1:
                        t0 = tl[0]
                        for tk in tl[1:]:
                            adj[t0].append(tk); adj[tk].append(t0)
                vis = [False] * len(sel)
                for i in range(len(sel)):
                    if vis[i]:
                        continue
                    comp = []
                    q = deque([i]); vis[i] = True
                    while q:
                        cur = q.popleft(); comp.append(cur)
                        for nb in adj[cur]:
                            if not vis[nb]:
                                vis[nb] = True; q.append(nb)
                    pts = pos[np.unique(sel[comp].ravel())]
                    bx0, bx1 = float(pts[:, 0].min()), float(pts[:, 0].max())
                    bz0, bz1 = float(pts[:, 2].min()), float(pts[:, 2].max())
                    by0, by1 = float(pts[:, 1].min()), float(pts[:, 1].max())
                    w, d, h = bx1 - bx0, bz1 - bz0, by1 - by0
                    if w < 3.0 or d < 3.0 or h < 2.2:
                        continue
                    bcx, bcz = 0.5 * (bx0 + bx1), 0.5 * (bz0 + bz1)
                    if is_masked(bcx, bcz, masks, pad=4.0):
                        masked_cnt += 1
                    else:
                        unmodeled.append((bcx, bcz, w, d, h, w * d))

        # Grid density histogram (150m x 150m cells) for unmodeled buildings
        cells = defaultdict(list)
        for b in unmodeled:
            gx = int(math.floor(b[0] / 150.0)) * 150
            gz = int(math.floor(b[1] / 150.0)) * 150
            cells[(gx, gz)].append(b)
        print(f"\n=== {zname} [{x0}..{x1}, {z0}..{z1}] ===")
        print(f"  Masked={masked_cnt}, Unmodeled={len(unmodeled)}")
        top = sorted(cells.items(), key=lambda kv: (-sum(1 for x in kv[1] if x[5] > 80), -len(kv[1])))[:12]
        for (gx, gz), bs in top:
            big = sum(1 for x in bs if x[5] > 100)
            avg_h = sum(x[4] for x in bs) / len(bs)
            tot_area = sum(x[5] for x in bs)
            print(f"  cell x=[{gx:5d}..{gx+150:5d}] z=[{gz:6d}..{gz+150:6d}]  n={len(bs):3d} (big>100m2: {big:2d})  area={tot_area:6.0f}m2  avgH={avg_h:4.1f}m")


if __name__ == "__main__":
    main()
