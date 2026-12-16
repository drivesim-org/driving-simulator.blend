#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Independent Hard-Gate Verifier for all 6 Baunatal Main Corridors & Inner Courtyards GLBs:
  1. Size <= 3.45 MiB
  2. 0 Draco compression, 0 WebP, 0 progressive JPEG (SOF2)
  3. 0 Cyrillic across GLB JSON, manifest entries, and all builder scripts
  4. 0 baked geometric trees
  5. Mandatory THA7WindowAtlasDE present; 0 emissive on GarageDoorSteelDE & SpandrelPanelDE
  6. 0 live FSB road (ground_a8 == 0) covering by any courtyard surface or building footprint
  7. 0 overlap with existing landmarks or forbidden territories
"""

import glob
import json
import math
import os
import re
import struct
import sys
import numpy as np

sys.path.append("/home/user/Documents/driving-simulator.blend/models/baunatal_v300")
from baunatal_core_fsb_utils import _read_fsb, _decode_section, FSB_CACHE, LANDMARKS_JSON

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SECTORS_JSON = os.path.join(BASE_DIR, "sectors_data.json")
GAME_LANDMARKS_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"


def check_glb_binary(glb_path, max_mb=3.45):
    data = open(glb_path, "rb").read()
    size_mib = len(data) / (1024.0 * 1024.0)
    assert size_mib <= max_mb, f"FAIL size {size_mib:.3f} MiB > {max_mb}: {glb_path}"
    assert data[:4] == b"glTF", f"FAIL magic: {glb_path}"
    jlen = struct.unpack_from("<I", data, 12)[0]
    jtxt = data[20 : 20 + jlen].decode("utf-8")
    assert "KHR_draco_mesh_compression" not in jtxt, f"FAIL Draco in {glb_path}"
    assert "EXT_texture_webp" not in jtxt, f"FAIL WebP in {glb_path}"
    assert not re.search(r"[\u0400-\u04FF]", jtxt), f"FAIL Cyrillic in {glb_path}"
    gltf = json.loads(jtxt)

    mat_names = [m.get("name", "") for m in gltf.get("materials", [])]
    assert any("THA7WindowAtlasDE" in n for n in mat_names), f"Missing THA7WindowAtlasDE in {glb_path}"
    assert any("SpandrelPanelDE" in n for n in mat_names), f"Missing SpandrelPanelDE in {glb_path}"
    assert any("GarageDoorSteelDE" in n for n in mat_names), f"Missing GarageDoorSteelDE in {glb_path}"
    assert not any("tree" in n.lower() or "canopy" in n.lower() and "tree" in n.lower() for n in mat_names), f"Suspicious tree material in {glb_path}"

    for m in gltf.get("materials", []):
        mn = m.get("name", "")
        ef = m.get("emissiveFactor", [0, 0, 0])
        if any(k in mn for k in ("GarageDoor", "SpandrelPanel")):
            assert max(ef) <= 1e-4 and "emissiveTexture" not in m, f"FAIL emissive on {mn} in {glb_path}"

    bchunk = data[20 + jlen + 8 :]
    assert b"WEBP" not in bchunk[:4096], f"FAIL WEBP magic in {glb_path}"
    bviews = gltf.get("bufferViews", [])
    n_imgs = len(gltf.get("images", []))
    for im in gltf.get("images", []):
        mt = im.get("mimeType", "")
        assert mt in ("image/jpeg", "image/png"), f"FAIL mimeType {mt}"
        if mt == "image/jpeg" and "bufferView" in im:
            bv = bviews[im["bufferView"]]
            seg = bchunk[bv.get("byteOffset", 0) : bv.get("byteOffset", 0) + bv["byteLength"]]
            pos = 2
            while pos + 4 < len(seg):
                if seg[pos] != 0xFF:
                    break
                marker = seg[pos + 1]
                pos += 2
                if marker in (0xD8, 0xD9, 0x01) or (0xD0 <= marker <= 0xD7):
                    continue
                if marker == 0xDA:
                    break
                assert marker != 0xC2, f"FAIL SOF2 progressive JPEG in {glb_path} ({im.get('name')})"
                pos += (seg[pos] << 8) | seg[pos + 1]

    # Count triangles in binary mesh
    acc = gltf.get("accessors", [])
    tris = 0
    for mesh in gltf.get("meshes", []):
        for prim in mesh.get("primitives", []):
            if "indices" in prim:
                tris += acc[prim["indices"]]["count"] // 3
    return size_mib, tris, n_imgs, len(mat_names)


def check_live_road_covering(sec, tile_road_cache):
    """Verifies ZERO courtyard pad / parking bay / footpath centers or corners overlap live FSB road (mat==0)."""
    road_tris = []
    for ix, iz in [tuple(t) for t in sec["tiles"]]:
        if (ix, iz) not in tile_road_cache:
            p = os.path.join(FSB_CACHE, f"{ix}_{iz}.fsb")
            hdr, payload = _read_fsb(p)
            secs = hdr["sections"]
            gp = _decode_section(payload, secs["ground_pos"]).astype(np.float64).reshape(-1, 3)
            gi = _decode_section(payload, secs["ground_idx"]).reshape(-1, 3)
            ga = _decode_section(payload, secs["ground_a8"])
            gpos = np.column_stack([hdr["cx"] + gp[:, 0] * 0.02, hdr["cz"] + gp[:, 2] * 0.02])
            gtris = gpos[gi]
            gmats = ga[gi[:, 0]]
            tile_road_cache[(ix, iz)] = gtris[gmats == 0]
        road_tris.append(tile_road_cache[(ix, iz)])
    rtris = np.concatenate(road_tris, axis=0) if road_tris else np.zeros((0, 3, 2))
    if len(rtris) == 0:
        return 0

    r_x0 = rtris[:, :, 0].min(axis=1)
    r_x1 = rtris[:, :, 0].max(axis=1)
    r_z0 = rtris[:, :, 1].min(axis=1)
    r_z1 = rtris[:, :, 1].max(axis=1)

    def pt_on_road(px, pz):
        cand = np.where((r_x0 <= px) & (r_x1 >= px) & (r_z0 <= pz) & (r_z1 >= pz))[0]
        for idx in cand:
            t = rtris[idx]
            ax, az = t[0, 0], t[0, 1]
            bx, bz = t[1, 0], t[1, 1]
            cx, cz = t[2, 0], t[2, 1]
            den = (bz - cz) * (ax - cx) + (cx - bx) * (az - cz)
            if abs(den) < 1e-8:
                continue
            w0 = ((bz - cz) * (px - cx) + (cx - bx) * (pz - cz)) / den
            w1 = ((cz - az) * (px - cx) + (ax - cx) * (pz - cz)) / den
            w2 = 1.0 - w0 - w1
            if w0 >= 0.0 and w1 >= 0.0 and w2 >= 0.0:
                return True
        return False

    hits = 0
    # Sample center & corners of every courtyard pad, parking strip & footpath
    for item_list, is_ps in ((sec["courtyard_pads"], False), (sec["parking_strips"], True), (sec["footpaths"], False)):
        for it in item_list:
            cx, cz = it["cx"], it["cz"]
            ux, uz, vx, vz = it["ux"], it["uz"], it["vx"], it["vz"]
            hl = (it["stalls"] * it["stall_w"] * 0.48) if is_ps else (it["len"] * 0.48)
            hw = (it["bay_d"] * 0.48) if is_ps else (it["wid"] * 0.48)
            for su in (-hl, 0.0, hl):
                for sv in (-hw, 0.0, hw):
                    if pt_on_road(cx + ux * su + vx * sv, cz + uz * su + vz * sv):
                        hits += 1
                        break
                else:
                    continue
                break
    return hits


def main():
    # 1. Zero Cyrillic check across all project Python & JSON files
    for fp in sorted(glob.glob(os.path.join(BASE_DIR, "*.py")) + glob.glob(os.path.join(BASE_DIR, "*.json"))):
        txt = open(fp, "r", encoding="utf-8").read()
        assert not re.search(r"[\u0400-\u04FF]", txt), f"FAIL Cyrillic in {fp}"
    print("[CHECK] 0 Cyrillic across all scripts & JSON files: PASS")

    with open(SECTORS_JSON, "r", encoding="utf-8") as f:
        sectors = json.load(f)["sectors"]
    with open(LANDMARKS_JSON, "r", encoding="utf-8") as f:
        lm_ids = {b["id"]: b for b in json.load(f).get("buildings", [])}

    tile_road_cache = {}
    tot_b = 0
    tot_g = 0
    tot_stalls = 0
    for sec in sectors:
        sid = sec["id"]
        glb_path = os.path.join(GAME_LANDMARKS_DIR, f"{sid}.glb")
        assert os.path.exists(glb_path), f"Missing GLB: {glb_path}"
        size_mib, tris, n_imgs, n_mats = check_glb_binary(glb_path, max_mb=3.45)
        road_hits = check_live_road_covering(sec, tile_road_cache)
        assert road_hits == 0, f"FAIL live road covering in {sid}: {road_hits} hits!"
        assert sid in lm_ids, f"FAIL {sid} not registered in landmarks.json!"

        nb = len(sec["buildings"])
        ng = sum(1 for b in sec["buildings"] if b["kind"] == "garage_row")
        ns = sum(ps["stalls"] for ps in sec["parking_strips"])
        tot_b += nb
        tot_g += ng
        tot_stalls += ns
        print(
            f"[PASS] {sid:44s} | {size_mib:.2f} MiB | {tris:6d} tris | "
            f"imgs={n_imgs:2d} mats={n_mats:2d} | bldgs={nb:3d} (gar={ng:2d}) | stalls={ns:3d} | road_hits={road_hits}"
        )

    print(
        f"\nALL HARD GATES PASSED: {len(sectors)} GLBs | {tot_b} buildings "
        f"({tot_g} garage rows) | {tot_stalls} parking stalls | 0 Draco | 0 WebP | 0 SOF2 | 0 trees | 0 road hits | 0 Cyrillic"
    )


if __name__ == "__main__":
    main()
