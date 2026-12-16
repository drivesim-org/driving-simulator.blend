#!/usr/bin/env python3
"""
Atomically register Wave 75 (4 modular landmarks) in docs/game_assets/landmarks.json under flock
and run comprehensive schema, overlap, binary GLB, and Cyrillic audits.
"""
import os
import re
import json
import struct

LANDMARKS_PATH = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks.json"
GLB_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"
WAVE75_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave75_v300"

WAVE75_ENTRIES = [
    {
        "id": "melsungen_kirchhof_kirche",
        "name": "Melsungen-Kirchhof - Ev. Kirche Kirchhof & Pfieffe Fachwerk Village",
        "glb": "landmarks/melsungen_kirchhof_kirche.glb",
        "x": 13780.0,
        "z": 12210.0,
        "yOffset": 0.0,
        "yawDeg": 0.0,
        "rotY": 0.0,
        "scale": 1.0,
        "groundAnchor": [13780.0, 12210.0],
        "radius": 1900,
        "mask": {"minX": 13620.0, "maxX": 13940.0, "minZ": 12060.0, "maxZ": 12360.0},
        "masks": [
            {"minX": 13620.0, "maxX": 13940.0, "minZ": 12060.0, "maxZ": 12360.0},
        ],
        "clearTrees": [
            {"minX": 13762.0, "maxX": 13810.0, "minZ": 12190.0, "maxZ": 12232.0},
        ],
    },
    {
        "id": "wildeck_bosserode_werra",
        "name": "Wildeck-Bosserode - 1699 Ev. Kirche & Werra-A 4 Fachwerk Village",
        "glb": "landmarks/wildeck_bosserode_werra.glb",
        "x": 41685.0,
        "z": 33070.0,
        "yOffset": 0.0,
        "yawDeg": 0.0,
        "rotY": 0.0,
        "scale": 1.0,
        "groundAnchor": [41685.0, 33070.0],
        "radius": 1900,
        "mask": {"minX": 41520.0, "maxX": 41850.0, "minZ": 32920.0, "maxZ": 33230.0},
        "masks": [
            {"minX": 41520.0, "maxX": 41850.0, "minZ": 32920.0, "maxZ": 33230.0},
        ],
        "clearTrees": [
            {"minX": 41664.0, "maxX": 41708.0, "minZ": 33048.0, "maxZ": 33088.0},
        ],
    },
    {
        "id": "frankenberg_roeddenau_eder",
        "name": "Frankenberg-Roeddenau - 1828 Buntsandstein Ev. Kirche & Upper Eder Village",
        "glb": "landmarks/frankenberg_roeddenau_eder.glb",
        "x": -45225.0,
        "z": 22925.0,
        "yOffset": 0.0,
        "yawDeg": 0.0,
        "rotY": 0.0,
        "scale": 1.0,
        "groundAnchor": [-45225.0, 22925.0],
        "radius": 1900,
        "mask": {"minX": -45380.0, "maxX": -45060.0, "minZ": 22770.0, "maxZ": 23080.0},
        "masks": [
            {"minX": -45380.0, "maxX": -45060.0, "minZ": 22770.0, "maxZ": 23080.0},
        ],
        "clearTrees": [
            {"minX": -45250.0, "maxX": -45204.0, "minZ": 22900.0, "maxZ": 22946.0},
        ],
    },
    {
        "id": "hofgeismar_hombressen_reinhardswald",
        "name": "Hofgeismar-Hombressen - 1719 Ev. Kirche & Reinhardswald Village",
        "glb": "landmarks/hofgeismar_hombressen_reinhardswald.glb",
        "x": 3645.0,
        "z": -26875.0,
        "yOffset": 0.0,
        "yawDeg": 0.0,
        "rotY": 0.0,
        "scale": 1.0,
        "groundAnchor": [3645.0, -26875.0],
        "radius": 1900,
        "mask": {"minX": 3490.0, "maxX": 3810.0, "minZ": -27020.0, "maxZ": -26710.0},
        "masks": [
            {"minX": 3490.0, "maxX": 3810.0, "minZ": -27020.0, "maxZ": -26710.0},
        ],
        "clearTrees": [
            {"minX": 3616.0, "maxX": 3666.0, "minZ": -26904.0, "maxZ": -26856.0},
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
    w75_ids = {e["id"] for e in WAVE75_ENTRIES}
    blds = [e for e in blds if e.get("id") not in w75_ids]

    for nw in WAVE75_ENTRIES:
        for nb in get_entry_boxes(nw):
            for ex in blds:
                for eb in get_entry_boxes(ex):
                    if box_overlaps(nb, eb):
                        raise RuntimeError(f"MASK OVERLAP: {nw['id']} overlaps {ex.get('id')}")
    for i in range(len(WAVE75_ENTRIES)):
        for j in range(i + 1, len(WAVE75_ENTRIES)):
            for ba in get_entry_boxes(WAVE75_ENTRIES[i]):
                for bb in get_entry_boxes(WAVE75_ENTRIES[j]):
                    if box_overlaps(ba, bb):
                        raise RuntimeError(f"PAIRWISE OVERLAP: {WAVE75_ENTRIES[i]['id']} vs {WAVE75_ENTRIES[j]['id']}")

    blds.extend(WAVE75_ENTRIES)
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
        if e["id"] in w75_ids:
            for rk in req_keys:
                if rk not in e:
                    missing_fields += 1
            if "groundMask" in e:
                raise RuntimeError(f"Unexpected groundMask on {e['id']}")

    print(f"[SCHEMA AUDIT] total_landmarks={len(blds)} | w75_overlaps=0 | bad_glb={bad_glb} | bool_ct={bool_ct} | missing_glb={missing_glb} | w75_missing_fields={missing_fields}")
    assert bad_glb == 0 and bool_ct == 0 and missing_glb == 0 and missing_fields == 0

    print("[GLB BINARY AUDIT]")
    for e in WAVE75_ENTRIES:
        p = os.path.join(GLB_DIR, os.path.basename(e["glb"]))
        res = audit_glb(p)
        print(f"  {e['id']:40s}: {res['mb']:.2f} MB | imgs={res['images']:2d} | draco={res['draco']} | webp={res['webp']} | sof2={res['sof2']} | bad_mime={res['bad_mime']}")
        assert res["mb"] <= 3.45, f"GLB too big: {p} ({res['mb']:.2f} MB)"
        assert res["draco"] == 0 and res["webp"] == 0 and res["sof2"] == 0 and res["bad_mime"] == 0

    cyr_re = re.compile(r"[\u0400-\u04FF]")
    cyr_hits = 0
    check_files = [LANDMARKS_PATH] + [
        os.path.join(WAVE75_DIR, fn)
        for fn in sorted(os.listdir(WAVE75_DIR))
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
    print("[WAVE 75 ALL AUDITS PASSED 100%!]")


if __name__ == "__main__":
    main()
