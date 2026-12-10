# -*- coding: utf-8 -*-
"""
Модуль 17" 5-спицевых литых колёс, перфорированных тормозов и роликового цепного привода
дорожного мотоцикла 650cc (`generic_motorcycle`, DriveSim Moto DS-650):
1. Переднее колесо `120/70 ZR17` (Ø0.600 м) на спортивном 5-спицевом литом диске с полированной полкой.
2. Два передних плавающих перфорированных тормозных диска Ø300 мм (с пауком, 8 бонками и
   рельефной перфорацией) + два 4-поршневых золотисто-бронзовых суппорта + армированные тормозные шланги!
3. Заднее колесо `160/60 ZR17` (Ø0.624 м) на 5-спицевом литом диске + задний перфорированный диск Ø240 мм
   с 2-поршневым суппортом и шлангом справа.
4. Цепной привод слева: ведомая звезда `45T`, ведущая звезда `15T` на валу КПП, реальная натянутая
   роликовая приводная цепь (верхняя/нижняя ветви + дуги обхвата с роликами и золотистыми пластинами),
   резиновый слайдер и защитный кожух цепи на маятнике!
"""

import math
import bpy
import bmesh
from mathutils import Vector, Matrix

import specs as S
from geom_utils import (
    get_or_create_collection, make_empty, make_box, make_beam, make_rod,
    make_cylinder, make_hollow_cylinder, make_tube_along_points, make_sprocket,
    make_motorcycle_tire, make_roller_chain_assembly, create_mesh_object,
)


def _build_5spoke_wheel(prefix, outer_r, rim_r, tire_w, hub_w, spin_parent, col):
    """Строит 17" 5-спицевое литое алюминиевое колесо с шиной полукруглого профиля и вентилем."""
    # 1. Дорожная шина с протектором (вокруг оси X!)
    make_motorcycle_tire(
        f"{prefix}_Tire", outer_r=outer_r, rim_r=rim_r, width=tire_w,
        u_segs=64, v_segs=26, location=(0.0, 0.0, 0.0),
        mat_tread="tire_rubber", col=col, parent=spin_parent
    )

    # 2. Внешний ступенчатый обод 17" (графитовый центр + полированные серебристые кромки-полки!)
    rim_w = tire_w * 0.78
    make_hollow_cylinder(
        f"{prefix}_RimBarrel", r_outer=rim_r + 0.002, r_inner=rim_r - 0.018, depth=rim_w,
        segments=48, axis="X", location=(0.0, 0.0, 0.0),
        mat_name="rim_silver_metallic", col=col, parent=spin_parent
    )
    # Полированные наружные закраины обода (Rim Lips)
    for side, sgn in (("L", -1.0), ("R", +1.0)):
        make_hollow_cylinder(
            f"{prefix}_RimLip_{side}", r_outer=rim_r + 0.006, r_inner=rim_r - 0.010, depth=0.012,
            segments=48, axis="X", location=(sgn * (rim_w * 0.5 - 0.004), 0.0, 0.0),
            mat_name="aluminum_machined", col=col, parent=spin_parent
        )

    # 3. Литая ступица с посадочными фланцами под тормозные диски/звезду
    make_cylinder(
        f"{prefix}_HubCore", radius=0.052, depth=hub_w, segments=32, axis="X",
        location=(0.0, 0.0, 0.0), bevel=0.004,
        mat_name="rim_silver_metallic", col=col, parent=spin_parent
    )
    make_cylinder(
        f"{prefix}_HubCollar", radius=0.026, depth=hub_w + 0.044, segments=24, axis="X",
        location=(0.0, 0.0, 0.0), mat_name="machined_steel", col=col, parent=spin_parent
    )

    # 4. Пять элегантных спортивно-классических литых спиц (слегка изогнутые Y-профилированные лучи!)
    bm_sp = bmesh.new()
    for si in range(5):
        ang = 2.0 * math.pi * si / 5.0
        ca, sa = math.cos(ang), math.sin(ang)
        ta_y, ta_z = -sa, ca  # тангенциальный вектор
        # Строим 6 сечений вдоль каждой спицы от ступицы (r=0.044) до обода (r=rim_r-0.010)
        n_st = 6
        sp_rings = []
        for k in range(n_st):
            f = k / (n_st - 1)
            r_cur = 0.044 + f * (rim_r - 0.052)
            # Небольшой динамичный S-изгиб спицы по ходу вращения
            tang_off = 0.014 * math.sin(f * math.pi)
            hw_x = (0.020 * (1.0 - 0.42 * f)) * (1.15 if tire_w > 0.14 else 1.0)
            hw_t = 0.018 * (1.0 - 0.30 * f)
            cy = r_cur * ca + tang_off * ta_y
            cz = r_cur * sa + tang_off * ta_z
            # Шестиугольное аэродинамическое сечение спицы
            ring = [
                bm_sp.verts.new((-hw_x, cy - hw_t * 0.55 * ta_y, cz - hw_t * 0.55 * ta_z)),
                bm_sp.verts.new(( 0.0,  cy - hw_t * ta_y,        cz - hw_t * ta_z)),
                bm_sp.verts.new((+hw_x, cy - hw_t * 0.55 * ta_y, cz - hw_t * 0.55 * ta_z)),
                bm_sp.verts.new((+hw_x, cy + hw_t * 0.55 * ta_y, cz + hw_t * 0.55 * ta_z)),
                bm_sp.verts.new(( 0.0,  cy + hw_t * ta_y,        cz + hw_t * ta_z)),
                bm_sp.verts.new((-hw_x, cy + hw_t * 0.55 * ta_y, cz + hw_t * 0.55 * ta_z)),
            ]
            sp_rings.append(ring)
        for k in range(n_st - 1):
            r1, r2 = sp_rings[k], sp_rings[k + 1]
            for j in range(6):
                j2 = (j + 1) % 6
                bm_sp.faces.new((r1[j], r1[j2], r2[j2], r2[j]))
        bm_sp.faces.new(list(reversed(sp_rings[0])))
        bm_sp.faces.new(sp_rings[-1])

    create_mesh_object(f"{prefix}_FiveSpokes", bm_sp, mat_name="rim_silver_metallic",
                       col=col, parent=spin_parent, smooth=True, edge_split_deg=38.0)

    # 5. Ниппель подкачки шины (с чёрным колпачком внутри обода)
    make_cylinder(
        f"{prefix}_ValveStem", radius=0.0045, depth=0.026, segments=10, axis="Z",
        location=(0.0, 0.0, rim_r - 0.026), mat_name="brass" if False else "bronze_brass",
        col=col, parent=spin_parent
    )


def _build_perforated_brake_disc(prefix, x_pos, outer_r, carrier_r, hub_r, thickness, spin_parent, col):
    """
    Строит детализированный плавающий перфорированный тормозной диск:
    - стальное рабочее кольцо + рельефный рисунок тёмных сквозных перфораций (30×3 отверстий);
    - тёмно-графитовый или золотистый 6-лучевой внутренний паук (carrier);
    - 8 плавающих цилиндрических бонок (floating bobbins) и 6 болтов крепления к ступице!
    """
    # 1. Стальное фрикционное кольцо
    make_hollow_cylinder(
        f"{prefix}_SteelRotor", r_outer=outer_r, r_inner=carrier_r - 0.004, depth=thickness,
        segments=56, axis="X", location=(x_pos, 0.0, 0.0),
        mat_name="brake_disc_steel", col=col, parent=spin_parent
    )
    # 2. Перфорационные отверстия (упакованы в один быстрый BMesh — тёмные сквозные каналы,
    # выступающие на 0.4 мм с каждой стороны диска, чтобы чётко читаться на макро-рендере 09_wheel_brake!)
    bm_holes = bmesh.new()
    n_groups = 18 if outer_r > 0.13 else 14
    r_span = (outer_r - carrier_r)
    for g in range(n_groups):
        a0 = 2.0 * math.pi * g / n_groups
        for k in range(3):
            rr = carrier_r + r_span * (0.24 + k * 0.27)
            ak = a0 + math.radians(k * 4.2)
            m_h = Matrix.Translation((x_pos, rr * math.cos(ak), rr * math.sin(ak))) @ Matrix.Rotation(math.pi / 2.0, 4, "Y")
            bmesh.ops.create_cone(bm_holes, cap_ends=True, cap_tris=False, segments=8,
                                  radius1=0.0030, radius2=0.0030, depth=thickness + 0.0008, matrix=m_h)
    create_mesh_object(f"{prefix}_Perforations", bm_holes, mat_name="frame_black_gloss",
                       col=col, parent=spin_parent, smooth=False)

    # 3. Внутренний паук (Carrier) с 6 лучами и ступичным кольцом
    make_hollow_cylinder(
        f"{prefix}_CarrierRing", r_outer=carrier_r + 0.004, r_inner=carrier_r - 0.014, depth=thickness * 0.88,
        segments=40, axis="X", location=(x_pos, 0.0, 0.0),
        mat_name="disc_carrier_dark", col=col, parent=spin_parent
    )
    make_hollow_cylinder(
        f"{prefix}_HubFlange", r_outer=hub_r + 0.014, r_inner=hub_r - 0.006, depth=thickness * 1.15,
        segments=28, axis="X", location=(x_pos * 0.88, 0.0, 0.0),
        mat_name="disc_carrier_dark", col=col, parent=spin_parent
    )
    bm_arms = bmesh.new()
    for bi in range(6):
        ang = 2.0 * math.pi * bi / 6.0
        p1 = Vector((x_pos * 0.88, (hub_r + 0.005) * math.cos(ang), (hub_r + 0.005) * math.sin(ang)))
        p2 = Vector((x_pos,        (carrier_r - 0.006) * math.cos(ang), (carrier_r - 0.006) * math.sin(ang)))
        diff = p2 - p1
        mid = 0.5 * (p1 + p2)
        rot = diff.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
        m_a = Matrix.Translation(mid) @ rot @ Matrix.Diagonal((0.016, 0.0055, diff.length + 0.006, 1.0))
        bmesh.ops.create_cube(bm_arms, size=1.0, matrix=m_a)
    create_mesh_object(f"{prefix}_CarrierArms", bm_arms, mat_name="disc_carrier_dark",
                       col=col, parent=spin_parent, smooth=True, edge_split_deg=35.0)

    # 4. Плавающие золотистые бонки (8 шт.) и 6 болтов ступицы
    bm_bob = bmesh.new()
    n_bob = 8 if outer_r > 0.13 else 6
    for bi in range(n_bob):
        ang = 2.0 * math.pi * bi / n_bob
        m_b = Matrix.Translation((x_pos, carrier_r * math.cos(ang), carrier_r * math.sin(ang))) @ Matrix.Rotation(math.pi / 2.0, 4, "Y")
        bmesh.ops.create_cone(bm_bob, cap_ends=True, cap_tris=False, segments=12,
                              radius1=0.0072, radius2=0.0072, depth=thickness + 0.0035, matrix=m_b)
    create_mesh_object(f"{prefix}_FloatingBobbins", bm_bob, mat_name="caliper_gold_anodized",
                       col=col, parent=spin_parent, smooth=True, edge_split_deg=35.0)

    bm_bolts = bmesh.new()
    for bi in range(6):
        ang = 2.0 * math.pi * bi / 6.0 + math.radians(30.0)
        m_bt = Matrix.Translation((x_pos * 0.90, (hub_r + 0.004) * math.cos(ang), (hub_r + 0.004) * math.sin(ang))) @ Matrix.Rotation(math.pi / 2.0, 4, "Y")
        bmesh.ops.create_cone(bm_bolts, cap_ends=True, cap_tris=False, segments=6,
                              radius1=0.0055, radius2=0.0055, depth=thickness + 0.008, matrix=m_bt)
    create_mesh_object(f"{prefix}_HubBolts", bm_bolts, mat_name="chrome",
                       col=col, parent=spin_parent, smooth=True)


def build_wheels_brakes_and_chain(root, frame_pivots):
    col_wheels = get_or_create_collection("07_Wheels_Brakes_Chain")
    steer_turn = frame_pivots["Steer_Turn"]
    pivots = {}

    # =========================================================================
    # 1. ПЕРЕДНЕЕ КОЛЕСО 120/70 ZR17 + ДВА ПЕРФОРИРОВАННЫХ ДИСКА Ø300 мм + 2 СУППОРТА + ШЛАНГИ
    # =========================================================================
    wheel_f_spin = make_empty(
        "Wheel_F_Spin", location=(0.0, S.YLOC_AXLE_F, S.ZLOC_AXLE_F),
        col=col_wheels, parent=steer_turn, size=0.05
    )
    pivots["Wheel_F_Spin"] = wheel_f_spin

    _build_5spoke_wheel("Wheel_F", S.F_TIRE_R, S.F_RIM_R, S.F_TIRE_W, hub_w=0.145,
                        spin_parent=wheel_f_spin, col=col_wheels)

    # Два передних плавающих перфорированных тормозных диска Ø300 мм (слева и справа!)
    for side, sgn in (("L", -1.0), ("R", +1.0)):
        _build_perforated_brake_disc(
            f"BrakeDisc_F_{side}", x_pos=sgn * S.F_DISC_X, outer_r=S.F_DISC_R,
            carrier_r=0.104, hub_r=0.044, thickness=0.0055,
            spin_parent=wheel_f_spin, col=col_wheels
        )

    # Два 4-поршневых золотисто-бронзовых тормозных суппорта (на Steer_Turn_Pivot позади стаканов!)
    for side, sgn in (("L", -1.0), ("R", +1.0)):
        xc = sgn * S.F_DISC_X
        yc = S.YLOC_AXLE_F - 0.122
        zc = S.ZLOC_AXLE_F + 0.058
        # Основной корпус 4-поршневого суппорта, охватывающий край тормозного диска Ø300 мм
        make_box(
            f"BrakeCaliper_F_{side}_Body", size=(0.056, 0.072, 0.128),
            location=(xc + sgn * 0.006, yc, zc), rotation=(math.radians(-22.0), 0.0, 0.0),
            bevel=0.009, mat_name="caliper_gold_anodized", col=col_wheels, parent=steer_turn
        )
        # 2 наружные цилиндрические крышки оппозитных поршней + тормозные колодки внутри
        for pi, dzp in enumerate((-0.028, +0.028)):
            make_cylinder(
                f"BrakeCaliper_F_{side}_PistonBoss_{pi+1}", radius=0.019, depth=0.012,
                segments=20, axis="X",
                location=(xc + sgn * 0.032, yc - dzp * 0.36, zc + dzp * 0.93),
                bevel=0.002, mat_name="caliper_gold_anodized", col=col_wheels, parent=steer_turn
            )
        make_box(
            f"BrakeCaliper_F_{side}_Pads", size=(0.022, 0.054, 0.095),
            location=(xc, yc + 0.005, zc), rotation=(math.radians(-22.0), 0.0, 0.0),
            bevel=0.002, mat_name="clutch_friction_plate", col=col_wheels, parent=steer_turn
        )
        # Штуцер прокачки + болты крепления суппорта к ушкам вилки
        make_cylinder(
            f"BrakeCaliper_F_{side}_Bleeder", radius=0.0045, depth=0.020, segments=8, axis="Z",
            location=(xc + sgn * 0.015, yc - 0.018, zc + 0.068),
            mat_name="rubber_black", col=col_wheels, parent=steer_turn
        )
        for bi, (by, bz) in enumerate([(yc + 0.006, zc + 0.038), (yc - 0.004, zc - 0.042)]):
            make_cylinder(
                f"BrakeCaliper_F_{side}_MountBolt_{bi+1}", radius=0.006, depth=0.026, segments=6, axis="X",
                location=(xc + sgn * 0.028, by, bz), mat_name="chrome", col=col_wheels, parent=steer_turn
            )
        # Армированный передний тормозной шланг от суппорта вверх вдоль вилки к тройнику под нижней траверсой!
        make_tube_along_points(
            f"BrakeHose_F_{side}",
            [
                (xc + sgn * 0.016, yc - 0.012, zc + 0.055),
                (sgn * (S.FORK_HALF_SP + 0.018), S.FORK_OFFSET - 0.036, S.ZLOC_SLIDER_TOP - 0.06),
                (sgn * (S.FORK_HALF_SP - 0.005), S.FORK_OFFSET - 0.028, S.ZLOC_LOWER_TRIPLE - 0.045),
                (0.0, S.FORK_OFFSET + 0.018, S.ZLOC_LOWER_TRIPLE - 0.016),
            ],
            radius=0.0045, segments=10, samples=18, mat_name="hose_braided", col=col_wheels, parent=steer_turn
        )

    # Тройник-распределитель тормозных шлангов под нижней траверсой + верхний шланг к правому рулю!
    make_box("BrakeHose_F_Splitter", size=(0.036, 0.024, 0.022),
             location=(0.0, S.FORK_OFFSET + 0.018, S.ZLOC_LOWER_TRIPLE - 0.016), bevel=0.003,
             mat_name="aluminum_machined", col=col_wheels, parent=steer_turn)
    make_tube_along_points(
        "BrakeHose_F_MainToMaster",
        [
            (0.0, S.FORK_OFFSET + 0.018, S.ZLOC_LOWER_TRIPLE - 0.016),
            (+0.058, S.FORK_OFFSET + 0.042, 0.020),
            (+0.135, S.FORK_OFFSET + 0.025, S.ZLOC_UPPER_TRIPLE + 0.040),
            (+0.228, -0.022, S.ZLOC_UPPER_TRIPLE + 0.072),
        ],
        radius=0.0048, segments=10, samples=16, mat_name="hose_braided", col=col_wheels, parent=steer_turn
    )

    # =========================================================================
    # 2. ЗАДНЕЕ КОЛЕСО 160/60 ZR17 + ЗАДНИЙ ТОРМОЗ Ø240 мм + ЗВЁЗДЫ 45T / 15T + РОЛИКОВАЯ ЦЕПЬ!
    # =========================================================================
    wheel_r_spin = make_empty(
        "Wheel_R_Spin", location=(0.0, S.Y_AXLE_R, S.Z_AXLE_R),
        col=col_wheels, parent=root, size=0.05
    )
    pivots["Wheel_R_Spin"] = wheel_r_spin

    _build_5spoke_wheel("Wheel_R", S.R_TIRE_R, S.R_RIM_R, S.R_TIRE_W, hub_w=0.180,
                        spin_parent=wheel_r_spin, col=col_wheels)

    # Задний перфорированный тормозной диск Ø240 мм справа (X = +0.088)
    _build_perforated_brake_disc(
        "BrakeDisc_R", x_pos=S.R_DISC_X, outer_r=S.R_DISC_R,
        carrier_r=0.078, hub_r=0.044, thickness=0.0055,
        spin_parent=wheel_r_spin, col=col_wheels
    )
    # Кронштейн и 2-поршневой суппорт заднего тормоза (на правом плече маятника!)
    make_box("BrakeCaliper_R_Bracket", size=(0.022, 0.095, 0.098),
             location=(S.SWING_HALF_W_R - 0.016, S.Y_AXLE_R + 0.036, S.Z_AXLE_R + 0.046),
             bevel=0.004, mat_name="aluminum_satin", col=col_wheels, parent=root)
    make_box("BrakeCaliper_R_Body", size=(0.052, 0.078, 0.070),
             location=(S.R_DISC_X + 0.005, S.Y_AXLE_R + 0.068, S.Z_AXLE_R + 0.086),
             rotation=(math.radians(38.0), 0.0, 0.0), bevel=0.008,
             mat_name="caliper_gold_anodized", col=col_wheels, parent=root)
    # Задний тормозной шланг от заднего суппорта вдоль маятника к главному цилиндру у правой подножки!
    make_tube_along_points(
        "BrakeHose_Rear",
        [
            (S.R_DISC_X + 0.018, S.Y_AXLE_R + 0.085, S.Z_AXLE_R + 0.105),
            (S.SWING_HALF_W_R - 0.004, -0.520, 0.372),
            (S.SWING_HALF_W_F + 0.014, -0.310, 0.376),
            (+0.152, -0.210, 0.365),
        ],
        radius=0.0045, segments=10, samples=18, mat_name="hose_braided", col=col_wheels, parent=root
    )

    # --- ВЕДОМАЯ ЗУБЧАТАЯ ЗВЕЗДА 45T СЛЕВА НА ЗАДНЕМ КОЛЕСЕ ---
    # Демпфер ступицы (Cush Drive Carrier) между ступицей и звездой 45T
    make_cylinder(
        "Sprocket_R_CushCarrier", radius=0.068, depth=0.026, segments=28, axis="X",
        location=(S.CHAIN_X + 0.014, 0.0, 0.0), bevel=0.003,
        mat_name="aluminum_cast", col=col_wheels, parent=wheel_r_spin
    )
    make_sprocket(
        "Sprocket_Rear_45T", teeth=S.SPROCKET_R_T, pitch_radius=S.SPROCKET_R_R,
        thickness=0.0085, bore_radius=0.052, axis="X",
        location=(S.CHAIN_X, 0.0, 0.0), mat_name="sprocket_steel", col=col_wheels, parent=wheel_r_spin
    )
    # 6 хромированных гаек крепления ведомой звезды 45T + декоративные вырезы облегчения
    bm_sbolts = bmesh.new()
    for bi in range(6):
        ang = 2.0 * math.pi * bi / 6.0
        m_sb = Matrix.Translation((S.CHAIN_X - 0.004, 0.062 * math.cos(ang), 0.062 * math.sin(ang))) @ Matrix.Rotation(math.pi / 2.0, 4, "Y")
        bmesh.ops.create_cone(bm_sbolts, cap_ends=True, cap_tris=False, segments=6,
                              radius1=0.007, radius2=0.007, depth=0.012, matrix=m_sb)
    create_mesh_object("Sprocket_Rear_Bolts", bm_sbolts, mat_name="chrome",
                       col=col_wheels, parent=wheel_r_spin, smooth=True)

    # --- ВЕДУЩАЯ ЗУБЧАТАЯ ЗВЕЗДА 15T НА ВЫХОДНОМ ВАЛУ КПП ---
    sprocket_f_spin = make_empty(
        "Sprocket_F_Spin", location=(S.CHAIN_X, S.Y_COUNTERSHAFT, S.Z_COUNTERSHAFT),
        col=col_wheels, parent=root, size=0.03
    )
    pivots["Sprocket_F_Spin"] = sprocket_f_spin
    make_sprocket(
        "Sprocket_Front_15T", teeth=S.SPROCKET_F_T, pitch_radius=S.SPROCKET_F_R,
        thickness=0.0085, bore_radius=0.013, axis="X",
        location=(0.0, 0.0, 0.0), mat_name="forged_steel", col=col_wheels, parent=sprocket_f_spin
    )
    make_cylinder(
        "Sprocket_Front_Nut", radius=0.014, depth=0.014, segments=6, axis="X",
        location=(-0.008, 0.0, 0.0), mat_name="chrome", col=col_wheels, parent=sprocket_f_spin
    )

    # --- РЕАЛЬНАЯ НАТЯНУТАЯ РОЛИКОВАЯ ПРИВОДНАЯ ЦЕПЬ (525 O-RING, 15T ↔ 45T!) ---
    make_roller_chain_assembly(
        "DriveChain_525",
        x_pos=S.CHAIN_X,
        p_front=(S.Y_COUNTERSHAFT, S.Z_COUNTERSHAFT),
        r_front=S.SPROCKET_F_R,
        p_rear=(S.Y_AXLE_R, S.Z_AXLE_R),
        r_rear=S.SPROCKET_R_R,
        col=col_wheels, parent=root, pitch=0.0172
    )

    # Защитный кожух верхней ветви цепи (Chain Guard) и резиновый слайдер на левом плече маятника!
    make_box("ChainGuard_TopCover", size=(0.034, 0.345, 0.010),
             location=(S.CHAIN_X, -0.495, 0.445), rotation=(math.radians(5.5), 0.0, 0.0),
             bevel=0.003, mat_name="trim_black_matte", col=col_wheels, parent=root)
    make_box("ChainGuard_OuterFlange", size=(0.007, 0.340, 0.036),
             location=(S.CHAIN_X - 0.016, -0.495, 0.428), rotation=(math.radians(5.5), 0.0, 0.0),
             bevel=0.002, mat_name="trim_black_matte", col=col_wheels, parent=root)
    # 2 кронштейна кожуха цепи к левому плечу маятника (гарантируют 100% контакт по BVH!)
    for gi, gy in enumerate((-0.365, -0.600)):
        make_beam(f"ChainGuard_Mount_{gi+1}",
                  (S.CHAIN_X - 0.012, gy, 0.428), (-S.SWING_HALF_W_R, gy, 0.355),
                  width=0.012, height=0.020, mat_name="trim_black_matte", col=col_wheels, parent=root)
    # Резиновый слайдер цепи на передней части маятника
    make_box("Swingarm_ChainSlider", size=(0.034, 0.145, 0.072),
             location=(-S.SWING_HALF_W_F, -0.235, 0.345), bevel=0.005,
             mat_name="rubber_black", col=col_wheels, parent=root)

    return pivots
