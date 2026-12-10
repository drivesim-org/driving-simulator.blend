# -*- coding: utf-8 -*-
"""
Модуль ходовой части и 28.75-метрового низкопольного днища DUEWAG NGT 6C (1996):
- 28.75-метровая стальная пространственная ферма днища (секции A, B, C) с 2 опорно-поворотными
  шарнирами сочленений AB/BC, подвагонными ресиверами, АКБ и скрытыми сцепками Scharfenberg;
- 3 тележки на стандартной европейской колее 1435 мм (6 осей / 12 стальных колёс Bochum 54 Ø660 мм):
  1. Передняя ведущая моторная тележка A (Y = +10.20 м): Н-рама, 4 колеса с ребордами и тормозными дисками,
     первичные шевронные рессоры, 4 винтовые пружины, гидроамортизаторы, 2 электромагнитных рельсовых тормоза,
     песочницы и путеочиститель;
  2. Средняя безбалочная низкопольная тележка EEF (Einzelrad-Einzelfahrwerk, Y = 0.00 м):
     БЕЗ сквозных осей, опущенная П-образная портальная рама под низким полом Z=0.35 м,
     4 независимых ступичных колеса Ø660 мм с наружными дисковыми тормозами и 2 магниторельсовыми тормозами;
  3. Задняя ведущая моторная тележка C (Y = -10.20 м): зеркальная передней моторной тележке A.
- Все 12 колёс привязаны к спин-пивотам для вращения драйвером wheel_spin_deg,
  а моторные тележки A и C имеют пивоты поворота на кривой (steer_angle_deg)!
"""

import math
import bpy
import bmesh
from mathutils import Vector

import specs as S
from geom_utils import (
    get_or_create_collection, make_empty, make_box, make_cylinder,
    make_hollow_cylinder, make_tube_along_points, make_coil_spring,
    create_mesh_object, assign_planar_uv,
)


def _make_tram_wheel_bochum54(name, side_sign, col, parent):
    """Создаёт аутентичное трамвайное упругое колесо Bochum 54 (Ø660 мм) с профилированным
    стальным бандажом, внутренней ребордой, резиновыми демпферными вкладышами и тормозным диском!
    Локальный центр колеса — (0, 0, 0), ось вращения — X!
    """
    bm = bmesh.new()
    # Точный осесимметричный профиль колеса трамвая (x вдоль оси, r радиус):
    # Внутренняя сторона к центру колеи имеет реборду (side_sign определяет, где "внутрь"!).
    # side_sign = +1 (правое колесо): -X внутрь, +X наружу.
    in_s = -side_sign
    hw = S.WHEEL_WIDTH * 0.5  # 0.065 м
    R = S.WHEEL_RADIUS        # 0.330 м
    Rf = S.FLANGE_RADIUS      # 0.346 м
    profile = [
        (in_s * (hw + 0.004), 0.115),
        (in_s * (hw + 0.004), 0.275),
        (in_s * (hw + 0.002), Rf - 0.005),
        (in_s * (hw - 0.012), Rf),
        (in_s * (hw - 0.024), R + 0.003),
        (in_s * (-hw + 0.006), R - 0.002),
        (in_s * (-hw),         R - 0.012),
        (in_s * (-hw),         0.268),
        (in_s * (-hw + 0.016), 0.258),
        (in_s * (-hw + 0.016), 0.115),
    ]
    n_seg = 36
    rings = []
    for k in range(n_seg):
        a = 2.0 * math.pi * k / n_seg
        ca, sa = math.cos(a), math.sin(a)
        ring = [bm.verts.new((px, pr * ca, pr * sa)) for (px, pr) in profile]
        rings.append(ring)
    np = len(profile)
    for k in range(n_seg):
        k2 = (k + 1) % n_seg
        for p in range(np):
            p2 = (p + 1) % np
            bm.faces.new((rings[k][p], rings[k][p2], rings[k2][p2], rings[k2][p]))

    create_mesh_object(f"{name}_TireBandage", bm, mat_name="rail_wheel_tread",
                       col=col, parent=parent, smooth=True, edge_split_deg=36.0)

    # Стальной колёсный центр (ступица) + чёрное резиновое демпферное кольцо Bochum 54!
    make_cylinder(f"{name}_HubWeb", radius=0.255, depth=0.088, segments=28, axis="X",
                  location=(0.0, 0.0, 0.0), bevel=0.006,
                  mat_name="rail_wheel_web", col=col, parent=parent)
    make_hollow_cylinder(f"{name}_RubberDampRing", r_outer=0.268, r_inner=0.228, depth=0.098,
                         segments=28, axis="X", location=(0.0, 0.0, 0.0),
                         mat_name="rubber_black", col=col, parent=parent)
    # 10 стяжных болтов на колёсном диске (добавляют музейной чёткости на макро 09_wheel_brake!)
    for bi in range(10):
        ang = 2.0 * math.pi * bi / 10.0
        make_cylinder(f"{name}_Bolt_{bi+1}", radius=0.011, depth=0.106, segments=8, axis="X",
                      location=(0.0, 0.175 * math.cos(ang), 0.175 * math.sin(ang)),
                      mat_name="machined_steel", col=col, parent=parent)
    # Центральный подшипниковый колпак ступицы
    make_cylinder(f"{name}_CenterCap", radius=0.092, depth=0.145, segments=24, axis="X",
                  location=(side_sign * 0.020, 0.0, 0.0), bevel=0.010,
                  mat_name="bogie_frame_grey", col=col, parent=parent)

    # Вентилируемый стальной тормозной диск (на внешней/внутренней грани колеса Ø450 мм!)
    disc_x = side_sign * 0.072
    disc = make_cylinder(f"{name}_BrakeDisc", radius=0.225, depth=0.026, segments=32, axis="X",
                         location=(disc_x, 0.0, 0.0), bevel=0.003,
                         mat_name="brake_disc_steel", col=col, parent=parent)
    assign_planar_uv(disc.data, axis="X")


def _build_motor_bogie(tag, y_center, end_sign, root, col):
    """Строит ведущую двухосную моторную тележку NGT 6C (под секцией A или C):
    - Поворотный пивот тележки (реагирует на steer_angle_deg в пределах ±7° как на кривой!);
    - Сварная Н-рама, шкворневая балка (плотно состыкованная с рамой кузова — 0 floating!);
    - 2 сквозные оси с 4 колёсами Bochum 54 Ø660 мм (вращаются wheel_spin_deg!), тормозными дисками
      и 4 жёлтыми гидравлическими суппортами;
    - Первичные буксовые рессоры + 4 синие винтовые пружины вторичной подвески + амортизаторы;
    - 2 массивных электромагнитных рельсовых тормоза между колёсами над рельсами;
    - Бункеры песочниц с трубками подачи песка и передний путеочиститель;
    - На левой стороне тележки A (и на обеих сторонах C) — продольные асинхронные двигатели и редукторы в сборе
      (на правой стороне тележки A учебный разрезной двигатель и редуктор строятся модулем build_traction_motor_gearbox!).
    """
    steer_piv = make_empty(f"Bogie_{tag}_Steer_Pivot", location=(0.0, y_center, S.WHEEL_RADIUS),
                           col=col, parent=root, size=0.12)
    spin_pivots = []

    wb_half = S.BOGIE_WB * 0.5  # 0.900 м
    wx = S.WHEEL_TRACK_X        # 0.750 м

    # 1. Шкворневая балка и шкворневой узел (связывает тележку с силовым каркасом кузова на Z = 0.50 м!)
    make_box(f"Bogie_{tag}_BolsterBeam", (1.88, 0.34, 0.145),
             location=(0.0, 0.0, 0.065), bevel=0.010,
             mat_name="bogie_frame_grey", col=col, parent=steer_piv)
    make_cylinder(f"Bogie_{tag}_KingpinTurret", radius=0.195, depth=0.26, segments=24, axis="Z",
                  location=(0.0, 0.0, 0.175), bevel=0.010,
                  mat_name="chassis_black", col=col, parent=steer_piv)

    # 2. Боковые продольные балки Н-рамы тележки (снаружи от колёс на X = ±0.945 м!)
    for sx, slbl in [(-1.0, "L"), (1.0, "R")]:
        make_box(f"Bogie_{tag}_SideFrame_{slbl}", (0.115, 2.38, 0.165),
                 location=(sx * 0.955, 0.0, 0.045), bevel=0.012,
                 mat_name="bogie_frame_grey", col=col, parent=steer_piv)
        # Передний и задний буксовые стаканы (охватывают оси колёс!)
        for ai, ay in enumerate([wb_half, -wb_half]):
            make_box(f"Bogie_{tag}_AxleBox_{slbl}_{ai+1}", (0.155, 0.24, 0.22),
                     location=(sx * 0.935, ay, 0.005), bevel=0.012,
                     mat_name="cast_iron", col=col, parent=steer_piv)
            # Первичные резино-металлические шевронные рессоры (по бокам буксы!)
            for py_o in (-0.115, 0.115):
                make_box(f"Bogie_{tag}_PrimRubber_{slbl}_{ai+1}_{py_o:+.2f}", (0.088, 0.055, 0.135),
                         location=(sx * 0.935, ay + py_o, 0.055), bevel=0.005,
                         mat_name="rubber_black", col=col, parent=steer_piv)

            # Жёлтый гидравлический суппорт дискового тормоза (охватывает тормозной диск колеса!)
            make_box(f"Bogie_{tag}_Caliper_{slbl}_{ai+1}", (0.095, 0.165, 0.135),
                     location=(sx * (wx + 0.072), ay - (0.19 if ai == 0 else -0.19), 0.025),
                     bevel=0.010, mat_name="brake_caliper_yellow", col=col, parent=steer_piv)
            # Кронштейн крепления суппорта к боковой балке рамы (0 floating!)
            make_box(f"Bogie_{tag}_CaliperMount_{slbl}_{ai+1}", (0.155, 0.085, 0.065),
                     location=(sx * 0.895, ay - (0.19 if ai == 0 else -0.19), 0.035),
                     bevel=0.005, mat_name="chassis_black", col=col, parent=steer_piv)

        # Вторичное подвешивание: 2 синие винтовые пружины + гидравлический вертикальный амортизатор на каждом борту!
        for sy_o, sylbl in [(-0.26, "R"), (0.26, "F")]:
            make_coil_spring(f"Bogie_{tag}_SecSpring_{slbl}_{sylbl}", radius=0.082, wire_radius=0.013,
                             height=0.225, turns=5.5, location=(sx * 0.955, sy_o, 0.195),
                             mat_name="spring_blue", col=col, parent=steer_piv)
            # Верхняя опорная чашка пружины (плотно в кузовной кронштейн!)
            make_cylinder(f"Bogie_{tag}_SpringSeatTop_{slbl}_{sylbl}", radius=0.098, depth=0.035,
                          segments=20, axis="Z", location=(sx * 0.955, sy_o, 0.305),
                          mat_name="chassis_black", col=col, parent=steer_piv)
        # Вертикальный гидроамортизатор между пружинами
        make_cylinder(f"Bogie_{tag}_DamperCyl_{slbl}", radius=0.032, depth=0.22, segments=16, axis="Z",
                      location=(sx * 0.955, 0.0, 0.190), mat_name="spring_red", col=col, parent=steer_piv)
        make_cylinder(f"Bogie_{tag}_DamperRod_{slbl}", radius=0.016, depth=0.14, segments=14, axis="Z",
                      location=(sx * 0.955, 0.0, 0.255), mat_name="chrome", col=col, parent=steer_piv)

        # 3. ЭЛЕКТРОМАГНИТНЫЙ РЕЛЬСОВЫЙ ТОРМОЗ (между передним и задним колесом строго над рельсом X = ±0.75!)
        make_box(f"Bogie_{tag}_MagBrake_Coil_{slbl}", (0.115, 0.98, 0.135),
                 location=(sx * wx, 0.0, -0.215), bevel=0.010,
                 mat_name="mag_brake_coil", col=col, parent=steer_piv)
        # Стальные полюсные накладки рельсового тормоза (в 18 мм над головкой рельса!)
        make_box(f"Bogie_{tag}_MagBrake_Shoe_{slbl}", (0.092, 1.04, 0.038),
                 location=(sx * wx, 0.0, -0.292), bevel=0.005,
                 mat_name="machined_steel", col=col, parent=steer_piv)
        # 2 пружинных подвеса магниторельсового тормоза к боковой балке рамы тележки
        for my_o in (-0.34, 0.34):
            make_box(f"Bogie_{tag}_MagBrake_Arm_{slbl}_{my_o:+.2f}", (0.24, 0.055, 0.048),
                     location=(sx * 0.855, my_o, -0.025), bevel=0.004,
                     mat_name="chassis_black", col=col, parent=steer_piv)
            make_cylinder(f"Bogie_{tag}_MagBrake_Link_{slbl}_{my_o:+.2f}", radius=0.016, depth=0.22,
                          segments=12, axis="Z", location=(sx * wx, my_o, -0.115),
                          mat_name="spring_red", col=col, parent=steer_piv)

        # 4. Песочница (бункер + гибкая трубка подачи песка перед ведущим колесом!)
        y_sand = end_sign * 1.18
        make_box(f"Bogie_{tag}_SandBox_{slbl}", (0.135, 0.22, 0.18),
                 location=(sx * 0.90, y_sand, 0.14), bevel=0.008,
                 mat_name="chassis_black", col=col, parent=steer_piv)
        sand_pts = [
            Vector((sx * 0.88, y_sand, 0.07)),
            Vector((sx * 0.80, end_sign * 1.24, -0.08)),
            Vector((sx * wx,   end_sign * 1.16, -0.26)),
        ]
        make_tube_along_points(f"Bogie_{tag}_SandPipe_{slbl}", sand_pts, radius=0.014, segments=10, samples=10,
                               mat_name="rubber_black", col=col, parent=steer_piv)

    # Поперечные концевые балки Н-рамы (связывают левую и правую продольные балки + путеочиститель!)
    for ey_lbl, ey in [("Front", 1.16), ("Rear", -1.16)]:
        make_box(f"Bogie_{tag}_EndCrossBeam_{ey_lbl}", (1.96, 0.115, 0.125),
                 location=(0.0, ey, 0.045), bevel=0.008,
                 mat_name="bogie_frame_grey", col=col, parent=steer_piv)
    # Путеочиститель-отвал на переднем конце тележки (защищает колёса от посторонних предметов на путях!)
    make_box(f"Bogie_{tag}_RailGuard", (1.66, 0.055, 0.125),
             location=(0.0, end_sign * 1.23, -0.175), bevel=0.006,
             mat_name="chassis_black", col=col, parent=steer_piv)
    for sx, slbl in [(-1.0, "L"), (1.0, "R")]:
        make_box(f"Bogie_{tag}_RailGuardStrut_{slbl}", (0.048, 0.068, 0.24),
                 location=(sx * 0.72, end_sign * 1.19, -0.065), bevel=0.004,
                 mat_name="chassis_black", col=col, parent=steer_piv)

    # 5. Две ведущие колёсные пары (ось + 2 колеса Bochum 54 Ø660 мм, вращаемые драйвером wheel_spin_deg!)
    for ai, ay in enumerate([wb_half, -wb_half]):
        axle_piv = make_empty(f"Bogie_{tag}_Axle{ai+1}_Spin_Pivot",
                              location=(0.0, ay, 0.0), col=col, parent=steer_piv, size=0.09)
        spin_pivots.append(axle_piv)
        # Сплошная стальная ведущая ось диаметром 120 мм
        make_cylinder(f"Bogie_{tag}_Axle{ai+1}_Shaft", radius=0.062, depth=1.92, segments=24, axis="X",
                      location=(0.0, 0.0, 0.0), mat_name="machined_steel", col=col, parent=axle_piv)
        # Колёса слева (-X) и справа (+X)
        for sx, slbl in [(-1.0, "L"), (1.0, "R")]:
            wpiv = make_empty(f"Bogie_{tag}_Axle{ai+1}_Wheel_{slbl}_Pos",
                              location=(sx * wx, 0.0, 0.0), col=col, parent=axle_piv, size=0.05)
            _make_tram_wheel_bochum54(f"Bogie_{tag}_Axle{ai+1}_W{slbl}", sx, col, wpiv)

    # 6. Комплектные тяговые двигатели и редукторы на моторных тележках:
    #    - На тележке A правая сторона (X = +0.42) строится супер-детальным учебным модулем
    #      build_traction_motor_gearbox.py (для 15_engine_cutaway и 16_gearbox_cutaway!).
    #    - На левой стороне тележки A (X = -0.42) и на обеих сторонах тележки C ставим полноценные
    #      наружные корпуса тяговых двигателей и редукторов!
    sides_to_fill = [(-1.0, "L")] if tag == "A" else [(-1.0, "L"), (1.0, "R")]
    for sx, slbl in sides_to_fill:
        # Продольный 3-фазный асинхронный тяговый двигатель (между осями!)
        make_cylinder(f"Bogie_{tag}_TractionMotor_{slbl}", radius=0.205, depth=0.78, segments=28, axis="Y",
                      location=(sx * 0.42, 0.0, 0.0), bevel=0.014,
                      mat_name="motor_housing_blue", col=col, parent=steer_piv)
        # Продольные рёбра охлаждения двигателя
        for fi in range(10):
            ang = 2.0 * math.pi * fi / 10.0
            make_box(f"Bogie_{tag}_TMFin_{slbl}_{fi+1}", (0.016, 0.68, 0.022),
                     location=(sx * 0.42 + 0.212 * math.cos(ang), 0.0, 0.212 * math.sin(ang)),
                     rotation=(0.0, -ang, 0.0), mat_name="motor_housing_blue", col=col, parent=steer_piv)
        # Короткие карданные валы и бортовые редукторы на переднюю и заднюю оси!
        for ai, ay in enumerate([wb_half, -wb_half]):
            make_cylinder(f"Bogie_{tag}_DriveShaft_{slbl}_{ai+1}", radius=0.044, depth=0.52, segments=16, axis="Y",
                          location=(sx * 0.42, ay * 0.65, 0.0), mat_name="machined_steel", col=col, parent=steer_piv)
            make_box(f"Bogie_{tag}_GearboxCase_{slbl}_{ai+1}", (0.24, 0.34, 0.32),
                     location=(sx * 0.42, ay, 0.0), bevel=0.024,
                     mat_name="cast_aluminum", col=col, parent=steer_piv)

    return steer_piv, spin_pivots


def _build_eef_lowfloor_bogie(root, col):
    """Строит уникальную среднюю безбалочную низкопольную тележку DUEWAG EEF
    (Einzelrad-Einzelfahrwerk, центр Y = 0.000 м под секцией B):
    - БЕЗ сквозных осей! Весь проход в центре (|X| < 0.56 м) свободен до самого низкого пола Z = 0.35 м!
    - Опущенная П-образная портальная рама проходит под полом (Z = 0.14..0.24 м);
    - 4 независимых ступичных колеса Bochum 54 Ø660 мм с наружными тормозными дисками и суппортами;
    - 2 электромагнитных рельсовых тормоза между колёсами над рельсами!
    """
    eef_piv = make_empty("Bogie_B_EEF_Pivot", location=(0.0, S.Y_BOGIE_B, S.WHEEL_RADIUS),
                         col=col, parent=root, size=0.12)
    spin_pivots = []
    wb_half = S.BOGIE_WB * 0.5  # 0.900 м
    wx = S.WHEEL_TRACK_X        # 0.750 м

    # 1. Опущенная центральная низкопольная портальная балка-рама (проходит ПОД низким полом Z=0.35!)
    #    Локально относительно Z=0.330: Z_local = -0.150 -> мировое Z = 0.180 м!
    for ay_lbl, ay in [("Front", 0.52), ("Rear", -0.52)]:
        make_box(f"Bogie_B_EEF_DropBeam_{ay_lbl}", (1.92, 0.18, 0.085),
                 location=(0.0, ay, -0.145), bevel=0.008,
                 mat_name="bogie_frame_grey", col=col, parent=eef_piv)
    # Продольные перемычки портальной рамы под низким полом (связывают балки и крепятся к полу секции B!)
    for sx, slbl in [(-1.0, "L"), (1.0, "R")]:
        make_box(f"Bogie_B_EEF_SubLong_{slbl}", (0.14, 1.24, 0.105),
                 location=(sx * 0.42, 0.0, -0.115), bevel=0.008,
                 mat_name="chassis_black", col=col, parent=eef_piv)
        # Вертикальные опоры крепления EEF к полу секции B (Z_world = 0.24..0.34 -> Z_local = -0.09..+0.01)
        make_box(f"Bogie_B_EEF_FloorMount_{slbl}", (0.20, 0.68, 0.125),
                 location=(sx * 0.42, 0.0, -0.035), bevel=0.006,
                 mat_name="chassis_black", col=col, parent=eef_piv)

        # Наружные продольные балки безбалочной тележки (X = ±0.955)
        make_box(f"Bogie_B_EEF_SideFrame_{slbl}", (0.12, 2.34, 0.175),
                 location=(sx * 0.955, 0.0, -0.025), bevel=0.012,
                 mat_name="bogie_frame_grey", col=col, parent=eef_piv)
        # Связки наружных балок с опущенными поперечинами
        for ay_lbl, ay in [("Front", 0.52), ("Rear", -0.52)]:
            make_box(f"Bogie_B_EEF_Knee_{slbl}_{ay_lbl}", (0.13, 0.18, 0.165),
                     location=(sx * 0.945, ay, -0.085), bevel=0.008,
                     mat_name="bogie_frame_grey", col=col, parent=eef_piv)

        # Вторичные пружины и амортизаторы (внутри ниши под боковыми сиденьями секции B!)
        for sy_o, sylbl in [(-0.24, "R"), (0.24, "F")]:
            make_coil_spring(f"Bogie_B_EEF_Spring_{slbl}_{sylbl}", radius=0.072, wire_radius=0.011,
                             height=0.185, turns=5.0, location=(sx * 0.955, sy_o, 0.135),
                             mat_name="spring_blue", col=col, parent=eef_piv)
            make_cylinder(f"Bogie_B_EEF_SpringCap_{slbl}_{sylbl}", radius=0.086, depth=0.032,
                          segments=18, axis="Z", location=(sx * 0.955, sy_o, 0.228),
                          mat_name="chassis_black", col=col, parent=eef_piv)

        # 4 независимые колёсные полуоси-ступицы (БЕЗ СКВОЗНОЙ ОСИ МЕЖДУ ЛЕВЫМ И ПРАВЫМ КОЛЕСОМ!)
        for ai, ay in enumerate([wb_half, -wb_half]):
            # Внешний и внутренний подшипниковые корпуса независимого колеса (вилка EEF!)
            make_box(f"Bogie_B_EEF_WheelForkOut_{slbl}_{ai+1}", (0.145, 0.23, 0.20),
                     location=(sx * 0.935, ay, 0.0), bevel=0.010,
                     mat_name="cast_iron", col=col, parent=eef_piv)
            make_box(f"Bogie_B_EEF_WheelForkIn_{slbl}_{ai+1}", (0.115, 0.22, 0.19),
                     location=(sx * 0.595, ay, -0.035), bevel=0.010,
                     mat_name="cast_iron", col=col, parent=eef_piv)
            # Перемычка вилки EEF под/вокруг колеса к опущенной раме
            make_box(f"Bogie_B_EEF_ForkBridge_{slbl}_{ai+1}", (0.44, 0.14, 0.085),
                     location=(sx * 0.765, ay - (0.34 if ai == 0 else -0.34), -0.140), bevel=0.008,
                     mat_name="bogie_frame_grey", col=col, parent=eef_piv)
            # Независимый спин-пивот этого колеса!
            wpiv = make_empty(f"Bogie_B_EEF_Wheel_{slbl}_{ai+1}_Spin_Pivot",
                              location=(sx * wx, ay, 0.0), col=col, parent=eef_piv, size=0.06)
            spin_pivots.append(wpiv)
            # Короткая ступичная полуось (только внутри своей вилки, НЕ проходит через салон!)
            make_cylinder(f"Bogie_B_EEF_StubAxle_{slbl}_{ai+1}", radius=0.056, depth=0.38, segments=20, axis="X",
                          location=(0.0, 0.0, 0.0), mat_name="machined_steel", col=col, parent=wpiv)
            _make_tram_wheel_bochum54(f"Bogie_B_EEF_W{slbl}_{ai+1}", sx, col, wpiv)

            # Жёлтый суппорт дискового тормоза
            make_box(f"Bogie_B_EEF_Caliper_{slbl}_{ai+1}", (0.092, 0.155, 0.125),
                     location=(sx * (wx + 0.072), ay - (0.19 if ai == 0 else -0.19), 0.02),
                     bevel=0.008, mat_name="brake_caliper_yellow", col=col, parent=eef_piv)
            make_box(f"Bogie_B_EEF_CalMount_{slbl}_{ai+1}", (0.14, 0.075, 0.058),
                     location=(sx * 0.895, ay - (0.19 if ai == 0 else -0.19), 0.02),
                     bevel=0.004, mat_name="chassis_black", col=col, parent=eef_piv)

        # Электромагнитный рельсовый тормоз тележки EEF (между колёсами над рельсом!)
        make_box(f"Bogie_B_EEF_MagBrake_Coil_{slbl}", (0.112, 0.96, 0.128),
                 location=(sx * wx, 0.0, -0.215), bevel=0.010,
                 mat_name="mag_brake_coil", col=col, parent=eef_piv)
        make_box(f"Bogie_B_EEF_MagBrake_Shoe_{slbl}", (0.090, 1.02, 0.036),
                 location=(sx * wx, 0.0, -0.292), bevel=0.005,
                 mat_name="machined_steel", col=col, parent=eef_piv)
        for my_o in (-0.32, 0.32):
            make_box(f"Bogie_B_EEF_MagArm_{slbl}_{my_o:+.2f}", (0.24, 0.052, 0.044),
                     location=(sx * 0.855, my_o, -0.055), bevel=0.004,
                     mat_name="chassis_black", col=col, parent=eef_piv)
            make_cylinder(f"Bogie_B_EEF_MagLink_{slbl}_{my_o:+.2f}", radius=0.015, depth=0.19,
                          segments=12, axis="Z", location=(sx * wx, my_o, -0.135),
                          mat_name="spring_red", col=col, parent=eef_piv)

    return eef_piv, spin_pivots


def _build_underbody_spaceframe_and_couplers(root, col):
    """Строит 28.75-метровое низкопольное днище, силовые лонжероны, 2 узла сочленения AB/BC,
    подвагонные ресиверы, АКБ и скрытые автосцепки Scharfenberg спереди и сзади!
    """
    # 1. Продольные силовые лонжероны и настил днища всех 3 секций
    sections_under = [
        # (name, y0, y1, z_bottom, height)
        ("A_Low",  S.Y_A_REAR - 0.04, S.Y_STEP_A + 0.04, S.Z_UNDER_LOW, 0.112),
        ("A_High", S.Y_STEP_A - 0.04, 13.75,             0.460,         0.125),
        ("B_Low",  S.Y_B_REAR - 0.04, S.Y_B_FRONT + 0.04, S.Z_UNDER_LOW, 0.112),
        ("C_Low",  S.Y_STEP_C - 0.04, S.Y_C_FRONT + 0.04, S.Z_UNDER_LOW, 0.112),
        ("C_High", -13.75,            S.Y_STEP_C + 0.04,  0.460,         0.125),
    ]
    for sname, y0, y1, zb, zh in sections_under:
        slen = y1 - y0
        yc = 0.5 * (y0 + y1)
        is_end = "High" in sname
        w_pan = 1.96 if is_end else 2.24
        # Сплошной силовой поддон днища
        make_box(f"Under_{sname}_Pan", (w_pan, slen, zh * 0.55),
                 location=(0.0, yc, zb + zh * 0.72), bevel=0.005,
                 mat_name="chassis_black", col=col, parent=root)
        # 2 главных продольных стальных лонжерона
        for sx, slbl in [(-1.0, "L"), (1.0, "R")]:
            lx = sx * (0.94 if is_end else 1.04)
            make_box(f"Under_{sname}_Rail_{slbl}", (0.095, slen, zh),
                     location=(lx, yc, zb + zh * 0.5), bevel=0.005,
                     mat_name="bogie_frame_grey", col=col, parent=root)
        # Регулярные поперечные силовые балки фермы днища (шаг ~1.1 м)
        n_cb = max(3, int(round(slen / 1.15)))
        for ci in range(n_cb + 1):
            cy = y0 + 0.08 + (slen - 0.16) * (ci / n_cb)
            # Не перекрываем тележку B (EEF) по центру по высоте!
            if sname == "B_Low" and abs(cy) < 1.12:
                continue
            make_box(f"Under_{sname}_Cross_{ci+1}", (w_pan, 0.075, zh * 0.72),
                     location=(0.0, cy, zb + zh * 0.36), bevel=0.004,
                     mat_name="bogie_frame_grey", col=col, parent=root)

    # Вертикальные ступеньки-переборки между низкопольной и высокопольной зоной в секциях A и C
    for tag, sy in [("A", S.Y_STEP_A), ("C", S.Y_STEP_C)]:
        make_box(f"Under_StepBulkhead_{tag}", (2.22, 0.12, 0.34),
                 location=(0.0, sy, 0.410), bevel=0.006,
                 mat_name="chassis_black", col=col, parent=root)

    # 2. 2 мощных шарнирных узла сочленения под гармошками AB (+3.85) и BC (-3.85)!
    for tag, yc in [("AB", S.Y_BEL_AB_C), ("BC", S.Y_BEL_BC_C)]:
        # Нижний круглый опорно-поворотный подшипник сочленения
        make_cylinder(f"ArticJoint_{tag}_LowerRing", radius=0.62, depth=0.115, segments=32, axis="Z",
                      location=(0.0, yc, 0.285), bevel=0.008,
                      mat_name="cast_iron", col=col, parent=root)
        make_cylinder(f"ArticJoint_{tag}_CenterPin", radius=0.16, depth=0.165, segments=24, axis="Z",
                      location=(0.0, yc, 0.275), bevel=0.008,
                      mat_name="machined_steel", col=col, parent=root)
        # Передний и задний трапециевидные хвостовики-тяги сочленения (входят в секции A–B и B–C!)
        make_box(f"ArticJoint_{tag}_TongueF", (0.78, 0.62, 0.088),
                 location=(0.0, yc + 0.34, 0.285), bevel=0.006,
                 mat_name="bogie_frame_grey", col=col, parent=root)
        make_box(f"ArticJoint_{tag}_TongueR", (0.78, 0.62, 0.088),
                 location=(0.0, yc - 0.34, 0.285), bevel=0.006,
                 mat_name="bogie_frame_grey", col=col, parent=root)
        # 2 гидравлических демпфера виляния сочленения (красные цилиндры по диагонали под днищем!)
        for sx, slbl in [(-1.0, "L"), (1.0, "R")]:
            make_cylinder(f"ArticJoint_{tag}_YawDamper_{slbl}", radius=0.036, depth=0.72, segments=16, axis="Y",
                          location=(sx * 0.72, yc, 0.255), mat_name="spring_red", col=col, parent=root)
            for dy_b in (-0.38, 0.38):
                make_box(f"ArticJoint_{tag}_DamperMount_{slbl}_{dy_b:+.2f}", (0.14, 0.085, 0.075),
                         location=(sx * 0.72, yc + dy_b, 0.265), bevel=0.004,
                         mat_name="chassis_black", col=col, parent=root)

    # 3. Подвагонные модули под днищем (кабельные короба, синие ресиверы тормозов/гидроаккумуляторы, АКБ 24V)
    for tag, yc in [("A", 6.25), ("C", -6.25)]:
        make_box(f"Under_{tag}_BatteryTray", (0.92, 1.38, 0.072),
                 location=(0.0, yc, 0.228), bevel=0.006,
                 mat_name="chassis_black", col=col, parent=root)
        for rx_o, rlbl in [(-0.28, "L"), (0.28, "R")]:
            make_cylinder(f"Under_{tag}_AirTank_{rlbl}", radius=0.068, depth=0.96, segments=18, axis="Y",
                          location=(rx_o, yc, 0.210), bevel=0.012,
                          mat_name="capacitor_blue", col=col, parent=root)
    # Продольные защищённые кабелепроводы высокого и низкого напряжения под днищем
    for sx, slbl in [(-1.0, "L"), (1.0, "R")]:
        make_cylinder(f"Under_CableConduit_Main_{slbl}", radius=0.022, depth=26.6, segments=10, axis="Y",
                      location=(sx * 0.52, 0.0, 0.258), mat_name="hv_cable_orange" if sx < 0 else "chassis_black",
                      col=col, parent=root)

    # 4. Скрытые складывающиеся автосцепки Scharfenberg в переднем и заднем свесах (видны снизу в 17_underbody!)
    for tag, esign in [("A", 1.0), ("C", -1.0)]:
        # Силовой кронштейн под кабиной
        make_box(f"Coupler_{tag}_DraftGear", (0.42, 0.76, 0.19),
                 location=(0.0, esign * 13.15, 0.405), bevel=0.010,
                 mat_name="cast_iron", col=col, parent=root)
        # Штанга сцепки
        make_cylinder(f"Coupler_{tag}_Drawbar", radius=0.056, depth=0.82, segments=18, axis="Y",
                      location=(0.0, esign * 13.68, 0.365), mat_name="bogie_frame_grey", col=col, parent=root)
        # Головка автосцепки Scharfenberg (характерный конус + замок + электроконтактная коробка!)
        make_box(f"Coupler_{tag}_ScharfenbergHead", (0.28, 0.22, 0.165),
                 location=(0.0, esign * 14.08, 0.365), bevel=0.018,
                 mat_name="cast_iron", col=col, parent=root)
        make_cylinder(f"Coupler_{tag}_ConePin", radius=0.036, r_top=0.012, depth=0.11, segments=16, axis="Y",
                      location=(0.075 * esign, esign * 14.20, 0.365),
                      mat_name="machined_steel", col=col, parent=root)
        make_box(f"Coupler_{tag}_ElecBox", (0.22, 0.10, 0.075),
                 location=(0.0, esign * 14.06, 0.465), bevel=0.008,
                 mat_name="trim_black_matte", col=col, parent=root)


def build_bogies_and_underbody(root):
    """Главная функция сборки 3 тележек (12 колёс Ø660 мм, колея 1435 мм) и 28.75-метрового днища."""
    col_bogies = get_or_create_collection("03_Bogies_3Units_12Wheels_Brakes")
    col_under = get_or_create_collection("04_Underbody_28m_Spaceframe_Articulation")

    bogie_a_piv, spins_a = _build_motor_bogie("A", S.Y_BOGIE_A,  1.0, root, col_bogies)
    bogie_b_piv, spins_b = _build_eef_lowfloor_bogie(root, col_bogies)
    bogie_c_piv, spins_c = _build_motor_bogie("C", S.Y_BOGIE_C, -1.0, root, col_bogies)

    _build_underbody_spaceframe_and_couplers(root, col_under)

    return {
        "bogie_A": bogie_a_piv,
        "bogie_B": bogie_b_piv,
        "bogie_C": bogie_c_piv,
        "wheel_spins": spins_a + spins_b + spins_c,
    }
