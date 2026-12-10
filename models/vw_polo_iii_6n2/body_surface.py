# -*- coding: utf-8 -*-
"""
Параметрическая Class-A математическая поверхность кузова
VW Polo III GP (6N2, 2000) — рестайлинговый 5-дверный хэтчбек на платформе A03 (PQ23):
- фирменный ПОЛУКРУГЛЫЙ ВЫРЕЗ в передней кромке капота 6N2 под крупную эмблему VW;
- более гладкий, современный передок и бамперы с защитными накладками в цвет кузова;
- единая функция eval_tl_side_cut_y для бесшовного стыка полностью красных хрустальных фонарей 6N2.
"""

import math
import specs as S


def interp1d_smooth(xs, ys, x):
    """Монотонная кубическая интерполяция Эрмита (Фрича–Карлсона / PCHIP)."""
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


# --- 1. ПРОФИЛЬ ШИРИНЫ КУЗОВА В ПЛАНЕ (компактный 1.655 м, мягко округлые борта Polo 6N!) ---
_Y_PLAN   = [-1.84, -1.70, -1.48, -1.27, -0.55,  0.15,  0.71,  1.14,  1.52,  1.74,  1.88]
_X_SILL   = [ 0.675, 0.722, 0.764, 0.778, 0.778, 0.778, 0.778, 0.774, 0.744, 0.695, 0.625]
_X_MID    = [ 0.718, 0.772, 0.816, 0.827, 0.826, 0.826, 0.826, 0.827, 0.802, 0.748, 0.665]
_X_BELT   = [ 0.690, 0.738, 0.774, 0.785, 0.785, 0.785, 0.782, 0.778, 0.752, 0.708, 0.635]

# --- 2. ПРОФИЛЬ ПОЯСНОЙ ЛИНИИ (слегка восходящий клин Polo 6N + покатый нос) ---
_Y_BELT   = [-1.84, -1.62, -1.27, -0.50,  0.71,  1.14,  1.52,  1.76,  1.88]
_Z_BELT   = [ 0.882, 0.892, 0.890, 0.872, 0.855, 0.808, 0.735, 0.678, 0.654]
_Z_BOT    = [ 0.215, 0.198, 0.168, 0.155, 0.155, 0.158, 0.162, 0.162, 0.160]

# --- 3. ПРОФИЛЬ КАПОТА VW POLO III (6N, 1998) ---
_Y_HOOD   = [ 0.72,  0.98,  1.26,  1.52,  1.70,  1.825]
_Z_HOOD_C = [ 0.886, 0.862, 0.822, 0.765, 0.715, 0.672]

# --- 4. ПРОФИЛЬ КРЫШИ 5-ДВЕРНОГО ХЭТЧБЕКА VW POLO III (6N) ---
# Длинная почти плоская крыша до Y=-1.500 (наклонная 5-я дверь спускается от -1.500 до -1.795!)
_Y_GH     = [-1.505, -1.320, -1.040, -0.600, -0.150,  0.120,  0.440,  0.715]
_X_RAIL   = [ 0.592,  0.588,  0.585,  0.582,  0.582,  0.590,  0.665,  0.780]
_Z_RAIL   = [ 1.352,  1.384,  1.394,  1.398,  1.395,  1.374,  1.145,  0.855]
_Z_ROOF_C = [ 1.376,  1.410,  1.418,  1.422,  1.420,  1.400,  1.172,  0.880]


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
    """Гладкий покатый капот VW Polo 6N с лёгкой центральной выштамповкой."""
    zc = interp1d_smooth(_Y_HOOD, _Z_HOOD_C, y)
    zb = eval_z_belt(y)
    xb = max(eval_x_belt(y), 0.12)
    u = min(abs(x) / xb, 1.15)
    z = zc - (zc - zb) * (u ** 2.10)
    t_len = max(0.0, min(1.0, (y - 0.72) / (1.825 - 0.72)))
    x_cr = 0.48 * (1.0 - t_len) + 0.30 * t_len
    if abs(x) < x_cr:
        z += 0.007 * math.sin(t_len * math.pi) * (1.0 - (abs(x) / max(x_cr, 0.05)) ** 2)
    if y > 1.72:
        t_n = (y - 1.72) / 0.105
        z -= 0.010 * (t_n ** 2)
    return z


def eval_hood_seam_x(y):
    """Полуширина капота Polo 6N (проходит ровно по внутренним кромкам крыльев до фар)."""
    x_lim = eval_x_belt(y) - 0.062
    if y > 1.62:
        t_f = max(0.0, min(1.0, (y - 1.62) / (1.825 - 1.62)))
        x_lim = x_lim * (1.0 - 0.12 * (t_f ** 1.25))
    return max(0.38, x_lim)


def eval_hood_front_y(x):
    """Передняя кромка капота Polo 6N2 с ФИРМЕННЫМ ПОЛУКРУГЛЫМ ВЫРЕЗОМ под крупный логотип VW (1-в-1 с фото 11)!"""
    y_base = S.Y_GRILLE_TOP - 0.088 * ((min(abs(x), 0.70) / 0.70) ** 2.20)
    r_cut = 0.068
    if abs(x) < r_cut:
        k = math.sqrt(max(0.0, 1.0 - (x / r_cut) ** 2))
        y_base -= 0.032 * k
    return y_base


def eval_headlight_top_z(x):
    """Плавная верхняя линия хрустальной фары Polo 6N2 под капотом и крылом."""
    x_cl = max(0.32, min(abs(x), 0.68))
    y_h = eval_hood_front_y(x_cl)
    z_h = eval_hood_z(x_cl, min(y_h, 1.820)) - 0.006
    if abs(x) > 0.58:
        k = min(1.0, (abs(x) - 0.58) / 0.12)
        z_wing = eval_z_belt(1.710) - 0.008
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

    if -1.12 < y < 0.72 and abs(z - S.Z_RUB_STRIP) < 0.024:
        x -= 0.002 * math.cos((z - S.Z_RUB_STRIP) / 0.024 * math.pi * 0.5)

    if include_wheel_flare:
        for (y_ax, r_arch) in [(S.Y_FRONT_AXLE, S.ARCH_RADIUS_F), (S.Y_REAR_AXLE, S.ARCH_RADIUS_R)]:
            dist = math.hypot(y - y_ax, z - S.TIRE_RADIUS)
            if r_arch - 0.01 < dist < r_arch + 0.080 and z > S.Z_SILL_BOT - 0.01:
                u_fl = (dist - r_arch) / 0.080
                if 0.0 <= u_fl <= 1.0:
                    x += 0.012 * math.sin((1.0 - u_fl) * math.pi * 0.85)
    return x


def eval_greenhouse_side_x(y, z):
    z_belt = eval_z_belt(y)
    x_belt = eval_x_belt(y)
    x_rail, z_rail, _ = eval_greenhouse_rail(y)
    t = max(0.0, min(1.0, (z - z_belt) / max(z_rail - z_belt, 0.02)))
    bulge = 0.014 * math.sin(t * math.pi)
    return x_belt * (1.0 - t) + x_rail * t + bulge


def eval_front_face_y(x, z):
    """Округлый, компактный передок VW Polo III (6N) — мягко закруглённый бампер и слегка наклонённая решётка."""
    u = min(abs(x) / 0.78, 1.0)
    y_plan = S.Y_FRONT_BUMPER - 0.165 * (u ** 2.15)
    if z < 0.40:
        t = (0.40 - z) / 0.24
        y_prof = -0.048 * (t ** 1.60)
    elif z < 0.52:
        # Характерный округлый выступ переднего бампера 6N с полочкой перед решёткой!
        t = (z - 0.40) / 0.12
        y_prof = -0.014 * (t ** 1.4)
    else:
        t = (z - 0.52) / 0.20
        y_prof = -0.026 - 0.036 * (t ** 1.25)
    return y_plan + y_prof


def eval_rear_face_y(x, z):
    """
    Характерная крутая, чуть скруглённая корма 5-дверного хэтчбека VW Polo III (6N):
    - пухлый округлый бампер с верхней полкой (Z=0.22..0.52);
    - почти вертикальная нижняя панель 5-й двери между фонарями (Z=0.52..0.88);
    - наклонное заднее стекло хэтчбека, уходящее вперёд к крыше Y=-1.500 (Z=0.88..1.376)!
    """
    u = min(abs(x) / 0.76, 1.0)
    y_plan = S.Y_REAR_BUMPER + 0.115 * (u ** 2.25)
    if z < 0.39:
        t = (0.39 - z) / 0.18
        y_prof = 0.052 * (t ** 1.65)
    elif z <= 0.52:
        t = (z - 0.39) / 0.13
        y_prof = 0.010 * (t ** 1.8)
    elif z <= 0.89:
        t = (z - 0.52) / (0.89 - 0.52)
        y_prof = 0.044 + 0.052 * (t ** 1.25)
    else:
        # Наклонная верхняя часть 5-й двери хэтчбека к задней кромке крыши Y=-1.500!
        t = min(1.0, (z - 0.89) / (1.376 - 0.89))
        y_prof = 0.096 + 0.246 * (t ** 1.08)
    return y_plan + y_prof


def eval_tl_side_cut_y(z):
    """
    Единая линия переднего бокового стыка заднего фонаря Polo 6N с задним крылом:
    строго ВПЕРЕДИ угла кормы (на 65..85 мм), чтобы оранжевая секция поворотника плавно огибала угол крыла!
    """
    t = max(0.0, min(1.0, (z - 0.520) / (0.845 - 0.520)))
    return -1.662 * (1.0 - t) + (-1.638) * t


def eval_floorpan_z(x, y):
    """Единая поверхность штампованного днища платформы A03 (VW Polo 6N / 6N2)."""
    z = S.Z_FLOOR_BOT
    if abs(x) < 0.125:
        t_tun = 1.0 - (abs(x) / 0.125) ** 2.2
        tun_h = 0.145 if y > 0.15 else (0.128 if y > -0.78 else 0.095)
        z += tun_h * t_tun
    if y < -0.78:
        t_r = min(1.0, (-0.78 - y) / 0.28)
        z += 0.138 * (t_r ** 1.2)
    if y > 0.52:
        t_f = min(1.0, (y - 0.52) / 0.22)
        z += 0.155 * (t_f ** 1.35)
    return z


def eval_tailgate_width_x(z):
    """Полуширина 5-й двери хэтчбека VW Polo III (6N) — сужается вдоль задних фонарей и вверх к крыше."""
    if z < 0.885:
        t = max(0.0, min(1.0, (z - 0.520) / (0.885 - 0.520)))
        return 0.515 * (1.0 - t) + 0.535 * t
    else:
        t = max(0.0, min(1.0, (z - 0.885) / (1.376 - 0.885)))
        return 0.535 * (1.0 - t) + 0.515 * t
