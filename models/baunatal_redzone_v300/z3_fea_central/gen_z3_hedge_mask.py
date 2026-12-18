#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Generate Z3 alpha-cutout privet hedge foliage texture (512x512 RGBA PNG, baseline PNG, 0 Cyrillic).
Dense clipped Formhecke silhouette with ragged leafy sprigs so 3-4 alpha-MASK card layers read
as a lush 1.2 m clipped privet hedge with ZERO opaque box core.
"""
import math
import os
import random

import numpy as np
from PIL import Image, ImageDraw

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TEX_DIR = os.path.join(BASE_DIR, "textures")
os.makedirs(TEX_DIR, exist_ok=True)


def generate_hedge_mask():
    S = 512
    rng = random.Random(20261217)
    # RGBA canvas: RGB = deep privet green, A = leaf silhouette
    img = Image.new("RGBA", (S, S), (26, 46, 20, 0))
    dr = ImageDraw.Draw(img)

    def leaf(cx, cy, rx, ry, ang, col, alpha=255):
        pts = []
        ca, sa = math.cos(ang), math.sin(ang)
        n = 8
        for k in range(n):
            th = 2.0 * math.pi * k / n
            # pointed ovate leaf
            px = rx * math.cos(th) * (1.0 + 0.18 * math.cos(th))
            py = ry * math.sin(th)
            pts.append((cx + px * ca - py * sa, cy + px * sa + py * ca))
        dr.polygon(pts, fill=(col[0], col[1], col[2], alpha))

    def col_var(base, v):
        return (max(8, min(240, base[0] + v)), max(14, min(250, base[1] + v)), max(6, min(210, base[2] + int(v * 0.6))))

    # 1. Dense interior core leaves (dark shaded inner foliage)
    for _ in range(520):
        x = rng.uniform(14, S - 14)
        y = rng.uniform(18, S - 8)
        if y < 70 and rng.random() < 0.45:
            continue
        v = rng.randint(-14, 16)
        c = col_var((30, 58, 24), v)
        leaf(x, y, rng.uniform(11, 22), rng.uniform(5, 10), rng.uniform(0, math.pi), c, 255)

    # 2. Mid-layer leaves with lighter highlights
    greens = [(48, 88, 34), (60, 104, 40), (42, 78, 30), (70, 116, 46), (36, 68, 26)]
    for _ in range(950):
        x = rng.uniform(6, S - 6)
        y = rng.uniform(8, S - 4)
        v = rng.randint(-16, 22)
        c = col_var(rng.choice(greens), v)
        leaf(x, y, rng.uniform(8, 18), rng.uniform(3.5, 8), rng.uniform(0, math.pi), c, 255)

    # 3. Ragged top sprigs & edge tufts (transparent gaps between sprigs create leafy silhouette)
    for _ in range(260):
        x = rng.uniform(8, S - 8)
        y = rng.uniform(10, 135)
        v = rng.randint(-8, 26)
        c = col_var((66, 112, 44), v)
        leaf(x, y, rng.uniform(6, 13), rng.uniform(3.0, 6.0), rng.uniform(-0.9, 0.9), c, 255)

    # 4. Bright sunlit outer leaves near top / sides
    for _ in range(260):
        x = rng.uniform(8, S - 8)
        y = rng.uniform(30, S - 130)
        v = rng.randint(6, 34)
        c = col_var((88, 138, 58), v)
        leaf(x, y, rng.uniform(6, 12), rng.uniform(3.0, 5.5), rng.uniform(0, math.pi), c, 255)

    # 5. Guarantee bottom 18% fully opaque (solid skirt at soil contact)
    px = np.array(img)
    y_solid = int(S * 0.82)
    alpha = px[:, :, 3]
    alpha[y_solid:, :] = 255
    # Slight darkening for lower shaded foliage
    ramp = np.linspace(1.0, 0.72, S - y_solid)[:, None]
    px[y_solid:, :, 0] = (px[y_solid:, :, 0] * ramp).astype(np.uint8)
    px[y_solid:, :, 1] = (px[y_solid:, :, 1] * ramp).astype(np.uint8)
    px[y_solid:, :, 2] = (px[y_solid:, :, 2] * ramp).astype(np.uint8)
    # Hard alpha threshold cleanup: make alpha binary-ish (>=128 -> 255) for crisp MASK cutout
    a_bin = np.where(alpha >= 120, 255, 0).astype(np.uint8)
    # Clean 2-px transparent fringe: keep as is; cutoff 0.45 uses alpha>=115
    px[:, :, 3] = a_bin
    out = Image.fromarray(px, "RGBA")
    out_path = os.path.join(TEX_DIR, "z3_hedge_privet_mask.png")
    out.save(out_path, format="PNG", optimize=True)
    nonzero = float((a_bin > 0).mean())
    print(f"Generated {out_path} ({out.size}, coverage={nonzero:.2%}, transparent gaps={1-nonzero:.2%})")


if __name__ == "__main__":
    generate_hedge_mask()
