# -*- coding: utf-8 -*-
"""
Оригинальный салон и багажник универсала Opel Vectra B (1999 Facelift) Caravan:
- Ковёр пола строго по BS.eval_floorpan_z + 32 мм (0 пересечений!) + 4 коврика;
- Оригинальная плавная торпедо Opel Vectra B (1999 Facelift):
  * ЕДИНЫЙ ШИРОКИЙ КОЗЫРЁК ПРИБОРОВ: слева янтарно-жёлтая (#FFAA22) 4-шкальная приборка (0..220 km/h),
    а СПРАВА РЯДОМ С ПРИБОРАМИ В ТОМ ЖЕ КОЗЫРЬКЕ — встроенный янтарный дисплей Opel MID/TID
    ('15:10 · 19.5°C · VECTRA B DTI')!
  * Центральная консоль с 2 дефлекторами, рядом кнопок Vectra B (аварийка, обогревы, TC),
    штатной магнитолой Opel CCR 600 / CDR 500 и цифровым климат-контролем Opel ECC ('21.0°C')!
  * Фирменный блок 4 кнопок стеклоподъёмников на центральном тоннеле возле рычага 5-МКПП F23!
  * 4-СПИЦЕВЫЙ МУЛЬТИРУЛЬ OPEL VECTRA B с 3D-эмблемой Opel Blitz и кнопками аудио на спицах!
- 5-местный салон (2 передних кресла + задний диван 60/40 с 5 подголовниками на 10 хромированных штырях!);
- Просторный багажник Caravan со шторкой, боковыми нишами, фальшполом и 15" запаской в нише пола!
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
    """Строит замкнутую эргономичную подушку/спинку кресла Opel Vectra B с боковой поддержкой."""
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
        y = -0.98 + (0.87 - (-0.98)) * iy / (ny - 1)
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
        ("FL", -0.36, 0.45, 0.39, 0.50),
        ("FR",  0.36, 0.45, 0.39, 0.50),
        ("RL", -0.36, -0.40, 0.37, 0.38),
        ("RR",  0.36, -0.40, 0.37, 0.38),
    ]:
        z_m = BS.eval_floorpan_z(mx, my) + 0.042
        make_box(f"Floor_Mat_{mtag}", size=(mw, ml, 0.008),
                 location=(mx, my, z_m), bevel=0.003,
                 mat_name="seat_bolster_dark", col=col, parent=parent)


def _build_dashboard_console_steering(col, parent):
    """
    Оригинальная плавная торпедо Opel Vectra B (1999 Facelift):
    - Единый широкий козырёк водителя: янтарно-жёлтая (#FFAA22) 4-шкальная приборка (0..220 km/h)
      + СПРАВА В ТОМ ЖЕ КОЗЫРЬКЕ встроенный янтарный дисплей Opel MID/TID ('15:10 · 19.5°C · VECTRA B DTI')!
    - Центральная консоль Vectra B с 2 дефлекторами, рядом кнопок (аварийка, обогревы, TC),
      магнитолой Opel CCR 600 / CDR 500 и цифровым климат-контролем ECC ('21.0°C')!
    - Блок 4 кнопок ЭСП на центральном тоннеле возле рычага 5-МКПП F23!
    - 4-спицевый мультируль Opel Vectra B с 3D-эмблемой Opel Blitz и кнопками аудио на спицах!
    """
    # 1. Плавная верхняя панель торпедо Vectra B с ШИРОКИМ единым козырьком под приборку + MID/TID!
    nx, ny = 28, 12
    g_dash = []
    for iy in range(ny):
        ty = iy / (ny - 1)
        y = 0.885 - ty * (0.885 - 0.515)
        row = []
        for ix in range(nx):
            u = -1.0 + 2.0 * ix / (nx - 1)
            x = u * 0.684
            z = 0.848 - 0.032 * (ty ** 1.35) + 0.010 * (1.0 - u * u)
            # Широкий плавный козырёк Vectra B: накрывает и приборку (-0.54..-0.20), и MID/TID (-0.19..-0.01)!
            if -0.57 < x < 0.01 and ty > 0.18:
                k_hood = math.sin(max(0.0, min(1.0, (x + 0.57) / 0.58)) * math.pi)
                z += 0.072 * (k_hood ** 0.68) * math.sin(min(1.0, (ty - 0.18) / 0.82) * math.pi * 0.65)
            row.append(Vector((x, y, z)))
        g_dash.append(row)
    dash_o = create_mesh_object("Dashboard_Upper_SoftPad",
                                build_grid_bmesh(g_dash, flange_depth=0.022, flange_dir=(0, 0, -1)),
                                mat_name="interior_dash_top", col=col, parent=parent,
                                smooth=True, edge_split_deg=50.0)
    add_subsurf(dash_o, 1, 1)

    # Левая и правая нижние панели торпедо + бардачок + декоративный молдинг Vectra B
    make_box("Dashboard_Lower_Left", size=(0.54, 0.30, 0.172),
             location=(-0.410, 0.685, 0.655), bevel=0.016,
             mat_name="interior_dash_top", col=col, parent=parent)
    make_box("Dashboard_Lower_Right", size=(0.54, 0.30, 0.192),
             location=(0.410, 0.685, 0.705), bevel=0.016,
             mat_name="interior_dash_top", col=col, parent=parent)
    make_box("Dashboard_Glovebox_Door", size=(0.44, 0.036, 0.152),
             location=(0.400, 0.535, 0.642), rotation=(-0.15, 0.0, 0.0), bevel=0.008,
             mat_name="interior_dash_top", col=col, parent=parent)
    make_box("Dashboard_Glovebox_Handle", size=(0.068, 0.018, 0.024),
             location=(0.400, 0.516, 0.692), bevel=0.004,
             mat_name="trim_black_matte", col=col, parent=parent)
    for side, tag in [(-1, "L"), (1, "R")]:
        make_box(f"Dashboard_SideEndCap_{tag}", size=(0.020, 0.33, 0.210),
                 location=(side * 0.680, 0.69, 0.720), bevel=0.010,
                 mat_name="interior_dash_top", col=col, parent=parent)
        make_box(f"Dashboard_SideVent_{tag}", size=(0.105, 0.028, 0.060),
                 location=(side * 0.588, 0.516, 0.774), bevel=0.005,
                 mat_name="trim_black_matte", col=col, parent=parent)

    # Блок управления светом Opel слева под дефлектором
    make_box("Opel_LightSwitch_Unit", size=(0.095, 0.026, 0.100),
             location=(-0.585, 0.522, 0.678), bevel=0.006,
             mat_name="trim_black_matte", col=col, parent=parent)
    make_cylinder("Opel_LightSwitch_RotaryKnob", radius=0.019, depth=0.022, segments=20,
                  axis="Y", location=(-0.587, 0.505, 0.698), bevel=0.003,
                  mat_name="trim_black_matte", col=col, parent=parent)
    for dx_b, btag in [(-0.022, "FogF"), (0.022, "FogR")]:
        make_box(f"Opel_LightSwitch_Btn_{btag}", size=(0.024, 0.014, 0.022),
                 location=(-0.585 + dx_b, 0.507, 0.648), bevel=0.002,
                 mat_name="interior_grey_plastic", col=col, parent=parent)

    # 2. ЕДИНЫЙ ШИРОКИЙ КОЗЫРЁК OPEL VECTRA B: 4-ШКАЛЬНАЯ ПРИБОРКА + ВСТРОЕННЫЙ СПРАВА OPEL MID/TID!
    x_cl = -0.358       # центр 4-шкальной приборки (прямо перед осью руля!)
    x_mid = -0.118      # центр янтарного дисплея Opel MID/TID справа от приборов в том же козырьке!
    x_hood_c = -0.278   # общий центр широкого козырька (ширина 0.495 м: от -0.525 до -0.030!)

    make_box("GaugeCluster_Unified_RecessBack", size=(0.490, 0.058, 0.132),
             location=(x_hood_c, 0.548, 0.794), bevel=0.010,
             mat_name="trim_black_matte", col=col, parent=parent)
    for dx_s, stag in [(-0.242, "L"), (0.242, "R")]:
        make_box(f"GaugeCluster_Unified_SideHood_{stag}", size=(0.018, 0.098, 0.130),
                 location=(x_hood_c + dx_s, 0.496, 0.794), bevel=0.006,
                 mat_name="interior_dash_top", col=col, parent=parent)
    make_box("GaugeCluster_Unified_TopVisor", size=(0.506, 0.112, 0.022),
             location=(x_hood_c, 0.490, 0.864), rotation=(0.10, 0.0, 0.0), bevel=0.008,
             mat_name="interior_dash_top", col=col, parent=parent)

    # 2а) 4-шкальная янтарная приборка Vectra B (слева внутри единого козырька!)
    gc_face = make_box("GaugeCluster_Face_VectraAmber", size=(0.308, 0.006, 0.114),
                       location=(x_cl, 0.508, 0.792), rotation=(-0.18, 0.0, 0.0),
                       mat_name="gauge_cluster", col=col, parent=parent)
    assign_planar_uv(gc_face.data, axis="Y", flip_x=False, flip_y=False)
    for dx_r, rr, dz_r, rtag in [
        (-0.120, 0.023, -0.012, "Temp"),
        (-0.046, 0.044, -0.001, "Tach"),
        ( 0.046, 0.044, -0.001, "Speedo"),
        ( 0.120, 0.023, -0.012, "Fuel"),
    ]:
        make_hollow_cylinder(f"GaugeCluster_Ring_{rtag}", r_outer=rr, r_inner=rr - 0.0035,
                             depth=0.014, segments=28, axis="Y",
                             location=(x_cl + dx_r, 0.500, 0.792 + dz_r), rotation=(-0.18, 0.0, 0.0),
                             mat_name="chrome", col=col, parent=parent)

    # 2б) ВСТРОЕННЫЙ СПРАВА ОТ ПРИБОРОВ В ТОМ ЖЕ КОЗЫРЬКЕ ЯНТАРНЫЙ ДИСПЛЕЙ OPEL MID/TID!
    make_box("Vectra_MID_BezelFrame", size=(0.146, 0.016, 0.106),
             location=(x_mid, 0.509, 0.792), rotation=(-0.18, 0.0, 0.0), bevel=0.006,
             mat_name="trim_black_matte", col=col, parent=parent)
    mid_scr = make_box("Vectra_MID_AmberDisplay", size=(0.132, 0.006, 0.088),
                       location=(x_mid, 0.499, 0.792), rotation=(-0.18, 0.0, 0.0),
                       mat_name="vectra_mid_display", col=col, parent=parent)
    assign_planar_uv(mid_scr.data, axis="Y", flip_x=False, flip_y=False)

    # 3. ЦЕНТРАЛЬНАЯ КОНСОЛЬ OPEL VECTRA B (1999 FACELIFT): ДЕФЛЕКТОРЫ, КНОПКИ, CCR 600, ЦИФРОВОЙ ECC!
    # Смещена чуть вправо (X = +0.060), чтобы безупречно стыковаться с широким козырьком приборки+MID (-0.030)!
    x_cc = 0.060
    tilt_cc = -0.15

    def cc_y(z, off=0.0):
        return 0.480 + (z - 0.680) * math.tan(-tilt_cc) + off

    # Тёмно-титановая накладка центральной консоли Vectra B Facelift 1999
    make_box("CenterConsole_VectraTitan_Fascia", size=(0.244, 0.062, 0.380),
             location=(x_cc, 0.512, 0.668), rotation=(tilt_cc, 0.0, 0.0), bevel=0.012,
             mat_name="vectra_trim_titan", col=col, parent=parent)

    # 3а) Двойной центральный дефлектор обдува Vectra B (Z=0.818)
    for dx_v, vtag in [(-0.056, "L"), (0.056, "R")]:
        make_box(f"Center_AirVent_{vtag}", size=(0.094, 0.026, 0.052),
                 location=(x_cc + dx_v, cc_y(0.818, -0.002), 0.818), rotation=(tilt_cc, 0.0, 0.0), bevel=0.004,
                 mat_name="trim_black_matte", col=col, parent=parent)

    # 3б) Фирменный верхний ряд из 6 кнопок Vectra B (подогревы, аварийка, TC, рециркуляция, обогрев стекла — Z=0.768)
    for ib, btag in enumerate(["SeatHeatL", "EcoMode", "HazardRed", "TC_Off", "Recirc", "SeatHeatR"]):
        bx = x_cc - 0.088 + ib * 0.0352
        bmat = "door_warning_red" if btag == "HazardRed" else "trim_black_matte"
        make_box(f"Vectra_UpperSwitch_{btag}", size=(0.028, 0.018, 0.022),
                 location=(bx, cc_y(0.768, -0.008), 0.768), rotation=(tilt_cc, 0.0, 0.0), bevel=0.003,
                 mat_name=bmat, col=col, parent=parent)
        if btag != "HazardRed":
            make_box(f"Vectra_UpperSwitchLED_{btag}", size=(0.012, 0.004, 0.004),
                     location=(bx, cc_y(0.768, -0.017), 0.774), rotation=(tilt_cc, 0.0, 0.0),
                     mat_name="amber_led", col=col, parent=parent)

    # 3в) Штатная 1-DIN магнитола OPEL CCR 600 / CDR 500 (Z=0.712)
    rad = make_box("Radio_Opel_CCR600_CDR500", size=(0.194, 0.024, 0.058),
                   location=(x_cc, cc_y(0.712, -0.005), 0.712), rotation=(tilt_cc, 0.0, 0.0), bevel=0.003,
                   mat_name="opel_radio", col=col, parent=parent)
    assign_planar_uv(rad.data, axis="Y", flip_x=False, flip_y=False)

    # 3г) ЦИФРОВОЙ КЛИМАТ-КОНТРОЛЬ OPEL VECTRA B ECC ('21.0°C' · AUTO · ECO, Z=0.628)!
    ecc_box = make_box("Opel_ECC_ClimateHousing", size=(0.204, 0.024, 0.080),
                       location=(x_cc, cc_y(0.628, -0.004), 0.628), rotation=(tilt_cc, 0.0, 0.0), bevel=0.005,
                       mat_name="trim_black_matte", col=col, parent=parent)
    ecc_face = make_box("Opel_ECC_DigitalFace_21C", size=(0.194, 0.006, 0.072),
                        location=(x_cc, cc_y(0.628, -0.015), 0.628), rotation=(tilt_cc, 0.0, 0.0),
                        mat_name="opel_ecc_climate", col=col, parent=parent)
    assign_planar_uv(ecc_face.data, axis="Y", flip_x=False, flip_y=False)

    # Выдвижные подстаканники и пепельница Vectra B внизу консоли (Z=0.545)
    make_box("CenterConsole_Cupholder_Ashtray", size=(0.184, 0.036, 0.048),
             location=(x_cc, cc_y(0.545, 0.002), 0.545), rotation=(tilt_cc, 0.0, 0.0), bevel=0.005,
             mat_name="trim_black_matte", col=col, parent=parent)

    # 4. П-ОБРАЗНЫЙ НИЖНИЙ ТОННЕЛЬ ЦЕНТРАЛЬНОЙ КОНСОЛИ (ОТКРЫТ СНИЗУ — 0 ОВЕРЛАПА С ПОЛОМ!)
    g_tun = []
    for iy in range(10):
        y = 0.52 - iy * (0.52 - (-0.42)) / 9.0
        z_fl = BS.eval_floorpan_z(0.112, y) + 0.036
        z_top = 0.436 if y > 0.10 else 0.418
        g_tun.append([
            Vector((-0.115, y, z_fl)),
            Vector((-0.102, y, z_top)),
            Vector(( 0.118, y, z_top)),
            Vector(( 0.132, y, z_fl)),
        ])
    create_mesh_object("CenterConsole_Tunnel_Housing", build_grid_bmesh(g_tun, closed_v=False),
                       mat_name="interior_grey_plastic", col=col, parent=parent,
                       smooth=True, edge_split_deg=42.0)

    # Рычаг 5-МКПП Opel F23 + ФИРМЕННЫЙ БЛОК 4 КНОПОК СТЕКЛОПОДЪЁМНИКОВ VECTRA B НА ТОННЕЛЕ!
    make_box("Shifter_Trim_Bezel", size=(0.126, 0.146, 0.012),
             location=(0.010, 0.255, 0.442), bevel=0.004,
             mat_name="vectra_trim_titan", col=col, parent=parent)
    g_boot = []
    for (zb, rx_b, ry_b) in [
        (0.442, 0.055, 0.062), (0.470, 0.043, 0.049),
        (0.498, 0.035, 0.039), (0.526, 0.022, 0.024), (0.554, 0.013, 0.014),
    ]:
        g_boot.append([Vector((0.010 + rx_b * math.cos(2.0 * math.pi * k / 20),
                               0.255 + ry_b * math.sin(2.0 * math.pi * k / 20), zb)) for k in range(20)])
    create_mesh_object("Shifter_Leather_Boot", build_grid_bmesh(g_boot, closed_v=True),
                       mat_name="black_leather", col=col, parent=parent, smooth=True)
    make_cylinder("Shifter_Stalk", radius=0.008, depth=0.065, segments=12,
                  axis="Z", location=(0.010, 0.255, 0.576),
                  mat_name="chrome", col=col, parent=parent)
    make_cylinder("Shifter_Knob_F23_5Speed", radius=0.023, depth=0.046, segments=22,
                  axis="Z", location=(0.010, 0.255, 0.612), bevel=0.016,
                  mat_name="black_leather", col=col, parent=parent)
    make_cylinder("Shifter_Knob_TopCap", radius=0.015, depth=0.006, segments=18,
                  axis="Z", location=(0.010, 0.255, 0.636),
                  mat_name="vectra_trim_titan", col=col, parent=parent)

    # Аутентичный блок 4 кнопок ЭСП Vectra B на тоннеле позади рычага КПП!
    make_box("Vectra_Tunnel_WindowSwitchPanel", size=(0.118, 0.064, 0.012),
             location=(0.010, 0.130, 0.442), bevel=0.004,
             mat_name="trim_black_matte", col=col, parent=parent)
    for iw, (dx_w, dy_w, wtag) in enumerate([
        (-0.038,  0.014, "FL"), (-0.038, -0.014, "RL"),
        ( 0.038,  0.014, "FR"), ( 0.038, -0.014, "RR"),
    ]):
        make_box(f"Vectra_Tunnel_WinBtn_{wtag}", size=(0.022, 0.016, 0.010),
                 location=(0.010 + dx_w, 0.130 + dy_w, 0.451), bevel=0.002,
                 mat_name="interior_grey_plastic", col=col, parent=parent)

    # Ручник + центральный подлокотник
    make_tube_along_points("Handbrake_Lever_Leather",
                           [(-0.045, -0.05, 0.428), (-0.045, 0.10, 0.484)],
                           radius=0.015, segments=12, samples=6,
                           mat_name="black_leather", col=col, parent=parent)
    make_cylinder("Handbrake_ReleaseButton", radius=0.008, depth=0.016, segments=12,
                  axis="Y", location=(-0.045, 0.108, 0.487),
                  mat_name="chrome", col=col, parent=parent)
    make_box("Center_Armrest_Box", size=(0.152, 0.285, 0.100),
             location=(0.005, -0.25, 0.545), bevel=0.018,
             mat_name="black_leather", col=col, parent=parent)
    make_box("Center_Armrest_Pedestal", size=(0.130, 0.160, 0.108),
             location=(0.005, -0.30, 0.460), bevel=0.008,
             mat_name="interior_grey_plastic", col=col, parent=parent)

    # 5. РУЛЕВАЯ КОЛОНКА + ФИРМЕННЫЙ 4-СПИЦЕВЫЙ МУЛЬТИРУЛЬ OPEL VECTRA B С 3D-МОЛНИЕЙ И КНОПКАМИ АУДИО!
    col_tilt = math.radians(-22.0)
    make_box("SteeringColumn_Shroud", size=(0.105, 0.215, 0.095),
             location=(x_cl, 0.450, 0.732), rotation=(col_tilt, 0.0, 0.0), bevel=0.014,
             mat_name="trim_black_matte", col=col, parent=parent)
    for side_s, stag in [(-1, "TurnSignal"), (1, "Wipers")]:
        make_tube_along_points(f"SteeringStalk_{stag}",
                               [(x_cl + side_s * 0.048, 0.405, 0.756),
                                (x_cl + side_s * 0.145, 0.398, 0.778)],
                               radius=0.007, segments=8, samples=5,
                               mat_name="trim_black_matte", col=col, parent=parent)

    sw_piv = make_empty("SteeringWheel_Pivot", location=(x_cl, 0.318, 0.784),
                        rotation=(col_tilt, 0.0, 0.0), col=col, parent=parent, size=0.025)
    n_rim = 36
    rim_pts = [Vector((0.186 * math.cos(2.0 * math.pi * k / n_rim), 0.0, 0.186 * math.sin(2.0 * math.pi * k / n_rim)))
               for k in range(n_rim)]
    make_tube_along_points("SteeringWheel_Rim_Leather", rim_pts, radius=0.017, segments=12,
                           samples=n_rim, closed=True, mat_name="black_leather", col=col, parent=sw_piv)

    # 4 СПИЦЫ МУЛЬТИРУЛЯ OPEL VECTRA B (две боковые на 9/3 часа + две нижние V-спицы на 7/5 часов!)
    for sp_tag, p_end in [
        ("SideL", (-0.176, 0.0,  0.008)),
        ("SideR", ( 0.176, 0.0,  0.008)),
        ("LowL",  (-0.092, 0.0, -0.152)),
        ("LowR",  ( 0.092, 0.0, -0.152)),
    ]:
        make_tube_along_points(f"SteeringWheel_Spoke_{sp_tag}",
                               [(0.0, 0.022, -0.010), p_end],
                               radius=0.018 if "Side" in sp_tag else 0.016,
                               segments=10, samples=5,
                               mat_name="black_leather", col=col, parent=sw_piv)

    # Трапециевидная подушка Airbag Opel Vectra B 1999 Facelift
    make_box("SteeringWheel_Airbag_UpperPad", size=(0.176, 0.056, 0.074),
             location=(0.0, 0.014, 0.014), bevel=0.022,
             mat_name="interior_dash_top", col=col, parent=sw_piv)
    make_box("SteeringWheel_Airbag_LowerTaper", size=(0.128, 0.054, 0.080),
             location=(0.0, 0.014, -0.036), bevel=0.020,
             mat_name="interior_dash_top", col=col, parent=sw_piv)
    # 3D-эмблема Opel Blitz в хромированном кольце по центру подушки руля!
    build_opel_blitz_3d("SteeringWheel_OpelBlitz", radius=0.026, depth=0.006,
                        axis="Y", face_sign=-1, col=col, parent=sw_piv,
                        backing=True, loc=(0.0, -0.017, 0.012))

    # ФИРМЕННЫЕ КНОПКИ УПРАВЛЕНИЯ АУДИО НА ГОРИЗОНТАЛЬНЫХ СПИЦАХ МУЛЬТИРУЛЯ VECTRA B!
    for side_b, stag in [(-1, "L"), (1, "R")]:
        make_box(f"SteeringWheel_AudioPod_{stag}", size=(0.048, 0.022, 0.042),
                 location=(side_b * 0.118, -0.008, 0.010), bevel=0.006,
                 mat_name="trim_black_matte", col=col, parent=sw_piv)
        for ib_z, dz_b in enumerate([-0.011, 0.0, 0.011]):
            make_box(f"SteeringWheel_AudioBtn_{stag}_{ib_z+1}", size=(0.034, 0.008, 0.008),
                     location=(side_b * 0.118, -0.019, 0.010 + dz_b), bevel=0.002,
                     mat_name="interior_grey_plastic", col=col, parent=sw_piv)

    # Педальный узел (сцепление, тормоз, газ + площадка отдыха левой ноги)
    for ptag, px, py, pz, pw, ph in [
        ("Clutch", -0.468, 0.730, 0.360, 0.052, 0.068),
        ("Brake",  -0.368, 0.730, 0.360, 0.058, 0.068),
        ("Gas",    -0.262, 0.755, 0.346, 0.044, 0.115),
    ]:
        make_box(f"Pedal_Pad_{ptag}", size=(pw, 0.014, ph),
                 location=(px, py, pz), rotation=(0.35, 0.0, 0.0), bevel=0.003,
                 mat_name="rubber_black", col=col, parent=parent)
        make_tube_along_points(f"Pedal_Arm_{ptag}",
                               [(px, py + 0.008, pz + 0.010), (px, 0.818, 0.576)],
                               radius=0.006, segments=8, samples=5,
                               mat_name="forged_steel", col=col, parent=parent)
    make_box("Driver_DeadPedal_Footrest", size=(0.080, 0.022, 0.200),
             location=(-0.578, 0.790, 0.376), rotation=(0.55, 0.0, 0.0), bevel=0.005,
             mat_name="trim_black_matte", col=col, parent=parent)

    return sw_piv


def _build_seats_with_headrest_posts(col, parent):
    """5-местный салон Opel Vectra B Caravan с 5 подголовниками на 10 хромированных штырях с втулками."""
    tilt_front = 0.22
    tilt_rear  = 0.25

    for side, tag in [(-1, "L"), (1, "R")]:
        sx = side * 0.358
        sy = -0.020
        for dx_r, rtag in [(-0.180, "In"), (0.180, "Out")]:
            z_fl = BS.eval_floorpan_z(sx + dx_r, sy) + 0.036
            make_box(f"Seat_Front_{tag}_Rail_{rtag}", size=(0.034, 0.44, 0.028),
                     location=(sx + dx_r, sy, z_fl + 0.012), bevel=0.004,
                     mat_name="chassis_black", col=col, parent=parent)
            make_box(f"Seat_Front_{tag}_Riser_{rtag}", size=(0.030, 0.34, 0.104),
                     location=(sx + dx_r, sy, z_fl + 0.078), bevel=0.004,
                     mat_name="chassis_black", col=col, parent=parent)

        _make_closed_sculpted_cushion(
            f"Seat_Front_{tag}_Cushion", width=0.505, length=0.495, thickness=0.116, bolster_h=0.038,
            mat_name="seat_bolster_dark", col=col, parent=parent,
            location=(sx, sy + 0.035, 0.376), rotation=(-0.06, 0.0, 0.0)
        )
        make_box(f"Seat_Front_{tag}_CushionCenterFabric", size=(0.280, 0.435, 0.016),
                 location=(sx, sy + 0.035, 0.434), rotation=(-0.06, 0.0, 0.0), bevel=0.006,
                 mat_name="seat_center_fabric", col=col, parent=parent)

        for dx_h, htag in [(-0.240, "In"), (0.240, "Out")]:
            make_box(f"Seat_Front_{tag}_ReclineHinge_{htag}", size=(0.028, 0.084, 0.118),
                     location=(sx + dx_h, sy - 0.182, 0.430), bevel=0.006,
                     mat_name="trim_black_matte", col=col, parent=parent)
        make_cylinder(f"Seat_Front_{tag}_ReclineWheel", radius=0.034, depth=0.022, segments=18,
                      axis="X", location=(sx - side * 0.260, sy - 0.182, 0.420),
                      mat_name="trim_black_matte", col=col, parent=parent)

        y_bk = sy - 0.232
        z_bk = 0.716
        _make_closed_sculpted_cushion(
            f"Seat_Front_{tag}_Backrest", width=0.488, length=0.605, thickness=0.114, bolster_h=0.042,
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
            f"Seat_Front_{tag}_Headrest", width=0.254, length=0.184, thickness=0.096, bolster_h=0.008,
            mat_name="seat_bolster_dark", col=col, parent=parent,
            location=p_hr, rotation=(-math.pi * 0.5 + tilt_front - 0.12, 0.0, 0.0)
        )

    # Задний диван 60/40 + 3 задних подголовника на 6 хромированных штырях!
    _make_closed_sculpted_cushion(
        "Seat_Rear_Bench_Cushion", width=1.260, length=0.475, thickness=0.130, bolster_h=0.022,
        mat_name="seat_bolster_dark", col=col, parent=parent,
        location=(0.0, -0.725, 0.418), rotation=(-0.05, 0.0, 0.0),
        tunnel_cut_world_y=-0.725
    )
    for rx_f, rtag in [(-0.36, "L"), (0.0, "C"), (0.36, "R")]:
        make_box(f"Seat_Rear_CushionFabric_{rtag}", size=(0.29 if rtag != "C" else 0.23, 0.39, 0.015),
                 location=(rx_f, -0.725, 0.482), rotation=(-0.05, 0.0, 0.0), bevel=0.006,
                 mat_name="seat_center_fabric", col=col, parent=parent)

    y_rb, z_rb = -0.975, 0.716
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
                               [(side * 0.642, S.Y_B_PILLAR - 0.01, 1.16),
                                (side * 0.662, S.Y_B_PILLAR - 0.01, 0.42)],
                               radius=0.008, segments=6, samples=6,
                               mat_name="seatbelt_black", col=col, parent=parent)
        make_box(f"Seatbelt_Buckle_Front_{tag}", size=(0.024, 0.044, 0.072),
                 location=(side * 0.130, -0.145, 0.450), bevel=0.004,
                 mat_name="trim_black_matte", col=col, parent=parent)


def _build_headliner_and_caravan_trunk(col, parent):
    """Цельный потолок универсала Opel Vectra B Caravan + просторный багажник со шторкой и запаской в нише пола!"""
    nx, ny = 18, 24
    g_hl = []
    for iy in range(ny):
        y = -1.99 + (0.24 - (-1.99)) * iy / (ny - 1)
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

    make_tube_along_points("Rearview_Mirror_Stalk",
                           [(0.0, 0.240, 1.384), (0.0, 0.288, 1.272)],
                           radius=0.007, segments=8, samples=4, mat_name="trim_black_matte", col=col, parent=parent)
    make_box("Rearview_Mirror_Housing", size=(0.214, 0.028, 0.055),
             location=(0.0, 0.298, 1.272), bevel=0.008, mat_name="trim_black_matte", col=col, parent=parent)
    make_box("Rearview_Mirror_Glass", size=(0.200, 0.005, 0.044),
             location=(0.0, 0.282, 1.272), mat_name="mirror_chrome", col=col, parent=parent)
    for side, tag in [(-1, "L"), (1, "R")]:
        make_box(f"SunVisor_{tag}", size=(0.33, 0.132, 0.016),
                 location=(side * 0.295, 0.190, 1.374), rotation=(0.14, 0.0, 0.0), bevel=0.006,
                 mat_name="headliner_grey", col=col, parent=parent)
        for yr_g, gtag in [(-0.08, "Front"), (-0.78, "Rear")]:
            make_box(f"Roof_GrabHandle_{gtag}_{tag}", size=(0.022, 0.152, 0.026),
                     location=(side * 0.492, yr_g, 1.375), bevel=0.006,
                     mat_name="headliner_grey", col=col, parent=parent)
    make_box("Interior_DomeLight_Front", size=(0.140, 0.082, 0.014),
             location=(0.0, 0.140, 1.396), bevel=0.004, mat_name="interior_light_grey", col=col, parent=parent)
    make_box("Interior_DomeLight_Trunk", size=(0.112, 0.052, 0.014),
             location=(0.0, -1.580, 1.398), bevel=0.004, mat_name="interior_light_grey", col=col, parent=parent)

    # ПРОСТОРНЫЙ БАГАЖНИК УНИВЕРСАЛА OPEL VECTRA B CARAVAN (460 / 1490 л со шторкой и запаской в нише пола!)
    make_box("Trunk_Caravan_LoadFloor", size=(1.04, 1.06, 0.020),
             location=(0.0, -1.59, 0.536), bevel=0.005,
             mat_name="trunk_carpet", col=col, parent=parent)
    make_box("Trunk_Floor_LiftHandle", size=(0.092, 0.046, 0.010),
             location=(0.0, -2.02, 0.548), bevel=0.003,
             mat_name="trim_black_matte", col=col, parent=parent)
    for tx, ty, ttag in [(-0.45, -1.16, "FL"), (0.45, -1.16, "FR"), (-0.45, -2.02, "RL"), (0.45, -2.02, "RR")]:
        make_box(f"Trunk_TieDownLoop_{ttag}", size=(0.028, 0.042, 0.014),
                 location=(tx, ty, 0.550), bevel=0.003, mat_name="chrome", col=col, parent=parent)

    for side, tag in [(-1, "L"), (1, "R")]:
        make_box(f"Trunk_SideTrim_Lower_{tag}", size=(0.090, 0.98, 0.365),
                 location=(side * 0.565, -1.56, 0.722), bevel=0.016,
                 mat_name="trunk_carpet", col=col, parent=parent)
        make_box(f"Trunk_WheelArch_CarpetCover_{tag}", size=(0.140, 0.48, 0.240),
                 location=(side * 0.515, -1.30, 0.660), bevel=0.036,
                 mat_name="trunk_carpet", col=col, parent=parent)
        make_box(f"Trunk_SideStorage_AccessDoor_{tag}", size=(0.022, 0.26, 0.185),
                 location=(side * 0.512, -1.80, 0.715), bevel=0.006,
                 mat_name="interior_grey_plastic", col=col, parent=parent)
        make_box(f"Trunk_CargoCover_SideRail_{tag}", size=(0.070, 0.96, 0.032),
                 location=(side * 0.560, -1.56, 0.902), bevel=0.006,
                 mat_name="interior_grey_plastic", col=col, parent=parent)
    make_cylinder("Trunk_12V_PowerSocket", radius=0.015, depth=0.024, segments=16,
                  axis="X", location=(0.510, -1.88, 0.832),
                  mat_name="trim_black_matte", col=col, parent=parent)

    # Выдвижная шторка багажника Vectra B Caravan
    make_box("Trunk_CargoCover_Cassette", size=(1.15, 0.086, 0.076),
             location=(0.0, -1.110, 0.898), bevel=0.014,
             mat_name="interior_grey_plastic", col=col, parent=parent)
    make_box("Trunk_CargoCover_RetractSheet", size=(1.05, 0.38, 0.008),
             location=(0.0, -1.335, 0.902), bevel=0.002,
             mat_name="seat_bolster_dark", col=col, parent=parent)
    make_box("Trunk_CargoCover_PullBar", size=(1.07, 0.034, 0.020),
             location=(0.0, -1.530, 0.902), bevel=0.006,
             mat_name="trim_black_matte", col=col, parent=parent)

    # Органайзер с домкратом и ключом в нише 15" запаски (Y = S.Y_SPARE_WELL = -1.730!)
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
    """Собирает весь салон Opel Vectra B 1999 Facelift и багажник универсала Caravan, возвращает пивот руля."""
    col = get_or_create_collection("10_Interior_Cabin_Trunk")
    _build_floor_carpet_and_mats(col, root_parent)
    sw_piv = _build_dashboard_console_steering(col, root_parent)
    _build_seats_with_headrest_posts(col, root_parent)
    _build_headliner_and_caravan_trunk(col, root_parent)
    return sw_piv
