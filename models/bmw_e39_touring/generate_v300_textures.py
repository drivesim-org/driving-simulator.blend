#!/usr/bin/env python3
"""
Generate showroom-grade brake rotor textures for BMW E39 v300 overhaul (ASCII only).
Produces:
  models/bmw_e39_touring/textures/brake_rotor_e39.png (vented / slotted steel)
  models/bmw_e39_touring/textures/brake_rotor_m5.png  (cross-drilled + slotted steel)
"""
import math
import os
import random

from PIL import Image, ImageDraw, ImageFilter

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
TEX_DIR = os.path.join(SCRIPT_DIR, "textures")
os.makedirs(TEX_DIR, exist_ok=True)


def make_rotor_texture(out_path, cross_drilled=False, size=512, seed=7):
    rng = random.Random(seed)
    img = Image.new("RGB", (size, size), (92, 94, 99))
    px = img.load()
    cx = cy = (size - 1) * 0.5
    half = size * 0.5
    # radii in UV-normalized disc space (1.0 = outer disc edge)
    r_hat = 0.48 if cross_drilled else 0.47
    r_inner = r_hat + 0.04
    r_outer = 0.93
    for y in range(size):
        dy = (y - cy) / half
        for x in range(size):
            dx = (x - cx) / half
            r = math.hypot(dx, dy)
            ang = math.atan2(dy, dx)
            # base brushed metal with concentric lathe rings
            rings = (
                math.sin(r * 210.0 + 0.35 * math.sin(ang * 3.0)) * 9.0
                + math.sin(r * 520.0) * 4.5
                + math.sin(ang * 14.0 + r * 28.0) * 2.5
            )
            grain = rng.gauss(0.0, 2.2)
            if r < r_hat + 0.015:
                # cast iron hat / mounting bell
                base = 92.0 + rings * 0.55 + grain
                if r > r_hat - 0.03:
                    base += 18.0 * (1.0 - (r - (r_hat - 0.03)) / 0.03)
            elif r <= r_outer:
                # friction ring: brighter swept track with machined finish
                t = (r - r_hat) / max(1e-5, r_outer - r_hat)
                # lighter center of pad sweep, slightly darker edges
                sweep = 1.0 - 0.16 * abs(t - 0.52) * 2.0
                base = 168.0 * sweep + rings * 1.1 + grain * 1.15
                # subtle darkening near inner/outer edge
                if t < 0.07 or t > 0.93:
                    base *= 0.80
                # vent groove (one circumferential slot near outer edge)
                if 0.88 < t < 0.905:
                    base *= 0.55
            else:
                # outer bevel edge
                base = 84.0 + rings * 0.5 + grain
            v = int(max(0, min(255, base)))
            # metallic cool steel tint
            px[x, y] = (int(v * 0.97), int(v * 0.985), min(255, int(v * 1.02)))

    draw = ImageDraw.Draw(img, "RGBA")

    def to_px(r_norm, ang):
        return (cx + r_norm * half * math.cos(ang), cy + r_norm * half * math.sin(ang))

    # Fine radial surface highlights (machined radial streaks)
    for k in range(140):
        a = rng.uniform(0, 2 * math.pi)
        r0 = rng.uniform(r_inner + 0.02, r_outer - 0.04)
        r1 = min(r_outer - 0.01, r0 + rng.uniform(0.02, 0.14))
        alpha = rng.randint(8, 22)
        col = (230, 235, 242, alpha) if rng.random() > 0.5 else (30, 32, 36, alpha // 2)
        draw.line([to_px(r0, a), to_px(r1, a)], fill=col, width=1)

    if cross_drilled:
        # 4 shallow diagonal vent slots
        n_slots = 5
        for s in range(n_slots):
            base_a = 2 * math.pi * s / n_slots + 0.35
            pts = []
            for k in range(24):
                t = k / 23.0
                r = r_inner + 0.02 + t * (r_outer - r_inner - 0.055)
                a = base_a + t * 0.22
                pts.append(to_px(r, a))
            draw.line(pts, fill=(30, 32, 36, 145), width=6)
            draw.line([(p[0] + 1, p[1] + 1) for p in pts], fill=(205, 210, 218, 55), width=2)
        # spiral pattern of cross-drilled holes (3 rows x 14 arms)
        n_arms = 14
        for row, rr in enumerate([r_inner + 0.075, r_inner + 0.165, r_inner + 0.255]):
            if rr > r_outer - 0.045:
                continue
            for arm in range(n_arms):
                a = 2 * math.pi * arm / n_arms + row * 0.115
                px_x, px_y = to_px(rr, a)
                hr = size * 0.0125
                # bright bevel highlight
                draw.ellipse([px_x - hr - 1.3, px_y - hr - 1.3, px_x + hr + 1.3, px_y + hr + 1.3], fill=(215, 220, 228, 120))
                # dark hole
                draw.ellipse([px_x - hr, px_y - hr, px_x + hr, px_y + hr], fill=(18, 19, 22, 235))
                # inner shadow rim
                draw.ellipse([px_x - hr * 0.65, px_y - hr * 0.65, px_x + hr * 0.65, px_y + hr * 0.65], fill=(8, 9, 11, 245))
    else:
        # Slotted / dimpled performance vented rotor (subtle, no cross drills)
        n_slots = 8
        for s in range(n_slots):
            base_a = 2 * math.pi * s / n_slots + 0.12
            pts = []
            for k in range(20):
                t = k / 19.0
                r = r_inner + 0.025 + t * (r_outer - r_inner - 0.07)
                a = base_a + t * 0.16
                pts.append(to_px(r, a))
            draw.line(pts, fill=(38, 40, 44, 115), width=5)
            draw.line([(p[0] + 1, p[1] + 1) for p in pts], fill=(210, 214, 220, 42), width=2)
        # subtle dimples
        for row, rr in enumerate([r_inner + 0.09, r_inner + 0.20]):
            for arm in range(10):
                a = 2 * math.pi * arm / 10 + row * 0.3
                hx, hy = to_px(rr, a)
                hr = size * 0.0065
                draw.ellipse([hx - hr, hy - hr, hx + hr, hy + hr], fill=(26, 28, 30, 160))

    # Radial edge darkening vignette for realism
    img = img.filter(ImageFilter.GaussianBlur(radius=0.35))
    img.save(out_path, "PNG")
    print(f"[TEX] Saved {out_path} {img.size}")


if __name__ == "__main__":
    make_rotor_texture(os.path.join(TEX_DIR, "brake_rotor_e39.png"), cross_drilled=False, size=512, seed=11)
    make_rotor_texture(os.path.join(TEX_DIR, "brake_rotor_m5.png"), cross_drilled=True, size=512, seed=23)
