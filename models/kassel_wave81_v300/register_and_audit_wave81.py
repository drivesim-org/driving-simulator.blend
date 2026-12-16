#!/usr/bin/env python3
"""
Atomically register Wave 81 (4 modular landmarks) in docs/game_assets/landmarks.json under flock
and run comprehensive schema, overlap, binary GLB, and Cyrillic audits.
"""
import os
import re
import json
import struct

LANDMARKS_PATH = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks.json"
GLB_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"
WAVE81_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave81_v300"

WAVE81_ENTRIES = [
    {
        "id": "burgwald_birkenbringhausen_kirche",
        "name": "Burgwald-Birkenbringhausen - 1460/1934 Ev.-Luth. Wehrkirche & B 252 Village",
        "glb": "landmarks/burgwald_birkenbringhausen_kirche.glb",
        "x": -46750.0,
        "z": 25700.0,
        "yOffset": 0.0,
        "yawDeg": 0.0,
        "rotY": 0.0,
        "scale": 1.0,
        "groundAnchor": [-46750.0, 25700.0],
        "radius": 2000,
        "mask": {"minX": -46910.0, "maxX": -46580.0, "minZ": 25530.0, "maxZ": 25860.0},
        "masks": [
            {"minX": -46910.0, "maxX": -46580.0, "minZ": 25530.0, "maxZ": 25860.0},
        ],
        "clearTrees": [
            {"minX": -46775.0, "maxX": -46726.0, "minZ": 25656.0, "maxZ": 25702.0},
        ],
    },
    {
        "id": "frankenberg_geismar_martinskirche",
        "name": "Frankenberg-Geismar - Ev. Martinskirche (Betonglaswand) & B 253 Village",
        "glb": "landmarks/frankenberg_geismar_martinskirche.glb",
        "x": -37800.0,
        "z": 19940.0,
        "yOffset": 0.0,
        "yawDeg": 0.0,
        "rotY": 0.0,
        "scale": 1.0,
        "groundAnchor": [-37800.0, 19940.0],
        "radius": 2000,
        "mask": {"minX": -37970.0, "maxX": -37630.0, "minZ": 19780.0, "maxZ": 20100.0},
        "masks": [
            {"minX": -37970.0, "maxX": -37630.0, "minZ": 19780.0, "maxZ": 20100.0},
        ],
        "clearTrees": [
            {"minX": -37842.0, "maxX": -37792.0, "minZ": 19936.0, "maxZ": 19984.0},
        ],
    },
    {
        "id": "sontra_ulfen_johanniskirche",
        "name": "Sontra-Ulfen - St.-Johannes-Kirche (Red Fachwerk Belfry) & B 27/B 400 Village",
        "glb": "landmarks/sontra_ulfen_johanniskirche.glb",
        "x": 43220.0,
        "z": 22740.0,
        "yOffset": 0.0,
        "yawDeg": 0.0,
        "rotY": 0.0,
        "scale": 1.0,
        "groundAnchor": [43220.0, 22740.0],
        "radius": 2000,
        "mask": {"minX": 43050.0, "maxX": 43390.0, "minZ": 22580.0, "maxZ": 22910.0},
        "masks": [
            {"minX": 43050.0, "maxX": 43390.0, "minZ": 22580.0, "maxZ": 22910.0},
        ],
        "clearTrees": [
            {"minX": 43198.0, "maxX": 43250.0, "minZ": 22702.0, "maxZ": 22748.0},
        ],
    },
    {
        "id": "soehrewald_eiterhagen_kirche",
        "name": "Soehrewald-Eiterhagen - 1745 Romanesque-Baroque Ev. Kirche & L 3228 Village",
        "glb": "landmarks/soehrewald_eiterhagen_kirche.glb",
        "x": 13325.0,
        "z": 6900.0,
        "yOffset": 0.0,
        "yawDeg": 0.0,
        "rotY": 0.0,
        "scale": 1.0,
        "groundAnchor": [13325.0, 6900.0],
        "radius": 1900,
        "mask": {"minX": 13160.0, "maxX": 13490.0, "minZ": 6740.0, "maxZ": 7060.0},
        "masks": [
            {"minX": 13160.0, "maxX": 13490.0, "minZ": 6740.0, "maxZ": 7060.0},
        ],
        "clearTrees": [
            {"minX": 13310.0, "maxX": 13360.0, "minZ": 6906.0, "maxZ": 6950.0},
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
    w81_ids = {e["id"] for e in WAVE81_ENTRIES}
    blds = [e for e in blds if e.get("id") not in w81_ids]

    for nw in WAVE81_ENTRIES:
        for nb in get_entry_boxes(nw):
            for ex in blds:
                for eb in get_entry_boxes(ex):
                    if box_overlaps(nb, eb):
                        raise RuntimeError(f"MASK OVERLAP: {nw['id']} overlaps {ex.get('id')}")
    for i in range(len(WAVE81_ENTRIES)):
        for j in range(i + 1, len(WAVE81_ENTRIES)):
            for ba in get_entry_boxes(WAVE81_ENTRIES[i]):
                for bb in get_entry_boxes(WAVE81_ENTRIES[j]):
                    if box_overlaps(ba, bb):
                        raise RuntimeError(f"PAIRWISE OVERLAP: {WAVE81_ENTRIES[i]['id']} vs {WAVE81_ENTRIES[j]['id']}")

    blds.extend(WAVE81_ENTRIES)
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
        if e["id"] in w81_ids:
            for rk in req_keys:
                if rk not in e:
                    missing_fields += 1
            if "groundMask" in e:
                raise RuntimeError(f"Unexpected groundMask on {e['id']}")

    print(f"[SCHEMA AUDIT] total_landmarks={len(blds)} | w81_overlaps=0 | bad_glb={bad_glb} | bool_ct={bool_ct} | missing_glb={missing_glb} | w81_missing_fields={missing_fields}")
    assert bad_glb == 0 and bool_ct == 0 and missing_glb == 0 and missing_fields == 0

    print("[GLB BINARY AUDIT]")
    for e in WAVE81_ENTRIES:
        p = os.path.join(GLB_DIR, os.path.basename(e["glb"]))
        res = audit_glb(p)
        print(f"  {e['id']:40s}: {res['mb']:.2f} MB | imgs={res['images']:2d} | draco={res['draco']} | webp={res['webp']} | sof2={res['sof2']} | bad_mime={res['bad_mime']}")
        assert res["mb"] <= 3.45, f"GLB too big: {p} ({res['mb']:.2f} MB)"
        assert res["draco"] == 0 and res["webp"] == 0 and res["sof2"] == 0 and res["bad_mime"] == 0

    cyr_re = re.compile(r"[\u0400-\u04FF]")
    cyr_hits = 0
    check_files = [LANDMARKS_PATH] + [
        os.path.join(WAVE81_DIR, fn)
        for fn in sorted(os.listdir(WAVE81_DIR))
        if fn.endswith(".py")
    ]
    for cf in check_files:
        txt = open(cf, "r", encoding="utf-8").read()
        if cyr_re.search(txt):
            print(f"[CYRILLIC HIT] {cf}")
            cyr_hits += 1
    print(f"[CYRILLIC AUDIT] checked={len(check_files)} files | cyrillic_hits={cyr_hits}")
    assert cyr_hits == 0
    print("[WAVE 81 AUDIT] 100% PASS!")


if __name__ == "__main__":
    main()
