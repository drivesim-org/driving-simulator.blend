# -*- coding: utf-8 -*-
"""
Параметрическая Class-A поверхность кузова флагманского бизнес-седана
Opel Omega B (1999 Facelift / B2) · 2.5 V6 ECOTEC (4.898 x 1.776 x 1.455 м, база 2.730 м):
- Длинный солидный обтекаемый силуэт с характерным клиновидным подъёмом поясной линии к высокой корме;
- Фирменный капот 1999 Facelift с двумя выштамповками к интегрированной трапециевидной решётке радиатора;
- Большие хрустальные прозрачные ксеноновые фары Facelift 1999, плавно сопряжённые с решёткой и бампером;
- Гладкая покатая задняя стойка (C-pillar) с округлённым задним окном и форточкой задней двери;
- Высокая элегантная корма Omega B2 с широкими 2-секционными фонарями и нишей номера в заднем бампере!
"""

import math
from mathutils import Vector
from geom_utils import interp1d_smooth
import specs as S

# 1. Максимальная полуширина кузова (HALF_WIDTH = 0.888 м, полная ширина ровно 1.776 м!)
_Y_WIDTH = [
    -2.558, -2.495, -2.365, -2.140, -1.800, -1.365, -0.880,
    -0.170,  0.420,  0.815,  1.365,  1.780,  2.055,  2.215,  2.305,  2.340
]
_X_MID = [
     0.455,  0.648,  0.778,  0.846,  0.875,  0.888,  0.884,
     0.882,  0.882,  0.884,  0.888,  0.872,  0.822,  0.725,  0.585,  0.435
]

# 2. Полуширина на поясной линии (мягкое округлое бизнес-плечо Opel Omega B2!)
_X_BELT = [
     0.545,  0.672,  0.758,  0.812,  0.838,  0.848,  0.850,
     0.850,  0.849,  0.848,  0.842,  0.820,  0.776,  0.690,  0.556,  0.420
]

# 3. Полуширина у нижней кромки порога / низа бампера
_X_SILL = [
     0.445,  0.605,  0.720,  0.790,  0.822,  0.832,  0.830,
     0.828,  0.828,  0.830,  0.832,  0.814,  0.768,  0.680,  0.548,  0.415
]

# 4. Высота поясной линии (характерный обтекаемый клин Omega B2 от низкого носа к солидной корме!)
_Y_BELT_Z = [
    -2.558, -2.448, -2.140, -1.720, -1.150, -0.170,  0.815,  1.365,  1.860,  2.055,  2.278,  2.340
]
_Z_BELT = [
     0.885,  0.946,  0.960,  0.962,  0.946,  0.916,  0.892,  0.858,  0.806,  0.768,  0.696,  0.635
]

# 5. Высота нижней кромки борта / бампера
_Y_BOT_Z = [
    -2.558, -2.420, -1.960, -1.040,  1.000,  1.850,  2.240,  2.340
]
_Z_BOT = [
     0.232,  0.214,  0.194,  0.168,  0.168,  0.172,  0.170,  0.195
]

# 6. Центральная линия длинного обтекаемого капота V6 и высокой крышки багажника Omega B2
_Y_HOOD = [0.815, 1.120, 1.440, 1.760, 2.020, 2.185, 2.280]
_Z_HOOD_C = [0.930, 0.904, 0.870, 0.826, 0.774, 0.735, 0.706]

_Y_TRUNK = [-2.452, -2.280, -2.020, -1.720]
_Z_TRUNK_C = [0.952, 0.964, 0.972, 0.978]

# 7. Обтекаемый дугообразный силуэт крыши Opel Omega B2 (высота строго 1.455 м!)
_Y_GREENHOUSE = [
    -1.720, -1.490, -1.240, -0.955, -0.640, -0.340,  0.130,  0.465,  0.815
]
_Z_ROOF_C = [
     0.980,  1.124,  1.280,  1.412,  1.446,  1.455,  1.418,  1.224,  0.932
]
_Z_ROOF_RAIL = [
     0.958,  1.096,  1.250,  1.380,  1.412,  1.418,  1.388,  1.196,  0.902
]
_X_ROOF_RAIL = [
     0.794,  0.746,  0.692,  0.630,  0.610,  0.606,  0.620,  0.692,  0.804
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
    """Обтекаемый капот Opel Omega B2 (1999 Facelift) с фирменным V-рельефом к трапециевидной решётке."""
    zc = interp1d_smooth(_Y_HOOD, _Z_HOOD_C, y)
    zb = eval_z_belt(y)
    xb = max(eval_x_belt(y), 0.1)
    u = min(abs(x) / xb, 1.15)
    z_base = zc - (zc - zb) * (u ** 2.15)
    # Характерные сходящиеся V-рёбра капота Omega B2 (фото 04: от A-стоек к углам решётки радиатора!)
    t_len = max(0.0, min(1.0, (y - 0.815) / (2.280 - 0.815)))
    x_crease = 0.56 * (1.0 - t_len) + 0.345 * t_len
    if abs(x) < x_crease:
        dome = 0.015 * math.sin(t_len * math.pi) * (1.0 - (abs(x) / max(x_crease, 0.05)) ** 2.4)
        z_base += dome
    if y > 2.19:
        drop = ((y - 2.19) / 0.090) ** 2 * 0.011
        z_base -= drop
    return z_base


def eval_trunk_z(x, y):
    zc = interp1d_smooth(_Y_TRUNK, _Z_TRUNK_C, y)
    zb = eval_z_belt(y)
    xb = max(eval_x_belt(y), 0.1)
    u = min(abs(x) / xb, 1.15)
    z = zc - (zc - zb) * (u ** 2.30)
    if y < -2.38:
        t = (-2.38 - y) / 0.072
        z -= 0.007 * (t ** 2)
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
    """Плавный солидный борт Opel Omega B2 с мягкой плечевой линией и аккуратными арками колёс."""
    z_bot = eval_z_bot(y)
    z_belt = eval_z_belt(y)
    x_sill = eval_x_sill(y)
    x_mid = eval_x_mid(y)
    x_belt = eval_x_belt(y)

    t = (z - z_bot) / max(z_belt - z_bot, 0.05)
    t = max(0.0, min(1.0, t))

    if t < 0.15:
        u = t / 0.15
        x = x_sill + (x_mid * 0.976 - x_sill) * (u ** 0.74)
    elif t < 0.50:
        u = (t - 0.15) / 0.35
        x = x_mid * 0.976 + (x_mid - x_mid * 0.976) * math.sin(u * math.pi * 0.5)
    else:
        u = (t - 0.50) / 0.50
        x = x_mid - (x_mid - x_belt) * (u ** 1.48)
        # Мягкое продольное ребро жёсткости на уровне овальных ручек Omega B (фото 04/05)
        if 0.70 < t < 0.86:
            x += 0.0038 * math.sin((t - 0.70) / 0.16 * math.pi)
        if t > 0.90:
            x -= 0.0035 * ((t - 0.90) / 0.10) ** 1.5

    # Лёгкая технологическая канавка под окрашенный боковой молдинг Omega B2
    if -1.30 < y < 1.10 and abs(z - S.Z_RUB_STRIP) < 0.028:
        x -= 0.0020 * math.cos((z - S.Z_RUB_STRIP) / 0.028 * math.pi * 0.5)

    if include_wheel_flare:
        for (y_ax, r_arch) in [(S.Y_FRONT_AXLE, S.ARCH_RADIUS_F), (S.Y_REAR_AXLE, S.ARCH_RADIUS_R)]:
            dist = math.hypot(y - y_ax, z - S.TIRE_RADIUS)
            if r_arch - 0.01 < dist < r_arch + 0.090 and z > S.Z_SILL_BOT - 0.01:
                u_fl = (dist - r_arch) / 0.090
                if 0.0 <= u_fl <= 1.0:
                    x += 0.012 * math.sin((1.0 - u_fl) * math.pi * 0.85)
    return x


def eval_greenhouse_side_x(y, z):
    z_belt = eval_z_belt(y)
    x_belt = eval_x_belt(y)
    x_rail, z_rail, _ = eval_greenhouse_rail(y)
    t = (z - z_belt) / max(z_rail - z_belt, 0.02)
    t = max(0.0, min(1.0, t))
    bulge = 0.015 * math.sin(t * math.pi)
    return x_belt * (1.0 - t) + x_rail * t + bulge


def eval_front_face_y(x, z):
    """Аэродинамический обтекаемый нос Opel Omega B2 (1999 Facelift — плавный клин к решётке и бамперу!)."""
    u = min(abs(x) / 0.84, 1.0)
    y_plan = S.Y_FRONT_BUMPER - 0.258 * (u ** 2.08)
    if z < 0.42:
        t = (0.42 - z) / 0.26
        y_prof = -0.058 * (t ** 1.52)
    else:
        t = (z - 0.42) / 0.30
        y_prof = -0.068 * (t ** 1.28)
    return y_plan + y_prof


def eval_rear_face_y(x, z):
    """Солидная высокая корма Opel Omega B2 (фото 05: чёткий выступ бампера и ровная плоскость крышки багажника!)."""
    u = min(abs(x) / 0.84, 1.0)
    y_plan = S.Y_REAR_BUMPER + 0.220 * (u ** 2.12)
    if z > S.Z_REAR_BUMPER_SEAM:
        t = (z - S.Z_REAR_BUMPER_SEAM) / 0.38
        y_prof = 0.044 + 0.072 * (t ** 1.15)
    elif z < 0.42:
        t = (0.42 - z) / 0.21
        y_prof = 0.064 * (t ** 1.50)
    else:
        t = (z - 0.42) / (S.Z_REAR_BUMPER_SEAM - 0.42)
        y_prof = 0.018 * (t ** 1.6)
    return y_plan + y_prof


def eval_omega_cpillar_y(t_z):
    """
    Характерная плавно скруглённая задняя кромка бокового окна Opel Omega B2 (фото 04 и 05):
    t_z = 0 у поясной линии (z_belt), t_z = 1 у крыши (Y = -0.955).
    Образует изящную округлую каплевидную форму задней форточки и покатую C-стойку бизнес-седана!
    """
    t = max(0.0, min(1.0, t_z))
    y_lin = -1.245 * (1.0 - t) + (-0.955) * t
    # Мягкий выпуклый дугообразный изгиб окна в верхней трети (как на фото 04 и 05!)
    bow = -0.048 * math.sin(t * math.pi) * (0.45 + 0.55 * t)
    return y_lin + bow


def eval_floorpan_z(x, y):
    """
    Единая математическая поверхность несущего днища Opel Omega B (GM V-Platform, RWD):
    глубокий центральный тоннель для 5-МКПП Getrag R25/R28 и 2-секционного карданного вала,
    подъём над задней независимой подвеской на косых рычагах и задним редуктором!
    Используется синхронно для Underbody_Floorpan и Interior_Floor_Carpet (+36 мм).
    """
    z = S.Z_FLOOR_BOT
    if abs(x) < 0.180:
        t_tun = 1.0 - (abs(x) / 0.180) ** 2.1
        tun_h = 0.228 if y > 0.22 else (0.188 if y > -0.78 else 0.142)
        z += tun_h * t_tun
    if y < -0.74:
        t_r = min(1.0, (-0.74 - y) / 0.36)
        z += 0.152 * (t_r ** 1.2)
    if y > 0.68:
        t_f = min(1.0, (y - 0.68) / 0.29)
        z += 0.180 * (t_f ** 1.35)
    return z


def eval_hood_seam_x(y):
    """Точная полуширина крышки капота Opel Omega B2 (плавно сужается к углам решётки над фарами)."""
    x_lim = eval_x_belt(y) - 0.068
    if y > 2.02:
        t_f = max(0.0, min(1.0, (y - 2.02) / (S.Y_GRILLE_TOP - 2.02)))
        x_lim = x_lim * (1.0 - t_f ** 1.25) + 0.376 * (t_f ** 1.25)
    return x_lim


def eval_grille_half_x(z):
    """
    Трапециевидная интегрированная в капот решётка радиатора Opel Omega B2 (1999 Facelift, фото 04!):
    шире сверху (±0.352 м у Z=0.692), элегантно сужается книзу (±0.285 м у Z=0.562)!
    """
    t = max(0.0, min(1.0, (z - 0.562) / (0.692 - 0.562)))
    return 0.285 + (0.352 - 0.285) * (t ** 0.92)


def eval_headlight_in_x(z):
    """Внутренняя наклонная граница фары Omega B2 (строго параллельна трапециевидной решётке с зазором!)."""
    return eval_grille_half_x(z) + 0.028


def eval_headlight_top_z(x):
    """Верхняя кромка больших хрустальных фар Opel Omega B2 (без щели и без выступа над крылом!)."""
    ax = abs(x)
    t = max(0.0, min(1.0, (ax - 0.370) / (0.785 - 0.370)))
    y_edge = 2.248 * (1.0 - t) + 2.055 * t
    if ax < 0.625:
        z_base = eval_hood_z(ax, y_edge) - 0.002
    else:
        u_f = min(1.0, (ax - 0.625) / (0.785 - 0.625))
        z_h = eval_hood_z(0.625, 2.136) - 0.002
        z_b = eval_z_belt(2.055) - 0.009
        z_base = z_h * (1.0 - u_f) + z_b * u_f - 0.004 * (u_f ** 1.8)
    return z_base


def eval_headlight_bot_z(x):
    """Плавная нижняя кромка больших хрустальных ксеноновых фар Omega B2 (фото 04: над линией бампера Z=0.556)."""
    ax = abs(x)
    t = max(0.0, min(1.0, (ax - 0.310) / (0.785 - 0.310)))
    return 0.560 + 0.018 * (t ** 1.25)


def eval_trunk_seam_x(y):
    """Полуширина верхней горизонтальной деки крышки багажника Opel Omega B2."""
    t = max(0.0, min(1.0, (-1.725 - y) / (-1.725 - (-2.448))))
    return 0.662 * (1.0 - t) + 0.636 * t


def eval_taillight_omega_in_x(z):
    """
    Линия разъёма крышки багажника и наружной секции заднего фонаря Opel Omega B2 (1999 Facelift, фото 05!):
    проходит вертикально по |X| = 0.558 в зоне 2-секционных фонарей (Z = 0.576 .. 0.848),
    а выше плавно расширяется до 0.636 к углу крышки багажника!
    """
    if z <= 0.848:
        return 0.558
    u = min(1.0, (z - 0.848) / (0.946 - 0.848))
    return 0.558 + 0.078 * (u ** 1.35)
