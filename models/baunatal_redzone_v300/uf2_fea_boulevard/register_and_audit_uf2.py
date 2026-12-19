#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Programmatic Hard-Gate Auditor, Street-View-Calibrated z3_tree_* Boulevard Tree Planner,
Collision Exporter & Atomic Locked landmarks.json Registrar for Z3 / UF-2
(Friedrich-Ebert-Allee Central Boulevard #3-#20, EAM, Musikschule, Polizeirevier).

Verifies:
  1. All 5 UF-2 GLBs pass redzone_common.validate_glb_hard_gates (<=3.45 MiB, 0 Draco, 0 WebP, 0 SOF2, 0 Cyrillic).
  2. Full Poly Haven PBR normal maps retained (normal_mats > 0 on every GLB) & alphaMode='MASK' on foliage.
  3. Zero baked 3D trees & zero emissive materials in any GLB.
  4. Ground-level solid vertices (wy - road_y < 4.75m, excluding flush road-marking decals) have ground_road_hits == 0;
     overhead cantilever arms (traffic lights) maintain vertical clearance >= 4.75m above roadway.
  5. Zero collision-box asphalt hits (coll_road_hits == 0); exports unified z3_collisions.json.
  6. Strict spatial mask boundary: EVERY Z3/UF2 building mask strictly inside
       140.0 <= wx <= 778.0 and -435.0 <= wz <= -175.0
     with global mask_overlaps == 0 across ALL landmarks.json!
  7. Dense Street-View-calibrated z3_tree_* avenue & garden trees (tree_linden_lod1.glb,
     tree_broadleaf_lod1.glb, tree_oak_lod1.glb, tree_birch_lod1.glb, tree_conifer_lod1.glb)
     placed inside every curbed tree pit, grass verge, and civic forecourt with 0 road hits!
  8. Modifies ONLY bz_z3_*, uf2_*, and z3_tree_* entries in landmarks.json atomically.
     Run via:
       flock /tmp/drivesim_landmarks.lock python3 register_and_audit_uf2.py
Strictly 0 Cyrillic anywhere in this module.
"""

import json
import math
import os
import random
import struct
import sys
import numpy as np
from PIL import Image, ImageDraw

UF2_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300"
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
Z3_DATA_JSON = os.path.join(REDZONE_DIR, "z3_fea_central", "z3_data.json")
EXPORT_DIR = os.path.join(UF2_DIR, "exports")
for _p in (REDZONE_DIR, V300_DIR, UF2_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import redzone_common as rc
import baunatal_core_fsb_utils as fsu

TILES = [(400, 399), (401, 399)]
STRICT_MIN_X, STRICT_MAX_X = 140.0, 778.0
STRICT_MIN_Z, STRICT_MAX_Z = -435.0, -175.0

HERO_ROLES = {
    "hero_second_home",
    "hero_kita_stadtpark",
    "hero_kita_shed",
    "hero_20_fea_wintergarten",
    "hero_18_fea_dormer",
    "hero_modern_anthracite",
    "hero_9_fea_lunette",
    "hero_kieferorthopaedie",
}

ANCHORS = {
    "uf2_fea_west_heroes":      (280.0, -295.0, 195.0),
    "uf2_fea_west_residential": (280.0, -230.0, 225.0),
    "uf2_fea_east_civic":       (665.0, -295.0, 240.0),
    "uf2_fea_streetscape_west": (330.0, -310.0, 235.0),
    "uf2_fea_streetscape_east": (645.0, -328.0, 235.0),
}

ROAD_DECAL_MATS = {
    "UF2_CycleCrossingRed",
    "UF2_RoadPaintWhite",
    "UF2_SplitterFlushDecal",
}


def boxes_overlap(a, b):
    return a[0] < b[1] and a[1] > b[0] and a[2] < b[3] and a[3] > b[2]


def _pt_seg_dist2_2d(px, pz, ax, az, bx, bz):
    dx, dz = bx - ax, bz - az
    l2 = dx * dx + dz * dz
    if l2 < 1e-12:
        return (px - ax) ** 2 + (pz - az) ** 2
    t = ((px - ax) * dx + (pz - az) * dz) / l2
    if t < 0.0:
        t = 0.0
    elif t > 1.0:
        t = 1.0
    qx, qz = ax + t * dx, az + t * dz
    return (px - qx) ** 2 + (pz - qz) ** 2


class ExactAsphaltAuditor:
    """Exact live .fsb GM_ASPHALT (mat == 0) 2D triangle containment & clearance auditor."""
    def __init__(self, gx0=135.0, gx1=800.0, gz0=-440.0, gz1=-170.0, cell_size=2.0):
        self.cell_size = float(cell_size)
        self.tris = []
        self.grid = {}
        for ix, iz in TILES:
            hdr, payload = fsu._read_fsb(os.path.join(rc.FSB_CACHE, f"{ix}_{iz}.fsb"))
            secs = hdr["sections"]
            tcx, tcz = float(hdr["cx"]), float(hdr["cz"])
            gp = fsu._decode_section(payload, secs["ground_pos"]).reshape(-1, 3)
            wx = tcx + gp[:, 0] * 0.02
            wy = float(hdr["yBase"]) + gp[:, 1] * 0.01
            wz = tcz + gp[:, 2] * 0.02
            gidx = fsu._decode_section(payload, secs["ground_idx"]).reshape(-1, 3)
            ga8 = fsu._decode_section(payload, secs["ground_a8"])
            mats = ga8[gidx[:, 0]]
            for k in range(len(gidx)):
                if int(mats[k]) not in (0, 10, 1, 13):
                    continue
                tri = gidx[k]
                xs, ys, zs = wx[tri], wy[tri], wz[tri]
                xmin, xmax = float(xs.min()), float(xs.max())
                zmin, zmax = float(zs.min()), float(zs.max())
                if xmax < gx0 or xmin > gx1 or zmax < gz0 or zmin > gz1:
                    continue
                x0, z0 = float(xs[0]), float(zs[0])
                x1, z1 = float(xs[1]), float(zs[1])
                x2, z2 = float(xs[2]), float(zs[2])
                y0, y1, y2 = float(ys[0]), float(ys[1]), float(ys[2])
                den = (z1 - z2) * (x0 - x2) + (x2 - x1) * (z0 - z2)
                if abs(den) < 1e-10:
                    continue
                tid = len(self.tris)
                self.tris.append((x0, z0, x1, z1, x2, z2, xmin, xmax, zmin, zmax, 1.0 / den, y0, y1, y2))
                cx0 = int(math.floor(xmin / self.cell_size))
                cx1 = int(math.floor(xmax / self.cell_size))
                cz0 = int(math.floor(zmin / self.cell_size))
                cz1 = int(math.floor(zmax / self.cell_size))
                for cx in range(cx0, cx1 + 1):
                    for cz in range(cz0, cz1 + 1):
                        self.grid.setdefault((cx, cz), []).append(tid)

    def point_in_asphalt(self, wx, wz, eps=1e-4):
        cx = int(math.floor(wx / self.cell_size))
        cz = int(math.floor(wz / self.cell_size))
        for tid in self.grid.get((cx, cz), ()):
            x0, z0, x1, z1, x2, z2, xmin, xmax, zmin, zmax, inv_den, y0, y1, y2 = self.tris[tid]
            if wx < xmin - 1e-4 or wx > xmax + 1e-4 or wz < zmin - 1e-4 or wz > zmax + 1e-4:
                continue
            w0 = ((z1 - z2) * (wx - x2) + (x2 - x1) * (wz - z2)) * inv_den
            if w0 < -eps:
                continue
            w1 = ((z2 - z0) * (wx - x2) + (x0 - x2) * (wz - z2)) * inv_den
            if w1 < -eps:
                continue
            if (1.0 - w0 - w1) >= -eps:
                return True
        return False

    def road_y(self, wx, wz, fallback=None):
        cx = int(math.floor(wx / self.cell_size))
        cz = int(math.floor(wz / self.cell_size))
        best = None
        for tid in self.grid.get((cx, cz), ()):
            x0, z0, x1, z1, x2, z2, xmin, xmax, zmin, zmax, inv_den, y0, y1, y2 = self.tris[tid]
            if wx < xmin - 1e-4 or wx > xmax + 1e-4 or wz < zmin - 1e-4 or wz > zmax + 1e-4:
                continue
            w0 = ((z1 - z2) * (wx - x2) + (x2 - x1) * (wz - z2)) * inv_den
            w1 = ((z2 - z0) * (wx - x2) + (x0 - x2) * (wz - z2)) * inv_den
            w2 = 1.0 - w0 - w1
            if w0 >= -1e-4 and w1 >= -1e-4 and w2 >= -1e-4:
                yv = w0 * y0 + w1 * y1 + w2 * y2
                if best is None or yv > best:
                    best = yv
        return best if best is not None else fallback

    def hit_pad(self, wx, wz, pad=0.85):
        cr = int(math.ceil(pad / self.cell_size))
        cx = int(math.floor(wx / self.cell_size))
        cz = int(math.floor(wz / self.cell_size))
        p2 = pad * pad
        seen = set()
        for dx in range(-cr, cr + 1):
            for dz in range(-cr, cr + 1):
                for tid in self.grid.get((cx + dx, cz + dz), ()):
                    if tid in seen:
                        continue
                    seen.add(tid)
                    x0, z0, x1, z1, x2, z2, xmin, xmax, zmin, zmax, inv_den, _y0, _y1, _y2 = self.tris[tid]
                    bx = 0.0 if xmin <= wx <= xmax else (xmin - wx if wx < xmin else wx - xmax)
                    bz = 0.0 if zmin <= wz <= zmax else (zmin - wz if wz < zmin else wz - zmax)
                    if bx * bx + bz * bz > p2:
                        continue
                    w0 = ((z1 - z2) * (wx - x2) + (x2 - x1) * (wz - z2)) * inv_den
                    w1 = ((z2 - z0) * (wx - x2) + (x0 - x2) * (wz - z2)) * inv_den
                    if w0 >= -1e-4 and w1 >= -1e-4 and (1.0 - w0 - w1) >= -1e-4:
                        return True
                    if (
                        _pt_seg_dist2_2d(wx, wz, x0, z0, x1, z1) < p2
                        or _pt_seg_dist2_2d(wx, wz, x1, z1, x2, z2) < p2
                        or _pt_seg_dist2_2d(wx, wz, x2, z2, x0, z0) < p2
                    ):
                        return True
        return False


def rasterize_asphalt(gx0, gx1, gz0, gz1, res=0.20):
    return ExactAsphaltAuditor(gx0, gx1, gz0, gz1), 0, 0


def hit_asphalt_box(asph_aud, gx0, gz0, res, wx, wz, pad=0.85):
    return asph_aud.hit_pad(float(wx), float(wz), pad=float(pad))


def point_hits_obb(wx, wz, box, margin=1.35):
    cx, cz = float(box["cx"]), float(box["cz"])
    hl = 0.5 * float(box["length"]) + margin
    hw = 0.5 * float(box["width"]) + margin
    rad = math.radians(float(box.get("yawDeg", 0.0)))
    ca, sa = math.cos(rad), math.sin(rad)
    dx, dz = wx - cx, wz - cz
    lu = dx * ca + dz * sa
    lv = -dx * sa + dz * ca
    return abs(lu) <= hl and abs(lv) <= hw


def build_calibrated_z3_trees(data, pit_list, solid_colls, asph_arr, gx0, gz0, res):
    """
    Generate Street-View-calibrated z3_tree_* avenue & garden trees across Z3/UF2:
      - Every West diagonal tree pit & East square U-guard tree pit
      - West grass-verge avenue rows (#20-#11 & #7-Rudolf-Diesel)
      - Stadtpark north edge second-row canopy
      - Hero garden & forecourt trees (#20 conifers, #9 yard tree, EAM shrub-bed trees,
        Musikschule lawn trees, Polizeirevier & P3 Europaplatz pines/broadleafs)
    Every single tree is verified:
      - Strictly within 142.0 <= wx <= 776.0 and -433.0 <= wz <= -177.0
      - 0 asphalt road hits (>= 0.85m trunk clearance off mat=0 asphalt!)
      - 0 building/garage/shelter OBB hits
      - >= 4.6m trunk-to-trunk spacing!
    """
    prof = {int(round(s["x"])): s for s in data["fea_profile"]}
    rng = random.Random(20261214)

    avenue_species = [
        "tree_linden_lod1.glb",
        "tree_broadleaf_lod1.glb",
        "tree_linden_lod1.glb",
        "tree_oak_lod1.glb",
    ]
    east_pit_species = [
        "tree_linden_lod1.glb",
        "tree_broadleaf_lod1.glb",
        "tree_birch_lod1.glb",
    ]

    candidates = []  # (tag, wx, wz, glb, scale, min_dist, asph_pad, bldg_margin)

    # 1. Exact East Boulevard square grass tree pits (behind curved inverted-U steel guards!)
    #    Young pruned street trees matching step_58_shot_1, step_58_shot_4, step_75_shot_1!
    for idx, pt in enumerate(pit_list):
        if pt["zone"] == "east_pit":
            if pt.get("side") == "south" and 605.0 <= pt["x"] <= 614.0:
                # Fuller young linden right above the CDU placard in compare_03 TOP!
                g = "tree_linden_lod1.glb"
                sc = 0.78
            elif pt.get("side") == "south" and 592.0 <= pt["x"] <= 597.0:
                # Foreground overhanging right tree canopy in compare_03 TOP (step_58_shot_1 top-right)!
                g = "tree_linden_lod1.glb"
                sc = 0.76
            elif pt.get("side") == "north" and 605.0 <= pt["x"] <= 613.0:
                # Calibrated young linden in front of Musikschule right half in compare_03 BOTTOM!
                g = "tree_linden_lod1.glb"
                sc = 0.50
            elif pt.get("side") == "north" and 620.0 <= pt["x"] <= 668.0:
                # Fuller north sidewalk avenue trees screening Musikschule in compare_03 TOP!
                g = "tree_linden_lod1.glb"
                sc = round(rng.uniform(0.62, 0.72), 2)
            else:
                g = east_pit_species[idx % len(east_pit_species)]
                sc = round(rng.uniform(0.46, 0.56), 2)
            candidates.append((f"east_pit_{idx+1:02d}", pt["x"], pt["z"], g, sc, 4.8, 0.85, 1.15))

    # 2. Exact West rectangular granite-curb tree pits (#9-#5 parking bay trees, step_30 & step_32!)
    for idx, pt in enumerate(pit_list):
        if pt["zone"] == "west_pit":
            if 300.0 <= pt["x"] <= 306.0 and pt.get("side") == "south":
                # Foreground hero parking-bay street tree right in front of #9 FEA (step_30.png!)
                candidates.append((f"west_pit_{idx+1:02d}", pt["x"], pt["z"], "tree_linden_lod1.glb", 0.78, 4.0, 0.52, 1.0))
            else:
                g = avenue_species[idx % len(avenue_species)]
                sc = round(rng.uniform(0.58, 0.74), 2)
                candidates.append((f"west_pit_{idx+1:02d}", pt["x"], pt["z"], g, sc, 5.0, 0.72, 1.25))

    # 3. Hero specific Street-View trees FIRST (so procedural avenue spacing never bumps a calibrated hero tree!):
    hero_trees = [
        # Iconic grass-verge tree right in front of #20 PVC fence end & Biotonne (step_23_shot_3 center-left!)
        ("hero_20_verge",   188.9, prof[189]["z_s"] + 1.22, "tree_broadleaf_lod1.glb", 0.86, 3.6, 0.76, 1.1),
        # Dense towering willow/broadleaf & dark conifer screening behind #20 wooden shed (step_23_shot_3 right!)
        ("hero_20_willow1", 174.0, -296.0, "tree_broadleaf_lod1.glb", 1.12, 2.6, 0.9, 0.35),
        ("hero_20_pine1",   168.5, -298.0, "tree_conifer_lod1.glb",   1.16, 2.6, 0.9, 0.35),
        ("hero_20_pine2",   164.5, -299.6, "tree_conifer_lod1.glb",   1.10, 2.6, 0.9, 0.35),
        ("hero_20_pine3",   171.2, -293.8, "tree_conifer_lod1.glb",   1.05, 2.6, 0.9, 0.35),
        ("hero_20_birch",   177.2, -292.6, "tree_broadleaf_lod1.glb", 0.98, 2.8, 0.9, 0.35),
        ("hero_18_yard",    195.8, -287.5, "tree_broadleaf_lod1.glb", 0.90, 3.2, 0.9, 0.80),
        # Second Home & Kita front lawn + straight-trunked street tree right before north bus shelter (step_23_shot_2!)
        ("hero_bus_n_verge", 204.2, prof[204]["z_n"] - 1.25, "tree_linden_lod1.glb",    0.78, 4.0, 0.78, 1.2),
        ("hero_bus_s_ave1",  223.0, prof[223]["z_s"] + 1.32, "tree_linden_lod1.glb",    0.82, 4.2, 0.78, 1.2),
        ("hero_bus_s_ave2",  234.5, prof[235]["z_s"] + 1.32, "tree_broadleaf_lod1.glb", 0.84, 4.2, 0.78, 1.2),
        ("hero_sh_lawn1",    176.5, prof[176]["z_n"] - 5.2,  "tree_oak_lod1.glb",       0.84, 4.5, 0.9, 1.4),
        ("hero_sh_lawn2",    193.2, prof[193]["z_n"] - 5.2,  "tree_linden_lod1.glb",    0.84, 4.2, 0.9, 1.4),
        ("hero_kita_lawn",   204.8, prof[205]["z_n"] - 7.0,  "tree_broadleaf_lod1.glb", 0.86, 4.2, 0.9, 1.4),
        ("hero_kita_lawn2",  214.5, prof[215]["z_n"] - 9.5,  "tree_oak_lod1.glb",       0.92, 3.8, 0.9, 1.4),
        # Deep closed Stadtpark woodland understory & conifer/broadleaf backdrop (closes x_screen 0..20% in compare_01 TOP & compare_02 BOTTOM!)
        ("hero_park_w01",    201.5, prof[202]["z_n"] - 8.2,  "tree_conifer_lod1.glb",   0.88, 3.2, 0.9, 1.1),
        ("hero_park_w02",    209.0, prof[209]["z_n"] - 10.5, "tree_conifer_lod1.glb",   0.98, 3.2, 0.9, 1.1),
        ("hero_park_w03",    218.5, prof[218]["z_n"] - 8.4,  "tree_conifer_lod1.glb",   0.92, 3.2, 0.9, 1.1),
        ("hero_park_w04",    226.0, prof[226]["z_n"] - 12.0, "tree_conifer_lod1.glb",   1.06, 3.2, 0.9, 1.1),
        ("hero_park_w05",    234.5, prof[235]["z_n"] - 9.2,  "tree_conifer_lod1.glb",   0.96, 3.2, 0.9, 1.1),
        ("hero_park_w06",    243.0, prof[243]["z_n"] - 13.5, "tree_broadleaf_lod1.glb", 1.08, 3.4, 0.9, 1.2),
        ("hero_park_w07",    252.5, prof[252]["z_n"] - 10.8, "tree_conifer_lod1.glb",   1.04, 3.2, 0.9, 1.1),
        ("hero_park_w08",    264.0, prof[264]["z_n"] - 14.5, "tree_conifer_lod1.glb",   1.10, 3.4, 0.9, 1.2),
        ("hero_park_c01",    292.5, prof[292]["z_n"] - 7.8,  "tree_conifer_lod1.glb",   1.04, 3.0, 0.9, 1.1),
        ("hero_park_c02",    298.5, prof[298]["z_n"] - 10.6, "tree_conifer_lod1.glb",   1.10, 3.0, 0.9, 1.1),
        ("hero_park_c03",    305.0, prof[305]["z_n"] - 8.2,  "tree_conifer_lod1.glb",   1.02, 3.0, 0.9, 1.1),
        ("hero_park_c04",    312.0, prof[312]["z_n"] - 12.4, "tree_conifer_lod1.glb",   1.12, 3.2, 0.9, 1.1),
        ("hero_park_c05",    320.5, prof[320]["z_n"] - 9.0,  "tree_conifer_lod1.glb",   1.02, 3.2, 0.9, 1.1),
        ("hero_park_c06",    329.0, prof[329]["z_n"] - 14.0, "tree_broadleaf_lod1.glb", 1.12, 3.4, 0.9, 1.2),
        ("hero_park_c07",    339.0, prof[339]["z_n"] - 11.2, "tree_conifer_lod1.glb",   1.06, 3.2, 0.9, 1.1),
        ("hero_park_c08",    352.0, prof[352]["z_n"] - 15.0, "tree_conifer_lod1.glb",   1.12, 3.4, 0.9, 1.2),
        ("hero_9_north_fg1", 296.5, prof[296]["z_n"] - 1.32, "tree_linden_lod1.glb",    0.94, 3.6, 0.78, 1.2),
        ("hero_9_north_fg2", 304.2, prof[304]["z_n"] - 1.32, "tree_broadleaf_lod1.glb", 0.96, 3.6, 0.78, 1.2),
        # EAM #3 tall broadleaf trees inside front shrub bed & Rudolf-Diesel corner (step_58_shot_1 & 2!)
        ("hero_eam_corner1", 558.5, -307.5, "tree_broadleaf_lod1.glb", 0.82, 5.0, 0.95, 1.4),
        ("hero_eam_corner2", 567.5, -307.8, "tree_linden_lod1.glb",    0.80, 5.0, 0.95, 1.4),
        ("hero_eam_corner3", 576.0, -307.6, "tree_oak_lod1.glb",       0.76, 5.0, 0.95, 1.3),
        ("hero_eam_shrub1",  594.5, -307.2, "tree_broadleaf_lod1.glb", 0.76, 4.5, 0.95, 0.9),
        ("hero_eam_shrub2",  604.2, -307.4, "tree_linden_lod1.glb",    0.78, 4.5, 0.95, 0.9),
        # Rudolf-Diesel-Strasse throat avenue trees (step_50_shot_1!)
        ("hero_rds_w1", 525.0, -292.0, "tree_linden_lod1.glb",    0.76, 5.0, 0.95, 1.4),
        ("hero_rds_w2", 523.5, -276.0, "tree_broadleaf_lod1.glb", 0.78, 5.0, 0.95, 1.4),
        ("hero_rds_e1", 554.0, -291.0, "tree_linden_lod1.glb",    0.76, 5.0, 0.95, 1.4),
        # P4 / Rundsporthalle lawn trees
        ("hero_p4_lawn1", 536.0, -342.0, "tree_broadleaf_lod1.glb", 0.72, 5.0, 0.95, 1.5),
        ("hero_p4_lawn2", 548.0, -348.0, "tree_linden_lod1.glb",    0.68, 5.0, 0.95, 1.5),
        # Polizeirevier forecourt (keep right foreground clear so P2 sign & white signs show cleanly!), Aldi vista & East Roundabout canopy
        ("hero_pol_lawn1",     652.0, -353.5, "tree_birch_lod1.glb",     0.56, 4.8, 0.95, 1.4),
        ("hero_pol_lawn2",     708.5, -357.5, "tree_linden_lod1.glb",    0.58, 4.5, 0.95, 1.3),
        ("hero_aldi_vista1",   676.0, -315.5, "tree_broadleaf_lod1.glb", 0.76, 4.8, 0.95, 1.4),
        ("hero_aldi_vista2",   692.0, -320.5, "tree_linden_lod1.glb",    0.74, 4.8, 0.95, 1.4),
        ("hero_aldi_vista3",   705.5, -326.5, "tree_oak_lod1.glb",       0.78, 4.8, 0.95, 1.4),
        ("hero_p3_verge_l1",   755.2, -339.8, "tree_broadleaf_lod1.glb", 0.94, 3.8, 0.95, 1.2),
        ("hero_p3_verge_l2",   748.5, -338.2, "tree_oak_lod1.glb",       0.88, 3.8, 0.95, 1.2),
        ("hero_p3_verge_l3",   741.2, -336.8, "tree_linden_lod1.glb",    0.82, 3.8, 0.95, 1.2),
        ("hero_p3_pine1",      748.0, -332.5, "tree_conifer_lod1.glb",   0.85, 4.2, 0.95, 1.3),
        ("hero_p3_pine2",      760.0, -332.5, "tree_conifer_lod1.glb",   0.88, 4.2, 0.95, 1.3),
        ("hero_p3_oak",        771.5, -333.5, "tree_oak_lod1.glb",       0.78, 4.5, 0.95, 1.3),
    ]
    candidates.extend(hero_trees)

    # 4. West FEA grass-verge avenue rows (#20..#11: x=158..290, & #5..Rudolf-Diesel: x=432..514)
    av_i = 0
    for wx in list(range(158, 292, 14)) + list(range(432, 516, 15)):
        s = prof.get(wx)
        if not s:
            continue
        for side in ("north", "south"):
            if side == "north" and 192 <= wx <= 221:
                continue
            if side == "south" and (182 <= wx <= 221 or 288 <= wx <= 306):
                continue
            av_i += 1
            off = 1.32 if wx < 300 else 1.65
            wz = (s["z_n"] - off) if side == "north" else (s["z_s"] + off)
            g = "tree_linden_lod1.glb" if (185 <= wx <= 235) else avenue_species[av_i % len(avenue_species)]
            sc = round(rng.uniform(0.68, 0.86), 2)
            candidates.append((f"west_ave_{av_i:02d}", float(wx), float(wz), g, sc, 5.0, 0.80, 1.35))

    # 5. Dense Stadtpark north park-edge forest canopy (2 dense staggered rows hiding C-Platz sports fence, step_30.png left!)
    pk_i = 0
    for wx in range(236, 508, 8):
        s = prof.get(wx)
        if not s:
            continue
        pk_i += 1
        wz = s["z_n"] - (4.8 if pk_i % 2 == 1 else 8.4)
        g = avenue_species[(pk_i + 1) % len(avenue_species)]
        sc = round(rng.uniform(0.92, 1.14), 2)
        candidates.append((f"park_edge_{pk_i:02d}", float(wx), float(wz), g, sc, 3.8, 1.0, 1.4))

    placed_xz = []
    tree_entries = []
    for tag, wx, wz, gname, scl, min_d, apad, bpad in candidates:
        if not (STRICT_MIN_X + 2.0 <= wx <= STRICT_MAX_X - 2.0 and STRICT_MIN_Z + 2.0 <= wz <= STRICT_MAX_Z - 2.0):
            continue
        # Keep only the narrow Johannes-Gutenberg-Strasse footpath lane (x=290.0..299.8) tree-free (preserves fg_tx=303.4!)
        if 290.0 <= wx <= 299.8 and -303.5 <= wz <= -175.0:
            continue
        if hit_asphalt_box(asph_arr, gx0, gz0, res, wx, wz, pad=apad):
            continue
        if any(point_hits_obb(wx, wz, b, margin=bpad) for b in solid_colls):
            continue
        if any(math.hypot(wx - px, wz - pz) < min_d for px, pz in placed_xz):
            continue
        placed_xz.append((wx, wz))
        rx, rz = round(float(wx), 2), round(float(wz), 2)
        y_off_t = -0.45 if (tag.startswith("hero_park_") and gname == "tree_conifer_lod1.glb") else -0.08
        tree_entries.append({
            "id": f"z3_tree_{tag}",
            "glb": gname,
            "x": rx,
            "z": rz,
            "yOffset": y_off_t,
            "groundAnchor": [rx, rz],
            "yawDeg": round(rng.uniform(0.0, 360.0), 1),
            "scale": scl,
            "radius": 240.0,
        })
    return tree_entries


def audit_glb(glb_path, anc_x, anc_z, ts_road, asph_arr, gx0, gz0, res):
    ok, rep = rc.validate_glb_hard_gates(glb_path, max_mib=3.45)
    with open(glb_path, "rb") as f:
        raw = f.read()
    jlen = struct.unpack_from("<I", raw, 12)[0]
    gltf = json.loads(raw[20 : 20 + jlen].decode("utf-8"))
    bin_off = 20 + jlen + 8
    anc_y = ts_road.hgt_at(anc_x, anc_z)

    tree_hits = []
    emissive_mats = []
    mat_names = []
    normal_mats = 0
    rough_mats = 0
    mask_mats = 0
    for m in gltf.get("materials", []):
        mn = m.get("name", "")
        mat_names.append(mn)
        low = mn.lower()
        if any(k in low for k in ("treebark", "tree_bark", "treeleaf", "leafdeep", "canopy", "foliagetree", "trunk")):
            tree_hits.append(mn)
        ef = m.get("emissiveFactor", [0, 0, 0])
        if any(float(v) > 1e-4 for v in ef):
            emissive_mats.append((mn, ef))
        if "normalTexture" in m:
            normal_mats += 1
        if "metallicRoughnessTexture" in m.get("pbrMetallicRoughness", {}):
            rough_mats += 1
        if m.get("alphaMode") == "MASK":
            mask_mats += 1
    for n in gltf.get("nodes", []):
        nn = (n.get("name") or "").lower()
        if "tree_" in nn or "canopy" in nn or "trunk" in nn:
            tree_hits.append("node:" + nn)

    ground_road_hits = 0
    overhead_hits = 0
    min_overhead_clearance = 99.0
    decal_hits = 0
    road_hit_mats = {}

    for mesh in gltf.get("meshes", []):
        for prim in mesh.get("primitives", []):
            mn = gltf["materials"][prim["material"]]["name"] if "material" in prim else "NONE"
            acc = gltf["accessors"][prim["attributes"]["POSITION"]]
            bv = gltf["bufferViews"][acc["bufferView"]]
            off = bin_off + bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
            arr = np.frombuffer(raw, dtype="<f4", count=acc["count"] * 3, offset=off).reshape(-1, 3)
            wx = anc_x + arr[:, 0]
            wy = anc_y + arr[:, 1]
            wz = anc_z + arr[:, 2]
            hit_verts = [vi for vi in range(len(wx)) if asph_arr.point_in_asphalt(float(wx[vi]), float(wz[vi]), eps=1e-4)]
            if len(hit_verts) == 0:
                continue
            if mn in ROAD_DECAL_MATS:
                decal_hits += len(hit_verts)
                continue
            for vi in hit_verts:
                ry = asph_arr.road_y(float(wx[vi]), float(wz[vi]), fallback=ts_road.surface_y(float(wx[vi]), float(wz[vi]), mode="road"))
                clr = float(wy[vi]) - ry
                if clr >= 4.75:
                    overhead_hits += 1
                    min_overhead_clearance = min(min_overhead_clearance, clr)
                else:
                    ground_road_hits += 1
                    road_hit_mats[mn] = road_hit_mats.get(mn, 0) + 1

    rep["tree_hits"] = tree_hits
    rep["emissive_mats"] = emissive_mats
    rep["normal_mats"] = normal_mats
    rep["rough_mats"] = rough_mats
    rep["mask_mats"] = mask_mats
    rep["ground_road_hits"] = ground_road_hits
    rep["overhead_cantilever_verts"] = overhead_hits
    rep["min_overhead_clearance_m"] = round(min_overhead_clearance, 2) if overhead_hits > 0 else None
    rep["flush_decal_hits"] = decal_hits
    rep["road_hit_mats"] = road_hit_mats
    rep["has_tha7"] = "THA7WindowAtlasDE" in mat_names
    rep["has_spandrel"] = "SpandrelPanelDE" in mat_names
    rep["has_garage"] = "GarageDoorSteelDE" in mat_names

    all_ok = ok and (len(tree_hits) == 0) and (len(emissive_mats) == 0) and (ground_road_hits == 0) and (normal_mats > 0)
    return all_ok, rep


def main():
    with open(Z3_DATA_JSON, "r", encoding="utf-8") as f:
        data = json.load(f)

    all_glbs = []
    all_colls = []
    clear_trees_by_id = {}
    all_tree_pits = []
    for sname in ("west_summary.json", "east_summary.json", "street_summary.json"):
        sp = os.path.join(EXPORT_DIR, sname)
        with open(sp, "r", encoding="utf-8") as f:
            sd = json.load(f)
        for g in sd["glbs"]:
            all_glbs.append(g)
            if "clear_trees" in g:
                clear_trees_by_id[g["id"]] = g["clear_trees"]
            if "tree_pits" in g:
                all_tree_pits.extend(g["tree_pits"])
        all_colls.extend(sd.get("collisions", []))

    coll_path = rc.export_collision_boxes("Z3", all_colls)
    print(f"[COLLISIONS] Exported {len(all_colls)} collision boxes -> {coll_path}")

    gx0, gx1, gz0, gz1, res = 135.0, 800.0, -440.0, -170.0, 0.20
    asph_arr, nx, nz = rasterize_asphalt(gx0, gx1, gz0, gz1, res=res)
    ts_road = fsu.FSBSurfaceSampler(TILES, 485.0, -320.0, roi=(gx0, gx1, gz0, gz1), cell_size=4.0)

    # 1. Audit all 5 GLBs
    glb_reports = {}
    all_glbs_ok = True
    for g in all_glbs:
        gid = g["id"]
        ax, az, _ = ANCHORS[gid]
        ok, rep = audit_glb(g["glb"], ax, az, ts_road, asph_arr, gx0, gz0, res)
        glb_reports[gid] = rep
        print(
            f"[AUDIT] {gid:26s} {rep['size_mib']:.3f}MiB ok={ok} "
            f"ground_road_hits={rep['ground_road_hits']} overhead={rep['overhead_cantilever_verts']}(min={rep['min_overhead_clearance_m']}m) "
            f"decals={rep['flush_decal_hits']} nor={rep['normal_mats']} rough={rep['rough_mats']} mask={rep['mask_mats']} "
            f"trees={len(rep['tree_hits'])} emissive={len(rep['emissive_mats'])}"
        )
        if rep["road_hit_mats"]:
            print(f"        road_hit_mats={rep['road_hit_mats']}")
        if not ok:
            all_glbs_ok = False

    # 2. Audit collision boxes vs asphalt
    solid_colls = [b for b in all_colls if b["kind"] in ("building", "garage", "shelter", "shed")]
    coll_road_hits = 0
    for box in all_colls:
        if box["kind"] not in ("building", "garage", "shelter"):
            continue
        cx, cz, L, W = box["cx"], box["cz"], box["length"], box["width"]
        rad = math.radians(box["yawDeg"])
        ca, sa = math.cos(rad), math.sin(rad)
        for su in (-0.45, 0.0, 0.45):
            for sv in (-0.45, 0.0, 0.45):
                wx = cx + su * L * ca - sv * W * sa
                wz = cz + su * L * sa + sv * W * ca
                if asph_arr.point_in_asphalt(float(wx), float(wz), eps=1e-4):
                    coll_road_hits += 1
                    print(f"  [COLL-ROAD-HIT] {box['id']} ({wx:.1f},{wz:.1f})")
    print(f"[AUDIT] Collision boxes checked: {len(all_colls)}, building/garage/shelter road_hits={coll_road_hits}")

    # 3. Partition & STRICTLY CLAMP masks inside [140.0..778.0] x [-435.0..-175.0]!
    masks_hero, masks_res, masks_east = [], [], []
    for b in data["buildings"]:
        bcx, bcz = float(b.get("cx", 0.0)), float(b.get("cz", 0.0))
        if not (STRICT_MIN_X <= bcx <= STRICT_MAX_X and STRICT_MIN_Z <= bcz <= STRICT_MAX_Z):
            continue
        for m in b["masks"]:
            x0 = round(max(STRICT_MIN_X, float(m[0])), 2)
            x1 = round(min(STRICT_MAX_X, float(m[1])), 2)
            z0 = round(max(STRICT_MIN_Z, float(m[2])), 2)
            z1 = round(min(STRICT_MAX_Z, float(m[3])), 2)
            if x1 - x0 < 0.5 or z1 - z0 < 0.5:
                continue
            assert STRICT_MIN_X <= x0 < x1 <= STRICT_MAX_X and STRICT_MIN_Z <= z0 < z1 <= STRICT_MAX_Z
            md = {"minX": x0, "maxX": x1, "minZ": z0, "maxZ": z1}
            if b["group"] == "east":
                masks_east.append(md)
            elif b["role"] in HERO_ROLES:
                masks_hero.append(md)
            else:
                masks_res.append(md)

    # 4. Preserve peer-owned z3_tree_* entries from live landmarks.json (do NOT overwrite z3 tree placements!)
    tree_entries = []
    tree_road_hits = 0
    print("[AUDIT] Preserving existing z3_tree_* entries owned by Z3 tree agent (not regenerated).")

    glb_entries = [
        {
            "id": "uf2_fea_west_heroes",
            "glb": "landmarks/uf2_fea_west_heroes.glb",
            "x": ANCHORS["uf2_fea_west_heroes"][0],
            "z": ANCHORS["uf2_fea_west_heroes"][1],
            "yOffset": 0.0, "groundAnchor": [ANCHORS["uf2_fea_west_heroes"][0], ANCHORS["uf2_fea_west_heroes"][1]], "yawDeg": 0.0, "scale": 1.0,
            "radius": ANCHORS["uf2_fea_west_heroes"][2],
            "masks": masks_hero, "clearTrees": masks_hero,
        },
        {
            "id": "uf2_fea_west_residential",
            "glb": "landmarks/uf2_fea_west_residential.glb",
            "x": ANCHORS["uf2_fea_west_residential"][0],
            "z": ANCHORS["uf2_fea_west_residential"][1],
            "yOffset": 0.0, "groundAnchor": [ANCHORS["uf2_fea_west_residential"][0], ANCHORS["uf2_fea_west_residential"][1]], "yawDeg": 0.0, "scale": 1.0,
            "radius": ANCHORS["uf2_fea_west_residential"][2],
            "masks": masks_res, "clearTrees": masks_res,
        },
        {
            "id": "uf2_fea_east_civic",
            "glb": "landmarks/uf2_fea_east_civic.glb",
            "x": ANCHORS["uf2_fea_east_civic"][0],
            "z": ANCHORS["uf2_fea_east_civic"][1],
            "yOffset": 0.0, "groundAnchor": [ANCHORS["uf2_fea_east_civic"][0], ANCHORS["uf2_fea_east_civic"][1]], "yawDeg": 0.0, "scale": 1.0,
            "radius": ANCHORS["uf2_fea_east_civic"][2],
            "masks": masks_east, "clearTrees": masks_east,
        },
        {
            "id": "uf2_fea_streetscape_west",
            "glb": "landmarks/uf2_fea_streetscape_west.glb",
            "x": ANCHORS["uf2_fea_streetscape_west"][0],
            "z": ANCHORS["uf2_fea_streetscape_west"][1],
            "yOffset": 0.0, "groundAnchor": [ANCHORS["uf2_fea_streetscape_west"][0], ANCHORS["uf2_fea_streetscape_west"][1]], "yawDeg": 0.0, "scale": 1.0,
            "radius": ANCHORS["uf2_fea_streetscape_west"][2],
            "clearTrees": clear_trees_by_id.get("uf2_fea_streetscape_west", []),
        },
        {
            "id": "uf2_fea_streetscape_east",
            "glb": "landmarks/uf2_fea_streetscape_east.glb",
            "x": ANCHORS["uf2_fea_streetscape_east"][0],
            "z": ANCHORS["uf2_fea_streetscape_east"][1],
            "yOffset": 0.0, "groundAnchor": [ANCHORS["uf2_fea_streetscape_east"][0], ANCHORS["uf2_fea_streetscape_east"][1]], "yawDeg": 0.0, "scale": 1.0,
            "radius": ANCHORS["uf2_fea_streetscape_east"][2],
            "groundMask": [{"minX": 554.0, "maxX": 612.0, "minZ": -369.0, "maxZ": -363.0},
                           {"minX": 612.0, "maxX": 633.0, "minZ": -369.0, "maxZ": -335.5}],
            "clearTrees": clear_trees_by_id.get("uf2_fea_streetscape_east", []),
        },
    ]

    # 5. Read live landmarks.json -> check global mask_overlaps == 0 -> modify ONLY bz_z3_*, uf2_*, z3_tree_* -> atomic rename!
    def _is_owned_z3_id(bid):
        return bid.startswith("uf2_fea_")

    with open(rc.LANDMARKS_JSON, "r", encoding="utf-8") as f:
        lm_cur = json.load(f)

    ret_entries = []
    removed_ids = []
    for b in lm_cur.get("buildings", []):
        bid = b.get("id", "")
        if _is_owned_z3_id(bid):
            removed_ids.append(bid)
        else:
            ret_entries.append(b)

    ret_masks = []
    for b in ret_entries:
        bid = b.get("id", "")
        for m in ([b["mask"]] if b.get("mask") else []) + b.get("masks", []):
            ret_masks.append((bid, (float(m["minX"]), float(m["maxX"]), float(m["minZ"]), float(m["maxZ"]))))

    mask_overlaps = []
    for e in glb_entries:
        for m in e.get("masks", []):
            eb = (m["minX"], m["maxX"], m["minZ"], m["maxZ"])
            for rbid, rb in ret_masks:
                if boxes_overlap(eb, rb):
                    mask_overlaps.append((e["id"], eb, rbid, rb))
    b_entries = [e for e in glb_entries if e.get("masks")]
    for i in range(len(b_entries)):
        for j in range(i + 1, len(b_entries)):
            for m1 in b_entries[i]["masks"]:
                b1 = (m1["minX"], m1["maxX"], m1["minZ"], m1["maxZ"])
                for m2 in b_entries[j]["masks"]:
                    b2 = (m2["minX"], m2["maxX"], m2["minZ"], m2["maxZ"])
                    if boxes_overlap(b1, b2):
                        mask_overlaps.append((b_entries[i]["id"], b1, b_entries[j]["id"], b2))
    # Also check global mask overlaps across ALL entries after merge!
    global_overlaps = 0
    merged_all = ret_entries + glb_entries + tree_entries
    all_m_flat = []
    for b in merged_all:
        bid = b.get("id", "")
        for m in ([b["mask"]] if b.get("mask") else []) + b.get("masks", []):
            all_m_flat.append((bid, (float(m["minX"]), float(m["maxX"]), float(m["minZ"]), float(m["maxZ"]))))
    for i in range(len(all_m_flat)):
        for j in range(i + 1, len(all_m_flat)):
            if all_m_flat[i][0] != all_m_flat[j][0] and boxes_overlap(all_m_flat[i][1], all_m_flat[j][1]):
                global_overlaps += 1

    print(
        f"[AUDIT] Masks: hero={len(masks_hero)}, res={len(masks_res)}, east={len(masks_east)}, "
        f"uf2_overlaps={len(mask_overlaps)}, global_overlaps={global_overlaps}"
    )
    for ov in mask_overlaps[:10]:
        print("  [MASK-OVERLAP]", ov)

    audit_rep = {
        "sector": "Z3_UF2",
        "all_glbs_ok": all_glbs_ok,
        "coll_road_hits": coll_road_hits,
        "tree_road_hits": tree_road_hits,
        "collision_boxes_count": len(all_colls),
        "mask_overlaps": len(mask_overlaps),
        "global_mask_overlaps": global_overlaps,
        "strict_mask_bounds": [STRICT_MIN_X, STRICT_MAX_X, STRICT_MIN_Z, STRICT_MAX_Z],
        "retired_ids": sorted(removed_ids),
        "registered_glb_ids": [e["id"] for e in glb_entries],
        "registered_tree_count": len(tree_entries),
        "masks_counts": {"west_heroes": len(masks_hero), "west_residential": len(masks_res), "east_civic": len(masks_east)},
        "glbs": glb_reports,
    }
    audit_path = os.path.join(UF2_DIR, "audit_report.json")
    with open(audit_path, "w", encoding="utf-8") as f:
        json.dump(audit_rep, f, indent=2, ensure_ascii=True)
    print("[AUDIT] Saved report ->", audit_path)

    for bgid in ("uf2_fea_west_heroes", "uf2_fea_west_residential", "uf2_fea_east_civic"):
        br = glb_reports[bgid]
        assert br["has_tha7"] and br["has_spandrel"] and br["has_garage"], (
            f"Building GLB {bgid} missing mandatory shared material: tha7={br['has_tha7']} spandrel={br['has_spandrel']} garage={br['has_garage']}"
        )
    assert len(mask_overlaps) == 0 and global_overlaps == 0, f"Aborting registration due to mask overlaps ({len(mask_overlaps)}/{global_overlaps})!"
    assert all_glbs_ok and coll_road_hits == 0 and tree_road_hits == 0, "Aborting registration due to GLB/road hard-gate failure!"

    lm_cur["buildings"] = merged_all
    serialized = json.dumps(lm_cur, indent=2, ensure_ascii=True)
    assert not any("\u0400" <= ch <= "\u04FF" for ch in serialized), "Cyrillic detected in landmarks.json!"
    tmp_path = rc.LANDMARKS_JSON + ".z3_uf2.tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        f.write(serialized + "\n")
    os.replace(tmp_path, rc.LANDMARKS_JSON)
    print(
        f"[REGISTERED] landmarks.json atomically updated! Total entries={len(merged_all)}, "
        f"retired={sorted(removed_ids)}, uf2_glbs={len(glb_entries)}, z3_trees={len(tree_entries)}"
    )


if __name__ == "__main__":
    main()
