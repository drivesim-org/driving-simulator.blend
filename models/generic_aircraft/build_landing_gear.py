# -*- coding: utf-8 -*-
"""
Построение 3-стоечного неубираемого шасси лёгкого учебного самолёта (`generic_aircraft`):
1) Носовая управляемая телескопическая олео-стойка (Y = +3.140) с хромированным штоком,
   ножницами шлиц-шарнира (torque links), гидравлическим демпфером шимми (shimmy damper),
   рулевыми тягами, литой вилкой и авиационной шиной 5.00-5 (Ø0.36 м) — поворот по steer_angle_deg;
2) Две основные упругие рессорные стойки (Y = +1.080, колея 2.24 м) с рифлёными подножками,
   тормозными магистралями, авиационными шинами 6.00-6 (Ø0.42 м) с продольным протектором,
   разборными литыми дисками, стальными тормозными дисками и суппортами Cleveland!
"""

import math
import bmesh
from mathutils import Vector

import specs as S
from geom_utils import (
    get_or_create_collection,
    make_empty,
    make_loft_rings,
    make_box,
    make_beam,
    make_rod,
    make_cylinder,
    make_hollow_cylinder,
    make_tube_along_points,
    create_mesh_object,
)


def _make_aviation_tire(name, outer_r, rim_r, width, n_circ=44, col=None, parent=None):
    """
    Генерирует реалистичную авиационную шину (6.00-6 / 5.00-5) с баллонным профилем
    и 4 продольными водоотводными канавками (классический протектор авиашин!).
    Ось колеса = X.
    """
    hw = width * 0.5
    # Поперечный профиль шины: список (x_local, r_local) по часовой стрелке от внутреннего обода
    # Сверху делаем 4 чёткие продольные канавки (grooves) для музейного крупного плана!
    r_sh = outer_r - 0.010
    r_gr = outer_r - 0.0085  # глубина продольной канавки 8.5 мм
    r_mid = 0.5 * (rim_r + outer_r)
    prof = [
        (-hw * 0.72, rim_r - 0.004),
        (-hw * 0.90, rim_r + 0.014),
        (-hw * 1.00, r_mid),
        (-hw * 0.94, r_sh - 0.014),
        (-hw * 0.76, r_sh),
        # Протектор с 4 продольными канавками!
        (-hw * 0.58, outer_r),
        (-hw * 0.53, r_gr),
        (-hw * 0.45, r_gr),
        (-hw * 0.40, outer_r),
        (-hw * 0.22, outer_r),
        (-hw * 0.17, r_gr),
        (-hw * 0.09, r_gr),
        (-hw * 0.04, outer_r),
        (+hw * 0.04, outer_r),
        (+hw * 0.09, r_gr),
        (+hw * 0.17, r_gr),
        (+hw * 0.22, outer_r),
        (+hw * 0.40, outer_r),
        (+hw * 0.45, r_gr),
        (+hw * 0.53, r_gr),
        (+hw * 0.58, outer_r),
        (+hw * 0.76, r_sh),
        (+hw * 0.94, r_sh - 0.014),
        (+hw * 1.00, r_mid),
        (+hw * 0.90, rim_r + 0.014),
        (+hw * 0.72, rim_r - 0.004),
    ]

    bm = bmesh.new()
    rings = []
    for k in range(n_circ):
        ang = 2.0 * math.pi * k / n_circ
        ca, sa = math.cos(ang), math.sin(ang)
        ring = [bm.verts.new((px, pr * ca, pr * sa)) for (px, pr) in prof]
        rings.append(ring)
    n_p = len(prof)
    for k in range(n_circ):
        k2 = (k + 1) % n_circ
        for p in range(n_p):
            p2 = (p + 1) % n_p
            bm.faces.new((rings[k][p], rings[k][p2], rings[k2][p2], rings[k2][p]))
    return create_mesh_object(name, bm, mat_name="tire_rubber", col=col, parent=parent,
                              smooth=True, edge_split_deg=44.0)


def _make_aviation_wheel_assembly(name_prefix, outer_r, rim_r, width, is_main, side_sign, col, parent_spin):
    """Создаёт шину + разборный литой авиационный диск + 6 болтов + (для основных) тормозной диск!"""
    _make_aviation_tire(f"{name_prefix}_Tire", outer_r, rim_r, width, col=col, parent=parent_spin)

    # Разборный 2-половинчатый литой алюминиевый обод колеса
    make_hollow_cylinder(f"{name_prefix}_RimBarrel", r_outer=rim_r + 0.006, r_inner=rim_r - 0.018,
                         depth=width * 0.76, segments=32, axis="X",
                         mat_name="wheel_rim_silver", col=col, parent=parent_spin)
    # Центральный диск-ступица (слегка утоплен с внешней стороны, 6 стяжных болтов!)
    make_cylinder(f"{name_prefix}_HubWeb", radius=rim_r - 0.008, depth=width * 0.34, segments=32, axis="X",
                  mat_name="wheel_rim_silver", col=col, parent=parent_spin)
    make_cylinder(f"{name_prefix}_HubCap", radius=0.036 if is_main else 0.030, depth=width * 0.62,
                  segments=24, axis="X", bevel=0.005,
                  mat_name="aluminum_anodized", col=col, parent=parent_spin)

    # 6 стяжных болтов авиационного разборного диска + вентиляционные окна/рёбра
    bolt_r = rim_r * 0.66
    for k in range(6):
        ang = 2.0 * math.pi * k / 6.0
        by, bz = bolt_r * math.cos(ang), bolt_r * math.sin(ang)
        make_cylinder(f"{name_prefix}_RimBolt_{k}", radius=0.007, depth=width * 0.56, segments=8, axis="X",
                      location=(0.0, by, bz), mat_name="forged_steel", col=col, parent=parent_spin)
        # Литые спицы-рёбра на диске
        a_sp = ang + math.pi / 6.0
        make_box(f"{name_prefix}_RimSpoke_{k}", size=(width * 0.44, 0.016, rim_r * 0.55),
                 location=(0.0, rim_r * 0.56 * math.cos(a_sp), rim_r * 0.56 * math.sin(a_sp)),
                 rotation=(a_sp + math.pi * 0.5, 0.0, 0.0), bevel=0.003,
                 mat_name="wheel_rim_silver", col=col, parent=parent_spin)

    # Ниппель подкачки шины (с внешней стороны диска)
    out_x = (side_sign if is_main else 1) * (width * 0.24)
    make_cylinder(f"{name_prefix}_ValveStem", radius=0.005, depth=0.028, segments=10, axis="X",
                  location=(out_x, 0.0, rim_r * 0.78), mat_name="chrome", col=col, parent=parent_spin)

    # Стальной тормозной диск (только на основных колёсах 6.00-6, со стороны стойки -side_sign!)
    if is_main:
        disc_x = -side_sign * (width * 0.42)
        make_hollow_cylinder(f"{name_prefix}_BrakeDisc", r_outer=0.102, r_inner=0.036,
                             depth=0.014, segments=36, axis="X",
                             location=(disc_x, 0.0, 0.0),
                             mat_name="brake_disc_steel", col=col, parent=parent_spin)
        # Втулка крепления тормозного диска к ступице колеса (гарантирует контакт!)
        make_cylinder(f"{name_prefix}_BrakeDiscHat", radius=0.046, depth=0.056, segments=24, axis="X",
                      location=(-side_sign * (width * 0.28), 0.0, 0.0),
                      mat_name="forged_steel", col=col, parent=parent_spin)


def _build_nose_gear(root, col_gear):
    """
    Строит управляемую носовую телескопическую олео-стойку с демпфером шимми,
    ножницами шлиц-шарнира, литой вилкой и колесом 5.00-5 (Ø0.36 м).
    """
    pivots = {}
    y_ng = S.Y_NOSE_WHEEL
    z_ax = S.Z_NOSE_AXLE  # 0.180

    # 1. Верхний неподвижный корпус олео-амортизатора (входит в нижний капот и мотораму!)
    # Стойка слегка наклонена вперёд-вниз (кастор ~7°), но ось поворота делаем строго вертикальной
    # в точке (0, y_ng, 0.60) для чистого вращения без прецессии колеса относительно пола Z=0!
    make_cylinder("NoseGear_UpperOleoHousing", radius=0.044, depth=0.48, segments=24, axis="Z",
                  location=(0.0, y_ng, 0.840), bevel=0.006,
                  mat_name="paint_gear_leg", col=col_gear, parent=root)
    # Обтекатель выхода стойки из нижнего капота (Boot Fairing)
    make_cylinder("NoseGear_CowlBoot", radius=0.072, r_top=0.095, depth=0.14, segments=24, axis="Z",
                  location=(0.0, y_ng, 0.900), mat_name="rubber_seal_black", col=col_gear, parent=root)
    # Усиленный узел крепления стойки к силовому шпангоуту/мотораме
    make_box("NoseGear_UpperMountBlock", size=(0.14, 0.14, 0.09),
             location=(0.0, y_ng, 1.030), bevel=0.012,
             mat_name="engine_mount_steel", col=col_gear, parent=root)

    # ГОРИЗОНТАЛЬНЫЙ ГИДРАВЛИЧЕСКИЙ ДЕМПФЕР ШИММИ (Shimmy Damper — визитная карточка олео-стойки!)
    make_cylinder("NoseGear_ShimmyDamper_Body", radius=0.022, depth=0.19, segments=20, axis="X",
                  location=(+0.025, y_ng - 0.068, 0.645), bevel=0.004,
                  mat_name="brake_caliper_red", col=col_gear, parent=root)
    make_box("NoseGear_ShimmyDamper_Mount", size=(0.036, 0.080, 0.044),
             location=(+0.055, y_ng - 0.035, 0.645), bevel=0.005,
             mat_name="aluminum_anodized", col=col_gear, parent=root)

    # Рулевой воротник (Steering Collar) с 2 пружинными рулевыми тягами вверх в капот!
    make_cylinder("NoseGear_SteeringCollar", radius=0.056, depth=0.054, segments=24, axis="Z",
                  location=(0.0, y_ng, 0.720), mat_name="aluminum_anodized", col=col_gear, parent=root)
    for side, tag in ((-1, "L"), (1, "R")):
        make_rod(f"NoseGear_SteeringLink_{tag}",
                 (side * 0.052, y_ng - 0.020, 0.720),
                 (side * 0.140, S.Y_FIREWALL + 0.02, 0.860),
                 radius=0.008, segments=10, mat_name="chrome", col=col_gear, parent=root)

    # 2. ПОВОРОТНЫЙ УЗЕЛ НОСОВОЙ СТОЙКИ (Pivot_NoseGear_Steer -> поворачивается по steer_angle_deg!)
    piv_steer = make_empty("Pivot_NoseGear_Steer", location=(0.0, y_ng, 0.620),
                           col=col_gear, parent=root, size=0.14)
    pivots["NoseGear_Steer"] = piv_steer

    # Шток демпфера шимми, присоединённый к поворотной части
    make_cylinder("NoseGear_ShimmyDamper_Rod", radius=0.011, depth=0.14, segments=14, axis="X",
                  location=(-0.055, -0.068, 0.025), mat_name="chrome", col=col_gear, parent=piv_steer)
    make_box("NoseGear_ShimmyArm", size=(0.030, 0.088, 0.034),
             location=(-0.088, -0.036, 0.025), bevel=0.004,
             mat_name="aluminum_anodized", col=col_gear, parent=piv_steer)

    # Полированный хромированный телескопический шток олео-амортизатора!
    make_cylinder("NoseGear_ChromeOleoPiston", radius=0.030, depth=0.34, segments=28, axis="Z",
                  location=(0.0, 0.0, -0.105), mat_name="spinner_chrome", col=col_gear, parent=piv_steer)
    # Нижний воротник и верхний кронштейн ножниц шлиц-шарнира
    make_cylinder("NoseGear_LowerCollar", radius=0.046, depth=0.052, segments=24, axis="Z",
                  location=(0.0, 0.0, -0.255), bevel=0.005,
                  mat_name="paint_gear_leg", col=col_gear, parent=piv_steer)

    # НОЖНИЦЫ ШЛИЦ-ШАРНИРА (Torque Links — верхняя и нижняя серьги с шарнирным узлом сзади!)
    make_beam("NoseGear_TorqueLink_Upper", (0.0, -0.035, 0.020), (0.0, -0.145, -0.115),
              width=0.034, height=0.020, bevel=0.004,
              mat_name="aluminum_anodized", col=col_gear, parent=piv_steer)
    make_beam("NoseGear_TorqueLink_Lower", (0.0, -0.145, -0.115), (0.0, -0.038, -0.245),
              width=0.034, height=0.020, bevel=0.004,
              mat_name="aluminum_anodized", col=col_gear, parent=piv_steer)
    make_cylinder("NoseGear_TorqueLink_Pin", radius=0.013, depth=0.052, segments=16, axis="X",
                  location=(0.0, -0.145, -0.115), mat_name="chrome", col=col_gear, parent=piv_steer)

    # Литая двухсторонняя вилка носового колеса (охватывает колесо 5.00-5)
    z_axle_loc = z_ax - 0.620  # -0.440
    make_box("NoseGear_ForkCrown", size=(0.185, 0.088, 0.052),
             location=(0.0, 0.0, -0.275), bevel=0.012,
             mat_name="paint_gear_leg", col=col_gear, parent=piv_steer)
    for side, tag in ((-1, "L"), (1, "R")):
        make_beam(f"NoseGear_ForkArm_{tag}",
                  (side * 0.086, 0.0, -0.275),
                  (side * 0.088, -0.015, z_axle_loc),
                  width=0.026, height=0.048, bevel=0.006,
                  mat_name="paint_gear_leg", col=col_gear, parent=piv_steer)
    # Ось носового колеса + проушины буксировочного водила (tow bar lugs!)
    make_cylinder("NoseGear_AxleShaft", radius=0.018, depth=0.230, segments=20, axis="X",
                  location=(0.0, -0.015, z_axle_loc), mat_name="forged_steel", col=col_gear, parent=piv_steer)

    # Пивот вращения носового колеса (wheel_spin_deg!)
    piv_spin = make_empty("Pivot_Wheel_Nose_Spin", location=(0.0, -0.015, z_axle_loc),
                          col=col_gear, parent=piv_steer, size=0.10)
    pivots["Wheel_Nose_Spin"] = piv_spin
    _make_aviation_wheel_assembly("Wheel_Nose", S.NOSE_TIRE_R, S.NOSE_RIM_R, S.NOSE_TIRE_W,
                                  is_main=False, side_sign=1, col=col_gear, parent_spin=piv_spin)

    return pivots


def _build_main_landing_gear(root, col_gear):
    """
    Строит 2 упругие рессорные основные стойки шасси, силовой короб под кабиной,
    подножки посадки, тормозные трубки, дисковые тормоза Cleveland и колёса 6.00-6!
    """
    pivots = {}
    y_mg = S.Y_MAIN_WHEEL
    z_ax = S.Z_MAIN_AXLE  # 0.210

    # 1. Центральный силовой короб крепления основных рессор под полом кабины (Y = +1.080)
    make_box("MainGear_CarryThroughBox", size=(1.02, 0.24, 0.088),
             location=(0.0, y_mg, S.Z_BELLY + 0.025), bevel=0.012,
             mat_name="engine_mount_steel", col=col_gear, parent=root)

    for side, tag in ((-1, "L"), (1, "R")):
        # 2. Обтекатель выхода рессорной стойки из фюзеляжа
        make_box(f"MainGear_RootFairing_{tag}", size=(0.145, 0.230, 0.115),
                 location=(side * 0.510, y_mg, S.Z_BELLY + 0.022), bevel=0.024,
                 mat_name="paint_polar_white_smooth", col=col_gear, parent=root)

        # 3. Коническая упругая стальная рессорная стойка (лофт из 5 сечений с сужением вниз!)
        # От (side * 0.44, y_mg, 0.68) до (side * 0.99, y_mg, 0.21)
        leg_stations = [
            (0.44, 0.685, 0.135, 0.032),
            (0.56, 0.650, 0.130, 0.030),
            (0.74, 0.485, 0.112, 0.026),
            (0.92, 0.305, 0.094, 0.024),
            (1.005, z_ax, 0.084, 0.022),
        ]
        rings_leg = []
        for (ax, az, wy, th) in leg_stations:
            # Скруглённый плоский рессорный профиль (6 точек в сечении)
            hx = th * 0.5
            hy = wy * 0.5
            # Наклон нормали рессоры ~45°, строим в плоскости X-Z-Y чисто
            rings_leg.append([
                (side * (ax - hx), y_mg - hy * 0.85, az - hx),
                (side * (ax + hx), y_mg - hy * 0.85, az + hx),
                (side * (ax + hx), y_mg + hy * 0.85, az + hx),
                (side * (ax - hx), y_mg + hy * 0.85, az - hx),
            ])
        if side < 0:
            rings_leg.reverse()
        make_loft_rings(f"MainGear_SpringLeg_{tag}", rings_leg, closed_u=True, cap_start=True, cap_end=True,
                        mat_name="paint_gear_leg", col=col_gear, parent=root, edge_split_deg=35.0)

        # 4. Рифлёная антискользящая подножка посадки на стойке (хорошо видна на 11_door_card.jpg!)
        make_beam(f"MainGear_StepBracket_{tag}",
                  (side * 0.72, y_mg + 0.02, 0.49),
                  (side * 0.78, y_mg + 0.24, 0.45),
                  width=0.028, height=0.024, bevel=0.004,
                  mat_name="paint_gear_leg", col=col_gear, parent=root)
        make_box(f"MainGear_BoardingStep_{tag}", size=(0.135, 0.175, 0.024),
                 location=(side * 0.79, y_mg + 0.25, 0.450), bevel=0.005,
                 mat_name="step_antislip", col=col_gear, parent=root, box_uv_scale=4.0)

        # 5. Ось основного колеса, фланец крепления и ГИДРАВЛИЧЕСКИЙ ТОРМОЗНОЙ СУППОРТ CLEVELAND!
        ax_x = side * S.MAIN_HALF_TRACK
        make_box(f"MainGear_AxleMountPlate_{tag}", size=(0.034, 0.105, 0.105),
                 location=(side * 1.005, y_mg, z_ax), bevel=0.008,
                 mat_name="forged_steel", col=col_gear, parent=root)
        make_cylinder(f"MainGear_AxleSpindle_{tag}", radius=0.022, depth=0.220, segments=20, axis="X",
                      location=(side * (S.MAIN_HALF_TRACK - 0.045), y_mg, z_ax),
                      mat_name="forged_steel", col=col_gear, parent=root)

        # Гидравлический тормозной суппорт Cleveland (охватывает тормозной диск!)
        disc_world_x = side * (S.MAIN_HALF_TRACK - S.MAIN_TIRE_W * 0.42)
        make_box(f"MainGear_BrakeCaliper_{tag}", size=(0.062, 0.082, 0.112),
                 location=(disc_world_x, y_mg - 0.072, z_ax + 0.028), bevel=0.010,
                 mat_name="brake_caliper_red", col=col_gear, parent=root)
        # Тормозная скоба крепления суппорта к фланцу оси
        make_box(f"MainGear_BrakeTorquePlate_{tag}", size=(0.022, 0.115, 0.088),
                 location=(side * 1.022, y_mg - 0.036, z_ax + 0.015), bevel=0.005,
                 mat_name="aluminum_anodized", col=col_gear, parent=root)
        # Прокачной штуцер и гидролиния тормоза вдоль задней кромки рессоры к фюзеляжу!
        pts_bline = [
            (disc_world_x, y_mg - 0.075, z_ax + 0.065),
            (side * 0.96,  y_mg - 0.062, 0.285),
            (side * 0.74,  y_mg - 0.068, 0.495),
            (side * 0.54,  y_mg - 0.072, 0.655),
            (side * 0.46,  y_mg - 0.040, 0.680),
        ]
        make_tube_along_points(f"MainGear_BrakeLine_{tag}", pts_bline, radius=0.006,
                               segments=8, samples=18, mat_name="fuel_hose_braided",
                               col=col_gear, parent=root)

        # 6. Пивот вращения основного колеса 6.00-6 (`wheel_spin_deg`!)
        piv_spin = make_empty(f"Pivot_Wheel_M{tag}_Spin", location=(ax_x, y_mg, z_ax),
                              col=col_gear, parent=root, size=0.12)
        pivots[f"Wheel_M{tag}_Spin"] = piv_spin
        _make_aviation_wheel_assembly(f"Wheel_Main_{tag}", S.MAIN_TIRE_R, S.MAIN_RIM_R, S.MAIN_TIRE_W,
                                      is_main=True, side_sign=side, col=col_gear, parent_spin=piv_spin)

    return pivots


def build_landing_gear(root):
    """Строит полностью детализированное 3-стоечное шасси самолёта."""
    col_gear = get_or_create_collection("05_Landing_Gear_Brakes")
    pivots = {}
    pivots.update(_build_nose_gear(root, col_gear))
    pivots.update(_build_main_landing_gear(root, col_gear))
    return pivots
