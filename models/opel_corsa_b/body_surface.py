# -*- coding: utf-8 -*-
"""
Параметрическая Class-A математическая поверхность кузова
Opel Corsa B (S93, 1997 Facelift) — 5-дверный компактный биодизайновый хэтчбек:
- точные габариты 3.741 x 1.608 x 1.420 м (база 2.443 м, свесы 0.733 / 0.565 м);
- характерный округлый «пухлый» биодизайн 90-х без острых граней;
- мягко скруглённый покатый нос с вырезом под миндалевидные/каплевидные фары Corsa B;
- единая функция eval_tl_side_cut_y и eval_taillight_width_u для каплевидных задних фонарей Corsa B.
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


# --- 1. ПРОФИЛЬ ШИРИНЫ КУЗОВА В ПЛАНЕ (компактный округлый биодизайн Corsa B: 1.608 м!) ---
_Y_PLAN   = [-1.870, -1.720, -1.500, -1.305, -0.550,  0.150,  0.680,  1.138,  1.500,  1.720,  1.870]
_X_SILL   = [ 0.625,  0.692,  0.742,  0.758,  0.760,  0.760,  0.758,  0.754,  0.718,  0.662,  0.585]
_X_MID    = [ 0.668,  0.742,  0.790,  0.804,  0.804,  0.804,  0.803,  0.802,  0.774,  0.715,  0.620]
_X_BELT   = [ 0.638,  0.704,  0.746,  0.758,  0.760,  0.760,  0.756,  0.750,  0.720,  0.668,  0.590]

# --- 2. ПРОФИЛЬ ПОЯСНОЙ ЛИНИИ (мягкая дуга Corsa B, плавно ниспадающий нос) ---
_Y_BELT   = [-1.870, -1.620, -1.305, -0.500,  0.680,  1.138,  1.500,  1.740,  1.870]
_Z_BELT   = [ 0.878,  0.892,  0.890,  0.870,  0.850,  0.800,  0.726,  0.665,  0.635]
_Z_BOT    = [ 0.215,  0.198,  0.170,  0.158,  0.158,  0.160,  0.164,  0.164,  0.162]

# --- 3. ПРОФИЛЬ КАПОТА OPEL CORSA B (мягкий выпуклый каплевидный капот!) ---
_Y_HOOD   = [ 0.700,  0.960,  1.250,  1.500,  1.680,  1.795]
_Z_HOOD_C = [ 0.880,  0.856,  0.816,  0.758,  0.704,  0.654]

# --- 4. ПРОФИЛЬ ОКРУГЛОЙ КРЫШИ 5-ДВЕРНОГО ХЭТЧБЕКА OPEL CORSA B ---
_Y_GH     = [-1.525, -1.340, -1.045, -0.600, -0.150,  0.105,  0.420,  0.695]
_X_RAIL   = [ 0.562,  0.568,  0.568,  0.565,  0.564,  0.572,  0.648,  0.756]
_Z_RAIL   = [ 1.335,  1.376,  1.390,  1.396,  1.392,  1.368,  1.142,  0.850]
_Z_ROOF_C = [ 1.364,  1.406,  1.418,  1.422,  1.418,  1.396,  1.170,  0.876]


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
    """Округлый куполообразный капот Opel Corsa B с плавным биодизайновым перегибом."""
    zc = interp1d_smooth(_Y_HOOD, _Z_HOOD_C, y)
    zb = eval_z_belt(y)
    xb = max(eval_x_belt(y), 0.12)
    u = min(abs(x) / xb, 1.15)
    # Более округлое сечение капота (показатель 1.85 для мягкого купола Corsa B!)
    z = zc - (zc - zb) * (u ** 1.85)
    t_len = max(0.0, min(1.0, (y - 0.700) / (1.795 - 0.700)))
    x_cr = 0.44 * (1.0 - t_len) + 0.28 * t_len
    if abs(x) < x_cr:
        z += 0.008 * math.sin(t_len * math.pi) * (1.0 - (abs(x) / max(x_cr, 0.05)) ** 2)
    if y > 1.70:
        t_n = (y - 1.70) / 0.095
        z -= 0.011 * (t_n ** 2)
    return z


def eval_hood_seam_x(y):
    """Полуширина капота Corsa B (ровно смыкается с полками крыльев до самых фар без щелей!)."""
    x_lim = eval_x_belt(y) - 0.054
    if y > 1.56:
        t_f = max(0.0, min(1.0, (y - 1.56) / (1.795 - 1.56)))
        x_lim = x_lim * (1.0 - 0.07 * (t_f ** 1.25))
    return max(0.38, x_lim)


def eval_hood_front_y(x):
    """Округлая передняя кромка капота Corsa B над узкой чёрной решёткой и миндалевидными фарами."""
    return S.Y_GRILLE_TOP - 0.095 * ((min(abs(x), 0.68) / 0.68) ** 2.05)


def eval_headlight_top_z(x):
    """Плавная верхняя дуга миндалевидной фары Corsa B — строго под кромкой капота и крыла (0 выпирания!)."""
    ax = abs(x)
    x_in, x_out = 0.305, 0.675
    u = max(0.0, min(1.0, (ax - x_in) / (x_out - x_in)))
    x_cl = max(x_in, min(ax, 0.63))
    y_h = eval_hood_front_y(x_cl)
    z_base = eval_hood_z(x_cl, min(y_h, 1.790)) - 0.011
    if ax > 0.56:
        k = min(1.0, (ax - 0.56) / 0.115)
        z_wing = eval_z_belt(1.682) - 0.012
        z_base = z_base * (1.0 - k) + z_wing * k
    # Мягкое миндалевидное скругление внутреннего и наружного верхних углов
    taper_in = -0.018 * ((1.0 - min(1.0, u / 0.30)) ** 2) if u < 0.30 else 0.0
    taper_out = -0.016 * (((u - 0.82) / 0.18) ** 2) if u > 0.82 else 0.0
    return z_base + taper_in + taper_out


def eval_headlight_bot_z(x):
    """Округлая нижняя дуга миндалевидной фары Corsa B (мягко поднимается к углам — фото 01, 03!)."""
    ax = abs(x)
    x_in, x_out = 0.305, 0.675
    u = max(0.0, min(1.0, (ax - x_in) / (x_out - x_in)))
    z_mid = 0.542
    lift_in = 0.032 * ((1.0 - min(1.0, u / 0.36)) ** 2.1) if u < 0.36 else 0.0
    lift_out = 0.024 * (((u - 0.78) / 0.22) ** 2.0) if u > 0.78 else 0.0
    return z_mid + lift_in + lift_out


def eval_greenhouse_rail(y):
    x_r = interp1d_smooth(_Y_GH, _X_RAIL, y)
    z_r = interp1d_smooth(_Y_GH, _Z_RAIL, y)
    z_c = interp1d_smooth(_Y_GH, _Z_ROOF_C, y)
    return x_r, z_r, z_c


def eval_roof_z(x, y):
    x_r, z_r, z_c = eval_greenhouse_rail(y)
    u = min(abs(x) / max(x_r, 0.05), 1.15)
    return z_c - (z_c - z_r) * (u ** 1.92)


def eval_body_side_x(y, z, include_wheel_flare=True):
    """Округлая выпуклая боковина Corsa B без жёстких граней (биодизайн 90-х!)."""
    z_bot = eval_z_bot(y)
    z_belt = eval_z_belt(y)
    x_sill = eval_x_sill(y)
    x_mid = eval_x_mid(y)
    x_belt = eval_x_belt(y)

    t = max(0.0, min(1.0, (z - z_bot) / max(z_belt - z_bot, 0.05)))
    if t < 0.16:
        u = t / 0.16
        x = x_sill + (x_mid * 0.968 - x_sill) * (u ** 0.75)
    elif t < 0.48:
        u = (t - 0.16) / 0.32
        x = x_mid * 0.968 + (x_mid - x_mid * 0.968) * math.sin(u * math.pi * 0.5)
    else:
        u = (t - 0.48) / 0.52
        x = x_mid - (x_mid - x_belt) * (u ** 1.48)
        if t > 0.88:
            x -= 0.005 * ((t - 0.88) / 0.12) ** 1.5

    # Лёгкая выемка под чёрный защитный молдинг дверей
    if -1.03 < y < 0.67 and abs(z - S.Z_RUB_STRIP) < 0.024:
        x -= 0.0018 * math.cos((z - S.Z_RUB_STRIP) / 0.024 * math.pi * 0.5)

    # Мягкое расширение вокруг арок (сверху на них садятся фирменные чёрные накладки Corsa B!)
    if include_wheel_flare:
        for (y_ax, r_arch) in [(S.Y_FRONT_AXLE, S.ARCH_RADIUS_F), (S.Y_REAR_AXLE, S.ARCH_RADIUS_R)]:
            dist = math.hypot(y - y_ax, z - S.TIRE_RADIUS)
            if r_arch - 0.01 < dist < r_arch + 0.075 and z > S.Z_SILL_BOT - 0.01:
                u_fl = (dist - r_arch) / 0.075
                if 0.0 <= u_fl <= 1.0:
                    x += 0.010 * math.sin((1.0 - u_fl) * math.pi * 0.85)
    return x


def eval_greenhouse_side_x(y, z):
    """Округлый завал остекления Corsa B с выраженной биодизайновой выпуклостью."""
    z_belt = eval_z_belt(y)
    x_belt = eval_x_belt(y)
    x_rail, z_rail, _ = eval_greenhouse_rail(y)
    t = max(0.0, min(1.0, (z - z_belt) / max(z_rail - z_belt, 0.02)))
    bulge = 0.018 * math.sin(t * math.pi)
    return x_belt * (1.0 - t) + x_rail * t + bulge


def eval_front_face_y(x, z):
    """
    Округлый «милый» биодизайновый передок Opel Corsa B (1997 Facelift):
    - заметно закруглённый в плане нос (u**1.95);
    - пухлый округлый бампер (Z=0.22..0.52) и плавно наклонённая назад маска фар/решётки (Z=0.52..0.67).
    """
    u = min(abs(x) / 0.74, 1.0)
    y_plan = S.Y_FRONT_BUMPER - 0.195 * (u ** 1.95)
    if z < 0.39:
        t = (0.39 - z) / 0.23
        y_prof = -0.056 * (t ** 1.55)
    elif z < 0.515:
        t = (z - 0.39) / 0.125
        y_prof = -0.020 * (t ** 1.45)
    else:
        t = (z - 0.515) / 0.175
        y_prof = -0.036 - 0.044 * (t ** 1.25)
    return y_plan + y_prof


def eval_rear_face_y(x, z):
    """
    Округлая корма 5-дверного хэтчбека Opel Corsa B (фото 02 и 06):
    - мягкий округлый задний бампер с верхней защитной полкой (Z=0.21..0.52);
    - округлая слегка наклонная панель 5-й двери (Z=0.52..0.89);
    - плавно заваленное вперёд заднее окно к крыше Y=-1.520 (Z=0.89..1.368).
    """
    u = min(abs(x) / 0.72, 1.0)
    y_plan = S.Y_REAR_BUMPER + 0.140 * (u ** 2.05)
    if z < 0.39:
        t = (0.39 - z) / 0.18
        y_prof = 0.055 * (t ** 1.60)
    elif z <= 0.52:
        t = (z - 0.39) / 0.13
        y_prof = 0.012 * (t ** 1.75)
    elif z <= 0.89:
        t = (z - 0.52) / (0.89 - 0.52)
        y_prof = 0.048 + 0.062 * (t ** 1.25)
    else:
        t = min(1.0, (z - 0.89) / (1.368 - 0.89))
        y_prof = 0.110 + 0.242 * (t ** 1.08)
    return y_plan + y_prof


def eval_tl_side_cut_y(z):
    """
    Единая плавная линия переднего бокового стыка каплевидного заднего фонаря Corsa B с задним крылом:
    строго сопрягается с Rear_Quarter и AboveTaillightPanel (0 торчащих углов!).
    """
    v = max(0.0, min(1.0, (z - 0.522) / (0.855 - 0.522)))
    return -1.682 * (1.0 - v) + (-1.658) * v


def eval_floorpan_z(x, y):
    """Единая поверхность штампованного днища платформы GM4200 (Opel Corsa B)."""
    z = S.Z_FLOOR_BOT
    if abs(x) < 0.120:
        t_tun = 1.0 - (abs(x) / 0.120) ** 2.2
        tun_h = 0.142 if y > 0.15 else (0.124 if y > -0.78 else 0.092)
        z += tun_h * t_tun
    if y < -0.78:
        t_r = min(1.0, (-0.78 - y) / 0.28)
        z += 0.136 * (t_r ** 1.2)
    if y > 0.50:
        t_f = min(1.0, (y - 0.50) / 0.22)
        z += 0.152 * (t_f ** 1.35)
    return z


def eval_tailgate_width_x(z):
    """Полуширина округлой 5-й двери Opel Corsa B (плавно расширяется у верха каплевидных фонарей, фото 06!)."""
    if z < 0.885:
        t = max(0.0, min(1.0, (z - 0.520) / (0.885 - 0.520)))
        return 0.495 * (1.0 - t) + 0.522 * t
    else:
        t = max(0.0, min(1.0, (z - 0.885) / (1.368 - 0.885)))
        return 0.522 * (1.0 - t) + 0.495 * t
