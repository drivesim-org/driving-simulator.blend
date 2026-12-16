#!/usr/bin/env python3
"""
Validate, compact (strictly <= 3.45 MiB, baseline JPEG/PNG ONLY, 0 Draco, 0 WebP, 0 SOF2),
deploy to docs/game_assets/landmarks/, and atomically register Big-4 German Hero Landmarks
in docs/game_assets/landmarks.json under flock /tmp/drivesim_landmarks.lock.
"""

import fcntl
import io
import json
import os
import shutil
import struct
from PIL import Image

OUT_DIR = "/home/user/Documents/driving-simulator.blend/models/germany_hero_landmarks/out"
DEPLOY_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"
LANDMARKS_JSON = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks.json"
LOCK_PATH = "/tmp/drivesim_landmarks.lock"
MAX_BYTES = int(3.45 * 1024 * 1024)

HERO_ENTRIES = [
    {
        "id": "de_berlin_brandenburger_tor",
        "name": "Brandenburger Tor & Pariser Platz (Berlin)",
        "glb": "landmarks/de_berlin_brandenburger_tor.glb",
        "x": 268204.75,
        "z": -147170.70,
        "yOffset": 0.0,
        "yawDeg": 0.0,
        "scale": 1.0,
        "groundAnchor": [268204.75, -147170.70],
        "radius": 1200.0,
        "mask": {"minX": 268184.0, "maxX": 268228.0, "minZ": -147209.0, "maxZ": -147132.0},
        "clearTrees": [
            {"minX": 268184.0, "maxX": 268228.0, "minZ": -147209.0, "maxZ": -147132.0}
        ],
    },
    {
        "id": "de_berlin_fernsehturm",
        "name": "Berliner Fernsehturm (368 m) & Urania-Weltzeituhr (Alexanderplatz)",
        "glb": "landmarks/de_berlin_fernsehturm.glb",
        "x": 270312.63,
        "z": -147792.36,
        "yOffset": 0.0,
        "yawDeg": 0.0,
        "scale": 1.0,
        "groundAnchor": [270312.63, -147792.36],
        "radius": 4500.0,
        "mask": {"minX": 270282.0, "maxX": 270343.0, "minZ": -147823.0, "maxZ": -147762.0},
        "masks": [
            {"minX": 270282.0, "maxX": 270343.0, "minZ": -147823.0, "maxZ": -147762.0},
            {"minX": 270565.0, "maxX": 270581.0, "minZ": -147854.0, "maxZ": -147838.0},
        ],
        "clearTrees": [
            {"minX": 270280.0, "maxX": 270345.0, "minZ": -147825.0, "maxZ": -147760.0},
            {"minX": 270564.0, "maxX": 270582.0, "minZ": -147855.0, "maxZ": -147837.0},
        ],
    },
    {
        "id": "de_frankfurt_skyline_main",
        "name": "Frankfurt am Main Skyline Trio (Commerzbank, Main Tower, Eurotower & Euro-Skulptur)",
        "glb": "landmarks/de_frankfurt_skyline_main.glb",
        "x": -51671.90,
        "z": 126191.77,
        "yOffset": 0.0,
        "yawDeg": 0.0,
        "scale": 1.0,
        "groundAnchor": [-51671.90, 126191.77],
        "radius": 3800.0,
        "mask": {"minX": -51702.0, "maxX": -51622.0, "minZ": 126134.0, "maxZ": 126214.0},
        "masks": [
            {"minX": -51702.0, "maxX": -51622.0, "minZ": 126134.0, "maxZ": 126214.0},
            {"minX": -51854.0, "maxX": -51782.0, "minZ": 125979.0, "maxZ": 126051.0},
            {"minX": -51713.0, "maxX": -51652.0, "minZ": 126295.0, "maxZ": 126355.0},
            {"minX": -51644.0, "maxX": -51623.0, "minZ": 126334.0, "maxZ": 126354.0},
        ],
        "clearTrees": [
            {"minX": -51702.0, "maxX": -51622.0, "minZ": 126134.0, "maxZ": 126214.0},
            {"minX": -51854.0, "maxX": -51782.0, "minZ": 125979.0, "maxZ": 126051.0},
            {"minX": -51713.0, "maxX": -51652.0, "minZ": 126295.0, "maxZ": 126355.0},
            {"minX": -51644.0, "maxX": -51623.0, "minZ": 126334.0, "maxZ": 126354.0},
        ],
    },
    {
        "id": "de_koeln_dom_hohenzollern",
        "name": "Koelner Dom (157.4 m) & Hohenzollernbruecke West Portal (Cologne)",
        "glb": "landmarks/de_koeln_dom_hohenzollern.glb",
        "x": -170671.39,
        "z": 31615.22,
        "yOffset": 0.0,
        "yawDeg": 0.0,
        "scale": 1.0,
        "groundAnchor": [-170671.39, 31615.22],
        "radius": 3800.0,
        "mask": {"minX": -170736.0, "maxX": -170589.0, "minZ": 31567.0, "maxZ": 31663.0},
        "masks": [
            {"minX": -170736.0, "maxX": -170589.0, "minZ": 31567.0, "maxZ": 31663.0},
            {"minX": -170449.0, "maxX": -170425.0, "minZ": 31601.0, "maxZ": 31639.0},
        ],
        "clearTrees": [
            {"minX": -170738.0, "maxX": -170587.0, "minZ": 31565.0, "maxZ": 31665.0},
            {"minX": -170452.0, "maxX": -170422.0, "minZ": 31598.0, "maxZ": 31642.0},
        ],
    },
]


def has_sof2(jpeg_bytes: bytes) -> bool:
    i = 2
    n = len(jpeg_bytes)
    while i < n - 3:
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
        seg_len = struct.unpack(">H", jpeg_bytes[i : i + 2])[0]
        i += seg_len
    return False


def compact_and_validate_glb(src_path: str, dst_path: str):
    with open(src_path, "rb") as f:
        raw = f.read()
    magic, version, total_len = struct.unpack("<4sII", raw[:12])
    assert magic == b"glTF" and version == 2, f"Invalid GLB header in {src_path}"
    j_len, j_type = struct.unpack("<I4s", raw[12:20])
    assert j_type == b"JSON"
    gltf = json.loads(raw[20 : 20 + j_len].decode("utf-8"))
    bin_off = 20 + j_len
    b_len, b_type = struct.unpack("<I4s", raw[bin_off : bin_off + 8])
    assert b_type == b"BIN\x00"
    bin_data = raw[bin_off + 8 : bin_off + 8 + b_len]

    # Check extensions (0 Draco, 0 WebP)
    exts = set(gltf.get("extensionsUsed", [])) | set(gltf.get("extensionsRequired", []))
    assert "KHR_draco_mesh_compression" not in exts, f"Draco forbidden in {src_path}"
    assert "EXT_texture_webp" not in exts, f"WebP forbidden in {src_path}"

    # Rebuild BIN buffer guaranteeing baseline JPEG (0 SOF2, <= 1024px) & compact size <= 3.45 MiB
    bvs = gltf.get("bufferViews", [])
    images = gltf.get("images", [])
    img_bv_map = {img["bufferView"]: img for img in images if "bufferView" in img}

    def rebuild(quality: int, max_dim: int):
        new_bin = bytearray()
        new_bvs = []
        for idx, bv in enumerate(bvs):
            off = bv.get("byteOffset", 0)
            ln = bv["byteLength"]
            chunk = bin_data[off : off + ln]
            if idx in img_bv_map:
                im = Image.open(io.BytesIO(chunk))
                if max(im.size) > max_dim:
                    im.thumbnail((max_dim, max_dim), Image.LANCZOS)
                buf = io.BytesIO()
                if im.mode in ("RGBA", "LA"):
                    im.save(buf, format="PNG", optimize=True)
                    img_bv_map[idx]["mimeType"] = "image/png"
                else:
                    im.convert("RGB").save(buf, format="JPEG", quality=quality, progressive=False, optimize=True)
                    img_bv_map[idx]["mimeType"] = "image/jpeg"
                chunk = buf.getvalue()
                if img_bv_map[idx]["mimeType"] == "image/jpeg":
                    assert not has_sof2(chunk), "SOF2 detected after baseline re-encode!"
            # 4-byte align
            while len(new_bin) % 4 != 0:
                new_bin.append(0)
            nbv = dict(bv)
            nbv["byteOffset"] = len(new_bin)
            nbv["byteLength"] = len(chunk)
            new_bin.extend(chunk)
            new_bvs.append(nbv)
        while len(new_bin) % 4 != 0:
            new_bin.append(0)

        g2 = json.loads(json.dumps(gltf))
        g2["bufferViews"] = new_bvs
        g2["buffers"][0]["byteLength"] = len(new_bin)
        j_bytes = json.dumps(g2, separators=(",", ":")).encode("utf-8")
        while len(j_bytes) % 4 != 0:
            j_bytes += b" "
        out = bytearray()
        total = 12 + 8 + len(j_bytes) + 8 + len(new_bin)
        out.extend(struct.pack("<4sII", b"glTF", 2, total))
        out.extend(struct.pack("<I4s", len(j_bytes), b"JSON"))
        out.extend(j_bytes)
        out.extend(struct.pack("<I4s", len(new_bin), b"BIN\x00"))
        out.extend(new_bin)
        return bytes(out)

    # Try high quality first, tighten only if > MAX_BYTES
    chosen = None
    for q, dim in ((85, 1024), (78, 1024), (74, 768), (68, 512)):
        blob = rebuild(q, dim)
        if len(blob) <= MAX_BYTES:
            chosen = (blob, q, dim)
            break
    assert chosen is not None, f"{src_path} exceeded 3.45 MiB even after compaction!"
    blob, q, dim = chosen
    tmp_dst = dst_path + ".tmp"
    with open(tmp_dst, "wb") as f:
        f.write(blob)
    os.replace(tmp_dst, dst_path)

    # Final verification pass on deployed file
    with open(dst_path, "rb") as f:
        ver = f.read()
    jl = struct.unpack("<I", ver[12:16])[0]
    gj = json.loads(ver[20 : 20 + jl].decode("utf-8"))
    bl = struct.unpack("<I", ver[20 + jl : 24 + jl])[0]
    bd = ver[28 + jl : 28 + jl + bl]
    sof2_cnt, webp_cnt = 0, 0
    for im in gj.get("images", []):
        if im.get("mimeType") == "image/webp":
            webp_cnt += 1
        if im.get("mimeType") == "image/jpeg":
            bv = gj["bufferViews"][im["bufferView"]]
            if has_sof2(bd[bv.get("byteOffset", 0) : bv.get("byteOffset", 0) + bv["byteLength"]]):
                sof2_cnt += 1
    assert sof2_cnt == 0 and webp_cnt == 0
    mb = len(ver) / (1024 * 1024)
    print(f"DEPLOYED {os.path.basename(dst_path)}: {mb:.2f} MiB (q={q}, max_dim={dim}, imgs={len(gj.get('images', []))}, SOF2=0, WebP=0, Draco=0)")
    return mb


def boxes_overlap(a, b) -> bool:
    return not (a["maxX"] <= b["minX"] or b["maxX"] <= a["minX"] or a["maxZ"] <= b["minZ"] or b["maxZ"] <= a["minZ"])


def register_atomically():
    os.makedirs(DEPLOY_DIR, exist_ok=True)
    sizes = {}
    for entry in HERO_ENTRIES:
        fname = os.path.basename(entry["glb"])
        src = os.path.join(OUT_DIR, fname)
        dst = os.path.join(DEPLOY_DIR, fname)
        sizes[entry["id"]] = compact_and_validate_glb(src, dst)

    new_ids = {e["id"] for e in HERO_ENTRIES}
    with open(LOCK_PATH, "w") as lf:
        fcntl.flock(lf.fileno(), fcntl.LOCK_EX)
        with open(LANDMARKS_JSON, "r", encoding="utf-8") as f:
            data = json.load(f)
        blds = [b for b in data["buildings"] if b.get("id") not in new_ids]

        # Verify 0 mask overlap against all existing buildings
        for ne in HERO_ENTRIES:
            ne_masks = ne.get("masks", [ne["mask"]])
            for ex in blds:
                ex_masks = ex.get("masks") or ([ex["mask"]] if "mask" in ex else [])
                for m1 in ne_masks:
                    for m2 in ex_masks:
                        if boxes_overlap(m1, m2):
                            raise RuntimeError(f"MASK OVERLAP between {ne['id']} and {ex['id']}: {m1} vs {m2}")

        blds.extend(HERO_ENTRIES)
        data["buildings"] = blds
        tmp_json = LANDMARKS_JSON + ".tmp"
        with open(tmp_json, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=True)
            f.write("\n")
        os.replace(tmp_json, LANDMARKS_JSON)
        fcntl.flock(lf.fileno(), fcntl.LOCK_UN)
        print(f"Atomically registered 4 Big-4 German Hero Landmarks! Total landmarks in landmarks.json: {len(blds)}")
    return sizes


if __name__ == "__main__":
    register_atomically()
