# -*- coding: utf-8 -*-
"""
ПОПЕРЕЧНЫЙ 5-ЦИЛИНДРОВЫЙ турбодизель VW 2.5 TDI (код ACV, 102 л.с., 2461 см³,
порядок работы 1-2-4-5-3, угол развала шатунных шеек коленвала 72°!) —
полный учебный макет внутренностей R5-двигателя для DriveSim.org!

КЛЮЧЕВЫЕ ОСОБЕННОСТИ 5-ЦИЛИНДРОВОГО 2.5 TDI (ACV) НА VW T4:
- РОВНО 5 ЦИЛИНДРОВ в ряд поперёк под капотом (cyl_xs = [+0.176, +0.088, 0.0, -0.088, -0.176], шаг 88 мм!):
  * 5 хонингованных гильз Ø81.0 мм;
  * 6 коренных шеек коленвала + 5 шатунных шеек со строгим фазовым сдвигом 72° (0°, 216°, 144°, 288°, 72°)!
  * 5 поршней TDI с дизельной омега-камерой сгорания, 15 поршневых колец, 5 кованых шатунов;
  * 10-клапанная алюминиевая ГБЦ, поперечный 5-цил. распредвал с 10 кулачками, 10 клапанов с пружинами;
  * 5 дизельных 2-ступенчатых форсунок, 5 свечей накала и 5 стальных трубок ВД от ТНВД Bosch VP37!
- Аутентичный привод ТНВД Bosch VP37 ОТДЕЛЬНЫМ ремнём от левого торца распредвала (со стороны КПП 02G!)
  и главный зубчатый ремень ГРМ на правом торце блока (+X)!
"""

import math
import bpy
import bmesh
from mathutils import Vector

import specs as S
from geom_utils import (
    get_or_create_collection, make_empty, create_mesh_object,
    build_grid_bmesh, make_box, make_cylinder, make_hollow_cylinder,
    make_tube_along_points,
)


def build_engine_internals(root_parent):
    """
    Собирает поперечный 5-цилиндровый 2.5 TDI (ACV): 5-цил. чугунный блок, поддон,
    5-цил. коленвал с шагом шеек 72° (вращаемый по X!), 5 гильз, 5 поршней с омега-камерами,
    5 шатунов, 10V ГБЦ, распредвал с 10 кулачками, 10 клапанов, 5 форсунок + 5 трубок ВД,
    ТНВД Bosch VP37 с отдельным ремнём привода, 5 свечей накала и главный ГРМ справа!
    """
    col = get_or_create_collection("06_Engine_25TDI_ACV_5Cyl")

    # В VW T4 5-цилиндровый блок ACV установлен ПОПЕРЕЧНО и наклонён слегка ВПЕРЁД (+Y -> поворот -10° вокруг X)
    # или назад (-Y): в реальном T4 ACV блок наклонён немного вперёд на 10°, а выпуск и турбина стоят сзади (-Y)!
    tilt_fwd = math.radians(-10.0)
    eng_root = make_empty("Engine_25TDI_ACV_Root",
                          location=(S.X_ENG_CENTER, S.Y_ENG_CENTER, S.Z_CRANK_AXIS),
                          rotation=(tilt_fwd, 0.0, 0.0), col=col, parent=root_parent, size=0.03)
    crank_piv = make_empty("Engine_Crank_Pivot",
                           location=(0.0, 0.0, 0.0), rotation=(0.0, 0.0, 0.0),
                           col=col, parent=eng_root, size=0.025)

    # Локальные координаты X ПЯТИ цилиндров (шаг 88 мм, Цил.1 на +X у ГРМ, Цил.5 на -X у маховика/02G!)
    cyl_xs = [(2.0 - i) * S.CYL_PITCH for i in range(5)]  # [+0.176, +0.088, 0.000, -0.088, -0.176]

    # 1. ЧУГУННЫЙ 5-ЦИЛИНДРОВЫЙ БЛОК ЦИЛИНДРОВ VW R5 (ACV, ширина 0.482 м!)
    make_box("Engine_CastIron_Block", size=(0.482, 0.174, 0.222),
             location=(0.0, 0.0, 0.148), bevel=0.012,
             mat_name="cast_iron_block", col=col, parent=eng_root)
    make_box("Engine_Crankcase_Skirt", size=(0.486, 0.194, 0.074),
             location=(0.0, 0.0, 0.015), bevel=0.010,
             mat_name="cast_iron_block", col=col, parent=eng_root)
    # Массивный алюминиевый поддон 5-цил. ACV (объём масла 5.5 л!)
    make_box("Engine_OilPan_Aluminum", size=(0.468, 0.190, 0.098),
             location=(0.0, 0.006, -0.070), bevel=0.018,
             mat_name="cast_aluminum", col=col, parent=eng_root)
    make_cylinder("Engine_OilPan_DrainPlug", radius=0.010, depth=0.014, segments=6,
                  axis="Y", location=(0.04, -0.095, -0.100),
                  mat_name="machined_steel", col=col, parent=eng_root)
    # Теплообменник и масляный фильтр спереди блока
    make_box("Engine_OilCooler_HeatExchanger", size=(0.082, 0.062, 0.058),
             location=(0.125, 0.118, 0.068), bevel=0.006,
             mat_name="cast_aluminum", col=col, parent=eng_root)
    make_cylinder("Engine_OilFilter_Can", radius=0.044, depth=0.128, segments=22,
                  axis="Z", location=(0.125, 0.124, 0.155), bevel=0.006,
                  mat_name="chassis_black", col=col, parent=eng_root)

    # 2. 5-ЦИЛИНДРОВЫЙ КОЛЕНЧАТЫЙ ВАЛ (ось X, 6 коренных шеек, 5 шатунных шеек с углом 72°, 10 противовесов!)
    r_crank = S.CYL_STROKE * 0.5  # 0.04775 м
    # 6 коренных шеек между и по краям 5 цилиндров!
    for im in range(6):
        xm = (2.5 - im) * S.CYL_PITCH  # +0.220, +0.132, +0.044, -0.044, -0.132, -0.220
        make_cylinder(f"Crank_MainJournal_{im+1}", radius=0.028, depth=0.026, segments=20,
                      axis="X", location=(xm, 0.0, 0.0), mat_name="machined_steel",
                      col=col, parent=crank_piv)
    make_cylinder("Crank_Nose_TimingSide", radius=0.021, depth=0.058, segments=18,
                  axis="X", location=(0.256, 0.0, 0.0), mat_name="machined_steel",
                  col=col, parent=crank_piv)
    make_cylinder("Crank_Flange_FlywheelSide", radius=0.044, depth=0.028, segments=22,
                  axis="X", location=(-0.248, 0.0, 0.0), mat_name="forged_steel",
                  col=col, parent=crank_piv)

    # Порядок работы 5-цил. VW R5: 1-2-4-5-3 -> равномерный сдвиг 72° (2*pi/5)!
    phases_deg = [0.0, 216.0, 144.0, 288.0, 72.0]
    rod_len = 0.144

    for idx, (xc, ph_deg) in enumerate(zip(cyl_xs, phases_deg)):
        ph = math.radians(ph_deg)
        cname = f"Cyl{idx+1}"
        # Хонингованная гильза Ø81.0 мм
        make_hollow_cylinder(f"{cname}_Liner", r_outer=S.CYL_BORE * 0.5 + 0.004,
                             r_inner=S.CYL_BORE * 0.5, depth=0.178, segments=28,
                             axis="Z", location=(xc, 0.0, 0.168),
                             mat_name="machined_steel", col=col, parent=eng_root)

        # Шатунная шейка под углом 72°*k и пара кованых противовесов
        py_pin = r_crank * math.sin(ph)
        pz_pin = r_crank * math.cos(ph)
        make_cylinder(f"{cname}_CrankPin", radius=0.023, depth=0.032, segments=18,
                      axis="X", location=(xc, py_pin, pz_pin), mat_name="machined_steel",
                      col=col, parent=crank_piv)
        for sgn_w, wtag in [(-1, "L"), (1, "R")]:
            make_box(f"{cname}_Counterweight_{wtag}", size=(0.015, 0.062, 0.105),
                     location=(xc + sgn_w * 0.026, -py_pin * 0.45, -pz_pin * 0.45),
                     rotation=(-ph, 0.0, 0.0), bevel=0.006,
                     mat_name="forged_steel", col=col, parent=crank_piv)

        # Поршень 2.5 TDI (омега-камера + 3 кольца + палец + шатун!)
        z_wrist = pz_pin + math.sqrt(max(0.001, rod_len ** 2 - py_pin ** 2))
        make_cylinder(f"{cname}_Piston_Skirt", radius=S.CYL_BORE * 0.492, depth=0.068, segments=28,
                      axis="Z", location=(xc, 0.0, z_wrist + 0.012), bevel=0.002,
                      mat_name="machined_aluminum", col=col, parent=eng_root)
        make_hollow_cylinder(f"{cname}_Piston_OmegaBowl", r_outer=S.CYL_BORE * 0.490,
                             r_inner=0.022, depth=0.016, segments=24, axis="Z",
                             location=(xc, 0.0, z_wrist + 0.044),
                             mat_name="machined_aluminum", col=col, parent=eng_root)
        for ir, dz_r in enumerate([0.038, 0.031, 0.024]):
            make_hollow_cylinder(f"{cname}_PistonRing_{ir+1}", r_outer=S.CYL_BORE * 0.498,
                                 r_inner=S.CYL_BORE * 0.465, depth=0.0025, segments=24,
                                 axis="Z", location=(xc, 0.0, z_wrist + dz_r),
                                 mat_name="forged_steel", col=col, parent=eng_root)
        make_cylinder(f"{cname}_WristPin", radius=0.012, depth=0.066, segments=14,
                      axis="X", location=(xc, 0.0, z_wrist),
                      mat_name="machined_steel", col=col, parent=eng_root)
        p_big = Vector((xc, py_pin, pz_pin))
        p_sml = Vector((xc, 0.0, z_wrist))
        make_tube_along_points(f"{cname}_ConRod_Beam", [p_big, p_sml], radius=0.010, segments=8,
                               samples=4, mat_name="forged_steel", col=col, parent=eng_root)
        make_cylinder(f"{cname}_ConRod_BigEnd", radius=0.031, depth=0.028, segments=18,
                      axis="X", location=p_big, mat_name="forged_steel", col=col, parent=eng_root)

    # 3. 10-КЛАПАННАЯ АЛЮМИНИЕВАЯ ГБЦ R5 + ПРОКЛАДКА + ЧЁРНАЯ КЛАПАННАЯ КРЫШКА!
    make_box("Engine_HeadGasket_MLS", size=(0.486, 0.178, 0.004),
             location=(0.0, 0.0, 0.260), mat_name="copper", col=col, parent=eng_root)
    make_box("Engine_CylinderHead_10V", size=(0.488, 0.184, 0.106),
             location=(0.0, 0.0, 0.314), bevel=0.010,
             mat_name="cast_aluminum", col=col, parent=eng_root)
    make_box("Engine_ValveCover_25TDI", size=(0.478, 0.160, 0.050),
             location=(0.0, 0.0, 0.392), bevel=0.014,
             mat_name="chassis_black", col=col, parent=eng_root)
    make_cylinder("Engine_OilFiller_Neck", radius=0.028, depth=0.058, segments=18,
                  axis="Z", location=(-0.165, 0.036, 0.436), bevel=0.004,
                  mat_name="trim_black_matte", col=col, parent=eng_root)
    make_cylinder("Engine_OilFiller_Cap", radius=0.031, depth=0.016, segments=20,
                  axis="Z", location=(-0.165, 0.036, 0.470), bevel=0.003,
                  mat_name="trim_black_matte", col=col, parent=eng_root)

    # 4. 5-ЦИЛИНДРОВЫЙ РАСПРЕДВАЛ + 10 КЛАПАНОВ С ПРУЖИНАМИ + 5 ФОРСУНОК + 5 СВЕЧЕЙ НАКАЛА!
    make_cylinder("Engine_Camshaft_Shaft", radius=0.0145, depth=0.560, segments=18,
                  axis="X", location=(0.00, 0.0, 0.366), mat_name="machined_steel",
                  col=col, parent=eng_root)
    for idx, xc in enumerate(cyl_xs):
        for iv, dx_v in enumerate([-0.020, 0.020]):
            vtag = "In" if iv == 0 else "Ex"
            make_box(f"Cyl{idx+1}_CamLobe_{vtag}", size=(0.012, 0.028, 0.044),
                     location=(xc + dx_v, 0.0, 0.366),
                     rotation=(idx * 1.25 + iv * 1.4, 0.0, 0.0), bevel=0.006,
                     mat_name="machined_steel", col=col, parent=eng_root)
            make_cylinder(f"Cyl{idx+1}_ValveStem_{vtag}", radius=0.0035, depth=0.094, segments=10,
                          axis="Z", location=(xc + dx_v, 0.0, 0.308),
                          mat_name="machined_steel", col=col, parent=eng_root)
            make_cylinder(f"Cyl{idx+1}_ValveHead_{vtag}", radius=0.0170 if iv == 0 else 0.0150,
                          depth=0.005, segments=16, axis="Z", location=(xc + dx_v, 0.0, 0.262),
                          mat_name="forged_steel", col=col, parent=eng_root)
            make_hollow_cylinder(f"Cyl{idx+1}_ValveSpring_{vtag}", r_outer=0.013, r_inner=0.009,
                                 depth=0.036, segments=14, axis="Z", location=(xc + dx_v, 0.0, 0.330),
                                 mat_name="forged_steel", col=col, parent=eng_root)
        # 5 дизельных 2-ступенчатых форсунок 2.5 TDI
        make_cylinder(f"Cyl{idx+1}_Diesel_Injector", radius=0.009, depth=0.108, segments=12,
                      axis="Z", location=(xc, 0.058, 0.352), rotation=(-0.38, 0.0, 0.0),
                      mat_name="machined_steel", col=col, parent=eng_root)
        # 5 свечей накала с общей шиной питания
        make_cylinder(f"Cyl{idx+1}_GlowPlug", radius=0.005, depth=0.074, segments=10,
                      axis="Z", location=(xc + 0.018, 0.076, 0.315), rotation=(-0.65, 0.0, 0.0),
                      mat_name="copper", col=col, parent=eng_root)
    make_tube_along_points("Engine_GlowPlug_BusBar",
                           [(cyl_xs[0] + 0.018, 0.100, 0.344), (cyl_xs[-1] + 0.018, 0.100, 0.344)],
                           radius=0.0042, segments=8, samples=10, mat_name="trim_black_matte",
                           col=col, parent=eng_root)

    # 5. 5-КАНАЛЬНЫЙ РОТОРНЫЙ ТНВД BOSCH VP37 (СПЕРЕДИ БЛОКА СО СТОРОНЫ КПП -X!) + 5 ТРУБОК ВД + ПРИВОДНОЙ РЕМЕНЬ ТНВД!
    p_vp37 = Vector((-0.115, 0.154, 0.242))
    make_box("Bosch_VP37_5Cyl_PumpBody", size=(0.128, 0.096, 0.098),
             location=p_vp37, bevel=0.010, mat_name="cast_aluminum", col=col, parent=eng_root)
    make_box("Bosch_VP37_TopActuator", size=(0.102, 0.080, 0.046),
             location=p_vp37 + Vector((-0.006, 0.0, 0.070)), bevel=0.008,
             mat_name="cast_aluminum", col=col, parent=eng_root)
    make_cylinder("Bosch_VP37_5Line_DistributorHead", radius=0.036, depth=0.062, segments=18,
                  axis="X", location=p_vp37 + Vector((0.082, 0.0, -0.002)),
                  mat_name="forged_steel", col=col, parent=eng_root)
    make_box("Bosch_VP37_MountBracket", size=(0.155, 0.068, 0.115),
             location=(-0.120, 0.108, 0.232), bevel=0.006,
             mat_name="cast_aluminum", col=col, parent=eng_root)

    # 5 стальных топливных трубок высокого давления от распредголовки VP37 прямо к каждой из 5 форсунок!
    for idx, xc in enumerate(cyl_xs):
        y_off = 0.008 * idx
        make_tube_along_points(
            f"HP_FuelLine_Cyl{idx+1}",
            [
                p_vp37 + Vector((0.110, -0.016 + y_off, 0.008)),
                Vector((xc, 0.152 + y_off * 0.4, 0.318)),
                Vector((xc, 0.078, 0.398)),
            ],
            radius=0.0032, segments=8, samples=12, mat_name="machined_steel", col=col, parent=eng_root
        )

    # Аутентичный ОТДЕЛЬНЫЙ ремень привода ТНВД VP37 на левом торце распредвала (X = -0.268 — фишка R5 2.5 TDI!)
    x_pb = -0.268
    make_cylinder("VP37_CamDrive_Sprocket", radius=0.048, depth=0.024, segments=26,
                  axis="X", location=(x_pb, 0.0, 0.366), mat_name="forged_steel",
                  col=col, parent=eng_root)
    make_cylinder("VP37_Pump_Sprocket", radius=0.056, depth=0.024, segments=28,
                  axis="X", location=(x_pb, 0.154, 0.242), mat_name="forged_steel",
                  col=col, parent=eng_root)
    make_cylinder("VP37_Pump_DriveShaft", radius=0.014, depth=0.105, segments=14,
                  axis="X", location=(-0.220, 0.154, 0.242), mat_name="machined_steel",
                  col=col, parent=eng_root)
    pb_pts = [
        (x_pb, -0.048, 0.366), (x_pb, 0.000, 0.414), (x_pb, 0.045, 0.388),
        (x_pb, 0.195, 0.285), (x_pb, 0.210, 0.242), (x_pb, 0.154, 0.186),
        (x_pb, 0.095, 0.210), (x_pb, -0.032, 0.330),
    ]
    g_pb = [[Vector((px + dx, py, pz)) for (px, py, pz) in pb_pts] for dx in (-0.010, 0.010)]
    create_mesh_object("Timing_Belt_VP37_Rear", build_grid_bmesh(g_pb, closed_v=True),
                       mat_name="timing_belt", col=col, parent=eng_root, smooth=True)

    # 6. ГЛАВНЫЙ ПРИВОД ГРМ НА ПРАВОМ ТОРЦЕ 5-ЦИЛ. БЛОКА (+X = +0.268!)
    x_tb = 0.268
    make_cylinder("Timing_Crank_Sprocket", radius=0.034, depth=0.028, segments=24,
                  axis="X", location=(x_tb, 0.0, 0.0), mat_name="forged_steel",
                  col=col, parent=crank_piv)
    make_cylinder("Timing_Cam_Sprocket", radius=0.064, depth=0.026, segments=32,
                  axis="X", location=(x_tb, 0.0, 0.366), mat_name="forged_steel",
                  col=col, parent=eng_root)
    make_cylinder("Timing_WaterPump_Pulley", radius=0.032, depth=0.028, segments=20,
                  axis="X", location=(x_tb, 0.056, 0.140), mat_name="machined_steel",
                  col=col, parent=eng_root)
    make_cylinder("Timing_Tensioner_Roller", radius=0.028, depth=0.026, segments=20,
                  axis="X", location=(x_tb, -0.050, 0.220), mat_name="machined_steel",
                  col=col, parent=eng_root)

    tb_pts = [
        (x_tb,  0.000, -0.035), (x_tb,  0.035,  0.000),
        (x_tb,  0.088,  0.140), (x_tb,  0.064,  0.366),
        (x_tb,  0.000,  0.430), (x_tb, -0.064,  0.366),
        (x_tb, -0.078,  0.220), (x_tb, -0.035,  0.000),
    ]
    g_belt = [[Vector((px + dx_b, py, pz)) for (px, py, pz) in tb_pts] for dx_b in (-0.013, 0.013)]
    create_mesh_object("Timing_Belt_25TDI_Main", build_grid_bmesh(g_belt, closed_v=True),
                       mat_name="timing_belt", col=col, parent=eng_root, smooth=True)

    return eng_root, crank_piv
