# -*- coding: utf-8 -*-
"""
Детали экстерьера и светотехника VW T4 (70X, рестайлинг 1995 «Langer Vorderwagen», фото 06 & 04):
- Двухъярусные матово-чёрные решётки радиатора:
  * верхняя 3-ламельная решётка с крупной 3D-эмблемой VW по центру и 3D-шильдиком TDI (красная 'I') справа от зрителя (-X, фото 06!);
  * нижняя 2-ламельная решётка прямо под окрашенной белой перемычкой над чёрным бампером;
- Скошенные трапециевидные фары рестайлинга 1995 («Langer Vorderwagen») с рифлёным стеклом +
  отдельные БЕЛЫЕ ПРОЗРАЧНЫЕ угловые поворотники с загибом на крыло (фото 06!);
- Передняя 4-сторонняя рамка номера WOB T4 196 (TÜV 00) с полосой DriveSim.org на чёрном бампере;
- Низкие компактные 3-цветные угловые задние фонари VW T4 (Z = 0.56..0.785, фото 04!):
  * верхняя половина — рубиново-красный габарит/стоп;
  * нижняя наружная секция — янтарно-оранжевый поворотник;
  * нижняя внутренняя секция — белый фонарь заднего хода!
- Открытый проём лобового стекла (БЕЗ стекла!) с уплотнителем, жабо, 2 дворниками и телескопической антенной;
- Двухсторонний крышный световой короб 'Driving School' на плоской высокой крыше микроавтобуса!
"""

import math
import bpy
import bmesh
from mathutils import Vector

import specs as S
import body_surface as BS
from materials import get_material
from build_body import make_conformal_decal
from geom_utils import (
    get_or_create_collection, make_empty, create_mesh_object,
    build_grid_bmesh, make_box, make_cylinder, make_hollow_cylinder,
    make_tube_along_points, add_subsurf, assign_planar_uv,
)


def _build_stacked_grilles_and_front_plate(col, parent):
    """
    Культовый двухъярусный передок VW T4 1995 рестайлинга (фото 06!):
    - Верхняя 3-ламельная матово-чёрная решётка (Z = 0.712..0.854, |x| <= 0.395) с 3D-эмблемой VW и шильдиком TDI (красная I)!
    - Нижняя 2-ламельная матово-чёрная решётка (Z = 0.586..0.674, |x| <= 0.405) прямо над чёрным бампером!
    - Передняя объёмная 4-сторонняя рамка номера WOB T4 196 DriveSim.org на чёрном бампере!
    """
    objs = []

    # 1. ВЕРХНЯЯ 3-ЛАМЕЛЬНАЯ МАТОВО-ЧЁРНАЯ РЕШЁТКА (Z = 0.712..0.854, |x| <= 0.394)
    x_u = 0.394
    z_u0, z_u1 = 0.712, 0.854
    g_uback = [[Vector((-x_u + 2.0 * x_u * ix / 17.0,
                        BS.eval_front_face_y(-x_u + 2.0 * x_u * ix / 17.0, z_u0 + (z_u1 - z_u0) * iz / 5.0) - 0.028,
                        z_u0 + (z_u1 - z_u0) * iz / 5.0))
                for ix in range(18)] for iz in range(6)]
    objs.append(create_mesh_object("UpperGrille_Backing", build_grid_bmesh(g_uback),
                                   mat_name="trim_black_matte", col=col, parent=parent, smooth=True))

    # Наружная матово-чёрная рамка верхней решётки (верх + низ)
    for z_f, ftag in [(z_u0 + 0.005, "Bot"), (z_u1 - 0.005, "Top")]:
        g_fr = []
        for dz, dy in [(-0.005, -0.026), (-0.005, 0.002), (0.005, 0.002), (0.005, -0.026)]:
            g_fr.append([Vector((-x_u + 2.0 * x_u * k / 17.0,
                                 BS.eval_front_face_y(-x_u + 2.0 * x_u * k / 17.0, z_f + dz) + dy,
                                 z_f + dz)) for k in range(18)])
        objs.append(create_mesh_object(f"UpperGrille_Frame_{ftag}", build_grid_bmesh(g_fr, closed_u=True),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=False))

    # 3 чёткие горизонтальные матово-чёрные ламели верхней решётки (фото 06!)
    for il, z_bar in enumerate([0.746, 0.783, 0.820]):
        g_sl = []
        for dz, dy in [(-0.0075, -0.024), (-0.0075, 0.004), (0.0075, 0.002), (0.0075, -0.024)]:
            g_sl.append([Vector((-x_u + 2.0 * x_u * k / 19.0,
                                 BS.eval_front_face_y(-x_u + 2.0 * x_u * k / 19.0, z_bar + dz) + dy,
                                 z_bar + dz)) for k in range(20)])
        objs.append(create_mesh_object(f"UpperGrille_Slat_{il+1}", build_grid_bmesh(g_sl, closed_u=True),
                                       mat_name="trim_black_matte", col=col, parent=parent,
                                       smooth=True, edge_split_deg=38.0))

    # Крупная круглая 3D-эмблема VW по центру верхней решётки (R = 0.068 м — выразительный фирменный знак T4!)
    z_em = 0.783
    y_em = BS.eval_front_face_y(0.0, z_em) + 0.006
    dy_em = BS.eval_front_face_y(0.0, z_em + 0.05) - BS.eval_front_face_y(0.0, z_em - 0.05)
    tilt_em = -math.atan2(dy_em, 0.10)
    vw_piv = make_empty("Front_VW_Emblem_Pivot", location=(0.0, y_em, z_em),
                        rotation=(tilt_em, 0.0, 0.0), col=col, parent=parent, size=0.02)
    objs.append(make_cylinder("Front_VW_Emblem_Backing", radius=0.061, depth=0.018, segments=36,
                              axis="Y", location=(0.0, -0.007, 0.0), mat_name="gloss_black",
                              col=col, parent=vw_piv))
    objs.append(make_hollow_cylinder("Front_VW_Emblem_Ring", r_outer=0.068, r_inner=0.0595, depth=0.015,
                                     segments=36, axis="Y", location=(0.0, 0.002, 0.0),
                                     mat_name="chrome", col=col, parent=vw_piv))
    for (p1, p2) in [
        ((-0.037, 0.047), (-0.013, -0.047)), ((-0.013, -0.047), (0.000, -0.002)),
        ((0.000, -0.002), (0.013, -0.047)),  ((0.013, -0.047), (0.037, 0.047)),
        ((-0.022, 0.052), (0.000, 0.009)),   ((0.000, 0.009),  (0.022, 0.052)),
    ]:
        objs.append(make_tube_along_points("Front_VW_Emblem_Stroke",
                                           [Vector((p1[0], 0.009, p1[1])), Vector((p2[0], 0.009, p2[1]))],
                                           radius=0.0052, segments=8, samples=4,
                                           mat_name="chrome", col=col, parent=vw_piv))

    # 3D-шильдик "TDI" (TD серебро/хром + I красная!) на едином наклонном пивоте по касательной решётки (фото 06!)
    x_tdi = -0.232
    z_tdi = 0.748
    y_tdi = BS.eval_front_face_y(x_tdi, z_tdi) + 0.005
    dy_dx_tdi = (BS.eval_front_face_y(x_tdi + 0.04, z_tdi) - BS.eval_front_face_y(x_tdi - 0.04, z_tdi)) / 0.08
    yaw_tdi = math.atan(dy_dx_tdi)  # точная касательная кривизны решётки на -X!
    tdi_piv = make_empty("Front_Grille_TDI_Pivot", location=(x_tdi, y_tdi, z_tdi),
                         rotation=(tilt_em, 0.0, yaw_tdi), col=col, parent=parent, size=0.015)
    objs.append(make_box("Front_Grille_TDI_BasePlate", size=(0.116, 0.014, 0.036),
                         location=(0.0, -0.004, 0.0), bevel=0.003,
                         mat_name="gloss_black", col=col, parent=tdi_piv))

    def _front_badge(bname, txt, dx_loc, mat_nm):
        fc = bpy.data.curves.new(bname + "_Curve", "FONT")
        fc.body = txt
        fc.size = 0.036
        fc.extrude = 0.0036
        fc.bevel_depth = 0.0005
        fc.align_x = "CENTER"
        fc.align_y = "CENTER"
        fo = bpy.data.objects.new(bname, fc)
        # Локально строго на лицевой стороне подложки (+Y): глядя спереди, +X слева -> 'TD', -X справа -> красная 'I'!
        fo.location = (dx_loc, 0.0055, 0.0)
        fo.rotation_euler = (math.pi * 0.5, 0.0, math.pi)
        fo.data.materials.append(get_material(mat_nm))
        col.objects.link(fo)
        fo.parent = tdi_piv
        return fo

    objs.append(_front_badge("Front_Grille_Badge_TD", "TD",  0.014, "chrome"))
    objs.append(_front_badge("Front_Grille_Badge_I",  "I",  -0.028, "badge_red"))

    # 2. НИЖНЯЯ 2-ЛАМЕЛЬНАЯ МАТОВО-ЧЁРНАЯ РЕШЁТКА (Z = 0.586..0.674, |x| <= 0.405 — фото 06!)
    x_l = 0.405
    z_l0, z_l1 = 0.586, 0.674
    g_lback = [[Vector((-x_l + 2.0 * x_l * ix / 17.0,
                        BS.eval_front_face_y(-x_l + 2.0 * x_l * ix / 17.0, z_l0 + (z_l1 - z_l0) * iz / 4.0) - 0.026,
                        z_l0 + (z_l1 - z_l0) * iz / 4.0))
                for ix in range(18)] for iz in range(5)]
    objs.append(create_mesh_object("LowerGrille_Backing", build_grid_bmesh(g_lback),
                                   mat_name="trim_black_matte", col=col, parent=parent, smooth=True))
    for il, z_bar in enumerate([0.614, 0.646]):
        g_lsl = []
        for dz, dy in [(-0.007, -0.022), (-0.007, 0.003), (0.007, 0.001), (0.007, -0.022)]:
            g_lsl.append([Vector((-x_l + 2.0 * x_l * k / 17.0,
                                  BS.eval_front_face_y(-x_l + 2.0 * x_l * k / 17.0, z_bar + dz) + dy,
                                  z_bar + dz)) for k in range(18)])
        objs.append(create_mesh_object(f"LowerGrille_Slat_{il+1}", build_grid_bmesh(g_lsl, closed_u=True),
                                       mat_name="trim_black_matte", col=col, parent=parent,
                                       smooth=True, edge_split_deg=38.0))

    # 3. ПЕРЕДНЯЯ 4-СТОРОННЯЯ РАМКА ГОСНОМЕРА WOB T4 196 (TÜV 00) С ПОЛОСОЙ DRIVESIM.ORG НА ЧЁРНОМ БАМПЕРЕ!
    z_fp = 0.435
    y_fp = BS.eval_front_face_y(0.0, z_fp) + 0.018
    dy_fp = BS.eval_front_face_y(0.0, z_fp + 0.05) - BS.eval_front_face_y(0.0, z_fp - 0.05)
    tilt_fp = -math.atan2(dy_fp, 0.10)
    fpl_piv = make_empty("Front_License_Plate_Pivot", location=(0.0, y_fp, z_fp),
                         rotation=(tilt_fp, 0.0, 0.0), col=col, parent=parent, size=0.02)
    objs.append(make_box("Front_License_Plate_Plinth", size=(0.530, 0.032, 0.128),
                         location=(0.0, -0.017, -0.004), bevel=0.003,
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
    g_fbot = [
        [Vector(( 0.255, 0.0068, -0.0725)), Vector((-0.255, 0.0068, -0.0725))],
        [Vector(( 0.255, 0.0068, -0.0555)), Vector((-0.255, 0.0068, -0.0555))],
    ]
    objs.append(make_conformal_decal("Front_PlateHolder_Text", g_fbot, [0.0, 1.0], [0.0, 1.0],
                                     "plate_holder_drivesim", col=col, parent=fpl_piv, flip_normal=False))
    pl_f = make_box("Front_License_Plate", size=(0.520, 0.004, 0.112),
                    location=(0.0, 0.0025, 0.0), bevel=0.001,
                    mat_name="license_plate", col=col, parent=fpl_piv)
    assign_planar_uv(pl_f.data, axis="Y", flip_x=True, flip_y=False)
    objs.append(pl_f)
    for x_sc, stag in [(-0.205, "L"), (0.205, "R")]:
        objs.append(make_cylinder(f"Front_License_Plate_Bolt_{stag}", radius=0.0032, depth=0.003,
                                  segments=12, axis="Y", location=(x_sc, 0.0052, 0.0),
                                  mat_name="chrome", col=col, parent=fpl_piv))
    return objs


def _build_headlights_and_white_turns_t4(col, parent):
    """
    Культовые фары VW T4 1995 рестайлинга «Langer Vorderwagen» (фото 06!):
    - Главная скошенная трапециевидная фара H4 (|x| = 0.396..0.728, Z = 0.712..0.854->0.878):
      * глубокий зеркальный прямоугольно-параболический отражатель с галогенной лампой и колпачком;
      * рифлёное стеклянное рассеивающее стекло + чёрный уплотнитель;
    - Отдельный БЕЛЫЙ ПРОЗРАЧНЫЙ УГЛОВОЙ ПОВОРОТНИК (|x| = 0.734..0.855, заворачивает на крыло до Y = 2.095!):
      * чёткий чёрный вертикальный разделительный шов между фарой и поворотником (фото 06!);
      * светлый призматический рассеиватель + хромированный рефлектор + янтарная лампа внутри!
    """
    objs = []
    z_bot = 0.712

    for side, tag in [(-1, "L"), (1, "R")]:
        # === 1. ГЛАВНАЯ СКОШЕННАЯ ФАРА H4 ===
        x_in, x_out = 0.396, 0.728
        nx, nz = 16, 10

        def hl_pt(u, v, y_off=0.0):
            x_mag = x_in + (x_out - x_in) * u
            z_top = BS.eval_headlight_top_z(x_mag)
            z = z_bot + (z_top - z_bot) * v
            y = BS.eval_front_face_y(x_mag, z) + y_off
            return Vector((side * x_mag, y, z))

        g_lens = [[hl_pt(ix / (nx - 1), iz / (nz - 1), y_off=0.003) for ix in range(nx)] for iz in range(nz)]
        if side < 0:
            g_lens = [list(reversed(r)) for r in g_lens]
        lens_o = create_mesh_object(f"Headlight_MainLens_{tag}", build_grid_bmesh(g_lens),
                                    mat_name="glass_headlight", col=col, parent=parent,
                                    smooth=True, edge_split_deg=None)
        assign_planar_uv(lens_o.data, axis="Y")
        add_subsurf(lens_o, 1, 1)
        objs.append(lens_o)

        # Вогнутый параболический хромированный рефлектор H4 (рельефно углубляется к центру лампы!)
        g_refl = []
        for iz in range(nz):
            vf = iz / (nz - 1)
            row = []
            for ix in range(nx):
                uf = ix / (nx - 1)
                d_bowl = -0.020 - 0.056 * math.sin(uf * math.pi) * math.sin(vf * math.pi)
                row.append(hl_pt(uf, vf, y_off=d_bowl))
            g_refl.append(row)
        if side < 0:
            g_refl = [list(reversed(r)) for r in g_refl]
        objs.append(create_mesh_object(f"Headlight_ReflectorBack_{tag}", build_grid_bmesh(g_refl),
                                       mat_name="mirror_chrome", col=col, parent=parent, smooth=True))

        # Замкнутые стенки корпуса и периметральный уплотнитель фары
        perim = ([(k / 9.0, 0.0) for k in range(10)] +
                 [(1.0, k / 5.0) for k in range(1, 6)] +
                 [(1.0 - k / 9.0, 1.0) for k in range(1, 10)] +
                 [(0.0, 1.0 - k / 5.0) for k in range(1, 5)])
        g_hw = [[hl_pt(u, v, y_off=-0.002) for (u, v) in perim],
                [hl_pt(u, v, y_off=-0.072) for (u, v) in perim]]
        objs.append(create_mesh_object(f"Headlight_HousingWalls_{tag}", build_grid_bmesh(g_hw, closed_v=True),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=False))
        objs.append(make_tube_along_points(f"Headlight_Seal_{tag}", [hl_pt(u, v, y_off=-0.001) for (u, v) in perim],
                                           radius=0.0048, segments=6, samples=len(perim), closed=True,
                                           mat_name="rubber_black", col=col, parent=parent))

        # Внутренняя галогенная лампа H4 с антибликовым колпачком + лампа габарита (жёстко вкручена в рефлектор — 0 висящих!)
        p_h4 = hl_pt(0.50, 0.50, y_off=-0.048)
        yaw_h4 = -side * 0.14
        objs.append(make_cylinder(f"HL_H4_SocketBase_{tag}", radius=0.024, depth=0.036, segments=20,
                                  axis="Y", location=p_h4 - Vector((0.0, 0.012, 0.0)),
                                  rotation=(0.0, 0.0, yaw_h4), mat_name="chrome",
                                  col=col, parent=parent))
        objs.append(make_cylinder(f"HL_H4_BulbShield_{tag}", radius=0.015, depth=0.044, segments=18,
                                  axis="Y", location=p_h4 + Vector((0.0, 0.012, 0.0)),
                                  rotation=(0.0, 0.0, yaw_h4), mat_name="machined_steel",
                                  col=col, parent=parent))
        objs.append(make_cylinder(f"HL_H4_BulbTip_{tag}", radius=0.011, depth=0.012, segments=16,
                                  axis="Y", location=p_h4 + Vector((0.0, 0.032, 0.0)),
                                  rotation=(0.0, 0.0, yaw_h4), mat_name="chrome",
                                  col=col, parent=parent))
        p_city = hl_pt(0.18, 0.36, y_off=-0.046)
        objs.append(make_cylinder(f"HL_CityLight_Bulb_{tag}", radius=0.010, depth=0.052, segments=14,
                                  axis="Y", location=p_city, rotation=(0.0, 0.0, yaw_h4),
                                  mat_name="chrome", col=col, parent=parent))

        # === 2. БЕЛЫЙ ПРОЗРАЧНЫЙ УГЛОВОЙ ПОВОРОТНИК С ЗАГИБОМ НА КРЫЛО (фото 06!) ===
        def turn_pt(u, v, d_off=0.0):
            # u: 0 (стык с фарой |x|=0.733) -> 0.48 (передний угол) -> 1.0 (срез на крыле Y=2.095!)
            z_top = 0.888 + 0.008 * u
            z = z_bot + (z_top - z_bot) * v
            if u <= 0.48:
                t = u / 0.48
                x_mag = 0.733 + (0.818 - 0.733) * t
                y = BS.eval_front_face_y(x_mag, z)
                n_out = Vector((side * (0.28 + 0.32 * t), 1.0 - 0.25 * t, 0.0)).normalized()
            else:
                t = (u - 0.48) / 0.52
                y_c = BS.eval_front_face_y(0.818, z)
                y_end = 2.095 + 0.015 * v
                y = y_c * (1.0 - t) + y_end * t
                x_side = BS.eval_body_side_x(y, z, include_wheel_flare=False)
                x_mag = 0.818 * (1.0 - t) + x_side * t
                n_out = Vector((side * (0.60 + 0.40 * t), 0.75 * (1.0 - t), 0.0)).normalized()
            return Vector((side * x_mag, y, z)) + n_out * d_off

        g_tl = [[turn_pt(ix / 11.0, iz / 7.0, d_off=0.003) for ix in range(12)] for iz in range(8)]
        g_tr = [[turn_pt(ix / 11.0, iz / 7.0, d_off=-0.036) for ix in range(12)] for iz in range(8)]
        if side < 0:
            g_tl = [list(reversed(r)) for r in g_tl]
            g_tr = [list(reversed(r)) for r in g_tr]
        t_lens = create_mesh_object(f"FrontTurn_WhiteLens_{tag}", build_grid_bmesh(g_tl),
                                    mat_name="glass_turn_white", col=col, parent=parent, smooth=True)
        assign_planar_uv(t_lens.data, axis="Y")
        add_subsurf(t_lens, 1, 1)
        objs.append(t_lens)
        objs.append(create_mesh_object(f"FrontTurn_Reflector_{tag}", build_grid_bmesh(g_tr),
                                       mat_name="alloy_silver", col=col, parent=parent, smooth=True))
        # Стенки и чёрный уплотнитель-разделитель поворотника
        tp_perim = ([(k / 7.0, 0.0) for k in range(8)] +
                    [(1.0, k / 5.0) for k in range(1, 6)] +
                    [(1.0 - k / 7.0, 1.0) for k in range(1, 8)] +
                    [(0.0, 1.0 - k / 5.0) for k in range(1, 5)])
        g_tw = [[turn_pt(u, v, d_off=-0.001) for (u, v) in tp_perim],
                [turn_pt(u, v, d_off=-0.040) for (u, v) in tp_perim]]
        objs.append(create_mesh_object(f"FrontTurn_HousingWalls_{tag}", build_grid_bmesh(g_tw, closed_v=True),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=False))
        objs.append(make_tube_along_points(f"FrontTurn_Seal_{tag}", [turn_pt(u, v, d_off=-0.001) for (u, v) in tp_perim],
                                           radius=0.0046, segments=6, samples=len(tp_perim), closed=True,
                                           mat_name="rubber_black", col=col, parent=parent))
        # Янтарная лампа внутри белого углового поворотника!
        p_tb = turn_pt(0.42, 0.48, d_off=-0.020)
        objs.append(make_cylinder(f"FrontTurn_AmberBulb_{tag}", radius=0.017, depth=0.026, segments=16,
                                  axis="Y", location=p_tb, rotation=(0.0, 0.0, -side * 0.45),
                                  mat_name="amber_bulb", col=col, parent=parent))

    return objs


def _build_low_corner_taillights_t4(col, parent):
    """
    НИЗКИЕ КОМПАКТНЫЕ УГЛОВЫЕ ЗАДНИЕ ФОНАРИ VW T4 (Z = 0.560..0.785 — точно как на фото 04!):
    - Верхняя половина (v = 0.50..0.99, полная ширина): рубиново-красный стоп/габарит!
    - Нижняя НАРУЖНАЯ часть (v = 0.01..0.49, u = 0.36..0.99, заворачивает за угол): янтарно-оранжевый поворотник!
    - Нижняя ВНУТРЕННЯЯ часть (v = 0.01..0.49, u = 0.01..0.35, у края 5-й двери): прозрачно-белый задний ход!
    """
    objs = []
    z_bot, z_top = 0.560, 0.785
    y_side_cut = S.Y_REAR_CORNER  # -2.305

    for side, tag in [(-1, "L"), (1, "R")]:
        def tl_pt(u, v, depth_off=0.0):
            # u: 0 (внутр. край у 5-й двери) -> 0.72 (задний угол) -> 1.0 (боковой срез у крыла -2.305!)
            # v: 0 (низ Z = 0.560 над чёрным бампером) -> 1 (верх Z = 0.785 у линии выштамповки!)
            z = z_bot + (z_top - z_bot) * v
            x_in = BS.eval_tailgate_width_x(z) + 0.004
            x_corner = BS.eval_body_side_x(y_side_cut, z, include_wheel_flare=False) - 0.022
            if u <= 0.72:
                t = u / 0.72
                x_mag = x_in + (x_corner - x_in) * t
                y = BS.eval_rear_face_y(x_mag, z)
                n_out = Vector((side * 0.25 * (t ** 1.5), -1.0, 0.0)).normalized()
            else:
                t = (u - 0.72) / 0.28
                y_c = BS.eval_rear_face_y(x_corner, z)
                y = y_c * (1.0 - t) + y_side_cut * t
                x_side = BS.eval_body_side_x(y, z, include_wheel_flare=False)
                x_mag = x_corner * (1.0 - t) + x_side * t
                n_out = Vector((side * (0.25 + 0.75 * t), -(1.0 - 0.75 * t), 0.0)).normalized()
            return Vector((side * x_mag, y, z)) + n_out * depth_off

        # 1. Глубокий тёмный корпус фонаря + периметральный резиновый уплотнитель
        nu_h, nv_h = 14, 12
        g_hsg = [[tl_pt(iu / (nu_h - 1), iv / (nv_h - 1), depth_off=-0.056) for iu in range(nu_h)] for iv in range(nv_h)]
        if side > 0:
            g_hsg = [list(reversed(r)) for r in g_hsg]
        objs.append(create_mesh_object(f"Taillight_HousingBack_{tag}", build_grid_bmesh(g_hsg),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=True))
        tl_perim = ([(k / 9.0, 0.0) for k in range(10)] +
                    [(1.0, k / 7.0) for k in range(1, 8)] +
                    [(1.0 - k / 9.0, 1.0) for k in range(1, 10)] +
                    [(0.0, 1.0 - k / 7.0) for k in range(1, 7)])
        g_tlw = [[tl_pt(u, v, depth_off=-0.002) for (u, v) in tl_perim],
                 [tl_pt(u, v, depth_off=-0.056) for (u, v) in tl_perim]]
        objs.append(create_mesh_object(f"Taillight_HousingWalls_{tag}", build_grid_bmesh(g_tlw, closed_v=True),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=False))
        objs.append(make_tube_along_points(f"Taillight_Seal_{tag}", [tl_pt(u, v, depth_off=-0.002) for (u, v) in tl_perim],
                                           radius=0.0044, segments=6, samples=len(tl_perim), closed=True,
                                           mat_name="rubber_black", col=col, parent=parent))

        # 2. Три фирменные цветовые зоны заднего фонаря VW T4 (фото 04!):
        #    (u0, u1, v0, v1, lens_mat, refl_mat)
        zones = [
            ("TopRed",         0.008, 0.992, 0.505, 0.990, "taillight_red",   "taillight_reflector_red"),
            ("BotOuterAmber",  0.365, 0.992, 0.010, 0.492, "taillight_amber", "taillight_reflector_amber"),
            ("BotInnerWhite",  0.008, 0.352, 0.010, 0.492, "taillight_clear", "alloy_silver"),
        ]
        for ztag, u0, u1, v0, v1, lens_mat, refl_mat in zones:
            nu_z = 12 if (u1 - u0) > 0.5 else 8
            g_l = [[tl_pt(u0 + (u1 - u0) * iu / (nu_z - 1), v0 + (v1 - v0) * iv / 5.0, depth_off=0.003)
                    for iu in range(nu_z)] for iv in range(6)]
            g_r = [[tl_pt(u0 + 0.02 + (u1 - u0 - 0.04) * iu / (nu_z - 1),
                          v0 + 0.03 + (v1 - v0 - 0.06) * iv / 4.0, depth_off=-0.026)
                    for iu in range(nu_z)] for iv in range(5)]
            if side < 0:
                g_l = [list(reversed(r)) for r in g_l]
                g_r = [list(reversed(r)) for r in g_r]
            lo = create_mesh_object(f"Taillight_{ztag}_Lens_{tag}",
                                    build_grid_bmesh(g_l, flange_depth=0.005, flange_dir=(0, 1, 0)),
                                    mat_name=lens_mat, col=col, parent=parent, smooth=True)
            assign_planar_uv(lo.data, axis="Y")
            ro = create_mesh_object(f"Taillight_{ztag}_Reflector_{tag}",
                                    build_grid_bmesh(g_r, flange_depth=0.005, flange_dir=(0, 1, 0)),
                                    mat_name=refl_mat, col=col, parent=parent, smooth=True)
            assign_planar_uv(ro.data, axis="Y")
            objs.append(lo)
            objs.append(ro)

        # Горизонтальная и вертикальная внутренние перегородки между 3 камерами фонаря
        g_hd = [[tl_pt(iu / 12.0, 0.498, depth_off=-0.048) for iu in range(13)],
                [tl_pt(iu / 12.0, 0.498, depth_off=-0.001) for iu in range(13)]]
        if side > 0:
            g_hd = [list(reversed(r)) for r in g_hd]
        objs.append(create_mesh_object(f"Taillight_DivHoriz_{tag}", build_grid_bmesh(g_hd),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=False))
        g_vd = [[tl_pt(0.358, 0.01 + 0.48 * iv / 5.0, depth_off=-0.048) for iv in range(6)],
                [tl_pt(0.358, 0.01 + 0.48 * iv / 5.0, depth_off=-0.001) for iv in range(6)]]
        objs.append(create_mesh_object(f"Taillight_DivVert_{tag}", build_grid_bmesh(g_vd),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=False))

        # Внутренние лампы в каждой камере
        for ub, vb, rb, btag, bmat in [
            (0.48, 0.75, 0.026, "StopTail",  "taillight_reflector_red"),
            (0.66, 0.25, 0.024, "TurnAmber", "amber_bulb"),
            (0.18, 0.25, 0.022, "Reverse",   "taillight_clear"),
        ]:
            pb = tl_pt(ub, vb, depth_off=-0.026)
            objs.append(make_hollow_cylinder(f"TL_{btag}_Cup_{tag}", r_outer=rb, r_inner=rb * 0.72,
                                             depth=0.022, segments=18, axis="Y", location=pb,
                                             mat_name="mirror_chrome", col=col, parent=parent))
            objs.append(make_cylinder(f"TL_{btag}_Bulb_{tag}", radius=rb * 0.45, depth=0.018,
                                      segments=14, axis="Y", location=pb + Vector((0.0, -0.006, 0.0)),
                                      mat_name=bmat, col=col, parent=parent))
    return objs


def _build_windshield_cowl_wipers_antenna(col, parent):
    """
    Открытый высокий проём лобового стекла VW T4 (БЕЗ стекла — прямой обзор в кабину!),
    чёрный периметральный уплотнитель, жабо, 2 дворника и телескопическая антенна на левом крыле!
    """
    objs = []

    # 1. Чёрный резиновый уплотнитель проёма лобового стекла
    ws_pts = []
    for k in range(11):
        x = -0.82 + 1.64 * k / 10.0
        y = 1.145 + 0.195 * (1.0 - (x / 0.82) ** 2)
        z = BS.eval_hood_z(x, max(y, S.Y_COWL)) - 0.006 if y >= S.Y_COWL else (S.Z_BELT + 0.006)
        ws_pts.append(Vector((x, y, z)))
    for k in range(1, 9):
        t = k / 8.0
        y = 1.145 * (1.0 - t) + 0.648 * t
        xr, zr, _ = BS.eval_greenhouse_rail(y)
        ws_pts.append(Vector((xr - 0.040, y, zr - 0.012)))
    for k in range(1, 11):
        x = 0.730 - 1.460 * k / 10.0
        ws_pts.append(Vector((x, 0.648, BS.eval_roof_z(x, 0.648) - 0.010)))
    for k in range(1, 8):
        t = k / 8.0
        y = 0.648 * (1.0 - t) + 1.145 * t
        xr, zr, _ = BS.eval_greenhouse_rail(y)
        ws_pts.append(Vector((-(xr - 0.040), y, zr - 0.012)))
    objs.append(make_tube_along_points("Windshield_Opening_Seal", ws_pts, radius=0.009, segments=8,
                                       samples=len(ws_pts), closed=True, mat_name="rubber_black",
                                       col=col, parent=parent))

    # 2. Нижняя металлическая/пластиковая панель жабо под задней кромкой капота (Y = 1.18..1.42)
    g_cowl = []
    for y_c, dz_c in [(1.22, -0.016), (1.32, -0.012), (1.42, -0.022)]:
        row = []
        for ix in range(18):
            x = -0.82 + 1.64 * ix / 17.0
            z_b = BS.eval_hood_z(x, max(y_c, S.Y_COWL)) if y_c >= S.Y_COWL else (S.Z_BELT + 0.055 * (1.0 - (x / 0.84) ** 2))
            row.append(Vector((x, y_c, z_b + dz_c)))
        g_cowl.append(row)
    objs.append(create_mesh_object("Cowl_Plenum_Panel",
                                   build_grid_bmesh(g_cowl, flange_depth=0.018, flange_dir=(0, 0, -1)),
                                   mat_name="trim_black_matte", col=col, parent=parent, smooth=True))

    # 3. Два передних стеклоочистителя VW T4 (лежат у основания лобового стекла — фото 06!)
    for w_tag, x_sp, x_end, y_end in [("L", -0.05, -0.68, 1.245), ("R", 0.58, -0.02, 1.325)]:
        y_sp = 1.365 - 0.14 * (x_sp / 0.80) ** 2
        z_sp = BS.eval_hood_z(x_sp, max(y_sp, S.Y_COWL)) - 0.002
        objs.append(make_cylinder(f"Wiper_Spindle_{w_tag}", radius=0.011, depth=0.028, segments=12,
                                  axis="Z", location=(x_sp, y_sp, z_sp),
                                  mat_name="trim_black_matte", col=col, parent=parent))
        z_end = BS.eval_hood_z(x_end, max(y_end, S.Y_COWL)) + 0.008
        objs.append(make_tube_along_points(
            f"Wiper_Arm_{w_tag}",
            [(x_sp, y_sp, z_sp + 0.014), (0.5 * (x_sp + x_end), 0.5 * (y_sp + y_end) - 0.01, 0.5 * (z_sp + z_end) + 0.018),
             (x_end, y_end, z_end + 0.008)],
            radius=0.0065, segments=8, samples=10, mat_name="trim_black_matte", col=col, parent=parent
        ))
        x_b0 = x_end + 0.26
        x_b1 = x_end - 0.14
        objs.append(make_tube_along_points(
            f"Wiper_Blade_{w_tag}",
            [(x_b0, y_end + 0.015, z_end + 0.008), (x_b1, y_end - 0.010, z_end + 0.006)],
            radius=0.007, segments=6, samples=8, mat_name="rubber_black", col=col, parent=parent
        ))

    # 4. Штатная наклонная телескопическая радиоантенна на левом переднем крыле у стойки A!
    y_ant, x_ant = 1.24, -0.845
    z_ant = BS.eval_z_belt(y_ant) + 0.006
    objs.append(make_cylinder("Fender_Antenna_Base_L", radius=0.014, depth=0.024, segments=14,
                              axis="Z", location=(x_ant, y_ant, z_ant),
                              mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_tube_along_points(
        "Fender_Antenna_Mast_L",
        [(x_ant, y_ant, z_ant + 0.010), (x_ant + 0.065, y_ant - 0.34, z_ant + 0.58)],
        radius=0.0028, segments=8, samples=8, mat_name="chrome", col=col, parent=parent
    ))
    return objs


def _build_roof_driving_school_lightbox(col, parent):
    """
    Двухсторонний крышный световой короб 'Driving School' на плоской высокой крыше VW T4:
    - установлен по центру передней трети крыши (Y = +0.020, Z_base ≈ 1.950 -> верх ≈ 2.110 м);
    - широкая выразительная вывеска (ширина 1.12 м, hw = 0.560 м) с 3 прорезиненными магнитными опорами,
      идеально прилегающими к дуге крыши (0 зазоров и 0 висящих деталей!);
    - чёткие незеркальные подсвеченные панели спереди (+Y) и сзади (-Y) с надписью 'Driving School'!
    """
    objs = []
    y_c = 0.020
    hw = 0.560
    z_roof_mid = BS.eval_roof_z(0.0, y_c)
    z_base = z_roof_mid + 0.016
    h_box = 0.155
    z_top = z_base + h_box

    for x_f, ftag in [(-0.46, "L"), (0.0, "C"), (0.46, "R")]:
        z_rf = BS.eval_roof_z(x_f, y_c)
        h_leg = max(0.018, (z_base + 0.006) - (z_rf - 0.004))
        objs.append(make_box(f"RoofSign_RubberPad_{ftag}", size=(0.120, 0.175, 0.012),
                             location=(x_f, y_c, z_rf + 0.002), bevel=0.004,
                             mat_name="rubber_black", col=col, parent=parent))
        objs.append(make_box(f"RoofSign_FootBracket_{ftag}", size=(0.078, 0.125, h_leg),
                             location=(x_f, y_c, z_rf + h_leg * 0.5), bevel=0.005,
                             mat_name="trim_black_matte", col=col, parent=parent))

    objs.append(make_box("RoofSign_BasePlinth", size=(hw * 2.0 + 0.014, 0.156, 0.024),
                         location=(0.0, y_c, z_base + 0.004), bevel=0.005,
                         mat_name="roof_sign_frame_blue", col=col, parent=parent))

    prof_yz = [
        (y_c + 0.072, z_base + 0.012),
        (y_c + 0.060, z_top  - 0.018),
        (y_c + 0.038, z_top),
        (y_c - 0.038, z_top),
        (y_c - 0.060, z_top  - 0.018),
        (y_c - 0.072, z_base + 0.012),
    ]
    g_body = []
    for ix, x_val in enumerate([-hw - 0.004, -hw + 0.014, 0.0, hw - 0.014, hw + 0.004]):
        sc = 0.88 if ix in (0, 4) else 1.0
        zc_m = 0.5 * (z_base + z_top)
        g_body.append([Vector((x_val, y_c + (py - y_c) * sc, zc_m + (pz - zc_m) * sc)) for (py, pz) in prof_yz])
    objs.append(create_mesh_object("RoofSign_FrameHousing", build_grid_bmesh(g_body, closed_v=True),
                                   mat_name="roof_sign_frame_blue", col=col, parent=parent,
                                   smooth=True, edge_split_deg=42.0))

    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"RoofSign_EndCap_{tag}", size=(0.018, 0.130, h_box - 0.018),
                             location=(side * hw, y_c, z_base + h_box * 0.5 + 0.004), bevel=0.006,
                             mat_name="roof_sign_frame_blue", col=col, parent=parent))

    hw_p = hw - 0.018
    z_p0, z_p1 = z_base + 0.020, z_top - 0.018
    g_pf = [
        [Vector(( hw_p, y_c + 0.073, z_p0)), Vector((-hw_p, y_c + 0.073, z_p0))],
        [Vector(( hw_p, y_c + 0.062, z_p1)), Vector((-hw_p, y_c + 0.062, z_p1))],
    ]
    objs.append(make_conformal_decal("RoofSign_Face_Front", g_pf, [0.0, 1.0], [0.0, 1.0],
                                     "roof_sign_driving_school", col=col, parent=parent, flip_normal=False))
    g_pr = [
        [Vector((-hw_p, y_c - 0.073, z_p0)), Vector(( hw_p, y_c - 0.073, z_p0))],
        [Vector((-hw_p, y_c - 0.062, z_p1)), Vector(( hw_p, y_c - 0.062, z_p1))],
    ]
    objs.append(make_conformal_decal("RoofSign_Face_Rear", g_pr, [0.0, 1.0], [0.0, 1.0],
                                     "roof_sign_driving_school", col=col, parent=parent, flip_normal=False))
    return objs


def build_exterior_details(root_parent):
    """Собирает оптику 1995 рестайлинга, 2 решётки, номер WOB T4 196, низкие 3-цветные фонари и короб крыши."""
    col = get_or_create_collection("03_Exterior_Details_Optics")
    _build_stacked_grilles_and_front_plate(col, root_parent)
    _build_headlights_and_white_turns_t4(col, root_parent)
    _build_low_corner_taillights_t4(col, root_parent)
    _build_windshield_cowl_wipers_antenna(col, root_parent)
    _build_roof_driving_school_lightbox(col, root_parent)
