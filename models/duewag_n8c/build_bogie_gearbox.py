# -*- coding: utf-8 -*-
"""
Карданно-конический редуктор тележки DUEWAG (`Tandem-Hohlwellenantrieb` с двумя коническими парами,
полым валом, резино-металлическими эластичными муфтами и вскрытым узлом рельсового тормоза)
для кадра `16_gearbox_cutaway.jpg`!

Установлен на моторной тележке 1 (A, полная учебная детализация) и моторной тележке 4 (B).
"""

import math
import specs as S
from geom_utils import (
    get_or_create_collection, make_empty, make_box, make_cylinder,
    make_hollow_cylinder, make_bevel_gear, make_strut, make_coil_spring,
)


def _build_hohlwellen_drive(tag, col, bogie_piv, detailed_cutaway=True):
    """
    Строит сдвоенный продольный привод DUEWAG:
    - 2 эластичные карданные муфты и вала от обоих торцов мономотора к передней (+0.90) и задней (-0.90) осям;
    - 2 конических редуктора с разъёмными крышками картера (скрываются в `16_gearbox_cutaway.jpg`!),
      ведущими коническими шестернями (14 зуб.), ведомыми коронными шестернями (30 зуб.),
      полым валом `Hohlwelle`, резинокордной муфтой привода колеса и реактивной тягой к раме!
    """
    pinion_pivs = []
    crown_pivs = []

    for y_sign, etag in ((1.0, "F"), (-1.0, "R")):
        y_axle = y_sign * S.BOGIE_HALF_WB   # ±0.900 м
        y_mot_end = y_sign * (S.MOTOR_LEN * 0.5 + 0.08)  # ±0.460 м

        # 1. ЭЛАСТИЧНАЯ ЗУБЧАТАЯ МУФТА И КОРОТКИЙ КАРДАННЫЙ ВАЛ ОТ МОТОРА К РЕДУКТОРУ
        piv_pin = make_empty(f"Piv_{tag}_{etag}_Pinion", (0.0, y_axle - y_sign * 0.165, 0.0),
                             col=col, parent=bogie_piv, size=0.08)
        pinion_pivs.append((y_sign, piv_pin))

        # Соединительный карданный вал с эластичной муфтой между мотором и редуктором
        y_card_len = abs((y_axle - y_sign * 0.165) - y_mot_end)
        make_cylinder(
            f"{tag}_{etag}_CardanShaft", radius=0.036, depth=y_card_len + 0.08, segments=20, axis="Y",
            location=(0.0, -y_sign * (y_card_len * 0.5), 0.0),
            mat_name="machined_steel", col=col, parent=piv_pin
        )
        # Эластичная резино-стальная муфта (Gummigelenkscheibe) на стыке с валом электродвигателя
        make_cylinder(
            f"{tag}_{etag}_FlexCoupling", radius=0.095, depth=0.065, segments=20, axis="Y",
            location=(0.0, -y_sign * y_card_len, 0.0), bevel=0.008,
            mat_name="rubber_black", col=col, parent=piv_pin
        )
        for k in range(6):
            ka = 2.0 * math.pi * k / 6
            make_cylinder(
                f"{tag}_{etag}_CoupBolt_{k}", radius=0.011, depth=0.082, segments=8, axis="Y",
                location=(0.068 * math.cos(ka), -y_sign * y_card_len, 0.068 * math.sin(ka)),
                mat_name="gear_brass", col=col, parent=piv_pin
            )

        # 2. РАЗЪЁМНЫЙ ЛИТОЙ КАРТЕР КОНИЧЕСКОГО РЕДУКТОРА (верхние/наружные половины скрываются в разрезе!)
        # Нижний картер-поддон остаётся в разрезе, верхний кожух — снимается!
        make_box(f"{tag}_{etag}_UpperCase", (0.34, 0.44, 0.22),
                 (0.02, y_axle - y_sign * 0.02, 0.11), bevel=0.018,
                 mat_name="cast_aluminum", col=col, parent=bogie_piv)
        make_box(f"{tag}_{etag}_LowerCase", (0.34, 0.42, 0.17),
                 (0.02, y_axle - y_sign * 0.02, -0.105), bevel=0.016,
                 mat_name="cast_iron", col=col, parent=bogie_piv)
        # Фланец входного подшипникового узла
        make_cylinder(f"{tag}_{etag}_InputCollar", radius=0.092, depth=0.11, segments=22, axis="Y",
                      location=(0.0, y_axle - y_sign * 0.23, 0.0), bevel=0.006,
                      mat_name="cast_aluminum", col=col, parent=bogie_piv)
        # Реактивная тяга редуктора к концевой поперечине рамы тележки (гасит крутящий момент -> 0 floating!)
        make_strut(f"{tag}_{etag}_TorqueArm", (0.02, y_axle, 0.09), (0.02, y_sign * 1.22, 0.125),
                   radius=0.026, segments=12, mat_name="chassis_black", col=col, parent=bogie_piv, extend=0.02)

        # 3. ВНУТРЕННИЕ КОНИЧЕСКИЕ ШЕСТЕРНИ И ПОЛЫЙ ВАЛ (HOHLWELLENANTRIEB!)
        if detailed_cutaway:
            # Ведущая коническая шестерня (малая, 14 зубьев) на конце карданного вала!
            make_bevel_gear(
                f"{tag}_{etag}_PinionBevelGear", teeth=14, r_outer=0.088, r_inner=0.056,
                height=0.062, bore=0.032, axis="Y",
                location=(0.0, y_sign * 0.025, 0.0),
                rotation=(0.0, 0.0, 0.0 if y_sign > 0 else math.pi),
                mat_name="gear_brass", col=col, parent=piv_pin
            )
            # Конический роликоподшипник ведущего вала
            make_hollow_cylinder(f"{tag}_{etag}_PinionBearing", r_outer=0.072, r_inner=0.040,
                                 depth=0.042, segments=22, axis="Y",
                                 location=(0.0, -y_sign * 0.055, 0.0),
                                 mat_name="chrome", col=col, parent=piv_pin)

            # Пивот полого вала (Hohlwelle) и ведомого коронного конического колеса на оси (вращается с осью!)
            piv_cr = make_empty(f"Piv_{tag}_{etag}_Crown", (0.0, y_axle, 0.0),
                                col=col, parent=bogie_piv, size=0.08)
            crown_pivs.append(piv_cr)

            # Большое ведомое коническое колесо (30 зубьев, Ø0.33 м!), в зацеплении с ведущей шестернёй!
            make_bevel_gear(
                f"{tag}_{etag}_CrownBevelGear", teeth=30, r_outer=0.165, r_inner=0.102,
                height=0.056, bore=0.078, axis="X",
                location=(0.088, 0.0, 0.0),
                rotation=(0.0, 0.0, math.pi),
                mat_name="machined_steel", col=col, parent=piv_cr
            )
            # Полый вал (Hohlwelle), концентрично охватывающий колесную ось с зазором!
            make_hollow_cylinder(
                f"{tag}_{etag}_HollowShaft", r_outer=0.084, r_inner=0.068, depth=0.76,
                segments=28, axis="X", location=(0.24, 0.0, 0.0),
                mat_name="machined_steel", col=col, parent=piv_cr
            )
            # 2 массивных роликовых подшипника полого вала внутри картера
            for px in (-0.06, 0.14):
                make_hollow_cylinder(f"{tag}_{etag}_CrownBearing_{px:+.2f}", r_outer=0.118, r_inner=0.084,
                                     depth=0.036, segments=24, axis="X", location=(px, 0.0, 0.0),
                                     mat_name="chrome", col=col, parent=piv_cr)

            # Резино-металлическая эластичная муфта полого вала (Gummigelenk-Kupplung, X = +0.62 -> колесо!)
            make_cylinder(f"{tag}_{etag}_HollowFlange", radius=0.175, depth=0.034, segments=24, axis="X",
                          location=(0.61, 0.0, 0.0), bevel=0.005,
                          mat_name="cast_iron", col=col, parent=piv_cr)
            for k in range(6):
                ka = 2.0 * math.pi * k / 6
                make_cylinder(f"{tag}_{etag}_ElastPin_{k}", radius=0.026, depth=0.125, segments=14, axis="X",
                              location=(0.66, 0.132 * math.cos(ka), 0.132 * math.sin(ka)),
                              bevel=0.004, mat_name="rubber_black", col=col, parent=piv_cr)
            # Приводной тормозной диск редуктора на противоположной стороне полого вала (X = -0.22)
            make_cylinder(f"{tag}_{etag}_GbxBrakeDisc", radius=0.195, depth=0.034, segments=28, axis="X",
                          location=(-0.22, 0.0, 0.0), bevel=0.003,
                          mat_name="brake_rotor", col=col, parent=piv_cr)
            make_box(f"{tag}_{etag}_GbxBrakeCaliper", (0.095, 0.12, 0.13),
                     (-0.22, y_axle + y_sign * 0.16, 0.05), bevel=0.007,
                     mat_name="brake_caliper_red", col=col, parent=bogie_piv)

    # 4. УЧЕБНЫЙ РАЗРЕЗ ЭЛЕКТРОМАГНИТНОГО РЕЛЬСОВОГО ТОРМОЗА в этой же коллекции для `16_gearbox_cutaway.jpg`!
    # На правой стороне моторной тележки 1 (X = +0.76) строим внутреннюю медную обмотку электромагнита внутри жёлтого корпуса!
    if detailed_cutaway:
        x_rb = S.X_WHEEL_CTR
        make_box(f"{tag}_RailBrakeCore", (0.068, 0.88, 0.072),
                 (x_rb, 0.0, -0.215), bevel=0.006, mat_name="stator_laminations", col=col, parent=bogie_piv)
        make_box(f"{tag}_RailBrakeCopperCoil", (0.098, 0.82, 0.098),
                 (x_rb, 0.0, -0.215), bevel=0.010, mat_name="copper_winding", col=col, parent=bogie_piv)
        # Полюсные башмаки и подвес-пружины (дублируются с рамой, чтобы в изоляции коллекции 09 рельсовый тормоз тоже был виден целиком!)
        for ps in (-0.036, 0.036):
            make_box(f"{tag}_RBCutShoe_{ps:+.2f}", (0.034, 1.00, 0.054),
                     (x_rb + ps, 0.0, -0.295), bevel=0.004, mat_name="machined_steel", col=col, parent=bogie_piv)
        for dy, dt in ((-0.34, "R"), (0.34, "F")):
            make_coil_spring(f"{tag}_RBCutSpring_{dt}", radius=0.030, wire_radius=0.007,
                             height=0.25, turns=6.0, location=(x_rb, dy, -0.04),
                             mat_name="rail_brake_yellow", col=col, parent=bogie_piv)
            make_cylinder(f"{tag}_RBCutRod_{dt}", radius=0.014, depth=0.31, segments=10, axis="Z",
                          location=(x_rb, dy, -0.03), mat_name="machined_steel", col=col, parent=bogie_piv)
            make_strut(f"{tag}_RBCutTie_{dt}", (x_rb, dy, -0.18), (0.28, dy * 2.5, 0.0),
                       radius=0.014, segments=8, mat_name="chassis_black", col=col, parent=bogie_piv)
        # Верхняя направляющая планка подвеса рельсового тормоза (держит пружины сверху и в разрезе!)
        make_box(f"{tag}_RBCutTopBar", (0.10, 0.80, 0.042),
                 (x_rb, 0.0, 0.105), bevel=0.005, mat_name="bogie_grey", col=col, parent=bogie_piv)

    return pinion_pivs, crown_pivs


def build_bogie_gearboxes(bogie_pivs):
    """Строит карданно-конические редукторы DUEWAG Hohlwellenantrieb на моторных тележках 1 и 4."""
    col_gbx = get_or_create_collection("09_Gearbox_Hohlwellenantrieb")
    pin_a, cr_a = _build_hohlwellen_drive("GbxA", col_gbx, bogie_pivs["Bogie_1"], detailed_cutaway=True)
    pin_b, cr_b = _build_hohlwellen_drive("GbxB", col_gbx, bogie_pivs["Bogie_4"], detailed_cutaway=False)
    return {"pinions": pin_a + pin_b, "crowns": cr_a + cr_b}
