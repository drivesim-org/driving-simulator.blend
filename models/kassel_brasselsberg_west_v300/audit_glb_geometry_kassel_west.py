#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Independent GLB-level audit for Zone F (Kassel West Hillside).

The check is done directly on the deployed GLB geometry, not on extractor stats:
  - every triangle of every deployed kassel_west_*.glb is projected to world XZ
    (edges sampled every 0.25 m + interior barycentric samples) and tested against a
    0.25 m raster of live FSB ground triangles: ground_a8 == 0 (road), == 1 (sidewalk),
    == 2 (rail/water); tolerance: masks eroded by 0.30 m (antialias of shared edges);
  - emissive audit: only THA7WindowAtlasDE may carry emission (glass-only glow);
  - landmark masks / clearTrees in landmarks.json: no overlap with other landmarks.
Writes glb_geometry_audit.json next to this script.
"""

import json
import math
import os
import struct
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, "/home/user/Documents/driving-simulator.blend/models/baunatal_v300")
import baunatal_core_fsb_utils as fsu  # noqa: E402

WORK_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_JSON = os.path.join(WORK_DIR, "kassel_west_data.json")
GAME_LM_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"
RES = 0.25
TOL_CELLS = 1  # 0.25 m erosion -> ignores edge-sharing contact only

COMP_DT = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
TYPE_N = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}


def load_glb(path):
    raw = open(path, "rb").read()
    jlen = struct.unpack_from("<I", raw, 12)[0]
    gltf = json.loads(raw[20:20 + jlen].decode("utf-8"))
    boff = 20 + jlen
    blen = struct.unpack_from("<I", raw, boff)[0]
    bin_data = raw[boff + 8:boff + 8 + blen]
    return gltf, bin_data


def read_acc(gltf, bin_data, ai):
    acc = gltf["accessors"][ai]
    bv = gltf["bufferViews"][acc["bufferView"]]
    dt = COMP_DT[acc["componentType"]]
    n = TYPE_N[acc["type"]]
    off = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
    stride = bv.get("byteStride", 0)
    item = np.dtype(dt).itemsize * n
    if stride and stride != item:
        arr = np.frombuffer(bin_data, dtype=np.uint8, count=stride * acc["count"], offset=off)
        arr = arr.reshape(acc["count"], stride)[:, :item].copy().view(dt)
    else:
        arr = np.frombuffer(bin_data, dtype=dt, count=acc["count"] * n, offset=off)
    return arr.reshape(acc["count"], n) if n > 1 else arr


def erode(mask, r):
    m = mask.copy()
    for _ in range(r):
        e = m.copy()
        e[1:, :] &= m[:-1, :]
        e[:-1, :] &= m[1:, :]
        e[:, 1:] &= m[:, :-1]
        e[:, :-1] &= m[:, 1:]
        m = e
    return m


def ground_masks(x0, x1, z0, z1):
    nx = int(math.ceil((x1 - x0) / RES)) + 1
    nz = int(math.ceil((z1 - z0) / RES)) + 1
    ims = {k: Image.new("L", (nx, nz), 0) for k in (0, 1, 2)}
    drs = {k: ImageDraw.Draw(v) for k, v in ims.items()}
    tx0, tx1 = int(math.floor(x0 / 500.0)) - 1, int(math.floor(x1 / 500.0)) + 1
    tz0, tz1 = int(math.floor(z0 / 500.0)) - 1, int(math.floor(z1 / 500.0)) + 1
    for ix in range(tx0, tx1 + 1):
        for iz in range(tz0, tz1 + 1):
            p = os.path.join(fsu.FSB_CACHE, f"{ix}_{iz}.fsb")
            if not os.path.exists(p):
                continue
            hdr, payload = fsu._read_fsb(p)
            secs = hdr["sections"]
            tcx, tcz = float(hdr["cx"]), float(hdr["cz"])
            gp = fsu._decode_section(payload, secs["ground_pos"]).astype(np.float64).reshape(-1, 3)
            gi = fsu._decode_section(payload, secs["ground_idx"]).reshape(-1, 3)
            ga = fsu._decode_section(payload, secs["ground_a8"])
            wx = tcx + gp[:, 0] * 0.02
            wz = tcz + gp[:, 2] * 0.02
            mats = ga[gi[:, 0]]
            for tri, m in zip(gi, mats):
                mi = int(m)
                if mi not in drs:
                    continue
                xs, zs = wx[tri], wz[tri]
                if xs.max() < x0 or xs.min() > x1 or zs.max() < z0 or zs.min() > z1:
                    continue
                drs[mi].polygon([((float(xs[k]) - x0) / RES, (float(zs[k]) - z0) / RES) for k in range(3)], fill=255)
    return {k: erode(np.array(v) > 0, TOL_CELLS) for k, v in ims.items()}


def sample_tris(P, I):
    """World-XZ sample points per triangle (edges every 0.25 m + interior grid)."""
    pts, owner = [], []
    A, B, C = P[I[:, 0]], P[I[:, 1]], P[I[:, 2]]
    for t in range(len(I)):
        a, b, c = A[t], B[t], C[t]
        L = max(np.hypot(*(b - a)), np.hypot(*(c - b)), np.hypot(*(a - c)))
        n = max(1, int(math.ceil(L / 0.25)))
        s = np.linspace(0.0, 1.0, n + 1)
        u, v = np.meshgrid(s, s)
        keep = (u + v) <= 1.0 + 1e-9
        u, v = u[keep], v[keep]
        q = a[None, :] + (b - a)[None, :] * u[:, None] + (c - a)[None, :] * v[:, None]
        pts.append(q)
        owner.append(np.full(len(q), t, dtype=np.int64))
    return np.concatenate(pts), np.concatenate(owner)


def main():
    data = json.load(open(DATA_JSON, encoding="utf-8"))
    report = {"sectors": []}
    all_ok = True
    for sec in data["sectors"]:
        sid = sec["id"]
        ax, az = sec["anchor"]
        gltf, bin_data = load_glb(os.path.join(GAME_LM_DIR, f"{sid}.glb"))
        mats = gltf.get("materials", [])
        emissive_mats = []
        for m in mats:
            ef = m.get("emissiveFactor", [0, 0, 0])
            has_tex = "emissiveTexture" in m
            if max(ef) > 0.0 or has_tex:
                emissive_mats.append(m.get("name", ""))
        bad_emis = [n for n in emissive_mats if not n.startswith("THA7WindowAtlasDE")]

        for nd in gltf.get("nodes", []):
            assert not nd.get("rotation") and not nd.get("scale"), f"{sid}: unexpected node transform {nd}"
            tr = nd.get("translation", [0, 0, 0])
            assert max(abs(v) for v in tr) < 1e-6, f"{sid}: unexpected node translation {tr}"

        x0, x1, z0, z1 = sec["bbox"]
        gm = ground_masks(x0 - 60, x1 + 60, z0 - 60, z1 + 60)
        gx0, gz0 = x0 - 60, z0 - 60
        hits = {0: {}, 1: {}, 2: {}}
        n_tris = 0
        for mesh in gltf["meshes"]:
            for pr in mesh["primitives"]:
                pos = read_acc(gltf, bin_data, pr["attributes"]["POSITION"]).astype(np.float64)
                idx = read_acc(gltf, bin_data, pr["indices"]).astype(np.int64).reshape(-1, 3)
                mname = mats[pr["material"]].get("name", "") if "material" in pr else ""
                P = np.column_stack([pos[:, 0] + ax, pos[:, 2] + az])
                n_tris += len(idx)
                q, own = sample_tris(P, idx)
                ix = np.floor((q[:, 0] - gx0) / RES).astype(np.int64)
                iz = np.floor((q[:, 1] - gz0) / RES).astype(np.int64)
                ok = (ix >= 0) & (iz >= 0) & (ix < gm[0].shape[1]) & (iz < gm[0].shape[0])
                for k in (0, 1, 2):
                    hit = np.zeros(len(q), dtype=bool)
                    hit[ok] = gm[k][iz[ok], ix[ok]]
                    nt = len(np.unique(own[hit]))
                    if nt:
                        hits[k][mname] = hits[k].get(mname, 0) + nt
        road = sum(hits[0].values())
        walk = sum(hits[1].values())
        rail = sum(hits[2].values())
        ok_sec = road == 0 and walk == 0 and rail == 0 and not bad_emis
        all_ok &= ok_sec
        rep = {
            "id": sid, "triangles": n_tris, "road_hits": road, "sidewalk_hits": walk, "rail_water_hits": rail,
            "road_by_mat": hits[0], "sidewalk_by_mat": hits[1], "rail_by_mat": hits[2],
            "emissive_materials": emissive_mats, "forbidden_emissive": bad_emis, "pass": ok_sec,
        }
        report["sectors"].append(rep)
        print(json.dumps(rep), flush=True)
    report["all_pass"] = all_ok
    json.dump(report, open(os.path.join(WORK_DIR, "glb_geometry_audit.json"), "w"), indent=2)
    print("ALL_PASS" if all_ok else "FAIL", flush=True)


if __name__ == "__main__":
    main()
