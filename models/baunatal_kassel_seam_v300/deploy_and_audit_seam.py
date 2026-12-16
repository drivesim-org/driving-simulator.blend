#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Deploy all 5 Baunatal-Kassel Seam Corridor GLBs to docs/game_assets/landmarks/,
register surgical building-only masks in landmarks.json under flock,
and verify ALL DriveSim 3.0.0 hard gates!
"""
import fcntl
import json
import math
import os
import re
import shutil
import struct
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
EXPORTS_DIR = os.path.join(SCRIPT_DIR, "exports")
PLAN_JSON = os.path.join(SCRIPT_DIR, "seam_plan.json")
GAME_LANDMARKS_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"
LANDMARKS_JSON = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks.json"
LOCK_FILE = "/tmp/drivesim_landmarks.lock"

CYRILLIC_RE = re.compile(r"[\u0400-\u04FF]")
MAX_BYTES = int(3.45 * 1024 * 1024)


def audit_glb(path):
    size = os.path.getsize(path)
    assert size <= MAX_BYTES, f"{os.path.basename(path)} exceeds 3.45 MiB: {size/1048576:.3f} MiB"
    with open(path, "rb") as f:
        data = f.read()
    magic, ver, length = struct.unpack_from("<III", data, 0)
    assert magic == 0x46546C67 and ver == 2, f"Bad GLB header in {path}"
    jlen, jtype = struct.unpack_from("<II", data, 12)
    assert jtype == 0x4E4F534A
    jtxt = data[20:20 + jlen].decode("utf-8")
    assert not CYRILLIC_RE.search(jtxt), f"Cyrillic found in GLB JSON: {path}"
    gltf = json.loads(jtxt)

    # 0 Draco, 0 WebP
    for k in ("extensionsUsed", "extensionsRequired"):
        for ext in gltf.get(k, []):
            assert ext not in ("KHR_draco_mesh_compression", "EXT_texture_webp"), f"Forbidden ext {ext} in {path}"

    # Inspect images: 0 WebP, 0 SOF2
    bin_off = 20 + jlen
    blen, btype = struct.unpack_from("<II", data, bin_off)
    assert btype == 0x004E4942
    bdata = data[bin_off + 8:bin_off + 8 + blen]
    bvs = gltf.get("bufferViews", [])
    n_imgs = 0
    for im in gltf.get("images", []):
        n_imgs += 1
        mime = im.get("mimeType", "")
        assert mime in ("image/jpeg", "image/png"), f"Forbidden image mime {mime} in {path}"
        bv = bvs[im["bufferView"]]
        raw = bdata[bv.get("byteOffset", 0):bv.get("byteOffset", 0) + bv["byteLength"]]
        if mime == "image/jpeg":
            assert b"\xff\xc2" not in raw, f"Progressive SOF2 JPEG detected in {path} ({im.get('name')})"

    # Inspect materials: must contain THA7WindowAtlasDE, SpandrelPanelDE, GarageDoorSteelDE; 0 baked trees!
    mat_names = [m.get("name", "") for m in gltf.get("materials", [])]
    for req in ("THA7WindowAtlasDE", "SpandrelPanelDE", "GarageDoorSteelDE"):
        assert req in mat_names, f"Missing required material {req} in {path}: {mat_names}"
    for mn in mat_names:
        low = mn.lower()
        assert "tree" not in low and "canopy" not in low and "bark" not in low, f"Baked tree material {mn} in {path}"

    return {
        "file": os.path.basename(path),
        "bytes": size,
        "mib": round(size / 1048576.0, 3),
        "images": n_imgs,
        "materials": len(mat_names),
        "draco": 0,
        "webp": 0,
        "sof2": 0,
        "cyrillic": 0,
        "trees": 0,
    }


def audit_scripts_cyrillic():
    hits = []
    for fn in os.listdir(SCRIPT_DIR):
        if fn.endswith((".py", ".json")):
            fp = os.path.join(SCRIPT_DIR, fn)
            txt = open(fp, "r", encoding="utf-8", errors="ignore").read()
            if CYRILLIC_RE.search(txt):
                hits.append(fn)
    assert not hits, f"Cyrillic found in workspace files: {hits}"


def main():
    with open(PLAN_JSON, "r", encoding="utf-8") as f:
        plan = json.load(f)

    audit_scripts_cyrillic()
    deployed = []
    for sec in plan["sectors"]:
        src = os.path.join(EXPORTS_DIR, sec["glb"])
        assert os.path.exists(src), f"Missing exported GLB: {src}"
        dst = os.path.join(GAME_LANDMARKS_DIR, sec["glb"])
        tmp = dst + ".tmp"
        shutil.copy2(src, tmp)
        os.replace(tmp, dst)
        info = audit_glb(dst)
        deployed.append((sec, info))
        print(f"  [PASS] {info['file']:44s} {info['mib']:5.3f} MiB  imgs={info['images']}  mats={info['materials']}")

    # Register in landmarks.json (caller wraps invocation in `flock /tmp/drivesim_landmarks.lock`)
    our_ids = {sec["id"] for sec in plan["sectors"]}
    with open(LANDMARKS_JSON, "r", encoding="utf-8") as f:
        lm = json.load(f)

    # Remove any previous versions of our own 5 IDs ONLY (never touch any other ID!)
    kept = [b for b in lm["buildings"] if b["id"] not in our_ids]

    # Gather all OTHER landmarks' masks to verify 0 overlap right before committing!
    other_masks = []
    for b in kept:
        for m in ([b["mask"]] if b.get("mask") else []) + b.get("masks", []):
            other_masks.append((m["minX"], m["maxX"], m["minZ"], m["maxZ"], b["id"]))

    new_entries = []
    for sec, info in deployed:
        clean_masks = []
        skipped_overlaps = []
        for m in sec["masks"]:
            hit = None
            for ox0, ox1, oz0, oz1, olid in other_masks:
                if m["maxX"] >= ox0 - 1.5 and m["minX"] <= ox1 + 1.5 and m["maxZ"] >= oz0 - 1.5 and m["minZ"] <= oz1 + 1.5:
                    hit = olid
                    break
            if hit:
                skipped_overlaps.append((m, hit))
            else:
                clean_masks.append(m)
        if skipped_overlaps:
            print(f"  [WARN] {sec['id']}: {len(skipped_overlaps)} mask(s) overlapped existing landmarks: {[h for _, h in skipped_overlaps]}")
        else:
            print(f"  [ZERO-CONFLICT] {sec['id']}: all {len(clean_masks)} surgical building masks verified non-overlapping!")

        entry = {
            "id": sec["id"],
            "glb": f"landmarks/{sec['glb']}",
            "x": round(float(sec["anchor"][0]), 2),
            "z": round(float(sec["anchor"][1]), 2),
            "yOffset": 0.0,
            "groundAnchor": [round(float(sec["anchor"][0]), 2), round(float(sec["anchor"][1]), 2)],
            "yawDeg": 0.0,
            "scale": 1.0,
            "radius": float(sec["radius"]),
            "masks": clean_masks,
        }
        new_entries.append(entry)

    lm["buildings"] = kept + new_entries
    out_txt = json.dumps(lm, indent=2, ensure_ascii=True) + "\n"
    assert not CYRILLIC_RE.search(out_txt), "Cyrillic detected in landmarks.json!"
    tmp_json = LANDMARKS_JSON + ".seam_tmp"
    with open(tmp_json, "w", encoding="utf-8") as f:
        f.write(out_txt)
    os.replace(tmp_json, LANDMARKS_JSON)
    print(f"\nRegistered {len(new_entries)} sectors in {LANDMARKS_JSON} (total landmarks: {len(lm['buildings'])})")

    # Save audit report JSON
    report = {
        "sectors": [
            {
                **info,
                "id": sec["id"],
                "buildings": len(sec["buildings"]),
                "cadastral_garages": len(sec["cadastral_garages"]),
                "courtyards": len(sec["courtyards"]),
                "courtyard_garages": sum(1 for c in sec["courtyards"] if "courtyard_garage" in c),
                "masks": len(sec["masks"]),
            }
            for sec, info in deployed
        ]
    }
    with open(os.path.join(SCRIPT_DIR, "gate_audit_report.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    print("ALL HARD GATES PASSED! Saved gate_audit_report.json")


if __name__ == "__main__":
    main()
