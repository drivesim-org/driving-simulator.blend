#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Forensic FSB & Landmarks Data Extractor for Baunatal Red-Zone Z2 (bz_central_aquapark_schools).
Covers full disjoint Z2 territory: 195.0 <= wx <= 775.0, wz <= -440.0 (plus Rundsporthalle footprint notch).
Produces:
  - z2_asph_grid.npy & z2_asph_meta.json (0.25 m resolution live FSB GM_ASPHALT road & path masks)
  - z2_data.json (exact road curb polylines for Altenritter Strasse x=196..774, AquaPark service road,
    Am Stadtpark, and Rundsporthalle / P4 / School Parking access roads, plus verified non-overlapping masks).
Strictly English/German (ZERO Cyrillic).
"""

import fcntl
import json
import math
import os
import sys
import numpy as np
from PIL import Image, ImageDraw

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300"
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
for _p in (REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import redzone_common as rc
import baunatal_core_fsb_utils as fsu

TILES = [(400, 398), (400, 399), (401, 398), (401, 399), (402, 398), (402, 399)]
GX0, GX1 = 185.0, 785.0
GZ0, GZ1 = -830.0, -312.0
RES = 0.25


def boxes_overlap(a, b, pad=0.0):
    return (
        a[0] - pad < b[1]
        and a[1] + pad > b[0]
        and a[2] - pad < b[3]
        and a[3] + pad > b[2]
    )


def rasterize_fsb_ground():
    nx = int(math.ceil((GX1 - GX0) / RES))
    nz = int(math.ceil((GZ1 - GZ0) / RES))
    im_a = Image.new("L", (nx, nz), 0)
    dr_a = ImageDraw.Draw(im_a)
    im_p = Image.new("L", (nx, nz), 0)
    dr_p = ImageDraw.Draw(im_p)

    for ix, iz in TILES:
        p = os.path.join(rc.FSB_CACHE, f"{ix}_{iz}.fsb")
        if not os.path.exists(p):
            continue
        hdr, payload = fsu._read_fsb(p)
        secs = hdr["sections"]
        tcx, tcz = float(hdr["cx"]), float(hdr["cz"])
        gp = fsu._decode_section(payload, secs["ground_pos"]).reshape(-1, 3)
        wx = tcx + gp[:, 0] * 0.02
        wz = tcz + gp[:, 2] * 0.02
        gidx = fsu._decode_section(payload, secs["ground_idx"]).reshape(-1, 3)
        ga8 = fsu._decode_section(payload, secs["ground_a8"])
        mats = ga8[gidx[:, 0]]
        for k in range(len(gidx)):
            m = int(mats[k])
            if m not in (0, 1, 2, 7, 10, 12, 13, 14):
                continue
            tri = gidx[k]
            xs, zs = wx[tri], wz[tri]
            if xs.max() < GX0 - 2.0 or xs.min() > GX1 + 2.0 or zs.max() < GZ0 - 2.0 or zs.min() > GZ1 + 2.0:
                continue
            pts = [((float(xs[i]) - GX0) / RES, (float(zs[i]) - GZ0) / RES) for i in range(3)]
            if m in (0, 13):
                dr_a.polygon(pts, fill=255)
            else:
                dr_p.polygon(pts, fill=255)

    asph = np.array(im_a) > 0
    path = np.array(im_p) > 0
    return asph, path, nx, nz


def find_z_runs(asph, wx, z_min, z_max):
    ix = int(round((wx - GX0) / RES))
    if not (0 <= ix < asph.shape[1]):
        return []
    iz0 = max(0, int(round((z_min - GZ0) / RES)))
    iz1 = min(asph.shape[0] - 1, int(round((z_max - GZ0) / RES)))
    col = asph[iz0 : iz1 + 1, ix]
    runs = []
    in_run = False
    s = 0
    for i, val in enumerate(col):
        if val and not in_run:
            in_run = True
            s = i
        elif not val and in_run:
            in_run = False
            if i - s >= 3:
                runs.append((round(GZ0 + (iz0 + s) * RES, 2), round(GZ0 + (iz0 + i - 1) * RES, 2)))
    if in_run and len(col) - s >= 3:
        runs.append((round(GZ0 + (iz0 + s) * RES, 2), round(GZ0 + (iz0 + len(col) - 1) * RES, 2)))
    return runs


def find_x_runs(asph, wz, x_min, x_max):
    iz = int(round((wz - GZ0) / RES))
    if not (0 <= iz < asph.shape[0]):
        return []
    ix0 = max(0, int(round((x_min - GX0) / RES)))
    ix1 = min(asph.shape[1] - 1, int(round((x_max - GX0) / RES)))
    row = asph[iz, ix0 : ix1 + 1]
    runs = []
    in_run = False
    s = 0
    for i, val in enumerate(row):
        if val and not in_run:
            in_run = True
            s = i
        elif not val and in_run:
            in_run = False
            if i - s >= 3:
                runs.append((round(GX0 + (ix0 + s) * RES, 2), round(GX0 + (ix0 + i - 1) * RES, 2)))
    if in_run and len(row) - s >= 3:
        runs.append((round(GX0 + (ix0 + s) * RES, 2), round(GX0 + (ix0 + len(row) - 1) * RES, 2)))
    return runs


def extract_altenritter_edges(asph):
    """Extract north & south asphalt edges of Altenritter Strasse every 4 m from x=196 to x=774."""
    main_road = []
    service_road = []
    for x in range(196, 776, 4):
        runs = find_z_runs(asph, float(x), -762.0, -660.0)
        if not runs:
            continue
        valid_main = []
        for r0, r1 in runs:
            if x < 390:
                exp_z = -742.0 - 10.0 * math.sin((x - 160.0) / 230.0 * math.pi * 0.5)
            elif x < 540:
                exp_z = -751.0 + (x - 390.0) * 0.14
            else:
                exp_z = -730.0 + (x - 540.0) * 0.24
            mid = 0.5 * (r0 + r1)
            if abs(mid - exp_z) < 18.0 and (r1 - r0) >= 4.0:
                valid_main.append((abs(mid - exp_z), r0, r1))
        if valid_main:
            valid_main.sort()
            _, m0, m1 = valid_main[0]
            main_road.append({"x": float(x), "z_north": m0, "z_south": m1})
            if 196 <= x <= 496:
                for r0, r1 in runs:
                    if r0 > m1 + 2.0 and r1 < -692.0 and (r1 - r0) >= 2.5:
                        service_road.append({"x": float(x), "z_north": r0, "z_south": r1})
                        break
    return main_road, service_road


def extract_rsh_access_road(asph):
    """Extract N-S access road west of Rundsporthalle (x ~ 515..525, z = -436..-320)."""
    rsh_road = []
    for z in range(-436, -320, 4):
        runs = find_x_runs(asph, float(z), 505.0, 532.0)
        best = None
        for x0, x1 in runs:
            if 2.2 <= (x1 - x0) <= 14.0:
                best = (x0, x1)
                break
        if best:
            rsh_road.append({"z": float(z), "x_west": best[0], "x_east": best[1]})
    return rsh_road


def check_rect_clear_of_asphalt(asph, x0, x1, z0, z1, pad=0.0):
    ix0 = max(0, int(math.floor((x0 - pad - GX0) / RES)))
    ix1 = min(asph.shape[1] - 1, int(math.ceil((x1 + pad - GX0) / RES)))
    iz0 = max(0, int(math.floor((z0 - pad - GZ0) / RES)))
    iz1 = min(asph.shape[0] - 1, int(math.ceil((z1 + pad - GZ0) / RES)))
    if ix1 < ix0 or iz1 < iz0:
        return True
    return not bool(asph[iz0 : iz1 + 1, ix0 : ix1 + 1].any())


def main():
    asph, path, nx, nz = rasterize_fsb_ground()
    np.save(os.path.join(BASE_DIR, "z2_asph_grid.npy"), asph)
    np.save(os.path.join(BASE_DIR, "z2_path_grid.npy"), path)
    with open(os.path.join(BASE_DIR, "z2_asph_meta.json"), "w", encoding="utf-8") as f:
        json.dump({"gx0": GX0, "gx1": GX1, "gz0": GZ0, "gz1": GZ1, "res": RES, "nx": nx, "nz": nz}, f, indent=2)

    main_road, service_road = extract_altenritter_edges(asph)
    rsh_road = extract_rsh_access_road(asph)
    print(f"Extracted Altenritter main={len(main_road)} pts, service={len(service_road)} pts, rsh_road={len(rsh_road)} pts")

    for wx in (200.0, 350.0, 532.0, 614.0, 662.0, 710.0, 742.0, 770.0):
        print(f"  Altenritter x={wx:5.1f} -> Z runs: {find_z_runs(asph, wx, -765.0, -640.0)}")
    for wz in (-432.0, -412.0, -395.0, -375.0):
        print(f"  RSH/P4      z={wz:5.1f} -> X runs: {find_x_runs(asph, wz, 430.0, 710.0)}")

    glb_masks = {
        "bz_z2_aquapark_ksv_riegel": [
            {"minX": 247.5, "maxX": 254.5, "minZ": -708.5, "maxZ": -701.5},  # West utility kiosk
            {"minX": 280.0, "maxX": 336.0, "minZ": -717.5, "maxZ": -700.0},  # AquaPark West 1F mural wing
            {"minX": 336.2, "maxX": 424.0, "minZ": -718.5, "maxZ": -632.0},  # AquaPark Main + Entrance + Slides
            {"minX": 267.0, "maxX": 329.0, "minZ": -676.0, "maxZ": -609.0},  # AquaPark Radial Dome + crescent
            {"minX": 463.0, "maxX": 567.5, "minZ": -694.0, "maxZ": -630.5},  # Max-Riegel-Halle + KSV Sportwelt
        ],
        "bz_z2_rundsporthalle_ths_schools": [
            {"minX": 544.8, "maxX": 605.5, "minZ": -429.2, "maxZ": -369.62}, # Rundsporthalle Baunatal (clears UF2 -369.36!)
            {"minX": 570.0, "maxX": 698.0, "minZ": -551.5, "maxZ": -440.5},  # Grundschule + full THS complex (to x=698.0!)
            {"minX": 482.5, "maxX": 501.0, "minZ": -497.5, "maxZ": -440.2},  # Johanniter-Kita (strictly z <= -440.2!)
            {"minX": 370.5, "maxX": 387.5, "minZ": -476.5, "maxZ": -458.0},  # Anlage Virer Platz park pavilion
        ],
        "bz_z2_altenritter_stadtpark_res": [
            {"minX": 589.0, "maxX": 611.75, "minZ": -695.5, "maxZ": -659.0},  # Altenritter Str. #31-#35 houses
            {"minX": 611.9, "maxX": 615.5, "minZ": -681.5, "maxZ": -659.0},  # Altenritter Str. #33 east garage
            {"minX": 632.0, "maxX": 662.0, "minZ": -694.0, "maxZ": -670.0},  # Altenritter Str. #29b west half
            {"minX": 662.2, "maxX": 692.5, "minZ": -687.5, "maxZ": -663.5},  # Altenritter Str. #29b east half
            {"minX": 725.0, "maxX": 755.5, "minZ": -668.5, "maxZ": -641.5},  # Altenritter Str. #29 AWO wood-clad block
            {"minX": 726.6, "maxX": 742.0, "minZ": -640.5, "maxZ": -630.5},  # Am Stadtpark east cube villa behind #29
            {"minX": 594.0, "maxX": 624.5, "minZ": -651.5, "maxZ": -631.5},  # Am Stadtpark #26
            {"minX": 608.5, "maxX": 628.5, "minZ": -629.0, "maxZ": -609.0},  # Am Stadtpark #24
            {"minX": 647.0, "maxX": 670.5, "minZ": -626.8, "maxZ": -602.5},  # Am Stadtpark #22
            {"minX": 676.0, "maxX": 695.4, "minZ": -643.5, "maxZ": -623.5},  # Am Stadtpark #18 west
            {"minX": 695.5, "maxX": 703.0, "minZ": -638.8, "maxZ": -623.5},  # Am Stadtpark #18 east
            {"minX": 502.5, "maxX": 616.0, "minZ": -819.8, "maxZ": -765.5},  # AWO-Kinderkrippe & AWO-Altenzentrum
            {"minX": 508.5, "maxX": 520.5, "minZ": -748.5, "maxZ": -742.5},  # North Altenritter bus-stop shed cleanup
            {"minX": 201.0, "maxX": 248.5, "minZ": -819.8, "maxZ": -785.5},  # Altenbaunaer Str. #43-#47 north houses (x>=201!)
        ],
        "bz_z2_streetscape_overpass": [],
        "bz_z2_streetscape_schools": [],
    }

    with open(rc.LANDMARKS_LOCK, "w") as lf:
        fcntl.flock(lf, fcntl.LOCK_SH)
        try:
            with open(rc.LANDMARKS_JSON, "r", encoding="utf-8") as f:
                lm = json.load(f)
        finally:
            fcntl.flock(lf, fcntl.LOCK_UN)

    retained_masks = []
    for b in lm.get("buildings", []):
        bid = b.get("id", "")
        if bid.startswith("bz_z2_") or bid.startswith("z2_tree_"):
            continue
        for idx, m in enumerate(([b["mask"]] if b.get("mask") else []) + b.get("masks", [])):
            retained_masks.append((bid, idx, float(m["minX"]), float(m["maxX"]), float(m["minZ"]), float(m["maxZ"])))

    overlaps = []
    all_z2_masks = []
    for gid, ms in glb_masks.items():
        for mi, m in enumerate(ms):
            mb = (m["minX"], m["maxX"], m["minZ"], m["maxZ"])
            assert 195.0 <= mb[0] and mb[1] <= 775.0, f"X out of [195,775]: {gid}[{mi}] {mb}"
            is_rsh = (gid == "bz_z2_rundsporthalle_ths_schools" and mi == 0)
            if not is_rsh:
                assert mb[3] <= -440.0, f"Z out of <= -440.0: {gid}[{mi}] {mb}"
            if not check_rect_clear_of_asphalt(asph, mb[0], mb[1], mb[2], mb[3], pad=0.0):
                print(f"  [MASK-ASPHALT-WARN] {gid}[{mi}] {mb} touches live FSB asphalt!")
            for rbid, ridx, rx0, rx1, rz0, rz1 in retained_masks:
                if boxes_overlap(mb, (rx0, rx1, rz0, rz1), pad=0.02):
                    overlaps.append((gid, mi, mb, rbid, ridx, (rx0, rx1, rz0, rz1)))
            for ogid, omi, omb in all_z2_masks:
                if boxes_overlap(mb, omb, pad=0.01):
                    overlaps.append((gid, mi, mb, ogid, omi, omb))
            all_z2_masks.append((gid, mi, mb))

    print(f"\n[MASK AUDIT] Total Z2 masks={len(all_z2_masks)}, retained={len(retained_masks)}, overlaps={len(overlaps)}")
    for ov in overlaps:
        print("  [OVERLAP!]", ov)
    assert len(overlaps) == 0, f"Found {len(overlaps)} mask overlaps!"

    out = {
        "zone": "Z2",
        "zone_id": "bz_central_aquapark_schools",
        "bbox": [195.0, 775.0, -820.0, -369.62],
        "glb_masks": glb_masks,
        "altenritter_main": main_road,
        "altenritter_service": service_road,
        "rsh_access_road": rsh_road,
    }
    out_path = os.path.join(BASE_DIR, "z2_data.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2, ensure_ascii=True)
    print(f"Wrote {out_path} cleanly with ZERO mask overlaps!")


if __name__ == "__main__":
    main()
