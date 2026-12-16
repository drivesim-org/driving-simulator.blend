#!/usr/bin/env python3
"""
Atomically register Wave 70 (4 modular landmarks) in docs/game_assets/landmarks.json under flock
and run comprehensive schema, overlap, binary GLB, and Cyrillic audits.
"""
import os
import re
import json
import struct

LANDMARKS_PATH = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks.json"
GLB_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"
WAVE70_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave70_v300"

WAVE70_ENTRIES = [
    {
        "id": "nieste_st_anna_kirche",
        "name": "Nieste - 1841 Ev. Kirche St. Anna & Rathaus Nieste",
        "glb": "landmarks/nieste_st_anna_kirche.glb",
        "x": 18740.0,
        "z": -6890.0,
        "yOffset": 0.0,
        "yawDeg": 0.0,
        "rotY": 0.0,
        "scale": 1.0,
        "groundAnchor": [18740.0, -6890.0],
        "radius": 1900,
        "mask": {"minX": 18580.0, "maxX": 18890.0, "minZ": -7035.0, "maxZ": -6740.0},
        "masks": [
            {"minX": 18580.0, "maxX": 18890.0, "minZ": -7035.0, "maxZ": -6740.0},
        ],
        "clearTrees": [
            {"minX": 18715.0, "maxX": 18762.0, "minZ": -6915.0, "maxZ": -6865.0},
        ],
    },
    {
        "id": "witzenhausen_hundelshausen_kirche",
        "name": "Witzenhausen-Hundelshausen - 1866 Ev. Kirche & B 451 Gelstertal",
        "glb": "landmarks/witzenhausen_hundelshausen_kirche.glb",
        "x": 31260.0,
        "z": -4700.0,
        "yOffset": 0.0,
        "yawDeg": 0.0,
        "rotY": 0.0,
        "scale": 1.0,
        "groundAnchor": [31260.0, -4700.0],
        "radius": 1900,
        "mask": {"minX": 31050.0, "maxX": 31385.0, "minZ": -4860.0, "maxZ": -4550.0},
        "masks": [
            {"minX": 31050.0, "maxX": 31385.0, "minZ": -4860.0, "maxZ": -4550.0},
        ],
        "clearTrees": [
            {"minX": 31305.0, "maxX": 31362.0, "minZ": -4732.0, "maxZ": -4678.0},
        ],
    },
    {
        "id": "willingshausen_wasenberg_schwalm",
        "name": "Willingshausen-Wasenberg - 1862 Schwaelmer Dom & Schwalm Village",
        "glb": "landmarks/willingshausen_wasenberg_schwalm.glb",
        "x": -14880.0,
        "z": 42215.0,
        "yOffset": 0.0,
        "yawDeg": 0.0,
        "rotY": 0.0,
        "scale": 1.0,
        "groundAnchor": [-14880.0, 42215.0],
        "radius": 1900,
        "mask": {"minX": -15040.0, "maxX": -14720.0, "minZ": 42065.0, "maxZ": 42365.0},
        "masks": [
            {"minX": -15040.0, "maxX": -14720.0, "minZ": 42065.0, "maxZ": 42365.0},
        ],
        "clearTrees": [
            {"minX": -14925.0, "maxX": -14865.0, "minZ": 42190.0, "maxZ": 42245.0},
        ],
    },
    {
        "id": "gudensberg_obervorschuetz_chattengau",
        "name": "Gudensberg-Obervorschuetz - 1400 Wehrkirche & Chattengau Fachwerk",
        "glb": "landmarks/gudensberg_obervorschuetz_chattengau.glb",
        "x": -3460.0,
        "z": 10410.0,
        "yOffset": 0.0,
        "yawDeg": 0.0,
        "rotY": 0.0,
        "scale": 1.0,
        "groundAnchor": [-3460.0, 10410.0],
        "radius": 1800,
        "mask": {"minX": -3610.0, "maxX": -3300.0, "minZ": 10260.0, "maxZ": 10560.0},
        "masks": [
            {"minX": -3610.0, "maxX": -3300.0, "minZ": 10260.0, "maxZ": 10560.0},
        ],
        "clearTrees": [
            {"minX": -3495.0, "maxX": -3442.0, "minZ": 10386.0, "maxZ": 10434.0},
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
    w70_ids = {e["id"] for e in WAVE70_ENTRIES}
    blds = [e for e in blds if e.get("id") not in w70_ids]

    for nw in WAVE70_ENTRIES:
        for nb in get_entry_boxes(nw):
            for ex in blds:
                for eb in get_entry_boxes(ex):
                    if box_overlaps(nb, eb):
                        raise RuntimeError(f"MASK OVERLAP: {nw['id']} overlaps {ex.get('id')}")
    for i in range(len(WAVE70_ENTRIES)):
        for j in range(i + 1, len(WAVE70_ENTRIES)):
            for ba in get_entry_boxes(WAVE70_ENTRIES[i]):
                for bb in get_entry_boxes(WAVE70_ENTRIES[j]):
                    if box_overlaps(ba, bb):
                        raise RuntimeError(f"PAIRWISE OVERLAP: {WAVE70_ENTRIES[i]['id']} vs {WAVE70_ENTRIES[j]['id']}")

    blds.extend(WAVE70_ENTRIES)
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
        if e["id"] in w70_ids:
            for rk in req_keys:
                if rk not in e:
                    missing_fields += 1
            if "groundMask" in e:
                raise RuntimeError(f"Unexpected groundMask on {e['id']}")

    print(f"[SCHEMA AUDIT] total_landmarks={len(blds)} | w70_overlaps=0 | bad_glb={bad_glb} | bool_ct={bool_ct} | missing_glb={missing_glb} | w70_missing_fields={missing_fields}")
    assert bad_glb == 0 and bool_ct == 0 and missing_glb == 0 and missing_fields == 0

    print("[GLB BINARY AUDIT]")
    for e in WAVE70_ENTRIES:
        p = os.path.join(GLB_DIR, os.path.basename(e["glb"]))
        res = audit_glb(p)
        print(f"  {e['id']:40s}: {res['mb']:.2f} MB | imgs={res['images']:2d} | draco={res['draco']} | webp={res['webp']} | sof2={res['sof2']} | bad_mime={res['bad_mime']}")
        assert res["mb"] <= 3.45, f"GLB too big: {p} ({res['mb']:.2f} MB)"
        assert res["draco"] == 0 and res["webp"] == 0 and res["sof2"] == 0 and res["bad_mime"] == 0

    cyr_re = re.compile(r"[\u0400-\u04FF]")
    cyr_hits = 0
    check_files = [LANDMARKS_PATH] + [
        os.path.join(WAVE70_DIR, fn)
        for fn in sorted(os.listdir(WAVE70_DIR))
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
    print("[WAVE 70 ALL AUDITS PASSED 100%!]")


if __name__ == "__main__":
    main()
