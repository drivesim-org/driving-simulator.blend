# -*- coding: utf-8 -*-
"""
Крышное высоковольтное оборудование (600V DC) и полупантограф DUEWAG N8C (1986):
- Полупантограф (Einholmstromabnehmer) на 4 фарфоровых изоляторах над секцией A
  с реальной параллелограммной кинематикой подъёма/опускания (привязан к open_hood!);
- Блок тиристорного импульсного преобразователя (Gleichstromsteller / Chopper) с алюминиевыми
  радиаторами охлаждения, конденсаторами, дросселями и открываемой крышкой (open_trunk!);
- Крышные перфорированные кожухи пуско-тормозных резисторов (Bremswiderstände) с фехралевыми решётками;
- Главный быстродействующий выключатель, грозоразрядник, медные шины на изоляторах,
  высоковольтные кабельные перемычки через обе гармошки и вентиляционные короба секций C и B.
"""

import math
import specs as S
from geom_utils import (
    get_or_create_collection, make_empty, make_box, make_cylinder,
    make_strut, make_coil_spring, make_porcelain_insulator, make_tube_along_points,
)


def _build_pantograph(col, root):
    """
    Строит детализированный асимметричный полупантограф (Einholmstromabnehmer) DUEWAG N8C
    на 4 фарфоровых изоляторах.
    Кинематика (open_hood in [0..1]):
    - При open_hood = 0 (сложен): нижняя труба почти горизонтальна (+8°), верхняя рама сложена назад (-16°),
      полоз на Z ≈ 3.82 м.
    - При open_hood = 1 (поднят): нижняя труба +42°, верхняя рама -84° относительно нижней,
      полоз строго горизонтален на Z ≈ 4.35 м!
    """
    yc = S.Y_PANTO_CTR       # +9.200
    z_deck = 3.275           # палуба крыши
    z_frame = S.Z_PANTO_BASE # 3.460

    # 1. Монтажные основания на крыше + 4 ребристых фарфоровых изолятора
    ins_xy = [(-0.50, -0.52), (0.50, -0.52), (-0.50, 0.52), (0.50, 0.52)]
    for idx, (ix, iy) in enumerate(ins_xy):
        # Стальная монтажная тумба, врезанная в палубу крыши (0 floating!)
        make_box(
            f"PantoPad_{idx}", (0.16, 0.16, 0.08),
            (ix, yc + iy, z_deck + 0.01), bevel=0.005,
            mat_name="paint_roof_grey", col=col, parent=root
        )
        make_porcelain_insulator(
            f"PantoInsulator_{idx}", r_core=0.032, r_shed=0.068, height=0.165, n_sheds=4,
            location=(ix, yc + iy, z_deck + 0.115),
            mat_name="porcelain_insulator", col=col, parent=root
        )
        # Верхний металлический фланец изолятора
        make_cylinder(
            f"PantoInsCap_{idx}", radius=0.044, depth=0.025, segments=16, axis="Z",
            location=(ix, yc + iy, z_frame - 0.015),
            mat_name="machined_steel", col=col, parent=root
        )

    # 2. Несущая трубчатая рама основания пантографа (Z = 3.46)
    make_box("PantoBaseRail_L", (0.055, 1.18, 0.055), (-0.50, yc, z_frame),
             bevel=0.005, mat_name="panto_frame_dark", col=col, parent=root)
    make_box("PantoBaseRail_R", (0.055, 1.18, 0.055), ( 0.50, yc, z_frame),
             bevel=0.005, mat_name="panto_frame_dark", col=col, parent=root)
    make_box("PantoBaseCross_F", (1.06, 0.065, 0.055), (0.0, yc + 0.52, z_frame),
             bevel=0.005, mat_name="panto_frame_dark", col=col, parent=root)
    make_box("PantoBaseCross_R", (1.06, 0.065, 0.055), (0.0, yc - 0.52, z_frame),
             bevel=0.005, mat_name="panto_frame_dark", col=col, parent=root)
    make_box("PantoBaseCross_M", (1.04, 0.060, 0.050), (0.0, yc - 0.14, z_frame),
             bevel=0.004, mat_name="panto_frame_dark", col=col, parent=root)

    # 2 мощные подъёмные пружины и приводной цилиндр на раме основания
    for sx, st in ((1.0, "R"), (-1.0, "L")):
        make_coil_spring(
            f"PantoDriveSpring_{st}", radius=0.036, wire_radius=0.007, height=0.46, turns=8.0,
            location=(sx * 0.24, yc + 0.16, z_frame + 0.045),
            rotation=(math.pi * 0.5, 0.0, 0.0),
            mat_name="panto_red", col=col, parent=root
        )
        make_box(f"PantoSpringMount_{st}", (0.06, 0.06, 0.09),
                 (sx * 0.24, yc + 0.42, z_frame + 0.035), bevel=0.004,
                 mat_name="panto_frame_dark", col=col, parent=root)
    make_cylinder(
        "PantoPneumoCyl", radius=0.048, depth=0.38, segments=16, axis="Y",
        location=(0.0, yc + 0.22, z_frame + 0.045),
        mat_name="cast_aluminum", col=col, parent=root
    )
    # Подшипниковые опоры главного вала нижней штанги (Y = yc - 0.46)
    y_piv1 = yc - 0.46
    z_piv1 = z_frame + 0.055
    for sx, st in ((1.0, "R"), (-1.0, "L")):
        make_box(f"PantoShaftBrk_{st}", (0.065, 0.09, 0.11),
                 (sx * 0.44, y_piv1, z_frame + 0.035), bevel=0.005,
                 mat_name="panto_frame_dark", col=col, parent=root)

    # 3. АНИМИРУЕМАЯ НИЖНЯЯ ШТАНГА (Piv_Panto_Lower -> поворачивается вокруг X!)
    # Локально вдоль +Y длиной L1 = 1.18 м!
    # При rot_x = +alpha (подъём к +Z): конец (0, L1, 0) идёт в (0, L1*cos(a), L1*sin(a))!
    L1 = S.PANTO_ARM_L1
    L2 = S.PANTO_ARM_L2
    piv_low = make_empty("Piv_Panto_Lower", (0.0, y_piv1, z_piv1), col=col, parent=root, size=0.12)
    make_cylinder("PantoLowerShaft", radius=0.032, depth=0.94, segments=16, axis="X",
                  location=(0.0, 0.0, 0.0), mat_name="machined_steel", col=col, parent=piv_low)
    # Мощная главная балка-труба нижней штанги + раскосы у основания
    make_cylinder("PantoLowerMainArm", radius=0.030, depth=L1, segments=16, axis="Y",
                  location=(0.0, L1 * 0.5, 0.0), mat_name="panto_frame_dark", col=col, parent=piv_low)
    make_strut("PantoLowerBrace_L", (-0.34, 0.0, 0.0), (-0.02, 0.48, 0.0), radius=0.016,
               mat_name="panto_frame_dark", col=col, parent=piv_low, extend=0.02)
    make_strut("PantoLowerBrace_R", ( 0.34, 0.0, 0.0), ( 0.02, 0.48, 0.0), radius=0.016,
               mat_name="panto_frame_dark", col=col, parent=piv_low, extend=0.02)
    # Параллельная тяга управления (чуть сбоку)
    make_strut("PantoParallelRod", (0.14, 0.0, 0.04), (0.14, L1, 0.04), radius=0.011,
               mat_name="machined_steel", col=col, parent=piv_low)
    # Колено-шарнир на конце нижней штанги
    make_cylinder("PantoElbowPin", radius=0.036, depth=0.28, segments=16, axis="X",
                  location=(0.0, L1, 0.0), mat_name="panto_red", col=col, parent=piv_low)

    # 4. АНИМИРУЕМАЯ ВЕРХНЯЯ V-РАМА (Piv_Panto_Upper на (0, L1, 0) -> тянется назад в -Y длиной L2!)
    piv_up = make_empty("Piv_Panto_Upper", (0.0, L1, 0.0), col=col, parent=piv_low, size=0.12)
    # Две расходящиеся верхние трубы к головке полоза (X = ±0.08 -> ±0.34)
    make_strut("PantoUpperArm_L", (-0.09, 0.0, 0.02), (-0.36, -L2, 0.02), radius=0.016,
               mat_name="panto_frame_dark", col=col, parent=piv_up, extend=0.02)
    make_strut("PantoUpperArm_R", ( 0.09, 0.0, 0.02), ( 0.36, -L2, 0.02), radius=0.016,
               mat_name="panto_frame_dark", col=col, parent=piv_up, extend=0.02)
    # Поперечные распорки жёсткости верхней рамы
    make_strut("PantoUpperCross1", (-0.18, -L2 * 0.35, 0.02), (0.18, -L2 * 0.35, 0.02), radius=0.011,
               mat_name="panto_frame_dark", col=col, parent=piv_up)
    make_strut("PantoUpperCross2", (-0.28, -L2 * 0.72, 0.02), (0.28, -L2 * 0.72, 0.02), radius=0.011,
               mat_name="panto_frame_dark", col=col, parent=piv_up)

    # 5. АНИМИРУЕМАЯ ГОЛОВКА ПОЛОЗА (Piv_Panto_Head на (0, -L2, 0.02) — всегда горизонтальна!)
    piv_head = make_empty("Piv_Panto_Head", (0.0, -L2, 0.02), col=col, parent=piv_up, size=0.12)
    # Ось каретки + 2 пружинных амортизатора полоза
    make_cylinder("PantoHeadAxle", radius=0.018, depth=0.78, segments=14, axis="X",
                  location=(0.0, 0.0, 0.0), mat_name="machined_steel", col=col, parent=piv_head)
    for sx, st in ((1.0, "R"), (-1.0, "L")):
        make_box(f"PantoHeadRockArm_{st}", (0.026, 0.28, 0.042),
                 (sx * 0.36, 0.0, 0.045), bevel=0.004,
                 mat_name="brushed_aluminum", col=col, parent=piv_head)
        # Малые пружины прижатия полоза
        make_cylinder(f"PantoHeadSpring_{st}", radius=0.016, depth=0.06, segments=10, axis="Z",
                      location=(sx * 0.36, 0.0, 0.022), mat_name="panto_red", col=col, parent=piv_head)

    # 2 параллельных токосъёмных полоза с угольными вставками и загнутыми алюминиевыми рогами!
    for sy, stag in ((0.12, "F"), (-0.12, "R")):
        # Алюминиевый держатель полоза
        make_box(f"PantoStripCarrier_{stag}", (1.06, 0.042, 0.022),
                 (0.0, sy, 0.072), bevel=0.003,
                 mat_name="brushed_aluminum", col=col, parent=piv_head)
        # Графитовая (угольная) контактная накладка
        make_box(f"PantoCarbonStrip_{stag}", (1.02, 0.036, 0.018),
                 (0.0, sy, 0.090), bevel=0.003,
                 mat_name="carbon_strip", col=col, parent=piv_head)
        # Загнутые вниз боковые рога токоприёмника (X от ±0.52 до ±0.78)
        for sx, xt in ((1.0, "R"), (-1.0, "L")):
            horn_pts = [
                (sx * 0.51, sy, 0.076),
                (sx * 0.62, sy, 0.068),
                (sx * 0.72, sy, 0.032),
                (sx * 0.78, sy, -0.045),
            ]
            make_tube_along_points(
                f"PantoHorn_{stag}_{xt}", horn_pts, radius=0.011, segments=10, samples=12,
                mat_name="brushed_aluminum", col=col, parent=piv_head
            )
    # Соединительные дужки концов рогов (как на фото c05 и c08!)
    for sx, xt in ((1.0, "R"), (-1.0, "L")):
        make_strut(f"PantoHornTie_{xt}", (sx * 0.76, -0.12, -0.035), (sx * 0.76, 0.12, -0.035),
                   radius=0.010, segments=8, mat_name="brushed_aluminum", col=col, parent=piv_head)

    return {"lower": piv_low, "upper": piv_up, "head": piv_head}


def _build_hv_chopper_and_resistors(col, root):
    """
    Строит крышное высоковольтное оборудование (для 14_engine_bay.jpg):
    - Тиристорный преобразователь (Gleichstromsteller / Chopper) на секции A (Y = 10.3..11.8) с открываемой крышкой;
    - Главный выключатель и грозоразрядник + медная высоковольтная шина на изоляторах;
    - Пуско-тормозные резисторные ящики (Y = 4.2..7.8) с видимыми внутри фехралевыми решётками;
    - Высоковольтные кабельные перемычки через гармошки и крышные короба секций C и B.
    """
    z_deck = 3.275

    # 1. ГЛАВНЫЙ ВЫКЛЮЧАТЕЛЬ И ГРОЗОРАЗРЯДНИК рядом с пантографом (Y = 8.15)
    make_box("HV_MainBreakerBox", (0.58, 0.56, 0.24), (0.0, 8.15, z_deck + 0.11),
             bevel=0.010, mat_name="paint_roof_grey", col=col, parent=root)
    make_porcelain_insulator("HV_SurgeArrester", r_core=0.030, r_shed=0.062, height=0.22, n_sheds=5,
                             location=(-0.44, 8.15, z_deck + 0.12), mat_name="porcelain_insulator", col=col, parent=root)
    make_box("HV_SurgeBase", (0.14, 0.14, 0.05), (-0.44, 8.15, z_deck + 0.01),
             mat_name="chassis_black", col=col, parent=root)

    # Медная высоковольтная шина 600V DC: от пантографа -> выключатель -> chopper и резисторы!
    bus_pts = [
        (-0.48, 8.68, 3.46),
        (-0.44, 8.42, 3.44),
        (-0.44, 8.15, 3.50),
        (-0.18, 8.15, 3.52),
        (-0.18, 7.65, 3.48),
    ]
    make_tube_along_points("HV_CopperBus_Main", bus_pts, radius=0.014, segments=10, samples=16,
                           mat_name="copper_busbar", col=col, parent=root, smooth_curve=False)
    # Вторая ветка медной шины вперёд от пантографа к тиристорному блоку Chopper (Y = 9.72..10.55)
    bus_fwd = [
        (0.48, 9.72, 3.46),
        (0.48, 10.12, 3.46),
        (0.32, 10.42, 3.44),
    ]
    make_tube_along_points("HV_CopperBus_Chopper", bus_fwd, radius=0.014, segments=10, samples=12,
                           mat_name="copper_busbar", col=col, parent=root, smooth_curve=False)
    make_porcelain_insulator("HV_BusSupportIns", r_core=0.022, r_shed=0.048, height=0.14, n_sheds=3,
                             location=(0.48, 10.08, z_deck + 0.10), mat_name="porcelain_insulator", col=col, parent=root)
    make_box("HV_BusSupportPad", (0.11, 0.11, 0.05), (0.48, 10.08, z_deck + 0.01),
             mat_name="chassis_black", col=col, parent=root)

    # 2. ТИРИСТОРНЫЙ ИМПУЛЬСНЫЙ ПРЕОБРАЗОВАТЕЛЬ (CHOPPER N8C) на крыше секции A (Y = 10.35..11.95)
    # Корпус ящика chopper (открытый сверху внутри с рёбрами радиаторов и тиристорными модулями!)
    yc_ch = 11.15
    make_box("Chopper_BaseTray", (1.28, 1.56, 0.06), (0.0, yc_ch, z_deck + 0.02),
             bevel=0.006, mat_name="bogie_grey", col=col, parent=root)
    # Боковые стенки корпуса с алюминиевыми рёбрами радиатора!
    for sx, st in ((1.0, "R"), (-1.0, "L")):
        make_box(f"Chopper_SideWall_{st}", (0.05, 1.54, 0.24),
                 (sx * 0.61, yc_ch, z_deck + 0.14), bevel=0.004,
                 mat_name="paint_roof_grey", col=col, parent=root)
        # 14 вертикальных алюминиевых рёбер охлаждения силовых тиристоров снаружи!
        for k in range(14):
            yk = yc_ch - 0.66 + k * 0.102
            make_box(f"Chopper_Fin_{st}_{k}", (0.07, 0.016, 0.21),
                     (sx * 0.665, yk, z_deck + 0.14), bevel=0.002,
                     mat_name="chopper_heatsink", col=col, parent=root)
    # Передняя и задняя торцевые стенки
    for ey, et in ((yc_ch + 0.76, "F"), (yc_ch - 0.76, "R")):
        make_box(f"Chopper_EndWall_{et}", (1.26, 0.05, 0.24),
                 (0.0, ey, z_deck + 0.14), bevel=0.004,
                 mat_name="paint_roof_grey", col=col, parent=root)

    # Внутренняя начинка Chopper (видна при открытой крышке open_trunk!):
    # 3 силовых тиристорных модуля с медными шинами + 2 массивных дросселя + 4 высоковольтных конденсатора!
    for k in range(3):
        yk = yc_ch - 0.44 + k * 0.44
        make_box(f"Chopper_ThyristorMod_{k}", (0.42, 0.30, 0.16),
                 (-0.26, yk, z_deck + 0.12), bevel=0.006,
                 mat_name="chopper_heatsink", col=col, parent=root)
        make_box(f"Chopper_ThyristorBus_{k}", (0.38, 0.04, 0.025),
                 (-0.26, yk, z_deck + 0.21), bevel=0.003,
                 mat_name="copper_busbar", col=col, parent=root)
    # Силовой дроссель (медная катушка на шихтованном сердечнике)
    make_cylinder("Chopper_InductorCoil", radius=0.14, depth=0.34, segments=22, axis="Y",
                  location=(0.30, yc_ch - 0.28, z_deck + 0.14), mat_name="copper_winding", col=col, parent=root)
    make_box("Chopper_InductorCore", (0.20, 0.42, 0.18),
             (0.30, yc_ch - 0.28, z_deck + 0.13), bevel=0.005,
             mat_name="stator_laminations", col=col, parent=root)
    # 4 высоковольтных фильтровых конденсатора (цилиндры)
    for k, (cx, cy) in enumerate([(0.20, 0.26), (0.42, 0.26), (0.20, 0.52), (0.42, 0.52)]):
        make_cylinder(f"Chopper_Cap_{k}", radius=0.072, depth=0.19, segments=16, axis="Z",
                      location=(cx, yc_ch + cy, z_deck + 0.13), mat_name="livery_drivesim_blue", col=col, parent=root)

    # Открываемая верхняя сервисная крышка ящика Chopper (привязана к open_trunk!)
    piv_chopper_lid = make_empty("Piv_Chopper_Lid", (-0.62, yc_ch, z_deck + 0.265), col=col, parent=root)
    make_box("Chopper_LidPanel", (1.30, 1.58, 0.032), (0.62, 0.0, 0.012),
             bevel=0.006, mat_name="paint_roof_grey", col=col, parent=piv_chopper_lid)
    # Вентиляционные прорези/накладка сверху крышки + жёлтый высоковольтный знак
    make_box("Chopper_LidVent", (0.72, 1.12, 0.018), (0.62, 0.0, 0.032),
             bevel=0.004, mat_name="trim_black_matte", col=col, parent=piv_chopper_lid)
    make_box("Chopper_WarnSign", (0.24, 0.24, 0.010), (0.98, 0.54, 0.030),
             bevel=0.002, mat_name="paint_door_yellow", col=col, parent=piv_chopper_lid)

    # 3. ПУСКО-ТОРМОЗНЫЕ РЕЗИСТОРНЫЕ ЯЩИКИ (Bremswiderstände) на крыше секции A (Y = 4.10..7.70)
    for idx, yr in enumerate((6.85, 5.10)):
        # Каркас ящика с защитными боковыми жалюзи
        make_box(f"ResBox_Base_{idx}", (1.24, 1.48, 0.055), (0.0, yr, z_deck + 0.02),
                 bevel=0.005, mat_name="bogie_grey", col=col, parent=root)
        for sx, st in ((1.0, "R"), (-1.0, "L")):
            make_box(f"ResBox_Side_{idx}_{st}", (0.045, 1.46, 0.24),
                     (sx * 0.60, yr, z_deck + 0.14), bevel=0.004,
                     mat_name="paint_roof_grey", col=col, parent=root)
        for ey, et in ((yr + 0.72, "F"), (yr - 0.72, "R")):
            make_box(f"ResBox_End_{idx}_{et}", (1.22, 0.045, 0.24),
                     (0.0, ey, z_deck + 0.14), bevel=0.004,
                     mat_name="paint_roof_grey", col=col, parent=root)
        # 10 открытых рядов фехралевых ленточных тормозных резисторов внутри (эффектно видно в 14_engine_bay!)
        for k in range(10):
            yk = yr - 0.58 + k * 0.128
            make_box(f"ResGrid_{idx}_{k}", (1.04, 0.036, 0.17),
                     (0.0, yk, z_deck + 0.135), bevel=0.003,
                     mat_name="resistor_grid", col=col, parent=root)
        # Поперечные защитные решётки сверху + керамические шины
        for sx in (-0.36, 0.0, 0.36):
            make_box(f"ResTopBar_{idx}_{sx:+.2f}", (0.036, 1.46, 0.026),
                     (sx, yr, z_deck + 0.255), bevel=0.003,
                     mat_name="trim_black_matte", col=col, parent=root)

    # 4. КРЫШНОЕ ОБОРУДОВАНИЕ СРЕДНЕЙ СЕКЦИИ C (Y = -2.40..+2.40) И СЕКЦИИ B (Y = -4.20..-11.80)
    # 2 крышных блока вентиляции / вспомогательных преобразователей на секции C
    for idx, yc_box in enumerate((1.25, -1.25)):
        make_box(f"RoofUnit_C_{idx}", (1.22, 1.72, 0.22), (0.0, yc_box, z_deck + 0.10),
                 bevel=0.014, mat_name="paint_roof_grey", col=col, parent=root)
        make_box(f"RoofUnit_C_Grille_{idx}", (0.86, 1.32, 0.028), (0.0, yc_box, z_deck + 0.215),
                 bevel=0.004, mat_name="trim_black_matte", col=col, parent=root)

    # Оборудование на крыше секции B (тормозные резисторы 2-й моторной тележки + дефлекторы вентиляции!)
    for idx, yb_box in enumerate((-5.20, -7.80, -10.40)):
        make_box(f"RoofUnit_B_{idx}", (1.18, 1.65, 0.21), (0.0, yb_box, z_deck + 0.095),
                 bevel=0.014, mat_name="paint_roof_grey", col=col, parent=root)
        make_box(f"RoofUnit_B_Grille_{idx}", (0.82, 1.28, 0.026), (0.0, yb_box, z_deck + 0.205),
                 bevel=0.004, mat_name="trim_black_matte", col=col, parent=root)

    # Непрерывный крышный кабельный короб по всей длине каждой секции + гибкие дуговые кабели через обе гармошки!
    for sec, y0, y1 in (("A", 3.62, 12.10), ("C", -2.78, 2.78), ("B", -12.10, -3.62)):
        make_box(f"RoofCableDuct_{sec}", (0.14, y1 - y0, 0.065),
                 (-0.58, 0.5 * (y0 + y1), z_deck + 0.025),
                 bevel=0.006, mat_name="trim_black_matte", col=col, parent=root)

    # Гибкие высоковольтные кабели-перемычки через узлы сочленения A-C и C-B (3 параллельных кабеля на дуге!)
    for art_tag, y_art in (("AC", S.Y_ART_AC), ("CB", S.Y_ART_CB)):
        for k, x_off in enumerate((-0.62, -0.56, -0.50)):
            pts_c = [
                (x_off, y_art + 0.44, z_deck + 0.03),
                (x_off, y_art + 0.22, z_deck + 0.17),
                (x_off, y_art,        z_deck + 0.21),
                (x_off, y_art - 0.22, z_deck + 0.17),
                (x_off, y_art - 0.44, z_deck + 0.03),
            ]
            make_tube_along_points(
                f"ArtHVCable_{art_tag}_{k}", pts_c, radius=0.016, segments=10, samples=16,
                mat_name="rubber_black", col=col, parent=root
            )

    return piv_chopper_lid


def build_roof_and_pantograph(root):
    """Строит полупантограф и всё высоковольтное крышное оборудование DUEWAG N8C."""
    col_roof = get_or_create_collection("05_Roof_HV_Pantograph")
    panto_pivs = _build_pantograph(col_roof, root)
    chopper_lid_piv = _build_hv_chopper_and_resistors(col_roof, root)
    return {"panto": panto_pivs, "chopper_lid": chopper_lid_piv}
