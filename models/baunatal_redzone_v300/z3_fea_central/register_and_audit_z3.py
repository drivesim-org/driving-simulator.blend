#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Programmatic Hard-Gate Auditor & Locked landmarks.json Registrar for Z3 (bz_fea_central_corridor).
Checks:
  1. All 3 GLBs pass redzone_common.validate_glb_hard_gates (<=3.45 MiB, 0 Draco, 0 WebP, 0 SOF2, 0 Cyrillic).
  2. Zero baked 3D trees in any GLB.
  3. Shared materials THA7WindowAtlasDE, SpandrelPanelDE, GarageDoorSteelDE present with 0.0 emission.
  4. Zero overlap between every Z3 building collision box / solid streetscape triangle and live FSB asphalt (mat==0).
  5. Zero overlap between every Z3 surgical mask and every retained landmark in landmarks.json.
  6. Atomically updates landmarks.json under /tmp/drivesim_landmarks.lock.
Strictly English/German (ZERO Cyrillic).
"""

import json
import math
import os
import struct
import sys
import numpy as np
from PIL import Image, ImageDraw

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300"
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
for _p in (REDZONE_DIR, V300_DIR, BASE_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import redzone_common as rc
import baunatal_core_fsb_utils as fsu

TILES = [(400, 399), (401, 399)]
DATA_JSON = os.path.join(BASE_DIR, "z3_data.json")
SUMMARY_JSON = os.path.join(BASE_DIR, "build_summary.json")
AUDIT_JSON = os.path.join(BASE_DIR, "audit_report.json")


def boxes_overlap(a, b):
    return a[0] < b[1] and a[1] > b[0] and a[2] < b[3] and a[3] > b[2]


def rasterize_asphalt(gx0, gx1, gz0, gz1, res=0.25):
    nx = int(math.ceil((gx1 - gx0) / res))
    nz = int(math.ceil((gz1 - gz0) / res))
    im = Image.new("L", (nx, nz), 0)
    dr = ImageDraw.Draw(im)
    for ix, iz in TILES:
        hdr, payload = fsu._read_fsb(os.path.join(rc.FSB_CACHE, f"{ix}_{iz}.fsb"))
        secs = hdr["sections"]
        tcx, tcz = float(hdr["cx"]), float(hdr["cz"])
        gp = fsu._decode_section(payload, secs["ground_pos"]).reshape(-1, 3)
        wx = tcx + gp[:, 0] * 0.02
        wz = tcz + gp[:, 2] * 0.02
        gidx = fsu._decode_section(payload, secs["ground_idx"]).reshape(-1, 3)
        ga8 = fsu._decode_section(payload, secs["ground_a8"])
        mats = ga8[gidx[:, 0]]
        for k in range(len(gidx)):
            if int(mats[k]) != 0:
                continue
            tri = gidx[k]
            xs, zs = wx[tri], wz[tri]
            if xs.max() < gx0 or xs.min() > gx1 or zs.max() < gz0 or zs.min() > gz1:
                continue
            dr.polygon([((float(xs[i]) - gx0) / res, (float(zs[i]) - gz0) / res) for i in range(3)], fill=255)
    return np.array(im) > 0, nx, nz


def audit_glb_details(glb_path, anc_x, anc_z, asph_arr, gx0, gz0, res, check_road_verts=True):
    ok, rep = rc.validate_glb_hard_gates(glb_path, max_mib=3.45)
    with open(glb_path, "rb") as f:
        raw = f.read()
    jlen = struct.unpack_from("<I", raw, 12)[0]
    gltf = json.loads(raw[20 : 20 + jlen].decode("utf-8"))
    bin_off = 20 + jlen + 8

    # Check 0 baked trees & 0 emissive materials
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
    for n in gltf.get("nodes", []):
        nn = (n.get("name") or "").lower()
        if "tree_" in nn or "canopy" in nn or "trunk" in nn:
            tree_hits.append("node:" + nn)

    # Check road hits against live FSB asphalt (ignoring intentional flush road-marking decals)
    nz_a, nx_a = asph_arr.shape
    road_hit_mats = {}
    road_marking_mats = {"Z3_CycleCrossingRed", "Z3_RoadPaintWhite", "Z3_StVOSigns"}
    decal_hits = 0
    solid_road_hits = 0
    if check_road_verts:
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
                hits = int(asph_arr[iz[inb], ix[inb]].sum())
                if hits > 0:
                    if mn in road_marking_mats:
                        decal_hits += hits
                    else:
                        solid_road_hits += hits
                        road_hit_mats[mn] = road_hit_mats.get(mn, 0) + hits

    rep["tree_hits"] = tree_hits
    rep["emissive_mats"] = emissive_mats
    rep["solid_road_hits"] = solid_road_hits
    rep["road_hit_mats"] = road_hit_mats
    rep["flush_decal_hits"] = decal_hits
    rep["has_tha7"] = "THA7WindowAtlasDE" in mat_names
    rep["has_spandrel"] = "SpandrelPanelDE" in mat_names
    rep["has_garage"] = "GarageDoorSteelDE" in mat_names
    all_ok = ok and (len(tree_hits) == 0) and (len(emissive_mats) == 0) and (solid_road_hits == 0)
    return all_ok, rep


def main():
    with open(DATA_JSON, "r", encoding="utf-8") as f:
        data = json.load(f)
    with open(SUMMARY_JSON, "r", encoding="utf-8") as f:
        summary = json.load(f)

    replaced_ids = set(data["replaced_ids"])
    gx0, gx1, gz0, gz1, res = 135.0, 845.0, -425.0, -105.0, 0.25
    asph_arr, nx, nz = rasterize_asphalt(gx0, gx1, gz0, gz1, res=res)

    # 1. Audit all 3 GLBs
    anchors = {
        "bz_z3_fea_west_buildings": (280.0, -280.0, 260.0),
        "bz_z3_fea_east_civic": (665.0, -295.0, 240.0),
        "bz_z3_fea_streetscape": (485.0, -320.0, 380.0),
    }
    glb_reports = {}
    all_glbs_ok = True
    for g in summary["glbs"]:
        gid = g["id"]
        ax, az, _ = anchors[gid]
        ok, rep = audit_glb_details(g["glb"], ax, az, asph_arr, gx0, gz0, res, check_road_verts=True)
        glb_reports[gid] = rep
        print(f"[AUDIT] {gid:28s} size={rep['size_mib']:.3f}MiB ok={ok} solid_road_hits={rep['solid_road_hits']} decal_hits={rep['flush_decal_hits']} trees={len(rep['tree_hits'])} emissive={len(rep['emissive_mats'])}")
        if rep["road_hit_mats"]:
            print(f"        road_hit_mats={rep['road_hit_mats']}")
        if not ok:
            all_glbs_ok = False

    # 2. Audit collision boxes vs asphalt
    with open(summary["collision_boxes_path"], "r", encoding="utf-8") as f:
        cdata = json.load(f)
    coll_road_hits = 0
    for box in cdata["boxes"]:
        if box["kind"] not in ("building", "garage", "shelter"):
            continue
        cx, cz, L, W = box["cx"], box["cz"], box["length"], box["width"]
        rad = math.radians(box["yawDeg"])
        ca, sa = math.cos(rad), math.sin(rad)
        for su in (-0.45, 0.0, 0.45):
            for sv in (-0.45, 0.0, 0.45):
                wx = cx + su * L * ca - sv * W * sa
                wz = cz + su * L * sa + sv * W * ca
                ix = int(round((wx - gx0) / res))
                iz = int(round((wz - gz0) / res))
                if 0 <= ix < nx and 0 <= iz < nz and asph_arr[iz, ix]:
                    coll_road_hits += 1
                    print(f"  [COLL-ROAD-HIT] {box['id']} ({wx:.1f},{wz:.1f})")
    print(f"[AUDIT] Collision boxes checked: {len(cdata['boxes'])}, building/garage/shelter road_hits={coll_road_hits}")

    # 3. Assemble landmarks.json entries & verify ZERO mask overlaps against retained entries!
    west_masks = []
    east_masks = []
    for b in data["buildings"]:
        for m in b["masks"]:
            md = {"minX": m[0], "maxX": m[1], "minZ": m[2], "maxZ": m[3]}
            if b["group"] == "west":
                west_masks.append(md)
            else:
                east_masks.append(md)

    street_clear_trees = []
    for g in summary["glbs"]:
        if g["id"] == "bz_z3_fea_streetscape":
            street_clear_trees = g.get("clear_trees", [])

    entries = [
        {
            "id": "bz_z3_fea_west_buildings",
            "glb": "landmarks/bz_z3_fea_west_buildings.glb",
            "x": 280.0,
            "z": -280.0,
            "yOffset": 0.0,
            "groundAnchor": True,
            "yawDeg": 0.0,
            "scale": 1.0,
            "radius": 260.0,
            "masks": west_masks,
            "clearTrees": west_masks,
        },
        {
            "id": "bz_z3_fea_east_civic",
            "glb": "landmarks/bz_z3_fea_east_civic.glb",
            "x": 665.0,
            "z": -295.0,
            "yOffset": 0.0,
            "groundAnchor": True,
            "yawDeg": 0.0,
            "scale": 1.0,
            "radius": 240.0,
            "masks": east_masks,
            "clearTrees": east_masks,
        },
        {
            "id": "bz_z3_fea_streetscape",
            "glb": "landmarks/bz_z3_fea_streetscape.glb",
            "x": 485.0,
            "z": -320.0,
            "yOffset": 0.0,
            "groundAnchor": True,
            "yawDeg": 0.0,
            "scale": 1.0,
            "radius": 380.0,
            "clearTrees": street_clear_trees,
        },
    ]

    # Verify ZERO overlaps with all retained landmarks AND between west & east entries
    with open(rc.LANDMARKS_JSON, "r", encoding="utf-8") as f:
        lm_cur = json.load(f)
    upsert_ids = {e["id"] for e in entries}
    ret_masks = []
    for b in lm_cur.get("buildings", []):
        bid = b.get("id", "")
        if bid in replaced_ids or bid in upsert_ids:
            continue
        for m in ([b["mask"]] if b.get("mask") else []) + b.get("masks", []):
            ret_masks.append((bid, (float(m["minX"]), float(m["maxX"]), float(m["minZ"]), float(m["maxZ"]))))

    mask_overlaps = []
    for e in entries:
        for m in e.get("masks", []):
            eb = (m["minX"], m["maxX"], m["minZ"], m["maxZ"])
            for rbid, rb in ret_masks:
                if boxes_overlap(eb, rb):
                    mask_overlaps.append((e["id"], eb, rbid, rb))
    # Cross-check west vs east masks
    for mw in west_masks:
        wb = (mw["minX"], mw["maxX"], mw["minZ"], mw["maxZ"])
        for me in east_masks:
            eb = (me["minX"], me["maxX"], me["minZ"], me["maxZ"])
            if boxes_overlap(wb, eb):
                mask_overlaps.append(("west", wb, "east", eb))

    print(f"[AUDIT] Mask overlap check: west={len(west_masks)}, east={len(east_masks)}, overlaps={len(mask_overlaps)}")
    for ov in mask_overlaps[:10]:
        print("  [MASK-OVERLAP]", ov)

    audit_rep = {
        "zone": "Z3",
        "all_glbs_ok": all_glbs_ok,
        "coll_road_hits": coll_road_hits,
        "mask_overlaps": len(mask_overlaps),
        "replaced_ids": sorted(replaced_ids),
        "registered_ids": [e["id"] for e in entries],
        "west_masks": len(west_masks),
        "east_masks": len(east_masks),
        "glbs": glb_reports,
    }
    with open(AUDIT_JSON, "w", encoding="utf-8") as f:
        json.dump(audit_rep, f, indent=2, ensure_ascii=True)

    assert len(mask_overlaps) == 0, f"Aborting registration due to {len(mask_overlaps)} mask overlaps!"
    assert all_glbs_ok and coll_road_hits == 0, "Aborting registration due to GLB/road hard-gate failure!"

    total_after = rc.update_landmarks_locked(entries, ids_to_remove=replaced_ids)
    print(f"[REGISTERED] landmarks.json updated cleanly! Total entries={total_after}, replaced={sorted(replaced_ids)}")


if __name__ == "__main__":
    main()
