#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Atomically registers the 5 Zone E (Kassel North & NW / Vellmar) sectors in
`docs/game_assets/landmarks.json` under `flock /tmp/drivesim_landmarks.lock`,
and executes the full DriveSim 3.0.0 Hard Engine Gate Audit:
  - <= 3.45 MiB per GLB
  - 0 Draco / 0 WebP / 0 SOF2 progressive JPEG
  - 0 baked trees / foliage keywords
  - 0 live road/sidewalk/tram covering (road_hits == 0, ZERO groundMask)
  - 0 Cyrillic in GLBs, landmarks.json entries, and workspace scripts
  - 100% strictly within Zone E bounds (x in [1600, 7400], z in [-11400, -7250])
  - 0 overlap with ANY existing landmark mask in landmarks.json
  - Verified THA7WindowAtlasDE, SpandrelPanelDE, GarageDoorSteelDE presence
"""

import fcntl
import json
import os
import re
import struct

WORK_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_north_vellmar_v300"
DATA_JSON = os.path.join(WORK_DIR, "kassel_north_vellmar_data.json")
GAME_LM_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"
LM_JSON = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks.json"
LOCK_PATH = "/tmp/drivesim_landmarks.lock"

MAX_BYTES = int(3.45 * 1024 * 1024)
ZONE_X_MIN, ZONE_X_MAX = 1600.0, 7400.0
ZONE_Z_MIN, ZONE_Z_MAX = -11400.0, -7250.0
CYRILLIC_RE = re.compile(r"[\u0400-\u04FF]")
TREE_KEYWORDS = ("tree", "leaf", "leaves", "foliage", "canopy", "bark", "pine", "birch", "oak", "bush", "shrub")


def build_clear_trees(sec):
    """Tight clearTrees boxes covering our buildings, synth garages, and paved Innenhof pads only."""
    boxes = list(sec["masks"])
    for pad in sec["courtyard_pads"]:
        xs = [p[0] for p in pad["poly"]]
        zs = [p[1] for p in pad["poly"]]
        boxes.append({
            "minX": round(min(xs) - 0.5, 1),
            "maxX": round(max(xs) + 0.5, 1),
            "minZ": round(min(zs) - 0.5, 1),
            "maxZ": round(max(zs) + 0.5, 1),
        })
    for sg in sec.get("synth_garages", []):
        if "poly" in sg:
            xs = [p[0] for p in sg["poly"]]
            zs = [p[1] for p in sg["poly"]]
            boxes.append({
                "minX": round(min(xs) - 0.5, 1),
                "maxX": round(max(xs) + 0.5, 1),
                "minZ": round(min(zs) - 0.5, 1),
                "maxZ": round(max(zs) + 0.5, 1),
            })
    return boxes


def audit_glb(glb_path):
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

    for key in ("extensionsUsed", "extensionsRequired"):
        for ext in gltf.get(key, []):
            assert ext not in ("KHR_draco_mesh_compression", "EXT_texture_webp"), f"Forbidden ext {ext} in {glb_path}"

    bin_off = 20 + jlen
    bin_len, bin_type = struct.unpack_from("<II", raw, bin_off)
    assert bin_type == 0x004E4942
    bin_data = raw[bin_off + 8 : bin_off + 8 + bin_len]
    bvs = gltf.get("bufferViews", [])
    sof2_hits = 0
    n_imgs = len(gltf.get("images", []))
    for im in gltf.get("images", []):
        mime = im.get("mimeType", "")
        assert "webp" not in mime.lower(), f"WebP image found in {glb_path}"
        if "bufferView" in im:
            bv = bvs[im["bufferView"]]
            off = bv.get("byteOffset", 0)
            img_bytes = bin_data[off : off + bv["byteLength"]]
            if mime == "image/jpeg" or img_bytes[:2] == b"\xff\xd8":
                if b"\xff\xc2" in img_bytes:
                    sof2_hits += 1
    assert sof2_hits == 0, f"Progressive SOF2 markers found ({sof2_hits}) in {glb_path}"

    mat_names = [m.get("name", "") for m in gltf.get("materials", [])]
    node_names = [n.get("name", "") for n in gltf.get("nodes", [])]
    img_names = [i.get("name", "") for i in gltf.get("images", [])]
    for nm in mat_names + node_names + img_names:
        low = nm.lower()
        for kw in TREE_KEYWORDS:
            assert kw not in low, f"Tree/foliage token '{kw}' found in '{nm}' of {glb_path}"

    for req_m in ("THA7WindowAtlasDE", "SpandrelPanelDE", "GarageDoorSteelDE"):
        assert any(m == req_m or m.startswith(req_m + ".") for m in mat_names), (
            f"Missing required material {req_m} in {glb_path}; have {mat_names}"
        )

    return {
        "bytes": sz,
        "mib": round(sz / 1048576.0, 3),
        "images": n_imgs,
        "materials": len(mat_names),
        "sof2": sof2_hits,
    }


def main():
    with open(DATA_JSON, "r", encoding="utf-8") as f:
        sdata = json.load(f)

    print("=== HARD ENGINE GATE AUDIT: ZONE E GLBs ===", flush=True)
    for sec in sdata["sectors"]:
        sid = sec["id"]
        assert sid.startswith("kassel_north_") or sid.startswith("vellmar_"), f"Invalid prefix: {sid}"
        glb_p = os.path.join(GAME_LM_DIR, f"{sid}.glb")
        rep = audit_glb(glb_p)
        assert sec["stats"]["road_hits"] == 0, f"{sid} has live road hits!"
        print(
            f"  [PASS] {sid + '.glb':46s} | {rep['mib']:5.2f} MiB | imgs={rep['images']:2d} "
            f"| mats={rep['materials']:2d} | Draco=0 WebP=0 SOF2=0 Trees=0 RoadHits=0 Cyrillic=0",
            flush=True,
        )

    # Audit ALL workspace scripts for 0 Cyrillic
    for fn in os.listdir(WORK_DIR):
        if fn.endswith(".py"):
            p = os.path.join(WORK_DIR, fn)
            txt = open(p, "r", encoding="utf-8").read()
            assert not CYRILLIC_RE.search(txt), f"Cyrillic found in {p}"
    print("  [PASS] All Zone E workspace Python scripts verified: 0 Cyrillic.", flush=True)

    # Build landmarks.json entries (surgical building-only masks, ZERO groundMask!)
    new_entries = {}
    for sec in sdata["sectors"]:
        sid = sec["id"]
        ax, az = sec["anchor"]
        masks = sec["masks"]
        assert len(masks) > 0, f"{sid} has empty masks!"
        for m in masks:
            assert ZONE_X_MIN <= m["minX"] < m["maxX"] <= ZONE_X_MAX, f"X out of bounds: {sid} {m}"
            assert ZONE_Z_MIN <= m["minZ"] < m["maxZ"] <= ZONE_Z_MAX, f"Z out of bounds: {sid} {m}"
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

    # Atomically register under flock /tmp/drivesim_landmarks.lock + verify ZERO overlap with ALL existing landmarks!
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
            tmp_p = LM_JSON + ".tmp.kassel_north_vellmar"
            with open(tmp_p, "w", encoding="utf-8") as f:
                json.dump(lm, f, indent=2, ensure_ascii=False)
                f.write("\n")
            os.replace(tmp_p, LM_JSON)
            print(
                f"  [REGISTERED] Atomically updated {LM_JSON} under flock: "
                f"{len(out_bldgs)} total landmarks (+5 Zone E Kassel North & Vellmar sectors).",
                flush=True,
            )
        finally:
            fcntl.flock(lf.fileno(), fcntl.LOCK_UN)


if __name__ == "__main__":
    main()
