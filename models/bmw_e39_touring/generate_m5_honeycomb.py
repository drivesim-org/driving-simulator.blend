#!/usr/bin/env python3
"""
Generate showroom-grade seamless dark honeycomb mesh texture for BMW E39 M5 bumper intakes (ASCII only).
Outputs:
  models/bmw_e39_touring/textures/m5_honeycomb.png (128x128 RGB)
  models/bmw_e39_touring/textures/m5_honeycomb.jpg (128x128 RGB SOF0 baseline)
"""
import math
import os

from PIL import Image

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
TEX_DIR = os.path.join(SCRIPT_DIR, "textures")
os.makedirs(TEX_DIR, exist_ok=True)


def generate(size=128, cols=8, pairs=5, rib_half=1.65, seed=3):
    # Pointy-top hex lattice stretched slightly in X so that it tiles seamlessly on a 128px canvas.
    R = size / (3.0 * pairs)            # circumradius in Y (128 / 15 = 8.533 px)
    row_h = 1.5 * R                     # vertical distance between adjacent rows
    W_true = math.sqrt(3.0) * R         # horizontal flat-to-flat spacing before X stretch
    W = size / float(cols)              # stretched horizontal spacing (16 px)
    sx = W / W_true
    r_in = W_true * 0.5
    q_hole = r_in - rib_half            # hole inradius in unscaled hex metric
    nrows = 2 * pairs

    img = Image.new("RGB", (size, size), (5, 6, 8))
    px = img.load()
    for py in range(size):
        for pxx in range(size):
            x = pxx + 0.5
            y = py + 0.5
            # nearest hex center with wrap-around (periodic)
            best_q = 1e9
            for r in range(nrows):
                yc = r * row_h
                dy = y - yc
                # fold periodic vertically
                if dy > size * 0.5:
                    dy -= size
                elif dy < -size * 0.5:
                    dy += size
                xoff = (W * 0.5) if (r % 2 == 1) else 0.0
                # nearest column (horizontal period = W; odd/even rows both period W)
                dx0 = (x - xoff) % W
                for shift in (-W, 0.0, W):
                    dx_stretched = dx0 + shift
                    # convert back to unscaled coordinate space where hex is regular
                    dx = dx_stretched / sx
                    q = max(abs(dx), abs(0.5 * dx + 0.8660254 * dy), abs(-0.5 * dx + 0.8660254 * dy))
                    if q < best_q:
                        best_q = q
            d_rib = best_q - q_hole  # >0 on solid honeycomb ribs, <=0 inside open holes
            if d_rib >= 0.0:
                # rounded rib cross-section: bright crest, darker foot near holes
                t = min(1.0, d_rib / rib_half)
                base = 30.0 + 54.0 * (t ** 0.75)
                # subtle directional specular modelling (top-left light)
                hl = 14.0 * (0.5 - 0.5 * math.cos((pxx * 1.7 + py * 1.1) * 0.21))
                v = base + hl
            else:
                # open hole: near-black with faint inner bevel toward the rib wall
                k = min(1.0, -d_rib / 2.2)
                v = 4.0 + 12.0 * (k ** 2.2)
            # faint cool steel tint
            r8 = int(max(0, min(255, v * 0.95)))
            g8 = int(max(0, min(255, v * 0.99)))
            b8 = int(max(0, min(255, v * 1.08)))
            px[pxx, py] = (r8, g8, b8)
    return img


if __name__ == "__main__":
    im = generate(128)
    png_path = os.path.join(TEX_DIR, "m5_honeycomb.png")
    jpg_path = os.path.join(TEX_DIR, "m5_honeycomb.jpg")
    im.save(png_path, "PNG", optimize=True)
    im.save(jpg_path, "JPEG", quality=92, subsampling=0)
    print(f"[HONEYCOMB] Saved {png_path} and {jpg_path} {im.size}")
