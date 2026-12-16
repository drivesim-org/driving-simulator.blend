#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
High-Resolution PBR Texture & Painted Livery Generator for DriveSim 3.0.0 World Hero Craft:
  1. Airbus A320-214 (Sundair / D-ASGK, Kassel-Calden KSF) + Citation XLS+ (D-CKSF) + GSE
  2. MS Fulda Kassel (52 m German Inland River Cargo Barge / Binnenschiff) + ISO Containers
  3. Weserfaehre Veckerhagen-Hemeln (German Cable Car Ferry / Gierseilfaehre)
  4. MS Hessen Fulda-Schifffahrt (2-Deck German River Excursion Passenger Vessel)
  5. Christoph 7 (D-HZSI, German Zivilschutz Airbus H135 / EC135 Rescue Helicopter)

Blends genuine Poly Haven PBR maps (corrugated_iron, rusty_metal_02, ph_metal,
ph_bridge_steel, gravel_road, moss_wood, asphalt_04, concrete_floor_02) with crisp
liveries, metallic panel seams, rivet grids, and height-derived normal maps.
Strictly baseline JPEG (progressive=False, Q85-87 -> 0 SOF2), 0 WebP, ZERO Cyrillic!
"""

import os
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TEX_DIR = os.path.join(BASE_DIR, "textures")
os.makedirs(TEX_DIR, exist_ok=True)

PH_CACHE = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/polyhaven_cache"
PH_URAL = "/home/user/Documents/driving-simulator.blend/models/eurasia_ural_siberia_v300/textures/polyhaven"
PH_PLCZ = "/home/user/Documents/driving-simulator.blend/models/eurasia_pl_cz_v300/textures"
PH_BYUA = "/home/user/Documents/driving-simulator.blend/models/eurasia_by_ua_v300/textures"
VEH_TEX = "/home/user/Documents/driving-simulator.blend/models/v300_vehicles_upgraded/textures"


def save_baseline_jpg(im, name, quality=86):
    path = os.path.join(TEX_DIR, name)
    im.convert("RGB").save(path, format="JPEG", quality=quality, progressive=False, optimize=True)
    kb = os.path.getsize(path) / 1024.0
    print(f"[TEX] {name:38s} {im.size[0]:4d}x{im.size[1]:<4d} {kb:6.1f} KB (baseline Q{quality})")
    return path


def load_font(size, bold=True):
    paths = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    ]
    for p in paths:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def draw_centered(d, box, text, font, fill):
    x0, y0, x1, y1 = box
    bb = d.textbbox((0, 0), text, font=font)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    d.text((x0 + (x1 - x0 - tw) * 0.5 - bb[0], y0 + (y1 - y0 - th) * 0.5 - bb[1]), text, font=font, fill=fill)


def load_ph(path, size, mode="RGB", fallback_rgb=(128, 128, 128)):
    if os.path.exists(path):
        im = Image.open(path).convert(mode)
        if im.size != size:
            im = im.resize(size, Image.Resampling.LANCZOS)
        return im
    return Image.new(mode, size, fallback_rgb if mode == "RGB" else fallback_rgb[0])


def tile_image(im, target_w, target_h):
    out = Image.new(im.mode, (target_w, target_h))
    tw, th = im.size
    for y in range(0, target_h, th):
        for x in range(0, target_w, tw):
            out.paste(im, (x, y))
    return out


def height_to_normal(hmap, strength=2.2):
    gx = (np.roll(hmap, -1, axis=1) - np.roll(hmap, 1, axis=1)) * strength
    gy = (np.roll(hmap, -1, axis=0) - np.roll(hmap, 1, axis=0)) * strength
    nx, ny, nz = -gx, gy, np.ones_like(hmap)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    rgb = np.stack([(nx * inv * 0.5 + 0.5) * 255.0,
                    (ny * inv * 0.5 + 0.5) * 255.0,
                    (nz * inv * 0.5 + 0.5) * 255.0], axis=-1)
    return Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), "RGB")


def blend_metal_grain(base_im, ph_metal_path, strength=0.14):
    w, h = base_im.size
    m = load_ph(ph_metal_path, (512, 512), "RGB")
    m = tile_image(m, w, h)
    a = np.asarray(base_im, dtype=np.float32)
    b = np.asarray(m, dtype=np.float32)
    b_norm = (b - b.mean(axis=(0, 1), keepdims=True)) / (b.std(axis=(0, 1), keepdims=True) + 1e-5)
    out = np.clip(a + b_norm * (255.0 * strength), 0, 255).astype(np.uint8)
    return Image.fromarray(out, "RGB")


def draw_german_flag(d, x, y, w, h):
    h3 = max(1, h // 3)
    d.rectangle([x, y, x + w, y + h3], fill=(22, 22, 24))
    d.rectangle([x, y + h3, x + w, y + 2 * h3], fill=(208, 28, 32))
    d.rectangle([x, y + 2 * h3, x + w, y + h], fill=(242, 200, 26))
    d.rectangle([x, y, x + w, y + h], outline=(80, 84, 90), width=1)


# ==============================================================================
# 1. AIRBUS A320-214 SUNDAIR (D-ASGK) FUSELAGE + WING/TAIL/FAN + GSE
# ==============================================================================
def gen_a320_textures():
    W, H = 2048, 1024
    # Top half (y=0..512, v=0.5..1.0): PORT side (u=0 nose -> u=1 tail)
    # Bottom half (y=512..1024, v=0.0..0.5): STARBOARD side (u=0 tail -> u=1 nose)
    img = Image.new("RGB", (W, H), (242, 244, 246))
    hmap = np.full((H, W), 0.5, dtype=np.float32)
    d = ImageDraw.Draw(img)

    CRIMSON = (198, 22, 42)
    CRIMSON_DK = (146, 14, 30)
    GOLD = (242, 168, 24)
    BELLY_GREY = (198, 203, 209)
    SEAM = (172, 178, 185)
    DARK_SLATE = (28, 34, 42)

    def draw_fuselage_side(y0, flip_x):
        # Local side strip height = 512 (y_local=0 crown, 256 equator, 512 keel)
        def fx_to_px(fx):
            # fx in [+18.78 (nose) .. -18.78 (tail)]
            u = (18.78 - fx) / 37.56
            if flip_x:
                u = 1.0 - u
            return int(round(u * (W - 1)))

        def ang_to_py(deg):
            # deg in [+90 (crown) .. 0 (equator) .. -90 (keel)]
            t = (90.0 - deg) / 180.0
            return y0 + int(round(t * 511))

        # Subtle top-to-bottom aircraft white fuselage shading + light grey belly fairing
        for yl in range(512):
            deg = 90.0 - 180.0 * (yl / 511.0)
            if deg < -36.0:
                col = BELLY_GREY
            elif deg < -32.0:
                f = (deg + 36.0) / 4.0
                col = tuple(int(BELLY_GREY[i] * (1 - f) + 242 * f) for i in range(3))
            else:
                sh = int(6 * math.sin(math.radians(deg)))
                col = (max(0, min(255, 242 + sh)), max(0, min(255, 244 + sh)), max(0, min(255, 247 + sh)))
            d.line([(0, y0 + yl), (W - 1, y0 + yl)], fill=col)

        # Sweeping Sundair aft crimson & gold tail-transition curve (fx = -12.1 to -18.8, clear of door L2!)
        poly_c = []
        poly_g = []
        for step in range(40):
            t = step / 39.0
            fx = -12.1 - t * 6.68
            deg_top = -54.0 + t * 144.0  # sweeps smoothly from aft belly up to tail crown
            poly_c.append((fx_to_px(fx), ang_to_py(min(90.0, deg_top))))
            poly_g.append((fx_to_px(fx), ang_to_py(min(90.0, deg_top + 7.5))))
        tail_x = fx_to_px(-18.78)
        poly_c.extend([(tail_x, y0 + 511), (fx_to_px(-12.1), y0 + 511)])
        d.polygon(poly_c, fill=CRIMSON)
        # Golden accent ribbon tracing leading edge of crimson tail sweep
        for i in range(len(poly_g) - 1):
            d.line([poly_g[i], poly_g[i + 1]], fill=GOLD, width=14)
        # Subtle thin crimson + gold waterline cheatline along lower fuselage waist
        y_ch1 = ang_to_py(-28.0)
        y_ch2 = ang_to_py(-32.0)
        x_nose_ch = fx_to_px(16.6)
        x_aft_ch = fx_to_px(-12.5)
        d.rectangle([min(x_nose_ch, x_aft_ch), y_ch1, max(x_nose_ch, x_aft_ch), y_ch1 + 8], fill=CRIMSON)
        d.rectangle([min(x_nose_ch, x_aft_ch), y_ch2, max(x_nose_ch, x_aft_ch), y_ch2 + 5], fill=GOLD)

        # Wing-root belly fairing patch (fx = +5.2 .. -4.2, lower belly)
        xw0, xw1 = sorted([fx_to_px(5.2), fx_to_px(-4.2)])
        d.rounded_rectangle([xw0, ang_to_py(-24.0), xw1, y0 + 511], radius=24, fill=(182, 188, 195), outline=(146, 152, 160), width=3)

        # Metallic fuselage panel seams & ring frames (every 2.2 m) + radome seam at fx=+17.15
        for fx_ring in [17.15, 14.5, 12.8, 10.6, 8.2, 5.8, 3.4, 1.0, -1.4, -3.8, -6.2, -8.6, -11.0, -13.4, -15.8]:
            px = fx_to_px(fx_ring)
            w_ln = 3 if abs(fx_ring - 17.15) < 0.1 else 1
            col_ln = (120, 126, 134) if abs(fx_ring - 17.15) < 0.1 else SEAM
            d.line([(px, y0), (px, y0 + 511)], fill=col_ln, width=w_ln)
            hmap[y0:y0 + 512, max(0, px - 1):min(W, px + 2)] = 0.28

        # Horizontal skin lap seams
        for deg_s in (42.0, 22.0, -14.0, -36.0):
            py = ang_to_py(deg_s)
            d.line([(0, py), (W - 1, py)], fill=SEAM, width=1)
            hmap[max(y0, py - 1):min(y0 + 512, py + 1), :] = 0.36

        # Crisp L1/R1 (fx=+12.1) & L2/R2 (fx=-11.8) Passenger Doors + Cargo Doors!
        for dfx, is_front in [(12.1, True), (-11.8, False)]:
            dx0, dx1 = sorted([fx_to_px(dfx + 0.48), fx_to_px(dfx - 0.48)])
            dy0, dy1 = ang_to_py(26.0), ang_to_py(-26.0)
            d.rounded_rectangle([dx0, dy0, dx1, dy1], radius=8, outline=(105, 110, 118), width=3)
            # Red/white aviation safety stencil border around door
            d.rounded_rectangle([dx0 - 4, dy0 - 4, dx1 + 4, dy1 + 4], radius=10, outline=CRIMSON, width=2)
            # Door window + recessed aluminum door handle
            dmx = (dx0 + dx1) // 2
            dmy = ang_to_py(11.0)
            d.rounded_rectangle([dmx - 7, dmy - 11, dmx + 7, dmy + 11], radius=5, fill=(20, 30, 42), outline=(140, 146, 154), width=2)
            d.rectangle([dmx - 10, ang_to_py(-4.0), dmx + 10, ang_to_py(-7.0)], fill=(135, 140, 148), outline=(72, 76, 82), width=1)
            hmap[dy0:dy1, max(0, dx0 - 1):min(W, dx0 + 2)] = 0.15
            hmap[dy0:dy1, max(0, dx1 - 1):min(W, dx1 + 2)] = 0.15

        # Twin Overwing Emergency Exits (fx = +1.75 and +0.75)
        for efx in (1.75, 0.75):
            ex0, ex1 = sorted([fx_to_px(efx + 0.34), fx_to_px(efx - 0.34)])
            ey0, ey1 = ang_to_py(18.0), ang_to_py(-16.0)
            d.rounded_rectangle([ex0, ey0, ex1, ey1], radius=6, outline=CRIMSON, width=2)
            d.rounded_rectangle([ex0 + 3, ey0 + 3, ex1 - 3, ey1 - 3], radius=5, outline=(130, 136, 142), width=1)

        # Forward & Aft Cargo Hold Doors on STARBOARD side only (authentic Airbus A320!)
        if flip_x:
            for cfx in (8.0, -6.8):
                cx0, cx1 = sorted([fx_to_px(cfx + 0.92), fx_to_px(cfx - 0.92)])
                cy0, cy1 = ang_to_py(-24.0), ang_to_py(-56.0)
                d.rounded_rectangle([cx0, cy0, cx1, cy1], radius=6, outline=(112, 118, 126), width=3)
                d.rectangle([cx0 + 4, cy1 - 10, cx1 - 4, cy1 - 4], fill=(224, 178, 22))

        # 35 Framed Oval Passenger Cabin Windows (with subtle reflection, dark cabin depth & varied cream window blinds!)
        win_fxs = ([10.55 - i * 0.56 for i in range(15)] +
                   [1.75, 0.75] +
                   [-0.25 - i * 0.56 for i in range(18)])
        wy_c = ang_to_py(10.5)
        for idx_w, wfx in enumerate(win_fxs):
            wx = fx_to_px(wfx)
            rx, ry = 8, 13
            # Outer aluminum window bezel
            d.rounded_rectangle([wx - rx - 2, wy_c - ry - 2, wx + rx + 2, wy_c + ry + 2],
                                radius=7, fill=(184, 190, 196), outline=(138, 144, 152), width=1)
            # Dark cabin glass interior with subtle top sky reflection
            d.rounded_rectangle([wx - rx, wy_c - ry, wx + rx, wy_c + ry], radius=6, fill=(16, 26, 38))
            d.rounded_rectangle([wx - rx + 2, wy_c - ry + 2, wx + rx - 2, wy_c - 1], radius=4, fill=(44, 68, 92))
            # Occasional half-pulled cream passenger shade for photorealistic life
            if (idx_w * 7 + (3 if flip_x else 0)) % 11 == 0:
                d.rectangle([wx - rx + 1, wy_c - ry + 1, wx + rx - 1, wy_c + 2], fill=(224, 220, 208))
            hmap[max(y0, wy_c - ry):min(y0 + 512, wy_c + ry), max(0, wx - rx):min(W, wx + rx)] = 0.22

        # Crisp Painted "SUNDAIR" Branding above forward windows (reads L->R on BOTH sides!)
        bx0, bx1 = sorted([fx_to_px(10.6), fx_to_px(3.2)])
        by0, by1 = ang_to_py(42.0), ang_to_py(18.0)
        draw_centered(d, (bx0, by0, bx1, by1), "SUNDAIR", load_font(56, bold=True), CRIMSON)
        # Golden sun-arc accent right above SUNDAIR
        d.arc([bx0 + 18, by0 - 20, bx1 - 18, by0 + 34], start=195, end=345, fill=GOLD, width=6)

        # Registration "D-ASGK" + German Flag + "AIRBUS A320-214" aft of wing
        rx0, rx1 = sorted([fx_to_px(-7.4), fx_to_px(-10.8)])
        ry0, ry1 = ang_to_py(-2.0), ang_to_py(-20.0)
        draw_centered(d, (rx0, ry0, rx1, ry1), "D-ASGK", load_font(30, bold=True), DARK_SLATE)
        fx_flag = rx0 - 44 if not flip_x else rx1 + 10
        draw_german_flag(d, max(4, min(W - 40, fx_flag)), ry0 + 8, 34, 21)
        ax0, ax1 = sorted([fx_to_px(15.2), fx_to_px(13.0)])
        draw_centered(d, (ax0, ang_to_py(-12.0), ax1, ang_to_py(-23.0)), "AIRBUS A320", load_font(16, bold=True), (72, 78, 88))

        # Subtle dark radome anti-glare & pitot / static port dots near nose
        for pfx, pdeg in [(16.4, -8.0), (15.8, -14.0), (14.2, -10.0)]:
            px, py = fx_to_px(pfx), ang_to_py(pdeg)
            d.rectangle([px - 4, py - 2, px + 4, py + 2], fill=(120, 126, 134), outline=(198, 22, 42), width=1)

    draw_fuselage_side(0, flip_x=False)      # Port (Left)
    draw_fuselage_side(512, flip_x=True)     # Starboard (Right)

    img = blend_metal_grain(img, os.path.join(PH_PLCZ, "ph_metal_diff.jpg"), strength=0.014)
    save_baseline_jpg(img, "a320_sundair_fuselage_diff.jpg", quality=87)
    nor = height_to_normal(hmap, strength=2.4).resize((1024, 512), Image.Resampling.LANCZOS)
    save_baseline_jpg(nor, "a320_sundair_fuselage_nor.jpg", quality=85)

    # ------------------------------------------------------------------
    # Wing + Vertical Tailfin + CFM56-5B Fan Disk + Nacelle/Sharklet Atlas (1024x1024)
    # ------------------------------------------------------------------
    W2, H2 = 1024, 1024
    wt = Image.new("RGB", (W2, H2), (210, 215, 220))
    dw = ImageDraw.Draw(wt)

    # TL (0..512, 0..512): Vertical Tailfin (u: LE->TE, v: root->tip -> PIL y=512 root, y=0 tip)
    dw.rectangle([0, 0, 512, 512], fill=CRIMSON)
    # Sweeping golden sun-burst concentric arcs on Sundair tailfin
    for r_sun, col_s, wd in [(360, (214, 34, 46), 44), (290, (238, 128, 24), 28), (230, GOLD, 22), (170, (250, 212, 74), 14)]:
        dw.arc([160 - r_sun, 420 - r_sun, 160 + r_sun, 420 + r_sun], start=200, end=355, fill=col_s, width=wd)
    # Brushed aluminum leading-edge strip (left 34 px) & rudder hinge seam (x=370)
    dw.rectangle([0, 0, 32, 512], fill=(208, 214, 220))
    dw.line([(32, 0), (32, 512)], fill=(120, 126, 134), width=3)
    dw.line([(368, 0), (368, 512)], fill=(116, 12, 24), width=4)
    for ry in range(64, 512, 64):
        dw.line([(32, ry), (512, ry)], fill=(162, 18, 34), width=1)
    # Crisp "KSF" / Sun emblem badge
    dw.ellipse([190, 170, 340, 320], outline=(252, 224, 110), width=8)
    draw_centered(dw, (194, 206, 336, 286), "SUNDAIR", load_font(26, bold=True), (255, 248, 232))

    # TR (512..1024, 0..512): Swept Wing Skin (x=512 root -> 1024 tip; y=0 LE -> 512 TE)
    dw.rectangle([512, 0, 1024, 512], fill=(208, 212, 217))
    # Metallic leading-edge slat silver anti-ice strip
    dw.rectangle([512, 0, 1024, 54], fill=(224, 228, 234))
    dw.line([(512, 54), (1024, 54)], fill=(138, 144, 152), width=3)
    # Darker Corogard metallic structural wingbox center
    dw.rectangle([528, 100, 956, 336], fill=(176, 182, 190), outline=(134, 140, 148), width=2)
    # Flap / spoiler / aileron hinge lines
    dw.line([(512, 340), (1024, 340)], fill=(118, 124, 132), width=4)
    dw.line([(512, 412), (1024, 412)], fill=(134, 140, 148), width=2)
    for wx in range(560, 1024, 54):
        dw.line([(wx, 54), (wx, 512)], fill=(150, 156, 164), width=1)
    # Yellow emergency escape walkway markings & red NO STEP boxes near wing root
    dw.rectangle([532, 130, 675, 322], outline=(232, 184, 24), width=5)
    dw.rectangle([684, 160, 770, 290], outline=(196, 36, 40), width=3)
    draw_centered(dw, (686, 204, 768, 246), "NO STEP", load_font(16, bold=True), (196, 36, 40))

    # BL (0..512, 512..1024): CFM56-5B 24-Blade Turbofan Disk + Black/White Spiral Spinner
    cx, cy, R = 256, 768, 242
    dw.rectangle([0, 512, 512, 1024], fill=(22, 26, 32))
    dw.ellipse([cx - R, cy - R, cx + R, cy + R], fill=(18, 22, 26), outline=(170, 176, 184), width=6)
    # 24 swept titanium fan blades
    for bi in range(24):
        a0 = 2.0 * math.pi * bi / 24.0
        a1 = a0 + 0.16
        a_mid = a0 + 0.06
        p_in0 = (cx + math.cos(a0) * 56, cy + math.sin(a0) * 56)
        p_out0 = (cx + math.cos(a0 + 0.14) * (R - 8), cy + math.sin(a0 + 0.14) * (R - 8))
        p_out1 = (cx + math.cos(a1 + 0.14) * (R - 8), cy + math.sin(a1 + 0.14) * (R - 8))
        p_in1 = (cx + math.cos(a1) * 56, cy + math.sin(a1) * 56)
        sh = 112 + int(34 * math.sin(a0 * 2.0 + 0.6))
        dw.polygon([p_in0, p_out0, p_out1, p_in1], fill=(sh, sh + 4, sh + 10), outline=(42, 46, 54))
        # Polished titanium leading edge highlight
        dw.line([p_in0, p_out0], fill=(208, 214, 222), width=3)
    # Mid-span clapper ring & black cone spinner with crisp white spiral!
    dw.ellipse([cx - 150, cy - 150, cx + 150, cy + 150], outline=(84, 90, 98), width=4)
    dw.ellipse([cx - 64, cy - 64, cx + 64, cy + 64], fill=(24, 26, 30), outline=(92, 98, 106), width=3)
    sp_pts = []
    for k in range(42):
        t = k / 41.0
        ang = t * 2.4 * math.pi
        rr = 5.0 + t * 50.0
        sp_pts.append((cx + math.cos(ang) * rr, cy + math.sin(ang) * rr))
    dw.line(sp_pts, fill=(246, 248, 250), width=7)

    # BR (512..1024, 512..1024): CFM56 Cowling Skin (upper) & Crimson Sharklet (lower)
    dw.rectangle([512, 512, 1024, 768], fill=(238, 240, 244))
    # Chrome intake lip band (left 58 px), thrust reverser groove, dark metallic exhaust rim
    dw.rectangle([512, 512, 574, 768], fill=(204, 210, 218))
    dw.line([(574, 512), (574, 768)], fill=(120, 126, 134), width=3)
    dw.line([(780, 512), (780, 768)], fill=(96, 102, 110), width=5)
    dw.rectangle([956, 512, 1024, 768], fill=(116, 120, 126))
    # Red jet-intake DANGER chevron & latch marks
    dw.polygon([(622, 624), (668, 608), (668, 640)], fill=CRIMSON)
    draw_centered(dw, (674, 608, 764, 642), "DANGER", load_font(18, bold=True), CRIMSON)
    for ly in (548, 636, 728):
        dw.line([(574, ly), (956, ly)], fill=(176, 182, 188), width=2)
    # Sharklet lower half (PIL y=768..1024): Sundair crimson + sweeping gold ribbon
    dw.rectangle([512, 768, 1024, 1024], fill=CRIMSON)
    dw.polygon([(512, 956), (1024, 836), (1024, 880), (512, 996)], fill=GOLD)
    dw.line([(512, 768), (1024, 768)], fill=CRIMSON_DK, width=4)

    wt = blend_metal_grain(wt, os.path.join(PH_PLCZ, "ph_metal_diff.jpg"), strength=0.016)
    save_baseline_jpg(wt, "a320_sundair_wing_tail_diff.jpg", quality=87)

    # ------------------------------------------------------------------
    # Ground Support Equipment (GSE) + Landing Gear Tire/Hub Atlas (1024x1024)
    # ------------------------------------------------------------------
    gse = Image.new("RGB", (1024, 1024), (210, 214, 218))
    dg = ImageDraw.Draw(gse)

    # TL (0..512, 0..512): Passenger Airstairs Side Panel ("KASSEL AIRPORT · KSF")
    dg.rectangle([0, 0, 512, 512], fill=(242, 244, 246))
    dg.rectangle([0, 0, 512, 72], fill=CRIMSON)
    dg.rectangle([0, 72, 512, 90], fill=GOLD)
    dg.rectangle([0, 444, 512, 512], fill=(42, 46, 52))
    # Yellow/black safety chevron stripe at bottom
    for sx in range(-64, 576, 48):
        dg.polygon([(sx, 456), (sx + 24, 456), (sx + 48, 502), (sx + 24, 502)], fill=(238, 188, 18))
    draw_centered(dg, (20, 148, 492, 260), "KASSEL AIRPORT", load_font(48, bold=True), (20, 42, 82))
    draw_centered(dg, (20, 262, 492, 336), "KSF  *  PASSENGER STAIRS 01", load_font(26, bold=True), CRIMSON)
    dg.rectangle([10, 10, 502, 502], outline=(146, 152, 160), width=4)

    # TR (512..1024, 0..512): Diamond-Plate Metallic Stair Treads + Yellow Safety Edge
    dp = load_ph(os.path.join(VEH_TEX, "diamond_plate_albedo.png"), (512, 512), "RGB", (156, 162, 168))
    gse.paste(dp, (512, 0))
    for ty in range(0, 512, 64):
        dg.rectangle([512, ty, 1024, ty + 12], fill=(238, 188, 18))
        dg.line([(512, ty + 12), (1024, ty + 12)], fill=(58, 62, 68), width=3)

    # BL (0..512, 512..1024): Schopf F59 Pushback Tug Safety-Yellow Steel + Chevrons
    tug_base = Image.new("RGB", (512, 512), (234, 174, 18))
    tug_base = blend_metal_grain(tug_base, os.path.join(PH_PLCZ, "ph_metal_diff.jpg"), strength=0.09)
    gse.paste(tug_base, (0, 512))
    # Lower black/yellow hazard bumper band + dark grille slats
    dg.rectangle([0, 910, 512, 1024], fill=(32, 34, 38))
    for sx in range(-64, 576, 44):
        dg.polygon([(sx, 916), (sx + 22, 916), (sx + 44, 1018), (sx + 22, 1018)], fill=(238, 184, 16))
    dg.rectangle([28, 540, 224, 668], fill=(38, 42, 48), outline=(22, 24, 28), width=4)
    for gy in range(554, 660, 14):
        dg.line([(36, gy), (216, gy)], fill=(76, 82, 88), width=5)
    draw_centered(dg, (236, 560, 494, 650), "SCHOPF F59", load_font(34, bold=True), (24, 26, 30))
    draw_centered(dg, (24, 720, 488, 820), "KSF RAMP OPS  *  04", load_font(36, bold=True), (24, 26, 30))

    # BR (512..1024, 512..1024): Aircraft Rubber Tire & Alloy Hubcap (radial center 768, 768)
    wcx, wcy = 768, 768
    dg.rectangle([512, 512, 1024, 1024], fill=(34, 36, 40))
    # Ribbed tire tread lines around perimeter
    for r_tr in range(236, 178, -10):
        dg.ellipse([wcx - r_tr, wcy - r_tr, wcx + r_tr, wcy + r_tr], outline=(22, 24, 28), width=3)
    dg.ellipse([wcx - 242, wcy - 242, wcx + 242, wcy + 242], outline=(48, 50, 54), width=4)
    # Silver aircraft alloy rim + lug bolts + central brake hub cap
    dg.ellipse([wcx - 122, wcy - 122, wcx + 122, wcy + 122], fill=(184, 190, 196), outline=(92, 96, 102), width=6)
    dg.ellipse([wcx - 98, wcy - 98, wcx + 98, wcy + 98], fill=(148, 154, 162), outline=(66, 70, 76), width=4)
    for bi in range(12):
        ang = 2.0 * math.pi * bi / 12.0
        bx, by = wcx + int(math.cos(ang) * 76), wcy + int(math.sin(ang) * 76)
        dg.ellipse([bx - 8, by - 8, bx + 8, by + 8], fill=(64, 68, 74), outline=(218, 222, 226), width=2)
    dg.ellipse([wcx - 42, wcy - 42, wcx + 42, wcy + 42], fill=(198, 204, 210), outline=(74, 78, 84), width=4)
    save_baseline_jpg(gse, "a320_gse_atlas.jpg", quality=86)


# ==============================================================================
# 2. CESSNA CITATION XLS+ BUSINESS JET (D-CKSF) FUSELAGE LIVERY
# ==============================================================================
def gen_bizjet_textures():
    W, H = 1024, 512
    img = Image.new("RGB", (W, H), (245, 246, 248))
    d = ImageDraw.Draw(img)
    NAVY = (18, 40, 88)
    GOLD = (196, 158, 72)

    def draw_side(y0, flip_x):
        def fx_to_px(fx):
            # fx in [+8.6 .. -8.6] (length 17.2 m)
            u = (8.6 - fx) / 17.2
            if flip_x:
                u = 1.0 - u
            return int(round(u * (W - 1)))

        def deg_to_py(deg):
            return y0 + int(round((90.0 - deg) / 180.0 * 255))

        # Pearl white base + silver-grey belly
        d.rectangle([0, y0, W, y0 + 256], fill=(246, 247, 249))
        d.rectangle([0, deg_to_py(-34.0), W, y0 + 255], fill=(208, 212, 218))

        # Sweeping executive deep-navy & metallic-gold double cheatline curving up into tail
        pts_n, pts_g = [], []
        for s in range(36):
            t = s / 35.0
            fx = 7.4 - t * 15.8
            deg_line = -12.0 + (0.0 if fx > -2.5 else ((-2.5 - fx) / 6.0) ** 1.6 * 78.0)
            pts_n.append((fx_to_px(fx), deg_to_py(min(84.0, deg_line))))
            pts_g.append((fx_to_px(fx), deg_to_py(min(88.0, deg_line + 8.0))))
        for i in range(len(pts_n) - 1):
            d.line([pts_n[i], pts_n[i + 1]], fill=NAVY, width=14)
            d.line([pts_g[i], pts_g[i + 1]], fill=GOLD, width=6)

        # 6 sleek smoked oval executive cabin windows
        wy = deg_to_py(12.0)
        for wfx in (3.1, 2.0, 0.9, -0.2, -1.3, -2.4):
            wx = fx_to_px(wfx)
            d.rounded_rectangle([wx - 12, wy - 10, wx + 12, wy + 10], radius=6, fill=(18, 28, 42), outline=(140, 146, 154), width=2)
            d.rounded_rectangle([wx - 9, wy - 8, wx + 9, wy - 1], radius=4, fill=(48, 72, 98))

        # Airstair cabin door outline on port side (fx=+4.5)
        if not flip_x:
            dx0, dx1 = sorted([fx_to_px(4.95), fx_to_px(4.05)])
            d.rounded_rectangle([dx0, deg_to_py(24.0), dx1, deg_to_py(-28.0)], radius=6, outline=(112, 118, 126), width=2)

        # Registration D-CKSF + German flag
        rx0, rx1 = sorted([fx_to_px(-3.2), fx_to_px(-5.8)])
        draw_centered(d, (rx0, deg_to_py(18.0), rx1, deg_to_py(-4.0)), "D-CKSF", load_font(22, bold=True), NAVY)
        draw_german_flag(d, rx0 - 30 if not flip_x else rx1 + 6, deg_to_py(14.0), 24, 15)

    draw_side(0, False)
    draw_side(256, True)
    img = blend_metal_grain(img, os.path.join(PH_PLCZ, "ph_metal_diff.jpg"), strength=0.014)
    save_baseline_jpg(img, "bizjet_citation_diff.jpg", quality=87)


# ==============================================================================
# 3. MS FULDA KASSEL CARGO BARGE (52 m BINNENSCHIFF) + ISO CONTAINERS + DETAILS
# ==============================================================================
def gen_barge_textures():
    # A. Weathered Marine Hull Steel + Corrugated Aluminium Hatch Covers + Deck Atlas (1024x1024)
    W, H = 1024, 1024
    hull = Image.new("RGB", (W, H), (44, 52, 62))
    nor_h = np.full((H, W), 0.5, dtype=np.float32)

    ph_steel = load_ph(os.path.join(PH_BYUA, "ph_bridge_steel_diff.jpg"), (512, 512))
    ph_rust = load_ph(os.path.join(PH_URAL, "rusty_metal_02_diff.jpg"), (512, 512))
    ph_corr = load_ph(os.path.join(PH_URAL, "corrugated_iron_diff.jpg"), (512, 512))
    ph_corr_n = load_ph(os.path.join(PH_URAL, "corrugated_iron_nor.jpg"), (256, 256))
    ph_rust_n = load_ph(os.path.join(PH_URAL, "rusty_metal_02_nor.jpg"), (256, 256))
    ph_metal = load_ph(os.path.join(PH_PLCZ, "ph_metal_diff.jpg"), (512, 512))

    # Top half (y=0..512, v=0.5..1.0): Hull exterior wall
    #   y=0..46   (top): Crisp white gunwale trim & rubbing strake
    #   y=46..328 (mid): Dark marine charcoal-navy welded steel hull with rust streaks
    #   y=328..356: Waterline scum / algae / tide-mark band
    #   y=356..512: Oxide-red anti-fouling lower hull
    steel_top = tile_image(ph_steel, 1024, 512)
    rust_top = tile_image(ph_rust, 1024, 512)
    st_arr = np.asarray(steel_top, dtype=np.float32)
    ru_arr = np.asarray(rust_top, dtype=np.float32)

    top_arr = np.zeros((512, 1024, 3), dtype=np.float32)
    # Dark marine slate paint tinted over Poly Haven bridge steel + subtle rust patches
    dark_hull = np.clip(st_arr * np.array([0.36, 0.42, 0.50]) + ru_arr * 0.14, 0, 255)
    red_hull = np.clip(st_arr * np.array([0.85, 0.24, 0.18]) + ru_arr * np.array([0.38, 0.12, 0.08]), 0, 255)
    white_trim = np.clip(226.0 + (st_arr - st_arr.mean()) * 0.22, 185, 252)

    top_arr[0:48] = white_trim[0:48]
    top_arr[48:334] = dark_hull[48:334]
    # Waterline dark-green algae & salt crust band (324..358)
    for y in range(324, 358):
        f = 1.0 - abs(y - 341) / 17.0
        scum = np.array([52.0, 68.0, 48.0])
        base = dark_hull[y] if y < 342 else red_hull[y]
        top_arr[y] = base * (1.0 - 0.55 * f) + scum * (0.55 * f)
    top_arr[358:512] = red_hull[358:512]
    hull.paste(Image.fromarray(top_arr.astype(np.uint8), "RGB"), (0, 0))

    dh = ImageDraw.Draw(hull)
    # Welded hull plate horizontal strakes & vertical butt seams + subtle rust drips from hawsepipes/scuppers
    for sy in (48, 138, 232, 336, 428):
        dh.line([(0, sy), (1024, sy)], fill=(26, 30, 36), width=3)
        nor_h[max(0, sy - 1):min(512, sy + 2), :] = 0.25
    for sx in range(0, 1024, 96):
        dh.line([(sx, 48), (sx, 512)], fill=(30, 34, 40), width=2)
        nor_h[48:512, max(0, sx - 1):min(1024, sx + 1)] = 0.30
    # Subtle blended rust streaks dripping downward from upper scuppers (placed clear of vessel nameplates!)
    rust_overlay = hull.copy()
    dro = ImageDraw.Draw(rust_overlay)
    rng = np.random.RandomState(1552)
    for sx in (368, 456, 558, 654):
        dh.rectangle([sx - 4, 54, sx + 4, 62], fill=(18, 20, 24))
        for k in range(16):
            rx = sx + int(rng.randn() * 4.5)
            rl = rng.randint(55, 195)
            dro.line([(rx, 62), (rx + rng.randint(-3, 3), 62 + rl)], fill=(128, 66, 36), width=3)
    rust_overlay = rust_overlay.filter(ImageFilter.GaussianBlur(radius=1.8))
    hull = Image.blend(hull, rust_overlay, 0.55)
    dh = ImageDraw.Draw(hull)
    # White metric waterline draft marks ("14  16  18  20") at bow, midship, and stern
    f_dm = load_font(16, bold=True)
    for mx in (76, 504, 932):
        for idx_d, lbl in enumerate(["22", "20", "18", "16", "14"]):
            my = 286 + idx_d * 34
            dh.line([(mx - 12, my), (mx - 2, my)], fill=(238, 240, 242), width=3)
            dh.text((mx + 2, my - 9), lbl, font=f_dm, fill=(238, 240, 242))
    # Prominent crisp bow/quarter painted vessel name "MS FULDA * KASSEL" directly on dark upper hull!
    draw_centered(dh, (40, 74, 340, 166), "MS FULDA", load_font(46, bold=True), (246, 246, 242))
    draw_centered(dh, (40, 166, 340, 218), "KASSEL  *  ENI 04028410", load_font(20, bold=True), (242, 204, 58))
    draw_centered(dh, (710, 78, 990, 164), "MS FULDA", load_font(42, bold=True), (246, 246, 242))
    draw_centered(dh, (710, 164, 990, 214), "KASSEL  *  52m / 850t", load_font(19, bold=True), (242, 204, 58))

    # Bottom-Left (0..512, 512..1024): Corrugated Aluminium Sliding Hatch Covers (Lukendeckel)
    c_arr = np.asarray(ph_corr, dtype=np.float32)
    rib_y = 0.84 + 0.16 * np.sin(np.arange(512)[:, None] * (2.0 * math.pi / 20.0))
    alu_corr = np.clip((c_arr * 0.72 + 52.0) * rib_y[:, :, None], 58, 224).astype(np.uint8)
    hull.paste(Image.fromarray(alu_corr, "RGB"), (0, 512))
    # Hatch panel overlap seams + lifting padeyes
    for hx in range(0, 512, 85):
        dh.line([(hx, 512), (hx, 1024)], fill=(78, 84, 92), width=4)
        nor_h[512:1024, max(0, hx - 2):min(512, hx + 2)] = 0.20

    # Bottom-Right (512..1024, 512..1024): Dark Non-Slip Weathered Steel Deck + Coaming Trim
    m_arr = np.asarray(ph_metal, dtype=np.float32)
    r_arr = np.asarray(ph_rust, dtype=np.float32)
    deck_arr = np.clip(m_arr * np.array([0.46, 0.49, 0.52]) + r_arr * 0.16, 32, 190).astype(np.uint8)
    hull.paste(Image.fromarray(deck_arr, "RGB"), (512, 512))
    # Anti-slip deck tread plate lines & yellow/black coaming edge warning stripe at very bottom
    for dy in range(512, 920, 64):
        dh.line([(512, dy), (1024, dy)], fill=(44, 48, 54), width=2)
    dh.rectangle([512, 920, 1024, 1024], fill=(28, 32, 38))
    draw_centered(dh, (526, 932, 1010, 1012), "MS FULDA  *  KASSEL", load_font(38, bold=True), (246, 246, 242))

    save_baseline_jpg(hull, "barge_hull_steel_diff.jpg", quality=86)

    # Normal & roughness map for hull (512x512)
    nor_base = height_to_normal(nor_h, strength=2.6).resize((512, 512), Image.Resampling.LANCZOS)
    # Stamp genuine Poly Haven corrugated_iron normal into BL quadrant (0..256, 256..512) & rusty_metal normal into top/BR
    nor_base.paste(ph_corr_n, (0, 256))
    nor_top_arr = np.asarray(nor_base, dtype=np.float32)
    rn_tile = np.asarray(tile_image(ph_rust_n, 512, 256), dtype=np.float32)
    nor_top_arr[0:256] = np.clip(nor_top_arr[0:256] * 0.55 + rn_tile * 0.45, 0, 255)
    save_baseline_jpg(Image.fromarray(nor_top_arr.astype(np.uint8), "RGB"), "barge_hull_steel_nor.jpg", quality=85)

    # Roughness map from Poly Haven rusty_metal_02_rough
    ph_rr = load_ph(os.path.join(PH_URAL, "rusty_metal_02_rough.jpg"), (512, 512), "L", (160,))
    save_baseline_jpg(ph_rr.convert("RGB"), "barge_hull_steel_rough.jpg", quality=84)

    # ------------------------------------------------------------------
    # B. 4 Authentic Weathered 20-ft ISO Shipping Containers Atlas (1024x1024) + Normal
    # ------------------------------------------------------------------
    cont = Image.new("RGB", (1024, 1024), (80, 80, 80))
    cnor = Image.new("RGB", (512, 512), (128, 128, 255))
    c_corr_l = np.asarray(ph_corr.convert("L"), dtype=np.float32) / 255.0
    r_rgb = np.asarray(ph_rust, dtype=np.float32)

    # Build strong vertical shipping-container corrugation pattern blended with Poly Haven corrugated_iron
    xs = np.arange(512)[None, :]
    rib = 0.5 + 0.5 * np.sin(xs * (2.0 * math.pi / 22.0))
    rib_prof = np.clip(0.76 + 0.24 * rib * 0.75 + (c_corr_l - 0.5) * 0.28, 0.55, 1.15)
    rib_h = np.broadcast_to((rib * 0.65 + c_corr_l * 0.35), (512, 512)).astype(np.float32)
    q_nor = height_to_normal(rib_h, strength=3.4).resize((256, 256), Image.Resampling.LANCZOS)

    specs = [
        (0,   0,   (226, 102, 18),  "HAPAG-LLOYD",  "HLXU 402819 6", (24, 48, 106),  (255, 252, 245)),
        (512, 0,   (82, 162, 206),  "MAERSK",       "MSKU 884120 2", (248, 250, 252),(248, 250, 252)),
        (0,   512, (26, 62, 114),   "FULDA CARGO",  "KSFU 204910 4", (242, 188, 28), (248, 248, 246)),
        (512, 512, (186, 34, 38),   "HAMBURG SUED", "SUDU 519304 8", (248, 248, 246),(248, 248, 246)),
    ]
    for qx, qy, base_c, brand, serial, accent_c, text_c in specs:
        arr = np.zeros((512, 512, 3), dtype=np.float32)
        for c in range(3):
            arr[:, :, c] = base_c[c] * rib_prof
        # Subtle corner & lower-edge marine rust wear using Poly Haven rusty_metal_02
        wear = np.zeros((512, 512), dtype=np.float32)
        wear[430:512, :] = np.linspace(0.0, 0.34, 82)[:, None]
        wear[0:40, :] = np.linspace(0.24, 0.0, 40)[:, None]
        arr = arr * (1.0 - wear[:, :, None]) + r_rgb * wear[:, :, None]
        tile = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")
        dt = ImageDraw.Draw(tile)
        # Top & bottom structural box-beam rails (flat, unribbed) + corner castings
        rail_c = tuple(max(0, int(v * 0.78)) for v in base_c)
        dt.rectangle([0, 0, 512, 34], fill=rail_c)
        dt.rectangle([0, 478, 512, 512], fill=rail_c)
        dt.rectangle([0, 0, 24, 512], fill=rail_c)
        dt.rectangle([488, 0, 512, 512], fill=rail_c)
        for cx0, cy0 in [(0, 0), (476, 0), (0, 476), (476, 476)]:
            dt.rectangle([cx0, cy0, cx0 + 36, cy0 + 36], fill=(56, 60, 66), outline=(28, 30, 34), width=3)
            dt.ellipse([cx0 + 10, cy0 + 10, cx0 + 26, cy0 + 26], fill=(22, 24, 28))
        # Brand graphic + bold lettering + ISO container serial code + tare/max gross placard
        draw_centered(dt, (42, 160, 470, 280), brand, load_font(54, bold=True), text_c)
        dt.rectangle([58, 288, 454, 302], fill=accent_c)
        dt.text((314, 52), serial, font=load_font(20, bold=True), fill=text_c)
        dt.text((314, 78), "22G1  MAX 30.48t", font=load_font(15, bold=False), fill=text_c)
        # Yellow/black height warning triangle + vertical door-lock shadow lines near right edge
        dt.rectangle([44, 52, 128, 86], fill=(238, 188, 18), outline=(24, 24, 24), width=2)
        draw_centered(dt, (44, 52, 128, 86), "ISO 20'", load_font(16, bold=True), (20, 22, 26))
        cont.paste(tile, (qx, qy))
        cnor.paste(q_nor, (qx // 2, qy // 2))

    save_baseline_jpg(cont, "barge_containers_atlas.jpg", quality=86)
    save_baseline_jpg(cnor, "barge_containers_nor.jpg", quality=85)

    # ------------------------------------------------------------------
    # C. Wheelhouse Enamel / Lifebuoys / Radar Console + Bulk Gravel Cargo (1024x512)
    # ------------------------------------------------------------------
    wh = Image.new("RGB", (1024, 512), (236, 238, 240))
    dwh = ImageDraw.Draw(wh)
    # Left half (0..512, 0..512): Marine cabin enamel + signs + lifebuoy + radar console
    enamel = blend_metal_grain(Image.new("RGB", (512, 512), (238, 240, 242)), os.path.join(PH_PLCZ, "ph_metal_diff.jpg"), 0.04)
    wh.paste(enamel, (0, 0))
    # Subtle welded white cabin seams
    for xy in range(64, 512, 64):
        dwh.line([(0, xy), (512, xy)], fill=(204, 208, 214), width=1)
    # Blue/White German Inland Waterway Sign (256..384, 0..128)
    dwh.rectangle([256, 0, 384, 128], fill=(24, 72, 148), outline=(245, 246, 248), width=8)
    dwh.polygon([(320, 18), (366, 64), (320, 110), (274, 64)], fill=(248, 248, 248))
    # Orange/White Lifebuoy Face (384..512, 0..128)
    dwh.rectangle([384, 0, 512, 128], fill=(232, 74, 20))
    for lx in (400, 464):
        dwh.rectangle([lx, 0, lx + 24, 128], fill=(248, 248, 246))
    # Interior Wheelhouse Radar Console (256..512, 256..512)
    dwh.rectangle([256, 256, 512, 512], fill=(32, 36, 42))
    dwh.ellipse([284, 284, 484, 484], fill=(12, 38, 26), outline=(88, 96, 104), width=6)
    for rr in (32, 64, 92):
        dwh.ellipse([384 - rr, 384 - rr, 384 + rr, 384 + rr], outline=(42, 152, 84), width=2)
    dwh.line([(384, 384), (452, 326)], fill=(120, 250, 140), width=4)

    # Right half (512..1024, 0..512): Genuine Poly Haven gravel_road blended for bulk Hessian river gravel cargo!
    grav = load_ph(os.path.join(PH_CACHE, "gravel_road_diffuse_1k.jpg"), (512, 512), "RGB", (152, 142, 126))
    g_arr = np.asarray(grav, dtype=np.float32)
    g_warm = np.clip(g_arr * np.array([1.10, 1.04, 0.92]), 0, 255).astype(np.uint8)
    wh.paste(Image.fromarray(g_warm, "RGB"), (512, 0))
    save_baseline_jpg(wh, "barge_wheelhouse_details.jpg", quality=86)


# ==============================================================================
# 4. WESERFAEHRE VECKERHAGEN-HEMELN (CABLE CAR FERRY) ATLAS
# ==============================================================================
def gen_weser_ferry_textures():
    W, H = 1024, 1024
    img = Image.new("RGB", (W, H), (72, 76, 82))
    df = ImageDraw.Draw(img)

    # TL (0..512, 0..512): Non-slip steel/asphalt car deck (Poly Haven asphalt_04 + white lane lines)
    asph = load_ph(os.path.join(PH_CACHE, "asphalt_04_diffuse_1k.jpg"), (512, 512), "RGB", (76, 78, 82))
    img.paste(asph, (0, 0))
    # Subtle steel deck expansion plates + crisp painted German ferry lane markings
    for ly in (38, 256, 474):
        df.line([(16, ly), (496, ly)], fill=(238, 240, 242), width=10 if ly != 256 else 7)
    for lx in range(0, 512, 64):
        df.line([(lx, 0), (lx, 512)], fill=(48, 52, 58), width=2)

    # TR (512..1024, 0..512): Hinged Bow/Stern Ramp Yellow/Black Hazard Stripes + Steel Tread
    steel = load_ph(os.path.join(PH_BYUA, "ph_bridge_steel_diff.jpg"), (512, 512))
    img.paste(steel, (512, 0))
    df.rectangle([512, 0, 1024, 150], fill=(238, 186, 18))
    for sx in range(440, 1080, 64):
        df.polygon([(sx, 0), (sx + 32, 0), (sx + 84, 150), (sx + 52, 150)], fill=(26, 28, 32))
    df.rectangle([512, 150, 1024, 164], fill=(42, 46, 52))
    for ry in range(180, 512, 28):
        df.line([(512, ry), (1024, ry)], fill=(54, 58, 64), width=5)

    # BL (0..512, 512..1024): Crisp White & Weser-Blue Hull & Cabin Banner
    df.rectangle([0, 512, 512, 1024], fill=(244, 246, 248))
    df.rectangle([0, 512, 512, 594], fill=(18, 72, 148))
    df.rectangle([0, 888, 512, 1024], fill=(18, 72, 148))
    df.rectangle([0, 872, 512, 888], fill=(238, 186, 18))
    draw_centered(df, (14, 522, 498, 586), "WESERFAEHRE", load_font(42, bold=True), (250, 250, 248))
    draw_centered(df, (14, 624, 498, 712), "VECKERHAGEN - HEMELN", load_font(34, bold=True), (18, 60, 128))
    draw_centered(df, (14, 728, 498, 804), "GIERSEILFAEHRE  *  MAX 28 t", load_font(24, bold=True), (48, 54, 62))
    draw_centered(df, (14, 916, 498, 996), "REINHARDSHAGEN  *  WESER", load_font(28, bold=True), (248, 248, 246))

    # BR (512..1024, 512..1024): Poly Haven Weathered Oak Fender Wood (top) + Red Anti-Fouling Hull (bot)
    wood = load_ph(os.path.join(PH_CACHE, "moss_wood_diffuse_1k.jpg"), (512, 256), "RGB", (110, 82, 54))
    img.paste(wood, (512, 512))
    rust = load_ph(os.path.join(PH_URAL, "rusty_metal_02_diff.jpg"), (512, 256))
    r_arr = np.asarray(rust, dtype=np.float32)
    red_bot = np.clip(r_arr * np.array([1.25, 0.36, 0.28]) + np.array([60, 12, 10]), 0, 255).astype(np.uint8)
    img.paste(Image.fromarray(red_bot, "RGB"), (512, 768))

    save_baseline_jpg(img, "weser_ferry_atlas.jpg", quality=86)
    asph_n = load_ph(os.path.join(PH_CACHE, "asphalt_04_nor_gl_1k.jpg"), (256, 256))
    steel_n = load_ph(os.path.join(PH_BYUA, "ph_bridge_steel_nor.jpg"), (256, 256))
    wood_n = load_ph(os.path.join(PH_CACHE, "moss_wood_nor_gl_1k.jpg"), (256, 256))
    fnor = Image.new("RGB", (512, 512), (128, 128, 255))
    fnor.paste(asph_n, (0, 0))
    fnor.paste(steel_n, (256, 0))
    fnor.paste(steel_n, (0, 256))
    fnor.paste(wood_n, (256, 256))
    save_baseline_jpg(fnor, "weser_ferry_nor.jpg", quality=85)


# ==============================================================================
# 5. MS HESSEN FULDA EXCURSION PASSENGER SHIP ATLAS
# ==============================================================================
def gen_ms_hessen_textures():
    W, H = 1024, 1024
    img = Image.new("RGB", (W, H), (244, 246, 248))
    dm = ImageDraw.Draw(img)
    NAVY = (16, 46, 98)
    GOLD = (224, 178, 42)
    RED_BOT = (148, 34, 28)

    # TL (0..512, 0..512): Passenger White/Navy/Gold Hull & "MS HESSEN" Banner
    dm.rectangle([0, 0, 512, 340], fill=(246, 248, 250))
    dm.rectangle([0, 340, 512, 412], fill=NAVY)
    dm.rectangle([0, 326, 512, 340], fill=GOLD)
    dm.rectangle([0, 412, 512, 512], fill=RED_BOT)
    draw_centered(dm, (16, 84, 496, 194), "MS HESSEN", load_font(62, bold=True), NAVY)
    draw_centered(dm, (16, 200, 496, 266), "FULDA-SCHIFFFAHRT  *  KASSEL", load_font(26, bold=True), (186, 36, 42))

    # TR (512..1024, 0..512): Warm Varnished Teakwood Sun-Deck Planking
    wood = load_ph(os.path.join(PH_CACHE, "moss_wood_diffuse_1k.jpg"), (512, 512), "RGB", (148, 104, 62))
    w_arr = np.asarray(wood, dtype=np.float32)
    teak = np.clip(w_arr * np.array([1.28, 1.02, 0.72]) + np.array([42, 24, 8]), 0, 255).astype(np.uint8)
    img.paste(Image.fromarray(teak, "RGB"), (512, 0))
    for py in range(0, 512, 24):
        dm.line([(512, py), (1024, py)], fill=(38, 28, 20), width=3)

    # BL (0..512, 512..1024): Striped Navy/White Sun-Deck Awning & Lifebuoy
    dm.rectangle([0, 512, 512, 768], fill=(246, 248, 250))
    for sx in range(0, 512, 48):
        dm.rectangle([sx, 512, sx + 24, 768], fill=NAVY)
    # White salon cream panel + orange lifebuoy band
    dm.rectangle([0, 768, 256, 1024], fill=(242, 244, 246))
    dm.rectangle([256, 768, 512, 1024], fill=(234, 74, 20))
    for lx in (288, 416):
        dm.rectangle([lx, 768, lx + 42, 1024], fill=(248, 248, 246))

    # BR (512..1024, 512..1024): Brushed Marine Metal / Dark Bench Wood
    met = load_ph(os.path.join(PH_PLCZ, "ph_metal_diff.jpg"), (512, 512))
    img.paste(met, (512, 512))
    save_baseline_jpg(img, "ms_hessen_atlas.jpg", quality=86)


# ==============================================================================
# 6. CHRISTOPH 7 (D-HZSI) GERMAN ZIVILSCHUTZ AIRBUS H135 RESCUE HELICOPTER
# ==============================================================================
def gen_christoph7_textures():
    W, H = 1024, 1024
    # Top half (0..512, v=0.5..1.0): PORT side (u=0 nose -> u=1 tail)
    # Bottom half (512..1024, v=0.0..0.5): STARBOARD side (u=0 tail -> u=1 nose)
    ORANGE = (242, 72, 20)
    NAVY = (18, 36, 76)
    img = Image.new("RGB", (W, H), ORANGE)
    hmap = np.full((H, W), 0.5, dtype=np.float32)
    d = ImageDraw.Draw(img)

    def draw_heli_side(y0, flip_x):
        def fx_to_px(fx):
            # fx in [+3.6 (nose) .. -6.8 (tail tip)], span 10.4 m
            u = (3.6 - fx) / 10.4
            if flip_x:
                u = 1.0 - u
            return int(round(u * (W - 1)))

        def deg_to_py(deg):
            return y0 + int(round((90.0 - deg) / 180.0 * 511))

        # Bright Zivilschutz fluorescent orange base + dark navy lower belly band
        d.rectangle([0, y0, W, y0 + 511], fill=ORANGE)
        d.rectangle([0, deg_to_py(-34.0), W, y0 + 511], fill=NAVY)
        d.rectangle([0, deg_to_py(-28.0), W, deg_to_py(-34.0)], fill=(246, 246, 248))

        # Aircraft panel seams & rivet lines
        for fx_r in [2.6, 1.4, 0.2, -1.0, -2.2, -3.4, -4.8, -6.0]:
            px = fx_to_px(fx_r)
            d.line([(px, y0), (px, y0 + 511)], fill=(196, 52, 12), width=2)
            hmap[y0:y0 + 512, max(0, px - 1):min(W, px + 1)] = 0.25

        # Sliding medical cabin door outline (fx = +0.5 .. -1.3)
        dx0, dx1 = sorted([fx_to_px(0.55), fx_to_px(-1.35)])
        dy0, dy1 = deg_to_py(38.0), deg_to_py(-30.0)
        d.rounded_rectangle([dx0, dy0, dx1, dy1], radius=10, outline=(138, 34, 8), width=4)
        # Smoked cabin door window
        d.rounded_rectangle([dx0 + 18, deg_to_py(30.0), dx1 - 18, deg_to_py(4.0)],
                            radius=10, fill=(20, 30, 42), outline=(36, 40, 46), width=4)
        # White/red rescue badge + crisp "ZIVILSCHUTZ" & "CHRISTOPH 7" lettering!
        draw_centered(d, (dx0 + 8, deg_to_py(-2.0), dx1 - 8, deg_to_py(-16.0)), "CHRISTOPH 7", load_font(22, bold=True), (252, 252, 250))
        draw_centered(d, (dx0 + 8, deg_to_py(-16.0), dx1 - 8, deg_to_py(-28.0)), "ZIVILSCHUTZ", load_font(17, bold=True), (248, 224, 120))

        # Nose "LUFTRETTUNG" & Red Medical Cross on forward nose cheek
        nx0, nx1 = sorted([fx_to_px(2.8), fx_to_px(1.6)])
        ny0, ny1 = deg_to_py(-4.0), deg_to_py(-24.0)
        ncx, ncy = (nx0 + nx1) // 2, (ny0 + ny1) // 2
        d.ellipse([ncx - 24, ncy - 24, ncx + 24, ncy + 24], fill=(248, 248, 248), outline=NAVY, width=3)
        d.rectangle([ncx - 6, ncy - 16, ncx + 6, ncy + 16], fill=(214, 24, 30))
        d.rectangle([ncx - 16, ncy - 6, ncx + 16, ncy + 6], fill=(214, 24, 30))

        # Black carbon turbine exhaust soot shield on upper aft cowling (fx=-1.2..-2.5)
        ex0, ex1 = sorted([fx_to_px(-1.2), fx_to_px(-2.5)])
        d.rectangle([ex0, deg_to_py(76.0), ex1, deg_to_py(44.0)], fill=(34, 36, 42))

        # Tail boom "D-HZSI" bold black/white registration + German flag + yellow DANGER arrow!
        tx0, tx1 = sorted([fx_to_px(-3.1), fx_to_px(-5.4)])
        draw_centered(d, (tx0, deg_to_py(26.0), tx1, deg_to_py(-18.0)), "D-HZSI", load_font(44, bold=True), (248, 248, 248))
        fx_fl = tx0 - 44 if not flip_x else tx1 + 8
        draw_german_flag(d, max(4, min(W - 42, fx_fl)), deg_to_py(12.0), 34, 22)
        # Yellow/black tail-rotor danger chevron near Fenestron
        gx0, gx1 = sorted([fx_to_px(-5.6), fx_to_px(-6.2)])
        d.rectangle([gx0, deg_to_py(16.0), gx1, deg_to_py(-14.0)], fill=(240, 190, 20), outline=(22, 24, 28), width=3)

    draw_heli_side(0, False)
    draw_heli_side(512, True)
    img = blend_metal_grain(img, os.path.join(PH_PLCZ, "ph_metal_diff.jpg"), strength=0.016)
    save_baseline_jpg(img, "christoph7_h135_diff.jpg", quality=87)
    nor = height_to_normal(hmap, strength=2.4).resize((512, 512), Image.Resampling.LANCZOS)
    save_baseline_jpg(nor, "christoph7_h135_nor.jpg", quality=85)


if __name__ == "__main__":
    print("=== Generating World Hero Craft PBR Textures (Baseline JPEG, 0 SOF2, 0 Cyrillic) ===")
    gen_a320_textures()
    gen_bizjet_textures()
    gen_barge_textures()
    gen_weser_ferry_textures()
    gen_ms_hessen_textures()
    gen_christoph7_textures()
    print("=== All World Hero Craft textures generated successfully ===")
