# -*- coding: utf-8 -*-
"""
Автоматическая автобусная КПП (АКПП ZF Ecomat 5HP / Voith DIWA) с полным учебным разрезом
(кадр 16_gearbox_cutaway.jpg!) и короткий угловой карданный вал к заднему портальному мосту ZF AV 132:
- Продольное расположение прямо впереди маховика OM 906 hLA (X = -0.360, Y = -4.76..-3.72, Z = 0.540);
- Внутреннее устройство в разрезе:
  * Гидродинамический гидротрансформатор (насосное, турбинное и реакторное колёса с лопатками!);
  * 3 планетарных ряда Равиньо/Симпсона (солнечные шестерни, водила с 3 сателлитами в каждом ряду, коронные шестерни!);
  * Пакеты многодисковых фрикционных муфт с бронзовыми дисками;
  * Встроенный гидродинамический автобусный тормоз-замедлитель (РЕТАРДЕР Voith/ZF с ротором и статором!);
  * Нижний гидроблок управления (мехатроника с соленоидами переключения);
- Короткий угловой кардан с 2 крестовинами от выходного фланца АКПП к портальному мосту ZF AV 132!
"""

import math
import bpy

import specs as S
from geom_utils import (
    get_or_create_collection, make_empty,
    make_box, make_cylinder, make_hollow_cylinder, make_helical_gear,
)


def build_drivetrain_and_gearbox(root, eng_root, crank_piv):
    """Строит АКПП Voith DIWA / ZF Ecomat (в разрезе!) и угловой карданный вал к портальному мосту."""
    col = get_or_create_collection("08_Drivetrain_AutoGearbox_ZF_Voith")
    xg = S.X_ENG          # -0.360 м
    zg = S.Z_CRANK_AXIS   #  0.540 м
    y0 = S.Y_GBX_REAR     # -4.760 м (стык с маховиком OM 906)

    gbx_root = make_empty("Gearbox_Auto_Root", location=(xg, y0, zg), col=col, parent=root, size=0.08)

    # === 1. НАРУЖНЫЙ КОРПУС АКПП (скрывается на кадре разреза 16_gearbox_cutaway!) ===
    make_cylinder("Gearbox_Bellhousing", radius=0.228, depth=0.26, segments=32, axis="Y",
                  location=(0.0, 0.13, 0.0), r_top=0.195, mat_name="cast_aluminum", col=col, parent=gbx_root)
    make_cylinder("Gearbox_MainCase", radius=0.195, depth=0.56, segments=32, axis="Y",
                  location=(0.0, 0.54, 0.0), bevel=0.012, mat_name="cast_aluminum", col=col, parent=gbx_root)
    make_cylinder("Gearbox_RetarderCase", radius=0.215, depth=0.22, segments=32, axis="Y",
                  location=(0.0, 0.90, 0.0), bevel=0.016, mat_name="voith_red_housing", col=col, parent=gbx_root)
    make_box("Gearbox_OilSump", size=(0.32, 0.62, 0.09),
             location=(0.0, 0.52, -0.205), bevel=0.015, mat_name="chassis_black", col=col, parent=gbx_root)

    # === 2. ВНУТРЕННИЕ МЕХАНИЗМЫ АКПП (100% видны в разрезе 16_gearbox_cutaway!) ===
    # Главный входной и выходной валы
    make_cylinder("Gearbox_InputShaft", radius=0.026, depth=0.98, segments=22, axis="Y",
                  location=(0.0, 0.50, 0.0), mat_name="machined_steel", col=col, parent=gbx_root)
    make_cylinder("Gearbox_OutputFlange", radius=0.088, depth=0.032, segments=24, axis="Y",
                  location=(0.0, 1.045, 0.0), mat_name="machined_steel", col=col, parent=gbx_root)

    # 2A. ГИДРОДИНАМИЧЕСКИЙ ГИДРОТРАНСФОРМАТОР (Torque Converter, y = +0.06..+0.24)
    make_hollow_cylinder("Gearbox_TC_ImpellerRing", r_outer=0.175, r_inner=0.065, depth=0.055,
                         segments=32, axis="Y", location=(0.0, 0.09, 0.0),
                         mat_name="forged_steel", col=col, parent=gbx_root)
    make_hollow_cylinder("Gearbox_TC_TurbineRing", r_outer=0.168, r_inner=0.055, depth=0.055,
                         segments=32, axis="Y", location=(0.0, 0.19, 0.0),
                         mat_name="machined_steel", col=col, parent=gbx_root)
    # Реактор (статор) гидротрансформатора с бронзовыми лопатками
    make_cylinder("Gearbox_TC_StatorHub", radius=0.062, depth=0.048, segments=20, axis="Y",
                  location=(0.0, 0.14, 0.0), mat_name="synchro_bronze", col=col, parent=gbx_root)
    for k in range(12):
        a = 2.0 * math.pi * k / 12.0
        make_box(f"Gearbox_TC_Blade_{k}", size=(0.012, 0.065, 0.088),
                 location=(0.115 * math.cos(a), 0.14, 0.115 * math.sin(a)),
                 rotation=(0.0, a, 0.35), mat_name="synchro_bronze", col=col, parent=gbx_root)

    # 2B. 3 ПЛАНЕТАРНЫХ РЯДА + ПАКЕТЫ МНОГОДИСКОВЫХ ФРИКЦИОНОВ (y = +0.30..+0.78!)
    planet_specs = [
        ("PlanetarySet1", 0.34, 22, 0.046, 16, 0.034, 0.135),
        ("PlanetarySet2", 0.53, 26, 0.054, 15, 0.032, 0.142),
        ("PlanetarySet3", 0.72, 20, 0.042, 18, 0.038, 0.138),
    ]
    for pname, yp, t_sun, r_sun, t_pl, r_pl, r_ring in planet_specs:
        # Солнечная шестерня
        make_helical_gear(f"Gearbox_{pname}_Sun", teeth=t_sun, pitch_radius=r_sun, width=0.044,
                          bore_radius=0.026, helix_deg=18.0, axis="Y", location=(0.0, yp, 0.0),
                          mat_name="machined_steel", col=col, parent=gbx_root, slices=2)
        # Водило и 3 сателлита под 120°!
        r_orbit = r_sun + r_pl + 0.002
        make_hollow_cylinder(f"Gearbox_{pname}_CarrierPlate", r_outer=r_orbit + 0.018, r_inner=0.032,
                             depth=0.014, segments=28, axis="Y", location=(0.0, yp + 0.032, 0.0),
                             mat_name="forged_steel", col=col, parent=gbx_root)
        for pk in range(3):
            a = math.radians(pk * 120.0 + 30.0)
            px, pz = r_orbit * math.cos(a), r_orbit * math.sin(a)
            make_helical_gear(f"Gearbox_{pname}_Planet_{pk}", teeth=t_pl, pitch_radius=r_pl, width=0.040,
                              bore_radius=0.012, helix_deg=-18.0, axis="Y", location=(px, yp, pz),
                              mat_name="machined_steel", col=col, parent=gbx_root, slices=2)
            make_cylinder(f"Gearbox_{pname}_Pin_{pk}", radius=0.011, depth=0.068, segments=12, axis="Y",
                          location=(px, yp + 0.008, pz), mat_name="machined_steel", col=col, parent=gbx_root)
        # Коронная наружная шестерня-кольцо (открытая спереди для обзора!)
        make_hollow_cylinder(f"Gearbox_{pname}_RingGear", r_outer=r_ring + 0.018, r_inner=r_ring,
                             depth=0.044, segments=36, axis="Y", location=(0.0, yp, 0.0),
                             mat_name="forged_steel", col=col, parent=gbx_root)
        # Пакет фрикционов (чередующиеся бронзовые и стальные диски между планетарными рядами!)
        for dk in range(3):
            yd = yp - 0.072 + dk * 0.016
            mat_d = "synchro_bronze" if dk % 2 == 0 else "machined_steel"
            make_hollow_cylinder(f"Gearbox_{pname}_ClutchDisc_{dk}", r_outer=0.148, r_inner=0.095,
                                 depth=0.007, segments=32, axis="Y", location=(0.0, yd, 0.0),
                                 mat_name=mat_d, col=col, parent=gbx_root)

    # 2C. ВСТРОЕННЫЙ ГИДРОДИНАМИЧЕСКИЙ РЕТАРДЕР (тормоз-замедлитель автобусной АКПП, y = +0.86..+0.96!)
    make_cylinder("Gearbox_Retarder_RotorDisk", radius=0.168, depth=0.032, segments=32, axis="Y",
                  location=(0.0, 0.88, 0.0), mat_name="machined_aluminum", col=col, parent=gbx_root)
    make_hollow_cylinder("Gearbox_Retarder_StatorRing", r_outer=0.172, r_inner=0.065, depth=0.028,
                         segments=32, axis="Y", location=(0.0, 0.94, 0.0),
                         mat_name="voith_red_housing", col=col, parent=gbx_root)
    for k in range(16):
        a = 2.0 * math.pi * k / 16.0
        make_box(f"Gearbox_Retarder_Vane_{k}", size=(0.010, 0.048, 0.078),
                 location=(0.118 * math.cos(a), 0.91, 0.118 * math.sin(a)),
                 rotation=(0.0, a, -0.45), mat_name="machined_aluminum", col=col, parent=gbx_root)

    # 2D. Нижний гидроблок управления (Мехатроника с 6 латунными соленоидами переключения)
    make_box("Gearbox_Mechatronics_ValveBody", size=(0.24, 0.48, 0.048),
             location=(0.0, 0.52, -0.162), bevel=0.006,
             mat_name="machined_aluminum", col=col, parent=gbx_root)
    for k in range(6):
        make_cylinder(f"Gearbox_ShiftSolenoid_{k}", radius=0.015, depth=0.046, segments=14, axis="Z",
                      location=(0.075 * (1 if k % 2 == 0 else -1), 0.34 + k * 0.072, -0.185),
                      mat_name="synchro_bronze", col=col, parent=gbx_root)

    # === 3. КОРОТКИЙ УГЛОВОЙ КАРДАННЫЙ ВАЛ (АКПП Y=-3.715, Z=0.540 -> ПОРТАЛЬНЫЙ МОСТ ZF AV 132 Y=-2.865, Z=0.340!) ===
    p_start = (xg, S.Y_GBX_FRONT + 0.01, zg)
    p_end = (xg, S.Y_REAR_AXLE - 0.29, S.Z_PORTAL_DIFF)
    dy = p_end[1] - p_start[1]
    dz = p_end[2] - p_start[2]
    shaft_len = math.sqrt(dy * dy + dz * dz)
    pitch_ang = math.atan2(dz, dy)
    ym = 0.5 * (p_start[1] + p_end[1])
    zm = 0.5 * (p_start[2] + p_end[2])

    make_cylinder("Driveshaft_MainTube", radius=0.046, depth=shaft_len - 0.04, segments=24, axis="Y",
                  location=(xg, ym, zm), rotation=(pitch_ang, 0.0, 0.0),
                  mat_name="forged_steel", col=col, parent=root)
    # Передняя и задняя крестовины кардана (жёстко стыкуют АКПП и портальный дифференциал!)
    for tag, pt in [("Rear", p_start), ("Front", p_end)]:
        make_box(f"Driveshaft_UJointYoke_{tag}", size=(0.105, 0.085, 0.105),
                 location=pt, bevel=0.014, mat_name="forged_steel", col=col, parent=root)
        make_cylinder(f"Driveshaft_UJointCrossX_{tag}", radius=0.016, depth=0.095, axis="X",
                      location=pt, mat_name="machined_steel", col=col, parent=root)
        make_cylinder(f"Driveshaft_UJointCrossZ_{tag}", radius=0.016, depth=0.095, axis="Z",
                      location=pt, mat_name="machined_steel", col=col, parent=root)
