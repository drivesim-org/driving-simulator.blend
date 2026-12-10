# -*- coding: utf-8 -*-
"""
Высокодетализированный салон и багажник универсала VW Golf IV (1J5) Variant (1999):
- Ковёр пола строго по BS.eval_floorpan_z + 32 мм (0 оверлапов с днищем!) + 4 коврика;
- Аутентичная торпедо Golf IV 1999 с ровными боковыми торцами (крышки предохранителей),
  культовая синяя приборная панель с 2 крупными и 2 малыми колодцами (golf4_gauge_cluster.png),
  отделка Net Optik, выдвижной подстаканник, магнитола VW Gamma + CD, климат-контроль Climatronic,
  П-образный тоннель центральной консоли (открыт снизу — 0 оверлапа с полом!), 5-МКПП рычаг, ручник, подлокотник;
- 3-спицевый кожаный руль Golf IV с 3D-эмблемой VW, рулевая колонка с подрулевыми и замком зажигания, 3 педали;
- Эргономичные передние кресла и задний диван 60/40 с вырезом под тоннель:
  * спинки откинуты НАЗАД (-Y, rotation=(-pi/2 + 0.22, 0, 0)),
  * ВСЕ 5 ПОДГОЛОВНИКОВ ЖЁСТКО УСТАНОВЛЕНЫ НА 10 ХРОМИРОВАННЫХ ШТЫРЯХ С ВТУЛКАМИ (0 висящих!);
- Потолок универсала до 5-й двери с вырезом под открытый люк, козырьки, салонное зеркало, плафоны, ремни безопасности;
- Просторный багажник универсала 1J5: ровный откидной фальшпол, высокие боковые стенки с лючками и петлями,
  выдвижная кассета-шторка багажника и органайзер с домкратом вокруг 16" запаски Montreal!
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
                                  nx=14, ny=12, nz=5, tunnel_cut_world_y=None):
    """
    Строит замкнутую мягкую подушку/спинку кресла Golf IV с выраженной боковой поддержкой.
    В локальных координатах: width по X, length по Y, thickness по Z (верх в +Z, лицевая сторона в +Z).
    При повороте спинки rotation=(-pi/2 + tilt, 0, 0) локальный +Y уходит ВВЕРХ и НАЗАД (-Y),
    а локальный +Z (боковые валики!) смотрит ВПЕРЁД (+Y) в салон!
    """
    bm = bmesh.new()
    # Строим верхнюю и нижнюю поверхности и соединяем по периметру (замкнутый гладкий объём!)
    top_g, bot_g = [], []
    for iy in range(ny):
        v = -1.0 + 2.0 * iy / (ny - 1)
        y = v * length * 0.5
        rt, rb = [], []
        for ix in range(nx):
            u = -1.0 + 2.0 * ix / (nx - 1)
            x = u * width * 0.5
            # Скругление углов в плане
            edge_k = max(0.0, 1.0 - (u ** 4) * 0.55) * max(0.0, 1.0 - (v ** 4) * 0.55)
            # Боковая поддержка (подъём краёв по |u| > 0.45)
            bolst = bolster_h * (max(0.0, (abs(u) - 0.35) / 0.65) ** 1.6) * (1.0 - 0.45 * (v ** 2))
            z_top = thickness * 0.5 * (0.45 + 0.55 * edge_k) + bolst
            z_bot = -thickness * 0.5 * (0.45 + 0.55 * edge_k)
            if tunnel_cut_world_y is not None:
                # Подрезка нижней грани заднего дивана строго над центральным тоннелем (0 оверлапа с ковром!)
                wy = tunnel_cut_world_y + y
                z_floor_clear = BS.eval_floorpan_z(x, wy) + 0.044 - location[2]
                z_bot = max(z_bot, min(z_top - 0.035, z_floor_clear))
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
    """Единый формованный ковёр пола строго на +32 мм выше BS.eval_floorpan_z (0 пересечений!) + 4 коврика."""
    nx, ny = 22, 24
    grid = []
    for iy in range(ny):
        y = -0.92 + (0.85 - (-0.92)) * iy / (ny - 1)
        x_lim = BS.eval_x_sill(y) - 0.088
        row = []
        for ix in range(nx):
            x = -x_lim + 2.0 * x_lim * ix / (nx - 1)
            z = BS.eval_floorpan_z(x, y) + 0.032
            row.append(Vector((x, y, z)))
        grid.append(row)
    create_mesh_object("Interior_Floor_Carpet", build_grid_bmesh(grid),
                       mat_name="carpet_anthracite", col=col, parent=parent, smooth=True)

    # 4 формованных велюровых коврика в ногах водителя и пассажиров
    for mtag, mx, my, mw, ml in [
        ("FL", -0.37, 0.44, 0.40, 0.50),
        ("FR",  0.37, 0.44, 0.40, 0.50),
        ("RL", -0.37, -0.36, 0.38, 0.38),
        ("RR",  0.37, -0.36, 0.38, 0.38),
    ]:
        z_m = BS.eval_floorpan_z(mx, my) + 0.042
        make_box(f"Floor_Mat_{mtag}", size=(mw, ml, 0.008),
                 location=(mx, my, z_m), bevel=0.003,
                 mat_name="seat_bolster_dark", col=col, parent=parent)


def _build_dashboard_console_steering(col, parent):
    """
    Торпедо VW Golf IV (1J, 1999), культовая синяя приборная панель, центральная консоль Net Optik
    с VW Gamma + Climatronic, П-образный тоннель, 3-спицевый руль Golf IV и педальный узел!
    """
    # 1. Главный скульптурный корпус торпедо (Y = 0.50..0.875 — строго позади приборки и центральной консоли!)
    nx, ny = 22, 10
    g_dash = []
    for iy in range(ny):
        ty = iy / (ny - 1)
        y = 0.872 - ty * (0.872 - 0.500)
        row = []
        for ix in range(nx):
            u = -1.0 + 2.0 * ix / (nx - 1)
            x = u * 0.695
            z = 0.865 - 0.032 * (ty ** 1.35) + 0.012 * (1.0 - u * u)
            if -0.56 < x < -0.12 and ty > 0.20:
                k_hood = math.sin(max(0.0, min(1.0, (x + 0.56) / 0.44)) * math.pi)
                z += 0.068 * (k_hood ** 0.80) * math.sin(min(1.0, (ty - 0.20) / 0.80) * math.pi * 0.65)
            row.append(Vector((x, y, z)))
        g_dash.append(row)
    dash_o = create_mesh_object("Dashboard_Upper_SoftPad",
                                build_grid_bmesh(g_dash, flange_depth=0.022, flange_dir=(0, 0, -1)),
                                mat_name="interior_dash_top", col=col, parent=parent,
                                smooth=True, edge_split_deg=50.0)
    add_subsurf(dash_o, 1, 1)

    # Левая и правая нижние панели торпедо (строго ПОЗАДИ приборной панели и центральной консоли!)
    make_box("Dashboard_Lower_Left", size=(0.56, 0.30, 0.175),
             location=(-0.41, 0.675, 0.670), bevel=0.016,
             mat_name="interior_dash_top", col=col, parent=parent)
    make_box("Dashboard_Lower_Right", size=(0.56, 0.30, 0.195),
             location=(0.41, 0.675, 0.720), bevel=0.016,
             mat_name="interior_dash_top", col=col, parent=parent)
    make_box("Dashboard_Glovebox_Door", size=(0.45, 0.036, 0.155),
             location=(0.40, 0.525, 0.655), rotation=(-0.15, 0.0, 0.0), bevel=0.008,
             mat_name="interior_grey_plastic", col=col, parent=parent)
    make_box("Dashboard_Glovebox_Handle", size=(0.075, 0.018, 0.022),
             location=(0.25, 0.506, 0.706), bevel=0.004,
             mat_name="trim_black_matte", col=col, parent=parent)
    for side, tag in [(-1, "L"), (1, "R")]:
        make_box(f"Dashboard_SideEndCap_{tag}", size=(0.020, 0.34, 0.215),
                 location=(side * 0.692, 0.68, 0.735), bevel=0.010,
                 mat_name="interior_dash_top", col=col, parent=parent)
        make_box(f"Dashboard_FuseCover_{tag}", size=(0.012, 0.20, 0.145),
                 location=(side * 0.700, 0.65, 0.720), bevel=0.006,
                 mat_name="trim_black_matte", col=col, parent=parent)
        make_box(f"Dashboard_SideVent_{tag}", size=(0.110, 0.028, 0.062),
                 location=(side * 0.595, 0.505, 0.790), bevel=0.005,
                 mat_name="trim_black_matte", col=col, parent=parent)

    # Круглый фирменный переключатель света VW слева от руля!
    make_box("Headlight_Switch_Bezel", size=(0.088, 0.024, 0.068),
             location=(-0.580, 0.515, 0.695), bevel=0.005,
             mat_name="trim_black_matte", col=col, parent=parent)
    make_cylinder("Headlight_Switch_RotaryKnob", radius=0.020, depth=0.024, segments=20,
                  axis="Y", location=(-0.585, 0.498, 0.695), bevel=0.003,
                  mat_name="trim_black_matte", col=col, parent=parent)

    # 2. КУЛЬТОВАЯ СИНЯЯ ПРИБОРНАЯ ПАНЕЛЬ VW GOLF IV 1999 (100% ВИДНА СКВОЗЬ РУЛЬ, БЕЗ ПЕРЕКРЫТИЯ!)
    x_cl = -0.340
    # Козырёк и глубокая рамка приборной панели
    make_box("GaugeCluster_RecessBack", size=(0.335, 0.060, 0.135),
             location=(x_cl, 0.538, 0.808), bevel=0.010,
             mat_name="trim_black_matte", col=col, parent=parent)
    for dx_s, stag in [(-0.162, "L"), (0.162, "R")]:
        make_box(f"GaugeCluster_SideHood_{stag}", size=(0.018, 0.095, 0.132),
                 location=(x_cl + dx_s, 0.485, 0.808), bevel=0.006,
                 mat_name="interior_dash_top", col=col, parent=parent)
    make_box("GaugeCluster_TopVisor", size=(0.348, 0.108, 0.022),
             location=(x_cl, 0.478, 0.878), rotation=(0.10, 0.0, 0.0), bevel=0.008,
             mat_name="interior_dash_top", col=col, parent=parent)
    gc_face = make_box("GaugeCluster_Face_Golf4Blue", size=(0.305, 0.006, 0.114),
                       location=(x_cl, 0.496, 0.806), rotation=(-0.18, 0.0, 0.0),
                       mat_name="gauge_cluster", col=col, parent=parent)
    assign_planar_uv(gc_face.data, axis="Y", flip_x=False, flip_y=False)
    # Два крупных хромированных колодца тахометра/спидометра + 2 малых (топливо/температура)!
    for dx_r, rr, dz_r, rtag in [
        (-0.088, 0.044, -0.002, "Tach"),
        ( 0.088, 0.044, -0.002, "Speedo"),
        (-0.024, 0.020,  0.028, "Temp"),
        ( 0.024, 0.020,  0.028, "Fuel"),
    ]:
        make_hollow_cylinder(f"GaugeCluster_ChromeRing_{rtag}", r_outer=rr, r_inner=rr - 0.004,
                             depth=0.016, segments=28, axis="Y",
                             location=(x_cl + dx_r, 0.488, 0.806 + dz_r), rotation=(-0.18, 0.0, 0.0),
                             mat_name="chrome", col=col, parent=parent)

    # 3. ЦЕНТРАЛЬНАЯ КОНСОЛЬ GOLF IV (Net Optik + дефлекторы + подстаканник + VW Gamma + Climatronic — ВСЕ В ОДНОЙ ПЛОСКОСТИ!)
    # Наклон -0.18 рад вокруг X: верх (dz>0) уходит в +Y, низ (dz<0) выдвигается к водителю (-Y): y_face(z) = 0.466 + (z - 0.668)*0.182
    make_box("CenterConsole_NetOptik_Frame", size=(0.246, 0.068, 0.355),
             location=(0.0, 0.502, 0.668), rotation=(-0.18, 0.0, 0.0), bevel=0.010,
             mat_name="net_optik_trim", col=col, parent=parent)
    for dx_v, vtag in [(-0.056, "L"), (0.056, "R")]:
        make_box(f"Center_AirVent_{vtag}", size=(0.098, 0.028, 0.060),
                 location=(dx_v, 0.488, 0.806), rotation=(-0.18, 0.0, 0.0), bevel=0.004,
                 mat_name="trim_black_matte", col=col, parent=parent)
    make_box("Center_ButtonRow_Strip", size=(0.200, 0.022, 0.028),
             location=(0.0, 0.478, 0.748), rotation=(-0.18, 0.0, 0.0), bevel=0.003,
             mat_name="trim_black_matte", col=col, parent=parent)
    make_box("Hazard_Button_Red", size=(0.032, 0.018, 0.022),
             location=(0.0, 0.470, 0.748), rotation=(-0.18, 0.0, 0.0), bevel=0.002,
             mat_name="door_warning_red", col=col, parent=parent)
    rad = make_box("Radio_VW_Gamma_CD", size=(0.196, 0.024, 0.098),
                   location=(0.0, 0.466, 0.678), rotation=(-0.18, 0.0, 0.0), bevel=0.003,
                   mat_name="gamma_radio", col=col, parent=parent)
    assign_planar_uv(rad.data, axis="Y", flip_x=False, flip_y=False)
    clim = make_box("Climatronic_Unit_Golf4", size=(0.194, 0.026, 0.060),
                    location=(0.0, 0.449, 0.592), rotation=(-0.18, 0.0, 0.0), bevel=0.003,
                    mat_name="climatronic_screen", col=col, parent=parent)
    assign_planar_uv(clim.data, axis="Y", flip_x=False, flip_y=False)

    # 4. П-ОБРАЗНЫЙ НИЖНИЙ ТОННЕЛЬ ЦЕНТРАЛЬНОЙ КОНСОЛИ (ОТКРЫТ СНИЗУ — 0 ОВЕРЛАПА С ПОЛОМ/КОВРОМ!)
    g_tun = []
    for iy in range(10):
        y = 0.52 - iy * (0.52 - (-0.42)) / 9.0
        z_fl = BS.eval_floorpan_z(0.115, y) + 0.036
        z_top = 0.445 if y > 0.10 else 0.425
        g_tun.append([
            Vector((-0.118, y, z_fl)),
            Vector((-0.105, y, z_top)),
            Vector(( 0.105, y, z_top)),
            Vector(( 0.118, y, z_fl)),
        ])
    create_mesh_object("CenterConsole_Tunnel_Housing", build_grid_bmesh(g_tun, closed_v=False),
                       mat_name="interior_grey_plastic", col=col, parent=parent,
                       smooth=True, edge_split_deg=42.0)

    # Рычаг 5-ступенчатой МКПП 02J с коническим кожаным чехлом, хромированной рамкой и круглой рукояткой Golf IV!
    make_box("Shifter_Chrome_Bezel", size=(0.125, 0.145, 0.012),
             location=(0.0, 0.255, 0.450), bevel=0.004,
             mat_name="chrome", col=col, parent=parent)
    g_boot = []
    for (zb, rx_b, ry_b) in [
        (0.450, 0.056, 0.064), (0.478, 0.044, 0.050),
        (0.506, 0.036, 0.040), (0.534, 0.022, 0.024), (0.562, 0.013, 0.014),
    ]:
        g_boot.append([Vector((rx_b * math.cos(2.0 * math.pi * k / 20),
                               0.255 + ry_b * math.sin(2.0 * math.pi * k / 20), zb)) for k in range(20)])
    create_mesh_object("Shifter_Leather_Boot", build_grid_bmesh(g_boot, closed_v=True),
                       mat_name="black_leather", col=col, parent=parent, smooth=True)
    make_cylinder("Shifter_Stalk_Chrome", radius=0.008, depth=0.065, segments=12,
                  axis="Z", location=(0.0, 0.255, 0.585),
                  mat_name="chrome", col=col, parent=parent)
    make_cylinder("Shifter_Knob_5Speed", radius=0.023, depth=0.044, segments=22,
                  axis="Z", location=(0.0, 0.255, 0.620), bevel=0.016,
                  mat_name="black_leather", col=col, parent=parent)
    make_cylinder("Shifter_Knob_Cap", radius=0.015, depth=0.006, segments=18,
                  axis="Z", location=(0.0, 0.255, 0.642),
                  mat_name="chrome", col=col, parent=parent)

    # Рычаг ручного тормоза (ручник слева на тоннеле) + откидной подлокотник с боксом!
    make_tube_along_points("Handbrake_Lever_Leather",
                           [(-0.045, -0.04, 0.435), (-0.045, 0.12, 0.492)],
                           radius=0.015, segments=12, samples=6,
                           mat_name="black_leather", col=col, parent=parent)
    make_cylinder("Handbrake_ReleaseButton", radius=0.008, depth=0.016, segments=12,
                  axis="Y", location=(-0.045, 0.128, 0.495),
                  mat_name="chrome", col=col, parent=parent)
    make_box("Center_Armrest_Box", size=(0.155, 0.300, 0.105),
             location=(0.0, -0.25, 0.555), bevel=0.018,
             mat_name="black_leather", col=col, parent=parent)
    make_box("Center_Armrest_Pedestal", size=(0.130, 0.165, 0.110),
             location=(0.0, -0.30, 0.470), bevel=0.008,
             mat_name="interior_grey_plastic", col=col, parent=parent)

    # 5. РУЛЕВАЯ КОЛОНКА + КУЛЬТОВЫЙ 3-СПИЦЕВЫЙ КОЖАНЫЙ РУЛЬ VW GOLF IV + 3 ПЕДАЛИ!
    col_tilt = math.radians(-22.0)  # наклон к водителю (-Y, вверх +Z)
    make_box("SteeringColumn_Shroud", size=(0.105, 0.215, 0.095),
             location=(x_cl, 0.440, 0.745), rotation=(col_tilt, 0.0, 0.0), bevel=0.014,
             mat_name="trim_black_matte", col=col, parent=parent)
    # Подрулевые переключатели поворотов/света и дворников
    for side_s, stag in [(-1, "TurnSignal"), (1, "Wipers")]:
        make_tube_along_points(f"SteeringStalk_{stag}",
                               [(x_cl + side_s * 0.048, 0.395, 0.768),
                                (x_cl + side_s * 0.145, 0.388, 0.790)],
                               radius=0.007, segments=8, samples=5,
                               mat_name="trim_black_matte", col=col, parent=parent)

    # Пивот рулевого колеса (вращается вокруг локальной оси Y при повороте руля!)
    sw_piv = make_empty("SteeringWheel_Pivot", location=(x_cl, 0.310, 0.798),
                        rotation=(col_tilt, 0.0, 0.0), col=col, parent=parent, size=0.025)
    # Круглый обод руля Ø370 мм (R=0.185) из чёрной кожи
    n_rim = 36
    rim_pts = [Vector((0.185 * math.cos(2.0 * math.pi * k / n_rim), 0.0, 0.185 * math.sin(2.0 * math.pi * k / n_rim)))
               for k in range(n_rim)]
    make_tube_along_points("SteeringWheel_Rim_Leather", rim_pts, radius=0.0165, segments=12,
                           samples=n_rim, closed=True, mat_name="black_leather", col=col, parent=sw_piv)
    # 3 спицы руля Golf IV (9 часов, 3 часа, 6 часов) + центральная подушка Airbag + 3D-эмблема VW!
    for sp_tag, p_end in [("L", (-0.175, 0.0, -0.005)), ("R", (0.175, 0.0, -0.005)), ("Bot", (0.0, 0.0, -0.175))]:
        make_tube_along_points(f"SteeringWheel_Spoke_{sp_tag}",
                               [(0.0, 0.022, -0.008), p_end],
                               radius=0.017, segments=10, samples=5,
                               mat_name="black_leather", col=col, parent=sw_piv)
    make_cylinder("SteeringWheel_Airbag_Hub", radius=0.072, depth=0.056, segments=26,
                  axis="Y", location=(0.0, 0.014, 0.0), bevel=0.016,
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

    # Педальный узел (3 педали: сцепление, тормоз, газ + площадка отдыха левой ноги!)
    for ptag, px, py, pz, pw, ph in [
        ("Clutch", -0.465, 0.720, 0.365, 0.052, 0.068),
        ("Brake",  -0.365, 0.720, 0.365, 0.058, 0.068),
        ("Gas",    -0.260, 0.745, 0.350, 0.044, 0.115),
    ]:
        make_box(f"Pedal_Pad_{ptag}", size=(pw, 0.014, ph),
                 location=(px, py, pz), rotation=(0.35, 0.0, 0.0), bevel=0.003,
                 mat_name="rubber_black", col=col, parent=parent)
        make_tube_along_points(f"Pedal_Arm_{ptag}",
                               [(px, py + 0.008, pz + 0.010), (px, 0.805, 0.585)],
                               radius=0.006, segments=8, samples=5,
                               mat_name="forged_steel", col=col, parent=parent)
    make_box("Driver_DeadPedal_Footrest", size=(0.082, 0.022, 0.205),
             location=(-0.585, 0.780, 0.380), rotation=(0.55, 0.0, 0.0), bevel=0.005,
             mat_name="trim_black_matte", col=col, parent=parent)

    return sw_piv


def _build_seats_with_headrest_posts(col, parent):
    """
    Передние эргономичные кресла Golf IV (L/R) и задний диван 60/40 с вырезом под тоннель.
    ВСЕ спинки наклонены НАЗАД (-Y), и ВСЕ 5 подголовников жёстко стоят на 10 хромированных штырях
    с пластиковыми втулками — НОЛЬ висящих подголовников!
    """
    tilt_front = 0.22  # 12.6° назад (-Y)
    tilt_rear  = 0.25  # 14.3° назад (-Y)

    # 1. ДВА ПЕРЕДНИХ КРЕСЛА GOLF IV (водитель -0.365, пассажир +0.365)
    for side, tag in [(-1, "L"), (1, "R")]:
        sx = side * 0.365
        sy = -0.020
        # Стальные салазки на полу (плотно на ковре!) + каркас основания
        for dx_r, rtag in [(-0.185, "In"), (0.185, "Out")]:
            z_fl = BS.eval_floorpan_z(sx + dx_r, sy) + 0.036
            make_box(f"Seat_Front_{tag}_Rail_{rtag}", size=(0.034, 0.44, 0.028),
                     location=(sx + dx_r, sy, z_fl + 0.012), bevel=0.004,
                     mat_name="chassis_black", col=col, parent=parent)
            make_box(f"Seat_Front_{tag}_Riser_{rtag}", size=(0.030, 0.34, 0.105),
                     location=(sx + dx_r, sy, z_fl + 0.078), bevel=0.004,
                     mat_name="chassis_black", col=col, parent=parent)

        # Скульптурная подушка сиденья (боковые валики dark + тканевая вставка по центру)
        _make_closed_sculpted_cushion(
            f"Seat_Front_{tag}_Cushion", width=0.515, length=0.495, thickness=0.118, bolster_h=0.036,
            mat_name="seat_bolster_dark", col=col, parent=parent,
            location=(sx, sy + 0.035, 0.382), rotation=(-0.06, 0.0, 0.0)
        )
        make_box(f"Seat_Front_{tag}_CushionCenterFabric", size=(0.285, 0.435, 0.016),
                 location=(sx, sy + 0.035, 0.440), rotation=(-0.06, 0.0, 0.0), bevel=0.006,
                 mat_name="seat_center_fabric", col=col, parent=parent)

        # Шарниры регулировки наклона спинки + маховик поясничного подпора
        for dx_h, htag in [(-0.245, "In"), (0.245, "Out")]:
            make_box(f"Seat_Front_{tag}_ReclineHinge_{htag}", size=(0.028, 0.085, 0.120),
                     location=(sx + dx_h, sy - 0.185, 0.435), bevel=0.006,
                     mat_name="trim_black_matte", col=col, parent=parent)
        make_cylinder(f"Seat_Front_{tag}_ReclineWheel", radius=0.034, depth=0.022, segments=18,
                      axis="X", location=(sx - side * 0.265, sy - 0.185, 0.425),
                      mat_name="trim_black_matte", col=col, parent=parent)

        # СПИНКА ПЕРЕДНЕГО КРЕСЛА (откинута НАЗАД на tilt_front = +0.22!)
        y_bk = sy - 0.235
        z_bk = 0.725
        _make_closed_sculpted_cushion(
            f"Seat_Front_{tag}_Backrest", width=0.495, length=0.610, thickness=0.115, bolster_h=0.042,
            mat_name="seat_bolster_dark", col=col, parent=parent,
            location=(sx, y_bk, z_bk), rotation=(-math.pi * 0.5 + tilt_front, 0.0, 0.0)
        )
        # Центральная тканевая вставка на спинке (на лицевой стороне +Y)
        make_box(f"Seat_Front_{tag}_BackCenterFabric", size=(0.275, 0.016, 0.485),
                 location=(sx, y_bk + 0.056, z_bk), rotation=(tilt_front, 0.0, 0.0), bevel=0.006,
                 mat_name="seat_center_fabric", col=col, parent=parent)

        # ВЕРХНЯЯ ТОЧКА СПИНКИ + 2 ХРОМИРОВАННЫХ ШТЫРЯ С ВТУЛКАМИ + ПОДГОЛОВНИК (0 ВИСЯЩИХ!)
        # Вектор вдоль спинки вверх-назад: (0, -sin(tilt_front), +cos(tilt_front))
        dy_u, dz_u = -math.sin(tilt_front), math.cos(tilt_front)
        p_top_bk = Vector((sx, y_bk + 0.295 * dy_u, z_bk + 0.295 * dz_u))
        for dx_p, ptag in [(-0.072, "L"), (0.072, "R")]:
            # Пластиковая втулка-розетка в верхнем торце спинки
            make_cylinder(f"Seat_Front_{tag}_HeadrestGrommet_{ptag}", radius=0.014, depth=0.018,
                          segments=14, axis="Z", location=p_top_bk + Vector((dx_p, 0.0, 0.0)),
                          rotation=(tilt_front, 0.0, 0.0), mat_name="trim_black_matte", col=col, parent=parent)
            # Длинный хромированный штырь (уходит на 60 мм ВНУТРЬ спинки и на 85 мм ВНУТРЬ подголовника!)
            make_cylinder(f"Seat_Front_{tag}_HeadrestPost_{ptag}", radius=0.0065, depth=0.185,
                          segments=12, axis="Z",
                          location=p_top_bk + Vector((dx_p, 0.032 * dy_u, 0.032 * dz_u)),
                          rotation=(tilt_front, 0.0, 0.0), mat_name="chrome", col=col, parent=parent)
        # Анатомический подголовник Golf IV, сидящий прямо на обоих штырях!
        p_hr = p_top_bk + Vector((0.0, 0.110 * dy_u, 0.110 * dz_u))
        _make_closed_sculpted_cushion(
            f"Seat_Front_{tag}_Headrest", width=0.255, length=0.185, thickness=0.098, bolster_h=0.008,
            mat_name="seat_bolster_dark", col=col, parent=parent,
            location=p_hr, rotation=(-math.pi * 0.5 + tilt_front - 0.12, 0.0, 0.0)
        )

    # 2. ЗАДНИЙ ДИВАН 60/40 С ВЫРЕЗОМ ПОД ТОННЕЛЬ + 3 ЗАДНИХ ПОДГОЛОВНИКА НА 6 ШТЫРЯХ!
    _make_closed_sculpted_cushion(
        "Seat_Rear_Bench_Cushion", width=1.280, length=0.475, thickness=0.132, bolster_h=0.022,
        mat_name="seat_bolster_dark", col=col, parent=parent,
        location=(0.0, -0.695, 0.422), rotation=(-0.05, 0.0, 0.0),
        tunnel_cut_world_y=-0.695
    )
    for rx_f, rtag in [(-0.37, "L"), (0.0, "C"), (0.37, "R")]:
        make_box(f"Seat_Rear_CushionFabric_{rtag}", size=(0.30 if rtag != "C" else 0.24, 0.40, 0.015),
                 location=(rx_f, -0.695, 0.486), rotation=(-0.05, 0.0, 0.0), bevel=0.006,
                 mat_name="seat_center_fabric", col=col, parent=parent)

    # Спинка заднего дивана 60/40 (откинута НАЗАД на tilt_rear = +0.25!)
    y_rb, z_rb = -0.945, 0.725
    for btag, bx, bw in [("Left60", -0.145, 0.735), ("Right40", 0.420, 0.475)]:
        _make_closed_sculpted_cushion(
            f"Seat_Rear_Backrest_{btag}", width=bw, length=0.555, thickness=0.110, bolster_h=0.016,
            mat_name="seat_bolster_dark", col=col, parent=parent,
            location=(bx, y_rb, z_rb), rotation=(-math.pi * 0.5 + tilt_rear, 0.0, 0.0)
        )
    # Откидной центральный подлокотник заднего дивана (встроен заподлицо в секцию 60%)
    make_box("Seat_Rear_CenterArmrest", size=(0.215, 0.026, 0.340),
             location=(0.0, y_rb + 0.052, z_rb - 0.035), rotation=(tilt_rear, 0.0, 0.0), bevel=0.008,
             mat_name="seat_bolster_dark", col=col, parent=parent)
    # 3 задних подголовника (левый, центральный L-образный, правый) — ВСЕ НА 6 ХРОМИРОВАННЫХ ШТЫРЯХ!
    dy_r, dz_r = -math.sin(tilt_rear), math.cos(tilt_rear)
    for htag, hx, hw in [("L", -0.400, 0.245), ("C", 0.000, 0.215), ("R", 0.400, 0.245)]:
        p_rt = Vector((hx, y_rb + 0.268 * dy_r, z_rb + 0.268 * dz_r))
        for dx_p, ptag in [(-0.062, "L"), (0.062, "R")]:
            make_cylinder(f"Seat_Rear_HeadrestGrommet_{htag}_{ptag}", radius=0.013, depth=0.016,
                          segments=12, axis="Z", location=p_rt + Vector((dx_p, 0.0, 0.0)),
                          rotation=(tilt_rear, 0.0, 0.0), mat_name="trim_black_matte", col=col, parent=parent)
            make_cylinder(f"Seat_Rear_HeadrestPost_{htag}_{ptag}", radius=0.006, depth=0.165,
                          segments=10, axis="Z",
                          location=p_rt + Vector((dx_p, 0.025 * dy_r, 0.025 * dz_r)),
                          rotation=(tilt_rear, 0.0, 0.0), mat_name="chrome", col=col, parent=parent)
        p_rhr = p_rt + Vector((0.0, 0.095 * dy_r, 0.095 * dz_r))
        _make_closed_sculpted_cushion(
            f"Seat_Rear_Headrest_{htag}", width=hw, length=0.165, thickness=0.088, bolster_h=0.006,
            mat_name="seat_bolster_dark", col=col, parent=parent,
            location=p_rhr, rotation=(-math.pi * 0.5 + tilt_rear - 0.14, 0.0, 0.0)
        )

    # 3. Ремни безопасности (на стойках B и C) + замки на сиденьях
    for side, tag in [(-1, "L"), (1, "R")]:
        make_tube_along_points(f"Seatbelt_Front_{tag}",
                               [(side * 0.655, S.Y_B_PILLAR - 0.01, 1.18),
                                (side * 0.675, S.Y_B_PILLAR - 0.01, 0.42)],
                               radius=0.008, segments=6, samples=6,
                               mat_name="seatbelt_black", col=col, parent=parent)
        make_box(f"Seatbelt_Buckle_Front_{tag}", size=(0.024, 0.044, 0.072),
                 location=(side * 0.130, -0.145, 0.455), bevel=0.004,
                 mat_name="trim_black_matte", col=col, parent=parent)


def _build_headliner_and_variant_trunk(col, parent):
    """
    Потолок универсала Golf IV Variant до 5-й двери (с вырезом под открытый люк!),
    зеркало, козырьки, плафоны и ПРОСТОРНЫЙ БАГАЖНИК УНИВЕРСАЛА 1J5 (фальшпол, стенки, шторка, органайзер)!
    """
    # 1. Обивка потолка универсала (4 патча вокруг открытого люка X in [-0.34, +0.34], Y in [-0.36, +0.06], до Y=-1.99!)
    def make_hl_patch(name, x0, x1, y0, y1, nx=10, ny=8):
        g = []
        for iy in range(ny):
            y = y0 + (y1 - y0) * iy / (ny - 1)
            xr, _, _ = BS.eval_greenhouse_rail(y)
            xr_in = xr - 0.068
            row = []
            for ix in range(nx):
                u = ix / (nx - 1)
                xa = math.copysign(xr_in, x0) if abs(x0) > 0.45 else x0
                xb = math.copysign(xr_in, x1) if abs(x1) > 0.45 else x1
                x = xa + (xb - xa) * u
                row.append(Vector((x, y, BS.eval_roof_z(x, y) - 0.032)))
            g.append(row)
        o = create_mesh_object(name, build_grid_bmesh(g), mat_name="headliner_grey",
                               col=col, parent=parent, smooth=True)
        add_solidify(o, thickness=0.008, offset=-1.0)
        return o

    make_hl_patch("Headliner_Front",  -0.55,  0.55,  0.062,  0.215, nx=16, ny=5)
    make_hl_patch("Headliner_Rear",   -0.55,  0.55, -1.985, -0.362, nx=16, ny=16)
    make_hl_patch("Headliner_Side_L", -0.55, -0.342, -0.360, 0.060, nx=5, ny=10)
    make_hl_patch("Headliner_Side_R",  0.342,  0.55, -0.360, 0.060, nx=5, ny=10)

    # Салонное зеркало заднего вида на верхнем кронштейне + 2 солнцезащитных козырька + 2 плафона (перед и багажник!)
    make_tube_along_points("Rearview_Mirror_Stalk",
                           [(0.0, 0.215, 1.415), (0.0, 0.265, 1.295)],
                           radius=0.007, segments=8, samples=4, mat_name="trim_black_matte", col=col, parent=parent)
    make_box("Rearview_Mirror_Housing", size=(0.215, 0.028, 0.056),
             location=(0.0, 0.275, 1.295), bevel=0.008, mat_name="trim_black_matte", col=col, parent=parent)
    make_box("Rearview_Mirror_Glass", size=(0.200, 0.005, 0.044),
             location=(0.0, 0.259, 1.295), mat_name="mirror_chrome", col=col, parent=parent)
    for side, tag in [(-1, "L"), (1, "R")]:
        make_box(f"SunVisor_{tag}", size=(0.34, 0.135, 0.016),
                 location=(side * 0.30, 0.165, 1.405), rotation=(0.14, 0.0, 0.0), bevel=0.006,
                 mat_name="headliner_grey", col=col, parent=parent)
        # 4 потолочные ручки (плотно прикручены к потолку!)
        for yr_g, gtag in [(-0.08, "Front"), (-0.75, "Rear")]:
            make_box(f"Roof_GrabHandle_{gtag}_{tag}", size=(0.022, 0.155, 0.026),
                     location=(side * 0.505, yr_g, 1.404), bevel=0.006,
                     mat_name="headliner_grey", col=col, parent=parent)
    make_box("Interior_DomeLight_Front", size=(0.145, 0.085, 0.014),
             location=(0.0, 0.130, 1.425), bevel=0.004, mat_name="interior_light_grey", col=col, parent=parent)
    make_box("Interior_DomeLight_Trunk", size=(0.115, 0.055, 0.014),
             location=(0.0, -1.550, 1.428), bevel=0.004, mat_name="interior_light_grey", col=col, parent=parent)

    # 2. ПРОСТОРНЫЙ БАГАЖНИК УНИВЕРСАЛА VW GOLF IV VARIANT (1J5, 460 Л — 100% УЗНАВАЕМЫЙ!)
    # Ровный жёсткий ковровый фальшпол универсала (лежит над нишей запаски на Z = 0.545!)
    make_box("Trunk_Variant_LoadFloor", size=(1.04, 1.04, 0.020),
             location=(0.0, -1.54, 0.542), bevel=0.005,
             mat_name="trunk_carpet", col=col, parent=parent)
    # Ручка-петля подъёма фальшпола к 16" запаске Montreal
    make_box("Trunk_Floor_LiftHandle", size=(0.095, 0.048, 0.010),
             location=(0.0, -1.96, 0.554), bevel=0.003,
             mat_name="trim_black_matte", col=col, parent=parent)
    # 4 хромированные такелажные петли крепления груза по углам багажника универсала!
    for tx, ty, ttag in [(-0.46, -1.12, "FL"), (0.46, -1.12, "FR"), (-0.46, -1.96, "RL"), (0.46, -1.96, "RR")]:
        make_box(f"Trunk_TieDownLoop_{ttag}", size=(0.028, 0.042, 0.014),
                 location=(tx, ty, 0.556), bevel=0.003, mat_name="chrome", col=col, parent=parent)

    # Высокие боковые ковровые стенки багажника универсала (строго внутри проёма 5-й двери!)
    for side, tag in [(-1, "L"), (1, "R")]:
        make_box(f"Trunk_SideTrim_Lower_{tag}", size=(0.092, 0.94, 0.375),
                 location=(side * 0.575, -1.50, 0.732), bevel=0.016,
                 mat_name="trunk_carpet", col=col, parent=parent)
        make_box(f"Trunk_WheelArch_CarpetCover_{tag}", size=(0.145, 0.50, 0.250),
                 location=(side * 0.525, -1.24, 0.670), bevel=0.036,
                 mat_name="trunk_carpet", col=col, parent=parent)
        make_box(f"Trunk_SideStorage_AccessDoor_{tag}", size=(0.022, 0.26, 0.190),
                 location=(side * 0.522, -1.74, 0.725), bevel=0.006,
                 mat_name="interior_grey_plastic", col=col, parent=parent)
        make_box(f"Trunk_CargoCover_SideRail_{tag}", size=(0.072, 0.92, 0.032),
                 location=(side * 0.570, -1.50, 0.916), bevel=0.006,
                 mat_name="interior_grey_plastic", col=col, parent=parent)
    make_cylinder("Trunk_12V_PowerSocket", radius=0.015, depth=0.024, segments=16,
                  axis="X", location=(0.520, -1.84, 0.845),
                  mat_name="trim_black_matte", col=col, parent=parent)

    # Фирменная выдвижная кассета-шторка багажника универсала Golf IV Variant (наполовину выдвинута для обзора!)
    make_box("Trunk_CargoCover_Cassette", size=(1.18, 0.088, 0.078),
             location=(0.0, -1.075, 0.915), bevel=0.014,
             mat_name="interior_grey_plastic", col=col, parent=parent)
    make_box("Trunk_CargoCover_RetractSheet", size=(1.08, 0.36, 0.008),
             location=(0.0, -1.295, 0.918), bevel=0.002,
             mat_name="seat_bolster_dark", col=col, parent=parent)
    make_box("Trunk_CargoCover_PullBar", size=(1.10, 0.034, 0.020),
             location=(0.0, -1.480, 0.918), bevel=0.006,
             mat_name="trim_black_matte", col=col, parent=parent)

    # Органайзер с ромбическим домкратом и баллонным ключом вокруг запаски (под фальшполом!)
    make_hollow_cylinder("SpareWheel_FoamToolTray", r_outer=0.175, r_inner=0.045, depth=0.085,
                         segments=22, axis="Z", location=(0.0, -1.66, 0.365),
                         mat_name="trim_black_matte", col=col, parent=parent)
    make_box("Spare_ScissorJack", size=(0.055, 0.24, 0.045),
             location=(-0.06, -1.66, 0.380), bevel=0.006,
             mat_name="chassis_black", col=col, parent=parent)
    make_tube_along_points("Spare_LugWrench",
                           [(0.06, -1.74, 0.365), (0.06, -1.56, 0.365), (0.10, -1.54, 0.365)],
                           radius=0.008, segments=8, samples=8, mat_name="machined_steel", col=col, parent=parent)


def build_interior(root_parent):
    """Собирает весь салон VW Golf IV 1999 и багажник универсала 1J5, возвращает пивот руля."""
    col = get_or_create_collection("10_Interior_Cabin_Trunk")
    _build_floor_carpet_and_mats(col, root_parent)
    sw_piv = _build_dashboard_console_steering(col, root_parent)
    _build_seats_with_headrest_posts(col, root_parent)
    _build_headliner_and_variant_trunk(col, root_parent)
    return sw_piv
