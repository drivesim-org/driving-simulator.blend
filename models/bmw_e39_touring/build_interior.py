# -*- coding: utf-8 -*-
"""
Высокодетализированный салон и багажник бизнес-класса BMW 5 Series E39 Touring (2000 Facelift):
- Ковёр пола строго на +32 мм выше BS.eval_floorpan_z (повторяет высокий тоннель RWD!) + 4 велюровых коврика;
- РАЗВЁРНУТАЯ К ВОДИТЕЛЮ ТОРПЕДО И ЦЕНТРАЛЬНАЯ КОНСОЛЬ BMW E39 (7° вокруг Z к водителю!)
  с благородными планками под тёмный лакированный орех Nussbaumholz;
- Классическая 4-шкальная приборка BMW E39 с янтарно-оранжевой (#FF6A00) подсветкой
  (спидометр 0..240 слева, тахометр с экономайзером l/100km справа, топливо, температура, строка БК '530d E39');
- Спортивный 3-спицевый мультируль BMW с круглой сине-белой 3D-эмблемой BMW;
- Магнитола BMW Business RDS и 2-зонный климат-контроль IHKA (21.0°C  21.0°C) на наклонной консоли;
- Деревянная накладка вокруг рычага 5-МКПП ZF, кнопка аварийки, ручник, подлокотник;
- 5-местный кожаный салон Montana (все спинки откинуты назад, 5 подголовников на 10 хромированных штырях!);
- Потолок Touring с вырезом под люк и просторный багажник со шторкой, запаской Style 33 и штатной АКБ справа!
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
    make_tube_along_points, make_bmw_roundel, add_subsurf, add_solidify,
    assign_planar_uv,
)


def _make_closed_sculpted_cushion(name, width, length, thickness, bolster_h,
                                  mat_name, col, parent, location=(0, 0, 0), rotation=(0, 0, 0),
                                  nx=14, ny=12, tunnel_cut_world_y=None):
    """Замкнутая анатомическая подушка/спинка кресла BMW E39 с выраженной боковой поддержкой."""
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
    """Формованный ковёр пола строго на +32 мм выше BS.eval_floorpan_z (повторяет тоннель RWD!) + 4 коврика."""
    nx, ny = 24, 26
    grid = []
    for iy in range(ny):
        y = -1.00 + (0.93 - (-1.00)) * iy / (ny - 1)
        x_lim = BS.eval_x_sill(y) - 0.090
        row = []
        for ix in range(nx):
            x = -x_lim + 2.0 * x_lim * ix / (nx - 1)
            z = BS.eval_floorpan_z(x, y) + 0.032
            row.append(Vector((x, y, z)))
        grid.append(row)
    create_mesh_object("Interior_Floor_Carpet", build_grid_bmesh(grid),
                       mat_name="carpet_anthracite", col=col, parent=parent, smooth=True)

    for mtag, mx, my, mw, ml in [
        ("FL", -0.41, 0.48, 0.40, 0.52), ("FR",  0.41, 0.48, 0.40, 0.52),
        ("RL", -0.41, -0.38, 0.38, 0.40), ("RR", 0.41, -0.38, 0.38, 0.40),
    ]:
        z_m = BS.eval_floorpan_z(mx, my) + 0.042
        make_box(f"Floor_Mat_{mtag}", size=(mw, ml, 0.008),
                 location=(mx, my, z_m), bevel=0.003,
                 mat_name="montana_leather_dark", col=col, parent=parent)


def _build_e39_driver_oriented_cockpit(col, parent):
    """
    Культовый кокпит BMW 5 Series E39:
    - Торпедо с широкими планками тёмного лакированного ореха Nussbaumholz;
    - Классическая 4-шкальная приборка с янтарной (#FF6A00) подсветкой + 4 хром-кольца;
    - РАЗВЁРНУТАЯ К ВОДИТЕЛЮ (+7° вокруг Z!) центральная консоль с BMW Business RDS и климатом IHKA;
    - Высокий карданный тоннель RWD с деревянной вставкой вокруг 5-МКПП ZF, аварийкой и ручником;
    - 3-спицевый спортивный мультируль BMW с 3D-эмблемой BMW и напольной педалью газа!
    """
    # 1. Верхняя мягкая торпедо BMW E39 (Y = 0.53..0.93)
    nx, ny = 22, 10
    g_dash = []
    for iy in range(ny):
        ty = iy / (ny - 1)
        y = 0.928 - ty * (0.928 - 0.535)
        row = []
        for ix in range(nx):
            u = -1.0 + 2.0 * ix / (nx - 1)
            x = u * 0.725
            z = 0.870 - 0.032 * (ty ** 1.35) + 0.012 * (1.0 - u * u)
            if -0.58 < x < -0.14 and ty > 0.18:
                k_hood = math.sin(max(0.0, min(1.0, (x + 0.58) / 0.44)) * math.pi)
                z += 0.072 * (k_hood ** 0.80) * math.sin(min(1.0, (ty - 0.18) / 0.82) * math.pi * 0.65)
            row.append(Vector((x, y, z)))
        g_dash.append(row)
    dash_o = create_mesh_object("Dashboard_Upper_SoftPad",
                                build_grid_bmesh(g_dash, flange_depth=0.022, flange_dir=(0, 0, -1)),
                                mat_name="interior_dash_top", col=col, parent=parent,
                                smooth=True, edge_split_deg=50.0)
    add_subsurf(dash_o, 1, 1)

    # Нижние панели торпедо, бардачок, боковые торцы, дефлекторы и ПЛАНКИ ТЁМНОГО ОРЕХА NUSSBAUMHOLZ!
    make_box("Dashboard_Lower_Left", size=(0.56, 0.30, 0.185),
             location=(-0.44, 0.715, 0.670), bevel=0.016,
             mat_name="interior_dash_top", col=col, parent=parent)
    make_box("Dashboard_Lower_Right", size=(0.56, 0.30, 0.205),
             location=(0.44, 0.715, 0.720), bevel=0.016,
             mat_name="interior_dash_top", col=col, parent=parent)
    make_box("Dashboard_Glovebox_Door", size=(0.46, 0.036, 0.155),
             location=(0.42, 0.565, 0.655), rotation=(-0.15, 0.0, 0.0), bevel=0.008,
             mat_name="interior_dash_top", col=col, parent=parent)
    make_box("Dashboard_Glovebox_Handle", size=(0.078, 0.018, 0.022),
             location=(0.27, 0.545, 0.708), bevel=0.004,
             mat_name="trim_black_matte", col=col, parent=parent)

    # Благородные горизонтальные планки тёмного ореха Nussbaumholz на торпедо слева и справа!
    for wtag, wx, ww in [("Left", -0.605, 0.165), ("Right", 0.435, 0.500)]:
        wt = make_box(f"Dashboard_WalnutWood_Trim_{wtag}", size=(ww, 0.022, 0.044),
                      location=(wx, 0.538, 0.768), rotation=(-0.12, 0.0, 0.0), bevel=0.005,
                      mat_name="walnut_wood_trim", col=col, parent=parent)
        assign_planar_uv(wt.data, axis="Y")

    for side, tag in [(-1, "L"), (1, "R")]:
        make_box(f"Dashboard_SideEndCap_{tag}", size=(0.020, 0.35, 0.220),
                 location=(side * 0.722, 0.72, 0.735), bevel=0.010,
                 mat_name="interior_dash_top", col=col, parent=parent)
        make_box(f"Dashboard_SideVent_{tag}", size=(0.110, 0.028, 0.058),
                 location=(side * 0.625, 0.542, 0.810), bevel=0.005,
                 mat_name="trim_black_matte", col=col, parent=parent)

    # 2. КЛАССИЧЕСКАЯ 4-ШКАЛЬНАЯ ПРИБОРНАЯ ПАНЕЛЬ BMW E39 С ЯНТАРНОЙ (#FF6A00) ПОДСВЕТКОЙ!
    x_cl = -0.360
    make_box("GaugeCluster_RecessBack", size=(0.355, 0.060, 0.138),
             location=(x_cl, 0.578, 0.812), bevel=0.010,
             mat_name="trim_black_matte", col=col, parent=parent)
    for dx_s, stag in [(-0.172, "L"), (0.172, "R")]:
        make_box(f"GaugeCluster_SideHood_{stag}", size=(0.018, 0.098, 0.134),
                 location=(x_cl + dx_s, 0.525, 0.812), bevel=0.006,
                 mat_name="interior_dash_top", col=col, parent=parent)
    make_box("GaugeCluster_TopVisor", size=(0.368, 0.112, 0.022),
             location=(x_cl, 0.518, 0.884), rotation=(0.10, 0.0, 0.0), bevel=0.008,
             mat_name="interior_dash_top", col=col, parent=parent)
    gc_face = make_box("GaugeCluster_Face_BMW_Amber", size=(0.326, 0.006, 0.116),
                       location=(x_cl, 0.534, 0.810), rotation=(-0.18, 0.0, 0.0),
                       mat_name="gauge_cluster", col=col, parent=parent)
    assign_planar_uv(gc_face.data, axis="Y", flip_x=False, flip_y=False)
    # 4 хромированных кольца приборки E39: малый бак (-0.125), спидометр (-0.048), тахометр (+0.048), малый ОЖ (+0.125)!
    for dx_r, rr, dz_r, rtag in [
        (-0.125, 0.025, -0.002, "Fuel"),
        (-0.049, 0.042,  0.003, "Speedo"),
        ( 0.049, 0.042,  0.003, "Tach"),
        ( 0.125, 0.025, -0.002, "Temp"),
    ]:
        make_hollow_cylinder(f"GaugeCluster_ChromeRing_{rtag}", r_outer=rr, r_inner=rr - 0.0032,
                             depth=0.014, segments=28, axis="Y",
                             location=(x_cl + dx_r, 0.526, 0.810 + dz_r), rotation=(-0.18, 0.0, 0.0),
                             mat_name="chrome", col=col, parent=parent)

    # 3. РАЗВЁРНУТАЯ К ВОДИТЕЛЮ (+7° ВОКРУГ Z!) ЦЕНТРАЛЬНАЯ КОНСОЛЬ BMW E39:
    #    верхние дефлекторы + BMW Business RDS + 2-зонный климат IHKA + рамка из тёмного ореха!
    cc_piv = make_empty("CenterConsole_DriverOriented_Pivot", location=(0.010, 0.532, 0.675),
                        rotation=(0.0, 0.0, math.radians(-7.5)), col=col, parent=parent, size=0.02)
    cc_frame = make_box("CenterConsole_Housing_Angled", size=(0.258, 0.078, 0.365),
                        location=(0.0, 0.012, 0.0), rotation=(-0.18, 0.0, 0.0), bevel=0.012,
                        mat_name="interior_dash_top", col=col, parent=cc_piv)
    for dx_v, vtag in [(-0.058, "L"), (0.058, "R")]:
        make_box(f"Center_AirVent_{vtag}", size=(0.100, 0.028, 0.058),
                 location=(dx_v, -0.004, 0.138), rotation=(-0.18, 0.0, 0.0), bevel=0.004,
                 mat_name="trim_black_matte", col=col, parent=cc_piv)
    # Деревянная окантовка-планка на центральной консоли (Nussbaumholz)
    wt_c = make_box("CenterConsole_WalnutTrim_Bar", size=(0.228, 0.018, 0.026),
                    location=(0.0, -0.014, 0.094), rotation=(-0.18, 0.0, 0.0), bevel=0.004,
                    mat_name="walnut_wood_trim", col=col, parent=cc_piv)
    assign_planar_uv(wt_c.data, axis="Y")
    # Магнитола BMW Business RDS / MID (янтарная индикация!)
    rad = make_box("Radio_BMW_Business_RDS", size=(0.214, 0.024, 0.104),
                   location=(0.0, -0.022, 0.024), rotation=(-0.18, 0.0, 0.0), bevel=0.003,
                   mat_name="business_rds_radio", col=col, parent=cc_piv)
    assign_planar_uv(rad.data, axis="Y", flip_x=False, flip_y=False)
    # 2-зонный климат-контроль BMW IHKA (21.0°C  21.0°C, янтарные цифры!)
    clim = make_box("Climate_BMW_IHKA_2Zone", size=(0.210, 0.026, 0.068),
                    location=(0.0, -0.038, -0.068), rotation=(-0.18, 0.0, 0.0), bevel=0.003,
                    mat_name="ihka_climate", col=col, parent=cc_piv)
    assign_planar_uv(clim.data, axis="Y", flip_x=False, flip_y=False)
    # Нижняя планка кнопок подогрева сидений и DSC
    make_box("Center_DSC_ButtonRow", size=(0.200, 0.022, 0.028),
             location=(0.0, -0.048, -0.122), rotation=(-0.18, 0.0, 0.0), bevel=0.003,
             mat_name="trim_black_matte", col=col, parent=cc_piv)

    # 4. ВЫСОКИЙ КАРДАННЫЙ ТОННЕЛЬ ЦЕНТРАЛЬНОЙ КОНСОЛИ E39 + ДЕРЕВЯННАЯ НАКЛАДКА NUSSBAUMHOLZ + 5-МКПП ZF!
    g_tun = []
    for iy in range(12):
        y = 0.62 - iy * (0.62 - (-0.46)) / 11.0
        z_fl = BS.eval_floorpan_z(0.145, y) + 0.026
        z_top = 0.515 if y > 0.46 else (0.495 if y > 0.08 else 0.475)
        g_tun.append([
            Vector((-0.145, y, z_fl)), Vector((-0.125, y, z_top)),
            Vector(( 0.125, y, z_top)), Vector(( 0.145, y, z_fl)),
        ])
    create_mesh_object("CenterConsole_RWD_TunnelHousing", build_grid_bmesh(g_tun, closed_v=False),
                       mat_name="interior_dash_top", col=col, parent=parent,
                       smooth=True, edge_split_deg=42.0)

    # Фирменная широкая деревянная панель тёмного ореха вокруг рычага КПП и аварийки (как на фото 06!)
    sh_wood = make_box("Shifter_WalnutWood_Surround", size=(0.215, 0.445, 0.016),
                       location=(0.0, 0.245, 0.498), bevel=0.006,
                       mat_name="walnut_wood_trim", col=col, parent=parent)
    assign_planar_uv(sh_wood.data, axis="Z")
    # Кнопка аварийной сигнализации (красный треугольник) и центральный замок позади рычага (как на фото 06!)
    make_box("Center_Hazard_Button_Red", size=(0.038, 0.044, 0.014),
             location=(-0.032, 0.095, 0.508), bevel=0.003,
             mat_name="door_warning_red", col=col, parent=parent)
    make_box("Center_CentralLock_Button", size=(0.032, 0.040, 0.014),
             location=(0.025, 0.095, 0.508), bevel=0.003,
             mat_name="trim_black_matte", col=col, parent=parent)

    # Рычаг 5-ступенчатой МКПП ZF с кожаным чехлом и эргономичной кожаной рукояткой BMW!
    g_boot = []
    for (zb, rx_b, ry_b) in [
        (0.502, 0.056, 0.068), (0.530, 0.044, 0.052),
        (0.558, 0.034, 0.038), (0.584, 0.020, 0.022), (0.608, 0.013, 0.014),
    ]:
        g_boot.append([Vector((rx_b * math.cos(2.0 * math.pi * k / 20),
                               0.265 + ry_b * math.sin(2.0 * math.pi * k / 20), zb)) for k in range(20)])
    create_mesh_object("Shifter_Leather_Boot", build_grid_bmesh(g_boot, closed_v=True),
                       mat_name="black_leather", col=col, parent=parent, smooth=True)
    make_cylinder("Shifter_Knob_BMW_5Speed", radius=0.022, depth=0.068, segments=22,
                  axis="Z", location=(0.0, 0.265, 0.642), bevel=0.014,
                  mat_name="black_leather", col=col, parent=parent)
    make_cylinder("Shifter_Knob_TopEmblem", radius=0.014, depth=0.006, segments=18,
                  axis="Z", location=(0.0, 0.265, 0.678),
                  mat_name="chrome", col=col, parent=parent)

    # Кожаный рычаг ручника слева от тоннеля + широкий сдвижной кожаный подлокотник E39!
    make_tube_along_points("Handbrake_Lever_Leather",
                           [(-0.072, -0.06, 0.482), (-0.072, 0.11, 0.540)],
                           radius=0.016, segments=12, samples=6,
                           mat_name="black_leather", col=col, parent=parent)
    make_cylinder("Handbrake_ReleaseButton", radius=0.008, depth=0.016, segments=12,
                  axis="Y", location=(-0.072, 0.118, 0.543),
                  mat_name="chrome", col=col, parent=parent)
    make_box("Center_Armrest_Box_Leather", size=(0.185, 0.340, 0.095),
             location=(0.0, -0.26, 0.585), bevel=0.020,
             mat_name="montana_leather_dark", col=col, parent=parent)
    make_box("Center_Armrest_Pedestal", size=(0.165, 0.220, 0.105),
             location=(0.0, -0.28, 0.505), bevel=0.008,
             mat_name="interior_dash_top", col=col, parent=parent)

    # 5. РУЛЕВАЯ КОЛОНКА + КУЛЬТОВЫЙ СПОРТИВНЫЙ 3-СПИЦЕВЫЙ МУЛЬТИРУЛЬ BMW E39 С 3D-ЭМБЛЕМОЙ BMW!
    col_tilt = math.radians(-21.0)
    make_box("SteeringColumn_Shroud", size=(0.108, 0.220, 0.096),
             location=(x_cl, 0.475, 0.748), rotation=(col_tilt, 0.0, 0.0), bevel=0.014,
             mat_name="trim_black_matte", col=col, parent=parent)
    for side_s, stag in [(-1, "TurnSignal"), (1, "Wipers")]:
        make_tube_along_points(f"SteeringStalk_{stag}",
                               [(x_cl + side_s * 0.050, 0.430, 0.770),
                                (x_cl + side_s * 0.148, 0.422, 0.792)],
                               radius=0.007, segments=8, samples=5,
                               mat_name="trim_black_matte", col=col, parent=parent)

    sw_piv = make_empty("SteeringWheel_Pivot", location=(x_cl, 0.340, 0.800),
                        rotation=(col_tilt, 0.0, 0.0), col=col, parent=parent, size=0.025)
    n_rim = 36
    rim_pts = [Vector((0.188 * math.cos(2.0 * math.pi * k / n_rim), 0.0, 0.188 * math.sin(2.0 * math.pi * k / n_rim)))
               for k in range(n_rim)]
    make_tube_along_points("SteeringWheel_Rim_Leather", rim_pts, radius=0.0175, segments=12,
                           samples=n_rim, closed=True, mat_name="black_leather", col=col, parent=sw_piv)
    # 3 спицы (левая, правая с блоками мультируля и раздвоенная нижняя спортивная спица BMW!)
    for sp_tag, p_end in [("L", (-0.178, 0.0, -0.004)), ("R", (0.178, 0.0, -0.004)),
                          ("BotL", (-0.018, 0.0, -0.176)), ("BotR", (0.018, 0.0, -0.176))]:
        make_tube_along_points(f"SteeringWheel_Spoke_{sp_tag}",
                               [(0.0, 0.022, -0.008), p_end],
                               radius=0.0155, segments=10, samples=5,
                               mat_name="black_leather", col=col, parent=sw_piv)
    for sx_b, btag in [(-0.108, "AudioL"), (0.108, "CruiseR")]:
        make_box(f"SteeringWheel_MFL_Buttons_{btag}", size=(0.048, 0.018, 0.032),
                 location=(sx_b, -0.004, 0.002), bevel=0.004,
                 mat_name="trim_black_matte", col=col, parent=sw_piv)
    # Круглая подушка Airbag BMW Facelift 2000 + объёмная сине-белая 3D-эмблема BMW по центру!
    make_cylinder("SteeringWheel_Airbag_RoundHub", radius=0.072, depth=0.056, segments=28,
                  axis="Y", location=(0.0, 0.014, 0.0), bevel=0.016,
                  mat_name="interior_dash_top", col=col, parent=sw_piv)
    make_bmw_roundel("SteeringWheel_BMW_Roundel_3D", radius=0.024, thickness=0.005,
                     location=(0.0, -0.016, 0.0), rotation=(math.pi * 0.5, 0.0, 0.0),
                     col=col, parent=sw_piv)

    # 3 педали (сцепление, тормоз, и ФИРМЕННАЯ НАПОЛЬНАЯ ПЕДАЛЬ ГАЗА BMW!) + площадка отдыха ноги
    for ptag, px, py, pz, pw, ph in [
        ("Clutch", -0.490, 0.770, 0.365, 0.052, 0.068),
        ("Brake",  -0.385, 0.770, 0.365, 0.058, 0.068),
    ]:
        make_box(f"Pedal_Pad_{ptag}", size=(pw, 0.014, ph),
                 location=(px, py, pz), rotation=(0.35, 0.0, 0.0), bevel=0.003,
                 mat_name="rubber_black", col=col, parent=parent)
        make_tube_along_points(f"Pedal_Arm_{ptag}",
                               [(px, py + 0.008, pz + 0.010), (px, 0.855, 0.590)],
                               radius=0.006, segments=8, samples=5,
                               mat_name="forged_steel", col=col, parent=parent)
    # Напольная педаль газа BMW (органного типа — прочно опирается на пол/ковёр!)
    make_box("Pedal_Gas_FloorMounted_BMW", size=(0.050, 0.022, 0.195),
             location=(-0.270, 0.795, 0.312), rotation=(0.48, 0.0, 0.0), bevel=0.004,
             mat_name="trim_black_matte", col=col, parent=parent)
    make_box("Driver_DeadPedal_Footrest", size=(0.084, 0.022, 0.210),
             location=(-0.615, 0.825, 0.380), rotation=(0.55, 0.0, 0.0), bevel=0.005,
             mat_name="trim_black_matte", col=col, parent=parent)

    return sw_piv


def _build_seats_business_class_5_headrests(col, parent):
    """
    5-местный кожаный салон бизнес-класса BMW E39 (кожа Montana):
    - 2 анатомических передних кресла с развитой боковой поддержкой и выдвижным подколенным валиком;
    - Задний 3-местный диван 60/40 с откидным подлокотником и вырезом под карданный тоннель RWD;
    - ВСЕ 5 ПОДГОЛОВНИКОВ ЖЁСТКО УСТАНОВЛЕНЫ НА 10 ХРОМИРОВАННЫХ ШТЫРЯХ С ВТУЛКАМИ (0 висящих!).
    """
    tilt_front = 0.22
    tilt_rear  = 0.25

    for side, tag in [(-1, "L"), (1, "R")]:
        sx = side * 0.395
        sy = -0.025
        for dx_r, rtag in [(-0.195, "In"), (0.195, "Out")]:
            z_fl = BS.eval_floorpan_z(sx + dx_r, sy) + 0.036
            make_box(f"Seat_Front_{tag}_Rail_{rtag}", size=(0.036, 0.46, 0.028),
                     location=(sx + dx_r, sy, z_fl + 0.012), bevel=0.004,
                     mat_name="chassis_black", col=col, parent=parent)
            make_box(f"Seat_Front_{tag}_Riser_{rtag}", size=(0.032, 0.36, 0.105),
                     location=(sx + dx_r, sy, z_fl + 0.078), bevel=0.004,
                     mat_name="chassis_black", col=col, parent=parent)

        _make_closed_sculpted_cushion(
            f"Seat_Front_{tag}_Cushion", width=0.535, length=0.515, thickness=0.120, bolster_h=0.040,
            mat_name="montana_leather_dark", col=col, parent=parent,
            location=(sx, sy + 0.035, 0.382), rotation=(-0.06, 0.0, 0.0)
        )
        make_box(f"Seat_Front_{tag}_CushionCenterPanel", size=(0.295, 0.445, 0.016),
                 location=(sx, sy + 0.035, 0.442), rotation=(-0.06, 0.0, 0.0), bevel=0.006,
                 mat_name="montana_leather_center", col=col, parent=parent)

        for dx_h, htag in [(-0.255, "In"), (0.255, "Out")]:
            make_box(f"Seat_Front_{tag}_ReclineHinge_{htag}", size=(0.028, 0.088, 0.124),
                     location=(sx + dx_h, sy - 0.190, 0.435), bevel=0.006,
                     mat_name="trim_black_matte", col=col, parent=parent)

        y_bk, z_bk = sy - 0.242, 0.725
        _make_closed_sculpted_cushion(
            f"Seat_Front_{tag}_Backrest", width=0.515, length=0.615, thickness=0.118, bolster_h=0.044,
            mat_name="montana_leather_dark", col=col, parent=parent,
            location=(sx, y_bk, z_bk), rotation=(-math.pi * 0.5 + tilt_front, 0.0, 0.0)
        )
        make_box(f"Seat_Front_{tag}_BackCenterPanel", size=(0.285, 0.016, 0.485),
                 location=(sx, y_bk + 0.058, z_bk), rotation=(tilt_front, 0.0, 0.0), bevel=0.006,
                 mat_name="montana_leather_center", col=col, parent=parent)

        # 2 хромированных штыря + втулки + анатомический подголовник BMW!
        dy_u, dz_u = -math.sin(tilt_front), math.cos(tilt_front)
        p_top_bk = Vector((sx, y_bk + 0.298 * dy_u, z_bk + 0.298 * dz_u))
        for dx_p, ptag in [(-0.075, "L"), (0.075, "R")]:
            make_cylinder(f"Seat_Front_{tag}_HeadrestGrommet_{ptag}", radius=0.014, depth=0.018,
                          segments=14, axis="Z", location=p_top_bk + Vector((dx_p, 0.0, 0.0)),
                          rotation=(tilt_front, 0.0, 0.0), mat_name="trim_black_matte", col=col, parent=parent)
            make_cylinder(f"Seat_Front_{tag}_HeadrestPost_{ptag}", radius=0.0065, depth=0.185,
                          segments=12, axis="Z",
                          location=p_top_bk + Vector((dx_p, 0.032 * dy_u, 0.032 * dz_u)),
                          rotation=(tilt_front, 0.0, 0.0), mat_name="chrome", col=col, parent=parent)
        p_hr = p_top_bk + Vector((0.0, 0.110 * dy_u, 0.110 * dz_u))
        _make_closed_sculpted_cushion(
            f"Seat_Front_{tag}_Headrest", width=0.265, length=0.188, thickness=0.100, bolster_h=0.010,
            mat_name="montana_leather_dark", col=col, parent=parent,
            location=p_hr, rotation=(-math.pi * 0.5 + tilt_front - 0.12, 0.0, 0.0)
        )

    # Задний диван бизнес-класса 60/40 с вырезом под тоннель + 3 задних подголовника на 6 хромированных штырях!
    _make_closed_sculpted_cushion(
        "Seat_Rear_Bench_Cushion", width=1.360, length=0.495, thickness=0.135, bolster_h=0.024,
        mat_name="montana_leather_dark", col=col, parent=parent,
        location=(0.0, -0.755, 0.432), rotation=(-0.05, 0.0, 0.0),
        tunnel_cut_world_y=-0.755
    )
    for rx_f, rtag in [(-0.40, "L"), (0.0, "C"), (0.40, "R")]:
        make_box(f"Seat_Rear_CushionPanel_{rtag}", size=(0.31 if rtag != "C" else 0.25, 0.41, 0.015),
                 location=(rx_f, -0.755, 0.498), rotation=(-0.05, 0.0, 0.0), bevel=0.006,
                 mat_name="montana_leather_center", col=col, parent=parent)

    y_rb, z_rb = -1.015, 0.728
    for btag, bx, bw in [("Left60", -0.155, 0.780), ("Right40", 0.445, 0.505)]:
        _make_closed_sculpted_cushion(
            f"Seat_Rear_Backrest_{btag}", width=bw, length=0.555, thickness=0.112, bolster_h=0.018,
            mat_name="montana_leather_dark", col=col, parent=parent,
            location=(bx, y_rb, z_rb), rotation=(-math.pi * 0.5 + tilt_rear, 0.0, 0.0)
        )
    make_box("Seat_Rear_CenterArmrest", size=(0.225, 0.028, 0.345),
             location=(0.0, y_rb + 0.054, z_rb - 0.035), rotation=(tilt_rear, 0.0, 0.0), bevel=0.008,
             mat_name="montana_leather_dark", col=col, parent=parent)

    dy_r, dz_r = -math.sin(tilt_rear), math.cos(tilt_rear)
    for htag, hx, hw in [("L", -0.425, 0.250), ("C", 0.000, 0.220), ("R", 0.425, 0.250)]:
        p_rt = Vector((hx, y_rb + 0.268 * dy_r, z_rb + 0.268 * dz_r))
        for dx_p, ptag in [(-0.064, "L"), (0.064, "R")]:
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
            mat_name="montana_leather_dark", col=col, parent=parent,
            location=p_rhr, rotation=(-math.pi * 0.5 + tilt_rear - 0.14, 0.0, 0.0)
        )

    for side, tag in [(-1, "L"), (1, "R")]:
        make_tube_along_points(f"Seatbelt_Front_{tag}",
                               [(side * 0.685, S.Y_B_PILLAR - 0.01, 1.16),
                                (side * 0.705, S.Y_B_PILLAR - 0.01, 0.42)],
                               radius=0.008, segments=6, samples=6,
                               mat_name="seatbelt_black", col=col, parent=parent)
        make_box(f"Seatbelt_Buckle_Front_{tag}", size=(0.024, 0.044, 0.072),
                 location=(side * 0.145, -0.155, 0.475), bevel=0.004,
                 mat_name="trim_black_matte", col=col, parent=parent)


def _build_headliner_and_touring_trunk(col, parent):
    """
    Потолок BMW E39 Touring до 5-й двери (с открытым люком!), козырьки, зеркало, плафоны
    и ПРОСТОРНЫЙ БАГАЖНИК TOURING (ровный пол над запаской Style 33, выдвижная кассета-шторка,
    такелажные петли, боковые лючки и штатный 95 А·ч аккумулятор BMW справа для развесовки 50:50!).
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
                xa = math.copysign(xr_in, x0) if abs(x0) > 0.46 else x0
                xb = math.copysign(xr_in, x1) if abs(x1) > 0.46 else x1
                x = xa + (xb - xa) * u
                row.append(Vector((x, y, BS.eval_roof_z(x, y) - 0.032)))
            g.append(row)
        o = create_mesh_object(name, build_grid_bmesh(g), mat_name="headliner_grey",
                               col=col, parent=parent, smooth=True)
        add_solidify(o, thickness=0.008, offset=-1.0)
        return o

    make_hl_patch("Headliner_Front",  -0.58,  0.58,  0.082,  0.218, nx=16, ny=5)
    make_hl_patch("Headliner_Rear",   -0.58,  0.58, -2.020, -0.362, nx=16, ny=16)
    make_hl_patch("Headliner_Side_L", -0.58, -0.352, -0.360, 0.080, nx=5, ny=10)
    make_hl_patch("Headliner_Side_R",  0.352,  0.58, -0.360, 0.080, nx=5, ny=10)

    make_tube_along_points("Rearview_Mirror_Stalk",
                           [(0.0, 0.220, 1.388), (0.0, 0.275, 1.275)],
                           radius=0.007, segments=8, samples=4, mat_name="trim_black_matte", col=col, parent=parent)
    make_box("Rearview_Mirror_Housing", size=(0.225, 0.030, 0.058),
             location=(0.0, 0.285, 1.275), bevel=0.009, mat_name="trim_black_matte", col=col, parent=parent)
    make_box("Rearview_Mirror_Glass", size=(0.210, 0.005, 0.045),
             location=(0.0, 0.268, 1.275), mat_name="mirror_chrome", col=col, parent=parent)
    for side, tag in [(-1, "L"), (1, "R")]:
        make_box(f"SunVisor_{tag}", size=(0.35, 0.138, 0.016),
                 location=(side * 0.31, 0.175, 1.380), rotation=(0.14, 0.0, 0.0), bevel=0.006,
                 mat_name="headliner_grey", col=col, parent=parent)
        for yr_g, gtag in [(-0.08, "Front"), (-0.82, "Rear")]:
            make_box(f"Roof_GrabHandle_{gtag}_{tag}", size=(0.022, 0.155, 0.026),
                     location=(side * 0.525, yr_g, 1.378), bevel=0.006,
                     mat_name="headliner_grey", col=col, parent=parent)
    make_box("Interior_DomeLight_Front", size=(0.145, 0.085, 0.014),
             location=(0.0, 0.140, 1.398), bevel=0.004, mat_name="interior_light_grey", col=col, parent=parent)
    make_box("Interior_DomeLight_Trunk", size=(0.115, 0.055, 0.014),
             location=(0.0, -1.620, 1.398), bevel=0.004, mat_name="interior_light_grey", col=col, parent=parent)

    # ПРОСТОРНЫЙ БАГАЖНИК BMW E39 TOURING (410..1525 Л, Y = -1.14 .. -2.26!)
    # Фальшпол на Z = 0.560 над нишей 16" запаски BMW Style 33 (Y = -1.86!)
    make_box("Trunk_Touring_LoadFloor", size=(1.10, 1.12, 0.020),
             location=(0.0, -1.70, 0.558), bevel=0.005,
             mat_name="trunk_carpet", col=col, parent=parent)
    make_box("Trunk_Floor_LiftHandle", size=(0.098, 0.048, 0.010),
             location=(0.0, -2.16, 0.570), bevel=0.003,
             mat_name="chrome", col=col, parent=parent)
    for tx, ty, ttag in [(-0.49, -1.24, "FL"), (0.49, -1.24, "FR"), (-0.49, -2.14, "RL"), (0.49, -2.14, "RR")]:
        make_box(f"Trunk_TieDownLoop_{ttag}", size=(0.028, 0.042, 0.014),
                 location=(tx, ty, 0.572), bevel=0.003, mat_name="chrome", col=col, parent=parent)

    for side, tag in [(-1, "L"), (1, "R")]:
        make_box(f"Trunk_SideTrim_Lower_{tag}", size=(0.095, 1.06, 0.365),
                 location=(side * 0.605, -1.68, 0.742), bevel=0.016,
                 mat_name="trunk_carpet", col=col, parent=parent)
        make_box(f"Trunk_WheelArch_CarpetCover_{tag}", size=(0.145, 0.54, 0.245),
                 location=(side * 0.555, -1.36, 0.680), bevel=0.036,
                 mat_name="trunk_carpet", col=col, parent=parent)
        make_box(f"Trunk_SideStorage_AccessDoor_{tag}", size=(0.022, 0.30, 0.195),
                 location=(side * 0.552, -1.90, 0.735), bevel=0.006,
                 mat_name="interior_grey_plastic", col=col, parent=parent)
        make_box(f"Trunk_CargoCover_SideRail_{tag}", size=(0.072, 1.04, 0.032),
                 location=(side * 0.600, -1.68, 0.916), bevel=0.006,
                 mat_name="interior_grey_plastic", col=col, parent=parent)

    # Штатный аккумулятор BMW 95 А·ч в правой нише багажника (знаменитая развесовка BMW 50:50!)
    make_box("Trunk_Battery_BMW_95Ah_R", size=(0.175, 0.320, 0.185),
             location=(0.485, -1.96, 0.455), bevel=0.010,
             mat_name="trim_black_matte", col=col, parent=parent)

    # Фирменная выдвижная кассета-шторка багажника Touring (наполовину выдвинута для обзора!)
    make_box("Trunk_CargoCover_Cassette", size=(1.24, 0.092, 0.078),
             location=(0.0, -1.165, 0.915), bevel=0.014,
             mat_name="interior_grey_plastic", col=col, parent=parent)
    make_box("Trunk_CargoCover_RetractSheet", size=(1.12, 0.38, 0.008),
             location=(0.0, -1.400, 0.918), bevel=0.002,
             mat_name="montana_leather_dark", col=col, parent=parent)
    make_box("Trunk_CargoCover_PullBar", size=(1.14, 0.034, 0.020),
             location=(0.0, -1.595, 0.918), bevel=0.006,
             mat_name="trim_black_matte", col=col, parent=parent)

    # Органайзер с домкратом вокруг 16" запаски BMW Style 33 (под фальшполом на Y=-1.86!)
    make_hollow_cylinder("SpareWheel_FoamToolTray", r_outer=0.180, r_inner=0.045, depth=0.088,
                         segments=22, axis="Z", location=(0.0, -1.86, 0.390),
                         mat_name="trim_black_matte", col=col, parent=parent)
    make_box("Spare_Jack_BMW", size=(0.055, 0.25, 0.045),
             location=(-0.06, -1.86, 0.405), bevel=0.006,
             mat_name="chassis_black", col=col, parent=parent)


def build_interior(root_parent):
    """Собирает весь салон BMW E39 и багажник Touring, возвращает пивот руля."""
    col = get_or_create_collection("10_Interior_Cabin_Trunk")
    _build_floor_carpet_and_mats(col, root_parent)
    sw_piv = _build_e39_driver_oriented_cockpit(col, root_parent)
    _build_seats_business_class_5_headrests(col, root_parent)
    _build_headliner_and_touring_trunk(col, root_parent)
    return sw_piv
