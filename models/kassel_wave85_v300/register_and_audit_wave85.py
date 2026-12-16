#!/usr/bin/env python3
"""
Atomically register Wave 85 (4 modular landmarks) in docs/game_assets/landmarks.json under flock
and run comprehensive schema, overlap, binary GLB, and Cyrillic audits.
"""
import os
import re
import json
import struct

LANDMARKS_PATH = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks.json"
GLB_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"
WAVE85_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave85_v300"

WAVE85_ENTRIES = [
    {
        "id": "fritzlar_werkel_kirche",
        "name": "Fritzlar-Werkel - Ev. Wehrkirche (Biforia & Mauerportal) & L 3590 Village",
        "glb": "landmarks/fritzlar_werkel_kirche.glb",
        "x": -6290.0,
        "z": 10800.0,
        "yOffset": 0.0,
        "yawDeg": 0.0,
        "rotY": 0.0,
        "scale": 1.0,
        "groundAnchor": [-6290.0, 10800.0],
        "radius": 2000,
        "mask": {"minX": -6460.0, "maxX": -6120.0, "minZ": 10640.0, "maxZ": 10960.0},
        "masks": [
            {"minX": -6460.0, "maxX": -6120.0, "minZ": 10640.0, "maxZ": 10960.0},
        ],
        "clearTrees": [
            {"minX": -6298.0, "maxX": -6248.0, "minZ": 10772.0, "maxZ": 10816.0},
        ],
    },
    {
        "id": "fritzlar_lohne_wehrkirche",
        "name": "Fritzlar-Lohne - 1665 Onion-Dome Wehrkirche & Boerde Fachwerk Village",
        "glb": "landmarks/fritzlar_lohne_wehrkirche.glb",
        "x": -9340.0,
        "z": 8120.0,
        "yOffset": 0.0,
        "yawDeg": 0.0,
        "rotY": 0.0,
        "scale": 1.0,
        "groundAnchor": [-9340.0, 8120.0],
        "radius": 2000,
        "mask": {"minX": -9500.0, "maxX": -9170.0, "minZ": 7960.0, "maxZ": 8290.0},
        "masks": [
            {"minX": -9500.0, "maxX": -9170.0, "minZ": 7960.0, "maxZ": 8290.0},
        ],
        "clearTrees": [
            {"minX": -9362.0, "maxX": -9310.0, "minZ": 8082.0, "maxZ": 8128.0},
        ],
    },
    {
        "id": "homberg_wernswig_jussow_kirche",
        "name": "Homberg-Wernswig - 1753 J. F. Jussow Ev. Kirche & B 254 Village",
        "glb": "landmarks/homberg_wernswig_jussow_kirche.glb",
        "x": -2580.0,
        "z": 28620.0,
        "yOffset": 0.0,
        "yawDeg": 0.0,
        "rotY": 0.0,
        "scale": 1.0,
        "groundAnchor": [-2580.0, 28620.0],
        "radius": 2000,
        "mask": {"minX": -2750.0, "maxX": -2410.0, "minZ": 28470.0, "maxZ": 28790.0},
        "masks": [
            {"minX": -2750.0, "maxX": -2410.0, "minZ": 28470.0, "maxZ": 28790.0},
        ],
        "clearTrees": [
            {"minX": -2620.0, "maxX": -2572.0, "minZ": 28578.0, "maxZ": 28620.0},
        ],
    },
    {
        "id": "ottrau_weissenborn_fachwerkkirche",
        "name": "Ottrau-Weissenborn - 1577/1913 K-Streben Fachwerkkirche & Knuell Village",
        "glb": "landmarks/ottrau_weissenborn_fachwerkkirche.glb",
        "x": 2780.0,
        "z": 47840.0,
        "yOffset": 0.0,
        "yawDeg": 0.0,
        "rotY": 0.0,
        "scale": 1.0,
        "groundAnchor": [2780.0, 47840.0],
        "radius": 1900,
        "mask": {"minX": 2610.0, "maxX": 2950.0, "minZ": 47680.0, "maxZ": 48000.0},
        "masks": [
            {"minX": 2610.0, "maxX": 2950.0, "minZ": 47680.0, "maxZ": 48000.0},
        ],
        "clearTrees": [
            {"minX": 2824.0, "maxX": 2868.0, "minZ": 47842.0, "maxZ": 47886.0},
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
    w85_ids = {e["id"] for e in WAVE85_ENTRIES}
    blds = [e for e in blds if e.get("id") not in w85_ids]

    for nw in WAVE85_ENTRIES:
        for nb in get_entry_boxes(nw):
            for ex in blds:
                for eb in get_entry_boxes(ex):
                    if box_overlaps(nb, eb):
                        raise RuntimeError(f"MASK OVERLAP: {nw['id']} overlaps {ex.get('id')}")
    for i in range(len(WAVE85_ENTRIES)):
        for j in range(i + 1, len(WAVE85_ENTRIES)):
            for ba in get_entry_boxes(WAVE85_ENTRIES[i]):
                for bb in get_entry_boxes(WAVE85_ENTRIES[j]):
                    if box_overlaps(ba, bb):
                        raise RuntimeError(f"PAIRWISE OVERLAP: {WAVE85_ENTRIES[i]['id']} vs {WAVE85_ENTRIES[j]['id']}")

    blds.extend(WAVE85_ENTRIES)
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
        if e["id"] in w85_ids:
            for rk in req_keys:
                if rk not in e:
                    missing_fields += 1
            if "groundMask" in e:
                raise RuntimeError(f"Unexpected groundMask on {e['id']}")

    print(f"[SCHEMA AUDIT] total_landmarks={len(blds)} | w85_overlaps=0 | bad_glb={bad_glb} | bool_ct={bool_ct} | missing_glb={missing_glb} | w85_missing_fields={missing_fields}")
    assert bad_glb == 0 and bool_ct == 0 and missing_glb == 0 and missing_fields == 0

    print("[GLB BINARY AUDIT]")
    for e in WAVE85_ENTRIES:
        p = os.path.join(GLB_DIR, os.path.basename(e["glb"]))
        res = audit_glb(p)
        print(f"  {e['id']:40s}: {res['mb']:.2f} MB | imgs={res['images']:2d} | draco={res['draco']} | webp={res['webp']} | sof2={res['sof2']} | bad_mime={res['bad_mime']}")
        assert res["mb"] <= 3.45, f"GLB too big: {p} ({res['mb']:.2f} MB)"
        assert res["draco"] == 0 and res["webp"] == 0 and res["sof2"] == 0 and res["bad_mime"] == 0

    cyr_re = re.compile(r"[\u0400-\u04FF]")
    cyr_hits = 0
    check_files = [LANDMARKS_PATH] + [
        os.path.join(WAVE85_DIR, fn)
        for fn in sorted(os.listdir(WAVE85_DIR))
        if fn.endswith(".py")
    ]
    for cf in check_files:
        txt = open(cf, "r", encoding="utf-8").read()
        if cyr_re.search(txt):
            print(f"[CYRILLIC HIT] {cf}")
            cyr_hits += 1
    print(f"[CYRILLIC AUDIT] checked={len(check_files)} files | cyrillic_hits={cyr_hits}")
    assert cyr_hits == 0
    print("[WAVE 85 AUDIT] 100% PASS!")


if __name__ == "__main__":
    main()
