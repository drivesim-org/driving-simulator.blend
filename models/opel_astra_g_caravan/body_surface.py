# -*- coding: utf-8 -*-
"""
Параметрическая Class-A математическая поверхность кузова
Opel Astra G Caravan (1998 original shape, GM T-Platform / T98).
Обеспечивает точные пропорции универсала (4.288 x 1.709 x 1.510 м, база 2.611 м),
фирменные V-образные выштамповки капота к трапециевидной решётке Opel 1998,
выраженные плоские отбортовки колёсных арок Astra G, клиновидную поясную линию,
высокие вертикальные закруглённые задние фонари Caravan и идеальные зазоры 3.5 мм.
"""

import math
import specs as S


def interp1d_smooth(xs, ys, x):
    """
    Монотонная кубическая интерполяция Эрмита (алгоритм Фрича–Карлсона / PCHIP).
    Сохраняет гладкую ненулевую производную без ступенек и паразитных осцилляций.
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


# --- 1. ПРОФИЛЬ ШИРИНЫ КУЗОВА В ПЛАНЕ (X от Y, длина 4.288 м: -2.144 .. +2.144, ширина 1.709 м -> HALF_W = 0.8545) ---
_Y_PLAN   = [-2.144, -2.000, -1.700, -1.284, -0.500,  0.200,  0.885,  1.327,  1.740,  1.995,  2.144]
_X_SILL   = [ 0.705,  0.752,  0.790,  0.805,  0.804,  0.804,  0.804,  0.800,  0.772,  0.720,  0.635]
_X_MID    = [ 0.745,  0.798,  0.842,  0.8545, 0.852,  0.852,  0.852,  0.8545, 0.828,  0.775,  0.675]
_X_BELT   = [ 0.718,  0.768,  0.802,  0.812,  0.812,  0.812,  0.810,  0.806,  0.782,  0.738,  0.648]

# --- 2. ПРОФИЛЬ ПОЯСНОЙ ЛИНИИ И НИЖНЕЙ КРОМКИ OPEL ASTRA G ---
# Характерный строгий клиновидный профиль Astra G: чёткая прямая восходящая поясная линия!
_Y_BELT   = [-2.144, -1.900, -1.284, -0.200,  0.885,  1.327,  1.760,  2.010,  2.144]
_Z_BELT   = [ 0.946,  0.942,  0.928,  0.904,  0.880,  0.828,  0.750,  0.696,  0.670]
_Z_BOT    = [ 0.218,  0.208,  0.170,  0.162,  0.162,  0.165,  0.168,  0.166,  0.164]

# --- 3. ПРОФИЛЬ КАПОТА OPEL ASTRA G 1998 (выразительный клин с V-образным схождением к решётке!) ---
_Y_HOOD   = [ 0.905,  1.180,  1.470,  1.760,  1.950,  2.085]
_Z_HOOD_C = [ 0.912,  0.888,  0.842,  0.778,  0.728,  0.684]

# --- 4. ПРОФИЛЬ КРЫШИ УНИВЕРСАЛА OPEL ASTRA G CARAVAN (1998) ---
# Плавная чуть покатая линия крыши универсала до задней кромки Y=-1.945 (высота 1.462 без рейлингов, 1.510 с рейлингами!)
_Y_GH     = [-2.020, -1.945, -1.680, -1.100, -0.480,  0.000,  0.230,  0.550,  0.890]
_X_RAIL   = [ 0.598,  0.588,  0.582,  0.586,  0.592,  0.596,  0.600,  0.682,  0.808]
_Z_RAIL   = [ 1.352,  1.392,  1.414,  1.425,  1.430,  1.426,  1.404,  1.174,  0.880]
_Z_ROOF_C = [ 1.388,  1.430,  1.452,  1.461,  1.464,  1.461,  1.436,  1.202,  0.906]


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


def eval_grille_half_w(z):
    """
    Фирменная трапециевидная решётка радиатора Opel Astra G (1998, фото 01!):
    шире сверху (±0.335 на Z=0.668) и заметно сужается книзу (±0.272 на Z=0.550)!
    """
    t = max(0.0, min(1.0, (z - 0.550) / (0.668 - 0.550)))
    return 0.272 + (0.335 - 0.272) * t


def eval_hood_z(x, y):
    """
    Поверхность капота Opel Astra G 1998 с фирменными V-образными силовыми выштамповками,
    сходящимися от основания стоек A к верхним углам трапециевидной решётки радиатора (фото 01!).
    """
    zc = interp1d_smooth(_Y_HOOD, _Z_HOOD_C, y)
    zb = eval_z_belt(y)
    xb = max(eval_x_belt(y), 0.12)
    u = min(abs(x) / xb, 1.15)
    z = zc - (zc - zb) * (u ** 2.15)

    # Фирменный центральный V-образный «силовой щит» капота Opel Astra G
    t_len = max(0.0, min(1.0, (y - 0.905) / (2.085 - 0.905)))
    x_v_ridge = 0.555 * (1.0 - t_len) + 0.335 * t_len
    if abs(x) < x_v_ridge:
        # Поднятая V-плоскость с выраженной кромкой по x_v_ridge (1-в-1 как на фото 01!)
        k_in = 1.0 - (abs(x) / max(x_v_ridge, 0.05)) ** 2.4
        z += 0.011 * math.sin(max(0.08, t_len) * math.pi * 0.92) * k_in
    # Плавный носик капота над решёткой
    if y > 1.98:
        t_n = (y - 1.98) / 0.105
        z -= 0.011 * (t_n ** 2)
    return z


def eval_hood_seam_x(y):
    """Полуширина крышки капота Astra G (сходится вдоль верхних краёв хрустальных фар)."""
    x_lim = eval_x_belt(y) - 0.062
    if y > 1.88:
        t_f = max(0.0, min(1.0, (y - 1.88) / (2.085 - 1.88)))
        x_lim = x_lim * (1.0 - 0.12 * (t_f ** 1.3))
    return max(0.40, x_lim)


def eval_hood_front_y(x):
    """
    Передняя кромка капота Opel Astra G 1998 с V-образным трапециевидным вырезом
    в центральной зоне над чёрной решёткой радиатора Opel (|x| <= 0.34, фото 01!).
    """
    ax = min(abs(x), 0.72)
    y_base = S.Y_GRILLE_TOP - 0.105 * ((ax / 0.72) ** 2.15)
    # Аккуратный V-вырез в зоне решётки (|x| < 0.34): центр слегка отодвинут назад,
    # открывая верхний хромированный кант трапециевидной решётки!
    if ax < 0.345:
        t_v = 1.0 - (ax / 0.345) ** 1.6
        y_base -= 0.014 * t_v
    return y_base


def eval_headlight_top_z(x):
    """Высота верхней кромки хрустальной фары Opel Astra G (строго заподлицо под кромкой капота!)."""
    y_f = eval_front_face_y(x, 0.66)
    z_base = eval_hood_z(x, min(y_f, 2.070)) - 0.009
    return z_base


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
    Чистый поперечный профиль борта Opel Astra G:
    - выраженный плоский отбортованный «фланец» вокруг колёсных арок (визитная карточка Astra G, фото 01/03!);
    - чёткое плечо чуть ниже поясной линии и аккуратная подштамповка под чёрный молдинг.
    """
    z_bot = eval_z_bot(y)
    z_belt = eval_z_belt(y)
    x_sill = eval_x_sill(y)
    x_mid = eval_x_mid(y)
    x_belt = eval_x_belt(y)

    t = max(0.0, min(1.0, (z - z_bot) / max(z_belt - z_bot, 0.05)))
    if t < 0.14:
        u = t / 0.14
        x = x_sill + (x_mid * 0.976 - x_sill) * (u ** 0.78)
    elif t < 0.48:
        u = (t - 0.14) / 0.34
        x = x_mid * 0.976 + (x_mid - x_mid * 0.976) * math.sin(u * math.pi * 0.5)
    else:
        u = (t - 0.48) / 0.52
        x = x_mid - (x_mid - x_belt) * (u ** 1.55)
        if t > 0.88:
            x -= 0.004 * ((t - 0.88) / 0.12) ** 1.5

    # Лёгкая продольная выштамповка под чёрный защитный молдинг Astra G (Z=0.430)
    if -1.00 < y < 0.96 and abs(z - S.Z_RUB_STRIP) < 0.024:
        x -= 0.0022 * math.cos((z - S.Z_RUB_STRIP) / 0.024 * math.pi * 0.5)

    # ФИРМЕННЫЕ ВЫРАЖЕННЫЕ КОЛЁСНЫЕ АРКИ OPEL ASTRA G (широкая ступенчатая отбортовка — фото 01 и 03!)
    if include_wheel_flare:
        for (y_ax, r_arch) in [(S.Y_FRONT_AXLE, S.ARCH_RADIUS_F), (S.Y_REAR_AXLE, S.ARCH_RADIUS_R)]:
            dist = math.hypot(y - y_ax, z - S.TIRE_RADIUS)
            if r_arch - 0.01 < dist < r_arch + 0.072 and z > S.Z_SILL_BOT - 0.01:
                u_fl = (dist - r_arch) / 0.072
                if 0.0 <= u_fl <= 1.0:
                    # Более чёткая характерная «полка» арки Astra G
                    x += 0.016 * (math.sin((1.0 - u_fl) * math.pi * 0.82) ** 0.85)
    return x


def eval_greenhouse_side_x(y, z):
    """Завал стёкол и стоек внутрь (tumblehome) по всей длине универсала от A-стойки до D-стойки."""
    z_belt = eval_z_belt(y)
    x_belt = eval_x_belt(y)
    x_rail, z_rail, _ = eval_greenhouse_rail(y)
    t = max(0.0, min(1.0, (z - z_belt) / max(z_rail - z_belt, 0.02)))
    bulge = 0.012 * math.sin(t * math.pi)
    return x_belt * (1.0 - t) + x_rail * t + bulge


def eval_front_face_y(x, z):
    """
    Передок Opel Astra G (1998, фото 01!):
    - умеренно клиновидный план (бампер чуть выступает в центре до +2.144 м);
    - выраженная верхняя полка-ребро бампера около Z=0.495..0.545;
    - уверенный наклон решётки и хрустальных фар вверх к капоту.
    """
    u = min(abs(x) / 0.80, 1.0)
    y_plan = S.Y_FRONT_BUMPER - 0.218 * (u ** 2.15)
    if z < 0.42:
        t = (0.42 - z) / 0.26
        y_prof = -0.056 * (t ** 1.65)
    elif z < 0.548:
        # Характерное выступающее ребро переднего бампера Astra G (фото 01!)
        t = (z - 0.42) / 0.128
        y_prof = -0.012 * (t ** 1.2)
    else:
        t = (z - 0.548) / 0.18
        y_prof = -0.012 - 0.056 * (t ** 1.25)
    return y_plan + y_prof


def eval_rear_face_y(x, z):
    """
    Корма универсала Opel Astra G Caravan (1998, фото 03!):
    - цельный задний бампер плавно закруглён в плане (Z=0.215..0.545);
    - широкая 5-я дверь вертикально поднимается от Z=0.55 до Z=0.945 (над бампером),
      затем в зоне заднего окна (Z=0.945..1.425) слегка заваливается вперёд к крыше Y=-1.945!
    """
    u = min(abs(x) / 0.79, 1.0)
    y_plan = S.Y_REAR_BUMPER + 0.168 * (u ** 2.30)
    if z < 0.42:
        t = (0.42 - z) / 0.22
        y_prof = 0.052 * (t ** 1.65)
    elif z <= 0.945:
        t = (z - 0.42) / 0.525
        y_prof = 0.014 + 0.052 * (t ** 1.20)
    else:
        t = min(1.0, (z - 0.945) / (1.425 - 0.945))
        y_prof = 0.066 + 0.132 * (t ** 1.08)
    return y_plan + y_prof


def eval_floorpan_z(x, y):
    """
    Единая математическая поверхность штампованного днища GM T-Platform (Astra G).
    Используется для Underbody_Floorpan и для Interior_Floor_Carpet (+32 мм).
    """
    z = S.Z_FLOOR_BOT
    # Центральный выхлопной тоннель FWD
    if abs(x) < 0.142:
        t_tun = 1.0 - (abs(x) / 0.142) ** 2.2
        tun_h = 0.158 if y > 0.25 else (0.140 if y > -0.70 else 0.110)
        z += tun_h * t_tun
    # Ступенька под задним диваном (под топливный бак 52 л)
    if y < -0.68:
        t_r = min(1.0, (-0.68 - y) / 0.30)
        z += 0.145 * (t_r ** 1.2)
    # Подъём пола в ногах спереди к моторному щиту
    if y > 0.70:
        t_f = min(1.0, (y - 0.70) / 0.24)
        z += 0.165 * (t_f ** 1.35)
    return z


def eval_tailgate_width_x(z):
    """
    Полуширина проёма широкой 5-й двери универсала Opel Astra G Caravan (фото 03!):
    широкий прямоугольный проём между высокими вертикальными фонарями,
    плавно сужающийся к крыше вдоль D-стоек!
    """
    if z <= 0.945:
        t = max(0.0, min(1.0, (z - 0.545) / 0.400))
        return 0.588 - 0.012 * t
    t = max(0.0, min(1.0, (z - 0.945) / (1.425 - 0.945)))
    return 0.576 - 0.056 * (t ** 1.12)


def eval_tl_side_cut_y(z):
    """Боковая линия стыка заднего крыла / D-стойки и заднего фонаря Caravan (строго впереди заднего угла!)."""
    if z <= 0.942:
        return -1.908
    t = max(0.0, min(1.0, (z - 0.942) / (1.392 - 0.942)))
    return -1.908 + 0.072 * t


def eval_tl_outer_x(z):
    """
    Наружная ширина высокого закруглённого заднего фонаря Opel Astra G Caravan (Z=0.550..1.085, фото 03!):
    до поясной линии (0.942) идёт заподлицо с боковиной крыла, а выше (0.942..1.085)
    элегантно сужается и закругляется в вертикальный «язычок» на D-стойке!
    """
    x_in = eval_tailgate_width_x(z) + 0.004
    y_side = eval_tl_side_cut_y(z)
    if z <= 0.942:
        return eval_body_side_x(y_side, z, include_wheel_flare=False) - 0.030
    t_top = max(0.0, min(1.0, (z - 0.942) / (1.085 - 0.942)))
    x_side_gh = eval_greenhouse_side_x(y_side, z) - 0.028
    arch = math.sqrt(max(0.0, 1.0 - (t_top ** 2.2)))
    return x_in + (x_side_gh - x_in) * (0.28 + 0.72 * arch)
