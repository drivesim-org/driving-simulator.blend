# -*- coding: utf-8 -*-
"""
Параметрическая Class-A математическая поверхность кузова
VW Bora (1J2, 1999) Limousine / Седан на платформе PQ34:
- строгий передок Bora под 3-ламельную белую решётку и большие прямоугольные хрустальные фары;
- элегантная дуга крыши 4-дверного седана с покатым задним стеклом;
- высокая подтянутая мускулистая корма седана с короткой декой багажника.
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


# --- 1. ПРОФИЛЬ ШИРИНЫ КУЗОВА В ПЛАНЕ ---
_Y_PLAN   = [-2.18, -2.02, -1.72, -1.17, -0.50,  0.20,  0.88,  1.34,  1.78,  2.04,  2.20]
_X_SILL   = [ 0.71,  0.755, 0.798, 0.815, 0.815, 0.815, 0.815, 0.812, 0.785, 0.738, 0.660]
_X_MID    = [ 0.75,  0.805, 0.852, 0.867, 0.865, 0.865, 0.865, 0.867, 0.844, 0.794, 0.700]
_X_BELT   = [ 0.72,  0.770, 0.808, 0.822, 0.822, 0.822, 0.820, 0.818, 0.796, 0.756, 0.672]

# --- 2. ПРОФИЛЬ ПОЯСНОЙ ЛИНИИ (подтянутая корма седана Bora + плавный строгий нос под прямоугольные фары!) ---
_Y_BELT   = [-2.18, -1.92, -1.54, -1.10, -0.20,  0.88,  1.34,  1.80,  2.04,  2.20]
_Z_BELT   = [ 0.896, 0.922, 0.942, 0.934, 0.910, 0.885, 0.838, 0.768, 0.706, 0.678]
_Z_BOT    = [ 0.222, 0.210, 0.195, 0.172, 0.165, 0.165, 0.168, 0.172, 0.170, 0.168]

# --- 3. ПРОФИЛЬ КАПОТА И КРЫШКИ БАГАЖНИКА VW BORA (1J2) ---
_Y_HOOD   = [ 0.90,  1.18,  1.48,  1.78,  1.98,  2.142]
_Z_HOOD_C = [ 0.916, 0.890, 0.848, 0.788, 0.736, 0.690]

_Y_TRUNK   = [-2.125, -1.980, -1.780, -1.545]
_Z_TRUNK_C = [ 0.906,  0.934,  0.950,  0.962]

# --- 4. ПРОФИЛЬ КРЫШИ 4-ДВЕРНОГО СЕДАНА VW BORA (1J2) ---
_Y_GH     = [-1.545, -1.350, -1.120, -0.860, -0.600, -0.220,  0.180,  0.520,  0.890]
_X_RAIL   = [ 0.768,  0.718,  0.662,  0.608,  0.596,  0.596,  0.606,  0.686,  0.818]
_Z_RAIL   = [ 0.942,  1.095,  1.242,  1.372,  1.422,  1.434,  1.410,  1.180,  0.885]
_Z_ROOF_C = [ 0.962,  1.122,  1.272,  1.402,  1.448,  1.460,  1.438,  1.210,  0.912]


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
    """Солидный строгий капот VW Bora с мягким силовым куполом и ровной линией над прямоугольными фарами."""
    zc = interp1d_smooth(_Y_HOOD, _Z_HOOD_C, y)
    zb = eval_z_belt(y)
    xb = max(eval_x_belt(y), 0.12)
    u = min(abs(x) / xb, 1.15)
    z = zc - (zc - zb) * (u ** 2.15)
    t_len = max(0.0, min(1.0, (y - 0.90) / (2.142 - 0.90)))
    x_cr = 0.56 * (1.0 - t_len) + 0.36 * t_len
    if abs(x) < x_cr:
        z += 0.008 * math.sin(t_len * math.pi) * (1.0 - (abs(x) / max(x_cr, 0.05)) ** 2)
    if y > 2.02:
        t_n = (y - 2.02) / 0.122
        z -= 0.011 * (t_n ** 2)
    return z


def eval_trunk_z(x, y):
    """Высокая короткая верхняя дека крышки багажника седана VW Bora (1J2)."""
    zc = interp1d_smooth(_Y_TRUNK, _Z_TRUNK_C, y)
    zb = eval_z_belt(y)
    xb = max(eval_x_belt(y), 0.12)
    u = min(abs(x) / xb, 1.15)
    z = zc - (zc - zb) * (u ** 2.2)
    if y < -2.07:
        t = (-2.07 - y) / 0.055
        z -= 0.007 * (t ** 2)
    return z


def eval_hood_seam_x(y):
    """Полуширина капота VW Bora — идёт ровно до верхних углов строгих прямоугольных фар."""
    x_lim = eval_x_belt(y) - 0.064
    if y > 1.94:
        t_f = max(0.0, min(1.0, (y - 1.94) / (2.142 - 1.94)))
        x_lim = x_lim * (1.0 - 0.10 * (t_f ** 1.25))
    return max(0.42, x_lim)


def eval_hood_front_y(x):
    """Передняя кромка капота VW Bora с компактной полукруглой выемкой по центру под эмблему VW."""
    y_base = S.Y_GRILLE_TOP - 0.088 * ((min(abs(x), 0.74) / 0.74) ** 2.25)
    r_cut = 0.064
    if abs(x) < r_cut:
        arch = math.sqrt(max(0.0, 1.0 - (x / r_cut) ** 2))
        y_base -= 0.018 * (arch ** 1.1)
    return y_base


def eval_headlight_top_z(x):
    """Строгая прямая верхняя кромка прямоугольных блок-фар VW Bora строго под линией капота и переднего крыла!"""
    y_h = eval_hood_front_y(min(abs(x), 0.72))
    z_h = eval_hood_z(min(abs(x), 0.72), min(y_h, 2.138)) - 0.009
    # Плавная стыковка внешнего края фары с линией переднего крыла (без ступеньки и без вылезания резинки!)
    if abs(x) > 0.64:
        k = min(1.0, (abs(x) - 0.64) / 0.11)
        z_wing = eval_z_belt(2.020) - 0.008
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

    if -1.10 < y < 0.95 and abs(z - S.Z_RUB_STRIP) < 0.026:
        x -= 0.002 * math.cos((z - S.Z_RUB_STRIP) / 0.026 * math.pi * 0.5)

    if include_wheel_flare:
        for (y_ax, r_arch) in [(S.Y_FRONT_AXLE, S.ARCH_RADIUS_F), (S.Y_REAR_AXLE, S.ARCH_RADIUS_R)]:
            dist = math.hypot(y - y_ax, z - S.TIRE_RADIUS)
            if r_arch - 0.01 < dist < r_arch + 0.088 and z > S.Z_SILL_BOT - 0.01:
                u_fl = (dist - r_arch) / 0.088
                if 0.0 <= u_fl <= 1.0:
                    x += 0.013 * math.sin((1.0 - u_fl) * math.pi * 0.85)
    return x


def eval_greenhouse_side_x(y, z):
    z_belt = eval_z_belt(y)
    x_belt = eval_x_belt(y)
    x_rail, z_rail, _ = eval_greenhouse_rail(y)
    t = max(0.0, min(1.0, (z - z_belt) / max(z_rail - z_belt, 0.02)))
    bulge = 0.013 * math.sin(t * math.pi)
    return x_belt * (1.0 - t) + x_rail * t + bulge


def eval_front_face_y(x, z):
    """Уверенный строгий передок VW Bora (плавный передний радиус под прямоугольные фары и бампер)."""
    u = min(abs(x) / 0.83, 1.0)
    y_plan = S.Y_FRONT_BUMPER - 0.175 * (u ** 2.20)
    if z < 0.42:
        t = (0.42 - z) / 0.26
        y_prof = -0.052 * (t ** 1.65)
    else:
        t = (z - 0.42) / 0.30
        y_prof = -0.052 * (t ** 1.32)
    return y_plan + y_prof


def eval_rear_face_y(x, z):
    """Подтянутая корма седана VW Bora (1J2) с классическим умеренным радиусом углов и мягким скруглением."""
    u = min(abs(x) / 0.80, 1.0)
    y_plan = S.Y_REAR_BUMPER + 0.118 * (u ** 2.35)
    if z < 0.42:
        t = (0.42 - z) / 0.22
        y_prof = 0.056 * (t ** 1.65)
    elif z <= 0.55:
        t = (z - 0.42) / 0.13
        y_prof = 0.012 * (t ** 1.8)
    else:
        t = min(1.0, (z - 0.55) / (0.910 - 0.55))
        y_prof = 0.022 + 0.044 * (t ** 1.15)
    return y_plan + y_prof


def eval_tl_side_cut_y(z):
    """
    Единая линия переднего бокового стыка трапециевидного заднего фонаря VW Bora с задним крылом:
    гарантированно ВПЕРЕДИ угла кормы (на 70..94 мм), чтобы фонарь плавно огибал угол крыла без «плавников»!
    """
    t = max(0.0, min(1.0, (z - 0.548) / (0.860 - 0.548)))
    return -1.978 * (1.0 - t) + (-1.956) * t


def eval_floorpan_z(x, y):
    """Единая поверхность днища кузова PQ34 (Underbody_Floorpan + Interior_Floor_Carpet)."""
    z = S.Z_FLOOR_BOT
    if abs(x) < 0.145:
        t_tun = 1.0 - (abs(x) / 0.145) ** 2.2
        tun_h = 0.165 if y > 0.25 else (0.145 if y > -0.70 else 0.115)
        z += tun_h * t_tun
    if y < -0.68:
        t_r = min(1.0, (-0.68 - y) / 0.30)
        z += 0.145 * (t_r ** 1.2)
    if y > 0.70:
        t_f = min(1.0, (y - 0.70) / 0.24)
        z += 0.165 * (t_f ** 1.35)
    return z


def eval_trunk_width_x(z):
    """
    Характерная трапециевидная ширина крышки багажника седана VW Bora (1J2):
    широкая внизу у бампера (0.562) и плавно сходится кверху (0.522) вдоль трапециевидных фонарей Bora!
    """
    t = max(0.0, min(1.0, (z - 0.548) / (0.906 - 0.548)))
    return 0.562 * (1.0 - t) + 0.522 * t


def eval_trunk_seam_x(y):
    """Полуширина верхней деки крышки багажника седана VW Bora от заднего стекла (-1.545) до задней кромки (-2.115)."""
    t = max(0.0, min(1.0, (-1.545 - y) / (-1.545 - (-2.115))))
    return 0.614 * (1.0 - t) + 0.522 * t


def eval_tailgate_width_x(z):
    """Алиас для совместимости с утилитами PQ34."""
    return eval_trunk_width_x(z)
