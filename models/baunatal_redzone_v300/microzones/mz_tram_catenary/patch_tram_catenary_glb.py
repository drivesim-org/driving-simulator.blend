#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
patch_tram_catenary_glb.py -- Deterministic GLB JSON chunk post-patch (no BIN changes):
  1. CatStvoSignsDE: alphaMode BLEND -> MASK (alphaCutoff 0.45) for crisp StVO Z201
     Andreaskreuz cutout without transparency sorting artifacts.
  2. CatSignalHousingDE: attach existing cat_wire_nor normalTexture so all 10/10
     materials carry PBR normalTexture.
  3. Keep GLB header / JSON chunk 4-byte aligned and total size strictly <= 2.20 MiB.

Strictly ASCII / English (zero Cyrillic).
"""

import json
import os
import struct

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
GLB_PATHS = [
    os.path.join(BASE_DIR, "exports", "bz_redzone_tram_catenary.glb"),
    "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks/bz_redzone_tram_catenary.glb",
]


def patch_one(path):
    raw = open(path, "rb").read()
    magic, version, total = struct.unpack_from("<III", raw, 0)
    assert magic == 0x46546C67 and version == 2, f"Bad GLB: {path}"
    jlen, jtype = struct.unpack_from("<II", raw, 12)
    assert jtype == 0x4E4F534A, "Missing JSON chunk"
    jstr = raw[20 : 20 + jlen].decode("utf-8")
    gltf = json.loads(jstr)
    bin_start = 20 + jlen
    blen, btype = struct.unpack_from("<II", raw, bin_start)
    assert btype == 0x004E4942, "Missing BIN chunk"
    bin_chunk = raw[bin_start : bin_start + 8 + blen]

    # Locate wire normal image + texture index
    images = gltf.get("images", [])
    textures = gltf.get("textures", [])
    wire_img_idx = None
    for i, im in enumerate(images):
        if "wire_nor" in (im.get("name") or "").lower():
            wire_img_idx = i
            break
    wire_tex_idx = None
    if wire_img_idx is not None:
        for ti, tx in enumerate(textures):
            if tx.get("source") == wire_img_idx:
                wire_tex_idx = ti
                break
    if wire_tex_idx is None:
        wire_tex_idx = 6

    changed = []
    for mat in gltf.get("materials", []):
        nm = mat.get("name", "")
        if nm == "CatStvoSignsDE":
            if mat.get("alphaMode") != "MASK" or abs(float(mat.get("alphaCutoff", 0.0)) - 0.45) > 1e-3:
                mat["alphaMode"] = "MASK"
                mat["alphaCutoff"] = 0.45
                changed.append("CatStvoSignsDE:alphaMode=MASK")
        if nm == "CatSignalHousingDE" and "normalTexture" not in mat:
            mat["normalTexture"] = {"index": wire_tex_idx, "scale": 0.35}
            changed.append(f"CatSignalHousingDE:normalTexture={wire_tex_idx}")

    jbytes = json.dumps(gltf, separators=(",", ":"), ensure_ascii=True).encode("utf-8")
    while len(jbytes) % 4 != 0:
        jbytes += b" "
    new_total = 12 + 8 + len(jbytes) + len(bin_chunk)
    assert new_total <= int(2.20 * 1048576), f"Patched GLB exceeds 2.20 MiB: {new_total}"
    out = struct.pack("<III", 0x46546C67, 2, new_total)
    out += struct.pack("<II", len(jbytes), 0x4E4F534A)
    out += jbytes
    out += bin_chunk
    tmp = path + ".tmp"
    with open(tmp, "wb") as f:
        f.write(out)
    os.replace(tmp, path)
    print(f"[PATCH] {path}: size={new_total/1048576.0:.4f} MiB changes={changed}")


def main():
    for p in GLB_PATHS:
        if os.path.exists(p):
            patch_one(p)


if __name__ == "__main__":
    main()
