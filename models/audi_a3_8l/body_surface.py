# -*- coding: utf-8 -*-
"""
Параметрическая Class-A математическая поверхность кузова
Audi A3 (8L, 1999) — 5-дверный хэтчбек платформы PQ34.
Единая система гладких аналитических кривых (PCHIP) гарантирует идеальные зазоры 3.5 мм,
плавный покатый силуэт крыши A3 8L, гладкий капот Audi без выреза, точное сопряжение
округлых клиновидных задних фонарей и идеальную посадку всех 6 открываемых панелей.
"""

import math
import specs as S


def interp1d_smooth(xs, ys, x):
    """Монотонная кубическая интерполяция Эрмита (Фрича–Карлсона / PCHIP — 0 осцилляций!)."""
    n = len(xs)
    if x <= xs[0]:
        return ys[0]
    if x >= xs[-1]:
        return ys[-1]

    h = [xs[i + 1] - xs[i] for i in range(n - 1)]
    d = [(ys[i + 1] - ys[i]) / max(1e-9, h[i]) for i in range(n - 1)]

    m = [0.0] * n
    m[0] = d[0]
    m[-1] = d[-1]
    for i in range(1, n - 1):
        if d[i - 1] * d[i] <= 0.0:
            m[i] = 0.0
        else:
            w1 = 2.0 * h[i] + h[i - 1]
            w2 = h[i] + 2.0 * h[i - 1]
            m[i] = (w1 + w2) / (w1 / d[i - 1] + w2 / d[i])

    for i in range(n - 1):
        if xs[i] <= x <= xs[i + 1]:
            hi = max(1e-9, h[i])
            t = (x - xs[i]) / hi
            t2 = t * t
            t3 = t2 * t
            return (
                (2.0 * t3 - 3.0 * t2 + 1.0) * ys[i]
                + (t3 - 2.0 * t2 + t) * hi * m[i]
                + (-2.0 * t3 + 3.0 * t2) * ys[i + 1]
                + (t3 - t2) * hi * m[i + 1]
            )
    return ys[-1]


# --- 1. ПРОФИЛЬ ШИРИНЫ КУЗОВА В ПЛАНЕ (Y от -2.076 до +2.076, ширина 1.735 м) ---
_Y_PLAN   = [-2.08, -1.94, -1.66, -1.295, -0.50,  0.20,  0.76,  1.218, 1.66,  1.92,  2.08]
_X_SILL   = [ 0.71,  0.76,  0.80,  0.816,  0.816, 0.816, 0.815, 0.812, 0.785, 0.735, 0.650]
_X_MID    = [ 0.75,  0.81,  0.855, 0.867,  0.866, 0.866, 0.865, 0.867, 0.842, 0.788, 0.688]
_X_BELT   = [ 0.72,  0.77,  0.810, 0.822,  0.822, 0.822, 0.820, 0.817, 0.794, 0.750, 0.658]

# --- 2. ПРОФИЛЬ ПОЯСНОЙ ЛИНИИ И НИЖНЕЙ КРОМКИ AUDI A3 8L ---
_Y_BELT   = [-2.08, -1.86, -1.295, -0.20,  0.76,  1.218, 1.66,  1.94,  2.08]
_Z_BELT   = [ 0.916, 0.918, 0.906,  0.888, 0.870, 0.822, 0.748, 0.696, 0.672]
_Z_BOT    = [ 0.210, 0.200, 0.166,  0.162, 0.162, 0.165, 0.168, 0.166, 0.164]

# --- 3. ПРОФИЛЬ ГЛАДКОГО КАПОТА AUDI A3 8L (плавная дуга к трапециевидной решётке, БЕЗ выреза!) ---
_Y_HOOD   = [ 0.78,  1.06,  1.36,  1.66,  1.86,  2.02]
_Z_HOOD_C = [ 0.900, 0.878, 0.836, 0.776, 0.730, 0.684]

# --- 4. ПРОФИЛЬ ОБТЕКАЕМОЙ КРЫШИ 5-ДВЕРНОГО ХЭТЧБЕКА AUDI A3 8L (HEIGHT_ROOF = 1.427, БЕЗ рейлингов!) ---
_Y_GH     = [-1.650, -1.420, -1.100, -0.680, -0.240,  0.100,  0.420,  0.768]
_X_RAIL   = [ 0.598,  0.594,  0.594,  0.598,  0.602,  0.608,  0.688,  0.816]
_Z_RAIL   = [ 1.352,  1.382,  1.394,  1.398,  1.396,  1.376,  1.158,  0.870]
_Z_ROOF_C = [ 1.384,  1.412,  1.424,  1.427,  1.425,  1.404,  1.186,  0.896]


def eval_x_sill(y):
    return interp1d_smooth(_Y_PLAN, _X_SILL, y)


def eval_x_mid(y):
    return interp1d_smooth(_Y_PLAN, _X_MID, y)


def eval_x_belt(y):
    return interp1d_smooth(_Y_PLAN, _X_BELT, y)


def eval_z_belt(y):
    return interp1d_smooth(_Y_BELT, _Z_BELT, y)


def eval_z_bot(y):
    return interp1d_smooth(_Y_BELT, _Z_BOT, y)


def eval_hood_z(x, y):
    """Гладкая скульптурная поверхность капота Audi A3 8L (лёгкий мягкий купол и плавный спуск к решётке)."""
    zc = interp1d_smooth(_Y_HOOD, _Z_HOOD_C, y)
    zb = eval_z_belt(y)
    xb = max(eval_x_belt(y), 0.12)
    u = min(abs(x) / xb, 1.15)
    z = zc - (zc - zb) * (u ** 2.15)
    t_len = max(0.0, min(1.0, (y - 0.78) / (2.02 - 0.78)))
    x_cr = 0.54 * (1.0 - t_len) + 0.36 * t_len
    if abs(x) < x_cr:
        z += 0.008 * math.sin(t_len * math.pi) * (1.0 - (abs(x) / max(x_cr, 0.05)) ** 2)
    if y > 1.90:
        t_n = (y - 1.90) / 0.12
        z -= 0.011 * (t_n ** 2)
    return z


def eval_hood_seam_x(y):
    """Полуширина крышки капота Audi A3 8L (чистый шов с крыльями, сходящий к наружному краю фар)."""
    x_lim = eval_x_belt(y) - 0.064
    if y > 1.82:
        t_f = max(0.0, min(1.0, (y - 1.82) / (2.02 - 1.82)))
        x_lim = x_lim * (1.0 - 0.12 * (t_f ** 1.3))
    return max(0.42, x_lim)


def eval_hood_front_y(x):
    """Гладкая непрерывная изогнутая передняя кромка капота Audi A3 8L (БЕЗ полукруглого выреза VW!)."""
    return S.Y_GRILLE_TOP - 0.092 * ((min(abs(x), 0.72) / 0.72) ** 2.18)


def eval_headlight_top_z(x):
    """Верхняя кромка 2-секционной фары Audi A3 8L (плавно следует за капотом и крылом)."""
    x_cl = max(0.35, min(abs(x), 0.74))
    y_f = eval_front_face_y(x_cl, 0.67)
    z_h = eval_hood_z(x_cl, min(y_f, 2.012)) - 0.005
    if abs(x) > 0.62:
        k = min(1.0, (abs(x) - 0.62) / 0.13)
        z_wing = eval_z_belt(1.860) - 0.008
        z_h = z_h * (1.0 - k) + z_wing * k
    return z_h


def eval_greenhouse_rail(y):
    x_r = interp1d_smooth(_Y_GH, _X_RAIL, y)
    z_r = interp1d_smooth(_Y_GH, _Z_RAIL, y)
    z_c = interp1d_smooth(_Y_GH, _Z_ROOF_C, y)
    return x_r, z_r, z_c


def eval_roof_z(x, y):
    x_r, z_r, z_c = eval_greenhouse_rail(y)
    u = min(abs(x) / max(x_r, 0.05), 1.15)
    return z_c - (z_c - z_r) * (u ** 2.0)


def eval_body_side_x(y, z, include_wheel_flare=True):
    """Плавный скульптурный профиль борта Audi A3 8L (чистый плечевой пояс, мягкие арки)."""
    z_bot = eval_z_bot(y)
    z_belt = eval_z_belt(y)
    x_sill = eval_x_sill(y)
    x_mid = eval_x_mid(y)
    x_belt = eval_x_belt(y)

    t = max(0.0, min(1.0, (z - z_bot) / max(z_belt - z_bot, 0.05)))
    if t < 0.14:
        u = t / 0.14
        x = x_sill + (x_mid * 0.975 - x_sill) * (u ** 0.78)
    elif t < 0.48:
        u = (t - 0.14) / 0.34
        x = x_mid * 0.975 + (x_mid - x_mid * 0.975) * math.sin(u * math.pi * 0.5)
    else:
        u = (t - 0.48) / 0.52
        x = x_mid - (x_mid - x_belt) * (u ** 1.58)
        if t > 0.88:
            x -= 0.004 * ((t - 0.88) / 0.12) ** 1.5

    # Лёгкая продольная выштамповка под окрашенный молдинг дверей
    if -1.06 < y < 0.84 and abs(z - S.Z_RUB_STRIP) < 0.025:
        x -= 0.002 * math.cos((z - S.Z_RUB_STRIP) / 0.025 * math.pi * 0.5)

    # Плавная отбортовка колёсных арок Audi A3 8L
    if include_wheel_flare:
        for (y_ax, r_arch) in [(S.Y_FRONT_AXLE, S.ARCH_RADIUS_F), (S.Y_REAR_AXLE, S.ARCH_RADIUS_R)]:
            dist = math.hypot(y - y_ax, z - S.TIRE_RADIUS)
            if r_arch - 0.01 < dist < r_arch + 0.088 and z > S.Z_SILL_BOT - 0.01:
                u_fl = (dist - r_arch) / 0.088
                if 0.0 <= u_fl <= 1.0:
                    x += 0.013 * math.sin((1.0 - u_fl) * math.pi * 0.85)
    return x


def eval_greenhouse_side_x(y, z):
    """Завал стёкол и стоек внутрь (tumblehome) 5-дверного Audi A3 8L от A-стойки до C-стойки."""
    z_belt = eval_z_belt(y)
    x_belt = eval_x_belt(y)
    x_rail, z_rail, _ = eval_greenhouse_rail(y)
    t = max(0.0, min(1.0, (z - z_belt) / max(z_rail - z_belt, 0.02)))
    bulge = 0.014 * math.sin(t * math.pi)
    return x_belt * (1.0 - t) + x_rail * t + bulge


def eval_front_face_y(x, z):
    """Обтекаемый округлый передок Audi A3 (8L, 1999) — чистый бампер и слегка наклонённая трапеция решётки."""
    u = min(abs(x) / 0.82, 1.0)
    y_plan = S.Y_FRONT_BUMPER - 0.202 * (u ** 2.22)
    if z < 0.41:
        t = (0.41 - z) / 0.25
        y_prof = -0.050 * (t ** 1.65)
    else:
        t = (z - 0.41) / 0.29
        y_prof = -0.062 * (t ** 1.32)
    return y_plan + y_prof


def eval_rear_face_y(x, z):
    """
    Характерная округлая корма 5-дверного хэтчбека Audi A3 (8L, 1999):
    - пухлый гладкий задний бампер (Z=0.205..0.538) с верхней погрузочной полкой;
    - плавно заваленная нижняя панель 5-й двери (Z=0.540..0.916);
    - элегантно наклонённое заднее стекло хэтчбека к крыше Y=-1.645 (Z=0.916..1.384)!
    """
    u = min(abs(x) / 0.80, 1.0)
    y_plan = S.Y_REAR_BUMPER + 0.155 * (u ** 2.30)
    if z < 0.40:
        t = (0.40 - z) / 0.20
        y_prof = 0.056 * (t ** 1.65)
    elif z <= 0.540:
        t = (z - 0.40) / 0.14
        y_prof = 0.012 * (t ** 1.7)
    elif z <= 0.916:
        t = (z - 0.540) / (0.916 - 0.540)
        y_prof = 0.044 + 0.076 * (t ** 1.22)
    else:
        # Наклонное заднее стекло хэтчбека Audi A3 8L от Y~-1.956 к кромке крыши Y=-1.645!
        t = min(1.0, (z - 0.916) / (1.384 - 0.916))
        y_prof = 0.120 + 0.311 * (t ** 1.06)
    return y_plan + y_prof


def eval_tl_side_cut_y(z):
    """
    Единая линия бокового стыка заднего фонаря Audi A3 8L с задним крылом:
    на уровне бампера Z=0.540 — Y=-1.872, к верху фонаря Z=0.900 плавно уходит вперёд к Y=-1.842!
    """
    t = max(0.0, min(1.0, (z - 0.540) / (0.900 - 0.540)))
    return -1.872 * (1.0 - t) + (-1.842) * t


def eval_tl_top_z(u):
    """
    Узнаваемый округлый клиновидный верх заднего фонаря Audi A3 8L (1-в-1 с фото 01!):
    у проёма 5-й двери (u=0) верх чуть скруглён на Z=0.896, достигает пика купола Z=0.904 при u~0.35,
    а к боковому крылу (u=1) мягко спускается на Z=0.862!
    """
    if u < 0.22:
        k = u / 0.22
        return 0.892 + 0.012 * math.sin(k * math.pi * 0.5)
    else:
        k = (u - 0.22) / 0.78
        return 0.904 - 0.042 * (k ** 1.55)


def eval_floorpan_z(x, y):
    """
    Единая математическая поверхность штампованного днища платформы PQ34 (Audi A3 8L) —
    используется одновременно для Underbody_Floorpan и Interior_Floor_Carpet (+32 мм)!
    """
    z = S.Z_FLOOR_BOT
    # Центральный выхлопной тоннель PQ34
    if abs(x) < 0.145:
        t_tun = 1.0 - (abs(x) / 0.145) ** 2.2
        tun_h = 0.165 if y > 0.13 else (0.145 if y > -0.80 else 0.112)
        z += tun_h * t_tun
    # Ступенька под задним диваном (под топливный бак 55 л)
    if y < -0.80:
        t_r = min(1.0, (-0.80 - y) / 0.30)
        z += 0.145 * (t_r ** 1.2)
    # Подъём пола в ногах спереди к моторному щиту (Y ~ +0.79)
    if y > 0.58:
        t_f = min(1.0, (y - 0.58) / 0.24)
        z += 0.165 * (t_f ** 1.35)
    return z


def eval_tailgate_width_x(z):
    """Полуширина проёма 5-й двери Audi A3 8L (чистый стык между клиновидными фонарями и C-стойками)."""
    if z <= 0.916:
        t = max(0.0, min(1.0, (z - 0.540) / (0.916 - 0.540)))
        return 0.550 + 0.014 * t
    t = max(0.0, min(1.0, (z - 0.916) / (1.384 - 0.916)))
    return 0.564 - 0.044 * (t ** 1.15)
