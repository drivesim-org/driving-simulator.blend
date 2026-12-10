# -*- coding: utf-8 -*-
"""
Параметрическая Class-A математическая поверхность кузова
VW Sharan I (7M, 1995–1999 Original Shape) — 7-местный однообъёмный минивэн (MPV).
Единая система гладких аналитических кривых (PCHIP) гарантирует фирменный клиновидный
монообъёмный силуэт (покатый капот плавно переходит в огромное лобовое стекло и длинную
высокую крышу 1.76 м), чистые зазоры, ровные блики без заломов и идеальное прилегание
всех панелей, фар, сплошной задней световой бленды, рейлингов и деколей DriveSim.org.
"""

import math
import specs as S


def _smoothstep(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def interp1d_smooth(xs, ys, x):
    """
    Монотонная кубическая интерполяция Эрмита (алгоритм Фрича–Карлсона / PCHIP).
    Сохраняет естественную ненулевую производную на наклонных участках
    (покатый капот -> лобовое стекло -> дуга крыши) — НОЛЬ ступенек и перегибов!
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


# --- 1. ПРОФИЛЬ ШИРИНЫ КУЗОВА В ПЛАНЕ (X от Y, от заднего бампера -2.310 до переднего +2.310) ---
# VW Sharan 7M (ширина 1.810 м, HALF_W = 0.905): мягко округлый, широкий однообъёмный корпус
_Y_PLAN   = [-2.31, -2.14, -1.82, -1.43, -0.60,  0.25,  0.96,  1.41,  1.88,  2.14,  2.31]
_X_SILL   = [ 0.74,  0.79,  0.835, 0.852, 0.855, 0.855, 0.855, 0.850, 0.818, 0.760, 0.665]
_X_MID    = [ 0.78,  0.84,  0.892, 0.905, 0.904, 0.904, 0.904, 0.903, 0.874, 0.812, 0.705]
_X_BELT   = [ 0.75,  0.805, 0.848, 0.862, 0.862, 0.862, 0.860, 0.852, 0.822, 0.768, 0.675]

# --- 2. ПРОФИЛЬ ПОЯСНОЙ ЛИНИИ И НИЖНЕЙ КРОМКИ ---
# Высокая ровная поясная линия MPV вдоль остекления (Z ≈ 1.04..1.06), круто спадающая по носу к фарам!
_Y_BELT   = [-2.31, -2.05, -1.40, -0.30,  0.96,  1.36,  1.65,  1.95,  2.18,  2.31]
_Z_BELT   = [ 1.068, 1.065, 1.058, 1.048, 1.038, 1.030, 0.935, 0.820, 0.742, 0.705]
_Z_BOT    = [ 0.240, 0.225, 0.192, 0.185, 0.185, 0.188, 0.190, 0.188, 0.184, 0.180]

# --- 3. ПРОФИЛЬ ОДНООБЪЁМНОГО ПОКАТОГО КАПОТА SHARAN I (7M) ---
# Короткий круто наклоненный капот (Y = 1.36..2.20), почти продолжающий угол лобового стекла!
_Y_HOOD   = [ 1.36,  1.56,  1.78,  1.98,  2.12,  2.225]
_Z_HOOD_C = [ 1.068, 1.008, 0.930, 0.845, 0.785, 0.742]

# --- 4. ПРОФИЛЬ ОСТЕКЛЕНИЯ И ДЛИННОЙ ВЫСОКОЙ КРЫШИ MPV SHARAN I (7M, HEIGHT_ROOF = 1.760) ---
# Лобовое стекло взлетает от Y=1.36 (Z=1.03) до верха крыши Y=0.42 (Z=1.70), затем длинная
# слегка выгнутая крыша до Y=-2.06 (Z=1.70) и плавный спуск в высокую 5-ю дверь!
_Y_GH     = [-2.18, -2.06, -1.80, -1.20, -0.45,  0.15,  0.46,  0.86,  1.15,  1.36]
_X_RAIL   = [ 0.655, 0.642, 0.638, 0.642, 0.646, 0.648, 0.652, 0.715, 0.788, 0.852]
_Z_RAIL   = [ 1.605, 1.678, 1.712, 1.724, 1.728, 1.718, 1.672, 1.445, 1.225, 1.030]
_Z_ROOF_C = [ 1.640, 1.714, 1.746, 1.758, 1.760, 1.750, 1.706, 1.478, 1.255, 1.065]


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
    """Гладкая покатая монообъёмная поверхность капота Sharan I (7M)."""
    zc = interp1d_smooth(_Y_HOOD, _Z_HOOD_C, y)
    zb = eval_z_belt(y)
    xb = max(eval_x_belt(y), 0.12)
    u = min(abs(x) / xb, 1.15)
    z = zc - (zc - zb) * (u ** 2.10)
    # Мягкая выпуклость по центру капота
    t_len = max(0.0, min(1.0, (y - S.Y_COWL) / max(0.05, S.Y_GRILLE_TOP - S.Y_COWL)))
    x_cr = 0.58 * (1.0 - t_len) + 0.36 * t_len
    if abs(x) < x_cr:
        z += 0.008 * math.sin(t_len * math.pi) * (1.0 - (abs(x) / max(x_cr, 0.05)) ** 2)
    if y > 2.08:
        t_n = (y - 2.08) / 0.12
        z -= 0.011 * (t_n ** 2)
    return z


def eval_hood_seam_x(y):
    """Полуширина крышки капота Sharan I (7M): плавно выходит точно на стык фары и поворотника (x=0.658) — 0 ступенек!"""
    x_lim = eval_x_belt(y) - 0.056
    if y > 2.02:
        t_f = max(0.0, min(1.0, (y - 2.02) / max(0.05, S.Y_GRILLE_TOP - 2.02)))
        x_lim = x_lim * (1.0 - 0.025 * (t_f ** 1.3))
    return max(0.46, x_lim)


def eval_hood_front_y(x):
    """
    Передняя кромка капота Sharan I (1995–1999 Original Shape):
    плавная чистая дуга без выемки под значок (эмблема VW стоит прямо в решётке радиатора!).
    """
    return S.Y_GRILLE_TOP - 0.105 * ((min(abs(x), 0.74) / 0.74) ** 2.2)


def eval_headlight_top_z(x):
    """Высота верхней кромки передней фары Sharan I (плавно следует за линией капота)."""
    y_f = eval_front_face_y(x, 0.71)
    return eval_hood_z(x, min(y_f, S.Y_GRILLE_TOP - 0.005)) - 0.005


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
    """Плавный округлый борт VW Sharan I (7M) с выштамповкой под молдинг и арками колёс."""
    z_bot = eval_z_bot(y)
    z_belt = eval_z_belt(y)
    x_sill = eval_x_sill(y)
    x_mid = eval_x_mid(y)
    x_belt = eval_x_belt(y)

    t = max(0.0, min(1.0, (z - z_bot) / max(z_belt - z_bot, 0.05)))
    if t < 0.14:
        u = t / 0.14
        x = x_sill + (x_mid * 0.975 - x_sill) * (u ** 0.78)
    elif t < 0.48:
        u = (t - 0.14) / 0.34
        x = x_mid * 0.975 + (x_mid - x_mid * 0.975) * math.sin(u * math.pi * 0.5)
    else:
        u = (t - 0.48) / 0.52
        x = x_mid - (x_mid - x_belt) * (u ** 1.55)
        if t > 0.88:
            x -= 0.004 * ((t - 0.88) / 0.12) ** 1.5

    # Лёгкая продольная выштамповка под боковой молдинг на дверях
    if -1.06 < y < 1.00 and abs(z - S.Z_RUB_STRIP) < 0.028:
        x -= 0.002 * math.cos((z - S.Z_RUB_STRIP) / 0.028 * math.pi * 0.5)

    # Колёсные арки Sharan 7M (плавная заводская отбортовка)
    if include_wheel_flare:
        for (y_ax, r_arch) in [(S.Y_FRONT_AXLE, S.ARCH_RADIUS_F), (S.Y_REAR_AXLE, S.ARCH_RADIUS_R)]:
            dist = math.hypot(y - y_ax, z - S.TIRE_RADIUS)
            if r_arch - 0.01 < dist < r_arch + 0.090 and z > S.Z_SILL_BOT - 0.01:
                u_fl = (dist - r_arch) / 0.090
                if 0.0 <= u_fl <= 1.0:
                    x += 0.012 * math.sin((1.0 - u_fl) * math.pi * 0.85)
    return x


def eval_greenhouse_side_x(y, z):
    """Завал стёкол и стоек внутрь (tumblehome) от передней форточки до D-стойки MPV."""
    z_belt = eval_z_belt(y)
    x_belt = eval_x_belt(y)
    x_rail, z_rail, _ = eval_greenhouse_rail(y)
    t = max(0.0, min(1.0, (z - z_belt) / max(z_rail - z_belt, 0.02)))
    bulge = 0.016 * math.sin(t * math.pi)
    return x_belt * (1.0 - t) + x_rail * t + bulge


def eval_front_face_y(x, z):
    """Обтекаемый округлый передок VW Sharan I (1995–1999 Original Shape, фото 01)."""
    u = min(abs(x) / 0.86, 1.0)
    y_plan = S.Y_FRONT_BUMPER - 0.235 * (u ** 2.20)
    if z < 0.44:
        t = (0.44 - z) / 0.26
        y_prof = -0.056 * (t ** 1.65)
    else:
        t = (z - 0.44) / 0.34
        y_prof = -0.105 * (t ** 1.32)
    return y_plan + y_prof


def eval_rear_face_y(x, z):
    """
    Высокая округлая корма минивэна VW Sharan I (7M, фото 09):
    - гладкий выступающий округлый бампер (Z=0.22..0.565);
    - нижняя часть 5-й двери + сплошная горизонтальная бленда фонарей (Z=0.565..1.10);
    - высокое слегка наклонное заднее окно до крыши Y=-2.06 на Z=1.70!
    """
    u = min(abs(x) / 0.84, 1.0)
    y_plan = S.Y_REAR_BUMPER + 0.175 * (u ** 2.25)
    if z < 0.44:
        t = (0.44 - z) / 0.24
        y_prof = 0.058 * (t ** 1.65)
    elif z <= 1.10:
        t = (z - 0.44) / 0.66
        y_prof = 0.082 * (t ** 1.18)
    else:
        # Завал высокого заднего окна минивэна к кромке крыши Y=-2.06 на Z=1.71
        t = min(1.0, (z - 1.10) / (1.710 - 1.10))
        y_prof = 0.082 + 0.158 * (t ** 1.12)
    return y_plan + y_prof


def eval_floorpan_z(x, y):
    """
    Единая математическая поверхность высокого ровного днища MPV Sharan 7M —
    используется одновременно для Underbody_Floorpan и Interior_Floor_Carpet (+32 мм),
    обеспечивая ровный пол для всех 3 рядов сидений и 0 пересечений!
    """
    z = S.Z_FLOOR_BOT
    # Компактный низкий центральный выхлопной канал MPV (пол почти ровный между 2 и 3 рядом!)
    if abs(x) < 0.135:
        t_tun = 1.0 - (abs(x) / 0.135) ** 2.2
        tun_h = 0.088 if y > 0.35 else (0.068 if y > -0.95 else 0.048)
        z += tun_h * t_tun
    # Лёгкий подъём пола над задней подвеской и подвесной запаской (Z = 0.385!)
    if y < -1.05:
        t_r = min(1.0, (-1.05 - y) / 0.40)
        z += 0.165 * (t_r ** 1.2)
    # Подъём пола в ногах спереди к моторному щиту (Y=1.24)
    if y > 0.96:
        t_f = min(1.0, (y - 0.96) / 0.28)
        z += 0.175 * (t_f ** 1.35)
    return z


def eval_tailgate_width_x(z):
    """Полуширина проёма высокой 5-й двери VW Sharan I (7M, фото 09): широкая снизу, сужается к крыше."""
    if z <= 1.08:
        t = max(0.0, min(1.0, (z - 0.56) / 0.52))
        return 0.620 - 0.018 * t
    t = max(0.0, min(1.0, (z - 1.08) / (1.71 - 1.08)))
    return 0.602 - 0.062 * (t ** 1.18)
