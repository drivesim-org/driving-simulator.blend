#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
KS-023 Cycle 6 helper: build a sector-owned autumn golden-beech LOD1 tree GLB
(`docs/game_assets/landmarks/ks023_tree_cool_beech_lod1.glb`) by recolouring the
CC0 native `tree_broadleaf_lod1.glb` foliage atlas into warm golden/olive-ochre
autumn tones (matching the real late-summer/early-autumn beech wall on the east
ridge in schw_commons_06.jpg), while keeping the original cutout alpha mask and
bark texture.

Run with the DriveSim venv python (numpy + PIL). Strictly ASCII.
"""
import io
import json
import os
import struct
import sys

import numpy as np
from PIL import Image

ROOT = "/home/user/Projects/drivesim/driving-simulator.blend/docs/game_assets"
SRC = os.path.join(ROOT, "tree_broadleaf_lod1.glb")
DST = os.path.join(ROOT, "landmarks", "ks023_tree_cool_beech_lod1.glb")


def read_glb(path):
    d = open(path, "rb").read()
    magic, ver, total = struct.unpack_from("<III", d, 0)
    assert magic == 0x46546C67
    jl, jt = struct.unpack_from("<II", d, 12)
    js = json.loads(d[20:20 + jl])
    off = 20 + jl
    bl, bt = struct.unpack_from("<II", d, off)
    binb = d[off + 8: off + 8 + bl]
    return js, binb


def write_glb(path, js, binb):
    jbytes = json.dumps(js, separators=(",", ":")).encode("utf-8")
    while len(jbytes) % 4:
        jbytes += b" "
    while len(binb) % 4:
        binb += b"\x00"
    total = 12 + 8 + len(jbytes) + 8 + len(binb)
    with open(path, "wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, total))
        f.write(struct.pack("<II", len(jbytes), 0x4E4F534A))
        f.write(jbytes)
        f.write(struct.pack("<II", len(binb), 0x004E4942))
        f.write(binb)


def recolor_foliage(png_bytes):
    im = Image.open(io.BytesIO(png_bytes)).convert("RGBA")
    a = np.asarray(im).astype(np.float32)
    rgb = a[..., :3]
    # Perceived luminance of the original leaf pixels (green maple foliage)
    lum = 0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]
    # Normalised luminance 0..1 (original opaque leaves span lum ~62..174, median 111)
    t = np.clip((lum - 40.0) / 140.0, 0.0, 1.0)
    # Autumn golden-beech ramp: deep russet-olive -> warm amber-ochre -> pale sunlit gold
    # R > G > B throughout so the rendered canopy reads warm olive/ochre-brown.
    # Cycle 6b: brighten to sunlit golden-beech albedo so the engine's self-shadowed canopies
    # render near the reference photo's warm sunlit ochre-olive (ref tree pixels RGB ~ (109,93,63)).
    # Cycle 7: brighter sunlit golden/ochre-beech ramp (engine renders self-shadowed crowns ~0.3x texture
    # luminance, so target albedo near sunlit ochre-gold; ref c06 right band tree pixels RGB ~(104,86,53)).
    # Cycle 8: cool grey-green variant for the far-right c10 ridge wall (ref tree pixels RGB ~(62,67,75))
    # Cycle 9: cooler, deeper grey-green/blue-grey ramp so rendered crowns match ref c10 trees RGB ~(62,67,75)
    # Cycle 9b: brighter neutral grey-green/blue-grey (previous 96/122/138 rendered as dark navy, d25 17%)
    r = 138.0 + 34.0 * t
    g = 162.0 + 40.0 * t
    b = 166.0 + 42.0 * t
    out = np.zeros_like(a)
    out[..., 0] = np.clip(r, 0, 255)
    out[..., 1] = np.clip(g, 0, 255)
    out[..., 2] = np.clip(b, 0, 255)
    out[..., 3] = a[..., 3]
    o = Image.fromarray(out.astype(np.uint8), mode="RGBA")
    buf = io.BytesIO()
    o.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


def main():
    js, binb = read_glb(SRC)
    # Rebuild binary buffer with recoloured foliage PNG (bufferView 5) replacing old PNG bytes
    old_png = js["images"][0]
    bv = js["bufferViews"][old_png["bufferView"]]
    start = bv["byteOffset"]
    old_len = bv["byteLength"]
    new_png = recolor_foliage(binb[start:start + old_len])
    delta = len(new_png) - old_len
    # Warm autumn vertex-colour tint for the canopy mesh (accessor 3 = COLOR_0 of foliage primitive).
    # Native broadleaf vertex colours are green-biased (mean 0.62,0.79,0.36); remap to a warm
    # golden-beech multiplier preserving per-vertex brightness variation.
    col_acc = js["accessors"][3]
    col_bv = js["bufferViews"][col_acc["bufferView"]]
    c_off = col_bv.get("byteOffset", 0) + col_acc.get("byteOffset", 0)
    c_n = col_acc["count"]
    cols = np.frombuffer(binb, dtype=np.float32, count=c_n * 3, offset=c_off).reshape(c_n, 3).astype(np.float32)
    q = ((cols[:, 0] / 0.62) + (cols[:, 1] / 0.794) + (cols[:, 2] / 0.36)) / 3.0
    new_cols = np.zeros_like(cols)
    new_cols[:, 0] = np.clip(q * 0.86, 0.0, 1.0)
    new_cols[:, 1] = np.clip(q * 0.98, 0.0, 1.0)
    new_cols[:, 2] = np.clip(q * 1.00, 0.0, 1.0)
    col_bytes = new_cols.astype(np.float32).tobytes()

    # Cycle 7: pre-bake spherical canopy normals (matching the native tree renderer's blendCrownNormals:
    # 0.35 * authored normal + 0.65 * outward radial from crown centre (+0.35 upward)) so the autumn beech
    # crowns shade volumetrically from the sun side instead of showing dark inward-facing leaf facets.
    nor_acc = js["accessors"][1]
    nor_bv = js["bufferViews"][nor_acc["bufferView"]]
    n_off = nor_bv.get("byteOffset", 0) + nor_acc.get("byteOffset", 0)
    n_n = nor_acc["count"]
    nors = np.frombuffer(binb, dtype=np.float32, count=n_n * 3, offset=n_off).reshape(n_n, 3).astype(np.float32).copy()
    pos_acc = js["accessors"][0]
    p_bv = js["bufferViews"][pos_acc["bufferView"]]
    p_off = p_bv.get("byteOffset", 0) + pos_acc.get("byteOffset", 0)
    p_n = pos_acc["count"]
    if p_n == n_n:
        posv = np.frombuffer(binb, dtype=np.float32, count=p_n * 3, offset=p_off).reshape(p_n, 3).astype(np.float32)
        ctr = np.array([0.0, 8.0, 0.0], dtype=np.float32)
        rad = posv - ctr
        rl = np.linalg.norm(rad, axis=1, keepdims=True)
        rad = np.where(rl > 1e-4, rad / np.maximum(rl, 1e-4), np.array([0.0, 1.0, 0.0], dtype=np.float32))
        rad[:, 1] += 0.35
        rad /= np.maximum(np.linalg.norm(rad, axis=1, keepdims=True), 1e-4)
        nl = np.linalg.norm(nors, axis=1, keepdims=True)
        nors = np.where(nl > 1e-4, nors / np.maximum(nl, 1e-4), rad)
        blend = 0.35 * nors + 0.65 * rad
        blend /= np.maximum(np.linalg.norm(blend, axis=1, keepdims=True), 1e-4)
        nor_bytes = blend.astype(np.float32).tobytes()
    else:
        nor_bytes = nors.tobytes()

    # Reassemble buffer: [0:start] + new_png + [start+old_len:]
    # Since the foliage bufferView is the first image and precedes the bark bufferViews,
    # shift all subsequent bufferView offsets by delta.
    # Patch the vertex-colour bytes in the pre-image part of the buffer in place
    pre = bytearray(binb[:start])
    pre[c_off:c_off + len(col_bytes)] = col_bytes
    pre[n_off:n_off + len(nor_bytes)] = nor_bytes
    new_bin = pre + bytearray(new_png) + bytearray(binb[start + old_len:])
    bv["byteLength"] = len(new_png)
    for i, b in enumerate(js["bufferViews"]):
        if i == old_png["bufferView"]:
            continue
        if b["byteOffset"] > start:
            b["byteOffset"] += delta
    # align total buffer length and update buffer size
    while len(new_bin) % 4:
        new_bin += b"\x00"
    js["buffers"][0]["byteLength"] = len(new_bin)

    # Rename materials / nodes / meshes / images so the sector-owned tree asset uses neutral
    # non-native names (avoids any accidental match with native baked-tree tokens).
    names_mat = {"MapleFoliage": "CoolBeechCanopyDE", "MapleBark": "CoolBeechTrunkDE"}
    for m in js.get("materials", []):
        m["name"] = names_mat.get(m.get("name", ""), m.get("name", ""))
    js["materials"][0]["alphaMode"] = "MASK"
    js["materials"][0]["alphaCutoff"] = 0.56  # Cycle 7: thin crown density so sunlit sky shows through & self-shadow drops
    js["materials"][0]["doubleSided"] = True
    js["materials"][0]["pbrMetallicRoughness"]["roughnessFactor"] = 0.88  # keep PBR skinmat path (0.97 fell back to darker lambert)
    js["materials"][0]["pbrMetallicRoughness"]["metallicFactor"] = 0.0
    for n in js.get("nodes", []):
        if n.get("name") == "Maple_Canopy_LOD1":
            n["name"] = "CoolBeechCanopy_LOD1"
        elif n.get("name") == "Maple_Trunk_LOD1":
            n["name"] = "CoolBeechTrunk_LOD1"
    for m in js.get("meshes", []):
        if m.get("name") == "MapleFoliage_LOD1":
            m["name"] = "CoolBeechCanopy_LOD1"
        elif m.get("name") == "MapleWood_LOD1":
            m["name"] = "CoolBeechTrunk_LOD1"
    js["images"][0]["name"] = "ks023_cool_beech_foliage_rgba"
    js["images"][1]["name"] = "ks023_cool_beech_bark"

    os.makedirs(os.path.dirname(DST), exist_ok=True)
    write_glb(DST, js, bytes(new_bin))
    print(f"[cool_beech] wrote {DST} ({os.path.getsize(DST)/1048576.0:.4f} MiB) old_png={old_len} new_png={len(new_png)}")


if __name__ == "__main__":
    main()
