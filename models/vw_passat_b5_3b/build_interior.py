# -*- coding: utf-8 -*-
"""
Профессиональный скульптинг светлого салона VW Passat B5 GP (3BG, 10/2000)
в максимальной комплектации Highline (LHD, Sonnenbeige / Pure Beige + Vavona):
- Единое двухцветное скульптурное торпедо от стойки до стойки с плавным козырьком
  приборной панели, утопленным щитком 1.9 TDI (4 хромированных кольца), плавной
  нижней бежевой панелью и заподлицо вписанным бардачком (без висящих коробок!);
- Плавная центральная консоль в каповом орехе Vavona с утопленными VW Climatronic,
  2-DIN навигацией MFD, кнопками, гофрированным 5-складочным кожаным чехлом 6-МКПП,
  подстаканниками, ручником и кожаным подлокотником;
- Анатомические скульптурные сиденья Highline (единые замкнутые multi-material Subsurf-меши:
  валики из кожи Sonnenbeige плавно переходят в стёганую центральную вставку Alcantara —
  НОЛЬ пересекающихся «подушек» и щелей!);
- Задний диван 60/40 с 3 скульптурными подголовниками и задней полкой строго внутри салона;
- Ковролин пола, математически повторяющий BS.eval_floorpan_z (+22 мм) — НОЛЬ просветов
  снизу или пересечений с тоннелем!
- Обшивка багажника строго внутри ниши (не выступает в крылья/фонари!) + запаска и домкрат.
"""

import math
import bpy
import bmesh
from mathutils import Vector, Matrix

import specs as S
import body_surface as BS
from materials import get_material
from geom_utils import (
    get_or_create_collection, make_empty, create_mesh_object, build_grid_bmesh,
    make_box, make_cylinder, make_hollow_cylinder, make_tube_along_points,
    assign_planar_uv, add_subsurf, set_smooth,
)


def _make_closed_sculpted_cushion(name, width, length, height, bolster_h, bolster_w,
                                  pleats=4, location=(0, 0, 0), rotation=(0, 0, 0),
                                  mat_outer="beige_leather", mat_center="beige_alcantara",
                                  col=None, parent=None, is_backrest=False):
    """
    Строит ЕДИНУЮ анатомически отскульпченную замкнутую подушку/спинку кресла Highline
    с развитыми боковыми валиками, горизонтальными стёгаными швами в центре и
    двухматериальным назначением (кожа по бокам/сзади + Alcantara в центральной зоне).
    """
    bm = bmesh.new()
    nu = 18  # поперечные станции (слева направо)
    nv = 14  # продольные станции (спереди назад или снизу вверх)

    def surf_pt(u, v, top_side=True):
        # u in [-1, 1] (ширина), v in [-1, 1] (длина/высота)
        # Плавное сужение к верхнему/переднему краю
        taper = 1.0 - 0.08 * (max(0.0, v) ** 1.6) if is_backrest else (1.0 - 0.05 * (v * v))
        x = u * (width * 0.5) * taper
        y = v * (length * 0.5)
        au = abs(u)
        av = abs(v)

        # Затухание толщины у краёв для мягкого закруглённого силуэта (суперэллипс)
        edge_fade = math.sqrt(max(0.02, (1.0 - (au ** 3.2) * 0.85) * (1.0 - (av ** 3.6) * 0.80)))

        if top_side:
            # Базовая высота рабочей поверхности
            z = (height * 0.5) * edge_fade
            # Развитые боковые валики поддержки Highline (|u| > 1 - bolster_w)
            u_in = 1.0 - bolster_w
            if au > u_in:
                t_b = (au - u_in) / bolster_w
                # Мягкий купол валика, затухающий к самым концам по длине
                v_env = math.sin(((v + 1.0) * 0.5) * math.pi) ** 0.55
                if is_backrest and v > 0.65:
                    v_env *= max(0.25, 1.0 - (v - 0.65) / 0.35)
                z += bolster_h * math.sin(t_b * math.pi) * v_env
            else:
                # Центральная углублённая зона Alcantara с горизонтальными стёгаными канавками!
                if pleats > 0 and av < 0.78:
                    pv = ((v + 0.78) / 1.56) * pleats
                    # Мягкие подушечки между поперечными швами
                    puff = abs(math.sin(pv * math.pi)) ** 0.55
                    z += 0.008 * puff - 0.006
            # Эргономический поясничный/подколенный прогиб
            if is_backrest:
                z += 0.014 * math.exp(-((v + 0.30) / 0.45) ** 2) * (1.0 - 0.5 * au * au)
            else:
                # Передний подколенный валик слегка приподнят
                z += 0.012 * max(0.0, v) * (1.0 - 0.4 * au * au)
        else:
            # Тыльная / нижняя закрытая поверхность подушки
            z = -(height * 0.5) * edge_fade
        return Vector((x, y, z))

    # Строим верхнюю и нижнюю сетки, сшитые по общему периметру (замкнутый водонепроницаемый меш!)
    top_v = [[None] * nv for _ in range(nu)]
    bot_v = [[None] * nv for _ in range(nu)]
    for i in range(nu):
        u = -1.0 + 2.0 * i / (nu - 1)
        for j in range(nv):
            v = -1.0 + 2.0 * j / (nv - 1)
            is_border = (i == 0 or i == nu - 1 or j == 0 or j == nv - 1)
            if is_border:
                pt = 0.5 * (surf_pt(u, v, True) + surf_pt(u, v, False))
                vert = bm.verts.new(pt)
                top_v[i][j] = vert
                bot_v[i][j] = vert
            else:
                top_v[i][j] = bm.verts.new(surf_pt(u, v, True))
                bot_v[i][j] = bm.verts.new(surf_pt(u, v, False))

    u_in = 1.0 - bolster_w
    for i in range(nu - 1):
        u_mid = -1.0 + 2.0 * (i + 0.5) / (nu - 1)
        for j in range(nv - 1):
            v_mid = -1.0 + 2.0 * (j + 0.5) / (nv - 1)
            # Верхняя (лицевая) грань
            ft = bm.faces.new((top_v[i][j], top_v[i + 1][j], top_v[i + 1][j + 1], top_v[i][j + 1]))
            # Назначаем слот 1 (Alcantara) центральной зоне, слот 0 (кожа) боковым валикам и краям!
            in_center = (abs(u_mid) < u_in * 0.96) and (-0.76 < v_mid < (0.62 if is_backrest else 0.74))
            ft.material_index = 1 if in_center else 0
            # Нижняя (тыльная) грань — всегда кожа (слот 0)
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


def _build_dashboard_and_console(col, root_parent):
    """
    Единое скульптурное двухцветное торпедо Highline (антрацит + Sonnenbeige + Vavona),
    плавный козырёк приборной панели, утопленные приборы, Climatronic, 2-DIN MFD,
    гофрированный 5-складочный чехол КПП, ручник и подлокотник!
    """
    objs = []

    # 1. ЕДИНОЕ ЗАМКНУТОЕ СКУЛЬПТУРНОЕ ДВУХЦВЕТНОЕ ТОРПЕДО (с чёткими ровными торцами без зигзагов Subsurf!)
    # Плотное разбиение по X с тройными контрольными петлями у краёв и ровной линией раздела цветов
    u_vals = [-1.0, -0.992, -0.975, -0.94] + [-0.88 + 1.76 * k / 23.0 for k in range(24)] + [0.94, 0.975, 0.992, 1.0]
    nx = len(u_vals)
    prof_base = [
        (0.852, 0.885),  # 0: край у лобового (строго перед жабо Y=0.855 — НОЛЬ оверлапа!)
        (0.810, 0.900),  # 1: верхняя полка
        (0.680, 0.892),  # 2: изгиб к козырьку
        (0.555, 0.862),  # 3: передний край верха
        (0.528, 0.805),  # 4: зона дефлекторов / приборки
        (0.530, 0.752),  # 5: контрольное ребро НАД линией раздела (антрацит)
        (0.532, 0.742),  # 6: чёткая ровная линия раздела цветов (антрацит -> бежевый!)
        (0.536, 0.730),  # 7: контрольное ребро ПОД линией раздела (бежевый)
        (0.560, 0.565),  # 8: низ бардачка / колени водителя
        (0.715, 0.515),  # 9: нижняя полка в ноги
        (0.852, 0.555),  # 10: примыкание к моторному щиту
    ]
    bm_d = bmesh.new()
    rings = []
    for u in u_vals:
        x = u * 0.722
        y_arch = -0.022 * (u * u)
        hood_env = 0.0
        if -0.54 < x < -0.18:
            hood_env = math.sin(((x + 0.54) / 0.36) * math.pi) ** 0.72

        ring = []
        for ip, (py, pz) in enumerate(prof_base):
            yy = py + y_arch
            zz = pz
            if ip in (2, 3):
                zz += 0.078 * hood_env
                if ip == 3:
                    yy -= 0.036 * hood_env
            elif ip == 4:
                # Глубокий арочный колодец приборки — щиток с 4 хром-кольцами полностью внутри козырька!
                yy += 0.095 * hood_env
                zz += 0.016 * hood_env
            ring.append(bm_d.verts.new((x, yy, zz)))
        rings.append(ring)

    n_p = len(prof_base)
    for ix in range(nx - 1):
        for ip in range(n_p):
            ip2 = (ip + 1) % n_p
            f = bm_d.faces.new((rings[ix][ip], rings[ix + 1][ip], rings[ix + 1][ip2], rings[ix][ip2]))
            # Строго горизонтальная ровная граница между антрацитом (0..5) и Sonnenbeige (6..9)!
            f.material_index = 1 if (6 <= ip <= 9) else 0

    # Разбиваем боковые торцы торпедо на аккуратные квады вокруг центра (НОЛЬ помятых n-gon зигзагов при Subsurf!)
    for end_idx, rev in [(0, True), (nx - 1, False)]:
        x_end = u_vals[end_idx] * 0.722
        c_top = bm_d.verts.new((x_end, 0.745, 0.815))
        c_bot = bm_d.verts.new((x_end, 0.745, 0.650))
        r_e = rings[end_idx]
        for ip in range(n_p):
            ip2 = (ip + 1) % n_p
            c_v = c_bot if (6 <= ip <= 9) else c_top
            verts_tri = (r_e[ip2], r_e[ip], c_v) if rev else (r_e[ip], r_e[ip2], c_v)
            ft = bm_d.faces.new(verts_tri)
            ft.material_index = 1 if (6 <= ip <= 9) else 0
        # Соединяем c_top и c_bot вдоль линии раздела ip=6 и ip=10
        f_mid1 = bm_d.faces.new((r_e[6], c_top, c_bot) if not rev else (c_bot, c_top, r_e[6]))
        f_mid1.material_index = 0
        f_mid2 = bm_d.faces.new((r_e[10], c_bot, c_top) if not rev else (c_top, c_bot, r_e[10]))
        f_mid2.material_index = 0

    bmesh.ops.recalc_face_normals(bm_d, faces=bm_d.faces)
    m_dash = bpy.data.meshes.new("Interior_Dashboard_Sculpted")
    bm_d.to_mesh(m_dash)
    bm_d.free()
    set_smooth(m_dash)
    dash_o = bpy.data.objects.new("Interior_Dashboard_Sculpted", m_dash)
    dash_o.data.materials.append(get_material("interior_dash_top"))
    dash_o.data.materials.append(get_material("beige_plastic"))
    col.objects.link(dash_o)
    dash_o.parent = root_parent
    add_subsurf(dash_o, levels=1, render_levels=1)
    objs.append(dash_o)

    # Штатные съёмные крышки блока предохранителей на левом и правом торцах торпедо (закрывают торец чисто!)
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Interior_Dash_FuseCover_{tag}", size=(0.012, 0.28, 0.22),
                             location=(side * 0.724, 0.725, 0.710), bevel=0.006,
                             mat_name="interior_dash_top", col=col, parent=root_parent))

    # Хромированная ручка бардачка + тонкая щель крышки бардачка
    objs.append(make_box("Interior_Glovebox_Handle", size=(0.088, 0.016, 0.022),
                         location=(0.30, 0.530, 0.692), bevel=0.005,
                         mat_name="chrome", col=col, parent=root_parent))

    # Изогнутые глянцевые деревянные планки Vavona строго по кривизне линии раздела торпедо!
    for (x0, x1, wtag) in [(0.185, 0.695, "Pass"), (-0.695, -0.535, "Driver")]:
        g_wtr = []
        for dz, dy in [(-0.015, 0.002), (-0.015, -0.012), (0.015, -0.012), (0.015, 0.002)]:
            row = []
            for ix in range(10):
                xx = x0 + (x1 - x0) * ix / 9.0
                u_x = xx / 0.722
                yy = 0.532 - 0.022 * (u_x * u_x) + dy
                row.append(Vector((xx, yy, 0.742 + dz)))
            g_wtr.append(row)
        w_o = create_mesh_object(f"Interior_Dash_WoodTrim_{wtag}", build_grid_bmesh(g_wtr, closed_u=True),
                                 mat_name="wood_vavona", col=col, parent=root_parent,
                                 smooth=True, edge_split_deg=42.0)
        assign_planar_uv(w_o.data, axis="Y")
        objs.append(w_o)

    # Переключатель фар слева от руля (утопленный диск с поворотной рукояткой)
    objs.append(make_cylinder("Interior_Headlight_SwitchDial", radius=0.026, depth=0.018, segments=22,
                              axis="Y", location=(-0.618, 0.525, 0.688), bevel=0.003,
                              mat_name="trim_black_matte", col=col, parent=root_parent))
    objs.append(make_box("Interior_Headlight_SwitchBar", size=(0.010, 0.016, 0.040),
                         location=(-0.618, 0.512, 0.688), bevel=0.002,
                         mat_name="interior_dash_top", col=col, parent=root_parent))

    # 2. ПРИБОРНАЯ ПАНЕЛЬ 1.9 TDI HIGHLINE В ГЛУБОКОМ АРОЧНОМ ТУННЕЛЕ (НОЛЬ торчащих чёрных углов!)
    # Скульптурный арочный туннель приборки (обнимает щиток по дуге козырька!)
    g_bin = []
    for dy_b in [-0.042, 0.024]:
        row_b = []
        for k in range(17):
            ang = math.pi * k / 16.0
            bx = -0.360 - 0.145 * math.cos(ang)
            bz = 0.790 + 0.102 * math.sin(ang)
            row_b.append(Vector((bx, 0.568 + dy_b, bz)))
        g_bin.append(row_b)
    objs.append(create_mesh_object("Interior_Cluster_ArchTunnel", build_grid_bmesh(g_bin),
                                   mat_name="interior_dash_top", col=col, parent=root_parent, smooth=True))
    # Арочно-скруглённая панель шкал 1.9 TDI (утоплена глубоко внутрь козырька на Y=0.576!)
    cl_face = make_box("Interior_InstrumentCluster_Dials", size=(0.268, 0.008, 0.102),
                       location=(-0.360, 0.576, 0.836), rotation=(-0.18, 0.0, 0.0), bevel=0.018,
                       mat_name="gauge_cluster", col=col, parent=root_parent)
    assign_planar_uv(cl_face.data, axis="Y", flip_x=False, flip_y=False)
    objs.append(cl_face)
    for (dx_g, dz_g, r_g, gtag) in [
        (-0.072, -0.004, 0.039, "Tach"),
        ( 0.072, -0.004, 0.039, "Speedo"),
        (-0.014,  0.028, 0.0135, "Temp"),
        ( 0.014,  0.028, 0.0135, "Fuel"),
    ]:
        objs.append(make_hollow_cylinder(f"Cluster_ChromeRing_{gtag}", r_outer=r_g, r_inner=r_g - 0.0032,
                                         depth=0.014, segments=28, axis="Y",
                                         location=(-0.360 + dx_g, 0.565, 0.836 + dz_g),
                                         rotation=(-0.18, 0.0, 0.0), mat_name="chrome",
                                         col=col, parent=root_parent))

    # 3. ДЕФЛЕКТОРЫ И ЕДИНАЯ СКУЛЬПТУРНАЯ ЦЕНТРАЛЬНАЯ КОНСОЛЬ + ТОННЕЛЬ (НОЛЬ висящих в воздухе панелей!)
    for (xv, wv, vtag) in [(0.0, 0.245, "Center"), (-0.630, 0.095, "Left"), (0.630, 0.095, "Right")]:
        u_v = xv / 0.722
        yv_off = 0.530 - 0.022 * (u_v * u_v)
        objs.append(make_box(f"Interior_AirVent_Frame_{vtag}", size=(wv, 0.028, 0.062),
                             location=(xv, yv_off, 0.818), bevel=0.006,
                             mat_name="trim_black_matte", col=col, parent=root_parent))
        for islat in range(4):
            objs.append(make_box(f"Interior_AirVent_Slat_{vtag}_{islat}", size=(wv - 0.020, 0.016, 0.004),
                                 location=(xv, yv_off - 0.014, 0.799 + islat * 0.013),
                                 mat_name="interior_dash_top", col=col, parent=root_parent))

    # ЕДИНЫЙ П-ОБРАЗНЫЙ ЦЕНТРАЛЬНЫЙ ТОННЕЛЬ + БОКОВЫЕ ЩЁКИ КОНСОЛИ (без плоского дна сквозь пол, сужен между кресел!)
    g_con = []
    con_stations = [
        ( 0.760, 0.144, 0.142, 0.755),
        ( 0.590, 0.146, 0.144, 0.768),
        ( 0.548, 0.144, 0.138, 0.502),
        ( 0.455, 0.136, 0.126, 0.486),
        ( 0.310, 0.120, 0.114, 0.486),
        ( 0.060, 0.114, 0.108, 0.486),
        (-0.240, 0.114, 0.106, 0.525),
        (-0.440, 0.112, 0.102, 0.560),
    ]
    for (yy, hwb, hwt, zt) in con_stations:
        zb = BS.eval_floorpan_z(hwb, yy) + 0.038
        row_c = [
            Vector((-hwb, yy, zb)),
            Vector((-hwb, yy, zb + (zt - zb) * 0.48)),
            Vector((-hwt, yy, zt - 0.015)),
            Vector((-hwt * 0.78, yy, zt)),
            Vector(( 0.0,        yy, zt + 0.004)),
            Vector(( hwt * 0.78, yy, zt)),
            Vector(( hwt, yy, zt - 0.015)),
            Vector(( hwb, yy, zb + (zt - zb) * 0.48)),
            Vector(( hwb, yy, zb)),
        ]
        g_con.append(row_c)
    con_o = create_mesh_object("Interior_CenterConsole_Sculpted", build_grid_bmesh(g_con, closed_v=False),
                               mat_name="beige_plastic", col=col, parent=root_parent,
                               smooth=True, edge_split_deg=42.0)
    objs.append(con_o)

    # Главная деревянная накладка центральной консоли Vavona (100% открыта и обрамлена щеками консоли!)
    c_wood = make_box("Interior_CenterStack_WoodBezel", size=(0.258, 0.036, 0.296),
                      location=(0.0, 0.540, 0.630), rotation=(-0.15, 0.0, 0.0), bevel=0.010,
                      mat_name="wood_vavona", col=col, parent=root_parent)
    assign_planar_uv(c_wood.data, axis="Y")
    objs.append(c_wood)

    # Чёрная аккуратная рамка верхнего ряда кнопок (Аварийка + Обогрев + Подогрев L/R + ESP)
    objs.append(make_box("Interior_UpperSwitchRow_Bezel", size=(0.204, 0.016, 0.032),
                         location=(0.0, 0.512, 0.746), rotation=(-0.15, 0.0, 0.0), bevel=0.003,
                         mat_name="interior_dash_top", col=col, parent=root_parent))
    for bx, bmat, bname in [
        (-0.076, "trim_black_matte", "SeatHeatL"),
        (-0.038, "trim_black_matte", "ESP"),
        ( 0.000, "badge_red",        "Hazard"),
        ( 0.038, "trim_black_matte", "RearDefrost"),
        ( 0.076, "trim_black_matte", "SeatHeatR"),
    ]:
        objs.append(make_box(f"Interior_Button_{bname}", size=(0.030, 0.014, 0.022),
                             location=(bx, 0.504, 0.746), rotation=(-0.15, 0.0, 0.0), bevel=0.002,
                             mat_name=bmat, col=col, parent=root_parent))

    # 2-DIN VW Radio Navigation System MFD (сверху) и VW Climatronic (снизу — 100% видны поверх Vavona!)
    mfd = make_box("Interior_MFD_Navigation_2DIN", size=(0.194, 0.016, 0.112),
                   location=(0.0, 0.510, 0.666), rotation=(-0.15, 0.0, 0.0), bevel=0.003,
                   mat_name="mfd_screen", col=col, parent=root_parent)
    assign_planar_uv(mfd.data, axis="Y", flip_x=False, flip_y=False)
    objs.append(mfd)

    clim = make_box("Interior_Climatronic_Unit", size=(0.194, 0.016, 0.068),
                    location=(0.0, 0.502, 0.562), rotation=(-0.15, 0.0, 0.0), bevel=0.003,
                    mat_name="climatronic_screen", col=col, parent=root_parent)
    assign_planar_uv(clim.data, axis="Y", flip_x=False, flip_y=False)
    objs.append(clim)

    # Деревянная накладка КПП Vavona (плотно лежит НА верхушке единого тоннеля Z=0.490 — НЕ висит в воздухе!)
    sh_wood = make_box("Interior_Shifter_WoodSurround", size=(0.208, 0.34, 0.016),
                       location=(0.0, 0.31, 0.490), bevel=0.006,
                       mat_name="wood_vavona", col=col, parent=root_parent)
    assign_planar_uv(sh_wood.data, axis="Z")
    objs.append(sh_wood)
    # Хромовая рамка основания чехла КПП
    objs.append(make_hollow_cylinder("Interior_Shifter_ChromeRing", r_outer=0.066, r_inner=0.056,
                                     depth=0.010, segments=28, axis="Z", location=(0.0, 0.275, 0.498),
                                     mat_name="chrome", col=col, parent=root_parent))
    # Скульптурный 5-складочный кожаный чехол рычага КПП (вместо простого гладкого конуса!)
    bm_bt = bmesh.new()
    n_ang_b = 24
    n_z_b = 18
    rings_b = []
    for iz in range(n_z_b):
        t = iz / (n_z_b - 1)
        z = 0.498 + t * 0.125
        # Плавное сужение снизу вверх + реалистичные мягкие кожаные складки!
        r_base = 0.058 * (1.0 - t) + 0.016 * t
        fold = 0.0055 * math.sin(t * 4.5 * 2.0 * math.pi) * (1.0 - 0.5 * t)
        ring = []
        for k in range(n_ang_b):
            a = 2.0 * math.pi * k / n_ang_b
            # Слегка асимметричная естественная драпировка кожи
            r_k = r_base + fold * (0.85 + 0.25 * math.cos(a * 3.0 + t * 4.0))
            ring.append(bm_bt.verts.new((r_k * math.cos(a), 0.275 + r_k * math.sin(a), z)))
        rings_b.append(ring)
    for iz in range(n_z_b - 1):
        for k in range(n_ang_b):
            k2 = (k + 1) % n_ang_b
            bm_bt.faces.new((rings_b[iz][k], rings_b[iz][k2], rings_b[iz + 1][k2], rings_b[iz + 1][k]))
    objs.append(create_mesh_object("Interior_Shifter_LeatherBoot", bm_bt, mat_name="black_leather",
                                   col=col, parent=root_parent, smooth=True))

    bm_kn = bmesh.new()
    bmesh.ops.create_uvsphere(bm_kn, u_segments=24, v_segments=16, radius=0.025)
    bmesh.ops.scale(bm_kn, vec=(0.95, 0.98, 1.28), verts=bm_kn.verts)
    objs.append(create_mesh_object("Interior_Shifter_Knob_6Spd", bm_kn, mat_name="black_leather",
                                   col=col, parent=root_parent, smooth=True, location=(0.0, 0.275, 0.638)))
    objs.append(make_cylinder("Interior_Shifter_ChromeCap", radius=0.016, depth=0.005, segments=20,
                              axis="Z", location=(0.0, 0.275, 0.670),
                              mat_name="chrome", col=col, parent=root_parent))

    # Подстаканники + ручник + мягкий скульптурный подлокотник Sonnenbeige
    for y_cup in [0.055, -0.035]:
        objs.append(make_hollow_cylinder(f"Interior_Cupholder_{int(y_cup*100)}", r_outer=0.039,
                                         r_inner=0.034, depth=0.044, segments=22, axis="Z",
                                         location=(0.038, y_cup, 0.482),
                                         mat_name="trim_black_matte", col=col, parent=root_parent))
    hb = make_box("Interior_Handbrake_Lever", size=(0.028, 0.240, 0.030),
                  location=(-0.058, 0.045, 0.512), rotation=(0.14, 0.0, 0.0), bevel=0.010, bevel_segs=3,
                  mat_name="black_leather", col=col, parent=root_parent)
    add_subsurf(hb, 1, 1)
    objs.append(hb)
    objs.append(make_cylinder("Interior_Handbrake_ChromeButton", radius=0.0085, depth=0.016, segments=14,
                              axis="Y", location=(-0.058, 0.168, 0.530),
                              mat_name="chrome", col=col, parent=root_parent))

    arm_b = make_box("Interior_CenterArmrest_Base", size=(0.172, 0.33, 0.155),
                     location=(0.0, -0.26, 0.552), bevel=0.024, bevel_segs=3,
                     mat_name="beige_plastic", col=col, parent=root_parent)
    add_subsurf(arm_b, 1, 1)
    objs.append(arm_b)
    arm_l = make_box("Interior_CenterArmrest_LeatherLid", size=(0.184, 0.355, 0.050),
                     location=(0.0, -0.24, 0.650), bevel=0.020, bevel_segs=3,
                     mat_name="beige_leather", col=col, parent=root_parent)
    add_subsurf(arm_l, 1, 2)
    objs.append(arm_l)
    objs.append(make_box("Interior_RearCenter_AirVents", size=(0.120, 0.022, 0.064),
                         location=(0.0, -0.428, 0.542), bevel=0.005,
                         mat_name="trim_black_matte", col=col, parent=root_parent))

    return objs


def _build_steering_and_pedals(col, root_parent):
    """3-спицевый кожано-деревянный руль Highline на пивоте вращения, подрулевые и педали."""
    objs = []
    objs.append(make_cylinder("Interior_Steering_ColumnShroud", radius=0.044, depth=0.175, segments=22,
                              axis="Y", location=(-0.360, 0.500, 0.762), rotation=(-0.34, 0.0, 0.0),
                              bevel=0.008, mat_name="interior_dash_top", col=col, parent=root_parent))
    objs.append(make_cylinder("Interior_Steering_UpperShaft", radius=0.015, depth=0.115, segments=16,
                              axis="Y", location=(-0.360, 0.452, 0.778), rotation=(-0.36, 0.0, 0.0),
                              mat_name="forged_steel", col=col, parent=root_parent))
    for side_s, stag in [(-1, "TurnCruise"), (1, "WiperMFA")]:
        objs.append(make_box(f"Interior_Stalk_{stag}", size=(0.110, 0.015, 0.017),
                             location=(-0.360 + side_s * 0.092, 0.455, 0.788),
                             rotation=(0.0, -side_s * 0.12, 0.0), bevel=0.005,
                             mat_name="trim_black_matte", col=col, parent=root_parent))

    sw_piv = make_empty("SteeringWheel_Pivot", location=(-0.360, 0.382, 0.802),
                        rotation=(-0.36, 0.0, 0.0), col=col, parent=root_parent, size=0.10)
    r_wheel = 0.185
    rim_pts = [Vector((r_wheel * math.cos(2.0 * math.pi * k / 32.0), 0.0, r_wheel * math.sin(2.0 * math.pi * k / 32.0)))
               for k in range(32)]
    objs.append(make_tube_along_points("SteeringWheel_Rim_Leather", rim_pts, radius=0.018,
                                       segments=14, samples=48, closed=True,
                                       mat_name="black_leather", col=col, parent=sw_piv))
    wood_pts = [Vector((r_wheel * math.cos(math.radians(a)), 0.0, r_wheel * math.sin(math.radians(a))))
                for a in range(38, 144, 6)]
    objs.append(make_tube_along_points("SteeringWheel_Rim_WoodTop", wood_pts, radius=0.0186,
                                       segments=14, samples=22, closed=False,
                                       mat_name="wood_vavona", col=col, parent=sw_piv))
    # 3-спицевый кожано-деревянный руль Highline с объёмной щитообразной подушкой и 3D-логотипом VW!
    for (p_end, sp_tag) in [((-0.172, 0.0, -0.012), "L"), ((0.172, 0.0, -0.012), "R"), ((0.0, 0.0, -0.174), "Bot")]:
        # Объёмные сужающиеся спицы с анатомическим расширением у обода
        objs.append(make_tube_along_points(f"SteeringWheel_Spoke_{sp_tag}",
                                           [(0.0, 0.012, -0.008),
                                            (p_end[0] * 0.55, 0.005, p_end[2] * 0.55),
                                            p_end],
                                           radius=0.022 if sp_tag != "Bot" else 0.020, segments=12, samples=10,
                                           mat_name="interior_dash_top", col=col, parent=sw_piv))
    # Два хромированных декоративных колечка на стыках дерева Vavona и кожи обода!
    for ang_c, ctag in [(38.0, "R"), (142.0, "L")]:
        ar = math.radians(ang_c)
        objs.append(make_cylinder(f"SteeringWheel_WoodRing_{ctag}", radius=0.0195, depth=0.006, segments=18,
                                  axis="X", location=(r_wheel * math.cos(ar), 0.0, r_wheel * math.sin(ar)),
                                  rotation=(0.0, -ar + math.pi / 2.0, 0.0),
                                  mat_name="chrome", col=col, parent=sw_piv))
    # Скульптурная щитообразная подушка безопасности VW 3BG (3-spoke trapezoid pad) + 3D VW-эмблема!
    bm_ab = bmesh.new()
    bmesh.ops.create_uvsphere(bm_ab, u_segments=28, v_segments=16, radius=1.0)
    for v in bm_ab.verts:
        vx, vy, vz = v.co.x, v.co.y, v.co.z
        # Трапециевидная форма щита: чуть шире сверху (по боковым спицам), мягко сужается к нижней спице!
        t_z = (vz + 1.0) * 0.5
        w_scale = 0.064 + 0.024 * t_z
        h_scale = 0.072
        vx *= w_scale
        vz = vz * h_scale - 0.008
        vy = vy * 0.026 + 0.006
        if vy < -0.016:
            vy = -0.016 - 0.005 * (1.0 - min(1.0, (vx / 0.075) ** 2 + (vz / 0.070) ** 2))
        v.co = Vector((vx, vy, vz))
    objs.append(create_mesh_object("SteeringWheel_AirbagPad", bm_ab, mat_name="interior_dash_top",
                                   col=col, parent=sw_piv, smooth=True))
    # Рельефная 3D-эмблема VW по центру подушки руля!
    objs.append(make_cylinder("SteeringWheel_VW_Backing", radius=0.027, depth=0.006, segments=28,
                              axis="Y", location=(0.0, -0.020, 0.002),
                              mat_name="gloss_black", col=col, parent=sw_piv))
    objs.append(make_hollow_cylinder("SteeringWheel_VW_Ring", r_outer=0.028, r_inner=0.023,
                                     depth=0.006, segments=28, axis="Y",
                                     location=(0.0, -0.022, 0.002),
                                     mat_name="chrome", col=col, parent=sw_piv))
    for (p1, p2) in [
        ((-0.014,  0.017), (-0.0055, -0.017)), ((-0.0055, -0.017), ( 0.000, -0.002)),
        (( 0.000, -0.002), ( 0.0055, -0.017)), (( 0.0055, -0.017), ( 0.014,  0.017)),
        ((-0.0085,  0.019), ( 0.000,  0.003)), (( 0.000,   0.003), ( 0.0085,  0.019)),
    ]:
        objs.append(make_tube_along_points("SteeringWheel_VW_Stroke",
                                           [Vector((p1[0], -0.0235, 0.002 + p1[1])),
                                            Vector((p2[0], -0.0235, 0.002 + p2[1]))],
                                           radius=0.0020, segments=6, samples=3,
                                           mat_name="chrome", col=col, parent=sw_piv))

    # Педальный узел (LHD)
    objs.append(make_box("Interior_DeadPedal_Footrest", size=(0.068, 0.016, 0.175),
                         location=(-0.600, 0.840, 0.365), rotation=(0.68, 0.0, 0.0), bevel=0.004,
                         mat_name="trim_black_matte", col=col, parent=root_parent))
    for (xp, wp, hp, ptag) in [
        (-0.465, 0.056, 0.072, "Clutch"),
        (-0.365, 0.062, 0.072, "Brake"),
        (-0.255, 0.044, 0.125, "Accelerator"),
    ]:
        objs.append(make_box(f"Pedal_{ptag}_Arm", size=(0.014, 0.020, 0.220),
                             location=(xp, 0.815, 0.482), rotation=(-0.22, 0.0, 0.0), bevel=0.003,
                             mat_name="forged_steel", col=col, parent=root_parent))
        objs.append(make_box(f"Pedal_{ptag}_Pad", size=(wp, 0.016, hp),
                             location=(xp, 0.792, 0.382), rotation=(0.45, 0.0, 0.0), bevel=0.004,
                             mat_name="rubber_black", col=col, parent=root_parent))

    return objs, sw_piv


def _build_seats_highline_beige(col, root_parent):
    """
    Анатомически отскульпченные кресла Highline Sonnenbeige (единые плавные Subsurf-формы
    без раздельных пересекающихся коробок!) и задний диван 60/40.
    """
    objs = []

    # 1. ПЕРЕДНИЕ КРЕСЛА HIGHLINE (водитель L и пассажир R)
    for side, tag in [(-1, "Driver_L"), (1, "Pass_R")]:
        sx = side * 0.365
        sy = -0.140
        # Стальные салазки + плавная нижняя пластиковая юбка основания кресла
        for dx_r in [-0.19, 0.19]:
            objs.append(make_box(f"Seat_{tag}_Rail_{'In' if dx_r*side<0 else 'Out'}",
                                 size=(0.030, 0.43, 0.036), location=(sx + dx_r, sy + 0.02, 0.256),
                                 mat_name="chassis_black", col=col, parent=root_parent))
        base_t = make_box(f"Seat_{tag}_BaseTrim_Beige", size=(0.49, 0.45, 0.090),
                          location=(sx, sy + 0.04, 0.328), bevel=0.022, bevel_segs=3,
                          mat_name="beige_plastic", col=col, parent=root_parent)
        add_subsurf(base_t, 1, 1)
        objs.append(base_t)
        objs.append(make_box(f"Seat_{tag}_HeightLever", size=(0.022, 0.140, 0.024),
                             location=(sx + side * 0.242, sy + 0.08, 0.345), rotation=(0.18, 0.0, 0.0),
                             bevel=0.007, mat_name="beige_plastic", col=col, parent=root_parent))
        for dz_k in [0.0, 0.060]:
            objs.append(make_cylinder(f"Seat_{tag}_ReclineKnob_{int(dz_k*100)}", radius=0.026, depth=0.028,
                                      segments=20, axis="X", location=(sx + side * 0.240, sy - 0.15, 0.435 + dz_k),
                                      bevel=0.004, mat_name="beige_plastic", col=col, parent=root_parent))

        # ЕДИНАЯ скульптурная подушка сиденья (боковые кожаные валики + стёганый центр Alcantara!)
        objs.append(_make_closed_sculpted_cushion(
            f"Seat_{tag}_Cushion_Sculpted",
            width=0.515, length=0.490, height=0.105, bolster_h=0.055, bolster_w=0.34,
            pleats=4, location=(sx, sy + 0.04, 0.410), rotation=(0.10, 0.0, 0.0),
            col=col, parent=root_parent, is_backrest=False
        ))

        # Два шарнирных кронштейна спинки к основанию (спинка откинута НАЗАД и физически опирается на подушку и шарниры!)
        for dx_h in [-0.215, 0.215]:
            objs.append(make_box(f"Seat_{tag}_ReclineHinge_{'L' if dx_h<0 else 'R'}", size=(0.026, 0.110, 0.130),
                                 location=(sx + dx_h, sy - 0.165, 0.420), bevel=0.005,
                                 mat_name="beige_plastic", col=col, parent=root_parent))
        # Спинка откинута НАЗАД (+0.22 рад от вертикали: низ примыкает к подушке Y=-0.286, верх на Y=-0.424 под подголовником!)
        objs.append(_make_closed_sculpted_cushion(
            f"Seat_{tag}_Backrest_Sculpted",
            width=0.505, length=0.635, height=0.118, bolster_h=0.068, bolster_w=0.34,
            pleats=5, location=(sx, sy - 0.215, 0.720), rotation=(-math.pi / 2.0 + 0.22, 0.0, 0.0),
            col=col, parent=root_parent, is_backrest=True
        ))

        # Длинные хромированные штыри (17.5 см) + втулки: строго по оси НАЗАД (+0.22 рад), глубоко в спинке И в подголовнике!
        for dx_h in [-0.068, 0.068]:
            objs.append(make_cylinder(f"Seat_{tag}_HeadrestGuide_{'L' if dx_h<0 else 'R'}",
                                      radius=0.013, depth=0.028, segments=14, axis="Z",
                                      location=(sx + dx_h, sy - 0.284, 1.022), rotation=(0.22, 0.0, 0.0),
                                      mat_name="beige_plastic", col=col, parent=root_parent))
            objs.append(make_cylinder(f"Seat_{tag}_HeadrestPost_{'L' if dx_h<0 else 'R'}",
                                      radius=0.0055, depth=0.175, segments=14, axis="Z",
                                      location=(sx + dx_h, sy - 0.296, 1.068), rotation=(0.22, 0.0, 0.0),
                                      mat_name="chrome", col=col, parent=root_parent))
        objs.append(_make_closed_sculpted_cushion(
            f"Seat_{tag}_Headrest_Sculpted",
            width=0.205, length=0.136, height=0.088, bolster_h=0.010, bolster_w=0.25,
            pleats=0, location=(sx, sy - 0.308, 1.132), rotation=(-math.pi / 2.0 + 0.16, 0.0, 0.0),
            mat_outer="beige_leather", mat_center="beige_leather",
            col=col, parent=root_parent, is_backrest=True
        ))

        # Замок ремня безопасности с красной кнопкой
        objs.append(make_box(f"Seat_{tag}_BeltBuckle", size=(0.026, 0.052, 0.065),
                             location=(sx - side * 0.232, sy - 0.09, 0.445), rotation=(0.28, 0.0, 0.0),
                             bevel=0.005, mat_name="trim_black_matte", col=col, parent=root_parent))
        objs.append(make_box(f"Seat_{tag}_BeltBuckle_RedBtn", size=(0.020, 0.020, 0.016),
                             location=(sx - side * 0.232, sy - 0.078, 0.476),
                             mat_name="badge_red", col=col, parent=root_parent))

    # 2. ЗАДНИЙ ДИВАН HIGHLINE (подушка с реальным нижним вырезом под тоннель пола — НОЛЬ оверлапа с полом и ковром!)
    yr_s = -1.04
    rb_obj = _make_closed_sculpted_cushion(
        "RearSeat_BenchCushion_Sculpted",
        width=1.20, length=0.47, height=0.138, bolster_h=0.030, bolster_w=0.22,
        pleats=4, location=(0.0, yr_s + 0.06, 0.486), rotation=(0.10, 0.0, 0.0),
        col=col, parent=root_parent, is_backrest=False
    )
    # Формуем нижнюю поверхность подушки точно по высоте центрального тоннеля и ковролина (+42 мм)
    bpy.context.view_layer.update()
    mw = rb_obj.matrix_world.copy()
    mw_inv = mw.inverted()
    for v in rb_obj.data.vertices:
        w = mw @ v.co
        z_min_w = BS.eval_floorpan_z(w.x, w.y) + 0.044
        if w.z < z_min_w:
            w.z = z_min_w
            v.co = mw_inv @ w
    rb_obj.data.update()
    objs.append(rb_obj)

    # Задняя спинка откинута НАЗАД (+0.25 рад: низ на подушке Y=-1.21, верх на Y=-1.339 прямо под всеми 3 подголовниками!)
    objs.append(_make_closed_sculpted_cushion(
        "RearSeat_Backrest_Sculpted",
        width=1.18, length=0.52, height=0.124, bolster_h=0.036, bolster_w=0.22,
        pleats=4, location=(0.0, yr_s - 0.235, 0.775), rotation=(-math.pi / 2.0 + 0.25, 0.0, 0.0),
        col=col, parent=root_parent, is_backrest=True
    ))
    objs.append(_make_closed_sculpted_cushion(
        "RearSeat_CenterArmrest_Folded",
        width=0.23, length=0.33, height=0.052, bolster_h=0.008, bolster_w=0.20,
        pleats=0, location=(0.0, yr_s - 0.145, 0.742), rotation=(-math.pi / 2.0 + 0.25, 0.0, 0.0),
        mat_outer="beige_leather", mat_center="beige_leather",
        col=col, parent=root_parent, is_backrest=True
    ))
    # 3 компактных задних L-подголовника с НАСТОЯЩИМИ ХРОМИРОВАННЫМИ ШТЫРЯМИ И ВТУЛКАМИ (строго по оси спинки +0.25 рад!)
    for xh, htag in [(-0.37, "L"), (0.0, "C"), (0.37, "R")]:
        for dx_p, pside in [(-0.058, "L"), (0.058, "R")]:
            objs.append(make_cylinder(f"RearSeat_HeadrestGuide_{htag}_{pside}", radius=0.011, depth=0.024,
                                      segments=14, axis="Z", location=(xh + dx_p, -1.339, 1.020),
                                      rotation=(0.25, 0.0, 0.0), mat_name="beige_plastic",
                                      col=col, parent=root_parent))
            objs.append(make_cylinder(f"RearSeat_HeadrestPost_{htag}_{pside}", radius=0.005, depth=0.150,
                                      segments=12, axis="Z", location=(xh + dx_p, -1.348, 1.048),
                                      rotation=(0.25, 0.0, 0.0), mat_name="chrome",
                                      col=col, parent=root_parent))
        objs.append(_make_closed_sculpted_cushion(
            f"RearSeat_Headrest_{htag}",
            width=0.192, length=0.118, height=0.078, bolster_h=0.008, bolster_w=0.25,
            pleats=0, location=(xh, -1.358, 1.095), rotation=(-math.pi / 2.0 + 0.20, 0.0, 0.0),
            mat_outer="beige_leather", mat_center="beige_leather",
            col=col, parent=root_parent, is_backrest=True
        ))
    # Штатные компактные кожаные боковины заднего дивана (строго ВЫШЕ колёсной арки и по наклону спинки НАЗАД!)
    for side, tag in [(-1, "L"), (1, "R")]:
        sb_o = make_box(f"RearSeat_SideBolster_Fixed_{tag}", size=(0.078, 0.16, 0.30),
                        location=(side * 0.590, yr_s - 0.22, 0.760), rotation=(0.24, 0.0, 0.0),
                        bevel=0.022, bevel_segs=3, mat_name="beige_leather", col=col, parent=root_parent)
        add_subsurf(sb_o, 1, 1)
        objs.append(sb_o)

    # Задняя полка строго внутри C-стоек и ниже кромки проёма заднего стекла!
    objs.append(make_box("Interior_RearParcelShelf_Beige", size=(1.12, 0.28, 0.024),
                         location=(0.0, -1.45, 0.915), bevel=0.008,
                         mat_name="beige_carpet", col=col, parent=root_parent))

    return objs


def _build_carpet_headliner_pillars_trunk(col, root_parent):
    """
    Ковролин, точно облегающий BS.eval_floorpan_z (+36 мм, плотная сетка, НОЛЬ серых просветов!),
    коврики, потолок, плафон W8, зеркало, козырьки, ремни и полностью замкнутая формованная отделка багажника!
    """
    objs = []

    # 1. Плотный единый ковролин пола салона (сужается сзади у колёсных арок до ±0.57 — НОЛЬ оверлапов с шинами!)
    x_cp_frac = [-1.0, -0.87, -0.63, -0.34, -0.25, -0.18, -0.10, 0.0, 0.10, 0.18, 0.25, 0.34, 0.63, 0.87, 1.0]
    g_carp = []
    for iy in range(28):
        y = -1.24 + (0.980 - (-1.24)) * iy / 27.0
        # Плавное сужение ширины ковра в районе задних колёсных арок (y < -0.92)
        hw_c = 0.71 if y > -0.92 else (0.71 - 0.14 * min(1.0, (-0.92 - y) / 0.28))
        row = []
        for uf in x_cp_frac:
            x = uf * hw_c
            z = BS.eval_floorpan_z(x, y) + 0.036
            row.append(Vector((x, y, z)))
        g_carp.append(row)
    objs.append(create_mesh_object("Interior_Floor_Carpet_Sculpted", build_grid_bmesh(g_carp),
                                   mat_name="beige_carpet", col=col, parent=root_parent, smooth=True))

    # 4 формованных ворсовых коврика Sonnenbeige (плотно лежат на ковролине +39 мм — НЕ висят!)
    for (mx, my, ln, mtag) in [
        (-0.44,  0.38, 0.45, "FL"),
        ( 0.44,  0.38, 0.45, "FR"),
        (-0.44, -0.48, 0.38, "RL"),
        ( 0.44, -0.48, 0.38, "RR"),
    ]:
        z_mat = BS.eval_floorpan_z(mx, my) + 0.039
        objs.append(make_box(f"Interior_FloorMat_Beige_{mtag}", size=(0.41, ln, 0.008),
                             location=(mx, my, z_mat), bevel=0.018, bevel_segs=3,
                             mat_name="beige_alcantara", col=col, parent=root_parent))
        if mtag == "FL":
            objs.append(make_box("Interior_FloorMat_HeelPad_FL", size=(0.20, 0.14, 0.004),
                                 location=(mx + 0.04, my + 0.10, z_mat + 0.005), bevel=0.006,
                                 mat_name="beige_carpet", col=col, parent=root_parent))

    # 2. Светлый потолок салона строго по новому проёму люка (X in [-0.35, 0.35], Y in [-0.38, 0.04])!
    for (y0, y1, x0, x1, htag) in [
        ( 0.04,  0.17, -0.55,  0.55, "Front"),
        (-0.91, -0.38, -0.56,  0.56, "Rear"),
        (-0.38,  0.04, -0.55, -0.35, "SideL"),
        (-0.38,  0.04,  0.35,  0.55, "SideR"),
    ]:
        g_hl = []
        for iy in range(6):
            y = y0 + (y1 - y0) * iy / 5.0
            row = []
            for ix in range(8):
                x = x0 + (x1 - x0) * ix / 7.0
                row.append(Vector((x, y, BS.eval_roof_z(x, y) - 0.028)))
            g_hl.append(row)
        objs.append(create_mesh_object(f"Interior_Headliner_{htag}", build_grid_bmesh(g_hl),
                                       mat_name="beige_headliner", col=col, parent=root_parent, smooth=True))

    objs.append(make_box("Interior_DomeLight_W8_Console", size=(0.160, 0.110, 0.022),
                         location=(0.0, 0.110, 1.374), bevel=0.006,
                         mat_name="beige_plastic", col=col, parent=root_parent))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Interior_SunVisor_{tag}", size=(0.33, 0.130, 0.016),
                             location=(side * 0.29, 0.215, 1.334), rotation=(-0.35, 0.0, 0.0), bevel=0.007,
                             mat_name="beige_headliner", col=col, parent=root_parent))
        objs.append(make_box(f"Interior_Seatbelt_Strap_{tag}", size=(0.006, 0.044, 0.84),
                             location=(side * 0.629, S.Y_B_PILLAR - 0.015, 0.790),
                             rotation=(0.0, -side * 0.18, 0.0),
                             mat_name="seatbelt_beige", col=col, parent=root_parent))
        objs.append(make_box(f"Interior_BPillar_Trim_Beige_{tag}", size=(0.028, 0.090, 0.90),
                             location=(side * 0.642, S.Y_B_PILLAR, 0.822),
                             rotation=(0.0, -side * 0.18, 0.0), bevel=0.009,
                             mat_name="beige_plastic", col=col, parent=root_parent))

    # Салонное зеркало заднего вида с кронштейном крепления к потолочной консоли (НЕ висит в воздухе!)
    objs.append(make_tube_along_points(
        "Interior_RearView_MirrorStalk",
        [(0.0, 0.155, 1.378), (0.0, 0.255, 1.340), (0.0, 0.315, 1.275)],
        radius=0.007, segments=10, samples=10, mat_name="trim_black_matte", col=col, parent=root_parent
    ))
    objs.append(make_box("Interior_RearView_Mirror", size=(0.220, 0.032, 0.054),
                         location=(0.0, 0.315, 1.255), bevel=0.012,
                         mat_name="trim_black_matte", col=col, parent=root_parent))
    objs.append(make_box("Interior_RearView_MirrorGlass", size=(0.205, 0.004, 0.044),
                         location=(0.0, 0.298, 1.255), mat_name="mirror_chrome",
                         col=col, parent=root_parent))

    # 3. ПОЛНОСТЬЮ ЗАМКНУТАЯ ФОРМОВАННАЯ ОТДЕЛКА БАГАЖНИКА (строго без пересечений со спинкой, крышкой и днищем!)
    objs.append(make_box("Trunk_Liftable_FloorCarpet", size=(1.10, 0.69, 0.020),
                         location=(0.0, -1.795, 0.490), bevel=0.006,
                         mat_name="trunk_carpet", col=col, parent=root_parent))
    objs.append(make_box("Trunk_Floor_LiftHandle", size=(0.088, 0.032, 0.008),
                         location=(0.0, -2.06, 0.503), bevel=0.002,
                         mat_name="trim_black_matte", col=col, parent=root_parent))
    for tx_l in [-0.46, 0.46]:
        for ty_l in [-1.52, -2.04]:
            objs.append(make_box(f"Trunk_TieDownLoop_{int(tx_l*10)}_{int(ty_l*10)}", size=(0.032, 0.024, 0.010),
                                 location=(tx_l, ty_l, 0.504), bevel=0.002,
                                 mat_name="chrome", col=col, parent=root_parent))
    # Передняя перегородка багажника строго от пола Z=0.460 до полки Z=0.900 (НОЛЬ оверлапов с днищем и запаской!)
    objs.append(make_box("Trunk_FrontBulkhead_Carpet", size=(1.10, 0.026, 0.44),
                         location=(0.0, -1.445, 0.680), bevel=0.008,
                         mat_name="trunk_carpet", col=col, parent=root_parent))
    objs.append(make_box("Trunk_UpperDeck_Carpet", size=(1.08, 0.24, 0.016),
                         location=(0.0, -1.55, 0.892), bevel=0.004,
                         mat_name="trunk_carpet", col=col, parent=root_parent))
    objs.append(make_box("Trunk_RearWall_Carpet", size=(1.04, 0.022, 0.105),
                         location=(0.0, -2.118, 0.515), bevel=0.004,
                         mat_name="trunk_carpet", col=col, parent=root_parent))
    # Боковые стенки багажника строго до задней стенки (Y = -2.115) и вровень с металлическим фланцем водостока!
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Trunk_SideCarpet_{tag}", size=(0.026, 0.69, 0.405),
                             location=(side * 0.522, -1.785, 0.665), bevel=0.008,
                             mat_name="trunk_carpet", col=col, parent=root_parent))
        objs.append(make_box(f"Trunk_SidePocket_Door_{tag}", size=(0.016, 0.26, 0.20),
                             location=(side * 0.506, -1.90, 0.640), bevel=0.005,
                             mat_name="interior_dash_top", col=col, parent=root_parent))
        objs.append(make_box(f"Trunk_WheelArch_InnerCover_{tag}", size=(0.11, 0.25, 0.22),
                             location=(side * 0.488, -1.55, 0.585), bevel=0.025,
                             mat_name="trunk_carpet", col=col, parent=root_parent))
    # Органайзер инструмента и домкрат лежат аккуратно на дне ниши ВНУТРИ обода запаски (Z=0.295 — не режут ступицу!)
    objs.append(make_cylinder("Trunk_ToolKit_FoamTray", radius=0.145, depth=0.055, segments=24,
                              axis="Z", location=(0.0, -1.78, 0.295), bevel=0.008,
                              mat_name="trim_black_matte", col=col, parent=root_parent))
    objs.append(make_box("Trunk_Scissor_Jack", size=(0.180, 0.058, 0.036),
                         location=(0.0, -1.78, 0.312), bevel=0.004,
                         mat_name="forged_steel", col=col, parent=root_parent))

    return objs


def build_interior_highline(root_parent):
    col = get_or_create_collection("09_Interior_Highline_Beige")
    _build_dashboard_and_console(col, root_parent)
    _, sw_piv = _build_steering_and_pedals(col, root_parent)
    _build_seats_highline_beige(col, root_parent)
    _build_carpet_headliner_pillars_trunk(col, root_parent)
    return sw_piv
