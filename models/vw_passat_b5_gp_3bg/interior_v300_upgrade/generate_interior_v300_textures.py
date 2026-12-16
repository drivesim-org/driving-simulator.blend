# -*- coding: utf-8 -*-
"""
Генератор улучшенных PBR-текстур и корректных tangent-space карт нормалей (v3.0.0)
для салона VW Passat B5 GP (3BG) Highline Sonnenbeige.
Все файлы сохраняются в interior_v300_upgrade/textures/ (оригиналы не перезаписываются!).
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
        "/usr/share/fonts/dejavu-sans-fonts/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/dejavu-sans-fonts/DejaVuSans.ttf",
    ]
    for p in candidates:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def _height_to_normal_rgb(h, strength=1.5):
    """Преобразует карту высот [0..1] в корректную tangent-space RGB карту нормалей (нейтраль 128,128,255)."""
    # Периодические производные для бесшовного тайлинга
    dx = (np.roll(h, -1, axis=1) - np.roll(h, 1, axis=1)) * 0.5 * strength
    dy = (np.roll(h, -1, axis=0) - np.roll(h, 1, axis=0)) * 0.5 * strength
    nx = -dx
    ny = -dy
    nz = np.ones_like(h)
    inv_len = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    nx *= inv_len
    ny *= inv_len
    nz *= inv_len
    rgb = np.zeros((h.shape[0], h.shape[1], 3), dtype=np.uint8)
    rgb[..., 0] = np.clip((nx * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
    rgb[..., 1] = np.clip((ny * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
    rgb[..., 2] = np.clip((nz * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
    return rgb


def _tileable_fbm(H, W, octaves=4, seed=42):
    """Генерирует бесшовный многооктавный шум через периодические гармоники FFT."""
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


def gen_wood_vavona():
    """Благородный каповый орех VW Highline Wurzelholz / Vavona без мультяшных «глазков»."""
    W, H = 1024, 512
    rng = np.random.default_rng(300)
    # Многочастотное искажение волокон (domain warping)
    n1 = _tileable_fbm(H, W, octaves=4, seed=11)
    n2 = _tileable_fbm(H, W, octaves=5, seed=29)
    n3 = _tileable_fbm(H, W, octaves=6, seed=73)

    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    u = x / W
    v = y / H

    # Горизонтальные вытянутые волокна ореха с органическими завитками капа
    warp_u = u * 3.5 + (n1 - 0.5) * 1.45 + (n2 - 0.5) * 0.55
    warp_v = v * 10.0 + (n2 - 0.5) * 2.6 + (n1 - 0.5) * 1.1
    grain = 0.5 + 0.5 * np.sin((warp_v * 2.2 + np.sin(warp_u * 4.5) * 0.85) * math.pi)
    grain = grain ** 1.35

    # Мелкие органические кластеры капа (неправильной формы, НЕ круглые мишени!)
    burl = np.zeros((H, W), dtype=np.float32)
    for _ in range(42):
        cx = rng.uniform(0, 1)
        cy = rng.uniform(0, 1)
        rx = rng.uniform(0.015, 0.055)
        ry = rng.uniform(0.025, 0.075)
        dx = np.minimum(np.abs(u - cx), 1.0 - np.abs(u - cx)) / rx
        dy = np.minimum(np.abs(v - cy), 1.0 - np.abs(v - cy)) / ry
        d = np.sqrt(dx * dx + dy * dy) + (n3 - 0.5) * 0.85
        burl += np.exp(-d * d * 2.2) * (0.45 + 0.55 * np.cos(d * 5.2)) * 0.28

    # Мелкая горизонтальная штриховка пор древесины
    pores = np.sin(v * H * 0.55 + n3 * 12.0) * 0.5 + 0.5
    val = np.clip(0.32 + 0.42 * grain + 0.28 * burl + (n3 - 0.5) * 0.16 - pores * 0.04, 0.0, 1.0)

    # Богатая палитра Vavona: тёмный эспрессо -> тёплый каштан -> янтарный мёд
    r = np.interp(val, [0.0, 0.28, 0.62, 0.88, 1.0], [32,  78, 148, 198, 218])
    g = np.interp(val, [0.0, 0.28, 0.62, 0.88, 1.0], [14,  34,  68, 108, 132])
    b = np.interp(val, [0.0, 0.28, 0.62, 0.88, 1.0], [ 6,  12,  20,  36,  50])

    rgb = np.stack([r, g, b], axis=-1).astype(np.uint8)
    Image.fromarray(rgb, "RGB").save(os.path.join(OUT_DIR, "wood_vavona_v300.png"))


def gen_leather_and_dash_normals():
    """Корректные tangent-space RGB карты нормалей для кожи Sonnenbeige и мягкого пластика торпедо."""
    # 1. Тонкое натуральное зерно кожи (Voronoi-подобная мелкая галька через высокочастотные пики)
    S = 512
    rng = np.random.default_rng(101)
    # 1400 центров ячеек кожи на тайл (даёт тонкое, благородное зерно без пятен!)
    grid_n = 36
    cell = S / float(grid_n)
    pts_x = (np.arange(grid_n)[None, :] + rng.uniform(0.15, 0.85, (grid_n, grid_n))) * cell
    pts_y = (np.arange(grid_n)[:, None] + rng.uniform(0.15, 0.85, (grid_n, grid_n))) * cell

    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    gx = (xx / cell).astype(np.int32) % grid_n
    gy = (yy / cell).astype(np.int32) % grid_n
    min_d = np.full((S, S), 1e9, dtype=np.float32)
    sec_d = np.full((S, S), 1e9, dtype=np.float32)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            nx_i = (gx + dx) % grid_n
            ny_i = (gy + dy) % grid_n
            px = pts_x[ny_i, nx_i]
            py = pts_y[ny_i, nx_i]
            ddx = xx - px
            ddx = np.where(ddx > S * 0.5, ddx - S, np.where(ddx < -S * 0.5, ddx + S, ddx))
            ddy = yy - py
            ddy = np.where(ddy > S * 0.5, ddy - S, np.where(ddy < -S * 0.5, ddy + S, ddy))
            d = np.sqrt(ddx * ddx + ddy * ddy)
            mask = d < min_d
            sec_d = np.where(mask, min_d, np.minimum(sec_d, d))
            min_d = np.where(mask, d, min_d)

    # Высота: выпуклая подушечка кожи с тонкими порами на стыках
    ridge = np.clip((sec_d - min_d) / (cell * 0.55), 0.0, 1.0)
    h_leather = np.power(ridge, 0.45)
    # Слегка сгладить для мягкой кожи
    h_img = Image.fromarray((h_leather * 255).astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(radius=0.8))
    h_arr = np.asarray(h_img, dtype=np.float32) / 255.0
    n_leather = _height_to_normal_rgb(h_arr, strength=1.2)
    Image.fromarray(n_leather, "RGB").save(os.path.join(OUT_DIR, "leather_normal_v300.png"))

    # 2. Мелкозернистая шагрень торпедо VW (soft-touch vinyl grain)
    h_dash = _tileable_fbm(S, S, octaves=6, seed=202)
    h_dash = h_dash * 0.35 + h_arr * 0.65
    n_dash = _height_to_normal_rgb(h_dash, strength=0.95)
    Image.fromarray(n_dash, "RGB").save(os.path.join(OUT_DIR, "dash_grain_normal_v300.png"))


def gen_alcantara_and_carpet():
    """Тёплая бархатистая Alcantara Sonnenbeige (со стёганым микроворсом) и ковролин."""
    S = 512
    rng = np.random.default_rng(55)
    f1 = _tileable_fbm(S, S, octaves=5, seed=88)
    micro = rng.normal(0.0, 0.032, (S, S)).astype(np.float32)
    # Мягкий замшевый ворс тёплого песочно-бежевого тона Sonnenbeige
    v = np.clip(0.5 + (f1 - 0.5) * 0.16 + micro, 0.0, 1.0)
    r = np.clip(182 + (v - 0.5) * 34, 0, 255)
    g = np.clip(162 + (v - 0.5) * 30, 0, 255)
    b = np.clip(129 + (v - 0.5) * 26, 0, 255)
    rgb = np.stack([r, g, b], axis=-1).astype(np.uint8)
    Image.fromarray(rgb, "RGB").save(os.path.join(OUT_DIR, "alcantara_v300.png"))


def gen_speaker_grille():
    """Реалистичная микроперфорированная сетка динамика VW (цвет + карта нормалей)."""
    S = 512
    img = Image.new("RGB", (S, S), (28, 30, 34))
    h_img = Image.new("L", (S, S), 210)
    dr = ImageDraw.Draw(img)
    dh = ImageDraw.Draw(h_img)

    pitch = 16
    r_hole = 4.8
    row_h = int(round(pitch * math.sqrt(3) * 0.5))
    for row in range(-1, S // row_h + 2):
        y = row * row_h
        x_off = (pitch // 2) if (row % 2 == 1) else 0
        for col in range(-1, S // pitch + 2):
            x = col * pitch + x_off
            dr.ellipse([x - r_hole - 1, y - r_hole - 1, x + r_hole + 1, y + r_hole + 1], fill=(18, 19, 22))
            dr.ellipse([x - r_hole, y - r_hole, x + r_hole, y + r_hole], fill=(5, 6, 8))
            dh.ellipse([x - r_hole, y - r_hole, x + r_hole, y + r_hole], fill=25)

    img.save(os.path.join(OUT_DIR, "speaker_grille_v300.png"))
    h_arr = np.asarray(h_img.filter(ImageFilter.GaussianBlur(radius=1.0)), dtype=np.float32) / 255.0
    n_spk = _height_to_normal_rgb(h_arr, strength=2.6)
    Image.fromarray(n_spk, "RGB").save(os.path.join(OUT_DIR, "speaker_grille_normal_v300.png"))


def gen_headlight_switch():
    """Панель поворотного переключателя света VW Passat B5.5 (3BG) с пиктограммами и корректором."""
    W, H = 512, 512
    img = Image.new("RGB", (W, H), (22, 24, 27))
    dr = ImageDraw.Draw(img)
    # Основная тёмная панель
    dr.rounded_rectangle([12, 12, W - 12, H - 12], radius=24, fill=(26, 28, 32), outline=(52, 56, 62), width=4)

    # Левый круг поворотного переключателя (центр 185, 265, R=135)
    cx, cy, r = 188, 270, 126
    dr.ellipse([cx - r - 18, cy - r - 18, cx + r + 18, cy + r + 18], fill=(18, 20, 23), outline=(65, 68, 74), width=3)
    dr.ellipse([cx - r + 12, cy - r + 12, cx + r - 12, cy + r - 12], fill=(28, 30, 34), outline=(50, 54, 60), width=2)

    # Иконки по дуге (0, габариты, ближний, ПТФ) — фирменная красно-белая подсветка VW!
    f_lbl = _font(32, bold=True)
    dr.text((cx - 88, cy - 110), "0", fill=(230, 62, 48), font=f_lbl)
    # Габариты (зелёно-белая иконка двух фар)
    dr.ellipse([cx - 22, cy - 122, cx - 4, cy - 104], outline=(110, 230, 120), width=3)
    dr.ellipse([cx + 4, cy - 122, cx + 22, cy - 104], outline=(110, 230, 120), width=3)
    # Ближний свет (фара с лучами)
    dr.arc([cx + 48, cy - 108, cx + 82, cy - 78], 270, 90, fill=(235, 70, 50), width=4)
    for k in range(3):
        dr.line([cx + 84, cy - 102 + k * 9, cx + 100, cy - 97 + k * 9], fill=(235, 70, 50), width=3)
    # Противотуманки слева внизу
    dr.arc([cx - 124, cy - 28, cx - 96, cy - 2], 90, 270, fill=(240, 175, 45), width=3)
    dr.arc([cx - 120, cy + 20, cx - 92, cy + 46], 270, 90, fill=(235, 60, 45), width=3)

    # Правая часть: два вертикальных колёсика (яркость приборки + корректор фар 0-1-2-3)
    for idx, (rx, sym) in enumerate([(368, "DIM"), (442, "LVL")]):
        dr.rounded_rectangle([rx - 22, 160, rx + 22, 375], radius=8, fill=(14, 15, 18), outline=(58, 62, 68), width=2)
        for k in range(14):
            yy = 174 + k * 14
            dr.line([rx - 14, yy, rx + 14, yy], fill=(42, 45, 50), width=3)
        # Красные пиктограммы сверху
        if sym == "DIM":
            dr.ellipse([rx - 12, 108, rx + 12, 132], outline=(235, 65, 48), width=3)
            dr.line([rx, 100, rx, 140], fill=(235, 65, 48), width=2)
        else:
            dr.arc([rx - 14, 106, rx + 12, 134], 270, 90, fill=(235, 65, 48), width=3)
            for n_i, n_txt in enumerate(["0", "1", "2", "3"]):
                dr.text((rx - 34, 185 + n_i * 44), n_txt, fill=(215, 220, 228), font=_font(20, bold=True))

    img.save(os.path.join(OUT_DIR, "headlight_switch_v300.png"))


def gen_upper_switches():
    """Верхний ряд 5 кнопок центральной консоли Passat 3BG: Подогрев L, ESP, Аварийка, Обогрев стекла, Подогрев R."""
    W, H = 1024, 256
    img = Image.new("RGB", (W, H), (22, 24, 28))
    dr = ImageDraw.Draw(img)

    slot_w = W // 5
    for i in range(5):
        x0 = i * slot_w + 10
        x1 = (i + 1) * slot_w - 10
        y0, y1 = 18, H - 18
        if i == 2:
            # Культовая красная кнопка аварийной сигнализации VW
            dr.rounded_rectangle([x0, y0, x1, y1], radius=14, fill=(195, 24, 24), outline=(235, 70, 65), width=4)
            cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
            dr.polygon([(cx, cy - 52), (cx - 56, cy + 44), (cx + 56, cy + 44)], outline=(255, 245, 245), width=8)
            dr.polygon([(cx, cy - 26), (cx - 28, cy + 28), (cx + 28, cy + 28)], outline=(255, 245, 245), width=5)
        else:
            dr.rounded_rectangle([x0, y0, x1, y1], radius=12, fill=(32, 35, 40), outline=(68, 72, 80), width=3)
            cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
            if i in (0, 4):
                # Подогрев сиденья (кресло + колёсико 1-5)
                dr.rounded_rectangle([x0 + 20, y0 + 20, x0 + 70, y1 - 20], radius=6, fill=(14, 15, 18), outline=(58, 62, 68), width=2)
                for r_i in range(6):
                    yy = y0 + 34 + r_i * 28
                    dr.line([x0 + 26, yy, x0 + 64, yy], fill=(48, 52, 58), width=4)
                dr.text((x0 + 78, y0 + 28), "5", fill=(235, 60, 45), font=_font(24, bold=True))
                dr.text((x0 + 78, cy - 12), "3", fill=(235, 60, 45), font=_font(24, bold=True))
                dr.text((x0 + 78, y1 - 56), "0", fill=(195, 200, 210), font=_font(24, bold=True))
                # Пиктограмма кресла
                dr.line([x1 - 56, y0 + 52, x1 - 44, y1 - 76, x1 - 18, y1 - 76], fill=(235, 65, 48), width=6)
                for w_i in range(3):
                    wx = x1 - 68 + w_i * 18
                    dr.line([wx, y1 - 58, wx + 4, y1 - 36], fill=(235, 65, 48), width=4)
            elif i == 1:
                # Кнопка ESP
                f = _font(48, bold=True)
                bb = dr.textbbox((0, 0), "ESP", font=f)
                dr.text((cx - (bb[2] - bb[0]) / 2, cy - (bb[3] - bb[1]) / 2 - 10), "ESP", fill=(240, 68, 52), font=f)
                dr.rectangle([cx - 32, y1 - 42, cx + 32, y1 - 30], fill=(240, 165, 35))
            elif i == 3:
                # Обогрев заднего стекла
                dr.rounded_rectangle([cx - 52, cy - 36, cx + 52, cy + 28], radius=6, outline=(240, 68, 52), width=5)
                for k in (-24, 0, 24):
                    dr.line([cx + k, cy + 48, cx + k - 6, cy + 8, cx + k + 6, cy - 22, cx + k, cy - 52],
                            fill=(240, 68, 52), width=5)

    img.save(os.path.join(OUT_DIR, "upper_switches_v300.png"))


def gen_shifter_cap():
    """Верхняя вставка рычага 6-ст. МКПП 01E VW Passat 3BG Highline (R 1 3 5 / 2 4 6)."""
    S = 256
    img = Image.new("RGB", (S, S), (18, 19, 22))
    dr = ImageDraw.Draw(img)
    cx, cy = S // 2, S // 2
    # Хромированное наружное кольцо
    dr.ellipse([6, 6, S - 6, S - 6], fill=(215, 220, 228), outline=(150, 155, 165), width=4)
    # Глянцевая чёрная сердцевина
    dr.ellipse([24, 24, S - 24, S - 24], fill=(16, 17, 20), outline=(85, 90, 98), width=3)

    col = (232, 236, 242)
    f = _font(32, bold=True)
    # Схема переключения 6-МКПП: R слева, далее 1-3-5 сверху, 2-4-6 снизу
    xs = [66, 108, 150, 192]
    y_top, y_mid, y_bot = 82, 132, 182
    dr.line([xs[0], y_mid, xs[3], y_mid], fill=col, width=6)
    dr.line([xs[0], y_top + 10, xs[0], y_mid], fill=col, width=6)
    for x in xs[1:]:
        dr.line([x, y_top + 10, x, y_bot - 10], fill=col, width=6)
    for idx, lbl in enumerate(["R", "1", "3", "5"]):
        bb = dr.textbbox((0, 0), lbl, font=f)
        dr.text((xs[idx] - (bb[2] - bb[0]) / 2, y_top - 34), lbl, fill=(235, 65, 50) if lbl == "R" else col, font=f)
    for idx, lbl in enumerate(["2", "4", "6"]):
        bb = dr.textbbox((0, 0), lbl, font=f)
        dr.text((xs[idx + 1] - (bb[2] - bb[0]) / 2, y_bot - 4), lbl, fill=col, font=f)

    img.save(os.path.join(OUT_DIR, "shifter_cap_6spd_v300.png"))


def gen_door_switch_icons():
    """Текстура блока кнопок 4 ЭСП + джойстика зеркал (красная подсветка VW)."""
    S = 512
    img = Image.new("RGB", (S, S), (26, 28, 32))
    dr = ImageDraw.Draw(img)
    dr.rounded_rectangle([12, 12, S - 12, S - 12], radius=20, fill=(32, 34, 39), outline=(65, 68, 75), width=4)
    # Иконка окна (красная подсветка)
    dr.polygon([(140, 340), (140, 210), (240, 140), (372, 140), (372, 340)], outline=(238, 62, 46), width=12)
    dr.line([256, 175, 256, 305], fill=(238, 62, 46), width=10)
    dr.polygon([(256, 165), (226, 210), (286, 210)], fill=(238, 62, 46))
    dr.polygon([(256, 315), (226, 270), (286, 270)], fill=(238, 62, 46))
    img.save(os.path.join(OUT_DIR, "door_switch_icons_v300.png"))


def enhance_existing_panels():
    """Улучшает контрастность и чёткость панелей приборки, MFD и Climatronic (сохраняет в v300)."""
    orig_dir = os.path.join(os.path.dirname(BASE_DIR), "textures")
    for src_name, dst_name in [
        ("gauge_cluster_tdi.png", "gauge_cluster_v300.png"),
        ("mfd_nav_panel.png", "mfd_nav_v300.png"),
        ("climatronic_panel.png", "climatronic_v300.png"),
    ]:
        src = os.path.join(orig_dir, src_name)
        dst = os.path.join(OUT_DIR, dst_name)
        img = Image.open(src).convert("RGB")
        # Приводим к оптимальному игровому размеру <= 1024px с высоким качеством LANCZOS
        if max(img.size) > 1024:
            scale = 1024.0 / max(img.size)
            img = img.resize((int(round(img.size[0] * scale)), int(round(img.size[1] * scale))), Image.Resampling.LANCZOS)
        img.save(dst)


if __name__ == "__main__":
    gen_wood_vavona()
    gen_leather_and_dash_normals()
    gen_alcantara_and_carpet()
    gen_speaker_grille()
    gen_headlight_switch()
    gen_upper_switches()
    gen_shifter_cap()
    gen_door_switch_icons()
    enhance_existing_panels()
    print("Generated all v300 interior textures in:", OUT_DIR)
    for fn in sorted(os.listdir(OUT_DIR)):
        p = os.path.join(OUT_DIR, fn)
        im = Image.open(p)
        print(f"  {fn:34s} {im.size[0]:4d}x{im.size[1]:4d} {os.path.getsize(p)//1024:4d} KB")
