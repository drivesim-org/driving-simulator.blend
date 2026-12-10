# -*- coding: utf-8 -*-
"""
Несущее чугунное шасси трактора 4WD, передний ведущий мост с карданом, задний мост
и НАСТОЯЩАЯ задняя 3-точечная гидравлическая навеска (Категория II/III) с ВОМ (PTO) и фаркопом:
- передний полурамный чугунный брус (связывает балласты, двигатель и передний мост 4WD);
- качающийся передний ведущий мост 4WD с дифференциалом, поворотными шарнирами, рулевой тягой и гидроцилиндром;
- карданный вал 4WD с 2 крестовинами и нижним защитным кожухом от раздатки к переднему мосту;
- мощный чугунный корпус заднего моста + 2 литых рукава полуосей до бортовых планетарных редукторов;
- задняя 3-точечная навеска: корпус гидроподъёмника, 2 верхних рычага, 2 внешних гидроцилиндра,
  2 нижние продольные тяги с захватными крюками, 2 регулируемых раскоса, 2 стабилизатора, верхняя центральная тяга;
- 6-шлицевой вал отбора мощности ВОМ (PTO) с жёлтым кожухом, 4 цветных гидровыхода SCV,
  пневморазъёмы тормозов прицепа и регулируемая сцепная шина-лесенка с фаркопом-серьгой (Zugmaul) в Y=+0.86, Z=0.78!
"""

import math
from mathutils import Vector

import specs as S
from geom_utils import (
    get_or_create_collection, make_box, make_beam, make_cylinder,
    make_hollow_cylinder, make_rod, make_tube_along_points,
)


def _build_tractor_backbone_and_front_4wd(root, col):
    """Чугунный остов трактора, передний ведущий мост 4WD, гидроруль и кардан 4WD."""
    # 1. Передний чугунный полурамный несущий брус (от кронштейна балласта Y=4.46 назад до картера сцепления Y=3.20)
    for sgn, tag in ((-1, "L"), (1, "R")):
        make_box(f"Chassis_FrontHalfFrame_{tag}", size=(0.085, 1.32, 0.19),
                 location=(sgn * 0.25, 3.84, 0.78), bevel=0.010,
                 mat_name="chassis_cast_iron", col=col, parent=root)
    # Передняя литая поперечина / опора качания переднего моста 4WD
    make_box("Chassis_FrontCrossSaddle", size=(0.56, 0.36, 0.22),
             location=(0.0, S.Y_TR_AXLE_F, 0.75), bevel=0.012,
             mat_name="chassis_cast_iron", col=col, parent=root)
    # Опора радиатора на переднем брусе (связывает подкапотное и капотный замок!)
    make_box("Chassis_RadiatorSupportPlate", size=(0.58, 0.24, 0.08),
             location=(0.0, S.Y_RADIATOR, 0.88), bevel=0.008,
             mat_name="chassis_cast_iron", col=col, parent=root)

    # 2. ПЕРЕДНИЙ ВЕДУЩИЙ ПОРТАЛЬНЫЙ МОСТ 4WD (Y=+3.960, Z=0.580!)
    y_fa = S.Y_TR_AXLE_F
    z_fa = S.TR_F_TIRE_R  # 0.580
    # Центральный шкворень качания моста (связывает мост с передним брусом!)
    make_cylinder("FrontAxle_PivotPin", radius=0.056, depth=0.38, segments=20, axis="Y",
                  location=(0.0, y_fa, z_fa + 0.10), mat_name="forged_steel", col=col, parent=root)
    # Литая балка переднего ведущего моста (от левого до правого поворотного кулака X=±0.76)
    make_cylinder("FrontAxle_MainTube", radius=0.072, depth=1.50, segments=22, axis="X",
                  location=(0.0, y_fa, z_fa), mat_name="chassis_cast_iron", col=col, parent=root)
    # Смещённый чугунный редуктор переднего дифференциала 4WD + фланец кардана!
    make_cylinder("FrontAxle_DiffBowl", radius=0.148, depth=0.22, segments=24, axis="Y",
                  location=(0.04, y_fa, z_fa), bevel=0.024,
                  mat_name="chassis_cast_iron", col=col, parent=root)
    make_cylinder("FrontAxle_PinionNeck", radius=0.068, depth=0.24, segments=20, axis="Y",
                  location=(0.04, y_fa - 0.16, z_fa), bevel=0.008,
                  mat_name="chassis_cast_iron", col=col, parent=root)
    # Вилки шкворней поворотных кулаков (левая и правая, плотно охватывают кулаки колёс!)
    for sgn, tag in ((-1, "L"), (1, "R")):
        make_box(f"FrontAxle_ClevisYoke_{tag}", size=(0.14, 0.16, 0.26),
                 location=(sgn * 0.72, y_fa, z_fa), bevel=0.014,
                 mat_name="chassis_cast_iron", col=col, parent=root)
        make_cylinder(f"FrontAxle_Kingpin_{tag}", radius=0.026, depth=0.32, segments=16, axis="Z",
                      location=(sgn * 0.72, y_fa, z_fa), mat_name="machined_steel", col=col, parent=root)
        # Рулевой рычаг кулака назад к поперечной рулевой тяге
        make_beam(f"FrontAxle_SteerArm_{tag}",
                  (sgn * 0.72, y_fa, z_fa - 0.04), (sgn * 0.66, y_fa - 0.18, z_fa - 0.04),
                  width=0.036, height=0.032, mat_name="forged_steel", col=col, parent=root)
    # Поперечная рулевая тяга и ГИДРОЦИЛИНДР РУЛЕВОГО УПРАВЛЕНИЯ (ГОРУ) позади балки моста!
    make_rod("FrontAxle_TieRod", (-0.66, y_fa - 0.18, z_fa - 0.04), (0.66, y_fa - 0.18, z_fa - 0.04),
             radius=0.020, segments=14, mat_name="forged_steel", col=col, parent=root)
    make_cylinder("FrontAxle_SteerHydCyl", radius=0.036, depth=0.46, segments=18, axis="X",
                  location=(-0.18, y_fa - 0.13, z_fa - 0.03), bevel=0.006,
                  mat_name="chassis_dark_steel", col=col, parent=root)
    make_cylinder("FrontAxle_SteerHydRod", radius=0.018, depth=0.82, segments=14, axis="X",
                  location=(0.12, y_fa - 0.13, z_fa - 0.03),
                  mat_name="hydraulic_chrome", col=col, parent=root)
    make_box("FrontAxle_SteerHydMount", size=(0.12, 0.14, 0.08),
             location=(-0.18, y_fa - 0.06, z_fa - 0.03), mat_name="chassis_cast_iron", col=col, parent=root)

    # 3. КАРДАННЫЙ ВАЛ 4WD ОТ РАЗДАТОЧНОЙ КОРОБКИ К ПЕРЕДНЕМУ ВЕДУЩЕМУ МОСТУ!
    y_tcase = 2.26
    make_box("TransferCase_4WD_DropBox", size=(0.24, 0.34, 0.32),
             location=(0.04, y_tcase, 0.66), bevel=0.016,
             mat_name="chassis_cast_iron", col=col, parent=root)
    make_rod("Driveshaft_4WD_Main", (0.04, y_tcase + 0.12, 0.58), (0.04, y_fa - 0.24, z_fa),
             radius=0.034, segments=18, mat_name="forged_steel", col=col, parent=root)
    # 2 карданные крестовины-фланцы спереди и сзади
    for uy, utag in ((y_tcase + 0.14, "Rear"), (y_fa - 0.26, "Front")):
        make_cylinder(f"Driveshaft_4WD_UJoint_{utag}", radius=0.056, depth=0.095, segments=16, axis="Y",
                      location=(0.04, uy, 0.58), bevel=0.006,
                      mat_name="machined_steel", col=col, parent=root)
    # Нижний защитный стальной жёлоб-кожух кардана 4WD (характерно для европейских тракторов!)
    make_box("Driveshaft_4WD_Guard", size=(0.14, 1.38, 0.025),
             location=(0.04, 0.5 * (y_tcase + y_fa - 0.12), 0.50), bevel=0.004,
             mat_name="chassis_dark_steel", col=col, parent=root)
    make_box("Driveshaft_4WD_GuardTieF", size=(0.14, 0.06, 0.12),
             location=(0.04, y_fa - 0.30, 0.55), mat_name="chassis_dark_steel", col=col, parent=root)
    make_box("Driveshaft_4WD_GuardTieR", size=(0.14, 0.06, 0.12),
             location=(0.04, y_tcase + 0.14, 0.55), mat_name="chassis_dark_steel", col=col, parent=root)


def _build_rear_axle_and_3point_hitch(root, col):
    """Задний ведущий мост с рукавами, настоящая 3-точечная навеска, ВОМ, гидровыходы и сцепная серьга."""
    y_ra = S.Y_TR_AXLE_R  # +1.540
    z_ra = S.TR_R_TIRE_R  # 0.810

    # 1. МОЩНЫЙ ЛИТОЙ ЧУГУННЫЙ КОРПУС ЗАДНЕГО МОСТА И 2 РУКАВА ПОЛУОСЕЙ
    make_box("RearAxle_CenterDiffCase", size=(0.56, 0.72, 0.54),
             location=(0.0, y_ra, z_ra), bevel=0.036,
             mat_name="chassis_cast_iron", col=col, parent=root)
    # 2 мощных конусных чугунных рукава полуосей к бортовым планетарным редукторам (X=±0.25..±0.72)
    for sgn, tag in ((-1, "L"), (1, "R")):
        make_cylinder(f"RearAxle_TrumpetHousing_{tag}", radius=0.175, r_top=0.145, depth=0.46, segments=24, axis="X",
                      location=(sgn * 0.48, y_ra, z_ra),
                      rotation=(0.0, 0.0, 0.0 if sgn > 0 else math.pi),
                      mat_name="chassis_cast_iron", col=col, parent=root)
        # Монтажный фланец рукава с 8 болтами
        make_cylinder(f"RearAxle_Flange_{tag}", radius=0.205, depth=0.045, segments=24, axis="X",
                      location=(sgn * 0.28, y_ra, z_ra), bevel=0.006,
                      mat_name="chassis_cast_iron", col=col, parent=root)

    # 2. ВЕРХНИЙ КОРПУС ГИДРОПОДЪЁМНИКА (ROCKSHAFT HOUSING) И 3-ТОЧЕЧНАЯ НАВЕСКА (КАТЕГОРИЯ II/III!)
    make_box("Hitch3Pt_RockshaftHousing", size=(0.52, 0.48, 0.24),
             location=(0.0, 1.42, 1.15), bevel=0.022,
             mat_name="chassis_cast_iron", col=col, parent=root)
    # Поперечный вал подъёмника с 2 коваными верхними подъёмными рычагами
    make_cylinder("Hitch3Pt_Rockshaft", radius=0.048, depth=0.76, segments=20, axis="X",
                  location=(0.0, 1.24, 1.18), mat_name="forged_steel", col=col, parent=root)

    for sgn, tag in ((-1, "L"), (1, "R")):
        # Верхний кованый рычаг подъёмника (от Y=1.24 назад к Y=0.88, Z=1.18)
        p_up_f = (sgn * 0.34, 1.24, 1.18)
        p_up_r = (sgn * 0.36, 0.88, 1.16)
        make_beam(f"Hitch3Pt_UpperLiftArm_{tag}", p_up_f, p_up_r, width=0.056, height=0.072,
                  bevel=0.008, mat_name="chassis_cast_iron", col=col, parent=root)

        # ВНЕШНИЙ СИЛОВОЙ ГИДРОЦИЛИНДР ПОДЪЁМА НАВЕСКИ (от рукава моста вверх к верхнему рычагу!)
        p_cyl_b = (sgn * 0.38, 1.30, 0.72)
        p_cyl_m = (sgn * 0.37, 1.12, 0.94)
        p_cyl_t = (sgn * 0.36, 0.96, 1.16)
        make_box(f"Hitch3Pt_CylLowerLug_{tag}", size=(0.08, 0.12, 0.12),
                 location=(sgn * 0.38, 1.32, 0.74), bevel=0.008,
                 mat_name="chassis_cast_iron", col=col, parent=root)
        make_rod(f"Hitch3Pt_HydCylBody_{tag}", p_cyl_b, p_cyl_m, radius=0.042, segments=20,
                 mat_name="chassis_dark_steel", col=col, parent=root)
        make_rod(f"Hitch3Pt_HydCylRod_{tag}", p_cyl_m, p_cyl_t, radius=0.022, segments=16,
                 mat_name="hydraulic_chrome", col=col, parent=root)

        # НИЖНЯЯ ПРОДОЛЬНАЯ ТЯГА 3-ТОЧЕЧНОЙ НАВЕСКИ (Lower Draft Link до Y=+0.570 м!)
        p_low_f = (sgn * 0.25, 1.24, 0.48)
        p_low_m = (sgn * 0.36, 0.90, 0.50)
        p_low_r = (sgn * 0.43, S.Y_LOWER_LINK_END + 0.04, 0.52)
        make_box(f"Hitch3Pt_LowerMount_{tag}", size=(0.09, 0.16, 0.16),
                 location=(sgn * 0.25, 1.26, 0.52), bevel=0.008,
                 mat_name="chassis_cast_iron", col=col, parent=root)
        make_beam(f"Hitch3Pt_LowerLink_{tag}", p_low_f, p_low_r, width=0.032, height=0.086,
                  bevel=0.006, mat_name="chassis_cast_iron", col=col, parent=root)
        # Кованый захватный крюк Кат. III с шаром на конце нижней тяги!
        make_box(f"Hitch3Pt_CatchHook_{tag}", size=(0.046, 0.115, 0.115),
                 location=(sgn * 0.43, S.Y_LOWER_LINK_END + 0.035, 0.53), bevel=0.010,
                 mat_name="forged_steel", col=col, parent=root)
        make_cylinder(f"Hitch3Pt_HookBall_{tag}", radius=0.028, depth=0.056, segments=16, axis="X",
                      location=(sgn * 0.43, S.Y_LOWER_LINK_END + 0.025, 0.525),
                      mat_name="machined_steel", col=col, parent=root)

        # ВЕРТИКАЛЬНЫЙ РЕГУЛИРУЕМЫЙ РАСКОС (от верхнего рычага к нижней тяге!)
        make_rod(f"Hitch3Pt_LiftRod_{tag}", p_up_r, p_low_m, radius=0.018, segments=14,
                 mat_name="forged_steel", col=col, parent=root)
        make_cylinder(f"Hitch3Pt_Turnbuckle_{tag}", radius=0.030, depth=0.18, segments=14, axis="Z",
                      location=(sgn * 0.36, 0.89, 0.84), bevel=0.005,
                      mat_name="machined_steel", col=col, parent=root)

        # БОКОВОЙ ТЕЛЕСКОПИЧЕСКИЙ СТАБИЛИЗАТОР (от рукава моста к нижней тяге)
        make_rod(f"Hitch3Pt_Stabilizer_{tag}", (sgn * 0.48, 1.36, 0.64), (sgn * 0.39, 0.78, 0.51),
                 radius=0.018, segments=14, mat_name="chassis_dark_steel", col=col, parent=root)

    # ВЕРХНЯЯ ЦЕНТРАЛЬНАЯ ТЯГА (TOP LINK) с талрепом (в кронштейне над фаркопом!)
    make_box("Hitch3Pt_TopLinkBracket", size=(0.14, 0.14, 0.18),
             location=(0.0, 1.15, 1.04), bevel=0.008,
             mat_name="chassis_cast_iron", col=col, parent=root)
    make_rod("Hitch3Pt_TopLinkRod", (0.0, 1.14, 1.04), (0.0, 0.76, 1.08),
             radius=0.020, segments=16, mat_name="machined_steel", col=col, parent=root)
    make_cylinder("Hitch3Pt_TopLinkSleeve", radius=0.032, depth=0.22, segments=18, axis="Y",
                  location=(0.0, 0.95, 1.06), bevel=0.005,
                  mat_name="paint_tractor_red", col=col, parent=root)
    make_hollow_cylinder("Hitch3Pt_TopLinkEye", r_outer=0.038, r_inner=0.018, depth=0.042, segments=18, axis="X",
                         location=(0.0, 0.75, 1.08), mat_name="forged_steel", col=col, parent=root)

    # 3. 6-ШЛИЦЕВОЙ ВАЛ ОТБОРА МОЩНОСТИ ВОМ (PTO) + ЖЁЛТЫЙ ЗАЩИТНЫЙ КОЖУХ!
    make_cylinder("PTO_RearFlange", radius=0.088, depth=0.06, segments=22, axis="Y",
                  location=(0.0, S.Y_REAR_AXLE_FACE - 0.01, S.Z_PTO_AXIS), bevel=0.006,
                  mat_name="chassis_cast_iron", col=col, parent=root)
    make_cylinder("PTO_SplineShaft", radius=0.022, depth=0.16, segments=18, axis="Y",
                  location=(0.0, S.Y_PTO_TIP + 0.06, S.Z_PTO_AXIS),
                  mat_name="machined_steel", col=col, parent=root)
    # 6 продольных шлицов на хвостовике ВОМ
    for k in range(6):
        ang = 2.0 * math.pi * k / 6.0
        make_box(f"PTO_SplineTooth_{k+1}", size=(0.008, 0.11, 0.009),
                 location=(0.021 * math.cos(ang), S.Y_PTO_TIP + 0.045, S.Z_PTO_AXIS + 0.021 * math.sin(ang)),
                 rotation=(0.0, ang, 0.0), mat_name="machined_steel", col=col, parent=root)
    # Жёлтый защитный колпак-козырёк ВОМ сверху (обязательный стандарт безопасности ЕС!)
    make_box("PTO_SafetyShield_Top", size=(0.14, 0.16, 0.024),
             location=(0.0, S.Y_PTO_TIP + 0.06, S.Z_PTO_AXIS + 0.068), bevel=0.006,
             mat_name="pto_shield_yellow", col=col, parent=root)
    for sgn, tag in ((-1, "L"), (1, "R")):
        make_box(f"PTO_SafetyShield_Side_{tag}", size=(0.018, 0.15, 0.070),
                 location=(sgn * 0.065, S.Y_PTO_TIP + 0.06, S.Z_PTO_AXIS + 0.036), bevel=0.003,
                 mat_name="pto_shield_yellow", col=col, parent=root)

    # 4. БЛОК 4 ПАР ЦВЕТНЫХ БЫСТРОСЪЁМНЫХ ГИДРОВЫХОДОВ SCV + ПНЕВМОТОРМОЗА ПРИЦЕПА!
    make_box("RearSCV_ManifoldBlock", size=(0.24, 0.12, 0.24),
             location=(0.24, 1.18, 1.02), bevel=0.010,
             mat_name="chassis_cast_iron", col=col, parent=root)
    scv_colors = [("Red", "scv_red"), ("Blue", "scv_blue"), ("Green", "scv_green"), ("Yellow", "scv_yellow")]
    for idx, (cname, cmat) in enumerate(scv_colors):
        cx = 0.165 + idx * 0.050
        for row_i, cz in enumerate((1.07, 0.98)):
            make_cylinder(f"RearSCV_Coupler_{cname}_{row_i+1}", radius=0.016, depth=0.052, segments=14, axis="Y",
                          location=(cx, 1.11, cz), bevel=0.003, mat_name=cmat, col=col, parent=root)
    # Пневматические соединительные головки тормозов прицепа (жёлтая + красная) и 7-pin розетка слева!
    make_box("RearTrailerAir_Block", size=(0.20, 0.10, 0.14),
             location=(-0.22, 1.18, 1.04), bevel=0.008,
             mat_name="chassis_cast_iron", col=col, parent=root)
    make_cylinder("RearTrailerAir_Yellow", radius=0.022, depth=0.065, segments=14, axis="Y",
                  location=(-0.26, 1.11, 1.07), mat_name="scv_yellow", col=col, parent=root)
    make_cylinder("RearTrailerAir_Red", radius=0.022, depth=0.065, segments=14, axis="Y",
                  location=(-0.18, 1.11, 1.07), mat_name="scv_red", col=col, parent=root)
    make_cylinder("RearTrailer_7PinSocket", radius=0.020, depth=0.055, segments=14, axis="Y",
                  location=(-0.22, 1.11, 0.99), mat_name="cab_frame_dark", col=col, parent=root)

    # 5. РЕГУЛИРУЕМАЯ СЦЕПНАЯ ШИНА-ЛЕСЕНКА И СЦЕПНАЯ СЕРЬГА-ФАРКОП (ZUGMAUL в Y=+0.860, Z=0.780!)
    for sgn, tag in ((-1, "L"), (1, "R")):
        make_box(f"HitchLadder_Rail_{tag}", size=(0.048, 0.11, 0.56),
                 location=(sgn * 0.145, 1.14, 0.80), bevel=0.006,
                 mat_name="chassis_cast_iron", col=col, parent=root)
    # Каретка фаркопа в сцепной шине на высоте Z_HITCH_PIN = 0.780
    make_box("HitchClevis_Carriage", size=(0.30, 0.14, 0.16),
             location=(0.0, 1.06, S.Z_HITCH_PIN), bevel=0.012,
             mat_name="chassis_cast_iron", col=col, parent=root)
    # Верхняя и нижняя губки массивной сцепной серьги (Zugmaul), вынесенные строго к Y_HITCH_PIN = +0.860!
    make_box("HitchClevis_UpperJaw", size=(0.14, 0.24, 0.044),
             location=(0.0, 0.92, S.Z_HITCH_PIN + 0.056), bevel=0.010,
             mat_name="chassis_cast_iron", col=col, parent=root)
    make_box("HitchClevis_LowerJaw", size=(0.14, 0.24, 0.044),
             location=(0.0, 0.92, S.Z_HITCH_PIN - 0.056), bevel=0.010,
             mat_name="chassis_cast_iron", col=col, parent=root)
    # Вертикальный стальной сцепной шкворень-палец прямо сквозь серьгу и проушину дышла прицепа!
    make_cylinder("HitchClevis_CouplingPin", radius=0.022, depth=0.22, segments=18, axis="Z",
                  location=(0.0, S.Y_HITCH_PIN, S.Z_HITCH_PIN + 0.01), bevel=0.004,
                  mat_name="machined_steel", col=col, parent=root)
    make_box("HitchClevis_PinHandle", size=(0.12, 0.032, 0.036),
             location=(0.03, S.Y_HITCH_PIN, S.Z_HITCH_PIN + 0.125), bevel=0.006,
             mat_name="scv_red", col=col, parent=root)


def build_chassis_and_suspension(root):
    """Строит несущий чугунный остов, 4WD передний мост с карданом, задний мост и 3-точечную навеску."""
    col = get_or_create_collection("04_Tractor_Chassis_3PtHitch")
    _build_tractor_backbone_and_front_4wd(root, col)
    _build_rear_axle_and_3point_hitch(root, col)
