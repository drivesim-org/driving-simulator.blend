#!/usr/bin/env python3
"""
Extract exact 1m DGM1 terrain + FSB road surface grid (`grid_tuev_1m.json`)
and exact OSM building footprints / road centerlines (`tuev_scene_data.json`)
for TUEV Hessen Kassel (Raiffeisenstrasse 20 & Knorrstrasse 36, DriveSim 3.0.0).
"""
import os
import sys
import json
import math
import xml.etree.ElementTree as ET
import numpy as np

NZ_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_niederzwehren_v300"
if NZ_DIR not in sys.path:
    sys.path.insert(0, NZ_DIR)
import extract_niederzwehren_data as ext

OUT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_tuev_v300"
OSM_XML = "/tmp/tuev_kassel_osm.xml"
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


def main():
    # 1. Exact 1m FSB terrain + road mesh grid across x=[5280..5530], z=[-4555..-4300]
    tile_keys = [(410, 391), (410, 390), (411, 391), (411, 390)]
    samp = ext.TerrainSampler(tile_keys)

    # Gather all ground_pos triangles inside our bbox across all 4 tiles
    p0_list, p1_list, p2_list = [], [], []
    gx0, gz0, step = 5280.0, -4555.0, 1.0
    nx, nz = 251, 256  # x=[5280..5530], z=[-4555..-4300]
    gx1, gz1 = gx0 + (nx - 1) * step, gz0 + (nz - 1) * step

    for ix, iz in tile_keys:
        res = ext.read_fsb_tile(ix, iz)
        if not res:
            continue
        hdr, payload, secs = res
        if "ground_pos" not in secs or "ground_idx" not in secs:
            continue
        cx_t, cz_t, yBase = float(hdr["cx"]), float(hdr["cz"]), float(hdr["yBase"])
        g_raw = ext.decode_section(payload, secs["ground_pos"]).reshape((-1, 3)).astype(np.float64)
        g_idx = ext.decode_section(payload, secs["ground_idx"]).astype(np.int64).reshape((-1, 3))
        g_pts = np.column_stack([
            cx_t + g_raw[:, 0] * 0.02,
            yBase + g_raw[:, 1] * 0.01,
            cz_t + g_raw[:, 2] * 0.02,
        ])
        tp0, tp1, tp2 = g_pts[g_idx[:, 0]], g_pts[g_idx[:, 1]], g_pts[g_idx[:, 2]]
        cm = (
            (np.maximum(np.maximum(tp0[:, 0], tp1[:, 0]), tp2[:, 0]) >= gx0 - 2.0)
            & (np.minimum(np.minimum(tp0[:, 0], tp1[:, 0]), tp2[:, 0]) <= gx1 + 2.0)
            & (np.maximum(np.maximum(tp0[:, 2], tp1[:, 2]), tp2[:, 2]) >= gz0 - 2.0)
            & (np.minimum(np.minimum(tp0[:, 2], tp1[:, 2]), tp2[:, 2]) <= gz1 + 2.0)
        )
        if np.any(cm):
            p0_list.append(tp0[cm])
            p1_list.append(tp1[cm])
            p2_list.append(tp2[cm])

    cp0 = np.vstack(p0_list)
    cp1 = np.vstack(p1_list)
    cp2 = np.vstack(p2_list)
    cminx = np.minimum(np.minimum(cp0[:, 0], cp1[:, 0]), cp2[:, 0])
    cmaxx = np.maximum(np.maximum(cp0[:, 0], cp1[:, 0]), cp2[:, 0])
    cminz = np.minimum(np.minimum(cp0[:, 2], cp1[:, 2]), cp2[:, 2])
    cmaxz = np.maximum(np.maximum(cp0[:, 2], cp1[:, 2]), cp2[:, 2])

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

    hgt_grid, surf_grid, has_road_grid = [], [], []
    for iz in range(nz):
        wz = gz0 + iz * step
        h_row, s_row, r_row = [], [], []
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

    grid_path = os.path.join(OUT_DIR, "grid_tuev_1m.json")
    with open(grid_path, "w", encoding="utf-8") as f:
        json.dump({
            "x0": gx0, "z0": gz0, "step": step, "nx": nx, "nz": nz,
            "grid": hgt_grid, "surf": surf_grid, "has_road": has_road_grid,
        }, f)
    print(f"[DATA] Saved 1m terrain+road grid ({nx}x{nz}) -> {grid_path}")

    # 2. Extract exact OSM footprints for our 6 TUEV buildings + neighbor context + roads
    tree = ET.parse(OSM_XML)
    root = tree.getroot()
    nodes = {int(n.attrib["id"]): (float(n.attrib["lat"]), float(n.attrib["lon"])) for n in root.findall("node")}

    target_buildings = {
        "pruefhalle": 229225686,
        "reception": 229225684,
        "knorr36_tower": 229225691,
        "emv_messhalle": 229225682,
        "parkdeck": 514085891,
        "knorr36_annex": 1221064671,
    }
    neighbor_ids = {
        "timberjacks": 686220391,
        "juh_rettungswache": 1221064672,
        "knorr38_apt": 229225685,
        "thw_kassel": 187872163,
        "hotel_parklon": 715524414,
        "hotel_annex_1": 1355036479,
        "hotel_annex_2": 1300290742,
        "hotel_annex_3": 798749761,
        "druckerei_jaeger": 229225690,
        "knorr34_office": 218271612,
        "ford_koenig": 1346394223,
    }
    road_ids = [22776016, 22776017, 59013403, 59013382, 229225674, 1355036471, 1355036472, 1355036480, 804262052, 22776019]

    ways_by_id = {}
    for w in root.findall("way"):
        wid = int(w.attrib["id"])
        nds = [int(nd.attrib["ref"]) for nd in w.findall("nd")]
        tags = {t.attrib["k"]: t.attrib["v"] for t in w.findall("tag")}
        pts = [list(ll_to_xz(*nodes[r])) for r in nds if r in nodes]
        ways_by_id[wid] = {"id": wid, "pts": pts, "tags": tags}

    def pack_poly(wid):
        w = ways_by_id[wid]
        pts = w["pts"]
        if len(pts) > 2 and pts[0] == pts[-1]:
            pts = pts[:-1]
        xs = [p[0] for p in pts]
        zs = [p[1] for p in pts]
        hs = [round(samp.height_at(p[0], p[1]), 3) for p in pts]
        return {
            "osm_id": wid,
            "pts": pts,
            "cx": round(sum(xs) / len(xs), 3),
            "cz": round(sum(zs) / len(zs), 3),
            "bbox": [round(min(xs), 3), round(max(xs), 3), round(min(zs), 3), round(max(zs), 3)],
            "h_min": min(hs),
            "h_max": max(hs),
            "h_mean": round(sum(hs) / len(hs), 3),
            "tags": w["tags"],
        }

    scene_data = {
        "anchor": {"x": 5395.0, "z": -4415.0, "y": round(samp.height_at(5395.0, -4415.0), 3)},
        "tuev_buildings": {k: pack_poly(wid) for k, wid in target_buildings.items() if wid in ways_by_id},
        "neighbors": {k: pack_poly(wid) for k, wid in neighbor_ids.items() if wid in ways_by_id},
        "roads": {str(wid): ways_by_id[wid] for wid in road_ids if wid in ways_by_id},
        "mast_node": list(ll_to_xz(*nodes[4518547753])) if 4518547753 in nodes else None,
        "tuev_parcel": pack_poly(1225271520) if 1225271520 in ways_by_id else None,
    }

    data_path = os.path.join(OUT_DIR, "tuev_scene_data.json")
    with open(data_path, "w", encoding="utf-8") as f:
        json.dump(scene_data, f, indent=2, ensure_ascii=False)
    print(f"[DATA] Saved scene data -> {data_path}")
    for k, v in scene_data["tuev_buildings"].items():
        print(f"  {k:16s} osm={v['osm_id']} n={len(v['pts'])} center=({v['cx']:.1f},{v['cz']:.1f}) h=[{v['h_min']:.2f}..{v['h_max']:.2f}]")


if __name__ == "__main__":
    main()
