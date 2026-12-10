# -*- coding: utf-8 -*-
"""
Полный салон и багажник 5-дверного хэтчбека VW Polo III (6N, 1998):
- Единый ковёр пола A03 строго на +32 мм выше днища + 4 коврика;
- Классическое прямолинейное торпедо Polo 6N, зелёная приборка 1.9 SDI (0..200 км/ч),
  центральная консоль с VW Beta IV и 3 поворотными ручками печки, 4-спицевый руль Polo 6N, 3 педали;
- Два передних кресла и задний диван 60/40 с 5 подголовниками на 10 штырях (0 висящих!);
- Потолок с вырезом под люк, зеркало, козырьки, 4 ручки, компактный багажник хэтчбека (245 л)
  с открытой нишей 14" запаски, домкратом и съёмной задней полкой хэтчбека!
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
                                  tunnel_cut_world_y=None):
    """Замкнутая 3D-подушка/спинка сиденья со сглаженными боковыми валиками."""
    nx, ny = 14, 12
    hw, hl, ht = width * 0.5, length * 0.5, thickness * 0.5
    bm = bmesh.new()
    top_v = [[None] * nx for _ in range(ny)]
    bot_v = [[None] * nx for _ in range(ny)]

    for iy in range(ny):
        v = -1.0 + 2.0 * iy / (ny - 1)
        y_l = v * hl
        for ix in range(nx):
            u = -1.0 + 2.0 * ix / (nx - 1)
            x_l = u * hw
            edge_k = max(0.0, 1.0 - (u ** 4) * 0.55 - (v ** 4) * 0.55)
            bolst = bolster_h * (max(0.0, (abs(u) - 0.50) / 0.50) ** 1.35) * (1.0 - 0.35 * (v * v))
            z_top = ht * (0.68 + 0.32 * edge_k) + bolst
            z_bot = -ht * (0.72 + 0.28 * edge_k)
            if tunnel_cut_world_y is not None:
                wx = location[0] + x_l
                wy = tunnel_cut_world_y + y_l
                z_fl = BS.eval_floorpan_z(wx, wy) + 0.044
                z_bot = max(z_bot, z_fl - location[2])
            top_v[iy][ix] = bm.verts.new(Vector((x_l, y_l, z_top)))
            bot_v[iy][ix] = bm.verts.new(Vector((x_l, y_l, z_bot)))

    for iy in range(ny - 1):
        for ix in range(nx - 1):
            bm.faces.new((top_v[iy][ix], top_v[iy][ix + 1], top_v[iy + 1][ix + 1], top_v[iy + 1][ix]))
            bm.faces.new((bot_v[iy][ix], bot_v[iy + 1][ix], bot_v[iy + 1][ix + 1], bot_v[iy][ix + 1]))
    for ix in range(nx - 1):
        bm.faces.new((top_v[0][ix], bot_v[0][ix], bot_v[0][ix + 1], top_v[0][ix + 1]))
        bm.faces.new((top_v[-1][ix + 1], bot_v[-1][ix + 1], bot_v[-1][ix], top_v[-1][ix]))
    for iy in range(ny - 1):
        bm.faces.new((top_v[iy + 1][0], bot_v[iy + 1][0], bot_v[iy][0], top_v[iy][0]))
        bm.faces.new((top_v[iy][-1], bot_v[iy][-1], bot_v[iy + 1][-1], top_v[iy + 1][-1]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj = create_mesh_object(name, bm, mat_name=mat_name, col=col, parent=parent,
                             smooth=True, edge_split_deg=None, location=location, rotation=rotation)
    add_subsurf(obj, 1, 1)
    assign_planar_uv(obj.data, axis="Z")
    return obj


def _build_floor_carpet_and_mats(col, parent):
    """Формованный ковёр пола Polo 6N на +32 мм выше BS.eval_floorpan_z + 4 коврика."""
    nx, ny = 22, 22
    grid = []
    for iy in range(ny):
        y = -1.04 + (0.68 - (-1.04)) * iy / (ny - 1)
        x_lim = BS.eval_x_sill(y) - 0.084
        row = []
        for ix in range(nx):
            x = -x_lim + 2.0 * x_lim * ix / (nx - 1)
            z = BS.eval_floorpan_z(x, y) + 0.032
            row.append(Vector((x, y, z)))
        grid.append(row)
    create_mesh_object("Interior_Floor_Carpet", build_grid_bmesh(grid),
                       mat_name="carpet_anthracite", col=col, parent=parent, smooth=True)

    for mtag, mx, my, mw, ml in [
        ("FL", -0.34, 0.28, 0.36, 0.44),
        ("FR",  0.34, 0.28, 0.36, 0.44),
        ("RL", -0.34, -0.46, 0.34, 0.34),
        ("RR",  0.34, -0.46, 0.34, 0.34),
    ]:
        z_m = BS.eval_floorpan_z(mx, my) + 0.042
        make_box(f"Floor_Mat_{mtag}", size=(mw, ml, 0.008),
                 location=(mx, my, z_m), bevel=0.003,
                 mat_name="seat_bolster_dark", col=col, parent=parent)


def _build_dashboard_console_steering(col, parent):
    """
    Классическое торпедо VW Polo III (6N, 1998):
    - ровная верхняя панель с козырьком приборки и вещевой полкой перед пассажиром;
    - зелёная приборка Polo 6N 1.9 SDI;
    - центральная консоль с VW Beta IV и 3 поворотными ручками печки;
    - классический 4-спицевый руль VW Polo 6N + 3 педали!
    """
    dy = -0.175  # сдвиг салона Polo 6N под Y_COWL = 0.725!

    # 1. Скульптурная верхняя панель торпедо Polo 6N (Y = 0.325..0.700)
    nx, ny = 22, 10
    g_dash = []
    for iy in range(ny):
        ty = iy / (ny - 1)
        y = (0.872 + dy) - ty * (0.872 - 0.500)
        row = []
        for ix in range(nx):
            u = -1.0 + 2.0 * ix / (nx - 1)
            x = u * 0.655
            z = 0.838 - 0.028 * (ty ** 1.35) + 0.010 * (1.0 - u * u)
            if -0.52 < x < -0.11 and ty > 0.20:
                k_hood = math.sin(max(0.0, min(1.0, (x + 0.52) / 0.41)) * math.pi)
                z += 0.062 * (k_hood ** 0.80) * math.sin(min(1.0, (ty - 0.20) / 0.80) * math.pi * 0.65)
            row.append(Vector((x, y, z)))
        g_dash.append(row)
    dash_o = create_mesh_object("Dashboard_Upper_SoftPad",
                                build_grid_bmesh(g_dash, flange_depth=0.020, flange_dir=(0, 0, -1)),
                                mat_name="interior_dash_top", col=col, parent=parent,
                                smooth=True, edge_split_deg=50.0)
    add_subsurf(dash_o, 1, 1)

    make_box("Dashboard_Lower_Left", size=(0.52, 0.28, 0.165),
             location=(-0.385, 0.675 + dy, 0.648), bevel=0.014,
             mat_name="interior_dash_top", col=col, parent=parent)
    make_box("Dashboard_Lower_Right", size=(0.52, 0.28, 0.185),
             location=(0.385, 0.675 + dy, 0.695), bevel=0.014,
             mat_name="interior_dash_top", col=col, parent=parent)
    make_box("Dashboard_Glovebox_Door", size=(0.42, 0.030, 0.140),
             location=(0.38, 0.546 + dy, 0.654), rotation=(-0.15, 0.0, 0.0), bevel=0.008,
             mat_name="interior_dash_top", col=col, parent=parent)
    make_box("Dashboard_Glovebox_Handle", size=(0.070, 0.016, 0.020),
             location=(0.24, 0.526 + dy, 0.698), bevel=0.004,
             mat_name="trim_black_matte", col=col, parent=parent)
    for side, tag in [(-1, "L"), (1, "R")]:
        make_box(f"Dashboard_SideEndCap_{tag}", size=(0.020, 0.32, 0.205),
                 location=(side * 0.652, 0.68 + dy, 0.712), bevel=0.010,
                 mat_name="interior_dash_top", col=col, parent=parent)
        make_box(f"Dashboard_SideVent_{tag}", size=(0.098, 0.026, 0.056),
                 location=(side * 0.560, 0.505 + dy, 0.765), bevel=0.005,
                 mat_name="trim_black_matte", col=col, parent=parent)

    # Переключатель света Polo 6N слева от руля
    make_box("Headlight_Switch_Bezel", size=(0.082, 0.022, 0.062),
             location=(-0.545, 0.515 + dy, 0.672), bevel=0.005,
             mat_name="trim_black_matte", col=col, parent=parent)
    make_cylinder("Headlight_Switch_RotaryKnob", radius=0.018, depth=0.022, segments=20,
                  axis="Y", location=(-0.550, 0.498 + dy, 0.672), bevel=0.003,
                  mat_name="trim_black_matte", col=col, parent=parent)

    # 2. ПРИБОРНАЯ ПАНЕЛЬ VW POLO 6N2 (СИНЕ-КРАСНАЯ ПОДСВЕТКА + 2 ГЛУБОКИХ КРУГЛЫХ КОЛОДЦА В СТИЛЕ LUPO!)
    x_cl = -0.315
    make_box("GaugeCluster_RecessBack", size=(0.315, 0.058, 0.128),
             location=(x_cl, 0.538 + dy, 0.782), bevel=0.008,
             mat_name="trim_black_matte", col=col, parent=parent)
    # 2 культовых круглых козырька-колодца Polo 6N2 с тонкими хромированными ободками!
    for dx_pod, ptag in [(-0.088, "LeftTach"), (0.088, "RightSpeed")]:
        make_hollow_cylinder(f"GaugePod_Tube_6N2_{ptag}", r_outer=0.058, r_inner=0.048, depth=0.056,
                             segments=32, axis="Y", location=(x_cl + dx_pod, 0.482 + dy, 0.780),
                             rotation=(-0.16, 0.0, 0.0), mat_name="interior_dash_top", col=col, parent=parent)
        make_hollow_cylinder(f"GaugePod_ChromeRing_6N2_{ptag}", r_outer=0.051, r_inner=0.0465, depth=0.008,
                             segments=32, axis="Y", location=(x_cl + dx_pod, 0.454 + dy, 0.784),
                             rotation=(-0.16, 0.0, 0.0), mat_name="chrome", col=col, parent=parent)
    make_box("GaugeCluster_TopBridge_6N2", size=(0.140, 0.082, 0.022),
             location=(x_cl, 0.486 + dy, 0.832), rotation=(0.08, 0.0, 0.0), bevel=0.008,
             mat_name="interior_dash_top", col=col, parent=parent)
    gc_face = make_box("GaugeCluster_Face_Polo6N2Blue", size=(0.288, 0.006, 0.108),
                       location=(x_cl, 0.496 + dy, 0.780), rotation=(-0.18, 0.0, 0.0),
                       mat_name="gauge_cluster", col=col, parent=parent)
    assign_planar_uv(gc_face.data, axis="Y", flip_x=False, flip_y=False)

    # 3. ЦЕНТРАЛЬНАЯ КОНСОЛЬ POLO 6N2 (VW Gamma V + CD-плеер + цифровой Climatronic с сине-красной подсветкой!)
    make_box("CenterConsole_Frame_6N2", size=(0.232, 0.064, 0.340),
             location=(0.0, 0.502 + dy, 0.646), rotation=(-0.18, 0.0, 0.0), bevel=0.008,
             mat_name="trim_black_matte", col=col, parent=parent)
    for dx_v, vtag in [(-0.052, "L"), (0.052, "R")]:
        make_box(f"Center_AirVent_{vtag}", size=(0.092, 0.026, 0.056),
                 location=(dx_v, 0.488 + dy, 0.780), rotation=(-0.18, 0.0, 0.0), bevel=0.004,
                 mat_name="trim_black_matte", col=col, parent=parent)
    make_box("Center_ButtonRow_Strip", size=(0.188, 0.020, 0.026),
             location=(0.0, 0.478 + dy, 0.724), rotation=(-0.18, 0.0, 0.0), bevel=0.003,
             mat_name="trim_black_matte", col=col, parent=parent)
    make_box("Hazard_Button_Red", size=(0.030, 0.016, 0.020),
             location=(0.0, 0.470 + dy, 0.724), rotation=(-0.18, 0.0, 0.0), bevel=0.002,
             mat_name="door_warning_red", col=col, parent=parent)
    rad = make_box("Radio_VW_GammaV_CD", size=(0.186, 0.022, 0.094),
                   location=(0.0, 0.466 + dy, 0.656), rotation=(-0.18, 0.0, 0.0), bevel=0.003,
                   mat_name="gamma_radio", col=col, parent=parent)
    assign_planar_uv(rad.data, axis="Y", flip_x=False, flip_y=False)
    htr = make_box("Climatronic_Panel_6N2", size=(0.186, 0.024, 0.058),
                   location=(0.0, 0.449 + dy, 0.572), rotation=(-0.18, 0.0, 0.0), bevel=0.003,
                   mat_name="climatronic_screen", col=col, parent=parent)
    assign_planar_uv(htr.data, axis="Y", flip_x=False, flip_y=False)

    # 4. Тоннель пола + рычаг 5-МКПП 085 + ручник!
    g_tun = []
    for iy in range(10):
        y = 0.36 - iy * (0.36 - (-0.54)) / 9.0
        z_fl = BS.eval_floorpan_z(0.105, y) + 0.036
        z_top = 0.415 if y > -0.05 else 0.398
        g_tun.append([
            Vector((-0.108, y, z_fl)),
            Vector((-0.096, y, z_top)),
            Vector(( 0.096, y, z_top)),
            Vector(( 0.108, y, z_fl)),
        ])
    create_mesh_object("CenterConsole_Tunnel_Housing", build_grid_bmesh(g_tun, closed_v=False),
                       mat_name="interior_grey_plastic", col=col, parent=parent,
                       smooth=True, edge_split_deg=42.0)

    y_sh = 0.115
    make_box("Shifter_Base_Bezel", size=(0.116, 0.135, 0.012),
             location=(0.0, y_sh, 0.420), bevel=0.004,
             mat_name="trim_black_matte", col=col, parent=parent)
    g_boot = []
    for (zb, rx_b, ry_b) in [
        (0.420, 0.052, 0.060), (0.448, 0.040, 0.046),
        (0.476, 0.032, 0.036), (0.504, 0.020, 0.022), (0.532, 0.012, 0.013),
    ]:
        g_boot.append([Vector((rx_b * math.cos(2.0 * math.pi * k / 20),
                               y_sh + ry_b * math.sin(2.0 * math.pi * k / 20), zb)) for k in range(20)])
    create_mesh_object("Shifter_Leather_Boot", build_grid_bmesh(g_boot, closed_v=True),
                       mat_name="black_leather", col=col, parent=parent, smooth=True)
    make_cylinder("Shifter_Stalk_Chrome", radius=0.0075, depth=0.038, segments=12,
                  axis="Z", location=(0.0, y_sh, 0.542),
                  mat_name="chrome", col=col, parent=parent)
    make_cylinder("Shifter_Knob_5Speed", radius=0.025, depth=0.048, segments=22,
                  axis="Z", location=(0.0, y_sh, 0.576), bevel=0.018,
                  mat_name="black_leather", col=col, parent=parent)
    make_tube_along_points("Handbrake_Lever_Leather",
                           [(-0.042, -0.18, 0.410), (-0.042, -0.02, 0.468)],
                           radius=0.014, segments=12, samples=6,
                           mat_name="black_leather", col=col, parent=parent)
    make_cylinder("Handbrake_ReleaseButton", radius=0.0075, depth=0.014, segments=12,
                  axis="Y", location=(-0.042, -0.012, 0.470),
                  mat_name="chrome", col=col, parent=parent)

    # 5. РУЛЕВАЯ КОЛОНКА + КЛАССИЧЕСКИЙ 4-СПИЦЕВЫЙ РУЛЬ VW POLO 6N + 3 ПЕДАЛИ!
    col_tilt = math.radians(-22.0)
    make_box("SteeringColumn_Shroud", size=(0.098, 0.200, 0.090),
             location=(x_cl, 0.440 + dy, 0.720), rotation=(col_tilt, 0.0, 0.0), bevel=0.012,
             mat_name="trim_black_matte", col=col, parent=parent)
    for side_s, stag in [(-1, "TurnSignal"), (1, "Wipers")]:
        make_tube_along_points(f"SteeringStalk_{stag}",
                               [(x_cl + side_s * 0.044, 0.395 + dy, 0.742),
                                (x_cl + side_s * 0.135, 0.388 + dy, 0.764)],
                               radius=0.0065, segments=8, samples=5,
                               mat_name="trim_black_matte", col=col, parent=parent)

    sw_piv = make_empty("SteeringWheel_Pivot", location=(x_cl, 0.315 + dy, 0.772),
                        rotation=(col_tilt, 0.0, 0.0), col=col, parent=parent, size=0.025)
    n_rim = 36
    rim_pts = [Vector((0.180 * math.cos(2.0 * math.pi * k / n_rim), 0.0, 0.180 * math.sin(2.0 * math.pi * k / n_rim)))
               for k in range(n_rim)]
    make_tube_along_points("SteeringWheel_Rim_Polo6N", rim_pts, radius=0.0155, segments=12,
                           samples=n_rim, closed=True, mat_name="black_leather", col=col, parent=sw_piv)
    # 3 спортивные спицы руля VW Polo 6N2 (9:00, 3:00, 6:00) + круглая спортивная подушка Airbag!
    for sp_tag, p_end in [
        ("L", (-0.172, 0.0, -0.006)), ("R", (0.172, 0.0, -0.006)), ("B", (0.0, 0.0, -0.170)),
    ]:
        make_tube_along_points(f"SteeringWheel_Spoke6N2_{sp_tag}",
                               [(0.0, 0.018, -0.006), p_end],
                               radius=0.017, segments=10, samples=5,
                               mat_name="black_leather", col=col, parent=sw_piv)
    make_cylinder("SteeringWheel_Airbag_Hub6N2", radius=0.068, depth=0.048, segments=28,
                  axis="Y", location=(0.0, 0.010, -0.006), bevel=0.014,
                  mat_name="interior_dash_top", col=col, parent=sw_piv)
    make_hollow_cylinder("SteeringWheel_VW_Ring", r_outer=0.025, r_inner=0.021, depth=0.006,
                         segments=24, axis="Y", location=(0.0, -0.016, -0.006),
                         mat_name="chrome", col=col, parent=sw_piv)

    for ptag, px, py, pz, pw, ph in [
        ("Clutch", -0.435, 0.550, 0.352, 0.048, 0.064),
        ("Brake",  -0.340, 0.550, 0.352, 0.054, 0.064),
        ("Gas",    -0.242, 0.575, 0.338, 0.042, 0.108),
    ]:
        make_box(f"Pedal_Pad_{ptag}", size=(pw, 0.013, ph),
                 location=(px, py, pz), rotation=(0.35, 0.0, 0.0), bevel=0.003,
                 mat_name="rubber_black", col=col, parent=parent)
        make_tube_along_points(f"Pedal_Arm_{ptag}",
                               [(px, py + 0.002, pz + 0.004), (px, 0.640, 0.600)],
                               radius=0.0055, segments=8, samples=5,
                               mat_name="forged_steel", col=col, parent=parent)
    make_box("Driver_DeadPedal_Footrest", size=(0.075, 0.020, 0.190),
             location=(-0.545, 0.605, 0.365), rotation=(0.55, 0.0, 0.0), bevel=0.005,
             mat_name="trim_black_matte", col=col, parent=parent)

    return sw_piv


def _build_seats_with_headrest_posts(col, parent):
    """Передние кресла Polo 6N и задний диван 60/40 с 5 подголовниками на 10 штырях (0 висящих!)."""
    tilt_front = 0.22
    tilt_rear  = 0.24

    for side, tag in [(-1, "L"), (1, "R")]:
        sx = side * 0.340
        sy = -0.145
        for dx_r, rtag in [(-0.172, "In"), (0.172, "Out")]:
            z_fl = BS.eval_floorpan_z(sx + dx_r, sy) + 0.036
            make_box(f"Seat_Front_{tag}_Rail_{rtag}", size=(0.032, 0.42, 0.026),
                     location=(sx + dx_r, sy, z_fl + 0.012), bevel=0.004,
                     mat_name="chassis_black", col=col, parent=parent)
            make_box(f"Seat_Front_{tag}_Riser_{rtag}", size=(0.028, 0.32, 0.098),
                     location=(sx + dx_r, sy, z_fl + 0.072), bevel=0.004,
                     mat_name="chassis_black", col=col, parent=parent)

        _make_closed_sculpted_cushion(
            f"Seat_Front_{tag}_Cushion", width=0.480, length=0.470, thickness=0.112, bolster_h=0.032,
            mat_name="seat_bolster_dark", col=col, parent=parent,
            location=(sx, sy + 0.030, 0.366), rotation=(-0.06, 0.0, 0.0)
        )
        make_box(f"Seat_Front_{tag}_CushionCenterFabric", size=(0.265, 0.410, 0.015),
                 location=(sx, sy + 0.030, 0.422), rotation=(-0.06, 0.0, 0.0), bevel=0.006,
                 mat_name="seat_center_fabric", col=col, parent=parent)

        for dx_h, htag in [(-0.228, "In"), (0.228, "Out")]:
            make_box(f"Seat_Front_{tag}_ReclineHinge_{htag}", size=(0.026, 0.080, 0.115),
                     location=(sx + dx_h, sy - 0.175, 0.418), bevel=0.006,
                     mat_name="trim_black_matte", col=col, parent=parent)

        y_bk = sy - 0.225
        z_bk = 0.702
        _make_closed_sculpted_cushion(
            f"Seat_Front_{tag}_Backrest", width=0.465, length=0.585, thickness=0.108, bolster_h=0.038,
            mat_name="seat_bolster_dark", col=col, parent=parent,
            location=(sx, y_bk, z_bk), rotation=(-math.pi * 0.5 + tilt_front, 0.0, 0.0)
        )
        make_box(f"Seat_Front_{tag}_BackCenterFabric", size=(0.258, 0.015, 0.465),
                 location=(sx, y_bk + 0.052, z_bk), rotation=(tilt_front, 0.0, 0.0), bevel=0.006,
                 mat_name="seat_center_fabric", col=col, parent=parent)

        dy_u, dz_u = -math.sin(tilt_front), math.cos(tilt_front)
        p_top_bk = Vector((sx, y_bk + 0.282 * dy_u, z_bk + 0.282 * dz_u))
        for dx_p, ptag in [(-0.068, "L"), (0.068, "R")]:
            make_cylinder(f"Seat_Front_{tag}_HeadrestGrommet_{ptag}", radius=0.013, depth=0.018,
                          segments=14, axis="Z", location=p_top_bk + Vector((dx_p, 0.0, 0.0)),
                          rotation=(tilt_front, 0.0, 0.0), mat_name="trim_black_matte", col=col, parent=parent)
            make_cylinder(f"Seat_Front_{tag}_HeadrestPost_{ptag}", radius=0.0062, depth=0.175,
                          segments=12, axis="Z",
                          location=p_top_bk + Vector((dx_p, 0.030 * dy_u, 0.030 * dz_u)),
                          rotation=(tilt_front, 0.0, 0.0), mat_name="chrome", col=col, parent=parent)
        p_hr = p_top_bk + Vector((0.0, 0.105 * dy_u, 0.105 * dz_u))
        _make_closed_sculpted_cushion(
            f"Seat_Front_{tag}_Headrest", width=0.242, length=0.175, thickness=0.092, bolster_h=0.008,
            mat_name="seat_bolster_dark", col=col, parent=parent,
            location=p_hr, rotation=(-math.pi * 0.5 + tilt_front - 0.12, 0.0, 0.0)
        )

    # Задний диван 60/40 Polo 6N + 3 подголовника на 6 штырях
    _make_closed_sculpted_cushion(
        "Seat_Rear_Bench_Cushion", width=1.180, length=0.440, thickness=0.125, bolster_h=0.020,
        mat_name="seat_bolster_dark", col=col, parent=parent,
        location=(0.0, -0.825, 0.405), rotation=(-0.05, 0.0, 0.0),
        tunnel_cut_world_y=-0.825
    )
    for rx_f, rtag in [(-0.34, "L"), (0.0, "C"), (0.34, "R")]:
        make_box(f"Seat_Rear_CushionFabric_{rtag}", size=(0.28 if rtag != "C" else 0.22, 0.37, 0.015),
                 location=(rx_f, -0.825, 0.466), rotation=(-0.05, 0.0, 0.0), bevel=0.006,
                 mat_name="seat_center_fabric", col=col, parent=parent)

    y_rb, z_rb = -1.060, 0.695
    for btag, bx, bw in [("Left60", -0.135, 0.680), ("Right40", 0.388, 0.435)]:
        _make_closed_sculpted_cushion(
            f"Seat_Rear_Backrest_{btag}", width=bw, length=0.525, thickness=0.104, bolster_h=0.015,
            mat_name="seat_bolster_dark", col=col, parent=parent,
            location=(bx, y_rb, z_rb), rotation=(-math.pi * 0.5 + tilt_rear, 0.0, 0.0)
        )
    dy_r, dz_r = -math.sin(tilt_rear), math.cos(tilt_rear)
    for htag, hx, hw in [("L", -0.365, 0.228), ("C", 0.000, 0.198), ("R", 0.365, 0.228)]:
        p_rt = Vector((hx, y_rb + 0.252 * dy_r, z_rb + 0.252 * dz_r))
        for dx_p, ptag in [(-0.058, "L"), (0.058, "R")]:
            make_cylinder(f"Seat_Rear_HeadrestGrommet_{htag}_{ptag}", radius=0.012, depth=0.016,
                          segments=12, axis="Z", location=p_rt + Vector((dx_p, 0.0, 0.0)),
                          rotation=(tilt_rear, 0.0, 0.0), mat_name="trim_black_matte", col=col, parent=parent)
            make_cylinder(f"Seat_Rear_HeadrestPost_{htag}_{ptag}", radius=0.0058, depth=0.155,
                          segments=10, axis="Z",
                          location=p_rt + Vector((dx_p, 0.024 * dy_r, 0.024 * dz_r)),
                          rotation=(tilt_rear, 0.0, 0.0), mat_name="chrome", col=col, parent=parent)
        p_rhr = p_rt + Vector((0.0, 0.090 * dy_r, 0.090 * dz_r))
        _make_closed_sculpted_cushion(
            f"Seat_Rear_Headrest_{htag}", width=hw, length=0.155, thickness=0.084, bolster_h=0.006,
            mat_name="seat_bolster_dark", col=col, parent=parent,
            location=p_rhr, rotation=(-math.pi * 0.5 + tilt_rear - 0.14, 0.0, 0.0)
        )

    for side, tag in [(-1, "L"), (1, "R")]:
        make_tube_along_points(f"Seatbelt_Front_{tag}",
                               [(side * 0.652, S.Y_B_PILLAR - 0.01, 1.15),
                                (side * 0.718, S.Y_B_PILLAR - 0.01, 0.34)],
                               radius=0.0075, segments=6, samples=6,
                               mat_name="seatbelt_black", col=col, parent=parent)
        make_box(f"Seatbelt_UpperAnchor_{tag}", size=(0.022, 0.032, 0.040),
                 location=(side * 0.652, S.Y_B_PILLAR - 0.01, 1.15), bevel=0.004,
                 mat_name="trim_black_matte", col=col, parent=parent)
        make_box(f"Seatbelt_Buckle_Front_{tag}", size=(0.022, 0.042, 0.068),
                 location=(side * 0.120, -0.265, 0.435), bevel=0.004,
                 mat_name="trim_black_matte", col=col, parent=parent)


def _build_headliner_and_hatch_trunk(col, parent):
    """Потолок хэтчбека VW Polo 6N до 5-й двери (Y=-1.495) с вырезом под люк + компактный багажник (245 л)!"""
    def make_hl_patch(name, x0, x1, y0, y1, nx=10, ny=8):
        g = []
        for iy in range(ny):
            y = y0 + (y1 - y0) * iy / (ny - 1)
            xr, _, _ = BS.eval_greenhouse_rail(y)
            xr_in = xr - 0.062
            row = []
            for ix in range(nx):
                u = ix / (nx - 1)
                xa = math.copysign(xr_in, x0) if abs(x0) > 0.42 else x0
                xb = math.copysign(xr_in, x1) if abs(x1) > 0.42 else x1
                x = xa + (xb - xa) * u
                row.append(Vector((x, y, BS.eval_roof_z(x, y) - 0.030)))
            g.append(row)
        o = create_mesh_object(name, build_grid_bmesh(g), mat_name="headliner_grey",
                               col=col, parent=parent, smooth=True)
        add_solidify(o, thickness=0.008, offset=-1.0)
        return o

    # Вырез люка: X in [-0.30, +0.30], Y in [-0.36, +0.02]
    make_hl_patch("Headliner_Front",  -0.52,  0.52,  0.022,  0.115, nx=14, ny=5)
    make_hl_patch("Headliner_Rear",   -0.52,  0.52, -1.485, -0.362, nx=16, ny=12)
    make_hl_patch("Headliner_Side_L", -0.52, -0.302, -0.360, 0.020, nx=5, ny=10)
    make_hl_patch("Headliner_Side_R",  0.302,  0.52, -0.360, 0.020, nx=5, ny=10)

    make_tube_along_points("Rearview_Mirror_Stalk",
                           [(0.0, 0.145, 1.380), (0.0, 0.195, 1.265)],
                           radius=0.0065, segments=8, samples=4, mat_name="trim_black_matte", col=col, parent=parent)
    make_box("Rearview_Mirror_Housing", size=(0.200, 0.026, 0.052),
             location=(0.0, 0.205, 1.265), bevel=0.008, mat_name="trim_black_matte", col=col, parent=parent)
    make_box("Rearview_Mirror_Glass", size=(0.186, 0.005, 0.040),
             location=(0.0, 0.190, 1.265), mat_name="mirror_chrome", col=col, parent=parent)
    for side, tag in [(-1, "L"), (1, "R")]:
        make_box(f"SunVisor_{tag}", size=(0.31, 0.125, 0.015),
                 location=(side * 0.28, 0.095, 1.370), rotation=(0.14, 0.0, 0.0), bevel=0.006,
                 mat_name="headliner_grey", col=col, parent=parent)
        for yr_g, gtag in [(-0.14, "Front"), (-0.82, "Rear")]:
            make_box(f"Roof_GrabHandle_{gtag}_{tag}", size=(0.020, 0.145, 0.024),
                     location=(side * 0.490, yr_g, 1.370), bevel=0.006,
                     mat_name="headliner_grey", col=col, parent=parent)
    make_box("Interior_DomeLight_Front", size=(0.135, 0.078, 0.013),
             location=(0.0, 0.065, 1.382), bevel=0.004, mat_name="interior_light_grey", col=col, parent=parent)

    # Компактный багажник хэтчбека VW Polo 6N (245 л) с открытой нишей 14" запаски (Y=-1.41) — строго внутри проёма!
    make_box("Trunk_Hatch_FloorFront", size=(0.94, 0.12, 0.018),
             location=(0.0, -1.12, 0.515), bevel=0.005,
             mat_name="trunk_carpet", col=col, parent=parent)
    for side_f, ftag in [(-1, "L"), (1, "R")]:
        make_box(f"Trunk_Hatch_FloorSide_{ftag}", size=(0.24, 0.56, 0.018),
                 location=(side_f * 0.39, -1.41, 0.515), bevel=0.005,
                 mat_name="trunk_carpet", col=col, parent=parent)
    make_box("Trunk_Hatch_FloorRearLip", size=(0.92, 0.10, 0.018),
             location=(0.0, -1.665, 0.515), bevel=0.005,
             mat_name="trunk_carpet", col=col, parent=parent)

    for side, tag in [(-1, "L"), (1, "R")]:
        make_box(f"Trunk_SideTrim_Lower_{tag}", size=(0.072, 0.50, 0.330),
                 location=(side * 0.505, -1.36, 0.685), bevel=0.015,
                 mat_name="trunk_carpet", col=col, parent=parent)
        make_box(f"Trunk_WheelArch_CarpetCover_{tag}", size=(0.130, 0.38, 0.235),
                 location=(side * 0.470, -1.28, 0.635), bevel=0.030,
                 mat_name="trunk_carpet", col=col, parent=parent)
        # Боковая полка-опора съёмной полки хэтчбека (заканчивается на Y=-1.59, строго внутри кузова!)
        make_box(f"Trunk_ParcelShelf_SideSupport_{tag}", size=(0.075, 0.46, 0.026),
                 location=(side * 0.495, -1.36, 0.865), bevel=0.006,
                 mat_name="interior_grey_plastic", col=col, parent=parent)

    # Органайзер с домкратом и ключом внутри 14" запаски (Y=-1.41!)
    make_hollow_cylinder("SpareWheel_FoamToolTray", r_outer=0.132, r_inner=0.040, depth=0.070,
                         segments=22, axis="Z", location=(0.0, -1.410, 0.320),
                         mat_name="trim_black_matte", col=col, parent=parent)
    make_box("Spare_ScissorJack", size=(0.046, 0.19, 0.038),
             location=(-0.05, -1.410, 0.335), bevel=0.005,
             mat_name="chassis_black", col=col, parent=parent)
    make_tube_along_points("Spare_LugWrench",
                           [(0.05, -1.48, 0.322), (0.05, -1.34, 0.322), (0.08, -1.32, 0.322)],
                           radius=0.007, segments=8, samples=8, mat_name="machined_steel", col=col, parent=parent)


def build_interior(root_parent):
    """Собирает весь салон и багажник хэтчбека VW Polo III (6N, 1998), возвращает пивот руля."""
    col = get_or_create_collection("10_Interior_Cabin_Trunk")
    _build_floor_carpet_and_mats(col, root_parent)
    sw_piv = _build_dashboard_console_steering(col, root_parent)
    _build_seats_with_headrest_posts(col, root_parent)
    _build_headliner_and_hatch_trunk(col, root_parent)
    return sw_piv
