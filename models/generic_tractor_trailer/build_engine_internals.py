# -*- coding: utf-8 -*-
"""
Продольный рядный 4-цилиндровый тракторный турбодизель 4.5L (110 л.с., Ø106 x 127 мм)
для `generic_tractor_trailer` (учебный разрез 15_engine_cutaway.jpg + открытый капот 14_engine_bay.jpg):
- массивный чугунный блок цилиндров (разделён на левую и правую стенки для чистого cutaway-разреза!),
  глубокий масляный поддон, передняя крышка ГРМ и задний кожух маховика;
- кованый 4-цилиндровый коленвал (драйвер engine_crank_deg вокруг оси Y!) с 5 коренными шейками,
  4 шатунными шейками (0°, 180°, 180°, 0°), 8 противовесами, передним шкивом и маховиком Ø360 мм;
- 4 мокрые чугунные гильзы, 4 алюминиевых поршня Ø106 мм с 3 кольцами, 4 кованых шатуна;
- нижний распредвал с 8 кулачками, шестерни ГРМ (КВ -> промежуточная -> РВ + привод ТНВД!),
  8 штанг толкателей, ГБЦ, 8 клапанов с пружинами, коромысла и оребрённая крышка DRIVESIM AGRI 4.5L;
- РЯДНЫЙ 4-ПЛУНЖЕРНЫЙ ТНВД BOSCH на левой стороне блока с регулятором и 4 стальными трубками ВД к форсункам!
"""

import math
from mathutils import Vector

import specs as S
from geom_utils import (
    get_or_create_collection, make_empty, assign_planar_uv,
    make_box, make_cylinder, make_hollow_cylinder, make_coil_spring,
    make_helical_gear, make_rod, make_tube_along_points, make_uv_plate,
)


def build_engine_internals(root):
    """Строит продольный рядный 4-цилиндровый тракторный турбодизель 4.5L."""
    col = get_or_create_collection("06_Engine_45L_Diesel")
    eng_root = make_empty("Engine_45L_Root", location=(0.0, S.Y_ENG_CENTER, S.Z_CRANK_AXIS),
                          col=col, parent=root, size=0.14)
    # Коленвал вращается вокруг локальной оси Y (продольный дизель!)
    crank_piv = make_empty("Engine_Crankshaft_Pivot", location=(0.0, 0.0, 0.0),
                           col=col, parent=eng_root, size=0.12)

    y_cyls = [yc - S.Y_ENG_CENTER for yc in S.Y_CYL_LIST]  # [+0.315, +0.105, -0.105, -0.315]
    r_crank = S.CYL_STROKE * 0.5                           # 0.0635 м
    rod_len = 0.215                                        # длина шатуна
    r_piston = S.CYL_BORE * 0.5                            # 0.053 м (Ø106 мм)

    # =========================================================================
    # 1. КОЛЕНВАЛ 4-ЦИЛИНДРОВОГО ДИЗЕЛЯ (5 коренных + 4 шатунных, фазы 0°, 180°, 180°, 0°!)
    # =========================================================================
    make_cylinder("Crank_MainShaft", radius=0.042, depth=0.92, segments=26, axis="Y",
                  location=(0.0, 0.0, 0.0), mat_name="machined_steel", col=col, parent=crank_piv)
    for i, ym in enumerate((0.42, 0.21, 0.0, -0.21, -0.42)):
        make_cylinder(f"Crank_MainJournal_{i+1}", radius=0.052, depth=0.040, segments=22, axis="Y",
                      location=(0.0, ym, 0.0), mat_name="machined_steel", col=col, parent=crank_piv)
        make_box(f"Engine_MainCap_{i+1}", size=(0.15, 0.044, 0.11),
                 location=(0.0, ym, -0.052), bevel=0.005,
                 mat_name="cast_iron_block", col=col, parent=eng_root)

    # Фазы шатунных шеек с поворотом на +30° для наглядного положения всех 4 поршней на cutaway!
    phases_deg = [30.0, 210.0, 210.0, 30.0]
    for ci, (yc, ph_deg) in enumerate(zip(y_cyls, phases_deg)):
        ang = math.radians(ph_deg)
        px = r_crank * math.sin(ang)
        pz = r_crank * math.cos(ang)
        make_cylinder(f"Crank_Pin_{ci+1}", radius=0.036, depth=0.068, segments=20, axis="Y",
                      location=(px, yc, pz), mat_name="machined_steel", col=col, parent=crank_piv)
        for dy_w, wtag in ((-0.052, "R"), (0.052, "F")):
            make_box(f"Crank_Web_{ci+1}_{wtag}", size=(0.115, 0.024, 0.195),
                     location=(-px * 0.22, yc + dy_w, -pz * 0.22),
                     rotation=(0.0, ang, 0.0), bevel=0.010,
                     mat_name="forged_steel", col=col, parent=crank_piv)

    # Передняя шестерня ГРМ на коленвале + шкив ремня вентилятора/генератора + задний маховик Ø360 мм!
    make_helical_gear("Crank_TimingGear", teeth=24, pitch_radius=0.056, width=0.026, bore_radius=0.035,
                      helix_deg=16.0, axis="Y", location=(0.0, 0.455, 0.0),
                      mat_name="machined_steel", col=col, parent=crank_piv)
    make_cylinder("Crank_FrontPulley", radius=0.095, depth=0.048, segments=28, axis="Y",
                  location=(0.0, 0.515, 0.0), bevel=0.006, mat_name="forged_steel", col=col, parent=crank_piv)
    make_cylinder("Engine_Flywheel_360mm", radius=0.180, depth=0.046, segments=36, axis="Y",
                  location=(0.0, -0.475, 0.0), bevel=0.006, mat_name="forged_steel", col=col, parent=crank_piv)
    make_helical_gear("Engine_Flywheel_RingGear", teeth=56, pitch_radius=0.184, width=0.018, bore_radius=0.168,
                      helix_deg=0.0, axis="Y", location=(0.0, -0.468, 0.0),
                      mat_name="machined_steel", col=col, parent=crank_piv)

    # =========================================================================
    # 2. ШЕСТЕРЕНЧАТЫЙ ПРИВОД ГРМ + РАСПРЕДВАЛ + 4 ПОРШНЯ + 4 ШАТУНА + КЛАПАНЫ!
    # =========================================================================
    # Нижний распредвал в блоке справа (+X = +0.105, Z = +0.115) — классический нижневальный тракторный дизель OHV!
    make_cylinder("Engine_Camshaft", radius=0.022, depth=0.88, segments=18, axis="Y",
                  location=(0.105, 0.02, 0.115), mat_name="machined_steel", col=col, parent=eng_root)
    # Шестерни ГРМ спереди (КВ -> Промежуточная -> Распредвал + Привод ТНВД слева!)
    make_helical_gear("TimingGear_Idler", teeth=32, pitch_radius=0.072, width=0.024, bore_radius=0.020,
                      helix_deg=-16.0, axis="Y", location=(0.048, 0.455, 0.118),
                      mat_name="synchro_bronze", col=col, parent=eng_root)
    make_helical_gear("TimingGear_Camshaft", teeth=42, pitch_radius=0.092, width=0.024, bore_radius=0.022,
                      helix_deg=16.0, axis="Y", location=(0.105, 0.455, 0.115),
                      mat_name="machined_steel", col=col, parent=eng_root)
    make_helical_gear("TimingGear_BoschPump", teeth=38, pitch_radius=0.082, width=0.024, bore_radius=0.018,
                      helix_deg=16.0, axis="Y", location=(-0.115, 0.455, 0.135),
                      mat_name="machined_steel", col=col, parent=eng_root)

    # 4 ЦИЛИНДРА: ГИЛЬЗЫ (скрываются на cutaway!), ПОРШНИ, КОЛЬЦА, ШАТУНЫ, КУЛАЧКИ, ШТАНГИ, КЛАПАНЫ, КОРОМЫСЛА!
    for ci, (yc, ph_deg) in enumerate(zip(y_cyls, phases_deg)):
        ang = math.radians(ph_deg)
        pin_pos = Vector((r_crank * math.sin(ang), yc, r_crank * math.cos(ang)))
        pz_piston = pin_pos.z + math.sqrt(max(0.01, rod_len * rod_len - pin_pos.x * pin_pos.x))
        piston_pos = Vector((0.0, yc, pz_piston))
        rod_vec = piston_pos - pin_pos
        rod_mid = 0.5 * (piston_pos + pin_pos)
        rod_rot_y = math.atan2(rod_vec.x, rod_vec.z)

        # Мокрая чугунная гильза цилиндра (скрывается при cutaway для обзора всех 4 поршней!)
        make_hollow_cylinder(f"Cyl{ci+1}_Liner", r_outer=r_piston + 0.011, r_inner=r_piston + 0.002,
                             depth=0.245, segments=26, axis="Z",
                             location=(0.0, yc, 0.250), mat_name="cast_iron_block", col=col, parent=eng_root)

        # Алюминиевый дизельный поршень Ø106 мм с 3 кольцами и пальцем
        make_cylinder(f"Cyl{ci+1}_Piston", radius=r_piston - 0.001, depth=0.105, segments=26, axis="Z",
                      location=piston_pos, bevel=0.004, mat_name="machined_aluminum", col=col, parent=eng_root)
        for rk, dz_r in enumerate((0.038, 0.025, 0.012)):
            make_hollow_cylinder(f"Cyl{ci+1}_Ring{rk+1}", r_outer=r_piston + 0.0005, r_inner=r_piston - 0.004,
                                 depth=0.004, segments=24, axis="Z",
                                 location=piston_pos + Vector((0.0, 0.0, dz_r)),
                                 mat_name="forged_steel", col=col, parent=eng_root)
        make_cylinder(f"Cyl{ci+1}_WristPin", radius=0.018, depth=0.088, segments=14, axis="Y",
                      location=piston_pos + Vector((0.0, 0.0, -0.012)),
                      mat_name="machined_steel", col=col, parent=eng_root)

        # Кованый шатун + разборная нижняя крышка
        make_box(f"Cyl{ci+1}_ConRod", size=(0.030, 0.024, rod_vec.length),
                 location=rod_mid, rotation=(0.0, rod_rot_y, 0.0), bevel=0.004,
                 mat_name="forged_steel", col=col, parent=eng_root)
        make_cylinder(f"Cyl{ci+1}_BigEnd", radius=0.050, depth=0.038, segments=18, axis="Y",
                      location=pin_pos, mat_name="forged_steel", col=col, parent=eng_root)

        # 2 кулачка на распредвале + 2 штанги толкателей + 2 клапана с пружинами + 2 коромысла!
        for vi, dy_v in enumerate((-0.034, 0.034)):
            yv = yc + dy_v
            make_cylinder(f"Cyl{ci+1}_CamLobe_{vi+1}", radius=0.032, depth=0.016, segments=14, axis="Y",
                          location=(0.105, yv, 0.123), mat_name="forged_steel", col=col, parent=eng_root)
            make_rod(f"Cyl{ci+1}_Pushrod_{vi+1}", (0.105, yv, 0.135), (0.092, yv, 0.495),
                     radius=0.006, segments=10, mat_name="machined_steel", col=col, parent=eng_root)
            # Клапан и клапанная пружина
            make_cylinder(f"Cyl{ci+1}_ValveStem_{vi+1}", radius=0.006, depth=0.115, segments=12, axis="Z",
                          location=(0.0, yv, 0.440), mat_name="machined_steel", col=col, parent=eng_root)
            make_cylinder(f"Cyl{ci+1}_ValveHead_{vi+1}", radius=0.022, depth=0.008, segments=16, axis="Z",
                          location=(0.0, yv, 0.384), mat_name="forged_steel", col=col, parent=eng_root)
            make_coil_spring(f"Cyl{ci+1}_ValveSpring_{vi+1}", radius=0.016, wire_radius=0.0032, height=0.058,
                             turns=5.5, segs_per_turn=14, wire_segs=8,
                             location=(0.0, yv, 0.468), mat_name="forged_steel", col=col, parent=eng_root)
            # Коромысло на общей оси коромысел
            make_box(f"Cyl{ci+1}_RockerArm_{vi+1}", size=(0.115, 0.016, 0.020),
                     location=(0.045, yv, 0.502), bevel=0.003,
                     mat_name="cast_aluminum", col=col, parent=eng_root)

        # Дизельная форсунка сбоку ГБЦ (слева -X)
        make_rod(f"Cyl{ci+1}_Injector", (-0.015, yc, 0.388), (-0.115, yc, 0.470),
                 radius=0.011, segments=12, mat_name="machined_steel", col=col, parent=eng_root)

    # Общая ось коромысел сверху ГБЦ
    make_cylinder("Engine_RockerShaft", radius=0.012, depth=0.80, segments=14, axis="Y",
                  location=(0.045, 0.0, 0.502), mat_name="machined_steel", col=col, parent=eng_root)

    # =========================================================================
    # 3. РЯДНЫЙ 4-ПЛУНЖЕРНЫЙ ТНВД BOSCH НА ЛЕВОЙ СТОРОНЕ БЛОКА + 4 ТРУБКИ ВЫСОКОГО ДАВЛЕНИЯ!
    # =========================================================================
    make_box("Bosch_InjectionPump_Body", size=(0.115, 0.34, 0.145),
             location=(-0.185, 0.18, 0.145), bevel=0.012,
             mat_name="cast_aluminum", col=col, parent=eng_root)
    # Регулятор оборотов в задней части ТНВД
    make_box("Bosch_InjectionPump_Governor", size=(0.125, 0.13, 0.165),
             location=(-0.190, -0.04, 0.155), bevel=0.012,
             mat_name="cast_aluminum", col=col, parent=eng_root)
    # Фланец привода ТНВД к передней плите ГРМ
    make_cylinder("Bosch_PumpDriveShaft", radius=0.026, depth=0.14, segments=16, axis="Y",
                  location=(-0.155, 0.39, 0.135), mat_name="machined_steel", col=col, parent=eng_root)
    # 4 нагнетательных штуцера ТНВД + 4 СТАЛЬНЫЕ ТРУБКИ ВЫСОКОГО ДАВЛЕНИЯ К 4 ФОРСУНКАМ!
    for ci, yc in enumerate(y_cyls):
        y_port = 0.295 - ci * 0.075
        make_cylinder(f"Bosch_DeliveryValve_{ci+1}", radius=0.012, depth=0.045, segments=12, axis="Z",
                      location=(-0.185, y_port, 0.235), mat_name="synchro_bronze", col=col, parent=eng_root)
        pts_hp = [
            (-0.185, y_port, 0.255),
            (-0.205, y_port, 0.385),
            (-0.185, yc, 0.455),
            (-0.115, yc, 0.470),
        ]
        make_tube_along_points(f"Bosch_HighPressPipe_{ci+1}", pts_hp, radius=0.0045, segments=8, samples=18,
                               mat_name="machined_steel", col=col, parent=eng_root)

    # =========================================================================
    # 4. ЧУГУННЫЙ БЛОК ЦИЛИНДРОВ, ПОДДОН, ГБЦ И КРЫШКА (разделены для чистого cutaway!)
    # =========================================================================
    # Левая стенка блока (скрывается на 15_engine_cutaway.jpg, чтобы открыть поршни, шатуны, КВ и ТНВД!)
    make_box("Engine_Block_LeftWall", size=(0.065, 0.88, 0.36),
             location=(-0.118, 0.0, 0.195), bevel=0.010,
             mat_name="cast_iron_block", col=col, parent=eng_root)
    # Правая стенка блока (остаётся на cutaway как фон за распредвалом и поршнями!)
    make_box("Engine_Block_RightWall", size=(0.075, 0.88, 0.36),
             location=(0.132, 0.0, 0.195), bevel=0.010,
             mat_name="cast_iron_block", col=col, parent=eng_root)
    # Верхняя плита блока (палуба) + задняя стенка + передняя крышка ГРМ (скрывается на cutaway!)
    make_box("Engine_Block_FrontTimingCover", size=(0.34, 0.055, 0.38),
             location=(0.0, 0.470, 0.14), bevel=0.012,
             mat_name="cast_aluminum", col=col, parent=eng_root)
    make_box("Engine_Block_RearPlate", size=(0.36, 0.055, 0.38),
             location=(0.0, -0.445, 0.14), bevel=0.010,
             mat_name="cast_iron_block", col=col, parent=eng_root)
    # Глубокий чугунный масляный поддон (скрывается на cutaway + связывает двигатель с передним брусом!)
    make_box("Engine_OilSump", size=(0.34, 0.88, 0.18),
             location=(0.0, 0.0, -0.14), bevel=0.018,
             mat_name="chassis_cast_iron", col=col, parent=eng_root)
    # 2 силовые лапы крепления двигателя к чугунному полурамному брусу трактора!
    for sgn, side in ((-1, "L"), (1, "R")):
        make_box(f"Engine_FrameMount_{side}", size=(0.18, 0.16, 0.12),
                 location=(sgn * 0.21, 0.24, -0.08), bevel=0.008,
                 mat_name="chassis_cast_iron", col=col, parent=eng_root)

    # Чугунная ГБЦ (скрывается частично / целиком на cutaway!) + оребрённая клапанная крышка с надписью!
    make_box("Engine_CylinderHead_Main", size=(0.25, 0.86, 0.105),
             location=(0.01, 0.0, 0.425), bevel=0.010,
             mat_name="cast_iron_block", col=col, parent=eng_root)
    make_box("Engine_ValveCover", size=(0.23, 0.82, 0.095),
             location=(0.01, 0.0, 0.525), bevel=0.018,
             mat_name="cast_aluminum", col=col, parent=eng_root)
    # Верхняя именная табличка крышки ГБЦ "DRIVESIM AGRI 4.5L · 4-CYL TURBO DIESEL" (строго вдоль крышки!)
    make_uv_plate("Engine_ValveCover_Plaque", width=0.72, height=0.18, thickness=0.010,
                  facing="+Z", location=(0.01, 0.0, 0.574), rotation=(0.0, 0.0, math.radians(-90.0)),
                  mat_name="diesel_valve_cover", col=col, parent=eng_root)
    # Маслозаливная горловина на клапанной крышке
    make_cylinder("Engine_OilFillerCap", radius=0.028, depth=0.036, segments=16, axis="Z",
                  location=(0.01, 0.30, 0.592), bevel=0.005,
                  mat_name="scv_yellow", col=col, parent=eng_root)

    return eng_root, crank_piv
