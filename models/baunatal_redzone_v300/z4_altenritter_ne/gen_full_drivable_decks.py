#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Generate exact visual-road drivableDeck triangles for Z4/UF1 from live FSB ground mesh
(materials GM_ASPHALT=0, GM_PAVING=2, GM_SETT=3, GM_ASPHALT_OLD=10, GM_CYCLE=13, GM_BAY=14)
within the Z4/UF1 domain wx in [745, 1200], wz in [-470, -150].

Physics (LandmarkRenderer::sampleDrivableDeckRaw) then matches the rendered FSB road surface
1:1 everywhere in Z4/UF1 (zero wheel sink and zero physics/visual offset).
Also writes an empty groundMask list (native FSB ground is NOT masked).
Strictly ASCII / English.
"""
import json
import os
import sys

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
if V300_DIR not in sys.path:
    sys.path.insert(0, V300_DIR)
import baunatal_core_fsb_utils as fsu

TILES = [(401, 398), (402, 398), (401, 399), (402, 399), (402, 400)]
ROI = (745.0, 1200.0, -470.0, -150.0)
DRIVABLE_MATS = {0: "asphalt", 2: "paving", 3: "paving", 10: "asphalt", 13: "asphalt", 14: "paving"}


def main():
    ts = fsu.FSBSurfaceSampler(TILES, 1050.0, -490.0, roi=ROI, cell_size=5.0)
    decks = []
    for tri, mat in zip(ts.tris, ts.tri_mats):
        if int(mat) not in DRIVABLE_MATS:
            continue
        xmn = float(tri[:, 0].min()); xmx = float(tri[:, 0].max())
        zmn = float(tri[:, 2].min()); zmx = float(tri[:, 2].max())
        if xmx < ROI[0] or xmn > ROI[1] or zmx < ROI[2] or zmn > ROI[3]:
            continue
        # reject degenerate / vertical triangles
        ax, ay, az = [round(float(v), 3) for v in tri[0]]
        bx, by, bz = [round(float(v), 3) for v in tri[1]]
        cx, cy, cz = [round(float(v), 3) for v in tri[2]]
        v1 = (bx - ax, by - ay, bz - az)
        v0 = (cx - ax, cy - ay, cz - az)
        nx = v1[1] * v0[2] - v1[2] * v0[1]
        ny = v1[2] * v0[0] - v1[0] * v0[2]
        nz = v1[0] * v0[1] - v1[1] * v0[0]
        nlen = (nx * nx + ny * ny + nz * nz) ** 0.5
        if nlen < 1e-6 or abs(ny) < 0.55 * nlen:
            continue
        decks.append({
            "surface": DRIVABLE_MATS[int(mat)],
            "v": [[ax, ay, az], [bx, by, bz], [cx, cy, cz]],
        })
    out_path = os.path.join(BASE_DIR, "z4_fea_seam_drivable_decks.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(decks, f, separators=(",", ":"), ensure_ascii=True)
    gm_path = os.path.join(BASE_DIR, "z4_fea_seam_gm_boxes.json")
    with open(gm_path, "w", encoding="utf-8") as f:
        json.dump([], f)
    print(f"[DECKS] wrote {len(decks)} exact FSB drivable triangles -> {out_path} ({os.path.getsize(out_path)} bytes)")
    print(f"[DECKS] cleared groundMask boxes -> {gm_path}")


if __name__ == "__main__":
    main()
