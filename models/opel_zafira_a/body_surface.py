# -*- coding: utf-8 -*-
"""
Параметрическая Class-A математическая поверхность кузова
Opel Zafira A (T98, 1999 Original Shape, до-2001) — 7-местный компактвэн (MPV Flex7).
Единая система гладких аналитических кривых (PCHIP) точно воспроизводит фирменный
однообъёмный силуэт Zafira A в стиле Astra G:
- короткий крутой капот с характерным центральным ребром Opel;
- большое наклонное лобовое стекло и треугольная передняя форточка перед передней дверью;
- длинная высокая крыша (1.634 м, с рейлингами 1.684 м) с крупным 3-м боковым окном;
- слегка подтянутые борта с защитными чёрными молдингами и чёрными окантовками арок;
- почти вертикальная широкая корма с высокими вертикальными фонарями 1999 года.
"""

import math
import specs as S


def _smoothstep(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def interp1d_smooth(xs, ys, x):
    """Монотонная кубическая интерполяция Эрмита (Fritsch–Carlson / PCHIP) без паразитных волн."""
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


# --- 1. ПРОФИЛЬ ШИРИНЫ КУЗОВА В ПЛАНЕ (X от Y, от заднего бампера -2.1585 до переднего +2.1585) ---
# Opel Zafira A (T98): ширина 1.742 м (HALF_W = 0.871) — подтянутый, строгий силуэт на базе Astra G!
_Y_PLAN = [-2.1585, -2.00, -1.72, -1.3535, -0.55,  0.25,  0.865,  1.3405,  1.76,  2.00,  2.1585]
_X_SILL = [ 0.715,   0.765, 0.808, 0.822,   0.824, 0.824, 0.824,  0.818,   0.785, 0.728, 0.635]
_X_MID  = [ 0.755,   0.812, 0.858, 0.871,   0.870, 0.870, 0.870,  0.868,   0.838, 0.778, 0.678]
_X_BELT = [ 0.728,   0.778, 0.818, 0.832,   0.832, 0.832, 0.830,  0.822,   0.790, 0.738, 0.650]

# --- 2. ПРОФИЛЬ ПОЯСНОЙ ЛИНИИ И НИЖНЕЙ КРОМКИ ---
# Клиновидная, слегка восходящая назад поясная линия Zafira A (0.992 спереди -> 1.038 сзади),
# уверенно спадающая по переднему крылу к крупным хрустальным фарам в стиле Astra G!
_Y_BELT = [-2.1585, -1.92, -1.35, -0.35,  0.865,  1.250,  1.56,  1.84,  2.03,  2.1585]
_Z_BELT = [ 1.042,   1.038, 1.028, 1.012, 0.992,  0.985,  0.905, 0.802, 0.735, 0.695]
_Z_BOT  = [ 0.235,   0.220, 0.186, 0.180, 0.180,  0.182,  0.184, 0.182, 0.178, 0.174]

# --- 3. ПРОФИЛЬ КОРОТКОГО КРУТОГО КАПОТА OPEL ZAFIRA A (1999) ---
# Капот Zafira A (Y = 1.250..2.065) с характерным для Opel конца 90-х мягким клином и центральным ребром!
_Y_HOOD   = [ 1.250,  1.450,  1.660,  1.850,  1.980,  2.068]
_Z_HOOD_C = [ 1.018,  0.962,  0.892,  0.816,  0.764,  0.728]

# --- 4. ПРОФИЛЬ ОСТЕКЛЕНИЯ И ВЫСОКОЙ КРЫШИ OPEL ZAFIRA A (HEIGHT_ROOF = 1.634, С РЕЙЛИНГАМИ 1.684) ---
# Лобовое от Y=1.250 (Z=0.985) до верха Y=0.380 (Z=1.590), длинная крыша до Y=-1.945 (Z=1.592)!
_Y_GH     = [-2.065, -1.945, -1.70, -1.12, -0.42,  0.12,  0.39,  0.78,  1.05,  1.250]
_X_RAIL   = [ 0.630,  0.618,  0.614, 0.618, 0.622, 0.624, 0.628, 0.690, 0.762, 0.822]
_Z_RAIL   = [ 1.505,  1.568,  1.596, 1.606, 1.608, 1.598, 1.556, 1.362, 1.168, 0.985]
_Z_ROOF_C = [ 1.535,  1.598,  1.624, 1.633, 1.634, 1.624, 1.586, 1.392, 1.196, 1.016]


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
    """Поверхность короткого капота Opel Zafira A (1999) с фирменным центральным ребром Opel."""
    zc = interp1d_smooth(_Y_HOOD, _Z_HOOD_C, y)
    zb = eval_z_belt(y)
    xb = max(eval_x_belt(y), 0.12)
    u = min(abs(x) / xb, 1.15)
    z = zc - (zc - zb) * (u ** 2.15)
    # Фирменная мягкая центральная грань Opel (в стиле Astra G / Zafira A — фото zafiraA_02!)
    t_len = max(0.0, min(1.0, (y - S.Y_COWL) / max(0.05, S.Y_GRILLE_TOP - S.Y_COWL)))
    if abs(x) < 0.16:
        z += 0.0055 * math.sin(t_len * math.pi) * (1.0 - abs(x) / 0.16) ** 1.6
    # Лёгкие боковые выштамповки капота к углам решётки
    x_cr = 0.52 * (1.0 - t_len) + 0.34 * t_len
    if abs(x) < x_cr:
        z += 0.0065 * math.sin(t_len * math.pi) * (1.0 - (abs(x) / max(x_cr, 0.05)) ** 2)
    if y > 1.94:
        t_n = (y - 1.94) / 0.125
        z -= 0.010 * (t_n ** 2)
    return z


def eval_hood_seam_x(y):
    """Полуширина крышки капота Zafira A: плавно сходится точно к верхнему краю фары без ступенек и выступов!"""
    x_lim = eval_x_belt(y) - 0.056
    if y > 1.76:
        t_f = max(0.0, min(1.0, (y - 1.76) / max(0.05, S.Y_GRILLE_TOP - 1.76)))
        x_lim = x_lim * (1.0 - 0.135 * (t_f ** 1.35))
    return max(0.40, x_lim)


def eval_hood_front_y(x):
    """Передняя кромка капота Opel Zafira A (1999): плавно огибает фары и трапециевидную решётку."""
    return S.Y_GRILLE_TOP - 0.118 * ((min(abs(x), 0.70) / 0.70) ** 2.15)


def eval_headlight_top_z(x):
    """Высота верхней кромки хрустальной фары Opel Zafira A (точно повторяет контур капота)."""
    y_f = eval_front_face_y(x, 0.70)
    return eval_hood_z(x, min(y_f, S.Y_GRILLE_TOP - 0.006)) - 0.004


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
    """Собранный рельефный борт Opel Zafira A (1999) с верхней гранью, выемкой под чёрный молдинг и арками."""
    z_bot = eval_z_bot(y)
    z_belt = eval_z_belt(y)
    x_sill = eval_x_sill(y)
    x_mid = eval_x_mid(y)
    x_belt = eval_x_belt(y)

    t = max(0.0, min(1.0, (z - z_bot) / max(z_belt - z_bot, 0.05)))
    if t < 0.14:
        u = t / 0.14
        x = x_sill + (x_mid * 0.972 - x_sill) * (u ** 0.78)
    elif t < 0.46:
        u = (t - 0.14) / 0.32
        x = x_mid * 0.972 + (x_mid - x_mid * 0.972) * math.sin(u * math.pi * 0.5)
    else:
        u = (t - 0.46) / 0.54
        x = x_mid - (x_mid - x_belt) * (u ** 1.52)
        # Чёткая плечевая грань Opel под ручками дверей (фото zafiraA_02 & c06!)
        if 0.68 < t < 0.86:
            x += 0.0045 * math.sin((t - 0.68) / 0.18 * math.pi)
        if t > 0.88:
            x -= 0.004 * ((t - 0.88) / 0.12) ** 1.5

    # Продольная выштамповка под широкий чёрный боковой молдинг Opel Zafira A
    if -1.00 < y < 0.90 and abs(z - S.Z_RUB_STRIP) < 0.032:
        x -= 0.0025 * math.cos((z - S.Z_RUB_STRIP) / 0.032 * math.pi * 0.5)

    # Колёсные арки Opel Zafira A (аккуратная отбортовка под чёрные накладки арок!)
    if include_wheel_flare:
        for (y_ax, r_arch) in [(S.Y_FRONT_AXLE, S.ARCH_RADIUS_F), (S.Y_REAR_AXLE, S.ARCH_RADIUS_R)]:
            dist = math.hypot(y - y_ax, z - S.TIRE_RADIUS)
            if r_arch - 0.01 < dist < r_arch + 0.088 and z > S.Z_SILL_BOT - 0.01:
                u_fl = (dist - r_arch) / 0.088
                if 0.0 <= u_fl <= 1.0:
                    x += 0.013 * math.sin((1.0 - u_fl) * math.pi * 0.85)
    return x


def eval_greenhouse_side_x(y, z):
    """Завал стёкол и стоек внутрь (tumblehome) от передней треугольной форточки до D-стойки Zafira A."""
    z_belt = eval_z_belt(y)
    x_belt = eval_x_belt(y)
    x_rail, z_rail, _ = eval_greenhouse_rail(y)
    t = max(0.0, min(1.0, (z - z_belt) / max(z_rail - z_belt, 0.02)))
    bulge = 0.015 * math.sin(t * math.pi)
    return x_belt * (1.0 - t) + x_rail * t + bulge


def eval_front_face_y(x, z):
    """Стремительный клиновидный передок Opel Zafira A (1999, в стиле Astra G — фото zafiraA_02 & zafiraA_01!)."""
    u = min(abs(x) / 0.82, 1.0)
    # Мягкий центральный V-клин Opel с заметным сужением к углам фар и бампера!
    y_plan = S.Y_FRONT_BUMPER - 0.230 * (u ** 2.05)
    if z < 0.44:
        t = (0.44 - z) / 0.26
        y_prof = -0.054 * (t ** 1.65)
    elif z < 0.56:
        # Выступающая полка бампера с чёрной полосой под фарами и решёткой (фото zafiraA_01!)
        t = (z - 0.44) / 0.12
        y_prof = -0.028 * (t ** 1.45)
    else:
        # Завал решётки и хрустальных фар назад к капоту
        t = (z - 0.56) / 0.20
        y_prof = -0.036 - 0.072 * (t ** 1.25)
    return y_plan + y_prof


def eval_rear_face_y(x, z):
    """
    Высокая широкая корма Opel Zafira A (1999, фото c06_Opel_Zafira_rear_20071002.jpg):
    - бампер с верхней погрузочной ступенькой и чёрным молдингом (Z = 0.22..0.555);
    - ровная вертикально-округлая 5-я дверь с трапециевидной нишей номера (Z = 0.555..1.055);
    - высокое слегка наклонное заднее окно к крыше Y = -1.945 на Z = 1.592!
    """
    u = min(abs(x) / 0.81, 1.0)
    y_plan = S.Y_REAR_BUMPER + 0.165 * (u ** 2.25)
    if z < 0.43:
        t = (0.43 - z) / 0.24
        y_prof = 0.056 * (t ** 1.60)
    elif z <= 1.055:
        t = (z - 0.43) / 0.625
        y_prof = 0.088 * (t ** 1.16)
    else:
        # Завал заднего окна Zafira A к кромке крыши Y = -1.945 на Z = 1.592
        t = min(1.0, (z - 1.055) / (1.595 - 1.055))
        y_prof = 0.088 + 0.132 * (t ** 1.15)
    return y_plan + y_prof


def eval_floorpan_z(x, y):
    """
    Единая математическая поверхность ровного днища Opel Zafira A (GM T-Platform Flex7):
    используется одновременно для Underbody_Floorpan_T98 и Interior_Floor_Carpet (+30 мм),
    гарантируя ровный пол под 3 рядами Flex7 и 0 пересечений!
    """
    z = S.Z_FLOOR_BOT
    # Компактный центральный выхлопной канал (пол под 2-м рядом почти плоский для Flex7!)
    if abs(x) < 0.130:
        t_tun = 1.0 - (abs(x) / 0.130) ** 2.2
        tun_h = 0.082 if y > 0.30 else (0.062 if y > -0.90 else 0.042)
        z += tun_h * t_tun
    # Подъём заднего пола над торсионной балкой и подвесной 15" запаской (Z = 0.382!)
    if y < -0.96:
        t_r = min(1.0, (-0.96 - y) / 0.36)
        z += 0.167 * (t_r ** 1.2)
    # Подъём пола в ногах водителя и пассажира к моторному щиту (Y = 1.15)
    if y > 0.88:
        t_f = min(1.0, (y - 0.88) / 0.27)
        z += 0.172 * (t_f ** 1.35)
    return z


def eval_tailgate_width_x(z):
    """Полуширина проёма высокой 5-й двери Opel Zafira A (1999, фото c06): между высокими вертикальными фонарями."""
    if z <= 1.055:
        # Между вертикальными фонарями (Z = 0.56..1.055): широкая ровная дверь, чуть сужается кверху
        t = max(0.0, min(1.0, (z - 0.56) / 0.495))
        return 0.595 - 0.020 * t
    # Вокруг заднего окна до крыши Z = 1.592
    t = max(0.0, min(1.0, (z - 1.055) / (1.595 - 1.055)))
    return 0.575 - 0.058 * (t ** 1.18)
