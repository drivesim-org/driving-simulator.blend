# -*- coding: utf-8 -*-
"""
Гидростатическая трансмиссия вилочного погрузчика 2.5 т (`generic_forklift`, DS-FL25)
для учебного разреза `16_gearbox_cutaway.jpg` и подкапотного обзора `14_engine_bay.jpg`:
1. Аксиально-поршневой гидронасос переменной производительности с наклонной шайбой (Swashplate):
   - переходной колокол-фланец от маховика дизеля 2.2D;
   - ведущий вал (engine_crank_deg), наклонная шайба (18°) на цапфах + сервопоршень управления;
   - бронзовый вращающийся блок цилиндров с 7 полированными стальными поршнями и башмаками;
   - латунная распределительная плита + вспомогательный шестерёнчатый насос рабочей гидравлики!
2. 4 силовые гидравлические магистрали высокого давления (сталь + бронзовые фитинги) к передней оси!
3. 2 аксиально-поршневых гидромотора (левый и правый) внутри переднего ведущего моста!
4. 2 планетарных бортовых редуктора (солнечная шестерня + 3 сателлита на водиле + коронная шестерня
   с внутренними зубьями + пакет многодисковых мокрых тормозов)!
"""

import math
from mathutils import Vector

import specs as S
from geom_utils import (
    get_or_create_collection, make_empty,
    make_box, make_rod, make_cylinder, make_hollow_cylinder,
    make_helical_gear, make_ring_gear, make_tube_along_points,
)


def _build_axial_piston_unit(prefix, center_loc, axis_dir, r_barrel, barrel_len, n_pistons,
                             swash_deg, col, parent_static, parent_rot=None):
    """
    Строит детализированный аксиально-поршневой узел (насос или гидромотор):
    бронзовый цилиндровый блок, 7 стальных плунжеров переменной длины (по углу наклонной шайбы!),
    бронзовые сферические башмаки, наклонная шайба (Swashplate) и латунная распредплита!
    axis_dir = "Y" (продольный насос) или "X" (поперечные гидромоторы в переднем мосту).
    """
    cx, cy, cz = center_loc
    p_rot = parent_rot if parent_rot is not None else parent_static
    sw_rad = math.radians(swash_deg)
    r_pcd = r_barrel * 0.62

    # 1. Бронзовый цилиндровый барабан (блок цилиндров)
    make_cylinder(f"{prefix}_BronzeBarrel", radius=r_barrel, depth=barrel_len, segments=28,
                  axis=axis_dir, location=center_loc, bevel=0.005,
                  mat_name="hydraulic_bronze", col=col, parent=p_rot)

    # 2. 7 стальных поршней (плунжеров) с ходом, точно соответствующим наклону шайбы!
    for k in range(n_pistons):
        ang = 2.0 * math.pi * k / n_pistons
        ca, sa = math.cos(ang), math.sin(ang)
        # Смещение поршня от наклона шайбы
        stroke_off = r_pcd * math.tan(sw_rad) * sa
        p_len = barrel_len * 0.82
        if axis_dir == "Y":
            # Поршни выходят в сторону +Y к наклонной шайбе
            px = cx + r_pcd * ca
            pz = cz + r_pcd * sa
            py_end = cy + barrel_len * 0.5 + 0.036 + stroke_off
            py_mid = py_end - p_len * 0.5
            make_cylinder(f"{prefix}_Piston_{k+1}", radius=r_barrel * 0.165, depth=p_len, segments=14,
                          axis="Y", location=(px, py_mid, pz), bevel=0.002,
                          mat_name="hydraulic_chrome", col=col, parent=p_rot)
            # Бронзовый сферический башмак-скользун, упирающийся в наклонную шайбу
            make_cylinder(f"{prefix}_SlipperShoe_{k+1}", radius=r_barrel * 0.22, depth=0.012, segments=14,
                          axis="Y", location=(px, py_end, pz), rotation=(sw_rad, 0.0, 0.0),
                          mat_name="hydraulic_bronze", col=col, parent=p_rot)
        else:
            # Гидромоторы в мосту: ось X, поршни выходят к центру (или наружу в сторону +/-X)
            sgn_x = 1.0 if cx > 0 else -1.0
            py = cy + r_pcd * ca
            pz = cz + r_pcd * sa
            px_end = cx - sgn_x * (barrel_len * 0.5 + 0.024 + stroke_off)
            px_mid = px_end + sgn_x * (p_len * 0.5)
            make_cylinder(f"{prefix}_Piston_{k+1}", radius=r_barrel * 0.165, depth=p_len, segments=12,
                          axis="X", location=(px_mid, py, pz), bevel=0.002,
                          mat_name="hydraulic_chrome", col=col, parent=p_rot)
            make_cylinder(f"{prefix}_SlipperShoe_{k+1}", radius=r_barrel * 0.22, depth=0.009, segments=12,
                          axis="X", location=(px_end, py, pz),
                          rotation=(0.0, sgn_x * sw_rad, 0.0),
                          mat_name="hydraulic_bronze", col=col, parent=p_rot)

    # 3. Наклонная стальная шайба (Swashplate) + опорная латунная распредплита (Valve Plate)
    if axis_dir == "Y":
        sw_y = cy + barrel_len * 0.5 + 0.048
        make_cylinder(f"{prefix}_Swashplate", radius=r_barrel * 1.18, depth=0.022, segments=28,
                      axis="Y", location=(cx, sw_y, cz), rotation=(sw_rad, 0.0, 0.0), bevel=0.004,
                      mat_name="machined_steel", col=col, parent=parent_static)
        # Цапфы качания наклонной шайбы + сервопоршень управления сверху!
        make_cylinder(f"{prefix}_SwashTrunnion", radius=0.016, depth=r_barrel * 2.75, segments=16,
                      axis="X", location=(cx, sw_y, cz), mat_name="forged_steel", col=col, parent=parent_static)
        make_cylinder(f"{prefix}_ServoPiston", radius=0.024, depth=0.075, segments=16,
                      axis="Y", location=(cx, sw_y - 0.015, cz + r_barrel * 1.25), bevel=0.003,
                      mat_name="hydraulic_chrome", col=col, parent=parent_static)
        make_rod(f"{prefix}_ServoLink", (cx, sw_y + 0.015, cz + r_barrel * 1.25),
                 (cx, sw_y + 0.005, cz + r_barrel * 0.92), radius=0.009, segments=10,
                 mat_name="forged_steel", col=col, parent=parent_static)
        # Латунная распределительная плита на заднем торце барабана
        make_cylinder(f"{prefix}_ValvePlate", radius=r_barrel * 1.05, depth=0.016, segments=28,
                      axis="Y", location=(cx, cy - barrel_len * 0.5 - 0.010, cz), bevel=0.002,
                      mat_name="copper", col=col, parent=parent_static)
    else:
        sgn_x = 1.0 if cx > 0 else -1.0
        sw_x = cx - sgn_x * (barrel_len * 0.5 + 0.032)
        make_cylinder(f"{prefix}_Swashplate", radius=r_barrel * 1.15, depth=0.018, segments=24,
                      axis="X", location=(sw_x, cy, cz), rotation=(0.0, sgn_x * sw_rad, 0.0), bevel=0.003,
                      mat_name="machined_steel", col=col, parent=parent_static)
        make_cylinder(f"{prefix}_ValvePlate", radius=r_barrel * 1.04, depth=0.014, segments=24,
                      axis="X", location=(cx + sgn_x * (barrel_len * 0.5 + 0.008), cy, cz),
                      mat_name="copper", col=col, parent=parent_static)


def build_hydrostatic_transmission(root, crank_piv):
    """
    Строит полную гидростатическую трансмиссию в коллекции `07_Hydrostatic_Transmission`:
    аксиально-поршневой насос переменной производительности, насос рабочей гидравлики,
    4 силовые магистрали высокого давления, 2 гидромотора и 2 планетарных редуктора передней оси!
    """
    col = get_or_create_collection("07_Hydrostatic_Transmission")
    hydro_root = make_empty("Hydrostatic_Trans_Root", location=(0.0, 0.0, 0.0),
                            col=col, parent=root, size=0.10)

    yp, zp = S.Y_HYDRO_PUMP, S.Z_HYDRO_PUMP  # -0.090, 0.430
    yf, zf = S.Y_AXLE_F, S.Z_AXLE_F          # +0.275, 0.330

    # =========================================================================
    # 1. КОЛОКОЛ-ФЛАНЕЦ И ПРИВОДНОЙ ВАЛ ОТ МАХОВИКА ДИЗЕЛЯ 2.2D (Y = -0.30 .. +0.08)
    # =========================================================================
    # Съёмная передняя/верхняя часть колокола (скрывается на 16_gearbox_cutaway.jpg!)
    make_hollow_cylinder("Hydro_Bellhousing_Cutaway", r_outer=0.145, r_inner=0.125, depth=0.11,
                         segments=28, axis="Y", location=(0.0, -0.255, zp),
                         mat_name="hydro_housing_bluegrey", col=col, parent=hydro_root)
    # Эластичная шлицевая муфта на маховике + ведущий вал насоса (вращается от engine_crank_deg!)
    pump_rot = make_empty("Hydro_PumpShaft_Pivot", location=(0.0, yp, zp),
                          col=col, parent=hydro_root, size=0.07)
    make_cylinder("Hydro_InputShaft", radius=0.022, depth=0.40, segments=20, axis="Y",
                  location=(0.0, -0.015, 0.0), mat_name="machined_steel", col=col, parent=pump_rot)
    make_cylinder("Hydro_FlexCoupling", radius=0.078, depth=0.036, segments=22, axis="Y",
                  location=(0.0, -0.185, 0.0), bevel=0.005, mat_name="rubber_black", col=col, parent=pump_rot)

    # =========================================================================
    # 2. АКСИАЛЬНО-ПОРШНЕВОЙ ГИДРОНАСОС ПЕРЕМЕННОЙ ПРОИЗВОДИТЕЛЬНОСТИ (НАКЛОННАЯ ШАЙБА 18°!)
    # =========================================================================
    # Корпус насоса разделён: правая/нижняя стенки остаются фоном, левая/верхняя скрываются на cutaway!
    make_box("Hydro_PumpHousing_LeftCut", size=(0.048, 0.24, 0.22),
             location=(-0.095, yp, zp), bevel=0.012,
             mat_name="hydro_housing_bluegrey", col=col, parent=hydro_root)
    make_box("Hydro_PumpHousing_TopCut", size=(0.22, 0.24, 0.048),
             location=(0.0, yp, zp + 0.115), bevel=0.012,
             mat_name="hydro_housing_bluegrey", col=col, parent=hydro_root)
    make_box("Hydro_PumpHousing_RightBase", size=(0.052, 0.24, 0.21),
             location=(+0.098, yp, zp - 0.005), bevel=0.012,
             mat_name="hydro_housing_bluegrey", col=col, parent=hydro_root)
    make_box("Hydro_PumpHousing_BottomBase", size=(0.22, 0.24, 0.050),
             location=(0.0, yp, zp - 0.105), bevel=0.012,
             mat_name="hydro_housing_bluegrey", col=col, parent=hydro_root)

    # Внутренности аксиально-поршневого насоса (бронзовый барабан, 7 поршней, наклонная шайба 18°!)
    _build_axial_piston_unit(
        "HydroPump", center_loc=(0.0, -0.025, 0.0), axis_dir="Y",
        r_barrel=0.064, barrel_len=0.088, n_pistons=7, swash_deg=18.0,
        col=col, parent_static=pump_rot, parent_rot=pump_rot
    )
    # Дополнительно статический сервоблок управления (золотниковый клапан реверса сверху насоса)
    make_box("HydroPump_ControlValveBlock", size=(0.115, 0.125, 0.068),
             location=(+0.055, yp + 0.02, zp + 0.142), bevel=0.008,
             mat_name="cast_aluminum", col=col, parent=hydro_root)

    # Вспомогательный ТАНДЕМНЫЙ ШЕСТЕРЁНЧАТЫЙ НАСОС рабочей гидравлики мачты (спереди на Y = +0.075!)
    make_box("Hydro_WorkGearPump_CaseCut", size=(0.115, 0.072, 0.148),
             location=(0.0, yp + 0.165, zp - 0.02), bevel=0.010,
             mat_name="cast_aluminum", col=col, parent=hydro_root)
    make_helical_gear("Hydro_WorkPump_GearDrive", teeth=14, pitch_radius=0.028, width=0.036, bore_radius=0.014,
                      helix_deg=0.0, axis="Y", location=(0.0, yp + 0.165, zp),
                      mat_name="machined_steel", col=col, parent=hydro_root)
    make_helical_gear("Hydro_WorkPump_GearDriven", teeth=14, pitch_radius=0.028, width=0.036, bore_radius=0.014,
                      helix_deg=0.0, axis="Y", location=(0.0, yp + 0.165, zp - 0.056),
                      mat_name="hydraulic_bronze", col=col, parent=hydro_root)

    # =========================================================================
    # 3. 4 СИЛОВЫЕ ГИДРАВЛИЧЕСКИЕ МАГИСТРАЛИ ВЫСОКОГО ДАВЛЕНИЯ (НАСОС -> 2 ГИДРОМОТОРА!)
    # =========================================================================
    for sgn, side in ((-1, "L"), (1, "R")):
        for li, (dz_l, dy_l, lmat, ltag) in enumerate([
            (+0.032, -0.02, "machined_steel", "HighPress"),
            (-0.028, +0.01, "copper",         "Return"),
        ]):
            pts_line = [
                (sgn * 0.085, yp - 0.02 + dy_l, zp + dz_l),
                (sgn * 0.155, yp + 0.09,        zp + dz_l * 0.7),
                (sgn * 0.175, yf - 0.11,        zf + 0.055 + dz_l * 0.5),
                (sgn * 0.175, yf,               zf + dz_l * 0.8),
            ]
            make_tube_along_points(f"Hydro_MainLine_{side}_{ltag}", pts_line,
                                   radius=0.0105, segments=12, samples=18,
                                   mat_name=lmat, col=col, parent=hydro_root)
            # Бронзовые накидные гайки-фитинги на обоих концах магистрали!
            make_cylinder(f"Hydro_FittingPump_{side}_{ltag}", radius=0.016, depth=0.024, segments=6, axis="X",
                          location=(sgn * 0.095, yp - 0.02 + dy_l, zp + dz_l),
                          mat_name="hydraulic_bronze", col=col, parent=hydro_root)
            make_cylinder(f"Hydro_FittingMotor_{side}_{ltag}", radius=0.016, depth=0.024, segments=6, axis="Y",
                          location=(sgn * 0.175, yf - 0.075, zf + dz_l * 0.7),
                          mat_name="hydraulic_bronze", col=col, parent=hydro_root)

    # =========================================================================
    # 4. 2 АКСИАЛЬНО-ПОРШНЕВЫХ ГИДРОМОТОРА + 2 ПЛАНЕТАРНЫХ БОРТОВЫХ РЕДУКТОРА ПЕРЕДНЕЙ ОСИ!
    # =========================================================================
    # Центральный коллекторный блок-мост, соединяющий левый и правый гидромоторы в единую силовую ось!
    make_cylinder("HydroAxle_CenterManifold", radius=0.068, depth=0.22, segments=24, axis="X",
                  location=(0.0, yf, zf), bevel=0.006,
                  mat_name="hydro_housing_bluegrey", col=col, parent=hydro_root)

    for sgn, side in ((-1, "L"), (1, "R")):
        # 4.1. Аксиально-поршневой гидромотор колеса (X = ±0.175, Y = +0.275, Z = 0.330)
        xm = sgn * 0.175
        _build_axial_piston_unit(
            f"HydroMotor_{side}", center_loc=(xm, yf, zf), axis_dir="X",
            r_barrel=0.052, barrel_len=0.074, n_pistons=7, swash_deg=16.0,
            col=col, parent_static=hydro_root
        )
        # Выходной вал гидромотора к солнечному колесу планетарного редуктора
        make_cylinder(f"HydroMotor_OutShaft_{side}", radius=0.018, depth=0.24, segments=18, axis="X",
                      location=(sgn * 0.265, yf, zf), mat_name="machined_steel", col=col, parent=hydro_root)

        # 4.2. Пакет многодискового "мокрого" тормоза в масляной ванне (X = ±0.275)
        for di in range(4):
            xd = sgn * (0.255 + di * 0.012)
            make_hollow_cylinder(f"HydroWetBrake_Disc_{side}_{di+1}", r_outer=0.076, r_inner=0.028,
                                 depth=0.005, segments=24, axis="X",
                                 location=(xd, yf, zf),
                                 mat_name="friction_pad" if di % 2 == 0 else "machined_steel",
                                 col=col, parent=hydro_root)

        # 4.3. ПЛАНЕТАРНЫЙ БОРТОВОЙ РЕДУКТОР (X = ±0.355): Солнце + 3 Сателлита + Коронная шестерня!
        xp = sgn * 0.355
        # Солнечная шестерня на валу гидромотора
        make_helical_gear(f"Planetary_SunGear_{side}", teeth=16, pitch_radius=0.028, width=0.034, bore_radius=0.014,
                          helix_deg=0.0, axis="X", location=(xp, yf, zf),
                          mat_name="machined_steel", col=col, parent=hydro_root)
        # 3 сателлита на осях водила (120°) — бронзово-стальной контраст на cutaway!
        r_sat_orbit = 0.056
        for si in range(3):
            ang = math.radians(si * 120.0 + 30.0)
            sy = yf + r_sat_orbit * math.cos(ang)
            sz = zf + r_sat_orbit * math.sin(ang)
            make_helical_gear(f"Planetary_Satellite_{side}_{si+1}", teeth=15, pitch_radius=0.027, width=0.032,
                              bore_radius=0.010, helix_deg=0.0, axis="X", location=(xp, sy, sz),
                              mat_name="hydraulic_bronze", col=col, parent=hydro_root)
            make_cylinder(f"Planetary_SatPin_{side}_{si+1}", radius=0.010, depth=0.056, segments=14, axis="X",
                          location=(xp + sgn * 0.008, sy, sz), mat_name="machined_steel", col=col, parent=hydro_root)
        # Водило планетарного редуктора (соединяет 3 сателлита с выходным фланцем колеса!)
        make_cylinder(f"Planetary_CarrierFlange_{side}", radius=0.072, depth=0.018, segments=24, axis="X",
                      location=(xp + sgn * 0.032, yf, zf), bevel=0.003,
                      mat_name="forged_steel", col=col, parent=hydro_root)
        # Эпициклическая коронная шестерня с ВНУТРЕННИМИ зубьями!
        make_ring_gear(f"Planetary_RingGear_{side}", teeth=44, pitch_radius=0.086, outer_radius=0.104, width=0.038,
                       axis="X", location=(xp, yf, zf), mat_name="forged_steel", col=col, parent=hydro_root)
        # Выходная полуось к ступице колеса (гарантирует стык с FrontAxle_StubShaft -> 0 floating!)
        make_cylinder(f"Planetary_WheelOutput_{side}", radius=0.032, depth=0.10, segments=20, axis="X",
                      location=(xp + sgn * 0.068, yf, zf), mat_name="machined_steel", col=col, parent=hydro_root)

    return pump_rot
