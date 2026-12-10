# -*- coding: utf-8 -*-
"""
Трансмиссия VW Golf IV 1.9 TDI (AHF, PQ34) — поперечная компоновка:
- Двухмассовый маховик (DMF), ведомый диск сцепления с 6 демпферными пружинами,
  нажимная корзина с 18 лепестками диафрагменной пружины и выжимной подшипник
  на левом торце поперечного коленвала (X = -0.085);
- Поперечная 5-ступенчатая МКПП VW 02J (алюминиевый оребрённый картер X = -0.09..-0.445),
  тросовая кулиса переключения с противовесом сверху, стартер на колоколе;
- ПОЛНЫЕ ВНУТРЕННОСТИ 5-МКПП 02J ДЛЯ ОБУЧЕНИЯ МЕХАНИКОВ:
  первичный вал (вдоль X), вторичный вал (вдоль X), 5 пар косозубых шестерён (1..5 передача) +
  шестерня заднего хода, 3 бронзовых синхронизатора с вилками, главная пара и дифференциал на оси передних колёс;
- Приводные валы РАЗНОЙ ДЛИНЫ (короткий левый и длинный правый!) со внутренними и наружными ШРУСами
  в гофрированных пыльниках прямо к передним поворотным кулакам!
"""

import math
import bpy
import bmesh
from mathutils import Vector

import specs as S
from geom_utils import (
    get_or_create_collection, make_empty, create_mesh_object,
    make_box, make_cylinder, make_hollow_cylinder, make_tube_along_points,
)


def _make_gear_wheel(name, x_loc, y_loc, z_loc, r_pitch, width, n_teeth, mat_name, col, parent):
    """Строит настоящую цилиндрическую шестерню с осью вдоль X и объёмными зубьями."""
    bm = bmesh.new()
    r_root = r_pitch - 0.0032
    r_tip = r_pitch + 0.0028
    r_hub = max(0.012, r_pitch * 0.36)
    hw = width * 0.5
    pts_per_tooth = 4
    n_tot = n_teeth * pts_per_tooth

    ring_l, ring_r = [], []
    hub_l, hub_r = [], []
    for i in range(n_tot):
        a = 2.0 * math.pi * i / n_tot
        phase = i % pts_per_tooth
        r = r_tip if phase in (1, 2) else r_root
        ca, sa = math.cos(a), math.sin(a)
        ring_l.append(bm.verts.new(Vector((x_loc - hw, y_loc + r * ca, z_loc + r * sa))))
        ring_r.append(bm.verts.new(Vector((x_loc + hw, y_loc + r * ca, z_loc + r * sa))))
        hub_l.append(bm.verts.new(Vector((x_loc - hw, y_loc + r_hub * ca, z_loc + r_hub * sa))))
        hub_r.append(bm.verts.new(Vector((x_loc + hw, y_loc + r_hub * ca, z_loc + r_hub * sa))))

    for i in range(n_tot):
        j = (i + 1) % n_tot
        bm.faces.new((ring_l[i], ring_l[j], ring_r[j], ring_r[i]))
        bm.faces.new((ring_l[i], hub_l[i], hub_l[j], ring_l[j]))
        bm.faces.new((ring_r[j], hub_r[j], hub_r[i], ring_r[i]))
        bm.faces.new((hub_l[i], hub_r[i], hub_r[j], hub_l[j]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return create_mesh_object(name, bm, mat_name=mat_name, col=col, parent=parent,
                              smooth=False, edge_split_deg=None)


def build_drivetrain_and_gearbox(root_parent, eng_root, crank_piv):
    """Собирает сцепление DMF, поперечную 5-МКПП 02J с внутренними валами/шестернями и ШРУСы."""
    col = get_or_create_collection("08_Drivetrain_Clutch_02J")

    # Все элементы сцепления и КПП строим соосно с поперечным ДВС (в локальной системе eng_root или мировых)!
    # Напомним: eng_root стоит в (X=0.130, Y=1.445, Z=0.335), поворот (+12° по X).
    # Левый торец блока (плоскость маховика): X_loc = -0.215 (X_world = -0.085)!
    x_dmf = -0.215

    # 1. ДВУХМАССОВЫЙ МАХОВИК (DMF) + СЦЕПЛЕНИЕ 228 мм (вращается вместе с crank_piv!)
    make_cylinder("Clutch_DMF_PrimaryMass", radius=0.136, depth=0.022, segments=36,
                  axis="X", location=(x_dmf, 0.0, 0.0), bevel=0.004,
                  mat_name="forged_steel", col=col, parent=crank_piv)
    # Зубчатый венец стартера на маховике
    _make_gear_wheel("Clutch_DMF_StarterRingGear", x_dmf + 0.008, 0.0, 0.0,
                     r_pitch=0.141, width=0.012, n_teeth=42, mat_name="forged_steel",
                     col=col, parent=crank_piv)
    make_cylinder("Clutch_DMF_SecondaryMass", radius=0.124, depth=0.016, segments=32,
                  axis="X", location=(x_dmf - 0.020, 0.0, 0.0), bevel=0.003,
                  mat_name="machined_steel", col=col, parent=crank_piv)

    # Ведомый диск сцепления с фрикционной накладкой и 6 демпферными пружинами!
    make_hollow_cylinder("Clutch_FrictionDisc_Lining", r_outer=0.114, r_inner=0.072, depth=0.009,
                         segments=32, axis="X", location=(x_dmf - 0.036, 0.0, 0.0),
                         mat_name="friction_pad", col=col, parent=eng_root)
    make_cylinder("Clutch_FrictionDisc_Hub", radius=0.074, depth=0.014, segments=24,
                  axis="X", location=(x_dmf - 0.036, 0.0, 0.0),
                  mat_name="machined_steel", col=col, parent=eng_root)
    for i_sp in range(6):
        a = 2.0 * math.pi * i_sp / 6.0
        make_cylinder(f"Clutch_DamperSpring_{i_sp+1}", radius=0.009, depth=0.028, segments=10,
                      axis="Z", location=(x_dmf - 0.036, 0.052 * math.cos(a), 0.052 * math.sin(a)),
                      rotation=(a + math.pi * 0.5, 0.0, 0.0), mat_name="forged_steel",
                      col=col, parent=eng_root)

    # Нажимная корзина сцепления + 18 лепестков диафрагменной пружины + выжимной подшипник!
    make_hollow_cylinder("Clutch_PressurePlate_Cover", r_outer=0.126, r_inner=0.082, depth=0.028,
                         segments=32, axis="X", location=(x_dmf - 0.052, 0.0, 0.0),
                         mat_name="chassis_black", col=col, parent=eng_root)
    for il in range(18):
        a = 2.0 * math.pi * il / 18.0
        make_box(f"Clutch_DiaphragmFinger_{il+1}", size=(0.004, 0.009, 0.052),
                 location=(x_dmf - 0.068, 0.054 * math.cos(a), 0.054 * math.sin(a)),
                 rotation=(a + math.pi * 0.5, 0.16, 0.0), mat_name="forged_steel",
                 col=col, parent=eng_root)
    make_hollow_cylinder("Clutch_Release_Bearing", r_outer=0.032, r_inner=0.018, depth=0.024,
                         segments=22, axis="X", location=(x_dmf - 0.088, 0.0, 0.0),
                         mat_name="machined_steel", col=col, parent=eng_root)

    # 2. АЛЮМИНИЕВЫЙ ОРЕБРЁННЫЙ КАРТЕР ПОПЕРЕЧНОЙ 5-МКПП VW 02J (от X_loc=-0.205 до -0.575!)
    # Колокол сцепления (состыкован с блоком 1.9 TDI!)
    make_cylinder("Gearbox_02J_Bellhousing", radius=0.162, depth=0.135, segments=32,
                  axis="X", location=(x_dmf - 0.058, 0.0, 0.0), bevel=0.014,
                  mat_name="cast_aluminum", col=col, parent=eng_root)
    # Основной картер шестерён 5-МКПП 02J
    make_box("Gearbox_02J_MainCase", size=(0.245, 0.230, 0.220),
             location=(x_dmf - 0.225, -0.032, -0.010), bevel=0.026,
             mat_name="cast_aluminum", col=col, parent=eng_root)
    # Торцевая крышка 5-й передачи (левый торец КПП!)
    make_cylinder("Gearbox_02J_5thGear_EndCover", radius=0.088, depth=0.048, segments=24,
                  axis="X", location=(x_dmf - 0.352, -0.025, -0.005), bevel=0.012,
                  mat_name="chassis_black", col=col, parent=eng_root)
    # Картер дифференциала сзади КПП 02J (совпадает с передней осью Y=1.3405!)
    make_cylinder("Gearbox_02J_DiffCase", radius=0.105, depth=0.165, segments=26,
                  axis="X", location=(x_dmf - 0.145, -0.108, -0.008), bevel=0.014,
                  mat_name="cast_aluminum", col=col, parent=eng_root)
    # Стартер 1.9 TDI (установлен спереди колокола 02J, шестерня в зацеплении с венцом маховика!)
    make_cylinder("Starter_Motor_Main", radius=0.042, depth=0.165, segments=20,
                  axis="X", location=(x_dmf - 0.120, 0.155, 0.035), bevel=0.006,
                  mat_name="chassis_black", col=col, parent=eng_root)
    make_cylinder("Starter_Solenoid", radius=0.026, depth=0.105, segments=16,
                  axis="X", location=(x_dmf - 0.105, 0.185, 0.082), bevel=0.005,
                  mat_name="machined_steel", col=col, parent=eng_root)
    # Тросовая кулиса выбора передач VW 02J (башня сверху КПП + противовес!)
    make_cylinder("Gearbox_02J_ShiftTower", radius=0.034, depth=0.095, segments=18,
                  axis="Z", location=(x_dmf - 0.185, -0.015, 0.135), bevel=0.005,
                  mat_name="cast_aluminum", col=col, parent=eng_root)
    make_box("Gearbox_02J_ShiftCounterweight", size=(0.085, 0.046, 0.028),
             location=(x_dmf - 0.175, 0.035, 0.178), bevel=0.006,
             mat_name="forged_steel", col=col, parent=eng_root)
    # Два троса переключения передач от башни 02J в моторный щит -> рычаг КПП!
    for ic, dy_c in enumerate([-0.018, 0.018]):
        make_tube_along_points(f"Shifter_Cable_02J_{ic+1}",
                               [(x_dmf - 0.185, -0.035 + dy_c, 0.155),
                                (x_dmf - 0.130, -0.320 + dy_c, 0.120),
                                (-0.12, -0.520 + dy_c, 0.080)],
                               radius=0.0065, segments=8, samples=12,
                               mat_name="rubber_black", col=col, parent=eng_root)

    # 3. ВНУТРЕННИЕ ВАЛЫ, 5 ПАР ШЕСТЕРЁН, 3 БРОНЗОВЫХ СИНХРОНИЗАТОРА И ДИФФЕРЕНЦИАЛ 5-МКПП 02J!
    # Первичный вал (вдоль X: Y=0.0, Z=0.0) и вторичный вал (вдоль X: Y=-0.072, Z=-0.032)
    y_in, z_in = 0.0, 0.0
    y_out, z_out = -0.072, -0.032
    make_cylinder("GBX_02J_InputShaft", radius=0.013, depth=0.365, segments=18,
                  axis="X", location=(x_dmf - 0.195, y_in, z_in),
                  mat_name="machined_steel", col=col, parent=eng_root)
    make_cylinder("GBX_02J_OutputShaft", radius=0.015, depth=0.295, segments=18,
                  axis="X", location=(x_dmf - 0.228, y_out, z_out),
                  mat_name="machined_steel", col=col, parent=eng_root)

    # 5 пар шестерён (1..5 передачи от колокола к торцу!) + пара заднего хода!
    # Межосевое расстояние dist(in, out) = hypot(0.072, 0.032) = 0.0788 м
    dist_ax = math.hypot(y_out - y_in, z_out - z_in)
    gear_ratios = [
        ("1st", x_dmf - 0.135, 0.022, 16, 36),
        ("2nd", x_dmf - 0.175, 0.029, 20, 32),
        ("3rd", x_dmf - 0.225, 0.037, 24, 28),
        ("4th", x_dmf - 0.265, 0.044, 28, 24),
        ("5th", x_dmf - 0.335, 0.050, 32, 20),
    ]
    for gtag, gx, r_in, t_in, t_out in gear_ratios:
        r_out = dist_ax - r_in
        _make_gear_wheel(f"GBX_02J_Gear_{gtag}_Input", gx, y_in, z_in,
                         r_pitch=r_in, width=0.019, n_teeth=t_in,
                         mat_name="machined_steel", col=col, parent=eng_root)
        _make_gear_wheel(f"GBX_02J_Gear_{gtag}_Output", gx, y_out, z_out,
                         r_pitch=r_out, width=0.019, n_teeth=t_out,
                         mat_name="machined_steel", col=col, parent=eng_root)

    # 3 бронзовых кольца синхронизаторов (1-2 на вторичном, 3-4 на первичном, 5-я на торце) + вилки!
    synchros = [
        ("Synchro_1_2", x_dmf - 0.155, y_out, z_out, 0.042),
        ("Synchro_3_4", x_dmf - 0.245, y_in,  z_in,  0.038),
        ("Synchro_5",   x_dmf - 0.312, y_in,  z_in,  0.036),
    ]
    for sname, sx, sy, sz, sr in synchros:
        make_hollow_cylinder(f"GBX_02J_{sname}_BronzeRing", r_outer=sr, r_inner=sr - 0.011,
                             depth=0.016, segments=26, axis="X", location=(sx, sy, sz),
                             mat_name="synchro_bronze", col=col, parent=eng_root)
        make_box(f"GBX_02J_{sname}_ShiftFork", size=(0.012, 0.065, 0.075),
                 location=(sx, sy + 0.012, sz + 0.055), bevel=0.003,
                 mat_name="forged_steel", col=col, parent=eng_root)

    # Главная пара (ведомая шестерня дифференциала) + корпус дифференциала с сателлитами!
    _make_gear_wheel("GBX_02J_FinalDrive_RingGear", x_dmf - 0.112, -0.108, -0.012,
                     r_pitch=0.088, width=0.022, n_teeth=40, mat_name="forged_steel",
                     col=col, parent=eng_root)
    make_cylinder("GBX_02J_Differential_Carrier", radius=0.062, depth=0.115, segments=22,
                  axis="X", location=(x_dmf - 0.148, -0.108, -0.012), bevel=0.008,
                  mat_name="cast_iron_block", col=col, parent=eng_root)

    # 4. ПРИВОДНЫЕ ВАЛЫ РАЗНОЙ ДЛИНЫ (ШРУСы PQ34) ОТ ДИФФЕРЕНЦИАЛА К ПЕРЕДНИМ КОЛЁСАМ!
    # Выходные фланцы дифференциала в мировых координатах: Y = S.Y_FRONT_AXLE (1.3405), Z = S.Z_GBX_DIFF (0.318)!
    # Левый фланец: X = -0.185 -> левый кулак X = -0.665 (КОРОТКИЙ ШРУС 0.48 м!)
    # Правый фланец: X = -0.045 -> правый кулак X = +0.665 (ДЛИННЫЙ ШРУС 0.71 м — фирменная особенность поперечных VAG!)
    driveshafts = [
        ("L", -0.185, -0.665, 0.016),  # левый короткий сплошной вал
        ("R", -0.045,  0.665, 0.022),  # правый длинный полый трубчатый вал большего диаметра!
    ]
    for stag, x_in_cv, x_out_cv, r_shaft in driveshafts:
        p_in = Vector((x_in_cv, S.Y_FRONT_AXLE, S.Z_GBX_DIFF))
        p_out = Vector((x_out_cv, S.Y_FRONT_AXLE, S.TIRE_RADIUS))
        # Внутренний фланец КПП + внутренний ШРУС (трипоид) + гофрированный пыльник
        make_cylinder(f"CV_InnerFlange_{stag}", radius=0.048, depth=0.036, segments=20,
                      axis="X", location=p_in, mat_name="forged_steel", col=col, parent=root_parent)
        make_cylinder(f"CV_InnerBoot_{stag}", radius=0.044, depth=0.088, segments=18,
                      axis="X", location=p_in + Vector((math.copysign(0.055, x_out_cv - x_in_cv), 0.0, 0.0)),
                      bevel=0.014, mat_name="rubber_black", col=col, parent=root_parent)
        # Вал привода
        make_tube_along_points(f"DriveShaft_Axle_{stag}", [p_in, p_out], radius=r_shaft,
                               segments=14, samples=8, mat_name="chassis_black",
                               col=col, parent=root_parent)
        # Наружный ШРУС + пыльник у поворотного кулака
        make_cylinder(f"CV_OuterBoot_{stag}", radius=0.042, depth=0.082, segments=18,
                      axis="X", location=p_out - Vector((math.copysign(0.058, x_out_cv - x_in_cv), 0.0, 0.0)),
                      bevel=0.014, mat_name="rubber_black", col=col, parent=root_parent)
        make_cylinder(f"CV_OuterJoint_{stag}", radius=0.045, depth=0.048, segments=18,
                      axis="X", location=p_out - Vector((math.copysign(0.014, x_out_cv - x_in_cv), 0.0, 0.0)),
                      mat_name="forged_steel", col=col, parent=root_parent)
