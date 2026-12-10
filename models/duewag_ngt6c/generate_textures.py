# -*- coding: utf-8 -*-
"""
Генератор процедурных текстур (PIL + NumPy) для 3-секционного низкопольного трамвая
DUEWAG NGT 6C (1996) в нейтральной собственной ливрее DriveSim Transit (номер 451).

Строго БЕЗ сторонних операторов (никаких KVG, NVV, рекламы и чужих логотипов!).
"""

import math
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from specs import TEX_DIR


def _font(size, bold=False, style="default"):
    if style == "mono":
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


def _apply_led_dot_matrix(img, pitch=8):
    """Накладывает реалистичную решётку светодиодной матрицы (LED-пиксели на чёрной подложке)."""
    arr = np.array(img, dtype=np.float32)
    h, w, _ = arr.shape
    yy, xx = np.mgrid[0:h, 0:w]
    dy = ((yy % pitch) - pitch * 0.5) / (pitch * 0.5)
    dx = ((xx % pitch) - pitch * 0.5) / (pitch * 0.5)
    r2 = dx * dx + dy * dy
    dot = np.clip(1.35 - r2 * 1.15, 0.08, 1.0)
    # Янтарное свечение активных диодов + тёмная сетка матрицы
    active = (arr.mean(axis=2) > 25.0).astype(np.float32)
    mask = dot * active + (1.0 - active) * 0.25
    out = np.clip(arr * mask[:, :, None], 0, 255).astype(np.uint8)
    return Image.fromarray(out, mode="RGB")


def gen_led_front():
    """Переднее и заднее оранжевое LED-табло: '8  DriveSim Transit · Zentrum'."""
    W, H = 1280, 384
    img = Image.new("RGB", (W, H), (8, 8, 10))
    dr = ImageDraw.Draw(img)
    dr.rectangle([8, 8, W - 8, H - 8], fill=(12, 10, 8), outline=(40, 34, 24), width=4)

    amber_hi = (255, 168, 18)
    amber_lo = (242, 138, 14)

    # Крупная цифра маршрута 8 слева (как на фото NGT 6C!)
    f_num = _font(278, bold=True)
    dr.text((54, 28), "8", fill=amber_hi, font=f_num)
    # Вертикальный тонкий разделитель
    dr.rectangle([282, 46, 290, H - 46], fill=(95, 58, 10))

    # Две строки назначения справа (идеально вписаны в рамку с запасом)
    f_top = _font(86, bold=True)
    f_bot = _font(92, bold=True)
    dr.text((322, 68), "DriveSim Transit", fill=amber_hi, font=f_top)
    dr.text((322, 208), "Zentrum", fill=amber_lo, font=f_bot)

    img = _apply_led_dot_matrix(img, pitch=7)
    img.save(os.path.join(TEX_DIR, "led_front_8.png"))


def gen_led_side():
    """Боковое янтарное LED-табло для секций A, B, C: '8  Zentrum'."""
    W, H = 640, 192
    img = Image.new("RGB", (W, H), (8, 8, 10))
    dr = ImageDraw.Draw(img)
    dr.rectangle([6, 6, W - 6, H - 6], fill=(12, 10, 8), outline=(38, 32, 22), width=3)
    dr.text((28, 16), "8", fill=(255, 168, 18), font=_font(144, bold=True))
    dr.text((168, 44), "Zentrum", fill=(248, 146, 16), font=_font(92, bold=True))
    img = _apply_led_dot_matrix(img, pitch=6)
    img.save(os.path.join(TEX_DIR, "led_side_8.png"))


def gen_livery_decal():
    """Прозрачная (RGBA) фирменная бортовая надпись 'DriveSim.org · DriveSim Transit'."""
    W, H = 1840, 240
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dr = ImageDraw.Draw(img)

    # Стильный геометрический фирменный значок DriveSim (две наклонные полосы, нейтральный)
    dr.polygon([(52, 180), (108, 56), (150, 56), (94, 180)], fill=(14, 58, 128, 255))
    dr.polygon([(124, 180), (180, 56), (218, 56), (162, 180)], fill=(30, 152, 224, 255))

    f_main = _font(82, bold=True)
    f_sub = _font(78, bold=False)
    dr.text((254, 72), "DriveSim.org", fill=(14, 58, 128, 255), font=f_main)
    dr.text((882, 74), "·  DriveSim Transit", fill=(28, 128, 196, 255), font=f_sub)
    img.save(os.path.join(TEX_DIR, "livery_drivesim_decal.png"))


def gen_fleet_numbers():
    """Генерирует чёткие белые бортовые номера 451, 451A, 451B на прозрачном фоне."""
    for fname, txt in [
        ("fleet_num_451.png", "451"),
        ("fleet_num_451A.png", "451A"),
        ("fleet_num_451B.png", "451B"),
    ]:
        W, H = 440, 180
        img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dr = ImageDraw.Draw(img)
        f = _font(124, bold=True)
        bb = dr.textbbox((0, 0), txt, font=f)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        dr.text(((W - tw) * 0.5, (H - th) * 0.42), txt, fill=(244, 248, 254, 255), font=f)
        img.save(os.path.join(TEX_DIR, fname))


def gen_cab_cluster():
    """Приборная панель трамвая DUEWAG NGT 6C (1996):
    центр: спидометр 0..80 km/h (цифровой одометр 184 451);
    слева: амперметр тяги/тормоза -400..+600 A и вольтметр 600V DC;
    справа: давление тормозов 0..10 bar и мнемосхема состояния 4 дверей + пантограф.
    """
    W, H = 2048, 768
    img = Image.new("RGB", (W, H), (18, 21, 26))
    dr = ImageDraw.Draw(img)
    dr.rounded_rectangle([14, 14, W - 14, H - 14], radius=34, fill=(24, 27, 33), outline=(66, 72, 84), width=5)

    col_w = (234, 238, 245)
    col_g = (56, 210, 108)
    col_amb = (252, 168, 28)
    col_red = (236, 44, 34)
    col_cyan = (48, 178, 240)

    # 1. ЦЕНТРАЛЬНЫЙ СПИДОМЕТР 0..80 km/h (главный прибор трамвая NGT 6C!)
    cx, cy, r = 1024, 396, 286
    dr.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(10, 12, 16), outline=(88, 94, 106), width=9)
    # Цветовые дуги (зеленая до 50, оранжевая 50..70, красная 70..80)
    dr.arc([cx - r + 24, cy - r + 24, cx + r - 24, cy + r - 24], start=135, end=135 + (50 / 80) * 270, fill=(36, 130, 80), width=12)
    dr.arc([cx - r + 24, cy - r + 24, cx + r - 24, cy + r - 24], start=135 + (50 / 80) * 270, end=135 + (70 / 80) * 270, fill=col_amb, width=12)
    dr.arc([cx - r + 24, cy - r + 24, cx + r - 24, cy + r - 24], start=135 + (70 / 80) * 270, end=405, fill=col_red, width=14)

    for v in range(0, 82, 2):
        ang = math.radians(135 + (v / 80.0) * 270)
        is_maj = (v % 10 == 0)
        is_mid = (v % 5 == 0)
        col = col_red if v >= 70 else (col_amb if v == 50 else col_w)
        r_o = r - 18
        r_i = r_o - (34 if is_maj else (20 if is_mid else 11))
        dr.line([cx + r_i * math.cos(ang), cy + r_i * math.sin(ang),
                 cx + r_o * math.cos(ang), cy + r_o * math.sin(ang)], fill=col, width=6 if is_maj else 2)
        if is_maj:
            rt = r - 82
            tx, ty = cx + rt * math.cos(ang), cy + rt * math.sin(ang)
            f = _font(44, bold=True)
            txt = str(v)
            bb = dr.textbbox((0, 0), txt, font=f)
            dr.text((tx - (bb[2] - bb[0]) * 0.5, ty - (bb[3] - bb[1]) * 0.5 - 4), txt, fill=col_w, font=f)

    dr.text((cx - 56, cy - 115), "NGT 6C", fill=col_cyan, font=_font(28, bold=True))
    dr.text((cx - 46, cy + 78), "km/h", fill=(176, 184, 196), font=_font(34, bold=True))
    dr.rounded_rectangle([cx - 108, cy + 132, cx + 108, cy + 198], radius=8, fill=(22, 32, 22), outline=(74, 128, 82), width=3)
    dr.text((cx - 88, cy + 146), "184 451", fill=(252, 186, 54), font=_font(38, style="mono"))
    # Стрелка спидометра (на 0 km/h на стоянке)
    ang0 = math.radians(135)
    dr.line([cx, cy, cx + (r - 58) * math.cos(ang0), cy + (r - 58) * math.sin(ang0)], fill=(255, 76, 28), width=10)
    dr.ellipse([cx - 22, cy - 22, cx + 22, cy + 22], fill=(28, 30, 36), outline=(112, 118, 128), width=4)

    # 2. ЛЕВЫЙ БЛОК: ВОЛЬТМЕТР СЕТИ 600V DC (вверху) + АМПЕРМЕТР ТЯГИ/РЕКУПЕРАЦИИ (внизу)
    def draw_small_dial(dx, dy, rad, title, labels, val_frac, arc_specs):
        dr.ellipse([dx - rad, dy - rad, dx + rad, dy + rad], fill=(10, 12, 16), outline=(80, 86, 98), width=6)
        for a0, a1, c in arc_specs:
            dr.arc([dx - rad + 16, dy - rad + 16, dx + rad - 16, dy + rad - 16], start=a0, end=a1, fill=c, width=10)
        for k in range(11):
            a = math.radians(180 + (k / 10.0) * 180)
            dr.line([dx + (rad - 26) * math.cos(a), dy + (rad - 26) * math.sin(a),
                     dx + (rad - 10) * math.cos(a), dy + (rad - 10) * math.sin(a)], fill=col_w, width=3)
        for frac, txt in labels:
            a = math.radians(180 + frac * 180)
            tx, ty = dx + (rad - 54) * math.cos(a), dy + (rad - 54) * math.sin(a)
            f = _font(24, bold=True)
            bb = dr.textbbox((0, 0), txt, font=f)
            dr.text((tx - (bb[2] - bb[0]) * 0.5, ty - (bb[3] - bb[1]) * 0.5), txt, fill=col_w, font=f)
        f_t = _font(26, bold=True)
        bb = dr.textbbox((0, 0), title, font=f_t)
        dr.text((dx - (bb[2] - bb[0]) * 0.5, dy + 36), title, fill=col_amb, font=f_t)
        a_n = math.radians(180 + val_frac * 180)
        dr.line([dx, dy, dx + (rad - 34) * math.cos(a_n), dy + (rad - 34) * math.sin(a_n)], fill=(252, 78, 28), width=7)
        dr.ellipse([dx - 14, dy - 14, dx + 14, dy + 14], fill=(32, 36, 42), outline=(105, 110, 120), width=3)

    draw_small_dial(365, 224, 152, "NETZ 600V DC", [(0.0, "400"), (0.5, "600"), (1.0, "800")], 0.52,
                    [(180, 225, col_red), (230, 325, col_g), (330, 360, col_red)])
    draw_small_dial(365, 558, 152, "ANTRIEB A", [(0.0, "-400"), (0.4, "0"), (1.0, "+600")], 0.40,
                    [(180, 250, col_cyan), (255, 330, col_g), (332, 360, col_red)])

    # 3. ПРАВЫЙ БЛОК: МНЕМОСХЕМА СОСТОЯНИЯ ДВЕРЕЙ, ПАНТОГРАФА И ИНВЕРТОРА + МАНОМЕТР
    draw_small_dial(1685, 224, 146, "BREMSE BAR", [(0.0, "0"), (0.5, "5"), (1.0, "10")], 0.78,
                    [(180, 235, col_red), (242, 352, col_g)])

    # Светодиодный информационный экран состояния NGT 6C справа внизу
    dr.rounded_rectangle([1400, 410, 1978, 704], radius=14, fill=(14, 22, 28), outline=(56, 132, 182), width=4)
    dr.text((1428, 430), "DUEWAG NGT 6C  ·  #451", fill=col_cyan, font=_font(30, bold=True))
    statuses = [
        ("STROMABNEHMER 600V", "OK", col_g),
        ("IGBT UMRICHTER A+C", "BEREIT", col_g),
        ("TÜR 1-2-3-4 FREIGABE", "ZU", col_amb),
        ("FEDERSPEICHER / MG", "FEST", col_amb),
    ]
    for idx, (k, v, c) in enumerate(statuses):
        yy = 486 + idx * 50
        dr.text((1428, yy), k, fill=(198, 206, 218), font=_font(24, style="mono"))
        dr.rounded_rectangle([1810, yy - 4, 1952, yy + 32], radius=6, fill=(24, 34, 40), outline=c, width=2)
        dr.text((1826, yy + 1), v, fill=c, font=_font(24, style="mono"))

    img.save(os.path.join(TEX_DIR, "cab_cluster_ngt6c.png"))


def gen_ibis_display():
    """Цифровой бортовой компьютер IBIS в кабине вагоновожатого DUEWAG NGT 6C."""
    W, H = 1024, 512
    img = Image.new("RGB", (W, H), (24, 27, 32))
    dr = ImageDraw.Draw(img)
    dr.rounded_rectangle([12, 12, W - 12, H - 12], radius=22, fill=(32, 36, 42), outline=(78, 86, 98), width=5)
    dr.text((38, 28), "IBIS-PLUS  ·  DRIVESIM TRANSIT  ·  NGT 6C", fill=(182, 204, 226), font=_font(28, bold=True))

    # ЖК-экран маршрута
    dr.rounded_rectangle([36, 78, 668, 268], radius=12, fill=(24, 62, 34), outline=(104, 178, 114), width=4)
    dr.text((56, 94), "LINIE 08    KURS 04   #451", fill=(196, 255, 168), font=_font(36, style="mono"))
    dr.text((56, 150), "ZIEL: ZENTRUM / RATHAUS", fill=(238, 255, 212), font=_font(32, style="mono"))
    dr.text((56, 204), "NEXT: MARKTPLATZ   +00:00", fill=(252, 218, 92), font=_font(30, style="mono"))

    # Кнопки функций слева внизу (Двери, Стрелка, Объявление)
    btns = [
        (36, 300, 182, 464, "TÜR A", (212, 58, 42)),
        (198, 300, 344, 464, "TÜR B", (212, 58, 42)),
        (360, 300, 506, 464, "TÜR C", (212, 58, 42)),
        (522, 300, 668, 464, "WEICHE", (36, 122, 198)),
    ]
    for x0, y0, x1, y1, lbl, col in btns:
        dr.rounded_rectangle([x0, y0, x1, y1], radius=12, fill=col, outline=(235, 240, 245), width=3)
        f = _font(28, bold=True)
        bb = dr.textbbox((0, 0), lbl, font=f)
        dr.text(((x0 + x1 - (bb[2] - bb[0])) * 0.5, (y0 + y1 - (bb[3] - bb[1])) * 0.48), lbl, fill=(255, 255, 255), font=f)

    # Клавиатура IBIS справа
    keys = [
        ("1", "2", "3"),
        ("4", "5", "6"),
        ("7", "8", "9"),
        ("L", "0", "OK"),
    ]
    for r_i, row in enumerate(keys):
        for c_i, k in enumerate(row):
            kx0 = 702 + c_i * 98
            ky0 = 78 + r_i * 98
            fill_c = (42, 138, 218) if k == "OK" else (58, 64, 74)
            dr.rounded_rectangle([kx0, ky0, kx0 + 84, ky0 + 84], radius=10, fill=fill_c, outline=(136, 146, 160), width=2)
            f = _font(36, bold=True)
            bb = dr.textbbox((0, 0), k, font=f)
            dr.text((kx0 + 42 - (bb[2] - bb[0]) * 0.5, ky0 + 40 - (bb[3] - bb[1]) * 0.5), k, fill=(246, 248, 252), font=f)

    img.save(os.path.join(TEX_DIR, "ibis_ngt6c.png"))


def gen_seat_fabric():
    """Транспортная износостойкая ткань сидений DriveSim Transit (глубокий синий с бирюзовым узором)."""
    W, H = 512, 512
    arr = np.zeros((H, W, 3), dtype=np.uint8)
    arr[:, :] = (24, 62, 118)
    # Тонкое плетение ткани
    yy, xx = np.mgrid[0:H, 0:W]
    weave = ((xx // 2 + yy // 2) % 2) * 8
    arr = np.clip(arr.astype(np.int32) + weave[:, :, None], 0, 255).astype(np.uint8)
    img = Image.fromarray(arr, mode="RGB")
    dr = ImageDraw.Draw(img)
    # Элегантный геометрический паттерн (диагональные голубые и светло-серые штрихи)
    for y in range(0, H, 32):
        for x in range(0, W, 32):
            ox = (y // 32) % 2 * 16
            dr.line([x + ox, y + 6, x + ox + 10, y + 20], fill=(64, 174, 232), width=3)
            dr.ellipse([x + ox + 18, y + 12, x + ox + 23, y + 17], fill=(214, 228, 242))
    img.save(os.path.join(TEX_DIR, "seat_fabric_ngt6c.png"))


def gen_floor_altros():
    """Кварцевый противоскользящий пол низкопольного трамвая (тёмно-серый графит со светлыми чипсами)."""
    W, H = 1024, 1024
    rng = np.random.default_rng(451)
    base = np.full((H, W, 3), (62, 66, 72), dtype=np.int32)
    noise = rng.integers(-6, 7, size=(H, W, 1))
    arr = np.clip(base + noise, 0, 255).astype(np.uint8)
    img = Image.fromarray(arr, mode="RGB")
    dr = ImageDraw.Draw(img)
    for _ in range(4200):
        x = int(rng.integers(0, W))
        y = int(rng.integers(0, H))
        s = int(rng.integers(2, 6))
        c = (158, 172, 188) if rng.random() > 0.35 else (92, 142, 186)
        dr.rectangle([x, y, x + s, y + s], fill=c)
    img.save(os.path.join(TEX_DIR, "floor_altros_tram.png"))


def gen_igbt_label():
    """Заводская техническая табличка крышного силового IGBT-инвертора NGT 6C."""
    W, H = 1024, 384
    img = Image.new("RGB", (W, H), (226, 232, 238))
    dr = ImageDraw.Draw(img)
    dr.rounded_rectangle([14, 14, W - 14, H - 14], radius=16, fill=(236, 240, 244), outline=(28, 48, 82), width=6)
    dr.rectangle([20, 20, W - 20, 114], fill=(16, 56, 118))
    dr.text((40, 44), "DUEWAG NGT 6C  ·  TRACTION IGBT INVERTER", fill=(246, 250, 255), font=_font(34, bold=True))

    # Жёлтый предупреждающий треугольник 600V DC справа
    tri = [(886, 146), (976, 330), (796, 330)]
    dr.polygon(tri, fill=(252, 202, 20), outline=(22, 22, 22), width=6)
    f_hv = _font(32, bold=True)
    bb = dr.textbbox((0, 0), "600V", font=f_hv)
    dr.text((886 - (bb[2] - bb[0]) * 0.5, 258), "600V", fill=(20, 20, 20), font=f_hv)

    lines = [
        "INPUT:   600 V DC (420..750 V)",
        "OUTPUT:  3~ AC PWM · 2x180 kW",
        "COOLING: FORCED AIR / HEATSINK",
        "UNIT ID: DRIVESIM-NGT6C-451",
    ]
    for i, ln in enumerate(lines):
        dr.text((40, 144 + i * 52), ln, fill=(24, 32, 44), font=_font(28, style="mono"))
    img.save(os.path.join(TEX_DIR, "igbt_inverter_label.png"))


def gen_brake_disc_and_optics():
    """Текстура радиальной шлифовки тормозного диска + bump-карты оптики фар/фонарей."""
    W = 512
    yy, xx = np.mgrid[0:W, 0:W]
    cx = cy = W * 0.5
    rr = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
    rings = (np.sin(rr * 1.45) * 18 + np.sin(rr * 3.7) * 9 + 168).clip(110, 220).astype(np.uint8)
    disc = np.stack([rings, rings, np.clip(rings.astype(np.int32) + 6, 0, 255).astype(np.uint8)], axis=2)
    Image.fromarray(disc, mode="RGB").save(os.path.join(TEX_DIR, "brake_disc_tram.png"))

    # Рифление линзы фары (вертикальные флейты)
    flute = ((np.sin(xx * 0.45) * 0.5 + 0.5) * 200 + 30).astype(np.uint8)
    Image.fromarray(flute, mode="L").save(os.path.join(TEX_DIR, "headlight_flute_bump.png"))

    # Призматическая насечка фонарей
    prism = ((np.sin(xx * 0.55) * np.sin(yy * 0.55) * 0.5 + 0.5) * 210 + 25).astype(np.uint8)
    Image.fromarray(prism, mode="L").save(os.path.join(TEX_DIR, "taillight_prism_bump.png"))


def generate_all_textures():
    os.makedirs(TEX_DIR, exist_ok=True)
    gen_led_front()
    gen_led_side()
    gen_livery_decal()
    gen_fleet_numbers()
    gen_cab_cluster()
    gen_ibis_display()
    gen_seat_fabric()
    gen_floor_altros()
    gen_igbt_label()
    gen_brake_disc_and_optics()
    print(f"[TEXTURES] Generated all DUEWAG NGT 6C textures in {TEX_DIR}")


if __name__ == "__main__":
    generate_all_textures()
