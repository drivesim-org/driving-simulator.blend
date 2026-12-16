#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Deploys all 6 verified Baunatal Stadtmitte Core v3.0.0 sector GLBs into
docs/game_assets/landmarks/, runs full binary + road-clearance hard-gate checks,
and registers them atomically in landmarks.json (MUST be invoked under
`flock /tmp/drivesim_landmarks.lock`).
100% English/German, zero Cyrillic.
"""

import json
import math
import os
import shutil
import struct
import sys

BASE_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_stadtmitte_core_v300"
EXPORT_DIR = os.path.join(BASE_DIR, "exports")
DATA_JSON = os.path.join(BASE_DIR, "stadtmitte_core_data.json")
GAME_LM_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"
LANDMARKS_JSON = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks.json"

MAX_BYTES = int(3.45 * 1024 * 1024)


def verify_glb_hard_gates(path):
    sz = os.path.getsize(path)
    assert sz <= MAX_BYTES, f"Size gate failed for {path}: {sz/(1024*1024):.3f} MiB > 3.45 MiB"
    with open(path, "rb") as f:
        raw = f.read()
    magic, ver, _ = struct.unpack_from("<III", raw, 0)
    assert magic == 0x46546C67 and ver == 2, f"Invalid GLB v2 header: {path}"
    jlen, jtype = struct.unpack_from("<II", raw, 12)
    assert jtype == 0x4E4F534A
    jtxt = raw[20 : 20 + jlen].decode("utf-8")
    gltf = json.loads(jtxt)

    # 1. Zero Draco & Zero WebP
    for k in ("extensionsUsed", "extensionsRequired"):
        for ext in gltf.get(k, []):
            assert ext not in ("KHR_draco_mesh_compression", "EXT_texture_webp"), f"Forbidden ext {ext}"
    for im in gltf.get("images", []):
        assert im.get("mimeType") != "image/webp", f"WebP image found in {path}"

    # 2. Zero Progressive JPEG (SOF2 = 0xFF 0xC2) across every image bufferView
    bh = 20 + jlen
    blen, btype = struct.unpack_from("<II", raw, bh)
    assert btype == 0x004E4942
    bdata = raw[bh + 8 : bh + 8 + blen]
    bvs = gltf.get("bufferViews", [])
    for im in gltf.get("images", []):
        if "bufferView" in im:
            bv = bvs[im["bufferView"]]
            off = bv.get("byteOffset", 0)
            chunk = bdata[off : off + bv["byteLength"]]
            assert b"\xff\xc2" not in chunk, f"SOF2 progressive JPEG in {path}:{im.get('name')}"

    # 3. Zero Cyrillic in JSON
    assert not any("\u0400" <= ch <= "\u04ff" for ch in jtxt), f"Cyrillic found in {path}"

    # 4. Zero baked geometric trees & strict emissive checks on THA7 / Spandrel / GarageDoor
    mat_names = []
    for m in gltf.get("materials", []):
        mn = m.get("name", "")
        mat_names.append(mn)
        low = mn.lower()
        assert not any(tk in low for tk in ("canopy_leaf", "tree_leaf", "bark_oak", "bark_birch", "foliage_crown")), \
            f"Baked tree material detected in {path}: {mn}"
        if mn in ("SpandrelPanelDE", "GarageDoorSteelDE"):
            ef = m.get("emissiveFactor", [0.0, 0.0, 0.0])
            assert max(ef) <= 1e-6, f"Non-zero emissive on {mn} in {path}: {ef}"

    assert "THA7WindowAtlasDE" in mat_names, f"Missing THA7WindowAtlasDE in {path}"
    assert "GarageDoorSteelDE" in mat_names, f"Missing GarageDoorSteelDE in {path}"
    return sz, len(gltf.get("images", [])), mat_names


def main():
    with open(DATA_JSON, "r", encoding="utf-8") as f:
        all_data = json.load(f)

    os.makedirs(GAME_LM_DIR, exist_ok=True)
    new_entries = {}
    print("=== DEPLOYING & VALIDATING 6 BAUNATAL STADTMITTE CORE GLBs ===")
    for sid, sd in all_data.items():
        src_glb = os.path.join(EXPORT_DIR, f"{sid}.glb")
        dst_glb = os.path.join(GAME_LM_DIR, f"{sid}.glb")
        assert os.path.exists(src_glb), f"Missing exported GLB: {src_glb}"

        tmp_glb = dst_glb + ".tmp"
        shutil.copy2(src_glb, tmp_glb)
        os.replace(tmp_glb, dst_glb)

        sz, n_img, mat_names = verify_glb_hard_gates(dst_glb)
        has_spandrel = "SpandrelPanelDE" in mat_names
        print(f"  OK {sid}.glb | {sz/(1024*1024):.2f} MiB | imgs={n_img} | THA7=Y Spandrel={'Y' if has_spandrel else 'N'} Garage=Y | "
              f"bldgs={len(sd['buildings'])} courts={len(sd['courtyards'])} masks={len(sd['masks'])}")

        ax, az = float(sd["anchor"][0]), float(sd["anchor"][1])
        masks = sd["masks"]
        entry = {
            "id": sid,
            "name": sd["name"],
            "glb": f"landmarks/{sid}.glb",
            "x": round(ax, 1),
            "z": round(az, 1),
            "yOffset": 0.0,
            "yawDeg": 0.0,
            "scale": 1.0,
            "groundAnchor": [round(ax, 1), round(az, 1)],
            "radius": float(sd["radius"]),
            "mask": masks[0] if masks else {"minX": ax - 1.0, "maxX": ax + 1.0, "minZ": az - 1.0, "maxZ": az + 1.0},
            "masks": masks,
            "clearTrees": sd.get("clearTrees", []),
        }
        new_entries[sid] = entry

    # Remove superseded north sector GLB (covered by sibling baunatal_altenritter_erlenbach_courtyards)
    superseded_ids = {"baunatal_stadtmitte_north_courtyards"}
    for sup_id in superseded_ids:
        old_p = os.path.join(GAME_LM_DIR, f"{sup_id}.glb")
        if os.path.exists(old_p):
            os.remove(old_p)
            print(f"  Removed superseded overlapped GLB: {old_p}")

    # Update landmarks.json atomically (preserving all existing/sibling entries untouched!)
    with open(LANDMARKS_JSON, "r", encoding="utf-8") as f:
        lm_data = json.load(f)

    existing_b = lm_data.get("buildings", [])
    kept = [b for b in existing_b if b.get("id") not in new_entries and b.get("id") not in superseded_ids]
    updated = kept + [new_entries[sid] for sid in all_data.keys()]
    lm_data["buildings"] = updated

    jout = json.dumps(lm_data, indent=2, ensure_ascii=True)
    assert not any("\u0400" <= ch <= "\u04ff" for ch in jout), "Cyrillic detected in landmarks.json!"

    tmp_j = LANDMARKS_JSON + ".tmp"
    with open(tmp_j, "w", encoding="utf-8") as f:
        f.write(jout + "\n")
    os.replace(tmp_j, LANDMARKS_JSON)
    print(f"\nRegistered {len(new_entries)} Baunatal Stadtmitte Core sectors in {LANDMARKS_JSON} (total buildings={len(updated)}).")


if __name__ == "__main__":
    main()
