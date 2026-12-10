# -*- coding: utf-8 -*-
"""
Пространственная ферменная рама Setra (Kässbohrer-Gitterrohrrahmen) и шасси S 315 NF (1996):
- 12-метровая трубчато-профильная пространственная ферма днища (2 главных лонжерона + 16 поперечин +
  диагональные ферменные раскосы — фирменная технология Kässbohrer/Setra!);
- Передняя НЕЗАВИСИМАЯ подвеска ZF RL 75 E (массивный поперечный подрамник, верхние и нижние
  А-образные поперечные рычаги, 2 мощных пневмобаллона, 2 амортизатора, рулевой редуктор ZF Servocom
  и стабилизатор поперечной устойчивости!);
- Задний ПОРТАЛЬНЫЙ ведущий мост ZF AV 132 (пониженная центральная балка, смещённый влево X=-0.34 м
  дифференциал, 2 портальных редуктора на концах, 4 мощных пневмобаллона + 4 амортизатора + тяги);
- 4 синих ресивера пневмосистемы + осушитель, алюминиевый топливный бак 350 л (пригородный запас хода!)
  и мощная выхлопная система OM 457 hLA с задним глушителем!
"""

import math
import bpy
import bmesh

import specs as S
from geom_utils import (
    get_or_create_collection, create_mesh_object,
    make_box, make_cylinder, make_hollow_cylinder, make_tube_along_points,
)


def _make_air_spring_bellows(name, x, y, z_bot, z_top, col, parent):
    """Строит реалистичный гофрированный 2-секционный пневмобаллон автобусной подвески."""
    h = z_top - z_bot
    zm = 0.5 * (z_bot + z_top)
    make_cylinder(f"{name}_BotPlate", radius=0.148, depth=0.034, segments=24, axis="Z",
                  location=(x, y, z_bot + 0.012), mat_name="chassis_frame_grey", col=col, parent=parent)
    make_cylinder(f"{name}_TopPlate", radius=0.158, depth=0.034, segments=24, axis="Z",
                  location=(x, y, z_top - 0.012), mat_name="chassis_frame_grey", col=col, parent=parent)

    bm = bmesh.new()
    n_ang, n_z = 28, 12
    rings = []
    for j in range(n_z):
        tz = j / (n_z - 1)
        z = (z_bot + 0.022) + (h - 0.044) * tz
        bulge = 0.142 + 0.034 * abs(math.sin(tz * 2.0 * math.pi)) - 0.012 * math.exp(-((tz - 0.5) / 0.12) ** 2)
        ring = []
        for k in range(n_ang):
            a = 2.0 * math.pi * k / n_ang
            ring.append(bm.verts.new((x + bulge * math.cos(a), y + bulge * math.sin(a), z)))
        rings.append(ring)
    for j in range(n_z - 1):
        for k in range(n_ang):
            k2 = (k + 1) % n_ang
            bm.faces.new((rings[j][k], rings[j][k2], rings[j + 1][k2], rings[j + 1][k]))
    create_mesh_object(f"{name}_Bellows", bm, mat_name="air_bellows_rubber", col=col, parent=parent,
                       smooth=True, edge_split_deg=45.0)
    make_hollow_cylinder(f"{name}_MidRing", r_outer=0.145, r_inner=0.126, depth=0.018,
                         segments=28, axis="Z", location=(x, y, zm),
                         mat_name="machined_steel", col=col, parent=parent)


def _build_kassbohrer_spaceframe(col, parent):
    """Фирменная 12-метровая пространственная ферменная рама Setra (Kässbohrer-Gitterrohrrahmen!)."""
    # 2 главных силовых лонжерона + 2 дополнительных средних продольных профиля фермы (видна на 17_underbody!)
    for sx, tag in [(-1, "L"), (1, "R")]:
        make_box(f"SetraFrame_MainRail_{tag}", size=(0.105, 11.55, 0.095),
                 location=(sx * 0.54, 0.0, 0.275), bevel=0.008,
                 mat_name="chassis_frame_grey", col=col, parent=parent)
        make_box(f"SetraFrame_InnerTube_{tag}", size=(0.065, 10.60, 0.068),
                 location=(sx * 0.24, 0.15, 0.280), bevel=0.006,
                 mat_name="chassis_black", col=col, parent=parent)
        # Боковые швеллеры порогов между арками и дверями
        make_box(f"SetraFrame_SideSill_{tag}_Front", size=(0.085, 1.85, 0.078),
                 location=(sx * 1.10, 4.92, 0.285), mat_name="chassis_black", col=col, parent=parent)
        make_box(f"SetraFrame_SideSill_{tag}_Mid", size=(0.085, 4.82, 0.078),
                 location=(sx * 1.10, 0.30, 0.285), mat_name="chassis_black", col=col, parent=parent)
        make_box(f"SetraFrame_SideSill_{tag}_Rear", size=(0.085, 2.48, 0.078),
                 location=(sx * 1.10, -4.60, 0.285), mat_name="chassis_black", col=col, parent=parent)

    # 16 ферменных поперечин по всей длине 12.00 м
    cross_ys = [5.72, 4.95, 4.10, 3.35, 2.58, 1.80, 1.00, 0.22, -0.58, -1.38, -2.02, -3.35, -4.15, -4.92, -5.45, -5.78]
    for idx, yc in enumerate(cross_ys):
        w_c = 1.18 if abs(yc - S.Y_FRONT_AXLE) < 0.62 or abs(yc - S.Y_REAR_AXLE) < 0.62 else 2.22
        make_box(f"SetraFrame_Crossmember_{idx:02d}", size=(w_c, 0.082, 0.082),
                 location=(0.0, yc, 0.278), bevel=0.006,
                 mat_name="chassis_frame_grey", col=col, parent=parent)

    # Характерные диагональные ферменные раскосы Kässbohrer (X-связи в базе и свесах!)
    diag_pairs = [(4.95, 4.10), (2.58, 1.80), (1.80, 1.00), (1.00, 0.22), (0.22, -0.58), (-0.58, -1.38)]
    for idx, (y0, y1) in enumerate(diag_pairs):
        make_tube_along_points(f"SetraFrame_DiagA_{idx}", [(-0.54, y0, 0.270), (0.54, y1, 0.270)],
                               radius=0.022, segments=8, samples=4, mat_name="chassis_frame_grey", col=col, parent=parent)
        make_tube_along_points(f"SetraFrame_DiagB_{idx}", [(0.54, y0, 0.270), (-0.54, y1, 0.270)],
                               radius=0.022, segments=8, samples=4, mat_name="chassis_frame_grey", col=col, parent=parent)


def _build_front_independent_zf_rl75e(col, parent):
    """
    Передняя НЕЗАВИСИМАЯ подвеска ZF RL 75 E (стандарт пригородных Setra S 315 NF!):
    - Поперечный силовой подрамник ZF RL 75 E (опущен под низкий проход!);
    - Верхние и нижние кованые А-образные поперечные рычаги слева и справа (стыкуются с поворотными кулаками!);
    - 2 мощных пневмобаллона + 2 амортизатора + рулевой редуктор ZF Servocom + стабилизатор!
    """
    yf = S.Y_FRONT_AXLE  # +3.350 м
    # Центральный опущенный подрамник независимой оси ZF RL 75 E (жёстко привязан к лонжеронам рамы!)
    make_box("FrontZF_RL75E_Subframe", size=(1.18, 0.54, 0.14),
             location=(0.0, yf, 0.265), bevel=0.020,
             mat_name="cast_iron_block", col=col, parent=parent)

    # Поперечная рулевая тяга + рулевой редуктор ZF Servocom + сошка
    make_cylinder("FrontZF_TieRod", radius=0.020, depth=1.68, axis="X",
                  location=(0.0, yf - 0.14, 0.34), mat_name="machined_steel", col=col, parent=parent)
    make_cylinder("FrontZF_ServocomGear", radius=0.058, depth=0.40, axis="Y",
                  location=(-0.52, yf + 0.42, 0.34), mat_name="cast_iron_block", col=col, parent=parent)
    make_tube_along_points("FrontZF_DragLink", [(-0.52, yf + 0.28, 0.32), (-0.84, yf - 0.06, 0.38)],
                           radius=0.019, segments=8, samples=6, mat_name="machined_steel", col=col, parent=parent)

    # Двойные поперечные А-образные рычаги, 2 пневмобаллона и 2 амортизатора (L и R!)
    for sx, tag in [(-1, "L"), (1, "R")]:
        # Нижний А-образный рычаг (2 ветви от подрамника к нижней шаровой кулака X = ±0.87, Z = 0.36!)
        make_tube_along_points(f"FrontZF_LowerArm_F_{tag}",
                               [(sx * 0.48, yf + 0.22, 0.28), (sx * 0.87, yf, 0.36)],
                               radius=0.026, segments=10, samples=6, mat_name="forged_steel", col=col, parent=parent)
        make_tube_along_points(f"FrontZF_LowerArm_R_{tag}",
                               [(sx * 0.48, yf - 0.22, 0.28), (sx * 0.87, yf, 0.36)],
                               radius=0.026, segments=10, samples=6, mat_name="forged_steel", col=col, parent=parent)
        # Верхний А-образный рычаг (к верхней шаровой кулака X = ±0.86, Z = 0.66!)
        make_tube_along_points(f"FrontZF_UpperArm_F_{tag}",
                               [(sx * 0.54, yf + 0.18, 0.58), (sx * 0.86, yf, 0.66)],
                               radius=0.022, segments=10, samples=6, mat_name="forged_steel", col=col, parent=parent)
        make_tube_along_points(f"FrontZF_UpperArm_R_{tag}",
                               [(sx * 0.54, yf - 0.18, 0.58), (sx * 0.86, yf, 0.66)],
                               radius=0.022, segments=10, samples=6, mat_name="forged_steel", col=col, parent=parent)
        # Вертикальная опора верхнего рычага от рамы вверх в колёсную нишу (0 floating!)
        make_box(f"FrontZF_UpperArmTower_{tag}", size=(0.14, 0.46, 0.44),
                 location=(sx * 0.54, yf, 0.48), bevel=0.012,
                 mat_name="chassis_frame_grey", col=col, parent=parent)
        # Нижняя площадка на рычаге + массивный пневмобаллон + верхняя чашка в кузов!
        make_box(f"FrontZF_AirSpringSeat_{tag}", size=(0.24, 0.28, 0.048),
                 location=(sx * 0.66, yf, 0.33), mat_name="chassis_frame_grey", col=col, parent=parent)
        _make_air_spring_bellows(f"Front_AirSpring_{tag}", sx * 0.66, yf, 0.34, 0.68, col, parent)
        make_box(f"Front_AirSpring_TopTower_{tag}", size=(0.34, 0.36, 0.14),
                 location=(sx * 0.66, yf, 0.74), mat_name="chassis_frame_grey", col=col, parent=parent)
        # Телескопический амортизатор (изумрудно-синий ZF Sachs!)
        make_cylinder(f"Front_Shock_{tag}", radius=0.028, depth=0.44, axis="Z",
                      location=(sx * 0.74, yf + 0.20, 0.52), rotation=(0.14, 0.0, 0.0),
                      mat_name="livery_regional_emerald", col=col, parent=parent)

    # Стабилизатор поперечной устойчивости передней независимой оси
    make_tube_along_points(
        "Front_AntiRollBar",
        [(-0.66, yf, 0.32), (-0.60, yf - 0.46, 0.26), (0.60, yf - 0.46, 0.26), (0.66, yf, 0.32)],
        radius=0.022, segments=10, samples=16, mat_name="chassis_black", col=col, parent=parent
    )


def _build_rear_portal_axle_zf_av132(col, parent):
    """
    Задний ПОРТАЛЬНЫЙ ведущий мост ZF AV 132:
    - Опущенная балка (Z = 0.25 м), смещённый влево дифференциал (X = -0.34 м),
      2 вертикальных портальных редуктора на концах, поднимающих полуоси до Z = 0.520 м!
    - 4 мощных пневмобаллона + 4 амортизатора + продольные и V-образная реактивные тяги!
    """
    yr = S.Y_REAR_AXLE  # -2.730 м

    make_box("RearPortal_DroppedBeam", size=(1.30, 0.22, 0.165),
             location=(0.0, yr, 0.250), bevel=0.024,
             mat_name="cast_iron_block", col=col, parent=parent)

    # Смещённый влево дифференциал ZF AV 132 (X = -0.340 м -> точно на оси КПП и OM 457 hLA!)
    make_cylinder("RearPortal_DiffHousing", radius=0.170, depth=0.27, segments=28, axis="X",
                  location=(S.X_ENG, yr, 0.295), bevel=0.025,
                  mat_name="cast_iron_block", col=col, parent=parent)
    make_cylinder("RearPortal_PinionNose", radius=0.090, depth=0.28, segments=22, axis="Y",
                  location=(S.X_ENG, yr - 0.16, S.Z_PORTAL_DIFF), bevel=0.010,
                  mat_name="cast_iron_block", col=col, parent=parent)
    make_cylinder("RearPortal_InputFlange", radius=0.094, depth=0.030, segments=24, axis="Y",
                  location=(S.X_ENG, yr - 0.30, S.Z_PORTAL_DIFF),
                  mat_name="machined_steel", col=col, parent=parent)

    for sx, tag in [(-1, "L"), (1, "R")]:
        # Вертикальный портальный редуктор (поднимает ось с Z = 0.25 на Z = 0.52!)
        make_box(f"RearPortal_DropBox_{tag}", size=(0.16, 0.25, 0.40),
                 location=(sx * 0.60, yr, 0.395), bevel=0.028,
                 mat_name="cast_iron_block", col=col, parent=parent)
        make_cylinder(f"RearPortal_SpindleTube_{tag}", radius=0.084, depth=0.30, segments=24, axis="X",
                      location=(sx * 0.74, yr, S.TIRE_RADIUS),
                      mat_name="forged_steel", col=col, parent=parent)
        # Продольная Н-образная балка под 2 пневмобаллона
        make_box(f"RearPortal_AirSpringBeam_{tag}", size=(0.20, 1.22, 0.088),
                 location=(sx * 0.54, yr, 0.260), bevel=0.012,
                 mat_name="chassis_frame_grey", col=col, parent=parent)

        for dy_b, btag in [(0.50, "F"), (-0.50, "R")]:
            _make_air_spring_bellows(f"Rear_AirSpring_{tag}_{btag}", sx * 0.54, yr + dy_b, 0.295, 0.68, col, parent)
            make_box(f"Rear_AirSpring_TopMount_{tag}_{btag}", size=(0.30, 0.32, 0.14),
                     location=(sx * 0.54, yr + dy_b, 0.74), mat_name="chassis_frame_grey", col=col, parent=parent)
            make_cylinder(f"Rear_Shock_{tag}_{btag}", radius=0.028, depth=0.44, axis="Z",
                          location=(sx * 0.42, yr + dy_b * 1.12, 0.48),
                          mat_name="livery_regional_emerald", col=col, parent=parent)

        make_tube_along_points(f"Rear_LowerTorqueRod_{tag}",
                               [(sx * 0.54, yr + 0.08, 0.245), (sx * 0.54, yr + 0.98, 0.275)],
                               radius=0.026, segments=10, samples=6, mat_name="forged_steel", col=col, parent=parent)

    # V-образная верхняя реактивная тяга заднего моста
    make_tube_along_points("Rear_V_TorqueRod_L", [(-0.08, yr, 0.32), (-0.52, yr + 0.80, 0.285)],
                           radius=0.024, segments=10, samples=6, mat_name="forged_steel", col=col, parent=parent)
    make_tube_along_points("Rear_V_TorqueRod_R", [( 0.08, yr, 0.32), ( 0.52, yr + 0.80, 0.285)],
                           radius=0.024, segments=10, samples=6, mat_name="forged_steel", col=col, parent=parent)


def _build_air_tanks_fuel_350l_and_exhaust(col, parent):
    """4 синих ресивера пневмосистемы, алюминиевый пригородный бак 350 л (строго под подиумом/полом -> 0 клиппинга!) и выхлоп OM 457!"""
    # 1. Алюминиевый пригородный топливный бак 350 л (разделён на основной модуль внутри левого бокового подиума
    #    и дополнительный модуль под задним подиумом — виден снизу на 17_underbody и НИГДЕ не торчит в низкий проход!)
    make_box("FuelTank_350L_MainPod", size=(0.66, 1.48, 0.21),
             location=(-0.78, 1.72, 0.375), bevel=0.024,
             mat_name="cast_aluminum", col=col, parent=parent)
    for y_st in (1.22, 1.72, 2.22):
        make_box(f"FuelTank_Strap_{y_st:.2f}", size=(0.70, 0.042, 0.23),
                 location=(-0.78, y_st, 0.375), mat_name="chassis_black", col=col, parent=parent)
    make_box("FuelTank_350L_RearAux", size=(0.74, 0.72, 0.24),
             location=(0.56, -3.78, 0.42), bevel=0.024,
             mat_name="cast_aluminum", col=col, parent=parent)
    for y_st in (-3.58, -3.98):
        make_box(f"FuelTank_AuxStrap_{y_st:.2f}", size=(0.78, 0.040, 0.26),
                 location=(0.56, y_st, 0.42), mat_name="chassis_black", col=col, parent=parent)

    # 2. 4 синих ресивера сжатого воздуха (компактно под низким полом Z=0.258 < 0.340 и под задним подиумом!)
    tank_specs = [
        ("AirTank_Circuit1", -0.82, -0.35, 0.255, 0.70, 0.068),
        ("AirTank_Circuit2", -0.82, -1.25, 0.255, 0.70, 0.068),
        ("AirTank_ECAS",      0.00,  0.15, 0.255, 0.74, 0.068),
        ("AirTank_Doors",     0.42, -1.95, 0.380, 0.72, 0.088),
    ]
    for tname, tx, ty, tz, tlen, trad in tank_specs:
        make_cylinder(tname, radius=trad, depth=tlen, segments=24, axis="Y",
                      location=(tx, ty, tz), bevel=0.022, mat_name="air_tank_blue", col=col, parent=parent)
        for dy_b in (-tlen * 0.28, tlen * 0.28):
            make_box(f"{tname}_Bracket_{dy_b:+.2f}", size=(trad * 2.3, 0.034, trad * 2.1),
                     location=(tx, ty + dy_b, tz + 0.015), mat_name="chassis_black", col=col, parent=parent)
    # Пневмоосушитель воздуха WABCO + магистраль сжатого воздуха (строго под полом Z <= 0.29!)
    make_cylinder("AirDryer_WABCO", radius=0.062, depth=0.14, segments=20, axis="Z",
                  location=(-0.45, -1.55, 0.265), bevel=0.010, mat_name="cast_aluminum", col=col, parent=parent)
    make_tube_along_points("AirLine_MainTrunk",
                           [(-0.45, -1.55, 0.27), (-0.45, 0.15, 0.27), (-0.45, 3.35, 0.27), (0.0, 5.72, 0.30)],
                           radius=0.014, segments=8, samples=16, mat_name="air_tank_blue", col=col, parent=parent)

    # 3. Массивная выхлопная система OM 457 hLA (труба от турбины -> крупный глушитель -> задний патрубок слева!)
    make_cylinder("Exhaust_RearMuffler_Drum", radius=0.165, depth=0.92, segments=28, axis="X",
                  location=(-0.42, -5.62, 0.42), bevel=0.024,
                  mat_name="exhaust_steel", col=col, parent=parent)
    for sx in (-0.72, -0.12):
        make_box(f"Exhaust_MufflerHanger_{sx:+.2f}", size=(0.045, 0.36, 0.34),
                 location=(sx, -5.62, 0.56), mat_name="chassis_frame_grey", col=col, parent=parent)
    # Подводящая выхлопная труба от турбины OM 457 к глушителю
    make_tube_along_points(
        "Exhaust_TurboDownpipe",
        [(0.45, -5.25, 0.62), (0.28, -5.58, 0.52), (0.02, -5.62, 0.44)],
        radius=0.048, segments=14, samples=12, mat_name="exhaust_steel", col=col, parent=parent
    )
    # Выходной хромированный патрубок выхлопа сзади-слева под бампером!
    make_tube_along_points(
        "Exhaust_Tailpipe_LeftRear",
        [(-0.84, -5.62, 0.42), (-0.98, -5.78, 0.34), (-0.98, -5.99, 0.30)],
        radius=0.046, segments=16, samples=10, mat_name="exhaust_steel", col=col, parent=parent
    )


def build_chassis_and_suspension(root):
    """Собирает ферменную раму Kässbohrer, независимую ось ZF RL 75 E, портальный мост ZF AV 132 и навесное."""
    col = get_or_create_collection("05_Chassis_SetraFrame_ZF_Axles")
    _build_kassbohrer_spaceframe(col, root)
    _build_front_independent_zf_rl75e(col, root)
    _build_rear_portal_axle_zf_av132(col, root)
    _build_air_tanks_fuel_350l_and_exhaust(col, root)
