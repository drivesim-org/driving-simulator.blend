# -*- coding: utf-8 -*-
"""
Аутентичный 7-местный салон VW T4 (70X, 1995) Multivan:
- Ровный сквозной пол салона строго по BS.eval_floorpan_z + 30 мм (0 оверлапов с днищем!) + коврики;
- Высокая фургонная торпедо VW T4 (Z = 0.85..1.16) с приборной панелью 0..220 км/ч (VW T4 2.5 TDI),
  магнитолой VW Gamma, 3-крутилочным климатом перед/зад, глубокими вещевыми полками,
  4-СПИЦЕВЫМ ФУРГОННЫМ РУЛЁМ VW T4 (под характерным пологим «автобусным» углом!) и
  КУЛЬТОВЫМ ДЛИННЫМ ВЕРТИКАЛЬНЫМ НАПОЛЬНЫМ РЫЧАГОМ 5-МКПП!
- ПОЛНАЯ 7-МЕСТНАЯ КОНФИГУРАЦИЯ MULTIVAN (ВСЕ 7 ПОДГОЛОВНИКОВ НА 14 ХРОМИРОВАННЫХ ШТЫРЯХ — 0 ВИСЯЩИХ!):
  * 1-й ряд: 2 высоких капитанских кресла на стальных тумбах с откидными подлокотниками (проход по центру!);
  * 2-й ряд: 2 фирменных сиденья Multivan СПИНОЙ ПО ХОДУ ДВИЖЕНИЯ (обращены назад к столику и дивану!);
  * 3-й ряд: широкий 3-местный раскладной диван-кровать Multivan на тумбе + задняя полка багажника!
- Фирменный складной столик Multivan на левом борту, боковые обшивки салона, высокий потолок с плафонами и ручками!
"""

import math
import bpy
import bmesh
from mathutils import Vector

import specs as S
import body_surface as BS
from geom_utils import (
    get_or_create_collection, make_empty, create_mesh_object,
    build_grid_bmesh, make_box, make_cylinder, make_hollow_cylinder,
    make_tube_along_points, add_subsurf, add_solidify, assign_planar_uv,
)


def _make_closed_sculpted_cushion(name, width, length, thickness, bolster_h,
                                  mat_name, col, parent, location=(0, 0, 0), rotation=(0, 0, 0),
                                  nx=14, ny=12):
    """Строит замкнутую объёмную подушку/спинку кресла с мягкой боковой поддержкой."""
    bm = bmesh.new()
    top_g, bot_g = [], []
    for iy in range(ny):
        v = -1.0 + 2.0 * iy / (ny - 1)
        y = v * length * 0.5
        rt, rb = [], []
        for ix in range(nx):
            u = -1.0 + 2.0 * ix / (nx - 1)
            x = u * width * 0.5
            edge_k = max(0.0, 1.0 - (u ** 4) * 0.55) * max(0.0, 1.0 - (v ** 4) * 0.55)
            bolst = bolster_h * (max(0.0, (abs(u) - 0.35) / 0.65) ** 1.6) * (1.0 - 0.45 * (v ** 2))
            z_top = thickness * 0.5 * (0.45 + 0.55 * edge_k) + bolst
            z_bot = -thickness * 0.5 * (0.45 + 0.55 * edge_k)
            rt.append(bm.verts.new(Vector((x, y, z_top))))
            rb.append(bm.verts.new(Vector((x, y, z_bot))))
        top_g.append(rt)
        bot_g.append(rb)

    for iy in range(ny - 1):
        for ix in range(nx - 1):
            bm.faces.new((top_g[iy][ix], top_g[iy][ix + 1], top_g[iy + 1][ix + 1], top_g[iy + 1][ix]))
            bm.faces.new((bot_g[iy][ix], bot_g[iy + 1][ix], bot_g[iy + 1][ix + 1], bot_g[iy][ix + 1]))
    for ix in range(nx - 1):
        bm.faces.new((top_g[0][ix], bot_g[0][ix], bot_g[0][ix + 1], top_g[0][ix + 1]))
        bm.faces.new((top_g[-1][ix], top_g[-1][ix + 1], bot_g[-1][ix + 1], bot_g[-1][ix]))
    for iy in range(ny - 1):
        bm.faces.new((top_g[iy][0], top_g[iy + 1][0], bot_g[iy + 1][0], bot_g[iy][0]))
        bm.faces.new((top_g[iy][-1], bot_g[iy][-1], bot_g[iy + 1][-1], top_g[iy + 1][-1]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj = create_mesh_object(name, bm, mat_name=mat_name, col=col, parent=parent,
                             smooth=True, edge_split_deg=None, location=location, rotation=rotation)
    add_subsurf(obj, 1, 1)
    assign_planar_uv(obj.data, axis="Z")
    return obj


def _build_floor_carpet_and_side_trim(col, parent):
    """Ровный сквозной пол салона VW T4 Multivan (+30 мм над днищем), коврики, стенки и складной столик Multivan."""
    nx, ny = 22, 32
    grid = []
    for iy in range(ny):
        y = -2.22 + (1.16 - (-2.22)) * iy / (ny - 1)
        x_lim = BS.eval_x_sill(y) - 0.088
        row = [Vector((-x_lim + 2.0 * x_lim * ix / (nx - 1), y,
                       BS.eval_floorpan_z(-x_lim + 2.0 * x_lim * ix / (nx - 1), y) + 0.030))
               for ix in range(nx)]
        grid.append(row)
    create_mesh_object("Interior_Multivan_FloorCarpet", build_grid_bmesh(grid),
                       mat_name="carpet_anthracite", col=col, parent=parent, smooth=True)

    # Коврики кабины и пассажирского салона
    for mtag, mx, my, mw, ml in [
        ("Cab_FL", -0.44, 0.72, 0.44, 0.52),
        ("Cab_FR",  0.44, 0.72, 0.44, 0.52),
        ("Salon_Main", 0.00, -0.96, 1.38, 0.76),
    ]:
        z_m = BS.eval_floorpan_z(mx, my) + 0.040
        make_box(f"Floor_Mat_{mtag}", size=(mw, ml, 0.008),
                 location=(mx, my, z_m), bevel=0.003,
                 mat_name="seat_bolster_dark", col=col, parent=parent)

    # Внутренние пластиковые боковые панели салона Multivan (СТРОГО ВЫШЕ задних колёсных арок Z >= 0.70 — 0 пересечений с колёсами!)
    # Левая стенка: нижняя панель в среднем пролёте (впереди арки Y = 0.00..-1.14) + верхняя подоконная на всю длину!
    make_box("Interior_LeftWall_MidLower", size=(0.062, 1.14, 0.42),
             location=(-0.810, -0.57, 0.545), bevel=0.014,
             mat_name="interior_grey_plastic", col=col, parent=parent)
    make_box("Interior_LeftWall_UpperBelt", size=(0.062, 2.22, 0.42),
             location=(-0.810, -1.12, 0.910), bevel=0.014,
             mat_name="interior_grey_plastic", col=col, parent=parent)
    # Правая задняя стенка (строго ВЫШЕ заднего колеса Z = 0.70..1.12!)
    make_box("Interior_RightRearWall_UpperBelt", size=(0.062, 1.06, 0.42),
             location=(0.810, -1.69, 0.910), bevel=0.014,
             mat_name="interior_grey_plastic", col=col, parent=parent)
    # Внутренние кожухи задних колёсных арок (строго ВНУТРИ салона |X| <= 0.665, не касаются шин |X| >= 0.674!)
    for side, tag in [(-1, "L"), (1, "R")]:
        make_box(f"Interior_RearWheelArch_Trim_{tag}", size=(0.110, 0.62, 0.30),
                 location=(side * 0.608, S.Y_REAR_AXLE, 0.575), bevel=0.036,
                 mat_name="interior_grey_plastic", col=col, parent=parent)
        make_box(f"Interior_RearQuarter_RearFiller_{tag}", size=(0.060, 0.34, 0.36),
                 location=(side * 0.775, -2.06, 0.575), bevel=0.012,
                 mat_name="interior_grey_plastic", col=col, parent=parent)

    # ФИРМЕННЫЙ РАСКЛАДНОЙ СТОЛИК VW T4 MULTIVAN У ЛЕВОЙ СТЕНКИ (полуразложен для узнаваемости!)
    make_box("Multivan_FoldTable_Top", size=(0.44, 0.62, 0.024),
             location=(-0.575, -0.96, 0.855), bevel=0.010,
             mat_name="multivan_table_top", col=col, parent=parent)
    make_box("Multivan_FoldTable_EdgeTrim", size=(0.45, 0.63, 0.016),
             location=(-0.575, -0.96, 0.852), bevel=0.006,
             mat_name="trim_black_matte", col=col, parent=parent)
    # Опорная телескопическая нога столика к полу + боковое крепление к левой стене (0 висящих!)
    make_tube_along_points("Multivan_FoldTable_SupportLeg",
                           [(-0.42, -0.96, 0.845), (-0.75, -0.96, 0.345)],
                           radius=0.012, segments=10, samples=6, mat_name="chassis_black", col=col, parent=parent)
    make_box("Multivan_FoldTable_WallHinge", size=(0.045, 0.42, 0.045),
             location=(-0.785, -0.96, 0.845), bevel=0.006,
             mat_name="trim_black_matte", col=col, parent=parent)


def _build_van_dashboard_shifter_steering(col, parent):
    """
    Высокая фургонная торпедо VW T4 (1995), приборка 0..220 км/ч (VW T4 2.5 TDI),
    центральная консоль с Gamma + климат перед/зад,
    4-СПИЦЕВЫЙ ФУРГОННЫЙ РУЛЬ VW T4 и ДЛИННЫЙ НАПОЛЬНЫЙ РЫЧАГ 5-МКПП!
    """
    # 1. Главный верхний козырёк высокой торпедо T4 (Y = 0.72..1.17, Z = 1.07..1.14)
    nx, ny = 22, 10
    g_dash = []
    for iy in range(ny):
        ty = iy / (ny - 1)
        y = 1.168 - ty * (1.168 - 0.740)
        row = []
        for ix in range(nx):
            u = -1.0 + 2.0 * ix / (nx - 1)
            x = u * 0.785
            z = 1.135 - 0.025 * (ty ** 1.25) + 0.010 * (1.0 - u * u)
            if -0.62 < x < -0.18 and ty > 0.18:
                k_h = math.sin(max(0.0, min(1.0, (x + 0.62) / 0.44)) * math.pi)
                z += 0.072 * (k_h ** 0.78) * math.sin(min(1.0, (ty - 0.18) / 0.82) * math.pi * 0.68)
            row.append(Vector((x, y, z)))
        g_dash.append(row)
    dash_o = create_mesh_object("Dashboard_T4_UpperPad",
                                build_grid_bmesh(g_dash, flange_depth=0.026, flange_dir=(0, 0, -1)),
                                mat_name="interior_dash_top", col=col, parent=parent,
                                smooth=True, edge_split_deg=50.0)
    add_subsurf(dash_o, 1, 1)

    # Левая и правая нижние секции торпедо + перчаточный ящик + торцевые панели + боковые дефлекторы
    make_box("Dashboard_Lower_Left", size=(0.64, 0.34, 0.215),
             location=(-0.46, 0.945, 0.915), bevel=0.016,
             mat_name="interior_dash_top", col=col, parent=parent)
    make_box("Dashboard_Lower_Right", size=(0.64, 0.34, 0.225),
             location=(0.46, 0.945, 0.945), bevel=0.016,
             mat_name="interior_dash_top", col=col, parent=parent)
    make_box("Dashboard_Glovebox_Door", size=(0.50, 0.040, 0.175),
             location=(0.46, 0.775, 0.900), rotation=(-0.10, 0.0, 0.0), bevel=0.008,
             mat_name="interior_grey_plastic", col=col, parent=parent)
    make_box("Dashboard_Glovebox_Handle", size=(0.082, 0.020, 0.024),
             location=(0.28, 0.754, 0.955), bevel=0.004,
             mat_name="trim_black_matte", col=col, parent=parent)
    for side, tag in [(-1, "L"), (1, "R")]:
        make_box(f"Dashboard_SideEndCap_{tag}", size=(0.024, 0.38, 0.245),
                 location=(side * 0.782, 0.95, 0.985), bevel=0.010,
                 mat_name="interior_dash_top", col=col, parent=parent)
        make_box(f"Dashboard_SideVent_{tag}", size=(0.115, 0.030, 0.070),
                 location=(side * 0.675, 0.750, 1.045), bevel=0.005,
                 mat_name="trim_black_matte", col=col, parent=parent)

    # Поворотный переключатель света VW слева от руля
    make_box("Headlight_Switch_Bezel", size=(0.092, 0.024, 0.072),
             location=(-0.665, 0.765, 0.945), bevel=0.005,
             mat_name="trim_black_matte", col=col, parent=parent)
    make_cylinder("Headlight_Switch_Knob", radius=0.021, depth=0.025, segments=20,
                  axis="Y", location=(-0.665, 0.748, 0.945), bevel=0.003,
                  mat_name="trim_black_matte", col=col, parent=parent)

    # 2. ПРИБОРНАЯ ПАНЕЛЬ VW T4 2.5 TDI (0..220 км/ч, зелёно-синяя VDO, 100% видна сквозь 4-спицевый руль!)
    x_cl = -0.415
    make_box("GaugeCluster_RecessBack", size=(0.355, 0.065, 0.145),
             location=(x_cl, 0.790, 1.068), bevel=0.010,
             mat_name="trim_black_matte", col=col, parent=parent)
    for dx_s, stag in [(-0.172, "L"), (0.172, "R")]:
        make_box(f"GaugeCluster_SideHood_{stag}", size=(0.018, 0.105, 0.142),
                 location=(x_cl + dx_s, 0.732, 1.068), bevel=0.006,
                 mat_name="interior_dash_top", col=col, parent=parent)
    make_box("GaugeCluster_TopVisor", size=(0.365, 0.115, 0.024),
             location=(x_cl, 0.725, 1.142), rotation=(0.10, 0.0, 0.0), bevel=0.008,
             mat_name="interior_dash_top", col=col, parent=parent)
    gc_face = make_box("GaugeCluster_Face_T4_25TDI", size=(0.325, 0.006, 0.122),
                       location=(x_cl, 0.748, 1.066), rotation=(-0.16, 0.0, 0.0),
                       mat_name="gauge_cluster", col=col, parent=parent)
    assign_planar_uv(gc_face.data, axis="Y", flip_x=False, flip_y=False)
    for dx_r, rr, dz_r, rtag in [
        (-0.094, 0.047, -0.002, "Tach"),
        ( 0.094, 0.047, -0.002, "Speedo"),
        (-0.026, 0.021,  0.030, "Temp"),
        ( 0.026, 0.021,  0.030, "Fuel"),
    ]:
        make_hollow_cylinder(f"GaugeCluster_BezelRing_{rtag}", r_outer=rr, r_inner=rr - 0.004,
                             depth=0.016, segments=28, axis="Y",
                             location=(x_cl + dx_r, 0.738, 1.066 + dz_r), rotation=(-0.16, 0.0, 0.0),
                             mat_name="trim_black_matte", col=col, parent=parent)

    # 3. ВЕРТИКАЛЬНАЯ ЦЕНТРАЛЬНАЯ КОНСОЛЬ VW T4 (тройной дефлектор, кнопки, VW Gamma, 3 крутилки климата + нижний бокс!)
    make_box("CenterConsole_T4_MainTower", size=(0.285, 0.088, 0.425),
             location=(0.0, 0.765, 0.905), rotation=(-0.12, 0.0, 0.0), bevel=0.012,
             mat_name="interior_dash_top", col=col, parent=parent)
    for dx_v, vtag in [(-0.082, "L"), (0.0, "C"), (0.082, "R")]:
        make_box(f"Center_AirVent_{vtag}", size=(0.072, 0.028, 0.068),
                 location=(dx_v, 0.738, 1.062), rotation=(-0.12, 0.0, 0.0), bevel=0.004,
                 mat_name="trim_black_matte", col=col, parent=parent)
    make_box("Center_SwitchRow_T4", size=(0.240, 0.024, 0.032),
             location=(0.0, 0.732, 0.996), rotation=(-0.12, 0.0, 0.0), bevel=0.003,
             mat_name="trim_black_matte", col=col, parent=parent)
    make_box("Hazard_Button_Red", size=(0.036, 0.020, 0.024),
             location=(0.0, 0.724, 0.996), rotation=(-0.12, 0.0, 0.0), bevel=0.002,
             mat_name="door_warning_red", col=col, parent=parent)
    rad = make_box("Radio_VW_Gamma_T4", size=(0.228, 0.026, 0.074),
                   location=(0.0, 0.724, 0.928), rotation=(-0.12, 0.0, 0.0), bevel=0.003,
                   mat_name="gamma_radio", col=col, parent=parent)
    assign_planar_uv(rad.data, axis="Y", flip_x=False, flip_y=False)
    clim = make_box("Heater_Climate_Panel_T4", size=(0.228, 0.026, 0.082),
                    location=(0.0, 0.714, 0.834), rotation=(-0.12, 0.0, 0.0), bevel=0.003,
                    mat_name="climatronic_screen", col=col, parent=parent)
    assign_planar_uv(clim.data, axis="Y", flip_x=False, flip_y=False)
    # Нижний компактный бокс под консолью до пола (НЕ мешает проходу между сиденьями!)
    make_box("CenterConsole_LowerTray_ToFloor", size=(0.245, 0.22, 0.36),
             location=(0.0, 0.84, 0.545), bevel=0.012,
             mat_name="interior_grey_plastic", col=col, parent=parent)

    # 4. КУЛЬТОВЫЙ ДЛИННЫЙ ВЕРТИКАЛЬНЫЙ НАПОЛЬНЫЙ РЫЧАГ 5-МКПП VW T4!
    # Выходит прямо из пола кабины (Z = 0.35 -> Z = 0.85) с высокой гофрированной резиновой гармошкой!
    x_sh, y_sh = -0.025, 0.625
    z_fl_sh = BS.eval_floorpan_z(x_sh, y_sh) + 0.032
    make_box("Shifter_Floor_BaseCollar", size=(0.145, 0.155, 0.028),
             location=(x_sh, y_sh, z_fl_sh + 0.012), bevel=0.006,
             mat_name="trim_black_matte", col=col, parent=parent)
    # Высокая гофрированная резиновая гармошка-чехол рычага T4
    g_boot = []
    for k_b in range(11):
        tb = k_b / 10.0
        zb = z_fl_sh + 0.022 + tb * 0.205
        rb = (0.056 * (1.0 - tb) + 0.016 * tb) * (1.0 + 0.12 * math.sin(k_b * math.pi))
        g_boot.append([Vector((x_sh + rb * math.cos(2.0 * math.pi * k / 18),
                               y_sh + rb * math.sin(2.0 * math.pi * k / 18), zb)) for k in range(18)])
    create_mesh_object("Shifter_Tall_RubberBoot", build_grid_bmesh(g_boot, closed_v=True),
                       mat_name="rubber_black", col=col, parent=parent, smooth=True)
    # Длинный изогнутый стальной шток рычага КПП T4 вверх до Z = 0.845!
    make_tube_along_points("Shifter_Long_Van_Stalk",
                           [(x_sh, y_sh, z_fl_sh + 0.215), (x_sh - 0.015, y_sh - 0.035, 0.720),
                            (x_sh - 0.020, y_sh - 0.055, 0.835)],
                           radius=0.009, segments=12, samples=10,
                           mat_name="chassis_black", col=col, parent=parent)
    make_cylinder("Shifter_Knob_T4_5Speed", radius=0.025, depth=0.054, segments=22,
                  axis="Z", location=(x_sh - 0.020, y_sh - 0.058, 0.858), bevel=0.014,
                  mat_name="rubber_black", col=col, parent=parent)

    # Ручной тормоз справа от водительской тумбы
    make_box("Handbrake_BaseBox", size=(0.068, 0.22, 0.088),
             location=(-0.185, 0.26, z_fl_sh + 0.042), bevel=0.008,
             mat_name="trim_black_matte", col=col, parent=parent)
    make_tube_along_points("Handbrake_Lever_T4",
                           [(-0.185, 0.20, z_fl_sh + 0.075), (-0.185, 0.42, z_fl_sh + 0.165)],
                           radius=0.016, segments=12, samples=6,
                           mat_name="rubber_black", col=col, parent=parent)

    # 5. РУЛЕВАЯ КОЛОНКА + КУЛЬТОВЫЙ 4-СПИЦЕВЫЙ ФУРГОННЫЙ РУЛЬ VW T4 (Ø385 мм) + 3 ПЕДАЛИ!
    col_tilt = math.radians(-30.0)  # аутентичный более пологий «автобусный» наклон руля VW T4!
    make_box("SteeringColumn_Shroud", size=(0.115, 0.245, 0.105),
             location=(x_cl, 0.675, 0.990), rotation=(col_tilt, 0.0, 0.0), bevel=0.014,
             mat_name="trim_black_matte", col=col, parent=parent)
    for side_s, stag in [(-1, "TurnSignal"), (1, "Wipers")]:
        make_tube_along_points(f"SteeringStalk_{stag}",
                               [(x_cl + side_s * 0.052, 0.625, 1.020),
                                (x_cl + side_s * 0.155, 0.618, 1.045)],
                               radius=0.0075, segments=8, samples=5,
                               mat_name="trim_black_matte", col=col, parent=parent)

    sw_piv = make_empty("SteeringWheel_Pivot", location=(x_cl, 0.545, 1.044),
                        rotation=(col_tilt, 0.0, 0.0), col=col, parent=parent, size=0.025)
    # Обод руля VW T4 Ø385 мм (R = 0.192)
    n_rim = 36
    rim_pts = [Vector((0.192 * math.cos(2.0 * math.pi * k / n_rim), 0.0, 0.192 * math.sin(2.0 * math.pi * k / n_rim)))
               for k in range(n_rim)]
    make_tube_along_points("SteeringWheel_Rim_T4", rim_pts, radius=0.0175, segments=12,
                           samples=n_rim, closed=True, mat_name="black_leather", col=col, parent=sw_piv)
    # 4 СПИЦЫ ФУРГОННОГО РУЛЯ VW T4 (9ч, 3ч, 7:30, 4:30) + крупная прямоугольно-овальная подушка Airbag + эмблема VW!
    for sp_tag, p_end in [
        ("UL", (-0.184, 0.0, -0.008)),
        ("UR", ( 0.184, 0.0, -0.008)),
        ("LL", (-0.118, 0.0, -0.148)),
        ("LR", ( 0.118, 0.0, -0.148)),
    ]:
        make_tube_along_points(f"SteeringWheel_Spoke_{sp_tag}",
                               [(0.0, 0.024, -0.010), p_end],
                               radius=0.017, segments=10, samples=5,
                               mat_name="interior_dash_top", col=col, parent=sw_piv)
    make_box("SteeringWheel_Airbag_Pad", size=(0.156, 0.062, 0.128),
             location=(0.0, 0.016, -0.004), bevel=0.024,
             mat_name="interior_dash_top", col=col, parent=sw_piv)
    make_hollow_cylinder("SteeringWheel_VW_Ring", r_outer=0.028, r_inner=0.023, depth=0.006,
                         segments=24, axis="Y", location=(0.0, -0.018, 0.0),
                         mat_name="chrome", col=col, parent=sw_piv)
    for (p1, p2) in [
        ((-0.014, 0.017), (-0.005, -0.017)), ((-0.005, -0.017), (0.000, -0.001)),
        ((0.000, -0.001), (0.005, -0.017)),  ((0.005, -0.017), (0.014, 0.017)),
        ((-0.009, 0.019), (0.000, 0.003)),   ((0.000, 0.003), (0.009, 0.019)),
    ]:
        make_tube_along_points("SteeringWheel_VW_Stroke",
                               [Vector((p1[0], -0.020, p1[1])), Vector((p2[0], -0.020, p2[1]))],
                               radius=0.0020, segments=6, samples=3,
                               mat_name="chrome", col=col, parent=sw_piv)

    # 3 педали в ногах водителя (высокая вертикальная посадка микроавтобуса!)
    for ptag, px, py, pz, pw, ph in [
        ("Clutch", -0.535, 0.965, 0.510, 0.056, 0.072),
        ("Brake",  -0.430, 0.965, 0.510, 0.062, 0.072),
        ("Gas",    -0.315, 0.990, 0.495, 0.048, 0.125),
    ]:
        make_box(f"Pedal_Pad_{ptag}", size=(pw, 0.015, ph),
                 location=(px, py, pz), rotation=(0.35, 0.0, 0.0), bevel=0.003,
                 mat_name="rubber_black", col=col, parent=parent)
        make_tube_along_points(f"Pedal_Arm_{ptag}",
                               [(px, py + 0.008, pz + 0.012), (px, 1.075, 0.785)],
                               radius=0.0065, segments=8, samples=5,
                               mat_name="forged_steel", col=col, parent=parent)
    return sw_piv


def _add_headrest_on_posts(prefix, p_top_bk, tilt_x, facing_rear, hr_w, col, parent):
    """Устанавливает подголовник ЖЁСТКО на 2 хромированных штыря с втулками (0 висящих!)."""
    dy_u = (math.sin(tilt_x) if facing_rear else -math.sin(tilt_x))
    dz_u = math.cos(tilt_x)
    post_rot_x = -tilt_x if facing_rear else tilt_x
    for dx_p, ptag in [(-0.070, "L"), (0.070, "R")]:
        make_cylinder(f"{prefix}_Grommet_{ptag}", radius=0.014, depth=0.018, segments=14,
                      axis="Z", location=p_top_bk + Vector((dx_p, 0.0, 0.0)),
                      rotation=(post_rot_x, 0.0, 0.0), mat_name="trim_black_matte", col=col, parent=parent)
        make_cylinder(f"{prefix}_Post_{ptag}", radius=0.0068, depth=0.195, segments=12,
                      axis="Z", location=p_top_bk + Vector((dx_p, 0.036 * dy_u, 0.036 * dz_u)),
                      rotation=(post_rot_x, 0.0, 0.0), mat_name="chrome", col=col, parent=parent)
    p_hr = p_top_bk + Vector((0.0, 0.115 * dy_u, 0.115 * dz_u))
    rot_hr = (-math.pi * 0.5 + tilt_x - 0.10, 0.0, math.pi if facing_rear else 0.0)
    _make_closed_sculpted_cushion(
        f"{prefix}_Headrest", width=hr_w, length=0.190, thickness=0.098, bolster_h=0.008,
        mat_name="seat_bolster_dark", col=col, parent=parent,
        location=p_hr, rotation=rot_hr
    )


def _build_multivan_7_seats(col, parent):
    """
    Аутентичный 7-местный салон VW T4 Multivan:
    - 1-й ряд: 2 капитанских кресла на высоких стальных тумбах с откидными подлокотниками (проход между ними!);
    - 2-й ряд: 2 фирменных сиденья Multivan СПИНОЙ ВПЕРЁД (обращены назад к 3-му ряду и столику!);
    - 3-й ряд: полноширинный 3-местный раскладной диван-кровать Multivan на поддиванной тумбе!
    ВСЕ 7 ПОДГОЛОВНИКОВ ЖЁСТКО УСТАНОВЛЕНЫ НА 14 ХРОМИРОВАННЫХ ШТЫРЯХ (0 висящих!).
    """
    # === 1-Й РЯД: 2 ПЕРЕДНИХ КАПИТАНСКИХ КРЕСЛА С ОТКИДНЫМИ ПОДЛОКОТНИКАМИ (X = ±0.44, Y = +0.20) ===
    tilt_f = 0.18
    for side, tag in [(-1, "L"), (1, "R")]:
        sx, sy = side * 0.440, 0.200
        z_fl = BS.eval_floorpan_z(sx, sy) + 0.032
        # Высокая фирменная стальная тумба сиденья VW T4 (Z = 0.34..0.56)
        make_box(f"Seat_Row1_{tag}_SteelPedestal", size=(0.42, 0.42, 0.225),
                 location=(sx, sy, z_fl + 0.112), bevel=0.010,
                 mat_name="chassis_black", col=col, parent=parent)
        # Подушка + тканевая вставка Multivan
        _make_closed_sculpted_cushion(
            f"Seat_Row1_{tag}_Cushion", width=0.525, length=0.500, thickness=0.125, bolster_h=0.034,
            mat_name="seat_bolster_dark", col=col, parent=parent,
            location=(sx, sy + 0.025, 0.610), rotation=(-0.05, 0.0, 0.0)
        )
        make_box(f"Seat_Row1_{tag}_CushionFabric", size=(0.305, 0.435, 0.018),
                 location=(sx, sy + 0.025, 0.672), rotation=(-0.05, 0.0, 0.0), bevel=0.006,
                 mat_name="seat_center_fabric", col=col, parent=parent)
        # Шарниры + высокая вертикальная спинка капитанского кресла
        y_bk, z_bk = sy - 0.225, 0.965
        for dx_h, htag in [(-0.245, "In"), (0.245, "Out")]:
            make_box(f"Seat_Row1_{tag}_Hinge_{htag}", size=(0.030, 0.088, 0.130),
                     location=(sx + dx_h, sy - 0.185, 0.665), bevel=0.006,
                     mat_name="trim_black_matte", col=col, parent=parent)
        _make_closed_sculpted_cushion(
            f"Seat_Row1_{tag}_Backrest", width=0.505, length=0.640, thickness=0.120, bolster_h=0.038,
            mat_name="seat_bolster_dark", col=col, parent=parent,
            location=(sx, y_bk, z_bk), rotation=(-math.pi * 0.5 + tilt_f, 0.0, 0.0)
        )
        make_box(f"Seat_Row1_{tag}_BackFabric", size=(0.295, 0.018, 0.510),
                 location=(sx, y_bk + 0.058, z_bk), rotation=(tilt_f, 0.0, 0.0), bevel=0.006,
                 mat_name="seat_center_fabric", col=col, parent=parent)
        # ФИРМЕННЫЕ ОТКИДНЫЕ КАПИТАНСКИЕ ПОДЛОКОТНИКИ VW T4 MULTIVAN (с обеих сторон кресла!)
        for dx_a, atag in [(-0.285, "L"), (0.285, "R")]:
            make_cylinder(f"Seat_Row1_{tag}_ArmPivot_{atag}", radius=0.018, depth=0.055, segments=14,
                          axis="X", location=(sx + dx_a * 0.90, y_bk + 0.025, 0.855),
                          mat_name="trim_black_matte", col=col, parent=parent)
            make_box(f"Seat_Row1_{tag}_Armrest_{atag}", size=(0.056, 0.340, 0.064),
                     location=(sx + dx_a, y_bk + 0.175, 0.855), bevel=0.018,
                     mat_name="seat_bolster_dark", col=col, parent=parent)
        # Подголовник на 2 штырях
        p_top = Vector((sx, y_bk - 0.310 * math.sin(tilt_f), z_bk + 0.310 * math.cos(tilt_f)))
        _add_headrest_on_posts(f"Seat_Row1_{tag}", p_top, tilt_f, facing_rear=False, hr_w=0.260, col=col, parent=parent)

    # === 2-Й РЯД: 2 ФИРМЕННЫХ СИДЕНЬЯ MULTIVAN СПИНОЙ ПО ХОДУ ДВИЖЕНИЯ (X = ±0.43, Y = -0.52, смотрят НАЗАД -Y!) ===
    tilt_m = 0.16
    for side, tag in [(-1, "L"), (1, "R")]:
        sx = side * 0.430
        sy_c = -0.540
        z_fl = BS.eval_floorpan_z(sx, sy_c) + 0.032
        # Прочная тумба-бокс сиденья Multivan back-to-back на полу (Z = 0.34..0.56)
        make_box(f"Seat_Row2_RearFacing_{tag}_Pedestal", size=(0.42, 0.40, 0.220),
                 location=(sx, sy_c + 0.02, z_fl + 0.110), bevel=0.010,
                 mat_name="interior_grey_plastic", col=col, parent=parent)
        # Подушка сиденья (смотрит назад -Y!)
        _make_closed_sculpted_cushion(
            f"Seat_Row2_RearFacing_{tag}_Cushion", width=0.495, length=0.460, thickness=0.120, bolster_h=0.024,
            mat_name="seat_bolster_dark", col=col, parent=parent,
            location=(sx, sy_c - 0.02, 0.605), rotation=(0.05, 0.0, math.pi)
        )
        make_box(f"Seat_Row2_RearFacing_{tag}_CushionFabric", size=(0.295, 0.395, 0.018),
                 location=(sx, sy_c - 0.02, 0.665), rotation=(0.05, 0.0, 0.0), bevel=0.006,
                 mat_name="seat_center_fabric", col=col, parent=parent)
        # Спинка сиденья Multivan (находится впереди подушки Y = -0.31, обращена ЛИЦОМ НАЗАД -Y!)
        y_bk_m, z_bk_m = sy_c + 0.225, 0.945
        for dx_h, htag in [(-0.230, "In"), (0.230, "Out")]:
            make_box(f"Seat_Row2_RearFacing_{tag}_Hinge_{htag}", size=(0.028, 0.080, 0.125),
                     location=(sx + dx_h, sy_c + 0.180, 0.660), bevel=0.006,
                     mat_name="trim_black_matte", col=col, parent=parent)
        _make_closed_sculpted_cushion(
            f"Seat_Row2_RearFacing_{tag}_Backrest", width=0.485, length=0.600, thickness=0.115, bolster_h=0.028,
            mat_name="seat_bolster_dark", col=col, parent=parent,
            location=(sx, y_bk_m, z_bk_m), rotation=(-math.pi * 0.5 + tilt_m, 0.0, math.pi)
        )
        make_box(f"Seat_Row2_RearFacing_{tag}_BackFabric", size=(0.285, 0.018, 0.475),
                 location=(sx, y_bk_m - 0.056, z_bk_m), rotation=(-tilt_m, 0.0, 0.0), bevel=0.006,
                 mat_name="seat_center_fabric", col=col, parent=parent)
        # Подголовник на 2 хромированных штырях (0 висящих!)
        p_top_m = Vector((sx, y_bk_m + 0.290 * math.sin(tilt_m), z_bk_m + 0.290 * math.cos(tilt_m)))
        _add_headrest_on_posts(f"Seat_Row2_RearFacing_{tag}", p_top_m, tilt_m, facing_rear=True, hr_w=0.250, col=col, parent=parent)

    # === 3-Й РЯД: ШИРОКИЙ 3-МЕСТНЫЙ ДИВАН-КРОВАТЬ MULTIVAN (Y = -1.48, ширина 1.44 м) + 3 ПОДГОЛОВНИКА! ===
    tilt_r = 0.20
    z_fl_r = BS.eval_floorpan_z(0.0, -1.52) + 0.030  # ~0.445
    # Поддиванная коробчатая тумба Multivan с 3 отсеками хранения
    make_box("Seat_Row3_Bench_StorageBase", size=(1.36, 0.48, 0.215),
             location=(0.0, -1.52, z_fl_r + 0.105), bevel=0.012,
             mat_name="interior_grey_plastic", col=col, parent=parent)
    _make_closed_sculpted_cushion(
        "Seat_Row3_Bench_Cushion", width=1.440, length=0.520, thickness=0.135, bolster_h=0.022,
        mat_name="seat_bolster_dark", col=col, parent=parent,
        location=(0.0, -1.48, 0.705), rotation=(-0.05, 0.0, 0.0)
    )
    for rx_f, rtag in [(-0.44, "L"), (0.0, "C"), (0.44, "R")]:
        make_box(f"Seat_Row3_CushionFabric_{rtag}", size=(0.35, 0.44, 0.018),
                 location=(rx_f, -1.48, 0.772), rotation=(-0.05, 0.0, 0.0), bevel=0.006,
                 mat_name="seat_center_fabric", col=col, parent=parent)
    y_rb, z_rb = -1.755, 1.055
    _make_closed_sculpted_cushion(
        "Seat_Row3_Bench_Backrest", width=1.440, length=0.620, thickness=0.125, bolster_h=0.018,
        mat_name="seat_bolster_dark", col=col, parent=parent,
        location=(0.0, y_rb, z_rb), rotation=(-math.pi * 0.5 + tilt_r, 0.0, 0.0)
    )
    for rx_f, rtag in [(-0.44, "L"), (0.0, "C"), (0.44, "R")]:
        make_box(f"Seat_Row3_BackFabric_{rtag}", size=(0.34, 0.018, 0.49),
                 location=(rx_f, y_rb + 0.060, z_rb), rotation=(tilt_r, 0.0, 0.0), bevel=0.006,
                 mat_name="seat_center_fabric", col=col, parent=parent)
    for dx_h, htag in [(-0.66, "L"), (0.66, "R")]:
        make_box(f"Seat_Row3_BenchHinge_{htag}", size=(0.036, 0.095, 0.145),
                 location=(dx_h, -1.70, 0.745), bevel=0.006,
                 mat_name="chassis_black", col=col, parent=parent)
    # 3 подголовника заднего дивана на 6 хромированных штырях (итого 2 + 2 + 3 = 7 подголовников!)
    for htag, hx, hw in [("L", -0.450, 0.255), ("C", 0.000, 0.240), ("R", 0.450, 0.255)]:
        p_rt = Vector((hx, y_rb - 0.300 * math.sin(tilt_r), z_rb + 0.300 * math.cos(tilt_r)))
        _add_headrest_on_posts(f"Seat_Row3_{htag}", p_rt, tilt_r, facing_rear=False, hr_w=hw, col=col, parent=parent)

    # Задняя полка-продолжение спального места Multivan за 3-м рядом (Y = -1.86..-2.24, Z = 0.76!)
    make_box("Multivan_RearBed_ParcelShelf", size=(1.42, 0.38, 0.036),
             location=(0.0, -2.05, 0.765), bevel=0.010,
             mat_name="seat_bolster_dark", col=col, parent=parent)
    for side, tag in [(-1, "L"), (1, "R")]:
        make_box(f"Multivan_RearShelf_Support_{tag}", size=(0.055, 0.38, 0.34),
                 location=(side * 0.68, -2.05, 0.595), bevel=0.006,
                 mat_name="chassis_black", col=col, parent=parent)
        # Ремни безопасности передних кресел на стойках B
        make_tube_along_points(f"Seatbelt_Front_{tag}",
                               [(side * 0.765, S.Y_B_PILLAR - 0.01, 1.48),
                                (side * 0.785, S.Y_B_PILLAR - 0.01, 0.48)],
                               radius=0.0085, segments=6, samples=6,
                               mat_name="seatbelt_black", col=col, parent=parent)


def _build_van_headliner_and_accessories(col, parent):
    """Высокий ровный потолок салона VW T4 Multivan, салонное зеркало, козырьки, плафоны и поручни."""
    nx, ny = 16, 22
    g_hl = []
    for iy in range(ny):
        y = -2.24 + (0.635 - (-2.24)) * iy / (ny - 1)
        xr, _, _ = BS.eval_greenhouse_rail(y)
        xr_in = xr - 0.068
        g_hl.append([Vector((-xr_in + 2.0 * xr_in * ix / (nx - 1), y,
                             BS.eval_roof_z(-xr_in + 2.0 * xr_in * ix / (nx - 1), y) - 0.036))
                     for ix in range(nx)])
    hl_o = create_mesh_object("Headliner_Multivan_Main", build_grid_bmesh(g_hl),
                              mat_name="headliner_grey", col=col, parent=parent, smooth=True)
    add_solidify(hl_o, thickness=0.008, offset=-1.0)

    # Салонное зеркало заднего вида + козырьки + потолочные плафоны кабины и пассажирского салона!
    make_tube_along_points("Rearview_Mirror_Stalk",
                           [(0.0, 0.640, 1.885), (0.0, 0.695, 1.745)],
                           radius=0.008, segments=8, samples=4, mat_name="trim_black_matte", col=col, parent=parent)
    make_box("Rearview_Mirror_Housing", size=(0.230, 0.030, 0.062),
             location=(0.0, 0.705, 1.745), bevel=0.008, mat_name="trim_black_matte", col=col, parent=parent)
    make_box("Rearview_Mirror_Glass", size=(0.214, 0.005, 0.050),
             location=(0.0, 0.688, 1.745), mat_name="mirror_chrome", col=col, parent=parent)
    for side, tag in [(-1, "L"), (1, "R")]:
        make_box(f"SunVisor_{tag}", size=(0.40, 0.145, 0.018),
                 location=(side * 0.36, 0.565, 1.868), rotation=(0.14, 0.0, 0.0), bevel=0.006,
                 mat_name="headliner_grey", col=col, parent=parent)
        for yr_g, gtag in [(0.25, "Cab"), (-0.58, "Mid"), (-1.45, "Rear")]:
            make_box(f"Roof_GrabHandle_{gtag}_{tag}", size=(0.024, 0.165, 0.028),
                     location=(side * 0.675, yr_g, 1.855), bevel=0.006,
                     mat_name="headliner_grey", col=col, parent=parent)
    for y_dl, dtag in [(0.48, "Cab"), (-0.75, "Salon"), (-1.75, "Rear")]:
        make_box(f"Interior_DomeLight_{dtag}", size=(0.165, 0.092, 0.016),
                 location=(0.0, y_dl, 1.898), bevel=0.004,
                 mat_name="interior_light_grey", col=col, parent=parent)


def build_interior(root_parent):
    """Собирает весь 7-местный салон VW T4 Multivan 1995, возвращает пивот 4-спицевого руля."""
    col = get_or_create_collection("10_Interior_Multivan_7Seat")
    _build_floor_carpet_and_side_trim(col, root_parent)
    sw_piv = _build_van_dashboard_shifter_steering(col, root_parent)
    _build_multivan_7_seats(col, root_parent)
    _build_van_headliner_and_accessories(col, root_parent)
    return sw_piv
