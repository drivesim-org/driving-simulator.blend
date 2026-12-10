# -*- coding: utf-8 -*-
"""
Навесное оборудование и задний моторный отсек Setra S 315 NF (1996) с горизонтальным
дизелем OM 457 hLA (R6 12.0L, 299 л.с.):
- Массивный выпускной коллектор R6 + крупный турбокомпрессор Holset/KKK (горячая и холодная улитки!);
- Синие силиконовые патрубки наддува, огромный интеркулер и боковой/задний радиатор охлаждения
  с гидромуфтой и 8-лопастным вентилятором (виден через открытую заднюю крышку и правый люк RL!);
- Ременный привод на заднем торце коленвала (2 автобусных генератора 28V + компрессор кондиционера + насос ГУР!);
- Крупный цилиндрический корпус воздушного фильтра, расширительный бачок ОЖ и опоры двигателя в раму!
"""

import math
import bpy

import specs as S
from geom_utils import (
    get_or_create_collection,
    make_box, make_cylinder, make_hollow_cylinder, make_tube_along_points,
)


def build_engine_bay(root, eng_root):
    """Строит обвязку и навесное оборудование 12-литрового горизонтального дизеля OM 457 hLA."""
    col = get_or_create_collection("07_EngineBay_OM457_Ancillaries")

    # === 1. ВЫПУСКНОЙ И ВПУСКНОЙ КОЛЛЕКТОРЫ НА ГОРИЗОНТАЛЬНОМ БЛОКЕ OM 457 (в локальных координатах eng_root!) ===
    cyl_ys = [(-2.5 + i) * S.CYL_PITCH for i in range(6)]
    # Впускной ресивер (алюминиевый, сверху блока — при наклоне +76° локальный -X смотрит вверх +Z!)
    make_cylinder("OM457_IntakePlenum", radius=0.058, depth=0.98, segments=20, axis="Y",
                  location=(-0.205, 0.0, 0.560), bevel=0.012,
                  mat_name="cast_aluminum", col=col, parent=eng_root)
    for i, yc in enumerate(cyl_ys):
        make_cylinder(f"OM457_IntakeRunner_{i+1}", radius=0.032, depth=0.14, segments=14, axis="X",
                      location=(-0.155, yc, 0.545), mat_name="cast_aluminum", col=col, parent=eng_root)
        # Выпускной чугунный патрубок (снизу/сбоку блока: локальный +X -> смотрит чуть вниз и назад)
        make_cylinder(f"OM457_ExhaustRunner_{i+1}", radius=0.032, depth=0.14, segments=14, axis="X",
                      location=(0.165, yc, 0.535), mat_name="exhaust_cast_iron", col=col, parent=eng_root)
    make_cylinder("OM457_ExhaustManifold", radius=0.050, depth=0.96, segments=18, axis="Y",
                  location=(0.215, 0.0, 0.535), bevel=0.010,
                  mat_name="exhaust_cast_iron", col=col, parent=eng_root)

    # === 2. МАССИВНЫЙ ТУРБОКОМПРЕССОР HOLSET / KKK OM 457 hLA (виден прямо при открытии задней крышки!) ===
    # Ставим в мировых координатах, жёстко пристыкованным к выпускному коллектору и напорным патрубкам!
    tx, ty, tz = 0.42, -5.22, 0.68
    make_cylinder("OM457_Turbo_CenterCHRA", radius=0.062, depth=0.125, segments=22, axis="Y",
                  location=(tx, ty, tz), mat_name="cast_iron_block", col=col, parent=root)
    make_cylinder("OM457_Turbo_HotTurbine", radius=0.102, depth=0.088, segments=28, axis="Y",
                  location=(tx, ty - 0.082, tz), bevel=0.016,
                  mat_name="exhaust_cast_iron", col=col, parent=root)
    make_cylinder("OM457_Turbo_ColdCompressor", radius=0.112, depth=0.092, segments=28, axis="Y",
                  location=(tx, ty + 0.085, tz), bevel=0.018,
                  mat_name="machined_aluminum", col=col, parent=root)
    # Подводящая труба выхлопных газов от коллектора к турбине
    make_tube_along_points("OM457_Turbo_InletPipe",
                           [(0.18, -5.22, 0.48), (0.34, -5.26, 0.56), (tx, ty - 0.08, tz)],
                           radius=0.044, segments=14, samples=10, mat_name="exhaust_cast_iron", col=col, parent=root)

    # === 3. ИНТЕРКУЛЕР, БОКОВОЙ РАДИАТОР ОХЛАЖДЕНИЯ И ГИДРОМУФТА ВЕНТИЛЯТОРА (правый задний угол, X = +0.78..+1.06!) ===
    # Крупный блок радиатора и интеркулера стоит вдоль правого борта за задней осью (напротив жабр люка RL!)
    make_box("EngineBay_RadiatorCore", size=(0.11, 0.96, 0.58),
             location=(0.94, -4.85, 0.64), bevel=0.012,
             mat_name="radiator_fins", col=col, parent=root)
    make_box("EngineBay_IntercoolerCore", size=(0.08, 0.88, 0.52),
             location=(0.82, -4.85, 0.64), bevel=0.010,
             mat_name="cast_aluminum", col=col, parent=root)
    # Рама-кожух радиатора + 8-лопастной вентилятор с гидроприводом
    make_hollow_cylinder("EngineBay_FanShroud", r_outer=0.25, r_inner=0.215, depth=0.10,
                         segments=28, axis="X", location=(0.74, -4.85, 0.64),
                         mat_name="trim_black_matte", col=col, parent=root)
    make_cylinder("EngineBay_FanHub", radius=0.068, depth=0.11, segments=20, axis="X",
                  location=(0.74, -4.85, 0.64), mat_name="cast_aluminum", col=col, parent=root)
    for k in range(8):
        ang = math.radians(k * 45.0)
        make_box(f"EngineBay_FanBlade_{k}", size=(0.016, 0.17, 0.056),
                 location=(0.74, -4.85 + 0.125 * math.cos(ang), 0.64 + 0.125 * math.sin(ang)),
                 rotation=(ang, 0.35, 0.0), mat_name="trim_black_matte", col=col, parent=root)
    # Крепление радиатора к нижней раме и верхней палубе (0 floating!)
    for dy_r in (-0.42, 0.42):
        make_box(f"EngineBay_RadiatorBracket_{dy_r:+.2f}", size=(0.24, 0.048, 0.68),
                 location=(0.88, -4.85 + dy_r, 0.58), mat_name="chassis_frame_grey", col=col, parent=root)

    # Синие силиконовые патрубки наддува (турбина -> интеркулер -> впускной коллектор OM 457!)
    make_tube_along_points("OM457_ChargePipe_TurboToIC",
                           [(tx, ty + 0.09, tz + 0.08), (0.62, -5.05, 0.84), (0.82, -4.92, 0.82)],
                           radius=0.040, segments=14, samples=12, mat_name="silicone_hose_blue", col=col, parent=root)
    make_tube_along_points("OM457_ChargePipe_ICToIntake",
                           [(0.82, -4.65, 0.82), (0.50, -4.70, 0.86), (0.14, -4.92, 0.82)],
                           radius=0.042, segments=14, samples=12, mat_name="silicone_hose_blue", col=col, parent=root)
    # Резиновый патрубок ОЖ от радиатора к двигателю
    make_tube_along_points("OM457_CoolantHose_Main",
                           [(0.90, -5.25, 0.78), (0.58, -5.42, 0.78), (0.15, -5.48, 0.74)],
                           radius=0.028, segments=12, samples=10, mat_name="rubber_black", col=col, parent=root)

    # === 4. РЕМЕННЫЙ ПРИВОД НА ЗАДНЕМ ТОРЦЕ OM 457 (2 ГЕНЕРАТОРА 28V, КОМПРЕССОР КОНДИЦИОНЕРА И РЕМНИ!) ===
    # Стоят прямо на виду при открытии задней крышки (Y = -5.76..-5.82)!
    # Генератор 1 (28V 140A) и Генератор 2 (28V 140A) + компрессор кондиционера Bock!
    anc_specs = [
        ("Alternator_28V_1", -0.68, -5.58, 0.68, 0.082, 0.22, "cast_aluminum"),
        ("Alternator_28V_2", -0.64, -5.58, 0.44, 0.078, 0.22, "cast_aluminum"),
        ("AC_Compressor_Bock", 0.02, -5.55, 0.80, 0.090, 0.28, "chassis_frame_grey"),
    ]
    for aname, ax, ay, az, ar, alen, amat in anc_specs:
        make_cylinder(aname, radius=ar, depth=alen, segments=22, axis="Y",
                      location=(ax, ay, az), bevel=0.010, mat_name=amat, col=col, parent=root)
        # Шкив навесного на уровне заднего демпфера коленвала (Y = -5.795)
        make_cylinder(f"{aname}_Pulley", radius=ar * 0.56, depth=0.036, segments=20, axis="Y",
                      location=(ax, -5.795, az), mat_name="forged_steel", col=col, parent=root)
        # Кронштейн крепления к картеру OM 457 (0 floating!)
        make_tube_along_points(f"{aname}_Mount", [(ax, ay + 0.04, az), (S.X_ENG, ay + 0.04, S.Z_CRANK_AXIS)],
                               radius=0.024, segments=8, samples=4, mat_name="chassis_frame_grey", col=col, parent=root)

    # Поликлиновой приводной ремень на заднем торце двигателя (связывает коленвал, генераторы и компрессор!)
    belt_pts = [
        (S.X_ENG, -5.795, S.Z_CRANK_AXIS - 0.11),
        (-0.68,   -5.795, 0.42),
        (-0.72,   -5.795, 0.70),
        ( 0.02,   -5.795, 0.84),
        (S.X_ENG + 0.11, -5.795, S.Z_CRANK_AXIS),
    ]
    make_tube_along_points("OM457_SerpentineBelt", belt_pts, radius=0.011, segments=8, samples=26,
                           closed=True, mat_name="rubber_black", col=col, parent=root)

    # === 5. КОРПУС ВОЗДУШНОГО ФИЛЬТРА, РАСШИРИТЕЛЬНЫЙ БАЧОК ОЖ И ОПОРЫ ДВИГАТЕЛЯ В РАМУ ===
    # Крупный цилиндрический воздушный фильтр Mann+Hummel слева-сзади (виден при open_trunk!)
    make_cylinder("EngineBay_AirFilter_Drum", radius=0.145, depth=0.58, segments=28, axis="Y",
                  location=(-0.92, -5.18, 0.72), bevel=0.018,
                  mat_name="trim_black_matte", col=col, parent=root)
    make_tube_along_points("EngineBay_AirFilter_Duct",
                           [(-0.92, -4.88, 0.74), (-0.42, -4.78, 0.82), (0.34, -5.06, 0.74)],
                           radius=0.048, segments=14, samples=12, mat_name="rubber_black", col=col, parent=root)
    make_box("EngineBay_AirFilter_Bracket", size=(0.24, 0.36, 0.24),
             location=(-0.96, -5.18, 0.58), mat_name="chassis_frame_grey", col=col, parent=root)

    # Белый полупрозрачный расширительный бачок ОЖ с жёлтой крышкой (справа-сзади сверху, прямо на виду!)
    make_box("EngineBay_CoolantTank", size=(0.30, 0.22, 0.22),
             location=(0.62, -5.66, 0.82), bevel=0.022,
             mat_name="coolant_tank_white", col=col, parent=root)
    make_cylinder("EngineBay_CoolantCap", radius=0.032, depth=0.028, segments=16, axis="Z",
                  location=(0.62, -5.66, 0.94), mat_name="cap_yellow", col=col, parent=root)
    make_box("EngineBay_CoolantBracket", size=(0.34, 0.08, 0.16),
             location=(0.62, -5.58, 0.78), mat_name="chassis_frame_grey", col=col, parent=root)

    # 4 мощные резинометаллические опоры-подушки двигателя OM 457 к ферменной раме (0 floating!)
    for (mx, my) in [(-0.52, -4.82), (0.32, -4.82), (-0.52, -5.58), (0.32, -5.58)]:
        make_box(f"OM457_EngineMount_{mx:+.1f}_{my:+.1f}", size=(0.14, 0.14, 0.30),
                 location=(mx, my, 0.42), bevel=0.012,
                 mat_name="chassis_frame_grey", col=col, parent=root)
