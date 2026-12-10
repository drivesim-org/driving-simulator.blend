# -*- coding: utf-8 -*-
"""
Детализированный медицинский салон (Patientenraum) немецкого Koffer-RTW,
хорошо просматриваемый через широко открытые распашные задние двери:
- Напольная направляющая / погрузочный стол каталки (Tragentisch) из нержавеющей стали;
- Колёсная каталка Ferno с трубчатой X-рамой из нержавейки, 4 колёсиками, откидными
  поручнями, ярко-оранжевым матрасом (#F25514), поднятым изголовьем и 3 ремнями фиксации;
- Кресло сопровождающего медика (Betreuersitz) на правом борту + кресло врача у перегородки;
- Подсвечиваемая левая медицинская шкафная стенка с цветными выдвижными ящиками,
  верхними шкафчиками с прозрачными акриловыми дверцами и медицинскими расходниками;
- Монитор ЭКГ / дефибриллятор (Corpuls) на поворотном кронштейне со светящимся экраном ЭКГ;
- Два высоких белых медицинских кислородных баллона O₂ с редукторами и манометрами;
- Отсос (Accuvac), DIN-розетки газов, красный рюкзак Notfallrucksack;
- Потолочный поручень (Deckenhaltestange) с подвесом и пакетом капельницы (IV bag),
  встроенные потолочные светодиодные панели освещения и синяя травматологическая подсветка.
"""

import math
import bpy
from mathutils import Vector

import specs as S
from geom_utils import (
    get_or_create_collection, make_box, make_cylinder,
    make_tube_along_points, assign_planar_uv,
)


def _build_stretcher_and_rail(col, root_parent):
    """Строит напольный стол каталки (Tragentisch) и колёсную каталку Ferno с оранжевым матрасом."""
    xc = -0.060
    zf = S.Z_BOX_FLOOR_T  # 0.640

    # 1. Напольная направляющая / погрузочный стол каталки (Tragentisch), прикрученный к полу
    z_deck = zf + 0.135  # 0.775
    make_box("StretcherRail_BasePedestal", size=(0.56, 2.26, 0.125),
             location=(xc, -1.52, zf + 0.060), bevel=0.008,
             mat_name="med_cabinet_panel", col=col, parent=root_parent)
    make_box("StretcherRail_TopDeck", size=(0.66, 2.38, 0.022),
             location=(xc, -1.54, z_deck - 0.008), bevel=0.005,
             mat_name="brushed_stainless", col=col, parent=root_parent)
    # Продольные направляющие рельсы колёс каталки + задний въездной скос + жёлтый рычаг фиксации
    for sx, stag in [(-0.275, "L"), (0.275, "R")]:
        make_box(f"StretcherRail_GuideChannel_{stag}", size=(0.048, 2.36, 0.032),
                 location=(xc + sx, -1.54, z_deck + 0.014), bevel=0.004,
                 mat_name="aluminum_trim", col=col, parent=root_parent)
    make_box("StretcherRail_RearRampLip", size=(0.66, 0.085, 0.020),
             location=(xc, -2.755, z_deck - 0.022), rotation=(math.radians(24.0), 0.0, 0.0),
             bevel=0.003, mat_name="brushed_stainless", col=col, parent=root_parent)
    make_box("StretcherRail_FrontLockBlock", size=(0.36, 0.10, 0.075),
             location=(xc, -0.40, z_deck + 0.036), bevel=0.006,
             mat_name="chassis_black", col=col, parent=root_parent)
    make_box("StretcherRail_ReleaseLever", size=(0.14, 0.035, 0.028),
             location=(xc + 0.22, -2.72, z_deck - 0.038), bevel=0.005,
             mat_name="grab_rail_yellow", col=col, parent=root_parent)

    # 2. Колёсная каталка Ferno (стоит колёсами строго на z_deck = 0.775!)
    y_foot = -2.440
    y_head = -0.480
    y_mid  = 0.5 * (y_foot + y_head)  # -1.460
    z_frame = 1.135
    hw_st = 0.275

    # 4 поворотных колеса (R = 0.056 -> центр на z_deck + 0.056 = 0.831) + вилки + нижняя рама
    r_cw = 0.056
    z_cw = z_deck + r_cw - 0.002
    z_low_rail = z_cw + r_cw + 0.015  # 0.900
    wheel_coords = [
        ("FL", xc - 0.23, y_head - 0.16),
        ("FR", xc + 0.23, y_head - 0.16),
        ("RL", xc - 0.23, y_foot + 0.16),
        ("RR", xc + 0.23, y_foot + 0.16),
    ]
    for wtag, wx, wy in wheel_coords:
        make_cylinder(f"Stretcher_WheelTire_{wtag}", radius=r_cw, depth=0.032, segments=18, axis="X",
                      location=(wx, wy, z_cw), bevel=0.004,
                      mat_name="tire_rubber", col=col, parent=root_parent)
        make_cylinder(f"Stretcher_WheelHub_{wtag}", radius=0.028, depth=0.036, segments=14, axis="X",
                      location=(wx, wy, z_cw), mat_name="alloy_silver", col=col, parent=root_parent)
        make_box(f"Stretcher_CasterFork_{wtag}", size=(0.044, 0.046, 0.095),
                 location=(wx, wy, z_cw + 0.042), bevel=0.005,
                 mat_name="brushed_stainless", col=col, parent=root_parent)

    # Нижняя колёсная база + X-образные трубчатые опоры из полированной нержавеющей стали
    for sx, stag in [(-0.23, "L"), (0.23, "R")]:
        make_cylinder(f"Stretcher_LowerRail_{stag}", radius=0.014, depth=1.72, segments=12, axis="Y",
                      location=(xc + sx, y_mid, z_low_rail),
                      mat_name="brushed_stainless", col=col, parent=root_parent)
        # X-ножницы (2 перекрещивающиеся трубы на сторону)
        make_tube_along_points(
            f"Stretcher_XLeg_A_{stag}",
            [Vector((xc + sx, y_foot + 0.20, z_low_rail)), Vector((xc + sx, y_head - 0.26, z_frame))],
            radius=0.015, segments=10, samples=8, mat_name="brushed_stainless", col=col, parent=root_parent
        )
        make_tube_along_points(
            f"Stretcher_XLeg_B_{stag}",
            [Vector((xc + sx, y_head - 0.20, z_low_rail)), Vector((xc + sx, y_foot + 0.26, z_frame))],
            radius=0.015, segments=10, samples=8, mat_name="brushed_stainless", col=col, parent=root_parent
        )
    # Поперечные стяжки X-рамы и газовый амортизатор подъёма
    make_cylinder("Stretcher_XPivot_Crossbar", radius=0.014, depth=0.48, segments=12, axis="X",
                  location=(xc, y_mid, 0.5 * (z_low_rail + z_frame)),
                  mat_name="brushed_stainless", col=col, parent=root_parent)
    for wy, wtag in [(y_foot + 0.16, "R"), (y_head - 0.16, "F")]:
        make_cylinder(f"Stretcher_LowerCross_{wtag}", radius=0.013, depth=0.48, segments=12, axis="X",
                      location=(xc, wy, z_low_rail), mat_name="brushed_stainless", col=col, parent=root_parent)
    make_tube_along_points(
        "Stretcher_LiftCylinder",
        [Vector((xc, y_foot + 0.30, z_low_rail + 0.01)), Vector((xc, y_mid + 0.12, z_frame - 0.01))],
        radius=0.018, segments=12, samples=6, mat_name="trim_black_matte", col=col, parent=root_parent
    )

    # Верхняя основная трубчатая рама каталки (замкнутый контур + выдвижные ручки сзади)
    frame_pts = [
        Vector((xc - hw_st, y_foot, z_frame)),
        Vector((xc + hw_st, y_foot, z_frame)),
        Vector((xc + hw_st, y_head, z_frame)),
        Vector((xc - hw_st, y_head, z_frame)),
    ]
    for i in range(4):
        make_tube_along_points(f"Stretcher_MainFrameTube_{i}", [frame_pts[i], frame_pts[(i + 1) % 4]],
                               radius=0.016, segments=12, samples=6,
                               mat_name="brushed_stainless", col=col, parent=root_parent)
    # Алюминиевое основание под матрасом
    make_box("Stretcher_DeckPlate", size=(0.54, 1.92, 0.018),
             location=(xc, y_mid, z_frame + 0.008), bevel=0.004,
             mat_name="aluminum_trim", col=col, parent=root_parent)
    # Задние телескопические рукоятки с чёрными накладками (хорошо видны сзади!)
    for sx, stag in [(-0.22, "L"), (0.22, "R")]:
        make_cylinder(f"Stretcher_RearHandleRod_{stag}", radius=0.012, depth=0.22, segments=10, axis="Y",
                      location=(xc + sx, y_foot - 0.08, z_frame),
                      mat_name="chrome", col=col, parent=root_parent)
        make_cylinder(f"Stretcher_RearHandleGrip_{stag}", radius=0.017, depth=0.11, segments=12, axis="Y",
                      location=(xc + sx, y_foot - 0.16, z_frame), bevel=0.005,
                      mat_name="rubber_black", col=col, parent=root_parent)

    # Откидные боковые хромированные поручни безопасности каталки (левый и правый)
    for sx, stag in [(-hw_st - 0.006, "L"), (hw_st + 0.006, "R")]:
        rail_pts = [
            Vector((xc + sx, -2.02, z_frame)),
            Vector((xc + sx, -1.96, z_frame + 0.215)),
            Vector((xc + sx, -1.04, z_frame + 0.215)),
            Vector((xc + sx, -0.98, z_frame)),
        ]
        make_tube_along_points(f"Stretcher_SideGuardRail_{stag}", rail_pts, radius=0.011, segments=10, samples=16,
                               mat_name="chrome", col=col, parent=root_parent)
        # Средняя вертикальная стойка поручня + чёрный фиксатор
        make_cylinder(f"Stretcher_SideGuardPost_{stag}", radius=0.009, depth=0.215, segments=10, axis="Z",
                      location=(xc + sx, -1.50, z_frame + 0.107),
                      mat_name="chrome", col=col, parent=root_parent)

    # 3. Ярко-оранжевый матрас Ferno (#F25514) с приподнятой спинкой, подушкой и 3 ремнями!
    # Основная нижняя секция (ноги + таз)
    make_box("Stretcher_Mattress_Main", size=(0.55, 1.32, 0.105),
             location=(xc, -1.74, z_frame + 0.068), bevel=0.032,
             mat_name="stretcher_orange", col=col, parent=root_parent)
    # Приподнятая на +26° головная секция (спинка каталки: +Y вверх!) + опоры под ней
    make_box("Stretcher_Mattress_Backrest", size=(0.54, 0.62, 0.100),
             location=(xc, -0.82, z_frame + 0.195), rotation=(math.radians(26.0), 0.0, 0.0),
             bevel=0.030, mat_name="stretcher_orange", col=col, parent=root_parent)
    for sx, stag in [(-0.18, "L"), (0.18, "R")]:
        make_tube_along_points(
            f"Stretcher_BackrestStrut_{stag}",
            [Vector((xc + sx, -0.62, z_frame + 0.01)), Vector((xc + sx, -0.76, z_frame + 0.22))],
            radius=0.009, segments=8, samples=4, mat_name="chrome", col=col, parent=root_parent
        )
    # Контурный подголовник-подушка (плотно лежит на наклонной спинке!)
    make_box("Stretcher_HeadPillow", size=(0.38, 0.22, 0.075),
             location=(xc, -0.68, z_frame + 0.305), rotation=(math.radians(26.0), 0.0, 0.0),
             bevel=0.028, mat_name="stretcher_orange", col=col, parent=root_parent)

    # 3 ремня фиксации пациента с хромированными замками (плотно охватывают матрас!)
    for idx, (sy, sz, tilt_d) in enumerate([(-2.06, z_frame + 0.075, 0.0),
                                            (-1.46, z_frame + 0.075, 0.0),
                                            (-0.92, z_frame + 0.155, 26.0)]):
        make_box(f"Stretcher_Strap_{idx}", size=(0.572, 0.048, 0.114),
                 location=(xc, sy, sz), rotation=(math.radians(tilt_d), 0.0, 0.0),
                 bevel=0.006, mat_name="stretcher_strap_black", col=col, parent=root_parent)
        make_box(f"Stretcher_Buckle_{idx}", size=(0.068, 0.056, 0.018),
                 location=(xc, sy, sz + 0.058), rotation=(math.radians(tilt_d), 0.0, 0.0),
                 bevel=0.004, mat_name="chrome", col=col, parent=root_parent)


def _build_medical_wall_cabinets_ecg_o2(col, root_parent):
    """Строит левую медицинскую шкафную стенку, кислородные баллоны, ЭКГ-дефибриллятор и отсос."""
    x_wall = -S.X_INT_HALF  # -1.010
    zf = S.Z_BOX_FLOOR_T    # 0.640

    # 1. Каркас нижней секции шкафов вдоль левой стены (Y = -2.18..+0.38, X = -1.01..-0.59, Z = 0.64..1.36)
    make_box("MedCab_Left_LowerCarcass", size=(0.42, 2.56, 0.72),
             location=(x_wall + 0.21, -0.90, zf + 0.36), bevel=0.006,
             mat_name="med_cabinet_panel", col=col, parent=root_parent)
    # Столешница рабочей зоны (Z = 1.36)
    make_box("MedCab_Left_CounterTop", size=(0.44, 2.58, 0.032),
             location=(x_wall + 0.22, -0.90, 1.368), bevel=0.006,
             mat_name="med_counter_top", col=col, parent=root_parent)
    # Цветные выдвижные ящики медикаментов (красный, синий, жёлтый, зелёный) на фасаде (X = -0.585)
    drawer_cols = ["med_drawer_red", "med_drawer_blue", "med_drawer_yellow", "med_drawer_green"]
    for col_i, dy in enumerate([-1.92, -1.36, -0.80, -0.24]):
        for row_i, dz in enumerate([0.82, 1.02, 1.22]):
            dmat = drawer_cols[(col_i + row_i) % len(drawer_cols)]
            make_box(f"MedCab_Drawer_{col_i}_{row_i}", size=(0.024, 0.50, 0.165),
                     location=(x_wall + 0.422, dy, dz), bevel=0.005,
                     mat_name=dmat, col=col, parent=root_parent)
            make_box(f"MedCab_DrawerPull_{col_i}_{row_i}", size=(0.022, 0.14, 0.018),
                     location=(x_wall + 0.438, dy, dz + 0.042), bevel=0.004,
                     mat_name="aluminum_trim", col=col, parent=root_parent)

    # 2. Задняя левая открытая ниша для ДВУХ КИСЛОРОДНЫХ БАЛЛОНОВ O₂ (Y = -2.68..-2.18, видна сразу сзади!)
    make_box("MedCab_O2Bay_Back", size=(0.035, 0.52, 1.32),
             location=(x_wall + 0.018, -2.43, zf + 0.66),
             mat_name="med_cabinet_panel", col=col, parent=root_parent)
    make_box("MedCab_O2Bay_TopShelf", size=(0.42, 0.52, 0.036),
             location=(x_wall + 0.21, -2.43, 1.94), bevel=0.005,
             mat_name="med_cabinet_panel", col=col, parent=root_parent)
    make_box("MedCab_O2Bay_DividerWall", size=(0.42, 0.032, 1.32),
             location=(x_wall + 0.21, -2.18, zf + 0.66), bevel=0.004,
             mat_name="med_cabinet_panel", col=col, parent=root_parent)
    make_box("MedCab_O2Bay_RearLip", size=(0.42, 0.028, 0.14),
             location=(x_wall + 0.21, -2.68, zf + 0.07), bevel=0.004,
             mat_name="aluminum_trim", col=col, parent=root_parent)

    # Два белых европейских медицинских кислородных баллона O₂ (10 л DIN, Ø152 мм, H=0.88 м!)
    for bi, (by, btag) in enumerate([(-2.53, "Rear"), (-2.33, "Front")]):
        bx = x_wall + 0.22
        # Цилиндрический корпус баллона
        make_cylinder(f"OxygenBottle_{btag}_Body", radius=0.074, depth=0.68, segments=22, axis="Z",
                      location=(bx, by, zf + 0.35), mat_name="oxygen_white", col=col, parent=root_parent)
        # Сферическая горловина баллона
        make_cylinder(f"OxygenBottle_{btag}_Shoulder", radius=0.074, r_top=0.026, depth=0.14, segments=22, axis="Z",
                      location=(bx, by, zf + 0.755), mat_name="oxygen_white", col=col, parent=root_parent)
        # Латунный вентиль + редуктор давления с манометром
        make_cylinder(f"OxygenBottle_{btag}_Valve", radius=0.018, depth=0.095, segments=14, axis="Z",
                      location=(bx, by, zf + 0.865), mat_name="brass_valve", col=col, parent=root_parent)
        make_cylinder(f"OxygenBottle_{btag}_Handwheel", radius=0.032, depth=0.016, segments=14, axis="Z",
                      location=(bx, by, zf + 0.915), mat_name="trim_black_matte", col=col, parent=root_parent)
        make_cylinder(f"OxygenBottle_{btag}_Gauge", radius=0.028, depth=0.022, segments=16, axis="Y",
                      location=(bx + 0.042, by - 0.025, zf + 0.865),
                      mat_name="chrome", col=col, parent=root_parent)
        # Чёрные крепёжные ремни баллона к задней стенке отсека
        for sz in (zf + 0.24, zf + 0.56):
            make_box(f"OxygenBottle_{btag}_Strap_{int(sz*100)}", size=(0.24, 0.160, 0.030),
                     location=(bx - 0.06, by, sz), bevel=0.005,
                     mat_name="stretcher_strap_black", col=col, parent=root_parent)

    # 3. Рабочая зона над столешницей (Z = 1.38..1.94): DIN-рейка, газовые розетки, LED-подсветка, отсос и ЭКГ!
    make_box("MedCab_WorkBackSplash", size=(0.030, 2.56, 0.58),
             location=(x_wall + 0.015, -0.90, 1.66),
             mat_name="med_wall_white", col=col, parent=root_parent)
    # Медицинская DIN-рейка (Normschiene) вдоль всей рабочей стены
    make_box("MedCab_Normschiene_Rail", size=(0.026, 2.38, 0.032),
             location=(x_wall + 0.042, -0.90, 1.56), bevel=0.003,
             mat_name="brushed_stainless", col=col, parent=root_parent)
    # Светодиодная лента подсветки рабочей зоны под верхними шкафами
    make_box("MedCab_UnderCabinet_LED", size=(0.042, 2.40, 0.016),
             location=(x_wall + 0.34, -0.90, 1.925),
             mat_name="led_panel_white", col=col, parent=root_parent)
    # Газовые розетки DIN (O2 белый, VAC жёлтый, AIR синий) + 230В
    for oi, (oy, omat) in enumerate([(-1.38, "oxygen_white"), (-1.28, "med_drawer_yellow"), (-1.18, "med_drawer_blue")]):
        make_box(f"MedWall_GasOutlet_{oi}", size=(0.038, 0.072, 0.072),
                 location=(x_wall + 0.042, oy, 1.72), bevel=0.005,
                 mat_name=omat, col=col, parent=root_parent)
    # Аспиратор / медицинский отсос (Accuvac) на DIN-рейке
    make_box("MedEquip_SuctionUnit_Body", size=(0.14, 0.24, 0.22),
             location=(x_wall + 0.12, -0.92, 1.56), bevel=0.014,
             mat_name="med_drawer_blue", col=col, parent=root_parent)
    make_cylinder("MedEquip_SuctionUnit_Jar", radius=0.052, depth=0.19, segments=18, axis="Z",
                  location=(x_wall + 0.14, -0.76, 1.56), mat_name="iv_bag_clear", col=col, parent=root_parent)

    # 4. МОНИТОР ЭКГ / ДЕФИБРИЛЛЯТОР (Corpuls / Lifepak) на поворотном кронштейне, повёрнут к задним дверям!
    # Позиция Y = -1.78, X = -0.72, Z = 1.63 — идеально виден сквозь открытые задние двери!
    ecg_loc = Vector((x_wall + 0.28, -1.80, 1.62))
    ecg_yaw = math.radians(-58.0)  # смотрит в сторону центра салона и заднего проёма!
    # Кронштейн крепления ЭКГ к стене и столешнице (жёсткий контакт!)
    make_box("ECG_MountPost", size=(0.055, 0.055, 0.24),
             location=(ecg_loc.x - 0.04, ecg_loc.y + 0.02, 1.48), bevel=0.005,
             mat_name="forged_steel", col=col, parent=root_parent)
    make_box("ECG_MountArm", size=(0.24, 0.055, 0.048),
             location=(x_wall + 0.14, ecg_loc.y + 0.04, 1.56), bevel=0.005,
             mat_name="forged_steel", col=col, parent=root_parent)
    # Основной корпус дефибриллятора с ручкой и доком электродов
    make_box("ECG_Defib_Housing", size=(0.34, 0.165, 0.275),
             location=ecg_loc, rotation=(0.0, 0.0, ecg_yaw), bevel=0.018,
             mat_name="ecg_housing_grey", col=col, parent=root_parent)
    # Верхняя ручка для переноски + 2 электрода-утюжка (красный и жёлтый)
    make_tube_along_points(
        "ECG_Defib_CarryHandle",
        [ecg_loc + Vector((-0.07, -0.09, 0.13)), ecg_loc + Vector((-0.07, -0.09, 0.19)),
         ecg_loc + Vector(( 0.07,  0.09, 0.19)), ecg_loc + Vector(( 0.07,  0.09, 0.13))],
        radius=0.011, segments=10, samples=10, mat_name="med_drawer_red", col=col, parent=root_parent
    )
    # Светящийся экран ЭКГ (лицевая грань корпуса, направленная в сторону задних дверей!)
    # Вектор локального -Y после поворота вокруг Z на ecg_yaw: (sin(yaw), -cos(yaw), 0)
    fwd_scr = Vector((math.sin(ecg_yaw), -math.cos(ecg_yaw), 0.0))  # (-0.848, -0.530)? Wait:
    # Проверка: вектор (0, -1, 0) при повороте Rz(theta): (x' = -(-1)*sin(theta) = sin(theta), y' = -cos(theta)).
    # Чтобы экран смотрел в (+X, -Y) (направо-назад к проёму!), нужен sin(theta) > 0 -> ecg_yaw = +52°!
    # Отлично, что проверили знак! Пересчитаем с положительным углом +52°!
    ecg_yaw = math.radians(52.0)
    # Обновим поворот корпуса на правильный +52°
    bpy.data.objects["ECG_Defib_Housing"].rotation_euler = (0.0, 0.0, ecg_yaw)
    fwd_scr = Vector((math.sin(ecg_yaw), -math.cos(ecg_yaw), 0.0))  # (+0.788, -0.616, 0) -> прямо к центру и задним дверям!
    scr_obj = make_box("ECG_Defib_Screen", size=(0.275, 0.012, 0.205),
                       location=ecg_loc + fwd_scr * 0.082,
                       rotation=(0.0, 0.0, ecg_yaw), bevel=0.002,
                       mat_name="ecg_screen_tex", col=col, parent=root_parent)
    assign_planar_uv(scr_obj.data, axis="Y", flip_x=False, flip_y=False)
    # Два цветных электрода дефибриллятора сбоку корпуса
    right_vec = Vector((math.cos(ecg_yaw), math.sin(ecg_yaw), 0.0))
    make_box("ECG_Defib_Paddle_Red", size=(0.055, 0.095, 0.115),
             location=ecg_loc + right_vec * 0.165 + Vector((0, 0, 0.04)),
             rotation=(0.0, 0.0, ecg_yaw), bevel=0.012,
             mat_name="med_drawer_red", col=col, parent=root_parent)
    make_box("ECG_Defib_Paddle_Yellow", size=(0.055, 0.095, 0.115),
             location=ecg_loc - right_vec * 0.165 + Vector((0, 0, 0.04)),
             rotation=(0.0, 0.0, ecg_yaw), bevel=0.012,
             mat_name="med_drawer_yellow", col=col, parent=root_parent)

    # 5. Верхние подсвеченные навесные шкафы вдоль левой стены (Z = 1.94..2.55, с прозрачными дверцами!)
    make_box("MedCab_UpperLeft_Back", size=(0.032, 3.04, 0.61),
             location=(x_wall + 0.016, -1.16, 2.245), mat_name="med_wall_white", col=col, parent=root_parent)
    make_box("MedCab_UpperLeft_Bottom", size=(0.38, 3.04, 0.032),
             location=(x_wall + 0.19, -1.16, 1.945), bevel=0.004,
             mat_name="med_cabinet_panel", col=col, parent=root_parent)
    make_box("MedCab_UpperLeft_Top", size=(0.38, 3.04, 0.032),
             location=(x_wall + 0.19, -1.16, 2.535), bevel=0.004,
             mat_name="med_cabinet_panel", col=col, parent=root_parent)
    # 5 вертикальных перегородок верхних шкафов + медицинские коробки внутри + LED-подсветка
    div_ys = [-2.68, -2.06, -1.44, -0.82, -0.20, 0.36]
    for di, dy in enumerate(div_ys):
        make_box(f"MedCab_UpperLeft_Div_{di}", size=(0.38, 0.026, 0.60),
                 location=(x_wall + 0.19, dy, 2.245), mat_name="med_cabinet_panel", col=col, parent=root_parent)
    # Содержимое полок (медицинские боксы, флаконы физраствора, перевязочные наборы)
    box_mats = ["med_drawer_blue", "oxygen_white", "med_drawer_red", "med_drawer_green", "med_drawer_yellow"]
    for bi in range(5):
        yc = 0.5 * (div_ys[bi] + div_ys[bi + 1])
        make_box(f"MedCab_UpperLeft_ShelfLED_{bi}", size=(0.024, 0.52, 0.014),
                 location=(x_wall + 0.32, yc, 2.515), mat_name="led_panel_white", col=col, parent=root_parent)
        # 2-3 цветных медицинских контейнера, плотно стоящих на полке Z=1.961
        for si, dy_off in enumerate([-0.16, 0.0, 0.16]):
            bh = 0.22 + (si % 2) * 0.06
            make_box(f"MedCab_SupplyBox_{bi}_{si}", size=(0.22, 0.13, bh),
                     location=(x_wall + 0.16, yc + dy_off, 1.958 + bh * 0.5), bevel=0.008,
                     mat_name=box_mats[(bi + si) % len(box_mats)], col=col, parent=root_parent)
        # Раздвижная прозрачная акриловая дверца с алюминиевой ручкой
        make_box(f"MedCab_UpperLeft_AcrylicDoor_{bi}", size=(0.012, 0.59, 0.54),
                 location=(x_wall + 0.372, yc, 2.24), bevel=0.002,
                 mat_name="med_cabinet_door_acrylic", col=col, parent=root_parent)
        make_box(f"MedCab_UpperLeft_DoorHandle_{bi}", size=(0.020, 0.022, 0.14),
                 location=(x_wall + 0.386, yc + 0.22, 2.20), bevel=0.004,
                 mat_name="aluminum_trim", col=col, parent=root_parent)


def _build_medic_seats_and_right_equip(col, root_parent):
    """Строит кресло сопровождающего медика (правый борт), кресло врача у перегородки, правые шкафы и рюкзак."""
    zf = S.Z_BOX_FLOOR_T
    x_r = S.X_INT_HALF  # +1.010

    # 1. КРЕСЛО СОПРОВОЖДАЮЩЕГО МЕДИКА (Betreuersitz) на правом борту (X = +0.62, Y = -1.66)
    # Развёрнуто под 32° к пациенту — отлично видны спинка, подголовник, красный ремень и подлокотник!
    ms_x, ms_y = 0.62, -1.66
    ms_yaw = math.radians(32.0)
    # Проверим поворот локального +Y (0, 1, 0) вокруг Z на +66°: (-sin 66°, cos 66°) = (-0.914, +0.407) -> прямо к пациенту!
    make_cylinder("MedicSeat_Pedestal", radius=0.125, depth=0.30, segments=20, axis="Z",
                  location=(ms_x, ms_y, zf + 0.145), mat_name="chassis_black", col=col, parent=root_parent)
    make_cylinder("MedicSeat_FloorFlange", radius=0.175, depth=0.022, segments=22, axis="Z",
                  location=(ms_x, ms_y, zf + 0.010), mat_name="forged_steel", col=col, parent=root_parent)
    # Подушка сиденья
    make_box("MedicSeat_Cushion", size=(0.45, 0.44, 0.105),
             location=(ms_x, ms_y, zf + 0.345), rotation=(0.0, 0.0, ms_yaw), bevel=0.030,
             mat_name="medic_seat_grey", col=col, parent=root_parent)
    # Оранжевая центральная вставка сиденья (фирменная медико-спасательная отделка!)
    make_box("MedicSeat_CushionInsert", size=(0.28, 0.34, 0.024),
             location=(ms_x, ms_y, zf + 0.392), rotation=(0.0, 0.0, ms_yaw), bevel=0.008,
             mat_name="stretcher_orange", col=col, parent=root_parent)
    # Спинка смещена назад по локальному -Y (вектор (+sin 66°, -cos 66°) = (+0.914, -0.407))
    back_dir = Vector((math.sin(ms_yaw), -math.cos(ms_yaw), 0.0))
    back_pos = Vector((ms_x, ms_y, zf + 0.695)) + back_dir * 0.205
    make_box("MedicSeat_Backrest", size=(0.44, 0.105, 0.64),
             location=back_pos, rotation=(0.0, 0.0, ms_yaw), bevel=0.032,
             mat_name="medic_seat_grey", col=col, parent=root_parent)
    make_box("MedicSeat_Headrest", size=(0.24, 0.095, 0.175),
             location=back_pos + Vector((0, 0, 0.42)), rotation=(0.0, 0.0, ms_yaw), bevel=0.028,
             mat_name="stretcher_orange", col=col, parent=root_parent)
    for sx_off, ptag in [(-0.07, "L"), (0.07, "R")]:
        side_v = Vector((math.cos(ms_yaw), math.sin(ms_yaw), 0.0))
        make_cylinder(f"MedicSeat_HRPost_{ptag}", radius=0.008, depth=0.14, segments=10, axis="Z",
                      location=back_pos + side_v * sx_off + Vector((0, 0, 0.33)),
                      mat_name="chrome", col=col, parent=root_parent)
    # Красный 3-точечный ремень безопасности медика поверх спинки
    side_v = Vector((math.cos(ms_yaw), math.sin(ms_yaw), 0.0))
    make_tube_along_points(
        "MedicSeat_RedSeatbelt",
        [back_pos + side_v * 0.15 - back_dir * 0.052 + Vector((0, 0, 0.27)),
         back_pos - side_v * 0.14 - back_dir * 0.056 + Vector((0, 0, -0.25))],
        radius=0.015, segments=8, samples=6, mat_name="seat_belt_red", col=col, parent=root_parent
    )

    # 2. Кресло врача у передней перегородки (Notarztsitz, X = -0.06, Y = +0.16, лицом назад к пациенту!)
    ds_x, ds_y = -0.06, 0.15
    make_box("DoctorSeat_Pedestal", size=(0.38, 0.36, 0.29),
             location=(ds_x, ds_y, zf + 0.145), bevel=0.010,
             mat_name="chassis_black", col=col, parent=root_parent)
    make_box("DoctorSeat_Cushion", size=(0.45, 0.43, 0.10),
             location=(ds_x, ds_y - 0.03, zf + 0.34), bevel=0.028,
             mat_name="medic_seat_grey", col=col, parent=root_parent)
    make_box("DoctorSeat_Backrest", size=(0.44, 0.10, 0.62),
             location=(ds_x, ds_y + 0.165, zf + 0.68), bevel=0.030,
             mat_name="medic_seat_grey", col=col, parent=root_parent)
    make_box("DoctorSeat_Headrest", size=(0.24, 0.09, 0.17),
             location=(ds_x, ds_y + 0.165, zf + 1.07), bevel=0.025,
             mat_name="stretcher_orange", col=col, parent=root_parent)
    for sx_off, ptag in [(-0.065, "L"), (0.065, "R")]:
        make_cylinder(f"DoctorSeat_HRPost_{ptag}", radius=0.008, depth=0.14, segments=10, axis="Z",
                      location=(ds_x + sx_off, ds_y + 0.165, zf + 0.99),
                      mat_name="chrome", col=col, parent=root_parent)

    # 3. Задний правый стеллаж + красный рюкзак Notfallrucksack (утоплен за правую стойку проёма!)
    make_box("MedCab_RightRear_Carcass", size=(0.28, 0.56, 1.32),
             location=(x_r - 0.14, -2.44, zf + 0.66), bevel=0.006,
             mat_name="med_cabinet_panel", col=col, parent=root_parent)
    # Полка и красный спасательный рюкзак Notfallrucksack со светоотражающей полосой!
    make_box("MedCab_RightRear_Shelf", size=(0.29, 0.54, 0.028),
             location=(x_r - 0.145, -2.44, zf + 0.22), bevel=0.004,
             mat_name="aluminum_trim", col=col, parent=root_parent)
    make_box("MedEquip_JumpKit_Backpack", size=(0.21, 0.36, 0.48),
             location=(x_r - 0.16, -2.44, zf + 0.475), bevel=0.038,
             mat_name="jumpkit_red", col=col, parent=root_parent)
    make_box("MedEquip_JumpKit_ReflectStripe", size=(0.22, 0.37, 0.055),
             location=(x_r - 0.16, -2.44, zf + 0.52), bevel=0.006,
             mat_name="reflective_silver", col=col, parent=root_parent)
    # Жёлтый контейнер для утилизации игл (Abwurfbehälter) и диспенсер перчаток на правой стене
    make_cylinder("MedEquip_SharpsContainer", radius=0.065, depth=0.22, segments=16, axis="Z",
                  location=(x_r - 0.10, -0.96, 1.48), mat_name="med_drawer_yellow", col=col, parent=root_parent)
    make_box("MedEquip_SharpsMount", size=(0.08, 0.08, 0.045),
             location=(x_r - 0.04, -0.96, 1.45), mat_name="aluminum_trim", col=col, parent=root_parent)
    make_box("MedEquip_GloveDispenser", size=(0.11, 0.26, 0.34),
             location=(x_r - 0.055, -0.78, 1.68), bevel=0.008,
             mat_name="med_cabinet_panel", col=col, parent=root_parent)

    # Верхние навесные шкафчики на правом борту (позади боковой двери: Y = -2.68..-0.66, Z = 2.02..2.55)
    make_box("MedCab_UpperRight_Box", size=(0.28, 2.02, 0.53),
             location=(x_r - 0.14, -1.67, 2.285), bevel=0.006,
             mat_name="med_cabinet_panel", col=col, parent=root_parent)
    for ri, ry in enumerate([-2.32, -1.67, -1.02]):
        make_box(f"MedCab_UpperRight_Acrylic_{ri}", size=(0.014, 0.58, 0.44),
                 location=(x_r - 0.282, ry, 2.28), bevel=0.002,
                 mat_name="med_cabinet_door_acrylic", col=col, parent=root_parent)
    make_box("MedCab_UpperRight_BlueTraumaLED", size=(0.025, 1.96, 0.016),
             location=(x_r - 0.26, -1.67, 2.015), mat_name="led_strip_blue", col=col, parent=root_parent)


def _build_ceiling_grab_rail_and_leds(col, root_parent):
    """Строит потолочный поручень (Deckenhaltestange), подвесы капельницы и LED-панели освещения."""
    zc = S.Z_BOX_CEIL  # 2.550

    # 1. Продольный потолочный поручень безопасности (жёлто-нержавеющий) на 5 стойках к потолку
    rx = 0.08
    z_rail = zc - 0.135  # 2.415
    make_cylinder("Ceiling_GrabRail_MainBar", radius=0.016, depth=2.82, segments=14, axis="Y",
                  location=(rx, -1.20, z_rail), mat_name="grab_rail_yellow", col=col, parent=root_parent)
    for si, sy in enumerate([-2.54, -1.88, -1.20, -0.52, 0.14]):
        make_cylinder(f"Ceiling_GrabRail_Stanchion_{si}", radius=0.013, depth=0.145, segments=12, axis="Z",
                      location=(rx, sy, zc - 0.068), mat_name="brushed_stainless", col=col, parent=root_parent)
        make_cylinder(f"Ceiling_GrabRail_Flange_{si}", radius=0.036, depth=0.014, segments=14, axis="Z",
                      location=(rx, sy, zc - 0.005), mat_name="brushed_stainless", col=col, parent=root_parent)

    # Крючки капельницы (Infusionshalter) на потолочном поручне + висящий пакет физраствора (IV Bag)
    for hi, hy in enumerate([-1.46, -1.04]):
        make_cylinder(f"Ceiling_IVHook_Collar_{hi}", radius=0.022, depth=0.036, segments=12, axis="Y",
                      location=(rx, hy, z_rail), mat_name="brushed_stainless", col=col, parent=root_parent)
        make_cylinder(f"Ceiling_IVHook_Stem_{hi}", radius=0.006, depth=0.14, segments=10, axis="Z",
                      location=(rx, hy, z_rail - 0.075), mat_name="chrome", col=col, parent=root_parent)
    # Прозрачный пакет капельницы (висит прямо на переднем крючке Y = -1.46, 0 мм зазора!)
    make_box("MedEquip_IVBag_Saline", size=(0.042, 0.115, 0.185),
             location=(rx, -1.46, z_rail - 0.225), bevel=0.016,
             mat_name="iv_bag_clear", col=col, parent=root_parent)
    make_cylinder("MedEquip_IVBag_DripChamber", radius=0.011, depth=0.065, segments=10, axis="Z",
                  location=(rx, -1.46, z_rail - 0.340), mat_name="iv_bag_clear", col=col, parent=root_parent)

    # 2. 4 встроенные потолочные светодиодные панели клинического освещения (Deckenleuchten)
    led_positions = [
        ("RL", -0.34, -2.02),
        ("RR",  0.42, -2.02),
        ("FL", -0.34, -0.78),
        ("FR",  0.42, -0.78),
    ]
    for ltag, lx, ly in led_positions:
        make_box(f"Ceiling_LED_Frame_{ltag}", size=(0.24, 0.72, 0.022),
                 location=(lx, ly, zc - 0.008), bevel=0.004,
                 mat_name="aluminum_trim", col=col, parent=root_parent)
        make_box(f"Ceiling_LED_Diffuser_{ltag}", size=(0.19, 0.66, 0.014),
                 location=(lx, ly, zc - 0.016), bevel=0.002,
                 mat_name="led_panel_white", col=col, parent=root_parent)

    # Потолочный дефлектор кондиционера салона (связан с крышным блоком AC)
    make_box("Ceiling_AC_DiffuserBox", size=(0.48, 0.56, 0.042),
             location=(0.04, -1.10, zc - 0.018), bevel=0.010,
             mat_name="med_cabinet_panel", col=col, parent=root_parent)


def build_patient_interior(root_parent):
    """Собирает полный интерьер медицинского отсека (Patientenraum)."""
    col = get_or_create_collection("04_Patient_Compartment")
    _build_stretcher_and_rail(col, root_parent)
    _build_medical_wall_cabinets_ecg_o2(col, root_parent)
    _build_medic_seats_and_right_equip(col, root_parent)
    _build_ceiling_grab_rail_and_leds(col, root_parent)
