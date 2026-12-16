#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Comprehensive DriveSim 3.0.0 Hard-Gate Auditor and atomic landmarks.json updater
for Baunatal Red-Zone Z1 (bz_west_ring_parkstadion).

Verifies:
  1. All 4 GLBs <= 3.45 MiB, valid GLB v2, 0 Draco, 0 WebP, 0 SOF2, 0 Cyrillic.
  2. 0 baked 3D tree materials, 0.0 baked emissiveFactor on every material.
  3. Mandatory THA7WindowAtlasDE, SpandrelPanelDE, GarageDoorSteelDE on all building GLBs.
  4. Actual GLB triangle road-covering audit: 0 live FSB asphalt covering at ground level
     (road_hits == 0) + pedestrian footbridge clearance >= 5.2 m above road asphalt.
  5. 0 mask overlap with EVERY retained landmark in landmarks.json and 0 cross-sector overlap.
  6. 0 Cyrillic across all Z1 scripts, JSONs, and z1_collisions.json.
"""

import json
import math
import os
import re
import struct
import sys
import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = os.path.dirname(BASE_DIR)
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
for _p in (REDZONE_DIR, V300_DIR, BASE_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import redzone_common as rc
import baunatal_core_fsb_utils as fsu

DATA_JSON = os.path.join(BASE_DIR, "z1_data.json")
ASPH_NPY = os.path.join(BASE_DIR, "z1_asph_grid.npy")
ASPH_META = os.path.join(BASE_DIR, "z1_asph_meta.json")
CYRILLIC_RE = re.compile(r"[\u0400-\u04FF]")
TREE_BAD = ("tree", "canopy", "bark", "trunk", "leaf", "birch", "linden", "maple", "oak_tree")


def _read_glb(path):
    with open(path, "rb") as f:
        data = f.read()
    magic, version, _ = struct.unpack_from("<III", data, 0)
    assert magic == 0x46546C67 and version == 2, f"Bad GLB header: {path}"
    jlen, jtype = struct.unpack_from("<II", data, 12)
    assert jtype == 0x4E4F534A
    jstr = data[20 : 20 + jlen].decode("utf-8")
    gltf = json.loads(jstr)
    blen, btype = struct.unpack_from("<II", data, 20 + jlen)
    assert btype == 0x004E4942
    bdata = data[28 + jlen : 28 + jlen + blen]
    return len(data), jstr, gltf, bdata


def _read_accessor(gltf, bdata, acc_idx):
    acc = gltf["accessors"][acc_idx]
    bv = gltf["bufferViews"][acc["bufferView"]]
    off = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
    ctype = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}[acc["componentType"]]
    ncomp = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[acc["type"]]
    cnt = acc["count"]
    arr = np.frombuffer(bdata, dtype=ctype, count=cnt * ncomp, offset=off)
    return arr.reshape(cnt, ncomp) if ncomp > 1 else arr


def audit_sector(sid, sec, asph_grid, meta, ts_ref):
    glb_path = os.path.join(rc.LANDMARKS_DIR, f"{sid}.glb")
    ok, rep = rc.validate_glb_hard_gates(glb_path, max_mib=3.45)
    assert ok, f"validate_glb_hard_gates failed for {sid}: {rep}"

    size_b, jstr, gltf, bdata = _read_glb(glb_path)
    mat_names = [m.get("name", "") for m in gltf.get("materials", [])]

    # Mandatory shared materials on all 3 building GLBs
    if sid != "bz_z1_streetscape_roundabouts":
        for req in ("THA7WindowAtlasDE", "SpandrelPanelDE", "GarageDoorSteelDE"):
            assert any(mn == req or mn.startswith(req + ".") for mn in mat_names), (
                f"{sid}: missing mandatory material {req} in {mat_names}"
            )

    # Zero tree materials & zero baked emissiveFactor
    for m in gltf.get("materials", []):
        mn = m.get("name", "").lower()
        assert not any(bad in mn for bad in TREE_BAD), f"{sid}: forbidden tree material {m.get('name')}"
        ef = m.get("emissiveFactor", [0.0, 0.0, 0.0])
        assert max(ef) <= 1e-4, f"{sid}: non-zero emissiveFactor {ef} on {m.get('name')}"

    # Actual exported GLB triangle road-covering check (ground-level triangles only; footbridge overhead >= 5.2m!)
    anc_x, anc_z = float(sec["anchor"][0]), float(sec["anchor"][1])
    anc_y = ts_ref.hgt_at(anc_x, anc_z)
    gx0, gz0, res = float(meta["x0"]), float(meta["z0"]), float(meta["res"])
    nx, nz = int(meta["nx"]), int(meta["nz"])

    total_tris = 0
    road_hits = 0
    overpass_min_clearance = 999.0

    for mesh in gltf.get("meshes", []):
        for prim in mesh.get("primitives", []):
            pos = _read_accessor(gltf, bdata, prim["attributes"]["POSITION"])
            idx = _read_accessor(gltf, bdata, prim["indices"]).reshape(-1, 3)
            total_tris += len(idx)
            tris = pos[idx]
            cen = tris.mean(axis=1)
            cwx = anc_x + cen[:, 0]
            cwz = anc_z + cen[:, 2]
            cwy = anc_y + cen[:, 1]

            ixs = np.round((cwx - gx0) / res).astype(np.int32)
            izs = np.round((cwz - gz0) / res).astype(np.int32)
            inb = (ixs >= 0) & (ixs < nx) & (izs >= 0) & (izs < nz)
            on_asph = np.zeros(len(cen), dtype=bool)
            on_asph[inb] = asph_grid[izs[inb], ixs[inb]]

            if on_asph.any():
                hit_indices = np.where(on_asph)[0]
                for hi in hit_indices:
                    wx = float(cwx[hi])
                    wz = float(cwz[hi])
                    wy = float(cwy[hi])
                    y_road = ts_ref.surface_y(wx, wz, mode="road")
                    clear = wy - y_road
                    if clear >= 5.20:
                        # Valid overhead pedestrian bridge structure!
                        overpass_min_clearance = min(overpass_min_clearance, clear)
                    else:
                        road_hits += 1

    return {
        "id": sid,
        "glb": glb_path,
        "size_mib": round(size_b / 1048576.0, 3),
        "tris": total_tris,
        "images": rep["image_count"],
        "materials": len(mat_names),
        "road_hits": road_hits,
        "overpass_min_clearance_m": None if overpass_min_clearance > 100.0 else round(overpass_min_clearance, 2),
        "masks": len(sec["masks"]),
    }


def audit_zero_cyrillic_files():
    check_paths = [os.path.join(rc.COLLISION_DIR, "z1_collisions.json")]
    for fn in sorted(os.listdir(BASE_DIR)):
        if fn.endswith((".py", ".json")):
            check_paths.append(os.path.join(BASE_DIR, fn))
    for p in check_paths:
        if os.path.exists(p):
            txt = open(p, "r", encoding="utf-8").read()
            assert not CYRILLIC_RE.search(txt), f"Cyrillic found in {p}"


def verify_and_register_landmarks(data):
    secs = data["sectors"]
    replaced_ids = set(data["replaced_ids"])
    own_ids = set(secs.keys())
    drop_ids = replaced_ids | own_ids

    with open(rc.LANDMARKS_JSON, "r", encoding="utf-8") as f:
        lm = json.load(f)
    kept = [b for b in lm.get("buildings", []) if b.get("id") not in drop_ids]

    other_masks = []
    for b in kept:
        bid = b.get("id", "")
        for m in ([b["mask"]] if b.get("mask") else []) + b.get("masks", []):
            other_masks.append((bid, float(m["minX"]), float(m["maxX"]), float(m["minZ"]), float(m["maxZ"])))

    entries = []
    for sid, sec in secs.items():
        for m in sec["masks"]:
            for obid, ox0, ox1, oz0, oz1 in other_masks:
                if m["maxX"] > ox0 and m["minX"] < ox1 and m["maxZ"] > oz0 and m["minZ"] < oz1:
                    raise AssertionError(
                        f"MASK OVERLAP between {sid} {m} and retained {obid} [{ox0}..{ox1}]x[{oz0}..{oz1}]!"
                    )
        entry = {
            "id": sid,
            "glb": f"landmarks/{sid}.glb",
            "x": float(sec["anchor"][0]),
            "z": float(sec["anchor"][1]),
            "yOffset": 0.0,
            "groundAnchor": [float(sec["anchor"][0]), float(sec["anchor"][1])],
            "yawDeg": 0.0,
            "scale": 1.0,
            "radius": float(sec["radius"]),
            "masks": sec["masks"],
        }
        assert not CYRILLIC_RE.search(json.dumps(entry, ensure_ascii=False))
        entries.append(entry)

    total_after = rc.update_landmarks_locked(entries, ids_to_remove=list(replaced_ids))
    return total_after, len(kept), len(entries)


def main():
    with open(DATA_JSON, "r", encoding="utf-8") as f:
        data = json.load(f)
    asph_grid = np.load(ASPH_NPY)
    with open(ASPH_META, "r", encoding="utf-8") as f:
        meta = json.load(f)
    ts_ref = fsu.FSBSurfaceSampler(rc.ZONES["Z1"]["tiles"], -200.0, -500.0, roi=(-470.0, 165.0, -830.0, -100.0))

    print("=== HARD-GATE AUDIT FOR Z1 (bz_west_ring_parkstadion) ===")
    audit_zero_cyrillic_files()
    reports = []
    total_road_hits = 0
    for sid, sec in data["sectors"].items():
        r = audit_sector(sid, sec, asph_grid, meta, ts_ref)
        reports.append(r)
        total_road_hits += r["road_hits"]
        ov_s = f" overpass_clear={r['overpass_min_clearance_m']}m" if r["overpass_min_clearance_m"] else ""
        print(
            f"  [{'PASS' if r['road_hits'] == 0 else 'FAIL'}] {sid:32s} {r['size_mib']:.3f} MiB  "
            f"tris={r['tris']:6d}  imgs={r['images']:2d}  mats={r['materials']:2d}  masks={r['masks']:3d}  "
            f"road_hits={r['road_hits']}{ov_s}"
        )

    assert total_road_hits == 0, f"ROAD COVERING GATE FAILED: total_road_hits={total_road_hits}!"
    total_after, kept_cnt, added_cnt = verify_and_register_landmarks(data)
    print(f"\nREGISTERED {added_cnt} Z1 sectors (replaced {data['replaced_ids']}), retained={kept_cnt}, total={total_after}, 0 mask overlaps!")

    out_rep = {
        "zone": "Z1",
        "zone_id": data["zone_id"],
        "replaced_ids": data["replaced_ids"],
        "retained_count": kept_cnt,
        "total_landmarks_after": total_after,
        "total_road_hits": total_road_hits,
        "cyrillic_hits": 0,
        "mask_overlaps": 0,
        "sectors": reports,
    }
    rep_path = os.path.join(BASE_DIR, "z1_audit_report.json")
    with open(rep_path, "w", encoding="utf-8") as f:
        json.dump(out_rep, f, indent=2, ensure_ascii=True)
    print(f"Saved Z1 audit report: {rep_path}")


if __name__ == "__main__":
    main()
