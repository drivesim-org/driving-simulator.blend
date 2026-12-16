#!/usr/bin/env python3
"""
Atomically register Wave 93 (4 modular landmarks) in docs/game_assets/landmarks.json under flock
and run comprehensive schema, overlap, binary GLB, and Cyrillic audits.
"""
import os
import re
import json
import struct

LANDMARKS_PATH = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks.json"
GLB_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"
WAVE93_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave93_v300"

WAVE93_ENTRIES = [
    {
        "id": "felsberg_wolfershausen_wehrkirche",
        "name": "Felsberg-Wolfershausen - 12th-c./1484 Ev. Wehrkirche (4-Dormer Slate Tower) & Edertal Village",
        "glb": "landmarks/felsberg_wolfershausen_wehrkirche.glb",
        "x": 3078.9,
        "z": 7840.5,
        "yOffset": 0.0,
        "yawDeg": 0.0,
        "rotY": 0.0,
        "scale": 1.0,
        "groundAnchor": [3078.9, 7840.5],
        "radius": 2000,
        "mask": {"minX": 2920.0, "maxX": 3238.0, "minZ": 7690.0, "maxZ": 7995.0},
        "masks": [
            {"minX": 2920.0, "maxX": 3238.0, "minZ": 7690.0, "maxZ": 7995.0},
        ],
        "clearTrees": [
            {"minX": 3058.0, "maxX": 3102.0, "minZ": 7820.0, "maxZ": 7862.0},
        ],
    },
    {
        "id": "brilon_bontkirchen_st_vitus",
        "name": "Brilon-Bontkirchen - 1896 Neo-Gothic Kath. Pfarrkirche St. Vitus & Ittertal Village",
        "glb": "landmarks/brilon_bontkirchen_st_vitus.glb",
        "x": -51857.3,
        "z": -11333.4,
        "yOffset": 0.0,
        "yawDeg": 0.0,
        "rotY": 0.0,
        "scale": 1.0,
        "groundAnchor": [-51857.3, -11333.4],
        "radius": 2000,
        "mask": {"minX": -52010.0, "maxX": -51695.0, "minZ": -11485.0, "maxZ": -11180.0},
        "masks": [
            {"minX": -52010.0, "maxX": -51695.0, "minZ": -11485.0, "maxZ": -11180.0},
        ],
        "clearTrees": [
            {"minX": -51882.0, "maxX": -51832.0, "minZ": -11352.0, "maxZ": -11314.0},
        ],
    },
    {
        "id": "trendelburg_langenthal_kirche",
        "name": "Trendelburg-Langenthal - 1556 Ev. Kirche (2-Tier Timber Dachreiter) & Village",
        "glb": "landmarks/trendelburg_langenthal_kirche.glb",
        "x": -2840.6,
        "z": -39732.1,
        "yOffset": 0.0,
        "yawDeg": 0.0,
        "rotY": 0.0,
        "scale": 1.0,
        "groundAnchor": [-2840.6, -39732.1],
        "radius": 2000,
        "mask": {"minX": -2995.0, "maxX": -2690.0, "minZ": -39875.0, "maxZ": -39575.0},
        "masks": [
            {"minX": -2995.0, "maxX": -2690.0, "minZ": -39875.0, "maxZ": -39575.0},
        ],
        "clearTrees": [
            {"minX": -2864.0, "maxX": -2816.0, "minZ": -39750.0, "maxZ": -39714.0},
        ],
    },
    {
        "id": "melsungen_guensterode_kirche",
        "name": "Melsungen-Guensterode - 1350 St. Andreas-Kirche Wehrturm & L 3147 Village",
        "glb": "landmarks/melsungen_guensterode_kirche.glb",
        "x": 18197.8,
        "z": 9199.8,
        "yOffset": 0.0,
        "yawDeg": 0.0,
        "rotY": 0.0,
        "scale": 1.0,
        "groundAnchor": [18197.8, 9199.8],
        "radius": 2000,
        "mask": {"minX": 18045.0, "maxX": 18350.0, "minZ": 9045.0, "maxZ": 9350.0},
        "masks": [
            {"minX": 18045.0, "maxX": 18350.0, "minZ": 9045.0, "maxZ": 9350.0},
        ],
        "clearTrees": [
            {"minX": 18176.0, "maxX": 18220.0, "minZ": 9180.0, "maxZ": 9220.0},
        ],
    },
]


def get_entry_boxes(e):
    if "masks" in e and isinstance(e["masks"], list) and e["masks"]:
        return e["masks"]
    if "mask" in e and isinstance(e["mask"], dict):
        return [e["mask"]]
    return []


def box_overlaps(a, b):
    return not (
        a["maxX"] <= b["minX"]
        or b["maxX"] <= a["minX"]
        or a["maxZ"] <= b["minZ"]
        or b["maxZ"] <= a["minZ"]
    )


def has_sof2(jpeg_bytes):
    i = 2
    n = len(jpeg_bytes)
    while i + 3 < n:
        if jpeg_bytes[i] != 0xFF:
            i += 1
            continue
        while i < n and jpeg_bytes[i] == 0xFF:
            i += 1
        if i >= n:
            break
        marker = jpeg_bytes[i]
        i += 1
        if marker in (0xD8, 0xD9, 0x01) or (0xD0 <= marker <= 0xD7):
            continue
        if marker == 0xC2:
            return True
        if marker == 0xDA:
            break
        if i + 2 > n:
            break
        seg_len = struct.unpack(">H", jpeg_bytes[i:i + 2])[0]
        i += seg_len
    return False


def audit_glb(glb_path):
    sz = os.path.getsize(glb_path)
    with open(glb_path, "rb") as f:
        data = f.read()
    assert data[:4] == b"glTF", f"Invalid GLB magic: {glb_path}"
    j_len, j_type = struct.unpack("<II", data[12:20])
    assert j_type == 0x4E4F534A
    gltf = json.loads(data[20:20 + j_len].decode("utf-8"))
    b_off = 20 + j_len
    bin_data = b""
    if b_off + 8 <= len(data):
        b_len, b_type = struct.unpack("<II", data[b_off:b_off + 8])
        assert b_type == 0x004E4942
        bin_data = data[b_off + 8:b_off + 8 + b_len]

    exts = set(gltf.get("extensionsUsed", [])) | set(gltf.get("extensionsRequired", []))
    draco = 1 if any("draco" in e.lower() for e in exts) else 0
    webp = 1 if any("webp" in e.lower() for e in exts) else 0
    bad_mime = 0
    sof2 = 0
    bvs = gltf.get("bufferViews", [])
    for img in gltf.get("images", []):
        mt = img.get("mimeType", "")
        if mt not in ("image/jpeg", "image/png"):
            bad_mime += 1
        if "webp" in mt.lower():
            webp += 1
        if mt == "image/jpeg" and "bufferView" in img:
            bv = bvs[img["bufferView"]]
            off = bv.get("byteOffset", 0)
            chunk = bin_data[off:off + bv["byteLength"]]
            if has_sof2(chunk):
                sof2 += 1
    return {
        "mb": sz / (1024.0 * 1024.0),
        "draco": draco,
        "webp": webp,
        "sof2": sof2,
        "bad_mime": bad_mime,
        "images": len(gltf.get("images", [])),
    }


def main():
    raw = json.load(open(LANDMARKS_PATH, "r", encoding="utf-8"))
    blds = raw["buildings"]
    w93_ids = {e["id"] for e in WAVE93_ENTRIES}
    blds = [e for e in blds if e.get("id") not in w93_ids]

    for nw in WAVE93_ENTRIES:
        for nb in get_entry_boxes(nw):
            for ex in blds:
                for eb in get_entry_boxes(ex):
                    if box_overlaps(nb, eb):
                        raise RuntimeError(f"MASK OVERLAP: {nw['id']} overlaps {ex.get('id')}")
    for i in range(len(WAVE93_ENTRIES)):
        for j in range(i + 1, len(WAVE93_ENTRIES)):
            for ba in get_entry_boxes(WAVE93_ENTRIES[i]):
                for bb in get_entry_boxes(WAVE93_ENTRIES[j]):
                    if box_overlaps(ba, bb):
                        raise RuntimeError(f"PAIRWISE OVERLAP: {WAVE93_ENTRIES[i]['id']} vs {WAVE93_ENTRIES[j]['id']}")

    blds.extend(WAVE93_ENTRIES)
    raw["buildings"] = blds

    tmp_path = LANDMARKS_PATH + ".tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(raw, f, indent=2, ensure_ascii=True)
        f.write("\n")
    os.replace(tmp_path, LANDMARKS_PATH)

    bad_glb = 0
    bool_ct = 0
    missing_glb = 0
    missing_fields = 0
    req_keys = ("id", "name", "glb", "x", "z", "yOffset", "yawDeg", "scale", "groundAnchor", "radius", "mask", "masks")
    for e in blds:
        glb_rel = e.get("glb", "")
        if not glb_rel.startswith("landmarks/"):
            bad_glb += 1
        fname = os.path.basename(glb_rel)
        if not os.path.exists(os.path.join(GLB_DIR, fname)):
            missing_glb += 1
        if isinstance(e.get("clearTrees"), bool):
            bool_ct += 1
        if e["id"] in w93_ids:
            for rk in req_keys:
                if rk not in e:
                    missing_fields += 1
            if "groundMask" in e:
                raise RuntimeError(f"Unexpected groundMask on {e['id']}")

    print(f"[SCHEMA AUDIT] total_landmarks={len(blds)} | w93_overlaps=0 | bad_glb={bad_glb} | bool_ct={bool_ct} | missing_glb={missing_glb} | w93_missing_fields={missing_fields}")
    assert bad_glb == 0 and bool_ct == 0 and missing_glb == 0 and missing_fields == 0

    print("[GLB BINARY AUDIT]")
    for e in WAVE93_ENTRIES:
        p = os.path.join(GLB_DIR, os.path.basename(e["glb"]))
        res = audit_glb(p)
        print(f"  {e['id']:40s}: {res['mb']:.2f} MB | imgs={res['images']:2d} | draco={res['draco']} | webp={res['webp']} | sof2={res['sof2']} | bad_mime={res['bad_mime']}")
        assert res["mb"] <= 3.45, f"GLB too big: {p} ({res['mb']:.2f} MB)"
        assert res["draco"] == 0 and res["webp"] == 0 and res["sof2"] == 0 and res["bad_mime"] == 0

    cyr_re = re.compile(r"[\u0400-\u04FF]")
    cyr_hits = 0
    check_files = [LANDMARKS_PATH] + [
        os.path.join(WAVE93_DIR, fn)
        for fn in sorted(os.listdir(WAVE93_DIR))
        if fn.endswith(".py")
    ]
    for cf in check_files:
        txt = open(cf, "r", encoding="utf-8").read()
        if cyr_re.search(txt):
            print(f"[CYRILLIC HIT] {cf}")
            cyr_hits += 1
    print(f"[CYRILLIC AUDIT] checked={len(check_files)} files | cyrillic_hits={cyr_hits}")
    assert cyr_hits == 0
    print("[WAVE 93 AUDIT] 100% PASS!")


if __name__ == "__main__":
    main()
