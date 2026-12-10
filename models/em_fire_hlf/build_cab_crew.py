# -*- coding: utf-8 -*-
"""
Кабина и кабина боевого расчёта (Gruppenkabine 1+8) немецкого пожарного автомобиля
HLF 20/16 (FEUERWEHR 112), унаследованная по стилю и пропорциям от Mercedes-Benz Actros MP1:
- Массивный 2-ярусный чисто-белый бампер (RAL 9010) с 2-ярусной оптикой, госномером S FW 112
  и стробоскопами Frontblitzer;
- 3 рифлёные ступеньки переднего входа + чисто-белые колёсные арки;
- Трапециевидная 5-ламельная чёрная решётка Actros MP1 с 3D-звездой Mercedes-Benz,
  встроенными синими LED-вспышками (Frontblitzer) и 3-ступенчатыми красными дефлекторами;
- Пожарно-красная (RAL 3000) удлинённая кабина расчёта с непрерывной белой полосой,
  надписями FEUERWEHR 112 и HLF 20/16, 4 открываемыми дверями (Door_FL, Door_FR, Door_RL, Door_RR),
  внутренними дверными картами, утопленными ступеньками расчёта, поручнями и зеркалами!
"""

import math
import bmesh
from mathutils import Vector

import specs as S
from geom_utils import (
    get_or_create_collection, make_empty, create_mesh_object, assign_planar_uv,
    make_box, make_cylinder, make_hollow_cylinder, make_tube_along_points, make_3d_text,
)


def _loc(world_pt, origin):
    return (world_pt[0] - origin[0], world_pt[1] - origin[1], world_pt[2] - origin[2])


def _make_mercedes_3d_star(name, radius, location, col, parent):
    """Гранёная 3D трёхлучевая звезда Mercedes-Benz в хромированном кольце (лицом в +Y)."""
    make_hollow_cylinder(f"{name}_Ring", r_outer=radius, r_inner=radius * 0.87, depth=0.026,
                         segments=40, axis="Y", location=location,
                         mat_name="chrome", col=col, parent=parent)
    make_cylinder(f"{name}_Backing", radius=radius * 0.94, depth=0.024, segments=36, axis="Y",
                  location=(location[0], location[1] - 0.014, location[2]),
                  mat_name="grille_graphite", col=col, parent=parent)

    bm = bmesh.new()
    v_peak = bm.verts.new((0.0, 0.022, 0.0))
    v_back = bm.verts.new((0.0, -0.010, 0.0))
    r_tip = radius * 0.90
    r_in = radius * 0.165
    angles_tip = [math.radians(90.0), math.radians(-30.0), math.radians(210.0)]
    angles_in = [math.radians(30.0), math.radians(-90.0), math.radians(150.0)]

    v_tips = [bm.verts.new((r_tip * math.cos(a), 0.002, r_tip * math.sin(a))) for a in angles_tip]
    v_ins = [bm.verts.new((r_in * math.cos(a), 0.004, r_in * math.sin(a))) for a in angles_in]
    v_tips_b = [bm.verts.new((r_tip * math.cos(a), -0.010, r_tip * math.sin(a))) for a in angles_tip]
    v_ins_b = [bm.verts.new((r_in * math.cos(a), -0.010, r_in * math.sin(a))) for a in angles_in]

    for i in range(3):
        vt, vi_r, vi_l = v_tips[i], v_ins[i], v_ins[(i - 1) % 3]
        vtb, virb, vilb = v_tips_b[i], v_ins_b[i], v_ins_b[(i - 1) % 3]
        bm.faces.new((v_peak, vi_r, vt))
        bm.faces.new((v_peak, vt, vi_l))
        bm.faces.new((v_back, vtb, virb))
        bm.faces.new((v_back, vilb, vtb))
        bm.faces.new((vi_r, virb, vtb, vt))
        bm.faces.new((vt, vtb, vilb, vi_l))

    create_mesh_object(f"{name}_Star", bm, mat_name="chrome", col=col, parent=parent,
                       smooth=False, location=location)


def _build_curved_arch(name, side, y_center, r_in, r_out, x_in, x_out, ang_start_deg, ang_end_deg,
                       mat_name, col, parent, n_seg=24):
    """Строит аккуратную объёмную дугу колёсной арки / белого крыла-расширителя."""
    bm = bmesh.new()
    ro_e, ri_e, ro_i, ri_i = [], [], [], []
    for k in range(n_seg + 1):
        ang = math.radians(ang_start_deg + (ang_end_deg - ang_start_deg) * (k / n_seg))
        ca, sa = math.cos(ang), math.sin(ang)
        cy_o, cz_o = y_center + r_out * ca, S.TIRE_RADIUS + r_out * sa
        cy_i, cz_i = y_center + r_in * ca, S.TIRE_RADIUS + r_in * sa
        ro_e.append(bm.verts.new((x_out, cy_o, cz_o)))
        ri_e.append(bm.verts.new((x_in,  cy_o, cz_o)))
        ro_i.append(bm.verts.new((x_out, cy_i, cz_i)))
        ri_i.append(bm.verts.new((x_in,  cy_i, cz_i)))
    for k in range(n_seg):
        bm.faces.new((ri_e[k], ro_e[k], ro_e[k + 1], ri_e[k + 1]))
        bm.faces.new((ro_i[k], ri_i[k], ri_i[k + 1], ro_i[k + 1]))
        bm.faces.new((ro_e[k], ro_i[k], ro_i[k + 1], ro_e[k + 1]))
        bm.faces.new((ri_i[k], ri_e[k], ri_e[k + 1], ri_i[k + 1]))
    bm.faces.new((ri_e[0], ri_i[0], ro_i[0], ro_e[0]))
    bm.faces.new((ro_e[-1], ro_i[-1], ri_i[-1], ri_e[-1]))
    return create_mesh_object(name, bm, mat_name=mat_name, col=col, parent=parent,
                              smooth=True, edge_split_deg=35.0)


def _build_front_bumper_steps_and_arches(col, root):
    """Чисто-белый 2-ярусный бампер Actros MP1, оптика, Frontblitzer, 3 ступеньки, белые арки и ступеньки расчёта."""
    dy = S.DY_FRONT  # +0.910

    # 1. Силовая рама бампера и крепление к лонжеронам
    make_box("FrontBumper_CoreFrame", size=(2.28, 0.24, 0.70),
             location=(0.0, 2.82 + dy, 0.78), bevel=0.012, mat_name="chassis_black", col=col, parent=root)
    for sgn, tag in ((-1, "L"), (1, "R")):
        make_box(f"FrontBumper_MountArm_{tag}", size=(0.12, 0.24, 0.24),
                 location=(sgn * S.FRAME_HALF_W_OUT, 2.74 + dy, 0.88),
                 mat_name="chassis_black", col=col, parent=root)

    # 2. Чисто-белый 2-ярусный бампер RAL 9010 (фирменный стиль немецкой пожарной службы!)
    make_box("FrontBumper_TopBar", size=(2.46, 0.16, 0.14),
             location=(0.0, 2.91 + dy, 1.095), bevel=0.022, bevel_segs=3,
             mat_name="paint_pure_white", col=col, parent=root)
    make_box("FrontBumper_MidBar", size=(2.46, 0.17, 0.16),
             location=(0.0, 2.905 + dy, 0.805), bevel=0.020, bevel_segs=3,
             mat_name="paint_pure_white", col=col, parent=root)
    make_box("FrontBumper_LowerSkirt", size=(2.42, 0.17, 0.14),
             location=(0.0, 2.90 + dy, 0.47), bevel=0.022, bevel_segs=3,
             mat_name="paint_pure_white", col=col, parent=root)

    for sgn, tag in ((-1, "L"), (1, "R")):
        make_box(f"FrontBumper_UpperPillar_{tag}", size=(0.14, 0.16, 0.19),
                 location=(sgn * 0.67, 2.905 + dy, 0.955), bevel=0.016,
                 mat_name="paint_pure_white", col=col, parent=root)
        make_box(f"FrontBumper_CornerPillar_{tag}", size=(0.14, 0.22, 0.76),
                 location=(sgn * 1.18, 2.86 + dy, 0.78), bevel=0.028, bevel_segs=3,
                 mat_name="paint_pure_white", col=col, parent=root)
        make_box(f"FrontBumper_LowerPillar_{tag}", size=(0.18, 0.16, 0.22),
                 location=(sgn * 0.63, 2.90 + dy, 0.635), bevel=0.016,
                 mat_name="paint_pure_white", col=col, parent=root)
        make_box(f"FrontBumper_StepRibU_{tag}", size=(1.18, 0.04, 0.024),
                 location=(0.0, 2.93 + dy, 0.92 + (0.05 if sgn > 0 else 0.0)),
                 mat_name="grille_graphite", col=col, parent=root)
        make_box(f"FrontBumper_StepRibL_{tag}", size=(1.08, 0.04, 0.022),
                 location=(0.0, 2.93 + dy, 0.58 + (0.04 if sgn > 0 else 0.0)),
                 mat_name="grille_graphite", col=col, parent=root)

        # Вспомогательные синие LED-стробоскопы в верхней центральной нише бампера (Frontblitzer Lower!)
        make_box(f"BumperBlueFlasher_Housing_{tag}", size=(0.155, 0.045, 0.068),
                 location=(sgn * 0.44, 2.94 + dy, 0.955), bevel=0.006,
                 mat_name="trim_black_matte", col=col, parent=root)
        make_box(f"BumperBlueFlasher_LED_{tag}", size=(0.132, 0.022, 0.046),
                 location=(sgn * 0.44, 2.962 + dy, 0.955), bevel=0.004,
                 mat_name="flasher_blue_led", col=col, parent=root)

        # Нижний ярус: галогеновая фара
        xc, zc = sgn * 0.91, 0.635
        make_box(f"Headlight_Housing_{tag}", size=(0.39, 0.14, 0.175),
                 location=(xc, 2.89 + dy, zc), bevel=0.010,
                 mat_name="headlight_dark_chrome", col=col, parent=root)
        for dx_r, rtag in ((-0.092, "In"), (0.092, "Out")):
            make_cylinder(f"Headlight_Reflector_{tag}_{rtag}", radius=0.072, depth=0.068,
                          segments=24, axis="Y", location=(xc + sgn * dx_r, 2.930 + dy, zc),
                          mat_name="mirror_chrome", col=col, parent=root)
            make_cylinder(f"Headlight_Bulb_{tag}_{rtag}", radius=0.020, depth=0.048,
                          segments=14, axis="Y", location=(xc + sgn * dx_r, 2.948 + dy, zc),
                          mat_name="glass_marker_white", col=col, parent=root)
        lens = make_box(f"Headlight_Lens_{tag}", size=(0.37, 0.016, 0.160),
                        location=(xc, 2.968 + dy, zc), bevel=0.004,
                        mat_name="glass_headlight", col=col, parent=root)
        assign_planar_uv(lens.data, axis="Y")

        # Верхний ярус: поворотник + габарит
        xu, zu = sgn * 0.94, 0.955
        make_box(f"UpperLamp_Housing_{tag}", size=(0.38, 0.11, 0.132),
                 location=(xu, 2.91 + dy, zu), bevel=0.008,
                 mat_name="trim_black_matte", col=col, parent=root)
        t_lens = make_box(f"UpperTurn_AmberLens_{tag}", size=(0.18, 0.022, 0.114),
                          location=(xu + sgn * 0.09, 2.972 + dy, zu), bevel=0.004,
                          mat_name="glass_turn_amber", col=col, parent=root)
        assign_planar_uv(t_lens.data, axis="Y")
        p_lens = make_box(f"UpperPos_ClearLens_{tag}", size=(0.17, 0.022, 0.114),
                          location=(xu - sgn * 0.09, 2.972 + dy, zu), bevel=0.004,
                          mat_name="glass_marker_white", col=col, parent=root)
        assign_planar_uv(p_lens.data, axis="Y")

        # Боковой оранжевый повторитель на углу бампера
        make_box(f"SideRepeater_Amber_{tag}", size=(0.024, 0.105, 0.048),
                 location=(sgn * 1.242, 2.58 + dy, 0.85), bevel=0.005,
                 mat_name="glass_turn_amber", col=col, parent=root)

        # Боковина бампера + ниша 3 ступенек входа перед передним колесом
        make_box(f"FrontBumper_SideWrap_{tag}", size=(0.12, 0.36, 0.74),
                 location=(sgn * 1.18, 2.66 + dy, 0.78), bevel=0.020,
                 mat_name="paint_pure_white", col=col, parent=root)
        make_box(f"EntryStep_WellBack_{tag}", size=(0.26, 0.10, 0.72),
                 location=(sgn * 1.09, 2.13 + dy, 0.79), bevel=0.015,
                 mat_name="paint_pure_white", col=col, parent=root)
        make_box(f"EntryStep_WellInner_{tag}", size=(0.05, 0.56, 0.74),
                 location=(sgn * 0.96, 2.40 + dy, 0.79),
                 mat_name="chassis_black", col=col, parent=root)
        make_box(f"EntryStep_FrameTie_{tag}", size=(0.58, 0.14, 0.14),
                 location=(sgn * 0.68, 2.38 + dy, 0.82),
                 mat_name="chassis_black", col=col, parent=root)

        # 3 противоскользящие ступеньки переднего входа
        for st_i, z_st in enumerate((0.46, 0.76, 1.06)):
            make_box(f"EntryStep_Base_{tag}_{st_i+1}", size=(0.26, 0.42, 0.036),
                     location=(sgn * 1.09, 2.36 + dy, z_st), bevel=0.005,
                     mat_name="paint_pure_white" if st_i == 0 else "trim_black_matte", col=col, parent=root)
            st_p = make_box(f"EntryStep_Plate_{tag}_{st_i+1}", size=(0.23, 0.38, 0.016),
                            location=(sgn * 1.10, 2.36 + dy, z_st + 0.020), bevel=0.002,
                            mat_name="aluminum_treadplate", col=col, parent=root)
            assign_planar_uv(st_p.data, axis="Z")

        # ПЕРЕДНЯЯ КОЛЁСНАЯ АРКА (чёрный подкрылок + КРИСТАЛЬНО-БЕЛАЯ НАРУЖНАЯ ДУГА КРЫЛА!)
        _build_curved_arch(
            f"FrontWheelArch_Liner_{tag}", sgn, S.Y_FRONT_AXLE,
            r_in=0.614, r_out=0.630, x_in=sgn * 0.78, x_out=sgn * 1.225,
            ang_start_deg=-10.0, ang_end_deg=194.0, mat_name="mudguard_plastic", col=col, parent=root
        )
        _build_curved_arch(
            f"FrontWheelArch_WhiteFlare_{tag}", sgn, S.Y_FRONT_AXLE,
            r_in=0.625, r_out=0.662, x_in=sgn * 1.155, x_out=sgn * 1.248,
            ang_start_deg=-6.0, ang_end_deg=186.0, mat_name="paint_pure_white", col=col, parent=root
        )
        # Задняя стенка передней арки и брызговик
        make_box(f"FrontArch_RearWall_{tag}", size=(0.45, 0.14, 0.70),
                 location=(sgn * 1.02, 1.81, 0.80), bevel=0.018,
                 mat_name="paint_pure_white", col=col, parent=root)
        make_box(f"FrontArch_FrameTie_{tag}", size=(0.56, 0.14, 0.16),
                 location=(sgn * 0.66, 1.81, 0.84), mat_name="chassis_black", col=col, parent=root)
        make_box(f"FrontArch_Mudflap_{tag}", size=(0.42, 0.020, 0.34),
                 location=(sgn * 1.03, 1.79, 0.32), bevel=0.003,
                 mat_name="rubber_black", col=col, parent=root)

        # НИША 2 СТУПЕНЕК ВХОДА В КАБИНУ РАСЧЁТА (Door_RL / Door_RR, Y = 0.86..1.74!)
        make_box(f"CrewStep_BackWall_{tag}", size=(0.34, 0.08, 0.74),
                 location=(sgn * 1.05, 0.84, 0.84), bevel=0.012,
                 mat_name="paint_pure_white", col=col, parent=root)
        make_box(f"CrewStep_InnerWall_{tag}", size=(0.06, 0.96, 0.74),
                 location=(sgn * 0.88, 1.32, 0.84), mat_name="chassis_black", col=col, parent=root)
        make_box(f"CrewStep_FrameTie_{tag}", size=(0.50, 0.14, 0.14),
                 location=(sgn * 0.64, 1.32, 0.84), mat_name="chassis_black", col=col, parent=root)
        # Белый нижний порог-юбка под дверью расчёта
        make_box(f"CrewStep_LowerSkirt_{tag}", size=(0.09, 0.96, 0.11),
                 location=(sgn * 1.19, 1.32, 0.51), bevel=0.012,
                 mat_name="paint_pure_white", col=col, parent=root)
        for cs_i, (cz, cx_off) in enumerate(((0.56, 1.08), (0.94, 1.05))):
            make_box(f"CrewStep_Base_{tag}_{cs_i+1}", size=(0.28, 0.84, 0.038),
                     location=(sgn * cx_off, 1.32, cz), bevel=0.005,
                     mat_name="trim_black_matte", col=col, parent=root)
            csp = make_box(f"CrewStep_Plate_{tag}_{cs_i+1}", size=(0.25, 0.80, 0.016),
                           location=(sgn * (cx_off + 0.01), 1.32, cz + 0.020), bevel=0.002,
                           mat_name="aluminum_treadplate", col=col, parent=root)
            assign_planar_uv(csp.data, axis="Z")
        # Белая переходная полоса между ступенькой расчёта и кузовом (Y = 0.58..0.86)
        make_box(f"CrewRear_LowerWhitePanel_{tag}", size=(0.12, 0.30, 0.72),
                 location=(sgn * 1.18, 0.72, 0.84), bevel=0.016,
                 mat_name="paint_pure_white", col=col, parent=root)

    # Передний немецкий госномер пожарной службы S FW 112
    p_loc = (0.0, 2.992 + dy, 0.795)
    make_box("PlateFrame_Front", size=(0.545, 0.020, 0.136),
             location=(p_loc[0], p_loc[1] - 0.010, p_loc[2] - 0.008), bevel=0.003,
             mat_name="trim_black_matte", col=col, parent=root)
    plate = make_box("LicensePlate_Front_SFW112", size=(0.520, 0.010, 0.110),
                     location=p_loc, bevel=0.001, mat_name="license_plate", col=col, parent=root)
    assign_planar_uv(plate.data, axis="Y", flip_x=True)
    strip = make_box("PlateHolderStrip_Front", size=(0.520, 0.010, 0.022),
                     location=(p_loc[0], p_loc[1] + 0.002, p_loc[2] - 0.064),
                     mat_name="plate_holder_fw", col=col, parent=root)
    assign_planar_uv(strip.data, axis="Y", flip_x=True)


def _build_cab_and_crew_shell(col, root):
    """Строит удлинённую пожарно-красную кабину расчёта (Gruppenkabine) + решётку + дефлекторы."""
    dy = S.DY_FRONT  # +0.910

    # 1. Пол всей кабины и отсека расчёта (Y = 0.64..3.74) + прочные опоры на лонжероны рамы!
    make_box("Cab_MainFloor", size=(2.36, 3.10, 0.08),
             location=(0.0, 2.19, S.Z_CAB_FLOOR - 0.02), bevel=0.010,
             mat_name="chassis_black", col=col, parent=root)
    make_box("Cab_EngineTunnel", size=(0.80, 1.38, 0.18),
             location=(0.0, 2.92, S.Z_CAB_FLOOR + 0.09), bevel=0.025,
             mat_name="carpet_rubber_floor", col=col, parent=root)
    for sgn, tag in ((-1, "L"), (1, "R")):
        for my, mtag in ((3.62, "F"), (2.15, "M"), (0.72, "R")):
            make_box(f"Cab_FrameMount_{tag}_{mtag}", size=(0.14, 0.18, 0.42),
                     location=(sgn * S.FRAME_HALF_W_OUT, my, 1.20), bevel=0.008,
                     mat_name="chassis_black", col=col, parent=root)

    # 2. Передняя силовая стенка кабины + красная носовая панель под лобовым окном
    make_box("Cab_FrontBulkhead", size=(2.18, 0.08, 0.86),
             location=(0.0, 2.82 + dy, 1.62), bevel=0.010,
             mat_name="chassis_black", col=col, parent=root)
    make_box("Cab_CowlPanel", size=(2.38, 0.18, 0.12),
             location=(0.0, 2.82 + dy, 2.02), bevel=0.020,
             mat_name="paint_fire_red", col=col, parent=root)
    make_box("Cab_FrontNoseUpper", size=(1.78, 0.09, 0.29),
             location=(0.0, 2.885 + dy, 1.885), bevel=0.020, bevel_segs=3,
             mat_name="paint_fire_red", col=col, parent=root)
    # Белая надпись "FEUERWEHR 112" на переднем носу кабины!
    dec_f = make_box("Decal_FrontNose_FEUERWEHR112", size=(1.54, 0.008, 0.25),
                     location=(0.0, 2.931 + dy, 1.890),
                     mat_name="decal_front_fw", col=col, parent=root)
    assign_planar_uv(dec_f.data, axis="Y", flip_x=True)

    # 3. Трапециевидная чёрная 5-ламельная решётка Actros MP1 + 3D-звезда + Frontblitzer + шильдики!
    bm = bmesh.new()
    y_back, y_front = 2.845 + dy, 2.895 + dy
    z_top, z_bot = S.Z_GRILLE_TOP, S.Z_GRILLE_BOT
    w_top, w_bot = 0.885, 0.720
    pts_b = [(-w_bot, y_back, z_bot), (w_bot, y_back, z_bot), (w_top, y_back, z_top), (-w_top, y_back, z_top)]
    pts_f = [(-w_bot, y_front, z_bot), (w_bot, y_front, z_bot), (w_top, y_front, z_top), (-w_top, y_front, z_top)]
    vb = [bm.verts.new(p) for p in pts_b]
    vf = [bm.verts.new(p) for p in pts_f]
    for i in range(4):
        i2 = (i + 1) % 4
        bm.faces.new((vb[i], vb[i2], vf[i2], vf[i]))
    bm.faces.new(vf)
    bm.faces.new(list(reversed(vb)))
    create_mesh_object("ActrosGrille_TrapezoidBase", bm, mat_name="chassis_black",
                       col=col, parent=root, smooth=True, edge_split_deg=32.0)

    for i in range(5):
        frac = (i + 0.5) / 5.0
        z_slat = z_bot + (z_top - z_bot) * frac
        w_slat = 2.0 * (w_bot + (w_top - w_bot) * frac)
        make_box(f"ActrosGrille_Slat_{i+1}", size=(w_slat, 0.055, 0.068),
                 location=(0.0, 2.912 + dy, z_slat), bevel=0.009, bevel_segs=2,
                 mat_name="grille_graphite", col=col, parent=root)
    for sgn, tag in ((-1, "L"), (1, "R")):
        make_box(f"ActrosGrille_VertRib_{tag}", size=(0.042, 0.052, 0.50),
                 location=(sgn * 0.36, 2.906 + dy, 1.475), bevel=0.006,
                 mat_name="grille_graphite", col=col, parent=root)
        # ОСНОВНЫЕ СИНИЕ LED-СТРОБОСКОПЫ В РЕШЁТКЕ РАДИАТОРА (Frontblitzer!)
        make_box(f"GrilleBlueFlasher_Housing_{tag}", size=(0.185, 0.050, 0.088),
                 location=(sgn * 0.56, 2.922 + dy, 1.475), bevel=0.008,
                 mat_name="trim_black_matte", col=col, parent=root)
        make_box(f"GrilleBlueFlasher_LED_{tag}", size=(0.158, 0.024, 0.062),
                 location=(sgn * 0.56, 2.944 + dy, 1.475), bevel=0.005,
                 mat_name="flasher_blue_led", col=col, parent=root)

    _make_mercedes_3d_star("Actros_MercedesStar", radius=0.155,
                           location=(0.0, 2.944 + dy, 1.475), col=col, parent=root)

    rot_front = (math.radians(90.0), 0.0, math.radians(180.0))
    make_3d_text("Badge_Grille_HLF", "HLF 20/16", size=0.070, extrude=0.010,
                 location=( 0.56, 2.946 + dy, 1.675), rotation=rot_front,
                 mat_name="chrome", col=col, parent=root)
    make_3d_text("Badge_Grille_112", "112", size=0.078, extrude=0.010,
                 location=(-0.58, 2.946 + dy, 1.675), rotation=rot_front,
                 mat_name="chrome", col=col, parent=root)

    # 4. Фирменные 3-ступенчатые угловые дефлекторы-жабры (RAL 3000!) + стойки А, В, С, D и боковина расчёта
    for sgn, tag in ((-1, "L"), (1, "R")):
        make_box(f"Cab_CornerDeflector_Back_{tag}", size=(0.30, 0.26, 0.54),
                 location=(sgn * 1.04, 2.75 + dy, 1.475), bevel=0.024,
                 mat_name="grille_graphite", col=col, parent=root)
        for r_i, (rz, rw_x) in enumerate(((1.30, 0.36), (1.475, 0.33), (1.65, 0.30))):
            make_box(f"Cab_WindDeflector_F_{tag}_{r_i+1}", size=(rw_x, 0.10, 0.098),
                     location=(sgn * (1.225 - rw_x * 0.5), 2.885 + dy, rz),
                     bevel=0.016, bevel_segs=3, mat_name="paint_fire_red", col=col, parent=root)
            make_box(f"Cab_WindDeflector_S_{tag}_{r_i+1}", size=(0.10, 0.36, 0.098),
                     location=(sgn * 1.18, 2.73 + dy, rz),
                     bevel=0.016, bevel_segs=3, mat_name="paint_fire_red", col=col, parent=root)
        # Белая декоративная полоса-вставка на среднем уровне угла кабины (стыкуется с белой полосой дверей!)
        make_box(f"Cab_UpperCornerBlock_{tag}", size=(0.34, 0.36, 0.30),
                 location=(sgn * 1.055, 2.74 + dy, 1.89),
                 bevel=0.026, bevel_segs=3, mat_name="paint_fire_red", col=col, parent=root)
        make_box(f"Cab_CornerWhiteAccent_{tag}", size=(0.026, 0.34, 0.135),
                 location=(sgn * 1.222, 2.74 + dy, 1.72), bevel=0.004,
                 mat_name="reflective_white_stripe", col=col, parent=root)

        # Передняя стойка А
        a_pts = [
            (sgn * 1.19, 2.81 + dy, 2.02),
            (sgn * 1.17, 2.74 + dy, 2.42),
            (sgn * 1.14, 2.65 + dy, 2.84),
        ]
        make_tube_along_points(f"Cab_APillar_{tag}", a_pts, radius=0.066, segments=12, samples=10,
                               mat_name="paint_fire_red", col=col, parent=root)
        # Пороги переднего и заднего дверных проёмов
        make_box(f"Cab_DoorSill_F_{tag}", size=(0.14, 1.16, 0.14),
                 location=(sgn * 1.14, 2.89, 1.38), bevel=0.012,
                 mat_name="paint_fire_red_inner", col=col, parent=root)
        make_box(f"Cab_DoorSill_R_{tag}", size=(0.14, 1.02, 0.14),
                 location=(sgn * 1.14, 1.33, 1.38), bevel=0.012,
                 mat_name="paint_fire_red_inner", col=col, parent=root)

        # === МЕЖДВЕРНАЯ СЕКЦИЯ (Y = 1.82..2.34) С МАЛЫМ ФИКСИРОВАННЫМ ОКНОМ РАСЧЁТА ===
        make_box(f"Cab_MidPanel_Lower_{tag}", size=(0.095, 0.54, 0.88),
                 location=(sgn * 1.18, 2.08, 1.62), bevel=0.016,
                 mat_name="paint_fire_red", col=col, parent=root)
        # Непрерывная чисто-белая боковая полоса на междверной секции!
        make_box(f"Cab_MidPanel_WhiteStripe_{tag}", size=(0.022, 0.53, 0.135),
                 location=(sgn * 1.224, 2.08, 1.72), bevel=0.004,
                 mat_name="reflective_white_stripe", col=col, parent=root)
        # Стойка B (сразу за передней дверью) и стойка C (перед задней дверью)
        make_box(f"Cab_BPillar_{tag}", size=(0.10, 0.12, 0.90),
                 location=(sgn * 1.165, 2.30, 2.48), bevel=0.016,
                 mat_name="paint_fire_red", col=col, parent=root)
        make_box(f"Cab_CPillar_{tag}", size=(0.10, 0.12, 0.90),
                 location=(sgn * 1.165, 1.86, 2.48), bevel=0.016,
                 mat_name="paint_fire_red", col=col, parent=root)
        # Резиновый уплотнитель малого бокового окошка расчёта (БЕЗ СТЕКЛА!)
        for sname, p0, p1 in [
            ("Bot", (sgn * 1.185, 2.24, 2.06), (sgn * 1.185, 1.92, 2.06)),
            ("Top", (sgn * 1.165, 2.24, 2.77), (sgn * 1.165, 1.92, 2.77)),
            ("F",   (sgn * 1.185, 2.24, 2.06), (sgn * 1.165, 2.24, 2.77)),
            ("R",   (sgn * 1.185, 1.92, 2.06), (sgn * 1.165, 1.92, 2.77)),
        ]:
            make_tube_along_points(f"Cab_MidWinSeal_{tag}_{sname}", [p0, p1], radius=0.014,
                                   segments=8, samples=4, mat_name="rubber_black", col=col, parent=root)

        # Задняя стойка D кабины расчёта (Y = 0.62..0.85) + белая полоса
        make_box(f"Cab_DPillar_{tag}", size=(0.11, 0.24, 1.76),
                 location=(sgn * 1.175, 0.74, 2.06), bevel=0.020,
                 mat_name="paint_fire_red", col=col, parent=root)
        make_box(f"Cab_DPillar_WhiteStripe_{tag}", size=(0.022, 0.22, 0.135),
                 location=(sgn * 1.224, 0.74, 1.72), bevel=0.004,
                 mat_name="reflective_white_stripe", col=col, parent=root)

        # Верхняя боковая крышная балка кабины расчёта (Y = 0.62..3.54, Z = 2.78..2.98)
        make_box(f"Cab_RoofSideHeader_{tag}", size=(0.14, 2.94, 0.20),
                 location=(sgn * 1.145, 2.08, 2.88), bevel=0.024,
                 mat_name="paint_fire_red", col=col, parent=root)

        # Внешние вертикальные поручни подъёма у дверей расчёта и передних дверей
        make_tube_along_points(
            f"Cab_OuterGrab_Crew_{tag}",
            [(sgn * 1.21, 0.76, 1.32), (sgn * 1.26, 0.76, 1.36),
             (sgn * 1.26, 0.76, 2.04), (sgn * 1.21, 0.76, 2.08)],
            radius=0.014, segments=8, samples=12, mat_name="trim_black_matte", col=col, parent=root
        )

    # 5. Задняя стенка кабины расчёта (Y = 0.64) + резиновый компенсатор к пожарной надстройке (Y = 0.58..0.64!)
    make_box("Cab_RearWall_Main", size=(2.36, 0.08, 1.78),
             location=(0.0, 0.64, 2.08), bevel=0.014,
             mat_name="paint_fire_red", col=col, parent=root)
    make_box("Cab_To_Body_RubberSeal", size=(2.36, 0.10, 1.82),
             location=(0.0, 0.60, 2.09), bevel=0.010,
             mat_name="rubber_black", col=col, parent=root)

    # 6. Крыша кабины расчёта (Z = 2.80..2.98) + лобовой козырёк и уплотнитель панорамного окна (БЕЗ СТЕКЛА!)
    make_box("Cab_FrontHeader", size=(2.34, 0.24, 0.20),
             location=(0.0, 2.58 + dy, 2.88), bevel=0.035, bevel_segs=3,
             mat_name="paint_fire_red", col=col, parent=root)
    make_box("Cab_RoofMain", size=(2.36, 2.94, 0.14),
             location=(0.0, 2.08, 2.91), bevel=0.036, bevel_segs=3,
             mat_name="paint_fire_red", col=col, parent=root)

    # Резиновый уплотнитель лобового окна
    make_box("Cab_Windshield_Seal_Bot", size=(2.28, 0.042, 0.034),
             location=(0.0, 2.835 + dy, 2.055), bevel=0.008, mat_name="rubber_black", col=col, parent=root)
    make_box("Cab_Windshield_Seal_Top", size=(2.20, 0.042, 0.034),
             location=(0.0, 2.665 + dy, 2.795), bevel=0.008, mat_name="rubber_black", col=col, parent=root)
    for sgn, stag in ((-1, "L"), (1, "R")):
        make_tube_along_points(
            f"Cab_Windshield_Seal_{stag}",
            [(sgn * 1.13, 2.83 + dy, 2.055), (sgn * 1.09, 2.66 + dy, 2.795)],
            radius=0.020, segments=10, samples=8, mat_name="rubber_black", col=col, parent=root
        )

    # Аэродинамический солнцезащитный козырёк над лобовым + 2 белых маркера + 2 дворника + поручни мойки
    make_box("Cab_SunVisor_Main", size=(2.26, 0.24, 0.19),
             location=(0.0, 2.75 + dy, 2.86), rotation=(math.radians(-22.0), 0.0, 0.0),
             bevel=0.020, bevel_segs=3, mat_name="sunvisor_tinted", col=col, parent=root)
    for sx in (-0.88, 0.0, 0.88):
        make_box(f"Cab_SunVisor_Strut_{sx:+.2f}", size=(0.045, 0.16, 0.11),
                 location=(sx, 2.68 + dy, 2.89), mat_name="trim_black_matte", col=col, parent=root)
    for sgn, tag in ((-1, "L"), (1, "R")):
        make_box(f"RoofMarker_Base_{tag}", size=(0.095, 0.055, 0.042),
                 location=(sgn * 0.96, 2.65 + dy, 2.95), bevel=0.008,
                 mat_name="trim_black_matte", col=col, parent=root)
        make_box(f"RoofMarker_Lens_{tag}", size=(0.082, 0.020, 0.030),
                 location=(sgn * 0.96, 2.682 + dy, 2.95), bevel=0.004,
                 mat_name="glass_marker_white", col=col, parent=root)
    for idx, wx in enumerate((-0.44, 0.34)):
        make_tube_along_points(
            f"FrontWashHandle_{idx+1}",
            [(wx - 0.18, 2.86 + dy, 1.99), (wx - 0.18, 2.93 + dy, 1.99),
             (wx + 0.18, 2.93 + dy, 1.99), (wx + 0.18, 2.86 + dy, 1.99)],
            radius=0.014, segments=10, samples=14, mat_name="trim_black_matte", col=col, parent=root
        )
        make_cylinder(f"Wiper_Pivot_{idx+1}", radius=0.018, depth=0.06, axis="Y",
                      location=(wx - 0.24, 2.87 + dy, 2.055), mat_name="trim_black_matte", col=col, parent=root)
        make_tube_along_points(
            f"Wiper_Arm_{idx+1}",
            [(wx - 0.24, 2.89 + dy, 2.055), (wx + 0.04, 2.86 + dy, 2.13)],
            radius=0.010, segments=8, samples=6, mat_name="trim_black_matte", col=col, parent=root
        )
        make_box(f"Wiper_Blade_{idx+1}", size=(0.68, 0.022, 0.026),
                 location=(wx + 0.08, 2.85 + dy, 2.135), rotation=(0.0, math.radians(3.0), 0.0),
                 bevel=0.004, mat_name="rubber_black", col=col, parent=root)

    # Переднее рамповое зеркало над правым углом лобового стекла
    make_tube_along_points(
        "FrontRampMirror_Arm",
        [(0.92, 2.66 + dy, 2.88), (1.06, 2.94 + dy, 2.86), (1.02, 2.98 + dy, 2.75)],
        radius=0.012, segments=8, samples=10, mat_name="trim_black_matte", col=col, parent=root
    )
    make_box("FrontRampMirror_Housing", size=(0.24, 0.14, 0.075),
             location=(0.98, 2.98 + dy, 2.72),
             rotation=(math.radians(-42.0), 0.0, math.radians(-18.0)), bevel=0.016,
             mat_name="trim_black_matte", col=col, parent=root)


def _build_door_card(side, y0, y1, O, door_piv, tag, col):
    """Строит внутреннюю дверную карту, жёстко закреплённую на двери (FL, FR, RL, RR)."""
    ym = 0.5 * (y0 + y1)
    dlen = (y1 - y0) - 0.08
    xin = side * 1.148

    make_box(f"DoorCard_{tag}_MainPanel", size=(0.048, dlen, 0.74),
             location=_loc((xin, ym, 1.62), O), bevel=0.014,
             mat_name="interior_grey_plastic", col=col, parent=door_piv)
    make_box(f"DoorCard_{tag}_UpperBolster", size=(0.062, dlen - 0.02, 0.10),
             location=_loc((xin - side * 0.008, ym, 1.98), O), bevel=0.014,
             mat_name="interior_dash_dark", col=col, parent=door_piv)
    make_box(f"DoorCard_{tag}_FabricInsert", size=(0.018, dlen * 0.78, 0.22),
             location=_loc((xin - side * 0.022, ym, 1.78), O), bevel=0.008,
             mat_name="seat_center_fabric", col=col, parent=door_piv)
    make_box(f"DoorCard_{tag}_Armrest", size=(0.090, dlen * 0.52, 0.070),
             location=_loc((xin - side * 0.044, ym - 0.06, 1.66), O), bevel=0.014,
             mat_name="interior_dash_dark", col=col, parent=door_piv)
    # Внутренний поручень закрывания и хромированная ручка замка
    make_tube_along_points(
        f"DoorCard_{tag}_GrabHandle",
        [_loc((xin - side * 0.02, ym + dlen * 0.18, 1.66), O),
         _loc((xin - side * 0.08, ym + dlen * 0.22, 1.72), O),
         _loc((xin - side * 0.08, ym + dlen * 0.32, 1.88), O),
         _loc((xin - side * 0.02, ym + dlen * 0.34, 1.92), O)],
        radius=0.018, segments=10, samples=12, mat_name="interior_dash_dark", col=col, parent=door_piv
    )
    make_box(f"DoorCard_{tag}_InnerLatchCup", size=(0.032, 0.12, 0.070),
             location=_loc((xin - side * 0.020, ym + dlen * 0.24, 1.84), O), bevel=0.006,
             mat_name="trim_black_matte", col=col, parent=door_piv)
    make_box(f"DoorCard_{tag}_InnerLatchLever", size=(0.018, 0.080, 0.026),
             location=_loc((xin - side * 0.034, ym + dlen * 0.23, 1.84), O), bevel=0.004,
             mat_name="chrome", col=col, parent=door_piv)
    make_box(f"DoorCard_{tag}_MapPocket", size=(0.075, dlen * 0.56, 0.18),
             location=_loc((xin - side * 0.038, ym - 0.08, 1.40), O), bevel=0.012,
             mat_name="interior_dash_dark", col=col, parent=door_piv)
    make_box(f"DoorCard_{tag}_WarningLamp", size=(0.028, 0.026, 0.072),
             location=_loc((side * 1.165, y0 + 0.025, 1.42), O), bevel=0.004,
             mat_name="door_warning_red", col=col, parent=door_piv)


def _build_front_cab_door(side, col, door_piv):
    """Передняя распашная дверь (Door_FL / Door_FR) + зеркала грузовика + FEUERWEHR 112 + карта."""
    tag = "FL" if side < 0 else "FR"
    O = S.PIVOT_DOOR_FL if side < 0 else S.PIVOT_DOOR_FR
    y0, y1 = S.Y_DOOR_F_REAR + 0.01, S.Y_DOOR_F_FRONT - 0.01  # 2.34 .. 3.44
    ym = 0.5 * (y0 + y1)                                       # 2.89

    # 1. Основная пожарно-красная панель двери (нижний край Z=1.202 — идеально выше белой арки Z=1.197!)
    make_box(f"Door_{tag}_MainLower", size=(0.085, 1.09, 0.816),
             location=_loc((side * 1.195, ym, 1.610), O), bevel=0.018, bevel_segs=3,
             mat_name="paint_fire_red", col=col, parent=door_piv)
    make_box(f"Door_{tag}_RearSillStep", size=(0.080, 0.56, 0.14),
             location=_loc((side * 1.193, ym - 0.26, 2.06), O), bevel=0.014,
             mat_name="paint_fire_red", col=col, parent=door_piv)

    # 2. Рамка бокового окна двери (БЕЗ СТЕКЛА!)
    f_pts = [_loc((side * 1.19, y1 - 0.03, 1.98), O), _loc((side * 1.17, y1 - 0.06, 2.38), O), _loc((side * 1.14, y1 - 0.09, 2.78), O)]
    r_pts = [_loc((side * 1.19, y0 + 0.03, 2.10), O), _loc((side * 1.17, y0 + 0.03, 2.44), O), _loc((side * 1.14, y0 + 0.03, 2.78), O)]
    make_tube_along_points(f"Door_{tag}_WinFrame_F", f_pts, radius=0.032, segments=10, samples=8,
                           mat_name="paint_fire_red", col=col, parent=door_piv)
    make_tube_along_points(f"Door_{tag}_WinFrame_R", r_pts, radius=0.032, segments=10, samples=8,
                           mat_name="paint_fire_red", col=col, parent=door_piv)
    make_box(f"Door_{tag}_WinFrame_Top", size=(0.062, 1.02, 0.066),
             location=_loc((side * 1.145, ym - 0.02, 2.78), O), bevel=0.012,
             mat_name="paint_fire_red", col=col, parent=door_piv)
    seal_segs = [
        ("BotF", (side * 1.19, y1 - 0.05, 2.02), (side * 1.19, ym,        2.02)),
        ("Step", (side * 1.19, ym,        2.02), (side * 1.19, ym - 0.04, 2.13)),
        ("BotR", (side * 1.19, ym - 0.04, 2.13), (side * 1.19, y0 + 0.05, 2.13)),
        ("Rear", (side * 1.19, y0 + 0.05, 2.13), (side * 1.15, y0 + 0.05, 2.75)),
        ("Top",  (side * 1.15, y0 + 0.05, 2.75), (side * 1.15, y1 - 0.10, 2.75)),
        ("Frnt", (side * 1.15, y1 - 0.10, 2.75), (side * 1.19, y1 - 0.05, 2.02)),
    ]
    for sname, p0, p1 in seal_segs:
        make_tube_along_points(f"Door_{tag}_WinSeal_{sname}", [_loc(p0, O), _loc(p1, O)],
                               radius=0.014, segments=8, samples=4,
                               mat_name="rubber_black", col=col, parent=door_piv)

    # 3. Чисто-белая горизонтальная полоса (Bauchbinde) + ручка двери + деколь FEUERWEHR 112!
    make_box(f"Door_{tag}_WhiteStripe", size=(0.022, 1.07, 0.135),
             location=_loc((side * 1.236, ym, 1.72), O), bevel=0.004,
             mat_name="reflective_white_stripe", col=col, parent=door_piv)
    make_box(f"Door_{tag}_HandleRecess", size=(0.028, 0.18, 0.10),
             location=_loc((side * 1.238, y0 + 0.16, 1.72), O), bevel=0.008,
             mat_name="trim_black_matte", col=col, parent=door_piv)
    make_box(f"Door_{tag}_HandlePull", size=(0.022, 0.13, 0.042),
             location=_loc((side * 1.246, y0 + 0.16, 1.72), O), bevel=0.006,
             mat_name="gloss_black", col=col, parent=door_piv)

    # Крупная деколь "FEUERWEHR / 112 / HLF 20/16" на нижней красной части двери!
    dec = make_box(f"Decal_Door_{tag}_FEUERWEHR112", size=(0.008, 0.94, 0.40),
                   location=_loc((side * 1.238, ym, 1.43), O),
                   mat_name="decal_door_front", col=col, parent=door_piv)
    assign_planar_uv(dec.data, axis="X", flip_x=(side < 0))

    # Петли крепления к стойке А
    for z_h, htag in ((1.42, "Bot"), (1.92, "Top")):
        make_box(f"Door_{tag}_Hinge_{htag}", size=(0.08, 0.09, 0.055),
                 location=_loc((side * 1.18, y1, z_h), O),
                 mat_name="chassis_black", col=col, parent=door_piv)

    # 4. Двухсекционные вынесенные зеркала грузовика Actros + бордюрное зеркало справа!
    mtag = "L" if side < 0 else "R"
    arm_pts = [
        _loc((side * 1.16, y1 - 0.10, 2.75), O),
        _loc((side * 1.40, y1 - 0.01, 2.71), O),
        _loc((side * 1.44, y1 + 0.02, 2.40), O),
        _loc((side * 1.42, y1 + 0.01, 2.12), O),
        _loc((side * 1.21, y1 - 0.08, 2.04), O),
    ]
    make_tube_along_points(f"TruckMirror_Arm_{mtag}", arm_pts, radius=0.016, segments=10, samples=18,
                           mat_name="trim_black_matte", col=col, parent=door_piv)
    make_box(f"TruckMirror_TopBracket_{mtag}", size=(0.06, 0.09, 0.07),
             location=_loc((side * 1.16, y1 - 0.10, 2.75), O), bevel=0.008,
             mat_name="trim_black_matte", col=col, parent=door_piv)
    make_box(f"TruckMirror_BotBracket_{mtag}", size=(0.07, 0.09, 0.09),
             location=_loc((side * 1.20, y1 - 0.08, 2.04), O), bevel=0.008,
             mat_name="trim_black_matte", col=col, parent=door_piv)
    make_box(f"TruckMirror_MainHousing_{mtag}", size=(0.205, 0.082, 0.38),
             location=_loc((side * 1.43, y1 + 0.03, 2.51), O), bevel=0.018, bevel_segs=3,
             mat_name="trim_black_matte", col=col, parent=door_piv)
    make_box(f"TruckMirror_MainGlass_{mtag}", size=(0.175, 0.012, 0.345),
             location=_loc((side * 1.43, y1 - 0.013, 2.51), O), bevel=0.002,
             mat_name="mirror_chrome", col=col, parent=door_piv)
    make_box(f"TruckMirror_WideHousing_{mtag}", size=(0.200, 0.078, 0.20),
             location=_loc((side * 1.425, y1 + 0.02, 2.20), O), bevel=0.016, bevel_segs=3,
             mat_name="trim_black_matte", col=col, parent=door_piv)
    make_box(f"TruckMirror_WideGlass_{mtag}", size=(0.170, 0.012, 0.168),
             location=_loc((side * 1.425, y1 - 0.021, 2.20), O), bevel=0.002,
             mat_name="mirror_chrome", col=col, parent=door_piv)
    if side > 0:
        make_tube_along_points(
            "KerbMirror_Arm_R",
            [_loc((1.15, ym + 0.14, 2.78), O), _loc((1.34, ym + 0.18, 2.83), O), _loc((1.38, ym + 0.20, 2.75), O)],
            radius=0.012, segments=8, samples=10, mat_name="trim_black_matte", col=col, parent=door_piv
        )
        make_box("KerbMirror_Housing_R", size=(0.16, 0.24, 0.075),
                 location=_loc((1.38, ym + 0.20, 2.72), O), rotation=(0.0, math.radians(38.0), 0.0),
                 bevel=0.016, mat_name="trim_black_matte", col=col, parent=door_piv)
        make_box("KerbMirror_Glass_R", size=(0.135, 0.21, 0.010),
                 location=_loc((1.36, ym + 0.20, 2.685), O), rotation=(0.0, math.radians(38.0), 0.0),
                 mat_name="mirror_chrome", col=col, parent=door_piv)

    # 5. Внутренняя дверная карта
    _build_door_card(side, y0, y1, O, door_piv, tag, col)


def _build_crew_cab_door(side, col, door_piv):
    """Задняя распашная дверь кабины боевого расчёта (Door_RL / Door_RR) с окном, белой полосой и картой."""
    tag = "RL" if side < 0 else "RR"
    O = S.PIVOT_DOOR_RL if side < 0 else S.PIVOT_DOOR_RR
    y0, y1 = S.Y_DOOR_R_REAR + 0.01, S.Y_DOOR_R_FRONT - 0.01  # 0.85 .. 1.81
    ym = 0.5 * (y0 + y1)                                       # 1.33

    # 1. Основная пожарно-красная панель двери расчёта (опускается ниже к ступеньке!)
    make_box(f"Door_{tag}_MainLower", size=(0.085, 0.95, 0.94),
             location=_loc((side * 1.195, ym, 1.59), O), bevel=0.018, bevel_segs=3,
             mat_name="paint_fire_red", col=col, parent=door_piv)

    # 2. Прямоугольная рамка окна двери расчёта (БЕЗ СТЕКЛА!)
    make_tube_along_points(f"Door_{tag}_WinFrame_F",
                           [_loc((side * 1.19, y1 - 0.03, 2.04), O), _loc((side * 1.15, y1 - 0.03, 2.78), O)],
                           radius=0.030, segments=10, samples=6, mat_name="paint_fire_red", col=col, parent=door_piv)
    make_tube_along_points(f"Door_{tag}_WinFrame_R",
                           [_loc((side * 1.19, y0 + 0.03, 2.04), O), _loc((side * 1.15, y0 + 0.03, 2.78), O)],
                           radius=0.030, segments=10, samples=6, mat_name="paint_fire_red", col=col, parent=door_piv)
    make_box(f"Door_{tag}_WinFrame_Top", size=(0.062, 0.94, 0.066),
             location=_loc((side * 1.15, ym, 2.78), O), bevel=0.012,
             mat_name="paint_fire_red", col=col, parent=door_piv)
    for sname, p0, p1 in [
        ("Bot",  (side * 1.19, y1 - 0.05, 2.07), (side * 1.19, y0 + 0.05, 2.07)),
        ("Rear", (side * 1.19, y0 + 0.05, 2.07), (side * 1.15, y0 + 0.05, 2.75)),
        ("Top",  (side * 1.15, y0 + 0.05, 2.75), (side * 1.15, y1 - 0.05, 2.75)),
        ("Frnt", (side * 1.15, y1 - 0.05, 2.75), (side * 1.19, y1 - 0.05, 2.07)),
    ]:
        make_tube_along_points(f"Door_{tag}_WinSeal_{sname}", [_loc(p0, O), _loc(p1, O)],
                               radius=0.014, segments=8, samples=4,
                               mat_name="rubber_black", col=col, parent=door_piv)

    # 3. Непрерывная белая боковая полоса + ручка + деколь HLF 20/16 NOTRUF 112
    make_box(f"Door_{tag}_WhiteStripe", size=(0.022, 0.93, 0.135),
             location=_loc((side * 1.236, ym, 1.72), O), bevel=0.004,
             mat_name="reflective_white_stripe", col=col, parent=door_piv)
    make_box(f"Door_{tag}_HandleRecess", size=(0.028, 0.18, 0.10),
             location=_loc((side * 1.238, y0 + 0.16, 1.72), O), bevel=0.008,
             mat_name="trim_black_matte", col=col, parent=door_piv)
    make_box(f"Door_{tag}_HandlePull", size=(0.022, 0.13, 0.042),
             location=_loc((side * 1.246, y0 + 0.16, 1.72), O), bevel=0.006,
             mat_name="gloss_black", col=col, parent=door_piv)

    dec = make_box(f"Decal_Door_{tag}_HLF2016", size=(0.008, 0.82, 0.36),
                   location=_loc((side * 1.238, ym, 1.40), O),
                   mat_name="decal_door_crew", col=col, parent=door_piv)
    assign_planar_uv(dec.data, axis="X", flip_x=(side < 0))

    # Петли крепления к стойке С
    for z_h, htag in ((1.38, "Bot"), (1.92, "Top")):
        make_box(f"Door_{tag}_Hinge_{htag}", size=(0.08, 0.09, 0.055),
                 location=_loc((side * 1.18, y1, z_h), O),
                 mat_name="chassis_black", col=col, parent=door_piv)

    # 4. Внутренняя дверная карта
    _build_door_card(side, y0, y1, O, door_piv, tag, col)


def build_cab_and_crew(root):
    """Собирает передний бампер, удлинённую кабину расчёта и 4 открываемые двери (Door_FL..Door_RR)."""
    col = get_or_create_collection("01_Cab_Gruppenkabine")

    _build_front_bumper_steps_and_arches(col, root)
    _build_cab_and_crew_shell(col, root)

    # 4 открываемые двери с точными именами пивотов Door_FL, Door_FR, Door_RL, Door_RR
    door_fl = make_empty("Door_FL", location=S.PIVOT_DOOR_FL, col=col, parent=root, size=0.14)
    door_fr = make_empty("Door_FR", location=S.PIVOT_DOOR_FR, col=col, parent=root, size=0.14)
    door_rl = make_empty("Door_RL", location=S.PIVOT_DOOR_RL, col=col, parent=root, size=0.14)
    door_rr = make_empty("Door_RR", location=S.PIVOT_DOOR_RR, col=col, parent=root, size=0.14)

    _build_front_cab_door(-1, col, door_fl)
    _build_front_cab_door( 1, col, door_fr)
    _build_crew_cab_door(-1, col, door_rl)
    _build_crew_cab_door( 1, col, door_rr)

    return {
        "Door_FL": door_fl,
        "Door_FR": door_fr,
        "Door_RL": door_rl,
        "Door_RR": door_rr,
    }
