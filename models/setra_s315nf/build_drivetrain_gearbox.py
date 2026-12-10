# -*- coding: utf-8 -*-
"""
Автобусная 6-ступенчатая КПП ZF Ecomat / S 6-1600 с полным учебным разрезом (16_gearbox_cutaway.jpg!)
и короткий угловой карданный вал к заднему портальному мосту ZF AV 132:
- Продольное расположение прямо впереди маховика OM 457 hLA (X = -0.340, Y = -4.66..-3.62, Z = 0.545);
- Внутреннее устройство в разрезе:
  * Гидродинамический гидротрансформатор / демпфер (насос, турбина и статор с бронзовыми лопатками!);
  * 3 планетарных ряда ZF Ecomat (солнечные шестерни, водила с 3 сателлитами под 120°, коронные шестерни)
    + пакеты многодисковых фрикционных муфт с бронзовыми дисками;
  * Встроенный гидродинамический замедлитель ZF Intarder / Retarder (фирменный синий корпус ZF с ротором и статором!);
  * Нижний гидроблок управления (мехатроника с 6 латунными соленоидами переключения);
- Короткий угловой карданный вал с 2 крестовинами от выходного фланца КПП ZF к портальному мосту ZF AV 132!
"""

import math
import bpy

import specs as S
from geom_utils import (
    get_or_create_collection, make_empty,
    make_box, make_cylinder, make_hollow_cylinder, make_helical_gear,
)


def build_drivetrain_and_gearbox(root, eng_root, crank_piv):
    """Строит 6-ступенчатую автобусную КПП ZF Ecomat / S 6-1600 (в разрезе!) и угловой карданный вал."""
    col = get_or_create_collection("08_Drivetrain_Gearbox_ZF_Ecomat")
    xg = S.X_ENG          # -0.340 м
    zg = S.Z_CRANK_AXIS   #  0.545 м
    y0 = S.Y_GBX_REAR     # -4.660 м (стык с маховиком OM 457 hLA!)

    gbx_root = make_empty("Gearbox_ZF_Root", location=(xg, y0, zg), col=col, parent=root, size=0.08)

    # === 1. НАРУЖНЫЙ КОРПУС КПП ZF (скрывается на кадре разреза 16_gearbox_cutaway!) ===
    make_cylinder("Gearbox_Bellhousing", radius=0.242, depth=0.28, segments=32, axis="Y",
                  location=(0.0, 0.14, 0.0), r_top=0.205, mat_name="cast_aluminum", col=col, parent=gbx_root)
    make_cylinder("Gearbox_MainCase", radius=0.205, depth=0.56, segments=32, axis="Y",
                  location=(0.0, 0.56, 0.0), bevel=0.012, mat_name="cast_aluminum", col=col, parent=gbx_root)
    make_cylinder("Gearbox_RetarderCase", radius=0.222, depth=0.22, segments=32, axis="Y",
                  location=(0.0, 0.92, 0.0), bevel=0.016, mat_name="zf_blue_housing", col=col, parent=gbx_root)
    make_box("Gearbox_OilSump", size=(0.34, 0.64, 0.095),
             location=(0.0, 0.54, -0.215), bevel=0.015, mat_name="chassis_black", col=col, parent=gbx_root)
    # 2 силовые опоры КПП ZF к раме (0 floating!)
    for sx in (-0.22, 0.22):
        make_box(f"Gearbox_FrameMount_{sx:+.2f}", size=(0.09, 0.14, 0.28),
                 location=(sx, 0.62, -0.18), mat_name="chassis_frame_grey", col=col, parent=gbx_root)

    # === 2. ВНУТРЕННИЕ МЕХАНИЗМЫ КПП ZF (100% видны в разрезе 16_gearbox_cutaway!) ===
    make_cylinder("Gearbox_InputShaft", radius=0.028, depth=1.00, segments=22, axis="Y",
                  location=(0.0, 0.51, 0.0), mat_name="machined_steel", col=col, parent=gbx_root)
    make_cylinder("Gearbox_OutputFlange", radius=0.092, depth=0.034, segments=24, axis="Y",
                  location=(0.0, 1.055, 0.0), mat_name="machined_steel", col=col, parent=gbx_root)

    # 2A. ГИДРОТРАНСФОРМАТОР ZF (y = +0.06..+0.25)
    make_hollow_cylinder("Gearbox_TC_ImpellerRing", r_outer=0.185, r_inner=0.068, depth=0.056,
                         segments=32, axis="Y", location=(0.0, 0.10, 0.0),
                         mat_name="forged_steel", col=col, parent=gbx_root)
    make_hollow_cylinder("Gearbox_TC_TurbineRing", r_outer=0.178, r_inner=0.058, depth=0.056,
                         segments=32, axis="Y", location=(0.0, 0.20, 0.0),
                         mat_name="machined_steel", col=col, parent=gbx_root)
    make_cylinder("Gearbox_TC_StatorHub", radius=0.064, depth=0.050, segments=20, axis="Y",
                  location=(0.0, 0.15, 0.0), mat_name="synchro_bronze", col=col, parent=gbx_root)
    for k in range(14):
        a = 2.0 * math.pi * k / 14.0
        make_box(f"Gearbox_TC_Blade_{k}", size=(0.012, 0.068, 0.094),
                 location=(0.122 * math.cos(a), 0.15, 0.122 * math.sin(a)),
                 rotation=(0.0, a, 0.35), mat_name="synchro_bronze", col=col, parent=gbx_root)

    # 2B. 3 ПЛАНЕТАРНЫХ РЯДА + ПАКЕТЫ МНОГОДИСКОВЫХ ФРИКЦИОНОВ (6 передач ZF Ecomat!)
    planet_specs = [
        ("PlanetarySet1", 0.36, 22, 0.048, 16, 0.036, 0.142),
        ("PlanetarySet2", 0.55, 26, 0.056, 15, 0.034, 0.148),
        ("PlanetarySet3", 0.74, 20, 0.044, 18, 0.040, 0.144),
    ]
    for pname, yp, t_sun, r_sun, t_pl, r_pl, r_ring in planet_specs:
        make_helical_gear(f"Gearbox_{pname}_Sun", teeth=t_sun, pitch_radius=r_sun, width=0.046,
                          bore_radius=0.028, helix_deg=18.0, axis="Y", location=(0.0, yp, 0.0),
                          mat_name="machined_steel", col=col, parent=gbx_root, slices=2)
        r_orbit = r_sun + r_pl + 0.002
        make_hollow_cylinder(f"Gearbox_{pname}_CarrierPlate", r_outer=r_orbit + 0.018, r_inner=0.034,
                             depth=0.015, segments=28, axis="Y", location=(0.0, yp + 0.033, 0.0),
                             mat_name="forged_steel", col=col, parent=gbx_root)
        for pk in range(3):
            a = math.radians(pk * 120.0 + 30.0)
            px, pz = r_orbit * math.cos(a), r_orbit * math.sin(a)
            make_helical_gear(f"Gearbox_{pname}_Planet_{pk}", teeth=t_pl, pitch_radius=r_pl, width=0.042,
                              bore_radius=0.013, helix_deg=-18.0, axis="Y", location=(px, yp, pz),
                              mat_name="machined_steel", col=col, parent=gbx_root, slices=2)
            make_cylinder(f"Gearbox_{pname}_Pin_{pk}", radius=0.012, depth=0.070, segments=12, axis="Y",
                          location=(px, yp + 0.008, pz), mat_name="machined_steel", col=col, parent=gbx_root)
        make_hollow_cylinder(f"Gearbox_{pname}_RingGear", r_outer=r_ring + 0.018, r_inner=r_ring,
                             depth=0.046, segments=36, axis="Y", location=(0.0, yp, 0.0),
                             mat_name="forged_steel", col=col, parent=gbx_root)
        for dk in range(3):
            yd = yp - 0.074 + dk * 0.016
            mat_d = "synchro_bronze" if dk % 2 == 0 else "machined_steel"
            make_hollow_cylinder(f"Gearbox_{pname}_ClutchDisc_{dk}", r_outer=0.155, r_inner=0.098,
                                 depth=0.007, segments=32, axis="Y", location=(0.0, yd, 0.0),
                                 mat_name=mat_d, col=col, parent=gbx_root)

    # 2C. ВСТРОЕННЫЙ ГИДРОДИНАМИЧЕСКИЙ РЕТАРДЕР ZF INTARDER (y = +0.88..+0.98!)
    make_cylinder("Gearbox_Retarder_RotorDisk", radius=0.175, depth=0.034, segments=32, axis="Y",
                  location=(0.0, 0.90, 0.0), mat_name="machined_aluminum", col=col, parent=gbx_root)
    make_hollow_cylinder("Gearbox_Retarder_StatorRing", r_outer=0.178, r_inner=0.068, depth=0.030,
                         segments=32, axis="Y", location=(0.0, 0.96, 0.0),
                         mat_name="zf_blue_housing", col=col, parent=gbx_root)
    for k in range(16):
        a = 2.0 * math.pi * k / 16.0
        make_box(f"Gearbox_Retarder_Vane_{k}", size=(0.010, 0.050, 0.082),
                 location=(0.122 * math.cos(a), 0.93, 0.122 * math.sin(a)),
                 rotation=(0.0, a, -0.45), mat_name="machined_aluminum", col=col, parent=gbx_root)

    # 2D. Нижний гидроблок управления (мехатроника с 6 латунными соленоидами)
    make_box("Gearbox_Mechatronics_ValveBody", size=(0.25, 0.50, 0.050),
             location=(0.0, 0.54, -0.170), bevel=0.006,
             mat_name="machined_aluminum", col=col, parent=gbx_root)
    for k in range(6):
        make_cylinder(f"Gearbox_ShiftSolenoid_{k}", radius=0.015, depth=0.048, segments=14, axis="Z",
                      location=(0.078 * (1 if k % 2 == 0 else -1), 0.36 + k * 0.072, -0.194),
                      mat_name="synchro_bronze", col=col, parent=gbx_root)

    # === 3. КОРОТКИЙ УГЛОВОЙ КАРДАННЫЙ ВАЛ (КПП ZF Y=-3.605, Z=0.545 -> ПОРТАЛЬНЫЙ МОСТ ZF AV 132 Y=-3.030, Z=0.345!) ===
    p_start = (xg, S.Y_GBX_FRONT + 0.01, zg)
    p_end = (xg, S.Y_REAR_AXLE - 0.30, S.Z_PORTAL_DIFF)
    dy = p_end[1] - p_start[1]
    dz = p_end[2] - p_start[2]
    shaft_len = math.sqrt(dy * dy + dz * dz)
    pitch_ang = math.atan2(dz, dy)
    ym = 0.5 * (p_start[1] + p_end[1])
    zm = 0.5 * (p_start[2] + p_end[2])

    make_cylinder("Driveshaft_MainTube", radius=0.048, depth=shaft_len - 0.04, segments=24, axis="Y",
                  location=(xg, ym, zm), rotation=(pitch_ang, 0.0, 0.0),
                  mat_name="forged_steel", col=col, parent=root)
    for tag, pt in [("Rear", p_start), ("Front", p_end)]:
        make_box(f"Driveshaft_UJointYoke_{tag}", size=(0.110, 0.088, 0.110),
                 location=pt, bevel=0.014, mat_name="forged_steel", col=col, parent=root)
        make_cylinder(f"Driveshaft_UJointCrossX_{tag}", radius=0.017, depth=0.098, axis="X",
                      location=pt, mat_name="machined_steel", col=col, parent=root)
        make_cylinder(f"Driveshaft_UJointCrossZ_{tag}", radius=0.017, depth=0.098, axis="Z",
                      location=pt, mat_name="machined_steel", col=col, parent=root)
