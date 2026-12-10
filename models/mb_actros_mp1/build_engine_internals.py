# -*- coding: utf-8 -*-
"""
Продольный 90° V6 турбодизель Mercedes-Benz OM 501 LA (11.9L, 428 л.с., Ø130 x 150 мм)
для Mercedes-Benz Actros MP1 (1996, 1843 LS 4x2):
- Массивный чугунный блок цилиндров 90° V6 + глубокий оребрённый масляный поддон + подушки к раме;
- Тяжёлый кованый коленвал V6 (драйвер engine_crank_deg вокруг оси Y!) с 6 противовесами,
  передним демпфером и задним маховиком Ø460 мм;
- 6 массивных алюминиевых поршней Ø130 мм с 3 кольцами + 6 кованых шатунов в V-развале ±45°;
- Центральный распредвал в развале блока + 6 индивидуальных насос-форсунок PLD с трубками ВД;
- 6 ОТДЕЛЬНЫХ индивидуальных головок цилиндров (24 клапана, пружины, коромысла)
  и 6 ОТДЕЛЬНЫХ оребрённых клапанных крышек MERCEDES-BENZ V6!
"""

import math
from mathutils import Vector

import specs as S
from geom_utils import (
    get_or_create_collection, make_empty, assign_planar_uv,
    make_box, make_cylinder, make_hollow_cylinder, make_coil_spring,
    make_helical_gear, make_tube_along_points,
)


def build_engine_internals(root):
    """Строит продольный 90° V6 OM 501 LA на раме под откидной кабиной."""
    col = get_or_create_collection("06_Engine_V6_OM501LA")
    eng_root = make_empty("Engine_OM501LA_Root", location=(S.X_CRANK_AXIS, 1.82, S.Z_CRANK_AXIS),
                          col=col, parent=root, size=0.14)
    # Коленвал вращается вокруг локальной оси Y (продольный V6!)
    crank_piv = make_empty("Engine_Crankshaft_Pivot", location=(0.0, 0.0, 0.0),
                           col=col, parent=eng_root, size=0.12)

    # Локальные координаты относительно eng_root = (0.0, 1.82, 0.880)
    y_pairs = [yp - 1.82 for yp in S.Y_CYL_PAIRS]  # [+0.24, 0.00, -0.24]
    stagger = S.V6_BANK_STAGGER                    # 0.032
    r_crank = S.CYL_STROKE * 0.5                   # 0.075 м
    rod_len = 0.255                                # длина шатуна OM 501 LA
    r_piston = S.CYL_BORE * 0.5                    # 0.065 м (Ø130 мм!)

    # =========================================================================
    # 1. КОЛЕНВАЛ 90° V6 (вдоль оси Y, 4 коренных + 3 шатунных шейки под 120°!)
    # =========================================================================
    make_cylinder("Crank_MainShaft", radius=0.052, depth=0.92, segments=28, axis="Y",
                  location=(0.0, -0.02, 0.0), mat_name="machined_steel", col=col, parent=crank_piv)
    # 4 коренных подшипника / опоры на оси КВ
    for i, ym in enumerate((0.38, 0.12, -0.12, -0.38)):
        make_cylinder(f"Crank_MainJournal_{i+1}", radius=0.064, depth=0.048, segments=24, axis="Y",
                      location=(0.0, ym, 0.0), mat_name="machined_steel", col=col, parent=crank_piv)
        # Крышка коренного подшипника (неподвижная на блоке!)
        make_box(f"Engine_MainCap_{i+1}", size=(0.18, 0.052, 0.14),
                 location=(0.0, ym, -0.065), bevel=0.006, mat_name="cast_iron_block", col=col, parent=eng_root)

    # 3 шатунные шейки (фазы 0°, 120°, 240°) и 6 массивных кованых противовесов
    crank_phases_deg = [0.0, 120.0, 240.0]
    for p_idx, (yp, ph_deg) in enumerate(zip(y_pairs, crank_phases_deg)):
        ang = math.radians(ph_deg)
        px = r_crank * math.sin(ang)
        pz = r_crank * math.cos(ang)
        # Широкая шатунная шейка под пару шатунов V6 (левый и правый ряд!)
        make_cylinder(f"Crank_Pin_{p_idx+1}", radius=0.044, depth=0.105, segments=22, axis="Y",
                      location=(px, yp + stagger * 0.5, pz), mat_name="machined_steel", col=col, parent=crank_piv)
        # Пара массивных стальных щёк-противовесов
        for dy_w, wtag in ((-0.068, "R"), (0.095, "F")):
            make_box(f"Crank_Web_{p_idx+1}_{wtag}", size=(0.135, 0.032, 0.235),
                     location=(-px * 0.25, yp + dy_w, -pz * 0.25),
                     rotation=(0.0, ang, 0.0), bevel=0.012,
                     mat_name="forged_steel", col=col, parent=crank_piv)

    # Передний демпфер крутильных колебаний + ременный шкив коленвала + шестерня привода ГРМ
    make_cylinder("Crank_FrontDamper", radius=0.128, depth=0.058, segments=32, axis="Y",
                  location=(0.0, 0.44, 0.0), bevel=0.008, mat_name="forged_steel", col=col, parent=crank_piv)
    make_cylinder("Crank_BeltPulley", radius=0.105, depth=0.046, segments=28, axis="Y",
                  location=(0.0, 0.49, 0.0), bevel=0.005, mat_name="chassis_black", col=col, parent=crank_piv)
    make_helical_gear("Crank_TimingGear", teeth=26, pitch_radius=0.072, width=0.028, bore_radius=0.045,
                      helix_deg=18.0, axis="Y", location=(0.0, -0.41, 0.0),
                      mat_name="machined_steel", col=col, parent=crank_piv)
    # Задний тяжёлый маховик Ø460 мм с зубчатым венцом стартера!
    make_cylinder("Engine_Flywheel_460mm", radius=0.230, depth=0.056, segments=40, axis="Y",
                  location=(0.0, -0.46, 0.0), bevel=0.006, mat_name="forged_steel", col=col, parent=crank_piv)
    make_helical_gear("Engine_Flywheel_RingGear", teeth=64, pitch_radius=0.234, width=0.022, bore_radius=0.215,
                      helix_deg=0.0, axis="Y", location=(0.0, -0.455, 0.0),
                      mat_name="machined_steel", col=col, parent=crank_piv)

    # =========================================================================
    # 2. ЦЕНТРАЛЬНЫЙ РАСПРЕДВАЛ В РАЗВАЛЕ V6 + 6 ПОРШНЕЙ Ø130 ММ + 6 ШАТУНОВ + 6 ОТДЕЛЬНЫХ ГОЛОВОК!
    # =========================================================================
    make_cylinder("Engine_CentralCamshaft", radius=0.028, depth=0.84, segments=20, axis="Y",
                  location=(0.0, 0.0, 0.175), mat_name="machined_steel", col=col, parent=eng_root)
    make_helical_gear("Engine_CamTimingGear", teeth=44, pitch_radius=0.108, width=0.026, bore_radius=0.025,
                      helix_deg=-18.0, axis="Y", location=(0.0, -0.41, 0.175),
                      mat_name="machined_steel", col=col, parent=eng_root)

    cyl_num = 0
    # Правый ряд (+1, +45°) = цилиндры 1, 2, 3; Левый ряд (-1, -45°) = цилиндры 4, 5, 6!
    for bank_sgn, bank_tag in ((1, "R"), (-1, "L")):
        bank_ang = math.radians(bank_sgn * S.V6_HALF_ANGLE)  # ±45° вокруг Y!
        # Единичный вектор вдоль оси цилиндра от КВ наружу-вверх
        u_dir = Vector((math.sin(bank_ang), 0.0, math.cos(bank_ang)))
        # Перпендикулярный вектор в плоскости XZ
        u_perp = Vector((math.cos(bank_ang), 0.0, -math.sin(bank_ang)))

        for p_idx, (yp, ph_deg) in enumerate(zip(y_pairs, crank_phases_deg)):
            cyl_num += 1
            yc = yp + (stagger if bank_sgn < 0 else 0.0)
            ang_c = math.radians(ph_deg)
            pin_pos = Vector((r_crank * math.sin(ang_c), yc, r_crank * math.cos(ang_c)))

            # Расчёт точного положения поршня вдоль оси цилиндра u_dir
            proj_along = pin_pos.x * u_dir.x + pin_pos.z * u_dir.z
            proj_perp = pin_pos.x * u_perp.x + pin_pos.z * u_perp.z
            s_piston = proj_along + math.sqrt(max(0.01, rod_len * rod_len - proj_perp * proj_perp))
            piston_pos = Vector((u_dir.x * s_piston, yc, u_dir.z * s_piston))

            # Угол шатуна в плоскости XZ (вращение вокруг оси Y)
            rod_vec = piston_pos - pin_pos
            rod_mid = 0.5 * (piston_pos + pin_pos)
            rod_rot_y = math.atan2(rod_vec.x, rod_vec.z)

            # А. Гильза цилиндра (скрывается на рендере cutaway для левого/переднего ряда!)
            liner_center = Vector((u_dir.x * 0.305, yc, u_dir.z * 0.305))
            make_hollow_cylinder(
                f"Cyl{cyl_num}_Liner_{bank_tag}",
                r_outer=r_piston + 0.013, r_inner=r_piston + 0.002, depth=0.270,
                segments=28, axis="Z", location=liner_center, rotation=(0.0, bank_ang, 0.0),
                mat_name="cast_iron_block", col=col, parent=eng_root
            )

            # Б. Массивный алюминиевый поршень Ø130 мм + 3 кольца + поршневой палец!
            make_cylinder(
                f"Cyl{cyl_num}_Piston", radius=r_piston - 0.001, depth=0.118, segments=28, axis="Z",
                location=piston_pos, rotation=(0.0, bank_ang, 0.0), bevel=0.004,
                mat_name="machined_aluminum", col=col, parent=eng_root
            )
            # 3 поршневых кольца (тёмная сталь/хром)
            for rk, dz_r in enumerate((0.044, 0.030, 0.016)):
                rpos = piston_pos + u_dir * dz_r
                make_hollow_cylinder(
                    f"Cyl{cyl_num}_Ring{rk+1}", r_outer=r_piston + 0.0005, r_inner=r_piston - 0.005,
                    depth=0.0045, segments=26, axis="Z", location=rpos, rotation=(0.0, bank_ang, 0.0),
                    mat_name="forged_steel", col=col, parent=eng_root
                )
            make_cylinder(
                f"Cyl{cyl_num}_WristPin", radius=0.022, depth=0.105, segments=16, axis="Y",
                location=piston_pos - u_dir * 0.014, mat_name="machined_steel", col=col, parent=eng_root
            )

            # В. Кованый шатун (стержень + нижняя разборная головка на шейке КВ!)
            make_box(
                f"Cyl{cyl_num}_ConRod_Beam", size=(0.036, 0.028, rod_vec.length),
                location=rod_mid, rotation=(0.0, rod_rot_y, 0.0), bevel=0.005,
                mat_name="forged_steel", col=col, parent=eng_root
            )
            make_cylinder(
                f"Cyl{cyl_num}_ConRod_BigEnd", radius=0.060, depth=0.042, segments=20, axis="Y",
                location=pin_pos, mat_name="forged_steel", col=col, parent=eng_root
            )

            # Г. ИНДИВИДУАЛЬНАЯ ГОЛОВКА ЦИЛИНДРА (6 отдельных головок — легендарная фишка OM 501 LA!)
            head_pos = Vector((u_dir.x * 0.485, yc, u_dir.z * 0.485))
            make_box(
                f"Cyl{cyl_num}_IndivHead_{bank_tag}", size=(0.205, 0.195, 0.115),
                location=head_pos, rotation=(0.0, bank_ang, 0.0), bevel=0.010,
                mat_name="mb_engine_grey", col=col, parent=eng_root
            )
            # Медная/стальная прокладка ГБЦ
            gasket_pos = Vector((u_dir.x * 0.425, yc, u_dir.z * 0.425))
            make_box(
                f"Cyl{cyl_num}_HeadGasket", size=(0.202, 0.192, 0.008),
                location=gasket_pos, rotation=(0.0, bank_ang, 0.0),
                mat_name="copper", col=col, parent=eng_root
            )

            # Д. 4 клапана на цилиндр (итого 24 клапана V6!) + пружины + коромысла (видны в cutaway!)
            for vi, (vx_off, vy_off) in enumerate(((-0.042, -0.042), (0.042, -0.042), (-0.042, 0.042), (0.042, 0.042))):
                v_base = head_pos + u_perp * vx_off + Vector((0.0, vy_off, 0.0))
                make_cylinder(
                    f"Cyl{cyl_num}_Valve_{vi+1}", radius=0.006, depth=0.145, segments=10, axis="Z",
                    location=v_base + u_dir * 0.015, rotation=(0.0, bank_ang, 0.0),
                    mat_name="machined_steel", col=col, parent=eng_root
                )
                make_cylinder(
                    f"Cyl{cyl_num}_ValveHead_{vi+1}", radius=0.022, depth=0.010, segments=14, axis="Z",
                    location=v_base - u_dir * 0.056, rotation=(0.0, bank_ang, 0.0),
                    mat_name="machined_steel", col=col, parent=eng_root
                )
                make_coil_spring(
                    f"Cyl{cyl_num}_ValveSpring_{vi+1}", radius=0.016, wire_radius=0.0028,
                    height=0.055, turns=4.5, segs_per_turn=14, wire_segs=6,
                    location=v_base + u_dir * 0.068, rotation=(0.0, bank_ang, 0.0),
                    mat_name="forged_steel", col=col, parent=eng_root
                )
            # Ось коромысел + 2 опоры оси коромысел + коромысла сверху каждой из 6 головок!
            make_cylinder(
                f"Cyl{cyl_num}_RockerShaft", radius=0.014, depth=0.165, segments=12, axis="Y",
                location=head_pos + u_dir * 0.088, mat_name="machined_steel", col=col, parent=eng_root
            )
            for p_dy, ptag in ((-0.062, "R"), (0.062, "F")):
                make_box(
                    f"Cyl{cyl_num}_RockerPedestal_{ptag}", size=(0.036, 0.022, 0.068),
                    location=head_pos + u_dir * 0.064 + Vector((0.0, p_dy, 0.0)),
                    rotation=(0.0, bank_ang, 0.0),
                    mat_name="cast_aluminum", col=col, parent=eng_root
                )
            for r_dy, rtag in ((-0.042, "R"), (0.042, "F")):
                make_box(
                    f"Cyl{cyl_num}_RockerArm_{rtag}", size=(0.110, 0.018, 0.024),
                    location=head_pos + u_dir * 0.092 + Vector((0.0, r_dy, 0.0)),
                    rotation=(0.0, bank_ang, 0.0), bevel=0.003,
                    mat_name="forged_steel", col=col, parent=eng_root
                )

            # Е. ОТДЕЛЬНАЯ КЛАПАННАЯ КРЫШКА "MERCEDES-BENZ V6" (6 отдельных крышек!)
            cover_pos = Vector((u_dir.x * 0.585, yc, u_dir.z * 0.585))
            vc = make_box(
                f"Cyl{cyl_num}_ValveCover_{bank_tag}", size=(0.195, 0.185, 0.088),
                location=cover_pos, rotation=(0.0, bank_ang, 0.0), bevel=0.014,
                mat_name="mb_engine_grey", col=col, parent=eng_root
            )
            # Чёткая декоративная табличка "MERCEDES-BENZ V6" строго в плоскости каждой из 6 крышек!
            pl_pos = cover_pos + u_dir * 0.046
            pl = make_box(
                f"Cyl{cyl_num}_ValvePlaque_{bank_tag}", size=(0.112, 0.168, 0.008),
                location=pl_pos, rotation=(0.0, bank_ang, 0.0),
                mat_name="valve_cover_v6", col=col, parent=eng_root
            )
            assign_planar_uv(pl.data, axis="Z")
            # Поворачиваем UV на 90°, чтобы текст "MERCEDES-BENZ V6" шёл вдоль длинной стороны крышки (ось Y)!
            uv_l = pl.data.uv_layers.active
            for d_uv in uv_l.data:
                u0, v0 = d_uv.uv.x, d_uv.uv.y
                if bank_sgn < 0:
                    d_uv.uv = (1.0 - v0, u0)
                else:
                    d_uv.uv = (v0, 1.0 - u0)

            # Ж. ИНДИВИДУАЛЬНАЯ НАСОС-ФОРСУНКА PLD (Pumpe-Leitung-Düse) + трубка высокого давления!
            pld_pos = Vector((u_dir.x * 0.34, yc, u_dir.z * 0.34)) - u_perp * (bank_sgn * 0.145)
            make_cylinder(
                f"Cyl{cyl_num}_PLD_UnitPump", radius=0.026, depth=0.115, segments=14, axis="Z",
                location=pld_pos, rotation=(0.0, bank_ang, 0.0), bevel=0.004,
                mat_name="machined_aluminum", col=col, parent=eng_root
            )
            # Трубка высокого давления от насоса PLD к центру головки цилиндра!
            inj_top = head_pos + u_dir * 0.065
            make_tube_along_points(
                f"Cyl{cyl_num}_PLD_FuelPipe",
                [pld_pos + u_dir * 0.05, pld_pos + u_dir * 0.14, inj_top],
                radius=0.0055, segments=8, samples=10, mat_name="machined_steel", col=col, parent=eng_root
            )

    # =========================================================================
    # 3. ВНЕШНИЙ ЧУГУННЫЙ БЛОК V6, МАСЛЯНЫЙ ПОДДОН И ОПОРЫ ДВИГАТЕЛЯ НА РАМЕ!
    # =========================================================================
    # Нижняя юбка картера вокруг коленвала
    make_box("Engine_V6_CrankcaseLower", size=(0.44, 0.86, 0.24),
             location=(0.0, 0.0, -0.02), bevel=0.022, mat_name="mb_engine_grey", col=col, parent=eng_root)
    # Боковые стенки блока цилиндров V6 (скрываются в cutaway!)
    for bank_sgn, bank_tag in ((1, "R"), (-1, "L")):
        ba = math.radians(bank_sgn * S.V6_HALF_ANGLE)
        make_box(f"Engine_V6_BlockBank_{bank_tag}", size=(0.24, 0.82, 0.34),
                 location=(bank_sgn * 0.19, 0.015 if bank_sgn < 0 else 0.0, 0.22),
                 rotation=(0.0, ba, 0.0), bevel=0.018,
                 mat_name="mb_engine_grey", col=col, parent=eng_root)
    # Передняя и задняя торцевые плиты блока
    make_box("Engine_V6_FrontTimingCase", size=(0.48, 0.09, 0.38),
             location=(0.0, 0.40, 0.08), bevel=0.018, mat_name="cast_aluminum", col=col, parent=eng_root)
    make_box("Engine_V6_RearFlywheelHousing", size=(0.54, 0.11, 0.52),
             location=(0.0, -0.45, 0.02), bevel=0.035, mat_name="cast_aluminum", col=col, parent=eng_root)

    # Глубокий масляный поддон OM 501 LA (Z = 0.56..0.76 — чисто выше передней балки!)
    make_box("Engine_OilSump_Main", size=(0.42, 0.82, 0.22),
             location=(0.0, -0.02, -0.22), bevel=0.028, mat_name="chassis_black", col=col, parent=eng_root)
    make_box("Engine_OilSump_DeepBowl", size=(0.38, 0.44, 0.12),
             location=(0.0, -0.18, -0.32), bevel=0.022, mat_name="chassis_black", col=col, parent=eng_root)

    # 4 массивные лапы-подушки крепления V6 OM 501 LA к обоим лонжеронам рамы (X = ±0.38)!
    for sgn, tag in ((-1, "L"), (1, "R")):
        for ym, mtag in ((0.30, "Front"), (-0.36, "Rear")):
            make_box(f"Engine_MountArm_{tag}_{mtag}", size=(0.26, 0.12, 0.12),
                     location=(sgn * 0.28, ym, -0.02), bevel=0.010,
                     mat_name="cast_iron_block", col=col, parent=eng_root)
            make_cylinder(f"Engine_RubberMount_{tag}_{mtag}", radius=0.048, depth=0.075, axis="Z",
                          location=(sgn * 0.38, ym, -0.06), mat_name="rubber_black", col=col, parent=eng_root)

    return eng_root, crank_piv
