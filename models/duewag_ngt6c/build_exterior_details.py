# -*- coding: utf-8 -*-
"""
Модуль наружной деталировки и высоковольтного полупантографа DUEWAG NGT 6C (1996):
- Знаковые овальные блоки сдвоенных круглых фар + поворотники/габариты на масках A и C
  (с хромированными параболическими отражателями, лампами и рифлёными линзами);
- Верхние габаритные маркерные огни, боковые оранжевые повторители;
- Кинематический однорычажный полупантограф (Stemmann/Schunk) на 4 фарфоровых изоляторах
  на крыше секции A, поднимаемый драйвером open_hood (0 -> сложен, 1 -> поднят до 4.88 м!);
- Межсекционные высоковольтные кабели 600V DC на изоляторах над гармошками AB и BC;
- Боковые зеркала заднего вида, пантографные дворники, бортовые вентиляционные жалюзи;
- Боковые LED-табло '8 Zentrum', деколи 'DriveSim.org · DriveSim Transit' и номера '451 / 451A / 451B'
  (СТРОГО без сторонних логотипов KVG/NVV и рекламы!).
"""

import math
import bpy
import bmesh
from mathutils import Vector

import specs as S
from geom_utils import (
    get_or_create_collection, make_empty, make_box, make_cylinder,
    make_hollow_cylinder, make_tube_along_points, make_coil_spring,
    create_mesh_object, assign_planar_uv,
)


def _make_decal_quad(name, center, width, height, normal_axis, sign, mat_name, col, parent):
    """Создаёт аккуратную накладную пластинку (толщиной 3 мм, плотно вжатую в борт — 0 floating!)
    с правильной ориентацией UV, чтобы текст ВСЕГДА читался слева направо!
    """
    bm = bmesh.new()
    hw, hh = width * 0.5, height * 0.5
    cx, cy, cz = center
    t = 0.004  # задняя грань уходит на 4 мм внутрь кузова -> гарантированное перекрытие BVH!

    if normal_axis == "X":
        xf = cx + sign * 0.003
        xb = cx - sign * t
        # Вид с +X: слева +Y, справа -Y. Вид с -X: слева -Y, справа +Y.
        v0 = bm.verts.new((xf, cy - hw, cz - hh))
        v1 = bm.verts.new((xf, cy + hw, cz - hh))
        v2 = bm.verts.new((xf, cy + hw, cz + hh))
        v3 = bm.verts.new((xf, cy - hw, cz + hh))
        b0 = bm.verts.new((xb, cy - hw, cz - hh))
        b1 = bm.verts.new((xb, cy + hw, cz - hh))
        b2 = bm.verts.new((xb, cy + hw, cz + hh))
        b3 = bm.verts.new((xb, cy - hw, cz + hh))
        if sign > 0:
            bm.faces.new((v1, v0, v3, v2))
        else:
            bm.faces.new((v0, v1, v2, v3))
        # Боковые смычки с кузовом (тонкий объём)
        for a, b, c, d in [(v0, v1, b1, b0), (v1, v2, b2, b1), (v2, v3, b3, b2), (v3, v0, b0, b3)]:
            bm.faces.new((a, b, c, d))
        obj = create_mesh_object(name, bm, mat_name=mat_name, col=col, parent=parent, smooth=False)
        # На правом борту (+X, смотрим в -X) слева -Y, справа +Y -> Y растёт слева направо -> flip_x=False!
        # На левом борту (-X, смотрим в +X) слева +Y, справа -Y -> Y убывает слева направо -> flip_x=True!
        assign_planar_uv(obj.data, axis="X", flip_x=(sign < 0), flip_y=False)
        return obj
    else:
        yf = cy + sign * 0.003
        yb = cy - sign * t
        v0 = bm.verts.new((cx - hw, yf, cz - hh))
        v1 = bm.verts.new((cx + hw, yf, cz - hh))
        v2 = bm.verts.new((cx + hw, yf, cz + hh))
        v3 = bm.verts.new((cx - hw, yf, cz + hh))
        b0 = bm.verts.new((cx - hw, yb, cz - hh))
        b1 = bm.verts.new((cx + hw, yb, cz - hh))
        b2 = bm.verts.new((cx + hw, yb, cz + hh))
        b3 = bm.verts.new((cx - hw, yb, cz + hh))
        if sign > 0:
            bm.faces.new((v1, v0, v3, v2))
        else:
            bm.faces.new((v0, v1, v2, v3))
        for a, b, c, d in [(v0, v1, b1, b0), (v1, v2, b2, b1), (v2, v3, b3, b2), (v3, v0, b0, b3)]:
            bm.faces.new((a, b, c, d))
        obj = create_mesh_object(name, bm, mat_name=mat_name, col=col, parent=parent, smooth=False)
        assign_planar_uv(obj.data, axis="Y", flip_x=(sign > 0), flip_y=False)
        return obj


def _build_oval_optics_assembly(tag, end_sign, col, parent):
    """Строит знаковые скруглённо-овальные блоки сдвоенных круглых фар + поворотники/габариты
    на передней (A, end_sign=+1) и задней (C, end_sign=-1) масках DUEWAG NGT 6C!
    """
    z_hl = 0.685
    y_hl = S.nose_y_profile(z_hl) - 0.004

    for sx, slbl in [(-1.0, "L"), (1.0, "R")]:
        xc = sx * 0.705
        # Хромированный ободок по периметру овального блока фар
        make_box(f"Optics{tag}_{slbl}_HousingBack", (0.34, 0.045, 0.135),
                 location=(xc, end_sign * (y_hl + 0.008), z_hl), bevel=0.015,
                 mat_name="trim_black_matte", col=col, parent=parent)

        if end_sign > 0:
            # --- ПЕРЕДНЯЯ МАСКА A: 2 круглые галогенные фары + наружный янтарный поворотник! ---
            # Внутренняя круглая фара (дальний/ПТФ) и центральная круглая фара (ближний)
            lamps = [
                ("InnerLamp", xc - sx * 0.095, 0.052, "chrome", "headlight_bulb_glow", "glass_headlight"),
                ("MidLamp",   xc + sx * 0.020, 0.056, "chrome", "headlight_bulb_glow", "glass_headlight"),
            ]
            for lname, lx, rad, rmat, bmat, lmat in lamps:
                # Внешний хромированный ободок-отражатель
                make_hollow_cylinder(f"Optics{tag}_{slbl}_{lname}_Ring", r_outer=rad, r_inner=rad - 0.009,
                                     depth=0.042, segments=28, axis="Y",
                                     location=(lx, end_sign * (y_hl + 0.022), z_hl),
                                     mat_name="chrome", col=col, parent=parent)
                # Параболическая чаша отражателя
                make_cylinder(f"Optics{tag}_{slbl}_{lname}_Reflector", radius=rad - 0.007, r_top=rad * 0.35,
                              depth=0.032, segments=24, axis="Y",
                              location=(lx, end_sign * (y_hl + 0.012), z_hl),
                              mat_name=rmat, col=col, parent=parent)
                # Лампа накаливания с колпачком
                make_cylinder(f"Optics{tag}_{slbl}_{lname}_Bulb", radius=0.016, depth=0.026,
                              segments=16, axis="Y",
                              location=(lx, end_sign * (y_hl + 0.022), z_hl),
                              mat_name=bmat, col=col, parent=parent)
                # Рифлёная стеклянная линза фары
                make_cylinder(f"Optics{tag}_{slbl}_{lname}_Lens", radius=rad - 0.004, depth=0.010,
                              segments=28, axis="Y",
                              location=(lx, end_sign * (y_hl + 0.038), z_hl),
                              bevel=0.003, mat_name=lmat, col=col, parent=parent)

            # Наружный янтарный поворотник (скруглённый сектор по внешнему краю овала!)
            make_box(f"Optics{tag}_{slbl}_TurnSignal", (0.068, 0.034, 0.112),
                     location=(xc + sx * 0.125, end_sign * (y_hl + 0.026), z_hl),
                     bevel=0.016, mat_name="amber_bulb", col=col, parent=parent)
        else:
            # --- ЗАДНЯЯ МАСКА C (08_taillight.jpg): двусторонний блок: красный стоп/габарит + задний ход + поворотник! ---
            # Внутренний круглый красный габарит/стоп (Ø112 мм)
            lx_red = xc - sx * 0.095
            make_hollow_cylinder(f"Optics{tag}_{slbl}_RedStop_Ring", r_outer=0.056, r_inner=0.046,
                                 depth=0.044, segments=28, axis="Y",
                                 location=(lx_red, end_sign * (y_hl + 0.024), z_hl),
                                 mat_name="chrome", col=col, parent=parent)
            make_cylinder(f"Optics{tag}_{slbl}_RedStop_Lens", radius=0.052, depth=0.024,
                          segments=28, axis="Y",
                          location=(lx_red, end_sign * (y_hl + 0.036), z_hl),
                          bevel=0.006, mat_name="taillight_red", col=col, parent=parent)

            # Средний круглый блок (красный габарит/противотуманка + белый центр обратного хода!)
            lx_mid = xc + sx * 0.020
            make_hollow_cylinder(f"Optics{tag}_{slbl}_TailMid_Ring", r_outer=0.056, r_inner=0.046,
                                 depth=0.044, segments=28, axis="Y",
                                 location=(lx_mid, end_sign * (y_hl + 0.024), z_hl),
                                 mat_name="chrome", col=col, parent=parent)
            make_cylinder(f"Optics{tag}_{slbl}_TailMid_Red", radius=0.052, depth=0.022,
                          segments=28, axis="Y",
                          location=(lx_mid, end_sign * (y_hl + 0.035), z_hl),
                          bevel=0.005, mat_name="taillight_red", col=col, parent=parent)
            make_cylinder(f"Optics{tag}_{slbl}_TailMid_Rev", radius=0.024, depth=0.012,
                          segments=20, axis="Y",
                          location=(lx_mid, end_sign * (y_hl + 0.044), z_hl),
                          bevel=0.003, mat_name="reverse_white_lens", col=col, parent=parent)

            # Наружный янтарный поворотник
            make_box(f"Optics{tag}_{slbl}_TurnSignal", (0.068, 0.036, 0.112),
                     location=(xc + sx * 0.125, end_sign * (y_hl + 0.032), z_hl),
                     bevel=0.016, mat_name="amber_bulb", col=col, parent=parent)

        # Верхние маркерные габаритные огни в углах под крышей (белые спереди, красные сзади)
        y_top_m = S.nose_y_profile(2.96) + 0.004
        make_box(f"Optics{tag}_{slbl}_TopMarkerBase", (0.088, 0.026, 0.036),
                 location=(sx * 0.78, end_sign * y_top_m, 2.96), bevel=0.005,
                 mat_name="trim_black_matte", col=col, parent=parent)
        make_box(f"Optics{tag}_{slbl}_TopMarkerLens", (0.072, 0.020, 0.024),
                 location=(sx * 0.78, end_sign * (y_top_m + 0.010), 2.96), bevel=0.004,
                 mat_name="headlight_bulb_glow" if end_sign > 0 else "taillight_red",
                 col=col, parent=parent)

    # Центральный верхний стоп-сигнал / хвостовой габарит (над лобовым под табло)
    y_c_m = S.nose_y_profile(2.47) + 0.006
    make_box(f"Optics{tag}_CenterMarker", (0.28, 0.024, 0.030),
             location=(0.0, end_sign * y_c_m, 2.47), bevel=0.004,
             mat_name="headlight_bulb_glow" if end_sign > 0 else "taillight_red",
             col=col, parent=parent)


def _build_wipers_and_mirrors(tag, end_sign, col, parent):
    """Строит пантографный трамвайный дворник и боковые зеркала заднего вида кабины A/C."""
    # 1. Пантографный дворник (крепится в чёрной подоконной раме, как на фото c02, c03!)
    y_ws = S.nose_y_profile(1.02) + 0.018
    # Ось привода дворника (справа от центра, уходит в раму)
    make_cylinder(f"Wiper{tag}_Shaft", radius=0.016, depth=0.055, axis="Y",
                  location=(-0.38 * end_sign, end_sign * (y_ws - 0.010), 1.015),
                  mat_name="trim_black_matte", col=col, parent=parent)
    # Двойной параллельный поводок + длинная щётка стеклоочистителя
    p_base = Vector((-0.38 * end_sign, end_sign * (y_ws + 0.014), 1.015))
    p_mid = Vector((0.05 * end_sign, end_sign * (S.nose_y_profile(1.48) + 0.026), 1.48))
    p_tip = Vector((0.36 * end_sign, end_sign * (S.nose_y_profile(1.88) + 0.026), 1.88))
    make_tube_along_points(f"Wiper{tag}_ArmMain", [p_base, p_mid], radius=0.009, segments=10, samples=8,
                           mat_name="trim_black_matte", col=col, parent=parent)
    make_tube_along_points(f"Wiper{tag}_ArmAux",
                           [p_base + Vector((0.035 * end_sign, 0, 0)), p_mid + Vector((0.025 * end_sign, 0, -0.02))],
                           radius=0.006, segments=8, samples=8,
                           mat_name="trim_black_matte", col=col, parent=parent)
    make_tube_along_points(f"Wiper{tag}_Blade",
                           [p_mid + Vector((-0.26 * end_sign, -end_sign * 0.06, -0.34)), p_mid, p_tip],
                           radius=0.008, segments=8, samples=10,
                           mat_name="rubber_black", col=col, parent=parent)

    # 2. Наружные зеркала заднего вида по обеим сторонам кабины (складываемые штанги на стойке A!)
    for sx, slbl in [(-1.0, "L"), (1.0, "R")]:
        z_m = 2.08
        y_m_base = S.nose_y_profile(z_m) - 0.055
        x_m_base = sx * S.nose_half_width(y_m_base, z_m)
        # Крепёжный кронштейн на A-стойке (внахлёст!)
        make_box(f"Mirror{tag}_{slbl}_Mount", (0.050, 0.065, 0.095),
                 location=(x_m_base - sx * 0.012, end_sign * y_m_base, z_m), bevel=0.006,
                 mat_name="trim_black_matte", col=col, parent=parent)
        # Изогнутая трубчатая дуга зеркала (выходит вперёд и наружу для идеального обзора дверей!)
        pts_arm = [
            Vector((x_m_base, end_sign * y_m_base, z_m + 0.02)),
            Vector((x_m_base + sx * 0.22, end_sign * (y_m_base + 0.14), z_m + 0.05)),
            Vector((x_m_base + sx * 0.26, end_sign * (y_m_base + 0.16), z_m - 0.16)),
        ]
        make_tube_along_points(f"Mirror{tag}_{slbl}_Arm", pts_arm, radius=0.011, segments=10, samples=14,
                               mat_name="trim_black_matte", col=col, parent=parent)
        # Корпус зеркала (аэродинамический прямоугольный кожух) + зеркальное полотно
        m_pos = Vector((x_m_base + sx * 0.26, end_sign * (y_m_base + 0.16), z_m - 0.18))
        make_box(f"Mirror{tag}_{slbl}_Housing", (0.145, 0.058, 0.340),
                 location=m_pos, bevel=0.014, mat_name="trim_black_matte", col=col, parent=parent)
        make_box(f"Mirror{tag}_{slbl}_Glass", (0.124, 0.014, 0.312),
                 location=m_pos + Vector((0.0, -end_sign * 0.026, 0.0)), bevel=0.002,
                 mat_name="mirror_chrome", col=col, parent=parent)


def _build_pantograph_and_hv_roof(root, col):
    """Строит высоковольтный полупантограф (Stemmann/Schunk) на крыше секции A
    (на 4 ребристых фарфоровых изоляторах) с точным кинематическим ригом под драйвер open_hood!
    Также прокладывает высоковольтные кабели 600V DC по крыше через гармошки AB и BC!
    """
    yb = S.Y_PANTO_BASE  # +9.950
    zb = S.Z_ROOF_DECK   # 3.040

    # 1. 4 массивных ребристых фарфоровых изолятора (жёстко стоят на крыше секции A!)
    iso_coords = [
        (-0.46, yb + 0.62), (0.46, yb + 0.62),
        (-0.46, yb - 0.62), (0.46, yb - 0.62),
    ]
    for idx, (ix, iy) in enumerate(iso_coords):
        # Нижний стальной фланец в крышу
        make_cylinder(f"Panto_Iso_{idx+1}_BaseFlange", radius=0.068, depth=0.045, segments=20, axis="Z",
                      location=(ix, iy, zb + 0.010), mat_name="machined_steel", col=col, parent=root)
        # Сердечник изолятора + 4 керамические ребристые «юбки»
        make_cylinder(f"Panto_Iso_{idx+1}_Core", radius=0.036, depth=0.145, segments=20, axis="Z",
                      location=(ix, iy, zb + 0.092), mat_name="ceramic_insulator", col=col, parent=root)
        for ri in range(4):
            make_cylinder(f"Panto_Iso_{idx+1}_Shed_{ri+1}", radius=0.064, r_top=0.042, depth=0.022,
                          segments=24, axis="Z", location=(ix, iy, zb + 0.048 + ri * 0.032),
                          mat_name="ceramic_insulator", col=col, parent=root)
        # Верхний фланец изолятора к раме пантографа
        make_cylinder(f"Panto_Iso_{idx+1}_TopFlange", radius=0.056, depth=0.028, segments=20, axis="Z",
                      location=(ix, iy, zb + 0.168), mat_name="machined_steel", col=col, parent=root)

    # 2. Несущая стальная рама основания полупантографа (на высоте Z = zb + 0.185 = 3.225 м!)
    z_frame = zb + 0.185
    for sx, slbl in [(-1.0, "L"), (1.0, "R")]:
        make_box(f"Panto_BaseFrame_Long_{slbl}", (0.065, 1.38, 0.045),
                 location=(sx * 0.46, yb, z_frame), bevel=0.005,
                 mat_name="pantograph_steel", col=col, parent=root)
    for e_lbl, ey in [("Front", yb + 0.62), ("Mid", yb + 0.08), ("Rear", yb - 0.62)]:
        make_box(f"Panto_BaseFrame_Cross_{e_lbl}", (1.02, 0.068, 0.048),
                 location=(0.0, ey, z_frame), bevel=0.005,
                 mat_name="pantograph_steel", col=col, parent=root)

    # Пружинный привод подъёма и пневмоцилиндр в основании полупантографа (красные пружины!)
    for sx, slbl in [(-1.0, "L"), (1.0, "R")]:
        make_coil_spring(f"Panto_LiftSpring_{slbl}", radius=0.034, wire_radius=0.006, height=0.42,
                         turns=10.0, location=(sx * 0.24, yb + 0.26, z_frame + 0.048),
                         rotation=(math.pi * 0.5, 0.0, 0.0), mat_name="pantograph_red", col=col, parent=root)
        make_box(f"Panto_SpringBracket_{slbl}", (0.048, 0.085, 0.085),
                 location=(sx * 0.24, yb + 0.04, z_frame + 0.042), bevel=0.004,
                 mat_name="pantograph_steel", col=col, parent=root)
    make_cylinder("Panto_ActuatorCyl", radius=0.046, depth=0.46, segments=20, axis="Y",
                  location=(0.0, yb + 0.22, z_frame + 0.052),
                  mat_name="pantograph_red", col=col, parent=root)

    # 3. КИНЕМАТИЧЕСКИЙ РИГ ПОЛУПАНТОГРАФА (точно как на фото c01: колено смотрит НАЗАД к -Y!)
    # Пивот 1: Передний главный шарнир нижнего рычага
    y_piv1 = yb + 0.56
    z_piv1 = z_frame + 0.055
    panto_lower_piv = make_empty("Panto_LowerArm_Pivot", location=(0.0, y_piv1, z_piv1),
                                 col=col, parent=root, size=0.08)
    # Ось нижнего шарнира и подшипниковые опоры на раме
    make_cylinder("Panto_MainHingeAxle", radius=0.028, depth=0.96, segments=20, axis="X",
                  location=(0.0, y_piv1, z_piv1), mat_name="machined_steel", col=col, parent=root)
    for sx, slbl in [(-1.0, "L"), (1.0, "R")]:
        make_box(f"Panto_MainHingePost_{slbl}", (0.055, 0.095, 0.095),
                 location=(sx * 0.46, y_piv1, z_frame + 0.038), bevel=0.005,
                 mat_name="pantograph_steel", col=col, parent=root)

    # Нижний силовой рычаг (длина L1 = 1.48 м, идёт от (0,0,0) назад к колену (0, -1.48, +0.16)!)
    L1 = 1.48
    dz1 = 0.16
    p_knee_local = Vector((0.0, -L1, dz1))
    # Основная наклонная прямоугольно-трубчатая балка + боковые подкосы-треугольник у основания
    make_tube_along_points("Panto_LowerArm_MainTube",
                           [Vector((0.0, 0.0, 0.0)), p_knee_local],
                           radius=0.032, segments=16, samples=6,
                           mat_name="pantograph_steel", col=col, parent=panto_lower_piv)
    for sx, slbl in [(-1.0, "L"), (1.0, "R")]:
        make_tube_along_points(f"Panto_LowerArm_Strut_{slbl}",
                               [Vector((sx * 0.38, 0.0, 0.0)), Vector((sx * 0.04, -0.58, 0.06))],
                               radius=0.018, segments=12, samples=4,
                               mat_name="pantograph_steel", col=col, parent=panto_lower_piv)
    # Тяга параллелограмма (параллельно нижней трубе)
    make_tube_along_points("Panto_LowerArm_SyncRod",
                           [Vector((0.09, -0.02, 0.055)), p_knee_local + Vector((0.09, 0.02, 0.055))],
                           radius=0.012, segments=10, samples=4,
                           mat_name="machined_steel", col=col, parent=panto_lower_piv)
    # Шарнир колена
    make_cylinder("Panto_KneeJoint", radius=0.038, depth=0.22, segments=20, axis="X",
                  location=p_knee_local, mat_name="pantograph_red", col=col, parent=panto_lower_piv)

    # Пивот 2: Верхний V-образный рычаг (дочерний к нижнему рычагу в точке колена!)
    panto_upper_piv = make_empty("Panto_UpperArm_Pivot", location=p_knee_local,
                                 col=col, parent=panto_lower_piv, size=0.08)
    L2 = 1.48
    dz2 = 0.14
    p_head_local = Vector((0.0, L2, dz2))
    # V-образная двойная трубчатая верхняя рама (идёт от колена вперёд к головке!)
    for sx, slbl in [(-1.0, "L"), (1.0, "R")]:
        make_tube_along_points(f"Panto_UpperArm_Tube_{slbl}",
                               [Vector((sx * 0.075, 0.0, 0.0)), Vector((sx * 0.34, L2, dz2))],
                               radius=0.018, segments=12, samples=6,
                               mat_name="pantograph_steel", col=col, parent=panto_upper_piv)
    # Поперечные распорки верхней V-рамы
    for fi, frac in enumerate([0.35, 0.72, 1.0]):
        w_f = 0.075 + (0.34 - 0.075) * frac
        make_cylinder(f"Panto_UpperArm_Cross_{fi+1}", radius=0.013, depth=w_f * 2.04, segments=12, axis="X",
                      location=(0.0, L2 * frac, dz2 * frac), mat_name="pantograph_steel", col=col, parent=panto_upper_piv)
    # Верхняя тяга стабилизации головки
    make_tube_along_points("Panto_UpperArm_SyncRod",
                           [Vector((0.09, 0.0, 0.055)), Vector((0.09, L2, dz2 + 0.055))],
                           radius=0.010, segments=10, samples=4,
                           mat_name="machined_steel", col=col, parent=panto_upper_piv)

    # Пивот 3: Головка токоприёмника (двойная угольная контактная лыжа с загнутыми рогами — всегда горизонтальна!)
    panto_head_piv = make_empty("Panto_Head_Pivot", location=p_head_local,
                                col=col, parent=panto_upper_piv, size=0.08)
    # Пружинная каретка головки
    for sx, slbl in [(-1.0, "L"), (1.0, "R")]:
        make_box(f"Panto_Head_Carrier_{slbl}", (0.048, 0.28, 0.058),
                 location=(sx * 0.34, 0.0, 0.035), bevel=0.005,
                 mat_name="pantograph_red", col=col, parent=panto_head_piv)
    # 2 параллельные контактные лыжи (длина 1.56 м по X!) с чёрными графитовыми вставками и загнутыми вниз рогами
    for si, sy in enumerate([-0.105, 0.105]):
        make_box(f"Panto_Strip_Carrier_{si+1}", (1.16, 0.046, 0.024),
                 location=(0.0, sy, 0.068), bevel=0.004,
                 mat_name="heatsink_alu", col=col, parent=panto_head_piv)
        make_box(f"Panto_Strip_Carbon_{si+1}", (1.10, 0.036, 0.020),
                 location=(0.0, sy, 0.086), bevel=0.003,
                 mat_name="pantograph_carbon", col=col, parent=panto_head_piv)
        # Изогнутые боковые рога (для плавного захвата воздушных стрелок контактной сети!)
        for sx, slbl in [(-1.0, "L"), (1.0, "R")]:
            horn_pts = [
                Vector((sx * 0.56, sy, 0.072)),
                Vector((sx * 0.72, sy, 0.056)),
                Vector((sx * 0.84, sy, -0.015)),
            ]
            make_tube_along_points(f"Panto_Horn_{si+1}_{slbl}", horn_pts, radius=0.010, segments=10, samples=10,
                                   mat_name="heatsink_alu", col=col, parent=panto_head_piv)
    # Соединительные дуги рогов по краям (связывают переднюю и заднюю лыжи!)
    for sx, slbl in [(-1.0, "L"), (1.0, "R")]:
        make_cylinder(f"Panto_HornBridge_{slbl}", radius=0.010, depth=0.22, segments=10, axis="Y",
                      location=(sx * 0.84, 0.0, -0.015), mat_name="heatsink_alu", col=col, parent=panto_head_piv)

    # 4. Высоковольтная шина 600V DC от пантографа к главному выключателю и дальше к инвертору в секции B и к C!
    # Оранжевые бронированные высоковольтные кабели на опорных изоляторах вдоль крыши!
    hv_pts_AB = [
        Vector((-0.46, yb - 0.62, z_frame)),
        Vector((-0.46, 7.50, zb + 0.085)),
        Vector((-0.42, 4.35, zb + 0.085)),
        Vector((-0.42, 3.85, zb + 0.145)),  # гибкая петля над гармошкой AB!
        Vector((-0.42, 3.35, zb + 0.085)),
        Vector((-0.36, 1.60, zb + 0.105)),
    ]
    make_tube_along_points("HV_Cable_600V_A_to_B", hv_pts_AB, radius=0.022, segments=12, samples=32,
                           mat_name="hv_cable_orange", col=col, parent=root)
    hv_pts_BC = [
        Vector((0.36, -1.60, zb + 0.105)),
        Vector((0.42, -3.35, zb + 0.085)),
        Vector((0.42, -3.85, zb + 0.145)),  # гибкая петля над гармошкой BC!
        Vector((0.42, -4.35, zb + 0.085)),
        Vector((0.42, -8.80, zb + 0.085)),
        Vector((0.36, -9.80, zb + 0.045)),
    ]
    make_tube_along_points("HV_Cable_600V_B_to_C", hv_pts_BC, radius=0.022, segments=12, samples=32,
                           mat_name="hv_cable_orange", col=col, parent=root)

    # Опорные изоляторы-клипсы кабеля по крыше (чтобы кабель был жёстко прикреплён!)
    for iy in [7.50, 5.20, 4.35, 3.35, 2.20]:
        make_cylinder(f"HV_CableClamp_AB_{iy:.1f}", radius=0.036, depth=0.095, segments=14, axis="Z",
                      location=(-0.42, iy, zb + 0.045), mat_name="ceramic_insulator", col=col, parent=root)
    for iy in [-2.20, -3.35, -4.35, -6.50, -8.80]:
        make_cylinder(f"HV_CableClamp_BC_{abs(iy):.1f}", radius=0.036, depth=0.095, segments=14, axis="Z",
                      location=(0.42, iy, zb + 0.045), mat_name="ceramic_insulator", col=col, parent=root)

    return {
        "lower": panto_lower_piv,
        "upper": panto_upper_piv,
        "head": panto_head_piv,
    }


def _build_side_displays_louvers_and_decals(root, col):
    """Боковые LED-табло '8 Zentrum', рельефные вентиляционные жалюзи на фальшбортах (как на c01, c02),
    боковые повторители поворотников, деколи 'DriveSim.org · DriveSim Transit' и номера '451/451A/451B'!
    """
    for sx, slbl in [(-1.0, "L"), (1.0, "R")]:
        # 1. Боковые янтарные LED-табло '8 Zentrum' в верхнем фризе секции B (центр Y=0, как на c01!)
        #    и в секциях A (Y=+8.5) и C (Y=-8.5)
        for tname, ty in [("A", 8.55), ("B", 0.00), ("C", -8.55)]:
            make_box(f"SideLED_{tname}_{slbl}_Box", (0.042, 0.78, 0.25),
                     location=(sx * (S.HALF_W - 0.012), ty, 2.66), bevel=0.006,
                     mat_name="gloss_black", col=col, parent=root)
            _make_decal_quad(f"SideLED_{tname}_{slbl}_Screen",
                             (sx * (S.HALF_W + 0.009), ty, 2.66), 0.72, 0.20,
                             "X", sx, "led_side_8", col, root)

        # 2. Вентиляционные решётки-жалюзи тяговых блоков в нижней части борта (как на фото c01, c02!)
        for v_lbl, vy in [("A1", 8.05), ("C1", -8.05)]:
            make_box(f"SideLouver_{v_lbl}_{slbl}_Frame", (0.022, 0.44, 0.34),
                     location=(sx * (S.HALF_W - 0.002), vy, 0.56), bevel=0.003,
                     mat_name="trim_black_matte", col=col, parent=root)
            for li in range(7):
                make_box(f"SideLouver_{v_lbl}_{slbl}_Slat_{li+1}", (0.018, 0.39, 0.016),
                         location=(sx * (S.HALF_W + 0.006), vy, 0.43 + li * 0.042),
                         rotation=(0.0, sx * 0.32, 0.0), mat_name="livery_drivesim_blue", col=col, parent=root)

        # 3. Боковые оранжевые повторители поворотников у кабин A и C и по центру B
        for b_lbl, by, bz in [("A", 12.15, 0.92), ("B", 0.00, 0.92), ("C", -12.15, 0.92)]:
            make_box(f"SideBlink_{b_lbl}_{slbl}_Base", (0.024, 0.135, 0.042),
                     location=(sx * (S.HALF_W + 0.002), by, bz), bevel=0.005,
                     mat_name="trim_black_matte", col=col, parent=root)
            make_box(f"SideBlink_{b_lbl}_{slbl}_Lens", (0.020, 0.115, 0.028),
                     location=(sx * (S.HALF_W + 0.010), by, bz), bevel=0.004,
                     mat_name="amber_bulb", col=col, parent=root)

        # 4. Деколи 'DriveSim.org · DriveSim Transit' на белой подоконной полосе секций A, B, C
        for d_lbl, dy in [("A", 9.85), ("B", 0.00), ("C", -9.85)]:
            _make_decal_quad(f"Decal_DriveSim_{d_lbl}_{slbl}",
                             (sx * S.HALF_W, dy, 0.905), 2.05, 0.220,
                             "X", sx, "decal_drivesim", col, root)

        # 5. Бортовые номера '451A' (на кабине A) и '451B' (на кабине C) строго как на c01, c02, c06!
        #    Размещаем в синей зоне на |Y| = 12.18 (ровная боковина прямо за кабиной!)
        _make_decal_quad(f"FleetNum_451A_{slbl}",
                         (sx * S.HALF_W, 12.18, 0.48), 0.36, 0.145,
                         "X", sx, "decal_num_451A", col, root)
        _make_decal_quad(f"FleetNum_451B_{slbl}",
                         (sx * S.HALF_W, -12.18, 0.48), 0.36, 0.145,
                         "X", sx, "decal_num_451B", col, root)

    # 6. Фронтальные бортовые номера '451' на передней и задней маске (справа от буфера, как на c02, c03!)
    for tag, esign in [("A", 1.0), ("C", -1.0)]:
        y_n = S.nose_y_profile(0.525) + 0.015
        _make_decal_quad(f"FleetNum_Front_{tag}_451",
                         (-0.46 * esign, esign * y_n, 0.525), 0.28, 0.115,
                         "Y", esign, "decal_num_451", col, root)

        # 3D-шильдик DUEWAG NGT 6C (FONT -> конвертируется в Mesh в assemble.py!)
        fcurve = bpy.data.curves.new(f"Badge_DUEWAG_{tag}", type="FONT")
        fcurve.body = "DUEWAG  NGT 6C"
        fcurve.size = 0.052
        fcurve.extrude = 0.009
        fcurve.align_x = "CENTER"
        fcurve.align_y = "CENTER"
        fobj = bpy.data.objects.new(f"Badge_DUEWAG_{tag}", fcurve)
        fobj.location = (0.0, esign * (S.nose_y_profile(0.910) + 0.020), 0.910)
        fobj.rotation_euler = (math.pi * 0.5, 0.0, math.pi if esign > 0 else 0.0)
        from materials import get_material
        fobj.data.materials.append(get_material("chrome"))
        col.objects.link(fobj)
        fobj.parent = root


def build_exterior_details(root):
    """Главная функция сборки оптики, зеркал, дворников, полупантографа и деколей DriveSim Transit."""
    col = get_or_create_collection("02_Exterior_Optics_Pantograph_Decals")

    for tag, esign in [("A", 1.0), ("C", -1.0)]:
        _build_oval_optics_assembly(tag, esign, col, root)
        _build_wipers_and_mirrors(tag, esign, col, root)

    panto_pivots = _build_pantograph_and_hv_roof(root, col)
    _build_side_displays_louvers_and_decals(root, col)

    return panto_pivots
