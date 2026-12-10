# -*- coding: utf-8 -*-
"""
Культовые детали экстерьера Mercedes-Benz C-Class W202 (1997 Facelift / Mopf) · C 220 CDI:
1. Передний штутгартский госномер S C2 097 (TÜV 00) в рамке DriveSim.org;
2. Прямоугольно-трапециевидные фары W202 с рифлёным стеклом, 2-секционным хромированным отражателем
   (ближний/дальний H7 + внутренний ПТФ H1) и БЕЛЫМИ угловыми поворотниками Mopf 1997 (фото 02!);
3. Культовые треугольно-клиновидные затемнённые (Mopf 1997) задние фонари W202 (фото 03!):
   глубокий рубиновый низ + дымчато-тёмный ребристый верх (поворотник / ЗХ) с горизонтальными рёбрами;
4. Чистые проёмы лобового и заднего стёкол БЕЗ СТЁКОЛ (резиновые уплотнители, 3-й стоп-сигнал),
   жабо и фирменный ОДИН центральный монодворник Mercedes-Benz (Einarmwischer / Hubwischer!),
   короткая антенна на крыше и световой короб 'Driving School' между люком и антенной!
"""

import math
import bpy
import bmesh
from mathutils import Vector

import specs as S
import body_surface as BS
from geom_utils import (
    get_or_create_collection, make_empty, create_mesh_object, build_grid_bmesh,
    make_box, make_cylinder, make_hollow_cylinder, make_tube_along_points,
    assign_planar_uv,
)
from build_body import _make_conformal_decal


def _build_front_license_plate(col, parent):
    """Передний штутгартский госномер S C2 097 (TÜV 00) в 4-сторонней рамке DriveSim.org на переднем бампере."""
    objs = []
    z_fp = 0.378
    y_fp = BS.eval_front_face_y(0.0, z_fp) + 0.013
    fpl_piv = make_empty("Front_License_Plate_Pivot", location=(0.0, y_fp, z_fp),
                         col=col, parent=parent, size=0.02)
    objs.append(make_box("Front_License_Plate_Backing", size=(0.532, 0.022, 0.132),
                         location=(0.0, -0.011, -0.005), bevel=0.002,
                         mat_name="trim_black_matte", col=col, parent=fpl_piv))
    objs.append(make_box("Front_License_Plate_RimTop", size=(0.534, 0.009, 0.008),
                         location=(0.0, 0.002, 0.059), bevel=0.002,
                         mat_name="trim_black_matte", col=col, parent=fpl_piv))
    objs.append(make_box("Front_License_Plate_RimL", size=(0.008, 0.009, 0.132),
                         location=(-0.264, 0.002, -0.005), bevel=0.002,
                         mat_name="trim_black_matte", col=col, parent=fpl_piv))
    objs.append(make_box("Front_License_Plate_RimR", size=(0.008, 0.009, 0.132),
                         location=( 0.264, 0.002, -0.005), bevel=0.002,
                         mat_name="trim_black_matte", col=col, parent=fpl_piv))
    objs.append(make_box("Front_License_Plate_RimBot", size=(0.534, 0.009, 0.019),
                         location=(0.0, 0.002, -0.064), bevel=0.002,
                         mat_name="trim_black_matte", col=col, parent=fpl_piv))
    g_fh = [
        [Vector(( 0.255, 0.0068, -0.0725)), Vector((-0.255, 0.0068, -0.0725))],
        [Vector(( 0.255, 0.0068, -0.0555)), Vector((-0.255, 0.0068, -0.0555))],
    ]
    objs.append(_make_conformal_decal("Front_PlateHolder_Text", g_fh, [0.0, 1.0], [0.0, 1.0],
                                      "plate_holder_drivesim", col=col, parent=fpl_piv, flip_normal=False))
    fp_obj = make_box("Front_License_Plate", size=(0.520, 0.004, 0.112),
                      location=(0.0, 0.0025, 0.0), bevel=0.001,
                      mat_name="license_plate", col=col, parent=fpl_piv)
    assign_planar_uv(fp_obj.data, axis="Y", flip_x=True, flip_y=False)
    objs.append(fp_obj)
    for x_sc, stag in [(-0.205, "L"), (0.205, "R")]:
        objs.append(make_cylinder(f"Front_License_Plate_Bolt_{stag}", radius=0.0032, depth=0.003,
                                  segments=12, axis="Y", location=(x_sc, 0.0052, 0.0),
                                  mat_name="chrome", col=col, parent=fpl_piv))
    return objs


def _build_headlights_w202_mopf(col, parent):
    """
    Прямоугольно-трапециевидные фары Mercedes-Benz W202 (1997 Mopf — фото 02 и 04!):
    - Основной блок (|X| = 0.296 .. 0.625): рифлёное прозрачное стекло Bosch/Valeo,
      внутри двойной прямоугольно-параболический зеркальный отражатель (внутренний ПТФ/дальний H1 +
      наружный основной ближний/дальний H7 с антибликовым колпачком);
    - Отдельный БЕЛЫЙ/ПРОЗРАЧНЫЙ угловой поворотник Mopf 1997 (|X| = 0.626 .. край крыла),
      заворачивающий в вырез переднего крыла (Y=1.845..1.875) с янтарной лампой PY21W внутри!
    - Полностью замкнутый герметичный чёрный корпус с пыльниками сзади (0 щелей, 0 mm BVH!).
    """
    objs = []
    for side, tag in [(-1, "L"), (1, "R")]:
        n_z = 10
        g_main, g_turn = [], []

        for iz in range(n_z):
            tz = iz / (n_z - 1)
            row_m = []
            # Внутренний край фары повторяет наклон трапециевидной решётки радиатора (0.286..0.312)!
            x_in = 0.286 + 0.026 * tz
            x_split = 0.624
            for ix in range(15):
                tx = ix / 14.0
                ax = x_in * (1.0 - tx) + x_split * tx
                z_bot = BS.eval_headlight_bot_z(ax)
                z_top = BS.eval_headlight_top_z(ax)
                z = z_bot * (1.0 - tz) + z_top * tz
                y = BS.eval_front_face_y(ax, z) + 0.006
                row_m.append(Vector((side * ax, y, z)))
            g_main.append(row_m)

            # Белый угловой поворотник Mopf 1997 (от x_split=0.626 до выреза переднего крыла!)
            y_cut = 1.845 + (1.885 - 1.845) * (tz ** 1.10)
            z_out_bot = BS.eval_headlight_bot_z(0.720)
            z_out_top = BS.eval_z_belt(y_cut) - 0.004
            z_out = z_out_bot * (1.0 - tz) + z_out_top * tz
            x_out_lim = BS.eval_body_side_x(y_cut, z_out, include_wheel_flare=False) - 0.001
            x_cor = min(0.718, x_out_lim - 0.020)
            row_t = []
            for ix in range(9):
                u = ix / 8.0
                if u <= 0.55:
                    u1 = u / 0.55
                    ax = 0.626 * (1.0 - u1) + x_cor * u1
                    z = BS.eval_headlight_bot_z(ax) * (1.0 - tz) + BS.eval_headlight_top_z(ax) * tz
                    y = BS.eval_front_face_y(ax, z) + 0.006
                else:
                    u2 = (u - 0.55) / 0.45
                    z_c = BS.eval_headlight_bot_z(x_cor) * (1.0 - tz) + BS.eval_headlight_top_z(x_cor) * tz
                    y_c = BS.eval_front_face_y(x_cor, z_c) + 0.006
                    ax = x_cor * (1.0 - u2) + x_out_lim * u2
                    z = z_c * (1.0 - u2) + z_out * u2
                    y = y_c * (1.0 - u2) + min(y_cut, y_c - 0.006) * u2
                row_t.append(Vector((side * ax, y, z)))
            g_turn.append(row_t)

        g_main_o = [list(reversed(r)) for r in g_main] if side < 0 else g_main
        g_turn_o = [list(reversed(r)) for r in g_turn] if side < 0 else g_turn

        hl_lens = create_mesh_object(f"Headlight_FlutedLens_{tag}", build_grid_bmesh(g_main_o),
                                     mat_name="glass_headlight", col=col, parent=parent, smooth=True)
        assign_planar_uv(hl_lens.data, axis="Y")
        objs.append(hl_lens)

        turn_lens = create_mesh_object(f"Headlight_WhiteTurnMopf_{tag}", build_grid_bmesh(g_turn_o),
                                       mat_name="glass_turn_clear", col=col, parent=parent, smooth=True)
        assign_planar_uv(turn_lens.data, axis="Y")
        objs.append(turn_lens)

        # Вертикальная разделительная полоска между основной фарой и белым угловым поворотником W202!
        div_pts = [Vector((g_main[iz][-1].x, g_main[iz][-1].y - 0.002, g_main[iz][-1].z)) for iz in range(n_z)]
        objs.append(make_tube_along_points(f"Headlight_TurnDivider_{tag}", div_pts, radius=0.0032,
                                           segments=8, samples=10, mat_name="rubber_black",
                                           col=col, parent=parent))

        # Единый периметр всей фары (уплотнитель + замкнутый чёрный корпус на 14 см внутрь!)
        g_full = [g_main[iz] + g_turn[iz][1:] for iz in range(n_z)]
        seal_pts = (
            [Vector((p.x, p.y - 0.0025, p.z)) for p in g_full[0]]
            + [Vector((g_full[iz][-1].x, g_full[iz][-1].y - 0.0025, g_full[iz][-1].z)) for iz in range(1, n_z)]
            + [Vector((p.x, p.y - 0.0025, p.z)) for p in reversed(g_full[-1][:-1])]
            + [Vector((g_full[iz][0].x, g_full[iz][0].y - 0.0025, g_full[iz][0].z)) for iz in range(n_z - 2, 0, -1)]
        )
        objs.append(make_tube_along_points(f"Headlight_Perimeter_Seal_{tag}", seal_pts,
                                           radius=0.0034, segments=8, samples=len(seal_pts), closed=True,
                                           mat_name="rubber_black", col=col, parent=parent))

        cx_h, cz_h = side * 0.520, 0.640
        g_back = []
        for dep, shrink in [(0.008, 0.985), (0.048, 0.94), (0.145, 0.84)]:
            g_back.append([Vector((cx_h + (p.x - cx_h) * shrink, p.y - dep, cz_h + (p.z - cz_h) * shrink - 0.002))
                           for p in seal_pts])
        c_rear = Vector((cx_h, BS.eval_front_face_y(0.520, 0.640) - 0.152, cz_h))
        g_back.append([c_rear for _ in seal_pts])
        objs.append(create_mesh_object(f"Headlight_Housing_Shell_{tag}",
                                       build_grid_bmesh(g_back, closed_v=True),
                                       mat_name="trim_black_matte", col=col, parent=parent,
                                       smooth=True, edge_split_deg=45.0))

        # Задние пыльники ламп
        yc_rear = BS.eval_front_face_y(0.520, 0.640) - 0.148
        for dx_cap, cname in [(-0.085, "FogInner"), (0.055, "MainH7")]:
            objs.append(make_cylinder(f"Headlight_DustCap_{cname}_{tag}", radius=0.032, depth=0.026,
                                      segments=20, axis="Y",
                                      location=(cx_h + side * dx_cap, yc_rear + 0.002, 0.640),
                                      mat_name="rubber_black", col=col, parent=parent))

        # Внутренний зеркальный параболический отражатель W202 (2 секции, жёстко сопряжены с корпусом и лампами -> 0 mm BVH!)
        for (ax_c, rx_r, rz_r, rtag) in [
            (0.388, 0.064, 0.054, "InnerFog"),
            (0.538, 0.072, 0.060, "OuterMain"),
        ]:
            yc_r = BS.eval_front_face_y(ax_c, 0.642) - 0.022
            g_ref = []
            for ir in range(6):
                tr = ir / 5.0
                rr = 0.22 + 0.78 * tr
                dy_p = -0.058 * (1.0 - tr * tr)
                row_r = []
                for ka in range(24):
                    a = 2.0 * math.pi * ka / 24.0
                    ca, sa = math.cos(a), math.sin(a)
                    ux = math.copysign(abs(ca) ** 0.65, ca) * rx_r * rr
                    uz = math.copysign(abs(sa) ** 0.65, sa) * rz_r * rr
                    row_r.append(Vector((side * ax_c + ux, yc_r + dy_p, 0.642 + uz)))
                g_ref.append(row_r)
            objs.append(create_mesh_object(f"Headlight_Reflector_{rtag}_{tag}",
                                           build_grid_bmesh(g_ref, closed_v=True),
                                           mat_name="mirror_chrome", col=col, parent=parent, smooth=True))
            # Галогеновая лампа с цоколем (соединяет отражатель с задним корпусом фары -> 0 mm BVH!) + колпачок!
            objs.append(make_cylinder(f"Headlight_Bulb_{rtag}_{tag}", radius=0.012, depth=0.078,
                                      segments=16, axis="Y",
                                      location=(side * ax_c, yc_r - 0.062, 0.642),
                                      mat_name="bulb_halogen", col=col, parent=parent))
            objs.append(make_cylinder(f"Headlight_BulbCap_{rtag}_{tag}", radius=0.015, depth=0.012,
                                      segments=16, axis="Y",
                                      location=(side * ax_c, yc_r - 0.022, 0.642),
                                      mat_name="headlight_dark_chrome", col=col, parent=parent))

        # Серебристый отражатель + янтарная лампа PY21W внутри белого углового поворотника Mopf 1997!
        ax_tn = 0.678
        y_tn = BS.eval_front_face_y(ax_tn, 0.646) - 0.032
        objs.append(make_cylinder(f"Headlight_TurnReflector_{tag}", radius=0.036, depth=0.022,
                                  segments=20, axis="Y", location=(side * ax_tn, y_tn - 0.012, 0.646),
                                  rotation=(0.0, 0.0, -side * 0.42), mat_name="mirror_chrome",
                                  col=col, parent=parent))
        objs.append(make_cylinder(f"Headlight_TurnBulb_Amber_{tag}", radius=0.014, depth=0.022,
                                  segments=18, axis="Y", location=(side * ax_tn, y_tn + 0.002, 0.646),
                                  rotation=(0.0, 0.0, -side * 0.42), mat_name="amber_bulb",
                                  col=col, parent=parent))

    return objs


def _build_taillights_w202_mopf(col, parent):
    """
    КУЛЬТОВЫЕ ТРЕУГОЛЬНО-КЛИНОВИДНЫЕ ЗАТЕМНЁННЫЕ (MOPF 1997) ЗАДНИЕ ФОНАРИ MERCEDES-BENZ W202 (фото 03!):
    - Выразительная треугольно-клиновидная форма: широкий внизу (X = 0.548 .. край крыла) и
      узкий скруглённый клин вверху (X = 0.692 .. край крыла) строго по BS.eval_taillight_w202_in_x(z)!
    - Аутентичная раскладка Mopf 1997 (1-в-1 с фото 03!):
      * Нижняя секция (Z = 0.558 .. 0.678): глубокий РУБИНОВО-КРАСНЫЙ (габарит / стоп / катафот);
      * Верхние 2/3 (Z = 0.678 .. 0.904): ЗАТЕМНЁННАЯ ДЫМЧАТО-ТЁМНАЯ РЕБРИСТАЯ секция (smoked Mopf!)
        с 5 объёмными горизонтальными рёбрами-канавками Mercedes (защита от грязи!) и лампами внутри!
    - Полностью замкнутый герметичный чёрный корпус + резиновый уплотнитель по периметру (0 mm BVH!).
    """
    objs = []
    z_bot_tl = 0.558
    z_mid_tl = 0.676
    z_top_tl = 0.900

    for side, tag in [(-1, "L"), (1, "R")]:
        def _tl_pt(tx, z, dy_off=0.0):
            tz = max(0.0, min(1.0, (z - z_bot_tl) / (z_top_tl - z_bot_tl)))
            x_in = BS.eval_taillight_w202_in_x(z)
            y_cut = -2.135 + (-2.155 - (-2.135)) * (tz ** 0.92)
            x_side = BS.eval_body_side_x(y_cut, z, include_wheel_flare=False) - 0.001
            # Скруглённый наружный угол фонаря W202 (у вершины треугольника становится узким и острым!)
            x_cor = min(x_side - 0.022, max(x_in + 0.015, 0.728 - 0.020 * tz))
            if tx <= 0.64:
                u = tx / 0.64
                ax = x_in * (1.0 - u) + x_cor * u
                y = BS.eval_rear_face_y(ax, z) - 0.005 + dy_off
            else:
                u = (tx - 0.64) / 0.36
                ang = u * math.pi * 0.5
                y_c = BS.eval_rear_face_y(x_cor, z) - 0.005 + dy_off
                ax = x_cor + (x_side - x_cor) * math.sin(ang)
                y = y_c + (y_cut - y_c) * (1.0 - math.cos(ang))
            # Деликатные горизонтальные рёбра-канавки W202 без зеркальных белых бликов в ортографии!
            if dy_off == 0.0:
                rib_wave = 0.00035 * math.sin((z - z_bot_tl) / 0.036 * 2.0 * math.pi)
                y -= rib_wave * math.sin(tx * math.pi)
            return Vector((side * ax, y, z))

        sections = [
            ("LowerRuby",      z_bot_tl, z_mid_tl, "taillight_red"),
            ("UpperSmokedMopf", z_mid_tl, z_top_tl, "taillight_smoked_mopf"),
        ]
        top_edge_pts, bot_edge_pts, in_edge_pts, side_edge_pts = [], [], [], []
        for s_tag, z0, z1, mat in sections:
            nz_s = 12 if s_tag == "UpperSmokedMopf" else 8
            g_tl = []
            for iz in range(nz_s):
                tz = iz / (nz_s - 1)
                z = z0 * (1.0 - tz) + z1 * tz
                row = [_tl_pt(ix / 13.0, z, dy_off=0.0) for ix in range(14)]
                g_tl.append(row)
                if s_tag == "UpperSmokedMopf" and iz == nz_s - 1:
                    top_edge_pts = row
                if s_tag == "LowerRuby" and iz == 0:
                    bot_edge_pts = row
                in_edge_pts.append(row[0])
                side_edge_pts.append(row[-1])
            g_tl_o = [list(reversed(r)) for r in g_tl] if side < 0 else g_tl
            tl_o = create_mesh_object(f"Taillight_{s_tag}_{tag}", build_grid_bmesh(g_tl_o),
                                      mat_name=mat, col=col, parent=parent, smooth=True)
            assign_planar_uv(tl_o.data, axis="Y")
            objs.append(tl_o)

        def _tl_back_pt(p, tx_frac):
            dy_in = 0.058 * (1.0 - 0.55 * (tx_frac ** 1.5))
            return Vector((p.x, p.y + dy_in, p.z))

        # Замкнутый герметичный чёрный корпус и уплотнитель фонаря (0 щелей!)
        n_te = len(top_edge_pts)
        objs.append(create_mesh_object(f"Taillight_TopCap_{tag}",
                                       build_grid_bmesh([top_edge_pts, [_tl_back_pt(p, i / (n_te - 1)) for i, p in enumerate(top_edge_pts)]]),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=True))
        n_be = len(bot_edge_pts)
        objs.append(create_mesh_object(f"Taillight_BotCap_{tag}",
                                       build_grid_bmesh([bot_edge_pts, [_tl_back_pt(p, i / (n_be - 1)) for i, p in enumerate(bot_edge_pts)]]),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=True))
        objs.append(create_mesh_object(f"Taillight_InnerWall_{tag}",
                                       build_grid_bmesh([in_edge_pts, [_tl_back_pt(p, 0.0) for p in in_edge_pts]]),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=True))

        seal_loop = (
            [Vector((p.x, p.y + 0.002, p.z)) for p in bot_edge_pts]
            + [Vector((p.x, p.y + 0.002, p.z)) for p in side_edge_pts[1:]]
            + [Vector((p.x, p.y + 0.002, p.z)) for p in reversed(top_edge_pts[:-1])]
            + [Vector((p.x, p.y + 0.002, p.z)) for p in reversed(in_edge_pts[1:-1])]
        )
        objs.append(make_tube_along_points(f"Taillight_Perimeter_Seal_{tag}", seal_loop,
                                           radius=0.0036, segments=8, samples=len(seal_loop),
                                           closed=True, mat_name="rubber_black", col=col, parent=parent))

        # Внутренние отражатели: рубиновый внизу + дымчато-тёмный вверху + 5 контрастных горизонтальных полок-рёбер!
        g_red_bk = [[_tl_pt(0.04 + 0.88 * ix / 11.0, z_bot_tl + 0.006 + (z_mid_tl - z_bot_tl - 0.010) * iz / 5.0, dy_off=0.032)
                     for ix in range(12)] for iz in range(6)]
        objs.append(create_mesh_object(f"Taillight_RubyReflector_{tag}", build_grid_bmesh(g_red_bk),
                                       mat_name="taillight_reflector_red", col=col, parent=parent, smooth=True))
        g_smk_bk = [[_tl_pt(0.04 + 0.88 * ix / 11.0, z_mid_tl + 0.004 + (z_top_tl - z_mid_tl - 0.010) * iz / 6.0, dy_off=0.032)
                     for ix in range(12)] for iz in range(7)]
        objs.append(create_mesh_object(f"Taillight_SmokedReflector_{tag}", build_grid_bmesh(g_smk_bk),
                                       mat_name="taillight_smoked_reflector", col=col, parent=parent, smooth=True))

        # Выразительные тёмные горизонтальные перегородки-рёбра Mopf (дают культовую полосатую графику фото 03!)
        for z_sh, s_nm, m_sh in [
            (0.618, "RibRed1",  "taillight_reflector_red"),
            (0.680, "Divider1", "trim_black_matte"),
            (0.735, "RibSmk1",  "trim_black_matte"),
            (0.788, "RibSmk2",  "trim_black_matte"),
            (0.840, "RibSmk3",  "trim_black_matte"),
        ]:
            g_sh = [
                [_tl_pt(0.02 + 0.94 * ix / 11.0, z_sh, dy_off=0.004) for ix in range(12)],
                [_tl_pt(0.02 + 0.94 * ix / 11.0, z_sh, dy_off=0.034) for ix in range(12)],
            ]
            objs.append(create_mesh_object(f"Taillight_HorizontalRib_{s_nm}_{tag}", build_grid_bmesh(g_sh),
                                           mat_name=m_sh, col=col, parent=parent, smooth=False))

        # Лампы внутри (стоп/габарит в рубиновой секции + поворотник и ЗХ в дымчатой секции)
        ang_tl = side * 0.24
        for (ax_b, z_b, m_b, btag) in [
            (0.640, 0.618, "bulb_halogen", "Brake"),
            (0.675, 0.728, "amber_bulb",   "Turn"),
            (0.695, 0.802, "bulb_halogen", "Reverse"),
        ]:
            yb = BS.eval_rear_face_y(ax_b, z_b) + 0.018
            objs.append(make_cylinder(f"Taillight_Bulb_{btag}_{tag}", radius=0.012, depth=0.018,
                                      segments=16, axis="Y", location=(side * ax_b, yb, z_b),
                                      rotation=(0.0, 0.0, ang_tl), mat_name=m_b, col=col, parent=parent))

        # Задняя герметичная стенка корпуса фонаря
        g_bh = [[_tl_back_pt(_tl_pt(ix / 9.0, z_bot_tl + (z_top_tl - z_bot_tl) * iz / 10.0), ix / 9.0)
                 for ix in range(10)] for iz in range(11)]
        objs.append(create_mesh_object(f"Taillight_Housing_{tag}", build_grid_bmesh(g_bh),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=True))

    return objs


def _build_windshields_monowiper_antenna_roofsign(col, parent):
    """
    - Чистые проёмы лобового и заднего стёкол БЕЗ СТЁКОЛ (только уплотнители + 3-й стоп-сигнал);
    - Жабо и ФИРМЕННЫЙ ОДИН ЦЕНТРАЛЬНЫЙ МОНОДВОРНИК MERCEDES-BENZ (Einarmwischer / Hubwischer!);
    - Короткая антенна на крыше у заднего окна + световой короб 'Driving School' между люком и антенной!
    """
    objs = []

    # 1. Резиновый уплотнитель проёма лобового стекла (Y = 0.775 .. 0.120)
    ws_ring = []
    for k in range(10):
        x = -0.745 + 1.490 * k / 9.0
        ws_ring.append(Vector((x, 0.775, BS.eval_roof_z(x, 0.775) - 0.008)))
    for k in range(1, 14):
        y = 0.775 + (0.120 - 0.775) * k / 13.0
        xr, zr, _ = BS.eval_greenhouse_rail(y)
        ws_ring.append(Vector((xr - 0.044, y, zr - 0.010)))
    for k in range(1, 10):
        x = 0.562 - 1.124 * k / 9.0
        ws_ring.append(Vector((x, 0.120, BS.eval_roof_z(x, 0.120) - 0.008)))
    for k in range(1, 13):
        y = 0.120 + (0.775 - 0.120) * k / 13.0
        xr, zr, _ = BS.eval_greenhouse_rail(y)
        ws_ring.append(Vector((-(xr - 0.044), y, zr - 0.010)))
    objs.append(make_tube_along_points("Windshield_Opening_Seal", ws_ring, radius=0.0065, segments=8,
                                       samples=len(ws_ring), closed=True, mat_name="rubber_black",
                                       col=col, parent=parent))

    # 2. Резиновый уплотнитель проёма заднего стекла (Y = -0.840 .. -1.592)
    rw_ring = []
    for k in range(10):
        x = -0.576 + 1.152 * k / 9.0
        rw_ring.append(Vector((x, -0.840, BS.eval_roof_z(x, -0.840) - 0.006)))
    for k in range(1, 14):
        y = -0.840 + (-1.592 - (-0.840)) * k / 13.0
        xr, zr, _ = BS.eval_greenhouse_rail(y)
        rw_ring.append(Vector((xr - 0.038, y, zr - 0.006)))
    for k in range(1, 10):
        x = 0.730 - 1.460 * k / 9.0
        rw_ring.append(Vector((x, -1.592, BS.eval_roof_z(x, -1.592) - 0.004)))
    for k in range(1, 13):
        y = -1.592 + (-0.840 - (-1.592)) * k / 13.0
        xr, zr, _ = BS.eval_greenhouse_rail(y)
        rw_ring.append(Vector((-(xr - 0.038), y, zr - 0.006)))
    objs.append(make_tube_along_points("RearWindow_Opening_Seal", rw_ring, radius=0.0065, segments=8,
                                       samples=len(rw_ring), closed=True, mat_name="rubber_black",
                                       col=col, parent=parent))

    # Третий стоп-сигнал на задней полке салона W202 Mopf
    objs.append(make_box("Third_Brake_Light", size=(0.28, 0.044, 0.026),
                         location=(0.0, -1.515, 0.930), bevel=0.004,
                         mat_name="badge_red", col=col, parent=parent))

    # 3. Пластиковое жабо под лобовым проёмом + КУЛЬТОВЫЙ ОДИН ЦЕНТРАЛЬНЫЙ МОНОДВОРНИК MERCEDES (EINARMWISCHER!)
    g_cowl = []
    for iy, y in enumerate([0.768, 0.805, 0.855]):
        row = [Vector((-0.74 + 1.48 * ix / 15.0, y, BS.eval_roof_z(-0.74 + 1.48 * ix / 15.0, 0.775) - 0.026 - iy * 0.008))
               for ix in range(16)]
        g_cowl.append(row)
    objs.append(create_mesh_object("Windshield_Cowl_Grille", build_grid_bmesh(g_cowl),
                                   mat_name="trim_black_matte", col=col, parent=parent, smooth=True))

    # Массивный центральный эксцентриковый механизм Einarmwischer (X=0.0, Y=0.776 — 100% визитная карточка W202!)
    z_cw = BS.eval_roof_z(0.0, 0.775) - 0.024
    z_top_hub = BS.eval_roof_z(0.0, 0.772) + 0.016
    objs.append(make_cylinder("MonoWiper_Hub_Base", radius=0.052, r_top=0.044, depth=(z_top_hub - z_cw) + 0.012,
                              segments=24, axis="Z", location=(0.0, 0.776, 0.5 * (z_top_hub + z_cw)),
                              bevel=0.006, mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_cylinder("MonoWiper_Hub_Cap", radius=0.036, depth=0.016, segments=22,
                              axis="Z", location=(0.0, 0.776, z_top_hub + 0.006), bevel=0.004,
                              mat_name="gloss_black", col=col, parent=parent))
    # Телескопический рычаг монодворника (уходит вправо-вверх в парковочное положение, как на фото 02!)
    z_m1 = BS.eval_roof_z(0.28, 0.748) + 0.016
    z_m2 = BS.eval_roof_z(0.56, 0.735) + 0.012
    objs.append(make_tube_along_points("MonoWiper_Telescopic_Arm",
                                       [(0.0, 0.776, z_top_hub + 0.004),
                                        (0.14, 0.758, 0.5 * (z_top_hub + z_m1) + 0.005),
                                        (0.30, 0.748, z_m1),
                                        (0.56, 0.736, z_m2)],
                                       radius=0.0085, segments=10, samples=16,
                                       mat_name="trim_black_matte", col=col, parent=parent))
    # Длинная каркасная щётка монодворника (600 мм, от центра до правого края лобового проёма!)
    z_b0 = BS.eval_roof_z(-0.08, 0.752) + 0.010
    z_b1 = BS.eval_roof_z(0.62, 0.732) + 0.009
    objs.append(make_tube_along_points("MonoWiper_Long_Blade",
                                       [(-0.08, 0.752, z_b0), (0.28, 0.744, z_m1 - 0.006), (0.62, 0.732, z_b1)],
                                       radius=0.0075, segments=8, samples=14,
                                       mat_name="rubber_black", col=col, parent=parent))
    objs.append(make_box("MonoWiper_Blade_Joint", size=(0.036, 0.020, 0.016),
                         location=(0.30, 0.746, z_m1 - 0.002), bevel=0.003,
                         mat_name="trim_black_matte", col=col, parent=parent))

    # 4. Короткая задняя антенна на крыше у заднего окна (Y = -0.775)
    y_ant = -0.775
    z_ant = BS.eval_roof_z(0.0, y_ant)
    objs.append(make_box("Roof_Antenna_Base", size=(0.032, 0.062, 0.022),
                         location=(0.0, y_ant, z_ant + 0.009), bevel=0.007,
                         mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_cylinder("Roof_Antenna_Stub", radius=0.0052, r_top=0.0030, depth=0.085, segments=14,
                              axis="Z", location=(0.0, y_ant - 0.012, z_ant + 0.055),
                              rotation=(0.24, 0.0, 0.0), mat_name="trim_black_matte", col=col, parent=parent))

    # 5. Крышный световой короб "Driving School" между люком (-0.380) и антенной (-0.775) -> Y = -0.575!
    y_sign = -0.575
    xr_s, _, _ = BS.eval_greenhouse_rail(y_sign)
    hw_sign = xr_s - 0.056
    z_roof_c = BS.eval_roof_z(0.0, y_sign)
    z_box_bot = z_roof_c + 0.020
    z_box_top = z_box_bot + 0.172

    for side_m, mtag in [(-1, "L"), (1, "R")]:
        xm = side_m * (hw_sign - 0.092)
        zm_roof = BS.eval_roof_z(xm, y_sign)
        h_foot = (z_box_bot - zm_roof) + 0.012
        objs.append(make_box(f"Roof_DrivingSchool_Mount_{mtag}", size=(0.130, 0.140, h_foot),
                             location=(xm, y_sign, zm_roof + h_foot * 0.5 - 0.004), bevel=0.008,
                             mat_name="rubber_black", col=col, parent=parent))
        objs.append(make_box(f"Roof_DrivingSchool_Clamp_{mtag}", size=(0.042, 0.120, h_foot + 0.010),
                             location=(xm, y_sign, zm_roof + h_foot * 0.5), bevel=0.005,
                             mat_name="trim_black_matte", col=col, parent=parent))

    g_sbase = []
    for dy_b, dz_b in [(-0.070, 0.0), (0.070, 0.0), (0.066, 1.0), (-0.066, 1.0)]:
        row_b = []
        for ix in range(14):
            xx = -hw_sign + 2.0 * hw_sign * ix / 13.0
            zr_x = BS.eval_roof_z(xx, y_sign + dy_b)
            row_b.append(Vector((xx, y_sign + dy_b, (zr_x - 0.001) if dz_b == 0.0 else z_box_bot)))
        g_sbase.append(row_b)
    objs.append(create_mesh_object("Roof_DrivingSchool_BaseRail", build_grid_bmesh(g_sbase, closed_u=True),
                                   mat_name="trim_black_matte", col=col, parent=parent,
                                   smooth=True, edge_split_deg=42.0))

    prof_sign = [
        (-0.067, z_box_bot), ( 0.067, z_box_bot), ( 0.064, z_box_bot + 0.018),
        ( 0.035, z_box_top - 0.014), ( 0.025, z_box_top), (-0.025, z_box_top),
        (-0.035, z_box_top - 0.014), (-0.064, z_box_bot + 0.018),
    ]
    bm_sb = bmesh.new()
    x_s_stations = [-hw_sign, -hw_sign + 0.012, -hw_sign + 0.028, hw_sign - 0.028, hw_sign - 0.012, hw_sign]
    sb_rings = []
    for ix, xx in enumerate(x_s_stations):
        sc_end = 0.88 if ix in (0, len(x_s_stations) - 1) else (0.97 if ix in (1, len(x_s_stations) - 2) else 1.0)
        z_mid_s = 0.5 * (z_box_bot + z_box_top)
        sb_rings.append([bm_sb.verts.new((xx, y_sign + py * sc_end, z_mid_s + (pz - z_mid_s) * sc_end))
                         for (py, pz) in prof_sign])
    n_ps = len(prof_sign)
    for ix in range(len(sb_rings) - 1):
        for j in range(n_ps):
            j2 = (j + 1) % n_ps
            bm_sb.faces.new((sb_rings[ix][j], sb_rings[ix + 1][j], sb_rings[ix + 1][j2], sb_rings[ix][j2]))
    bm_sb.faces.new(tuple(reversed(sb_rings[0])))
    bm_sb.faces.new(tuple(sb_rings[-1]))
    bmesh.ops.recalc_face_normals(bm_sb, faces=bm_sb.faces)
    objs.append(create_mesh_object("Roof_DrivingSchool_Housing", bm_sb, mat_name="roof_sign_frame_blue",
                                   col=col, parent=parent, smooth=True, edge_split_deg=45.0))

    hw_face = hw_sign - 0.022
    z_f0, z_f1 = z_box_bot + 0.018, z_box_top - 0.014
    g_sf = [
        [Vector(( hw_face, y_sign + 0.0665, z_f0)), Vector((-hw_face, y_sign + 0.0665, z_f0))],
        [Vector(( hw_face, y_sign + 0.0375, z_f1)), Vector((-hw_face, y_sign + 0.0375, z_f1))],
    ]
    objs.append(_make_conformal_decal("Roof_DrivingSchool_Face_Front", g_sf, [0.0, 1.0], [0.0, 1.0],
                                      "roof_sign_driving_school", col=col, parent=parent, flip_normal=False))
    g_sr = [
        [Vector((-hw_face, y_sign - 0.0665, z_f0)), Vector(( hw_face, y_sign - 0.0665, z_f0))],
        [Vector((-hw_face, y_sign - 0.0375, z_f1)), Vector(( hw_face, y_sign - 0.0375, z_f1))],
    ]
    objs.append(_make_conformal_decal("Roof_DrivingSchool_Face_Rear", g_sr, [0.0, 1.0], [0.0, 1.0],
                                      "roof_sign_driving_school", col=col, parent=parent, flip_normal=False))

    return objs


def build_exterior_details(root_parent):
    col = get_or_create_collection("01_Exterior_Body")
    _build_front_license_plate(col, root_parent)
    _build_headlights_w202_mopf(col, root_parent)
    _build_taillights_w202_mopf(col, root_parent)
    _build_windshields_monowiper_antenna_roofsign(col, root_parent)
