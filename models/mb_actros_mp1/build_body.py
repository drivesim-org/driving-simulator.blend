# -*- coding: utf-8 -*-
"""
Кузов, бампер, 3 ступеньки входа и высокая откидная кабина L-Cab / MegaSpace
магистрального седельного тягача Mercedes-Benz Actros MP1 (1996, 1843 LS 4x2, Polarweiß).

Ключевые особенности конструкции:
- Массивный 2-ярусный передний бампер, 3 противоскользящие ступеньки и нижние части передних крыльев
  стоят ЖЁСТКО НА РАМЕ (как у настоящего Actros MP1!).
- Вся высокая кабина (Cab_Tilt_Pivot, драйвер open_hood) откидывается вперёд на 52° вокруг передних шарниров!
- Легендарная трапециевидная чёрная 5-ламельная решётка Actros MP1 с огромной 3D-звездой Mercedes-Benz,
  шильдиками 1843 и ACTROS поднимается вверх как сервисная крышка (Front_Grille_Pivot, драйвер open_trunk)!
- Фирменные 3-ступенчатые белые угловые аэродинамические дефлекторы-жабры (Windabweiser) по бокам решётки!
- Обе двери кабины (open_door_FL/FR) с характерной ломаной подоконной линией и боковые вещевые люки
  спальника (open_door_RL/RR) с внутренними отсеками!
- СТРОГО БЕЗ СТЁКОЛ: панорамное лобовое, боковые окна дверей и заднее окошко спальника чистые
  с аккуратными чёрными резиновыми уплотнителями!
"""

import math
import bpy
import bmesh
from mathutils import Vector, Matrix

import specs as S
from geom_utils import (
    get_or_create_collection, make_empty, create_mesh_object, assign_planar_uv,
    make_box, make_cylinder, make_hollow_cylinder, make_tube_along_points,
)


def _loc(world_pt, origin):
    """Переводит мировые координаты в локальные относительно заданного пивота."""
    return (world_pt[0] - origin[0], world_pt[1] - origin[1], world_pt[2] - origin[2])


def _make_3d_text(name, text, size, extrude, location, rotation, mat_name, col, parent, align_x="CENTER"):
    """Создаёт объёмный 3D-шильдик (FONT, затем конвертируется в Mesh в assemble.py)."""
    cd = bpy.data.curves.new(name=f"{name}_Curve", type="FONT")
    cd.body = text
    cd.size = size
    cd.extrude = extrude
    cd.bevel_depth = extrude * 0.18
    cd.align_x = align_x
    cd.align_y = "CENTER"
    for fp in (
        "/usr/share/fonts/truetype/noto/NotoSansDisplay-Black.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ):
        if bpy.path.abspath(fp) and __import__("os").path.exists(fp):
            cd.font = bpy.data.fonts.load(fp, check_existing=True)
            break
    obj = bpy.data.objects.new(name, cd)
    obj.location = location
    obj.rotation_euler = rotation
    from materials import get_material
    obj.data.materials.append(get_material(mat_name))
    col.objects.link(obj)
    obj.parent = parent
    return obj


def _make_mercedes_3d_star(name, radius, location, col, parent):
    """Строит настоящую гранёную 3D трёхлучевую звезду Mercedes-Benz в хромированном кольце (лицом в +Y!)."""
    # 1. Внешнее хромированное кольцо Ø 2*radius
    make_hollow_cylinder(f"{name}_Ring", r_outer=radius, r_inner=radius * 0.87, depth=0.026,
                         segments=40, axis="Y", location=location,
                         mat_name="chrome", col=col, parent=parent)
    # Тёмная круглая подложка за звездой (соединяет звезду и решётку!)
    make_cylinder(f"{name}_Backing", radius=radius * 0.94, depth=0.022, segments=36, axis="Y",
                  location=(location[0], location[1] - 0.014, location[2]),
                  mat_name="grille_graphite", col=col, parent=parent)

    # 2. Три точёных пирамидальных луча звезды под 120° (верхний 90°, нижний правый -30°, нижний левый 210°)
    bm = bmesh.new()
    v_peak = bm.verts.new((0.0, 0.022, 0.0))      # выступающий передний центр звезды (+Y)
    v_back = bm.verts.new((0.0, -0.008, 0.0))     # тыльный центр
    r_tip = radius * 0.90
    r_in = radius * 0.165
    angles_tip = [math.radians(90.0), math.radians(-30.0), math.radians(210.0)]
    angles_in = [math.radians(30.0), math.radians(-90.0), math.radians(150.0)]

    v_tips = [bm.verts.new((r_tip * math.cos(a), 0.002, r_tip * math.sin(a))) for a in angles_tip]
    v_ins = [bm.verts.new((r_in * math.cos(a), 0.004, r_in * math.sin(a))) for a in angles_in]
    v_tips_b = [bm.verts.new((r_tip * math.cos(a), -0.008, r_tip * math.sin(a))) for a in angles_tip]
    v_ins_b = [bm.verts.new((r_in * math.cos(a), -0.008, r_in * math.sin(a))) for a in angles_in]

    for i in range(3):
        vt = v_tips[i]
        vi_r = v_ins[i]
        vi_l = v_ins[(i - 1) % 3]
        vtb = v_tips_b[i]
        virb = v_ins_b[i]
        vilb = v_ins_b[(i - 1) % 3]
        # 2 гранёные лицевые грани каждого луча (дают фирменные блики звезды Mercedes!)
        bm.faces.new((v_peak, vi_r, vt))
        bm.faces.new((v_peak, vt, vi_l))
        # Тыльные и боковые грани
        bm.faces.new((v_back, vtb, virb))
        bm.faces.new((v_back, vilb, vtb))
        bm.faces.new((vi_r, virb, vtb, vt))
        bm.faces.new((vt, vtb, vilb, vi_l))

    create_mesh_object(f"{name}_Star", bm, mat_name="chrome", col=col, parent=parent,
                       smooth=False, location=location)


def _build_frame_bumper_and_steps(col, root):
    """
    Передний массивный 2-ярусный белый бампер Actros MP1, 3 ребристые ступеньки входа
    и неподвижные нижние части передних крыльев — жёстко закреплены на раме!
    """
    # 1. Центральный силовой каркас-подложка бампера (чёрная внутренняя решётка + связь с лонжеронами рамы!)
    make_box("FrontBumper_CoreFrame", size=(2.28, 0.24, 0.72),
             location=(0.0, 2.82, 0.79), bevel=0.012, mat_name="chassis_black", col=col, parent=root)
    for sgn, tag in ((-1, "L"), (1, "R")):
        make_box(f"FrontBumper_MountArm_{tag}", size=(0.12, 0.24, 0.24),
                 location=(sgn * S.FRAME_HALF_W_OUT, 2.74, 0.88),
                 mat_name="chassis_black", col=col, parent=root)

    # 2. Верхняя белая перемычка бампера (Z = 1.05..1.19) с плавным заворотом на углы!
    make_box("FrontBumper_TopBar", size=(2.46, 0.16, 0.14),
             location=(0.0, 2.91, 1.12), bevel=0.022, bevel_segs=3,
             mat_name="paint_polar_white", col=col, parent=root)
    # Средняя белая перемычка бампера (Z = 0.74..0.90) — держит номер S MB 184!
    make_box("FrontBumper_MidBar", size=(2.46, 0.17, 0.16),
             location=(0.0, 2.905, 0.82), bevel=0.020, bevel_segs=3,
             mat_name="paint_polar_white", col=col, parent=root)
    # Нижняя аэродинамическая белая юбка бампера (Z = 0.40..0.55)
    make_box("FrontBumper_LowerSkirt", size=(2.42, 0.17, 0.15),
             location=(0.0, 2.90, 0.475), bevel=0.022, bevel_segs=3,
             mat_name="paint_polar_white", col=col, parent=root)

    # Центральные белые вертикальные стойки между центральной чёрной ступенькой и нишами оптики
    for sgn, tag in ((-1, "L"), (1, "R")):
        # Между центральной верхней прорезью и верхним поворотником
        make_box(f"FrontBumper_UpperPillar_{tag}", size=(0.14, 0.16, 0.20),
                 location=(sgn * 0.67, 2.905, 0.975), bevel=0.016,
                 mat_name="paint_polar_white", col=col, parent=root)
        # Крайняя наружная белая стойка у угла бампера
        make_box(f"FrontBumper_CornerPillar_{tag}", size=(0.14, 0.22, 0.78),
                 location=(sgn * 1.18, 2.86, 0.79), bevel=0.028, bevel_segs=3,
                 mat_name="paint_polar_white", col=col, parent=root)
        # Между нижней центральной прорезью и нижней прямоугольной фарой
        make_box(f"FrontBumper_LowerPillar_{tag}", size=(0.18, 0.16, 0.23),
                 location=(sgn * 0.63, 2.90, 0.645), bevel=0.016,
                 mat_name="paint_polar_white", col=col, parent=root)
        # Чёрная ребристая ступенька-решётка в центре бампера (верхняя + нижняя)
        make_box(f"FrontBumper_StepRibU_{tag}", size=(1.18, 0.04, 0.025),
                 location=(0.0, 2.93, 0.94 + (0.05 if sgn > 0 else 0.0)),
                 mat_name="grille_graphite", col=col, parent=root)
        make_box(f"FrontBumper_StepRibL_{tag}", size=(1.08, 0.04, 0.022),
                 location=(0.0, 2.93, 0.59 + (0.04 if sgn > 0 else 0.0)),
                 mat_name="grille_graphite", col=col, parent=root)

        # Боковина бампера, плавно переходящая в нишу 3 ступенек входа перед передним колесом!
        make_box(f"FrontBumper_SideWrap_{tag}", size=(0.12, 0.36, 0.76),
                 location=(sgn * 1.18, 2.66, 0.79), bevel=0.020,
                 mat_name="paint_polar_white", col=col, parent=root)
        # Задняя стенка колодца ступенек входа (переходит в переднюю арку колеса!)
        make_box(f"EntryStep_WellBack_{tag}", size=(0.24, 0.09, 0.74),
                 location=(sgn * 1.08, 2.13, 0.80), bevel=0.015,
                 mat_name="paint_polar_white", col=col, parent=root)
        make_box(f"EntryStep_WellInner_{tag}", size=(0.05, 0.56, 0.76),
                 location=(sgn * 0.96, 2.40, 0.80),
                 mat_name="chassis_black", col=col, parent=root)
        # Связь колодца ступенек с лонжероном рамы!
        make_box(f"EntryStep_FrameTie_{tag}", size=(0.58, 0.14, 0.14),
                 location=(sgn * 0.68, 2.38, 0.82),
                 mat_name="chassis_black", col=col, parent=root)

        # 3 РЕБРИСТЫЕ ПРОТИВОСКОЛЬЗЯЩИЕ СТУПЕНЬКИ ВХОДА (как на c02 и s_05!)
        for st_i, z_st in enumerate((0.46, 0.78, 1.09)):
            make_box(f"EntryStep_Base_{tag}_{st_i+1}", size=(0.26, 0.42, 0.036),
                     location=(sgn * 1.09, 2.36, z_st), bevel=0.005,
                     mat_name="paint_polar_white" if st_i == 0 else "trim_black_matte", col=col, parent=root)
            st_p = make_box(f"EntryStep_Plate_{tag}_{st_i+1}", size=(0.23, 0.38, 0.014),
                            location=(sgn * 1.10, 2.36, z_st + 0.022), bevel=0.002,
                            mat_name="aluminum_catwalk", col=col, parent=root)
            assign_planar_uv(st_p.data, axis="Z")

        # Нижняя неподвижная часть переднего крыла (задняя дуга арки на раме + брызговик переднего колеса!)
        make_box(f"FrontArch_RearWall_{tag}", size=(0.44, 0.24, 0.72),
                 location=(sgn * 1.02, 0.88, 0.82), bevel=0.022,
                 mat_name="paint_polar_white", col=col, parent=root)
        make_box(f"FrontArch_FrameTie_{tag}", size=(0.56, 0.14, 0.16),
                 location=(sgn * 0.66, 0.88, 0.84),
                 mat_name="chassis_black", col=col, parent=root)
        make_box(f"FrontArch_Mudflap_{tag}", size=(0.42, 0.018, 0.34),
                 location=(sgn * 1.03, 0.85, 0.32), bevel=0.003,
                 mat_name="rubber_black", col=col, parent=root)
        # Верхняя дуга неподвижного подкрылка над колесом (плотно огибает 315/80 R22.5!)
        bm = bmesh.new()
        yf = S.Y_FRONT_AXLE
        ra = S.TIRE_RADIUS + 0.095  # 0.630
        n_s = 20
        x_in, x_out = sgn * 0.78, sgn * 1.225
        ro_e, ri_e, ro_i, ri_i = [], [], [], []
        for k in range(n_s + 1):
            ang = math.radians(-12.0 + 204.0 * (k / n_s))
            cy = yf + ra * math.cos(ang)
            cz = S.TIRE_RADIUS + ra * math.sin(ang)
            cy2 = yf + (ra - 0.016) * math.cos(ang)
            cz2 = S.TIRE_RADIUS + (ra - 0.016) * math.sin(ang)
            ro_e.append(bm.verts.new((x_out, cy, cz)))
            ri_e.append(bm.verts.new((x_in, cy, cz)))
            ro_i.append(bm.verts.new((x_out, cy2, cz2)))
            ri_i.append(bm.verts.new((x_in, cy2, cz2)))
        for k in range(n_s):
            bm.faces.new((ri_e[k], ro_e[k], ro_e[k + 1], ri_e[k + 1]))
            bm.faces.new((ro_i[k], ri_i[k], ri_i[k + 1], ro_i[k + 1]))
            bm.faces.new((ro_e[k], ro_i[k], ro_i[k + 1], ro_e[k + 1]))
            bm.faces.new((ri_i[k], ri_e[k], ri_e[k + 1], ri_i[k + 1]))
        bm.faces.new((ri_e[0], ri_i[0], ro_i[0], ro_e[0]))
        bm.faces.new((ro_e[-1], ro_i[-1], ri_i[-1], ri_e[-1]))
        create_mesh_object(f"FrontWheelArch_Liner_{tag}", bm, mat_name="mudguard_plastic",
                           col=col, parent=root, smooth=True, edge_split_deg=35.0)


def _build_cab_shell(col, cab_piv):
    """Строит высокую откидную кабину Actros MP1 (L-Cab / MegaSpace) БЕЗ СТЁКОЛ + 3-ступенчатые дефлекторы-жабры!"""
    O = S.PIVOT_CAB_TILT

    # 1. Силовое основание и пол кабины (Z = 1.48) + подрамник стыковки с шарнирами рамы (Z = 1.21..1.48)
    make_box("Cab_MainFloor", size=(2.36, 2.12, 0.08),
             location=_loc((0.0, 1.80, S.Z_CAB_FLOOR - 0.02), O), bevel=0.010,
             mat_name="chassis_black", col=col, parent=cab_piv)
    # Центральный невысокий тоннель двигателя MegaSpace (Z = 1.48..1.64)
    make_box("Cab_EngineTunnel", size=(0.82, 1.38, 0.17),
             location=_loc((0.0, 2.02, 1.56), O), bevel=0.025,
             mat_name="carpet_rubber_floor", col=col, parent=cab_piv)
    # Проушины крепления кабины к передним шарнирам и задним замкам рамы!
    for sgn, tag in ((-1, "L"), (1, "R")):
        make_box(f"Cab_FrontHingeLug_{tag}", size=(0.12, 0.18, 0.30),
                 location=_loc((sgn * S.FRAME_HALF_W_OUT, S.PIVOT_CAB_TILT[1] - 0.08, 1.34), O),
                 bevel=0.008, mat_name="chassis_black", col=col, parent=cab_piv)
        make_box(f"Cab_RearLockCross_{tag}", size=(0.14, 0.16, 0.28),
                 location=_loc((sgn * S.FRAME_HALF_W_OUT, 0.74, 1.35), O),
                 bevel=0.008, mat_name="chassis_black", col=col, parent=cab_piv)

    # 2. Передняя силовая стенка кабины (перегородка под лобовым стеклом + ниша за решёткой!)
    make_box("Cab_FrontBulkhead", size=(2.18, 0.08, 0.90),
             location=_loc((0.0, 2.82, 1.70), O), bevel=0.010,
             mat_name="chassis_black", col=col, parent=cab_piv)
    # Подоконная белая панель под панорамным лобовым окном (на ней стеклоочистители!)
    make_box("Cab_CowlPanel", size=(2.38, 0.18, 0.12),
             location=_loc((0.0, 2.82, 2.13), O), bevel=0.020,
             mat_name="paint_polar_white", col=col, parent=cab_piv)

    # 3. ФИРМЕННЫЕ УГЛОВЫЕ АЭРОДИНАМИЧЕСКИЕ ДЕФЛЕКТОРЫ-ЖАБРЫ ACTROS MP1 (Windabweiser — 3 белых ребра на угол!)
    for sgn, tag in ((-1, "L"), (1, "R")):
        # Глубокая чёрная подложка углового воздуховода
        make_box(f"Cab_CornerDeflector_Back_{tag}", size=(0.30, 0.26, 0.58),
                 location=_loc((sgn * 1.04, 2.75, 1.53), O), bevel=0.024,
                 mat_name="grille_graphite", col=col, parent=cab_piv)
        # 3 ступенчатых объёмных белых аэродинамических ребра (главная примета Actros MP1 на c02, c03, s_05!)
        for r_i, (rz, rw_x) in enumerate(((1.34, 0.36), (1.53, 0.33), (1.72, 0.30))):
            # Передняя секция ребра (вровень с решёткой)
            make_box(f"Cab_WindDeflector_F_{tag}_{r_i+1}", size=(rw_x, 0.10, 0.105),
                     location=_loc((sgn * (1.225 - rw_x * 0.5), 2.885, rz), O),
                     bevel=0.018, bevel_segs=3, mat_name="paint_polar_white", col=col, parent=cab_piv)
            # Боковая огибающая секция ребра к двери!
            make_box(f"Cab_WindDeflector_S_{tag}_{r_i+1}", size=(0.10, 0.36, 0.105),
                     location=_loc((sgn * 1.18, 2.73, rz), O),
                     bevel=0.018, bevel_segs=3, mat_name="paint_polar_white", col=col, parent=cab_piv)
        # Белый угловой блок выше дефлекторов (между решёткой и стойкой А, Z = 1.81..2.15)
        make_box(f"Cab_UpperCornerBlock_{tag}", size=(0.34, 0.36, 0.34),
                 location=_loc((sgn * 1.055, 2.74, 1.98), O),
                 bevel=0.028, bevel_segs=3, mat_name="paint_polar_white", col=col, parent=cab_piv)

        # Передняя стойка А (A-Pillar, слегка завалена назад от Y=2.84 до Y=2.66!)
        a_pts = [
            _loc((sgn * 1.19, 2.81, 2.13), O),
            _loc((sgn * 1.17, 2.73, 2.60), O),
            _loc((sgn * 1.14, 2.63, 3.07), O),
        ]
        make_tube_along_points(f"Cab_APillar_{tag}", a_pts, radius=0.068, segments=12, samples=10,
                               mat_name="paint_polar_white", col=col, parent=cab_piv)
        # Нижний проёмный порог двери (соединяет угол и стойку B!)
        make_box(f"Cab_DoorSill_{tag}", size=(0.14, 1.16, 0.16),
                 location=_loc((sgn * 1.14, 1.98, 1.44), O), bevel=0.012,
                 mat_name="paint_white_inner", col=col, parent=cab_piv)

        # === БОКОВИНА СПАЛЬНИКА L-CAB (Y = 0.72..1.42) + ВЕЩЕВОЙ ОТСЕК ПОД СПАЛЬНИКОМ ===
        # Стойка B (сразу за дверью, Y = 1.38..1.45)
        make_box(f"Cab_BPillar_{tag}", size=(0.10, 0.11, 1.92),
                 location=_loc((sgn * 1.17, 1.40, 2.40), O), bevel=0.018,
                 mat_name="paint_polar_white", col=col, parent=cab_piv)
        # Верхняя сплошная боковая стенка спальника (Z = 1.66..3.34, фирменная выштамповка Actros MP1!)
        make_box(f"Cab_SleeperSideUpper_{tag}", size=(0.09, 0.70, 1.68),
                 location=_loc((sgn * 1.18, 1.07, 2.50), O), bevel=0.022,
                 mat_name="paint_polar_white", col=col, parent=cab_piv)
        # Задняя угловая стойка спальника (Y = 0.72..0.82)
        make_box(f"Cab_SleeperRearCorner_{tag}", size=(0.12, 0.12, 2.12),
                 location=_loc((sgn * 1.165, 0.76, 2.30), O), bevel=0.024,
                 mat_name="paint_polar_white", col=col, parent=cab_piv)
        # Фирменная чёрная горизонтальная полоса-молдинг на боковине спальника (продолжение полосы двери!)
        make_box(f"Cab_SleeperBlackStripe_{tag}", size=(0.025, 0.66, 0.125),
                 location=_loc((sgn * 1.224, 1.07, 1.725), O), bevel=0.004,
                 mat_name="grille_graphite", col=col, parent=cab_piv)

        # Внутренняя ниша вещевого отсека спальника (видна при открытии люков open_door_RL / open_door_RR!)
        make_box(f"Cab_LockerBox_Back_{tag}", size=(0.04, 0.60, 0.42),
                 location=_loc((sgn * 0.86, 1.07, 1.45), O), mat_name="chassis_black", col=col, parent=cab_piv)
        make_box(f"Cab_LockerBox_Bot_{tag}", size=(0.36, 0.60, 0.04),
                 location=_loc((sgn * 1.03, 1.07, 1.25), O), mat_name="chassis_black", col=col, parent=cab_piv)
        make_box(f"Cab_LockerBox_Top_{tag}", size=(0.36, 0.60, 0.04),
                 location=_loc((sgn * 1.03, 1.07, 1.66), O), mat_name="chassis_black", col=col, parent=cab_piv)
        # Содержимое отсека: огнетушитель слева, противооткатный башмак и ящик инструментов справа!
        if sgn < 0:
            make_cylinder("Locker_FireExtinguisher", radius=0.055, depth=0.38, axis="Y",
                          location=_loc((-1.02, 1.06, 1.318), O), bevel=0.012,
                          mat_name="wire_red", col=col, parent=cab_piv)
        else:
            make_box("Locker_ToolBox", size=(0.24, 0.36, 0.18),
                     location=_loc((1.02, 1.06, 1.36), O), bevel=0.010,
                     mat_name="air_tank_blue", col=col, parent=cab_piv)

        # Верхняя боковая крышная балка над дверным проёмом (Z = 3.04..3.36)
        make_box(f"Cab_RoofSideHeader_{tag}", size=(0.12, 1.26, 0.32),
                 location=_loc((sgn * 1.15, 2.02, 3.20), O), bevel=0.025,
                 mat_name="paint_polar_white", col=col, parent=cab_piv)

        # Декоративная верхняя белая арка-крыло на нижней части кабины (откидывается с кабиной!)
        make_box(f"Cab_UpperFenderFlare_{tag}", size=(0.08, 0.64, 0.12),
                 location=_loc((sgn * 1.21, 1.56, 1.26), O), bevel=0.014,
                 mat_name="paint_polar_white", col=col, parent=cab_piv)

    # 4. ЗАДНЯЯ СТЕНКА КАБИНЫ (Y = 0.72) с проёмом заднего окошка спальника БЕЗ СТЕКЛА + деколь DriveSim.org!
    # Нижняя часть задней стенки (Z = 1.24..2.32)
    make_box("Cab_RearWall_Lower", size=(2.36, 0.09, 1.08),
             location=_loc((0.0, 0.74, 1.78), O), bevel=0.016,
             mat_name="paint_polar_white", col=col, parent=cab_piv)
    # Верхняя часть задней стенки над окном (Z = 2.74..3.38)
    make_box("Cab_RearWall_Upper", size=(2.32, 0.09, 0.64),
             location=_loc((0.0, 0.74, 3.06), O), bevel=0.018,
             mat_name="paint_polar_white", col=col, parent=cab_piv)
    # Левая и правая боковины вокруг заднего окошка (окошко в |X| <= 0.44, Z = 2.32..2.74!)
    for sgn, tag in ((-1, "L"), (1, "R")):
        make_box(f"Cab_RearWall_Side_{tag}", size=(0.74, 0.09, 0.46),
                 location=_loc((sgn * 0.81, 0.74, 2.53), O), bevel=0.010,
                 mat_name="paint_polar_white", col=col, parent=cab_piv)
    # Чёрный резиновый уплотнитель заднего окошка спальника (4 ровные прямые планки — БЕЗ СТЕКЛА!)
    make_box("Cab_RearWindow_Seal_Bot", size=(0.90, 0.036, 0.030),
             location=_loc((0.0, 0.705, 2.315), O), bevel=0.006, mat_name="rubber_black", col=col, parent=cab_piv)
    make_box("Cab_RearWindow_Seal_Top", size=(0.90, 0.036, 0.030),
             location=_loc((0.0, 0.705, 2.745), O), bevel=0.006, mat_name="rubber_black", col=col, parent=cab_piv)
    for sgn, stag in ((-1, "L"), (1, "R")):
        make_box(f"Cab_RearWindow_Seal_{stag}", size=(0.030, 0.036, 0.46),
                 location=_loc((sgn * 0.445, 0.705, 2.53), O), bevel=0.006, mat_name="rubber_black", col=col, parent=cab_piv)
    # Вертикальный чёрный воздухозаборник двигателя (шноркель за правой задней частью кабины, как в c02!)
    make_box("Cab_AirIntake_Snorkel", size=(0.24, 0.16, 1.65),
             location=_loc((0.92, 0.64, 2.35), O), bevel=0.022,
             mat_name="trim_black_matte", col=col, parent=cab_piv)
    make_box("Cab_AirIntake_TopGrille", size=(0.27, 0.19, 0.34),
             location=_loc((0.92, 0.64, 3.05), O), bevel=0.024,
             mat_name="grille_graphite", col=col, parent=cab_piv)

    # Крупная деколь DriveSim.org на чистой верхней части задней стенки кабины (НАД окошком, Z = 3.02!)
    dec_r = make_box("Decal_RearCab_DriveSim", size=(1.42, 0.004, 0.34),
                     location=_loc((0.0, 0.692, 3.02), O),
                     mat_name="decal_drivesim", col=col, parent=cab_piv)
    assign_planar_uv(dec_r.data, axis="Y", flip_x=False)

    # 5. ВЫСОКАЯ КРЫША MEGASPACE / L-CAB (Z = 3.04..3.45) + ЛОБОВОЙ УПЛОТНИТЕЛЬ (БЕЗ СТЕКЛА!)
    # Лобовой козырёк крыши над панорамным окном (Z = 3.04..3.42)
    make_box("Cab_FrontHeader", size=(2.32, 0.28, 0.36),
             location=_loc((0.0, 2.56, 3.22), O), bevel=0.045, bevel_segs=3,
             mat_name="paint_polar_white", col=col, parent=cab_piv)
    # Главная панель высокой крыши MegaSpace со скруглёнными рёбрами и цельным примыканием к боковинам
    make_box("Cab_HighRoof_Main", size=(2.36, 2.02, 0.22),
             location=_loc((0.0, 1.71, 3.34), O), bevel=0.055, bevel_segs=4,
             mat_name="paint_polar_white", col=col, parent=cab_piv)
    # Люк вентиляции/аварийного выхода в центре крыши
    make_box("Cab_RoofHatch", size=(0.68, 0.52, 0.045),
             location=_loc((0.0, 1.48, 3.455), O), bevel=0.012,
             mat_name="paint_polar_white", col=col, parent=cab_piv)

    # Чёрный резиновый уплотнитель огромного панорамного лобового окна (4 чётких профиля — БЕЗ СТЕКЛА!)
    make_box("Cab_Windshield_Seal_Bot", size=(2.28, 0.042, 0.036),
             location=_loc((0.0, 2.835, 2.175), O), bevel=0.008, mat_name="rubber_black", col=col, parent=cab_piv)
    make_box("Cab_Windshield_Seal_Top", size=(2.20, 0.042, 0.036),
             location=_loc((0.0, 2.655, 3.040), O), bevel=0.008, mat_name="rubber_black", col=col, parent=cab_piv)
    for sgn, stag in ((-1, "L"), (1, "R")):
        make_tube_along_points(
            f"Cab_Windshield_Seal_{stag}",
            [_loc((sgn * 1.13, 2.83, 2.175), O), _loc((sgn * 1.09, 2.65, 3.040), O)],
            radius=0.020, segments=10, samples=8, mat_name="rubber_black", col=col, parent=cab_piv
        )


def _build_front_service_grille(col, grille_piv):
    """
    Подъёмная передняя сервисная крышка-решётка Actros MP1 (open_trunk):
    - Верхняя белая панель под лобовым стеклом + логотип DriveSim Logistics + 2 поручня мойки стекла;
    - ЛЕГЕНДАРНАЯ трапециевидная чёрная 5-ламельная решётка Actros MP1 (широкая вверху, узкая внизу!);
    - ОГРОМНАЯ хромированная 3D трёхлучевая звезда Mercedes-Benz по центру;
    - Объёмные 3D-шильдики 1843 слева и ACTROS справа!
    """
    O = S.PIVOT_GRILLE

    # 1. Верхняя белая панель сервисной крышки (Z = 1.81..2.13, ширина 1.78 м)
    make_box("FrontHood_UpperWhitePanel", size=(1.78, 0.08, 0.32),
             location=_loc((0.0, 2.89, 1.97), O), bevel=0.020, bevel_segs=3,
             mat_name="paint_polar_white", col=col, parent=grille_piv)
    # 2 петли соединения крышки с передней стенкой кабины
    for sgn, tag in ((-1, "L"), (1, "R")):
        make_box(f"FrontHood_Hinge_{tag}", size=(0.06, 0.12, 0.06),
                 location=_loc((sgn * 0.68, 2.85, 2.11), O),
                 mat_name="chassis_black", col=col, parent=grille_piv)
    # Деколь "DriveSim Logistics" по центру белой передней панели (flip_x=True для взгляда спереди +Y!)
    dec_f = make_box("Decal_FrontPanel_Logistics", size=(1.28, 0.004, 0.22),
                     location=_loc((0.0, 2.933, 1.98), O),
                     mat_name="decal_drivesim_logistics", col=col, parent=grille_piv)
    assign_planar_uv(dec_f.data, axis="Y", flip_x=True)

    # 2. ТРАПЕЦИЕВИДНАЯ ЧЁРНАЯ РЕШЁТКА ACTROS MP1 (5 широких горизонтальных ламелей!)
    # Глубокая трапециевидная чёрная подложка решётки (верх ширина 1.76 м, низ ширина 1.44 м!)
    bm = bmesh.new()
    y_back, y_front = 2.845, 2.895
    z_top, z_bot = S.Z_GRILLE_TOP, S.Z_GRILLE_BOT  # 1.81..1.24
    w_top, w_bot = 0.885, 0.720
    pts_b = [
        _loc((-w_bot, y_back, z_bot), O), _loc((w_bot, y_back, z_bot), O),
        _loc(( w_top, y_back, z_top), O), _loc((-w_top, y_back, z_top), O),
    ]
    pts_f = [
        _loc((-w_bot, y_front, z_bot), O), _loc((w_bot, y_front, z_bot), O),
        _loc(( w_top, y_front, z_top), O), _loc((-w_top, y_front, z_top), O),
    ]
    vb = [bm.verts.new(p) for p in pts_b]
    vf = [bm.verts.new(p) for p in pts_f]
    for i in range(4):
        i2 = (i + 1) % 4
        bm.faces.new((vb[i], vb[i2], vf[i2], vf[i]))
    bm.faces.new(vf)
    bm.faces.new(list(reversed(vb)))
    create_mesh_object("ActrosMP1_Grille_TrapezoidBase", bm, mat_name="chassis_black",
                       col=col, parent=grille_piv, smooth=True, edge_split_deg=32.0)

    # 5 фирменных широких горизонтальных ламелей Actros MP1 (каждая трапециевидной ширины!)
    for i in range(5):
        frac = (i + 0.5) / 5.0  # 0.1..0.9 снизу вверх
        z_slat = z_bot + (z_top - z_bot) * frac
        w_slat = 2.0 * (w_bot + (w_top - w_bot) * frac)
        make_box(f"ActrosMP1_Grille_Slat_{i+1}", size=(w_slat, 0.055, 0.074),
                 location=_loc((0.0, 2.912, z_slat), O), bevel=0.010, bevel_segs=2,
                 mat_name="grille_graphite", col=col, parent=grille_piv)
    # 2 вертикальных ребра-разделителя внутри решётки (характерно для Actros MP1 на c02 и c03!)
    for sgn, tag in ((-1, "L"), (1, "R")):
        make_box(f"ActrosMP1_Grille_VertRib_{tag}", size=(0.042, 0.052, 0.54),
                 location=_loc((sgn * 0.36, 2.906, 1.525), O), bevel=0.006,
                 mat_name="grille_graphite", col=col, parent=grille_piv)

    # 3. ОГРОМНАЯ ХРОМИРОВАННАЯ 3D ТРЁХЛУЧЕВАЯ ЗВЕЗДА MERCEDES-BENZ ПО ЦЕНТРУ РЕШЁТКИ!
    _make_mercedes_3d_star("ActrosMP1_MercedesStar", radius=0.165,
                           location=_loc((0.0, 2.944, 1.525), O), col=col, parent=grille_piv)

    # 4. ОБЪЁМНЫЕ 3D-ШИЛЬДИКИ "1843" (слева на фото = +X) и "ACTROS" (справа на фото = -X, строго по c02/c03/s_05!)
    # Поворот (pi/2, 0, pi) ставит текст строго вертикально лицом вперёд (+Y)!
    rot_front = (math.radians(90.0), 0.0, math.radians(180.0))
    _make_3d_text("Badge_Grille_1843", "1843", size=0.088, extrude=0.009,
                  location=_loc(( 0.58, 2.944, 1.745), O), rotation=rot_front,
                  mat_name="chrome", col=col, parent=grille_piv)
    _make_3d_text("Badge_Grille_ACTROS", "ACTROS", size=0.082, extrude=0.009,
                  location=_loc((-0.56, 2.944, 1.745), O), rotation=rot_front,
                  mat_name="chrome", col=col, parent=grille_piv)


def _build_cab_door(side, col, door_piv):
    """Строит распашную дверь кабины Actros MP1 с ломаной линией окна (БЕЗ СТЕКЛА!), молдингом и DriveSim.org."""
    tag = "FL" if side < 0 else "FR"
    O = S.PIVOT_DOOR_FL if side < 0 else S.PIVOT_DOOR_FR

    # 1. Нижняя сплошная белая панель двери (Y = 1.43..2.53, Z = 1.24..2.12)
    # Спереди-снизу у двери Actros MP1 есть удлинение вниз, закрывающее 3-ю ступеньку входа!
    make_box(f"Door_{tag}_MainLower", size=(0.085, 1.09, 0.88),
             location=_loc((side * 1.195, 1.98, 1.68), O), bevel=0.018, bevel_segs=3,
             mat_name="paint_polar_white", col=col, parent=door_piv)
    # Характерный скошенный подоконник Actros MP1 (в задней части выше до 2.26, в передней ниже до 2.12!)
    make_box(f"Door_{tag}_RearSillStep", size=(0.080, 0.56, 0.16),
             location=_loc((side * 1.193, 1.71, 2.18), O), bevel=0.014,
             mat_name="paint_polar_white", col=col, parent=door_piv)

    # 2. Верхняя рамка бокового окна двери (СТРОГО БЕЗ СТЕКЛА!)
    # Передняя стойка рамки окна
    f_pts = [
        _loc((side * 1.19, 2.50, 2.10), O),
        _loc((side * 1.17, 2.48, 2.58), O),
        _loc((side * 1.14, 2.45, 3.01), O),
    ]
    make_tube_along_points(f"Door_{tag}_WinFrame_F", f_pts, radius=0.032, segments=10, samples=8,
                           mat_name="paint_polar_white", col=col, parent=door_piv)
    # Задняя стойка рамки окна
    r_pts = [
        _loc((side * 1.19, 1.46, 2.22), O),
        _loc((side * 1.17, 1.46, 2.64), O),
        _loc((side * 1.14, 1.46, 3.01), O),
    ]
    make_tube_along_points(f"Door_{tag}_WinFrame_R", r_pts, radius=0.032, segments=10, samples=8,
                           mat_name="paint_polar_white", col=col, parent=door_piv)
    # Верхняя перекладина рамки окна
    make_box(f"Door_{tag}_WinFrame_Top", size=(0.062, 1.04, 0.068),
             location=_loc((side * 1.145, 1.96, 3.01), O), bevel=0.012,
             mat_name="paint_polar_white", col=col, parent=door_piv)
    # Чёрный резиновый уплотнитель оконного проёма двери (ровные профили — БЕЗ СТЕКЛА!)
    seal_segs = [
        ("BotF", (side * 1.19, 2.48, 2.13), (side * 1.19, 1.98, 2.13)),
        ("Step", (side * 1.19, 1.98, 2.13), (side * 1.19, 1.94, 2.25)),
        ("BotR", (side * 1.19, 1.94, 2.25), (side * 1.19, 1.48, 2.25)),
        ("Rear", (side * 1.19, 1.48, 2.25), (side * 1.15, 1.48, 2.98)),
        ("Top",  (side * 1.15, 1.48, 2.98), (side * 1.15, 2.44, 2.98)),
        ("Frnt", (side * 1.15, 2.44, 2.98), (side * 1.19, 2.48, 2.13)),
    ]
    for sname, p0, p1 in seal_segs:
        make_tube_along_points(f"Door_{tag}_WinSeal_{sname}", [_loc(p0, O), _loc(p1, O)],
                               radius=0.015, segments=8, samples=4,
                               mat_name="rubber_black", col=col, parent=door_piv)

    # 3. Фирменная чёрная декоративная полоса Actros MP1 по двери + шильдик 1843 + утопленная ручка!
    make_box(f"Door_{tag}_BlackStripe", size=(0.020, 1.07, 0.125),
             location=_loc((side * 1.236, 1.98, 1.725), O), bevel=0.004,
             mat_name="grille_graphite", col=col, parent=door_piv)
    # Утопленная чёрная ручка двери грузовика
    make_box(f"Door_{tag}_HandleRecess", size=(0.028, 0.18, 0.10),
             location=_loc((side * 1.238, 1.58, 1.725), O), bevel=0.008,
             mat_name="trim_black_matte", col=col, parent=door_piv)
    make_box(f"Door_{tag}_HandlePull", size=(0.022, 0.13, 0.042),
             location=_loc((side * 1.246, 1.58, 1.725), O), bevel=0.006,
             mat_name="gloss_black", col=col, parent=door_piv)
    # 3D-шильдик "1843" на чёрной полосе двери спереди (как в s_05!)
    rot_side = (math.radians(90.0), 0.0, math.radians(-90.0 if side < 0 else 90.0))
    _make_3d_text(f"Badge_Door_{tag}_1843", "1843", size=0.062, extrude=0.006,
                  location=_loc((side * 1.247, 2.34, 1.725), O), rotation=rot_side,
                  mat_name="chrome", col=col, parent=door_piv)

    # Крупная деколь "DriveSim.org" на белой двери (левая дверь -X: flip_x=True, правая +X: flip_x=False!)
    dec = make_box(f"Decal_Door_{tag}_DriveSim", size=(0.004, 0.88, 0.21),
                   location=_loc((side * 1.242, 1.98, 1.46), O),
                   mat_name="decal_drivesim", col=col, parent=door_piv)
    assign_planar_uv(dec.data, axis="X", flip_x=(side < 0))

    # 2 петли, крепящие дверь к передней стойке кабины
    for z_h, htag in ((1.48, "Bot"), (2.02, "Top")):
        make_box(f"Door_{tag}_Hinge_{htag}", size=(0.08, 0.09, 0.055),
                 location=_loc((side * 1.18, 2.53, z_h), O),
                 mat_name="chassis_black", col=col, parent=door_piv)


def _build_sleeper_locker_door(side, col, locker_piv):
    """Боковой наружный вещевой люк под спальником (open_door_RL / open_door_RR)."""
    tag = "RL" if side < 0 else "RR"
    O = S.PIVOT_DOOR_RL if side < 0 else S.PIVOT_DOOR_RR
    make_box(f"SleeperLocker_{tag}_Door", size=(0.055, 0.57, 0.39),
             location=_loc((side * 1.205, 1.07, 1.455), O), bevel=0.012,
             mat_name="paint_polar_white", col=col, parent=locker_piv)
    make_box(f"SleeperLocker_{tag}_Latch", size=(0.020, 0.11, 0.045),
             location=_loc((side * 1.232, 1.07, 1.33), O), bevel=0.005,
             mat_name="trim_black_matte", col=col, parent=locker_piv)


def build_body_and_closures(root):
    """Собирает бампер на раме, откидную кабину Actros MP1 и все открываемые элементы."""
    col = get_or_create_collection("01_Body_Cab_ActrosMP1")

    # 1. Передний 2-ярусный бампер, 3 ступеньки входа и нижние арки (жёстко на раме!)
    _build_frame_bumper_and_steps(col, root)

    # 2. Пивот откидывания всей высокой кабины (open_hood!)
    cab_piv = make_empty("Cab_Tilt_Pivot", location=S.PIVOT_CAB_TILT, col=col, parent=root, size=0.18)
    _build_cab_shell(col, cab_piv)

    # 3. Подъёмная передняя сервисная крышка-решётка (open_trunk — дочерняя к Cab_Tilt_Pivot!)
    grille_piv = make_empty("Front_Grille_Pivot",
                            location=_loc(S.PIVOT_GRILLE, S.PIVOT_CAB_TILT),
                            col=col, parent=cab_piv, size=0.12)
    _build_front_service_grille(col, grille_piv)

    # 4. Двери кабины (open_door_FL / FR — дочерние к Cab_Tilt_Pivot!)
    door_fl_piv = make_empty("Door_FL_Pivot",
                             location=_loc(S.PIVOT_DOOR_FL, S.PIVOT_CAB_TILT),
                             col=col, parent=cab_piv, size=0.12)
    door_fr_piv = make_empty("Door_FR_Pivot",
                             location=_loc(S.PIVOT_DOOR_FR, S.PIVOT_CAB_TILT),
                             col=col, parent=cab_piv, size=0.12)
    _build_cab_door(-1, col, door_fl_piv)
    _build_cab_door( 1, col, door_fr_piv)

    # 5. Вещевые люки под спальником (open_door_RL / RR — дочерние к Cab_Tilt_Pivot!)
    door_rl_piv = make_empty("Door_RL_Pivot",
                             location=_loc(S.PIVOT_DOOR_RL, S.PIVOT_CAB_TILT),
                             col=col, parent=cab_piv, size=0.10)
    door_rr_piv = make_empty("Door_RR_Pivot",
                             location=_loc(S.PIVOT_DOOR_RR, S.PIVOT_CAB_TILT),
                             col=col, parent=cab_piv, size=0.10)
    _build_sleeper_locker_door(-1, col, door_rl_piv)
    _build_sleeper_locker_door( 1, col, door_rr_piv)

    return {
        "Cab_Tilt": cab_piv,
        "Hood":     cab_piv,
        "Trunk":    grille_piv,
        "Door_FL":  door_fl_piv,
        "Door_FR":  door_fr_piv,
        "Door_RL":  door_rl_piv,
        "Door_RR":  door_rr_piv,
    }
