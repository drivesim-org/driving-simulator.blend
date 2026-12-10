# -*- coding: utf-8 -*-
"""
Генератор процедурных текстур (PIL + NumPy) для городского низкопольного автобуса
Mercedes-Benz Citaro O 530 (1998 original shape) · OM 906 hLA · DriveSim Transit.

Строго нейтральная собственная ливрея DriveSim Transit (без сторонних операторов!).
Генерирует:
- Приборную панель стандарта VDV (спидометр 0..125 км/ч, тахометр 0..30 x100, манометры пневмотормозов 0..10 bar, ЖК-индикатор);
- Блок IBIS / бортовой компьютер маршрута (Linie 10 · DriveSim Transit · Hauptbahnhof);
- Переднее, боковое и заднее янтарные светодиодные матричные табло маршрута (10 DriveSim Transit · Hauptbahnhof);
- Обивочную ткань пассажирских кресел (строгий тёмно-синий транспортный орнамент DriveSim Transit);
- Антискользящее покрытие низкого пола (тёмно-серый кварцевый линолеум автобуса);
- Немецкий евро-номер Штутгарта S MB 530 (TÜV 00, герб Баден-Вюртемберга) + тиснение + рамку DriveSim.org;
- Прозрачную деколь DriveSim.org · DriveSim Transit, крышную табличку Driving School;
- Крышку двигателя MERCEDES-BENZ OM 906 hLA, текстуру тормозного диска и рифление оптики/радиатора.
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


def gen_vdv_cluster():
    """Классическая автобусная приборная панель VDV (Citaro O 530):
    слева тахометр 0..30 (дизель OM 906), центр 2 манометра пневмосистемы 10 bar + дисплей, справа спидометр 0..125 км/ч!
    """
    W, H = 2048, 768
    img = Image.new("RGB", (W, H), (16, 18, 22))
    dr = ImageDraw.Draw(img)
    dr.rounded_rectangle([14, 14, W - 14, H - 14], radius=38, fill=(22, 24, 28), outline=(58, 62, 70), width=5)

    col_w = (232, 236, 242)
    col_g = (62, 208, 102)
    col_amb = (252, 166, 24)
    col_red = (238, 38, 28)

    # Левый циферблат — ТАХОМЕТР ДИЗЕЛЯ OM 906 (0..30 x100 об/мин, зелёная экономичная зона 11..18!)
    cx_t, cy_t, r_t = 420, 410, 265
    dr.ellipse([cx_t - r_t, cy_t - r_t, cx_t + r_t, cy_t + r_t], fill=(10, 12, 14), outline=(80, 84, 92), width=8)
    # Зелёная зона экономичной работы дизеля (1000..1800 об/мин)
    a_g0 = 135 + (10.0 / 30.0) * 270
    a_g1 = 135 + (18.0 / 30.0) * 270
    dr.arc([cx_t - r_t + 26, cy_t - r_t + 26, cx_t + r_t - 26, cy_t + r_t - 26], start=a_g0, end=a_g1, fill=col_g, width=16)
    a_r0 = 135 + (24.0 / 30.0) * 270
    dr.arc([cx_t - r_t + 26, cy_t - r_t + 26, cx_t + r_t - 26, cy_t + r_t - 26], start=a_r0, end=405, fill=col_red, width=16)
    for i in range(31):
        ang = math.radians(135 + (i / 30.0) * 270)
        is_maj = (i % 5 == 0)
        col = col_red if i >= 24 else col_w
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
    dr.text((cx_t - 78, cy_t + 96), "1/min x100", fill=(165, 172, 182), font=_font(24, bold=True))

    # Правый циферблат — СПИДОМЕТР АВТОБУСА (0..125 км/ч, шкала тахографа VDO!)
    cx_s, cy_s, r_s = 1628, 410, 265
    dr.ellipse([cx_s - r_s, cy_s - r_s, cx_s + r_s, cy_s + r_s], fill=(10, 12, 14), outline=(80, 84, 92), width=8)
    for v in range(0, 130, 5):
        ang = math.radians(135 + (v / 125.0) * 270)
        is_maj = (v % 20 == 0 or v == 125)
        is_mid = (v % 10 == 0)
        col = col_red if v == 50 or v >= 100 else col_w
        r_o = r_s - 18
        r_i = r_o - (28 if is_maj else (18 if is_mid else 10))
        dr.line([cx_s + r_i * math.cos(ang), cy_s + r_i * math.sin(ang),
                 cx_s + r_o * math.cos(ang), cy_s + r_o * math.sin(ang)], fill=col, width=5 if is_maj else 2)
        if v % 20 == 0:
            rt = r_s - 76
            tx, ty = cx_s + rt * math.cos(ang), cy_s + rt * math.sin(ang)
            f = _font(36, bold=True)
            txt = str(v)
            bb = dr.textbbox((0, 0), txt, font=f)
            dr.text((tx - (bb[2] - bb[0]) / 2, ty - (bb[3] - bb[1]) / 2 - 3), txt, fill=col_w, font=f)
    dr.text((cx_s - 40, cy_s + 86), "km/h", fill=(165, 172, 182), font=_font(28, bold=True))
    dr.rounded_rectangle([cx_s - 92, cy_s + 135, cx_s + 92, cy_s + 196], radius=6, fill=(24, 34, 24), outline=(72, 118, 78), width=2)
    dr.text((cx_s - 74, cy_s + 148), "284 530", fill=(252, 182, 52), font=_font(34, style="mono"))

    # Центр — ДВА МАНОМЕТРА ПНЕВМОТОРМОЗОВ (Контур 1 и Контур 2: 0..10 bar!) + Топливо/Температура
    small_gauges = [
        (865, 195, 108, "BAR I", [(0.0, "0"), (0.5, "5"), (1.0, "10")], 0.85),
        (1183, 195, 108, "BAR II", [(0.0, "0"), (0.5, "5"), (1.0, "10")], 0.84),
        (865, 595, 92, "°C", [(0.0, "40"), (0.5, "85"), (1.0, "120")], 0.48),
        (1183, 595, 92, "DIESEL", [(0.0, "0"), (0.5, "1/2"), (1.0, "1/1")], 0.76),
    ]
    for (cx, cy, r, lbl, marks, val_frac) in small_gauges:
        dr.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(10, 12, 14), outline=(78, 82, 90), width=5)
        if "BAR" in lbl:
            dr.arc([cx - r + 14, cy - r + 14, cx + r - 14, cy + r - 14], start=180, end=245, fill=col_red, width=10)
            dr.arc([cx - r + 14, cy - r + 14, cx + r - 14, cy + r - 14], start=255, end=355, fill=col_g, width=8)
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
        dr.text((cx - 32, cy + 28), lbl, fill=col_amb if "BAR" in lbl else (175, 182, 192), font=_font(20, bold=True))
        # Стрелка малого прибора
        ang = math.radians(180 + val_frac * 180)
        dr.line([cx, cy, cx + (r - 26) * math.cos(ang), cy + (r - 26) * math.sin(ang)], fill=(250, 74, 24), width=6)
        dr.ellipse([cx - 12, cy - 12, cx + 12, cy + 12], fill=(26, 28, 32), outline=(92, 96, 104), width=2)

    # Центральный VDV ЖК-дисплей состояния дверей и пневмоподвески
    dr.rounded_rectangle([795, 336, 1253, 474], radius=10, fill=(38, 22, 8), outline=(145, 92, 24), width=3)
    dr.text((820, 350), "MERCEDES-BENZ  O 530", fill=(255, 196, 72), font=_font(28, bold=True))
    dr.text((820, 388), "HALTESTELLENBREMSE  OK", fill=(255, 168, 38), font=_font(24, style="mono"))
    dr.text((820, 424), "TÜR 1-2-3 [OK]  ·  8.5 BAR", fill=(255, 208, 96), font=_font(20, style="mono"))

    # Оранжево-красные стрелки тахометра и спидометра
    for (cx, cy, length, ang_deg) in [
        (cx_t, cy_t, 208, 135 + (6.5 / 30.0) * 270),
        (cx_s, cy_s, 208, 135.0),
    ]:
        ang = math.radians(ang_deg)
        dr.line([cx - 26 * math.cos(ang), cy - 26 * math.sin(ang),
                 cx + length * math.cos(ang), cy + length * math.sin(ang)], fill=(252, 68, 22), width=11)
        dr.ellipse([cx - 28, cy - 28, cx + 28, cy + 28], fill=(22, 24, 28), outline=(96, 100, 108), width=4)

    img.save(os.path.join(TEX_DIR, "citaro_vdv_cluster.png"))


def gen_ibis_and_switches():
    """Бортовой терминал IBIS (Linie 10 · Hauptbahnhof) и блок клавиш дверей 1-2-3 VDV."""
    W, H = 1024, 480
    img = Image.new("RGB", (W, H), (24, 26, 30))
    dr = ImageDraw.Draw(img)
    dr.rounded_rectangle([10, 10, W - 10, H - 10], radius=16, fill=(30, 32, 36), outline=(68, 72, 80), width=4)
    dr.text((40, 26), "IBIS-PLUS · DRIVESIM TRANSIT", fill=(180, 192, 210), font=_font(26, bold=True))
    dr.rounded_rectangle([36, 72, 620, 245], radius=8, fill=(28, 52, 22), outline=(88, 148, 72), width=3)
    dr.text((54, 88), "LINIE 10   KURS 04", fill=(192, 255, 138), font=_font(38, style="mono"))
    dr.text((54, 144), "HAUPTBAHNHOF ->", fill=(215, 255, 165), font=_font(32, style="mono"))
    dr.text((54, 192), "NEXT: MARKTPLATZ  +00:00", fill=(162, 235, 120), font=_font(24, style="mono"))
    # Цифровая клавиатура IBIS справа
    keys = ["1", "2", "3", "4", "5", "6", "7", "8", "9", "L", "0", "OK"]
    for idx, k in enumerate(keys):
        r, c = idx // 3, idx % 3
        x0 = 665 + c * 108
        y0 = 74 + r * 92
        bg = (22, 92, 168) if k == "OK" else (48, 52, 60)
        dr.rounded_rectangle([x0, y0, x0 + 92, y0 + 76], radius=8, fill=bg, outline=(96, 102, 112), width=2)
        f = _font(32, bold=True)
        bb = dr.textbbox((0, 0), k, font=f)
        dr.text((x0 + 46 - (bb[2] - bb[0]) / 2, y0 + 38 - (bb[3] - bb[1]) / 2 - 4), k, fill=(242, 246, 252), font=f)
    # 3 фирменные клавиши открытия дверей VDV (красные/подсвеченные) снизу слева
    for i, lbl in enumerate(["TÜR 1", "TÜR 2", "TÜR 3"]):
        x0 = 42 + i * 190
        dr.rounded_rectangle([x0, 286, x0 + 168, 430], radius=12, fill=(182, 28, 24), outline=(245, 175, 165), width=4)
        dr.text((x0 + 32, 316), lbl, fill=(252, 248, 242), font=_font(34, bold=True))
        dr.text((x0 + 46, 372), "< | >", fill=(255, 224, 120), font=_font(30, style="mono"))
    img.save(os.path.join(TEX_DIR, "citaro_ibis_panel.png"))


def _render_led_matrix(W, H, line_num, dest_top, dest_bot=None, out_name="matrix_front.png"):
    """Генерирует аутентичное янтарно-оранжевое светодиодное матричное табло (flip-dot / amber LED)."""
    img = Image.new("RGB", (W, H), (10, 10, 12))
    dr = ImageDraw.Draw(img)
    # Фоновая сетка незажжённых светодиодов
    step = 10
    for yy in range(6, H - 6, step):
        for xx in range(6, W - 6, step):
            dr.ellipse([xx - 2, yy - 2, xx + 2, yy + 2], fill=(22, 18, 14))

    mask = Image.new("L", (W, H), 0)
    dm = ImageDraw.Draw(mask)
    if line_num and dest_top:
        f_num = _font(int(H * 0.72), style="black")
        bb_n = dm.textbbox((0, 0), line_num, font=f_num)
        yn = (H - (bb_n[3] - bb_n[1])) / 2 - bb_n[1]
        dm.text((48, yn), line_num, fill=255, font=f_num)
        x_start = 58 + (bb_n[2] - bb_n[0]) + 64
        if dest_bot:
            f_t1 = _font(int(H * 0.34), bold=True)
            f_t2 = _font(int(H * 0.36), bold=True)
            dm.text((x_start, int(H * 0.12)), dest_top, fill=255, font=f_t1)
            dm.text((x_start, int(H * 0.54)), dest_bot, fill=255, font=f_t2)
        else:
            f_t = _font(int(H * 0.37), bold=True)
            bb_t = dm.textbbox((0, 0), dest_top, font=f_t)
            yt = (H - (bb_t[3] - bb_t[1])) / 2 - bb_t[1]
            dm.text((x_start - 20, yt), dest_top, fill=255, font=f_t)
    else:
        txt = line_num or dest_top
        f_c = _font(int(H * 0.74), style="black")
        bb = dm.textbbox((0, 0), txt, font=f_c)
        dm.text(((W - (bb[2] - bb[0])) / 2 - bb[0], (H - (bb[3] - bb[1])) / 2 - bb[1]), txt, fill=255, font=f_c)

    m_arr = np.array(mask)
    for yy in range(6, H - 6, step):
        for xx in range(6, W - 6, step):
            if m_arr[yy, xx] > 90:
                dr.ellipse([xx - 4, yy - 4, xx + 4, yy + 4], fill=(255, 168, 18))
                dr.ellipse([xx - 2, yy - 2, xx + 2, yy + 2], fill=(255, 224, 96))

    img = img.filter(ImageFilter.GaussianBlur(radius=0.6))
    img.save(os.path.join(TEX_DIR, out_name))


def gen_matrix_displays():
    """Все 3 янтарных маршрутных табло DriveSim Transit: переднее, боковое и заднее."""
    _render_led_matrix(2048, 340, "10", "DriveSim Transit", "Hauptbahnhof", "matrix_front.png")
    _render_led_matrix(1280, 260, "10", "Hauptbahnhof", None, "matrix_side.png")
    _render_led_matrix(512, 320, "10", None, None, "matrix_rear.png")


def gen_bus_seat_fabric_and_floor():
    """Транспортная ткань кресел DriveSim Transit (тёмно-синий с голубыми штрихами), антискользящий пол и bump-карты."""
    W = 512
    yy, xx = np.mgrid[0:W, 0:W].astype(np.float32)
    rng = np.random.default_rng(530)

    # Износостойкая автобусная ткань: глубокий синий фон + тонкие голубые и серые транспортные штрихи
    weave = 0.5 + 0.5 * np.sin((xx + yy) * 0.85) * np.cos((xx - yy) * 0.85)
    dash1 = ((np.sin(xx * 0.16 + yy * 0.08) > 0.88) & (np.sin(yy * 0.22) > 0.3)).astype(np.float32)
    dash2 = ((np.sin(xx * 0.11 - yy * 0.15) > 0.91)).astype(np.float32)
    noise = rng.normal(0, 5.0, (W, W))
    r = np.clip(24.0 + 14.0 * weave + 24.0 * dash1 + 48.0 * dash2 + noise, 0, 255)
    g = np.clip(48.0 + 18.0 * weave + 68.0 * dash1 + 82.0 * dash2 + noise, 0, 255)
    b = np.clip(94.0 + 24.0 * weave + 110.0 * dash1 + 98.0 * dash2 + noise, 0, 255)
    Image.fromarray(np.stack([r, g, b], axis=-1).astype(np.uint8), "RGB").save(
        os.path.join(TEX_DIR, "bus_seat_fabric.png")
    )

    # Антискользящий кварцевый пол Altro (тёмно-серый с мелкими светлыми и синими вкраплениями)
    base = np.full((W, W, 3), [56, 60, 66], dtype=np.float32)
    speck_w = (rng.random((W, W)) > 0.945).astype(np.float32)
    speck_b = (rng.random((W, W)) > 0.965).astype(np.float32)
    base[:, :, 0] += speck_w * 115 + rng.normal(0, 4, (W, W))
    base[:, :, 1] += speck_w * 118 + speck_b * 45 + rng.normal(0, 4, (W, W))
    base[:, :, 2] += speck_w * 124 + speck_b * 105 + rng.normal(0, 4, (W, W))
    Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), "RGB").save(
        os.path.join(TEX_DIR, "bus_floor_altro.png")
    )

    # Рифление фар и задних фонарей + пластины радиатора/интеркулера + тормозной диск
    flutes = 0.5 + 0.5 * np.sin(xx / W * 2.0 * math.pi * 42.0)
    Image.fromarray(np.clip((0.7 * flutes + 0.3 * (0.5 + 0.5 * np.sin(yy / W * 2.0 * math.pi * 12.0))) * 255, 0, 255).astype(np.uint8), "L").save(
        os.path.join(TEX_DIR, "headlight_flute_bump.png")
    )
    ribs_h = 0.5 + 0.5 * np.sin(yy / W * 2.0 * math.pi * 34.0)
    prisms = 0.5 + 0.5 * np.sin(xx / W * 2.0 * math.pi * 40.0) * np.sin(yy / W * 2.0 * math.pi * 40.0)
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


def gen_license_plate_stuttgart():
    """Фотореалистичный немецкий евро-номер Штутгарта: S • MB 530 (TÜV 00, Баден-Вюртемберг) + рамка DriveSim.org."""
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

    bb_ref = dr.textbbox((0, 0), "S", font=f_main)
    y_txt = (H - (bb_ref[3] - bb_ref[1])) / 2.0 - bb_ref[1]
    draw_emb(260, y_txt, "S")
    draw_emb(630, y_txt, "MB 530")

    # Плакетка TÜV 00
    tx, ty, tr = 515, 98, 36
    dr.ellipse([tx - tr - 3, ty - tr - 3, tx + tr + 3, ty + tr + 3], fill=(245, 246, 248), outline=(140, 142, 146), width=2)
    dr.ellipse([tx - tr, ty - tr, tx + tr, ty + tr], fill=(116, 198, 72), outline=(35, 35, 38), width=3)
    dr.pieslice([tx - tr + 2, ty - tr + 2, tx + tr - 2, ty + tr - 2], start=240, end=300, fill=(24, 24, 26))
    dr.ellipse([tx - 17, ty - 17, tx + 17, ty + 17], fill=(134, 212, 86), outline=(35, 35, 38), width=2)
    dr.text((tx - 13, ty - 12), "00", fill=(18, 18, 20), font=_font(21, bold=True))
    db.ellipse([tx - tr, ty - tr, tx + tr, ty + tr], fill=175)

    # Герб Баден-Вюртемберга / Штутгарта (жёлтый щит с 3 чёрными львами)
    gx, gy, gr = 515, 224, 40
    dr.ellipse([gx - gr - 3, gy - gr - 3, gx + gr + 3, gy + gr + 3], fill=(245, 246, 248), outline=(135, 138, 142), width=2)
    dr.ellipse([gx - gr, gy - gr, gx + gr, gy + gr], fill=(238, 240, 244), outline=(32, 34, 38), width=4)
    shield = [(gx - 18, gy - 18), (gx + 18, gy - 18), (gx + 18, gy + 4), (gx, gy + 24), (gx - 18, gy + 4)]
    dr.polygon(shield, fill=(242, 198, 28), outline=(25, 25, 28))
    for ly in (-10, -1, 8):
        dr.rectangle([gx - 12, gy + ly, gx + 12, gy + ly + 4], fill=(20, 20, 22))
    db.ellipse([gx - gr, gy - gr, gx + gr, gy + gr], fill=185)

    img.save(os.path.join(TEX_DIR, "citaro_license_plate_de.png"))
    bump.filter(ImageFilter.GaussianBlur(radius=1.8)).save(os.path.join(TEX_DIR, "citaro_license_plate_de_bump.png"))

    # Рамка номера DriveSim.org
    W_h, H_h = 1024, 96
    ih = Image.new("RGB", (W_h, H_h), (24, 26, 30))
    dh = ImageDraw.Draw(ih)
    fh = _font(54, style="black")
    t1, t2 = "DriveSim", ".org"
    b1, b2 = dh.textbbox((0, 0), t1, font=fh), dh.textbbox((0, 0), t2, font=fh)
    tot_w = (b1[2] - b1[0]) + (b2[2] - b2[0])
    x0 = (W_h - tot_w) / 2.0
    y0 = (H_h - (b1[3] - b1[1])) / 2.0 - b1[1] - 2
    dh.text((x0, y0), t1, fill=(240, 244, 250), font=fh)
    dh.text((x0 + (b1[2] - b1[0]), y0), t2, fill=(48, 174, 242), font=fh)
    ih.save(os.path.join(TEX_DIR, "plate_holder_drivesim.png"))


def gen_drivesim_transit_branding():
    """Нейтральная бортовая ливрея 'DriveSim.org · DriveSim Transit', табличка Driving School и крышка OM 906 hLA."""
    # 1. Прозрачная бортовая надпись DriveSim.org · DriveSim Transit (белый + голубой на синей полосе или синий на белом)
    W, H = 2400, 420
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dr = ImageDraw.Draw(img)
    f_big = _font(156, style="black")
    f_sub = _font(118, bold=True)
    t1, t2, t3 = "DriveSim", ".org", "  ·  DriveSim Transit"
    b1 = dr.textbbox((0, 0), t1, font=f_big)
    b2 = dr.textbbox((0, 0), t2, font=f_big)
    b3 = dr.textbbox((0, 0), t3, font=f_sub)
    w1, w2, w3 = b1[2] - b1[0], b2[2] - b2[0], b3[2] - b3[0]
    x0 = (W - (w1 + w2 + w3)) / 2.0
    y0 = 76
    col_blue = (12, 54, 128, 255)
    col_cyan = (24, 148, 224, 255)
    col_dark = (22, 34, 58, 255)
    dr.text((x0, y0), t1, fill=col_blue, font=f_big)
    dr.text((x0 + w1 + 2, y0), t2, fill=col_cyan, font=f_big)
    dr.text((x0 + w1 + w2 + 8, y0 + 28), t3, fill=col_dark, font=f_sub)
    y_bar = 308
    dr.rounded_rectangle([int(x0), y_bar, int(x0 + w1 + w2), y_bar + 22], radius=8, fill=col_blue)
    dr.rounded_rectangle([int(x0 + w1 + w2 + 16), y_bar, int(x0 + w1 + w2 + w3), y_bar + 22], radius=8, fill=col_cyan)
    img.save(os.path.join(TEX_DIR, "drivesim_transit_decal.png"))

    # 2. Табличка Driving School для крыши / лба автобуса
    Ws, Hs = 2048, 360
    simg = Image.new("RGB", (Ws, Hs), (248, 250, 253))
    ds = ImageDraw.Draw(simg)
    ds.rounded_rectangle([14, 14, Ws - 14, Hs - 14], radius=24, fill=(250, 251, 254), outline=(14, 54, 128), width=16)
    f_ds = _font(232, style="black")
    txt_ds = "Driving School"
    bb = ds.textbbox((0, 0), txt_ds, font=f_ds)
    ds.text(((Ws - (bb[2] - bb[0])) / 2.0 - bb[0], (Hs - (bb[3] - bb[1])) / 2.0 - bb[1]), txt_ds, fill=(12, 50, 120), font=f_ds)
    simg.save(os.path.join(TEX_DIR, "driving_school_sign.png"))

    # 3. Крышка/табличка дизеля MERCEDES-BENZ OM 906 hLA (R6 6.4L 279 PS)
    We, He = 1400, 480
    eimg = Image.new("RGB", (We, He), (24, 27, 32))
    rng = np.random.default_rng(906)
    noise = rng.integers(-6, 7, size=(He, We, 3), dtype=np.int16)
    eimg = Image.fromarray(np.clip(np.array(eimg, dtype=np.int16) + noise, 0, 255).astype(np.uint8), "RGB")
    de = ImageDraw.Draw(eimg)
    de.rounded_rectangle([18, 18, We - 18, He - 18], radius=22, outline=(120, 128, 140), width=6)
    # 3-лучевая звезда слева
    cx, cy, rr = 195, 240, 118
    de.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=(218, 224, 232), width=14)
    for ang_deg in (-90, 30, 150):
        a = math.radians(ang_deg)
        de.line([(cx, cy), (cx + (rr - 8) * math.cos(a), cy + (rr - 8) * math.sin(a))], fill=(218, 224, 232), width=16)
    de.text((370, 74), "MERCEDES-BENZ", fill=(224, 228, 236), font=_font(82, bold=True))
    de.text((370, 186), "OM 906 hLA", fill=(64, 182, 248), font=_font(124, style="black"))
    de.text((370, 342), "R6  6.4L TURBODIESEL  ·  205 kW / 279 PS  ·  PLD", fill=(176, 184, 196), font=_font(38, bold=True))
    eimg.save(os.path.join(TEX_DIR, "om906_valve_cover.png"))


def generate_all_textures():
    os.makedirs(TEX_DIR, exist_ok=True)
    gen_vdv_cluster()
    gen_ibis_and_switches()
    gen_matrix_displays()
    gen_bus_seat_fabric_and_floor()
    gen_license_plate_stuttgart()
    gen_drivesim_transit_branding()
    print(f"[textures] Generated all Mercedes-Benz Citaro O 530 textures in {TEX_DIR}")


if __name__ == "__main__":
    generate_all_textures()
