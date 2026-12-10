# -*- coding: utf-8 -*-
"""
Внешняя детализация классического европейского трактора 4WD (DriveSim Agri AG-110):
- 8 чугунных передних балластных грузов (360 кг) на переднем кронштейне с буксирным пальцем;
- 2 прямоугольные передние фары в маске капота (отражатель, лампа, рифлёное стекло) + 3D-эмблема DriveSim Agri;
- вертикальная чёрная выхлопная труба с глушителем и защитным кожухом вдоль правой передней стойки A;
- широкие выносные зеркала на дугах, оранжевый проблесковый маячок (Rundumleuchte) и табличка Driving School;
- 4 передние + 2 задние рабочие фары на крыше, выносные габариты/поворотники, задние фонари трактора;
- зелёный немецкий сельхозномер DS • AG 400 (спереди и сзади) + оранжево-красный треугольник SMV (тихоходное ТС).
"""

import math
import bmesh
from mathutils import Vector

import specs as S
from geom_utils import (
    get_or_create_collection, create_mesh_object, make_box, make_beam,
    make_cylinder, make_hollow_cylinder, make_rod, make_tube_along_points,
    make_uv_plate, make_3d_text,
)


def _build_smv_triangle(name, location, facing="-Y", scale=1.0, col=None, parent=None):
    """Строит объёмный треугольник тихоходного ТС (оранжевый центр + красная световозвращающая рамка)."""
    # Треугольник со срезанными углами (стандарт ECE R69 / ISO 2575!)
    # Сторона ~0.34 м * scale
    r_out = 0.195 * scale
    r_in  = 0.145 * scale
    t_b   = 0.014

    def make_tri_mesh(r_val, thick, y_off, mat_n, suffix):
        bm = bmesh.new()
        # 6 точек срезанного треугольника в плоскости XZ
        pts2d = []
        for k in range(3):
            a_c = math.radians(90.0 + k * 120.0)
            for da in (-9.0, 9.0):
                ang = a_c + math.radians(da)
                pts2d.append((r_val * math.cos(ang), r_val * math.sin(ang)))
        v_back = [bm.verts.new((px, y_off + thick * 0.5, pz)) for (px, pz) in pts2d]
        v_frnt = [bm.verts.new((px, y_off - thick * 0.5, pz)) for (px, pz) in pts2d]
        bm.faces.new(v_back)
        bm.faces.new(list(reversed(v_frnt)))
        n = len(pts2d)
        for i in range(n):
            i2 = (i + 1) % n
            bm.faces.new((v_back[i], v_back[i2], v_frnt[i2], v_frnt[i]))
        return create_mesh_object(f"{name}_{suffix}", bm, mat_name=mat_n, col=col, parent=parent,
                                  smooth=False, location=location)

    sgn = -1.0 if facing == "-Y" else 1.0
    make_tri_mesh(r_out, t_b, 0.0, "smv_red_border", "Border")
    make_tri_mesh(r_in, t_b * 0.65, sgn * 0.005, "smv_orange", "Center")


def _build_front_ballast_weights(root, col):
    """8 массивных чугунных передних балластных плит на силовом кронштейне (перед до Y=+4.920 м!)."""
    # Силовой кронштейн балласта, жёстко состыкованный с передней балкой остова трактора (Y=4.44..4.64)
    make_box("FrontBallast_CarrierBeam", size=(0.76, 0.24, 0.22),
             location=(0.0, 4.54, 0.80), bevel=0.012,
             mat_name="chassis_cast_iron", col=col, parent=root)
    # 2 силовых лонжерона кронштейна назад к переднему подрамнику двигателя (Y=4.22..4.54)
    for sgn, tag in ((-1, "L"), (1, "R")):
        make_box(f"FrontBallast_SideRail_{tag}", size=(0.075, 0.42, 0.19),
                 location=(sgn * 0.27, 4.35, 0.80), bevel=0.008,
                 mat_name="chassis_cast_iron", col=col, parent=root)

    # 8 отдельных чугунных плит-противовесов (X от -0.32 до +0.32, передний край Y=+4.920!)
    n_plates = 8
    pitch = 0.086
    for i in range(n_plates):
        px = -0.5 * (n_plates - 1) * pitch + i * pitch
        # Основное тело чугунной плиты (чуть скошено спереди)
        make_box(f"FrontBallast_Plate_{i+1}", size=(0.068, 0.34, 0.44),
                 location=(px, 4.745, 0.82), bevel=0.014,
                 mat_name="chassis_cast_iron", col=col, parent=root)
        # Верхняя литая ручка-захват на плите
        make_box(f"FrontBallast_Handle_{i+1}", size=(0.056, 0.08, 0.07),
                 location=(px, 4.86, 1.02), bevel=0.008,
                 mat_name="chassis_cast_iron", col=col, parent=root)

    # Сквозная стяжная шпилька и боковые прижимные фланцы через все 8 плит!
    make_cylinder("FrontBallast_TieRod_Top", radius=0.016, depth=0.76, segments=16, axis="X",
                  location=(0.0, 4.68, 0.94), mat_name="machined_steel", col=col, parent=root)
    make_cylinder("FrontBallast_TieRod_Bot", radius=0.016, depth=0.76, segments=16, axis="X",
                  location=(0.0, 4.68, 0.68), mat_name="machined_steel", col=col, parent=root)
    # Центральная буксирная серьга-проушина со шкворнем на переднем балласте!
    make_box("FrontBallast_TowClevis", size=(0.14, 0.14, 0.14),
             location=(0.0, 4.89, 0.78), bevel=0.010,
             mat_name="chassis_dark_steel", col=col, parent=root)
    make_cylinder("FrontBallast_TowPin", radius=0.022, depth=0.22, segments=16, axis="Z",
                  location=(0.0, 4.91, 0.79), bevel=0.005,
                  mat_name="scv_red", col=col, parent=root)

    # Зелёный немецкий сельхозномер DS • AG 400 на кронштейне над балластными грузами (отлично читается!)
    make_box("FrontPlate_MountBracket", size=(0.36, 0.04, 0.14),
             location=(0.0, 4.66, 1.07), bevel=0.004,
             mat_name="chassis_dark_steel", col=col, parent=root)
    make_box("FrontPlate_Holder", size=(0.48, 0.018, 0.125),
             location=(0.0, 4.685, 1.095), bevel=0.003,
             mat_name="trim_black_matte", col=col, parent=root)
    make_uv_plate("FrontPlate_DS_AG_400", width=0.46, height=0.102, thickness=0.008,
                  facing="+Y", location=(0.0, 4.696, 1.098),
                  mat_name="license_plate_agri", col=col, parent=root)


def _build_hood_headlights_and_badge(hood_piv, col):
    """Строит 2 прямоугольные фары и 3D-эмблему DriveSim Agri прямо на маске капота."""
    piv_w = Vector(S.PIVOT_HOOD)
    tilt = math.radians(10.0)

    # 2 прямоугольные тракторные фары (встроены в переднюю маску капота!)
    for sgn, tag in ((-1, "L"), (1, "R")):
        loc_hl = Vector((sgn * 0.215, S.Y_HOOD_FRONT + 0.006, 1.325)) - piv_w
        # Чёрный ободок-корпус фары
        make_box(f"Headlight_Housing_{tag}", size=(0.165, 0.068, 0.105),
                 location=loc_hl, rotation=(tilt, 0.0, 0.0), bevel=0.008,
                 mat_name="cab_frame_dark", col=col, parent=hood_piv)
        # Зеркальный параболический отражатель внутри
        make_box(f"Headlight_Reflector_{tag}", size=(0.146, 0.036, 0.086),
                 location=loc_hl + Vector((0.0, 0.012, 0.002)), rotation=(tilt, 0.0, 0.0),
                 bevel=0.004, mat_name="mirror_chrome", col=col, parent=hood_piv)
        # Галогеновая лампа H4 внутри фары
        make_cylinder(f"Headlight_Bulb_{tag}", radius=0.018, depth=0.030, segments=16, axis="Y",
                      location=loc_hl + Vector((0.0, 0.024, 0.004)),
                      mat_name="headlight_bulb", col=col, parent=hood_piv)
        # Прозрачное рифлёное стекло фары
        make_box(f"Headlight_Lens_{tag}", size=(0.152, 0.010, 0.092),
                 location=loc_hl + Vector((0.0, 0.034, 0.006)), rotation=(tilt, 0.0, 0.0),
                 bevel=0.002, mat_name="glass_headlight", col=col, parent=hood_piv)

    # Фирменный хромированный 3D-бейдж "DriveSim Agri" по центру верхней части маски (чётко выступает перед ламелями!)
    loc_b = Vector((0.0, S.Y_HOOD_FRONT + 0.014, 1.505)) - piv_w
    make_box("FrontEmblem_Backplate", size=(0.38, 0.036, 0.086),
             location=loc_b, rotation=(tilt, 0.0, 0.0), bevel=0.008,
             mat_name="cab_frame_dark", col=col, parent=hood_piv)
    make_box("FrontEmblem_ChromeFrame", size=(0.392, 0.024, 0.096),
             location=loc_b + Vector((0.0, -0.004, 0.0)), rotation=(tilt, 0.0, 0.0), bevel=0.006,
             mat_name="chrome", col=col, parent=hood_piv)
    # 3D-надпись (будет конвертирована в Mesh в assemble.py; утоплена в подложку на 3 мм!)
    make_3d_text("FrontEmblem_Text_3D", "DriveSim Agri", size=0.044, extrude=0.006,
                 location=loc_b + Vector((0.0, 0.020, 0.002)),
                 rotation=(math.radians(80.0), 0.0, math.pi),
                 mat_name="chrome", col=col, parent=hood_piv)


def _build_vertical_exhaust_stack(root, col):
    """Вертикальная чёрная выхлопная труба с глушителем и перфорированным кожухом вдоль правой стойки A!"""
    # Выходит из-под капота от турбины (X=+0.28, Y=3.48, Z=1.28) к правой передней стойке кабины (X=+0.66, Y=2.92)!
    pts_pipe = [
        (0.24, 3.52, 1.28),
        (0.46, 3.36, 1.24),
        (0.62, 3.12, 1.20),
        (0.74, 2.94, 1.24),
        (0.79, 2.91, 1.38),
    ]
    make_tube_along_points("Exhaust_LowerElbow", pts_pipe, radius=0.042, segments=18, samples=26,
                           mat_name="exhaust_matte_black", col=col, parent=root)

    # Вертикальный цилиндрический глушитель + перфорированный защитный кожух вдоль правой стойки A!
    make_cylinder("Exhaust_VerticalMuffler", radius=0.072, depth=0.72, segments=24, axis="Z",
                  location=(0.80, 2.90, 1.72), bevel=0.012,
                  mat_name="exhaust_matte_black", col=col, parent=root)
    # Внешний перфорированный теплозащитный экран (с зазором, на 3 стальных хомутах к глушителю)
    make_hollow_cylinder("Exhaust_HeatShield", r_outer=0.088, r_inner=0.081, depth=0.64, segments=24, axis="Z",
                         location=(0.80, 2.90, 1.72), mat_name="cab_frame_dark", col=col, parent=root)
    for hz in (1.46, 1.72, 1.98):
        make_cylinder(f"Exhaust_Clamp_{int(hz*100)}", radius=0.092, depth=0.022, segments=22, axis="Z",
                      location=(0.80, 2.90, hz), mat_name="machined_steel", col=col, parent=root)

    # Верхняя выхлопная труба вдоль правой стойки A до Z=2.94 м со скошенным наконечником!
    pts_top = [
        (0.80, 2.90, 2.04),
        (0.79, 2.86, 2.42),
        (0.77, 2.82, 2.84),
        (0.83, 2.77, 2.95),
    ]
    make_tube_along_points("Exhaust_UpperStack", pts_top, radius=0.040, segments=18, samples=22,
                           mat_name="exhaust_matte_black", col=col, parent=root)
    # 2 силовых кронштейна крепления выхлопа к правой стойке A кабины (нулевой люфт!)
    make_beam("Exhaust_Bracket_Low", (0.72, 2.90, 1.66), (0.80, 2.90, 1.66),
              width=0.036, height=0.042, mat_name="chassis_dark_steel", col=col, parent=root)
    make_beam("Exhaust_Bracket_High", (0.70, 2.80, 2.46), (0.79, 2.86, 2.46),
              width=0.032, height=0.036, mat_name="chassis_dark_steel", col=col, parent=root)


def _build_roof_lights_beacon_mirrors_rear(root, col):
    """Зеркала, маячок Rundumleuchte, табличка Driving School, рабочие фары, задние фонари и SMV."""
    # 1. ТАБЛИЧКА "Driving School" ПО ЦЕНТРУ КРЫШИ СПЕРАДИ (стандарт репозитория!)
    # Стойки крепления к красной крыше (Z=2.81..2.85)
    for sx in (-0.28, 0.28):
        make_box(f"RoofSign_Foot_{'L' if sx < 0 else 'R'}", size=(0.06, 0.09, 0.055),
                 location=(sx, 2.66, S.Z_CAB_ROOF_TOP + 0.012), bevel=0.005,
                 mat_name="roof_sign_frame_blue", col=col, parent=root)
    # Синий короб таблички
    make_box("RoofSign_Box", size=(0.86, 0.11, 0.165),
             location=(0.0, 2.66, S.Z_CAB_ROOF_TOP + 0.112), bevel=0.012,
             mat_name="roof_sign_frame_blue", col=col, parent=root)
    # Передняя и задняя панели с надписью "Driving School"
    make_uv_plate("RoofSign_Face_Front", width=0.80, height=0.135, thickness=0.010,
                  facing="+Y", location=(0.0, 2.716, S.Z_CAB_ROOF_TOP + 0.112),
                  mat_name="roof_sign_driving_school", col=col, parent=root)
    make_uv_plate("RoofSign_Face_Rear", width=0.80, height=0.135, thickness=0.010,
                  facing="-Y", location=(0.0, 2.604, S.Z_CAB_ROOF_TOP + 0.112),
                  mat_name="roof_sign_driving_school", col=col, parent=root)

    # 2. ОРАНЖЕВЫЙ ПРОБЛЕСКОВЫЙ МАЯЧОК (Rundumleuchte) НА ЛЕВОЙ СТОРОНЕ КРЫШИ!
    bx, by, bz = -0.68, 2.52, S.Z_CAB_ROOF_TOP
    make_box("Beacon_MountPlate", size=(0.09, 0.09, 0.04),
             location=(bx, by, bz - 0.005), bevel=0.005, mat_name="cab_frame_dark", col=col, parent=root)
    make_cylinder("Beacon_Stalk", radius=0.016, depth=0.12, segments=16, axis="Z",
                  location=(bx, by, bz + 0.06), mat_name="rubber_black", col=col, parent=root)
    make_cylinder("Beacon_BaseCup", radius=0.066, depth=0.048, segments=24, axis="Z",
                  location=(bx, by, bz + 0.135), bevel=0.006, mat_name="cab_frame_dark", col=col, parent=root)
    # Внутренний вращающийся отражатель и яркая лампа
    make_cylinder("Beacon_InnerReflector", radius=0.036, depth=0.082, segments=20, axis="Z",
                  location=(bx, by, bz + 0.205), mat_name="mirror_chrome", col=col, parent=root)
    # Яркий рифлёный оранжевый колпак маячка!
    make_cylinder("Beacon_AmberDome", radius=0.064, r_top=0.052, depth=0.135, segments=24, axis="Z",
                  location=(bx, by, bz + 0.215), bevel=0.016, mat_name="beacon_amber", col=col, parent=root)

    # 3. 4 ПЕРЕДНИЕ И 2 ЗАДНИЕ РАБОЧИЕ ФАРЫ НА КРЫШЕ ROPS!
    for lx in (-0.54, -0.34, 0.34, 0.54):
        tag = f"F_{'L' if lx < 0 else 'R'}{1 if abs(lx) > 0.4 else 2}"
        make_box(f"RoofWorklight_Bracket_{tag}", size=(0.032, 0.055, 0.042),
                 location=(lx, 2.92, S.Z_CAB_ROOF_TOP - 0.095), mat_name="cab_frame_dark", col=col, parent=root)
        make_box(f"RoofWorklight_Body_{tag}", size=(0.115, 0.072, 0.080),
                 location=(lx, 2.95, S.Z_CAB_ROOF_TOP - 0.105), rotation=(math.radians(-12.0), 0.0, 0.0),
                 bevel=0.010, mat_name="cab_frame_dark", col=col, parent=root)
        make_box(f"RoofWorklight_Lens_{tag}", size=(0.100, 0.012, 0.066),
                 location=(lx, 2.986, S.Z_CAB_ROOF_TOP - 0.110), rotation=(math.radians(-12.0), 0.0, 0.0),
                 mat_name="worklight_lens", col=col, parent=root)

    for lx in (-0.48, 0.48):
        tag = f"R_{'L' if lx < 0 else 'R'}"
        make_box(f"RoofWorklight_Bracket_{tag}", size=(0.032, 0.055, 0.042),
                 location=(lx, 1.25, S.Z_CAB_ROOF_TOP - 0.095), mat_name="cab_frame_dark", col=col, parent=root)
        make_box(f"RoofWorklight_Body_{tag}", size=(0.120, 0.072, 0.080),
                 location=(lx, 1.21, S.Z_CAB_ROOF_TOP - 0.105), rotation=(math.radians(14.0), 0.0, 0.0),
                 bevel=0.010, mat_name="cab_frame_dark", col=col, parent=root)
        make_box(f"RoofWorklight_Lens_{tag}", size=(0.104, 0.012, 0.066),
                 location=(lx, 1.174, S.Z_CAB_ROOF_TOP - 0.110), rotation=(math.radians(14.0), 0.0, 0.0),
                 mat_name="worklight_lens", col=col, parent=root)

    # 4. ВЫНОСНЫЕ ЗЕРКАЛА ЗАДНЕГО ВИДА + ПЕРЕДНИЕ ГАБАРИТЫ/ПОВОРОТНИКИ НА СТОЙКАХ A!
    for sgn, tag in ((-1, "L"), (1, "R")):
        # Телескопическая трубчатая дуга зеркала (привязана к стойке A в 2 точках!)
        arm_pts = [
            (sgn * 0.71, 2.79, 2.48),
            (sgn * 0.96, 2.86, 2.48),
            (sgn * 1.08, 2.92, 2.38),
            (sgn * 1.08, 2.92, 2.12),
            (sgn * 0.96, 2.88, 2.02),
            (sgn * 0.74, 2.85, 2.02),
        ]
        make_tube_along_points(f"Mirror_Arm_{tag}", arm_pts, radius=0.012, segments=12, samples=24,
                               mat_name="cab_frame_dark", col=col, parent=root)
        # Широкий корпус тракторного зеркала + зеркальная плоскость
        make_box(f"Mirror_Housing_{tag}", size=(0.185, 0.045, 0.300),
                 location=(sgn * 1.11, 2.91, 2.25), rotation=(0.0, 0.0, math.radians(sgn * -16.0)),
                 bevel=0.014, mat_name="trim_black_matte", col=col, parent=root)
        make_box(f"Mirror_Glass_{tag}", size=(0.165, 0.008, 0.278),
                 location=(sgn * 1.104, 2.886, 2.25), rotation=(0.0, 0.0, math.radians(sgn * -16.0)),
                 mat_name="mirror_chrome", col=col, parent=root)

        # Выносной блок переднего габарита и оранжевого поворотника на поясной линии стойки A!
        make_beam(f"FrontTurn_Arm_{tag}",
                  (sgn * 0.73, 2.88, 1.82), (sgn * 0.96, 2.89, 1.82),
                  width=0.032, height=0.038, mat_name="cab_frame_dark", col=col, parent=root)
        make_box(f"FrontTurn_Housing_{tag}", size=(0.16, 0.068, 0.068),
                 location=(sgn * 0.98, 2.90, 1.82), bevel=0.008,
                 mat_name="cab_frame_dark", col=col, parent=root)
        make_box(f"FrontTurn_LensAmber_{tag}", size=(0.088, 0.014, 0.052),
                 location=(sgn * 1.01, 2.934, 1.82), mat_name="taillight_amber", col=col, parent=root)
        make_box(f"FrontTurn_LensWhite_{tag}", size=(0.056, 0.014, 0.052),
                 location=(sgn * 0.935, 2.934, 1.82), mat_name="taillight_clear", col=col, parent=root)

        # 5. ЗАДНИЕ КОМБИНИРОВАННЫЕ ФОНАРИ НА ЗАДНИХ КРЫЛЬЯХ ТРАКТОРА!
        make_box(f"Tractor_RearLight_Pod_{tag}", size=(0.24, 0.085, 0.092),
                 location=(sgn * 0.92, 0.88, 1.48), bevel=0.010,
                 mat_name="cab_frame_dark", col=col, parent=root)
        # Кронштейн к крылу (надёжная связь!)
        make_beam(f"Tractor_RearLight_Mount_{tag}",
                  (sgn * 0.92, 0.88, 1.48), (sgn * 0.92, 0.94, 1.38),
                  width=0.045, height=0.045, mat_name="chassis_dark_steel", col=col, parent=root)
        make_box(f"Tractor_RearLight_Red_{tag}", size=(0.125, 0.014, 0.068),
                 location=(sgn * 0.87, 0.836, 1.48), mat_name="taillight_red", col=col, parent=root)
        make_box(f"Tractor_RearLight_Amber_{tag}", size=(0.086, 0.014, 0.068),
                 location=(sgn * 0.985, 0.836, 1.48), mat_name="taillight_amber", col=col, parent=root)

    # 6. ЗАДНЯЯ СТЕНКА КАБИНЫ: ЗЕЛЁНЫЙ НОМЕР DS • AG 400 + ТРЕУГОЛЬНИК SMV + ЗНАК "40"!
    # Номер на кронштейне под задней кромкой крыши (как на европейских тракторах!)
    make_box("Tractor_RearPlate_Holder", size=(0.44, 0.025, 0.12),
             location=(-0.38, S.Y_CAB_REAR + 0.02, 2.54), bevel=0.004,
             mat_name="cab_frame_dark", col=col, parent=root)
    make_beam("Tractor_RearPlate_Tie", (-0.38, S.Y_CAB_REAR + 0.02, 2.54), (-0.38, S.Y_CAB_REAR + 0.09, S.Z_CAB_ROOF_BOT + 0.02),
              width=0.04, height=0.03, mat_name="cab_frame_dark", col=col, parent=root)
    make_uv_plate("Tractor_RearPlate_DS_AG_400", width=0.42, height=0.098, thickness=0.008,
                  facing="-Y", location=(-0.38, S.Y_CAB_REAR + 0.006, 2.54),
                  mat_name="license_plate_agri", col=col, parent=root)

    # Треугольный знак тихоходного ТС (SMV) на задней нижней стенке кабины слева (над сцепкой!)
    make_box("Tractor_SMV_Mount", size=(0.06, 0.06, 0.06),
             location=(-0.44, S.Y_CAB_REAR - 0.025, 1.56), mat_name="chassis_dark_steel", col=col, parent=root)
    _build_smv_triangle("Tractor_SMV", location=(-0.44, S.Y_CAB_REAR - 0.055, 1.58),
                        facing="-Y", scale=0.88, col=col, parent=root)

    # Круглый знак скорости "40" справа на задней стенке кабины
    make_cylinder("Tractor_Speed40_Disc", radius=0.105, depth=0.012, segments=28, axis="Y",
                  location=(0.46, S.Y_CAB_REAR - 0.036, 1.56), mat_name="chassis_dark_steel", col=col, parent=root)
    make_uv_plate("Tractor_Speed40_Sign", width=0.20, height=0.20, thickness=0.006,
                  facing="-Y", location=(0.46, S.Y_CAB_REAR - 0.042, 1.56),
                  mat_name="speed_sign_40", col=col, parent=root)


def build_exterior_details(root, body_pivots):
    """Собирает все внешние детали трактора 4WD."""
    col = get_or_create_collection("02_Tractor_Exterior_Details")
    _build_front_ballast_weights(root, col)
    _build_hood_headlights_and_badge(body_pivots["Hood"], col)
    _build_vertical_exhaust_stack(root, col)
    _build_roof_lights_beacon_mirrors_rear(root, col)
