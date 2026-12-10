# -*- coding: utf-8 -*-
"""
ПОПЕРЕЧНЫЙ турбодизель VW 1.9 TDI (код AHF, 110 л.с., 1999 г., роторный ТНВД Bosch VP37) —
полный учебный макет внутренностей ДВС для обучения автомехаников!

КЛЮЧЕВАЯ ОСОБЕННОСТЬ GOLF IV (PQ34) ПО СРАВНЕНИЮ С PASSAT B5:
- Двигатель установлен ПОПЕРЕЧНО: ось коленвала параллельна оси X (Y = 1.445, Z = 0.335)!
- Цилиндры 1..4 расположены слева-направо по X: от Цил.1 (+0.262, сторона ГРМ справа по ходу!)
  до Цил.4 (-0.002, сторона маховика/КПП 02J слева по ходу!).
- Блок цилиндров наклонён на 12° назад к моторному щиту (-Y), поэтому ГБЦ смещена чуть назад,
  ТНВД Bosch VP37 стоит спереди блока (+Y), ремень ГРМ — на правом торце (+X),
  а турбина Garrett VNT-15 — сзади блока (-Y)!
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
    Собирает поперечный 1.9 TDI (AHF): блок, поддон, коленвал (вращаемый по X!),
    4 гильзы, 4 поршня с дизельной омега-камерой и кольцами, 4 шатуна, 8V ГБЦ,
    поперечный распредвал с 8 кулачками, 8 клапанов с пружинами, 4 форсунки с трубками
    высокого давления от роторного ТНВД Bosch VP37, 4 свечи накала и привод ГРМ на правом торце (+X)!
    """
    col = get_or_create_collection("06_Engine_19TDI_AHF_Internals")

    # Единая система координат силового блока (ось КВ вдоль X, наклон цилиндров назад -Y на 12°!)
    tilt_back = math.radians(12.0)  # поворот вокруг +X: (0,0,+z) -> (0, -z*sin, +z*cos) = наклон назад!
    eng_root = make_empty("Engine_19TDI_AHF_Root",
                          location=(S.X_ENG_CENTER, S.Y_ENG_CENTER, S.Z_CRANK_AXIS),
                          rotation=(tilt_back, 0.0, 0.0), col=col, parent=root_parent, size=0.03)
    crank_piv = make_empty("Engine_Crank_Pivot",
                           location=(0.0, 0.0, 0.0), rotation=(0.0, 0.0, 0.0),
                           col=col, parent=eng_root, size=0.025)

    # Локальные координаты X четырёх цилиндров (шаг 88 мм, Цил.1 на +X у ГРМ, Цил.4 на -X у КПП)
    cyl_xs = [(1.5 - i) * S.CYL_PITCH for i in range(4)]  # [+0.132, +0.044, -0.044, -0.132]
    # В мировых координатах: X_ENG_CENTER (0.130) + cyl_xs = [+0.262, +0.174, +0.086, -0.002]

    # 1. ЧУГУННЫЙ БЛОК ЦИЛИНДРОВ EA113/AHF (полупрозрачный учебный вырез возможен через скрытие блока!)
    make_box("Engine_CastIron_Block", size=(0.390, 0.168, 0.218),
             location=(0.0, 0.0, 0.145), bevel=0.012,
             mat_name="cast_iron_block", col=col, parent=eng_root)
    # Нижний картер блока (постели коленвала)
    make_box("Engine_Crankcase_Skirt", size=(0.395, 0.188, 0.072),
             location=(0.0, 0.0, 0.015), bevel=0.010,
             mat_name="cast_iron_block", col=col, parent=eng_root)
    # Алюминиевый оребрённый масляный поддон (низ Z ≈ 0.215 м — безопасно выше дороги!)
    make_box("Engine_OilPan_Aluminum", size=(0.380, 0.184, 0.095),
             location=(0.0, 0.005, -0.068), bevel=0.018,
             mat_name="cast_aluminum", col=col, parent=eng_root)
    make_cylinder("Engine_OilPan_DrainPlug", radius=0.010, depth=0.014, segments=6,
                  axis="Y", location=(0.02, -0.092, -0.098),
                  mat_name="machined_steel", col=col, parent=eng_root)
    # Датчик уровня масла в поддоне снизу
    make_box("Engine_OilLevel_Sensor", size=(0.046, 0.046, 0.018),
             location=(0.08, 0.01, -0.118), bevel=0.004,
             mat_name="trim_black_matte", col=col, parent=eng_root)
    # Масляный фильтр (разборный корпус-стакан спереди блока слева + теплообменник масло/ОЖ!)
    make_box("Engine_OilCooler_HeatExchanger", size=(0.078, 0.058, 0.056),
             location=(-0.095, 0.112, 0.065), bevel=0.006,
             mat_name="cast_aluminum", col=col, parent=eng_root)
    make_cylinder("Engine_OilFilter_Housing", radius=0.040, depth=0.118, segments=22,
                  axis="Z", location=(-0.095, 0.118, 0.145), bevel=0.006,
                  mat_name="trim_black_matte", col=col, parent=eng_root)

    # 2. ПОПЕРЕЧНЫЙ КОЛЕНЧАТЫЙ ВАЛ (ось X, 5 коренных шеек, 4 шатунные шейки, 8 кованых противовесов!)
    r_crank = S.CYL_STROKE * 0.5  # 0.04775 м
    # 5 коренных шеек
    for im in range(5):
        xm = (2.0 - im) * S.CYL_PITCH  # +0.176, +0.088, 0.0, -0.088, -0.176
        make_cylinder(f"Crank_MainJournal_{im+1}", radius=0.027, depth=0.026, segments=20,
                      axis="X", location=(xm, 0.0, 0.0), mat_name="machined_steel",
                      col=col, parent=crank_piv)
    # Выходной носок коленвала на ГРМ (+X) и фланец к маховику DMF (-X)
    make_cylinder("Crank_Nose_TimingSide", radius=0.020, depth=0.055, segments=18,
                  axis="X", location=(0.210, 0.0, 0.0), mat_name="machined_steel",
                  col=col, parent=crank_piv)
    make_cylinder("Crank_Flange_FlywheelSide", radius=0.042, depth=0.026, segments=22,
                  axis="X", location=(-0.202, 0.0, 0.0), mat_name="forged_steel",
                  col=col, parent=crank_piv)

    # Порядок работы 1-3-4-2: цилиндры 1 и 4 в ВМТ (0°), цилиндры 2 и 3 в НМТ (180°)
    phases = [0.0, math.pi, math.pi, 0.0]
    rod_len = 0.144

    for idx, (xc, ph) in enumerate(zip(cyl_xs, phases)):
        cname = f"Cyl{idx+1}"
        # Гильза цилиндра (хонингованная сталь)
        make_hollow_cylinder(f"{cname}_Liner", r_outer=S.CYL_BORE * 0.5 + 0.004,
                             r_inner=S.CYL_BORE * 0.5, depth=0.175, segments=28,
                             axis="Z", location=(xc, 0.0, 0.165),
                             mat_name="machined_steel", col=col, parent=eng_root)

        # Шатунная шейка и 2 противовеса коленвала
        py_pin = r_crank * math.sin(ph)
        pz_pin = r_crank * math.cos(ph)
        make_cylinder(f"{cname}_CrankPin", radius=0.023, depth=0.032, segments=18,
                      axis="X", location=(xc, py_pin, pz_pin), mat_name="machined_steel",
                      col=col, parent=crank_piv)
        for sgn_w, wtag in [(-1, "L"), (1, "R")]:
            make_box(f"{cname}_Counterweight_{wtag}", size=(0.015, 0.062, 0.105),
                     location=(xc + sgn_w * 0.026, -py_pin * 0.45, -pz_pin * 0.45),
                     bevel=0.006, mat_name="forged_steel", col=col, parent=crank_piv)

        # Поршень 1.9 TDI (с дизельной омега-камерой сгорания в днище и 3 кольцами!)
        z_wrist = pz_pin + math.sqrt(max(0.001, rod_len ** 2 - py_pin ** 2))
        make_cylinder(f"{cname}_Piston_Skirt", radius=S.CYL_BORE * 0.492, depth=0.068, segments=28,
                      axis="Z", location=(xc, 0.0, z_wrist + 0.012), bevel=0.002,
                      mat_name="machined_aluminum", col=col, parent=eng_root)
        # Омега-камера сгорания TDI в днище поршня (углубление)
        make_hollow_cylinder(f"{cname}_Piston_OmegaBowl", r_outer=S.CYL_BORE * 0.490,
                             r_inner=0.021, depth=0.016, segments=24, axis="Z",
                             location=(xc, 0.0, z_wrist + 0.044),
                             mat_name="machined_aluminum", col=col, parent=eng_root)
        # 3 поршневых кольца (2 компрессионных + маслосъёмное)
        for ir, dz_r in enumerate([0.038, 0.031, 0.024]):
            make_hollow_cylinder(f"{cname}_PistonRing_{ir+1}", r_outer=S.CYL_BORE * 0.498,
                                 r_inner=S.CYL_BORE * 0.465, depth=0.0025, segments=24,
                                 axis="Z", location=(xc, 0.0, z_wrist + dz_r),
                                 mat_name="forged_steel", col=col, parent=eng_root)
        # Поршневой палец
        make_cylinder(f"{cname}_WristPin", radius=0.012, depth=0.064, segments=14,
                      axis="X", location=(xc, 0.0, z_wrist),
                      mat_name="machined_steel", col=col, parent=eng_root)
        # Кованый шатун (от шатунной шейки к поршневому пальцу)
        p_big = Vector((xc, py_pin, pz_pin))
        p_sml = Vector((xc, 0.0, z_wrist))
        make_tube_along_points(f"{cname}_ConRod_Beam", [p_big, p_sml], radius=0.010, segments=8,
                               samples=4, mat_name="forged_steel", col=col, parent=eng_root)
        make_cylinder(f"{cname}_ConRod_BigEnd", radius=0.031, depth=0.028, segments=18,
                      axis="X", location=p_big, mat_name="forged_steel", col=col, parent=eng_root)

    # 3. АЛЮМИНИЕВАЯ 8-КЛАПАННАЯ ГБЦ (Cylinder Head) + прокладка + клапанная крышка!
    make_box("Engine_HeadGasket_MLS", size=(0.394, 0.174, 0.004),
             location=(0.0, 0.0, 0.256), mat_name="copper", col=col, parent=eng_root)
    make_box("Engine_CylinderHead_8V", size=(0.396, 0.180, 0.104),
             location=(0.0, 0.0, 0.310), bevel=0.010,
             mat_name="cast_aluminum", col=col, parent=eng_root)
    # Клапанная крышка 1.9 TDI (чёрная штампованная + резиновая прокладка + маслозаливная горловина слева!)
    make_box("Engine_ValveCover_TDI", size=(0.388, 0.156, 0.048),
             location=(0.0, 0.0, 0.386), bevel=0.014,
             mat_name="chassis_black", col=col, parent=eng_root)
    make_cylinder("Engine_OilFiller_Neck", radius=0.028, depth=0.042, segments=18,
                  axis="Z", location=(-0.120, 0.032, 0.422), bevel=0.004,
                  mat_name="trim_black_matte", col=col, parent=eng_root)
    make_cylinder("Engine_OilFiller_Cap", radius=0.030, depth=0.016, segments=20,
                  axis="Z", location=(-0.120, 0.032, 0.448), bevel=0.003,
                  mat_name="trim_black_matte", col=col, parent=eng_root)

    # 4. ПОПЕРЕЧНЫЙ РАСПРЕДВАЛ + 8 КЛАПАНОВ С ПРУЖИНАМИ + 4 ФОРСУНКИ + 4 СВЕЧИ НАКАЛА!
    make_cylinder("Engine_Camshaft_Shaft", radius=0.014, depth=0.440, segments=18,
                  axis="X", location=(0.018, 0.0, 0.362), mat_name="machined_steel",
                  col=col, parent=eng_root)
    for idx, xc in enumerate(cyl_xs):
        for iv, dx_v in enumerate([-0.020, 0.020]):
            vtag = "In" if iv == 0 else "Ex"
            # Кулачок распредвала
            make_box(f"Cyl{idx+1}_CamLobe_{vtag}", size=(0.012, 0.028, 0.044),
                     location=(xc + dx_v, 0.0, 0.362),
                     rotation=(idx * 0.9 + iv * 1.4, 0.0, 0.0), bevel=0.006,
                     mat_name="machined_steel", col=col, parent=eng_root)
            # Стержень и тарелка клапана + пружина
            make_cylinder(f"Cyl{idx+1}_ValveStem_{vtag}", radius=0.0035, depth=0.092, segments=10,
                          axis="Z", location=(xc + dx_v, 0.0, 0.305),
                          mat_name="machined_steel", col=col, parent=eng_root)
            make_cylinder(f"Cyl{idx+1}_ValveHead_{vtag}", radius=0.0165 if iv == 0 else 0.0145,
                          depth=0.005, segments=16, axis="Z", location=(xc + dx_v, 0.0, 0.258),
                          mat_name="forged_steel", col=col, parent=eng_root)
            make_hollow_cylinder(f"Cyl{idx+1}_ValveSpring_{vtag}", r_outer=0.013, r_inner=0.009,
                                 depth=0.036, segments=14, axis="Z", location=(xc + dx_v, 0.0, 0.326),
                                 mat_name="forged_steel", col=col, parent=eng_root)
        # Дизельная 2-ступенчатая форсунка TDI (вкручена под углом спереди ГБЦ!)
        make_cylinder(f"Cyl{idx+1}_Diesel_Injector", radius=0.009, depth=0.105, segments=12,
                      axis="Z", location=(xc, 0.056, 0.348), rotation=(-0.38, 0.0, 0.0),
                      mat_name="machined_steel", col=col, parent=eng_root)
        # Свеча накала с питающей шиной
        make_cylinder(f"Cyl{idx+1}_GlowPlug", radius=0.005, depth=0.072, segments=10,
                      axis="Z", location=(xc + 0.018, 0.074, 0.312), rotation=(-0.65, 0.0, 0.0),
                      mat_name="copper", col=col, parent=eng_root)
    make_tube_along_points("Engine_GlowPlug_BusBar",
                           [(cyl_xs[0] + 0.018, 0.098, 0.340), (cyl_xs[-1] + 0.018, 0.098, 0.340)],
                           radius=0.004, segments=8, samples=8, mat_name="trim_black_matte",
                           col=col, parent=eng_root)

    # 5. РОТОРНЫЙ ТНВД BOSCH VP37 (установлен СПЕРЕДИ блока +Y со стороны ГРМ +X!) + 4 трубки ВД!
    p_vp37 = Vector((0.088, 0.148, 0.228))
    make_box("Bosch_VP37_PumpBody", size=(0.118, 0.092, 0.096),
             location=p_vp37, bevel=0.010, mat_name="cast_aluminum", col=col, parent=eng_root)
    make_box("Bosch_VP37_TopActuator", size=(0.096, 0.078, 0.044),
             location=p_vp37 + Vector((0.006, 0.0, 0.068)), bevel=0.008,
             mat_name="cast_aluminum", col=col, parent=eng_root)
    make_cylinder("Bosch_VP37_DistributorHead", radius=0.032, depth=0.058, segments=18,
                  axis="X", location=p_vp37 + Vector((-0.078, 0.0, -0.004)),
                  mat_name="forged_steel", col=col, parent=eng_root)
    # Кронштейн крепления ТНВД VP37 к передней стенке блока (0 висящих!)
    make_box("Bosch_VP37_MountBracket", size=(0.140, 0.065, 0.110),
             location=(0.105, 0.105, 0.220), bevel=0.006,
             mat_name="cast_aluminum", col=col, parent=eng_root)
    # 4 металлические топливные трубки высокого давления (от распредголовки VP37 прямо к 4 форсункам!)
    for idx, xc in enumerate(cyl_xs):
        y_off = 0.010 * idx
        make_tube_along_points(
            f"HP_FuelLine_Cyl{idx+1}",
            [
                p_vp37 + Vector((-0.105, -0.015 + y_off, 0.006)),
                Vector((xc, 0.145 + y_off * 0.5, 0.315)),
                Vector((xc, 0.076, 0.392)),
            ],
            radius=0.0032, segments=8, samples=12, mat_name="machined_steel", col=col, parent=eng_root
        )

    # 6. ПРИВОД ГРМ НА ПРАВОМ ТОРЦЕ БЛОКА (+X = +0.222 в локальных координатах блока!)
    x_tb = 0.224
    # Зубчатый шкив коленвала, ТНВД VP37, распредвала, помпы и натяжителя (все на валах в блок!)
    make_cylinder("Timing_Crank_Sprocket", radius=0.034, depth=0.028, segments=24,
                  axis="X", location=(x_tb, 0.0, 0.0), mat_name="forged_steel",
                  col=col, parent=crank_piv)
    make_cylinder("Timing_Cam_Sprocket", radius=0.062, depth=0.026, segments=32,
                  axis="X", location=(x_tb, 0.0, 0.362), mat_name="forged_steel",
                  col=col, parent=eng_root)
    make_cylinder("Timing_VP37_Sprocket", radius=0.060, depth=0.026, segments=32,
                  axis="X", location=(x_tb, 0.148, 0.228), mat_name="forged_steel",
                  col=col, parent=eng_root)
    make_cylinder("Timing_VP37_DriveShaft", radius=0.014, depth=0.085, segments=14,
                  axis="X", location=(0.180, 0.148, 0.228), mat_name="machined_steel",
                  col=col, parent=eng_root)
    make_cylinder("Timing_WaterPump_Pulley", radius=0.030, depth=0.028, segments=20,
                  axis="X", location=(x_tb, 0.048, 0.125), mat_name="machined_steel",
                  col=col, parent=eng_root)
    make_cylinder("Timing_Tensioner_Roller", radius=0.028, depth=0.026, segments=20,
                  axis="X", location=(x_tb, -0.042, 0.235), mat_name="machined_steel",
                  col=col, parent=eng_root)

    # Замкнутый зубчатый ремень ГРМ, плотно охватывающий все шкивы на правом торце (+X)!
    tb_pts = [
        (x_tb,  0.000, -0.035), (x_tb,  0.034,  0.000),
        (x_tb,  0.074,  0.125), (x_tb,  0.208,  0.228),
        (x_tb,  0.148,  0.289), (x_tb,  0.042,  0.415),
        (x_tb,  0.000,  0.425), (x_tb, -0.062,  0.362),
        (x_tb, -0.068,  0.235), (x_tb, -0.034,  0.000),
    ]
    g_belt = []
    for dx_b in [-0.012, 0.012]:
        g_belt.append([Vector((px + dx_b, py, pz)) for (px, py, pz) in tb_pts])
    create_mesh_object("Timing_Belt_19TDI", build_grid_bmesh(g_belt, closed_v=True),
                       mat_name="timing_belt", col=col, parent=eng_root, smooth=True)

    return eng_root, crank_piv
