# -*- coding: utf-8 -*-
"""
Аналитическая параметрическая поверхность кузова Mercedes-Benz Citaro O 530 (1998 original shape).
Обеспечивает точное сопряжение лобового панорамного перека, скруглённых угловых стоек,
ступенчатой поясной линии окна водителя (-X), диагонального заднего окна (+X),
вырезов под колёсные арки 22.5" и закруглённых скатов крыши.
"""

import math
import specs as S


def eval_front_y(x, z):
    """
    Точная продольная координата Y наружной поверхности передней маски и лобового проёма O 530 (1998).
    Лёгкий сферический выгиб в плане (коронка +42 мм по центру) и плавный наклон лобового назад выше Z=1.18 м.
    """
    ax = min(abs(x), S.HALF_W)
    # Плавная коронка в плане + закругление передних углов при |x| > 1.06
    u = ax / S.HALF_W
    crown = 0.042 * (1.0 - (u * 0.92) ** 2)
    corner_drop = 0.0
    if ax > 1.05:
        t = min(1.0, (ax - 1.05) / (S.HALF_W - 1.05))
        corner_drop = 0.145 * (1.0 - math.sqrt(max(0.0, 1.0 - t * t)))

    # Профиль по высоте Z:
    # 0.265..1.185 — почти вертикальный передок с лёгким уступом над бампером
    # 1.185..2.660 — панорамный лобовой проём (наклон назад ~150 мм)
    # 2.660..2.860 — плавный переход в закруглённую лобовую шапку крыши
    if z <= S.Z_BUMPER_TOP:
        y_prof = S.Y_FRONT - 0.032
    elif z <= S.Z_WS_BOT:
        t = (z - S.Z_BUMPER_TOP) / (S.Z_WS_BOT - S.Z_BUMPER_TOP)
        y_prof = (S.Y_FRONT - 0.038) - 0.025 * t
    elif z <= S.Z_FRIEZE_TOP:
        t = (z - S.Z_WS_BOT) / (S.Z_FRIEZE_TOP - S.Z_WS_BOT)
        y_prof = (S.Y_FRONT - 0.063) - 0.145 * t
    else:
        t = min(1.0, (z - S.Z_FRIEZE_TOP) / max(0.01, S.Z_ROOF_PEAK - S.Z_FRIEZE_TOP))
        y_prof = (S.Y_FRONT - 0.208) - 0.260 * (t ** 1.55)

    return y_prof + crown - corner_drop


def eval_rear_y(x, z):
    """Наружная координата Y вертикальной кормы O 530 (1998) со скруглёнными угловыми стойками."""
    ax = min(abs(x), S.HALF_W)
    u = ax / S.HALF_W
    crown = 0.018 * (1.0 - u * u)
    corner_pull = 0.0
    if ax > 1.10:
        t = min(1.0, (ax - 1.10) / (S.HALF_W - 1.10))
        corner_pull = 0.105 * (1.0 - math.sqrt(max(0.0, 1.0 - t * t)))

    if z <= S.Z_FRIEZE_TOP:
        y_prof = S.Y_REAR + 0.020
    else:
        t = min(1.0, (z - S.Z_FRIEZE_TOP) / max(0.01, S.Z_ROOF_PEAK - S.Z_FRIEZE_TOP))
        y_prof = (S.Y_REAR + 0.020) + 0.140 * (t ** 1.6)

    return y_prof - crown + corner_pull


def eval_side_x(z):
    """Половина ширины кузова на высоте Z (вертикальные борта до Z=2.66, закруглённый скат крыши выше)."""
    if z <= S.Z_FRIEZE_TOP:
        # Едва заметная лёгкая бочкообразность борта (4 мм) для красивых студийных бликов
        t = max(0.0, min(1.0, (z - S.Z_SKIRT_BOT) / (S.Z_FRIEZE_TOP - S.Z_SKIRT_BOT)))
        return S.HALF_W - 0.005 * ((2.0 * t - 1.0) ** 2)
    t = min(1.0, (z - S.Z_FRIEZE_TOP) / max(0.01, S.Z_ROOF_PEAK - S.Z_FRIEZE_TOP))
    return S.HALF_W - 0.210 * (1.0 - math.sqrt(max(0.0, 1.0 - t * t)))


def eval_roof_z(x):
    """Высота слегка выпуклой крыши автобуса на координате X."""
    ax = min(abs(x), S.HALF_W)
    if ax <= 1.065:
        u = ax / 1.065
        return S.Z_ROOF_PEAK - 0.042 * (u * u)
    t = min(1.0, (ax - 1.065) / (S.HALF_W - 1.065))
    return S.Z_ROOF_PEAK - 0.042 - 0.158 * (1.0 - math.sqrt(max(0.0, 1.0 - t * t)))


def eval_left_belt_z(y):
    """
    Культовая ступенчатая поясная линия левого борта (-X) Citaro O 530 (1998):
    - Окно водителя (y > +4.35): низкая линия Z = 0.840 м;
    - Фирменный диагональный подъём (+4.35 -> +3.95): плавный скачок вверх до Z = 1.060 м;
    - Пассажирские панорамные окна (+3.95 -> -4.25): ровная линия Z = 1.060 м;
    - Задний моторный отсек/радиатор (-4.25 -> -4.55 -> -5.85): подъём до Z = 1.380 м.
    """
    if y >= 4.35:
        return S.Z_DRIVER_BELT
    if y >= 3.95:
        t = (4.35 - y) / (4.35 - 3.95)
        return S.Z_DRIVER_BELT + (S.Z_BELT - S.Z_DRIVER_BELT) * t
    if y >= -4.25:
        return S.Z_BELT
    if y >= -4.55:
        t = (-4.25 - y) / (-4.25 - (-4.55))
        return S.Z_BELT + (1.380 - S.Z_BELT) * t
    return 1.380


def eval_right_rear_belt_z(y):
    """Фирменная диагональная нижняя кромка заднего правого окна позади 3-й двери (фото 01!)."""
    if y >= -4.72:
        return 1.120
    if y <= -5.78:
        return 1.560
    t = (-4.72 - y) / (-4.72 - (-5.78))
    return 1.120 + (1.560 - 1.120) * t


def wheel_arch_top_z(y, y_axle, r_arch):
    """Возвращает верхнюю границу Z полукруглого выреза колёсной арки на координате y (или None вне арки)."""
    dy = abs(y - y_axle)
    if dy >= r_arch:
        return None
    return S.TIRE_RADIUS + math.sqrt(max(0.0, r_arch * r_arch - dy * dy))
