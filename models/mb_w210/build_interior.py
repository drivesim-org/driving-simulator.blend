# -*- coding: utf-8 -*-
"""
Бизнес-салон Mercedes-Benz E-Class W210 (1999 Facelift / Mopf · Elegance/Avantgarde):
- Двухцветное скульптурное торпедо W210 (антрацит + Quarz Beige) с широкими вставками
  глянцевого капового ореха Wurzelnuss от двери до двери;
- Обновлённая приборка Mopf 1999 с 3 хромированными кольцами и центральным янтарным БК ('E 270 CDI · 170 PS');
- 4-СПИЦЕВЫЙ МУЛЬТИРУЛЬ MERCEDES MOPF 1999 с кнопками управления БК/аудио на спицах
  и объёмной хромированной 3D трёхлучевой звездой Mercedes по центру!
- Фирменный один левый подрулевой переключатель + рычажок круиз-контроля TEMPOMAT;
- Педальный узел 6-МКПП: сцепление, тормоз, напольная педаль газа Mercedes + 4-я педаль ножного ручника!;
- Центральная консоль в дереве Wurzelnuss: 2 дефлектора, цифровой 2-зонный климат THERMOTRONIC (21.5°C),
  2-DIN навигация Mercedes-Benz COMAND 2.0 (Штутгарт!), кнопки ESP/аварийки, рычаг 6-МКПП
  и блок 4 клавиш стеклоподъёмников + джойстик зеркал вокруг кулисы КПП (фишка W210!);
- 5 комфортных кожаных кресел с перфорацией, 5 регулируемых подголовников на хромированных штырях,
  задний подлокотник, ковролин строго по BS.eval_floorpan_z(+22 мм), потолок с вырезом люка и глубокий багажник!
"""

import math
import bpy
import bmesh
from mathutils import Vector

import specs as S
import body_surface as BS
from build_body import make_mercedes_star_3d
from materials import get_material
from geom_utils import (
    get_or_create_collection, make_empty, create_mesh_object, build_grid_bmesh,
    make_box, make_cylinder, make_hollow_cylinder, make_tube_along_points,
    assign_planar_uv, add_subsurf, set_smooth,
)


def _make_closed_sculpted_cushion(name, width, length, height, bolster_h, bolster_w,
                                  pleats=5, location=(0, 0, 0), rotation=(0, 0, 0),
                                  mat_outer="quarz_leather", mat_center="quarz_leather_perf",
                                  col=None, parent=None, is_backrest=False):
    """Единая замкнутая анатомическая подушка/спинка кресла Mercedes W210 (кожа + перфорация по центру)."""
    bm = bmesh.new()
    nu, nv = 18, 14

    def surf_pt(u, v, top_side=True):
        taper = 1.0 - 0.07 * (max(0.0, v) ** 1.6) if is_backrest else (1.0 - 0.04 * (v * v))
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
            else:
                if pleats > 0 and av < 0.78:
                    pv = ((v + 0.78) / 1.56) * pleats
                    z += 0.008 * (abs(math.sin(pv * math.pi)) ** 0.55) - 0.006
            if is_backrest:
                z += 0.015 * math.exp(-((v + 0.30) / 0.45) ** 2) * (1.0 - 0.5 * au * au)
            else:
                z += 0.012 * max(0.0, v) * (1.0 - 0.4 * au * au)
        else:
            z = -(height * 0.5) * edge_fade
        return Vector((x, y, z))

    top_v = [[None] * nv for _ in range(nu)]
    bot_v = [[None] * nv for _ in range(nu)]
    for i in range(nu):
        u = -1.0 + 2.0 * i / (nu - 1)
        for j in range(nv):
            v = -1.0 + 2.0 * j / (nv - 1)
            if i in (0, nu - 1) or j in (0, nv - 1):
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
            in_center = (abs(u_mid) < u_in * 0.96) and (-0.76 < v_mid < (0.64 if is_backrest else 0.74))
            ft.material_index = 1 if in_center else 0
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


def _build_dashboard_console_steering_w210(col, root_parent):
    """Торпедо W210 Mopf, дерево Wurzelnuss, приборка Mopf, COMAND 2.0, THERMOTRONIC, 4-спиц. мультируль!"""
    objs = []
    # Продольный сдвиг салона W210 (основание лобового Y_COWL = 0.755 -> торпедо Y = 0.42 .. 0.74!)
    dy_sh = -0.115

    # 1. ЕДИНОЕ ДВУХЦВЕТНОЕ СКУЛЬПТУРНОЕ ТОРПЕДО W210 (антрацит верх + Quarz Beige низ)
    u_vals = [-1.0, -0.992, -0.975, -0.94] + [-0.88 + 1.76 * k / 23.0 for k in range(24)] + [0.94, 0.975, 0.992, 1.0]
    nx = len(u_vals)
    prof_base = [
        (0.850 + dy_sh, 0.878),
        (0.808 + dy_sh, 0.892),
        (0.678 + dy_sh, 0.886),
        (0.555 + dy_sh, 0.858),
        (0.528 + dy_sh, 0.802),
        (0.530 + dy_sh, 0.748),
        (0.532 + dy_sh, 0.738),
        (0.536 + dy_sh, 0.726),
        (0.560 + dy_sh, 0.560),
        (0.715 + dy_sh, 0.512),
        (0.850 + dy_sh, 0.550),
    ]
    bm_d = bmesh.new()
    rings = []
    for u in u_vals:
        x = u * 0.748
        y_arch = -0.022 * (u * u)
        hood_env = 0.0
        if -0.56 < x < -0.17:
            hood_env = math.sin(((x + 0.56) / 0.39) * math.pi) ** 0.70
        ring = []
        for ip, (py, pz) in enumerate(prof_base):
            yy = py + y_arch
            zz = pz
            if ip in (2, 3):
                zz += 0.082 * hood_env
                if ip == 3:
                    yy -= 0.036 * hood_env
            elif ip in (4, 5):
                yy += 0.110 * hood_env
                zz += 0.016 * hood_env
            ring.append(bm_d.verts.new((x, yy, zz)))
        rings.append(ring)

    n_p = len(prof_base)
    for ix in range(nx - 1):
        for ip in range(n_p):
            ip2 = (ip + 1) % n_p
            f = bm_d.faces.new((rings[ix][ip], rings[ix + 1][ip], rings[ix + 1][ip2], rings[ix][ip2]))
            f.material_index = 1 if (6 <= ip <= 9) else 0

    for end_idx, rev in [(0, True), (nx - 1, False)]:
        x_end = u_vals[end_idx] * 0.748
        c_top = bm_d.verts.new((x_end, 0.740 + dy_sh, 0.810))
        c_bot = bm_d.verts.new((x_end, 0.740 + dy_sh, 0.645))
        r_e = rings[end_idx]
        for ip in range(n_p):
            ip2 = (ip + 1) % n_p
            c_v = c_bot if (6 <= ip <= 9) else c_top
            ft = bm_d.faces.new((r_e[ip2], r_e[ip], c_v) if rev else (r_e[ip], r_e[ip2], c_v))
            ft.material_index = 1 if (6 <= ip <= 9) else 0
        bm_d.faces.new((r_e[6], c_top, c_bot) if not rev else (c_bot, c_top, r_e[6])).material_index = 0
        bm_d.faces.new((r_e[10], c_bot, c_top) if not rev else (c_top, c_bot, r_e[10])).material_index = 0

    bmesh.ops.recalc_face_normals(bm_d, faces=bm_d.faces)
    m_dash = bpy.data.meshes.new("Interior_Dashboard_W210")
    bm_d.to_mesh(m_dash)
    bm_d.free()
    set_smooth(m_dash)
    dash_o = bpy.data.objects.new("Interior_Dashboard_W210", m_dash)
    dash_o.data.materials.append(get_material("interior_dash_top"))
    dash_o.data.materials.append(get_material("quarz_plastic"))
    col.objects.link(dash_o)
    dash_o.parent = root_parent
    add_subsurf(dash_o, 1, 1)
    objs.append(dash_o)

    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Interior_Dash_FuseCover_{tag}", size=(0.012, 0.28, 0.22),
                             location=(side * 0.750, 0.720 + dy_sh, 0.705), bevel=0.006,
                             mat_name="interior_dash_top", col=col, parent=root_parent))

    # Широкие глянцевые деревянные полосы WURZELNUSS на торпедо (водитель + пассажир!) + ручка бардачка
    objs.append(make_box("Interior_Glovebox_Handle", size=(0.088, 0.016, 0.022),
                         location=(0.31, 0.530 + dy_sh, 0.688), bevel=0.005,
                         mat_name="chrome", col=col, parent=root_parent))
    for (x0, x1, wtag) in [(0.175, 0.718, "Pass"), (-0.718, -0.555, "Driver")]:
        g_wtr = []
        for dz, dy in [(-0.022, 0.002), (-0.022, -0.014), (0.022, -0.014), (0.022, 0.002)]:
            row = []
            for ix in range(10):
                xx = x0 + (x1 - x0) * ix / 9.0
                u_x = xx / 0.748
                yy = (0.532 + dy_sh) - 0.022 * (u_x * u_x) + dy
                row.append(Vector((xx, yy, 0.742 + dz)))
            g_wtr.append(row)
        wo = create_mesh_object(f"Interior_WoodTrim_Wurzelnuss_{wtag}", build_grid_bmesh(g_wtr, closed_u=True),
                                mat_name="wood_wurzelnuss", col=col, parent=root_parent, smooth=True, edge_split_deg=42.0)
        assign_planar_uv(wo.data, axis="Y")
        objs.append(wo)

    # Боковые и центральные дефлекторы обдува Mercedes W210
    for vx, vtag in [(-0.62, "L"), (0.62, "R")]:
        objs.append(make_box(f"Dash_SideVent_Frame_{vtag}", size=(0.095, 0.032, 0.068),
                             location=(vx, 0.538 + dy_sh, 0.800), bevel=0.004,
                             mat_name="interior_dash_top", col=col, parent=root_parent))
        for k in range(4):
            objs.append(make_box(f"Dash_SideVent_Vane_{vtag}_{k}", size=(0.082, 0.016, 0.004),
                                 location=(vx, 0.528 + dy_sh, 0.780 + k * 0.013),
                                 mat_name="trim_black_matte", col=col, parent=root_parent))

    # 2. ОБНОВЛЁННАЯ ПРИБОРКА W210 MOPF 1999 С 3 ХРОМ-КОЛЬЦАМИ И ЯНТАРНЫМ БК (полностью открыта в козырьке!)
    y_cl = 0.562 + dy_sh
    z_cl = 0.834
    cl_box = make_box("Cluster_Housing_W210", size=(0.336, 0.044, 0.126),
                      location=(-0.365, y_cl + 0.022, z_cl), rotation=(-0.18, 0.0, 0.0),
                      bevel=0.008, mat_name="interior_dash_top", col=col, parent=root_parent)
    objs.append(cl_box)
    cl_face = make_box("Cluster_Face_Mopf1999", size=(0.322, 0.006, 0.116),
                       location=(-0.365, y_cl - 0.002, z_cl), rotation=(-0.18, 0.0, 0.0),
                       mat_name="gauge_cluster", col=col, parent=root_parent)
    assign_planar_uv(cl_face.data, axis="Y", flip_x=False, flip_y=False)
    objs.append(cl_face)
    for dx_r, r_out_g, r_in_g, rtag in [(-0.104, 0.037, 0.0335, "Left"), (0.0, 0.052, 0.048, "Speedo"), (0.104, 0.037, 0.0335, "Tacho")]:
        objs.append(make_hollow_cylinder(f"Cluster_ChromeRing_{rtag}", r_outer=r_out_g, r_inner=r_in_g,
                                         depth=0.012, segments=32, axis="Y",
                                         location=(-0.365 + dx_r, y_cl - 0.008, z_cl - 0.002),
                                         rotation=(-0.18, 0.0, 0.0), mat_name="chrome", col=col, parent=root_parent))

    # Переключатель фар Mercedes слева от руля + рычажок сброса ножного стояночного тормоза!
    objs.append(make_cylinder("Dash_Headlight_Switch", radius=0.022, depth=0.020, segments=20,
                              axis="Y", location=(-0.605, 0.520 + dy_sh, 0.720), bevel=0.004,
                              mat_name="interior_dash_top", col=col, parent=root_parent))
    objs.append(make_box("Dash_ParkingBrake_ReleaseHandle", size=(0.048, 0.024, 0.022),
                         location=(-0.585, 0.525 + dy_sh, 0.655), bevel=0.004,
                         mat_name="trim_black_matte", col=col, parent=root_parent))

    # 3. ЦЕНТРАЛЬНАЯ КОНСОЛЬ MERCEDES W210 В ГЛЯНЦЕВОМ ДЕРЕВЕ WURZELNUSS!
    # Точная формула лицевой поверхности консоли (наклон rot_x = +0.14): y_front(z) = (0.542 + dy_sh) - 0.020 - (z - 0.665) * tan(0.14)
    def y_cc_face(z_val):
        return (0.542 + dy_sh) - 0.022 - (z_val - 0.665) * math.tan(0.14)

    w_cc = make_box("CenterConsole_WoodPanel_Wurzelnuss", size=(0.258, 0.042, 0.375),
                    location=(0.0, 0.542 + dy_sh, 0.665), rotation=(0.14, 0.0, 0.0),
                    bevel=0.010, mat_name="wood_wurzelnuss", col=col, parent=root_parent)
    assign_planar_uv(w_cc.data, axis="Y")
    objs.append(w_cc)
    # Пара широких центральных дефлекторов обдува сверху консоли (Z=0.812 — чётко поверх дерева!)
    objs.append(make_box("CenterConsole_AirVents_Housing", size=(0.228, 0.026, 0.054),
                         location=(0.0, y_cc_face(0.812) + 0.004, 0.812), rotation=(0.14, 0.0, 0.0),
                         bevel=0.005, mat_name="interior_dash_top", col=col, parent=root_parent))
    for sx_v in [-0.055, 0.055]:
        for k in range(3):
            zv = 0.800 + k * 0.012
            objs.append(make_box(f"CenterVent_Vane_{int(sx_v*100)}_{k}", size=(0.095, 0.014, 0.004),
                                 location=(sx_v, y_cc_face(zv) - 0.006, zv),
                                 mat_name="trim_black_matte", col=col, parent=root_parent))

    # Ряд кнопок Mercedes под дефлекторами (ESP OFF, аварийка, ЦЗ, подогревы — чётко поверх дерева!)
    for idx_b, (bx, m_b) in enumerate([(-0.088, "trim_black_matte"), (-0.052, "trim_black_matte"),
                                       (0.0, "badge_red"), (0.052, "trim_black_matte"), (0.088, "trim_black_matte")]):
        objs.append(make_box(f"CenterConsole_TopSwitch_{idx_b+1}", size=(0.026, 0.016, 0.018),
                             location=(bx, y_cc_face(0.768) - 0.003, 0.768), rotation=(0.14, 0.0, 0.0),
                             bevel=0.002, mat_name=m_b, col=col, parent=root_parent))

    # ЦИФРОВОЙ 2-ЗОННЫЙ КЛИМАТ-КОНТРОЛЬ MERCEDES-BENZ THERMOTRONIC (21.5°C | AUTO | 21.5°C)!
    th_o = make_box("CenterConsole_THERMOTRONIC_Unit", size=(0.214, 0.022, 0.072),
                    location=(0.0, y_cc_face(0.714) - 0.002, 0.714), rotation=(0.14, 0.0, 0.0),
                    bevel=0.004, mat_name="thermotronic_screen", col=col, parent=root_parent)
    assign_planar_uv(th_o.data, axis="Y", flip_x=False, flip_y=False)
    objs.append(th_o)

    # 2-DIN НАВИГАЦИЯ/МУЛЬТИМЕДИА MERCEDES-BENZ COMAND 2.0 (Штутгарт!)
    cm_o = make_box("CenterConsole_COMAND20_Unit", size=(0.214, 0.024, 0.118),
                    location=(0.0, y_cc_face(0.606) - 0.002, 0.606), rotation=(0.14, 0.0, 0.0),
                    bevel=0.004, mat_name="comand_screen", col=col, parent=root_parent)
    assign_planar_uv(cm_o.data, axis="Y", flip_x=False, flip_y=False)
    objs.append(cm_o)

    # 4. ЦЕНТРАЛЬНЫЙ ТОННЕЛЬ W210 В ДЕРЕВЕ WURZELNUSS + РЫЧАГ 6-МКПП + КНОПКИ ЭСП ВОКРУГ КУЛИСЫ + ПОДЛОКОТНИК!
    objs.append(make_box("CenterTunnel_ConsoleBody", size=(0.256, 0.94, 0.165),
                         location=(0.0, 0.08 + dy_sh, 0.448), bevel=0.018,
                         mat_name="quarz_plastic", col=col, parent=root_parent))
    tun_w = make_box("CenterTunnel_WoodDeck_Wurzelnuss", size=(0.228, 0.48, 0.016),
                     location=(0.0, 0.28 + dy_sh, 0.532), bevel=0.005,
                     mat_name="wood_wurzelnuss", col=col, parent=root_parent)
    assign_planar_uv(tun_w.data, axis="Z")
    objs.append(tun_w)

    # Рычаг 6-МКПП Mercedes (хромированная рамка + 5-складочный кожаный чехол + набалдашник Mercedes!)
    y_sh = 0.34 + dy_sh
    objs.append(make_box("Shifter_Chrome_Surround", size=(0.104, 0.128, 0.012),
                         location=(0.0, y_sh, 0.538), bevel=0.003,
                         mat_name="chrome", col=col, parent=root_parent))
    g_boot = []
    boot_rings = [(0.540, 0.044, 0.054), (0.556, 0.038, 0.046), (0.574, 0.032, 0.038),
                  (0.592, 0.025, 0.028), (0.610, 0.018, 0.020), (0.628, 0.012, 0.013)]
    for iz_b, (zb, rxb, ryb) in enumerate(boot_rings):
        pleat = 1.0 + (0.07 if iz_b % 2 == 1 else -0.04)
        g_boot.append([Vector((rxb * pleat * math.cos(2 * math.pi * k / 20),
                               y_sh + ryb * pleat * math.sin(2 * math.pi * k / 20), zb)) for k in range(20)])
    boot_o = create_mesh_object("Shifter_LeatherBoot_6MT", build_grid_bmesh(g_boot, closed_v=True),
                                mat_name="black_leather", col=col, parent=root_parent, smooth=True)
    add_subsurf(boot_o, 1, 2)
    objs.append(boot_o)
    objs.append(make_cylinder("Shifter_Chrome_Collar", radius=0.011, depth=0.018, segments=18,
                              axis="Z", location=(0.0, y_sh, 0.635), mat_name="chrome", col=col, parent=root_parent))
    knob = make_cylinder("Shifter_Knob_MB_6MT", radius=0.022, r_top=0.018, depth=0.056, segments=24,
                         axis="Z", location=(0.0, y_sh, 0.668), bevel=0.008,
                         mat_name="black_leather", col=col, parent=root_parent)
    add_subsurf(knob, 1, 1)
    objs.append(knob)
    objs.append(make_cylinder("Shifter_Knob_TopCap_Chrome", radius=0.015, depth=0.005, segments=20,
                              axis="Z", location=(0.0, y_sh, 0.697), bevel=0.001,
                              mat_name="chrome", col=col, parent=root_parent))

    # ФИРМЕННЫЙ БЛОК 4 КЛАВИШ СТЕКЛОПОДЪЁМНИКОВ + ДЖОЙСТИК ЗЕРКАЛ ВОКРУГ КУЛИСЫ КПП (культовая черта W210!)
    for sx_w in [-0.078, 0.078]:
        for dy_w, wlbl in [(0.032, "F"), (-0.022, "R")]:
            objs.append(make_box(f"Console_WindowSwitch_{'L' if sx_w<0 else 'R'}_{wlbl}",
                                 size=(0.020, 0.034, 0.012),
                                 location=(sx_w, y_sh + dy_w, 0.542), bevel=0.002,
                                 mat_name="trim_black_matte", col=col, parent=root_parent))
    objs.append(make_cylinder("Console_MirrorAdjust_Joystick", radius=0.012, depth=0.016, segments=16,
                              axis="Z", location=(0.0, y_sh - 0.115, 0.544), bevel=0.003,
                              mat_name="trim_black_matte", col=col, parent=root_parent))

    # Кожаный центральный подлокотник-бокс W210 + задние дефлекторы консоли
    arm = make_box("CenterConsole_Armrest_Leather", size=(0.220, 0.365, 0.096),
                   location=(0.0, -0.175 + dy_sh, 0.564), bevel=0.020, bevel_segs=3,
                   mat_name="quarz_leather", col=col, parent=root_parent)
    add_subsurf(arm, 1, 1)
    objs.append(arm)
    objs.append(make_box("CenterConsole_RearVents", size=(0.155, 0.022, 0.068),
                         location=(0.0, -0.390 + dy_sh, 0.465), bevel=0.004,
                         mat_name="interior_dash_top", col=col, parent=root_parent))

    # 5. 4-СПИЦЕВЫЙ МУЛЬТИРУЛЬ MERCEDES-BENZ W210 MOPF 1999 С КНОПКАМИ И 3D-ЗВЕЗДОЙ!
    sw_loc = Vector((-0.365, 0.365 + dy_sh, 0.778))
    sw_tilt = math.radians(-21.0)
    objs.append(make_cylinder("Steering_Column_Shaft", radius=0.038, depth=0.22, segments=20,
                              axis="Y", location=(-0.365, 0.485 + dy_sh, 0.752),
                              rotation=(sw_tilt, 0.0, 0.0), mat_name="interior_dash_top", col=col, parent=root_parent))
    # ОДИН левый фирменный подрулевой переключатель Mercedes (поворот/свет/дворник) + маленький рычажок TEMPOMAT выше!
    objs.append(make_tube_along_points(
        "Steering_MB_ComboStalk_L",
        [(-0.395, 0.445 + dy_sh, 0.768), (-0.495, 0.435 + dy_sh, 0.778), (-0.535, 0.430 + dy_sh, 0.782)],
        radius=0.0075, segments=10, samples=8, mat_name="trim_black_matte", col=col, parent=root_parent
    ))
    objs.append(make_tube_along_points(
        "Steering_MB_TempomatStalk_L",
        [(-0.365, 0.452 + dy_sh, 0.772), (-0.425, 0.445 + dy_sh, 0.798), (-0.478, 0.440 + dy_sh, 0.818)],
        radius=0.0055, segments=8, samples=8, mat_name="trim_black_matte", col=col, parent=root_parent
    ))

    sw_piv = make_empty("Steering_Wheel_Pivot", location=sw_loc, rotation=(sw_tilt, 0.0, 0.0),
                        col=col, parent=root_parent, size=0.04)
    # Обод мультируля (чёрная кожа, Ø388 мм -> R=0.194 м!)
    r_sw, r_tube = 0.194, 0.0175
    g_rim = []
    for i in range(44):
        a = 2.0 * math.pi * i / 44.0
        ca, sa = math.cos(a), math.sin(a)
        row = []
        for j in range(14):
            b = 2.0 * math.pi * j / 14.0
            rr = r_sw + r_tube * math.cos(b)
            row.append(Vector((rr * ca, r_tube * math.sin(b), rr * sa)))
        g_rim.append(row)
    objs.append(create_mesh_object("SteeringWheel_Rim_Leather", build_grid_bmesh(g_rim, closed_u=True, closed_v=True),
                                   mat_name="black_leather", col=col, parent=sw_piv, smooth=True))

    # 4 скульптурные спицы мультируля W210 Mopf 1999 (плотно входят в обод и подушку!)
    for idx_s, ang_deg in enumerate([188.0, -8.0, 238.0, 302.0]):
        ang = math.radians(ang_deg)
        ca, sa = math.cos(ang), math.sin(ang)
        objs.append(make_box(f"SteeringWheel_Spoke_{idx_s+1}", size=(0.136, 0.024, 0.036),
                             location=(0.122 * ca, 0.004, 0.122 * sa),
                             rotation=(0.0, -ang, 0.0), bevel=0.006,
                             mat_name="black_leather", col=col, parent=sw_piv))

    # Овальная центральная подушка безопасности SRS + КНОПКИ МУЛЬТИРУЛЯ MOPF 1999 НА БОКОВЫХ СПИЦАХ!
    ab_o = make_box("SteeringWheel_Airbag_Pad", size=(0.168, 0.056, 0.126),
                    location=(0.0, 0.006, -0.006), bevel=0.022, bevel_segs=3,
                    mat_name="black_leather", col=col, parent=sw_piv)
    add_subsurf(ab_o, 1, 1)
    objs.append(ab_o)
    for side_b, btag in [(-1, "L"), (1, "R")]:
        # Группа из 2 сдвоенных кнопок на каждой стороне подушки мультируля Mopf 1999!
        objs.append(make_box(f"SteeringWheel_MopfBtnPod_{btag}", size=(0.032, 0.016, 0.056),
                             location=(side_b * 0.082, -0.020, 0.006), bevel=0.004,
                             mat_name="interior_dash_top", col=col, parent=sw_piv))
        for dz_b, blbl in [(0.014, "Top"), (-0.014, "Bot")]:
            objs.append(make_box(f"SteeringWheel_MopfBtn_{btag}_{blbl}", size=(0.024, 0.012, 0.020),
                                 location=(side_b * 0.082, -0.026, 0.006 + dz_b), bevel=0.003,
                                 mat_name="trim_black_matte", col=col, parent=sw_piv))

    # ОБЪЁМНАЯ ХРОМИРОВАННАЯ 3D ТРЁХЛУЧЕВАЯ ЗВЕЗДА MERCEDES ПО ЦЕНТРУ ПОДУШКИ РУЛЯ!
    _, sw_star = make_mercedes_star_3d(
        "SteeringWheel_MB_Star", r_outer=0.030, thickness=0.006, axis="Y",
        location=(0.0, -0.026, -0.004), mat_name="chrome", col=col, parent=sw_piv,
        with_ring=True, ring_width_frac=0.14
    )
    objs.extend(sw_star)

    # 6. ПЕДАЛЬНЫЙ УЗЕЛ MERCEDES 6-МКПП + ФИРМЕННАЯ 4-Я ПЕДАЛЬ НОЖНОГО РУЧНИКА + НАПОЛЬНАЯ ПЕДАЛЬ ГАЗА!
    y_ped = 0.720 + dy_sh
    # 1) Ножной стояночный тормоз Mercedes (крайняя левая малая педаль!)
    objs.append(make_box("Pedal_FootParkingBrake_Arm", size=(0.010, 0.014, 0.14),
                         location=(-0.575, y_ped + 0.01, 0.445), rotation=(-0.22, 0.0, 0.0),
                         mat_name="forged_steel", col=col, parent=root_parent))
    objs.append(make_box("Pedal_FootParkingBrake_Pad", size=(0.044, 0.014, 0.042),
                         location=(-0.575, y_ped - 0.012, 0.382), rotation=(-0.35, 0.0, 0.0),
                         bevel=0.004, mat_name="rubber_black", col=col, parent=root_parent))
    # 2) Сцепление и тормоз (подвесные с резиновыми накладками)
    for (xp, ptag) in [(-0.475, "Clutch"), (-0.375, "Brake")]:
        objs.append(make_box(f"Pedal_{ptag}_Arm", size=(0.012, 0.018, 0.21),
                             location=(xp, y_ped + 0.03, 0.445), rotation=(-0.25, 0.0, 0.0),
                             mat_name="forged_steel", col=col, parent=root_parent))
        objs.append(make_box(f"Pedal_{ptag}_Pad", size=(0.056, 0.016, 0.068),
                             location=(xp, y_ped, 0.342), rotation=(-0.38, 0.0, 0.0),
                             bevel=0.005, mat_name="rubber_black", col=col, parent=root_parent))
    # 3) Фирменная длинная НАПОЛЬНАЯ ПЕДАЛЬ ГАЗА MERCEDES-BENZ!
    objs.append(make_box("Pedal_Accel_FloorMounted", size=(0.048, 0.018, 0.195),
                         location=(-0.265, y_ped + 0.026, 0.300), rotation=(-0.48, 0.0, 0.0),
                         bevel=0.006, mat_name="trim_black_matte", col=col, parent=root_parent))
    objs.append(make_box("Pedal_Accel_FloorHinge", size=(0.052, 0.044, 0.028),
                         location=(-0.265, y_ped + 0.062, 0.232), bevel=0.004,
                         mat_name="trim_black_matte", col=col, parent=root_parent))

    return objs, sw_piv


def _build_seats_carpet_headliner_trunk_w210(col, root_parent):
    """5 комфортных кожаных кресел W210 с 5 подголовниками на хромированных штырях, ковролин, потолок и багажник."""
    objs = []
    dy_sh = -0.115

    # 1. ДВА ПЕРЕДНИХ КОМФОРТНЫХ КРЕСЛА MERCEDES W210 (Quarz Beige кожа + перфорация + хромовые штыри подголовников!)
    for side, tag in [(-1, "FL"), (1, "FR")]:
        xc = side * 0.415
        yc = -0.155 + dy_sh
        spiv = make_empty(f"Seat_Front_{tag}_Pivot", location=(xc, yc, 0.250), col=col, parent=root_parent, size=0.03)
        # Стальные салазки крепления к полу (плотно входят в ковролин и днище!)
        for dx_r, rtag in [(-0.195, "In"), (0.195, "Out")]:
            objs.append(make_box(f"Seat_{tag}_Rail_{rtag}", size=(0.028, 0.44, 0.048),
                                 location=(dx_r, 0.0, 0.004), bevel=0.004,
                                 mat_name="chassis_black", col=col, parent=spiv))
        objs.append(make_box(f"Seat_{tag}_UnderFrame", size=(0.43, 0.41, 0.065),
                             location=(0.0, 0.01, 0.052), bevel=0.010,
                             mat_name="quarz_plastic", col=col, parent=spiv))
        # Подушка сиденья
        objs.append(_make_closed_sculpted_cushion(
            f"Seat_{tag}_Cushion", width=0.525, length=0.515, height=0.115, bolster_h=0.048, bolster_w=0.25,
            pleats=5, location=(0.0, 0.042, 0.132), rotation=(-0.08, 0.0, 0.0),
            mat_outer="quarz_leather", mat_center="quarz_leather_perf", col=col, parent=spiv, is_backrest=False
        ))
        # Спинка кресла (высота 605 мм, наклон 17° + плотные боковые шарниры откидывания к подушке -> 0 mm BVH!)
        objs.append(_make_closed_sculpted_cushion(
            f"Seat_{tag}_Backrest", width=0.515, length=0.605, height=0.118, bolster_h=0.054, bolster_w=0.26,
            pleats=5, location=(0.0, -0.218, 0.422), rotation=(math.radians(73.0), 0.0, 0.0),
            mat_outer="quarz_leather", mat_center="quarz_leather_perf", col=col, parent=spiv, is_backrest=True
        ))
        for dx_hg, htag in [(-0.214, "L"), (0.214, "R")]:
            objs.append(make_box(f"Seat_{tag}_ReclinerHinge_{htag}", size=(0.028, 0.132, 0.172),
                                 location=(dx_hg, -0.172, 0.212), rotation=(0.30, 0.0, 0.0), bevel=0.010,
                                 mat_name="trim_black_matte", col=col, parent=spiv))
        # 2 ХРОМИРОВАННЫХ ШТЫРЯ И ЭЛЕГАНТНЫЙ КОЖАНЫЙ ПОДГОЛОВНИК W210!
        for dx_p, ptag in [(-0.072, "L"), (0.072, "R")]:
            objs.append(make_cylinder(f"Seat_{tag}_HeadrestPost_{ptag}", radius=0.007, depth=0.145,
                                      segments=14, axis="Z", location=(dx_p, -0.298, 0.728),
                                      rotation=(-0.22, 0.0, 0.0), mat_name="chrome", col=col, parent=spiv))
        hr = make_box(f"Seat_{tag}_Headrest", size=(0.242, 0.098, 0.152),
                      location=(0.0, -0.314, 0.816), rotation=(-0.16, 0.0, 0.0),
                      bevel=0.022, bevel_segs=3, mat_name="quarz_leather", col=col, parent=spiv)
        add_subsurf(hr, 1, 1)
        objs.append(hr)

    # 2. КОМФОРТНЫЙ ЗАДНИЙ ДИВАН W210 НА 3 МЕСТА + СКЛАДНОЙ ПОДЛОКОТНИК + 3 ПОДГОЛОВНИКА НА ХРОМОВЫХ ШТЫРЯХ!
    y_rb = -0.960 + dy_sh
    objs.append(make_box("RearSeat_BaseSupport", size=(1.36, 0.48, 0.12),
                         location=(0.0, y_rb, 0.365), bevel=0.015,
                         mat_name="quarz_plastic", col=col, parent=root_parent))
    objs.append(_make_closed_sculpted_cushion(
        "RearSeat_Bench_Cushion", width=1.39, length=0.51, height=0.135, bolster_h=0.036, bolster_w=0.14,
        pleats=4, location=(0.0, y_rb + 0.03, 0.445), rotation=(-0.09, 0.0, 0.0),
        mat_outer="quarz_leather", mat_center="quarz_leather_perf", col=col, parent=root_parent, is_backrest=False
    ))
    objs.append(_make_closed_sculpted_cushion(
        "RearSeat_Bench_Backrest", width=1.38, length=0.58, height=0.125, bolster_h=0.040, bolster_w=0.14,
        pleats=4, location=(0.0, y_rb - 0.275, 0.735), rotation=(math.radians(70.0), 0.0, 0.0),
        mat_outer="quarz_leather", mat_center="quarz_leather_perf", col=col, parent=root_parent, is_backrest=True
    ))
    # Центральный складной подлокотник заднего дивана W210
    r_arm = make_box("RearSeat_CenterArmrest", size=(0.245, 0.095, 0.355),
                     location=(0.0, y_rb - 0.235, 0.675), rotation=(math.radians(-20.0), 0.0, 0.0),
                     bevel=0.022, bevel_segs=3, mat_name="quarz_leather", col=col, parent=root_parent)
    add_subsurf(r_arm, 1, 1)
    objs.append(r_arm)
    # 3 ЗАДНИХ ПОДГОЛОВНИКА НА ХРОМИРОВАННЫХ ШТЫРЯХ (итого 5 подголовников в салоне!)
    for x_hr, htag in [(-0.445, "L"), (0.0, "C"), (0.445, "R")]:
        for dx_p, ptag in [(-0.064, "L"), (0.064, "R")]:
            objs.append(make_cylinder(f"RearSeat_HeadrestPost_{htag}_{ptag}", radius=0.0065, depth=0.115,
                                      segments=12, axis="Z", location=(x_hr + dx_p, y_rb - 0.360, 0.985),
                                      rotation=(-0.22, 0.0, 0.0), mat_name="chrome", col=col, parent=root_parent))
        rhr = make_box(f"RearSeat_Headrest_{htag}", size=(0.220 if htag != "C" else 0.192, 0.090, 0.138),
                       location=(x_hr, y_rb - 0.376, 1.048), rotation=(-0.18, 0.0, 0.0),
                       bevel=0.020, bevel_segs=3, mat_name="quarz_leather", col=col, parent=root_parent)
        add_subsurf(rhr, 1, 1)
        objs.append(rhr)

    # Задняя акустическая полка с аптечкой Mercedes-Benz и 3-м стоп-сигналом (строго внутри салона!)
    objs.append(make_box("Interior_RearParcelShelf", size=(1.36, 0.44, 0.036),
                         location=(0.0, -1.565, 0.928), bevel=0.008,
                         mat_name="quarz_carpet", col=col, parent=root_parent))
    objs.append(make_box("Interior_FirstAid_Lid", size=(0.25, 0.18, 0.012),
                         location=(0.0, -1.525, 0.948), bevel=0.003,
                         mat_name="quarz_plastic", col=col, parent=root_parent))
    objs.append(make_box("Interior_ThirdBrakeLight", size=(0.24, 0.055, 0.036),
                         location=(0.0, -1.735, 0.962), bevel=0.006,
                         mat_name="badge_red", col=col, parent=root_parent))

    # 3. КОВРОЛИН ПОЛА САЛОНА (строго BS.eval_floorpan_z + 0.022 м — 0 пробитий днища!)
    x_prof = [-0.76, -0.68, -0.52, -0.30, -0.19, -0.135, -0.075, 0.0, 0.075, 0.135, 0.19, 0.30, 0.52, 0.68, 0.76]
    g_carp = []
    for iy in range(18):
        y = -1.38 + (0.86 - (-1.38)) * iy / 17.0
        g_carp.append([Vector((x, y, BS.eval_floorpan_z(x, y) + 0.022)) for x in x_prof])
    objs.append(create_mesh_object("Interior_Floor_Carpet", build_grid_bmesh(g_carp),
                                   mat_name="quarz_carpet", col=col, parent=root_parent, smooth=True))

    # 4. ПОТОЛОК САЛОНА С ВЫРЕЗОМ ПОД ЛЮК, ПЛАФОНОМ, КОЗЫРЬКАМИ И САЛОННЫМ ЗЕРКАЛОМ!
    def make_hl_patch(name, x0, x1, y0, y1):
        g = []
        for iy in range(6):
            y = y0 + (y1 - y0) * iy / 5.0
            xr, _, _ = BS.eval_greenhouse_rail(y)
            xr_in = xr - 0.068
            row = []
            for ix in range(8):
                xa = math.copysign(xr_in, x0) if abs(x0) > 0.45 else x0
                xb = math.copysign(xr_in, x1) if abs(x1) > 0.45 else x1
                x = xa + (xb - xa) * ix / 7.0
                row.append(Vector((x, y, BS.eval_roof_z(x, y) - 0.024)))
            g.append(row)
        return create_mesh_object(name, build_grid_bmesh(g), mat_name="quarz_headliner",
                                  col=col, parent=root_parent, smooth=True)

    objs.append(make_hl_patch("Headliner_Front", -0.58,  0.58, -0.062, S.Y_WINDSHIELD_TOP - 0.01))
    objs.append(make_hl_patch("Headliner_Rear",  -0.59,  0.59, S.Y_REAR_GLASS_TOP + 0.01, -0.478))
    objs.append(make_hl_patch("Headliner_SideL", -0.58, -0.358, -0.478, -0.062))
    objs.append(make_hl_patch("Headliner_SideR",  0.358,  0.58, -0.478, -0.062))

    # Салонное зеркало заднего вида (на ножке к верхнему поперечному брусу лобового) + плафон + 2 козырька
    z_hdr = BS.eval_roof_z(0.0, 0.015) - 0.024
    objs.append(make_box("Interior_DomeLight_Console", size=(0.175, 0.095, 0.022),
                         location=(0.0, -0.015, z_hdr - 0.008), bevel=0.005,
                         mat_name="quarz_plastic", col=col, parent=root_parent))
    objs.append(make_cylinder("Interior_RearviewMirror_Stem", radius=0.009, depth=0.095, segments=14,
                              axis="Z", location=(0.0, 0.020, z_hdr - 0.048), rotation=(0.25, 0.0, 0.0),
                              mat_name="trim_black_matte", col=col, parent=root_parent))
    objs.append(make_box("Interior_RearviewMirror_Body", size=(0.235, 0.028, 0.062),
                         location=(0.0, 0.005, z_hdr - 0.105), bevel=0.010,
                         mat_name="trim_black_matte", col=col, parent=root_parent))
    objs.append(make_box("Interior_RearviewMirror_Glass", size=(0.222, 0.005, 0.052),
                         location=(0.0, -0.009, z_hdr - 0.105),
                         mat_name="mirror_chrome", col=col, parent=root_parent))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Interior_SunVisor_{tag}", size=(0.355, 0.145, 0.018),
                             location=(side * 0.315, -0.035, BS.eval_roof_z(side * 0.315, -0.035) - 0.034),
                             rotation=(-0.18, 0.0, 0.0), bevel=0.006,
                             mat_name="quarz_headliner", col=col, parent=root_parent))

    # 5. ГЛУБОКИЙ БАГАЖНИК СЕДАНА W210 (520 л!) + СЪЁМНЫЙ ФАЛЬШПОЛ НАД ЗАПАСКОЙ + БОКОВАЯ ОБШИВКА!
    # Задняя стенка за спинкой дивана (закрывает просвет из багажника в салон!)
    objs.append(make_box("Trunk_Front_Bulkhead", size=(1.32, 0.028, 0.46),
                         location=(0.0, -1.535, 0.695), bevel=0.004,
                         mat_name="trunk_carpet", col=col, parent=root_parent))
    # Боковые карпетные стенки багажника (строго по наклонному контуру кормы с запасом +72 мм внутрь — 0 торчащих рёбер!)
    for side, tag in [(-1, "L"), (1, "R")]:
        g_ts = []
        for iz in range(6):
            tz = iz / 5.0
            zz = 0.480 + (0.860 - 0.480) * tz
            y_rear_in = BS.eval_rear_face_y(0.545, zz) + 0.072
            g_ts.append([Vector((side * 0.545, -1.535 * (1.0 - iy / 5.0) + y_rear_in * (iy / 5.0), zz))
                         for iy in range(6)])
        if side < 0:
            g_ts = [list(reversed(r)) for r in g_ts]
        objs.append(create_mesh_object(f"Trunk_SideLiner_{tag}",
                                       build_grid_bmesh(g_ts, flange_depth=0.022, flange_dir=(side, 0, 0)),
                                       mat_name="trunk_carpet", col=col, parent=root_parent, smooth=False))
    # Полка-фальшпол багажника над запаской 16" (с отверстием-ручкой, лежит на Trunk_Floor_RearDeck Z=0.478!)
    objs.append(make_box("Trunk_Liftable_FloorCarpet", size=(1.10, 0.76, 0.014),
                         location=(0.0, -1.945, 0.482), bevel=0.004,
                         mat_name="trunk_carpet", col=col, parent=root_parent))
    objs.append(make_box("Trunk_Floor_PullHandle", size=(0.092, 0.036, 0.012),
                         location=(0.0, -2.260, 0.490), bevel=0.003,
                         mat_name="trim_black_matte", col=col, parent=root_parent))
    # Аптечка/домкрат сбоку в багажнике
    objs.append(make_box("Trunk_ToolKit_Box", size=(0.14, 0.32, 0.095),
                         location=(-0.465, -1.98, 0.532), bevel=0.008,
                         mat_name="trim_black_matte", col=col, parent=root_parent))

    return objs


def build_interior_w210(root_parent):
    """Собирает весь бизнес-салон W210 Mopf, возвращает пивот мультируля для рулевого драйвера."""
    col = get_or_create_collection("09_Interior_W210_Salon")
    _, sw_piv = _build_dashboard_console_steering_w210(col, root_parent)
    _build_seats_carpet_headliner_trunk_w210(col, root_parent)
    return sw_piv
