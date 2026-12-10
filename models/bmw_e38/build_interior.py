# -*- coding: utf-8 -*-
"""
Представительский салон флагмана BMW 7 Series E38 (1998 Facelift · 740i V8, LHD):
- Широкая благородная двухцветная торпедо E38 (антрацитовый верх + Sandbeige низ) со сплошной
  отделкой ПОЛИРОВАННЫМ КОРНЕМ ОРЕХА (Vavona / Nussbaum) по всей ширине торпедо и центральному тоннелю;
- Янтарно-оранжевая (#FF6A00) 4-шкальная приборка BMW (0..250 km/h, тахометр 7000 с экономайзером,
  строка БК '740i V8 · E38');
- 4-спицевый кожаный мультируль BMW E38 с кнопками аудио/круиза и 3D-эмблемой BMW по центру;
- Штатный бортовой монитор BMW 4:3 Navigation / Bordmonitor в ореховой рамке (как на фото 06!)
  + двойные центральные дефлекторы с температурным колёсиком + 2-зонный климат-контроль IHKA
  с янтарными экранами 21.5°C;
- Центральный подлокотник со встроенным фирменным автомобильным ТЕЛЕФОНОМ BMW GSM;
- 5 роскошных кожаных/велюровых комфортных мест (5 подголовников на хромированных штырях),
  глубокий багажник с фальшполом над запаской Style 32 и правой нишей АКБ BMW!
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
from build_body import build_bmw_roundel_3d


def _make_closed_sculpted_cushion(name, width, length, height, bolster_h, bolster_w,
                                  pleats=4, location=(0, 0, 0), rotation=(0, 0, 0),
                                  mat_outer="beige_leather", mat_center="beige_velour",
                                  col=None, parent=None, is_backrest=False):
    """Единая анатомическая комфортная подушка/спинка BMW E38 (2 материала в одном Subsurf-меше)."""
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


def _build_dashboard_and_console_e38(col, root_parent):
    """
    Широкая благородная торпедо BMW E38 (1-в-1 с фото 06_BMW_750iL_Individual!):
    - Непрерывная широкая планка полированного корня ореха Vavona во всю ширину торпедо;
    - Янтарно-оранжевая (#FF6A00) 4-шкальная приборка BMW с хромированными ободками;
    - Двойные верхние дефлекторы с колёсиками + встроенный 4:3 BMW Bordmonitor + 2-зонный климат IHKA;
    - Ореховая накладка 6-МКПП Getrag 420G + кожаный чехол + подлокотник с ТЕЛЕФОНОМ BMW GSM!
    """
    objs = []

    # 1. ЕДИНОЕ СКУЛЬПТУРНОЕ ДВУХЦВЕТНОЕ ТОРПЕДО BMW E38 (ширина ±0.772 м)
    u_vals = [-1.0, -0.992, -0.975, -0.94] + [-0.88 + 1.76 * k / 23.0 for k in range(24)] + [0.94, 0.975, 0.992, 1.0]
    nx = len(u_vals)
    prof_base = [
        (0.842, 0.882),  # 0: край у лобового
        (0.800, 0.896),  # 1: верхняя полка
        (0.675, 0.888),  # 2: изгиб к козырьку приборки
        (0.548, 0.858),  # 3: передний край верха
        (0.522, 0.802),  # 4: зона дефлекторов / приборки
        (0.524, 0.748),  # 5: над линией раздела (антрацит)
        (0.526, 0.738),  # 6: чёткая линия раздела цветов (под широкой планкой ореха!)
        (0.530, 0.726),  # 7: под линией раздела (Sandbeige)
        (0.556, 0.562),  # 8: низ бардачка / колени водителя
        (0.715, 0.514),  # 9: нижняя полка
        (0.842, 0.555),  # 10: примыкание к моторному щиту
    ]
    bm_d = bmesh.new()
    rings = []
    for u in u_vals:
        x = u * 0.772
        y_arch = -0.022 * (u * u)
        hood_env = 0.0
        if -0.58 < x < -0.18:
            hood_env = math.sin(((x + 0.58) / 0.40) * math.pi) ** 0.72

        ring = []
        for ip, (py, pz) in enumerate(prof_base):
            yy = py + y_arch
            zz = pz
            if ip in (2, 3):
                zz += 0.076 * hood_env
                if ip == 3:
                    yy -= 0.036 * hood_env
            elif ip == 4:
                yy += 0.095 * hood_env
                zz += 0.015 * hood_env
            ring.append(bm_d.verts.new((x, yy, zz)))
        rings.append(ring)

    n_p = len(prof_base)
    for ix in range(nx - 1):
        for ip in range(n_p):
            ip2 = (ip + 1) % n_p
            f = bm_d.faces.new((rings[ix][ip], rings[ix + 1][ip], rings[ix + 1][ip2], rings[ix][ip2]))
            f.material_index = 1 if (6 <= ip <= 9) else 0

    for end_idx, rev in [(0, True), (nx - 1, False)]:
        x_end = u_vals[end_idx] * 0.772
        c_top = bm_d.verts.new((x_end, 0.740, 0.812))
        c_bot = bm_d.verts.new((x_end, 0.740, 0.648))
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
    dash_o.data.materials.append(get_material("beige_plastic"))
    col.objects.link(dash_o)
    dash_o.parent = root_parent
    add_subsurf(dash_o, levels=1, render_levels=1)
    objs.append(dash_o)

    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Interior_Dash_FuseCover_{tag}", size=(0.012, 0.19, 0.14),
                             location=(side * 0.768, 0.700, 0.718), bevel=0.006,
                             mat_name="interior_dash_top", col=col, parent=root_parent))

    # СПЛОШНЫЕ ПОЛИРОВАННЫЕ ДЕРЕВЯННЫЕ ПЛАНКИ КОРНЯ ОРЕХА VAVONA ВО ВСЮ ШИРИНУ ТОРПЕДО E38!
    for (x0, x1, wtag) in [(0.165, 0.745, "Pass"), (-0.745, -0.575, "Driver")]:
        g_wtr = []
        for dz, dy in [(-0.022, 0.002), (-0.022, -0.014), (0.022, -0.014), (0.022, 0.002)]:
            row = []
            for ix in range(12):
                xx = x0 + (x1 - x0) * ix / 11.0
                u_x = xx / 0.772
                yy = 0.526 - 0.022 * (u_x * u_x) + dy
                row.append(Vector((xx, yy, 0.738 + dz)))
            g_wtr.append(row)
        w_o = create_mesh_object(f"Interior_Dash_WoodTrim_{wtag}", build_grid_bmesh(g_wtr, closed_u=True),
                                 mat_name="wood_vavona", col=col, parent=root_parent,
                                 smooth=True, edge_split_deg=42.0)
        assign_planar_uv(w_o.data, axis="Y")
        objs.append(w_o)

    objs.append(make_box("Interior_Glovebox_Handle", size=(0.092, 0.016, 0.022),
                         location=(0.34, 0.524, 0.686), bevel=0.005,
                         mat_name="chrome", col=col, parent=root_parent))
    objs.append(make_cylinder("Interior_Headlight_SwitchDial", radius=0.024, depth=0.018, segments=22,
                              axis="Y", location=(-0.655, 0.518, 0.684), bevel=0.003,
                              mat_name="trim_black_matte", col=col, parent=root_parent))

    # 2. 4-ШКАЛЬНАЯ ЯНТАРНО-ОРАНЖЕВАЯ (#FF6A00) ПРИБОРКА BMW E38 В ГЛУБОКОМ КОЗЫРЬКЕ!
    g_bin = []
    for dy_b in [-0.042, 0.024]:
        row_b = [Vector((-0.380 - 0.160 * math.cos(math.pi * k / 16.0), 0.562 + dy_b,
                         0.788 + 0.102 * math.sin(math.pi * k / 16.0))) for k in range(17)]
        g_bin.append(row_b)
    objs.append(create_mesh_object("Interior_Cluster_ArchTunnel", build_grid_bmesh(g_bin),
                                   mat_name="interior_dash_top", col=col, parent=root_parent, smooth=True))

    cl_face = make_box("Interior_InstrumentCluster_Dials", size=(0.295, 0.008, 0.102),
                       location=(-0.380, 0.570, 0.834), rotation=(-0.18, 0.0, 0.0), bevel=0.018,
                       mat_name="gauge_cluster", col=col, parent=root_parent)
    assign_planar_uv(cl_face.data, axis="Y", flip_x=False, flip_y=False)
    objs.append(cl_face)
    # 4 хромовых ободка шкал BMW E38 (топливо, спидометр 0..250, тахометр с экономайзером, температура ОЖ)
    for (dx_g, dz_g, r_g, gtag) in [
        (-0.108, -0.004, 0.024, "Fuel"),
        (-0.046,  0.004, 0.036, "Speedo"),
        ( 0.046,  0.004, 0.036, "Tach"),
        ( 0.108, -0.004, 0.024, "Temp"),
    ]:
        objs.append(make_hollow_cylinder(f"Cluster_ChromeRing_{gtag}", r_outer=r_g, r_inner=r_g - 0.0028,
                                         depth=0.012, segments=28, axis="Y",
                                         location=(-0.380 + dx_g, 0.560, 0.834 + dz_g),
                                         rotation=(-0.18, 0.0, 0.0), mat_name="chrome",
                                         col=col, parent=root_parent))

    # 3. ДВОЙНЫЕ ЦЕНТРАЛЬНЫЕ ДЕФЛЕКТОРЫ С КОЛЁСИКАМИ (1-в-1 с фото 06!) + СКУЛЬПТУРНЫЙ ЦЕНТРАЛЬНЫЙ ТОННЕЛЬ!
    for (xv, wv, vtag) in [(0.0, 0.285, "Center"), (-0.675, 0.095, "Left"), (0.675, 0.095, "Right")]:
        u_v = xv / 0.772
        yv_off = 0.522 - 0.022 * (u_v * u_v)
        objs.append(make_box(f"Interior_AirVent_Frame_{vtag}", size=(wv, 0.028, 0.064),
                             location=(xv, yv_off, 0.816), bevel=0.006,
                             mat_name="trim_black_matte", col=col, parent=root_parent))
        for islat in range(4):
            objs.append(make_box(f"Interior_AirVent_Slat_{vtag}_{islat}", size=(wv - 0.022, 0.016, 0.004),
                                 location=(xv, yv_off - 0.014, 0.797 + islat * 0.013),
                                 mat_name="interior_dash_top", col=col, parent=root_parent))
    # Центральное температурное колёсико дефлектора BMW (с синей и красной точкой!)
    objs.append(make_cylinder("Interior_CenterVent_TempWheel", radius=0.016, depth=0.012, segments=18,
                              axis="X", location=(0.0, 0.506, 0.816),
                              mat_name="trim_black_matte", col=col, parent=root_parent))

    # Единый П-образный центральный тоннель BMW E38 (широкий, плавный, от торпедо до задних пассажиров!)
    g_con = []
    con_stations = [
        ( 0.755, 0.165, 0.162, 0.755),
        ( 0.585, 0.168, 0.164, 0.768),
        ( 0.542, 0.165, 0.158, 0.506),
        ( 0.445, 0.154, 0.144, 0.492),
        ( 0.285, 0.136, 0.128, 0.492),
        ( 0.020, 0.128, 0.120, 0.492),
        (-0.260, 0.128, 0.120, 0.532),
        (-0.520, 0.124, 0.114, 0.568),
    ]
    for (yy, hwb, hwt, zt) in con_stations:
        zb = BS.eval_floorpan_z(hwb, yy) + 0.038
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
                                   mat_name="beige_plastic", col=col, parent=root_parent,
                                   smooth=True, edge_split_deg=42.0))

    # ГЛАВНАЯ ОРЕХОВАЯ НАКЛАДКА ЦЕНТРАЛЬНОЙ КОНСОЛИ VAVONA (обрамляет 4:3 Bordmonitor и IHKA, как на фото 06!)
    c_wood = make_box("Interior_CenterStack_WoodBezel", size=(0.305, 0.036, 0.296),
                      location=(0.0, 0.534, 0.632), rotation=(-0.14, 0.0, 0.0), bevel=0.010,
                      mat_name="wood_vavona", col=col, parent=root_parent)
    assign_planar_uv(c_wood.data, axis="Y")
    objs.append(c_wood)

    # Встроенный бортовой монитор BMW 4:3 Navigation / Bordmonitor (широкий блок 255x118 мм, 1-в-1 с фото 06!)
    bm_unit = make_box("Interior_BMW_Bordmonitor_4x3", size=(0.256, 0.016, 0.118),
                       location=(0.0, 0.506, 0.692), rotation=(-0.14, 0.0, 0.0), bevel=0.003,
                       mat_name="bordmonitor_screen", col=col, parent=root_parent)
    assign_planar_uv(bm_unit.data, axis="Y", flip_x=False, flip_y=False)
    objs.append(bm_unit)
    # 2 объёмных поворотных энкодера Bordmonitor (громкость слева от кассетника + выбор справа!)
    for x_kn, ktag in [(0.022, "Vol"), (0.116, "Select")]:
        objs.append(make_cylinder(f"Interior_Bordmonitor_Knob_{ktag}", radius=0.011, depth=0.016,
                                  segments=18, axis="Y", location=(x_kn, 0.494, 0.652),
                                  rotation=(-0.14, 0.0, 0.0), bevel=0.002,
                                  mat_name="trim_black_matte", col=col, parent=root_parent))

    # 2-зонный климат-контроль BMW IHKA (с янтарными экранами 21.5°C | 21.5°C!) прямо под Bordmonitor!
    ihka = make_box("Interior_BMW_IHKA_Climate", size=(0.246, 0.016, 0.082),
                    location=(0.0, 0.498, 0.576), rotation=(-0.14, 0.0, 0.0), bevel=0.003,
                    mat_name="ihka_climate", col=col, parent=root_parent)
    assign_planar_uv(ihka.data, axis="Y", flip_x=False, flip_y=False)
    objs.append(ihka)

    # 4. ДЕРЕВЯННАЯ НАКЛАДКА КПП VAVONA + 6-МКПП GETRAG 420G + РУЧНИК + ПОДЛОКОТНИК С ТЕЛЕФОНОМ BMW GSM!
    sh_wood = make_box("Interior_Shifter_WoodSurround", size=(0.236, 0.39, 0.016),
                       location=(0.0, 0.29, 0.496), bevel=0.006,
                       mat_name="wood_vavona", col=col, parent=root_parent)
    assign_planar_uv(sh_wood.data, axis="Z")
    objs.append(sh_wood)
    objs.append(make_box("Interior_Hazard_LockSwitch", size=(0.042, 0.028, 0.012),
                         location=(0.0, 0.135, 0.506), bevel=0.003,
                         mat_name="badge_red", col=col, parent=root_parent))
    objs.append(make_hollow_cylinder("Interior_Shifter_ChromeRing", r_outer=0.068, r_inner=0.058,
                                     depth=0.010, segments=28, axis="Z", location=(0.0, 0.275, 0.504),
                                     mat_name="chrome", col=col, parent=root_parent))
    # Скульптурный 5-складочный кожаный чехол 6-МКПП Getrag 420G + деревянно-кожаная рукоятка BMW!
    bm_bt = bmesh.new()
    n_ang_b, n_z_b = 24, 18
    rings_b = []
    for iz in range(n_z_b):
        t = iz / (n_z_b - 1)
        z = 0.504 + t * 0.125
        r_base = 0.058 * (1.0 - t) + 0.016 * t
        fold = 0.0055 * math.sin(t * 4.5 * 2.0 * math.pi) * (1.0 - 0.5 * t)
        rings_b.append([bm_bt.verts.new(((r_base + fold * (0.85 + 0.25 * math.cos(2 * math.pi * k / n_ang_b * 3 + t * 4))) * math.cos(2 * math.pi * k / n_ang_b),
                                         0.275 + (r_base + fold * (0.85 + 0.25 * math.cos(2 * math.pi * k / n_ang_b * 3 + t * 4))) * math.sin(2 * math.pi * k / n_ang_b), z))
                        for k in range(n_ang_b)])
    for iz in range(n_z_b - 1):
        for k in range(n_ang_b):
            k2 = (k + 1) % n_ang_b
            bm_bt.faces.new((rings_b[iz][k], rings_b[iz][k2], rings_b[iz + 1][k2], rings_b[iz + 1][k]))
    objs.append(create_mesh_object("Interior_Shifter_LeatherBoot", bm_bt, mat_name="black_leather",
                                   col=col, parent=root_parent, smooth=True))

    bm_kn = bmesh.new()
    bmesh.ops.create_uvsphere(bm_kn, u_segments=24, v_segments=16, radius=0.025)
    bmesh.ops.scale(bm_kn, vec=(0.94, 0.98, 1.32), verts=bm_kn.verts)
    objs.append(create_mesh_object("Interior_Shifter_Knob_Getrag6Spd", bm_kn, mat_name="wood_vavona",
                                   col=col, parent=root_parent, smooth=True, location=(0.0, 0.275, 0.644)))
    objs.append(make_cylinder("Interior_Shifter_ChromeCap", radius=0.016, depth=0.005, segments=20,
                              axis="Z", location=(0.0, 0.275, 0.678),
                              mat_name="chrome", col=col, parent=root_parent))

    # Ручник + широкий кожаный подлокотник E38 + ФИРМЕННЫЙ АВТОМОБИЛЬНЫЙ ТЕЛЕФОН BMW GSM В ПОДЛОКОТНИКЕ!
    hb = make_box("Interior_Handbrake_Lever", size=(0.028, 0.240, 0.030),
                  location=(-0.068, 0.030, 0.516), rotation=(0.14, 0.0, 0.0), bevel=0.010, bevel_segs=3,
                  mat_name="black_leather", col=col, parent=root_parent)
    add_subsurf(hb, 1, 1)
    objs.append(hb)
    objs.append(make_cylinder("Interior_Handbrake_ChromeButton", radius=0.0085, depth=0.016, segments=14,
                              axis="Y", location=(-0.068, 0.152, 0.534),
                              mat_name="chrome", col=col, parent=root_parent))

    arm_b = make_box("Interior_CenterArmrest_Base", size=(0.205, 0.39, 0.160),
                     location=(0.0, -0.28, 0.560), bevel=0.024, bevel_segs=3,
                     mat_name="beige_plastic", col=col, parent=root_parent)
    add_subsurf(arm_b, 1, 1)
    objs.append(arm_b)
    arm_l = make_box("Interior_CenterArmrest_LeatherLid", size=(0.215, 0.405, 0.052),
                     location=(0.0, -0.26, 0.658), bevel=0.020, bevel_segs=3,
                     mat_name="beige_leather", col=col, parent=root_parent)
    add_subsurf(arm_l, 1, 2)
    objs.append(arm_l)

    # Легендарный телефон BMW GSM в выдвижном ложементе центральной части подлокотника E38!
    objs.append(make_box("Interior_BMW_Phone_Cradle", size=(0.088, 0.205, 0.024),
                         location=(0.0, -0.22, 0.684), bevel=0.006,
                         mat_name="trim_black_matte", col=col, parent=root_parent))
    objs.append(make_box("Interior_BMW_Phone_Handset", size=(0.056, 0.178, 0.022),
                         location=(0.0, -0.215, 0.698), bevel=0.007,
                         mat_name="interior_dash_top", col=col, parent=root_parent))
    objs.append(make_box("Interior_BMW_Phone_AmberLCD", size=(0.034, 0.028, 0.004),
                         location=(0.0, -0.172, 0.709), bevel=0.001,
                         mat_name="amber_led", col=col, parent=root_parent))
    objs.append(make_box("Interior_BMW_Phone_Keypad", size=(0.036, 0.068, 0.004),
                         location=(0.0, -0.232, 0.709), bevel=0.001,
                         mat_name="trim_black_matte", col=col, parent=root_parent))

    # Задние дефлекторы обдува и прикуриватель для VIP-пассажиров E38
    objs.append(make_box("Interior_RearCenter_AirVents", size=(0.145, 0.022, 0.072),
                         location=(0.0, -0.495, 0.548), bevel=0.005,
                         mat_name="trim_black_matte", col=col, parent=root_parent))

    return objs


def _build_steering_and_pedals_e38(col, root_parent):
    """4-спицевый кожаный мультируль BMW E38 с кнопками аудио/круиза, круглой 3D-эмблемой BMW и педалями."""
    objs = []
    objs.append(make_cylinder("Interior_Steering_ColumnShroud", radius=0.046, depth=0.175, segments=22,
                              axis="Y", location=(-0.380, 0.495, 0.762), rotation=(-0.34, 0.0, 0.0),
                              bevel=0.008, mat_name="interior_dash_top", col=col, parent=root_parent))
    objs.append(make_cylinder("Interior_Steering_UpperShaft", radius=0.015, depth=0.115, segments=16,
                              axis="Y", location=(-0.380, 0.448, 0.778), rotation=(-0.36, 0.0, 0.0),
                              mat_name="forged_steel", col=col, parent=root_parent))
    for side_s, stag in [(-1, "TurnBC"), (1, "Wiper")]:
        objs.append(make_box(f"Interior_Stalk_{stag}", size=(0.112, 0.015, 0.017),
                             location=(-0.380 + side_s * 0.094, 0.452, 0.788),
                             rotation=(0.0, -side_s * 0.12, 0.0), bevel=0.005,
                             mat_name="trim_black_matte", col=col, parent=root_parent))

    # Пивот 4-спицевого мультируля BMW E38 (вращается 15:1 с steer_angle_deg!)
    sw_piv = make_empty("SteeringWheel_Pivot", location=(-0.380, 0.378, 0.802),
                        rotation=(-0.36, 0.0, 0.0), col=col, parent=root_parent, size=0.10)
    r_wheel = 0.190
    rim_pts = [Vector((r_wheel * math.cos(2.0 * math.pi * k / 36.0), 0.0, r_wheel * math.sin(2.0 * math.pi * k / 36.0)))
               for k in range(36)]
    objs.append(make_tube_along_points("SteeringWheel_Rim_Leather", rim_pts, radius=0.0185,
                                       segments=14, samples=48, closed=True,
                                       mat_name="black_leather", col=col, parent=sw_piv))

    # КЛАССИЧЕСКИЕ 4 СПИЦЫ МУЛЬТИРУЛЯ BMW E38 (верхняя-левая, верхняя-правая с кнопками + две нижние спицы!)
    spokes_4 = [
        ((-0.178, 0.0,  0.004), "UpperL"),
        (( 0.178, 0.0,  0.004), "UpperR"),
        ((-0.108, 0.0, -0.148), "LowerL"),
        (( 0.108, 0.0, -0.148), "LowerR"),
    ]
    for (p_end, sp_tag) in spokes_4:
        objs.append(make_tube_along_points(f"SteeringWheel_Spoke_{sp_tag}",
                                           [(0.0, 0.012, -0.006),
                                            (p_end[0] * 0.55, 0.005, p_end[2] * 0.55),
                                            p_end],
                                           radius=0.022 if "Upper" in sp_tag else 0.018,
                                           segments=12, samples=10, mat_name="interior_dash_top",
                                           col=col, parent=sw_piv))

    # Блоки кнопок мультируля (MFL) на левой (Аудио/Телефон) и правой (Круиз-контроль) спицах!
    for side_b, btag in [(-1, "AudioPhone_L"), (1, "Cruise_R")]:
        objs.append(make_box(f"SteeringWheel_MFL_Pod_{btag}", size=(0.048, 0.018, 0.042),
                             location=(side_b * 0.128, -0.010, 0.006), bevel=0.005,
                             mat_name="trim_black_matte", col=col, parent=sw_piv))
        objs.append(make_box(f"SteeringWheel_MFL_AmberAccent_{btag}", size=(0.032, 0.004, 0.005),
                             location=(side_b * 0.128, -0.020, 0.006),
                             mat_name="amber_led", col=col, parent=sw_piv))

    # Скульптурная подушка безопасности 4-спицевого руля BMW E38 + 3D-эмблема BMW по центру!
    bm_ab = bmesh.new()
    bmesh.ops.create_uvsphere(bm_ab, u_segments=28, v_segments=16, radius=1.0)
    for v in bm_ab.verts:
        vx, vy, vz = v.co.x, v.co.y, v.co.z
        t_z = (vz + 1.0) * 0.5
        vx *= (0.072 + 0.022 * t_z)
        vz = vz * 0.072 - 0.006
        vy = vy * 0.026 + 0.006
        if vy < -0.016:
            vy = -0.016 - 0.005 * (1.0 - min(1.0, (vx / 0.082) ** 2 + (vz / 0.070) ** 2))
        v.co = Vector((vx, vy, vz))
    objs.append(create_mesh_object("SteeringWheel_AirbagPad", bm_ab, mat_name="interior_dash_top",
                                   col=col, parent=sw_piv, smooth=True))

    _, sw_r_objs = build_bmw_roundel_3d(
        "SteeringWheel_BMW_Roundel", radius=0.024, thickness=0.006, axis="Y",
        location=(0.0, -0.022, 0.000), rotation=(0.0, 0.0, 0.0),
        col=col, parent=sw_piv, flip_uv_x=False, flip_uv_y=False
    )
    objs.extend(sw_r_objs)

    # Педальный узел BMW (с напольной педалью газа BMW — фирменная особенность!)
    objs.append(make_box("Interior_DeadPedal_Footrest", size=(0.072, 0.016, 0.180),
                         location=(-0.635, 0.835, 0.365), rotation=(0.68, 0.0, 0.0), bevel=0.004,
                         mat_name="trim_black_matte", col=col, parent=root_parent))
    for (xp, wp, hp, ptag) in [(-0.495, 0.056, 0.072, "Clutch"), (-0.390, 0.062, 0.072, "Brake")]:
        objs.append(make_box(f"Pedal_{ptag}_Arm", size=(0.014, 0.020, 0.220),
                             location=(xp, 0.810, 0.482), rotation=(-0.22, 0.0, 0.0), bevel=0.003,
                             mat_name="forged_steel", col=col, parent=root_parent))
        objs.append(make_box(f"Pedal_{ptag}_Pad", size=(wp, 0.016, hp),
                             location=(xp, 0.788, 0.382), rotation=(0.45, 0.0, 0.0), bevel=0.004,
                             mat_name="rubber_black", col=col, parent=root_parent))
    # Напольная длинная педаль акселератора BMW!
    objs.append(make_box("Pedal_Accelerator_FloorMounted", size=(0.046, 0.020, 0.215),
                         location=(-0.275, 0.790, 0.365), rotation=(0.55, 0.0, 0.0), bevel=0.005,
                         mat_name="rubber_black", col=col, parent=root_parent))

    return objs, sw_piv


def _build_seats_executive_e38(col, root_parent):
    """5 роскошных комфортных кресел BMW E38 (5 подголовников на хромированных штырях, широкая задняя база!)."""
    objs = []

    # 1. Передние комфортные кресла BMW E38 (водитель L и пассажир R)
    for side, tag in [(-1, "Driver_L"), (1, "Pass_R")]:
        sx = side * 0.385
        sy = -0.145
        for dx_r in [-0.20, 0.20]:
            objs.append(make_box(f"Seat_{tag}_Rail_{'In' if dx_r*side<0 else 'Out'}",
                                 size=(0.032, 0.45, 0.038), location=(sx + dx_r, sy + 0.02, 0.256),
                                 mat_name="chassis_black", col=col, parent=root_parent))
        base_t = make_box(f"Seat_{tag}_BaseTrim_Beige", size=(0.53, 0.47, 0.092),
                          location=(sx, sy + 0.04, 0.330), bevel=0.022, bevel_segs=3,
                          mat_name="beige_plastic", col=col, parent=root_parent)
        add_subsurf(base_t, 1, 1)
        objs.append(base_t)
        # Блок электрорегулировки комфортных сидений BMW E38 сбоку основания!
        objs.append(make_box(f"Seat_{tag}_ElectricControlPod", size=(0.024, 0.165, 0.038),
                             location=(sx + side * 0.265, sy + 0.06, 0.345), bevel=0.006,
                             mat_name="interior_dash_top", col=col, parent=root_parent))

        objs.append(_make_closed_sculpted_cushion(
            f"Seat_{tag}_Cushion_Sculpted",
            width=0.545, length=0.510, height=0.110, bolster_h=0.056, bolster_w=0.33,
            pleats=5, location=(sx, sy + 0.04, 0.412), rotation=(0.10, 0.0, 0.0),
            col=col, parent=root_parent, is_backrest=False
        ))
        for dx_h in [-0.230, 0.230]:
            objs.append(make_box(f"Seat_{tag}_ReclineHinge_{'L' if dx_h<0 else 'R'}", size=(0.028, 0.115, 0.135),
                                 location=(sx + dx_h, sy - 0.175, 0.422), bevel=0.005,
                                 mat_name="beige_plastic", col=col, parent=root_parent))
        objs.append(_make_closed_sculpted_cushion(
            f"Seat_{tag}_Backrest_Sculpted",
            width=0.535, length=0.640, height=0.122, bolster_h=0.066, bolster_w=0.33,
            pleats=5, location=(sx, sy - 0.220, 0.722), rotation=(-math.pi / 2.0 + 0.22, 0.0, 0.0),
            col=col, parent=root_parent, is_backrest=True
        ))
        # Подголовник BMW на 2 хромированных штырях
        for dx_h in [-0.072, 0.072]:
            objs.append(make_cylinder(f"Seat_{tag}_HeadrestGuide_{'L' if dx_h<0 else 'R'}",
                                      radius=0.013, depth=0.028, segments=14, axis="Z",
                                      location=(sx + dx_h, sy - 0.290, 1.024), rotation=(0.22, 0.0, 0.0),
                                      mat_name="beige_plastic", col=col, parent=root_parent))
            objs.append(make_cylinder(f"Seat_{tag}_HeadrestPost_{'L' if dx_h<0 else 'R'}",
                                      radius=0.0058, depth=0.175, segments=14, axis="Z",
                                      location=(sx + dx_h, sy - 0.302, 1.068), rotation=(0.22, 0.0, 0.0),
                                      mat_name="chrome", col=col, parent=root_parent))
        objs.append(_make_closed_sculpted_cushion(
            f"Seat_{tag}_Headrest_Sculpted",
            width=0.220, length=0.142, height=0.092, bolster_h=0.012, bolster_w=0.25,
            pleats=0, location=(sx, sy - 0.314, 1.132), rotation=(-math.pi / 2.0 + 0.16, 0.0, 0.0),
            mat_outer="beige_leather", mat_center="beige_leather",
            col=col, parent=root_parent, is_backrest=True
        ))
        objs.append(make_box(f"Seat_{tag}_BeltBuckle", size=(0.026, 0.052, 0.065),
                             location=(sx - side * 0.245, sy - 0.09, 0.445), rotation=(0.28, 0.0, 0.0),
                             bevel=0.005, mat_name="trim_black_matte", col=col, parent=root_parent))
        objs.append(make_box(f"Seat_{tag}_BeltBuckle_RedBtn", size=(0.020, 0.020, 0.016),
                             location=(sx - side * 0.245, sy - 0.078, 0.476),
                             mat_name="badge_red", col=col, parent=root_parent))

    # 2. Широкий представительский задний диван BMW E38 (просторная база 2.930 м -> Y = -1.12!)
    yr_s = -1.12
    rb_obj = _make_closed_sculpted_cushion(
        "RearSeat_BenchCushion_Sculpted",
        width=1.30, length=0.50, height=0.144, bolster_h=0.032, bolster_w=0.22,
        pleats=4, location=(0.0, yr_s + 0.06, 0.492), rotation=(0.10, 0.0, 0.0),
        col=col, parent=root_parent, is_backrest=False
    )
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

    objs.append(_make_closed_sculpted_cushion(
        "RearSeat_Backrest_Sculpted",
        width=1.28, length=0.53, height=0.128, bolster_h=0.038, bolster_w=0.22,
        pleats=4, location=(0.0, yr_s - 0.245, 0.778), rotation=(-math.pi / 2.0 + 0.25, 0.0, 0.0),
        col=col, parent=root_parent, is_backrest=True
    ))
    objs.append(_make_closed_sculpted_cushion(
        "RearSeat_CenterArmrest_Folded",
        width=0.25, length=0.35, height=0.056, bolster_h=0.008, bolster_w=0.20,
        pleats=0, location=(0.0, yr_s - 0.150, 0.745), rotation=(-math.pi / 2.0 + 0.25, 0.0, 0.0),
        mat_outer="beige_leather", mat_center="beige_leather",
        col=col, parent=root_parent, is_backrest=True
    ))
    # 3 задних подголовника на хромированных штырях (итого ровно 5 подголовников!)
    for xh, htag in [(-0.40, "L"), (0.0, "C"), (0.40, "R")]:
        for dx_p, pside in [(-0.060, "L"), (0.060, "R")]:
            objs.append(make_cylinder(f"RearSeat_HeadrestGuide_{htag}_{pside}", radius=0.011, depth=0.024,
                                      segments=14, axis="Z", location=(xh + dx_p, yr_s - 0.308, 1.024),
                                      rotation=(0.25, 0.0, 0.0), mat_name="beige_plastic",
                                      col=col, parent=root_parent))
            objs.append(make_cylinder(f"RearSeat_HeadrestPost_{htag}_{pside}", radius=0.0052, depth=0.150,
                                      segments=12, axis="Z", location=(xh + dx_p, yr_s - 0.318, 1.052),
                                      rotation=(0.25, 0.0, 0.0), mat_name="chrome",
                                      col=col, parent=root_parent))
        objs.append(_make_closed_sculpted_cushion(
            f"RearSeat_Headrest_{htag}",
            width=0.205, length=0.122, height=0.080, bolster_h=0.008, bolster_w=0.25,
            pleats=0, location=(xh, yr_s - 0.328, 1.098), rotation=(-math.pi / 2.0 + 0.20, 0.0, 0.0),
            mat_outer="beige_leather", mat_center="beige_leather",
            col=col, parent=root_parent, is_backrest=True
        ))
    for side, tag in [(-1, "L"), (1, "R")]:
        sb_o = make_box(f"RearSeat_SideBolster_Fixed_{tag}", size=(0.082, 0.165, 0.31),
                        location=(side * 0.640, yr_s - 0.23, 0.762), rotation=(0.24, 0.0, 0.0),
                        bevel=0.022, bevel_segs=3, mat_name="beige_leather", col=col, parent=root_parent)
        add_subsurf(sb_o, 1, 1)
        objs.append(sb_o)

    # Задняя полка BMW E38 (под задним стеклом, с решётками сабвуферов DSP!)
    objs.append(make_box("Interior_RearParcelShelf_Beige", size=(1.22, 0.30, 0.024),
                         location=(0.0, -1.55, 0.916), bevel=0.008,
                         mat_name="beige_carpet", col=col, parent=root_parent))

    return objs


def _build_carpet_headliner_pillars_trunk_e38(col, root_parent):
    """Ковролин пола, 4 коврика, потолок, плафон, салонное зеркало, ремни и глубокий багажник E38!"""
    objs = []

    # 1. Единый ковролин пола салона строго по BS.eval_floorpan_z (+36 мм)
    x_cp_frac = [-1.0, -0.87, -0.63, -0.34, -0.25, -0.18, -0.10, 0.0, 0.10, 0.18, 0.25, 0.34, 0.63, 0.87, 1.0]
    g_carp = []
    for iy in range(30):
        y = -1.36 + (0.995 - (-1.36)) * iy / 29.0
        hw_c = 0.76 if y > -0.98 else (0.76 - 0.14 * min(1.0, (-0.98 - y) / 0.32))
        g_carp.append([Vector((uf * hw_c, y, BS.eval_floorpan_z(uf * hw_c, y) + 0.036)) for uf in x_cp_frac])
    objs.append(create_mesh_object("Interior_Floor_Carpet_Sculpted", build_grid_bmesh(g_carp),
                                   mat_name="beige_carpet", col=col, parent=root_parent, smooth=True))

    for (mx, my, ln, mtag) in [(-0.46, 0.38, 0.46, "FL"), (0.46, 0.38, 0.46, "FR"),
                               (-0.46, -0.54, 0.42, "RL"), (0.46, -0.54, 0.42, "RR")]:
        z_mat = BS.eval_floorpan_z(mx, my) + 0.039
        objs.append(make_box(f"Interior_FloorMat_Beige_{mtag}", size=(0.43, ln, 0.008),
                             location=(mx, my, z_mat), bevel=0.018, bevel_segs=3,
                             mat_name="beige_velour", col=col, parent=root_parent))
        if mtag == "FL":
            objs.append(make_box("Interior_FloorMat_HeelPad_FL", size=(0.20, 0.14, 0.004),
                                 location=(mx + 0.04, my + 0.10, z_mat + 0.005), bevel=0.006,
                                 mat_name="beige_carpet", col=col, parent=root_parent))

    # 2. Светлый потолок салона вокруг выреза люка (X in [-0.36, 0.36], Y in [-0.36, +0.02])
    for (y0, y1, x0, x1, htag) in [
        ( 0.02,  0.14, -0.60,  0.60, "Front"),
        (-0.95, -0.36, -0.61,  0.61, "Rear"),
        (-0.36,  0.02, -0.60, -0.36, "SideL"),
        (-0.36,  0.02,  0.36,  0.60, "SideR"),
    ]:
        g_hl = [[Vector((x0 + (x1 - x0) * ix / 7.0, y0 + (y1 - y0) * iy / 5.0,
                         BS.eval_roof_z(x0 + (x1 - x0) * ix / 7.0, y0 + (y1 - y0) * iy / 5.0) - 0.028))
                 for ix in range(8)] for iy in range(6)]
        objs.append(create_mesh_object(f"Interior_Headliner_{htag}", build_grid_bmesh(g_hl),
                                       mat_name="beige_headliner", col=col, parent=root_parent, smooth=True))

    objs.append(make_box("Interior_DomeLight_Console", size=(0.175, 0.110, 0.022),
                         location=(0.0, 0.085, 1.352), bevel=0.006,
                         mat_name="beige_plastic", col=col, parent=root_parent))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Interior_SunVisor_Mount_{tag}", size=(0.024, 0.032, 0.032),
                             location=(side * 0.44, 0.132, 1.356), bevel=0.004,
                             mat_name="beige_plastic", col=col, parent=root_parent))
        objs.append(make_box(f"Interior_SunVisor_{tag}", size=(0.35, 0.120, 0.015),
                             location=(side * 0.31, 0.146, 1.346), rotation=(-0.08, 0.0, 0.0), bevel=0.007,
                             mat_name="beige_headliner", col=col, parent=root_parent))
        objs.append(make_box(f"Interior_Seatbelt_Strap_{tag}", size=(0.006, 0.044, 0.84),
                             location=(side * 0.670, S.Y_B_PILLAR - 0.014, 0.785),
                             rotation=(0.0, -side * 0.18, 0.0), mat_name="seatbelt_beige",
                             col=col, parent=root_parent))
        objs.append(make_box(f"Interior_BPillar_Trim_Beige_{tag}", size=(0.026, 0.072, 0.88),
                             location=(side * 0.678, S.Y_B_PILLAR, 0.816),
                             rotation=(0.0, -side * 0.18, 0.0), bevel=0.008,
                             mat_name="beige_plastic", col=col, parent=root_parent))

    objs.append(make_tube_along_points("Interior_RearView_MirrorStalk",
                                       [(0.0, 0.125, 1.356), (0.0, 0.225, 1.320), (0.0, 0.295, 1.258)],
                                       radius=0.007, segments=10, samples=10, mat_name="trim_black_matte",
                                       col=col, parent=root_parent))
    objs.append(make_box("Interior_RearView_Mirror", size=(0.228, 0.032, 0.056),
                         location=(0.0, 0.295, 1.238), bevel=0.012,
                         mat_name="trim_black_matte", col=col, parent=root_parent))
    objs.append(make_box("Interior_RearView_MirrorGlass", size=(0.212, 0.004, 0.046),
                         location=(0.0, 0.278, 1.238), mat_name="mirror_chrome",
                         col=col, parent=root_parent))

    # 3. ГЛУБОКИЙ БАГАЖНИК BMW E38 (Y = -1.60 .. -2.44) с фальшполом над запаской Style 32 и правой нишей АКБ!
    # Полуоткрытый / съёмный коврик багажника с аккуратной ручкой (можно скрыть чтобы увидеть 16" Style 32!)
    objs.append(make_box("Trunk_Liftable_FloorCarpet", size=(1.14, 0.80, 0.018),
                         location=(0.0, -2.04, 0.512), bevel=0.006,
                         mat_name="trunk_carpet", col=col, parent=root_parent))
    objs.append(make_box("Trunk_Floor_LiftHandle", size=(0.092, 0.034, 0.008),
                         location=(0.0, -2.36, 0.524), bevel=0.002,
                         mat_name="trim_black_matte", col=col, parent=root_parent))
    for tx_l in [-0.48, 0.48]:
        for ty_l in [-1.72, -2.32]:
            objs.append(make_box(f"Trunk_TieDownLoop_{int(tx_l*10)}_{int(ty_l*10)}", size=(0.032, 0.024, 0.010),
                                 location=(tx_l, ty_l, 0.524), bevel=0.002,
                                 mat_name="chrome", col=col, parent=root_parent))
    objs.append(make_box("Trunk_FrontBulkhead_Carpet", size=(1.14, 0.026, 0.42),
                         location=(0.0, -1.615, 0.705), bevel=0.008,
                         mat_name="trunk_carpet", col=col, parent=root_parent))
    objs.append(make_box("Trunk_UpperDeck_Carpet", size=(1.12, 0.24, 0.016),
                         location=(0.0, -1.72, 0.902), bevel=0.004,
                         mat_name="trunk_carpet", col=col, parent=root_parent))
    objs.append(make_box("Trunk_RearWall_Carpet", size=(1.08, 0.022, 0.115),
                         location=(0.0, -2.418, 0.545), bevel=0.004,
                         mat_name="trunk_carpet", col=col, parent=root_parent))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Trunk_SideCarpet_{tag}", size=(0.026, 0.80, 0.405),
                             location=(side * 0.544, -2.02, 0.695), bevel=0.008,
                             mat_name="trunk_carpet", col=col, parent=root_parent))
        # Слева — CD-чейнджер и блок навигации MK2/MK3 BMW E38; справа — отсек АКБ 110 А·ч!
        objs.append(make_box(f"Trunk_SideCompartment_{tag}", size=(0.020, 0.28, 0.22),
                             location=(side * 0.526, -2.14, 0.665), bevel=0.005,
                             mat_name="interior_dash_top", col=col, parent=root_parent))
        objs.append(make_box(f"Trunk_WheelArch_InnerCover_{tag}", size=(0.11, 0.28, 0.23),
                             location=(side * 0.506, -1.74, 0.605), bevel=0.025,
                             mat_name="trunk_carpet", col=col, parent=root_parent))

    # Домкрат и органайзер внутри обода 16" запаски Style 32 (на дне ниши Z=0.295)
    objs.append(make_cylinder("Trunk_ToolKit_FoamTray", radius=0.145, depth=0.055, segments=24,
                              axis="Z", location=(0.0, -2.06, 0.298), bevel=0.008,
                              mat_name="trim_black_matte", col=col, parent=root_parent))
    objs.append(make_box("Trunk_Scissor_Jack", size=(0.180, 0.058, 0.036),
                         location=(0.0, -2.06, 0.315), bevel=0.004,
                         mat_name="forged_steel", col=col, parent=root_parent))

    return objs


def build_interior_executive(root_parent):
    col = get_or_create_collection("09_Interior_E38_Executive")
    _build_dashboard_and_console_e38(col, root_parent)
    _, sw_piv = _build_steering_and_pedals_e38(col, root_parent)
    _build_seats_executive_e38(col, root_parent)
    _build_carpet_headliner_pillars_trunk_e38(col, root_parent)
    return sw_piv
