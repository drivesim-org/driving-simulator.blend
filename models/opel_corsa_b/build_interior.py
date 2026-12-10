# -*- coding: utf-8 -*-
"""
Округлый салон и компактный багажник 5-дверного хэтчбека Opel Corsa B (1997 Facelift):
- Формованный ковёр пола GM4200 строго на +32 мм выше днища + 4 коврика;
- Округлая плавная торпедо Corsa B с янтарно-жёлтой (#FFAA22) приборкой (0..200 km/h, CORSA B · 1.5 TD);
- Знаменитый верхний янтарный дисплей Opel TID ('14:40 · 18.5°C') в отдельном округлом козырьке сверху по центру!;
- Обновлённый 3-спицевый руль Opel 1997 с объёмной 3D-молнией Opel Blitz и 2 кнопками сигнала;
- Центральная консоль с 2 округлыми дефлекторами, штатной магнитолой Opel CAR 300 и 3 классическими крутилками печки!;
- 5-местный салон (передние кресла + задний диван 60/40 с яркой узорчатой тканью Opel 90-х и 5 подголовниками на 10 хромированных штырях!);
- Потолок с вырезом под люк, зеркало, козырьки, 4 ручки, компактный багажник с открытой нишей 14" запаски (Y=-1.430),
  органайзером с домкратом и подъёмной задней полкой хэтчбека (поднимается вместе с 5-й дверью!).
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
    build_opel_blitz_3d,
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
    """Формованный ковёр пола Corsa B на +32 мм выше BS.eval_floorpan_z + 4 коврика."""
    nx, ny = 22, 22
    grid = []
    for iy in range(ny):
        y = -1.04 + (0.66 - (-1.04)) * iy / (ny - 1)
        x_lim = BS.eval_x_sill(y) - 0.082
        row = []
        for ix in range(nx):
            x = -x_lim + 2.0 * x_lim * ix / (nx - 1)
            z = BS.eval_floorpan_z(x, y) + 0.032
            row.append(Vector((x, y, z)))
        grid.append(row)
    create_mesh_object("Interior_Floor_Carpet", build_grid_bmesh(grid),
                       mat_name="carpet_anthracite", col=col, parent=parent, smooth=True)

    for mtag, mx, my, mw, ml in [
        ("FL", -0.33, 0.26, 0.34, 0.42),
        ("FR",  0.33, 0.26, 0.34, 0.42),
        ("RL", -0.33, -0.46, 0.33, 0.34),
        ("RR",  0.33, -0.46, 0.33, 0.34),
    ]:
        z_m = BS.eval_floorpan_z(mx, my) + 0.042
        make_box(f"Floor_Mat_{mtag}", size=(mw, ml, 0.008),
                 location=(mx, my, z_m), bevel=0.003,
                 mat_name="seat_bolster_dark", col=col, parent=parent)


def _build_dashboard_console_steering(col, parent):
    """
    Округлая плавная торпедо Opel Corsa B (1997 Facelift):
    - волнообразный биодизайновый верх торпедо с округлым козырьком приборки;
    - янтарно-жёлтая (#FFAA22) приборка (0..200 km/h, CORSA B · 1.5 TD);
    - ЗНАМЕНИТЫЙ ВЕРХНИЙ ЯНТАРНЫЙ ДИСПЛЕЙ OPEL TID ('14:40 · 18.5°C') в козырьке сверху по центру!;
    - магнитола Opel CAR 300 + 3 классические круглые крутилки печки/обдува!;
    - обновлённый 3-спицевый руль Opel 1997 с объёмной 3D-молнией Opel Blitz!
    """
    dy = -0.190  # точное позиционирование под Y_COWL = 0.700

    # 1. Округлая плавная верхняя панель торпедо Corsa B (с куполом приборки и козырьком Opel TID в центре!)
    nx, ny = 26, 12
    g_dash = []
    for iy in range(ny):
        ty = iy / (ny - 1)
        y = (0.875 + dy) - ty * (0.875 - 0.492)
        row = []
        for ix in range(nx):
            u = -1.0 + 2.0 * ix / (nx - 1)
            x = u * 0.638
            # Мягкий биодизайновый изгиб Corsa B вперёд по краям и к центру
            z = 0.832 - 0.026 * (ty ** 1.35) + 0.014 * math.cos(u * math.pi * 0.5)
            # Округлый козырёк приборки слева
            if -0.50 < x < -0.10 and ty > 0.16:
                k_hood = math.sin(max(0.0, min(1.0, (x + 0.50) / 0.40)) * math.pi)
                z += 0.068 * (k_hood ** 0.75) * math.sin(min(1.0, (ty - 0.16) / 0.84) * math.pi * 0.68)
            # Знаменитый центральный козырёк-капюшон верхнего дисплея Opel TID!
            if -0.11 < x < 0.11 and ty > 0.24:
                k_tid = math.sin(max(0.0, min(1.0, (x + 0.11) / 0.22)) * math.pi)
                z += 0.052 * (k_tid ** 0.75) * math.sin(min(1.0, (ty - 0.24) / 0.76) * math.pi * 0.72)
            row.append(Vector((x, y, z)))
        g_dash.append(row)
    dash_o = create_mesh_object("Dashboard_Upper_SoftPad_CorsaB",
                                build_grid_bmesh(g_dash, flange_depth=0.022, flange_dir=(0, 0, -1)),
                                mat_name="interior_dash_top", col=col, parent=parent,
                                smooth=True, edge_split_deg=50.0)
    add_subsurf(dash_o, 1, 1)

    make_box("Dashboard_Lower_Left", size=(0.50, 0.28, 0.165),
             location=(-0.375, 0.675 + dy, 0.646), bevel=0.018,
             mat_name="interior_dash_top", col=col, parent=parent)
    make_box("Dashboard_Lower_Right", size=(0.50, 0.28, 0.185),
             location=(0.375, 0.675 + dy, 0.692), bevel=0.018,
             mat_name="interior_dash_top", col=col, parent=parent)
    make_box("Dashboard_Glovebox_Door", size=(0.40, 0.032, 0.142),
             location=(0.37, 0.542 + dy, 0.650), rotation=(-0.15, 0.0, 0.0), bevel=0.012,
             mat_name="interior_dash_top", col=col, parent=parent)
    make_box("Dashboard_Glovebox_Handle", size=(0.068, 0.016, 0.020),
             location=(0.24, 0.522 + dy, 0.694), bevel=0.004,
             mat_name="trim_black_matte", col=col, parent=parent)
    # Округлые торцы и боковые дефлекторы Corsa B
    for side, tag in [(-1, "L"), (1, "R")]:
        make_box(f"Dashboard_SideEndCap_{tag}", size=(0.020, 0.32, 0.200),
                 location=(side * 0.636, 0.68 + dy, 0.708), bevel=0.010,
                 mat_name="interior_dash_top", col=col, parent=parent)
        make_box(f"Dashboard_SideVent_{tag}", size=(0.094, 0.026, 0.054),
                 location=(side * 0.545, 0.502 + dy, 0.762), bevel=0.010,
                 mat_name="trim_black_matte", col=col, parent=parent)

    # Классический круглый переключатель света Opel слева от руля!
    make_box("Headlight_Switch_Bezel_Opel", size=(0.082, 0.024, 0.064),
             location=(-0.530, 0.512 + dy, 0.670), bevel=0.008,
             mat_name="trim_black_matte", col=col, parent=parent)
    make_cylinder("Headlight_Switch_RotaryKnob_Opel", radius=0.019, depth=0.024, segments=22,
                  axis="Y", location=(-0.535, 0.494 + dy, 0.670), bevel=0.004,
                  mat_name="trim_black_matte", col=col, parent=parent)

    # 2. ЯНТАРНО-ЖЁЛТАЯ (#FFAA22) ПРИБОРНАЯ ПАНЕЛЬ OPEL CORSA B (0..200 km/h, CORSA B · 1.5 TD)!
    x_cl = -0.305
    make_box("GaugeCluster_RecessBack_CorsaB", size=(0.315, 0.062, 0.130),
             location=(x_cl, 0.535 + dy, 0.782), bevel=0.014,
             mat_name="trim_black_matte", col=col, parent=parent)
    # Округлая плавная рамка-козырёк приборки Corsa B
    make_box("GaugeCluster_RoundedHood_CorsaB", size=(0.328, 0.088, 0.026),
             location=(x_cl, 0.498 + dy, 0.844), rotation=(0.10, 0.0, 0.0), bevel=0.012,
             mat_name="interior_dash_top", col=col, parent=parent)
    gc_face = make_box("GaugeCluster_Face_CorsaAmber", size=(0.292, 0.006, 0.110),
                       location=(x_cl, 0.498 + dy, 0.780), rotation=(-0.18, 0.0, 0.0),
                       mat_name="gauge_cluster", col=col, parent=parent)
    assign_planar_uv(gc_face.data, axis="Y", flip_x=False, flip_y=False)

    # 3. ЗНАМЕНИТЫЙ ВЕРХНИЙ ЯНТАРНЫЙ ДИСПЛЕЙ OPEL TID ('14:40 · 18.5°C') В КОЗЫРЬКЕ СВЕРХУ ПО ЦЕНТРУ!
    make_box("Opel_TID_HoodPod_Housing", size=(0.205, 0.095, 0.072),
             location=(0.0, 0.532 + dy, 0.846), rotation=(-0.10, 0.0, 0.0), bevel=0.018,
             mat_name="interior_dash_top", col=col, parent=parent)
    make_box("Opel_TID_Bezel", size=(0.184, 0.026, 0.056),
             location=(0.0, 0.484 + dy, 0.844), rotation=(-0.16, 0.0, 0.0), bevel=0.008,
             mat_name="trim_black_matte", col=col, parent=parent)
    tid_scr = make_box("Opel_TID_AmberScreen", size=(0.168, 0.006, 0.044),
                       location=(0.0, 0.470 + dy, 0.843), rotation=(-0.16, 0.0, 0.0),
                       mat_name="opel_tid_screen", col=col, parent=parent)
    assign_planar_uv(tid_scr.data, axis="Y", flip_x=False, flip_y=False)

    # 4. ЦЕНТРАЛЬНАЯ КОНСОЛЬ CORSA B: 2 ДЕФЛЕКТОРА + АВАРИЙКА + OPEL CAR 300 + 3 КРУТИЛКИ ПЕЧКИ!
    make_box("CenterConsole_Frame_CorsaB", size=(0.228, 0.068, 0.345),
             location=(0.0, 0.502 + dy, 0.642), rotation=(-0.18, 0.0, 0.0), bevel=0.014,
             mat_name="trim_black_matte", col=col, parent=parent)
    for dx_v, vtag in [(-0.050, "L"), (0.050, "R")]:
        make_box(f"Center_AirVent_CorsaB_{vtag}", size=(0.088, 0.026, 0.052),
                 location=(dx_v, 0.486 + dy, 0.774), rotation=(-0.18, 0.0, 0.0), bevel=0.010,
                 mat_name="trim_black_matte", col=col, parent=parent)
    # Красная кнопка аварийки Corsa B (между дефлекторами и магнитолой!)
    make_box("Hazard_Button_Red_CorsaB", size=(0.032, 0.018, 0.022),
             location=(0.0, 0.474 + dy, 0.730), rotation=(-0.18, 0.0, 0.0), bevel=0.004,
             mat_name="door_warning_red", col=col, parent=parent)
    # Штатная магнитола Opel CAR 300 (1-DIN)
    rad = make_box("Radio_Opel_CAR300", size=(0.186, 0.022, 0.062),
                   location=(0.0, 0.465 + dy, 0.674), rotation=(-0.18, 0.0, 0.0), bevel=0.004,
                   mat_name="opel_car300_radio", col=col, parent=parent)
    assign_planar_uv(rad.data, axis="Y", flip_x=False, flip_y=False)
    # Панель + 3 классические объёмные круглые крутилки печки/обдува Opel Corsa B!
    hvac_p = make_box("HVAC_Panel_CorsaB", size=(0.188, 0.022, 0.066),
                      location=(0.0, 0.450 + dy, 0.588), rotation=(-0.18, 0.0, 0.0), bevel=0.006,
                      mat_name="opel_hvac_panel", col=col, parent=parent)
    assign_planar_uv(hvac_p.data, axis="Y", flip_x=False, flip_y=False)
    for dx_k, ktag in [(-0.060, "Temp"), (0.000, "Fan"), (0.060, "Mode")]:
        make_cylinder(f"HVAC_RotaryKnob_{ktag}", radius=0.019, depth=0.022, segments=22,
                      axis="Y", location=(dx_k, 0.436 + dy, 0.585), rotation=(-0.18, 0.0, 0.0),
                      bevel=0.004, mat_name="trim_black_matte", col=col, parent=parent)
        make_box(f"HVAC_KnobPointer_{ktag}", size=(0.004, 0.010, 0.018),
                 location=(dx_k, 0.424 + dy, 0.588), rotation=(-0.18, 0.0, 0.0),
                 mat_name="interior_light_grey", col=col, parent=parent)

    # 5. Тоннель пола + рычаг 5-МКПП Opel F15 (с кольцом заднего хода!) + ручник!
    g_tun = []
    for iy in range(10):
        y = 0.34 - iy * (0.34 - (-0.54)) / 9.0
        z_fl = BS.eval_floorpan_z(0.102, y) + 0.036
        z_top = 0.415 if y > -0.05 else 0.398
        g_tun.append([
            Vector((-0.105, y, z_fl)),
            Vector((-0.092, y, z_top)),
            Vector(( 0.092, y, z_top)),
            Vector(( 0.105, y, z_fl)),
        ])
    create_mesh_object("CenterConsole_Tunnel_Housing", build_grid_bmesh(g_tun, closed_v=False),
                       mat_name="interior_grey_plastic", col=col, parent=parent,
                       smooth=True, edge_split_deg=42.0)

    y_sh = 0.105
    make_box("Shifter_Base_Bezel", size=(0.114, 0.132, 0.012),
             location=(0.0, y_sh, 0.420), bevel=0.004,
             mat_name="trim_black_matte", col=col, parent=parent)
    g_boot = []
    for (zb, rx_b, ry_b) in [
        (0.420, 0.050, 0.058), (0.448, 0.039, 0.045),
        (0.476, 0.030, 0.034), (0.504, 0.019, 0.021), (0.532, 0.012, 0.013),
    ]:
        g_boot.append([Vector((rx_b * math.cos(2.0 * math.pi * k / 20),
                               y_sh + ry_b * math.sin(2.0 * math.pi * k / 20), zb)) for k in range(20)])
    create_mesh_object("Shifter_Leather_Boot", build_grid_bmesh(g_boot, closed_v=True),
                       mat_name="black_leather", col=col, parent=parent, smooth=True)
    make_cylinder("Shifter_Stalk_Chrome", radius=0.0072, depth=0.038, segments=12,
                  axis="Z", location=(0.0, y_sh, 0.542),
                  mat_name="chrome", col=col, parent=parent)
    make_hollow_cylinder("Shifter_OpelReverse_LiftRing", r_outer=0.014, r_inner=0.008, depth=0.012,
                         segments=16, axis="Z", location=(0.0, y_sh, 0.550),
                         mat_name="trim_black_matte", col=col, parent=parent)
    make_cylinder("Shifter_Knob_F15_5Speed", radius=0.025, depth=0.048, segments=22,
                  axis="Z", location=(0.0, y_sh, 0.576), bevel=0.018,
                  mat_name="black_leather", col=col, parent=parent)
    make_tube_along_points("Handbrake_Lever_Leather",
                           [(-0.040, -0.18, 0.410), (-0.040, -0.02, 0.468)],
                           radius=0.014, segments=12, samples=6,
                           mat_name="black_leather", col=col, parent=parent)
    make_cylinder("Handbrake_ReleaseButton", radius=0.0075, depth=0.014, segments=12,
                  axis="Y", location=(-0.040, -0.012, 0.470),
                  mat_name="chrome", col=col, parent=parent)

    # 6. РУЛЕВАЯ КОЛОНКА + ОБНОВЛЁННЫЙ 3-СПИЦЕВЫЙ РУЛЬ OPEL 1997 С 3D-МОЛНИЕЙ OPEL BLITZ + 3 ПЕДАЛИ!
    col_tilt = math.radians(-22.0)
    make_box("SteeringColumn_Shroud", size=(0.096, 0.198, 0.088),
             location=(x_cl, 0.440 + dy, 0.718), rotation=(col_tilt, 0.0, 0.0), bevel=0.014,
             mat_name="trim_black_matte", col=col, parent=parent)
    for side_s, stag in [(-1, "TurnSignal"), (1, "Wipers")]:
        make_tube_along_points(f"SteeringStalk_{stag}",
                               [(x_cl + side_s * 0.044, 0.395 + dy, 0.740),
                                (x_cl + side_s * 0.132, 0.388 + dy, 0.762)],
                               radius=0.0065, segments=8, samples=5,
                               mat_name="trim_black_matte", col=col, parent=parent)

    sw_piv = make_empty("SteeringWheel_Pivot", location=(x_cl, 0.315 + dy, 0.770),
                        rotation=(col_tilt, 0.0, 0.0), col=col, parent=parent, size=0.025)
    n_rim = 36
    rim_pts = [Vector((0.178 * math.cos(2.0 * math.pi * k / n_rim), 0.0, 0.178 * math.sin(2.0 * math.pi * k / n_rim)))
               for k in range(n_rim)]
    make_tube_along_points("SteeringWheel_Rim_Opel1997", rim_pts, radius=0.0155, segments=12,
                           samples=n_rim, closed=True, mat_name="black_leather", col=col, parent=sw_piv)
    # 3 характерные спицы обновлённого руля Opel Corsa B 1997 (9:00, 3:00, 6:00) + подушка Airbag + 2 кнопки сигнала!
    for sp_tag, p_end in [
        ("L", (-0.170, 0.0, -0.006)), ("R", (0.170, 0.0, -0.006)), ("B", (0.0, 0.0, -0.168)),
    ]:
        make_tube_along_points(f"SteeringWheel_SpokeOpel97_{sp_tag}",
                               [(0.0, 0.016, -0.006), p_end],
                               radius=0.018, segments=10, samples=5,
                               mat_name="interior_dash_top", col=col, parent=sw_piv)
    hub_sw = make_box("SteeringWheel_Airbag_HubOpel97", size=(0.144, 0.048, 0.118),
                      location=(0.0, 0.010, -0.006), bevel=0.026, bevel_segs=3,
                      mat_name="interior_dash_top", col=col, parent=sw_piv)
    add_subsurf(hub_sw, 1, 2)
    # 2 характерные кнопки звукового сигнала Opel по бокам ступицы!
    for side_h, htag in [(-1, "L"), (1, "R")]:
        make_box(f"SteeringWheel_HornButton_{htag}", size=(0.024, 0.012, 0.036),
                 location=(side_h * 0.078, -0.008, -0.006), bevel=0.004,
                 mat_name="trim_black_matte", col=col, parent=sw_piv)
    # 3D-эмблема OPEL BLITZ по центру руля Opel 1997!
    build_opel_blitz_3d("SteeringWheel_OpelBlitz", radius=0.024, depth=0.006,
                        axis="Y", face_sign=-1, col=col, parent=sw_piv,
                        backing=True, loc=(0.0, -0.015, -0.006))

    for ptag, px, py, pz, pw, ph in [
        ("Clutch", -0.425, 0.530, 0.352, 0.046, 0.062),
        ("Brake",  -0.330, 0.530, 0.352, 0.052, 0.062),
        ("Gas",    -0.235, 0.555, 0.338, 0.040, 0.105),
    ]:
        make_box(f"Pedal_Pad_{ptag}", size=(pw, 0.013, ph),
                 location=(px, py, pz), rotation=(0.35, 0.0, 0.0), bevel=0.003,
                 mat_name="rubber_black", col=col, parent=parent)
        make_tube_along_points(f"Pedal_Arm_{ptag}",
                               [(px, py + 0.002, pz + 0.004), (px, 0.625, 0.595)],
                               radius=0.0055, segments=8, samples=5,
                               mat_name="forged_steel", col=col, parent=parent)
    make_box("Driver_DeadPedal_Footrest", size=(0.072, 0.020, 0.185),
             location=(-0.530, 0.585, 0.365), rotation=(0.55, 0.0, 0.0), bevel=0.005,
             mat_name="trim_black_matte", col=col, parent=parent)

    return sw_piv


def _build_seats_with_headrest_posts(col, parent):
    """5-местный салон Opel Corsa B (яркая узорчатая ткань Opel 90-х + 5 подголовников на 10 хромированных штырях!)."""
    tilt_front = 0.22
    tilt_rear  = 0.24

    for side, tag in [(-1, "L"), (1, "R")]:
        sx = side * 0.330
        sy = -0.155
        for dx_r, rtag in [(-0.165, "In"), (0.165, "Out")]:
            z_fl = BS.eval_floorpan_z(sx + dx_r, sy) + 0.036
            make_box(f"Seat_Front_{tag}_Rail_{rtag}", size=(0.032, 0.42, 0.026),
                     location=(sx + dx_r, sy, z_fl + 0.012), bevel=0.004,
                     mat_name="chassis_black", col=col, parent=parent)
            make_box(f"Seat_Front_{tag}_Riser_{rtag}", size=(0.028, 0.32, 0.098),
                     location=(sx + dx_r, sy, z_fl + 0.072), bevel=0.004,
                     mat_name="chassis_black", col=col, parent=parent)

        _make_closed_sculpted_cushion(
            f"Seat_Front_{tag}_Cushion", width=0.468, length=0.465, thickness=0.112, bolster_h=0.032,
            mat_name="seat_bolster_dark", col=col, parent=parent,
            location=(sx, sy + 0.030, 0.366), rotation=(-0.06, 0.0, 0.0)
        )
        c_fab = make_box(f"Seat_Front_{tag}_CushionCenterFabric", size=(0.268, 0.405, 0.016),
                         location=(sx, sy + 0.030, 0.423), rotation=(-0.06, 0.0, 0.0), bevel=0.006,
                         mat_name="seat_center_fabric", col=col, parent=parent)
        assign_planar_uv(c_fab.data, axis="Z")

        for dx_h, htag in [(-0.220, "In"), (0.220, "Out")]:
            make_box(f"Seat_Front_{tag}_ReclineHinge_{htag}", size=(0.026, 0.080, 0.115),
                     location=(sx + dx_h, sy - 0.175, 0.418), bevel=0.006,
                     mat_name="trim_black_matte", col=col, parent=parent)

        y_bk = sy - 0.222
        z_bk = 0.700
        _make_closed_sculpted_cushion(
            f"Seat_Front_{tag}_Backrest", width=0.455, length=0.580, thickness=0.108, bolster_h=0.036,
            mat_name="seat_bolster_dark", col=col, parent=parent,
            location=(sx, y_bk, z_bk), rotation=(-math.pi * 0.5 + tilt_front, 0.0, 0.0)
        )
        b_fab = make_box(f"Seat_Front_{tag}_BackCenterFabric", size=(0.260, 0.016, 0.460),
                         location=(sx, y_bk + 0.052, z_bk), rotation=(tilt_front, 0.0, 0.0), bevel=0.006,
                         mat_name="seat_center_fabric", col=col, parent=parent)
        assign_planar_uv(b_fab.data, axis="Y")

        dy_u, dz_u = -math.sin(tilt_front), math.cos(tilt_front)
        p_top_bk = Vector((sx, y_bk + 0.280 * dy_u, z_bk + 0.280 * dz_u))
        for dx_p, ptag in [(-0.066, "L"), (0.066, "R")]:
            make_cylinder(f"Seat_Front_{tag}_HeadrestGrommet_{ptag}", radius=0.013, depth=0.018,
                          segments=14, axis="Z", location=p_top_bk + Vector((dx_p, 0.0, 0.0)),
                          rotation=(tilt_front, 0.0, 0.0), mat_name="trim_black_matte", col=col, parent=parent)
            make_cylinder(f"Seat_Front_{tag}_HeadrestPost_{ptag}", radius=0.0062, depth=0.175,
                          segments=12, axis="Z",
                          location=p_top_bk + Vector((dx_p, 0.030 * dy_u, 0.030 * dz_u)),
                          rotation=(tilt_front, 0.0, 0.0), mat_name="chrome", col=col, parent=parent)
        p_hr = p_top_bk + Vector((0.0, 0.104 * dy_u, 0.104 * dz_u))
        _make_closed_sculpted_cushion(
            f"Seat_Front_{tag}_Headrest", width=0.238, length=0.172, thickness=0.090, bolster_h=0.008,
            mat_name="seat_bolster_dark", col=col, parent=parent,
            location=p_hr, rotation=(-math.pi * 0.5 + tilt_front - 0.12, 0.0, 0.0)
        )

    # Задний диван 60/40 Corsa B с яркой узорчатой тканью Opel 90-х и 3 подголовниками на 6 хромированных штырях!
    _make_closed_sculpted_cushion(
        "Seat_Rear_Bench_Cushion", width=1.140, length=0.435, thickness=0.125, bolster_h=0.020,
        mat_name="seat_bolster_dark", col=col, parent=parent,
        location=(0.0, -0.825, 0.405), rotation=(-0.05, 0.0, 0.0),
        tunnel_cut_world_y=-0.825
    )
    for rx_f, rtag in [(-0.33, "L"), (0.0, "C"), (0.33, "R")]:
        rf = make_box(f"Seat_Rear_CushionFabric_{rtag}", size=(0.27 if rtag != "C" else 0.21, 0.365, 0.016),
                      location=(rx_f, -0.825, 0.466), rotation=(-0.05, 0.0, 0.0), bevel=0.006,
                      mat_name="seat_center_fabric", col=col, parent=parent)
        assign_planar_uv(rf.data, axis="Z")

    y_rb, z_rb = -1.060, 0.692
    for btag, bx, bw in [("Left60", -0.130, 0.660), ("Right40", 0.378, 0.420)]:
        _make_closed_sculpted_cushion(
            f"Seat_Rear_Backrest_{btag}", width=bw, length=0.520, thickness=0.104, bolster_h=0.015,
            mat_name="seat_bolster_dark", col=col, parent=parent,
            location=(bx, y_rb, z_rb), rotation=(-math.pi * 0.5 + tilt_rear, 0.0, 0.0)
        )
    for rx_b, rtag in [(-0.33, "L"), (0.0, "C"), (0.33, "R")]:
        rbf = make_box(f"Seat_Rear_BackFabric_{rtag}", size=(0.25 if rtag != "C" else 0.20, 0.014, 0.38),
                       location=(rx_b, y_rb + 0.045, z_rb), rotation=(tilt_rear, 0.0, 0.0), bevel=0.006,
                       mat_name="seat_center_fabric", col=col, parent=parent)
        assign_planar_uv(rbf.data, axis="Y")

    dy_r, dz_r = -math.sin(tilt_rear), math.cos(tilt_rear)
    for htag, hx, hw in [("L", -0.355, 0.222), ("C", 0.000, 0.194), ("R", 0.355, 0.222)]:
        p_rt = Vector((hx, y_rb + 0.250 * dy_r, z_rb + 0.250 * dz_r))
        for dx_p, ptag in [(-0.056, "L"), (0.056, "R")]:
            make_cylinder(f"Seat_Rear_HeadrestGrommet_{htag}_{ptag}", radius=0.012, depth=0.016,
                          segments=12, axis="Z", location=p_rt + Vector((dx_p, 0.0, 0.0)),
                          rotation=(tilt_rear, 0.0, 0.0), mat_name="trim_black_matte", col=col, parent=parent)
            make_cylinder(f"Seat_Rear_HeadrestPost_{htag}_{ptag}", radius=0.0058, depth=0.155,
                          segments=10, axis="Z",
                          location=p_rt + Vector((dx_p, 0.024 * dy_r, 0.024 * dz_r)),
                          rotation=(tilt_rear, 0.0, 0.0), mat_name="chrome", col=col, parent=parent)
        p_rhr = p_rt + Vector((0.0, 0.088 * dy_r, 0.088 * dz_r))
        _make_closed_sculpted_cushion(
            f"Seat_Rear_Headrest_{htag}", width=hw, length=0.152, thickness=0.082, bolster_h=0.006,
            mat_name="seat_bolster_dark", col=col, parent=parent,
            location=p_rhr, rotation=(-math.pi * 0.5 + tilt_rear - 0.14, 0.0, 0.0)
        )

    for side, tag in [(-1, "L"), (1, "R")]:
        make_tube_along_points(f"Seatbelt_Front_{tag}",
                               [(side * 0.635, S.Y_B_PILLAR - 0.01, 1.15),
                                (side * 0.698, S.Y_B_PILLAR - 0.01, 0.34)],
                               radius=0.0075, segments=6, samples=6,
                               mat_name="seatbelt_black", col=col, parent=parent)
        make_box(f"Seatbelt_UpperAnchor_{tag}", size=(0.022, 0.032, 0.040),
                 location=(side * 0.635, S.Y_B_PILLAR - 0.01, 1.15), bevel=0.004,
                 mat_name="trim_black_matte", col=col, parent=parent)
        make_box(f"Seatbelt_Buckle_Front_{tag}", size=(0.022, 0.042, 0.068),
                 location=(side * 0.115, -0.265, 0.435), bevel=0.004,
                 mat_name="trim_black_matte", col=col, parent=parent)


def _build_headliner_and_hatch_trunk(col, parent):
    """
    Потолок хэтчбека Opel Corsa B (до Y=-1.505) с вырезом под люк + компактный багажник (260 л)
    с открытой нишей 14" запаски (Y=-1.430), домкратом и подъёмной задней полкой на пивоте!
    """
    def make_hl_patch(name, x0, x1, y0, y1, nx=10, ny=8):
        g = []
        for iy in range(ny):
            y = y0 + (y1 - y0) * iy / (ny - 1)
            xr, _, _ = BS.eval_greenhouse_rail(y)
            xr_in = xr - 0.060
            row = []
            for ix in range(nx):
                u = ix / (nx - 1)
                xa = math.copysign(xr_in, x0) if abs(x0) > 0.40 else x0
                xb = math.copysign(xr_in, x1) if abs(x1) > 0.40 else x1
                x = xa + (xb - xa) * u
                row.append(Vector((x, y, BS.eval_roof_z(x, y) - 0.030)))
            g.append(row)
        o = create_mesh_object(name, build_grid_bmesh(g), mat_name="headliner_grey",
                               col=col, parent=parent, smooth=True)
        add_solidify(o, thickness=0.008, offset=-1.0)
        return o

    # Вырез люка: X in [-0.285, +0.285], Y in [-0.36, +0.01]
    make_hl_patch("Headliner_Front",  -0.50,  0.50,  0.012,  0.100, nx=14, ny=5)
    make_hl_patch("Headliner_Rear",   -0.50,  0.50, -1.505, -0.362, nx=16, ny=12)
    make_hl_patch("Headliner_Side_L", -0.50, -0.287, -0.360, 0.010, nx=5, ny=10)
    make_hl_patch("Headliner_Side_R",  0.287,  0.50, -0.360, 0.010, nx=5, ny=10)

    make_tube_along_points("Rearview_Mirror_Stalk",
                           [(0.0, 0.130, 1.375), (0.0, 0.180, 1.262)],
                           radius=0.0065, segments=8, samples=4, mat_name="trim_black_matte", col=col, parent=parent)
    make_box("Rearview_Mirror_Housing", size=(0.195, 0.026, 0.050),
             location=(0.0, 0.190, 1.262), bevel=0.008, mat_name="trim_black_matte", col=col, parent=parent)
    make_box("Rearview_Mirror_Glass", size=(0.182, 0.005, 0.038),
             location=(0.0, 0.175, 1.262), mat_name="mirror_chrome", col=col, parent=parent)
    for side, tag in [(-1, "L"), (1, "R")]:
        make_box(f"SunVisor_{tag}", size=(0.30, 0.122, 0.015),
                 location=(side * 0.27, 0.080, 1.366), rotation=(0.14, 0.0, 0.0), bevel=0.006,
                 mat_name="headliner_grey", col=col, parent=parent)
        for yr_g, gtag in [(-0.14, "Front"), (-0.82, "Rear")]:
            make_box(f"Roof_GrabHandle_{gtag}_{tag}", size=(0.020, 0.140, 0.024),
                     location=(side * 0.472, yr_g, 1.366), bevel=0.006,
                     mat_name="headliner_grey", col=col, parent=parent)
    make_box("Interior_DomeLight_Front", size=(0.130, 0.074, 0.013),
             location=(0.0, 0.052, 1.378), bevel=0.004, mat_name="interior_light_grey", col=col, parent=parent)

    # Компактный багажник Opel Corsa B с открытой нишей 14" запаски (Y=-1.430, запаска отлично видна!)
    make_box("Trunk_Hatch_FloorFront", size=(0.90, 0.12, 0.018),
             location=(0.0, -1.12, 0.455), bevel=0.005,
             mat_name="trunk_carpet", col=col, parent=parent)
    for side_f, ftag in [(-1, "L"), (1, "R")]:
        make_box(f"Trunk_Hatch_FloorSide_{ftag}", size=(0.22, 0.56, 0.018),
                 location=(side_f * 0.38, -1.43, 0.455), bevel=0.005,
                 mat_name="trunk_carpet", col=col, parent=parent)
    make_box("Trunk_Hatch_FloorRearLip", size=(0.88, 0.09, 0.018),
             location=(0.0, -1.685, 0.455), bevel=0.005,
             mat_name="trunk_carpet", col=col, parent=parent)

    for side, tag in [(-1, "L"), (1, "R")]:
        make_box(f"Trunk_SideTrim_Lower_{tag}", size=(0.072, 0.50, 0.410),
                 location=(side * 0.488, -1.38, 0.654), bevel=0.015,
                 mat_name="trunk_carpet", col=col, parent=parent)
        make_box(f"Trunk_WheelArch_CarpetCover_{tag}", size=(0.125, 0.38, 0.280),
                 location=(side * 0.455, -1.30, 0.590), bevel=0.030,
                 mat_name="trunk_carpet", col=col, parent=parent)
        make_box(f"Trunk_ParcelShelf_SideSupport_{tag}", size=(0.075, 0.46, 0.026),
                 location=(side * 0.478, -1.38, 0.862), bevel=0.006,
                 mat_name="interior_grey_plastic", col=col, parent=parent)

    # Съёмная подъёмная полка багажника хэтчбека (в закрытом состоянии плотно лежит на SideSupport — 0 мм BVH,
    # а при открытии 5-й двери поднимается вверх на 48° драйвером open_trunk, открывая обзор на 14" запаску!)
    shelf_piv = make_empty("Trunk_ParcelShelf_Pivot", location=(0.0, -1.165, 0.882),
                           col=col, parent=parent, size=0.022)
    make_box("Trunk_ParcelShelf_Board", size=(0.94, 0.43, 0.018),
             location=(0.0, -0.215, 0.0), bevel=0.006,
             mat_name="trunk_carpet", col=col, parent=shelf_piv)
    for side_h, htag in [(-1, "L"), (1, "R")]:
        make_cylinder(f"Trunk_ParcelShelf_HingePin_{htag}", radius=0.008, depth=0.038, segments=12,
                      axis="X", location=(side_h * 0.478, 0.0, -0.006),
                      mat_name="trim_black_matte", col=col, parent=shelf_piv)

    # Компактный органайзер с домкратом и ключом в багажнике сбоку от 14" запаски (чтобы турбинный диск был на виду!)
    make_box("SpareWheel_ToolTray_Side", size=(0.130, 0.240, 0.064),
             location=(-0.380, -1.430, 0.495), bevel=0.010,
             mat_name="trim_black_matte", col=col, parent=parent)
    make_box("Spare_ScissorJack", size=(0.044, 0.185, 0.036),
             location=(-0.395, -1.430, 0.532), bevel=0.005,
             mat_name="chassis_black", col=col, parent=parent)
    make_tube_along_points("Spare_LugWrench",
                           [(-0.345, -1.50, 0.530), (-0.345, -1.36, 0.530), (-0.320, -1.34, 0.530)],
                           radius=0.007, segments=8, samples=8, mat_name="machined_steel", col=col, parent=parent)
    return shelf_piv


def build_interior(root_parent):
    """Собирает весь округлый салон и багажник Opel Corsa B (1997 Facelift), возвращает (sw_piv, shelf_piv)."""
    col = get_or_create_collection("10_Interior_Cabin_Trunk")
    _build_floor_carpet_and_mats(col, root_parent)
    sw_piv = _build_dashboard_console_steering(col, root_parent)
    _build_seats_with_headrest_posts(col, root_parent)
    shelf_piv = _build_headliner_and_hatch_trunk(col, root_parent)
    return sw_piv, shelf_piv
