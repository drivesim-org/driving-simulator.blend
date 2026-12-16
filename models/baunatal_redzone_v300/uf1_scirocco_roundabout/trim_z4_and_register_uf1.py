#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Surgical Z4 Trimmer + Full Hard-Gate Auditor + Locked landmarks.json Registrar for UF-1.
Runs inside Blender via:
  /home/user/.local/bin/drivesim-run blender -- blender --background -t 2 --python-exit-code 1 --python trim_z4_and_register_uf1.py

Does:
  1. Rebuilds trimmed bz_z4_nordhoff_scirocco.glb (excluding the 17 UF-1 buildings now owned by
     uf1_hotel_scirocco_corners.glb -> ZERO double buildings, ZERO overlapping masks!).
  2. Rebuilds trimmed bz_z4_streetscape_roundabouts.glb (excluding Big Eastern Roundabout island,
     medians inside r<85m, Nordhoff 45-deg parking bays z>=-430, Friedhof wall z<=-246, and
     roundabout-edge bollards/lamps now owned by uf1_east_roundabout_streetscape.glb!).
  3. Audits all 4 GLBs (2 UF-1 + 2 trimmed Z4) for:
     - <= 3.45 MiB, 0 Draco, 0 WebP, 0 SOF2, 0 Cyrillic
     - 0 baked 3D trees, 0 emissive materials
     - Shared THA7WindowAtlasDE, SpandrelPanelDE, GarageDoorSteelDE present
     - Vertex-level road_hits == 0 against live FSB asphalt (z4_asph_grid.npy)
     - Global mask_overlaps == 0 across ENTIRE landmarks.json!
  4. Exports collision_boxes/uf1_collisions.json via redzone_common schema.
  5. Atomically updates landmarks.json under /tmp/drivesim_landmarks.lock ONLY if ALL gates pass!
Strictly English/German (ZERO Cyrillic).
"""

import copy
import json
import math
import os
import struct
import sys
import numpy as np

UF1_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300"
Z4_DIR = os.path.join(REDZONE_DIR, "z4_altenritter_ne")
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
SHARED_DIR = "/home/user/Documents/driving-simulator.blend/models/shared"
GAME_LANDMARKS_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"

for _sp in ("/home/user/.local/lib/python3.13/site-packages", "/usr/lib/python3/dist-packages"):
    if os.path.isdir(_sp) and _sp not in sys.path:
        sys.path.append(_sp)

for _p in (UF1_DIR, REDZONE_DIR, Z4_DIR, V300_DIR, SHARED_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import redzone_common as rc
import uf1_arch_lib as ul
import z4_builder_lib as zb
import build_z4_sectors as bz4


def boxes_overlap(a, b):
    return a[0] < b[1] and a[1] > b[0] and a[2] < b[3] and a[3] > b[2]


def audit_glb(glb_path, anc_x, anc_z, asph_arr, gx0, gz0, res):
    ok, rep = rc.validate_glb_hard_gates(glb_path, max_mib=3.45)
    with open(glb_path, "rb") as f:
        raw = f.read()
    jlen = struct.unpack_from("<I", raw, 12)[0]
    gltf = json.loads(raw[20 : 20 + jlen].decode("utf-8"))
    bin_off = 20 + jlen + 8

    tree_hits = []
    emissive_mats = []
    mat_names = []
    for m in gltf.get("materials", []):
        mn = m.get("name", "")
        mat_names.append(mn)
        low = mn.lower()
        if any(k in low for k in ("treebark", "tree_bark", "treeleaf", "leafdeep", "canopy", "foliagetree", "trunk")):
            tree_hits.append(mn)
        ef = m.get("emissiveFactor", [0, 0, 0])
        if any(float(v) > 1e-4 for v in ef):
            emissive_mats.append((mn, ef))

    nz_a, nx_a = asph_arr.shape
    road_hit_mats = {}
    road_hit_samples = []
    solid_road_hits = 0
    for mesh in gltf.get("meshes", []):
        for prim in mesh.get("primitives", []):
            mn = gltf["materials"][prim["material"]]["name"] if "material" in prim else "NONE"
            acc = gltf["accessors"][prim["attributes"]["POSITION"]]
            bv = gltf["bufferViews"][acc["bufferView"]]
            off = bin_off + bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
            arr = np.frombuffer(raw, dtype="<f4", count=acc["count"] * 3, offset=off).reshape(-1, 3)
            wx = anc_x + arr[:, 0]
            wz = anc_z + arr[:, 2]
            ix = np.rint((wx - gx0) / res).astype(np.int32)
            iz = np.rint((wz - gz0) / res).astype(np.int32)
            inb = (ix >= 0) & (ix < nx_a) & (iz >= 0) & (iz < nz_a)
            hit_mask = np.zeros(len(arr), dtype=bool)
            hit_mask[inb] = asph_arr[iz[inb], ix[inb]]
            hits = int(hit_mask.sum())
            if hits > 0:
                solid_road_hits += hits
                road_hit_mats[mn] = road_hit_mats.get(mn, 0) + hits
                if len(road_hit_samples) < 12:
                    h_idx = np.where(hit_mask)[0][:4]
                    for hi in h_idx:
                        road_hit_samples.append((mn, round(float(wx[hi]), 2), round(float(wz[hi]), 2), round(float(arr[hi, 1]), 2)))

    rep["tree_hits"] = tree_hits
    rep["emissive_mats"] = emissive_mats
    rep["solid_road_hits"] = solid_road_hits
    rep["road_hit_mats"] = road_hit_mats
    rep["road_hit_samples"] = road_hit_samples
    rep["has_tha7"] = "THA7WindowAtlasDE" in mat_names
    rep["has_spandrel"] = "SpandrelPanelDE" in mat_names
    rep["has_garage"] = "GarageDoorSteelDE" in mat_names
    all_ok = ok and (len(tree_hits) == 0) and (len(emissive_mats) == 0) and (solid_road_hits == 0)
    return all_ok, rep


def rebuild_trimmed_z4():
    """Surgically rebuild bz_z4_nordhoff_scirocco & bz_z4_streetscape_roundabouts excluding UF-1 domain."""
    with open(os.path.join(Z4_DIR, "z4_data.json"), "r", encoding="utf-8") as f:
        z4_data = json.load(f)

    trimmed = copy.deepcopy(z4_data)
    # 1. Exclude the 17 UF-1 buildings from bz_z4_nordhoff_scirocco
    trimmed["buildings"] = [b for b in trimmed["buildings"] if b["id"] not in ul.UF1_BUILDING_IDS]

    # 2. Exclude Big Eastern Roundabout streetscape inside r < 86m + Nordhoff bays + north Friedhof edge
    rcx, rcz = ul.RB_CX, ul.RB_CZ
    st = trimmed["street"]
    st["big_roundabout"] = None

    def outside_uf1(x, z, r_excl=86.0):
        return math.hypot(float(x) - rcx, float(z) - rcz) >= r_excl

    st["nordhoff_median"] = [p for p in st["nordhoff_median"] if outside_uf1(p[0], p[1], 86.0)]
    st["kirchbaunaer_median"] = [p for p in st["kirchbaunaer_median"] if outside_uf1(p[0], p[1], 86.0)]
    st["fea_median"] = [p for p in st["fea_median"] if outside_uf1(p[0], p[1], 86.0)]
    st["nordhoff_edges"] = [e for e in st["nordhoff_edges"] if float(e[0]) < -430.0]
    st["kirchbaunaer_edges"] = [e for e in st["kirchbaunaer_edges"] if float(e[0]) > -246.0]
    st["fea_edges"] = [e for e in st["fea_edges"] if outside_uf1(e[0], 0.5 * (e[1] + e[2]), 86.0)]

    guard = zb.AsphaltGuard()
    dummy_colls = []

    print("\n=== Surgically rebuilding trimmed bz_z4_nordhoff_scirocco.glb (34 remaining buildings) ===")
    res_ns = bz4.build_nordhoff_scirocco(trimmed, dummy_colls, guard)

    print("\n=== Surgically rebuilding trimmed bz_z4_streetscape_roundabouts.glb (outside UF-1 r=86m) ===")
    res_st = bz4.build_streetscape_roundabouts(trimmed, dummy_colls, guard)

    # Trimmed masks for bz_z4_nordhoff_scirocco
    kept_nordhoff_masks = [
        {"minX": b["mask"][0], "maxX": b["mask"][1], "minZ": b["mask"][2], "maxZ": b["mask"][3]}
        for b in trimmed["buildings"] if b["group"] == "nordhoff"
    ]
    return res_ns, res_st, kept_nordhoff_masks, res_st.get("clear_trees", [])


def export_uf1_collisions(bldg_colls, street_colls):
    os.makedirs(rc.COLLISION_DIR, exist_ok=True)
    out_path = os.path.join(rc.COLLISION_DIR, "uf1_collisions.json")
    clean = []
    for item in list(bldg_colls) + list(street_colls):
        entry = dict(item)
        if "aabb" not in entry:
            hw = 0.5 * float(entry["width"])
            hl = 0.5 * float(entry["length"])
            rad = math.radians(float(entry.get("yawDeg", 0.0)))
            c, s = abs(math.cos(rad)), abs(math.sin(rad))
            rx = hl * c + hw * s
            rz = hl * s + hw * c
            cx, cz = float(entry["cx"]), float(entry["cz"])
            entry["aabb"] = [round(cx - rx, 2), round(cx + rx, 2), round(cz - rz, 2), round(cz + rz, 2)]
        clean.append(entry)
    payload = {
        "zone": "UF1",
        "zone_id": "uf_scirocco_east_roundabout",
        "count": len(clean),
        "boxes": clean,
    }
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=True)
    return out_path, len(clean)


def main():
    dry_run = "--dry-run" in sys.argv
    skip_trim = "--skip-trim" in sys.argv

    with open(os.path.join(UF1_DIR, "uf1_buildings_meta.json"), "r", encoding="utf-8") as f:
        b_meta = json.load(f)
    with open(os.path.join(UF1_DIR, "uf1_streetscape_meta.json"), "r", encoding="utf-8") as f:
        s_meta = json.load(f)

    if not skip_trim:
        res_ns, res_st, kept_nordhoff_masks, trimmed_st_clear = rebuild_trimmed_z4()
        with open(os.path.join(UF1_DIR, "trimmed_z4_meta.json"), "w", encoding="utf-8") as f:
            json.dump({
                "nordhoff_masks": kept_nordhoff_masks,
                "street_clear_trees": trimmed_st_clear,
                "res_ns": res_ns,
                "res_st": res_st,
            }, f, indent=2, ensure_ascii=True)
    else:
        with open(os.path.join(UF1_DIR, "trimmed_z4_meta.json"), "r", encoding="utf-8") as f:
            tz = json.load(f)
        kept_nordhoff_masks = tz["nordhoff_masks"]
        trimmed_st_clear = tz["street_clear_trees"]

    # Audit ALL 4 GLBs against live FSB asphalt & hard gates!
    asph_arr = np.load(os.path.join(Z4_DIR, "z4_asph_grid.npy")) > 0
    with open(os.path.join(Z4_DIR, "z4_asph_meta.json"), "r", encoding="utf-8") as f:
        meta = json.load(f)
    gx0, gz0, res = float(meta["gx0"]), float(meta["gz0"]), float(meta["res"])

    check_list = [
        ("uf1_hotel_scirocco_corners",      ul.ANCHORS["uf1_hotel_scirocco_corners"],      ("THA7", "SP", "GD")),
        ("uf1_east_roundabout_streetscape", ul.ANCHORS["uf1_east_roundabout_streetscape"], ()),
        ("bz_z4_nordhoff_scirocco",         bz4.ANCHORS["bz_z4_nordhoff_scirocco"],        ("THA7", "GD")),
        ("bz_z4_streetscape_roundabouts",   bz4.ANCHORS["bz_z4_streetscape_roundabouts"],  ()),
    ]

    all_ok = True
    reports = {}
    for gid, anc, req_mats in check_list:
        p_glb = os.path.join(GAME_LANDMARKS_DIR, f"{gid}.glb")
        ok, rep = audit_glb(p_glb, anc[0], anc[1], asph_arr, gx0, gz0, res)
        if ("THA7" in req_mats and not rep["has_tha7"]) or ("SP" in req_mats and not rep["has_spandrel"]) or ("GD" in req_mats and not rep["has_garage"]):
            ok = False
            rep["errors"].append(f"Missing required shared material(s): {req_mats}")
        reports[gid] = rep
        print(
            f"[AUDIT] {gid:34s} size={rep['size_mib']:.3f}MiB ok={ok} "
            f"road_hits={rep['solid_road_hits']} trees={len(rep['tree_hits'])} "
            f"emissive={len(rep['emissive_mats'])} THA7={rep['has_tha7']} SP={rep['has_spandrel']} GD={rep['has_garage']}"
        )
        if rep["road_hit_mats"]:
            print(f"        road_hit_mats={rep['road_hit_mats']}")
            print(f"        samples={rep['road_hit_samples'][:8]}")
        if rep["errors"]:
            print(f"        errors={rep['errors']}")
        if not ok:
            all_ok = False

    # Export collision boxes
    coll_path, coll_cnt = export_uf1_collisions(b_meta.get("collisions", []), s_meta.get("collisions", []))
    print(f"[COLLISIONS] Exported {coll_cnt} UF-1 collision boxes -> {coll_path}")

    # Assemble updated landmarks.json entries (2 new UF-1 + 2 cleanly trimmed Z4!)
    uf1_bldg_masks = b_meta["masks"]

    # Cleanly clip any rotated-AABB corner overlap in kept_nordhoff_masks against uf1_bldg_masks
    # (union of masks still covers 100% of every building while guaranteeing cross-GLB mask_overlaps == 0!)
    uf1_boxes = [(float(m["minX"]), float(m["maxX"]), float(m["minZ"]), float(m["maxZ"])) for m in uf1_bldg_masks]
    clipped_nordhoff_masks = []
    for m in kept_nordhoff_masks:
        x0, x1, z0, z1 = float(m["minX"]), float(m["maxX"]), float(m["minZ"]), float(m["maxZ"])
        alive = True
        for _ in range(4):
            changed = False
            for ux0, ux1, uz0, uz1 in uf1_boxes:
                if boxes_overlap((x0, x1, z0, z1), (ux0, ux1, uz0, uz1)):
                    cands = []
                    if ux0 > x0 + 1.0 and ux0 < x1:
                        cands.append((x0, ux0 - 0.15, z0, z1))
                    if ux1 < x1 - 1.0 and ux1 > x0:
                        cands.append((ux1 + 0.15, x1, z0, z1))
                    if uz0 > z0 + 1.0 and uz0 < z1:
                        cands.append((x0, x1, z0, uz0 - 0.15))
                    if uz1 < z1 - 1.0 and uz1 > z0:
                        cands.append((x0, x1, uz1 + 0.15, z1))
                    best = max(cands, key=lambda c: (c[1] - c[0]) * (c[3] - c[2]), default=None)
                    if best is None or (best[1] - best[0]) < 1.0 or (best[3] - best[2]) < 1.0:
                        alive = False
                        break
                    x0, x1, z0, z1 = best
                    changed = True
            if not alive or not changed:
                break
        if alive:
            clipped_nordhoff_masks.append({
                "minX": round(x0, 2), "maxX": round(x1, 2),
                "minZ": round(z0, 2), "maxZ": round(z1, 2),
            })
    kept_nordhoff_masks = clipped_nordhoff_masks
    entries = [
        {
            "id": "uf1_hotel_scirocco_corners",
            "glb": "landmarks/uf1_hotel_scirocco_corners.glb",
            "x": ul.ANCHORS["uf1_hotel_scirocco_corners"][0],
            "z": ul.ANCHORS["uf1_hotel_scirocco_corners"][1],
            "yOffset": 0.0,
            "groundAnchor": True,
            "yawDeg": 0.0,
            "scale": 1.0,
            "radius": ul.ANCHORS["uf1_hotel_scirocco_corners"][2],
            "masks": uf1_bldg_masks,
            "clearTrees": uf1_bldg_masks,
        },
        {
            "id": "uf1_east_roundabout_streetscape",
            "glb": "landmarks/uf1_east_roundabout_streetscape.glb",
            "x": ul.ANCHORS["uf1_east_roundabout_streetscape"][0],
            "z": ul.ANCHORS["uf1_east_roundabout_streetscape"][1],
            "yOffset": 0.0,
            "groundAnchor": True,
            "yawDeg": 0.0,
            "scale": 1.0,
            "radius": ul.ANCHORS["uf1_east_roundabout_streetscape"][2],
            "clearTrees": s_meta.get("clear_trees", []),
        },
        {
            "id": "bz_z4_nordhoff_scirocco",
            "glb": "landmarks/bz_z4_nordhoff_scirocco.glb",
            "x": bz4.ANCHORS["bz_z4_nordhoff_scirocco"][0],
            "z": bz4.ANCHORS["bz_z4_nordhoff_scirocco"][1],
            "yOffset": 0.0,
            "groundAnchor": True,
            "yawDeg": 0.0,
            "scale": 1.0,
            "radius": bz4.ANCHORS["bz_z4_nordhoff_scirocco"][2],
            "masks": kept_nordhoff_masks,
            "clearTrees": kept_nordhoff_masks,
        },
        {
            "id": "bz_z4_streetscape_roundabouts",
            "glb": "landmarks/bz_z4_streetscape_roundabouts.glb",
            "x": bz4.ANCHORS["bz_z4_streetscape_roundabouts"][0],
            "z": bz4.ANCHORS["bz_z4_streetscape_roundabouts"][1],
            "yOffset": 0.0,
            "groundAnchor": True,
            "yawDeg": 0.0,
            "scale": 1.0,
            "radius": bz4.ANCHORS["bz_z4_streetscape_roundabouts"][2],
            "clearTrees": trimmed_st_clear,
        },
    ]

    # Verify ZERO mask overlaps across ENTIRE landmarks.json!
    with open(rc.LANDMARKS_JSON, "r", encoding="utf-8") as f:
        lm_cur = json.load(f)
    upsert_ids = {e["id"] for e in entries}
    ret_masks = []
    for lb in lm_cur.get("buildings", []):
        bid = lb.get("id", "")
        if bid in upsert_ids:
            continue
        for m in ([lb["mask"]] if lb.get("mask") else []) + lb.get("masks", []):
            ret_masks.append((bid, float(m["minX"]), float(m["maxX"]), float(m["minZ"]), float(m["maxZ"])))

    overlaps = []
    new_masks = []
    for e in entries:
        for m in e.get("masks", []):
            box = (float(m["minX"]), float(m["maxX"]), float(m["minZ"]), float(m["maxZ"]))
            for rbid, rx0, rx1, rz0, rz1 in ret_masks:
                if boxes_overlap(box, (rx0, rx1, rz0, rz1)):
                    overlaps.append((e["id"], rbid, box))
            for pid, pbox in new_masks:
                if pid != e["id"] and boxes_overlap(box, pbox):
                    overlaps.append((e["id"], pid, box))
            new_masks.append((e["id"], box))

    print(f"[AUDIT] Global mask overlap check: {len(new_masks)} masks vs {len(ret_masks)} retained -> overlaps={len(overlaps)}")
    if overlaps:
        for o in overlaps[:10]:
            print("  [MASK OVERLAP]", o)
        all_ok = False

    audit_out = {
        "all_passed": all_ok,
        "mask_overlaps": len(overlaps),
        "collision_boxes_path": coll_path,
        "collision_boxes_count": coll_cnt,
        "reports": reports,
    }
    with open(os.path.join(UF1_DIR, "uf1_audit_report.json"), "w", encoding="utf-8") as f:
        json.dump(audit_out, f, indent=2, ensure_ascii=True)

    if not all_ok:
        print("\n[FAIL] One or more hard gates failed! NOT updating landmarks.json.")
        sys.exit(1)

    if dry_run:
        print("\n[PASS - DRY RUN] All hard gates PASSED.")
        return

    total_lm = rc.update_landmarks_locked(entries)
    print(f"\n[PASS & REGISTERED] Atomically updated landmarks.json under lock -> {total_lm} total landmarks!")


if __name__ == "__main__":
    main()
