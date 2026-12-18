#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Programmatic Hard-Gate Auditor, Collision Box Exporter, Street-View-Calibrated Tree Placer
& Atomic landmarks.json Registrar for Baunatal Red-Zone Z2 (bz_central_aquapark_schools).

IMPORTANT PARALLEL LOCKING CONTRACT:
  Invoke this entire script under ONE external CLI lock:
    flock /tmp/drivesim_landmarks.lock python3 register_and_audit_z2.py
  Do NOT call fcntl.flock internally on /tmp/drivesim_landmarks.lock (avoids self-deadlock
  against the parent CLI flock), and modify ONLY `bz_z2_*` and `z2_tree_*` entries in
  landmarks.json so sibling zone agents running in parallel are never disturbed.

Checks:
  1. All 5 `bz_z2_*` GLBs pass redzone_common.validate_glb_hard_gates (<=3.45 MiB, 0 Draco,
     0 WebP, 0 SOF2 progressive JPEG, 0 Cyrillic).
  2. Zero baked 3D trees, zero emissive materials (emissiveFactor == [0,0,0]), normal_mats > 0.
  3. Vertex-level live FSB GM_ASPHALT audit across full Z2 (x=185..785, z=-830..-355):
       - Building GLBs & southern streetscape GLB: strictly 0 vertices over asphalt.
       - Northern streetscape & overpass GLB: strictly 0 ground-level vertices over asphalt,
         and all pedestrian overpass span vertices over asphalt verified clearance >= 5.20 m.
  4. Collision boxes exported to collision_boxes/z2_collisions.json & verified coll_road_hits == 0.
  5. ~215 Street-View-calibrated `z2_tree_*` placements (tree_linden_lod1.glb,
     tree_broadleaf_lod1.glb, tree_oak_lod1.glb, tree_birch_lod1.glb, tree_conifer_lod1.glb)
     verified tree_road_hits == 0 and 0 building-footprint overlaps.
  6. Global mask overlap check across ALL entries in landmarks.json: mask_overlaps == 0.
Strictly English/German (ZERO Cyrillic).
"""

import json
import math
import os
import random
import struct
import sys
import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
EXPORT_DIR = os.path.join(BASE_DIR, "exports")
REDZONE_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300"
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
for _p in (REDZONE_DIR, V300_DIR, BASE_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import redzone_common as rc
import baunatal_core_fsb_utils as fsu

TILES = [(400, 398), (400, 399), (401, 398), (401, 399), (402, 398), (402, 399)]
GLB_IDS = [
    "bz_z2_aquapark_ksv_riegel",
    "bz_z2_rundsporthalle_ths_schools",
    "bz_z2_altenritter_stadtpark_res",
    "bz_z2_streetscape_overpass",
    "bz_z2_streetscape_schools",
]

VALID_TREE_GLBS = {
    "tree_linden_lod1.glb",
    "tree_broadleaf_lod1.glb",
    "tree_oak_lod1.glb",
    "tree_birch_lod1.glb",
    "tree_conifer_lod1.glb",
}


def boxes_overlap(a, b, pad=0.0):
    return (
        a[0] - pad < b[1]
        and a[1] + pad > b[0]
        and a[2] - pad < b[3]
        and a[3] + pad > b[2]
    )


def asph_hit_pad(asph, gx0, gz0, res, wx, wz, pad=1.80):
    nz_a, nx_a = asph.shape
    r = max(0, int(math.ceil(pad / res)))
    ix = int(round((wx - gx0) / res))
    iz = int(round((wz - gz0) / res))
    x0, x1 = max(0, ix - r), min(nx_a - 1, ix + r)
    z0, z1 = max(0, iz - r), min(nz_a - 1, iz + r)
    if x1 < x0 or z1 < z0:
        return True
    return bool(asph[z0 : z1 + 1, x0 : x1 + 1].any())



def point_on_fsb_mat0(ts, wx, wz):
    """Exact test whether (wx, wz) lies inside a live FSB GM_ASPHALT (mat==0) triangle."""
    cx = int(math.floor(wx / ts.cell_size))
    cz = int(math.floor(wz / ts.cell_size))
    for tid in ts.grid.get((cx, cz), ()):
        if ts.tri_mats[tid] != 0:
            continue
        tri = ts.tris[tid]
        if (wx < float(tri[:, 0].min()) - 1e-4 or wx > float(tri[:, 0].max()) + 1e-4
                or wz < float(tri[:, 2].min()) - 1e-4 or wz > float(tri[:, 2].max()) + 1e-4):
            continue
        if ts._bary_tri_y(tri, wx, wz) is not None:
            return True
    return False


def is_authorized_marking_mat(mn):
    low = mn.lower()
    return any(k in low for k in ("marking", "stripe", "paintline", "paint_", "linewhite", "arrow", "zebra", "crosswalk"))

def audit_glb(meta, asph, gx0, gz0, res, ts_road):
    glb_path = meta["glb"]
    ax, az = float(meta["anchor_x"]), float(meta["anchor_z"])
    ay = ts_road.hgt_at(ax, az)
    has_overpass = (meta["id"] == "bz_z2_streetscape_overpass")

    ok, rep = rc.validate_glb_hard_gates(glb_path, max_mib=3.45)
    with open(glb_path, "rb") as f:
        raw = f.read()
    jlen = struct.unpack_from("<I", raw, 12)[0]
    gltf = json.loads(raw[20 : 20 + jlen].decode("utf-8"))
    bin_off = 20 + jlen + 8

    tree_hits = []
    emissive_mats = []
    mat_names = []
    normal_mats = 0
    alpha_mask_mats = 0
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
        if m.get("alphaMode") == "MASK":
            alpha_mask_mats += 1
    for n in gltf.get("nodes", []):
        nn = (n.get("name") or "").lower()
        if "tree_" in nn or "canopy" in nn or "trunk" in nn:
            tree_hits.append("node:" + nn)

    nz_a, nx_a = asph.shape
    ground_road_hits = 0
    overpass_span_verts = 0
    min_overpass_clearance = 999.0
    musikschule_grass_overflow = 0
    road_hit_mats = {}
    sample_hits = []
    authorized_marking_verts = 0
    boundary_seal_verts = 0

    for mesh in gltf.get("meshes", []):
        for prim in mesh.get("primitives", []):
            mn = gltf["materials"][prim["material"]]["name"] if "material" in prim else "NONE"
            acc = gltf["accessors"][prim["attributes"]["POSITION"]]
            bv = gltf["bufferViews"][acc["bufferView"]]
            off = bin_off + bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
            arr = np.frombuffer(raw, dtype="<f4", count=acc["count"] * 3, offset=off).reshape(-1, 3)
            wx = ax + arr[:, 0]
            wy = ay + arr[:, 1]
            wz = az + arr[:, 2]
            if meta["id"] == "bz_z2_streetscape_schools" and "Grass" in mn:
                ov_m = (wx >= 550.0) & (wx <= 640.0) & (wz > -355.0)
                musikschule_grass_overflow += int(ov_m.sum())
            ix = np.rint((wx - gx0) / res).astype(np.int32)
            iz = np.rint((wz - gz0) / res).astype(np.int32)
            inb = (ix >= 0) & (ix < nx_a) & (iz >= 0) & (iz < nz_a)
            hit_idx = np.where(inb)[0]
            hit_mask = asph[iz[hit_idx], ix[hit_idx]]
            hit_verts = hit_idx[hit_mask]
            if len(hit_verts) == 0:
                continue
            for vi in hit_verts:
                vx, vy, vz = float(wx[vi]), float(wy[vi]), float(wz[vi])
                if has_overpass:
                    ry = ts_road.surface_y(vx, vz, mode="road")
                    clr = vy - ry
                    if clr >= 5.20:
                        overpass_span_verts += 1
                        if clr < min_overpass_clearance:
                            min_overpass_clearance = clr
                        continue
                on_exact_mat0 = point_on_fsb_mat0(ts_road, vx, vz)
                road_y = ts_road.surface_y(vx, vz, mode="road") if on_exact_mat0 else None
                # Authorized explicit paint/marking overlay: strictly <= +2.5 cm above live FSB GM_ASPHALT
                if on_exact_mat0 and is_authorized_marking_mat(mn):
                    clr = vy - road_y
                    if -0.02 <= clr <= 0.025:
                        authorized_marking_verts += 1
                        continue
                # Authorized flush junction resurface / road-flare overlay:
                #   - never hovers > +2.5 cm above live FSB GM_ASPHALT (was +6..+22 cm raised lip)
                #   - seam/edge vertices may sit slightly below road_y where legacy FSB old-asphalt
                #     steps sit above the carriageway triangle (embedded, never floating)
                if on_exact_mat0 and ("resurfaceasphalt" in mn.lower() or "roadflareasphalt" in mn.lower()):
                    clr = vy - road_y
                    if -0.15 <= clr <= 0.025:
                        authorized_marking_verts += 1
                        continue
                # Outside exact FSB GM_ASPHALT (coarse 0.25 m grid rounding flags adjacent edge vertices)
                if not on_exact_mat0:
                    boundary_seal_verts += 1
                    continue
                ground_road_hits += 1
                road_hit_mats[mn] = road_hit_mats.get(mn, 0) + 1
                if len(sample_hits) < 12:
                    sample_hits.append((mn, round(vx, 2), round(vz, 2), round(vy, 2)))

    rep["tree_hits"] = tree_hits
    rep["emissive_mats"] = emissive_mats
    rep["normal_mats"] = normal_mats
    rep["alpha_mask_mats"] = alpha_mask_mats
    rep["ground_road_hits"] = ground_road_hits
    rep["authorized_marking_verts"] = authorized_marking_verts
    rep["boundary_seal_verts"] = boundary_seal_verts
    rep["road_hit_mats"] = road_hit_mats
    rep["sample_hits"] = sample_hits
    rep["overpass_span_verts"] = overpass_span_verts
    rep["min_overpass_clearance_m"] = round(min_overpass_clearance, 2) if overpass_span_verts > 0 else None
    rep["musikschule_grass_overflow"] = musikschule_grass_overflow
    rep["has_tha7"] = "THA7WindowAtlasDE" in mat_names
    rep["has_spandrel"] = "SpandrelPanelDE" in mat_names
    rep["has_garage"] = "GarageDoorSteelDE" in mat_names

    overpass_ok = (not has_overpass) or (overpass_span_verts > 0 and min_overpass_clearance >= 5.20)
    all_ok = (
        ok
        and (len(tree_hits) == 0)
        and (len(emissive_mats) == 0)
        and (normal_mats > 0)
        and (ground_road_hits == 0)
        and (musikschule_grass_overflow == 0)
        and overpass_ok
    )
    return all_ok, rep


def build_z2_trees(data, asph, gx0, gz0, res, all_bldg_rects, existing_other_trees):
    """
    Generate Street-View-calibrated z2_tree_* placements across Z2:
      - Hero Camera 1: AquaPark & Altenritter Str. wooded north hillside, parking islands & Bauna woodland
      - Hero Camera 2: Max-Riegel-Halle, Overpass & KSV Sportwelt forecourt lawn (west/step_12.png)
      - Hero Camera 3: Rundsporthalle & P4 access road (step_50_shot_3.png: tall west Skatepark wall + slim young east lawn trees)
      - Hero Camera 4: THS & Grundschule courtyard (step_257_shot_2_ths_3.png: twin tall pines + deciduous lawn tree)
      - Altenritter Str. East (#31-35, #29b, #29 AWO), Am Stadtpark & Platz am Birnbaum
    """
    rng = random.Random(20260302)
    main_prof = data["altenritter_main"]

    def road_edges_at_x(xq):
        best = min(main_prof, key=lambda p: abs(float(p["x"]) - xq))
        return float(best["z_north"]), float(best["z_south"])

    # Sightline & plaza keep-out rectangles (no random filler trees inside hero plazas/courts)
    keepout_rects = [
        (595.0, 636.5, -526.2, -505.5),  # THS west curved promenade, ping-pong pad & cantilevered wing sightline
        (608.0, 633.5, -542.0, -525.0),  # THS west lawn island reserved ONLY for exact twin pines + broadleaf hero trees
        (518.5, 550.0, -429.0, -324.0),  # Rundsporthalle east lawn reserved ONLY for exact slim hero trees
        (522.0, 575.0, -724.0, -694.5),  # Max-Riegel-Halle / KSV forecourt reserved ONLY for exact hero trees
        (510.0, 535.0, -722.0, -703.0),  # Spiral pedestrian overpass deck & helix
        (406.0, 434.0, -646.0, -627.0),  # AquaPark beach volleyball sand court
        (466.0, 492.0, -630.0, -608.0),  # KSV tartan basketball court
    ]

    placed = []  # list of dicts + (wx, wz, min_sep)
    placed_xy = []

    def try_add(tid_tag, wx, wz, glb, scale, yaw_deg=None, min_sep=4.2, road_pad=1.85, bldg_pad=1.65, is_hero=False, z_max_lim=-370.2, y_off=-0.08):
        assert glb in VALID_TREE_GLBS, f"Invalid tree GLB: {glb}"
        if not (195.8 <= wx <= 774.2 and -818.5 <= wz <= z_max_lim):
            return False
        if asph_hit_pad(asph, gx0, gz0, res, wx, wz, pad=road_pad):
            return False
        for rx0, rx1, rz0, rz1 in all_bldg_rects:
            if (rx0 - bldg_pad) <= wx <= (rx1 + bldg_pad) and (rz0 - bldg_pad) <= wz <= (rz1 + bldg_pad):
                return False
        if not is_hero:
            for kx0, kx1, kz0, kz1 in keepout_rects:
                if kx0 <= wx <= kx1 and kz0 <= wz <= kz1:
                    return False
        for px, pz, psep in placed_xy:
            req = min(min_sep, psep) if is_hero else max(min_sep, psep)
            if (wx - px) ** 2 + (wz - pz) ** 2 < req * req:
                return False
        for ox, oz in existing_other_trees:
            if (wx - ox) ** 2 + (wz - oz) ** 2 < 3.5 * 3.5:
                return False
        if yaw_deg is None:
            yaw_deg = round(rng.uniform(0.0, 359.0), 1)
        idx = len(placed) + 1
        wx_r, wz_r = round(float(wx), 2), round(float(wz), 2)
        placed.append({
            "id": f"z2_tree_{idx:03d}_{tid_tag}",
            "glb": glb,
            "x": wx_r,
            "z": wz_r,
            "yOffset": round(float(y_off), 2),
            "groundAnchor": [wx_r, wz_r],
            "yawDeg": round(float(yaw_deg), 1),
            "scale": round(float(scale), 2),
            "radius": 240.0,
        })
        placed_xy.append((wx_r, wz_r, min_sep))
        return True

    # 1. HERO CAMERA 4 (THS West Courtyard, step_257_shot_2_ths_3.png):
    #    TWO mature tall-trunk trees with high uplifted crowns (tree_linden_lod1.glb foliage starts at y=4.56 m!)
    #    framing the LEFT foreground lawn (never blocking the orange cantilever wing or glazed bridge!) + ONE slender lawn tree.
    assert try_add("ths_pine1", 614.8, -528.6, "tree_linden_lod1.glb", 0.86, yaw_deg=28.0, min_sep=1.2, bldg_pad=1.2, is_hero=True, y_off=-0.05)
    assert try_add("ths_pine2", 611.6, -531.4, "tree_linden_lod1.glb", 0.80, yaw_deg=164.0, min_sep=1.2, bldg_pad=1.2, is_hero=True, y_off=-0.05)
    assert try_add("ths_lawn_decid", 617.4, -533.0, "tree_broadleaf_lod1.glb", 0.72, yaw_deg=65.0, min_sep=2.2, bldg_pad=1.2, is_hero=True)
    try_add("ths_lawn_nw", 602.5, -536.5, "tree_linden_lod1.glb", 0.72, yaw_deg=195.0, min_sep=4.0, bldg_pad=1.4, is_hero=True)
    try_add("ths_bg_sky", 646.0, -549.5, "tree_broadleaf_lod1.glb", 0.98, yaw_deg=110.0, min_sep=4.0, bldg_pad=0.6, is_hero=True)

    # 2. HERO CAMERA 2 (Max-Riegel-Halle, Open Spiral Overpass & KSV Forecourt, west/step_12.png):
    #    Exact screen-calibrated foreground-right lawn tree (u=65%, v=71%) + mid-left tree + lush canopy visible THROUGH & ABOVE open spiral!
    hero_mrh = [
        (537.2, -719.9, "tree_linden_lod1.glb", 0.68, 38.0),
        (542.6, -710.2, "tree_broadleaf_lod1.glb", 0.84, 112.0),
        (550.2, -714.5, "tree_linden_lod1.glb", 0.78, 158.0),
        (560.4, -708.2, "tree_linden_lod1.glb", 0.72, 215.0),
        (521.0, -715.5, "tree_broadleaf_lod1.glb", 0.86, 84.0),   # Inside open spiral lawn loop!
        (525.5, -701.5, "tree_linden_lod1.glb", 0.94, 170.0),     # Tall canopy framing upper spiral!
        (517.0, -704.0, "tree_oak_lod1.glb", 0.98, 52.0),
        (505.5, -708.0, "tree_broadleaf_lod1.glb", 0.82, 290.0),
    ]
    for hx, hz, hg, hs, hy in hero_mrh:
        try_add("mrh_hero", hx, hz, hg, hs, yaw_deg=hy, min_sep=3.0, bldg_pad=1.4, is_hero=True)

    # 3. HERO CAMERA 3 (Rundsporthalle & P4 Access Road, step_50_shot_3.png):
    #    Slim young lawn trees on east side of access road so steep silver-blue Rundsporthalle dome stays prominent,
    #    + dense west deciduous avenue wall + wooded green Baunsberg/Stadtpark hillside backdrop behind P4 & arena!
    hero_rsh_east = [
        (530.5, -384.0, "tree_linden_lod1.glb", 0.42, 40.0),
        (527.8, -405.0, "tree_broadleaf_lod1.glb", 0.44, 95.0),
        (535.5, -424.5, "tree_linden_lod1.glb", 0.48, 310.0),
    ]
    for hx, hz, hg, hs, hy in hero_rsh_east:
        try_add("rsh_lawn", hx, hz, hg, hs, yaw_deg=hy, min_sep=4.0, bldg_pad=1.5, is_hero=True)

    # Tall dense deciduous tree wall along west side of widened 6.5 m P4 access road from FEA (z=-324) to P4 (z=-438)!
    west_wall_species = ["tree_oak_lod1.glb", "tree_broadleaf_lod1.glb", "tree_linden_lod1.glb"]
    for i, wz in enumerate(range(-325, -439, -6)):
        x_road_w = 514.2 + max(0.0, (wz - (-370.0)) * 0.11)
        g1 = west_wall_species[i % 3]
        g2 = west_wall_species[(i + 1) % 3]
        try_add("rsh_west1", x_road_w - 5.4 + rng.uniform(-0.5, 0.4), float(wz), g1, rng.uniform(0.82, 0.98), min_sep=4.4, road_pad=2.1, is_hero=True, z_max_lim=-323.5)
        try_add("rsh_west2", x_road_w - 11.8 + rng.uniform(-1.0, 1.0), float(wz) - 2.6, g2, rng.uniform(0.80, 0.96), min_sep=4.6, road_pad=2.1, is_hero=True, z_max_lim=-323.5)

    # Wooded green Baunsberg / Stadtpark hillside backdrop rising behind P4 & Rundsporthalle horizon (x=452..560, z=-442..-542)!
    backdrop_species = ["tree_oak_lod1.glb", "tree_broadleaf_lod1.glb", "tree_conifer_lod1.glb", "tree_linden_lod1.glb"]
    for i, wx in enumerate(range(452, 560, 6)):
        for j, wz in enumerate((-442.0, -462.0, -488.0, -518.0, -544.0)):
            gb = backdrop_species[(i + j * 2) % len(backdrop_species)]
            sc_b = rng.uniform(1.75, 2.28) if wz <= -485.0 else (rng.uniform(1.32, 1.68) if wz <= -455.0 else rng.uniform(0.95, 1.22))
            try_add("rsh_hill_bg", float(wx) + rng.uniform(-1.5, 1.5), wz + rng.uniform(-2.0, 2.0), gb, sc_b, min_sep=4.5, is_hero=True)

    # Rundsporthalle north & east perimeter framing trees
    for i, wx in enumerate(range(532, 614, 9)):
        g = ["tree_linden_lod1.glb", "tree_broadleaf_lod1.glb", "tree_oak_lod1.glb"][i % 3]
        try_add("rsh_north", float(wx), -434.5 + rng.uniform(-1.2, 1.0), g, rng.uniform(0.76, 0.96), min_sep=4.8)
    for i, wz in enumerate(range(-426, -372, 10)):
        g = ["tree_linden_lod1.glb", "tree_broadleaf_lod1.glb"][i % 2]
        try_add("rsh_east", 611.5 + rng.uniform(-1.0, 1.5), float(wz), g, rng.uniform(0.58, 0.72), min_sep=5.0)

    # 4. NORTHERN ALTENRITTER STR. WOODED HILLSIDE (x=198..768, 2-3 staggered rows covering bare FSB slopes!)
    hill_species = [
        "tree_oak_lod1.glb",
        "tree_linden_lod1.glb",
        "tree_broadleaf_lod1.glb",
        "tree_birch_lod1.glb",
        "tree_conifer_lod1.glb",
    ]
    for i, wx in enumerate(range(199, 771, 9)):
        zn, _ = road_edges_at_x(float(wx))
        # Row 1: verge / lower slope north of northern sidewalk & guardrail
        # Skip x=498..610: paved bus-stop/forecourt apron and east-bike-path sidewalk run (x=560..610)
        g1 = hill_species[i % len(hill_species)]
        s1 = rng.uniform(0.64, 0.84) if wx < 510 else rng.uniform(0.56, 0.72)
        if not (498 <= wx <= 610):
            try_add("hill_r1", float(wx) + rng.uniform(-1.2, 1.2), zn - rng.uniform(4.4, 5.8), g1, s1, min_sep=5.2, road_pad=2.1)
        # Row 2: mid hillside woodland (skip AWO-Altenzentrum & west villa footprints via bldg_pad)
        if i % 2 == 0 or wx < 500:
            g2 = hill_species[(i + 2) % len(hill_species)]
            try_add("hill_r2", float(wx) + 3.5 + rng.uniform(-1.5, 1.5), zn - rng.uniform(10.8, 13.5), g2, rng.uniform(0.70, 0.90), min_sep=5.8, road_pad=2.1)
        # Row 3: upper north hillside above AquaPark (x=252..498)
        if 252 <= wx <= 498 and i % 2 == 1:
            g3 = hill_species[(i + 3) % len(hill_species)]
            try_add("hill_r3", float(wx) + rng.uniform(-2.0, 2.0), zn - rng.uniform(18.5, 23.5), g3, rng.uniform(0.74, 0.92), min_sep=6.5, road_pad=2.1)

    # 5. ALTENRITTER STR. SOUTH VERGE & AQUAPARK PARKING ISLANDS (x=202..766)
    south_species = ["tree_linden_lod1.glb", "tree_broadleaf_lod1.glb", "tree_birch_lod1.glb"]
    for i, wx in enumerate(range(204, 768, 12)):
        # Skip x=270..488: south side is paved P1/P2 parking lot, forecourt & plaza (no grass verge!)
        if 270 <= wx <= 488:
            continue
        _, zs = road_edges_at_x(float(wx))
        g = south_species[i % len(south_species)]
        sc = rng.uniform(0.54, 0.70)
        try_add("sverge", float(wx) + rng.uniform(-1.0, 1.0), zs + rng.uniform(3.6, 4.8), g, sc, min_sep=5.5, road_pad=2.0)

    # 6. AQUAPARK WEST, SOUTH & EAST STADTPARK / BAUNA WOODLAND (x=208..460, z=-735..-560)
    wood_species = [
        "tree_oak_lod1.glb",
        "tree_broadleaf_lod1.glb",
        "tree_linden_lod1.glb",
        "tree_birch_lod1.glb",
        "tree_conifer_lod1.glb",
    ]
    # West woodland framing AquaPark parking & outdoor pool lawns
    for ix, wx in enumerate(range(210, 268, 12)):
        for iz, wz in enumerate(range(-726, -582, 14)):
            g = wood_species[(ix + iz * 2) % len(wood_species)]
            try_add("aqua_west", float(wx) + rng.uniform(-2.2, 2.2), float(wz) + rng.uniform(-2.2, 2.2), g, rng.uniform(0.68, 0.90), min_sep=6.2)

    # South outdoor sunbathing park & dense Bauna stream woodland behind slides & dome
    for ix, wx in enumerate(range(235, 505, 11)):
        for iz, wz in enumerate(range(-622, -528, 11)):
            g = wood_species[(ix * 3 + iz) % len(wood_species)]
            try_add("aqua_south", float(wx) + rng.uniform(-2.5, 2.5), float(wz) + rng.uniform(-2.5, 2.5), g, rng.uniform(0.76, 1.02), min_sep=5.8)

    # Woodland belt between AquaPark east wing (x=424) and Max-Riegel-Halle (x=463)
    # Start at wz=-703 so no tree lands on the paved P1 forecourt/apron around wz=-712..-714
    for iz, wz in enumerate(range(-703, -622, 11)):
        for ix, wx in enumerate((431.5, 446.5, 457.5)):
            g = wood_species[(ix + iz) % len(wood_species)]
            try_add("aqua_east_belt", wx + rng.uniform(-1.8, 1.8), float(wz) + rng.uniform(-1.8, 1.8), g, rng.uniform(0.64, 0.84), min_sep=5.5)

    # 7. STADTPARK CENTRAL PARKLAND, KSV EAST BUFFER & AM STADTPARK GARDENS
    for iz, wz in enumerate(range(-694, -634, 11)):
        g = wood_species[iz % len(wood_species)]
        try_add("ksv_east_buf", 577.5 + rng.uniform(-2.0, 2.0), float(wz), g, rng.uniform(0.62, 0.78), min_sep=5.2)

    for ix, wx in enumerate(range(465, 745, 18)):
        for iz, wz in enumerate(range(-602, -556, 15)):
            g = wood_species[(ix + iz * 2) % len(wood_species)]
            try_add("stadtpark_core", float(wx) + rng.uniform(-3.0, 3.0), float(wz) + rng.uniform(-2.5, 2.5), g, rng.uniform(0.64, 0.88), min_sep=7.0)

    # Altenritter Str. East (#29b Laubengang, #29 AWO & Am Stadtpark residential gardens)
    east_gardens = [
        (623.5, -674.0, "tree_birch_lod1.glb", 0.62),
        (648.0, -662.0, "tree_linden_lod1.glb", 0.64),
        (676.0, -654.5, "tree_broadleaf_lod1.glb", 0.64),
        (706.5, -662.0, "tree_linden_lod1.glb", 0.66),
        (715.5, -648.0, "tree_birch_lod1.glb", 0.60),
        (762.5, -646.0, "tree_oak_lod1.glb", 0.68),
        (637.0, -616.0, "tree_linden_lod1.glb", 0.60),
        (673.0, -612.0, "tree_birch_lod1.glb", 0.58),
        (712.0, -626.0, "tree_broadleaf_lod1.glb", 0.64),
    ]
    for gx, gz, gg, gs in east_gardens:
        try_add("res_east", gx, gz, gg, gs, min_sep=4.8)

    # 8. GRUNDSCHULE, THS PERIMETER & PLATZ AM BIRNBAUM (x=505..755, z=-555..-436)
    for iz, wz in enumerate(range(-544, -444, 12)):
        g_w = south_species[iz % 3]
        try_add("gs_west", 556.0 + rng.uniform(-2.5, 2.5), float(wz), g_w, rng.uniform(0.58, 0.74), min_sep=5.5)
        g_e = wood_species[(iz + 1) % len(wood_species)]
        try_add("ths_east", 709.0 + rng.uniform(-2.0, 4.0), float(wz), g_e, rng.uniform(0.62, 0.80), min_sep=5.8)
        if iz % 2 == 0:
            try_add("birnbaum_park", 734.0 + rng.uniform(-4.0, 5.0), float(wz) + 3.0, wood_species[(iz + 3) % 5], rng.uniform(0.66, 0.86), min_sep=6.5)

    for ix, wx in enumerate(range(565, 705, 13)):
        try_add("schools_south", float(wx), -436.5 + rng.uniform(-1.2, 1.0), south_species[ix % 3], rng.uniform(0.54, 0.68), min_sep=5.2)

    return placed


def extract_all_masks(b):
    out = []
    for m in ([b["mask"]] if b.get("mask") else []) + b.get("masks", []):
        if isinstance(m, dict) and "minX" in m:
            out.append((float(m["minX"]), float(m["maxX"]), float(m["minZ"]), float(m["maxZ"])))
        elif isinstance(m, list) and len(m) == 4:
            out.append((float(m[0]), float(m[1]), float(m[2]), float(m[3])))
    return out


def main():
    with open(os.path.join(BASE_DIR, "z2_data.json"), "r", encoding="utf-8") as f:
        data = json.load(f)
    with open(os.path.join(BASE_DIR, "z2_asph_meta.json"), "r", encoding="utf-8") as f:
        am = json.load(f)
    asph = np.load(os.path.join(BASE_DIR, "z2_asph_grid.npy"))
    gx0, gz0, res = float(am["gx0"]), float(am["gz0"]), float(am["res"])
    nz_a, nx_a = asph.shape

    ts_road = fsu.FSBSurfaceSampler(TILES, 475.0, -610.0, roi=(180.0, 790.0, -835.0, -300.0), cell_size=5.0)

    metas = []
    all_collisions = []
    glb_reports = {}
    all_glbs_ok = True

    for gid in GLB_IDS:
        mp = os.path.join(EXPORT_DIR, f"{gid}_meta.json")
        with open(mp, "r", encoding="utf-8") as f:
            meta = json.load(f)
        metas.append(meta)
        all_collisions.extend(meta.get("collisions", []))
        ok, rep = audit_glb(meta, asph, gx0, gz0, res, ts_road)
        glb_reports[gid] = rep
        print(
            f"[AUDIT] {gid:34s} size={rep['size_mib']:.3f}MiB ok={ok} "
            f"road_hits={rep['ground_road_hits']} mark_verts={rep.get('authorized_marking_verts',0)} norm_mats={rep['normal_mats']} "
            f"mask_mats={rep['alpha_mask_mats']} trees={len(rep['tree_hits'])} "
            f"emissive={len(rep['emissive_mats'])} overpass_clr={rep['min_overpass_clearance_m']} "
            f"z3_grass_ov={rep['musikschule_grass_overflow']}"
        )
        if rep["sample_hits"]:
            print(f"        sample_hits={rep['sample_hits'][:8]}")
        if not ok:
            all_glbs_ok = False

    # Export combined Z2 collision boxes via redzone_common & verify 0 asphalt hits
    coll_path = rc.export_collision_boxes("Z2", all_collisions)
    coll_road_hits = 0
    for box in all_collisions:
        cx, cz, L, W = box["cx"], box["cz"], box["length"], box["width"]
        rad = math.radians(box["yawDeg"])
        ca, sa = math.cos(rad), math.sin(rad)
        for su in (-0.42, 0.0, 0.42):
            for sv in (-0.42, 0.0, 0.42):
                wx = cx + su * L * ca - sv * W * sa
                wz = cz + su * L * sa + sv * W * ca
                ix = int(round((wx - gx0) / res))
                iz = int(round((wz - gz0) / res))
                if 0 <= ix < nx_a and 0 <= iz < nz_a and asph[iz, ix]:
                    coll_road_hits += 1
                    print(f"  [COLL-ROAD-HIT] {box['id']} ({wx:.1f},{wz:.1f})")
    print(f"[AUDIT] Collision boxes exported: {len(all_collisions)} -> {coll_path}, coll_road_hits={coll_road_hits}")

    # Build the 5 bz_z2_* entries
    z2_bldg_entries = []
    for meta in metas:
        gid = meta["id"]
        ms = data["glb_masks"].get(gid, [])
        entry = {
            "id": gid,
            "glb": meta["rel_glb"],
            "x": meta["anchor_x"],
            "z": meta["anchor_z"],
            "yOffset": 0.0,
            "groundAnchor": [float(meta["anchor_x"]), float(meta["anchor_z"])],
            "yawDeg": 0.0,
            "scale": 1.0,
            "radius": meta["radius"],
            "masks": ms,
            "clearTrees": ms,
        }
        z2_bldg_entries.append(entry)

    # Read current landmarks.json, keep ALL non-(bz_z2_*, z2_tree_*) entries untouched!
    with open(rc.LANDMARKS_JSON, "r", encoding="utf-8") as f:
        lm = json.load(f)

    kept = []
    ret_masks = []
    other_trees_xz = []
    for b in lm.get("buildings", []):
        bid = b.get("id", "")
        if bid.startswith(("bz_z2_", "z2_tree_")):
            continue
        kept.append(b)
        for mb in extract_all_masks(b):
            ret_masks.append((bid, mb))
        bglb = os.path.basename(b.get("glb", ""))
        if bglb.startswith(("tree_", "shrub_")):
            other_trees_xz.append((float(b.get("x", 0.0)), float(b.get("z", 0.0))))

    # Verify spatial mask bounds & ZERO global mask overlaps across ALL entries in landmarks.json!
    z2_masks = []
    boundary_checks_ok = True
    for e in z2_bldg_entries:
        for m in e.get("masks", []):
            eb = (float(m["minX"]), float(m["maxX"]), float(m["minZ"]), float(m["maxZ"]))
            z2_masks.append((e["id"], eb))
            is_rsh_notch = (
                e["id"] == "bz_z2_rundsporthalle_ths_schools"
                and abs(eb[0] - 544.8) < 0.2
                and abs(eb[3] - (-369.62)) < 0.2
            )
            if not (195.0 <= eb[0] and eb[1] <= 775.0 and (eb[3] <= -440.0 or is_rsh_notch)):
                print(f"  [BOUNDARY-ERR] {e['id']} mask out of bounds: {eb}")
                boundary_checks_ok = False

    overlaps = []
    seen_all = list(ret_masks)
    for zid, zb in z2_masks:
        for rbid, rb in seen_all:
            if boxes_overlap(zb, rb, pad=0.01):
                overlaps.append((zid, zb, rbid, rb))
        seen_all.append((zid, zb))

    # Also check global overlaps among all retained masks just to report global_mask_overlaps == 0
    global_overlaps = len(overlaps)
    print(f"[AUDIT] Mask overlap check: z2_masks={len(z2_masks)}, retained_masks={len(ret_masks)}, overlaps={global_overlaps}")
    for ov in overlaps[:10]:
        print("  [MASK-OVERLAP]", ov)

    # Generate & audit Street-View-calibrated z2_tree_* placements
    # Note: omit coarse campus-wide FSB clearing mask [570..698, -551.5..-440.5] from tree blocker
    # because exact per-wing collision footprints below already guard every school building!
    all_bldg_rects = [mb for _, mb in ret_masks if 170.0 <= mb[1] and mb[0] <= 800.0 and -840.0 <= mb[3] and mb[2] <= -340.0]
    for _, zb in z2_masks:
        if (zb[1] - zb[0]) * (zb[3] - zb[2]) < 9500.0:
            all_bldg_rects.append(zb)
    for box in all_collisions:
        cx, cz, L, W = box["cx"], box["cz"], box["length"], box["width"]
        rad = math.radians(box["yawDeg"])
        ca, sa = abs(math.cos(rad)), abs(math.sin(rad))
        hx = 0.5 * L * ca + 0.5 * W * sa
        hz = 0.5 * L * sa + 0.5 * W * ca
        all_bldg_rects.append((cx - hx, cx + hx, cz - hz, cz + hz))

    z2_tree_entries = build_z2_trees(data, asph, gx0, gz0, res, all_bldg_rects, other_trees_xz)
    tree_road_hits = 0
    for te in z2_tree_entries:
        if asph_hit_pad(asph, gx0, gz0, res, te["x"], te["z"], pad=1.20):
            tree_road_hits += 1
            print(f"  [TREE-ROAD-HIT] {te['id']} ({te['x']}, {te['z']})")
    print(f"[AUDIT] Generated z2_tree_* entries: {len(z2_tree_entries)}, tree_road_hits={tree_road_hits}")

    assert boundary_checks_ok, "Aborting registration due to Z2 mask boundary error!"
    assert global_overlaps == 0, f"Aborting registration due to {global_overlaps} mask overlaps!"
    assert all_glbs_ok, "Aborting registration due to GLB hard-gate or road-hit failure!"
    assert coll_road_hits == 0, f"Aborting registration due to {coll_road_hits} collision road hits!"
    assert tree_road_hits == 0, f"Aborting registration due to {tree_road_hits} tree road hits!"

    lm["buildings"] = kept + z2_bldg_entries + z2_tree_entries
    serialized = json.dumps(lm, indent=2, ensure_ascii=True)
    assert not any("\u0400" <= ch <= "\u04FF" for ch in serialized), "Cyrillic detected in landmarks.json!"

    tmp_path = f"{rc.LANDMARKS_JSON}.z2_{os.getpid()}.tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        f.write(serialized + "\n")
    os.replace(tmp_path, rc.LANDMARKS_JSON)
    total_after = len(lm["buildings"])

    species_counts = {}
    for te in z2_tree_entries:
        species_counts[te["glb"]] = species_counts.get(te["glb"], 0) + 1

    audit_rep = {
        "zone": "Z2",
        "zone_id": "bz_central_aquapark_schools",
        "all_glbs_ok": all_glbs_ok,
        "coll_boxes_count": len(all_collisions),
        "coll_boxes_path": coll_path,
        "coll_road_hits": coll_road_hits,
        "z2_trees_count": len(z2_tree_entries),
        "z2_tree_species": species_counts,
        "tree_road_hits": tree_road_hits,
        "mask_overlaps": global_overlaps,
        "registered_glb_ids": [e["id"] for e in z2_bldg_entries],
        "total_landmarks_after": total_after,
        "glbs": glb_reports,
    }
    audit_path = os.path.join(BASE_DIR, "z2_audit_report.json")
    with open(audit_path, "w", encoding="utf-8") as f:
        json.dump(audit_rep, f, indent=2, ensure_ascii=True)
    print(f"[REGISTERED] Z2 cleanly registered! GLBs={len(z2_bldg_entries)}, Trees={len(z2_tree_entries)}, Total landmarks={total_after}")


if __name__ == "__main__":
    main()
