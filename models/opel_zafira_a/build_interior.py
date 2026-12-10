# -*- coding: utf-8 -*-
"""
Высокодетализированный 7-МЕСТНЫЙ САЛОН FLEX7 (2 + 3 + 2) И ТОРПЕДО OPEL ZAFIRA A (1999):
- Сплошной ровный ковёр салона строго по BS.eval_floorpan_z + 30 мм (Y = -2.01..+1.12) + 6 ковриков;
- Узнаваемая торпедо Opel Zafira A (родственная Astra G!) с:
  * ЯНТАРНО-ЖЁЛТОЙ (#FFAA22) приборной панелью (0..220 km/h, ZAFIRA A · 2.0 DTI);
  * ВЕРХНИМ ЯНТАРНЫМ ИНФОРМАЦИОННЫМ ДИСПЛЕЕМ OPEL MID/TID ('14:30 · 20.0°C · ZAFIRA FLEX7') в козырьке!
  * 3-СПИЦЕВЫМ РУЛЁМ OPEL с объёмной 3D-эмблемой Opel Blitz и кнопками аудио!
  * Магнитолой OPEL CDR 500 и блоком климата с 3 физическими крутилками!
- 7-МЕСТНАЯ КОМПОНОВКА FLEX7 (2 + 3 + 2):
  * Ряд 1: 2 передних комфортных кресла Opel с 2 подголовниками (4 штыря);
  * Ряд 2: СДВИЖНОЙ 3-МЕСТНЫЙ ДИВАН FLEX7 на длинных стальных салазках пола с 3 подголовниками (6 штырей);
  * Ряд 3: 2 СКЛАДЫВАЕМЫХ В ПОЛ СИДЕНЬЯ FLEX7 между задними арками с 2 подголовниками (4 штыря);
  * ИТОГО: 7 ПОДГОЛОВНИКОВ НА 14 ХРОМИРОВАННЫХ ШТЫРЯХ С ВТУЛКАМИ (0 ВИСЯЩИХ!);
- Цельный светлый потолок, 3 плафона, 6 потолочных ручек, зеркало, козырьки, ремни и багажник за 3-м рядом!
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
    make_opel_blitz_emblem,
)


def _make_closed_sculpted_cushion(name, width, length, thickness, bolster_h,
                                  mat_name, col, parent, location=(0, 0, 0), rotation=(0, 0, 0),
                                  nx=14, ny=12):
    """Строит замкнутую скульптурную подушку/спинку сиденья с боковой поддержкой."""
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


def _build_floor_carpet_and_mats(col, parent):
    """Сплошной формованный ковёр 7-местного салона Flex7 (+30 мм над BS.eval_floorpan_z) + 6 ковриков."""
    nx, ny = 24, 34
    grid = []
    for iy in range(ny):
        y = -2.01 + (1.12 - (-2.01)) * iy / (ny - 1)
        x_lim = BS.eval_x_sill(y) - 0.086
        row = []
        for ix in range(nx):
            x = -x_lim + 2.0 * x_lim * ix / (nx - 1)
            z = BS.eval_floorpan_z(x, y) + 0.030
            row.append(Vector((x, y, z)))
        grid.append(row)
    create_mesh_object("Interior_Floor_Carpet", build_grid_bmesh(grid),
                       mat_name="carpet_anthracite", col=col, parent=parent, smooth=True)

    for mtag, mx, my, mw, ml in [
        ("R1_L", -0.38,  0.68, 0.40, 0.44),
        ("R1_R",  0.38,  0.68, 0.40, 0.44),
        ("R2_L", -0.40, -0.20, 0.36, 0.34),
        ("R2_R",  0.40, -0.20, 0.36, 0.34),
        ("R3_L", -0.32, -0.96, 0.32, 0.28),
        ("R3_R",  0.32, -0.96, 0.32, 0.28),
    ]:
        z_m = BS.eval_floorpan_z(mx, my) + 0.040
        make_box(f"Floor_Mat_{mtag}", size=(mw, ml, 0.008),
                 location=(mx, my, z_m), bevel=0.003,
                 mat_name="seat_bolster_dark", col=col, parent=parent)


def _build_dashboard_console_steering(col, parent):
    """
    Узнаваемая торпедо Opel Zafira A (1999, в стиле Astra G!):
    - Янтарно-жёлтая (#FFAA22) приборная панель (0..220 km/h, ZAFIRA A · 2.0 DTI);
    - Верхний янтарный информационный дисплей Opel MID/TID ('14:30 · 20.0°C · ZAFIRA FLEX7') в козырьке!
    - Магнитола Opel CDR 500 + блок климата с 3 физическими крутилками;
    - 3-спицевый руль Opel с 3D-эмблемой Opel Blitz + кнопки управления аудио;
    - Рычаг 5-МКПП Opel F23, ручник и 3 педали + площадка отдыха.
    """
    # 1. Скульптурная верхняя панель торпедо Opel Zafira A (Y = 0.66..1.22 до лобового стекла!)
    nx, ny = 26, 14
    g_dash = []
    for iy in range(ny):
        ty = iy / (ny - 1)
        y = 1.225 - ty * (1.225 - 0.660)
        row = []
        for ix in range(nx):
            u = -1.0 + 2.0 * ix / (nx - 1)
            x = u * 0.722
            z = 0.972 - 0.048 * (ty ** 1.25) + 0.014 * (1.0 - u * u)
            # Козырёк приборной панели слева
            if -0.58 < x < -0.13 and ty > 0.44:
                k_hood = math.sin(max(0.0, min(1.0, (x + 0.58) / 0.45)) * math.pi)
                z += 0.078 * (k_hood ** 0.80) * math.sin(min(1.0, (ty - 0.44) / 0.56) * math.pi * 0.68)
            # Фирменный центральный козырёк Opel над верхним дисплеем MID/TID!
            if -0.14 < x < 0.14 and ty > 0.52:
                k_mid = math.sin(max(0.0, min(1.0, (x + 0.14) / 0.28)) * math.pi)
                z += 0.044 * (k_mid ** 0.75) * math.sin(min(1.0, (ty - 0.52) / 0.48) * math.pi * 0.75)
            row.append(Vector((x, y, z)))
        g_dash.append(row)
    dash_o = create_mesh_object("Dashboard_Upper_SoftPad",
                                build_grid_bmesh(g_dash, flange_depth=0.026, flange_dir=(0, 0, -1)),
                                mat_name="interior_dash_top", col=col, parent=parent,
                                smooth=True, edge_split_deg=50.0)
    add_subsurf(dash_o, 1, 1)

    make_box("Dashboard_DefrostVent_Strip", size=(0.94, 0.052, 0.012),
             location=(0.0, 1.14, 0.964), bevel=0.003,
             mat_name="trim_black_matte", col=col, parent=parent)

    # Левая и правая нижние части торпедо + бардачок + торцы + фирменный круглый переключатель света Opel!
    make_box("Dashboard_Lower_Left", size=(0.56, 0.34, 0.190),
             location=(-0.42, 0.870, 0.780), bevel=0.016,
             mat_name="interior_dash_top", col=col, parent=parent)
    make_box("Dashboard_Lower_Right", size=(0.56, 0.34, 0.210),
             location=( 0.42, 0.870, 0.810), bevel=0.016,
             mat_name="interior_dash_top", col=col, parent=parent)
    make_box("Dashboard_Glovebox_Door", size=(0.46, 0.036, 0.160),
             location=(0.42, 0.700, 0.755), rotation=(-0.15, 0.0, 0.0), bevel=0.008,
             mat_name="interior_grey_plastic", col=col, parent=parent)
    make_box("Dashboard_Glovebox_Handle", size=(0.076, 0.018, 0.022),
             location=(0.27, 0.680, 0.805), bevel=0.004,
             mat_name="trim_black_matte", col=col, parent=parent)
    for side, tag in [(-1, "L"), (1, "R")]:
        make_box(f"Dashboard_SideEndCap_{tag}", size=(0.022, 0.40, 0.230),
                 location=(side * 0.715, 0.88, 0.830), bevel=0.010,
                 mat_name="interior_dash_top", col=col, parent=parent)
        make_box(f"Dashboard_SideVent_{tag}", size=(0.110, 0.028, 0.066),
                 location=(side * 0.615, 0.690, 0.875), bevel=0.005,
                 mat_name="trim_black_matte", col=col, parent=parent)

    # Круглый блок управления светом Opel (слева от руля)
    make_box("Headlight_Switch_Bezel", size=(0.092, 0.026, 0.088),
             location=(-0.600, 0.692, 0.785), bevel=0.005,
             mat_name="trim_black_matte", col=col, parent=parent)
    make_cylinder("Headlight_Switch_RotaryKnob", radius=0.021, depth=0.024, segments=20,
                  axis="Y", location=(-0.604, 0.676, 0.798), bevel=0.003,
                  mat_name="trim_black_matte", col=col, parent=parent)

    # 2. ЯНТАРНО-ЖЁЛТАЯ (#FFAA22) ПРИБОРНАЯ ПАНЕЛЬ OPEL ZAFIRA A (100% ВИДНА СКВОЗЬ 3-СПИЦЕВЫЙ РУЛЬ!)
    x_cl = -0.355
    make_box("GaugeCluster_RecessBack", size=(0.350, 0.064, 0.138),
             location=(x_cl, 0.728, 0.908), bevel=0.010,
             mat_name="trim_black_matte", col=col, parent=parent)
    for dx_s, stag in [(-0.170, "L"), (0.170, "R")]:
        make_box(f"GaugeCluster_SideHood_{stag}", size=(0.018, 0.102, 0.136),
                 location=(x_cl + dx_s, 0.676, 0.908), bevel=0.006,
                 mat_name="interior_dash_top", col=col, parent=parent)
    make_box("GaugeCluster_TopVisor", size=(0.365, 0.114, 0.024),
             location=(x_cl, 0.670, 0.980), rotation=(0.10, 0.0, 0.0), bevel=0.008,
             mat_name="interior_dash_top", col=col, parent=parent)
    gc_face = make_box("GaugeCluster_Face_OpelAmber", size=(0.320, 0.006, 0.118),
                       location=(x_cl, 0.690, 0.906), rotation=(-0.18, 0.0, 0.0),
                       mat_name="gauge_cluster", col=col, parent=parent)
    assign_planar_uv(gc_face.data, axis="Y", flip_x=False, flip_y=False)
    # 4 кольца приборов Opel Astra G / Zafira A (Топливо, Тахометр, Спидометр, Температура!)
    for dx_r, rr, dz_r, rtag in [
        (-0.128, 0.024, -0.012, "Fuel"),
        (-0.064, 0.044, -0.002, "Tach"),
        ( 0.064, 0.044, -0.002, "Speedo"),
        ( 0.128, 0.024, -0.012, "Temp"),
    ]:
        make_hollow_cylinder(f"GaugeCluster_BezelRing_{rtag}", r_outer=rr, r_inner=rr - 0.0038,
                             depth=0.015, segments=28, axis="Y",
                             location=(x_cl + dx_r, 0.681, 0.906 + dz_r), rotation=(-0.18, 0.0, 0.0),
                             mat_name="trim_black_matte", col=col, parent=parent)

    # 3. ЦЕНТРАЛЬНАЯ КОНСОЛЬ OPEL ZAFIRA A:
    #    Верхний янтарный Opel MID/TID -> двойные дефлекторы -> аварийка -> Opel CDR 500 -> 3 крутилки климата!
    make_box("CenterConsole_MainFrame", size=(0.264, 0.088, 0.440),
             location=(0.0, 0.708, 0.755), rotation=(-0.15, 0.0, 0.0), bevel=0.012,
             mat_name="interior_dash_top", col=col, parent=parent)

    # ВЕРХНИЙ ЯНТАРНЫЙ ИНФО-ДИСПЛЕЙ OPEL MID/TID ('14:30 · 20.0°C · ZAFIRA FLEX7') в собственном козырьке!
    make_box("Opel_MID_TID_Hood", size=(0.236, 0.086, 0.068),
             location=(0.0, 0.692, 0.958), rotation=(-0.12, 0.0, 0.0), bevel=0.010,
             mat_name="interior_dash_top", col=col, parent=parent)
    mid_scr = make_box("Opel_MID_TID_Screen", size=(0.206, 0.008, 0.052),
                       location=(0.0, 0.651, 0.956), rotation=(-0.12, 0.0, 0.0),
                       mat_name="mid_tid_display", col=col, parent=parent)
    assign_planar_uv(mid_scr.data, axis="Y", flip_x=False, flip_y=False)

    # Двойные центральные дефлекторы обдува + кнопка аварийки
    for dx_v, vtag in [(-0.058, "L"), (0.058, "R")]:
        make_box(f"Center_AirVent_{vtag}", size=(0.102, 0.028, 0.058),
                 location=(dx_v, 0.678, 0.885), rotation=(-0.15, 0.0, 0.0), bevel=0.004,
                 mat_name="trim_black_matte", col=col, parent=parent)
    make_box("Hazard_Button_Red", size=(0.032, 0.018, 0.022),
             location=(0.0, 0.666, 0.836), rotation=(-0.15, 0.0, 0.0), bevel=0.002,
             mat_name="door_warning_red", col=col, parent=parent)

    # Штатная 1-DIN магнитола OPEL CDR 500 (янтарная подсветка!)
    rad = make_box("Radio_Opel_CDR500", size=(0.204, 0.024, 0.068),
                   location=(0.0, 0.662, 0.778), rotation=(-0.15, 0.0, 0.0), bevel=0.003,
                   mat_name="cdr500_radio", col=col, parent=parent)
    assign_planar_uv(rad.data, axis="Y", flip_x=False, flip_y=False)

    # Блок климата Opel Zafira A с 3 физическими крутилками
    ac_u = make_box("Manual_AC_Panel_Opel", size=(0.204, 0.026, 0.072),
                    location=(0.0, 0.648, 0.692), rotation=(-0.15, 0.0, 0.0), bevel=0.003,
                    mat_name="manual_ac_panel", col=col, parent=parent)
    assign_planar_uv(ac_u.data, axis="Y", flip_x=False, flip_y=False)
    for dx_k, ktag in [(-0.062, "Temp"), (0.0, "Fan"), (0.062, "Mode")]:
        make_cylinder(f"Manual_AC_Dial_{ktag}", radius=0.017, depth=0.020, segments=20,
                      axis="Y", location=(dx_k, 0.632, 0.692), rotation=(-0.15, 0.0, 0.0),
                      bevel=0.003, mat_name="trim_black_matte", col=col, parent=parent)
        make_box(f"Manual_AC_DialGrip_{ktag}", size=(0.007, 0.012, 0.028),
                 location=(dx_k, 0.622, 0.692), rotation=(-0.15, 0.0, 0.0),
                 bevel=0.002, mat_name="interior_grey_plastic", col=col, parent=parent)

    make_box("CenterConsole_LowerCubby", size=(0.204, 0.036, 0.082),
             location=(0.0, 0.638, 0.602), rotation=(-0.15, 0.0, 0.0), bevel=0.005,
             mat_name="trim_black_matte", col=col, parent=parent)

    # 4. НАПОЛЬНАЯ ЦЕНТРАЛЬНАЯ КОНСОЛЬ + РЫЧАГ 5-МКПП OPEL F23 + РУЧНИК!
    g_tun = []
    for iy in range(10):
        y = 0.72 - iy * (0.72 - (-0.06)) / 9.0
        z_fl = BS.eval_floorpan_z(0.112, y) + 0.034
        z_top = 0.440 if y > 0.34 else 0.395
        g_tun.append([
            Vector((-0.114, y, z_fl)),
            Vector((-0.102, y, z_top)),
            Vector(( 0.102, y, z_top)),
            Vector(( 0.114, y, z_fl)),
        ])
    create_mesh_object("CenterConsole_Tunnel_Housing", build_grid_bmesh(g_tun, closed_v=False),
                       mat_name="interior_grey_plastic", col=col, parent=parent,
                       smooth=True, edge_split_deg=42.0)

    make_box("Shifter_Bezel_OpelF23", size=(0.126, 0.145, 0.012),
             location=(0.0, 0.465, 0.445), bevel=0.004,
             mat_name="trim_black_matte", col=col, parent=parent)
    g_boot = []
    for (zb, rx_b, ry_b) in [
        (0.445, 0.054, 0.062), (0.490, 0.042, 0.048),
        (0.535, 0.032, 0.036), (0.580, 0.021, 0.023), (0.625, 0.013, 0.014),
    ]:
        g_boot.append([Vector((rx_b * math.cos(2.0 * math.pi * k / 20),
                               0.465 + ry_b * math.sin(2.0 * math.pi * k / 20), zb)) for k in range(20)])
    create_mesh_object("Shifter_Leather_Boot", build_grid_bmesh(g_boot, closed_v=True),
                       mat_name="black_leather", col=col, parent=parent, smooth=True)
    make_cylinder("Shifter_Stalk_Steel", radius=0.0085, depth=0.072, segments=12,
                  axis="Z", location=(0.0, 0.465, 0.655),
                  mat_name="chrome", col=col, parent=parent)
    make_cylinder("Shifter_Knob_F23_5Speed", radius=0.024, depth=0.048, segments=22,
                  axis="Z", location=(0.0, 0.465, 0.698), bevel=0.016,
                  mat_name="black_leather", col=col, parent=parent)
    make_cylinder("Shifter_Knob_Cap", radius=0.015, depth=0.006, segments=18,
                  axis="Z", location=(0.0, 0.465, 0.720),
                  mat_name="chrome", col=col, parent=parent)

    make_tube_along_points("Handbrake_Lever_Leather",
                           [(-0.042, 0.10, 0.405), (-0.042, 0.26, 0.475)],
                           radius=0.016, segments=12, samples=6,
                           mat_name="black_leather", col=col, parent=parent)
    make_cylinder("Handbrake_ReleaseButton", radius=0.008, depth=0.016, segments=12,
                  axis="Y", location=(-0.042, 0.270, 0.478),
                  mat_name="chrome", col=col, parent=parent)

    # 5. РУЛЕВАЯ КОЛОНКА + ФИРМЕННЫЙ 3-СПИЦЕВЫЙ РУЛЬ OPEL С 3D-МОЛНИЕЙ OPEL BLITZ + 3 ПЕДАЛИ!
    col_tilt = math.radians(-24.0)
    make_box("SteeringColumn_Shroud", size=(0.106, 0.220, 0.095),
             location=(x_cl, 0.620, 0.848), rotation=(col_tilt, 0.0, 0.0), bevel=0.014,
             mat_name="trim_black_matte", col=col, parent=parent)
    for side_s, stag in [(-1, "TurnSignal"), (1, "Wipers")]:
        make_tube_along_points(f"SteeringStalk_{stag}",
                               [(x_cl + side_s * 0.048, 0.578, 0.870),
                                (x_cl + side_s * 0.142, 0.570, 0.892)],
                               radius=0.007, segments=8, samples=5,
                               mat_name="trim_black_matte", col=col, parent=parent)

    sw_piv = make_empty("SteeringWheel_Pivot", location=(x_cl, 0.498, 0.900),
                        rotation=(col_tilt, 0.0, 0.0), col=col, parent=parent, size=0.025)
    n_rim = 36
    rim_pts = [Vector((0.184 * math.cos(2.0 * math.pi * k / n_rim), 0.0, 0.184 * math.sin(2.0 * math.pi * k / n_rim)))
               for k in range(n_rim)]
    make_tube_along_points("SteeringWheel_Rim_Leather", rim_pts, radius=0.0175, segments=12,
                           samples=n_rim, closed=True, mat_name="black_leather", col=col, parent=sw_piv)

    # 3 классические широкие спицы Opel Astra G / Zafira A (9:00, 3:00, 6:00!) + кнопки аудио!
    for sp_tag, p_end in [
        ("Left",   (-0.176, 0.0,  0.004)),
        ("Right",  ( 0.176, 0.0,  0.004)),
        ("Bottom", ( 0.000, 0.0, -0.176)),
    ]:
        make_tube_along_points(f"SteeringWheel_Spoke_{sp_tag}",
                               [(0.0, 0.020, -0.004), p_end],
                               radius=0.021 if sp_tag == "Bottom" else 0.018, segments=10, samples=5,
                               mat_name="black_leather", col=col, parent=sw_piv)
    # Кнопки управления магнитолой CDR 500 на левой и правой спицах руля Opel!
    for side_b, btag in [(-1, "L"), (1, "R")]:
        make_box(f"SteeringWheel_AudioButtons_{btag}", size=(0.036, 0.018, 0.024),
                 location=(side_b * 0.108, -0.004, 0.008), bevel=0.004,
                 mat_name="trim_black_matte", col=col, parent=sw_piv)
    # Трапециевидная центральная подушка Airbag + 3D-эмблема Opel Blitz!
    make_box("SteeringWheel_Airbag_Hub", size=(0.148, 0.054, 0.112),
             location=(0.0, 0.012, 0.002), bevel=0.026, bevel_segs=3,
             mat_name="interior_dash_top", col=col, parent=sw_piv)
    make_opel_blitz_emblem(
        "SteeringWheel_Opel_Blitz", radius=0.027, depth=0.006, axis="Y", face_sign=-1.0,
        location=(0.0, -0.016, 0.002), col=col, parent=sw_piv,
        with_backing=True, backing_mat="gloss_black"
    )

    # Педальный узел (3 педали + площадка отдыха левой ноги у моторного щита Y = 1.12!)
    for ptag, px, py, pz, pw, ph in [
        ("Clutch", -0.475, 0.935, 0.415, 0.052, 0.068),
        ("Brake",  -0.378, 0.935, 0.415, 0.058, 0.068),
        ("Gas",    -0.278, 0.960, 0.395, 0.044, 0.118),
    ]:
        make_box(f"Pedal_Pad_{ptag}", size=(pw, 0.014, ph),
                 location=(px, py, pz), rotation=(0.35, 0.0, 0.0), bevel=0.003,
                 mat_name="rubber_black", col=col, parent=parent)
        make_tube_along_points(f"Pedal_Arm_{ptag}",
                               [(px, py + 0.008, pz + 0.010), (px, 1.025, 0.700)],
                               radius=0.006, segments=8, samples=5,
                               mat_name="forged_steel", col=col, parent=parent)
    make_box("Driver_DeadPedal_Footrest", size=(0.080, 0.022, 0.210),
             location=(-0.595, 0.990, 0.425), rotation=(0.55, 0.0, 0.0), bevel=0.005,
             mat_name="trim_black_matte", col=col, parent=parent)

    return sw_piv


def _add_headrest_on_2_chrome_posts(prefix, sx, y_bk, z_bk, h_back, w_hr, tilt_back, col, parent):
    """Устанавливает подголовник жёстко на 2 хромированных штырях с втулками в спинку (0 висящих!)."""
    dy_u, dz_u = -math.sin(tilt_back), math.cos(tilt_back)
    p_top_bk = Vector((sx, y_bk + (h_back * 0.48) * dy_u, z_bk + (h_back * 0.48) * dz_u))
    for dx_p, ptag in [(-0.062, "L"), (0.062, "R")]:
        make_cylinder(f"{prefix}_HeadrestGrommet_{ptag}", radius=0.0125, depth=0.018,
                      segments=12, axis="Z", location=p_top_bk + Vector((dx_p, 0.0, 0.0)),
                      rotation=(tilt_back, 0.0, 0.0), mat_name="trim_black_matte", col=col, parent=parent)
        make_cylinder(f"{prefix}_HeadrestPost_{ptag}", radius=0.0058, depth=0.172,
                      segments=10, axis="Z",
                      location=p_top_bk + Vector((dx_p, 0.030 * dy_u, 0.030 * dz_u)),
                      rotation=(tilt_back, 0.0, 0.0), mat_name="chrome", col=col, parent=parent)
    p_hr = p_top_bk + Vector((0.0, 0.100 * dy_u, 0.100 * dz_u))
    _make_closed_sculpted_cushion(
        f"{prefix}_Headrest", width=w_hr, length=0.168, thickness=0.088, bolster_h=0.006,
        mat_name="seat_bolster_dark", col=col, parent=parent,
        location=p_hr, rotation=(-math.pi * 0.5 + tilt_back - 0.12, 0.0, 0.0)
    )


def _build_single_seat(prefix, sx, sy, z_cush, w_cush, l_cush, h_back, tilt_back, col, parent,
                       inner_armrest_side=0):
    """Строит одно индивидуальное кресло (Ряд 1 или складываемый 3-й ряд Flex7) с подголовником на 2 штырях."""
    dx_leg = w_cush * 0.34
    for sgn_l, ltag in [(-1, "L"), (1, "R")]:
        lx = sx + sgn_l * dx_leg
        z_fl = BS.eval_floorpan_z(lx, sy) + 0.030
        h_riser = max(0.060, (z_cush - 0.034) - z_fl)
        make_box(f"{prefix}_FloorRail_{ltag}", size=(0.032, l_cush * 0.88, 0.024),
                 location=(lx, sy, z_fl + 0.010), bevel=0.004,
                 mat_name="chassis_black", col=col, parent=parent)
        make_box(f"{prefix}_Riser_{ltag}", size=(0.028, l_cush * 0.66, h_riser),
                 location=(lx, sy, z_fl + h_riser * 0.5 + 0.012), bevel=0.004,
                 mat_name="chassis_black", col=col, parent=parent)

    _make_closed_sculpted_cushion(
        f"{prefix}_Cushion", width=w_cush, length=l_cush, thickness=0.112, bolster_h=0.030,
        mat_name="seat_bolster_dark", col=col, parent=parent,
        location=(sx, sy + 0.028, z_cush), rotation=(-0.05, 0.0, 0.0)
    )
    make_box(f"{prefix}_CushionFabric", size=(w_cush * 0.58, l_cush * 0.84, 0.016),
             location=(sx, sy + 0.028, z_cush + 0.055), rotation=(-0.05, 0.0, 0.0), bevel=0.006,
             mat_name="seat_center_fabric", col=col, parent=parent)

    for sgn_h, htag in [(-1, "L"), (1, "R")]:
        make_box(f"{prefix}_ReclineHinge_{htag}", size=(0.022, 0.074, 0.110),
                 location=(sx + sgn_h * (w_cush * 0.47), sy - l_cush * 0.36, z_cush + 0.050), bevel=0.006,
                 mat_name="trim_black_matte", col=col, parent=parent)

    w_back = w_cush - 0.016
    y_bk = sy - l_cush * 0.46
    z_bk = z_cush + h_back * 0.54
    _make_closed_sculpted_cushion(
        f"{prefix}_Backrest", width=w_back, length=h_back, thickness=0.106, bolster_h=0.032,
        mat_name="seat_bolster_dark", col=col, parent=parent,
        location=(sx, y_bk, z_bk), rotation=(-math.pi * 0.5 + tilt_back, 0.0, 0.0)
    )
    make_box(f"{prefix}_BackFabric", size=(w_back * 0.56, 0.016, h_back * 0.78),
             location=(sx, y_bk + 0.051, z_bk), rotation=(tilt_back, 0.0, 0.0), bevel=0.006,
             mat_name="seat_center_fabric", col=col, parent=parent)

    if inner_armrest_side != 0:
        x_arm = sx + inner_armrest_side * (w_back * 0.5 + 0.028)
        make_cylinder(f"{prefix}_ArmrestPivot", radius=0.019, depth=0.048, segments=14,
                      axis="X", location=(sx + inner_armrest_side * (w_back * 0.48), y_bk + 0.02, z_bk - 0.095),
                      mat_name="trim_black_matte", col=col, parent=parent)
        make_box(f"{prefix}_Armrest", size=(0.052, 0.265, 0.054),
                 location=(x_arm, y_bk + 0.135, z_bk - 0.090), bevel=0.016,
                 mat_name="seat_bolster_dark", col=col, parent=parent)

    _add_headrest_on_2_chrome_posts(prefix, sx, y_bk, z_bk, h_back, min(0.235, w_back * 0.56),
                                    tilt_back, col, parent)


def _build_flex7_row2_sliding_bench(col, parent):
    """
    КУЛЬТОВЫЙ СДВИЖНОЙ 3-МЕСТНЫЙ ДИВАН FLEX7 (Ряд 2 Opel Zafira A, Y = -0.555):
    - установлен на 2 мощных длинных продольных стальных рельсах Flex7 (сдвигается на 54 см!);
    - цельная 3-местная профилированная подушка + 3-секционная профилированная спинка (40/20/40)
      с тканевыми вставками Opel;
    - 3 ОТДЕЛЬНЫХ ПОДГОЛОВНИКА НА 6 ХРОМИРОВАННЫХ ШТЫРЯХ (X = -0.415, 0.000, +0.415)!
    """
    sy = -0.555
    z_cush = 0.490
    l_cush = 0.445
    h_back = 0.545
    tilt_back = 0.20

    # Длинные продольные стальные рельсы системы Flex7 на полу салона + рама дивана
    for sgn_l, ltag in [(-1, "L"), (1, "R")]:
        lx = sgn_l * 0.465
        z_fl = BS.eval_floorpan_z(lx, sy) + 0.030
        h_riser = max(0.065, (z_cush - 0.035) - z_fl)
        make_box(f"Flex7_Row2_LongSlideTrack_{ltag}", size=(0.044, 0.68, 0.026),
                 location=(lx, sy - 0.03, z_fl + 0.011), bevel=0.004,
                 mat_name="chassis_black", col=col, parent=parent)
        make_box(f"Flex7_Row2_RiserFrame_{ltag}", size=(0.036, l_cush * 0.72, h_riser),
                 location=(lx, sy, z_fl + h_riser * 0.5 + 0.012), bevel=0.004,
                 mat_name="chassis_black", col=col, parent=parent)
    make_box("Flex7_Row2_UnderCrossBar", size=(1.08, 0.055, 0.038),
             location=(0.0, sy, z_cush - 0.056), bevel=0.005,
             mat_name="chassis_black", col=col, parent=parent)

    # Цельный 3-местный профилированный диван Flex7 (ширина 1.24 м, 3 посадочных места!)
    _make_closed_sculpted_cushion(
        "Flex7_Row2_BenchCushion", width=1.24, length=l_cush, thickness=0.114, bolster_h=0.026,
        mat_name="seat_bolster_dark", col=col, parent=parent,
        location=(0.0, sy + 0.028, z_cush), rotation=(-0.05, 0.0, 0.0), nx=22, ny=12
    )
    y_bk = sy - l_cush * 0.45
    z_bk = z_cush + h_back * 0.54
    _make_closed_sculpted_cushion(
        "Flex7_Row2_BenchBackrest", width=1.22, length=h_back, thickness=0.106, bolster_h=0.028,
        mat_name="seat_bolster_dark", col=col, parent=parent,
        location=(0.0, y_bk, z_bk), rotation=(-math.pi * 0.5 + tilt_back, 0.0, 0.0), nx=22, ny=12
    )
    # 3 тканевых секции сиденья и спинки (левая / центральная / правая) + 3 подголовника на 6 штырях!
    for rtag, rx, sw in [("L", -0.415, 0.30), ("C", 0.000, 0.28), ("R", 0.415, 0.30)]:
        make_box(f"Flex7_Row2_CushionFabric_{rtag}", size=(sw, l_cush * 0.82, 0.016),
                 location=(rx, sy + 0.028, z_cush + 0.056), rotation=(-0.05, 0.0, 0.0), bevel=0.006,
                 mat_name="seat_center_fabric", col=col, parent=parent)
        make_box(f"Flex7_Row2_BackFabric_{rtag}", size=(sw, 0.016, h_back * 0.76),
                 location=(rx, y_bk + 0.052, z_bk), rotation=(tilt_back, 0.0, 0.0), bevel=0.006,
                 mat_name="seat_center_fabric", col=col, parent=parent)
        _add_headrest_on_2_chrome_posts(f"Flex7_Row2_{rtag}", rx, y_bk, z_bk, h_back, 0.225,
                                        tilt_back, col, parent)

    for sgn_h, htag in [(-1, "L"), (1, "R")]:
        make_box(f"Flex7_Row2_ReclineHinge_{htag}", size=(0.024, 0.076, 0.110),
                 location=(sgn_h * 0.615, sy - l_cush * 0.35, z_cush + 0.050), bevel=0.006,
                 mat_name="trim_black_matte", col=col, parent=parent)


def _build_3row_7seats_flex7(col, parent):
    """
    Аутентичная 7-местная система Flex7 (2 + 3 + 2) Opel Zafira A:
    - Ряд 1: 2 передних кресла;
    - Ряд 2: сдвижной 3-местный диван Flex7;
    - Ряд 3: 2 складываемых в пол задних кресла Flex7;
    Итого 7 мест и 7 подголовников на 14 хромированных штырях (0 висящих!).
    """
    # Ряд 1 (2 передних кресла: водитель -0.388, пассажир +0.388, Y = +0.200)
    _build_single_seat("Seat_Row1_L", -0.388, 0.200, z_cush=0.485, w_cush=0.485, l_cush=0.465,
                       h_back=0.585, tilt_back=0.19, col=col, parent=parent, inner_armrest_side=1)
    _build_single_seat("Seat_Row1_R",  0.388, 0.200, z_cush=0.485, w_cush=0.485, l_cush=0.465,
                       h_back=0.585, tilt_back=0.19, col=col, parent=parent, inner_armrest_side=0)

    # Ряд 2 (сдвижной 3-местный диван Flex7, Y = -0.555)
    _build_flex7_row2_sliding_bench(col, parent)

    # Ряд 3 (2 складываемых в пол сиденья Flex7 между колёсными арками, X = ±0.320, Y = -1.320!)
    for rtag, rx in [("L", -0.320), ("R", 0.320)]:
        _build_single_seat(f"Flex7_Row3_{rtag}", rx, -1.320, z_cush=0.545, w_cush=0.415, l_cush=0.410,
                           h_back=0.510, tilt_back=0.20, col=col, parent=parent)

    # Ремни безопасности на стойках B и C (жёстко заведены в стойки — 0 mm BVH!) + замки
    for side, tag in [(-1, "L"), (1, "R")]:
        x_b_top = BS.eval_greenhouse_side_x(S.Y_B_PILLAR, 1.28) - 0.042
        make_tube_along_points(f"Seatbelt_Row1_{tag}",
                               [(side * x_b_top, S.Y_B_PILLAR - 0.01, 1.28),
                                (side * 0.725,   S.Y_B_PILLAR - 0.01, 0.44)],
                               radius=0.0085, segments=6, samples=6,
                               mat_name="seatbelt_black", col=col, parent=parent)
        make_tube_along_points(f"Seatbelt_Row2_{tag}",
                               [(side * 0.695, -1.02, 1.28),
                                (side * 0.720, -1.02, 0.48)],
                               radius=0.0085, segments=6, samples=6,
                               mat_name="seatbelt_black", col=col, parent=parent)
        make_box(f"Seatbelt_Buckle_Row1_{tag}", size=(0.024, 0.044, 0.078),
                 location=(side * 0.160, 0.115, 0.495), bevel=0.004,
                 mat_name="trim_black_matte", col=col, parent=parent)


def _build_headliner_and_flex7_cargo(col, parent):
    """
    Цельный высокий потолок Opel Zafira A (Y = +0.385..-1.925), салонное зеркало, козырьки,
    6 потолочных ручек, 3 плафона освещения, боковины 3-го ряда и аккуратный багажник за 3-м рядом!
    """
    nx, ny = 18, 22
    g_hl = []
    for iy in range(ny):
        y = -1.925 + (0.385 - (-1.925)) * iy / (ny - 1)
        xr, _, _ = BS.eval_greenhouse_rail(y)
        xr_in = xr - 0.064
        row = []
        for ix in range(nx):
            u = -1.0 + 2.0 * ix / (nx - 1)
            x = u * xr_in
            row.append(Vector((x, y, BS.eval_roof_z(x, y) - 0.032)))
        g_hl.append(row)
    hl_o = create_mesh_object("Headliner_Full_Panel", build_grid_bmesh(g_hl),
                              mat_name="headliner_grey", col=col, parent=parent, smooth=True)
    add_solidify(hl_o, thickness=0.008, offset=-1.0)

    # Салонное зеркало, козырьки, 6 потолочных ручек (все 3 ряда!), 3 плафона
    make_tube_along_points("Rearview_Mirror_Stalk",
                           [(0.0, 0.385, 1.562), (0.0, 0.445, 1.440)],
                           radius=0.0072, segments=8, samples=4, mat_name="trim_black_matte", col=col, parent=parent)
    make_box("Rearview_Mirror_Housing", size=(0.220, 0.026, 0.056),
             location=(0.0, 0.455, 1.440), bevel=0.008, mat_name="trim_black_matte", col=col, parent=parent)
    make_box("Rearview_Mirror_Glass", size=(0.205, 0.005, 0.044),
             location=(0.0, 0.440, 1.440), mat_name="mirror_chrome", col=col, parent=parent)
    for side, tag in [(-1, "L"), (1, "R")]:
        make_box(f"SunVisor_{tag}", size=(0.34, 0.140, 0.015),
                 location=(side * 0.30, 0.330, 1.552), rotation=(0.14, 0.0, 0.0), bevel=0.006,
                 mat_name="headliner_grey", col=col, parent=parent)
        for yr_g, gtag in [(0.12, "Row1"), (-0.60, "Row2"), (-1.36, "Row3")]:
            make_box(f"Roof_GrabHandle_{gtag}_{tag}", size=(0.022, 0.150, 0.024),
                     location=(side * 0.525, yr_g, 1.572), bevel=0.006,
                     mat_name="headliner_grey", col=col, parent=parent)
    for yd, dtag in [(0.26, "Front"), (-0.54, "Mid"), (-1.52, "Rear")]:
        make_box(f"Interior_DomeLight_{dtag}", size=(0.135, 0.072, 0.014),
                 location=(0.0, yd, BS.eval_roof_z(0.0, yd) - 0.036), bevel=0.004,
                 mat_name="interior_light_grey", col=col, parent=parent)

    # Боковые панели 3-го ряда и багажник за 3-м рядом Flex7 (Y = -1.64..-2.02)
    make_box("Trunk_Flex7_RearDeck", size=(1.08, 0.42, 0.020),
             location=(0.0, -1.83, 0.422), bevel=0.005,
             mat_name="trunk_carpet", col=col, parent=parent)
    for tx, ty, ttag in [(-0.46, -1.66, "FL"), (0.46, -1.66, "FR"), (-0.46, -1.98, "RL"), (0.46, -1.98, "RR")]:
        make_box(f"Trunk_TieDownLoop_{ttag}", size=(0.026, 0.040, 0.014),
                 location=(tx, ty, 0.436), bevel=0.003, mat_name="chrome", col=col, parent=parent)

    for side, tag in [(-1, "L"), (1, "R")]:
        make_box(f"Cargo_SideTrim_Panel_{tag}", size=(0.096, 0.86, 0.540),
                 location=(side * 0.648, -1.46, 0.695), bevel=0.018,
                 mat_name="interior_grey_plastic", col=col, parent=parent)
        make_box(f"Cargo_WheelArch_Cover_{tag}", size=(0.140, 0.50, 0.250),
                 location=(side * 0.610, -1.35, 0.530), bevel=0.034,
                 mat_name="trunk_carpet", col=col, parent=parent)
        make_box(f"Cargo_Row3_Armrest_{tag}", size=(0.072, 0.48, 0.044),
                 location=(side * 0.600, -1.36, 0.780), bevel=0.012,
                 mat_name="interior_dash_top", col=col, parent=parent)
        make_box(f"Cargo_SideStorage_Door_{tag}", size=(0.022, 0.24, 0.200),
                 location=(side * 0.598, -1.73, 0.660), bevel=0.006,
                 mat_name="trim_black_matte", col=col, parent=parent)
    make_cylinder("Cargo_12V_PowerSocket", radius=0.015, depth=0.024, segments=16,
                  axis="X", location=(0.595, -1.80, 0.810),
                  mat_name="trim_black_matte", col=col, parent=parent)


def build_interior(root_parent):
    """Собирает весь 7-местный салон Flex7 Opel Zafira A (1999) и возвращает пивот 3-спицевого руля."""
    col = get_or_create_collection("10_Interior_Cabin_Flex7")
    _build_floor_carpet_and_mats(col, root_parent)
    sw_piv = _build_dashboard_console_steering(col, root_parent)
    _build_3row_7seats_flex7(col, root_parent)
    _build_headliner_and_flex7_cargo(col, root_parent)
    return sw_piv
