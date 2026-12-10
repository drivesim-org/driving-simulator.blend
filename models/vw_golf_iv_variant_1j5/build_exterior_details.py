# -*- coding: utf-8 -*-
"""
Детали экстерьера VW Golf IV (1J5) Variant (1999):
- Фирменная 2-ламельная решётка радиатора Golf IV в цвет кузова с чёрной сеткой и
  крупной наклонной 3D-эмблемой VW в полукруглом вырезе капота;
- Передняя объёмная 4-сторонняя рамка номера WOB G4 199 с полосой DriveSim.org;
- 4-глазые прозрачные фары Golf IV (H7 ближний, H1 дальний, верхний поворотник, нижняя круглая ПТФ);
- Вертикально-прямоугольные 3-секционные задние фонари Golf IV Variant (1J5, Hella);
- Открытый проём лобового стекла с уплотнителем (БЕЗ стекла!), жабо, передние дворники;
- Двухсторонний крышный световой короб 'Driving School' между люком и антенной во всю ширину между рейлингами;
- Задняя штыревая антенна Golf IV на крыше универсала.
"""

import math
import bpy
import bmesh
from mathutils import Vector

import specs as S
import body_surface as BS
from build_body import make_conformal_decal
from geom_utils import (
    get_or_create_collection, make_empty, create_mesh_object,
    build_grid_bmesh, make_box, make_cylinder, make_hollow_cylinder,
    make_tube_along_points, add_subsurf, assign_planar_uv,
)


def _build_front_grille_and_plate(col, parent):
    """
    2-ламельная решётка радиатора VW Golf IV (1999):
    - две широкие белые планки в цвет кузова Candy White с вырезом в центре под эмблему VW;
    - чёрная подложка и мелкие горизонтальные рёбра сзади;
    - крупная 3D-эмблема VW на наклонном пивоте (идеально вписана в вырез капота!);
    - объёмная передняя рамка номера WOB G4 199 с полосой DriveSim.org.
    """
    objs = []
    x_w = 0.376
    z_bot, z_top = 0.548, 0.676

    # 1. Чёрный внутренний корпус решётки (за ламелями)
    g_back = []
    for iz in range(6):
        z = z_bot + (z_top - z_bot) * iz / 5.0
        row = []
        for ix in range(18):
            x = -x_w + 2.0 * x_w * ix / 17.0
            y = BS.eval_front_face_y(x, z) - 0.024
            row.append(Vector((x, y, z)))
        g_back.append(row)
    objs.append(create_mesh_object("Grille_Inner_Backing", build_grid_bmesh(g_back),
                                   mat_name="trim_black_matte", col=col, parent=parent, smooth=True))

    # Нижняя чёрная окантовка решётки (стык с бампером Z=0.548)
    g_bot = []
    for dz, dy in [(0.0, -0.020), (0.0, 0.002), (0.012, 0.002), (0.012, -0.020)]:
        row = []
        for ix in range(18):
            x = -x_w + 2.0 * x_w * ix / 17.0
            row.append(Vector((x, BS.eval_front_face_y(x, z_bot + dz) + dy, z_bot + dz)))
        g_bot.append(row)
    objs.append(create_mesh_object("Grille_Lower_Trim", build_grid_bmesh(g_bot, closed_u=True),
                                   mat_name="paint_candy_white", col=col, parent=parent, smooth=True))

    # 2. Две фирменные широкие окрашенные ламели Golf IV (с центральным разрывом |x| < 0.056 под эмблему VW!)
    for il, z_bar in enumerate([0.586, 0.638]):
        for side, tag in [(-1, "L"), (1, "R")]:
            g_slat = []
            x0 = side * 0.056
            x1 = side * (x_w - 0.002)
            xs = [x0 + (x1 - x0) * k / 11.0 for k in range(12)]
            if side < 0:
                xs.reverse()
            for dz, dy in [(-0.013, -0.020), (-0.013, 0.003), (0.013, 0.001), (0.013, -0.020)]:
                row = [Vector((x, BS.eval_front_face_y(x, z_bar + dz) + dy, z_bar + dz)) for x in xs]
                g_slat.append(row)
            objs.append(create_mesh_object(f"Grille_White_Slat_{il+1}_{tag}",
                                           build_grid_bmesh(g_slat, closed_u=True),
                                           mat_name="paint_candy_white", col=col, parent=parent,
                                           smooth=True, edge_split_deg=42.0))

    # Мелкие чёрные рёбра радиаторной сетки между белыми ламелями
    for il, z_mesh in enumerate([0.566, 0.612, 0.662]):
        g_ms = []
        for dz, dy in [(-0.003, -0.022), (-0.003, -0.008), (0.003, -0.008), (0.003, -0.022)]:
            row = [Vector((-x_w + 2.0 * x_w * k / 17.0,
                           BS.eval_front_face_y(-x_w + 2.0 * x_w * k / 17.0, z_mesh + dz) + dy,
                           z_mesh + dz)) for k in range(18)]
            g_ms.append(row)
        objs.append(create_mesh_object(f"Grille_Black_SubSlat_{il+1}",
                                       build_grid_bmesh(g_ms, closed_u=True),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=False))

    # 3. Крупная 3D-эмблема VW по центру решётки (СТРОГО по касательной наклона решётки!)
    z_em = 0.632
    y_em = BS.eval_front_face_y(0.0, z_em) + 0.005
    dy_em = BS.eval_front_face_y(0.0, z_em + 0.05) - BS.eval_front_face_y(0.0, z_em - 0.05)
    tilt_em = -math.atan2(dy_em, 0.10)  # наклон назад: верх к -Y (+tilt_x!)
    vw_piv = make_empty("Front_VW_Emblem_Pivot", location=(0.0, y_em, z_em),
                        rotation=(tilt_em, 0.0, 0.0), col=col, parent=parent, size=0.02)
    objs.append(make_cylinder("Front_VW_Emblem_Backing", radius=0.0545, depth=0.014, segments=36,
                              axis="Y", location=(0.0, -0.005, 0.0), mat_name="gloss_black",
                              col=col, parent=vw_piv))
    objs.append(make_hollow_cylinder("Front_VW_Emblem_Ring", r_outer=0.061, r_inner=0.0535, depth=0.014,
                                     segments=36, axis="Y", location=(0.0, 0.001, 0.0),
                                     mat_name="chrome", col=col, parent=vw_piv))
    for (p1, p2) in [
        ((-0.033, 0.042), (-0.012, -0.042)), ((-0.012, -0.042), (0.000, -0.002)),
        ((0.000, -0.002), (0.012, -0.042)),  ((0.012, -0.042), (0.033, 0.042)),
        ((-0.020, 0.046), (0.000, 0.008)),   ((0.000, 0.008),  (0.020, 0.046)),
    ]:
        objs.append(make_tube_along_points("Front_VW_Emblem_Stroke",
                                           [Vector((p1[0], 0.0075, p1[1])), Vector((p2[0], 0.0075, p2[1]))],
                                           radius=0.0046, segments=8, samples=4,
                                           mat_name="chrome", col=col, parent=vw_piv))

    # 4. Передняя объёмная 4-сторонняя рамка номера WOB G4 199 с нижней полосой DriveSim.org!
    z_fp = 0.432
    y_fp = BS.eval_front_face_y(0.0, z_fp) + 0.014
    dy_fp = BS.eval_front_face_y(0.0, z_fp + 0.05) - BS.eval_front_face_y(0.0, z_fp - 0.05)
    tilt_fp = -math.atan2(dy_fp, 0.10)
    fpl_piv = make_empty("Front_License_Plate_Pivot", location=(0.0, y_fp, z_fp),
                         rotation=(tilt_fp, 0.0, 0.0), col=col, parent=parent, size=0.02)
    # Клиновидный подиум, уходящий в кривизну бампера (0 зазоров по краям!)
    objs.append(make_box("Front_License_Plate_Plinth", size=(0.530, 0.026, 0.128),
                         location=(0.0, -0.014, -0.004), bevel=0.003,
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
    # Полоса DriveSim.org на передней рамке (глядя спереди -Y: слева +X u=0, справа -X u=1, нормаль +Y!)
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


def _build_headlights_golf4(col, parent):
    """
    Культовые 4-глазые прозрачные фары VW Golf IV (1J, 1999):
    - герметичный корпус + чёрный периметральный уплотнитель (стык с крылом, капотом, решёткой и бампером!);
    - внутренняя зеркальная хромированная маска с 4 круглыми оптическими колодцами:
      1) наружный крупный рефлектор ближнего света H7 с лампой и антибликовым колпачком;
      2) внутренний крупный рефлектор дальнего света H1;
      3) верхний малый круглый янтарный поворотник;
      4) нижняя малая круглая линзовая ПТФ (уникальная фишка Golf IV 1J!).
    - кристально-прозрачный поликарбонатный колпак.
    """
    objs = []
    for side, tag in [(-1, "L"), (1, "R")]:
        x_in, x_out = 0.378, 0.745
        z_bot = 0.550
        nx, nz = 18, 10

        def hl_pt(u, v, y_off=0.0):
            # u: 0 (внутр. край у решётки) -> 1 (наруж. край у крыла)
            # v: 0 (низ у бампера) -> 1 (верх у капота)
            x_mag = x_in + (x_out - x_in) * u
            z_top = BS.eval_headlight_top_z(x_mag)
            z = z_bot + (z_top - z_bot) * v
            y = BS.eval_front_face_y(x_mag, z) + y_off
            if u > 0.72:
                # Плавный загиб наружного угла фары на переднее крыло!
                k = (u - 0.72) / 0.28
                y_wing = 1.948 + 0.042 * (v ** 1.15)
                y = y * (1.0 - k * 0.55) + (y_wing + y_off) * (k * 0.55)
                x_wing = BS.eval_body_side_x(y, z, include_wheel_flare=False) - 0.002
                x_mag = x_mag * (1.0 - k * 0.45) + x_wing * (k * 0.45)
            return Vector((side * x_mag, y, z))

        # 1. Прозрачный внешний колпак фары
        g_lens = [[hl_pt(ix / (nx - 1), iz / (nz - 1), y_off=0.001) for ix in range(nx)] for iz in range(nz)]
        if side < 0:
            g_lens = [list(reversed(r)) for r in g_lens]
        lens_o = create_mesh_object(f"Headlight_Lens_{tag}", build_grid_bmesh(g_lens),
                                    mat_name="glass_headlight", col=col, parent=parent,
                                    smooth=True, edge_split_deg=None)
        add_subsurf(lens_o, 1, 1)
        objs.append(lens_o)

        # 2. Глубокий тёмно-хромированный корпус фары (замкнутый строго внутрь — НЕ режет круглые рефлекторы!)
        g_hsg = []
        for depth_off in [-0.003, -0.078]:
            # Верх, низ, лево, право по периметру корпуса
            pass
        # Задняя светло-хромированная рефлекторная стенка хрустальной фары Golf IV (Valeo/Hella 1999!)
        g_back_hl = [[hl_pt(ix / (nx - 1), iz / (nz - 1), y_off=-0.072) for ix in range(nx)] for iz in range(nz)]
        if side < 0:
            g_back_hl = [list(reversed(r)) for r in g_back_hl]
        objs.append(create_mesh_object(f"Headlight_Backplate_{tag}", build_grid_bmesh(g_back_hl),
                                       mat_name="alloy_silver", col=col, parent=parent, smooth=True))
        # Боковые стенки-короб корпуса от y_off=-0.072 до y_off=-0.002 по всему периметру
        perim = []
        for k in range(10):
            perim.append((k / 9.0, 0.0))
        for k in range(1, 6):
            perim.append((1.0, k / 5.0))
        for k in range(1, 10):
            perim.append((1.0 - k / 9.0, 1.0))
        for k in range(1, 5):
            perim.append((0.0, 1.0 - k / 5.0))
        g_box = [
            [hl_pt(u, v, y_off=-0.003) for (u, v) in perim],
            [hl_pt(u, v, y_off=-0.074) for (u, v) in perim],
        ]
        objs.append(create_mesh_object(f"Headlight_HousingWalls_{tag}", build_grid_bmesh(g_box, closed_v=True),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=False))

        # Чёрный резиновый периметральный уплотнитель фары
        seal_pts = [hl_pt(u, v, y_off=-0.002) for (u, v) in perim]
        objs.append(make_tube_along_points(f"Headlight_Seal_{tag}", seal_pts, radius=0.0042, segments=6,
                                           samples=len(seal_pts), closed=True, mat_name="rubber_black",
                                           col=col, parent=parent))

        # 3. 4 ЧИСТЫХ ОБЪЁМНЫХ КРУГЛЫХ ОПТИЧЕСКИХ МОДУЛЯ GOLF IV (НИЧЕМ НЕ ПЕРЕКРЫТЫ!)
        modules = [
            (0.73, 0.50, 0.049, 0.044, "LowBeam_H7",  "chrome"),
            (0.21, 0.50, 0.045, 0.042, "HighBeam_H1", "chrome"),
            (0.47, 0.75, 0.023, 0.032, "TurnSignal",  "amber_bulb"),
            (0.47, 0.25, 0.022, 0.036, "FogLens_H3",  "glass_headlight"),
        ]
        for (um, vm, rad, dep, mtag, mat_core) in modules:
            p_front = hl_pt(um, vm, y_off=-0.009)
            p_c = p_front + Vector((0.0, -dep * 0.50, 0.0))
            yaw_m = -side * (0.08 + 0.14 * um)
            # Глубокий параболический зеркальный рефлектор
            objs.append(make_hollow_cylinder(f"HL_{mtag}_Bowl_{tag}", r_outer=rad, r_inner=rad * 0.78,
                                             depth=dep, segments=32, axis="Y", location=p_c,
                                             rotation=(0.0, 0.0, yaw_m), mat_name="mirror_chrome",
                                             col=col, parent=parent))
            objs.append(make_cylinder(f"HL_{mtag}_Back_{tag}", radius=rad * 0.80, depth=0.008,
                                      segments=26, axis="Y",
                                      location=p_c + Vector((0.0, -dep * 0.45, 0.0)),
                                      rotation=(0.0, 0.0, yaw_m), mat_name="mirror_chrome",
                                      col=col, parent=parent))
            # Чёткое блестящее хромированное кольцо спереди колодца
            objs.append(make_hollow_cylinder(f"HL_{mtag}_Bezel_{tag}", r_outer=rad + 0.004, r_inner=rad - 0.003,
                                             depth=0.007, segments=32, axis="Y",
                                             location=p_front - Vector((0.0, 0.004, 0.0)),
                                             rotation=(0.0, 0.0, yaw_m), mat_name="chrome",
                                             col=col, parent=parent))
            # Внутренняя начинка: янтарный поворотник / линза ПТФ / галогенная лампа H7/H1 с колпачком!
            if mtag == "TurnSignal":
                objs.append(make_cylinder(f"HL_AmberBulb_{tag}", radius=rad * 0.62, depth=0.022,
                                          segments=20, axis="Y",
                                          location=p_c + Vector((0.0, 0.004, 0.0)),
                                          rotation=(0.0, 0.0, yaw_m), mat_name="amber_bulb",
                                          col=col, parent=parent))
            elif mtag == "FogLens_H3":
                objs.append(make_cylinder(f"HL_FogProjector_{tag}", radius=rad * 0.72, depth=0.022,
                                          segments=22, axis="Y",
                                          location=p_c + Vector((0.0, 0.010, 0.0)),
                                          rotation=(0.0, 0.0, yaw_m), mat_name="headlight_dark_chrome",
                                          col=col, parent=parent))
                objs.append(make_hollow_cylinder(f"HL_FogInnerRing_{tag}", r_outer=rad * 0.78, r_inner=rad * 0.66,
                                                 depth=0.006, segments=22, axis="Y",
                                                 location=p_front - Vector((0.0, 0.005, 0.0)),
                                                 rotation=(0.0, 0.0, yaw_m), mat_name="chrome",
                                                 col=col, parent=parent))
            else:
                objs.append(make_cylinder(f"HL_{mtag}_BulbCap_{tag}", radius=0.012, depth=0.032,
                                          segments=18, axis="Y",
                                          location=p_c + Vector((0.0, 0.004, 0.0)),
                                          rotation=(0.0, 0.0, yaw_m), mat_name="machined_steel",
                                          col=col, parent=parent))
                objs.append(make_cylinder(f"HL_{mtag}_BulbTip_{tag}", radius=0.008, depth=0.010,
                                          segments=16, axis="Y",
                                          location=p_c + Vector((0.0, 0.018, 0.0)),
                                          rotation=(0.0, 0.0, yaw_m), mat_name="chrome",
                                          col=col, parent=parent))
    return objs


def _build_taillights_variant(col, parent):
    """
    Вертикальные задние фонари VW Golf IV Variant (1J5, 1999, Hella):
    - идеально вписаны между 5-й дверью (eval_tailgate_width_x + 4 мм) и задним крылом (y=-2.065),
      высота Z = 0.550..0.946 (от бампера до D-стойки!);
    - чёрный резиновый периметральный уплотнитель + глубокий корпус;
    - 3 изолированные световые секции с призматическими отражателями, параболами и лампами:
      * Верхняя (Z=0.805..0.944): рубиново-красный стоп/габарит;
      * Средняя (Z=0.695..0.802): дымчато-прозрачная полоса (снаружи янтарный поворотник, внутри белый ЗХ!);
      * Нижняя  (Z=0.552..0.692): рубиново-красный габарит/ПТФ + призматический катафот!
    """
    objs = []
    z_bot, z_top = 0.552, 0.945
    y_side_cut = -2.064

    for side, tag in [(-1, "L"), (1, "R")]:
        def tl_pt(u, v, depth_off=0.0):
            # u: 0 (внутренний край у 5-й двери) -> 0.72 (задний угол) -> 1.0 (боковой срез у крыла -2.064)
            # v: 0 (низ Z=0.552) -> 1 (верх Z=0.945)
            z = z_bot + (z_top - z_bot) * v
            x_in = BS.eval_tailgate_width_x(z) + 0.004
            x_corner = BS.eval_body_side_x(y_side_cut, z, include_wheel_flare=False) - 0.022
            if u <= 0.74:
                t = u / 0.74
                x_mag = x_in + (x_corner - x_in) * t
                y = BS.eval_rear_face_y(x_mag, z)
                n_out = Vector((side * 0.25 * (t ** 1.5), -1.0, 0.0)).normalized()
            else:
                t = (u - 0.74) / 0.26
                y_c = BS.eval_rear_face_y(x_corner, z)
                y = y_c * (1.0 - t) + y_side_cut * t
                x_side = BS.eval_body_side_x(y, z, include_wheel_flare=False)
                x_mag = x_corner * (1.0 - t) + x_side * t
                n_out = Vector((side * (0.25 + 0.75 * t), -(1.0 - 0.75 * t), 0.0)).normalized()
            return Vector((side * x_mag, y, z)) + n_out * depth_off

        # 1. Глубокий замкнутый тёмный корпус фонаря СТРОГО ВНУТРЬ (0 торчащих клиньев на 5-ю дверь!)
        nu_h, nv_h = 14, 14
        g_hsg = [[tl_pt(iu / (nu_h - 1), iv / (nv_h - 1), depth_off=-0.052) for iu in range(nu_h)] for iv in range(nv_h)]
        if side > 0:
            g_hsg = [list(reversed(r)) for r in g_hsg]
        objs.append(create_mesh_object(f"Taillight_HousingBack_{tag}", build_grid_bmesh(g_hsg),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=True))
        # Замкнутые боковые стенки корпуса от глубины -0.052 к периметру -0.002 (без выхода за край!)
        tl_perim = []
        for k in range(10):
            tl_perim.append((k / 9.0, 0.0))
        for k in range(1, 9):
            tl_perim.append((1.0, k / 8.0))
        for k in range(1, 10):
            tl_perim.append((1.0 - k / 9.0, 1.0))
        for k in range(1, 8):
            tl_perim.append((0.0, 1.0 - k / 8.0))
        g_tl_walls = [
            [tl_pt(u, v, depth_off=-0.002) for (u, v) in tl_perim],
            [tl_pt(u, v, depth_off=-0.052) for (u, v) in tl_perim],
        ]
        objs.append(create_mesh_object(f"Taillight_HousingWalls_{tag}",
                                       build_grid_bmesh(g_tl_walls, closed_v=True),
                                       mat_name="trim_black_matte", col=col, parent=parent, smooth=False))

        # 2. Чёрный периметральный резиновый уплотнитель (0 щелей со стыками крыла, бампера и 5-й двери!)
        seal_p = [tl_pt(u, v, depth_off=-0.002) for (u, v) in tl_perim]
        objs.append(make_tube_along_points(f"Taillight_Seal_{tag}", seal_p, radius=0.0040, segments=6,
                                           samples=len(seal_p), closed=True, mat_name="rubber_black",
                                           col=col, parent=parent))

        # 3. Три изолированные световые секции фонаря с гарантированной симметрией нормалей L и R наружу (-Y)!
        sections = [
            ("TopRed",    0.665, 0.992, "taillight_red",    "taillight_reflector_red"),
            ("MidSmoked", 0.375, 0.655, "taillight_smoked", "alloy_silver"),
            ("BotRed",    0.008, 0.365, "taillight_red",    "taillight_reflector_red"),
        ]
        for s_tag, v0, v1, lens_mat, refl_mat in sections:
            g_l = [[tl_pt(iu / 13.0, v0 + (v1 - v0) * iv / 5.0, depth_off=0.001) for iu in range(14)] for iv in range(6)]
            g_r = [[tl_pt(0.04 + 0.90 * iu / 11.0, v0 + 0.02 + (v1 - v0 - 0.04) * iv / 4.0, depth_off=-0.026)
                    for iu in range(12)] for iv in range(5)]
            if side < 0:
                g_l = [list(reversed(r)) for r in g_l]
                g_r = [list(reversed(r)) for r in g_r]
            lo = create_mesh_object(f"Taillight_{s_tag}_Lens_{tag}",
                                    build_grid_bmesh(g_l, flange_depth=0.004, flange_dir=(0, 1, 0)),
                                    mat_name=lens_mat, col=col, parent=parent, smooth=True)
            ro = create_mesh_object(f"Taillight_{s_tag}_Reflector_{tag}",
                                    build_grid_bmesh(g_r, flange_depth=0.004, flange_dir=(0, 1, 0)),
                                    mat_name=refl_mat, col=col, parent=parent, smooth=True)
            assign_planar_uv(ro.data, axis="Y")
            objs.append(lo)
            objs.append(ro)

        # Две чёткие горизонтальные тёмные перегородки между 3 камерами фонаря (читаются снаружи сквозь линзы!)
        for idiv, v_div in enumerate([0.370, 0.660]):
            g_dv = [
                [tl_pt(iu / 12.0, v_div, depth_off=-0.046) for iu in range(13)],
                [tl_pt(iu / 12.0, v_div, depth_off=-0.002) for iu in range(13)],
            ]
            if side > 0:
                g_dv = [list(reversed(r)) for r in g_dv]
            objs.append(create_mesh_object(f"Taillight_ChamberDivider_{idiv+1}_{tag}",
                                           build_grid_bmesh(g_dv), mat_name="trim_black_matte",
                                           col=col, parent=parent, smooth=False))

        # Внутренние круглые параболы и лампы (верхний стоп, наружный янтарный поворот, внутренний ЗХ, нижний габарит)
        bulbs = [
            (0.42, 0.83, 0.032, "StopTail",  "taillight_reflector_red"),
            (0.62, 0.51, 0.026, "TurnAmber", "amber_bulb"),
            (0.24, 0.51, 0.026, "Reverse",   "taillight_clear"),
            (0.42, 0.19, 0.032, "RearFog",   "taillight_reflector_red"),
        ]
        for (ub, vb, rb, btag, bmat) in bulbs:
            pb = tl_pt(ub, vb, depth_off=-0.026)
            objs.append(make_hollow_cylinder(f"TL_{btag}_Cup_{tag}", r_outer=rb, r_inner=rb * 0.72,
                                             depth=0.022, segments=20, axis="Y", location=pb,
                                             mat_name="mirror_chrome", col=col, parent=parent))
            objs.append(make_cylinder(f"TL_{btag}_Bulb_{tag}", radius=rb * 0.45, depth=0.018,
                                      segments=14, axis="Y", location=pb + Vector((0.0, -0.006, 0.0)),
                                      mat_name=bmat, col=col, parent=parent))
    return objs


def _build_cowl_wipers_windshield_seal(col, parent):
    """
    Открытый проём лобового стекла (БЕЗ стекла — прямой обзор в салон!),
    чёрный резиновый уплотнитель по периметру, пластиковое жабо ниже кромки капота и 2 дворника!
    """
    objs = []

    # 1. Чёрный резиновый уплотнитель открытого проёма лобового стекла
    ws_pts = []
    # Нижняя кромка у жабо
    for k in range(11):
        x = -0.74 + 1.48 * k / 10.0
        y = 0.892 + 0.024 * (1.0 - (x / 0.74) ** 2)
        z = BS.eval_hood_z(x, y) - 0.006
        ws_pts.append(Vector((x, y, z)))
    # Правая стойка A вверх к крыше
    for k in range(1, 9):
        t = k / 8.0
        y = 0.892 * (1.0 - t) + 0.222 * t
        xr, zr, _ = BS.eval_greenhouse_rail(y)
        ws_pts.append(Vector((xr - 0.036, y, zr - 0.010)))
    # Верхняя кромка крыши справа налево
    for k in range(1, 11):
        x = 0.572 - 1.144 * k / 10.0
        ws_pts.append(Vector((x, 0.222, BS.eval_roof_z(x, 0.222) - 0.008)))
    # Левая стойка A вниз к жабо
    for k in range(1, 8):
        t = k / 8.0
        y = 0.222 * (1.0 - t) + 0.892 * t
        xr, zr, _ = BS.eval_greenhouse_rail(y)
        ws_pts.append(Vector((-(xr - 0.036), y, zr - 0.010)))
    objs.append(make_tube_along_points("Windshield_Opening_Seal", ws_pts, radius=0.007, segments=8,
                                       samples=len(ws_pts), closed=True, mat_name="rubber_black",
                                       col=col, parent=parent))

    # 2. Чёрное пластиковое жабо под капотом (строго ниже задней кромки капота на 12 мм — 0 оверлапов!)
    g_cowl = []
    for y_c, dz_c in [(0.865, -0.014), (0.910, -0.012), (0.960, -0.020)]:
        row = []
        for ix in range(16):
            x = -0.72 + 1.44 * ix / 15.0
            row.append(Vector((x, y_c, BS.eval_hood_z(x, y_c) + dz_c)))
        g_cowl.append(row)
    objs.append(create_mesh_object("Cowl_Plenum_Grille", build_grid_bmesh(g_cowl, flange_depth=0.016, flange_dir=(0, 0, -1)),
                                   mat_name="trim_black_matte", col=col, parent=parent, smooth=True))

    # 3. Передние стеклоочистители (левый и правый, лежат вдоль нижней кромки проёма)
    for w_tag, x_sp, x_end, y_end in [("L", -0.06, -0.62, 0.880), ("R", 0.56, 0.04, 0.895)]:
        z_sp = BS.eval_hood_z(x_sp, 0.905) - 0.004
        objs.append(make_cylinder(f"Wiper_Spindle_{w_tag}", radius=0.010, depth=0.026, segments=12,
                                  axis="Z", location=(x_sp, 0.905, z_sp),
                                  mat_name="trim_black_matte", col=col, parent=parent))
        z_end = BS.eval_hood_z(x_end, y_end) + 0.004
        objs.append(make_tube_along_points(
            f"Wiper_Arm_{w_tag}",
            [(x_sp, 0.905, z_sp + 0.012), (0.5 * (x_sp + x_end), 0.895, 0.5 * (z_sp + z_end) + 0.016),
             (x_end, y_end, z_end + 0.008)],
            radius=0.006, segments=8, samples=10, mat_name="trim_black_matte", col=col, parent=parent
        ))
        x_b0 = x_end + (0.24 if w_tag == "L" else 0.22)
        x_b1 = x_end - (0.12 if w_tag == "L" else 0.14)
        objs.append(make_tube_along_points(
            f"Wiper_Blade_{w_tag}",
            [(x_b0, y_end + 0.006, BS.eval_hood_z(x_b0, y_end) + 0.006),
             (x_b1, y_end - 0.004, BS.eval_hood_z(x_b1, y_end) + 0.004)],
            radius=0.0065, segments=6, samples=8, mat_name="rubber_black", col=col, parent=parent
        ))
    return objs


def _build_roof_driving_school_sign_and_antenna(col, parent):
    """
    Двухсторонний крышный световой короб 'Driving School' на крыше Golf IV Variant (1J5):
    - установлен строго между люком (Y=-0.36) и задней антенной (Y=-1.78), в зоне Y=-0.62;
    - занимает ВСЮ свободную ширину крыши между продольными рейлингами (hw = 0.502 м, ширина 1.004 м,
      при рейлингах на X = ±0.525 м — чистый зазор ~8 мм до каждого рейлинга, 0 оверлапов!);
    - конформные прорезиненные магнитные опоры плотно прилегают к кривизне крыши;
    - спереди (+Y) и сзади (-Y) яркие подсвеченные световые панели с крупной надписью 'Driving School'
      (проверенные незеркальные UV с обеих сторон!).
    - Сзади на крыше (Y=-1.78) — аутентичная наклонная штыревая антенна Golf IV 1999!
    """
    objs = []
    y_c = -0.620
    hw = 0.502
    z_roof_edge = BS.eval_roof_z(hw, y_c)
    z_roof_mid = BS.eval_roof_z(0.0, y_c)
    z_base = z_roof_mid + 0.012
    h_box = 0.145
    z_top = z_base + h_box

    # 1. Прорезиненные магнитные опоры-башмаки по краям и центру (плотно повторяют дугу крыши!)
    for x_f, ftag in [(-0.41, "L"), (0.0, "C"), (0.41, "R")]:
        z_rf = BS.eval_roof_z(x_f, y_c)
        h_leg = max(0.016, (z_base + 0.006) - (z_rf - 0.004))
        objs.append(make_box(f"RoofSign_RubberPad_{ftag}", size=(0.110, 0.165, 0.012),
                             location=(x_f, y_c, z_rf + 0.002), bevel=0.004,
                             mat_name="rubber_black", col=col, parent=parent))
        objs.append(make_box(f"RoofSign_FootBracket_{ftag}", size=(0.072, 0.118, h_leg),
                             location=(x_f, y_c, z_rf + h_leg * 0.5), bevel=0.005,
                             mat_name="trim_black_matte", col=col, parent=parent))

    # Нижняя тёмно-синяя поперечная балка-основание во всю ширину короба
    objs.append(make_box("RoofSign_BasePlinth", size=(hw * 2.0 + 0.012, 0.146, 0.022),
                         location=(0.0, y_c, z_base + 0.004), bevel=0.005,
                         mat_name="roof_sign_frame_blue", col=col, parent=parent))

    # 2. Аэродинамический трапециевидный корпус светового короба (тёмно-синий пластик с закруглениями)
    # Профиль сечения в плоскости YZ (трапеция со скруглённым верхом)
    prof_yz = [
        (y_c + 0.068, z_base + 0.012),
        (y_c + 0.056, z_top  - 0.016),
        (y_c + 0.036, z_top),
        (y_c - 0.036, z_top),
        (y_c - 0.056, z_top  - 0.016),
        (y_c - 0.068, z_base + 0.012),
    ]
    g_body = []
    for ix, x_val in enumerate([-hw - 0.004, -hw + 0.012, 0.0, hw - 0.012, hw + 0.004]):
        sc = 0.88 if ix in (0, 4) else 1.0
        zc_m = 0.5 * (z_base + z_top)
        row = [Vector((x_val, y_c + (py - y_c) * sc, zc_m + (pz - zc_m) * sc)) for (py, pz) in prof_yz]
        g_body.append(row)
    body_o = create_mesh_object("RoofSign_FrameHousing", build_grid_bmesh(g_body, closed_v=True),
                                mat_name="roof_sign_frame_blue", col=col, parent=parent,
                                smooth=True, edge_split_deg=42.0)
    objs.append(body_o)

    # Торцевые заглушки короба (левая и правая)
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"RoofSign_EndCap_{tag}", size=(0.016, 0.122, h_box - 0.018),
                             location=(side * hw, y_c, z_base + h_box * 0.5 + 0.004), bevel=0.006,
                             mat_name="roof_sign_frame_blue", col=col, parent=parent))

    # 3. Две крупные подсвеченные лицевые панели с надписью 'Driving School' (спереди +Y и сзади -Y!)
    hw_p = hw - 0.016
    z_p0, z_p1 = z_base + 0.018, z_top - 0.016
    # Передняя панель (смотрит на +Y: стоя спереди слева +X -> u=0, справа -X -> u=1, нормаль +Y!)
    g_pf = [
        [Vector(( hw_p, y_c + 0.069, z_p0)), Vector((-hw_p, y_c + 0.069, z_p0))],
        [Vector(( hw_p, y_c + 0.058, z_p1)), Vector((-hw_p, y_c + 0.058, z_p1))],
    ]
    objs.append(make_conformal_decal("RoofSign_Face_Front", g_pf, [0.0, 1.0], [0.0, 1.0],
                                     "roof_sign_driving_school", col=col, parent=parent, flip_normal=False))
    # Задняя панель (смотрит на -Y: стоя сзади слева -X -> u=0, справа +X -> u=1, нормаль -Y!)
    g_pr = [
        [Vector((-hw_p, y_c - 0.069, z_p0)), Vector(( hw_p, y_c - 0.069, z_p0))],
        [Vector((-hw_p, y_c - 0.058, z_p1)), Vector(( hw_p, y_c - 0.058, z_p1))],
    ]
    objs.append(make_conformal_decal("RoofSign_Face_Rear", g_pr, [0.0, 1.0], [0.0, 1.0],
                                     "roof_sign_driving_school", col=col, parent=parent, flip_normal=False))

    # 4. Задняя штыревая радиоантенна VW Golf IV Variant 1999 на крыше (Y=-1.78!)
    y_ant = -1.780
    z_ant = BS.eval_roof_z(0.0, y_ant)
    objs.append(make_box("Roof_Antenna_Base", size=(0.036, 0.062, 0.022),
                         location=(0.0, y_ant, z_ant + 0.008), bevel=0.007,
                         mat_name="trim_black_matte", col=col, parent=parent))
    objs.append(make_tube_along_points(
        "Roof_Antenna_Mast",
        [(0.0, y_ant - 0.008, z_ant + 0.016), (0.0, y_ant - 0.175, z_ant + 0.255)],
        radius=0.0032, segments=8, samples=8, mat_name="rubber_black", col=col, parent=parent
    ))
    return objs


def build_exterior_details(root_parent):
    """Собирает всю оптику, 2-ламельную решётку Golf IV, передний номер, жабо, антенну и короб Driving School."""
    col = get_or_create_collection("03_Exterior_Details_Optics")
    _build_front_grille_and_plate(col, root_parent)
    _build_headlights_golf4(col, root_parent)
    _build_taillights_variant(col, root_parent)
    _build_cowl_wipers_windshield_seal(col, root_parent)
    _build_roof_driving_school_sign_and_antenna(col, root_parent)
