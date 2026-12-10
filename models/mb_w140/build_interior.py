# -*- coding: utf-8 -*-
"""
Роскошный королевский салон флагмана Mercedes-Benz S-Class W140 (1996–1998 Facelift · S 500, LHD):
- Монументальная широкая торпедо W140 с отделкой ПОЛИРОВАННЫМ ТЁМНЫМ КОРНЕМ ОРЕХА (Wurzelnuss)
  во всю ширину торпедо, на всей центральной консоли и тоннеле;
- Фирменная 3-шкальная приборка W140 (крупный центральный спидометр 0..260, слева топливо/масло/температура,
  справа тахометр + аналоговые часы, нижняя строка 'S 500 V8 · W140');
- 4-спицевый КОЖАНО-ДЕРЕВЯННЫЙ РУЛЬ Mercedes-Benz с полированным корнем ореха сверху и снизу обода
  и объёмной 3D трёхлучевой звездой Mercedes по центру подушки;
- Аудиосистема Mercedes-Benz Exquisit RDS + цифровая 2-зонная панель климат-контроля KLA (21.5°C)
  с характерными прямоугольными кнопками Mercedes;
- Фирменная кулиса-лесенка 5-АКПП Mercedes (P-R-N-D-4-3-2-1) в хромированной рамке на ореховой консоли
  с кожано-деревянным селектором, клавишами ЭСП и кнопкой аварийки + ножной стояночный тормоз Mercedes!
- 5 широких королевских кресел (перфорированная кожа Champignon, подлокотники, 5 подголовников на
  хромированных штырях), глубокий багажник с полноразмерной запаской Gullideckel 8-Loch в нише пола!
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
                                  mat_outer="champignon_leather", mat_center="champignon_perforated",
                                  col=None, parent=None, is_backrest=False):
    """Единая анатомическая королевская подушка/спинка Mercedes-Benz W140 (2 материала в одном Subsurf-меше)."""
    bm = bmesh.new()
    nu, nv = 18, 14

    def surf_pt(u, v, top_side=True):
        taper = 1.0 - 0.06 * (max(0.0, v) ** 1.6) if is_backrest else (1.0 - 0.04 * (v * v))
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
                z += 0.009 * (abs(math.sin(pv * math.pi)) ** 0.55) - 0.006
            if is_backrest:
                z += 0.016 * math.exp(-((v + 0.30) / 0.45) ** 2) * (1.0 - 0.5 * au * au)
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


def _build_dashboard_and_console_w140(col, root_parent):
    """
    Монументальная широкая торпедо Mercedes-Benz S-Class W140:
    - Сплошная широкая отделка ПОЛИРОВАННЫМ ТЁМНЫМ КОРНЕМ ОРЕХА (Wurzelnuss) по всей торпедо и консоли;
    - 3-шкальная приборка W140 (центральный спидометр 0..260, слева топливо/масло/темп., справа тахометр + часы);
    - Центральный дефлектор -> цифровая панель климата KLA (21.5°C) -> Mercedes-Benz Exquisit RDS;
    - Кулиса-лесенка 5-АКПП Mercedes (P-R-N-D-4-3-2-1) с кожано-деревянным селектором + блок клавиш ЭСП!
    """
    objs = []

    # 1. ЕДИНАЯ МОНУМЕНТАЛЬНАЯ ТОРПЕДО W140 (ширина ±0.788 м, солидная прямая архитектура Mercedes!)
    u_vals = [-1.0, -0.992, -0.975, -0.94] + [-0.88 + 1.76 * k / 23.0 for k in range(24)] + [0.94, 0.975, 0.992, 1.0]
    nx = len(u_vals)
    prof_base = [
        (0.920, 0.916),  # 0: край у лобового стекла
        (0.875, 0.930),  # 1: верхняя полка
        (0.735, 0.922),  # 2: переход к козырьку
        (0.605, 0.892),  # 3: передний край верха
        (0.578, 0.836),  # 4: зона дефлекторов / приборки
        (0.580, 0.778),  # 5: над линией раздела (антрацит)
        (0.582, 0.766),  # 6: чёткая линия раздела цветов (под широкой планкой Wurzelnuss!)
        (0.586, 0.752),  # 7: под линией раздела (Champignon)
        (0.612, 0.580),  # 8: низ бардачка / колени водителя
        (0.770, 0.530),  # 9: нижняя полка
        (0.920, 0.572),  # 10: примыкание к моторному щиту
    ]
    bm_d = bmesh.new()
    rings = []
    for u in u_vals:
        x = u * 0.788
        y_arch = -0.018 * (u * u)
        hood_env = 0.0
        if -0.60 < x < -0.18:
            hood_env = math.sin(((x + 0.60) / 0.42) * math.pi) ** 0.68

        ring = []
        for ip, (py, pz) in enumerate(prof_base):
            yy = py + y_arch
            zz = pz
            if ip in (2, 3):
                zz += 0.074 * hood_env
                if ip == 3:
                    yy -= 0.036 * hood_env
            elif ip == 4:
                yy += 0.095 * hood_env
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
        x_end = u_vals[end_idx] * 0.788
        c_top = bm_d.verts.new((x_end, 0.800, 0.842))
        c_bot = bm_d.verts.new((x_end, 0.800, 0.672))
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
    dash_o.data.materials.append(get_material("champignon_plastic"))
    col.objects.link(dash_o)
    dash_o.parent = root_parent
    add_subsurf(dash_o, levels=1, render_levels=1)
    objs.append(dash_o)

    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Interior_Dash_SideCap_{tag}", size=(0.012, 0.24, 0.18),
                             location=(side * 0.788, 0.770, 0.725), bevel=0.006,
                             mat_name="champignon_plastic", col=col, parent=root_parent))

    # СПЛОШНЫЕ ПОЛИРОВАННЫЕ ДЕРЕВЯННЫЕ ПЛАНКИ КОРНЯ ОРЕХА WURZELNUSS ВО ВСЮ ШИРИНУ ТОРПЕДО W140!
    for (x0, x1, wtag) in [(0.165, 0.765, "Pass"), (-0.765, -0.595, "Driver")]:
        g_wtr = []
        for dz, dy in [(-0.028, 0.002), (-0.028, -0.015), (0.028, -0.015), (0.028, 0.002)]:
            row = []
            for ix in range(12):
                xx = x0 + (x1 - x0) * ix / 11.0
                u_x = xx / 0.788
                yy = 0.582 - 0.018 * (u_x * u_x) + dy
                row.append(Vector((xx, yy, 0.766 + dz)))
            g_wtr.append(row)
        w_o = create_mesh_object(f"Interior_Dash_Wurzelnuss_{wtag}", build_grid_bmesh(g_wtr, closed_u=True),
                                 mat_name="wood_wurzelnuss", col=col, parent=root_parent,
                                 smooth=True, edge_split_deg=42.0)
        assign_planar_uv(w_o.data, axis="Y")
        objs.append(w_o)

    # Подушка пассажира SRS + ручка бардачка + поворотный переключатель света Mercedes + ручка разблокировки ручника!
    objs.append(make_box("Interior_PassengerAirbag_Cover", size=(0.34, 0.016, 0.095),
                         location=(0.45, 0.580, 0.842), bevel=0.006,
                         mat_name="interior_dash_top", col=col, parent=root_parent))
    objs.append(make_box("Interior_Glovebox_Handle", size=(0.095, 0.016, 0.022),
                         location=(0.35, 0.580, 0.706), bevel=0.005,
                         mat_name="chrome", col=col, parent=root_parent))
    objs.append(make_cylinder("Interior_MB_LightSwitchDial", radius=0.026, depth=0.020, segments=22,
                              axis="Y", location=(-0.672, 0.570, 0.715), bevel=0.004,
                              mat_name="trim_black_matte", col=col, parent=root_parent))
    objs.append(make_box("Interior_ParkBrake_ReleaseHandle", size=(0.056, 0.048, 0.024),
                         location=(-0.672, 0.594, 0.642), bevel=0.004,
                         mat_name="trim_black_matte", col=col, parent=root_parent))

    # 2. ФИРМЕННАЯ 3-ШКАЛЬНАЯ ПРИБОРКА W140 (СПИДОМЕТР 0..260 ПО ЦЕНТРУ + 2 БОКОВЫХ ЦИФЕРБЛАТА!)
    g_bin = []
    for dy_b in [-0.042, 0.024]:
        row_b = [Vector((-0.390 - 0.168 * math.cos(math.pi * k / 16.0), 0.618 + dy_b,
                         0.818 + 0.104 * math.sin(math.pi * k / 16.0))) for k in range(17)]
        g_bin.append(row_b)
    objs.append(create_mesh_object("Interior_Cluster_ArchTunnel", build_grid_bmesh(g_bin),
                                   mat_name="interior_dash_top", col=col, parent=root_parent, smooth=True))

    cl_face = make_box("Interior_InstrumentCluster_W140", size=(0.312, 0.008, 0.106),
                       location=(-0.390, 0.626, 0.864), rotation=(-0.18, 0.0, 0.0), bevel=0.018,
                       mat_name="gauge_cluster", col=col, parent=root_parent)
    assign_planar_uv(cl_face.data, axis="Y", flip_x=False, flip_y=False)
    objs.append(cl_face)
    # 3 классических ободка 3-шкальной приборки W140 (левый тройной, крупный центральный спидометр, правый тахометр+часы!)
    for (dx_g, dz_g, r_g, gtag) in [
        (-0.092, 0.000, 0.032, "LeftCombo"),
        ( 0.000, 0.004, 0.040, "CenterSpeedo"),
        ( 0.092, 0.000, 0.032, "RightTachClock"),
    ]:
        objs.append(make_hollow_cylinder(f"Cluster_TrimRing_{gtag}", r_outer=r_g, r_inner=r_g - 0.0026,
                                         depth=0.012, segments=28, axis="Y",
                                         location=(-0.390 + dx_g, 0.616, 0.864 + dz_g),
                                         rotation=(-0.18, 0.0, 0.0), mat_name="chrome",
                                         col=col, parent=root_parent))

    # 3. ЦЕНТРАЛЬНАЯ КОНСОЛЬ W140 В ПОЛИРОВАННОМ ТЁМНОМ КОРНЕ ОРЕХА WURZELNUSS:
    #    Дефлекторы -> Климат KLA (21.5°C) -> Магнитола Mercedes-Benz Exquisit RDS -> Кулиса-лесенка 5-АКПП!
    for (xv, wv, vtag) in [(0.0, 0.295, "Center"), (-0.695, 0.095, "Left"), (0.695, 0.095, "Right")]:
        u_v = xv / 0.788
        yv_off = 0.578 - 0.018 * (u_v * u_v)
        objs.append(make_box(f"Interior_AirVent_Frame_{vtag}", size=(wv, 0.028, 0.068),
                             location=(xv, yv_off, 0.848), bevel=0.006,
                             mat_name="trim_black_matte", col=col, parent=root_parent))
        for islat in range(4):
            objs.append(make_box(f"Interior_AirVent_Slat_{vtag}_{islat}", size=(wv - 0.022, 0.016, 0.004),
                                 location=(xv, yv_off - 0.014, 0.828 + islat * 0.014),
                                 mat_name="interior_dash_top", col=col, parent=root_parent))
    # Центральные колёсики дефлектора Mercedes
    for sx_w, wtag in [(-0.020, "L"), (0.020, "R")]:
        objs.append(make_cylinder(f"Interior_CenterVent_Wheel_{wtag}", radius=0.015, depth=0.010, segments=18,
                                  axis="X", location=(sx_w, 0.562, 0.848),
                                  mat_name="trim_black_matte", col=col, parent=root_parent))

    # Скульптурный корпус центральной консоли + ШИРОКАЯ ПОЛИРОВАННАЯ ОРЕХОВАЯ ПАНЕЛЬ WURZELNUSS!
    objs.append(make_box("Interior_CenterConsole_UpperBody", size=(0.315, 0.25, 0.34),
                         location=(0.0, 0.675, 0.665), bevel=0.020, bevel_segs=3,
                         mat_name="interior_dash_top", col=col, parent=root_parent))
    wood_face = make_box("Interior_CenterConsole_WurzelnussFace", size=(0.282, 0.018, 0.310),
                         location=(0.0, 0.556, 0.668), rotation=(0.14, 0.0, 0.0), bevel=0.006,
                         mat_name="wood_wurzelnuss", col=col, parent=root_parent)
    assign_planar_uv(wood_face.data, axis="Y")
    objs.append(wood_face)

    # Цифровая панель 2-зонного климат-контроля Mercedes KLA (21.5°C, прямоугольные кнопки!) — верх консоли!
    kla = make_box("Interior_KLA_Climate_W140", size=(0.242, 0.018, 0.094),
                   location=(0.0, 0.537, 0.752), rotation=(0.14, 0.0, 0.0), bevel=0.004,
                   mat_name="kla_climate_screen", col=col, parent=root_parent)
    assign_planar_uv(kla.data, axis="Y", flip_x=False, flip_y=False)
    objs.append(kla)

    # Штатная аудиосистема Mercedes-Benz Exquisit RDS (Becker) — строго под панелью климата KLA!
    radio = make_box("Interior_MB_Exquisit_RDS", size=(0.242, 0.018, 0.072),
                     location=(0.0, 0.551, 0.654), rotation=(0.14, 0.0, 0.0), bevel=0.004,
                     mat_name="exquisit_radio_screen", col=col, parent=root_parent)
    assign_planar_uv(radio.data, axis="Y", flip_x=False, flip_y=False)
    objs.append(radio)

    # Крышка пепельницы в корне ореха Wurzelnuss (под магнитолой Exquisit RDS!)
    ash = make_box("Interior_Ashtray_WurzelnussDoor", size=(0.236, 0.018, 0.060),
                   location=(0.0, 0.562, 0.576), rotation=(0.14, 0.0, 0.0), bevel=0.004,
                   mat_name="wood_wurzelnuss", col=col, parent=root_parent)
    assign_planar_uv(ash.data, axis="Y")
    objs.append(ash)

    # Центральный тоннель W140 + СПЛОШНАЯ ОРЕХОВАЯ НАКЛАДКА ВОКРУГ КУЛИСЫ-ЛЕСЕНКИ 5-АКПП!
    objs.append(make_box("Interior_CenterTunnel_Base", size=(0.265, 1.06, 0.245),
                         location=(0.0, 0.02, 0.445), bevel=0.032, bevel_segs=3,
                         mat_name="champignon_plastic", col=col, parent=root_parent))
    tun_wood = make_box("Interior_CenterTunnel_WurzelnussDeck", size=(0.235, 0.64, 0.018),
                        location=(0.0, 0.22, 0.568), bevel=0.005,
                        mat_name="wood_wurzelnuss", col=col, parent=root_parent)
    assign_planar_uv(tun_wood.data, axis="Z")
    objs.append(tun_wood)

    # ФИРМЕННАЯ КУЛИСА-ЛЕСЕНКА 5-АКПП MERCEDES (P-R-N-D-4-3-2-1) + КОЖАНО-ДЕРЕВЯННЫЙ СЕЛЕКТОР!
    objs.append(make_box("Interior_Shifter_ChromeBezel", size=(0.105, 0.205, 0.014),
                         location=(0.0, 0.255, 0.578), bevel=0.004,
                         mat_name="chrome", col=col, parent=root_parent))
    objs.append(make_box("Interior_Shifter_GatePlate", size=(0.088, 0.186, 0.012),
                         location=(0.0, 0.255, 0.582), bevel=0.002,
                         mat_name="gloss_black", col=col, parent=root_parent))
    # Зигзагообразная прорезь «лесенки» Mercedes PRND4321
    gate_pts = [(-0.014, 0.325, 0.589), (0.012, 0.305, 0.589), (0.012, 0.275, 0.589),
                (-0.012, 0.245, 0.589), (-0.012, 0.205, 0.589), (0.010, 0.185, 0.589)]
    objs.append(make_tube_along_points("Interior_Shifter_ZigZagSlot", gate_pts, radius=0.0045,
                                       segments=6, samples=12, mat_name="trim_black_matte",
                                       col=col, parent=root_parent))
    # Хромированный шток селектора 5-АКПП + эргономичная деревянно-кожаная рукоятка Mercedes!
    objs.append(make_cylinder("Interior_Shifter_ChromeRod", radius=0.0065, depth=0.115, segments=14,
                              axis="Z", location=(-0.008, 0.270, 0.635), rotation=(-0.08, 0.0, 0.0),
                              mat_name="chrome", col=col, parent=root_parent))
    knob = make_box("Interior_Shifter_WurzelnussKnob", size=(0.044, 0.056, 0.072),
                    location=(-0.008, 0.264, 0.708), rotation=(-0.08, 0.0, 0.0), bevel=0.014, bevel_segs=3,
                    mat_name="wood_wurzelnuss", col=col, parent=root_parent)
    assign_planar_uv(knob.data, axis="Z")
    objs.append(knob)

    # Клавиши 4 стеклоподъёмников, регулировки зеркал и красная кнопка аварийки НА ЦЕНТРАЛЬНОЙ КОНСОЛИ (классика W140!)
    for idx_w, (xw, yw) in enumerate([(-0.078, 0.295), (0.078, 0.295), (-0.078, 0.215), (0.078, 0.215)]):
        objs.append(make_box(f"Interior_Console_WindowSwitch_{idx_w+1}", size=(0.022, 0.036, 0.014),
                             location=(xw, yw, 0.580), bevel=0.002,
                             mat_name="trim_black_matte", col=col, parent=root_parent))
    objs.append(make_box("Interior_Console_HazardButton", size=(0.028, 0.024, 0.014),
                         location=(0.0, 0.415, 0.580), bevel=0.003,
                         mat_name="badge_red", col=col, parent=root_parent))
    objs.append(make_box("Interior_Console_MirrorJoystick", size=(0.026, 0.026, 0.016),
                         location=(-0.072, 0.135, 0.580), bevel=0.004,
                         mat_name="trim_black_matte", col=col, parent=root_parent))

    # Широкий двухъярусный кожаный подлокотник-бокс W140 с деревянной шторкой-роллетой!
    rol = make_box("Interior_Console_RolltopBox", size=(0.175, 0.155, 0.022),
                   location=(0.0, 0.035, 0.576), bevel=0.006,
                   mat_name="wood_wurzelnuss", col=col, parent=root_parent)
    assign_planar_uv(rol.data, axis="Z")
    objs.append(rol)
    arm_b = make_box("Interior_CenterArmrest_Base", size=(0.225, 0.42, 0.165),
                     location=(0.0, -0.26, 0.578), bevel=0.024, bevel_segs=3,
                     mat_name="champignon_plastic", col=col, parent=root_parent)
    add_subsurf(arm_b, 1, 1)
    objs.append(arm_b)
    arm_l = make_box("Interior_CenterArmrest_LeatherLid", size=(0.235, 0.435, 0.056),
                     location=(0.0, -0.24, 0.678), bevel=0.020, bevel_segs=3,
                     mat_name="champignon_leather", col=col, parent=root_parent)
    add_subsurf(arm_l, 1, 2)
    objs.append(arm_l)

    # Задние дефлекторы обдува и климат-регулятор для пассажиров S-Class!
    objs.append(make_box("Interior_RearCenter_AirVents", size=(0.165, 0.024, 0.082),
                         location=(0.0, -0.485, 0.565), bevel=0.005,
                         mat_name="trim_black_matte", col=col, parent=root_parent))

    return objs


def _build_steering_and_pedals_w140(col, root_parent):
    """
    4-СПИЦЕВЫЙ КОЖАНО-ДЕРЕВЯННЫЙ РУЛЬ MERCEDES-BENZ W140 С 3D-ЗВЕЗДОЙ + ПЕДАЛЬНЫЙ УЗЕЛ АКПП
    (включая фирменную 4-ю педаль ножного стояночного тормоза Mercedes слева!):
    """
    objs = []
    objs.append(make_cylinder("Interior_Steering_ColumnShroud", radius=0.048, depth=0.185, segments=22,
                              axis="Y", location=(-0.390, 0.550, 0.788), rotation=(-0.34, 0.0, 0.0),
                              bevel=0.008, mat_name="interior_dash_top", col=col, parent=root_parent))
    objs.append(make_cylinder("Interior_Steering_UpperShaft", radius=0.015, depth=0.115, segments=16,
                              axis="Y", location=(-0.390, 0.502, 0.805), rotation=(-0.36, 0.0, 0.0),
                              mat_name="forged_steel", col=col, parent=root_parent))
    # Классический ЕДИНЫЙ левый подрулевой переключатель Mercedes + верхний рычажок Tempomat (круиз-контроль)!
    objs.append(make_box("Interior_MB_ComboStalk_L", size=(0.125, 0.016, 0.018),
                         location=(-0.390 - 0.100, 0.506, 0.812),
                         rotation=(0.0, 0.10, 0.0), bevel=0.005,
                         mat_name="trim_black_matte", col=col, parent=root_parent))
    objs.append(make_box("Interior_MB_TempomatStalk_L", size=(0.095, 0.011, 0.012),
                         location=(-0.390 - 0.088, 0.508, 0.844),
                         rotation=(0.0, 0.22, 0.0), bevel=0.004,
                         mat_name="trim_black_matte", col=col, parent=root_parent))

    # Пивот 4-спицевого кожано-деревянного руля Mercedes W140 (вращается 15:1 с steer_angle_deg!)
    sw_piv = make_empty("SteeringWheel_Pivot", location=(-0.390, 0.432, 0.830),
                        rotation=(-0.36, 0.0, 0.0), col=col, parent=root_parent, size=0.10)
    r_wheel = 0.196  # Солидный диаметр руля W140 (Ø392 мм!)

    # Разделяем обод руля на 2 материала в одном замкнутом торе: полированный корень ореха Wurzelnuss
    # СВЕРХУ (35°..145°) и СНИЗУ (225°..315°), и благородная чёрная кожа по бокам!
    n_ring_u = 48
    n_ring_v = 14
    bm_rim = bmesh.new()
    rim_verts = []
    for iu in range(n_ring_u):
        a = 2.0 * math.pi * iu / n_ring_u
        ca, sa = math.cos(a), math.sin(a)
        center = Vector((r_wheel * ca, 0.0, r_wheel * sa))
        rad_v = Vector((ca, 0.0, sa))
        norm_v = Vector((0.0, 1.0, 0.0))
        sec = []
        for iv in range(n_ring_v):
            b = 2.0 * math.pi * iv / n_ring_v
            pt = center + (rad_v * math.cos(b) + norm_v * math.sin(b)) * 0.0185
            sec.append(bm_rim.verts.new(pt))
        rim_verts.append(sec)
    for iu in range(n_ring_u):
        iu2 = (iu + 1) % n_ring_u
        ang_deg = (iu + 0.5) * (360.0 / n_ring_u)
        is_wood = (38.0 <= ang_deg <= 142.0) or (228.0 <= ang_deg <= 312.0)
        for iv in range(n_ring_v):
            iv2 = (iv + 1) % n_ring_v
            f = bm_rim.faces.new((rim_verts[iu][iv], rim_verts[iu2][iv], rim_verts[iu2][iv2], rim_verts[iu][iv2]))
            f.material_index = 1 if is_wood else 0
    bmesh.ops.recalc_face_normals(bm_rim, faces=bm_rim.faces)
    m_rim = bpy.data.meshes.new("SteeringWheel_Rim_WoodLeather")
    bm_rim.to_mesh(m_rim)
    bm_rim.free()
    set_smooth(m_rim)
    rim_o = bpy.data.objects.new("SteeringWheel_Rim_WoodLeather", m_rim)
    rim_o.data.materials.append(get_material("black_leather"))
    rim_o.data.materials.append(get_material("wood_wurzelnuss"))
    assign_planar_uv(m_rim, axis="Y")
    col.objects.link(rim_o)
    rim_o.parent = sw_piv
    objs.append(rim_o)

    # 4 массивные классические спицы руля Mercedes W140
    spokes_4 = [
        ((-0.184, 0.0,  0.008), "UpperL"),
        (( 0.184, 0.0,  0.008), "UpperR"),
        ((-0.106, 0.0, -0.156), "LowerL"),
        (( 0.106, 0.0, -0.156), "LowerR"),
    ]
    for (p_end, sp_tag) in spokes_4:
        objs.append(make_tube_along_points(f"SteeringWheel_Spoke_{sp_tag}",
                                           [(0.0, 0.012, -0.006),
                                            (p_end[0] * 0.55, 0.005, p_end[2] * 0.55),
                                            p_end],
                                           radius=0.023 if "Upper" in sp_tag else 0.019,
                                           segments=12, samples=10, mat_name="interior_dash_top",
                                           col=col, parent=sw_piv))

    # Крупная фирменная подушка Airbag W140 + ОБЪЁМНАЯ ХРОМИРОВАННАЯ 3D-ЗВЕЗДА MERCEDES ПО ЦЕНТРУ!
    bm_ab = bmesh.new()
    bmesh.ops.create_uvsphere(bm_ab, u_segments=28, v_segments=16, radius=1.0)
    for v in bm_ab.verts:
        vx, vy, vz = v.co.x, v.co.y, v.co.z
        t_z = (vz + 1.0) * 0.5
        vx *= (0.076 + 0.026 * t_z)
        vz = vz * 0.074 - 0.004
        vy = vy * 0.028 + 0.006
        if vy < -0.017:
            vy = -0.017 - 0.005 * (1.0 - min(1.0, (vx / 0.086) ** 2 + (vz / 0.074) ** 2))
        v.co = Vector((vx, vy, vz))
    objs.append(create_mesh_object("SteeringWheel_AirbagPad", bm_ab, mat_name="interior_dash_top",
                                   col=col, parent=sw_piv, smooth=True))

    objs.append(build_mb_star_3d(
        "SteeringWheel_MB_Star3D", radius=0.029, thickness=0.006, axis="Y",
        location=(0.0, -0.022, 0.000), rotation=(0.0, 0.0, 0.0),
        col=col, parent=sw_piv, include_ring=True, ring_ratio=0.115
    ))

    # Педальный узел Mercedes-Benz АКПП: ножной стояночный тормоз (слева!) + широкая педаль тормоза + напольный газ!
    objs.append(make_box("Pedal_FootParkBrake_Arm", size=(0.014, 0.020, 0.165),
                         location=(-0.615, 0.875, 0.525), rotation=(-0.22, 0.0, 0.0), bevel=0.003,
                         mat_name="forged_steel", col=col, parent=root_parent))
    objs.append(make_box("Pedal_FootParkBrake_Pad", size=(0.048, 0.016, 0.052),
                         location=(-0.615, 0.855, 0.445), rotation=(0.45, 0.0, 0.0), bevel=0.004,
                         mat_name="rubber_black", col=col, parent=root_parent))

    objs.append(make_box("Pedal_AT_Brake_Arm", size=(0.016, 0.022, 0.225),
                         location=(-0.410, 0.875, 0.495), rotation=(-0.22, 0.0, 0.0), bevel=0.003,
                         mat_name="forged_steel", col=col, parent=root_parent))
    objs.append(make_box("Pedal_AT_Brake_WidePad", size=(0.112, 0.016, 0.068),
                         location=(-0.410, 0.852, 0.395), rotation=(0.45, 0.0, 0.0), bevel=0.004,
                         mat_name="rubber_black", col=col, parent=root_parent))

    objs.append(make_box("Pedal_Accelerator_FloorMounted", size=(0.048, 0.020, 0.220),
                         location=(-0.275, 0.855, 0.375), rotation=(0.55, 0.0, 0.0), bevel=0.005,
                         mat_name="rubber_black", col=col, parent=root_parent))

    return objs, sw_piv


def _build_seats_sclass_w140(col, root_parent):
    """5 широких королевских кожаных кресел Mercedes-Benz S-Class W140 (5 подголовников на хром-штырях!)."""
    objs = []

    # 1. Передние королевские кресла S-Class W140 (водитель L и пассажир R)
    for side, tag in [(-1, "Driver_L"), (1, "Pass_R")]:
        sx = side * 0.395
        sy = -0.115
        for dx_r in [-0.21, 0.21]:
            objs.append(make_box(f"Seat_{tag}_Rail_{'In' if dx_r*side<0 else 'Out'}",
                                 size=(0.032, 0.46, 0.038), location=(sx + dx_r, sy + 0.02, 0.260),
                                 mat_name="chassis_black", col=col, parent=root_parent))
        base_t = make_box(f"Seat_{tag}_BaseTrim", size=(0.55, 0.49, 0.095),
                          location=(sx, sy + 0.04, 0.336), bevel=0.022, bevel_segs=3,
                          mat_name="champignon_plastic", col=col, parent=root_parent)
        add_subsurf(base_t, 1, 1)
        objs.append(base_t)

        objs.append(_make_closed_sculpted_cushion(
            f"Seat_{tag}_Cushion_Sculpted",
            width=0.565, length=0.525, height=0.116, bolster_h=0.052, bolster_w=0.31,
            pleats=5, location=(sx, sy + 0.04, 0.420), rotation=(0.10, 0.0, 0.0),
            col=col, parent=root_parent, is_backrest=False
        ))
        for dx_h in [-0.240, 0.240]:
            objs.append(make_box(f"Seat_{tag}_ReclineHinge_{'L' if dx_h<0 else 'R'}", size=(0.028, 0.118, 0.140),
                                 location=(sx + dx_h, sy - 0.180, 0.432), bevel=0.005,
                                 mat_name="champignon_plastic", col=col, parent=root_parent))
        objs.append(_make_closed_sculpted_cushion(
            f"Seat_{tag}_Backrest_Sculpted",
            width=0.555, length=0.660, height=0.128, bolster_h=0.062, bolster_w=0.31,
            pleats=5, location=(sx, sy - 0.225, 0.742), rotation=(-math.pi / 2.0 + 0.22, 0.0, 0.0),
            col=col, parent=root_parent, is_backrest=True
        ))
        # Подголовник S-Class W140 на 2 хромированных штырях
        for dx_h in [-0.076, 0.076]:
            objs.append(make_cylinder(f"Seat_{tag}_HeadrestGuide_{'L' if dx_h<0 else 'R'}",
                                      radius=0.013, depth=0.028, segments=14, axis="Z",
                                      location=(sx + dx_h, sy - 0.296, 1.052), rotation=(0.22, 0.0, 0.0),
                                      mat_name="champignon_plastic", col=col, parent=root_parent))
            objs.append(make_cylinder(f"Seat_{tag}_HeadrestPost_{'L' if dx_h<0 else 'R'}",
                                      radius=0.0060, depth=0.180, segments=14, axis="Z",
                                      location=(sx + dx_h, sy - 0.308, 1.098), rotation=(0.22, 0.0, 0.0),
                                      mat_name="chrome", col=col, parent=root_parent))
        objs.append(_make_closed_sculpted_cushion(
            f"Seat_{tag}_Headrest_Sculpted",
            width=0.235, length=0.148, height=0.096, bolster_h=0.012, bolster_w=0.25,
            pleats=0, location=(sx, sy - 0.320, 1.164), rotation=(-math.pi / 2.0 + 0.16, 0.0, 0.0),
            mat_outer="champignon_leather", mat_center="champignon_leather",
            col=col, parent=root_parent, is_backrest=True
        ))
        objs.append(make_box(f"Seat_{tag}_BeltBuckle", size=(0.026, 0.052, 0.068),
                             location=(sx - side * 0.255, sy - 0.09, 0.455), rotation=(0.28, 0.0, 0.0),
                             bevel=0.005, mat_name="trim_black_matte", col=col, parent=root_parent))
        objs.append(make_box(f"Seat_{tag}_BeltBuckle_RedBtn", size=(0.020, 0.020, 0.016),
                             location=(sx - side * 0.255, sy - 0.078, 0.486),
                             mat_name="badge_red", col=col, parent=root_parent))

    # 2. Царственный широкий задний диван Mercedes-Benz W140 (колёсная база 3.040 м -> Y = -1.16!)
    yr_s = -1.16
    rb_obj = _make_closed_sculpted_cushion(
        "RearSeat_BenchCushion_Sculpted",
        width=1.34, length=0.52, height=0.148, bolster_h=0.034, bolster_w=0.22,
        pleats=4, location=(0.0, yr_s + 0.06, 0.506), rotation=(0.10, 0.0, 0.0),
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
        width=1.32, length=0.55, height=0.132, bolster_h=0.040, bolster_w=0.22,
        pleats=4, location=(0.0, yr_s - 0.250, 0.802), rotation=(-math.pi / 2.0 + 0.25, 0.0, 0.0),
        col=col, parent=root_parent, is_backrest=True
    ))
    objs.append(_make_closed_sculpted_cushion(
        "RearSeat_CenterArmrest_Folded",
        width=0.27, length=0.37, height=0.058, bolster_h=0.008, bolster_w=0.20,
        pleats=0, location=(0.0, yr_s - 0.155, 0.768), rotation=(-math.pi / 2.0 + 0.25, 0.0, 0.0),
        mat_outer="champignon_leather", mat_center="champignon_leather",
        col=col, parent=root_parent, is_backrest=True
    ))
    # 3 задних подголовника W140 на хромированных штырях (итого ровно 5 подголовников!)
    for xh, htag in [(-0.42, "L"), (0.0, "C"), (0.42, "R")]:
        for dx_p, pside in [(-0.062, "L"), (0.062, "R")]:
            objs.append(make_cylinder(f"RearSeat_HeadrestGuide_{htag}_{pside}", radius=0.011, depth=0.024,
                                      segments=14, axis="Z", location=(xh + dx_p, yr_s - 0.314, 1.056),
                                      rotation=(0.25, 0.0, 0.0), mat_name="champignon_plastic",
                                      col=col, parent=root_parent))
            objs.append(make_cylinder(f"RearSeat_HeadrestPost_{htag}_{pside}", radius=0.0054, depth=0.155,
                                      segments=12, axis="Z", location=(xh + dx_p, yr_s - 0.324, 1.084),
                                      rotation=(0.25, 0.0, 0.0), mat_name="chrome",
                                      col=col, parent=root_parent))
        objs.append(_make_closed_sculpted_cushion(
            f"RearSeat_Headrest_{htag}",
            width=0.215, length=0.128, height=0.084, bolster_h=0.008, bolster_w=0.25,
            pleats=0, location=(xh, yr_s - 0.334, 1.132), rotation=(-math.pi / 2.0 + 0.20, 0.0, 0.0),
            mat_outer="champignon_leather", mat_center="champignon_leather",
            col=col, parent=root_parent, is_backrest=True
        ))
    for side, tag in [(-1, "L"), (1, "R")]:
        sb_o = make_box(f"RearSeat_SideBolster_Fixed_{tag}", size=(0.085, 0.170, 0.32),
                        location=(side * 0.658, yr_s - 0.235, 0.785), rotation=(0.24, 0.0, 0.0),
                        bevel=0.022, bevel_segs=3, mat_name="champignon_leather", col=col, parent=root_parent)
        add_subsurf(sb_o, 1, 1)
        objs.append(sb_o)

    # Задняя полка W140 (с аптечкой Mercedes по центру и 2 решётками сабвуферов Bose!)
    objs.append(make_box("Interior_RearParcelShelf", size=(1.26, 0.32, 0.024),
                         location=(0.0, -1.60, 0.948), bevel=0.008,
                         mat_name="champignon_carpet", col=col, parent=root_parent))
    objs.append(make_box("Interior_FirstAidKit_Cover", size=(0.26, 0.15, 0.012),
                         location=(0.0, -1.56, 0.964), bevel=0.004,
                         mat_name="champignon_plastic", col=col, parent=root_parent))

    return objs


def _build_carpet_headliner_pillars_trunk_w140(col, root_parent):
    """Ковролин, 4 коврика, потолок, плафон, зеркало, ремни и глубокий багажник W140 с запаской 8-Loch!"""
    objs = []

    x_cp_frac = [-1.0, -0.87, -0.63, -0.34, -0.25, -0.18, -0.10, 0.0, 0.10, 0.18, 0.25, 0.34, 0.63, 0.87, 1.0]
    g_carp = []
    for iy in range(30):
        y = -1.40 + (1.015 - (-1.40)) * iy / 29.0
        hw_c = 0.78 if y > -1.02 else (0.78 - 0.14 * min(1.0, (-1.02 - y) / 0.34))
        g_carp.append([Vector((uf * hw_c, y, BS.eval_floorpan_z(uf * hw_c, y) + 0.036)) for uf in x_cp_frac])
    objs.append(create_mesh_object("Interior_Floor_Carpet_Sculpted", build_grid_bmesh(g_carp),
                                   mat_name="champignon_carpet", col=col, parent=root_parent, smooth=True))

    for (mx, my, ln, mtag) in [(-0.47, 0.42, 0.48, "FL"), (0.47, 0.42, 0.48, "FR"),
                               (-0.47, -0.56, 0.46, "RL"), (0.47, -0.56, 0.46, "RR")]:
        z_mat = BS.eval_floorpan_z(mx, my) + 0.039
        objs.append(make_box(f"Interior_FloorMat_Velour_{mtag}", size=(0.44, ln, 0.008),
                             location=(mx, my, z_mat), bevel=0.018, bevel_segs=3,
                             mat_name="champignon_leather", col=col, parent=root_parent))
        if mtag == "FL":
            objs.append(make_box("Interior_FloorMat_HeelPad_FL", size=(0.20, 0.14, 0.004),
                                 location=(mx + 0.04, my + 0.10, z_mat + 0.005), bevel=0.006,
                                 mat_name="champignon_carpet", col=col, parent=root_parent))

    # Потолок салона вокруг выреза люка (X in [-0.38, 0.38], Y in [-0.36, +0.04])
    for (y0, y1, x0, x1, htag) in [
        ( 0.04,  0.21, -0.63,  0.63, "Front"),
        (-0.98, -0.36, -0.63,  0.63, "Rear"),
        (-0.36,  0.04, -0.63, -0.38, "SideL"),
        (-0.36,  0.04,  0.38,  0.63, "SideR"),
    ]:
        g_hl = [[Vector((x0 + (x1 - x0) * ix / 7.0, y0 + (y1 - y0) * iy / 5.0,
                         BS.eval_roof_z(x0 + (x1 - x0) * ix / 7.0, y0 + (y1 - y0) * iy / 5.0) - 0.028))
                 for ix in range(8)] for iy in range(6)]
        objs.append(create_mesh_object(f"Interior_Headliner_{htag}", build_grid_bmesh(g_hl),
                                       mat_name="champignon_headliner", col=col, parent=root_parent, smooth=True))

    objs.append(make_box("Interior_DomeLight_Console", size=(0.185, 0.115, 0.024),
                         location=(0.0, 0.130, 1.402), bevel=0.006,
                         mat_name="champignon_plastic", col=col, parent=root_parent))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Interior_SunVisor_Mount_{tag}", size=(0.024, 0.032, 0.044),
                             location=(side * 0.46, 0.188, 1.400), bevel=0.004,
                             mat_name="champignon_plastic", col=col, parent=root_parent))
        objs.append(make_box(f"Interior_SunVisor_{tag}", size=(0.36, 0.128, 0.016),
                             location=(side * 0.32, 0.212, 1.374), rotation=(-0.32, 0.0, 0.0), bevel=0.007,
                             mat_name="champignon_headliner", col=col, parent=root_parent))
        objs.append(make_box(f"Interior_Seatbelt_Strap_{tag}", size=(0.006, 0.044, 0.88),
                             location=(side * 0.708, S.Y_B_PILLAR - 0.015, 0.805),
                             rotation=(0.0, -side * 0.18, 0.0), mat_name="seatbelt_champignon",
                             col=col, parent=root_parent))
        objs.append(make_box(f"Interior_BPillar_Trim_{tag}", size=(0.028, 0.095, 0.92),
                             location=(side * 0.722, S.Y_B_PILLAR, 0.838),
                             rotation=(0.0, -side * 0.18, 0.0), bevel=0.009,
                             mat_name="champignon_plastic", col=col, parent=root_parent))

    objs.append(make_tube_along_points("Interior_RearView_MirrorStalk",
                                       [(0.0, 0.175, 1.408), (0.0, 0.285, 1.368), (0.0, 0.355, 1.305)],
                                       radius=0.007, segments=10, samples=10, mat_name="trim_black_matte",
                                       col=col, parent=root_parent))
    objs.append(make_box("Interior_RearView_Mirror", size=(0.236, 0.032, 0.058),
                         location=(0.0, 0.355, 1.285), bevel=0.012,
                         mat_name="trim_black_matte", col=col, parent=root_parent))
    objs.append(make_box("Interior_RearView_MirrorGlass", size=(0.218, 0.004, 0.048),
                         location=(0.0, 0.338, 1.285), mat_name="mirror_chrome",
                         col=col, parent=root_parent))

    # 3. ГЛУБОКИЙ БАГАЖНИК MERCEDES-BENZ W140 (525 л, Y = -1.64 .. -2.50) с запаской Gullideckel 8-Loch!
    objs.append(make_box("Trunk_Liftable_FloorCarpet", size=(1.26, 0.80, 0.018),
                         location=(0.0, -2.07, 0.514), bevel=0.006,
                         mat_name="trunk_carpet", col=col, parent=root_parent))
    objs.append(make_box("Trunk_Floor_LiftHandle", size=(0.094, 0.036, 0.008),
                         location=(0.0, -2.42, 0.526), bevel=0.002,
                         mat_name="trim_black_matte", col=col, parent=root_parent))
    for tx_l in [-0.50, 0.50]:
        for ty_l in [-1.76, -2.38]:
            objs.append(make_box(f"Trunk_TieDownLoop_{int(tx_l*10)}_{int(ty_l*10)}", size=(0.032, 0.024, 0.010),
                                 location=(tx_l, ty_l, 0.526), bevel=0.002,
                                 mat_name="chrome", col=col, parent=root_parent))
    objs.append(make_box("Trunk_FrontBulkhead_Carpet", size=(1.28, 0.026, 0.44),
                         location=(0.0, -1.655, 0.722), bevel=0.008,
                         mat_name="trunk_carpet", col=col, parent=root_parent))
    objs.append(make_box("Trunk_UpperDeck_Carpet", size=(1.28, 0.24, 0.016),
                         location=(0.0, -1.76, 0.935), bevel=0.004,
                         mat_name="trunk_carpet", col=col, parent=root_parent))
    objs.append(make_box("Trunk_RearWall_Carpet", size=(1.12, 0.022, 0.125),
                         location=(0.0, -2.478, 0.555), bevel=0.004,
                         mat_name="trunk_carpet", col=col, parent=root_parent))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Trunk_SideCarpet_{tag}", size=(0.026, 0.76, 0.435),
                             location=(side * 0.625, -2.04, 0.715), bevel=0.008,
                             mat_name="trunk_carpet", col=col, parent=root_parent))
        # Верхняя отбортовка обивки багажника до стыка с водостоком крыла (строго внутри крыла, Y=-1.67..-2.37)
        objs.append(make_box(f"Trunk_SideWing_TopLiner_{tag}", size=(0.110, 0.70, 0.022),
                             location=(side * 0.670, -2.02, 0.922), bevel=0.005,
                             mat_name="trunk_carpet", col=col, parent=root_parent))
        # Слева — CD-чейнджер Becker Silverstone; справа — отсек АКБ 100 А·ч и пневмонасоса PSE!
        objs.append(make_box(f"Trunk_SideCompartment_{tag}", size=(0.020, 0.29, 0.23),
                             location=(side * 0.606, -2.14, 0.678), bevel=0.005,
                             mat_name="interior_dash_top", col=col, parent=root_parent))
        objs.append(make_box(f"Trunk_WheelArch_InnerCover_{tag}", size=(0.11, 0.28, 0.24),
                             location=(side * 0.576, -1.78, 0.618), bevel=0.025,
                             mat_name="trunk_carpet", col=col, parent=root_parent))

    # Инструментальный пенал и домкрат внутри обода полноразмерной запаски 8-Loch (Y = -2.10, Z = 0.30)
    objs.append(make_cylinder("Trunk_ToolKit_FoamTray", radius=0.145, depth=0.055, segments=24,
                              axis="Z", location=(0.0, -2.10, 0.300), bevel=0.008,
                              mat_name="trim_black_matte", col=col, parent=root_parent))
    objs.append(make_box("Trunk_Scissor_Jack", size=(0.180, 0.058, 0.036),
                         location=(0.0, -2.10, 0.318), bevel=0.004,
                         mat_name="forged_steel", col=col, parent=root_parent))

    return objs


def build_interior_w140(root_parent):
    col = get_or_create_collection("09_Interior_W140_SClass")
    _build_dashboard_and_console_w140(col, root_parent)
    _, sw_piv = _build_steering_and_pedals_w140(col, root_parent)
    _build_seats_sclass_w140(col, root_parent)
    _build_carpet_headliner_pillars_trunk_w140(col, root_parent)
    return sw_piv
