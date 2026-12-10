# -*- coding: utf-8 -*-
"""
Генератор процедурных текстур высокого разрешения (PIL + NumPy) для немецкого
модульного автомобиля скорой помощи Koffer-RTW («RETTUNGSDIENST 112», до 2001 г.):
- Боковые панели ливреи (левый и правый борт, правая боковая дверь):
  альпийский белый #F2F3EF, сигнально-красная полоса #E8321E, чёткая надпись
  «RETTUNGSDIENST», крупный номер «112» и синий «Star of Life» с посохом Асклепия;
- Передний альков («NOTRUF 112») и деколь капота;
- Задние распашные двери (раздельная ливрея + контрастный красно-белый шеврон Warnmarkierung);
- Задние угловые стойки с диагональной предупредительной маркировкой DIN 30710;
- Немецкий номерной знак «K RD 112» (Köln Rettungsdienst, 1999) + карта тиснения;
- Приборная панель VDO (0..180 км/ч) и пульт спецсигналов / радиостанции 4m BOS;
- Экран монитора ЭКГ / дефибриллятора с реальной кривой ЭКГ, SpO2 и НИАД;
- Карты рельефа оптики, тормозного диска и рифлёного алюминия задней ступени.
"""

import math
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

from specs import TEX_DIR

COL_WHITE      = (242, 243, 239)   # #F2F3EF Alpine White
COL_RED        = (232,  50,  30)   # #E8321E Signal Red (RAL 3024)
COL_RED_DARK   = (185,  28,  18)
COL_STAR_BLUE  = (  8,  72, 168)   # Аутентичный синий Star of Life
COL_NAVY       = ( 16,  38,  78)
COL_SILVER_LN  = (205, 212, 218)


def _font(size, style="bold"):
    if style == "black":
        candidates = [
            "/usr/share/fonts/truetype/noto/NotoSansDisplay-Black.ttf",
            "/usr/share/fonts/truetype/noto/NotoSans-Black.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ]
    elif style == "condensed":
        candidates = [
            "/usr/share/fonts/truetype/noto/NotoSansDisplay-CondensedBlack.ttf",
            "/usr/share/fonts/truetype/noto/NotoSans-CondensedBlack.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ]
    elif style == "regular":
        candidates = [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        ]
    else:
        candidates = [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        ]
    for p in candidates:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def _draw_centered_text(dr, cx, cy, text, font, fill, stroke_w=0, stroke_fill=None):
    bb = dr.textbbox((0, 0), text, font=font, stroke_width=stroke_w)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    dr.text((cx - tw * 0.5 - bb[0], cy - th * 0.5 - bb[1]),
            text, font=font, fill=fill, stroke_width=stroke_w, stroke_fill=stroke_fill)


def _draw_star_of_life(dr, cx, cy, radius, blue=COL_STAR_BLUE, outline_white=True):
    """Рисует геометрически точный синий Star of Life (6 лучей + посох Асклепия со змеёй)."""
    bar_w = radius * 0.34
    bar_l = radius * 1.00

    # 1. Белая кайма (чтобы звезда читалась и на красной, и на белой основе)
    if outline_white:
        ow = bar_w + radius * 0.11
        ol = bar_l + radius * 0.055
        for deg in (90, 30, 150):
            a = math.radians(deg)
            ca, sa = math.cos(a), math.sin(a)
            px, py = -sa, ca
            pts = [
                (cx + ca * ol + px * ow * 0.5, cy + sa * ol + py * ow * 0.5),
                (cx + ca * ol - px * ow * 0.5, cy + sa * ol - py * ow * 0.5),
                (cx - ca * ol - px * ow * 0.5, cy - sa * ol - py * ow * 0.5),
                (cx - ca * ol + px * ow * 0.5, cy - sa * ol + py * ow * 0.5),
            ]
            dr.polygon(pts, fill=COL_WHITE)

    # 2. Три пересекающихся синих прямоугольника под 0°, 60°, 120° (повёрнуты на 90°, т.е. вертикальный луч!)
    for deg in (90, 30, 150):
        a = math.radians(deg)
        ca, sa = math.cos(a), math.sin(a)
        px, py = -sa, ca
        pts = [
            (cx + ca * bar_l + px * bar_w * 0.5, cy + sa * bar_l + py * bar_w * 0.5),
            (cx + ca * bar_l - px * bar_w * 0.5, cy + sa * bar_l - py * bar_w * 0.5),
            (cx - ca * bar_l - px * bar_w * 0.5, cy - sa * bar_l - py * bar_w * 0.5),
            (cx - ca * bar_l + px * bar_w * 0.5, cy - sa * bar_l + py * bar_w * 0.5),
        ]
        dr.polygon(pts, fill=blue)

    # 3. Белый посох Асклепия в центре
    staff_w = max(3, int(radius * 0.095))
    staff_top = cy - radius * 0.72
    staff_bot = cy + radius * 0.74
    dr.rectangle([cx - staff_w * 0.5, staff_top, cx + staff_w * 0.5, staff_bot], fill=COL_WHITE)
    dr.ellipse([cx - staff_w * 0.85, staff_top - staff_w * 0.8,
                cx + staff_w * 0.85, staff_top + staff_w * 0.8], fill=COL_WHITE)

    # 4. Белая змея, обвивающая посох синусоидой
    snake_pts = []
    n_pts = 48
    for i in range(n_pts):
        t = i / (n_pts - 1)
        sy = (cy + radius * 0.62) - t * (radius * 1.18)
        amp = radius * (0.20 * math.sin(t * math.pi) + 0.05)
        sx = cx + amp * math.sin(t * 2.5 * math.pi + 0.3)
        snake_pts.append((sx, sy))
    sw = max(3, int(radius * 0.085))
    dr.line(snake_pts, fill=COL_WHITE, width=sw, joint="curve")
    # Голова змеи наверху
    hx, hy = snake_pts[-1]
    hr = radius * 0.075
    dr.ellipse([hx - hr * 1.3, hy - hr * 0.85, hx + hr * 1.3, hy + hr * 0.85], fill=COL_WHITE)


def _draw_chevrons(dr, x0, y0, x1, y1, stripe_w, slope_sign=1, col1=COL_RED, col2=COL_WHITE):
    """Заполняет прямоугольник контрастными диагональными полосами Warnmarkierung."""
    w = x1 - x0
    h = y1 - y0
    # Рисуем на временном слое и вставляем с обрезкой
    tmp = Image.new("RGB", (int(w), int(h)), col2)
    tdr = ImageDraw.Draw(tmp)
    period = stripe_w * 2
    span = int(w + h + period * 2)
    for k in range(-span, span, period):
        if slope_sign > 0:
            # Поднимается вправо-вверх (/)
            pts = [
                (k, h),
                (k + stripe_w, h),
                (k + stripe_w + h, 0),
                (k + h, 0),
            ]
        else:
            # Поднимается влево-вверх (\)
            pts = [
                (k, 0),
                (k + stripe_w, 0),
                (k + stripe_w + h, h),
                (k + h, h),
            ]
        tdr.polygon(pts, fill=col1)
    dr._image.paste(tmp, (int(x0), int(y0)))


def gen_side_liveries():
    """
    Генерирует боковые панели Kofferaufbau:
    - livery_side_left.png  (левый борт -X: u=0 спереди +Y, u=1 сзади -Y)
    - livery_side_right.png (правый борт +X: u=0 сзади -Y, u=1 спереди +Y)
    - livery_side_door_right.png (правая боковая дверь пациента на +X)
    Высота панели на кузове: Z от 0.620 до 2.615 (высота ~1.995 м), длина Y от -2.84 до +0.47 (3.31 м).
    Сигнально-красная поясная полоса: Z от 0.86 до 1.24 (v от 0.12 до 0.31 -> в PIL y от 0.69*H до 0.88*H).
    """
    W, H = 2048, 1240

    def build_panel(is_left):
        img = Image.new("RGB", (W, H), COL_WHITE)
        dr = ImageDraw.Draw(img)

        # 1. Верхняя узкая сигнально-красная полоса под кромкой крыши (Z ~ 2.47..2.54)
        dr.rectangle([0, int(H * 0.035), W, int(H * 0.072)], fill=COL_RED)

        # 2. Широкая фирменная флуоресцентно-красная поясная полоса (Z ~ 0.86..1.25)
        y_band_top = int(H * 0.685)
        y_band_bot = int(H * 0.880)
        dr.rectangle([0, y_band_top, W, y_band_bot], fill=COL_RED)
        # Тонкая белая + красная динамическая полоска чуть выше основной
        dr.rectangle([0, y_band_top - 22, W, y_band_top - 8], fill=COL_RED)
        # Нижняя тонкая тёмно-синяя кайма под красной полосой
        dr.rectangle([0, y_band_bot + 10, W, y_band_bot + 20], fill=COL_NAVY)

        # Координаты элементов зависят от борта, чтобы спереди была эмблема/RETTUNGSDIENST, а сзади крупное 112
        if is_left:
            # Левый борт: x=0 СПЕРЕДИ (+Y), x=W СЗАДИ (-Y)
            # Слева (спереди) — синий Star of Life; по центру — RETTUNGSDIENST; справа (сзади) — крупное 112!
            cx_star  = int(W * 0.165)
            cx_title = int(W * 0.565)
            cx_112   = int(W * 0.840)
            cx_sub   = int(W * 0.530)
            # Диагональный «пульс» / косой срез красной полосы сзади
            dr.polygon([(int(W * 0.91), y_band_top), (int(W * 0.945), y_band_top),
                        (int(W * 0.925), y_band_bot), (int(W * 0.89), y_band_bot)], fill=COL_WHITE)
            dr.polygon([(int(W * 0.955), y_band_top), (int(W * 0.978), y_band_top),
                        (int(W * 0.958), y_band_bot), (int(W * 0.935), y_band_bot)], fill=COL_WHITE)
        else:
            # Правый борт: x=0 СЗАДИ (-Y), x=W СПЕРЕДИ (+Y)
            # Боковая дверь занимает правую часть x ~ 0.67..0.94 (отдельный меш, но на основном листе чистый фон)
            cx_112   = int(W * 0.160)
            cx_star  = int(W * 0.445)
            cx_title = int(W * 0.370)
            cx_sub   = int(W * 0.370)
            dr.polygon([(int(W * 0.055), y_band_top), (int(W * 0.090), y_band_top),
                        (int(W * 0.110), y_band_bot), (int(W * 0.075), y_band_bot)], fill=COL_WHITE)
            dr.polygon([(int(W * 0.022), y_band_top), (int(W * 0.045), y_band_top),
                        (int(W * 0.065), y_band_bot), (int(W * 0.042), y_band_bot)], fill=COL_WHITE)

        if is_left:
            # Левый борт — панорамная классическая немецкая композиция
            _draw_star_of_life(dr, cx_star, int(H * 0.385), radius=int(H * 0.215), outline_white=True)

            # Крупная чёткая надпись RETTUNGSDIENST наверху
            _draw_centered_text(dr, cx_title, int(H * 0.235), "RETTUNGSDIENST",
                                _font(118, "black"), fill=COL_RED, stroke_w=2, stroke_fill=COL_RED_DARK)
            # Подзаголовок на тонкой плашке
            _draw_centered_text(dr, cx_sub, int(H * 0.415), "NOTFALLRETTUNG · NOTRUF",
                                _font(44, "bold"), fill=COL_NAVY)
            # Огромный номер 112 справа (сзади)
            _draw_centered_text(dr, cx_112, int(H * 0.475), "112",
                                _font(195, "black"), fill=COL_RED, stroke_w=4, stroke_fill=COL_WHITE)
            # Белая надпись внутри красной поясной полосы
            _draw_centered_text(dr, int(W * 0.46), int((y_band_top + y_band_bot) * 0.5),
                                "RETTUNGSDIENST   ·   NOTRUF 112",
                                _font(66, "black"), fill=COL_WHITE)
        else:
            # Правый борт (область позади боковой двери: x = 0..0.67)
            _draw_centered_text(dr, int(W * 0.34), int(H * 0.235), "RETTUNGSDIENST",
                                _font(104, "black"), fill=COL_RED, stroke_w=2, stroke_fill=COL_RED_DARK)
            _draw_centered_text(dr, int(W * 0.175), int(H * 0.475), "112",
                                _font(185, "black"), fill=COL_RED, stroke_w=4, stroke_fill=COL_WHITE)
            _draw_star_of_life(dr, int(W * 0.485), int(H * 0.455), radius=int(H * 0.175), outline_white=True)
            _draw_centered_text(dr, int(W * 0.36), int((y_band_top + y_band_bot) * 0.5),
                                "NOTRUF 112  ·  RETTUNGSDIENST",
                                _font(56, "black"), fill=COL_WHITE)

        return img

    build_panel(True).save(os.path.join(TEX_DIR, "livery_side_left.png"))
    build_panel(False).save(os.path.join(TEX_DIR, "livery_side_right.png"))

    # Правая боковая дверь пациента (Z от 0.420 до 2.400 -> высота 1.98 м, ширина 0.88 м)
    DW, DH = 768, 1536
    dimg = Image.new("RGB", (DW, DH), COL_WHITE)
    ddr = ImageDraw.Draw(dimg)
    # Красная полоса на том же Z = 0.86..1.25 -> (0.86-0.42)/1.98 = 0.222 .. (1.25-0.42)/1.98 = 0.419 от низа
    # В PIL y от верха: 1.0 - 0.419 = 0.581 .. 1.0 - 0.222 = 0.778
    yb_t = int(DH * 0.581)
    yb_b = int(DH * 0.778)
    ddr.rectangle([0, yb_t, DW, yb_b], fill=COL_RED)
    ddr.rectangle([0, yb_t - 24, DW, yb_t - 10], fill=COL_RED)
    ddr.rectangle([0, yb_b + 10, DW, yb_b + 22], fill=COL_NAVY)
    _draw_centered_text(ddr, DW // 2, int((yb_t + yb_b) * 0.5), "112",
                        _font(126, "black"), fill=COL_WHITE)
    _draw_centered_text(ddr, DW // 2, int(DH * 0.515), "NOTRUF",
                        _font(62, "black"), fill=COL_NAVY)
    dimg.save(os.path.join(TEX_DIR, "livery_side_door_right.png"))


def gen_front_alcove_and_hood():
    """Текстура переднего алькова «NOTRUF 112» и прозрачная деколь капота."""
    # 1. Альков NOTRUF 112
    W, H = 1536, 384
    img = Image.new("RGB", (W, H), COL_WHITE)
    dr = ImageDraw.Draw(img)
    dr.rectangle([0, 0, W, 22], fill=COL_RED)
    dr.rectangle([0, H - 26, W, H], fill=COL_RED)
    _draw_star_of_life(dr, 175, H // 2, radius=112, outline_white=True)
    _draw_star_of_life(dr, W - 175, H // 2, radius=112, outline_white=True)
    _draw_centered_text(dr, W // 2, H // 2 - 4, "NOTRUF 112",
                        _font(152, "black"), fill=COL_RED, stroke_w=3, stroke_fill=COL_NAVY)
    img.save(os.path.join(TEX_DIR, "alcove_notruf_112.png"))

    # 2. Деколь капота (прозрачный фон RGBA)
    HW, HH = 1024, 512
    himg = Image.new("RGBA", (HW, HH), (255, 255, 255, 0))
    hdr = ImageDraw.Draw(himg)
    _draw_star_of_life(hdr, HW // 2, 185, radius=138, outline_white=True)
    _draw_centered_text(hdr, HW // 2, 412, "RETTUNGSDIENST 112",
                        _font(76, "black"), fill=COL_RED + (255,),
                        stroke_w=3, stroke_fill=COL_WHITE + (255,))
    himg.save(os.path.join(TEX_DIR, "hood_star_rettung.png"))


def gen_rear_liveries():
    """
    Текстуры задних распашных дверей (RearDoor_L, RearDoor_R), верхней задней балки
    и угловых стоек с контрастной красно-белой диагональной маркировкой Warnmarkierung.
    """
    W, H = 1024, 1792

    # --- Левая задняя дверь (RearDoor_L) ---
    img_l = Image.new("RGB", (W, H), COL_WHITE)
    dr_l = ImageDraw.Draw(img_l)
    # Нижняя зона: красно-белый диагональный шеврон (поднимается к центру вправо-вверх: /)
    _draw_chevrons(dr_l, 0, int(H * 0.66), W, H, stripe_w=86, slope_sign=1)
    # Белая окантовка-разделитель над шевроном
    dr_l.rectangle([0, int(H * 0.640), W, int(H * 0.665)], fill=COL_NAVY)
    # Средняя зона (под задним окном двери, окно занимает y = 0.08..0.41): Star of Life + NOTRUF
    _draw_star_of_life(dr_l, int(W * 0.32), int(H * 0.535), radius=148, outline_white=True)
    _draw_centered_text(dr_l, int(W * 0.72), int(H * 0.505), "NOTRUF",
                        _font(86, "black"), fill=COL_NAVY)
    _draw_centered_text(dr_l, int(W * 0.72), int(H * 0.578), "RTW",
                        _font(62, "bold"), fill=COL_RED)
    img_l.save(os.path.join(TEX_DIR, "rear_door_left.png"))

    # --- Правая задняя дверь (RearDoor_R) ---
    img_r = Image.new("RGB", (W, H), COL_WHITE)
    dr_r = ImageDraw.Draw(img_r)
    # Нижняя зона: симметричный шеврон (поднимается к центру влево-вверх: \)
    _draw_chevrons(dr_r, 0, int(H * 0.66), W, H, stripe_w=86, slope_sign=-1)
    dr_r.rectangle([0, int(H * 0.640), W, int(H * 0.665)], fill=COL_NAVY)
    # Крупный номер 112 на средней зоне правой двери
    _draw_centered_text(dr_r, int(W * 0.50), int(H * 0.525), "112",
                        _font(260, "black"), fill=COL_RED, stroke_w=4, stroke_fill=COL_NAVY)
    img_r.save(os.path.join(TEX_DIR, "rear_door_right.png"))

    # --- Верхняя задняя перемычка над дверями ---
    HW, HH = 1536, 256
    hdr_img = Image.new("RGB", (HW, HH), COL_RED)
    hdr_dr = ImageDraw.Draw(hdr_img)
    hdr_dr.rectangle([0, 0, HW, 16], fill=COL_WHITE)
    hdr_dr.rectangle([0, HH - 16, HW, HH], fill=COL_WHITE)
    _draw_centered_text(hdr_dr, HW // 2, HH // 2, "RETTUNGSDIENST  112",
                        _font(112, "black"), fill=COL_WHITE)
    hdr_img.save(os.path.join(TEX_DIR, "rear_header_text.png"))

    # --- Левая и правая вертикальные угловые стойки (Warnmarkierung DIN 30710) ---
    CW, CH = 384, 1792
    for fname, sgn in [("rear_corner_chevron_L.png", 1), ("rear_corner_chevron_R.png", -1)]:
        cimg = Image.new("RGB", (CW, CH), COL_WHITE)
        cdr = ImageDraw.Draw(cimg)
        _draw_chevrons(cdr, 0, 0, CW, CH, stripe_w=78, slope_sign=sgn)
        cimg.save(os.path.join(TEX_DIR, fname))


def gen_german_license_plate():
    """Немецкий номерной знак K RD 112 (Köln Rettungsdienst, конец 1990-х) + карта тиснения."""
    W, H = 1024, 224
    img = Image.new("RGB", (W, H), (242, 244, 246))
    dr = ImageDraw.Draw(img)
    bump = Image.new("L", (W, H), 120)
    bdr = ImageDraw.Draw(bump)

    # Чёрная штампованная рамка
    dr.rounded_rectangle([6, 6, W - 6, H - 6], radius=16, outline=(18, 20, 22), width=10)
    bdr.rounded_rectangle([6, 6, W - 6, H - 6], radius=16, outline=230, width=10)

    # Синяя евро-полоса D (введена в Германии в 1994 г.)
    dr.rectangle([14, 14, 108, H - 14], fill=(12, 52, 148))
    # 12 жёлтых звёзд Евросоюза
    for k in range(12):
        a = 2.0 * math.pi * k / 12.0
        sx = 61 + 26 * math.cos(a)
        sy = 70 + 26 * math.sin(a)
        dr.ellipse([sx - 3.5, sy - 3.5, sx + 3.5, sy + 3.5], fill=(246, 212, 24))
    _draw_centered_text(dr, 61, 166, "D", _font(66, "bold"), fill=(245, 247, 250))

    # Буквы K  RD 112
    f_pl = _font(150, "condensed")
    _draw_centered_text(dr, 198, H // 2 + 2, "K", f_pl, fill=(16, 18, 20))
    _draw_centered_text(bdr, 198, H // 2 + 2, "K", f_pl, fill=240)

    # Наклейки AU (шестиугольник сверху) и герб земли NRW / TÜV снизу
    # Верхняя: AU 99
    dr.regular_polygon((310, 68, 24), n_sides=6, fill=(230, 175, 45), outline=(40, 40, 40))
    dr.ellipse([296, 54, 324, 82], fill=(240, 240, 235))
    # Нижняя: герб Кёльна/NRW
    dr.ellipse([284, 122, 336, 174], fill=(210, 32, 28), outline=(30, 30, 30), width=3)
    dr.rectangle([294, 144, 326, 168], fill=(242, 242, 242))

    _draw_centered_text(dr, 668, H // 2 + 2, "RD 112", f_pl, fill=(16, 18, 20))
    _draw_centered_text(bdr, 668, H // 2 + 2, "RD 112", f_pl, fill=240)

    img.save(os.path.join(TEX_DIR, "license_plate_rtw.png"))
    bump.filter(ImageFilter.GaussianBlur(1.5)).save(os.path.join(TEX_DIR, "license_plate_rtw_bump.png"))


def gen_cab_cluster_and_radio():
    """Приборная панель VDO 1998 (0..180 км/ч) и консоль радиостанции BOS + спецсигналов."""
    # 1. Приборная панель VDO
    W, H = 1536, 512
    img = Image.new("RGB", (W, H), (14, 16, 18))
    dr = ImageDraw.Draw(img)
    dr.rounded_rectangle([12, 12, W - 12, H - 12], radius=28, fill=(18, 20, 24), outline=(54, 58, 66), width=4)

    amber = (248, 176, 62)
    red_c = (238, 42, 28)
    white_c = (232, 236, 240)

    # Левый циферблат — Тахометр (0..50 x100)
    cx1, cy1, r1 = 360, 275, 195
    dr.ellipse([cx1 - r1, cy1 - r1, cx1 + r1, cy1 + r1], fill=(10, 12, 14), outline=(72, 76, 82), width=6)
    for i in range(51):
        ang = math.radians(135 + (i / 50.0) * 270)
        col = red_c if i >= 42 else amber
        ro = r1 - 14
        ri = ro - (22 if i % 10 == 0 else (14 if i % 5 == 0 else 8))
        dr.line([cx1 + ri * math.cos(ang), cy1 + ri * math.sin(ang),
                 cx1 + ro * math.cos(ang), cy1 + ro * math.sin(ang)], fill=col, width=4 if i % 10 == 0 else 2)
        if i % 10 == 0:
            _draw_centered_text(dr, cx1 + (r1 - 56) * math.cos(ang), cy1 + (r1 - 56) * math.sin(ang),
                                str(i // 10), _font(32, "bold"), fill=col)
    # Стрелка на холостых 800 об/мин
    ang_n = math.radians(135 + (8 / 50.0) * 270)
    dr.line([cx1, cy1, cx1 + (r1 - 36) * math.cos(ang_n), cy1 + (r1 - 36) * math.sin(ang_n)], fill=red_c, width=7)
    dr.ellipse([cx1 - 18, cy1 - 18, cx1 + 18, cy1 + 18], fill=(42, 44, 48))

    # Правый циферблат — Спидометр (0..180 км/ч)
    cx2, cy2, r2 = 1176, 275, 195
    dr.ellipse([cx2 - r2, cy2 - r2, cx2 + r2, cy2 + r2], fill=(10, 12, 14), outline=(72, 76, 82), width=6)
    for v in range(0, 185, 5):
        ang = math.radians(135 + (v / 180.0) * 270)
        ro = r2 - 14
        ri = ro - (22 if v % 20 == 0 else (14 if v % 10 == 0 else 8))
        dr.line([cx2 + ri * math.cos(ang), cy2 + ri * math.sin(ang),
                 cx2 + ro * math.cos(ang), cy2 + ro * math.sin(ang)], fill=white_c, width=4 if v % 20 == 0 else 2)
        if v % 20 == 0:
            _draw_centered_text(dr, cx2 + (r2 - 58) * math.cos(ang), cy2 + (r2 - 58) * math.sin(ang),
                                str(v), _font(28, "bold"), fill=white_c)
    ang_s = math.radians(135)
    dr.line([cx2, cy2, cx2 + (r2 - 36) * math.cos(ang_s), cy2 + (r2 - 36) * math.sin(ang_s)], fill=red_c, width=7)
    dr.ellipse([cx2 - 18, cy2 - 18, cx2 + 18, cy2 + 18], fill=(42, 44, 48))
    dr.rounded_rectangle([cx2 - 72, cy2 + 95, cx2 + 72, cy2 + 140], radius=5, fill=(46, 32, 12), outline=amber, width=2)
    _draw_centered_text(dr, cx2, cy2 + 118, "084216", _font(26, "bold"), fill=(255, 205, 95))

    # Центр: контрольные лампы + индикатор Blaulicht (синий) + топливо/температура
    dr.rounded_rectangle([610, 62, 926, 205], radius=12, fill=(10, 12, 15), outline=(64, 68, 76), width=3)
    _draw_centered_text(dr, 768, 96, "DIESEL · 12V · RTW", _font(24, "bold"), fill=amber)
    # Иконки индикаторов
    icons = [
        (658, 158, (30, 125, 255), "BL"),
        (732, 158, (40, 215, 85),  "<->"),
        (806, 158, (245, 185, 30), "ABS"),
        (880, 158, (235, 45, 35),  "(!)"),
    ]
    for ix, iy, ic, lb in icons:
        dr.rounded_rectangle([ix - 28, iy - 22, ix + 28, iy + 22], radius=6, fill=ic)
        _draw_centered_text(dr, ix, iy, lb, _font(20, "bold"), fill=(255, 255, 255))

    # Полоски топлива и температуры
    dr.text((626, 260), "TANK 1/1", fill=amber, font=_font(24, "bold"))
    dr.rectangle([626, 294, 910, 320], fill=(32, 35, 40), outline=(90, 95, 102), width=2)
    dr.rectangle([630, 298, 865, 316], fill=amber)
    dr.text((626, 352), "TEMP 88°C", fill=amber, font=_font(24, "bold"))
    dr.rectangle([626, 386, 910, 412], fill=(32, 35, 40), outline=(90, 95, 102), width=2)
    dr.rectangle([630, 390, 770, 408], fill=(64, 210, 110))
    img.save(os.path.join(TEX_DIR, "cab_cluster_vdo.png"))

    # 2. Пульт BOS-радиостанции и управления спецсигналами
    RW, RH = 1024, 512
    rimg = Image.new("RGB", (RW, RH), (22, 24, 28))
    rdr = ImageDraw.Draw(rimg)
    rdr.rounded_rectangle([14, 14, RW - 14, 232], radius=12, fill=(28, 31, 36), outline=(72, 76, 84), width=3)
    rdr.text((38, 28), "BOS 4m FUNK · FUG 8b-1", fill=(185, 195, 208), font=_font(28, "bold"))
    rdr.rounded_rectangle([38, 72, 470, 198], radius=8, fill=(14, 48, 28), outline=(58, 172, 92), width=3)
    _draw_centered_text(rdr, 254, 116, "KANAL 472 G/U", _font(44, "bold"), fill=(120, 255, 165))
    _draw_centered_text(rdr, 254, 170, "STATUS 3 · EINSATZ", _font(28, "bold"), fill=(255, 220, 85))
    # Клавиши FMS 0..9
    for idx in range(10):
        bx = 505 + (idx % 5) * 96
        by = 74 + (idx // 5) * 66
        rdr.rounded_rectangle([bx, by, bx + 82, by + 54], radius=6, fill=(48, 52, 60), outline=(110, 116, 128), width=2)
        _draw_centered_text(rdr, bx + 41, by + 27, str(idx), _font(30, "bold"), fill=(235, 240, 245))

    # Нижняя панель: тумблеры спецсигналов Sondersignal
    rdr.rounded_rectangle([14, 254, RW - 14, RH - 14], radius=12, fill=(26, 28, 32), outline=(72, 76, 84), width=3)
    rdr.text((38, 266), "SONDERSIGNAL · HÄNSCH / MARTINSHORN", fill=(195, 202, 212), font=_font(24, "bold"))
    btns = [
        ("BLAULICHT",  (24, 110, 250)),
        ("STADTHORN",  (228, 48, 30)),
        ("LANDHORN",   (228, 48, 30)),
        ("FRONTBLITZ", (24, 110, 250)),
        ("HECKWARN",   (242, 168, 20)),
        ("UMFELD",     (225, 232, 240)),
    ]
    for i, (lbl, col) in enumerate(btns):
        bx = 34 + i * 160
        by = 315
        rdr.rounded_rectangle([bx, by, bx + 144, by + 158], radius=10, fill=col, outline=(245, 248, 252), width=3)
        txt_col = (20, 24, 30) if col[0] > 200 and col[1] > 150 else (255, 255, 255)
        _draw_centered_text(rdr, bx + 72, by + 80, lbl, _font(20, "bold"), fill=txt_col)
    rimg.save(os.path.join(TEX_DIR, "cab_siren_radio.png"))


def gen_ecg_defib_screen():
    """Реалистичный экран медицинского монитора ЭКГ / дефибриллятора (Corpuls / Lifepak)."""
    W, H = 1024, 768
    img = Image.new("RGB", (W, H), (8, 12, 18))
    dr = ImageDraw.Draw(img)

    # Тонкая медицинская координатная сетка
    for gx in range(32, W - 260, 32):
        dr.line([gx, 64, gx, H - 86], fill=(16, 28, 38), width=1)
    for gy in range(64, H - 86, 32):
        dr.line([20, gy, W - 260, gy], fill=(16, 28, 38), width=1)

    # Верхняя статусная строка
    dr.rectangle([0, 0, W, 56], fill=(18, 32, 52))
    dr.text((22, 12), "CORPULS / RTW-112   EKG II · 25 mm/s", fill=(215, 235, 255), font=_font(28, "bold"))
    dr.rounded_rectangle([W - 260, 8, W - 18, 48], radius=6, fill=(210, 34, 24))
    _draw_centered_text(dr, W - 139, 28, "DEFIB 200J", _font(24, "bold"), fill=(255, 255, 255))

    # 1. Зелёная кривая ЭКГ (QRS-комплексы!)
    pts_ecg = []
    for x in range(28, W - 270, 2):
        u = ((x - 28) % 165) / 165.0
        y0 = 185.0
        val = 0.0
        if 0.14 < u < 0.24:     # зубец P
            val = -16.0 * math.sin((u - 0.14) / 0.10 * math.pi)
        elif 0.30 < u < 0.34:   # зубец Q
            val = 18.0 * math.sin((u - 0.30) / 0.04 * math.pi)
        elif 0.34 <= u < 0.40:  # острый пик R!
            val = -102.0 * math.sin((u - 0.34) / 0.06 * math.pi)
        elif 0.40 <= u < 0.45:  # зубец S
            val = 30.0 * math.sin((u - 0.40) / 0.05 * math.pi)
        elif 0.56 < u < 0.74:   # зубец T
            val = -26.0 * math.sin((u - 0.56) / 0.18 * math.pi)
        pts_ecg.append((x, y0 + val))
    dr.line(pts_ecg, fill=(38, 255, 112), width=5)

    # 2. Голубая плетизмограмма SpO2
    pts_spo2 = []
    for x in range(28, W - 270, 3):
        u = ((x - 28) % 165) / 165.0
        y0 = 372.0
        val = -44.0 * math.exp(-((u - 0.38) / 0.13) ** 2) - 18.0 * math.exp(-((u - 0.58) / 0.15) ** 2)
        pts_spo2.append((x, y0 + val))
    dr.line(pts_spo2, fill=(45, 224, 255), width=5)

    # 3. Жёлтая капнограмма CO2
    pts_co2 = []
    for x in range(28, W - 270, 3):
        u = ((x - 28) % 240) / 240.0
        y0 = 568.0
        val = -56.0 if 0.18 < u < 0.62 else 0.0
        if 0.12 < u <= 0.18:
            val = -56.0 * (u - 0.12) / 0.06
        elif 0.62 <= u < 0.70:
            val = -56.0 * (1.0 - (u - 0.62) / 0.08)
        pts_co2.append((x, y0 + val))
    dr.line(pts_co2, fill=(255, 222, 48), width=4)

    # Правая колонка цифр (HR, SpO2, NIBP)
    dr.line([W - 255, 58, W - 255, H - 82], fill=(42, 62, 84), width=3)
    dr.text((W - 235, 76),  "HF  1/min", fill=(38, 255, 112), font=_font(26, "bold"))
    dr.text((W - 235, 108), "78",        fill=(38, 255, 112), font=_font(112, "black"))

    dr.text((W - 235, 266), "SpO2  %",   fill=(45, 224, 255), font=_font(26, "bold"))
    dr.text((W - 235, 298), "99",        fill=(45, 224, 255), font=_font(104, "black"))

    dr.text((W - 235, 444), "NIBP mmHg", fill=(255, 222, 48), font=_font(24, "bold"))
    dr.text((W - 235, 480), "124/78",    fill=(255, 222, 48), font=_font(54, "black"))
    dr.text((W - 235, 558), "etCO2  38", fill=(240, 245, 250), font=_font(32, "bold"))

    # Нижние функциональные кнопки
    dr.rectangle([0, H - 78, W, H], fill=(16, 26, 38))
    keys = ["SYNC", "ANALYSE", "NIBP", "12-KANAL", "ALARM", "DRUCK"]
    for i, k in enumerate(keys):
        kx = 18 + i * 166
        dr.rounded_rectangle([kx, H - 66, kx + 152, H - 14], radius=8,
                             fill=(34, 52, 74), outline=(92, 134, 178), width=2)
        _draw_centered_text(dr, kx + 76, H - 40, k, _font(22, "bold"), fill=(230, 242, 255))

    img.save(os.path.join(TEX_DIR, "ecg_defib_screen.png"))


def gen_technical_bumps():
    """Карты рельефа для рифлёного стекла фар, призм фонарей, тормозных дисков и рифлёной ступени."""
    # 1. Рифлёное стекло фары (вертикальные линзы Френеля)
    W, H = 512, 256
    x = np.linspace(0, 32 * math.pi, W)
    y = np.linspace(0, 8 * math.pi, H)
    X, Y = np.meshgrid(x, y)
    flute = 128 + 90 * np.sin(X) + 25 * np.sin(Y)
    Image.fromarray(np.clip(flute, 0, 255).astype(np.uint8), mode="L").save(
        os.path.join(TEX_DIR, "headlight_flute_bump.png")
    )

    # 2. Призмы задних фонарей и синих маяков
    prism = 128 + 62 * np.sin(X * 1.4) * np.sin(Y * 3.0)
    Image.fromarray(np.clip(prism, 0, 255).astype(np.uint8), mode="L").save(
        os.path.join(TEX_DIR, "taillight_prism_bump.png")
    )

    # 3. Рифлёный алюминий (квинтет / чечевица) для задней откидной ступени
    DW = 512
    u = np.linspace(0, 12.0, DW)
    U, V = np.meshgrid(u, u)
    cell_u = U % 1.0 - 0.5
    cell_v = V % 1.0 - 0.5
    checker = ((np.floor(U) + np.floor(V)) % 2) == 0
    # Чередующиеся вертикальные и горизонтальные ромбические выступы
    d1 = np.exp(-((cell_u / 0.11) ** 2 + (cell_v / 0.34) ** 2))
    d2 = np.exp(-((cell_u / 0.34) ** 2 + (cell_v / 0.11) ** 2))
    dp = np.where(checker, d1, d2)
    dp_img = (95 + 150 * dp).clip(0, 255).astype(np.uint8)
    Image.fromarray(dp_img, mode="L").save(os.path.join(TEX_DIR, "diamond_plate_bump.png"))

    # 4. Тормозной диск с концентрической проточкой
    BW = 512
    yy, xx = np.mgrid[-1:1:complex(BW), -1:1:complex(BW)]
    rr = np.sqrt(xx * xx + yy * yy)
    ang = np.arctan2(yy, xx)
    grooves = 0.72 + 0.10 * np.sin(rr * 190.0) + 0.04 * np.cos(ang * 2.0)
    grooves = np.where(rr < 0.42, 0.35, grooves)
    rgb = np.stack([grooves * 195, grooves * 200, grooves * 206], axis=-1).clip(0, 255).astype(np.uint8)
    Image.fromarray(rgb, mode="RGB").save(os.path.join(TEX_DIR, "brake_rotor_tex.png"))


def main():
    os.makedirs(TEX_DIR, exist_ok=True)
    gen_side_liveries()
    gen_front_alcove_and_hood()
    gen_rear_liveries()
    gen_german_license_plate()
    gen_cab_cluster_and_radio()
    gen_ecg_defib_screen()
    gen_technical_bumps()
    files = sorted(os.listdir(TEX_DIR))
    print(f"[TEXTURES] Generated {len(files)} PIL textures in {TEX_DIR}:")
    for f in files:
        print(f"  - {f}")


if __name__ == "__main__":
    main()
