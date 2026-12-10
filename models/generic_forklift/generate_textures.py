# -*- coding: utf-8 -*-
"""
Генератор процедурных текстур высокого разрешения (PIL + NumPy) для европейского
дизельного вилочного погрузчика 2.5 т (`generic_forklift`, модель DS-FL25)
в нейтральном промышленном окрасе DriveSim Logistics:
- приборная панель DS-FL25 (ЖК-счётчик моточасов 02847.4 h, датчики ОЖ/дизеля/гидромасла,
  контрольные лампы Parking Brake, Neutral, Glow, Beacon, Seat Belt);
- боковые фирменные деколи "DriveSim.org · DriveSim Logistics" и табличка "2500 kg · DS-FL25";
- задняя шильда на чугунный противовес "DS-FL25 · 2.5t · DriveSim Logistics";
- диагональные жёлто-чёрные полосы безопасности (hazard stripes) для противовеса;
- табличка на крышу ROPS "Driving School";
- диаграмма грузоподъёмности (Load Chart 2500 kg) и пиктограммы 3 рычагов гидравлики;
- крышка ГБЦ "DRIVESIM LOGISTICS · 2.2D INDUSTRIAL DIESEL";
- текстура хвойной древесины + клейма EPAL / DS для деревянной европаллеты;
- ткань кресла оператора, рифлёный металл ступеньки (checker plate), оптика и соты радиатора.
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
    elif style == "condensed":
        candidates = [
            "/usr/share/fonts/truetype/noto/NotoSansDisplay-CondensedBlack.ttf",
            "/usr/share/fonts/truetype/noto/NotoSans-CondensedBlack.ttf",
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


def gen_forklift_gauge_cluster():
    """Приборная панель вилочного погрузчика DS-FL25: моточасы, ОЖ, дизель, гидромасло и индикаторы."""
    W, H = 2048, 820
    img = Image.new("RGB", (W, H), (14, 16, 19))
    dr = ImageDraw.Draw(img)
    dr.rounded_rectangle([14, 14, W - 14, H - 14], radius=38, fill=(22, 24, 29), outline=(74, 80, 90), width=6)

    col_wht = (236, 240, 244)
    col_amb = (252, 168, 24)
    col_grn = (48, 212, 92)
    col_red = (238, 46, 36)
    col_blu = (58, 156, 248)
    col_dim = (152, 160, 170)

    # Верхняя линейка контрольных ламп оператора
    lamps = [
        (240,  96, "PARK",  col_red),
        (470,  96, "N",     col_grn),
        (700,  96, "GLOW",  col_amb),
        (930,  96, "BELT",  col_red),
        (1160, 96, "OIL",   col_amb),
        (1390, 96, "HYD",   col_blu),
        (1620, 96, "BEAC",  col_amb),
        (1830, 96, "2.2D",  col_grn),
    ]
    for lx, ly, ltxt, lcol in lamps:
        dr.rounded_rectangle([lx - 86, ly - 38, lx + 86, ly + 38], radius=12, fill=(14, 16, 19), outline=lcol, width=4)
        f = _font(36, bold=True)
        bb = dr.textbbox((0, 0), ltxt, font=f)
        dr.text((lx - (bb[2] - bb[0]) / 2, ly - (bb[3] - bb[1]) / 2 - 4), ltxt, fill=lcol, font=f)

    # Центральный ЖК-дисплей счётчика моточасов + скорости + режима гидростата
    dr.rounded_rectangle([650, 196, 1398, 744], radius=24, fill=(26, 34, 24), outline=(92, 102, 110), width=6)
    dr.text((706, 224), "DRIVESIM LOGISTICS · DS-FL25", fill=(166, 208, 134), font=_font(32, bold=True))
    dr.line([684, 276, 1364, 276], fill=(82, 104, 72), width=3)

    # Крупный счётчик моточасов (Betriebsstunden)
    dr.text((706, 304), "HOURS / BETRIEBSSTD.", fill=(146, 182, 120), font=_font(28, bold=True))
    dr.rounded_rectangle([694, 352, 1354, 488], radius=14, fill=(18, 25, 16), outline=(108, 136, 92), width=3)
    dr.text((734, 372), "02847.4 h", fill=(212, 250, 128), font=_font(96, bold=True))

    # Нижняя строка ЖК-экрана: режим гидростата + грузоподъёмность
    dr.text((708, 524), "HYDROSTAT:  DRIVE  |  12.4 V", fill=(188, 232, 142), font=_font(36, bold=True))
    dr.text((708, 588), "MAX LOAD:   2500 kg @ 500 mm", fill=(246, 196, 68), font=_font(34, bold=True))
    dr.text((708, 656), "HYD PRESS:  185 bar  OK", fill=(154, 214, 152), font=_font(34, bold=True))

    # Левый круглый циферблат — Температура ОЖ и гидромасла
    def draw_dial(cx, cy, r, title, lbls, needle_frac, warn_high=True):
        dr.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(10, 12, 14), outline=(90, 96, 106), width=8)
        for k in range(13):
            frac = k / 12.0
            ang = math.radians(145 + frac * 250)
            is_maj = (k % 3 == 0)
            col = col_red if ((warn_high and k >= 10) or (not warn_high and k <= 2)) else col_wht
            r_in = r - (44 if is_maj else 28)
            dr.line([cx + r_in * math.cos(ang), cy + r_in * math.sin(ang),
                     cx + (r - 12) * math.cos(ang), cy + (r - 12) * math.sin(ang)],
                    fill=col, width=6 if is_maj else 3)
        for frac, txt in lbls:
            ang = math.radians(145 + frac * 250)
            tx, ty = cx + (r - 78) * math.cos(ang), cy + (r - 78) * math.sin(ang)
            f = _font(32, bold=True)
            bb = dr.textbbox((0, 0), txt, font=f)
            dr.text((tx - (bb[2] - bb[0]) / 2, ty - (bb[3] - bb[1]) / 2 - 2), txt, fill=col_wht, font=f)
        ft = _font(30, bold=True)
        bbt = dr.textbbox((0, 0), title, font=ft)
        dr.text((cx - (bbt[2] - bbt[0]) / 2, cy + 84), title, fill=col_dim, font=ft)
        ang_n = math.radians(145 + needle_frac * 250)
        dr.line([cx - 24 * math.cos(ang_n), cy - 24 * math.sin(ang_n),
                 cx + (r - 42) * math.cos(ang_n), cy + (r - 42) * math.sin(ang_n)], fill=(252, 82, 22), width=10)
        dr.ellipse([cx - 20, cy - 20, cx + 20, cy + 20], fill=(32, 34, 38), outline=(120, 126, 136), width=4)

    draw_dial(330, 474, 246, "COOLANT °C", [(0.0, "40"), (0.5, "85"), (1.0, "120")], 0.52, warn_high=True)
    draw_dial(1718, 474, 246, "DIESEL FUEL", [(0.0, "R"), (0.5, "1/2"), (1.0, "1/1")], 0.78, warn_high=False)

    img.save(os.path.join(TEX_DIR, "forklift_gauge_cluster.png"))


def gen_logistics_decals():
    """Деколи DriveSim Logistics, табличка 2500 kg · DS-FL25, полосы безопасности и Driving School."""
    # 1. Боковой фирменный баннер "DriveSim.org · DriveSim Logistics"
    W, H = 2200, 360
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dr = ImageDraw.Draw(img)
    dr.rounded_rectangle([14, 20, W - 14, H - 20], radius=24, fill=(22, 24, 28, 242), outline=(240, 242, 246, 255), width=7)
    dr.rounded_rectangle([46, H - 64, W - 46, H - 46], radius=7, fill=(246, 174, 18, 255))
    f_big = _font(118, style="black")
    t1 = "DriveSim.org · "
    t2 = "DriveSim Logistics"
    b1 = dr.textbbox((0, 0), t1, font=f_big)
    b2 = dr.textbbox((0, 0), t2, font=f_big)
    w1, w2 = b1[2] - b1[0], b2[2] - b2[0]
    x0 = (W - (w1 + w2)) / 2.0 - b1[0]
    y0 = 76
    dr.text((x0, y0), t1, fill=(246, 248, 252, 255), font=f_big)
    dr.text((x0 + w1, y0), t2, fill=(252, 168, 24, 255), font=f_big)
    img.save(os.path.join(TEX_DIR, "drivesim_logistics_banner.png"))

    # 2. Табличка грузоподъёмности по бокам: "2500 kg · DS-FL25"
    Wc, Hc = 1600, 380
    imc = Image.new("RGBA", (Wc, Hc), (0, 0, 0, 0))
    drc = ImageDraw.Draw(imc)
    drc.rounded_rectangle([12, 16, Wc - 12, Hc - 16], radius=22, fill=(20, 22, 26, 248), outline=(248, 198, 22, 255), width=9)
    # Левый янтарный акцентный блок с грузоподъёмностью
    drc.rounded_rectangle([28, 32, 740, Hc - 32], radius=14, fill=(248, 184, 16, 255))
    f_kg = _font(148, style="black")
    f_md = _font(148, style="black")
    tk = "2500 kg"
    tm = "DS-FL25"
    bk = drc.textbbox((0, 0), tk, font=f_kg)
    bm = drc.textbbox((0, 0), tm, font=f_md)
    drc.text((384 - (bk[2] - bk[0]) / 2.0 - bk[0], (Hc - (bk[3] - bk[1])) / 2.0 - bk[1] - 4),
             tk, fill=(18, 20, 24, 255), font=f_kg)
    drc.text((1160 - (bm[2] - bm[0]) / 2.0 - bm[0], (Hc - (bm[3] - bm[1])) / 2.0 - bm[1] - 4),
             tm, fill=(246, 248, 252, 255), font=f_md)
    imc.save(os.path.join(TEX_DIR, "capacity_badge_2500kg.png"))

    # 3. Задняя шильда на чугунный противовес: "DriveSim Logistics · DS-FL25"
    Wr, Hr = 1800, 360
    imr = Image.new("RGBA", (Wr, Hr), (0, 0, 0, 0))
    drr = ImageDraw.Draw(imr)
    drr.rounded_rectangle([14, 18, Wr - 14, Hr - 18], radius=24, fill=(26, 28, 32, 240), outline=(242, 162, 18, 255), width=8)
    fr1 = _font(112, style="black")
    fr2 = _font(72, bold=True)
    tr1 = "DriveSim Logistics"
    tr2 = "DS-FL25  ·  2500 kg  ·  HYDROSTATIC 2.2D"
    br1 = drr.textbbox((0, 0), tr1, font=fr1)
    br2 = drr.textbbox((0, 0), tr2, font=fr2)
    drr.text(((Wr - (br1[2] - br1[0])) / 2.0 - br1[0], 54), tr1, fill=(252, 168, 24, 255), font=fr1)
    drr.text(((Wr - (br2[2] - br2[0])) / 2.0 - br2[0], 216), tr2, fill=(238, 242, 246, 255), font=fr2)
    imr.save(os.path.join(TEX_DIR, "counterweight_badge.png"))

    # 4. Контрастная диагональная жёлто-чёрная полоса безопасности (Hazard Stripes!)
    Wh, Hh = 1024, 256
    imh = Image.new("RGB", (Wh, Hh), (244, 194, 14))
    drh = ImageDraw.Draw(imh)
    stripe_w = 88
    for sx in range(-Hh - stripe_w, Wh + Hh + stripe_w, stripe_w * 2):
        poly = [(sx, Hh), (sx + stripe_w, Hh), (sx + stripe_w + Hh, 0), (sx + Hh, 0)]
        drh.polygon(poly, fill=(20, 22, 25))
    # Тонкая тёмная кайма сверху и снизу
    drh.rectangle([0, 0, Wh, 10], fill=(18, 20, 22))
    drh.rectangle([0, Hh - 10, Wh, Hh], fill=(18, 20, 22))
    imh.save(os.path.join(TEX_DIR, "hazard_stripes.png"))

    # 5. Табличка на крышу "Driving School" (фирменный стандарт репозитория!)
    Ws, Hs = 2048, 360
    simg = Image.new("RGB", (Ws, Hs), (248, 249, 252))
    ds = ImageDraw.Draw(simg)
    ds.rounded_rectangle([14, 14, Ws - 14, Hs - 14], radius=24, fill=(250, 251, 253), outline=(14, 52, 126), width=14)
    f_ds = _font(236, style="black")
    txt_ds = "Driving School"
    bb = ds.textbbox((0, 0), txt_ds, font=f_ds)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    ds.text(((Ws - tw) / 2.0 - bb[0], (Hs - th) / 2.0 - bb[1]), txt_ds, fill=(11, 45, 112), font=f_ds)
    simg.save(os.path.join(TEX_DIR, "driving_school_sign.png"))

    # 6. Табличка диаграммы грузоподъёмности в кокпите (Load Capacity Chart)
    Wl, Hl = 768, 512
    iml = Image.new("RGB", (Wl, Hl), (242, 244, 246))
    drl = ImageDraw.Draw(iml)
    drl.rectangle([8, 8, Wl - 8, Hl - 8], outline=(24, 26, 30), width=8)
    drl.rectangle([16, 16, Wl - 16, 96], fill=(238, 122, 16))
    drl.text((38, 32), "LOAD CHART · DS-FL25 (2500 kg)", fill=(20, 22, 24), font=_font(38, bold=True))
    # Сетка таблицы грузоподъёмности
    headers = ["LSP (mm)", "500", "600", "700", "800"]
    rows_lc = [
        ["H = 3300", "2500", "2250", "1980", "1750"],
        ["H = 4000", "2350", "2080", "1840", "1620"],
        ["H = 4500", "2100", "1850", "1640", "1440"],
    ]
    y_cur = 128
    for ci, htxt in enumerate(headers):
        drl.text((38 + ci * 144, y_cur), htxt, fill=(22, 24, 28), font=_font(28, bold=True))
    drl.line([28, 170, Wl - 28, 170], fill=(32, 34, 38), width=4)
    for ri, rvals in enumerate(rows_lc):
        yr = 192 + ri * 78
        if ri % 2 == 1:
            drl.rectangle([24, yr - 8, Wl - 24, yr + 56], fill=(224, 228, 232))
        for ci, val in enumerate(rvals):
            drl.text((38 + ci * 144, yr + 6), val, fill=(20, 22, 26), font=_font(30, bold=(ci == 0)))
    drl.text((38, 444), "MAX TILT: 6° FWD / 7° BACK  ·  TIRE: 7.00-12 / 6.00-9", fill=(60, 64, 70), font=_font(22, bold=True))
    iml.save(os.path.join(TEX_DIR, "load_chart_plate.png"))

    # 7. Крышка ГБЦ дизеля "DRIVESIM LOGISTICS 2.2D INDUSTRIAL"
    We, He = 1024, 420
    imge = Image.new("RGB", (We, He), (32, 35, 40))
    rng = np.random.default_rng(220)
    noise = rng.integers(-6, 7, size=(He, We, 3), dtype=np.int16)
    imge = Image.fromarray(np.clip(np.array(imge, dtype=np.int16) + noise, 0, 255).astype(np.uint8), "RGB")
    dre = ImageDraw.Draw(imge)
    dre.rounded_rectangle([20, 20, We - 20, He - 20], radius=28, fill=(40, 44, 50), outline=(168, 174, 184), width=8)
    for ry in (74, 346):
        dre.line([58, ry, We - 58, ry], fill=(116, 122, 132), width=6)
    fe1 = _font(64, style="black")
    fe2 = _font(40, bold=True)
    te1 = "DRIVESIM 2.2D DIESEL"
    bb1 = dre.textbbox((0, 0), te1, font=fe1)
    dre.text(((We - (bb1[2] - bb1[0])) / 2.0, 128), te1, fill=(234, 238, 246), font=fe1)
    te2 = "4-CYL INDUSTRIAL · HYDROSTATIC DRIVE"
    bb2 = dre.textbbox((0, 0), te2, font=fe2)
    dre.text(((We - (bb2[2] - bb2[0])) / 2.0, 236), te2, fill=(250, 168, 24), font=fe2)
    imge.save(os.path.join(TEX_DIR, "diesel_valve_cover_22d.png"))


def gen_wood_and_bumps():
    """Текстура хвойного дерева + клеймо EPAL для европаллеты, ткань кресла и bump-карты."""
    # 1. Древесина сосны/ели для деревянной европаллеты (EPAL)
    W, H = 1024, 512
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    rng = np.random.default_rng(77)
    grain = np.sin(yy * 0.14 + 3.2 * np.sin(xx * 0.012) + 1.4 * np.sin(yy * 0.04))
    fine = np.sin(yy * 0.85 + xx * 0.02) * 0.35 + rng.normal(0, 0.18, (H, W))
    v = 0.5 + 0.32 * grain + 0.18 * fine
    r = np.clip(164 + 46 * v, 110, 224).astype(np.uint8)
    g = np.clip(122 + 38 * v, 82, 178).astype(np.uint8)
    b = np.clip(74 + 26 * v, 48, 120).astype(np.uint8)
    wood_img = Image.fromarray(np.stack([r, g, b], axis=-1), "RGB")
    wood_img.save(os.path.join(TEX_DIR, "pallet_wood.png"))

    # Клеймо шашки европаллеты "EPAL" (выжженное тёмно-коричневое клеймо!)
    Wp, Hp = 512, 512
    im_st = wood_img.resize((Wp, Hp))
    ds = ImageDraw.Draw(im_st)
    ds.ellipse([48, 128, Wp - 48, Hp - 128], fill=None, outline=(52, 34, 18), width=18)
    fe = _font(148, style="black")
    bb = ds.textbbox((0, 0), "EPAL", font=fe)
    ds.text(((Wp - (bb[2] - bb[0])) / 2.0 - bb[0], (Hp - (bb[3] - bb[1])) / 2.0 - bb[1] - 4),
            "EPAL", fill=(48, 30, 16), font=fe)
    im_st.save(os.path.join(TEX_DIR, "pallet_epal_stamp.png"))

    # 2. Ткань эргономичного кресла (тёмно-антрацитовый износостойкий жаккард с оранжевой строчкой)
    Ws = 512
    yy2, xx2 = np.mgrid[0:Ws, 0:Ws].astype(np.float32)
    weave = 0.5 + 0.5 * np.sin(xx2 * 0.48) * np.sin(yy2 * 0.48)
    stripe = (np.sin(xx2 * 0.09 + yy2 * 0.09) > 0.88).astype(np.float32)
    rs = np.clip(38 + 18 * weave + 74 * stripe, 0, 255).astype(np.uint8)
    gs = np.clip(40 + 18 * weave + 36 * stripe, 0, 255).astype(np.uint8)
    bs = np.clip(44 + 20 * weave + 6 * stripe, 0, 255).astype(np.uint8)
    Image.fromarray(np.stack([rs, gs, bs], axis=-1), "RGB").save(os.path.join(TEX_DIR, "seat_fabric_forklift.png"))

    # 3. Рифлёный металл ступеньки и пола (checker plate)
    u = (xx2 % 32.0) / 32.0 - 0.5
    v2 = (yy2 % 32.0) / 32.0 - 0.5
    cell = ((xx2 // 32).astype(int) + (yy2 // 32).astype(int)) % 2
    d1 = np.exp(-((u * 3.0) ** 2 + (v2 * 9.0) ** 2))
    d2 = np.exp(-((v2 * 3.0) ** 2 + (u * 9.0) ** 2))
    cp = np.where(cell == 0, d1, d2)
    Image.fromarray(np.clip(cp * 255.0, 0, 255).astype(np.uint8), "L").save(
        os.path.join(TEX_DIR, "checker_plate_bump.png")
    )

    # 4. Рифление фар и призмы задних фонарей
    flute = 0.5 + 0.5 * np.sin(xx2 / Ws * 2.0 * math.pi * 28.0)
    Image.fromarray(np.clip(flute * 255.0, 0, 255).astype(np.uint8), "L").save(
        os.path.join(TEX_DIR, "headlight_flute_bump.png")
    )
    prisms = 0.5 + 0.5 * np.sin(xx2 / Ws * 2.0 * math.pi * 38.0) * np.sin(yy2 / Ws * 2.0 * math.pi * 38.0)
    Image.fromarray(np.clip(prisms * 255.0, 0, 255).astype(np.uint8), "L").save(
        os.path.join(TEX_DIR, "taillight_prism_bump.png")
    )

    # 5. Соты радиатора
    rows = 0.5 + 0.5 * np.sin(yy2 / Ws * 2.0 * math.pi * 44.0)
    fins = 0.5 + 0.5 * np.sin(xx2 / Ws * 2.0 * math.pi * 92.0)
    Image.fromarray(np.clip((0.60 * rows + 0.40 * fins) * 255.0, 0, 255).astype(np.uint8), "L").save(
        os.path.join(TEX_DIR, "radiator_fins_bump.png")
    )


def generate_all_textures():
    os.makedirs(TEX_DIR, exist_ok=True)
    gen_forklift_gauge_cluster()
    gen_logistics_decals()
    gen_wood_and_bumps()
    print(f"[textures] Generated all DriveSim Logistics DS-FL25 forklift textures in {TEX_DIR}")


if __name__ == "__main__":
    generate_all_textures()
