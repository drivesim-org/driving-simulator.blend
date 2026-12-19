#!/usr/bin/env python3
"""
Sync validated solid-building OBB collision boxes from `collision_boxes/*.json`
into `docs/game_assets/landmarks.json` so DriveSim replaces legacy OSM building
colliders with exact rotated GLB building walls (`replacesCollision = true`).

Safety guarantees:
  - Preserves existing hand-tuned interior `collisionBoxes` verbatim
    (`zob_visviva_sports`, `bz_aral_forecourt_interior`,
     `bz_marktplatz_arcade_interior`, `bz_zob_parkhaus_interior`).
  - Only emits solid architectural structures (buildings, houses, garages,
    towers, walls, shelters, pavilions) with height >= 1.5 m.
  - Rejects any OBB whose center, corners, or edge midpoints intersect live FSB
    road materials `{0, 10, 1, 13}` (asphalt/old-asphalt/concrete-road/cycleway).
  - Emits BOTH exact OBB fields (`cx`, `cz`, `length`, `width`, `yawDeg`) AND
    enclosing `minX/maxX/minZ/maxZ/minY/maxY` for full C++ compatibility.
"""
import argparse
import glob
import json
import math
import os
import sys
from collections import defaultdict

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
COLLISION_DIR = os.path.join(SCRIPT_DIR, "collision_boxes")
LANDMARKS_PATH = os.path.join(REPO_ROOT, "docs", "game_assets", "landmarks.json")

sys.path.insert(0, SCRIPT_DIR)
import numpy as np  # noqa: E402
import redzone_common as rc  # noqa: E402
from baunatal_core_fsb_utils import _decode_section, _read_fsb  # noqa: E402

REDZONE_TILES = [
    (ix, iz)
    for ix in range(398, 404)
    for iz in range(397, 402)
]

PRESERVE_EXISTING_IDS = {
    "zob_visviva_sports",
    "bz_aral_forecourt_interior",
    "bz_marktplatz_arcade_interior",
    "bz_zob_parkhaus_interior",
}

SACRED_PREFIXES = ("baunatal_tha", "tha7_", "tha5_")

SKIP_KINDS = {
    "sports_pitch", "sports_court", "court", "terrace", "curb", "ramp_curb",
    "traffic_island", "roundabout_island", "hedge", "planter", "bollard",
    "boulder", "bench", "german_park_bench", "street_furniture",
    "deutsche_post_box", "bin_box", "canopy", "transit_canopy",
    "floodlight_mast", "nvv_stop_pylon", "pylon", "parking_deck",
    "bridge_pier", "pipe", "cable", "line", "cart_sign", "wayfinding_kiosk",
    "schranke_pedestal", "kassenautomat", "ticket_dispenser", "barrier_base",
    "fence", "utility", "utility_enclosure",
}

ROAD_MATS = {0, 1, 10, 13}

FILE_PREFIX_HINTS = {
    "z1_collisions.json": ("bz_z1_",),
    "z2_collisions.json": ("bz_z2_",),
    "z3_collisions.json": ("uf2_fea_", "bz_z3_"),
    "z4_collisions.json": ("bz_z4_",),
    "z5_collisions.json": ("zob_",),
    "z6_collisions.json": ("bz_z6_",),
    "z7_collisions.json": ("bz_z7_",),
    "uf1_collisions.json": ("uf1_",),
    "mz_01_07_collisions.json": ("bz_mz01_07_",),
    "mz_08_collisions.json": ("bz_mz08_",),
    "mz_09_collisions.json": ("bz_mz09_altenritter",),
    "mz_09_10_stadtpark_wall_collisions.json": ("bz_mz09_10_",),
    "mz_11_12_15_fea_collisions.json": ("bz_mz11_12_15_",),
    "mz_13_14_collisions.json": ("bz_mz13_14_",),
    "mz_18_collisions.json": ("bz_mz18_",),
    "mz22_collisions.json": ("bz_mz22_",),
    "mz24_collisions.json": ("bz_mz24_",),
    "mz19_collisions.json": ("bz_mz19_altenbauna",),
    "mz19_20_21_collisions.json": ("bz_mz19_20_21_",),
    "mz_23_26_28_29_ne_collisions.json": ("bz_mz23_26_28_29_",),
    "mz26_collisions.json": ("bz_mz26_",),
    "mz_27_30_collisions.json": ("bz_mz27_30_",),
    "mz_31_collisions.json": ("bz_mz31_",),
    "mz_33_36_city_corridor_collisions.json": ("bz_mz33_36_",),
    "mz_36_collisions.json": ("bz_mz36_",),
    "mz_37_collisions.json": ("bz_mz37_",),
    "mz_39_40_collisions.json": ("bz_mz39_40_",),
    "mz_42_48_collisions.json": ("bz_mz42_48_",),
    "mz_bus_stops_collisions.json": ("bz_redzone_nvv_bus_stops",),
}


def _collect_entry_masks(entry):
    out = []
    m = entry.get("mask")
    if isinstance(m, dict) and all(k in m for k in ("minX", "maxX", "minZ", "maxZ")):
        out.append((float(m["minX"]), float(m["maxX"]), float(m["minZ"]), float(m["maxZ"])))
    for mb in entry.get("masks") or []:
        if isinstance(mb, dict) and all(k in mb for k in ("minX", "maxX", "minZ", "maxZ")):
            out.append((float(mb["minX"]), float(mb["maxX"]), float(mb["minZ"]), float(mb["maxZ"])))
    return out


def _point_in_masks(x, z, masks, pad=0.0):
    for x0, x1, z0, z1 in masks:
        if (x0 - pad) <= x <= (x1 + pad) and (z0 - pad) <= z <= (z1 + pad):
            return True
    return False


def _obb_sample_points(cx, cz, length, width, yaw_deg):
    rad = math.radians(yaw_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    pts = [(cx, cz)]
    for fu, fv in (
        (-0.48, -0.48), (0.48, -0.48), (0.48, 0.48), (-0.48, 0.48),
        (0.0, -0.48), (0.0, 0.48), (-0.48, 0.0), (0.48, 0.0),
        (-0.30, -0.30), (0.30, -0.30), (0.30, 0.30), (-0.30, 0.30),
    ):
        u, v = fu * length, fv * width
        pts.append((cx + u * ca + v * sa, cz - u * sa + v * ca))
    return pts


def _obb_aabb(cx, cz, length, width, yaw_deg):
    rad = math.radians(yaw_deg)
    ca, sa = abs(math.cos(rad)), abs(math.sin(rad))
    rx = 0.5 * (length * ca + width * sa)
    rz = 0.5 * (length * sa + width * ca)
    return (round(cx - rx, 3), round(cx + rx, 3), round(cz - rz, 3), round(cz + rz, 3))


class _FastRoadSampler:
    def __init__(self, tiles=REDZONE_TILES, cell_size=8.0):
        self.cell_size = float(cell_size)
        self.grid = defaultdict(list)
        self.tile_hgt = {}
        self.tri_count = 0
        for ix, iz in tiles:
            p = os.path.join(rc.FSB_CACHE, f"{ix}_{iz}.fsb")
            if not os.path.exists(p):
                continue
            hdr, payload = _read_fsb(p)
            secs = hdr["sections"]
            tcx, tcz = float(hdr["cx"]), float(hdr["cz"])
            size = float(hdr.get("size", 500.0))
            n_grid = int(hdr.get("terrainN", 101))
            t_min = float(hdr.get("terrainMin", hdr["yBase"]))
            t_scale = float(hdr.get("terrainScale", 0.04))
            hgt_raw = _decode_section(payload, secs["hgt"])
            hgt = (t_min + hgt_raw.astype(np.float64) * t_scale).reshape(n_grid, n_grid)
            self.tile_hgt[(ix, iz)] = (tcx - size * 0.5, tcz - size * 0.5, size, n_grid, hgt)

            gpos_i = _decode_section(payload, secs["ground_pos"]).reshape(-1, 3)
            wx = tcx + gpos_i[:, 0].astype(np.float64) * 0.02
            wz = tcz + gpos_i[:, 2].astype(np.float64) * 0.02
            gidx = _decode_section(payload, secs["ground_idx"]).reshape(-1, 3)
            ga8 = _decode_section(payload, secs["ground_a8"])
            mats = ga8[gidx[:, 0]]
            road_mask = np.isin(mats, list(ROAD_MATS))
            ridx = gidx[road_mask]
            tx = wx[ridx]
            tz = wz[ridx]
            for k in range(len(tx)):
                x0, x1, x2 = float(tx[k, 0]), float(tx[k, 1]), float(tx[k, 2])
                z0, z1, z2 = float(tz[k, 0]), float(tz[k, 1]), float(tz[k, 2])
                tri = (x0, z0, x1, z1, x2, z2)
                self.tri_count += 1
                ix0 = int(math.floor(min(x0, x1, x2) / self.cell_size))
                ix1 = int(math.floor(max(x0, x1, x2) / self.cell_size))
                iz0 = int(math.floor(min(z0, z1, z2) / self.cell_size))
                iz1 = int(math.floor(max(z0, z1, z2) / self.cell_size))
                for cx_i in range(ix0, ix1 + 1):
                    for cz_i in range(iz0, iz1 + 1):
                        self.grid[(cx_i, cz_i)].append(tri)

    def hgt_at(self, wx, wz):
        ix = int(math.floor(wx / 500.0)) + 400
        iz = int(math.floor(wz / 500.0)) + 400
        tile = self.tile_hgt.get((ix, iz))
        if tile is None:
            return 209.0
        x0, z0, size, n, h = tile
        step = size / (n - 1)
        fx = max(0.0, min(n - 1.0001, (wx - x0) / step))
        fz = max(0.0, min(n - 1.0001, (wz - z0) / step))
        i, j = int(math.floor(fx)), int(math.floor(fz))
        tx, tz = fx - i, fz - j
        h00, h10 = float(h[j, i]), float(h[j, i + 1])
        h01, h11 = float(h[j + 1, i]), float(h[j + 1, i + 1])
        if tx + tz <= 1.0:
            return h00 + (h10 - h00) * tx + (h01 - h00) * tz
        return h11 + (h01 - h11) * (1.0 - tx) + (h10 - h11) * (1.0 - tz)


def _load_road_grid():
    """Load exact FSB triangles for road materials {0, 1, 10, 13} across the Red Zone."""
    fsb = _FastRoadSampler()
    return fsb, fsb.grid, fsb.cell_size, fsb.tri_count


def _pt_in_tri_2d(px, pz, x0, z0, x1, z1, x2, z2):
    d1 = (px - x1) * (z0 - z1) - (x0 - x1) * (pz - z1)
    d2 = (px - x2) * (z1 - z2) - (x1 - x2) * (pz - z2)
    d3 = (px - x0) * (z2 - z0) - (x2 - x0) * (pz - z0)
    has_neg = (d1 < -1e-6) or (d2 < -1e-6) or (d3 < -1e-6)
    has_pos = (d1 > 1e-6) or (d2 > 1e-6) or (d3 > 1e-6)
    return not (has_neg and has_pos)


def _hits_road(x, z, grid, cell_size):
    cell = grid.get((int(math.floor(x / cell_size)), int(math.floor(z / cell_size))))
    if not cell:
        return False
    for x0, z0, x1, z1, x2, z2 in cell:
        if _pt_in_tri_2d(x, z, x0, z0, x1, z1, x2, z2):
            return True
    return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    with open(LANDMARKS_PATH, "r", encoding="utf-8") as fh:
        lm_doc = json.load(fh)
    buildings = lm_doc["buildings"]
    by_id = {b["id"]: b for b in buildings}
    non_tree_entries = [
        b for b in buildings
        if not b.get("glb", "").startswith("tree_")
        and not b["id"].startswith(SACRED_PREFIXES)
    ]
    masks_by_id = {b["id"]: _collect_entry_masks(b) for b in non_tree_entries}

    # Build exclusion envelopes for hand-tuned drive-in/walk-in interiors so no outer
    # zone box ever seals off Parkhaus ZOB, Aral forecourt, or Marktplatz Arcade.
    preserved_envelopes = []
    for pid in PRESERVE_EXISTING_IDS:
        entry = by_id.get(pid)
        if not entry:
            continue
        cbs = entry.get("collisionBoxes") or []
        if not cbs:
            continue
        x0 = min(float(c["minX"]) for c in cbs) - 2.0
        x1 = max(float(c["maxX"]) for c in cbs) + 2.0
        z0 = min(float(c["minZ"]) for c in cbs) - 2.0
        z1 = max(float(c["maxZ"]) for c in cbs) + 2.0
        preserved_envelopes.append((x0, x1, z0, z1))

    print("[SYNC] Loading live FSB road triangles across Red Zone...")
    fsb, road_grid, cell_size, tri_count = _load_road_grid()
    print(f"[SYNC] Loaded {tri_count} road triangles (mats {sorted(ROAD_MATS)})")

    assigned = defaultdict(list)
    stats = defaultdict(int)
    seen_box_keys = set()

    for path in sorted(glob.glob(os.path.join(COLLISION_DIR, "*.json"))):
        fname = os.path.basename(path)
        if fname in ("baunatal_redzone_master_collisions.json",
                     "parkhaus_zob_collisions.json",
                     "marktplatz_arcade_interior_collisions.json"):
            continue
        with open(path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        boxes = data.get("boxes", data) if isinstance(data, dict) else data
        if not isinstance(boxes, list):
            continue
        hints = FILE_PREFIX_HINTS.get(fname, ())
        # RZ15 low garden/retaining walls (mz22/mz24): accept walls down to 0.85 m
        # and 0.25 m width while keeping all other zones on default 1.5 m / 0.35 m gates.
        is_rz15_zone = fname in ("mz22_collisions.json", "mz24_collisions.json")
        min_box_h = 0.85 if is_rz15_zone else 1.5
        min_box_w = 0.25 if is_rz15_zone else 0.35

        for bx in boxes:
            stats["total_raw"] += 1
            kind = str(bx.get("kind", "building")).lower().strip()
            if kind in SKIP_KINDS:
                stats["skipped_kind"] += 1
                continue
            try:
                cx = float(bx["cx"])
                cz = float(bx["cz"])
                length = float(bx["length"])
                width = float(bx["width"])
                yaw_deg = float(bx.get("yawDeg", 0.0))
                base_y = float(bx.get("baseY", fsb.hgt_at(cx, cz)))
                height = float(bx.get("height", 0.0))
            except Exception:
                stats["skipped_bad_schema"] += 1
                continue
            if height < min_box_h or length < 0.35 or width < min_box_w:
                stats["skipped_small"] += 1
                continue
            if not all(math.isfinite(v) for v in (cx, cz, length, width, yaw_deg, base_y, height)):
                stats["skipped_nan"] += 1
                continue

            # Resolve target landmark_id
            lm_id = bx.get("landmark_id")
            if lm_id not in by_id:
                lm_id = None
                # Match by zone prefix + mask containment first
                candidates = [
                    b for b in non_tree_entries
                    if (not hints or any(b["id"].startswith(p) for p in hints))
                    and b["id"] not in PRESERVE_EXISTING_IDS
                ]
                for pad in (0.0, 2.5):
                    hits = [b for b in candidates if _point_in_masks(cx, cz, masks_by_id[b["id"]], pad=pad)]
                    if hits:
                        hits.sort(key=lambda b: (b["x"] - cx) ** 2 + (b["z"] - cz) ** 2)
                        lm_id = hits[0]["id"]
                        break
                if lm_id is None and candidates:
                    # Nearest candidate within 260 m from same zone file
                    candidates.sort(key=lambda b: (b["x"] - cx) ** 2 + (b["z"] - cz) ** 2)
                    d2 = (candidates[0]["x"] - cx) ** 2 + (candidates[0]["z"] - cz) ** 2
                    if d2 <= 260.0 * 260.0:
                        lm_id = candidates[0]["id"]

            if not lm_id or lm_id in PRESERVE_EXISTING_IDS or lm_id.startswith(SACRED_PREFIXES):
                stats["skipped_unmapped_or_preserved"] += 1
                continue

            # Strict live-FSB road clearance & preserved-interior protection across all 13 OBB points
            pts = _obb_sample_points(cx, cz, length, width, yaw_deg)
            if any(_point_in_masks(px, pz, preserved_envelopes) for px, pz in pts):
                stats["skipped_interior_overlap"] += 1
                continue
            if any(_hits_road(px, pz, road_grid, cell_size) for px, pz in pts):
                stats["skipped_road_hit"] += 1
                continue

            dedup_key = (lm_id, round(cx, 1), round(cz, 1), round(length, 1), round(width, 1))
            if dedup_key in seen_box_keys:
                stats["skipped_dedup"] += 1
                continue
            seen_box_keys.add(dedup_key)

            min_x, max_x, min_z, max_z = _obb_aabb(cx, cz, length, width, yaw_deg)
            min_y = round(base_y - 0.5, 3)
            max_y = round(base_y + height, 3)
            assigned[lm_id].append({
                "cx": round(cx, 3),
                "cz": round(cz, 3),
                "length": round(length, 3),
                "width": round(width, 3),
                "yawDeg": round(yaw_deg, 2),
                "minX": min_x,
                "maxX": max_x,
                "minZ": min_z,
                "maxZ": max_z,
                "minY": min_y,
                "maxY": max_y,
            })
            stats["accepted"] += 1

    print("[SYNC] Stats:", dict(stats))
    print(f"[SYNC] Landmarks receiving OBB collisionBoxes: {len(assigned)} (+ {len(PRESERVE_EXISTING_IDS)} preserved interiors = {len(assigned) + len(PRESERVE_EXISTING_IDS)} total)")
    for lid in sorted(assigned):
        print(f"  {lid}: {len(assigned[lid])} boxes")

    if args.dry_run:
        print("[SYNC] Dry-run complete; landmarks.json unchanged.")
        return

    updated_count = 0
    for b in buildings:
        bid = b["id"]
        if bid in PRESERVE_EXISTING_IDS:
            continue
        if bid in assigned:
            b["collisionBoxes"] = assigned[bid]
            updated_count += 1

    tmp_path = LANDMARKS_PATH + ".tmp"
    with open(tmp_path, "w", encoding="utf-8") as fh:
        json.dump(lm_doc, fh, indent=2, ensure_ascii=True)
        fh.write("\n")
    os.replace(tmp_path, LANDMARKS_PATH)
    print(f"[SYNC] Atomically wrote collisionBoxes for {updated_count} landmarks into {LANDMARKS_PATH}")


if __name__ == "__main__":
    main()
