# -*- coding: utf-8 -*-
"""
Детализированные внутренние дверные карты (Door Cards) высокой кабины Mercedes-Benz Actros MP1 (1996):
- формованная 2-цветная обивка двери (антрацит + серый пластик + тканевая вставка Actros);
- эргономичная наклонная ручка-подлокотник с клавишами стеклоподъёмников и электрозеркал;
- внутренняя ручка открывания двери, большой нижний карман, решётка динамика и красный фонарь на торце!
"""

import math
import specs as S
from geom_utils import (
    get_or_create_collection, make_box, make_cylinder, make_tube_along_points,
)


def _loc(world_pt, origin):
    return (world_pt[0] - origin[0], world_pt[1] - origin[1], world_pt[2] - origin[2])


def _build_single_door_card(side, door_piv, col):
    """Строит внутреннюю дверную карту, жёстко состыкованную с дверью (Door_FL / Door_FR)."""
    tag = "FL" if side < 0 else "FR"
    O = S.PIVOT_DOOR_FL if side < 0 else S.PIVOT_DOOR_FR
    xin = side * 1.148  # внутренняя поверхность карты (внутрь от внешней обшивки 1.195!)

    # 1. Основная формованная панель обивки двери (Z = 1.32..2.12, Y = 1.48..2.48)
    make_box(f"DoorCard_{tag}_MainPanel", size=(0.048, 1.00, 0.78),
             location=_loc((xin, 1.98, 1.72), O), bevel=0.014,
             mat_name="interior_grey_plastic", col=col, parent=door_piv)
    # Верхний тёмный мягкий валик-подоконник
    make_box(f"DoorCard_{tag}_UpperBolster", size=(0.062, 0.98, 0.11),
             location=_loc((xin - side * 0.008, 1.98, 2.09), O), bevel=0.016,
             mat_name="interior_dash_dark", col=col, parent=door_piv)
    # Тканевая декоративная вставка в средней зоне карты
    make_box(f"DoorCard_{tag}_FabricInsert", size=(0.018, 0.78, 0.24),
             location=_loc((xin - side * 0.022, 1.96, 1.88), O), bevel=0.008,
             mat_name="seat_center_fabric", col=col, parent=door_piv)

    # 2. Эргономичный подлокотник и прочная грузовая ручка закрывания двери
    make_box(f"DoorCard_{tag}_Armrest", size=(0.095, 0.54, 0.075),
             location=_loc((xin - side * 0.046, 1.90, 1.76), O), bevel=0.016,
             mat_name="interior_dash_dark", col=col, parent=door_piv)
    # Вертикально-наклонный поручень закрывания в передней части карты
    grab_pts = [
        _loc((xin - side * 0.02, 2.18, 1.76), O),
        _loc((xin - side * 0.085, 2.22, 1.82), O),
        _loc((xin - side * 0.085, 2.34, 1.98), O),
        _loc((xin - side * 0.02, 2.36, 2.02), O),
    ]
    make_tube_along_points(f"DoorCard_{tag}_GrabHandle", grab_pts, radius=0.019, segments=10, samples=14,
                           mat_name="interior_dash_dark", col=col, parent=door_piv)

    # 3. Блок кнопок стеклоподъёмников и обогрева зеркал на подлокотнике
    make_box(f"DoorCard_{tag}_SwitchBezel", size=(0.045, 0.14, 0.022),
             location=_loc((xin - side * 0.056, 2.08, 1.80), O), bevel=0.004,
             mat_name="trim_black_matte", col=col, parent=door_piv)
    for k, dy_s in enumerate((-0.035, 0.0, 0.035)):
        make_box(f"DoorCard_{tag}_Switch_{k+1}", size=(0.022, 0.024, 0.018),
                 location=_loc((xin - side * 0.056, 2.08 + dy_s, 1.812), O), bevel=0.002,
                 mat_name="gloss_black", col=col, parent=door_piv)

    # 4. Внутренняя ручка открывания двери (с хромированным рычажком!)
    make_box(f"DoorCard_{tag}_InnerLatchCup", size=(0.032, 0.13, 0.075),
             location=_loc((xin - side * 0.020, 2.26, 1.94), O), bevel=0.006,
             mat_name="trim_black_matte", col=col, parent=door_piv)
    make_box(f"DoorCard_{tag}_InnerLatchLever", size=(0.018, 0.085, 0.028),
             location=_loc((xin - side * 0.034, 2.25, 1.94), O), bevel=0.004,
             mat_name="chrome", col=col, parent=door_piv)

    # 5. Большой нижний вещевой карман карты + круглый динамик 165 мм + красный торцевой катафот!
    make_box(f"DoorCard_{tag}_MapPocket", size=(0.082, 0.62, 0.21),
             location=_loc((xin - side * 0.040, 1.86, 1.48), O), bevel=0.012,
             mat_name="interior_dash_dark", col=col, parent=door_piv)
    make_cylinder(f"DoorCard_{tag}_SpeakerGrille", radius=0.088, depth=0.026, segments=24, axis="X",
                  location=_loc((xin - side * 0.032, 2.34, 1.50), O), bevel=0.004,
                  mat_name="grille_graphite", col=col, parent=door_piv)
    make_box(f"DoorCard_{tag}_WarningLamp", size=(0.028, 0.026, 0.075),
             location=_loc((side * 1.165, 1.45, 1.50), O), bevel=0.004,
             mat_name="door_warning_red", col=col, parent=door_piv)


def build_all_door_cards(body_pivots):
    """Создаёт внутренние дверные карты для обеих дверей кабины Actros MP1."""
    col = get_or_create_collection("09_Interior_DoorCards")
    _build_single_door_card(-1, body_pivots["Door_FL"], col)
    _build_single_door_card( 1, body_pivots["Door_FR"], col)
    return col
