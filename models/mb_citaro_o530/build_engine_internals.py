# -*- coding: utf-8 -*-
"""
Продольный 6-цилиндровый рядный турбодизель Mercedes-Benz OM 906 hLA (R6 6.4L, 279 л.с.)
в заднем моторном отсеке Citaro O 530 (1998) с полным учебным разрезом внутренних механизмов:
- Продольный коленвал (ось Y, X = -0.36 м, 7 коренных шеек, 6 шатунных шеек 1-5-3-6-2-4 под 120°,
  противовесы, маховик спереди и многоручьевой шкив сзади, драйвер engine_crank_deg!);
- 6 алюминиевых дизельных поршней (Ø102 мм, ход 130 мм) с кольцами и 6 стальных шатунов;
- 6 цилиндровых гильз, чугунный блок R6, глубокий поддон, медная прокладка ГБЦ;
- 18-клапанная ГБЦ (по 3 клапана на цилиндр: 2 впускных + 1 выпускной!), 18 пружин, распредвал и шестерни ГРМ;
- 6 индивидуальных насос-секций ТНВД PLD (Pumpe-Leitung-Düse) с 6 стальными трубками высокого давления к форсункам;
- Клапанная крышка MERCEDES-BENZ OM 906 hLA!
"""

import math
import bpy
import bmesh
from mathutils import Vector

import specs as S
from geom_utils import (
    get_or_create_collection, make_empty,
    make_box, make_cylinder, make_hollow_cylinder,
    make_coil_spring, make_helical_gear, make_tube_along_points,
    assign_planar_uv,
)


def build_engine_internals(root):
    """Строит 6-цилиндровый рядный дизель Mercedes-Benz OM 906 hLA (ось вдоль Y!)."""
    col = get_or_create_collection("06_Engine_OM906_R6_64L")
    eng_root = make_empty("Engine_OM906_Root", location=(S.X_ENG, S.Y_ENG_CENTER, S.Z_CRANK_AXIS),
                          col=col, parent=root, size=0.08)
    crank_piv = make_empty("Engine_OM906_CrankPivot", location=(0.0, 0.0, 0.0),
                           col=col, parent=eng_root, size=0.06)

    # 6 цилиндров вдоль оси Y (задний Ц6 у Y=-0.33, передний Ц1 у Y=+0.33 в локальных координатах!)
    cyl_ys = [(-2.5 + i) * S.CYL_PITCH for i in range(6)]
    # Порядок работы R6 (1-5-3-6-2-4): фазы шатунных шеек через 120°!
    crank_phases_deg = [0.0, 240.0, 120.0, 120.0, 240.0, 0.0]
    r_crank = S.CYL_STROKE * 0.5  # 0.065 м
    l_rod = 0.215                 # длина шатуна OM 906

    # 1. КОЛЕНВАЛ R6 OM 906 (вращается вокруг оси Y!)
    make_cylinder("OM906_Crankshaft_Core", radius=0.042, depth=0.96, segments=28, axis="Y",
                  location=(0.0, 0.0, 0.0), mat_name="machined_steel", col=col, parent=crank_piv)
    # 7 коренных шеек
    for idx in range(7):
        ym = (-3.0 + idx) * S.CYL_PITCH
        make_cylinder(f"OM906_MainJournal_{idx}", radius=0.046, depth=0.034, segments=24, axis="Y",
                      location=(0.0, ym, 0.0), mat_name="machined_steel", col=col, parent=crank_piv)

    # Передний маховик (Y = +0.45 -> стыкуется с гидротрансформатором АКПП!) + задний демпферный шкив (Y = -0.45)
    make_cylinder("OM906_Flywheel", radius=0.210, depth=0.042, segments=40, axis="Y",
                  location=(0.0, 0.445, 0.0), bevel=0.006, mat_name="forged_steel", col=col, parent=crank_piv)
    make_helical_gear("OM906_Flywheel_RingGear", teeth=56, pitch_radius=0.216, width=0.018, bore_radius=0.195,
                      helix_deg=0.0, axis="Y", location=(0.0, 0.445, 0.0),
                      mat_name="machined_steel", col=col, parent=crank_piv, slices=1)
    make_cylinder("OM906_RearDamperPulley", radius=0.115, depth=0.052, segments=32, axis="Y",
                  location=(0.0, -0.455, 0.0), bevel=0.008, mat_name="forged_steel", col=col, parent=crank_piv)
    # Шестерня привода ГРМ на коленвале
    make_helical_gear("OM906_CrankTimingGear", teeth=24, pitch_radius=0.052, width=0.024, bore_radius=0.032,
                      helix_deg=18.0, axis="Y", location=(0.0, -0.405, 0.0),
                      mat_name="machined_steel", col=col, parent=crank_piv, slices=2)

    # 2. ШАТУННЫЕ ШЕЙКИ, ПРОТИВОВЕСЫ, 6 ШАТУНОВ, 6 ПОРШНЕЙ И 6 ГИЛЬЗ!
    for i, (yc, deg) in enumerate(zip(cyl_ys, crank_phases_deg)):
        ang = math.radians(deg + 24.0)  # лёгкий поворот от ВМТ для эффектного разреза!
        px = r_crank * math.sin(ang)
        pz = r_crank * math.cos(ang)
        # Положение пальца поршня (кинематика КШМ)
        z_pin = pz + math.sqrt(max(0.001, l_rod * l_rod - px * px))

        # Шатунная шейка + 2 противовеса на коленвале
        make_cylinder(f"OM906_CrankPin_{i+1}", radius=0.034, depth=0.044, segments=20, axis="Y",
                      location=(px, yc, pz), mat_name="machined_steel", col=col, parent=crank_piv)
        for dy_w, wtag in [(-0.034, "R"), (0.034, "F")]:
            make_box(f"OM906_CrankWeb_{i+1}_{wtag}", size=(0.075, 0.022, 0.145),
                     location=(px * 0.25, yc + dy_w, pz * 0.25), rotation=(0.0, -ang, 0.0),
                     bevel=0.008, mat_name="forged_steel", col=col, parent=crank_piv)

        # Кованый стальной шатун (нижняя головка + стержень + верхняя головка)
        rod_tilt = math.atan2(-px, z_pin - pz)
        make_hollow_cylinder(f"OM906_ConRod_BigEnd_{i+1}", r_outer=0.046, r_inner=0.034, depth=0.038,
                             segments=20, axis="Y", location=(px, yc, pz),
                             mat_name="forged_steel", col=col, parent=eng_root)
        make_box(f"OM906_ConRod_Beam_{i+1}", size=(0.024, 0.020, l_rod - 0.04),
                 location=(0.5 * px, yc, 0.5 * (pz + z_pin)), rotation=(0.0, -rod_tilt, 0.0),
                 bevel=0.004, mat_name="forged_steel", col=col, parent=eng_root)

        # Алюминиевый поршень Ø102 мм + палец + 3 поршневых кольца!
        make_cylinder(f"OM906_Piston_{i+1}", radius=S.CYL_BORE * 0.495, depth=0.092, segments=28, axis="Z",
                      location=(0.0, yc, z_pin + 0.014), bevel=0.004,
                      mat_name="machined_aluminum", col=col, parent=eng_root)
        make_cylinder(f"OM906_WristPin_{i+1}", radius=0.018, depth=0.088, segments=16, axis="Y",
                      location=(0.0, yc, z_pin), mat_name="machined_steel", col=col, parent=eng_root)
        for rk, dz_r in enumerate([0.042, 0.030, 0.018]):
            make_hollow_cylinder(f"OM906_PistonRing_{i+1}_{rk}", r_outer=S.CYL_BORE * 0.502,
                                 r_inner=S.CYL_BORE * 0.46, depth=0.004, segments=28, axis="Z",
                                 location=(0.0, yc, z_pin + dz_r), mat_name="forged_steel", col=col, parent=eng_root)

        # Сменная чугунная гильза цилиндра (скрывается на кадре разреза 15_engine_cutaway!)
        make_hollow_cylinder(f"Cyl{i+1}_Liner", r_outer=S.CYL_BORE * 0.56, r_inner=S.CYL_BORE * 0.505,
                             depth=0.265, segments=28, axis="Z", location=(0.0, yc, 0.245),
                             mat_name="cast_iron_block", col=col, parent=eng_root)

    # 3. 18-КЛАПАННЫЙ МЕХАНИЗМ ГРМ (по 3 клапана на цилиндр: 2 впускных + 1 выпускной!), РАСПРЕДВАЛ И ШЕСТЕРНИ ГРМ!
    z_deck = 0.395
    # Медная прокладка ГБЦ (всегда остаётся видимой в разрезе!)
    make_box("OM906_HeadGasket_Copper", size=(0.24, 0.86, 0.006),
             location=(0.0, 0.0, z_deck), mat_name="copper", col=col, parent=eng_root)

    # Распредвал (внутри блока со стороны ТНВД, как у настоящего OM 906 OHV/3V!) + ось коромысел наверху
    make_cylinder("OM906_Camshaft", radius=0.022, depth=0.88, segments=22, axis="Y",
                  location=(-0.115, -0.02, 0.280), mat_name="machined_steel", col=col, parent=eng_root)
    make_helical_gear("OM906_CamTimingGear", teeth=48, pitch_radius=0.098, width=0.024, bore_radius=0.022,
                      helix_deg=-18.0, axis="Y", location=(-0.115, -0.405, 0.280),
                      mat_name="machined_steel", col=col, parent=eng_root, slices=2)
    # Промежуточная паразитная шестерня ГРМ (связывает коленвал и распредвал!)
    make_helical_gear("OM906_IdlerTimingGear", teeth=32, pitch_radius=0.068, width=0.024, bore_radius=0.018,
                      helix_deg=18.0, axis="Y", location=(-0.058, -0.405, 0.135),
                      mat_name="synchro_bronze", col=col, parent=eng_root, slices=2)
    make_cylinder("OM906_RockerShaft", radius=0.016, depth=0.84, segments=18, axis="Y",
                  location=(0.0, 0.0, z_deck + 0.145), mat_name="machined_steel", col=col, parent=eng_root)

    for i, yc in enumerate(cyl_ys):
        # 3 клапана на цилиндр (2 впускных с одной стороны, 1 большой выпускной с другой = 18 клапанов!)
        valves_xy = [(-0.026, yc - 0.024, 0.019), (-0.026, yc + 0.024, 0.019), (0.028, yc, 0.022)]
        for vk, (vx, vy, vr) in enumerate(valves_xy):
            make_cylinder(f"OM906_ValveDisc_{i+1}_{vk}", radius=vr, depth=0.008, segments=16, axis="Z",
                          location=(vx, vy, z_deck + 0.006), mat_name="machined_steel", col=col, parent=eng_root)
            make_cylinder(f"OM906_ValveStem_{i+1}_{vk}", radius=0.0045, depth=0.125, segments=10, axis="Z",
                          location=(vx, vy, z_deck + 0.068), mat_name="machined_steel", col=col, parent=eng_root)
            make_coil_spring(f"OM906_ValveSpring_{i+1}_{vk}", radius=0.013, wire_radius=0.0022, height=0.062,
                             turns=4.5, segs_per_turn=14, wire_segs=6,
                             location=(vx, vy, z_deck + 0.088), mat_name="forged_steel", col=col, parent=eng_root)
        # 2 штанги толкателей + коромысла к оси коромысел
        for pk, dy_p in enumerate([-0.022, 0.022]):
            make_cylinder(f"OM906_Pushrod_{i+1}_{pk}", radius=0.0055, depth=0.26, segments=8, axis="Z",
                          location=(-0.105, yc + dy_p, z_deck + 0.015), rotation=(0.0, 0.14, 0.0),
                          mat_name="machined_steel", col=col, parent=eng_root)
            make_box(f"OM906_RockerArm_{i+1}_{pk}", size=(0.125, 0.018, 0.020),
                     location=(-0.032, yc + dy_p, z_deck + 0.145), bevel=0.003,
                     mat_name="forged_steel", col=col, parent=eng_root)

        # 6 ИНДИВИДУАЛЬНЫХ ТНВД PLD (Pumpe-Leitung-Düse) Mercedes-Benz OM 906 + стальные трубки высокого давления!
        make_cylinder(f"OM906_PLD_UnitPump_{i+1}", radius=0.024, depth=0.115, segments=16, axis="Z",
                      location=(-0.165, yc, 0.345), bevel=0.004,
                      mat_name="machined_steel", col=col, parent=eng_root)
        make_box(f"OM906_PLD_Solenoid_{i+1}", size=(0.044, 0.042, 0.046),
                 location=(-0.188, yc, 0.375), bevel=0.005,
                 mat_name="trim_black_matte", col=col, parent=eng_root)
        # Топливная трубка высокого давления от насос-секции PLD к форсунке в центре цилиндра!
        make_tube_along_points(
            f"OM906_PLD_HighPressLine_{i+1}",
            [(-0.165, yc, 0.402), (-0.155, yc, 0.475), (-0.065, yc, 0.500), (0.000, yc, 0.485)],
            radius=0.0055, segments=8, samples=12, mat_name="machined_steel", col=col, parent=eng_root
        )
        # Центральная дизельная форсунка
        make_cylinder(f"OM906_Injector_{i+1}", radius=0.011, depth=0.115, segments=12, axis="Z",
                      location=(0.002, yc, z_deck + 0.065), mat_name="synchro_bronze", col=col, parent=eng_root)

    # Общая топливная магистраль низкого давления вдоль всех 6 ТНВД PLD
    make_cylinder("OM906_PLD_FuelRail", radius=0.012, depth=0.78, segments=14, axis="Y",
                  location=(-0.195, 0.0, 0.315), mat_name="copper", col=col, parent=eng_root)

    # 4. НАРУЖНЫЕ КОРПУСНЫЕ ДЕТАЛИ OM 906 hLA (скрываются при учебном разрезе 15_engine_cutaway!)
    # Чугунный блок цилиндров R6 + поддон картера + 18V ГБЦ + клапанная крышка MERCEDES-BENZ OM 906 hLA!
    make_box("Engine_OM906_Block", size=(0.285, 0.88, 0.36),
             location=(0.0, 0.0, 0.210), bevel=0.022,
             mat_name="mb_engine_silver", col=col, parent=eng_root)
    make_box("Engine_OM906_Crankcase", size=(0.31, 0.86, 0.14),
             location=(0.0, 0.0, -0.025), bevel=0.018,
             mat_name="cast_iron_block", col=col, parent=eng_root)
    make_box("Engine_OM906_OilPan", size=(0.30, 0.82, 0.135),
             location=(0.0, -0.02, -0.145), bevel=0.024,
             mat_name="chassis_black", col=col, parent=eng_root)
    make_box("Engine_OM906_CylHead_18V", size=(0.28, 0.87, 0.145),
             location=(0.0, 0.0, z_deck + 0.075), bevel=0.016,
             mat_name="mb_engine_silver", col=col, parent=eng_root)
    # Клапанная крышка с чёткой фирменной табличкой MERCEDES-BENZ OM 906 hLA!
    make_box("Engine_OM906_ValveCover_Base", size=(0.255, 0.84, 0.095),
             location=(0.0, 0.0, z_deck + 0.192), bevel=0.022,
             mat_name="trim_black_matte", col=col, parent=eng_root)
    vc_plate = make_box("Engine_OM906_ValveCover_Plate", size=(0.225, 0.78, 0.012),
                        location=(0.0, 0.0, z_deck + 0.242), bevel=0.003,
                        mat_name="om906_valve_cover", col=col, parent=eng_root)
    assign_planar_uv(vc_plate.data, axis="Z")
    # Маслозаливная горловина и жёлтая пробка
    make_cylinder("Engine_OM906_OilFillerNeck", radius=0.030, depth=0.055, axis="Z",
                  location=(0.05, -0.34, z_deck + 0.255), mat_name="trim_black_matte", col=col, parent=eng_root)
    make_cylinder("Engine_OM906_OilFillerCap", radius=0.034, depth=0.024, axis="Z",
                  location=(0.05, -0.34, z_deck + 0.290), mat_name="cap_yellow", col=col, parent=eng_root)

    return eng_root, crank_piv
