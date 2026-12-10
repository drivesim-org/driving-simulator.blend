# -*- coding: utf-8 -*-
"""
Модуль шасси, дуплексной трубчатой рамы, подвесок, подножек и подседельного отсека
классического дорожного мотоцикла 650cc (`generic_motorcycle`, DriveSim Moto DS-650):
1. Пространственная стальная трубчатая дуплексная рама (рулевой стакан 25°, хребтовые трубы,
   дуплексная колыбель двигателя, литые пластины маятника, подрамник хвоста, косынки, кронштейны ДВС).
2. Хромированные учебные дуги защиты двигателя автошколы (`Sturzbügel`).
3. Телескопическая передняя вилка (угол кастера 25°): верхняя и нижняя алюминиевые траверсы,
   рулевой вал с подшипниками, 2 хромированных пера Ø41 мм, 2 нижних алюминиевых стакана, ось колеса.
4. Задняя подвеска: коробчатый алюминиевый маятник, натяжители цепи, нижняя рычажная прогрессия
   и центральный моноамортизатор с КРАСНОЙ спиральной пружиной!
5. Подножки: боковая (`open_door_FL`), центральная (`open_door_FR`), водительские с лапкой КПП
   и педалью заднего тормоза, складные пассажирские (`open_door_RL` / `open_door_RR`).
6. Подседельный отсек (виден в `13_trunk_open.jpg` при поднятом сиденье):
   поддон, АКБ 12V 12Ah AGM с клеммами и проводами, блок предохранителей с цветными флажками,
   реле стартера, регулятор напряжения и жёлтый чехол с набором ключей!
"""

import math
import bpy
from mathutils import Vector

import specs as S
from geom_utils import (
    get_or_create_collection, make_empty, make_box, make_beam, make_rod,
    make_cylinder, make_hollow_cylinder, make_tube_along_points, make_coil_spring,
    make_extruded_polygon_2d, make_uv_plate,
)


def build_frame_and_suspension(root):
    col_frame = get_or_create_collection("01_Frame_CrashBars_Stands")
    col_fork  = get_or_create_collection("02_Front_Fork_Steering")
    col_rear  = get_or_create_collection("03_Rear_Swingarm_MonoShock")
    col_bay   = get_or_create_collection("04_Underseat_Battery_Tools")

    pivots = {}

    # =========================================================================
    # 1. РУЛЕВАЯ КОЛОНКА (25°) И УЗЕЛ ПОВОРОТА ВИЛКИ (Steer_Rake -> Steer_Turn)
    # =========================================================================
    steer_rake = make_empty(
        "Steer_Rake_Pivot",
        location=(0.0, S.Y_STEER_PIVOT, S.Z_STEER_PIVOT),
        rotation=(S.RAKE_RAD, 0.0, 0.0),
        col=col_fork, parent=root, size=0.06
    )
    steer_turn = make_empty(
        "Steer_Turn_Pivot",
        location=(0.0, 0.0, 0.0),
        rotation=(0.0, 0.0, 0.0),
        col=col_fork, parent=steer_rake, size=0.06
    )
    pivots["Steer_Rake"] = steer_rake
    pivots["Steer_Turn"] = steer_turn

    # Стальной стакан рулевой колонки рамы (неподвижен на Steer_Rake!)
    make_hollow_cylinder(
        "Frame_Headstock_Tube", r_outer=0.030, r_inner=0.017, depth=0.172,
        segments=32, axis="Z", location=(0.0, 0.0, 0.005),
        mat_name="frame_graphite", col=col_frame, parent=steer_rake
    )
    # Чашки конических рулевых подшипников сверху и снизу стакана
    for tag, zl in (("Top", 0.092), ("Bot", -0.082)):
        make_cylinder(
            f"Frame_Headstock_BearingCup_{tag}", radius=0.032, depth=0.014,
            segments=28, axis="Z", location=(0.0, 0.0, zl), bevel=0.002,
            mat_name="machined_steel", col=col_frame, parent=steer_rake
        )

    # =========================================================================
    # 2. ПРОСТРАНСТВЕННАЯ ДУПЛЕКСНАЯ ТРУБЧАТАЯ РАМА (Double-Cradle Steel Frame)
    # =========================================================================
    hs_top = S.steer_local_to_world(0.0, -0.015, +0.065)
    hs_mid = S.steer_local_to_world(0.0, -0.012, -0.005)
    hs_bot = S.steer_local_to_world(0.0, -0.010, -0.068)

    # Центральная верхняя хребтовая труба (Backbone) от рулевого стакана к узлу бака/амортизатора
    make_tube_along_points(
        "Frame_Backbone_Main",
        [hs_top, (0.0, 0.25, 0.855), (0.0, 0.02, 0.785), (0.0, -0.170, 0.715), (0.0, -0.220, 0.620)],
        radius=0.022, segments=18, samples=26, mat_name="frame_graphite", col=col_frame, parent=root
    )
    # Усилительная косынка у рулевого стакана
    gusset_pts = [
        (hs_top[1] + 0.01, hs_top[2]),
        (hs_bot[1] + 0.01, hs_bot[2]),
        (0.28, 0.74),
        (0.24, 0.84),
    ]
    make_extruded_polygon_2d(
        "Frame_Headstock_Gusset", gusset_pts, depth=0.036, axis="X", bevel=0.003,
        mat_name="frame_graphite", col=col_frame, parent=root
    )

    # Симметричные левые/правые трубы дуплексной рамы, подрамника и литые пластины оси маятника
    for side, sgn in (("L", -1.0), ("R", +1.0)):
        # Верхняя боковая труба рамы (от рулевого стакана вдоль рамы к пластине маятника)
        make_tube_along_points(
            f"Frame_UpperRail_{side}",
            [
                (sgn * 0.020, hs_top[1] - 0.010, hs_top[2] - 0.018),
                (sgn * 0.105, 0.24, 0.805),
                (sgn * 0.132, 0.00, 0.720),
                (sgn * 0.138, -0.175, 0.575),
                (sgn * 0.136, -0.175, S.Z_SWING_PIVOT),
            ],
            radius=0.0175, segments=16, samples=28, mat_name="frame_graphite", col=col_frame, parent=root
        )

        # Передняя нисходящая и нижняя дуплексная труба колыбели (Double Cradle!)
        make_tube_along_points(
            f"Frame_CradleTube_{side}",
            [
                (sgn * 0.020, hs_bot[1], hs_bot[2]),
                (sgn * 0.118, 0.375, 0.650),
                (sgn * 0.128, 0.345, 0.420),
                (sgn * 0.125, 0.265, 0.235),
                (sgn * 0.125, 0.040, 0.215),
                (sgn * 0.128, -0.155, 0.230),
                (sgn * 0.136, -0.175, S.Z_SWING_PIVOT),
            ],
            radius=0.0165, segments=16, samples=34, mat_name="frame_graphite", col=col_frame, parent=root
        )

        # Диагональная распорка жёсткости (между верхней и передней трубой)
        make_rod(
            f"Frame_FrontBrace_{side}",
            (sgn * 0.088, 0.28, 0.78), (sgn * 0.120, 0.35, 0.56),
            radius=0.011, segments=12, mat_name="frame_graphite", col=col_frame, parent=root
        )

        # Литая алюминиево-графитовая пластина оси маятника и крепления подножек водителя!
        plate_pts = [
            (-0.115, 0.535),
            (-0.150, 0.605),
            (-0.235, 0.565),
            (-0.240, 0.310),
            (-0.165, 0.255),
            (-0.115, 0.275),
        ]
        make_extruded_polygon_2d(
            f"Frame_PivotPlate_{side}", plate_pts, depth=0.022, axis="X", bevel=0.003,
            location=(sgn * 0.138, 0.0, 0.0),
            mat_name="aluminum_satin", col=col_frame, parent=root
        )
        # Пяточная защитная пластина (Heel Guard) у подножки водителя
        heel_pts = [
            (-0.195, 0.320), (-0.250, 0.320), (-0.295, 0.385), (-0.230, 0.415)
        ]
        make_extruded_polygon_2d(
            f"Frame_HeelGuard_{side}", heel_pts, depth=0.006, axis="X", bevel=0.0015,
            location=(sgn * 0.152, 0.0, 0.0),
            mat_name="aluminum_machined", col=col_frame, parent=root
        )

        # Верхняя труба подрамника хвоста (Rear Subframe Top)
        make_tube_along_points(
            f"Frame_SubframeTop_{side}",
            [
                (sgn * 0.132, -0.150, 0.695),
                (sgn * 0.122, -0.340, 0.720),
                (sgn * 0.112, -0.600, 0.770),
                (sgn * 0.095, -0.845, 0.818),
            ],
            radius=0.0135, segments=14, samples=22, mat_name="frame_graphite", col=col_frame, parent=root
        )
        # Нижний подкос подрамника хвоста (Rear Subframe Lower Strut)
        make_tube_along_points(
            f"Frame_SubframeLower_{side}",
            [
                (sgn * 0.136, -0.185, 0.425),
                (sgn * 0.124, -0.420, 0.565),
                (sgn * 0.105, -0.715, 0.765),
                (sgn * 0.095, -0.835, 0.812),
            ],
            radius=0.012, segments=14, samples=20, mat_name="frame_graphite", col=col_frame, parent=root
        )
        # Вертикальная стойка подрамника (под АКБ)
        make_rod(
            f"Frame_SubframePost_{side}",
            (sgn * 0.120, -0.415, 0.560), (sgn * 0.118, -0.415, 0.732),
            radius=0.0095, segments=12, mat_name="frame_graphite", col=col_frame, parent=root
        )

        # --- ХРОМИРОВАННЫЕ УЧЕБНЫЕ ДУГИ БЕЗОПАСНОСТИ АВТОШКОЛЫ (STURZBÜGEL / CRASH BARS!) ---
        make_tube_along_points(
            f"CrashBar_Sturzbuegel_{side}",
            [
                (sgn * 0.122, 0.345, 0.520),
                (sgn * 0.245, 0.305, 0.515),
                (sgn * 0.278, 0.170, 0.455),
                (sgn * 0.274, 0.030, 0.340),
                (sgn * 0.240, -0.025, 0.248),
                (sgn * 0.125, -0.025, 0.222),
            ],
            radius=0.0135, segments=18, samples=34, mat_name="chrome", col=col_frame, parent=root
        )
        # Хомуты-фланцы крепления дуг автошколы к раме + резиновый слайдер-накладка сбоку!
        make_cylinder(
            f"CrashBar_ClampTop_{side}", radius=0.021, depth=0.026, segments=16, axis="Y",
            location=(sgn * 0.125, 0.345, 0.520), mat_name="chrome", col=col_frame, parent=root
        )
        make_cylinder(
            f"CrashBar_ClampBot_{side}", radius=0.020, depth=0.026, segments=16, axis="X",
            location=(sgn * 0.130, -0.025, 0.222), mat_name="chrome", col=col_frame, parent=root
        )
        # Защитный чёрный резиновый слайдер на наружном изгибе дуги
        make_cylinder(
            f"CrashBar_Slider_{side}", radius=0.019, depth=0.048, segments=18, axis="Y",
            location=(sgn * 0.276, 0.145, 0.438), rotation=(math.radians(-38.0), 0.0, 0.0),
            bevel=0.003, mat_name="rubber_black", col=col_frame, parent=root
        )
        # Средняя перемычка дуги к верхнему креплению ДВС
        make_rod(
            f"CrashBar_InnerStay_{side}",
            (sgn * 0.268, 0.195, 0.472), (sgn * 0.125, 0.195, 0.465),
            radius=0.010, segments=14, mat_name="chrome", col=col_frame, parent=root
        )

    # Поперечины дуплексной рамы и подрамника (связывают левую и правую половины!)
    crossmembers = [
        ("FrontUpper", (-0.124, 0.352, 0.580), (+0.124, 0.352, 0.580), 0.012),
        ("FrontLower", (-0.126, 0.265, 0.235), (+0.126, 0.265, 0.235), 0.014),
        ("MidLower",   (-0.126, 0.040, 0.215), (+0.126, 0.040, 0.215), 0.014),
        ("RearLower",  (-0.128, -0.150, 0.230),(+0.128, -0.150, 0.230),0.014),
        ("ShockTop",   (-0.136, -0.205, 0.625),(+0.136, -0.205, 0.625),0.016),
        ("TankHinge",  (-0.130, S.Y_TANK_PIVOT, 0.720),(+0.130, S.Y_TANK_PIVOT, 0.720), 0.014),
        ("SubMid",     (-0.118, -0.450, 0.742),(+0.118, -0.450, 0.742),0.012),
        ("SubRear",    (-0.100, -0.775, 0.805),(+0.100, -0.775, 0.805),0.012),
        ("SubEnd",     (-0.095, -0.842, 0.815),(+0.095, -0.842, 0.815),0.011),
    ]
    for cname, p1, p2, r in crossmembers:
        make_rod(f"Frame_Cross_{cname}", p1, p2, radius=r, segments=14,
                 mat_name="frame_graphite", col=col_frame, parent=root)

    # Кронштейны крепления ДВС к раме (гарантируют 100% жёсткую связь ДВС ↔ Рама!)
    for side, sgn in (("L", -1.0), ("R", +1.0)):
        make_beam(f"Frame_EngMount_Front_{side}", (sgn * 0.128, 0.328, 0.365), (sgn * 0.095, 0.165, 0.365),
                  width=0.016, height=0.036, mat_name="frame_graphite", col=col_frame, parent=root)
        make_beam(f"Frame_EngMount_Top_{side}",   (sgn * 0.126, 0.150, 0.685), (sgn * 0.088, 0.145, 0.615),
                  width=0.014, height=0.032, mat_name="frame_graphite", col=col_frame, parent=root)
        make_beam(f"Frame_EngMount_Rear_{side}",  (sgn * 0.134, -0.145, 0.440),(sgn * 0.095, -0.110, 0.425),
                  width=0.016, height=0.038, mat_name="frame_graphite", col=col_frame, parent=root)
        make_beam(f"Frame_EngMount_Bot_{side}",   (sgn * 0.126, -0.055, 0.220),(sgn * 0.090, -0.045, 0.285),
                  width=0.016, height=0.036, mat_name="frame_graphite", col=col_frame, parent=root)

    # =========================================================================
    # 3. ТЕЛЕСКОПИЧЕСКАЯ ПЕРЕДНЯЯ ВИЛКА (ВСЕ ДЕТАЛИ НА Steer_Turn_Pivot!)
    # =========================================================================
    # Рулевой вал (внутри рулевого стакана!) и центральная гайка верхней траверсы
    make_cylinder(
        "Fork_SteeringStem", radius=0.0185, depth=0.225, segments=24, axis="Z",
        location=(0.0, 0.0, 0.005), mat_name="machined_steel", col=col_fork, parent=steer_turn
    )
    make_cylinder(
        "Fork_StemNut_Top", radius=0.016, depth=0.014, segments=6, axis="Z",
        location=(0.0, 0.0, S.ZLOC_UPPER_TRIPLE + 0.016), bevel=0.0015,
        mat_name="chrome", col=col_fork, parent=steer_turn
    )

    # Верхняя и нижняя фрезерованные алюминиевые траверсы (Triple Clamps)
    def build_triple_clamp(name_prefix, z_loc, thick, mat):
        # Трапециевидная мостовая пластина, охватывающая рулевой вал и оба пера
        pts = [
            (-S.FORK_HALF_SP - 0.025, S.FORK_OFFSET - 0.014),
            (-S.FORK_HALF_SP - 0.025, S.FORK_OFFSET + 0.024),
            (-0.036,                  S.FORK_OFFSET + 0.030),
            (+0.036,                  S.FORK_OFFSET + 0.030),
            (+S.FORK_HALF_SP + 0.025, S.FORK_OFFSET + 0.024),
            (+S.FORK_HALF_SP + 0.025, S.FORK_OFFSET - 0.014),
            (+0.028,                 -0.026),
            (-0.028,                 -0.026),
        ]
        make_extruded_polygon_2d(
            f"{name_prefix}_Plate", pts, depth=thick, axis="Z", bevel=0.003,
            location=(0.0, 0.0, z_loc), mat_name=mat, col=col_fork, parent=steer_turn
        )
        # Стяжные хомуты вокруг каждого пера с болтами
        for side, sgn in (("L", -1.0), ("R", +1.0)):
            make_cylinder(
                f"{name_prefix}_Clamp_{side}", radius=S.FORK_TUBE_R + 0.0085, depth=thick + 0.008,
                segments=24, axis="Z", location=(sgn * S.FORK_HALF_SP, S.FORK_OFFSET, z_loc),
                bevel=0.002, mat_name=mat, col=col_fork, parent=steer_turn
            )
            make_cylinder(
                f"{name_prefix}_PinchBolt_{side}", radius=0.005, depth=0.026,
                segments=6, axis="Y", location=(sgn * (S.FORK_HALF_SP + 0.024), S.FORK_OFFSET - 0.006, z_loc),
                mat_name="chrome", col=col_fork, parent=steer_turn
            )

    build_triple_clamp("Fork_UpperTriple", S.ZLOC_UPPER_TRIPLE, 0.024, "aluminum_satin")
    build_triple_clamp("Fork_LowerTriple", S.ZLOC_LOWER_TRIPLE, 0.034, "frame_graphite")

    # Два хромированных пера Ø41 мм, 2 нижних алюминиевых стакана, сальники и кронштейны суппортов!
    for side, sgn in (("L", -1.0), ("R", +1.0)):
        xf = sgn * S.FORK_HALF_SP
        yf = S.FORK_OFFSET
        # Верхнее хромированное перо (от верхней траверсы внутрь нижнего стакана)
        z_tube_top = S.ZLOC_FORK_TOP
        z_tube_bot = S.ZLOC_SLIDER_TOP - 0.050
        make_cylinder(
            f"Fork_ChromeTube_{side}", radius=S.FORK_TUBE_R, depth=(z_tube_top - z_tube_bot),
            segments=28, axis="Z", location=(xf, yf, 0.5 * (z_tube_top + z_tube_bot)),
            mat_name="fork_chrome", col=col_fork, parent=steer_turn
        )
        # Регулировочная пробка преднатяга сверху пера
        make_cylinder(
            f"Fork_TopCap_{side}", radius=S.FORK_TUBE_R - 0.002, depth=0.012,
            segments=6, axis="Z", location=(xf, yf, z_tube_top + 0.004), bevel=0.0015,
            mat_name="aluminum_machined", col=col_fork, parent=steer_turn
        )
        # Чёрный резиновый пыльник-сальник сверху стакана
        make_cylinder(
            f"Fork_DustSeal_{side}", radius=S.FORK_SLIDER_R + 0.0015, r_top=S.FORK_TUBE_R + 0.004,
            depth=0.022, segments=26, axis="Z", location=(xf, yf, S.ZLOC_SLIDER_TOP + 0.010),
            mat_name="rubber_black", col=col_fork, parent=steer_turn
        )
        # Нижний литой алюминиевый стакан вилки (от пыльника до оси колеса!)
        z_sl_top = S.ZLOC_SLIDER_TOP
        z_sl_bot = S.ZLOC_AXLE_F - 0.026
        make_cylinder(
            f"Fork_LowerSlider_{side}", radius=S.FORK_SLIDER_R - 0.001, r_top=S.FORK_SLIDER_R,
            depth=(z_sl_top - z_sl_bot), segments=28, axis="Z",
            location=(xf, yf, 0.5 * (z_sl_top + z_sl_bot)), bevel=0.003,
            mat_name="aluminum_satin", col=col_fork, parent=steer_turn
        )
        # Нижний осевой кулак-зажим передней оси
        make_box(
            f"Fork_AxleClamp_{side}", size=(0.036, 0.056, 0.058),
            location=(xf, yf, S.ZLOC_AXLE_F), bevel=0.006,
            mat_name="aluminum_satin", col=col_fork, parent=steer_turn
        )
        # Литые ушки крепления 4-поршневого тормозного суппорта (направлены назад от стакана к диску!)
        make_beam(
            f"Fork_CaliperLugUpper_{side}",
            (xf, yf - 0.015, S.ZLOC_AXLE_F + 0.125),
            (sgn * (S.F_DISC_X + 0.020), yf - 0.115, S.ZLOC_AXLE_F + 0.095),
            width=0.018, height=0.024, mat_name="aluminum_satin", col=col_fork, parent=steer_turn
        )
        make_beam(
            f"Fork_CaliperLugLower_{side}",
            (xf, yf - 0.015, S.ZLOC_AXLE_F + 0.045),
            (sgn * (S.F_DISC_X + 0.020), yf - 0.125, S.ZLOC_AXLE_F + 0.015),
            width=0.018, height=0.024, mat_name="aluminum_satin", col=col_fork, parent=steer_turn
        )
        # Кронштейн крепления переднего крыла на стакане вилки
        make_box(
            f"Fork_FenderBoss_{side}", size=(0.016, 0.052, 0.022),
            location=(xf - sgn * 0.020, yf, S.ZLOC_SLIDER_TOP - 0.018), bevel=0.002,
            mat_name="aluminum_satin", col=col_fork, parent=steer_turn
        )

    # Стальной усилитель вилки (Fork Brace) под передним крылом между стаканами
    make_tube_along_points(
        "Fork_Brace_Arch",
        [
            (-S.FORK_HALF_SP + 0.016, S.FORK_OFFSET, S.ZLOC_SLIDER_TOP - 0.018),
            (-0.072,                  S.FORK_OFFSET, S.ZLOC_SLIDER_TOP + 0.020),
            ( 0.000,                  S.FORK_OFFSET, S.ZLOC_SLIDER_TOP + 0.032),
            (+0.072,                  S.FORK_OFFSET, S.ZLOC_SLIDER_TOP + 0.020),
            (+S.FORK_HALF_SP - 0.016, S.FORK_OFFSET, S.ZLOC_SLIDER_TOP - 0.018),
        ],
        radius=0.0085, segments=14, samples=18, mat_name="aluminum_satin", col=col_fork, parent=steer_turn
    )
    # Передняя ось колеса Ø20 мм со стяжными гайками
    make_cylinder(
        "Fork_FrontAxle", radius=0.012, depth=S.FORK_HALF_SP * 2.0 + 0.050,
        segments=24, axis="X", location=(0.0, S.YLOC_AXLE_F, S.ZLOC_AXLE_F),
        mat_name="machined_steel", col=col_fork, parent=steer_turn
    )
    for side, sgn in (("L", -1.0), ("R", +1.0)):
        make_cylinder(
            f"Fork_AxleNut_{side}", radius=0.017, depth=0.014, segments=6, axis="X",
            location=(sgn * (S.FORK_HALF_SP + 0.024), S.YLOC_AXLE_F, S.ZLOC_AXLE_F),
            mat_name="chrome", col=col_fork, parent=steer_turn
        )

    # =========================================================================
    # 4. ЗАДНЯЯ ПОДВЕСКА: КОРОБЧАТЫЙ АЛЮМИНИЕВЫЙ МАЯТНИК + МОНОАМОРТИЗАТОР С КРАСНОЙ ПРУЖИНОЙ
    # =========================================================================
    # Поперечная ось и втулка шарнира маятника в раме
    make_cylinder(
        "Swingarm_PivotShaft", radius=0.022, depth=0.305, segments=26, axis="X",
        location=(0.0, S.Y_SWING_PIVOT, S.Z_SWING_PIVOT), mat_name="machined_steel",
        col=col_rear, parent=root
    )
    make_cylinder(
        "Swingarm_PivotTube", radius=0.030, depth=S.SWING_HALF_W_F * 2.0 + 0.032, segments=26, axis="X",
        location=(0.0, S.Y_SWING_PIVOT, S.Z_SWING_PIVOT), mat_name="aluminum_satin",
        col=col_rear, parent=root
    )
    # Два коробчатых алюминиевых плеча маятника (слева и справа от задней шины 160/60 ZR17!)
    for side, sgn in (("L", -1.0), ("R", +1.0)):
        make_beam(
            f"Swingarm_Arm_{side}",
            (sgn * S.SWING_HALF_W_F, S.Y_SWING_PIVOT, S.Z_SWING_PIVOT),
            (sgn * S.SWING_HALF_W_R, S.Y_AXLE_R, S.Z_AXLE_R),
            width=0.028, height=0.062, bevel=0.005,
            mat_name="aluminum_satin", col=col_rear, parent=root
        )
        # Фрезерованный блок натяжителя цепи на заднем торце маятника
        make_box(
            f"Swingarm_AdjusterBlock_{side}", size=(0.034, 0.072, 0.068),
            location=(sgn * S.SWING_HALF_W_R, S.Y_AXLE_R - 0.006, S.Z_AXLE_R), bevel=0.005,
            mat_name="aluminum_machined", col=col_rear, parent=root
        )
        # Винт-натяжитель цепи с контргайкой сзади маятника
        make_cylinder(
            f"Swingarm_AdjusterBolt_{side}", radius=0.005, depth=0.032, segments=6, axis="Y",
            location=(sgn * S.SWING_HALF_W_R, S.Y_AXLE_R - 0.048, S.Z_AXLE_R),
            mat_name="chrome", col=col_rear, parent=root
        )
        # Бобышка под задний подкат (Paddock Stand Bobbin)
        make_cylinder(
            f"Swingarm_Spool_{side}", radius=0.011, depth=0.024, segments=16, axis="X",
            location=(sgn * (S.SWING_HALF_W_R + 0.020), S.Y_AXLE_R + 0.042, S.Z_AXLE_R - 0.032),
            mat_name="paint_drivesim_blue", col=col_rear, parent=root
        )

    # Усилительная поперечная перемычка маятника (перед задней шиной, Y ≈ -0.31)
    make_box(
        "Swingarm_CrossBridge", size=(S.SWING_HALF_W_F * 2.0, 0.070, 0.056),
        location=(0.0, -0.285, 0.335), bevel=0.005,
        mat_name="aluminum_satin", col=col_rear, parent=root
    )
    # Задняя ось колеса Ø22 мм и гайки
    make_cylinder(
        "Swingarm_RearAxle", radius=0.013, depth=S.SWING_HALF_W_R * 2.0 + 0.064, segments=24, axis="X",
        location=(0.0, S.Y_AXLE_R, S.Z_AXLE_R), mat_name="machined_steel", col=col_rear, parent=root
    )
    for side, sgn in (("L", -1.0), ("R", +1.0)):
        make_cylinder(
            f"Swingarm_AxleNut_{side}", radius=0.019, depth=0.016, segments=6, axis="X",
            location=(sgn * (S.SWING_HALF_W_R + 0.024), S.Y_AXLE_R, S.Z_AXLE_R),
            mat_name="chrome", col=col_rear, parent=root
        )

    # --- ЦЕНТРАЛЬНЫЙ МОНОАМОРТИЗАТОР С КРАСНОЙ СПИРАЛЬНОЙ ПРУЖИНОЙ И ПРОГРЕССИЕЙ (PRO-LINK!) ---
    shock_top = Vector((0.0, -0.205, 0.625))
    shock_bot = Vector((0.0, -0.325, 0.275))
    shock_vec = shock_top - shock_bot
    shock_len = shock_vec.length
    shock_mid = 0.5 * (shock_top + shock_bot)
    shock_rot = shock_vec.normalized().to_track_quat("Z", "Y").to_euler()

    # Верхняя и нижняя вилки (clevis) крепления амортизатора
    make_box("MonoShock_TopClevis", size=(0.044, 0.036, 0.042), location=shock_top,
             bevel=0.004, mat_name="frame_graphite", col=col_rear, parent=root)
    make_box("MonoShock_BotClevis", size=(0.046, 0.038, 0.042), location=shock_bot,
             bevel=0.004, mat_name="aluminum_satin", col=col_rear, parent=root)
    # Корпус демпфера (верх) и хромированный шток (низ)
    make_rod("MonoShock_DamperBody", shock_top, shock_mid - shock_vec.normalized() * 0.025,
             radius=0.022, segments=22, mat_name="aluminum_machined", col=col_rear, parent=root)
    make_rod("MonoShock_ChromeRod", shock_mid, shock_bot,
             radius=0.010, segments=18, mat_name="fork_chrome", col=col_rear, parent=root)
    # Тарелки пружины (верхняя гайка преднатяга и нижняя чашка)
    make_cylinder("MonoShock_TopCollar", radius=0.044, depth=0.018, segments=24, axis="Z",
                  location=shock_top - shock_vec.normalized() * 0.048, rotation=shock_rot,
                  mat_name="aluminum_machined", col=col_rear, parent=root)
    make_cylinder("MonoShock_BotCollar", radius=0.044, depth=0.016, segments=24, axis="Z",
                  location=shock_bot + shock_vec.normalized() * 0.048, rotation=shock_rot,
                  mat_name="aluminum_machined", col=col_rear, parent=root)
    # КРАСНАЯ СПИРАЛЬНАЯ ПРУЖИНА МОНОАМОРТИЗАТОРА (яркий акцент в силуэте и снизу!)
    make_coil_spring(
        "MonoShock_RedSpring", radius=0.037, wire_radius=0.0068, height=shock_len - 0.105,
        turns=7.5, segs_per_turn=24, wire_segs=10,
        location=shock_mid, rotation=shock_rot,
        mat_name="shock_spring_red", col=col_rear, parent=root
    )
    # Выносной компенсационный газовый резервуар (Piggyback Reservoir) сбоку амортизатора
    make_cylinder(
        "MonoShock_Reservoir", radius=0.021, depth=0.115, segments=20, axis="Z",
        location=(0.056, -0.230, 0.560), rotation=shock_rot, bevel=0.004,
        mat_name="caliper_gold_anodized", col=col_rear, parent=root
    )
    make_rod("MonoShock_ReservoirBridge", (0.015, -0.215, 0.585), (0.056, -0.230, 0.585),
             radius=0.011, segments=12, mat_name="aluminum_machined", col=col_rear, parent=root)

    # Рычажная прогрессия задней подвески (Rocker Arm + 2 тяги Dogbones, отлично видны в 17_underbody!)
    rocker_piv = Vector((0.0, -0.265, 0.215))
    make_box("MonoShock_RockerTri", size=(0.056, 0.115, 0.056),
             location=(0.0, -0.290, 0.242), rotation=(math.radians(18.0), 0.0, 0.0),
             bevel=0.006, mat_name="aluminum_satin", col=col_rear, parent=root)
    for side, sgn in (("L", -1.0), ("R", +1.0)):
        # Тяга от нижней поперечины рамы к коромыслу прогрессии
        make_beam(f"MonoShock_Dogbone_{side}",
                  (sgn * 0.034, -0.150, 0.228), (sgn * 0.034, -0.275, 0.220),
                  width=0.010, height=0.024, bevel=0.002,
                  mat_name="forged_steel", col=col_rear, parent=root)
        # Крепление коромысла к маятнику
        make_beam(f"MonoShock_SwingLink_{side}",
                  (sgn * 0.032, -0.320, 0.255), (sgn * 0.032, -0.300, 0.330),
                  width=0.012, height=0.026, bevel=0.002,
                  mat_name="aluminum_satin", col=col_rear, parent=root)

    # =========================================================================
    # 5. БОКОВАЯ ПОДНОЖКА (open_door_FL), ЦЕНТРАЛЬНАЯ ПОДНОЖКА (open_door_FR),
    #    ПОДНОЖКИ ВОДИТЕЛЯ, ЛАПКА КПП, ПЕДАЛЬ ТОРМОЗА И ПОДНОЖКИ ПАССАЖИРА
    # =========================================================================
    # Кронштейн боковой подножки на левой нижней трубе рамы
    make_box(
        "Sidestand_FrameBracket", size=(0.034, 0.044, 0.046),
        location=(S.SIDESTAND_PIVOT[0] + 0.015, S.SIDESTAND_PIVOT[1], S.SIDESTAND_PIVOT[2] + 0.008),
        bevel=0.004, mat_name="frame_graphite", col=col_frame, parent=root
    )
    # База боковой подножки (наклон 24° наружу по Y -> при откидывании на +95° по X пятка ложится на пол Z=0!)
    ss_base = make_empty(
        "Sidestand_Base", location=S.SIDESTAND_PIVOT, rotation=(0.0, math.radians(24.0), 0.0),
        col=col_frame, parent=root, size=0.04
    )
    ss_piv = make_empty("Sidestand_Pivot", location=(0.0, 0.0, 0.0), col=col_frame, parent=ss_base, size=0.04)
    pivots["Sidestand"] = ss_piv

    make_cylinder("Sidestand_HingeBolt", radius=0.011, depth=0.032, segments=14, axis="X",
                  location=(0.0, 0.0, 0.0), mat_name="chrome", col=col_frame, parent=ss_piv)
    make_rod("Sidestand_Leg", (0.0, 0.0, 0.0), (0.0, -0.238, 0.0),
             radius=0.010, segments=16, mat_name="frame_graphite", col=col_frame, parent=ss_piv)
    # Пятка боковой подножки и боковой штырёк для откидывания ногой
    make_box("Sidestand_FootPad", size=(0.048, 0.010, 0.062),
             location=(0.0, -0.240, 0.0), bevel=0.002,
             mat_name="frame_graphite", col=col_frame, parent=ss_piv)
    make_rod("Sidestand_ToeTang", (0.0, -0.155, 0.0), (-0.048, -0.165, 0.015),
             radius=0.0055, segments=10, mat_name="chrome", col=col_frame, parent=ss_piv)
    # Возвратная пружина боковой подножки
    make_coil_spring("Sidestand_ReturnSpring", radius=0.008, wire_radius=0.0018, height=0.095,
                     turns=11.0, segs_per_turn=14, wire_segs=6,
                     location=(0.014, -0.062, 0.010), rotation=(math.radians(90.0), 0.0, 0.0),
                     mat_name="chrome", col=col_frame, parent=ss_piv)

    # Центральная подножка (Hauptständer, open_door_FR)
    make_box("Centerstand_MountBridge", size=(0.240, 0.032, 0.032),
             location=(0.0, S.CENTERSTAND_PIV[1], S.CENTERSTAND_PIV[2] + 0.014),
             bevel=0.004, mat_name="frame_graphite", col=col_frame, parent=root)
    cs_piv = make_empty("Centerstand_Pivot", location=S.CENTERSTAND_PIV, col=col_frame, parent=root, size=0.04)
    pivots["Centerstand"] = cs_piv
    for side, sgn in (("L", -1.0), ("R", +1.0)):
        make_rod(f"Centerstand_Leg_{side}", (sgn * 0.105, 0.0, 0.0), (sgn * 0.118, -0.212, 0.0),
                 radius=0.011, segments=14, mat_name="frame_graphite", col=col_frame, parent=cs_piv)
        make_box(f"Centerstand_Foot_{side}", size=(0.034, 0.012, 0.052),
                 location=(sgn * 0.118, -0.214, 0.0), bevel=0.002,
                 mat_name="frame_graphite", col=col_frame, parent=cs_piv)
    make_rod("Centerstand_Crossbar", (-0.112, -0.135, 0.0), (+0.112, -0.135, 0.0),
             radius=0.009, segments=12, mat_name="frame_graphite", col=col_frame, parent=cs_piv)
    make_rod("Centerstand_FootLever", (-0.114, -0.165, 0.0), (-0.215, -0.220, 0.018),
             radius=0.0075, segments=12, mat_name="frame_graphite", col=col_frame, parent=cs_piv)

    # Подножки водителя (Rider Footpegs) + лапка КПП (слева) + педаль заднего тормоза (справа)
    for side, sgn in (("L", -1.0), ("R", +1.0)):
        make_box(f"RiderPeg_Clevis_{side}", size=(0.034, 0.032, 0.032),
                 location=(sgn * 0.156, S.RIDER_PEG_Y, S.RIDER_PEG_Z), bevel=0.003,
                 mat_name="aluminum_satin", col=col_frame, parent=root)
        make_cylinder(f"RiderPeg_Core_{side}", radius=0.010, depth=0.095, segments=16, axis="X",
                      location=(sgn * S.RIDER_PEG_X, S.RIDER_PEG_Y, S.RIDER_PEG_Z),
                      mat_name="aluminum_machined", col=col_frame, parent=root)
        make_box(f"RiderPeg_Rubber_{side}", size=(0.078, 0.030, 0.026),
                 location=(sgn * (S.RIDER_PEG_X + 0.006), S.RIDER_PEG_Y, S.RIDER_PEG_Z + 0.002),
                 bevel=0.005, mat_name="rubber_black", col=col_frame, parent=root)
        # Нижний датчик наклона (Hero Blob / Feeler)
        make_cylinder(f"RiderPeg_Feeler_{side}", radius=0.004, depth=0.024, segments=10, axis="Z",
                      location=(sgn * (S.RIDER_PEG_X + 0.040), S.RIDER_PEG_Y, S.RIDER_PEG_Z - 0.016),
                      mat_name="chrome", col=col_frame, parent=root)

    # Левая лапка переключения передач КПП (Gear Shifter Pedal + тяга к валу КПП!)
    make_beam("GearShifter_Arm", (-0.168, S.RIDER_PEG_Y, S.RIDER_PEG_Z), (-0.182, -0.055, 0.295),
              width=0.009, height=0.016, bevel=0.002, mat_name="aluminum_machined", col=col_frame, parent=root)
    make_cylinder("GearShifter_ToeRubber", radius=0.010, depth=0.052, segments=14, axis="X",
                  location=(-0.205, -0.055, 0.295), bevel=0.002, mat_name="rubber_black", col=col_frame, parent=root)
    make_rod("GearShifter_LinkageRod", (-0.168, -0.155, 0.345), (-0.132, S.Y_SHIFT_DRUM, S.Z_SHIFT_DRUM + 0.015),
             radius=0.0045, segments=10, mat_name="chrome", col=col_frame, parent=root)
    make_beam("GearShifter_LinkArm", (-0.168, -0.175, S.RIDER_PEG_Z), (-0.168, -0.155, 0.348),
              width=0.010, height=0.014, mat_name="aluminum_machined", col=col_frame, parent=root)
    make_beam("GearShifter_SpindleArm", (-0.132, S.Y_SHIFT_DRUM, S.Z_SHIFT_DRUM),
              (-0.132, S.Y_SHIFT_DRUM, S.Z_SHIFT_DRUM + 0.026),
              width=0.012, height=0.014, mat_name="forged_steel", col=col_frame, parent=root)

    # Правая педаль заднего тормоза + главный цилиндр заднего тормоза с бачком
    make_beam("RearBrake_PedalArm", (+0.168, S.RIDER_PEG_Y, S.RIDER_PEG_Z), (+0.185, -0.050, 0.295),
              width=0.010, height=0.018, bevel=0.002, mat_name="aluminum_machined", col=col_frame, parent=root)
    make_box("RearBrake_ToePad", size=(0.044, 0.024, 0.012), location=(+0.206, -0.048, 0.298),
             bevel=0.002, mat_name="chrome", col=col_frame, parent=root)
    make_cylinder("RearBrake_MasterCyl", radius=0.013, depth=0.068, segments=16, axis="Z",
                  location=(+0.152, -0.210, 0.365), mat_name="aluminum_cast", col=col_frame, parent=root)
    make_rod("RearBrake_Pushrod", (+0.158, S.RIDER_PEG_Y, S.RIDER_PEG_Z + 0.005), (+0.152, -0.210, 0.340),
             radius=0.0045, segments=10, mat_name="machined_steel", col=col_frame, parent=root)
    make_cylinder("RearBrake_FluidCup", radius=0.018, depth=0.036, segments=18, axis="Z",
                  location=(+0.145, -0.245, 0.455), bevel=0.002,
                  mat_name="brake_fluid_amber", col=col_frame, parent=root)
    make_cylinder("RearBrake_FluidCap", radius=0.019, depth=0.009, segments=18, axis="Z",
                  location=(+0.145, -0.245, 0.476), mat_name="trim_black_matte", col=col_frame, parent=root)
    make_tube_along_points("RearBrake_CupHose",
                           [(+0.145, -0.245, 0.438), (+0.148, -0.232, 0.410), (+0.152, -0.210, 0.388)],
                           radius=0.005, segments=10, samples=10, mat_name="rubber_black", col=col_frame, parent=root)

    # Складные подножки пассажира на алюминиевых кронштейнах-бумерангах (`open_door_RL` / `open_door_RR`)
    for side, sgn in (("L", -1.0), ("R", +1.0)):
        # Двухлучевой алюминиевый кронштейн от подрамника к подножке пассажира
        make_beam(f"PassPeg_HangerFront_{side}",
                  (sgn * 0.122, -0.375, 0.560), (sgn * 0.156, S.PASS_PEG_Y, S.PASS_PEG_Z),
                  width=0.014, height=0.024, bevel=0.003, mat_name="aluminum_satin", col=col_frame, parent=root)
        make_beam(f"PassPeg_HangerRear_{side}",
                  (sgn * 0.114, -0.585, 0.680), (sgn * 0.156, S.PASS_PEG_Y, S.PASS_PEG_Z),
                  width=0.014, height=0.024, bevel=0.003, mat_name="aluminum_satin", col=col_frame, parent=root)
        make_box(f"PassPeg_Clevis_{side}", size=(0.030, 0.032, 0.032),
                 location=(sgn * 0.158, S.PASS_PEG_Y, S.PASS_PEG_Z), bevel=0.003,
                 mat_name="aluminum_satin", col=col_frame, parent=root)

        pp_piv = make_empty(f"PassPeg_{side}_Pivot", location=(sgn * 0.165, S.PASS_PEG_Y, S.PASS_PEG_Z),
                            col=col_frame, parent=root, size=0.03)
        pivots[f"PassPeg_{side}"] = pp_piv
        make_cylinder(f"PassPeg_Pin_{side}", radius=0.005, depth=0.034, segments=10, axis="Z",
                      location=(0.0, 0.0, 0.0), mat_name="chrome", col=col_frame, parent=pp_piv)
        make_cylinder(f"PassPeg_Bar_{side}", radius=0.010, depth=0.086, segments=14, axis="X",
                      location=(sgn * 0.044, 0.0, 0.0), mat_name="aluminum_machined", col=col_frame, parent=pp_piv)
        make_box(f"PassPeg_Rubber_{side}", size=(0.068, 0.026, 0.024),
                 location=(sgn * 0.048, 0.0, 0.0), bevel=0.004,
                 mat_name="rubber_black", col=col_frame, parent=pp_piv)

    # =========================================================================
    # 6. ПОДСЕДЕЛЬНЫЙ ОТСЕК (ВИДЕН В `13_trunk_open.jpg` И `04_all_6_open.jpg`!)
    # =========================================================================
    # Чёрный пластиковый поддон подседельного отсека (закреплён на подрамнике)
    make_box("Underseat_TrayFloor", size=(0.228, 0.620, 0.016),
             location=(0.0, -0.500, 0.662), rotation=(math.radians(-10.0), 0.0, 0.0),
             bevel=0.004, mat_name="trim_black_matte", col=col_bay, parent=root)
    # Боковые бортики подседельного отсека (соединены с трубами подрамника)
    for side, sgn in (("L", -1.0), ("R", +1.0)):
        make_box(f"Underseat_Wall_{side}", size=(0.012, 0.560, 0.085),
                 location=(sgn * 0.110, -0.495, 0.708), rotation=(math.radians(-10.0), 0.0, 0.0),
                 bevel=0.002, mat_name="trim_black_matte", col=col_bay, parent=root)
    make_box("Underseat_RearBulkhead", size=(0.220, 0.014, 0.095),
             location=(0.0, -0.785, 0.755), bevel=0.002,
             mat_name="trim_black_matte", col=col_bay, parent=root)

    # 6a. АККУМУЛЯТОР 12V 12Ah AGM (YTX12-BS) с этикеткой, свинцовыми клеммами, ремнём и проводами!
    bat_loc = (0.0, -0.355, 0.695)
    make_box("Underseat_Battery_Case", size=(0.148, 0.088, 0.118), location=bat_loc,
             bevel=0.004, mat_name="battery_case", col=col_bay, parent=root)
    make_box("Underseat_Battery_TopLid", size=(0.152, 0.092, 0.018),
             location=(bat_loc[0], bat_loc[1], bat_loc[2] + 0.060),
             bevel=0.003, mat_name="trim_black_matte", col=col_bay, parent=root)
    # Яркая фирменная наклейка АКБ сверху и спереди
    make_uv_plate("Underseat_Battery_LabelTop", width=0.132, height=0.068, thickness=0.003,
                  facing="+Z", location=(bat_loc[0], bat_loc[1], bat_loc[2] + 0.070),
                  mat_name="battery_label", col=col_bay, parent=root)
    # Резиновый прижимной ремень АКБ
    make_box("Underseat_Battery_Strap", size=(0.028, 0.098, 0.008),
             location=(0.0, bat_loc[1], bat_loc[2] + 0.074), bevel=0.001,
             mat_name="rubber_black", col=col_bay, parent=root)
    # Клеммы + (красный колпачок) и - (чёрный) + жгут силовых проводов к раме/реле!
    make_box("Underseat_BattTerm_Pos", size=(0.020, 0.018, 0.018),
             location=(-0.052, bat_loc[1] + 0.025, bat_loc[2] + 0.074), bevel=0.002,
             mat_name="wire_red", col=col_bay, parent=root)
    make_box("Underseat_BattTerm_Neg", size=(0.020, 0.018, 0.018),
             location=(+0.052, bat_loc[1] + 0.025, bat_loc[2] + 0.074), bevel=0.002,
             mat_name="machined_steel", col=col_bay, parent=root)
    make_tube_along_points("Underseat_Cable_Pos",
                           [(-0.052, bat_loc[1] + 0.025, bat_loc[2] + 0.074),
                            (-0.078, -0.420, 0.742), (-0.068, -0.495, 0.712)],
                           radius=0.006, segments=10, samples=14, mat_name="wire_red", col=col_bay, parent=root)
    make_tube_along_points("Underseat_Cable_Neg",
                           [(+0.052, bat_loc[1] + 0.025, bat_loc[2] + 0.074),
                            (+0.088, -0.340, 0.742), (+0.118, -0.340, 0.720)],
                           radius=0.006, segments=10, samples=14, mat_name="rubber_black", col=col_bay, parent=root)

    # 6b. Блок предохранителей (Fuse Box) с цветными флажковыми предохранителями + реле стартера + ECU
    make_box("Underseat_FuseBox", size=(0.078, 0.062, 0.036),
             location=(+0.042, -0.495, 0.684), rotation=(math.radians(-10.0), 0.0, 0.0),
             bevel=0.003, mat_name="battery_case", col=col_bay, parent=root)
    fuse_mats = ["wire_red", "fuse_yellow", "wire_blue", "fuse_green", "wire_red"]
    for fi, fm in enumerate(fuse_mats):
        fx = +0.016 + fi * 0.013
        make_box(f"Underseat_Fuse_{fi+1}", size=(0.009, 0.018, 0.016),
                 location=(fx, -0.495, 0.704), bevel=0.001,
                 mat_name=fm, col=col_bay, parent=root)
    # Реле стартера (цилиндрическое с медными шпильками)
    make_cylinder("Underseat_StarterRelay", radius=0.022, depth=0.044, segments=20, axis="Z",
                  location=(-0.068, -0.495, 0.688), bevel=0.003,
                  mat_name="aluminum_cast", col=col_bay, parent=root)
    make_cylinder("Underseat_RelayCap", radius=0.023, depth=0.012, segments=20, axis="Z",
                  location=(-0.068, -0.495, 0.712), mat_name="rubber_black", col=col_bay, parent=root)
    # Электронный блок управления зажиганием (CDI / ECU) — плотно на поддоне!
    make_box("Underseat_ECU_Module", size=(0.095, 0.072, 0.026),
             location=(0.0, -0.585, 0.692), rotation=(math.radians(-10.0), 0.0, 0.0),
             bevel=0.003, mat_name="frame_graphite", col=col_bay, parent=root)
    # Оребрённый регулятор напряжения (Regulator/Rectifier) на правом борту подрамника
    make_box("Underseat_Regulator_Base", size=(0.024, 0.072, 0.064),
             location=(+0.106, -0.575, 0.722), bevel=0.002,
             mat_name="aluminum_cast", col=col_bay, parent=root)
    for rf in range(5):
        make_box(f"Underseat_RegFin_{rf}", size=(0.014, 0.068, 0.005),
                 location=(+0.092, -0.575, 0.698 + rf * 0.012),
                 mat_name="aluminum_machined", col=col_bay, parent=root)

    # 6c. Жёлтый чехол с фирменным бортовым набором гаечных ключей и свечным ключом (плотно на поддоне!)
    make_cylinder("Underseat_ToolRoll", radius=0.028, depth=0.168, segments=18, axis="X",
                  location=(0.0, -0.695, 0.722), bevel=0.004,
                  mat_name="tool_pouch_yellow", col=col_bay, parent=root)
    # Два ремешка фиксации чехла + выглядывающие хромированные рожковые ключи и свечник!
    for sx in (-0.046, +0.046):
        make_cylinder(f"Underseat_ToolStrap_{int(sx*100)}", radius=0.030, depth=0.014, segments=18, axis="X",
                      location=(sx, -0.695, 0.722), mat_name="rubber_black", col=col_bay, parent=root)
    make_box("Underseat_Wrench1", size=(0.135, 0.016, 0.006),
             location=(-0.010, -0.675, 0.750), rotation=(0.0, 0.0, math.radians(6.0)),
             bevel=0.001, mat_name="chrome", col=col_bay, parent=root)
    make_box("Underseat_Wrench2", size=(0.115, 0.014, 0.006),
             location=(+0.012, -0.710, 0.750), rotation=(0.0, 0.0, math.radians(-8.0)),
             bevel=0.001, mat_name="chrome", col=col_bay, parent=root)
    make_cylinder("Underseat_SparkSocket", radius=0.009, depth=0.110, segments=6, axis="X",
                  location=(0.0, -0.692, 0.752), mat_name="machined_steel", col=col_bay, parent=root)

    # 6d. Короб воздушного фильтра (Airbox) прямо перед АКБ (отлично виден при поднятом баке и сиденье!)
    make_box("Underseat_Airbox_Body", size=(0.205, 0.145, 0.140),
             location=(0.0, -0.225, 0.640), bevel=0.014,
             mat_name="trim_black_matte", col=col_bay, parent=root)
    make_cylinder("Underseat_Airbox_Snorkel", radius=0.032, depth=0.065, segments=18, axis="Y",
                  location=(0.0, -0.295, 0.695), bevel=0.004,
                  mat_name="rubber_black", col=col_bay, parent=root)
    # Сетчатый оранжево-бумажный фильтрующий элемент, выглядывающий сверху сервисной рамки аирбокса
    make_box("Underseat_AirFilter_Lid", size=(0.155, 0.105, 0.018),
             location=(0.0, -0.225, 0.715), bevel=0.004,
             mat_name="frame_graphite", col=col_bay, parent=root)
    make_box("Underseat_AirFilter_Element", size=(0.128, 0.082, 0.014),
             location=(0.0, -0.225, 0.722), bevel=0.002,
             mat_name="tool_pouch_yellow", col=col_bay, parent=root)

    return pivots
