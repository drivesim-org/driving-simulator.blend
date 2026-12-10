# -*- coding: utf-8 -*-
"""
Корпус, массивный округлый чугунный противовес, откидной капот-сиденье,
боковые сервисные крышки, открытый 4-стоечный каркас безопасности ROPS (БЕЗ СТЁКОЛ!),
проблесковый маячок, табличка Driving School, оптика и деколи DriveSim Logistics
для вилочного погрузчика 2.5 т (`generic_forklift`, DS-FL25).
"""

import math
import bmesh
from mathutils import Vector

import specs as S
from geom_utils import (
    get_or_create_collection, make_empty, create_mesh_object, assign_planar_uv,
    make_box, make_beam, make_rod, make_cylinder, make_hollow_cylinder,
    make_extruded_polygon_2d, make_tube_along_points, make_uv_plate,
)


def _build_curved_counterweight(col, root):
    """
    Строит массивный округлый литой чугунный противовес (`Y = -0.96 .. -1.825`, `Z = 0.19 .. 1.07`)
    с глубокими колёсными арками под задние рулевые колёса (поворот до ±65°!),
    вентиляционной решёткой радиатора, вертикальной выхлопной трубой,
    буксировочным пальцем и контрастными жёлто-чёрными полосами безопасности!
    """
    # 1. ВЕРХНИЙ СПЛОШНОЙ МАССИВ ПРОТИВОВЕСА (выше задних колёс: Z = 0.62 .. 1.07)
    # План (X, Y) с плавной европейской округлой кормой!
    n_arc = 20
    pts_top = []
    # Правая передняя кромка -> боковина -> скруглённая корма -> левая боковина
    pts_top.append((+S.CW_HALF_W, S.Y_CW_FRONT))
    pts_top.append((+S.CW_HALF_W, -1.260))
    for i in range(n_arc + 1):
        # Дуга от 0° (+X) через -90° (-Y корма) до -180° (-X)
        ang = -math.pi * (i / n_arc)
        px = S.CW_HALF_W * math.cos(ang)
        py = -1.260 + 0.565 * math.sin(ang)  # -1.260 - 0.565 = -1.825 (точно Y_REAR_MOST!)
        pts_top.append((px, py))
    pts_top.append((-S.CW_HALF_W, -1.260))
    pts_top.append((-S.CW_HALF_W, S.Y_CW_FRONT))

    make_extruded_polygon_2d(
        "Counterweight_UpperBody", pts_top, depth=0.450, axis="Z", bevel=0.028,
        location=(0.0, 0.0, 0.845), mat_name="counterweight_graphite", col=col, parent=root
    )

    # 2. НИЖНЯЯ ЗАДНЯЯ ЮБКА ПРОТИВОВЕСА (позади задних колёс: Y = -1.65 .. -1.815, Z = 0.21 .. 0.65)
    # И центральный силовой блок между арками задних колёс (|X| <= 0.25, Y = -0.96 .. -1.78, Z = 0.28 .. 0.66)
    pts_low_rear = []
    for i in range(15):
        # Дуга кормы от -36° до -144° (позади задних рулевых колёс с запасом под поворот ±65°!)
        ang = math.radians(-38.0 - 104.0 * (i / 14.0))
        px = 0.530 * math.cos(ang)
        py = -1.275 + 0.535 * math.sin(ang)
        pts_low_rear.append((px, py))
    pts_low_rear.append((-0.24, -1.58))
    pts_low_rear.append((-0.24, S.Y_CW_FRONT))
    pts_low_rear.append((+0.24, S.Y_CW_FRONT))
    pts_low_rear.append((+0.24, -1.58))

    make_extruded_polygon_2d(
        "Counterweight_LowerSkirt", pts_low_rear, depth=0.440, axis="Z", bevel=0.022,
        location=(0.0, 0.0, 0.435), mat_name="counterweight_graphite", col=col, parent=root
    )

    # Скошенная нижняя защитная фаска противовеса (угол съезда на пандусах склада!)
    make_box("Counterweight_BottomBevel", size=(0.56, 0.20, 0.14),
             location=(0.0, -1.70, 0.255), rotation=(math.radians(24.0), 0.0, 0.0), bevel=0.016,
             mat_name="counterweight_graphite", col=col, parent=root)

    # Оранжевые декоративные накладки-щёки по бокам перехода кузова в противовес (узнаваемый акцент DriveSim!)
    for sgn, side in ((-1, "L"), (1, "R")):
        make_box(f"Counterweight_AmberCheek_{side}", size=(0.036, 0.34, 0.34),
                 location=(sgn * (S.CW_HALF_W - 0.005), -1.12, 0.85), bevel=0.012,
                 mat_name="paint_logistics_amber", col=col, parent=root)
        # Проушина для строповки краном сверху противовеса
        make_hollow_cylinder(f"Counterweight_LiftEye_{side}", r_outer=0.034, r_inner=0.018, depth=0.024,
                             segments=18, axis="X", location=(sgn * 0.36, -1.46, 1.072),
                             mat_name="forged_steel", col=col, parent=root)

    # 3. УТОПЛЕННАЯ ВЕНТИЛЯЦИОННАЯ РЕШЁТКА РАДИАТОРА (сверху и сзади в верхней палубе противовеса!)
    # Чёрный короб-ниша радиаторного выброса
    make_box("CW_RadGrille_FrameTop", size=(0.66, 0.30, 0.055),
             location=(0.0, -1.30, 1.062), bevel=0.008,
             mat_name="grille_black_mesh", col=col, parent=root)
    for k in range(7):
        yk = -1.18 - k * 0.040
        make_box(f"CW_RadLouver_Top_{k+1}", size=(0.62, 0.018, 0.042),
                 location=(0.0, yk, 1.075), rotation=(math.radians(-26.0), 0.0, 0.0), bevel=0.003,
                 mat_name="mast_graphite_steel", col=col, parent=root)

    # Задняя вертикальная решётка выброса горячего воздуха радиатора (на корме противовеса!)
    make_box("CW_RadGrille_RearFrame", size=(0.56, 0.055, 0.24),
             location=(0.0, -1.805, 0.87), bevel=0.008,
             mat_name="grille_black_mesh", col=col, parent=root)
    for k in range(6):
        zk = 0.775 + k * 0.038
        make_box(f"CW_RadLouver_Rear_{k+1}", size=(0.52, 0.030, 0.014),
                 location=(0.0, -1.820, zk), rotation=(math.radians(-20.0), 0.0, 0.0), bevel=0.002,
                 mat_name="mast_graphite_steel", col=col, parent=root)

    # 4. МАССИВНЫЙ БУКСИРОВОЧНЫЙ ПАЛЕЦ (TOWING PIN) В ЦЕНТРАЛЬНОЙ НИШЕ ПРОТИВОВЕСА!
    make_box("CW_TowPocket_Top", size=(0.14, 0.11, 0.032),
             location=(0.0, -1.788, 0.592), bevel=0.006,
             mat_name="chassis_cast_iron", col=col, parent=root)
    make_box("CW_TowPocket_Bot", size=(0.14, 0.11, 0.032),
             location=(0.0, -1.788, 0.440), bevel=0.006,
             mat_name="chassis_cast_iron", col=col, parent=root)
    for sgn, side in ((-1, "L"), (1, "R")):
        make_box(f"CW_TowPocket_Wall_{side}", size=(0.028, 0.11, 0.18),
                 location=(sgn * 0.062, -1.788, 0.516), bevel=0.004,
                 mat_name="chassis_cast_iron", col=col, parent=root)
    # Стальной шкворень Ø32 мм + верхнее жёлтое кольцо-ручка для быстрого вынимания пальца
    make_cylinder("CW_TowingPin_Shaft", radius=0.017, depth=0.22, segments=20, axis="Z",
                  location=(0.0, -1.808, 0.520), bevel=0.003,
                  mat_name="machined_steel", col=col, parent=root)
    make_cylinder("CW_TowingPin_Collar", radius=0.028, depth=0.020, segments=20, axis="Z",
                  location=(0.0, -1.808, 0.618), bevel=0.003,
                  mat_name="forged_steel", col=col, parent=root)
    make_hollow_cylinder("CW_TowingPin_Ring", r_outer=0.032, r_inner=0.018, depth=0.014, segments=20,
                         axis="Y", location=(0.0, -1.812, 0.652),
                         mat_name="safety_yellow", col=col, parent=root)

    # 5. ВЕРТИКАЛЬНАЯ ВЫХЛОПНАЯ ТРУБА ВВЕРХУ ПРОТИВОВЕСА (справа сзади с перфорированным экраном!)
    pts_exh = [
        (0.28, -1.48, 0.88),   # уходит внутрь противовеса к глушителю
        (0.28, -1.52, 1.08),
        (0.28, -1.53, 1.38),
        (0.30, -1.58, 1.48),
        (0.32, -1.65, 1.50),   # скошенный выхлопной патрубок назад-наружу
    ]
    make_tube_along_points("CW_Exhaust_VerticalPipe", pts_exh, radius=0.025, segments=18, samples=26,
                           mat_name="exhaust_matte_black", col=col, parent=root)
    # Хромированный/стальной перфорированный теплозащитный кожух вокруг вертикальной трубы
    make_hollow_cylinder("CW_Exhaust_HeatShield", r_outer=0.038, r_inner=0.034, depth=0.30, segments=20,
                         axis="Z", location=(0.28, -1.525, 1.24),
                         mat_name="chassis_dark_steel", col=col, parent=root)
    make_cylinder("CW_Exhaust_BaseFlange", radius=0.052, depth=0.022, segments=20, axis="Z",
                  location=(0.28, -1.520, 1.072), bevel=0.004,
                  mat_name="chassis_cast_iron", col=col, parent=root)

    # 6. КОНТРАСТНЫЕ ЖЁЛТО-ЧЁРНЫЕ ПОЛОСЫ БЕЗОПАСНОСТИ (HAZARD STRIPES) ПО ПЕРИМЕТРУ ПРОТИВОВЕСА!
    # 5 фасетчатых пластин, точно повторяющих дугу кормы противовеса (без зазоров!)
    strip_arcs = [
        (-52.0, -72.0),
        (-72.0, -90.0),
        (-90.0, -108.0),
        (-108.0, -128.0),
    ]
    for si, (a1, a2) in enumerate(strip_arcs):
        am = math.radians(0.5 * (a1 + a2))
        da = abs(math.radians(a2 - a1))
        rad_x, rad_y = 0.538, 0.542
        px = rad_x * math.cos(am)
        py = -1.275 + rad_y * math.sin(am)
        # Касательный вектор к эллипсу
        tx = -rad_x * math.sin(am)
        ty =  rad_y * math.cos(am)
        seg_w = math.hypot(tx, ty) * da * 1.04
        yaw = math.atan2(ty, tx)
        make_uv_plate(
            f"CW_HazardStripe_Rear_{si+1}", width=seg_w, height=0.115, thickness=0.014,
            facing="-Y", location=(px, py, 0.355), rotation=(0.0, 0.0, yaw + math.pi),
            mat_name="hazard_stripes", col=col, parent=root, u_scale=0.55
        )
    # Боковые жёлто-чёрные полосы предупреждения на верхних боковинах противовеса (над задними колёсами!)
    for sgn, side in ((-1, "L"), (1, "R")):
        make_uv_plate(
            f"CW_HazardStripe_Side_{side}", width=0.38, height=0.090, thickness=0.012,
            facing="+X" if sgn > 0 else "-X",
            location=(sgn * (S.CW_HALF_W + 0.002), -1.25, 0.695),
            mat_name="hazard_stripes", col=col, parent=root, u_scale=1.1
        )
        # Задние красные катафоты по углам противовеса
        make_box(f"CW_RearReflector_{side}", size=(0.085, 0.018, 0.036),
                 location=(sgn * 0.32, -1.76, 0.69), rotation=(0.0, 0.0, sgn * math.radians(-26.0)),
                 bevel=0.004, mat_name="taillight_red", col=col, parent=root)

    # Задняя фирменная шильда "DriveSim Logistics · DS-FL25 · 2500 kg" прямо над буксировочным пальцем!
    make_uv_plate(
        "CW_RearBadge_DriveSim", width=0.52, height=0.105, thickness=0.014,
        facing="-Y", location=(0.0, -1.823, 0.720),
        mat_name="decal_counterweight", col=col, parent=root
    )


def _build_monocoque_body(col, root):
    """
    Строит янтарно-оранжевый корпус-монокок, передние крылья, ступеньку входа,
    приборный щиток, откидной капот-сиденье (`Hood_Seat_Pivot`) и сервисные крышки (`Door_FR`).
    """
    # 1. ПРАВАЯ БОКОВИНА КОРПУСА (интегрированный гидробак + переднее крыло + брызговик)
    # Профиль (Y, Z) боковины справа (+X)
    pts_side_r = [
        (S.Y_CW_FRONT + 0.02, 0.165),
        (-0.080, 0.165),              # передняя граница между колёсами
        (-0.080, 0.665),              # вырез арки переднего колеса
        (+0.390, 0.690),              # верх переднего крыла
        (+0.420, 0.785),              # нос переднего крыла
        (+0.220, 0.895),              # стык со стойкой A ROPS
        (-0.180, 0.895),
        (-0.960, 0.940),              # стык с противовесом
    ]
    make_extruded_polygon_2d(
        "Body_SideTank_R", pts_side_r, depth=0.220, axis="X", bevel=0.016,
        location=(+0.455, 0.0, 0.0), mat_name="paint_logistics_amber", col=col, parent=root
    )
    # Широкое переднее крыло справа (выходит на габаритную ширину +0.590 м!)
    make_box("Body_FrontFender_R", size=(0.245, 0.56, 0.065),
             location=(+0.468, +0.18, 0.725), rotation=(math.radians(-6.0), 0.0, 0.0), bevel=0.014,
             mat_name="paint_logistics_amber", col=col, parent=root)
    make_box("Body_FrontMudflap_R", size=(0.21, 0.025, 0.24),
             location=(+0.485, -0.09, 0.57), bevel=0.004,
             mat_name="rubber_black", col=col, parent=root)

    # 2. ЛЕВАЯ БОКОВИНА КОРПУСА (топливный бак + НИША СТУПЕНЬКИ ВХОДА ОПЕРАТОРА + переднее крыло!)
    # Задняя часть левой боковины (топливный бак: Y = -0.96 .. -0.39)
    pts_side_l_rear = [
        (S.Y_CW_FRONT + 0.02, 0.165),
        (-0.390, 0.165),
        (-0.390, 0.900),
        (-0.960, 0.940),
    ]
    make_extruded_polygon_2d(
        "Body_SideTank_L", pts_side_l_rear, depth=0.220, axis="X", bevel=0.016,
        location=(-0.455, 0.0, 0.0), mat_name="paint_logistics_amber", col=col, parent=root
    )
    # Ступенька входа слева (Y = -0.39 .. -0.07, Z = 0.315): нижний порог + противоскользящая рифлёная ступенька!
    make_box("Body_EntryStep_Base_L", size=(0.24, 0.34, 0.145),
             location=(-0.445, -0.23, 0.232), bevel=0.010,
             mat_name="chassis_dark_steel", col=col, parent=root)
    make_box("Body_EntryStep_Plate_L", size=(0.22, 0.32, 0.024),
             location=(-0.455, -0.23, S.Z_STEP), bevel=0.005,
             mat_name="step_checker_steel", col=col, parent=root, box_uv_scale=3.0)
    # Задняя стенка ниши ступеньки + верхняя порожковая накладка
    make_box("Body_EntryStep_InnerWall_L", size=(0.04, 0.36, 0.28),
             location=(-0.345, -0.23, 0.41), bevel=0.006,
             mat_name="paint_logistics_amber", col=col, parent=root)
    # Передняя часть левой боковины + широкое переднее крыло слева (-0.590 м!)
    make_box("Body_FrontPillarBase_L", size=(0.22, 0.36, 0.24),
             location=(-0.455, +0.09, 0.77), bevel=0.014,
             mat_name="paint_logistics_amber", col=col, parent=root)
    make_box("Body_FrontFender_L", size=(0.245, 0.56, 0.065),
             location=(-0.468, +0.18, 0.725), rotation=(math.radians(-6.0), 0.0, 0.0), bevel=0.014,
             mat_name="paint_logistics_amber", col=col, parent=root)
    make_box("Body_FrontMudflap_L", size=(0.21, 0.025, 0.24),
             location=(-0.485, -0.09, 0.57), bevel=0.004,
             mat_name="rubber_black", col=col, parent=root)

    # Заливные крышки баков (слева дизель — чёрная с замком, справа гидравлика — красная/синяя!)
    make_cylinder("Tank_FuelCap_L", radius=0.036, depth=0.032, segments=20, axis="Z",
                  location=(-0.495, -0.78, 0.945), bevel=0.005,
                  mat_name="trim_black_matte", col=col, parent=root)
    make_cylinder("Tank_HydCap_R", radius=0.034, depth=0.032, segments=20, axis="Z",
                  location=(+0.495, -0.78, 0.945), bevel=0.005,
                  mat_name="lever_blue", col=col, parent=root)

    # 3. ПОЛ КАБИНЫ ОПЕРАТОРА И ПЕРЕДНИЙ ПРИБОРНЫЙ ЩИТОК (COWL)
    # Стальная плита пола кабины (над гидронасосом и передним мостом)
    make_box("Body_CabFloor_Plate", size=(0.76, 0.44, 0.038),
             location=(0.0, -0.02, S.Z_FLOOR - 0.018), bevel=0.006,
             mat_name="chassis_dark_steel", col=col, parent=root)
    # Наклонный щиток для ног и приборной консоли (янтарно-оранжевый внешний + графитовый внутренний!)
    pts_cowl = [
        (+0.34, 0.51),
        (+0.36, 0.92),
        (+0.22, 1.15),
        (+0.02, 1.15),
        (+0.10, 0.51),
    ]
    make_extruded_polygon_2d(
        "Body_FrontCowl_Main", pts_cowl, depth=0.760, axis="X", bevel=0.018,
        location=(0.0, 0.0, 0.0), mat_name="paint_logistics_amber", col=col, parent=root
    )
    # Нижний защитный фартук между передними колёсами (закрывает отсек цилиндров наклона)
    make_box("Body_FrontApron", size=(0.68, 0.16, 0.24),
             location=(0.0, +0.26, 0.56), bevel=0.010,
             mat_name="chassis_dark_steel", col=col, parent=root)

    # 4. БОКОВЫЕ ФИРМЕННЫЕ ДЕКОЛИ "DriveSim.org · DriveSim Logistics" И "2500 kg · DS-FL25"!
    for sgn, side in ((-1, "L"), (1, "R")):
        facing = "+X" if sgn > 0 else "-X"
        x_dec = sgn * (S.BODY_HALF_W + 0.004)
        # Справа баннер длиннее (нет выреза ступеньки), слева аккуратно на боковине топливного бака!
        if sgn > 0:
            make_uv_plate(f"Decal_LogisticsBanner_{side}", width=0.72, height=0.118, thickness=0.006,
                          facing=facing, location=(x_dec, -0.50, 0.42),
                          mat_name="decal_logistics_banner", col=col, parent=root)
            make_uv_plate(f"Decal_Capacity2500_{side}", width=0.46, height=0.110, thickness=0.006,
                          facing=facing, location=(x_dec, -0.54, 0.77),
                          mat_name="decal_capacity_2500kg", col=col, parent=root)
        else:
            make_uv_plate(f"Decal_LogisticsBanner_{side}", width=0.52, height=0.095, thickness=0.006,
                          facing=facing, location=(x_dec, -0.68, 0.42),
                          mat_name="decal_logistics_banner", col=col, parent=root)
            make_uv_plate(f"Decal_Capacity2500_{side}", width=0.46, height=0.110, thickness=0.006,
                          facing=facing, location=(x_dec, -0.68, 0.77),
                          mat_name="decal_capacity_2500kg", col=col, parent=root)

    # 5. БОКОВЫЕ СЕРВИСНЫЕ КРЫШКИ МОТОРНОГО ОТСЕКА (`open_door_FR`: открываются наружу для сервиса!)
    door_fr_piv_r = make_empty("ServicePanel_R_Pivot", location=(+0.565, -0.92, 0.60), col=col, parent=root, size=0.08)
    make_box("ServicePanel_R_Door", size=(0.024, 0.36, 0.24),
             location=(0.0, +0.19, 0.0), bevel=0.005,
             mat_name="paint_logistics_amber_satin", col=col, parent=door_fr_piv_r)
    for k in range(4):
        make_box(f"ServicePanel_R_Vent_{k+1}", size=(0.014, 0.24, 0.016),
                 location=(+0.012, +0.19, -0.06 + k * 0.04), bevel=0.002,
                 mat_name="grille_black_mesh", col=col, parent=door_fr_piv_r)
    make_box("ServicePanel_R_Latch", size=(0.020, 0.036, 0.052),
             location=(+0.012, +0.34, 0.02), bevel=0.003,
             mat_name="trim_black_matte", col=col, parent=door_fr_piv_r)

    door_fr_piv_l = make_empty("ServicePanel_L_Pivot", location=(-0.565, -0.92, 0.60), col=col, parent=root, size=0.08)
    make_box("ServicePanel_L_Door", size=(0.024, 0.36, 0.24),
             location=(0.0, +0.19, 0.0), bevel=0.005,
             mat_name="paint_logistics_amber_satin", col=col, parent=door_fr_piv_l)
    for k in range(4):
        make_box(f"ServicePanel_L_Vent_{k+1}", size=(0.014, 0.24, 0.016),
                 location=(-0.012, +0.19, -0.06 + k * 0.04), bevel=0.002,
                 mat_name="grille_black_mesh", col=col, parent=door_fr_piv_l)

    # 6. ОТКИДНОЙ КАПОТ-СИДЕНЬЕ (`Hood_Seat_Pivot`, драйвер `open_hood`: откидывается назад на 65°!)
    hood_piv = make_empty("Hood_Seat_Pivot", location=(0.0, S.Y_HOOD_HINGE, S.Z_HOOD_TOP),
                          col=col, parent=root, size=0.12)
    # 2 стальные петли капота, жёстко стыкующиеся с передним краем противовеса
    for sgn, side in ((-1, "L"), (1, "R")):
        make_box(f"Hood_HingeBase_{side}", size=(0.055, 0.070, 0.045),
                 location=(sgn * 0.26, S.Y_HOOD_HINGE - 0.025, S.Z_HOOD_TOP - 0.010), bevel=0.005,
                 mat_name="chassis_dark_steel", col=col, parent=root)
        make_cylinder(f"Hood_HingePin_{side}", radius=0.012, depth=0.075, segments=14, axis="X",
                      location=(sgn * 0.26, 0.0, 0.0), mat_name="machined_steel", col=col, parent=hood_piv)

    # Основная янтарно-оранжевая крышка капота-сиденья (Y_local = 0.0 .. +0.76 -> мир -0.94 .. -0.18)
    make_box("Hood_TopDeck", size=(0.74, 0.76, 0.055),
             location=(0.0, +0.38, -0.010), bevel=0.014,
             mat_name="paint_logistics_amber", col=col, parent=hood_piv)
    # Короткий передний козырёк на крышке капота + стационарная нижняя переборка на шасси
    # (чтобы при open_hood=1.0 двигатель 2.2D и гидронасос были ПОЛНОСТЬЮ открыты для обзора!)
    make_box("Hood_FrontLip", size=(0.72, 0.045, 0.115),
             location=(0.0, +0.742, -0.072), bevel=0.008,
             mat_name="paint_logistics_amber_satin", col=col, parent=hood_piv)
    make_box("Body_UnderSeat_FrontWall", size=(0.70, 0.040, 0.30),
             location=(0.0, -0.200, 0.665), bevel=0.008,
             mat_name="paint_logistics_amber_satin", col=col, parent=root)
    for sgn, side in ((-1, "L"), (1, "R")):
        make_box(f"Hood_SideSkirt_{side}", size=(0.036, 0.72, 0.095),
                 location=(sgn * 0.355, +0.37, -0.062), bevel=0.008,
                 mat_name="trim_black_matte", col=col, parent=hood_piv)
    # Ручка-защёлка открытия капота спереди-слева (плотно встроена в передний край капота!)
    make_box("Hood_LatchHandle", size=(0.09, 0.058, 0.028),
             location=(-0.22, +0.752, -0.042), bevel=0.004,
             mat_name="chrome", col=col, parent=hood_piv)
    # Компактный газовый упор (газлифт) капота справа вдоль стенки отсека
    make_rod("Hood_GasStrut_Body", (+0.34, -0.82, 0.68), (+0.34, -0.62, 0.87),
             radius=0.012, segments=12, mat_name="chassis_dark_steel", col=col, parent=root)

    return {
        "Hood": hood_piv,
        "Service_R": door_fr_piv_r,
        "Service_L": door_fr_piv_l,
    }


def _build_rops_and_lighting(col, root):
    """
    Строит открытый 4-стоечный каркас безопасности ROPS (`Z_top = 2.150 м`, СТРОГО БЕЗ СТЁКОЛ!)
    с продольными стальными планками крыши (FOPS), проблесковым маячком, табличкой Driving School,
    передними рабочими фарами, поворотниками, задними фонарями и панорамным зеркалом!
    """
    # 1. ПЕРЕДНИЕ СТОЙКИ A ROPS (с эргономичным изломом на поясе Z=1.22!)
    for sgn, side in ((-1, "L"), (1, "R")):
        p_bot = (sgn * 0.515, +0.20, 0.85)
        p_mid = (sgn * 0.515, +0.23, 1.24)
        p_top = (sgn * S.ROPS_TOP_HALF_W, S.Y_ROPS_TOP_F, S.Z_ROPS_ROOF_BOT + 0.03)
        # Массивный стальной фланец крепления стойки A к переднему крылу (4 болта!)
        make_box(f"ROPS_PillarA_Flange_{side}", size=(0.11, 0.14, 0.040),
                 location=(sgn * 0.515, +0.20, 0.855), bevel=0.005,
                 mat_name="rops_graphite", col=col, parent=root)
        make_beam(f"ROPS_PillarA_Lower_{side}", p_bot, p_mid, width=0.062, height=0.068, bevel=0.007,
                  mat_name="rops_graphite", col=col, parent=root)
        make_beam(f"ROPS_PillarA_Upper_{side}", p_mid, p_top, width=0.058, height=0.062, bevel=0.007,
                  mat_name="rops_graphite", col=col, parent=root)
        # Угловой сварной стык (косынка-переход на изломе)
        make_cylinder(f"ROPS_PillarA_Joint_{side}", radius=0.034, depth=0.060, segments=16, axis="X",
                      location=p_mid, mat_name="rops_graphite", col=col, parent=root)

    # 2. ЗАДНИЕ СТОЙКИ C ROPS (выходят прямо из верхней палубы противовеса!)
    for sgn, side in ((-1, "L"), (1, "R")):
        p_rbot = (sgn * 0.495, -1.26, 1.03)
        p_rtop = (sgn * S.ROPS_TOP_HALF_W, S.Y_ROPS_TOP_R, S.Z_ROPS_ROOF_BOT + 0.03)
        make_box(f"ROPS_PillarC_Base_{side}", size=(0.11, 0.15, 0.065),
                 location=(sgn * 0.495, -1.26, 1.055), bevel=0.007,
                 mat_name="rops_graphite", col=col, parent=root)
        make_beam(f"ROPS_PillarC_{side}", p_rbot, p_rtop, width=0.062, height=0.082, bevel=0.008,
                  mat_name="rops_graphite", col=col, parent=root)
        # Диагональная верхняя косынка жёсткости
        make_beam(f"ROPS_Gusset_Rear_{side}",
                  (sgn * 0.485, -1.23, 1.88), (sgn * 0.485, -1.04, 2.11),
                  width=0.036, height=0.044, bevel=0.005,
                  mat_name="rops_graphite", col=col, parent=root)

    # 3. ВЕРХНЯЯ РАМА КРЫШИ ROPS (Z = 2.090 .. 2.150) И ПРОДОЛЬНЫЕ ПЛАНКИ ЗАЩИТЫ ОТ ПАДАЮЩИХ ГРУЗОВ (FOPS)!
    z_rc = 0.5 * (S.Z_ROPS_ROOF_BOT + S.Z_ROPS_ROOF_TOP)  # 2.120 (толщина 0.060 -> верх ровно 2.150!)
    # Продольные боковые балки крыши
    for sgn, side in ((-1, "L"), (1, "R")):
        make_beam(f"ROPS_RoofRail_{side}",
                  (sgn * S.ROPS_TOP_HALF_W, S.Y_ROPS_TOP_F + 0.03, z_rc),
                  (sgn * S.ROPS_TOP_HALF_W, S.Y_ROPS_TOP_R - 0.03, z_rc),
                  width=0.060, height=0.060, bevel=0.007,
                  mat_name="rops_graphite", col=col, parent=root)
    # Передняя и задняя поперечные балки крыши (с козырьком спереди!)
    make_box("ROPS_RoofHeader_Front", size=(S.ROPS_TOP_HALF_W * 2.0 + 0.06, 0.085, 0.060),
             location=(0.0, S.Y_ROPS_TOP_F, z_rc), bevel=0.007,
             mat_name="rops_graphite", col=col, parent=root)
    make_box("ROPS_RoofHeader_Rear", size=(S.ROPS_TOP_HALF_W * 2.0 + 0.06, 0.095, 0.060),
             location=(0.0, S.Y_ROPS_TOP_R, z_rc), bevel=0.007,
             mat_name="rops_graphite", col=col, parent=root)

    # 9 ПРОДОЛЬНЫХ СТАЛЬНЫХ ПЛАНОК ЗАЩИТНОЙ РЕШЁТКИ КРЫШИ FOPS (визитная карточка погрузчика!)
    roof_len = S.Y_ROPS_TOP_F - S.Y_ROPS_TOP_R
    roof_ymid = 0.5 * (S.Y_ROPS_TOP_F + S.Y_ROPS_TOP_R)
    for k in range(9):
        xk = -0.384 + k * 0.096
        make_box(f"ROPS_FOPS_Bar_{k+1}", size=(0.014, roof_len, 0.044),
                 location=(xk, roof_ymid, z_rc + 0.004), bevel=0.002,
                 mat_name="rops_graphite", col=col, parent=root)
    # 2 поперечных ребра жёсткости решётки крыши
    for yi, y_rib in enumerate((-0.44, -0.86)):
        make_box(f"ROPS_FOPS_CrossRib_{yi+1}", size=(S.ROPS_TOP_HALF_W * 2.0, 0.022, 0.022),
                 location=(0.0, y_rib, z_rc - 0.012), bevel=0.002,
                 mat_name="rops_graphite", col=col, parent=root)

    # 4. ОРАНЖЕВЫЙ ПРОБЛЕСКОВЫЙ МАЯЧОК (RUNDUMLEUCHTE) СЗАДИ НА КРЫШЕ ROPS!
    bx, by, bz = 0.0, S.Y_ROPS_TOP_R + 0.01, S.Z_ROPS_ROOF_TOP
    make_cylinder("Beacon_RubberPedestal", radius=0.046, depth=0.042, segments=22, axis="Z",
                  location=(bx, by, bz + 0.018), bevel=0.005,
                  mat_name="rubber_black", col=col, parent=root)
    make_cylinder("Beacon_InnerReflector", radius=0.024, depth=0.076, segments=18, axis="Z",
                  location=(bx, by, bz + 0.075), mat_name="chrome", col=col, parent=root)
    make_cylinder("Beacon_AmberDome", radius=0.044, r_top=0.036, depth=0.096, segments=24, axis="Z",
                  location=(bx, by, bz + 0.084), bevel=0.012,
                  mat_name="beacon_amber", col=col, parent=root)
    # Стальная защитная дуга вокруг проблескового маячка (от веток и балок стеллажей!)
    pts_guard = [
        (bx - 0.075, by, bz - 0.005),
        (bx - 0.075, by, bz + 0.145),
        (bx,         by, bz + 0.165),
        (bx + 0.075, by, bz + 0.145),
        (bx + 0.075, by, bz - 0.005),
    ]
    make_tube_along_points("Beacon_GuardArch", pts_guard, radius=0.008, segments=10, samples=22,
                           mat_name="rops_graphite", col=col, parent=root)

    # 5. КОМПАКТНАЯ ТАБЛИЧКА "DRIVING SCHOOL" СПЕРЕДИ НА КРЫШЕ ROPS (стандарт репозитория DriveSim!)
    sx, sy, sz = 0.0, S.Y_ROPS_TOP_F - 0.02, S.Z_ROPS_ROOF_TOP
    for sgn, side in ((-1, "L"), (1, "R")):
        make_box(f"RoofSign_Mount_{side}", size=(0.042, 0.048, 0.028),
                 location=(sgn * 0.16, sy, sz + 0.010), bevel=0.004,
                 mat_name="rubber_black", col=col, parent=root)
    make_box("RoofSign_Housing", size=(0.48, 0.078, 0.105),
             location=(sx, sy, sz + 0.070), bevel=0.008,
             mat_name="roof_sign_frame_blue", col=col, parent=root)
    make_uv_plate("RoofSign_FrontFace", width=0.455, height=0.082, thickness=0.006,
                  facing="+Y", location=(sx, sy + 0.040, sz + 0.070),
                  mat_name="roof_sign_driving_school", col=col, parent=root)
    make_uv_plate("RoofSign_RearFace", width=0.455, height=0.082, thickness=0.006,
                  facing="-Y", location=(sx, sy - 0.040, sz + 0.070),
                  mat_name="roof_sign_driving_school", col=col, parent=root)

    # 6. ПЕРЕДНИЕ РАБОЧИЕ ФАРЫ И ПОВОРОТНИКИ (на стойках A ROPS + нижние габариты — крупный план 07_headlight!)
    for sgn, side in ((-1, "L"), (1, "R")):
        # Верхние рабочие фары LED/галоген на кронштейнах передних стоек A (Z = 1.72)
        fx, fy, fz = sgn * 0.565, +0.075, 1.72
        make_beam(f"Headlight_Bracket_{side}", (sgn * 0.495, +0.055, fz), (fx, fy, fz),
                  width=0.022, height=0.022, bevel=0.003,
                  mat_name="rops_graphite", col=col, parent=root)
        make_box(f"Headlight_Housing_{side}", size=(0.115, 0.082, 0.088),
                 location=(fx, fy + 0.025, fz), bevel=0.009,
                 mat_name="trim_black_matte", col=col, parent=root)
        make_box(f"Headlight_Reflector_{side}", size=(0.095, 0.024, 0.068),
                 location=(fx, fy + 0.056, fz), bevel=0.003,
                 mat_name="chrome", col=col, parent=root)
        make_cylinder(f"Headlight_Bulb_{side}", radius=0.016, depth=0.024, segments=14, axis="Y",
                      location=(fx, fy + 0.060, fz), mat_name="headlight_bulb", col=col, parent=root)
        make_box(f"Headlight_Lens_{side}", size=(0.100, 0.012, 0.072),
                 location=(fx, fy + 0.068, fz), bevel=0.003,
                 mat_name="worklight_lens", col=col, parent=root)
        # Промышленная защитная решётка рабочей фары (2 горизонтальные планки)
        for gi, dz_g in enumerate((-0.020, +0.020)):
            make_box(f"Headlight_GuardBar_{side}_{gi+1}", size=(0.112, 0.008, 0.007),
                     location=(fx, fy + 0.076, fz + dz_g), bevel=0.001,
                     mat_name="rops_graphite", col=col, parent=root)

        # Передние комбинированные поворотники + габариты (ниже на стойке A, Z = 1.26 — идеально на 07_headlight!)
        tx, ty, tz = sgn * 0.568, +0.245, 1.24
        make_beam(f"FrontTurn_Bracket_{side}", (sgn * 0.515, +0.230, tz), (tx, ty, tz),
                  width=0.020, height=0.020, bevel=0.002,
                  mat_name="rops_graphite", col=col, parent=root)
        make_box(f"FrontTurn_Housing_{side}", size=(0.058, 0.056, 0.125),
                 location=(tx, ty, tz), bevel=0.007,
                 mat_name="trim_black_matte", col=col, parent=root)
        # Верхняя секция — янтарный поворотник, нижняя — белый габарит!
        make_box(f"FrontTurn_AmberLens_{side}", size=(0.044, 0.016, 0.054),
                 location=(tx, ty + 0.026, tz + 0.028), bevel=0.003,
                 mat_name="taillight_amber", col=col, parent=root)
        make_box(f"FrontTurn_PosLens_{side}", size=(0.044, 0.016, 0.048),
                 location=(tx, ty + 0.026, tz - 0.028), bevel=0.003,
                 mat_name="taillight_clear", col=col, parent=root)

    # 7. ЗАДНИЕ КОМБИНИРОВАННЫЕ ФОНАРИ НА ЗАДНИХ СТОЙКАХ ROPS + ЗАДНИЙ ПРОЖЕКТОР!
    for sgn, side in ((-1, "L"), (1, "R")):
        rx, ry, rz = sgn * 0.495, -1.295, 1.48
        make_box(f"Taillight_Housing_{side}", size=(0.072, 0.068, 0.245),
                 location=(rx, ry, rz), bevel=0.008,
                 mat_name="trim_black_matte", col=col, parent=root)
        # 3 вертикальные секции: верх янтарный поворотник, центр красный стоп/габарит, низ белый задний ход!
        make_box(f"Taillight_Amber_{side}", size=(0.056, 0.018, 0.068),
                 location=(rx, ry - 0.030, rz + 0.074), bevel=0.003,
                 mat_name="taillight_amber", col=col, parent=root)
        make_box(f"Taillight_Red_{side}", size=(0.056, 0.018, 0.072),
                 location=(rx, ry - 0.030, rz), bevel=0.003,
                 mat_name="taillight_red", col=col, parent=root)
        make_box(f"Taillight_Reverse_{side}", size=(0.056, 0.018, 0.062),
                 location=(rx, ry - 0.030, rz - 0.074), bevel=0.003,
                 mat_name="taillight_clear", col=col, parent=root)

    # Задний рабочий прожектор на задней балке крыши ROPS (справа от маячка)
    make_beam("RearWorklight_Bracket", (+0.32, S.Y_ROPS_TOP_R, z_rc), (+0.32, S.Y_ROPS_TOP_R - 0.06, z_rc - 0.04),
              width=0.020, height=0.020, mat_name="rops_graphite", col=col, parent=root)
    make_box("RearWorklight_Housing", size=(0.105, 0.072, 0.080),
             location=(+0.32, S.Y_ROPS_TOP_R - 0.08, z_rc - 0.05), bevel=0.008,
             mat_name="trim_black_matte", col=col, parent=root)
    make_box("RearWorklight_Lens", size=(0.090, 0.012, 0.064),
             location=(+0.32, S.Y_ROPS_TOP_R - 0.115, z_rc - 0.05), bevel=0.002,
             mat_name="worklight_lens", col=col, parent=root)

    # 8. ПАНОРАМНОЕ ЗЕРКАЛО ЗАДНЕГО ВИДА ПОД КРЫШЕЙ ROPS
    make_beam("Mirror_Pan_Bracket", (+0.26, S.Y_ROPS_TOP_F - 0.02, S.Z_ROPS_ROOF_BOT + 0.01),
              (+0.26, S.Y_ROPS_TOP_F - 0.08, S.Z_ROPS_ROOF_BOT - 0.07),
              width=0.014, height=0.014, mat_name="rops_graphite", col=col, parent=root)
    make_box("Mirror_Pan_Shell", size=(0.24, 0.032, 0.115),
             location=(+0.26, S.Y_ROPS_TOP_F - 0.09, S.Z_ROPS_ROOF_BOT - 0.095),
             rotation=(math.radians(8.0), 0.0, math.radians(-14.0)), bevel=0.010,
             mat_name="trim_black_matte", col=col, parent=root)
    make_box("Mirror_Pan_Glass", size=(0.222, 0.008, 0.098),
             location=(+0.256, S.Y_ROPS_TOP_F - 0.106, S.Z_ROPS_ROOF_BOT - 0.095),
             rotation=(math.radians(8.0), 0.0, math.radians(-14.0)), bevel=0.002,
             mat_name="mirror_chrome", col=col, parent=root)


def build_body_and_rops(root):
    """Собирает корпус, противовес, ROPS, капот-сиденье, сервисные крышки и всю оптику."""
    col = get_or_create_collection("01_Body_Counterweight_ROPS")
    _build_curved_counterweight(col, root)
    pivots = _build_monocoque_body(col, root)
    _build_rops_and_lighting(col, root)
    return pivots
