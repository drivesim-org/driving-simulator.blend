# -*- coding: utf-8 -*-
"""
Параметрическая Class-A математическая поверхность кузова
Audi A4 B5 (8D, 1999 Facelift) Avant — 5-дверный спортивный универсал PL45.
Точно воспроизводит пропорции и пластику референсных фото 08, 09 и 10:
- стройный спортивный силуэт с низким клином капота и выраженными V-рёбрами к трапеции решётки Audi;
- чистая чёткая плечевая линия (shoulder crease) через утопленные ручки 1999 г.;
- длинная плавно ниспадающая крыша Avant и эффектно заваленная спортивная D-стойка + 5-я дверь (~33°);
- гладкие бесшовные обводы переднего и заднего бамперов рестайлинга 1999 г.
"""

import math
from mathutils import Vector
import specs as S


def interp1d_smooth(xs, ys, x):
    """
    Монотонная кубическая интерполяция Эрмита (Фрича–Карлсона / PCHIP).
    Сохраняет естественную гладкую производную на наклонных поверхностях — НОЛЬ ступенек и перегибов!
    """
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
            h00 =  2.0 * t3 - 3.0 * t2 + 1.0
            h10 =        t3 - 2.0 * t2 + t
            h01 = -2.0 * t3 + 3.0 * t2
            h11 =        t3 -       t2
            return h00 * ys[i] + h10 * hi * m[i] + h01 * ys[i + 1] + h11 * hi * m[i + 1]
    return ys[-1]


# 1. Максимальная полуширина кузова в плане (от -2.2875 до +2.2005; HALF_WIDTH = 0.8665 м)
_Y_WIDTH = [
    -2.2875, -2.220, -2.100, -1.920, -1.680, -1.3085, -0.920,
    -0.155,   0.420,  0.835,  1.3085,  1.660,  1.900,  2.060,  2.155,  2.2005
]
_X_MID = [
     0.460,   0.630,  0.755,  0.822,  0.854,   0.8665, 0.862,
     0.859,   0.859,  0.861,  0.8665, 0.852,  0.805,  0.708,  0.575,  0.435
]

# 2. Полуширина на поясной линии (плечо кузова / низ оконного проёма)
_X_BELT = [
     0.530,   0.640,  0.728,  0.782,  0.808,   0.818,  0.819,
     0.820,   0.819,  0.818,  0.810,  0.786,  0.738,  0.645,  0.525,  0.415
]

# 3. Полуширина у нижней кромки порога / низа бампера
_X_SILL = [
     0.445,   0.580,  0.688,  0.755,  0.790,   0.800,  0.798,
     0.796,   0.796,  0.798,  0.800,  0.784,  0.738,  0.645,  0.525,  0.405
]

# 4. Высота поясной линии (стройный стремительный клин Audi A4 B5!)
_Y_BELT_Z = [
    -2.2875, -2.075, -1.800, -1.3085, -0.850, -0.155,  0.835,  1.3085,  1.760,  1.970,  2.138,  2.2005
]
_Z_BELT = [
     0.916,   0.922,  0.920,   0.914,  0.905,  0.892,  0.865,   0.818,  0.752,  0.706,  0.668,  0.595
]

# 5. Высота нижней кромки борта / бампера (чистый спортивный силуэт B5)
_Y_BOT_Z = [
    -2.2875, -2.140, -1.680, -1.000,  0.920,  1.680,  2.100,  2.2005
]
_Z_BOT = [
     0.238,   0.214,  0.194,  0.162,  0.162,  0.165,  0.162,  0.188
]

# 6. Центральная линия капота Audi A4 B5 (длинный низкий капот с плавным спадом к трапеции решётки!)
_Y_HOOD = [0.835, 1.120, 1.420, 1.700, 1.940, 2.070, 2.138]
_Z_HOOD_C = [0.895, 0.862, 0.822, 0.778, 0.734, 0.704, 0.688]

# 7. Фирменный длинный спортивный профиль крыши Audi A4 B5 Avant (высота 1.417 м -> плавный спуск к 5-й двери Y=-1.905!)
_Y_GREENHOUSE = [
    -1.930, -1.905, -1.720, -1.350, -0.850, -0.350,  0.020,  0.165,  0.480,  0.835
]
_Z_ROOF_C = [
     1.376,  1.392,  1.404,  1.412,  1.416,  1.417,  1.405,  1.388,  1.178,  0.896
]
_Z_ROOF_RAIL = [
     1.346,  1.360,  1.372,  1.380,  1.384,  1.385,  1.373,  1.356,  1.150,  0.868
]
_X_ROOF_RAIL = [
     0.588,  0.582,  0.576,  0.578,  0.580,  0.580,  0.584,  0.594,  0.678,  0.785
]


def eval_x_mid(y):
    return interp1d_smooth(_Y_WIDTH, _X_MID, y)


def eval_x_belt(y):
    return interp1d_smooth(_Y_WIDTH, _X_BELT, y)


def eval_x_sill(y):
    return interp1d_smooth(_Y_WIDTH, _X_SILL, y)


def eval_z_belt(y):
    return interp1d_smooth(_Y_BELT_Z, _Z_BELT, y)


def eval_z_bot(y):
    return interp1d_smooth(_Y_BOT_Z, _Z_BOT, y)


def eval_hood_z(x, y):
    """Гладкий капот Audi A4 B5 с двумя чёткими сходящимися рёбрами к верхним углам трапеции решётки!"""
    zc = interp1d_smooth(_Y_HOOD, _Z_HOOD_C, y)
    zb = eval_z_belt(y)
    xb = max(eval_x_belt(y), 0.1)
    u = min(abs(x) / xb, 1.15)
    z_base = zc - (zc - zb) * (u ** 2.15)
    # Характерные сходящиеся линии капота Audi A4 B5 (от оснований стоек A к углам трапеции решётки)
    t_len = max(0.0, min(1.0, (y - S.Y_COWL) / (S.Y_GRILLE_TOP - S.Y_COWL)))
    x_crease = 0.58 * (1.0 - t_len) + 0.328 * t_len
    if abs(x) < x_crease:
        dome = 0.0115 * math.sin(t_len * math.pi) * (1.0 - (abs(x) / max(x_crease, 0.05)) ** 2.2)
        z_base += dome
    if y > 2.04:
        drop = ((y - 2.04) / (S.Y_GRILLE_TOP - 2.04)) ** 2 * 0.012
        z_base -= drop
    return z_base


def eval_greenhouse_rail(y):
    x_r = interp1d_smooth(_Y_GREENHOUSE, _X_ROOF_RAIL, y)
    z_r = interp1d_smooth(_Y_GREENHOUSE, _Z_ROOF_RAIL, y)
    z_c = interp1d_smooth(_Y_GREENHOUSE, _Z_ROOF_C, y)
    return x_r, z_r, z_c


def eval_roof_z(x, y):
    x_r, z_r, z_c = eval_greenhouse_rail(y)
    u = min(abs(x) / max(x_r, 0.05), 1.15)
    return z_c - (z_c - z_r) * (u ** 2.0)


def eval_body_side_x(y, z, include_wheel_flare=True):
    """
    Чистый поджатый борт Audi A4 B5 (фото 08, 09, 10):
    - чёткое плечевое ребро (shoulder crease) вдоль всей поясной линии;
    - плавный объём средней части без «пузатости»;
    - лёгкая выштамповка под тонкий нижний молдинг в цвет кузова;
    - выраженные круглые колёсные арки!
    """
    z_bot = eval_z_bot(y)
    z_belt = eval_z_belt(y)
    x_sill = eval_x_sill(y)
    x_mid = eval_x_mid(y)
    x_belt = eval_x_belt(y)

    t = (z - z_bot) / max(z_belt - z_bot, 0.05)
    t = max(0.0, min(1.0, t))

    if t < 0.14:
        u = t / 0.14
        x = x_sill + (x_mid * 0.975 - x_sill) * (u ** 0.76)
    elif t < 0.45:
        u = (t - 0.14) / 0.31
        x = x_mid * 0.975 + (x_mid - x_mid * 0.975) * math.sin(u * math.pi * 0.5)
    else:
        u = (t - 0.45) / 0.55
        x = x_mid - (x_mid - x_belt) * (u ** 1.50)
        # Чёткое поджатие плечевой грани (signature Audi B5 shoulder crease)
        if t > 0.85:
            x -= 0.0065 * ((t - 0.85) / 0.15) ** 1.4

    # Лёгкая канавка под тонкий нижний боковой молдинг Audi B5 (Z ~ 0.388)
    if -1.05 < y < 0.95 and abs(z - S.Z_RUB_STRIP) < 0.022:
        x -= 0.0020 * math.cos((z - S.Z_RUB_STRIP) / 0.022 * math.pi * 0.5)

    if include_wheel_flare:
        for (y_ax, r_arch) in [(S.Y_FRONT_AXLE, S.ARCH_RADIUS_F), (S.Y_REAR_AXLE, S.ARCH_RADIUS_R)]:
            dist = math.hypot(y - y_ax, z - S.TIRE_RADIUS)
            if r_arch - 0.01 < dist < r_arch + 0.090 and z > S.Z_SILL_BOT - 0.01:
                u_fl = (dist - r_arch) / 0.090
                if 0.0 <= u_fl <= 1.0:
                    x += 0.014 * math.sin((1.0 - u_fl) * math.pi * 0.85)
    return x


def eval_greenhouse_side_x(y, z):
    """Спортивный завал остекления и стоек внутрь (tumblehome) по всей длине Avant от A до D-стойки."""
    z_belt = eval_z_belt(y)
    x_belt = eval_x_belt(y)
    x_rail, z_rail, _ = eval_greenhouse_rail(y)
    t = (z - z_belt) / max(z_rail - z_belt, 0.02)
    t = max(0.0, min(1.0, t))
    bulge = 0.014 * math.sin(t * math.pi)
    return x_belt * (1.0 - t) + x_rail * t + bulge


def eval_front_face_y(x, z):
    """
    Чистый, гармонично скруглённый передок Audi A4 B5 (1999 Facelift, фото 08 & 10):
    мягкая горизонтальная грань бампера на Z=0.43, аккуратный наклон решётки и цельных фар Valeo.
    """
    u = min(abs(x) / 0.82, 1.0)
    y_plan = S.Y_FRONT_BUMPER - 0.228 * (u ** 2.15)
    if z < 0.42:
        t = (0.42 - z) / 0.26
        y_prof = -0.056 * (t ** 1.60)
    else:
        t = (z - 0.42) / 0.28
        y_prof = -0.068 * (t ** 1.32)
    return y_plan + y_prof


def eval_rear_face_y(x, z):
    """
    Культовая спортивная корма универсала Audi A4 B5 Avant (фото 09):
    - гладкий скруглённый бампер (Z=0.22..0.545) с аккуратной погрузочной полкой;
    - слегка наклонённая нижняя часть 5-й двери (Z=0.55..0.925);
    - выразительно заваленная вперёд (~33°) верхняя оконная рама 5-й двери от Y=-2.185 к крыше Y=-1.905!
    """
    u = min(abs(x) / 0.80, 1.0)
    y_plan = S.Y_REAR_BUMPER + 0.205 * (u ** 2.22)
    if z < 0.41:
        t = (0.41 - z) / 0.20
        y_prof = 0.064 * (t ** 1.55)
    elif z <= 0.550:
        # Гладкий непрерывный верхний срез бампера без ступеньки на Z=0.41
        t = (z - 0.41) / 0.140
        y_prof = 0.032 * (t ** 1.35)
    elif z <= 0.925:
        t = (z - 0.41) / 0.515
        y_prof = 0.014 + 0.088 * (t ** 1.25)
    else:
        # Спортивный завал (~33°) заднего окна и D-стоек Audi A4 B5 Avant к крыше Y=-1.905!
        t = min(1.0, (z - 0.925) / (1.392 - 0.925))
        y_prof = 0.102 + 0.278 * (t ** 1.04)
    return y_plan + y_prof


def eval_floorpan_z(x, y):
    """
    Единая математическая поверхность днища платформы PL45 — используется для
    Underbody_Floorpan и Interior_Floor_Carpet (+34 мм), полностью исключая просветы и клиппинг!
    """
    z = S.Z_FLOOR_BOT
    if abs(x) < 0.172:
        t_tun = 1.0 - (abs(x) / 0.172) ** 2.2
        tun_h = 0.222 if y > 0.28 else (0.174 if y > -0.76 else 0.130)
        z += tun_h * t_tun
    if y < -0.68:
        t_r = min(1.0, (-0.68 - y) / 0.32)
        z += 0.145 * (t_r ** 1.2)
    if y > 0.68:
        t_f = min(1.0, (y - 0.68) / 0.26)
        z += 0.170 * (t_f ** 1.35)
    return z


def eval_hood_seam_x(y):
    """
    Точная полуширина крышки капота Audi A4 B5 от стоек A (Y=0.86) до
    трапециевидной решётки (Y=2.138): боковой шов плавно сужается к углам решётки!
    """
    x_lim = eval_x_belt(y) - 0.068
    if y > 1.88:
        t_f = max(0.0, min(1.0, (y - 1.88) / (S.Y_GRILLE_TOP - 1.88)))
        x_lim = x_lim * (1.0 - t_f ** 1.25) + 0.342 * (t_f ** 1.25)
    return x_lim


def eval_headlight_top_z(x):
    """
    Верхняя линия цельной хрустальной фары Valeo 1999 г. Audi A4 B5,
    герметично сопряжённая с кромкой капота и переднего крыла!
    """
    ax = abs(x)
    t = max(0.0, min(1.0, (ax - 0.340) / (0.735 - 0.340)))
    y_edge = 2.118 * (1.0 - t) + 1.964 * t
    if ax < 0.610:
        z_base = eval_hood_z(ax, y_edge) - 0.004
    else:
        u_f = min(1.0, (ax - 0.610) / (0.735 - 0.610))
        z_h = eval_hood_z(0.610, 2.012) - 0.004
        z_b = eval_z_belt(1.964) - 0.004
        z_base = z_h * (1.0 - u_f) + z_b * u_f
    return z_base


def eval_tailgate_width_x(z):
    """
    Полуширина проёма и 5-й двери Audi A4 B5 Avant:
    - внизу между вертикальными задними фонарями (Z=0.55..0.925): ровная, слегка расширяется вверх (0.562..0.576);
    - выше поясной линии (Z=0.925..1.390): плавно сужается к крыше вслед за спортивным tumblehome D-стоек!
    """
    if z <= 0.925:
        t = max(0.0, min(1.0, (z - 0.550) / (0.925 - 0.550)))
        return 0.562 + 0.014 * t
    t = max(0.0, min(1.0, (z - 0.925) / (1.390 - 0.925)))
    return 0.576 - 0.068 * (t ** 1.15)
