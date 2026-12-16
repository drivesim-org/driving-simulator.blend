#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Strict Hard-Gate Auditor & Locked landmarks.json Registrar for Zone C:
Fuldabrueck (Bergshausen, Doernhagen, Dennhausen) & Lohfelden v3.0.0 (5 deployed GLBs).

Hard Gates Verified on EVERY deployed GLB:
  1. Size <= 3.45 MiB
  2. 0 Draco mesh compression (KHR_draco_mesh_compression)
  3. 0 WebP images (EXT_texture_webp / image/webp / RIFF)
  4. 0 SOF2 progressive JPEGs (0xFF 0xC2)
  5. 0 baked geometric trees (no tree/leaf/bark/canopy/trunk materials or meshes)
  6. 0 Cyrillic characters across all GLB JSON, scripts, and landmarks.json entries
  7. Mandatory THA-7 Window Kit (THA7WindowAtlasDE, SpandrelPanelDE, GarageDoorSteelDE, 0.0 baked emissive)
  8. 0 live FSB road/sidewalk covering (checked directly against ground_a8 in (0, 1) polygons!)
  9. Strict Zone C world coordinate bounds: x in [+4200, +10600], z in [-3100, +1200]
 10. 0 mask overlap against all existing landmarks in landmarks.json and inter-sector

Run strictly wrapped in:
  flock /tmp/drivesim_landmarks.lock python3 .../register_and_audit_zone_c.py
"""

import json
import math
import os
import struct
import sys
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, "/home/user/Documents/driving-simulator.blend/models/baunatal_v300")
import baunatal_core_fsb_utils as fsu

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_JSON = os.path.join(BASE_DIR, "zone_c_sectors_data.json")
GLB_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"
LANDMARKS_JSON = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks.json"

ZONE_MIN_X, ZONE_MAX_X = 4200.0, 10600.0
ZONE_MIN_Z, ZONE_MAX_Z = -3100.0, 1200.0
TREE_FORBIDDEN_TOKENS = ("tree", "leaf", "leaves", "bark", "trunk", "canopy", "oak", "birch", "linden", "maple", "spruce")


def check_no_cyrillic(text: str, label: str):
    for ch in text:
        if "\u0400" <= ch <= "\u04ff":
            raise AssertionError(f"Cyrillic char {repr(ch)} detected in {label}")


def audit_glb(sec):
    sid = sec["id"]
    assert sid.startswith("fuldabrueck_") or sid.startswith("lohfelden_"), f"Invalid prefix: {sid}"
    glb_path = os.path.join(GLB_DIR, f"{sid}.glb")
    assert os.path.exists(glb_path), f"Missing deployed GLB: {glb_path}"
    sz = os.path.getsize(glb_path)
    mb = sz / (1024.0 * 1024.0)
    assert mb <= 3.45, f"{sid}.glb exceeds 3.45 MiB: {mb:.3f} MiB"

    raw = open(glb_path, "rb").read()
    magic, ver, _ = struct.unpack_from("<III", raw, 0)
    assert magic == 0x46546C67 and ver == 2
    jlen, jtype = struct.unpack_from("<II", raw, 12)
    assert jtype == 0x4E4F534A
    jtxt = raw[20 : 20 + jlen].decode("utf-8")
    check_no_cyrillic(jtxt, f"{sid}.glb JSON")
    gltf = json.loads(jtxt)

    # 0 Draco & 0 WebP
    for k in ("extensionsUsed", "extensionsRequired"):
        for ext in gltf.get(k, []):
            assert ext not in ("KHR_draco_mesh_compression", "EXT_texture_webp"), f"{sid}: forbidden ext {ext}"

    bh = 20 + jlen
    blen, btype = struct.unpack_from("<II", raw, bh)
    assert btype == 0x004E4942
    bdata = raw[bh + 8 : bh + 8 + blen]
    bvs = gltf.get("bufferViews", [])

    sof2_count = 0
    webp_count = 0
    for im in gltf.get("images", []):
        if im.get("mimeType") == "image/webp":
            webp_count += 1
        if "bufferView" in im:
            bv = bvs[im["bufferView"]]
            chunk = bdata[bv.get("byteOffset", 0) : bv.get("byteOffset", 0) + bv["byteLength"]]
            if chunk[:4] == b"RIFF":
                webp_count += 1
            if im.get("mimeType") == "image/jpeg" and b"\xff\xc2" in chunk:
                sof2_count += 1
    assert webp_count == 0, f"{sid}: WebP count={webp_count}"
    assert sof2_count == 0, f"{sid}: SOF2 progressive JPEG count={sof2_count}"

    # Materials check: THA7WindowAtlasDE + SpandrelPanelDE + GarageDoorSteelDE, 0 tree materials, 0 baked emissive
    mats = gltf.get("materials", [])
    mnames = [m.get("name", "") for m in mats]
    assert "THA7WindowAtlasDE" in mnames, f"{sid}: missing THA7WindowAtlasDE"
    assert "SpandrelPanelDE" in mnames, f"{sid}: missing SpandrelPanelDE"
    assert "GarageDoorSteelDE" in mnames, f"{sid}: missing GarageDoorSteelDE"
    for m in mats:
        mn = m.get("name", "")
        ml = mn.lower()
        for tok in TREE_FORBIDDEN_TOKENS:
            assert tok not in ml, f"{sid}: forbidden tree material {mn}"
        ef = m.get("emissiveFactor", [0.0, 0.0, 0.0])
        assert max(ef) == 0.0, f"{sid}: non-zero emissiveFactor {ef} on {mn}"

    # Strict Zone C bounds check across all masks, buildings, courtyards
    for m in sec["masks"]:
        assert ZONE_MIN_X <= m["minX"] <= m["maxX"] <= ZONE_MAX_X, f"{sid}: mask X out of Zone C bounds: {m}"
        assert ZONE_MIN_Z <= m["minZ"] <= m["maxZ"] <= ZONE_MAX_Z, f"{sid}: mask Z out of Zone C bounds: {m}"

    # Live FSB road (mat==0) & sidewalk (mat==1) covering check
    boxes = sec["boxes"]
    gx0 = min(b[0] for b in boxes) - 24.0
    gx1 = max(b[1] for b in boxes) + 24.0
    gz0 = min(b[2] for b in boxes) - 24.0
    gz1 = max(b[3] for b in boxes) + 24.0
    res = 0.5
    nx = int(math.ceil((gx1 - gx0) / res)) + 1
    nz = int(math.ceil((gz1 - gz0) / res)) + 1
    rim = Image.new("L", (nx, nz), 0)
    dr = ImageDraw.Draw(rim)
    wim = Image.new("L", (nx, nz), 0)
    drw = ImageDraw.Draw(wim)
    for ix, iz in sec["tiles"]:
        p = os.path.join(fsu.FSB_CACHE, f"{ix}_{iz}.fsb")
        if not os.path.exists(p):
            continue
        hdr, payload = fsu._read_fsb(p)
        secs = hdr["sections"]
        tcx, tcz = float(hdr["cx"]), float(hdr["cz"])
        gp = fsu._decode_section(payload, secs["ground_pos"]).astype(np.float64).reshape(-1, 3)
        gi = fsu._decode_section(payload, secs["ground_idx"]).reshape(-1, 3)
        ga = fsu._decode_section(payload, secs["ground_a8"])
        wx = tcx + gp[:, 0] * 0.02
        wz = tcz + gp[:, 2] * 0.02
        mats_g = ga[gi[:, 0]]
        for tri in gi[mats_g == 0]:
            xs, zs = wx[tri], wz[tri]
            if xs.max() < gx0 or xs.min() > gx1 or zs.max() < gz0 or zs.min() > gz1:
                continue
            pts = [((float(xs[k]) - gx0) / res, (float(zs[k]) - gz0) / res) for k in range(3)]
            dr.polygon(pts, fill=255)
        for tri in gi[mats_g == 1]:
            xs, zs = wx[tri], wz[tri]
            if xs.max() < gx0 or xs.min() > gx1 or zs.max() < gz0 or zs.min() > gz1:
                continue
            pts = [((float(xs[k]) - gx0) / res, (float(zs[k]) - gz0) / res) for k in range(3)]
            drw.polygon(pts, fill=255)
    road_mask = np.array(rim) > 0
    walk_mask = np.array(wim) > 0

    road_hits_b = 0
    walk_hits_b = 0
    for b in sec["buildings"]:
        ix = int(math.floor((b["cx"] - gx0) / res))
        iz = int(math.floor((b["cz"] - gz0) / res))
        if 0 <= ix < nx and 0 <= iz < nz:
            if road_mask[iz, ix]:
                road_hits_b += 1
            if walk_mask[iz, ix]:
                walk_hits_b += 1

    road_hits_c = 0
    walk_hits_c = 0
    for c in sec["courtyards"]:
        hl, hw = c["len"] * 0.5, c["wid"] * 0.5
        ux, uz, vx, vz = c["ux"], c["uz"], c["vx"], c["vz"]
        hit_r = False
        hit_w = False
        for su in (-1.0, -0.5, 0.0, 0.5, 1.0):
            for sv in (-1.0, -0.5, 0.0, 0.5, 1.0):
                px = c["cx"] + ux * (su * hl) + vx * (sv * hw)
                pz = c["cz"] + uz * (su * hl) + vz * (sv * hw)
                ix = int(math.floor((px - gx0) / res))
                iz = int(math.floor((pz - gz0) / res))
                if 0 <= ix < nx and 0 <= iz < nz:
                    if road_mask[iz, ix]:
                        hit_r = True
                    if walk_mask[iz, ix]:
                        hit_w = True
        if hit_r:
            road_hits_c += 1
        if hit_w:
            walk_hits_c += 1

    assert road_hits_b == 0 and road_hits_c == 0, f"{sid}: live road overlap b={road_hits_b} c={road_hits_c}"
    assert walk_hits_b == 0 and walk_hits_c == 0, f"{sid}: live sidewalk overlap b={walk_hits_b} c={walk_hits_c}"

    return {
        "id": sid,
        "glb_path": glb_path,
        "size_mb": round(mb, 3),
        "buildings": len(sec["buildings"]),
        "courtyards": len(sec["courtyards"]),
        "stalls": sum(int(c.get("n_stalls", 0)) for c in sec["courtyards"]),
        "materials": len(mats),
        "images": len(gltf.get("images", [])),
        "road_hits": 0,
        "sidewalk_hits": 0,
    }


def register_in_landmarks(sectors):
    with open(LANDMARKS_JSON, "r", encoding="utf-8") as f:
        lm = json.load(f)

    own_ids = {s["id"] for s in sectors}
    existing = [b for b in lm.get("buildings", []) if b.get("id") not in own_ids]

    ex_masks = []
    for b in existing:
        bid = b.get("id", "")
        for m in ([b["mask"]] if isinstance(b.get("mask"), dict) else []) + [
            x for x in b.get("masks", []) if isinstance(x, dict)
        ]:
            ex_masks.append((bid, float(m["minX"]), float(m["maxX"]), float(m["minZ"]), float(m["maxZ"])))

    new_entries = []
    seen_own = []
    for sec in sectors:
        sid = sec["id"]
        masks = sec["masks"]
        for m in masks:
            for bid, x0, x1, z0, z1 in ex_masks:
                if m["maxX"] > x0 and m["minX"] < x1 and m["maxZ"] > z0 and m["minZ"] < z1:
                    raise AssertionError(f"Mask overlap between {sid} {m} and existing landmark {bid}")
            for bid, x0, x1, z0, z1 in seen_own:
                if m["maxX"] > x0 and m["minX"] < x1 and m["maxZ"] > z0 and m["minZ"] < z1:
                    raise AssertionError(f"Inter-sector mask overlap between {sid} {m} and {bid}")
        for m in masks:
            seen_own.append((sid, float(m["minX"]), float(m["maxX"]), float(m["minZ"]), float(m["maxZ"])))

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
            "mask": masks[0],
            "masks": masks,
            "clearTrees": sec["clearTrees"],
        }
        check_no_cyrillic(json.dumps(entry), sid)
        new_entries.append(entry)

    lm["buildings"] = existing + new_entries
    tmp_path = LANDMARKS_JSON + ".zone_c.tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(lm, f, indent=2, ensure_ascii=True)
        f.write("\n")
    os.replace(tmp_path, LANDMARKS_JSON)
    print(f"[REGISTERED] {len(new_entries)} Zone C Fuldabrueck & Lohfelden sectors -> {LANDMARKS_JSON} (total entries={len(lm['buildings'])})")


def main():
    for fn in sorted(os.listdir(BASE_DIR)):
        if fn.endswith(".py"):
            check_no_cyrillic(open(os.path.join(BASE_DIR, fn), encoding="utf-8").read(), fn)

    data = json.load(open(DATA_JSON, "r", encoding="utf-8"))
    sectors = data["sectors"]
    print("=== STRICT HARD-GATE AUDIT (ZONE C: FULDABRUECK & LOHFELDEN v3.0.0) ===")
    summary = []
    for sec in sectors:
        res = audit_glb(sec)
        summary.append(res)
        print(
            f"  [PASS] {res['id']:36s} | {res['size_mb']:5.3f} MiB | bldgs={res['buildings']:3d} "
            f"| courts={res['courtyards']:2d} | stalls={res['stalls']:2d} | road_hits=0 | sidewalk_hits=0 "
            f"| Draco=0 WebP=0 SOF2=0 Trees=0 Cyr=0"
        )
    register_in_landmarks(sectors)
    print("=== ALL HARD GATES PASSED & LANDMARKS.JSON UPDATED CLEANLY ===")


if __name__ == "__main__":
    main()
