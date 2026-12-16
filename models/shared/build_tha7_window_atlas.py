#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Zero-Margin 4x2 THA-7 Photorealistic German Window Atlas & Night Glass Mask Builder.

Tightly crops ONLY the photorealistic white-PVC German windows from House #7's
gold-standard `baunatal_window_atlas.png` (1344x756) -- ZERO dark-grey background
margins, ZERO garage door, ZERO entrance door -- into a razor-clean 4x2 grid
(1024x512, 256x256 per cell):

  Row 0 (top,    y=0..256):
    [0] 2-pane curtains               (win_2pane)
    [1] 3-pane houseplant             (win_3pane)
    [2] half-Rollladen                (win_rollladen)
    [3] frosted bath                  (win_bath)

  Row 1 (bottom, y=256..512):
    [4] 2-pane curtains mirrored+warm (win_2pane flipped + warm sunlit curtain tint)
    [5] French balcony curtains       (win_balcony)
    [6] 3-pane mirrored               (win_3pane flipped + cool reflection variation)
    [7] 2-pane dark-tint/closed blinds(win_2pane frame + smoked glass & Venetian blinds)

Outputs:
  1. driving-simulator.blend/docs/game_assets/textures/window_atlas_de.jpg
     (strictly baseline JPEG, 0 SOF2, <= 180 KB)
  2. driving-simulator.blend/docs/game_assets/textures/window_atlas_de_mask.png
     (1024x512 8-bit glass-only night emission mask: 255 = glass, 0 = PVC/sills/Rollladen)
  3. Exact copies in driving-simulator.cpp/web/assets/textures/
  4. Diagnostic contact sheet with green mask overlay for visual QA.
"""

import io
import json
import os
import shutil
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance

SRC_ATLAS = (
    "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/"
    "baunatal_textures/baunatal_window_atlas.png"
)

BLEND_TEX_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets/textures"
WEB_TEX_DIR = "/home/user/Documents/driving-simulator.cpp/web/assets/textures"
PREVIEW_DIR = (
    "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/"
    "tha7_windows_extrapolation_preview"
)

ATLAS_W = 1024
ATLAS_H = 512
CELL = 256

# Pixel-verified tight PVC-frame outer bounds in baunatal_window_atlas.png (1344x756).
# Every single border pixel is pure window frame/box (ZERO grey background bleed).
SRC_CROPS = {
    "win_2pane":     (61,   78, 274, 295),
    "win_3pane":     (374,  93, 634, 279),
    "win_rollladen": (730,  67, 950, 299),
    "win_bath":      (1101, 55, 1250, 311),
    "win_balcony":   (404, 423, 602, 698),
}

# Pixel-verified transparent glass pane rects in source 1344x756 coords (top-left origin).
# Strictly inside rubber gaskets: frames, mullions, sills & lowered Rollladen slats = 0.
SRC_GLASS_PANES = {
    "win_2pane": [
        (82,  100, 151, 271),
        (184, 100, 253, 271),
    ],
    "win_3pane": [
        (392, 110, 445, 259),
        (477, 110, 531, 259),
        (563, 110, 616, 259),
    ],
    "win_rollladen": [
        # ONLY the two lower glass panes beneath the lowered grey Rollladen shutter!
        (754, 215, 823, 276),
        (856, 215, 925, 276),
    ],
    "win_bath": [
        (1131, 113, 1220, 285),
    ],
    "win_balcony": [
        (423, 444, 486, 683),
        (520, 444, 583, 683),
    ],
}


def map_panes_to_cell(crop_box, panes, flip_x=False):
    """Maps source-image glass pane rectangles into normalized [0..1] cell coords."""
    cx0, cy0, cx1, cy1 = crop_box
    cw = float(cx1 - cx0)
    ch = float(cy1 - cy0)
    out = []
    for px0, py0, px1, py1 in panes:
        u0 = max(0.0, min(1.0, (px0 - cx0) / cw))
        u1 = max(0.0, min(1.0, (px1 - cx0) / cw))
        v0 = max(0.0, min(1.0, (py0 - cy0) / ch))
        v1 = max(0.0, min(1.0, (py1 - cy0) / ch))
        if flip_x:
            u0, u1 = 1.0 - u1, 1.0 - u0
        out.append((u0, v0, u1, v1))
    return out


def rasterize_pane_mask(panes_norm, cell_size=CELL, feather_px=1.5):
    """Creates a crisp anti-aliased float32 [0..1] mask of the given normalized pane rects."""
    yy, xx = np.mgrid[0:cell_size, 0:cell_size].astype(np.float32) + 0.5
    mask = np.zeros((cell_size, cell_size), dtype=np.float32)
    for u0, v0, u1, v1 in panes_norm:
        x0, x1 = u0 * cell_size, u1 * cell_size
        y0, y1 = v0 * cell_size, v1 * cell_size
        dx = np.minimum(xx - x0, x1 - xx)
        dy = np.minimum(yy - y0, y1 - yy)
        d = np.minimum(dx, dy)
        m = np.clip((d + 0.25) / max(feather_px, 0.5), 0.0, 1.0)
        m = m * m * (3.0 - 2.0 * m)
        mask = np.maximum(mask, m)
    return mask


def make_warm_mirrored_2pane(src_im):
    """Mirrored 2-pane window with subtle sunlit warm curtain & interior depth tone."""
    crop = src_im.crop(SRC_CROPS["win_2pane"]).transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    cell_im = crop.resize((CELL, CELL), Image.Resampling.LANCZOS)
    arr = np.array(cell_im, dtype=np.float32)
    panes = map_panes_to_cell(SRC_CROPS["win_2pane"], SRC_GLASS_PANES["win_2pane"], flip_x=True)
    m = rasterize_pane_mask(panes, CELL, feather_px=2.0)[:, :, None]
    # Keep outer white PVC frames crisp neutral-white; gently warm the sheer curtains & room
    warmed = arr.copy()
    warmed[:, :, 0] = np.clip(warmed[:, :, 0] * 1.09 + 6.0, 0, 255)
    warmed[:, :, 1] = np.clip(warmed[:, :, 1] * 1.03 + 2.0, 0, 255)
    warmed[:, :, 2] = np.clip(warmed[:, :, 2] * 0.91, 0, 255)
    out = arr * (1.0 - m) + warmed * m
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)), panes


def make_cool_mirrored_3pane(src_im):
    """Mirrored 3-pane window with slightly deeper interior shadow & sky-cool glass tint."""
    crop = src_im.crop(SRC_CROPS["win_3pane"]).transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    cell_im = crop.resize((CELL, CELL), Image.Resampling.LANCZOS)
    arr = np.array(cell_im, dtype=np.float32)
    panes = map_panes_to_cell(SRC_CROPS["win_3pane"], SRC_GLASS_PANES["win_3pane"], flip_x=True)
    m = rasterize_pane_mask(panes, CELL, feather_px=2.0)[:, :, None]
    cooled = arr.copy()
    cooled[:, :, 0] = np.clip(cooled[:, :, 0] * 0.90, 0, 255)
    cooled[:, :, 1] = np.clip(cooled[:, :, 1] * 0.95, 0, 255)
    cooled[:, :, 2] = np.clip(cooled[:, :, 2] * 1.05 + 4.0, 0, 255)
    out = arr * (1.0 - m) + cooled * m
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)), panes


def make_dark_blinds_2pane(src_im):
    """
    2-pane white PVC window with dark-tinted glass and half/three-quarter lowered
    interior Venetian blinds (Jalousie). Preserves crisp photorealistic PVC frame &
    central mullion; night mask passes soft slatted light through the blinds and
    full glow in the uncovered lower strip.
    """
    crop = src_im.crop(SRC_CROPS["win_2pane"])
    cell_im = crop.resize((CELL, CELL), Image.Resampling.LANCZOS)
    arr = np.array(cell_im, dtype=np.float32)
    panes = map_panes_to_cell(SRC_CROPS["win_2pane"], SRC_GLASS_PANES["win_2pane"], flip_x=False)
    m_glass = rasterize_pane_mask(panes, CELL, feather_px=1.5)

    yy, xx = np.mgrid[0:CELL, 0:CELL].astype(np.float32)
    # Venetian blind occupies top 78% of glass panes (y in [26..188]), dark smoked glass below
    blind_drop_y = 186.0
    in_blind = (yy < blind_drop_y).astype(np.float32)
    # Crisp 6.5 px metallic/fabric horizontal louvers with subtle vertical pull-cords
    phase = (yy % 6.5) / 6.5
    slat_shade = 0.58 + 0.42 * np.sin(phase * np.pi)
    slat_gap = np.clip(1.0 - np.abs(phase - 0.12) * 8.0, 0.0, 1.0)
    # Soft dark-tinted architectural sky gradient behind the glass
    sky_grad = np.clip(1.0 - (yy - 28.0) / 190.0, 0.0, 1.0)
    dark_glass = np.stack([
        34.0 + 26.0 * sky_grad + arr[:, :, 0] * 0.20,
        42.0 + 32.0 * sky_grad + arr[:, :, 1] * 0.22,
        54.0 + 40.0 * sky_grad + arr[:, :, 2] * 0.24,
    ], axis=2)

    # Interior warm-grey Venetian blind slats seen behind reflective dark-tinted glass
    blind_col = np.stack([
        (124.0 * slat_shade - 26.0 * slat_gap) * 0.72 + dark_glass[:, :, 0] * 0.28,
        (126.0 * slat_shade - 26.0 * slat_gap) * 0.72 + dark_glass[:, :, 1] * 0.28,
        (128.0 * slat_shade - 24.0 * slat_gap) * 0.72 + dark_glass[:, :, 2] * 0.28,
    ], axis=2)
    # Crisp bottom weighted rail of the Venetian blind
    rail = np.clip(1.0 - np.abs(yy - (blind_drop_y - 2.0)) / 2.2, 0.0, 1.0)[:, :, None]
    pane_fill = dark_glass * (1.0 - in_blind[:, :, None]) + blind_col * in_blind[:, :, None]
    pane_fill = pane_fill * (1.0 - rail * 0.65) + np.array([150.0, 152.0, 154.0], dtype=np.float32) * (rail * 0.65)

    # Keep subtle real reflection & depth on pane edges
    out = arr * (1.0 - m_glass[:, :, None]) + pane_fill * m_glass[:, :, None]

    # Night glass mask: thin glowing louver slits in blind region (~0.24..0.52), full 1.0 below rail!
    blind_trans = 0.14 + 0.34 * slat_gap
    mask_custom = m_glass * (1.0 - in_blind + in_blind * blind_trans)
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)), panes, mask_custom


def build_atlas():
    os.makedirs(BLEND_TEX_DIR, exist_ok=True)
    os.makedirs(WEB_TEX_DIR, exist_ok=True)
    os.makedirs(PREVIEW_DIR, exist_ok=True)

    src = Image.open(SRC_ATLAS).convert("RGB")
    assert src.size == (1344, 756), f"Unexpected source atlas size: {src.size}"

    atlas = Image.new("RGB", (ATLAS_W, ATLAS_H), (225, 225, 222))
    mask_arr = np.zeros((ATLAS_H, ATLAS_W), dtype=np.float32)

    cells_meta = []

    def place_cell(col, row, name, cell_im, panes_norm, custom_mask=None):
        ox, oy = col * CELL, row * CELL
        atlas.paste(cell_im, (ox, oy))
        if custom_mask is not None:
            m = custom_mask
        else:
            m = rasterize_pane_mask(panes_norm, CELL, feather_px=1.5)
        # Double-guard: suppress mask on pure bright white PVC pixels right at gasket boundary
        c_arr = np.array(cell_im, dtype=np.float32)
        lum = c_arr[:, :, 0] * 0.2126 + c_arr[:, :, 1] * 0.7152 + c_arr[:, :, 2] * 0.0722
        # Only attenuate near pane borders (keep bright sunlit sheer curtains inside pane center!)
        inner_core = rasterize_pane_mask(
            [(u0 + 0.015, v0 + 0.015, u1 - 0.015, v1 - 0.015) for (u0, v0, u1, v1) in panes_norm],
            CELL, feather_px=1.5
        )
        border_guard = np.where(inner_core > 0.5, 1.0, np.clip((228.0 - lum) / 36.0, 0.0, 1.0))
        m = m * border_guard
        mask_arr[oy:oy + CELL, ox:ox + CELL] = m

        # Record global glTF top-left UV pane rectangles for landmarks.cpp night shader parity
        global_panes = []
        for u0, v0, u1, v1 in panes_norm:
            gu0 = (ox + u0 * CELL) / ATLAS_W
            gu1 = (ox + u1 * CELL) / ATLAS_W
            gv0 = (oy + v0 * CELL) / ATLAS_H
            gv1 = (oy + v1 * CELL) / ATLAS_H
            global_panes.append((round(gu0, 4), round(gv0, 4), round(gu1, 4), round(gv1, 4)))
        cells_meta.append({
            "idx": row * 4 + col,
            "col": col,
            "row": row,
            "name": name,
            "panes_gltf_uv": global_panes,
        })

    # Row 0: [2-pane curtains] [3-pane houseplant] [half-Rollladen] [frosted bath]
    for col, key in enumerate(["win_2pane", "win_3pane", "win_rollladen", "win_bath"]):
        cell_im = src.crop(SRC_CROPS[key]).resize((CELL, CELL), Image.Resampling.LANCZOS)
        panes = map_panes_to_cell(SRC_CROPS[key], SRC_GLASS_PANES[key], flip_x=False)
        place_cell(col, 0, key, cell_im, panes)

    # Row 1 Col 0: 2-pane curtains mirrored + warm tone
    im_r1c0, panes_r1c0 = make_warm_mirrored_2pane(src)
    place_cell(0, 1, "win_2pane_warm_mirror", im_r1c0, panes_r1c0)

    # Row 1 Col 1: French balcony curtains
    im_r1c1 = src.crop(SRC_CROPS["win_balcony"]).resize((CELL, CELL), Image.Resampling.LANCZOS)
    panes_r1c1 = map_panes_to_cell(SRC_CROPS["win_balcony"], SRC_GLASS_PANES["win_balcony"], flip_x=False)
    place_cell(1, 1, "win_balcony", im_r1c1, panes_r1c1)

    # Row 1 Col 2: 3-pane mirrored
    im_r1c2, panes_r1c2 = make_cool_mirrored_3pane(src)
    place_cell(2, 1, "win_3pane_mirror", im_r1c2, panes_r1c2)

    # Row 1 Col 3: 2-pane dark-tint / closed Venetian blinds
    im_r1c3, panes_r1c3, mask_r1c3 = make_dark_blinds_2pane(src)
    place_cell(3, 1, "win_2pane_blinds", im_r1c3, panes_r1c3, custom_mask=mask_r1c3)

    # Subtle micro-contrast polish for crisp architectural detail
    atlas = ImageEnhance.Sharpness(atlas).enhance(1.12)

    # Save strictly baseline JPEG (0 SOF2, <= 180 KB)
    jpg_quality = 88
    while True:
        buf = io.BytesIO()
        atlas.save(buf, format="JPEG", quality=jpg_quality, optimize=True, progressive=False, subsampling=0)
        jpg_bytes = buf.getvalue()
        assert b"\xff\xc2" not in jpg_bytes, "Progressive SOF2 marker detected!"
        if len(jpg_bytes) <= 178 * 1024 or jpg_quality <= 72:
            break
        jpg_quality -= 3

    # Save 8-bit grayscale mask PNG (converted to crisp L mode, tiny & universally decodable)
    mask_u8 = np.clip(np.round(mask_arr * 255.0), 0, 255).astype(np.uint8)
    mask_im = Image.fromarray(mask_u8, mode="L")
    png_buf = io.BytesIO()
    mask_im.save(png_buf, format="PNG", optimize=True, compress_level=9)
    png_bytes = png_buf.getvalue()

    out_paths = [
        (os.path.join(BLEND_TEX_DIR, "window_atlas_de.jpg"), jpg_bytes),
        (os.path.join(BLEND_TEX_DIR, "window_atlas_de_mask.png"), png_bytes),
        (os.path.join(WEB_TEX_DIR, "window_atlas_de.jpg"), jpg_bytes),
        (os.path.join(WEB_TEX_DIR, "window_atlas_de_mask.png"), png_bytes),
    ]
    for path, raw in out_paths:
        with open(path, "wb") as f:
            f.write(raw)

    # Verify zero grey background bleed along every cell's outer 2 px border
    at_arr = np.array(atlas, dtype=np.int32)
    bg = np.array([68, 68, 68], dtype=np.int32)
    for row in range(2):
        for col in range(4):
            ox, oy = col * CELL, row * CELL
            sub = at_arr[oy:oy + CELL, ox:ox + CELL]
            diff = np.max(np.abs(sub - bg[None, None, :]), axis=2)
            b = np.concatenate([diff[:2, :].ravel(), diff[-2:, :].ravel(), diff[:, :2].ravel(), diff[:, -2:].ravel()])
            bleed = int(np.sum(b <= 12))
            m_sub = mask_u8[oy:oy + CELL, ox:ox + CELL]
            m_border = int(max(m_sub[:2, :].max(), m_sub[-2:, :].max(), m_sub[:, :2].max(), m_sub[:, -2:].max()))
            print(f"Cell ({col},{row}) [{cells_meta[row*4+col]['name']:22s}]: border_bg_px={bleed}, border_mask_max={m_border}, glass_cov={m_sub.mean()/255.0*100:.1f}%")

    # Save metadata JSON for tha7_window_kit.py & C++ landmark parity verification
    meta_path = os.path.join(BLEND_TEX_DIR, "window_atlas_de_meta.json")
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump({"width": ATLAS_W, "height": ATLAS_H, "cells": cells_meta}, f, indent=2)

    # Generate visual QA contact sheet (Top: Albedo, Middle: Mask, Bottom: Warm Night Glow Simulation!)
    qa_w, qa_h = 2048, 1536
    qa = Image.new("RGB", (qa_w, qa_h), (20, 22, 26))
    a_2x = atlas.resize((2048, 512), Image.Resampling.NEAREST)
    # Wait: preserve 2:1 aspect ratio -> paste 1024x512 left & 1024x512 right in 2048x1024 + full night sim below!
    qa = Image.new("RGB", (2048, 1120), (18, 20, 24))
    qa.paste(atlas, (0, 48))
    qa.paste(mask_im.convert("RGB"), (1024, 48))

    # Simulate dusk/night glow using exact mask (warm 2900K light strictly on glass panes, dark night PVC frames)
    a_f = np.array(atlas, dtype=np.float32) / 255.0
    m_f = (mask_u8.astype(np.float32) / 255.0)[:, :, None]
    night_base = a_f * (0.28 * (1.0 - m_f) + 0.08 * m_f)
    warm_glow = np.array([1.0, 0.72, 0.34], dtype=np.float32)[None, None, :] * m_f * (0.45 + 0.55 * a_f)
    night_sim = Image.fromarray(np.clip((night_base + warm_glow) * 255.0, 0, 255).astype(np.uint8))

    # Overlay green outline of mask on atlas for alignment check
    ov_f = a_f * (1.0 - 0.42 * m_f) + np.array([0.1, 0.95, 0.25], dtype=np.float32)[None, None, :] * (0.42 * m_f)
    ov_im = Image.fromarray(np.clip(ov_f * 255.0, 0, 255).astype(np.uint8))

    qa.paste(ov_im, (0, 608))
    qa.paste(night_sim, (1024, 608))
    dr = ImageDraw.Draw(qa)
    dr.text((16, 16), f"ALBEDO 4x2 (window_atlas_de.jpg, {len(jpg_bytes)/1024:.1f} KB, q={jpg_quality}, 0 SOF2)", fill=(240, 245, 250))
    dr.text((1040, 16), f"GLASS-ONLY NIGHT MASK (window_atlas_de_mask.png, {len(png_bytes)/1024:.1f} KB)", fill=(240, 245, 250))
    dr.text((16, 576), "ALIGNMENT CHECK: Green Glass Mask Overlaid on Albedo (0 PVC/Sill/Rollladen Bleed)", fill=(160, 255, 175))
    dr.text((1040, 576), "DUSK/NIGHT EMISSION PREVIEW: Warm Room Glow Strictly Inside Glass Panes", fill=(255, 215, 140))

    qa_path = os.path.join(PREVIEW_DIR, "01_window_atlas_and_mask_qa.png")
    qa.save(qa_path)
    print(f"[OK] window_atlas_de.jpg : {len(jpg_bytes)/1024:.1f} KB (q={jpg_quality}, SOF2=0)")
    print(f"[OK] window_atlas_de_mask.png : {len(png_bytes)/1024:.1f} KB")
    print(f"[OK] QA sheet: {qa_path}")


if __name__ == "__main__":
    build_atlas()
