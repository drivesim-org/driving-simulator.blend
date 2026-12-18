#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Normalize Z1 collision boxes after polish rebuild:
  - shrink the 2 roundabout island boxes so corners stay off live GM_ASPHALT
  - add missing solid structure boxes (Kunstrasen pitch, clay tennis courts)
  - recompute normalized aabb on all boxes, verify 0 asphalt roadblocks
Strictly ASCII / 0 Cyrillic.
"""
import json
import math
import os
import sys

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = os.path.dirname(BASE_DIR)
for _p in (REDZONE_DIR, "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import redzone_common as rc
import qa_levitation_curb_collision_audit as qa

COLL_PATH = os.path.join(rc.COLLISION_DIR, "z1_collisions.json")


def calc_aabb(cx, cz, L, W, yaw_deg):
    hw = 0.5 * float(W)
    hl = 0.5 * float(L)
    rad = math.radians(float(yaw_deg))
    c, s = abs(math.cos(rad)), abs(math.sin(rad))
    rx = hl * c + hw * s
    rz = hl * s + hw * c
    return [round(cx - rx, 2), round(cx + rx, 2), round(cz - rz, 2), round(cz + rz, 2)]


def main():
    with open(COLL_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)
    boxes = data.get("boxes", [])
    by_id = {b["id"]: b for b in boxes}

    # 1) Shrink roundabout island collision boxes (fit inside grass island clear of live asphalt)
    for rid, new_sz in (("nw_vw_beetle_roundabout", 15.0), ("ne_stone_wall_roundabout", 15.0)):
        b = by_id.get(rid)
        if b is not None:
            b["length"] = new_sz
            b["width"] = new_sz

    # 2) Add missing large solid structure collision boxes (if absent)
    extra = [
        ("eks_kunstrasen_pitch", "sports_pitch", -104.0, -242.0, 17.0, 34.0, 0.0, 221.30, 3.35),
        ("sgt_red_clay_tennis_courts", "sports_court", 12.75, -596.0, 81.56, 36.06, 0.0, 217.80, 3.42),
    ]
    for cid, kind, cx, cz, L, W, yaw, base_y, h in extra:
        if cid not in by_id:
            b = {
                "id": cid,
                "kind": kind,
                "cx": round(cx, 2),
                "cz": round(cz, 2),
                "length": round(L, 2),
                "width": round(W, 2),
                "yawDeg": round(yaw, 2),
                "baseY": round(base_y, 2),
                "height": round(h, 2),
            }
            boxes.append(b)
            by_id[cid] = b

    # 3) Normalize schema + aabb on every box
    for b in boxes:
        b["cx"] = round(float(b["cx"]), 2)
        b["cz"] = round(float(b["cz"]), 2)
        b["length"] = round(float(b["length"]), 2)
        b["width"] = round(float(b["width"]), 2)
        b["yawDeg"] = round(float(b.get("yawDeg", 0.0)), 2)
        b["baseY"] = round(float(b["baseY"]), 2)
        b["height"] = round(float(b["height"]), 2)
        b["aabb"] = calc_aabb(b["cx"], b["cz"], b["length"], b["width"], b["yawDeg"])

    data["count"] = len(boxes)
    data["zone"] = "Z1"
    data["zone_id"] = rc.ZONES["Z1"]["id"]

    # 4) Verify 0 roadblocks with FastFSB sampler (3x3) and dense 21x21 on island boxes
    fsb = qa.FastFSBSampler(qa.REDZONE_TILES, cell_size=8.0)
    rb3 = []
    rb_dense = []
    for b in boxes:
        cx, cz = b["cx"], b["cz"]
        L, W = b["length"], b["width"]
        yaw = math.radians(b["yawDeg"])
        ca, sa = math.cos(yaw), math.sin(yaw)
        hits = []
        center_hit = False
        for fu in (0.0, -0.3, 0.3):
            for fv in (0.0, -0.3, 0.3):
                u, v = fu * L, fv * W
                wx = cx + u * ca + v * sa
                wz = cz - u * sa + v * ca
                if fsb.has_asphalt(wx, wz):
                    hits.append((round(wx, 2), round(wz, 2)))
                    if fu == 0.0 and fv == 0.0:
                        center_hit = True
        if hits and (center_hit or len(hits) >= 2):
            rb3.append((b["id"], center_hit, len(hits)))
        if b["kind"] == "roundabout_island":
            nh = 0
            for i in range(-10, 11):
                for j in range(-10, 11):
                    u, v = 0.5 * L * i / 10.0, 0.5 * W * j / 10.0
                    wx = cx + u * ca + v * sa
                    wz = cz - u * sa + v * ca
                    if fsb.has_asphalt(wx, wz):
                        nh += 1
            if nh > 0:
                rb_dense.append((b["id"], nh))

    payload = {
        "zone": "Z1",
        "zone_id": rc.ZONES["Z1"]["id"],
        "count": len(boxes),
        "boxes": boxes,
    }
    with open(COLL_PATH, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=True)
    print(f"Wrote {len(boxes)} normalized collision boxes -> {COLL_PATH}")
    print(f"  3x3 roadblocks: {len(rb3)} {rb3[:10]}")
    print(f"  roundabout dense asphalt hits: {len(rb_dense)} {rb_dense}")
    if rb3 or rb_dense:
        raise SystemExit(f"Collision roadblock check FAILED: {rb3} {rb_dense}")


if __name__ == "__main__":
    main()
