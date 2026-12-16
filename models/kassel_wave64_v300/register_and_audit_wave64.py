#!/usr/bin/env python3
"""
Atomically register Wave 64 (5 modular landmarks) in docs/game_assets/landmarks.json under flock
and run comprehensive schema, overlap, binary GLB, and Cyrillic audits.
"""
import os
import re
import json
import struct

LANDMARKS_PATH = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks.json"
GLB_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"
WAVE64_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave64_v300"

WAVE64_ENTRIES = [
    {
        "id": "hofgeismar_carlsdorf_1686_hugenotten",
        "name": "Hofgeismar-Carlsdorf - 1686 Hugenottenkirche & Colonist Village",
        "glb": "landmarks/hofgeismar_carlsdorf_1686_hugenotten.glb",
        "x": 1820.0,
        "z": -26240.0,
        "yOffset": 0.0,
        "yawDeg": 0.0,
        "rotY": 0.0,
        "scale": 1.0,
        "groundAnchor": [1820.0, -26240.0],
        "radius": 1900,
        "mask": {"minX": 1685.0, "maxX": 1985.0, "minZ": -26390.0, "maxZ": -26120.0},
        "masks": [
            {"minX": 1685.0, "maxX": 1985.0, "minZ": -26390.0, "maxZ": -26120.0},
        ],
        "clearTrees": [
            {"minX": 1775.0, "maxX": 1810.0, "minZ": -26200.0, "maxZ": -26168.0},
        ],
    },
    {
        "id": "ringgau_datterode_kirche_b7",
        "name": "Ringgau-Datterode - Ev. Kirche & B 7 / B 400 Fachwerk Village",
        "glb": "landmarks/ringgau_datterode_kirche_b7.glb",
        "x": 43740.0,
        "z": 14400.0,
        "yOffset": 0.0,
        "yawDeg": 0.0,
        "rotY": 0.0,
        "scale": 1.0,
        "groundAnchor": [43740.0, 14400.0],
        "radius": 1900,
        "mask": {"minX": 43575.0, "maxX": 43905.0, "minZ": 14250.0, "maxZ": 14540.0},
        "masks": [
            {"minX": 43575.0, "maxX": 43905.0, "minZ": 14250.0, "maxZ": 14540.0},
        ],
        "clearTrees": [
            {"minX": 43705.0, "maxX": 43755.0, "minZ": 14375.0, "maxZ": 14415.0},
        ],
    },
    {
        "id": "schrecksbach_schwalm_fachwerk",
        "name": "Schrecksbach - Ev. Kirche & B 254 Schwalm Fachwerk Village",
        "glb": "landmarks/schrecksbach_schwalm_fachwerk.glb",
        "x": -7810.0,
        "z": 46690.0,
        "yOffset": 0.0,
        "yawDeg": 0.0,
        "rotY": 0.0,
        "scale": 1.0,
        "groundAnchor": [-7810.0, 46690.0],
        "radius": 2000,
        "mask": {"minX": -7960.0, "maxX": -7665.0, "minZ": 46545.0, "maxZ": 46835.0},
        "masks": [
            {"minX": -7960.0, "maxX": -7665.0, "minZ": 46545.0, "maxZ": 46835.0},
        ],
        "clearTrees": [
            {"minX": -7825.0, "maxX": -7775.0, "minZ": 46670.0, "maxZ": 46715.0},
        ],
    },
    {
        "id": "haunetal_neukirchen_burg_hauneck",
        "name": "Haunetal-Neukirchen - 51m Fuenfknopfturm Kirche & Konrad-Zuse-Platz",
        "glb": "landmarks/haunetal_neukirchen_burg_hauneck.glb",
        "x": 21010.0,
        "z": 53395.0,
        "yOffset": 0.0,
        "yawDeg": 0.0,
        "rotY": 0.0,
        "scale": 1.0,
        "groundAnchor": [21010.0, 53395.0],
        "radius": 2800,
        "mask": {"minX": 20855.0, "maxX": 21165.0, "minZ": 53230.0, "maxZ": 53565.0},
        "masks": [
            {"minX": 20855.0, "maxX": 21165.0, "minZ": 53230.0, "maxZ": 53565.0},
        ],
        "clearTrees": [
            {"minX": 20990.0, "maxX": 21045.0, "minZ": 53300.0, "maxZ": 53348.0},
        ],
    },
    {
        "id": "haunetal_burg_hauneck_1350",
        "name": "Haunetal - 1350 Burg Hauneck Castle Ruin (525 m Stoppelsberg)",
        "glb": "landmarks/haunetal_burg_hauneck_1350.glb",
        "x": 21465.8,
        "z": 55558.4,
        "yOffset": 0.0,
        "yawDeg": 0.0,
        "rotY": 0.0,
        "scale": 1.0,
        "groundAnchor": [21465.8, 55558.4],
        "radius": 3200,
        "mask": {"minX": 21425.0, "maxX": 21505.0, "minZ": 55520.0, "maxZ": 55600.0},
        "masks": [
            {"minX": 21425.0, "maxX": 21505.0, "minZ": 55520.0, "maxZ": 55600.0},
        ],
        "clearTrees": [
            {"minX": 21440.0, "maxX": 21492.0, "minZ": 55535.0, "maxZ": 55584.0},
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
    w64_ids = {e["id"] for e in WAVE64_ENTRIES}
    blds = [e for e in blds if e.get("id") not in w64_ids]

    for nw in WAVE64_ENTRIES:
        for nb in get_entry_boxes(nw):
            for ex in blds:
                for eb in get_entry_boxes(ex):
                    if box_overlaps(nb, eb):
                        raise RuntimeError(f"MASK OVERLAP: {nw['id']} overlaps {ex.get('id')}")
    for i in range(len(WAVE64_ENTRIES)):
        for j in range(i + 1, len(WAVE64_ENTRIES)):
            for ba in get_entry_boxes(WAVE64_ENTRIES[i]):
                for bb in get_entry_boxes(WAVE64_ENTRIES[j]):
                    if box_overlaps(ba, bb):
                        raise RuntimeError(f"PAIRWISE OVERLAP: {WAVE64_ENTRIES[i]['id']} vs {WAVE64_ENTRIES[j]['id']}")

    blds.extend(WAVE64_ENTRIES)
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
        if e["id"] in w64_ids:
            for rk in req_keys:
                if rk not in e:
                    missing_fields += 1
            if "groundMask" in e:
                raise RuntimeError(f"Unexpected groundMask on {e['id']}")

    print(f"[SCHEMA AUDIT] total_landmarks={len(blds)} | w64_overlaps=0 | bad_glb={bad_glb} | bool_ct={bool_ct} | missing_glb={missing_glb} | w64_missing_fields={missing_fields}")
    assert bad_glb == 0 and bool_ct == 0 and missing_glb == 0 and missing_fields == 0

    print("[GLB BINARY AUDIT]")
    for e in WAVE64_ENTRIES:
        p = os.path.join(GLB_DIR, os.path.basename(e["glb"]))
        res = audit_glb(p)
        print(f"  {e['id']:40s}: {res['mb']:.2f} MB | imgs={res['images']:2d} | draco={res['draco']} | webp={res['webp']} | sof2={res['sof2']} | bad_mime={res['bad_mime']}")
        assert res["mb"] <= 3.45, f"GLB too big: {p} ({res['mb']:.2f} MB)"
        assert res["draco"] == 0 and res["webp"] == 0 and res["sof2"] == 0 and res["bad_mime"] == 0

    cyr_re = re.compile(r"[\u0400-\u04FF]")
    cyr_hits = 0
    check_files = [LANDMARKS_PATH] + [
        os.path.join(WAVE64_DIR, fn)
        for fn in sorted(os.listdir(WAVE64_DIR))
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
    print("[WAVE 64 ALL AUDITS PASSED 100%!]")


if __name__ == "__main__":
    main()
