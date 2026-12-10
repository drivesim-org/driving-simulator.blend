# -*- coding: utf-8 -*-
"""
Высокодетализированный салон с КРАСНОЙ ПОДСВЕТКОЙ и багажник хэтчбека Audi A3 (8L, 1999):
- Ковёр пола строго по BS.eval_floorpan_z + 32 мм (0 оверлапа с днищем!) + 4 велюровых коврика;
- Аутентичная торпедо Audi A3 8L с ФИРМЕННЫМИ КРУГЛЫМИ ДЕФЛЕКТОРАМИ AUDI с хромированными кольцами,
  классическая красно-белая приборная панель Audi A3 8L (0..240 км/ч, красный FIS, audi_gauge_cluster.png),
  магнитола Audi Concert + двухэкранный красный климат-контроль Audi Climatronic;
- 3-СПИЦЕВЫЙ СПОРТИВНЫЙ КОЖАНЫЙ РУЛЬ AUDI С 3D ЧЕТЫРЬМЯ ХРОМИРОВАННЫМИ КОЛЬЦАМИ НА ПОДУШКЕ AIRBAG!;
- Эргономичные передние кресла и задний диван 60/40 с вырезом под тоннель и ВСЕМИ 5 ПОДГОЛОВНИКАМИ
  на 10 хромированных штырях с втулками (0 висящих деталей!);
- Потолок хэтчбека до 5-й двери (Y=-1.630) с вырезом люка + аккуратный багажник хэтчбека (350 л)
  с обзором 16" 5-спицевой запаски Audi в штампованной нише (Y=-1.565), домкратом и опорами полки!
"""

import math
import bpy
import bmesh
from mathutils import Vector

import specs as S
import body_surface as BS
from build_body import make_audi_4rings
from geom_utils import (
    get_or_create_collection, make_empty, create_mesh_object,
    build_grid_bmesh, make_box, make_cylinder, make_hollow_cylinder,
    make_tube_along_points, add_subsurf, add_solidify, assign_planar_uv,
)


def _make_closed_sculpted_cushion(name, width, length, thickness, bolster_h,
                                  mat_name, col, parent, location=(0, 0, 0), rotation=(0, 0, 0),
                                  nx=14, ny=12, tunnel_cut_world_y=None):
    """Замкнутая мягкая подушка/спинка спортивного кресла Audi A3 8L с боковой поддержкой."""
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
            if tunnel_cut_world_y is not None:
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


def _make_round_audi_vent(name, loc, rot, col, parent, radius=0.034):
    """Фирменный КРУГЛЫЙ дефлектор обдува Audi A3 8L с хромированным кольцом и поворотными жалюзи!"""
    piv = make_empty(f"{name}_Pivot", location=loc, rotation=rot, col=col, parent=parent, size=0.015)
    make_cylinder(f"{name}_Housing", radius=radius, depth=0.032, segments=26,
                  axis="Y", location=(0.0, 0.008, 0.0), mat_name="trim_black_matte", col=col, parent=piv)
    make_hollow_cylinder(f"{name}_ChromeRing", r_outer=radius + 0.003, r_inner=radius - 0.003,
                         depth=0.010, segments=28, axis="Y", location=(0.0, -0.009, 0.0),
                         mat_name="chrome", col=col, parent=piv)
    for iv, dz in enumerate([-0.016, -0.0055, 0.0055, 0.016]):
        w_l = math.sqrt(max(0.0001, (radius - 0.005) ** 2 - dz * dz)) * 1.92
        make_box(f"{name}_Vane_{iv+1}", size=(w_l, 0.012, 0.0025),
                 location=(0.0, -0.004, dz), mat_name="interior_grey_plastic", col=col, parent=piv)
    make_box(f"{name}_CenterTab", size=(0.008, 0.016, 0.010),
             location=(0.0, -0.006, 0.0), bevel=0.001, mat_name="chrome", col=col, parent=piv)


def _build_floor_carpet_and_mats(col, parent):
    """Единый ковёр пола строго на +32 мм выше BS.eval_floorpan_z (0 пересечений!) + 4 коврика."""
    nx, ny = 22, 24
    grid = []
    for iy in range(ny):
        y = -1.04 + (0.73 - (-1.04)) * iy / (ny - 1)
        x_lim = BS.eval_x_sill(y) - 0.088
        row = []
        for ix in range(nx):
            x = -x_lim + 2.0 * x_lim * ix / (nx - 1)
            z = BS.eval_floorpan_z(x, y) + 0.032
            row.append(Vector((x, y, z)))
        grid.append(row)
    create_mesh_object("Interior_Floor_Carpet", build_grid_bmesh(grid),
                       mat_name="carpet_anthracite", col=col, parent=parent, smooth=True)

    for mtag, mx, my, mw, ml in [
        ("FL", -0.37,  0.32, 0.40, 0.50),
        ("FR",  0.37,  0.32, 0.40, 0.50),
        ("RL", -0.37, -0.48, 0.38, 0.38),
        ("RR",  0.37, -0.48, 0.38, 0.38),
    ]:
        z_m = BS.eval_floorpan_z(mx, my) + 0.042
        make_box(f"Floor_Mat_{mtag}", size=(mw, ml, 0.008),
                 location=(mx, my, z_m), bevel=0.003,
                 mat_name="seat_bolster_dark", col=col, parent=parent)


def _build_dashboard_console_steering(col, parent):
    """
    Торпедо Audi A3 (8L, 1999) с красной подсветкой:
    - круглые дефлекторы Audi с хромированными ободками;
    - классическая красно-белая приборная панель (0..240 км/ч + красный FIS);
    - Audi Concert + двухэкранный красный Audi Climatronic;
    - 3-спицевый спортивный руль Audi с 3D ЧЕТЫРЬМЯ ХРОМИРОВАННЫМИ КОЛЬЦАМИ на подушке Airbag!
    """
    dy = -0.122  # точный продольный сдвиг PQ34 относительно Golf IV Variant

    # 1. Главный скульптурный корпус торпедо Audi A3 8L (Y = 0.378..0.750)
    nx, ny = 22, 10
    g_dash = []
    for iy in range(ny):
        ty = iy / (ny - 1)
        y = (0.872 + dy) - ty * (0.872 - 0.500)
        row = []
        for ix in range(nx):
            u = -1.0 + 2.0 * ix / (nx - 1)
            x = u * 0.695
            z = 0.852 - 0.030 * (ty ** 1.35) + 0.012 * (1.0 - u * u)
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

    make_box("Dashboard_Lower_Left", size=(0.56, 0.30, 0.175),
             location=(-0.41, 0.675 + dy, 0.660), bevel=0.016,
             mat_name="interior_dash_top", col=col, parent=parent)
    make_box("Dashboard_Lower_Right", size=(0.56, 0.30, 0.195),
             location=(0.41, 0.675 + dy, 0.710), bevel=0.016,
             mat_name="interior_dash_top", col=col, parent=parent)
    make_box("Dashboard_Glovebox_Door", size=(0.45, 0.036, 0.155),
             location=(0.40, 0.525 + dy, 0.648), rotation=(-0.15, 0.0, 0.0), bevel=0.008,
             mat_name="interior_grey_plastic", col=col, parent=parent)
    make_box("Dashboard_Glovebox_Handle", size=(0.075, 0.018, 0.022),
             location=(0.25, 0.506 + dy, 0.698), bevel=0.004,
             mat_name="trim_black_matte", col=col, parent=parent)

    for side, tag in [(-1, "L"), (1, "R")]:
        make_box(f"Dashboard_SideEndCap_{tag}", size=(0.020, 0.34, 0.215),
                 location=(side * 0.692, 0.68 + dy, 0.725), bevel=0.010,
                 mat_name="interior_dash_top", col=col, parent=parent)
        make_box(f"Dashboard_FuseCover_{tag}", size=(0.012, 0.20, 0.145),
                 location=(side * 0.700, 0.65 + dy, 0.710), bevel=0.006,
                 mat_name="trim_black_matte", col=col, parent=parent)
        # ФИРМЕННЫЕ КРУГЛЫЕ ДЕФЛЕКТОРЫ AUDI A3 8L ПО КРАЯМ ТОРПЕДО!
        _make_round_audi_vent(f"Dashboard_RoundVent_Side_{tag}",
                              loc=(side * 0.598, 0.502 + dy, 0.780),
                              rot=(-0.12, 0.0, 0.0), col=col, parent=parent, radius=0.035)

    # Круглый переключатель света Audi слева от руля
    make_box("Headlight_Switch_Bezel", size=(0.086, 0.024, 0.068),
             location=(-0.580, 0.515 + dy, 0.685), bevel=0.005,
             mat_name="trim_black_matte", col=col, parent=parent)
    make_cylinder("Headlight_Switch_RotaryKnob", radius=0.020, depth=0.024, segments=20,
                  axis="Y", location=(-0.585, 0.498 + dy, 0.685), bevel=0.003,
                  mat_name="trim_black_matte", col=col, parent=parent)

    # 2. КЛАССИЧЕСКАЯ КРАСНО-БЕЛАЯ ПРИБОРНАЯ ПАНЕЛЬ AUDI A3 8L (100% ВИДНА СКВОЗЬ 3-СПИЦЕВЫЙ РУЛЬ!)
    x_cl = -0.340
    make_box("GaugeCluster_RecessBack", size=(0.335, 0.060, 0.135),
             location=(x_cl, 0.538 + dy, 0.798), bevel=0.010,
             mat_name="trim_black_matte", col=col, parent=parent)
    for dx_s, stag in [(-0.162, "L"), (0.162, "R")]:
        make_box(f"GaugeCluster_SideHood_{stag}", size=(0.018, 0.095, 0.132),
                 location=(x_cl + dx_s, 0.485 + dy, 0.798), bevel=0.006,
                 mat_name="interior_dash_top", col=col, parent=parent)
    make_box("GaugeCluster_TopVisor", size=(0.348, 0.108, 0.022),
             location=(x_cl, 0.478 + dy, 0.868), rotation=(0.10, 0.0, 0.0), bevel=0.008,
             mat_name="interior_dash_top", col=col, parent=parent)
    gc_face = make_box("GaugeCluster_Face_AudiRed", size=(0.305, 0.006, 0.114),
                       location=(x_cl, 0.496 + dy, 0.796), rotation=(-0.18, 0.0, 0.0),
                       mat_name="gauge_cluster", col=col, parent=parent)
    assign_planar_uv(gc_face.data, axis="Y", flip_x=False, flip_y=False)
    for dx_r, rr, dz_r, rtag in [
        (-0.088, 0.044, -0.002, "Tach"),
        ( 0.088, 0.044, -0.002, "Speedo"),
        (-0.024, 0.020,  0.028, "Temp"),
        ( 0.024, 0.020,  0.028, "Fuel"),
    ]:
        make_hollow_cylinder(f"GaugeCluster_ChromeRing_{rtag}", r_outer=rr, r_inner=rr - 0.0038,
                             depth=0.016, segments=28, axis="Y",
                             location=(x_cl + dx_r, 0.488 + dy, 0.796 + dz_r), rotation=(-0.18, 0.0, 0.0),
                             mat_name="chrome", col=col, parent=parent)

    # 3. ЦЕНТРАЛЬНАЯ КОНСОЛЬ AUDI A3 8L (2 КРУГЛЫХ ДЕФЛЕКТОРА + AUDI CONCERT + AUDI CLIMATRONIC!)
    make_box("CenterConsole_AudiTrim_Frame", size=(0.246, 0.068, 0.355),
             location=(0.0, 0.502 + dy, 0.658), rotation=(-0.18, 0.0, 0.0), bevel=0.010,
             mat_name="audi_trim_dark", col=col, parent=parent)
    # Два круглых центральных дефлектора Audi сверху консоли!
    for dx_v, vtag in [(-0.056, "L"), (0.056, "R")]:
        _make_round_audi_vent(f"Center_RoundVent_{vtag}",
                              loc=(dx_v, 0.486 + dy, 0.794),
                              rot=(-0.18, 0.0, 0.0), col=col, parent=parent, radius=0.032)

    make_box("Center_ButtonRow_Strip", size=(0.200, 0.022, 0.028),
             location=(0.0, 0.478 + dy, 0.738), rotation=(-0.18, 0.0, 0.0), bevel=0.003,
             mat_name="trim_black_matte", col=col, parent=parent)
    make_box("Hazard_Button_Red", size=(0.032, 0.018, 0.022),
             location=(0.0, 0.470 + dy, 0.738), rotation=(-0.18, 0.0, 0.0), bevel=0.002,
             mat_name="door_warning_red", col=col, parent=parent)
    rad = make_box("Radio_Audi_Concert", size=(0.198, 0.024, 0.084),
                   location=(0.0, 0.466 + dy, 0.674), rotation=(-0.18, 0.0, 0.0), bevel=0.003,
                   mat_name="audi_concert_radio", col=col, parent=parent)
    assign_planar_uv(rad.data, axis="Y", flip_x=False, flip_y=False)
    clim = make_box("Climatronic_Unit_AudiA3", size=(0.196, 0.026, 0.068),
                    location=(0.0, 0.449 + dy, 0.586), rotation=(-0.18, 0.0, 0.0), bevel=0.003,
                    mat_name="climatronic_screen", col=col, parent=parent)
    assign_planar_uv(clim.data, axis="Y", flip_x=False, flip_y=False)

    # 4. П-ОБРАЗНЫЙ НИЖНИЙ ТОННЕЛЬ ЦЕНТРАЛЬНОЙ КОНСОЛИ (ОТКРЫТ СНИЗУ — 0 ОВЕРЛАПА С ПОЛОМ!)
    g_tun = []
    for iy in range(10):
        y = (0.52 + dy) - iy * (0.52 - (-0.42)) / 9.0
        z_fl = BS.eval_floorpan_z(0.115, y) + 0.036
        z_top = 0.442 if y > (0.10 + dy) else 0.422
        g_tun.append([
            Vector((-0.118, y, z_fl)),
            Vector((-0.105, y, z_top)),
            Vector(( 0.105, y, z_top)),
            Vector(( 0.118, y, z_fl)),
        ])
    create_mesh_object("CenterConsole_Tunnel_Housing", build_grid_bmesh(g_tun, closed_v=False),
                       mat_name="interior_grey_plastic", col=col, parent=parent,
                       smooth=True, edge_split_deg=42.0)

    # Рычаг 5-МКПП 02J с кожаным чехлом, хромированной рамкой и спортивной круглой ручкой Audi
    y_sh = 0.255 + dy
    make_box("Shifter_Chrome_Bezel", size=(0.122, 0.140, 0.012),
             location=(0.0, y_sh, 0.446), bevel=0.004,
             mat_name="chrome", col=col, parent=parent)
    g_boot = []
    for (zb, rx_b, ry_b) in [
        (0.446, 0.055, 0.063), (0.474, 0.043, 0.049),
        (0.502, 0.035, 0.039), (0.530, 0.022, 0.024), (0.558, 0.013, 0.014),
    ]:
        g_boot.append([Vector((rx_b * math.cos(2.0 * math.pi * k / 20),
                               y_sh + ry_b * math.sin(2.0 * math.pi * k / 20), zb)) for k in range(20)])
    create_mesh_object("Shifter_Leather_Boot", build_grid_bmesh(g_boot, closed_v=True),
                       mat_name="black_leather", col=col, parent=parent, smooth=True)
    make_cylinder("Shifter_Stalk_Chrome", radius=0.008, depth=0.065, segments=12,
                  axis="Z", location=(0.0, y_sh, 0.582),
                  mat_name="chrome", col=col, parent=parent)
    make_cylinder("Shifter_Knob_5Speed", radius=0.023, depth=0.044, segments=22,
                  axis="Z", location=(0.0, y_sh, 0.616), bevel=0.016,
                  mat_name="black_leather", col=col, parent=parent)
    make_cylinder("Shifter_Knob_Cap", radius=0.015, depth=0.006, segments=18,
                  axis="Z", location=(0.0, y_sh, 0.638),
                  mat_name="chrome", col=col, parent=parent)

    make_tube_along_points("Handbrake_Lever_Leather",
                           [(-0.045, -0.04 + dy, 0.432), (-0.045, 0.12 + dy, 0.488)],
                           radius=0.015, segments=12, samples=6,
                           mat_name="black_leather", col=col, parent=parent)
    make_cylinder("Handbrake_ReleaseButton", radius=0.008, depth=0.016, segments=12,
                  axis="Y", location=(-0.045, 0.128 + dy, 0.491),
                  mat_name="chrome", col=col, parent=parent)
    make_box("Center_Armrest_Box", size=(0.155, 0.295, 0.105),
             location=(0.0, -0.25 + dy, 0.550), bevel=0.018,
             mat_name="black_leather", col=col, parent=parent)
    make_box("Center_Armrest_Pedestal", size=(0.130, 0.165, 0.110),
             location=(0.0, -0.30 + dy, 0.466), bevel=0.008,
             mat_name="interior_grey_plastic", col=col, parent=parent)

    # 5. РУЛЕВАЯ КОЛОНКА + 3-СПИЦЕВЫЙ СПОРТИВНЫЙ РУЛЬ AUDI С 3D 4 ХРОМИРОВАННЫМИ КОЛЬЦАМИ!
    col_tilt = math.radians(-22.0)
    make_box("SteeringColumn_Shroud", size=(0.105, 0.215, 0.095),
             location=(x_cl, 0.440 + dy, 0.735), rotation=(col_tilt, 0.0, 0.0), bevel=0.014,
             mat_name="trim_black_matte", col=col, parent=parent)
    for side_s, stag in [(-1, "TurnSignal"), (1, "Wipers")]:
        make_tube_along_points(f"SteeringStalk_{stag}",
                               [(x_cl + side_s * 0.048, 0.395 + dy, 0.758),
                                (x_cl + side_s * 0.145, 0.388 + dy, 0.780)],
                               radius=0.007, segments=8, samples=5,
                               mat_name="trim_black_matte", col=col, parent=parent)

    sw_piv = make_empty("SteeringWheel_Pivot", location=(x_cl, 0.310 + dy, 0.788),
                        rotation=(col_tilt, 0.0, 0.0), col=col, parent=parent, size=0.025)
    n_rim = 36
    rim_pts = [Vector((0.184 * math.cos(2.0 * math.pi * k / n_rim), 0.0, 0.184 * math.sin(2.0 * math.pi * k / n_rim)))
               for k in range(n_rim)]
    make_tube_along_points("SteeringWheel_Rim_Leather", rim_pts, radius=0.0175, segments=12,
                           samples=n_rim, closed=True, mat_name="black_leather", col=col, parent=sw_piv)
    # 3 спортивные спицы руля Audi S-line/Ambition (9 часов, 3 часа, 6 часов)
    for sp_tag, p_end in [("L", (-0.174, 0.0, -0.006)), ("R", (0.174, 0.0, -0.006)), ("Bot", (0.0, 0.0, -0.174))]:
        make_tube_along_points(f"SteeringWheel_Spoke_{sp_tag}",
                               [(0.0, 0.022, -0.010), p_end],
                               radius=0.0185, segments=10, samples=5,
                               mat_name="black_leather", col=col, parent=sw_piv)
    # Спортивная подушка Airbag Audi + 3D ЧЕТЫРЕ ХРОМИРОВАННЫХ КОЛЬЦА AUDI В ЦЕНТРЕ!
    make_cylinder("SteeringWheel_Airbag_Hub", radius=0.072, depth=0.056, segments=26,
                  axis="Y", location=(0.0, 0.014, 0.0), bevel=0.016,
                  mat_name="interior_dash_top", col=col, parent=sw_piv)
    make_box("SteeringWheel_AudiBadge_Plate", size=(0.076, 0.008, 0.026),
             location=(0.0, -0.014, 0.002), bevel=0.004,
             mat_name="trim_black_matte", col=col, parent=sw_piv)
    make_audi_4rings(
        "SteeringWheel_AudiRings", r_outer=0.0098, r_inner=0.0076, depth=0.0045, pitch=0.0148,
        axis="Y", location=(0.0, -0.0185, 0.002), rotation=(0.0, 0.0, 0.0),
        col=col, parent=sw_piv, segments=22, back_bar=True, back_dir=1.0, back_depth=0.006,
    )
    # Красный спортивный шильдик у основания нижней спицы руля Audi
    make_box("SteeringWheel_SportBadge_Red", size=(0.024, 0.006, 0.012),
             location=(0.0, -0.008, -0.095), bevel=0.002,
             mat_name="badge_red", col=col, parent=sw_piv)

    # Педальный узел (3 педали + площадка отдыха левой ноги)
    for ptag, px, py, pz, pw, ph in [
        ("Clutch", -0.465, 0.720 + dy, 0.362, 0.052, 0.068),
        ("Brake",  -0.365, 0.720 + dy, 0.362, 0.058, 0.068),
        ("Gas",    -0.260, 0.745 + dy, 0.348, 0.044, 0.115),
    ]:
        make_box(f"Pedal_Pad_{ptag}", size=(pw, 0.014, ph),
                 location=(px, py, pz), rotation=(0.35, 0.0, 0.0), bevel=0.003,
                 mat_name="rubber_black", col=col, parent=parent)
        make_tube_along_points(f"Pedal_Arm_{ptag}",
                               [(px, py + 0.008, pz + 0.010), (px, 0.805 + dy, 0.580)],
                               radius=0.006, segments=8, samples=5,
                               mat_name="forged_steel", col=col, parent=parent)
    make_box("Driver_DeadPedal_Footrest", size=(0.082, 0.022, 0.205),
             location=(-0.585, 0.780 + dy, 0.376), rotation=(0.55, 0.0, 0.0), bevel=0.005,
             mat_name="trim_black_matte", col=col, parent=parent)
    return sw_piv


def _build_seats_with_headrest_posts(col, parent):
    """
    Передние спортивные кресла Audi A3 8L и задний диван 60/40 с вырезом под тоннель.
    ВСЕ 5 подголовников жёстко установлены на 10 хромированных штырях с втулками (0 висящих!).
    """
    dy = -0.122
    tilt_front = 0.22
    tilt_rear  = 0.25

    for side, tag in [(-1, "L"), (1, "R")]:
        sx = side * 0.365
        sy = -0.020 + dy
        for dx_r, rtag in [(-0.185, "In"), (0.185, "Out")]:
            z_fl = BS.eval_floorpan_z(sx + dx_r, sy) + 0.036
            make_box(f"Seat_Front_{tag}_Rail_{rtag}", size=(0.034, 0.44, 0.028),
                     location=(sx + dx_r, sy, z_fl + 0.012), bevel=0.004,
                     mat_name="chassis_black", col=col, parent=parent)
            make_box(f"Seat_Front_{tag}_Riser_{rtag}", size=(0.030, 0.34, 0.105),
                     location=(sx + dx_r, sy, z_fl + 0.078), bevel=0.004,
                     mat_name="chassis_black", col=col, parent=parent)

        _make_closed_sculpted_cushion(
            f"Seat_Front_{tag}_Cushion", width=0.515, length=0.495, thickness=0.118, bolster_h=0.038,
            mat_name="seat_bolster_dark", col=col, parent=parent,
            location=(sx, sy + 0.035, 0.378), rotation=(-0.06, 0.0, 0.0)
        )
        make_box(f"Seat_Front_{tag}_CushionCenterFabric", size=(0.285, 0.435, 0.016),
                 location=(sx, sy + 0.035, 0.436), rotation=(-0.06, 0.0, 0.0), bevel=0.006,
                 mat_name="seat_center_fabric", col=col, parent=parent)

        for dx_h, htag in [(-0.245, "In"), (0.245, "Out")]:
            make_box(f"Seat_Front_{tag}_ReclineHinge_{htag}", size=(0.028, 0.085, 0.120),
                     location=(sx + dx_h, sy - 0.185, 0.430), bevel=0.006,
                     mat_name="trim_black_matte", col=col, parent=parent)
        make_cylinder(f"Seat_Front_{tag}_ReclineWheel", radius=0.034, depth=0.022, segments=18,
                      axis="X", location=(sx - side * 0.265, sy - 0.185, 0.420),
                      mat_name="trim_black_matte", col=col, parent=parent)

        y_bk = sy - 0.235
        z_bk = 0.718
        _make_closed_sculpted_cushion(
            f"Seat_Front_{tag}_Backrest", width=0.495, length=0.605, thickness=0.115, bolster_h=0.044,
            mat_name="seat_bolster_dark", col=col, parent=parent,
            location=(sx, y_bk, z_bk), rotation=(-math.pi * 0.5 + tilt_front, 0.0, 0.0)
        )
        make_box(f"Seat_Front_{tag}_BackCenterFabric", size=(0.275, 0.016, 0.480),
                 location=(sx, y_bk + 0.056, z_bk), rotation=(tilt_front, 0.0, 0.0), bevel=0.006,
                 mat_name="seat_center_fabric", col=col, parent=parent)

        dy_u, dz_u = -math.sin(tilt_front), math.cos(tilt_front)
        p_top_bk = Vector((sx, y_bk + 0.292 * dy_u, z_bk + 0.292 * dz_u))
        for dx_p, ptag in [(-0.072, "L"), (0.072, "R")]:
            make_cylinder(f"Seat_Front_{tag}_HeadrestGrommet_{ptag}", radius=0.014, depth=0.018,
                          segments=14, axis="Z", location=p_top_bk + Vector((dx_p, 0.0, 0.0)),
                          rotation=(tilt_front, 0.0, 0.0), mat_name="trim_black_matte", col=col, parent=parent)
            make_cylinder(f"Seat_Front_{tag}_HeadrestPost_{ptag}", radius=0.0065, depth=0.182,
                          segments=12, axis="Z",
                          location=p_top_bk + Vector((dx_p, 0.032 * dy_u, 0.032 * dz_u)),
                          rotation=(tilt_front, 0.0, 0.0), mat_name="chrome", col=col, parent=parent)
        p_hr = p_top_bk + Vector((0.0, 0.108 * dy_u, 0.108 * dz_u))
        _make_closed_sculpted_cushion(
            f"Seat_Front_{tag}_Headrest", width=0.255, length=0.182, thickness=0.096, bolster_h=0.008,
            mat_name="seat_bolster_dark", col=col, parent=parent,
            location=p_hr, rotation=(-math.pi * 0.5 + tilt_front - 0.12, 0.0, 0.0)
        )

    # 2. Задний диван 60/40 с вырезом под тоннель + 3 задних подголовника на 6 штырях!
    y_rc = -0.695 + dy
    _make_closed_sculpted_cushion(
        "Seat_Rear_Bench_Cushion", width=1.280, length=0.475, thickness=0.132, bolster_h=0.022,
        mat_name="seat_bolster_dark", col=col, parent=parent,
        location=(0.0, y_rc, 0.418), rotation=(-0.05, 0.0, 0.0),
        tunnel_cut_world_y=y_rc
    )
    for rx_f, rtag in [(-0.37, "L"), (0.0, "C"), (0.37, "R")]:
        make_box(f"Seat_Rear_CushionFabric_{rtag}", size=(0.30 if rtag != "C" else 0.24, 0.40, 0.015),
                 location=(rx_f, y_rc, 0.482), rotation=(-0.05, 0.0, 0.0), bevel=0.006,
                 mat_name="seat_center_fabric", col=col, parent=parent)

    y_rb, z_rb = -0.945 + dy, 0.718
    for btag, bx, bw in [("Left60", -0.145, 0.735), ("Right40", 0.420, 0.475)]:
        _make_closed_sculpted_cushion(
            f"Seat_Rear_Backrest_{btag}", width=bw, length=0.545, thickness=0.110, bolster_h=0.016,
            mat_name="seat_bolster_dark", col=col, parent=parent,
            location=(bx, y_rb, z_rb), rotation=(-math.pi * 0.5 + tilt_rear, 0.0, 0.0)
        )
    make_box("Seat_Rear_CenterArmrest", size=(0.215, 0.026, 0.330),
             location=(0.0, y_rb + 0.052, z_rb - 0.035), rotation=(tilt_rear, 0.0, 0.0), bevel=0.008,
             mat_name="seat_bolster_dark", col=col, parent=parent)
    dy_r, dz_r = -math.sin(tilt_rear), math.cos(tilt_rear)
    for htag, hx, hw in [("L", -0.400, 0.242), ("C", 0.000, 0.212), ("R", 0.400, 0.242)]:
        p_rt = Vector((hx, y_rb + 0.262 * dy_r, z_rb + 0.262 * dz_r))
        for dx_p, ptag in [(-0.062, "L"), (0.062, "R")]:
            make_cylinder(f"Seat_Rear_HeadrestGrommet_{htag}_{ptag}", radius=0.013, depth=0.016,
                          segments=12, axis="Z", location=p_rt + Vector((dx_p, 0.0, 0.0)),
                          rotation=(tilt_rear, 0.0, 0.0), mat_name="trim_black_matte", col=col, parent=parent)
            make_cylinder(f"Seat_Rear_HeadrestPost_{htag}_{ptag}", radius=0.006, depth=0.160,
                          segments=10, axis="Z",
                          location=p_rt + Vector((dx_p, 0.025 * dy_r, 0.025 * dz_r)),
                          rotation=(tilt_rear, 0.0, 0.0), mat_name="chrome", col=col, parent=parent)
        p_rhr = p_rt + Vector((0.0, 0.092 * dy_r, 0.092 * dz_r))
        _make_closed_sculpted_cushion(
            f"Seat_Rear_Headrest_{htag}", width=hw, length=0.160, thickness=0.086, bolster_h=0.006,
            mat_name="seat_bolster_dark", col=col, parent=parent,
            location=p_rhr, rotation=(-math.pi * 0.5 + tilt_rear - 0.14, 0.0, 0.0)
        )

    for side, tag in [(-1, "L"), (1, "R")]:
        make_tube_along_points(f"Seatbelt_Front_{tag}",
                               [(side * 0.655, S.Y_B_PILLAR - 0.01, 1.16),
                                (side * 0.675, S.Y_B_PILLAR - 0.01, 0.42)],
                               radius=0.008, segments=6, samples=6,
                               mat_name="seatbelt_black", col=col, parent=parent)
        make_box(f"Seatbelt_UpperAnchor_{tag}", size=(0.024, 0.034, 0.044),
                 location=(side * 0.658, S.Y_B_PILLAR - 0.01, 1.16), bevel=0.004,
                 mat_name="trim_black_matte", col=col, parent=parent)
        make_box(f"Seatbelt_Buckle_Front_{tag}", size=(0.024, 0.044, 0.072),
                 location=(side * 0.130, -0.145 + dy, 0.450), bevel=0.004,
                 mat_name="trim_black_matte", col=col, parent=parent)


def _build_headliner_and_hatch_trunk(col, parent):
    """
    Потолок хэтчбека Audi A3 8L до 5-й двери (Y=-1.630) с вырезом под люк +
    багажник 5-дверного хэтчбека (350 л) с открытой нишей 16" 5-спицевой запаски Audi (Y=-1.565),
    домкратом, ключом, боковыми стенками и опорами съёмной полки багажника!
    """
    def make_hl_patch(name, x0, x1, y0, y1, nx=10, ny=8):
        g = []
        for iy in range(ny):
            y = y0 + (y1 - y0) * iy / (ny - 1)
            xr, _, _ = BS.eval_greenhouse_rail(y)
            xr_in = xr - 0.064
            row = []
            for ix in range(nx):
                u = ix / (nx - 1)
                xa = math.copysign(xr_in, x0) if abs(x0) > 0.44 else x0
                xb = math.copysign(xr_in, x1) if abs(x1) > 0.44 else x1
                x = xa + (xb - xa) * u
                row.append(Vector((x, y, BS.eval_roof_z(x, y) - 0.030)))
            g.append(row)
        o = create_mesh_object(name, build_grid_bmesh(g), mat_name="headliner_grey",
                               col=col, parent=parent, smooth=True)
        add_solidify(o, thickness=0.008, offset=-1.0)
        return o

    # Люк: X in [-0.32, +0.32], Y in [-0.38, +0.01]
    make_hl_patch("Headliner_Front",  -0.54,  0.54,  0.012,  0.098, nx=16, ny=5)
    make_hl_patch("Headliner_Rear",   -0.54,  0.54, -1.628, -0.382, nx=16, ny=14)
    make_hl_patch("Headliner_Side_L", -0.54, -0.322, -0.380, 0.010, nx=5, ny=10)
    make_hl_patch("Headliner_Side_R",  0.322,  0.54, -0.380, 0.010, nx=5, ny=10)

    make_tube_along_points("Rearview_Mirror_Stalk",
                           [(0.0, 0.095, 1.375), (0.0, 0.145, 1.262)],
                           radius=0.007, segments=8, samples=4, mat_name="trim_black_matte", col=col, parent=parent)
    make_box("Rearview_Mirror_Housing", size=(0.212, 0.028, 0.055),
             location=(0.0, 0.155, 1.262), bevel=0.008, mat_name="trim_black_matte", col=col, parent=parent)
    make_box("Rearview_Mirror_Glass", size=(0.198, 0.005, 0.043),
             location=(0.0, 0.139, 1.262), mat_name="mirror_chrome", col=col, parent=parent)
    for side, tag in [(-1, "L"), (1, "R")]:
        make_box(f"SunVisor_{tag}", size=(0.33, 0.132, 0.016),
                 location=(side * 0.295, 0.045, 1.368), rotation=(0.14, 0.0, 0.0), bevel=0.006,
                 mat_name="headliner_grey", col=col, parent=parent)
        for yr_g, gtag in [(-0.18, "Front"), (-0.84, "Rear")]:
            make_box(f"Roof_GrabHandle_{gtag}_{tag}", size=(0.022, 0.150, 0.025),
                     location=(side * 0.502, yr_g, 1.368), bevel=0.006,
                     mat_name="headliner_grey", col=col, parent=parent)
    make_box("Interior_DomeLight_Front", size=(0.142, 0.082, 0.014),
             location=(0.0, 0.032, 1.384), bevel=0.004, mat_name="interior_light_grey", col=col, parent=parent)
    make_box("Interior_DomeLight_Rear", size=(0.110, 0.052, 0.014),
             location=(0.0, -0.820, 1.390), bevel=0.004, mat_name="interior_light_grey", col=col, parent=parent)

    # БАГАЖНИК 5-ДВЕРНОГО ХЭТЧБЕКА AUDI A3 8L (350 Л): обрамление пола вокруг открытой ниши 16" запаски (Y=-1.565)!
    make_box("Trunk_Hatch_FloorFront", size=(1.04, 0.24, 0.018),
             location=(0.0, -1.21, 0.532), bevel=0.005,
             mat_name="trunk_carpet", col=col, parent=parent)
    for side_f, ftag in [(-1, "L"), (1, "R")]:
        make_box(f"Trunk_Hatch_FloorSide_{ftag}", size=(0.24, 0.72, 0.018),
                 location=(side_f * 0.43, -1.56, 0.532), bevel=0.005,
                 mat_name="trunk_carpet", col=col, parent=parent)
    make_box("Trunk_Hatch_FloorRearLip", size=(1.02, 0.08, 0.018),
             location=(0.0, -1.915, 0.532), bevel=0.005,
             mat_name="trunk_carpet", col=col, parent=parent)
    for tx, ty, ttag in [(-0.46, -1.24, "FL"), (0.46, -1.24, "FR"), (-0.46, -1.89, "RL"), (0.46, -1.89, "RR")]:
        make_box(f"Trunk_TieDownLoop_{ttag}", size=(0.026, 0.040, 0.014),
                 location=(tx, ty, 0.545), bevel=0.003, mat_name="chrome", col=col, parent=parent)

    # Боковые стенки багажника хэтчбека + кожухи задних арок + опоры полки багажника!
    for side, tag in [(-1, "L"), (1, "R")]:
        make_box(f"Trunk_SideTrim_Lower_{tag}", size=(0.084, 0.74, 0.365),
                 location=(side * 0.555, -1.52, 0.715), bevel=0.016,
                 mat_name="trunk_carpet", col=col, parent=parent)
        make_box(f"Trunk_WheelArch_CarpetCover_{tag}", size=(0.140, 0.46, 0.245),
                 location=(side * 0.510, -1.33, 0.658), bevel=0.034,
                 mat_name="trunk_carpet", col=col, parent=parent)
        make_box(f"Trunk_ParcelShelf_SideSupport_{tag}", size=(0.078, 0.64, 0.028),
                 location=(side * 0.545, -1.49, 0.892), bevel=0.006,
                 mat_name="interior_grey_plastic", col=col, parent=parent)
    make_cylinder("Trunk_12V_PowerSocket", radius=0.015, depth=0.024, segments=16,
                  axis="X", location=(0.510, -1.78, 0.810),
                  mat_name="trim_black_matte", col=col, parent=parent)

    # Органайзер с ромбическим домкратом и баллонным ключом внутри 16" запаски (Y=-1.565!)
    make_hollow_cylinder("SpareWheel_FoamToolTray", r_outer=0.165, r_inner=0.045, depth=0.082,
                         segments=22, axis="Z", location=(0.0, S.Y_SPARE_WELL, 0.368),
                         mat_name="trim_black_matte", col=col, parent=parent)
    make_box("Spare_ScissorJack", size=(0.052, 0.22, 0.042),
             location=(-0.055, S.Y_SPARE_WELL, 0.382), bevel=0.006,
             mat_name="chassis_black", col=col, parent=parent)
    make_tube_along_points("Spare_LugWrench",
                           [(0.055, S.Y_SPARE_WELL - 0.075, 0.368),
                            (0.055, S.Y_SPARE_WELL + 0.085, 0.368),
                            (0.095, S.Y_SPARE_WELL + 0.105, 0.368)],
                           radius=0.0075, segments=8, samples=8, mat_name="machined_steel", col=col, parent=parent)


def build_interior(root_parent):
    """Собирает весь салон Audi A3 8L с красной подсветкой и багажник хэтчбека, возвращает пивот руля."""
    col = get_or_create_collection("10_Interior_Cabin_Trunk")
    _build_floor_carpet_and_mats(col, root_parent)
    sw_piv = _build_dashboard_console_steering(col, root_parent)
    _build_seats_with_headrest_posts(col, root_parent)
    _build_headliner_and_hatch_trunk(col, root_parent)
    return sw_piv
