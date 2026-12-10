# -*- coding: utf-8 -*-
"""
4 двухосные трамвайные тележки (колея 1435 мм, 8 осей = 16 стальных колёс с ребордами),
рессорно-резиновое подвешивание, дисковые и электромагнитные рельсовые тормоза (Schienenbremse),
а также всё подкузовное оборудование и хребтовая рама 26.64-метрового DUEWAG N8C (1986).
"""

import math
import specs as S
from geom_utils import (
    get_or_create_collection, make_empty, make_box, make_cylinder,
    make_lathe, make_strut, make_coil_spring, make_tube_along_points,
)


def _build_tram_wheel(name, x_sign, col, parent):
    """
    Строит аутентичное трамвайное обрезиненное бандажное колесо DUEWAG (Ø0.680 м по кругу катания,
    реборда Ø0.716 м на внутренней грани X = ±0.7175 м = колея 1435 мм!).
    """
    w = S.WHEEL_WIDTH          # 0.130 м
    r_tr = S.WHEEL_R           # 0.340 м
    r_fl = S.FLANGE_R          # 0.358 м
    # Профиль по локальной оси X (от внутренней к наружной грани колеса; центр колеса в x=0 -> смещаем в ±X_WHEEL_CTR)
    # Внутренняя грань реборды на -0.042 (что при X_WHEEL_CTR = 0.7595 даёт 0.7175 м = 1435/2 мм!)
    pts_raw = [
        (-0.042, 0.255),
        (-0.042, r_fl - 0.004),
        (-0.032, r_fl),
        (-0.020, r_fl - 0.006),
        (-0.014, r_tr + 0.004),
        ( 0.068, r_tr - 0.004),
        ( 0.088, r_tr - 0.010),
        ( 0.088, 0.260),
        ( 0.056, 0.252),
        ( 0.056, 0.240),
        (-0.018, 0.240),
        (-0.018, 0.255),
    ]
    prof_tread = [(x_sign * px, rad) for (px, rad) in pts_raw]
    if x_sign < 0:
        prof_tread = list(reversed(prof_tread))

    # 1. Стальной бандаж (блестящий круг катания и гребень-реборда!)
    make_lathe(
        f"{name}_Tire", prof_tread, segments=44, axis="X",
        location=(x_sign * S.X_WHEEL_CTR, 0.0, 0.0),
        mat_name="steel_wheel_tread", col=col, parent=parent
    )
    # 2. Резиновое виброизолирующее кольцо (Gummigefedertes Rad Bochum/DUEWAG)
    make_cylinder(
        f"{name}_RubberRing", radius=0.262, depth=0.072, segments=36, axis="X",
        location=(x_sign * (S.X_WHEEL_CTR + 0.018), 0.0, 0.0),
        bevel=0.004, mat_name="rubber_black", col=col, parent=parent
    )
    # 3. Стальной колёсный центр и ступица
    make_cylinder(
        f"{name}_Web", radius=0.228, depth=0.092, segments=32, axis="X",
        location=(x_sign * (S.X_WHEEL_CTR + 0.015), 0.0, 0.0),
        bevel=0.006, mat_name="steel_wheel_web", col=col, parent=parent
    )
    make_cylinder(
        f"{name}_Hub", radius=0.118, depth=0.145, segments=24, axis="X",
        location=(x_sign * (S.X_WHEEL_CTR + 0.012), 0.0, 0.0),
        bevel=0.006, mat_name="cast_iron", col=col, parent=parent
    )
    # 8 болтов крепления бандажного кольца снаружи колеса (эффектно в 09_wheel_brake.jpg!)
    for k in range(8):
        ang = 2.0 * math.pi * k / 8
        by = 0.205 * math.cos(ang)
        bz = 0.205 * math.sin(ang)
        make_cylinder(
            f"{name}_Bolt_{k}", radius=0.012, depth=0.024, segments=8, axis="X",
            location=(x_sign * (S.X_WHEEL_CTR + 0.068), by, bz),
            mat_name="machined_steel", col=col, parent=parent
        )


def _build_single_bogie(b_idx, y_bogie, is_motor, col, root):
    """
    Строит одну 2-осную тележку DUEWAG N8C (моторную или поддерживающую тележку Якобса):
    - Поворотный пивот шкворня Piv_Bogie_{b_idx};
    - Н-образная сварная рама, 4 буксы с первичным шевронным подвешиванием;
    - Вторичное пружинно-резиновое подвешивание + вертикальные амортизаторы + шкворневая балка до днища;
    - 2 вращающиеся колёсные пары (4 стальных колеса 1435 мм + тормозные диски и суппорты);
    - 2 электромагнитных рельсовых тормоза (Schienenbremse) с пружинами подвески!
    """
    btag = f"Bogie{b_idx}_{'Motor' if is_motor else 'Jacobs'}"
    piv_b = make_empty(f"Piv_{btag}", (0.0, y_bogie, S.Z_AXLE), col=col, parent=root, size=0.16)

    # 1. Н-образная стальная рама тележки (продольные боковины на X = ±0.935, длина 2.52 м)
    for sx, st in ((1.0, "R"), (-1.0, "L")):
        # Верхняя и нижняя полки боковины рамы
        make_box(f"{btag}_SideBeam_{st}", (0.115, 2.52, 0.165),
                 (sx * 0.945, 0.0, 0.125), bevel=0.010, mat_name="bogie_grey", col=col, parent=piv_b)
        # Боковые челюсти буксовых вырезов вокруг передней и задней осей (Y = ±0.90)
        for ay, at in ((S.BOGIE_HALF_WB, "F"), (-S.BOGIE_HALF_WB, "R")):
            # Корпус буксы роликоподшипника (обхватывает цапфу оси на X = ±0.945, Z = 0)
            make_box(f"{btag}_AxleBox_{st}_{at}", (0.145, 0.24, 0.23),
                     (sx * 0.945, ay, 0.00), bevel=0.012, mat_name="cast_iron", col=col, parent=piv_b)
            make_cylinder(f"{btag}_AxleCap_{st}_{at}", radius=0.088, depth=0.055, segments=18, axis="X",
                          location=(sx * 1.025, ay, 0.00), bevel=0.006,
                          mat_name="bogie_grey", col=col, parent=piv_b)
            # Первичные резино-металлические шевронные блоки (Megi-Federn) по обе стороны буксы!
            for dy in (-0.155, 0.155):
                make_box(f"{btag}_PrimRubber_{st}_{at}_{dy:+.2f}", (0.12, 0.075, 0.16),
                         (sx * 0.945, ay + dy, 0.045), bevel=0.008,
                         mat_name="rubber_black", col=col, parent=piv_b)

    # Передняя и задняя концевые поперечины рамы (Y = ±1.22)
    for ey, et in ((1.22, "F"), (-1.22, "R")):
        make_box(f"{btag}_EndCross_{et}", (1.98, 0.11, 0.13),
                 (0.0, ey, 0.125), bevel=0.008, mat_name="bogie_grey", col=col, parent=piv_b)

    # Центральная поперечина / надрессорная шкворневая балка (Bolster)
    # В моторной тележке в центре стоит продольный мономотор, поэтому балка огибает мотор сверху (Z = +0.26..+0.42)!
    z_bolster = 0.305 if is_motor else 0.225
    make_box(f"{btag}_BolsterBeam", (2.06, 0.38, 0.135),
             (0.0, 0.0, z_bolster), bevel=0.010, mat_name="chassis_black", col=col, parent=piv_b)
    # Центральный шкворневой стакан и поворотное кольцо (жёстко входит в раму днища Z_FLOOR_BOT = 0.77 -> local Z = 0.412!)
    make_cylinder(f"{btag}_KingpinCup", radius=0.28, depth=0.20, segments=28, axis="Z",
                  location=(0.0, 0.0, 0.375), bevel=0.008, mat_name="cast_iron", col=col, parent=piv_b)
    if not is_motor:
        # В тележке Якобса дополнительная центральная балка между боковинами на уровне осей
        make_box(f"{btag}_MidCross", (1.92, 0.32, 0.15), (0.0, 0.0, 0.08),
                 bevel=0.008, mat_name="bogie_grey", col=col, parent=piv_b)

    # 2. ВТОРИЧНОЕ РЕССОРНО-ПРУЖИННОЕ ПОДВЕШИВАНИЕ + ГИДРОАМОРТИЗАТОРЫ (по бокам на X = ±0.945, Y = ±0.22)
    for sx, st in ((1.0, "R"), (-1.0, "L")):
        # Нижняя чашка пружин на боковине рамы
        make_box(f"{btag}_SpringSeat_{st}", (0.20, 0.64, 0.045),
                 (sx * 0.945, 0.0, 0.145), bevel=0.005, mat_name="chassis_black", col=col, parent=piv_b)
        for dy, dt in ((-0.16, "R"), (0.16, "F")):
            # Мощная витая пружина вторичного подвешивания
            make_coil_spring(
                f"{btag}_SecSpring_{st}_{dt}", radius=0.072, wire_radius=0.014,
                height=0.22, turns=4.8,
                location=(sx * 0.945, dy, 0.255),
                mat_name="chassis_black", col=col, parent=piv_b
            )
            # Резиновый буфер-ограничитель внутри пружины (гарантирует прочный контакт!)
            make_cylinder(
                f"{btag}_SecRubberCore_{st}_{dt}", radius=0.042, depth=0.23, segments=14, axis="Z",
                location=(sx * 0.945, dy, 0.255), mat_name="rubber_black", col=col, parent=piv_b
            )
        # Вертикальный телескопический гидроамортизатор (синий/жёлтый акцент!)
        make_cylinder(f"{btag}_DamperBody_{st}", radius=0.032, depth=0.22, segments=16, axis="Z",
                      location=(sx * 1.035, 0.0, 0.205), mat_name="livery_drivesim_blue", col=col, parent=piv_b)
        make_cylinder(f"{btag}_DamperRod_{st}", radius=0.018, depth=0.18, segments=12, axis="Z",
                      location=(sx * 1.035, 0.0, 0.305), mat_name="chrome", col=col, parent=piv_b)
        make_box(f"{btag}_DamperBrkTop_{st}", (0.14, 0.08, 0.05),
                 (sx * 0.985, 0.0, 0.365), bevel=0.004, mat_name="chassis_black", col=col, parent=piv_b)
        make_box(f"{btag}_DamperBrkBot_{st}", (0.14, 0.08, 0.05),
                 (sx * 0.985, 0.0, 0.125), bevel=0.004, mat_name="chassis_black", col=col, parent=piv_b)

    # 3. ЭЛЕКТРОМАГНИТНЫЕ РЕЛЬСОВЫЕ ТОРМОЗА (Schienenbremse) с обоих боков между колёсами!
    # Длина 1.02 м, ровно над головкой рельса (X = ±0.76, Z_local = -0.26 -> Z_world = 0.098 до 0.025 над рельсом!)
    for sx, st in ((1.0, "R"), (-1.0, "L")):
        x_rb = sx * S.X_WHEEL_CTR
        # Главный жёлтый корпус электромагнитной катушки рельсового тормоза
        make_box(f"{btag}_RailBrakeCoil_{st}", (0.115, 0.96, 0.125),
                 (x_rb, 0.0, -0.215), bevel=0.010, mat_name="rail_brake_yellow", col=col, parent=piv_b)
        # Нижние стальные полюсные башмаки с зазором по центру
        for ps in (-0.036, 0.036):
            make_box(f"{btag}_RailBrakeShoe_{st}_{ps:+.2f}", (0.036, 1.02, 0.058),
                     (x_rb + ps, 0.0, -0.295), bevel=0.005, mat_name="machined_steel", col=col, parent=piv_b)
        # 2 вертикальные направляющие штанги с возвратными пружинами, жёстко подвешивающие тормоз к боковине рамы!
        for dy, dt in ((-0.34, "R"), (0.34, "F")):
            make_cylinder(f"{btag}_RBHanger_{st}_{dt}", radius=0.016, depth=0.34, segments=12, axis="Z",
                          location=(x_rb, dy, -0.02), mat_name="machined_steel", col=col, parent=piv_b)
            make_coil_spring(f"{btag}_RBSpring_{st}_{dt}", radius=0.032, wire_radius=0.008,
                             height=0.28, turns=6.5, location=(x_rb, dy, -0.025),
                             mat_name="chassis_black", col=col, parent=piv_b)
            # Нижняя и верхняя опорные шайбы пружины на штанге (жёсткий контакт -> 0 floating!)
            make_cylinder(f"{btag}_RBSpringCapB_{st}_{dt}", radius=0.042, depth=0.016, segments=14, axis="Z",
                          location=(x_rb, dy, -0.155), mat_name="chassis_black", col=col, parent=piv_b)
            make_cylinder(f"{btag}_RBSpringCapT_{st}_{dt}", radius=0.042, depth=0.016, segments=14, axis="Z",
                          location=(x_rb, dy, 0.102), mat_name="chassis_black", col=col, parent=piv_b)
            # Кронштейн связи штанги с продольной боковиной рамы (X от ±0.76 до ±0.945 -> 0 floating!)
            make_box(f"{btag}_RBBracket_{st}_{dt}", (0.24, 0.075, 0.055),
                     (sx * 0.85, dy, 0.115), bevel=0.004, mat_name="bogie_grey", col=col, parent=piv_b)
        # Поперечная штанга-распорка, соединяющая левый и правый рельсовые тормоза (на поддерживающих тележках)
        if not is_motor:
            make_cylinder(f"{btag}_RBCrossTie_{st}", radius=0.022, depth=1.52, segments=12, axis="X",
                          location=(0.0, 0.34 if sx > 0 else -0.34, -0.19),
                          mat_name="chassis_black", col=col, parent=piv_b)

    # 4. ДВЕ ВРАЩАЮЩИЕСЯ КОЛЁСНЫЕ ПАРЫ + ТОРМОЗНЫЕ ДИСКИ И СУППОРТЫ (8 осей / 16 колёс!)
    axle_pivs = []
    for a_idx, ay in enumerate((S.BOGIE_HALF_WB, -S.BOGIE_HALF_WB)):
        atag = f"{btag}_Axle{a_idx + 1}"
        piv_a = make_empty(f"Piv_{atag}", (0.0, ay, 0.0), col=col, parent=piv_b, size=0.10)
        axle_pivs.append(piv_a)

        # Стальной вал оси от левой буксы до правой (длина 1.98 м)
        make_cylinder(f"{atag}_Shaft", radius=0.062, depth=1.96, segments=24, axis="X",
                      location=(0.0, 0.0, 0.0), mat_name="machined_steel", col=col, parent=piv_a)

        # Левое и правое бандажное стальное колесо 1435 мм
        _build_tram_wheel(f"{atag}_Wheel_R",  1.0, col, piv_a)
        _build_tram_wheel(f"{atag}_Wheel_L", -1.0, col, piv_a)

        # Дисковые тормоза на оси (по 2 диска на ось на X = ±0.46, либо по 1 сбоку от редуктора на моторной!)
        disc_xs = (-0.48, 0.48) if not is_motor else (-0.48, 0.48)
        for dx in disc_xs:
            dt = "R" if dx > 0 else "L"
            make_cylinder(f"{atag}_BrakeDisc_{dt}", radius=0.225, depth=0.044, segments=32, axis="X",
                          location=(dx, 0.0, 0.0), bevel=0.004, mat_name="brake_rotor", col=col, parent=piv_a)
            # Неподвижный тормозной суппорт и приводной цилиндр (крепится к раме piv_b, не вращается с осью!)
            y_cal = ay + (0.21 if ay > 0 else -0.21)
            make_box(f"{atag}_Caliper_{dt}", (0.115, 0.14, 0.16),
                     (dx, y_cal, 0.035), bevel=0.008, mat_name="brake_caliper_red", col=col, parent=piv_b)
            # Кронштейн крепления суппорта к концевой поперечине рамы (0 floating!)
            make_strut(f"{atag}_CaliperBrk_{dt}", (dx, y_cal, 0.07), (dx, 1.22 if ay > 0 else -1.22, 0.12),
                       radius=0.022, segments=10, mat_name="chassis_black", col=col, parent=piv_b, extend=0.02)

    return piv_b, axle_pivs


def _build_underbody_frame_and_equipment(col, root):
    """
    Строит всё подкузовное оборудование вдоль 26.64-метрового днища DUEWAG N8C (для 17_underbody.jpg):
    - Две мощные продольные хребтовые балки рамы и поперечины в секциях A, C, B;
    - Аккумуляторный контейнер, воздушный компрессор и 4 пневморесивера под средней секцией C;
    - Шкафы силовых контакторов, электронного управления, преобразователей 600V/24V;
    - Песочницы (Sandkästen) с трубками к колёсам моторных тележек;
    - Рельсоочистители (Bahnräumer) на оконечностях A и B.
    """
    z_top = S.Z_FLOOR_BOT  # 0.770 м

    # 1. Продольные силовые швеллеры рамы под секциями A, C, B
    for sec, y0, y1 in (("A", 3.60, 13.20), ("C", -2.80, 2.80), ("B", -13.20, -3.60)):
        ym = 0.5 * (y0 + y1)
        slen = y1 - y0
        for sx, st in ((1.0, "R"), (-1.0, "L")):
            make_box(f"UnderFrame_LongBeam_{sec}_{st}", (0.11, slen, 0.11),
                     (sx * 0.52, ym, z_top - 0.045), bevel=0.005,
                     mat_name="chassis_black", col=col, parent=root)
        # Поперечные балки каждые ~1.6 м
        n_cross = max(3, int(slen / 1.55))
        for k in range(n_cross):
            yk = y0 + 0.35 + k * ((slen - 0.70) / max(1, n_cross - 1))
            make_box(f"UnderFrame_Cross_{sec}_{k}", (1.96, 0.09, 0.085),
                     (0.0, yk, z_top - 0.040), bevel=0.004,
                     mat_name="chassis_black", col=col, parent=root)

    # 2. Подкузовные шкафы оборудования под средней секцией C (Y = -2.20..+2.20 — всё между тележками Якобса!)
    # Аккумуляторный ящик 24V и шкаф статического преобразователя (правая сторона)
    make_box("Under_BatteryBox_C", (0.72, 1.55, 0.30), (0.64, 0.95, z_top - 0.18),
             bevel=0.010, mat_name="bogie_grey", col=col, parent=root)
    make_box("Under_ConverterBox_C", (0.72, 1.48, 0.30), (0.64, -0.95, z_top - 0.18),
             bevel=0.010, mat_name="bogie_grey", col=col, parent=root)
    # Шкаф контакторов и пневмокомпрессор (левая сторона)
    make_box("Under_ContactorBox_C", (0.72, 1.62, 0.30), (-0.64, 0.90, z_top - 0.18),
             bevel=0.010, mat_name="chassis_black", col=col, parent=root)
    make_cylinder("Under_AirCompressor_C", radius=0.145, depth=0.68, segments=20, axis="Y",
                  location=(-0.62, -0.58, z_top - 0.19), bevel=0.008,
                  mat_name="cast_iron", col=col, parent=root)
    make_box("Under_CompMount_C", (0.44, 0.74, 0.08), (-0.62, -0.58, z_top - 0.04),
             mat_name="chassis_black", col=col, parent=root)
    # 3 пневматических ресивера (синие цилиндры под центром секции C — отлично читаются на 17_underbody!)
    for idx, (rx, ry) in enumerate([(0.0, 0.75), (0.0, -0.45), (-0.62, -1.45)]):
        make_cylinder(f"Under_AirTank_{idx}", radius=0.115, depth=0.92, segments=20, axis="Y",
                      location=(rx, ry, z_top - 0.17), bevel=0.018,
                      mat_name="livery_drivesim_blue", col=col, parent=root)
        for dy in (-0.30, 0.30):
            make_box(f"Under_AirTankStrap_{idx}_{dy:+.2f}", (0.26, 0.045, 0.16),
                     (rx, ry + dy, z_top - 0.08), mat_name="chassis_black", col=col, parent=root)

    # 3. Подкузовные ящики пускотормозной автоматики между моторными тележками и тележками Якобса
    # (зона Y = +7.40..+5.10 и Y = -5.10..-7.40 — аккуратно между шахтами ступенек дверей, |X| < 0.54!)
    for y_sign, etag in ((1.0, "A"), (-1.0, "B")):
        make_box(f"Under_ControlBox_{etag}", (0.94, 1.85, 0.24),
                 (0.0, y_sign * 6.26, z_top - 0.15), bevel=0.010,
                 mat_name="bogie_grey", col=col, parent=root)
        # Силовой кабельный жгут от центра к моторной тележке
        make_tube_along_points(
            f"Under_MainCable_{etag}",
            [(0.18, y_sign * 3.20, z_top - 0.06),
             (0.18, y_sign * 6.20, z_top - 0.10),
             (0.18, y_sign * 8.40, z_top - 0.08),
             (0.12, y_sign * 9.30, 0.56)],
            radius=0.024, segments=10, samples=14,
            mat_name="rubber_black", col=col, parent=root
        )

        # Защитные рельсоочистители (Bahnräumer) перед передним/задним бампером на уровне колёс!
        y_sweep = y_sign * 11.45
        make_box(f"RailGuardBeam_{etag}", (1.76, 0.085, 0.16),
                 (0.0, y_sweep, 0.24), bevel=0.006, mat_name="chassis_black", col=col, parent=root)
        for sx, st in ((1.0, "R"), (-1.0, "L")):
            make_box(f"RailGuardStrut_{etag}_{st}", (0.08, 0.09, 0.54),
                     (sx * 0.72, y_sweep, 0.50), bevel=0.004, mat_name="chassis_black", col=col, parent=root)


def build_bogies_and_underbody(root):
    """Строит все 4 двухосные тележки (8 осей / 16 колёс 1435 мм) и подкузовное оборудование."""
    col_bog = get_or_create_collection("06_Bogies_Wheels_Brakes")
    col_und = get_or_create_collection("07_Underbody_Equipment")

    bogie_pivs = {}
    all_axles = []
    for idx, yb in enumerate(S.BOGIE_PIVOTS_Y, start=1):
        is_motor = (idx in (1, 4))
        pb, axles = _build_single_bogie(idx, yb, is_motor, col_bog, root)
        bogie_pivs[f"Bogie_{idx}"] = pb
        all_axles.extend(axles)

    _build_underbody_frame_and_equipment(col_und, root)
    return {"bogies": bogie_pivs, "axles": all_axles}
