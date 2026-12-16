#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Atomic manifest updater for the 6 Baunatal Main Corridors & Inner Courtyards
sector GLBs in docs/game_assets/landmarks.json.
MUST be invoked under:
  flock /tmp/drivesim_landmarks.lock python3 register_corridor_landmarks.py
"""

import json
import os
import re

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SECTORS_JSON = os.path.join(BASE_DIR, "sectors_data.json")
LANDMARKS_JSON = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks.json"
GAME_ASSETS_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets"


def pad_rect(cx, cz, ux, uz, vx, vz, hl, hw, pad=0.35):
    xs = []
    zs = []
    for su in (-hl - pad, hl + pad):
        for sv in (-hw - pad, hw + pad):
            xs.append(cx + ux * su + vx * sv)
            zs.append(cz + uz * su + vz * sv)
    return {
        "minX": round(min(xs), 2),
        "maxX": round(max(xs), 2),
        "minZ": round(min(zs), 2),
        "maxZ": round(max(zs), 2),
    }


def main():
    with open(SECTORS_JSON, "r", encoding="utf-8") as f:
        sdata = json.load(f)
    sectors = sdata["sectors"]
    own_ids = {s["id"] for s in sectors}

    with open(LANDMARKS_JSON, "r", encoding="utf-8") as f:
        data = json.load(f)

    buildings = data.get("buildings", [])
    kept = [b for b in buildings if b.get("id") not in own_ids]

    new_entries = []
    for sec in sectors:
        sid = sec["id"]
        rel_glb = f"landmarks/{sid}.glb"
        full_glb = os.path.join(GAME_ASSETS_DIR, rel_glb)
        assert os.path.exists(full_glb), f"Missing deployed GLB: {full_glb}"
        sz = os.path.getsize(full_glb)
        assert sz <= int(3.45 * 1024 * 1024), f"GLB too large ({sz/(1024*1024):.2f} MiB): {full_glb}"

        # Surgical building-only masks (NEVER blanket-masking live roads or other landmarks!)
        masks = [b["mask"] for b in sec["buildings"]]

        # Clear stock trees strictly inside our building footprints, garage aprons & parking bays
        clear_trees = list(masks)
        for p in sec["courtyard_pads"]:
            clear_trees.append(pad_rect(p["cx"], p["cz"], p["ux"], p["uz"], p["vx"], p["vz"], p["len"] * 0.5, p["wid"] * 0.5, 0.25))
        for ps in sec["parking_strips"]:
            clear_trees.append(pad_rect(ps["cx"], ps["cz"], ps["ux"], ps["uz"], ps["vx"], ps["vz"], ps["stalls"] * ps["stall_w"] * 0.5, ps["bay_d"] * 0.5, 0.25))

        entry = {
            "id": sid,
            "glb": rel_glb,
            "x": float(sec["anchor"][0]),
            "z": float(sec["anchor"][1]),
            "yOffset": 0.0,
            "groundAnchor": [float(sec["anchor"][0]), float(sec["anchor"][1])],
            "yawDeg": 0.0,
            "scale": 1.0,
            "radius": float(sec["radius"]),
            "masks": masks,
            "clearTrees": clear_trees,
        }
        # Strict 0 Cyrillic check on entry JSON
        jcheck = json.dumps(entry, ensure_ascii=True)
        assert not re.search(r"[\u0400-\u04FF]", jcheck), f"Cyrillic found in manifest entry {sid}"
        new_entries.append(entry)
        print(
            f"  [REG] {sid:44s} -> {rel_glb} ({sz/(1024*1024):.2f} MiB) | "
            f"masks={len(masks):3d} | clearTrees={len(clear_trees):3d}"
        )

    data["buildings"] = kept + new_entries
    tmp = LANDMARKS_JSON + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=True)
        f.write("\n")
    os.replace(tmp, LANDMARKS_JSON)
    print(f"Atomically updated {LANDMARKS_JSON}: {len(data['buildings'])} total buildings (+{len(new_entries)} sectors)")


if __name__ == "__main__":
    main()
