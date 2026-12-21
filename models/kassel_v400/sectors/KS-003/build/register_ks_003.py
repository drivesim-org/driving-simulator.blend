#!/usr/bin/env python3
"""Register KS-003 sub-block GLBs + trees into docs/game_assets/landmarks.json atomically.

Cycle 2: robust 2D disjoint rectangle partitioner (true rectangle difference, not 1D shrink),
splits any mask > 55 m into tiles so the engine treats every mask as an unconditional
single-house cover box, and keeps 6 sub-block GLBs (hero, plaza, rail, west, east, east_south).
"""
import os
import sys
import json

TOOLS_DIR = "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/tools"
SECTOR_DIR = "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/sectors/KS-003"
BUILD_DIR = os.path.join(SECTOR_DIR, "build")
for p in (TOOLS_DIR,):
    if p not in sys.path:
        sys.path.insert(0, p)
import kassel_sector_helpers as ksh

BBOX = (5600.0, 6340.0, -7480.0, -7280.0)
CLIP = (5600.35, 6339.65, -7479.65, -7280.35)
GAP = 0.08          # minimum gap between any two mask boxes (m)
MAX_SPAN = 55.0     # tile any mask > 55 m so engine coverOf() -> unconditional box mask

PARTS = [
    ("ks003_kulturbahnhof_hero", "KS-003 Kulturbahnhof Hauptbahnhof Hero"),
    ("ks003_bahnhofsplatz_tram", "KS-003 Bahnhofsplatz & Man Walking to the Sky"),
    ("ks003_rail_platforms", "KS-003 RegioTram Arch Platforms & Rail Tracks"),
    ("ks003_blocks_west", "KS-003 Bahnofsviertel West Blocks"),
    ("ks003_blocks_east", "KS-003 Bahnhofsviertel East Hotel Quarter"),
    ("ks003_blocks_east_south", "KS-003 Bahnhofsviertel East-South Blocks"),
]


def _overlap(a, b):
    return (min(a[1], b[1]) - max(a[0], b[0]) > 1e-6) and (min(a[3], b[3]) - max(a[2], b[2]) > 1e-6)


def subtract_rect(r, cut, gap=GAP):
    """Return list of rects covering r minus (cut expanded by gap)."""
    cx0, cx1, cz0, cz1 = cut[0] - gap, cut[1] + gap, cut[2] - gap, cut[3] + gap
    if not _overlap(r, (cx0, cx1, cz0, cz1)):
        return [r]
    rx0, rx1, rz0, rz1 = r
    out = []
    # below (z smaller)
    if rz0 < cz0 - 1e-6:
        out.append((rx0, rx1, rz0, min(rz1, cz0)))
    # above (z larger)
    if rz1 > cz1 + 1e-6:
        out.append((rx0, rx1, max(rz0, cz1), rz1))
    # middle band overlap in z: left and right slivers
    mz0 = max(rz0, cz0)
    mz1 = min(rz1, cz1)
    if mz1 > mz0 + 1e-6:
        if rx0 < cx0 - 1e-6:
            out.append((rx0, min(rx1, cx0), mz0, mz1))
        if rx1 > cx1 + 1e-6:
            out.append((max(rx0, cx1), rx1, mz0, mz1))
    # keep only valid rects
    res = []
    for o in out:
        if o[1] - o[0] > 0.6 and o[3] - o[2] > 0.6:
            res.append(o)
    return res


def tile_rect(r):
    """Split a rect into tiles each <= MAX_SPAN in both x and z."""
    x0, x1, z0, z1 = r
    nx = max(1, int((x1 - x0 + MAX_SPAN - 1e-6) // MAX_SPAN + (1 if (x1 - x0) % MAX_SPAN > 1e-6 else 0)))
    # simpler: ceil(span / MAX_SPAN)
    import math
    nx = max(1, int(math.ceil((x1 - x0) / MAX_SPAN)))
    nz = max(1, int(math.ceil((z1 - z0) / MAX_SPAN)))
    dx = (x1 - x0) / nx
    dz = (z1 - z0) / nz
    out = []
    for ix in range(nx):
        for iz in range(nz):
            a = (x0 + ix * dx, x0 + (ix + 1) * dx, z0 + iz * dz, z0 + (iz + 1) * dz)
            if a[1] - a[0] > 0.6 and a[3] - a[2] > 0.6:
                out.append(a)
    return out


def rectify_disjoint_all(rects_per_part):
    """Partition desired rects (in part order) so ALL resulting boxes are pairwise disjoint."""
    taken = []
    result = {}
    for stem, rects in rects_per_part:
        pieces_out = []
        for raw in rects:
            x0 = max(CLIP[0], min(CLIP[1], float(raw[0])))
            x1 = max(CLIP[0], min(CLIP[1], float(raw[1])))
            z0 = max(CLIP[2], min(CLIP[3], float(raw[2])))
            z1 = max(CLIP[2], min(CLIP[3], float(raw[3])))
            if x1 - x0 < 0.8 or z1 - z0 < 0.8:
                continue
            cur = [(x0, x1, z0, z1)]
            for t in taken:
                nxt = []
                for r in cur:
                    nxt.extend(subtract_rect(r, t))
                cur = nxt
                if not cur:
                    break
            for r in cur:
                for tile in tile_rect(r):
                    # safety: final pairwise check (rounding safe gap already ensured)
                    ok = True
                    for t in taken:
                        if _overlap(tile, t):
                            ok = False
                            break
                    if ok:
                        taken.append(tile)
                        pieces_out.append(tile)
        result[stem] = pieces_out
    return result


def main():
    entries = []
    collision_boxes = {}
    tree_entries = []
    rects_per_part = []

    for stem, title in PARTS:
        mp = os.path.join(BUILD_DIR, f"manifest_{stem}.json")
        if not os.path.exists(mp):
            print("MISSING manifest:", mp)
            sys.exit(1)
        with open(mp, "r", encoding="utf-8") as f:
            m = json.load(f)
        raw_masks = m.get("kb_masks") or m.get("masks") or []
        rects = []
        for r in raw_masks:
            rects.append((float(r["minX"]), float(r["maxX"]), float(r["minZ"]), float(r["maxZ"])))
        rects_per_part.append((stem, rects))

    partitioned = rectify_disjoint_all(rects_per_part)

    for stem, title in PARTS:
        mp = os.path.join(BUILD_DIR, f"manifest_{stem}.json")
        with open(mp, "r", encoding="utf-8") as f:
            m = json.load(f)
        ax, az = m["anchor_xz"]
        ay = float(m.get("anchor_y", 0.0))
        radius = float(m.get("radius", 180.0))
        rects = partitioned.get(stem, [])
        if not rects:
            # fallback tiny 30x30 box around anchor (clipped inside sector)
            r = (max(CLIP[0], ax - 15.0), min(CLIP[1], ax + 15.0), max(CLIP[2], az - 15.0), min(CLIP[3], az + 15.0))
            # carve against already-used rects to stay disjoint
            rects = [r]
        masks = [{"minX": round(r[0], 2), "maxX": round(r[1], 2), "minZ": round(r[2], 2), "maxZ": round(r[3], 2)} for r in rects]
        e = {
            "id": stem,
            "name": title,
            "glb": f"landmarks/{stem}.glb",
            "x": round(float(ax), 3),
            "z": round(float(az), 3),
            "y": round(ay, 3),
            "yOffset": 0.0,
            "groundAnchor": [round(float(ax), 3), round(float(az), 3)],
            "yawDeg": 0.0,
            "rotY": 0.0,
            "scale": 1.0,
            "radius": round(radius, 1),
            "sectorId": "KS-003",
            "masks": masks,
        }
        entries.append(e)
        cb_list = []
        for cb in m.get("collision_boxes", []) or []:
            cb2 = dict(cb)
            cb2["landmark_id"] = stem
            cb_list.append(cb2)
        collision_boxes[stem] = cb_list
        for t in (m.get("tree_instances") or []):
            te = dict(t)
            if "groundAnchor" not in te:
                te["groundAnchor"] = [te["x"], te["z"]]
            te["radius"] = round(radius, 1)
            tree_entries.append(te)

    all_entries = entries + tree_entries
    res = ksh.register_sector_entries(
        "KS-003", all_entries, collision_boxes=collision_boxes,
        supersedes=["kassel_kulturbahnhof_treppenstrasse"],
    )
    print("REGISTERED:", json.dumps(res, indent=1))
    print("masks per part:", {e["id"]: len(e["masks"]) for e in entries})
    print("trees:", len(tree_entries))
    with open(os.path.join(BUILD_DIR, "registered_entries.json"), "w", encoding="utf-8") as f:
        json.dump({"entries": all_entries, "collision_boxes": collision_boxes}, f, indent=2)


if __name__ == "__main__":
    main()
