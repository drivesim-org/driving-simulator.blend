#!/usr/bin/env python3
"""
Extract 1:1 ground-truth DriveSim FSB terrain grids, road surface heights,
HVBG LoD2 building footprints/heights/orientations, exact rails.json.gz 3D polylines,
stops.json.gz platforms/poles, Esri satellite imagery, and Wikimedia Commons
architectural reference photos for Kassel Center Gaps (DriveSim 3.0.0):
  1. Am Stern Tram/Bus Hub
  2. Scheidemannplatz Hub
  3. Lutherplatz (Lutherkirchturm) & Staendeplatz Promenade
  4. GRIMMWELT Kassel & Weinberg Terraces
"""
import os
import sys
import json
import gzip
import math
import urllib.request
import urllib.parse
import numpy as np

NZ_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_niederzwehren_v300"
RATH_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_rathaus_v300"
for d in (NZ_DIR, RATH_DIR):
    if d not in sys.path:
        sys.path.insert(0, d)

import extract_niederzwehren_data as ext
import extract_rathaus_data as erath

OUT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_center_gaps_v300"
REF_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_center_gaps_refs"
PREV_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_center_gaps_preview"
for d in (OUT_DIR, REF_DIR, PREV_DIR):
    os.makedirs(d, exist_ok=True)

RAILS_PATH = "/home/user/.cache/drivesim-map/rails.json.gz"
STOPS_PATH = "/home/user/.cache/drivesim-map/stops.json.gz"


def fetch_url(url, out_path, timeout=18):
    if os.path.exists(out_path) and os.path.getsize(out_path) > 4000:
        return True
    try:
        req = urllib.request.Request(
            url,
            headers={"User-Agent": "DriveSimKasselArchScout/1.0 (https://openstreetmap.org)"},
        )
        with urllib.request.urlopen(req, timeout=timeout) as r:
            data = r.read()
        if len(data) > 2000:
            with open(out_path, "wb") as f:
                f.write(data)
            return True
    except Exception as e:
        print(f"  [WARN] fetch failed {os.path.basename(out_path)}: {e}", flush=True)
    return False


def fetch_wikimedia_photos():
    queries = [
        ("ref_am_stern_1.jpg",         "Kassel Am Stern Untere Koenigsstrasse"),
        ("ref_am_stern_2.jpg",         "Haltestelle Am Stern Kassel"),
        ("ref_scheidemannplatz_1.jpg", "Scheidemannplatz Kassel"),
        ("ref_scheidemannplatz_2.jpg", "Handwerkskammer Kassel Scheidemannplatz"),
        ("ref_lutherplatz_1.jpg",      "Lutherkirchturm Kassel Lutherplatz"),
        ("ref_lutherplatz_2.jpg",      "Lutherkirche Kassel Turm"),
        ("ref_staendeplatz_1.jpg",     "Staendeplatz Kassel"),
        ("ref_staendeplatz_2.jpg",     "Ständehaus Kassel Ständeplatz"),
        ("ref_grimmwelt_1.jpg",        "Grimmwelt Kassel"),
        ("ref_grimmwelt_2.jpg",        "GRIMMWELT Kassel Weinberg Terrassen"),
        ("ref_weinberg_kassel.jpg",    "Weinberg Kassel Weinbergstrasse"),
    ]
    for fname, q in queries:
        out_p = os.path.join(REF_DIR, fname)
        if os.path.exists(out_p) and os.path.getsize(out_p) > 4000:
            continue
        api = (
            "https://commons.wikimedia.org/w/api.php?action=query&generator=search"
            "&gsrnamespace=6&gsrlimit=8&prop=imageinfo&iiprop=url|mime|size&iiurlwidth=1280"
            "&format=json&gsrsearch=" + urllib.parse.quote(q)
        )
        try:
            req = urllib.request.Request(api, headers={"User-Agent": "DriveSimKasselArchScout/1.0"})
            res = json.loads(urllib.request.urlopen(req, timeout=14).read().decode("utf-8"))
            pages = list(res.get("query", {}).get("pages", {}).values())
            pages.sort(key=lambda p: p.get("index", 99))
            ok = False
            for pg in pages:
                ii = pg.get("imageinfo", [{}])[0]
                if "jpeg" not in ii.get("mime", "").lower():
                    continue
                if ii.get("width", 0) < 600:
                    continue
                u = ii.get("thumburl") or ii.get("url")
                if u and fetch_url(u, out_p):
                    print(f"  [REF] {fname:28s} <- {pg.get('title', '')[:64]} ({os.path.getsize(out_p)//1024} KB)", flush=True)
                    ok = True
                    break
            if not ok:
                print(f"  [REF] No suitable JPEG for {fname}", flush=True)
        except Exception as e:
            print(f"  [WARN] Wikimedia API error for {fname}: {e}", flush=True)


def fetch_esri_satellite():
    sectors = [
        # (filename, lon_min, lat_min, lon_max, lat_max)
        ("sat_am_stern.jpg",        "9.4982,51.3168,9.5034,51.3198"),
        ("sat_scheidemannplatz.jpg","9.4898,51.3145,9.4946,51.3176"),
        ("sat_lutherplatz.jpg",     "9.4942,51.3170,9.4998,51.3204"),
        ("sat_staendeplatz.jpg",    "9.4860,51.3128,9.4926,51.3162"),
        ("sat_grimmwelt.jpg",       "9.4878,51.3078,9.4922,51.3106"),
    ]
    for fname, bbox in sectors:
        url = (
            "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/export"
            f"?bbox={bbox}&bboxSR=4326&size=1280,1280&imageSR=4326&format=jpg&f=image"
        )
        if fetch_url(url, os.path.join(REF_DIR, fname)):
            print(f"  [SAT] {fname:28s} ({os.path.getsize(os.path.join(REF_DIR, fname))//1024} KB)", flush=True)


def build_surface_grid(samp, x0, x1, z0, z1, step=2.0, out_path=None):
    """Build exact terrain + FSB ground_pos road surface grid over [x0..x1, z0..z1]."""
    # Collect ground_pos triangles from all overlapping FSB tiles!
    tris_p0, tris_p1, tris_p2 = [], [], []
    for (ix, iz), t in samp.tiles.items():
        if t["x0"] + t["ts"] < x0 - 5 or t["x0"] > x1 + 5 or t["z0"] + t["ts"] < z0 - 5 or t["z0"] > z1 + 5:
            continue
        secs = t["secs"]
        if "ground_pos" not in secs or "ground_idx" not in secs:
            continue
        hdr, payload = t["hdr"], t["payload"]
        cx_t, cz_t, yBase = float(hdr["cx"]), float(hdr["cz"]), float(hdr["yBase"])
        g_raw = ext.decode_section(payload, secs["ground_pos"]).reshape((-1, 3)).astype(np.float64)
        g_idx = ext.decode_section(payload, secs["ground_idx"]).astype(np.int64).reshape((-1, 3))
        g_pts = np.column_stack([cx_t + g_raw[:, 0] * 0.02, yBase + g_raw[:, 1] * 0.01, cz_t + g_raw[:, 2] * 0.02])
        tp0, tp1, tp2 = g_pts[g_idx[:, 0]], g_pts[g_idx[:, 1]], g_pts[g_idx[:, 2]]
        tminx = np.minimum(np.minimum(tp0[:, 0], tp1[:, 0]), tp2[:, 0])
        tmaxx = np.maximum(np.maximum(tp0[:, 0], tp1[:, 0]), tp2[:, 0])
        tminz = np.minimum(np.minimum(tp0[:, 2], tp1[:, 2]), tp2[:, 2])
        tmaxz = np.maximum(np.maximum(tp0[:, 2], tp1[:, 2]), tp2[:, 2])
        cm = (tmaxx >= x0 - 2) & (tminx <= x1 + 2) & (tmaxz >= z0 - 2) & (tminz <= z1 + 2)
        if np.any(cm):
            tris_p0.append(tp0[cm])
            tris_p1.append(tp1[cm])
            tris_p2.append(tp2[cm])

    if tris_p0:
        cp0 = np.vstack(tris_p0)
        cp1 = np.vstack(tris_p1)
        cp2 = np.vstack(tris_p2)
        cminx = np.minimum(np.minimum(cp0[:, 0], cp1[:, 0]), cp2[:, 0])
        cmaxx = np.maximum(np.maximum(cp0[:, 0], cp1[:, 0]), cp2[:, 0])
        cminz = np.minimum(np.minimum(cp0[:, 2], cp1[:, 2]), cp2[:, 2])
        cmaxz = np.maximum(np.maximum(cp0[:, 2], cp1[:, 2]), cp2[:, 2])
    else:
        cp0 = cp1 = cp2 = cminx = cmaxx = cminz = cmaxz = np.empty((0,))

    def sample_ground_mesh(qx, qz):
        if len(cminx) == 0:
            return None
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

    nx = int(round((x1 - x0) / step)) + 1
    nz = int(round((z1 - z0) / step)) + 1
    hgt_grid, surf_grid, has_road_grid = [], [], []
    for iz in range(nz):
        wz = z0 + iz * step
        h_row, s_row, r_row = [], [], []
        for ix in range(nx):
            wx = x0 + ix * step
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

    grid_obj = {
        "x0": x0, "z0": z0, "step": step, "nx": nx, "nz": nz,
        "grid": hgt_grid, "surf": surf_grid, "has_road": has_road_grid,
    }
    if out_path:
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(grid_obj, f)
        print(f"  [GRID] {os.path.basename(out_path):28s} ({nx}x{nz} @ {step}m) -> {os.path.getsize(out_path)//1024} KB", flush=True)
    return grid_obj


def extract_rails_3d(x0, x1, z0, z1):
    with gzip.open(RAILS_PATH, "rt", encoding="utf-8") as f:
        rails_raw = json.load(f)["rails"]
    rail_runs = []
    for r_idx, r in enumerate(rails_raw):
        p = r.get("p", [])
        if len(p) < 6:
            continue
        pts = [[float(p[j]), float(p[j + 1]), float(p[j + 2])] for j in range(0, len(p), 3)]
        runs = erath.clip_polyline_3d(pts, x0, x1, z0, z1)
        for run in runs:
            tot_l = sum(math.hypot(run[k + 1][0] - run[k][0], run[k + 1][2] - run[k][2]) for k in range(len(run) - 1))
            if tot_l < 0.25:
                continue
            rail_runs.append({
                "id": r_idx,
                "pts": [[round(v[0], 3), round(v[1], 3), round(v[2], 3)] for v in run],
                "len": round(tot_l, 2),
                "stops": r.get("sn", []),
            })
    return rail_runs


def extract_platforms_in_bbox(x0, x1, z0, z1):
    with gzip.open(STOPS_PATH, "rt", encoding="utf-8") as f:
        st = json.load(f)
    places = st["places"]
    poles = st["poles"]
    platforms = st["platforms"]
    out_plats = []
    for pl in platforms:
        pts_flat = pl[3]
        poly = [[pts_flat[i], pts_flat[i + 1]] for i in range(0, len(pts_flat), 2)]
        if not poly:
            continue
        cx = sum(p[0] for p in poly) / len(poly)
        cz = sum(p[1] for p in poly) / len(poly)
        if x0 <= cx <= x1 and z0 <= cz <= z1:
            pname = places[pl[0]][0] if 0 <= pl[0] < len(places) else "?"
            out_plats.append({
                "place_id": pl[0],
                "name": pname,
                "flags": pl[1],
                "cx": round(cx, 2),
                "cz": round(cz, 2),
                "poly": [[round(p[0], 2), round(p[1], 2)] for p in poly],
            })
    out_poles = []
    for po in poles:
        if x0 <= po[1] <= x1 and z0 <= po[2] <= z1:
            pname = places[po[0]][0] if 0 <= po[0] < len(places) else "?"
            out_poles.append({
                "place_id": po[0],
                "name": pname,
                "x": round(po[1], 2),
                "z": round(po[2], 2),
                "flags": po[3],
            })
    return out_plats, out_poles


def main():
    # FSB tiles covering central Kassel X=[5900..7150], Z=[-7560..-6180]
    tiles = [(ix, iz) for ix in range(410, 417) for iz in range(382, 390)]
    samp = ext.TerrainSampler(tiles)
    print(f"[GAPS] Loaded {len(samp.tiles)} FSB tiles", flush=True)

    # 1. Exact terrain+road surface grids for each of the 4 hubs!
    build_surface_grid(samp, 6750.0, 7040.0, -7460.0, -7210.0, step=1.5,
                       out_path=os.path.join(OUT_DIR, "grid_am_stern.json"))
    build_surface_grid(samp, 6160.0, 6380.0, -7250.0, -6970.0, step=1.5,
                       out_path=os.path.join(OUT_DIR, "grid_scheidemannplatz.json"))
    build_surface_grid(samp, 6460.0, 6780.0, -7540.0, -7240.0, step=1.5,
                       out_path=os.path.join(OUT_DIR, "grid_lutherplatz.json"))
    build_surface_grid(samp, 5920.0, 6280.0, -7040.0, -6740.0, step=1.5,
                       out_path=os.path.join(OUT_DIR, "grid_staendeplatz.json"))
    build_surface_grid(samp, 6030.0, 6260.0, -6420.0, -6190.0, step=1.5,
                       out_path=os.path.join(OUT_DIR, "grid_grimmwelt.json"))

    # 2. Extract ALL HVBG LoD2 buildings, roads, rails, stops, signs, addresses across the 4 hubs!
    d_box = (5900.0, 7060.0, -7560.0, -6180.0)
    bldgs = samp.extract_buildings(*d_box)
    roads, sigs = ext.extract_roads_in_bbox(*d_box)
    rails_2d = ext.extract_rails_in_bbox(*d_box)
    extra = ext.extract_stops_signs_addrs(*d_box)
    extra["signs"].extend(samp.extract_tile_signs(*d_box))

    for b in bldgs:
        best_a, best_d = None, 22.0
        for a in extra["addrs"]:
            d = math.hypot(a["x"] - b["cx"], a["z"] - b["cz"])
            if d < best_d:
                best_d = d
                best_a = a
        if best_a:
            b["addr"] = f"{best_a['s']} {best_a['h']}"

    print(f"[GAPS] Extracted {len(bldgs)} HVBG LoD2 buildings, {len(roads)} roads, {len(rails_2d)} 2D rail segs, "
          f"{len(extra['addrs'])} addrs", flush=True)

    sectors = {
        "am_stern":         (6765.0, 7020.0, -7445.0, -7225.0),
        "scheidemannplatz": (6180.0, 6355.0, -7225.0, -6990.0),
        "lutherplatz":      (6485.0, 6755.0, -7520.0, -7265.0),
        "staendeplatz":     (5945.0, 6250.0, -7015.0, -6760.0),
        "grimmwelt":        (6045.0, 6245.0, -6400.0, -6210.0),
    }

    scene_data = {}
    for sname, (x0, x1, z0, z1) in sectors.items():
        sub_b = [b for b in bldgs if x0 <= b["cx"] <= x1 and z0 <= b["cz"] <= z1]
        sub_r3d = extract_rails_3d(x0, x1, z0, z1)
        sub_plats, sub_poles = extract_platforms_in_bbox(x0, x1, z0, z1)
        scene_data[sname] = {
            "bbox": [x0, x1, z0, z1],
            "buildings": sub_b,
            "rails_3d": sub_r3d,
            "platforms": sub_plats,
            "poles": sub_poles,
        }
        print(f"\n=== SECTOR {sname.upper()} [{x0}..{x1}, {z0}..{z1}] ===", flush=True)
        print(f"  Buildings: {len(sub_b)} | 3D Rail runs: {len(sub_r3d)} | Platforms: {len(sub_plats)} | Poles: {len(sub_poles)}", flush=True)
        for i, b in enumerate(sorted(sub_b, key=lambda v: -(v["len"] * v["wid"]))[:25]):
            print(f"    B{i:2d} | {b.get('addr', '?'):30s} | ({b['cx']:7.1f},{b['cz']:8.1f}) | "
                  f"{b['len']:5.1f}x{b['wid']:4.1f}m | yaw={math.degrees(b['yaw']):6.1f} | "
                  f"eave={b['eave_h']:4.1f} ridge={b['ridge_h']:4.1f} | H={b['ymax']-b['ymin']:4.1f}m", flush=True)
        tall = [b for b in sub_b if (b["ymax"] - b["ymin"]) >= 22.0]
        if tall:
            print("    -- TALL (>=22m) --", flush=True)
            for b in sorted(tall, key=lambda v: -(v["ymax"] - v["ymin"])):
                print(f"    TALL | {b.get('addr', '?'):30s} | ({b['cx']:7.1f},{b['cz']:8.1f}) | "
                      f"{b['len']:5.1f}x{b['wid']:4.1f}m | H={b['ymax']-b['ymin']:5.1f}m | yaw={math.degrees(b['yaw']):6.1f}", flush=True)
        for pl in sub_plats:
            print(f"    PLAT | {pl['name']:24s} | ctr=({pl['cx']:.1f},{pl['cz']:.1f}) | n={len(pl['poly'])}", flush=True)
        for po in sub_poles:
            print(f"    POLE | {po['name']:24s} | ({po['x']:.1f},{po['z']:.1f}) flags={po['flags']}", flush=True)

        # Render annotated blueprint PNG!
        ext.draw_blueprint(
            f"Kassel Center Gap: {sname}",
            os.path.join(REF_DIR, f"blueprint_{sname}.png"),
            x0, x1, z0, z1, bldgs, roads, rails_2d, extra, sigs
        )

    with open(os.path.join(OUT_DIR, "center_gaps_scene_data.json"), "w", encoding="utf-8") as f:
        json.dump(scene_data, f)
    print("\n[GAPS] Saved center_gaps_scene_data.json", flush=True)

    print("\n[GAPS] Fetching Esri World Imagery satellite tiles & Wikimedia Commons photos...", flush=True)
    fetch_esri_satellite()
    fetch_wikimedia_photos()
    print("[GAPS] Extraction complete!", flush=True)


if __name__ == "__main__":
    main()
