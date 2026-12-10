# -*- coding: utf-8 -*-
"""
КЛАССИЧЕСКАЯ ЗАДНЕПРИВОДНАЯ (RWD) ТРАНСМИССИЯ MERCEDES-BENZ S 500 W140:
1. ПРОДОЛЬНАЯ 5-СТУПЕНЧАТАЯ АКПП MERCEDES 722.6 (5G-TRONIC, Y = +1.280 .. +0.560):
   - Гибкая приводная пластина (flexplate) с зубчатым венцом стартера + ГИДРОТРАНСФОРМАТОР
     (Torque Converter: насосное колесо, турбинное колесо с внутренними лопатками, реактор и
     блокировочная муфта на пивоте TorqueConverter_Pivot с драйвером engine_crank_deg!);
   - Масляный насос АКПП + соосные первичный, промежуточный и выходной валы;
   - ТРИ ПОЛНОЦЕННЫХ ПЛАНЕТАРНЫХ РЕДУКТОРА (передний, средний и задний — в каждом солнечная
     шестерня, 4 сателлита на водиле и наружная коронная шестерня!);
   - Три пакета многодисковых фрикционных муфт (K1, K2, K3) и два пакета тормозов (B1, B2)
     с чередующимися стальными и фрикционными дисками;
   - Алюминиевый гидроблок управления (Valve Body) с 6 соленоидами снизу в поддоне 722.6!
   - Разборный алюминиевый корпус и поддон 722.6 (Gearbox_7226_*, скрывается на 16_gearbox_cutaway!)
     + эластичная резиновая муфта кардана Mercedes Hardyscheibe на выходном фланце!
2. Двухсекционный КАРДАННЫЙ ВАЛ (Y = +0.52 -> -1.30) в центральном тоннеле с ПОДВЕСНЫМ ПОДШИПНИКОМ;
3. МАССИВНЫЙ ЗАДНИЙ РЕДУКТОР (ДИФФЕРЕНЦИАЛ MERCEDES HAG 210) на задней оси (Y = -1.520, Z = 0.344)
   с ребристой крышкой, главной парой, сателлитами и выходными фланцами к задним полуосям!
"""

import math
import bpy
from mathutils import Vector

import specs as S
from geom_utils import (
    get_or_create_collection, make_empty, make_box, make_cylinder,
    make_hollow_cylinder, make_tube_along_points, make_helical_gear, make_bevel_gear,
)


def _build_torque_converter_7226(col, root_parent):
    """
    ГИДРОТРАНСФОРМАТОР 5-АКПП MERCEDES 722.6 (на пивоте TorqueConverter_Pivot, драйвер engine_crank_deg!):
    - Приводная пластина (flexplate) с зубчатым венцом стартера и 8 болтами к коленвалу V8;
    - Тороидальный корпус насосного колеса (с 16 внутренними лопатками!) + турбинное колесо +
      алюминиевый реактор (stator) с лопатками и обгонной муфтой + блокировочный фрикцион!
    """
    objs = []
    zc = S.Z_CRANK           # 0.352 м
    yf = S.Y_FLYWHEEL_FACE   # +1.280 м

    tc_piv = make_empty("TorqueConverter_Pivot", location=(0.0, yf - 0.072, zc),
                        col=col, parent=root_parent, size=0.08)
    pv = Vector(tc_piv.location)

    # 1. Приводная пластина (Flexplate) + венец стартера + 8 болтов к КВ V8 M119
    objs.append(make_cylinder("AT_Flexplate_Disc", radius=0.144, depth=0.008, segments=40,
                              axis="Y", location=Vector((0.0, yf - 0.010, zc)) - pv,
                              mat_name="forged_steel", col=col, parent=tc_piv))
    objs.append(make_helical_gear("AT_Starter_RingGear", teeth=80, pitch_radius=0.150, width=0.012,
                                  bore_radius=0.140, helix_deg=0.0, axis="Y",
                                  location=Vector((0.0, yf - 0.010, zc)) - pv,
                                  mat_name="machined_steel", col=col, parent=tc_piv, slices=1))
    for k in range(8):
        a = 2.0 * math.pi * k / 8.0
        objs.append(make_cylinder(f"AT_Flexplate_Bolt_{k+1}", radius=0.006, depth=0.016, segments=6,
                                  axis="Y", location=Vector((0.038 * math.cos(a), yf - 0.018, zc + 0.038 * math.sin(a))) - pv,
                                  mat_name="machined_steel", col=col, parent=tc_piv))

    # 2. Передняя и задняя чаши гидротрансформатора (передняя — с блокировочным фрикционом, задняя — насосное колесо!)
    objs.append(make_hollow_cylinder("TC_LockupClutch_FrictionRing", r_outer=0.132, r_inner=0.086,
                                     depth=0.012, segments=36, axis="Y",
                                     location=Vector((0.0, yf - 0.032, zc)) - pv,
                                     mat_name="friction_pad", col=col, parent=tc_piv))
    objs.append(make_cylinder("TC_FrontCover_Hub", radius=0.042, depth=0.032, segments=28,
                              axis="Y", location=Vector((0.0, yf - 0.030, zc)) - pv, bevel=0.004,
                              mat_name="forged_steel", col=col, parent=tc_piv))
    # Наружный обод гидротрансформатора (частичный тороид, чтобы на 16_gearbox_cutaway было видно лопатки турбины и реактора!)
    objs.append(make_hollow_cylinder("TC_Impeller_RearShell", r_outer=0.142, r_inner=0.052,
                                     depth=0.024, segments=36, axis="Y",
                                     location=Vector((0.0, yf - 0.118, zc)) - pv,
                                     mat_name="forged_steel", col=col, parent=tc_piv))
    # Ступица турбинного колеса (физически соединяет все 16 лопаток турбины с входным валом, 0 mm BVH!)
    objs.append(make_hollow_cylinder("TC_Turbine_InnerHub", r_outer=0.068, r_inner=0.020,
                                     depth=0.026, segments=28, axis="Y",
                                     location=Vector((0.0, yf - 0.056, zc)) - pv,
                                     mat_name="machined_steel", col=col, parent=tc_piv))
    # 16 изогнутых лопаток турбинного колеса (спереди, yf - 0.056) + 16 лопаток насосного колеса (сзади, yf - 0.098)!
    for k in range(16):
        a = 2.0 * math.pi * k / 16.0
        ca, sa = math.cos(a), math.sin(a)
        objs.append(make_box(f"TC_Turbine_Blade_{k+1}", size=(0.076, 0.024, 0.006),
                             location=Vector((0.088 * ca, yf - 0.056, zc + 0.088 * sa)) - pv,
                             rotation=(0.35, -a, 0.25), bevel=0.001,
                             mat_name="machined_steel", col=col, parent=tc_piv))
        objs.append(make_box(f"TC_Impeller_Blade_{k+1}", size=(0.076, 0.024, 0.006),
                             location=Vector((0.090 * ca, yf - 0.098, zc + 0.090 * sa)) - pv,
                             rotation=(-0.35, -a, -0.25), bevel=0.001,
                             mat_name="forged_steel", col=col, parent=tc_piv))

    # Центральный алюминиевый РЕАКТОР (Stator) с 12 бронзово-алюминиевыми лопатками между турбиной и насосом!
    objs.append(make_hollow_cylinder("TC_Stator_OneWayHub", r_outer=0.050, r_inner=0.024,
                                     depth=0.026, segments=24, axis="Y",
                                     location=Vector((0.0, yf - 0.077, zc)) - pv,
                                     mat_name="synchro_bronze", col=col, parent=tc_piv))
    for k in range(12):
        a = 2.0 * math.pi * k / 12.0
        objs.append(make_box(f"TC_Stator_Blade_{k+1}", size=(0.036, 0.018, 0.006),
                             location=Vector((0.064 * math.cos(a), yf - 0.077, zc + 0.064 * math.sin(a))) - pv,
                             rotation=(0.48, -a, 0.0), bevel=0.001,
                             mat_name="machined_aluminum", col=col, parent=tc_piv))

    # Наружный кожух ГТ (скрывается на разрезе 16_gearbox_cutaway вместе с Gearbox_7226_!)
    objs.append(make_hollow_cylinder("Gearbox_7226_TC_OuterBand", r_outer=0.145, r_inner=0.136,
                                     depth=0.088, segments=36, axis="Y",
                                     location=Vector((0.0, yf - 0.076, zc)) - pv,
                                     mat_name="forged_steel", col=col, parent=tc_piv))

    return objs, tc_piv


def _build_5at_7226_planetary_gearbox(col, root_parent):
    """
    ВНУТРЕННЕЕ УСТРОЙСТВО 5-АКПП MERCEDES-BENZ 722.6 (5G-TRONIC, Y = +1.15 .. +0.56):
    - Входной и выходной соосные валы на Z = Z_CRANK (0.352 м);
    - Масляный насос АКПП за гидротрансформатором;
    - ТРИ планетарных редуктора (Front, Mid, Rear — солнечные шестерни + по 4 сателлита + водила + коронные шестерни!);
    - Многодисковые пакеты фрикционов K1 / K2 / K3 и тормозных муфт B1 / B2;
    - Алюминиевый гидроблок управления (Valve Body) с 6 электросоленоидами снизу;
    - Эластичная муфта Hardyscheibe на выходном фланце к кардану!
    - Разборный алюминиевый корпус и поддон (Gearbox_7226_*, скрываются на 16_gearbox_cutaway!).
    """
    objs = []
    zc = S.Z_CRANK           # 0.352 м
    yf = S.Y_FLYWHEEL_FACE   # +1.280 м

    # 1. Центральный входной и выходной валы 722.6 + масляный насос АКПП
    objs.append(make_cylinder("AT7226_InputTurbineShaft", radius=0.015, depth=0.34, segments=22,
                              axis="Y", location=(0.0, 1.055, zc),
                              mat_name="machined_steel", col=col, parent=root_parent))
    objs.append(make_cylinder("AT7226_OutputMainShaft", radius=0.017, depth=0.36, segments=22,
                              axis="Y", location=(0.0, 0.725, zc),
                              mat_name="machined_steel", col=col, parent=root_parent))
    objs.append(make_hollow_cylinder("AT7226_OilPump_Rotor", r_outer=0.072, r_inner=0.022,
                                     depth=0.032, segments=28, axis="Y", location=(0.0, 1.120, zc),
                                     mat_name="cast_aluminum", col=col, parent=root_parent))

    # 2. ТРИ ПЛАНЕТАРНЫХ РЕДУКТОРА 722.6 (Front Y=1.015, Mid Y=0.875, Rear Y=0.735!)
    planet_specs = [
        ("Front", 1.015, 0.028, 0.020, 0.068, 22, 16),
        ("Mid",   0.875, 0.032, 0.022, 0.076, 26, 18),
        ("Rear",  0.735, 0.030, 0.021, 0.072, 24, 17),
    ]
    for ptag, yp, r_sun, r_sat, r_ring, t_sun, t_sat in planet_specs:
        # Солнечная шестерня на валу
        objs.append(make_helical_gear(f"AT7226_Planetary_{ptag}_SunGear", teeth=t_sun, pitch_radius=r_sun,
                                      width=0.032, bore_radius=0.016, helix_deg=18.0, axis="Y",
                                      location=(0.0, yp, zc), mat_name="machined_steel",
                                      col=col, parent=root_parent))
        # 4 сателлита вокруг солнечной шестерни + 4 оси водила + 2 фланца водила (бронза/сталь!)
        r_orb = r_sun + r_sat
        for ks in range(4):
            ang = 2.0 * math.pi * ks / 4.0 + 0.38
            sx, sz = r_orb * math.cos(ang), zc + r_orb * math.sin(ang)
            objs.append(make_helical_gear(f"AT7226_Planetary_{ptag}_Planet_{ks+1}", teeth=t_sat, pitch_radius=r_sat,
                                          width=0.028, bore_radius=0.007, helix_deg=-18.0, axis="Y",
                                          location=(sx, yp, sz), mat_name="synchro_bronze",
                                          col=col, parent=root_parent))
            objs.append(make_cylinder(f"AT7226_Planetary_{ptag}_Pin_{ks+1}", radius=0.0068, depth=0.044,
                                      segments=12, axis="Y", location=(sx, yp, sz),
                                      mat_name="machined_steel", col=col, parent=root_parent))
        for dy_c, ctag in [(-0.020, "R"), (0.020, "F")]:
            objs.append(make_hollow_cylinder(f"AT7226_Planetary_{ptag}_Carrier_{ctag}",
                                             r_outer=r_orb + 0.012, r_inner=r_orb - 0.012,
                                             depth=0.007, segments=28, axis="Y",
                                             location=(0.0, yp + dy_c, zc),
                                             mat_name="forged_steel", col=col, parent=root_parent))
        # Наружная коронная шестерня (обод-кольцо)
        objs.append(make_hollow_cylinder(f"AT7226_Planetary_{ptag}_RingGear",
                                         r_outer=r_ring + 0.012, r_inner=r_ring,
                                         depth=0.036, segments=36, axis="Y",
                                         location=(0.0, yp, zc),
                                         mat_name="forged_steel", col=col, parent=root_parent))

    # 3. МНОГОДИСКОВЫЕ ПАКЕТЫ ФРИКЦИОННЫХ МУФТ (K1, K2, K3) И ТОРМОЗОВ (B1, B2) МЕЖДУ ПЛАНЕТАРКАМИ!
    for ctag, yc, r_out_c, r_in_c in [
        ("K1", 1.072, 0.086, 0.056),
        ("K2", 0.945, 0.092, 0.060),
        ("K3", 0.805, 0.088, 0.058),
        ("B2", 0.665, 0.084, 0.054),
    ]:
        # Барабан фрикционов + 4 пары чередующихся стальных и фрикционных дисков!
        objs.append(make_hollow_cylinder(f"AT7226_ClutchDrum_{ctag}", r_outer=r_out_c + 0.006, r_inner=r_out_c,
                                         depth=0.044, segments=32, axis="Y", location=(0.0, yc, zc),
                                         mat_name="cast_aluminum", col=col, parent=root_parent))
        for kd in range(5):
            yd_i = yc - 0.016 + kd * 0.008
            m_disc = "friction_pad" if (kd % 2 == 0) else "machined_steel"
            objs.append(make_hollow_cylinder(f"AT7226_ClutchPack_{ctag}_Plate_{kd+1}",
                                             r_outer=r_out_c - 0.001, r_inner=r_in_c,
                                             depth=0.0038, segments=32, axis="Y",
                                             location=(0.0, yd_i, zc),
                                             mat_name=m_disc, col=col, parent=root_parent))

    # 4. АЛЮМИНИЕВЫЙ ГИДРОБЛОК УПРАВЛЕНИЯ (VALVE BODY) + 6 ЭЛЕКТРОСОЛЕНОИДОВ 722.6 СНИЗУ!
    objs.append(make_box("AT7226_ValveBody_Plate", size=(0.175, 0.365, 0.032),
                         location=(0.0, 0.885, zc - 0.118), bevel=0.005,
                         mat_name="machined_aluminum", col=col, parent=root_parent))
    objs.append(make_box("AT7226_ConductorPlate_Black", size=(0.165, 0.345, 0.010),
                         location=(0.0, 0.885, zc - 0.098), bevel=0.003,
                         mat_name="trim_black_matte", col=col, parent=root_parent))
    for ks in range(6):
        xs = -0.055 if ks < 3 else 0.055
        ys = 0.775 + (ks % 3) * 0.105
        objs.append(make_cylinder(f"AT7226_Solenoid_{ks+1}", radius=0.015, depth=0.038, segments=16,
                                  axis="Z", location=(xs, ys, zc - 0.106), bevel=0.003,
                                  mat_name="copper" if ks % 2 == 0 else "chassis_black",
                                  col=col, parent=root_parent))
    # Стойки крепления гидроблока вверх к подшипниковым перегородкам (0 mm BVH на разрезе!)
    for ys_st in [0.735, 1.015]:
        objs.append(make_box(f"AT7226_ValveBody_MountPost_{int(ys_st*100)}", size=(0.024, 0.024, 0.075),
                             location=(0.0, ys_st, zc - 0.078), mat_name="cast_aluminum", col=col, parent=root_parent))

    # 5. Выходной 3-лапый фланец 5-АКПП + эластичная резиновая муфта Mercedes Hardyscheibe!
    objs.append(make_cylinder("Gearbox_OutputFlange", radius=0.056, depth=0.022, segments=24,
                              axis="Y", location=(0.0, 0.550, zc), bevel=0.003,
                              mat_name="forged_steel", col=col, parent=root_parent))
    objs.append(make_hollow_cylinder("Driveshaft_Hardyscheibe_FlexDisc", r_outer=0.064, r_inner=0.024,
                                     depth=0.028, segments=18, axis="Y", location=(0.0, 0.524, zc),
                                     mat_name="rubber_black", col=col, parent=root_parent))
    for kb in range(6):
        ab = 2.0 * math.pi * kb / 6.0
        objs.append(make_cylinder(f"Driveshaft_Hardy_Bolt_{kb+1}", radius=0.0055, depth=0.044, segments=6,
                                  axis="Y", location=(0.048 * math.cos(ab), 0.524, zc + 0.048 * math.sin(ab)),
                                  mat_name="machined_steel", col=col, parent=root_parent))

    # 6. Разборный ребристый алюминиевый корпус 5-АКПП 722.6 + чёрный масляный поддон (скрываются по Gearbox_7226_!)
    objs.append(make_hollow_cylinder("Gearbox_7226_Bellhousing", r_outer=0.188, r_inner=0.168,
                                     depth=0.175, segments=30, axis="Y",
                                     location=(0.0, yf - 0.088, zc + 0.010),
                                     mat_name="cast_aluminum", col=col, parent=root_parent))
    objs.append(make_cylinder("Gearbox_7226_MainBarrel", radius=0.126, r_top=0.112, depth=0.495,
                              segments=28, axis="Y", location=(0.0, 0.885, zc), bevel=0.014,
                              mat_name="cast_aluminum", col=col, parent=root_parent))
    objs.append(make_box("Gearbox_7226_OilPan_Black", size=(0.220, 0.420, 0.062),
                         location=(0.0, 0.885, zc - 0.132), bevel=0.012,
                         mat_name="chassis_black", col=col, parent=root_parent))
    objs.append(make_box("Gearbox_7226_RearTailHousing", size=(0.165, 0.115, 0.155),
                         location=(0.0, 0.600, zc - 0.010), bevel=0.022,
                         mat_name="cast_aluminum", col=col, parent=root_parent))
    # Траверса крепления 5-АКПП 722.6 к кузову (0 mm BVH!)
    objs.append(make_box("Gearbox_7226_Crossmember", size=(0.58, 0.070, 0.034),
                         location=(0.0, 0.635, 0.218), bevel=0.006,
                         mat_name="cast_aluminum", col=col, parent=root_parent))
    for sx in [-0.075, 0.075]:
        objs.append(make_cylinder(f"Gearbox_7226_RubberMount_{'L' if sx<0 else 'R'}", radius=0.028, depth=0.062,
                                  segments=16, axis="Z", location=(sx, 0.635, 0.252),
                                  mat_name="rubber_black", col=col, parent=root_parent))
    for sx in [-0.27, 0.27]:
        objs.append(make_box(f"Gearbox_7226_CrossBracket_{'L' if sx<0 else 'R'}", size=(0.048, 0.072, 0.066),
                             location=(sx, 0.635, 0.244), bevel=0.005,
                             mat_name="chassis_black", col=col, parent=root_parent))

    return objs


def _build_rwd_driveshaft_and_rear_differential(col, root_parent):
    """
    КАРДАННЫЙ ВАЛ RWD С ПОДВЕСНЫМ ПОДШИПНИКОМ + МАССИВНЫЙ ЗАДНИЙ РЕДУКТОР MERCEDES HAG 210 (Y = -1.520)!
    """
    objs = []
    z_sh = S.Z_CRANK            # 0.352 м
    ym_c = S.Y_DRIVESHAFT_MID   # -0.380 м
    yd = S.Y_DIFF_CENTER        # -1.520 м
    zd = S.Z_DIFF_CENTER        # 0.344 м

    # 1. Двухсекционный карданный вал в центральном тоннеле (Y = +0.515 -> -1.295!)
    objs.append(make_cylinder("Driveshaft_FrontTube", radius=0.033, depth=0.90, segments=22,
                              axis="Y", location=(0.0, 0.070, z_sh),
                              mat_name="chassis_black", col=col, parent=root_parent))
    objs.append(make_cylinder("Driveshaft_RearTube", radius=0.033, depth=0.92, segments=22,
                              axis="Y", location=(0.0, -0.845, 0.5 * (z_sh + zd)),
                              mat_name="chassis_black", col=col, parent=root_parent))

    # Подвесной подшипник кардана + крестовина + кронштейн к центральному тоннелю!
    objs.append(make_hollow_cylinder("Driveshaft_CenterSupport_Bearing", r_outer=0.058, r_inner=0.033,
                                     depth=0.044, segments=24, axis="Y", location=(0.0, ym_c, z_sh),
                                     mat_name="rubber_black", col=col, parent=root_parent))
    objs.append(make_box("Driveshaft_CenterSupport_Carrier", size=(0.255, 0.048, 0.024),
                         location=(0.0, ym_c, z_sh + 0.048), bevel=0.005,
                         mat_name="forged_steel", col=col, parent=root_parent))
    objs.append(make_cylinder("Driveshaft_Center_UJoint", radius=0.039, depth=0.052, segments=16,
                              axis="Y", location=(0.0, ym_c - 0.042, z_sh),
                              mat_name="forged_steel", col=col, parent=root_parent))
    # Задняя эластичная муфта кардана на входе редуктора Mercedes!
    objs.append(make_hollow_cylinder("Driveshaft_Rear_HardyFlex", r_outer=0.058, r_inner=0.022,
                                     depth=0.030, segments=18, axis="Y", location=(0.0, yd + 0.210, zd),
                                     mat_name="rubber_black", col=col, parent=root_parent))

    # 2. МАССИВНЫЙ ЗАДНИЙ РЕДУКТОР MERCEDES HAG 210 (на задней оси Y = -1.520, Z = 0.344!)
    objs.append(make_cylinder("RearDiff_PinionSnout", radius=0.056, depth=0.148, segments=22,
                              axis="Y", location=(0.0, yd + 0.138, zd), bevel=0.006,
                              mat_name="cast_iron_block", col=col, parent=root_parent))
    objs.append(make_box("RearDiff_MainHousing", size=(0.245, 0.235, 0.210),
                         location=(0.0, yd, zd), bevel=0.038, bevel_segs=3,
                         mat_name="cast_iron_block", col=col, parent=root_parent))
    objs.append(make_box("RearDiff_FinnedAluCover", size=(0.225, 0.048, 0.198),
                         location=(0.0, yd - 0.128, zd), bevel=0.014,
                         mat_name="cast_aluminum", col=col, parent=root_parent))
    for kf in range(7):
        objs.append(make_box(f"RearDiff_CoolingFin_{kf+1}", size=(0.008, 0.024, 0.168),
                             location=(-0.072 + kf * 0.024, yd - 0.156, zd), bevel=0.002,
                             mat_name="cast_aluminum", col=col, parent=root_parent))
    objs.append(make_bevel_gear("RearDiff_CrownWheel", teeth=37, r_outer=0.090, r_inner=0.058,
                                height=0.024, bore=0.046, axis="X", location=(-0.046, yd, zd),
                                mat_name="machined_steel", col=col, parent=root_parent))
    objs.append(make_bevel_gear("RearDiff_PinionGear", teeth=13, r_outer=0.028, r_inner=0.018,
                                height=0.028, bore=0.012, axis="Y", location=(0.0, yd + 0.068, zd),
                                mat_name="machined_steel", col=col, parent=root_parent))
    # Выходные фланцы ШРУС слева и справа (стыкуются вплотную с задними полуосями ±0.165!)
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_cylinder(f"RearDiff_OutputStubShaft_{tag}", radius=0.018, depth=0.098, segments=18,
                                  axis="X", location=(side * 0.115, yd, zd),
                                  mat_name="machined_steel", col=col, parent=root_parent))
        objs.append(make_cylinder(f"RearDiff_OutputFlange_{tag}", radius=0.055, depth=0.022, segments=24,
                                  axis="X", location=(side * 0.148, yd, zd), bevel=0.003,
                                  mat_name="forged_steel", col=col, parent=root_parent))

    return objs


def build_drivetrain_and_gearbox(root_parent):
    """Собирает 5-АКПП Mercedes 722.6 с гидротрансформатором, карданный вал RWD и задний редуктор HAG 210."""
    col_gb = get_or_create_collection("08_Drivetrain_7226_5AT_RWD")
    _, tc_piv = _build_torque_converter_7226(col_gb, root_parent)
    _build_5at_7226_planetary_gearbox(col_gb, root_parent)
    _build_rwd_driveshaft_and_rear_differential(col_gb, root_parent)
    return tc_piv
