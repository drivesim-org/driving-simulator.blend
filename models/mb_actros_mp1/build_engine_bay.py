# -*- coding: utf-8 -*-
"""
Моторный отсек и навесное оборудование 90° V6 Mercedes-Benz OM 501 LA (11.9L, 428 л.с.)
на шасси под откидной кабиной Actros MP1:
- Огромный турбокомпрессор сверху-сзади в развале 90° V6 с выпускными коллекторами и трубой к глушителю;
- Впускные коллекторы наддува и толстые алюминиевые патрубки к переднему интеркулеру;
- Гигантский передний пакет радиаторов (радиатор ОЖ + Charge Air Cooler) на раме;
- 8-лопастной вентилятор Ø660 мм с вязкомуфтой и диффузором;
- Расширительный бачок ОЖ, генератор 28V, пневмокомпрессор WABCO, стартер 24V,
  топливный и масляный фильтры, корпус воздушного фильтра и ременный привод!
"""

import math
from mathutils import Vector

import specs as S
from geom_utils import (
    get_or_create_collection, assign_planar_uv,
    make_box, make_cylinder, make_hollow_cylinder, make_tube_along_points,
)


def build_engine_bay(root, eng_root):
    """Строит всю навеску V6 OM 501 LA, турбоинтеркулер и гигантский передний радиатор на раме."""
    col = get_or_create_collection("07_EngineBay_Turbo_Radiator")

    # =========================================================================
    # 1. ГИГАНТСКИЙ ПЕРЕДНИЙ ПАКЕТ РАДИАТОРОВ (ОЖ + ИНТЕРКУЛЕР CAC) НА РАМЕ (Y = +2.54)
    # =========================================================================
    yr = S.Y_RADIATOR  # +2.54
    zr = 1.18
    # Силовая рама радиатора, жёстко связанная с поперечиной #2 и лонжеронами!
    make_box("Radiator_FrameOuter", size=(1.02, 0.16, 0.88),
             location=(0.0, yr, zr), bevel=0.015, mat_name="chassis_black", col=col, parent=root)
    # Опоры радиатора к лонжеронам рамы
    for sgn, tag in ((-1, "L"), (1, "R")):
        make_box(f"Radiator_FrameMount_{tag}", size=(0.14, 0.24, 0.22),
                 location=(sgn * S.FRAME_HALF_W_OUT, yr - 0.04, 0.88),
                 mat_name="chassis_black", col=col, parent=root)
    # Оребрённая сердцевина основного радиатора ОЖ и переднего интеркулера наддува!
    rad_core = make_box("Radiator_MainCore_Fins", size=(0.94, 0.085, 0.78),
                        location=(0.0, yr - 0.02, zr), mat_name="intercooler_fins", col=col, parent=root)
    assign_planar_uv(rad_core.data, axis="Y")
    cac_core = make_box("Intercooler_CAC_Core", size=(0.90, 0.075, 0.72),
                        location=(0.0, yr + 0.068, zr), mat_name="intercooler_fins", col=col, parent=root)
    assign_planar_uv(cac_core.data, axis="Y")
    # Алюминиевые боковые коллекторы интеркулера
    for sgn, tag in ((-1, "L"), (1, "R")):
        make_box(f"Intercooler_SideTank_{tag}", size=(0.085, 0.095, 0.74),
                 location=(sgn * 0.48, yr + 0.068, zr), bevel=0.018,
                 mat_name="cast_aluminum", col=col, parent=root)

    # Диффузор радиатора и ГИГАНТСКИЙ 8-лопастной вентилятор Ø660 мм с вязкомуфтой!
    make_hollow_cylinder("Radiator_FanShroud", r_outer=0.365, r_inner=0.340, depth=0.22,
                         segments=36, axis="Y", location=(0.0, yr - 0.16, S.Z_CRANK_AXIS + 0.08),
                         mat_name="trim_black_matte", col=col, parent=root)
    # Вязкомуфта и ступица вентилятора на переднем торце V6
    fan_y = yr - 0.20
    fan_z = S.Z_CRANK_AXIS + 0.08
    make_cylinder("Engine_FanViscoClutch", radius=0.095, depth=0.14, segments=24, axis="Y",
                  location=(0.0, fan_y - 0.05, fan_z), bevel=0.012,
                  mat_name="machined_aluminum", col=col, parent=root)
    for k in range(8):
        ang = 2.0 * math.pi * k / 8.0
        bx = 0.205 * math.cos(ang)
        bz = fan_z + 0.205 * math.sin(ang)
        make_box(f"Engine_FanBlade_{k+1}", size=(0.24, 0.018, 0.082),
                 location=(bx, fan_y, bz),
                 rotation=(math.radians(24.0), ang, 0.0), bevel=0.005,
                 mat_name="fan_blade_black", col=col, parent=root)

    # Расширительный бачок ОЖ сверху на радиаторе (с синим антифризом и жёлтой/синей крышкой!)
    make_box("Coolant_ExpansionTank", size=(0.46, 0.16, 0.15),
             location=(-0.18, yr - 0.02, zr + 0.48), bevel=0.022,
             mat_name="tank_translucent", col=col, parent=root)
    make_box("Coolant_LiquidLevel", size=(0.42, 0.13, 0.08),
             location=(-0.18, yr - 0.02, zr + 0.455),
             mat_name="coolant_blue", col=col, parent=root)
    make_cylinder("Coolant_TankCap", radius=0.036, depth=0.038, axis="Z",
                  location=(-0.32, yr - 0.02, zr + 0.565), mat_name="cap_blue", col=col, parent=root)

    # =========================================================================
    # 2. ОГРОМНЫЙ ТУРБОКОМПРЕССОР В РАЗВАЛЕ 90° V6 + КОЛЛЕКТОРЫ + ПАТРУБКИ ИНТЕРКУЛЕРА!
    # =========================================================================
    # Турбина стоит сверху-сзади блока V6 (Y = 1.48, Z = 1.48) — главная звезда фото 14_engine_bay.jpg!
    make_box("Turbo_MountPedestal", size=(0.14, 0.18, 0.24),
             location=(0.0, 1.46, 1.32), bevel=0.010, mat_name="exhaust_cast_iron", col=col, parent=root)
    # Горячая чугунная улитка турбины (сзади)
    make_cylinder("Turbo_HotHousing", radius=0.118, depth=0.115, segments=28, axis="Y",
                  location=(0.0, 1.41, 1.48), bevel=0.028, mat_name="exhaust_cast_iron", col=col, parent=root)
    # Центральный картридж подшипников
    make_cylinder("Turbo_CenterCartridge", radius=0.068, depth=0.10, segments=20, axis="Y",
                  location=(0.0, 1.50, 1.48), mat_name="cast_iron_block", col=col, parent=root)
    # Холодная блестящая алюминиевая улитка компрессора (спереди)
    make_cylinder("Turbo_ColdCompressor", radius=0.125, depth=0.115, segments=28, axis="Y",
                  location=(0.0, 1.59, 1.48), bevel=0.030, mat_name="machined_aluminum", col=col, parent=root)

    # Выпускные чугунные коллекторы от обоих рядов головок V6 -> в горячую улитку турбины!
    for sgn, tag in ((-1, "L"), (1, "R")):
        make_tube_along_points(
            f"Exhaust_Manifold_{tag}",
            [(sgn * 0.42, 2.08, 1.16), (sgn * 0.42, 1.82, 1.18), (sgn * 0.40, 1.54, 1.24),
             (sgn * 0.22, 1.40, 1.38), (sgn * 0.06, 1.40, 1.46)],
            radius=0.044, segments=12, samples=18, mat_name="exhaust_cast_iron", col=col, parent=root
        )
        # 3 приёмных патрубка от каждой головки к коллектору
        for yp_i, y_c in enumerate(S.Y_CYL_PAIRS):
            yc = y_c + (S.V6_BANK_STAGGER if sgn < 0 else 0.0)
            make_cylinder(f"Exhaust_Port_{tag}_{yp_i+1}", radius=0.034, depth=0.12, axis="X",
                          location=(sgn * 0.36, yc, 1.18), mat_name="exhaust_cast_iron", col=col, parent=root)

    # Выхлопная приёмная труба от горячей улитки турбины вниз-направо прямо к глушителю на правом лонжероне!
    make_tube_along_points(
        "Exhaust_Downpipe_ToMuffler",
        [(0.0, 1.36, 1.48), (0.28, 1.26, 1.40), (0.56, 1.10, 1.12), (0.72, 0.92, 0.78)],
        radius=0.056, segments=14, samples=18, mat_name="exhaust_steel", col=col, parent=root
    )

    # Толстые алюминиевые патрубки интеркулера (Charge Air Pipes):
    # 1) От холодной улитки турбины вперёд-направо к правому бачку интеркулера
    make_tube_along_points(
        "Intercooler_Pipe_Hot",
        [(0.08, 1.60, 1.52), (0.36, 1.78, 1.50), (0.48, 2.18, 1.44), (0.48, yr + 0.04, 1.38)],
        radius=0.048, segments=14, samples=16, mat_name="machined_aluminum", col=col, parent=root
    )
    # 2) От левого бачка интеркулера назад к общему впускному ресиверу V6 в развале цилиндров!
    make_tube_along_points(
        "Intercooler_Pipe_Cold",
        [(-0.48, yr + 0.04, 1.38), (-0.48, 2.26, 1.42), (-0.22, 2.16, 1.44), (0.0, 2.06, 1.40)],
        radius=0.048, segments=14, samples=16, mat_name="machined_aluminum", col=col, parent=root
    )
    # Впускной алюминиевый коллектор-ресивер по центру развала V6 с ответвлениями к 6 головкам!
    make_cylinder("Intake_V6_CentralPlenum", radius=0.068, depth=0.64, segments=20, axis="Y",
                  location=(0.0, 1.88, 1.36), bevel=0.015, mat_name="cast_aluminum", col=col, parent=root)
    for sgn, tag in ((-1, "L"), (1, "R")):
        for idx, y_c in enumerate(S.Y_CYL_PAIRS):
            yc = y_c + (S.V6_BANK_STAGGER if sgn < 0 else 0.0)
            make_tube_along_points(
                f"Intake_Runner_{tag}_{idx+1}",
                [(0.0, yc, 1.36), (sgn * 0.16, yc, 1.34), (sgn * 0.28, yc, 1.24)],
                radius=0.032, segments=10, samples=8, mat_name="cast_aluminum", col=col, parent=root
            )

    # Патрубки охлаждающей жидкости от радиатора к термостату и помпе V6
    make_tube_along_points(
        "Coolant_UpperHose",
        [(0.28, yr - 0.05, 1.46), (0.24, 2.34, 1.34), (0.16, 2.18, 1.18)],
        radius=0.032, segments=12, samples=10, mat_name="rubber_black", col=col, parent=root
    )
    make_tube_along_points(
        "Coolant_LowerHose",
        [(-0.28, yr - 0.05, 0.86), (-0.24, 2.34, 0.84), (-0.18, 2.18, 0.88)],
        radius=0.034, segments=12, samples=10, mat_name="rubber_black", col=col, parent=root
    )

    # =========================================================================
    # 3. НАВЕСНОЕ ОБОРУДОВАНИЕ V6: ГЕНЕРАТОР 28V, КОМПРЕССОР WABCO, СТАРТЕР 24V, ФИЛЬТРЫ, ВОЗДУШНЫЙ ФИЛЬТР!
    # =========================================================================
    # Генератор Bosch 28V 80A (справа-спереди от блока) + поликлиновой ремень
    make_cylinder("Engine_Alternator_28V", radius=0.082, depth=0.17, segments=22, axis="Y",
                  location=(0.30, 2.16, 1.00), bevel=0.012, mat_name="cast_aluminum", col=col, parent=root)
    make_cylinder("Engine_Alternator_Pulley", radius=0.044, depth=0.045, segments=18, axis="Y",
                  location=(0.30, 2.30, 1.00), mat_name="forged_steel", col=col, parent=root)
    # Пневмокомпрессор тормозной системы WABCO (слева-спереди)
    make_cylinder("Engine_AirCompressor_WABCO", radius=0.078, depth=0.22, segments=20, axis="Y",
                  location=(-0.30, 2.12, 0.98), bevel=0.012, mat_name="cast_iron_block", col=col, parent=root)
    make_cylinder("Engine_WaterPump_Pulley", radius=0.072, depth=0.045, segments=22, axis="Y",
                  location=(0.0, 2.30, 1.05), mat_name="chassis_black", col=col, parent=root)
    # Поликлиновой приводной ремень на переднем торце V6
    make_tube_along_points(
        "Engine_SerpentineBelt",
        [(0.0, 2.31, 0.78), (0.30, 2.31, 1.00), (0.0, 2.31, 1.12), (-0.28, 2.31, 0.98)],
        radius=0.014, segments=8, samples=24, closed=True, mat_name="rubber_black", col=col, parent=root
    )

    # Стартер 24V (слева у картера маховика)
    make_cylinder("Engine_StarterMotor_24V", radius=0.064, depth=0.34, segments=20, axis="Y",
                  location=(-0.30, 1.54, 0.78), bevel=0.010, mat_name="chassis_black", col=col, parent=root)
    make_cylinder("Engine_StarterSolenoid", radius=0.036, depth=0.14, segments=16, axis="Y",
                  location=(-0.34, 1.48, 0.85), mat_name="machined_steel", col=col, parent=root)

    # Масляный и топливный фильтры OM 501 LA (высокие вертикальные стаканы сверху-спереди!)
    make_cylinder("Engine_OilFilter_Housing", radius=0.064, depth=0.24, segments=20, axis="Z",
                  location=(-0.22, 2.12, 1.24), bevel=0.012, mat_name="trim_black_matte", col=col, parent=root)
    make_cylinder("Engine_FuelFilter_Housing", radius=0.052, depth=0.20, segments=20, axis="Z",
                  location=( 0.22, 2.14, 1.24), bevel=0.010, mat_name="trim_black_matte", col=col, parent=root)
    # Оранжевый щуп уровня масла и жёлтая маслозаливная горловина
    make_tube_along_points("Engine_OilDipstick", [(0.24, 2.02, 0.80), (0.30, 2.10, 1.12), (0.32, 2.14, 1.32)],
                           radius=0.008, segments=8, samples=10, mat_name="dipstick_orange", col=col, parent=root)
    make_cylinder("Engine_OilFillerCap", radius=0.038, depth=0.06, axis="Z",
                  location=(0.14, 2.16, 1.32), mat_name="cap_yellow", col=col, parent=root)

    # Большой цилиндрический корпус воздушного фильтра за двигателем справа (соединён с входом турбины!)
    make_cylinder("AirFilter_Canister", radius=0.155, depth=0.46, segments=24, axis="Z",
                  location=(0.36, 1.08, 1.18), bevel=0.022, mat_name="trim_black_matte", col=col, parent=root)
    make_box("AirFilter_FrameMount", size=(0.16, 0.14, 0.24),
             location=(0.40, 1.08, 0.96), mat_name="chassis_black", col=col, parent=root)
    make_tube_along_points(
        "AirFilter_ToTurboDuct",
        [(0.34, 1.16, 1.38), (0.24, 1.44, 1.54), (0.04, 1.62, 1.52)],
        radius=0.054, segments=14, samples=14, mat_name="rubber_black", col=col, parent=root
    )

    return col
