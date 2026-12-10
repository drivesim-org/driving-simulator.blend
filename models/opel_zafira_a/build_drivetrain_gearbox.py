# -*- coding: utf-8 -*-
"""
Трансмиссия Opel Zafira A 2.0 DTI 16V — поперечная 5-ступенчатая МКПП Opel F23 (FWD):
- Маховик (вращается вместе с коленвалом!), ведомый диск сцепления с 6 демпферными пружинами,
  нажимная корзина с 18 лепестками диафрагменной пружины и гидравлический выжимной подшипник CSC;
- Поперечная 5-МКПП Opel F23 (Getrag): алюминиевый картер колокола, основной корпус, крышка 5-й передачи,
  картер дифференциала на оси передних колёс (Y = +1.3405), стартер и тросовая кулиса переключения;
- ПОЛНЫЕ ВНУТРЕННОСТИ 5-МКПП F23 (для учебного разреза 16_gearbox_cutaway!):
  первичный вал, вторичный вал, 5 пар шестерён (1..5 передача), 3 бронзовых синхронизатора с вилками,
  главная пара и корпус дифференциала;
- Приводные валы разной длины (короткий левый и длинный правый!) со ШРУСами и пыльниками!
"""

import math
import bpy
import bmesh
from mathutils import Vector

import specs as S
from geom_utils import (
    get_or_create_collection, create_mesh_object,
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
    """Собирает маховик, сцепление, поперечную 5-МКПП Opel F23 с шестернями/синхронизаторами и 2 полуоси FWD."""
    col = get_or_create_collection("08_Drivetrain_Clutch_F23")

    x_fw = -0.223  # плоскость маховика в локальных координатах блока (X_world = 0.135 - 0.223 = -0.088!)

    # 1. МАХОВИК + СЦЕПЛЕНИЕ 228 мм (вращается вместе с crank_piv!)
    make_cylinder("Clutch_Flywheel_Primary", radius=0.135, depth=0.022, segments=36,
                  axis="X", location=(x_fw, 0.0, 0.0), bevel=0.004,
                  mat_name="forged_steel", col=col, parent=crank_piv)
    _make_gear_wheel("Clutch_Flywheel_StarterRingGear", x_fw + 0.008, 0.0, 0.0,
                     r_pitch=0.140, width=0.012, n_teeth=42, mat_name="forged_steel",
                     col=col, parent=crank_piv)
    make_cylinder("Clutch_Flywheel_FrictionFace", radius=0.123, depth=0.015, segments=32,
                  axis="X", location=(x_fw - 0.019, 0.0, 0.0), bevel=0.003,
                  mat_name="machined_steel", col=col, parent=crank_piv)

    # Ведомый диск сцепления + 6 демпферных пружин
    make_hollow_cylinder("Clutch_FrictionDisc_Lining", r_outer=0.114, r_inner=0.072, depth=0.009,
                         segments=32, axis="X", location=(x_fw - 0.035, 0.0, 0.0),
                         mat_name="friction_pad", col=col, parent=eng_root)
    make_cylinder("Clutch_FrictionDisc_Hub", radius=0.074, depth=0.014, segments=24,
                  axis="X", location=(x_fw - 0.035, 0.0, 0.0),
                  mat_name="machined_steel", col=col, parent=eng_root)
    for i_sp in range(6):
        a = 2.0 * math.pi * i_sp / 6.0
        make_cylinder(f"Clutch_DamperSpring_{i_sp+1}", radius=0.009, depth=0.028, segments=10,
                      axis="Z", location=(x_fw - 0.035, 0.052 * math.cos(a), 0.052 * math.sin(a)),
                      rotation=(a + math.pi * 0.5, 0.0, 0.0), mat_name="forged_steel",
                      col=col, parent=eng_root)

    # Нажимная корзина + 18 лепестков диафрагмы + гидравлический выжимной подшипник CSC Opel F23
    make_hollow_cylinder("Clutch_PressurePlate_Cover", r_outer=0.125, r_inner=0.082, depth=0.028,
                         segments=32, axis="X", location=(x_fw - 0.051, 0.0, 0.0),
                         mat_name="chassis_black", col=col, parent=eng_root)
    for il in range(18):
        a = 2.0 * math.pi * il / 18.0
        make_box(f"Clutch_DiaphragmFinger_{il+1}", size=(0.004, 0.009, 0.052),
                 location=(x_fw - 0.067, 0.054 * math.cos(a), 0.054 * math.sin(a)),
                 rotation=(a + math.pi * 0.5, 0.16, 0.0), mat_name="forged_steel",
                 col=col, parent=eng_root)
    make_hollow_cylinder("Clutch_CSC_ReleaseBearing", r_outer=0.032, r_inner=0.018, depth=0.024,
                         segments=22, axis="X", location=(x_fw - 0.087, 0.0, 0.0),
                         mat_name="machined_steel", col=col, parent=eng_root)

    # 2. АЛЮМИНИЕВЫЙ КАРТЕР ПОПЕРЕЧНОЙ 5-МКПП OPEL F23 (скрывается в учебном разрезе 16_gearbox_cutaway!)
    make_cylinder("Gearbox_F23_Bellhousing", radius=0.160, depth=0.135, segments=32,
                  axis="X", location=(x_fw - 0.058, 0.0, 0.0), bevel=0.014,
                  mat_name="cast_aluminum", col=col, parent=eng_root)
    make_box("Gearbox_F23_MainCase", size=(0.242, 0.228, 0.218),
             location=(x_fw - 0.224, -0.032, -0.010), bevel=0.026,
             mat_name="cast_aluminum", col=col, parent=eng_root)
    make_cylinder("Gearbox_F23_5thGear_EndCover", radius=0.086, depth=0.046, segments=24,
                  axis="X", location=(x_fw - 0.350, -0.025, -0.005), bevel=0.012,
                  mat_name="chassis_black", col=col, parent=eng_root)
    make_cylinder("Gearbox_F23_DiffCase", radius=0.106, depth=0.172, segments=26,
                  axis="X", location=(x_fw - 0.145, -0.140, -0.008), bevel=0.014,
                  mat_name="cast_aluminum", col=col, parent=eng_root)
    # Стартер 2.0 DTI на колоколе F23
    make_cylinder("Starter_Motor_Main", radius=0.042, depth=0.162, segments=20,
                  axis="X", location=(x_fw - 0.118, 0.152, 0.035), bevel=0.006,
                  mat_name="chassis_black", col=col, parent=eng_root)
    make_cylinder("Starter_Solenoid", radius=0.025, depth=0.102, segments=16,
                  axis="X", location=(x_fw - 0.104, 0.182, 0.080), bevel=0.005,
                  mat_name="machined_steel", col=col, parent=eng_root)
    # Тросовая кулиса выбора передач Opel F23
    make_cylinder("Gearbox_F23_ShiftTower", radius=0.034, depth=0.092, segments=18,
                  axis="Z", location=(x_fw - 0.182, -0.015, 0.132), bevel=0.005,
                  mat_name="cast_aluminum", col=col, parent=eng_root)
    make_box("Gearbox_F23_ShiftCounterweight", size=(0.082, 0.044, 0.028),
             location=(x_fw - 0.172, 0.034, 0.175), bevel=0.006,
             mat_name="forged_steel", col=col, parent=eng_root)
    for ic, dy_c in enumerate([-0.018, 0.018]):
        make_tube_along_points(f"Shifter_Cable_F23_{ic+1}",
                               [(x_fw - 0.182, -0.035 + dy_c, 0.152),
                                (x_fw - 0.128, -0.215 + dy_c, 0.118),
                                (-0.12, -0.335 + dy_c, 0.078)],
                               radius=0.0065, segments=8, samples=12,
                               mat_name="rubber_black", col=col, parent=eng_root)

    # 3. ВНУТРЕННИЕ ВАЛЫ, 5 ПАР ШЕСТЕРЁН, 3 БРОНЗОВЫХ СИНХРОНИЗАТОРА И ДИФФЕРЕНЦИАЛ OPEL F23!
    y_in, z_in = 0.0, 0.0
    y_out, z_out = -0.072, -0.032
    make_cylinder("GBX_F23_InputShaft", radius=0.013, depth=0.360, segments=18,
                  axis="X", location=(x_fw - 0.192, y_in, z_in),
                  mat_name="machined_steel", col=col, parent=eng_root)
    make_cylinder("GBX_F23_OutputShaft", radius=0.015, depth=0.290, segments=18,
                  axis="X", location=(x_fw - 0.226, y_out, z_out),
                  mat_name="machined_steel", col=col, parent=eng_root)

    dist_ax = math.hypot(y_out - y_in, z_out - z_in)
    gear_ratios = [
        ("1st", x_fw - 0.132, 0.022, 16, 36),
        ("2nd", x_fw - 0.172, 0.029, 20, 32),
        ("3rd", x_fw - 0.222, 0.037, 24, 28),
        ("4th", x_fw - 0.262, 0.044, 28, 24),
        ("5th", x_fw - 0.332, 0.050, 32, 20),
    ]
    for gtag, gx, r_in, t_in, t_out in gear_ratios:
        r_out = dist_ax - r_in
        _make_gear_wheel(f"GBX_F23_Gear_{gtag}_Input", gx, y_in, z_in,
                         r_pitch=r_in, width=0.019, n_teeth=t_in,
                         mat_name="machined_steel", col=col, parent=eng_root)
        _make_gear_wheel(f"GBX_F23_Gear_{gtag}_Output", gx, y_out, z_out,
                         r_pitch=r_out, width=0.019, n_teeth=t_out,
                         mat_name="machined_steel", col=col, parent=eng_root)

    synchros = [
        ("Synchro_1_2", x_fw - 0.152, y_out, z_out, 0.042),
        ("Synchro_3_4", x_fw - 0.242, y_in,  z_in,  0.038),
        ("Synchro_5",   x_fw - 0.308, y_in,  z_in,  0.036),
    ]
    for sname, sx, sy, sz, sr in synchros:
        make_hollow_cylinder(f"GBX_F23_{sname}_BronzeRing", r_outer=sr, r_inner=sr - 0.011,
                             depth=0.016, segments=26, axis="X", location=(sx, sy, sz),
                             mat_name="synchro_bronze", col=col, parent=eng_root)
        make_box(f"GBX_F23_{sname}_ShiftFork", size=(0.012, 0.065, 0.075),
                 location=(sx, sy + 0.012, sz + 0.055), bevel=0.003,
                 mat_name="forged_steel", col=col, parent=eng_root)

    _make_gear_wheel("GBX_F23_FinalDrive_RingGear", x_fw - 0.110, -0.140, -0.012,
                     r_pitch=0.088, width=0.022, n_teeth=40, mat_name="forged_steel",
                     col=col, parent=eng_root)
    make_cylinder("GBX_F23_Differential_Carrier", radius=0.062, depth=0.115, segments=22,
                  axis="X", location=(x_fw - 0.146, -0.140, -0.012), bevel=0.008,
                  mat_name="cast_iron_block", col=col, parent=eng_root)

    # 4. ДВЕ ПОЛУОСИ РАЗНОЙ ДЛИНЫ (FWD GM T-Platform) ОТ ДИФФЕРЕНЦИАЛА К ПЕРЕДНИМ КУЛАКАМ!
    driveshafts = [
        ("L", -0.185, -0.652, 0.0165),  # левый короткий вал
        ("R", -0.045,  0.652, 0.0220),  # правый длинный трубчатый вал
    ]
    for stag, x_in_cv, x_out_cv, r_shaft in driveshafts:
        p_in = Vector((x_in_cv, S.Y_FRONT_AXLE, S.Z_GBX_DIFF))
        p_out = Vector((x_out_cv, S.Y_FRONT_AXLE, S.TIRE_RADIUS))
        make_cylinder(f"CV_InnerFlange_{stag}", radius=0.046, depth=0.036, segments=20,
                      axis="X", location=p_in, mat_name="forged_steel", col=col, parent=root_parent)
        make_cylinder(f"CV_InnerBoot_{stag}", radius=0.042, depth=0.085, segments=18,
                      axis="X", location=p_in + Vector((math.copysign(0.054, x_out_cv - x_in_cv), 0.0, 0.0)),
                      bevel=0.014, mat_name="rubber_black", col=col, parent=root_parent)
        make_tube_along_points(f"DriveShaft_Axle_{stag}", [p_in, p_out], radius=r_shaft,
                               segments=14, samples=8, mat_name="chassis_black",
                               col=col, parent=root_parent)
        make_cylinder(f"CV_OuterBoot_{stag}", radius=0.040, depth=0.080, segments=18,
                      axis="X", location=p_out - Vector((math.copysign(0.056, x_out_cv - x_in_cv), 0.0, 0.0)),
                      bevel=0.014, mat_name="rubber_black", col=col, parent=root_parent)
        make_cylinder(f"CV_OuterJoint_{stag}", radius=0.044, depth=0.046, segments=18,
                      axis="X", location=p_out - Vector((math.copysign(0.014, x_out_cv - x_in_cv), 0.0, 0.0)),
                      mat_name="forged_steel", col=col, parent=root_parent)
