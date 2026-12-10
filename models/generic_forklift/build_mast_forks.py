# -*- coding: utf-8 -*-
"""
Телескопическая дуплекс-мачта со свободным ходом (Duplex Free-Lift),
гидравлические цилиндры подъёма и наклона, роликовые шкивы, многозвенные стальные цепи,
гибкие рукава ВД (РВД), каретка FEM 2A с гидроцилиндром бокового смещения (sideshift),
защитная решётка груза, 2 кованые стальные вилы L-профиля (1.10 м) и
детализированная деревянная европаллета EPAL (1200×800 мм)
для вилочного погрузчика 2.5 т (`generic_forklift`, DS-FL25).
"""

import math
import bmesh
from mathutils import Vector

import specs as S
from geom_utils import (
    get_or_create_collection, make_empty, create_mesh_object, assign_box_uv,
    make_box, make_beam, make_rod, make_cylinder, make_hollow_cylinder,
    make_extruded_polygon_2d, make_tube_along_points, make_uv_plate,
)


def _make_c_channel(name, x_center, y_center, z_bot, z_top, depth_y, width_x, flange_t,
                    open_dir="+X", mat_name="mast_graphite_steel", col=None, parent=None):
    """Создаёт массивный горячекатаный C-швеллер вертикальной секции мачты."""
    hw = width_x * 0.5
    hd = depth_y * 0.5
    if open_dir == "+X":
        # Спинка слева (-X), полки смотрят внутрь (+X)
        pts = [
            (-hw, -hd), (+hw, -hd), (+hw, -hd + flange_t),
            (-hw + flange_t, -hd + flange_t), (-hw + flange_t, +hd - flange_t),
            (+hw, +hd - flange_t), (+hw, +hd), (-hw, +hd),
        ]
    else:
        # Спинка справа (+X), полки смотрят внутрь (-X)
        pts = [
            (+hw, -hd), (+hw, +hd), (-hw, +hd), (-hw, +hd - flange_t),
            (+hw - flange_t, +hd - flange_t), (+hw - flange_t, -hd + flange_t),
            (-hw, -hd + flange_t), (-hw, -hd),
        ]
    h = z_top - z_bot
    zm = 0.5 * (z_bot + z_top)
    return make_extruded_polygon_2d(
        name, pts, depth=h, axis="Z", bevel=0.003,
        location=(x_center, y_center, zm), mat_name=mat_name, col=col, parent=parent
    )


def _make_leaf_chain_segment(name, x_pos, y_pos, z_start, length, n_links=34,
                             mat_name="chain_steel", col=None, parent=None):
    """
    Генерирует реалистичный многозвенный участок пластинчатой грузовой цепи (Leaf Chain / Fleyerkette)
    в виде единого BMesh-меша с чередующимися боковыми пластинами и стальными штифтами.
    Опорная точка (origin) — в `z_start`, цепь идёт вдоль +Z (удобно для масштабирования драйвером!).
    """
    bm = bmesh.new()
    pitch = length / max(1, n_links)
    for k in range(n_links):
        zc = (k + 0.5) * pitch
        # Чередование парных наружных и внутренних стальных пластин
        offsets_x = (-0.011, 0.0, +0.011) if (k % 2 == 0) else (-0.0055, +0.0055)
        for ox in offsets_x:
            m = bmesh.ops.create_cube(bm, size=1.0)
            verts = m["verts"]
            for v in verts:
                v.co.x = v.co.x * 0.0042 + ox
                v.co.y = v.co.y * 0.018
                v.co.z = v.co.z * (pitch * 1.24) + zc
        # Стальной штифт-палец на стыке звена
        m_pin = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=8,
                                      radius1=0.0042, radius2=0.0042, depth=0.028)
        for v in m_pin["verts"]:
            # Поворот оси Z -> X
            ox, oy, oz = v.co.x, v.co.y, v.co.z
            v.co.x = oz
            v.co.y = oy
            v.co.z = ox + k * pitch

    return create_mesh_object(name, bm, mat_name=mat_name, col=col, parent=parent,
                              smooth=True, edge_split_deg=35.0, location=(x_pos, y_pos, z_start))


def _build_euro_pallet(col_pal, parent_sideshift):
    """
    Строит сверхдетализированную деревянную европаллету EPAL (1200×800×144 мм)
    с 5 верхними досками, 3 поперечинами, 9 шашками, 3 нижними полозами и клеймами EPAL.
    Вилы физически продеты точно в вилочные карманы под верхним настилом!
    """
    # Локальные координаты относительно Carriage_Sideshift_Pivot (мир: Y=0.445, Z=0.330)
    # Вилы: Z_world = 0.056 .. 0.098 -> z_local_fork_top = 0.098 - 0.330 = -0.232
    # Настоящая конструкция EPAL EUR-1 (1200x800x128 мм): 5 верхних досок опираются на 3 стрингера,
    # а вилы на X=±0.265 упираются снизу прямо в 5 верхних досок!
    z_top_board_bot = (S.Z_FORK_TOP - S.Z_MAST_PIVOT) - 0.001   # -0.233 (прямой контакт с вилами!)
    y_pal_c = (S.Y_FORK_BACK - S.Y_MAST_PIVOT) + 0.500          # +0.780 (Y_world = +0.825 .. +1.625)

    pal_root = make_empty("EuroPallet_EPAL_Root", location=(0.0, y_pal_c, z_top_board_bot),
                          col=col_pal, parent=parent_sideshift, size=0.08)

    # 5 продольных верхних досок настила (вдоль X, 1.20 м; Z_pal = 0.000 .. +0.024 -> лежат прямо на вилах!)
    deck_specs = [
        (-0.328, 0.144, "1"),
        (-0.168, 0.100, "2"),
        ( 0.000, 0.144, "3"),
        (+0.168, 0.100, "4"),
        (+0.328, 0.144, "5"),
    ]
    for dy, bw, tag in deck_specs:
        make_box(f"Pallet_TopBoard_{tag}", size=(1.200, bw, 0.024),
                 location=(0.0, dy, +0.012), bevel=0.002,
                 mat_name="pallet_wood", col=col_pal, parent=pal_root, box_uv_scale=1.1)

    # 3 поперечных стрингера (вдоль Y, 0.80 м; X = -0.527, 0.0, +0.527 — связывают все 5 верхних досок!)
    for xi, (xb, xtag) in enumerate(((-0.527, "L"), (0.0, "C"), (+0.527, "R"))):
        make_box(f"Pallet_StringerBoard_{xtag}", size=(0.145, 0.800, 0.022),
                 location=(xb, 0.0, -0.010), bevel=0.002,
                 mat_name="pallet_wood", col=col_pal, parent=pal_root, box_uv_scale=1.2)

    # 9 солидных деревянных кубиков-шашек (Z_pal = -0.074 .. -0.020 — высота 54 мм, чёткие клейма EPAL!)
    xs_blk = (-0.527, 0.0, +0.527)
    ys_blk = (-0.328, 0.0, +0.328)
    for xi, xb in enumerate(xs_blk):
        for yi, yb in enumerate(ys_blk):
            bw_x = 0.145
            bw_y = 0.144 if yi == 1 else 0.100
            make_box(f"Pallet_Block_{xi+1}_{yi+1}", size=(bw_x, bw_y, 0.056),
                     location=(xb, yb, -0.047), bevel=0.003,
                     mat_name="pallet_wood", col=col_pal, parent=pal_root, box_uv_scale=2.2)
            # Клейма EPAL на наружных боковых и передних шашках!
            if xi in (0, 2) and yi in (0, 2):
                sgn_x = -1 if xi == 0 else 1
                make_uv_plate(f"Pallet_EPAL_StampX_{xi}_{yi}", width=bw_y * 0.88, height=0.048, thickness=0.004,
                              facing="+X" if sgn_x > 0 else "-X",
                              location=(xb + sgn_x * (bw_x * 0.5 + 0.001), yb, -0.047),
                              mat_name="pallet_epal_stamp", col=col_pal, parent=pal_root)
            if yi == 2:
                make_uv_plate(f"Pallet_EPAL_StampF_{xi}", width=bw_x * 0.88, height=0.048, thickness=0.004,
                              facing="+Y", location=(xb, yb + bw_y * 0.5 + 0.001, -0.047),
                              mat_name="pallet_epal_stamp", col=col_pal, parent=pal_root)

    # 3 нижних полоза-лыжи (Z_pal = -0.094 .. -0.074 -> мир Z = 0.003 м над полом!)
    for xi, (xb, xtag) in enumerate(((-0.527, "L"), (0.0, "C"), (+0.527, "R"))):
        make_box(f"Pallet_BottomRunner_{xtag}", size=(0.145, 0.800, 0.022),
                 location=(xb, 0.0, -0.084), bevel=0.002,
                 mat_name="pallet_wood", col=col_pal, parent=pal_root, box_uv_scale=1.2)

    return pal_root


def build_mast_and_forks(root):
    """
    Собирает дуплекс-мачту со свободным ходом, цилиндры подъёма и наклона,
    роликовые шкивы, многозвенные цепи, шланги РВД, каретку бокового смещения,
    решётку груза, 2 кованые вилы и европаллету EPAL.
    Возвращает словарь пивотов для привязки драйверов в assemble.py.
    """
    col = get_or_create_collection("02_Duplex_Mast_Forks")
    col_pal = get_or_create_collection("10_Euro_Pallet_Load")

    # Главный пивот наклона мачты на переднем ведущем мосту (Y=+0.445, Z=0.330)
    mast_tilt = make_empty("Mast_Tilt_Pivot", location=(0.0, S.Y_MAST_PIVOT, S.Z_MAST_PIVOT),
                           col=col, parent=root, size=0.14)

    # Относительные Z-уровни внутри Mast_Tilt_Pivot (Z_pivot = 0.330)
    z_bot = S.Z_MAST_BOT - S.Z_MAST_PIVOT   # -0.165 (мир 0.165)
    z_top = S.Z_MAST_TOP - S.Z_MAST_PIVOT   # +1.790 (мир 2.120)

    # =========================================================================
    # 1. НАРУЖНАЯ НЕПОДВИЖНАЯ СЕКЦИЯ ДУПЛЕКС-МАЧТЫ (C-ШВЕЛЛЕРЫ + ТРАВЕРСЫ + ПРОУШИНЫ)
    # =========================================================================
    for sgn, side in ((-1, "L"), (1, "R")):
        xc = sgn * S.MAST_OUTER_HW
        _make_c_channel(
            f"Mast_OuterChannel_{side}", x_center=xc, y_center=+0.055,
            z_bot=z_bot, z_top=z_top, depth_y=0.145, width_x=0.068, flange_t=0.020,
            open_dir="+X" if sgn < 0 else "-X",
            mat_name="mast_graphite_steel", col=col, parent=mast_tilt
        )
        # Массивная нижняя проушина охвата балки переднего моста (физический стык с мостом!)
        make_box(f"Mast_AxleMountEar_{side}", size=(0.072, 0.175, 0.145),
                 location=(xc, -0.055, 0.0), bevel=0.010,
                 mat_name="chassis_cast_iron", col=col, parent=mast_tilt)
        make_cylinder(f"Mast_AxlePivotPin_{side}", radius=0.036, depth=0.095, segments=20, axis="X",
                      location=(xc, -0.110, 0.0), mat_name="machined_steel", col=col, parent=mast_tilt)
        # Проушина крепления гидроцилиндра наклона мачты (Z_local = +0.125 -> мир 0.455!)
        make_box(f"Mast_TiltClevis_{side}", size=(0.068, 0.085, 0.085),
                 location=(xc, -0.020, +0.125), bevel=0.008,
                 mat_name="mast_graphite_steel", col=col, parent=mast_tilt)
        make_cylinder(f"Mast_TiltClevisPin_{side}", radius=0.016, depth=0.085, segments=16, axis="X",
                      location=(xc, -0.045, +0.125), mat_name="machined_steel", col=col, parent=mast_tilt)

        # Направляющие стальные ролики наружной мачты (сверху в пазу C-швеллера!)
        make_cylinder(f"Mast_OuterTopRoller_{side}", radius=0.042, depth=0.034, segments=20, axis="X",
                      location=(sgn * (S.MAST_OUTER_HW - 0.028), +0.055, z_top - 0.085),
                      mat_name="forged_steel", col=col, parent=mast_tilt)

    # 4 силовые поперечные траверсы наружной мачты
    for ti, (zt, ht, dy) in enumerate([
        (z_bot + 0.065, 0.100, +0.030),
        (+0.125,        0.090, +0.015),
        (+0.920,        0.085, +0.010),
        (z_top - 0.045, 0.095, +0.025),
    ]):
        make_box(f"Mast_OuterCrossTie_{ti+1}", size=(S.MAST_OUTER_HW * 2.0 + 0.02, 0.042, ht),
                 location=(0.0, dy, zt), bevel=0.006,
                 mat_name="mast_graphite_steel", col=col, parent=mast_tilt)

    # 2 БОКОВЫХ ГИДРОЦИЛИНДРА ПОДЪЁМА (закреплены позади наружных швеллеров!)
    for sgn, side in ((-1, "L"), (1, "R")):
        xc_cyl = sgn * (S.MAST_OUTER_HW - 0.045)
        # Нижний коллектор-опора цилиндра на нижней траверсе
        make_box(f"Mast_SideCyl_Base_{side}", size=(0.085, 0.095, 0.075),
                 location=(xc_cyl, +0.015, z_bot + 0.065), bevel=0.006,
                 mat_name="chassis_cast_iron", col=col, parent=mast_tilt)
        # Гильза бокового гидроцилиндра подъёма (Ø64 мм)
        make_cylinder(f"Mast_SideCyl_Barrel_{side}", radius=0.032, depth=1.58, segments=22, axis="Z",
                      location=(xc_cyl, +0.005, z_bot + 0.87), bevel=0.005,
                      mat_name="mast_graphite_steel", col=col, parent=mast_tilt)
        # Верхняя хромированная гайка-букса сальника цилиндра
        make_cylinder(f"Mast_SideCyl_Gland_{side}", radius=0.037, depth=0.055, segments=18, axis="Z",
                      location=(xc_cyl, +0.005, z_bot + 1.66), bevel=0.005,
                      mat_name="machined_steel", col=col, parent=mast_tilt)
        # Стальная гидравлическая трубка питания цилиндра от центрального тройника
        pts_pipe = [
            (0.0, -0.020, z_bot + 0.08),
            (xc_cyl * 0.6, -0.025, z_bot + 0.08),
            (xc_cyl, -0.020, z_bot + 0.14),
            (xc_cyl, +0.005, z_bot + 0.14),
        ]
        make_tube_along_points(f"Mast_HydSupplyPipe_{side}", pts_pipe, radius=0.008, segments=10, samples=14,
                               mat_name="machined_steel", col=col, parent=mast_tilt)

    # Нижний гидравлический тройник-клапан обрыва магистрали + гибкая подводка к шасси
    make_box("Mast_HydManifold_Block", size=(0.10, 0.07, 0.07),
             location=(0.0, -0.025, z_bot + 0.08), bevel=0.006,
             mat_name="cast_aluminum", col=col, parent=mast_tilt)
    make_tube_along_points(
        "Mast_MainHydFeedHose",
        [(0.0, -0.025, z_bot + 0.08), (0.0, -0.14, z_bot + 0.08), (+0.08, -0.34, +0.06)],
        radius=0.013, segments=10, samples=16, mat_name="hydraulic_hose", col=col, parent=mast_tilt
    )

    # =========================================================================
    # 2. 2 НИЖНИХ ГИДРОЦИЛИНДРА НАКЛОНА МАЧТЫ (СОЕДИНЕНЫ С ШАССИ И МАЧТОЙ!)
    # =========================================================================
    tilt_rod_pivots = []
    for sgn, side in ((-1, "L"), (1, "R")):
        xc = sgn * S.MAST_OUTER_HW
        zt_w = S.Z_MAST_PIVOT + 0.125  # 0.455 м в мире!
        # Задняя проушина на монокок-раме шасси (Y = -0.04)
        make_box(f"TiltCyl_ChassisEar_{side}", size=(0.075, 0.090, 0.090),
                 location=(xc, -0.040, zt_w), bevel=0.006,
                 mat_name="chassis_cast_iron", col=col, parent=root)
        # Гильза гидроцилиндра наклона (Y = -0.03 .. +0.29)
        make_cylinder(f"TiltCyl_Barrel_{side}", radius=0.038, depth=0.33, segments=22, axis="Y",
                      location=(xc, +0.130, zt_w), bevel=0.006,
                      mat_name="mast_graphite_steel", col=col, parent=root)
        make_cylinder(f"TiltCyl_Gland_{side}", radius=0.042, depth=0.042, segments=18, axis="Y",
                      location=(xc, +0.295, zt_w), bevel=0.004,
                      mat_name="machined_steel", col=col, parent=root)
        # Хромированный шток (движется синхронно с наклоном мачты!)
        rpiv = make_empty(f"TiltCyl_RodPivot_{side}", location=(xc, +0.295, zt_w), col=col, parent=root, size=0.05)
        make_cylinder(f"TiltCyl_ChromeRod_{side}", radius=0.020, depth=0.22, segments=18, axis="Y",
                      location=(0.0, +0.020, 0.0), mat_name="hydraulic_chrome", col=col, parent=rpiv)
        # Резьбовая вилка штока, охватывающая палец на мачте (Y = +0.400)
        make_box(f"TiltCyl_RodEye_{side}", size=(0.052, 0.072, 0.062),
                 location=(0.0, +0.105, 0.0), bevel=0.006,
                 mat_name="forged_steel", col=col, parent=rpiv)
        # 2 гибких РВД шланга к цилиндру наклона
        make_tube_along_points(
            f"TiltCyl_HydHose_{side}",
            [(xc, +0.26, zt_w + 0.032), (xc * 0.85, +0.08, zt_w + 0.045), (xc * 0.72, -0.06, zt_w + 0.015)],
            radius=0.0085, segments=8, samples=14, mat_name="hydraulic_hose", col=col, parent=root
        )
        tilt_rod_pivots.append(rpiv)

    # =========================================================================
    # 3. ВНУТРЕННЯЯ ВЫДВИЖНАЯ СЕКЦИЯ МАЧТЫ (`Mast_Inner_Pivot`, ход +0.75 м!)
    # =========================================================================
    mast_inner = make_empty("Mast_Inner_Pivot", location=(0.0, 0.0, 0.0),
                            col=col, parent=mast_tilt, size=0.12)

    for sgn, side in ((-1, "L"), (1, "R")):
        xc_in = sgn * S.MAST_INNER_HW
        _make_c_channel(
            f"Mast_InnerChannel_{side}", x_center=xc_in, y_center=+0.085,
            z_bot=z_bot + 0.035, z_top=z_top - 0.015, depth_y=0.125, width_x=0.058, flange_t=0.018,
            open_dir="+X" if sgn < 0 else "-X",
            mat_name="mast_graphite_steel", col=col, parent=mast_inner
        )
        # Хромированный шток бокового гидроцилиндра подъёма (выдвигается вместе с внутренней рамой!)
        xc_cyl = sgn * (S.MAST_OUTER_HW - 0.045)
        make_cylinder(f"Mast_SideCyl_ChromeRod_{side}", radius=0.020, depth=1.52, segments=20, axis="Z",
                      location=(xc_cyl, +0.005, z_bot + 0.99), mat_name="hydraulic_chrome", col=col, parent=mast_inner)
        # Верхний кронштейн стыка хромированного штока с внутренней рамой мачты
        make_box(f"Mast_SideCyl_TopHead_{side}", size=(0.088, 0.110, 0.055),
                 location=(0.5 * (xc_cyl + xc_in), +0.045, z_top - 0.045), bevel=0.006,
                 mat_name="mast_graphite_steel", col=col, parent=mast_inner)

    # Поперечины внутренней рамы мачты (нижняя, средняя, верхняя)
    for ti, (zt, ht) in enumerate([(z_bot + 0.11, 0.085), (+0.78, 0.068), (z_top - 0.045, 0.082)]):
        make_box(f"Mast_InnerCrossTie_{ti+1}", size=(S.MAST_INNER_HW * 2.0 + 0.02, 0.045, ht),
                 location=(0.0, +0.045, zt), bevel=0.005,
                 mat_name="mast_graphite_steel", col=col, parent=mast_inner)

    # ЦЕНТРАЛЬНЫЙ ГИДРОЦИЛИНДР СВОБОДНОГО ХОДА (Free-Lift Center Cylinder, Ø92 мм!)
    # Прекрасно виден на 13_trunk_open.jpg и 04_all_6_open.jpg!
    make_box("Mast_CenterCyl_BasePlate", size=(0.16, 0.12, 0.055),
             location=(0.0, +0.085, z_bot + 0.11), bevel=0.006,
             mat_name="chassis_cast_iron", col=col, parent=mast_inner)
    make_cylinder("Mast_CenterCyl_Barrel", radius=0.046, depth=1.34, segments=26, axis="Z",
                  location=(0.0, +0.085, z_bot + 0.79), bevel=0.006,
                  mat_name="mast_graphite_steel", col=col, parent=mast_inner)
    make_cylinder("Mast_CenterCyl_Gland", radius=0.052, depth=0.058, segments=22, axis="Z",
                  location=(0.0, +0.085, z_bot + 1.46), bevel=0.005,
                  mat_name="machined_steel", col=col, parent=mast_inner)
    # Анкерный кронштейн задней ветви цепей прямо на корпусе центрального цилиндра (z = +0.420)!
    z_chain_anchor_inner = +0.420
    make_box("Mast_ChainAnchor_InnerBar", size=(0.38, 0.055, 0.048),
             location=(0.0, +0.040, z_chain_anchor_inner), bevel=0.005,
             mat_name="forged_steel", col=col, parent=mast_inner)

    # =========================================================================
    # 4. ГОЛОВКА ШТОКА ЦЕНТРАЛЬНОГО ЦИЛИНДРА + 2 РОЛИКОВЫХ ШКИВА + СТАЛЬНЫЕ ЦЕПИ!
    # =========================================================================
    # Двигается внутри Mast_Inner_Pivot ещё на +0.350 м (полиспаст 2:1 -> +0.700 м хода каретки!)
    freelift_piv = make_empty("Mast_FreeLift_Pivot", location=(0.0, 0.0, 0.0),
                              col=col, parent=mast_inner, size=0.10)
    z_sheave = +1.480  # высота оси цепных шкивов при u = 0 (мир Z = 1.810!)

    # Толстый хромированный шток центрального цилиндра свободного хода (Ø58 мм!)
    make_cylinder("Mast_CenterCyl_ChromeRod", radius=0.029, depth=0.92, segments=24, axis="Z",
                  location=(0.0, +0.085, z_sheave - 0.48), mat_name="hydraulic_chrome", col=col, parent=freelift_piv)
    # Массивная поперечная траверса-головка шкивов сверху центрального штока
    make_box("Mast_SheaveCrosshead", size=(0.38, 0.095, 0.075),
             location=(0.0, +0.085, z_sheave), bevel=0.008,
             mat_name="mast_graphite_steel", col=col, parent=freelift_piv)
    make_cylinder("Mast_SheaveAxleShaft", radius=0.018, depth=0.40, segments=18, axis="X",
                  location=(0.0, +0.085, z_sheave), mat_name="machined_steel", col=col, parent=freelift_piv)

    # 2 СТАЛЬНЫХ РОЛИКОВЫХ ШКИВА ЦЕПЕЙ + РОЛИК ГИДРОШЛАНГА + ЦЕПИ НА ШКИВАХ!
    chain_front_pivs = []
    chain_rear_pivs = []
    sheave_r = 0.056
    for sgn, side in ((-1, "L"), (1, "R")):
        x_ch = sgn * 0.145
        # Роликовый шкив с канавкой под цепь (2 фланца + центральный барабан)
        make_cylinder(f"Mast_ChainSheave_Core_{side}", radius=sheave_r - 0.012, depth=0.036, segments=26, axis="X",
                      location=(x_ch, +0.085, z_sheave), mat_name="machined_steel", col=col, parent=freelift_piv)
        for df, ftag in ((-0.018, "In"), (+0.018, "Out")):
            make_cylinder(f"Mast_ChainSheave_Flange_{side}_{ftag}", radius=sheave_r, depth=0.008, segments=26, axis="X",
                          location=(x_ch + df, +0.085, z_sheave), bevel=0.002,
                          mat_name="forged_steel", col=col, parent=freelift_piv)
        # Защитная стальная скоба поверх шкива (предотвращает соскакивание цепи)
        make_box(f"Mast_ChainSheave_Guard_{side}", size=(0.052, 0.13, 0.014),
                 location=(x_ch, +0.085, z_sheave + sheave_r + 0.014), bevel=0.002,
                 mat_name="safety_yellow", col=col, parent=freelift_piv)
        # Дуга цепи, огибающая верхнюю половину роликового шкива (180°)
        pts_arc = []
        for k in range(11):
            ang = math.pi * (k / 10.0)
            pts_arc.append((x_ch, +0.085 - (sheave_r - 0.004) * math.cos(ang),
                            z_sheave + (sheave_r - 0.004) * math.sin(ang)))
        make_tube_along_points(f"Mast_ChainArc_{side}", pts_arc, radius=0.013, segments=10, samples=18,
                               mat_name="chain_steel", col=col, parent=freelift_piv)

        # ЗАДНЯЯ ВЕТВЬ МНОГОЗВЕННОЙ ЦЕПИ (идёт от анкера на цилиндре вверх к заднему краю шкива!)
        # При u=0 длина = 1.480 - 0.420 = 1.060 м; при u=1 длина = 1.410 м!
        len_rear_0 = z_sheave - z_chain_anchor_inner  # 1.060
        cp_r = make_empty(f"Mast_ChainRear_Pivot_{side}",
                          location=(x_ch, +0.085 - (sheave_r - 0.004), z_chain_anchor_inner),
                          col=col, parent=mast_inner, size=0.04)
        _make_leaf_chain_segment(f"Mast_LeafChain_Rear_{side}", 0.0, 0.0, 0.0, len_rear_0, n_links=32,
                                 mat_name="chain_steel", col=col, parent=cp_r)
        chain_rear_pivs.append((cp_r, len_rear_0))

    # Направляющий ролик и гибкие РВД-шланги бокового смещения (сбоку справа от центрального цилиндра!)
    x_hose = +0.075
    make_cylinder("Mast_HosePulley", radius=0.044, depth=0.032, segments=22, axis="X",
                  location=(x_hose, +0.085, z_sheave), mat_name="trim_black_matte", col=col, parent=freelift_piv)
    hose_rear_piv = make_empty("Mast_HoseRear_Pivot", location=(x_hose, +0.045, z_chain_anchor_inner),
                               col=col, parent=mast_inner, size=0.03)
    make_cylinder("Mast_HydHose_Rear1", radius=0.0085, depth=z_sheave - z_chain_anchor_inner, segments=10, axis="Z",
                  location=(-0.008, 0.0, 0.5 * (z_sheave - z_chain_anchor_inner)),
                  mat_name="hydraulic_hose", col=col, parent=hose_rear_piv)
    make_cylinder("Mast_HydHose_Rear2", radius=0.0085, depth=z_sheave - z_chain_anchor_inner, segments=10, axis="Z",
                  location=(+0.008, 0.0, 0.5 * (z_sheave - z_chain_anchor_inner)),
                  mat_name="hydraulic_hose", col=col, parent=hose_rear_piv)
    pts_h_arc = [(x_hose, +0.085 - 0.040 * math.cos(math.pi * k / 10.0),
                  z_sheave + 0.040 * math.sin(math.pi * k / 10.0)) for k in range(11)]
    make_tube_along_points("Mast_HydHose_Arc", pts_h_arc, radius=0.010, segments=10, samples=16,
                           mat_name="hydraulic_hose", col=col, parent=freelift_piv)

    # =========================================================================
    # 5. КАРЕТКА ВИЛ FEM 2A (`Carriage_Lift_Pivot`, ход +1.45 м!) + БОКОВОЕ СМЕЩЕНИЕ!
    # =========================================================================
    carriage_lift = make_empty("Carriage_Lift_Pivot", location=(0.0, 0.0, 0.0),
                               col=col, parent=mast_tilt, size=0.12)

    z_car_anchor = +0.280  # высота анкера цепи на каретке при u = 0 (мир Z = 0.610)
    len_front_0 = z_sheave - z_car_anchor  # 1.200 м при u=0 -> 0.850 м при u=1!

    # Передние ветви цепей + передние ветви РВД-шлангов (идут от каретки вверх точно на шкивы!)
    for sgn, side in ((-1, "L"), (1, "R")):
        x_ch = sgn * 0.145
        # Резьбовой анкер натяжителя цепи на задней пластине каретки
        make_cylinder(f"Carriage_ChainAnchor_{side}", radius=0.013, depth=0.095, segments=14, axis="Z",
                      location=(x_ch, +0.085 + (sheave_r - 0.004), z_car_anchor - 0.035),
                      mat_name="machined_steel", col=col, parent=carriage_lift)
        cp_f = make_empty(f"Mast_ChainFront_Pivot_{side}",
                          location=(x_ch, +0.085 + (sheave_r - 0.004), z_car_anchor),
                          col=col, parent=carriage_lift, size=0.04)
        _make_leaf_chain_segment(f"Mast_LeafChain_Front_{side}", 0.0, 0.0, 0.0, len_front_0, n_links=36,
                                 mat_name="chain_steel", col=col, parent=cp_f)
        chain_front_pivs.append((cp_f, len_front_0))

    hose_front_piv = make_empty("Mast_HoseFront_Pivot",
                                location=(x_hose, +0.125, z_car_anchor),
                                col=col, parent=carriage_lift, size=0.03)
    make_cylinder("Mast_HydHose_Front1", radius=0.0085, depth=len_front_0, segments=10, axis="Z",
                  location=(-0.008, 0.0, 0.5 * len_front_0),
                  mat_name="hydraulic_hose", col=col, parent=hose_front_piv)
    make_cylinder("Mast_HydHose_Front2", radius=0.0085, depth=len_front_0, segments=10, axis="Z",
                  location=(+0.008, 0.0, 0.5 * len_front_0),
                  mat_name="hydraulic_hose", col=col, parent=hose_front_piv)

    # Неподвижная несущая рама каретки с 4 стальными опорными роликами внутри внутренней мачты!
    for sgn, side in ((-1, "L"), (1, "R")):
        make_box(f"Carriage_RollerPlate_{side}", size=(0.038, 0.105, 0.44),
                 location=(sgn * (S.MAST_INNER_HW - 0.030), +0.130, +0.06), bevel=0.005,
                 mat_name="mast_graphite_steel", col=col, parent=carriage_lift)
        for ri, dz_r in enumerate((-0.14, +0.24)):
            make_cylinder(f"Carriage_GuideRoller_{side}_{ri+1}", radius=0.044, depth=0.034, segments=20, axis="X",
                          location=(sgn * (S.MAST_INNER_HW - 0.010), +0.085, dz_r),
                          mat_name="forged_steel", col=col, parent=carriage_lift)

    # Верхняя и нижняя несущие балки неподвижной части каретки FEM 2A
    make_box("Carriage_BaseBar_Top", size=(0.94, 0.048, 0.085),
             location=(0.0, +0.165, +0.220), bevel=0.006,
             mat_name="mast_graphite_steel", col=col, parent=carriage_lift)
    make_box("Carriage_BaseBar_Bot", size=(0.94, 0.048, 0.075),
             location=(0.0, +0.165, -0.145), bevel=0.006,
             mat_name="mast_graphite_steel", col=col, parent=carriage_lift)
    # Анкерная перемычка для крепления цепей и гидроцилиндра бокового смещения
    make_box("Carriage_CenterWeb", size=(0.46, 0.052, 0.36),
             location=(0.0, +0.148, +0.045), bevel=0.006,
             mat_name="mast_graphite_steel", col=col, parent=carriage_lift)

    # ГОРИЗОНТАЛЬНЫЙ ГИДРОЦИЛИНДР БОКОВОГО СМЕЩЕНИЯ (SIDESHIFT CYLINDER) + ФИТИНГИ!
    make_cylinder("Sideshift_Cyl_Barrel", radius=0.028, depth=0.38, segments=20, axis="X",
                  location=(0.0, +0.195, +0.115), bevel=0.004,
                  mat_name="chassis_cast_iron", col=col, parent=carriage_lift)
    make_box("Sideshift_Cyl_Bracket", size=(0.08, 0.06, 0.075),
             location=(0.0, +0.180, +0.115), bevel=0.004,
             mat_name="mast_graphite_steel", col=col, parent=carriage_lift)
    # 2 бронзовых фитинга подключения шлангов к цилиндру бокового смещения
    for sgn, side in ((-1, "L"), (1, "R")):
        make_cylinder(f"Sideshift_Fitting_{side}", radius=0.010, depth=0.036, segments=12, axis="Z",
                      location=(sgn * 0.14, +0.195, +0.148), mat_name="hydraulic_bronze", col=col, parent=carriage_lift)
        make_tube_along_points(
            f"Sideshift_LinkHose_{side}",
            [(x_hose, +0.125, z_car_anchor), (sgn * 0.10, +0.165, +0.20), (sgn * 0.14, +0.195, +0.160)],
            radius=0.0075, segments=8, samples=12, mat_name="hydraulic_hose", col=col, parent=carriage_lift
        )

    # =========================================================================
    # 6. ПОДВИЖНАЯ РАМА БОКОВОГО СМЕЩЕНИЯ (`Carriage_Sideshift_Pivot`), РЕШЁТКА ГРУЗА И КОВАНЫЕ ВИЛЫ!
    # =========================================================================
    sideshift = make_empty("Carriage_Sideshift_Pivot", location=(0.0, 0.0, 0.0),
                           col=col, parent=carriage_lift, size=0.10)

    # Хромированный двухсторонний шток цилиндра бокового смещения (соединяет цилиндр с подвижной рамой!)
    make_cylinder("Sideshift_ChromeRod", radius=0.015, depth=0.68, segments=16, axis="X",
                  location=(0.0, +0.195, +0.115), mat_name="hydraulic_chrome", col=col, parent=sideshift)
    for sgn, side in ((-1, "L"), (1, "R")):
        make_box(f"Sideshift_RodAnchor_{side}", size=(0.038, 0.068, 0.070),
                 location=(sgn * 0.34, +0.205, +0.115), bevel=0.004,
                 mat_name="forged_steel", col=col, parent=sideshift)

    # Подвижные планки FEM 2A (верхняя с установочными пазами для вил и нижняя упорная!)
    make_box("Carriage_FEM2_TopBar", size=(1.04, 0.042, 0.072),
             location=(0.0, +0.220, +0.210), bevel=0.005,
             mat_name="mast_graphite_steel", col=col, parent=sideshift)
    make_box("Carriage_FEM2_BotBar", size=(1.04, 0.042, 0.068),
             location=(0.0, +0.220, -0.155), bevel=0.005,
             mat_name="mast_graphite_steel", col=col, parent=sideshift)
    for sgn, side in ((-1, "L"), (1, "R")):
        make_box(f"Carriage_FEM2_SidePlate_{side}", size=(0.036, 0.078, 0.44),
                 location=(sgn * 0.49, +0.200, +0.030), bevel=0.005,
                 mat_name="mast_graphite_steel", col=col, parent=sideshift)

    # ЗАЩИТНАЯ РЕШЁТКА ГРУЗА (LOAD BACKREST, H=0.84 м над кареткой, W=1.04 м!)
    # Боковые стойки, верхняя перекладина и 5 горизонтальных / 4 вертикальных стальных прутьев!
    z_lbr_bot = +0.220
    z_lbr_top = +1.040
    for sgn, side in ((-1, "L"), (1, "R")):
        make_box(f"LoadBackrest_Post_{side}", size=(0.036, 0.046, z_lbr_top - z_lbr_bot),
                 location=(sgn * 0.50, +0.225, 0.5 * (z_lbr_bot + z_lbr_top)), bevel=0.004,
                 mat_name="mast_graphite_steel", col=col, parent=sideshift)
    make_box("LoadBackrest_TopBar", size=(1.04, 0.046, 0.038),
             location=(0.0, +0.225, z_lbr_top), bevel=0.005,
             mat_name="mast_graphite_steel", col=col, parent=sideshift)
    # 5 горизонтальных защитных реек
    for k in range(5):
        zk = z_lbr_bot + 0.14 + k * 0.155
        make_box(f"LoadBackrest_HBar_{k+1}", size=(0.98, 0.022, 0.028),
                 location=(0.0, +0.225, zk), bevel=0.003,
                 mat_name="mast_graphite_steel", col=col, parent=sideshift)
    # 4 вертикальных защитных прутка решётки
    for k, xv in enumerate((-0.34, -0.115, +0.115, +0.34)):
        make_box(f"LoadBackrest_VBar_{k+1}", size=(0.020, 0.022, z_lbr_top - z_lbr_bot - 0.02),
                 location=(xv, +0.225, 0.5 * (z_lbr_bot + z_lbr_top)), bevel=0.002,
                 mat_name="mast_graphite_steel", col=col, parent=sideshift)

    # 2 КОВАНЫЕ СТАЛЬНЫЕ ВИЛЫ L-ПРОФИЛЯ (ISO 2330, длина рабочей лопасти 1.10 м!)
    # Локальные координаты в Mast_Tilt_Pivot: Y_fork_back = 0.725 - 0.445 = +0.280,
    # Y_fork_tip = 1.825 - 0.445 = +1.380, Z_fork_bot = 0.040 - 0.330 = -0.290!
    yf_back = S.Y_FORK_BACK - S.Y_MAST_PIVOT  # +0.280
    yf_tip  = S.Y_FORK_TIP  - S.Y_MAST_PIVOT  # +1.380 (1.380 - 0.280 = 1.100 м!)
    zf_bot  = S.Z_FORK_BOT  - S.Z_MAST_PIVOT  # -0.290
    zf_top  = S.Z_FORK_TOP  - S.Z_MAST_PIVOT  # -0.248 (толщина 42 мм!)

    # Точный кованый L-профиль вилы в плоскости (Y, Z): вертикальная спинка, усиленная пятка, конический носок!
    pts_fork = [
        (yf_back - 0.042, +0.245),          # верх задней грани спинки
        (yf_back,         +0.245),          # верх лицевой грани спинки
        (yf_back,         zf_top + 0.032),  # начало плавной галтели пяты
        (yf_back + 0.010, zf_top + 0.012),
        (yf_back + 0.032, zf_top),          # начало верхней горизонтальной рабочей грани
        (yf_tip,          zf_top - 0.002),  # верхняя грань кончика вилы
        (yf_tip,          zf_top - 0.016),  # заострённый носок вилы (14 мм)
        (yf_tip - 0.440,  zf_bot),          # начало нижнего конусного скоса
        (yf_back - 0.030, zf_bot),          # усиленная кованая пятка снизу
        (yf_back - 0.042, zf_bot + 0.025),  # скругление пятки сзади
    ]
    for sgn, side in ((-1, "L"), (1, "R")):
        xf = sgn * S.FORK_HALF_SP
        make_extruded_polygon_2d(
            f"Fork_ForgedBlade_{side}", pts_fork, depth=S.FORK_W, axis="X", bevel=0.004,
            location=(xf, 0.0, 0.0), mat_name="fork_forged_steel", col=col, parent=sideshift
        )
        # Потёртая полированная стальная накладка-фаска на кончике вилы (реалистичный рабочий блеск!)
        make_box(f"Fork_WornTip_{side}", size=(S.FORK_W - 0.004, 0.14, 0.004),
                 location=(xf, yf_tip - 0.075, zf_top - 0.001), bevel=0.001,
                 mat_name="fork_worn_tip", col=col, parent=sideshift)
        # Верхний и нижний кованые крюки захвата каретки FEM 2A
        make_box(f"Fork_TopHook_{side}", size=(S.FORK_W, 0.056, 0.068),
                 location=(xf, yf_back - 0.062, +0.215), bevel=0.005,
                 mat_name="fork_forged_steel", col=col, parent=sideshift)
        make_box(f"Fork_BotHook_{side}", size=(S.FORK_W, 0.056, 0.062),
                 location=(xf, yf_back - 0.062, -0.155), bevel=0.005,
                 mat_name="fork_forged_steel", col=col, parent=sideshift)
        # Пружинный стопорный рычажок фиксации положения вилы сверху крюка
        make_cylinder(f"Fork_LockPin_{side}", radius=0.010, depth=0.052, segments=12, axis="Z",
                      location=(xf, yf_back - 0.055, +0.268), mat_name="safety_yellow", col=col, parent=sideshift)

    # =========================================================================
    # 7. ДЕРЕВЯННАЯ ЕВРОПАЛЛЕТА EPAL (НА ВИЛАХ, ПОДНИМАЕТСЯ С КАРЕТКОЙ НА +1.45 м!)
    # =========================================================================
    _build_euro_pallet(col_pal, sideshift)

    return {
        "Mast_Tilt": mast_tilt,
        "Mast_Inner": mast_inner,
        "Mast_FreeLift": freelift_piv,
        "Carriage_Lift": carriage_lift,
        "Carriage_Sideshift": sideshift,
        "Tilt_Rods": tilt_rod_pivots,
        "Chains_Front": chain_front_pivs,
        "Chains_Rear": chain_rear_pivs,
        "Hose_Front": (hose_front_piv, len_front_0),
        "Hose_Rear": (hose_rear_piv, z_sheave - z_chain_anchor_inner),
    }
