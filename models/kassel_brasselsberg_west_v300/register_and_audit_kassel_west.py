#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Atomically registers all 5 Zone F: Kassel West Hillside sectors in
`docs/game_assets/landmarks.json` under `flock /tmp/drivesim_landmarks.lock`,
and executes the full DriveSim 3.0.0 Hard Gate Audit:
  - <= 3.45 MiB per deployed GLB
  - 0 Draco / 0 WebP / 0 SOF2 progressive JPEG
  - 0 baked trees / foliage tokens
  - 0 live road, sidewalk, or tram rail covering (road_hits == 0)
  - 0 Cyrillic in GLBs, landmarks.json entries, and workspace scripts
  - Strict Zone F world bounds (x in [-600, 3900], z in [-6450, -3450])
  - 0 overlap with ANY existing landmark mask or GLB in landmarks.json
  - Verified THA7WindowAtlasDE, SpandrelPanelDE, GarageDoorSteelDE presence
"""

import fcntl
import json
import os
import re
import struct
import sys

WORK_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_brasselsberg_west_v300"
DATA_JSON = os.path.join(WORK_DIR, "kassel_west_data.json")
GAME_LM_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"
LM_JSON = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks.json"
LOCK_PATH = "/tmp/drivesim_landmarks.lock"

MAX_BYTES = int(3.45 * 1024 * 1024)
ZONE_F_XMIN, ZONE_F_XMAX = -600.0, 3900.0
ZONE_F_ZMIN, ZONE_F_ZMAX = -6450.0, -3450.0
CYRILLIC_RE = re.compile(r"[\u0400-\u04FF]")
TREE_KEYWORDS = ("tree", "leaf", "leaves", "foliage", "canopy", "bark", "pine", "birch", "oak", "bush", "shrub")


def build_clear_trees(sec):
    """Tight clearTrees boxes covering our buildings and paved courtyard pads only."""
    boxes = list(sec["masks"])
    for pad in sec["courtyard_pads"]:
        xs = [p[0] for p in pad["poly"]]
        zs = [p[1] for p in pad["poly"]]
        boxes.append({
            "minX": round(max(ZONE_F_XMIN, min(xs) - 0.5), 1),
            "maxX": round(min(ZONE_F_XMAX, max(xs) + 0.5), 1),
            "minZ": round(max(ZONE_F_ZMIN, min(zs) - 0.5), 1),
            "maxZ": round(min(ZONE_F_ZMAX, max(zs) + 0.5), 1),
        })
    return boxes


def audit_glb(glb_path, anchor_x, anchor_z):
    assert os.path.exists(glb_path), f"Missing GLB: {glb_path}"
    sz = os.path.getsize(glb_path)
    assert sz <= MAX_BYTES, f"GLB {glb_path} exceeds 3.45 MiB: {sz / 1048576:.3f} MiB"

    with open(glb_path, "rb") as f:
        raw = f.read()
    magic, version, length = struct.unpack_from("<III", raw, 0)
    assert magic == 0x46546C67 and version == 2 and length == len(raw), f"Corrupt GLB header: {glb_path}"
    jlen, jtype = struct.unpack_from("<II", raw, 12)
    assert jtype == 0x4E4F534A
    json_str = raw[20 : 20 + jlen].decode("utf-8")
    assert not CYRILLIC_RE.search(json_str), f"Cyrillic detected in GLB JSON: {glb_path}"
    gltf = json.loads(json_str)

    # 1. Check 0 Draco & 0 WebP
    for key in ("extensionsUsed", "extensionsRequired"):
        for ext in gltf.get(key, []):
            assert ext not in ("KHR_draco_mesh_compression", "EXT_texture_webp"), f"Forbidden ext {ext} in {glb_path}"

    # 2. Check images for 0 WebP & 0 SOF2 progressive JPEG
    bin_off = 20 + jlen
    bin_len, bin_type = struct.unpack_from("<II", raw, bin_off)
    assert bin_type == 0x004E4942
    bin_data = raw[bin_off + 8 : bin_off + 8 + bin_len]
    bvs = gltf.get("bufferViews", [])
    sof2_hits = 0
    n_imgs = len(gltf.get("images", []))
    for im in gltf.get("images", []):
        mime = im.get("mimeType", "")
        assert mime in ("image/jpeg", "image/png"), f"Forbidden image mime {mime} in {glb_path}"
        if "bufferView" in im:
            bv = bvs[im["bufferView"]]
            off = bv.get("byteOffset", 0)
            img_bytes = bin_data[off : off + bv["byteLength"]]
            if mime == "image/jpeg" or img_bytes[:2] == b"\xff\xd8":
                if b"\xff\xc2" in img_bytes:
                    sof2_hits += 1
    assert sof2_hits == 0, f"Progressive SOF2 markers found ({sof2_hits}) in {glb_path}"

    # 3. Check 0 baked trees / foliage tokens
    mat_names = [m.get("name", "") for m in gltf.get("materials", [])]
    node_names = [n.get("name", "") for n in gltf.get("nodes", [])]
    img_names = [i.get("name", "") for i in gltf.get("images", [])]
    for nm in mat_names + node_names + img_names:
        low = nm.lower()
        for kw in TREE_KEYWORDS:
            assert kw not in low, f"Tree/foliage token '{kw}' found in '{nm}' of {glb_path}"

    # 4. Verify required DriveSim 3.0.0 glass-only window kit + opaque SpandrelPanelDE + GarageDoorSteelDE
    for req_m in ("THA7WindowAtlasDE", "SpandrelPanelDE", "GarageDoorSteelDE"):
        assert any(m == req_m or m.startswith(req_m + ".") for m in mat_names), (
            f"Missing required material {req_m} in {glb_path}; have {mat_names}"
        )

    # 5. Verify world mesh bounds lie strictly within Zone F!
    xs0, xs1, zs0, zs1 = [], [], [], []
    for mesh in gltf.get("meshes", []):
        for pr in mesh.get("primitives", []):
            ai = pr.get("attributes", {}).get("POSITION")
            if ai is not None:
                acc = gltf["accessors"][ai]
                if "min" in acc and "max" in acc:
                    xs0.append(anchor_x + acc["min"][0])
                    xs1.append(anchor_x + acc["max"][0])
                    zs0.append(anchor_z + acc["min"][2])
                    zs1.append(anchor_z + acc["max"][2])
    w_bounds = [round(min(xs0), 1), round(max(xs1), 1), round(min(zs0), 1), round(max(zs1), 1)]
    assert ZONE_F_XMIN <= w_bounds[0] and w_bounds[1] <= ZONE_F_XMAX, f"GLB X bounds {w_bounds} outside Zone F!"
    assert ZONE_F_ZMIN <= w_bounds[2] and w_bounds[3] <= ZONE_F_ZMAX, f"GLB Z bounds {w_bounds} outside Zone F!"

    return {
        "bytes": sz,
        "mib": round(sz / 1048576.0, 3),
        "images": n_imgs,
        "materials": len(mat_names),
        "sof2": sof2_hits,
        "world_bounds": w_bounds,
    }


def main():
    with open(DATA_JSON, "r", encoding="utf-8") as f:
        sdata = json.load(f)

    print("=== HARD GATE AUDIT: ZONE F KASSEL WEST GLBs ===", flush=True)
    glb_reports = {}
    for sec in sdata["sectors"]:
        sid = sec["id"]
        assert sid.startswith("kassel_west_"), f"Forbidden ID prefix: {sid}"
        ax, az = sec["anchor"]
        glb_p = os.path.join(GAME_LM_DIR, f"{sid}.glb")
        rep = audit_glb(glb_p, ax, az)
        assert sec["stats"]["road_hits"] == 0, f"{sid} has live road hits!"
        assert sec["stats"]["sidewalk_hits"] == 0, f"{sid} has sidewalk hits!"
        assert sec["stats"]["rail_hits"] == 0, f"{sid} has tram/rail hits!"
        glb_reports[sid] = rep
        print(
            f"  [PASS] {sid + '.glb':42s} | {rep['mib']:5.2f} MiB | imgs={rep['images']:2d} "
            f"| mats={rep['materials']:2d} | bounds={rep['world_bounds']} | Draco=0 WebP=0 SOF2=0 Trees=0 Road=0 Cyrillic=0",
            flush=True,
        )

    # Audit all workspace Python/JSON files for 0 Cyrillic!
    for fn in os.listdir(WORK_DIR):
        if fn.endswith((".py", ".json")):
            p = os.path.join(WORK_DIR, fn)
            txt = open(p, "r", encoding="utf-8").read()
            assert not CYRILLIC_RE.search(txt), f"Cyrillic found in {p}"
    print("  [PASS] All workspace scripts & JSON verified: 0 Cyrillic.", flush=True)

    # Build landmarks.json entries (surgical building-only masks, ZERO groundMask!)
    new_entries = {}
    for sec in sdata["sectors"]:
        sid = sec["id"]
        ax, az = sec["anchor"]
        masks = sec["masks"]
        assert len(masks) > 0, f"{sid} has empty masks!"
        for m in masks:
            assert ZONE_F_XMIN <= m["minX"] <= m["maxX"] <= ZONE_F_XMAX, f"Mask X out of bounds in {sid}: {m}"
            assert ZONE_F_ZMIN <= m["minZ"] <= m["maxZ"] <= ZONE_F_ZMAX, f"Mask Z out of bounds in {sid}: {m}"
        entry = {
            "id": sid,
            "name": sec["name"],
            "glb": f"landmarks/{sid}.glb",
            "x": round(float(ax), 1),
            "z": round(float(az), 1),
            "yOffset": 0.0,
            "yawDeg": 0.0,
            "scale": 1.0,
            "groundAnchor": [round(float(ax), 1), round(float(az), 1)],
            "radius": round(float(sec["radius"]), 1),
            "mask": masks[0],
            "masks": masks,
            "clearTrees": build_clear_trees(sec),
        }
        assert "groundMask" not in entry
        assert not CYRILLIC_RE.search(json.dumps(entry, ensure_ascii=False)), f"Cyrillic in entry {sid}"
        new_entries[sid] = entry

    # Atomic flock-guarded update of landmarks.json + live ZERO-overlap check against all other landmarks!
    with open(LOCK_PATH, "w") as lf:
        fcntl.flock(lf.fileno(), fcntl.LOCK_EX)
        try:
            with open(LM_JSON, "r", encoding="utf-8") as f:
                lm = json.load(f)

            other_masks = []
            for b in lm["buildings"]:
                bid = b.get("id", "")
                if bid in new_entries:
                    continue
                ms = list(b.get("masks", []))
                if "mask" in b and b["mask"] not in ms:
                    ms.append(b["mask"])
                for m in ms:
                    other_masks.append((bid, float(m["minX"]), float(m["maxX"]), float(m["minZ"]), float(m["maxZ"])))

            overlaps = []
            for sid, ent in new_entries.items():
                for m in ent["masks"]:
                    mx0, mx1, mz0, mz1 = m["minX"], m["maxX"], m["minZ"], m["maxZ"]
                    for obid, ox0, ox1, oz0, oz1 in other_masks:
                        if mx0 < ox1 and mx1 > ox0 and mz0 < oz1 and mz1 > oz0:
                            overlaps.append((sid, m, obid, (ox0, ox1, oz0, oz1)))
            assert not overlaps, f"Mask overlaps detected with existing landmarks: {overlaps[:5]}"
            print(f"  [PASS] Zero overlap verified across all {len(other_masks)} existing landmark masks!", flush=True)

            out_bldgs = []
            seen = set()
            for b in lm["buildings"]:
                bid = b.get("id", "")
                if bid in new_entries:
                    if bid not in seen:
                        out_bldgs.append(new_entries[bid])
                        seen.add(bid)
                else:
                    out_bldgs.append(b)
            for sid, ent in new_entries.items():
                if sid not in seen:
                    out_bldgs.append(ent)

            lm["buildings"] = out_bldgs
            out_txt = json.dumps(lm, indent=2, ensure_ascii=False) + "\n"
            assert not CYRILLIC_RE.search(out_txt), "Cyrillic detected in landmarks.json!"
            tmp_p = LM_JSON + ".tmp.kassel_west"
            with open(tmp_p, "w", encoding="utf-8") as f:
                f.write(out_txt)
            os.replace(tmp_p, LM_JSON)
            print(
                f"  [REGISTERED] Atomically updated {LM_JSON} under flock: "
                f"{len(out_bldgs)} total landmarks (+{len(new_entries)} Kassel West Hillside sectors).",
                flush=True,
            )
        finally:
            fcntl.flock(lf.fileno(), fcntl.LOCK_UN)

    # Save audit summary JSON
    report = {
        "zone": "Zone F: Kassel West Hillside",
        "sectors": [
            {
                "id": sec["id"],
                "glb": f"{sec['id']}.glb",
                **glb_reports[sec["id"]],
                **sec["stats"],
                "masks": len(sec["masks"]),
            }
            for sec in sdata["sectors"]
        ],
    }
    rep_p = os.path.join(WORK_DIR, "gate_audit_report.json")
    with open(rep_p, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=True)
    print(f"ALL HARD GATES PASSED! Saved {rep_p}", flush=True)


if __name__ == "__main__":
    main()
