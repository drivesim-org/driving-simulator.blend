#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
gen_textures.py -- Baseline SOF0 JPEG / PNG texture preparation for
bz_redzone_garages_bins_de (Fertiggaragen, Muelltonnenboxen, Fahrrad-Anlehnbuegel).
Reuses THA 5-7 gold-standard texture set and generates crisp anthracite slat maps.
Strictly ASCII/English identifiers and output.
"""

import os
import shutil

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TEX_DIR = os.path.join(BASE_DIR, "textures")
os.makedirs(TEX_DIR, exist_ok=True)

Z7_TEX = "/home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300/z7_theodor_heuss/textures"
WF_TEX = "/home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300/microzones/mz_wayfinding/textures"
PBR_CACHE = "/home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300/pbr_cache_512"


def copy_tex(src, dst_name):
    dst = os.path.join(TEX_DIR, dst_name)
    raw = open(src, "rb").read()
    assert b"\xff\xc2" not in raw, f"SOF2 in {src}"
    shutil.copyfile(src, dst)
    print(f"[tex] copied {dst_name:32s} {len(raw)//1024:4d} KB")


def gen_box_slats():
    """
    Generate crisp 256x256 anthracite/concrete slatted cladding texture
    for German Muelltonnenboxen (horizontal louvre slats + vertical joint).
    """
    W = 256
    arr = np.zeros((W, W, 3), dtype=np.float32)
    rng = np.random.default_rng(20261216)
    n_slats = 8
    slat_h = W / n_slats
    for y in range(W):
        sy = (y % slat_h) / slat_h
        # Each slat: top highlight, matte dark grey body, deep shadow groove at bottom
        if sy < 0.10:
            val = 92.0   # top bevel highlight
        elif sy < 0.82:
            val = 52.0 - 8.0 * sy  # anthracite slat body
        elif sy < 0.94:
            val = 24.0   # dark shadow step
        else:
            val = 18.0   # deep gap
        arr[y, :, :] = val
    # Subtle vertical stile seams / concrete-painted look
    for x in (0, W // 2):
        arr[:, x:x + 2, :] *= 0.72
    # Fine grain & weathering
    noise = rng.normal(0, 3.2, (W, W, 1))
    arr = np.clip(arr + noise, 12, 130)
    arr[:, :, 0] += 1.5   # slightly warm anthracite concrete
    im = Image.fromarray(arr.astype(np.uint8), mode="RGB")
    out = os.path.join(TEX_DIR, "gb_box_slats.jpg")
    im.save(out, format="JPEG", quality=84, optimize=True, progressive=False)
    raw = open(out, "rb").read()
    assert b"\xff\xc2" not in raw
    print(f"[tex] generated gb_box_slats.jpg         {len(raw)//1024:4d} KB")

    # Matching normal map from luminance gradient
    h_map = arr[:, :, 0] / 255.0
    gy, gx = np.gradient(h_map)
    nx = -gx * 8.0
    ny = gy * 8.0
    nz = np.ones_like(nx)
    nlen = np.sqrt(nx * nx + ny * ny + nz * nz)
    nx /= nlen; ny /= nlen; nz /= nlen
    nimg = np.clip(np.stack([(nx * 0.5 + 0.5) * 255.0, (ny * 0.5 + 0.5) * 255.0, (nz * 0.5 + 0.5) * 255.0], axis=-1), 0, 255).astype(np.uint8)
    nout = os.path.join(TEX_DIR, "gb_box_slats_nor.jpg")
    Image.fromarray(nimg, mode="RGB").save(nout, format="JPEG", quality=84, optimize=True, progressive=False)
    raw = open(nout, "rb").read()
    assert b"\xff\xc2" not in raw
    print(f"[tex] generated gb_box_slats_nor.jpg     {len(raw)//1024:4d} KB")


def main():
    # 1. GarageDoorSteelDE (exact THA 5-7 1:1 ribbed steel sectional door)
    copy_tex(os.path.join(Z7_TEX, "z7_garage_door_steel.jpg"), "gb_garage_door_steel.jpg")
    # 2. Precast concrete wall diff/nor/rough (washed concrete wall_006)
    copy_tex(os.path.join(PBR_CACHE, "concrete_wall_006_diff_512.jpg"), "gb_precast_diff.jpg")
    copy_tex(os.path.join(PBR_CACHE, "concrete_wall_006_nor_512.jpg"), "gb_precast_nor.jpg")
    rough_src = os.path.join(PBR_CACHE, "concrete_wall_006_rough_512.jpg")
    if not os.path.exists(rough_src):
        rough_src = os.path.join(PBR_CACHE, "concrete_wall_006_rough_384.jpg")
    copy_tex(rough_src, "gb_precast_rough.jpg")
    # 3. Concrete ribbed (garage lintel / garage box housing)
    copy_tex(os.path.join(Z7_TEX, "z7_concrete_ribbed.jpg"), "gb_conc_ribbed.jpg")
    # 4. Flush cobble apron & anthracite paver pad
    copy_tex(os.path.join(Z7_TEX, "z7_cobble_parking.jpg"), "gb_cobble_apron.jpg")
    copy_tex(os.path.join(Z7_TEX, "z7_pavers_anthracite_dark.jpg"), "gb_pavers_anthracite.jpg")
    # 5. Dark bitumen/gravel roof cap (asphalt_02 tinted dark charcoal)
    copy_tex(os.path.join(PBR_CACHE, "asphalt_02_diff_256.jpg"), "gb_bitumen_roof.jpg")
    # 6. Galvanized metal diff/nor/rough (from wayfinding)
    for fn in ("wf_galv_diff.jpg", "wf_galv_nor.jpg", "wf_galv_rough.jpg"):
        dst = fn.replace("wf_", "gb_")
        copy_tex(os.path.join(WF_TEX, fn), dst)
    # 7. Anthracite/concrete slatted Muelltonnenbox cladding
    gen_box_slats()
    print("[tex] All textures ready.")


if __name__ == "__main__":
    main()
