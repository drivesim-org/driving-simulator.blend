# -*- coding: utf-8 -*-
"""
High-resolution PIL texture generator for the German Doctor Rapid-Response
Estate Car (em_doctor_nef / Notarzteinsatzfahrzeug - NEF) based on the
BMW 5 Series E39 Touring (2000 Facelift).

Generates crisp, aspect-matched PNG textures for:
- Hood mirrored NOTARZT lettering (authentic German rearview-mirror style)
- Front and rear side door fluorescent signal-red waist stripes (NOTARZT / 112)
- Rear bumper DIN 30710 diagonal red/white warning chevrons
- Tailgate NOTARZT and 112 + cross panels flanking the BMW roundel
- Roof lightbar illuminated white NOTARZT center sign
- German Munich NEF license plate (M NE 1120) and plate-holder text
- Trunk medical gear graphics: Notfallkoffer plate, live ECG Defibrillator LCD,
  DIN 13164 First-Aid Kit lid, EN 1089-3 Medical Oxygen label & pressure gauge
"""

import math
import os
from PIL import Image, ImageDraw, ImageFont, ImageOps

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
TEX_DIR = os.path.join(PROJECT_DIR, "textures")

# Authentic German NEF color palette (sRGB 0..255)
ALPINE_WHITE = (241, 242, 238, 255)       # #F1F2EE
REFLECTIVE_WHITE = (248, 249, 246, 255)   # #F8F9F6
SIGNAL_RED = (232, 50, 30, 255)           # #E8321E (RAL 3024 Tagesleuchtrot)
SIGNAL_RED_DARK = (182, 28, 16, 255)
CHARCOAL = (24, 28, 34, 255)
NAVY_EU = (16, 56, 152, 255)
MEDICAL_GREEN = (18, 148, 72, 255)
AMBER_GOLD = (245, 198, 24, 255)


def _load_font(size, narrow=False, regular=False):
    """Load crisp German DIN-like bold sans-serif font with safe fallbacks."""
    if narrow:
        candidates = [
            "/usr/share/fonts/truetype/liberation/LiberationSansNarrow-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ]
    elif regular:
        candidates = [
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        ]
    else:
        candidates = [
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ]
    for path in candidates:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def _draw_centered_text(draw, box, text, font, fill, stroke_width=0, stroke_fill=None):
    """Draw text centered optically inside (x0, y0, x1, y1)."""
    bbox = draw.textbbox((0, 0), text, font=font, stroke_width=stroke_width)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    cx = 0.5 * (box[0] + box[2])
    cy = 0.5 * (box[1] + box[3])
    tx = cx - tw * 0.5 - bbox[0]
    ty = cy - th * 0.5 - bbox[1]
    draw.text(
        (tx, ty), text, font=font, fill=fill,
        stroke_width=stroke_width, stroke_fill=stroke_fill,
    )


def _draw_medical_cross(draw, cx, cy, arm_len, arm_thick, fill):
    """Draw a crisp symmetric German medical rescue cross."""
    hl = arm_len * 0.5
    ht = arm_thick * 0.5
    draw.rectangle((cx - hl, cy - ht, cx + hl, cy + ht), fill=fill)
    draw.rectangle((cx - ht, cy - hl, cx + ht, cy + hl), fill=fill)


def _draw_star_of_life(draw, cx, cy, radius, fill):
    """Draw a clean 6-bar Star of Life rescue emblem."""
    bar_w = radius * 0.34
    for deg in (0, 60, 120):
        rad = math.radians(deg)
        dx = math.cos(rad)
        dy = math.sin(rad)
        nx = -dy * bar_w * 0.5
        ny = dx * bar_w * 0.5
        p0 = (cx - dx * radius + nx, cy - dy * radius + ny)
        p1 = (cx + dx * radius + nx, cy + dy * radius + ny)
        p2 = (cx + dx * radius - nx, cy + dy * radius - ny)
        p3 = (cx - dx * radius - nx, cy - dy * radius - ny)
        draw.polygon([p0, p1, p2, p3], fill=fill)
    # Inner white rod of Asclepius accent
    r_dot = radius * 0.12
    draw.rectangle(
        (cx - r_dot * 0.55, cy - radius * 0.62, cx + r_dot * 0.55, cy + radius * 0.62),
        fill=SIGNAL_RED,
    )


def gen_hood_notarzt():
    """
    Generate crisp mirrored 'NOTARZT' hood decal (authentic German rearview-mirror
    lettering: drivers ahead read 'NOTARZT' cleanly in their mirror), framed by
    fluorescent signal-red accent bars. Transparent RGBA background.
    """
    w, h = 2048, 640
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Top and bottom crisp fluorescent signal-red accent bars
    draw.rectangle((48, 36, w - 48, 72), fill=SIGNAL_RED)
    draw.rectangle((48, h - 72, w - 48, h - 36), fill=SIGNAL_RED)

    # Bold DIN-style NOTARZT (rendered normally, then horizontally mirrored for rearview mirror!)
    font_main = _load_font(385, narrow=True)
    _draw_centered_text(draw, (60, 88, w - 60, h - 88), "NOTARZT", font_main, SIGNAL_RED)

    # Mirror horizontally so oncoming / ahead drivers see 'NOTARZT' in their mirror
    img_mirrored = ImageOps.mirror(img)
    img_mirrored.save(os.path.join(TEX_DIR, "nef_hood_notarzt.png"))


def gen_side_front_door():
    """
    Generate front door fluorescent signal-red waist stripe with bold white
    'NOTARZT' lettering and upper contour accent stripe.
    Aspect ratio ~5.2:1 matches the BMW E39 front door panel (0.97 m x 0.185 m).
    """
    w, h = 2048, 392
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Upper thin fluorescent signal-red accent pinstripe (top 14% of band)
    draw.rectangle((0, 0, w, 34), fill=SIGNAL_RED)
    # Crisp reflective white contour gap (34..68 -> transparent shows Alpine White, or explicit white)
    draw.rectangle((0, 34, w, 66), fill=REFLECTIVE_WHITE)
    # Main bold fluorescent signal-red waist stripe (66..h)
    draw.rectangle((0, 66, w, h), fill=SIGNAL_RED)

    # Crisp bold white 'NOTARZT' lettering centered inside the main red band
    font_main = _load_font(268, narrow=True)
    _draw_centered_text(draw, (80, 76, w - 80, h - 14), "NOTARZT", font_main, REFLECTIVE_WHITE)

    img.save(os.path.join(TEX_DIR, "nef_side_front_door.png"))


def gen_side_rear_door():
    """
    Generate rear door fluorescent signal-red waist stripe seamlessly continuing
    the front door stripe, featuring a white emergency cross, bold white '112',
    and 'RETTUNGSDIENST' callout.
    Aspect ratio ~4.9:1 matches the BMW E39 rear door panel (0.91 m x 0.185 m).
    """
    w, h = 2048, 416
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Exact same vertical stripe geometry as front door for seamless line flow
    draw.rectangle((0, 0, w, 36), fill=SIGNAL_RED)
    draw.rectangle((0, 36, w, 70), fill=REFLECTIVE_WHITE)
    draw.rectangle((0, 70, w, h), fill=SIGNAL_RED)

    # Crisp white German rescue cross inset cleanly from door edge so rear wheel arch never clips it
    _draw_medical_cross(draw, cx=330, cy=242, arm_len=196, arm_thick=64, fill=REFLECTIVE_WHITE)

    # Giant high-visibility white '112' emergency number
    font_112 = _load_font(272, narrow=False)
    _draw_centered_text(draw, (485, 78, 1235, h - 14), "112", font_112, REFLECTIVE_WHITE)

    # Vertical white divider + two-line German service callout
    draw.rectangle((1260, 118, 1276, h - 46), fill=REFLECTIVE_WHITE)
    font_sub1 = _load_font(76, narrow=True)
    font_sub2 = _load_font(66, narrow=True)
    _draw_centered_text(draw, (1295, 115, w - 50, 232), "RETTUNGSDIENST", font_sub1, REFLECTIVE_WHITE)
    _draw_centered_text(draw, (1295, 240, w - 50, 358), "NOTARZT · NEF", font_sub2, REFLECTIVE_WHITE)

    img.save(os.path.join(TEX_DIR, "nef_side_rear_door.png"))


def gen_side_quarter_stripe():
    """
    Generate rear quarter panel fluorescent signal-red waist stripe with
    crisp white 'NEF' / Star-of-Life badge behind the rear wheel arch.
    """
    w, h = 1024, 384
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    draw.rectangle((0, 0, w, 34), fill=SIGNAL_RED)
    draw.rectangle((0, 34, w, 66), fill=REFLECTIVE_WHITE)
    draw.rectangle((0, 66, w, h), fill=SIGNAL_RED)

    # Diagonal reflective white rear accent bars + crisp NEF text
    _draw_star_of_life(draw, cx=205, cy=225, radius=105, fill=REFLECTIVE_WHITE)
    font_nef = _load_font(196, narrow=True)
    _draw_centered_text(draw, (350, 82, 820, h - 18), "NEF", font_nef, REFLECTIVE_WHITE)

    # Dynamic high-visibility angled white chevron slash at rear edge
    draw.polygon([(855, 66), (925, 66), (865, h), (795, h)], fill=REFLECTIVE_WHITE)
    draw.polygon([(955, 66), (1024, 66), (965, h), (895, h)], fill=REFLECTIVE_WHITE)

    img.save(os.path.join(TEX_DIR, "nef_side_quarter.png"))


def gen_side_plain_stripe():
    """Plain continuous signal-red + white pinstripe band for front fenders & bumper sides."""
    w, h = 512, 384
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.rectangle((0, 0, w, 34), fill=SIGNAL_RED)
    draw.rectangle((0, 34, w, 66), fill=REFLECTIVE_WHITE)
    draw.rectangle((0, 66, w, h), fill=SIGNAL_RED)
    img.save(os.path.join(TEX_DIR, "nef_side_plain_stripe.png"))


def gen_rear_chevrons():
    """
    Generate authentic German DIN 30710 / rescue high-visibility diagonal
    red/white rear bumper warning chevrons pointing upward toward center (/\\).
    Aspect ratio 8:1 matches the full rear bumper band (1.56 m x 0.195 m).
    """
    w, h = 2048, 256
    img = Image.new("RGBA", (w, h), REFLECTIVE_WHITE)
    draw = ImageDraw.Draw(img)

    # Thin outer signal-red framing rules top and bottom
    cx = w // 2
    period = 176  # stripe pitch in pixels (true ~45 deg since h=256)
    red_w = 96

    # Left half: stripes slant up-right toward center (/)
    for x0 in range(-h - period, cx + period, period):
        pts = [
            (x0, h),
            (x0 + red_w, h),
            (x0 + red_w + h, 0),
            (x0 + h, 0),
        ]
        # Clip cleanly to left half [0, cx]
        img_tmp = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d_tmp = ImageDraw.Draw(img_tmp)
        d_tmp.polygon(pts, fill=SIGNAL_RED)
        # Mask right half out
        d_tmp.rectangle((cx, 0, w, h), fill=(0, 0, 0, 0))
        img.alpha_composite(img_tmp)

    # Mirror left half to right half for exact symmetric inverted-V (/\) chevrons
    left_half = img.crop((0, 0, cx, h))
    right_half = ImageOps.mirror(left_half)
    img.paste(right_half, (cx, 0))

    # Crisp thin dark-red top/bottom edging for clean bumper finish
    draw = ImageDraw.Draw(img)
    draw.rectangle((0, 0, w, 10), fill=SIGNAL_RED)
    draw.rectangle((0, h - 10, w, h), fill=SIGNAL_RED)

    img.save(os.path.join(TEX_DIR, "nef_rear_chevrons.png"))


def gen_tailgate_panels():
    """
    Generate left and right tailgate fluorescent signal-red identification panels
    flanking the centered BMW roundel:
    - Left panel:  bold white 'NOTARZT'
    - Right panel: bold white '112' + crisp white medical cross
    Aspect ratio ~4.2:1 matches each 0.50 m x 0.12 m tailgate strip.
    """
    w, h = 1024, 244

    # Left tailgate panel: NOTARZT
    img_l = Image.new("RGBA", (w, h), SIGNAL_RED)
    dl = ImageDraw.Draw(img_l)
    dl.rectangle((0, 0, w, 14), fill=REFLECTIVE_WHITE)
    dl.rectangle((0, h - 14, w, h), fill=REFLECTIVE_WHITE)
    font_notarzt = _load_font(176, narrow=True)
    _draw_centered_text(dl, (28, 16, w - 28, h - 16), "NOTARZT", font_notarzt, REFLECTIVE_WHITE)
    img_l.save(os.path.join(TEX_DIR, "nef_tailgate_notarzt.png"))

    # Right tailgate panel: 112 + medical cross
    img_r = Image.new("RGBA", (w, h), SIGNAL_RED)
    dr = ImageDraw.Draw(img_r)
    dr.rectangle((0, 0, w, 14), fill=REFLECTIVE_WHITE)
    dr.rectangle((0, h - 14, w, h), fill=REFLECTIVE_WHITE)
    font_112 = _load_font(184, narrow=False)
    _draw_centered_text(dr, (40, 14, 650, h - 14), "112", font_112, REFLECTIVE_WHITE)
    _draw_medical_cross(dr, cx=825, cy=h // 2, arm_len=148, arm_thick=48, fill=REFLECTIVE_WHITE)
    img_r.save(os.path.join(TEX_DIR, "nef_tailgate_112.png"))


def gen_lightbar_notarzt():
    """
    Generate illuminated translucent white acrylic center lightbar face with
    bold high-contrast 'NOTARZT' lettering and subtle signal-red framing bars.
    Aspect ratio ~4.5:1 matches the 0.48 m x 0.105 m center sign module.
    """
    w, h = 1024, 224
    img = Image.new("RGBA", (w, h), (252, 252, 248, 255))
    draw = ImageDraw.Draw(img)

    # Crisp fluorescent red framing stripes top and bottom
    draw.rectangle((0, 0, w, 18), fill=SIGNAL_RED)
    draw.rectangle((0, h - 18, w, h), fill=SIGNAL_RED)

    # Bold ultra-crisp high-contrast black 'NOTARZT' (classic German Hella RTK 6 style)
    font_lb = _load_font(156, narrow=True)
    _draw_centered_text(
        draw, (28, 22, w - 28, h - 22), "NOTARZT", font_lb,
        fill=(6, 8, 10, 255), stroke_width=4, stroke_fill=(6, 8, 10, 255),
    )

    img.save(os.path.join(TEX_DIR, "nef_lightbar_notarzt.png"))


def gen_nef_license_plate():
    """
    Generate authentic German Munich emergency fleet Euro license plate
    ('M NE 1120') and matching 'NOTARZT · RETTUNGSDIENST · 112' plate holder strip.
    """
    w, h = 1040, 224
    img = Image.new("RGBA", (w, h), (244, 245, 242, 255))
    draw = ImageDraw.Draw(img)

    # Outer embossed black rim
    draw.rounded_rectangle((4, 4, w - 5, h - 5), radius=14, outline=(22, 24, 28, 255), width=9)

    # Left blue Euro-band ('D' + 12 yellow EU stars)
    band_w = 104
    draw.rectangle((10, 10, 10 + band_w, h - 10), fill=NAVY_EU)
    cx_s, cy_s, r_s = 10 + band_w * 0.5, 64, 28
    for k in range(12):
        a = math.radians(k * 30.0)
        sx = cx_s + r_s * math.cos(a)
        sy = cy_s + r_s * math.sin(a)
        draw.ellipse((sx - 3.5, sy - 3.5, sx + 3.5, sy + 3.5), fill=AMBER_GOLD)
    font_d = _load_font(62, narrow=False)
    _draw_centered_text(draw, (12, 128, 10 + band_w, h - 16), "D", font_d, (245, 246, 244, 255))

    # City prefix 'M' (Munich)
    font_plate = _load_font(162, narrow=True)
    _draw_centered_text(draw, (130, 18, 290, h - 14), "M", font_plate, (18, 20, 24, 255))

    # HU inspection seal (top) and Bavarian coat-of-arms registration seal (bottom)
    draw.ellipse((306, 46, 356, 96), fill=(235, 165, 20, 255), outline=(45, 45, 45, 255), width=3)
    draw.ellipse((304, 118, 358, 172), fill=(235, 240, 246, 255), outline=(40, 85, 170, 255), width=4)
    draw.rectangle((318, 132, 344, 158), fill=(35, 115, 210, 255))

    # Registration letters & emergency number 'NE 1120'
    _draw_centered_text(draw, (372, 18, w - 24, h - 14), "NE 1120", font_plate, (18, 20, 24, 255))

    img.save(os.path.join(TEX_DIR, "nef_license_plate_de.png"))

    # Plate holder bottom strip (replaces DriveSim.org!)
    pw, ph = 1024, 88
    ih = Image.new("RGBA", (pw, ph), (18, 20, 24, 255))
    dh = ImageDraw.Draw(ih)
    font_ph = _load_font(44, narrow=False)
    _draw_centered_text(dh, (20, 8, pw - 20, ph - 8), "NOTARZT  ·  RETTUNGSDIENST  ·  112", font_ph, (244, 245, 242, 255))
    # Tiny red signal accents left/right
    dh.rectangle((26, 24, 72, ph - 24), fill=SIGNAL_RED)
    dh.rectangle((pw - 72, 24, pw - 26, ph - 24), fill=SIGNAL_RED)
    ih.save(os.path.join(TEX_DIR, "nef_plate_holder.png"))


def gen_medical_equipment_textures():
    """
    Generate detailed PIL textures for the trunk emergency medical equipment:
    1. Notfallkoffer front identification nameplate
    2. Defibrillator live ECG waveform OLED monitor screen
    3. DIN 13164 First-Aid Kit lid graphics
    4. EN 1089-3 White Medical Oxygen cylinder wrap label + pressure manometer dial
    """
    # --- 1. Notfallkoffer Label Plate (1024x512) ---
    img_nk = Image.new("RGBA", (1024, 512), REFLECTIVE_WHITE)
    dnk = ImageDraw.Draw(img_nk)
    dnk.rectangle((0, 0, 1024, 512), outline=SIGNAL_RED, width=18)
    dnk.rectangle((0, 0, 1024, 118), fill=SIGNAL_RED)
    _draw_centered_text(dnk, (20, 10, 1004, 108), "NOTARZT · DIN 13232", _load_font(68, narrow=True), REFLECTIVE_WHITE)
    _draw_medical_cross(dnk, cx=175, cy=310, arm_len=210, arm_thick=68, fill=SIGNAL_RED)
    _draw_centered_text(dnk, (310, 155, 985, 315), "NOTFALLKOFFER", _load_font(96, narrow=True), CHARCOAL)
    _draw_centered_text(dnk, (310, 325, 985, 430), "ATEMWEGE · KREISLAUF · 112", _load_font(48, narrow=True), SIGNAL_RED_DARK)
    img_nk.save(os.path.join(TEX_DIR, "nef_notfallkoffer_label.png"))

    # --- 2. Defibrillator Live ECG Monitor Screen (1024x768) ---
    w, h = 1024, 768
    img_df = Image.new("RGBA", (w, h), (7, 14, 22, 255))
    ddf = ImageDraw.Draw(img_df)

    # Top medical header bar
    ddf.rectangle((0, 0, w, 74), fill=(18, 36, 58, 255))
    ddf.text((24, 18), "NEF MONITOR · DEFIBRILLATOR", font=_load_font(34, narrow=False), fill=(220, 236, 250, 255))
    ddf.rounded_rectangle((740, 12, 998, 62), radius=8, fill=(215, 48, 28, 255))
    _draw_centered_text(ddf, (740, 12, 998, 62), "200 J READY", _load_font(34, narrow=False), (255, 255, 255, 255))

    # Subtle diagnostic grid lines
    for gx in range(32, 720, 48):
        ddf.line([(gx, 96), (gx, 660)], fill=(18, 34, 48, 255), width=1)
    for gy in range(96, 661, 48):
        ddf.line([(24, gy), (720, gy)], fill=(18, 34, 48, 255), width=1)

    # Trace 1 (Green): Realistic Lead-II P-QRS-T Sinus Rhythm ECG waveform
    ddf.text((34, 102), "II   1mV   25mm/s", font=_load_font(26, narrow=False), fill=(52, 245, 118, 255))
    ecg_pts = []
    base_y = 235
    for x in range(30, 712, 2):
        t = ((x - 30) % 172) / 172.0  # ~76 BPM periodic complex
        dy = 0.0
        # P wave
        if 0.12 <= t <= 0.22:
            u = (t - 0.12) / 0.10
            dy = -18.0 * math.sin(u * math.pi)
        # Q dip
        elif 0.28 <= t < 0.31:
            u = (t - 0.28) / 0.03
            dy = 22.0 * math.sin(u * math.pi)
        # R sharp peak
        elif 0.31 <= t < 0.36:
            u = (t - 0.31) / 0.05
            dy = -112.0 * math.sin(u * math.pi)
        # S dip
        elif 0.36 <= t < 0.40:
            u = (t - 0.36) / 0.04
            dy = 34.0 * math.sin(u * math.pi)
        # T wave
        elif 0.52 <= t <= 0.70:
            u = (t - 0.52) / 0.18
            dy = -28.0 * math.sin(u * math.pi)
        ecg_pts.append((x, base_y + dy))
    ddf.line(ecg_pts, fill=(45, 255, 112, 255), width=6)

    # Trace 2 (Cyan): SpO2 Plethysmograph waveform
    ddf.text((34, 322), "Pleth  SpO2", font=_load_font(26, narrow=False), fill=(48, 215, 255, 255))
    pleth_pts = []
    for x in range(30, 712, 3):
        t = ((x - 30) % 172) / 172.0
        # Systolic peak + dicrotic notch
        s1 = math.exp(-((t - 0.28) / 0.11) ** 2)
        s2 = 0.42 * math.exp(-((t - 0.52) / 0.14) ** 2)
        pleth_pts.append((x, 435 - 78.0 * (s1 + s2)))
    ddf.line(pleth_pts, fill=(48, 215, 255, 255), width=5)

    # Trace 3 (Yellow): Capnography CO2 waveform
    ddf.text((34, 492), "CO2   mmHg", font=_load_font(26, narrow=False), fill=(252, 215, 42, 255))
    co2_pts = []
    for x in range(30, 712, 3):
        t = ((x - 30) % 240) / 240.0
        if t < 0.15 or t > 0.72:
            val = 0.0
        elif t < 0.22:
            val = (t - 0.15) / 0.07
        elif t < 0.65:
            val = 0.88 + 0.12 * (t - 0.22) / 0.43
        else:
            val = 1.0 - (t - 0.65) / 0.07
        co2_pts.append((x, 622 - 64.0 * val))
    ddf.line(co2_pts, fill=(252, 215, 42, 255), width=5)

    # Right numeric vitals panels
    ddf.line([(734, 86), (734, 668)], fill=(42, 68, 92, 255), width=3)
    # HR box
    ddf.text((754, 98), "HR  bpm", font=_load_font(28, narrow=False), fill=(52, 245, 118, 255))
    ddf.text((758, 132), "76", font=_load_font(124, narrow=False), fill=(52, 245, 118, 255))
    # SpO2 box
    ddf.text((754, 294), "SpO2  %", font=_load_font(28, narrow=False), fill=(48, 215, 255, 255))
    ddf.text((758, 326), "99", font=_load_font(118, narrow=False), fill=(48, 215, 255, 255))
    # NIBP box
    ddf.text((754, 488), "NIBP  mmHg", font=_load_font(26, narrow=False), fill=(252, 215, 42, 255))
    ddf.text((754, 526), "124/78", font=_load_font(64, narrow=True), fill=(252, 215, 42, 255))
    ddf.text((758, 606), "etCO2  38", font=_load_font(34, narrow=False), fill=(240, 244, 248, 255))

    # Bottom soft-key bar
    ddf.rectangle((0, 684, w, h), fill=(16, 28, 42, 255))
    keys = ["SYNC", "ANALYZE", "ENERGY", "CHARGE", "ALARM", "PRINT"]
    kw = w // len(keys)
    for i, label in enumerate(keys):
        x0 = i * kw + 8
        x1 = (i + 1) * kw - 8
        col_btn = (190, 42, 24, 255) if label == "CHARGE" else (34, 54, 78, 255)
        ddf.rounded_rectangle((x0, 696, x1, h - 12), radius=8, fill=col_btn)
        _draw_centered_text(ddf, (x0, 696, x1, h - 12), label, _load_font(28, narrow=True), (242, 246, 250, 255))

    img_df.save(os.path.join(TEX_DIR, "nef_defib_screen.png"))

    # --- 3. DIN 13164 First-Aid Kit Lid (1024x640) ---
    img_fa = Image.new("RGBA", (1024, 640), SIGNAL_RED)
    dfa = ImageDraw.Draw(img_fa)
    dfa.rounded_rectangle((26, 26, 998, 614), radius=28, outline=REFLECTIVE_WHITE, width=14)
    # Green DIN first-aid badge on left with crisp white cross
    dfa.rounded_rectangle((70, 115, 410, 455), radius=24, fill=MEDICAL_GREEN, outline=REFLECTIVE_WHITE, width=10)
    _draw_medical_cross(dfa, cx=240, cy=285, arm_len=220, arm_thick=72, fill=REFLECTIVE_WHITE)
    _draw_centered_text(dfa, (430, 118, 965, 258), "ERSTE HILFE", _load_font(96, narrow=True), REFLECTIVE_WHITE)
    _draw_centered_text(dfa, (430, 272, 965, 368), "VERBANDKASTEN", _load_font(62, narrow=True), REFLECTIVE_WHITE)
    dfa.rounded_rectangle((470, 392, 925, 470), radius=12, fill=REFLECTIVE_WHITE)
    _draw_centered_text(dfa, (470, 392, 925, 470), "DIN 13164 · NOTRUF 112", _load_font(44, narrow=True), SIGNAL_RED)
    _draw_centered_text(dfa, (70, 500, 954, 580), "STERIL · NOTARZTEINSATZFAHRZEUG", _load_font(42, narrow=True), REFLECTIVE_WHITE)
    img_fa.save(os.path.join(TEX_DIR, "nef_firstaid_lid.png"))

    # --- 4. White Medical Oxygen Cylinder Wrap Label (1024x512) ---
    img_o2 = Image.new("RGBA", (1024, 512), (246, 248, 246, 255))
    do2 = ImageDraw.Draw(img_o2)
    # Clean medical green & blue identification bands (European medical O2 bottle)
    do2.rectangle((0, 0, 1024, 68), fill=MEDICAL_GREEN)
    do2.rectangle((0, 444, 1024, 512), fill=MEDICAL_GREEN)
    _draw_centered_text(do2, (20, 4, 1004, 64), "MEDIZINISCHER SAUERSTOFF  ·  EN 1089-3", _load_font(42, narrow=True), REFLECTIVE_WHITE)
    _draw_centered_text(do2, (20, 448, 1004, 508), "MEDICAL OXYGEN  ·  UN 1072  ·  200 BAR", _load_font(40, narrow=True), REFLECTIVE_WHITE)
    # Bold O2 symbol + hazard diamonds centered neatly between cylinder cradle straps
    _draw_centered_text(do2, (110, 112, 470, 396), "O2", _load_font(215, narrow=False), (16, 88, 178, 255))
    # Yellow 5.1 oxidizer hazard diamond
    cx_h, cy_h, rh = 625, 256, 88
    do2.polygon([(cx_h, cy_h - rh), (cx_h + rh, cy_h), (cx_h, cy_h + rh), (cx_h - rh, cy_h)],
                fill=AMBER_GOLD, outline=CHARCOAL, width=8)
    _draw_centered_text(do2, (cx_h - 56, cy_h - 42, cx_h + 56, cy_h + 42), "5.1", _load_font(56, narrow=False), CHARCOAL)
    # Green 2.2 compressed gas diamond
    cx_h2 = 825
    do2.polygon([(cx_h2, cy_h - rh), (cx_h2 + rh, cy_h), (cx_h2, cy_h + rh), (cx_h2 - rh, cy_h)],
                fill=MEDICAL_GREEN, outline=CHARCOAL, width=8)
    _draw_centered_text(do2, (cx_h2 - 56, cy_h - 42, cx_h2 + 56, cy_h + 42), "2.2", _load_font(56, narrow=False), REFLECTIVE_WHITE)
    img_o2.save(os.path.join(TEX_DIR, "nef_o2_label.png"))

    # --- 5. Oxygen Pressure Manometer Dial (512x512) ---
    img_g = Image.new("RGBA", (512, 512), (248, 249, 246, 255))
    dg = ImageDraw.Draw(img_g)
    cx, cy = 256, 256
    dg.ellipse((14, 14, 498, 498), fill=(250, 251, 248, 255), outline=CHARCOAL, width=16)
    # Red reserve arc (bottom-left) & green operational arc
    dg.arc((54, 54, 458, 458), start=135, end=205, fill=SIGNAL_RED, width=24)
    dg.arc((54, 54, 458, 458), start=205, end=380, fill=MEDICAL_GREEN, width=24)
    # Tick marks
    for k in range(11):
        ang = math.radians(135 + k * 27.0)
        x0, y0 = cx + 165 * math.cos(ang), cy + 165 * math.sin(ang)
        x1, y1 = cx + 206 * math.cos(ang), cy + 206 * math.sin(ang)
        dg.line([(x0, y0), (x1, y1)], fill=CHARCOAL, width=7)
    _draw_centered_text(dg, (150, 320, 362, 385), "O2 bar", _load_font(44, narrow=False), CHARCOAL)
    # Needle pointing to ~185 bar (upper-right)
    ang_n = math.radians(335)
    dg.line([(cx - 32 * math.cos(ang_n), cy - 32 * math.sin(ang_n)),
             (cx + 178 * math.cos(ang_n), cy + 178 * math.sin(ang_n))], fill=SIGNAL_RED, width=12)
    dg.ellipse((cx - 22, cy - 22, cx + 22, cy + 22), fill=CHARCOAL)
    img_g.save(os.path.join(TEX_DIR, "nef_o2_gauge.png"))


def generate_all():
    """Generate all NEF livery, lightbar, license plate, and medical equipment textures."""
    os.makedirs(TEX_DIR, exist_ok=True)
    gen_hood_notarzt()
    gen_side_front_door()
    gen_side_rear_door()
    gen_side_quarter_stripe()
    gen_side_plain_stripe()
    gen_rear_chevrons()
    gen_tailgate_panels()
    gen_lightbar_notarzt()
    gen_nef_license_plate()
    gen_medical_equipment_textures()
    files = sorted(os.listdir(TEX_DIR))
    print(f"[NEF TEXTURES] Generated {len(files)} high-res PNG textures in {TEX_DIR}:")
    for f in files:
        print(f"  - {f}")


if __name__ == "__main__":
    generate_all()
