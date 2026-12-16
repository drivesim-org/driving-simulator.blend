#!/usr/bin/env python3
"""
Generate a high-res top-down schematic map of the Baunatal-Kassel Seam Corridor
showing roads, tram tracks, A49, existing landmark masks, and unmodeled HVBG buildings.
"""
import glob
import gzip
import json
import math
import os
import struct
from collections import defaultdict, deque
import numpy as np
from PIL import Image, ImageDraw, ImageFont

MAP_DIR = "/home/user/.cache/drivesim-map"
LANDMARKS_JSON = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks.json"
OUT_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_kassel_seam_v300"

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


def main():
    # World extent: x in [500, 5200], z in [-3800, -500]
    X0, X1 = 500.0, 5200.0
    Z0, Z1 = -3800.0, -500.0
    W, H = 2350, 1650  # 0.5 px per meter

    def to_px(wx, wz):
        return (int((wx - X0) / (X1 - X0) * W), int((wz - Z0) / (Z1 - Z0) * H))

    img = Image.new("RGB", (W, H), (24, 26, 30))
    dr = ImageDraw.Draw(img)

    # Grid every 500 m
    for gx in range(500, 5201, 250):
        px, _ = to_px(gx, Z0)
        col = (55, 58, 66) if gx % 500 == 0 else (36, 38, 44)
        dr.line([(px, 0), (px, H)], fill=col, width=1)
        if gx % 500 == 0:
            dr.text((px + 4, 6), f"x={gx}", fill=(160, 165, 180))
    for gz in range(-3750, -499, 250):
        _, py = to_px(X0, gz)
        col = (55, 58, 66) if gz % 500 == 0 else (36, 38, 44)
        dr.line([(0, py), (W, py)], fill=col, width=1)
        if gz % 500 == 0:
            dr.text((6, py + 3), f"z={gz}", fill=(160, 165, 180))

    # Load existing masks
    with open(LANDMARKS_JSON, "r", encoding="utf-8") as f:
        lm = json.load(f)
    masks = []
    for b in lm["buildings"]:
        bms = []
        if b.get("mask"):
            bms.append(b["mask"])
        bms.extend(b.get("masks", []))
        for m in bms:
            if m["maxX"] >= X0 and m["minX"] <= X1 and m["maxZ"] >= Z0 and m["minZ"] <= Z1:
                masks.append((m["minX"], m["maxX"], m["minZ"], m["maxZ"], b["id"]))

    # Draw roads
    key_streets = defaultdict(list)
    for wf in sorted(glob.glob(os.path.join(MAP_DIR, "w", "*.json.gz"))):
        with gzip.open(wf, "rt", encoding="utf-8") as f:
            d = json.load(f)
        nodes = {nid: nd for nid, nd in d["nodes"]}
        if not any(X0 - 100 <= nd["x"] <= X1 + 100 and Z0 - 100 <= nd["z"] <= Z1 + 100 for nd in nodes.values()):
            continue
        for eid, ed in d["edges"]:
            na = nodes.get(ed["a"]); nb = nodes.get(ed["b"])
            if not na or not nb:
                continue
            pts = []
            if "q" in ed and len(ed["q"]) >= 3:
                q = ed["q"]
                cx, cy, cz = q[0], q[1], q[2]
                pts.append((cx * 0.01, cz * 0.01))
                for k in range(3, len(q), 3):
                    cx += q[k]; cy += q[k + 1]; cz += q[k + 2]
                    pts.append((cx * 0.01, cz * 0.01))
            else:
                pts = [(na["x"], na["z"]), (nb["x"], nb["z"])]
            if not any(X0 <= p[0] <= X1 and Z0 <= p[1] <= Z1 for p in pts):
                continue
            nm = (ed.get("n") or "").strip()
            ref = (ed.get("r") or "").strip()
            cls = ed.get("c", 0)
            p_px = [to_px(p[0], p[1]) for p in pts]
            if "A 49" in ref:
                dr.line(p_px, fill=(235, 130, 35), width=4)
            elif any(k in nm.lower() for k in ["kasseler", "altenbaunaer", "korbacher", "frankfurter", "mattenberg", "kronenacker", "brückenhof"]):
                dr.line(p_px, fill=(240, 215, 70), width=3)
                key_streets[nm].extend(pts)
            elif cls <= 3:
                dr.line(p_px, fill=(135, 140, 150), width=2)
            else:
                dr.line(p_px, fill=(75, 80, 90), width=1)

    # Draw rails (tram / train)
    rails_path = os.path.join(MAP_DIR, "rails.json.gz")
    if os.path.exists(rails_path):
        with gzip.open(rails_path, "rt", encoding="utf-8") as f:
            rdata = json.load(f)
        items = rdata if isinstance(rdata, list) else rdata.get("rails", rdata.get("tracks", rdata.get("edges", [])))
        for tr in items:
            if isinstance(tr, dict):
                pts_raw = tr.get("pts") or tr.get("p") or tr.get("points") or []
                is_tram = str(tr.get("t", tr.get("kind", tr.get("type", "")))).lower() in ("tram", "1", "light_rail")
                pts = []
                for p in pts_raw:
                    if isinstance(p, dict) and "x" in p:
                        pts.append((p["x"], p["z"]))
                    elif isinstance(p, (list, tuple)) and len(p) >= 3:
                        pts.append((p[0], p[2]))
                    elif isinstance(p, (list, tuple)) and len(p) == 2:
                        pts.append((p[0], p[1]))
                if len(pts) >= 2 and any(X0 <= p[0] <= X1 and Z0 <= p[1] <= Z1 for p in pts):
                    col = (40, 225, 240) if is_tram else (90, 150, 210)
                    dr.line([to_px(p[0], p[1]) for p in pts], fill=col, width=2)

    # Draw HVBG LoD2 buildings (tiny rectangles)
    tiles_dir = os.path.join(MAP_DIR, "tiles")
    ix0 = int(math.floor(X0 / 500.0)) + 400
    ix1 = int(math.floor(X1 / 500.0)) + 400
    iz0 = int(math.floor(Z0 / 500.0)) + 400
    iz1 = int(math.floor(Z1 / 500.0)) + 400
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
            pos = pos_raw.reshape((-1, 3)).astype(np.float64)
            if secs[pos_k]["t"] != "f32":
                pos[:, 0] = float(hdr["cx"]) + pos[:, 0] * 0.02
                pos[:, 1] = float(hdr.get("yBase", 0.0)) + pos[:, 1] * 0.01
                pos[:, 2] = float(hdr["cz"]) + pos[:, 2] * 0.02
            # Plot vertex dots quickly
            xs = pos[:, 0]; zs = pos[:, 2]
            m = (xs >= X0) & (xs <= X1) & (zs >= Z0) & (zs <= Z1)
            for bx, bz in zip(xs[m][::4], zs[m][::4]):
                px, py = to_px(bx, bz)
                if 0 <= px < W and 0 <= py < H:
                    img.putpixel((px, py), (145, 195, 255))

    # Draw existing landmark masks in red outlines + label
    for x0, x1, z0, z1, lid in masks:
        p0 = to_px(x0, z0); p1 = to_px(x1, z1)
        dr.rectangle([p0[0], p0[1], p1[0], p1[1]], outline=(245, 70, 70), width=2)
        if (x1 - x0) > 60 or (z1 - z0) > 60:
            dr.text((p0[0] + 3, p0[1] + 2), lid[:28], fill=(255, 130, 130))

    # Label key streets at their midpoint
    for nm, pts in sorted(key_streets.items()):
        if len(pts) < 4:
            continue
        pts_s = sorted(pts)
        mx, mz = pts_s[len(pts_s) // 2]
        px, py = to_px(mx, mz)
        dr.text((px + 4, py - 10), nm, fill=(255, 240, 120))

    out_png = os.path.join(OUT_DIR, "corridor_overview_map.png")
    img.save(out_png)
    print(f"Saved {out_png}")

    # Also print detailed street bbox per major named street inside [500..5200, -3800..-500]
    for nm, pts in sorted(key_streets.items()):
        xs = [p[0] for p in pts]; zs = [p[1] for p in pts]
        print(f"  {nm:28s}: x=[{min(xs):6.0f}..{max(xs):6.0f}]  z=[{min(zs):6.0f}..{max(zs):6.0f}]  pts={len(pts)}")


if __name__ == "__main__":
    main()
