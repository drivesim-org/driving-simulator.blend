# -*- coding: utf-8 -*-
"""
Параметрическая Class-A поверхность кузова VW Passat B5 GP (3BG, 10/2000) Седан (3B3).
Уточнённая версия 2: плавный аэродинамический спад капота к решётке, гармоничная
задняя часть с мягким скосом крышки багажника и идеальным переходом к задним фонарям 3BG.
"""

import math
from mathutils import Vector
from geom_utils import interp1d_smooth
import specs as S

# 1. Максимальная полуширина кузова (в районе молдинга / максимума выпуклости борта)
_Y_WIDTH = [
    -2.3665, -2.310, -2.200, -2.020, -1.750, -1.3515, -0.950,
    -0.155,   0.450,  0.865,  1.3515,  1.750,  2.020,  2.200,  2.300,  2.3365
]
_X_MID = [
     0.440,   0.610,  0.745,  0.822,  0.858,   0.873,  0.869,
     0.866,   0.866,  0.868,  0.873,  0.858,  0.812,  0.708,  0.565,  0.420
]

# 2. Полуширина на поясной линии (плечо кузова / низ стёкол)
_X_BELT = [
     0.520,   0.625,  0.715,  0.778,  0.812,   0.824,  0.825,
     0.826,   0.825,  0.824,  0.818,  0.794,  0.746,  0.650,  0.520,  0.400
]

# 3. Полуширина у нижней кромки порога / низа бампера
_X_SILL = [
     0.435,   0.570,  0.680,  0.755,  0.795,   0.806,  0.804,
     0.802,   0.802,  0.804,  0.806,  0.790,  0.745,  0.650,  0.525,  0.395
]

# 4. Высота поясной линии (элегантный обтекаемый клин Passat B5.5 с плавным спадом на носу!)
_Y_BELT_Z = [
    -2.3665, -2.235, -1.950, -1.620, -1.030, -0.155, 0.865, 1.3515, 1.850, 2.130, 2.265, 2.3365
]
_Z_BELT = [
     0.840,   0.896,  0.928,  0.940,  0.934,  0.916, 0.888,  0.842, 0.774, 0.712, 0.674,  0.600
]

# 5. Высота нижней кромки борта / бампера (ровная линия порога без «клыков»!)
_Y_BOT_Z = [
    -2.3665, -2.240, -1.750, -1.050,  0.950, 1.750,  2.240, 2.3365
]
_Z_BOT = [
     0.252,   0.222,  0.205,  0.172,  0.172, 0.176,  0.172,  0.198
]

# 6. Центральная линия капота и крышки багажника (обтекаемый клин Passat 3BG с точной высотой 0.692 над решёткой!)
_Y_HOOD = [0.865, 1.150, 1.450, 1.750, 2.020, 2.165, 2.268]
_Z_HOOD_C = [0.922, 0.890, 0.854, 0.810, 0.760, 0.728, 0.704]

_Y_TRUNK = [-2.238, -2.120, -1.900, -1.620]
_Z_TRUNK_C = [0.916, 0.935, 0.954, 0.966]

# 7. Фирменная арочная дуга крыши Passat B5 / 3BG (плавный единый купол без излома на C-стойке!)
_Y_GREENHOUSE = [
    -1.620, -1.420, -1.200, -0.950, -0.700, -0.320,  0.050,  0.420,  0.865
]
_Z_ROOF_C = [
     0.968,  1.106,  1.248,  1.364,  1.430,  1.454,  1.426,  1.242,  0.926
]
_Z_ROOF_RAIL = [
     0.946,  1.080,  1.220,  1.338,  1.406,  1.432,  1.402,  1.216,  0.900
]
_X_ROOF_RAIL = [
     0.772,  0.728,  0.674,  0.618,  0.594,  0.584,  0.594,  0.664,  0.778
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
    zc = interp1d_smooth(_Y_HOOD, _Z_HOOD_C, y)
    zb = eval_z_belt(y)
    xb = max(eval_x_belt(y), 0.1)
    u = min(abs(x) / xb, 1.15)
    z_base = zc - (zc - zb) * (u ** 2.15)
    # Характерные V-рёбра силового купола B5.5
    t_len = max(0.0, min(1.0, (y - 0.865) / (2.268 - 0.865)))
    x_crease = 0.61 * (1.0 - t_len) + 0.355 * t_len
    if abs(x) < x_crease:
        dome = 0.011 * math.sin(t_len * math.pi) * (1.0 - (abs(x) / max(x_crease, 0.05)) ** 2)
        z_base += dome
    if y > 2.16:
        drop = ((y - 2.16) / 0.108) ** 2 * 0.014
        z_base -= drop
    return z_base


def eval_trunk_z(x, y):
    zc = interp1d_smooth(_Y_TRUNK, _Z_TRUNK_C, y)
    zb = eval_z_belt(y)
    xb = max(eval_x_belt(y), 0.1)
    u = min(abs(x) / xb, 1.15)
    z = zc - (zc - zb) * (u ** 2.2)
    if y < -2.18:
        t = (-2.18 - y) / 0.058
        z -= 0.008 * (t ** 2)
    return z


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
    z_bot = eval_z_bot(y)
    z_belt = eval_z_belt(y)
    x_sill = eval_x_sill(y)
    x_mid = eval_x_mid(y)
    x_belt = eval_x_belt(y)

    t = (z - z_bot) / max(z_belt - z_bot, 0.05)
    t = max(0.0, min(1.0, t))

    if t < 0.14:
        u = t / 0.14
        x = x_sill + (x_mid * 0.975 - x_sill) * (u ** 0.75)
    elif t < 0.44:
        u = (t - 0.14) / 0.30
        x = x_mid * 0.975 + (x_mid - x_mid * 0.975) * math.sin(u * math.pi * 0.5)
    else:
        u = (t - 0.44) / 0.56
        x = x_mid - (x_mid - x_belt) * (u ** 1.55)
        if t > 0.88:
            x -= 0.005 * ((t - 0.88) / 0.12) ** 1.5

    if -1.05 < y < 1.00 and abs(z - S.Z_RUB_STRIP) < 0.028:
        x -= 0.0025 * math.cos((z - S.Z_RUB_STRIP) / 0.028 * math.pi * 0.5)

    if include_wheel_flare:
        for (y_ax, r_arch) in [(S.Y_FRONT_AXLE, S.ARCH_RADIUS_F), (S.Y_REAR_AXLE, S.ARCH_RADIUS_R)]:
            dist = math.hypot(y - y_ax, z - S.TIRE_RADIUS)
            if r_arch - 0.01 < dist < r_arch + 0.095 and z > S.Z_SILL_BOT - 0.01:
                u_fl = (dist - r_arch) / 0.095
                if 0.0 <= u_fl <= 1.0:
                    x += 0.014 * math.sin((1.0 - u_fl) * math.pi * 0.85)
    return x


def eval_greenhouse_side_x(y, z):
    z_belt = eval_z_belt(y)
    x_belt = eval_x_belt(y)
    x_rail, z_rail, _ = eval_greenhouse_rail(y)
    t = (z - z_belt) / max(z_rail - z_belt, 0.02)
    t = max(0.0, min(1.0, t))
    bulge = 0.014 * math.sin(t * math.pi)
    return x_belt * (1.0 - t) + x_rail * t + bulge


def eval_front_face_y(x, z):
    # Мягкий, обтекаемый овал носа реального Passat B5 / 3BG (без «кирпичных» углов!)
    u = min(abs(x) / 0.84, 1.0)
    y_plan = S.Y_FRONT_BUMPER - 0.258 * (u ** 2.08)
    if z < 0.43:
        t = (0.43 - z) / 0.27
        y_prof = -0.062 * (t ** 1.60)
    else:
        t = (z - 0.43) / 0.28
        y_prof = -0.078 * (t ** 1.32)
    return y_plan + y_prof


def eval_rear_face_y(x, z):
    # Плавно скруглённая корма и поджатая нижняя часть заднего бампера Passat B5 / 3BG
    u = min(abs(x) / 0.82, 1.0)
    y_plan = S.Y_REAR_BUMPER + 0.252 * (u ** 2.08)
    if z > 0.56:
        t = (z - 0.56) / 0.36
        y_prof = 0.054 + 0.076 * (t ** 1.15)
    elif z < 0.43:
        t = (0.43 - z) / 0.22
        y_prof = 0.084 * (t ** 1.58)
    else:
        t = (z - 0.43) / 0.13
        y_prof = 0.014 * (t ** 1.9)
    return y_plan + y_prof


def eval_dlo_top_z(y):
    _, z_rail, _ = eval_greenhouse_rail(y)
    if y < -0.90:
        # Культовый мягко-скруглённый задний уголок форточки Passat B5 на элегантной C-стойке!
        t = max(0.0, min(1.0, (-0.90 - y) / (-0.90 - (-1.28))))
        z_belt = eval_z_belt(y)
        z_top = z_rail - 0.036
        return z_top * (1.0 - t ** 1.85) + (z_belt + 0.022) * (t ** 1.85)
    return z_rail - 0.036


def eval_floorpan_z(x, y):
    """
    Единая математическая поверхность днища кузова — используется одновременно
    для Underbody_Floorpan и для Interior_Floor_Carpet (+22 мм), полностью исключая
    проникновение ковролина сквозь днище снизу или просвечивание днища в салоне!
    """
    z = S.Z_FLOOR_BOT
    if abs(x) < 0.175:
        t_tun = 1.0 - (abs(x) / 0.175) ** 2.2
        tun_h = 0.230 if y > 0.30 else (0.180 if y > -0.80 else 0.135)
        z += tun_h * t_tun
    if y < -0.72:
        t_r = min(1.0, (-0.72 - y) / 0.34)
        z += 0.148 * (t_r ** 1.2)
    if y > 0.72:
        t_f = min(1.0, (y - 0.72) / 0.28)
        z += 0.175 * (t_f ** 1.35)
    return z


def eval_taillight_3bg_in_x(z):
    """
    Внутренняя граница КУПОЛЬНО-АРОЧНОГО заднего фонаря Passat B5 GP (3BG):
    снизу ровная и широкая (0.564), а выше z=0.745 плавно закругляется в полукруглую арку вокруг верхнего
    красного круга к z=0.916 (крышка багажника и водосток точно повторяют эту же дугу!).
    """
    if z <= 0.745:
        return 0.564
    u = min(1.0, (z - 0.745) / (0.916 - 0.745))
    return 0.564 + 0.066 * (1.0 - math.sqrt(max(0.0, 1.0 - u ** 2)))


def eval_trunk_seam_x(y):
    """Точная полуширина верхней деки крышки багажника от заднего стекла до арочного купола фонарей 3BG."""
    t = max(0.0, min(1.0, (-1.625 - y) / (-1.625 - (-2.230))))
    return 0.642 * (1.0 - t) + 0.626 * t


def eval_hood_seam_x(y):
    """Точная полуширина крышки капота от стоек A (Y=0.90) до трапециевидной решётки 3BG (Y=2.263)."""
    x_lim = eval_x_belt(y) - 0.072
    if y > 2.02:
        t_f = max(0.0, min(1.0, (y - 2.02) / (2.263 - 2.02)))
        x_lim = x_lim * (1.0 - t_f ** 1.25) + 0.356 * (t_f ** 1.25)
    return x_lim


def eval_headlight_top_z(x):
    """
    Точная верхняя дуга передней фары Passat B5 GP (3BG), герметично сопряжённая
    с кромкой капота и переднего крыла (без выступающего канта над капотом!).
    """
    ax = abs(x)
    t = max(0.0, min(1.0, (ax - 0.365) / (0.745 - 0.365)))
    y_edge = 2.242 * (1.0 - t) + 2.084 * t
    if ax < 0.625:
        z_base = eval_hood_z(ax, y_edge) - 0.004
    else:
        u_f = min(1.0, (ax - 0.625) / (0.745 - 0.625))
        z_h = eval_hood_z(0.625, 2.132) - 0.004
        z_b = eval_z_belt(2.084) - 0.004
        z_base = z_h * (1.0 - u_f) + z_b * u_f
    return z_base
