#!/usr/bin/env python3
"""Генератор текстур высокого разрешения для заводских рулей и подрулевых переключателей VW / Audi."""

import math
import os
import random
from PIL import Image, ImageDraw, ImageFilter, ImageFont

TEX_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "textures")
os.makedirs(TEX_DIR, exist_ok=True)


def _load_font(size: int, bold: bool = True):
    """Загрузка системного шрифта sans-serif с фолбэком."""
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                pass
    return ImageFont.load_default()


def _draw_thick_segment(draw, p1, p2, width, fill):
    """Рисует линию с аккуратным скруглением/срезом через полигон."""
    x1, y1 = p1
    x2, y2 = p2
    dx, dy = x2 - x1, y2 - y1
    length = math.hypot(dx, dy)
    if length < 1e-6:
        return
    nx, ny = -dy / length * (width * 0.5), dx / length * (width * 0.5)
    pts = [
        (x1 + nx, y1 + ny),
        (x2 + nx, y2 + ny),
        (x2 - nx, y2 - ny),
        (x1 - nx, y1 - ny),
    ]
    draw.polygon(pts, fill=fill)
    r = width * 0.5
    draw.ellipse((x1 - r, y1 - r, x1 + r, y1 + r), fill=fill)
    draw.ellipse((x2 - r, y2 - r, x2 + r, y2 + r), fill=fill)


def generate_vw_emblems():
    """Генерация точных заводских эмблем VW (Albedos + Metallic + Height/Bump) в 1024->512 с антиалиасингом."""
    S = 1024  # суперсэмплинг 2x -> 512x512
    cx, cy = S // 2, S // 2
    R = int(S * 0.46)

    # Маска рельефа букв VW + внешнего кольца
    mask = Image.new("L", (S, S), 0)
    md = ImageDraw.Draw(mask)

    # Внешнее круглое кольцо (внутренний кант медальона)
    ring_outer = R
    ring_inner = int(R * 0.855)
    md.ellipse((cx - ring_outer, cy - ring_outer, cx + ring_outer, cy + ring_outer), fill=255)
    md.ellipse((cx - ring_inner, cy - ring_inner, cx + ring_inner, cy + ring_inner), fill=0)

    # Точная геометрия классического логотипа VW (конец 90-х / начало 2000-х)
    # Опорные координаты в единицах R (ось Y вниз в PIL!)
    stroke = R * 0.145
    gap = R * 0.036  # характерный горизонтальный разрыв между V и W

    def pt(ux, uy):
        return (cx + ux * R, cy + uy * R)

    # Внутренняя маска круга, чтобы штрихи чисто обрезались по внутреннему краю кольца
    letters = Image.new("L", (S, S), 0)
    ld = ImageDraw.Draw(letters)

    # Верхняя V: из левого-верхнего края в центр (чуть выше центра) и в правый-верхний край
    v_top_y = -0.82
    v_top_x = 0.365
    v_tip_y = -0.045
    _draw_thick_segment(ld, pt(-v_top_x, v_top_y), pt(0.0, v_tip_y), stroke, 255)
    _draw_thick_segment(ld, pt(0.0, v_tip_y), pt(v_top_x, v_top_y), stroke, 255)

    # Нижняя W: левая нога из левого-верхнего (-0.70, -0.50) вниз (-0.31, +0.69),
    # вверх к центральной вершине (0.0, +0.075), вниз к (+0.31, +0.69), вверх к (+0.70, -0.50)
    w_outer_x = 0.72
    w_outer_y = -0.49
    w_bot_x = 0.315
    w_bot_y = 0.70
    w_mid_y = 0.075

    _draw_thick_segment(ld, pt(-w_outer_x, w_outer_y), pt(-w_bot_x, w_bot_y), stroke, 255)
    _draw_thick_segment(ld, pt(-w_bot_x, w_bot_y), pt(0.0, w_mid_y), stroke, 255)
    _draw_thick_segment(ld, pt(0.0, w_mid_y), pt(w_bot_x, w_bot_y), stroke, 255)
    _draw_thick_segment(ld, pt(w_bot_x, w_bot_y), pt(w_outer_x, w_outer_y), stroke, 255)

    # Горизонтальный пропил между V и W по центру (фирменный зазор VW)
    cut_w = int(R * 0.25)
    cut_y0 = int(cy + (v_tip_y + 0.03) * R)
    cut_y1 = int(cy + (w_mid_y - 0.03) * R)
    if cut_y1 <= cut_y0:
        cut_y0 = int(cy - gap * 0.55)
        cut_y1 = int(cy + gap * 0.55)
    ld.rectangle((cx - cut_w, cut_y0, cx + cut_w, cut_y1), fill=0)

    # Обрезка букв строго по внешнему радиусу кольца
    clip = Image.new("L", (S, S), 0)
    ImageDraw.Draw(clip).ellipse((cx - ring_outer + 2, cy - ring_outer + 2, cx + ring_outer - 2, cy + ring_outer - 2), fill=255)

    # Слияние кольца и букв
    combined = Image.new("L", (S, S), 0)
    combined.paste(mask, (0, 0))
    # Максимум из кольца и обрезанных букв
    comb_px = combined.load()
    let_px = letters.load()
    clip_px = clip.load()
    for y in range(S):
        for x in range(S):
            if clip_px[x, y] > 0 and let_px[x, y] > comb_px[x, y]:
                comb_px[x, y] = let_px[x, y]

    # Смягчённая карта высот (bevelled relief)
    height_hr = combined.filter(ImageFilter.GaussianBlur(radius=4.0))
    height_512 = height_hr.resize((512, 512), Image.LANCZOS)
    height_512.save(os.path.join(TEX_DIR, "vw_emblem_height.png"))

    metal_512 = combined.resize((512, 512), Image.LANCZOS)
    metal_512.save(os.path.join(TEX_DIR, "vw_emblem_metal.png"))

    # Вспомогательная функция рендера цветных вариантов (с лёгким радиальным бликом)
    def build_variant(fname, bg_center, bg_edge, fg_top, fg_bot, subtle_bevel=True):
        img = Image.new("RGB", (512, 512), bg_edge)
        px = img.load()
        mpx = metal_512.load()
        hpx = height_512.load()
        for y in range(512):
            for x in range(512):
                dx = (x - 256) / 235.0
                dy = (y - 256) / 235.0
                r = min(1.0, math.hypot(dx, dy))
                # Фон с мягким градиентом эмали
                br = bg_center[0] * (1.0 - r * 0.55) + bg_edge[0] * (r * 0.55)
                bg = bg_center[1] * (1.0 - r * 0.55) + bg_edge[1] * (r * 0.55)
                bb = bg_center[2] * (1.0 - r * 0.55) + bg_edge[2] * (r * 0.55)
                # Металлик-градиент сверху вниз для хром-букв
                t_y = y / 511.0
                fr = fg_top[0] * (1.0 - t_y) + fg_bot[0] * t_y
                fg = fg_top[1] * (1.0 - t_y) + fg_bot[1] * t_y
                fb = fg_top[2] * (1.0 - t_y) + fg_bot[2] * t_y
                # Микро-блик фаски на границе букв
                if subtle_bevel and 1 < x < 510 and 1 < y < 510:
                    gx = (hpx[x + 1, y] - hpx[x - 1, y]) / 255.0
                    gy = (hpx[x, y + 1] - hpx[x, y - 1]) / 255.0
                    shade = (-gx * 0.45 - gy * 0.85) * 45.0
                    fr = max(0, min(255, fr + shade))
                    fg = max(0, min(255, fg + shade))
                    fb = max(0, min(255, fb + shade))
                alpha = mpx[x, y] / 255.0
                cr = int(br * (1.0 - alpha) + fr * alpha)
                cg = int(bg * (1.0 - alpha) + fg * alpha)
                cb = int(bb * (1.0 - alpha) + fb * alpha)
                px[x, y] = (cr, cg, cb)
        img.save(os.path.join(TEX_DIR, fname))

    # 1. VW Blue / Chrome (Passat 3BG Highline, Sharan 7M)
    build_variant(
        "vw_emblem_blue_chrome.png",
        bg_center=(22, 62, 140),
        bg_edge=(8, 24, 68),
        fg_top=(245, 248, 252),
        fg_bot=(195, 205, 218),
    )
    # 2. VW Black / Chrome (Golf IV, Bora, Polo 6N2, Lupo)
    build_variant(
        "vw_emblem_black_chrome.png",
        bg_center=(28, 30, 34),
        bg_edge=(10, 11, 13),
        fg_top=(245, 248, 252),
        fg_bot=(190, 198, 210),
    )
    # 3. VW Embossed Charcoal/Satin (Passat 3B 1998, T4 GP 1998 — фирменное тиснение в цвет подушки с лёгким сатином)
    build_variant(
        "vw_emblem_embossed_dark.png",
        bg_center=(32, 33, 36),
        bg_edge=(22, 23, 26),
        fg_top=(82, 85, 92),
        fg_bot=(54, 57, 63),
    )


def generate_audi_s_badge():
    """Бейдж Audi Sport (красный параллелограмм + матовый алюминий) на нижней спице Audi A3 8L."""
    W, H = 512, 256
    img = Image.new("RGB", (W, H), (42, 44, 48))
    d = ImageDraw.Draw(img)

    # Матовая серебристо-алюминиевая рамка по периметру
    d.rounded_rectangle((6, 6, W - 6, H - 6), radius=18, fill=(195, 200, 208), outline=(145, 150, 160), width=4)
    # Внутреннее тёмно-графитовое поле с лёгкой шлифовкой
    d.rounded_rectangle((22, 22, W - 22, H - 22), radius=10, fill=(32, 34, 38))

    # Характерный скошенный красный параллелограмм Audi Sport слева + тонкая серебристая полоса
    red_poly = [(68, 206), (116, 50), (224, 50), (176, 206)]
    d.polygon(red_poly, fill=(198, 22, 28))
    # Яркий блик на красной эмали
    d.polygon([(116, 50), (224, 50), (206, 108), (98, 108)], fill=(220, 38, 42))

    # Серебристый скошенный штрих справа от красного ромба (классический бейдж Audi Sport конца 90-х без букв S3/S4 — как на A3 8L Sport!)
    d.polygon([(204, 206), (252, 50), (288, 50), (240, 206)], fill=(210, 215, 222))
    # Второй узкий графитово-хромовый акцент и тонкая надпись SPORT / S
    fnt = _load_font(86, bold=True)
    d.text((302, 72), "S", fill=(228, 232, 238), font=fnt)

    img = img.resize((256, 128), Image.LANCZOS)
    img.save(os.path.join(TEX_DIR, "audi_s_badge.png"))


def generate_airbag_textures():
    """Текстура шагрени подушки безопасности + тиснение AIRBAG и (опционально) иконки клаксона."""
    rng = random.Random(42)
    W, H = 512, 512

    # Базовая шагрень автомобильного пластика/кожи (карта высот)
    grain = Image.new("L", (W, H), 128)
    gpx = grain.load()
    for y in range(H):
        for x in range(W):
            v = 128 + rng.randint(-26, 26)
            gpx[x, y] = v
    grain = grain.filter(ImageFilter.GaussianBlur(radius=0.8))

    def make_airbag_bump(fname, with_horns=True, airbag_y=416):
        img = grain.copy()
        d = ImageDraw.Draw(img)
        # Надпись AIRBAG (тиснение по нижнему краю подушки)
        fnt = _load_font(26, bold=True)
        txt = "A I R B A G"
        bbox = d.textbbox((0, 0), txt, font=fnt)
        tw = bbox[2] - bbox[0]
        d.text(((W - tw) // 2, airbag_y), txt, fill=68, font=fnt)
        d.text(((W - tw) // 2, airbag_y - 1), txt, fill=180, font=fnt)

        if with_horns:
            # Минималистичные символы горна-клаксона слева и справа от центра подушки
            for side in (-1, 1):
                hx = 256 + side * 165
                hy = 256
                # Рупор клаксона
                bell = [
                    (hx - side * 18, hy - 5),
                    (hx - side * 18, hy + 5),
                    (hx + side * 14, hy + 14),
                    (hx + side * 14, hy - 14),
                ]
                d.polygon(bell, outline=185, fill=85)
                # Звуковые дуги
                d.arc((hx + side * 10 - 12, hy - 12, hx + side * 10 + 12, hy + 12),
                      start=-45 if side > 0 else 135, end=45 if side > 0 else 225, fill=190, width=2)

        img = img.filter(ImageFilter.GaussianBlur(radius=0.5))
        img.save(os.path.join(TEX_DIR, fname))

    make_airbag_bump("airbag_bump_horns.png", with_horns=True, airbag_y=414)
    make_airbag_bump("airbag_bump_clean.png", with_horns=False, airbag_y=420)


def generate_mfl_textures():
    """Кнопки мультируля VW Passat B5.5 3BG Highline (левый блок GRA + правый блок Audio)."""
    def make_pod(fname, labels, is_left=True):
        W, H = 512, 256
        img = Image.new("RGB", (W, H), (22, 23, 26))
        d = ImageDraw.Draw(img)
        # Разделительная крестовина между 4 кнопками блока
        d.rectangle((0, 0, W - 1, H - 1), outline=(44, 46, 52), width=6)
        d.line((W // 2, 10, W // 2, H - 10), fill=(10, 11, 13), width=8)
        d.line((10, H // 2, W - 10, H // 2), fill=(10, 11, 13), width=8)

        # Мягкий рельеф 4 клавиш
        quads = [
            (14, 14, W // 2 - 8, H // 2 - 8),
            (W // 2 + 8, 14, W - 14, H // 2 - 8),
            (14, H // 2 + 8, W // 2 - 8, H - 14),
            (W // 2 + 8, H // 2 + 8, W - 14, H - 14),
        ]
        fnt_big = _load_font(44, bold=True)
        fnt_sm = _load_font(30, bold=True)
        for q, lbl in zip(quads, labels):
            d.rounded_rectangle(q, radius=16, fill=(32, 34, 38), outline=(56, 59, 66), width=2)
            cx = (q[0] + q[2]) // 2
            cy = (q[1] + q[3]) // 2
            fnt = fnt_big if len(lbl) <= 3 else fnt_sm
            bb = d.textbbox((0, 0), lbl, font=fnt)
            tw, th = bb[2] - bb[0], bb[3] - bb[1]
            # Лёгкий тёпло-белый шелкографический принт VW
            d.text((cx - tw // 2, cy - th // 2 - 4), lbl, fill=(232, 236, 244), font=fnt)

        img.save(os.path.join(TEX_DIR, fname))

    # Левый под — круиз-контроль GRA (Passat 3BG)
    make_pod("mfl_left_gra.png", ["RES +", "ON/OFF", "SET -", "CANCEL"], is_left=True)
    # Правый под — аудиосистема Gamma/MFD (Passat 3BG)
    make_pod("mfl_right_audio.png", ["VOL +", "▲", "VOL -", "▼"], is_left=False)


def generate_leather_and_wood():
    """Текстуры гладкой кожи, перфорированной спортивной кожи со строчкой (2048x256 под пропорции обода!) и дерева Vavona."""
    rng = random.Random(101)
    # Обод руля имеет соотношение длина_окружности : обхват_сечения ≈ 10 : 1 -> используем 2048x256 (8:1)!
    # Благодаря этому точки перфорации и зерно кожи остаются идеально круглыми без растяжения!
    W, H = 2048, 256

    # 1. Гладкая тёмная немецкая кожа с аккуратной внутренней строчкой вдоль v=0.5 (внутренний край обода)
    smooth_albedo = Image.new("RGB", (W, H), (22, 23, 26))
    smooth_bump = Image.new("L", (W, H), 128)
    spx = smooth_albedo.load()
    sbpx = smooth_bump.load()
    for y in range(H):
        for x in range(W):
            n = rng.randint(-12, 12)
            v = 21 + n // 4
            spx[x, y] = (v, v + 1, v + 2)
            sbpx[x, y] = max(0, min(255, 128 + n * 3))

    # Внутренний шов обода (y = 128)
    sd = ImageDraw.Draw(smooth_albedo)
    sbd = ImageDraw.Draw(smooth_bump)
    sd.line((0, 128, W, 128), fill=(10, 11, 13), width=3)
    sbd.line((0, 128, W, 128), fill=30, width=4)
    for sx in range(4, W, 12):
        sd.line((sx, 121, sx + 6, 127), fill=(62, 65, 72), width=2)
        sd.line((sx, 135, sx + 6, 129), fill=(62, 65, 72), width=2)
        sbd.line((sx, 121, sx + 6, 127), fill=235, width=2)
        sbd.line((sx, 135, sx + 6, 129), fill=235, width=2)

    smooth_bump = smooth_bump.filter(ImageFilter.GaussianBlur(radius=0.5))
    smooth_albedo.save(os.path.join(TEX_DIR, "leather_smooth_albedo.png"))
    smooth_bump.save(os.path.join(TEX_DIR, "leather_smooth_bump.png"))

    # 2. Перфорированная кожа для спортивных зон хвата (Golf IV, Audi A3 8L)
    # u = положение по окружности обода [0..1] (0=3ч, 0.25=12ч, 0.5=9ч, 0.75=6ч)
    perf_albedo = smooth_albedo.copy()
    perf_bump = smooth_bump.copy()
    pad = ImageDraw.Draw(perf_albedo)
    pbd = ImageDraw.Draw(perf_bump)

    def in_perf_zone(u):
        # Боковые зоны хвата: 2:00..4:30 и 7:30..10:00
        return (u < 0.115) or (u > 0.885) or (0.385 < u < 0.615)

    step_x = 12
    step_y = 10
    for row, py in enumerate(range(8, H - 8, step_y)):
        if abs(py - 128) < 16:
            continue
        xoff = (step_x // 2) if (row % 2 == 1) else 0
        for px in range(xoff, W, step_x):
            u = px / float(W)
            if in_perf_zone(u):
                # Чёткие круглые микроотверстия перфорации (в 2048x256 выглядят идеально круглыми на ободе!)
                pad.ellipse((px - 2, py - 2, px + 2, py + 2), fill=(7, 8, 9))
                pbd.ellipse((px - 2, py - 2, px + 2, py + 2), fill=15)
    # Аккуратные поперечные швы на стыке гладкой и перфорированной кожи
    for u_seam in (0.115, 0.385, 0.615, 0.885):
        xs = int(u_seam * W)
        pad.line((xs, 0, xs, H), fill=(10, 11, 13), width=3)
        pbd.line((xs, 0, xs, H), fill=30, width=4)

    perf_bump = perf_bump.filter(ImageFilter.GaussianBlur(radius=0.4))
    perf_albedo.save(os.path.join(TEX_DIR, "leather_perf_albedo.png"))
    perf_bump.save(os.path.join(TEX_DIR, "leather_perf_bump.png"))

    # 3. Шпон корня ореха Vavona (Passat 3BG Highline) в пропорциях обода (1024x256)
    # Глубокий насыщенный коньячно-махагоновый кап, совпадающий со вставками торпедо Highline!
    WW, WH = 1024, 256
    wood = Image.new("RGB", (WW, WH), (62, 22, 6))
    wpx = wood.load()
    for y in range(WH):
        for x in range(WW):
            nx = (x / WW) * 16.0 * math.pi  # 8 повторов вдоль окружности -> без растяжения!
            ny = (y / WH) * 2.0 * math.pi
            warp = math.sin(nx * 0.7 + ny * 1.5) * 1.1 + math.cos(nx * 1.7 - ny * 2.3) * 0.55
            burl = (
                math.sin(nx * 1.3 + warp * 2.2) * 0.38
                + math.cos(ny * 3.0 + math.sin(nx * 2.1 + warp) * 1.8) * 0.32
                + math.sin((nx * 2.9 - ny * 4.0) + warp * 1.6) * 0.20
                + math.cos(nx * 6.5 + ny * 5.0) * 0.10
            )
            t = max(0.0, min(1.0, 0.48 + burl * 0.52))
            # Насыщенный глубокий тёмно-янтарный корень ореха Vavona
            r = int(20 + 135 * (t ** 1.45))
            g = int(6 + 52 * (t ** 1.75))
            b = int(2 + 11 * (t ** 2.1))
            wpx[x, y] = (r, g, b)
    wood = wood.filter(ImageFilter.GaussianBlur(radius=0.6))
    wood.save(os.path.join(TEX_DIR, "wood_vavona_albedo.png"))


def generate_stalk_textures():
    """Шелкографические белые пиктограммы на подрулевых переключателях VW и Audi."""
    def make_canvas():
        img = Image.new("RGB", (512, 256), (26, 27, 30))
        return img, ImageDraw.Draw(img)

    # 1. Левый переключатель поворотников + дальнего света + круиз GRA
    img, d = make_canvas()
    fnt_sm = _load_font(28, bold=True)
    fnt_xs = _load_font(22, bold=True)
    # Пиктограммы стрелок поворота ◄ ► в левой/средней части (на лопатке рычага)
    # Треугольники стрелок
    d.polygon([(70, 96), (112, 74), (112, 118)], fill=(238, 242, 248))
    d.polygon([(176, 96), (134, 74), (134, 118)], fill=(238, 242, 248))
    # Значок дальнего света (фара + 3 горизонтальных луча)
    d.pieslice((96, 148, 152, 198), start=-90, end=90, outline=(238, 242, 248), width=4)
    d.line((124, 148, 124, 198), fill=(238, 242, 248), width=4)
    for ly in (157, 173, 189):
        d.line((68, ly, 92, ly), fill=(238, 242, 248), width=4)
    # Маркировка круиз-контроля GRA правее (ближе к переключателю)
    d.text((235, 62), "RES +", fill=(230, 234, 240), font=fnt_sm)
    d.text((235, 112), "ON  OFF", fill=(220, 224, 232), font=fnt_xs)
    d.text((235, 156), "SET -", fill=(230, 234, 240), font=fnt_sm)
    img.save(os.path.join(TEX_DIR, "stalk_turn_gra.png"))

    # 2. Левый переключатель базовый (повороты + дальний без GRA)
    img, d = make_canvas()
    d.polygon([(95, 92), (142, 68), (142, 116)], fill=(238, 242, 248))
    d.polygon([(215, 92), (168, 68), (168, 116)], fill=(238, 242, 248))
    d.pieslice((135, 146, 195, 200), start=-90, end=90, outline=(238, 242, 248), width=5)
    d.line((165, 146, 165, 200), fill=(238, 242, 248), width=5)
    for ly in (156, 173, 190):
        d.line((102, ly, 129, ly), fill=(238, 242, 248), width=4)
    img.save(os.path.join(TEX_DIR, "stalk_turn_basic.png"))

    # 3. Правый переключатель стеклоочистителей + MFA (VW) и FIS (Audi)
    for fname, trip_label in [("stalk_wiper_mfa.png", "MFA"), ("stalk_wiper_fis.png", "FIS")]:
        img, d = make_canvas()
        for idx, lbl in enumerate(["HIGH", "LOW", "INT", "OFF", "1x"]):
            d.text((54, 30 + idx * 41), lbl, fill=(232, 236, 244), font=fnt_xs)
        # Пиктограмма лобового стекла со щёткой
        d.arc((200, 62, 330, 170), start=205, end=335, fill=(238, 242, 248), width=4)
        d.arc((225, 108, 305, 165), start=210, end=330, fill=(238, 242, 248), width=3)
        d.line((265, 142, 298, 86), fill=(238, 242, 248), width=5)
        # Стрелочки MFA/FIS у внешнего торца (справа!)
        d.text((385, 64), "▲", fill=(235, 239, 245), font=fnt_sm)
        d.text((374, 109), trip_label, fill=(222, 226, 234), font=fnt_xs)
        d.text((385, 152), "▼", fill=(235, 239, 245), font=fnt_sm)
        img.save(os.path.join(TEX_DIR, fname))

    # 4. Верхний левый переключатель фар Audi A4 B5 (0 / Габариты / Ближний свет)
    # Внешний торец рычага слева (u=0 -> рифление), иконки ближе к центру/справа (u=0.25..0.92)
    img, d = make_canvas()
    # Рифление захвата на внешнем левом торце
    for gx in range(36, 130, 16):
        d.line((gx, 46, gx, 210), fill=(56, 59, 66), width=5)
    # Пиктограмма ближнего света (слева от габаритов, верхнее положение)
    d.pieslice((198, 96, 258, 154), start=-90, end=90, outline=(238, 242, 248), width=5)
    d.line((228, 96, 228, 154), fill=(238, 242, 248), width=5)
    for ly in (106, 123, 140):
        d.line((164, ly + 9, 192, ly), fill=(238, 242, 248), width=4)
    # Габариты (=D C=)
    d.pieslice((316, 105, 352, 145), start=-90, end=90, outline=(238, 242, 248), width=4)
    d.pieslice((284, 105, 320, 145), start=90, end=270, outline=(238, 242, 248), width=4)
    for ly in (111, 125, 139):
        d.line((270, ly, 281, ly), fill=(238, 242, 248), width=3)
        d.line((355, ly, 366, ly), fill=(238, 242, 248), width=3)
    # Положение "0" (выкл)
    d.text((406, 100), "0", fill=(238, 242, 248), font=_load_font(46, bold=True))
    img.save(os.path.join(TEX_DIR, "stalk_light_audi_b5.png"))


def generate_all():
    generate_vw_emblems()
    generate_audi_s_badge()
    generate_airbag_textures()
    generate_mfl_textures()
    generate_leather_and_wood()
    generate_stalk_textures()
    print(f"Generated textures in {TEX_DIR}: {sorted(os.listdir(TEX_DIR))}")


if __name__ == "__main__":
    generate_all()
