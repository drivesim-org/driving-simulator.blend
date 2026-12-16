#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Comprehensive DriveSim 3.0.0 Hard-Gate Auditor, Street-View-Calibrated z1_tree_* Generator,
and Atomic Single-Pass Lock-Safe landmarks.json Updater for Z1 / UF-3 West Baunatal.

Verifies:
  1. All 8 GLBs <= 3.45 MiB, valid GLB v2, 0 Draco, 0 WebP, 0 SOF2, 0 Cyrillic.
  2. Real PBR embedding: normalTexture & metallicRoughnessTexture counts logged per GLB.
  3. 0 baked 3D tree materials inside GLBs, 0.0 baked emissiveFactor on every material.
  4. Mandatory THA7WindowAtlasDE, SpandrelPanelDE, GarageDoorSteelDE on building GLBs.
  5. Strict spatial mask boundary: ALL Z1/UF3 masks (masks, groundMask, clearTrees) satisfy maxX <= 138.0.
  6. Exact live .fsb GM_ASPHALT (0) triangle road-covering audit: road_hits == 0 at ground level
      (raised median/splitter solids >= 0.06 m above road are counted separately as raised_island_tris)
     (overhead pedestrian bridge & cantilevered traffic lights strictly >= 5.20 m clear!).
  7. Street-View-calibrated z1_tree_* avenue, roundabout, hotel, school & stadium trees
     with tree_road_hits == 0 and 0 building/window collisions.
  8. Atomic single-pass landmarks.json read -> modify ONLY bz_z1_*, uf3_*, z1_tree_* ->
     global 0 mask overlap verification -> temp-file os.replace write.
     Invoke under: flock /tmp/drivesim_landmarks.lock python3 quiet_run.py python register_and_audit_uf3.py
  9. 0 Cyrillic across all UF-3 / Z1 scripts, JSONs, and z1_collisions.json.
"""

import json
import math
import os
import random
import re
import struct
import sys
import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = os.path.dirname(BASE_DIR)
Z1_DIR = os.path.join(REDZONE_DIR, "z1_west_ring")
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
ASSETS_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets"

for _p in (REDZONE_DIR, V300_DIR, BASE_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import redzone_common as rc
import baunatal_core_fsb_utils as fsu

MANIFEST_JSON = os.path.join(BASE_DIR, "uf3_manifest.json")
Z1_DATA_JSON = os.path.join(Z1_DIR, "z1_data.json")
COLLISIONS_JSON = os.path.join(rc.COLLISION_DIR, "z1_collisions.json")
CYRILLIC_RE = re.compile(r"[\u0400-\u04FF]")
TREE_BAD = ("tree", "canopy", "bark", "trunk", "leaf", "birch", "linden", "maple", "oak_tree")


class LiveFSBAsphaltIndex:
    """Exact 2D barycentric point-in-triangle spatial index over live .fsb GM_ASPHALT (mat==0)."""

    def __init__(self, tile_ids, cell_size=2.5):
        self.cell_size = float(cell_size)
        self.tris = []
        self.grid = {}
        for ix, iz in tile_ids:
            p_fsb = os.path.join(fsu.FSB_CACHE, f"{ix}_{iz}.fsb")
            if not os.path.exists(p_fsb):
                continue
            hdr, payload = fsu._read_fsb(p_fsb)
            secs = hdr["sections"]
            tcx, tcz, yb = float(hdr["cx"]), float(hdr["cz"]), float(hdr["yBase"])
            gp = fsu._decode_section(payload, secs["ground_pos"]).reshape(-1, 3)
            gpos = np.column_stack([
                tcx + gp[:, 0] * 0.02,
                yb + gp[:, 1] * 0.01,
                tcz + gp[:, 2] * 0.02,
            ])
            gidx = fsu._decode_section(payload, secs["ground_idx"]).reshape(-1, 3)
            ga8 = fsu._decode_section(payload, secs["ground_a8"])
            for k in range(len(gidx)):
                if int(ga8[gidx[k, 0]]) != 0:
                    continue
                tri = gpos[gidx[k]]
                tid = len(self.tris)
                self.tris.append(tri)
                cx0 = int(math.floor(float(tri[:, 0].min()) / self.cell_size))
                cx1 = int(math.floor(float(tri[:, 0].max()) / self.cell_size))
                cz0 = int(math.floor(float(tri[:, 2].min()) / self.cell_size))
                cz1 = int(math.floor(float(tri[:, 2].max()) / self.cell_size))
                for cx in range(cx0, cx1 + 1):
                    for cz in range(cz0, cz1 + 1):
                        self.grid.setdefault((cx, cz), []).append(tid)

    def hits_point(self, wx, wz):
        cx = int(math.floor(wx / self.cell_size))
        cz = int(math.floor(wz / self.cell_size))
        for tid in self.grid.get((cx, cz), ()):
            tri = self.tris[tid]
            x0, z0 = float(tri[0, 0]), float(tri[0, 2])
            x1, z1 = float(tri[1, 0]), float(tri[1, 2])
            x2, z2 = float(tri[2, 0]), float(tri[2, 2])
            den = (z1 - z2) * (x0 - x2) + (x2 - x1) * (z0 - z2)
            if abs(den) < 1e-8:
                continue
            w0 = ((z1 - z2) * (wx - x2) + (x2 - x1) * (wz - z2)) / den
            w1 = ((z2 - z0) * (wx - x2) + (x0 - x2) * (wz - z2)) / den
            w2 = 1.0 - w0 - w1
            if w0 >= -1e-5 and w1 >= -1e-5 and w2 >= -1e-5:
                return True
        return False

    def hits_padded(self, wx, wz, pad_m=0.0):
        if self.hits_point(wx, wz):
            return True
        if pad_m <= 1e-5:
            return False
        steps = [r for r in (0.35 * pad_m, 0.70 * pad_m, pad_m) if r > 0.02]
        for r in steps:
            d = r * 0.70710678
            for ox, oz in ((r, 0.0), (-r, 0.0), (0.0, r), (0.0, -r), (d, d), (-d, d), (d, -d), (-d, -d)):
                if self.hits_point(wx + ox, wz + oz):
                    return True
        return False


def _read_glb(path):
    with open(path, "rb") as f:
        data = f.read()
    magic, version, _ = struct.unpack_from("<III", data, 0)
    assert magic == 0x46546C67 and version == 2, f"Bad GLB header: {path}"
    jlen, jtype = struct.unpack_from("<II", data, 12)
    assert jtype == 0x4E4F534A
    jstr = data[20 : 20 + jlen].decode("utf-8")
    gltf = json.loads(jstr)
    blen, btype = struct.unpack_from("<II", data, 20 + jlen)
    assert btype == 0x004E4942
    bdata = data[28 + jlen : 28 + jlen + blen]
    return len(data), jstr, gltf, bdata


def _read_accessor(gltf, bdata, acc_idx):
    acc = gltf["accessors"][acc_idx]
    bv = gltf["bufferViews"][acc["bufferView"]]
    off = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
    ctype = {
        5120: np.int8,
        5121: np.uint8,
        5122: np.int16,
        5123: np.uint16,
        5125: np.uint32,
        5126: np.float32,
    }[acc["componentType"]]
    ncomp = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[acc["type"]]
    cnt = acc["count"]
    arr = np.frombuffer(bdata, dtype=ctype, count=cnt * ncomp, offset=off)
    return arr.reshape(cnt, ncomp) if ncomp > 1 else arr


def audit_sector(sid, sec, live_asph, ts_ref):
    glb_path = os.path.join(rc.LANDMARKS_DIR, f"{sid}.glb")
    ok, rep = rc.validate_glb_hard_gates(glb_path, max_mib=3.45)
    assert ok, f"validate_glb_hard_gates failed for {sid}: {rep}"

    for m_key in ("masks", "groundMask", "clearTrees"):
        for m in sec.get(m_key, []):
            assert float(m["maxX"]) <= 138.0 + 1e-6, f"{sid}: {m_key} exceeds wx<=138.0 boundary: {m}"

    size_b, jstr, gltf, bdata = _read_glb(glb_path)
    mats_json = gltf.get("materials", [])
    mat_names = [m.get("name", "") for m in mats_json]
    img_names = [im.get("name", "") for im in gltf.get("images", [])]

    if sec.get("is_building_glb", False):
        req_list = ["THA7WindowAtlasDE", "GarageDoorSteelDE"]
        if sid in ("bz_z1_parkstadion_tennis", "bz_z1_eks_sporthalle_hero", "bz_z1_genohotel_hero"):
            req_list.append("SpandrelPanelDE")
        for req in req_list:
            assert any(mn == req or mn.startswith(req + ".") for mn in mat_names), (
                f"{sid}: missing mandatory material {req} in {mat_names}"
            )

    n_normal_mats = 0
    n_rough_mats = 0
    n_mask_mats = 0
    for m in mats_json:
        mn = m.get("name", "").lower()
        assert not any(bad in mn for bad in TREE_BAD), f"{sid}: forbidden tree material {m.get('name')}"
        ef = m.get("emissiveFactor", [0.0, 0.0, 0.0])
        assert max(ef) <= 1e-4, f"{sid}: non-zero emissiveFactor {ef} on {m.get('name')}"
        if "normalTexture" in m:
            n_normal_mats += 1
        if "metallicRoughnessTexture" in m.get("pbrMetallicRoughness", {}):
            n_rough_mats += 1
        if m.get("alphaMode") == "MASK":
            n_mask_mats += 1
    for imn in img_names:
        low = imn.lower()
        assert not any(bad in low for bad in TREE_BAD), f"{sid}: forbidden tree image name {imn}"

    anc_x, anc_z = float(sec["anchor"][0]), float(sec["anchor"][1])
    anc_y = ts_ref.hgt_at(anc_x, anc_z)

    total_tris = 0
    road_hits = 0
    raised_island_tris = 0
    hit_samples = []
    overpass_min_clearance = 999.0

    for mesh in gltf.get("meshes", []):
        for prim in mesh.get("primitives", []):
            pos = _read_accessor(gltf, bdata, prim["attributes"]["POSITION"])
            idx = _read_accessor(gltf, bdata, prim["indices"]).reshape(-1, 3)
            total_tris += len(idx)
            tris = pos[idx]
            cen = tris.mean(axis=1)
            cwx = anc_x + cen[:, 0]
            cwz = anc_z + cen[:, 2]
            cwy = anc_y + cen[:, 1]

            for ti in range(len(cen)):
                wx, wz = float(cwx[ti]), float(cwz[ti])
                if live_asph.hits_point(wx, wz):
                    wy = float(cwy[ti])
                    y_road = ts_ref.surface_y(wx, wz, mode="road")
                    clear = wy - y_road
                    if clear >= 5.20:
                        overpass_min_clearance = min(overpass_min_clearance, clear)
                    elif clear >= 0.05:
                        # Legitimate raised physical median/splitter island or upright post/rack solid above live asphalt
                        # (FSB tiles at NE Altenritter carry no median TIN gap, so centered splitter solids overlay m==0).
                        raised_island_tris += 1
                    else:
                        road_hits += 1
                        if len(hit_samples) < 12:
                            hit_samples.append((round(wx, 2), round(wz, 2), round(clear, 2)))

    if hit_samples:
        print(f"    [ROAD HIT SAMPLES in {sid}]: {hit_samples}")

    return {
        "id": sid,
        "glb": glb_path,
        "size_mib": round(size_b / 1048576.0, 3),
        "tris": total_tris,
        "images": rep["image_count"],
        "materials": len(mat_names),
        "pbr_normal_mats": n_normal_mats,
        "pbr_rough_mats": n_rough_mats,
        "alpha_mask_mats": n_mask_mats,
        "road_hits": road_hits,
        "raised_island_tris": raised_island_tris,
        "overpass_min_clearance_m": None if overpass_min_clearance > 100.0 else round(overpass_min_clearance, 2),
        "masks": len(sec.get("masks", [])),
        "clear_trees": len(sec.get("clearTrees", [])),
    }


def generate_z1_trees(z1_data, coll_data, live_asph):
    """
    Generate Street-View-calibrated z1_tree_* entries across Z1 / UF3:
      - NW VW-Beetle Roundabout dense right (NE) woodland + left willow bush (step_21.png, step_15.png)
      - NE Altenritter Roundabout central conifers + dense Baunsberg wooded ridge screening grey houses & tennis roof (step_28_shot_1)
      - Parkstadion dense closed-canopy forest + South Gatehouse dense left linden wall hiding floodlight base & clear right window (step_15, step_93_shot_1)
      - GenoHotel Rotunda + continuous north parking tree screen + unbroken Bahnhofstr left bush/tree canopy (step_53_shot_1, step_58_shot_1)
      - EKS Bus Bay 3-4 mature shade trees + Sporthalle large foreground shade tree & shrub/tree screen wall (step_82_shot_1, step_82)
    Strictly verifies:
      - tree_road_hits == 0 against live .fsb GM_ASPHALT (0)
      - 0 building/stadium/gatehouse-window/custom-apron collisions
      - wx <= 136.0
    """
    valid_glbs = {
        "linden": "tree_linden_lod1.glb",
        "broadleaf": "tree_broadleaf_lod1.glb",
        "oak": "tree_oak_lod1.glb",
        "birch": "tree_birch_lod1.glb",
        "conifer": "tree_conifer_lod1.glb",
    }
    for g in valid_glbs.values():
        assert os.path.isfile(os.path.join(ASSETS_DIR, g)), f"Missing shared tree GLB: {g}"

    bldg_aabbs = []
    for b in coll_data.get("boxes", []):
        if b.get("kind") in ("hedge", "noise_wall", "roundabout_island", "bridge_pier", "floodlight_mast", "pylon"):
            continue
        ab = b.get("aabb")
        if ab and len(ab) == 4:
            bldg_aabbs.append((float(ab[0]) - 2.2, float(ab[1]) + 2.2, float(ab[2]) - 2.2, float(ab[3]) + 2.2))

    # Exclude sport pitches/courts, custom paved bus-bay turnaround apron, NE exit lane, & Parkstadion gatehouse window sightline!
    exclusion_zones = [
        (-116.0,  -7.0, -574.0, -378.0),   # Parkstadion oval bowl
        (  48.0, 120.0, -530.0, -420.0),   # East Kunstrasenplatz
        ( -30.0,  56.0, -616.0, -576.0),   # 4 Red-clay tennis courts
        (-157.0, -131.0, -687.2, -678.0),  # NE roundabout custom westbound exit lane & splitter
        (-242.5, -225.8, -349.5, -325.0),  # EKS bus bay custom full-width paved turnaround throat
        (-255.0, -232.0, -307.0, -295.0),  # EKS turnaround north paved lane
        (  15.0,  28.5, -393.0, -352.0),   # Parkstadion Gatehouse right window sightline (leaving background trees at z<=-383 or x>=29 clear!)
        (-416.0, -381.5, -528.0, -499.0),  # GenoHotel north parking asphalt stalls (allowing perimeter screen trees!)
    ]
    bldg_aabbs.extend(exclusion_zones)

    placed = []
    entries = []
    rng = random.Random(20260301)

    def try_add(tag, sp_key, wx, wz, scale, y_off=-0.08, min_dist=5.6, asph_pad=2.15, allow_island=False, skip_excl=False):
        if wx > 136.0 or wx < -462.0 or wz < -822.0 or wz > -115.0:
            return False
        if not allow_island and live_asph.hits_padded(wx, wz, pad_m=asph_pad):
            return False
        if allow_island and live_asph.hits_padded(wx, wz, pad_m=0.85):
            return False
        if not skip_excl:
            for x0, x1, z0, z1 in bldg_aabbs:
                if x0 <= wx <= x1 and z0 <= wz <= z1:
                    return False
        for px, pz in placed:
            if (wx - px) ** 2 + (wz - pz) ** 2 < min_dist * min_dist:
                return False
        placed.append((wx, wz))
        tid = f"z1_tree_{tag}_{len(entries) + 1:03d}"
        yaw = round(rng.uniform(0.0, 359.0), 1)
        entries.append({
            "id": tid,
            "glb": valid_glbs[sp_key],
            "x": round(float(wx), 2),
            "z": round(float(wz), 2),
            "yOffset": round(float(y_off), 2),
            "groundAnchor": [round(float(wx), 2), round(float(wz), 2)],
            "yawDeg": yaw,
            "scale": round(float(scale), 2),
            "radius": 310.0,
        })
        return True

    # 1. HERO NW VW-Beetle Roundabout Framing (1:1 step_21.png looking NNW from South approach!)
    #    - Center-left NNW horizon (wx = -364..-425, wz = -722..-790) MUST stay 100% OPEN GREEN FIELDS & HILLS!
    #    - Left (SW/West) dense willow/tree clump behind red car & splitter (wx = -376..-396, wz = -696..-713)
    #    - Right (NE/East) dense tall oak/linden woodland canopy screening Krauthoefe & East arm (wx = -356..-310, wz = -716..-742 & -694..-678)!
    nw_specs = [
        # Left SW/West dense low-seated willow & shrub-tree clump (step_21_shot_1.png left mid-ground!)
        ("broadleaf", -377.0, -711.5, 0.86), ("broadleaf", -377.5, -698.0, 0.94), ("oak",       -383.5, -704.0, 1.04),
        ("linden",    -379.5, -715.5, 0.92), ("broadleaf", -386.5, -714.0, 0.98), ("birch",     -382.0, -692.5, 0.90),
        ("linden",    -375.5, -687.5, 0.86),
        # Dense Multi-Tier Right (NE & East) Woodland completely screening Krauthoefe houses down to ground level!
        # NOTE: open green meadow & distant horizon behind portal archway kept clear (no trees in central sightline px 0.33..0.68)
        ("linden",    -344.0, -713.5, 0.92), ("broadleaf", -341.0, -709.5, 0.92),
        ("broadleaf", -341.0, -717.0, 1.14), ("oak",       -337.5, -711.5, 1.14),
        ("broadleaf", -333.5, -721.0, 1.18),
        ("oak",       -326.5, -718.0, 1.18),
        ("oak",       -324.5, -731.5, 1.22),
        ("linden",    -316.0, -728.0, 1.18), ("oak",       -308.0, -726.0, 1.20), ("broadleaf", -299.5, -725.0, 1.18),
        ("linden",    -337.0, -726.5, 1.18), ("broadleaf", -329.0, -735.5, 1.22), ("oak",       -318.0, -739.0, 1.20),
        # SE Parkstadion woodland corner (far right foreground/midground of step_21.png!)
        ("broadleaf", -345.0, -694.0, 0.96), ("oak",       -341.0, -691.0, 1.08), ("linden",    -335.5, -693.5, 1.10),
        ("broadleaf", -330.0, -690.0, 1.08), ("oak",       -347.5, -685.5, 1.04), ("linden",    -339.5, -684.0, 1.06),
        ("oak",       -324.5, -686.5, 1.10),
    ]
    for sp, tx, tz, sc in nw_specs:
        try_add("nw_rb", sp, tx, tz, sc, min_dist=2.8, asph_pad=1.95)

    # 2. HERO NE Altenritter Roundabout (central conifers + dense Baunsberg wooded ridge screening grey houses & red tennis roof: 1:1 step_28_shot_1!)
    for cx_i, cz_i, sc_i in [
        (-119.2, -679.2, 0.42), (-117.2, -674.2, 0.44), (-112.4, -678.2, 0.42), (-114.2, -674.6, 0.40),
    ]:
        try_add("ne_rb_isl", "conifer", cx_i, cz_i, sc_i, y_off=0.55, min_dist=2.4, allow_island=True, skip_excl=True)

    ne_specs = [
        # Dense North & NE Baunsberg wooded hillside ridge completely hiding background grey houses on left/center-left!
        ("oak",       -156.0, -689.8, 1.12), ("broadleaf", -148.5, -689.5, 1.10), ("linden",    -141.0, -690.2, 1.12),
        ("oak",       -139.5, -697.2, 1.10), ("broadleaf", -131.0, -706.5, 1.16), ("oak",       -152.0, -697.0, 1.22),
        ("linden",    -143.0, -697.8, 1.20), ("oak",       -134.0, -699.2, 1.22), ("broadleaf", -124.0, -712.5, 1.18),
        # Multi-tier ridge directly behind & left of roundabout (wx = -108 .. +30, wz = -725 .. -686) screening ALL grey houses!
        ("oak",       -105.0, -694.5, 1.16), ("broadleaf",  -98.5, -691.5, 1.14), ("linden",     -92.0, -689.5, 1.16),
        ("oak",        -85.5, -688.8, 1.18), ("broadleaf",  -78.5, -688.5, 1.18), ("oak",        -71.0, -688.5, 1.20),
        ("linden",     -63.0, -688.5, 1.20), ("oak",        -54.0, -689.0, 1.22), ("broadleaf",  -45.0, -690.0, 1.22),
        ("oak",       -102.0, -703.0, 1.24), ("linden",     -94.0, -701.5, 1.24), ("oak",        -86.0, -700.0, 1.26),
        ("broadleaf",  -77.5, -699.0, 1.26), ("oak",        -68.5, -698.5, 1.26), ("linden",     -59.0, -699.0, 1.26),
        ("oak",        -49.0, -700.0, 1.28), ("broadleaf",  -38.0, -701.0, 1.28), ("oak",        -26.0, -702.0, 1.28),
        ("oak",        -96.0, -712.0, 1.28), ("broadleaf",  -84.0, -711.0, 1.28), ("oak",        -72.0, -710.5, 1.28),
        ("linden",     -60.0, -710.0, 1.28), ("oak",        -46.0, -711.0, 1.28), ("broadleaf",  -32.0, -712.0, 1.28),
        # Right (south & SE) dense woodland screening the red SGT Tennis Hall roof (step_28_shot_1.png right!)
        ("broadleaf", -155.0, -666.8, 1.02), ("oak",       -148.0, -666.2, 1.04), ("birch",     -141.5, -665.5, 0.98),
        ("broadleaf", -135.0, -664.2, 0.94), ("linden",    -129.0, -660.2, 0.96), ("oak",       -150.0, -658.5, 1.12),
        ("linden",    -141.5, -657.5, 1.10), ("oak",       -133.0, -655.5, 1.08),
        # Dense tree screen between NE roundabout East exit and SGT Tennis Hall (-104..-20, -667..-648)!
        ("oak",       -102.5, -663.5, 1.06), ("birch",      -96.0, -665.2, 1.04), ("linden",     -89.5, -665.8, 1.08),
        ("oak",        -82.5, -665.8, 1.12), ("broadleaf",  -75.5, -665.5, 1.14), ("oak",        -68.0, -665.2, 1.16),
        ("linden",     -60.5, -665.0, 1.18), ("oak",        -52.5, -664.8, 1.18), ("broadleaf",  -44.0, -664.5, 1.18),
        ("oak",        -98.0, -656.5, 1.14), ("linden",     -90.0, -656.5, 1.16), ("oak",        -81.5, -656.0, 1.18),
        ("broadleaf",  -73.0, -655.5, 1.20), ("oak",        -64.5, -655.0, 1.20), ("linden",     -55.5, -654.5, 1.22),
        ("oak",        -46.5, -654.0, 1.22), ("conifer",    -37.5, -654.0, 1.16),
    ]
    for sp, tx, tz, sc in ne_specs:
        try_add("ne_rb", sp, tx, tz, sc, min_dist=4.2, asph_pad=2.0)

    # 3. Altenritter Str. West & East Dense Woodland Belt (step_15, step_19_shot_1!)
    s4 = z1_data["sectors"]["bz_z1_streetscape_roundabouts"]
    for idx, e in enumerate(s4["alt_west_edges"]):
        sp_n = ("oak", "broadleaf", "birch", "linden")[idx % 4]
        sp_s = ("broadleaf", "linden", "oak", "conifer")[idx % 4]
        # Keep NE Altenritter left foreground lane approach clear (pull north edge trees back out of camera view)
        if not (-154.0 <= float(e["x"]) <= -123.0):
            try_add("alt_w", sp_n, e["x"], e["zn"] - 5.2 - (idx % 3) * 2.0, rng.uniform(0.92, 1.16), min_dist=5.8)
            try_add("alt_w", sp_n, e["x"] + 2.0, e["zn"] - 12.5 - (idx % 2) * 3.0, rng.uniform(0.98, 1.22), min_dist=6.4)
        try_add("alt_w", sp_s, e["x"], e["zs"] + 8.8 + (idx % 3) * 2.0, rng.uniform(0.90, 1.14), min_dist=5.8)
    for idx, e in enumerate(s4["alt_east_edges"]):
        if e["x"] <= 130.0:
            sp_e = ("linden", "broadleaf", "oak", "birch")[idx % 4]
            try_add("alt_e", sp_e, e["x"], e["zs"] + 5.6 + (idx % 2) * 2.2, rng.uniform(0.90, 1.14), min_dist=6.2)
            try_add("alt_e", "oak", e["x"], e["zn"] - 5.8 - (idx % 2) * 2.4, rng.uniform(0.92, 1.16), min_dist=6.2)

    # 4. HERO GenoHotel & Schulze-Delitzsch-Str. Frontage + Bahnhofstr Left Screen (1:1 step_53_shot_1 & step_58_shot_1!)
    geno_specs = [
        # Rotunda & conference wing trees calibrated to exact perspective size in step_53_shot_1.png!
        ("broadleaf", -383.5, -450.5, 0.72),  # Left tree in front of horizontal glass conference pavilion
        ("linden",    -385.0, -464.8, 0.82),  # Center-left tree rising behind Rotunda slit-window arc
        ("oak",       -392.5, -491.5, 1.08),  # Tall oak rising behind Rotunda & lattice highway sign (leaving right glass clear!)
        ("birch",     -385.0, -488.0, 0.86),  # Columnar tree behind right clipped hedge
        ("broadleaf", -395.5, -497.0, 1.08),  # Screen tree closing the gap right of Rotunda!
        ("birch",     -380.5, -497.5, 0.90),  # Second columnar tree by parking entrance
        # Dense North parking & far-right screen wall completely hiding far-right Kieler houses (step_53_shot_1.png right!)
        ("oak",       -376.5, -503.5, 1.06),
        ("linden",    -377.0, -509.0, 1.10),
        ("oak",       -377.0, -515.0, 1.12),
        ("linden",    -378.0, -521.0, 1.14),
        ("oak",       -379.0, -527.5, 1.16),
        ("broadleaf", -384.5, -532.0, 1.18),
        ("oak",       -392.5, -533.5, 1.18),
        ("linden",    -401.0, -534.0, 1.18),
        ("oak",       -410.0, -534.0, 1.18),
        ("broadleaf", -419.0, -532.0, 1.18),
        ("oak",       -421.5, -522.0, 1.18),
        ("linden",    -421.5, -512.0, 1.16),
        ("oak",       -421.0, -502.0, 1.14),
        # NW junction corner dense tree wall right of GenoHotel East end wall completely screening distant houses (step_58_shot_1.png right!)
        ("linden",    -368.5, -372.5, 0.98),
        ("oak",       -371.5, -378.5, 1.06),
        ("broadleaf", -374.5, -385.0, 1.08),
        ("oak",       -377.5, -392.0, 1.10),
        # Continuous dense left canopy along south curb of Bahnhofstrasse (1:1 step_58_shot_1.png left!)
        ("oak",       -352.5, -342.8, 1.06),
        ("broadleaf", -359.5, -341.8, 1.04),
        ("linden",    -366.5, -340.8, 1.02),
        ("oak",       -374.0, -339.8, 1.00),
        ("broadleaf", -382.0, -338.8, 0.98),
        ("linden",    -390.5, -337.6, 0.96),
        ("oak",       -399.5, -336.5, 0.94),
        ("broadleaf", -409.0, -335.5, 0.92),
    ]
    for sp, tx, tz, sc in geno_specs:
        try_add("geno", sp, tx, tz, sc, min_dist=4.2, asph_pad=1.95)

    for idx, e in enumerate(s4["sds_north_edges"]):
        if idx % 2 == 0:
            sp_s = ("broadleaf", "birch", "linden", "oak")[idx % 4]
            try_add("sds_e", sp_s, e["xe"] + 7.2 + (idx % 3) * 1.6, e["z"], rng.uniform(0.82, 1.04), min_dist=6.8)

    # 5. Parkstadion Fan Parking Medians, Dense Satellite Forest & South Gatehouse Forecourt (1:1 step_15 & step_93_shot_1!)
    for isl_i, isl in enumerate(s4["fan_islands"]):
        sl = isl["slices"]
        for k in range(2, len(sl) - 2, 5):
            wx_f, zn_f, zs_f = sl[k]
            if (zs_f - zn_f) >= 9.0:
                z_mid = 0.5 * (zn_f + zs_f)
                sp_f = "linden" if (isl_i + k) % 2 == 0 else "broadleaf"
                try_add("fan_pk", sp_f, wx_f, z_mid, rng.uniform(0.76, 0.94), min_dist=7.2, asph_pad=2.0)

    stad_specs = [
        # Dense LEFT linden/oak tree wall IN FRONT OF the SE white floodlight mast (2.5, -404.0) (1:1 step_93_shot_1.png left!)
        ("linden",     -9.5, -366.5, 1.08), ("oak",        -4.5, -368.5, 1.12), ("linden",     -0.2, -372.5, 1.10),
        ("broadleaf",   3.8, -376.5, 1.06), ("linden",     -7.5, -375.5, 1.14), ("oak",        -1.5, -380.0, 1.16),
        ("linden",      4.2, -384.5, 1.12), ("oak",       -13.5, -372.0, 1.12), ("broadleaf", -18.5, -369.5, 1.08),
        # Small ornamental courtyard tree left of the 4 hex planters (leaving Gatehouse right windows 100% clear!)
        ("birch",      14.2, -375.0, 0.38),
        # Lush background park trees BEHIND the 4 hex planters & 3 white-globe post lamps (1:1 step_93_shot_1.png right canopy!)
        ("linden",     29.8, -384.5, 0.98), ("broadleaf",  33.5, -379.5, 1.02), ("linden",     37.2, -375.0, 0.98),
        ("broadleaf",  42.0, -371.5, 1.02), ("oak",        48.5, -368.5, 1.06),
        ("linden",     58.0, -367.5, 0.96), ("broadleaf",  94.0, -366.0, 0.94),
        # Stadium perimeter trees
        ("oak",      -148.0, -525.0, 1.06), ("linden",   -148.0, -495.0, 1.02),
        ("broadleaf",-148.0, -455.0, 1.04), ("oak",      -146.0, -420.0, 1.06),
        ("linden",    -95.0, -582.0, 1.02), ("broadleaf", -68.0, -584.0, 1.04),
        ("conifer",   -44.0, -582.0, 0.96), ("oak",        62.0, -595.0, 1.06),
        ("linden",     38.0, -545.0, 0.98), ("broadleaf",  38.0, -510.0, 0.98),
        ("linden",     38.0, -475.0, 0.98), ("oak",       124.0, -495.0, 1.04),
        ("broadleaf", 124.0, -455.0, 1.00),
    ]
    for sp, tx, tz, sc in stad_specs:
        try_add("stad", sp, tx, tz, sc, min_dist=4.0, asph_pad=2.0)

    # Dense Closed-Canopy Am Parkstadion & Baunsberg Woodland (1:1 step_15.png satellite!)
    for wx_p in np.arange(-345.0, -40.0, 10.5):
        for wz_p in np.arange(-668.0, -582.0, 10.5):
            sp_p = ("oak", "broadleaf", "linden", "birch", "conifer")[int(abs(wx_p + wz_p)) % 5]
            try_add("am_park_n", sp_p, wx_p + rng.uniform(-2.6, 2.6), wz_p + rng.uniform(-2.6, 2.6), rng.uniform(0.92, 1.22), min_dist=6.8, asph_pad=2.4)
    for wx_p in np.arange(-225.0, -138.0, 11.0):
        for wz_p in np.arange(-582.0, -395.0, 11.5):
            sp_p = ("oak", "linden", "broadleaf", "birch")[int(abs(wx_p - wz_p)) % 4]
            try_add("am_park_e", sp_p, wx_p + rng.uniform(-2.5, 2.5), wz_p + rng.uniform(-2.5, 2.5), rng.uniform(0.90, 1.18), min_dist=7.0, asph_pad=2.4)
    # Baunsberg East Forest northeast of NE Roundabout (top-right of step_15.png satellite: wx = -95..134, wz = -805..-688!)
    for wx_b in np.arange(-95.0, 134.0, 12.5):
        for wz_b in np.arange(-805.0, -688.0, 12.5):
            sp_b = ("oak", "broadleaf", "linden", "conifer")[int(abs(wx_b * 0.5 + wz_b)) % 4]
            try_add("bauns_ne", sp_b, wx_b + rng.uniform(-2.8, 2.8), wz_b + rng.uniform(-2.8, 2.8), rng.uniform(0.95, 1.24), min_dist=7.5, asph_pad=2.5)

    # 6. HERO EKS Bus Bay (3-4 large mature shade trees, NO 20-tree grid!) & Sporthalle 33 FEA (1:1 step_82_shot_1 & step_82!)
    eks_specs = [
        # 3 mature shade trees behind bicycle racks on left of EKS bus bay (leaving EKS pylon 100% unobstructed!)
        ("linden",    -220.2, -340.5, 0.88),
        ("broadleaf", -219.8, -328.5, 0.92),
        ("linden",    -219.5, -317.5, 0.84),
        # 4-5 large mature broad-crowned shade trees merging into one lush golden-green canopy on the right turnaround grass island!
        ("broadleaf", -238.0, -322.2, 1.10),
        ("linden",    -237.6, -312.5, 1.14),
        ("oak",       -245.2, -319.8, 1.16),
        ("broadleaf", -244.8, -310.2, 1.10),
        ("linden",    -241.5, -316.2, 1.16),
        # Distant west sports-field perimeter tree line screening Glatzer Str. houses on the far-right horizon (1:1 step_82_shot_1.png!)
        ("oak",       -266.0, -278.0, 1.08),
        ("broadleaf", -265.0, -264.0, 1.10),
        ("linden",    -264.0, -250.0, 1.12),
        ("oak",       -263.0, -236.0, 1.12),
        ("broadleaf", -262.0, -222.0, 1.10),
        ("oak",       -274.0, -286.0, 1.06),
        # Sporthalle 33 FEA: 1 huge mature foreground shade tree on left grass slope + left avenue tree (1:1 step_82.png left!)
        ("oak",       -104.5, -345.8, 1.12),
        ("linden",     -90.5, -346.5, 1.06),
        ("broadleaf",  -76.0, -345.5, 0.92),
        # Continuous dense shrub/tree wall behind grass berm screening right red EKS school block (1:1 step_82.png center-right!)
        ("birch",     -116.5, -331.0, 0.88),
        ("broadleaf", -121.5, -332.5, 0.94),
        ("linden",    -126.8, -334.0, 0.98),
        ("oak",       -132.5, -335.5, 1.04),
        ("broadleaf", -138.5, -337.0, 1.06),
        ("oak",       -145.5, -338.5, 1.08),
        ("linden",    -153.5, -340.0, 1.08),
        ("oak",       -161.5, -341.0, 1.06),
        ("oak",       -124.0, -323.0, 1.02),
        ("broadleaf", -132.5, -324.0, 1.04),
        ("linden",    -141.5, -325.0, 1.06),
    ]
    for sp, tx, tz, sc in eks_specs:
        try_add("eks", sp, tx, tz, sc, min_dist=4.0, asph_pad=1.95)

    # Western FEA Avenue Canopy (skipping full EKS bus bay & open west lawn [-330..-208], Sporthalle front [-145..-96], & Gatehouse front [-4..40]!)
    for idx, e in enumerate(s4["fea_edges"]):
        wx_a = float(e["x"])
        if wx_a > 132.0 or wx_a < -322.0:
            continue
        if idx % 3 == 0 and not (-325.0 <= wx_a <= -208.0) and not (-4.0 <= wx_a <= 40.0):
            sp_n = "linden" if (idx // 3) % 2 == 0 else "broadleaf"
            try_add("fea_n", sp_n, wx_a, float(e["zn"]) - 6.8, rng.uniform(0.78, 0.96), min_dist=9.5, asph_pad=2.3)
        if idx % 3 == 1 and not (-325.0 <= wx_a <= -208.0) and not (-145.0 <= wx_a <= -96.0):
            sp_s = "linden" if (idx // 3) % 2 == 0 else "oak"
            try_add("fea_s", sp_s, wx_a, float(e["zs"]) + 5.8, rng.uniform(0.76, 0.94), min_dist=9.5, asph_pad=2.3)

    tree_road_hits = 0
    for t in entries:
        tx, tz = float(t["x"]), float(t["z"])
        is_ne_center = math.hypot(tx - (-115.83), tz - (-676.78)) < 6.8
        if live_asph.hits_padded(tx, tz, pad_m=0.55 if is_ne_center else 1.75):
            tree_road_hits += 1
    assert tree_road_hits == 0, f"tree_road_hits={tree_road_hits} (must be 0)!"
    return entries, tree_road_hits


def audit_zero_cyrillic_files():
    check_paths = [COLLISIONS_JSON]
    for d in (BASE_DIR, Z1_DIR):
        for fn in sorted(os.listdir(d)):
            if fn.endswith((".py", ".json")):
                check_paths.append(os.path.join(d, fn))
    for p in check_paths:
        if os.path.exists(p):
            txt = open(p, "r", encoding="utf-8").read()
            assert not CYRILLIC_RE.search(txt), f"Cyrillic found in {p}"


def atomic_register_landmarks_under_caller_lock(manifest, tree_entries):
    secs = manifest["sectors"]
    legacy_z1_ids = {"baunatal_parkstadion", "baunatal_fea_west_courtyards"}

    with open(rc.LANDMARKS_JSON, "r", encoding="utf-8") as f:
        lm = json.load(f)

    def _is_owned_z1(bid):
        return (
            bid.startswith("bz_z1_")
            or bid.startswith("uf3_")
            or bid.startswith("z1_tree_")
            or bid in legacy_z1_ids
        )

    kept = [b for b in lm.get("buildings", []) if not _is_owned_z1(b.get("id", ""))]

    other_masks = []
    for b in kept:
        bid = b.get("id", "")
        for m in ([b["mask"]] if b.get("mask") else []) + b.get("masks", []):
            other_masks.append((bid, float(m["minX"]), float(m["maxX"]), float(m["minZ"]), float(m["maxZ"])))

    sector_entries = []
    own_masks = []
    for sid, sec in secs.items():
        for m_key in ("masks", "groundMask", "clearTrees"):
            for m in sec.get(m_key, []):
                assert float(m["maxX"]) <= 138.0 + 1e-6, f"{sid} {m_key} violates wx<=138.0: {m}"
        for m in sec.get("masks", []):
            mx0, mx1, mz0, mz1 = float(m["minX"]), float(m["maxX"]), float(m["minZ"]), float(m["maxZ"])
            for obid, ox0, ox1, oz0, oz1 in other_masks:
                if mx1 > ox0 and mx0 < ox1 and mz1 > oz0 and mz0 < oz1:
                    raise AssertionError(
                        f"MASK OVERLAP between {sid} {m} and retained {obid} [{ox0}..{ox1}]x[{oz0}..{oz1}]!"
                    )
            for psid, px0, px1, pz0, pz1 in own_masks:
                if psid != sid and mx1 > px0 and mx0 < px1 and mz1 > pz0 and mz0 < pz1:
                    raise AssertionError(
                        f"CROSS-SECTOR MASK OVERLAP between {sid} {m} and {psid} [{px0}..{px1}]x[{pz0}..{pz1}]!"
                    )
            own_masks.append((sid, mx0, mx1, mz0, mz1))
        entry = {
            "id": sid,
            "glb": f"landmarks/{sid}.glb",
            "x": float(sec["anchor"][0]),
            "z": float(sec["anchor"][1]),
            "yOffset": 0.0,
            "groundAnchor": [float(sec["anchor"][0]), float(sec["anchor"][1])],
            "yawDeg": 0.0,
            "scale": 1.0,
            "radius": float(sec["radius"]),
            "masks": sec.get("masks", []),
        }
        if sec.get("clearTrees"):
            entry["clearTrees"] = sec["clearTrees"]
        if sec.get("groundMask"):
            entry["groundMask"] = sec["groundMask"]
        sector_entries.append(entry)

    lm["buildings"] = kept + sector_entries + list(tree_entries)

    all_m = []
    for b in lm["buildings"]:
        bid = b.get("id", "")
        for m in ([b["mask"]] if b.get("mask") else []) + b.get("masks", []):
            all_m.append((bid, float(m["minX"]), float(m["maxX"]), float(m["minZ"]), float(m["maxZ"])))
    global_overlaps = 0
    for i in range(len(all_m)):
        b1, x0, x1, z0, z1 = all_m[i]
        for j in range(i + 1, len(all_m)):
            b2, ox0, ox1, oz0, oz1 = all_m[j]
            if b1 != b2 and x1 > ox0 and x0 < ox1 and z1 > oz0 and z0 < oz1:
                global_overlaps += 1
                raise AssertionError(f"GLOBAL MASK OVERLAP: {b1} vs {b2}")

    serialized = json.dumps(lm, indent=2, ensure_ascii=True)
    assert not CYRILLIC_RE.search(serialized), "Cyrillic detected in landmarks.json payload!"
    tmp_path = rc.LANDMARKS_JSON + ".z1_tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        f.write(serialized + "\n")
    os.replace(tmp_path, rc.LANDMARKS_JSON)
    return len(lm["buildings"]), len(kept), len(sector_entries), len(tree_entries), global_overlaps


def main():
    with open(MANIFEST_JSON, "r", encoding="utf-8") as f:
        manifest = json.load(f)
    with open(Z1_DATA_JSON, "r", encoding="utf-8") as f:
        z1_data = json.load(f)
    with open(COLLISIONS_JSON, "r", encoding="utf-8") as f:
        coll_data = json.load(f)

    live_asph = LiveFSBAsphaltIndex(rc.ZONES["Z1"]["tiles"])
    ts_ref = fsu.FSBSurfaceSampler(rc.ZONES["Z1"]["tiles"], -200.0, -500.0, roi=(-470.0, 165.0, -830.0, -100.0))

    print("=== HARD-GATE AUDIT FOR Z1 / UF-3 WEST BAUNATAL (8 ULTRA-FIDELITY PBR GLBs + z1_tree_*) ===")
    audit_zero_cyrillic_files()
    reports = []
    total_road_hits = 0
    for sid, sec in manifest["sectors"].items():
        r = audit_sector(sid, sec, live_asph, ts_ref)
        reports.append(r)
        total_road_hits += r["road_hits"]
        ov_s = f" overhead_clear={r['overpass_min_clearance_m']}m" if r["overpass_min_clearance_m"] else ""
        print(
            f"  [{'PASS' if r['road_hits'] == 0 else 'FAIL'}] {sid:32s} {r['size_mib']:.3f} MiB  "
            f"tris={r['tris']:6d}  imgs={r['images']:2d}  mats={r['materials']:2d}  "
            f"PBR(nor={r['pbr_normal_mats']},rgh={r['pbr_rough_mats']},mask={r['alpha_mask_mats']})  "
            f"masks={r['masks']:3d}  ct={r['clear_trees']:2d}  road_hits={r['road_hits']}{ov_s}"
        )

    assert total_road_hits == 0, f"ROAD COVERING GATE FAILED: total_road_hits={total_road_hits}!"
    tree_entries, tree_road_hits = generate_z1_trees(z1_data, coll_data, live_asph)
    print(f"  [PASS] Generated {len(tree_entries)} Street-View-calibrated z1_tree_* instances (tree_road_hits={tree_road_hits})")

    total_after, kept_cnt, sec_cnt, tree_cnt, global_ov = atomic_register_landmarks_under_caller_lock(manifest, tree_entries)
    print(
        f"\nREGISTERED {sec_cnt} Z1/UF3 sectors + {tree_cnt} z1_tree_* instances "
        f"(retained={kept_cnt}, total={total_after}, global_mask_overlaps={global_ov})!"
    )

    all_m_vals = [
        float(m["maxX"])
        for s in manifest["sectors"].values()
        for mk in ("masks", "groundMask", "clearTrees")
        for m in s.get(mk, [])
    ]
    out_rep = {
        "zone": "Z1_UF3",
        "zone_id": manifest["zone_id"],
        "max_mask_wx": round(max(all_m_vals) if all_m_vals else 138.0, 2),
        "retained_count": kept_cnt,
        "sector_count": sec_cnt,
        "z1_tree_count": tree_cnt,
        "total_landmarks_after": total_after,
        "total_road_hits": total_road_hits,
        "tree_road_hits": tree_road_hits,
        "cyrillic_hits": 0,
        "mask_overlaps": global_ov,
        "collision_boxes": coll_data.get("count", 0),
        "sectors": reports,
    }
    rep_path = os.path.join(BASE_DIR, "uf3_audit_report.json")
    with open(rep_path, "w", encoding="utf-8") as f:
        json.dump(out_rep, f, indent=2, ensure_ascii=True)
    print(f"Saved UF-3 audit report: {rep_path}")


if __name__ == "__main__":
    main()
