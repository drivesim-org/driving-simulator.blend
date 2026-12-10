# -*- coding: utf-8 -*-
"""
Параметрическая Class-A математическая поверхность кузова
VW Lupo (6X, 1998) — компактный 3-дверный городской хэтчбек на платформе A00:
- короткий округлый нос с фирменными круглыми вырезами передней кромки капота под крупные круглые фары
  и центральным полукруглым вырезом под эмблему VW;
- высокая ровная крыша (1.459 м) с почти вертикальной кормой 3-дверного хэтчбека (Y_TAILGATE_TOP = -1.420);
- единая функция eval_tl_side_cut_y для бесшовного стыка крупных квадратно-трапециевидных фонарей Lupo.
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


# --- 1. ПРОФИЛЬ ШИРИНЫ КУЗОВА В ПЛАНЕ (компактный 1.639 м, пухлые округлые борта Lupo 6X!) ---
_Y_PLAN   = [-1.7635, -1.620, -1.420, -1.2515, -0.480,  0.100,  0.620,  1.0715,  1.420,  1.635,  1.7635]
_X_SILL   = [ 0.665,   0.716,  0.758,  0.770,   0.770,  0.770,  0.770,  0.766,   0.736,  0.688,  0.618]
_X_MID    = [ 0.710,   0.766,  0.808,  0.8195,  0.8195, 0.8195, 0.8195, 0.8195,  0.794,  0.742,  0.658]
_X_BELT   = [ 0.684,   0.734,  0.768,  0.778,   0.778,  0.778,  0.775,  0.770,   0.744,  0.700,  0.628]

# --- 2. ПРОФИЛЬ ПОЯСНОЙ ЛИНИИ (слегка восходящий клин Lupo 6X + компактный покатый нос) ---
_Y_BELT   = [-1.7635, -1.560, -1.2515, -0.480,  0.620,  1.0715,  1.400,  1.615,  1.7635]
_Z_BELT   = [ 0.905,   0.915,  0.912,   0.892,  0.875,  0.826,   0.756,  0.708,  0.668]
_Z_BOT    = [ 0.206,   0.194,  0.168,   0.160,  0.160,  0.162,   0.164,  0.164,  0.162]

# --- 3. ПРОФИЛЬ КАПОТА VW LUPO (6X, 1998) ---
_Y_HOOD   = [ 0.640,  0.900,  1.180,  1.420,  1.565,  1.690]
_Z_HOOD_C = [ 0.906,  0.876,  0.828,  0.768,  0.720,  0.662]

# --- 4. ПРОФИЛЬ КРЫШИ 3-ДВЕРНОГО ХЭТЧБЕКА VW LUPO (6X, 1.459 м!) ---
# Высокая почти горизонтальная крыша до Y=-1.420 с очень крутой 3-й дверью (-1.420 -> -1.68)!
_Y_GH     = [-1.425, -1.240, -0.960, -0.480,  0.000,  0.140,  0.400,  0.635]
_X_RAIL   = [ 0.585,  0.582,  0.580,  0.578,  0.580,  0.588,  0.662,  0.774]
_Z_RAIL   = [ 1.392,  1.424,  1.434,  1.436,  1.432,  1.410,  1.176,  0.875]
_Z_ROOF_C = [ 1.416,  1.448,  1.458,  1.459,  1.456,  1.434,  1.202,  0.900]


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
    """Округлый короткий капот VW Lupo 6X с двумя фирменными продольными рёбрами к круглым фарам (фото 09)."""
    zc = interp1d_smooth(_Y_HOOD, _Z_HOOD_C, y)
    zb = eval_z_belt(y)
    xb = max(eval_x_belt(y), 0.12)
    u = min(abs(x) / xb, 1.15)
    z = zc - (zc - zb) * (u ** 2.05)
    t_len = max(0.0, min(1.0, (y - 0.640) / (S.Y_GRILLE_TOP - 0.640)))
    # Две характерные продольные выштамповки капота Lupo от стоек A к внутренним краям круглых фар
    x_cr = 0.50 * (1.0 - t_len) + 0.42 * t_len
    if abs(x) < x_cr:
        z += 0.0085 * math.sin(t_len * math.pi) * (1.0 - (abs(x) / max(x_cr, 0.05)) ** 2.4)
    # Лёгкая припухлость над круглыми фарами в передней части капота
    if y > 1.56:
        t_n = max(0.0, (y - 1.56) / (S.Y_GRILLE_TOP - 1.56))
        z -= 0.011 * (t_n ** 2)
    return z


def eval_hood_seam_x(y):
    """Полуширина капота VW Lupo (6X): идёт вдоль верхних полок крыльев прямо к верхним краям круглых фар."""
    x_lim = eval_x_belt(y) - 0.060
    if y > 1.48:
        t_f = max(0.0, min(1.0, (y - 1.48) / (S.Y_GRILLE_TOP - 1.48)))
        x_lim = x_lim * (1.0 - 0.08 * (t_f ** 1.25))
    return max(0.38, x_lim)


def eval_hood_front_y(x):
    """
    Культовая передняя кромка капота VW Lupo (6X) — 1-в-1 с фото 09:
    - плавная дуга заподлицо над узкой чёрной решёткой с полукруглым вырезом в центре под эмблему VW;
    - ровный проход заподлицо над малыми круглыми поворотниками;
    - ФИРМЕННЫЕ КРУГЛЫЕ ВЫРЕЗЫ-АРКИ вокруг верхней дуги обеих крупных круглых фар (x = ±0.545, R = 0.088)!
    """
    ax = abs(x)
    y_base = S.Y_GRILLE_TOP - 0.082 * ((min(ax, 0.66) / 0.66) ** 2.15)
    # Полукруглый вырез по центру под верхнюю дугу эмблемы VW
    r_vw = 0.062
    if ax < r_vw:
        k_vw = math.sqrt(max(0.0, 1.0 - (ax / r_vw) ** 2))
        y_base -= 0.028 * k_vw
    # Плавный круглый вырез-арка вокруг верхней дуги крупной круглой фары (x = ±0.545)
    r_hl_cut = S.HL_RADIUS + 0.010  # 0.098 м
    dx_hl = abs(ax - S.HL_CENTER_X)
    if dx_hl < r_hl_cut:
        k_hl = math.sqrt(max(0.0, 1.0 - (dx_hl / r_hl_cut) ** 2))
        y_base -= 0.038 * (k_hl ** 1.15)
    return y_base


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

    if -0.95 < y < 0.64 and abs(z - S.Z_RUB_STRIP) < 0.022:
        x -= 0.002 * math.cos((z - S.Z_RUB_STRIP) / 0.022 * math.pi * 0.5)

    if include_wheel_flare:
        for (y_ax, r_arch) in [(S.Y_FRONT_AXLE, S.ARCH_RADIUS_F), (S.Y_REAR_AXLE, S.ARCH_RADIUS_R)]:
            dist = math.hypot(y - y_ax, z - S.TIRE_RADIUS)
            if r_arch - 0.01 < dist < r_arch + 0.076 and z > S.Z_SILL_BOT - 0.01:
                u_fl = (dist - r_arch) / 0.076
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
    """Округлый, компактный дружелюбный передок VW Lupo (6X) с мягким бампером и слегка наклонённой маской фар."""
    u = min(abs(x) / 0.76, 1.0)
    y_plan = S.Y_FRONT_BUMPER - 0.155 * (u ** 2.15)
    if z < 0.39:
        t = (0.39 - z) / 0.23
        y_prof = -0.044 * (t ** 1.60)
    elif z < 0.525:
        t = (z - 0.39) / 0.135
        y_prof = -0.016 * (t ** 1.45)
    else:
        t = (z - 0.525) / 0.20
        y_prof = -0.024 - 0.036 * (t ** 1.22)
    return y_plan + y_prof


def eval_rear_face_y(x, z):
    """
    Характерная очень крутая корма 3-дверного городского хэтчбека VW Lupo (6X, 1998) — 1-в-1 с фото 10:
    - пухлый округлый бампер с глубокой нишей номера и широкой матово-чёрной нижней юбкой (Z=0.19..0.535);
    - почти вертикальная гладкая панель 3-й двери между крупными фонарями (Z=0.535..0.905);
    - крутое заднее стекло хэтчбека, уходящее к крыше Y=-1.425 (Z=0.905..1.416)!
    """
    u = min(abs(x) / 0.74, 1.0)
    y_plan = S.Y_REAR_BUMPER + 0.105 * (u ** 2.25)
    if z < 0.38:
        t = (0.38 - z) / 0.19
        y_prof = 0.048 * (t ** 1.65)
    elif z <= 0.532:
        t = (z - 0.38) / 0.152
        y_prof = 0.012 * (t ** 1.8)
    elif z <= 0.905:
        t = (z - 0.532) / (0.905 - 0.532)
        y_prof = 0.042 + 0.046 * (t ** 1.25)
    else:
        t = min(1.0, (z - 0.905) / (1.416 - 0.905))
        y_prof = 0.088 + 0.250 * (t ** 1.06)
    return y_plan + y_prof


def eval_tl_side_cut_y(z):
    """
    Единая линия переднего бокового стыка крупного заднего фонаря Lupo (6X) с задним крылом (фото 10):
    фонарь плавно огибает угол крыла сразу за скруглённо-квадратным лючком бензобака!
    """
    t = max(0.0, min(1.0, (z - 0.535) / (0.855 - 0.535)))
    return -1.585 * (1.0 - t) + (-1.560) * t


def eval_floorpan_z(x, y):
    """Единая поверхность штампованного днища платформы VW A00 (VW Lupo 6X)."""
    z = S.Z_FLOOR_BOT
    if abs(x) < 0.120:
        t_tun = 1.0 - (abs(x) / 0.120) ** 2.2
        tun_h = 0.142 if y > 0.10 else (0.124 if y > -0.76 else 0.092)
        z += tun_h * t_tun
    if y < -0.76:
        t_r = min(1.0, (-0.76 - y) / 0.26)
        z += 0.136 * (t_r ** 1.2)
    if y > 0.45:
        t_f = min(1.0, (y - 0.45) / 0.21)
        z += 0.152 * (t_f ** 1.35)
    return z


def eval_tailgate_width_x(z):
    """Полуширина 3-й двери хэтчбека VW Lupo (6X) — широкая, вертикальная, с аккуратным сужением к крыше."""
    if z < 0.905:
        t = max(0.0, min(1.0, (z - 0.535) / (0.905 - 0.535)))
        return 0.502 * (1.0 - t) + 0.525 * t
    else:
        t = max(0.0, min(1.0, (z - 0.905) / (1.416 - 0.905)))
        return 0.525 * (1.0 - t) + 0.505 * t
