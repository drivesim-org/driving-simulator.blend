#!/usr/bin/env python3
"""
Extract exact DriveSim FSB terrain grids, HVBG LoD2 building footprints/heights/colors,
OSM road geometry, KVG tram rails, stops, signs, and house addresses for:
  1. Kassel-Niederzwehren Historic Tram Corridor (51.28463, 9.46912 -> x=4716.07, z=-3582.10)
  2. Kassel-Brueckenhof Staggered Tram Crossing (51.27901, 9.44732 -> x=3199.57, z=-2947.62)
"""
import os
import sys
import json
import gzip
import math
import glob
import struct
import numpy as np
from collections import defaultdict, deque
from PIL import Image, ImageDraw, ImageFont

MAP_DIR = "/home/user/driving-simulator/public/map"
OUT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_niederzwehren_v300"
PREV_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_niederzwehren_preview"
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(PREV_DIR, exist_ok=True)

DTYPE_MAP = {
    "u8": np.uint8, "i8": np.int8,
    "u16": np.uint16, "i16": np.int16,
    "u32": np.uint32, "i32": np.int32,
    "f32": np.float32,
}


def decode_section(payload: bytes, info: dict) -> np.ndarray:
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
    is_signed = tname.startswith("i")
    for c in range(groups):
        base = c * B * per
        v = arr_u8[base: base + per].astype(np.uint32)
        if B > 1:
            v |= arr_u8[base + per: base + 2 * per].astype(np.uint32) << 8
        if B > 2:
            v |= (arr_u8[base + 2 * per: base + 3 * per].astype(np.uint32) << 16)
            v |= (arr_u8[base + 3 * per: base + 4 * per].astype(np.uint32) << 24)
        if coding == 1:  # PLANES
            vals = v.astype(dt)
            out[c::stride] = vals
        elif coding == 2:  # DELTA
            uz = ((v >> 1) ^ (-(v & 1).astype(np.int64))).astype(np.int64)
            cs = np.cumsum(uz, dtype=np.int64)
            out[c::stride] = cs.astype(dt)
        elif coding == 3:  # GRID
            uz = ((v >> 1) ^ (-(v & 1).astype(np.int64))).astype(np.int64)
            rows = per // stride
            grid = uz.reshape((rows, stride))
            grid = np.cumsum(np.cumsum(grid, axis=1), axis=0)
            out[:] = grid.ravel().astype(dt)
    return out


def read_fsb_tile(ix: int, iz: int):
    path = os.path.join(MAP_DIR, "tiles", f"{ix}_{iz}.fsb")
    if not os.path.exists(path):
        return None
    with open(path, "rb") as f:
        data = f.read()
    if data[:2] == b"\x1f\x8b":
        data = gzip.decompress(data)
    assert data[:4] == b"FSB1", f"Bad FSB magic in {path}"
    jlen = struct.unpack_from("<I", data, 4)[0]
    hdr = json.loads(data[8: 8 + jlen].decode("utf-8"))
    payload = data[8 + jlen:]
    secs = {}
    for k, info in hdr.get("sections", {}).items():
        secs[k] = info
    return hdr, payload, secs


class TerrainSampler:
    def __init__(self, tile_keys):
        self.tiles = {}
        for ix, iz in tile_keys:
            res = read_fsb_tile(ix, iz)
            if not res:
                continue
            hdr, payload, secs = res
            h_sec = secs.get("hgt")
            if h_sec is None:
                continue
            h_arr = decode_section(payload, h_sec)
            grid_n = int(hdr.get("terrainN", round(math.sqrt(len(h_arr)))))
            t_min = float(hdr.get("terrainMin", hdr.get("yBase", 0.0)))
            t_scale = float(hdr.get("terrainScale", 0.04))
            heights = (t_min + h_arr.astype(np.float64) * t_scale).reshape((grid_n, grid_n))
            ts = float(hdr.get("size", 500.0))
            cx = float(hdr["cx"])
            cz = float(hdr["cz"])
            x0 = cx - ts * 0.5
            z0 = cz - ts * 0.5
            self.tiles[(ix, iz)] = {
                "hdr": hdr, "payload": payload, "secs": secs,
                "heights": heights, "n": grid_n, "ts": ts,
                "x0": x0, "z0": z0, "cx": cx, "cz": cz,
            }

    def height_at(self, wx: float, wz: float) -> float:
        for t in self.tiles.values():
            if t["x0"] <= wx <= t["x0"] + t["ts"] and t["z0"] <= wz <= t["z0"] + t["ts"]:
                n = t["n"]
                u = (wx - t["x0"]) / t["ts"] * (n - 1)
                v = (wz - t["z0"]) / t["ts"] * (n - 1)
                u = max(0.0, min(n - 1.0001, u))
                v = max(0.0, min(n - 1.0001, v))
                i0, j0 = int(u), int(v)
                fu, fv = u - i0, v - j0
                h = t["heights"]
                return float(
                    h[j0, i0] * (1 - fu) * (1 - fv)
                    + h[j0, i0 + 1] * fu * (1 - fv)
                    + h[j0 + 1, i0] * (1 - fu) * fv
                    + h[j0 + 1, i0 + 1] * fu * fv
                )
        return 150.0

    def extract_tile_signs(self, x_min, x_max, z_min, z_max):
        out = []
        for t in self.tiles.values():
            for sg in t["hdr"].get("signs", []):
                if x_min <= sg["x"] <= x_max and z_min <= sg["z"] <= z_max:
                    out.append(sg)
        return out

    def extract_buildings(self, x_min, x_max, z_min, z_max):
        """Extract connected HVBG LoD2 building components from tile `bldg` meshes."""
        out_bldgs = []
        for (ix, iz), t in self.tiles.items():
            if t["x0"] + t["ts"] < x_min or t["x0"] > x_max or t["z0"] + t["ts"] < z_min or t["z0"] > z_max:
                continue
            hdr, payload, secs = t["hdr"], t["payload"], t["secs"]
            # Find bldg position/index/style/color sections
            pos_k = next((k for k in ("bldgPos", "bldgP", "bldg_pos") if k in secs), None)
            idx_k = next((k for k in ("bldgIdx", "bldgI", "bldg_idx") if k in secs), None)
            if pos_k is None or idx_k is None:
                continue
            pos_raw = decode_section(payload, secs[pos_k])
            idx = decode_section(payload, secs[idx_k]).astype(np.int64)
            y_base = float(hdr.get("yBase", 0.0))
            pos = pos_raw.reshape((-1, 3)).astype(np.float64)
            if secs[pos_k]["t"] != "f32":
                pos[:, 0] = t["cx"] + pos[:, 0] * 0.02
                pos[:, 1] = y_base + pos[:, 1] * 0.01
                pos[:, 2] = t["cz"] + pos[:, 2] * 0.02
            col = None
            sty = None
            if "bldg_a8" in secs:
                a8 = decode_section(payload, secs["bldg_a8"])
                nv = len(pos)
                k_per_v = len(a8) // max(1, nv)
                a8m = a8.reshape((nv, k_per_v))
                if k_per_v >= 4:
                    col = a8m[:, :3]
                    sty = a8m[:, 3]
                elif k_per_v == 3:
                    col = a8m[:, :3]

            # Filter triangles inside bbox
            tris = idx.reshape((-1, 3))
            cx_t = (pos[tris[:, 0], 0] + pos[tris[:, 1], 0] + pos[tris[:, 2], 0]) / 3.0
            cz_t = (pos[tris[:, 0], 2] + pos[tris[:, 1], 2] + pos[tris[:, 2], 2]) / 3.0
            mask = (cx_t >= x_min) & (cx_t <= x_max) & (cz_t >= z_min) & (cz_t <= z_max)
            sel_tris = tris[mask]
            if len(sel_tris) == 0:
                continue

            # Group triangles into individual buildings by spatial vertex snapping (10 cm tolerance)
            v_map = {}
            adj = defaultdict(list)
            for ti, (a, b, c) in enumerate(sel_tris):
                keys = []
                for vi in (a, b, c):
                    kx = int(round(pos[vi, 0] * 5.0))
                    kz = int(round(pos[vi, 2] * 5.0))
                    keys.append((kx, kz))
                for k in keys:
                    v_map.setdefault(k, []).append(ti)
            for tlist in v_map.values():
                if len(tlist) > 1:
                    t0 = tlist[0]
                    for tk in tlist[1:]:
                        adj[t0].append(tk)
                        adj[tk].append(t0)

            visited = [False] * len(sel_tris)
            for i in range(len(sel_tris)):
                if visited[i]:
                    continue
                comp = []
                q = deque([i])
                visited[i] = True
                while q:
                    cur = q.popleft()
                    comp.append(cur)
                    for nb in adj[cur]:
                        if not visited[nb]:
                            visited[nb] = True
                            q.append(nb)
                ctris = sel_tris[comp]
                vids = np.unique(ctris.ravel())
                pts = pos[vids]
                xmin_b, xmax_b = float(pts[:, 0].min()), float(pts[:, 0].max())
                zmin_b, zmax_b = float(pts[:, 2].min()), float(pts[:, 2].max())
                ymin_b, ymax_b = float(pts[:, 1].min()), float(pts[:, 1].max())
                if (xmax_b - xmin_b) < 2.2 or (zmax_b - zmin_b) < 2.2 or (ymax_b - ymin_b) < 2.0:
                    continue

                # Compute 2D convex hull & minimum-area bounding rectangle (OBB) for accurate orientation!
                xy = np.unique(np.round(pts[:, [0, 2]], 2), axis=0)
                hull = convex_hull_2d(xy)
                obb = min_area_rect(hull)
                # Classify wall & roof styles / heights / colors
                wall_y = []
                roof_styles = []
                wall_styles = []
                wall_cols = []
                roof_cols = []
                for tri in ctris:
                    p0, p1, p2 = pos[tri[0]], pos[tri[1]], pos[tri[2]]
                    nrm = np.cross(p1 - p0, p2 - p0)
                    ln = np.linalg.norm(nrm)
                    if ln < 1e-6:
                        continue
                    ny = abs(nrm[1]) / ln
                    s0 = int(sty[tri[0]]) if sty is not None else -1
                    c0 = col[tri[0]].tolist() if col is not None else [200, 200, 200]
                    if ny < 0.25:
                        wall_y.extend([p0[1], p1[1], p2[1]])
                        wall_styles.append(s0)
                        wall_cols.append(c0)
                    else:
                        roof_styles.append(s0)
                        roof_cols.append(c0)
                eave_y = float(np.percentile(wall_y, 90)) if wall_y else ymax_b
                if ymax_b - eave_y < 0.45:
                    eave_y = ymax_b
                w_style = int(max(set(wall_styles), key=wall_styles.count)) if wall_styles else 0
                r_style = int(max(set(roof_styles), key=roof_styles.count)) if roof_styles else 8
                w_col = [int(round(x)) for x in np.median(wall_cols, axis=0)] if wall_cols else [220, 215, 205]
                r_col = [int(round(x)) for x in np.median(roof_cols, axis=0)] if roof_cols else [150, 75, 55]

                out_bldgs.append({
                    "cx": round(obb["cx"], 2),
                    "cz": round(obb["cz"], 2),
                    "len": round(obb["len"], 2),
                    "wid": round(obb["wid"], 2),
                    "yaw": round(obb["yaw"], 4),  # radians in XZ plane (0 = +X east, +angle = toward +Z south)
                    "ymin": round(ymin_b, 2),
                    "eave_y": round(eave_y, 2),
                    "ymax": round(ymax_b, 2),
                    "eave_h": round(max(2.5, eave_y - ymin_b), 2),
                    "ridge_h": round(max(0.0, ymax_b - eave_y), 2),
                    "w_style": w_style,
                    "r_style": r_style,
                    "w_col": w_col,
                    "r_col": r_col,
                    "hull": [[round(float(p[0]), 2), round(float(p[1]), 2)] for p in hull],
                    "bbox": [round(xmin_b, 1), round(xmax_b, 1), round(zmin_b, 1), round(zmax_b, 1)],
                })
        return out_bldgs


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


def extract_roads_in_bbox(x_min, x_max, z_min, z_max):
    roads = []
    signals = []
    seen_edges = set()
    for wf in sorted(glob.glob(os.path.join(MAP_DIR, "w", "*.json.gz"))):
        with gzip.open(wf, "rt", encoding="utf-8") as f:
            d = json.load(f)
        nodes = {nid: nd for nid, nd in d["nodes"]}
        # Quick bbox check
        any_in = False
        for nd in nodes.values():
            if x_min - 80 <= nd["x"] <= x_max + 80 and z_min - 80 <= nd["z"] <= z_max + 80:
                any_in = True
                break
        if not any_in:
            continue
        for nid, nd in nodes.items():
            if nd.get("t") == 2 and x_min <= nd["x"] <= x_max and z_min <= nd["z"] <= z_max:
                signals.append({"id": nid, "x": round(nd["x"], 2), "y": round(nd["y"], 2), "z": round(nd["z"], 2)})
        for eid, ed in d["edges"]:
            if eid in seen_edges:
                continue
            na = nodes.get(ed["a"]); nb = nodes.get(ed["b"])
            if not na or not nb:
                continue
            # Decode quantized polyline `q` (cm deltas!) or fallback to a -> p -> b
            pts = []
            if "q" in ed and len(ed["q"]) >= 3:
                q = ed["q"]
                cx, cy, cz = q[0], q[1], q[2]
                pts.append([round(cx * 0.01, 2), round(cy * 0.01, 2), round(cz * 0.01, 2)])
                for k in range(3, len(q), 3):
                    cx += q[k]; cy += q[k + 1]; cz += q[k + 2]
                    pts.append([round(cx * 0.01, 2), round(cy * 0.01, 2), round(cz * 0.01, 2)])
            else:
                pts = [[round(na["x"], 2), round(na["y"], 2), round(na["z"], 2)],
                       [round(nb["x"], 2), round(nb["y"], 2), round(nb["z"], 2)]]
            if not any(x_min <= p[0] <= x_max and z_min <= p[2] <= z_max for p in pts):
                continue
            seen_edges.add(eid)
            roads.append({
                "id": eid,
                "name": ed.get("n", ""),
                "ref": ed.get("r", ""),
                "cls": ed.get("c", 0),
                "w": round(float(ed.get("w", 6.0)), 2),
                "lf": ed.get("lf", 1),
                "lb": ed.get("lb", 1),
                "f": ed.get("f", 0),
                "pts": pts,
            })
    return roads, signals


def extract_rails_in_bbox(x_min, x_max, z_min, z_max):
    with gzip.open(os.path.join(MAP_DIR, "rails.json.gz"), "rt", encoding="utf-8") as f:
        rdata = json.load(f)
    out = []
    for r in rdata["rails"]:
        p = r["p"]
        pts = [[round(p[i], 2), round(p[i + 1], 2), round(p[i + 2], 2)] for i in range(0, len(p), 3)]
        if any(x_min <= pt[0] <= x_max and z_min <= pt[2] <= z_max for pt in pts):
            out.append({"k": r.get("k", 0), "e": r.get("e", 0), "pts": pts})
    return out


def extract_stops_signs_addrs(x_min, x_max, z_min, z_max):
    with gzip.open(os.path.join(MAP_DIR, "stops.json.gz"), "rt", encoding="utf-8") as f:
        sd = json.load(f)
    places = [p for p in sd["places"] if x_min <= p[3] <= x_max and z_min <= p[4] <= z_max]
    poles = [p for p in sd.get("poles", []) if isinstance(p, dict) and x_min <= p.get("x", 0) <= x_max and z_min <= p.get("z", 0) <= z_max]
    if not poles and sd.get("poles") and isinstance(sd["poles"][0], list):
        # Check list layout if poles are arrays
        poles = [p for p in sd["poles"] if len(p) >= 4 and x_min <= p[2] <= x_max and z_min <= p[3] <= z_max]
    plats = []
    for pl in sd.get("platforms", []):
        if isinstance(pl, dict) and x_min <= pl.get("x", 0) <= x_max and z_min <= pl.get("z", 0) <= z_max:
            plats.append(pl)
        elif isinstance(pl, list) and len(pl) >= 4 and isinstance(pl[1], (int, float)) and x_min <= pl[1] <= x_max and z_min <= pl[2] <= z_max:
            plats.append(pl)

    with gzip.open(os.path.join(MAP_DIR, "signs.json.gz"), "rt", encoding="utf-8") as f:
        sgd = json.load(f)
    signs = []
    for tk, slist in sgd["tiles"].items():
        for sg in slist:
            if x_min <= sg["x"] <= x_max and z_min <= sg["z"] <= z_max:
                signs.append(sg)

    with gzip.open(os.path.join(MAP_DIR, "addresses.json.gz"), "rt", encoding="utf-8") as f:
        ad = json.load(f)
    addrs = []
    for st in ad["streets"]:
        sname = st["n"]
        hl = st.get("h", [])
        # Flat stride-3 list: [housenum, x, z, housenum, x, z, ...]
        for k in range(0, len(hl) - 2, 3):
            hx, hz = float(hl[k + 1]), float(hl[k + 2])
            if x_min <= hx <= x_max and z_min <= hz <= z_max:
                addrs.append({"s": sname, "h": str(hl[k]), "x": round(hx, 1), "z": round(hz, 1)})
    return {"places": places, "poles": poles, "platforms": plats, "signs": signs, "addrs": addrs}


def save_terrain_grid(sampler, path, x0, x1, z0, z1, step=2.0):
    nx = int(round((x1 - x0) / step)) + 1
    nz = int(round((z1 - z0) / step)) + 1
    grid = []
    for j in range(nz):
        wz = z0 + j * step
        row = [round(sampler.height_at(x0 + i * step, wz), 3) for i in range(nx)]
        grid.append(row)
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"x0": x0, "z0": z0, "step": step, "nx": nx, "nz": nz, "grid": grid}, f)
    print(f"[GRID] Saved {path} ({nx}x{nz}, step={step}m)")


def draw_blueprint(title, out_png, x0, x1, z0, z1, bldgs, roads, rails, extra, signals):
    W, H = 1800, int(1800 * (z1 - z0) / (x1 - x0))
    im = Image.new("RGB", (W, H), (242, 240, 234))
    dr = ImageDraw.Draw(im)
    def to_px(wx, wz):
        return (int((wx - x0) / (x1 - x0) * W), int((wz - z0) / (z1 - z0) * H))

    # Grid lines every 20 m
    for gx in range(int(math.ceil(x0 / 20) * 20), int(x1), 20):
        px, _ = to_px(gx, z0)
        dr.line([(px, 0), (px, H)], fill=(224, 222, 214), width=1)
        dr.text((px + 2, 4), f"X={gx}", fill=(120, 120, 115))
    for gz in range(int(math.ceil(z0 / 20) * 20), int(z1), 20):
        _, py = to_px(x0, gz)
        dr.line([(0, py), (W, py)], fill=(224, 222, 214), width=1)
        dr.text((4, py + 2), f"Z={gz}", fill=(120, 120, 115))

    # Roads
    for rd in roads:
        wpx = max(2, int(rd["w"] / (x1 - x0) * W))
        col = (195, 195, 200) if rd["cls"] <= 3 else (155, 160, 170)
        pts = [to_px(p[0], p[2]) for p in rd["pts"]]
        if len(pts) >= 2:
            dr.line(pts, fill=col, width=wpx)
            mid = pts[len(pts) // 2]
            if rd["name"]:
                dr.text((mid[0] + 2, mid[1] - 6), rd["name"], fill=(50, 60, 90))

    # Rails (bright red)
    for rl in rails:
        pts = [to_px(p[0], p[2]) for p in rl["pts"]]
        if len(pts) >= 2:
            dr.line(pts, fill=(210, 35, 35), width=3)

    # Buildings (LoD2 footprints + roof color + eave/ridge labels)
    for idx, b in enumerate(bldgs):
        if not (x0 - 20 <= b["cx"] <= x1 + 20 and z0 - 20 <= b["cz"] <= z1 + 20):
            continue
        poly = [to_px(p[0], p[1]) for p in b["hull"]]
        rc = tuple(max(40, min(230, c)) for c in b["r_col"])
        if len(poly) >= 3:
            dr.polygon(poly, fill=rc, outline=(35, 35, 35))
        cx, cy = to_px(b["cx"], b["cz"])
        lbl = f"B{idx} {b['eave_h']:.0f}+{b['ridge_h']:.0f}m"
        dr.text((cx - 22, cy - 6), lbl, fill=(255, 255, 255))

    # Addresses
    for a in extra["addrs"]:
        if x0 <= a["x"] <= x1 and z0 <= a["z"] <= z1:
            px, py = to_px(a["x"], a["z"])
            dr.text((px - 8, py + 4), f"#{a['h']}", fill=(15, 25, 160))

    # Signals & Signs
    for sg in signals:
        px, py = to_px(sg["x"], sg["z"])
        dr.ellipse([(px - 5, py - 5), (px + 5, py + 5)], fill=(255, 160, 0), outline=(0, 0, 0))
    for sg in extra["signs"]:
        px, py = to_px(sg["x"], sg["z"])
        dr.rectangle([(px - 3, py - 3), (px + 3, py + 3)], fill=(0, 140, 220))
        dr.text((px + 4, py - 5), ",".join(sg.get("s", [])[:2]), fill=(0, 90, 160))

    dr.rectangle([(0, 0), (W, 24)], fill=(30, 35, 45))
    dr.text((10, 6), title, fill=(255, 255, 255))
    im.save(out_png)
    print(f"[BLUEPRINT] Saved {out_png} ({W}x{H})")


def main():
    # 1. Niederzwehren tiles: 408..410 x 391..393
    nz_tiles = [(ix, iz) for ix in (408, 409, 410) for iz in (391, 392, 393)]
    nz_samp = TerrainSampler(nz_tiles)
    print(f"Loaded {len(nz_samp.tiles)} Niederzwehren tiles")
    # Print FSB sections of 409_392 once for verification
    if (409, 392) in nz_samp.tiles:
        print("409_392 sections:", sorted(nz_samp.tiles[(409, 392)]["secs"].keys()))

    save_terrain_grid(nz_samp, os.path.join(OUT_DIR, "niederzwehren_terrain_grid.json"), 4500.0, 4960.0, -4050.0, -3420.0, 2.0)
    nz_bldgs = nz_samp.extract_buildings(4540.0, 4900.0, -4020.0, -3450.0)
    nz_roads, nz_sigs = extract_roads_in_bbox(4540.0, 4900.0, -4020.0, -3450.0)
    nz_rails = extract_rails_in_bbox(4540.0, 4900.0, -4020.0, -3450.0)
    nz_extra = extract_stops_signs_addrs(4540.0, 4900.0, -4020.0, -3450.0)
    nz_extra["signs"].extend(nz_samp.extract_tile_signs(4540.0, 4900.0, -4020.0, -3450.0))
    print(f"[NZ] Extracted {len(nz_bldgs)} LoD2 buildings, {len(nz_roads)} roads, {len(nz_rails)} rail segs, {len(nz_sigs)} signals, {len(nz_extra['signs'])} signs, {len(nz_extra['addrs'])} addrs, {len(nz_extra['places'])} stop places")
    for p in nz_extra["places"]:
        print("  NZ STOP PLACE:", p)

    # Match nearest address to each building!
    for b in nz_bldgs:
        best_a = None; best_d = 18.0
        for a in nz_extra["addrs"]:
            d = math.hypot(a["x"] - b["cx"], a["z"] - b["cz"])
            if d < best_d:
                best_d = d; best_a = a
        if best_a:
            b["addr"] = f"{best_a['s']} {best_a['h']}"

    with open(os.path.join(OUT_DIR, "niederzwehren_scene_data.json"), "w", encoding="utf-8") as f:
        json.dump({"buildings": nz_bldgs, "roads": nz_roads, "rails": nz_rails, "signals": nz_sigs, **nz_extra}, f)

    draw_blueprint("Niederzwehren Center (Dennhaeuser Str. / Frankfurter Str. / Am Wehrturm)",
                   os.path.join(PREV_DIR, "blueprint_nz_center.png"),
                   4560.0, 4870.0, -3720.0, -3460.0, nz_bldgs, nz_roads, nz_rails, nz_extra, nz_sigs)
    draw_blueprint("Niederzwehren North (Frankfurter Str. / Usbeckstr. / Knorrstr. / Leuschnerstr.)",
                   os.path.join(PREV_DIR, "blueprint_nz_north.png"),
                   4580.0, 4880.0, -4000.0, -3680.0, nz_bldgs, nz_roads, nz_rails, nz_extra, nz_sigs)

    # 2. Brueckenhof tiles: 405..407 x 393..395
    br_tiles = [(ix, iz) for ix in (405, 406, 407) for iz in (393, 394, 395)]
    br_samp = TerrainSampler(br_tiles)
    print(f"\nLoaded {len(br_samp.tiles)} Brueckenhof tiles")
    save_terrain_grid(br_samp, os.path.join(OUT_DIR, "brueckenhof_terrain_grid.json"), 3060.0, 3340.0, -3090.0, -2800.0, 2.0)
    br_bldgs = br_samp.extract_buildings(3090.0, 3310.0, -3060.0, -2830.0)
    br_roads, br_sigs = extract_roads_in_bbox(3090.0, 3310.0, -3060.0, -2830.0)
    br_rails = extract_rails_in_bbox(3090.0, 3310.0, -3060.0, -2830.0)
    br_extra = extract_stops_signs_addrs(3090.0, 3310.0, -3060.0, -2830.0)
    br_extra["signs"].extend(br_samp.extract_tile_signs(3090.0, 3310.0, -3060.0, -2830.0))
    print(f"[BR] Extracted {len(br_bldgs)} LoD2 buildings, {len(br_roads)} roads, {len(br_rails)} rail segs, {len(br_sigs)} signals, {len(br_extra['signs'])} signs, {len(br_extra['addrs'])} addrs")

    for b in br_bldgs:
        best_a = None; best_d = 18.0
        for a in br_extra["addrs"]:
            d = math.hypot(a["x"] - b["cx"], a["z"] - b["cz"])
            if d < best_d:
                best_d = d; best_a = a
        if best_a:
            b["addr"] = f"{best_a['s']} {best_a['h']}"
        if abs(b["cx"] - 3200) < 75 and abs(b["cz"] + 2948) < 75:
            print(f"  BR BLDG: {b.get('addr','?'):34s} @ ({b['cx']:7.1f},{b['cz']:7.1f}) {b['len']:4.1f}x{b['wid']:4.1f}m yaw={math.degrees(b['yaw']):6.1f} eave={b['eave_h']:4.1f} ridge={b['ridge_h']:3.1f} r_col={b['r_col']}")

    print("\n--- BRUECKENHOF SIGNS ---")
    for sg in br_extra["signs"]:
        if abs(sg["x"] - 3200) < 60 and abs(sg["z"] + 2948) < 60:
            print(" ", sg)

    with open(os.path.join(OUT_DIR, "brueckenhof_scene_data.json"), "w", encoding="utf-8") as f:
        json.dump({"buildings": br_bldgs, "roads": br_roads, "rails": br_rails, "signals": br_sigs, **br_extra}, f)

    draw_blueprint("Brueckenhof Crossing (Brueckenhofstr. / Hannah-Arendt-Str. / Untere Bornwiesenstr.)",
                   os.path.join(PREV_DIR, "blueprint_brueckenhof.png"),
                   3100.0, 3300.0, -3040.0, -2840.0, br_bldgs, br_roads, br_rails, br_extra, br_sigs)


if __name__ == "__main__":
    main()
