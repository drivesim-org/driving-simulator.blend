# -*- coding: utf-8 -*-
"""
Обновлённый бизнес-салон флагманского Opel Omega B (1999 Facelift / B2 · 2.5 V6, LHD — строго по фото 01!):
- Широкая обновлённая торпедо Omega B2 (мягкий тёмный антрацит) с широкой центральной консолью,
  обрамлённой глянцевым тёмным деревом (wood_omega_walnut) и алюминиевыми акцентами;
- Янтарно-жёлтая (#FFAA22) 4-шкальная приборка Omega B2 (температура ОЖ, тахометр 0..7, спидометр 0..260 km/h
  'OMEGA 2.5 V6', топливо 75L) с хромированными ободками;
- Крупный центральный бортовой дисплей Opel CID/GID ('15:20 · 21.0°C · OMEGA B2 V6' + карта Рюссельсхайма)
  в верхней части торпедо сразу справа от приборки и слева от двойных дефлекторов (1-в-1 с фото 01!);
- 2-зонный цифровой климат-контроль Opel ECC ('21.5°C' | AUTO | ECO | '21.5°C') + система Opel NCDC 2013 /
  CCR 2006 с 3D-энкодерами и кнопкой аварийки в деревянной рамке центральной консоли (фото 01!);
- 4-спицевый мультируль Opel с деревянными вставками обода (фото 01!), кнопками управления с янтарной
  подсветкой и объёмной 3D-эмблемой Opel Blitz по центру;
- 5 просторных кресел бизнес-класса (5 подголовников на хромированных штырях, кожа + бизнес-велюр),
  глубокий багажник с полноразмерной 16" 5-лучевой запаской в нише пола!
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
from build_body import build_opel_blitz_3d


def _make_closed_sculpted_cushion(name, width, length, height, bolster_h, bolster_w,
                                  pleats=4, location=(0, 0, 0), rotation=(0, 0, 0),
                                  mat_outer="omega_leather_anthracite", mat_center="omega_velour_center",
                                  col=None, parent=None, is_backrest=False):
    """Единая анатомическая комфортная подушка/спинка бизнес-класса Omega B2 (2 материала в Subsurf-меше)."""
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


def _build_dashboard_and_console_omega_b2(col, root_parent):
    """
    ОБНОВЛЁННАЯ ТОРПЕДО И ЦЕНТРАЛЬНАЯ КОНСОЛЬ OPEL OMEGA B2 (1999 FACELIFT — 1-в-1 С ФОТО 01!):
    - Единый козырёк торпедо накрывает янтарно-жёлтую (#FFAA22) 4-шкальную приборку (0..260 km/h)
      и крупный центральный бортовой дисплей Opel CID/GID ('15:20 · 21.0°C · OMEGA B2 V6')
      сразу рядом с широкими сдвоенными центральными дефлекторами (фото 01!);
    - Широкая центральная консоль с обрамлением из полированного тёмного дерева (wood_omega_walnut):
      вверху 2-зонный цифровой климат Opel ECC ('21.5°C') с 2 поворотными ручками,
      ниже 2-DIN система Opel NCDC 2013 / CCR 2006 с 2 энкодерами и кнопкой аварийки;
    - Деревянная накладка тоннеля 5-МКПП Getrag R25/R28 + кожаный чехол + ручник + подлокотник!
    """
    objs = []

    # 1. ЕДИНОЕ СКУЛЬПТУРНОЕ ТОРПЕДО OPEL OMEGA B2 (ширина ±0.735 м, Y = 0.49 .. 0.805)
    u_vals = [-1.0, -0.992, -0.975, -0.94] + [-0.88 + 1.76 * k / 23.0 for k in range(24)] + [0.94, 0.975, 0.992, 1.0]
    nx = len(u_vals)
    prof_base = [
        (0.805, 0.888),  # 0: край у лобового
        (0.762, 0.902),  # 1: верхняя полка
        (0.642, 0.892),  # 2: изгиб к козырьку приборки и CID
        (0.518, 0.864),  # 3: передний край верха
        (0.494, 0.806),  # 4: зона дефлекторов / приборки / CID
        (0.498, 0.752),  # 5: над линией раздела
        (0.502, 0.740),  # 6: мягкий перегиб
        (0.506, 0.726),  # 7: нижняя секция торпедо
        (0.534, 0.562),  # 8: низ бардачка / колени водителя
        (0.688, 0.514),  # 9: нижняя полка
        (0.805, 0.555),  # 10: примыкание к моторному щиту
    ]
    bm_d = bmesh.new()
    rings = []
    for u in u_vals:
        x = u * 0.735
        y_arch = -0.020 * (u * u)
        # Широкий плавный козырёк Omega B2 (накрывает и приборку -0.56..-0.18, и дисплей CID -0.18..+0.04, как на фото 01!)
        hood_env = 0.0
        if -0.56 < x < 0.04:
            hood_env = math.sin(((x + 0.56) / 0.60) * math.pi) ** 0.58

        ring = []
        for ip, (py, pz) in enumerate(prof_base):
            yy = py + y_arch
            zz = pz
            if ip in (2, 3):
                zz += 0.072 * hood_env
                if ip == 3:
                    yy -= 0.032 * hood_env
            elif ip == 4:
                yy += 0.088 * hood_env
                zz += 0.012 * hood_env
            ring.append(bm_d.verts.new((x, yy, zz)))
        rings.append(ring)

    n_p = len(prof_base)
    for ix in range(nx - 1):
        for ip in range(n_p):
            ip2 = (ip + 1) % n_p
            f = bm_d.faces.new((rings[ix][ip], rings[ix + 1][ip], rings[ix + 1][ip2], rings[ix][ip2]))
            f.material_index = 1 if (6 <= ip <= 9) else 0

    for end_idx, rev in [(0, True), (nx - 1, False)]:
        x_end = u_vals[end_idx] * 0.735
        c_top = bm_d.verts.new((x_end, 0.705, 0.816))
        c_bot = bm_d.verts.new((x_end, 0.705, 0.650))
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
    dash_o.data.materials.append(get_material("interior_plastic_anthracite"))
    col.objects.link(dash_o)
    dash_o.parent = root_parent
    add_subsurf(dash_o, levels=1, render_levels=1)
    objs.append(dash_o)

    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Interior_Dash_FuseCover_{tag}", size=(0.016, 0.225, 0.175),
                             location=(side * 0.732, 0.655, 0.722), bevel=0.008,
                             mat_name="interior_dash_top", col=col, parent=root_parent))

    # Декоративные накладки пассажирской стороны (глянцевое тёмное дерево + сатинированный алюминиевый кант!)
    g_wtr = []
    for dz, dy in [(-0.020, 0.002), (-0.020, -0.013), (0.020, -0.013), (0.020, 0.002)]:
        row = []
        for ix in range(12):
            xx = 0.205 + (0.695 - 0.205) * ix / 11.0
            u_x = xx / 0.735
            yy = 0.502 - 0.020 * (u_x * u_x) + dy
            row.append(Vector((xx, yy, 0.742 + dz)))
        g_wtr.append(row)
    w_o = create_mesh_object("Interior_Dash_WoodTrim_Pass", build_grid_bmesh(g_wtr, closed_u=True),
                             mat_name="wood_omega_walnut", col=col, parent=root_parent,
                             smooth=True, edge_split_deg=42.0)
    assign_planar_uv(w_o.data, axis="Y")
    objs.append(w_o)

    objs.append(make_box("Interior_Glovebox_Handle", size=(0.088, 0.016, 0.022),
                         location=(0.35, 0.500, 0.690), bevel=0.005,
                         mat_name="brushed_aluminum", col=col, parent=root_parent))
    # Фирменный поворотный переключатель света Opel слева от руля!
    objs.append(make_box("Interior_Opel_LightSwitchPanel", size=(0.082, 0.018, 0.078),
                         location=(-0.635, 0.494, 0.718), bevel=0.006,
                         mat_name="interior_dash_top", col=col, parent=root_parent))
    objs.append(make_cylinder("Interior_Headlight_SwitchDial", radius=0.022, depth=0.020, segments=22,
                              axis="Y", location=(-0.635, 0.484, 0.718), bevel=0.003,
                              mat_name="trim_black_matte", col=col, parent=root_parent))

    # 2. ЯНТАРНО-ЖЁЛТАЯ (#FFAA22) 4-ШКАЛЬНАЯ ПРИБОРКА OPEL OMEGA B2 (0..260 km/h, 'OMEGA 2.5 V6')!
    cl_face = make_box("Interior_InstrumentCluster_Dials", size=(0.316, 0.008, 0.112),
                       location=(-0.360, 0.538, 0.852), rotation=(-0.18, 0.0, 0.0), bevel=0.016,
                       mat_name="omega_gauge_cluster", col=col, parent=root_parent)
    assign_planar_uv(cl_face.data, axis="Y", flip_x=False, flip_y=False)
    objs.append(cl_face)
    # 4 хромированных ободка шкал Omega B2 (Temp, Tach 0..7, Speedo 0..260, Fuel — фото 01!)
    for (dx_g, dz_g, r_g, gtag) in [
        (-0.120, -0.012, 0.024, "Temp"),
        (-0.047,  0.002, 0.043, "Tach"),
        ( 0.047,  0.002, 0.043, "Speedo"),
        ( 0.120, -0.012, 0.024, "Fuel"),
    ]:
        objs.append(make_hollow_cylinder(f"Cluster_ChromeRing_{gtag}", r_outer=r_g, r_inner=r_g - 0.0028,
                                         depth=0.012, segments=28, axis="Y",
                                         location=(-0.360 + dx_g, 0.530, 0.852 + dz_g),
                                         rotation=(-0.18, 0.0, 0.0), mat_name="brushed_aluminum",
                                         col=col, parent=root_parent))

    # 3. КРУПНЫЙ ЦЕНТРАЛЬНЫЙ БОРТОВОЙ ДИСПЛЕЙ OPEL CID/GID ('15:20 · 21.0°C · OMEGA B2 V6', ФОТО 01!)
    # Расположен прямо справа от приборки под единым козырьком и слева от двойных центральных дефлекторов!
    objs.append(make_box("Interior_Opel_CID_Housing", size=(0.156, 0.032, 0.102),
                         location=(-0.095, 0.526, 0.840), rotation=(-0.14, 0.0, 0.0), bevel=0.008,
                         mat_name="trim_black_matte", col=col, parent=root_parent))
    cid_scr = make_box("Interior_Opel_CID_Screen", size=(0.144, 0.010, 0.090),
                       location=(-0.095, 0.510, 0.840), rotation=(-0.14, 0.0, 0.0), bevel=0.003,
                       mat_name="omega_cid_display", col=col, parent=root_parent)
    assign_planar_uv(cid_scr.data, axis="Y", flip_x=False, flip_y=False)
    objs.append(cid_scr)

    # 4. ДВОЙНЫЕ ЦЕНТРАЛЬНЫЕ ДЕФЛЕКТОРЫ (справа от CID, 1-в-1 с фото 01!) + БОКОВЫЕ ДЕФЛЕКТОРЫ
    for (xv, wv, vtag) in [(0.110, 0.215, "Center"), (-0.640, 0.090, "Left"), (0.640, 0.090, "Right")]:
        u_v = xv / 0.735
        yv_off = 0.496 - 0.020 * (u_v * u_v)
        objs.append(make_box(f"Interior_AirVent_Frame_{vtag}", size=(wv, 0.028, 0.068),
                             location=(xv, yv_off, 0.832), bevel=0.006,
                             mat_name="trim_black_matte", col=col, parent=root_parent))
        for islat in range(4):
            objs.append(make_box(f"Interior_AirVent_Slat_{vtag}_{islat}", size=(wv - 0.022, 0.016, 0.004),
                                 location=(xv, yv_off - 0.014, 0.812 + islat * 0.013),
                                 mat_name="interior_dash_top", col=col, parent=root_parent))

    # 5. СКУЛЬПТУРНЫЙ ЦЕНТРАЛЬНЫЙ ТОННЕЛЬ + ОБНОВЛЁННАЯ ЦЕНТРАЛЬНАЯ КОНСОЛЬ OMEGA B2 В ДЕРЕВЕ (ФОТО 01!)
    g_con = []
    con_stations = [
        ( 0.725, 0.165, 0.162, 0.768),
        ( 0.560, 0.168, 0.164, 0.778),
        ( 0.515, 0.165, 0.158, 0.506),
        ( 0.425, 0.152, 0.144, 0.492),
        ( 0.265, 0.136, 0.128, 0.492),
        ( 0.000, 0.128, 0.120, 0.492),
        (-0.260, 0.128, 0.120, 0.532),
        (-0.500, 0.124, 0.114, 0.568),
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
                                   mat_name="interior_plastic_anthracite", col=col, parent=root_parent,
                                   smooth=True, edge_split_deg=42.0))

    # ГЛАВНАЯ ШИРОКАЯ ДЕРЕВЯННАЯ НАКЛАДКА ЦЕНТРАЛЬНОЙ КОНСОЛИ OMEGA B2 (1-в-1 с фото 01!)
    c_wood = make_box("Interior_CenterStack_WoodBezel", size=(0.312, 0.036, 0.285),
                      location=(0.015, 0.506, 0.642), rotation=(-0.14, 0.0, 0.0), bevel=0.012,
                      mat_name="wood_omega_walnut", col=col, parent=root_parent)
    assign_planar_uv(c_wood.data, axis="Y")
    objs.append(c_wood)
    # Тонкая алюминиевая полоска акцента по верхнему канту деревянной консоли (врезана в WoodBezel -> 0 mm BVH!)
    objs.append(make_box("Interior_CenterStack_AluTrim", size=(0.286, 0.024, 0.007),
                         location=(0.015, 0.505, 0.778), rotation=(-0.14, 0.0, 0.0), bevel=0.002,
                         mat_name="brushed_aluminum", col=col, parent=root_parent))

    # Вверху в дереве: 2-зонный цифровой климат-контроль OPEL ECC ('21.5°C' | AUTO | ECO | '21.5°C', фото 01!)
    ecc_u = make_box("Interior_Opel_ECC_Climate", size=(0.264, 0.018, 0.072),
                     location=(0.015, 0.494, 0.728), rotation=(-0.14, 0.0, 0.0), bevel=0.003,
                     mat_name="omega_ecc_climate", col=col, parent=root_parent)
    assign_planar_uv(ecc_u.data, axis="Y", flip_x=False, flip_y=False)
    objs.append(ecc_u)
    for dx_k, ktag in [(-0.110, "TempL"), (0.110, "TempR")]:
        objs.append(make_cylinder(f"Interior_ECC_Knob_{ktag}", radius=0.011, depth=0.016,
                                  segments=18, axis="Y", location=(0.015 + dx_k, 0.482, 0.715),
                                  rotation=(-0.14, 0.0, 0.0), bevel=0.002,
                                  mat_name="trim_black_matte", col=col, parent=root_parent))

    # Ниже в дереве: 2-DIN система OPEL NCDC 2013 / CCR 2006 (с аварийкой, крестовиной и 1..9 — фото 01!)
    ncdc = make_box("Interior_Opel_NCDC_2013", size=(0.264, 0.018, 0.130),
                    location=(0.015, 0.480, 0.620), rotation=(-0.14, 0.0, 0.0), bevel=0.003,
                    mat_name="omega_ncdc_2013", col=col, parent=root_parent)
    assign_planar_uv(ncdc.data, axis="Y", flip_x=False, flip_y=False)
    objs.append(ncdc)
    for dx_k, ktag in [(-0.072, "Vol"), (0.072, "Select")]:
        objs.append(make_cylinder(f"Interior_NCDC_Knob_{ktag}", radius=0.011, depth=0.016,
                                  segments=18, axis="Y", location=(0.015 + dx_k, 0.466, 0.628),
                                  rotation=(-0.14, 0.0, 0.0), bevel=0.002,
                                  mat_name="trim_black_matte", col=col, parent=root_parent))

    # 6. ДЕРЕВЯННАЯ НАКЛАДКА КПП + 5-МКПП GETRAG R25/R28 + РУЧНИК + КОЖАНЫЙ ПОДЛОКОТНИК OMEGA B2!
    sh_wood = make_box("Interior_Shifter_WoodSurround", size=(0.232, 0.37, 0.016),
                       location=(0.0, 0.27, 0.496), bevel=0.006,
                       mat_name="wood_omega_walnut", col=col, parent=root_parent)
    assign_planar_uv(sh_wood.data, axis="Z")
    objs.append(sh_wood)
    objs.append(make_hollow_cylinder("Interior_Shifter_ChromeRing", r_outer=0.066, r_inner=0.056,
                                     depth=0.010, segments=28, axis="Z", location=(0.0, 0.255, 0.504),
                                     mat_name="brushed_aluminum", col=col, parent=root_parent))
    # Скульптурный кожаный чехол 5-МКПП Getrag R25/R28 + деревянно-кожаная рукоятка Opel
    bm_bt = bmesh.new()
    n_ang_b, n_z_b = 24, 18
    rings_b = []
    for iz in range(n_z_b):
        t = iz / (n_z_b - 1)
        z = 0.504 + t * 0.125
        r_base = 0.056 * (1.0 - t) + 0.016 * t
        fold = 0.0055 * math.sin(t * 4.5 * 2.0 * math.pi) * (1.0 - 0.5 * t)
        rings_b.append([bm_bt.verts.new(((r_base + fold * (0.85 + 0.25 * math.cos(2 * math.pi * k / n_ang_b * 3 + t * 4))) * math.cos(2 * math.pi * k / n_ang_b),
                                         0.255 + (r_base + fold * (0.85 + 0.25 * math.cos(2 * math.pi * k / n_ang_b * 3 + t * 4))) * math.sin(2 * math.pi * k / n_ang_b), z))
                        for k in range(n_ang_b)])
    for iz in range(n_z_b - 1):
        for k in range(n_ang_b):
            k2 = (k + 1) % n_ang_b
            bm_bt.faces.new((rings_b[iz][k], rings_b[iz][k2], rings_b[iz + 1][k2], rings_b[iz + 1][k]))
    objs.append(create_mesh_object("Interior_Shifter_LeatherBoot", bm_bt, mat_name="black_leather",
                                   col=col, parent=root_parent, smooth=True))

    bm_kn = bmesh.new()
    bmesh.ops.create_uvsphere(bm_kn, u_segments=24, v_segments=16, radius=0.025)
    bmesh.ops.scale(bm_kn, vec=(0.94, 0.98, 1.30), verts=bm_kn.verts)
    objs.append(create_mesh_object("Interior_Shifter_Knob_Getrag5Spd", bm_kn, mat_name="wood_omega_walnut",
                                   col=col, parent=root_parent, smooth=True, location=(0.0, 0.255, 0.644)))
    objs.append(make_cylinder("Interior_Shifter_ChromeCap", radius=0.016, depth=0.005, segments=20,
                              axis="Z", location=(0.0, 0.255, 0.676),
                              mat_name="chrome", col=col, parent=root_parent))

    hb = make_box("Interior_Handbrake_Lever", size=(0.028, 0.235, 0.030),
                  location=(-0.068, 0.020, 0.516), rotation=(0.14, 0.0, 0.0), bevel=0.010, bevel_segs=3,
                  mat_name="black_leather", col=col, parent=root_parent)
    add_subsurf(hb, 1, 1)
    objs.append(hb)
    objs.append(make_cylinder("Interior_Handbrake_ChromeButton", radius=0.0085, depth=0.016, segments=14,
                              axis="Y", location=(-0.068, 0.140, 0.534),
                              mat_name="chrome", col=col, parent=root_parent))

    arm_b = make_box("Interior_CenterArmrest_Base", size=(0.200, 0.37, 0.160),
                     location=(0.0, -0.27, 0.560), bevel=0.024, bevel_segs=3,
                     mat_name="interior_plastic_anthracite", col=col, parent=root_parent)
    add_subsurf(arm_b, 1, 1)
    objs.append(arm_b)
    arm_l = make_box("Interior_CenterArmrest_LeatherLid", size=(0.210, 0.385, 0.052),
                     location=(0.0, -0.25, 0.658), bevel=0.020, bevel_segs=3,
                     mat_name="omega_leather_anthracite", col=col, parent=root_parent)
    add_subsurf(arm_l, 1, 2)
    objs.append(arm_l)

    objs.append(make_box("Interior_RearCenter_AirVents", size=(0.142, 0.022, 0.070),
                         location=(0.0, -0.475, 0.548), bevel=0.005,
                         mat_name="trim_black_matte", col=col, parent=root_parent))

    return objs


def _build_steering_and_pedals_omega_b2(col, root_parent):
    """
    4-СПИЦЕВЫЙ МУЛЬТИРУЛЬ OPEL OMEGA B2 С КНОПКАМИ, ДЕРЕВЯННЫМИ ВСТАВКАМИ ОБОДА
    И 3D-ЭМБЛЕМОЙ OPEL BLITZ ПО ЦЕНТРУ (1-в-1 С ФОТО 01!) + педальный узел 5-МКПП!
    """
    objs = []
    x_sw = -0.360
    objs.append(make_cylinder("Interior_Steering_ColumnShroud", radius=0.046, depth=0.175, segments=22,
                              axis="Y", location=(x_sw, 0.470, 0.750), rotation=(-0.34, 0.0, 0.0),
                              bevel=0.008, mat_name="interior_dash_top", col=col, parent=root_parent))
    objs.append(make_cylinder("Interior_Steering_UpperShaft", radius=0.015, depth=0.115, segments=16,
                              axis="Y", location=(x_sw, 0.424, 0.766), rotation=(-0.36, 0.0, 0.0),
                              mat_name="forged_steel", col=col, parent=root_parent))
    for side_s, stag in [(-1, "TurnCruise"), (1, "WiperBC")]:
        objs.append(make_box(f"Interior_Stalk_{stag}", size=(0.112, 0.015, 0.017),
                             location=(x_sw + side_s * 0.092, 0.428, 0.776),
                             rotation=(0.0, -side_s * 0.12, 0.0), bevel=0.005,
                             mat_name="trim_black_matte", col=col, parent=root_parent))

    # Пивот 4-спицевого мультируля Opel Omega B2 (вращается 15:1 с steer_angle_deg!)
    sw_piv = make_empty("SteeringWheel_Pivot", location=(x_sw, 0.354, 0.788),
                        rotation=(-0.36, 0.0, 0.0), col=col, parent=root_parent, size=0.10)
    r_wheel = 0.188
    # Полный кожаный обод + глянцевые деревянные верхняя и нижняя вставки обода (1-в-1 с фото 01!)
    rim_pts = [Vector((r_wheel * math.cos(2.0 * math.pi * k / 36.0), 0.0, r_wheel * math.sin(2.0 * math.pi * k / 36.0)))
               for k in range(36)]
    objs.append(make_tube_along_points("SteeringWheel_Rim_Leather", rim_pts, radius=0.0182,
                                       segments=14, samples=48, closed=True,
                                       mat_name="black_leather", col=col, parent=sw_piv))
    for a0_d, a1_d, wtag in [(26.0, 154.0, "WoodTop"), (238.0, 302.0, "WoodBot")]:
        w_pts = [Vector((r_wheel * math.cos(math.radians(a0_d + (a1_d - a0_d) * k / 18.0)),
                         0.0,
                         r_wheel * math.sin(math.radians(a0_d + (a1_d - a0_d) * k / 18.0))))
                 for k in range(19)]
        wo = make_tube_along_points(f"SteeringWheel_Rim_{wtag}", w_pts, radius=0.0192,
                                    segments=14, samples=22, closed=False,
                                    mat_name="wood_omega_walnut", col=col, parent=sw_piv)
        assign_planar_uv(wo.data, axis="Y")
        objs.append(wo)

    # 4 широкие фирменные спицы руля Opel Omega B2 (фото 01!)
    spokes_4 = [
        ((-0.176, 0.0,  0.002), "UpperL"),
        (( 0.176, 0.0,  0.002), "UpperR"),
        ((-0.105, 0.0, -0.146), "LowerL"),
        (( 0.105, 0.0, -0.146), "LowerR"),
    ]
    for (p_end, sp_tag) in spokes_4:
        objs.append(make_tube_along_points(f"SteeringWheel_Spoke_{sp_tag}",
                                           [(0.0, 0.012, -0.006),
                                            (p_end[0] * 0.55, 0.005, p_end[2] * 0.55),
                                            p_end],
                                           radius=0.023 if "Upper" in sp_tag else 0.019,
                                           segments=12, samples=10, mat_name="interior_dash_top",
                                           col=col, parent=sw_piv))

    # Кнопки мультируля Opel по внутренним сторонам подушки безопасности с янтарной подсветкой (фото 01!)
    for side_b, btag in [(-1, "Audio_L"), (1, "TrackVol_R")]:
        objs.append(make_box(f"SteeringWheel_MFL_Pod_{btag}", size=(0.024, 0.016, 0.052),
                             location=(side_b * 0.088, -0.012, -0.010), rotation=(0.0, side_b * 0.18, 0.0),
                             bevel=0.004, mat_name="trim_black_matte", col=col, parent=sw_piv))
        for ib_z in [-0.016, 0.0, 0.016]:
            objs.append(make_box(f"SteeringWheel_MFL_LED_{btag}_{int(ib_z*1000)}", size=(0.009, 0.004, 0.006),
                                 location=(side_b * 0.089, -0.021, -0.010 + ib_z),
                                 mat_name="amber_led", col=col, parent=sw_piv))

    # Широкая округлая подушка безопасности Opel Omega B2 + настоящая 3D-эмблема OPEL BLITZ!
    bm_ab = bmesh.new()
    bmesh.ops.create_uvsphere(bm_ab, u_segments=28, v_segments=16, radius=1.0)
    for v in bm_ab.verts:
        vx, vy, vz = v.co.x, v.co.y, v.co.z
        t_z = (vz + 1.0) * 0.5
        vx *= (0.074 + 0.024 * t_z)
        vz = vz * 0.072 - 0.008
        vy = vy * 0.026 + 0.006
        if vy < -0.016:
            vy = -0.016 - 0.005 * (1.0 - min(1.0, (vx / 0.084) ** 2 + (vz / 0.070) ** 2))
        v.co = Vector((vx, vy, vz))
    objs.append(create_mesh_object("SteeringWheel_AirbagPad", bm_ab, mat_name="interior_dash_top",
                                   col=col, parent=sw_piv, smooth=True))

    _, sw_bl = build_opel_blitz_3d(
        "SteeringWheel_Opel_Blitz", radius=0.025, depth=0.0065, axis="Y", face_sign=-1,
        col=col, parent=sw_piv, backing=True, location=(0.0, -0.022, 0.004)
    )
    objs.extend(sw_bl)

    # Педальный узел 5-МКПП Getrag R25/R28 (сцепление, тормоз, газ + площадка отдыха ноги)
    objs.append(make_box("Interior_DeadPedal_Footrest", size=(0.068, 0.016, 0.178),
                         location=(-0.605, 0.805, 0.365), rotation=(0.68, 0.0, 0.0), bevel=0.004,
                         mat_name="trim_black_matte", col=col, parent=root_parent))
    for (xp, wp, hp, ptag) in [(-0.475, 0.054, 0.070, "Clutch"), (-0.370, 0.060, 0.070, "Brake"), (-0.265, 0.044, 0.105, "Accel")]:
        objs.append(make_box(f"Pedal_{ptag}_Arm", size=(0.014, 0.020, 0.215),
                             location=(xp, 0.780, 0.480), rotation=(-0.22, 0.0, 0.0), bevel=0.003,
                             mat_name="forged_steel", col=col, parent=root_parent))
        objs.append(make_box(f"Pedal_{ptag}_Pad", size=(wp, 0.016, hp),
                             location=(xp, 0.758, 0.378), rotation=(0.45, 0.0, 0.0), bevel=0.004,
                             mat_name="rubber_black", col=col, parent=root_parent))

    return objs, sw_piv


def _build_seats_omega_b2(col, root_parent):
    """5 просторных кресел бизнес-класса Opel Omega B2 (5 подголовников на хромированных штырях!)."""
    objs = []

    # 1. Передние бизнес-кресла (водитель L и пассажир R)
    for side, tag in [(-1, "Driver_L"), (1, "Pass_R")]:
        sx = side * 0.365
        sy = -0.145
        for dx_r in [-0.19, 0.19]:
            objs.append(make_box(f"Seat_{tag}_Rail_{'In' if dx_r*side<0 else 'Out'}",
                                 size=(0.032, 0.44, 0.038), location=(sx + dx_r, sy + 0.02, 0.258),
                                 mat_name="chassis_black", col=col, parent=root_parent))
        base_t = make_box(f"Seat_{tag}_BaseTrim", size=(0.51, 0.46, 0.090),
                          location=(sx, sy + 0.04, 0.332), bevel=0.022, bevel_segs=3,
                          mat_name="interior_plastic_anthracite", col=col, parent=root_parent)
        add_subsurf(base_t, 1, 1)
        objs.append(base_t)
        objs.append(make_box(f"Seat_{tag}_ElectricControlPod", size=(0.024, 0.155, 0.036),
                             location=(sx + side * 0.255, sy + 0.06, 0.346), bevel=0.006,
                             mat_name="interior_dash_top", col=col, parent=root_parent))

        objs.append(_make_closed_sculpted_cushion(
            f"Seat_{tag}_Cushion_Sculpted",
            width=0.525, length=0.495, height=0.108, bolster_h=0.054, bolster_w=0.32,
            pleats=5, location=(sx, sy + 0.04, 0.414), rotation=(0.10, 0.0, 0.0),
            col=col, parent=root_parent, is_backrest=False
        ))
        for dx_h in [-0.220, 0.220]:
            objs.append(make_box(f"Seat_{tag}_ReclineHinge_{'L' if dx_h<0 else 'R'}", size=(0.028, 0.112, 0.132),
                                 location=(sx + dx_h, sy - 0.172, 0.424), bevel=0.005,
                                 mat_name="interior_plastic_anthracite", col=col, parent=root_parent))
        objs.append(_make_closed_sculpted_cushion(
            f"Seat_{tag}_Backrest_Sculpted",
            width=0.515, length=0.630, height=0.120, bolster_h=0.064, bolster_w=0.32,
            pleats=5, location=(sx, sy - 0.215, 0.724), rotation=(-math.pi / 2.0 + 0.22, 0.0, 0.0),
            col=col, parent=root_parent, is_backrest=True
        ))
        for dx_h in [-0.070, 0.070]:
            objs.append(make_cylinder(f"Seat_{tag}_HeadrestGuide_{'L' if dx_h<0 else 'R'}",
                                      radius=0.013, depth=0.028, segments=14, axis="Z",
                                      location=(sx + dx_h, sy - 0.285, 1.024), rotation=(0.22, 0.0, 0.0),
                                      mat_name="interior_plastic_anthracite", col=col, parent=root_parent))
            objs.append(make_cylinder(f"Seat_{tag}_HeadrestPost_{'L' if dx_h<0 else 'R'}",
                                      radius=0.0058, depth=0.175, segments=14, axis="Z",
                                      location=(sx + dx_h, sy - 0.298, 1.068), rotation=(0.22, 0.0, 0.0),
                                      mat_name="chrome", col=col, parent=root_parent))
        objs.append(_make_closed_sculpted_cushion(
            f"Seat_{tag}_Headrest_Sculpted",
            width=0.215, length=0.140, height=0.090, bolster_h=0.012, bolster_w=0.25,
            pleats=0, location=(sx, sy - 0.310, 1.132), rotation=(-math.pi / 2.0 + 0.16, 0.0, 0.0),
            mat_outer="omega_leather_anthracite", mat_center="omega_leather_anthracite",
            col=col, parent=root_parent, is_backrest=True
        ))
        objs.append(make_box(f"Seat_{tag}_BeltBuckle", size=(0.026, 0.052, 0.065),
                             location=(sx - side * 0.235, sy - 0.09, 0.445), rotation=(0.28, 0.0, 0.0),
                             bevel=0.005, mat_name="trim_black_matte", col=col, parent=root_parent))
        objs.append(make_box(f"Seat_{tag}_BeltBuckle_RedBtn", size=(0.020, 0.020, 0.016),
                             location=(sx - side * 0.235, sy - 0.078, 0.476),
                             mat_name="badge_red", col=col, parent=root_parent))

    # 2. Просторный 3-местный задний диван бизнес-класса Omega B2 (Y = -1.04!)
    yr_s = -1.04
    rb_obj = _make_closed_sculpted_cushion(
        "RearSeat_BenchCushion_Sculpted",
        width=1.24, length=0.49, height=0.144, bolster_h=0.032, bolster_w=0.22,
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
        width=1.22, length=0.53, height=0.128, bolster_h=0.038, bolster_w=0.22,
        pleats=4, location=(0.0, yr_s - 0.240, 0.782), rotation=(-math.pi / 2.0 + 0.25, 0.0, 0.0),
        col=col, parent=root_parent, is_backrest=True
    ))
    objs.append(_make_closed_sculpted_cushion(
        "RearSeat_CenterArmrest_Folded",
        width=0.24, length=0.35, height=0.056, bolster_h=0.008, bolster_w=0.20,
        pleats=0, location=(0.0, yr_s - 0.145, 0.748), rotation=(-math.pi / 2.0 + 0.25, 0.0, 0.0),
        mat_outer="omega_leather_anthracite", mat_center="omega_leather_anthracite",
        col=col, parent=root_parent, is_backrest=True
    ))
    # 3 задних подголовника на хромированных штырях (итого ровно 5 подголовников!)
    for xh, htag in [(-0.38, "L"), (0.0, "C"), (0.38, "R")]:
        for dx_p, pside in [(-0.058, "L"), (0.058, "R")]:
            objs.append(make_cylinder(f"RearSeat_HeadrestGuide_{htag}_{pside}", radius=0.011, depth=0.024,
                                      segments=14, axis="Z", location=(xh + dx_p, yr_s - 0.304, 1.028),
                                      rotation=(0.25, 0.0, 0.0), mat_name="interior_plastic_anthracite",
                                      col=col, parent=root_parent))
            objs.append(make_cylinder(f"RearSeat_HeadrestPost_{htag}_{pside}", radius=0.0052, depth=0.150,
                                      segments=12, axis="Z", location=(xh + dx_p, yr_s - 0.314, 1.056),
                                      rotation=(0.25, 0.0, 0.0), mat_name="chrome",
                                      col=col, parent=root_parent))
        objs.append(_make_closed_sculpted_cushion(
            f"RearSeat_Headrest_{htag}",
            width=0.200, length=0.120, height=0.080, bolster_h=0.008, bolster_w=0.25,
            pleats=0, location=(xh, yr_s - 0.324, 1.102), rotation=(-math.pi / 2.0 + 0.20, 0.0, 0.0),
            mat_outer="omega_leather_anthracite", mat_center="omega_leather_anthracite",
            col=col, parent=root_parent, is_backrest=True
        ))
    for side, tag in [(-1, "L"), (1, "R")]:
        sb_o = make_box(f"RearSeat_SideBolster_Fixed_{tag}", size=(0.080, 0.160, 0.31),
                        location=(side * 0.610, yr_s - 0.225, 0.766), rotation=(0.24, 0.0, 0.0),
                        bevel=0.022, bevel_segs=3, mat_name="omega_leather_anthracite", col=col, parent=root_parent)
        add_subsurf(sb_o, 1, 1)
        objs.append(sb_o)

    # Задняя полка салона с решётками сабвуферов Bose
    objs.append(make_box("Interior_RearParcelShelf", size=(1.18, 0.34, 0.024),
                         location=(0.0, -1.52, 0.930), bevel=0.008,
                         mat_name="omega_carpet_grey", col=col, parent=root_parent))

    return objs


def _build_carpet_headliner_pillars_trunk_omega(col, root_parent):
    """Ковролин пола, 4 коврика, светлый потолок, плафон, салонное зеркало, ремни и глубокий багажник с запаской!"""
    objs = []

    # 1. Единый ковролин пола салона строго по BS.eval_floorpan_z (+36 мм)
    x_cp_frac = [-1.0, -0.87, -0.63, -0.34, -0.25, -0.18, -0.10, 0.0, 0.10, 0.18, 0.25, 0.34, 0.63, 0.87, 1.0]
    g_carp = []
    for iy in range(30):
        y = -1.28 + (0.945 - (-1.28)) * iy / 29.0
        hw_c = 0.72 if y > -0.92 else (0.72 - 0.13 * min(1.0, (-0.92 - y) / 0.30))
        g_carp.append([Vector((uf * hw_c, y, BS.eval_floorpan_z(uf * hw_c, y) + 0.036)) for uf in x_cp_frac])
    objs.append(create_mesh_object("Interior_Floor_Carpet_Sculpted", build_grid_bmesh(g_carp),
                                   mat_name="omega_carpet_grey", col=col, parent=root_parent, smooth=True))

    for (mx, my, ln, mtag) in [(-0.44, 0.36, 0.44, "FL"), (0.44, 0.36, 0.44, "FR"),
                               (-0.44, -0.52, 0.40, "RL"), (0.44, -0.52, 0.40, "RR")]:
        z_mat = BS.eval_floorpan_z(mx, my) + 0.039
        objs.append(make_box(f"Interior_FloorMat_{mtag}", size=(0.41, ln, 0.008),
                             location=(mx, my, z_mat), bevel=0.018, bevel_segs=3,
                             mat_name="omega_velour_center", col=col, parent=root_parent))
        if mtag == "FL":
            objs.append(make_box("Interior_FloorMat_HeelPad_FL", size=(0.19, 0.14, 0.004),
                                 location=(mx + 0.04, my + 0.10, z_mat + 0.005), bevel=0.006,
                                 mat_name="trim_black_matte", col=col, parent=root_parent))

    # 2. Светлый потолок салона вокруг выреза люка (X in [-0.34, 0.34], Y in [-0.36, +0.02])
    for (y0, y1, x0, x1, htag) in [
        ( 0.02,  0.13, -0.57,  0.57, "Front"),
        (-0.94, -0.36, -0.58,  0.58, "Rear"),
        (-0.36,  0.02, -0.57, -0.34, "SideL"),
        (-0.36,  0.02,  0.34,  0.57, "SideR"),
    ]:
        g_hl = [[Vector((x0 + (x1 - x0) * ix / 7.0, y0 + (y1 - y0) * iy / 5.0,
                         BS.eval_roof_z(x0 + (x1 - x0) * ix / 7.0, y0 + (y1 - y0) * iy / 5.0) - 0.028))
                 for ix in range(8)] for iy in range(6)]
        objs.append(create_mesh_object(f"Interior_Headliner_{htag}", build_grid_bmesh(g_hl),
                                       mat_name="omega_headliner_light", col=col, parent=root_parent, smooth=True))

    objs.append(make_box("Interior_DomeLight_Console", size=(0.170, 0.106, 0.022),
                         location=(0.0, 0.075, 1.370), bevel=0.006,
                         mat_name="omega_headliner_light", col=col, parent=root_parent))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Interior_SunVisor_Mount_{tag}", size=(0.024, 0.032, 0.032),
                             location=(side * 0.42, 0.118, 1.374), bevel=0.004,
                             mat_name="omega_headliner_light", col=col, parent=root_parent))
        objs.append(make_box(f"Interior_SunVisor_{tag}", size=(0.33, 0.116, 0.015),
                             location=(side * 0.30, 0.132, 1.364), rotation=(-0.08, 0.0, 0.0), bevel=0.007,
                             mat_name="omega_headliner_light", col=col, parent=root_parent))
        objs.append(make_box(f"Interior_Seatbelt_Strap_{tag}", size=(0.006, 0.044, 0.85),
                             location=(side * 0.642, S.Y_B_PILLAR - 0.014, 0.790),
                             rotation=(0.0, -side * 0.18, 0.0), mat_name="seatbelt_anthracite",
                             col=col, parent=root_parent))
        objs.append(make_box(f"Interior_BPillar_Trim_{tag}", size=(0.026, 0.070, 0.89),
                             location=(side * 0.650, S.Y_B_PILLAR, 0.824),
                             rotation=(0.0, -side * 0.18, 0.0), bevel=0.008,
                             mat_name="interior_plastic_anthracite", col=col, parent=root_parent))

    objs.append(make_tube_along_points("Interior_RearView_MirrorStalk",
                                       [(0.0, 0.112, 1.372), (0.0, 0.212, 1.336), (0.0, 0.282, 1.272)],
                                       radius=0.007, segments=10, samples=10, mat_name="trim_black_matte",
                                       col=col, parent=root_parent))
    objs.append(make_box("Interior_RearView_Mirror", size=(0.224, 0.032, 0.056),
                         location=(0.0, 0.282, 1.252), bevel=0.012,
                         mat_name="trim_black_matte", col=col, parent=root_parent))
    objs.append(make_box("Interior_RearView_MirrorGlass", size=(0.208, 0.004, 0.046),
                         location=(0.0, 0.265, 1.252), mat_name="mirror_chrome",
                         col=col, parent=root_parent))

    # 3. ГЛУБОКИЙ БАГАЖНИК OPEL OMEGA B2 (Y = -1.52 .. -2.35) со съёмным фальшполом над 16" запаской!
    objs.append(make_box("Trunk_Liftable_FloorCarpet", size=(1.10, 0.80, 0.018),
                         location=(0.0, -1.96, 0.508), bevel=0.006,
                         mat_name="trunk_carpet", col=col, parent=root_parent))
    objs.append(make_box("Trunk_Floor_LiftHandle", size=(0.092, 0.034, 0.008),
                         location=(0.0, -2.28, 0.520), bevel=0.002,
                         mat_name="trim_black_matte", col=col, parent=root_parent))
    for tx_l in [-0.46, 0.46]:
        for ty_l in [-1.64, -2.24]:
            objs.append(make_box(f"Trunk_TieDownLoop_{int(tx_l*10)}_{int(ty_l*10)}", size=(0.032, 0.024, 0.010),
                                 location=(tx_l, ty_l, 0.520), bevel=0.002,
                                 mat_name="chrome", col=col, parent=root_parent))
    objs.append(make_box("Trunk_FrontBulkhead_Carpet", size=(1.10, 0.026, 0.44),
                         location=(0.0, -1.535, 0.712), bevel=0.008,
                         mat_name="trunk_carpet", col=col, parent=root_parent))
    objs.append(make_box("Trunk_UpperDeck_Carpet", size=(1.08, 0.24, 0.016),
                         location=(0.0, -1.65, 0.916), bevel=0.004,
                         mat_name="trunk_carpet", col=col, parent=root_parent))
    objs.append(make_box("Trunk_RearWall_Carpet", size=(1.04, 0.022, 0.125),
                         location=(0.0, -2.332, 0.548), bevel=0.004,
                         mat_name="trunk_carpet", col=col, parent=root_parent))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Trunk_SideCarpet_{tag}", size=(0.026, 0.80, 0.415),
                             location=(side * 0.525, -1.94, 0.700), bevel=0.008,
                             mat_name="trunk_carpet", col=col, parent=root_parent))
        objs.append(make_box(f"Trunk_SideCompartment_{tag}", size=(0.020, 0.26, 0.22),
                             location=(side * 0.506, -2.06, 0.670), bevel=0.005,
                             mat_name="interior_dash_top", col=col, parent=root_parent))
        objs.append(make_box(f"Trunk_WheelArch_InnerCover_{tag}", size=(0.11, 0.28, 0.23),
                             location=(side * 0.488, -1.66, 0.610), bevel=0.025,
                             mat_name="trunk_carpet", col=col, parent=root_parent))

    # Домкрат, ключ и красный футляр знака аварийной остановки в багажнике (0 mm BVH с полом Z=0.488!)
    objs.append(make_cylinder("Trunk_ToolKit_FoamTray", radius=0.140, depth=0.054, segments=24,
                              axis="Z", location=(0.0, -1.98, 0.294), bevel=0.008,
                              mat_name="trim_black_matte", col=col, parent=root_parent))
    objs.append(make_box("Trunk_Scissor_Jack", size=(0.240, 0.072, 0.048),
                         location=(-0.405, -2.02, 0.508), rotation=(0.0, 0.0, 1.48), bevel=0.006,
                         mat_name="chassis_black", col=col, parent=root_parent))
    objs.append(make_cylinder("Trunk_Wheel_Wrench", radius=0.008, depth=0.25, segments=12,
                              axis="Y", location=(-0.455, -2.02, 0.494),
                              mat_name="chrome", col=col, parent=root_parent))
    objs.append(make_box("Trunk_Floor_WarningTriangle_Box", size=(0.38, 0.056, 0.044),
                         location=(0.0, -1.575, 0.506), bevel=0.006,
                         mat_name="badge_red", col=col, parent=root_parent))

    return objs


def build_interior_executive(root_parent):
    col = get_or_create_collection("09_Interior_OmegaB2_Executive")
    _build_dashboard_and_console_omega_b2(col, root_parent)
    _, sw_piv = _build_steering_and_pedals_omega_b2(col, root_parent)
    _build_seats_omega_b2(col, root_parent)
    _build_carpet_headliner_pillars_trunk_omega(col, root_parent)
    return sw_piv
