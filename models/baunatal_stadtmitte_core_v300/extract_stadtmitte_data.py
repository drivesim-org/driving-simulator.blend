#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Exact FSB building-footprint, road-exclusion, solid-triangle existing-mesh clearance,
and inner-courtyard (Innenhof) extractor for Baunatal Stadtmitte Core v3.0.0 (6 exclusive sectors).
100% English/German, zero Cyrillic.
"""

import gzip
import json
import math
import os
import struct
import sys
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, "/home/user/Documents/driving-simulator.blend/models/baunatal_v300")
import baunatal_core_fsb_utils as fsu

OUT_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_stadtmitte_core_v300"
GLB_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets"
LANDMARKS_JSON = os.path.join(GLB_DIR, "landmarks.json")
ADDR_GZ = "/home/user/.cache/drivesim-map/addresses.json.gz"

# Strictly disjoint, zero-conflict exclusive Baunatal Stadtmitte sectors:
# - Strictly outside zob_* / baunatal_kirche_christus_erloeser
# - Strictly outside theodor_heuss_allee_* / baunatal_apt_cream_stucco / baunatal_garage_row
# - Strictly outside Altenritter Str., Friedrich-Ebert-Allee, Rudolf-Diesel-Str., Heinrich-Nordhoff-Str., Kirchbaunaer Str.
SECTORS = [
    {
        "id": "baunatal_marktplatz_east_courtyards",
        "name": "Baunatal Marktplatz East, Marktstrasse, An der Bauna South & Civic Courtyards",
        "tiles": [(401, 399), (402, 399)],
        "anchor": [935.0, -350.0],
        "radius": 380.0,
        "box": [845.0, 1044.0, -438.0, -245.0],
        "courtyard_box": [745.0, 1044.0, -438.0, -215.0],
        "allow_unbuilt_masked": True,
        "zone_style": "civic_marktplatz",
        "max_courtyards": 10,
    },
    {
        "id": "baunatal_stadtmitte_lindenhof_courtyards",
        "name": "Baunatal Stadtmitte Southwest (Lindenhof, Gustav-Heinemann-Allee, Elly-Heuss-Knapp-Str.) & Courtyards",
        "tiles": [(400, 400), (401, 400)],
        "anchor": [355.0, 235.0],
        "radius": 420.0,
        "box": [170.0, 520.0, 126.0, 340.0],
        "courtyard_box": [170.0, 520.0, 126.0, 340.0],
        "allow_unbuilt_masked": False,
        "zone_style": "lindenhof_urban",
        "max_courtyards": 16,
    },
    {
        "id": "baunatal_stadtmitte_west_courtyards",
        "name": "Baunatal Stadtmitte West (Werner-von-Siemens-Str., Carl-Benz-Str., Sauerbruchstr.) & Courtyards",
        "tiles": [(400, 399), (400, 400)],
        "anchor": [265.0, -40.0],
        "radius": 380.0,
        "box": [168.0, 358.0, -190.0, 122.0],
        "courtyard_box": [168.0, 358.0, -190.0, 122.0],
        "allow_unbuilt_masked": False,
        "zone_style": "west_residential",
        "max_courtyards": 16,
    },
    {
        "id": "baunatal_max_planck_courtyards",
        "name": "Baunatal Max-Planck-Strasse, Albert-Einstein-Strasse & Inner Courtyards",
        "tiles": [(399, 399), (399, 400), (400, 399), (400, 400)],
        "anchor": [5.0, -60.0],
        "radius": 380.0,
        "box": [-156.0, 164.0, -168.0, 65.0],
        "courtyard_box": [-156.0, 164.0, -168.0, 65.0],
        "allow_unbuilt_masked": False,
        "zone_style": "max_planck",
        "max_courtyards": 14,
    },
    {
        "id": "baunatal_stadtmitte_south_courtyards",
        "name": "Baunatal Stadtmitte South (Beethovenstrasse, Haydnstrasse, Schubertstrasse) & Courtyards",
        "tiles": [(401, 400)],
        "anchor": [775.0, 365.0],
        "radius": 420.0,
        "box": [565.0, 995.0, 248.0, 495.0],
        "courtyard_box": [565.0, 995.0, 248.0, 495.0],
        "allow_unbuilt_masked": False,
        "zone_style": "south_courtyards",
        "max_courtyards": 16,
    },
    {
        "id": "baunatal_stettiner_strasse_courtyards",
        "name": "Baunatal Stettiner Strasse Inner Residential Blocks & Courtyards",
        "tiles": [(397, 399), (398, 399)],
        "anchor": [-975.0, -185.0],
        "radius": 460.0,
        "box": [-1265.0, -665.0, -305.0, -40.0],
        "courtyard_box": [-1265.0, -665.0, -305.0, -40.0],
        "allow_unbuilt_masked": False,
        "zone_style": "stettiner",
        "max_courtyards": 14,
    },
]

OWN_IDS = {s["id"] for s in SECTORS} | {"baunatal_stadtmitte_north_courtyards"}


def load_addresses():
    with gzip.open(ADDR_GZ, "rt", encoding="utf-8") as f:
        data = json.load(f)
    pts = []
    for s in data.get("streets", []):
        c = str(s.get("c", ""))
        if "baunatal" not in c.lower():
            continue
        name = str(s.get("n", ""))
        h = s.get("h", [])
        for i in range(0, len(h), 3):
            pts.append((float(h[i + 1]), float(h[i + 2]), name, str(h[i])))
    xy = np.array([[p[0], p[1]] for p in pts], dtype=np.float64)
    return pts, xy


def _read_accessor(gltf, bdata, acc_idx):
    acc = gltf["accessors"][acc_idx]
    bv = gltf["bufferViews"][acc["bufferView"]]
    off = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
    ctype = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}[acc["componentType"]]
    ncomp = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[acc["type"]]
    stride = bv.get("byteStride", 0)
    cnt = acc["count"]
    if stride and stride != np.dtype(ctype).itemsize * ncomp:
        out = np.empty((cnt, ncomp), dtype=ctype)
        item_bytes = np.dtype(ctype).itemsize * ncomp
        for i in range(cnt):
            p = off + i * stride
            out[i] = np.frombuffer(bdata, dtype=ctype, count=ncomp, offset=p)
        return out if ncomp > 1 else out.reshape(-1)
    arr = np.frombuffer(bdata, dtype=ctype, count=cnt * ncomp, offset=off)
    return arr.reshape(cnt, ncomp) if ncomp > 1 else arr


def load_existing_landmarks_and_solid_rasters():
    """
    Rasterizes ALL triangles of ALL existing landmark GLBs in Baunatal onto 1.0 m global grids:
      - occ_bldg_grid: solid fill of every triangle whose max local Y > 2.0 m (actual buildings!)
      - occ_any_grid:  solid fill of EVERY triangle (buildings + ground plazas/paving!)
    Grid covers X in [-1400..1300], Z in [-750..600] at 1.0 m resolution (2700 x 1350).
    """
    GX0, GX1 = -1400.0, 1300.0
    GZ0, GZ1 = -750.0, 600.0
    NX = int(GX1 - GX0)
    NZ = int(GZ1 - GZ0)
    im_bldg = Image.new("L", (NX, NZ), 0)
    im_any = Image.new("L", (NX, NZ), 0)
    dr_b = ImageDraw.Draw(im_bldg)
    dr_a = ImageDraw.Draw(im_any)

    with open(LANDMARKS_JSON, "r", encoding="utf-8") as f:
        lm_data = json.load(f)
    masks = []

    for b in lm_data.get("buildings", []):
        bid = b.get("id", "")
        if bid in OWN_IDS:
            continue
        for m in ([b["mask"]] if b.get("mask") else []) + b.get("masks", []):
            masks.append((bid, m))

        wx, wz = float(b["x"]), float(b["z"])
        glb_rel = b.get("glb", "")
        if glb_rel.startswith("tree_"):
            continue
        if not (GX0 - 250 <= wx <= GX1 + 250 and GZ0 - 250 <= wz <= GZ1 + 250):
            continue
        p = os.path.join(GLB_DIR, glb_rel)
        if not os.path.exists(p):
            continue
        try:
            with open(p, "rb") as gf:
                raw = gf.read()
            jlen = struct.unpack_from("<I", raw, 12)[0]
            gltf = json.loads(raw[20 : 20 + jlen].decode("utf-8"))
            bh = 20 + jlen
            blen = struct.unpack_from("<I", raw, bh)[0]
            bdata = raw[bh + 8 : bh + 8 + blen]
            ang = math.radians(float(b.get("yawDeg", 0.0)))
            ca, sa = math.cos(ang), math.sin(ang)
            sc = float(b.get("scale", 1.0))

            for msh in gltf.get("meshes", []):
                for prim in msh.get("primitives", []):
                    if "POSITION" not in prim.get("attributes", {}):
                        continue
                    verts = _read_accessor(gltf, bdata, prim["attributes"]["POSITION"])
                    x = verts[:, 0] * sc
                    y = verts[:, 1] * sc
                    z = verts[:, 2] * sc
                    px = wx + x * ca + z * sa - GX0
                    pz = wz - x * sa + z * ca - GZ0

                    if "indices" in prim:
                        idx = _read_accessor(gltf, bdata, prim["indices"]).reshape(-1, 3)
                    else:
                        n3 = (len(verts) // 3) * 3
                        idx = np.arange(n3, dtype=np.int32).reshape(-1, 3)

                    # Rasterize horizontal/sloped triangles with non-zero 2D area
                    tx = px[idx]
                    tz = pz[idx]
                    ty = y[idx]
                    area2 = np.abs((tx[:, 1] - tx[:, 0]) * (tz[:, 2] - tz[:, 0]) - (tx[:, 2] - tx[:, 0]) * (tz[:, 1] - tz[:, 0]))
                    valid = area2 > 0.15
                    idx_v = np.where(valid)[0]
                    for ti in idx_v:
                        poly = [
                            (float(tx[ti, 0]), float(tz[ti, 0])),
                            (float(tx[ti, 1]), float(tz[ti, 1])),
                            (float(tx[ti, 2]), float(tz[ti, 2])),
                        ]
                        dr_a.polygon(poly, fill=255)
                        if float(ty[ti].max()) > 2.2:
                            dr_b.polygon(poly, fill=255)
        except Exception as exc:
            print(f"WARN reading {glb_rel}: {exc}")

    occ_bldg = np.array(im_bldg) > 0
    occ_any = np.array(im_any) > 0
    return masks, (GX0, GZ0, occ_bldg, occ_any)


def rasterize_road_grid(tile_ids, x0, x1, z0, z1, res=0.5):
    nx = int(math.ceil((x1 - x0) / res)) + 1
    nz = int(math.ceil((z1 - z0) / res)) + 1
    road_im = Image.new("L", (nx, nz), 0)
    dr_r = ImageDraw.Draw(road_im)

    for tid in tile_ids:
        p = os.path.join(fsu.FSB_CACHE, f"{tid[0]}_{tid[1]}.fsb")
        if not os.path.exists(p):
            continue
        hdr, payload = fsu._read_fsb(p)
        secs = hdr["sections"]
        tcx, tcz = float(hdr["cx"]), float(hdr["cz"])
        gpos_i = fsu._decode_section(payload, secs["ground_pos"]).reshape(-1, 3)
        gidx = fsu._decode_section(payload, secs["ground_idx"]).reshape(-1, 3)
        ga8 = fsu._decode_section(payload, secs["ground_a8"])
        wx = tcx + gpos_i[:, 0] * 0.02
        wz = tcz + gpos_i[:, 2] * 0.02
        mats = ga8[gidx[:, 0]]
        for k in range(len(gidx)):
            m = int(mats[k])
            if m not in (0, 2):
                continue
            tri = gidx[k]
            xs = wx[tri]
            zs = wz[tri]
            if xs.max() < x0 - 2.0 or xs.min() > x1 + 2.0 or zs.max() < z0 - 2.0 or zs.min() > z1 + 2.0:
                continue
            pts = [((float(xs[i]) - x0) / res, (float(zs[i]) - z0) / res) for i in range(3)]
            dr_r.polygon(pts, fill=255)

    return np.array(road_im) > 0, nx, nz


def dilate_mask(mask, radius_cells):
    r = int(radius_cells)
    if r <= 0:
        return mask.copy()
    tmp = np.zeros_like(mask, dtype=bool)
    for dx in range(-r, r + 1):
        if dx < 0:
            tmp[:, :dx] |= mask[:, -dx:]
        elif dx > 0:
            tmp[:, dx:] |= mask[:, :-dx]
        else:
            tmp |= mask
    out = np.zeros_like(mask, dtype=bool)
    for dz in range(-r, r + 1):
        if dz < 0:
            out[:dz, :] |= tmp[-dz:, :]
        elif dz > 0:
            out[dz:, :] |= tmp[:-dz, :]
        else:
            out |= tmp
    return out


def extract_fsb_building_components(tile_ids, box):
    x0_r, x1_r, z0_r, z1_r = box
    comps_out = []
    seen_centers = []

    for tid in tile_ids:
        p = os.path.join(fsu.FSB_CACHE, f"{tid[0]}_{tid[1]}.fsb")
        if not os.path.exists(p):
            continue
        hdr, payload = fsu._read_fsb(p)
        secs = hdr["sections"]
        if "bldg_pos" not in secs or "bldg_idx" not in secs:
            continue
        tcx, tcz, ybase = float(hdr["cx"]), float(hdr["cz"]), float(hdr["yBase"])
        pos_i = fsu._decode_section(payload, secs["bldg_pos"]).reshape(-1, 3)
        pos = np.column_stack([tcx + pos_i[:, 0] * 0.02, ybase + pos_i[:, 1] * 0.01, tcz + pos_i[:, 2] * 0.02])
        idx = fsu._decode_section(payload, secs["bldg_idx"]).reshape(-1, 3)

        n_v = len(pos)
        parent = list(range(n_v))

        def find(a):
            while parent[a] != a:
                parent[a] = parent[parent[a]]
                a = parent[a]
            return a

        def union(a, b):
            ra, rb = find(a), find(b)
            if ra != rb:
                parent[ra] = rb

        for tri in idx:
            union(int(tri[0]), int(tri[1]))
            union(int(tri[1]), int(tri[2]))
        vkey = {}
        for vi in range(n_v):
            k = (int(round(pos[vi, 0] * 4.0)), int(round(pos[vi, 2] * 4.0)))
            if k in vkey:
                union(vi, vkey[k])
            else:
                vkey[k] = vi

        comp_tris = {}
        for tri in idx:
            r = find(int(tri[0]))
            comp_tris.setdefault(r, []).append(tri)

        for r, tlist in comp_tris.items():
            tarr = np.array(tlist, dtype=np.int32)
            vids = np.unique(tarr)
            pts = pos[vids]
            bx0, bx1 = float(pts[:, 0].min()), float(pts[:, 0].max())
            bz0, bz1 = float(pts[:, 2].min()), float(pts[:, 2].max())
            by0, by1 = float(pts[:, 1].min()), float(pts[:, 1].max())
            cx, cz = 0.5 * (bx0 + bx1), 0.5 * (bz0 + bz1)
            if not (x0_r <= cx <= x1_r and z0_r <= cz <= z1_r):
                continue
            if (bx1 - bx0) < 3.0 and (bz1 - bz0) < 3.0:
                continue
            if any((cx - sx) ** 2 + (cz - sz) ** 2 < 4.0 for sx, sz in seen_centers):
                continue
            seen_centers.append((cx, cz))
            comps_out.append({
                "pos": pos,
                "tris": tarr,
                "pts": pts,
                "bbox": (bx0, bx1, bz0, bz1),
                "cx": cx,
                "cz": cz,
                "y0": by0,
                "y1": by1,
                "h": max(3.2, by1 - by0),
            })

    return comps_out


def dominant_yaw_rad(pos, tris):
    bins = np.zeros(180, dtype=np.float64)
    for tri in tris:
        p0, p1, p2 = pos[tri[0]], pos[tri[1]], pos[tri[2]]
        for a, b in ((p0, p1), (p1, p2), (p2, p0)):
            dx = float(b[0] - a[0])
            dz = float(b[2] - a[2])
            dy = abs(float(b[1] - a[1]))
            l2d = math.hypot(dx, dz)
            if l2d > 1.2 and dy < 0.35:
                ang = math.atan2(dz, dx) % (math.pi * 0.5)
                bi = int(ang / (math.pi * 0.5) * 180) % 180
                bins[bi] += l2d
    if bins.sum() < 0.1:
        return 0.0
    smooth = np.roll(bins, -1) + 2.0 * bins + np.roll(bins, 1)
    best_i = int(np.argmax(smooth))
    return (best_i + 0.5) * (math.pi * 0.5) / 180.0


def decompose_building_into_wings(comp):
    pos = comp["pos"]
    tris = comp["tris"]
    yaw = dominant_yaw_rad(pos, tris)
    ca, sa = math.cos(yaw), math.sin(yaw)

    pts = comp["pts"]
    us = pts[:, 0] * ca + pts[:, 2] * sa
    vs = -pts[:, 0] * sa + pts[:, 2] * ca
    u0, u1 = float(us.min()), float(us.max())
    v0, v1 = float(vs.min()), float(vs.max())
    lu, lv = u1 - u0, v1 - v0
    if lu < 2.8 or lv < 2.8:
        return []

    res = 0.5
    nu = max(4, int(math.ceil(lu / res)))
    nv = max(4, int(math.ceil(lv / res)))
    im = Image.new("L", (nu, nv), 0)
    dr = ImageDraw.Draw(im)
    for tri in tris:
        tp = pos[tri]
        tu = tp[:, 0] * ca + tp[:, 2] * sa
        tv = -tp[:, 0] * sa + tp[:, 2] * ca
        area2 = abs((tu[1] - tu[0]) * (tv[2] - tv[0]) - (tu[2] - tu[0]) * (tv[1] - tv[0]))
        if area2 > 0.2:
            poly = [((float(tu[i]) - u0) / res, (float(tv[i]) - v0) / res) for i in range(3)]
            dr.polygon(poly, fill=255)
    grid = np.array(im) > 0
    if grid.sum() == 0:
        grid[:, :] = True

    fill_ratio = float(grid.sum()) / float(nu * nv)
    ys = np.sort(pts[:, 1])
    y_bot = float(ys[max(0, int(0.05 * len(ys)))])
    y_top = float(ys[min(len(ys) - 1, int(0.95 * len(ys)))])
    h_est = max(3.4, min(26.0, y_top - y_bot))

    def uv_box_to_wing(bu0, bu1, bv0, bv1, h_w):
        cu = 0.5 * (bu0 + bu1)
        cv = 0.5 * (bv0 + bv1)
        wx = cu * ca - cv * sa
        wz = cu * sa + cv * ca
        w_u = bu1 - bu0
        w_v = bv1 - bv0
        wyaw = yaw
        if w_v > w_u:
            w_u, w_v = w_v, w_u
            wyaw = yaw + math.pi * 0.5
        return {
            "cx": round(wx, 2),
            "cz": round(wz, 2),
            "L": round(w_u, 2),
            "W": round(w_v, 2),
            "yaw": round(wyaw, 4),
            "h": round(h_w, 2),
        }

    if fill_ratio >= 0.72 or (lu * lv) < 220.0:
        return [uv_box_to_wing(u0, u1, v0, v1, h_est)]

    rem = grid.copy()
    wings = []
    for _ in range(4):
        if rem.sum() < int(16.0 / (res * res)):
            break
        H_g, W_g = rem.shape
        heights = np.zeros(W_g, dtype=np.int32)
        best = (0, 0, 0, 0, 0)
        for r in range(H_g):
            heights = np.where(rem[r], heights + 1, 0)
            stack = []
            for c in range(W_g + 1):
                cur_h = int(heights[c]) if c < W_g else 0
                start_c = c
                while stack and stack[-1][1] > cur_h:
                    sc, sh = stack.pop()
                    area = sh * (c - sc)
                    if area > best[0]:
                        best = (area, r - sh + 1, r + 1, sc, c)
                    start_c = sc
                stack.append((start_c, cur_h))
        area, r0, r1, c0, c1 = best
        if area * res * res < 18.0:
            break
        wu = (c1 - c0) * res
        wv = (r1 - r0) * res
        if wu < 3.0 or wv < 3.0:
            rem[r0:r1, c0:c1] = False
            continue
        in_w = (us >= u0 + c0 * res - 0.5) & (us <= u0 + c1 * res + 0.5) & (vs >= v0 + r0 * res - 0.5) & (vs <= v0 + r1 * res + 0.5)
        if np.any(in_w):
            wy = np.sort(pts[in_w, 1])
            hw = max(3.4, min(26.0, float(wy[min(len(wy) - 1, int(0.95 * len(wy)))]) - y_bot))
        else:
            hw = h_est
        wings.append(uv_box_to_wing(u0 + c0 * res, u0 + c1 * res, v0 + r0 * res, v0 + r1 * res, hw))
        rem[r0:r1, c0:c1] = False

    if not wings:
        wings.append(uv_box_to_wing(u0, u1, v0, v1, h_est))
    return wings


def wing_corners_world(w, pad=0.0):
    ca, sa = math.cos(w["yaw"]), math.sin(w["yaw"])
    hl = w["L"] * 0.5 + pad
    hw = w["W"] * 0.5 + pad
    cx, cz = w["cx"], w["cz"]
    return [
        (cx + sx * hl * ca - sz * hw * sa, cz + sx * hl * sa + sz * hw * ca)
        for sx, sz in [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    ]


def wing_hits_road(w, road_arr, gx0, gz0, res=0.5):
    ca, sa = math.cos(w["yaw"]), math.sin(w["yaw"])
    hl = max(0.2, w["L"] * 0.5 - 0.35)
    hw = max(0.2, w["W"] * 0.5 - 0.35)
    hits = 0
    tot = 0
    nz, nx = road_arr.shape
    for iu in np.linspace(-hl, hl, 5):
        for iv in np.linspace(-hw, hw, 5):
            wx = w["cx"] + iu * ca - iv * sa
            wz = w["cz"] + iu * sa + iv * ca
            ix = int(round((wx - gx0) / res))
            iz = int(round((wz - gz0) / res))
            if 0 <= ix < nx and 0 <= iz < nz:
                tot += 1
                if road_arr[iz, ix]:
                    hits += 1
    return (hits / max(tot, 1)) > 0.16


def existing_raster_hit_ratio(bbox, occ_info):
    ox0, oz0, occ_bldg, _ = occ_info
    nz, nx = occ_bldg.shape
    x0, x1, z0, z1 = bbox
    ix0 = max(0, int(math.floor(x0 - ox0)))
    ix1 = min(nx, int(math.ceil(x1 - ox0)))
    iz0 = max(0, int(math.floor(z0 - oz0)))
    iz1 = min(nz, int(math.ceil(z1 - oz0)))
    if ix1 <= ix0 or iz1 <= iz0:
        return 0.0
    sub = occ_bldg[iz0:iz1, ix0:ix1]
    return float(sub.sum()) / float(sub.size)


def find_courtyards(cbox, road_arr, gx0, gz0, res, occ_info, new_wings, max_count, zone_style):
    cx0, cx1, cz0, cz1 = cbox
    ox0, oz0, occ_bldg_g, occ_any_g = occ_info
    ognz, ognx = occ_any_g.shape

    nx = int(math.ceil(cx1 - cx0))
    nz = int(math.ceil(cz1 - cz0))
    blocked = np.zeros((nz, nx), dtype=bool)
    bldg_mask = np.zeros((nz, nx), dtype=bool)
    exist_any = np.zeros((nz, nx), dtype=bool)

    road_dil = dilate_mask(road_arr, int(round(2.0 / res)))
    rnz, rnx = road_dil.shape

    for iz in range(nz):
        wz = cz0 + iz + 0.5
        rz = int(round((wz - gz0) / res))
        oz = int(math.floor(wz - oz0))
        for ix in range(nx):
            wx = cx0 + ix + 0.5
            rx = int(round((wx - gx0) / res))
            ox = int(math.floor(wx - ox0))
            if 0 <= rx < rnx and 0 <= rz < rnz and road_dil[rz, rx]:
                blocked[iz, ix] = True
            if 0 <= ox < ognx and 0 <= oz < ognz:
                if occ_any_g[oz, ox]:
                    exist_any[iz, ix] = True
                if occ_bldg_g[oz, ox]:
                    bldg_mask[iz, ix] = True

    # Solidly exclude ALL existing GLB triangles + 2m clearance buffer!
    blocked |= dilate_mask(exist_any, 2)

    # Exclude all new building wings + 1.8m clearance buffer!
    im_new_b = Image.new("L", (nx, nz), 0)
    dr_nb = ImageDraw.Draw(im_new_b)
    im_new_blk = Image.new("L", (nx, nz), 0)
    dr_blk = ImageDraw.Draw(im_new_blk)
    for w in new_wings:
        dr_nb.polygon([(x - cx0, z - cz0) for x, z in wing_corners_world(w, pad=0.0)], fill=255)
        dr_blk.polygon([(x - cx0, z - cz0) for x, z in wing_corners_world(w, pad=1.8)], fill=255)
    bldg_mask |= (np.array(im_new_b) > 0)
    blocked |= (np.array(im_new_blk) > 0)

    # Require courtyard to be near buildings (within 16m)
    near_bldg = dilate_mask(bldg_mask, 16)
    free = (~blocked) & near_bldg

    courtyards = []
    avail = free.copy()
    for _ in range(max_count * 3):
        if len(courtyards) >= max_count:
            break
        heights = np.zeros(nx, dtype=np.int32)
        best = (0, 0, 0, 0, 0)
        for r in range(nz):
            heights = np.where(avail[r], heights + 1, 0)
            stack = []
            for c in range(nx + 1):
                cur_h = int(heights[c]) if c < nx else 0
                sc = c
                while stack and stack[-1][1] > cur_h:
                    s0, sh = stack.pop()
                    rw = c - s0
                    cw = min(rw, 30)
                    ch = min(sh, 22)
                    if cw >= 8 and ch >= 7 and max(cw, ch) >= 10:
                        score = cw * ch
                        if score > best[0]:
                            best = (score, r - ch + 1, r + 1, s0, s0 + cw)
                    sc = s0
                stack.append((sc, cur_h))
        score, r0, r1, c0, c1 = best
        if score < 70:
            break
        wx0, wx1 = cx0 + c0 + 0.5, cx0 + c1 - 0.5
        wz0, wz1 = cz0 + r0 + 0.5, cz0 + r1 - 0.5
        W_x = wx1 - wx0
        D_z = wz1 - wz0

        # Double-check 0 road overlap and 0 existing mesh overlap
        rx0 = max(0, int(math.floor((wx0 - gx0) / res)))
        rx1 = min(rnx, int(math.ceil((wx1 - gx0) / res)))
        rz0 = max(0, int(math.floor((wz0 - gz0) / res)))
        rz1 = min(rnz, int(math.ceil((wz1 - gz0) / res)))
        if rx1 > rx0 and rz1 > rz0 and np.any(road_arr[rz0:rz1, rx0:rx1]):
            avail[r0:r1, c0:c1] = False
            continue
        if np.any(exist_any[r0:r1, c0:c1]):
            avail[r0:r1, c0:c1] = False
            continue

        adj_n = np.any(bldg_mask[max(0, r0 - 10) : r0, c0:c1])
        adj_s = np.any(bldg_mask[r1 : min(nz, r1 + 10), c0:c1])
        adj_w = np.any(bldg_mask[r0:r1, max(0, c0 - 10) : c0])
        adj_e = np.any(bldg_mask[r0:r1, c1 : min(nx, c1 + 10)])
        if (int(adj_n) + int(adj_s) + int(adj_w) + int(adj_e)) < 1:
            avail[r0:r1, c0:c1] = False
            continue

        long_dim = max(W_x, D_z)
        short_dim = min(W_x, D_z)
        if zone_style == "civic_marktplatz":
            if long_dim >= 15.0 and short_dim >= 12.5 and wz1 < -360.0:
                ctype = "parking_and_garages"
            elif long_dim >= 11.0 and short_dim >= 9.5:
                ctype = "civic_delivery_parking"
            else:
                ctype = "civic_plaza_court"
        elif long_dim >= 14.0 and short_dim >= 11.5:
            ctype = "parking_and_garages"
        elif long_dim >= 11.5 and short_dim >= 8.5:
            ctype = "parking_court"
        else:
            ctype = "paved_innenhof"

        courtyards.append({
            "x0": round(wx0, 2),
            "x1": round(wx1, 2),
            "z0": round(wz0, 2),
            "z1": round(wz1, 2),
            "cx": round(0.5 * (wx0 + wx1), 2),
            "cz": round(0.5 * (wz0 + wz1), 2),
            "W": round(W_x, 2),
            "D": round(D_z, 2),
            "type": ctype,
            "adj": {"n": bool(adj_n), "s": bool(adj_s), "w": bool(adj_w), "e": bool(adj_e)},
        })
        avail[max(0, r0 - 3) : min(nz, r1 + 3), max(0, c0 - 3) : min(nx, c1 + 3)] = False

    return courtyards


def main():
    print("Loading addresses and solid-triangle existing landmark rasters...")
    addr_pts, addr_xy = load_addresses()
    masks, occ_info = load_existing_landmarks_and_solid_rasters()
    ox0, oz0, occ_bldg_g, occ_any_g = occ_info
    print(f"Loaded {len(addr_pts)} Baunatal addresses, {len(masks)} masks, "
          f"{int(occ_bldg_g.sum())} m^2 solid existing bldgs, {int(occ_any_g.sum())} m^2 total existing GLB coverage.")

    def nearest_addr(wx, wz):
        d2 = (addr_xy[:, 0] - wx) ** 2 + (addr_xy[:, 1] - wz) ** 2
        idx = int(np.argmin(d2))
        return addr_pts[idx][2], addr_pts[idx][3], float(math.sqrt(d2[idx]))

    def bbox_overlaps_mask(bbox):
        bx0, bx1, bz0, bz1 = bbox
        for bid, m in masks:
            if min(bx1 + 0.6, m["maxX"]) > max(bx0 - 0.6, m["minX"]) and min(bz1 + 0.6, m["maxZ"]) > max(bz0 - 0.6, m["minZ"]):
                return bid
        return None

    all_sectors_out = {}
    total_bldgs = 0
    total_wings = 0
    total_courts = 0

    for sec in SECTORS:
        sid = sec["id"]
        box = sec["box"]
        cbox = sec["courtyard_box"]
        gx0 = min(box[0], cbox[0]) - 8.0
        gx1 = max(box[1], cbox[1]) + 8.0
        gz0 = min(box[2], cbox[2]) - 8.0
        gz1 = max(box[3], cbox[3]) + 8.0
        res = 0.5
        road_arr, rnx, rnz = rasterize_road_grid(sec["tiles"], gx0, gx1, gz0, gz1, res=res)

        comps = extract_fsb_building_components(sec["tiles"], box)
        kept_buildings = []
        all_wings = []
        building_masks = []

        for comp in comps:
            cx, cz = comp["cx"], comp["cz"]
            owner = bbox_overlaps_mask(comp["bbox"])
            hit_r = existing_raster_hit_ratio(comp["bbox"], occ_info)

            if owner is not None:
                if not sec["allow_unbuilt_masked"]:
                    continue
                # Only reclaim genuinely unbuilt gaps inside baunatal_cineplex_europaplatz (never sibling/ZOB/THA!)
                if owner != "baunatal_cineplex_europaplatz":
                    continue
                if hit_r >= 0.08:
                    continue
            else:
                if hit_r >= 0.12:
                    continue

            wings = decompose_building_into_wings(comp)
            clean_wings = []
            for w in wings:
                if wing_hits_road(w, road_arr, gx0, gz0, res=res):
                    continue
                wc = wing_corners_world(w, pad=0.0)
                wbbox = (min(p[0] for p in wc), max(p[0] for p in wc), min(p[1] for p in wc), max(p[1] for p in wc))
                if existing_raster_hit_ratio(wbbox, occ_info) >= 0.12:
                    continue
                clean_wings.append(w)
            if not clean_wings:
                continue

            st, hn, _ = nearest_addr(cx, cz)
            max_h = max(w["h"] for w in clean_wings)
            max_L = max(w["L"] for w in clean_wings)
            tot_area = sum(w["L"] * w["W"] for w in clean_wings)

            is_markt_commercial = (
                sec["zone_style"] == "civic_marktplatz"
                and (any(k in st.lower() for k in ("markt", "europa", "stadthalle")) or cz > -365.0)
            )
            if max_h < 4.7 and tot_area < 120.0:
                role = "outbuilding_garage"
            elif is_markt_commercial:
                role = "mixed_use_retail"
            elif max_h >= 10.5 or max_L >= 24.0 or tot_area >= 300.0:
                role = "apartment_block"
            else:
                role = "residential_pitched"

            bx0, bx1, bz0, bz1 = comp["bbox"]
            if owner is None:
                building_masks.append({
                    "minX": round(bx0 - 0.5, 1),
                    "maxX": round(bx1 + 0.5, 1),
                    "minZ": round(bz0 - 0.5, 1),
                    "maxZ": round(bz1 + 0.5, 1),
                })

            kept_buildings.append({
                "cx": round(cx, 2),
                "cz": round(cz, 2),
                "street": st,
                "hnr": hn,
                "role": role,
                "was_unbuilt_masked": bool(owner is not None),
                "wings": clean_wings,
                "bbox": [round(bx0, 2), round(bx1, 2), round(bz0, 2), round(bz1, 2)],
            })
            all_wings.extend(clean_wings)

        courtyards = find_courtyards(
            cbox, road_arr, gx0, gz0, res, occ_info, all_wings,
            max_count=sec["max_courtyards"], zone_style=sec["zone_style"],
        )

        clear_trees = list(building_masks)
        for ct in courtyards:
            clear_trees.append({
                "minX": round(ct["x0"] + 0.3, 1),
                "maxX": round(ct["x1"] - 0.3, 1),
                "minZ": round(ct["z0"] + 0.3, 1),
                "maxZ": round(ct["z1"] - 0.3, 1),
            })

        all_sectors_out[sid] = {
            "id": sid,
            "name": sec["name"],
            "tiles": sec["tiles"],
            "anchor": sec["anchor"],
            "radius": sec["radius"],
            "zone_style": sec["zone_style"],
            "buildings": kept_buildings,
            "courtyards": courtyards,
            "masks": building_masks,
            "clearTrees": clear_trees,
        }
        total_bldgs += len(kept_buildings)
        total_wings += len(all_wings)
        total_courts += len(courtyards)
        n_gar = sum(1 for c in courtyards if c["type"] == "parking_and_garages")
        n_pk = sum(1 for c in courtyards if "parking" in c["type"])
        print(f"  {sid:<42} bldgs={len(kept_buildings):3d} wings={len(all_wings):3d} "
              f"courts={len(courtyards):2d} (park={n_pk}, gar={n_gar}) masks={len(building_masks):3d}")

    out_json = os.path.join(OUT_DIR, "stadtmitte_core_data.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(all_sectors_out, f, indent=2, ensure_ascii=True)
    print(f"\nWrote {out_json}: TOTAL {total_bldgs} buildings ({total_wings} oriented wings), {total_courts} real Innenhoefe!")

    # Render crisp verification overlay PNG
    W, H = 1600, 1400
    X0, X1 = -200.0, 1120.0
    Z0, Z1 = -640.0, 500.0
    def to_px(wx, wz):
        return (int((wx - X0) / (X1 - X0) * W), int((wz - Z0) / (Z1 - Z0) * H))

    img = Image.new("RGB", (W, H), (242, 245, 238))
    dr = ImageDraw.Draw(img)
    # Draw solid existing GLB coverage (light blue-grey for buildings, pale blue for ground plazas)
    for wz in range(int(Z0), int(Z1), 2):
        oz = int(wz - oz0)
        if not (0 <= oz < occ_any_g.shape[0]): continue
        for wx in range(int(X0), int(X1), 2):
            ox = int(wx - ox0)
            if not (0 <= ox < occ_any_g.shape[1]): continue
            if occ_bldg_g[oz, ox]:
                px, py = to_px(wx, wz)
                dr.rectangle([px - 1, py - 1, px + 2, py + 2], fill=(125, 155, 200))
            elif occ_any_g[oz, ox]:
                px, py = to_px(wx, wz)
                dr.rectangle([px - 1, py - 1, px + 2, py + 2], fill=(185, 205, 225))

    # Draw FSB live roads (dark charcoal)
    for tid in [(399,399),(399,400),(400,398),(400,399),(400,400),(401,398),(401,399),(401,400),(402,399),(402,400)]:
        p = os.path.join(fsu.FSB_CACHE, f"{tid[0]}_{tid[1]}.fsb")
        if not os.path.exists(p): continue
        hdr, payload = fsu._read_fsb(p)
        secs = hdr["sections"]
        tcx, tcz = float(hdr["cx"]), float(hdr["cz"])
        gpos_i = fsu._decode_section(payload, secs["ground_pos"]).reshape(-1, 3)
        gidx = fsu._decode_section(payload, secs["ground_idx"]).reshape(-1, 3)
        ga8 = fsu._decode_section(payload, secs["ground_a8"])
        wx = tcx + gpos_i[:, 0] * 0.02
        wz = tcz + gpos_i[:, 2] * 0.02
        mats = ga8[gidx[:, 0]]
        for k in range(len(gidx)):
            if int(mats[k]) == 0:
                tri = gidx[k]
                xs = wx[tri]; zs = wz[tri]
                if xs.max() < X0 or xs.min() > X1 or zs.max() < Z0 or zs.min() > Z1: continue
                dr.polygon([to_px(float(xs[i]), float(zs[i])) for i in range(3)], fill=(88, 92, 98))

    # Draw new courtyards (CYAN/TEAL) and new buildings (ORANGE/GOLD/RED)
    for sid, sd in all_sectors_out.items():
        if sid == "baunatal_stettiner_strasse_courtyards":
            continue
        for ct in sd["courtyards"]:
            p0 = to_px(ct["x0"], ct["z0"])
            p1 = to_px(ct["x1"], ct["z1"])
            col = (40, 195, 215) if "garages" in ct["type"] else (90, 220, 160)
            dr.rectangle([p0[0], p0[1], p1[0], p1[1]], fill=col, outline=(18, 98, 108), width=1)
        for b in sd["buildings"]:
            for w in b["wings"]:
                pts = [to_px(x, z) for x, z in wing_corners_world(w, pad=0.0)]
                col = (240, 95, 25) if b["role"] == "mixed_use_retail" else (
                    (225, 165, 42) if b["role"] == "apartment_block" else (
                        (145, 115, 95) if b["role"] == "outbuilding_garage" else (210, 75, 48)))
                dr.polygon(pts, fill=col, outline=(60, 25, 10))

    qa_plan = "/home/user/.gemini/antigravity/brain/29403109-d075-469f-bacc-7ee2403c43c9/scratch/stadtmitte_plan_verify_v2.png"
    img.save(qa_plan)
    print("Saved plan verification overlay v2:", qa_plan)


if __name__ == "__main__":
    main()
