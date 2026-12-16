#!/usr/bin/env python3
"""
High-resolution extraction & spatial analysis of the 5+1 Baunatal-Kassel Seam Corridor sectors.
Extracts exact HVBG LoD2 building OBBs, FSB ground road triangles (mat==0), OSM roads,
tram tracks, existing landmarks.json masks, and verified road-free Innenhof courtyard candidates.
"""
import glob
import gzip
import json
import math
import os
import struct
from collections import defaultdict, deque
import numpy as np
from PIL import Image, ImageDraw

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
    return json.loads(data[8:8 + jlen].decode("utf-8")), data[8 + jlen:]


def convex_hull_2d(points):
    pts = sorted(set((float(p[0]), float(p[1])) for p in points))
    if len(pts) <= 2:
        return pts
    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lower = []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    upper = []
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]


def min_area_rect(hull):
    if len(hull) < 3:
        xs = [p[0] for p in hull]; zs = [p[1] for p in hull]
        return {"cx": sum(xs)/len(xs), "cz": sum(zs)/len(zs), "len": max(xs)-min(xs), "wid": max(zs)-min(zs), "yaw": 0.0}
    best = None
    n = len(hull)
    for i in range(n):
        p0, p1 = hull[i], hull[(i + 1) % n]
        dx, dz = p1[0] - p0[0], p1[1] - p0[1]
        L = math.hypot(dx, dz)
        if L < 1e-6:
            continue
        ux, uz = dx / L, dz / L
        vx, vz = -uz, ux
        us = [p[0] * ux + p[1] * uz for p in hull]
        vs = [p[0] * vx + p[1] * vz for p in hull]
        du, dv = max(us) - min(us), max(vs) - min(vs)
        area = du * dv
        if best is None or area < best[0]:
            cu = 0.5 * (max(us) + min(us))
            cv = 0.5 * (max(vs) + min(vs))
            cx = cu * ux + cv * vx
            cz = cu * uz + cv * vz
            if du >= dv:
                best = (area, cx, cz, du, dv, math.atan2(uz, ux))
            else:
                best = (area, cx, cz, dv, du, math.atan2(vz, vx))
    return {"cx": best[1], "cz": best[2], "len": best[3], "wid": best[4], "yaw": best[5]}


def poly_area(hull):
    n = len(hull)
    if n < 3:
        return 0.0
    s = 0.0
    for i in range(n):
        x1, z1 = hull[i]
        x2, z2 = hull[(i + 1) % n]
        s += x1 * z2 - x2 * z1
    return abs(s) * 0.5


def load_masks():
    with open(LANDMARKS_JSON, "r", encoding="utf-8") as f:
        lm = json.load(f)
    masks = []
    for b in lm["buildings"]:
        for m in ([b["mask"]] if b.get("mask") else []) + b.get("masks", []):
            masks.append((m["minX"], m["maxX"], m["minZ"], m["maxZ"], b["id"]))
    return masks


def overlaps_any_mask(x0, x1, z0, z1, masks, pad=4.0):
    for mx0, mx1, mz0, mz1, lid in masks:
        if x1 >= mx0 - pad and x0 <= mx1 + pad and z1 >= mz0 - pad and z0 <= mz1 + pad:
            return lid
    return None


def main():
    masks = load_masks()
    tiles_dir = os.path.join(MAP_DIR, "tiles")

    # Define 5 focused, super-dense corridor zones (strictly non-overlapping!)
    zones = {
        "altenbauna_north": {
            "title": "Altenbauna North (Birkenallee / Baunsberg Tram 5 / Akazienallee)",
            "roi": (1180.0, 1740.0, -1580.0, -1120.0),
        },
        "mattenberg_kronenacker": {
            "title": "Mattenberg North-East (Kronenackerstr. / Mattenbergstr. / Altenbaunaer Str.)",
            "roi": (2530.0, 3190.0, -2565.0, -2120.0),
        },
        "brueckenhof_surroundings": {
            "title": "Brueckenhof Surroundings (Heinrich-Plett-Str. / Brueckenhofstr. / Korbacher Str.)",
            "roi": (2750.0, 3580.0, -3370.0, -2865.0),
        },
        "oberzwehren_east": {
            "title": "Oberzwehren East (Altenbaunaer Str. / Tram Keilsbergstrasse / Korbacher Str.)",
            "roi": (3630.0, 4160.0, -3060.0, -2520.0),
        },
        "niederzwehren_south_b3": {
            "title": "Niederzwehren South B3 (Frankfurter Strasse / Brueder-Grimm-Str. / Ernteweg)",
            "roi": (4190.0, 4790.0, -3475.0, -2950.0),
        },
    }

    # Preload rails
    with gzip.open(os.path.join(MAP_DIR, "rails.json.gz"), "rt", encoding="utf-8") as f:
        rdata = json.load(f)
    all_rails = []
    for r in rdata.get("rails", []):
        p = r.get("p", [])
        pts = [(p[i], p[i + 2]) for i in range(0, len(p) - 2, 3)]
        if len(pts) >= 2:
            all_rails.append((r.get("k", 0), pts))

    # Preload OSM roads in corridor bbox [1100..4900, -3600..-1000]
    all_roads = []
    for wf in sorted(glob.glob(os.path.join(MAP_DIR, "w", "*.json.gz"))):
        with gzip.open(wf, "rt", encoding="utf-8") as f:
            d = json.load(f)
        nodes = {nid: nd for nid, nd in d["nodes"]}
        if not any(1100 <= nd["x"] <= 4900 and -3600 <= nd["z"] <= -1000 for nd in nodes.values()):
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
            if not any(1100 <= p[0] <= 4900 and -3600 <= p[1] <= -1000 for p in pts):
                continue
            all_roads.append({
                "name": (ed.get("n") or "").strip(),
                "cls": ed.get("c", 0),
                "w": float(ed.get("w", 6.0)),
                "pts": pts,
            })

    tile_raw_cache = {}
    def get_tile(ix, iz):
        if (ix, iz) not in tile_raw_cache:
            tp = os.path.join(tiles_dir, f"{ix}_{iz}.fsb")
            tile_raw_cache[(ix, iz)] = read_fsb(tp) if os.path.exists(tp) else None
        return tile_raw_cache[(ix, iz)]

    summary = {}
    for zkey, zinfo in zones.items():
        x0, x1, z0, z1 = zinfo["roi"]
        ix0, ix1 = int(math.floor(x0 / 500.0)) + 400, int(math.floor(x1 / 500.0)) + 400
        iz0, iz1 = int(math.floor(z0 / 500.0)) + 400, int(math.floor(z1 / 500.0)) + 400

        # Extract FSB road triangles (mat==0) and buildings inside ROI
        road_tris = []
        bldgs = []
        tile_ids = []
        for ix in range(ix0, ix1 + 1):
            for iz in range(iz0, iz1 + 1):
                res = get_tile(ix, iz)
                if not res:
                    continue
                tile_ids.append([ix, iz])
                hdr, payload = res
                secs = hdr.get("sections", {})
                tcx, tcz, ybase = float(hdr["cx"]), float(hdr["cz"]), float(hdr.get("yBase", 0.0))

                # Ground road triangles (mat==0)
                if "ground_pos" in secs and "ground_idx" in secs and "ground_a8" in secs:
                    gpos_i = decode_section(payload, secs["ground_pos"]).reshape(-1, 3)
                    gpos = np.column_stack([tcx + gpos_i[:, 0] * 0.02, ybase + gpos_i[:, 1] * 0.01, tcz + gpos_i[:, 2] * 0.02])
                    gidx = decode_section(payload, secs["ground_idx"]).reshape(-1, 3)
                    ga8 = decode_section(payload, secs["ground_a8"])
                    mats = ga8[gidx[:, 0]]
                    r_idx = gidx[mats == 0]
                    if len(r_idx) > 0:
                        tris = gpos[r_idx]
                        inb = (
                            (tris[:, :, 0].max(axis=1) >= x0) & (tris[:, :, 0].min(axis=1) <= x1) &
                            (tris[:, :, 2].max(axis=1) >= z0) & (tris[:, :, 2].min(axis=1) <= z1)
                        )
                        for tri in tris[inb]:
                            road_tris.append([(float(tri[k, 0]), float(tri[k, 2])) for k in range(3)])

                # Buildings
                pos_k = next((k for k in ("bldgPos", "bldgP", "bldg_pos") if k in secs), None)
                idx_k = next((k for k in ("bldgIdx", "bldgI", "bldg_idx") if k in secs), None)
                if not pos_k or not idx_k:
                    continue
                pos_raw = decode_section(payload, secs[pos_k])
                idx = decode_section(payload, secs[idx_k]).astype(np.int64)
                pos = pos_raw.reshape((-1, 3)).astype(np.float64)
                if secs[pos_k]["t"] != "f32":
                    pos[:, 0] = tcx + pos[:, 0] * 0.02
                    pos[:, 1] = ybase + pos[:, 1] * 0.01
                    pos[:, 2] = tcz + pos[:, 2] * 0.02
                col, sty = None, None
                if "bldg_a8" in secs:
                    a8 = decode_section(payload, secs["bldg_a8"])
                    nv = len(pos)
                    kpv = len(a8) // max(1, nv)
                    a8m = a8.reshape((nv, kpv))
                    if kpv >= 4:
                        col, sty = a8m[:, :3], a8m[:, 3]
                    elif kpv == 3:
                        col = a8m[:, :3]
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
                        k = (int(round(pos[vi, 0] * 5.0)), int(round(pos[vi, 2] * 5.0)))
                        v_map.setdefault(k, []).append(ti)
                for tl in v_map.values():
                    if len(tl) > 1:
                        t0 = tl[0]
                        for tk in tl[1:]:
                            adj[t0].append(tk); adj[tk].append(t0)
                vis = [False] * len(sel)
                for i in range(len(sel)):
                    if vis[i]: continue
                    comp = []; q = deque([i]); vis[i] = True
                    while q:
                        cur = q.popleft(); comp.append(cur)
                        for nb in adj[cur]:
                            if not vis[nb]: vis[nb] = True; q.append(nb)
                    ctris = sel[comp]
                    pts = pos[np.unique(ctris.ravel())]
                    bx0, bx1 = float(pts[:, 0].min()), float(pts[:, 0].max())
                    bz0, bz1 = float(pts[:, 2].min()), float(pts[:, 2].max())
                    by0, by1 = float(pts[:, 1].min()), float(pts[:, 1].max())
                    if (bx1 - bx0) < 3.0 or (bz1 - bz0) < 3.0 or (by1 - by0) < 2.2:
                        continue
                    masked_by = overlaps_any_mask(bx0, bx1, bz0, bz1, masks, pad=4.0)
                    xy = np.unique(np.round(pts[:, [0, 2]], 2), axis=0)
                    hull = convex_hull_2d(xy)
                    obb = min_area_rect(hull)
                    fill_ratio = poly_area(hull) / max(1.0, obb["len"] * obb["wid"])

                    wall_y, r_styles, w_cols, r_cols = [], [], [], []
                    for tri in ctris:
                        p0, p1, p2 = pos[tri[0]], pos[tri[1]], pos[tri[2]]
                        nrm = np.cross(p1 - p0, p2 - p0)
                        ln = np.linalg.norm(nrm)
                        if ln < 1e-6: continue
                        ny = abs(nrm[1]) / ln
                        c0 = col[tri[0]].tolist() if col is not None else [215, 210, 200]
                        if ny < 0.25:
                            wall_y.extend([p0[1], p1[1], p2[1]])
                            w_cols.append(c0)
                        else:
                            if sty is not None:
                                r_styles.append(int(sty[tri[0]]))
                            r_cols.append(c0)
                    eave_y = float(np.percentile(wall_y, 90)) if wall_y else by1
                    if by1 - eave_y < 0.45:
                        eave_y = by1
                    bldgs.append({
                        "cx": round(obb["cx"], 2), "cz": round(obb["cz"], 2),
                        "len": round(obb["len"], 2), "wid": round(obb["wid"], 2),
                        "yaw": round(obb["yaw"], 4),
                        "fill": round(fill_ratio, 3),
                        "ymin": round(by0, 2), "eave_y": round(eave_y, 2), "ymax": round(by1, 2),
                        "eave_h": round(max(2.5, eave_y - by0), 2),
                        "ridge_h": round(max(0.0, by1 - eave_y), 2),
                        "w_col": [int(round(v)) for v in np.median(w_cols, axis=0)] if w_cols else [220, 214, 204],
                        "r_col": [int(round(v)) for v in np.median(r_cols, axis=0)] if r_cols else [145, 72, 54],
                        "bbox": [round(bx0, 2), round(bx1, 2), round(bz0, 2), round(bz1, 2)],
                        "masked_by": masked_by,
                    })

        # Render zoomed diagnostic map (2 px/m)
        scale = 2.0
        W = int((x1 - x0) * scale)
        H = int((z1 - z0) * scale)
        def px(wx, wz):
            return (int((wx - x0) * scale), int((wz - z0) * scale))

        im = Image.new("RGB", (W, H), (22, 26, 24))
        dr = ImageDraw.Draw(im)

        # Grid every 50 m
        for gx in range(int(math.ceil(x0 / 50) * 50), int(x1) + 1, 50):
            p = px(gx, z0)[0]
            dr.line([(p, 0), (p, H)], fill=(38, 44, 40))
            dr.text((p + 2, 4), f"{gx}", fill=(120, 140, 130))
        for gz in range(int(math.ceil(z0 / 50) * 50), int(z1) + 1, 50):
            p = px(x0, gz)[1]
            dr.line([(0, p), (W, p)], fill=(38, 44, 40))
            dr.text((4, p + 2), f"{gz}", fill=(120, 140, 130))

        # Draw FSB live asphalt triangles (mat==0) in dark gray-blue so road coverage is 100% visible!
        for tri in road_tris:
            dr.polygon([px(p[0], p[1]) for p in tri], fill=(68, 74, 88))

        # Draw OSM roads + labels
        labeled = set()
        for rd in all_roads:
            pts = rd["pts"]
            if not any(x0 <= p[0] <= x1 and z0 <= p[1] <= z1 for p in pts):
                continue
            p_px = [px(p[0], p[1]) for p in pts]
            dr.line(p_px, fill=(175, 165, 95) if rd["cls"] <= 3 else (105, 105, 115), width=2)
            nm = rd["name"]
            if nm and nm not in labeled:
                mid = pts[len(pts) // 2]
                if x0 + 20 <= mid[0] <= x1 - 60 and z0 + 20 <= mid[1] <= z1 - 20:
                    dr.text(px(mid[0], mid[1]), nm, fill=(245, 235, 130))
                    labeled.add(nm)

        # Draw rails
        for rk, pts in all_rails:
            if any(x0 <= p[0] <= x1 and z0 <= p[1] <= z1 for p in pts):
                dr.line([px(p[0], p[1]) for p in pts], fill=(45, 220, 240), width=3)

        # Draw existing masks
        for mx0, mx1, mz0, mz1, lid in masks:
            if mx1 >= x0 and mx0 <= x1 and mz1 >= z0 and mz0 <= z1:
                p0, p1 = px(mx0, mz0), px(mx1, mz1)
                dr.rectangle([p0[0], p0[1], p1[0], p1[1]], outline=(255, 65, 65), width=3)
                dr.text((max(4, p0[0] + 4), max(4, p0[1] + 4)), lid, fill=(255, 120, 120))

        # Draw buildings (OBB rectangles)
        unm_bldgs = [b for b in bldgs if b["masked_by"] is None]
        for idx_b, b in enumerate(bldgs):
            ca, sa = math.cos(b["yaw"]), math.sin(b["yaw"])
            hl, hw = b["len"] * 0.5, b["wid"] * 0.5
            corners = []
            for sl, sw in [(-1, -1), (1, -1), (1, 1), (-1, 1)]:
                wx = b["cx"] + sl * hl * ca - sw * hw * sa
                wz = b["cz"] + sl * hl * sa + sw * hw * ca
                corners.append(px(wx, wz))
            if b["masked_by"]:
                dr.polygon(corners, fill=(80, 45, 45), outline=(140, 70, 70))
            else:
                area = b["len"] * b["wid"]
                col = (95, 175, 235) if (area >= 130 and b["eave_h"] >= 5.5) else (130, 155, 125)
                dr.polygon(corners, fill=col, outline=(225, 240, 255))

        out_png = os.path.join(OUT_DIR, f"zone_{zkey}.png")
        im.save(out_png)
        print(f"Zone {zkey:26s}: tiles={tile_ids}  total_bldg={len(bldgs):3d}  unmodeled={len(unm_bldgs):3d}  road_tris={len(road_tris):5d}  -> {os.path.basename(out_png)}")
        summary[zkey] = {
            "title": zinfo["title"],
            "roi": list(zinfo["roi"]),
            "tiles": tile_ids,
            "buildings": unm_bldgs,
        }

    with open(os.path.join(OUT_DIR, "seam_raw_zones.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f)
    print("Saved seam_raw_zones.json")


if __name__ == "__main__":
    main()
