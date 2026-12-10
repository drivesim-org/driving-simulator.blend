# -*- coding: utf-8 -*-
"""
Высокодетализированный 3-РЯДНЫЙ 7-МЕСТНЫЙ САЛОН MPV VW Sharan I (7M, 1995–1999 Original Shape):
- Сплошной ровный ковёр MPV строго по BS.eval_floorpan_z + 32 мм (Y = -2.14..+1.20) + 6 ковриков;
- Глубокая обтекаемая однообъёмная торпедо MPV, простирающаяся далеко вперёд к лобовому стеклу!
- Аутентичная ЗЕЛЁНАЯ приборная панель VW Sharan 1997 (0..220 км/ч, VW SHARAN 7M / 1.9 TDI),
  классический 4-спицевый руль VW с 3D-эмблемой, магнитола VW Beta/Gamma и блок ручного A/C с 3 крутилками!
- 3 РЯДА ПОЛНОЦЕННЫХ ИНДИВИДУАЛЬНЫХ КРЕСЕЛ MPV (2 + 3 + 2 = 7 МЕСТ!):
  * Ряд 1 (2 капитанских кресла с откидными внутренними подлокотниками);
  * Ряд 2 (3 отдельных съёмных кресла минивэна на стальных напольных салазках);
  * Ряд 3 (2 отдельных полноценных кресла в задней части салона между колёсными арками);
  * ВСЕ 7 ПОДГОЛОВНИКОВ ЖЁСТКО УСТАНОВЛЕНЫ НА 14 ХРОМИРОВАННЫХ ШТЫРЯХ С ВТУЛКАМИ (0 ВИСЯЩИХ!);
- Длинный высокий потолок MPV с вырезом открытого люка, 3 плафонами освещения, 6 потолочными ручками,
  салонным зеркалом, козырьками и аккуратным задним багажным отсеком позади 3-го ряда!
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
    """
    Строит замкнутую скульптурную подушку/спинку кресла MPV с боковой поддержкой.
    В локальных координатах: width по X, length по Y, thickness по Z.
    При rotation=(-pi/2 + tilt, 0, 0) локальный +Y уходит вверх-назад (-Y), а +Z смотрит вперёд (+Y)!
    """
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
    """Сплошной формованный ковёр 7-местного салона MPV (+32 мм над BS.eval_floorpan_z) + 6 ковриков."""
    nx, ny = 24, 34
    grid = []
    for iy in range(ny):
        y = -2.14 + (1.20 - (-2.14)) * iy / (ny - 1)
        x_lim = BS.eval_x_sill(y) - 0.088
        row = []
        for ix in range(nx):
            x = -x_lim + 2.0 * x_lim * ix / (nx - 1)
            z = BS.eval_floorpan_z(x, y) + 0.032
            row.append(Vector((x, y, z)))
        grid.append(row)
    create_mesh_object("Interior_Floor_Carpet", build_grid_bmesh(grid),
                       mat_name="carpet_anthracite", col=col, parent=parent, smooth=True)

    # 6 формованных велюровых ковриков для всех 3 рядов MPV!
    for mtag, mx, my, mw, ml in [
        ("R1_L", -0.40,  0.76, 0.42, 0.48),
        ("R1_R",  0.40,  0.76, 0.42, 0.48),
        ("R2_L", -0.44, -0.18, 0.38, 0.38),
        ("R2_R",  0.44, -0.18, 0.38, 0.38),
        ("R3_L", -0.34, -1.04, 0.34, 0.32),
        ("R3_R",  0.34, -1.04, 0.34, 0.32),
    ]:
        z_m = BS.eval_floorpan_z(mx, my) + 0.042
        make_box(f"Floor_Mat_{mtag}", size=(mw, ml, 0.008),
                 location=(mx, my, z_m), bevel=0.003,
                 mat_name="seat_bolster_dark", col=col, parent=parent)


def _build_dashboard_console_steering(col, parent):
    """
    Глубокая однообъёмная торпедо VW Sharan I (7M, 1997), зелёная приборная панель
    (0..220 км/ч, VW SHARAN 7M / 1.9 TDI), VW Beta/Gamma + блок ручного кондиционера
    с 3 физическими крутилками, высокий рычаг 5-МКПП MPV и 4-спицевый руль VW!
    """
    # 1. Глубокая обтекаемая верхняя панель торпедо MPV (Y = 0.72..1.335 до самого лобового стекла!)
    nx, ny = 24, 14
    g_dash = []
    for iy in range(ny):
        ty = iy / (ny - 1)
        y = 1.335 - ty * (1.335 - 0.720)
        row = []
        for ix in range(nx):
            u = -1.0 + 2.0 * ix / (nx - 1)
            x = u * 0.750
            # Глубокий покатый козырёк MPV: плавно опускается от основания лобового (Z=1.015) к салону (Z=0.960)
            z = 1.015 - 0.052 * (ty ** 1.25) + 0.014 * (1.0 - u * u)
            if -0.60 < x < -0.14 and ty > 0.45:
                k_hood = math.sin(max(0.0, min(1.0, (x + 0.60) / 0.46)) * math.pi)
                z += 0.078 * (k_hood ** 0.80) * math.sin(min(1.0, (ty - 0.45) / 0.55) * math.pi * 0.65)
            row.append(Vector((x, y, z)))
        g_dash.append(row)
    dash_o = create_mesh_object("Dashboard_Upper_SoftPad",
                                build_grid_bmesh(g_dash, flange_depth=0.026, flange_dir=(0, 0, -1)),
                                mat_name="interior_dash_top", col=col, parent=parent,
                                smooth=True, edge_split_deg=50.0)
    add_subsurf(dash_o, 1, 1)

    # Верхние дефлекторы обдува лобового стекла + заподлицо утопленная крышка верхнего бардачка MPV!
    make_box("Dashboard_DefrostVent_Strip", size=(0.98, 0.055, 0.012),
             location=(0.0, 1.24, 1.006), bevel=0.003,
             mat_name="trim_black_matte", col=col, parent=parent)
    make_box("Dashboard_TopStorage_Lid", size=(0.34, 0.16, 0.012),
             location=(0.0, 1.03, 0.996), rotation=(-0.09, 0.0, 0.0), bevel=0.004,
             mat_name="interior_dash_top", col=col, parent=parent)

    # Левая и правая нижние части торпедо + бардачок + торцы + круглый переключатель света VW
    make_box("Dashboard_Lower_Left", size=(0.58, 0.36, 0.195),
             location=(-0.44, 0.945, 0.815), bevel=0.016,
             mat_name="interior_dash_top", col=col, parent=parent)
    make_box("Dashboard_Lower_Right", size=(0.58, 0.36, 0.215),
             location=( 0.44, 0.945, 0.845), bevel=0.016,
             mat_name="interior_dash_top", col=col, parent=parent)
    make_box("Dashboard_Glovebox_Door", size=(0.48, 0.038, 0.165),
             location=(0.44, 0.765, 0.790), rotation=(-0.15, 0.0, 0.0), bevel=0.008,
             mat_name="interior_grey_plastic", col=col, parent=parent)
    make_box("Dashboard_Glovebox_Handle", size=(0.078, 0.018, 0.022),
             location=(0.28, 0.745, 0.842), bevel=0.004,
             mat_name="trim_black_matte", col=col, parent=parent)
    for side, tag in [(-1, "L"), (1, "R")]:
        make_box(f"Dashboard_SideEndCap_{tag}", size=(0.022, 0.42, 0.235),
                 location=(side * 0.742, 0.95, 0.865), bevel=0.010,
                 mat_name="interior_dash_top", col=col, parent=parent)
        make_box(f"Dashboard_FuseCover_{tag}", size=(0.012, 0.22, 0.155),
                 location=(side * 0.750, 0.92, 0.850), bevel=0.006,
                 mat_name="trim_black_matte", col=col, parent=parent)
        make_box(f"Dashboard_SideVent_{tag}", size=(0.115, 0.030, 0.068),
                 location=(side * 0.640, 0.750, 0.915), bevel=0.005,
                 mat_name="trim_black_matte", col=col, parent=parent)

    make_box("Headlight_Switch_Bezel", size=(0.092, 0.026, 0.070),
             location=(-0.625, 0.755, 0.820), bevel=0.005,
             mat_name="trim_black_matte", col=col, parent=parent)
    make_cylinder("Headlight_Switch_RotaryKnob", radius=0.021, depth=0.025, segments=20,
                  axis="Y", location=(-0.630, 0.738, 0.820), bevel=0.003,
                  mat_name="trim_black_matte", col=col, parent=parent)

    # 2. ЗЕЛЁНАЯ ПРИБОРНАЯ ПАНЕЛЬ VW SHARAN I (7M, 1997 — 100% ВИДНА СКВОЗЬ 4-СПИЦЕВЫЙ РУЛЬ!)
    x_cl = -0.370
    make_box("GaugeCluster_RecessBack", size=(0.350, 0.064, 0.140),
             location=(x_cl, 0.790, 0.945), bevel=0.010,
             mat_name="trim_black_matte", col=col, parent=parent)
    for dx_s, stag in [(-0.170, "L"), (0.170, "R")]:
        make_box(f"GaugeCluster_SideHood_{stag}", size=(0.018, 0.105, 0.138),
                 location=(x_cl + dx_s, 0.735, 0.945), bevel=0.006,
                 mat_name="interior_dash_top", col=col, parent=parent)
    make_box("GaugeCluster_TopVisor", size=(0.365, 0.118, 0.024),
             location=(x_cl, 0.728, 1.018), rotation=(0.10, 0.0, 0.0), bevel=0.008,
             mat_name="interior_dash_top", col=col, parent=parent)
    gc_face = make_box("GaugeCluster_Face_SharanGreen", size=(0.320, 0.006, 0.118),
                       location=(x_cl, 0.748, 0.943), rotation=(-0.18, 0.0, 0.0),
                       mat_name="gauge_cluster", col=col, parent=parent)
    assign_planar_uv(gc_face.data, axis="Y", flip_x=False, flip_y=False)
    for dx_r, rr, dz_r, rtag in [
        (-0.092, 0.046, -0.002, "Tach"),
        ( 0.092, 0.046, -0.002, "Speedo"),
        (-0.025, 0.021,  0.029, "Temp"),
        ( 0.025, 0.021,  0.029, "Fuel"),
    ]:
        make_hollow_cylinder(f"GaugeCluster_BezelRing_{rtag}", r_outer=rr, r_inner=rr - 0.004,
                             depth=0.016, segments=28, axis="Y",
                             location=(x_cl + dx_r, 0.739, 0.943 + dz_r), rotation=(-0.18, 0.0, 0.0),
                             mat_name="trim_black_matte", col=col, parent=parent)

    # 3. ЦЕНТРАЛЬНАЯ КОНСОЛЬ VW SHARAN 7M (дефлекторы + аварийка + VW Beta/Gamma + 3 КРУТИЛКИ РУЧНОГО A/C!)
    make_box("CenterConsole_MainFrame", size=(0.268, 0.088, 0.420),
             location=(0.0, 0.768, 0.785), rotation=(-0.16, 0.0, 0.0), bevel=0.012,
             mat_name="interior_dash_top", col=col, parent=parent)
    for dx_v, vtag in [(-0.062, "L"), (0.062, "R")]:
        make_box(f"Center_AirVent_{vtag}", size=(0.106, 0.030, 0.066),
                 location=(dx_v, 0.742, 0.935), rotation=(-0.16, 0.0, 0.0), bevel=0.004,
                 mat_name="trim_black_matte", col=col, parent=parent)
    make_box("Center_ButtonRow_Strip", size=(0.215, 0.024, 0.030),
             location=(0.0, 0.732, 0.875), rotation=(-0.16, 0.0, 0.0), bevel=0.003,
             mat_name="trim_black_matte", col=col, parent=parent)
    make_box("Hazard_Button_Red", size=(0.034, 0.018, 0.024),
             location=(0.0, 0.722, 0.875), rotation=(-0.16, 0.0, 0.0), bevel=0.002,
             mat_name="door_warning_red", col=col, parent=parent)
    # Магнитола VW Beta/Gamma IV (зелёная подсветка!)
    rad = make_box("Radio_VW_BetaGamma", size=(0.205, 0.024, 0.072),
                   location=(0.0, 0.722, 0.812), rotation=(-0.16, 0.0, 0.0), bevel=0.003,
                   mat_name="gamma_radio", col=col, parent=parent)
    assign_planar_uv(rad.data, axis="Y", flip_x=False, flip_y=False)
    # Блок ручного кондиционера VW Sharan I (текстура + 3 настоящие 3D-ручки-крутилки!)
    ac_u = make_box("Manual_AC_Panel_Sharan", size=(0.205, 0.026, 0.074),
                    location=(0.0, 0.708, 0.724), rotation=(-0.16, 0.0, 0.0), bevel=0.003,
                    mat_name="manual_ac_panel", col=col, parent=parent)
    assign_planar_uv(ac_u.data, axis="Y", flip_x=False, flip_y=False)
    for dx_k, ktag in [(-0.062, "Temp"), (0.0, "Fan"), (0.062, "Mode")]:
        make_cylinder(f"Manual_AC_Dial_{ktag}", radius=0.017, depth=0.020, segments=20,
                      axis="Y", location=(dx_k, 0.692, 0.724), rotation=(-0.16, 0.0, 0.0),
                      bevel=0.003, mat_name="trim_black_matte", col=col, parent=parent)
        make_box(f"Manual_AC_DialGrip_{ktag}", size=(0.007, 0.012, 0.028),
                 location=(dx_k, 0.682, 0.724), rotation=(-0.16, 0.0, 0.0),
                 bevel=0.002, mat_name="interior_grey_plastic", col=col, parent=parent)
    # Нижняя ниша-подстаканник и пепельница под блоком A/C
    make_box("CenterConsole_LowerCubby", size=(0.205, 0.036, 0.088),
             location=(0.0, 0.700, 0.630), rotation=(-0.16, 0.0, 0.0), bevel=0.005,
             mat_name="trim_black_matte", col=col, parent=parent)

    # 4. НАПОЛЬНАЯ ЦЕНТРАЛЬНАЯ КОНСОЛЬ MPV + ВЫСОКИЙ РЫЧАГ 5-МКПП + РУЧНИК!
    g_tun = []
    for iy in range(10):
        y = 0.78 - iy * (0.78 - (-0.02)) / 9.0
        z_fl = BS.eval_floorpan_z(0.115, y) + 0.036
        z_top = 0.455 if y > 0.38 else 0.405
        g_tun.append([
            Vector((-0.118, y, z_fl)),
            Vector((-0.105, y, z_top)),
            Vector(( 0.105, y, z_top)),
            Vector(( 0.118, y, z_fl)),
        ])
    create_mesh_object("CenterConsole_Tunnel_Housing", build_grid_bmesh(g_tun, closed_v=False),
                       mat_name="interior_grey_plastic", col=col, parent=parent,
                       smooth=True, edge_split_deg=42.0)

    # Высокий рычаг 5-ступенчатой МКПП Sharan 7M (удобная MPV-высота!)
    make_box("Shifter_Bezel_Sharan", size=(0.130, 0.150, 0.012),
             location=(0.0, 0.520, 0.460), bevel=0.004,
             mat_name="trim_black_matte", col=col, parent=parent)
    g_boot = []
    for (zb, rx_b, ry_b) in [
        (0.460, 0.056, 0.064), (0.505, 0.044, 0.050),
        (0.550, 0.034, 0.038), (0.595, 0.022, 0.024), (0.640, 0.013, 0.014),
    ]:
        g_boot.append([Vector((rx_b * math.cos(2.0 * math.pi * k / 20),
                               0.520 + ry_b * math.sin(2.0 * math.pi * k / 20), zb)) for k in range(20)])
    create_mesh_object("Shifter_Leather_Boot", build_grid_bmesh(g_boot, closed_v=True),
                       mat_name="black_leather", col=col, parent=parent, smooth=True)
    make_cylinder("Shifter_Stalk_Steel", radius=0.0085, depth=0.075, segments=12,
                  axis="Z", location=(0.0, 0.520, 0.670),
                  mat_name="chrome", col=col, parent=parent)
    make_cylinder("Shifter_Knob_5Speed", radius=0.024, depth=0.048, segments=22,
                  axis="Z", location=(0.0, 0.520, 0.715), bevel=0.016,
                  mat_name="black_leather", col=col, parent=parent)
    make_cylinder("Shifter_Knob_Cap", radius=0.016, depth=0.006, segments=18,
                  axis="Z", location=(0.0, 0.520, 0.738),
                  mat_name="chrome", col=col, parent=parent)

    make_tube_along_points("Handbrake_Lever_Leather",
                           [(-0.045, 0.14, 0.415), (-0.045, 0.30, 0.485)],
                           radius=0.016, segments=12, samples=6,
                           mat_name="black_leather", col=col, parent=parent)
    make_cylinder("Handbrake_ReleaseButton", radius=0.008, depth=0.016, segments=12,
                  axis="Y", location=(-0.045, 0.310, 0.488),
                  mat_name="chrome", col=col, parent=parent)

    # 5. РУЛЕВАЯ КОЛОНКА + КЛАССИЧЕСКИЙ 4-СПИЦЕВЫЙ РУЛЬ VW (1995–1999 SHARAN I) + 3 ПЕДАЛИ!
    col_tilt = math.radians(-26.0)  # более вертикальная автобусно-MPV посадка Sharan!
    make_box("SteeringColumn_Shroud", size=(0.108, 0.225, 0.098),
             location=(x_cl, 0.680, 0.878), rotation=(col_tilt, 0.0, 0.0), bevel=0.014,
             mat_name="trim_black_matte", col=col, parent=parent)
    for side_s, stag in [(-1, "TurnSignal"), (1, "Wipers")]:
        make_tube_along_points(f"SteeringStalk_{stag}",
                               [(x_cl + side_s * 0.050, 0.635, 0.902),
                                (x_cl + side_s * 0.148, 0.628, 0.924)],
                               radius=0.007, segments=8, samples=5,
                               mat_name="trim_black_matte", col=col, parent=parent)

    sw_piv = make_empty("SteeringWheel_Pivot", location=(x_cl, 0.555, 0.935),
                        rotation=(col_tilt, 0.0, 0.0), col=col, parent=parent, size=0.025)
    n_rim = 36
    rim_pts = [Vector((0.190 * math.cos(2.0 * math.pi * k / n_rim), 0.0, 0.190 * math.sin(2.0 * math.pi * k / n_rim)))
               for k in range(n_rim)]
    make_tube_along_points("SteeringWheel_Rim_Leather", rim_pts, radius=0.017, segments=12,
                           samples=n_rim, closed=True, mat_name="black_leather", col=col, parent=sw_piv)
    # 4 классические спицы VW 1995–1999 (9:30, 2:30, 7:30, 4:30) + широкая подушка Airbag + 3D VW!
    for sp_tag, p_end in [
        ("UL", (-0.180, 0.0,  0.032)), ("UR", ( 0.180, 0.0,  0.032)),
        ("LL", (-0.118, 0.0, -0.144)), ("LR", ( 0.118, 0.0, -0.144)),
    ]:
        make_tube_along_points(f"SteeringWheel_Spoke_{sp_tag}",
                               [(0.0, 0.022, -0.006), p_end],
                               radius=0.016, segments=10, samples=5,
                               mat_name="black_leather", col=col, parent=sw_piv)
    make_box("SteeringWheel_Airbag_Hub", size=(0.155, 0.056, 0.116),
             location=(0.0, 0.014, 0.002), bevel=0.026, bevel_segs=3,
             mat_name="interior_dash_top", col=col, parent=sw_piv)
    make_hollow_cylinder("SteeringWheel_VW_Ring", r_outer=0.026, r_inner=0.022, depth=0.006,
                         segments=24, axis="Y", location=(0.0, -0.016, 0.0),
                         mat_name="chrome", col=col, parent=sw_piv)
    for (p1, p2) in [
        ((-0.013, 0.016), (-0.005, -0.016)), ((-0.005, -0.016), (0.000, -0.001)),
        ((0.000, -0.001), (0.005, -0.016)),  ((0.005, -0.016), (0.013, 0.016)),
        ((-0.008, 0.018), (0.000, 0.003)),   ((0.000, 0.003), (0.008, 0.018)),
    ]:
        make_tube_along_points("SteeringWheel_VW_Stroke",
                               [Vector((p1[0], -0.018, p1[1])), Vector((p2[0], -0.018, p2[1]))],
                               radius=0.0018, segments=6, samples=3,
                               mat_name="chrome", col=col, parent=sw_piv)

    # Педальный узел (3 педали + площадка отдыха левой ноги у моторного щита Y=1.20!)
    for ptag, px, py, pz, pw, ph in [
        ("Clutch", -0.495, 1.005, 0.425, 0.054, 0.070),
        ("Brake",  -0.395, 1.005, 0.425, 0.060, 0.070),
        ("Gas",    -0.290, 1.030, 0.405, 0.046, 0.120),
    ]:
        make_box(f"Pedal_Pad_{ptag}", size=(pw, 0.014, ph),
                 location=(px, py, pz), rotation=(0.35, 0.0, 0.0), bevel=0.003,
                 mat_name="rubber_black", col=col, parent=parent)
        make_tube_along_points(f"Pedal_Arm_{ptag}",
                               [(px, py + 0.008, pz + 0.010), (px, 1.095, 0.720)],
                               radius=0.006, segments=8, samples=5,
                               mat_name="forged_steel", col=col, parent=parent)
    make_box("Driver_DeadPedal_Footrest", size=(0.084, 0.022, 0.215),
             location=(-0.620, 1.060, 0.435), rotation=(0.55, 0.0, 0.0), bevel=0.005,
             mat_name="trim_black_matte", col=col, parent=parent)

    return sw_piv


def _build_single_mpv_seat(prefix, sx, sy, z_cush, w_cush, l_cush, h_back, tilt_back,
                           col, parent, inner_armrest_side=0):
    """
    Универсальный строитель одного полноценного индивидуального кресла VW Sharan I (7M):
    - стальные салазки / напольные защёлки MPV, плотно сидящие на ковре (0 висящих!);
    - скульптурная подушка с тканевой центральной вставкой;
    - шарниры наклона + опциональный откидной подлокотник (для 1-го ряда!);
    - скульптурная спинка с тканевой вставкой;
    - ПОДГОЛОВНИК НА 2 ХРОМИРОВАННЫХ ШТЫРЯХ С ПЛАСТИКОВЫМИ ВТУЛКАМИ (0 ВИСЯЩИХ!).
    """
    # 1. Стальные напольные салазки + стойки основания (строго от ковра до подушки!)
    dx_leg = w_cush * 0.34
    for sgn_l, ltag in [(-1, "L"), (1, "R")]:
        lx = sx + sgn_l * dx_leg
        z_fl = BS.eval_floorpan_z(lx, sy) + 0.032
        h_riser = max(0.065, (z_cush - 0.035) - z_fl)
        make_box(f"{prefix}_FloorRail_{ltag}", size=(0.034, l_cush * 0.88, 0.026),
                 location=(lx, sy, z_fl + 0.011), bevel=0.004,
                 mat_name="chassis_black", col=col, parent=parent)
        make_box(f"{prefix}_Riser_{ltag}", size=(0.030, l_cush * 0.68, h_riser),
                 location=(lx, sy, z_fl + h_riser * 0.5 + 0.014), bevel=0.004,
                 mat_name="chassis_black", col=col, parent=parent)

    # 2. Скульптурная подушка сиденья + тканевая вставка
    _make_closed_sculpted_cushion(
        f"{prefix}_Cushion", width=w_cush, length=l_cush, thickness=0.118, bolster_h=0.032,
        mat_name="seat_bolster_dark", col=col, parent=parent,
        location=(sx, sy + 0.030, z_cush), rotation=(-0.05, 0.0, 0.0)
    )
    make_box(f"{prefix}_CushionFabric", size=(w_cush * 0.58, l_cush * 0.84, 0.016),
             location=(sx, sy + 0.030, z_cush + 0.058), rotation=(-0.05, 0.0, 0.0), bevel=0.006,
             mat_name="seat_center_fabric", col=col, parent=parent)

    # Шарниры спинки
    for sgn_h, htag in [(-1, "L"), (1, "R")]:
        make_box(f"{prefix}_ReclineHinge_{htag}", size=(0.024, 0.078, 0.115),
                 location=(sx + sgn_h * (w_cush * 0.47), sy - l_cush * 0.36, z_cush + 0.052), bevel=0.006,
                 mat_name="trim_black_matte", col=col, parent=parent)

    # 3. Спинка кресла (откинута НАЗАД на tilt_back!)
    w_back = w_cush - 0.016
    y_bk = sy - l_cush * 0.46
    z_bk = z_cush + h_back * 0.54
    _make_closed_sculpted_cushion(
        f"{prefix}_Backrest", width=w_back, length=h_back, thickness=0.110, bolster_h=0.034,
        mat_name="seat_bolster_dark", col=col, parent=parent,
        location=(sx, y_bk, z_bk), rotation=(-math.pi * 0.5 + tilt_back, 0.0, 0.0)
    )
    make_box(f"{prefix}_BackFabric", size=(w_back * 0.56, 0.016, h_back * 0.78),
             location=(sx, y_bk + 0.053, z_bk), rotation=(tilt_back, 0.0, 0.0), bevel=0.006,
             mat_name="seat_center_fabric", col=col, parent=parent)

    # Откидной внутренний подлокотник капитанских кресел 1-го ряда Sharan MPV!
    if inner_armrest_side != 0:
        x_arm = sx + inner_armrest_side * (w_back * 0.5 + 0.032)
        make_cylinder(f"{prefix}_ArmrestPivot", radius=0.020, depth=0.052, segments=14,
                      axis="X", location=(sx + inner_armrest_side * (w_back * 0.48), y_bk + 0.02, z_bk - 0.10),
                      mat_name="trim_black_matte", col=col, parent=parent)
        make_box(f"{prefix}_CaptainArmrest", size=(0.056, 0.285, 0.058),
                 location=(x_arm, y_bk + 0.145, z_bk - 0.095), bevel=0.018,
                 mat_name="seat_bolster_dark", col=col, parent=parent)

    # 4. ПОДГОЛОВНИК НА 2 ХРОМИРОВАННЫХ ШТЫРЯХ С ВТУЛКАМИ (ЖЁСТКО ВСТАВЛЕН В СПИНКУ — 0 ВИСЯЩИХ!)
    dy_u, dz_u = -math.sin(tilt_back), math.cos(tilt_back)
    p_top_bk = Vector((sx, y_bk + (h_back * 0.48) * dy_u, z_bk + (h_back * 0.48) * dz_u))
    for dx_p, ptag in [(-0.064, "L"), (0.064, "R")]:
        make_cylinder(f"{prefix}_HeadrestGrommet_{ptag}", radius=0.013, depth=0.018,
                      segments=12, axis="Z", location=p_top_bk + Vector((dx_p, 0.0, 0.0)),
                      rotation=(tilt_back, 0.0, 0.0), mat_name="trim_black_matte", col=col, parent=parent)
        make_cylinder(f"{prefix}_HeadrestPost_{ptag}", radius=0.006, depth=0.175,
                      segments=10, axis="Z",
                      location=p_top_bk + Vector((dx_p, 0.030 * dy_u, 0.030 * dz_u)),
                      rotation=(tilt_back, 0.0, 0.0), mat_name="chrome", col=col, parent=parent)
    p_hr = p_top_bk + Vector((0.0, 0.102 * dy_u, 0.102 * dz_u))
    _make_closed_sculpted_cushion(
        f"{prefix}_Headrest", width=min(0.245, w_back * 0.56), length=0.175, thickness=0.092, bolster_h=0.006,
        mat_name="seat_bolster_dark", col=col, parent=parent,
        location=p_hr, rotation=(-math.pi * 0.5 + tilt_back - 0.12, 0.0, 0.0)
    )


def _build_3row_7seats_mpv(col, parent):
    """
    Аутентичная 3-рядная 7-местная компоновка VW Sharan I (7M): 2 + 3 + 2 = 7 индивидуальных кресел MPV!
    Все 7 кресел с 7 подголовниками на 14 хромированных штырях, ремни безопасности на стойках B/C/D!
    """
    # --- РЯД 1: 2 ПЕРЕДНИХ КАПИТАНСКИХ КРЕСЛА (водитель -0.415, пассажир +0.415, Y = +0.260) ---
    _build_single_mpv_seat("Seat_Row1_L", -0.415, 0.260, z_cush=0.505, w_cush=0.505, l_cush=0.485,
                           h_back=0.610, tilt_back=0.19, col=col, parent=parent, inner_armrest_side=1)
    _build_single_mpv_seat("Seat_Row1_R",  0.415, 0.260, z_cush=0.505, w_cush=0.505, l_cush=0.485,
                           h_back=0.610, tilt_back=0.19, col=col, parent=parent, inner_armrest_side=-1)

    # --- РЯД 2: 3 ОТДЕЛЬНЫХ ИНДИВИДУАЛЬНЫХ КРЕСЛА MPV (X = -0.460, 0.000, +0.460, Y = -0.560) ---
    for rtag, rx in [("L", -0.460), ("C", 0.000), ("R", 0.460)]:
        _build_single_mpv_seat(f"Seat_Row2_{rtag}", rx, -0.560, z_cush=0.515, w_cush=0.415, l_cush=0.455,
                               h_back=0.575, tilt_back=0.21, col=col, parent=parent)

    # --- РЯД 3: 2 ОТДЕЛЬНЫХ ЗАДНИХ КРЕСЛА MPV (X = -0.345, +0.345, Y = -1.420, между арками!) ---
    for rtag, rx in [("L", -0.345), ("R", 0.345)]:
        _build_single_mpv_seat(f"Seat_Row3_{rtag}", rx, -1.420, z_cush=0.575, w_cush=0.435, l_cush=0.435,
                               h_back=0.550, tilt_back=0.21, col=col, parent=parent)

    # Ремни безопасности (на стойках B и C) + замки на сиденьях
    for side, tag in [(-1, "L"), (1, "R")]:
        make_tube_along_points(f"Seatbelt_Row1_{tag}",
                               [(side * 0.695, S.Y_B_PILLAR - 0.01, 1.36),
                                (side * 0.720, S.Y_B_PILLAR - 0.01, 0.46)],
                               radius=0.008, segments=6, samples=6,
                               mat_name="seatbelt_black", col=col, parent=parent)
        make_tube_along_points(f"Seatbelt_Row2_{tag}",
                               [(side * 0.695, -1.07, 1.36),
                                (side * 0.720, -1.07, 0.50)],
                               radius=0.008, segments=6, samples=6,
                               mat_name="seatbelt_black", col=col, parent=parent)
        make_box(f"Seatbelt_Buckle_Row1_{tag}", size=(0.026, 0.046, 0.082),
                 location=(side * 0.172, 0.165, 0.515), bevel=0.004,
                 mat_name="trim_black_matte", col=col, parent=parent)


def _build_headliner_and_mpv_cargo(col, parent):
    """
    Высокий длинный потолок MPV до 5-й двери (Y=+0.45..-2.04) с открытым люком, 3 плафонами,
    6 потолочными ручками, боковыми панелями багажного/3-го ряда и компактным багажником за 3-м рядом!
    """
    def make_hl_patch(name, x0, x1, y0, y1, nx=10, ny=8):
        g = []
        for iy in range(ny):
            y = y0 + (y1 - y0) * iy / (ny - 1)
            xr, _, _ = BS.eval_greenhouse_rail(y)
            xr_in = xr - 0.068
            row = []
            for ix in range(nx):
                u = ix / (nx - 1)
                xa = math.copysign(xr_in, x0) if abs(x0) > 0.48 else x0
                xb = math.copysign(xr_in, x1) if abs(x1) > 0.48 else x1
                x = xa + (xb - xa) * u
                row.append(Vector((x, y, BS.eval_roof_z(x, y) - 0.034)))
            g.append(row)
        o = create_mesh_object(name, build_grid_bmesh(g), mat_name="headliner_grey",
                               col=col, parent=parent, smooth=True)
        add_solidify(o, thickness=0.008, offset=-1.0)
        return o

    make_hl_patch("Headliner_Front",  -0.58,  0.58,  0.242,  0.455, nx=16, ny=5)
    make_hl_patch("Headliner_Rear",   -0.58,  0.58, -2.035, -0.182, nx=16, ny=18)
    make_hl_patch("Headliner_Side_L", -0.58, -0.362, -0.180, 0.240, nx=5, ny=10)
    make_hl_patch("Headliner_Side_R",  0.362,  0.58, -0.180, 0.240, nx=5, ny=10)

    # Салонное зеркало заднего вида, козырьки, 6 потолочных ручек (все 3 ряда!), 3 плафона!
    make_tube_along_points("Rearview_Mirror_Stalk",
                           [(0.0, 0.455, 1.675), (0.0, 0.515, 1.545)],
                           radius=0.0075, segments=8, samples=4, mat_name="trim_black_matte", col=col, parent=parent)
    make_box("Rearview_Mirror_Housing", size=(0.225, 0.028, 0.058),
             location=(0.0, 0.525, 1.545), bevel=0.008, mat_name="trim_black_matte", col=col, parent=parent)
    make_box("Rearview_Mirror_Glass", size=(0.210, 0.005, 0.046),
             location=(0.0, 0.509, 1.545), mat_name="mirror_chrome", col=col, parent=parent)
    for side, tag in [(-1, "L"), (1, "R")]:
        make_box(f"SunVisor_{tag}", size=(0.36, 0.145, 0.016),
                 location=(side * 0.32, 0.395, 1.665), rotation=(0.14, 0.0, 0.0), bevel=0.006,
                 mat_name="headliner_grey", col=col, parent=parent)
        for yr_g, gtag in [(0.16, "Row1"), (-0.62, "Row2"), (-1.45, "Row3")]:
            make_box(f"Roof_GrabHandle_{gtag}_{tag}", size=(0.022, 0.155, 0.026),
                     location=(side * 0.545, yr_g, 1.690), bevel=0.006,
                     mat_name="headliner_grey", col=col, parent=parent)
    for yd, dtag in [(0.34, "Front"), (-0.56, "Mid"), (-1.62, "Rear")]:
        make_box(f"Interior_DomeLight_{dtag}", size=(0.140, 0.075, 0.014),
                 location=(0.0, yd, BS.eval_roof_z(0.0, yd) - 0.038), bevel=0.004,
                 mat_name="interior_light_grey", col=col, parent=parent)

    # Боковые панели 3-го ряда и компактный багажник за 3-м рядом MPV (Y = -1.78..-2.18)
    make_box("Trunk_MPV_RearDeck", size=(1.14, 0.44, 0.020),
             location=(0.0, -1.96, 0.430), bevel=0.005,
             mat_name="trunk_carpet", col=col, parent=parent)
    for tx, ty, ttag in [(-0.48, -1.80, "FL"), (0.48, -1.80, "FR"), (-0.48, -2.12, "RL"), (0.48, -2.12, "RR")]:
        make_box(f"Trunk_TieDownLoop_{ttag}", size=(0.028, 0.042, 0.014),
                 location=(tx, ty, 0.445), bevel=0.003, mat_name="chrome", col=col, parent=parent)

    for side, tag in [(-1, "L"), (1, "R")]:
        # Высокие формованные боковины 3-го ряда с подлокотниками и нишами!
        make_box(f"Cargo_SideTrim_Panel_{tag}", size=(0.100, 1.04, 0.580),
                 location=(side * 0.680, -1.58, 0.720), bevel=0.018,
                 mat_name="interior_grey_plastic", col=col, parent=parent)
        make_box(f"Cargo_WheelArch_Cover_{tag}", size=(0.145, 0.52, 0.260),
                 location=(side * 0.635, -1.43, 0.545), bevel=0.036,
                 mat_name="trunk_carpet", col=col, parent=parent)
        make_box(f"Cargo_Row3_Armrest_{tag}", size=(0.075, 0.52, 0.045),
                 location=(side * 0.625, -1.45, 0.805), bevel=0.012,
                 mat_name="interior_dash_top", col=col, parent=parent)
        make_box(f"Cargo_SideStorage_Door_{tag}", size=(0.022, 0.28, 0.220),
                 location=(side * 0.626, -1.88, 0.680), bevel=0.006,
                 mat_name="trim_black_matte", col=col, parent=parent)
    make_cylinder("Cargo_12V_PowerSocket", radius=0.015, depth=0.024, segments=16,
                  axis="X", location=(0.625, -1.98, 0.840),
                  mat_name="trim_black_matte", col=col, parent=parent)


def build_interior(root_parent):
    """Собирает весь 3-рядный 7-местный салон VW Sharan I (7M) и возвращает пивот руля."""
    col = get_or_create_collection("10_Interior_Cabin_7Seat")
    _build_floor_carpet_and_mats(col, root_parent)
    sw_piv = _build_dashboard_console_steering(col, root_parent)
    _build_3row_7seats_mpv(col, root_parent)
    _build_headliner_and_mpv_cargo(col, root_parent)
    return sw_piv
