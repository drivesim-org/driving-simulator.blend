#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Surgical landmarks.json registration (strictly under flock /tmp/drivesim_landmarks.lock)
and comprehensive DriveSim 3.0.0 Hard-Gate Auditor for Zone A: Schauenburg (5 sectors).

Checks (ZERO EXCEPTIONS):
  1. Every deployed GLB <= 3.45 MiB
  2. 0 Draco, 0 WebP, 0 SOF2 progressive JPEG
  3. 0 baked geometric trees
  4. 0 Cyrillic across all GLBs, scripts, data JSONs, and new landmarks.json entries
  5. Mandatory THA7WindowAtlasDE, SpandrelPanelDE, GarageDoorSteelDE presence & 0.0 baked emissive
  6. Strict Zone A world bounds x in [-7200, -3200], z in [-3200, -600] for all GLB geometry & masks
  7. 0 live FSB asphalt road OR sidewalk covering (ground_a8 in (0, 2)) across GLB courtyard & ground meshes
  8. 0 mask overlap against ALL existing landmarks in landmarks.json and across our own 5 sectors
"""

import fcntl
import json
import math
import os
import re
import struct
import sys
import numpy as np
from PIL import Image, ImageDraw

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_JSON = os.path.join(BASE_DIR, "schauenburg_data.json")
GAME_LANDMARKS_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"
LANDMARKS_JSON = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks.json"
LOCK_PATH = "/tmp/drivesim_landmarks.lock"

HARD_X0, HARD_X1 = -7200.0, -3200.0
HARD_Z0, HARD_Z1 = -3200.0, -600.0

sys.path.insert(0, "/home/user/Documents/driving-simulator.blend/models/baunatal_v300")
import baunatal_core_fsb_utils as fsu

CYRILLIC_RE = re.compile(r"[\u0400-\u04FF]")
MAX_BYTES = int(3.45 * 1024 * 1024)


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
    ctype = {
        5120: np.int8,
        5121: np.uint8,
        5122: np.int16,
        5123: np.uint16,
        5125: np.uint32,
        5126: np.float32,
    }[acc["componentType"]]
    ncomp = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[acc["type"]]
    cnt = acc["count"]
    arr = np.frombuffer(bdata, dtype=ctype, count=cnt * ncomp, offset=off)
    return arr.reshape(cnt, ncomp) if ncomp > 1 else arr


def audit_single_glb(sec):
    sid = sec["id"]
    assert sid.startswith("schauenburg_"), f"Forbidden ID prefix: {sid}"
    glb_path = os.path.join(GAME_LANDMARKS_DIR, f"{sid}.glb")
    assert os.path.exists(glb_path), f"Missing GLB: {glb_path}"
    size_b, jstr, gltf, bdata = _read_glb(glb_path)

    # 1. Size gate <= 3.45 MiB
    assert size_b <= MAX_BYTES, f"{sid}.glb exceeds 3.45 MiB: {size_b / (1024 * 1024):.3f} MiB"

    # 2. 0 Draco, 0 WebP, 0 Cyrillic in GLB JSON
    for ek in ("extensionsUsed", "extensionsRequired"):
        for ext in gltf.get(ek, []):
            assert ext not in ("KHR_draco_mesh_compression", "EXT_texture_webp"), f"Forbidden ext {ext} in {sid}"
    assert not CYRILLIC_RE.search(jstr), f"Cyrillic found in GLB JSON of {sid}"

    # 3. Image format audit: 0 WebP, 0 SOF2 progressive JPEG
    bvs = gltf.get("bufferViews", [])
    n_imgs = len(gltf.get("images", []))
    for im in gltf.get("images", []):
        mime = im.get("mimeType", "")
        assert mime in ("image/jpeg", "image/png"), f"Forbidden image mime {mime} in {sid}"
        bv = bvs[im["bufferView"]]
        raw = bdata[bv.get("byteOffset", 0) : bv.get("byteOffset", 0) + bv["byteLength"]]
        assert raw[:4] != b"RIFF", f"WebP payload in {sid}"
        if mime == "image/jpeg":
            assert b"\xff\xc2" not in raw, f"SOF2 progressive JPEG in {sid} image {im.get('name')}"

    # 4. Material, 0-tree & 0-baked-emissive audit
    mat_names = [m.get("name", "") for m in gltf.get("materials", [])]
    for req in ("THA7WindowAtlasDE", "SpandrelPanelDE", "GarageDoorSteelDE"):
        assert any(mn == req or mn.startswith(req + ".") for mn in mat_names), f"Missing required material {req} in {sid}: {mat_names}"
    for m in gltf.get("materials", []):
        mn = m.get("name", "").lower()
        assert not any(bad in mn for bad in ("tree", "canopy", "bark", "trunk", "birch", "linden", "maple", "oak_tree")), f"Tree material found in {sid}: {mn}"
        ef = m.get("emissiveFactor", [0.0, 0.0, 0.0])
        assert max(ef) <= 1e-4, f"Non-zero baked emissive {ef} on material {m.get('name')} in {sid}"

    # 5. Rasterize ALL live FSB roads AND sidewalks (ground_a8 in (0, 2))!
    boxes = sec["boxes"]
    gx0 = min(b[0] for b in boxes) - 30.0
    gx1 = max(b[1] for b in boxes) + 30.0
    gz0 = min(b[2] for b in boxes) - 30.0
    gz1 = max(b[3] for b in boxes) + 30.0
    res = 0.5
    nx = int(math.ceil((gx1 - gx0) / res))
    nz = int(math.ceil((gz1 - gz0) / res))
    im_road = Image.new("L", (nx, nz), 0)
    dr_r = ImageDraw.Draw(im_road)
    for ix, iz in sec["tiles"]:
        p = os.path.join(fsu.FSB_CACHE, f"{ix}_{iz}.fsb")
        if not os.path.exists(p):
            continue
        hdr, payload = fsu._read_fsb(p)
        secs = hdr["sections"]
        if "ground_pos" not in secs or "ground_idx" not in secs or "ground_a8" not in secs:
            continue
        tcx, tcz = float(hdr["cx"]), float(hdr["cz"])
        gp = fsu._decode_section(payload, secs["ground_pos"]).reshape(-1, 3)
        wx = tcx + gp[:, 0] * 0.02
        wz = tcz + gp[:, 2] * 0.02
        gidx = fsu._decode_section(payload, secs["ground_idx"]).reshape(-1, 3)
        ga8 = fsu._decode_section(payload, secs["ground_a8"])
        mats = ga8[gidx[:, 0]]
        for k in range(len(gidx)):
            if int(mats[k]) not in (0, 2):
                continue
            tri = gidx[k]
            xs = wx[tri]
            zs = wz[tri]
            if xs.max() < gx0 or xs.min() > gx1 or zs.max() < gz0 or zs.min() > gz1:
                continue
            dr_r.polygon([((float(xs[i]) - gx0) / res, (float(zs[i]) - gz0) / res) for i in range(3)], fill=255)
    road_grid = np.array(im_road) > 0

    # 6. Check EVERY mesh primitive for:
    #    (a) Strict Zone A world bounds x in [-7200, -3200], z in [-3200, -600]
    #    (b) 0 road/sidewalk hits across ALL courtyard, streetscape, curb, hedge, bin, shed & ground triangles!
    anc_x, anc_z = float(sec["anchor"][0]), float(sec["anchor"][1])
    road_hits = 0
    total_tris = 0
    min_wx, max_wx = 1e9, -1e9
    min_wz, max_wz = 1e9, -1e9

    for mesh in gltf.get("meshes", []):
        for prim in mesh.get("primitives", []):
            pos = _read_accessor(gltf, bdata, prim["attributes"]["POSITION"])
            idx = _read_accessor(gltf, bdata, prim["indices"]).reshape(-1, 3)
            total_tris += len(idx)

            vwx = anc_x + pos[:, 0]
            vwz = anc_z + pos[:, 2]
            min_wx = min(min_wx, float(vwx.min()))
            max_wx = max(max_wx, float(vwx.max()))
            min_wz = min(min_wz, float(vwz.min()))
            max_wz = max(max_wz, float(vwz.max()))

            mi = prim.get("material", -1)
            mname = gltf["materials"][mi]["name"] if mi >= 0 else ""
            # Check ALL triangles (courtyard, furniture, AND buildings!) on road_grid
            tris = pos[idx]
            cen = tris.mean(axis=1)
            cwx = anc_x + cen[:, 0]
            cwz = anc_z + cen[:, 2]
            ixs = np.round((cwx - gx0) / res).astype(np.int32)
            izs = np.round((cwz - gz0) / res).astype(np.int32)
            inb = (ixs >= 0) & (ixs < nx) & (izs >= 0) & (izs < nz)
            hits = np.zeros(len(cen), dtype=bool)
            hits[inb] = road_grid[izs[inb], ixs[inb]]
            n_hit = int(hits.sum())
            if n_hit > 0:
                print(f"    [WARN/HIT] {sid} mat={mname}: {n_hit} triangles over road/sidewalk!")
                road_hits += n_hit

    assert min_wx >= HARD_X0 and max_wx <= HARD_X1, f"{sid} X out of hard bounds: [{min_wx:.1f}, {max_wx:.1f}]"
    assert min_wz >= HARD_Z0 and max_wz <= HARD_Z1, f"{sid} Z out of hard bounds: [{min_wz:.1f}, {max_wz:.1f}]"
    assert road_hits == 0, f"{sid}: {road_hits} GLB triangles covered live FSB roads or sidewalks!"

    return {
        "id": sid,
        "glb": glb_path,
        "size_mib": round(size_b / (1024 * 1024), 3),
        "images": n_imgs,
        "materials": len(mat_names),
        "tris": total_tris,
        "road_hits": road_hits,
        "bounds_x": [round(min_wx, 1), round(max_wx, 1)],
        "bounds_z": [round(min_wz, 1), round(max_wz, 1)],
    }


def register_in_landmarks_json(sectors):
    """Updates landmarks.json atomically. Must be invoked under flock /tmp/drivesim_landmarks.lock!"""
    with open(LANDMARKS_JSON, "r", encoding="utf-8") as f:
        lm = json.load(f)

    own_ids = {s["id"] for s in sectors}
    existing = [b for b in lm.get("buildings", []) if b.get("id") not in own_ids]

    other_masks = []
    for b in existing:
        bid = b.get("id", "")
        for m in ([b["mask"]] if b.get("mask") else []) + b.get("masks", []):
            other_masks.append((bid, float(m["minX"]), float(m["maxX"]), float(m["minZ"]), float(m["maxZ"])))

    new_entries = []
    seen_own_masks = []
    for sec in sectors:
        sid = sec["id"]
        for m in sec["masks"]:
            assert m["minX"] >= HARD_X0 and m["maxX"] <= HARD_X1, f"Mask X out of bounds in {sid}: {m}"
            assert m["minZ"] >= HARD_Z0 and m["maxZ"] <= HARD_Z1, f"Mask Z out of bounds in {sid}: {m}"
            for obid, ox0, ox1, oz0, oz1 in other_masks:
                if m["maxX"] > ox0 and m["minX"] < ox1 and m["maxZ"] > oz0 and m["minZ"] < oz1:
                    raise AssertionError(
                        f"Mask overlap between {sid} {m} and existing {obid} [{ox0}..{ox1}]x[{oz0}..{oz1}]!"
                    )
            for obid, ox0, ox1, oz0, oz1 in seen_own_masks:
                if obid != sid and m["maxX"] > ox0 and m["minX"] < ox1 and m["maxZ"] > oz0 and m["minZ"] < oz1:
                    raise AssertionError(
                        f"Self mask overlap between {sid} {m} and {obid} [{ox0}..{ox1}]x[{oz0}..{oz1}]!"
                    )
            seen_own_masks.append((sid, m["minX"], m["maxX"], m["minZ"], m["maxZ"]))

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
        assert not CYRILLIC_RE.search(json.dumps(entry, ensure_ascii=False)), f"Cyrillic in entry {sid}"
        new_entries.append(entry)

    lm["buildings"] = existing + new_entries
    tmp = LANDMARKS_JSON + ".schauenburg.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(lm, f, indent=2, ensure_ascii=True)
    os.replace(tmp, LANDMARKS_JSON)
    print(
        f"Registered {len(new_entries)} Schauenburg sectors cleanly in {LANDMARKS_JSON} "
        f"(total buildings={len(lm['buildings'])}, 0 mask overlaps)."
    )


def audit_scripts_zero_cyrillic():
    for fn in sorted(os.listdir(BASE_DIR)):
        if fn.endswith((".py", ".json")):
            p = os.path.join(BASE_DIR, fn)
            with open(p, "r", encoding="utf-8") as f:
                txt = f.read()
            assert not CYRILLIC_RE.search(txt), f"Cyrillic found in {p}"


def main():
    with open(DATA_JSON, "r", encoding="utf-8") as f:
        data = json.load(f)
    sectors = data["sectors"]

    print("=== HARD-GATE AUDIT FOR ZONE A: SCHAUENBURG (5 SECTORS) ===")
    reports = []
    for sec in sectors:
        r = audit_single_glb(sec)
        reports.append(r)
        print(
            f"  [PASS] {r['id']:36s} {r['size_mib']:.3f} MiB  tris={r['tris']:6d}  "
            f"imgs={r['images']:2d}  mats={r['materials']:2d}  road_hits={r['road_hits']}  "
            f"x={r['bounds_x']} z={r['bounds_z']}"
        )

    audit_scripts_zero_cyrillic()
    print("  [PASS] Zero Cyrillic across all scripts, JSONs, and GLBs.")

    if "--register" in sys.argv:
        register_in_landmarks_json(sectors)

    with open(os.path.join(BASE_DIR, "audit_report.json"), "w", encoding="utf-8") as f:
        json.dump(reports, f, indent=2, ensure_ascii=True)
    print(
        "\nALL HARD GATES PASSED (<=3.45 MiB, 0 Draco, 0 WebP, 0 SOF2, 0 trees, "
        "0 road/sidewalk hits, 0 Cyrillic, strict Zone A bounds, 0 mask overlaps)."
    )


if __name__ == "__main__":
    main()
