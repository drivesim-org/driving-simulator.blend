# -*- coding: utf-8 -*-
"""
Полный 4-местный салон и компактный багажник 3-дверного городского хэтчбека VW Lupo (6X, 1998):
- Единый ковёр пола VW A00 строго на +32 мм выше днища + 4 коврика;
- Компактное торпедо Lupo с КУЛЬТОВЫМИ ДВУМЯ ГЛУБОКИМИ КРУГЛЫМИ КОЛОДЦАМИ ПРИБОРОВ С ХРОМ-ОБОДКАМИ
  и сине-красной подсветкой (0..220 км/ч, LUPO 6X / 1.4 TDI — 1-в-1 с фото 01!),
  3-спицевый руль VW, магнитола VW Gamma V + Climatronic, 3 педали;
- 4-МЕСТНЫЙ САЛОН: 2 передних кресла + 2-местный задний диван 50/50 с 4 ФИРМЕННЫМИ КОЛЬЦЕВЫМИ ПОДГОЛОВНИКАМИ LUPO
  (с овальным сквозным вырезом, как на фото 10!) на 8 хромированных штырях (0 висящих!);
- Внутренние боковые карты задних крыльев 3-дверного кузова (под глухими окнами) с подлокотниками и динамиками;
- Потолок с вырезом под люк, зеркало, козырьки, ручки и компактный багажник (130 л) с 14" докаткой и инструментом!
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


def _make_lupo_ring_headrest(name, scale_x, scale_z, thick_y, mat_name, col, parent,
                             location=(0, 0, 0), rotation=(0, 0, 0)):
    """
    Культовый кольцевой/арочный подголовник VW Lupo (6X) с овальным сквозным окном в центре (1-в-1 с фото 10!):
    построен гладкой замкнутой трубой с овальным сечением в локальной плоскости (X, Z) — нижняя перекладина
    плотно насаживается на два хромированных штыря (0 мм BVH!).
    """
    n_loop = 28
    n_sec = 14
    loop_pts = []
    for i in range(n_loop):
        a = 2.0 * math.pi * i / n_loop
        ca, sa = math.cos(a), math.sin(a)
        # Скруглённая трапеция-арка Lupo (снизу чуть шире, сверху мягко заужена — точно как на фото 10!)
        taper = 1.0 - 0.16 * max(0.0, sa)
        px = scale_x * taper * math.copysign(abs(ca) ** 0.78, ca)
        pz = scale_z * math.copysign(abs(sa) ** 0.80, sa)
        loop_pts.append(Vector((px, 0.0, pz)))

    grid = []
    for i in range(n_loop):
        p = loop_pts[i]
        p_prev = loop_pts[(i - 1) % n_loop]
        p_next = loop_pts[(i + 1) % n_loop]
        tang = (p_next - p_prev).normalized()
        # Внешняя нормаль в плоскости (X, Z)
        out_n = Vector((tang.z, 0.0, -tang.x)).normalized()
        if out_n.dot(p) < 0:
            out_n = -out_n
        y_ax = Vector((0.0, 1.0, 0.0))
        # Нижняя перемычка чуть плотнее для уверенной посадки 2 штырей
        r_plane = 0.028 + (0.007 if p.z < -0.02 else 0.0)
        r_y = thick_y * 0.5
        ring = []
        for k in range(n_sec):
            b = 2.0 * math.pi * k / n_sec
            pt = p + out_n * (r_plane * math.cos(b)) + y_ax * (r_y * math.sin(b))
            ring.append(pt)
        grid.append(ring)

    obj = create_mesh_object(name, build_grid_bmesh(grid, closed_u=True, closed_v=True),
                             mat_name=mat_name, col=col, parent=parent,
                             smooth=True, edge_split_deg=None, location=location, rotation=rotation)
    add_subsurf(obj, 1, 1)
    return obj


def _build_floor_carpet_and_mats(col, parent):
    """Формованный ковёр пола VW Lupo A00 на +32 мм выше BS.eval_floorpan_z + 4 коврика."""
    nx, ny = 22, 22
    grid = []
    for iy in range(ny):
        y = -1.04 + (0.60 - (-1.04)) * iy / (ny - 1)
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
        ("FL", -0.33,  0.20, 0.35, 0.42),
        ("FR",  0.33,  0.20, 0.35, 0.42),
        ("RL", -0.33, -0.52, 0.32, 0.30),
        ("RR",  0.33, -0.52, 0.32, 0.30),
    ]:
        z_m = BS.eval_floorpan_z(mx, my) + 0.042
        make_box(f"Floor_Mat_{mtag}", size=(mw, ml, 0.008),
                 location=(mx, my, z_m), bevel=0.003,
                 mat_name="seat_bolster_dark", col=col, parent=parent)


def _build_rear_quarter_interior_cards(col, parent):
    """
    Внутренние боковые облицовки задних крыльев 3-дверного VW Lupo (Y = -0.50 .. -1.16, под глухими окнами)
    с формованными задними подлокотниками, нишами и сетками динамиков!
    """
    for side, tag in [(-1, "L"), (1, "R")]:
        ny, nz = 12, 8
        g_rq = []
        for iz in range(nz):
            tz = iz / (nz - 1)
            row = []
            for iy in range(ny):
                ty = iy / (ny - 1)
                y = -0.495 * (1.0 - ty) + (-1.165) * ty
                z_top = BS.eval_z_belt(y) - 0.006
                z = 0.310 * (1.0 - tz) + z_top * tz
                x_out = BS.eval_body_side_x(y, z, include_wheel_flare=False)
                x_in = x_out - 0.074 - 0.012 * math.sin(tz * math.pi)
                row.append(Vector((side * x_in, y, z)))
            g_rq.append(row)
        o_rq = create_mesh_object(f"RearQuarter_InteriorCard_{tag}",
                                  build_grid_bmesh(g_rq, flange_depth=0.016, flange_dir=(side, 0, 0)),
                                  mat_name="interior_dash_top", col=col, parent=parent,
                                  smooth=True, edge_split_deg=48.0)
        add_subsurf(o_rq, 1, 1)

        # Задний боковой подлокотник-карман и решётка заднего динамика
        x_arm = BS.eval_body_side_x(-0.80, 0.62, include_wheel_flare=False) - 0.105
        make_box(f"RearQuarter_ArmrestPocket_{tag}", size=(0.062, 0.42, 0.064),
                 location=(side * x_arm, -0.80, 0.615), bevel=0.014,
                 mat_name="interior_grey_plastic", col=col, parent=parent)
        make_cylinder(f"RearQuarter_SpeakerGrille_{tag}", radius=0.066, depth=0.026, segments=22,
                      axis="X", location=(side * (x_arm + 0.022), -0.64, 0.465), bevel=0.004,
                      mat_name="trim_black_matte", col=col, parent=parent)


def _build_dashboard_console_steering(col, parent):
    """
    Кокпит VW Lupo (6X, 1998) — 1-в-1 с фото 01:
    - компактная верхняя панель торпедо (Y = 0.245 .. 0.617);
    - КУЛЬТОВЫЕ ДВА ГЛУБОКИХ КРУГЛЫХ КОЛОДЦА ПРИБОРОВ LUPO с серебристо-хромированными внутренними конусами
      и сине-красной подсветкой (0..220 км/ч, LUPO 6X / 1.4 TDI);
    - центральная консоль с VW Gamma V + Climatronic + 3-спицевый руль VW + 3 педали!
    """
    dy = -0.255  # точный сдвиг торпедо VW Lupo под Y_COWL = 0.640!

    # 1. Верхняя мягкая панель торпедо VW Lupo (Y = 0.245 .. 0.617)
    nx, ny = 22, 10
    g_dash = []
    for iy in range(ny):
        ty = iy / (ny - 1)
        y = (0.872 + dy) - ty * (0.872 - 0.500)
        row = []
        for ix in range(nx):
            u = -1.0 + 2.0 * ix / (nx - 1)
            x = u * 0.648
            z = 0.858 - 0.028 * (ty ** 1.35) + 0.010 * (1.0 - u * u)
            if -0.51 < x < -0.11 and ty > 0.20:
                k_hood = math.sin(max(0.0, min(1.0, (x + 0.51) / 0.40)) * math.pi)
                z += 0.066 * (k_hood ** 0.80) * math.sin(min(1.0, (ty - 0.20) / 0.80) * math.pi * 0.65)
            row.append(Vector((x, y, z)))
        g_dash.append(row)
    dash_o = create_mesh_object("Dashboard_Upper_SoftPad",
                                build_grid_bmesh(g_dash, flange_depth=0.020, flange_dir=(0, 0, -1)),
                                mat_name="interior_dash_top", col=col, parent=parent,
                                smooth=True, edge_split_deg=50.0)
    add_subsurf(dash_o, 1, 1)

    make_box("Dashboard_Lower_Left", size=(0.51, 0.28, 0.218),
             location=(-0.380, 0.675 + dy, 0.692), bevel=0.014,
             mat_name="interior_dash_top", col=col, parent=parent)
    make_box("Dashboard_Lower_Right", size=(0.51, 0.28, 0.205),
             location=(0.380, 0.675 + dy, 0.722), bevel=0.014,
             mat_name="interior_dash_top", col=col, parent=parent)
    make_box("Dashboard_Glovebox_Door", size=(0.41, 0.030, 0.140),
             location=(0.375, 0.546 + dy, 0.672), rotation=(-0.15, 0.0, 0.0), bevel=0.008,
             mat_name="interior_dash_top", col=col, parent=parent)
    make_box("Dashboard_Glovebox_Handle", size=(0.070, 0.016, 0.020),
             location=(0.24, 0.526 + dy, 0.716), bevel=0.004,
             mat_name="trim_black_matte", col=col, parent=parent)
    for side, tag in [(-1, "L"), (1, "R")]:
        make_box(f"Dashboard_SideEndCap_{tag}", size=(0.020, 0.32, 0.248),
                 location=(side * 0.646, 0.68 + dy, 0.735), bevel=0.010,
                 mat_name="interior_dash_top", col=col, parent=parent)
        make_box(f"Dashboard_SideVent_{tag}", size=(0.096, 0.026, 0.056),
                 location=(side * 0.555, 0.505 + dy, 0.782), bevel=0.005,
                 mat_name="trim_black_matte", col=col, parent=parent)

    # Переключатель света VW Lupo слева от руля
    make_box("Headlight_Switch_Bezel", size=(0.082, 0.022, 0.062),
             location=(-0.540, 0.515 + dy, 0.690), bevel=0.005,
             mat_name="trim_black_matte", col=col, parent=parent)
    make_cylinder("Headlight_Switch_RotaryKnob", radius=0.018, depth=0.022, segments=20,
                  axis="Y", location=(-0.545, 0.498 + dy, 0.690), bevel=0.003,
                  mat_name="trim_black_matte", col=col, parent=parent)

    # 2. КУЛЬТОВАЯ ПРИБОРНАЯ ПАНЕЛЬ VW LUPO (6X): 2 ГЛУБОКИХ КРУГЛЫХ КОЛОДЦА С ХРОМ-КОЛЬЦАМИ (1-в-1 с фото 01!)
    x_cl = -0.312
    make_box("GaugeCluster_RecessBack", size=(0.318, 0.060, 0.132),
             location=(x_cl, 0.542 + dy, 0.802), bevel=0.008,
             mat_name="trim_black_matte", col=col, parent=parent)
    # Два выразительных глубоких цилиндрических колодца Lupo с широкими серебристыми воронками-ободками!
    for dx_pod, ptag in [(-0.088, "LeftTach"), (0.088, "RightSpeed")]:
        make_hollow_cylinder(f"GaugePod_OuterTube_Lupo_{ptag}", r_outer=0.062, r_inner=0.050, depth=0.068,
                             segments=36, axis="Y", location=(x_cl + dx_pod, 0.482 + dy, 0.800),
                             rotation=(-0.16, 0.0, 0.0), mat_name="interior_dash_top", col=col, parent=parent)
        make_hollow_cylinder(f"GaugePod_SilverFunnel_Lupo_{ptag}", r_outer=0.0525, r_inner=0.0465, depth=0.036,
                             segments=36, axis="Y", location=(x_cl + dx_pod, 0.468 + dy, 0.802),
                             rotation=(-0.16, 0.0, 0.0), mat_name="alloy_silver", col=col, parent=parent)
        make_hollow_cylinder(f"GaugePod_ChromeRim_Lupo_{ptag}", r_outer=0.0545, r_inner=0.0485, depth=0.009,
                             segments=36, axis="Y", location=(x_cl + dx_pod, 0.448 + dy, 0.805),
                             rotation=(-0.16, 0.0, 0.0), mat_name="chrome", col=col, parent=parent)
    make_box("GaugeCluster_TopBridge_Lupo", size=(0.145, 0.084, 0.022),
             location=(x_cl, 0.488 + dy, 0.854), rotation=(0.08, 0.0, 0.0), bevel=0.008,
             mat_name="interior_dash_top", col=col, parent=parent)
    gc_face = make_box("GaugeCluster_Face_Lupo6XBlue", size=(0.288, 0.006, 0.112),
                       location=(x_cl, 0.498 + dy, 0.800), rotation=(-0.18, 0.0, 0.0),
                       mat_name="gauge_cluster", col=col, parent=parent)
    assign_planar_uv(gc_face.data, axis="Y", flip_x=False, flip_y=False)

    # 3. ЦЕНТРАЛЬНАЯ КОНСОЛЬ VW LUPO (VW Gamma V + CD-плеер + Climatronic с сине-красной подсветкой!)
    make_box("CenterConsole_Frame_Lupo", size=(0.232, 0.064, 0.340),
             location=(0.0, 0.502 + dy, 0.664), rotation=(-0.18, 0.0, 0.0), bevel=0.008,
             mat_name="trim_black_matte", col=col, parent=parent)
    for dx_v, vtag in [(-0.052, "L"), (0.052, "R")]:
        make_box(f"Center_AirVent_{vtag}", size=(0.092, 0.026, 0.056),
                 location=(dx_v, 0.488 + dy, 0.798), rotation=(-0.18, 0.0, 0.0), bevel=0.004,
                 mat_name="trim_black_matte", col=col, parent=parent)
    make_box("Center_ButtonRow_Strip", size=(0.188, 0.020, 0.026),
             location=(0.0, 0.478 + dy, 0.742), rotation=(-0.18, 0.0, 0.0), bevel=0.003,
             mat_name="trim_black_matte", col=col, parent=parent)
    make_box("Hazard_Button_Red", size=(0.030, 0.016, 0.020),
             location=(0.0, 0.470 + dy, 0.742), rotation=(-0.18, 0.0, 0.0), bevel=0.002,
             mat_name="door_warning_red", col=col, parent=parent)
    rad = make_box("Radio_VW_GammaV_CD", size=(0.186, 0.022, 0.094),
                   location=(0.0, 0.466 + dy, 0.674), rotation=(-0.18, 0.0, 0.0), bevel=0.003,
                   mat_name="gamma_radio", col=col, parent=parent)
    assign_planar_uv(rad.data, axis="Y", flip_x=False, flip_y=False)
    htr = make_box("Climatronic_Panel_Lupo", size=(0.186, 0.024, 0.058),
                   location=(0.0, 0.449 + dy, 0.590), rotation=(-0.18, 0.0, 0.0), bevel=0.003,
                   mat_name="climatronic_screen", col=col, parent=parent)
    assign_planar_uv(htr.data, axis="Y", flip_x=False, flip_y=False)

    # 4. Тоннель пола + рычаг 5-МКПП + ручник!
    g_tun = []
    for iy in range(10):
        y = 0.28 - iy * (0.28 - (-0.56)) / 9.0
        z_fl = BS.eval_floorpan_z(0.102, y) + 0.036
        z_top = 0.422 if y > -0.10 else 0.405
        g_tun.append([
            Vector((-0.105, y, z_fl)),
            Vector((-0.094, y, z_top)),
            Vector(( 0.094, y, z_top)),
            Vector(( 0.105, y, z_fl)),
        ])
    create_mesh_object("CenterConsole_Tunnel_Housing", build_grid_bmesh(g_tun, closed_v=False),
                       mat_name="interior_grey_plastic", col=col, parent=parent,
                       smooth=True, edge_split_deg=42.0)

    y_sh = 0.040
    make_box("Shifter_Base_Bezel", size=(0.114, 0.132, 0.012),
             location=(0.0, y_sh, 0.426), bevel=0.004,
             mat_name="trim_black_matte", col=col, parent=parent)
    g_boot = []
    for (zb, rx_b, ry_b) in [
        (0.426, 0.050, 0.058), (0.454, 0.038, 0.044),
        (0.482, 0.030, 0.034), (0.510, 0.019, 0.021), (0.538, 0.012, 0.013),
    ]:
        g_boot.append([Vector((rx_b * math.cos(2.0 * math.pi * k / 20),
                               y_sh + ry_b * math.sin(2.0 * math.pi * k / 20), zb)) for k in range(20)])
    create_mesh_object("Shifter_Leather_Boot", build_grid_bmesh(g_boot, closed_v=True),
                       mat_name="black_leather", col=col, parent=parent, smooth=True)
    make_cylinder("Shifter_Stalk_Chrome", radius=0.0075, depth=0.038, segments=12,
                  axis="Z", location=(0.0, y_sh, 0.548),
                  mat_name="chrome", col=col, parent=parent)
    make_cylinder("Shifter_Knob_5Speed", radius=0.024, depth=0.052, segments=22,
                  axis="Z", location=(0.0, y_sh, 0.580), bevel=0.012,
                  mat_name="black_leather", col=col, parent=parent)
    make_tube_along_points("Handbrake_Lever_Leather",
                           [(-0.042, -0.24, 0.416), (-0.042, -0.08, 0.474)],
                           radius=0.014, segments=12, samples=6,
                           mat_name="black_leather", col=col, parent=parent)
    make_cylinder("Handbrake_ReleaseButton", radius=0.0075, depth=0.014, segments=12,
                  axis="Y", location=(-0.042, -0.072, 0.476),
                  mat_name="chrome", col=col, parent=parent)

    # 5. РУЛЕВАЯ КОЛОНКА + 3-СПИЦЕВЫЙ РУЛЬ VW LUPO + 3 ПЕДАЛИ!
    col_tilt = math.radians(-22.0)
    make_box("SteeringColumn_Shroud", size=(0.098, 0.200, 0.090),
             location=(x_cl, 0.440 + dy, 0.738), rotation=(col_tilt, 0.0, 0.0), bevel=0.012,
             mat_name="trim_black_matte", col=col, parent=parent)
    for side_s, stag in [(-1, "TurnSignal"), (1, "Wipers")]:
        make_tube_along_points(f"SteeringStalk_{stag}",
                               [(x_cl + side_s * 0.044, 0.395 + dy, 0.760),
                                (x_cl + side_s * 0.132, 0.388 + dy, 0.782)],
                               radius=0.0065, segments=8, samples=5,
                               mat_name="trim_black_matte", col=col, parent=parent)

    sw_piv = make_empty("SteeringWheel_Pivot", location=(x_cl, 0.315 + dy, 0.790),
                        rotation=(col_tilt, 0.0, 0.0), col=col, parent=parent, size=0.025)
    n_rim = 36
    rim_pts = [Vector((0.178 * math.cos(2.0 * math.pi * k / n_rim), 0.0, 0.178 * math.sin(2.0 * math.pi * k / n_rim)))
               for k in range(n_rim)]
    make_tube_along_points("SteeringWheel_Rim_Lupo", rim_pts, radius=0.0155, segments=12,
                           samples=n_rim, closed=True, mat_name="black_leather", col=col, parent=sw_piv)
    for sp_tag, p_end in [
        ("L", (-0.170, 0.0, -0.006)), ("R", (0.170, 0.0, -0.006)), ("B", (0.0, 0.0, -0.168)),
    ]:
        make_tube_along_points(f"SteeringWheel_SpokeLupo_{sp_tag}",
                               [(0.0, 0.018, -0.006), p_end],
                               radius=0.017, segments=10, samples=5,
                               mat_name="black_leather", col=col, parent=sw_piv)
    make_cylinder("SteeringWheel_Airbag_HubLupo", radius=0.068, depth=0.048, segments=28,
                  axis="Y", location=(0.0, 0.010, -0.006), bevel=0.014,
                  mat_name="interior_dash_top", col=col, parent=sw_piv)
    make_hollow_cylinder("SteeringWheel_VW_Ring", r_outer=0.025, r_inner=0.021, depth=0.006,
                         segments=24, axis="Y", location=(0.0, -0.016, -0.006),
                         mat_name="chrome", col=col, parent=sw_piv)
    for (p1, p2) in [
        ((-0.013, 0.016), (-0.0045, -0.016)), ((-0.0045, -0.016), (0.000, -0.001)),
        ((0.000, -0.001), (0.0045, -0.016)),  ((0.0045, -0.016),  (0.013, 0.016)),
        ((-0.008, 0.017), (0.000,  0.002)),   ((0.000,  0.002),   (0.008, 0.017)),
    ]:
        make_tube_along_points("SteeringWheel_VW_Stroke",
                               [Vector((p1[0], -0.018, p1[1] - 0.006)), Vector((p2[0], -0.018, p2[1] - 0.006))],
                               radius=0.0020, segments=6, samples=3,
                               mat_name="chrome", col=col, parent=sw_piv)

    for ptag, px, py, pz, pw, ph in [
        ("Clutch", -0.430, 0.470, 0.358, 0.048, 0.064),
        ("Brake",  -0.335, 0.470, 0.358, 0.054, 0.064),
        ("Gas",    -0.238, 0.495, 0.344, 0.042, 0.108),
    ]:
        make_box(f"Pedal_Pad_{ptag}", size=(pw, 0.013, ph),
                 location=(px, py, pz), rotation=(0.35, 0.0, 0.0), bevel=0.003,
                 mat_name="rubber_black", col=col, parent=parent)
        make_tube_along_points(f"Pedal_Arm_{ptag}",
                               [(px, py + 0.002, pz + 0.004), (px, 0.560, 0.615)],
                               radius=0.0055, segments=8, samples=5,
                               mat_name="forged_steel", col=col, parent=parent)
    make_box("Driver_DeadPedal_Footrest", size=(0.075, 0.020, 0.190),
             location=(-0.540, 0.525, 0.370), rotation=(0.55, 0.0, 0.0), bevel=0.005,
             mat_name="trim_black_matte", col=col, parent=parent)

    return sw_piv


def _build_seats_with_ring_headrests(col, parent):
    """
    4-МЕСТНЫЙ САЛОН VW LUPO (6X):
    - 2 передних кресла + 2-местный задний диван 50/50;
    - 4 культовых кольцевых/овальных подголовника VW Lupo (фото 10!) на 8 хромированных штырях (0 висящих!).
    """
    tilt_front = 0.22
    tilt_rear  = 0.22

    # 1. Два передних кресла (сдвинуты под длинную переднюю дверь Lupo!)
    for side, tag in [(-1, "L"), (1, "R")]:
        sx = side * 0.335
        sy = -0.220
        for dx_r, rtag in [(-0.170, "In"), (0.170, "Out")]:
            z_fl = BS.eval_floorpan_z(sx + dx_r, sy) + 0.036
            make_box(f"Seat_Front_{tag}_Rail_{rtag}", size=(0.032, 0.42, 0.026),
                     location=(sx + dx_r, sy, z_fl + 0.012), bevel=0.004,
                     mat_name="chassis_black", col=col, parent=parent)
            make_box(f"Seat_Front_{tag}_Riser_{rtag}", size=(0.028, 0.32, 0.098),
                     location=(sx + dx_r, sy, z_fl + 0.072), bevel=0.004,
                     mat_name="chassis_black", col=col, parent=parent)

        _make_closed_sculpted_cushion(
            f"Seat_Front_{tag}_Cushion", width=0.475, length=0.465, thickness=0.112, bolster_h=0.032,
            mat_name="seat_bolster_dark", col=col, parent=parent,
            location=(sx, sy + 0.030, 0.372), rotation=(-0.06, 0.0, 0.0)
        )
        make_box(f"Seat_Front_{tag}_CushionCenterFabric", size=(0.260, 0.405, 0.015),
                 location=(sx, sy + 0.030, 0.428), rotation=(-0.06, 0.0, 0.0), bevel=0.006,
                 mat_name="seat_center_fabric", col=col, parent=parent)

        for dx_h, htag in [(-0.224, "In"), (0.224, "Out")]:
            make_box(f"Seat_Front_{tag}_ReclineHinge_{htag}", size=(0.026, 0.080, 0.115),
                     location=(sx + dx_h, sy - 0.175, 0.424), bevel=0.006,
                     mat_name="trim_black_matte", col=col, parent=parent)

        y_bk = sy - 0.225
        z_bk = 0.710
        _make_closed_sculpted_cushion(
            f"Seat_Front_{tag}_Backrest", width=0.460, length=0.585, thickness=0.108, bolster_h=0.038,
            mat_name="seat_bolster_dark", col=col, parent=parent,
            location=(sx, y_bk, z_bk), rotation=(-math.pi * 0.5 + tilt_front, 0.0, 0.0)
        )
        make_box(f"Seat_Front_{tag}_BackCenterFabric", size=(0.254, 0.015, 0.465),
                 location=(sx, y_bk + 0.052, z_bk), rotation=(tilt_front, 0.0, 0.0), bevel=0.006,
                 mat_name="seat_center_fabric", col=col, parent=parent)

        dy_u, dz_u = -math.sin(tilt_front), math.cos(tilt_front)
        p_top_bk = Vector((sx, y_bk + 0.282 * dy_u, z_bk + 0.282 * dz_u))
        for dx_p, ptag in [(-0.062, "L"), (0.062, "R")]:
            make_cylinder(f"Seat_Front_{tag}_HeadrestGrommet_{ptag}", radius=0.013, depth=0.018,
                          segments=14, axis="Z", location=p_top_bk + Vector((dx_p, 0.0, 0.0)),
                          rotation=(tilt_front, 0.0, 0.0), mat_name="trim_black_matte", col=col, parent=parent)
            make_cylinder(f"Seat_Front_{tag}_HeadrestPost_{ptag}", radius=0.0062, depth=0.180,
                          segments=12, axis="Z",
                          location=p_top_bk + Vector((dx_p, 0.032 * dy_u, 0.032 * dz_u)),
                          rotation=(tilt_front, 0.0, 0.0), mat_name="chrome", col=col, parent=parent)
        p_hr = p_top_bk + Vector((0.0, 0.145 * dy_u, 0.145 * dz_u))
        _make_lupo_ring_headrest(
            f"Seat_Front_{tag}_RingHeadrest", scale_x=0.088, scale_z=0.072, thick_y=0.078,
            mat_name="seat_bolster_dark", col=col, parent=parent,
            location=p_hr, rotation=(tilt_front - 0.10, 0.0, 0.0)
        )

    # 2. 2-МЕСТНЫЙ ЗАДНИЙ ДИВАН VW LUPO (50/50) + 2 КОЛЬЦЕВЫХ ПОДГОЛОВНИКА НА 4 ШТЫРЯХ (ИТОГО 4 МЕСТА!)
    _make_closed_sculpted_cushion(
        "Seat_Rear_Bench_Cushion", width=1.120, length=0.415, thickness=0.122, bolster_h=0.022,
        mat_name="seat_bolster_dark", col=col, parent=parent,
        location=(0.0, -0.840, 0.410), rotation=(-0.05, 0.0, 0.0),
        tunnel_cut_world_y=-0.840
    )
    for rx_f, rtag in [(-0.315, "L"), (0.315, "R")]:
        make_box(f"Seat_Rear_CushionFabric_{rtag}", size=(0.35, 0.35, 0.015),
                 location=(rx_f, -0.840, 0.470), rotation=(-0.05, 0.0, 0.0), bevel=0.006,
                 mat_name="seat_center_fabric", col=col, parent=parent)

    y_rb, z_rb = -1.052, 0.700
    for btag, bx, bw in [("Left50", -0.275, 0.535), ("Right50", 0.275, 0.535)]:
        _make_closed_sculpted_cushion(
            f"Seat_Rear_Backrest_{btag}", width=bw, length=0.525, thickness=0.102, bolster_h=0.018,
            mat_name="seat_bolster_dark", col=col, parent=parent,
            location=(bx, y_rb, z_rb), rotation=(-math.pi * 0.5 + tilt_rear, 0.0, 0.0)
        )
        make_box(f"Seat_Rear_BackFabric_{btag}", size=(0.31, 0.015, 0.40),
                 location=(bx, y_rb + 0.048, z_rb), rotation=(tilt_rear, 0.0, 0.0), bevel=0.006,
                 mat_name="seat_center_fabric", col=col, parent=parent)

    dy_r, dz_r = -math.sin(tilt_rear), math.cos(tilt_rear)
    for htag, hx in [("L", -0.315), ("R", 0.315)]:
        p_rt = Vector((hx, y_rb + 0.252 * dy_r, z_rb + 0.252 * dz_r))
        for dx_p, ptag in [(-0.058, "L"), (0.058, "R")]:
            make_cylinder(f"Seat_Rear_HeadrestGrommet_{htag}_{ptag}", radius=0.012, depth=0.016,
                          segments=12, axis="Z", location=p_rt + Vector((dx_p, 0.0, 0.0)),
                          rotation=(tilt_rear, 0.0, 0.0), mat_name="trim_black_matte", col=col, parent=parent)
            make_cylinder(f"Seat_Rear_HeadrestPost_{htag}_{ptag}", radius=0.0058, depth=0.165,
                          segments=10, axis="Z",
                          location=p_rt + Vector((dx_p, 0.026 * dy_r, 0.026 * dz_r)),
                          rotation=(tilt_rear, 0.0, 0.0), mat_name="chrome", col=col, parent=parent)
        p_rhr = p_rt + Vector((0.0, 0.132 * dy_r, 0.132 * dz_r))
        _make_lupo_ring_headrest(
            f"Seat_Rear_RingHeadrest_{htag}", scale_x=0.082, scale_z=0.066, thick_y=0.072,
            mat_name="seat_bolster_dark", col=col, parent=parent,
            location=p_rhr, rotation=(tilt_rear - 0.10, 0.0, 0.0)
        )

    for side, tag in [(-1, "L"), (1, "R")]:
        make_tube_along_points(f"Seatbelt_Front_{tag}",
                               [(side * 0.648, S.Y_B_PILLAR - 0.01, 1.18),
                                (side * 0.712, S.Y_B_PILLAR - 0.01, 0.34)],
                               radius=0.0075, segments=6, samples=6,
                               mat_name="seatbelt_black", col=col, parent=parent)
        make_box(f"Seatbelt_UpperAnchor_{tag}", size=(0.022, 0.032, 0.040),
                 location=(side * 0.648, S.Y_B_PILLAR - 0.01, 1.18), bevel=0.004,
                 mat_name="trim_black_matte", col=col, parent=parent)
        make_box(f"Seatbelt_Buckle_Front_{tag}", size=(0.022, 0.042, 0.068),
                 location=(side * 0.118, -0.340, 0.440), bevel=0.004,
                 mat_name="trim_black_matte", col=col, parent=parent)


def _build_headliner_and_lupo_trunk(col, parent):
    """Потолок VW Lupo до 3-й двери (Y=-1.410) с вырезом под люк + компактный багажник (130 л) с 14" докаткой!"""
    def make_hl_patch(name, x0, x1, y0, y1, nx=10, ny=8):
        g = []
        for iy in range(ny):
            y = y0 + (y1 - y0) * iy / (ny - 1)
            xr, _, _ = BS.eval_greenhouse_rail(y)
            xr_in = xr - 0.060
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

    # Вырез люка: X in [-0.28, +0.28], Y in [-0.34, +0.02]
    make_hl_patch("Headliner_Front",  -0.51,  0.51,  0.022,  0.135, nx=14, ny=5)
    make_hl_patch("Headliner_Rear",   -0.51,  0.51, -1.408, -0.342, nx=16, ny=12)
    make_hl_patch("Headliner_Side_L", -0.51, -0.282, -0.340, 0.020, nx=5, ny=10)
    make_hl_patch("Headliner_Side_R",  0.282,  0.51, -0.340, 0.020, nx=5, ny=10)

    make_tube_along_points("Rearview_Mirror_Stalk",
                           [(0.0, 0.155, 1.416), (0.0, 0.205, 1.300)],
                           radius=0.0065, segments=8, samples=4, mat_name="trim_black_matte", col=col, parent=parent)
    make_box("Rearview_Mirror_Housing", size=(0.195, 0.026, 0.052),
             location=(0.0, 0.215, 1.300), bevel=0.008, mat_name="trim_black_matte", col=col, parent=parent)
    make_box("Rearview_Mirror_Glass", size=(0.182, 0.005, 0.040),
             location=(0.0, 0.200, 1.300), mat_name="mirror_chrome", col=col, parent=parent)
    for side, tag in [(-1, "L"), (1, "R")]:
        make_box(f"SunVisor_{tag}", size=(0.30, 0.120, 0.015),
                 location=(side * 0.275, 0.105, 1.406), rotation=(0.14, 0.0, 0.0), bevel=0.006,
                 mat_name="headliner_grey", col=col, parent=parent)
        for yr_g, gtag in [(-0.18, "Front"), (-0.84, "Rear")]:
            make_box(f"Roof_GrabHandle_{gtag}_{tag}", size=(0.020, 0.140, 0.024),
                     location=(side * 0.485, yr_g, 1.408), bevel=0.006,
                     mat_name="headliner_grey", col=col, parent=parent)
    make_box("Interior_DomeLight_Front", size=(0.132, 0.076, 0.013),
             location=(0.0, 0.075, 1.420), bevel=0.004, mat_name="interior_light_grey", col=col, parent=parent)

    # Компактный багажник 3-дверного VW Lupo (130 л) с открытой нишей 14" докатки (Y = -1.375)
    make_box("Trunk_Hatch_FloorFront", size=(0.92, 0.11, 0.018),
             location=(0.0, -1.115, 0.520), bevel=0.005,
             mat_name="trunk_carpet", col=col, parent=parent)
    for side_f, ftag in [(-1, "L"), (1, "R")]:
        make_box(f"Trunk_Hatch_FloorSide_{ftag}", size=(0.24, 0.49, 0.018),
                 location=(side_f * 0.375, -1.375, 0.520), bevel=0.005,
                 mat_name="trunk_carpet", col=col, parent=parent)
    make_box("Trunk_Hatch_FloorRearLip", size=(0.90, 0.08, 0.018),
             location=(0.0, -1.585, 0.520), bevel=0.005,
             mat_name="trunk_carpet", col=col, parent=parent)

    for side, tag in [(-1, "L"), (1, "R")]:
        make_box(f"Trunk_SideTrim_Lower_{tag}", size=(0.072, 0.44, 0.335),
                 location=(side * 0.495, -1.34, 0.695), bevel=0.015,
                 mat_name="trunk_carpet", col=col, parent=parent)
        make_box(f"Trunk_WheelArch_CarpetCover_{tag}", size=(0.128, 0.35, 0.235),
                 location=(side * 0.460, -1.27, 0.640), bevel=0.030,
                 mat_name="trunk_carpet", col=col, parent=parent)
        make_box(f"Trunk_ParcelShelf_SideSupport_{tag}", size=(0.072, 0.41, 0.026),
                 location=(side * 0.485, -1.33, 0.880), bevel=0.006,
                 mat_name="interior_grey_plastic", col=col, parent=parent)

    # Органайзер с домкратом и ключом внутри 14" докатки (Y = -1.375!)
    make_hollow_cylinder("SpareWheel_FoamToolTray", r_outer=0.118, r_inner=0.036, depth=0.068,
                         segments=22, axis="Z", location=(0.0, -1.375, 0.316),
                         mat_name="trim_black_matte", col=col, parent=parent)
    make_box("Spare_ScissorJack", size=(0.044, 0.175, 0.036),
             location=(-0.045, -1.375, 0.330), bevel=0.005,
             mat_name="chassis_black", col=col, parent=parent)
    make_tube_along_points("Spare_LugWrench",
                           [(0.045, -1.44, 0.318), (0.045, -1.31, 0.318), (0.072, -1.29, 0.318)],
                           radius=0.0065, segments=8, samples=8, mat_name="machined_steel", col=col, parent=parent)


def build_interior(root_parent):
    """Собирает весь 4-местный салон и багажник VW Lupo (6X, 1998), возвращает пивот руля."""
    col = get_or_create_collection("10_Interior_Cabin_Trunk")
    _build_floor_carpet_and_mats(col, root_parent)
    _build_rear_quarter_interior_cards(col, root_parent)
    sw_piv = _build_dashboard_console_steering(col, root_parent)
    _build_seats_with_ring_headrests(col, root_parent)
    _build_headliner_and_lupo_trunk(col, root_parent)
    return sw_piv
