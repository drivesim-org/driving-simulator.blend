# -*- coding: utf-8 -*-
"""
Шасси, днище, силовая структура кузова, подвеска, рулевое управление,
выхлопная система и топливный бак VW Passat B5 GP (3BG) 1.9 TDI FWD:
- Несущее днище с центральным тоннелем, лонжеронами, моторным щитом, водоотводным коробом,
  передним «телевизором» (lock carrier), передним и задним усилителями бамперов, нишей запаски и подкрылками;
- Легендарная 4-рычажная алюминиевая передняя подвеска B5 (по 2 верхних и 2 нижних кованых
  алюминиевых рычага на каждую сторону, поворотный кулак, стойка с винтовой пружиной и амортизатором,
  подрамник, стабилизатор + С-образные стойки, гидрорейка ГУР с тягами и пыльниками, ШРУСы/полуоси);
- Задняя полузависимая торсионная балка (FWD) с продольными рычагами, раздельными пружинами и амортизаторами;
- Полный выхлопной тракт 1.9 TDI (даунпайп, катализатор, гофра, средний резонатор, задний глушитель
  с двумя загнутыми вниз дизельными патрубками, алюминиевые теплоэкраны);
- Топливный бак HDPE 62 л, заливная горловина, радиатор охлаждения обратки дизтоплива под днищем,
  тормозные и топливные трубки!
"""

import math
import bpy
import bmesh
from mathutils import Vector

import specs as S
import body_surface as BS
from geom_utils import (
    get_or_create_collection, create_mesh_object, build_grid_bmesh,
    make_box, make_cylinder, make_hollow_cylinder, make_tube_along_points,
    make_coil_spring, add_solidify,
)


def _build_unibody_and_underbody(col, root_parent):
    """Несущее днище, лонжероны, тоннель, моторный щит, «телевизор», ниша запаски, подкрылки."""
    objs = []

    # 1. Днище кузова (строго по общей функции BS.eval_floorpan_z, останавливается на Y=-1.43 — ровно стык с полом багажника,
    #    чтобы не задевать круглый вырез ниши запаски на 12 часах!)
    x_prof = [-0.77, -0.71, -0.58, -0.35, -0.18, -0.135, -0.075, 0.0, 0.075, 0.135, 0.18, 0.35, 0.58, 0.71, 0.77]
    g_floor = []
    for iy in range(18):
        y = -1.43 + (1.00 - (-1.43)) * iy / 17.0
        row = [Vector((x, y, BS.eval_floorpan_z(x, y))) for x in x_prof]
        g_floor.append(row)
    fl_obj = create_mesh_object("Underbody_Floorpan", build_grid_bmesh(g_floor),
                                mat_name="underbody_coating", col=col, parent=root_parent,
                                smooth=True, edge_split_deg=45.0)
    # Толщина строго ВНИЗ (offset=-1.0), чтобы металл днища НИКОГДА не пробивал ковролин салона!
    add_solidify(fl_obj, thickness=0.016, offset=-1.0)
    objs.append(fl_obj)

    # 2. Металлический пол багажника с НАСТОЯЩИМ КРУГЛЫМ ВЫРЕЗОМ R=0.348 под нишу запаски!
    # При поднятии фальшпола (Trunk_Liftable_FloorCarpet) видна глубокая ниша с запаской 16" и домкратом!
    g_deck = []
    n_d = 36
    x_hlf, y_c_w, y_min_d, y_max_d, z_d = 0.58, -1.78, -2.18, -1.43, 0.456
    for k in range(n_d):
        a = 2.0 * math.pi * k / n_d
        ca, sa = math.cos(a), math.sin(a)
        # Точка на кромке круглого выреза ниши запаски
        p_in = Vector((0.348 * ca, y_c_w + 0.348 * sa, z_d))
        # Лучевое пересечение с прямоугольником границ пола багажника [-x_hlf, x_hlf] x [y_min_d, y_max_d]
        s_t = 10.0
        if ca > 1e-4: s_t = min(s_t, x_hlf / ca)
        elif ca < -1e-4: s_t = min(s_t, -x_hlf / ca)
        if sa > 1e-4: s_t = min(s_t, (y_max_d - y_c_w) / sa)
        elif sa < -1e-4: s_t = min(s_t, (y_min_d - y_c_w) / sa)
        p_out = Vector((s_t * ca, y_c_w + s_t * sa, z_d))
        g_deck.append([p_in, p_out])
    deck_o = create_mesh_object("Trunk_Floor_RearDeck", build_grid_bmesh(g_deck, closed_u=True, closed_v=False),
                                mat_name="underbody_coating", col=col, parent=root_parent, smooth=False)
    add_solidify(deck_o, thickness=0.012, offset=-1.0)
    objs.append(deck_o)
    # Конусная штампованная ниша запаски (плавно сужается к низу R=0.335 -> R=0.278, дно Z=0.258!)
    g_well = []
    w_prof = [
        (0.348, 0.454),
        (0.336, 0.435),
        (0.312, 0.340),
        (0.285, 0.268),
        (0.265, 0.258),
        (0.012, 0.256),
    ]
    for k in range(36):
        a = 2.0 * math.pi * k / 36.0
        ca, sa = math.cos(a), math.sin(a)
        g_well.append([Vector((pr * ca, -1.78 + pr * sa, pz)) for (pr, pz) in w_prof])
    objs.append(create_mesh_object("Spare_Wheel_Well_Stamped",
                                   build_grid_bmesh(g_well, closed_u=True, closed_v=False),
                                   mat_name="underbody_coating", col=col, parent=root_parent,
                                   smooth=True, edge_split_deg=42.0))
    # Штампованные крестообразные рёбра жёсткости и резиновая дренажная пробка на дне ниши запаски!
    for ang_r in [0.0, math.pi / 2.0]:
        objs.append(make_box(f"Spare_Well_Rib_{int(math.degrees(ang_r))}", size=(0.44, 0.022, 0.010),
                             location=(0.0, -1.78, 0.254), rotation=(0.0, 0.0, ang_r), bevel=0.003,
                             mat_name="underbody_coating", col=col, parent=root_parent))
    objs.append(make_cylinder("Spare_Well_DrainPlug", radius=0.022, depth=0.008, segments=16,
                              axis="Z", location=(0.0, -1.78, 0.252),
                              mat_name="rubber_black", col=col, parent=root_parent))

    # 3. Продольные силовые лонжероны кузова (аккуратно приварены под днищем Z=0.188 — не висят «лодкой» ниже порога!)
    for side, tag in [(-1, "L"), (1, "R")]:
        rail_pts = [
            (side * 0.47,  2.10, 0.43),
            (side * 0.47,  1.55, 0.43),
            (side * 0.49,  1.04, 0.255),
            (side * 0.52,  0.72, 0.188),
            (side * 0.52, -0.95, 0.188),
            (side * 0.50, -1.35, 0.355),
            (side * 0.48, -2.14, 0.405),
        ]
        objs.append(make_tube_along_points(f"Chassis_FrameRail_{tag}", rail_pts,
                                           radius=0.022, segments=8, samples=34,
                                           mat_name="underbody_coating", col=col, parent=root_parent))
        # Окрашенный белый участок лонжерона + штампованный купол-стакан передней стойки B5!
        objs.append(make_box(f"EngineBay_FrameRail_White_{tag}", size=(0.072, 0.96, 0.082),
                             location=(side * 0.475, 1.60, 0.440), bevel=0.008,
                             mat_name="paint_white_inner", col=col, parent=root_parent))
        # Реалистичный штампованный конический купол стакана (вместо гигантской консервной банки!)
        g_twr = []
        twr_prof = [
            (0.132, 0.480),
            (0.122, 0.560),
            (0.106, 0.655),
            (0.092, 0.708),
            (0.076, 0.718),
            (0.036, 0.718),
            (0.034, 0.706),
        ]
        for k in range(28):
            a = 2.0 * math.pi * k / 28.0
            ca, sa = math.cos(a), math.sin(a)
            g_twr.append([Vector((side * 0.565 + pr * ca, S.Y_FRONT_AXLE + pr * sa, pz)) for (pr, pz) in twr_prof])
        objs.append(create_mesh_object(f"EngineBay_StrutTower_{tag}",
                                       build_grid_bmesh(g_twr, closed_u=True, closed_v=False),
                                       mat_name="paint_white_inner", col=col, parent=root_parent,
                                       smooth=True, edge_split_deg=42.0))
        # Опорная шайба стойки + центральный резиновый колпачок + 3 болта + 2 овальные заглушки B5!
        objs.append(make_hollow_cylinder(f"EngineBay_StrutMountRing_{tag}", r_outer=0.068, r_inner=0.032,
                                         depth=0.006, segments=24, axis="Z",
                                         location=(side * 0.565, S.Y_FRONT_AXLE, 0.720),
                                         mat_name="forged_steel", col=col, parent=root_parent))
        objs.append(make_cylinder(f"EngineBay_StrutCap_{tag}", radius=0.033, depth=0.014, segments=20,
                                  axis="Z", location=(side * 0.565, S.Y_FRONT_AXLE, 0.722), bevel=0.004,
                                  mat_name="rubber_black", col=col, parent=root_parent))
        for kb in range(3):
            ab = 2.0 * math.pi * kb / 3.0 + 0.5
            objs.append(make_cylinder(f"EngineBay_StrutBolt_{tag}_{kb+1}", radius=0.0065, depth=0.010,
                                      segments=6, axis="Z",
                                      location=(side * 0.565 + 0.052 * math.cos(ab),
                                                S.Y_FRONT_AXLE + 0.052 * math.sin(ab), 0.724),
                                      mat_name="machined_steel", col=col, parent=root_parent))
        for dy_p, ptag in [(-0.072, "R"), (0.072, "F")]:
            objs.append(make_cylinder(f"EngineBay_StrutAccessPlug_{tag}_{ptag}", radius=0.013, depth=0.006,
                                      segments=14, axis="Z",
                                      location=(side * 0.565, S.Y_FRONT_AXLE + dy_p, 0.715),
                                      mat_name="rubber_black", col=col, parent=root_parent))
        # Формованный брызговик моторного отсека (плавно стыкуется со стаканом и крылом!)
        objs.append(make_box(f"EngineBay_InnerFenderApron_{tag}", size=(0.030, 0.90, 0.22),
                             location=(side * 0.662, 1.50, 0.595), bevel=0.008,
                             mat_name="paint_white_inner", col=col, parent=root_parent))

        # 4. Внутренние пластиковые подкрылки (40 сегментов по дуге — идеально круглая арка, НЕ режут задний диван!)
        for (y_ax, r_a, wtag, dx_list) in [
            (S.Y_FRONT_AXLE, S.ARCH_RADIUS_F, "Front", [0.022, 0.130, 0.235]),
            (S.Y_REAR_AXLE,  S.ARCH_RADIUS_R, "Rear",  [0.022, 0.110, 0.195]),
        ]:
            g_wh = []
            for dx in dx_list:
                row = []
                for k in range(40):
                    ang = math.radians(-10 + 200 * k / 39.0)
                    y_p = y_ax - (r_a - 0.005) * math.cos(ang)
                    z_p = max(0.185, S.TIRE_RADIUS + (r_a - 0.005) * math.sin(ang))
                    x_edge = BS.eval_body_side_x(y_p, z_p, include_wheel_flare=False) - dx
                    row.append(Vector((side * x_edge, y_p, z_p)))
                g_wh.append(row)
            objs.append(create_mesh_object(f"Wheelhouse_Liner_{wtag}_{tag}", build_grid_bmesh(g_wh),
                                           mat_name="trim_black_matte", col=col, parent=root_parent,
                                           smooth=True))

    # 5. Основной моторный щит (Y=1.00) + перегородка водоотводного короба (Y=1.155)
    objs.append(make_box("Chassis_Main_Firewall", size=(1.46, 0.026, 0.58),
                         location=(0.0, S.Y_FIREWALL, 0.555), bevel=0.006,
                         mat_name="paint_white_inner", col=col, parent=root_parent))
    objs.append(make_box("Chassis_Plenum_FalseFirewall", size=(1.36, 0.022, 0.25),
                         location=(0.0, S.Y_PLENUM_WALL, 0.665), bevel=0.005,
                         mat_name="paint_white_inner", col=col, parent=root_parent))
    # Чёрный резиновый уплотнитель вдоль верхней кромки перегородки (ровно на высоте 0.80 м!)
    objs.append(make_tube_along_points("Plenum_Upper_RubberSeal",
                                       [(-0.66, S.Y_PLENUM_WALL, 0.796), (0.0, S.Y_PLENUM_WALL + 0.015, 0.796),
                                        (0.66, S.Y_PLENUM_WALL, 0.796)],
                                       radius=0.010, segments=10, samples=16,
                                       mat_name="rubber_black", col=col, parent=root_parent))
    # Полка водоотводного короба (под АКБ, ЭБУ и фильтр салона)
    objs.append(make_box("Chassis_Plenum_Floor", size=(1.38, 0.175, 0.016),
                         location=(0.0, 1.078, 0.595), bevel=0.003,
                         mat_name="paint_white_inner", col=col, parent=root_parent))

    # 6. Передняя панель («телевизор» / lock carrier) + усилители бамперов (строго внутри контуров бамперов и фар!)
    objs.append(make_box("Front_LockCarrier_TopBeam", size=(0.88, 0.072, 0.042),
                         location=(0.0, 2.095, 0.650), bevel=0.006,
                         mat_name="trim_black_matte", col=col, parent=root_parent))
    objs.append(make_box("Front_LockCarrier_BotBeam", size=(1.08, 0.068, 0.048),
                         location=(0.0, 2.115, 0.250), bevel=0.006,
                         mat_name="trim_black_matte", col=col, parent=root_parent))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Front_LockCarrier_Side_{tag}", size=(0.075, 0.080, 0.41),
                             location=(side * 0.445, 2.105, 0.450), bevel=0.006,
                             mat_name="trim_black_matte", col=col, parent=root_parent))
        objs.append(make_box(f"Front_Bumper_CrashBox_{tag}", size=(0.064, 0.095, 0.072),
                             location=(side * 0.425, 2.125, 0.440), bevel=0.005,
                             mat_name="cast_aluminum", col=col, parent=root_parent))
    objs.append(make_box("Front_Hood_Latch_Lock", size=(0.105, 0.055, 0.062),
                         location=(0.0, 2.135, 0.648), bevel=0.005,
                         mat_name="forged_steel", col=col, parent=root_parent))
    # Алюминиевые усилители переднего и заднего бамперов (утоплены внутрь скорлупы бампера без торчащих углов!)
    objs.append(make_box("Front_Bumper_CrashBar", size=(0.98, 0.048, 0.076),
                         location=(0.0, 2.165, 0.440), bevel=0.008,
                         mat_name="cast_aluminum", col=col, parent=root_parent))
    objs.append(make_box("Rear_Bumper_CrashBar", size=(0.98, 0.046, 0.072),
                         location=(0.0, -2.185, 0.440), bevel=0.008,
                         mat_name="cast_aluminum", col=col, parent=root_parent))

    # 7. Пластиковые аэродинамические щитки днища (слева и справа вдоль порогов — оригинал B5.5!)
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Underbody_AeroShield_{tag}", size=(0.36, 1.62, 0.010),
                             location=(side * 0.42, -0.05, 0.184), bevel=0.003,
                             mat_name="trim_black_matte", col=col, parent=root_parent))

    return objs


def _build_front_4link_suspension(col, root_parent):
    """
    Знаменитая 4-рычажная передняя подвеска VW Passat B5 / Audi A4 B5 (PL45):
    - Силовой трубчато-штампованный передний подрамник с 4 сайлентблоками;
    - По 4 кованых алюминиевых рычага с каждой стороны (верхний передний, верхний задний,
      нижний прямой несущий, нижний изогнутый кривой рычаг) с шаровыми и сайлентблоками!
    - Высокий чугунно-алюминиевый поворотный кулак (upright);
    - Амортизационная стойка с вилкой крепления к нижнему прямому рычагу, винтовая пружина и верхняя опора;
    - Передний стабилизатор поперечной устойчивости + С-образные стойки стабилизатора;
    - Рулевая рейка ГУР с гофрированными пыльниками, рулевыми тягами и наконечниками;
    - Передние приводные валы (полуоси) со внутренними триподами (фланец 108 мм к КПП 01E) и наружными ШРУСами!
    """
    objs = []
    yf = S.Y_FRONT_AXLE  # +1.3515 м

    # 1. Скульптурный штампованно-трубчатый H-подрамник Passat B5 (вместо 4 плоских брусков!)
    # Изогнутая трубчатая передняя и задняя поперечины + профилированные боковые консоли с 4 сайлентблоками!
    objs.append(make_tube_along_points(
        "Front_Subframe_FrontCross",
        [(-0.44, yf + 0.12, 0.220), (-0.28, yf + 0.16, 0.214), (0.0, yf + 0.17, 0.212),
         ( 0.28, yf + 0.16, 0.214), ( 0.44, yf + 0.12, 0.220)],
        radius=0.027, segments=12, samples=22, mat_name="chassis_black", col=col, parent=root_parent
    ))
    objs.append(make_tube_along_points(
        "Front_Subframe_RearCross",
        [(-0.48, yf - 0.34, 0.212), (-0.26, yf - 0.36, 0.208), (0.0, yf - 0.36, 0.208),
         ( 0.26, yf - 0.36, 0.208), ( 0.48, yf - 0.34, 0.212)],
        radius=0.026, segments=12, samples=22, mat_name="chassis_black", col=col, parent=root_parent
    ))
    for side, tag in [(-1, "L"), (1, "R")]:
        s = float(side)
        # Изогнутый боковой рычаг-лонжерон подрамника (с утолщением под проушины 4-link!)
        objs.append(make_tube_along_points(
            f"Front_Subframe_SideRail_{tag}",
            [(s * 0.43, yf + 0.14, 0.222), (s * 0.39, yf - 0.06, 0.216), (s * 0.46, yf - 0.34, 0.214)],
            radius=0.030, segments=12, samples=16, mat_name="chassis_black", col=col, parent=root_parent
        ))
        # 2 круглых резинометаллических сайлентблока крепления подрамника к кузову + болты М12!
        for ym_sf, sftag in [(yf + 0.14, "Front"), (yf - 0.34, "Rear")]:
            xm_sf = s * (0.43 if sftag == "Front" else 0.47)
            objs.append(make_cylinder(f"Front_Subframe_Bushing_{sftag}_{tag}", radius=0.034, depth=0.056,
                                      segments=20, axis="Z", location=(xm_sf, ym_sf, 0.222), bevel=0.005,
                                      mat_name="rubber_black", col=col, parent=root_parent))
            objs.append(make_cylinder(f"Front_Subframe_Bolt_{sftag}_{tag}", radius=0.011, depth=0.016,
                                      segments=6, axis="Z", location=(xm_sf, ym_sf, 0.192),
                                      mat_name="machined_steel", col=col, parent=root_parent))
        # Гидроопора двигателя + ЛИТАЯ АЛЮМИНИЕВАЯ ЛАПА К БЛОКУ + КРОНШТЕЙН К ПОДРАМНИКУ/ЛОНЖЕРОНУ (НЕ висит!)
        objs.append(make_cylinder(f"Engine_HydroMount_{tag}", radius=0.044, depth=0.084, segments=20,
                                  axis="Z", location=(s * 0.30, yf + 0.36, 0.295), bevel=0.006,
                                  mat_name="rubber_black", col=col, parent=root_parent))
        # Литая алюминиевая лапа двигателя от стенки блока (x=±0.095) на верх гидроопоры (x=±0.30, z=0.335)!
        objs.append(make_tube_along_points(
            f"Engine_Mount_AluArm_{tag}",
            [(s * 0.092, yf + 0.36, 0.360), (s * 0.20, yf + 0.36, 0.348), (s * 0.30, yf + 0.36, 0.338)],
            radius=0.022, segments=10, samples=10, mat_name="cast_aluminum", col=col, parent=root_parent
        ))
        # Стальной опорный кронштейн от низа гидроопоры (z=0.252) к переднему подрамнику и лонжерону!
        objs.append(make_tube_along_points(
            f"Engine_Mount_LowerBracket_{tag}",
            [(s * 0.30, yf + 0.36, 0.252), (s * 0.40, yf + 0.26, 0.232), (s * 0.43, yf + 0.14, 0.222)],
            radius=0.020, segments=10, samples=10, mat_name="chassis_black", col=col, parent=root_parent
        ))
        objs.append(make_tube_along_points(
            f"Engine_Mount_RailBrace_{tag}",
            [(s * 0.30, yf + 0.36, 0.258), (s * 0.46, yf + 0.36, 0.415)],
            radius=0.016, segments=8, samples=8, mat_name="chassis_black", col=col, parent=root_parent
        ))
        # Кронштейн и резиновая подушка КПП 01E: жёстко соединяют нижний картер КПП с задней поперечиной подрамника!
        objs.append(make_tube_along_points(
            f"Gearbox_Mount_AluArm_{tag}",
            [(s * 0.115, yf - 0.30, 0.268), (s * 0.24, yf - 0.32, 0.262), (s * 0.30, yf - 0.34, 0.245)],
            radius=0.018, segments=10, samples=10, mat_name="cast_aluminum", col=col, parent=root_parent
        ))
        objs.append(make_box(f"Gearbox_Mount_Bracket_{tag}", size=(0.068, 0.088, 0.056),
                             location=(s * 0.30, yf - 0.345, 0.228), bevel=0.008,
                             mat_name="rubber_black", col=col, parent=root_parent))

        # 2. Высокий поворотный кулак (Steering Knuckle / Upright B5 — идёт от нижних шаровых вверх к верхним!)
        x_kn = s * (S.X_WHEEL_F - 0.078)
        kn_pts = [
            (x_kn, yf, 0.215),
            (x_kn, yf, 0.316),
            (x_kn - s * 0.045, yf - 0.015, 0.515),
            (x_kn - s * 0.078, yf - 0.018, 0.618),
        ]
        objs.append(make_tube_along_points(f"Front_Steering_Knuckle_{tag}", kn_pts,
                                           radius=0.025, segments=12, samples=14,
                                           mat_name="forged_steel", col=col, parent=root_parent))
        objs.append(make_cylinder(f"Front_WheelHub_Housing_{tag}", radius=0.056, depth=0.065, segments=24,
                                  axis="X", location=(x_kn + s * 0.015, yf, S.TIRE_RADIUS), bevel=0.005,
                                  mat_name="forged_steel", col=col, parent=root_parent))

        # 3. ЧЕТЫРЕ КОВАНЫХ АЛЮМИНИЕВЫХ РЫЧАГА 4-LINK С САЙЛЕНТБЛОКАМИ (верхние строго под куполом стакана!)
        objs.append(make_tube_along_points(
            f"Front_Lower_FrontArm_{tag}",
            [(s * 0.38, yf + 0.04, 0.220), (s * 0.53, yf + 0.03, 0.225), (x_kn, yf + 0.015, 0.225)],
            radius=0.020, segments=10, samples=10, mat_name="cast_aluminum", col=col, parent=root_parent
        ))
        objs.append(make_cylinder(f"Front_Lower_FrontBushing_{tag}", radius=0.026, depth=0.056, segments=18,
                                  axis="Y", location=(s * 0.38, yf + 0.04, 0.220), bevel=0.004,
                                  mat_name="rubber_black", col=col, parent=root_parent))
        objs.append(make_tube_along_points(
            f"Front_Lower_RearCurvedArm_{tag}",
            [(s * 0.43, yf - 0.31, 0.215), (s * 0.56, yf - 0.19, 0.222), (x_kn, yf - 0.022, 0.220)],
            radius=0.022, segments=10, samples=14, mat_name="cast_aluminum", col=col, parent=root_parent
        ))
        objs.append(make_cylinder(f"Front_Lower_RearHydroBushing_{tag}", radius=0.034, depth=0.058, segments=20,
                                  axis="Z", location=(s * 0.43, yf - 0.31, 0.215), bevel=0.005,
                                  mat_name="rubber_black", col=col, parent=root_parent))
        # Верхние рычаги строго внутри ниши стакана (z=0.618, |x|>=0.525 — НЕ торчат штырями из стакана в моторном отсеке!)
        objs.append(make_tube_along_points(
            f"Front_Upper_FrontArm_{tag}",
            [(s * 0.535, yf + 0.085, 0.625), (s * 0.575, yf + 0.055, 0.622), (x_kn - s * 0.075, yf + 0.012, 0.618)],
            radius=0.013, segments=10, samples=10, mat_name="cast_aluminum", col=col, parent=root_parent
        ))
        objs.append(make_tube_along_points(
            f"Front_Upper_RearArm_{tag}",
            [(s * 0.535, yf - 0.095, 0.625), (s * 0.575, yf - 0.060, 0.622), (x_kn - s * 0.078, yf - 0.024, 0.618)],
            radius=0.013, segments=10, samples=10, mat_name="cast_aluminum", col=col, parent=root_parent
        ))
        for (bx, by, bz, bnm) in [
            (x_kn, yf + 0.015, 0.228, "LF"), (x_kn, yf - 0.022, 0.225, "LR"),
            (x_kn - s * 0.075, yf + 0.012, 0.610, "UF"), (x_kn - s * 0.078, yf - 0.024, 0.610, "UR"),
        ]:
            objs.append(make_cylinder(f"Front_BallJoint_{bnm}_{tag}", radius=0.015, depth=0.024,
                                      segments=14, axis="Z", location=(bx, by, bz),
                                      mat_name="rubber_black", col=col, parent=root_parent))

        # 4. Передняя амортизационная стойка (вилка внизу вокруг полуоси + амортизатор + винтовая пружина!)
        # Нижняя алюминиевая вилка (огибает приводной вал спереди и сзади!)
        for dy_f in [-0.038, 0.038]:
            objs.append(make_tube_along_points(
                f"Front_Strut_Fork_{tag}_{'F' if dy_f > 0 else 'R'}",
                [(s * 0.525, yf + 0.03 + dy_f * 0.3, 0.225),
                 (s * 0.540, yf + dy_f, 0.320),
                 (s * 0.555, yf + 0.005, 0.395)],
                radius=0.012, segments=8, samples=8, mat_name="cast_aluminum", col=col, parent=root_parent
            ))
        # Корпус амортизатора + хромированный шток + отбойник + чашки
        objs.append(make_cylinder(f"Front_Shock_Body_{tag}", radius=0.024, depth=0.28, segments=20,
                                  axis="Z", location=(s * 0.558, yf, 0.515), rotation=(0.0, s * 0.08, 0.0),
                                  mat_name="chassis_black", col=col, parent=root_parent))
        objs.append(make_cylinder(f"Front_Shock_Rod_{tag}", radius=0.009, depth=0.11, segments=16,
                                  axis="Z", location=(s * 0.566, yf, 0.652), rotation=(0.0, s * 0.06, 0.0),
                                  mat_name="chrome", col=col, parent=root_parent))
        objs.append(make_cylinder(f"Front_Spring_LowerPerch_{tag}", radius=0.062, depth=0.012, segments=24,
                                  axis="Z", location=(s * 0.555, yf, 0.430), rotation=(0.0, s * 0.08, 0.0),
                                  mat_name="chassis_black", col=col, parent=root_parent))
        objs.append(make_cylinder(f"Front_Strut_TopMount_{tag}", radius=0.076, depth=0.028, segments=24,
                                  axis="Z", location=(s * 0.568, yf, 0.695),
                                  mat_name="cast_aluminum", col=col, parent=root_parent))
        # Винтовая пружина передней подвески (строго под куполом стакана!)
        objs.append(make_coil_spring(f"Front_CoilSpring_{tag}", radius=0.054, wire_radius=0.0070,
                                     height=0.250, turns=6.0, location=(s * 0.562, yf, 0.558),
                                     rotation=(0.0, s * 0.06, 0.0), mat_name="chassis_black",
                                     col=col, parent=root_parent))

        # 5. С-образная стойка переднего стабилизатора (характерная деталь B5!)
        objs.append(make_tube_along_points(
            f"Front_SwayBar_EndLink_{tag}",
            [(s * 0.525, yf + 0.14, 0.255), (s * 0.545, yf + 0.11, 0.240), (s * 0.535, yf + 0.045, 0.228)],
            radius=0.009, segments=8, samples=10, mat_name="cast_aluminum", col=col, parent=root_parent
        ))

        # 6. Приводной вал (полуось) с внутренним и наружным ШРУСами и гофрированными пыльниками!
        # От фланца КПП 01E (|X| = 0.145, Y = yf, Z = 0.318) до ступицы (|X| = 0.675, Y = yf, Z = 0.316)
        objs.append(make_cylinder(f"Front_CV_AxleShaft_{tag}", radius=0.015, depth=0.40, segments=16,
                                  axis="X", location=(s * 0.410, yf, 0.317),
                                  mat_name="chassis_black", col=col, parent=root_parent))
        # Внутренний ШРУС (фланец 108 мм на 6 болтов к коробке!) + пыльник
        objs.append(make_cylinder(f"Front_CV_InnerJoint_{tag}", radius=0.052, depth=0.048, segments=20,
                                  axis="X", location=(s * 0.165, yf, 0.318), bevel=0.004,
                                  mat_name="forged_steel", col=col, parent=root_parent))
        objs.append(make_cylinder(f"Front_CV_InnerBoot_{tag}", radius=0.046, r_top=0.022, depth=0.085,
                                  segments=18, axis="X", location=(s * 0.225, yf, 0.318),
                                  rotation=(0.0, 0.0, math.pi if side < 0 else 0.0),
                                  mat_name="rubber_black", col=col, parent=root_parent))
        # Наружный ШРУС (Rzeppa у ступицы) + пыльник
        objs.append(make_cylinder(f"Front_CV_OuterJoint_{tag}", radius=0.046, depth=0.058, segments=20,
                                  axis="X", location=(s * 0.640, yf, 0.316), bevel=0.004,
                                  mat_name="forged_steel", col=col, parent=root_parent))
        objs.append(make_cylinder(f"Front_CV_OuterBoot_{tag}", radius=0.044, r_top=0.021, depth=0.085,
                                  segments=18, axis="X", location=(s * 0.580, yf, 0.316),
                                  rotation=(0.0, 0.0, 0.0 if side < 0 else math.pi),
                                  mat_name="rubber_black", col=col, parent=root_parent))

    # 7. Передний стабилизатор поперечной устойчивости (29 мм торсион, проходит перед подрамником!)
    sway_pts = [
        (-0.525, yf + 0.145, 0.258),
        (-0.435, yf + 0.235, 0.255),
        (-0.220, yf + 0.255, 0.250),
        ( 0.220, yf + 0.255, 0.250),
        ( 0.435, yf + 0.235, 0.255),
        ( 0.525, yf + 0.145, 0.258),
    ]
    objs.append(make_tube_along_points("Front_AntiRoll_Bar", sway_pts, radius=0.0145, segments=12,
                                       samples=24, mat_name="chassis_black", col=col, parent=root_parent))
    # Резиновые втулки и скобы крепления переднего стабилизатора к лонжеронам/подрамнику (НЕ висит!)
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Front_SwayBar_Clamp_{tag}", size=(0.042, 0.052, 0.048),
                             location=(side * 0.435, yf + 0.225, 0.258), bevel=0.006,
                             mat_name="rubber_black", col=col, parent=root_parent))
        objs.append(make_tube_along_points(
            f"Front_SwayBar_Bracket_{tag}",
            [(side * 0.435, yf + 0.225, 0.275), (side * 0.465, yf + 0.225, 0.425)],
            radius=0.014, segments=8, samples=6, mat_name="chassis_black", col=col, parent=root_parent
        ))

    # 8. Рулевая рейка ГУР (ZF/Koyo — на B5 стоит ВЫСОКО в водоотводном коробе на моторном щите!)
    z_rack = 0.610
    y_rack = 1.185
    objs.append(make_cylinder("Steering_Rack_Housing", radius=0.028, depth=0.68, segments=20,
                              axis="X", location=(0.0, y_rack, z_rack), bevel=0.004,
                              mat_name="cast_aluminum", col=col, parent=root_parent))
    # Рулевой золотник (pinion valve) на левой стороне (LHD!) и карданный вал к рулевой колонке!
    objs.append(make_cylinder("Steering_Rack_PinionValve", radius=0.026, depth=0.115, segments=18,
                              axis="Z", location=(-0.30, y_rack - 0.015, z_rack + 0.035),
                              rotation=(0.45, 0.0, 0.0), mat_name="cast_aluminum", col=col, parent=root_parent))
    objs.append(make_tube_along_points("Steering_Intermediate_Shaft",
                                       [(-0.30, y_rack - 0.035, z_rack + 0.075), (-0.36, 0.90, 0.725)],
                                       radius=0.011, segments=10, samples=8,
                                       mat_name="forged_steel", col=col, parent=root_parent))
    # Пыльники и рулевые тяги к высоким поворотным кулакам!
    for side, tag in [(-1, "L"), (1, "R")]:
        s = float(side)
        objs.append(make_cylinder(f"Steering_Rack_Boot_{tag}", radius=0.024, depth=0.13, segments=16,
                                  axis="X", location=(s * 0.39, y_rack, z_rack),
                                  mat_name="rubber_black", col=col, parent=root_parent))
        objs.append(make_tube_along_points(
            f"Steering_TieRod_{tag}",
            [(s * 0.44, y_rack, z_rack), (s * 0.61, yf - 0.065, 0.565)],
            radius=0.009, segments=10, samples=8, mat_name="forged_steel", col=col, parent=root_parent
        ))

    return objs


def _build_rear_torsion_beam_suspension(col, root_parent):
    """
    Задняя полузависимая торсионная балка FWD VW Passat B5.5 (3BG):
    - Поперечная V-образная балка скручивания + встроенный стабилизатор;
    - Левый и правый штампованные продольные рычаги с крупными сайлентблоками у кузова;
    - Цапфы задних ступиц;
    - Раздельные задние винтовые пружины и раздельные телескопические амортизаторы!
    """
    objs = []
    yr = S.Y_REAR_AXLE  # -1.3515 м

    # Поперечная торсионная балка (идёт чуть впереди задней оси, Y ≈ -1.21 м)
    objs.append(make_box("Rear_TorsionBeam_CrossMember", size=(1.18, 0.075, 0.072),
                         location=(0.0, yr + 0.145, 0.285), bevel=0.010,
                         mat_name="chassis_black", col=col, parent=root_parent))

    for side, tag in [(-1, "L"), (1, "R")]:
        s = float(side)
        # Продольный рычаг (от кронштейна кузова Y=-0.94 через поперечину к цапфе Y=-1.3515)
        arm_pts = [
            (s * 0.585, yr + 0.415, 0.255),
            (s * 0.595, yr + 0.145, 0.285),
            (s * 0.645, yr,         0.316),
        ]
        objs.append(make_tube_along_points(f"Rear_TrailingArm_{tag}", arm_pts, radius=0.032,
                                           segments=10, samples=12, mat_name="chassis_black",
                                           col=col, parent=root_parent))
        # Кронштейн крепления задней балки к кузову + сайлентблок
        objs.append(make_box(f"Rear_Axle_BodyBracket_{tag}", size=(0.095, 0.125, 0.105),
                             location=(s * 0.585, yr + 0.425, 0.275), bevel=0.008,
                             mat_name="cast_aluminum", col=col, parent=root_parent))
        # Задняя цапфа (stub axle) к ступице
        objs.append(make_cylinder(f"Rear_StubAxle_{tag}", radius=0.044, depth=0.085, segments=20,
                                  axis="X", location=(s * 0.675, yr, 0.316), bevel=0.004,
                                  mat_name="forged_steel", col=col, parent=root_parent))
        # Задняя винтовая пружина (строго в нише арки Z<=0.505 — НИКОГДА не пробивает пол багажника!)
        objs.append(make_cylinder(f"Rear_Spring_Perch_{tag}", radius=0.058, depth=0.014, segments=20,
                                  axis="Z", location=(s * 0.585, yr + 0.035, 0.305),
                                  mat_name="chassis_black", col=col, parent=root_parent))
        objs.append(make_coil_spring(f"Rear_CoilSpring_{tag}", radius=0.052, wire_radius=0.0068,
                                     height=0.195, turns=5.5, location=(s * 0.585, yr + 0.035, 0.405),
                                     mat_name="chassis_black", col=col, parent=root_parent))
        # Задний раздельный амортизатор (стоит за пружиной, наклонён вперёд к арке!)
        objs.append(make_cylinder(f"Rear_Shock_Body_{tag}", radius=0.023, depth=0.30, segments=18,
                                  axis="Z", location=(s * 0.615, yr - 0.055, 0.445),
                                  rotation=(0.14, 0.0, 0.0), mat_name="chassis_black",
                                  col=col, parent=root_parent))
        objs.append(make_cylinder(f"Rear_Shock_Rod_{tag}", radius=0.008, depth=0.14, segments=14,
                                  axis="Z", location=(s * 0.615, yr - 0.032, 0.620),
                                  rotation=(0.14, 0.0, 0.0), mat_name="chrome",
                                  col=col, parent=root_parent))
        objs.append(make_box(f"Rear_Shock_TopMount_{tag}", size=(0.065, 0.095, 0.042),
                             location=(s * 0.615, yr - 0.020, 0.685), bevel=0.006,
                             mat_name="cast_aluminum", col=col, parent=root_parent))

    return objs


def _build_exhaust_and_fuel_system(col, root_parent):
    """
    Выхлопная система 1.9 TDI PD + топливный бак 62 л + радиатор охлаждения обратки топлива
    + алюминиевые теплоэкраны и магистрали под днищем!
    """
    objs = []

    # 1. Выхлопная система 1.9 TDI (от турбины справа Y=+1.62 до двойных загнутых вниз труб слева сзади!)
    # Даунпайп (от горячей улитки турбины справа -> катализатор -> гофра -> уходит в центральный тоннель!)
    downpipe_pts = [
        (0.24, 1.56, 0.48),   # Фланец выхода турбины Garrett GT1749VA (правая сторона!)
        (0.26, 1.44, 0.36),
        (0.20, 1.32, 0.25),
        (0.08, 1.12, 0.225),
        (0.02, 0.75, 0.235),
    ]
    objs.append(make_tube_along_points("Exhaust_Downpipe_TDI", downpipe_pts, radius=0.028,
                                       segments=14, samples=22, mat_name="exhaust_steel",
                                       col=col, parent=root_parent))
    # Каталитический нейтрализатор (сразу за турбиной) и сильфонная гофра!
    objs.append(make_cylinder("Exhaust_Catalytic_Converter", radius=0.062, depth=0.22, segments=22,
                              axis="Y", location=(0.245, 1.44, 0.365), rotation=(-0.65, 0.0, 0.22),
                              bevel=0.015, mat_name="exhaust_steel", col=col, parent=root_parent))
    objs.append(make_cylinder("Exhaust_FlexPipe", radius=0.036, depth=0.14, segments=18,
                              axis="Y", location=(0.135, 1.21, 0.232), rotation=(0.12, 0.0, 0.48),
                              mat_name="machined_steel", col=col, parent=root_parent))

    # Центральная выхлопная труба в тоннеле -> огибает заднюю балку слева -> задний глушитель!
    mid_pipe_pts = [
        ( 0.02,  0.75, 0.235),
        ( 0.00,  0.10, 0.235),
        (-0.02, -0.55, 0.235),
        (-0.18, -0.98, 0.245),
        (-0.34, -1.24, 0.375),  # Перегиб над торсионной балкой!
        (-0.42, -1.52, 0.275),
        (-0.46, -1.78, 0.260),
    ]
    objs.append(make_tube_along_points("Exhaust_MidPipe", mid_pipe_pts, radius=0.027,
                                       segments=14, samples=28, mat_name="exhaust_steel",
                                       col=col, parent=root_parent))

    # Средний резонатор (в центральном тоннеле)
    objs.append(make_box("Exhaust_Center_Resonator", size=(0.155, 0.48, 0.092),
                         location=(0.0, -0.25, 0.242), bevel=0.032,
                         mat_name="exhaust_steel", col=col, parent=root_parent))

    # Овальный литой задний глушитель (слева рядом с нишей запаски) + 2 ПОЛЫХ тёмных внутри дизельных патрубка TDI!
    muf_o = make_cylinder("Exhaust_Rear_Muffler", radius=0.115, depth=0.46, segments=24,
                          axis="Y", location=(-0.47, -1.94, 0.272), bevel=0.020,
                          mat_name="exhaust_steel", col=col, parent=root_parent)
    muf_o.scale = (1.05, 1.0, 0.66)
    objs.append(muf_o)
    for dx_t, ttag in [(-0.042, "L"), (0.042, "R")]:
        tip_pts = [
            (-0.47 + dx_t, -2.16, 0.256),
            (-0.47 + dx_t, -2.26, 0.250),
            (-0.47 + dx_t, -2.30, 0.214),  # Загиб вниз — фирменный признак дизельного 1.9 TDI!
        ]
        objs.append(make_tube_along_points(f"Exhaust_TDI_DownturnedTip_{ttag}", tip_pts,
                                           radius=0.023, segments=18, samples=12,
                                           cap_ends=False, mat_name="exhaust_steel",
                                           col=col, parent=root_parent))
        # Тёмный закопчённый срез внутри каждого выхлопного патрубка (реалистичная глубина трубы сзади!)
        objs.append(make_cylinder(f"Exhaust_TDI_TipBore_{ttag}", radius=0.019, depth=0.014, segments=16,
                                  axis="Z", location=(-0.47 + dx_t, -2.297, 0.218),
                                  rotation=(0.72, 0.0, 0.0), mat_name="rubber_black",
                                  col=col, parent=root_parent))

    # Алюминиевые гофрированные теплоэкраны над выхлопом в тоннеле и над задним глушителем!
    objs.append(make_box("Exhaust_Tunnel_HeatShield", size=(0.22, 1.48, 0.012),
                         location=(0.0, -0.08, 0.305), bevel=0.004,
                         mat_name="heat_shield", col=col, parent=root_parent))
    objs.append(make_box("Exhaust_Rear_HeatShield", size=(0.30, 0.56, 0.010),
                         location=(-0.47, -1.96, 0.355), bevel=0.004,
                         mat_name="heat_shield", col=col, parent=root_parent))

    # 2. Топливный бак 62 л (строго под днищем Z<=0.355 — НОЛЬ пересечения с полом, ковром и задним сиденьем!)
    objs.append(make_box("Fuel_Tank_HDPE_62L", size=(0.94, 0.50, 0.160),
                         location=(0.08, -1.04, 0.270), bevel=0.042, bevel_segs=3,
                         mat_name="hdpe_tank", col=col, parent=root_parent))
    for x_str, stag in [(-0.18, "L"), (0.34, "R")]:
        objs.append(make_box(f"Fuel_Tank_Strap_{stag}", size=(0.036, 0.52, 0.008),
                             location=(x_str, -1.04, 0.188), bevel=0.002,
                             mat_name="chassis_black", col=col, parent=root_parent))
    filler_pts = [
        (0.52, -1.10, 0.34),
        (0.66, -1.35, 0.48),
        (0.75, -1.62, 0.72),
        (0.80, -1.685, 0.765),
    ]
    objs.append(make_tube_along_points("Fuel_Filler_Pipe", filler_pts, radius=0.024, segments=12,
                                       samples=16, mat_name="hdpe_tank", col=col, parent=root_parent))

    # 3. Алюминиевый радиатор охлаждения обратки дизтоплива под правым порогом (с рёбрами охлаждения!)
    objs.append(make_box("TDI_Underbody_FuelCooler", size=(0.145, 0.42, 0.022),
                         location=(0.44, -0.15, 0.184), bevel=0.004,
                         mat_name="machined_aluminum", col=col, parent=root_parent))
    for k_f in range(6):
        objs.append(make_box(f"TDI_FuelCooler_Fin_{k_f+1}", size=(0.006, 0.40, 0.012),
                             location=(0.385 + k_f * 0.022, -0.15, 0.171),
                             mat_name="machined_aluminum", col=col, parent=root_parent))

    # 4. Топливные и тормозные магистрали (аккуратно без перехлёстов доходят до бака и задних суппортов!)
    for dx_l, col_m, lname, mid_rear, end_pt in [
        ( 0.34, "rubber_black", "Fuel_Line_Supply",  ( 0.34, -0.82, 0.200), ( 0.28, -1.02, 0.30)),
        ( 0.36, "rubber_black", "Fuel_Line_Return",  ( 0.36, -0.82, 0.200), ( 0.32, -1.02, 0.30)),
        (-0.36, "copper",       "Brake_Line_RearL",  (-0.38, -1.18, 0.295), (-0.56, -1.24, 0.31)),
        (-0.33, "copper",       "Brake_Line_RearR",  (-0.32, -1.20, 0.298), ( 0.54, -1.22, 0.30)),
    ]:
        pts_l = [(dx_l, 1.12, 0.30), (dx_l, 0.78, 0.198), (dx_l, -0.80, 0.198), mid_rear, end_pt]
        objs.append(make_tube_along_points(lname, pts_l, radius=0.0040, segments=6, samples=22,
                                           mat_name=col_m, col=col, parent=root_parent))

    return objs


def build_chassis_and_suspension(root_parent):
    col_ch = get_or_create_collection("03_Chassis_Underbody")
    col_su = get_or_create_collection("04_Suspension_Steering_Brakes")
    _build_unibody_and_underbody(col_ch, root_parent)
    _build_front_4link_suspension(col_su, root_parent)
    _build_rear_torsion_beam_suspension(col_su, root_parent)
    _build_exhaust_and_fuel_system(col_ch, root_parent)
