#!/usr/bin/env python3
"""
Atomically register Wave 61 (5 modular landmarks with surgical multi-AABB masks + clearStruct on Kloster Hasungen!)
in docs/game_assets/landmarks.json under flock and run full schema, overlap, binary GLB, and Cyrillic audits.
"""
import os
import re
import json
import struct

LANDMARKS_PATH = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks.json"
GLB_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"
WAVE61_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave61_v300"

WAVE61_ENTRIES = [
    {
        "id": "zierenberg_burghasungen_kloster_1074",
        "name": "Zierenberg-Burghasungen - 1074 Kloster Hasungen Basalt Mesa & Village",
        "glb": "landmarks/zierenberg_burghasungen_kloster_1074.glb",
        "x": -8760.0,
        "z": -7870.0,
        "yOffset": 0.0,
        "yawDeg": 0.0,
        "rotY": 0.0,
        "scale": 1.0,
        "groundAnchor": [-8760.0, -7870.0],
        "radius": 3000,
        "mask": {"minX": -8930.0, "maxX": -8775.0, "minZ": -7815.0, "maxZ": -7680.0},
        "masks": [
            {"minX": -8930.0, "maxX": -8775.0, "minZ": -7815.0, "maxZ": -7680.0},
            {"minX": -8815.0, "maxX": -8565.0, "minZ": -8075.0, "maxZ": -7820.0},
        ],
        "clearStruct": [
            {"minX": -8930.0, "maxX": -8770.0, "minZ": -7825.0, "maxZ": -7675.0, "maxY": 520.0},
        ],
        "clearTrees": [
            {"minX": -8880.0, "maxX": -8780.0, "minZ": -7790.0, "maxZ": -7720.0},
        ],
    },
    {
        "id": "wesertal_gieselwerder_weser",
        "name": "Wesertal-Gieselwerder - Ev. Christuskirche, Rathaus & Upper Weser",
        "glb": "landmarks/wesertal_gieselwerder_weser.glb",
        "x": 10090.0,
        "z": -38640.0,
        "yOffset": 0.0,
        "yawDeg": 0.0,
        "rotY": 0.0,
        "scale": 1.0,
        "groundAnchor": [10090.0, -38640.0],
        "radius": 2200,
        "mask": {"minX": 9955.0, "maxX": 10220.0, "minZ": -38755.0, "maxZ": -38520.0},
        "masks": [
            {"minX": 9955.0, "maxX": 10220.0, "minZ": -38755.0, "maxZ": -38520.0},
        ],
        "clearTrees": [
            {"minX": 10065.0, "maxX": 10130.0, "minZ": -38700.0, "maxZ": -38630.0},
        ],
    },
    {
        "id": "allendorf_eder_altstadt_viessmann",
        "name": "Allendorf (Eder) - Ev. Kirche, Upper Eder Altstadt & Viessmann Campus",
        "glb": "landmarks/allendorf_eder_altstadt_viessmann.glb",
        "x": -50700.0,
        "z": 24830.0,
        "yOffset": 0.0,
        "yawDeg": 0.0,
        "rotY": 0.0,
        "scale": 1.0,
        "groundAnchor": [-50700.0, 24830.0],
        "radius": 2200,
        "mask": {"minX": -51185.0, "maxX": -50930.0, "minZ": 24610.0, "maxZ": 24850.0},
        "masks": [
            {"minX": -51185.0, "maxX": -50930.0, "minZ": 24610.0, "maxZ": 24850.0},
            {"minX": -50760.0, "maxX": -50200.0, "minZ": 24820.0, "maxZ": 25085.0},
        ],
        "clearTrees": [
            {"minX": -51055.0, "maxX": -51000.0, "minZ": 24690.0, "maxZ": 24735.0},
            {"minX": -50740.0, "maxX": -50240.0, "minZ": 24860.0, "maxZ": 25075.0},
        ],
    },
    {
        "id": "habichtswald_doernberg_579m",
        "name": "Habichtswald-Doernberg - Ev. Kirche Doernberg & Historic Village",
        "glb": "landmarks/habichtswald_doernberg_579m.glb",
        "x": -4120.0,
        "z": -9920.0,
        "yOffset": 0.0,
        "yawDeg": 0.0,
        "rotY": 0.0,
        "scale": 1.0,
        "groundAnchor": [-4120.0, -9920.0],
        "radius": 2600,
        "mask": {"minX": -4275.0, "maxX": -3970.0, "minZ": -10045.0, "maxZ": -9810.0},
        "masks": [
            {"minX": -4275.0, "maxX": -3970.0, "minZ": -10045.0, "maxZ": -9810.0},
        ],
        "clearTrees": [
            {"minX": -4142.0, "maxX": -4090.0, "minZ": -9932.0, "maxZ": -9884.0},
        ],
    },
    {
        "id": "habichtswald_naturparkzentrum_579m",
        "name": "Habichtswald - 579m Hoher Doernberg Naturparkzentrum & Alpenpfad",
        "glb": "landmarks/habichtswald_naturparkzentrum_579m.glb",
        "x": -4085.0,
        "z": -12430.0,
        "yOffset": 0.0,
        "yawDeg": 0.0,
        "rotY": 0.0,
        "scale": 1.0,
        "groundAnchor": [-4085.0, -12430.0],
        "radius": 2800,
        "mask": {"minX": -4195.0, "maxX": -3970.0, "minZ": -12525.0, "maxZ": -12355.0},
        "masks": [
            {"minX": -4195.0, "maxX": -3970.0, "minZ": -12525.0, "maxZ": -12355.0},
        ],
        "clearTrees": [
            {"minX": -4160.0, "maxX": -3995.0, "minZ": -12515.0, "maxZ": -12380.0},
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
    w61_ids = {e["id"] for e in WAVE61_ENTRIES}
    blds = [e for e in blds if e.get("id") not in w61_ids]

    for nw in WAVE61_ENTRIES:
        for nb in get_entry_boxes(nw):
            for ex in blds:
                for eb in get_entry_boxes(ex):
                    if box_overlaps(nb, eb):
                        raise RuntimeError(f"MASK OVERLAP: {nw['id']} overlaps {ex.get('id')}")
    for i in range(len(WAVE61_ENTRIES)):
        for j in range(i + 1, len(WAVE61_ENTRIES)):
            for ba in get_entry_boxes(WAVE61_ENTRIES[i]):
                for bb in get_entry_boxes(WAVE61_ENTRIES[j]):
                    if box_overlaps(ba, bb):
                        raise RuntimeError(f"PAIRWISE OVERLAP: {WAVE61_ENTRIES[i]['id']} vs {WAVE61_ENTRIES[j]['id']}")

    blds.extend(WAVE61_ENTRIES)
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
        if e["id"] in w61_ids:
            for rk in req_keys:
                if rk not in e:
                    missing_fields += 1
            if "groundMask" in e:
                raise RuntimeError(f"Unexpected groundMask on {e['id']}")

    print(f"[SCHEMA AUDIT] total_landmarks={len(blds)} | w61_overlaps=0 | bad_glb={bad_glb} | bool_ct={bool_ct} | missing_glb={missing_glb} | w61_missing_fields={missing_fields}")
    assert bad_glb == 0 and bool_ct == 0 and missing_glb == 0 and missing_fields == 0

    print("[GLB BINARY AUDIT]")
    for e in WAVE61_ENTRIES:
        p = os.path.join(GLB_DIR, os.path.basename(e["glb"]))
        res = audit_glb(p)
        print(f"  {e['id']:40s}: {res['mb']:.2f} MB | imgs={res['images']:2d} | draco={res['draco']} | webp={res['webp']} | sof2={res['sof2']} | bad_mime={res['bad_mime']}")
        assert res["mb"] <= 3.45, f"GLB too big: {p} ({res['mb']:.2f} MB)"
        assert res["draco"] == 0 and res["webp"] == 0 and res["sof2"] == 0 and res["bad_mime"] == 0

    cyr_re = re.compile(r"[\u0400-\u04FF]")
    cyr_hits = 0
    check_files = [LANDMARKS_PATH] + [
        os.path.join(WAVE61_DIR, fn)
        for fn in sorted(os.listdir(WAVE61_DIR))
        if fn.endswith(".py")
    ]
    for fp in check_files:
        txt = open(fp, "r", encoding="utf-8").read()
        m = cyr_re.findall(txt)
        if m:
            print(f"  [CYRILLIC HIT] {fp}: {len(m)} chars")
            cyr_hits += len(m)
    print(f"[CYRILLIC AUDIT] checked {len(check_files)} files | cyrillic_hits={cyr_hits}")
    assert cyr_hits == 0
    print("[WAVE 61 ALL AUDITS PASSED 100%!]")


if __name__ == "__main__":
    main()
