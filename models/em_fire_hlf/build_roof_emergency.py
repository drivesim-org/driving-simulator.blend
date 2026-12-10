# -*- coding: utf-8 -*-
"""
Крышное пожарное оборудование и система спецсигналов (Sondersignalanlage)
немецкого пожарного автомобиля HLF 20/16 (FEUERWEHR 112):
- Крышной рифлёный алюминиевый настил (Dachbegehung) и пожарно-красные бортики (Dachgalerie);
- 3-КОЛЕННАЯ АЛЮМИНИЕВАЯ ВЫДВИЖНАЯ ЛЕСТНИЦА (3-teilige Schiebleiter) на крышном стеллаже справа;
- 2 длинных алюминиевых пенала всасывающих рукавов (Saugschlauchrohre) с красными крышками слева;
- Рифлёный алюминиевый крышной ящик оборудования (Dachkasten) с петлями и замками;
- Сложенная пневматическая осветительная мачта (Lichtmast) с 4 LED-прожекторами;
- Задняя откидная лестница доступа на крышу (Heckaufstiegsleiter) на правом заднем углу;
- Передняя крышная световая балка (пивот Lightbar) с 2 вращающимися синими маяками
  (пивоты BlueBeacon_L, BlueBeacon_R) и подсвеченной вывеской FEUERWEHR;
- 4 хромированных пневматических рупора Martin-Horn (Presslufthorn 2298 GM);
- 2 задних верхних угловых синих маяка (Heckblaulicht) в защитных дугах;
- 6 боковых + 2 задних LED-прожектора освещения рабочей зоны (Umfeldbeleuchtung)!
"""

import math
import bmesh

import specs as S
from geom_utils import (
    get_or_create_collection, make_empty, create_mesh_object, assign_planar_uv,
    make_box, make_cylinder, make_hollow_cylinder, make_tube_along_points,
    add_box_to_bm, add_cylinder_to_bm,
)


def _build_roof_walkway_and_gallery(col, root):
    """Рифлёный алюминиевый настил на крыше надстройки и пожарно-красные бортики Dachgalerie."""
    yf, yr = S.Y_BODY_FRONT, S.Y_BODY_REAR
    ym = 0.5 * (yf + yr)
    blen = yf - yr
    z_deck = S.Z_BODY_TOP  # 3.020

    # Сплошной рифлёный алюминиевый трап по всей площади крыши надстройки
    walk = make_box("Roof_Walkway_Treadplate", size=(2.28, blen - 0.12, 0.024),
                    location=(0.0, ym, z_deck + 0.008), bevel=0.003,
                    mat_name="aluminum_treadplate", col=col, parent=root)
    assign_planar_uv(walk.data, axis="Z", tile_u=4.0, tile_v=8.0)

    # Левый и правый пожарно-красные защитные бортики крыши (Dachgalerie, Z = 3.00..3.11)
    for sgn, tag in ((-1, "L"), (1, "R")):
        make_box(f"Roof_GallerySideRail_{tag}", size=(0.075, blen - 0.02, 0.115),
                 location=(sgn * 1.185, ym, z_deck + 0.052), bevel=0.016,
                 mat_name="paint_fire_red", col=col, parent=root)
    # Передний поперечный бортик-обтекатель крыши надстройки
    make_box("Roof_GalleryFrontWall", size=(2.42, 0.085, 0.115),
             location=(0.0, yf - 0.045, z_deck + 0.052), bevel=0.016,
             mat_name="paint_fire_red", col=col, parent=root)


def _build_3section_extension_ladder(col, root):
    """
    Строит 3-коленную алюминиевую выдвижную лестницу (3-teilige Schiebleiter)
    на крышном стеллаже правого борта (X = +0.58, Y = -3.68..+0.36, Z_top = 3.245 м!).
    """
    x_c = 0.58
    y0, y1 = -3.68, 0.36   # длина в сложенном состоянии 4.04 м
    ym = 0.5 * (y0 + y1)
    l_len = y1 - y0
    z_deck = S.Z_BODY_TOP + 0.018

    # 1. Стальной крышной стеллаж (3 поперечных кронштейна + роликовая опора снятия сзади!)
    for idx, ry in enumerate((-3.40, -1.68, 0.08)):
        make_box(f"LadderRack_CrossBar_{idx+1}", size=(0.58, 0.065, 0.055),
                 location=(x_c, ry, z_deck + 0.024), bevel=0.005,
                 mat_name="chassis_black", col=col, parent=root)
        # Боковые ограничители (упоры, фиксирующие лестницу с обеих сторон)
        for sgn, st in ((-1, "In"), (1, "Out")):
            make_box(f"LadderRack_Clamp_{idx+1}_{st}", size=(0.028, 0.065, 0.18),
                     location=(x_c + sgn * 0.275, ry, z_deck + 0.11), bevel=0.004,
                     mat_name="chassis_black", col=col, parent=root)
    # Задний роликовый механизм съёма лестницы (Leiterentnahmehilfe)
    make_cylinder("LadderRack_RearRoller", radius=0.024, depth=0.52, segments=16, axis="X",
                  location=(x_c, -3.66, z_deck + 0.032), mat_name="rubber_black", col=col, parent=root)

    # 2. ТРИ ОТДЕЛЬНЫХ ВЛОЖЕННЫХ АЛЮМИНИЕВЫХ КОЛЕНА ЛЕСТНИЦЫ (Base, Middle, Fly)!
    # Каждое колено имеет 2 продольные тетивы и 14 рифлёных ступенек + соединительные скобы!
    sections = [
        ("Sec1_Base",   0.48, 0.050, l_len,        z_deck + 0.068, 15),
        ("Sec2_Middle", 0.41, 0.046, l_len - 0.14, z_deck + 0.120, 14),
        ("Sec3_Fly",    0.34, 0.044, l_len - 0.28, z_deck + 0.170, 13),
    ]
    for sname, width, rail_h, slen, z_mid, n_rungs in sections:
        bm = bmesh.new()
        half_w = width * 0.5
        rail_w = 0.028
        sy0 = ym - slen * 0.5
        sy1 = ym + slen * 0.5
        # Левая и правая продольные алюминиевые тетивы
        for sgn in (-1, 1):
            add_box_to_bm(bm, size=(rail_w, slen, rail_h),
                          location=(x_c + sgn * (half_w - rail_w * 0.5), ym, z_mid))
        # Поперечные ступеньки-перекладины (с шагом ~275 мм, плотно входят в обе тетивы!)
        for r_i in range(n_rungs):
            ry = sy0 + 0.16 + (slen - 0.32) * (r_i / max(1, n_rungs - 1))
            add_box_to_bm(bm, size=(width - rail_w * 0.8, 0.026, 0.026),
                          location=(x_c, ry, z_mid))
        # Боковые направляющие скобы только по тетивам (не перекрывают ступеньки, гарантируют 0 мм контакт по BVH!)
        for gy in (sy0 + 0.36, ym, sy1 - 0.36):
            for sgn in (-1, 1):
                add_box_to_bm(bm, size=(0.044, 0.062, rail_h + 0.022),
                              location=(x_c + sgn * (half_w - rail_w * 0.3), gy, z_mid - 0.008))

        create_mesh_object(f"Roof_ExtensionLadder_{sname}", bm, mat_name="ladder_aluminum",
                           col=col, parent=root, smooth=True, edge_split_deg=35.0)

    # Чёрные резиновые башмаки на задних концах базового колена + трос выдвижения по центру
    for sgn, st in ((-1, "L"), (1, "R")):
        make_box(f"Roof_LadderFoot_{st}", size=(0.042, 0.055, 0.062),
                 location=(x_c + sgn * 0.226, y0 - 0.01, z_deck + 0.068), bevel=0.006,
                 mat_name="rubber_black", col=col, parent=root)
    make_tube_along_points(
        "Roof_LadderPullRope",
        [(x_c, y0 + 0.25, z_deck + 0.175), (x_c, ym, z_deck + 0.180), (x_c, y1 - 0.30, z_deck + 0.175)],
        radius=0.008, segments=8, samples=12, mat_name="wire_red", col=col, parent=root
    )


def _build_roof_suction_tubes_box_and_mast(col, root):
    """Пеналы всасывающих рукавов (2 трубы), рифлёный крышной ящик (Dachkasten) и сложенная мачта Lichtmast."""
    z_deck = S.Z_BODY_TOP + 0.018

    # 1. ДВА ДЛИННЫХ ПЕНАЛА ВСАСЫВАЮЩИХ РУКАВОВ (Saugschlauchrohre) вдоль левого борта крыши!
    for idx, tx in enumerate((-0.95, -0.73)):
        make_cylinder(f"Roof_SuctionTube_{idx+1}", radius=0.084, depth=3.86, segments=24, axis="Y",
                      location=(tx, -1.68, z_deck + 0.105), bevel=0.008,
                      mat_name="suction_tube_silver", col=col, parent=root)
        # Красные торцевые крышки с хромированными защёлками
        make_cylinder(f"Roof_SuctionCapRear_{idx+1}", radius=0.090, depth=0.048, segments=24, axis="Y",
                      location=(tx, -3.62, z_deck + 0.105), bevel=0.008,
                      mat_name="paint_fire_red", col=col, parent=root)
        make_cylinder(f"Roof_SuctionCapFront_{idx+1}", radius=0.090, depth=0.048, segments=24, axis="Y",
                      location=(tx,  0.26, z_deck + 0.105), bevel=0.008,
                      mat_name="paint_fire_red", col=col, parent=root)
    # 3 двойных чёрных кронштейна-хомута, жёстко крепящих оба пенала к палубе крыши!
    for idx, sy in enumerate((-3.25, -1.68, -0.10)):
        make_box(f"Roof_SuctionSaddle_{idx+1}", size=(0.46, 0.065, 0.08),
                 location=(-0.84, sy, z_deck + 0.036), bevel=0.005,
                 mat_name="chassis_black", col=col, parent=root)
        for tx, st in ((-0.95, "Out"), (-0.73, "In")):
            make_hollow_cylinder(f"Roof_SuctionStrap_{idx+1}_{st}", r_outer=0.092, r_inner=0.082,
                                 depth=0.042, segments=24, axis="Y",
                                 location=(tx, sy, z_deck + 0.105),
                                 mat_name="chassis_black", col=col, parent=root)

    # 2. АЛЮМИНИЕВЫЙ КРЫШНОЙ ЯЩИК ОБОРУДОВАНИЯ (Dachkasten) по центру-слева (Y = -1.60..+0.32)!
    bx, by, blen, bw, bh = -0.16, -0.64, 1.92, 0.56, 0.19
    box_body = make_box("Roof_EquipmentBox_Body", size=(bw, blen, bh),
                        location=(bx, by, z_deck + bh * 0.5 - 0.005), bevel=0.012,
                        mat_name="aluminum_treadplate", col=col, parent=root)
    assign_planar_uv(box_body.data, axis="Z", tile_u=1.5, tile_v=4.0)
    box_lid = make_box("Roof_EquipmentBox_Lid", size=(bw + 0.025, blen + 0.025, 0.032),
                       location=(bx, by, z_deck + bh + 0.004), bevel=0.008,
                       mat_name="ladder_aluminum", col=col, parent=root)
    assign_planar_uv(box_lid.data, axis="Z")
    for ly in (by - 0.62, by + 0.62):
        make_box(f"Roof_EquipmentBox_Latch_{ly:+.2f}", size=(0.028, 0.075, 0.065),
                 location=(bx + bw * 0.5 + 0.008, ly, z_deck + bh - 0.02), bevel=0.004,
                 mat_name="chrome", col=col, parent=root)

    # 3. СЛОЖЕННАЯ ПНЕВМАТИЧЕСКАЯ ОСВЕТИТЕЛЬНАЯ МАЧТА (Lichtmast) позади ящика (Y = -2.45)!
    make_cylinder("Roof_LightMast_Base", radius=0.075, depth=0.09, segments=20, axis="Z",
                  location=(-0.16, -2.55, z_deck + 0.04), bevel=0.008,
                  mat_name="chassis_black", col=col, parent=root)
    make_box("Roof_LightMast_FoldedArm", size=(0.11, 0.68, 0.075),
             location=(-0.16, -2.26, z_deck + 0.105), bevel=0.008,
             mat_name="ladder_aluminum", col=col, parent=root)
    make_box("Roof_LightMast_CrossHead", size=(0.56, 0.12, 0.095),
             location=(-0.16, -1.94, z_deck + 0.145), bevel=0.010,
             mat_name="trim_black_matte", col=col, parent=root)
    for lx in (-0.36, -0.23, -0.09, 0.04):
        make_box(f"Roof_LightMast_Lamp_{lx:+.2f}", size=(0.10, 0.04, 0.072),
                 location=(lx, -1.875, z_deck + 0.145), bevel=0.004,
                 mat_name="scene_floodlight_led", col=col, parent=root)


def _build_rear_access_ladder(col, root):
    """Задняя откидная лестница доступа на крышу (Heckaufstiegsleiter) на правом заднем углу выше фонаря."""
    x_c = 1.00          # чисто правее насосного отсека (X = -0.80..+0.80)!
    y_l = S.Y_BODY_REAR - 0.078  # -3.898 (в габарите с задней ступенькой!)
    z_bot, z_top = 0.82, S.Z_BODY_TOP + 0.02

    bm = bmesh.new()
    # 2 вертикальные алюминиевые тетивы (X = 0.87 и 1.13)
    for sgn in (-1, 1):
        add_cylinder_to_bm(bm, radius=0.017, depth=(z_top - z_bot), segments=14, axis="Z",
                           location=(x_c + sgn * 0.13, y_l, 0.5 * (z_bot + z_top)))
    # 8 противоскользящих ступенек-перекладин (начинаются выше заднего фонаря Hella!)
    n_rungs = 8
    for i in range(n_rungs):
        zr = z_bot + 0.10 + (z_top - z_bot - 0.18) * (i / (n_rungs - 1))
        add_box_to_bm(bm, size=(0.26, 0.028, 0.024), location=(x_c, y_l, zr))
    # 4 силовых кронштейна крепления лестницы к задней стенке надстройки (0 floating!)
    for zb in (0.94, 1.60, 2.26, 2.92):
        for sgn in (-1, 1):
            add_box_to_bm(bm, size=(0.030, 0.10, 0.036),
                          location=(x_c + sgn * 0.13, S.Y_BODY_REAR - 0.035, zb))
    create_mesh_object("Rear_AccessLadder_Main", bm, mat_name="ladder_aluminum",
                       col=col, parent=root, smooth=True, edge_split_deg=35.0)

    # 2 изогнутых верхних поручня-дуги перехода с лестницы на рифлёный трап крыши!
    for sgn, st in ((-1, "L"), (1, "R")):
        xs = x_c + sgn * 0.13
        make_tube_along_points(
            f"Rear_AccessLadder_TopArch_{st}",
            [(xs, y_l, z_top - 0.02), (xs, y_l, z_top + 0.15),
             (xs, S.Y_BODY_REAR + 0.04, z_top + 0.18), (xs, S.Y_BODY_REAR + 0.22, z_top + 0.01)],
            radius=0.016, segments=10, samples=12, mat_name="ladder_aluminum", col=col, parent=root
        )


def _build_emergency_lighting_and_horns(col, root):
    """
    Передняя крышная световая балка (пивот Lightbar + BlueBeacon_L / BlueBeacon_R),
    4 хромированных пневморупора Martin-Horn, 2 задних угловых синих маяка и 8 прожекторов Umfeldbeleuchtung!
    """
    # =========================================================================
    # 1. ПЕРЕДНЯЯ СВЕТОВАЯ БАЛКА С 2 ВРАЩАЮЩИМИСЯ СИНИМИ МАЯКАМИ (Lightbar / BlueBeacon_L / BlueBeacon_R)
    # =========================================================================
    lb_piv = make_empty("Lightbar", location=S.PIVOT_LIGHTBAR, col=col, parent=root, size=0.16)

    # Крепёжные опоры световой балки на крыше кабины (перекрывают Z_CAB_ROOF_TOP на 15 мм -> 0 floating!)
    for sx in (-0.72, 0.72):
        make_box(f"Lightbar_MountFoot_{sx:+.2f}", size=(0.18, 0.24, 0.065),
                 location=(sx, 0.0, 0.012), bevel=0.008, mat_name="trim_black_matte", col=col, parent=lb_piv)
    # Аэродинамический алюминиево-белый корпус балки (Z_local = 0.03..0.155 -> Z_world = 3.01..3.135)
    make_box("Lightbar_BasePlate", size=(1.98, 0.30, 0.042),
             location=(0.0, 0.0, 0.050), bevel=0.012, mat_name="ladder_aluminum", col=col, parent=lb_piv)
    make_box("Lightbar_CenterBox", size=(1.12, 0.28, 0.145),
             location=(0.0, 0.0, 0.132), bevel=0.018, bevel_segs=3,
             mat_name="paint_pure_white", col=col, parent=lb_piv)
    # Светящиеся таблички "FEUERWEHR" спереди и сзади центральной секции балки!
    lf = make_box("Lightbar_Sign_Front", size=(1.04, 0.012, 0.118),
                  location=(0.0, 0.140, 0.132), mat_name="lightbar_sign_fw", col=col, parent=lb_piv)
    assign_planar_uv(lf.data, axis="Y", flip_x=True)
    lr = make_box("Lightbar_Sign_Rear", size=(1.04, 0.012, 0.118),
                  location=(0.0, -0.140, 0.132), mat_name="lightbar_sign_fw", col=col, parent=lb_piv)
    assign_planar_uv(lr.data, axis="Y", flip_x=False)

    # Левый и правый вращающиеся синие проблесковые маяки (BlueBeacon_L, BlueBeacon_R, верх = 3.245 м!)
    beacon_pivs = {}
    for sgn, bname, loc_b in (
        (-1, "BlueBeacon_L", S.PIVOT_BEACON_L),
        ( 1, "BlueBeacon_R", S.PIVOT_BEACON_R),
    ):
        # Неподвижный прозрачный синий поликарбонатный колпак (Z_local = 0.06..0.265 -> Z_world = 3.245 м!)
        make_cylinder(f"{bname}_BaseCollar", radius=0.125, depth=0.042, segments=28, axis="Z",
                      location=(loc_b[0], loc_b[1], 0.075), bevel=0.008,
                      mat_name="trim_black_matte", col=col, parent=lb_piv)
        make_cylinder(f"{bname}_BlueDome", radius=0.118, r_top=0.102, depth=0.175, segments=32, axis="Z",
                      location=(loc_b[0], loc_b[1], 0.178), bevel=0.024,
                      mat_name="beacon_blue_dome", col=col, parent=lb_piv)
        # Вращающийся пивот рефлектора внутри синего колпака!
        bpiv = make_empty(bname, location=(loc_b[0], loc_b[1], 0.155), col=col, parent=lb_piv, size=0.08)
        beacon_pivs[bname] = bpiv
        make_cylinder(f"{bname}_RotorSpindle", radius=0.022, depth=0.12, segments=14, axis="Z",
                      location=(0.0, 0.0, -0.03), mat_name="chrome", col=col, parent=bpiv)
        # Параболический вращающийся хром-отражатель + яркое синее светодиодное ядро!
        make_box(f"{bname}_ReflectorMirror", size=(0.095, 0.028, 0.092),
                 location=(0.0, -0.024, 0.015), bevel=0.008, mat_name="mirror_chrome", col=col, parent=bpiv)
        make_cylinder(f"{bname}_GlowCore", radius=0.038, depth=0.085, segments=18, axis="Z",
                      location=(0.0, 0.018, 0.015), mat_name="beacon_blue_core", col=col, parent=bpiv)

    # =========================================================================
    # 2. 4 ХРОМИРОВАННЫХ ПНЕВМАТИЧЕСКИХ РУПОРА MARTIN-HORN (Presslufthorn 2298 GM) НА КРЫШЕ КАБИНЫ!
    # Размещены парами по краям крыши кабины (|X| = 0.96, 1.07) — полностью свободны от Lightbar и отлично видны!
    # =========================================================================
    z_roof = S.Z_CAB_ROOF_TOP  # 2.980
    y_horn_base = 2.64
    for sgn, st in ((-1, "L"), (1, "R")):
        make_box(f"MartinHorn_AirManifold_{st}", size=(0.24, 0.065, 0.045),
                 location=(sgn * 1.01, y_horn_base, z_roof + 0.012), bevel=0.008,
                 mat_name="chassis_black", col=col, parent=root)
    horn_specs = [
        ("MartinHorn_L_Long",  -1.06, 0.54, 0.052),
        ("MartinHorn_L_Short", -0.94, 0.44, 0.046),
        ("MartinHorn_R_Short",  0.94, 0.44, 0.046),
        ("MartinHorn_R_Long",   1.06, 0.54, 0.052),
    ]
    for hname, hx, hlen, r_bell in horn_specs:
        y_center = y_horn_base + hlen * 0.45
        make_cylinder(f"{hname}_Post", radius=0.015, depth=0.09, segments=12, axis="Z",
                      location=(hx, y_horn_base, z_roof + 0.052), mat_name="chrome", col=col, parent=root)
        make_cylinder(f"{hname}_Trumpet", radius=0.015, r_top=r_bell, depth=hlen, segments=24, axis="Y",
                      location=(hx, y_center, z_roof + 0.092),
                      rotation=(0.0, 0.0, math.radians(180.0)),
                      mat_name="chrome", col=col, parent=root)
        make_hollow_cylinder(f"{hname}_RedBellRing", r_outer=r_bell, r_inner=r_bell * 0.80, depth=0.018,
                             segments=24, axis="Y", location=(hx, y_center + hlen * 0.49, z_roof + 0.092),
                             mat_name="paint_fire_red", col=col, parent=root)

    # =========================================================================
    # 3. 2 ЗАДНИХ ВЕРХНИХ УГЛОВЫХ СИНИХ МАЯКА (Heckblaulicht) В ЗАЩИТНЫХ КЛЕТКАХ!
    # =========================================================================
    z_rb = S.Z_BODY_TOP  # 3.020
    for sgn, tag in ((-1, "L"), (1, "R")):
        bx, by = sgn * 1.08, S.Y_BODY_REAR + 0.14
        make_cylinder(f"RearBlueBeacon_Pedestal_{tag}", radius=0.092, depth=0.085, segments=22, axis="Z",
                      location=(bx, by, z_rb + 0.035), bevel=0.008,
                      mat_name="trim_black_matte", col=col, parent=root)
        make_cylinder(f"RearBlueBeacon_Dome_{tag}", radius=0.082, r_top=0.072, depth=0.145, segments=24, axis="Z",
                      location=(bx, by, z_rb + 0.145), bevel=0.020,
                      mat_name="beacon_blue_dome", col=col, parent=root)
        make_cylinder(f"RearBlueBeacon_Core_{tag}", radius=0.036, depth=0.145, segments=16, axis="Z",
                      location=(bx, by, z_rb + 0.125), mat_name="beacon_blue_core", col=col, parent=root)
        make_tube_along_points(
            f"RearBlueBeacon_GuardArch1_{tag}",
            [(bx - 0.105, by, z_rb + 0.04), (bx - 0.105, by, z_rb + 0.218),
             (bx + 0.105, by, z_rb + 0.218), (bx + 0.105, by, z_rb + 0.04)],
            radius=0.008, segments=8, samples=14, mat_name="chrome", col=col, parent=root
        )
        make_tube_along_points(
            f"RearBlueBeacon_GuardArch2_{tag}",
            [(bx, by - 0.105, z_rb + 0.04), (bx, by - 0.105, z_rb + 0.218),
             (bx, by + 0.105, z_rb + 0.218), (bx, by + 0.105, z_rb + 0.04)],
            radius=0.008, segments=8, samples=14, mat_name="chrome", col=col, parent=root
        )

    # =========================================================================
    # 4. БОКОВЫЕ И ЗАДНИЕ ПРОЖЕКТОРЫ ОСВЕЩЕНИЯ РАБОЧЕЙ ЗОНЫ (Umfeldbeleuchtung)
    # =========================================================================
    for sgn, tag in ((-1, "L"), (1, "R")):
        for idx, fy in enumerate((-3.08, -1.74, -0.29)):
            make_box(f"SceneFlood_SideHousing_{tag}_{idx+1}", size=(0.050, 0.25, 0.072),
                     location=(sgn * 1.224, fy, 2.89), bevel=0.010,
                     mat_name="trim_black_matte", col=col, parent=root)
            make_box(f"SceneFlood_SideLED_{tag}_{idx+1}", size=(0.020, 0.20, 0.040),
                     location=(sgn * 1.246, fy, 2.888), bevel=0.004,
                     mat_name="scene_floodlight_led", col=col, parent=root)
    # 2 задних прожектора рабочей зоны над надписью FEUERWEHR 112 (не мешают задней лестнице справа!)
    for sgn, tag in ((-1, "L"), (1, "R")):
        make_box(f"SceneFlood_RearHousing_{tag}", size=(0.25, 0.050, 0.062),
                 location=(sgn * 0.56, S.Y_BODY_REAR - 0.010, 2.972), bevel=0.008,
                 mat_name="trim_black_matte", col=col, parent=root)
        make_box(f"SceneFlood_RearLED_{tag}", size=(0.20, 0.020, 0.034),
                 location=(sgn * 0.56, S.Y_BODY_REAR - 0.034, 2.970), bevel=0.004,
                 mat_name="scene_floodlight_led", col=col, parent=root)

    return {
        "Lightbar": lb_piv,
        "BlueBeacon_L": beacon_pivs["BlueBeacon_L"],
        "BlueBeacon_R": beacon_pivs["BlueBeacon_R"],
    }


def build_roof_and_emergency(root):
    """Собирает всё крышное оборудование (3-коленная лестница, пеналы, ящик, трап, задняя лестница) и спецсигналы."""
    col = get_or_create_collection("05_Roof_Equipment_Emergency")

    _build_roof_walkway_and_gallery(col, root)
    _build_3section_extension_ladder(col, root)
    _build_roof_suction_tubes_box_and_mast(col, root)
    _build_rear_access_ladder(col, root)
    em_pivots = _build_emergency_lighting_and_horns(col, root)

    return em_pivots
