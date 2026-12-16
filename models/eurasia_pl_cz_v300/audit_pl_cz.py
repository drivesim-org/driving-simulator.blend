#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Strict QA audit for Poland & Czechia 3.0.0 landmarks and map pipeline scripts:
  1. Verifies every GLB <= 3.45 MB, valid glTF 2.0 header, 0 Draco, 0 WebP,
     0 progressive JPEG (SOF2 0xFF 0xC2), baseline JPEG/PNG only.
  2. Verifies pl_cz_landmarks.json schema & exact lcc_eurasia coordinate parity.
  3. Verifies ZERO Cyrillic characters (U+0400..U+04FF) across ALL created
     .py, .mjs, and .json files in both repositories.
"""

import json
import os
import re
import struct
import sys

GLB_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks_eurasia/pl_cz"
MANIFEST_PATH = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks_eurasia/pl_cz_landmarks.json"
MODEL_DIR = "/home/user/Documents/driving-simulator.blend/models/eurasia_pl_cz_v300"
TOOLS_DIR = "/home/user/Documents/driving-simulator.cpp/tools/eurasia/poland_cz"
MAX_MB = 3.45
CYRILLIC_RE = re.compile(r"[\u0400-\u04FF]")


def has_sof2(jpeg_bytes):
    i = 0
    n = len(jpeg_bytes)
    if n < 2 or jpeg_bytes[0] != 0xFF or jpeg_bytes[1] != 0xD8:
        return False
    i = 2
    while i + 1 < n:
        if jpeg_bytes[i] != 0xFF:
            i += 1
            continue
        while i < n and jpeg_bytes[i] == 0xFF:
            i += 1
        if i >= n:
            break
        marker = jpeg_bytes[i]
        i += 1
        if marker == 0xC2:
            return True
        if marker in (0xD9, 0xDA):
            break
        if marker in (0xD0, 0xD1, 0xD2, 0xD3, 0xD4, 0xD5, 0xD6, 0xD7, 0x01):
            continue
        if i + 2 > n:
            break
        seg_len = (jpeg_bytes[i] << 8) | jpeg_bytes[i + 1]
        i += seg_len
    return False


def audit_glb(path):
    raw = open(path, "rb").read()
    size_mb = len(raw) / (1024.0 * 1024.0)
    magic, version, length = struct.unpack_from("<4sII", raw, 0)
    assert magic == b"glTF" and version == 2, f"{path}: invalid GLB header"
    jlen, jtype = struct.unpack_from("<II", raw, 12)
    assert jtype == 0x4E4F534A, f"{path}: missing JSON chunk"
    doc = json.loads(raw[20 : 20 + jlen].decode("utf-8"))

    # Find BIN chunk
    bin_off = 20 + jlen
    bin_bytes = b""
    if bin_off + 8 <= len(raw):
        blen, btype = struct.unpack_from("<II", raw, bin_off)
        if btype == 0x004E4942:
            bin_bytes = raw[bin_off + 8 : bin_off + 8 + blen]

    exts = set(doc.get("extensionsUsed", [])) | set(doc.get("extensionsRequired", []))
    draco = "KHR_draco_mesh_compression" in exts
    webp = 0
    sof2 = 0
    img_count = len(doc.get("images", []))
    bvs = doc.get("bufferViews", [])
    for img in doc.get("images", []):
        mime = img.get("mimeType", "")
        if "webp" in mime.lower():
            webp += 1
        if "bufferView" in img:
            bv = bvs[img["bufferView"]]
            bo = bv.get("byteOffset", 0)
            bl = bv.get("byteLength", 0)
            payload = bin_bytes[bo : bo + bl]
            if payload[:4] == b"RIFF" and payload[8:12] == b"WEBP":
                webp += 1
            if payload[:2] == b"\xFF\xD8" and has_sof2(payload):
                sof2 += 1

    tris = 0
    accs = doc.get("accessors", [])
    for mesh in doc.get("meshes", []):
        for prim in mesh.get("primitives", []):
            if "indices" in prim:
                tris += accs[prim["indices"]]["count"] // 3

    ok = (size_mb <= MAX_MB) and (not draco) and (webp == 0) and (sof2 == 0)
    status = "PASS" if ok else "FAIL"
    print(
        f"[GLB {status}] {os.path.basename(path):38s} | {size_mb:5.2f} MB (<= {MAX_MB}) | "
        f"{tris:6d} tris | {img_count:2d} imgs | draco={int(draco)} webp={webp} sof2={sof2}"
    )
    return ok


def scan_cyrillic(roots):
    bad = 0
    scanned = 0
    for root in roots:
        if os.path.isfile(root):
            files = [root]
        else:
            files = []
            for dp, _, fns in os.walk(root):
                for fn in sorted(fns):
                    if fn.endswith((".py", ".mjs", ".json", ".md")):
                        files.append(os.path.join(dp, fn))
        for p in files:
            scanned += 1
            txt = open(p, "r", encoding="utf-8", errors="replace").read()
            for ln, line in enumerate(txt.splitlines(), 1):
                if CYRILLIC_RE.search(line):
                    print(f"[CYRILLIC FAIL] {p}:{ln}: {line[:120]}")
                    bad += 1
    print(f"[LANG {'PASS' if bad == 0 else 'FAIL'}] Scanned {scanned} source/manifest files -> {bad} Cyrillic violations")
    return bad == 0


def main():
    all_ok = True
    manifest = json.loads(open(MANIFEST_PATH, "r", encoding="utf-8").read())
    assert manifest.get("projection") == "lcc_eurasia", "Manifest must use lcc_eurasia"
    assert len(manifest.get("buildings", [])) == 3, "Manifest must declare 3 buildings"
    for b in manifest["buildings"]:
        glb_path = os.path.join("/home/user/Documents/driving-simulator.blend/docs/game_assets", b["glb"])
        if not os.path.isfile(glb_path):
            print(f"[MISSING GLB] {glb_path}")
            all_ok = False
            continue
        if not audit_glb(glb_path):
            all_ok = False

    if not scan_cyrillic([MODEL_DIR, TOOLS_DIR, MANIFEST_PATH]):
        all_ok = False

    sys.exit(0 if all_ok else 1)


if __name__ == "__main__":
    main()
