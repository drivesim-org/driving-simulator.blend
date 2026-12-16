#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Exact FSB data extractor for MZ-37 (Maximilian-Kolbe-Str. South & East Corridor):
  wx in [936.0, 1112.0], wz in [-8.0, 160.0], center (51.251863, 9.415605).
Extracts ground tris, raster grids, building components, existing mask overlaps,
existing GLB footprints in bbox, and draws a diagnostic map.
Strictly ASCII (zero Cyrillic).
"""

import gzip
import json
import math
import os
import struct
import sys
from collections import defaultdict

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, "/home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300")
sys.path.insert(0, "/home/user/Documents/driving-simulator.blend/models/baunatal_v300")

import redzone_common as rc
import baunatal_core_fsb_utils as fsu

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
BBOX = (936.0, 1112.0, -8.0, 160.0)
TILES = [(401, 399), (401, 400), (402, 399), (402, 400)]
RES = 0.25


def read_glb_bounds(path, ax, ay, az, bbox):
    """Return per-mesh/named object stats of an existing GLB in world coords."""
    raw = open(path, "rb").read()
    jlen = struct.unpack_from("<I", raw, 12)[0]
    gltf = json.loads(raw[20:20 + jlen].decode("utf-8", errors="replace"))
    bin_off = 20 + jlen + 8
    accs = gltf.get("accessors", [])
    out = []
    for node in gltf.get("nodes", []):
        nm = node.get("name", "")
        if "mesh" not in node:
            continue
        mesh = gltf["meshes"][node["mesh"]]
        mn = [1e9, 1e9, 1e9]
        mx = [-1e9, -1e9, -1e9]
        vcount = 0
        for pr in mesh.get("primitives", []):
            pos = accs[pr["attributes"]["POSITION"]]
            pmin = pos.get("min")
            pmax = pos.get("max")
            if pmin and pmax:
                for k in range(3):
                    mn[k] = min(mn[k], float(pmin[k]))
                    mx[k] = max(mx[k], float(pmax[k]))
            vcount += int(pos["count"])
        # node translation/rotation ignored if not present; check
        tx, ty, tz = node.get("translation", [0.0, 0.0, 0.0])
        num = node.get("rotation", [0.0, 0.0, 0.0, 1.0])
        # Transform approximate AABB corners (8 corners) with rotation + translation
        def quat_rot(v):
            x, y, z, w = num
            vx, vy, vz = v
            # q * v * q^-1
            ix = w * vx + y * vz - z * vy
            iy = w * vy + z * vx - x * vz
            iz = w * vz + x * vy - y * vx
            iw = -x * vx - y * vy - z * vz
            return (
                ix * w + iw * -x + iy * -z - iz * -y,
                iy * w + iw * -y + iz * -x - ix * -z,
                iz * w + iw * -z + ix * -y - iy * -x,
            )
        wx_min, wx_max = 1e9, -1e9
        wy_min, wy_max = 1e9, -1e9
        wz_min, wz_max = 1e9, -1e9
        for cx in (mn[0], mx[0]):
            for cy in (mn[1], mx[1]):
                for cz in (mn[2], mx[2]):
                    rx, ry, rz = quat_rot((cx, cy, cz))
                    lx, ly, lz = rx + tx, ry + ty, rz + tz
                    # glTF local -> world: wx = ax + lx, wy = ay + ly, wz = az - lz
                    wwx = ax + lx
                    wwy = ay + ly
                    wwz = az - lz
                    wx_min = min(wx_min, wwx); wx_max = max(wx_max, wwx)
                    wy_min = min(wy_min, wwy); wy_max = max(wy_max, wwy)
                    wz_min = min(wz_min, wwz); wz_max = max(wz_max, wwz)
        if wx_max < bbox[0] or wx_min > bbox[1] or wz_max < bbox[2] or wz_min > bbox[3]:
            continue
        out.append({
            "name": nm,
            "x0": round(wx_min, 2), "x1": round(wx_max, 2),
            "z0": round(wz_min, 2), "z1": round(wz_max, 2),
            "y0": round(wy_min, 2), "y1": round(wy_max, 2),
            "verts": vcount,
        })
    return out


def load_existing_masks():
    with open(rc.LANDMARKS_JSON, "r", encoding="utf-8") as f:
        ljs = json.load(f)
    x0, x1, z0, z1 = BBOX
    out = []
    for b in ljs.get("buildings", []):
        bid = b.get("id", "")
        ms = ([b["mask"]] if b.get("mask") else []) + b.get("masks", [])
        for m in ms:
            mx0, mx1, mz0, mz1 = float(m["minX"]), float(m["maxX"]), float(m["minZ"]), float(m["maxZ"])
            if mx0 < x1 and mx1 > x0 and mz0 < z1 and mz1 > z0:
                out.append({
                    "id": bid,
                    "minX": mx0,
                    "maxX": mx1,
                    "minZ": mz0,
                    "maxZ": mz1,
                    "glb": b.get("glb"),
                    "x": b.get("x"),
                    "z": b.get("z"),
                })
    return out


def main():
    os.makedirs(BASE_DIR, exist_ok=True)
    existing = load_existing_masks()
    print("Existing landmark masks overlapping MZ-37 bbox:", len(existing))
    for em in existing:
        print(" ", em)

    # Inspect existing GLBs in MZ-37 bbox
    ljs = json.load(open(rc.LANDMARKS_JSON, "r", encoding="utf-8"))
    existing_glbs = {}
    for b in ljs.get("buildings", []):
        glb = b.get("glb", "")
        if glb and glb not in existing_glbs:
            existing_glbs[glb] = (float(b.get("x", 0.0)), float(b.get("z", 0.0)))
    glb_footprints = {}
    for glb_rel, (ax, az) in existing_glbs.items():
        p = os.path.join("/home/user/Documents/driving-simulator.blend/docs/game_assets", glb_rel)
        if not os.path.exists(p):
            continue
        if any(k in glb_rel.lower() for k in ("maximilian", "kolbe", "east_tower", "zob", "mz36", "mz3")):
            stat = os.stat(p)
            if stat.st_size > 40 * 1024 * 1024:
                continue
            ts_tmp = fsu.FSBSurfaceSampler([(401, 399), (402, 399)], ax, az)
            ay = ts_tmp.hgt_at(ax, az)
            res = read_glb_bounds(p, ax, ay, az, BBOX)
            if res:
                glb_footprints[glb_rel] = res
                print(f"GLB {glb_rel} (ax={ax}, az={az}, ay={ay:.1f}): {len(res)} nodes in MZ-37 bbox")

    x0, x1, z0, z1 = BBOX
    nx = int(round((x1 - x0) / RES))
    nz = int(round((z1 - z0) / RES))

    im_a = Image.new("L", (nx, nz), 0)
    im_s = Image.new("L", (nx, nz), 0)
    im_g = Image.new("L", (nx, nz), 0)
    im_o = Image.new("L", (nx, nz), 0)
    da, ds, dg, do = ImageDraw.Draw(im_a), ImageDraw.Draw(im_s), ImageDraw.Draw(im_g), ImageDraw.Draw(im_o)

    ground_tris = []
    bldg_tris_by_tile = []

    for ix, iz in TILES:
        p = os.path.join(rc.FSB_CACHE, f"{ix}_{iz}.fsb")
        if not os.path.exists(p):
            print("MISSING TILE", p)
            continue
        hdr, payload = fsu._read_fsb(p)
        secs = hdr["sections"]
        tcx, tcz, yb = float(hdr["cx"]), float(hdr["cz"]), float(hdr["yBase"])

        gp_i = fsu._decode_section(payload, secs["ground_pos"]).reshape(-1, 3)
        wx = tcx + gp_i[:, 0] * 0.02
        wy = yb + gp_i[:, 1] * 0.01
        wz = tcz + gp_i[:, 2] * 0.02
        gidx = fsu._decode_section(payload, secs["ground_idx"]).reshape(-1, 3)
        ga8 = fsu._decode_section(payload, secs["ground_a8"])
        mats = ga8[gidx[:, 0]]
        gcount = 0
        for k in range(len(gidx)):
            m = int(mats[k])
            tri = gidx[k]
            xs = wx[tri]
            ys = wy[tri]
            zs = wz[tri]
            if xs.max() < x0 - 2 or xs.min() > x1 + 2 or zs.max() < z0 - 2 or zs.min() > z1 + 2:
                continue
            gcount += 1
            pts = [((float(xs[i]) - x0) / RES, (float(zs[i]) - z0) / RES) for i in range(3)]
            if m == 0:
                da.polygon(pts, fill=255)
            elif m == 2:
                ds.polygon(pts, fill=255)
            elif m in (7, 8):
                dg.polygon(pts, fill=255)
            else:
                do.polygon(pts, fill=255)
            if (xs.max() >= x0 and xs.min() <= x1 and zs.max() >= z0 and zs.min() <= z1):
                ground_tris.append({
                    "tile": f"{ix}_{iz}",
                    "m": m,
                    "p": [[round(float(xs[i]), 2), round(float(ys[i]), 2), round(float(zs[i]), 2)] for i in range(3)],
                })
        print(f"Tile {ix}_{iz}: ground tris in ROI = {gcount}")

        if "bldg_pos" in secs:
            bp_i = fsu._decode_section(payload, secs["bldg_pos"]).reshape(-1, 3)
            bwx = tcx + bp_i[:, 0] * 0.02
            bwy = yb + bp_i[:, 1] * 0.01
            bwz = tcz + bp_i[:, 2] * 0.02
            bi = fsu._decode_section(payload, secs["bldg_idx"]).reshape(-1, 3)
            count = 0
            for k in range(len(bi)):
                tri = bi[k]
                xs = bwx[tri]; zs = bwz[tri]
                if xs.max() < x0 - 20 or xs.min() > x1 + 20 or zs.max() < z0 - 20 or zs.min() > z1 + 20:
                    continue
                count += 1
                bldg_tris_by_tile.append([(float(bwx[v]), float(bwy[v]), float(bwz[v])) for v in tri])
            print(f"Tile {ix}_{iz}: bldg tris near ROI = {count}")

    print(f"Ground tris in bbox: {len(ground_tris)}")
    asph = np.array(im_a) > 0
    side = np.array(im_s) > 0
    grass = np.array(im_g) > 0
    other = np.array(im_o) > 0
    print(f"Raster cells asph={asph.sum()} side={side.sum()} grass={grass.sum()} other={other.sum()}")

    # RedZoneMask raster
    tz = rc.RedZoneMask()
    mask_grid = np.zeros((nz, nx), dtype=bool)
    for iz in range(nz):
        wz = z0 + (iz + 0.5) * RES
        for ix in range(nx):
            wx = x0 + (ix + 0.5) * RES
            mask_grid[iz, ix] = tz.contains(wx, wz)
    print(f"RedZoneMask cells inside bbox: {mask_grid.sum()} / {nz*nx}")

    # Building connected components
    P = np.array(bldg_tris_by_tile, dtype=np.float64) if bldg_tris_by_tile else np.zeros((0, 3, 3))
    blds = []
    if len(P) > 0:
        vmap = {}
        vid_tri = []
        for ti in range(len(P)):
            ids = []
            for j in range(3):
                pt = P[ti, j]
                key = (int(round(pt[0] * 10)), int(round(pt[1] * 10)), int(round(pt[2] * 10)))
                if key not in vmap:
                    vmap[key] = len(vmap)
                ids.append(vmap[key])
            vid_tri.append(ids)
        parent = {v: v for v in range(len(vmap))}
        def find(u):
            while parent[u] != u:
                parent[u] = parent[parent[u]]
                u = parent[u]
            return u
        def union(a, b):
            ra, rb = find(a), find(b)
            if ra != rb:
                parent[ra] = rb
        for ids in vid_tri:
            union(ids[0], ids[1]); union(ids[1], ids[2])
        comps = defaultdict(list)
        for ti, ids in enumerate(vid_tri):
            comps[find(ids[0])].append(ti)
        for root, tids in comps.items():
            pts = np.array([P[t] for t in tids]).reshape(-1, 3)
            mn = pts.min(axis=0); mx = pts.max(axis=0)
            if mx[0] < x0 or mn[0] > x1 or mx[2] < z0 or mn[2] > z1:
                continue
            cx = 0.5 * (mn[0] + mx[0]); cz = 0.5 * (mn[2] + mx[2])
            ys = np.sort(pts[:, 1])
            y_bot = float(ys[max(0, int(0.03 * len(ys)))])
            y_max = float(ys[min(len(ys) - 1, int(0.98 * len(ys)))])
            h_tot = max(2.6, min(44.0, y_max - y_bot))
            covered_by = []
            for em in existing:
                if em["minX"] <= cx <= em["maxX"] and em["minZ"] <= cz <= em["maxZ"]:
                    covered_by.append(em["id"])
            blds.append({
                "x0": round(float(mn[0]), 2), "x1": round(float(mx[0]), 2),
                "z0": round(float(mn[2]), 2), "z1": round(float(mx[2]), 2),
                "cx": round(float(cx), 2), "cz": round(float(cz), 2),
                "y0": round(y_bot, 2), "y1": round(y_max, 2),
                "h_tot": round(h_tot, 2),
                "tris": len(tids),
                "center_in_rz": bool(tz.contains(cx, cz)),
                "covered_by": sorted(set(covered_by)),
            })
        blds.sort(key=lambda b: (b["x0"], b["z0"]))
    print(f"FSB buildings overlapping bbox: {len(blds)}")
    for i, b in enumerate(blds):
        print(f"  B{i:02d}: x=[{b['x0']:6.1f},{b['x1']:6.1f}] z=[{b['z0']:6.1f},{b['z1']:6.1f}] h={b['h_tot']:5.1f} tris={b['tris']:4d} rz={b['center_in_rz']} cov={b['covered_by']}")

    # Save grids and data
    np.save(os.path.join(BASE_DIR, "mz37_asph_grid.npy"), asph)
    np.save(os.path.join(BASE_DIR, "mz37_side_grid.npy"), side)
    np.save(os.path.join(BASE_DIR, "mz37_grass_grid.npy"), grass)
    np.save(os.path.join(BASE_DIR, "mz37_other_grid.npy"), other)
    np.save(os.path.join(BASE_DIR, "mz37_mask_grid.npy"), mask_grid)
    data = {
        "bbox": list(BBOX),
        "res": RES,
        "existing_masks": existing,
        "buildings": blds,
        "glb_footprints": glb_footprints,
        "ground_tri_count": len(ground_tris),
    }
    with open(os.path.join(BASE_DIR, "mz37_data.json"), "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    with open(os.path.join(BASE_DIR, "mz37_ground_tris.json"), "w", encoding="utf-8") as f:
        json.dump(ground_tris, f)

    # Diagnostic map at 6 px/m -> 176m x 168m -> 1056 x 1008
    scale = 6
    w = int((x1 - x0) * scale)
    h = int((z1 - z0) * scale)
    im = Image.new("RGB", (w, h), (28, 32, 36))
    dr = ImageDraw.Draw(im)

    def w2p(wx, wz):
        return ((wx - x0) * scale, (wz - z0) * scale)

    for gx in range(940, 1113, 20):
        px, _ = w2p(gx, z0)
        dr.line([(px, 0), (px, h)], fill=(48, 54, 60), width=1)
        dr.text((px + 2, 2), str(gx), fill=(180, 190, 200))
    for gz in range(0, 161, 20):
        _, pz = w2p(x0, gz)
        dr.line([(0, pz), (w, pz)], fill=(48, 54, 60), width=1)
        dr.text((2, pz + 2), str(gz), fill=(180, 190, 200))

    mat_colors = {
        0: (85, 85, 90),
        2: (155, 155, 145),
        3: (185, 185, 165),
        7: (45, 85, 45),
        8: (55, 95, 55),
        9: (40, 75, 40),
    }
    for gt in ground_tris:
        pts = [w2p(p[0], p[2]) for p in gt["p"]]
        col = mat_colors.get(gt["m"], (60, 60, 66))
        dr.polygon(pts, fill=col)

    # Existing masks
    for em in existing:
        p0 = w2p(em["minX"], em["minZ"])
        p1 = w2p(em["maxX"], em["maxZ"])
        dr.rectangle([p0, p1], outline=(230, 70, 70), width=2)
        dr.text((p0[0] + 4, p0[1] + 4), em["id"][:24], fill=(255, 150, 150))

    # Existing GLB footprints in bbox
    for glb_rel, nodes in glb_footprints.items():
        for nd in nodes:
            if nd["x1"] < x0 or nd["x0"] > x1 or nd["z1"] < z0 or nd["z0"] > z1:
                continue
            p0 = w2p(nd["x0"], nd["z0"])
            p1 = w2p(nd["x1"], nd["z1"])
            dr.rectangle([p0, p1], outline=(80, 255, 140), width=2)
            if nd["y1"] - nd["y0"] > 1.8:
                dr.text((p0[0] + 2, p0[1] + 2), nd["name"][:20], fill=(160, 255, 180))

    # RedZoneMask boundary dots every ~4m
    for iz in range(0, nz, 16):
        for ix in range(0, nx, 16):
            if mask_grid[iz, ix]:
                wx = x0 + (ix + 0.5) * RES
                wz = z0 + (iz + 0.5) * RES
                px, pz = w2p(wx, wz)
                dr.point((px, pz), fill=(70, 200, 90))

    # Buildings
    if len(P) > 0:
        for tri in P:
            pts = [w2p(float(p[0]), float(p[2])) for p in tri]
            dr.line(pts + [pts[0]], fill=(90, 170, 255), width=1)
    for i, b in enumerate(blds):
        p0 = w2p(b["x0"], b["z0"])
        p1 = w2p(b["x1"], b["z1"])
        dr.rectangle([p0, p1], outline=(255, 220, 60), width=1)
        dr.text((p0[0] + 2, p0[1] - 12), f"B{i} h={b['h_tot']:.1f}", fill=(255, 240, 160))

    # Junction markers
    for jname, jx, jz in [("J1_170084", 999.91, 30.62), ("J2_122581", 1010.86, 76.9)]:
        px, pz = w2p(jx, jz)
        dr.ellipse([px - 5, pz - 5, px + 5, pz + 5], outline=(255, 60, 255), width=2)
        dr.text((px + 7, pz - 6), jname, fill=(255, 150, 255))

    diag_path = os.path.join(BASE_DIR, "diag_mz37_map.png")
    im.save(diag_path)
    print("Saved diagnostic map:", diag_path)


if __name__ == "__main__":
    main()
