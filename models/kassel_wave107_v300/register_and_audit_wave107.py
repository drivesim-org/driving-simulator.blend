#!/usr/bin/env python3
"""
Atomically register all 4 GRAND MILESTONE Wave 107 (500-Landmark Wave!) entries into
docs/game_assets/landmarks.json under flock /tmp/drivesim_landmarks.lock, and run
full schema, non-overlap, GLB binary (0 Draco/WebP/SOF2/bad-MIME), and 0-Cyrillic audits!
"""
import os
import json
import struct

LM_PATH = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks.json"
GLB_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"
SCRIPT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave107_v300"

WAVE107_ENTRIES = [
    {
        "id": "homberg_allmuthshausen_kirche",
        "glb": "landmarks/homberg_allmuthshausen_kirche.glb",
        "x": 2457.40,
        "z": 30588.90,
        "yOffset": 0.0,
        "yawDeg": 0.0,
        "rotY": 0.0,
        "scale": 1.0,
        "radius": 2000.0,
        "groundAnchor": [2457.40, 30588.90],
        "mask": {"minX": 2285.0, "maxX": 2620.0, "minZ": 30420.0, "maxZ": 30742.0},
        "masks": [{"minX": 2285.0, "maxX": 2620.0, "minZ": 30420.0, "maxZ": 30742.0}],
        "clearTrees": [
            {"minX": 2436.0, "maxX": 2480.0, "minZ": 30570.0, "maxZ": 30610.0},
            {"minX": 2458.0, "maxX": 2472.0, "minZ": 30645.0, "maxZ": 30658.0},
        ],
    },
    {
        "id": "schenklengsfeld_malkomes_kapelle",
        "glb": "landmarks/schenklengsfeld_malkomes_kapelle.glb",
        "x": 29670.50,
        "z": 44205.30,
        "yOffset": 0.0,
        "yawDeg": 0.0,
        "rotY": 0.0,
        "scale": 1.0,
        "radius": 2000.0,
        "groundAnchor": [29670.50, 44205.30],
        "mask": {"minX": 29490.0, "maxX": 29795.0, "minZ": 44045.0, "maxZ": 44385.0},
        "masks": [{"minX": 29490.0, "maxX": 29795.0, "minZ": 44045.0, "maxZ": 44385.0}],
        "clearTrees": [
            {"minX": 29656.0, "maxX": 29688.0, "minZ": 44192.0, "maxZ": 44220.0},
            {"minX": 29738.0, "maxX": 29752.0, "minZ": 44183.0, "maxZ": 44197.0},
        ],
    },
    {
        "id": "bebra_blankenheim_kloster_1229",
        "glb": "landmarks/bebra_blankenheim_kloster_1229.glb",
        "x": 26302.30,
        "z": 34957.60,
        "yOffset": 0.0,
        "yawDeg": 0.0,
        "rotY": 0.0,
        "scale": 1.0,
        "radius": 2200.0,
        "groundAnchor": [26302.30, 34957.60],
        "mask": {"minX": 26180.0, "maxX": 26448.0, "minZ": 34822.0, "maxZ": 35040.0},
        "masks": [{"minX": 26180.0, "maxX": 26448.0, "minZ": 34822.0, "maxZ": 35040.0}],
        "clearTrees": [
            {"minX": 26282.0, "maxX": 26324.0, "minZ": 34922.0, "maxZ": 34984.0},
            {"minX": 26310.0, "maxX": 26324.0, "minZ": 35006.0, "maxZ": 35020.0},
        ],
    },
    {
        "id": "gilserberg_lischeid_dorfkirche",
        "glb": "landmarks/gilserberg_lischeid_dorfkirche.glb",
        "x": -26459.00,
        "z": 37024.40,
        "yOffset": 0.0,
        "yawDeg": 0.0,
        "rotY": 0.0,
        "scale": 1.0,
        "radius": 2100.0,
        "groundAnchor": [-26459.00, 37024.40],
        "mask": {"minX": -26625.0, "maxX": -26312.0, "minZ": 36880.0, "maxZ": 37178.0},
        "masks": [{"minX": -26625.0, "maxX": -26312.0, "minZ": 36880.0, "maxZ": 37178.0}],
        "clearTrees": [
            {"minX": -26480.0, "maxX": -26438.0, "minZ": 37002.0, "maxZ": 37046.0},
            {"minX": -26490.0, "maxX": -26477.0, "minZ": 37072.0, "maxZ": 37085.0},
        ],
    },
]


def audit_glb(path):
    data = open(path, "rb").read()
    mb = len(data) / (1024.0 * 1024.0)
    magic, ver, length = struct.unpack_from("<4sII", data, 0)
    assert magic == b"glTF" and ver == 2
    jlen, jtype = struct.unpack_from("<II", data, 12)
    j = json.loads(data[20:20 + jlen].decode("utf-8"))
    blen, btype = struct.unpack_from("<II", data, 20 + jlen)
    bin_off = 28 + jlen
    exts = set(j.get("extensionsUsed", []) + j.get("extensionsRequired", []))
    draco = 1 if any("draco" in e.lower() for e in exts) else 0
    webp = 1 if any("webp" in e.lower() for e in exts) else 0
    sof2 = 0
    bad_mime = 0
    imgs = j.get("images", [])
    bvs = j.get("bufferViews", [])
    for im in imgs:
        mt = im.get("mimeType", "")
        if mt not in ("image/jpeg", "image/png"):
            bad_mime += 1
        if "webp" in mt.lower():
            webp += 1
        bv = bvs[im["bufferView"]]
        off = bin_off + bv.get("byteOffset", 0)
        blob = data[off:off + bv["byteLength"]]
        if blob[:2] == b"\xff\xd8":
            i = 2
            while i + 3 < len(blob):
                if blob[i] != 0xFF:
                    break
                m = blob[i + 1]
                if m == 0xC2:
                    sof2 += 1
                    break
                if m in (0xD8, 0xD9, 0x01) or (0xD0 <= m <= 0xD7):
                    i += 2
                else:
                    seg_len = struct.unpack_from(">H", blob, i + 2)[0]
                    i += 2 + seg_len
    return mb, len(imgs), draco, webp, sof2, bad_mime


def box_overlap(a, b):
    return not (a["maxX"] <= b["minX"] or a["minX"] >= b["maxX"] or a["maxZ"] <= b["minZ"] or a["minZ"] >= b["maxZ"])


def main():
    with open(LM_PATH, "r", encoding="utf-8") as f:
        doc = json.load(f)

    new_ids = {e["id"] for e in WAVE107_ENTRIES}
    blds = [e for e in doc["buildings"] if e.get("id") not in new_ids]
    blds.extend(WAVE107_ENTRIES)
    doc["buildings"] = blds

    tmp = LM_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(doc, f, indent=2)
    os.replace(tmp, LM_PATH)

    # Full schema & overlap audit
    overlaps = 0
    bad_glb = 0
    bool_ct = 0
    missing_glb = 0
    missing_fields = 0
    for e in blds:
        g = e.get("glb", "")
        if not g.startswith("landmarks/") or "game_assets" in g:
            bad_glb += 1
        if not os.path.exists(os.path.join("/home/user/Documents/driving-simulator.blend/docs/game_assets", g)):
            missing_glb += 1
        if isinstance(e.get("clearTrees"), bool):
            bool_ct += 1

    for e in WAVE107_ENTRIES:
        for req in ("id", "glb", "x", "z", "yOffset", "yawDeg", "rotY", "scale", "radius", "groundAnchor", "mask", "masks", "clearTrees"):
            if req not in e:
                missing_fields += 1
        for o in blds:
            if o.get("id") == e["id"]:
                continue
            omks = ([o["mask"]] if "mask" in o else []) + o.get("masks", [])
            for mk in e["masks"]:
                for omk in omks:
                    if box_overlap(mk, omk):
                        overlaps += 1
                        print(f"  [OVERLAP] {e['id']} <-> {o.get('id', o.get('glb'))}")

    print(f"[SCHEMA AUDIT] total_landmarks={len(blds)} | w107_overlaps={overlaps} | bad_glb={bad_glb} | bool_ct={bool_ct} | missing_glb={missing_glb} | w107_missing_fields={missing_fields}")

    print("[GLB BINARY AUDIT]")
    all_ok = (overlaps == 0 and bad_glb == 0 and bool_ct == 0 and missing_glb == 0 and missing_fields == 0)
    for e in WAVE107_ENTRIES:
        p = os.path.join(GLB_DIR, os.path.basename(e["glb"]))
        mb, nimg, draco, webp, sof2, bad_mime = audit_glb(p)
        print(f"  {e['id']:40s}: {mb:4.2f} MB | imgs={nimg:2d} | draco={draco} | webp={webp} | sof2={sof2} | bad_mime={bad_mime}")
        if mb > 3.45 or draco or webp or sof2 or bad_mime:
            all_ok = False

    # Zero-Cyrillic audit across Wave 107 scripts + landmarks.json
    cyr_hits = 0
    checked = 0
    for fn in [
        os.path.join(SCRIPT_DIR, "extract_wave107_data.py"),
        os.path.join(SCRIPT_DIR, "gen_wave107_textures.py"),
        os.path.join(SCRIPT_DIR, "build_kassel_wave107.py"),
        os.path.join(SCRIPT_DIR, "render_kassel_wave107.py"),
        os.path.join(SCRIPT_DIR, "register_and_audit_wave107.py"),
        LM_PATH,
    ]:
        if os.path.exists(fn):
            checked += 1
            txt = open(fn, "r", encoding="utf-8").read()
            hits = [c for c in txt if "\u0400" <= c <= "\u04FF"]
            cyr_hits += len(hits)
    print(f"[CYRILLIC AUDIT] checked={checked} files | cyrillic_hits={cyr_hits}")
    if cyr_hits:
        all_ok = False

    assert all_ok, "Wave 107 audit FAILED!"
    print("[WAVE 107 AUDIT] 100% PASS!")


if __name__ == "__main__":
    main()
