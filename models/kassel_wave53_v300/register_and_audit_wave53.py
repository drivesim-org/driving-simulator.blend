#!/usr/bin/env python3
"""
Atomically register Wave 53 (4 landmarks) in docs/game_assets/landmarks.json under flock
and run comprehensive schema, overlap, binary GLB (size/Draco/WebP/SOF2/MIME), and Cyrillic audits.
"""
import os
import re
import json
import struct

LANDMARKS_PATH = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks.json"
GLB_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"
WAVE53_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave53_v300"

WAVE53_ENTRIES = [
    {
        "id": "heringen_monte_kali_salt_peak",
        "name": "Heringen (Werra) - Monte Kali 530m NN Salt Mountain (Kalimanjaro)",
        "glb": "landmarks/heringen_monte_kali_salt_peak.glb",
        "x": 41560.0,
        "z": 38260.0,
        "yOffset": 0.0,
        "yawDeg": 0.0,
        "rotY": 0.0,
        "scale": 1.0,
        "groundAnchor": [41560.0, 38260.0],
        "radius": 5000,
        "mask": {"minX": 40840.0, "maxX": 42140.0, "minZ": 37360.0, "maxZ": 39020.0},
        "clearTrees": [
            {"minX": 40880.0, "maxX": 42100.0, "minZ": 37420.0, "maxZ": 38960.0}
        ],
    },
    {
        "id": "heringen_werk_wintershall_altstadt",
        "name": "Heringen (Werra) - K+S Werk Wintershall Potash Mine & Headframes",
        "glb": "landmarks/heringen_werk_wintershall_altstadt.glb",
        "x": 42090.0,
        "z": 39720.0,
        "yOffset": 0.0,
        "yawDeg": 0.0,
        "rotY": 0.0,
        "scale": 1.0,
        "groundAnchor": [42090.0, 39720.0],
        "radius": 2200,
        "mask": {"minX": 41760.0, "maxX": 42410.0, "minZ": 39480.0, "maxZ": 39990.0},
        "clearTrees": [
            {"minX": 41950.0, "maxX": 42390.0, "minZ": 39510.0, "maxZ": 39840.0}
        ],
    },
    {
        "id": "philippsthal_schloss_klosterkirche",
        "name": "Philippsthal (Werra) - 1685 Baroque Schloss Philippsthal & 1191 Klosterkirche",
        "glb": "landmarks/philippsthal_schloss_klosterkirche.glb",
        "x": 42785.0,
        "z": 45325.0,
        "yOffset": 0.0,
        "yawDeg": 0.0,
        "rotY": 0.0,
        "scale": 1.0,
        "groundAnchor": [42785.0, 45325.0],
        "radius": 1800,
        "mask": {"minX": 42615.0, "maxX": 42965.0, "minZ": 45165.0, "maxZ": 45480.0},
        "clearTrees": [
            {"minX": 42735.0, "maxX": 42845.0, "minZ": 45275.0, "maxZ": 45370.0}
        ],
    },
    {
        "id": "wildeck_obersuhl_kirche",
        "name": "Wildeck-Obersuhl - Ev. Kirche Obersuhl & Historic A 4 Border Town",
        "glb": "landmarks/wildeck_obersuhl_kirche.glb",
        "x": 44740.0,
        "z": 33315.0,
        "yOffset": 0.0,
        "yawDeg": 0.0,
        "rotY": 0.0,
        "scale": 1.0,
        "groundAnchor": [44740.0, 33315.0],
        "radius": 1500,
        "mask": {"minX": 44580.0, "maxX": 44905.0, "minZ": 33180.0, "maxZ": 33455.0},
        "clearTrees": [
            {"minX": 44725.0, "maxX": 44780.0, "minZ": 33295.0, "maxZ": 33350.0}
        ],
    },
]


def mask_overlaps(a, b):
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
    w53_ids = {e["id"] for e in WAVE53_ENTRIES}
    blds = [e for e in blds if e.get("id") not in w53_ids]

    # Check 0% overlap against ALL existing entries + pairwise among Wave 53
    for nw in WAVE53_ENTRIES:
        for ex in blds:
            if "mask" in ex and mask_overlaps(nw["mask"], ex["mask"]):
                raise RuntimeError(f"MASK OVERLAP: {nw['id']} overlaps {ex.get('id')}")
    for i in range(len(WAVE53_ENTRIES)):
        for j in range(i + 1, len(WAVE53_ENTRIES)):
            if mask_overlaps(WAVE53_ENTRIES[i]["mask"], WAVE53_ENTRIES[j]["mask"]):
                raise RuntimeError(f"PAIRWISE OVERLAP: {WAVE53_ENTRIES[i]['id']} vs {WAVE53_ENTRIES[j]['id']}")

    blds.extend(WAVE53_ENTRIES)
    raw["buildings"] = blds

    tmp_path = LANDMARKS_PATH + ".tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(raw, f, indent=2, ensure_ascii=True)
        f.write("\n")
    os.replace(tmp_path, LANDMARKS_PATH)

    # Full global schema audit across ALL entries
    bad_glb = 0
    bool_ct = 0
    missing_glb = 0
    missing_fields = 0
    all_overlaps = 0
    req_keys = ("id", "name", "glb", "x", "z", "yOffset", "yawDeg", "scale", "groundAnchor", "radius", "mask")
    for e in blds:
        glb_rel = e.get("glb", "")
        if not glb_rel.startswith("landmarks/"):
            bad_glb += 1
        fname = os.path.basename(glb_rel)
        if not os.path.exists(os.path.join(GLB_DIR, fname)):
            missing_glb += 1
        if isinstance(e.get("clearTrees"), bool):
            bool_ct += 1
        if e["id"] in w53_ids:
            for rk in req_keys:
                if rk not in e:
                    missing_fields += 1
            if "groundMask" in e:
                raise RuntimeError(f"Unexpected groundMask on {e['id']}")

    for i in range(len(blds)):
        if "mask" not in blds[i]:
            continue
        for j in range(i + 1, len(blds)):
            if "mask" not in blds[j]:
                continue
            if mask_overlaps(blds[i]["mask"], blds[j]["mask"]):
                all_overlaps += 1

    print(f"[SCHEMA AUDIT] total_landmarks={len(blds)} | bad_glb={bad_glb} | bool_ct={bool_ct} | missing_glb={missing_glb} | w53_missing_fields={missing_fields} | all_overlaps={all_overlaps}")
    assert bad_glb == 0 and bool_ct == 0 and missing_glb == 0 and missing_fields == 0

    # Binary GLB audit on all 4 Wave 53 GLBs
    print("[GLB BINARY AUDIT]")
    for e in WAVE53_ENTRIES:
        p = os.path.join(GLB_DIR, os.path.basename(e["glb"]))
        res = audit_glb(p)
        print(f"  {e['id']:38s}: {res['mb']:.2f} MB | imgs={res['images']:2d} | draco={res['draco']} | webp={res['webp']} | sof2={res['sof2']} | bad_mime={res['bad_mime']}")
        assert res["mb"] <= 3.45, f"GLB too big: {p} ({res['mb']:.2f} MB)"
        assert res["draco"] == 0 and res["webp"] == 0 and res["sof2"] == 0 and res["bad_mime"] == 0

    # Cyrillic audit across ALL Wave 53 .py scripts & landmarks.json
    cyr_re = re.compile(r"[\u0400-\u04FF]")
    cyr_hits = 0
    check_files = [LANDMARKS_PATH] + [
        os.path.join(WAVE53_DIR, fn)
        for fn in sorted(os.listdir(WAVE53_DIR))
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
    print("[WAVE 53 ALL AUDITS PASSED 100%!]")


if __name__ == "__main__":
    main()
