# -*- coding: utf-8 -*-
"""
Аналитическая параметрическая поверхность кузова 12-метрового пригородного автобуса
Setra S 315 NF (1996, MultiClass 300, 2-дверный Überlandbus).

Ключевые фирменные черты геометрии Setra MultiClass 300:
- Строгий угловато-элегантный передок с аккуратным радиусом передних углов (11 см),
  минимальной коронкой (+24 мм) и огромным почти вертикальным панорамным лобовым проёмом;
- Низкая ровная подоконная линия (Z = 0.975 м) в передней/средней низкопольной части
  и плавный фирменный подъём на задний подиум (Z = 1.250 м) над задней осью и OM 457 hLA;
- Характерный для Setra 300-й серии слегка скошенный верхний карниз крыши;
- Точные полукруглые вырезы колёсных арок под 22.5" автобусные шины 295/80 R22.5 (Ø 1.04 м!).
"""

import math
import specs as S


def eval_front_y(x, z):
    """
    Точная продольная координата Y наружной поверхности передней маски и лобового проёма Setra S 315 NF.
    Строгий благородный передок MultiClass 300: лёгкая коронка +24 мм, аккуратный радиус углов
    и ровный фирменный наклон лобового проёма назад (~115 мм от низа стекла к верху).
    """
    ax = min(abs(x), S.HALF_W)
    u = ax / S.HALF_W
    crown = 0.024 * (1.0 - (u * 0.90) ** 2)
    corner_drop = 0.0
    if ax > 1.09:
        t = min(1.0, (ax - 1.09) / (S.HALF_W - 1.09))
        corner_drop = 0.112 * (1.0 - math.sqrt(max(0.0, 1.0 - t * t)))

    if z <= S.Z_BUMPER_TOP:
        y_prof = S.Y_FRONT - 0.020
    elif z <= S.Z_WS_BOT:
        t = (z - S.Z_BUMPER_TOP) / (S.Z_WS_BOT - S.Z_BUMPER_TOP)
        y_prof = (S.Y_FRONT - 0.026) - 0.020 * t
    elif z <= S.Z_FRIEZE_TOP:
        t = (z - S.Z_WS_BOT) / (S.Z_FRIEZE_TOP - S.Z_WS_BOT)
        y_prof = (S.Y_FRONT - 0.046) - 0.115 * t
    else:
        t = min(1.0, (z - S.Z_FRIEZE_TOP) / max(0.01, S.Z_ROOF_PEAK - S.Z_FRIEZE_TOP))
        y_prof = (S.Y_FRONT - 0.161) - 0.220 * (t ** 1.45)

    return y_prof + crown - corner_drop


def eval_rear_y(x, z):
    """Наружная координата Y прямой кормы Setra S 315 NF со строгим скосом крыши."""
    ax = min(abs(x), S.HALF_W)
    u = ax / S.HALF_W
    crown = 0.014 * (1.0 - u * u)
    corner_pull = 0.0
    if ax > 1.12:
        t = min(1.0, (ax - 1.12) / (S.HALF_W - 1.12))
        corner_pull = 0.090 * (1.0 - math.sqrt(max(0.0, 1.0 - t * t)))

    if z <= S.Z_FRIEZE_TOP:
        y_prof = S.Y_REAR + 0.016
    else:
        t = min(1.0, (z - S.Z_FRIEZE_TOP) / max(0.01, S.Z_ROOF_PEAK - S.Z_FRIEZE_TOP))
        y_prof = (S.Y_REAR + 0.016) + 0.145 * (t ** 1.50)

    return y_prof - crown + corner_pull


def eval_side_x(z):
    """Половина ширины кузова на высоте Z (вертикальные борта + фирменный скошенный карниз крыши Setra 300!)."""
    if z <= S.Z_FRIEZE_TOP:
        t = max(0.0, min(1.0, (z - S.Z_SKIRT_BOT) / (S.Z_FRIEZE_TOP - S.Z_SKIRT_BOT)))
        return S.HALF_W - 0.004 * ((2.0 * t - 1.0) ** 2)
    t = min(1.0, (z - S.Z_FRIEZE_TOP) / max(0.01, S.Z_ROOF_PEAK - S.Z_FRIEZE_TOP))
    # Строгий чуть скошенный верхний карниз Setra MultiClass 300 (внутрь на 175 мм)
    return S.HALF_W - 0.175 * (t ** 1.28)


def eval_roof_z(x):
    """Высота крыши Setra S 315 NF на координате X (плоский верх + скошенные бортовые карнизы)."""
    ax = min(abs(x), S.HALF_W)
    if ax <= 1.075:
        u = ax / 1.075
        return S.Z_ROOF_PEAK - 0.028 * (u * u)
    t = min(1.0, (ax - 1.075) / (S.HALF_W - 1.075))
    return S.Z_ROOF_PEAK - 0.028 - 0.192 * (t ** 1.35)


def eval_belt_z(y):
    """
    Фирменная ступенчатая поясная линия Setra S 315 NF (одинаково выразительная по обоим бортам!):
    - Передняя и средняя низкопольная часть (y >= -1.55): очень глубокие окна (Z = 0.975 м);
    - Плавный подъём на задний пригородный подиум (-1.55 -> -2.15): до Z = 1.250 м;
    - Над задним колесом и в заднем свесе (y <= -2.15): Z = 1.250 м до самой кормы!
    """
    if y >= S.Y_BELT_STEP_F:
        return S.Z_BELT_LOW
    if y <= S.Y_BELT_STEP_R:
        return S.Z_BELT_HIGH
    t = (S.Y_BELT_STEP_F - y) / (S.Y_BELT_STEP_F - S.Y_BELT_STEP_R)
    # Гладкий S-профиль подъёма подоконной линии
    s = t * t * (3.0 - 2.0 * t)
    return S.Z_BELT_LOW + (S.Z_BELT_HIGH - S.Z_BELT_LOW) * s


def eval_floor_z(y):
    """
    Уровень внутреннего пола пригородного автобуса Setra S 315 NF:
    - Низкий пол Z = 0.340 м от переда до Y = -1.50 м (перед задней осью);
    - Плавный пандус/подъём от Y = -1.50 до Y = -2.35 до уровня Z = 0.680 м;
    - Подиум над портальным мостом и задний моторный подиум (Y < -4.25 -> Z = 0.960 м).
    """
    if y >= -1.50:
        return S.Z_FLOOR
    if y >= -2.35:
        t = (-1.50 - y) / (-1.50 - (-2.35))
        return S.Z_FLOOR + (S.Z_PODIUM_REAR - S.Z_FLOOR) * t
    if y >= -4.25:
        return S.Z_PODIUM_REAR
    if y >= -4.60:
        t = (-4.25 - y) / (-4.25 - (-4.60))
        return S.Z_PODIUM_REAR + (S.Z_REAR_DECK - S.Z_PODIUM_REAR) * t
    return S.Z_REAR_DECK


def wheel_arch_top_z(y, y_axle, r_arch):
    """Возвращает верхнюю границу Z полукруглого выреза колёсной арки на координате y (или None вне арки)."""
    dy = abs(y - y_axle)
    if dy >= r_arch:
        return None
    return S.TIRE_RADIUS + math.sqrt(max(0.0, r_arch * r_arch - dy * dy))
