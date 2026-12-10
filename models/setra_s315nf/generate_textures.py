# -*- coding: utf-8 -*-
"""
Генератор процедурных текстур (PIL + NumPy) для пригородного низкопольного автобуса
Setra S 315 NF (1996, MultiClass 300, 2-дверный Überlandbus) · OM 457 hLA (R6 12.0L, 299 л.с.).

Строго нейтральная собственная ливрея DriveSim Regional (без SBG, Sparkasse, NVV, KVG, RKH и т.п.!):
- Фирменная приборная панель Setra MultiClass (спидометр-тахограф 0..125 км/ч, тахометр 0..30 x100,
  2 манометра пневмосистемы 0..10 bar, приборы давления масла/ОЖ/топлива, дисплей S 315 NF);
- Билетный терминал водителя (кассовый аппарат DriveSim Regional · Linie 315 · Bahnhof) + клавиши дверей 1-2;
- Янтарно-жёлтые маршрутные табло: переднее (315 DriveSim Regional · Bahnhof), боковое (315 Bahnhof), заднее (315);
- Пригородная ткань сидений Setra (серо-синий меланж с диагональными полосками DriveSim Regional);
- Антискользящее покрытие низкого пола (кварцевый серый линолеум);
- Немецкий евро-номер Ульма UL • S 315 (Ульм — родина Setra!, TÜV 99, Баден-Вюртемберг) + тиснение + рамка DriveSim.org;
- Прозрачная деколь DriveSim.org · DriveSim Regional и крышная табличка Driving School;
- Клапанная крышка OM 457 hLA · 12.0L · 299 PS, тормозной диск и рифление фар/фонарей/радиатора.
"""

import math
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

from specs import TEX_DIR


def _font(size, bold=False, style="default"):
    if style == "plate":
        candidates = [
            "/usr/share/fonts/truetype/noto/NotoSansDisplay-CondensedBlack.ttf",
            "/usr/share/fonts/truetype/noto/NotoSans-CondensedBlack.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ]
    elif style == "black":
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


def gen_setra_cluster():
    """Фирменная приборная панель Setra MultiClass 300 (S 315 NF):
    круглые приборы VDO (спидометр 0..125 км/ч, тахометр OM 457 0..30 x100, манометры 0..10 bar,
    температура ОЖ, уровень топлива, давление масла) и блок контрольных ламп Setra!
    """
    W, H = 2048, 768
    img = Image.new("RGB", (W, H), (18, 20, 24))
    dr = ImageDraw.Draw(img)
    dr.rounded_rectangle([14, 14, W - 14, H - 14], radius=42, fill=(24, 27, 32), outline=(66, 72, 82), width=6)

    col_w = (236, 240, 246)
    col_g = (44, 198, 118)
    col_amb = (252, 168, 28)
    col_red = (238, 42, 32)
    col_teal = (36, 178, 196)

    # Левый большой циферблат — СПИДОМЕТР-ТАХОГРАФ VDO (0..125 км/ч!)
    cx_s, cy_s, r_s = 440, 410, 268
    dr.ellipse([cx_s - r_s, cy_s - r_s, cx_s + r_s, cy_s + r_s], fill=(10, 12, 14), outline=(92, 98, 108), width=9)
    for v in range(0, 130, 5):
        ang = math.radians(135 + (v / 125.0) * 270)
        is_maj = (v % 20 == 0 or v == 125)
        is_mid = (v % 10 == 0)
        col = col_red if v == 50 or v >= 100 else col_w
        r_o = r_s - 18
        r_i = r_o - (30 if is_maj else (18 if is_mid else 10))
        dr.line([cx_s + r_i * math.cos(ang), cy_s + r_i * math.sin(ang),
                 cx_s + r_o * math.cos(ang), cy_s + r_o * math.sin(ang)], fill=col, width=5 if is_maj else 2)
        if v % 20 == 0:
            rt = r_s - 76
            tx, ty = cx_s + rt * math.cos(ang), cy_s + rt * math.sin(ang)
            f = _font(36, bold=True)
            txt = str(v)
            bb = dr.textbbox((0, 0), txt, font=f)
            dr.text((tx - (bb[2] - bb[0]) / 2, ty - (bb[3] - bb[1]) / 2 - 3), txt, fill=col_w, font=f)
    dr.text((cx_s - 42, cy_s + 84), "km/h", fill=(172, 180, 190), font=_font(28, bold=True))
    dr.rounded_rectangle([cx_s - 98, cy_s + 132, cx_s + 98, cy_s + 194], radius=6, fill=(22, 30, 24), outline=(74, 122, 82), width=2)
    dr.text((cx_s - 80, cy_s + 146), "412 315", fill=(252, 188, 54), font=_font(34, style="mono"))

    # Правый большой циферблат — ТАХОМЕТР ДИЗЕЛЯ OM 457 hLA (0..30 x100 об/мин, экономичная зона 10..17!)
    cx_t, cy_t, r_t = 1608, 410, 268
    dr.ellipse([cx_t - r_t, cy_t - r_t, cx_t + r_t, cy_t + r_t], fill=(10, 12, 14), outline=(92, 98, 108), width=9)
    a_g0 = 135 + (10.0 / 30.0) * 270
    a_g1 = 135 + (17.0 / 30.0) * 270
    dr.arc([cx_t - r_t + 26, cy_t - r_t + 26, cx_t + r_t - 26, cy_t + r_t - 26], start=a_g0, end=a_g1, fill=col_g, width=18)
    a_r0 = 135 + (23.0 / 30.0) * 270
    dr.arc([cx_t - r_t + 26, cy_t - r_t + 26, cx_t + r_t - 26, cy_t + r_t - 26], start=a_r0, end=405, fill=col_red, width=18)
    for i in range(31):
        ang = math.radians(135 + (i / 30.0) * 270)
        is_maj = (i % 5 == 0)
        col = col_red if i >= 23 else col_w
        r_o = r_t - 18
        r_i = r_o - (30 if is_maj else 14)
        dr.line([cx_t + r_i * math.cos(ang), cy_t + r_i * math.sin(ang),
                 cx_t + r_o * math.cos(ang), cy_t + r_o * math.sin(ang)], fill=col, width=5 if is_maj else 2)
        if is_maj:
            rt = r_t - 78
            tx, ty = cx_t + rt * math.cos(ang), cy_t + rt * math.sin(ang)
            f = _font(40, bold=True)
            txt = str(i)
            bb = dr.textbbox((0, 0), txt, font=f)
            dr.text((tx - (bb[2] - bb[0]) / 2, ty - (bb[3] - bb[1]) / 2 - 4), txt, fill=col, font=f)
    dr.text((cx_t - 82, cy_t + 96), "1/min x100", fill=(172, 180, 190), font=_font(24, bold=True))

    # Центр — 4 круглых прибора Setra: 2 манометра пневмосистемы 0..10 bar + температура ОЖ + топливо 350L
    small_gauges = [
        (865, 196, 108, "BAR I",  [(0.0, "0"), (0.5, "5"), (1.0, "10")], 0.86),
        (1183, 196, 108, "BAR II", [(0.0, "0"), (0.5, "5"), (1.0, "10")], 0.85),
        (865, 594, 94, "°C",     [(0.0, "40"), (0.5, "85"), (1.0, "120")], 0.46),
        (1183, 594, 94, "350 L", [(0.0, "0"), (0.5, "1/2"), (1.0, "1/1")], 0.78),
    ]
    for (cx, cy, r, lbl, marks, val_frac) in small_gauges:
        dr.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(10, 12, 14), outline=(84, 90, 100), width=6)
        if "BAR" in lbl:
            dr.arc([cx - r + 14, cy - r + 14, cx + r - 14, cy + r - 14], start=180, end=245, fill=col_red, width=10)
            dr.arc([cx - r + 14, cy - r + 14, cx + r - 14, cy + r - 14], start=255, end=355, fill=col_g, width=9)
        for k in range(11):
            ang = math.radians(180 + (k / 10.0) * 180)
            dr.line([cx + (r - 22) * math.cos(ang), cy + (r - 22) * math.sin(ang),
                     cx + (r - 10) * math.cos(ang), cy + (r - 10) * math.sin(ang)], fill=col_w, width=3)
        for mf, mt in marks:
            ang = math.radians(180 + mf * 180)
            tx, ty = cx + (r - 44) * math.cos(ang), cy + (r - 44) * math.sin(ang)
            f = _font(21, bold=True)
            bb = dr.textbbox((0, 0), mt, font=f)
            dr.text((tx - (bb[2] - bb[0]) / 2, ty - (bb[3] - bb[1]) / 2), mt, fill=col_w, font=f)
        dr.text((cx - 34, cy + 28), lbl, fill=col_teal if "BAR" in lbl else (175, 184, 194), font=_font(20, bold=True))
        ang = math.radians(180 + val_frac * 180)
        dr.line([cx, cy, cx + (r - 26) * math.cos(ang), cy + (r - 26) * math.sin(ang)], fill=(252, 72, 24), width=6)
        dr.ellipse([cx - 12, cy - 12, cx + 12, cy + 12], fill=(26, 28, 32), outline=(96, 100, 108), width=2)

    # Центральный блок индикаторов Setra MultiClass 300
    dr.rounded_rectangle([786, 336, 1262, 474], radius=10, fill=(14, 24, 34), outline=(56, 138, 168), width=3)
    dr.text((814, 350), "SETRA  S 315 NF · MultiClass", fill=(238, 248, 255), font=_font(26, bold=True))
    dr.text((814, 388), "OM 457 hLA  299 PS · ZF OK", fill=(104, 232, 188), font=_font(23, style="mono"))
    dr.text((814, 424), "TÜR 1-2 [CLOSED] · 8.6 BAR", fill=(255, 206, 86), font=_font(20, style="mono"))

    # Стрелки основных приборов
    for (cx, cy, length, ang_deg) in [
        (cx_s, cy_s, 210, 135.0),
        (cx_t, cy_t, 210, 135 + (6.0 / 30.0) * 270),
    ]:
        ang = math.radians(ang_deg)
        dr.line([cx - 26 * math.cos(ang), cy - 26 * math.sin(ang),
                 cx + length * math.cos(ang), cy + length * math.sin(ang)], fill=(252, 68, 22), width=11)
        dr.ellipse([cx - 28, cy - 28, cx + 28, cy + 28], fill=(22, 24, 28), outline=(98, 104, 114), width=4)

    img.save(os.path.join(TEX_DIR, "setra_cluster.png"))


def gen_ticket_terminal_and_switches():
    """Билетный терминал пригородного автобуса Setra (кассовый аппарат DriveSim Regional) + клавиши дверей 1 и 2."""
    W, H = 1024, 512
    img = Image.new("RGB", (W, H), (22, 25, 30))
    dr = ImageDraw.Draw(img)
    dr.rounded_rectangle([10, 10, W - 10, H - 10], radius=16, fill=(28, 32, 38), outline=(72, 80, 92), width=4)
    dr.text((38, 24), "DRIVESIM REGIONAL · FAHRSCHEINDRUCKER", fill=(140, 218, 224), font=_font(25, bold=True))

    # ЖК-экран билетного терминала (линия 315 · Bahnhof)
    dr.rounded_rectangle([34, 68, 620, 252], radius=8, fill=(18, 46, 42), outline=(66, 168, 156), width=3)
    dr.text((52, 84),  "LINIE 315   KURS 02", fill=(186, 255, 226), font=_font(38, style="mono"))
    dr.text((52, 140), "BAHNHOF -> REGIONAL", fill=(214, 255, 238), font=_font(31, style="mono"))
    dr.text((52, 192), "TARIF: EINZEL  2,40 DM", fill=(255, 222, 120), font=_font(26, style="mono"))

    # Клавиатура кассы справа
    keys = ["1", "2", "3", "4", "5", "6", "7", "8", "9", "K", "0", "DRK"]
    for idx, k in enumerate(keys):
        r, c = idx // 3, idx % 3
        x0 = 656 + c * 110
        y0 = 72 + r * 98
        bg = (14, 118, 128) if k == "DRK" else (48, 54, 64)
        dr.rounded_rectangle([x0, y0, x0 + 96, y0 + 82], radius=8, fill=bg, outline=(104, 112, 124), width=2)
        f = _font(28 if len(k) > 2 else 34, bold=True)
        bb = dr.textbbox((0, 0), k, font=f)
        dr.text((x0 + 48 - (bb[2] - bb[0]) / 2, y0 + 41 - (bb[3] - bb[1]) / 2 - 4), k, fill=(242, 248, 252), font=f)

    # 2 крупные фирменные клавиши дверей Setra (TÜR 1 и TÜR 2) + кнопка блокировки/пандуса
    btn_specs = [
        ("TÜR 1", "< | >", (184, 28, 24)),
        ("TÜR 2", "< | >", (184, 28, 24)),
        ("KNEEL", "v   v", (18, 102, 162)),
    ]
    for i, (lbl, sym, col_bg) in enumerate(btn_specs):
        x0 = 38 + i * 194
        dr.rounded_rectangle([x0, 294, x0 + 174, 464], radius=12, fill=col_bg, outline=(235, 240, 245), width=4)
        dr.text((x0 + 30, 326), lbl, fill=(252, 250, 246), font=_font(34, bold=True))
        dr.text((x0 + 44, 392), sym, fill=(255, 228, 128), font=_font(30, style="mono"))

    img.save(os.path.join(TEX_DIR, "setra_ticket_terminal.png"))


def _render_led_matrix(W, H, line_num, dest_top, dest_bot=None, out_name="matrix_front.png"):
    """Генерирует аутентичное янтарно-жёлтое матричное маршрутное табло (flip-dot / amber LED)."""
    img = Image.new("RGB", (W, H), (10, 11, 13))
    dr = ImageDraw.Draw(img)
    step = 10
    for yy in range(6, H - 6, step):
        for xx in range(6, W - 6, step):
            dr.ellipse([xx - 2, yy - 2, xx + 2, yy + 2], fill=(22, 20, 14))

    mask = Image.new("L", (W, H), 0)
    dm = ImageDraw.Draw(mask)
    if line_num and dest_top:
        f_num = _font(int(H * 0.68), style="black")
        bb_n = dm.textbbox((0, 0), line_num, font=f_num)
        yn = (H - (bb_n[3] - bb_n[1])) / 2 - bb_n[1]
        dm.text((44, yn), line_num, fill=255, font=f_num)
        x_start = 52 + (bb_n[2] - bb_n[0]) + 56
        if dest_bot:
            f_t1 = _font(int(H * 0.34), bold=True)
            f_t2 = _font(int(H * 0.36), bold=True)
            dm.text((x_start, int(H * 0.11)), dest_top, fill=255, font=f_t1)
            dm.text((x_start, int(H * 0.53)), dest_bot, fill=255, font=f_t2)
        else:
            f_t = _font(int(H * 0.48), bold=True)
            bb_t = dm.textbbox((0, 0), dest_top, font=f_t)
            yt = (H - (bb_t[3] - bb_t[1])) / 2 - bb_t[1]
            dm.text((x_start, yt), dest_top, fill=255, font=f_t)
    else:
        txt = line_num or dest_top
        f_c = _font(int(H * 0.66), style="black")
        bb = dm.textbbox((0, 0), txt, font=f_c)
        dm.text(((W - (bb[2] - bb[0])) / 2 - bb[0], (H - (bb[3] - bb[1])) / 2 - bb[1]), txt, fill=255, font=f_c)

    m_arr = np.array(mask)
    for yy in range(6, H - 6, step):
        for xx in range(6, W - 6, step):
            if m_arr[yy, xx] > 90:
                dr.ellipse([xx - 4, yy - 4, xx + 4, yy + 4], fill=(255, 174, 16))
                dr.ellipse([xx - 2, yy - 2, xx + 2, yy + 2], fill=(255, 232, 92))

    img = img.filter(ImageFilter.GaussianBlur(radius=0.6))
    img.save(os.path.join(TEX_DIR, out_name))


def gen_matrix_displays():
    """Все 3 янтарных маршрутных табло DriveSim Regional: переднее, боковое и заднее."""
    _render_led_matrix(2048, 340, "315", "DriveSim Regional", "· Bahnhof ·", "matrix_front.png")
    _render_led_matrix(1280, 260, "315", "Bahnhof", None, "matrix_side.png")
    _render_led_matrix(512, 320, "315", None, None, "matrix_rear.png")


def gen_setra_seat_fabric_and_floor():
    """Пригородная обивка кресел Setra (серо-синий плюш с изумрудно-синими диагональными штрихами),
    антискользящий пол, рифление фар/фонарей/радиатора и тормозной диск."""
    W = 512
    yy, xx = np.mgrid[0:W, 0:W].astype(np.float32)
    rng = np.random.default_rng(315)

    # Благородная пригородная ткань Setra MultiClass (сине-серый фон + фирменные диагональные полосы DriveSim Regional!)
    weave = 0.5 + 0.5 * np.sin((xx + yy) * 0.90) * np.cos((xx - yy) * 0.90)
    # Характерный для Setra S 315 NF диагональный штриховой орнамент (см. фото s_07 / s_08, в сине-бирюзовой гамме!)
    stripe_band = ((np.abs(((xx / W) - 0.5) * 2.0) < 0.42)).astype(np.float32)
    diag_blue = ((np.sin((xx * 0.22 + yy * 0.16)) > 0.35) * stripe_band).astype(np.float32)
    diag_teal = ((np.sin((xx * 0.22 + yy * 0.16 + 2.4)) > 0.62) * stripe_band).astype(np.float32)
    noise = rng.normal(0, 4.5, (W, W))

    r = np.clip(92.0 + 14.0 * weave - 58.0 * diag_blue - 52.0 * diag_teal + noise, 0, 255)
    g = np.clip(104.0 + 14.0 * weave - 32.0 * diag_blue + 36.0 * diag_teal + noise, 0, 255)
    b = np.clip(122.0 + 16.0 * weave + 46.0 * diag_blue + 38.0 * diag_teal + noise, 0, 255)
    Image.fromarray(np.stack([r, g, b], axis=-1).astype(np.uint8), "RGB").save(
        os.path.join(TEX_DIR, "setra_seat_fabric.png")
    )

    # Антискользящий кварцевый пол Altro (средне-серый с мелкими светлыми и бирюзовыми кварцевыми вкраплениями)
    base = np.full((W, W, 3), [66, 70, 76], dtype=np.float32)
    speck_w = (rng.random((W, W)) > 0.942).astype(np.float32)
    speck_t = (rng.random((W, W)) > 0.962).astype(np.float32)
    base[:, :, 0] += speck_w * 112 + rng.normal(0, 4, (W, W))
    base[:, :, 1] += speck_w * 116 + speck_t * 78 + rng.normal(0, 4, (W, W))
    base[:, :, 2] += speck_w * 122 + speck_t * 92 + rng.normal(0, 4, (W, W))
    Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), "RGB").save(
        os.path.join(TEX_DIR, "bus_floor_altro.png")
    )

    # Рифление фар, призм задних фонарей, ламелей радиатора и тормозного диска
    flutes = 0.5 + 0.5 * np.sin(xx / W * 2.0 * math.pi * 44.0)
    Image.fromarray(np.clip((0.72 * flutes + 0.28 * (0.5 + 0.5 * np.sin(yy / W * 2.0 * math.pi * 14.0))) * 255, 0, 255).astype(np.uint8), "L").save(
        os.path.join(TEX_DIR, "headlight_flute_bump.png")
    )
    ribs_h = 0.5 + 0.5 * np.sin(yy / W * 2.0 * math.pi * 36.0)
    prisms = 0.5 + 0.5 * np.sin(xx / W * 2.0 * math.pi * 42.0) * np.sin(yy / W * 2.0 * math.pi * 42.0)
    Image.fromarray(np.clip((0.55 * ribs_h + 0.45 * prisms) * 255, 0, 255).astype(np.uint8), "L").save(
        os.path.join(TEX_DIR, "taillight_prism_bump.png")
    )
    rows = 0.5 + 0.5 * np.sin(yy / W * 2.0 * math.pi * 44.0)
    fins = 0.5 + 0.5 * np.sin(xx / W * 2.0 * math.pi * 96.0)
    Image.fromarray(np.clip((0.60 * rows + 0.40 * fins) * 255, 0, 255).astype(np.uint8), "L").save(
        os.path.join(TEX_DIR, "radiator_fins_bump.png")
    )

    Wr = 512
    ry, rx = np.mgrid[0:Wr, 0:Wr].astype(np.float32) - Wr / 2.0
    rr = np.sqrt(rx * rx + ry * ry) / (Wr / 2.0)
    grooves = 0.5 + 0.5 * np.sin(rr * 240.0) * 0.4 + 0.25 * np.sin(rr * 95.0)
    rb = np.clip(np.where(rr < 0.50, 74.0, 158.0 + 38.0 * grooves), 0, 255).astype(np.uint8)
    Image.fromarray(np.stack([rb, rb, np.clip(rb.astype(int) + 4, 0, 255).astype(np.uint8)], axis=-1), "RGB").save(
        os.path.join(TEX_DIR, "brake_rotor_tex.png")
    )


def gen_license_plate_ulm():
    """Фотореалистичный немецкий евро-номер Ульма (родина Setra!): UL • S 315 (TÜV 99, Баден-Вюртемберг) + рамка DriveSim.org."""
    W, H = 1560, 330
    img = Image.new("RGB", (W, H), (235, 237, 240))
    bump = Image.new("L", (W, H), 110)

    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    retro = (np.sin((xx + yy) * 0.45) * np.sin((xx - yy) * 0.45)) * 4.5
    img = Image.fromarray(np.clip(np.array(img, dtype=np.float32) + retro[..., None], 0, 255).astype(np.uint8), "RGB")

    dr = ImageDraw.Draw(img)
    db = ImageDraw.Draw(bump)
    dr.rounded_rectangle([4, 4, W - 4, H - 4], radius=24, outline=(195, 198, 202), width=6)
    dr.rounded_rectangle([12, 12, W - 12, H - 12], radius=20, outline=(16, 16, 18), width=14)
    db.rounded_rectangle([12, 12, W - 12, H - 12], radius=20, outline=245, width=18)

    # Синяя европолоса с 12 звёздами и D
    dr.rounded_rectangle([20, 20, 158, H - 20], radius=10, fill=(14, 52, 146))
    cx, cy, rr = 89, 102, 42
    for i in range(12):
        ang = math.radians(i * 30 - 90)
        sx, sy = cx + rr * math.cos(ang), cy + rr * math.sin(ang)
        pts = [(sx + (8.0 if k % 2 == 0 else 3.4) * math.cos(math.radians(k * 36 - 90)),
                sy + (8.0 if k % 2 == 0 else 3.4) * math.sin(math.radians(k * 36 - 90))) for k in range(10)]
        dr.polygon(pts, fill=(248, 208, 32))
    f_d = _font(104, style="plate")
    bb_d = dr.textbbox((0, 0), "D", font=f_d)
    dx_d = 89 - (bb_d[2] - bb_d[0]) / 2 - bb_d[0]
    dr.text((dx_d, 178), "D", fill=(248, 250, 252), font=f_d)
    db.text((dx_d, 178), "D", fill=225, font=f_d)

    f_main = _font(210, style="plate")

    def draw_emb(x_pos, y_pos, text):
        dr.text((x_pos, y_pos + 3), text, fill=(160, 162, 166), font=f_main)
        dr.text((x_pos, y_pos), text, fill=(15, 16, 18), font=f_main)
        db.text((x_pos, y_pos), text, fill=250, font=f_main)

    bb_ref = dr.textbbox((0, 0), "UL", font=f_main)
    y_txt = (H - (bb_ref[3] - bb_ref[1])) / 2.0 - bb_ref[1]
    draw_emb(220, y_txt, "UL")
    draw_emb(685, y_txt, "S 315")

    # Плакетка TÜV 99 (оранжево-янтарная для 1999 г.!)
    tx, ty, tr = 578, 98, 36
    dr.ellipse([tx - tr - 3, ty - tr - 3, tx + tr + 3, ty + tr + 3], fill=(245, 246, 248), outline=(140, 142, 146), width=2)
    dr.ellipse([tx - tr, ty - tr, tx + tr, ty + tr], fill=(238, 162, 32), outline=(35, 35, 38), width=3)
    dr.pieslice([tx - tr + 3, ty - tr + 3, tx + tr - 3, ty + tr - 3], start=240, end=300, fill=(22, 24, 28))
    dr.text((tx - 20, ty - 14), "99", fill=(16, 16, 18), font=_font(30, bold=True))

    # Земельный герб Баден-Вюртемберга (Ульм — родина Setra!)
    sx, sy, sr = 578, 224, 42
    dr.ellipse([sx - sr - 2, sy - sr - 2, sx + sr + 2, sy + sr + 2], fill=(238, 240, 244), outline=(120, 124, 130), width=2)
    dr.ellipse([sx - sr, sy - sr, sx + sr, sy + sr], fill=(244, 206, 36), outline=(26, 28, 32), width=3)
    dr.rectangle([sx - 18, sy - 20, sx + 18, sy + 18], fill=(24, 24, 26), outline=(235, 195, 28), width=2)
    dr.line([sx - 14, sy - 8, sx + 14, sy - 8], fill=(244, 206, 36), width=3)
    dr.line([sx - 14, sy + 4, sx + 14, sy + 4], fill=(244, 206, 36), width=3)

    bump = bump.filter(ImageFilter.GaussianBlur(radius=1.8))
    img.save(os.path.join(TEX_DIR, "setra_license_plate_de.png"))
    bump.save(os.path.join(TEX_DIR, "setra_license_plate_de_bump.png"))

    # Чёрная фирменная рамка номера DriveSim.org
    hp = Image.new("RGB", (1024, 96), (22, 24, 28))
    dh = ImageDraw.Draw(hp)
    dh.rectangle([0, 0, 1024, 6], fill=(56, 62, 70))
    f_h = _font(44, bold=True)
    txt = "DriveSim.org   ·   SETRA S 315 NF"
    bb = dh.textbbox((0, 0), txt, font=f_h)
    dh.text(((1024 - (bb[2] - bb[0])) / 2, 24), txt, fill=(228, 236, 244), font=f_h)
    hp.save(os.path.join(TEX_DIR, "plate_holder_drivesim.png"))


def gen_drivesim_regional_decals():
    """Нейтральная собственная графика DriveSim Regional (СТРОГО без сторонних ливрей!),
    крышная табличка Driving School и клапанная крышка OM 457 hLA."""
    # 1. Прозрачная фирменная бортовая деколь DriveSim.org · DriveSim Regional
    W, H = 2048, 340
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dr = ImageDraw.Draw(img)
    # Изумрудно-синий знак-стрелка DriveSim Regional слева
    dr.polygon([(52, 68), (220, 68), (186, 170), (20, 170)], fill=(12, 128, 134, 255))
    dr.polygon([(82, 184), (248, 184), (214, 276), (48, 276)], fill=(14, 72, 168, 255))
    f_main = _font(118, style="black")
    f_sub = _font(66, bold=True)
    dr.text((285, 58), "DriveSim Regional", fill=(10, 52, 118, 255), font=f_main)
    dr.text((292, 202), "DriveSim.org  ·  Überlandbus S 315 NF", fill=(10, 118, 126, 255), font=f_sub)
    img.save(os.path.join(TEX_DIR, "drivesim_regional_decal.png"))

    # 2. Крышная табличка Driving School (DriveSim.org)
    Ws, Hs = 1024, 256
    ds = Image.new("RGB", (Ws, Hs), (248, 250, 253))
    dd = ImageDraw.Draw(ds)
    dd.rectangle([0, 0, Ws, 22], fill=(12, 116, 126))
    dd.rectangle([0, Hs - 22, Ws, Hs], fill=(16, 58, 136))
    dd.rounded_rectangle([14, 28, Ws - 14, Hs - 28], radius=16, outline=(18, 68, 146), width=8)
    f_ds = _font(104, style="black")
    t1 = "Driving School"
    bb = dd.textbbox((0, 0), t1, font=f_ds)
    dd.text(((Ws - (bb[2] - bb[0])) / 2, 42), t1, fill=(14, 48, 118), font=f_ds)
    f_url = _font(36, bold=True)
    t2 = "DriveSim.org · Busklasse D"
    bb2 = dd.textbbox((0, 0), t2, font=f_url)
    dd.text(((Ws - (bb2[2] - bb2[0])) / 2, 168), t2, fill=(12, 116, 126), font=f_url)
    ds.save(os.path.join(TEX_DIR, "driving_school_sign.png"))

    # 3. Клапанная крышка двигателя OM 457 hLA (R6 12.0L, 299 PS)
    We, He = 1024, 512
    eng = Image.new("RGB", (We, He), (32, 36, 42))
    de = ImageDraw.Draw(eng)
    de.rounded_rectangle([18, 18, We - 18, He - 18], radius=22, fill=(40, 44, 52), outline=(146, 154, 166), width=6)
    for y_rib in range(42, He - 40, 32):
        de.line([36, y_rib, We - 36, y_rib], fill=(54, 60, 68), width=4)
    de.rounded_rectangle([86, 118, We - 86, He - 118], radius=14, fill=(24, 27, 32), outline=(192, 200, 212), width=4)
    de.text((135, 146), "MERCEDES-BENZ", fill=(224, 232, 240), font=_font(62, style="black"))
    de.text((135, 224), "OM 457 hLA", fill=(248, 250, 255), font=_font(94, style="black"))
    de.text((135, 336), "R6 12.0L TURBO INTERCOOLER · 299 PS · 24V", fill=(108, 226, 212), font=_font(28, bold=True))
    eng.save(os.path.join(TEX_DIR, "om457_valve_cover.png"))


def main():
    os.makedirs(TEX_DIR, exist_ok=True)
    gen_setra_cluster()
    gen_ticket_terminal_and_switches()
    gen_matrix_displays()
    gen_setra_seat_fabric_and_floor()
    gen_license_plate_ulm()
    gen_drivesim_regional_decals()
    print(f"[OK] Generated all Setra S 315 NF textures in {TEX_DIR}")


if __name__ == "__main__":
    main()
