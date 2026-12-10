# -*- coding: utf-8 -*-
"""
Сверхжёсткое 3-осное полноприводное шасси 6×6 автокрана 50 т (`generic_mobile_crane`):
- сварная коробчатая рама (2 лонжерона + 7 поперечин + косынки + опорный стакан ОПУ);
- 4 встроенных выдвижных гидравлических аутригера (H-type: двухкамерные короба,
  выдвижные балки с красно-белой штриховкой, вертикальные гидроцилиндры,
  хромированные штоки и круглые стальные опорные плиты Ø0.50 м);
- 3 массивных ведущих/управляемых моста 6×6 (оси 1 и 3 управляемые с рулевыми цилиндрами,
  ось 2 проходная с входным и выходным редуктором);
- гидропневматическая подвеска (6 вертикальных стоек + 6 сферических гидроаккумуляторов +
  продольные реактивные тяги и поперечные тяги Панара);
- рифлёная алюминиевая палуба, арки-крылья всех 6 колёс, топливный и гидравлический баки,
  пневморесиверы, инструментальные ящики, подкладки аутригеров и бортовые лестницы.
"""

import math
import bpy
import bmesh
from mathutils import Vector

import specs as S
from geom_utils import (
    get_or_create_collection, make_empty, make_box, make_cylinder,
    make_hollow_cylinder, make_beam, make_rod, make_tube_along_points,
    make_uv_plate, create_mesh_object, assign_box_uv,
)


def _build_main_box_frame(col, root):
    """Сварная сверхжёсткая коробчатая рама 6×6 длиной 9.35 м."""
    y_f = S.Y_CHASSIS_FRONT - 0.08
    y_r = S.Y_CHASSIS_REAR + 0.08
    frame_len = y_f - y_r
    y_mid = 0.5 * (y_f + y_r)
    z_mid = 0.5 * (S.Z_FRAME_BOT + S.Z_FRAME_TOP)
    h_frame = S.Z_FRAME_TOP - S.Z_FRAME_BOT

    # Два главных коробчатых лонжерона (X = ±0.56 м)
    for side, sname in ((-1, "L"), (+1, "R")):
        x = side * S.FRAME_HALF_W
        make_box(f"Frame_MainRail_{sname}", (S.FRAME_RAIL_W, frame_len, h_frame),
                 location=(x, y_mid, z_mid), bevel=0.012, mat_name="chassis_graphite", col=col, parent=root)
        # Верхняя и нижняя усиленные полки-накладки лонжерона
        make_box(f"Frame_TopFlange_{sname}", (S.FRAME_RAIL_W + 0.04, frame_len - 0.10, 0.032),
                 location=(x, y_mid, S.Z_FRAME_TOP - 0.014), bevel=0.005, mat_name="chassis_graphite", col=col, parent=root)
        make_box(f"Frame_BotFlange_{sname}", (S.FRAME_RAIL_W + 0.04, frame_len - 0.10, 0.032),
                 location=(x, y_mid, S.Z_FRAME_BOT + 0.014), bevel=0.005, mat_name="chassis_graphite", col=col, parent=root)

    # Поперечины рамы (между лонжеронами, прочно сшивают раму на кручение!)
    cross_ys = [
        (+3.68, 0.24, 0.36),   # передняя головная поперечина (под кабину и бампер)
        (+2.22, 0.22, 0.36),   # опора задней стенки кабины / стойка-ложемент стрелы
        (+1.35, 0.22, 0.22),   # верхняя перемычка над 1-м мостом (клиренс над мостом!)
        (-1.30, 0.22, 0.22),   # перемычка над 2-м мостом
        (-2.125, 0.90, 0.38),  # массивная крестовина-основание под ОПУ!
        (-2.95, 0.22, 0.22),   # перемычка над 3-м мостом
        (-5.32, 0.26, 0.38),   # задняя головная поперечина (под задний бампер)
    ]
    inner_span = 2.0 * S.FRAME_HALF_W
    for idx, (cy, clen, ch) in enumerate(cross_ys, start=1):
        cz = S.Z_FRAME_TOP - ch * 0.5 - 0.01
        make_box(f"Frame_Crossmember_{idx}", (inner_span, clen, ch),
                 location=(0.0, cy, cz), bevel=0.010, mat_name="chassis_graphite", col=col, parent=root)

    # Нижняя бронеплита картера / раздатки в центральной зоне
    make_box("Frame_CenterSubframe_L", (0.14, 2.35, 0.14),
             location=(-0.44, -0.55, S.Z_FRAME_BOT - 0.04), bevel=0.008, mat_name="chassis_graphite", col=col, parent=root)
    make_box("Frame_CenterSubframe_R", (0.14, 2.35, 0.14),
             location=(+0.44, -0.55, S.Z_FRAME_BOT - 0.04), bevel=0.008, mat_name="chassis_graphite", col=col, parent=root)
    # Опорный цилиндрический пьедестал рамы под ОПУ (Slewing Pedestal)
    make_cylinder("Frame_SlewPedestal_Base", radius=S.SLEW_RING_R + 0.08, depth=0.22, segments=48,
                  axis="Z", location=(0.0, S.Y_SLEW_CENTER, S.Z_DECK_TOP - 0.06), bevel=0.012,
                  mat_name="chassis_graphite", col=col, parent=root)
    # 4 мощные диагональные укосины от пьедестала ОПУ к коробам аутригеров и лонжеронам
    for sx in (-1, 1):
        for sy_off in (-1, 1):
            p1 = (sx * 0.56, S.Y_SLEW_CENTER + sy_off * 0.65, S.Z_FRAME_TOP - 0.04)
            p2 = (sx * 0.85, S.Y_SLEW_CENTER + sy_off * 0.25, S.Z_FRAME_TOP + 0.02)
            make_beam(f"Frame_SlewGusset_{sx:+d}_{sy_off:+d}", p1, p2, width=0.14, height=0.18,
                      mat_name="chassis_graphite", col=col, parent=root)


def _build_outriggers(col, root):
    """
    4 встроенных гидравлических аутригера (H-type):
    - передняя пара на Y = +0.260 м, задняя пара на Y = -4.320 м;
    - двухкамерные стальные короба (левая и правая балки смещены по Y на ±0.10 м,
      чтобы балки длиной 2.08 м полностью входили внутрь шасси без пересечения!);
    - пивоты `Outrig_*_Ext` (горизонтальный ход ±1.55 м) и дочерние `Outrig_*_Jack` (ход вниз 0.44 м).
    """
    outrigger_pivots = {}
    h_box = S.OUTRIG_BOX_Z_TOP - S.OUTRIG_BOX_Z_BOT
    z_box = 0.5 * (S.OUTRIG_BOX_Z_BOT + S.OUTRIG_BOX_Z_TOP)

    for pair_tag, y_pair in (("F", S.Y_OUTRIGGER_F), ("R", S.Y_OUTRIGGER_R)):
        # Главный поперечный сварной короб (ширина 2.28 м, с усилительными накладками)
        make_box(f"Outrig_Housing_{pair_tag}", (2.26, S.OUTRIG_BOX_LEN_Y + 0.06, h_box),
                 location=(0.0, y_pair, z_box), bevel=0.012, mat_name="chassis_graphite", col=col, parent=root)
        # Торцевые кобальтово-синие фланцы коробов
        for side, sname in ((-1, "L"), (+1, "R")):
            make_box(f"Outrig_HousingFlange_{pair_tag}{sname}", (0.04, S.OUTRIG_BOX_LEN_Y + 0.12, h_box + 0.05),
                     location=(side * 1.12, y_pair, z_box), bevel=0.008, mat_name="paint_cobalt_blue", col=col, parent=root)
            # Запирающий стопорный палец с красной рукояткой сверху короба
            make_cylinder(f"Outrig_LockPin_{pair_tag}{sname}", radius=0.024, depth=0.16, segments=16,
                          location=(side * 1.04, y_pair + side * 0.10, S.OUTRIG_BOX_Z_TOP + 0.06),
                          mat_name="paint_safety_red", col=col, parent=root)

        # Левая (L) и правая (R) выдвижные балки + вертикальные гидроцилиндры + штоки с плитами!
        for side, sname in ((-1, "L"), (+1, "R")):
            tag = f"{pair_tag}{sname}"
            y_beam = y_pair + (0.105 if side < 0 else -0.105)
            x_cyl = side * S.OUTRIG_BEAM_X_STOW

            # Пивот горизонтального выдвижения балки (стоит в центре вертикального цилиндра в сложенном виде)
            ext_piv = make_empty(f"Outrig_{tag}_Ext", location=(x_cyl, y_beam, z_box), col=col, parent=root, size=0.14)
            outrigger_pivots[f"Outrig_{tag}_Ext"] = ext_piv

            # Выдвижная телескопическая стальная балка (длина 2.02 м уходит вглубь короба -> не вылетает при +1.55 м!)
            beam_len = 2.02
            make_box(f"Outrig_Beam_{tag}", (beam_len, 0.175, 0.34),
                     location=(-side * (beam_len * 0.5 - 0.04), 0.0, 0.0),
                     bevel=0.008, mat_name="graphite_panel", col=col, parent=ext_piv)
            # Контрастная красно-белая предупредительная полоса вдоль боковин выдвижной балки!
            for face_dir, fy in (("+Y", +0.090), ("-Y", -0.090)):
                make_uv_plate(f"Outrig_BeamStripe_{tag}_{face_dir}", width=1.62, height=0.22, thickness=0.006,
                              facing=face_dir, location=(-side * 0.90, fy, 0.0),
                              mat_name="hazard_red_white", col=col, parent=ext_piv)
            # Мощный оголовок-кожух на наружном конце балки (кобальтово-синий + красно-белый торец!)
            make_box(f"Outrig_HeadBox_{tag}", (0.28, 0.25, 0.42),
                     location=(0.0, 0.0, 0.02), bevel=0.012, mat_name="paint_cobalt_blue", col=col, parent=ext_piv)
            make_uv_plate(f"Outrig_HeadHazard_{tag}", width=0.22, height=0.34, thickness=0.008,
                          facing="-X" if side < 0 else "+X", location=(side * 0.142, 0.0, 0.02),
                          mat_name="hazard_red_white", col=col, parent=ext_piv)

            # Корпус вертикального гидроцилиндра аутригера (Ø0.20 м, высота 0.86 м, верх над балкой!)
            make_cylinder(f"Outrig_JackCyl_{tag}", radius=0.098, depth=0.88, segments=28,
                          location=(0.0, 0.0, 0.08), bevel=0.008, mat_name="paint_cobalt_blue", col=col, parent=ext_piv)
            make_cylinder(f"Outrig_JackCap_{tag}", radius=0.112, depth=0.06, segments=28,
                          location=(0.0, 0.0, 0.52), bevel=0.006, mat_name="chassis_graphite", col=col, parent=ext_piv)
            make_cylinder(f"Outrig_JackGland_{tag}", radius=0.106, depth=0.07, segments=28,
                          location=(0.0, 0.0, -0.36), bevel=0.005, mat_name="machined_steel", col=col, parent=ext_piv)
            # Гидравлический шланг питания цилиндра вдоль балки
            make_tube_along_points(
                f"Outrig_HydHose_{tag}",
                [(0.0, 0.0, 0.46), (-side * 0.14, 0.0, 0.44), (-side * 0.24, 0.0, 0.20), (-side * 0.72, 0.0, 0.18)],
                radius=0.016, segments=10, samples=16, mat_name="hydraulic_hose", col=col, parent=ext_piv
            )

            # Дочерний пивот вертикального штока и опорной плиты (опускается вниз на -0.44 м до Z=0.000!)
            z_pad_loc = S.OUTRIG_PAD_Z_STOW - z_box
            jack_piv = make_empty(f"Outrig_{tag}_Jack", location=(0.0, 0.0, 0.0), col=col, parent=ext_piv, size=0.10)
            outrigger_pivots[f"Outrig_{tag}_Jack"] = jack_piv

            # Толстый хромированный шток гидроопоры (уходит глубоко внутрь корпуса цилиндра -> 0 разрывов при -0.44 м!)
            rod_len = 0.94
            z_rod_bot = z_pad_loc + 0.10
            make_cylinder(f"Outrig_ChromeRod_{tag}", radius=0.068, depth=rod_len, segments=24,
                          location=(0.0, 0.0, z_rod_bot + rod_len * 0.5), mat_name="hydraulic_chrome", col=col, parent=jack_piv)
            # Шаровой шарнир и фланец крепления опорной плиты
            make_cylinder(f"Outrig_BallJoint_{tag}", radius=0.095, depth=0.10, segments=20,
                          location=(0.0, 0.0, z_pad_loc + 0.09), bevel=0.008, mat_name="chassis_graphite", col=col, parent=jack_piv)
            # Массивная круглая стальная опорная плита (Ø0.50 м, толщина 0.065 м, низ строго на Z_pad_loc!)
            make_cylinder(f"Outrig_PadDisc_{tag}", radius=S.OUTRIG_PAD_R, depth=0.062, segments=32,
                          location=(0.0, 0.0, z_pad_loc + 0.031), bevel=0.008, mat_name="chassis_graphite", col=col, parent=jack_piv)
            # Красно-белое/красное сигнальное кольцо по периметру плиты и 4 ребра жёсткости
            make_hollow_cylinder(f"Outrig_PadRim_{tag}", r_outer=S.OUTRIG_PAD_R + 0.006, r_inner=S.OUTRIG_PAD_R - 0.025,
                                 depth=0.044, segments=32, location=(0.0, 0.0, z_pad_loc + 0.034),
                                 mat_name="paint_safety_red", col=col, parent=jack_piv)
            for k in range(4):
                ang = k * math.pi * 0.5 + math.pi * 0.25
                rx = math.cos(ang) * 0.15
                ry = math.sin(ang) * 0.15
                make_box(f"Outrig_PadRib_{tag}_{k}", (0.16, 0.028, 0.055),
                         location=(rx, ry, z_pad_loc + 0.070), rotation=(0.0, 0.0, ang),
                         bevel=0.003, mat_name="chassis_graphite", col=col, parent=jack_piv)

    return outrigger_pivots


def _build_axles_and_hydropneumatic_suspension(col, root):
    """
    3 массивных ведущих/управляемых моста 6×6 + гидропневматическая подвеска Niveaumatik:
    - Мост 1 (Y = +1.350): ведущий управляемый, рулевые цилиндры + тяга.
    - Мост 2 (Y = -1.300): ведущий проходной (два фланца карданов!).
    - Мост 3 (Y = -2.950): ведущий управляемый (в противофазе с 1-й осью!), рулевые цилиндры + тяга.
    """
    for idx, (ya, is_steered, is_through) in enumerate([
        (S.Y_AXLE_1, True,  False),
        (S.Y_AXLE_2, False, True),
        (S.Y_AXLE_3, True,  False),
    ], start=1):
        za = S.Z_AXLE
        # Главная массивная чугунная балка моста от левого до правого кулака
        beam_w = 1.62 if is_steered else 1.76
        make_box(f"Axle{idx}_MainBeam", (beam_w, 0.22, 0.22),
                 location=(0.0, ya, za), bevel=0.028, mat_name="chassis_graphite", col=col, parent=root)
        # Центральный корпус главной передачи (дифференциал с рёбрами и болтами крышки)
        make_cylinder(f"Axle{idx}_DiffHousing", radius=0.225, depth=0.34, segments=28, axis="Y",
                      location=(0.0, ya, za), bevel=0.018, mat_name="cast_iron_block", col=col, parent=root)
        make_cylinder(f"Axle{idx}_DiffCoverR", radius=0.215, depth=0.07, segments=24, axis="Y",
                      location=(0.0, ya - 0.18, za), bevel=0.012, mat_name="chassis_graphite", col=col, parent=root)
        make_cylinder(f"Axle{idx}_DiffCoverF", radius=0.215, depth=0.07, segments=24, axis="Y",
                      location=(0.0, ya + 0.18, za), bevel=0.012, mat_name="chassis_graphite", col=col, parent=root)
        # Приводной фланец хвостовика редуктора (на 1-м сзади, на 2-м спереди и сзади, на 3-м спереди!)
        if idx == 1:
            make_cylinder("Axle1_PinionFlange", radius=0.082, depth=0.14, segments=20, axis="Y",
                          location=(0.0, ya - 0.24, za + 0.04), mat_name="machined_steel", col=col, parent=root)
        elif is_through:
            make_cylinder("Axle2_PinionFlangeF", radius=0.088, depth=0.16, segments=20, axis="Y",
                          location=(0.0, ya + 0.25, za + 0.05), mat_name="machined_steel", col=col, parent=root)
            make_cylinder("Axle2_PinionFlangeR", radius=0.082, depth=0.16, segments=20, axis="Y",
                          location=(0.0, ya - 0.25, za + 0.05), mat_name="machined_steel", col=col, parent=root)
            # Верхний проходной редуктор-делитель 2-го моста
            make_box("Axle2_ThroughDriveBox", (0.28, 0.36, 0.18),
                     location=(0.0, ya, za + 0.18), bevel=0.015, mat_name="cast_iron_block", col=col, parent=root)
        else:
            make_cylinder("Axle3_PinionFlange", radius=0.082, depth=0.14, segments=20, axis="Y",
                          location=(0.0, ya + 0.24, za + 0.04), mat_name="machined_steel", col=col, parent=root)

        # Шкворневые вилки и гидравлическое рулевое управление для 1-й и 3-й осей
        if is_steered:
            for side, sname in ((-1, "L"), (+1, "R")):
                xk = side * 0.80
                make_cylinder(f"Axle{idx}_KingpinHousing_{sname}", radius=0.095, depth=0.34, segments=20,
                              location=(xk, ya, za), bevel=0.010, mat_name="cast_iron_block", col=col, parent=root)
                make_cylinder(f"Axle{idx}_KingpinCapTop_{sname}", radius=0.072, depth=0.04, segments=16,
                              location=(xk, ya, za + 0.18), mat_name="machined_steel", col=col, parent=root)
                make_cylinder(f"Axle{idx}_KingpinCapBot_{sname}", radius=0.072, depth=0.04, segments=16,
                              location=(xk, ya, za - 0.18), mat_name="machined_steel", col=col, parent=root)
                # Рулевой гидроцилиндр к кулаку
                y_st = ya - 0.19 if idx == 1 else ya + 0.19
                make_rod(f"Axle{idx}_SteerCylBody_{sname}", (side * 0.18, y_st, za - 0.03),
                         (side * 0.56, y_st, za - 0.03), radius=0.042, segments=16,
                         mat_name="paint_cobalt_blue", col=col, parent=root)
                make_rod(f"Axle{idx}_SteerCylRod_{sname}", (side * 0.52, y_st, za - 0.03),
                         (side * 0.78, y_st, za - 0.03), radius=0.024, segments=14,
                         mat_name="hydraulic_chrome", col=col, parent=root)
                make_beam(f"Axle{idx}_SteerArm_{sname}", (xk, ya, za - 0.03), (side * 0.78, y_st, za - 0.03),
                          width=0.06, height=0.06, mat_name="forged_steel", col=col, parent=root)
            # Поперечная рулевая трапеция (тяга)
            y_tie = ya - 0.19 if idx == 1 else ya + 0.19
            make_rod(f"Axle{idx}_TieRod", (-0.79, y_tie, za - 0.09), (+0.79, y_tie, za - 0.09),
                     radius=0.024, segments=14, mat_name="forged_steel", col=col, parent=root)
            for side, sname in ((-1, "L"), (+1, "R")):
                make_beam(f"Axle{idx}_TieArm_{sname}", (side * 0.80, ya, za - 0.09), (side * 0.79, y_tie, za - 0.09),
                          width=0.05, height=0.05, mat_name="forged_steel", col=col, parent=root)

        # ГИДРОПНЕВМАТИЧЕСКАЯ ПОДВЕСКА (2 стойки + 2 сферических аккумулятора + продольные тяги + тяга Панара!)
        for side, sname in ((-1, "L"), (+1, "R")):
            xs = side * 0.68
            # Кронштейн на мосту и на раме
            make_box(f"Axle{idx}_SuspBrkLow_{sname}", (0.14, 0.16, 0.14),
                     location=(xs, ya, za + 0.12), bevel=0.008, mat_name="chassis_graphite", col=col, parent=root)
            make_box(f"Axle{idx}_SuspBrkTop_{sname}", (0.24, 0.18, 0.16),
                     location=(side * 0.62, ya, S.Z_FRAME_TOP - 0.06), bevel=0.008, mat_name="chassis_graphite", col=col, parent=root)
            # Вертикальный гидропневматический цилиндр подвески (корпус + хромированный шток)
            make_cylinder(f"Axle{idx}_HydroSuspCyl_{sname}", radius=0.066, depth=0.36, segments=20,
                          location=(xs, ya, za + 0.45), bevel=0.006, mat_name="paint_cobalt_blue", col=col, parent=root)
            make_cylinder(f"Axle{idx}_HydroSuspRod_{sname}", radius=0.044, depth=0.34, segments=18,
                          location=(xs, ya, za + 0.25), mat_name="hydraulic_chrome", col=col, parent=root)
            # Сферический азотный гидроаккумулятор (прикручен к кронштейну рядом со стойкой!)
            bm_acc = bmesh.new()
            bmesh.ops.create_uvsphere(bm_acc, u_segments=18, v_segments=12, radius=0.095)
            create_mesh_object(f"Axle{idx}_HydroAccum_{sname}", bm_acc, mat_name="graphite_panel",
                               col=col, parent=root, location=(side * 0.56, ya + 0.15, S.Z_FRAME_BOT + 0.14))
            make_rod(f"Axle{idx}_AccumPipe_{sname}", (side * 0.56, ya + 0.15, S.Z_FRAME_BOT + 0.14),
                     (xs, ya, za + 0.52), radius=0.015, segments=10, mat_name="machined_steel", col=col, parent=root)

            # Продольные нижние и верхние реактивные штанги от рамы к мосту
            dir_y = -1.0 if idx == 1 else +1.0
            y_anchor = ya + dir_y * 0.56
            make_rod(f"Axle{idx}_RadiusArmLow_{sname}", (side * 0.56, y_anchor, S.Z_FRAME_BOT + 0.02),
                     (side * 0.62, ya, za - 0.06), radius=0.032, segments=14, mat_name="forged_steel", col=col, parent=root)
            make_rod(f"Axle{idx}_RadiusArmTop_{sname}", (side * 0.50, y_anchor, S.Z_FRAME_BOT + 0.12),
                     (side * 0.36, ya, za + 0.14), radius=0.028, segments=14, mat_name="forged_steel", col=col, parent=root)
            make_box(f"Axle{idx}_ArmFrameBracket_{sname}", (0.14, 0.16, 0.22),
                     location=(side * 0.54, y_anchor, S.Z_FRAME_BOT + 0.05), bevel=0.008,
                     mat_name="chassis_graphite", col=col, parent=root)

        # Поперечная тяга Панара (держит мост от боковых смещений!)
        make_rod(f"Axle{idx}_PanhardRod", (-0.54, ya + 0.14, S.Z_FRAME_BOT + 0.04),
                 (+0.62, ya + 0.12, za + 0.11), radius=0.026, segments=14, mat_name="forged_steel", col=col, parent=root)


def _build_deck_fenders_and_equipment(col, root):
    """Рифлёная алюминиевая палуба, арки-крылья 6 колёс, топливный/гидробаки, ресиверы и лестницы."""
    # Палуба шасси (4 рифлёные алюминиевые секции вокруг моторного отсека и ОПУ!)
    # 1. Передняя палуба между кабиной и моторным отсеком (над 1-й осью)
    make_box("Deck_FrontSection", (1.64, 1.24, 0.075),
             location=(0.0, +1.50, S.Z_DECK_TOP - 0.0375), bevel=0.008,
             mat_name="deck_checker_alu", col=col, parent=root, uv_box_scale=1.6)
    # 2. Боковые проходы палубы вдоль моторного отсека (слева и справа от капота)
    for side, sname in ((-1, "L"), (+1, "R")):
        make_box(f"Deck_SideWalk_{sname}", (0.34, 2.02, 0.075),
                 location=(side * 0.90, -0.06, S.Z_DECK_TOP - 0.0375), bevel=0.008,
                 mat_name="deck_checker_alu", col=col, parent=root, uv_box_scale=1.6)
    # 3. Задняя палуба вокруг ОПУ и за 3-й осью (до заднего бампера)
    make_box("Deck_RearSection_Mid", (1.64, 2.90, 0.075),
             location=(0.0, -2.50, S.Z_DECK_TOP - 0.0375), bevel=0.008,
             mat_name="deck_checker_alu", col=col, parent=root, uv_box_scale=1.6)
    make_box("Deck_RearSection_Tail", (2.46, 1.56, 0.075),
             location=(0.0, -4.72, S.Z_DECK_TOP - 0.0375), bevel=0.008,
             mat_name="deck_checker_alu", col=col, parent=root, uv_box_scale=1.6)

    # Боковые силовые обвесы / крылья-арки над всеми 6 вездеходными колёсами 16.00 R25!
    # Высота шины 1.36 м -> верх крыла на Z = 1.48 м (клиренс 12 см на ход гидроподвески!)
    z_fend_top = 1.485
    for idx, ya in enumerate(S.AXLE_Y_LIST, start=1):
        for side, sname in ((-1, "L"), (+1, "R")):
            xf = side * 1.045
            # Верхняя горизонтальная полка крыла (графитово-серая)
            make_box(f"Fender_Axle{idx}_{sname}_Top", (0.48, 0.96, 0.045),
                     location=(xf, ya, z_fend_top), bevel=0.008, mat_name="graphite_panel", col=col, parent=root)
            # Передний и задний наклонные скаты крыла (огибают шину Ø1.36 м вниз!)
            for dy_s, ang_x, stag in ((+0.64, -0.72, "F"), (-0.64, +0.72, "R")):
                make_box(f"Fender_Axle{idx}_{sname}_{stag}", (0.48, 0.56, 0.045),
                         location=(xf, ya + dy_s, z_fend_top - 0.19), rotation=(ang_x, 0.0, 0.0),
                         bevel=0.008, mat_name="graphite_panel", col=col, parent=root)
            # Внутренний брызговик-щиток (жёстко приваривает крыло к лонжерону рамы!)
            make_box(f"Fender_Axle{idx}_{sname}_InnerWall", (0.28, 1.36, 0.36),
                     location=(side * 0.74, ya, z_fend_top - 0.16), bevel=0.006,
                     mat_name="chassis_graphite", col=col, parent=root)
            # Задний резиновый брызговик на каждом крыле (прочно прикручен к заднему скату крыла!)
            make_box(f"Mudflap_Axle{idx}_{sname}", (0.46, 0.024, 0.38),
                     location=(xf, ya - 0.81, z_fend_top - 0.50), bevel=0.003,
                     mat_name="rubber_black", col=col, parent=root)
            # Кобальтово-синий фирменный боковой кант крыла
            make_box(f"Fender_Axle{idx}_{sname}_Trim", (0.032, 0.96, 0.075),
                     location=(side * 1.265, ya, z_fend_top - 0.015), bevel=0.005,
                     mat_name="paint_cobalt_blue", col=col, parent=root)

    # Перемычка-подкрылок между 2-й и 3-й осями (соединяет 2-е и 3-е крылья в единый мощный блок!)
    for side, sname in ((-1, "L"), (+1, "R")):
        make_box(f"Fender_Bridge23_{sname}", (0.48, 0.42, 0.055),
                 location=(side * 1.045, -2.125, z_fend_top - 0.005), bevel=0.006,
                 mat_name="graphite_panel", col=col, parent=root)
        make_box(f"Fender_Bridge23_Inner_{sname}", (0.28, 0.48, 0.36),
                 location=(side * 0.74, -2.125, z_fend_top - 0.16), bevel=0.006,
                 mat_name="chassis_graphite", col=col, parent=root)

    # ТОПЛИВНЫЙ БАК (слева между передним аутригером и 2-й осью) И ГИДРОБАК (справа)
    # 1. Слева (X = -0.96, Y = -0.28): алюминиевый дизельный бак 400 л с лентами крепления и горловиной
    make_box("Chassis_FuelTank_Alu", (0.50, 0.56, 0.46),
             location=(-0.96, -0.28, 1.06), bevel=0.024, mat_name="alu_tank", col=col, parent=root)
    for dy_str in (-0.16, +0.16):
        make_box(f"FuelTank_Strap_{dy_str:+.2f}", (0.53, 0.045, 0.48),
                 location=(-0.96, -0.28 + dy_str, 1.06), bevel=0.005, mat_name="chassis_graphite", col=col, parent=root)
    make_box("FuelTank_FrameMount", (0.34, 0.46, 0.34),
             location=(-0.68, -0.28, 1.12), bevel=0.006, mat_name="chassis_graphite", col=col, parent=root)
    make_cylinder("FuelTank_Cap", radius=0.048, depth=0.06, segments=18,
                  location=(-1.06, -0.28, 1.31), bevel=0.005, mat_name="trim_black_matte", col=col, parent=root)

    # 2. Справа (X = +0.96, Y = -0.28): кобальтово-синий бак гидравлического масла 550 л + сапун + уровнемер
    make_box("Chassis_HydraulicTank", (0.50, 0.56, 0.48),
             location=(+0.96, -0.28, 1.07), bevel=0.020, mat_name="paint_cobalt_blue", col=col, parent=root)
    make_box("HydTank_FrameMount", (0.34, 0.46, 0.34),
             location=(+0.68, -0.28, 1.12), bevel=0.006, mat_name="chassis_graphite", col=col, parent=root)
    make_cylinder("HydTank_FilterTop", radius=0.068, depth=0.14, segments=20,
                  location=(+0.96, -0.28, 1.36), bevel=0.006, mat_name="machined_aluminum", col=col, parent=root)
    make_box("HydTank_SightGlass", (0.022, 0.045, 0.24),
             location=(+1.215, -0.28, 1.08), bevel=0.003, mat_name="chrome", col=col, parent=root)

    # 3. Задние боковые инструментальные ящики и кассеты полимерных опорных подкладок (за задними аутригерами!)
    for side, sname in ((-1, "L"), (+1, "R")):
        make_box(f"Chassis_RearToolbox_{sname}", (0.58, 0.72, 0.44),
                 location=(side * 0.94, -5.00, 1.14), bevel=0.012, mat_name="paint_white", col=col, parent=root)
        make_box(f"Chassis_RearToolbox_Trim_{sname}", (0.020, 0.66, 0.11),
                 location=(side * 1.235, -5.00, 1.04), bevel=0.004, mat_name="paint_cobalt_blue", col=col, parent=root)
        # Безопасная ручка-защёлка ящика
        make_box(f"Chassis_RearToolbox_Latch_{sname}", (0.026, 0.14, 0.07),
                 location=(side * 1.238, -5.00, 1.22), bevel=0.004, mat_name="trim_black_matte", col=col, parent=root)
        # Держатель запасной опорной подкладки под задним ящиком (вплотную к низу ящика Z=0.92!)
        make_box(f"Chassis_PadCarrier_{sname}", (0.54, 0.54, 0.11),
                 location=(side * 0.92, -5.00, 0.895), bevel=0.008, mat_name="chassis_graphite", col=col, parent=root)
        # Ступенька-лесенка для подъёма на палубу шасси (с обоих бортов перед 2-й осью)
        make_box(f"Chassis_DeckLadder_L_{sname}", (0.04, 0.04, 0.56),
                 location=(side * 1.22, -0.60, 1.12), mat_name="chassis_graphite", col=col, parent=root)
        make_box(f"Chassis_DeckLadder_R_{sname}", (0.04, 0.04, 0.56),
                 location=(side * 1.22, -0.34, 1.12), mat_name="chassis_graphite", col=col, parent=root)
        for sz in (0.86, 1.08, 1.30):
            make_box(f"Chassis_DeckLadder_Step_{sname}_{sz:.2f}", (0.14, 0.28, 0.032),
                     location=(side * 1.18, -0.47, sz), bevel=0.004, mat_name="step_checker_dark", col=col, parent=root)

    # 4. 3 пневматических ресивера тормозной системы 6×6 (внутри рамы под палубой за 2-й осью и у 1-й оси)
    for ri, (rx, ry, rz) in enumerate([(-0.26, +2.00, 0.88), (+0.26, +2.00, 0.88), (0.00, -4.85, 0.84)], start=1):
        make_cylinder(f"Chassis_AirTank_{ri}", radius=0.115, depth=0.68, segments=22, axis="X",
                      location=(rx, ry, rz), bevel=0.014, mat_name="chassis_graphite", col=col, parent=root)
        for dx_s in (-0.20, +0.20):
            make_beam(f"Chassis_AirTankBrk_{ri}_{dx_s:+.2f}", (rx + dx_s, ry, rz + 0.08),
                      (rx + dx_s, ry, S.Z_DECK_TOP - 0.02), width=0.05, height=0.05,
                      mat_name="chassis_graphite", col=col, parent=root)


def build_chassis_and_suspension(root):
    """Создаёт полную 3-осную раму 6×6, 4 аутригера, 3 моста, гидроподвеску и палубу."""
    col_ch = get_or_create_collection("02_Chassis_6x6_Outriggers")
    _build_main_box_frame(col_ch, root)
    outrigger_pivots = _build_outriggers(col_ch, root)
    _build_axles_and_hydropneumatic_suspension(col_ch, root)
    _build_deck_fenders_and_equipment(col_ch, root)
    return outrigger_pivots
