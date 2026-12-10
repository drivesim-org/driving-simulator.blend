# -*- coding: utf-8 -*-
"""
Подкапотное навесное оборудование 4-цилиндрового тракторного турбодизеля 4.5L
(видимо на 14_engine_bay.jpg и 04_all_6_open.jpg при поднятом капоте!):
- большой тракторный радиатор + интеркулер с кожухом и 6-лопастным вентилятором с ременным приводом;
- турбокомпрессор с выхлопным коллектором (физически стыкуется с вертикальной выхлопной трубой справа!);
- впускной коллектор, патрубок интеркулера и цилиндрический воздушный фильтр-циклон с гофрой;
- генератор, стартер, синий масляный фильтр, двойной белый топливный фильтр, расширительный бачок ОЖ;
- гидронасос навески с напорными трубками и 2 телескопических газовых упора капота!
"""

import math
from mathutils import Vector

import specs as S
from geom_utils import (
    get_or_create_collection, make_box, make_beam, make_cylinder,
    make_hollow_cylinder, make_rod, make_tube_along_points,
)


def build_engine_bay(root, eng_root):
    """Строит навесное оборудование под откидным капотом трактора 4WD."""
    col = get_or_create_collection("07_Engine_Bay_Components")

    # 1. РАДИАТОР ОХЛАЖДЕНИЯ И ИНТЕРКУЛЕР ЗА ПЕРЕДНЕЙ МАСКОЙ (Y_RADIATOR = +4.36!)
    y_rad = S.Y_RADIATOR
    # Прочная стальная рамка радиатора на переднем брусе (Z = 0.90 .. 1.48)
    make_box("Radiator_Frame", size=(0.54, 0.11, 0.58),
             location=(0.0, y_rad, 1.19), bevel=0.012,
             mat_name="chassis_dark_steel", col=col, parent=root)
    make_box("Radiator_CoreFins", size=(0.48, 0.12, 0.48),
             location=(0.0, y_rad, 1.19), mat_name="radiator_fins", col=col, parent=root)
    # Передний охладитель наддувочного воздуха (интеркулер) перед радиатором
    make_box("Intercooler_Core", size=(0.46, 0.055, 0.28),
             location=(0.0, y_rad + 0.075, 1.16), bevel=0.008,
             mat_name="cast_aluminum", col=col, parent=root)
    # Верхний и нижний бачки + крышка радиатора
    make_cylinder("Radiator_Cap", radius=0.030, depth=0.028, segments=16, axis="Z",
                  location=(0.12, y_rad, 1.495), bevel=0.004,
                  mat_name="machined_steel", col=col, parent=root)
    # Диффузор и 6-лопастной вентилятор охлаждения (на шкиве помпы в Y=4.22!)
    make_hollow_cylinder("Radiator_FanShroud", r_outer=0.225, r_inner=0.205, depth=0.085, segments=28, axis="Y",
                         location=(0.0, y_rad - 0.085, 1.09), mat_name="trim_black_matte", col=col, parent=root)
    make_cylinder("Engine_FanHub", radius=0.052, depth=0.065, segments=18, axis="Y",
                  location=(0.0, y_rad - 0.105, 1.09), mat_name="forged_steel", col=col, parent=root)
    for bi in range(6):
        ang = 2.0 * math.pi * bi / 6.0
        make_box(f"Engine_FanBlade_{bi+1}", size=(0.055, 0.014, 0.165),
                 location=(0.115 * math.sin(ang), y_rad - 0.105, 1.09 + 0.115 * math.cos(ang)),
                 rotation=(0.0, ang, math.radians(22.0)), bevel=0.002,
                 mat_name="cab_frame_dark", col=col, parent=root)

    # Приводной поликлиновой ремень (коленвал -> помпа вентилятора -> генератор!)
    make_cylinder("Engine_WaterPumpPulley", radius=0.064, depth=0.036, segments=22, axis="Y",
                  location=(0.0, y_rad - 0.135, 1.09), mat_name="forged_steel", col=col, parent=root)
    make_cylinder("Engine_Alternator_Body", radius=0.072, depth=0.145, segments=20, axis="Y",
                  location=(0.22, 4.10, 1.15), bevel=0.010, mat_name="cast_aluminum", col=col, parent=root)
    make_cylinder("Engine_Alternator_Pulley", radius=0.034, depth=0.032, segments=16, axis="Y",
                  location=(0.22, 4.21, 1.15), mat_name="machined_steel", col=col, parent=root)
    make_box("Engine_Alternator_Bracket", size=(0.14, 0.06, 0.08),
             location=(0.15, 4.10, 1.13), mat_name="chassis_cast_iron", col=col, parent=root)
    belt_pts = [(0.0, 4.22, 0.78), (0.09, 4.22, 0.87), (0.24, 4.22, 1.16), (0.0, 4.22, 1.15), (-0.09, 4.22, 0.87)]
    make_tube_along_points("Engine_SerpentineBelt", belt_pts, radius=0.011, segments=10, samples=28,
                           closed=True, mat_name="rubber_black", col=col, parent=root)

    # Верхний и нижний резиновые патрубки ОЖ между радиатором и дизелем
    make_tube_along_points("CoolantHose_Upper",
                           [(-0.14, y_rad - 0.04, 1.40), (-0.12, 4.22, 1.38), (0.02, 4.14, 1.34)],
                           radius=0.026, segments=12, samples=16, mat_name="rubber_black", col=col, parent=root)
    make_tube_along_points("CoolantHose_Lower",
                           [(0.14, y_rad - 0.04, 0.96), (0.14, 4.20, 0.96), (0.08, 4.14, 1.02)],
                           radius=0.026, segments=12, samples=16, mat_name="rubber_black", col=col, parent=root)

    # Расширительный бачок охлаждающей жидкости на моторном щите сверху!
    make_box("Coolant_ExpansionTank", size=(0.22, 0.14, 0.16),
             location=(-0.18, 3.06, 1.50), bevel=0.022,
             mat_name="coolant_tank", col=col, parent=root)
    make_box("Coolant_TankBracket", size=(0.18, 0.14, 0.04),
             location=(-0.18, 2.98, 1.42), mat_name="chassis_dark_steel", col=col, parent=root)
    make_cylinder("Coolant_TankCap", radius=0.024, depth=0.026, segments=14, axis="Z",
                  location=(-0.18, 3.06, 1.59), mat_name="cab_frame_dark", col=col, parent=root)

    # 2. ВЫХЛОПНОЙ КОЛЛЕКТОР + ТУРБОКОМПРЕССОР СПРАВА (+X) -> СОЕДИНЕНИЕ С ВЕРТИКАЛЬНОЙ ТРУБОЙ!
    # 4 патрубка выхлопного коллектора от ГБЦ (+0.13) к общей трубе коллектора (+0.22)
    for ci, yc in enumerate(S.Y_CYL_LIST):
        make_rod(f"ExhaustManifold_Port_{ci+1}", (0.11, yc, 1.29), (0.22, yc, 1.29),
                 radius=0.024, segments=14, mat_name="exhaust_cast_iron", col=col, parent=root)
    make_cylinder("ExhaustManifold_Log", radius=0.036, depth=0.72, segments=18, axis="Y",
                  location=(0.22, S.Y_ENG_CENTER, 1.29), bevel=0.008,
                  mat_name="exhaust_cast_iron", col=col, parent=root)
    # Улитка турбокомпрессора (горячая чугунная + холодная алюминиевая!) на выхлопном коллекторе!
    make_cylinder("Turbo_HotHousing", radius=0.072, depth=0.078, segments=22, axis="Y",
                  location=(0.24, 3.58, 1.32), bevel=0.014, mat_name="exhaust_cast_iron", col=col, parent=root)
    make_cylinder("Turbo_CenterCartridge", radius=0.042, depth=0.068, segments=18, axis="Y",
                  location=(0.24, 3.65, 1.32), mat_name="forged_steel", col=col, parent=root)
    make_cylinder("Turbo_ColdHousing", radius=0.076, depth=0.074, segments=22, axis="Y",
                  location=(0.24, 3.72, 1.32), bevel=0.016, mat_name="cast_aluminum", col=col, parent=root)
    # Труба наддува от холодной улитки турбины вперёд в интеркулер и обратно во впускной коллектор слева!
    make_tube_along_points("Turbo_ChargePipe_ToIC",
                           [(0.24, 3.75, 1.38), (0.26, 4.10, 1.44), (0.20, 4.42, 1.30)],
                           radius=0.028, segments=12, samples=18, mat_name="machined_aluminum", col=col, parent=root)
    make_tube_along_points("Turbo_ChargePipe_FromIC",
                           [(-0.20, 4.42, 1.30), (-0.24, 4.12, 1.38), (-0.18, 3.82, 1.35)],
                           radius=0.028, segments=12, samples=18, mat_name="rubber_black", col=col, parent=root)
    # Впускной алюминиевый коллектор на левой стороне ГБЦ
    make_box("IntakeManifold_Plenum", size=(0.095, 0.72, 0.085),
             location=(-0.15, S.Y_ENG_CENTER, 1.33), bevel=0.014,
             mat_name="cast_aluminum", col=col, parent=root)

    # 3. ЦИЛИНДРИЧЕСКИЙ ВОЗДУШНЫЙ ФИЛЬТР-ЦИКЛОН НАД РАДИАТОРОМ/ДВИГАТЕЛЕМ!
    make_cylinder("AirFilter_Canister", radius=0.098, depth=0.40, segments=24, axis="Y",
                  location=(0.06, 4.02, 1.50), bevel=0.016,
                  mat_name="cab_frame_dark", col=col, parent=root)
    make_box("AirFilter_Support", size=(0.06, 0.24, 0.14),
             location=(0.06, 4.02, 1.41), mat_name="chassis_dark_steel", col=col, parent=root)
    make_tube_along_points("AirFilter_ToTurbo",
                           [(0.06, 3.84, 1.50), (0.18, 3.80, 1.44), (0.24, 3.74, 1.35)],
                           radius=0.036, segments=14, samples=16, mat_name="rubber_black", col=col, parent=root)

    # 4. ФИЛЬТРЫ (СИНИЙ МАСЛЯНЫЙ, ДВОЙНОЙ БЕЛЫЙ ТОПЛИВНЫЙ), СТАРТЕР И ГИДРОНАСОС!
    # Синий масляный фильтр справа внизу блока
    make_cylinder("Engine_OilFilter", radius=0.052, depth=0.165, segments=20, axis="Z",
                  location=(0.22, 3.55, 0.96), bevel=0.008, mat_name="oil_filter_blue", col=col, parent=root)
    make_box("Engine_OilFilterHead", size=(0.12, 0.10, 0.06),
             location=(0.18, 3.55, 1.05), mat_name="cast_aluminum", col=col, parent=root)
    # Двойной белый топливный фильтр тонкой очистки слева за ТНВД
    for fi, fy in enumerate((3.42, 3.54)):
        make_cylinder(f"Engine_FuelFilter_{fi+1}", radius=0.044, depth=0.145, segments=18, axis="Z",
                      location=(-0.22, fy, 1.14), bevel=0.006, mat_name="fuel_filter_white", col=col, parent=root)
    make_box("Engine_FuelFilterHead", size=(0.14, 0.22, 0.05),
             location=(-0.18, 3.48, 1.22), mat_name="cast_aluminum", col=col, parent=root)
    # Стартер 12V справа у маховика
    make_cylinder("Engine_StarterMotor", radius=0.058, depth=0.25, segments=18, axis="Y",
                  location=(0.22, 3.38, 0.88), bevel=0.008, mat_name="chassis_dark_steel", col=col, parent=root)
    make_cylinder("Engine_StarterSolenoid", radius=0.030, depth=0.14, segments=14, axis="Y",
                  location=(0.25, 3.38, 0.95), mat_name="chassis_dark_steel", col=col, parent=root)
    # Шестерёнчатый гидронасос 3-точечной навески и рулевого управления (справа спереди блока)
    make_box("Engine_HydraulicPump", size=(0.11, 0.13, 0.12),
             location=(0.22, 3.96, 0.98), bevel=0.010, mat_name="cast_aluminum", col=col, parent=root)
    make_tube_along_points("HydPump_LineToRear",
                           [(0.22, 3.90, 0.96), (0.24, 3.30, 0.94), (0.24, 2.40, 0.92), (0.24, 1.54, 0.96)],
                           radius=0.012, segments=10, samples=22, mat_name="machined_steel", col=col, parent=root)
