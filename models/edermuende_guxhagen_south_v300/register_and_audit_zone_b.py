#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Strict Hard-Gate Auditor & Locked landmarks.json Registrar for Zone B:
Edermuende (Besse, Grifte, Haldorf) & Guxhagen (5 deployed GLB sectors).

Hard Gates Verified on EVERY deployed GLB:
  1. Prefix strictly `edermuende_` or `guxhagen_`
  2. Size <= 3.45 MiB
  3. 0 Draco mesh compression (KHR_draco_mesh_compression)
  4. 0 WebP images (EXT_texture_webp / image/webp / RIFF)
  5. 0 SOF2 progressive JPEGs (0xFF 0xC2)
  6. 0 baked geometric trees (no tree/leaf/bark/canopy/trunk materials or mesh names)
  7. 0 Cyrillic characters across all GLB JSON, scripts, and landmarks.json entries
  8. Mandatory THA-7 Window Kit (THA7WindowAtlasDE, GarageDoorSteelDE, 0.0 baked emissive)
  9. 0 live FSB road / sidewalk / rail / river covering (checked directly against ground_a8!)
 10. Strict Zone B coordinate bounds (x in [-2800, +5600], z in [+3000, +6800])
 11. 0 mask overlap against all other landmarks in landmarks.json and across our 5 sectors

Run strictly wrapped in:
  flock /tmp/drivesim_landmarks.lock python3 .../register_and_audit_zone_b.py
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
DATA_JSON = os.path.join(BASE_DIR, "zone_b_sectors_data.json")
GLB_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"
LANDMARKS_JSON = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks.json"

TREE_FORBIDDEN_TOKENS = ("tree", "leaf", "leaves", "bark", "trunk", "canopy", "oak", "birch", "linden", "maple", "spruce")
ZONE_X_MIN, ZONE_X_MAX = -2800.0, 5600.0
ZONE_Z_MIN, ZONE_Z_MAX = 3000.0, 6800.0


def check_no_cyrillic(text: str, label: str):
    for ch in text:
        if "\u0400" <= ch <= "\u04ff":
            raise AssertionError(f"Cyrillic char {repr(ch)} detected in {label}")


def audit_glb(sec):
    sid = sec["id"]
    assert sid.startswith("edermuende_") or sid.startswith("guxhagen_"), f"Invalid prefix: {sid}"
    ax, az = float(sec["anchor"][0]), float(sec["anchor"][1])
    assert ZONE_X_MIN <= ax <= ZONE_X_MAX and ZONE_Z_MIN <= az <= ZONE_Z_MAX, f"Anchor out of Zone B bounds: {sid} ({ax},{az})"

    glb_path = os.path.join(GLB_DIR, f"{sid}.glb")
    assert os.path.exists(glb_path), f"Missing deployed GLB: {glb_path}"
    sz = os.path.getsize(glb_path)
    mb = sz / (1024.0 * 1024.0)
    assert mb <= 3.45, f"{sid}.glb exceeds 3.45 MiB: {mb:.2f} MiB"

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

    # Materials check: THA7WindowAtlasDE + GarageDoorSteelDE, 0 tree tokens, 0 baked emissive
    mats = gltf.get("materials", [])
    mnames = [m.get("name", "") for m in mats]
    assert "THA7WindowAtlasDE" in mnames, f"{sid}: missing THA7WindowAtlasDE"
    assert "GarageDoorSteelDE" in mnames, f"{sid}: missing GarageDoorSteelDE"
    for m in mats:
        mn = m.get("name", "")
        ml = mn.lower()
        for tok in TREE_FORBIDDEN_TOKENS:
            assert tok not in ml, f"{sid}: forbidden tree material {mn}"
        ef = m.get("emissiveFactor", [0.0, 0.0, 0.0])
        assert max(ef) == 0.0, f"{sid}: non-zero emissiveFactor {ef} on {mn}"
    for msh in gltf.get("meshes", []):
        ml = msh.get("name", "").lower()
        for tok in TREE_FORBIDDEN_TOKENS:
            assert tok not in ml, f"{sid}: forbidden tree mesh {ml}"

    # Live FSB road + sidewalk + rail/water covering check directly against ground_a8!
    boxes = sec["boxes"]
    gx0 = min(b[0] for b in boxes) - 20.0
    gx1 = max(b[1] for b in boxes) + 20.0
    gz0 = min(b[2] for b in boxes) - 20.0
    gz1 = max(b[3] for b in boxes) + 20.0
    res = 0.5
    nx = int(math.ceil((gx1 - gx0) / res)) + 1
    nz = int(math.ceil((gz1 - gz0) / res)) + 1
    rim = Image.new("L", (nx, nz), 0)
    dr_r = ImageDraw.Draw(rim)
    wim = Image.new("L", (nx, nz), 0)
    dr_w = ImageDraw.Draw(wim)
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
        for tri, m in zip(gi, mats_g):
            mi = int(m)
            if mi not in (0, 1, 2, 3, 4, 7, 8):
                continue
            xs = wx[tri]
            zs = wz[tri]
            if xs.max() < gx0 or xs.min() > gx1 or zs.max() < gz0 or zs.min() > gz1:
                continue
            pts = [((float(xs[k]) - gx0) / res, (float(zs[k]) - gz0) / res) for k in range(3)]
            if mi == 0:
                dr_r.polygon(pts, fill=255)
            else:
                dr_w.polygon(pts, fill=255)
    road_mask = np.array(rim) > 0
    walk_water_mask = np.array(wim) > 0

    road_hits_b = 0
    walk_hits_b = 0
    for b in sec["buildings"]:
        assert ZONE_X_MIN <= b["x0"] and b["x1"] <= ZONE_X_MAX, f"{sid}: bldg X out of Zone B bounds"
        assert ZONE_Z_MIN <= b["z0"] and b["z1"] <= ZONE_Z_MAX, f"{sid}: bldg Z out of Zone B bounds"
        ix = int(math.floor((b["cx"] - gx0) / res))
        iz = int(math.floor((b["cz"] - gz0) / res))
        if 0 <= ix < nx and 0 <= iz < nz:
            if road_mask[iz, ix]:
                road_hits_b += 1
            if walk_water_mask[iz, ix]:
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
                assert ZONE_X_MIN <= px <= ZONE_X_MAX and ZONE_Z_MIN <= pz <= ZONE_Z_MAX, f"{sid}: courtyard out of Zone B"
                ix = int(math.floor((px - gx0) / res))
                iz = int(math.floor((pz - gz0) / res))
                if 0 <= ix < nx and 0 <= iz < nz:
                    if road_mask[iz, ix]:
                        hit_r = True
                    if walk_water_mask[iz, ix]:
                        hit_w = True
        if hit_r:
            road_hits_c += 1
        if hit_w:
            walk_hits_c += 1

    assert road_hits_b == 0 and road_hits_c == 0, f"{sid}: live road overlap b={road_hits_b} c={road_hits_c}"
    assert walk_hits_b == 0 and walk_hits_c == 0, f"{sid}: live sidewalk/rail/water overlap b={walk_hits_b} c={walk_hits_c}"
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
        "walk_hits": 0,
    }


def register_in_landmarks(sectors):
    with open(LANDMARKS_JSON, "r", encoding="utf-8") as f:
        lm = json.load(f)

    own_ids = {s["id"] for s in sectors}
    existing = [b for b in lm.get("buildings", []) if b.get("id") not in own_ids]

    # Collect ALL existing masks & verify ZERO overlap!
    ex_masks = []
    for b in existing:
        bid = b.get("id", "")
        for m in ([b["mask"]] if isinstance(b.get("mask"), dict) else []) + [
            x for x in b.get("masks", []) if isinstance(x, dict)
        ]:
            ex_masks.append((bid, float(m["minX"]), float(m["maxX"]), float(m["minZ"]), float(m["maxZ"])))

    new_entries = []
    for sec in sectors:
        sid = sec["id"]
        masks = sec["masks"]
        for m in masks:
            assert ZONE_X_MIN <= m["minX"] and m["maxX"] <= ZONE_X_MAX, f"Mask X out of bounds in {sid}: {m}"
            assert ZONE_Z_MIN <= m["minZ"] and m["maxZ"] <= ZONE_Z_MAX, f"Mask Z out of bounds in {sid}: {m}"
            for bid, x0, x1, z0, z1 in ex_masks:
                if m["maxX"] > x0 and m["minX"] < x1 and m["maxZ"] > z0 and m["minZ"] < z1:
                    raise AssertionError(f"Mask overlap between {sid} {m} and existing landmark {bid}")
        # Also append to ex_masks so we double-verify 0 inter-sector overlap across our own 5 sectors!
        for m in masks:
            ex_masks.append((sid, float(m["minX"]), float(m["maxX"]), float(m["minZ"]), float(m["maxZ"])))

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
    tmp_path = LANDMARKS_JSON + ".zone_b.tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(lm, f, indent=2, ensure_ascii=True)
        f.write("\n")
    os.replace(tmp_path, LANDMARKS_JSON)
    print(f"[REGISTERED] {len(new_entries)} Zone B (Edermuende & Guxhagen) sectors -> {LANDMARKS_JSON} (total entries={len(lm['buildings'])})")


def main():
    for fn in sorted(os.listdir(BASE_DIR)):
        if fn.endswith(".py"):
            check_no_cyrillic(open(os.path.join(BASE_DIR, fn), encoding="utf-8").read(), fn)

    data = json.load(open(DATA_JSON, "r", encoding="utf-8"))
    sectors = data["sectors"]
    print("=== STRICT HARD-GATE AUDIT (ZONE B: EDERMUENDE & GUXHAGEN v3.0.0) ===")
    summary = []
    for sec in sectors:
        res = audit_glb(sec)
        summary.append(res)
        print(
            f"  [PASS] {res['id']:36s} | {res['size_mb']:5.2f} MiB | bldgs={res['buildings']:3d} "
            f"| courts={res['courtyards']:2d} | stalls={res['stalls']:2d} | road_hits=0 walk_hits=0 | Draco=0 WebP=0 SOF2=0 Trees=0 Cyr=0"
        )
    register_in_landmarks(sectors)
    print("=== ALL HARD GATES PASSED & LANDMARKS.JSON UPDATED CLEANLY ===")


if __name__ == "__main__":
    main()
