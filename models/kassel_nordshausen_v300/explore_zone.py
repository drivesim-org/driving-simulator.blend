#!/usr/bin/env python3
"""
Zone exploration for Kassel Nordshausen & Oberzwehren-West (DriveSim 3.0.0).
Extracts FSB LoD2 building components, live road triangles (mat==0), OSM road
polylines with names and existing landmark masks for the strict zone bounds
x in [400, 2400], z in [-3440, -2000]. Writes an overview PNG + raw JSON and
fetches Esri satellite reference crops (reference only, never baked).
"""
import glob
import gzip
import json
import math
import os
import sys
import urllib.request
from collections import defaultdict, deque

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, "/home/user/Documents/driving-simulator.blend/models/baunatal_kassel_seam_v300")
from extract_seam_data import decode_section, read_fsb, convex_hull_2d, min_area_rect, poly_area  # noqa: E402

MAP_DIR = "/home/user/.cache/drivesim-map"
LANDMARKS_JSON = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks.json"
OUT_DIR = os.path.dirname(os.path.abspath(__file__))
REF_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_nordshausen_qa/refs"
ZX0, ZX1, ZZ0, ZZ1 = 400.0, 2400.0, -3440.0, -2000.0
PAD = 60.0


def w2ll(wx, wz):
    lon = 9.46912 + (wx - 4716.07) / 69650.0
    lat = 51.28463 + (-wz - 3582.10) / 111250.0
    return lon, lat


def fetch_sat(name, x0, x1, z0, z1, px=1280):
    os.makedirs(REF_DIR, exist_ok=True)
    out = os.path.join(REF_DIR, name)
    if os.path.exists(out) and os.path.getsize(out) > 5000:
        return out
    lon0, lat1 = w2ll(x0, z0)
    lon1, lat0 = w2ll(x1, z1)
    ratio = (z1 - z0) / (x1 - x0)
    url = ("https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/export"
           f"?bbox={lon0:.6f},{lat0:.6f},{lon1:.6f},{lat1:.6f}&bboxSR=4326&imageSR=4326"
           f"&size={px},{int(px * ratio)}&format=jpg&f=image")
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "DriveSimMapScout/3.0"})
        with urllib.request.urlopen(req, timeout=20) as r:
            data = r.read()
        with open(out, "wb") as f:
            f.write(data)
        print("  [SAT]", name, len(data) // 1024, "KB")
    except Exception as e:  # pragma: no cover
        print("  [SAT-FAIL]", name, e)
    return out


def load_masks():
    with open(LANDMARKS_JSON, "r", encoding="utf-8") as f:
        lm = json.load(f)
    out = []
    for b in lm["buildings"]:
        for key in ("mask", "groundMask"):
            if b.get(key):
                m = b[key]
                out.append((m["minX"], m["maxX"], m["minZ"], m["maxZ"], b["id"], key))
        for key in ("masks", "groundMasks"):
            for m in b.get(key, []):
                out.append((m["minX"], m["maxX"], m["minZ"], m["maxZ"], b["id"], key))
    return out


def load_roads(x0, x1, z0, z1):
    roads = []
    for wf in sorted(glob.glob(os.path.join(MAP_DIR, "w", "*.json.gz"))):
        with gzip.open(wf, "rt", encoding="utf-8") as f:
            d = json.load(f)
        nodes = {nid: nd for nid, nd in d["nodes"]}
        if not any(x0 <= nd["x"] <= x1 and z0 <= nd["z"] <= z1 for nd in nodes.values()):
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
            if not any(x0 <= p[0] <= x1 and z0 <= p[1] <= z1 for p in pts):
                continue
            roads.append({"name": (ed.get("n") or "").strip(), "cls": ed.get("c", 0),
                          "w": float(ed.get("w", 6.0)), "pts": [(round(p[0], 2), round(p[1], 2)) for p in pts]})
    return roads


def extract_tile_data(x0, x1, z0, z1):
    ix0, ix1 = int(math.floor(x0 / 500.0)) + 400, int(math.floor(x1 / 500.0)) + 400
    iz0, iz1 = int(math.floor(z0 / 500.0)) + 400, int(math.floor(z1 / 500.0)) + 400
    road_tris, side_tris, bldgs, tiles = [], [], [], []
    mat_counter = defaultdict(int)
    for ix in range(ix0, ix1 + 1):
        for iz in range(iz0, iz1 + 1):
            tp = os.path.join(MAP_DIR, "tiles", f"{ix}_{iz}.fsb")
            if not os.path.exists(tp):
                continue
            tiles.append([ix, iz])
            hdr, payload = read_fsb(tp)
            secs = hdr.get("sections", {})
            tcx, tcz, ybase = float(hdr["cx"]), float(hdr["cz"]), float(hdr.get("yBase", 0.0))
            if "ground_pos" in secs:
                gpos_i = decode_section(payload, secs["ground_pos"]).reshape(-1, 3)
                gpos = np.column_stack([tcx + gpos_i[:, 0] * 0.02, ybase + gpos_i[:, 1] * 0.01, tcz + gpos_i[:, 2] * 0.02])
                gidx = decode_section(payload, secs["ground_idx"]).reshape(-1, 3)
                ga8 = decode_section(payload, secs["ground_a8"])
                mats = ga8[gidx[:, 0]]
                for mv in np.unique(mats):
                    mat_counter[int(mv)] += int((mats == mv).sum())
                tris = gpos[gidx]
                inb = ((tris[:, :, 0].max(axis=1) >= x0) & (tris[:, :, 0].min(axis=1) <= x1) &
                       (tris[:, :, 2].max(axis=1) >= z0) & (tris[:, :, 2].min(axis=1) <= z1))
                for tri, mv in zip(tris[inb], mats[inb]):
                    t2 = [(round(float(tri[k, 0]), 2), round(float(tri[k, 2]), 2)) for k in range(3)]
                    if mv == 0:
                        road_tris.append(t2)
                    elif mv in (1, 2):
                        side_tris.append([int(mv)] + t2)
            pos_k = next((k for k in ("bldgPos", "bldgP", "bldg_pos") if k in secs), None)
            idx_k = next((k for k in ("bldgIdx", "bldgI", "bldg_idx") if k in secs), None)
            if not pos_k:
                continue
            pos = decode_section(payload, secs[pos_k]).reshape((-1, 3)).astype(np.float64)
            idx = decode_section(payload, secs[idx_k]).astype(np.int64)
            if secs[pos_k]["t"] != "f32":
                pos[:, 0] = tcx + pos[:, 0] * 0.02
                pos[:, 1] = ybase + pos[:, 1] * 0.01
                pos[:, 2] = tcz + pos[:, 2] * 0.02
            col = sty = None
            if "bldg_a8" in secs:
                a8 = decode_section(payload, secs["bldg_a8"])
                kpv = len(a8) // max(1, len(pos))
                a8m = a8.reshape((len(pos), kpv))
                if kpv >= 3:
                    col = a8m[:, :3]
                if kpv >= 4:
                    sty = a8m[:, 3]
            tris = idx.reshape((-1, 3))
            cx_t = pos[tris, 0].mean(axis=1)
            cz_t = pos[tris, 2].mean(axis=1)
            m = (cx_t >= x0) & (cx_t <= x1) & (cz_t >= z0) & (cz_t <= z1)
            sel = tris[m]
            if len(sel) == 0:
                continue
            v_map = defaultdict(list)
            for ti, tri in enumerate(sel):
                for vi in tri:
                    v_map[(int(round(pos[vi, 0] * 5.0)), int(round(pos[vi, 2] * 5.0)))].append(ti)
            adj = defaultdict(list)
            for tl in v_map.values():
                for tk in tl[1:]:
                    adj[tl[0]].append(tk); adj[tk].append(tl[0])
            vis = np.zeros(len(sel), dtype=bool)
            for i in range(len(sel)):
                if vis[i]:
                    continue
                comp = []; q = deque([i]); vis[i] = True
                while q:
                    cur = q.popleft(); comp.append(cur)
                    for nb in adj[cur]:
                        if not vis[nb]:
                            vis[nb] = True; q.append(nb)
                ctris = sel[comp]
                pts = pos[np.unique(ctris.ravel())]
                bx0, bx1 = float(pts[:, 0].min()), float(pts[:, 0].max())
                bz0, bz1 = float(pts[:, 2].min()), float(pts[:, 2].max())
                by0, by1 = float(pts[:, 1].min()), float(pts[:, 1].max())
                if (bx1 - bx0) < 2.5 or (bz1 - bz0) < 2.5 or (by1 - by0) < 2.0:
                    continue
                xy = np.unique(np.round(pts[:, [0, 2]], 2), axis=0)
                hull = convex_hull_2d(xy)
                obb = min_area_rect(hull)
                fill = poly_area(hull) / max(1.0, obb["len"] * obb["wid"])
                wall_y, w_cols, r_cols, r_sty = [], [], [], []
                roof_ny = []
                for tri in ctris:
                    p0, p1, p2 = pos[tri[0]], pos[tri[1]], pos[tri[2]]
                    nrm = np.cross(p1 - p0, p2 - p0)
                    ln = np.linalg.norm(nrm)
                    if ln < 1e-6:
                        continue
                    ny = abs(nrm[1]) / ln
                    c0 = col[tri[0]].tolist() if col is not None else [215, 210, 200]
                    if ny < 0.25:
                        wall_y.extend([p0[1], p1[1], p2[1]])
                        w_cols.append(c0)
                    else:
                        r_cols.append(c0)
                        roof_ny.append((ny, ln * 0.5))
                        if sty is not None:
                            r_sty.append(int(sty[tri[0]]))
                eave_y = float(np.percentile(wall_y, 90)) if wall_y else by1
                if by1 - eave_y < 0.45:
                    eave_y = by1
                flat_area = sum(a for ny, a in roof_ny if ny > 0.97)
                tot_area = sum(a for ny, a in roof_ny) or 1.0
                bldgs.append({
                    "cx": round(obb["cx"], 2), "cz": round(obb["cz"], 2),
                    "len": round(obb["len"], 2), "wid": round(obb["wid"], 2), "yaw": round(obb["yaw"], 4),
                    "fill": round(fill, 3), "ymin": round(by0, 2), "eave_y": round(eave_y, 2), "ymax": round(by1, 2),
                    "eave_h": round(max(2.4, eave_y - by0), 2), "ridge_h": round(max(0.0, by1 - eave_y), 2),
                    "flat_frac": round(flat_area / tot_area, 3),
                    "w_col": [int(round(v)) for v in np.median(w_cols, axis=0)] if w_cols else [220, 214, 204],
                    "r_col": [int(round(v)) for v in np.median(r_cols, axis=0)] if r_cols else [145, 72, 54],
                    "r_sty": int(np.bincount(r_sty).argmax()) if r_sty else -1,
                    "bbox": [round(bx0, 2), round(bx1, 2), round(bz0, 2), round(bz1, 2)],
                    "hull": [[round(p[0], 2), round(p[1], 2)] for p in hull],
                })
    return tiles, road_tris, side_tris, bldgs, dict(mat_counter)


def main():
    x0, x1, z0, z1 = ZX0 - PAD, ZX1 + PAD, ZZ0 - PAD, ZZ1 + PAD
    masks = load_masks()
    roads = load_roads(x0, x1, z0, z1)
    tiles, road_tris, side_tris, bldgs, mats = extract_tile_data(x0, x1, z0, z1)
    print("tiles", len(tiles), "road_tris", len(road_tris), "side_tris", len(side_tris), "bldgs", len(bldgs), "mats", mats)

    def masked(b):
        bx0, bx1, bz0, bz1 = b["bbox"]
        for mx0, mx1, mz0, mz1, lid, key in masks:
            if bx1 >= mx0 and bx0 <= mx1 and bz1 >= mz0 and bz0 <= mz1:
                return lid
        return None

    for b in bldgs:
        b["masked_by"] = masked(b)

    with open(os.path.join(OUT_DIR, "zone_raw.json"), "w", encoding="utf-8") as f:
        json.dump({"tiles": tiles, "roads": roads, "road_tris": road_tris, "side_tris": side_tris,
                   "buildings": bldgs, "masks": [list(m) for m in masks
                                                 if m[1] >= x0 and m[0] <= x1 and m[3] >= z0 and m[2] <= z1]}, f)

    scale = 1.0
    W, H = int((x1 - x0) * scale), int((z1 - z0) * scale)
    im = Image.new("RGB", (W, H), (22, 26, 24))
    dr = ImageDraw.Draw(im)

    def px(wx, wz):
        return (int((wx - x0) * scale), int((wz - z0) * scale))

    for gx in range(int(math.ceil(x0 / 100) * 100), int(x1) + 1, 100):
        dr.line([px(gx, z0), px(gx, z1)], fill=(40, 46, 42))
        dr.text((px(gx, z0)[0] + 2, 2), str(gx), fill=(130, 150, 140))
    for gz in range(int(math.ceil(z0 / 100) * 100), int(z1) + 1, 100):
        dr.line([px(x0, gz), px(x1, gz)], fill=(40, 46, 42))
        dr.text((2, px(x0, gz)[1] + 2), str(gz), fill=(130, 150, 140))
    for t in side_tris:
        dr.polygon([px(*p) for p in t[1:]], fill=(52, 58, 52))
    for t in road_tris:
        dr.polygon([px(*p) for p in t], fill=(70, 76, 92))
    for b in bldgs:
        poly = [px(p[0], p[1]) for p in b["hull"]]
        if len(poly) < 3:
            continue
        if b["masked_by"]:
            dr.polygon(poly, fill=(90, 50, 50))
        else:
            r, g, bl = b["r_col"]
            dr.polygon(poly, fill=(r, g, bl), outline=(230, 230, 230))
    labeled = set()
    for rd in roads:
        dr.line([px(*p) for p in rd["pts"]], fill=(170, 160, 90) if rd["cls"] <= 4 else (110, 110, 120), width=1)
    for rd in roads:
        nm = rd["name"]
        if nm and nm not in labeled:
            mid = rd["pts"][len(rd["pts"]) // 2]
            if x0 < mid[0] < x1 - 60 and z0 < mid[1] < z1:
                dr.text(px(*mid), nm.encode("ascii", "replace").decode(), fill=(250, 240, 120))
                labeled.add(nm)
    for mx0, mx1, mz0, mz1, lid, key in masks:
        if mx1 >= x0 and mx0 <= x1 and mz1 >= z0 and mz0 <= z1:
            dr.rectangle([px(mx0, mz0), px(mx1, mz1)], outline=(255, 60, 60), width=2)
            dr.text((px(mx0, mz0)[0] + 3, px(mx0, mz0)[1] + 3), lid, fill=(255, 120, 120))
    dr.rectangle([px(ZX0, ZZ0), px(ZX1, ZZ1)], outline=(60, 255, 255), width=2)
    out = os.path.join(OUT_DIR, "zone_overview.png")
    im.save(out)
    print("saved", out)

    # Satellite reference crops (2 x 2 grid over the zone)
    for i, (a0, a1) in enumerate(((400, 1400), (1400, 2400))):
        for j, (b0, b1) in enumerate(((-3440, -2720), (-2720, -2000))):
            fetch_sat(f"sat_{i}{j}.jpg", a0, a1, b0, b1)


if __name__ == "__main__":
    main()
