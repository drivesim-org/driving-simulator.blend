# -*- coding: utf-8 -*-
"""
Аутентичный салон и багажник универсала Opel Astra G Caravan (1998, 1-в-1 с фото 04!):
- Ковёр пола строго по BS.eval_floorpan_z + 32 мм (0 пересечений!) + 4 коврика;
- Строгая эргономичная торпедо Opel Astra G:
  * Янтарно-жёлтая (#FFAA22) приборная панель (тахометр + спидометр 0..220 + температура + топливо);
  * Характерный ВЕРХНИЙ янтарный информационный дисплей Opel TID/MID ('14:25 · 19.5°C · OPEL ASTRA G')
    по центру над дефлекторами с красной кнопкой аварийки между ними;
  * Штатная магнитола Opel CAR 400 / CDR 500 + 3 классические объёмные крутилки климата Opel внизу;
  * Левый блок управления светом Opel + 3-спицевый руль Opel с трапециевидной подушкой и 3D-молнией Opel Blitz!;
- 5-местный салон (2 передних кресла + задний диван 60/40 с 5 подголовниками на 10 хромированных штырях!);
- Просторный багажник Caravan со шторкой, боковыми стенками, фальшполом и 15" запаской в нише пола!
"""

import math
import bpy
import bmesh
from mathutils import Vector

import specs as S
import body_surface as BS
from build_body import build_opel_blitz_3d
from geom_utils import (
    get_or_create_collection, make_empty, create_mesh_object,
    build_grid_bmesh, make_box, make_cylinder, make_hollow_cylinder,
    make_tube_along_points, add_subsurf, add_solidify, assign_planar_uv,
)


def _make_closed_sculpted_cushion(name, width, length, thickness, bolster_h,
                                  mat_name, col, parent, location=(0, 0, 0), rotation=(0, 0, 0),
                                  nx=14, ny=12, tunnel_cut_world_y=None):
    """Строит замкнутую эргономичную подушку/спинку кресла Opel Astra G с боковой поддержкой."""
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


def _build_floor_carpet_and_mats(col, parent):
    """Формованный ковёр пола (+32 мм выше BS.eval_floorpan_z) + 4 коврика."""
    nx, ny = 22, 24
    grid = []
    for iy in range(ny):
        y = -0.96 + (0.85 - (-0.96)) * iy / (ny - 1)
        x_lim = BS.eval_x_sill(y) - 0.086
        row = []
        for ix in range(nx):
            x = -x_lim + 2.0 * x_lim * ix / (nx - 1)
            z = BS.eval_floorpan_z(x, y) + 0.032
            row.append(Vector((x, y, z)))
        grid.append(row)
    create_mesh_object("Interior_Floor_Carpet", build_grid_bmesh(grid),
                       mat_name="carpet_anthracite", col=col, parent=parent, smooth=True)

    for mtag, mx, my, mw, ml in [
        ("FL", -0.36, 0.44, 0.39, 0.49),
        ("FR",  0.36, 0.44, 0.39, 0.49),
        ("RL", -0.36, -0.38, 0.37, 0.37),
        ("RR",  0.36, -0.38, 0.37, 0.37),
    ]:
        z_m = BS.eval_floorpan_z(mx, my) + 0.042
        make_box(f"Floor_Mat_{mtag}", size=(mw, ml, 0.008),
                 location=(mx, my, z_m), bevel=0.003,
                 mat_name="seat_bolster_dark", col=col, parent=parent)


def _build_dashboard_console_steering(col, parent):
    """
    Аутентичная торпедо и центральная консоль Opel Astra G (1998, 1-в-1 с фото 04!):
    - Янтарная приборная панель (#FFAA22, 4 шкалы: Temp + Tach + Speedo 0..220 + Fuel);
    - Верхний янтарный информационный дисплей Opel TID/MID ('14:25 · 19.5°C · OPEL ASTRA G') в нише;
    - Двойной центральный дефлектор с красной кнопкой аварийки строго по центру;
    - Штатная магнитола Opel CAR 400 / CDR 500;
    - 3 классические круглые крутилки климата Opel (сине-красная температура, 1-2-3-4, обдув) + 2 кнопки ниже;
    - 3-спицевый руль Opel с трапециевидной подушкой и объёмной 3D-эмблемой Opel Blitz!
    """
    # 1. Главная верхняя панель торпедо (с плавными козырьками над приборкой и над центральным дисплеем TID!)
    nx, ny = 24, 10
    g_dash = []
    for iy in range(ny):
        ty = iy / (ny - 1)
        y = 0.870 - ty * (0.870 - 0.505)
        row = []
        for ix in range(nx):
            u = -1.0 + 2.0 * ix / (nx - 1)
            x = u * 0.684
            z = 0.860 - 0.030 * (ty ** 1.35) + 0.010 * (1.0 - u * u)
            # Козырёк приборной панели водителя (-0.55..-0.12)
            if -0.55 < x < -0.12 and ty > 0.20:
                k_hood = math.sin(max(0.0, min(1.0, (x + 0.55) / 0.43)) * math.pi)
                z += 0.068 * (k_hood ** 0.80) * math.sin(min(1.0, (ty - 0.20) / 0.80) * math.pi * 0.65)
            # Лёгкий верхний горб-козырёк над информационным дисплеем TID/MID по центру (-0.11..+0.11, фото 04!)
            if -0.11 < x < 0.11 and ty > 0.28:
                k_tid = math.sin(max(0.0, min(1.0, (x + 0.11) / 0.22)) * math.pi)
                z += 0.032 * (k_tid ** 0.85) * math.sin(min(1.0, (ty - 0.28) / 0.72) * math.pi * 0.65)
            row.append(Vector((x, y, z)))
        g_dash.append(row)
    dash_o = create_mesh_object("Dashboard_Upper_SoftPad",
                                build_grid_bmesh(g_dash, flange_depth=0.022, flange_dir=(0, 0, -1)),
                                mat_name="interior_dash_top", col=col, parent=parent,
                                smooth=True, edge_split_deg=50.0)
    add_subsurf(dash_o, 1, 1)

    # Левая и правая нижние панели торпедо + перчаточный ящик (бардачок с ручкой как на фото 04!)
    make_box("Dashboard_Lower_Left", size=(0.55, 0.30, 0.175),
             location=(-0.405, 0.675, 0.665), bevel=0.016,
             mat_name="interior_dash_top", col=col, parent=parent)
    make_box("Dashboard_Lower_Right", size=(0.55, 0.30, 0.195),
             location=(0.405, 0.675, 0.715), bevel=0.016,
             mat_name="interior_dash_top", col=col, parent=parent)
    make_box("Dashboard_Glovebox_Door", size=(0.44, 0.036, 0.155),
             location=(0.395, 0.525, 0.650), rotation=(-0.15, 0.0, 0.0), bevel=0.008,
             mat_name="interior_dash_top", col=col, parent=parent)
    make_box("Dashboard_Glovebox_Handle", size=(0.068, 0.018, 0.026),
             location=(0.395, 0.506, 0.700), bevel=0.004,
             mat_name="trim_black_matte", col=col, parent=parent)
    for side, tag in [(-1, "L"), (1, "R")]:
        make_box(f"Dashboard_SideEndCap_{tag}", size=(0.020, 0.33, 0.212),
                 location=(side * 0.680, 0.68, 0.730), bevel=0.010,
                 mat_name="interior_dash_top", col=col, parent=parent)
        make_box(f"Dashboard_SideVent_{tag}", size=(0.105, 0.028, 0.062),
                 location=(side * 0.585, 0.506, 0.785), bevel=0.005,
                 mat_name="trim_black_matte", col=col, parent=parent)

    # Классический блок управления светом Opel слева под левым дефлектором (фото 04!)
    make_box("Opel_LightSwitch_Unit", size=(0.095, 0.026, 0.102),
             location=(-0.580, 0.512, 0.688), bevel=0.006,
             mat_name="trim_black_matte", col=col, parent=parent)
    make_cylinder("Opel_LightSwitch_RotaryKnob", radius=0.019, depth=0.022, segments=20,
                  axis="Y", location=(-0.582, 0.495, 0.708), bevel=0.003,
                  mat_name="trim_black_matte", col=col, parent=parent)
    for dx_b, btag in [(-0.022, "FogF"), (0.022, "FogR")]:
        make_box(f"Opel_LightSwitch_Btn_{btag}", size=(0.024, 0.014, 0.022),
                 location=(-0.580 + dx_b, 0.497, 0.658), bevel=0.002,
                 mat_name="interior_grey_plastic", col=col, parent=parent)

    # 2. ПРИБОРНАЯ ПАНЕЛЬ OPEL ASTRA G С ЯНТАРНОЙ (#FFAA22) ПОДСВЕТКОЙ (4 ШКАЛЫ, ФОТО 04!)
    x_cl = -0.335
    make_box("GaugeCluster_RecessBack", size=(0.338, 0.058, 0.132),
             location=(x_cl, 0.538, 0.802), bevel=0.010,
             mat_name="trim_black_matte", col=col, parent=parent)
    for dx_s, stag in [(-0.162, "L"), (0.162, "R")]:
        make_box(f"GaugeCluster_SideHood_{stag}", size=(0.018, 0.095, 0.130),
                 location=(x_cl + dx_s, 0.486, 0.802), bevel=0.006,
                 mat_name="interior_dash_top", col=col, parent=parent)
    make_box("GaugeCluster_TopVisor", size=(0.348, 0.108, 0.022),
             location=(x_cl, 0.480, 0.872), rotation=(0.10, 0.0, 0.0), bevel=0.008,
             mat_name="interior_dash_top", col=col, parent=parent)
    gc_face = make_box("GaugeCluster_Face_OpelAmber", size=(0.308, 0.006, 0.114),
                       location=(x_cl, 0.498, 0.800), rotation=(-0.18, 0.0, 0.0),
                       mat_name="gauge_cluster", col=col, parent=parent)
    assign_planar_uv(gc_face.data, axis="Y", flip_x=False, flip_y=False)
    # 4 хромированных ободка циферблатов Astra G (малый Temp, крупные Tach и Speedo, малый Fuel — точно по текстуре!)
    for dx_r, rr, dz_r, rtag in [
        (-0.120, 0.023, -0.012, "Temp"),
        (-0.046, 0.044, -0.001, "Tach"),
        ( 0.046, 0.044, -0.001, "Speedo"),
        ( 0.120, 0.023, -0.012, "Fuel"),
    ]:
        make_hollow_cylinder(f"GaugeCluster_Ring_{rtag}", r_outer=rr, r_inner=rr - 0.0035,
                             depth=0.014, segments=28, axis="Y",
                             location=(x_cl + dx_r, 0.490, 0.800 + dz_r), rotation=(-0.18, 0.0, 0.0),
                             mat_name="chrome", col=col, parent=parent)

    # 3. ЦЕНТРАЛЬНАЯ КОНСОЛЬ OPEL ASTRA G (1-в-1 С ФОТО 04!)
    # Наклон -0.16 рад вокруг X: центр Z=0.690, Y=0.495 -> y_face(z) = 0.465 + (z - 0.690) * 0.161
    tilt_cc = -0.16
    def cc_y(z, off=0.0):
        return 0.468 + (z - 0.690) * math.tan(-tilt_cc) + off

    # Сатинированная титаново-серебристая рамка центральной консоли Opel (фото 04!)
    make_box("CenterConsole_OpelSatin_Fascia", size=(0.244, 0.062, 0.410),
             location=(0.0, 0.502, 0.690), rotation=(tilt_cc, 0.0, 0.0), bevel=0.012,
             mat_name="opel_console_satin", col=col, parent=parent)

    # 3а) ВЕРХНИЙ ЯНТАРНЫЙ ИНФОРМАЦИОННЫЙ ДИСПЛЕЙ OPEL TID/MID В ГЛУБОКОЙ НИШЕ (Z=0.858, фото 04!)
    make_box("Opel_TID_HoodFrame", size=(0.184, 0.036, 0.056),
             location=(0.0, cc_y(0.858, 0.014), 0.858), rotation=(tilt_cc, 0.0, 0.0), bevel=0.008,
             mat_name="trim_black_matte", col=col, parent=parent)
    tid_scr = make_box("Opel_TID_AmberScreen", size=(0.164, 0.008, 0.044),
                       location=(0.0, cc_y(0.858, -0.009), 0.858), rotation=(tilt_cc, 0.0, 0.0),
                       mat_name="opel_tid_display", col=col, parent=parent)
    assign_planar_uv(tid_scr.data, axis="Y", flip_x=False, flip_y=False)

    # 3б) Двойной центральный воздуховод с КРАСНОЙ КНОПКОЙ АВАРИЙКИ СТРОГО ПО ЦЕНТРУ (Z=0.790, фото 04!)
    for dx_v, vtag in [(-0.058, "L"), (0.058, "R")]:
        make_box(f"Center_AirVent_{vtag}", size=(0.088, 0.026, 0.052),
                 location=(dx_v, cc_y(0.790, -0.002), 0.790), rotation=(tilt_cc, 0.0, 0.0), bevel=0.004,
                 mat_name="trim_black_matte", col=col, parent=parent)
    make_box("Hazard_Button_CenterBlock", size=(0.026, 0.024, 0.050),
             location=(0.0, cc_y(0.790, -0.004), 0.790), rotation=(tilt_cc, 0.0, 0.0), bevel=0.003,
             mat_name="trim_black_matte", col=col, parent=parent)
    make_box("Hazard_Button_Red", size=(0.020, 0.018, 0.032),
             location=(0.0, cc_y(0.790, -0.012), 0.790), rotation=(tilt_cc, 0.0, 0.0), bevel=0.002,
             mat_name="door_warning_red", col=col, parent=parent)

    # 3в) Штатная 1-DIN магнитола OPEL CAR 400 / CDR 500 (Z=0.718, фото 04!)
    rad = make_box("Radio_Opel_CAR400_CDR500", size=(0.194, 0.024, 0.058),
                   location=(0.0, cc_y(0.718, -0.004), 0.718), rotation=(tilt_cc, 0.0, 0.0), bevel=0.003,
                   mat_name="opel_radio", col=col, parent=parent)
    assign_planar_uv(rad.data, axis="Y", flip_x=False, flip_y=False)

    # 3г) 3 КЛАССИЧЕСКИЕ КРУГЛЫЕ КРУТИЛКИ КЛИМАТА OPEL ВНИЗУ + 2 КНОПКИ (Z=0.630, 1-в-1 с фото 04!)
    hvac_pl = make_box("Opel_HVAC_ScalePlate", size=(0.198, 0.014, 0.068),
                       location=(0.0, cc_y(0.634, -0.002), 0.634), rotation=(tilt_cc, 0.0, 0.0), bevel=0.004,
                       mat_name="opel_hvac_plate", col=col, parent=parent)
    assign_planar_uv(hvac_pl.data, axis="Y", flip_x=False, flip_y=False)
    for dx_k, ktag, krot in [(-0.064, "Temp", 0.35), (0.0, "Fan", -0.25), (0.064, "Mode", 0.55)]:
        y_k = cc_y(0.634, -0.014)
        make_cylinder(f"Opel_HVAC_KnobBody_{ktag}", radius=0.022, depth=0.024, segments=22,
                      axis="Y", location=(dx_k, y_k, 0.634), rotation=(tilt_cc, 0.0, 0.0),
                      bevel=0.003, mat_name="trim_black_matte", col=col, parent=parent)
        make_hollow_cylinder(f"Opel_HVAC_KnobRing_{ktag}", r_outer=0.0235, r_inner=0.020, depth=0.006,
                             segments=22, axis="Y", location=(dx_k, y_k - 0.008, 0.634),
                             rotation=(tilt_cc, 0.0, 0.0), mat_name="chrome", col=col, parent=parent)
        # Рельефная ручка-перемычка на крутилке Opel!
        make_box(f"Opel_HVAC_KnobBar_{ktag}", size=(0.008, 0.012, 0.036),
                 location=(dx_k, y_k - 0.012, 0.634), rotation=(tilt_cc, krot, 0.0),
                 bevel=0.002, mat_name="interior_grey_plastic", col=col, parent=parent)
    # 2 классические нижние кнопки под крутилками климата (рециркуляция + обогрев заднего стекла)
    for dx_b, btag in [(-0.036, "Recirc"), (0.036, "RearDefrost")]:
        make_box(f"Opel_HVAC_Btn_{btag}", size=(0.044, 0.016, 0.018),
                 location=(dx_b, cc_y(0.584, -0.008), 0.584), rotation=(tilt_cc, 0.0, 0.0),
                 bevel=0.003, mat_name="trim_black_matte", col=col, parent=parent)

    # Вещевая ниша и выдвижная пепельница внизу центральной консоли (Z=0.525, фото 04!)
    make_box("CenterConsole_StorageCubby", size=(0.175, 0.036, 0.046),
             location=(0.0, cc_y(0.532, 0.004), 0.532), rotation=(tilt_cc, 0.0, 0.0),
             bevel=0.005, mat_name="trim_black_matte", col=col, parent=parent)

    # 4. П-ОБРАЗНЫЙ НИЖНИЙ ТОННЕЛЬ ЦЕНТРАЛЬНОЙ КОНСОЛИ (ОТКРЫТ СНИЗУ — 0 ОВЕРЛАПА С ПОЛОМ!)
    g_tun = []
    for iy in range(10):
        y = 0.51 - iy * (0.51 - (-0.42)) / 9.0
        z_fl = BS.eval_floorpan_z(0.112, y) + 0.036
        z_top = 0.440 if y > 0.10 else 0.420
        g_tun.append([
            Vector((-0.115, y, z_fl)),
            Vector((-0.102, y, z_top)),
            Vector(( 0.102, y, z_top)),
            Vector(( 0.115, y, z_fl)),
        ])
    create_mesh_object("CenterConsole_Tunnel_Housing", build_grid_bmesh(g_tun, closed_v=False),
                       mat_name="interior_grey_plastic", col=col, parent=parent,
                       smooth=True, edge_split_deg=42.0)

    # Рычаг 5-МКПП Opel F23 с кожаным чехлом, серебристой рамкой и круглой рукояткой (фото 04!)
    make_box("Shifter_Trim_Bezel", size=(0.122, 0.142, 0.012),
             location=(0.0, 0.250, 0.446), bevel=0.004,
             mat_name="opel_console_satin", col=col, parent=parent)
    g_boot = []
    for (zb, rx_b, ry_b) in [
        (0.446, 0.055, 0.062), (0.474, 0.043, 0.049),
        (0.502, 0.035, 0.039), (0.530, 0.022, 0.024), (0.558, 0.013, 0.014),
    ]:
        g_boot.append([Vector((rx_b * math.cos(2.0 * math.pi * k / 20),
                               0.250 + ry_b * math.sin(2.0 * math.pi * k / 20), zb)) for k in range(20)])
    create_mesh_object("Shifter_Leather_Boot", build_grid_bmesh(g_boot, closed_v=True),
                       mat_name="black_leather", col=col, parent=parent, smooth=True)
    make_cylinder("Shifter_Stalk", radius=0.008, depth=0.065, segments=12,
                  axis="Z", location=(0.0, 0.250, 0.580),
                  mat_name="chrome", col=col, parent=parent)
    make_cylinder("Shifter_Knob_F23_5Speed", radius=0.023, depth=0.046, segments=22,
                  axis="Z", location=(0.0, 0.250, 0.616), bevel=0.016,
                  mat_name="black_leather", col=col, parent=parent)
    make_cylinder("Shifter_Knob_TopCap", radius=0.015, depth=0.006, segments=18,
                  axis="Z", location=(0.0, 0.250, 0.640),
                  mat_name="opel_console_satin", col=col, parent=parent)

    # Рычаг ручного тормоза (ручник) + вещевой отсек между сиденьями
    make_tube_along_points("Handbrake_Lever_Leather",
                           [(-0.042, -0.04, 0.432), (-0.042, 0.12, 0.488)],
                           radius=0.015, segments=12, samples=6,
                           mat_name="black_leather", col=col, parent=parent)
    make_cylinder("Handbrake_ReleaseButton", radius=0.008, depth=0.016, segments=12,
                  axis="Y", location=(-0.042, 0.128, 0.491),
                  mat_name="chrome", col=col, parent=parent)
    make_box("Center_Armrest_Box", size=(0.150, 0.285, 0.100),
             location=(0.0, -0.25, 0.548), bevel=0.018,
             mat_name="black_leather", col=col, parent=parent)
    make_box("Center_Armrest_Pedestal", size=(0.128, 0.160, 0.108),
             location=(0.0, -0.30, 0.464), bevel=0.008,
             mat_name="interior_grey_plastic", col=col, parent=parent)

    # 5. РУЛЕВАЯ КОЛОНКА + ФИРМЕННЫЙ 3-СПИЦЕВЫЙ РУЛЬ OPEL ASTRA G С 3D-МОЛНИЕЙ OPEL BLITZ (ФОТО 04!)
    col_tilt = math.radians(-22.0)
    make_box("SteeringColumn_Shroud", size=(0.105, 0.215, 0.095),
             location=(x_cl, 0.440, 0.740), rotation=(col_tilt, 0.0, 0.0), bevel=0.014,
             mat_name="trim_black_matte", col=col, parent=parent)
    for side_s, stag in [(-1, "TurnSignal"), (1, "Wipers")]:
        make_tube_along_points(f"SteeringStalk_{stag}",
                               [(x_cl + side_s * 0.048, 0.395, 0.764),
                                (x_cl + side_s * 0.145, 0.388, 0.786)],
                               radius=0.007, segments=8, samples=5,
                               mat_name="trim_black_matte", col=col, parent=parent)

    sw_piv = make_empty("SteeringWheel_Pivot", location=(x_cl, 0.308, 0.792),
                        rotation=(col_tilt, 0.0, 0.0), col=col, parent=parent, size=0.025)
    n_rim = 36
    rim_pts = [Vector((0.184 * math.cos(2.0 * math.pi * k / n_rim), 0.0, 0.184 * math.sin(2.0 * math.pi * k / n_rim)))
               for k in range(n_rim)]
    make_tube_along_points("SteeringWheel_Rim_Leather", rim_pts, radius=0.017, segments=12,
                           samples=n_rim, closed=True, mat_name="black_leather", col=col, parent=sw_piv)
    # 3 спицы руля Opel Astra G (две верхние боковые + широкая нижняя спица, фото 04!)
    for sp_tag, p_end in [("L", (-0.174, 0.0, 0.006)), ("R", (0.174, 0.0, 0.006)), ("Bot", (0.0, 0.0, -0.174))]:
        make_tube_along_points(f"SteeringWheel_Spoke_{sp_tag}",
                               [(0.0, 0.022, -0.006), p_end],
                               radius=0.018, segments=10, samples=5,
                               mat_name="black_leather", col=col, parent=sw_piv)
    # Характерная плавная трапециевидная центральная подушка Airbag Opel Astra G (фото 04!)
    pad_u = make_box("SteeringWheel_Airbag_UpperPad", size=(0.168, 0.054, 0.072),
                     location=(0.0, 0.014, 0.012), bevel=0.024, bevel_segs=3,
                     mat_name="interior_dash_top", col=col, parent=sw_piv)
    add_subsurf(pad_u, 1, 1)
    pad_l = make_box("SteeringWheel_Airbag_LowerTaper", size=(0.108, 0.052, 0.084),
                     location=(0.0, 0.014, -0.032), bevel=0.024, bevel_segs=3,
                     mat_name="interior_dash_top", col=col, parent=sw_piv)
    add_subsurf(pad_l, 1, 1)
    # 3D-эмблема Opel Blitz в хромированном кольце по центру подушки руля (фото 04!)
    build_opel_blitz_3d("SteeringWheel_OpelBlitz", radius=0.025, depth=0.006,
                        axis="Y", face_sign=-1, col=col, parent=sw_piv,
                        backing=True, loc=(0.0, -0.015, 0.012))

    # Педальный узел (сцепление, тормоз, газ + площадка отдыха левой ноги)
    for ptag, px, py, pz, pw, ph in [
        ("Clutch", -0.460, 0.720, 0.362, 0.052, 0.068),
        ("Brake",  -0.360, 0.720, 0.362, 0.058, 0.068),
        ("Gas",    -0.255, 0.745, 0.348, 0.044, 0.115),
    ]:
        make_box(f"Pedal_Pad_{ptag}", size=(pw, 0.014, ph),
                 location=(px, py, pz), rotation=(0.35, 0.0, 0.0), bevel=0.003,
                 mat_name="rubber_black", col=col, parent=parent)
        make_tube_along_points(f"Pedal_Arm_{ptag}",
                               [(px, py + 0.008, pz + 0.010), (px, 0.805, 0.580)],
                               radius=0.006, segments=8, samples=5,
                               mat_name="forged_steel", col=col, parent=parent)
    make_box("Driver_DeadPedal_Footrest", size=(0.080, 0.022, 0.200),
             location=(-0.575, 0.778, 0.378), rotation=(0.55, 0.0, 0.0), bevel=0.005,
             mat_name="trim_black_matte", col=col, parent=parent)

    return sw_piv


def _build_seats_with_headrest_posts(col, parent):
    """5-местный салон Opel Astra G Caravan с 5 подголовниками на 10 хромированных штырях с втулками (0 висящих!)."""
    tilt_front = 0.22
    tilt_rear  = 0.25

    for side, tag in [(-1, "L"), (1, "R")]:
        sx = side * 0.355
        sy = -0.020
        for dx_r, rtag in [(-0.180, "In"), (0.180, "Out")]:
            z_fl = BS.eval_floorpan_z(sx + dx_r, sy) + 0.036
            make_box(f"Seat_Front_{tag}_Rail_{rtag}", size=(0.034, 0.43, 0.028),
                     location=(sx + dx_r, sy, z_fl + 0.012), bevel=0.004,
                     mat_name="chassis_black", col=col, parent=parent)
            make_box(f"Seat_Front_{tag}_Riser_{rtag}", size=(0.030, 0.33, 0.104),
                     location=(sx + dx_r, sy, z_fl + 0.078), bevel=0.004,
                     mat_name="chassis_black", col=col, parent=parent)

        _make_closed_sculpted_cushion(
            f"Seat_Front_{tag}_Cushion", width=0.505, length=0.490, thickness=0.116, bolster_h=0.036,
            mat_name="seat_bolster_dark", col=col, parent=parent,
            location=(sx, sy + 0.035, 0.378), rotation=(-0.06, 0.0, 0.0)
        )
        make_box(f"Seat_Front_{tag}_CushionCenterFabric", size=(0.280, 0.430, 0.016),
                 location=(sx, sy + 0.035, 0.436), rotation=(-0.06, 0.0, 0.0), bevel=0.006,
                 mat_name="seat_center_fabric", col=col, parent=parent)

        for dx_h, htag in [(-0.240, "In"), (0.240, "Out")]:
            make_box(f"Seat_Front_{tag}_ReclineHinge_{htag}", size=(0.028, 0.084, 0.118),
                     location=(sx + dx_h, sy - 0.182, 0.432), bevel=0.006,
                     mat_name="trim_black_matte", col=col, parent=parent)
        make_cylinder(f"Seat_Front_{tag}_ReclineWheel", radius=0.034, depth=0.022, segments=18,
                      axis="X", location=(sx - side * 0.260, sy - 0.182, 0.422),
                      mat_name="trim_black_matte", col=col, parent=parent)

        y_bk = sy - 0.232
        z_bk = 0.720
        _make_closed_sculpted_cushion(
            f"Seat_Front_{tag}_Backrest", width=0.488, length=0.605, thickness=0.114, bolster_h=0.040,
            mat_name="seat_bolster_dark", col=col, parent=parent,
            location=(sx, y_bk, z_bk), rotation=(-math.pi * 0.5 + tilt_front, 0.0, 0.0)
        )
        make_box(f"Seat_Front_{tag}_BackCenterFabric", size=(0.270, 0.016, 0.480),
                 location=(sx, y_bk + 0.055, z_bk), rotation=(tilt_front, 0.0, 0.0), bevel=0.006,
                 mat_name="seat_center_fabric", col=col, parent=parent)

        dy_u, dz_u = -math.sin(tilt_front), math.cos(tilt_front)
        p_top_bk = Vector((sx, y_bk + 0.292 * dy_u, z_bk + 0.292 * dz_u))
        for dx_p, ptag in [(-0.072, "L"), (0.072, "R")]:
            make_cylinder(f"Seat_Front_{tag}_HeadrestGrommet_{ptag}", radius=0.014, depth=0.018,
                          segments=14, axis="Z", location=p_top_bk + Vector((dx_p, 0.0, 0.0)),
                          rotation=(tilt_front, 0.0, 0.0), mat_name="trim_black_matte", col=col, parent=parent)
            make_cylinder(f"Seat_Front_{tag}_HeadrestPost_{ptag}", radius=0.0065, depth=0.185,
                          segments=12, axis="Z",
                          location=p_top_bk + Vector((dx_p, 0.032 * dy_u, 0.032 * dz_u)),
                          rotation=(tilt_front, 0.0, 0.0), mat_name="chrome", col=col, parent=parent)
        p_hr = p_top_bk + Vector((0.0, 0.108 * dy_u, 0.108 * dz_u))
        _make_closed_sculpted_cushion(
            f"Seat_Front_{tag}_Headrest", width=0.252, length=0.182, thickness=0.096, bolster_h=0.008,
            mat_name="seat_bolster_dark", col=col, parent=parent,
            location=p_hr, rotation=(-math.pi * 0.5 + tilt_front - 0.12, 0.0, 0.0)
        )

    # Задний диван 60/40 + 3 задних подголовника на 6 хромированных штырях!
    _make_closed_sculpted_cushion(
        "Seat_Rear_Bench_Cushion", width=1.260, length=0.470, thickness=0.130, bolster_h=0.022,
        mat_name="seat_bolster_dark", col=col, parent=parent,
        location=(0.0, -0.710, 0.418), rotation=(-0.05, 0.0, 0.0),
        tunnel_cut_world_y=-0.710
    )
    for rx_f, rtag in [(-0.36, "L"), (0.0, "C"), (0.36, "R")]:
        make_box(f"Seat_Rear_CushionFabric_{rtag}", size=(0.29 if rtag != "C" else 0.23, 0.39, 0.015),
                 location=(rx_f, -0.710, 0.482), rotation=(-0.05, 0.0, 0.0), bevel=0.006,
                 mat_name="seat_center_fabric", col=col, parent=parent)

    y_rb, z_rb = -0.955, 0.720
    for btag, bx, bw in [("Left60", -0.142, 0.725), ("Right40", 0.415, 0.468)]:
        _make_closed_sculpted_cushion(
            f"Seat_Rear_Backrest_{btag}", width=bw, length=0.550, thickness=0.108, bolster_h=0.016,
            mat_name="seat_bolster_dark", col=col, parent=parent,
            location=(bx, y_rb, z_rb), rotation=(-math.pi * 0.5 + tilt_rear, 0.0, 0.0)
        )
    make_box("Seat_Rear_CenterArmrest", size=(0.210, 0.026, 0.335),
             location=(0.0, y_rb + 0.051, z_rb - 0.035), rotation=(tilt_rear, 0.0, 0.0), bevel=0.008,
             mat_name="seat_bolster_dark", col=col, parent=parent)

    dy_r, dz_r = -math.sin(tilt_rear), math.cos(tilt_rear)
    for htag, hx, hw in [("L", -0.390, 0.240), ("C", 0.000, 0.210), ("R", 0.390, 0.240)]:
        p_rt = Vector((hx, y_rb + 0.265 * dy_r, z_rb + 0.265 * dz_r))
        for dx_p, ptag in [(-0.060, "L"), (0.060, "R")]:
            make_cylinder(f"Seat_Rear_HeadrestGrommet_{htag}_{ptag}", radius=0.013, depth=0.016,
                          segments=12, axis="Z", location=p_rt + Vector((dx_p, 0.0, 0.0)),
                          rotation=(tilt_rear, 0.0, 0.0), mat_name="trim_black_matte", col=col, parent=parent)
            make_cylinder(f"Seat_Rear_HeadrestPost_{htag}_{ptag}", radius=0.006, depth=0.165,
                          segments=10, axis="Z",
                          location=p_rt + Vector((dx_p, 0.025 * dy_r, 0.025 * dz_r)),
                          rotation=(tilt_rear, 0.0, 0.0), mat_name="chrome", col=col, parent=parent)
        p_rhr = p_rt + Vector((0.0, 0.094 * dy_r, 0.094 * dz_r))
        _make_closed_sculpted_cushion(
            f"Seat_Rear_Headrest_{htag}", width=hw, length=0.162, thickness=0.086, bolster_h=0.006,
            mat_name="seat_bolster_dark", col=col, parent=parent,
            location=p_rhr, rotation=(-math.pi * 0.5 + tilt_rear - 0.14, 0.0, 0.0)
        )

    for side, tag in [(-1, "L"), (1, "R")]:
        make_tube_along_points(f"Seatbelt_Front_{tag}",
                               [(side * 0.644, S.Y_B_PILLAR - 0.01, 1.17),
                                (side * 0.664, S.Y_B_PILLAR - 0.01, 0.42)],
                               radius=0.008, segments=6, samples=6,
                               mat_name="seatbelt_black", col=col, parent=parent)
        make_box(f"Seatbelt_Buckle_Front_{tag}", size=(0.024, 0.044, 0.072),
                 location=(side * 0.128, -0.145, 0.452), bevel=0.004,
                 mat_name="trim_black_matte", col=col, parent=parent)


def _build_headliner_and_caravan_trunk(col, parent):
    """Цельный потолок универсала Opel Astra G Caravan + просторный багажник со шторкой и запаской в нише пола!"""
    # 1. Цельная обивка потолка универсала от лобового Y=0.22 до 5-й двери Y=-1.92
    nx, ny = 18, 22
    g_hl = []
    for iy in range(ny):
        y = -1.92 + (0.22 - (-1.92)) * iy / (ny - 1)
        xr, _, _ = BS.eval_greenhouse_rail(y)
        xr_in = xr - 0.066
        row = []
        for ix in range(nx):
            x = -xr_in + 2.0 * xr_in * ix / (nx - 1)
            row.append(Vector((x, y, BS.eval_roof_z(x, y) - 0.032)))
        g_hl.append(row)
    hl_o = create_mesh_object("Headliner_Caravan_Full", build_grid_bmesh(g_hl),
                              mat_name="headliner_grey", col=col, parent=parent, smooth=True)
    add_solidify(hl_o, thickness=0.008, offset=-1.0)

    # Салонное зеркало заднего вида, козырьки, 4 потолочные ручки и 2 плафона
    make_tube_along_points("Rearview_Mirror_Stalk",
                           [(0.0, 0.220, 1.404), (0.0, 0.268, 1.288)],
                           radius=0.007, segments=8, samples=4, mat_name="trim_black_matte", col=col, parent=parent)
    make_box("Rearview_Mirror_Housing", size=(0.212, 0.028, 0.055),
             location=(0.0, 0.278, 1.288), bevel=0.008, mat_name="trim_black_matte", col=col, parent=parent)
    make_box("Rearview_Mirror_Glass", size=(0.198, 0.005, 0.044),
             location=(0.0, 0.262, 1.288), mat_name="mirror_chrome", col=col, parent=parent)
    for side, tag in [(-1, "L"), (1, "R")]:
        make_box(f"SunVisor_{tag}", size=(0.33, 0.132, 0.016),
                 location=(side * 0.295, 0.170, 1.394), rotation=(0.14, 0.0, 0.0), bevel=0.006,
                 mat_name="headliner_grey", col=col, parent=parent)
        for yr_g, gtag in [(-0.08, "Front"), (-0.75, "Rear")]:
            make_box(f"Roof_GrabHandle_{gtag}_{tag}", size=(0.022, 0.152, 0.026),
                     location=(side * 0.495, yr_g, 1.395), bevel=0.006,
                     mat_name="headliner_grey", col=col, parent=parent)
    make_box("Interior_DomeLight_Front", size=(0.140, 0.082, 0.014),
             location=(0.0, 0.125, 1.416), bevel=0.004, mat_name="interior_light_grey", col=col, parent=parent)
    make_box("Interior_DomeLight_Trunk", size=(0.112, 0.052, 0.014),
             location=(0.0, -1.520, 1.418), bevel=0.004, mat_name="interior_light_grey", col=col, parent=parent)

    # 2. ПРОСТОРНЫЙ БАГАЖНИК УНИВЕРСАЛА OPEL ASTRA G CARAVAN (480 Л, со шторкой и запаской в нише пола!)
    make_box("Trunk_Caravan_LoadFloor", size=(1.03, 0.98, 0.020),
             location=(0.0, -1.52, 0.538), bevel=0.005,
             mat_name="trunk_carpet", col=col, parent=parent)
    make_box("Trunk_Floor_LiftHandle", size=(0.092, 0.046, 0.010),
             location=(0.0, -1.92, 0.550), bevel=0.003,
             mat_name="trim_black_matte", col=col, parent=parent)
    for tx, ty, ttag in [(-0.45, -1.12, "FL"), (0.45, -1.12, "FR"), (-0.45, -1.92, "RL"), (0.45, -1.92, "RR")]:
        make_box(f"Trunk_TieDownLoop_{ttag}", size=(0.028, 0.042, 0.014),
                 location=(tx, ty, 0.552), bevel=0.003, mat_name="chrome", col=col, parent=parent)

    for side, tag in [(-1, "L"), (1, "R")]:
        make_box(f"Trunk_SideTrim_Lower_{tag}", size=(0.090, 0.90, 0.370),
                 location=(side * 0.568, -1.49, 0.728), bevel=0.016,
                 mat_name="trunk_carpet", col=col, parent=parent)
        make_box(f"Trunk_WheelArch_CarpetCover_{tag}", size=(0.140, 0.48, 0.245),
                 location=(side * 0.518, -1.28, 0.665), bevel=0.036,
                 mat_name="trunk_carpet", col=col, parent=parent)
        make_box(f"Trunk_SideStorage_AccessDoor_{tag}", size=(0.022, 0.25, 0.185),
                 location=(side * 0.515, -1.72, 0.720), bevel=0.006,
                 mat_name="interior_grey_plastic", col=col, parent=parent)
        make_box(f"Trunk_CargoCover_SideRail_{tag}", size=(0.070, 0.88, 0.032),
                 location=(side * 0.562, -1.49, 0.910), bevel=0.006,
                 mat_name="interior_grey_plastic", col=col, parent=parent)
    make_cylinder("Trunk_12V_PowerSocket", radius=0.015, depth=0.024, segments=16,
                  axis="X", location=(0.512, -1.80, 0.840),
                  mat_name="trim_black_matte", col=col, parent=parent)

    # Выдвижная кассета-шторка багажника Opel Astra G Caravan (частично выдвинута для наглядности!)
    make_box("Trunk_CargoCover_Cassette", size=(1.16, 0.086, 0.076),
             location=(0.0, -1.085, 0.908), bevel=0.014,
             mat_name="interior_grey_plastic", col=col, parent=parent)
    make_box("Trunk_CargoCover_RetractSheet", size=(1.06, 0.35, 0.008),
             location=(0.0, -1.295, 0.912), bevel=0.002,
             mat_name="seat_bolster_dark", col=col, parent=parent)
    make_box("Trunk_CargoCover_PullBar", size=(1.08, 0.034, 0.020),
             location=(0.0, -1.475, 0.912), bevel=0.006,
             mat_name="trim_black_matte", col=col, parent=parent)

    # Органайзер с ромбическим домкратом и баллонным ключом в нише запаски (Y = S.Y_SPARE_WELL = -1.620!)
    make_hollow_cylinder("SpareWheel_FoamToolTray", r_outer=0.168, r_inner=0.045, depth=0.082,
                         segments=22, axis="Z", location=(0.0, S.Y_SPARE_WELL, 0.362),
                         mat_name="trim_black_matte", col=col, parent=parent)
    make_box("Spare_ScissorJack", size=(0.054, 0.23, 0.044),
             location=(-0.06, S.Y_SPARE_WELL, 0.376), bevel=0.006,
             mat_name="chassis_black", col=col, parent=parent)
    make_tube_along_points("Spare_LugWrench",
                           [(0.06, S.Y_SPARE_WELL - 0.08, 0.362),
                            (0.06, S.Y_SPARE_WELL + 0.09, 0.362),
                            (0.10, S.Y_SPARE_WELL + 0.11, 0.362)],
                           radius=0.008, segments=8, samples=8, mat_name="machined_steel", col=col, parent=parent)


def build_interior(root_parent):
    """Собирает весь салон Opel Astra G 1998 и багажник универсала Caravan, возвращает пивот руля."""
    col = get_or_create_collection("10_Interior_Cabin_Trunk")
    _build_floor_carpet_and_mats(col, root_parent)
    sw_piv = _build_dashboard_console_steering(col, root_parent)
    _build_seats_with_headrest_posts(col, root_parent)
    _build_headliner_and_caravan_trunk(col, root_parent)
    return sw_piv
