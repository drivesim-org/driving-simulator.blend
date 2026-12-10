# -*- coding: utf-8 -*-
"""
Модуль многодискового мокрого сцепления в масляной ванне и секвентальной 6-ступенчатой КПП
с копирным валом (Shift Drum) для классического дорожного мотоцикла 650cc (`generic_motorcycle`):
- Первичная косозубая передача от коленвала на большую ведомую шестерню корзины сцепления;
- Многодисковое мокрое сцепление справа (+X): фрезерованная алюминиевая корзина с прорезями,
  внутренний барабан, 6 фрикционных + 5 стальных чередующихся дисков, нажимная плита с 5 пружинами
  и болтами + выжимной механизм;
- Секвентальная 6-ступенчатая КПП: первичный (Mainshaft) и вторичный/выходной (Countershaft) валы
  с 6 парами зубчатых шестерён в идеальном зацеплении (`r_m + r_c = 0.112 м`!), кулачковые муфты;
- Копирный вал (Shift Drum) с 3 фигурными канавками, звёздочкой фиксатора (Shift Star) и 3 вилками
  переключения передач (Shift Forks) на направляющей оси!
- Выходной вал КПП выходит налево (`X = -0.098`) прямо в ведущую звёздочку цепи `15T`!
- Внешние правые и верхние разрезные крышки названы `Gbx_Cut_*`, чтобы мгновенно открывать
  кристально чистый учебный разрез в кадре `16_gearbox_cutaway.jpg`!
"""

import math
import bpy
import bmesh
from mathutils import Vector, Matrix

import specs as S
from geom_utils import (
    get_or_create_collection, make_empty, make_box, make_beam, make_rod,
    make_cylinder, make_hollow_cylinder, make_coil_spring, make_helical_gear,
    make_uv_disc, create_mesh_object,
)


def build_gearbox_and_clutch(root):
    col_gbx = get_or_create_collection("10_Gearbox_6Speed_WetClutch")
    pivots = {}

    ym, zm = S.Y_MAINSHAFT, S.Z_MAINSHAFT       # (-0.030, 0.398)
    yc, zc = S.Y_COUNTERSHAFT, S.Z_COUNTERSHAFT # (-0.135, 0.358)
    yd, zd = S.Y_SHIFT_DRUM, S.Z_SHIFT_DRUM     # (-0.088, 0.292)

    # =========================================================================
    # 1. ПЕРВИЧНЫЙ И ВТОРИЧНЫЙ ВАЛЫ 6-СТУПЕНЧАТОЙ СЕКВЕНТАЛЬНОЙ КПП (6 ПАР ШЕСТЕРЁН!)
    # =========================================================================
    # Пивот первичного вала и корзины мокрого сцепления
    clutch_piv = make_empty("Gearbox_Clutch_Pivot", location=(0.0, ym, zm),
                            col=col_gbx, parent=root, size=0.04)
    pivots["Clutch"] = clutch_piv

    # Первичный вал (Mainshaft) со шлицами и подшипниками
    make_cylinder("Gbx_Mainshaft", radius=0.012, depth=0.280, segments=22, axis="X",
                  location=(+0.035, 0.0, 0.0), mat_name="machined_steel", col=col_gbx, parent=clutch_piv)
    for bx in (-0.085, +0.092):
        make_hollow_cylinder(f"Gbx_MainBearing_{int(bx*100)}", r_outer=0.026, r_inner=0.012, depth=0.014,
                             segments=24, axis="X", location=(bx, 0.0, 0.0),
                             mat_name="chrome", col=col_gbx, parent=clutch_piv)

    # Вторичный/выходной вал (Countershaft) — выходит налево до X = -0.105 прямо в ведущую звезду 15T!
    cnt_piv = make_empty("Gearbox_Countershaft_Pivot", location=(0.0, yc, zc),
                         col=col_gbx, parent=root, size=0.04)
    pivots["Countershaft"] = cnt_piv
    make_cylinder("Gbx_Countershaft", radius=0.013, depth=0.220, segments=22, axis="X",
                  location=(-0.010, 0.0, 0.0), mat_name="machined_steel", col=col_gbx, parent=cnt_piv)
    for bx in (-0.085, +0.092):
        make_hollow_cylinder(f"Gbx_CntBearing_{int(bx*100)}", r_outer=0.027, r_inner=0.013, depth=0.014,
                             segments=24, axis="X", location=(bx, 0.0, 0.0),
                             mat_name="chrome", col=col_gbx, parent=cnt_piv)

    # 6 ПАР ШЕСТЕРЁН (1..6 передачи) с точной суммой делительных радиусов R_m + R_c = 0.112 м (зуб в зуб!)
    # (x_pos, teeth_m, r_m, teeth_c, r_c, is_sliding_m, is_sliding_c)
    gear_pairs = [
        (-0.062, 14, 0.030, 38, 0.082, False, True),   # 1-я передача (самая тяговая)
        (-0.036, 18, 0.038, 34, 0.074, True,  False),  # 2-я передача
        (-0.010, 21, 0.045, 31, 0.067, False, True),   # 3-я передача
        (+0.016, 24, 0.051, 28, 0.061, True,  False),  # 4-я передача
        (+0.042, 26, 0.056, 26, 0.056, False, True),   # 5-я передача
        (+0.068, 28, 0.060, 24, 0.052, False, False),  # 6-я передача (овердрайв)
    ]
    for gi, (gx, tm, rm, tc, rc, sl_m, sl_c) in enumerate(gear_pairs, start=1):
        # Шестерня на первичном валу
        make_helical_gear(
            f"Gbx_Gear{gi}_Main", teeth=tm, pitch_radius=rm, width=0.015, bore_radius=0.012,
            helix_deg=0.0, axis="X", location=(gx, 0.0, 0.0),
            mat_name="machined_steel" if gi % 2 == 1 else "forged_steel",
            col=col_gbx, parent=clutch_piv, slices=1
        )
        # Шестерня на вторичном валу
        make_helical_gear(
            f"Gbx_Gear{gi}_Counter", teeth=tc, pitch_radius=rc, width=0.015, bore_radius=0.013,
            helix_deg=0.0, axis="X", location=(gx, 0.0, 0.0),
            mat_name="forged_steel" if gi % 2 == 1 else "machined_steel",
            col=col_gbx, parent=cnt_piv, slices=1
        )
        # Кулачковая втулка-кольцо под вилку переключения передач на скользящих шестернях
        if sl_m:
            make_hollow_cylinder(f"Gbx_DogCollar_M{gi}", r_outer=0.023, r_inner=0.014, depth=0.008,
                                 segments=20, axis="X", location=(gx + 0.010, 0.0, 0.0),
                                 mat_name="bronze_brass", col=col_gbx, parent=clutch_piv)
        if sl_c:
            make_hollow_cylinder(f"Gbx_DogCollar_C{gi}", r_outer=0.026, r_inner=0.015, depth=0.008,
                                 segments=20, axis="X", location=(gx + 0.010, 0.0, 0.0),
                                 mat_name="bronze_brass", col=col_gbx, parent=cnt_piv)

    # =========================================================================
    # 2. МНОГОДИСКОВОЕ МОКРОЕ СЦЕПЛЕНИЕ В МАСЛЯНОЙ ВАННЕ (СПРАВА НА ПЕРВИЧНОМ ВАЛУ!)
    # =========================================================================
    # Большая косозубая ведомая шестерня первичной передачи на тыльной стороне корзины сцепления (X = +0.132!)
    # Межцентровое расстояние коленвал (0.085, 0.360) <-> первичный вал (-0.030, 0.398) = 0.1211 м!
    # Ведущая шестерня коленвала R = 0.036 -> ведомая шестерня корзины сцепления R = 0.085 м (зуб в зуб!)
    make_helical_gear(
        "Clutch_PrimaryDrivenGear", teeth=56, pitch_radius=0.084, width=0.018, bore_radius=0.026,
        helix_deg=-18.0, axis="X", location=(+0.132, 0.0, 0.0),
        mat_name="forged_steel", col=col_gbx, parent=clutch_piv, slices=2
    )
    # Алюминиевая фрезерованная корзина сцепления с 12 зубчатыми пальцами-прорезями (Clutch Basket!)
    make_hollow_cylinder("Clutch_BasketBackplate", r_outer=0.074, r_inner=0.020, depth=0.010,
                         segments=36, axis="X", location=(+0.146, 0.0, 0.0),
                         mat_name="aluminum_satin", col=col_gbx, parent=clutch_piv)
    bm_fingers = bmesh.new()
    for fi in range(12):
        ang = 2.0 * math.pi * fi / 12.0
        m_f = (
            Matrix.Translation((+0.172, 0.068 * math.cos(ang), 0.068 * math.sin(ang)))
            @ Matrix.Rotation(ang, 4, "X")
            @ Matrix.Diagonal((0.046, 0.010, 0.016, 1.0))
        )
        bmesh.ops.create_cube(bm_fingers, size=1.0, matrix=m_f)
    create_mesh_object("Clutch_BasketFingers", bm_fingers, mat_name="aluminum_machined",
                       col=col_gbx, parent=clutch_piv, smooth=True, edge_split_deg=35.0)

    # Внутренний шлицевой барабан сцепления (Inner Clutch Hub)
    make_hollow_cylinder("Clutch_InnerHub", r_outer=0.044, r_inner=0.014, depth=0.040,
                         segments=28, axis="X", location=(+0.170, 0.0, 0.0),
                         mat_name="aluminum_cast", col=col_gbx, parent=clutch_piv)

    # ПАКЕТ ИЗ 11 ЧЕРЕДУЮЩИХСЯ МОКРЫХ ДИСКОВ СЦЕПЛЕНИЯ (6 фрикционных + 5 стальных!)
    for di in range(11):
        dx = 0.152 + di * 0.0036
        if di % 2 == 0:
            # Фрикционный пробково-кевларовый диск с наружными ушками в прорези корзины
            make_hollow_cylinder(f"Clutch_FrictionPlate_{di//2+1}", r_outer=0.067, r_inner=0.046, depth=0.0024,
                                 segments=32, axis="X", location=(dx, 0.0, 0.0),
                                 mat_name="clutch_friction_plate", col=col_gbx, parent=clutch_piv)
        else:
            # Блестящий полированный стальной ведомый диск
            make_hollow_cylinder(f"Clutch_SteelPlate_{di//2+1}", r_outer=0.063, r_inner=0.042, depth=0.0018,
                                 segments=32, axis="X", location=(dx, 0.0, 0.0),
                                 mat_name="chrome", col=col_gbx, parent=clutch_piv)

    # Нажимная плита сцепления (Pressure Plate) + 5 винтовых пружин с болтами + выжимной грибок!
    make_hollow_cylinder("Clutch_PressurePlate", r_outer=0.066, r_inner=0.018, depth=0.009,
                         segments=32, axis="X", location=(+0.194, 0.0, 0.0),
                         mat_name="aluminum_machined", col=col_gbx, parent=clutch_piv)
    for si in range(5):
        ang = 2.0 * math.pi * si / 5.0
        sy, sz = 0.036 * math.cos(ang), 0.036 * math.sin(ang)
        # Пружина сцепления (ось X -> поворот вокруг Y на 90°!)
        make_coil_spring(f"Clutch_Spring_{si+1}", radius=0.0085, wire_radius=0.0020, height=0.026,
                         turns=5.5, segs_per_turn=14, wire_segs=6,
                         location=(+0.205, sy, sz), rotation=(0.0, math.radians(90.0), 0.0),
                         mat_name="shock_spring_red", col=col_gbx, parent=clutch_piv)
        make_cylinder(f"Clutch_SpringBolt_{si+1}", radius=0.006, depth=0.014, segments=6, axis="X",
                      location=(+0.217, sy, sz), mat_name="chrome", col=col_gbx, parent=clutch_piv)
    # Центральный выжимной подшипник и грибок
    make_cylinder("Clutch_ReleaseMushroom", radius=0.014, depth=0.022, segments=20, axis="X",
                  location=(+0.206, 0.0, 0.0), bevel=0.002,
                  mat_name="bronze_brass", col=col_gbx, parent=clutch_piv)

    # =========================================================================
    # 3. КОПИРНЫЙ ВАЛ (SHIFT DRUM) С КАНАВКАМИ, ЗВЁЗДОЧКОЙ И 3 ВИЛКАМИ ПЕРЕКЛЮЧЕНИЯ!
    # =========================================================================
    # Стальной барабан копирного вала
    make_cylinder("Gbx_ShiftDrum_Body", radius=0.020, depth=0.145, segments=28, axis="X",
                  location=(+0.002, yd, zd), bevel=0.003,
                  mat_name="forged_steel", col=col_gbx, parent=root)
    # 3 фигурные криволинейные канавки-треки на поверхности копирного вала (бронзово-контрастные кольца!)
    for gi, gx in enumerate((-0.044, +0.002, +0.048)):
        bm_tr = bmesh.new()
        n_seg = 32
        r_tr = 0.0212
        for k in range(n_seg):
            a0 = 2.0 * math.pi * k / n_seg
            a1 = 2.0 * math.pi * ((k + 1) % n_seg) / n_seg
            # Волнообразный изгиб канавки копирного вала (как на реальном Shift Drum!)
            dx0 = 0.0065 * math.sin(a0 * 2.0 + gi * 1.4)
            dx1 = 0.0065 * math.sin(a1 * 2.0 + gi * 1.4)
            v0 = bm_tr.verts.new((gx + dx0 - 0.0028, yd + r_tr * math.cos(a0), zd + r_tr * math.sin(a0)))
            v1 = bm_tr.verts.new((gx + dx0 + 0.0028, yd + r_tr * math.cos(a0), zd + r_tr * math.sin(a0)))
            v2 = bm_tr.verts.new((gx + dx1 + 0.0028, yd + r_tr * math.cos(a1), zd + r_tr * math.sin(a1)))
            v3 = bm_tr.verts.new((gx + dx1 - 0.0028, yd + r_tr * math.cos(a1), zd + r_tr * math.sin(a1)))
            bm_tr.faces.new((v0, v1, v2, v3))
        create_mesh_object(f"Gbx_ShiftDrum_Track{gi+1}", bm_tr, mat_name="bronze_brass",
                           col=col_gbx, parent=root, smooth=True)

    # Звёздочка фиксатора передач (Shift Star) справа на копирном валу + подпружиненный ролик-фиксатор!
    make_helical_gear("Gbx_ShiftStar", teeth=6, pitch_radius=0.022, width=0.009, bore_radius=0.008,
                      helix_deg=0.0, axis="X", location=(+0.080, yd, zd),
                      mat_name="chrome", col=col_gbx, parent=root, slices=1)
    make_beam("Gbx_DetentArm", (+0.080, yd + 0.042, zd - 0.015), (+0.080, yd + 0.020, zd + 0.018),
              width=0.008, height=0.010, mat_name="machined_steel", col=col_gbx, parent=root)
    make_cylinder("Gbx_DetentRoller", radius=0.006, depth=0.012, segments=14, axis="X",
                  location=(+0.080, yd + 0.020, zd + 0.018), mat_name="bronze_brass", col=col_gbx, parent=root)

    # Направляющая ось вилок переключения + 3 бронзово-стальные вилки (Shift Forks), охватывающие шестерни!
    y_frod, z_frod = -0.086, 0.342
    make_cylinder("Gbx_ShiftFork_GuideRod", radius=0.0065, depth=0.175, segments=16, axis="X",
                  location=(+0.002, y_frod, z_frod), mat_name="chrome", col=col_gbx, parent=root)
    fork_specs = [
        ("Fork1_Cnt", -0.052, yc, zc),
        ("Fork2_Main", -0.026, ym, zm),
        ("Fork3_Cnt", +0.052, yc, zc),
    ]
    for fname, fx, ty, tz in fork_specs:
        # Ступица вилки на направляющей оси + палец в канавку копирного вала + U-образный захват шестерни!
        make_cylinder(f"Gbx_{fname}_Hub", radius=0.011, depth=0.016, segments=16, axis="X",
                      location=(fx, y_frod, z_frod), mat_name="bronze_brass", col=col_gbx, parent=root)
        make_rod(f"Gbx_{fname}_DrumPin", (fx, y_frod, z_frod), (fx, yd, zd + 0.018),
                 radius=0.0045, segments=10, mat_name="bronze_brass", col=col_gbx, parent=root)
        make_beam(f"Gbx_{fname}_JawA", (fx, y_frod, z_frod), (fx, ty, tz + 0.024),
                  width=0.007, height=0.012, mat_name="bronze_brass", col=col_gbx, parent=root)
        make_beam(f"Gbx_{fname}_JawB", (fx, y_frod, z_frod), (fx, ty, tz - 0.024),
                  width=0.007, height=0.012, mat_name="bronze_brass", col=col_gbx, parent=root)

    # Вал переключения передач от левой лапки КПП внутрь к копирному валу!
    make_cylinder("Gbx_ShiftSpindle", radius=0.0075, depth=0.225, segments=14, axis="X",
                  location=(-0.025, yd, zd - 0.002), mat_name="machined_steel", col=col_gbx, parent=root)

    # =========================================================================
    # 4. ВНЕШНИЙ КАРТЕР КПП И ПРАВАЯ КРЫШКА СЦЕПЛЕНИЯ (РАЗРЕЗНЫЕ Gbx_Cut_* СКРЫВАЮТСЯ В 16!)
    # =========================================================================
    # Постоянная левая/нижняя половинка картера КПП (остаётся в разрезе как чистая колыбель шестерён!)
    make_box("Gbx_Case_LeftBottomHalf", size=(0.034, 0.255, 0.180),
             location=(-0.095, -0.100, 0.355), bevel=0.010,
             mat_name="engine_crankcase_silver", col=col_gbx, parent=root)
    make_box("Gbx_Case_BottomFloor", size=(0.205, 0.255, 0.024),
             location=(+0.005, -0.100, 0.264), bevel=0.006,
             mat_name="engine_crankcase_silver", col=col_gbx, parent=root)
    # Задняя стенка картера КПП — вынесена за 1-ю шестерню (Y=-0.228) И скрывается в разрезе `16_gearbox_cutaway`!
    make_box("Gbx_Cut_CaseRearWall", size=(0.205, 0.026, 0.180),
             location=(+0.005, -0.228, 0.354), bevel=0.008,
             mat_name="engine_crankcase_silver", col=col_gbx, parent=root)
    # Левая крышка ведущей звёздочки 15T (открыта спереди/сзади для прохода цепи!)
    make_box("Gbx_FrontSprocketGuard", size=(0.026, 0.092, 0.105),
             location=(-0.118, S.Y_COUNTERSHAFT + 0.012, S.Z_COUNTERSHAFT), bevel=0.008,
             mat_name="engine_block_dark", col=col_gbx, parent=root)

    # РАЗРЕЗНЫЕ ВЕРХНЯЯ И ПРАВАЯ СТЕНКИ КПП + ПРАВАЯ КРЫШКА СЦЕПЛЕНИЯ (скрываются в `16_gearbox_cutaway.jpg`!)
    make_box("Gbx_Cut_CaseTopDeck", size=(0.205, 0.250, 0.028),
             location=(+0.005, -0.100, 0.450), bevel=0.010,
             mat_name="engine_crankcase_silver", col=col_gbx, parent=root)
    make_box("Gbx_Cut_CaseRightWall", size=(0.032, 0.255, 0.180),
             location=(+0.105, -0.100, 0.355), bevel=0.010,
             mat_name="engine_crankcase_silver", col=col_gbx, parent=root)
    # Большая круглая правая крышка мокрого сцепления с заливной пробкой масла и смотровым окошком!
    make_cylinder("Gbx_Cut_RightClutchCover", radius=0.094, depth=0.068, segments=36, axis="X",
                  location=(+0.194, ym, zm), bevel=0.014,
                  mat_name="engine_crankcase_silver", col=col_gbx, parent=root)
    make_uv_disc("Gbx_Cut_RightClutchBadge", radius=0.056, thickness=0.004, segments=28, facing="+X",
                 location=(+0.229, ym, zm), mat_name="engine_side_badge", col=col_gbx, parent=root)
    # Пробка заливки моторного масла сверху крышки сцепления
    make_cylinder("Gbx_Cut_OilFillerCap", radius=0.014, depth=0.022, segments=16, axis="Z",
                  location=(+0.188, ym - 0.048, zm + 0.088), bevel=0.003,
                  mat_name="trim_black_matte", col=col_gbx, parent=root)
    # Рычажок выжима сцепления на крышке (сюда приходит трос сцепления от левого руля!)
    make_cylinder("Gbx_Cut_ClutchActuatorPin", radius=0.007, depth=0.032, segments=12, axis="Z",
                  location=(+0.182, ym + 0.058, zm + 0.078), mat_name="chrome", col=col_gbx, parent=root)
    make_beam("Gbx_Cut_ClutchActuatorArm", (+0.182, ym + 0.058, zm + 0.092), (+0.165, ym + 0.092, zm + 0.092),
              width=0.008, height=0.012, mat_name="chrome", col=col_gbx, parent=root)

    return pivots
