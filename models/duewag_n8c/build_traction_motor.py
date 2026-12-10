# -*- coding: utf-8 -*-
"""
Продольный тяговый электродвигатель постоянного тока DUEWAG (Längsmotor 600V DC, 217 kW)
для моторных тележек 1 (A) и 4 (B) трамвая DUEWAG N8C (1986).

Содержит полную музейную учебную внутреннюю конструкцию для кадра `15_engine_cutaway.jpg`:
- Съёмный оребрённый стальной корпус статора с лапами крепления, клеммной коробкой и заводской табличкой;
- Шихтованный сердечник статора с 4 главными и 4 добавочными полюсами и медными катушками возбуждения;
- Вращающийся якорь-ротор (привязан к `engine_crank_deg`!): вал на подшипниках качения,
  шихтованный пакет с 24 пазами и медными стержнями обмотки, лобовые части с бандажами,
  36-ламельный медный коллектор, 4 щёткодержателя с графитовыми щётками и крыльчатка охлаждения!
"""

import math
import specs as S
from geom_utils import (
    get_or_create_collection, make_empty, make_box, make_cylinder,
    make_hollow_cylinder, make_textured_plate, make_strut,
)


def _build_detailed_dc_traction_motor(tag, col, bogie_piv, full_cutaway_detail=True):
    """
    Строит продольный тяговый электродвигатель постоянного тока DUEWAG в локальных координатах тележки
    (центр на (0, 0, 0) = центр моторной тележки, ось ротора вдоль Y!).
    """
    L = S.MOTOR_LEN         # 0.760 м
    r_out = S.MOTOR_R_OUT   # 0.225 м
    r_rot = S.MOTOR_R_ROT   # 0.132 м

    # 1. СЪЁМНЫЙ ВНЕШНИЙ ОРЕБРЁННЫЙ КОРПУС СТАТОРА (скрывается в 15_engine_cutaway.jpg!)
    # Нижняя опора-корыто остаётся видимой в разрезе, а верхний кожух и торцевые щиты скрываются!
    make_hollow_cylinder(
        f"{tag}_OuterShell_Casing", r_outer=r_out, r_inner=r_out - 0.022, depth=L, segments=36,
        axis="Y", location=(0.0, 0.0, 0.0), mat_name="motor_housing_blue", col=col, parent=bogie_piv
    )
    # 12 продольных рёбер охлаждения снаружи статора
    for k in range(12):
        ang = 2.0 * math.pi * k / 12
        fx = (r_out + 0.012) * math.cos(ang)
        fz = (r_out + 0.012) * math.sin(ang)
        make_box(f"{tag}_OuterFin_{k}", (0.028, L - 0.08, 0.012),
                 (fx, 0.0, fz), rotation=(0.0, -ang, 0.0),
                 bevel=0.002, mat_name="motor_housing_blue", col=col, parent=bogie_piv)
    # Передний и задний подшипниковые щиты корпуса (тоже скрываются в разрезе)
    for sy, st in ((L * 0.5, "F"), (-L * 0.5, "R")):
        make_hollow_cylinder(
            f"{tag}_EndBell_{st}", r_outer=r_out + 0.005, r_inner=0.072, depth=0.042, segments=32,
            axis="Y", location=(0.0, sy, 0.0), mat_name="motor_housing_blue", col=col, parent=bogie_piv
        )

    # 4 массивные литые лапы крепления статора к продольным балкам рамы тележки (0 floating!)
    for sx, xt in ((1.0, "R"), (-1.0, "L")):
        for sy, yt in ((0.24, "F"), (-0.24, "R")):
            # Опорная консоль от статора до боковины рамы тележки (X = ±0.945, Z = +0.125)
            make_strut(
                f"{tag}_MountArm_{xt}_{yt}",
                (sx * (r_out - 0.02), sy, 0.06),
                (sx * 0.94, sy, 0.125),
                radius=0.032, segments=12, mat_name="bogie_grey", col=col, parent=bogie_piv
            )
    # Верхняя клеммная коробка 600V DC и заводская табличка DUEWAG (на корпусе)
    make_box(f"{tag}_TerminalBox", (0.18, 0.22, 0.095), (0.0, 0.0, r_out + 0.035),
             bevel=0.008, mat_name="chassis_black", col=col, parent=bogie_piv)
    make_textured_plate(
        f"{tag}_Nameplate", width=0.26, height=0.095, thickness=0.006, axis="X",
        location=(r_out + 0.014, 0.0, 0.0), mat_name="motor_nameplate", col=col, parent=bogie_piv
    )

    # 2. СТАТОРНЫЕ ПОЛЮСА И МЕДНЫЕ КАТУШКИ ВОЗБУЖДЕНИЯ (видны в 15_engine_cutaway.jpg!)
    # Нижняя опорная станина статора (не скрывается в разрезе, держит полюса!)
    make_box(f"{tag}_StatorCradle", (0.34, L - 0.06, 0.045), (0.0, 0.0, -r_out + 0.025),
             bevel=0.006, mat_name="cast_iron", col=col, parent=bogie_piv)
    # Непрерывное стальное ярмо-кольцо (тонкая задняя опора полюсов)
    make_hollow_cylinder(f"{tag}_StatorYokeRing", r_outer=r_out - 0.018, r_inner=r_out - 0.036,
                         depth=0.38, segments=32, axis="Y", location=(0.0, -0.02, 0.0),
                         mat_name="stator_laminations", col=col, parent=bogie_piv)

    if full_cutaway_detail:
        # 4 главных полюса (под 45°, 135°, 225°, 315°) + 4 добавочных полюса (0°, 90°, 180°, 270°)!
        # На передне-правой четверти (45°) оставляем один главный полюс укороченным для лучшего обзора ротора!
        for k in range(4):
            ang = math.radians(45 + k * 90)
            r_p = r_out - 0.056
            px, pz = r_p * math.cos(ang), r_p * math.sin(ang)
            # Шихтованный полюсный башмак
            make_box(f"{tag}_MainPoleCore_{k}", (0.068, 0.34, 0.095),
                     (px, -0.02, pz), rotation=(0.0, -ang, 0.0),
                     bevel=0.006, mat_name="stator_laminations", col=col, parent=bogie_piv)
            # Толстая медная катушка возбуждения вокруг главного полюса
            make_box(f"{tag}_MainPoleCoil_{k}", (0.056, 0.39, 0.136),
                     (px * 1.03, -0.02, pz * 1.03), rotation=(0.0, -ang, 0.0),
                     bevel=0.010, mat_name="copper_winding", col=col, parent=bogie_piv)
            # Два узких янтарных бандажных пояса по краям катушки (оставляют блеск меди открытым!)
            for by in (-0.15, 0.11):
                make_box(f"{tag}_MainPoleIns_{k}_{by:+.2f}", (0.062, 0.032, 0.144),
                         (px * 1.03, by, pz * 1.03), rotation=(0.0, -ang, 0.0),
                         bevel=0.004, mat_name="insulation_amber", col=col, parent=bogie_piv)

        # 4 добавочных полюса (коммутационные полюса между главными)
        for k in range(4):
            ang = math.radians(k * 90)
            r_ip = r_out - 0.052
            px, pz = r_ip * math.cos(ang), r_ip * math.sin(ang)
            make_box(f"{tag}_InterpoleCoil_{k}", (0.048, 0.32, 0.058),
                     (px, -0.02, pz), rotation=(0.0, -ang, 0.0),
                     bevel=0.006, mat_name="copper_winding", col=col, parent=bogie_piv)

    # 3. ВРАЩАЮЩИЙСЯ ЯКОРЬ-РОТОР (Piv_{tag}_Rotor -> вращается от engine_crank_deg!)
    piv_rot = make_empty(f"Piv_{tag}_Rotor", (0.0, 0.0, 0.0), col=col, parent=bogie_piv, size=0.10)

    # Главный продольный стальной вал ротора (выходит с ОБОИХ концов мотора к карданным муфтам!)
    make_cylinder(f"{tag}_RotorShaft", radius=0.042, depth=L + 0.24, segments=24, axis="Y",
                  location=(0.0, 0.0, 0.0), bevel=0.004, mat_name="machined_steel", col=col, parent=piv_rot)

    # 2 подшипника качения на переднем и заднем концах вала (остаются видны в разрезе!)
    for sy, st in ((L * 0.46, "F"), (-L * 0.46, "R")):
        make_hollow_cylinder(f"{tag}_BearingOuter_{st}", r_outer=0.088, r_inner=0.068, depth=0.046,
                             segments=24, axis="Y", location=(0.0, sy, 0.0),
                             mat_name="machined_steel", col=col, parent=bogie_piv)
        make_hollow_cylinder(f"{tag}_BearingInner_{st}", r_outer=0.056, r_inner=0.040, depth=0.046,
                             segments=24, axis="Y", location=(0.0, sy, 0.0),
                             mat_name="machined_steel", col=col, parent=piv_rot)
        if full_cutaway_detail:
            for b in range(10):
                ba = 2.0 * math.pi * b / 10
                make_cylinder(f"{tag}_BearingRoller_{st}_{b}", radius=0.009, depth=0.036, segments=10, axis="Y",
                              location=(0.062 * math.cos(ba), sy, 0.062 * math.sin(ba)),
                              mat_name="chrome", col=col, parent=piv_rot)

    # Пакет шихтованного железа якоря (сердечник ротора, Y = -0.22..+0.16)
    make_cylinder(f"{tag}_ArmatureCore", radius=r_rot - 0.008, depth=0.36, segments=32, axis="Y",
                  location=(0.0, -0.03, 0.0), bevel=0.004, mat_name="stator_laminations", col=col, parent=piv_rot)

    if full_cutaway_detail:
        # 24 зубца и 24 медных стержня якорной обмотки в пазах + лобовые части + 3 бандажных кольца!
        n_slots = 24
        for k in range(n_slots):
            ang = 2.0 * math.pi * k / n_slots
            # Медный стержень обмотки в пазу якоря
            cx = (r_rot - 0.006) * math.cos(ang)
            cz = (r_rot - 0.006) * math.sin(ang)
            make_box(f"{tag}_RotorBar_{k}", (0.014, 0.43, 0.012),
                     (cx, -0.03, cz), rotation=(0.0, -ang, 0.0),
                     bevel=0.002, mat_name="copper_winding", col=col, parent=piv_rot)
            # Стальной зубец между пазами
            ang_t = ang + math.pi / n_slots
            tx = (r_rot - 0.003) * math.cos(ang_t)
            tz = (r_rot - 0.003) * math.sin(ang_t)
            make_box(f"{tag}_RotorTooth_{k}", (0.014, 0.35, 0.009),
                     (tx, -0.03, tz), rotation=(0.0, -ang_t, 0.0),
                     mat_name="stator_laminations", col=col, parent=piv_rot)

        # Передние и задние лобовые части медной обмотки якоря + бандажные пояса
        for ey, et in ((0.185, "F"), (-0.235, "R")):
            make_cylinder(f"{tag}_EndWinding_{et}", radius=r_rot - 0.008, depth=0.075, segments=28, axis="Y",
                          location=(0.0, ey, 0.0), bevel=0.012, mat_name="copper_winding", col=col, parent=piv_rot)
            make_hollow_cylinder(f"{tag}_BandageRing_{et}", r_outer=r_rot + 0.002, r_inner=r_rot - 0.012,
                                 depth=0.022, segments=28, axis="Y", location=(0.0, ey, 0.0),
                                 mat_name="insulation_amber", col=col, parent=piv_rot)

        # 4. МЕДНЫЙ ПЛАСТИНЧАТЫЙ КОЛЛЕКТОР (36 медных ламелей с миканитовыми пазами, Y = +0.22..+0.33!)
        y_comm = 0.275
        make_cylinder(f"{tag}_CommHub", radius=0.082, depth=0.115, segments=28, axis="Y",
                      location=(0.0, y_comm, 0.0), mat_name="insulation_amber", col=col, parent=piv_rot)
        n_bars = 36
        for k in range(n_bars):
            ang = 2.0 * math.pi * k / n_bars
            r_c = 0.094
            make_box(f"{tag}_CommBar_{k}", (0.016, 0.108, 0.011),
                     (r_c * math.cos(ang), y_comm, r_c * math.sin(ang)),
                     rotation=(0.0, -ang, 0.0), bevel=0.001,
                     mat_name="commutator_copper", col=col, parent=piv_rot)
        # Петушки (выводы) от ламелей коллектора к лобовой обмотке
        make_cylinder(f"{tag}_CommRisers", radius=0.114, r_top=0.096, depth=0.028, segments=28, axis="Y",
                      location=(0.0, 0.215, 0.0), mat_name="commutator_copper", col=col, parent=piv_rot)

        # 5. ЩЁТКОДЕРЖАТЕЛИ (4 латунных кронштейна + графитовые щётки на коллекторе — не вращаются!)
        make_hollow_cylinder(f"{tag}_BrushYokeRing", r_outer=0.168, r_inner=0.148, depth=0.024, segments=28,
                             axis="Y", location=(0.0, y_comm + 0.052, 0.0),
                             mat_name="insulation_amber", col=col, parent=bogie_piv)
        # 2 стойки крепления траверсы щёток к станине
        for sx in (-0.155, 0.155):
            make_strut(f"{tag}_BrushRingMount_{sx:+.2f}", (sx, y_comm + 0.052, 0.0), (sx, 0.16, 0.0),
                       radius=0.011, segments=8, mat_name="machined_steel", col=col, parent=bogie_piv)
        for k in range(4):
            ang = math.radians(45 + k * 90)
            # Латунный щёткодержатель
            bh_r = 0.132
            make_box(f"{tag}_BrushHolder_{k}", (0.044, 0.062, 0.032),
                     (bh_r * math.cos(ang), y_comm, bh_r * math.sin(ang)),
                     rotation=(0.0, -ang, 0.0), bevel=0.003,
                     mat_name="gear_brass", col=col, parent=bogie_piv)
            # Графитовая щётка, плотно прилегающая к медному коллектору!
            cb_r = 0.109
            make_box(f"{tag}_CarbonBrush_{k}", (0.028, 0.046, 0.020),
                     (cb_r * math.cos(ang), y_comm, cb_r * math.sin(ang)),
                     rotation=(0.0, -ang, 0.0), bevel=0.002,
                     mat_name="carbon_strip", col=col, parent=bogie_piv)
            # Палец крепления щёткодержателя к траверсе
            make_strut(f"{tag}_BrushStud_{k}",
                       (0.156 * math.cos(ang), y_comm + 0.052, 0.156 * math.sin(ang)),
                       (bh_r * math.cos(ang), y_comm, bh_r * math.sin(ang)),
                       radius=0.008, segments=8, mat_name="gear_brass", col=col, parent=bogie_piv)

        # 6. Крыльчатка вентилятора самовентиляции на заднем конце вала (Y = -0.30)
        y_fan = -0.295
        make_cylinder(f"{tag}_FanHub", radius=0.085, depth=0.036, segments=20, axis="Y",
                      location=(0.0, y_fan, 0.0), mat_name="cast_aluminum", col=col, parent=piv_rot)
        for k in range(12):
            ang = 2.0 * math.pi * k / 12
            make_box(f"{tag}_FanBlade_{k}", (0.068, 0.042, 0.008),
                     (0.115 * math.cos(ang), y_fan, 0.115 * math.sin(ang)),
                     rotation=(0.0, -ang + 0.25, 0.0),
                     mat_name="cast_aluminum", col=col, parent=piv_rot)

    return piv_rot


def build_traction_motors(bogie_pivs):
    """Строит продольные тяговые электродвигатели постоянного тока DUEWAG в моторных тележках 1 и 4."""
    col_mot = get_or_create_collection("08_Traction_Motor_DUEWAG")
    rot_a = _build_detailed_dc_traction_motor("MotorA", col_mot, bogie_pivs["Bogie_1"], full_cutaway_detail=True)
    rot_b = _build_detailed_dc_traction_motor("MotorB", col_mot, bogie_pivs["Bogie_4"], full_cutaway_detail=False)
    return {"MotorA_Rotor": rot_a, "MotorB_Rotor": rot_b}
