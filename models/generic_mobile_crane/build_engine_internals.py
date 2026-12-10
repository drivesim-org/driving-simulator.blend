# -*- coding: utf-8 -*-
"""
Детальный 6-цилиндровый рядный турбодизель 10.5L I6 (360 л.с., Ø126 x 140 мм)
3-осного вездеходного автокрана (`generic_mobile_crane`) для моторного отсека (14_engine_bay.jpg)
и музейного учебного разреза (15_engine_cutaway.jpg):
- 7-опорный коленчатый вал с 12 противовесами, демпфером, шкивом и маховиком на `Engine_Crank_Pivot`;
- 6 алюминиевых поршней Ø126 мм с кольцами, пальцами и коваными шатунами (порядок работы 1-5-3-6-2-4);
- 6 чугунных гильз цилиндров, модульный блок цилиндров (левая стенка отдельно для чистого разреза!);
- ГБЦ, распредвал с 12 кулачками, шестерни ГРМ, 12 клапанов с винтовыми пружинами, коромысла;
- топливная рампа Common Rail с 6 форсунками и стальными трубками;
- мощный турбокомпрессор (выпускной коллектор, чугунная горячая и алюминиевая холодная улитки).
"""

import math
import bpy
import bmesh
from mathutils import Vector

import specs as S
from geom_utils import (
    get_or_create_collection, make_empty, make_box, make_cylinder,
    make_hollow_cylinder, make_beam, make_rod, make_tube_along_points,
    make_coil_spring, make_helical_gear, make_uv_plate,
)


def build_engine_internals(root):
    """Создаёт 6-цилиндровый рядный турбодизель 10.5L I6 с разрезаемыми стенками и живым коленвалом."""
    col_eng = get_or_create_collection("06_Engine_105L_I6_Diesel")
    eng_root = make_empty("Engine_105L_Root", location=(S.X_ENG_CENTER, S.Y_ENG_CENTER, S.Z_CRANK_AXIS),
                          col=col_eng, parent=root, size=0.14)
    crank_piv = make_empty("Engine_Crank_Pivot", location=(0.0, 0.0, 0.0),
                           col=col_eng, parent=eng_root, size=0.12)

    yc_center = S.Y_ENG_CENTER
    cyl_ys_loc = [y - yc_center for y in S.Y_CYL_LIST]  # [+0.415, +0.250, +0.085, -0.080, -0.245, -0.410]
    y_f_loc = S.Y_ENG_FRONT - yc_center                 # +0.540
    y_r_loc = S.Y_ENG_REAR - yc_center                  # -0.540
    eng_len = y_f_loc - y_r_loc                         # 1.080 м!

    r_bore = S.CYL_BORE * 0.5                           # 0.063 м
    r_crank = S.CYL_STROKE * 0.5                        # 0.070 м
    l_rod = 0.225                                       # длина шатуна
    z_deck = 0.420                                      # верхняя плоскость блока (Z_world = 1.66)
    z_head_top = 0.545                                  # верх ГБЦ (Z_world = 1.785)
    z_vc_top = 0.635                                    # верх клапанной крышки (Z_world = 1.875 < Z_HOOD_TOP 1.92!)

    # =========================================================================
    # 1. 7-ОПОРНЫЙ КОЛЕНЧАТЫЙ ВАЛ, ШЕСТЕРНЯ ГРМ, ШКИВ И МАХОВИК (Engine_Crank_Pivot)
    # =========================================================================
    # Фазы кривошипов I6 (1-5-3-6-2-4): 0°, 240°, 120°, 120°, 240°, 0°
    crank_angles_deg = [15.0, 255.0, 135.0, 135.0, 255.0, 15.0]
    main_ys = [cyl_ys_loc[0] + 0.082]
    for i in range(5):
        main_ys.append(0.5 * (cyl_ys_loc[i] + cyl_ys_loc[i + 1]))
    main_ys.append(cyl_ys_loc[-1] - 0.082)

    # 7 коренных шеек коленвала
    for mi, my in enumerate(main_ys, start=1):
        make_cylinder(f"Crank_MainJournal_{mi}", radius=0.044, depth=0.056, segments=22, axis="Y",
                      location=(0.0, my, 0.0), mat_name="machined_steel", col=col_eng, parent=crank_piv)
    # Центральный стержень вала на всю длину (соединяет с передним шкивом и задним маховиком)
    make_cylinder("Crank_CenterCore", radius=0.032, depth=eng_len + 0.14, segments=20, axis="Y",
                  location=(0.0, 0.0, 0.0), mat_name="forged_steel", col=col_eng, parent=crank_piv)

    # 6 шатунных шеек + 12 щек-противовесов
    for ci, (cy, ang_d) in enumerate(zip(cyl_ys_loc, crank_angles_deg), start=1):
        a = math.radians(ang_d)
        px = r_crank * math.sin(a)
        pz = r_crank * math.cos(a)
        make_cylinder(f"Crank_Pin_{ci}", radius=0.036, depth=0.068, segments=18, axis="Y",
                      location=(px, cy, pz), mat_name="machined_steel", col=col_eng, parent=crank_piv)
        for dy_w in (-0.048, +0.048):
            make_box(f"Crank_Web_{ci}_{dy_w:+.3f}", (0.105, 0.026, 0.165),
                     location=(0.15 * px, cy + dy_w, 0.15 * pz),
                     rotation=(0.0, -a, 0.0), bevel=0.008, mat_name="forged_steel", col=col_eng, parent=crank_piv)

    # Передний демпфер крутильных колебаний, поликлиновой шкив и ведущая шестерня ГРМ
    make_helical_gear("Crank_TimingGear", teeth=24, pitch_radius=0.062, width=0.028, bore_radius=0.028,
                      helix_deg=18.0, axis="Y", location=(0.0, y_f_loc + 0.015, 0.0),
                      mat_name="machined_steel", col=col_eng, parent=crank_piv)
    make_cylinder("Crank_DamperPulley", radius=0.115, depth=0.056, segments=28, axis="Y",
                  location=(0.0, y_f_loc + 0.072, 0.0), bevel=0.008, mat_name="cast_iron_block", col=col_eng, parent=crank_piv)
    # Массивный маховик с зубчатым венцом стартера на заднем конце (Y_ENG_REAR)
    make_cylinder("Crank_Flywheel_Disc", radius=0.210, depth=0.052, segments=36, axis="Y",
                  location=(0.0, y_r_loc - 0.036, 0.0), bevel=0.008, mat_name="cast_iron_block", col=col_eng, parent=crank_piv)
    make_helical_gear("Crank_Flywheel_RingGear", teeth=64, pitch_radius=0.214, width=0.022, bore_radius=0.195,
                      helix_deg=0.0, axis="Y", location=(0.0, y_r_loc - 0.046, 0.0),
                      mat_name="machined_steel", col=col_eng, parent=crank_piv, slices=1)

    # =========================================================================
    # 2. 6 ПОРШНЕЙ Ø126 ММ, КОЛЬЦА, ПАЛЬЦЫ, ШАТУНЫ И ГИЛЬЗЫ ЦИЛИНДРОВ
    # =========================================================================
    for ci, (cy, ang_d) in enumerate(zip(cyl_ys_loc, crank_angles_deg), start=1):
        a = math.radians(ang_d)
        px = r_crank * math.sin(a)
        pz = r_crank * math.cos(a)
        # Точная кинематика КШМ: высота поршневого пальца
        z_pin = pz + math.sqrt(max(l_rod * l_rod - px * px, 0.001))

        # Кованый двутавровый шатун (от шатунной шейки до поршневого пальца)
        make_beam(f"Cyl{ci}_ConRod", (px, cy, pz), (0.0, cy, z_pin),
                  width=0.026, height=0.036, bevel=0.004, mat_name="forged_steel", col=col_eng, parent=eng_root)
        make_cylinder(f"Cyl{ci}_ConRodBigEnd", radius=0.052, depth=0.056, segments=18, axis="Y",
                      location=(px, cy, pz), bevel=0.005, mat_name="forged_steel", col=col_eng, parent=eng_root)
        make_cylinder(f"Cyl{ci}_WristPin", radius=0.019, depth=0.106, segments=14, axis="Y",
                      location=(0.0, cy, z_pin), mat_name="chrome", col=col_eng, parent=eng_root)

        # Алюминиевый поршень Ø126 мм с 3 поршневыми кольцами
        make_cylinder(f"Cyl{ci}_Piston", radius=r_bore - 0.003, depth=0.105, segments=26, axis="Z",
                      location=(0.0, cy, z_pin + 0.018), bevel=0.005, mat_name="machined_aluminum", col=col_eng, parent=eng_root)
        for ri, rz in enumerate((0.044, 0.054, 0.064)):
            make_hollow_cylinder(f"Cyl{ci}_Ring_{ri+1}", r_outer=r_bore - 0.001, r_inner=r_bore - 0.008,
                                 depth=0.005, segments=26, location=(0.0, cy, z_pin + rz),
                                 mat_name="chrome" if ri == 0 else "forged_steel", col=col_eng, parent=eng_root)

        # Мокрая чугунная гильза цилиндра (скрывается на разрезе 15_engine_cutaway.jpg!)
        make_hollow_cylinder(f"Cyl{ci}_Liner", r_outer=r_bore + 0.011, r_inner=r_bore + 0.001,
                             depth=0.255, segments=28, location=(0.0, cy, z_deck - 0.130),
                             mat_name="machined_steel", col=col_eng, parent=eng_root)

        # Медная прокладка ГБЦ на каждый цилиндр (эффектный контрастный акцент на разрезе!)
        make_hollow_cylinder(f"Cyl{ci}_HeadGasketRing", r_outer=r_bore + 0.016, r_inner=r_bore + 0.001,
                             depth=0.008, segments=28, location=(0.0, cy, z_deck + 0.004),
                             mat_name="copper", col=col_eng, parent=eng_root)

        # Клапаны (впускной + выпускной), винтовые пружины, коромысла и топливная форсунка!
        for v_idx, vy_off in enumerate((-0.032, +0.032)):
            vy = cy + vy_off
            vx = -0.022 if v_idx == 0 else +0.022
            # Тарелка и стержень клапана
            make_cylinder(f"Cyl{ci}_ValveHead_{v_idx}", radius=0.024, depth=0.008, segments=16,
                          location=(vx, vy, z_deck + 0.012), mat_name="machined_steel", col=col_eng, parent=eng_root)
            make_cylinder(f"Cyl{ci}_ValveStem_{v_idx}", radius=0.0055, depth=0.145, segments=10,
                          location=(vx, vy, z_deck + 0.088), mat_name="chrome", col=col_eng, parent=eng_root)
            # Винтовая клапанная пружина!
            make_coil_spring(f"Cyl{ci}_ValveSpring_{v_idx}", radius=0.018, wire_radius=0.0032, height=0.068,
                             turns=5.0, segs_per_turn=14, wire_segs=8, location=(vx, vy, z_head_top + 0.020),
                             mat_name="forged_steel", col=col_eng, parent=eng_root)
            # Коромысло клапана
            make_box(f"Cyl{ci}_RockerArm_{v_idx}", (0.088, 0.018, 0.022),
                     location=(0.0, vy, z_head_top + 0.056), bevel=0.003, mat_name="machined_steel", col=col_eng, parent=eng_root)
        # Топливная форсунка Common Rail по центру цилиндра
        make_cylinder(f"Cyl{ci}_Injector", radius=0.014, depth=0.16, segments=14,
                      location=(-0.065, cy, z_head_top + 0.025), rotation=(0.0, -0.35, 0.0),
                      mat_name="machined_steel", col=col_eng, parent=eng_root)
        make_tube_along_points(
            f"Cyl{ci}_FuelLine",
            [(-0.185, cy, z_deck + 0.05), (-0.155, cy, z_head_top + 0.04), (-0.092, cy, z_head_top + 0.08)],
            radius=0.0055, segments=8, samples=12, mat_name="copper", col=col_eng, parent=eng_root
        )

    # =========================================================================
    # 3. РАСПРЕДВАЛ, ОСЬ КОРОМЫСЕЛ, ШЕСТЕРНИ ГРМ И ТОПЛИВНАЯ РАМПА COMMON RAIL
    # =========================================================================
    # Ось коромысел и верхний распредвал (OHC)
    make_cylinder("Engine_RockerShaft", radius=0.015, depth=eng_len - 0.08, segments=16, axis="Y",
                  location=(0.0, 0.0, z_head_top + 0.058), mat_name="machined_steel", col=col_eng, parent=eng_root)
    make_cylinder("Engine_Camshaft", radius=0.022, depth=eng_len + 0.04, segments=18, axis="Y",
                  location=(+0.088, 0.0, z_deck - 0.06), mat_name="machined_steel", col=col_eng, parent=eng_root)
    for ci, cy in enumerate(cyl_ys_loc, start=1):
        for dy_c in (-0.032, +0.032):
            make_box(f"Engine_CamLobe_{ci}_{dy_c:+.3f}", (0.042, 0.018, 0.054),
                     location=(+0.088, cy + dy_c, z_deck - 0.06), rotation=(0.0, ci * 1.05, 0.0),
                     bevel=0.006, mat_name="chrome", col=col_eng, parent=eng_root)
    # Шестерни ГРМ (промежуточная паразитная + шестерня распредвала + шестерня ТНВД!)
    make_helical_gear("Engine_IdlerGear_1", teeth=32, pitch_radius=0.086, width=0.026, bore_radius=0.024,
                      helix_deg=-18.0, axis="Y", location=(+0.055, y_f_loc + 0.015, 0.138),
                      mat_name="synchro_bronze", col=col_eng, parent=eng_root)
    make_helical_gear("Engine_IdlerGear_2", teeth=30, pitch_radius=0.080, width=0.026, bore_radius=0.022,
                      helix_deg=18.0, axis="Y", location=(+0.072, y_f_loc + 0.015, 0.275),
                      mat_name="machined_steel", col=col_eng, parent=eng_root)
    make_helical_gear("Engine_CamGear", teeth=38, pitch_radius=0.095, width=0.026, bore_radius=0.022,
                      helix_deg=-18.0, axis="Y", location=(+0.088, y_f_loc + 0.015, z_deck - 0.06),
                      mat_name="machined_steel", col=col_eng, parent=eng_root)
    # ТНВД Common Rail и стальная топливная рампа на левой стороне блока (отлично видна!)
    make_cylinder("Engine_CommonRail_Tube", radius=0.018, depth=eng_len - 0.12, segments=16, axis="Y",
                  location=(-0.185, 0.0, z_deck + 0.05), mat_name="machined_steel", col=col_eng, parent=eng_root)
    make_box("Engine_HPFuelPump", (0.14, 0.22, 0.18),
             location=(-0.185, y_f_loc - 0.18, 0.18), bevel=0.012, mat_name="cast_aluminum", col=col_eng, parent=eng_root)
    make_helical_gear("Engine_FuelPumpGear", teeth=24, pitch_radius=0.062, width=0.024, bore_radius=0.018,
                      helix_deg=18.0, axis="Y", location=(-0.125, y_f_loc + 0.015, 0.125),
                      mat_name="synchro_bronze", col=col_eng, parent=eng_root)

    # =========================================================================
    # 4. МОДУЛЬНЫЙ ЧУГУННЫЙ БЛОК, ПОДДОН, ГБЦ, КЛАПАННАЯ КРЫШКА И ОПОРЫ НА РАМУ
    #    (Отдельные стенки для чистого разреза 15_engine_cutaway.jpg!)
    # =========================================================================
    # Правая стенка блока цилиндров (остаётся видимой на разрезе!)
    make_box("Engine_Block_RightWall", (0.14, eng_len, 0.48),
             location=(+0.135, 0.0, 0.18), bevel=0.012, mat_name="cast_iron_block", col=col_eng, parent=eng_root)
    # Левая стенка блока цилиндров (скрывается на разрезе 15_engine_cutaway.jpg!)
    make_box("Engine_Block_LeftWall", (0.13, eng_len, 0.48),
             location=(-0.135, 0.0, 0.18), bevel=0.012, mat_name="cast_iron_block", col=col_eng, parent=eng_root)
    # Задний торец блока и передняя крышка ГРМ (передняя крышка скрывается на разрезе!)
    make_box("Engine_Block_RearPlate", (0.36, 0.06, 0.48),
             location=(0.0, y_r_loc + 0.02, 0.18), bevel=0.010, mat_name="cast_iron_block", col=col_eng, parent=eng_root)
    make_box("Engine_Block_FrontTimingCover", (0.36, 0.055, 0.50),
             location=(0.0, y_f_loc + 0.042, 0.18), bevel=0.012, mat_name="cast_aluminum", col=col_eng, parent=eng_root)
    # 7 бугелей коренных подшипников (прочно связывают правую стенку блока с коленвалом!)
    for mi, my in enumerate(main_ys, start=1):
        make_box(f"Engine_MainBearingCap_{mi}", (0.16, 0.042, 0.11),
                 location=(0.0, my, -0.02), bevel=0.006, mat_name="cast_iron_block", col=col_eng, parent=eng_root)
    # Масляный поддон картера (на Z_loc = -0.18 -> Z_world = 1.06, выше переднего кардана Z=0.73!)
    make_box("Engine_OilSump", (0.34, eng_len - 0.04, 0.19),
             location=(0.0, 0.0, -0.155), bevel=0.018, mat_name="chassis_graphite", col=col_eng, parent=eng_root)

    # Головка блока цилиндров (ГБЦ) и клапанная крышка (скрываются на разрезе 15_engine_cutaway.jpg!)
    make_box("Engine_CylinderHead_Main", (0.36, eng_len - 0.02, z_head_top - z_deck),
             location=(0.0, 0.0, 0.5 * (z_deck + z_head_top)), bevel=0.012,
             mat_name="cast_aluminum", col=col_eng, parent=eng_root)
    make_box("Engine_ValveCover", (0.30, eng_len - 0.08, z_vc_top - z_head_top),
             location=(0.0, 0.0, 0.5 * (z_head_top + z_vc_top)), bevel=0.016,
             mat_name="chassis_graphite", col=col_eng, parent=eng_root)
    make_uv_plate("Engine_ValveCover_Plaque", width=0.82, height=0.24, thickness=0.008,
                  facing="+Z", location=(0.0, 0.0, z_vc_top + 0.005),
                  rotation=(0.0, 0.0, -math.pi * 0.5), mat_name="diesel_valve_cover", col=col_eng, parent=eng_root)
    # Маслозаливная крышка сверху
    make_cylinder("Engine_OilFillerCap", radius=0.036, depth=0.038, segments=16,
                  location=(0.0, y_f_loc - 0.12, z_vc_top + 0.02), bevel=0.005,
                  mat_name="paint_cobalt_blue", col=col_eng, parent=eng_root)

    # 4 мощные виброизолированные опоры двигателя к лонжеронам рамы (X = ±0.56 м!)
    for my in (+0.34, -0.34):
        for sx in (-1, 1):
            make_beam(f"Engine_MountArm_{my:+.2f}_{sx:+d}", (sx * 0.16, my, 0.02),
                      (sx * S.FRAME_HALF_W, my, -0.04), width=0.10, height=0.12, bevel=0.008,
                      mat_name="chassis_graphite", col=col_eng, parent=eng_root)

    # =========================================================================
    # 5. ВЫПУСКНОЙ КОЛЛЕКТОР, ТУРБОКОМПРЕССОР И ВПУСКНОЙ КОЛЛЕКТОР
    # =========================================================================
    # Выпускной чугунный коллектор (справа, X = +0.26) от всех 6 цилиндров
    make_cylinder("Engine_ExhaustManifold_Main", radius=0.048, depth=eng_len - 0.12, segments=18, axis="Y",
                  location=(+0.255, 0.0, z_deck + 0.065), mat_name="exhaust_cast_iron", col=col_eng, parent=eng_root)
    for ci, cy in enumerate(cyl_ys_loc, start=1):
        make_rod(f"Engine_ExhaustRunner_{ci}", (+0.16, cy, z_deck + 0.065), (+0.255, cy, z_deck + 0.065),
                 radius=0.034, segments=14, mat_name="exhaust_cast_iron", col=col_eng, parent=eng_root)

    # Мощный турбокомпрессор (горячая чугунная улитка + центральный картридж + холодная алюминиевая улитка!)
    tx, ty, tz = +0.34, -0.04, z_deck + 0.165
    make_cylinder("Turbo_HotScroll", radius=0.095, depth=0.088, segments=26, axis="Y",
                  location=(tx, ty - 0.075, tz), bevel=0.018, mat_name="exhaust_cast_iron", col=col_eng, parent=eng_root)
    make_cylinder("Turbo_CenterCartridge", radius=0.052, depth=0.095, segments=20, axis="Y",
                  location=(tx, ty, tz), mat_name="cast_iron_block", col=col_eng, parent=eng_root)
    make_cylinder("Turbo_ColdCompressor", radius=0.105, depth=0.095, segments=26, axis="Y",
                  location=(tx, ty + 0.085, tz), bevel=0.022, mat_name="cast_aluminum", col=col_eng, parent=eng_root)
    make_rod("Turbo_ManifoldRiser", (+0.255, ty - 0.075, z_deck + 0.065), (tx, ty - 0.075, tz - 0.04),
             radius=0.044, segments=14, mat_name="exhaust_cast_iron", col=col_eng, parent=eng_root)
    # Актуатор вестгейта с тягой
    make_cylinder("Turbo_WastegateActuator", radius=0.032, depth=0.072, segments=16, axis="Y",
                  location=(tx + 0.08, ty + 0.08, tz + 0.09), mat_name="machined_steel", col=col_eng, parent=eng_root)
    make_rod("Turbo_WastegateRod", (tx + 0.08, ty + 0.06, tz + 0.09), (tx + 0.06, ty - 0.08, tz + 0.07),
             radius=0.006, segments=8, mat_name="chrome", col=col_eng, parent=eng_root)

    # Впускной алюминиевый ресивер (слева от ГБЦ, скрывается на разрезе 15_engine_cutaway.jpg? Оставим справа/сверху или скроем!)
    make_box("Engine_IntakeManifold", (0.11, eng_len - 0.14, 0.10),
             location=(-0.225, 0.0, z_deck + 0.085), bevel=0.016, mat_name="cast_aluminum", col=col_eng, parent=eng_root)
    for ci, cy in enumerate(cyl_ys_loc, start=1):
        make_rod(f"Engine_IntakeRunner_{ci}", (-0.15, cy, z_deck + 0.085), (-0.21, cy, z_deck + 0.085),
                 radius=0.030, segments=12, mat_name="cast_aluminum", col=col_eng, parent=eng_root)

    return eng_root, crank_piv
