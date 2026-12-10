# -*- coding: utf-8 -*-
"""
Классический салон Mercedes-Benz C-Class W202 (1997 Mopf · C 220 CDI, LHD):
- Строгая двухцветная торпедо W202 (антрацитовый верх + светло-кварцевый низ) с богатой декоративной
  отделкой ПОЛИРОВАННЫМ ДЕРЕВОМ Zebrano / Wurzelnuss на центральной консоли, тоннеле КПП и торпедо;
- Классическая 3-шкальная приборка Mercedes W202 (крупный центральный спидометр 0..240 km/h с одометром
  'C 220 CDI', левый блок топливо/температура/часы, правый дизельный тахометр 0..6000) с 3 ободками;
- 4-спицевый руль Mercedes-Benz с объёмной 3D трёхлучевой звездой на подушке + ОДИН фирменный левый
  подрулевой переключатель (Kombihebel) + рычажок круиза Tempomat + круглый переключатель света слева;
- Центральная консоль в дереве Zebrano / Wurzelnuss: верхний ряд кнопок (красная аварийка, откидывание
  задних подголовников, ASR, ЦЗ), 2-зонная панель климата с ДВУМЯ ФИРМЕННЫМИ КОЛЁСИКАМИ ТЕМПЕРАТУРЫ
  MERCEDES (21°C) + 2 регулятора, и магнитола 'Mercedes-Benz Audio 10 RDS';
- Деревянный тоннель КПП с 4 кнопками ЭСП (фирменная компоновка Mercedes!), 5-МКПП 717.4 и ножным
  стояночным тормозом слева у педалей;
- 5-местный салон с 5 подголовниками на хромированных штырях (включая фирменные откидные задние
  подголовники W202!), глубокий багажник с полноразмерной запаской 15" 8-Loch и АКБ справа!
"""

import math
import bpy
import bmesh
from mathutils import Vector

import specs as S
import body_surface as BS
from materials import get_material
from geom_utils import (
    get_or_create_collection, make_empty, create_mesh_object, build_grid_bmesh,
    make_box, make_cylinder, make_hollow_cylinder, make_tube_along_points,
    assign_planar_uv, add_subsurf, set_smooth,
)
from build_body import build_mb_star_3d


def _make_closed_sculpted_cushion(name, width, length, height, bolster_h, bolster_w,
                                  pleats=4, location=(0, 0, 0), rotation=(0, 0, 0),
                                  mat_outer="quartz_leather", mat_center="quartz_velour",
                                  col=None, parent=None, is_backrest=False):
    """Единая анатомическая комфортная подушка/спинка сиденья W202 (2 материала в одном Subsurf-меше)."""
    bm = bmesh.new()
    nu, nv = 18, 14

    def surf_pt(u, v, top_side=True):
        taper = 1.0 - 0.08 * (max(0.0, v) ** 1.6) if is_backrest else (1.0 - 0.05 * (v * v))
        x = u * (width * 0.5) * taper
        y = v * (length * 0.5)
        au, av = abs(u), abs(v)
        edge_fade = math.sqrt(max(0.02, (1.0 - (au ** 3.2) * 0.85) * (1.0 - (av ** 3.6) * 0.80)))
        if top_side:
            z = (height * 0.5) * edge_fade
            u_in = 1.0 - bolster_w
            if au > u_in:
                t_b = (au - u_in) / bolster_w
                v_env = math.sin(((v + 1.0) * 0.5) * math.pi) ** 0.55
                if is_backrest and v > 0.65:
                    v_env *= max(0.25, 1.0 - (v - 0.65) / 0.35)
                z += bolster_h * math.sin(t_b * math.pi) * v_env
            elif pleats > 0 and av < 0.78:
                pv = ((v + 0.78) / 1.56) * pleats
                z += 0.008 * (abs(math.sin(pv * math.pi)) ** 0.55) - 0.006
            if is_backrest:
                z += 0.015 * math.exp(-((v + 0.30) / 0.45) ** 2) * (1.0 - 0.5 * au * au)
            else:
                z += 0.014 * max(0.0, v) * (1.0 - 0.4 * au * au)
        else:
            z = -(height * 0.5) * edge_fade
        return Vector((x, y, z))

    top_v = [[None] * nv for _ in range(nu)]
    bot_v = [[None] * nv for _ in range(nu)]
    for i in range(nu):
        u = -1.0 + 2.0 * i / (nu - 1)
        for j in range(nv):
            v = -1.0 + 2.0 * j / (nv - 1)
            if i == 0 or i == nu - 1 or j == 0 or j == nv - 1:
                vert = bm.verts.new(0.5 * (surf_pt(u, v, True) + surf_pt(u, v, False)))
                top_v[i][j] = bot_v[i][j] = vert
            else:
                top_v[i][j] = bm.verts.new(surf_pt(u, v, True))
                bot_v[i][j] = bm.verts.new(surf_pt(u, v, False))

    u_in = 1.0 - bolster_w
    for i in range(nu - 1):
        u_mid = -1.0 + 2.0 * (i + 0.5) / (nu - 1)
        for j in range(nv - 1):
            v_mid = -1.0 + 2.0 * (j + 0.5) / (nv - 1)
            ft = bm.faces.new((top_v[i][j], top_v[i + 1][j], top_v[i + 1][j + 1], top_v[i][j + 1]))
            ft.material_index = 1 if (abs(u_mid) < u_in * 0.96 and -0.76 < v_mid < (0.64 if is_backrest else 0.74)) else 0
            fb = bm.faces.new((bot_v[i][j], bot_v[i][j + 1], bot_v[i + 1][j + 1], bot_v[i + 1][j]))
            fb.material_index = 0

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    set_smooth(mesh)

    obj = bpy.data.objects.new(name, mesh)
    obj.location = location
    obj.rotation_euler = rotation
    obj.data.materials.append(get_material(mat_outer))
    obj.data.materials.append(get_material(mat_center))
    assign_planar_uv(mesh, axis="Z")
    if col is not None:
        col.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    add_subsurf(obj, levels=1, render_levels=2)
    return obj


def _build_dashboard_and_console_w202(col, root_parent):
    """
    Классическая строгая торпедо Mercedes-Benz W202:
    - 3-шкальная приборка Mercedes (0..240 km/h, C 220 CDI, 0..6000) в строгом прямоугольно-арочном козырьке;
    - Центральная консоль из полированного дерева Zebrano / Wurzelnuss: двойной дефлектор ->
      верхний ряд кнопок (аварийка, откидывание подголовников, ASR) -> 2-зонный климат с ДВУМЯ
      ребристыми колёсиками температуры Mercedes (21°C) -> магнитола 'Mercedes-Benz Audio 10 RDS' ->
      пепельница и полированный тоннель с 4 кнопками ЭСП и 5-МКПП 717.4!
    """
    objs = []

    # 1. ЕДИНОЕ СКУЛЬПТУРНОЕ ДВУХЦВЕТНОЕ ТОРПЕДО MERCEDES W202 (ширина ±0.728 м)
    u_vals = [-1.0, -0.992, -0.975, -0.94] + [-0.88 + 1.76 * k / 23.0 for k in range(24)] + [0.94, 0.975, 0.992, 1.0]
    nx = len(u_vals)
    prof_base = [
        (0.768, 0.870),  # 0: край у лобового проёма
        (0.728, 0.884),  # 1: верхняя полка
        (0.610, 0.878),  # 2: переход к козырьку
        (0.495, 0.848),  # 3: передний край верха
        (0.472, 0.794),  # 4: зона дефлекторов / приборки
        (0.474, 0.742),  # 5: над линией раздела
        (0.476, 0.732),  # 6: чёткая линия раздела цветов (антрацит / Quarz)
        (0.480, 0.718),  # 7: под линией раздела
        (0.506, 0.556),  # 8: низ бардачка / колени водителя
        (0.655, 0.508),  # 9: нижняя полка
        (0.768, 0.548),  # 10: примыкание к моторному щиту
    ]
    bm_d = bmesh.new()
    rings = []
    for u in u_vals:
        x = u * 0.728
        y_arch = -0.018 * (u * u)
        hood_env = 0.0
        if -0.55 < x < -0.17:
            hood_env = math.sin(((x + 0.55) / 0.38) * math.pi) ** 0.70

        ring = []
        for ip, (py, pz) in enumerate(prof_base):
            yy = py + y_arch
            zz = pz
            if ip in (2, 3):
                zz += 0.072 * hood_env
                if ip == 3:
                    yy -= 0.034 * hood_env
            elif ip == 4:
                yy += 0.090 * hood_env
                zz += 0.014 * hood_env
            ring.append(bm_d.verts.new((x, yy, zz)))
        rings.append(ring)

    n_p = len(prof_base)
    for ix in range(nx - 1):
        for ip in range(n_p):
            ip2 = (ip + 1) % n_p
            f = bm_d.faces.new((rings[ix][ip], rings[ix + 1][ip], rings[ix + 1][ip2], rings[ix][ip2]))
            f.material_index = 1 if (6 <= ip <= 9) else 0

    for end_idx, rev in [(0, True), (nx - 1, False)]:
        x_end = u_vals[end_idx] * 0.728
        c_top = bm_d.verts.new((x_end, 0.670, 0.800))
        c_bot = bm_d.verts.new((x_end, 0.670, 0.640))
        r_e = rings[end_idx]
        for ip in range(n_p):
            ip2 = (ip + 1) % n_p
            c_v = c_bot if (6 <= ip <= 9) else c_top
            ft = bm_d.faces.new((r_e[ip2], r_e[ip], c_v) if rev else (r_e[ip], r_e[ip2], c_v))
            ft.material_index = 1 if (6 <= ip <= 9) else 0
        bm_d.faces.new((r_e[6], c_top, c_bot) if not rev else (c_bot, c_top, r_e[6])).material_index = 0
        bm_d.faces.new((r_e[10], c_bot, c_top) if not rev else (c_top, c_bot, r_e[10])).material_index = 0

    bmesh.ops.recalc_face_normals(bm_d, faces=bm_d.faces)
    m_dash = bpy.data.meshes.new("Interior_Dashboard_Sculpted")
    bm_d.to_mesh(m_dash)
    bm_d.free()
    set_smooth(m_dash)
    dash_o = bpy.data.objects.new("Interior_Dashboard_Sculpted", m_dash)
    dash_o.data.materials.append(get_material("interior_dash_top"))
    dash_o.data.materials.append(get_material("quartz_plastic"))
    col.objects.link(dash_o)
    dash_o.parent = root_parent
    add_subsurf(dash_o, levels=1, render_levels=1)
    objs.append(dash_o)

    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Interior_Dash_SideCap_{tag}", size=(0.012, 0.26, 0.21),
                             location=(side * 0.730, 0.655, 0.698), bevel=0.006,
                             mat_name="interior_dash_top", col=col, parent=root_parent))

    # Декоративные накладки Zebrano / Wurzelnuss на торпедо + ручка бардачка + фирменный переключатель света Mercedes!
    for (x0, x1, wtag) in [(0.155, 0.700, "Pass"), (-0.700, -0.550, "Driver")]:
        g_wtr = []
        for dz, dy in [(-0.019, 0.002), (-0.019, -0.012), (0.019, -0.012), (0.019, 0.002)]:
            row = []
            for ix in range(12):
                xx = x0 + (x1 - x0) * ix / 11.0
                u_x = xx / 0.728
                yy = 0.476 - 0.018 * (u_x * u_x) + dy
                row.append(Vector((xx, yy, 0.732 + dz)))
            g_wtr.append(row)
        w_o = create_mesh_object(f"Interior_Dash_ZebranoTrim_{wtag}", build_grid_bmesh(g_wtr, closed_u=True),
                                 mat_name="wood_zebrano", col=col, parent=root_parent,
                                 smooth=True, edge_split_deg=42.0)
        assign_planar_uv(w_o.data, axis="Y")
        objs.append(w_o)

    objs.append(make_box("Interior_Glovebox_Handle", size=(0.088, 0.015, 0.020),
                         location=(0.33, 0.474, 0.680), bevel=0.005,
                         mat_name="chrome", col=col, parent=root_parent))
    # Фирменный круглый переключатель света Mercedes + ручка сброса ножного ручника слева!
    objs.append(make_cylinder("Interior_MB_LightSwitchDial", radius=0.024, depth=0.020, segments=22,
                              axis="Y", location=(-0.618, 0.468, 0.682), bevel=0.004,
                              mat_name="trim_black_matte", col=col, parent=root_parent))
    objs.append(make_box("Interior_MB_LightSwitch_Grip", size=(0.010, 0.014, 0.044),
                         location=(-0.618, 0.456, 0.682), bevel=0.002,
                         mat_name="interior_dash_top", col=col, parent=root_parent))
    objs.append(make_box("Interior_MB_ParkBrake_ReleasePull", size=(0.056, 0.038, 0.022),
                         location=(-0.612, 0.496, 0.595), bevel=0.004,
                         mat_name="trim_black_matte", col=col, parent=root_parent))

    # 2. КЛАССИЧЕСКАЯ 3-ШКАЛЬНАЯ ПРИБОРКА MERCEDES W202 (0..240 km/h, C 220 CDI, 0..6000!)
    g_bin = []
    for dy_b in [-0.040, 0.022]:
        row_b = [Vector((-0.360 - 0.155 * math.cos(math.pi * k / 16.0), 0.512 + dy_b,
                         0.778 + 0.098 * math.sin(math.pi * k / 16.0))) for k in range(17)]
        g_bin.append(row_b)
    objs.append(create_mesh_object("Interior_Cluster_ArchTunnel", build_grid_bmesh(g_bin),
                                   mat_name="interior_dash_top", col=col, parent=root_parent, smooth=True))

    cl_face = make_box("Interior_InstrumentCluster_Dials", size=(0.288, 0.008, 0.098),
                       location=(-0.360, 0.520, 0.822), rotation=(-0.18, 0.0, 0.0), bevel=0.016,
                       mat_name="gauge_cluster", col=col, parent=root_parent)
    assign_planar_uv(cl_face.data, axis="Y", flip_x=False, flip_y=False)
    objs.append(cl_face)

    # 3 классических ободка шкал Mercedes W202 (левый топливо/температура/часы, КРУПНЫЙ центральный спидометр, правый тахометр!)
    for (dx_g, dz_g, r_g, gtag) in [
        (-0.088, -0.002, 0.032, "LeftFuelTempClock"),
        ( 0.000,  0.002, 0.042, "CenterSpeedo240"),
        ( 0.088, -0.002, 0.032, "RightTach6000"),
    ]:
        objs.append(make_hollow_cylinder(f"Cluster_TrimRing_{gtag}", r_outer=r_g, r_inner=r_g - 0.0028,
                                         depth=0.011, segments=32, axis="Y",
                                         location=(-0.360 + dx_g, 0.511, 0.822 + dz_g),
                                         rotation=(-0.18, 0.0, 0.0), mat_name="chrome",
                                         col=col, parent=root_parent))

    # 3. ПРЯМОУГОЛЬНЫЕ ДЕФЛЕКТОРЫ ОБДУВА MERCEDES + ЦЕНТРАЛЬНЫЙ ТОННЕЛЬ + ПАНЕЛЬ ДЕРЕВА ZEBRANO / WURZELNUSS!
    for (xv, wv, vtag) in [(0.0, 0.255, "Center"), (-0.635, 0.088, "Left"), (0.635, 0.088, "Right")]:
        u_v = xv / 0.728
        yv_off = 0.472 - 0.018 * (u_v * u_v)
        objs.append(make_box(f"Interior_AirVent_Frame_{vtag}", size=(wv, 0.028, 0.062),
                             location=(xv, yv_off, 0.808), bevel=0.006,
                             mat_name="trim_black_matte", col=col, parent=root_parent))
        for islat in range(4):
            objs.append(make_box(f"Interior_AirVent_Slat_{vtag}_{islat}", size=(wv - 0.020, 0.016, 0.004),
                                 location=(xv, yv_off - 0.014, 0.790 + islat * 0.012),
                                 mat_name="interior_dash_top", col=col, parent=root_parent))
    # Центральное колёсико обдува свежего воздуха между дефлекторами Mercedes
    objs.append(make_cylinder("Interior_CenterVent_ThumbWheel", radius=0.015, depth=0.012, segments=18,
                              axis="X", location=(0.0, 0.458, 0.808),
                              mat_name="trim_black_matte", col=col, parent=root_parent))

    # Единый П-образный центральный тоннель W202 (от торпедо до задних пассажиров)
    g_con = []
    con_stations = [
        ( 0.695, 0.155, 0.152, 0.745),
        ( 0.535, 0.158, 0.154, 0.758),
        ( 0.492, 0.155, 0.148, 0.495),
        ( 0.395, 0.144, 0.134, 0.482),
        ( 0.235, 0.128, 0.120, 0.482),
        (-0.020, 0.122, 0.114, 0.482),
        (-0.280, 0.122, 0.114, 0.520),
        (-0.500, 0.118, 0.108, 0.555),
    ]
    for (yy, hwb, hwt, zt) in con_stations:
        zb = BS.eval_floorpan_z(hwb, yy) + 0.034
        g_con.append([
            Vector((-hwb, yy, zb)),
            Vector((-hwb, yy, zb + (zt - zb) * 0.48)),
            Vector((-hwt, yy, zt - 0.015)),
            Vector((-hwt * 0.78, yy, zt)),
            Vector(( 0.0,        yy, zt + 0.004)),
            Vector(( hwt * 0.78, yy, zt)),
            Vector(( hwt, yy, zt - 0.015)),
            Vector(( hwb, yy, zb + (zt - zb) * 0.48)),
            Vector(( hwb, yy, zb)),
        ])
    objs.append(create_mesh_object("Interior_CenterConsole_Sculpted", build_grid_bmesh(g_con, closed_v=False),
                                   mat_name="interior_dash_top", col=col, parent=root_parent,
                                   smooth=True, edge_split_deg=42.0))

    # ГЛАВНАЯ ПАНЕЛЬ ПОЛИРОВАННОГО ДЕРЕВА ZEBRANO / WURZELNUSS НА ЦЕНТРАЛЬНОЙ КОНСОЛИ W202!
    c_wood = make_box("Interior_CenterStack_ZebranoWood", size=(0.286, 0.036, 0.290),
                      location=(0.0, 0.485, 0.625), rotation=(-0.14, 0.0, 0.0), bevel=0.010,
                      mat_name="wood_zebrano", col=col, parent=root_parent)
    assign_planar_uv(c_wood.data, axis="Y")
    objs.append(c_wood)

    # 3.1 Верхний ряд классических кнопок W202 (подогрев, ASR, красная АВАРИЙКА, откидывание подголовников, ЦЗ!)
    sw_bar = make_box("Interior_W202_UpperSwitchRow", size=(0.232, 0.014, 0.034),
                      location=(0.0, 0.464, 0.738), rotation=(-0.14, 0.0, 0.0), bevel=0.003,
                      mat_name="w202_switches", col=col, parent=root_parent)
    assign_planar_uv(sw_bar.data, axis="Y", flip_x=False, flip_y=False)
    objs.append(sw_bar)

    # 3.2 2-ЗОННАЯ ПАНЕЛЬ КЛИМАТА W202 С ДВУМЯ ФИРМЕННЫМИ ОБЪЁМНЫМИ КОЛЁСИКАМИ ТЕМПЕРАТУРЫ MERCEDES (21°C)!
    cl_unit = make_box("Interior_W202_ClimatePanel", size=(0.236, 0.014, 0.088),
                       location=(0.0, 0.456, 0.672), rotation=(-0.14, 0.0, 0.0), bevel=0.003,
                       mat_name="climate_w202", col=col, parent=root_parent)
    assign_planar_uv(cl_unit.data, axis="Y", flip_x=False, flip_y=False)
    objs.append(cl_unit)

    # Два фирменных ребристых вертикальных колёсика температуры Mercedes (слева -0.084, справа +0.084)!
    for side_w, wtag in [(-1, "L"), (1, "R")]:
        tw = make_cylinder(f"Interior_MB_TempWheel_{wtag}", radius=0.022, depth=0.015, segments=24,
                           axis="X", location=(side_w * 0.084, 0.454, 0.672),
                           rotation=(-0.14, 0.0, 0.0), bevel=0.002,
                           mat_name="temp_wheel_scale", col=col, parent=root_parent)
        assign_planar_uv(tw.data, axis="Y", flip_x=False, flip_y=False)
        objs.append(tw)
    # Два круглых поворотных регулятора (скорость вентилятора слева + распределение потоков справа!)
    for side_d, dtag in [(-1, "FanSpeed"), (1, "AirDir")]:
        objs.append(make_cylinder(f"Interior_MB_ClimateDial_{dtag}", radius=0.019, depth=0.018, segments=22,
                                  axis="Y", location=(side_d * 0.032, 0.446, 0.672),
                                  rotation=(-0.14, 0.0, 0.0), bevel=0.003,
                                  mat_name="trim_black_matte", col=col, parent=root_parent))
        objs.append(make_box(f"Interior_MB_ClimateDialBar_{dtag}", size=(0.006, 0.010, 0.032),
                             location=(side_d * 0.032, 0.436, 0.672), rotation=(-0.14, 0.0, side_d * 0.4),
                             bevel=0.002, mat_name="interior_dash_top", col=col, parent=root_parent))

    # 3.3 ШТАТНАЯ МАГНИТОЛА 'MERCEDES-BENZ AUDIO 10 RDS' (1-DIN под панелью климата!)
    a10 = make_box("Interior_MB_Audio10_RDS", size=(0.228, 0.016, 0.068),
                   location=(0.0, 0.446, 0.586), rotation=(-0.14, 0.0, 0.0), bevel=0.003,
                   mat_name="audio10_rds", col=col, parent=root_parent)
    assign_planar_uv(a10.data, axis="Y", flip_x=False, flip_y=False)
    objs.append(a10)
    objs.append(make_cylinder("Interior_Audio10_VolKnob", radius=0.012, depth=0.018, segments=18,
                              axis="Y", location=(-0.090, 0.436, 0.586), rotation=(-0.14, 0.0, 0.0),
                              bevel=0.003, mat_name="trim_black_matte", col=col, parent=root_parent))

    # 4. ДЕРЕВЯННАЯ ПАНЕЛЬ ТОННЕЛЯ КПП ZEBRANO + 4 КНОПКИ ЭСП + 5-МКПП 717.4 + ПОДЛОКОТНИК W202!
    sh_wood = make_box("Interior_Shifter_ZebranoWood", size=(0.220, 0.375, 0.016),
                       location=(0.0, 0.245, 0.486), bevel=0.006,
                       mat_name="wood_zebrano", col=col, parent=root_parent)
    assign_planar_uv(sh_wood.data, axis="Z")
    objs.append(sh_wood)

    # ФИРМЕННЫЕ 4 КНОПКИ СТЕКЛОПОДЪЁМНИКОВ MERCEDES W202 + ДЖОЙСТИК ЗЕРКАЛ ВОКРУГ РЫЧАГА КПП!
    for (x_sw, y_sw, swtag) in [
        (-0.072, 0.320, "WinFL"), (0.072, 0.320, "WinFR"),
        (-0.072, 0.215, "WinRL"), (0.072, 0.215, "WinRR"),
    ]:
        objs.append(make_box(f"Interior_Console_Switch_{swtag}", size=(0.022, 0.036, 0.012),
                             location=(x_sw, y_sw, 0.497), bevel=0.003,
                             mat_name="trim_black_matte", col=col, parent=root_parent))
    objs.append(make_cylinder("Interior_Console_MirrorJoystick", radius=0.011, depth=0.018, segments=16,
                              axis="Z", location=(0.0, 0.140, 0.498), bevel=0.003,
                              mat_name="trim_black_matte", col=col, parent=root_parent))

    objs.append(make_hollow_cylinder("Interior_Shifter_ChromeRing", r_outer=0.056, r_inner=0.048,
                                     depth=0.010, segments=28, axis="Z", location=(0.0, 0.265, 0.494),
                                     mat_name="chrome", col=col, parent=root_parent))

    # Кожаный чехол 5-МКПП Mercedes 717.4 + классическая чёрная рукоятка КПП W202
    bm_bt = bmesh.new()
    n_ang_b, n_z_b = 24, 16
    rings_b = []
    for iz in range(n_z_b):
        t = iz / (n_z_b - 1)
        z = 0.494 + t * 0.120
        r_base = 0.048 * (1.0 - t) + 0.015 * t
        fold = 0.005 * math.sin(t * 4.5 * 2.0 * math.pi) * (1.0 - 0.5 * t)
        rings_b.append([bm_bt.verts.new(((r_base + fold * (0.85 + 0.25 * math.cos(2 * math.pi * k / n_ang_b * 3 + t * 4))) * math.cos(2 * math.pi * k / n_ang_b),
                                         0.265 + (r_base + fold * (0.85 + 0.25 * math.cos(2 * math.pi * k / n_ang_b * 3 + t * 4))) * math.sin(2 * math.pi * k / n_ang_b), z))
                        for k in range(n_ang_b)])
    for iz in range(n_z_b - 1):
        for k in range(n_ang_b):
            k2 = (k + 1) % n_ang_b
            bm_bt.faces.new((rings_b[iz][k], rings_b[iz][k2], rings_b[iz + 1][k2], rings_b[iz + 1][k]))
    objs.append(create_mesh_object("Interior_Shifter_LeatherBoot", bm_bt, mat_name="black_leather",
                                   col=col, parent=root_parent, smooth=True))

    bm_kn = bmesh.new()
    bmesh.ops.create_uvsphere(bm_kn, u_segments=24, v_segments=16, radius=0.024)
    bmesh.ops.scale(bm_kn, vec=(0.94, 0.98, 1.32), verts=bm_kn.verts)
    objs.append(create_mesh_object("Interior_Shifter_Knob_MB5Spd", bm_kn, mat_name="black_leather",
                                   col=col, parent=root_parent, smooth=True, location=(0.0, 0.265, 0.630)))
    objs.append(make_cylinder("Interior_Shifter_ShiftCap", radius=0.015, depth=0.005, segments=20,
                              axis="Z", location=(0.0, 0.265, 0.662),
                              mat_name="chrome", col=col, parent=root_parent))

    # Центральный подлокотник-бокс Mercedes W202 (без ручника между сидений — у W202 «ножник»!)
    arm_b = make_box("Interior_CenterArmrest_Base", size=(0.195, 0.36, 0.155),
                     location=(0.0, -0.26, 0.548), bevel=0.022, bevel_segs=3,
                     mat_name="interior_dash_top", col=col, parent=root_parent)
    add_subsurf(arm_b, 1, 1)
    objs.append(arm_b)
    arm_l = make_box("Interior_CenterArmrest_Lid", size=(0.205, 0.375, 0.048),
                     location=(0.0, -0.24, 0.642), bevel=0.018, bevel_segs=3,
                     mat_name="quartz_leather", col=col, parent=root_parent)
    add_subsurf(arm_l, 1, 2)
    objs.append(arm_l)

    objs.append(make_box("Interior_RearCenter_Storage", size=(0.135, 0.022, 0.068),
                         location=(0.0, -0.465, 0.535), bevel=0.005,
                         mat_name="trim_black_matte", col=col, parent=root_parent))

    return objs


def _build_steering_and_pedals_w202(col, root_parent):
    """
    Классический 4-спицевый руль Mercedes-Benz W202 с объёмной 3D трёхлучевой звездой на подушке,
    ОДНИМ фирменным левым многофункциональным подрулевым переключателем (Kombihebel) + Tempomat
    и педальным узлом с 4-й педалью ножного стояночного тормоза Mercedes!
    """
    objs = []
    objs.append(make_cylinder("Interior_Steering_ColumnShroud", radius=0.044, depth=0.165, segments=22,
                              axis="Y", location=(-0.360, 0.445, 0.752), rotation=(-0.34, 0.0, 0.0),
                              bevel=0.008, mat_name="interior_dash_top", col=col, parent=root_parent))
    objs.append(make_cylinder("Interior_Steering_UpperShaft", radius=0.014, depth=0.110, segments=16,
                              axis="Y", location=(-0.360, 0.400, 0.768), rotation=(-0.36, 0.0, 0.0),
                              mat_name="forged_steel", col=col, parent=root_parent))

    # ФИРМЕННЫЙ ОДИН ЛЕВЫЙ ПОДРУЛЕВОЙ ПЕРЕКЛЮЧАТЕЛЬ MERCEDES (Kombihebel) + малый рычажок круиза Tempomat сверху!
    objs.append(make_box("Interior_MB_Kombihebel_Stalk", size=(0.118, 0.016, 0.018),
                         location=(-0.360 - 0.095, 0.406, 0.775), rotation=(0.0, 0.10, 0.0), bevel=0.005,
                         mat_name="trim_black_matte", col=col, parent=root_parent))
    objs.append(make_box("Interior_MB_Tempomat_Stalk", size=(0.088, 0.012, 0.012),
                         location=(-0.360 - 0.078, 0.412, 0.806), rotation=(0.0, 0.24, 0.0), bevel=0.004,
                         mat_name="trim_black_matte", col=col, parent=root_parent))

    # Пивот 4-спицевого руля Mercedes W202 (вращается 15:1 с steer_angle_deg!)
    sw_piv = make_empty("SteeringWheel_Pivot", location=(-0.360, 0.332, 0.790),
                        rotation=(-0.36, 0.0, 0.0), col=col, parent=root_parent, size=0.10)
    r_wheel = 0.188
    rim_pts = [Vector((r_wheel * math.cos(2.0 * math.pi * k / 36.0), 0.0, r_wheel * math.sin(2.0 * math.pi * k / 36.0)))
               for k in range(36)]
    objs.append(make_tube_along_points("SteeringWheel_Rim_Leather", rim_pts, radius=0.018,
                                       segments=14, samples=48, closed=True,
                                       mat_name="black_leather", col=col, parent=sw_piv))

    # Классические 4 спицы руля Mercedes W202 (2 горизонтально-верхние + 2 нижние!)
    for (p_end, sp_tag) in [
        ((-0.175, 0.0,  0.002), "UpperL"),
        (( 0.175, 0.0,  0.002), "UpperR"),
        ((-0.105, 0.0, -0.146), "LowerL"),
        (( 0.105, 0.0, -0.146), "LowerR"),
    ]:
        objs.append(make_tube_along_points(f"SteeringWheel_Spoke_{sp_tag}",
                                           [(0.0, 0.012, -0.006),
                                            (p_end[0] * 0.55, 0.005, p_end[2] * 0.55),
                                            p_end],
                                           radius=0.022 if "Upper" in sp_tag else 0.018,
                                           segments=12, samples=10, mat_name="interior_dash_top",
                                           col=col, parent=sw_piv))

    # Подушка безопасности руля Mercedes W202 + ОБЪЁМНАЯ ХРОМИРОВАННАЯ 3D-ЗВЕЗДА MERCEDES ПО ЦЕНТРУ!
    bm_ab = bmesh.new()
    bmesh.ops.create_uvsphere(bm_ab, u_segments=28, v_segments=16, radius=1.0)
    for v in bm_ab.verts:
        vx, vy, vz = v.co.x, v.co.y, v.co.z
        t_z = (vz + 1.0) * 0.5
        vx *= (0.072 + 0.024 * t_z)
        vz = vz * 0.070 - 0.005
        vy = vy * 0.026 + 0.006
        if vy < -0.016:
            vy = -0.016 - 0.005 * (1.0 - min(1.0, (vx / 0.082) ** 2 + (vz / 0.068) ** 2))
        v.co = Vector((vx, vy, vz))
    objs.append(create_mesh_object("SteeringWheel_AirbagPad", bm_ab, mat_name="interior_dash_top",
                                   col=col, parent=sw_piv, smooth=True))

    _, sw_st_objs = build_mb_star_3d(
        "SteeringWheel_MB_Star", radius=0.026, thickness=0.006, axis="Y",
        location=(0.0, -0.022, 0.000), rotation=(0.0, 0.0, 0.0),
        with_ring=True, ring_ratio=0.12, col=col, parent=sw_piv, mat_name="chrome"
    )
    objs.extend(sw_st_objs)

    # Педальный узел Mercedes W202: НОЖНОЙ СТОЯНОЧНЫЙ ТОРМОЗ (слева) + сцепление + тормоз + напольный газ!
    objs.append(make_box("Pedal_ParkBrake_MB_Arm", size=(0.014, 0.018, 0.180),
                         location=(-0.585, 0.745, 0.480), rotation=(-0.22, 0.0, 0.0), bevel=0.003,
                         mat_name="forged_steel", col=col, parent=root_parent))
    objs.append(make_box("Pedal_ParkBrake_MB_Pad", size=(0.044, 0.016, 0.052),
                         location=(-0.585, 0.720, 0.405), rotation=(0.45, 0.0, 0.0), bevel=0.004,
                         mat_name="rubber_black", col=col, parent=root_parent))
    for (xp, wp, hp, ptag) in [(-0.470, 0.054, 0.070, "Clutch"), (-0.365, 0.060, 0.070, "Brake")]:
        objs.append(make_box(f"Pedal_{ptag}_Arm", size=(0.014, 0.020, 0.215),
                             location=(xp, 0.745, 0.475), rotation=(-0.22, 0.0, 0.0), bevel=0.003,
                             mat_name="forged_steel", col=col, parent=root_parent))
        objs.append(make_box(f"Pedal_{ptag}_Pad", size=(wp, 0.016, hp),
                             location=(xp, 0.722, 0.376), rotation=(0.45, 0.0, 0.0), bevel=0.004,
                             mat_name="rubber_black", col=col, parent=root_parent))
    objs.append(make_box("Pedal_Accelerator_FloorMounted", size=(0.044, 0.020, 0.210),
                         location=(-0.255, 0.726, 0.358), rotation=(0.55, 0.0, 0.0), bevel=0.005,
                         mat_name="rubber_black", col=col, parent=root_parent))

    return objs, sw_piv


def _build_seats_w202(col, root_parent):
    """5-местный салон Mercedes W202 (5 подголовников на хромированных штырях, в т.ч. фирменные откидные задние!)."""
    objs = []

    # 1. Передние кресла Mercedes W202 (водитель L и пассажир R)
    for side, tag in [(-1, "Driver_L"), (1, "Pass_R")]:
        sx = side * 0.360
        sy = -0.155
        for dx_r in [-0.19, 0.19]:
            objs.append(make_box(f"Seat_{tag}_Rail_{'In' if dx_r*side<0 else 'Out'}",
                                 size=(0.030, 0.43, 0.036), location=(sx + dx_r, sy + 0.02, 0.252),
                                 mat_name="chassis_black", col=col, parent=root_parent))
        base_t = make_box(f"Seat_{tag}_BaseTrim", size=(0.50, 0.45, 0.088),
                          location=(sx, sy + 0.04, 0.324), bevel=0.020, bevel_segs=3,
                          mat_name="quartz_plastic", col=col, parent=root_parent)
        add_subsurf(base_t, 1, 1)
        objs.append(base_t)
        objs.append(_make_closed_sculpted_cushion(
            f"Seat_{tag}_Cushion_Sculpted",
            width=0.515, length=0.490, height=0.106, bolster_h=0.052, bolster_w=0.32,
            pleats=5, location=(sx, sy + 0.04, 0.402), rotation=(0.10, 0.0, 0.0),
            col=col, parent=root_parent, is_backrest=False
        ))
        for dx_h in [-0.215, 0.215]:
            objs.append(make_box(f"Seat_{tag}_ReclineHinge_{'L' if dx_h<0 else 'R'}", size=(0.026, 0.110, 0.130),
                                 location=(sx + dx_h, sy - 0.170, 0.414), bevel=0.005,
                                 mat_name="quartz_plastic", col=col, parent=root_parent))
        objs.append(_make_closed_sculpted_cushion(
            f"Seat_{tag}_Backrest_Sculpted",
            width=0.505, length=0.615, height=0.118, bolster_h=0.060, bolster_w=0.32,
            pleats=5, location=(sx, sy - 0.215, 0.706), rotation=(-math.pi / 2.0 + 0.22, 0.0, 0.0),
            col=col, parent=root_parent, is_backrest=True
        ))
        # Подголовник Mercedes на 2 хромированных штырях
        for dx_h in [-0.068, 0.068]:
            objs.append(make_cylinder(f"Seat_{tag}_HeadrestGuide_{'L' if dx_h<0 else 'R'}",
                                      radius=0.012, depth=0.026, segments=14, axis="Z",
                                      location=(sx + dx_h, sy - 0.282, 0.998), rotation=(0.22, 0.0, 0.0),
                                      mat_name="quartz_plastic", col=col, parent=root_parent))
            objs.append(make_cylinder(f"Seat_{tag}_HeadrestPost_{'L' if dx_h<0 else 'R'}",
                                      radius=0.0056, depth=0.168, segments=14, axis="Z",
                                      location=(sx + dx_h, sy - 0.294, 1.042), rotation=(0.22, 0.0, 0.0),
                                      mat_name="chrome", col=col, parent=root_parent))
        objs.append(_make_closed_sculpted_cushion(
            f"Seat_{tag}_Headrest_Sculpted",
            width=0.212, length=0.138, height=0.088, bolster_h=0.010, bolster_w=0.25,
            pleats=0, location=(sx, sy - 0.305, 1.106), rotation=(-math.pi / 2.0 + 0.16, 0.0, 0.0),
            mat_outer="quartz_leather", mat_center="quartz_leather",
            col=col, parent=root_parent, is_backrest=True
        ))
        objs.append(make_box(f"Seat_{tag}_BeltBuckle", size=(0.024, 0.050, 0.062),
                             location=(sx - side * 0.230, sy - 0.085, 0.438), rotation=(0.28, 0.0, 0.0),
                             bevel=0.005, mat_name="trim_black_matte", col=col, parent=root_parent))
        objs.append(make_box(f"Seat_{tag}_BeltBuckle_RedBtn", size=(0.018, 0.018, 0.015),
                             location=(sx - side * 0.230, sy - 0.074, 0.468),
                             mat_name="badge_red", col=col, parent=root_parent))

    # 2. Задний 3-местный диван Mercedes W202 (Y = -1.02) + 3 ФИРМЕННЫХ ОТКИДНЫХ ЗАДНИХ ПОДГОЛОВНИКА!
    yr_s = -1.02
    rb_obj = _make_closed_sculpted_cushion(
        "RearSeat_BenchCushion_Sculpted",
        width=1.24, length=0.47, height=0.138, bolster_h=0.030, bolster_w=0.22,
        pleats=4, location=(0.0, yr_s + 0.05, 0.482), rotation=(0.10, 0.0, 0.0),
        col=col, parent=root_parent, is_backrest=False
    )
    bpy.context.view_layer.update()
    mw = rb_obj.matrix_world.copy()
    mw_inv = mw.inverted()
    for v in rb_obj.data.vertices:
        w = mw @ v.co
        z_min_w = BS.eval_floorpan_z(w.x, w.y) + 0.042
        if w.z < z_min_w:
            w.z = z_min_w
            v.co = mw_inv @ w
    rb_obj.data.update()
    objs.append(rb_obj)

    objs.append(_make_closed_sculpted_cushion(
        "RearSeat_Backrest_Sculpted",
        width=1.22, length=0.51, height=0.122, bolster_h=0.036, bolster_w=0.22,
        pleats=4, location=(0.0, yr_s - 0.235, 0.764), rotation=(-math.pi / 2.0 + 0.24, 0.0, 0.0),
        col=col, parent=root_parent, is_backrest=True
    ))
    objs.append(_make_closed_sculpted_cushion(
        "RearSeat_CenterArmrest_Folded",
        width=0.24, length=0.33, height=0.052, bolster_h=0.008, bolster_w=0.20,
        pleats=0, location=(0.0, yr_s - 0.145, 0.732), rotation=(-math.pi / 2.0 + 0.24, 0.0, 0.0),
        mat_outer="quartz_leather", mat_center="quartz_leather",
        col=col, parent=root_parent, is_backrest=True
    ))

    # 3 фирменных откидных задних подголовника W202 на дуговых хромированных штырях (итого ровно 5 подголовников!)
    for xh, htag in [(-0.38, "L"), (0.0, "C"), (0.38, "R")]:
        for dx_p, pside in [(-0.062, "L"), (0.062, "R")]:
            objs.append(make_box(f"RearSeat_FoldHeadrest_Hinge_{htag}_{pside}", size=(0.022, 0.036, 0.024),
                                 location=(xh + dx_p, yr_s - 0.305, 0.992), bevel=0.004,
                                 mat_name="trim_black_matte", col=col, parent=root_parent))
            # Изогнутый хромированный рычаг-штырь откидного подголовника Mercedes W202!
            objs.append(make_tube_along_points(
                f"RearSeat_FoldHeadrest_ChromeArm_{htag}_{pside}",
                [(xh + dx_p, yr_s - 0.305, 0.994),
                 (xh + dx_p, yr_s - 0.325, 1.045),
                 (xh + dx_p, yr_s - 0.312, 1.092)],
                radius=0.0052, segments=10, samples=10, mat_name="chrome",
                col=col, parent=root_parent
            ))
        objs.append(_make_closed_sculpted_cushion(
            f"RearSeat_FoldHeadrest_{htag}",
            width=0.200, length=0.120, height=0.078, bolster_h=0.008, bolster_w=0.25,
            pleats=0, location=(xh, yr_s - 0.310, 1.092), rotation=(-math.pi / 2.0 + 0.18, 0.0, 0.0),
            mat_outer="quartz_leather", mat_center="quartz_leather",
            col=col, parent=root_parent, is_backrest=True
        ))

    for side, tag in [(-1, "L"), (1, "R")]:
        sb_o = make_box(f"RearSeat_SideBolster_Fixed_{tag}", size=(0.078, 0.155, 0.29),
                        location=(side * 0.610, yr_s - 0.22, 0.748), rotation=(0.24, 0.0, 0.0),
                        bevel=0.020, bevel_segs=3, mat_name="quartz_leather", col=col, parent=root_parent)
        add_subsurf(sb_o, 1, 1)
        objs.append(sb_o)

    # Задняя полка W202 с фирменной аптечкой Mercedes-Benz по центру!
    objs.append(make_box("Interior_RearParcelShelf_W202", size=(1.18, 0.28, 0.024),
                         location=(0.0, -1.44, 0.910), bevel=0.008,
                         mat_name="quartz_carpet", col=col, parent=root_parent))
    objs.append(make_box("Interior_FirstAidKit_Lid", size=(0.26, 0.15, 0.012),
                         location=(0.0, -1.44, 0.926), bevel=0.004,
                         mat_name="quartz_plastic", col=col, parent=root_parent))

    return objs


def _build_carpet_headliner_pillars_trunk_w202(col, root_parent):
    """Ковролин пола, 4 коврика, потолок, плафон, салонное зеркало, ремни и глубокий багажник W202 с АКБ справа!"""
    objs = []

    # 1. Ковролин пола строго по BS.eval_floorpan_z (+34 мм)
    x_cp_frac = [-1.0, -0.87, -0.63, -0.34, -0.25, -0.18, -0.10, 0.0, 0.10, 0.18, 0.25, 0.34, 0.63, 0.87, 1.0]
    g_carp = []
    for iy in range(30):
        y = -1.26 + (0.905 - (-1.26)) * iy / 29.0
        hw_c = 0.72 if y > -0.92 else (0.72 - 0.14 * min(1.0, (-0.92 - y) / 0.32))
        g_carp.append([Vector((uf * hw_c, y, BS.eval_floorpan_z(uf * hw_c, y) + 0.034)) for uf in x_cp_frac])
    objs.append(create_mesh_object("Interior_Floor_Carpet_Sculpted", build_grid_bmesh(g_carp),
                                   mat_name="quartz_carpet", col=col, parent=root_parent, smooth=True))

    for (mx, my, ln, mtag) in [(-0.44, 0.34, 0.44, "FL"), (0.44, 0.34, 0.44, "FR"),
                               (-0.44, -0.50, 0.40, "RL"), (0.44, -0.50, 0.40, "RR")]:
        z_mat = BS.eval_floorpan_z(mx, my) + 0.037
        objs.append(make_box(f"Interior_FloorMat_Quartz_{mtag}", size=(0.40, ln, 0.008),
                             location=(mx, my, z_mat), bevel=0.016, bevel_segs=3,
                             mat_name="quartz_velour", col=col, parent=root_parent))
        if mtag == "FL":
            objs.append(make_box("Interior_FloorMat_HeelPad_FL", size=(0.18, 0.13, 0.004),
                                 location=(mx + 0.04, my + 0.09, z_mat + 0.005), bevel=0.006,
                                 mat_name="quartz_carpet", col=col, parent=root_parent))

    # 2. Светлый потолок салона вокруг выреза люка (X in [-0.34, 0.34], Y in [-0.38, -0.02])
    for (y0, y1, x0, x1, htag) in [
        (-0.02,  0.12, -0.56,  0.56, "Front"),
        (-0.84, -0.38, -0.57,  0.57, "Rear"),
        (-0.38, -0.02, -0.56, -0.34, "SideL"),
        (-0.38, -0.02,  0.34,  0.56, "SideR"),
    ]:
        g_hl = [[Vector((x0 + (x1 - x0) * ix / 7.0, y0 + (y1 - y0) * iy / 5.0,
                         BS.eval_roof_z(x0 + (x1 - x0) * ix / 7.0, y0 + (y1 - y0) * iy / 5.0) - 0.026))
                 for ix in range(8)] for iy in range(6)]
        objs.append(create_mesh_object(f"Interior_Headliner_{htag}", build_grid_bmesh(g_hl),
                                       mat_name="quartz_headliner", col=col, parent=root_parent, smooth=True))

    objs.append(make_box("Interior_DomeLight_Console", size=(0.168, 0.105, 0.022),
                         location=(0.0, 0.065, 1.350), bevel=0.006,
                         mat_name="quartz_plastic", col=col, parent=root_parent))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Interior_SunVisor_{tag}", size=(0.33, 0.125, 0.016),
                             location=(side * 0.29, 0.115, 1.335), rotation=(-0.28, 0.0, 0.0), bevel=0.007,
                             mat_name="quartz_headliner", col=col, parent=root_parent))
        objs.append(make_cylinder(f"Interior_SunVisor_Mount_{tag}", radius=0.008, depth=0.048, segments=10,
                                  axis="Z", location=(side * 0.42, 0.095, 1.356),
                                  mat_name="quartz_plastic", col=col, parent=root_parent))
        objs.append(make_box(f"Interior_Seatbelt_Strap_{tag}", size=(0.006, 0.044, 0.82),
                             location=(side * 0.648, S.Y_B_PILLAR - 0.015, 0.775),
                             rotation=(0.0, -side * 0.18, 0.0), mat_name="seatbelt_dark",
                             col=col, parent=root_parent))
        objs.append(make_box(f"Interior_BPillar_Trim_{tag}", size=(0.026, 0.088, 0.86),
                             location=(side * 0.662, S.Y_B_PILLAR, 0.805),
                             rotation=(0.0, -side * 0.18, 0.0), bevel=0.009,
                             mat_name="quartz_plastic", col=col, parent=root_parent))

    objs.append(make_tube_along_points("Interior_RearView_MirrorStalk",
                                       [(0.0, 0.100, 1.352), (0.0, 0.195, 1.318), (0.0, 0.258, 1.258)],
                                       radius=0.007, segments=10, samples=10, mat_name="trim_black_matte",
                                       col=col, parent=root_parent))
    objs.append(make_box("Interior_RearView_Mirror", size=(0.220, 0.032, 0.054),
                         location=(0.0, 0.258, 1.238), bevel=0.012,
                         mat_name="trim_black_matte", col=col, parent=root_parent))
    objs.append(make_box("Interior_RearView_MirrorGlass", size=(0.205, 0.004, 0.044),
                         location=(0.0, 0.241, 1.238), mat_name="mirror_chrome",
                         col=col, parent=root_parent))

    # 3. ГЛУБОКИЙ БАГАЖНИК MERCEDES W202 (Y = -1.52 .. -2.20) с запаской 15" 8-Loch и АКБ справа!
    objs.append(make_box("Trunk_Liftable_FloorCarpet", size=(1.08, 0.70, 0.018),
                         location=(0.0, -1.87, 0.496), bevel=0.006,
                         mat_name="trunk_carpet", col=col, parent=root_parent))
    objs.append(make_box("Trunk_Floor_LiftHandle", size=(0.088, 0.032, 0.008),
                         location=(0.0, -2.14, 0.508), bevel=0.002,
                         mat_name="trim_black_matte", col=col, parent=root_parent))
    for tx_l in [-0.46, 0.46]:
        for ty_l in [-1.60, -2.12]:
            objs.append(make_box(f"Trunk_TieDownLoop_{int(tx_l*10)}_{int(ty_l*10)}", size=(0.030, 0.022, 0.010),
                                 location=(tx_l, ty_l, 0.508), bevel=0.002,
                                 mat_name="chrome", col=col, parent=root_parent))
    objs.append(make_box("Trunk_FrontBulkhead_Carpet", size=(1.08, 0.024, 0.42),
                         location=(0.0, -1.520, 0.695), bevel=0.008,
                         mat_name="trunk_carpet", col=col, parent=root_parent))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Trunk_SideTrim_Carpet_{tag}", size=(0.024, 0.56, 0.39),
                             location=(side * 0.535, -1.80, 0.675), bevel=0.008,
                             mat_name="trunk_carpet", col=col, parent=root_parent))
        objs.append(make_box(f"Trunk_WheelArch_Cover_{tag}", size=(0.115, 0.34, 0.24),
                             location=(side * 0.48, -1.59, 0.600), bevel=0.022,
                             mat_name="trunk_carpet", col=col, parent=root_parent))

    # Фирменная особенность W202 CDI: тяжёлая дизельная АКБ 12V 95Ah в правой задней нише багажника!
    objs.append(make_box("Trunk_Battery_VartaMB_95Ah", size=(0.175, 0.295, 0.185),
                         location=(0.455, -1.96, 0.578), bevel=0.010,
                         mat_name="trim_black_matte", col=col, parent=root_parent))
    objs.append(make_box("Trunk_Battery_TopCap", size=(0.165, 0.280, 0.016),
                         location=(0.455, -1.96, 0.674), bevel=0.004,
                         mat_name="battery_blue_cap", col=col, parent=root_parent))
    objs.append(make_cylinder("Trunk_Battery_PosTerm", radius=0.010, depth=0.022, segments=14,
                              axis="Z", location=(0.405, -1.86, 0.688),
                              mat_name="badge_red", col=col, parent=root_parent))
    objs.append(make_cylinder("Trunk_Battery_NegTerm", radius=0.010, depth=0.022, segments=14,
                              axis="Z", location=(0.405, -2.06, 0.688),
                              mat_name="forged_steel", col=col, parent=root_parent))

    return objs


def build_interior(root_parent):
    col_int = get_or_create_collection("09_Interior_MB_W202")
    _build_dashboard_and_console_w202(col_int, root_parent)
    _, sw_piv = _build_steering_and_pedals_w202(col_int, root_parent)
    _build_seats_w202(col_int, root_parent)
    _build_carpet_headliner_pillars_trunk_w202(col_int, root_parent)
    return sw_piv
