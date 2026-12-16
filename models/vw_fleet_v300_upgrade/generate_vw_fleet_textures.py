# -*- coding: utf-8 -*-
"""
Генератор PBR-текстур высокого разрешения и корректных tangent-space RGB карт нормалей (v3.0.0)
для VW Golf IV Variant (1J5), VW Bora (1J2) и VW Polo III Facelift (6N2).
Все карты нормалей строго в tangent-space RGB с нейтралью (128, 128, 255) —
НИКАКИХ greyscale bump-карт, подключённых в NORMAL_MAP!
"""
import math
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(BASE_DIR, "textures")
os.makedirs(OUT_DIR, exist_ok=True)


def _font(size, bold=False):
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf" if bold else "/usr/share/fonts/truetype/freefont/FreeSans.ttf",
    ]
    for p in candidates:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def _mono_font(size, bold=True):
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationMono-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf",
    ]
    for p in candidates:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return _font(size, bold=bold)


def _height_to_normal_rgb(h, strength=1.4, tileable=True):
    """Конвертирует height map [0..1] в истинную tangent-space RGB карту нормалей (нейтраль 128,128,255)."""
    if tileable:
        dx = (np.roll(h, -1, axis=1) - np.roll(h, 1, axis=1)) * 0.5 * strength
        dy = (np.roll(h, -1, axis=0) - np.roll(h, 1, axis=0)) * 0.5 * strength
    else:
        dx = np.gradient(h, axis=1) * strength
        dy = np.gradient(h, axis=0) * strength
    nx = -dx
    ny = -dy
    nz = np.ones_like(h)
    inv_l = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    nx *= inv_l
    ny *= inv_l
    nz *= inv_l
    rgb = np.zeros((h.shape[0], h.shape[1], 3), dtype=np.uint8)
    rgb[..., 0] = np.clip((nx * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
    rgb[..., 1] = np.clip((ny * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
    rgb[..., 2] = np.clip((nz * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
    return rgb


def _tileable_fbm(H, W, octaves=5, seed=42):
    rng = np.random.default_rng(seed)
    acc = np.zeros((H, W), dtype=np.float32)
    amp = 1.0
    norm = 0.0
    fy = np.fft.fftfreq(H)[:, None]
    fx = np.fft.fftfreq(W)[None, :]
    r = np.sqrt(fx * fx + fy * fy)
    for o in range(octaves):
        f_cut = (2 ** (o + 2)) / float(min(H, W))
        phase = rng.uniform(0, 2.0 * math.pi, size=(H, W))
        spec = np.exp(-((r / max(f_cut, 1e-5)) ** 2)) * np.exp(1j * phase)
        spec[0, 0] = 0.0
        layer = np.real(np.fft.ifft2(spec)).astype(np.float32)
        layer = (layer - layer.min()) / max(layer.max() - layer.min(), 1e-6)
        acc += layer * amp
        norm += amp
        amp *= 0.52
    return acc / max(norm, 1e-6)


# ============================================================================
# 1. КОРРЕКТНЫЕ TANGENT-SPACE КАРТЫ НОРМАЛЕЙ (КОЖА, ПЛАСТИК, ТКАНЬ, ПРИЗМА, СЕТКА)
# ============================================================================
def gen_surface_normals_and_fabrics():
    S = 512
    rng = np.random.default_rng(301)

    # 1a. Мелкозернистая натуральная кожа (Voronoi pebble) -> leather_normal_v300.png
    grid_n = 40
    cell = S / float(grid_n)
    pts_x = (np.arange(grid_n)[None, :] + rng.uniform(0.16, 0.84, (grid_n, grid_n))) * cell
    pts_y = (np.arange(grid_n)[:, None] + rng.uniform(0.16, 0.84, (grid_n, grid_n))) * cell
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    gx = (xx / cell).astype(np.int32) % grid_n
    gy = (yy / cell).astype(np.int32) % grid_n
    min_d = np.full((S, S), 1e9, dtype=np.float32)
    sec_d = np.full((S, S), 1e9, dtype=np.float32)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            nx_i = (gx + dx) % grid_n
            ny_i = (gy + dy) % grid_n
            ddx = xx - pts_x[ny_i, nx_i]
            ddx = np.where(ddx > S * 0.5, ddx - S, np.where(ddx < -S * 0.5, ddx + S, ddx))
            ddy = yy - pts_y[ny_i, nx_i]
            ddy = np.where(ddy > S * 0.5, ddy - S, np.where(ddy < -S * 0.5, ddy + S, ddy))
            d = np.sqrt(ddx * ddx + ddy * ddy)
            m = d < min_d
            sec_d = np.where(m, min_d, np.minimum(sec_d, d))
            min_d = np.where(m, d, min_d)
    h_l = np.power(np.clip((sec_d - min_d) / (cell * 0.55), 0.0, 1.0), 0.45)
    h_l_img = Image.fromarray((h_l * 255).astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(radius=0.8))
    h_l_arr = np.asarray(h_l_img, dtype=np.float32) / 255.0
    Image.fromarray(_height_to_normal_rgb(h_l_arr, strength=1.15), "RGB").save(
        os.path.join(OUT_DIR, "leather_normal_v300.png")
    )

    # 1b. Soft-touch шагрень торпедо VW -> dash_grain_normal_v300.png
    h_d = _tileable_fbm(S, S, octaves=6, seed=212) * 0.35 + h_l_arr * 0.65
    Image.fromarray(_height_to_normal_rgb(h_d, strength=0.85), "RGB").save(
        os.path.join(OUT_DIR, "dash_grain_normal_v300.png")
    )

    # 1c. Ткань центров кресел VW 1J/6N2 (Anthracite micro-weave + тонкий точечный орнамент)
    y_g, x_g = np.mgrid[0:S, 0:S].astype(np.float32)
    # Плотное диагональное саржевое переплетение + микро-рябь VW Comfortline/Trendline
    twill = 0.5 + 0.5 * np.sin((x_g + y_g) * (2.0 * math.pi / 8.0))
    warp = 0.5 + 0.5 * np.sin(x_g * (2.0 * math.pi / 4.0))
    weft = 0.5 + 0.5 * np.sin(y_g * (2.0 * math.pi / 4.0))
    weave = 0.45 * twill + 0.275 * warp + 0.275 * weft
    # Тонкий геометрический штрих VW (едва заметная благородная фактура без пятен!)
    dot_x = np.cos(x_g * (2.0 * math.pi / 32.0))
    dot_y = np.cos(y_g * (2.0 * math.pi / 32.0))
    accent = np.clip((dot_x * dot_y - 0.55) / 0.45, 0.0, 1.0)
    micro = _tileable_fbm(S, S, octaves=4, seed=77)
    base_v = 0.21 + 0.055 * weave + 0.035 * (micro - 0.5) + 0.055 * accent
    rgb_f = np.zeros((S, S, 3), dtype=np.uint8)
    rgb_f[..., 0] = np.clip(base_v * 245.0, 0, 255).astype(np.uint8)
    rgb_f[..., 1] = np.clip(base_v * 252.0, 0, 255).astype(np.uint8)
    rgb_f[..., 2] = np.clip(base_v * 268.0, 0, 255).astype(np.uint8)
    Image.fromarray(rgb_f, "RGB").save(os.path.join(OUT_DIR, "fabric_weave_v300.png"))
    Image.fromarray(_height_to_normal_rgb(weave * 0.75 + micro * 0.25, strength=1.1), "RGB").save(
        os.path.join(OUT_DIR, "fabric_weave_normal_v300.png")
    )

    # 1d. Перфорированная сетка динамиков -> speaker_grille_v300.png + normal
    img_s = Image.new("RGB", (S, S), (26, 28, 32))
    h_s = Image.new("L", (S, S), 215)
    drs, dhs = ImageDraw.Draw(img_s), ImageDraw.Draw(h_s)
    pitch = 16
    r_h = 4.8
    row_h = int(round(pitch * math.sqrt(3) * 0.5))
    for row in range(-1, S // row_h + 2):
        yc = row * row_h
        xo = (pitch // 2) if (row % 2 == 1) else 0
        for col in range(-1, S // pitch + 2):
            xc = col * pitch + xo
            drs.ellipse([xc - r_h - 1, yc - r_h - 1, xc + r_h + 1, yc + r_h + 1], fill=(16, 17, 20))
            drs.ellipse([xc - r_h, yc - r_h, xc + r_h, yc + r_h], fill=(5, 6, 7))
            dhs.ellipse([xc - r_h, yc - r_h, xc + r_h, yc + r_h], fill=20)
    img_s.save(os.path.join(OUT_DIR, "speaker_grille_v300.png"))
    hs_arr = np.asarray(h_s.filter(ImageFilter.GaussianBlur(radius=1.0)), dtype=np.float32) / 255.0
    Image.fromarray(_height_to_normal_rgb(hs_arr, strength=2.4), "RGB").save(
        os.path.join(OUT_DIR, "speaker_grille_normal_v300.png")
    )

    # 1e. Оптическая призма задних фонарей Hella (ИСТИННАЯ RGB нормаль!) -> taillight_prism_normal_v300.png
    # Чёткие горизонтальные + вертикальные призматические рёбра рассеивателя
    h_p = 0.55 * np.abs(np.sin(y_g * (math.pi / 12.0))) + 0.45 * np.abs(np.sin(x_g * (math.pi / 16.0)))
    h_p_img = Image.fromarray((h_p * 255).astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(radius=0.7))
    h_p_arr = np.asarray(h_p_img, dtype=np.float32) / 255.0
    Image.fromarray(_height_to_normal_rgb(h_p_arr, strength=1.8), "RGB").save(
        os.path.join(OUT_DIR, "taillight_prism_normal_v300.png")
    )

    # 1f. Отделка Golf IV Net Optik (тёмно-графитовая микросетка) + Bora Brushed Alu/Titanium
    net = Image.new("RGB", (S, S), (32, 35, 40))
    drn = ImageDraw.Draw(net)
    for y0 in range(0, S, 16):
        for x0 in range(0, S, 16):
            off = 8 if ((y0 // 16) % 2 == 1) else 0
            drn.polygon([(x0 + off, y0 + 2), (x0 + off + 6, y0 + 8), (x0 + off, y0 + 14), (x0 + off - 6, y0 + 8)],
                        fill=(58, 63, 72), outline=(22, 24, 28))
    net.filter(ImageFilter.GaussianBlur(radius=0.4)).save(os.path.join(OUT_DIR, "net_optik_v300.png"))

    # Bora dark brushed titanium/aluminum
    streak = rng.normal(0.0, 1.0, (S, 16)).astype(np.float32)
    streak = np.array(Image.fromarray(((streak - streak.min()) / (streak.max() - streak.min()) * 255).astype(np.uint8), "L").resize((S, S), Image.BILINEAR), dtype=np.float32) / 255.0
    ba = np.clip(72 + (streak - 0.5) * 28, 0, 255)
    rgb_ba = np.stack([ba * 0.96, ba * 0.99, ba * 1.04], axis=-1).astype(np.uint8)
    Image.fromarray(rgb_ba, "RGB").save(os.path.join(OUT_DIR, "bora_brushed_alu_v300.png"))


# ============================================================================
# 2. ПРИБОРНЫЕ ПАНЕЛИ VW С КУЛЬТОВОЙ СИНЕ-КРАСНОЙ ПОДСВЕТКОЙ (GOLF 4, BORA, POLO 6N2)
# ============================================================================
def _draw_dial(dr, cx, cy, r, vals, red_from_idx, needle_frac, label, sublabel,
               blue_col=(48, 128, 255), accent_silver=False):
    # Чёрный циферблат с тонкой серебристой/синей каймой
    if accent_silver:
        dr.ellipse([cx - r - 6, cy - r - 6, cx + r + 6, cy + r + 6], fill=(165, 174, 186), outline=(215, 222, 232), width=2)
    dr.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(8, 10, 15), outline=(45, 58, 82), width=3)
    # Тонкое внутреннее синее свечение по краю шкалы
    dr.ellipse([cx - r + 6, cy - r + 6, cx + r - 6, cy + r - 6], outline=(26, 72, 165), width=2)

    a_start = 135.0
    a_span = 270.0
    n_major = len(vals)
    # Мелкие деления
    total_sub = (n_major - 1) * 4
    for i in range(total_sub + 1):
        frac = i / float(total_sub)
        ang = math.radians(a_start + frac * a_span)
        is_maj = (i % 4 == 0)
        is_mid = (i % 2 == 0) and not is_maj
        maj_idx = i / 4.0
        col = (242, 42, 42) if (red_from_idx is not None and maj_idx >= red_from_idx) else blue_col
        r0 = r - (18 if is_maj else (13 if is_mid else 9))
        r1 = r - 5
        w = 4 if is_maj else 2
        dr.line([cx + r0 * math.cos(ang), cy + r0 * math.sin(ang),
                 cx + r1 * math.cos(ang), cy + r1 * math.sin(ang)], fill=col, width=w)

    # Крупные цифры шкалы (синие VW!) — уменьшаем кегль для 3-значного спидометра (0 перекрытий!)
    f_num = _font(int(r * (0.145 if n_major > 8 else 0.22)), bold=True)
    for idx, txt in enumerate(vals):
        frac = idx / float(n_major - 1)
        ang = math.radians(a_start + frac * a_span)
        rt = r - (34 if n_major > 8 else 36)
        tx = cx + rt * math.cos(ang)
        ty = cy + rt * math.sin(ang)
        col = (245, 52, 48) if (red_from_idx is not None and idx >= red_from_idx) else (85, 165, 255)
        bb = dr.textbbox((0, 0), txt, font=f_num)
        dr.text((tx - (bb[2] - bb[0]) * 0.5, ty - (bb[3] - bb[1]) * 0.55), txt, fill=col, font=f_num)

    # Подписи шкалы
    f_sub = _font(int(r * 0.13), bold=True)
    bb = dr.textbbox((0, 0), label, font=f_sub)
    dr.text((cx - (bb[2] - bb[0]) * 0.5, cy - r * 0.36), label, fill=(130, 175, 245), font=f_sub)

    # Нижнее синее ЖК-окошко (часы / пробег)
    if sublabel:
        bw, bh = int(r * 0.86), int(r * 0.25)
        by = int(cy + r * 0.44)
        dr.rounded_rectangle([cx - bw // 2, by - bh // 2, cx + bw // 2, by + bh // 2],
                             radius=4, fill=(16, 46, 128), outline=(58, 122, 230), width=2)
        f_lcd = _mono_font(int(r * 0.16), bold=True)
        bb = dr.textbbox((0, 0), sublabel, font=f_lcd)
        dr.text((cx - (bb[2] - bb[0]) * 0.5, by - (bb[3] - bb[1]) * 0.58), sublabel, fill=(175, 222, 255), font=f_lcd)

    # Яркая красная стрелка VW
    ang_n = math.radians(a_start + needle_frac * a_span)
    x_tip = cx + (r - 14) * math.cos(ang_n)
    y_tip = cy + (r - 14) * math.sin(ang_n)
    x_tail = cx - 22 * math.cos(ang_n)
    y_tail = cy - 22 * math.sin(ang_n)
    dr.line([x_tail, y_tail, x_tip, y_tip], fill=(255, 42, 34), width=6)
    dr.line([cx, cy, x_tip, y_tip], fill=(255, 110, 88), width=2)
    # Центральный колпачок стрелки
    dr.ellipse([cx - 15, cy - 15, cx + 15, cy + 15], fill=(28, 30, 36), outline=(120, 128, 140), width=2)
    dr.ellipse([cx - 8, cy - 8, cx + 8, cy + 8], fill=(16, 18, 22))


def _draw_small_gauge(dr, cx, cy, r, vals, needle_frac, icon_txt, blue_col=(60, 145, 255)):
    dr.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(8, 10, 15), outline=(45, 56, 78), width=2)
    a0, a1 = 195.0, 345.0
    for i in range(9):
        frac = i / 8.0
        ang = math.radians(a0 + frac * (a1 - a0))
        col = (245, 48, 42) if (i == 8 and "°C" in icon_txt) or (i == 0 and "1/1" in vals[-1]) else blue_col
        r0 = r - (12 if i % 4 == 0 else 8)
        dr.line([cx + r0 * math.cos(ang), cy + r0 * math.sin(ang),
                 cx + (r - 3) * math.cos(ang), cy + (r - 3) * math.sin(ang)], fill=col, width=3 if i % 4 == 0 else 2)
    f_s = _font(14, bold=True)
    for idx, t in enumerate(vals):
        ang = math.radians(a0 + (idx / float(len(vals) - 1)) * (a1 - a0))
        tx = cx + (r - 22) * math.cos(ang)
        ty = cy + (r - 22) * math.sin(ang)
        bb = dr.textbbox((0, 0), t, font=f_s)
        dr.text((tx - (bb[2] - bb[0]) * 0.5, ty - (bb[3] - bb[1]) * 0.5), t, fill=(105, 175, 255), font=f_s)
    bb = dr.textbbox((0, 0), icon_txt, font=_font(15, bold=True))
    dr.text((cx - (bb[2] - bb[0]) * 0.5, cy + 12), icon_txt, fill=(155, 195, 248), font=_font(15, bold=True))
    ang_n = math.radians(a0 + needle_frac * (a1 - a0))
    dr.line([cx, cy, cx + (r - 9) * math.cos(ang_n), cy + (r - 9) * math.sin(ang_n)], fill=(255, 42, 34), width=4)
    dr.ellipse([cx - 8, cy - 8, cx + 8, cy + 8], fill=(24, 26, 30), outline=(105, 112, 122), width=2)


def gen_clusters():
    # 1. Golf IV 1J (1999) — классический сине-красный 1J щиток (0..6000 RPM TDI, 0..260 km/h, MFA)
    for fname, is_bora, odo, cons in [
        ("cluster_golf4_v300.png", False, "124 850", "5.4 l/100"),
        ("cluster_bora_v300.png",  True,  "098 420", "5.1 l/100"),
    ]:
        W, H = 1024, 384
        img = Image.new("RGB", (W, H), (10, 12, 16))
        dr = ImageDraw.Draw(img)
        dr.rounded_rectangle([6, 6, W - 6, H - 6], radius=18, fill=(12, 14, 18), outline=(42, 46, 54), width=3)

        # Координаты строго совпадают с 3D-кольцами в геометрии:
        # u = 0.5 + dx / 0.305 -> Tach dx=-0.088 -> cx=217; Speedo dx=+0.088 -> cx=807
        _draw_dial(dr, 217, 196, 144, ["0", "1", "2", "3", "4", "5", "6"], 5, 0.145,
                   "1/min x1000", "14:25", accent_silver=is_bora)
        _draw_dial(dr, 807, 196, 144, ["0", "20", "40", "60", "80", "100", "120", "140", "160", "180", "200", "220", "240", "260"],
                   None, 0.01, "km/h", odo, accent_silver=is_bora)
        # Малые верхние шкалы: Temp & Fuel (dx=-0.028/+0.028 -> cx=418 / 606, cy=104)
        _draw_small_gauge(dr, 434, 102, 58, ["50", "90", "130"], 0.50, "°C")
        _draw_small_gauge(dr, 590, 102, 58, ["R", "1/2", "1/1"], 0.72, "FUEL")

        # Центральный MFA дисплей VW (красно-янтарный dot-matrix!)
        dr.rounded_rectangle([442, 178, 582, 326], radius=8, fill=(22, 8, 8), outline=(72, 32, 32), width=2)
        f_mfa_big = _mono_font(22, bold=True)
        f_mfa_sm = _mono_font(16, bold=True)
        dr.text((460, 190), "18.5°C", fill=(255, 68, 42), font=f_mfa_big)
        dr.line([452, 224, 572, 224], fill=(165, 36, 26), width=2)
        dr.text((456, 236), cons, fill=(255, 72, 44), font=f_mfa_sm)
        dr.text((456, 262), "640 km", fill=(255, 72, 44), font=f_mfa_sm)
        dr.text((458, 292), "1.9 TDI", fill=(255, 110, 58), font=f_mfa_sm)

        # Контрольные пиктограммы
        dr.ellipse([458, 342, 476, 360], fill=(34, 215, 75))   # габариты/поворот
        dr.ellipse([503, 342, 521, 360], fill=(245, 165, 25))  # ESP/свечи
        dr.ellipse([548, 342, 566, 360], fill=(245, 42, 38))   # ручник

        img.save(os.path.join(OUT_DIR, fname))

    # 2. VW Polo III Facelift (6N2, 2000) — культовые 2 глубоких круглых колодца (стиль Lupo/6N2!)
    W, H = 1024, 384
    img = Image.new("RGB", (W, H), (10, 12, 16))
    dr = ImageDraw.Draw(img)
    dr.rounded_rectangle([6, 6, W - 6, H - 6], radius=18, fill=(12, 14, 18), outline=(42, 46, 54), width=3)
    # 2 больших колодца строго под трубами 6N2 (dx = +-0.088 на ширине 0.288 -> cx = 200 и 824!)
    _draw_dial(dr, 200, 192, 152, ["0", "1", "2", "3", "4", "5", "6"], 5, 0.145,
               "1/min x1000", "14:25", accent_silver=True)
    _draw_dial(dr, 824, 192, 152, ["0", "20", "40", "60", "80", "100", "120", "140", "160", "180", "200", "220"],
               None, 0.01, "km/h", "084 310", accent_silver=True)
    # Центральный мостик 6N2: компактные Temp + Fuel + полоса контрольных ламп!
    _draw_small_gauge(dr, 444, 134, 52, ["50", "90", "130"], 0.50, "°C")
    _draw_small_gauge(dr, 580, 134, 52, ["R", "1/2", "1/1"], 0.68, "FUEL")
    dr.rounded_rectangle([418, 224, 606, 318], radius=8, fill=(14, 16, 22), outline=(48, 54, 66), width=2)
    # Лампы: зелёные поворотники, синий дальний, красный ручник, жёлтый TDI
    dr.polygon([(442, 248), (464, 238), (464, 258)], fill=(45, 220, 82))
    dr.polygon([(582, 248), (560, 238), (560, 258)], fill=(45, 220, 82))
    dr.ellipse([498, 236, 526, 260], fill=(38, 118, 255))
    dr.text((442, 276), "(P)  ABS  1.4 TDI", fill=(240, 62, 48), font=_mono_font(16, bold=True))
    img.save(os.path.join(OUT_DIR, "cluster_polo6n2_v300.png"))


# ============================================================================
# 3. АУДИО, КЛИМАТ, ПЕРЕКЛЮЧАТЕЛИ И КПП VW (1J & 6N2)
# ============================================================================
def gen_center_stack_and_switches():
    # 3a. VW Gamma V + 1-DIN VW CD Player (Golf IV / Bora) -> gamma_cd_1j_v300.png
    W, H = 1024, 512
    img = Image.new("RGB", (W, H), (22, 24, 28))
    dr = ImageDraw.Draw(img)
    # Верхний 1-DIN: VW CD Player
    dr.rounded_rectangle([14, 14, W - 14, 244], radius=12, fill=(28, 30, 35), outline=(62, 66, 74), width=3)
    dr.rounded_rectangle([120, 42, W - 120, 74], radius=8, fill=(8, 9, 11), outline=(72, 76, 84), width=2)
    dr.text((W // 2 - 115, 86), "VOLKSWAGEN  CD  PLAYER", fill=(190, 196, 206), font=_font(20, bold=True))
    # Синее окошко CD + красные кнопки
    dr.rounded_rectangle([260, 126, 764, 198], radius=8, fill=(18, 56, 175), outline=(65, 132, 245), width=2)
    dr.text((312, 144), "CD 01   TR 04   02:18", fill=(185, 226, 255), font=_mono_font(30, bold=True))
    for i, lbl in enumerate(["EJECT", "RDM", "SCAN", "MIX", "<<" , ">>"]):
        bx = 52 + i * 158
        dr.rounded_rectangle([bx, 206, bx + 116, 234], radius=5, fill=(36, 38, 44), outline=(78, 42, 42), width=2)
        dr.text((bx + 26, 211), lbl, fill=(242, 68, 52), font=_font(16, bold=True))

    # Нижний 1-DIN: VW Gamma V (кассетная дека + синий дисплей + красная подсветка кнопок!)
    dr.rounded_rectangle([14, 260, W - 14, H - 14], radius=12, fill=(26, 28, 33), outline=(62, 66, 74), width=3)
    # Левый и правый поворотные энкодеры
    for rx, rl in [(92, "VOL"), (W - 92, "TUNE")]:
        dr.ellipse([rx - 52, 326, rx + 52, 430], fill=(16, 18, 22), outline=(85, 90, 98), width=4)
        dr.ellipse([rx - 38, 340, rx + 38, 416], fill=(32, 35, 40), outline=(58, 62, 70), width=2)
        dr.text((rx - 22, 438), rl, fill=(235, 65, 50), font=_font(16, bold=True))
    # Щель кассеты сверху
    dr.rounded_rectangle([210, 278, 814, 316], radius=6, fill=(14, 15, 18), outline=(66, 70, 78), width=2)
    dr.text((438, 286), "GAMMA  RDS", fill=(180, 186, 198), font=_font(20, bold=True))
    # Культовый синий ЖК-дисплей VW Gamma!
    dr.rounded_rectangle([196, 330, 828, 414], radius=8, fill=(20, 62, 195), outline=(74, 145, 255), width=3)
    dr.text((238, 346), "NDR 2   92.1 MHz   TP", fill=(195, 232, 255), font=_mono_font(34, bold=True))
    dr.text((238, 386), "FM1   STEREO   RDS   TA", fill=(135, 195, 255), font=_mono_font(18, bold=True))
    # Нижний ряд 6 красных кнопок пресетов
    for i in range(6):
        bx = 198 + i * 106
        dr.rounded_rectangle([bx, 428, bx + 92, 476], radius=6, fill=(36, 38, 44), outline=(82, 42, 42), width=2)
        dr.text((bx + 36, 438), str(i + 1), fill=(248, 66, 50), font=_font(24, bold=True))
    img.save(os.path.join(OUT_DIR, "gamma_cd_1j_v300.png"))

    # 3b. VW Climatronic 1J (синий дисплей + красные кнопки!) -> climatronic_1j_v300.png
    W, H = 1024, 384
    img = Image.new("RGB", (W, H), (22, 24, 28))
    dr = ImageDraw.Draw(img)
    dr.rounded_rectangle([14, 14, W - 14, H - 14], radius=14, fill=(26, 28, 33), outline=(64, 68, 76), width=3)
    # Культовый ярко-синий ЖК-дисплей Climatronic по центру
    dr.rounded_rectangle([240, 44, 784, 224], radius=10, fill=(18, 66, 208), outline=(78, 152, 255), width=3)
    dr.text((272, 66), "21.5°C", fill=(210, 238, 255), font=_mono_font(62, bold=True))
    dr.text((540, 68), "AUTO", fill=(210, 238, 255), font=_font(36, bold=True))
    dr.text((540, 114), "OUT 18.5°C", fill=(150, 206, 255), font=_mono_font(22, bold=True))
    # Полоски скорости вентилятора
    for k in range(7):
        col = (205, 236, 255) if k < 4 else (38, 92, 185)
        dr.rectangle([280 + k * 24, 166 - k * 4, 296 + k * 24, 202], fill=col)
    dr.text((480, 174), "CLIMATRONIC", fill=(165, 212, 255), font=_font(20, bold=True))
    # Левые и правые красные/синие кнопки температуры и вентилятора
    for (x0, y0, x1, y1, txt, col) in [
        (48,  52, 208, 130, "TEMP +", (248, 66, 52)),
        (48, 144, 208, 222, "TEMP -", (72, 155, 255)),
        (816, 52, 976, 130, "FAN +",  (248, 66, 52)),
        (816,144, 976, 222, "FAN -",  (248, 66, 52)),
    ]:
        dr.rounded_rectangle([x0, y0, x1, y1], radius=8, fill=(36, 38, 44), outline=(76, 78, 86), width=2)
        dr.text((x0 + 30, y0 + 24), txt, fill=col, font=_font(24, bold=True))
    # Нижний ряд режимов
    for i, lbl in enumerate(["AUTO", "ECON", "DEFROST", "RECIRC", "OFF"]):
        bx = 48 + i * 190
        dr.rounded_rectangle([bx, 256, bx + 168, 336], radius=8, fill=(36, 38, 44), outline=(78, 44, 44), width=2)
        dr.text((bx + 26, 282), lbl, fill=(248, 70, 54), font=_font(22, bold=True))
    img.save(os.path.join(OUT_DIR, "climatronic_1j_v300.png"))

    # 3c. VW Polo 6N2 Beta V Head Unit (1-DIN) -> polo6n2_beta_v300.png
    W, H = 1024, 340
    img = Image.new("RGB", (W, H), (22, 24, 28))
    dr = ImageDraw.Draw(img)
    dr.rounded_rectangle([12, 12, W - 12, H - 12], radius=12, fill=(26, 28, 33), outline=(64, 68, 76), width=3)
    for rx, rl in [(92, "PWR/VOL"), (W - 92, "SEEK")]:
        dr.ellipse([rx - 52, 92, rx + 52, 196], fill=(16, 18, 22), outline=(86, 92, 100), width=4)
        dr.ellipse([rx - 36, 108, rx + 36, 180], fill=(32, 35, 40), outline=(58, 62, 70), width=2)
        dr.text((rx - 34, 212), rl, fill=(240, 68, 52), font=_font(16, bold=True))
    dr.rounded_rectangle([206, 36, 818, 78], radius=6, fill=(12, 14, 17), outline=(68, 72, 80), width=2)
    dr.text((436, 46), "BETA   RDS", fill=(185, 192, 204), font=_font(22, bold=True))
    dr.rounded_rectangle([196, 98, 828, 196], radius=8, fill=(20, 62, 198), outline=(76, 148, 255), width=3)
    dr.text((238, 118), "WDR 2   99.2 MHz   TP", fill=(198, 234, 255), font=_mono_font(34, bold=True))
    dr.text((238, 162), "FM1   STEREO   RDS", fill=(140, 198, 255), font=_mono_font(18, bold=True))
    for i in range(6):
        bx = 198 + i * 106
        dr.rounded_rectangle([bx, 224, bx + 92, 288], radius=6, fill=(36, 38, 44), outline=(84, 42, 42), width=2)
        dr.text((bx + 35, 240), str(i + 1), fill=(248, 68, 52), font=_font(28, bold=True))
    img.save(os.path.join(OUT_DIR, "polo6n2_beta_v300.png"))

    # 3d. VW Polo 6N2 Rotary Climate Control Faceplate (3 аутентичные шкалы вокруг 3D-крутилок!) -> polo6n2_hvac_rotary_v300.png
    W, H = 1024, 384
    img = Image.new("RGB", (W, H), (22, 24, 28))
    dr = ImageDraw.Draw(img)
    dr.rounded_rectangle([12, 12, W - 12, H - 12], radius=14, fill=(28, 30, 35), outline=(64, 68, 76), width=3)
    centers = [184, 512, 840]
    cy = 180
    r_arc = 112
    # 1) Температура (синяя -> белая -> красная дуга!)
    cx = centers[0]
    for k in range(36):
        t = k / 35.0
        a0 = 145 + t * 250
        col = (int(40 + 210 * t), int(125 - 70 * abs(t - 0.5) * 2), int(250 - 210 * t))
        dr.arc([cx - r_arc, cy - r_arc, cx + r_arc, cy + r_arc], a0, a0 + 8, fill=col, width=16)
    dr.ellipse([cx - 84, cy - 84, cx + 84, cy + 84], fill=(16, 18, 22), outline=(58, 62, 70), width=3)
    # 2) Вентилятор (0-1-2-3-4 с красной подсветкой!)
    cx = centers[1]
    dr.ellipse([cx - 84, cy - 84, cx + 84, cy + 84], fill=(16, 18, 22), outline=(58, 62, 70), width=3)
    for idx, lbl in enumerate(["0", "1", "2", "3", "4"]):
        ang = math.radians(160 + idx * 55)
        tx = cx + (r_arc + 8) * math.cos(ang)
        ty = cy + (r_arc + 8) * math.sin(ang)
        dr.text((tx - 10, ty - 14), lbl, fill=(246, 68, 52), font=_font(28, bold=True))
    # 3) Направление обдува (лицо / ноги / стекло)
    cx = centers[2]
    dr.ellipse([cx - 84, cy - 84, cx + 84, cy + 84], fill=(16, 18, 22), outline=(58, 62, 70), width=3)
    for idx, lbl in enumerate(["FACE", "MIX", "FEET", "DEF"]):
        ang = math.radians(170 + idx * 66)
        tx = cx + (r_arc + 10) * math.cos(ang)
        ty = cy + (r_arc + 10) * math.sin(ang)
        dr.text((tx - 24, ty - 11), lbl, fill=(242, 72, 54), font=_font(20, bold=True))
    # Нижние кнопки AC и рециркуляции
    for bx, lbl, col in [(336, "A/C", (75, 165, 255)), (548, "RECIRC", (248, 165, 40))]:
        dr.rounded_rectangle([bx, 304, bx + 140, 356], radius=8, fill=(36, 38, 44), outline=(76, 80, 88), width=2)
        dr.text((bx + 26, 316), lbl, fill=col, font=_font(24, bold=True))
    img.save(os.path.join(OUT_DIR, "polo6n2_hvac_rotary_v300.png"))

    # 3e. Верхний ряд кнопок 1J (Подогрев L, ESP, Аварийка, Обогрев стекла, Подогрев R) -> upper_switches_1j_v300.png
    W, H = 1024, 220
    img = Image.new("RGB", (W, H), (22, 24, 28))
    dr = ImageDraw.Draw(img)
    sw = W // 5
    for i in range(5):
        x0, x1 = i * sw + 10, (i + 1) * sw - 10
        y0, y1 = 16, H - 16
        cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
        if i == 2:
            dr.rounded_rectangle([x0, y0, x1, y1], radius=14, fill=(198, 22, 22), outline=(245, 76, 68), width=4)
            dr.polygon([(cx, cy - 48), (cx - 52, cy + 40), (cx + 52, cy + 40)], outline=(255, 246, 246), width=8)
            dr.polygon([(cx, cy - 22), (cx - 24, cy + 24), (cx + 24, cy + 24)], outline=(255, 246, 246), width=5)
        else:
            dr.rounded_rectangle([x0, y0, x1, y1], radius=12, fill=(32, 35, 40), outline=(68, 72, 80), width=3)
            if i in (0, 4):
                dr.rounded_rectangle([x0 + 18, y0 + 18, x0 + 62, y1 - 18], radius=6, fill=(14, 15, 18), outline=(56, 60, 66), width=2)
                for r_i in range(5):
                    yy = y0 + 30 + r_i * 28
                    dr.line([x0 + 24, yy, x0 + 56, yy], fill=(48, 52, 58), width=4)
                dr.text((x0 + 74, cy - 16), "SEAT", fill=(242, 66, 50), font=_font(22, bold=True))
            elif i == 1:
                dr.text((cx - 42, cy - 26), "ESP", fill=(246, 68, 52), font=_font(42, bold=True))
                dr.rectangle([cx - 30, y1 - 36, cx + 30, y1 - 24], fill=(245, 165, 32))
            elif i == 3:
                dr.rounded_rectangle([cx - 48, cy - 32, cx + 48, cy + 24], radius=6, outline=(246, 68, 52), width=5)
                for k in (-22, 0, 22):
                    dr.line([cx + k, cy + 42, cx + k - 6, cy + 6, cx + k + 6, cy - 20, cx + k, cy - 44], fill=(246, 68, 52), width=5)
    img.save(os.path.join(OUT_DIR, "upper_switches_1j_v300.png"))

    # 3f. Панель переключателя фар VW (Euro rotary 0 / габариты / ближний + корректор) -> headlight_switch_vw_v300.png
    W, H = 512, 512
    img = Image.new("RGB", (W, H), (22, 24, 28))
    dr = ImageDraw.Draw(img)
    dr.rounded_rectangle([12, 12, W - 12, H - 12], radius=24, fill=(26, 28, 32), outline=(54, 58, 64), width=4)
    cx, cy, r = 188, 270, 126
    dr.ellipse([cx - r - 18, cy - r - 18, cx + r + 18, cy + r + 18], fill=(16, 18, 21), outline=(66, 70, 76), width=3)
    dr.ellipse([cx - r + 14, cy - r + 14, cx + r - 14, cy + r - 14], fill=(28, 30, 34), outline=(52, 56, 62), width=2)
    dr.text((cx - 86, cy - 110), "0", fill=(242, 62, 48), font=_font(34, bold=True))
    dr.ellipse([cx - 22, cy - 122, cx - 4, cy - 104], outline=(100, 235, 115), width=3)
    dr.ellipse([cx + 4, cy - 122, cx + 22, cy - 104], outline=(100, 235, 115), width=3)
    dr.arc([cx + 48, cy - 108, cx + 82, cy - 78], 270, 90, fill=(245, 70, 50), width=4)
    for k in range(3):
        dr.line([cx + 84, cy - 102 + k * 9, cx + 102, cy - 97 + k * 9], fill=(245, 70, 50), width=3)
    for rx, sym in [(368, "DIM"), (442, "LVL")]:
        dr.rounded_rectangle([rx - 22, 160, rx + 22, 375], radius=8, fill=(14, 15, 18), outline=(58, 62, 68), width=2)
        for k in range(14):
            yy = 174 + k * 14
            dr.line([rx - 14, yy, rx + 14, yy], fill=(44, 48, 54), width=3)
        if sym == "DIM":
            dr.ellipse([rx - 12, 108, rx + 12, 132], outline=(242, 65, 48), width=3)
        else:
            for ni, nt in enumerate(["0", "1", "2", "3"]):
                dr.text((rx - 34, 185 + ni * 44), nt, fill=(220, 224, 232), font=_font(20, bold=True))
    img.save(os.path.join(OUT_DIR, "headlight_switch_vw_v300.png"))

    # 3g. Схема 5-МКПП на набалдашнике рычага (R 1 3 5 / 2 4) -> shifter_cap_5spd_v300.png
    S = 256
    img = Image.new("RGB", (S, S), (18, 19, 22))
    dr = ImageDraw.Draw(img)
    dr.ellipse([10, 10, S - 10, S - 10], fill=(20, 22, 26), outline=(195, 200, 210), width=8)
    dr.ellipse([22, 22, S - 22, S - 22], fill=(16, 17, 20), outline=(72, 76, 84), width=2)
    # Сетка 5-ст. КПП VW (R 1 3 5 сверху, 2 4 снизу!)
    c_line = (228, 232, 238)
    xs = [64, 104, 148, 192]
    dr.line([xs[0], 132, xs[3], 132], fill=c_line, width=6)
    dr.line([xs[0], 86, xs[0], 132], fill=(235, 68, 54), width=6)  # R
    dr.line([xs[1], 86, xs[1], 178], fill=c_line, width=6)         # 1-2
    dr.line([xs[2], 86, xs[2], 178], fill=c_line, width=6)         # 3-4
    dr.line([xs[3], 86, xs[3], 132], fill=c_line, width=6)         # 5
    f_g = _font(28, bold=True)
    for x, t, col in [(xs[0], "R", (245, 72, 56)), (xs[1], "1", c_line), (xs[2], "3", c_line), (xs[3], "5", c_line)]:
        dr.text((x - 9, 48), t, fill=col, font=f_g)
    for x, t in [(xs[1], "2"), (xs[2], "4")]:
        dr.text((x - 9, 184), t, fill=c_line, font=f_g)
    img.save(os.path.join(OUT_DIR, "shifter_cap_5spd_v300.png"))

    # 3h. Иконки дверного блока кнопок ЭСП -> door_switches_vw_v300.png
    W, H = 512, 256
    img = Image.new("RGB", (W, H), (22, 24, 28))
    dr = ImageDraw.Draw(img)
    for i in range(4):
        x0 = 18 + i * 94
        dr.rounded_rectangle([x0, 28, x0 + 78, 228], radius=10, fill=(32, 34, 40), outline=(68, 72, 80), width=3)
        dr.rectangle([x0 + 20, 76, x0 + 58, 136], outline=(245, 68, 52), width=4)
        dr.line([x0 + 20, 106, x0 + 58, 106], fill=(245, 68, 52), width=3)
    dr.rounded_rectangle([404, 34, 492, 118], radius=10, fill=(34, 36, 42), outline=(72, 76, 84), width=3)
    dr.text((422, 60), "LOCK", fill=(245, 68, 52), font=_font(20, bold=True))
    dr.rounded_rectangle([404, 138, 492, 222], radius=10, fill=(34, 36, 42), outline=(72, 76, 84), width=3)
    dr.text((414, 164), "L 0 R", fill=(245, 68, 52), font=_font(22, bold=True))
    img.save(os.path.join(OUT_DIR, "door_switches_vw_v300.png"))


# ============================================================================
# 4. ЕВРОПЕЙСКИЕ НОМЕРНЫЕ ЗНАКИ (D + WOB ...) + КОРРЕКТНАЯ RGB КАРТА НОРМАЛЕЙ!
# ============================================================================
def gen_license_plates():
    plates = [
        ("plate_golf4v_v300.png", "plate_golf4v_normal_v300.png", "WOB", "G4 199"),
        ("plate_bora_v300.png",   "plate_bora_normal_v300.png",   "WOB", "BO 200"),
        ("plate_polo3_v300.png",  "plate_polo3_normal_v300.png",  "WOB", "P3 200"),
    ]
    W, H = 1024, 224
    for col_f, norm_f, city, rest in plates:
        img = Image.new("RGB", (W, H), (242, 244, 247))
        hm = Image.new("L", (W, H), 128)
        dr = ImageDraw.Draw(img)
        dh = ImageDraw.Draw(hm)

        # Чёрная штампованная рамка по периметру
        dr.rounded_rectangle([6, 6, W - 6, H - 6], radius=18, outline=(18, 20, 24), width=10)
        dh.rounded_rectangle([6, 6, W - 6, H - 6], radius=18, outline=220, width=12)

        # Синяя европолоса "D" слева
        dr.rounded_rectangle([12, 12, 108, H - 12], radius=10, fill=(14, 52, 148))
        # Кольцо из 12 жёлтых звёздочек ЕС
        for k in range(12):
            a = 2.0 * math.pi * k / 12.0
            sx = 60 + 26 * math.cos(a)
            sy = 66 + 26 * math.sin(a)
            dr.ellipse([sx - 3.2, sy - 3.2, sx + 3.2, sy + 3.2], fill=(246, 212, 34))
        dr.text((38, 122), "D", fill=(245, 248, 252), font=_font(68, bold=True))

        # Город (WOB) + наклейки TÜV и земли Нижняя Саксония + буквы/цифры (с чистым отступом от краёв!)
        f_pl = _font(112, bold=True)
        dr.text((124, 48), city, fill=(16, 18, 22), font=f_pl)
        dh.text((124, 48), city, fill=235, font=f_pl)

        # Наклейки TÜV (верх) и герб Вольфсбурга/Нижней Саксонии (низ)
        dr.ellipse([434, 44, 482, 92], fill=(216, 166, 36), outline=(45, 40, 24), width=3)
        dr.ellipse([432, 120, 484, 172], fill=(208, 36, 32), outline=(190, 195, 204), width=3)
        dr.ellipse([445, 133, 471, 159], fill=(240, 242, 246))

        dr.text((502, 48), rest, fill=(16, 18, 22), font=f_pl)
        dh.text((502, 48), rest, fill=235, font=f_pl)

        img.save(os.path.join(OUT_DIR, col_f))
        h_arr = np.asarray(hm.filter(ImageFilter.GaussianBlur(radius=1.5)), dtype=np.float32) / 255.0
        Image.fromarray(_height_to_normal_rgb(h_arr, strength=1.5, tileable=False), "RGB").save(
            os.path.join(OUT_DIR, norm_f)
        )


def main():
    gen_surface_normals_and_fabrics()
    gen_clusters()
    gen_center_stack_and_switches()
    gen_license_plates()
    files = sorted(os.listdir(OUT_DIR))
    print(f"Generated {len(files)} v300 textures in {OUT_DIR}:")
    for f in files:
        im = Image.open(os.path.join(OUT_DIR, f))
        print(f"  {f:36s} {im.size} {im.mode}")


if __name__ == "__main__":
    main()
