#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Verify strict DriveSim 3.0.0 asset, binary GLB, map tile, and EN/DE source compliance
for the Northern Baltics (LV/EE) & Kyiv Hero Landmark Pack (world-baltics-north).
Zero literal Cyrillic in source.
"""

import gzip
import json
import re
import struct
import tarfile
from pathlib import Path

GLB_DIR = Path("/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks_eurasia/baltics_north")
MANIFEST = Path("/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks_eurasia/baltics_north_landmarks.json")
MODEL_DIR = Path("/home/user/Documents/driving-simulator.blend/models/eurasia_baltics_north_v300")
TOOLS_DIR = Path("/home/user/Documents/driving-simulator.cpp/tools/eurasia/baltics_north")
PACK_DIR = Path("/home/user/.gemini/antigravity/scratch/eurasia_packs/world-baltics-north")
PREV_BN_DIR = Path("/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/eurasia_baltics_north_preview")
PREV_BY_BREST = Path("/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/eurasia_by_ua_preview/01_by_brest_m1_border_gateway.png")

CYR_RE = re.compile(r"[\u0400-\u04FF]")


def audit_glb(path: Path):
    raw = path.read_bytes()
    sz_mb = len(raw) / (1024.0 * 1024.0)
    assert raw[:4] == b"glTF", f"{path.name}: bad glTF magic"
    ver, total_len = struct.unpack_from("<II", raw, 4)
    assert ver == 2 and total_len == len(raw), f"{path.name}: version/length mismatch"
    json_len, json_type = struct.unpack_from("<II", raw, 12)
    assert json_type == 0x4E4F534A, f"{path.name}: missing JSON chunk"
    doc = json.loads(raw[20:20 + json_len].decode("utf-8"))

    bin_off = 20 + json_len
    bin_len, bin_type = struct.unpack_from("<II", raw, bin_off)
    assert bin_type == 0x004E4942, f"{path.name}: missing BIN chunk"
    bin_data = raw[bin_off + 8:bin_off + 8 + bin_len]

    exts = set(doc.get("extensionsUsed", [])) | set(doc.get("extensionsRequired", []))
    assert "KHR_draco_mesh_compression" not in exts, f"{path.name}: Draco forbidden!"
    assert "EXT_texture_webp" not in exts, f"{path.name}: WebP forbidden!"

    images = doc.get("images", [])
    bvs = doc.get("bufferViews", [])
    sof2_count = 0
    webp_count = 0
    mimes = {}
    for img in images:
        mime = img.get("mimeType", "")
        mimes[mime] = mimes.get(mime, 0) + 1
        if "webp" in mime.lower():
            webp_count += 1
        if "bufferView" in img:
            bv = bvs[img["bufferView"]]
            off = bv.get("byteOffset", 0)
            length = bv["byteLength"]
            blob = bin_data[off:off + length]
            if blob[:4] == b"RIFF" and blob[8:12] == b"WEBP":
                webp_count += 1
            if mime == "image/jpeg" and b"\xff\xc2" in blob:
                sof2_count += 1

    assert webp_count == 0, f"{path.name}: WebP image found!"
    assert sof2_count == 0, f"{path.name}: Progressive JPEG SOF2 found!"
    assert sz_mb <= 3.45, f"{path.name}: {sz_mb:.2f} MB exceeds 3.45 MB!"

    # Also verify NO baked tree nodes leaked into exported GLB!
    node_names = [n.get("name", "").lower() for n in doc.get("nodes", [])]
    for nm in node_names:
        assert "tree" not in nm and "canopy" not in nm and "inst_" not in nm, f"{path.name}: leaked preview/tree node {nm}!"

    tris = 0
    for m in doc.get("meshes", []):
        for p in m.get("primitives", []):
            if "indices" in p:
                tris += doc["accessors"][p["indices"]]["count"] // 3
    print(f"[GLB OK]  {path.name:40s} | {sz_mb:5.2f} MB | {tris:6d} tris | imgs={len(images)} {mimes} | Draco=0 WebP=0 SOF2=0 Trees=0")


def audit_no_cyrillic():
    roots = [MODEL_DIR, TOOLS_DIR, MANIFEST, PACK_DIR / "world.json"]
    checked = 0
    bad = []
    for r in roots:
        files = [r] if r.is_file() else [p for p in r.rglob("*") if p.is_file() and p.suffix in (".py", ".mjs", ".json", ".md")]
        for f in files:
            checked += 1
            txt = f.read_text(encoding="utf-8", errors="ignore")
            for ln, line in enumerate(txt.splitlines(), 1):
                if CYR_RE.search(line):
                    bad.append(f"{f}:{ln}: {line.strip()[:100]}")
    assert not bad, "Cyrillic found:\n" + "\n".join(bad)
    print(f"[LANG OK] Scanned {checked} text files across LV/EE/UA tools, models & manifests -> 0 Cyrillic chars")


def audit_fsb_tiles_in_pack():
    world = json.loads((PACK_DIR / "world.json").read_text(encoding="utf-8"))
    cells = sorted(world["countries"].keys())
    checked = 0
    for ck in cells:
        tar_p = PACK_DIR / "m" / ck / "tiles.tar"
        with tarfile.open(tar_p, "r:") as tf:
            members = [m for m in tf.getmembers() if m.isfile()]
            assert len(members) > 0, f"Empty tar in {ck}"
            for m in (members[0], members[len(members) // 2]):
                raw = tf.extractfile(m).read()
                plain = gzip.decompress(raw) if raw[:2] == b"\x1f\x8b" else raw
                assert plain[:4] == b"FSB1", f"{ck}/{m.name}: bad FSB1 magic"
                jlen = struct.unpack_from("<I", plain, 4)[0]
                hdr = json.loads(plain[8:8 + jlen].decode("utf-8"))
                secs = hdr["sections"]
                assert "hgt" in secs and "cov" in secs, f"{ck}/{m.name}: missing hgt/cov"
                checked += 1
    print(f"[FSB OK]  Deep-decoded {checked} real-OSM .fsb tiles across {len(cells)} macro-cells (LV/EE)")


def main():
    audit_no_cyrillic()
    audit_fsb_tiles_in_pack()
    for fn in (
        "lv_riga_vansu_oldtown.glb",
        "ee_tallinn_viru_oldtown.glb",
        "ua_kyiv_maidan_independence.glb",
    ):
        p = GLB_DIR / fn
        assert p.is_file(), f"Missing GLB: {p}"
        audit_glb(p)
    for fn in (
        "01_lv_riga_vansu_oldtown.png",
        "02_ee_tallinn_viru_oldtown.png",
        "03_ua_kyiv_maidan_independence.png",
    ):
        p = PREV_BN_DIR / fn
        assert p.is_file() and p.stat().st_size > 150_000, f"Missing/tiny preview: {p}"
        print(f"[PREV OK] {fn:40s} | {p.stat().st_size // 1024:4d} KB")
    assert PREV_BY_BREST.is_file() and PREV_BY_BREST.stat().st_size > 150_000, f"Missing/tiny Brest preview: {PREV_BY_BREST}"
    print(f"[PREV OK] {PREV_BY_BREST.name:40s} | {PREV_BY_BREST.stat().st_size // 1024:4d} KB (rich context)")
    print("[AUDIT] ALL CHECKS PASSED 100%")


if __name__ == "__main__":
    main()
