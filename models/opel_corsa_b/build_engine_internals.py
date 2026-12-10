# -*- coding: utf-8 -*-
"""
ПОПЕРЕЧНЫЙ 4-ЦИЛИНДРОВЫЙ 8V ТУРБОДИЗЕЛЬ OPEL 1.5 TD (Isuzu X15DT / 4EC1-T, 67 л.с., FWD):
- 4 цилиндра R4 (76.0 x 82.0 мм = 1488 см³, шаг 84 мм, порядок работы 1-3-4-2, фазы кривошипов 0°/180°/180°/0°);
- Коленвал на Engine_Crank_Pivot с драйвером engine_crank_deg, 5 коренных шеек + 8 противовесов;
- 4 поршня с предкамерными выемками и 3 поршневыми кольцами, 4 шатуна, 4 гильзы;
- Алюминиевая ГБЦ SOHC 8V, распредвал с 8 кулачками, 8 клапанов с пружинами, 4 форсунки и 4 свечи накала;
- Характерная клапанная крышка 'OPEL · 1.5 TURBO DIESEL' с объёмной 3D-молнией Opel Blitz сверху!;
- Роторный распределительный ТНВД Bosch VE с приводом от ремня ГРМ и 4 металлическими трубками ВД к форсункам!
"""

import math
import bpy
from mathutils import Vector

import specs as S
from geom_utils import (
    get_or_create_collection, make_empty, make_box, make_cylinder,
    make_hollow_cylinder, make_tube_along_points, assign_planar_uv,
    build_opel_blitz_3d,
)


def build_engine_internals(root_parent):
    """Собирает 4-цилиндровый 8V турбодизель 1.5 TD (Isuzu X15DT) с ТНВД Bosch VE и 4 трубками ВД."""
    col = get_or_create_collection("06_Engine_15TD_X15DT_Internals")

    tilt_back = math.radians(8.0)
    eng_root = make_empty("Engine_15TD_X15DT_Root",
                          location=(S.X_ENG_CENTER, S.Y_ENG_CENTER, S.Z_CRANK_AXIS),
                          rotation=(tilt_back, 0.0, 0.0), col=col, parent=root_parent, size=0.03)
    crank_piv = make_empty("Engine_Crank_Pivot",
                           location=(0.0, 0.0, 0.0), rotation=(0.0, 0.0, 0.0),
                           col=col, parent=eng_root, size=0.025)

    # Локальные координаты X четырёх цилиндров Isuzu X15DT (шаг 84 мм: Цил.1 на +X у ГРМ -> Цил.4 на -X у F15)
    cyl_xs = [1.5 * S.CYL_PITCH, 0.5 * S.CYL_PITCH, -0.5 * S.CYL_PITCH, -1.5 * S.CYL_PITCH]

    # 1. КОМПАКТНЫЙ 4-ЦИЛИНДРОВЫЙ ЧУГУННЫЙ БЛОК ISUZU 4EC1-T / X15DT + ПОДДОН + МАСЛОФИЛЬТР
    make_box("Engine_CastIron_Block", size=(0.376, 0.162, 0.205),
             location=(0.0, 0.0, 0.138), bevel=0.012,
             mat_name="cast_iron_block", col=col, parent=eng_root)
    make_box("Engine_Crankcase_Skirt", size=(0.380, 0.180, 0.068),
             location=(0.0, 0.0, 0.014), bevel=0.010,
             mat_name="cast_iron_block", col=col, parent=eng_root)
    make_box("Engine_OilPan_Steel", size=(0.368, 0.174, 0.088),
             location=(0.0, 0.004, -0.064), bevel=0.016,
             mat_name="chassis_black", col=col, parent=eng_root)
    make_cylinder("Engine_OilPan_DrainPlug", radius=0.010, depth=0.014, segments=6,
                  axis="Y", location=(0.02, -0.088, -0.092),
                  mat_name="machined_steel", col=col, parent=eng_root)
    make_cylinder("Engine_OilFilter_Canister", radius=0.038, depth=0.105, segments=22,
                  axis="Y", location=(-0.105, -0.118, 0.082), bevel=0.006,
                  mat_name="chassis_black", col=col, parent=eng_root)

    # 2. 4-ЦИЛИНДРОВЫЙ КОЛЕНВАЛ (5 коренных шеек, 4 кривошипа 0°/180°/180°/0°, 8 противовесов!)
    r_crank = S.CYL_STROKE * 0.5  # 0.041 м
    for im, xm in enumerate([0.168, 0.084, 0.0, -0.084, -0.168]):
        make_cylinder(f"Crank_MainJournal_{im+1}", radius=0.026, depth=0.022, segments=20,
                      axis="X", location=(xm, 0.0, 0.0), mat_name="machined_steel",
                      col=col, parent=crank_piv)
    make_cylinder("Crank_Nose_TimingSide", radius=0.019, depth=0.090, segments=18,
                  axis="X", location=(0.205, 0.0, 0.0), mat_name="machined_steel",
                  col=col, parent=crank_piv)
    make_cylinder("Crank_Flange_FlywheelSide", radius=0.040, depth=0.068, segments=22,
                  axis="X", location=(-0.195, 0.0, 0.0), mat_name="forged_steel",
                  col=col, parent=crank_piv)

    # Порядок работы R4 1-3-4-2 (кривошипы: 0°, 180°, 180°, 0°; чуть развёрнуты на 28° для наглядности разреза!)
    phases = [math.radians(28.0), math.radians(208.0), math.radians(208.0), math.radians(28.0)]
    rod_len = 0.132

    for idx, (xc, ph) in enumerate(zip(cyl_xs, phases)):
        cname = f"Cyl{idx+1}"
        make_hollow_cylinder(f"{cname}_Liner", r_outer=S.CYL_BORE * 0.5 + 0.004,
                             r_inner=S.CYL_BORE * 0.5, depth=0.162, segments=28,
                             axis="Z", location=(xc, 0.0, 0.156),
                             mat_name="machined_steel", col=col, parent=eng_root)

        py_pin = r_crank * math.sin(ph)
        pz_pin = r_crank * math.cos(ph)
        make_cylinder(f"{cname}_CrankPin", radius=0.022, depth=0.028, segments=18,
                      axis="X", location=(xc, py_pin, pz_pin), mat_name="machined_steel",
                      col=col, parent=crank_piv)
        for sgn_w, wtag in [(-1, "L"), (1, "R")]:
            make_box(f"{cname}_Counterweight_{wtag}", size=(0.013, 0.058, 0.096),
                     location=(xc + sgn_w * 0.024, -py_pin * 0.45, -pz_pin * 0.45),
                     bevel=0.005, mat_name="forged_steel", col=col, parent=crank_piv)

        z_wrist = pz_pin + math.sqrt(max(0.001, rod_len ** 2 - py_pin ** 2))
        make_cylinder(f"{cname}_Piston_Skirt", radius=S.CYL_BORE * 0.492, depth=0.062, segments=28,
                      axis="Z", location=(xc, 0.0, z_wrist + 0.012), bevel=0.002,
                      mat_name="machined_aluminum", col=col, parent=eng_root)
        make_hollow_cylinder(f"{cname}_Piston_SwirlCrown", r_outer=S.CYL_BORE * 0.490,
                             r_inner=0.018, depth=0.014, segments=24, axis="Z",
                             location=(xc, 0.0, z_wrist + 0.040),
                             mat_name="machined_aluminum", col=col, parent=eng_root)
        for ir, dz_r in enumerate([0.035, 0.028, 0.021]):
            make_hollow_cylinder(f"{cname}_PistonRing_{ir+1}", r_outer=S.CYL_BORE * 0.498,
                                 r_inner=S.CYL_BORE * 0.465, depth=0.0024, segments=24,
                                 axis="Z", location=(xc, 0.0, z_wrist + dz_r),
                                 mat_name="forged_steel", col=col, parent=eng_root)
        make_cylinder(f"{cname}_WristPin", radius=0.011, depth=0.060, segments=14,
                      axis="X", location=(xc, 0.0, z_wrist),
                      mat_name="machined_steel", col=col, parent=eng_root)
        p_big = Vector((xc, py_pin, pz_pin))
        p_sml = Vector((xc, 0.0, z_wrist))
        make_tube_along_points(f"{cname}_ConRod_Beam", [p_big, p_sml], radius=0.0095, segments=8,
                               samples=4, mat_name="forged_steel", col=col, parent=eng_root)
        make_cylinder(f"{cname}_ConRod_BigEnd", radius=0.029, depth=0.026, segments=18,
                      axis="X", location=p_big, mat_name="forged_steel", col=col, parent=eng_root)

    # 3. АЛЮМИНИЕВАЯ ГБЦ SOHC 8V + ПРОКЛАДКА + ХАРАКТЕРНАЯ КЛАПАННАЯ КРЫШКА 'OPEL · 1.5 TURBO DIESEL' С 3D-МОЛНИЕЙ!
    make_box("Engine_HeadGasket_MLS", size=(0.382, 0.168, 0.004),
             location=(0.0, 0.0, 0.242), mat_name="copper", col=col, parent=eng_root)
    make_box("Engine_CylinderHead_8V", size=(0.386, 0.174, 0.098),
             location=(0.0, 0.0, 0.294), bevel=0.010,
             mat_name="cast_aluminum", col=col, parent=eng_root)
    vc = make_box("Engine_ValveCover_15TD", size=(0.374, 0.156, 0.058),
                  location=(0.0, 0.0, 0.372), bevel=0.012,
                  mat_name="valve_cover_isuzu_td", col=col, parent=eng_root)
    assign_planar_uv(vc.data, axis="Z", flip_x=True, flip_y=True)
    # 3D-молния OPEL BLITZ на клапанной крышке 1.5 TURBO DIESEL + маслозаливная горловина сбоку (не перекрывает текст!)
    build_opel_blitz_3d("ValveCover_OpelBlitz", radius=0.022, depth=0.006,
                        axis="Z", face_sign=1, col=col, parent=eng_root,
                        backing=True, loc=(0.118, 0.0, 0.402))
    make_cylinder("Engine_OilFiller_Neck", radius=0.020, depth=0.032, segments=18,
                  axis="Z", location=(-0.156, -0.056, 0.404), bevel=0.004,
                  mat_name="trim_black_matte", col=col, parent=eng_root)
    make_cylinder("Engine_OilFiller_Cap", radius=0.023, depth=0.012, segments=20,
                  axis="Z", location=(-0.156, -0.056, 0.422), bevel=0.003,
                  mat_name="cap_yellow", col=col, parent=eng_root)

    # 4. РАСПРЕДВАЛ SOHC 8V, 8 КЛАПАНОВ, 4 ДИЗЕЛЬНЫЕ ФОРСУНКИ И 4 СВЕЧИ НАКАЛИВАНИЯ
    make_cylinder("Engine_Camshaft_SOHC", radius=0.0135, depth=0.455, segments=18,
                  axis="X", location=(0.030, 0.0, 0.346), mat_name="machined_steel",
                  col=col, parent=eng_root)
    for idx, xc in enumerate(cyl_xs):
        for iv, dx_v in enumerate([-0.019, 0.019]):
            vtag = "In" if iv == 0 else "Ex"
            make_box(f"Cyl{idx+1}_CamLobe_{vtag}", size=(0.010, 0.026, 0.042),
                     location=(xc + dx_v, 0.0, 0.346),
                     rotation=(idx * 1.57 + iv * 1.4, 0.0, 0.0), bevel=0.005,
                     mat_name="machined_steel", col=col, parent=eng_root)
            make_cylinder(f"Cyl{idx+1}_ValveStem_{vtag}", radius=0.0034, depth=0.088, segments=10,
                          axis="Z", location=(xc + dx_v, 0.0, 0.292),
                          mat_name="machined_steel", col=col, parent=eng_root)
            make_cylinder(f"Cyl{idx+1}_ValveHead_{vtag}", radius=0.0155 if iv == 0 else 0.0138,
                          depth=0.005, segments=16, axis="Z", location=(xc + dx_v, 0.0, 0.246),
                          mat_name="forged_steel", col=col, parent=eng_root)
            make_hollow_cylinder(f"Cyl{idx+1}_ValveSpring_{vtag}",
                                 r_outer=0.012, r_inner=0.0085, depth=0.034, segments=14,
                                 axis="Z", location=(xc + dx_v, 0.0, 0.312),
                                 mat_name="forged_steel", col=col, parent=eng_root)
        # Форсунка Bosch (сзади-сверху ГБЦ) и свеча накаливания
        make_cylinder(f"Cyl{idx+1}_DieselInjector", radius=0.010, depth=0.084, segments=14,
                      axis="Z", location=(xc, -0.068, 0.326), rotation=(0.38, 0.0, 0.0),
                      mat_name="machined_steel", col=col, parent=eng_root)
        make_cylinder(f"Cyl{idx+1}_GlowPlug", radius=0.0048, depth=0.068, segments=10,
                      axis="Z", location=(xc + 0.016, -0.080, 0.292), rotation=(0.62, 0.0, 0.0),
                      mat_name="copper", col=col, parent=eng_root)
    make_tube_along_points("Engine_GlowPlug_BusBar",
                           [(cyl_xs[0] + 0.016, -0.098, 0.316), (cyl_xs[-1] + 0.016, -0.098, 0.316)],
                           radius=0.004, segments=8, samples=8, mat_name="copper",
                           col=col, parent=eng_root)

    # 5. РОТОРНЫЙ ТНВД BOSCH VE С ПРИВОДОМ ОТ РЕМНЯ ГРМ И 4 СТАЛЬНЫМИ ТРУБКАМИ ВЫСОКОГО ДАВЛЕНИЯ!
    # Стоит на задней-правой стороне блока (соосно шкиву ГРМ), распределительная головка смотрит влево (-X),
    # откуда выходят 4 характерные изогнутые металлические трубки ВД к 4 форсункам!
    y_ve, z_ve = -0.118, 0.195
    make_box("BoschVE_Pump_MainHousing", size=(0.138, 0.096, 0.112),
             location=(0.125, y_ve, z_ve), bevel=0.012,
             mat_name="cast_aluminum", col=col, parent=eng_root)
    make_box("BoschVE_Governor_LDA_Top", size=(0.098, 0.082, 0.056),
             location=(0.130, y_ve, z_ve + 0.072), bevel=0.008,
             mat_name="cast_aluminum", col=col, parent=eng_root)
    make_cylinder("BoschVE_BoostCompensator_Cap", radius=0.026, depth=0.036, segments=18,
                  axis="Z", location=(0.130, y_ve, z_ve + 0.112), bevel=0.004,
                  mat_name="machined_steel", col=col, parent=eng_root)
    make_cylinder("BoschVE_DistributorHead", radius=0.036, depth=0.056, segments=18,
                  axis="X", location=(0.038, y_ve, z_ve), bevel=0.004,
                  mat_name="forged_steel", col=col, parent=eng_root)
    make_cylinder("BoschVE_DriveShaft", radius=0.014, depth=0.078, segments=14,
                  axis="X", location=(0.212, y_ve, z_ve),
                  mat_name="machined_steel", col=col, parent=eng_root)
    make_box("BoschVE_MountBracket", size=(0.105, 0.085, 0.080),
             location=(0.135, -0.075, 0.175), bevel=0.006,
             mat_name="cast_iron_block", col=col, parent=eng_root)

    # Четыре блестящие стальные трубки высокого давления (от распределителя ТНВД Bosch VE к 4 форсункам!)
    for idx, xc in enumerate(cyl_xs):
        ang_p = math.radians(35.0 + idx * 90.0)
        p0 = (0.012, y_ve + 0.020 * math.cos(ang_p), z_ve + 0.020 * math.sin(ang_p))
        p1 = (-0.025 + idx * 0.005, y_ve - 0.028, z_ve + 0.070 + idx * 0.008)
        p2 = (xc, -0.108, 0.365)
        p3 = (xc, -0.080, 0.362)
        make_tube_along_points(f"BoschVE_HighPressureLine_Cyl{idx+1}", [p0, p1, p2, p3],
                               radius=0.0036, segments=8, samples=14,
                               mat_name="machined_steel", col=col, parent=eng_root)

    # 6. ПРИВОД ГРМ НА ПРАВОМ ТОРЦЕ БЛОКА (+X = +0.244): КОЛЕНВАЛ + РАСПРЕДВАЛ + ТНВД BOSCH VE + ПОМПА!
    x_tb = 0.244
    make_cylinder("Timing_Crank_Sprocket", radius=0.032, depth=0.026, segments=24,
                  axis="X", location=(x_tb, 0.0, 0.0), mat_name="forged_steel",
                  col=col, parent=crank_piv)
    make_cylinder("Timing_Cam_Sprocket", radius=0.058, depth=0.024, segments=32,
                  axis="X", location=(x_tb, 0.0, 0.346), mat_name="forged_steel",
                  col=col, parent=eng_root)
    make_cylinder("Timing_BoschVE_Sprocket", radius=0.052, depth=0.024, segments=28,
                  axis="X", location=(x_tb, y_ve, z_ve), mat_name="forged_steel",
                  col=col, parent=eng_root)
    make_cylinder("Timing_WaterPump_Pulley", radius=0.030, depth=0.026, segments=20,
                  axis="X", location=(x_tb, 0.062, 0.145), mat_name="machined_steel",
                  col=col, parent=eng_root)
    make_cylinder("Timing_Tensioner_Roller", radius=0.026, depth=0.024, segments=20,
                  axis="X", location=(x_tb, 0.056, 0.248), mat_name="machined_steel",
                  col=col, parent=eng_root)

    tb_pts = [
        (x_tb,  0.000, -0.034), (x_tb,  0.032,  0.000),
        (x_tb,  0.092,  0.145), (x_tb,  0.082,  0.248),
        (x_tb,  0.054,  0.382), (x_tb,  0.000,  0.405),
        (x_tb, -0.056,  0.352), (x_tb, y_ve - 0.048, z_ve + 0.025),
        (x_tb, y_ve - 0.048, z_ve - 0.025), (x_tb, -0.032,  0.000),
    ]
    make_tube_along_points("Timing_Belt_15TD_X15DT", tb_pts, radius=0.0068, segments=8,
                           samples=40, closed=True, mat_name="timing_belt",
                           col=col, parent=eng_root)
    return eng_root, crank_piv
