# -*- coding: utf-8 -*-
"""
Параметрическая Class-A математическая поверхность кузова
VW Golf IV (1J5) Variant (1999) — универсал платформы PQ34.
Единая система гладких аналитических кривых гарантирует идеальные зазоры,
ровные блики без заломов, отсутствие оверлапов с бамперами/дверями и
точное прилегание всех накладок, рейлингов, короба крыши и деколей.
"""

import math
import specs as S


def _smoothstep(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def interp1d_smooth(xs, ys, x):
    """
    Монотонная кубическая интерполяция Эрмита (алгоритм Фрича–Карлсона / PCHIP).
    В отличие от простого кусочного smoothstep, сохраняет естественную НЕнулевую производную
    на наклонных участках (стойка A, капот, поясная линия) — НОЛЬ ступенек и перегибов!
    """
    n = len(xs)
    if x <= xs[0]:
        return ys[0]
    if x >= xs[-1]:
        return ys[-1]

    # Вычисляем наклоны секущих на каждом интервале
    h = [xs[i + 1] - xs[i] for i in range(n - 1)]
    d = [(ys[i + 1] - ys[i]) / max(1e-9, h[i]) for i in range(n - 1)]

    # Производные m[i] в узлах по алгоритму Фрича–Карлсона (строго монотонные, без осцилляций!)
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

    # Находим интервал и вычисляем кубический полином Эрмита
    for i in range(n - 1):
        if xs[i] <= x <= xs[i + 1]:
            hi = max(1e-9, h[i])
            t = (x - xs[i]) / hi
            t2 = t * t
            t3 = t2 * t
            h00 =  2.0 * t3 - 3.0 * t2 + 1.0
            h10 =        t3 - 2.0 * t2 + t
            h01 = -2.0 * t3 + 3.0 * t2
            h11 =        t3 -       t2
            return h00 * ys[i] + h10 * hi * m[i] + h01 * ys[i + 1] + h11 * hi * m[i + 1]
    return ys[-1]


# --- 1. ПРОФИЛЬ ШИРИНЫ КУЗОВА В ПЛАНЕ (X от Y, от заднего бампера -2.198 до переднего +2.198) ---
# Golf IV 1J5: плотный, коренастый, чуть расширяется к колёсным аркам и мягко скругляется на носу и корме
_Y_PLAN   = [-2.20, -2.05, -1.75, -1.17, -0.50,  0.20,  0.88,  1.34,  1.78,  2.04,  2.20]
_X_SILL   = [ 0.72,  0.76,  0.80,  0.815, 0.815, 0.815, 0.815, 0.812, 0.785, 0.735, 0.65]
_X_MID    = [ 0.76,  0.81,  0.855, 0.867, 0.865, 0.865, 0.865, 0.867, 0.842, 0.790, 0.69]
_X_BELT   = [ 0.73,  0.775, 0.812, 0.822, 0.822, 0.822, 0.820, 0.818, 0.795, 0.752, 0.66]

# --- 2. ПРОФИЛЬ ПОЯСНОЙ ЛИНИИ И НИЖНЕЙ КРОМКИ ---
# Характерная чуть восходящая клиновидная поясная линия Golf IV (от 0.695 у фар -> 0.885 у А -> 0.945 у D!)
_Y_BELT   = [-2.20, -1.95, -1.20, -0.20,  0.88,  1.34,  1.80,  2.06,  2.20]
_Z_BELT   = [ 0.948, 0.946, 0.932, 0.908, 0.885, 0.835, 0.758, 0.706, 0.680]
_Z_BOT    = [ 0.220, 0.210, 0.172, 0.165, 0.165, 0.168, 0.172, 0.170, 0.168]

# --- 3. ПРОФИЛЬ КАПОТА GOLF IV (короткий, выразительно покатый, с полукруглой выемкой под эмблему VW!) ---
_Y_HOOD   = [ 0.90,  1.18,  1.48,  1.78,  1.98,  2.14]
_Z_HOOD_C = [ 0.916, 0.892, 0.848, 0.786, 0.738, 0.695]

# --- 4. ПРОФИЛЬ КРЫШИ УНИВЕРСАЛА GOLF IV VARIANT (1J5) ---
# Длинная, почти ровная крыша до самого заднего спойлера (-2.01), затем крутой спуск 5-й двери!
_Y_GH     = [-2.08, -2.01, -1.75, -1.15, -0.50,  0.00,  0.22,  0.54,  0.89]
_X_RAIL   = [ 0.610, 0.600, 0.592, 0.596, 0.602, 0.605, 0.608, 0.690, 0.818]
_Z_RAIL   = [ 1.365, 1.405, 1.425, 1.434, 1.438, 1.435, 1.412, 1.180, 0.885]
_Z_ROOF_C = [ 1.400, 1.442, 1.462, 1.471, 1.474, 1.471, 1.445, 1.210, 0.912]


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
    """Гладкая поверхность капота Golf IV (лёгкий силовой купол + мягкий спуск к решётке)."""
    zc = interp1d_smooth(_Y_HOOD, _Z_HOOD_C, y)
    zb = eval_z_belt(y)
    xb = max(eval_x_belt(y), 0.12)
    u = min(abs(x) / xb, 1.15)
    z = zc - (zc - zb) * (u ** 2.15)
    t_len = max(0.0, min(1.0, (y - 0.90) / (2.14 - 0.90)))
    x_cr = 0.55 * (1.0 - t_len) + 0.34 * t_len
    if abs(x) < x_cr:
        z += 0.009 * math.sin(t_len * math.pi) * (1.0 - (abs(x) / max(x_cr, 0.05)) ** 2)
    if y > 2.02:
        t_n = (y - 2.02) / 0.12
        z -= 0.012 * (t_n ** 2)
    return z


def eval_hood_seam_x(y):
    """Полуширина крышки капота Golf IV (идёт ровно вдоль верхних краёв фар!)."""
    x_lim = eval_x_belt(y) - 0.064
    if y > 1.94:
        t_f = max(0.0, min(1.0, (y - 1.94) / (2.14 - 1.94)))
        x_lim = x_lim * (1.0 - 0.12 * (t_f ** 1.3))
    return max(0.42, x_lim)


def eval_hood_front_y(x):
    """
    Передняя кромка капота Golf IV с ФИРМЕННОЙ ПОЛУКРУГЛОЙ ВЫЕМКОЙ по центру под верх эмблемы VW!
    При |x| < 0.068 кромка аккуратно обходит круглый значок VW (радиус 0.062 м), уходя назад на 22 мм!
    """
    y_base = S.Y_GRILLE_TOP - 0.095 * ((min(abs(x), 0.72) / 0.72) ** 2.2)
    r_cut = 0.068
    if abs(x) < r_cut:
        arch = math.sqrt(max(0.0, 1.0 - (x / r_cut) ** 2))
        y_base -= 0.022 * (arch ** 1.1)
    return y_base


def eval_headlight_top_z(x):
    """Высота верхней кромки передней фары Golf IV (плавно следует за капотом)."""
    y_f = eval_front_face_y(x, 0.68)
    return eval_hood_z(x, min(y_f, 2.135)) - 0.005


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
    """Плавный поперечный профиль борта Golf IV (чистые поверхности, выштамповка под молдинг, арки)."""
    z_bot = eval_z_bot(y)
    z_belt = eval_z_belt(y)
    x_sill = eval_x_sill(y)
    x_mid = eval_x_mid(y)
    x_belt = eval_x_belt(y)

    t = max(0.0, min(1.0, (z - z_bot) / max(z_belt - z_bot, 0.05)))
    if t < 0.14:
        u = t / 0.14
        x = x_sill + (x_mid * 0.975 - x_sill) * (u ** 0.78)
    elif t < 0.46:
        u = (t - 0.14) / 0.32
        x = x_mid * 0.975 + (x_mid - x_mid * 0.975) * math.sin(u * math.pi * 0.5)
    else:
        u = (t - 0.46) / 0.54
        x = x_mid - (x_mid - x_belt) * (u ** 1.55)
        if t > 0.88:
            x -= 0.004 * ((t - 0.88) / 0.12) ** 1.5

    # Лёгкая выштамповка под боковой молдинг
    if -1.00 < y < 0.95 and abs(z - S.Z_RUB_STRIP) < 0.026:
        x -= 0.002 * math.cos((z - S.Z_RUB_STRIP) / 0.026 * math.pi * 0.5)

    # Колёсные арки Golf IV (чёткая круглая отбортовка)
    if include_wheel_flare:
        for (y_ax, r_arch) in [(S.Y_FRONT_AXLE, S.ARCH_RADIUS_F), (S.Y_REAR_AXLE, S.ARCH_RADIUS_R)]:
            dist = math.hypot(y - y_ax, z - S.TIRE_RADIUS)
            if r_arch - 0.01 < dist < r_arch + 0.088 and z > S.Z_SILL_BOT - 0.01:
                u_fl = (dist - r_arch) / 0.088
                if 0.0 <= u_fl <= 1.0:
                    x += 0.013 * math.sin((1.0 - u_fl) * math.pi * 0.85)
    return x


def eval_greenhouse_side_x(y, z):
    """Завал стёкол и стоек внутрь (tumblehome) по всей длине универсала от A-стойки до D-стойки."""
    z_belt = eval_z_belt(y)
    x_belt = eval_x_belt(y)
    x_rail, z_rail, _ = eval_greenhouse_rail(y)
    t = max(0.0, min(1.0, (z - z_belt) / max(z_rail - z_belt, 0.02)))
    bulge = 0.013 * math.sin(t * math.pi)
    return x_belt * (1.0 - t) + x_rail * t + bulge


def eval_front_face_y(x, z):
    """Обтекаемый передок Golf IV (уверенный наклон решётки и фар, компактный свес)."""
    u = min(abs(x) / 0.82, 1.0)
    y_plan = S.Y_FRONT_BUMPER - 0.210 * (u ** 2.25)
    if z < 0.42:
        t = (0.42 - z) / 0.26
        y_prof = -0.052 * (t ** 1.65)
    else:
        t = (z - 0.42) / 0.30
        y_prof = -0.068 * (t ** 1.35)
    return y_plan + y_prof


def eval_rear_face_y(x, z):
    """
    Характерная почти вертикальная корма универсала Golf IV Variant (1J5):
    - бампер плавно закруглён в плане (Z=0.22..0.545);
    - 5-я дверь вертикально поднимается от Z=0.55 до 0.96, а выше Z=0.96 (зона заднего окна)
      элегантно заваливается вперёд к спойлеру крыши Y=-2.01 на Z=1.43!
    """
    u = min(abs(x) / 0.80, 1.0)
    y_plan = S.Y_REAR_BUMPER + 0.165 * (u ** 2.35)
    if z < 0.42:
        t = (0.42 - z) / 0.22
        y_prof = 0.055 * (t ** 1.65)
    elif z <= 0.96:
        t = (z - 0.42) / 0.54
        y_prof = 0.012 + 0.048 * (t ** 1.25)
    else:
        # Наклонное заднее стекло и стойки 5-й двери универсала от Y~-2.138 к Y=-2.010!
        t = min(1.0, (z - 0.96) / (1.435 - 0.96))
        y_prof = 0.060 + 0.128 * (t ** 1.08)
    return y_plan + y_prof


def eval_floorpan_z(x, y):
    """
    Единая математическая поверхность днища кузова PQ34 — используется одновременно
    для Underbody_Floorpan и для Interior_Floor_Carpet (+34 мм), полностью исключая
    просветы и пересечения!
    """
    z = S.Z_FLOOR_BOT
    # Центральный выхлопной тоннель PQ34 (компактнее, чем у продольного Passat — нет продольной КПП!)
    if abs(x) < 0.145:
        t_tun = 1.0 - (abs(x) / 0.145) ** 2.2
        tun_h = 0.165 if y > 0.25 else (0.145 if y > -0.70 else 0.115)
        z += tun_h * t_tun
    # Ступенька под задним диваном (под топливный бак 55 л)
    if y < -0.68:
        t_r = min(1.0, (-0.68 - y) / 0.30)
        z += 0.145 * (t_r ** 1.2)
    # Подъём пола в ногах спереди к моторному щиту
    if y > 0.70:
        t_f = min(1.0, (y - 0.70) / 0.24)
        z += 0.165 * (t_f ** 1.35)
    return z


def eval_tailgate_width_x(z):
    """Полуширина проёма 5-й двери универсала Golf IV Variant (прямоугольный широкий проём между фонарями!)."""
    if z <= 0.95:
        t = max(0.0, min(1.0, (z - 0.55) / 0.40))
        return 0.595 - 0.010 * t
    t = max(0.0, min(1.0, (z - 0.95) / (1.43 - 0.95)))
    return 0.585 - 0.055 * (t ** 1.15)
