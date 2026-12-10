# -*- coding: utf-8 -*-
"""
Низкая вынесенная вперёд 2-местная кабина водителя шасси (полностью БЕЗ СТЁКОЛ!),
передний/задний силовые бамперы с красно-белой штриховкой, оптика, табличка Driving School,
2 маячка, номер DS CR 500, стойка-ложемент стрелы и детальный интерьер кокпита 6×6
для 3-осного вездеходного автокрана 50 т (`generic_mobile_crane`).
"""

import math
import bpy
import bmesh
from mathutils import Vector

import specs as S
from geom_utils import (
    get_or_create_collection, make_empty, make_box, make_prism_x,
    make_cylinder, make_hollow_cylinder, make_beam, make_rod,
    make_tube_along_points, make_uv_plate, make_3d_text,
)


def _build_front_and_rear_bumpers(col, root):
    """Передний и задний силовые бамперы с красно-белой штриховкой, оптикой и номерами DS CR 500."""
    # =========================================================================
    # 1. ПЕРЕДНИЙ БАМПЕР (Y = +3.65..+3.90, Z = 0.62..1.04)
    # =========================================================================
    yf = S.Y_CHASSIS_FRONT
    # Центральный силовой стальной брус бампера (графит)
    make_box("Bumper_Front_Main", (2.48, 0.24, 0.42),
             location=(0.0, yf - 0.12, 0.83), bevel=0.016, mat_name="chassis_graphite", col=col, parent=root)
    # Соединительные силовые кронштейны к лонжеронам рамы
    for sx in (-1, 1):
        make_box(f"Bumper_Front_Mount_{sx:+d}", (0.24, 0.34, 0.34),
                 location=(sx * S.FRAME_HALF_W, yf - 0.26, 0.96), bevel=0.008,
                 mat_name="chassis_graphite", col=col, parent=root)

    # Красно-белая предупредительная штриховка по углам переднего бампера (спереди и сбоку!)
    for side, sname in ((-1, "L"), (+1, "R")):
        make_uv_plate(f"Bumper_Front_HazardF_{sname}", width=0.42, height=0.34, thickness=0.010,
                      facing="+Y", location=(side * 1.00, yf + 0.004, 0.83),
                      mat_name="hazard_red_white", col=col, parent=root)
        make_uv_plate(f"Bumper_Front_HazardS_{sname}", width=0.22, height=0.34, thickness=0.010,
                      facing="-X" if side < 0 else "+X", location=(side * 1.244, yf - 0.12, 0.83),
                      mat_name="hazard_red_white", col=col, parent=root)

    # Прямоугольные блок-фары в переднем бампере (левая и правая) + нижние ПТФ!
    for side, sname in ((-1, "L"), (+1, "R")):
        xh = side * 0.62
        # Корпус-ниша фары
        make_box(f"Headlight_Housing_{sname}", (0.35, 0.08, 0.165),
                 location=(xh, yf - 0.025, 0.89), bevel=0.008, mat_name="trim_black_matte", col=col, parent=root)
        # Хромированный отражатель основного света + яркая галогеновая лампа накаливания (выступают из ниши!)
        make_box(f"Headlight_ReflectorMain_{sname}", (0.20, 0.036, 0.125),
                 location=(xh - side * 0.055, yf + 0.012, 0.89), bevel=0.006, mat_name="mirror_chrome", col=col, parent=root)
        make_cylinder(f"Headlight_BulbMain_{sname}", radius=0.030, depth=0.032, segments=18, axis="Y",
                      location=(xh - side * 0.055, yf + 0.026, 0.89), mat_name="headlight_bulb", col=col, parent=root)
        # Рифлёный прозрачный рассеиватель основной фары
        make_box(f"Headlight_LensMain_{sname}", (0.21, 0.016, 0.130),
                 location=(xh - side * 0.055, yf + 0.042, 0.89), bevel=0.004, mat_name="glass_headlight", col=col, parent=root)
        # Боковая секция — объёмный оранжевый указатель поворота!
        make_box(f"Headlight_TurnLens_{sname}", (0.095, 0.040, 0.130),
                 location=(xh + side * 0.105, yf + 0.028, 0.89), bevel=0.006, mat_name="taillight_amber", col=col, parent=root)
        # Нижняя противотуманная фара (ПТФ)
        make_box(f"FogLight_Housing_{sname}", (0.165, 0.06, 0.088),
                 location=(xh - side * 0.03, yf - 0.01, 0.72), bevel=0.005, mat_name="trim_black_matte", col=col, parent=root)
        make_box(f"FogLight_Lens_{sname}", (0.138, 0.022, 0.068),
                 location=(xh - side * 0.03, yf + 0.022, 0.72), bevel=0.003, mat_name="worklight_lens", col=col, parent=root)

    # Центральный вырез под буксировочную/транспортную проушину крюка + красный шкворень!
    make_box("Bumper_Front_TowClevis", (0.22, 0.14, 0.13),
             location=(0.0, yf + 0.02, 0.70), bevel=0.008, mat_name="chassis_graphite", col=col, parent=root)
    make_cylinder("Bumper_Front_TowPin", radius=0.024, depth=0.19, segments=16,
                  location=(0.0, yf + 0.045, 0.70), bevel=0.004, mat_name="paint_safety_red", col=col, parent=root)

    # Немецкий передний номер DS CR 500 + рамка DriveSim.org · Heavy 50t
    make_box("LicensePlate_Front_Frame", (0.54, 0.018, 0.145),
             location=(0.0, yf + 0.005, 0.915), bevel=0.004, mat_name="trim_black_matte", col=col, parent=root)
    make_uv_plate("LicensePlate_Front_DSCR500", width=0.52, height=0.110, thickness=0.008,
                  facing="+Y", location=(0.0, yf + 0.015, 0.922),
                  mat_name="license_plate_de", col=col, parent=root)
    make_uv_plate("LicensePlate_Front_HolderText", width=0.48, height=0.024, thickness=0.006,
                  facing="+Y", location=(0.0, yf + 0.015, 0.855),
                  mat_name="plate_holder_drivesim", col=col, parent=root)

    # =========================================================================
    # 2. ЗАДНИЙ БАМПЕР (Y = -5.55..-5.30, Z = 0.64..1.08) + ЕВРОПЕЙСКАЯ ОПТИКА
    # =========================================================================
    yr = S.Y_CHASSIS_REAR
    make_box("Bumper_Rear_Main", (2.50, 0.24, 0.44),
             location=(0.0, yr + 0.12, 0.86), bevel=0.014, mat_name="chassis_graphite", col=col, parent=root)
    # Верхняя задняя перемычка-фартук под палубой (белая + синяя + шевронная штриховка!)
    make_box("Bumper_Rear_UpperApron", (2.48, 0.22, 0.34),
             location=(0.0, yr + 0.11, 1.24), bevel=0.010, mat_name="paint_white", col=col, parent=root)
    # Красно-белая шевронная предупредительная панель во всю ширину заднего бампера!
    make_uv_plate("Bumper_Rear_HazardChevron_L", width=0.72, height=0.22, thickness=0.012,
                  facing="-Y", location=(-0.86, yr - 0.002, 1.24),
                  mat_name="hazard_chevron", col=col, parent=root)
    make_uv_plate("Bumper_Rear_HazardChevron_R", width=0.72, height=0.22, thickness=0.012,
                  facing="-Y", location=(+0.86, yr - 0.002, 1.24),
                  mat_name="hazard_chevron", col=col, parent=root)
    # Фирменная табличка DriveSim Heavy 50t по центру задней стенки
    make_uv_plate("Rear_DriveSimHeavy_Decal", width=0.82, height=0.20, thickness=0.012,
                  facing="-Y", location=(0.0, yr - 0.002, 1.24),
                  mat_name="decal_turret_50t", col=col, parent=root)

    # Европейские 4-секционные задние блок-фонари (левый и правый) с защитными решётками!
    for side, sname in ((-1, "L"), (+1, "R")):
        xt = side * 0.90
        make_box(f"Taillight_Housing_{sname}", (0.50, 0.09, 0.16),
                 location=(xt, yr + 0.02, 0.86), bevel=0.008, mat_name="trim_black_matte", col=col, parent=root)
        # 4 секции: наружная поворотник (янтарь), стоп/габарит (красный), задний ход (белый), ПТФ/катафот (красный)
        secs = [
            (side * 0.175, 0.11, "taillight_amber", "Turn"),
            (side * 0.055, 0.12, "taillight_red",   "Brake"),
            (-side * 0.065, 0.10, "taillight_clear", "Reverse"),
            (-side * 0.175, 0.10, "taillight_red",   "Fog"),
        ]
        for dx, sw, mname, stag in secs:
            make_box(f"Taillight_{stag}_{sname}", (sw, 0.026, 0.125),
                     location=(xt + dx, yr - 0.022, 0.86), bevel=0.004, mat_name=mname, col=col, parent=root)
        # Защитная стальная решётка фонаря (3 горизонтальных прутка)
        for gz in (0.815, 0.860, 0.905):
            make_rod(f"Taillight_Guard_{sname}_{gz:.3f}", (xt - 0.24, yr - 0.040, gz),
                     (xt + 0.24, yr - 0.040, gz), radius=0.005, segments=8,
                     mat_name="chassis_graphite", col=col, parent=root)
        for gx in (-0.23, 0.0, +0.23):
            make_rod(f"Taillight_GuardV_{sname}_{gx:+.2f}", (xt + gx, yr - 0.040, 0.79),
                     (xt + gx, yr - 0.040, 0.93), radius=0.005, segments=8,
                     mat_name="chassis_graphite", col=col, parent=root)
            make_rod(f"Taillight_GuardMount_{sname}_{gx:+.2f}", (xt + gx, yr + 0.01, 0.86),
                     (xt + gx, yr - 0.040, 0.86), radius=0.006, segments=8,
                     mat_name="chassis_graphite", col=col, parent=root)
        # Задняя буксировочная проушина под бампером (внутри габарита yr!)
        make_box(f"Bumper_Rear_TowEye_{sname}", (0.09, 0.12, 0.11),
                 location=(side * 0.45, yr + 0.04, 0.72), bevel=0.008, mat_name="chassis_graphite", col=col, parent=root)

    # Задний госномер DS CR 500 + подсветка номера + рамка DriveSim.org
    make_box("LicensePlate_Rear_Frame", (0.54, 0.018, 0.145),
             location=(0.0, yr - 0.005, 0.885), bevel=0.004, mat_name="trim_black_matte", col=col, parent=root)
    make_uv_plate("LicensePlate_Rear_DSCR500", width=0.52, height=0.110, thickness=0.008,
                  facing="-Y", location=(0.0, yr - 0.015, 0.892),
                  mat_name="license_plate_de", col=col, parent=root)
    make_uv_plate("LicensePlate_Rear_HolderText", width=0.48, height=0.024, thickness=0.006,
                  facing="-Y", location=(0.0, yr - 0.015, 0.825),
                  mat_name="plate_holder_drivesim", col=col, parent=root)
    for lx in (-0.16, +0.16):
        make_box(f"LicensePlate_Rear_Lamp_{lx:+.2f}", (0.06, 0.036, 0.028),
                 location=(lx, yr - 0.022, 0.968), bevel=0.004, mat_name="trim_black_matte", col=col, parent=root)


def _build_carrier_cab_shell(col, root):
    """
    Низкая 2-местная вынесенная вперёд кабина водителя шасси (БЕЗ СТЁКОЛ!).
    Чистый белый + кобальтово-синие фирменные акценты + графитовый каркас.
    """
    hw = S.CAB_HALF_W
    yf = S.Y_CAB_FRONT     # +3.82
    yr = S.Y_CAB_REAR      # +2.10
    z_bot = S.Z_CAB_BOT    # 0.94
    z_fl  = S.Z_CAB_FLOOR  # 1.16
    z_blt = S.Z_CAB_BELT   # 1.72
    z_rfb = S.Z_CAB_ROOF_BOT  # 2.38
    z_rft = S.Z_CAB_ROOF_TOP  # 2.50

    # Пол и силовое основание кабины (стыкуется с рамой Z = 0.92..1.36!)
    make_box("Cab_FloorBase", (2.46, yf - yr - 0.06, 0.22),
             location=(0.0, 0.5 * (yf + yr), 0.5 * (z_bot + z_fl)), bevel=0.012,
             mat_name="chassis_graphite", col=col, parent=root)
    make_box("Cab_FloorMat", (2.34, yf - yr - 0.22, 0.022),
             location=(0.0, 0.5 * (yf + yr), z_fl + 0.011), bevel=0.004,
             mat_name="floor_rubber_mat", col=col, parent=root, uv_box_scale=2.0)

    # Передняя маска-обтекатель кабины (от Z=0.98 до Z=1.72, слегка наклонена вперёд, чисто белая!)
    front_prof = [
        (yf - 0.22, z_bot + 0.02),
        (yf + 0.04, z_bot + 0.06),
        (yf + 0.04, z_blt - 0.14),
        (yf - 0.04, z_blt + 0.01),
        (yf - 0.26, z_blt + 0.01),
    ]
    make_prism_x("Cab_FrontNose_White", front_prof, width_x=2.48, x_center=0.0, bevel=0.018,
                 mat_name="paint_white", col=col, parent=root)

    # Кобальтово-синяя фирменная трапециевидная декоративная решётка и чёрные ламели на носу кабины!
    make_box("Cab_FrontGrille_Frame", (1.68, 0.055, 0.42),
             location=(0.0, yf + 0.032, 1.38), bevel=0.012, mat_name="paint_cobalt_blue", col=col, parent=root)
    make_box("Cab_FrontGrille_Back", (1.56, 0.042, 0.34),
             location=(0.0, yf + 0.044, 1.38), bevel=0.006, mat_name="grille_black_mesh", col=col, parent=root)
    for k in range(5):
        gz = 1.25 + k * 0.062
        make_box(f"Cab_FrontGrille_Slat_{k}", (1.52, 0.022, 0.018),
                 location=(0.0, yf + 0.058, gz), bevel=0.003, mat_name="graphite_panel", col=col, parent=root)
    # Фирменный бейдж DriveSim Heavy над решёткой
    make_uv_plate("Cab_Front_DriveSimBadge", width=0.92, height=0.125, thickness=0.012,
                  facing="+Y", location=(0.0, yf + 0.052, 1.62),
                  mat_name="decal_cab_front", col=col, parent=root)

    # 2 стеклоочистителя у основания открытого ветрового проёма (без стекла — как у всей серии DriveSim!)
    for wx in (-0.42, +0.42):
        make_cylinder(f"Cab_WiperPivot_{wx:+.2f}", radius=0.016, depth=0.04, segments=12, axis="Y",
                      location=(wx, yf - 0.04, z_blt + 0.02), mat_name="trim_black_matte", col=col, parent=root)
        make_beam(f"Cab_WiperArm_{wx:+.2f}", (wx, yf - 0.02, z_blt + 0.02),
                  (wx + 0.42, yf - 0.08, z_blt + 0.08), width=0.016, height=0.016,
                  mat_name="trim_black_matte", col=col, parent=root)
        make_beam(f"Cab_WiperBlade_{wx:+.2f}", (wx + 0.24, yf - 0.06, z_blt + 0.07),
                  (wx + 0.62, yf - 0.09, z_blt + 0.09), width=0.012, height=0.022,
                  mat_name="rubber_black", col=col, parent=root)

    # Задняя стенка кабины (Y = +2.10, с двумя широкими задними оконными проёмами БЕЗ СТЁКОЛ!)
    make_box("Cab_RearWall_Lower", (2.48, 0.14, z_blt - z_bot),
             location=(0.0, yr + 0.07, 0.5 * (z_bot + z_blt)), bevel=0.012,
             mat_name="paint_white", col=col, parent=root)
    make_box("Cab_RearWall_CenterPillar", (0.28, 0.14, z_rfb - z_blt + 0.06),
             location=(0.0, yr + 0.07, 0.5 * (z_blt + z_rfb)), bevel=0.010,
             mat_name="paint_white", col=col, parent=root)
    make_box("Cab_RearWall_TopHeader", (2.48, 0.16, 0.14),
             location=(0.0, yr + 0.08, z_rfb - 0.03), bevel=0.010,
             mat_name="paint_white", col=col, parent=root)

    # Левая и правая боковые стенки каркаса (порог + передняя наклонная стойка A + задняя стойка B!)
    for side, sname in ((-1, "L"), (+1, "R")):
        xw = side * (hw - 0.045)
        # Порог двери + 2 встроенные ступеньки для входа в низкую кабину!
        make_box(f"Cab_Sill_{sname}", (0.12, yf - yr - 0.10, 0.16),
                 location=(xw, 0.5 * (yf + yr), z_fl - 0.04), bevel=0.008,
                 mat_name="chassis_graphite", col=col, parent=root)
        # Выступающая нижняя ступенька под порогом
        make_box(f"Cab_EntryStepBox_{sname}", (0.18, 0.68, 0.042),
                 location=(side * (hw - 0.06), +2.92, 0.68), bevel=0.006,
                 mat_name="step_checker_dark", col=col, parent=root, uv_box_scale=2.0)
        for sy_st in (+2.62, +3.22):
            make_beam(f"Cab_EntryStepStrap_{sname}_{sy_st:.2f}",
                      (side * (hw - 0.09), sy_st, 0.68), (side * (hw - 0.09), sy_st, z_fl - 0.04),
                      width=0.04, height=0.04, mat_name="chassis_graphite", col=col, parent=root)

        # Наклонная передняя стойка A (от носа +3.76 до крыши +3.48 -> фирменный скос кабины автокрана!)
        make_beam(f"Cab_PillarA_{sname}", (xw, yf - 0.06, z_blt - 0.04),
                  (xw, yf - 0.34, z_rfb + 0.04), width=0.095, height=0.115, bevel=0.010,
                  mat_name="paint_white", col=col, parent=root)
        # Чёрный резиновый уплотнитель лобового проёма вдоль стойки A
        make_beam(f"Cab_PillarA_Trim_{sname}", (xw - side * 0.048, yf - 0.06, z_blt - 0.02),
                  (xw - side * 0.048, yf - 0.34, z_rfb + 0.02), width=0.024, height=0.032, bevel=0.004,
                  mat_name="trim_black_matte", col=col, parent=root)

        # Задняя стойка B (за дверным проёмом, от Y=+2.10 до +2.44)
        make_box(f"Cab_PillarB_Lower_{sname}", (0.095, 0.36, z_blt - z_bot),
                 location=(xw, yr + 0.18, 0.5 * (z_bot + z_blt)), bevel=0.010,
                 mat_name="paint_white", col=col, parent=root)
        make_box(f"Cab_PillarB_Upper_{sname}", (0.095, 0.36, z_rfb - z_blt + 0.06),
                 location=(xw, yr + 0.18, 0.5 * (z_blt + z_rfb)), bevel=0.010,
                 mat_name="paint_white", col=col, parent=root)
        # Кобальтово-синяя акцентная полоса на задней стойке кабины
        make_box(f"Cab_PillarB_Stripe_{sname}", (0.016, 0.34, 0.16),
                 location=(side * (hw + 0.002), yr + 0.18, 1.38), bevel=0.004,
                 mat_name="paint_cobalt_blue", col=col, parent=root)
        # Боковая верхняя рейка крыши над дверью
        make_box(f"Cab_RoofRail_{sname}", (0.10, yf - yr - 0.36, 0.12),
                 location=(xw, 0.5 * (yr + yf - 0.32), z_rfb + 0.03), bevel=0.010,
                 mat_name="paint_white", col=col, parent=root)
        # Наружный вертикальный поручень входа за дверью
        make_rod(f"Cab_GrabHandle_{sname}", (side * (hw + 0.045), yr + 0.28, 1.18),
                 (side * (hw + 0.045), yr + 0.28, 1.88), radius=0.014, segments=12,
                 mat_name="trim_black_matte", col=col, parent=root)
        for gz in (1.20, 1.86):
            make_rod(f"Cab_GrabMount_{sname}_{gz:.2f}", (side * (hw - 0.02), yr + 0.28, gz),
                     (side * (hw + 0.045), yr + 0.28, gz), radius=0.012, segments=10,
                     mat_name="trim_black_matte", col=col, parent=root)

        # Выносные грузовые зеркала заднего вида (основное + широкоугольное!) на дуге у стойки A
        xm = side * (hw + 0.18)
        make_tube_along_points(
            f"Cab_MirrorArm_{sname}",
            [(side * hw, yf - 0.34, 2.30), (xm, yf - 0.26, 2.28),
             (xm, yf - 0.22, 1.72), (side * hw, yf - 0.12, 1.70)],
            radius=0.012, segments=10, samples=18, mat_name="trim_black_matte", col=col, parent=root
        )
        make_box(f"Cab_MirrorMain_Case_{sname}", (0.055, 0.18, 0.34),
                 location=(xm + side * 0.02, yf - 0.24, 2.04), bevel=0.010,
                 mat_name="trim_black_matte", col=col, parent=root)
        make_box(f"Cab_MirrorMain_Glass_{sname}", (0.012, 0.155, 0.31),
                 location=(xm + side * 0.02, yf - 0.33, 2.04), bevel=0.002,
                 mat_name="mirror_chrome", col=col, parent=root)
        make_box(f"Cab_MirrorWide_Case_{sname}", (0.050, 0.15, 0.16),
                 location=(xm + side * 0.02, yf - 0.23, 1.76), bevel=0.008,
                 mat_name="trim_black_matte", col=col, parent=root)
        make_box(f"Cab_MirrorWide_Glass_{sname}", (0.012, 0.13, 0.135),
                 location=(xm + side * 0.02, yf - 0.305, 1.76), bevel=0.002,
                 mat_name="mirror_chrome", col=col, parent=root)

    # Крыша низкой кабины водителя (Z = 2.38..2.50, строго НИЖЕ стрелы Z_BOOM_BOT = 2.78 м!)
    roof_prof = [
        (yr + 0.02, z_rfb),
        (yf - 0.30, z_rfb),
        (yf - 0.38, z_rft),
        (yr + 0.06, z_rft),
    ]
    make_prism_x("Cab_Roof_White", roof_prof, width_x=2.48, x_center=0.0, bevel=0.016,
                 mat_name="paint_white", col=col, parent=root)
    # Внутренняя светлая обивка потолка
    make_box("Cab_Headliner", (2.30, yf - yr - 0.44, 0.025),
             location=(0.0, 0.5 * (yr + yf - 0.32), z_rfb - 0.006), bevel=0.004,
             mat_name="cab_headliner", col=col, parent=root)
    # Кобальтово-синий наружный козырёк над лобовым проёмом
    make_box("Cab_SunVisor_Blue", (2.42, 0.18, 0.055),
             location=(0.0, yf - 0.26, z_rfb + 0.04), rotation=(0.30, 0.0, 0.0),
             bevel=0.008, mat_name="paint_cobalt_blue", col=col, parent=root)

    # КОМПАКТНАЯ ТАБЛИЧКА "Driving School" НА КРЫШЕ НИЖНЕЙ КАБИНЫ (строго под стрелой Z=2.50..2.65 < 2.78!)
    make_box("DrivingSchool_BasePedestal", (0.58, 0.12, 0.030),
             location=(0.0, yf - 0.48, z_rft + 0.010), bevel=0.005,
             mat_name="roof_sign_frame_blue", col=col, parent=root)
    make_box("DrivingSchool_Housing", (0.66, 0.09, 0.135),
             location=(0.0, yf - 0.48, z_rft + 0.088), bevel=0.010,
             mat_name="roof_sign_frame_blue", col=col, parent=root)
    make_uv_plate("DrivingSchool_Plate_Front", width=0.63, height=0.115, thickness=0.006,
                  facing="+Y", location=(0.0, yf - 0.432, z_rft + 0.088),
                  mat_name="roof_sign_driving_school", col=col, parent=root)
    make_uv_plate("DrivingSchool_Plate_Rear", width=0.63, height=0.115, thickness=0.006,
                  facing="-Y", location=(0.0, yf - 0.528, z_rft + 0.088),
                  mat_name="roof_sign_driving_school", col=col, parent=root)

    # 2 ОРАНЖЕВЫХ ПРОБЛЕСКОВЫХ МАЯЧКА ПО КРАЯМ КРЫШИ НИЖНЕЙ КАБИНЫ (далеко от стрелы, отлично видны!)
    for side, sname in ((-1, "L"), (+1, "R")):
        xb = side * 1.06
        yb = yf - 0.58
        make_cylinder(f"Cab_BeaconStem_{sname}", radius=0.022, depth=0.08, segments=16,
                      location=(xb, yb, z_rft + 0.03), mat_name="trim_black_matte", col=col, parent=root)
        make_cylinder(f"Cab_BeaconBase_{sname}", radius=0.072, depth=0.048, segments=22,
                      location=(xb, yb, z_rft + 0.085), bevel=0.006, mat_name="trim_black_matte", col=col, parent=root)
        make_cylinder(f"Cab_BeaconDome_{sname}", radius=0.068, r_top=0.056, depth=0.145, segments=24,
                      location=(xb, yb, z_rft + 0.178), bevel=0.014, mat_name="beacon_amber", col=col, parent=root)
        make_cylinder(f"Cab_BeaconReflector_{sname}", radius=0.038, depth=0.13, segments=16,
                      location=(xb, yb, z_rft + 0.145), mat_name="mirror_chrome", col=col, parent=root)

    # СТОЙКА-ЛОЖЕМЕНТ СТРЕЛЫ (Boom Rest) сразу за задней стенкой кабины (опора стрелы в транспортном положении!)
    y_rest = S.Y_CAB_REAR - 0.16   # +1.94
    for side, sname in ((-1, "L"), (+1, "R")):
        make_beam(f"BoomRest_Leg_{sname}", (side * 0.56, y_rest, S.Z_DECK_TOP - 0.04),
                  (side * 0.34, y_rest, 2.74), width=0.12, height=0.14, bevel=0.008,
                  mat_name="paint_cobalt_blue", col=col, parent=root)
        # Диагональный подкос назад на палубу
        make_beam(f"BoomRest_Brace_{sname}", (side * 0.56, y_rest - 0.42, S.Z_DECK_TOP - 0.02),
                  (side * 0.38, y_rest, 2.38), width=0.08, height=0.08, bevel=0.006,
                  mat_name="chassis_graphite", col=col, parent=root)
    # Верхняя П-образная колыбель-ложемент с толстыми резиновыми подушками (Z_top = 2.785 м -> контакт со стрелой!)
    make_box("BoomRest_CrossBeam", (0.86, 0.24, 0.12),
             location=(0.0, y_rest, 2.70), bevel=0.008, mat_name="paint_cobalt_blue", col=col, parent=root)
    for side, sname in ((-1, "L"), (+1, "R")):
        make_box(f"BoomRest_Cheek_{sname}", (0.09, 0.24, 0.26),
                 location=(side * 0.39, y_rest, 2.82), bevel=0.008, mat_name="paint_cobalt_blue", col=col, parent=root)
    make_box("BoomRest_RubberCushion", (0.68, 0.22, 0.055),
             location=(0.0, y_rest, 2.772), bevel=0.006, mat_name="rubber_black", col=col, parent=root)


def _build_carrier_cab_doors(col, root):
    """2 распашные двери нижней кабины (полностью БЕЗ стёкол!), пивоты Door_FL и Door_FR."""
    door_pivots = {}
    yf = S.Y_CAB_FRONT
    yr = S.Y_CAB_REAR
    z_fl = S.Z_CAB_FLOOR
    z_blt = S.Z_CAB_BELT
    z_rfb = S.Z_CAB_ROOF_BOT

    for side, sname, piv_pos in (
        (-1, "FL", S.PIVOT_CAB_DOOR_FL),
        (+1, "FR", S.PIVOT_CAB_DOOR_FR),
    ):
        piv = make_empty(f"Cab_Door_{sname}_Pivot", location=piv_pos, col=col, parent=root, size=0.12)
        door_pivots[f"Door_{sname}"] = piv

        # Локальные координаты двери относительно петли (петля у переднего края двери!)
        px, py, pz = piv_pos
        y_d_front = 0.02
        y_d_rear  = (yr + 0.36) - py   # ≈ -1.10 м (ширина двери 1.12 м!)
        d_len = y_d_front - y_d_rear
        y_mid = 0.5 * (y_d_front + y_d_rear)
        z_bot_l = (z_fl - 0.02) - pz
        z_blt_l = z_blt - pz
        z_top_l = (z_rfb - 0.02) - pz

        # Нижняя сплошная металлическая панель двери (белая!)
        make_box(f"Cab_Door_{sname}_OuterPanel", (0.068, d_len, z_blt_l - z_bot_l),
                 location=(0.0, y_mid, 0.5 * (z_bot_l + z_blt_l)), bevel=0.010,
                 mat_name="paint_white", col=col, parent=piv)
        # Фирменная кобальтово-синяя полоса и шильдик DriveSim Heavy · AT-50 6×6 на наружной стороне двери!
        make_box(f"Cab_Door_{sname}_BlueStripe", (0.012, d_len - 0.04, 0.16),
                 location=(side * 0.036, y_mid, 1.38 - pz), bevel=0.003,
                 mat_name="paint_cobalt_blue", col=col, parent=piv)
        make_uv_plate(f"Cab_Door_{sname}_Decal", width=0.72, height=0.16, thickness=0.006,
                      facing="-X" if side < 0 else "+X", location=(side * 0.040, y_mid, 1.56 - pz),
                      mat_name="decal_turret_50t", col=col, parent=piv)
        # Наружная ручка двери + замочная скважина
        make_box(f"Cab_Door_{sname}_ExtHandle", (0.032, 0.16, 0.042),
                 location=(side * 0.045, y_d_rear + 0.16, z_blt_l - 0.12), bevel=0.006,
                 mat_name="trim_black_matte", col=col, parent=piv)

        # Рамка верхнего оконного проёма двери (ПОЛНОСТЬЮ БЕЗ СТЕКЛА!)
        # 1. Передняя наклонная рамка двери (повторяет угол стойки A)
        make_beam(f"Cab_Door_{sname}_FrameF", (0.0, y_d_front, z_blt_l - 0.02),
                  (0.0, y_d_front - 0.26, z_top_l), width=0.046, height=0.052, bevel=0.006,
                  mat_name="paint_white", col=col, parent=piv)
        # 2. Задняя вертикальная рамка двери
        make_box(f"Cab_Door_{sname}_FrameR", (0.048, 0.055, z_top_l - z_blt_l + 0.04),
                 location=(0.0, y_d_rear + 0.028, 0.5 * (z_blt_l + z_top_l)), bevel=0.006,
                 mat_name="paint_white", col=col, parent=piv)
        # 3. Верхняя рамка оконного проёма
        make_box(f"Cab_Door_{sname}_FrameTop", (0.048, d_len - 0.24, 0.052),
                 location=(0.0, 0.5 * (y_d_rear + y_d_front - 0.24), z_top_l - 0.015), bevel=0.006,
                 mat_name="paint_white", col=col, parent=piv)

        # Внутренняя дверная карта (подлокотник, карман, поручень закрытия, ручка)
        make_box(f"Cab_Door_{sname}_InnerCard", (0.032, d_len - 0.08, z_blt_l - z_bot_l - 0.06),
                 location=(-side * 0.040, y_mid, 0.5 * (z_bot_l + z_blt_l)), bevel=0.006,
                 mat_name="interior_grey_plastic", col=col, parent=piv)
        make_box(f"Cab_Door_{sname}_Armrest", (0.065, 0.44, 0.065),
                 location=(-side * 0.068, y_mid - 0.08, z_blt_l - 0.16), bevel=0.010,
                 mat_name="interior_dash_dark", col=col, parent=piv)
        make_box(f"Cab_Door_{sname}_Pocket", (0.055, 0.56, 0.13),
                 location=(-side * 0.062, y_mid + 0.04, z_bot_l + 0.14), bevel=0.006,
                 mat_name="interior_dash_dark", col=col, parent=piv)

        # 2 силовые дверные петли (гарантируют контакт с каркасом стойки A в BVH!)
        for hz in (z_bot_l + 0.14, z_blt_l - 0.10):
            make_cylinder(f"Cab_Door_{sname}_Hinge_{hz:+.2f}", radius=0.016, depth=0.08, segments=12,
                          location=(side * 0.01, y_d_front + 0.01, hz), mat_name="chassis_graphite", col=col, parent=piv)

    return door_pivots


def _build_carrier_seat(name, loc, col, parent):
    """Строит комфортабельное пневмоподвесное кресло водителя/пассажира шасси 6×6."""
    x, y, z = loc
    # Пьедестал и гофра пневмоподвески
    make_box(f"{name}_BasePlate", (0.34, 0.36, 0.045), location=(x, y, z + 0.022),
             bevel=0.006, mat_name="chassis_graphite", col=col, parent=parent)
    for k in range(4):
        make_box(f"{name}_Bellow_{k}", (0.30 - (k % 2) * 0.02, 0.32 - (k % 2) * 0.02, 0.046),
                 location=(x, y, z + 0.065 + k * 0.042), bevel=0.008, mat_name="rubber_black", col=col, parent=parent)
    # Подушка сиденья с боковыми валиками
    make_box(f"{name}_CushionCenter", (0.38, 0.46, 0.11), location=(x, y + 0.02, z + 0.275),
             bevel=0.024, mat_name="seat_fabric", col=col, parent=parent, uv_box_scale=1.5)
    for sx in (-1, 1):
        make_box(f"{name}_CushionBolster_{sx:+d}", (0.095, 0.47, 0.13),
                 location=(x + sx * 0.215, y + 0.02, z + 0.295), bevel=0.022,
                 mat_name="seat_bolster_dark", col=col, parent=parent)
    # Анатомическая спинка с боковой поддержкой (эргономично откинута назад!) и подголовником
    make_box(f"{name}_BackrestCenter", (0.36, 0.11, 0.56),
             location=(x, y - 0.21, z + 0.59), rotation=(+0.14, 0.0, 0.0),
             bevel=0.024, mat_name="seat_fabric", col=col, parent=parent, uv_box_scale=1.5)
    for sx in (-1, 1):
        make_box(f"{name}_BackBolster_{sx:+d}", (0.09, 0.13, 0.54),
                 location=(x + sx * 0.205, y - 0.195, z + 0.59), rotation=(+0.14, 0.0, 0.0),
                 bevel=0.020, mat_name="seat_bolster_dark", col=col, parent=parent)
        # Откидной подлокотник
        make_box(f"{name}_Armrest_{sx:+d}", (0.065, 0.30, 0.055),
                 location=(x + sx * 0.265, y - 0.02, z + 0.52), bevel=0.012,
                 mat_name="seat_bolster_dark", col=col, parent=parent)
        make_box(f"{name}_ArmMount_{sx:+d}", (0.055, 0.05, 0.06),
                 location=(x + sx * 0.23, y - 0.16, z + 0.52), mat_name="chassis_graphite", col=col, parent=parent)
    # Подголовник на 2 хромированных стойках (прочно входят в откинутую назад спинку!)
    for sx in (-0.075, +0.075):
        make_cylinder(f"{name}_HeadrestPost_{sx:+.2f}", radius=0.010, depth=0.22, segments=10,
                      location=(x + sx, y - 0.25, z + 0.87), mat_name="chrome", col=col, parent=parent)
    make_box(f"{name}_Headrest", (0.26, 0.095, 0.17),
             location=(x, y - 0.25, z + 1.00), rotation=(+0.10, 0.0, 0.0),
             bevel=0.024, mat_name="seat_bolster_dark", col=col, parent=parent)


def _build_carrier_cockpit_interior(col, root):
    """
    Детальный интерьер нижней кабины водителя шасси 6×6 (для 10_cockpit.jpg и 12_seats_salon.jpg):
    - 2 подвесных кресла (водитель слева X=-0.62, пассажир справа X=+0.62);
    - торпедо во всю ширину с козырьком, светящейся приборкой 6×6 (3 оси и аутригеры!),
    - центральная панель кнопок блокировок дифференциалов 6×6 и управления режимами руления;
    - 4-спицевый грузовой руль на пивоте Steering_Wheel_Pivot;
    - педали, селектор КПП, кран ручника, верхняя полка с тахографом.
    """
    yf = S.Y_CAB_FRONT
    z_fl = S.Z_CAB_FLOOR

    # 1. Два подвесных пневмокресла
    _build_carrier_seat("CarrierSeat_Driver",    (-0.60, +2.64, z_fl), col, root)
    _build_carrier_seat("CarrierSeat_Passenger", (+0.60, +2.64, z_fl), col, root)

    # 2. Центральная межкресельная консоль с селектором АКПП 12-ступ и краном стояночного тормоза
    make_box("Carrier_CenterConsole", (0.44, 0.84, 0.40),
             location=(0.0, +2.92, z_fl + 0.20), bevel=0.016,
             mat_name="interior_dash_dark", col=col, parent=root)
    # Селектор АКПП/раздатки
    make_box("Carrier_GearBase", (0.14, 0.18, 0.045),
             location=(-0.09, +3.04, z_fl + 0.42), bevel=0.006, mat_name="trim_black_matte", col=col, parent=root)
    make_rod("Carrier_GearLever", (-0.09, +3.04, z_fl + 0.42), (-0.09, +3.06, z_fl + 0.62),
             radius=0.012, segments=12, mat_name="chrome", col=col, parent=root)
    make_cylinder("Carrier_GearKnob", radius=0.026, depth=0.075, segments=16,
                  location=(-0.09, +3.06, z_fl + 0.64), bevel=0.008, mat_name="interior_dash_dark", col=col, parent=root)
    # Кран стояночного пневмотормоза (красная рукоятка!)
    make_box("Carrier_ParkBrakeBase", (0.10, 0.12, 0.05),
             location=(+0.09, +2.98, z_fl + 0.42), bevel=0.005, mat_name="trim_black_matte", col=col, parent=root)
    make_rod("Carrier_ParkBrakeLever", (+0.09, +2.98, z_fl + 0.43), (+0.09, +2.92, z_fl + 0.56),
             radius=0.009, segments=10, mat_name="machined_steel", col=col, parent=root)
    make_box("Carrier_ParkBrakeHandle", (0.068, 0.042, 0.028),
             location=(+0.09, +2.91, z_fl + 0.57), bevel=0.005, mat_name="paint_safety_red", col=col, parent=root)

    # 3. Главная приборная панель-торпедо во всю ширину кабины (Y = +3.32..+3.68, Z = 1.54..1.86)
    make_box("Carrier_Dash_Main", (2.34, 0.40, 0.34),
             location=(0.0, yf - 0.34, z_fl + 0.52), bevel=0.022,
             mat_name="interior_dash_dark", col=col, parent=root)
    # Нижний фартук под торпедо (стыкуется с полом!)
    make_box("Carrier_Dash_LowerWall", (2.30, 0.24, 0.42),
             location=(0.0, yf - 0.24, z_fl + 0.22), bevel=0.012,
             mat_name="interior_grey_plastic", col=col, parent=root)
    # Козырёк приборного щитка перед водителем (X = -0.60)
    make_box("Carrier_GaugeHood", (0.72, 0.24, 0.28),
             location=(-0.60, yf - 0.42, z_fl + 0.74), bevel=0.018,
             mat_name="interior_dash_dark", col=col, parent=root)
    # Светящаяся приборка 6×6 (стоит НА лицевой стороне козырька, слегка наклонена вверх к водителю!)
    make_uv_plate("Carrier_GaugeCluster_Display", width=0.64, height=0.225, thickness=0.016,
                  facing="-Y", location=(-0.60, yf - 0.545, z_fl + 0.745),
                  rotation=(-0.14, 0.0, 0.0), mat_name="gauge_cluster_carrier", col=col, parent=root)

    # 4. Центральная наклонная панель кнопок блокировок дифференциалов 6×6, руления осей и аутригеров!
    make_box("Carrier_SwitchPanel_Housing", (0.64, 0.22, 0.26),
             location=(+0.04, yf - 0.43, z_fl + 0.72), rotation=(-0.14, 0.0, 0.12),
             bevel=0.014, mat_name="interior_dash_dark", col=col, parent=root)
    # 2 ряда по 6 рельефных кнопок с яркими LED-индикаторами (чётко выступают из лицевой грани к водителю!)
    led_mats = ["button_led_green", "button_led_blue", "button_led_green", "button_led_blue", "button_led_red", "button_led_green"]
    for row in range(2):
        for col_i in range(6):
            bx = -0.16 + col_i * 0.078
            bz = z_fl + 0.765 - row * 0.082
            # Лицевая грань корпуса при rot_x=-0.14, rot_z=+0.12:
            # y_face ≈ (yf - 0.54) + (bx - 0.04)*sin(0.12) + (bz - (z_fl+0.72))*sin(0.14)
            y_face = (yf - 0.538) + (bx - 0.04) * math.sin(0.12) + (bz - (z_fl + 0.72)) * math.sin(0.14)
            make_box(f"Carrier_DiffBtn_{row}_{col_i}", (0.048, 0.068, 0.048),
                     location=(bx, y_face + 0.012, bz), rotation=(-0.14, 0.0, 0.12), bevel=0.005,
                     mat_name="trim_black_matte", col=col, parent=root)
            make_box(f"Carrier_DiffLed_{row}_{col_i}", (0.036, 0.014, 0.016),
                     location=(bx, y_face - 0.022, bz + 0.010), rotation=(-0.14, 0.0, 0.12),
                     mat_name=led_mats[(col_i + row * 2) % len(led_mats)], col=col, parent=root)

    # 5. Пассажирский поручень и бардачок на правой стороне торпедо
    make_rod("Carrier_PassGrabBar", (+0.48, yf - 0.58, z_fl + 0.64),
             (+0.98, yf - 0.58, z_fl + 0.64), radius=0.016, segments=12,
             mat_name="trim_black_matte", col=col, parent=root)
    for gx in (+0.50, +0.96):
        make_rod(f"Carrier_PassGrabMount_{gx:.2f}", (gx, yf - 0.48, z_fl + 0.64),
                 (gx, yf - 0.58, z_fl + 0.64), radius=0.014, segments=10,
                 mat_name="trim_black_matte", col=col, parent=root)

    # 6. РУЛЕВАЯ КОЛОНКА И 4-СПИЦЕВЫЙ ГРУЗОВОЙ РУЛЬ (Steering_Wheel_Pivot!)
    make_rod("Carrier_SteerColumn_Tube", (-0.60, yf - 0.34, z_fl + 0.24),
             (-0.60, yf - 0.68, z_fl + 0.66), radius=0.042, segments=16,
             mat_name="trim_black_matte", col=col, parent=root)
    # Подрулевые переключатели (поворотники + моторный тормоз-ретардер)
    for sx in (-1, 1):
        make_rod(f"Carrier_SteerStalk_{sx:+d}", (-0.60, yf - 0.64, z_fl + 0.61),
                 (-0.60 + sx * 0.18, yf - 0.66, z_fl + 0.64), radius=0.008, segments=10,
                 mat_name="trim_black_matte", col=col, parent=root)

    # Пивот руля (родительский наклон + чистый дочерний пивот вращения строго вокруг локальной оси Y!)
    sw_tilt = math.radians(34.0)
    sw_tilt_piv = make_empty("Steering_Wheel_Tilt", location=(-0.60, yf - 0.70, z_fl + 0.68),
                             rotation=(sw_tilt, 0.0, 0.0), col=col, parent=root, size=0.08)
    sw_piv = make_empty("Steering_Wheel_Pivot", location=(0.0, 0.0, 0.0),
                        rotation=(0.0, 0.0, 0.0), col=col, parent=sw_tilt_piv, size=0.10)
    # Обод руля (Ø0.46 м, 36 сегментов тора в локальной плоскости X-Z, ось вращения Y!)
    r_rim = 0.23
    r_tube = 0.019
    pts_wheel = [(r_rim * math.cos(2 * math.pi * k / 32), 0.0, r_rim * math.sin(2 * math.pi * k / 32))
                 for k in range(32)]
    make_tube_along_points("Carrier_SteeringWheel_Rim", pts_wheel, radius=r_tube, segments=12, samples=36,
                           closed=True, cap_ends=False, mat_name="rubber_black", col=col, parent=sw_piv)
    # Ступица и 4 силовые спицы руля + синий фирменный значок по центру
    make_cylinder("Carrier_SteeringWheel_Hub", radius=0.078, depth=0.068, segments=24, axis="Y",
                  location=(0.0, 0.012, 0.0), bevel=0.012, mat_name="interior_dash_dark", col=col, parent=sw_piv)
    make_cylinder("Carrier_SteeringWheel_Emblem", radius=0.032, depth=0.012, segments=20, axis="Y",
                  location=(0.0, -0.024, 0.0), mat_name="paint_cobalt_blue", col=col, parent=sw_piv)
    for ang_deg in (200, 340, 245, 295):
        a = math.radians(ang_deg)
        make_beam(f"Carrier_SteeringSpoke_{ang_deg}", (0.0, 0.015, 0.0),
                  (r_rim * math.cos(a), 0.0, r_rim * math.sin(a)), width=0.028, height=0.024,
                  bevel=0.004, mat_name="interior_dash_dark", col=col, parent=sw_piv)

    # 7. Напольные педали водителя (газ, тормоз, замедлитель)
    for pname, px, pw, ph in [("Brake", -0.58, 0.075, 0.12), ("Accel", -0.45, 0.055, 0.16), ("Retarder", -0.71, 0.065, 0.10)]:
        make_rod(f"Carrier_PedalArm_{pname}", (px, yf - 0.36, z_fl + 0.04),
                 (px, yf - 0.44, z_fl + 0.22), radius=0.009, segments=10,
                 mat_name="forged_steel", col=col, parent=root)
        make_box(f"Carrier_PedalPad_{pname}", (pw, 0.018, ph),
                 location=(px, yf - 0.45, z_fl + 0.22), rotation=(0.45, 0.0, 0.0),
                 bevel=0.004, mat_name="rubber_black", col=col, parent=root)

    # 8. Верхняя консоль над лобовым проёмом (тахограф, радиостанция, 2 солнцезащитных козырька)
    make_box("Carrier_OverheadShelf", (2.26, 0.26, 0.11),
             location=(0.0, yf - 0.46, S.Z_CAB_ROOF_BOT - 0.06), bevel=0.010,
             mat_name="interior_grey_plastic", col=col, parent=root)
    make_box("Carrier_Tachograph", (0.22, 0.06, 0.07),
             location=(-0.56, yf - 0.58, S.Z_CAB_ROOF_BOT - 0.06), bevel=0.004,
             mat_name="trim_black_matte", col=col, parent=root)
    make_box("Carrier_CBRadio", (0.20, 0.06, 0.065),
             location=(0.0, yf - 0.58, S.Z_CAB_ROOF_BOT - 0.06), bevel=0.004,
             mat_name="trim_black_matte", col=col, parent=root)

    return sw_piv


def build_carrier_cab_and_interior(root):
    """Создаёт нижнюю 2-местную кабину водителя, бамперы, оптику, двери и интерьер 6×6."""
    col_cab = get_or_create_collection("01_Carrier_Cab_Exterior")
    col_int = get_or_create_collection("05_Carrier_Cab_Interior")
    _build_front_and_rear_bumpers(col_cab, root)
    _build_carrier_cab_shell(col_cab, root)
    door_pivots = _build_carrier_cab_doors(col_cab, root)
    sw_piv = _build_carrier_cockpit_interior(col_int, root)
    return door_pivots, sw_piv
