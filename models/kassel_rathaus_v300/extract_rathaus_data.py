#!/usr/bin/env python3
"""
Extract 1:1 ground-truth DriveSim FSB terrain (1 m grid), FSB road surface heights,
exact rails.json.gz 3D polylines, stops.json.gz platforms/poles, and live OpenStreetMap
building/monument/shop footprints for Kassel Rathaus & Tram Junction (DriveSim 3.0.0).
"""
import os
import sys
import json
import gzip
import math
import numpy as np

NZ_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_niederzwehren_v300"
if NZ_DIR not in sys.path:
    sys.path.insert(0, NZ_DIR)
import extract_niederzwehren_data as ext

OUT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_rathaus_v300"
OSM_PATH = "/home/user/.gemini/antigravity/brain/cf9dee6c-fd47-47b2-a933-ce672eab9e0f/osm_rathaus.json"
RAILS_PATH = "/home/user/.cache/drivesim-map/rails.json.gz"
STOPS_PATH = "/home/user/.cache/drivesim-map/stops.json.gz"
os.makedirs(OUT_DIR, exist_ok=True)


def wgs84_to_utm32(lat_deg: float, lon_deg: float):
    a = 6378137.0
    f = 1.0 / 298.257223563
    e2 = f * (2.0 - f)
    ep2 = e2 / (1.0 - e2)
    k0 = 0.9996
    lat = math.radians(lat_deg)
    lon = math.radians(lon_deg)
    lon0 = math.radians(9.0)
    N = a / math.sqrt(1.0 - e2 * math.sin(lat) ** 2)
    T = math.tan(lat) ** 2
    C = ep2 * math.cos(lat) ** 2
    A = math.cos(lat) * (lon - lon0)
    M = a * (
        (1.0 - e2 / 4.0 - 3.0 * e2 ** 2 / 64.0 - 5.0 * e2 ** 3 / 256.0) * lat
        - (3.0 * e2 / 8.0 + 3.0 * e2 ** 2 / 32.0 + 45.0 * e2 ** 3 / 1024.0) * math.sin(2.0 * lat)
        + (15.0 * e2 ** 2 / 256.0 + 45.0 * e2 ** 3 / 1024.0) * math.sin(4.0 * lat)
        - (35.0 * e2 ** 3 / 3072.0) * math.sin(6.0 * lat)
    )
    E = 500000.0 + k0 * N * (
        A
        + (1.0 - T + C) * A ** 3 / 6.0
        + (5.0 - 18.0 * T + T ** 2 + 72.0 * C - 58.0 * ep2) * A ** 5 / 120.0
    )
    North = k0 * (
        M
        + N * math.tan(lat) * (
            A ** 2 / 2.0
            + (5.0 - T + 9.0 * C + 4.0 * C ** 2) * A ** 4 / 24.0
            + (61.0 - 58.0 * T + T ** 2 + 600.0 * C - 330.0 * ep2) * A ** 6 / 720.0
        )
    )
    return E, North


def ll_to_xz(lat: float, lon: float):
    E, N = wgs84_to_utm32(lat, lon)
    return round(E - 528000.0, 3), round(-(N - 5678000.0), 3)


def clip_polyline_3d(pts, x0, x1, z0, z1):
    """Clip a 3D polyline [[x,y,z], ...] to an XZ bounding box, interpolating boundary crossings."""
    def inside(p):
        return x0 <= p[0] <= x1 and z0 <= p[2] <= z1

    runs = []
    cur = []
    for i in range(len(pts)):
        p = pts[i]
        if inside(p):
            if not cur and i > 0 and not inside(pts[i - 1]):
                # Interpolate entry point on bbox edge
                q = clip_seg_end(pts[i - 1], p, x0, x1, z0, z1)
                if q is not None:
                    cur.append(q)
            cur.append(p)
        else:
            if cur:
                q = clip_seg_end(pts[i - 1], p, x0, x1, z0, z1)
                if q is not None:
                    cur.append(q)
                if len(cur) >= 2:
                    runs.append(cur)
                cur = []
            elif i > 0:
                # Check if segment crosses bbox entirely
                seg = liang_barsky_3d(pts[i - 1], p, x0, x1, z0, z1)
                if seg is not None:
                    runs.append(seg)
    if len(cur) >= 2:
        runs.append(cur)
    return runs


def liang_barsky_3d(a, b, x0, x1, z0, z1):
    dx = b[0] - a[0]
    dz = b[2] - a[2]
    t0, t1 = 0.0, 1.0
    for p, q in ((-dx, a[0] - x0), (dx, x1 - a[0]), (-dz, a[2] - z0), (dz, z1 - a[2])):
        if abs(p) < 1e-12:
            if q < 0:
                return None
        else:
            r = q / p
            if p < 0:
                if r > t1:
                    return None
                if r > t0:
                    t0 = r
            else:
                if r < t0:
                    return None
                if r < t1:
                    t1 = r
    if t1 <= t0 + 1e-6:
        return None
    p0 = [a[0] + t0 * dx, a[1] + t0 * (b[1] - a[1]), a[2] + t0 * dz]
    p1 = [a[0] + t1 * dx, a[1] + t1 * (b[1] - a[1]), a[2] + t1 * dz]
    return [p0, p1]


def clip_seg_end(a, b, x0, x1, z0, z1):
    seg = liang_barsky_3d(a, b, x0, x1, z0, z1)
    if seg is None:
        return None
    # Return whichever endpoint lies on the boundary (different from inside point)
    if x0 <= a[0] <= x1 and z0 <= a[2] <= z1:
        return seg[1]
    return seg[0]


def main():
    # 1. Exact 1 m FSB terrain grid + exact FSB ground_pos road surface sampler from tile (412, 386)
    samp = ext.TerrainSampler([(412, 386), (412, 385), (413, 386)])
    hdr, payload, secs = ext.read_fsb_tile(412, 386)
    cx_t, cz_t, yBase = float(hdr["cx"]), float(hdr["cz"]), float(hdr["yBase"])

    g_raw = ext.decode_section(payload, secs["ground_pos"]).reshape((-1, 3)).astype(np.float64)
    g_idx = ext.decode_section(payload, secs["ground_idx"]).astype(np.int64).reshape((-1, 3))
    g_pts = np.column_stack([cx_t + g_raw[:, 0] * 0.02, yBase + g_raw[:, 1] * 0.01, cz_t + g_raw[:, 2] * 0.02])

    tp0, tp1, tp2 = g_pts[g_idx[:, 0]], g_pts[g_idx[:, 1]], g_pts[g_idx[:, 2]]
    tminx = np.minimum(np.minimum(tp0[:, 0], tp1[:, 0]), tp2[:, 0])
    tmaxx = np.maximum(np.maximum(tp0[:, 0], tp1[:, 0]), tp2[:, 0])
    tminz = np.minimum(np.minimum(tp0[:, 2], tp1[:, 2]), tp2[:, 2])
    tmaxz = np.maximum(np.maximum(tp0[:, 2], tp1[:, 2]), tp2[:, 2])
    cm = (tmaxx >= 6155.0) & (tminx <= 6455.0) & (tmaxz >= -6785.0) & (tminz <= -6540.0)
    cp0, cp1, cp2 = tp0[cm], tp1[cm], tp2[cm]
    cminx, cmaxx, cminz, cmaxz = tminx[cm], tmaxx[cm], tminz[cm], tmaxz[cm]

    def sample_ground_mesh(qx: float, qz: float):
        cand = np.where((cminx <= qx) & (cmaxx >= qx) & (cminz <= qz) & (cmaxz >= qz))[0]
        best_y = None
        for ci in cand:
            ax, ay, az = cp0[ci]
            bx, by, bz = cp1[ci]
            cx_, cy_, cz_ = cp2[ci]
            det = (bz - cz_) * (ax - cx_) + (cx_ - bx) * (az - cz_)
            if abs(det) < 1e-9:
                continue
            w1 = ((bz - cz_) * (qx - cx_) + (cx_ - bx) * (qz - cz_)) / det
            w2 = ((cz_ - az) * (qx - cx_) + (ax - cx_) * (qz - cz_)) / det
            w3 = 1.0 - w1 - w2
            if w1 >= -1e-4 and w2 >= -1e-4 and w3 >= -1e-4:
                y = w1 * ay + w2 * by + w3 * cy_
                if best_y is None or y > best_y:
                    best_y = float(y)
        return best_y

    # Save 1 m grid for BOTH hgt terrain AND road surface (max(hgt, ground_mesh))!
    gx0, gz0, step = 6150.0, -6780.0, 1.0
    nx, nz = 311, 241  # x=[6150..6460], z=[-6780..-6540]
    hgt_grid = []
    surf_grid = []
    has_road_grid = []
    for iz in range(nz):
        wz = gz0 + iz * step
        h_row = []
        s_row = []
        r_row = []
        for ix in range(nx):
            wx = gx0 + ix * step
            hy = samp.height_at(wx, wz)
            gy = sample_ground_mesh(wx, wz)
            h_row.append(round(hy, 3))
            if gy is not None:
                s_row.append(round(max(hy, gy), 3))
                r_row.append(1)
            else:
                s_row.append(round(hy, 3))
                r_row.append(0)
        hgt_grid.append(h_row)
        surf_grid.append(s_row)
        has_road_grid.append(r_row)

    grid_path = os.path.join(OUT_DIR, "grid_rathaus_1m.json")
    with open(grid_path, "w", encoding="utf-8") as f:
        json.dump({
            "x0": gx0, "z0": gz0, "step": step, "nx": nx, "nz": nz,
            "grid": hgt_grid, "surf": surf_grid, "has_road": has_road_grid
        }, f)
    print(f"[DATA] Saved 1m terrain+road grid ({nx}x{nz}) -> {grid_path}")

    # 2. Extract exact rails.json.gz 3D polylines inside our custom grooved tram corridor!
    # Corridor covers:
    #   - Haltestelle Rathaus/Fuenffensterstrasse NW to (6182, -6715)
    #   - Entire Obere Koenigsstrasse x Fuenffensterstrasse Grand Union junction
    #   - SW Obere Koenigsstrasse approach to (6222, -6592)
    #   - SE Fuenffensterstrasse approach to (6302, -6592)
    #   - Haltestelle Rathaus NE on Obere Koenigsstrasse to (6368, -6732)
    RX0, RX1, RZ0, RZ1 = 6178.0, 6372.0, -6732.0, -6588.0
    with gzip.open(RAILS_PATH, "rt", encoding="utf-8") as f:
        rails_raw = json.load(f)["rails"]

    rail_runs = []
    clear_struct_boxes = []
    for r_idx, r in enumerate(rails_raw):
        p = r.get("p", [])
        if len(p) < 6:
            continue
        pts = [[float(p[j]), float(p[j + 1]), float(p[j + 2])] for j in range(0, len(p), 3)]
        runs = clip_polyline_3d(pts, RX0, RX1, RZ0, RZ1)
        for run in runs:
            # Skip short stubs < 0.25 m
            tot_l = sum(math.hypot(run[k + 1][0] - run[k][0], run[k + 1][2] - run[k][2]) for k in range(len(run) - 1))
            if tot_l < 0.25:
                continue
            rail_runs.append({
                "id": r_idx,
                "pts": [[round(v[0], 3), round(v[1], 3), round(v[2], 3)] for v in run],
                "len": round(tot_l, 2),
                "stops": r.get("sn", []),
            })
            # Build surgical clearStruct sub-boxes along each segment (~6 m chunks, +-1.45 m wide)
            for k in range(len(run) - 1):
                a, b = run[k], run[k + 1]
                sl = math.hypot(b[0] - a[0], b[2] - a[2])
                nsub = max(1, int(math.ceil(sl / 6.0)))
                for s in range(nsub):
                    t0, t1 = s / nsub, (s + 1) / nsub
                    ax = a[0] + (b[0] - a[0]) * t0
                    ay = a[1] + (b[1] - a[1]) * t0
                    az = a[2] + (b[2] - a[2]) * t0
                    bx = a[0] + (b[0] - a[0]) * t1
                    by = a[1] + (b[1] - a[1]) * t1
                    bz = a[2] + (b[2] - a[2]) * t1
                    pad = 1.45
                    clear_struct_boxes.append({
                        "minX": round(min(ax, bx) - pad, 2),
                        "maxX": round(max(ax, bx) + pad, 2),
                        "minZ": round(min(az, bz) - pad, 2),
                        "maxZ": round(max(az, bz) + pad, 2),
                        "minY": round(min(ay, by) - 0.55, 2),
                        "maxY": round(max(ay, by) + 0.55, 2),
                    })

    # Merge closely overlapping clearStruct boxes into compact surgical set (~25-45 boxes)
    def merge_boxes(boxes, max_span=14.0):
        out = []
        for b in boxes:
            merged = False
            for o in out:
                nx0 = min(o["minX"], b["minX"])
                nx1 = max(o["maxX"], b["maxX"])
                nz0 = min(o["minZ"], b["minZ"])
                nz1 = max(o["maxZ"], b["maxZ"])
                if (nx1 - nx0) <= max_span and (nz1 - nz0) <= max_span:
                    # Only merge if boxes actually touch/overlap within 1.5 m
                    if (b["minX"] <= o["maxX"] + 1.5 and b["maxX"] >= o["minX"] - 1.5 and
                        b["minZ"] <= o["maxZ"] + 1.5 and b["maxZ"] >= o["minZ"] - 1.5):
                        o["minX"], o["maxX"] = nx0, nx1
                        o["minZ"], o["maxZ"] = nz0, nz1
                        o["minY"] = min(o["minY"], b["minY"])
                        o["maxY"] = max(o["maxY"], b["maxY"])
                        merged = True
                        break
            if not merged:
                out.append(dict(b))
        return out

    merged_struct = merge_boxes(clear_struct_boxes, max_span=14.0)
    merged_struct = merge_boxes(merged_struct, max_span=16.0)
    print(f"[DATA] Extracted {len(rail_runs)} rail polylines, {len(merged_struct)} surgical clearStruct boxes")

    # 3. Parse live OSM footprints for Rathaus, platforms, monuments, and surrounding buildings!
    with open(OSM_PATH, "r", encoding="utf-8") as f:
        osm = json.load(f)
    nodes = {}
    ways = {}
    for el in osm["elements"]:
        if el["type"] == "node":
            el["x"], el["z"] = ll_to_xz(el["lat"], el["lon"])
            nodes[el["id"]] = el
        elif el["type"] == "way":
            ways[el["id"]] = el

    def way_poly(wid):
        w = ways.get(wid)
        if not w:
            return []
        pts = [[nodes[nid]["x"], nodes[nid]["z"]] for nid in w.get("nodes", []) if nid in nodes]
        if len(pts) >= 2 and pts[0] == pts[-1]:
            pts = pts[:-1]
        return pts

    # Specific verified surrounding OSM ways around Obere Koenigsstrasse, Fuenffensterstrasse & Wilhelmsstrasse
    SURROUNDING_WAYS = {
        # NW side of Obere Koenigsstrasse (facing Rathaus!)
        "ok7_corner":       38713297,
        "ok9_backfactory":  38713298,
        "ok11_euroshop":    144454617,
        "ok13_woolworth":   144454618,
        "ok15_rossmann":    144454619,
        "ok17_dm":          144454620,
        "ok19_24colours":   144454621,
        "ok21_engel_apo":   144449006,
        "wilh10_corner":    144449002,
        # NW side of Fuenffensterstrasse (behind Haltestelle Rathaus/Fuenffensterstrasse!)
        "ff9a_assko":       144133012,
        "ff9_1010":         144133011,
        "ff7_anadolu":      144133010,
        # SW corner of tram junction (Victoria-Haus / Stadtbibliothek + neighbors)
        "ok3_victoria":     126139324,
        "ok3_victoria_low": 1120727068,
        "ok1_tietje":       266717774,
        # South corner of tram junction (Eckstein + annex + Hotel Hessenland)
        "ok4_eckstein":     38159232,
        "ok4_annex":        667249825,
        "ok2_hessenland":   38159233,
        # NE corner across Wilhelmsstrasse (facing Rathaus NE wing)
        "ok10_telekom":     123722211,
        "ok12_footlocker":  144310507,
        "ok14_neusehland":  144310508,
        "wilh27_juwelier":  123722210,
        "wilh29_hotel":     123722212,
        "okarl13_corner":   56323447,
    }
    # Also find Fuenffensterstrasse 8, 10, 12, 14 and Luftmessstation by bbox/tags
    for wid, w in ways.items():
        tags = w.get("tags", {})
        if tags.get("addr:street") == "Fünffensterstraße" and tags.get("addr:housenumber") in ("8", "10", "12", "14"):
            SURROUNDING_WAYS[f"ff{tags['addr:housenumber']}_sw"] = wid
        if "Luftmess" in str(tags):
            SURROUNDING_WAYS["luftmessstation"] = wid

    surr_data = {}
    for k, wid in SURROUNDING_WAYS.items():
        pts = way_poly(wid)
        if not pts:
            print(f"  [WARN] Missing way {k} ({wid})")
            continue
        tags = ways[wid].get("tags", {})
        xs = [p[0] for p in pts]
        zs = [p[1] for p in pts]
        surr_data[k] = {
            "wid": wid,
            "poly": pts,
            "bbox": [round(min(xs), 2), round(max(xs), 2), round(min(zs), 2), round(max(zs), 2)],
            "tags": tags,
        }
    print(f"[DATA] Extracted {len(surr_data)} verified surrounding OSM building footprints")

    # Platforms & special structures
    platforms = {}
    for k, wid in [
        ("rathaus_sw", 824463403),
        ("rathaus_ne", 824463404),
        ("fuenff_ne",  290825873),
        ("fuenff_sw",  290825874),
    ]:
        platforms[k] = way_poly(wid)

    # Switches & crossings from OSM
    switches = []
    crossings = []
    for nid, n in nodes.items():
        t = n.get("tags", {})
        x, z = n["x"], n["z"]
        if not (RX0 <= x <= RX1 and RZ0 <= z <= RZ1):
            continue
        if t.get("railway") == "switch":
            switches.append({"x": x, "z": z, "ref": t.get("ref", ""), "electric": t.get("railway:switch:electric", "")})
        elif t.get("railway") == "railway_crossing":
            crossings.append({"x": x, "z": z})

    scene_data = {
        "rathaus_historic_poly": way_poly(49937642),
        "rathaus_rear_poly": way_poly(272258911),
        "rathaus_courtyard_ne": way_poly(272258912),
        "rathaus_courtyard_sw": way_poly(272258913),
        "kiosk_poly": way_poly(368057403),
        "platforms": platforms,
        "surroundings": surr_data,
        "rails": rail_runs,
        "switches": switches,
        "crossings": crossings,
        "clear_struct_boxes": merged_struct,
        "pois": {
            "aschrottbrunnen": [6313.4, -6649.3],
            "henschelbrunnen": [6348.8, -6684.8],
            "freitreppe_top":  [6337.73, -6659.29],
            "freitreppe_mid":  [6332.4, -6665.0],
            "freitreppe_bot":  [6326.6, -6671.2],
            "kiosk_ctr":       [6299.2, -6651.9],
            "nextbike_7041":   [6387.9, -6700.6],
            "postbox_wilh":    [6379.8, -6704.7],
            "stop_rathaus_pt": [6320.0, -6685.3],
            "stop_fuenff_pt":  [6220.5, -6674.8],
        },
    }
    out_json = os.path.join(OUT_DIR, "rathaus_scene_data.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(scene_data, f, indent=1)
    print(f"[DATA] Wrote {out_json} ({os.path.getsize(out_json)//1024} KB)")
    print(f"[DATA] Switches={len(switches)}, Crossings={len(crossings)}")


if __name__ == "__main__":
    main()
