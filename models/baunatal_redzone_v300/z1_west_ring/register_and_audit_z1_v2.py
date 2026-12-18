#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Z1 West Ring polish final auditor & lock-safe landmarks.json registrar (v2).
Audits the 8 live UF3-built bz_z1_* GLBs + z1_collisions.json:
  - GLB hard gates (<=3.45 MiB, SOF0/PNG only, 0 Draco/WebP, 0 Cyrillic)
  - mandatory materials, 0 non-zero emissive, 0 baked tree names
  - zero opaque foliage core materials / zero core triangles
  - exact live .fsb GM_ASPHALT centroid audit (road_hits == 0 below 5.20 m)
  - strict barycentric overlay audit: 0 solid triangles > +2.5 cm above live GM_ASPHALT below 5.20 m
  - normalized collision box schema + 0 asphalt roadblocks
  - mask boundary wx <= 138.0 + 0 cross-entry mask overlaps
Updates only the 8 bz_z1_* entries in landmarks.json preserving all existing masks/clearTrees/radius,
using rc.update_landmarks_locked (self-locks /tmp/drivesim_landmarks.lock).
Strictly ASCII / 0 Cyrillic.
"""
import json
import math
import os
import re
import struct
import sys

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = os.path.dirname(BASE_DIR)
UF3_DIR = os.path.join(REDZONE_DIR, "uf3_west_ultra")
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
for _p in (V300_DIR, REDZONE_DIR, UF3_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)
if BASE_DIR not in sys.path:
    sys.path.append(BASE_DIR)

import redzone_common as rc
import baunatal_core_fsb_utils as fsu
import register_and_audit_uf3 as ruf3
import qa_levitation_curb_collision_audit as qa

CYR_RE = re.compile(r"[\u0400-\u04FF]")
TREE_BAD = ("tree", "canopy", "bark", "trunk", "leaf", "birch", "linden", "maple", "oak_tree")
CORE_BAD = ("hedgewoodycore", "mugoshrubcore", "autumnshrubcore")
Z1_LIVE_IDS = [
    "bz_z1_parkstadion_tennis",
    "bz_z1_eks_sporthalle_hero",
    "bz_z1_fea_west_houses",
    "bz_z1_genohotel_hero",
    "bz_z1_glatzer_west_houses",
    "bz_z1_north_altenritter_houses",
    "bz_z1_roundabouts_altenritter",
    "bz_z1_streetscape_sds_fea",
]
BUILDING_IDS = set(Z1_LIVE_IDS[:6])
HERO3 = {"bz_z1_parkstadion_tennis", "bz_z1_eks_sporthalle_hero", "bz_z1_genohotel_hero"}
ALPHA_MATS = {"UF_HedgeFoliageMask", "UF_MugoShrubMask", "UF_AutumnShrubMask", "UF_IvyCurtainMask"}


def _tri_height_at(pos, anc_y, b0, b1, b2):
    wy = anc_y + (pos[0, 1] * b0 + pos[1, 1] * b1 + pos[2, 1] * b2)
    return wy


def audit_glb(sid, entry, live_asph, ts):
    glb_path = os.path.join(rc.LANDMARKS_DIR, f"{sid}.glb")
    ok, rep = rc.validate_glb_hard_gates(glb_path, max_mib=3.45)
    errs = list(rep.get("errors", []))
    size_b, jstr, gltf, bdata = ruf3._read_glb(glb_path)
    mats_json = gltf.get("materials", [])
    mat_names = [m.get("name", "") for m in mats_json]
    img_names = [im.get("name", "") for im in gltf.get("images", [])]

    if sid in BUILDING_IDS:
        req = ["THA7WindowAtlasDE", "GarageDoorSteelDE"]
        if sid in HERO3:
            req.append("SpandrelPanelDE")
        for rq in req:
            if not any(mn == rq or mn.startswith(rq + ".") for mn in mat_names):
                errs.append(f"missing mandatory material {rq}")

    non_emissive = 0
    mask_mats = []
    for m in mats_json:
        mn = m.get("name", "")
        low = mn.lower()
        if any(b in low for b in TREE_BAD):
            errs.append(f"forbidden tree material {mn}")
        if any(b in low for b in CORE_BAD) or low.endswith("core"):
            errs.append(f"opaque foliage core material still present {mn}")
        ef = m.get("emissiveFactor", [0.0, 0.0, 0.0])
        if max(float(v) for v in ef) > 1e-4:
            errs.append(f"emissiveFactor {ef} on {mn}")
        if m.get("alphaMode") == "MASK":
            mask_mats.append(mn)
    for imn in img_names:
        if any(b in imn.lower() for b in TREE_BAD):
            errs.append(f"forbidden tree image {imn}")
        if any(b in imn.lower() for b in CORE_BAD):
            errs.append(f"core image {imn}")

    anc_x, anc_z = float(entry["x"]), float(entry["z"])
    anc_y = ts.hgt_at(anc_x, anc_z)

    total_tris = 0
    core_tris = 0
    foliage_tris = 0
    road_hits = 0
    raised_island_tris = 0
    hit_samples = []
    overlap_gt_25 = []
    max_overlay_below_52 = -999.0
    overpass_min_clear = 999.0
    tri_over_25_count = 0

    # 4x4 barycentric sub-sample grid per triangle for strict > +2.5 cm overlay audit
    bary_pts = []
    for i in range(1, 5):
        for j in range(1, 5 - i):
            k = 4 - i - j
            # weights sum to 4 -> scale 1/4, include interior/edges uniformly
        # use explicit grid below instead
    bary_pts = [(0.0, 0.0), (1.0, 0.0), (0.0, 1.0), (0.5, 0.0), (0.0, 0.5), (0.5, 0.5), (0.25, 0.25), (0.5, 0.25), (0.25, 0.5), (0.125, 0.125), (0.75, 0.125), (0.125, 0.75), (0.375, 0.375)]

    for mesh in gltf.get("meshes", []):
        for prim in mesh.get("primitives", []):
            m_idx = prim.get("material", -1)
            m_name = mat_names[m_idx] if 0 <= m_idx < len(mat_names) else ""
            pos = ruf3._read_accessor(gltf, bdata, prim["attributes"]["POSITION"])
            idx = ruf3._read_accessor(gltf, bdata, prim["indices"]).reshape(-1, 3)
            tris = pos[idx]
            total_tris += len(idx)
            if m_name in ALPHA_MATS:
                foliage_tris += len(idx)
            elif m_name.lower().endswith("core"):
                core_tris += len(idx)
            cen = tris.mean(axis=1)
            cwx = anc_x + cen[:, 0]
            cwz = anc_z + cen[:, 2]
            cwy = anc_y + cen[:, 1]

            # Centroid audit matching UF3 hard gate
            for ti in range(len(cen)):
                wx, wz = float(cwx[ti]), float(cwz[ti])
                if live_asph.hits_point(wx, wz):
                    wy = float(cwy[ti])
                    y_road = ts.surface_y(wx, wz, mode="road")
                    clear = wy - y_road
                    if clear >= 5.20:
                        overpass_min_clear = min(overpass_min_clear, clear)
                    elif clear >= 0.05:
                        raised_island_tris += 1
                        if len(hit_samples) < 8:
                            hit_samples.append((round(wx, 2), round(wz, 2), round(clear, 2)))
                    else:
                        road_hits += 1
                        if len(hit_samples) < 8:
                            hit_samples.append((round(wx, 2), round(wz, 2), round(clear, 2)))

            # Strict barycentric overlay audit (> +2.5 cm above live GM_ASPHALT below 5.20 m)
            for ti in range(len(tris)):
                tv = tris[ti]
                x0, x2 = float(tv[0, 0]), float(tv[0, 2])
                x1, z1_ = float(tv[1, 0]), float(tv[1, 2])
                x2_, z2_ = float(tv[2, 0]), float(tv[2, 2])
                minx = anc_x + min(x0, x1, x2_) - 0.01
                maxx = anc_x + max(x0, x1, x2_) + 0.01
                minz = anc_z + min(x2, z1_, z2_) - 0.01
                maxz = anc_z + max(x2, z1_, z2_) + 0.01
                # conservative quick bbox sample test at corner and centroid;
                # do detailed sampling only if any triangle bbox might touch live asphalt
                center_wx = anc_x + (x0 + x1 + x2_) / 3.0
                center_wz = anc_z + (x2 + z1_ + z2_) / 3.0
                if not live_asph.hits_point(center_wx, center_wz):
                    # also test vertices/edges (card foliage/overlays can cross edges)
                    vert_pts = [
                        (anc_x + x0, anc_z + x2), (anc_x + x1, anc_z + z1_), (anc_x + x2_, anc_z + z2_),
                        (anc_x + 0.5 * (x0 + x1), anc_z + 0.5 * (x2 + z1_)),
                        (anc_x + 0.5 * (x1 + x2_), anc_z + 0.5 * (z1_ + z2_)),
                        (anc_x + 0.5 * (x0 + x2_), anc_z + 0.5 * (x2 + z2_)),
                    ]
                    if not any(live_asph.hits_point(px, pz) for px, pz in vert_pts):
                        continue
                tri_y0 = anc_y + float(tv[0, 1])
                tri_y1 = anc_y + float(tv[1, 1])
                tri_y2 = anc_y + float(tv[2, 1])
                tri_max_clear = -999.0
                tri_min_clear = 999.0
                flagged_here = False
                for ba, bb in bary_pts:
                    bc = 1.0 - ba - bb
                    sx_l = ba * x0 + bb * x1 + bc * x2_
                    sz_l = ba * x2 + bb * z1_ + bc * z2_
                    wx, wz = anc_x + sx_l, anc_z + sz_l
                    if not live_asph.hits_point(wx, wz):
                        continue
                    wy = ba * tri_y0 + bb * tri_y1 + bc * tri_y2
                    y_road = ts.surface_y(wx, wz, mode="road")
                    cl = wy - y_road
                    if cl < 5.20 and cl > 0.025 and not flagged_here:
                        flagged_here = True
                        tri_over_25_count += 1
                        if len(overlap_gt_25) < 12:
                            overlap_gt_25.append((m_name, round(wx, 2), round(wz, 2), round(cl, 3)))
                    if cl < 5.20:
                        if cl > tri_max_clear:
                            tri_max_clear = cl
                        if cl < tri_min_clear:
                            tri_min_clear = cl
                if tri_max_clear > -500.0:
                    if tri_max_clear > max_overlay_below_52:
                        max_overlay_below_52 = tri_max_clear

    if road_hits:
        errs.append(f"road_hits={road_hits} {hit_samples}")
    if tri_over_25_count:
        errs.append(f"overlay_gt_2.5cm_tris={tri_over_25_count} {overlap_gt_25}")
    if core_tris:
        errs.append(f"core_tris={core_tris}")

    return {
        "id": sid,
        "glb": glb_path,
        "ok": len(errs) == 0,
        "errors": errs,
        "size_mib": rep.get("size_mib"),
        "tris": total_tris,
        "foliage_tris": foliage_tris,
        "core_tris": core_tris,
        "images": rep.get("image_count"),
        "materials": len(mat_names),
        "alpha_mask_mats": mask_mats,
        "road_hits": road_hits,
        "raised_island_tris": raised_island_tris,
        "overlay_gt_2.5cm_tris": tri_over_25_count,
        "overlay_samples": overlap_gt_25[:8],
        "max_overlay_clear_below_5.2m": None if max_overlay_below_52 < -500 else round(max_overlay_below_52, 3),
        "overpass_min_clearance_m": None if overpass_min_clear > 100 else round(overpass_min_clear, 2),
    }


def audit_collisions(live_asph, ts):
    path = os.path.join(rc.COLLISION_DIR, "z1_collisions.json")
    data = json.load(open(path, "r", encoding="utf-8"))
    boxes = data.get("boxes", [])
    req = {"id", "kind", "cx", "cz", "length", "width", "yawDeg", "baseY", "height", "aabb"}
    schema_bad = []
    rb = []
    for b in boxes:
        if not req.issubset(b.keys()):
            schema_bad.append(b.get("id"))
            continue
        if not all(isinstance(b[k], (int, float)) for k in ("cx", "cz", "length", "width", "yawDeg", "baseY", "height")):
            schema_bad.append(b.get("id"))
        if not (isinstance(b["aabb"], list) and len(b["aabb"]) == 4):
            schema_bad.append(b.get("id"))
        cx, cz = float(b["cx"]), float(b["cz"])
        L, W = float(b["length"]), float(b["width"])
        yaw = math.radians(float(b["yawDeg"]))
        ca, sa = math.cos(yaw), math.sin(yaw)
        hit = False
        center = False
        for fu in (0.0, -0.3, 0.3):
            for fv in (0.0, -0.3, 0.3):
                u, v = fu * L, fv * W
                wx = cx + u * ca + v * sa
                wz = cz - u * sa + v * ca
                if live_asph.hits_point(wx, wz):
                    if fu == 0.0 and fv == 0.0:
                        center = True
                    else:
                        hit = True
        if center or hit:
            # single off-center hit is tolerated like QA Gate4; center hit or >=2 hits flags
            nh = 0
            for fu in (0.0, -0.3, 0.3):
                for fv in (0.0, -0.3, 0.3):
                    u, v = fu * L, fv * W
                    wx = cx + u * ca + v * sa
                    wz = cz - u * sa + v * ca
                    if live_asph.hits_point(wx, wz):
                        nh += 1
            if center or nh >= 2:
                rb.append((b["id"], center, nh))
    return {
        "count": len(boxes),
        "schema_bad": schema_bad,
        "roadblocks": rb,
        "ok": len(schema_bad) == 0 and len(rb) == 0,
    }


def main():
    lm_path = rc.LANDMARKS_JSON
    lm = json.load(open(lm_path, "r", encoding="utf-8"))
    live_by_id = {b["id"]: b for b in lm.get("buildings", []) if b.get("id") in Z1_LIVE_IDS}
    missing = [sid for sid in Z1_LIVE_IDS if sid not in live_by_id]
    if missing:
        raise SystemExit(f"Missing live Z1 sector entries: {missing}")

    live_asph = ruf3.LiveFSBAsphaltIndex(rc.ZONES["Z1"]["tiles"])
    ts = fsu.FSBSurfaceSampler(rc.ZONES["Z1"]["tiles"], -200.0, -500.0, roi=(-470.0, 165.0, -830.0, -100.0))

    reports = []
    for sid in Z1_LIVE_IDS:
        r = audit_glb(sid, live_by_id[sid], live_asph, ts)
        reports.append(r)
        print(
            f"  [{'PASS' if r['ok'] else 'FAIL'}] {sid:32s} {r['size_mib']:.3f} MiB tris={r['tris']:5d} "
            f"foliage={r['foliage_tris']:4d} core={r['core_tris']} imgs={r['images']:2d} mats={r['materials']:2d} "
            f"road_hits={r['road_hits']} raised={r['raised_island_tris']} overlay>2.5cm={r['overlay_gt_2.5cm_tris']} "
            f"max_cl={r['max_overlay_clear_below_5.2m']} overpass={r['overpass_min_clearance_m']}"
        )
        if r["errors"]:
            print("     ERRORS:", r["errors"][:4])

    coll = audit_collisions(live_asph, ts)
    print(f"  Collisions: count={coll['count']} schema_bad={coll['schema_bad']} roadblocks={coll['roadblocks']}")

    # Mask boundary and cross-entry overlap audit (only `masks`, matching master audit semantics)
    own_masks = []
    for sid in Z1_LIVE_IDS:
        ent = live_by_id[sid]
        for m in ent.get("masks", []):
            if not isinstance(m, dict):
                continue
            if float(m["maxX"]) > 138.0 + 1e-6:
                print(f"  MASK BOUNDARY FAIL {sid} {m}")
            own_masks.append((sid, float(m["minX"]), float(m["maxX"]), float(m["minZ"]), float(m["maxZ"])))
    other_masks = []
    for b in lm.get("buildings", []):
        bid = b.get("id", "")
        if bid in Z1_LIVE_IDS:
            continue
        for m in b.get("masks", []):
            if isinstance(m, dict):
                other_masks.append((bid, float(m["minX"]), float(m["maxX"]), float(m["minZ"]), float(m["maxZ"])))
    overlaps = []
    for sid, ax0, ax1, az0, az1 in own_masks:
        for bid, bx0, bx1, bz0, bz1 in other_masks:
            if min(ax1, bx1) - max(ax0, bx0) > 1e-3 and min(az1, bz1) - max(az0, bz0) > 1e-3:
                overlaps.append((sid, bid, [max(ax0, bx0), min(ax1, bx1), max(az0, bz0), min(az1, bz1)]))
    print(f"  Masks audited: own={len(own_masks)} cross_entry_overlaps={len(overlaps)} {overlaps[:3]}")

    # Zero-Cyrillic scan across our owned scripts/json
    cyr_files = []
    for root, dirs, files in os.walk(REDZONE_DIR):
        dirs[:] = [dd for dd in dirs if dd != "__pycache__"]
        for fn in files:
            if not fn.endswith((".py", ".json")):
                continue
            fp = os.path.join(root, fn)
            rel = os.path.relpath(fp, REDZONE_DIR)
            if rel.startswith("z1_west_ring" + os.sep) or rel == os.path.join("collision_boxes", "z1_collisions.json"):
                txt = open(fp, "r", encoding="utf-8", errors="replace").read()
                if CYR_RE.search(txt):
                    cyr_files.append(rel)
    print(f"  Cyrillic in owned files: {len(cyr_files)} {cyr_files[:5]}")

    all_ok = all(r["ok"] for r in reports) and coll["ok"] and not overlaps and not cyr_files
    if all_ok:
        entries = []
        for sid in Z1_LIVE_IDS:
            old = live_by_id[sid]
            ent = dict(old)
            ent.setdefault("glb", f"landmarks/{sid}.glb")
            entries.append(ent)
        total_after = rc.update_landmarks_locked(entries, ids_to_remove=[])
        print(f"  Registered {len(entries)} bz_z1_* entries via lock-safe updater; total landmarks={total_after}")
    else:
        print("  NOT registering because audit FAILED.")

    out = {
        "zone": "Z1",
        "all_ok": all_ok,
        "sectors": reports,
        "collisions": coll,
        "mask_overlaps": len(overlaps),
        "cyrillic_files": cyr_files,
    }
    rep_path = os.path.join(BASE_DIR, "z1_audit_report_v2.json")
    with open(rep_path, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2, ensure_ascii=True)
    print(f"Saved audit report: {rep_path}")
    if not all_ok:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
