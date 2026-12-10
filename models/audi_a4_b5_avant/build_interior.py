# -*- coding: utf-8 -*-
"""
Аутентичный спортивный салон Audi A4 B5 (1999 Facelift) Avant (Anthracite Sport + Red Illumination):
- Скульптурное антрацитовое торпедо с планками шлифованного алюминия, глубоким козырьком
  приборной панели (бело-красная шкала 0..260 км/ч + красный центральный FIS AUDI A4 B5 / 1.9 TDI + 4 хром-кольца);
- Центральная консоль Audi B5 Facelift: 3 фирменных дефлектора, блок кнопок с красной аварийкой,
  магнитола Audi Concert (красная подсветка), двухэкранный Audi Climatronic (красная подсветка!),
  5-ступенчатая МКПП с кожаным гофрированным чехлом, ручник, антрацитовый подлокотник;
- 3-спицевый спортивный кожаный руль Audi Sport с 3D ЧЕТЫРЬМЯ ХРОМИРОВАННЫМИ КОЛЬЦАМИ AUDI по центру!
- Анатомические спортивные сиденья (антрацитовая кожа + тёмная спортивная ткань Jacquard) и
  складной задний диван 60/40 с 3 подголовниками на хромированных штырях;
- Открытый просторный багажник универсала Audi A4 B5 Avant (ровный фальшпол, такелажные петли,
  боковые карманы, выдвижная кассета-шторка багажника, органайзер с домкратом в нише запаски Y=-1.735)!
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
    assign_planar_uv, add_subsurf, add_solidify, set_smooth,
)
from build_body import make_audi_rings_mesh


def _make_closed_sculpted_cushion(name, width, length, height, bolster_h, bolster_w,
                                  pleats=4, location=(0, 0, 0), rotation=(0, 0, 0),
                                  mat_outer="anthracite_leather", mat_center="anthracite_sport_cloth",
                                  col=None, parent=None, is_backrest=False):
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
            else:
                if pleats > 0 and av < 0.78:
                    pv_p = ((v + 0.78) / 1.56) * pleats
                    z += 0.008 * (abs(math.sin(pv_p * math.pi)) ** 0.55) - 0.006
            if is_backrest:
                z += 0.014 * math.exp(-((v + 0.30) / 0.45) ** 2) * (1.0 - 0.5 * au * au)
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
            if i == 0 or i == nu - 1 or j == 0 or j == nv - 1:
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
            ft = bm.faces.new((top_v[i][j], top_v[i + 1][j], top_v[i + 1][j + 1], top_v[i][j + 1]))
            in_center = (abs(u_mid) < u_in * 0.96) and (-0.76 < v_mid < (0.62 if is_backrest else 0.74))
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


def _build_dashboard_and_console(col, root_parent):
    """Торпедо Audi A4 B5 1999 Facelift: антрацит, шлифованный алюминий, красный FIS, Audi Concert, Climatronic!"""
    objs = []

    u_vals = [-1.0, -0.992, -0.975, -0.94] + [-0.88 + 1.76 * k / 23.0 for k in range(24)] + [0.94, 0.975, 0.992, 1.0]
    nx = len(u_vals)
    prof_base = [
        (0.822, 0.862),
        (0.780, 0.876),
        (0.652, 0.868),
        (0.528, 0.838),
        (0.502, 0.784),
        (0.504, 0.734),
        (0.506, 0.724),
        (0.510, 0.712),
        (0.535, 0.550),
        (0.688, 0.502),
        (0.822, 0.542),
    ]
    bm_d = bmesh.new()
    rings = []
    for u in u_vals:
        x = u * 0.714
        y_arch = -0.022 * (u * u)
        hood_env = 0.0
        if -0.57 < x < -0.14:
            hood_env = math.sin(((x + 0.57) / 0.43) * math.pi) ** 0.65
        ring = []
        for ip, (py, pz) in enumerate(prof_base):
            yy = py + y_arch
            zz = pz
            if ip in (2, 3):
                zz += 0.078 * hood_env
                if ip == 3:
                    yy -= 0.038 * hood_env
            elif ip == 4:
                yy += 0.125 * hood_env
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
        x_end = u_vals[end_idx] * 0.714
        c_top = bm_d.verts.new((x_end, 0.715, 0.792))
        c_bot = bm_d.verts.new((x_end, 0.715, 0.635))
        r_e = rings[end_idx]
        for ip in range(n_p):
            ip2 = (ip + 1) % n_p
            c_v = c_bot if (6 <= ip <= 9) else c_top
            verts_tri = (r_e[ip2], r_e[ip], c_v) if rev else (r_e[ip], r_e[ip2], c_v)
            ft = bm_d.faces.new(verts_tri)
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
    dash_o.data.materials.append(get_material("anthracite_plastic"))
    col.objects.link(dash_o)
    dash_o.parent = root_parent
    add_subsurf(dash_o, levels=1, render_levels=1)
    objs.append(dash_o)

    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Interior_Dash_FuseCover_{tag}", size=(0.012, 0.27, 0.21),
                             location=(side * 0.716, 0.695, 0.690), bevel=0.006,
                             mat_name="interior_dash_top", col=col, parent=root_parent))

    objs.append(make_box("Interior_Glovebox_Handle", size=(0.088, 0.016, 0.022),
                         location=(0.29, 0.504, 0.674), bevel=0.005,
                         mat_name="chrome", col=col, parent=root_parent))

    # Фирменные планки шлифованного алюминия Audi Sport вдоль торпедо!
    for (x0, x1, wtag) in [(0.180, 0.685, "Pass"), (-0.685, -0.525, "Driver")]:
        g_atr = []
        for dz, dy in [(-0.015, 0.002), (-0.015, -0.012), (0.015, -0.012), (0.015, 0.002)]:
            row = []
            for ix in range(10):
                xx = x0 + (x1 - x0) * ix / 9.0
                u_x = xx / 0.714
                yy = 0.506 - 0.022 * (u_x * u_x) + dy
                row.append(Vector((xx, yy, 0.724 + dz)))
            g_atr.append(row)
        w_o = create_mesh_object(f"Interior_Dash_AluTrim_{wtag}", build_grid_bmesh(g_atr, closed_u=True),
                                 mat_name="audi_brushed_alu", col=col, parent=root_parent,
                                 smooth=True, edge_split_deg=42.0)
        assign_planar_uv(w_o.data, axis="Y")
        objs.append(w_o)

    # Переключатель фар Audi
    objs.append(make_cylinder("Interior_Headlight_SwitchDial", radius=0.025, depth=0.018, segments=22,
                              axis="Y", location=(-0.608, 0.500, 0.672), bevel=0.003,
                              mat_name="trim_black_matte", col=col, parent=root_parent))
    objs.append(make_box("Interior_Headlight_SwitchBar", size=(0.010, 0.016, 0.038),
                         location=(-0.608, 0.487, 0.672), bevel=0.002,
                         mat_name="interior_dash_top", col=col, parent=root_parent))

    # 2. ПРИБОРНАЯ ПАНЕЛЬ AUDI A4 B5 FACELIFT (красно-белая шкала 0..260 + красный FIS + 4 хром-кольца!)
    g_bin = []
    for dy_b in [-0.042, 0.024]:
        row_b = []
        for k in range(17):
            ang = math.pi * k / 16.0
            bx = -0.352 - 0.154 * math.cos(ang)
            bz = 0.766 + 0.106 * math.sin(ang)
            row_b.append(Vector((bx, 0.532 + dy_b, bz)))
        g_bin.append(row_b)
    objs.append(create_mesh_object("Interior_Cluster_ArchTunnel", build_grid_bmesh(g_bin),
                                   mat_name="interior_dash_top", col=col, parent=root_parent, smooth=True))

    cl_face = make_box("Interior_InstrumentCluster_AudiDials", size=(0.264, 0.008, 0.100),
                       location=(-0.352, 0.536, 0.816), rotation=(-0.18, 0.0, 0.0), bevel=0.018,
                       mat_name="gauge_cluster", col=col, parent=root_parent)
    assign_planar_uv(cl_face.data, axis="Y", flip_x=False, flip_y=False)
    objs.append(cl_face)
    for (dx_g, dz_g, r_g, gtag) in [
        (-0.071, -0.004, 0.038, "Tach"),
        ( 0.071, -0.004, 0.038, "Speedo"),
        (-0.014,  0.027, 0.013, "Temp"),
        ( 0.014,  0.027, 0.013, "Fuel"),
    ]:
        objs.append(make_hollow_cylinder(f"Cluster_ChromeRing_{gtag}", r_outer=r_g, r_inner=r_g - 0.0030,
                                         depth=0.014, segments=28, axis="Y",
                                         location=(-0.352 + dx_g, 0.525, 0.816 + dz_g),
                                         rotation=(-0.18, 0.0, 0.0), mat_name="chrome",
                                         col=col, parent=root_parent))

    # 3. ТРИ ФИРМЕННЫХ ЦЕНТРАЛЬНЫХ ДЕФЛЕКТОРА AUDI B5 + боковые дефлекторы!
    for idx_cv, xv_c in enumerate([-0.080, 0.000, 0.080]):
        objs.append(make_box(f"Interior_CenterVent_Frame_{idx_cv+1}", size=(0.072, 0.028, 0.058),
                             location=(xv_c, 0.504, 0.798), bevel=0.005,
                             mat_name="trim_black_matte", col=col, parent=root_parent))
        for islat in range(4):
            objs.append(make_box(f"Interior_CenterVent_Slat_{idx_cv+1}_{islat}", size=(0.056, 0.016, 0.004),
                                 location=(xv_c, 0.490, 0.780 + islat * 0.012),
                                 mat_name="interior_dash_top", col=col, parent=root_parent))
    for (xv, vtag) in [(-0.620, "Left"), (0.620, "Right")]:
        u_v = xv / 0.714
        yv_off = 0.504 - 0.022 * (u_v * u_v)
        objs.append(make_box(f"Interior_AirVent_Frame_{vtag}", size=(0.092, 0.028, 0.058),
                             location=(xv, yv_off, 0.798), bevel=0.006,
                             mat_name="trim_black_matte", col=col, parent=root_parent))
        for islat in range(4):
            objs.append(make_box(f"Interior_AirVent_Slat_{vtag}_{islat}", size=(0.074, 0.016, 0.004),
                                 location=(xv, yv_off - 0.014, 0.780 + islat * 0.012),
                                 mat_name="interior_dash_top", col=col, parent=root_parent))

    # 4. Центральная консоль и тоннель Audi A4 B5 Facelift (Audi Concert + красный Climatronic + 5-МКПП!)
    g_con = []
    con_stations = [
        ( 0.735, 0.142, 0.140, 0.742),
        ( 0.562, 0.144, 0.142, 0.752),
        ( 0.520, 0.142, 0.136, 0.490),
        ( 0.428, 0.134, 0.124, 0.474),
        ( 0.285, 0.118, 0.112, 0.474),
        ( 0.040, 0.112, 0.106, 0.474),
        (-0.240, 0.112, 0.104, 0.512),
        (-0.435, 0.110, 0.100, 0.548),
    ]
    for (yy, hwb, hwt, zt) in con_stations:
        zb = BS.eval_floorpan_z(hwb, yy) + 0.036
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
                                   mat_name="anthracite_plastic", col=col, parent=root_parent,
                                   smooth=True, edge_split_deg=42.0))

    # Рамка центральной консоли (шлифованный алюминий / тёмный антрацит)
    c_bez = make_box("Interior_CenterStack_Bezel", size=(0.252, 0.034, 0.286),
                     location=(0.0, 0.514, 0.618), rotation=(-0.15, 0.0, 0.0), bevel=0.010,
                     mat_name="interior_dash_top", col=col, parent=root_parent)
    objs.append(c_bez)
    # Алюминиевая окантовка-вставка вокруг кнопок и магнитолы
    c_alu = make_box("Interior_CenterStack_AluFrame", size=(0.228, 0.018, 0.260),
                     location=(0.0, 0.502, 0.618), rotation=(-0.15, 0.0, 0.0), bevel=0.006,
                     mat_name="audi_brushed_alu", col=col, parent=root_parent)
    assign_planar_uv(c_alu.data, axis="Y")
    objs.append(c_alu)

    # Верхний ряд кнопок B5 Facelift (красный треугольник аварийки + подстаканник + ESP + обогрев)
    objs.append(make_box("Interior_UpperSwitchRow_Bezel", size=(0.200, 0.016, 0.032),
                         location=(0.0, 0.488, 0.732), rotation=(-0.15, 0.0, 0.0), bevel=0.003,
                         mat_name="interior_dash_top", col=col, parent=root_parent))
    for bx, bmat, bname in [
        (-0.074, "trim_black_matte", "FogF"),
        (-0.037, "trim_black_matte", "ESP"),
        ( 0.000, "badge_red",        "Hazard"),
        ( 0.037, "trim_black_matte", "RearDefrost"),
        ( 0.074, "trim_black_matte", "Cupholder"),
    ]:
        objs.append(make_box(f"Interior_Button_{bname}", size=(0.029, 0.014, 0.022),
                             location=(bx, 0.480, 0.732), rotation=(-0.15, 0.0, 0.0), bevel=0.002,
                             mat_name=bmat, col=col, parent=root_parent))

    # Штатная магнитола Audi Concert (красный ЖК + центральная ручка громкости!)
    concert = make_box("Interior_Audi_Concert_Unit", size=(0.198, 0.016, 0.076),
                       location=(0.0, 0.486, 0.664), rotation=(-0.15, 0.0, 0.0), bevel=0.003,
                       mat_name="concert_screen", col=col, parent=root_parent)
    assign_planar_uv(concert.data, axis="Y", flip_x=False, flip_y=False)
    objs.append(concert)
    # Объёмная центральная крутилка громкости Audi Concert!
    objs.append(make_cylinder("Interior_Audi_Concert_VolKnob", radius=0.013, depth=0.014, segments=22,
                              axis="Y", location=(0.0, 0.474, 0.646), rotation=(-0.15, 0.0, 0.0),
                              bevel=0.002, mat_name="trim_black_matte", col=col, parent=root_parent))

    # Двухэкранный климат-контроль Audi Climatronic (КРАСНАЯ подсветка!)
    clim = make_box("Interior_Audi_Climatronic_Unit", size=(0.198, 0.016, 0.072),
                    location=(0.0, 0.476, 0.568), rotation=(-0.15, 0.0, 0.0), bevel=0.003,
                    mat_name="climatronic_screen", col=col, parent=root_parent)
    assign_planar_uv(clim.data, axis="Y", flip_x=False, flip_y=False)
    objs.append(clim)

    # Площадка рычага 5-МКПП (шлифованный алюминий + хром-кольцо + кожаный чехол + рукоятка Audi!)
    sh_alu = make_box("Interior_Shifter_AluSurround", size=(0.204, 0.32, 0.016),
                      location=(0.0, 0.285, 0.478), bevel=0.006,
                      mat_name="audi_brushed_alu", col=col, parent=root_parent)
    assign_planar_uv(sh_alu.data, axis="Z")
    objs.append(sh_alu)
    objs.append(make_hollow_cylinder("Interior_Shifter_ChromeRing", r_outer=0.064, r_inner=0.054,
                                     depth=0.010, segments=28, axis="Z", location=(0.0, 0.255, 0.486),
                                     mat_name="chrome", col=col, parent=root_parent))

    bm_bt = bmesh.new()
    n_ang_b, n_z_b = 24, 18
    rings_b = []
    for iz in range(n_z_b):
        t = iz / (n_z_b - 1)
        z = 0.486 + t * 0.120
        r_base = 0.056 * (1.0 - t) + 0.016 * t
        fold = 0.0052 * math.sin(t * 4.5 * 2.0 * math.pi) * (1.0 - 0.5 * t)
        ring = []
        for k in range(n_ang_b):
            a = 2.0 * math.pi * k / n_ang_b
            r_k = r_base + fold * (0.85 + 0.25 * math.cos(a * 3.0 + t * 4.0))
            ring.append(bm_bt.verts.new((r_k * math.cos(a), 0.255 + r_k * math.sin(a), z)))
        rings_b.append(ring)
    for iz in range(n_z_b - 1):
        for k in range(n_ang_b):
            k2 = (k + 1) % n_ang_b
            bm_bt.faces.new((rings_b[iz][k], rings_b[iz][k2], rings_b[iz + 1][k2], rings_b[iz + 1][k]))
    objs.append(create_mesh_object("Interior_Shifter_LeatherBoot", bm_bt, mat_name="black_leather",
                                   col=col, parent=root_parent, smooth=True))

    bm_kn = bmesh.new()
    bmesh.ops.create_uvsphere(bm_kn, u_segments=24, v_segments=16, radius=0.025)
    bmesh.ops.scale(bm_kn, vec=(0.95, 0.98, 1.25), verts=bm_kn.verts)
    objs.append(create_mesh_object("Interior_Shifter_Knob_5Spd", bm_kn, mat_name="black_leather",
                                   col=col, parent=root_parent, smooth=True, location=(0.0, 0.255, 0.622)))
    objs.append(make_cylinder("Interior_Shifter_ChromeCap", radius=0.016, depth=0.005, segments=20,
                              axis="Z", location=(0.0, 0.255, 0.652),
                              mat_name="chrome", col=col, parent=root_parent))

    # Ручник + центральный подлокотник Audi
    hb = make_box("Interior_Handbrake_Lever", size=(0.028, 0.235, 0.028),
                  location=(-0.056, 0.030, 0.500), rotation=(0.14, 0.0, 0.0), bevel=0.010, bevel_segs=3,
                  mat_name="black_leather", col=col, parent=root_parent)
    add_subsurf(hb, 1, 1)
    objs.append(hb)
    objs.append(make_cylinder("Interior_Handbrake_ChromeButton", radius=0.0085, depth=0.016, segments=14,
                              axis="Y", location=(-0.056, 0.150, 0.518),
                              mat_name="chrome", col=col, parent=root_parent))

    arm_b = make_box("Interior_CenterArmrest_Base", size=(0.168, 0.32, 0.148),
                     location=(0.0, -0.26, 0.538), bevel=0.022, bevel_segs=3,
                     mat_name="anthracite_plastic", col=col, parent=root_parent)
    add_subsurf(arm_b, 1, 1)
    objs.append(arm_b)
    arm_l = make_box("Interior_CenterArmrest_LeatherLid", size=(0.180, 0.345, 0.048),
                     location=(0.0, -0.24, 0.632), bevel=0.018, bevel_segs=3,
                     mat_name="anthracite_leather", col=col, parent=root_parent)
    add_subsurf(arm_l, 1, 2)
    objs.append(arm_l)
    objs.append(make_box("Interior_RearCenter_AirVents", size=(0.118, 0.022, 0.062),
                         location=(0.0, -0.422, 0.530), bevel=0.005,
                         mat_name="trim_black_matte", col=col, parent=root_parent))

    return objs


def _build_steering_and_pedals(col, root_parent):
    """3-спицевый спортивный кожаный руль Audi Sport (1999 Facelift) с 3D 4 хромовыми кольцами Audi!"""
    objs = []
    objs.append(make_cylinder("Interior_Steering_ColumnShroud", radius=0.043, depth=0.170, segments=22,
                              axis="Y", location=(-0.352, 0.474, 0.745), rotation=(-0.34, 0.0, 0.0),
                              bevel=0.008, mat_name="interior_dash_top", col=col, parent=root_parent))
    objs.append(make_cylinder("Interior_Steering_UpperShaft", radius=0.015, depth=0.112, segments=16,
                              axis="Y", location=(-0.352, 0.428, 0.760), rotation=(-0.36, 0.0, 0.0),
                              mat_name="forged_steel", col=col, parent=root_parent))
    for side_s, stag in [(-1, "TurnCruise"), (1, "WiperFIS")]:
        objs.append(make_box(f"Interior_Stalk_{stag}", size=(0.106, 0.015, 0.016),
                             location=(-0.352 + side_s * 0.090, 0.432, 0.770),
                             rotation=(0.0, -side_s * 0.12, 0.0), bevel=0.005,
                             mat_name="trim_black_matte", col=col, parent=root_parent))

    sw_piv = make_empty("SteeringWheel_Pivot", location=(-0.352, 0.356, 0.784),
                        rotation=(-0.36, 0.0, 0.0), col=col, parent=root_parent, size=0.06)
    r_wheel = 0.180
    rim_pts = [Vector((r_wheel * math.cos(2.0 * math.pi * k / 32.0), 0.0, r_wheel * math.sin(2.0 * math.pi * k / 32.0)))
               for k in range(32)]
    objs.append(make_tube_along_points("SteeringWheel_Rim_Leather", rim_pts, radius=0.0185,
                                       segments=14, samples=48, closed=True,
                                       mat_name="black_leather", col=col, parent=sw_piv))

    for (p_end, sp_tag) in [((-0.168, 0.0, -0.010), "L"), ((0.168, 0.0, -0.010), "R"), ((0.0, 0.0, -0.170), "Bot")]:
        objs.append(make_tube_along_points(f"SteeringWheel_Spoke_{sp_tag}",
                                           [(0.0, 0.012, -0.008),
                                            (p_end[0] * 0.55, 0.005, p_end[2] * 0.55),
                                            p_end],
                                           radius=0.023 if sp_tag != "Bot" else 0.021, segments=12, samples=10,
                                           mat_name="interior_dash_top", col=col, parent=sw_piv))
    # Фирменный мини-бейдж Audi Sport внизу вертикальной спицы!
    objs.append(make_box("SteeringWheel_SportBadge_Red", size=(0.014, 0.006, 0.014),
                         location=(0.0, -0.014, -0.128), bevel=0.002,
                         mat_name="badge_red", col=col, parent=sw_piv))

    # Скульптурная трапециевидная подушка безопасности Audi Sport 3-spoke + 3D 4 ХРОМИРОВАННЫХ КОЛЬЦА AUDI!
    bm_ab = bmesh.new()
    bmesh.ops.create_uvsphere(bm_ab, u_segments=28, v_segments=16, radius=1.0)
    for v in bm_ab.verts:
        vx, vy, vz = v.co.x, v.co.y, v.co.z
        t_z = (vz + 1.0) * 0.5
        vx *= (0.062 + 0.024 * t_z)
        vz = vz * 0.068 - 0.008
        vy = vy * 0.025 + 0.006
        if vy < -0.016:
            vy = -0.016 - 0.005 * (1.0 - min(1.0, (vx / 0.072) ** 2 + (vz / 0.066) ** 2))
        v.co = Vector((vx, vy, vz))
    objs.append(create_mesh_object("SteeringWheel_AirbagPad", bm_ab, mat_name="interior_dash_top",
                                   col=col, parent=sw_piv, smooth=True))
    objs.append(make_audi_rings_mesh(
        "SteeringWheel_Audi_FourRings", ring_radius=0.013, tube_radius=0.0022,
        spacing=0.0185, axis="Y", location=(0.0, -0.021, 0.002),
        mat_name="chrome", col=col, parent=sw_piv
    ))

    # Педальный узел (LHD)
    objs.append(make_box("Interior_DeadPedal_Footrest", size=(0.066, 0.016, 0.170),
                         location=(-0.590, 0.805, 0.355), rotation=(0.68, 0.0, 0.0), bevel=0.004,
                         mat_name="trim_black_matte", col=col, parent=root_parent))
    for (xp, wp, hp, ptag) in [
        (-0.455, 0.054, 0.070, "Clutch"),
        (-0.358, 0.060, 0.070, "Brake"),
        (-0.250, 0.044, 0.122, "Accelerator"),
    ]:
        objs.append(make_box(f"Pedal_{ptag}_Arm", size=(0.014, 0.020, 0.215),
                             location=(xp, 0.785, 0.470), rotation=(-0.22, 0.0, 0.0), bevel=0.003,
                             mat_name="forged_steel", col=col, parent=root_parent))
        objs.append(make_box(f"Pedal_{ptag}_Pad", size=(wp, 0.016, hp),
                             location=(xp, 0.762, 0.372), rotation=(0.45, 0.0, 0.0), bevel=0.004,
                             mat_name="rubber_black", col=col, parent=root_parent))

    return objs, sw_piv


def _build_seats_audi_sport(col, root_parent):
    """Спортивные антрацитовые сиденья Audi A4 B5 Sport и складной задний диван 60/40 с 3 подголовниками."""
    objs = []

    # 1. Передние спортивные кресла Audi (водитель L и пассажир R)
    for side, tag in [(-1, "Driver_L"), (1, "Pass_R")]:
        sx = side * 0.355
        sy = -0.165
        for dx_r in [-0.185, 0.185]:
            objs.append(make_box(f"Seat_{tag}_Rail_{'In' if dx_r*side<0 else 'Out'}",
                                 size=(0.030, 0.42, 0.036), location=(sx + dx_r, sy + 0.02, 0.248),
                                 mat_name="chassis_black", col=col, parent=root_parent))
        base_t = make_box(f"Seat_{tag}_BaseTrim", size=(0.48, 0.44, 0.088),
                          location=(sx, sy + 0.04, 0.318), bevel=0.022, bevel_segs=3,
                          mat_name="anthracite_plastic", col=col, parent=root_parent)
        add_subsurf(base_t, 1, 1)
        objs.append(base_t)
        objs.append(make_box(f"Seat_{tag}_HeightLever", size=(0.022, 0.135, 0.022),
                             location=(sx + side * 0.236, sy + 0.08, 0.335), rotation=(0.18, 0.0, 0.0),
                             bevel=0.007, mat_name="anthracite_plastic", col=col, parent=root_parent))
        for dz_k in [0.0, 0.058]:
            objs.append(make_cylinder(f"Seat_{tag}_ReclineKnob_{int(dz_k*100)}", radius=0.025, depth=0.026,
                                      segments=20, axis="X", location=(sx + side * 0.234, sy - 0.15, 0.425 + dz_k),
                                      bevel=0.004, mat_name="anthracite_plastic", col=col, parent=root_parent))

        objs.append(_make_closed_sculpted_cushion(
            f"Seat_{tag}_Cushion_Sculpted",
            width=0.505, length=0.480, height=0.102, bolster_h=0.058, bolster_w=0.35,
            pleats=4, location=(sx, sy + 0.04, 0.398), rotation=(0.10, 0.0, 0.0),
            col=col, parent=root_parent, is_backrest=False
        ))

        for dx_h in [-0.210, 0.210]:
            objs.append(make_box(f"Seat_{tag}_ReclineHinge_{'L' if dx_h<0 else 'R'}", size=(0.026, 0.106, 0.126),
                                 location=(sx + dx_h, sy - 0.160, 0.408), bevel=0.005,
                                 mat_name="anthracite_plastic", col=col, parent=root_parent))
        objs.append(_make_closed_sculpted_cushion(
            f"Seat_{tag}_Backrest_Sculpted",
            width=0.495, length=0.615, height=0.114, bolster_h=0.072, bolster_w=0.35,
            pleats=5, location=(sx, sy - 0.210, 0.700), rotation=(-math.pi / 2.0 + 0.22, 0.0, 0.0),
            col=col, parent=root_parent, is_backrest=True
        ))

        for dx_h in [-0.066, 0.066]:
            objs.append(make_cylinder(f"Seat_{tag}_HeadrestGuide_{'L' if dx_h<0 else 'R'}",
                                      radius=0.012, depth=0.026, segments=14, axis="Z",
                                      location=(sx + dx_h, sy - 0.278, 0.992), rotation=(0.22, 0.0, 0.0),
                                      mat_name="anthracite_plastic", col=col, parent=root_parent))
            objs.append(make_cylinder(f"Seat_{tag}_HeadrestPost_{'L' if dx_h<0 else 'R'}",
                                      radius=0.0055, depth=0.165, segments=14, axis="Z",
                                      location=(sx + dx_h, sy - 0.290, 1.036), rotation=(0.22, 0.0, 0.0),
                                      mat_name="chrome", col=col, parent=root_parent))
        objs.append(_make_closed_sculpted_cushion(
            f"Seat_{tag}_Headrest_Sculpted",
            width=0.200, length=0.132, height=0.084, bolster_h=0.010, bolster_w=0.25,
            pleats=0, location=(sx, sy - 0.302, 1.096), rotation=(-math.pi / 2.0 + 0.16, 0.0, 0.0),
            mat_outer="anthracite_leather", mat_center="anthracite_leather",
            col=col, parent=root_parent, is_backrest=True
        ))

        objs.append(make_box(f"Seat_{tag}_BeltBuckle", size=(0.026, 0.050, 0.062),
                             location=(sx - side * 0.226, sy - 0.09, 0.435), rotation=(0.28, 0.0, 0.0),
                             bevel=0.005, mat_name="trim_black_matte", col=col, parent=root_parent))
        objs.append(make_box(f"Seat_{tag}_BeltBuckle_RedBtn", size=(0.020, 0.020, 0.016),
                             location=(sx - side * 0.226, sy - 0.078, 0.464),
                             mat_name="badge_red", col=col, parent=root_parent))

    # 2. Задний складной диван 60/40 Audi A4 B5 Avant (с открытым проходом в багажник Avant!)
    yr_s = -0.995
    rb_obj = _make_closed_sculpted_cushion(
        "RearSeat_BenchCushion_Sculpted",
        width=1.18, length=0.45, height=0.134, bolster_h=0.028, bolster_w=0.22,
        pleats=4, location=(0.0, yr_s + 0.06, 0.474), rotation=(0.10, 0.0, 0.0),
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
        width=1.16, length=0.50, height=0.120, bolster_h=0.034, bolster_w=0.22,
        pleats=4, location=(0.0, yr_s - 0.225, 0.755), rotation=(-math.pi / 2.0 + 0.25, 0.0, 0.0),
        col=col, parent=root_parent, is_backrest=True
    ))
    objs.append(_make_closed_sculpted_cushion(
        "RearSeat_CenterArmrest_Folded",
        width=0.22, length=0.31, height=0.050, bolster_h=0.008, bolster_w=0.20,
        pleats=0, location=(0.0, yr_s - 0.138, 0.722), rotation=(-math.pi / 2.0 + 0.25, 0.0, 0.0),
        mat_outer="anthracite_leather", mat_center="anthracite_leather",
        col=col, parent=root_parent, is_backrest=True
    ))

    # 3 задних L-подголовника на хромированных штырях
    for xh, htag in [(-0.36, "L"), (0.0, "C"), (0.36, "R")]:
        for dx_p, pside in [(-0.056, "L"), (0.056, "R")]:
            objs.append(make_cylinder(f"RearSeat_HeadrestGuide_{htag}_{pside}", radius=0.011, depth=0.024,
                                      segments=14, axis="Z", location=(xh + dx_p, yr_s - 0.285, 0.992),
                                      rotation=(0.25, 0.0, 0.0), mat_name="anthracite_plastic",
                                      col=col, parent=root_parent))
            objs.append(make_cylinder(f"RearSeat_HeadrestPost_{htag}_{pside}", radius=0.005, depth=0.145,
                                      segments=12, axis="Z", location=(xh + dx_p, yr_s - 0.295, 1.020),
                                      rotation=(0.25, 0.0, 0.0), mat_name="chrome",
                                      col=col, parent=root_parent))
        objs.append(_make_closed_sculpted_cushion(
            f"RearSeat_Headrest_{htag}",
            width=0.188, length=0.114, height=0.076, bolster_h=0.008, bolster_w=0.25,
            pleats=0, location=(xh, yr_s - 0.305, 1.066), rotation=(-math.pi / 2.0 + 0.20, 0.0, 0.0),
            mat_outer="anthracite_leather", mat_center="anthracite_leather",
            col=col, parent=root_parent, is_backrest=True
        ))

    for side, tag in [(-1, "L"), (1, "R")]:
        sb_o = make_box(f"RearSeat_SideBolster_Fixed_{tag}", size=(0.074, 0.155, 0.29),
                        location=(side * 0.580, yr_s - 0.21, 0.742), rotation=(0.24, 0.0, 0.0),
                        bevel=0.020, bevel_segs=3, mat_name="anthracite_leather", col=col, parent=root_parent)
        add_subsurf(sb_o, 1, 1)
        objs.append(sb_o)

    return objs


def _build_carpet_headliner_and_avant_trunk(col, root_parent):
    """
    Тёмно-антрацитовый ковролин пола салона, светло-серый длинный потолок универсала Avant
    (до Y=-1.89!), плафоны, зеркало, козырьки, ремни безопасности и ПРОСТОРНЫЙ ОТКРЫТЫЙ
    БАГАЖНИК УНИВЕРСАЛА AUDI A4 B5 AVANT (фальшпол, шторка, петли, боковые карманы, запаска)!
    """
    objs = []

    # 1. Антрацитовый ковролин пола салона + 4 формованных коврика
    x_cp_frac = [-1.0, -0.87, -0.63, -0.34, -0.25, -0.18, -0.10, 0.0, 0.10, 0.18, 0.25, 0.34, 0.63, 0.87, 1.0]
    g_carp = []
    for iy in range(28):
        y = -1.22 + (0.945 - (-1.22)) * iy / 27.0
        hw_c = 0.70 if y > -0.90 else (0.70 - 0.13 * min(1.0, (-0.90 - y) / 0.28))
        row = [Vector((uf * hw_c, y, BS.eval_floorpan_z(uf * hw_c, y) + 0.034)) for uf in x_cp_frac]
        g_carp.append(row)
    objs.append(create_mesh_object("Interior_Floor_Carpet_Sculpted", build_grid_bmesh(g_carp),
                                   mat_name="anthracite_carpet", col=col, parent=root_parent, smooth=True))

    for (mx, my, ln, mtag) in [
        (-0.43,  0.35, 0.44, "FL"),
        ( 0.43,  0.35, 0.44, "FR"),
        (-0.43, -0.47, 0.36, "RL"),
        ( 0.43, -0.47, 0.36, "RR"),
    ]:
        z_mat = BS.eval_floorpan_z(mx, my) + 0.038
        objs.append(make_box(f"Interior_FloorMat_Audi_{mtag}", size=(0.40, ln, 0.008),
                             location=(mx, my, z_mat), bevel=0.016, bevel_segs=3,
                             mat_name="anthracite_sport_cloth", col=col, parent=root_parent))
        if mtag == "FL":
            objs.append(make_box("Interior_FloorMat_HeelPad_FL", size=(0.19, 0.13, 0.004),
                                 location=(mx + 0.04, my + 0.09, z_mat + 0.005), bevel=0.006,
                                 mat_name="anthracite_carpet", col=col, parent=root_parent))

    # 2. Длинный потолок универсала Avant (4 патча вокруг открытого люка, до самого края 5-й двери Y=-1.89!)
    def make_hl_patch(name, x0, x1, y0, y1, nx=10, ny=8):
        g = []
        for iy in range(ny):
            y = y0 + (y1 - y0) * iy / (ny - 1)
            xr, _, _ = BS.eval_greenhouse_rail(y)
            xr_in = xr - 0.066
            row = []
            for ix in range(nx):
                u = ix / (nx - 1)
                xa = math.copysign(xr_in, x0) if abs(x0) > 0.45 else x0
                xb = math.copysign(xr_in, x1) if abs(x1) > 0.45 else x1
                x = xa + (xb - xa) * u
                row.append(Vector((x, y, BS.eval_roof_z(x, y) - 0.028)))
            g.append(row)
        o = create_mesh_object(name, build_grid_bmesh(g), mat_name="headliner_grey",
                               col=col, parent=root_parent, smooth=True)
        add_solidify(o, thickness=0.007, offset=-1.0)
        return o

    objs.append(make_hl_patch("Interior_Headliner_Front",  -0.54,  0.54,  0.042,  0.160, nx=16, ny=5))
    objs.append(make_hl_patch("Interior_Headliner_Rear",   -0.54,  0.54, -1.890, -0.342, nx=16, ny=18))
    objs.append(make_hl_patch("Interior_Headliner_Side_L", -0.54, -0.342, -0.340, 0.040, nx=5, ny=10))
    objs.append(make_hl_patch("Interior_Headliner_Side_R",  0.342,  0.54, -0.340, 0.040, nx=5, ny=10))

    objs.append(make_box("Interior_DomeLight_Front", size=(0.155, 0.105, 0.020),
                         location=(0.0, 0.100, 1.356), bevel=0.006,
                         mat_name="interior_light_grey", col=col, parent=root_parent))
    objs.append(make_box("Interior_DomeLight_AvantCargo", size=(0.115, 0.055, 0.014),
                         location=(0.0, -1.520, 1.372), bevel=0.004,
                         mat_name="interior_light_grey", col=col, parent=root_parent))

    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Interior_SunVisor_{tag}", size=(0.32, 0.125, 0.016),
                             location=(side * 0.28, 0.200, 1.318), rotation=(-0.35, 0.0, 0.0), bevel=0.007,
                             mat_name="headliner_grey", col=col, parent=root_parent))
        objs.append(make_box(f"Interior_Seatbelt_Strap_{tag}", size=(0.006, 0.044, 0.82),
                             location=(side * 0.620, S.Y_B_PILLAR - 0.015, 0.775),
                             rotation=(0.0, -side * 0.18, 0.0),
                             mat_name="seatbelt_black", col=col, parent=root_parent))
        objs.append(make_box(f"Interior_BPillar_Trim_{tag}", size=(0.028, 0.088, 0.87),
                             location=(side * 0.634, S.Y_B_PILLAR, 0.805),
                             rotation=(0.0, -side * 0.18, 0.0), bevel=0.009,
                             mat_name="anthracite_plastic", col=col, parent=root_parent))
        for yr_g, gtag in [(-0.08, "Front"), (-0.75, "Rear")]:
            objs.append(make_box(f"Roof_GrabHandle_{gtag}_{tag}", size=(0.022, 0.150, 0.024),
                                 location=(side * 0.492, yr_g, 1.356), bevel=0.006,
                                 mat_name="headliner_grey", col=col, parent=root_parent))

    # Салонное зеркало заднего вида
    objs.append(make_tube_along_points(
        "Interior_RearView_MirrorStalk",
        [(0.0, 0.145, 1.358), (0.0, 0.240, 1.316), (0.0, 0.295, 1.252)],
        radius=0.007, segments=10, samples=10, mat_name="trim_black_matte", col=col, parent=root_parent
    ))
    objs.append(make_box("Interior_RearView_Mirror", size=(0.215, 0.030, 0.052),
                         location=(0.0, 0.295, 1.234), bevel=0.012,
                         mat_name="trim_black_matte", col=col, parent=root_parent))
    objs.append(make_box("Interior_RearView_MirrorGlass", size=(0.200, 0.004, 0.042),
                         location=(0.0, 0.279, 1.234), mat_name="mirror_chrome",
                         col=col, parent=root_parent))

    # 3. ОТКРЫТЫЙ ПРОСТОРНЫЙ БАГАЖНИК УНИВЕРСАЛА AUDI A4 B5 AVANT (БЕЗ седановской перегородки!)
    objs.append(make_box("Trunk_Avant_LoadFloor", size=(1.08, 0.90, 0.020),
                         location=(0.0, -1.68, 0.492), bevel=0.006,
                         mat_name="trunk_carpet", col=col, parent=root_parent))
    objs.append(make_box("Trunk_Floor_LiftHandle", size=(0.092, 0.044, 0.010),
                         location=(0.0, -2.04, 0.504), bevel=0.003,
                         mat_name="trim_black_matte", col=col, parent=root_parent))
    for tx_l in [-0.46, 0.46]:
        for ty_l in [-1.32, -2.02]:
            objs.append(make_box(f"Trunk_TieDownLoop_{int(tx_l*10)}_{int(ty_l*10)}", size=(0.030, 0.038, 0.012),
                                 location=(tx_l, ty_l, 0.506), bevel=0.003,
                                 mat_name="chrome", col=col, parent=root_parent))

    # Высокие ковровые боковины багажника Avant + арки + боковые дверцы + рельсы шторки
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Trunk_SideTrim_Lower_{tag}", size=(0.088, 0.88, 0.385),
                             location=(side * 0.562, -1.66, 0.688), bevel=0.016,
                             mat_name="trunk_carpet", col=col, parent=root_parent))
        objs.append(make_box(f"Trunk_WheelArch_CarpetCover_{tag}", size=(0.138, 0.44, 0.235),
                             location=(side * 0.515, -1.42, 0.625), bevel=0.034,
                             mat_name="trunk_carpet", col=col, parent=root_parent))
        objs.append(make_box(f"Trunk_SideStorage_AccessDoor_{tag}", size=(0.020, 0.26, 0.190),
                             location=(side * 0.514, -1.84, 0.695), bevel=0.006,
                             mat_name="anthracite_plastic", col=col, parent=root_parent))
        objs.append(make_box(f"Trunk_CargoCover_SideRail_{tag}", size=(0.068, 0.86, 0.030),
                             location=(side * 0.560, -1.66, 0.882), bevel=0.006,
                             mat_name="anthracite_plastic", col=col, parent=root_parent))
    objs.append(make_cylinder("Trunk_12V_PowerSocket", radius=0.015, depth=0.024, segments=16,
                              axis="X", location=(0.512, -1.94, 0.815),
                              mat_name="trim_black_matte", col=col, parent=root_parent))

    # Выдвижная кассета-шторка багажника Avant (наполовину выдвинута для наглядного обзора!)
    objs.append(make_box("Trunk_CargoCover_Cassette", size=(1.16, 0.086, 0.076),
                         location=(0.0, -1.265, 0.880), bevel=0.014,
                         mat_name="anthracite_plastic", col=col, parent=root_parent))
    objs.append(make_box("Trunk_CargoCover_RetractSheet", size=(1.06, 0.34, 0.008),
                         location=(0.0, -1.475, 0.882), bevel=0.002,
                         mat_name="anthracite_sport_cloth", col=col, parent=root_parent))
    objs.append(make_box("Trunk_CargoCover_PullBar", size=(1.08, 0.032, 0.020),
                         location=(0.0, -1.650, 0.882), bevel=0.006,
                         mat_name="trim_black_matte", col=col, parent=root_parent))

    # Органайзер инструмента с домкратом строго внутри обода запаски (Y = S.Y_SPARE_WELL = -1.735)
    objs.append(make_cylinder("Trunk_ToolKit_FoamTray", radius=0.145, depth=0.055, segments=24,
                              axis="Z", location=(0.0, S.Y_SPARE_WELL, 0.295), bevel=0.008,
                              mat_name="trim_black_matte", col=col, parent=root_parent))
    objs.append(make_box("Trunk_Scissor_Jack", size=(0.175, 0.056, 0.036),
                         location=(0.0, S.Y_SPARE_WELL, 0.312), bevel=0.004,
                         mat_name="forged_steel", col=col, parent=root_parent))

    return objs


def build_interior_audi_avant(root_parent):
    """Собирает весь спортивный антрацитовый салон и багажник универсала Audi A4 B5 Avant."""
    col = get_or_create_collection("09_Interior_Audi_Anthracite")
    _build_dashboard_and_console(col, root_parent)
    _, sw_piv = _build_steering_and_pedals(col, root_parent)
    _build_seats_audi_sport(col, root_parent)
    _build_carpet_headliner_and_avant_trunk(col, root_parent)
    return sw_piv
