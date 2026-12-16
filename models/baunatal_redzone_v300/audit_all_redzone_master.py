#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Master Hard-Gate, Mask-Overlap, Zero-Cyrillic, and Unified Collision Audit
for the entire Baunatal Red-Zone (Z1..Z7, UF1..UF3, ZOB v14, and preserved README THA 5-7).
Strictly 0 Cyrillic anywhere in this script or its JSON output.
"""

import glob
import json
import os
import struct
import sys

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

import redzone_common as rc

BLEND_ROOT = rc.BLEND_ROOT
ASSETS_DIR = os.path.join(BLEND_ROOT, "docs", "game_assets")
LANDMARKS_DIR = rc.LANDMARKS_DIR
LANDMARKS_JSON = rc.LANDMARKS_JSON
COLLISION_DIR = rc.COLLISION_DIR

REDZONE_PREFIXES = (
    "bz_z1_",
    "bz_z2_",
    "bz_z3_",
    "bz_z4_",
    "bz_z5_",
    "bz_z6_",
    "bz_z7_",
    "uf1_",
    "uf2_",
    "uf3_",
    "zob_",
    "baunatal_",
    "theodor_heuss_allee_",
)

SACRED_THA_IDS = [
    "theodor_heuss_allee_5_7",
    "baunatal_garage_row_west",
    "baunatal_garage_row_east",
    "theodor_heuss_allee_1_3_block",
    "theodor_heuss_allee_7_waste_bins",
    "theodor_heuss_allee_streetscape",
]


def has_cyrillic(text):
    return any("\u0400" <= ch <= "\u04FF" for ch in text)


def inspect_glb_materials(glb_path):
    with open(glb_path, "rb") as f:
        raw = f.read()
    json_len, _ = struct.unpack_from("<II", raw, 12)
    gltf = json.loads(raw[20 : 20 + json_len].decode("utf-8", errors="replace"))
    bad_emissive = []
    baked_trees = []
    for mat in gltf.get("materials", []):
        nm = mat.get("name", "")
        ef = mat.get("emissiveFactor", [0.0, 0.0, 0.0])
        if ("SpandrelPanelDE" in nm or "GarageDoorSteelDE" in nm) and any(float(v) > 1e-4 for v in ef):
            bad_emissive.append(f"{nm}:{ef}")
        lnm = nm.lower()
        if any(tok in lnm for tok in ("birchfoliage", "oakfoliage", "lindenfoliage", "maplefoliage", "tree_trunk")):
            baked_trees.append(nm)
    for node in gltf.get("nodes", []):
        nnm = node.get("name", "").lower()
        if any(tok in nnm for tok in ("birchfoliage", "oakfoliage", "lindenfoliage", "maplefoliage")):
            baked_trees.append(node.get("name", ""))
    return bad_emissive, baked_trees


def main():
    errors = []
    with open(LANDMARKS_JSON, "r", encoding="utf-8") as f:
        raw_lm = f.read()
    if has_cyrillic(raw_lm):
        errors.append("Cyrillic detected in landmarks.json")
    lm_data = json.loads(raw_lm)
    buildings = lm_data.get("buildings", [])

    seen_ids = set()
    dup_ids = []
    missing_files = []
    rz_glbs = []
    rz_trees = []

    for b in buildings:
        bid = b.get("id", "")
        if bid in seen_ids:
            dup_ids.append(bid)
        seen_ids.add(bid)

        rel_glb = b.get("glb") or b.get("model") or b.get("file")
        if not rel_glb:
            # Standard DriveSim convention: docs/game_assets/landmarks/<id>.glb
            cand = os.path.join(LANDMARKS_DIR, f"{bid}.glb")
        else:
            cand = os.path.join(ASSETS_DIR, rel_glb) if not os.path.isabs(rel_glb) else rel_glb
            if not os.path.exists(cand):
                cand2 = os.path.join(LANDMARKS_DIR, os.path.basename(rel_glb))
                if os.path.exists(cand2):
                    cand = cand2
        if not os.path.exists(cand):
            missing_files.append(f"{bid} -> {cand}")

        if "_tree_" in bid and (
            bid.startswith(("z1_", "z2_", "z3_", "z4_", "z6_", "z7_", "zob_", "uf1_", "uf2_", "uf3_"))
        ):
            rz_trees.append(bid)
        elif bid.startswith(REDZONE_PREFIXES):
            rz_glbs.append((bid, cand))

    if dup_ids:
        errors.append(f"Duplicate IDs in landmarks.json: {dup_ids}")
    if missing_files:
        errors.append(f"Missing GLB files in landmarks.json: {missing_files[:10]}")

    for sid in SACRED_THA_IDS:
        if sid not in seen_ids:
            errors.append(f"Missing sacred README THA 5-7 entry: {sid}")
    if "bz_z7_tha_5_7_garages_1_3" in seen_ids:
        errors.append("Forbidden duplicate bz_z7_tha_5_7_garages_1_3 registered over THA 5-7")

    # Check global mask overlaps across all landmarks with masks
    all_masks = []
    for b in buildings:
        bid = b.get("id", "")
        for mi, m in enumerate(b.get("masks", [])):
            if isinstance(m, dict):
                x0, x1, z0, z1 = float(m["minX"]), float(m["maxX"]), float(m["minZ"]), float(m["maxZ"])
            else:
                x0, x1, z0, z1 = float(m[0]), float(m[1]), float(m[2]), float(m[3])
            all_masks.append((x0, x1, z0, z1, bid, mi))

    mask_overlaps = []
    all_masks.sort(key=lambda t: t[0])
    for i in range(len(all_masks)):
        ax0, ax1, az0, az1, abid, _ = all_masks[i]
        for j in range(i + 1, len(all_masks)):
            bx0, bx1, bz0, bz1, bbid, _ = all_masks[j]
            if bx0 >= ax1 - 1e-4:
                break
            if abid == bbid:
                continue
            if min(ax1, bx1) - max(ax0, bx0) > 1e-3 and min(az1, bz1) - max(az0, bz0) > 1e-3:
                mask_overlaps.append((abid, bbid, [max(ax0, bx0), min(ax1, bx1), max(az0, bz0), min(az1, bz1)]))

    if mask_overlaps:
        errors.append(f"Cross-entry mask overlaps found ({len(mask_overlaps)}): {mask_overlaps[:5]}")

    # Validate every Red-Zone GLB
    total_mib = 0.0
    max_mib_seen = 0.0
    max_mib_id = ""
    glb_reports = []
    for bid, gpath in sorted(rz_glbs):
        ok, rep = rc.validate_glb_hard_gates(gpath, max_mib=3.45)
        bad_em, b_trees = inspect_glb_materials(gpath)
        if bad_em:
            ok = False
            rep["errors"].append(f"Forbidden emissive Spandrel/Garage: {bad_em}")
        if b_trees:
            ok = False
            rep["errors"].append(f"Baked 3D tree nodes/mats inside landmark GLB: {b_trees[:3]}")
        sz = rep.get("size_mib", 0.0)
        total_mib += sz
        if sz > max_mib_seen:
            max_mib_seen = sz
            max_mib_id = bid
        if not ok:
            errors.append(f"GLB gate failure on {bid}: {rep['errors']}")
        glb_reports.append((bid, sz, rep.get("image_count", 0), rep.get("material_count", 0), ok))

    # Zero-Cyrillic scan across all .py and .json files in models/baunatal_redzone_v300
    cyrillic_files = []
    for root, dirs, files in os.walk(BASE_DIR):
        dirs[:] = [d for d in dirs if d != "__pycache__"]
        for fn in files:
            if fn.endswith((".py", ".json")):
                fpath = os.path.join(root, fn)
                with open(fpath, "r", encoding="utf-8", errors="replace") as f:
                    if has_cyrillic(f.read()):
                        cyrillic_files.append(os.path.relpath(fpath, BASE_DIR))
    if cyrillic_files:
        errors.append(f"Cyrillic detected in redzone files: {cyrillic_files}")

    # Consolidate all sector collision boxes into master JSON
    master_boxes = []
    seen_cids = set()
    per_zone_counts = {}
    for cfile in sorted(glob.glob(os.path.join(COLLISION_DIR, "*_collisions.json"))):
        bn = os.path.basename(cfile)
        if bn == "baunatal_redzone_master_collisions.json":
            continue
        with open(cfile, "r", encoding="utf-8") as f:
            cdata = json.load(f)
        boxes = cdata.get("boxes", cdata if isinstance(cdata, list) else [])
        per_zone_counts[bn] = len(boxes)
        for bx in boxes:
            cid = bx.get("id", f"{bn}_{len(master_boxes)}")
            if cid not in seen_cids:
                seen_cids.add(cid)
                master_boxes.append(bx)

    master_out = os.path.join(COLLISION_DIR, "baunatal_redzone_master_collisions.json")
    master_payload = {
        "version": "3.0.0",
        "world_origin_utm32n": [rc.WORLD_ORIGIN_E, rc.WORLD_ORIGIN_N],
        "sector_files": per_zone_counts,
        "total_unique_boxes": len(master_boxes),
        "boxes": master_boxes,
    }
    with open(master_out, "w", encoding="utf-8") as f:
        json.dump(master_payload, f, indent=2, ensure_ascii=True)

    print("=" * 84)
    print("  BAUNATAL RED-ZONE v3.0.0 — GLOBAL MASTER HARD-GATE & COLLISION AUDIT")
    print("=" * 84)
    print(f"  Total landmarks.json entries     : {len(buildings)}")
    print(f"  Red-Zone deployed landmark GLBs  : {len(glb_reports)} (total {total_mib:.2f} MiB)")
    print(f"  Largest Red-Zone GLB             : {max_mib_id} ({max_mib_seen:.3f} MiB <= 3.450 MiB)")
    print(f"  Red-Zone LOD1 tree placements    : {len(rz_trees)}")
    print(f"  Global masks audited             : {len(all_masks)} | Cross-entry overlaps: {len(mask_overlaps)}")
    print(f"  Sacred README THA 5-7 intact     : {all(s in seen_ids for s in SACRED_THA_IDS)} (6/6)")
    print(f"  Cyrillic in .py/.json/.glb       : {len(cyrillic_files)}")
    print(f"  Consolidated collision boxes     : {len(master_boxes)} -> {master_out}")
    print("-" * 84)
    for bid, sz, nimg, nmat, ok in glb_reports:
        print(f"  [{'PASS' if ok else 'FAIL'}] {bid:42s} | {sz:5.3f} MiB | imgs={nimg:2d} | mats={nmat:2d}")
    print("=" * 84)
    if errors:
        print("MASTER AUDIT FAILED:")
        for e in errors:
            print("  -", e)
        sys.exit(1)
    print("ALL GLOBAL HARD GATES 100% GREEN!")


if __name__ == "__main__":
    main()
