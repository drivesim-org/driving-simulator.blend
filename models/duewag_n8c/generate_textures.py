# -*- coding: utf-8 -*-
"""
Генератор процедурных текстур (PIL + NumPy) для 3-секционного сочленённого трамвая
DUEWAG N8C (1986) в нейтральной собственной ливрее DriveSim Transit.

Строго БЕЗ сторонних операторов (KVG, NVV, MPK, ZKM) и рекламных ливрей!
"""

import math
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

from specs import TEX_DIR


def _font(size, bold=False, style="default"):
    if style == "black":
        candidates = [
            "/usr/share/fonts/truetype/noto/NotoSansDisplay-Black.ttf",
            "/usr/share/fonts/truetype/noto/NotoSans-Black.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ]
    elif style == "mono":
        candidates = [
            "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationMono-Bold.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ]
    else:
        candidates = [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        ]
    for p in candidates:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def _render_flipdot_matrix(W, H, line_num, dest_top, dest_bot=None, out_name="matrix_front.png"):
    """Классическое жёлто-зелёное flip-dot / LED маршрутное табло DUEWAG N8C."""
    img = Image.new("RGB", (W, H), (14, 16, 14))
    dr = ImageDraw.Draw(img)

    step = 10
    for yy in range(6, H - 6, step):
        for xx in range(6, W - 6, step):
            dr.ellipse([xx - 2, yy - 2, xx + 2, yy + 2], fill=(24, 28, 22))

    mask = Image.new("L", (W, H), 0)
    dm = ImageDraw.Draw(mask)
    if line_num and dest_top:
        f_num = _font(int(H * 0.78), style="black")
        bb_n = dm.textbbox((0, 0), line_num, font=f_num)
        yn = (H - (bb_n[3] - bb_n[1])) / 2 - bb_n[1]
        dm.text((54, yn), line_num, fill=255, font=f_num)
        x_start = 64 + (bb_n[2] - bb_n[0]) + 72
        if dest_bot:
            f_t1 = _font(int(H * 0.36), bold=True)
            f_t2 = _font(int(H * 0.36), bold=True)
            dm.text((x_start, int(H * 0.11)), dest_top, fill=255, font=f_t1)
            dm.text((x_start, int(H * 0.53)), dest_bot, fill=255, font=f_t2)
        else:
            f_t = _font(int(H * 0.42), bold=True)
            bb_t = dm.textbbox((0, 0), dest_top, font=f_t)
            yt = (H - (bb_t[3] - bb_t[1])) / 2 - bb_t[1]
            dm.text((x_start - 16, yt), dest_top, fill=255, font=f_t)
    else:
        txt = line_num or dest_top
        f_c = _font(int(H * 0.76), style="black")
        bb = dm.textbbox((0, 0), txt, font=f_c)
        dm.text(((W - (bb[2] - bb[0])) / 2 - bb[0], (H - (bb[3] - bb[1])) / 2 - bb[1]), txt, fill=255, font=f_c)

    m_arr = np.array(mask)
    for yy in range(6, H - 6, step):
        for xx in range(6, W - 6, step):
            if m_arr[yy, xx] > 85:
                # Аутентичные жёлто-лимонные пиксели flip-dot / Brose матриц N8C
                dr.ellipse([xx - 4, yy - 4, xx + 4, yy + 4], fill=(228, 218, 42))
                dr.ellipse([xx - 2, yy - 2, xx + 2, yy + 2], fill=(252, 248, 128))

    img = img.filter(ImageFilter.GaussianBlur(radius=0.55))
    img.save(os.path.join(TEX_DIR, out_name))


def gen_matrix_displays():
    """Маршрутные табло N8C: 7 DriveSim Transit · Ringlinie."""
    _render_flipdot_matrix(2048, 360, "7", "DriveSim Transit", "Ringlinie", "matrix_front.png")
    _render_flipdot_matrix(1280, 260, "7", "Ringlinie", None, "matrix_side.png")


def gen_tram_cockpit_gauges():
    """
    Приборная панель кабины вагоновожатого DUEWAG N8C (1986):
    - Слева: Вольтметр контактной сети 0..800V DC (стрелка на 600V!) + Амперметр тягового тока -400..+600A
    - Центр: Большой спидометр Deuta 0..80 km/h с одометром и контрольными лампами
    - Справа: Двойной манометр тормозов 0..10 bar + блок сигнализации дверей и chopper
    """
    W, H = 2048, 768
    img = Image.new("RGB", (W, H), (22, 24, 28))
    dr = ImageDraw.Draw(img)
    dr.rounded_rectangle([12, 12, W - 12, H - 12], radius=24, fill=(30, 33, 38), outline=(72, 78, 86), width=5)

    col_w = (236, 240, 244)
    col_g = (54, 214, 96)
    col_amb = (252, 186, 32)
    col_red = (236, 44, 34)
    col_cyn = (68, 192, 248)

    # 1. ЦЕНТР: Большой спидометр Deuta 0..80 km/h
    cx_s, cy_s, r_s = 1024, 392, 268
    dr.ellipse([cx_s - r_s, cy_s - r_s, cx_s + r_s, cy_s + r_s], fill=(10, 12, 14), outline=(92, 98, 108), width=9)
    # Красная зона > 70 km/h
    a_r0 = 135 + (70.0 / 80.0) * 270
    dr.arc([cx_s - r_s + 24, cy_s - r_s + 24, cx_s + r_s - 24, cy_s + r_s - 24], start=a_r0, end=405, fill=col_red, width=14)
    for v in range(0, 85, 2):
        ang = math.radians(135 + (v / 80.0) * 270)
        is_maj = (v % 10 == 0)
        is_mid = (v % 5 == 0)
        col = col_red if v >= 70 else (col_amb if v == 50 else col_w)
        r_o = r_s - 18
        r_i = r_o - (30 if is_maj else (18 if is_mid else 10))
        dr.line([cx_s + r_i * math.cos(ang), cy_s + r_i * math.sin(ang),
                 cx_s + r_o * math.cos(ang), cy_s + r_o * math.sin(ang)], fill=col, width=5 if is_maj else 2)
        if is_maj:
            rt = r_s - 76
            tx, ty = cx_s + rt * math.cos(ang), cy_s + rt * math.sin(ang)
            f = _font(42, bold=True)
            txt = str(v)
            bb = dr.textbbox((0, 0), txt, font=f)
            dr.text((tx - (bb[2] - bb[0]) / 2, ty - (bb[3] - bb[1]) / 2 - 4), txt, fill=col, font=f)
    dr.text((cx_s - 48, cy_s + 76), "km/h", fill=(182, 190, 200), font=_font(32, bold=True))
    dr.text((cx_s - 72, cy_s - 102), "DUEWAG N8C", fill=(145, 162, 184), font=_font(22, bold=True))
    dr.rounded_rectangle([cx_s - 96, cy_s + 132, cx_s + 96, cy_s + 190], radius=6, fill=(24, 30, 22), outline=(80, 118, 80), width=2)
    dr.text((cx_s - 78, cy_s + 144), "412 860", fill=(246, 206, 74), font=_font(34, style="mono"))
    # Стрелка спидометра (на 0 km/h или 24 km/h — покажем на 0 km/h в депо/на остановке)
    ang_s = math.radians(135.0)
    dr.line([cx_s - 28 * math.cos(ang_s), cy_s - 28 * math.sin(ang_s),
             cx_s + 212 * math.cos(ang_s), cy_s + 212 * math.sin(ang_s)], fill=(252, 68, 22), width=11)
    dr.ellipse([cx_s - 28, cy_s - 28, cx_s + 28, cy_s + 28], fill=(24, 26, 30), outline=(104, 110, 118), width=4)

    # 2. СЛЕВА ВВЕРХУ: Вольтметр контактной сети 0..800V DC (рабочая 600V!)
    def draw_small_dial(cx, cy, r, title, unit, marks, val_frac, green_span=None, red_span=None):
        dr.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(12, 14, 16), outline=(88, 94, 102), width=7)
        if green_span:
            dr.arc([cx - r + 18, cy - r + 18, cx + r - 18, cy + r - 18],
                   start=150 + green_span[0] * 240, end=150 + green_span[1] * 240, fill=col_g, width=12)
        if red_span:
            dr.arc([cx - r + 18, cy - r + 18, cx + r - 18, cy + r - 18],
                   start=150 + red_span[0] * 240, end=150 + red_span[1] * 240, fill=col_red, width=12)
        for k in range(17):
            ang = math.radians(150 + (k / 16.0) * 240)
            is_m = (k % 4 == 0)
            dr.line([cx + (r - (28 if is_m else 16)) * math.cos(ang), cy + (r - (28 if is_m else 16)) * math.sin(ang),
                     cx + (r - 10) * math.cos(ang), cy + (r - 10) * math.sin(ang)], fill=col_w, width=4 if is_m else 2)
        for mf, mt in marks:
            ang = math.radians(150 + mf * 240)
            tx, ty = cx + (r - 52) * math.cos(ang), cy + (r - 52) * math.sin(ang)
            f = _font(26, bold=True)
            bb = dr.textbbox((0, 0), mt, font=f)
            dr.text((tx - (bb[2] - bb[0]) / 2, ty - (bb[3] - bb[1]) / 2 - 2), mt, fill=col_w, font=f)
        ft = _font(19, bold=True)
        bbt = dr.textbbox((0, 0), title, font=ft)
        dr.text((cx - (bbt[2] - bbt[0]) / 2, cy + 56), title, fill=col_cyn, font=ft)
        fu = _font(18, bold=True)
        bbu = dr.textbbox((0, 0), unit, font=fu)
        dr.text((cx - (bbu[2] - bbu[0]) / 2, cy + 82), unit, fill=(182, 188, 198), font=fu)
        ang = math.radians(150 + val_frac * 240)
        dr.line([cx - 18 * math.cos(ang), cy - 18 * math.sin(ang),
                 cx + (r - 28) * math.cos(ang), cy + (r - 28) * math.sin(ang)], fill=(252, 72, 24), width=8)
        dr.ellipse([cx - 16, cy - 16, cx + 16, cy + 16], fill=(28, 30, 34), outline=(100, 106, 114), width=3)

    draw_small_dial(370, 225, 165, "FAHRDRAHT", "600V DC",
                    [(0.0, "0"), (0.25, "200"), (0.5, "400"), (0.75, "600"), (1.0, "800")],
                    0.75, green_span=(0.65, 0.88), red_span=(0.90, 1.0))

    draw_small_dial(370, 560, 155, "MOTORSTROM", "AMPERE",
                    [(0.0, "-400"), (0.4, "0"), (0.7, "300"), (1.0, "600")],
                    0.42, green_span=(0.40, 0.80), red_span=(0.85, 1.0))

    # 3. СПРАВА: Манометр тормоза 0..10 bar + Контрольные лампы N8C
    draw_small_dial(1678, 225, 165, "BREMSDRUCK", "BAR",
                    [(0.0, "0"), (0.5, "5"), (1.0, "10")],
                    0.82, green_span=(0.60, 0.92), red_span=(0.0, 0.35))

    # Блок 6 контрольных ламп справа внизу
    lamps = [
        ("600V DC", (36, 168, 66), (235, 255, 238)),
        ("CHOPPER OK", (36, 168, 66), (235, 255, 238)),
        ("TÜR FREI", (232, 168, 24), (24, 20, 10)),
        ("SCHIENENBR.", (212, 38, 32), (255, 238, 238)),
        ("SAND", (42, 128, 212), (238, 248, 255)),
        ("TW 401", (48, 56, 68), (220, 232, 246)),
    ]
    for idx, (lbl, bg, fg) in enumerate(lamps):
        r, c = idx // 2, idx % 2
        x0 = 1435 + c * 246
        y0 = 438 + r * 98
        dr.rounded_rectangle([x0, y0, x0 + 224, y0 + 78], radius=10, fill=bg, outline=(195, 204, 216), width=3)
        fl = _font(26, bold=True)
        bb = dr.textbbox((0, 0), lbl, font=fl)
        dr.text((x0 + 112 - (bb[2] - bb[0]) / 2, y0 + 39 - (bb[3] - bb[1]) / 2 - 2), lbl, fill=fg, font=fl)

    img.save(os.path.join(TEX_DIR, "tram_cockpit_gauges.png"))


def gen_tram_ibis_and_doors():
    """Бортовой компьютер IBIS + панель управления дверями и пантографом трамвая N8C."""
    W, H = 1024, 512
    img = Image.new("RGB", (W, H), (24, 26, 30))
    dr = ImageDraw.Draw(img)
    dr.rounded_rectangle([10, 10, W - 10, H - 10], radius=16, fill=(32, 35, 40), outline=(74, 80, 88), width=4)
    dr.text((38, 26), "IBIS-TRAM · DRIVESIM TRANSIT · TW 401", fill=(182, 198, 216), font=_font(26, bold=True))
    dr.rounded_rectangle([34, 72, 628, 252], radius=8, fill=(24, 48, 22), outline=(88, 152, 74), width=3)
    dr.text((52, 88), "LINIE 07   KURS 01   600V", fill=(196, 255, 138), font=_font(34, style="mono"))
    dr.text((52, 142), "RINGLINIE ->", fill=(224, 255, 168), font=_font(36, style="mono"))
    dr.text((52, 196), "HALTESTELLE: ZENTRUM  +00:00", fill=(166, 238, 122), font=_font(24, style="mono"))

    keys = ["1", "2", "3", "4", "5", "6", "7", "8", "9", "L", "0", "OK"]
    for idx, k in enumerate(keys):
        r, c = idx // 3, idx % 3
        x0 = 665 + c * 108
        y0 = 74 + r * 98
        bg = (24, 98, 178) if k == "OK" else (50, 54, 62)
        dr.rounded_rectangle([x0, y0, x0 + 92, y0 + 80], radius=8, fill=bg, outline=(104, 110, 120), width=2)
        f = _font(32, bold=True)
        bb = dr.textbbox((0, 0), k, font=f)
        dr.text((x0 + 46 - (bb[2] - bb[0]) / 2, y0 + 40 - (bb[3] - bb[1]) / 2 - 3), k, fill=(244, 248, 252), font=f)

    # 4 кнопки дверей снизу слева
    btn_defs = [
        ("TÜR 1", (212, 164, 18), (22, 18, 10)),
        ("TÜR 2", (212, 164, 18), (22, 18, 10)),
        ("TÜR 3", (212, 164, 18), (22, 18, 10)),
        ("FREIG.", (42, 168, 68), (242, 255, 244)),
    ]
    for i, (lbl, bg, fg) in enumerate(btn_defs):
        x0 = 36 + i * 150
        dr.rounded_rectangle([x0, 292, x0 + 134, 464], radius=12, fill=bg, outline=(235, 238, 242), width=4)
        dr.text((x0 + 18, 330), lbl, fill=fg, font=_font(28, bold=True))
        dr.text((x0 + 26, 392), "< | >", fill=fg, font=_font(28, style="mono"))

    img.save(os.path.join(TEX_DIR, "tram_ibis_panel.png"))


def gen_branding_and_numbers():
    """Нейтральная собственная ливрея DriveSim.org · DriveSim Transit + чистые бортовые номера 401."""
    # 1. Прозрачная бортовая надпись DriveSim.org · DriveSim Transit
    W, H = 2400, 400
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dr = ImageDraw.Draw(img)
    f_big = _font(154, style="black")
    f_sub = _font(116, bold=True)
    t1, t2, t3 = "DriveSim", ".org", "  ·  DriveSim Transit"
    b1 = dr.textbbox((0, 0), t1, font=f_big)
    b2 = dr.textbbox((0, 0), t2, font=f_big)
    b3 = dr.textbbox((0, 0), t3, font=f_sub)
    w1, w2, w3 = b1[2] - b1[0], b2[2] - b2[0], b3[2] - b3[0]
    x0 = (W - (w1 + w2 + w3)) / 2.0
    y0 = 66
    col_blue = (12, 56, 134, 255)
    col_cyan = (24, 148, 224, 255)
    col_dark = (22, 36, 62, 255)
    dr.text((x0, y0), t1, fill=col_blue, font=f_big)
    dr.text((x0 + w1 + 2, y0), t2, fill=col_cyan, font=f_big)
    dr.text((x0 + w1 + w2 + 8, y0 + 28), t3, fill=col_dark, font=f_sub)
    y_bar = 296
    dr.rounded_rectangle([int(x0), y_bar, int(x0 + w1 + w2), y_bar + 22], radius=8, fill=col_blue)
    dr.rounded_rectangle([int(x0 + w1 + w2 + 16), y_bar, int(x0 + w1 + w2 + w3), y_bar + 22], radius=8, fill=col_cyan)
    img.save(os.path.join(TEX_DIR, "drivesim_transit_decal.png"))

    # 2. Заводская табличка тягового электродвигателя DUEWAG N8C (600V DC)
    We, He = 1400, 480
    eimg = Image.new("RGB", (We, He), (24, 28, 34))
    de = ImageDraw.Draw(eimg)
    de.rounded_rectangle([18, 18, We - 18, He - 18], radius=20, outline=(168, 178, 192), width=6)
    de.text((70, 56), "DUEWAG · TRACTION MOTOR", fill=(230, 236, 244), font=_font(74, bold=True))
    de.text((70, 168), "LÄNGSMOTOR 600V DC", fill=(68, 188, 248), font=_font(104, style="black"))
    de.text((70, 326), "217 kW · CHOPPER CONTROL · HOHLWELLENANTRIEB", fill=(214, 192, 112), font=_font(40, bold=True))
    eimg.save(os.path.join(TEX_DIR, "duewag_motor_plate.png"))


def gen_fabric_floor_and_bumps():
    """Транспортная ткань трамвайных сидений (как на фото c04), пол Altro, оптика и тормозной диск."""
    W = 512
    yy, xx = np.mgrid[0:W, 0:W].astype(np.float32)
    rng = np.random.default_rng(804)

    # Классический синий транспортный велюр с жёлто-голубыми геометрическими дугами (как на фото c04!)
    weave = 0.5 + 0.5 * np.sin((xx + yy) * 0.80) * np.cos((xx - yy) * 0.80)
    arc_y = ((np.sin(xx * 0.14 + np.cos(yy * 0.12) * 2.2) > 0.88)).astype(np.float32)
    arc_c = ((np.sin(xx * 0.10 - yy * 0.16) > 0.90)).astype(np.float32)
    noise = rng.normal(0, 5.5, (W, W))
    r = np.clip(22.0 + 14.0 * weave + 185.0 * arc_y + 38.0 * arc_c + noise, 0, 255)
    g = np.clip(48.0 + 18.0 * weave + 158.0 * arc_y + 112.0 * arc_c + noise, 0, 255)
    b = np.clip(118.0 + 26.0 * weave - 65.0 * arc_y + 115.0 * arc_c + noise, 0, 255)
    Image.fromarray(np.stack([r, g, b], axis=-1).astype(np.uint8), "RGB").save(
        os.path.join(TEX_DIR, "tram_seat_fabric.png")
    )

    # Антискользящий трамвайный пол (тёмно-серый кварцевый линолеум)
    base = np.full((W, W, 3), [58, 62, 68], dtype=np.float32)
    speck_w = (rng.random((W, W)) > 0.945).astype(np.float32)
    speck_b = (rng.random((W, W)) > 0.965).astype(np.float32)
    base[:, :, 0] += speck_w * 112 + rng.normal(0, 4, (W, W))
    base[:, :, 1] += speck_w * 115 + speck_b * 42 + rng.normal(0, 4, (W, W))
    base[:, :, 2] += speck_w * 122 + speck_b * 96 + rng.normal(0, 4, (W, W))
    Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), "RGB").save(
        os.path.join(TEX_DIR, "tram_floor_altro.png")
    )

    # Рифление фар и задних/сигнальных фонарей
    flutes = 0.5 + 0.5 * np.sin(xx / W * 2.0 * math.pi * 40.0)
    Image.fromarray(np.clip((0.72 * flutes + 0.28 * (0.5 + 0.5 * np.sin(yy / W * 2.0 * math.pi * 14.0))) * 255, 0, 255).astype(np.uint8), "L").save(
        os.path.join(TEX_DIR, "headlight_flute_bump.png")
    )
    ribs_h = 0.5 + 0.5 * np.sin(yy / W * 2.0 * math.pi * 32.0)
    prisms = 0.5 + 0.5 * np.sin(xx / W * 2.0 * math.pi * 38.0) * np.sin(yy / W * 2.0 * math.pi * 38.0)
    Image.fromarray(np.clip((0.55 * ribs_h + 0.45 * prisms) * 255, 0, 255).astype(np.uint8), "L").save(
        os.path.join(TEX_DIR, "taillight_prism_bump.png")
    )

    # Тормозной диск оси тележки
    Wr = 512
    ry, rx = np.mgrid[0:Wr, 0:Wr].astype(np.float32) - Wr / 2.0
    rr = np.sqrt(rx * rx + ry * ry) / (Wr / 2.0)
    grooves = 0.5 + 0.5 * np.sin(rr * 240.0) * 0.42 + 0.25 * np.sin(rr * 92.0)
    rb = np.clip(np.where(rr < 0.46, 72.0, 162.0 + 38.0 * grooves), 0, 255).astype(np.uint8)
    Image.fromarray(np.stack([rb, rb, np.clip(rb.astype(int) + 4, 0, 255).astype(np.uint8)], axis=-1), "RGB").save(
        os.path.join(TEX_DIR, "brake_rotor_tex.png")
    )


def generate_all_textures():
    os.makedirs(TEX_DIR, exist_ok=True)
    gen_matrix_displays()
    gen_tram_cockpit_gauges()
    gen_tram_ibis_and_doors()
    gen_branding_and_numbers()
    gen_fabric_floor_and_bumps()
    print(f"[textures] Generated all DUEWAG N8C textures in {TEX_DIR}")


if __name__ == "__main__":
    generate_all_textures()
