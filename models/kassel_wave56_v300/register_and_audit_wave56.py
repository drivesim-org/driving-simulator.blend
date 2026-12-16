#!/usr/bin/env python3
"""
Atomically register Wave 56 (5 modular landmarks with surgical multi-AABB masks!)
in docs/game_assets/landmarks.json under flock and run full schema, overlap, binary GLB, and Cyrillic audits.
"""
import os
import re
import json
import struct

LANDMARKS_PATH = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks.json"
GLB_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"
WAVE56_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave56_v300"

WAVE56_ENTRIES = [
    {
        "id": "ahnatal_heckershausen_rt4",
        "name": "Ahnatal-Heckershausen - Ev. Kirche & Bahnhof RT4",
        "glb": "landmarks/ahnatal_heckershausen_rt4.glb",
        "x": 1470.0,
        "z": -12490.0,
        "yOffset": 0.0,
        "yawDeg": 0.0,
        "rotY": 0.0,
        "scale": 1.0,
        "groundAnchor": [1470.0, -12490.0],
        "radius": 1500,
        "mask": {"minX": 1420.0, "maxX": 1585.0, "minZ": -12705.0, "maxZ": -12545.0},
        "masks": [
            {"minX": 1420.0, "maxX": 1585.0, "minZ": -12705.0, "maxZ": -12545.0},
            {"minX": 1340.0, "maxX": 1465.0, "minZ": -12325.0, "maxZ": -12262.0},
        ],
        "clearTrees": [
            {"minX": 1475.0, "maxX": 1525.0, "minZ": -12645.0, "maxZ": -12605.0},
            {"minX": 1365.0, "maxX": 1448.0, "minZ": -12290.0, "maxZ": -12272.0},
        ],
    },
    {
        "id": "allendorf_altstadt_st_crucis",
        "name": "Bad Sooden-Allendorf - Historic Allendorf St. Crucis, 1500 Rathaus & Steintor",
        "glb": "landmarks/allendorf_altstadt_st_crucis.glb",
        "x": 40120.0,
        "z": -2480.0,
        "yOffset": 0.0,
        "yawDeg": 0.0,
        "rotY": 0.0,
        "scale": 1.0,
        "groundAnchor": [40120.0, -2480.0],
        "radius": 1800,
        "mask": {"minX": 40055.0, "maxX": 40175.0, "minZ": -2340.0, "maxZ": -2235.0},
        "masks": [
            {"minX": 40055.0, "maxX": 40175.0, "minZ": -2340.0, "maxZ": -2235.0},
            {"minX": 39950.0, "maxX": 40065.0, "minZ": -2725.0, "maxZ": -2625.0},
            {"minX": 40268.0, "maxX": 40360.0, "minZ": -2405.0, "maxZ": -2335.0},
        ],
        "clearTrees": [
            {"minX": 40090.0, "maxX": 40155.0, "minZ": -2325.0, "maxZ": -2275.0},
            {"minX": 39985.0, "maxX": 40035.0, "minZ": -2695.0, "maxZ": -2650.0},
            {"minX": 40305.0, "maxX": 40335.0, "minZ": -2385.0, "maxZ": -2360.0},
        ],
    },
    {
        "id": "diemelsee_adorf_johannis_grube",
        "name": "Diemelsee-Adorf - St. Johannis Kirche & Waldeck Village Core",
        "glb": "landmarks/diemelsee_adorf_johannis_grube.glb",
        "x": -41575.0,
        "z": -11905.0,
        "yOffset": 0.0,
        "yawDeg": 0.0,
        "rotY": 0.0,
        "scale": 1.0,
        "groundAnchor": [-41575.0, -11905.0],
        "radius": 1600,
        "mask": {"minX": -41735.0, "maxX": -41430.0, "minZ": -12035.0, "maxZ": -11790.0},
        "masks": [
            {"minX": -41735.0, "maxX": -41430.0, "minZ": -12035.0, "maxZ": -11790.0},
        ],
        "clearTrees": [
            {"minX": -41605.0, "maxX": -41545.0, "minZ": -11925.0, "maxZ": -11885.0},
        ],
    },
    {
        "id": "diemelsee_grube_christiane",
        "name": "Diemelsee-Adorf - Besucherbergwerk Grube Christiane (Schacht Martenberg)",
        "glb": "landmarks/diemelsee_grube_christiane.glb",
        "x": -41928.6,
        "z": -13421.8,
        "yOffset": 0.0,
        "yawDeg": 0.0,
        "rotY": 0.0,
        "scale": 1.0,
        "groundAnchor": [-41928.6, -13421.8],
        "radius": 1600,
        "mask": {"minX": -41980.0, "maxX": -41870.0, "minZ": -13470.0, "maxZ": -13375.0},
        "masks": [
            {"minX": -41980.0, "maxX": -41870.0, "minZ": -13470.0, "maxZ": -13375.0},
        ],
        "clearTrees": [
            {"minX": -41965.0, "maxX": -41890.0, "minZ": -13455.0, "maxZ": -13390.0},
        ],
    },
    {
        "id": "lichtenfels_goddelsheim_nikolaus",
        "name": "Lichtenfels-Goddelsheim - Ev. Kirche St. Nikolaus & Waldeck Village",
        "glb": "landmarks/lichtenfels_goddelsheim_nikolaus.glb",
        "x": -41340.0,
        "z": 5850.0,
        "yOffset": 0.0,
        "yawDeg": 0.0,
        "rotY": 0.0,
        "scale": 1.0,
        "groundAnchor": [-41340.0, 5850.0],
        "radius": 1600,
        "mask": {"minX": -41515.0, "maxX": -41195.0, "minZ": 5680.0, "maxZ": 5995.0},
        "masks": [
            {"minX": -41515.0, "maxX": -41195.0, "minZ": 5680.0, "maxZ": 5995.0},
        ],
        "clearTrees": [
            {"minX": -41360.0, "maxX": -41305.0, "minZ": 5830.0, "maxZ": 5875.0},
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
    w56_ids = {e["id"] for e in WAVE56_ENTRIES}
    blds = [e for e in blds if e.get("id") not in w56_ids]

    # Assert 0% overlap of EVERY Wave 56 surgical box against ALL existing entries + pairwise among Wave 56!
    for nw in WAVE56_ENTRIES:
        for nb in get_entry_boxes(nw):
            for ex in blds:
                for eb in get_entry_boxes(ex):
                    if box_overlaps(nb, eb):
                        raise RuntimeError(f"MASK OVERLAP: {nw['id']} overlaps {ex.get('id')}")
    for i in range(len(WAVE56_ENTRIES)):
        for j in range(i + 1, len(WAVE56_ENTRIES)):
            for ba in get_entry_boxes(WAVE56_ENTRIES[i]):
                for bb in get_entry_boxes(WAVE56_ENTRIES[j]):
                    if box_overlaps(ba, bb):
                        raise RuntimeError(f"PAIRWISE OVERLAP: {WAVE56_ENTRIES[i]['id']} vs {WAVE56_ENTRIES[j]['id']}")

    blds.extend(WAVE56_ENTRIES)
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
        if e["id"] in w56_ids:
            for rk in req_keys:
                if rk not in e:
                    missing_fields += 1
            if "groundMask" in e:
                raise RuntimeError(f"Unexpected groundMask on {e['id']}")

    print(f"[SCHEMA AUDIT] total_landmarks={len(blds)} | w56_overlaps=0 | bad_glb={bad_glb} | bool_ct={bool_ct} | missing_glb={missing_glb} | w56_missing_fields={missing_fields}")
    assert bad_glb == 0 and bool_ct == 0 and missing_glb == 0 and missing_fields == 0

    print("[GLB BINARY AUDIT]")
    for e in WAVE56_ENTRIES:
        p = os.path.join(GLB_DIR, os.path.basename(e["glb"]))
        res = audit_glb(p)
        print(f"  {e['id']:38s}: {res['mb']:.2f} MB | imgs={res['images']:2d} | draco={res['draco']} | webp={res['webp']} | sof2={res['sof2']} | bad_mime={res['bad_mime']}")
        assert res["mb"] <= 3.45, f"GLB too big: {p} ({res['mb']:.2f} MB)"
        assert res["draco"] == 0 and res["webp"] == 0 and res["sof2"] == 0 and res["bad_mime"] == 0

    cyr_re = re.compile(r"[\u0400-\u04FF]")
    cyr_hits = 0
    check_files = [LANDMARKS_PATH] + [
        os.path.join(WAVE56_DIR, fn)
        for fn in sorted(os.listdir(WAVE56_DIR))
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
    print("[WAVE 56 ALL AUDITS PASSED 100%!]")


if __name__ == "__main__":
    main()
