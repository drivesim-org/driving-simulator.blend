# -*- coding: utf-8 -*-
"""
Поворотная крановая установка (Superstructure) 50-тонного автокрана (`generic_mobile_crane`):
- зубчатое опорно-поворотное устройство (ОПУ / Slewing Ring) с 64 зубьями и гидромотором поворота;
- силовая станина поворотной платформы, правый гидроотсек, поручни и лесенка;
- наборный стальной противовес (6 массивных плит со стяжками и красно-белой маркировкой);
- грузовая тросовая лебёдка с многовитковым стальным канатом, редуктором и гидромотором;
- верхняя кабина крановщика (слева от стрелы, ПОЛНОСТЬЮ БЕЗ СТЁКОЛ!), со сдвижной дверью,
  креслом крановщика, 2 подлокотниками с джойстиками и дисплеем LIC/LMI ('50t · RADIUS 6.5m');
- 3-секционная телескопическая коробчатая стрела (белая корневая с деколями DriveSim Heavy 50t +
  графитовая 2-я секция + кобальтово-синяя 3-я секция + оголовок с 4 шкивами и A2B-ограничителем);
- математически точный наклонный гидроцилиндр подъёма стрелы (0°..48° без зазоров);
- 4-кратный стальной канатный полиспаст и тяжёлый стальной крюкоблок 50 т с красно-белой обоймой
  и кованым крюком с предохранительной защёлкой.
"""

import math
import bpy
import bmesh
from mathutils import Vector

import specs as S
from geom_utils import (
    get_or_create_collection, make_empty, make_box, make_prism_x, make_prism_y,
    make_cylinder, make_hollow_cylinder, make_beam, make_rod,
    make_tube_along_points, make_helical_gear, make_uv_plate, make_3d_text,
    create_mesh_object, assign_box_uv,
)


def _octa_boom_profile(hw, hh, ch_bot=0.11, ch_top=0.045):
    """Овоидно-восьмиугольный профиль высокопрочной крановой стрелы (x, z) в локальной СК."""
    return [
        (-hw + ch_bot, -hh),
        (+hw - ch_bot, -hh),
        (+hw,          -hh + ch_bot),
        (+hw,          +hh - ch_top),
        (+hw - ch_top, +hh),
        (-hw + ch_top, +hh),
        (-hw,          +hh - ch_top),
        (-hw,          -hh + ch_bot),
    ]


def _build_slewing_ring(col, root, turret_piv):
    """Зубчатый опорно-поворотный круг (ОПУ) между рамой шасси и поворотной платформой."""
    yc = S.Y_SLEW_CENTER
    z_mid = 0.5 * (S.Z_SLEW_BOT + S.Z_SLEW_TOP)
    h_slew = S.Z_SLEW_TOP - S.Z_SLEW_BOT

    # Нижняя неподвижная обойма ОПУ с 64-зубым внешним зубчатым венцом (на раме шасси!)
    make_helical_gear("SlewRing_OuterGear", teeth=64, pitch_radius=S.SLEW_RING_R, width=0.11,
                      bore_radius=S.SLEW_RING_R - 0.14, helix_deg=0.0, axis="Z",
                      location=(0.0, yc, z_mid - 0.015), mat_name="forged_steel", col=col, parent=root, slices=1)
    make_hollow_cylinder("SlewRing_LowerRace", r_outer=S.SLEW_RING_R - 0.04, r_inner=S.SLEW_RING_R - 0.16,
                         depth=h_slew, segments=48, location=(0.0, yc, z_mid),
                         mat_name="chassis_graphite", col=col, parent=root)
    # 24 высокопрочных болта крепления ОПУ по кругу
    for k in range(24):
        a = 2.0 * math.pi * k / 24.0
        r_b = S.SLEW_RING_R - 0.095
        make_cylinder(f"SlewRing_Bolt_{k}", radius=0.014, depth=0.04, segments=6,
                      location=(r_b * math.cos(a), yc + r_b * math.sin(a), S.Z_SLEW_BOT + 0.015),
                      mat_name="machined_steel", col=col, parent=root)

    # Верхняя вращающаяся обойма ОПУ (на turret_piv, z_loc = 0..0.16)
    make_cylinder("Turret_SlewTopFlange", radius=S.SLEW_RING_R - 0.01, depth=0.16, segments=48,
                  location=(0.0, 0.0, 0.07), bevel=0.012, mat_name="chassis_graphite", col=col, parent=turret_piv)
    # Вертикальный гидромотор-редуктор механизма поворота башни + приводная шестерня в зацеплении с ОПУ!
    make_cylinder("Turret_SlewDriveMotor", radius=0.14, depth=0.46, segments=22,
                  location=(+0.68, +0.58, 0.24), bevel=0.010, mat_name="pump_blue_housing", col=col, parent=turret_piv)
    make_helical_gear("Turret_SlewDrivePinion", teeth=14, pitch_radius=0.125, width=0.12,
                      bore_radius=0.04, helix_deg=0.0, axis="Z",
                      location=(+0.68, +0.58, -0.125), mat_name="machined_steel", col=col, parent=turret_piv, slices=1)


def _build_turret_frame_counterweight_winch(col, turret_piv):
    """Силовая рама поворотной платформы, правый гидроотсек, 6 плит противовеса и грузовая лебёдка."""
    zd = S.TURRET_DECK_Z_LOC    # 0.160 (Z_world = 1.820)
    bp_x, bp_y, bp_z = S.BOOM_PIVOT_LOC  # (0, -1.625, 1.480)

    # 1. Центральная силовая станина поворотной платформы (два мощных боковых листа-щёки + дно)
    make_box("Turret_BaseDeck", (1.88, 3.85, 0.16),
             location=(0.0, -0.78, zd), bevel=0.012, mat_name="chassis_graphite", col=col, parent=turret_piv)
    # Профилированные силовые щёки-стойки корневого шарнира стрелы (X = ±0.39 м; позади шарнира
    # опускаются ниже, открывая обзор на грузовую тросовую лебёдку с многовитковым канатом!)
    cheek_prof = [
        (+0.95, zd + 0.04),
        (+0.95, zd + 0.52),
        (-0.85, bp_z + 0.22),
        (-1.82, bp_z + 0.22),
        (-1.95, zd + 0.78),
        (-2.55, zd + 0.56),
        (-2.65, zd + 0.04),
    ]
    for side, sname in ((-1, "L"), (+1, "R")):
        make_prism_x(f"Turret_MainCheek_{sname}", cheek_prof, width_x=0.11, x_center=side * 0.39, bevel=0.012,
                     mat_name="paint_white", col=col, parent=turret_piv)
        # Кобальтово-синий силовой поясок по нижней части щёк
        make_box(f"Turret_CheekBlueSkirt_{sname}", (0.125, 3.45, 0.24),
                 location=(side * 0.39, -0.82, zd + 0.14), bevel=0.008,
                 mat_name="paint_cobalt_blue", col=col, parent=turret_piv)

    # Массивный хромированный палец корневого шарнира стрелы + подшипниковые фланцы!
    make_cylinder("Turret_BoomPivotPin", radius=0.072, depth=1.02, segments=24, axis="X",
                  location=(0.0, bp_y, bp_z), bevel=0.008, mat_name="chrome", col=col, parent=turret_piv)
    for side, sname in ((-1, "L"), (+1, "R")):
        make_cylinder(f"Turret_BoomPivotBoss_{sname}", radius=0.145, depth=0.16, segments=24, axis="X",
                      location=(side * 0.42, bp_y, bp_z), bevel=0.010, mat_name="paint_cobalt_blue", col=col, parent=turret_piv)

    # Поперечина крепления нижней проушины гидроцилиндра подъёма стрелы (LUFF_BOT_LOC = (0, +0.25, 0.38)!)
    lbx, lby, lbz = S.LUFF_BOT_LOC
    make_box("Turret_LuffCrossbeam", (0.86, 0.36, 0.26),
             location=(0.0, lby, lbz - 0.12), bevel=0.010, mat_name="chassis_graphite", col=col, parent=turret_piv)
    for side, sname in ((-1, "L"), (+1, "R")):
        make_box(f"Turret_LuffEar_{sname}", (0.065, 0.26, 0.28),
                 location=(side * 0.155, lby, lbz), bevel=0.008, mat_name="paint_cobalt_blue", col=col, parent=turret_piv)
    make_cylinder("Turret_LuffLowerPin", radius=0.052, depth=0.40, segments=20, axis="X",
                  location=(0.0, lby, lbz), bevel=0.006, mat_name="chrome", col=col, parent=turret_piv)

    # 2. Правый кожух гидравлического и машинного отсека поворотной башни (X in [+0.44, +1.23], y in [-1.85, +0.96])
    make_box("Turret_RightMachineryHouse", (0.80, 2.78, 1.18),
             location=(+0.83, -0.44, zd + 0.64), bevel=0.022, mat_name="paint_white", col=col, parent=turret_piv)
    make_box("Turret_RightHouse_BlueSkirt", (0.82, 2.80, 0.24),
             location=(+0.83, -0.44, zd + 0.18), bevel=0.012, mat_name="paint_cobalt_blue", col=col, parent=turret_piv)
    # Вентиляционные жалюзи маслоохладителя и сервисные створки на правом борту башни
    for vy in (-1.25, -0.45, +0.35):
        make_box(f"Turret_RightLouvre_{vy:+.2f}", (0.032, 0.56, 0.42),
                 location=(+1.23, vy, zd + 0.78), bevel=0.006, mat_name="grille_black_mesh", col=col, parent=turret_piv)
        for kz in range(5):
            make_box(f"Turret_LouvreSlat_{vy:+.2f}_{kz}", (0.042, 0.52, 0.022),
                     location=(+1.235, vy, zd + 0.63 + kz * 0.072), rotation=(0.0, 0.4, 0.0),
                     mat_name="graphite_panel", col=col, parent=turret_piv)
    # Фирменный логотип DriveSim Heavy 50t на правом борту башни (чисто над жалюзи без наложения!)
    make_uv_plate("Turret_RightDecal_50t", width=1.34, height=0.23, thickness=0.008,
                  facing="+X", location=(+1.236, -0.44, zd + 1.10),
                  mat_name="decal_turret_50t", col=col, parent=turret_piv)
    # Верхняя рабочая площадка с рифлёным листом и поручнями безопасности на правом отсеке!
    make_box("Turret_RightCatwalk", (0.76, 2.66, 0.032),
             location=(+0.83, -0.44, zd + 1.24), bevel=0.004,
             mat_name="deck_checker_alu", col=col, parent=turret_piv, uv_box_scale=1.8)
    for py in (-1.65, -0.85, +0.05, +0.85):
        make_rod(f"Turret_RightRailPost_{py:+.2f}", (+1.18, py, zd + 1.24), (+1.18, py, zd + 1.54),
                 radius=0.013, segments=10, mat_name="chassis_graphite", col=col, parent=turret_piv)
    make_rod("Turret_RightRailTop", (+1.18, -1.67, zd + 1.54), (+1.18, +0.87, zd + 1.54),
             radius=0.015, segments=12, mat_name="chassis_graphite", col=col, parent=turret_piv)

    # 3. ГРУЗОВАЯ ТРОСОВАЯ ЛЕБЁДКА (Main Hoist Winch) в открытой нише хвоста башни (y_loc = -2.06, z_loc = 1.12)
    yw, zw = -2.06, 1.12
    # Стальные фланцы-реборды барабана лебёдки (кобальтово-синие!)
    for sx in (-0.30, +0.30):
        make_cylinder(f"Winch_Flange_{sx:+.2f}", radius=0.33, depth=0.038, segments=32, axis="X",
                      location=(sx, yw, zw), bevel=0.006, mat_name="paint_cobalt_blue", col=col, parent=turret_piv)
    # Сердечник барабана + силовой вал в щёки башни + 22 рельефных витка стального грузового каната!
    make_cylinder("Winch_DrumCore", radius=0.22, depth=0.58, segments=28, axis="X",
                  location=(0.0, yw, zw), mat_name="chassis_graphite", col=col, parent=turret_piv)
    make_cylinder("Winch_MainAxle", radius=0.058, depth=0.90, segments=20, axis="X",
                  location=(0.0, yw, zw), mat_name="machined_steel", col=col, parent=turret_piv)
    for wi in range(22):
        wx = -0.252 + wi * 0.024
        make_hollow_cylinder(f"Winch_RopeCoil_{wi}", r_outer=0.268, r_inner=0.215, depth=0.021, segments=28,
                             axis="X", location=(wx, yw, zw), mat_name="wire_rope_steel", col=col, parent=turret_piv)
    # Прижимной натяжной ролик каната за барабаном
    make_cylinder("Winch_PressRoller", radius=0.042, depth=0.60, segments=18, axis="X",
                  location=(0.0, yw - 0.30, zw + 0.08), mat_name="machined_steel", col=col, parent=turret_piv)
    for sx in (-0.32, +0.32):
        make_beam(f"Winch_RollerArm_{sx:+.2f}", (sx, yw, zw), (sx, yw - 0.30, zw + 0.08),
                  width=0.04, height=0.05, mat_name="chassis_graphite", col=col, parent=turret_piv)
    # Мощный аксиально-поршневой гидромотор и планетарный редуктор привода лебёдки (справа от барабана!)
    make_cylinder("Winch_HydMotor", radius=0.145, depth=0.32, segments=22, axis="X",
                  location=(+0.48, yw, zw), bevel=0.010, mat_name="pump_blue_housing", col=col, parent=turret_piv)
    make_cylinder("Winch_BrakeHousing", radius=0.165, depth=0.14, segments=22, axis="X",
                  location=(-0.40, yw, zw), bevel=0.008, mat_name="cast_iron_block", col=col, parent=turret_piv)
    # 2 толстых гидравлических рукава РВД к мотору лебёдки
    for dy_h in (-0.06, +0.06):
        make_tube_along_points(
            f"Winch_HydHose_{dy_h:+.2f}",
            [(+0.58, yw + dy_h, zw + 0.06), (+0.78, yw + dy_h + 0.12, zw - 0.14), (+0.80, -1.35, zd + 0.45)],
            radius=0.020, segments=10, samples=16, mat_name="hydraulic_hose", col=col, parent=turret_piv
        )

    # 4. НАБОРНЫЙ СТАЛЬНОЙ ПРОТИВОВЕС (Counterweight Slabs — 10.5 т, 6 плит со стяжками и маркировкой!)
    ycw = -2.62
    # Нижний несущий поддон-кронштейн противовеса (прочно приварен к раме башни!)
    make_box("Counterweight_CarrierTray", (2.44, 0.86, 0.14),
             location=(0.0, ycw, zd + 0.08), bevel=0.012, mat_name="chassis_graphite", col=col, parent=turret_piv)
    # 2 силовых подкоса от рамы башни к поддону противовеса
    for sx in (-0.42, +0.42):
        make_beam(f"Counterweight_SupportRail_{sx:+.2f}", (sx, -1.65, zd + 0.06), (sx, ycw - 0.25, zd + 0.08),
                  width=0.16, height=0.18, mat_name="chassis_graphite", col=col, parent=turret_piv)

    # 6 наборных массивных стальных плит противовеса (с характерным ступенчатым рельефом!)
    for pi in range(6):
        zp = zd + 0.22 + pi * 0.165
        w_slab = 2.44 if pi < 4 else 2.24
        d_slab = 0.78 if pi < 3 else 0.72
        m_slab = "counterweight_steel" if pi % 2 == 0 else "graphite_panel"
        make_box(f"Counterweight_Slab_{pi+1}", (w_slab, d_slab, 0.145),
                 location=(0.0, ycw, zp), bevel=0.012, mat_name=m_slab, col=col, parent=turret_piv)
    # Боковые «крылья» противовеса (дополнительные вертикальные навесные блоки слева и справа, белые + кобальт!)
    for side, sname in ((-1, "L"), (+1, "R")):
        make_box(f"Counterweight_Wing_{sname}", (0.34, 0.92, 1.06),
                 location=(side * 1.08, ycw + 0.08, zd + 0.68), bevel=0.018,
                 mat_name="paint_white", col=col, parent=turret_piv)
        make_box(f"Counterweight_WingStripe_{sname}", (0.355, 0.93, 0.20),
                 location=(side * 1.08, ycw + 0.08, zd + 0.34), bevel=0.008,
                 mat_name="paint_cobalt_blue", col=col, parent=turret_piv)
        # Красно-белая предупредительная штриховка на задних углах противовесов!
        make_uv_plate(f"Counterweight_HazardRear_{sname}", width=0.34, height=0.92, thickness=0.010,
                      facing="-Y", location=(side * 1.08, ycw - 0.385, zd + 0.68),
                      mat_name="hazard_red_white", col=col, parent=turret_piv)
        make_uv_plate(f"Counterweight_HazardSide_{sname}", width=0.30, height=0.92, thickness=0.010,
                      facing="-X" if side < 0 else "+X", location=(side * 1.255, ycw - 0.20, zd + 0.68),
                      mat_name="hazard_red_white", col=col, parent=turret_piv)
        # Вертикальная стяжная шпилька-гидроцилиндр балластировки
        make_cylinder(f"Counterweight_TieRod_{sname}", radius=0.032, depth=1.18, segments=16,
                      location=(side * 0.72, ycw, zd + 0.68), mat_name="machined_steel", col=col, parent=turret_piv)
        make_cylinder(f"Counterweight_LiftLug_{sname}", radius=0.068, depth=0.04, segments=16, axis="Y",
                      location=(side * 0.72, ycw, zd + 1.28), mat_name="paint_safety_red", col=col, parent=turret_piv)
        # Задние оранжевые проблесковые маячки на крыльях противовеса!
        make_cylinder(f"Turret_RearBeaconStem_{sname}", radius=0.020, depth=0.09, segments=14,
                      location=(side * 1.12, ycw - 0.26, zd + 1.25), mat_name="trim_black_matte", col=col, parent=turret_piv)
        make_cylinder(f"Turret_RearBeaconDome_{sname}", radius=0.062, r_top=0.052, depth=0.135, segments=22,
                      location=(side * 1.12, ycw - 0.26, zd + 1.35), bevel=0.012, mat_name="beacon_amber", col=col, parent=turret_piv)

    # Центральная белая тыльная панель противовеса с крупным шильдиком DriveSim Heavy 50t!
    make_box("Counterweight_RearPanel", (1.68, 0.08, 0.86),
             location=(0.0, ycw - 0.39, zd + 0.66), bevel=0.012, mat_name="paint_white", col=col, parent=turret_piv)
    make_uv_plate("Counterweight_RearDecal", width=1.48, height=0.34, thickness=0.010,
                  facing="-Y", location=(0.0, ycw - 0.435, zd + 0.72),
                  mat_name="decal_turret_50t", col=col, parent=turret_piv)
    # Объёмная 3D-надпись "50t" под панелью (лицом назад -Y, читается прямо слева направо!)
    make_3d_text("Counterweight_3D_50t", "50t", size=0.22, extrude=0.012,
                 location=(0.0, ycw - 0.445, zd + 0.38),
                 rotation=(math.pi * 0.5, 0.0, 0.0), mat_name="paint_cobalt_blue", col=col, parent=turret_piv)


def _build_operator_upper_cab(col, turret_piv):
    """
    Верхняя кабина крановщика (слева от стрелы: X in [-1.245, -0.445], полностью БЕЗ СТЁКОЛ!):
    - сдвижная левая дверь на рельсе (`UpperCab_Door_Pivot`, управляется `open_door_FL`!);
    - панорамный наклонный передний и верхний обзорный проём с защитной решёткой FOPS;
    - кресло крановщика, 2 подлокотника с джойстиками управления стрелой/лебёдкой,
    - цветной дисплей ограничителя грузоподъёмности LIC/LMI ('50t · RADIUS 6.5m'), педали, рабочие фары.
    """
    x0, x1 = S.UCAB_X_MIN, S.UCAB_X_MAX   # -1.245 .. -0.445 (ширина 0.80 м!)
    xc = 0.5 * (x0 + x1)                  # -0.845
    wc = x1 - x0                          # 0.800
    yf = S.UCAB_Y_FRONT_LOC               # +1.320
    yr = S.UCAB_Y_REAR_LOC                # -0.460 (длина 1.78 м!)
    ym = 0.5 * (yf + yr)                  # +0.430
    zb = S.UCAB_Z_BOT_LOC                 # 0.180 (Z_world = 1.840)
    zt = S.UCAB_Z_TOP_LOC                 # 1.840 (Z_world = 3.500)
    z_fl = zb + 0.12                      # 0.300
    z_blt = zb + 0.72                     # 0.900

    # Силовая консольная рама-основание кабины крановщика (приварена к левой щеке башни!)
    make_box("UpperCab_SubframeMount", (0.92, 1.56, 0.14),
             location=(xc + 0.06, ym - 0.08, zb + 0.04), bevel=0.010,
             mat_name="chassis_graphite", col=col, parent=turret_piv)
    make_box("UpperCab_Floor", (wc, yf - yr, 0.10),
             location=(xc, ym, z_fl - 0.05), bevel=0.008,
             mat_name="chassis_graphite", col=col, parent=turret_piv)
    make_box("UpperCab_FloorMat", (wc - 0.10, yf - yr - 0.14, 0.02),
             location=(xc, ym, z_fl + 0.01), bevel=0.004,
             mat_name="floor_rubber_mat", col=col, parent=turret_piv, uv_box_scale=2.0)

    # Передняя нижняя панель (под панорамным передним проёмом БЕЗ стекла!)
    make_box("UpperCab_FrontLower", (wc, 0.10, z_blt - z_fl + 0.10),
             location=(xc, yf - 0.05, 0.5 * (z_fl + z_blt)), bevel=0.012,
             mat_name="paint_white", col=col, parent=turret_piv)
    make_box("UpperCab_FrontLowerStripe", (wc + 0.01, 0.11, 0.18),
             location=(xc, yf - 0.05, z_fl + 0.16), bevel=0.006,
             mat_name="paint_cobalt_blue", col=col, parent=turret_piv)

    # Задняя стенка верхней кабины (сплошная нижняя + каркас с задним проёмом БЕЗ стекла)
    make_box("UpperCab_RearWallLower", (wc, 0.10, z_blt - z_fl + 0.18),
             location=(xc, yr + 0.05, 0.5 * (z_fl + z_blt) + 0.04), bevel=0.012,
             mat_name="paint_white", col=col, parent=turret_piv)
    make_box("UpperCab_RearWallTop", (wc, 0.10, 0.18),
             location=(xc, yr + 0.05, zt - 0.09), bevel=0.010,
             mat_name="paint_white", col=col, parent=turret_piv)

    # Правая стенка (со стороны стрелы — X = x1): сплошная нижняя + открытый оконный проём вверх!
    make_box("UpperCab_RightLower", (0.065, yf - yr, z_blt - z_fl + 0.12),
             location=(x1 - 0.032, ym, 0.5 * (z_fl + z_blt) + 0.02), bevel=0.008,
             mat_name="paint_white", col=col, parent=turret_piv)

    # Каркасные стойки верхней кабины (передние наклонные стойки A, задние стойки B, верхние продольные рейки!)
    # У верхней кабины крановщика передняя часть лобового проёма наклонена назад для обзора стрелы вверху!
    for sx_pos, stag in ((x0 + 0.036, "L"), (x1 - 0.036, "R")):
        # Наклонная передняя стойка A (от yf до yf - 0.34 наверху!)
        make_beam(f"UpperCab_PillarA_{stag}", (sx_pos, yf - 0.05, z_blt - 0.04),
                  (sx_pos, yf - 0.34, zt - 0.04), width=0.062, height=0.072, bevel=0.008,
                  mat_name="paint_white", col=col, parent=turret_piv)
        # Задняя угловая стойка B
        make_box(f"UpperCab_PillarB_{stag}", (0.072, 0.12, zt - z_fl),
                 location=(sx_pos, yr + 0.06, 0.5 * (z_fl + zt)), bevel=0.008,
                 mat_name="paint_white", col=col, parent=turret_piv)
        # Верхняя продольная балка крыши
        make_box(f"UpperCab_RoofRail_{stag}", (0.072, (yf - 0.34) - yr, 0.09),
                 location=(sx_pos, 0.5 * (yr + yf - 0.34), zt - 0.045), bevel=0.008,
                 mat_name="paint_cobalt_blue", col=col, parent=turret_piv)

    # Крыша верхней кабины: задняя глухая часть (кобальтово-синяя) + передний ПАНОРАМНЫЙ ПРОЁМ с защитной решёткой FOPS!
    make_box("UpperCab_RoofRearPanel", (wc, 0.72, 0.085),
             location=(xc, yr + 0.36, zt - 0.042), bevel=0.010,
             mat_name="paint_cobalt_blue", col=col, parent=turret_piv)
    make_box("UpperCab_RoofFrontHeader", (wc, 0.09, 0.085),
             location=(xc, yf - 0.34, zt - 0.042), bevel=0.008,
             mat_name="paint_cobalt_blue", col=col, parent=turret_piv)
    # Защитная решётка крыши FOPS над панорамным верхним проёмом (5 прочных прутков — чисто без стекла!)
    for fi in range(5):
        fy = yr + 0.78 + fi * 0.125
        make_rod(f"UpperCab_FOPS_Bar_{fi}", (x0 + 0.04, fy, zt - 0.02),
                 (x1 - 0.04, fy, zt - 0.02), radius=0.010, segments=10,
                 mat_name="chassis_graphite", col=col, parent=turret_piv)

    # 2 яркие рабочие светодиодные фары на переднем козырьке верхней кабины + стеклоочиститель
    for flx in (x0 + 0.14, x1 - 0.14):
        make_box(f"UpperCab_WorkLightCase_{flx:.2f}", (0.12, 0.08, 0.08),
                 location=(flx, yf - 0.28, zt - 0.02), bevel=0.008, mat_name="trim_black_matte", col=col, parent=turret_piv)
        make_box(f"UpperCab_WorkLightLens_{flx:.2f}", (0.095, 0.018, 0.058),
                 location=(flx, yf - 0.238, zt - 0.02), bevel=0.003, mat_name="worklight_lens", col=col, parent=turret_piv)

    # Левая наружная рельсовая направляющая и ступенька-подножка у входа в верхнюю кабину!
    make_box("UpperCab_DoorRail_Top", (0.042, 1.56, 0.045),
             location=(x0 - 0.022, ym - 0.22, zt - 0.06), bevel=0.005, mat_name="chassis_graphite", col=col, parent=turret_piv)
    make_box("UpperCab_DoorRail_Bot", (0.042, 1.56, 0.045),
             location=(x0 - 0.022, ym - 0.22, z_fl - 0.02), bevel=0.005, mat_name="chassis_graphite", col=col, parent=turret_piv)
    # Наружный поручень и откидная подножка под дверью верхней кабины
    make_box("UpperCab_SideStep", (0.18, 0.86, 0.036),
             location=(x0 - 0.09, ym + 0.10, zb + 0.02), bevel=0.005,
             mat_name="step_checker_dark", col=col, parent=turret_piv, uv_box_scale=2.0)
    make_rod("UpperCab_EntryGrab", (x0 - 0.05, yf - 0.12, z_fl + 0.15),
             (x0 - 0.05, yf - 0.24, z_blt + 0.45), radius=0.014, segments=10,
             mat_name="trim_black_matte", col=col, parent=turret_piv)
    for gz, gy in ((z_fl + 0.17, yf - 0.12), (z_blt + 0.43, yf - 0.24)):
        make_rod(f"UpperCab_EntryGrabBrk_{gz:.2f}", (x0 + 0.02, gy, gz), (x0 - 0.05, gy, gz),
                 radius=0.012, segments=8, mat_name="trim_black_matte", col=col, parent=turret_piv)

    # СДВИЖНАЯ ДВЕРЬ ВЕРХНЕЙ КАБИНЫ КРАНОВЩИКА (пивот UpperCab_Door_Pivot, едет назад на -0.68 м по open_door_FL!)
    udoor_piv = make_empty("UpperCab_Door_Pivot", location=(x0 - 0.030, ym + 0.12, 0.5 * (z_fl + zt)),
                           col=col, parent=turret_piv, size=0.10)
    d_len = 0.96
    h_tot = zt - z_fl - 0.06
    z_mid_d = 0.5 * (z_fl + zt)
    # Нижняя глухая панель сдвижной двери (белая + кобальтовая полоса + надпись 50t)
    h_low = z_blt - z_fl
    make_box("UpperCab_Door_LowerPanel", (0.048, d_len, h_low),
             location=(0.0, 0.0, (z_fl + h_low * 0.5) - z_mid_d), bevel=0.008,
             mat_name="paint_white", col=col, parent=udoor_piv)
    make_box("UpperCab_Door_BlueStripe", (0.054, d_len - 0.04, 0.16),
             location=(-0.002, 0.0, (z_fl + 0.16) - z_mid_d), bevel=0.004,
             mat_name="paint_cobalt_blue", col=col, parent=udoor_piv)
    # Рамка оконного проёма сдвижной двери (БЕЗ СТЕКЛА!)
    make_box("UpperCab_Door_FrameF", (0.046, 0.058, h_tot - h_low + 0.06),
             location=(0.0, +d_len * 0.5 - 0.029, (0.5 * (z_blt + zt - 0.04)) - z_mid_d), bevel=0.006,
             mat_name="paint_white", col=col, parent=udoor_piv)
    make_box("UpperCab_Door_FrameR", (0.046, 0.058, h_tot - h_low + 0.06),
             location=(0.0, -d_len * 0.5 + 0.029, (0.5 * (z_blt + zt - 0.04)) - z_mid_d), bevel=0.006,
             mat_name="paint_white", col=col, parent=udoor_piv)
    make_box("UpperCab_Door_FrameTop", (0.046, d_len, 0.062),
             location=(0.0, 0.0, (zt - 0.06) - z_mid_d), bevel=0.006,
             mat_name="paint_white", col=col, parent=udoor_piv)
    # Наружная ручка и верхняя/нижняя роликовые каретки (физический контакт с рельсами!)
    make_box("UpperCab_Door_Handle", (0.032, 0.14, 0.038),
             location=(-0.035, +d_len * 0.34, (z_blt - 0.10) - z_mid_d), bevel=0.005,
             mat_name="trim_black_matte", col=col, parent=udoor_piv)
    for dy_c in (-0.34, +0.34):
        make_box(f"UpperCab_Door_CarriageTop_{dy_c:+.2f}", (0.048, 0.07, 0.055),
                 location=(+0.015, dy_c, (zt - 0.06) - z_mid_d), mat_name="chassis_graphite", col=col, parent=udoor_piv)
        make_box(f"UpperCab_Door_CarriageBot_{dy_c:+.2f}", (0.048, 0.07, 0.055),
                 location=(+0.015, dy_c, (z_fl - 0.01) - z_mid_d), mat_name="chassis_graphite", col=col, parent=udoor_piv)

    # =========================================================================
    # ИНТЕРЬЕР ВЕРХНЕЙ КАБИНЫ КРАНОВЩИКА (11_door_card.jpg и 12_seats_salon.jpg!)
    # =========================================================================
    # 1. Подвесное кресло крановщика (по центру кабины, слегка сдвинуто назад для обзора вверх!)
    sx, sy = xc + 0.02, yr + 0.56
    make_box("CraneSeat_Base", (0.36, 0.38, 0.24), location=(sx, sy, z_fl + 0.12),
             bevel=0.012, mat_name="chassis_graphite", col=col, parent=turret_piv)
    make_box("CraneSeat_Cushion", (0.44, 0.48, 0.12), location=(sx, sy + 0.03, z_fl + 0.29),
             bevel=0.026, mat_name="seat_fabric", col=col, parent=turret_piv, uv_box_scale=1.5)
    make_box("CraneSeat_Backrest", (0.42, 0.12, 0.62),
             location=(sx, sy - 0.22, z_fl + 0.64), rotation=(+0.16, 0.0, 0.0),
             bevel=0.026, mat_name="seat_fabric", col=col, parent=turret_piv, uv_box_scale=1.5)
    make_box("CraneSeat_Headrest", (0.26, 0.09, 0.18),
             location=(sx, sy - 0.27, z_fl + 1.04), rotation=(+0.12, 0.0, 0.0),
             bevel=0.024, mat_name="seat_bolster_dark", col=col, parent=turret_piv)
    for hdx in (-0.07, +0.07):
        make_cylinder(f"CraneSeat_HeadPost_{hdx:+.2f}", radius=0.010, depth=0.22, segments=10,
                      location=(sx + hdx, sy - 0.27, z_fl + 0.91), mat_name="chrome", col=col, parent=turret_piv)

    # 2. ДВЕ КОНСОЛИ-ПОДЛОКОТНИКА С 2 МНОГООСЕВЫМИ ДЖОЙСТИКАМИ УПРАВЛЕНИЯ СТРЕЛОЙ / ЛЕБЁДКОЙ / ПОВОРОТОМ!
    for jside, jname in ((-1, "L_SlewTele"), (+1, "R_BoomWinch")):
        jx = sx + jside * 0.285
        jy = sy + 0.16
        jz = z_fl + 0.56
        # Подлокотник-консоль (прочно соединён с каркасом кресла!)
        make_box(f"CraneJoystick_Console_{jname}", (0.135, 0.52, 0.095),
                 location=(jx, jy, jz), bevel=0.016, mat_name="interior_dash_dark", col=col, parent=turret_piv)
        make_box(f"CraneJoystick_Support_{jname}", (0.06, 0.10, 0.28),
                 location=(jx - jside * 0.03, sy + 0.02, z_fl + 0.42), bevel=0.008,
                 mat_name="chassis_graphite", col=col, parent=turret_piv)
        # Резиновая гофра основания джойстика + хромированный шток + эргономичная рукоятка с кнопками!
        make_cylinder(f"CraneJoystick_Boot_{jname}", radius=0.038, r_top=0.022, depth=0.065, segments=16,
                      location=(jx, jy + 0.16, jz + 0.072), mat_name="rubber_black", col=col, parent=turret_piv)
        make_cylinder(f"CraneJoystick_Shaft_{jname}", radius=0.011, depth=0.12, segments=12,
                      location=(jx, jy + 0.16, jz + 0.13), mat_name="chrome", col=col, parent=turret_piv)
        make_cylinder(f"CraneJoystick_Grip_{jname}", radius=0.024, r_top=0.028, depth=0.125, segments=16,
                      location=(jx, jy + 0.16, jz + 0.22), bevel=0.008, mat_name="trim_black_matte", col=col, parent=turret_piv)
        # Кнопки на вершине джойстика (сигнал / быстрый ход лебёдки)
        make_cylinder(f"CraneJoystick_TopBtn_{jname}", radius=0.012, depth=0.016, segments=12,
                      location=(jx, jy + 0.16, jz + 0.285),
                      mat_name="button_led_blue" if jside > 0 else "button_led_green", col=col, parent=turret_piv)
        # 3 мини-тумблера рядом с джойстиком
        for ti in range(3):
            make_box(f"CraneConsole_Btn_{jname}_{ti}", (0.022, 0.026, 0.018),
                     location=(jx + (ti - 1) * 0.034, jy + 0.04, jz + 0.052), bevel=0.003,
                     mat_name="button_led_green" if ti == 1 else "trim_black_matte", col=col, parent=turret_piv)

    # Аварийная красная кнопка «ГРИБОК STOP» на правой консоли крановщика!
    make_cylinder("CraneCab_EStop_Base", radius=0.026, depth=0.022, segments=16,
                  location=(sx + 0.285, sy + 0.02, z_fl + 0.615), mat_name="chassis_graphite", col=col, parent=turret_piv)
    make_cylinder("CraneCab_EStop_Mushroom", radius=0.024, depth=0.028, segments=16,
                  location=(sx + 0.285, sy + 0.02, z_fl + 0.640), bevel=0.006, mat_name="button_led_red", col=col, parent=turret_piv)

    # 3. СВЕТЯЩИЙСЯ ДИСПЛЕЙ ОГРАНИЧИТЕЛЯ ГРУЗОПОДЪЁМНОСТИ LIC / LMI ("50t · RADIUS 6.5m")!
    # Закреплён на передней приборной консоли справа-впереди от крановщика (идеально виден в 11_door_card.jpg!)
    make_box("CraneCab_FrontDash", (wc - 0.08, 0.34, 0.26),
             location=(xc, yf - 0.24, z_fl + 0.44), bevel=0.016,
             mat_name="interior_dash_dark", col=col, parent=turret_piv)
    make_box("CraneCab_DashLeg", (wc - 0.14, 0.16, 0.36),
             location=(xc, yf - 0.16, z_fl + 0.18), bevel=0.010,
             mat_name="chassis_graphite", col=col, parent=turret_piv)
    # Кронштейн и корпус монитора LIC/LMI (развёрнут к креслу и открытой двери кабины для идеального обзора!)
    lmi_loc = (xc + 0.14, yf - 0.34, z_fl + 0.78)
    lmi_rot = (-0.12, 0.0, -0.42)
    make_rod("CraneCab_LMI_Arm", (xc + 0.16, yf - 0.26, z_fl + 0.54),
             (lmi_loc[0], lmi_loc[1] + 0.04, lmi_loc[2] - 0.04), radius=0.018, segments=12,
             mat_name="chassis_graphite", col=col, parent=turret_piv)
    make_box("CraneCab_LMI_MonitorCase", (0.38, 0.052, 0.29),
             location=lmi_loc, rotation=lmi_rot, bevel=0.012,
             mat_name="trim_black_matte", col=col, parent=turret_piv)
    # Смещаем светящийся экран строго вдоль внешней нормали -Y повернутого корпуса (плотно врезан в корпус!)
    sn, cs = math.sin(lmi_rot[2]), math.cos(lmi_rot[2])
    scr_loc = (lmi_loc[0] + sn * 0.025, lmi_loc[1] - cs * 0.025, lmi_loc[2])
    make_uv_plate("CraneCab_LMI_Screen", width=0.35, height=0.26, thickness=0.008,
                  facing="-Y", location=scr_loc, rotation=lmi_rot,
                  mat_name="crane_lmi_display", col=col, parent=turret_piv)

    # 4. 3 напольные педали управления краном (тормоз поворота, телескопирование, газ)
    for pname, px in [("SlewBrake", xc - 0.18), ("Telescope", xc), ("Throttle", xc + 0.18)]:
        make_box(f"CraneCab_PedalBase_{pname}", (0.08, 0.18, 0.03),
                 location=(px, yf - 0.42, z_fl + 0.03), bevel=0.004, mat_name="chassis_graphite", col=col, parent=turret_piv)
        make_box(f"CraneCab_PedalPad_{pname}", (0.072, 0.16, 0.022),
                 location=(px, yf - 0.42, z_fl + 0.08), rotation=(0.45, 0.0, 0.0),
                 bevel=0.004, mat_name="rubber_black", col=col, parent=turret_piv)

    return udoor_piv


def _build_telescopic_boom_cylinder_and_hook(col, turret_piv):
    """
    3-секционная телескопическая коробчатая стрела, математически точный гидроцилиндр подъёма,
    4-кратный стальной полиспаст и тяжёлый крюкоблок 50 т с красно-белой обоймой и кованым крюком.
    """
    bp_x, bp_y, bp_z = S.BOOM_PIVOT_LOC

    # 1. ГЛАВНЫЙ ПИВОТ СТРЕЛЫ (вращается на +48° вокруг оси +X драйвером open_trunk!)
    boom_root_piv = make_empty("Boom_Root_Pivot", location=S.BOOM_PIVOT_LOC, col=col, parent=turret_piv, size=0.18)

    # === СЕКЦИЯ 1: КОРНЕВАЯ СЕКЦИЯ СТРЕЛЫ (белая + кобальтово-синие воротники + деколи DriveSim Heavy 50t!) ===
    # От y_loc = -0.35 (усиленный хвост вокруг шарнира) до y_loc = +8.10 (длина 8.45 м!)
    prof_s1 = _octa_boom_profile(hw=0.310, hh=0.360, ch_bot=0.11, ch_top=0.045)
    make_prism_y("Boom_Sec1_MainBody", prof_s1, length_y=S.BOOM_BASE_LEN, y_center=3.875, bevel=0.012,
                 mat_name="paint_white", col=col, parent=boom_root_piv)
    # Задний усиленный башмак корневого шарнира (вокруг пальца y_loc = 0!)
    make_box("Boom_Sec1_PivotButt", (0.66, 0.56, 0.76),
             location=(0.0, -0.05, 0.0), bevel=0.018, mat_name="paint_cobalt_blue", col=col, parent=boom_root_piv)
    # Передний силовой воротник (кобальтово-синий) со скользящими тефлоновыми опорами
    make_box("Boom_Sec1_FrontCollar", (0.68, 0.44, 0.78),
             location=(0.0, 7.90, 0.0), bevel=0.014, mat_name="paint_cobalt_blue", col=col, parent=boom_root_piv)
    # Нижняя массивная проушина под палец гидроцилиндра подъёма стрелы (точно в LUFF_TOP0_LOC - BOOM_PIVOT_LOC!)
    dy_luff = S.LUFF_TOP0_LOC[1] - bp_y   # +3.675
    dz_luff = S.LUFF_TOP0_LOC[2] - bp_z   # -0.420
    for side, sname in ((-1, "L"), (+1, "R")):
        make_box(f"Boom_Sec1_LuffEar_{sname}", (0.065, 0.44, 0.32),
                 location=(side * 0.165, dy_luff, dz_luff + 0.06), bevel=0.010,
                 mat_name="paint_cobalt_blue", col=col, parent=boom_root_piv)
    make_cylinder("Boom_Sec1_LuffPin", radius=0.052, depth=0.44, segments=20, axis="X",
                  location=(0.0, dy_luff, dz_luff), bevel=0.006, mat_name="chrome", col=col, parent=boom_root_piv)

    # ФИРМЕННЫЕ ДЕКОЛИ "DriveSim.org · DriveSim Heavy 50t" на ОБЕИХ боковинах белой корневой секции стрелы!
    # Сдвинуты вперёд (y = 5.15, width = 4.65), чтобы полностью читаться ПЕРЕД верхней кабиной крановщика!
    for side, sname in ((-1, "L"), (+1, "R")):
        make_uv_plate(f"Boom_Sec1_Decal_{sname}", width=4.65, height=0.48, thickness=0.008,
                      facing="-X" if side < 0 else "+X", location=(side * 0.314, 5.15, 0.02),
                      mat_name="decal_boom_heavy", col=col, parent=boom_root_piv)
        # Безопасные поручни обслуживания вдоль верхней кромки корневой секции
        make_rod(f"Boom_Sec1_TopRail_{sname}", (side * 0.25, 0.40, 0.41), (side * 0.25, 7.50, 0.41),
                 radius=0.011, segments=10, mat_name="chassis_graphite", col=col, parent=boom_root_piv)
        for ry_p in (0.45, 2.20, 4.00, 5.80, 7.45):
            make_rod(f"Boom_Sec1_RailPost_{sname}_{ry_p:.1f}", (side * 0.25, ry_p, 0.34),
                     (side * 0.25, ry_p, 0.41), radius=0.010, segments=8,
                     mat_name="chassis_graphite", col=col, parent=boom_root_piv)

    # Верхние ролики-направляющие грузового каната на корневой секции + канат поверх стрелы от лебёдки!
    for ry_r in (0.15, 4.20, 7.85):
        make_cylinder(f"Boom_RopeGuideRoller_{ry_r:.1f}", radius=0.068, depth=0.14, segments=18, axis="X",
                      location=(0.0, ry_r, 0.44), mat_name="machined_steel", col=col, parent=boom_root_piv)
        for sx in (-0.085, +0.085):
            make_box(f"Boom_RopeGuideBrk_{ry_r:.1f}_{sx:+.2f}", (0.024, 0.14, 0.14),
                     location=(sx, ry_r, 0.39), bevel=0.004, mat_name="chassis_graphite", col=col, parent=boom_root_piv)
    # Стальной грузовой канат вдоль верха корневой секции (и уходит вниз на барабан лебёдки!)
    make_rod("Boom_Sec1_TopHoistRope", (0.0, 0.15, 0.50), (0.0, 7.85, 0.50),
             radius=0.014, segments=12, mat_name="wire_rope_steel", col=col, parent=boom_root_piv)
    make_rod("Boom_WinchToRootRope", (0.0, -0.42, -0.18), (0.0, 0.15, 0.50),
             radius=0.014, segments=12, mat_name="wire_rope_steel", col=col, parent=boom_root_piv)

    # === СЕКЦИЯ 2: 1-Я ВЫДВИЖНАЯ ТЕЛЕСКОПИЧЕСКАЯ СЕКЦИЯ (графитово-серая, ходит на +1.35 м по +Y!) ===
    boom_sec2_piv = make_empty("Boom_Sec2_Pivot", location=(0.0, 0.0, 0.0), col=col, parent=boom_root_piv, size=0.14)
    prof_s2 = _octa_boom_profile(hw=0.255, hh=0.300, ch_bot=0.09, ch_top=0.038)
    # От y_loc = +0.90 до y_loc = +8.50 (выступает на +0.40 м впереди воротника Секции 1 в сложенном виде!)
    make_prism_y("Boom_Sec2_MainBody", prof_s2, length_y=S.BOOM_SEC2_LEN, y_center=4.70, bevel=0.010,
                 mat_name="graphite_panel", col=col, parent=boom_sec2_piv)
    make_box("Boom_Sec2_FrontCollar", (0.56, 0.34, 0.65),
             location=(0.0, 8.36, 0.0), bevel=0.012, mat_name="paint_white", col=col, parent=boom_sec2_piv)
    # Телескопический отрезок троса поверх Секции 2
    make_rod("Boom_Sec2_TopHoistRope", (0.0, 6.40, 0.36), (0.0, 8.48, 0.36),
             radius=0.013, segments=10, mat_name="wire_rope_steel", col=col, parent=boom_sec2_piv)

    # === СЕКЦИЯ 3: 2-Я ВЫДВИЖНАЯ СЕКЦИЯ + ОГОЛОВОК СО ШКИВАМИ (кобальтово-синяя, ещё +1.35 м по +Y!) ===
    boom_sec3_piv = make_empty("Boom_Sec3_Pivot", location=(0.0, 0.0, 0.0), col=col, parent=boom_sec2_piv, size=0.14)
    prof_s3 = _octa_boom_profile(hw=0.202, hh=0.242, ch_bot=0.072, ch_top=0.032)
    # От y_loc = +1.70 до y_loc = +8.90 (выступает ещё на +0.40 м впереди Секции 2!)
    make_prism_y("Boom_Sec3_MainBody", prof_s3, length_y=S.BOOM_SEC3_LEN, y_center=5.30, bevel=0.009,
                 mat_name="paint_cobalt_blue", col=col, parent=boom_sec3_piv)
    make_rod("Boom_Sec3_TopHoistRope", (0.0, 6.80, 0.31), (0.0, 8.88, 0.31),
             radius=0.013, segments=10, mat_name="wire_rope_steel", col=col, parent=boom_sec3_piv)

    # МОЩНЫЙ ОГОЛОВОК СТРЕЛЫ (Boom Head, от y_loc = 8.65 до 9.30 -> Y_world = +5.55 м, Z_world_top = 3.65 м!)
    hy = S.HEAD_SHEAVE_LOC_Y   # 9.020
    hz = S.HEAD_SHEAVE_LOC_Z   # -0.060
    # Две толстые боковые щёки оголовка (белые с красно-белой штриховкой!)
    head_cheek_prof = [
        (8.56, -0.25),
        (9.28, -0.34),
        (9.30, +0.18),
        (8.98, +0.42),
        (8.56, +0.26),
    ]
    for side, sname in ((-1, "L"), (+1, "R")):
        make_prism_x(f"BoomHead_Cheek_{sname}", head_cheek_prof, width_x=0.055, x_center=side * 0.225, bevel=0.008,
                     mat_name="paint_white", col=col, parent=boom_sec3_piv)
        make_uv_plate(f"BoomHead_Hazard_{sname}", width=0.52, height=0.22, thickness=0.008,
                      facing="-X" if side < 0 else "+X", location=(side * 0.256, 8.92, -0.04),
                      mat_name="hazard_red_white", col=col, parent=boom_sec3_piv)
    # Поперечная коробка-усилитель оголовка + верхний обводной ролик (Z_loc = +0.39 -> Z_world = 3.53..3.64 м!)
    make_box("BoomHead_Bridge", (0.42, 0.44, 0.48),
             location=(0.0, 8.76, 0.0), bevel=0.010, mat_name="paint_cobalt_blue", col=col, parent=boom_sec3_piv)
    make_cylinder("BoomHead_UpperDeflectorSheave", radius=0.145, depth=0.06, segments=26, axis="X",
                  location=(0.0, 8.92, 0.34), bevel=0.005, mat_name="machined_steel", col=col, parent=boom_sec3_piv)
    make_cylinder("BoomHead_UpperAxis", radius=0.032, depth=0.50, segments=16, axis="X",
                  location=(0.0, 8.92, 0.34), mat_name="chrome", col=col, parent=boom_sec3_piv)
    # Красный авиационный заградительный фонарь на верхушке оголовка (ровно Z_world = 3.65 м!)
    make_cylinder("BoomHead_AviationLightStem", radius=0.018, depth=0.07, segments=12,
                  location=(0.0, 8.88, 0.43), mat_name="chassis_graphite", col=col, parent=boom_sec3_piv)
    make_cylinder("BoomHead_AviationLightDome", radius=0.036, depth=0.068, segments=16,
                  location=(0.0, 8.88, 0.475), bevel=0.012, mat_name="taillight_red", col=col, parent=boom_sec3_piv)

    # 4 массивных канатных шкива полиспаста в нижней части оголовка (ось в (0, hy, hz)!)
    make_cylinder("BoomHead_MainSheaveAxis", radius=0.045, depth=0.52, segments=20, axis="X",
                  location=(0.0, hy, hz), bevel=0.006, mat_name="chrome", col=col, parent=boom_sec3_piv)
    rope_xs = [-0.120, -0.040, +0.040, +0.120]
    for si, sx in enumerate(rope_xs):
        make_cylinder(f"BoomHead_Sheave_{si+1}", radius=0.215, depth=0.046, segments=32, axis="X",
                      location=(sx, hy, hz), bevel=0.006, mat_name="chassis_graphite", col=col, parent=boom_sec3_piv)
        make_hollow_cylinder(f"BoomHead_SheaveGroove_{si+1}", r_outer=0.220, r_inner=0.190, depth=0.024,
                             segments=32, axis="X", location=(sx, hy, hz),
                             mat_name="machined_steel", col=col, parent=boom_sec3_piv)

    # 2. НАКЛОННЫЙ ГИДРОЦИЛИНДР ПОДЪЁМА СТРЕЛЫ (Luffing Hydraulic Cylinder)
    # Нижний пивот точно в LUFF_BOT_LOC (в СК башни!), вращается по X, чтобы +Z всегда смотрел в верхнее ухо!
    luff_cyl_piv = make_empty("Luff_Cyl_Pivot", location=S.LUFF_BOT_LOC, col=col, parent=turret_piv, size=0.14)
    # Начальная длина между проушинами: L0 = 1.924 м
    l0 = math.hypot(S.LUFF_TOP0_LOC[1] - S.LUFF_BOT_LOC[1], S.LUFF_TOP0_LOC[2] - S.LUFF_BOT_LOC[2])
    # Нижняя кованая проушина корпуса (вокруг нижнего пальца в z = 0)
    make_cylinder("LuffCyl_LowerEye", radius=0.105, depth=0.24, segments=22, axis="X",
                  location=(0.0, 0.0, 0.0), bevel=0.008, mat_name="paint_cobalt_blue", col=col, parent=luff_cyl_piv)
    # Главный мощный корпус цилиндра подъёма (Ø0.27 м, длина 1.72 м вдоль +Z!)
    make_cylinder("LuffCyl_MainBarrel", radius=0.135, depth=1.74, segments=28, axis="Z",
                  location=(0.0, 0.0, 0.89), bevel=0.010, mat_name="paint_cobalt_blue", col=col, parent=luff_cyl_piv)
    make_cylinder("LuffCyl_GlandNut", radius=0.148, depth=0.12, segments=28, axis="Z",
                  location=(0.0, 0.0, 1.74), bevel=0.008, mat_name="chassis_graphite", col=col, parent=luff_cyl_piv)
    # Предохранительный гидрозамок (клапанный блок сбоку цилиндра!)
    make_box("LuffCyl_SafetyValveBlock", (0.12, 0.14, 0.22),
             location=(+0.15, 0.0, 0.34), bevel=0.008, mat_name="machined_steel", col=col, parent=luff_cyl_piv)

    # Дочерний пивот хромированного штока (перемещается вдоль +Z на L(theta) - L0, при theta=0 сидит на z=l0!)
    luff_rod_piv = make_empty("Luff_Rod_Pivot", location=(0.0, 0.0, l0), col=col, parent=luff_cyl_piv, size=0.12)
    # Толстый хромированный шток длиной 1.90 м (от z=-1.86 внутри корпуса до верхнего уха z=0.0!)
    make_cylinder("LuffCyl_ChromeRod", radius=0.092, depth=1.90, segments=24, axis="Z",
                  location=(0.0, 0.0, -0.95), mat_name="hydraulic_chrome", col=col, parent=luff_rod_piv)
    make_cylinder("LuffCyl_UpperEye", radius=0.105, depth=0.25, segments=22, axis="X",
                  location=(0.0, 0.0, 0.0), bevel=0.008, mat_name="paint_cobalt_blue", col=col, parent=luff_rod_piv)

    # 3. 4-КРАТНЫЙ СТАЛЬНОЙ ПОЛИСПАСТ И ТЯЖЁЛЫЙ КРЮКОБЛОК 50 Т (Hook_Hang_Pivot -> всегда вертикален!)
    hook_hang_piv = make_empty("Hook_Hang_Pivot", location=(0.0, hy, hz), col=col, parent=boom_sec3_piv, size=0.12)

    # 4 натянутых стальных каната от оси шкивов оголовка (z=0) вертикально вниз к шкивам крюкоблока!
    # Пивот каждого каната в z=0, геометрия от z=+0.05 до z=-1.04 -> масштабирование scale[2] = rope_len!
    rope_objs = []
    for ri, rx in enumerate(rope_xs):
        bm_r = bmesh.new()
        bmesh.ops.create_cone(bm_r, cap_ends=True, cap_tris=False, segments=12,
                              radius1=0.0115, radius2=0.0115, depth=1.08)
        # Сдвигаем вершины так, чтобы верх каната был в z=+0.04 (внутри шкива оголовка), а низ в z=-1.04!
        for v in bm_r.verts:
            v.co.z -= 0.50
        robj = create_mesh_object(f"Hook_PolyspastRope_{ri+1}", bm_r, mat_name="wire_rope_steel",
                                  col=col, parent=hook_hang_piv, location=(rx, 0.0, 0.0))
        rope_objs.append(robj)

    # Дочерний пивот самого крюкоблока (опускается по -Z строго на длину полиспаста!)
    hook_block_piv = make_empty("Hook_Block_Pivot", location=(0.0, 0.0, -S.ROPE_LEN_STOWED),
                                col=col, parent=hook_hang_piv, size=0.12)

    # Обойма крюкоблока (2 массивные стальные щёки с красно-белой штриховкой + 4 шкива внутри!)
    make_cylinder("HookBlock_SheaveAxis", radius=0.036, depth=0.38, segments=18, axis="X",
                  location=(0.0, 0.0, 0.0), bevel=0.005, mat_name="chrome", col=col, parent=hook_block_piv)
    for si, sx in enumerate(rope_xs):
        make_cylinder(f"HookBlock_Sheave_{si+1}", radius=0.175, depth=0.040, segments=26, axis="X",
                      location=(sx, 0.0, 0.0), bevel=0.004, mat_name="chassis_graphite", col=col, parent=hook_block_piv)
    cheek_hk_prof = [
        (-0.22, -0.34),
        (+0.22, -0.34),
        (+0.25, +0.04),
        (+0.18, +0.24),
        (-0.18, +0.24),
        (-0.25, +0.04),
    ]
    for side, sname in ((-1, "L"), (+1, "R")):
        make_prism_x(f"HookBlock_Cheek_{sname}", cheek_hk_prof, width_x=0.048, x_center=side * 0.185, bevel=0.010,
                     mat_name="hazard_red_white", col=col, parent=hook_block_piv, uv_box_scale=1.6)
    # Верхняя и нижняя перемычки обоймы (кобальтово-синий и графит) + груз-кольцо A2B
    make_box("HookBlock_TopGuard", (0.42, 0.34, 0.065),
             location=(0.0, 0.0, +0.23), bevel=0.008, mat_name="paint_cobalt_blue", col=col, parent=hook_block_piv)
    make_box("HookBlock_BottomTrunnion", (0.42, 0.36, 0.11),
             location=(0.0, 0.0, -0.30), bevel=0.010, mat_name="chassis_graphite", col=col, parent=hook_block_piv)
    # Упорный подшипник и вращающийся хвостовик крюка
    make_cylinder("HookBlock_SwivelNut", radius=0.072, depth=0.14, segments=20,
                  location=(0.0, 0.0, -0.40), bevel=0.008, mat_name="forged_steel", col=col, parent=hook_block_piv)

    # Массивный кованый стальной грузовой крюк 50 т (реалистичный J-профиль переменной толщины + красная защёлка!)
    hook_pts = [
        (0.0,  0.00, -0.44),
        (0.0,  0.00, -0.54),
        (0.0, -0.08, -0.64),
        (0.0, -0.14, -0.76),
        (0.0, -0.07, -0.88),
        (0.0, +0.06, -0.90),
        (0.0, +0.16, -0.82),
        (0.0, +0.18, -0.69),
        (0.0, +0.14, -0.61),
    ]
    def _hook_radius(t):
        # Утолщение в зоне зева (несущем изгибе крюка) и заострение к носику!
        if t < 0.20:
            return 0.044
        if t < 0.72:
            return 0.046 + 0.022 * math.sin((t - 0.20) / 0.52 * math.pi)
        return 0.046 * (1.0 - 0.58 * (t - 0.72) / 0.28)

    make_tube_along_points("HookBlock_ForgedHook", hook_pts, radius=0.048, segments=16, samples=28,
                           closed=False, cap_ends=True, mat_name="forged_steel",
                           col=col, parent=hook_block_piv, radius_fn=_hook_radius)
    # Красная подпружиненная предохранительная защёлка зева крюка!
    make_beam("HookBlock_SafetyLatch", (0.0, +0.01, -0.54), (0.0, +0.14, -0.64),
              width=0.036, height=0.022, bevel=0.004, mat_name="paint_safety_red", col=col, parent=hook_block_piv)

    return {
        "Boom_Root": boom_root_piv,
        "Boom_Sec2": boom_sec2_piv,
        "Boom_Sec3": boom_sec3_piv,
        "Luff_Cyl": luff_cyl_piv,
        "Luff_Rod": luff_rod_piv,
        "Hook_Hang": hook_hang_piv,
        "Hook_Block": hook_block_piv,
        "Hook_Ropes": rope_objs,
    }


def build_crane_superstructure(root):
    """Создаёт всю поворотную крановую установку 50 т: ОПУ, башню, верхнюю кабину, стрелу и крюкоблок."""
    col_sup = get_or_create_collection("04_Crane_Superstructure_Boom")
    turret_piv = make_empty("Turret_Slew_Pivot", location=S.PIVOT_TURRET, col=col_sup, parent=root, size=0.22)

    _build_slewing_ring(col_sup, root, turret_piv)
    _build_turret_frame_counterweight_winch(col_sup, turret_piv)
    udoor_piv = _build_operator_upper_cab(col_sup, turret_piv)
    boom_pivots = _build_telescopic_boom_cylinder_and_hook(col_sup, turret_piv)

    boom_pivots["Turret_Slew"] = turret_piv
    boom_pivots["UpperCab_Door"] = udoor_piv
    return boom_pivots
