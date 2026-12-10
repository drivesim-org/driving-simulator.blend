# -*- coding: utf-8 -*-
"""
Параметрическая Class-A математическая поверхность кузова
BMW 5 Series E39 Touring (2000 Facelift) · 530d (RWD).
Обеспечивает:
- Благородные пропорции E39 Touring (4.805 x 1.800 x 1.445 м, база 2.830 м);
- Длинный выразительный капот с силовым куполом (powerdome) и фирменными линиями к ноздрям BMW;
- Чёткую продольную боковую грань (shoulder swage line) по линии дверных ручек;
- Низкую атлетичную линию крыши Touring с динамичным завалом заднего окна и D-стойки;
- Высокий и широкий центральный тоннель днища RWD под 5-МКПП ZF и карданный вал!
"""

import math
import specs as S


def interp1d_smooth(xs, ys, x):
    """Монотонная кубическая интерполяция Эрмита (Фрич–Карлсон / PCHIP) — 0 ступенек и осцилляций."""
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


# --- 1. ПРОФИЛЬ ШИРИНЫ КУЗОВА В ПЛАНЕ (X от Y, -2.4025 .. +2.4025, полная ширина 1.800 м -> HALF_W = 0.900) ---
_Y_PLAN   = [-2.403, -2.24, -1.90, -1.28, -0.55,  0.20,  0.94,  1.55,  1.98,  2.26,  2.403]
_X_SILL   = [ 0.745,  0.790, 0.835, 0.855, 0.855, 0.855, 0.855, 0.850, 0.818, 0.760, 0.675]
_X_MID    = [ 0.785,  0.840, 0.888, 0.900, 0.896, 0.896, 0.896, 0.900, 0.870, 0.812, 0.715]
_X_BELT   = [ 0.750,  0.800, 0.842, 0.854, 0.852, 0.852, 0.850, 0.846, 0.822, 0.772, 0.680]

# --- 2. ПРОФИЛЬ ПОЯСНОЙ ЛИНИИ И НИЖНЕЙ КРОМКИ BMW E39 ---
# Элегантный, сдержанный спортивный клин бизнес-седана/универсала BMW E39!
_Y_BELT   = [-2.403, -2.18, -1.35, -0.20,  0.94,  1.55,  2.02,  2.28,  2.403]
_Z_BELT   = [ 0.935,  0.935, 0.925, 0.906, 0.892, 0.845, 0.772, 0.722, 0.700]
_Z_BOT    = [ 0.215,  0.205, 0.162, 0.155, 0.155, 0.158, 0.162, 0.160, 0.158]

# --- 3. ПРОФИЛЬ ДЛИННОГО КАПОТА BMW E39 (Y = 0.96 .. 2.34) ---
_Y_HOOD   = [ 0.96,  1.30,  1.65,  1.98,  2.20,  2.34]
_Z_HOOD_C = [ 0.926, 0.906, 0.872, 0.824, 0.775, 0.730]

# --- 4. ПРОФИЛЬ КРЫШИ BMW E39 TOURING (высота 1.445 м, динамичная покатая линия к D-стойке!) ---
_Y_GH     = [-2.12, -2.04, -1.78, -1.20, -0.55,  0.00,  0.22,  0.58,  0.95]
_X_RAIL   = [ 0.620, 0.614, 0.612, 0.620, 0.628, 0.630, 0.634, 0.722, 0.848]
_Z_RAIL   = [ 1.350, 1.385, 1.404, 1.412, 1.415, 1.412, 1.388, 1.168, 0.892]
_Z_ROOF_C = [ 1.380, 1.416, 1.436, 1.444, 1.445, 1.442, 1.418, 1.196, 0.920]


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
    """Гладкий длинный капот BMW E39 с двумя фирменными продольными рёбрами, сходящимися к ноздрям!"""
    zc = interp1d_smooth(_Y_HOOD, _Z_HOOD_C, y)
    zb = eval_z_belt(y)
    xb = max(eval_x_belt(y), 0.12)
    u = min(abs(x) / xb, 1.15)
    z = zc - (zc - zb) * (u ** 2.2)
    # Фирменный центральный силовой рельеф капота E39, сужающийся от стоек A к ноздрям!
    t_len = max(0.0, min(1.0, (y - 0.96) / (2.34 - 0.96)))
    x_cr = 0.62 * (1.0 - t_len) + 0.35 * t_len
    if abs(x) < x_cr:
        z += 0.011 * math.sin(t_len * math.pi) * (1.0 - (abs(x) / max(x_cr, 0.05)) ** 2.2)
    if y > 2.22:
        t_n = (y - 2.22) / 0.12
        z -= 0.012 * (t_n ** 1.8)
    return z


def eval_hood_seam_x(y):
    """Полуширина крышки капота BMW E39 (идёт вдоль верхнего края крыльев и фар)."""
    x_lim = eval_x_belt(y) - 0.062
    if y > 2.12:
        t_f = max(0.0, min(1.0, (y - 2.12) / (2.34 - 2.12)))
        x_lim = x_lim * (1.0 - 0.09 * (t_f ** 1.25))
    return max(0.45, x_lim)


def eval_hood_front_y(x):
    """Передняя кромка капота BMW E39 над ноздрями и фарами (выдвинутый благородный центр!)."""
    u = min(abs(x), 0.78) / 0.78
    return S.Y_GRILLE_TOP - 0.098 * (u ** 2.15)


def eval_headlight_top_z(x):
    """Высота верхней кромки передней фары BMW E39 Facelift (следует строго под кромкой капота)."""
    y_f = eval_front_face_y(x, 0.70)
    return eval_hood_z(x, min(y_f, 2.332)) - 0.005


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
    """
    Поперечный профиль борта BMW E39:
    - подтянутые спортивные пороги;
    - чёткая фирменная продольная грань (swage line) по линии дверных ручек (Z ~ 0.77..0.81);
    - аккуратная канавка под тонкий чёрный боковой молдинг (Z ~ 0.445);
    - чистые круглые отбортовки колёсных арок!
    """
    z_bot = eval_z_bot(y)
    z_belt = eval_z_belt(y)
    x_sill = eval_x_sill(y)
    x_mid = eval_x_mid(y)
    x_belt = eval_x_belt(y)

    t = max(0.0, min(1.0, (z - z_bot) / max(z_belt - z_bot, 0.05)))
    if t < 0.14:
        u = t / 0.14
        x = x_sill + (x_mid * 0.976 - x_sill) * (u ** 0.80)
    elif t < 0.48:
        u = (t - 0.14) / 0.34
        x = x_mid * 0.976 + (x_mid - x_mid * 0.976) * math.sin(u * math.pi * 0.5)
    else:
        u = (t - 0.48) / 0.52
        x = x_mid - (x_mid - x_belt) * (u ** 1.50)

    # Фирменная чёткая боковая грань BMW E39 вдоль линии ручек (swage line!)
    z_swage = 0.782 - 0.014 * max(-1.0, min(1.0, y / 2.2))
    if -2.28 < y < 2.18 and abs(z - z_swage) < 0.036:
        k_sw = math.cos((z - z_swage) / 0.036 * math.pi * 0.5) ** 1.5
        x += 0.0065 * k_sw

    # Лёгкая выштамповка под чёрный боковой молдинг E39
    if -1.12 < y < 1.05 and abs(z - S.Z_RUB_STRIP) < 0.022:
        x -= 0.0022 * math.cos((z - S.Z_RUB_STRIP) / 0.022 * math.pi * 0.5)

    # Колёсные арки BMW E39 (чёткие, мускулистые)
    if include_wheel_flare:
        for (y_ax, r_arch) in [(S.Y_FRONT_AXLE, S.ARCH_RADIUS_F), (S.Y_REAR_AXLE, S.ARCH_RADIUS_R)]:
            dist = math.hypot(y - y_ax, z - S.TIRE_RADIUS)
            if r_arch - 0.01 < dist < r_arch + 0.092 and z > S.Z_SILL_BOT - 0.01:
                u_fl = (dist - r_arch) / 0.092
                if 0.0 <= u_fl <= 1.0:
                    x += 0.015 * math.sin((1.0 - u_fl) * math.pi * 0.85)
    return x


def eval_greenhouse_side_x(y, z):
    """Завал стёкол и стоек внутрь (tumblehome) по всей длине BMW E39 Touring."""
    z_belt = eval_z_belt(y)
    x_belt = eval_x_belt(y)
    x_rail, z_rail, _ = eval_greenhouse_rail(y)
    t = max(0.0, min(1.0, (z - z_belt) / max(z_rail - z_belt, 0.02)))
    bulge = 0.014 * math.sin(t * math.pi)
    return x_belt * (1.0 - t) + x_rail * t + bulge


def eval_front_face_y(x, z):
    """Узнаваемый клиновидный передок BMW E39 с лёгким наклоном решётки-ноздрей и обтекаемым бампером."""
    u = min(abs(x) / 0.86, 1.0)
    y_plan = S.Y_FRONT_BUMPER - 0.215 * (u ** 2.20)
    if z < 0.44:
        t = (0.44 - z) / 0.28
        y_prof = -0.056 * (t ** 1.65)
    else:
        t = (z - 0.44) / 0.30
        y_prof = -0.064 * (t ** 1.35)
    return y_plan + y_prof


def eval_rear_face_y(x, z):
    """
    Характерная благородная корма BMW E39 Touring:
    - объёмный бампер с горизонтальной погрузочной полкой (Z=0.22..0.560);
    - нижняя часть 5-й двери с трапециевидной нишей номера (Z=0.565..0.935);
    - элегантно наклонённое заднее стекло Touring (Z=0.935..1.400 -> уходит к Y=-2.045!).
    """
    u = min(abs(x) / 0.84, 1.0)
    y_plan = S.Y_REAR_BUMPER + 0.175 * (u ** 2.30)
    if z < 0.43:
        t = (0.43 - z) / 0.23
        y_prof = 0.052 * (t ** 1.60)
    elif z <= 0.935:
        t = (z - 0.43) / 0.505
        y_prof = 0.014 + 0.062 * (t ** 1.25)
    else:
        # Наклонная верхняя часть 5-й двери E39 Touring (более спортивный угол наклона, чем у VW!)
        t = min(1.0, (z - 0.935) / (1.405 - 0.935))
        y_prof = 0.076 + 0.278 * (t ** 1.06)
    return y_plan + y_prof


def eval_floorpan_z(x, y):
    """
    Единая математическая поверхность днища BMW E39 RWD (используется и для Underbody, и для ковра +32 мм!):
    - Выраженный высокий центральный карданный тоннель RWD (вмещает 5-МКПП ZF S5D-390Z, кардан и выхлоп!);
    - Подъём под седловидный топливный бак 70 л и задний подрамник с редуктором;
    - Подъём в ногах к моторному щиту.
    """
    z = S.Z_FLOOR_BOT
    # Высокий карданный тоннель BMW E39 RWD!
    if abs(x) < 0.185:
        t_tun = 1.0 - (abs(x) / 0.185) ** 2.0
        if y > 0.35:
            tun_h = 0.235  # широкий и высокий кожух колокола/5-МКПП ZF!
        elif y > -0.78:
            tun_h = 0.195  # карданный вал + подвесной подшипник + выхлоп!
        else:
            tun_h = 0.155  # проход к заднему редуктору!
        z += tun_h * t_tun
    # Ступенька под задним диваном (под 70-литровый бак и задний подрамник Integral-Hinterachse)
    if y < -0.75:
        t_r = min(1.0, (-0.75 - y) / 0.32)
        z += 0.165 * (t_r ** 1.2)
    # Подъём пола в ногах спереди к моторному щиту (Y > 0.76)
    if y > 0.76:
        t_f = min(1.0, (y - 0.76) / 0.24)
        z += 0.175 * (t_f ** 1.35)
    return z


def eval_tailgate_width_x(z):
    """Полуширина проёма 5-й двери BMW E39 Touring (широкая внизу, элегантно сужается вверх к спойлеру)."""
    if z <= 0.935:
        t = max(0.0, min(1.0, (z - 0.56) / 0.375))
        return 0.625 - 0.015 * t
    t = max(0.0, min(1.0, (z - 0.935) / (1.40 - 0.935)))
    return 0.610 - 0.068 * (t ** 1.15)
