# -*- coding: utf-8 -*-
"""
Задний моторный отсек Mercedes-Benz Citaro O 530 (OM 906 hLA, R6 6.4L) — всё навесное оборудование,
видимое при открытии большой задней крышки двигателя (open_trunk = 1.0, кадры 13_trunk_open и 14_engine_bay!):
- 6-канальный чугунный выпускной коллектор + крупный турбокомпрессор Holset/BorgWarner (горячая + холодная улитки);
- Огромный вертикальный боковой радиатор + интеркулер (charge-air cooler) с 8-лопастным гидро-вентилятором у левой решётки (-X);
- Синие силиконовые патрубки наддува, алюминиевый впускной коллектор, огромный цилиндрический воздушный фильтр;
- Прозрачный расширительный бачок ОЖ с синим антифризом, генератор 24V, компрессор пневмотормозов + приводной ремень;
- Силовые опоры двигателя на задние лонжероны рамы!
"""

import math
import bpy

import specs as S
from geom_utils import (
    get_or_create_collection,
    make_box, make_cylinder, make_hollow_cylinder, make_tube_along_points,
)


def build_engine_bay(root, eng_root):
    """Собирает всё навесное оборудование в заднем моторном отсеке OM 906 hLA."""
    col = get_or_create_collection("07_EngineBay_OM906_Peripherals")
    xe, ye, ze = S.X_ENG, S.Y_ENG_CENTER, S.Z_CRANK_AXIS

    # 1. Силовые опоры-подрамники двигателя к главным лонжеронам рамы (0 floating!)
    for dy_m, mtag in [(-0.36, "Rear"), (0.38, "Front")]:
        make_box(f"OM906_SubframeCrossbar_{mtag}", size=(1.35, 0.085, 0.075),
                 location=(0.0, ye + dy_m, 0.34), mat_name="chassis_frame_grey", col=col, parent=root)
        make_box(f"OM906_MountBracketL_{mtag}", size=(0.12, 0.08, 0.16),
                 location=(xe - 0.16, ye + dy_m, 0.42), mat_name="forged_steel", col=col, parent=root)
        make_box(f"OM906_MountBracketR_{mtag}", size=(0.12, 0.08, 0.16),
                 location=(xe + 0.16, ye + dy_m, 0.42), mat_name="forged_steel", col=col, parent=root)

    # 2. 6-канальный чугунный выпускной коллектор + МАССИВНЫЙ ТУРБОКОМПРЕССОР справа от блока OM 906 (+X)
    cyl_ys = [ye + (-2.5 + i) * S.CYL_PITCH for i in range(6)]
    make_cylinder("OM906_ExhaustManifold_Log", radius=0.042, depth=0.78, segments=18, axis="Y",
                  location=(xe + 0.195, ye, ze + 0.44), mat_name="exhaust_cast_iron", col=col, parent=root)
    for i, yc in enumerate(cyl_ys):
        make_cylinder(f"OM906_ExhRunner_{i+1}", radius=0.026, depth=0.095, segments=12, axis="X",
                      location=(xe + 0.155, yc, ze + 0.44), mat_name="exhaust_cast_iron", col=col, parent=root)
    # Горячая (чугунная) и холодная (алюминиевая) улитки турбокомпрессора OM 906 hLA!
    xt, yt, zt = xe + 0.255, ye - 0.10, ze + 0.34
    make_cylinder("OM906_Turbo_HotSnail", radius=0.088, depth=0.092, segments=26, axis="Y",
                  location=(xt, yt + 0.055, zt), bevel=0.018, mat_name="exhaust_cast_iron", col=col, parent=root)
    make_cylinder("OM906_Turbo_CenterCHRA", radius=0.052, depth=0.095, segments=20, axis="Y",
                  location=(xt, yt, zt), mat_name="cast_iron_block", col=col, parent=root)
    make_cylinder("OM906_Turbo_ColdCompressor", radius=0.096, depth=0.088, segments=26, axis="Y",
                  location=(xt, yt - 0.062, zt), bevel=0.020, mat_name="machined_aluminum", col=col, parent=root)
    make_cylinder("OM906_Turbo_Wastegate", radius=0.026, depth=0.075, segments=16, axis="Y",
                  location=(xt + 0.085, yt, zt + 0.065), mat_name="machined_steel", col=col, parent=root)

    # 3. Алюминиевый впускной коллектор (слева от ГБЦ OM 906)
    make_cylinder("OM906_IntakeManifold_Plenum", radius=0.048, depth=0.78, segments=18, axis="Y",
                  location=(xe - 0.185, ye, ze + 0.48), mat_name="cast_aluminum", col=col, parent=root)
    for i, yc in enumerate(cyl_ys):
        make_cylinder(f"OM906_IntRunner_{i+1}", radius=0.024, depth=0.085, segments=12, axis="X",
                      location=(xe - 0.145, yc, ze + 0.48), mat_name="cast_aluminum", col=col, parent=root)

    # 4. ОГРОМНЫЙ БОКОВОЙ РАДИАТОР + ИНТЕРКУЛЕР И ГИДРОВЕНТИЛЯТОР слева (X = -1.08 м, у левой решётки!)
    x_rad = -1.08
    y_rad = -5.16
    z_rad = 0.94
    make_box("Bus_SideRadiator_Frame", size=(0.14, 0.96, 0.76),
             location=(x_rad, y_rad, z_rad), bevel=0.014,
             mat_name="chassis_black", col=col, parent=root)
    make_box("Bus_SideRadiator_Core", size=(0.11, 0.88, 0.68),
             location=(x_rad, y_rad, z_rad), mat_name="radiator_fins", col=col, parent=root)
    # Нижние и верхние кронштейны крепления радиатора к кузову и лонжерону (0 floating!)
    make_box("Bus_SideRadiator_BotBracket", size=(0.45, 0.92, 0.055),
             location=(-0.88, y_rad, 0.54), mat_name="chassis_frame_grey", col=col, parent=root)
    make_box("Bus_SideRadiator_TopBracket", size=(0.24, 0.92, 0.045),
             location=(-1.06, y_rad, 1.34), mat_name="chassis_frame_grey", col=col, parent=root)
    # Кожух и огромный 8-лопастной вентилятор охлаждения радиатора (Ø0.58 м!)
    make_hollow_cylinder("Bus_RadFan_Shroud", r_outer=0.31, r_inner=0.285, depth=0.14,
                         segments=32, axis="X", location=(x_rad + 0.12, y_rad, z_rad),
                         mat_name="trim_black_matte", col=col, parent=root)
    make_cylinder("Bus_RadFan_Hub", radius=0.075, depth=0.12, segments=20, axis="X",
                  location=(x_rad + 0.13, y_rad, z_rad), mat_name="cast_aluminum", col=col, parent=root)
    for k in range(8):
        a = 2.0 * math.pi * k / 8.0
        make_box(f"Bus_RadFan_Blade_{k}", size=(0.022, 0.075, 0.21),
                 location=(x_rad + 0.13, y_rad + 0.155 * math.cos(a), z_rad + 0.155 * math.sin(a)),
                 rotation=(a + 0.42, 0.22, 0.0), bevel=0.004,
                 mat_name="trim_black_matte", col=col, parent=root)

    # Синие силиконовые и алюминиевые патрубки интеркулера (Турбина -> Интеркулер -> Впускной коллектор!)
    make_tube_along_points(
        "OM906_ChargePipe_TurboToIC",
        [(xt, yt - 0.10, zt + 0.08), (xt, -5.58, 1.08), (-0.45, -5.60, 1.18), (x_rad + 0.08, -5.50, 1.16)],
        radius=0.036, segments=14, samples=20, mat_name="hose_silicone_blue", col=col, parent=root
    )
    make_tube_along_points(
        "OM906_ChargePipe_ICToIntake",
        [(x_rad + 0.08, -4.82, 1.16), (-0.78, -4.82, 1.14), (xe - 0.185, -4.88, ze + 0.48)],
        radius=0.036, segments=14, samples=16, mat_name="machined_aluminum", col=col, parent=root
    )
    # Толстые шланги системы охлаждения (Двигатель <-> Радиатор)
    make_tube_along_points(
        "OM906_CoolantHose_Upper",
        [(xe - 0.10, -5.56, ze + 0.45), (-0.68, -5.56, 0.96), (x_rad + 0.06, -5.45, 0.96)],
        radius=0.028, segments=12, samples=14, mat_name="rubber_black", col=col, parent=root
    )
    make_tube_along_points(
        "OM906_CoolantHose_Lower",
        [(xe - 0.12, -5.48, ze + 0.04), (-0.72, -5.48, 0.62), (x_rad + 0.06, -5.40, 0.66)],
        radius=0.028, segments=12, samples=14, mat_name="rubber_black", col=col, parent=root
    )

    # 5. Задний ременной привод OM 906 hLA (прямо перед глазами при открытии задней крышки!):
    # 2 мощных генератора 24V (140A) + помпа ОЖ + натяжитель + многоручьевой ремень!
    y_belt = S.Y_ENG_REAR - 0.010  # -5.670
    make_cylinder("OM906_Alternator1_24V", radius=0.082, depth=0.18, segments=22, axis="Y",
                  location=(xe + 0.24, y_belt + 0.14, ze + 0.16), bevel=0.012,
                  mat_name="cast_aluminum", col=col, parent=root)
    make_box("OM906_Alternator1_Bracket", size=(0.14, 0.08, 0.06),
             location=(xe + 0.17, y_belt + 0.16, ze + 0.15), mat_name="forged_steel", col=col, parent=root)
    make_cylinder("OM906_Alternator1_Pulley", radius=0.044, depth=0.042, segments=20, axis="Y",
                  location=(xe + 0.24, y_belt, ze + 0.16), mat_name="machined_steel", col=col, parent=root)
    make_cylinder("OM906_Alternator2_24V", radius=0.076, depth=0.16, segments=22, axis="Y",
                  location=(xe - 0.24, y_belt + 0.14, ze + 0.18), bevel=0.012,
                  mat_name="cast_aluminum", col=col, parent=root)
    make_box("OM906_Alternator2_Bracket", size=(0.14, 0.08, 0.06),
             location=(xe - 0.17, y_belt + 0.16, ze + 0.17), mat_name="forged_steel", col=col, parent=root)
    make_cylinder("OM906_Alternator2_Pulley", radius=0.042, depth=0.042, segments=20, axis="Y",
                  location=(xe - 0.24, y_belt, ze + 0.18), mat_name="machined_steel", col=col, parent=root)
    make_cylinder("OM906_WaterPump_Pulley", radius=0.062, depth=0.044, segments=22, axis="Y",
                  location=(xe, y_belt, ze + 0.26), mat_name="forged_steel", col=col, parent=root)
    # Ремень навесных агрегатов (замкнутый контур по шкивам!)
    make_tube_along_points(
        "OM906_SerpentineBelt",
        [(xe, y_belt, ze - 0.115),
         (xe + 0.11, y_belt, ze - 0.04),
         (xe + 0.28, y_belt, ze + 0.16),
         (xe + 0.05, y_belt, ze + 0.32),
         (xe - 0.28, y_belt, ze + 0.18),
         (xe - 0.11, y_belt, ze - 0.04)],
        radius=0.012, segments=8, samples=28, closed=True, mat_name="timing_belt", col=col, parent=root
    )

    # 6. Правая сторона моторного отсека (+X = +0.20..+1.05): воздушный фильтр, расширительный бачок ОЖ,
    # бачок ГУР, компрессор пневмосистемы и маслофильтр!
    make_cylinder("Bus_AirFilter_Canister", radius=0.165, depth=0.58, segments=28, axis="Y",
                  location=(0.56, -5.24, 1.06), bevel=0.022,
                  mat_name="trim_black_matte", col=col, parent=root)
    for dy_f in (-0.18, 0.18):
        make_box(f"Bus_AirFilter_Bracket_{'F' if dy_f > 0 else 'R'}", size=(0.36, 0.036, 0.24),
                 location=(0.56, -5.24 + dy_f, 1.24), mat_name="chassis_frame_grey", col=col, parent=root)
    make_tube_along_points(
        "Bus_AirFilter_IntakePipe",
        [(0.56, -5.50, 1.04), (0.28, -5.54, 0.96), (xt, yt - 0.10, zt)],
        radius=0.045, segments=14, samples=14, mat_name="rubber_black", col=col, parent=root
    )
    # Прозрачный расширительный бачок ОЖ (вверху моторного отсека, виден сразу при открытой крышке!)
    make_box("Bus_CoolantTank_Body", size=(0.36, 0.18, 0.22),
             location=(0.12, -5.66, 1.22), bevel=0.024,
             mat_name="tank_translucent", col=col, parent=root)
    make_box("Bus_CoolantTank_Fluid", size=(0.32, 0.15, 0.13),
             location=(0.12, -5.66, 1.18), bevel=0.012,
             mat_name="coolant_blue", col=col, parent=root)
    make_cylinder("Bus_CoolantTank_Cap", radius=0.032, depth=0.035, axis="Z",
                  location=(0.22, -5.66, 1.345), mat_name="cap_blue", col=col, parent=root)
    make_box("Bus_CoolantTank_Mount", size=(0.38, 0.04, 0.14),
             location=(0.12, -5.58, 1.32), mat_name="chassis_black", col=col, parent=root)

    # Масляный фильтр и топливный сепаратор сзади справа от двигателя
    make_cylinder("OM906_OilFilter_Can", radius=0.056, depth=0.19, segments=20, axis="Z",
                  location=(0.14, -5.42, 0.72), bevel=0.010, mat_name="livery_drivesim_blue", col=col, parent=root)
    make_box("OM906_OilFilter_Header", size=(0.18, 0.12, 0.06),
             location=(0.04, -5.42, 0.80), mat_name="cast_aluminum", col=col, parent=root)
    make_cylinder("OM906_AirCompressor", radius=0.068, depth=0.22, segments=20, axis="Y",
                  location=(xe - 0.190, -4.96, ze + 0.10), mat_name="cast_iron_block", col=col, parent=root)
