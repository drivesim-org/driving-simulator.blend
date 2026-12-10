# -*- coding: utf-8 -*-
"""
Кузовные элементы классического европейского трактора 4WD (DriveSim Agri AG-110):
- цельный покатый красный капот с плавными обводами (откидывается вверх на 58° через open_hood!);
- 6-стоечная кабина безопасности ROPS (ПОЛНОСТЬЮ БЕЗ СТЁКОЛ, с чёрными уплотнителями проёмов);
- 2 распашные двери кабины ROPS с петлями на средних стойках B (open_door_FL, open_door_FR);
- формованная красная крыша ROPS (Z = 2.82 м) с козырьком и светлой обивкой потолка;
- массивные задние крылья над колёсами Ø1.62 м с чёрными расширителями, брызговиками и 3-ступенчатыми лестницами;
- топливный бак 160 л (слева), ящик АКБ + пневморесивер (справа) и опоры кабины на трансмиссию.
"""

import math
import bmesh
from mathutils import Vector

import specs as S
from geom_utils import (
    get_or_create_collection, make_empty, create_mesh_object, build_grid_bmesh,
    add_solidify, make_box, make_beam, make_cylinder, make_rod, make_uv_plate,
)


def _hood_section_point(u_y, t_arc):
    """
    Вычисляет мировые координаты (x, y, z) гладкого покатого тракторного капота.
    u_y in [0..1]: 0 = задняя кромка у кабины (Y=2.93), 1 = нос капота (Y=4.54).
    t_arc in [-1..+1]: поперечный профиль от левого нижнего края (-1) через верх (0) до правого (+1).
    """
    y = (S.Y_HOOD_REAR + 0.01) + u_y * (S.Y_HOOD_FRONT - (S.Y_HOOD_REAR + 0.01))
    # Лёгкое сужение капота к передней маске
    hw_bot = S.HOOD_HALF_W_BOT * (1.0 - 0.14 * (u_y ** 1.25))
    hw_top = S.HOOD_HALF_W_TOP * (1.0 - 0.16 * (u_y ** 1.25))
    # Покатая верхняя линия (у кабины 1.82 м, спереди 1.63 м + плавный скос носа)
    z_bot = S.Z_HOOD_BOT + 0.02 * u_y
    z_top = S.Z_HOOD_TOP_R - 0.15 * u_y - 0.05 * (u_y ** 3.2)

    sgn = -1.0 if t_arc < 0.0 else 1.0
    a = abs(t_arc)  # 0 = центр верха, 1 = нижний край боковины
    if a <= 0.42:
        # Верхняя слегка выпуклая крышка капота
        f = a / 0.42
        x = sgn * hw_top * f
        z = z_top - 0.022 * (f ** 2.0)
    elif a <= 0.62:
        # Скруглённый верхний плечевой радиус (характерная грань европейских тракторов)
        f = (a - 0.42) / 0.20
        ang = f * (math.pi * 0.5)
        r_sh = 0.065
        cx = hw_top + (hw_bot - hw_top) * 0.35 - r_sh
        cz = z_top - 0.022 - r_sh
        x = sgn * (cx + r_sh * math.sin(ang))
        z = cz + r_sh * math.cos(ang)
    else:
        # Почти вертикальная чуть сужающаяся книзу боковина капота
        f = (a - 0.62) / 0.38
        x_start = hw_top + (hw_bot - hw_top) * 0.35
        z_start = z_top - 0.022 - 0.065
        x = sgn * (x_start + (hw_bot - x_start) * f)
        z = z_start + (z_bot - z_start) * f
    return Vector((x, y, z))


def _build_hood(root, col):
    """Строит откидной капот трактора на заднем шарнире PIVOT_HOOD (open_hood!)."""
    piv_w = Vector(S.PIVOT_HOOD)
    hood_piv = make_empty("Tractor_Hood_Pivot", location=piv_w, col=col, parent=root, size=0.14)

    # 1. Гладкая красная оболочка капота (в локальных координатах относительно hood_piv!)
    nu, nv = 16, 25
    grid = []
    for iu in range(nu):
        u_y = iu / (nu - 1)
        row = []
        for iv in range(nv):
            t_arc = -1.0 + 2.0 * iv / (nv - 1)
            row.append(_hood_section_point(u_y, t_arc) - piv_w)
        grid.append(row)

    bm = build_grid_bmesh(grid, closed_u=False, closed_v=False, flange_depth=0.018)
    hood_shell = create_mesh_object("Tractor_Hood_Shell", bm, mat_name="paint_tractor_red",
                                    col=col, parent=hood_piv, smooth=True, edge_split_deg=38.0)
    add_solidify(hood_shell, thickness=0.010, offset=-1.0)

    # Внутренний стальной каркас-рама капота (жёсткость при подъёме + связность всех деталей на капоте!)
    for sgn, tag in ((-1, "L"), (1, "R")):
        p_rear = Vector((sgn * 0.31, S.Y_HOOD_REAR + 0.04, S.Z_HOOD_TOP_R - 0.08)) - piv_w
        p_front = Vector((sgn * 0.25, S.Y_HOOD_FRONT - 0.08, S.Z_HOOD_TOP_F - 0.07)) - piv_w
        make_beam(f"Hood_InnerRail_{tag}", p_rear, p_front, width=0.032, height=0.036,
                  mat_name="chassis_dark_steel", col=col, parent=hood_piv)
        # Кронштейн петли капота (примыкает к передней стенке кабины!)
        make_box(f"Hood_HingeArm_{tag}", size=(0.028, 0.090, 0.060),
                 location=(sgn * 0.28, -0.02, -0.02), bevel=0.004,
                 mat_name="chassis_cast_iron", col=col, parent=hood_piv)

    # Передняя поперечина и наклонная лицевая маска радиатора (поднимается вместе с капотом!)
    p_nose_c = Vector((0.0, S.Y_HOOD_FRONT - 0.03, 1.385)) - piv_w
    make_box("Hood_FrontMask_Frame", size=(0.64, 0.085, 0.455),
             location=p_nose_c, rotation=(math.radians(10.0), 0.0, 0.0), bevel=0.018,
             mat_name="paint_tractor_red", col=col, parent=hood_piv)
    # Чёрная сотовая решётка радиатора на передней маске
    make_box("Hood_FrontGrille_Core", size=(0.54, 0.040, 0.365),
             location=p_nose_c + Vector((0.0, 0.030, -0.005)), rotation=(math.radians(10.0), 0.0, 0.0),
             bevel=0.006, mat_name="grille_black_mesh", col=col, parent=hood_piv)
    # Горизонтальные хромированные/чёрные ламели передней решётки
    for k in range(7):
        dz = -0.13 + k * 0.043
        make_box(f"Hood_FrontGrille_Slat_{k+1}", size=(0.52, 0.022, 0.012),
                 location=p_nose_c + Vector((0.0, 0.048 - dz * 0.176, dz)),
                 rotation=(math.radians(10.0), 0.0, 0.0), bevel=0.002,
                 mat_name="cab_frame_dark", col=col, parent=hood_piv)

    # Чёрные боковые вентиляционные решётки (жабры) по обеим сторонам капота
    for sgn, tag in ((-1, "L"), (1, "R")):
        # Передняя и задняя секции боковых решёток
        for sec_i, (y_c, l_y, z_c, h_z, x_m) in enumerate([
            (4.12, 0.56, 1.37, 0.25, 0.340),
            (3.46, 0.56, 1.41, 0.28, 0.366),
        ]):
            loc_l = Vector((sgn * x_m, y_c, z_c)) - piv_w
            make_box(f"Hood_SideVent_{tag}_{sec_i+1}", size=(0.036, l_y, h_z),
                     location=loc_l, rotation=(0.0, 0.0, math.radians(sgn * -3.5)), bevel=0.006,
                     mat_name="grille_black_mesh", col=col, parent=hood_piv)
            # Рельефные рёбра жалюзи
            for r_i in range(5):
                rz = (r_i - 2) * (h_z * 0.17)
                make_box(f"Hood_SideVentBar_{tag}_{sec_i+1}_{r_i+1}",
                         size=(0.016, l_y - 0.04, 0.010),
                         location=loc_l + Vector((sgn * 0.014, 0.0, rz)),
                         rotation=(0.0, 0.0, math.radians(sgn * -3.5)),
                         mat_name="cab_frame_dark", col=col, parent=hood_piv)

        # Фирменная полоса-деколь "DriveSim Agri · AG-110 4WD" вдоль верхней боковины капота!
        # Капот слегка сужается вперёд (+Y) примерно на 2.6°, поэтому согласуем угол строго с поверхностью!
        loc_dec = Vector((sgn * 0.376, 3.74, 1.605)) - piv_w
        make_uv_plate(
            f"Hood_Decal_Stripe_{tag}", width=1.18, height=0.170, thickness=0.018,
            facing="+X" if sgn > 0 else "-X",
            location=loc_dec,
            rotation=(math.radians(-6.0), math.radians(sgn * -2.0), math.radians(sgn * 2.6)),
            mat_name="decal_hood_stripe", col=col, parent=hood_piv
        )

    # Нижняя опора-замок капота спереди (касается кронштейна радиатора в закрытом состоянии!)
    make_box("Hood_FrontLatch_Pin", size=(0.06, 0.06, 0.14),
             location=Vector((0.0, S.Y_HOOD_FRONT - 0.08, 1.15)) - piv_w,
             mat_name="chassis_cast_iron", col=col, parent=hood_piv)

    return hood_piv


def _build_cab_rops_and_doors(root, col):
    """Строит 6-стоечную кабину ROPS БЕЗ СТЁКОЛ и 2 распашные двери (open_door_FL / FR)."""
    # 1. Пол кабины и 4 силовые виброопоры на корпус КПП/заднего моста (надёжная связь с шасси!)
    make_box("Cab_Floor_MainPlate", size=(S.CAB_HALF_W_BOT * 2.0, S.Y_CAB_FRONT - S.Y_CAB_REAR + 0.04, 0.055),
             location=(0.0, 0.5 * (S.Y_CAB_FRONT + S.Y_CAB_REAR), S.Z_CAB_FLOOR), bevel=0.008,
             mat_name="chassis_dark_steel", col=col, parent=root)
    # Резиновый рифлёный коврик на полу внутри кабины
    make_box("Cab_Floor_RubberMat", size=(S.CAB_HALF_W_BOT * 1.88, S.Y_CAB_FRONT - S.Y_CAB_REAR - 0.08, 0.016),
             location=(0.0, 0.5 * (S.Y_CAB_FRONT + S.Y_CAB_REAR), S.Z_CAB_FLOOR + 0.030), bevel=0.004,
             mat_name="floor_rubber_mat", col=col, parent=root)

    # 4 мощные виброопоры от пола кабины вниз к корпусу КПП (Y=2.66) и к рукавам заднего моста (Y=1.54)!
    for sgn, tag in ((-1, "L"), (1, "R")):
        # Передние кронштейны кабины к боковине картера КПП (X=±0.26..±0.54, Z=0.92..1.32)
        make_beam(f"Cab_FrontMount_Strut_{tag}",
                  (sgn * 0.24, 2.66, 0.94), (sgn * 0.56, 2.66, S.Z_CAB_FLOOR),
                  width=0.08, height=0.08, mat_name="chassis_cast_iron", col=col, parent=root)
        make_cylinder(f"Cab_FrontMount_Bush_{tag}", radius=0.046, depth=0.08, segments=16, axis="Z",
                      location=(sgn * 0.56, 2.66, S.Z_CAB_FLOOR - 0.04),
                      mat_name="rubber_black", col=col, parent=root)
        # Задние опоры кабины прямо на чугунные рукава заднего моста (Y=1.54, Z=0.81..1.32)!
        make_beam(f"Cab_RearMount_Strut_{tag}",
                  (sgn * 0.54, S.Y_TR_AXLE_R, 0.86), (sgn * 0.56, S.Y_TR_AXLE_R, S.Z_CAB_FLOOR),
                  width=0.09, height=0.09, mat_name="chassis_cast_iron", col=col, parent=root)
        make_cylinder(f"Cab_RearMount_Bush_{tag}", radius=0.052, depth=0.09, segments=16, axis="Z",
                      location=(sgn * 0.56, S.Y_TR_AXLE_R, S.Z_CAB_FLOOR - 0.045),
                      mat_name="rubber_black", col=col, parent=root)

    # 2. Передний моторный щит (нижняя стенка под ветровым проёмом, стыкуется с капотом!)
    make_box("Cab_Firewall_Main", size=(S.CAB_HALF_W_BOT * 2.02, 0.075, S.Z_CAB_BELT - S.Z_CAB_FLOOR + 0.04),
             location=(0.0, S.Y_CAB_FRONT, 0.5 * (S.Z_CAB_FLOOR + S.Z_CAB_BELT)), bevel=0.010,
             mat_name="cab_frame_dark", col=col, parent=root)
    # Красная передняя верхняя окантовка под лобовым проёмом (капотный упор)
    make_box("Cab_Cowl_RedPanel", size=(S.CAB_HALF_W_BELT * 1.94, 0.095, 0.115),
             location=(0.0, S.Y_CAB_FRONT - 0.01, S.Z_CAB_BELT + 0.015), bevel=0.012,
             mat_name="paint_tractor_red", col=col, parent=root)
    # Опорные петли на моторном щите для капота
    for sgn, tag in ((-1, "L"), (1, "R")):
        make_box(f"Cab_HoodHingeBracket_{tag}", size=(0.055, 0.075, 0.075),
                 location=(sgn * 0.28, S.Y_CAB_FRONT + 0.02, S.Z_HOOD_TOP_R - 0.02),
                 bevel=0.005, mat_name="chassis_cast_iron", col=col, parent=root)

    # 3. Задняя нижняя стенка кабины (от пола Z=1.32 до подоконника Z=1.78, Y=1.28)
    make_box("Cab_RearLowerWall", size=(S.CAB_HALF_W_BOT * 2.0, 0.065, S.Z_CAB_BELT - S.Z_CAB_FLOOR + 0.04),
             location=(0.0, S.Y_CAB_REAR, 0.5 * (S.Z_CAB_FLOOR + S.Z_CAB_BELT)), bevel=0.008,
             mat_name="cab_frame_dark", col=col, parent=root)
    # Наружная красная накладка под задним окном
    make_box("Cab_RearBelt_Trim", size=(S.CAB_HALF_W_BELT * 1.90, 0.075, 0.090),
             location=(0.0, S.Y_CAB_REAR - 0.01, S.Z_CAB_BELT), bevel=0.008,
             mat_name="paint_tractor_red", col=col, parent=root)

    # 4. 6 МОЩНЫХ СТОЕК КАРКАСА БЕЗОПАСНОСТИ ROPS (A, B, C слева и справа)
    for sgn, tag in ((-1, "L"), (1, "R")):
        # Стойка A (передняя, с элегантным наклоном назад от поясной линии к крыше!)
        a_bot = (sgn * 0.70, S.Y_CAB_FRONT, S.Z_CAB_FLOOR)
        a_mid = (sgn * 0.75, S.Y_CAB_FRONT - 0.02, S.Z_CAB_BELT)
        a_top = (sgn * 0.69, S.Y_CAB_FRONT - 0.16, S.Z_CAB_ROOF_BOT + 0.02)
        make_beam(f"Cab_ROPS_PillarA_Low_{tag}", a_bot, a_mid, width=0.072, height=0.072,
                  bevel=0.008, mat_name="cab_frame_dark", col=col, parent=root)
        make_beam(f"Cab_ROPS_PillarA_Up_{tag}", a_mid, a_top, width=0.068, height=0.068,
                  bevel=0.008, mat_name="cab_frame_dark", col=col, parent=root)

        # Стойка B (средняя — несущая стойка дверных петель!)
        b_bot = (sgn * 0.70, S.Y_CAB_MID_B, S.Z_CAB_FLOOR)
        b_mid = (sgn * 0.75, S.Y_CAB_MID_B, S.Z_CAB_BELT)
        b_top = (sgn * 0.69, S.Y_CAB_MID_B, S.Z_CAB_ROOF_BOT + 0.02)
        make_beam(f"Cab_ROPS_PillarB_Low_{tag}", b_bot, b_mid, width=0.072, height=0.072,
                  bevel=0.008, mat_name="cab_frame_dark", col=col, parent=root)
        make_beam(f"Cab_ROPS_PillarB_Up_{tag}", b_mid, b_top, width=0.066, height=0.066,
                  bevel=0.008, mat_name="cab_frame_dark", col=col, parent=root)

        # Стойка C (задняя, с лёгким наклоном вперёд к крыше!)
        c_bot = (sgn * 0.70, S.Y_CAB_REAR, S.Z_CAB_FLOOR)
        c_mid = (sgn * 0.74, S.Y_CAB_REAR, S.Z_CAB_BELT)
        c_top = (sgn * 0.68, S.Y_CAB_REAR + 0.09, S.Z_CAB_ROOF_BOT + 0.02)
        make_beam(f"Cab_ROPS_PillarC_Low_{tag}", c_bot, c_mid, width=0.072, height=0.072,
                  bevel=0.008, mat_name="cab_frame_dark", col=col, parent=root)
        make_beam(f"Cab_ROPS_PillarC_Up_{tag}", c_mid, c_top, width=0.066, height=0.066,
                  bevel=0.008, mat_name="cab_frame_dark", col=col, parent=root)

        # Верхняя продольная балка крыши ROPS (от A до C)
        make_beam(f"Cab_ROPS_HeaderSide_{tag}", a_top, c_top, width=0.070, height=0.070,
                  bevel=0.006, mat_name="cab_frame_dark", col=col, parent=root)
        # Боковая поясная балка за дверью (от B до C) + внутренняя обшивка заднего крыла в кабине
        make_beam(f"Cab_ROPS_BeltRear_{tag}", b_mid, c_mid, width=0.068, height=0.068,
                  bevel=0.006, mat_name="cab_frame_dark", col=col, parent=root)
        make_box(f"Cab_InnerFenderBox_{tag}", size=(0.18, S.Y_CAB_MID_B - S.Y_CAB_REAR + 0.06, 0.44),
                 location=(sgn * 0.63, 0.5 * (S.Y_CAB_MID_B + S.Y_CAB_REAR), S.Z_CAB_FLOOR + 0.22),
                 bevel=0.015, mat_name="interior_dash_dark", col=col, parent=root)
        # Порог дверного проёма
        make_beam(f"Cab_DoorSill_{tag}", a_bot, b_bot, width=0.074, height=0.064,
                  bevel=0.006, mat_name="cab_frame_dark", col=col, parent=root)
        # Резиновые уплотнители открытого заднего бокового окна (БЕЗ СТЕКЛА!)
        make_beam(f"Cab_Seal_SideRear_B_{tag}", b_mid, b_top, width=0.026, height=0.026,
                  mat_name="rubber_black", col=col, parent=root)
        make_beam(f"Cab_Seal_SideRear_C_{tag}", c_mid, c_top, width=0.026, height=0.026,
                  mat_name="rubber_black", col=col, parent=root)

    # Поперечные верхние балки крыши ROPS (спереди и сзади) + уплотнители лобового и заднего проёмов (БЕЗ СТЁКОЛ!)
    make_beam("Cab_ROPS_HeaderFront",
              (-0.70, S.Y_CAB_FRONT - 0.16, S.Z_CAB_ROOF_BOT + 0.02),
              ( 0.70, S.Y_CAB_FRONT - 0.16, S.Z_CAB_ROOF_BOT + 0.02),
              width=0.074, height=0.072, bevel=0.006, mat_name="cab_frame_dark", col=col, parent=root)
    make_beam("Cab_ROPS_HeaderRear",
              (-0.69, S.Y_CAB_REAR + 0.09, S.Z_CAB_ROOF_BOT + 0.02),
              ( 0.69, S.Y_CAB_REAR + 0.09, S.Z_CAB_ROOF_BOT + 0.02),
              width=0.074, height=0.072, bevel=0.006, mat_name="cab_frame_dark", col=col, parent=root)
    # Резиновый уплотнитель лобового и заднего проёмов (нижняя и верхняя кромки)
    make_box("Cab_WS_RubberSeal_Bot", size=(1.44, 0.036, 0.028),
             location=(0.0, S.Y_CAB_FRONT - 0.02, S.Z_CAB_BELT + 0.068),
             mat_name="rubber_black", col=col, parent=root)
    make_box("Cab_RW_RubberSeal_Bot", size=(1.42, 0.036, 0.028),
             location=(0.0, S.Y_CAB_REAR, S.Z_CAB_BELT + 0.042),
             mat_name="rubber_black", col=col, parent=root)

    # 5. ФОРМОВАННАЯ КРАСНАЯ КРЫША ROPS (верх ровно на Z = 2.820 м!)
    y_roof_c = 0.5 * (S.Y_CAB_FRONT - 0.02 + S.Y_CAB_REAR + 0.02)  # ~2.09
    l_roof = (S.Y_CAB_FRONT - S.Y_CAB_REAR) + 0.12               # ~1.78 м (с козырьками!)
    # Чёрная нижняя обвязка крыши (с нишами для рабочих фар!)
    make_box("Cab_Roof_BaseTrim", size=(1.50, l_roof - 0.06, 0.075),
             location=(0.0, y_roof_c, S.Z_CAB_ROOF_BOT + 0.038), bevel=0.018,
             mat_name="cab_frame_dark", col=col, parent=root)
    # Главный красный колпак крыши с плавной фаской и вентиляционным горбом (верх Z = 2.82 м!)
    make_box("Cab_Roof_RedCap", size=(1.56, l_roof, 0.105),
             location=(0.0, y_roof_c, S.Z_CAB_ROOF_TOP - 0.0525), bevel=0.034, bevel_segs=3,
             mat_name="paint_tractor_red", col=col, parent=root)
    # Центральный блок вентиляции/кондиционера на крыше (в пределах высоты 2.82 м)
    make_box("Cab_Roof_HVAC_Pod", size=(0.94, 0.84, 0.045),
             location=(0.0, y_roof_c - 0.10, S.Z_CAB_ROOF_TOP - 0.012), bevel=0.016,
             mat_name="paint_tractor_red_matte", col=col, parent=root)
    # Внутренняя светлая обивка потолка кабины
    make_box("Cab_Headliner_Panel", size=(1.32, 1.38, 0.035),
             location=(0.0, y_roof_c, S.Z_CAB_ROOF_BOT + 0.005), bevel=0.010,
             mat_name="cab_headliner", col=col, parent=root)

    # 6. 2 РАСПАШНЫЕ ДВЕРИ КАБИНЫ ROPS (БЕЗ СТЁКОЛ! Петли на стойках B -> open_door_FL / FR!)
    door_pivots = {}
    for sgn, tag in ((-1, "FL"), (1, "FR")):
        piv_pos = Vector(S.PIVOT_DOOR_FL if sgn < 0 else S.PIVOT_DOOR_FR)
        dpiv = make_empty(f"Tractor_Door_{tag}_Pivot", location=piv_pos, col=col, parent=root, size=0.12)
        door_pivots[f"Door_{tag}"] = dpiv

        # Контурные углы двери (мировые -> локальные к dpiv)
        p_b_bot = Vector((sgn * 0.725, S.Y_CAB_MID_B + 0.025, S.Z_CAB_FLOOR + 0.035)) - piv_pos
        p_b_mid = Vector((sgn * 0.768, S.Y_CAB_MID_B + 0.025, S.Z_CAB_BELT)) - piv_pos
        p_b_top = Vector((sgn * 0.715, S.Y_CAB_MID_B + 0.025, S.Z_CAB_ROOF_BOT - 0.015)) - piv_pos
        p_a_bot = Vector((sgn * 0.725, S.Y_CAB_FRONT - 0.035, S.Z_CAB_FLOOR + 0.035)) - piv_pos
        p_a_mid = Vector((sgn * 0.768, S.Y_CAB_FRONT - 0.055, S.Z_CAB_BELT)) - piv_pos
        p_a_top = Vector((sgn * 0.715, S.Y_CAB_FRONT - 0.185, S.Z_CAB_ROOF_BOT - 0.015)) - piv_pos

        # Мощная трубчатая рама двери (4 стороны + средняя перемычка на уровне пояса -> БЕЗ СТЕКЛА!)
        make_beam(f"Door_{tag}_Frame_RearLow", p_b_bot, p_b_mid, width=0.042, height=0.044,
                  bevel=0.005, mat_name="cab_frame_dark", col=col, parent=dpiv)
        make_beam(f"Door_{tag}_Frame_RearUp",  p_b_mid, p_b_top, width=0.040, height=0.042,
                  bevel=0.005, mat_name="cab_frame_dark", col=col, parent=dpiv)
        make_beam(f"Door_{tag}_Frame_FrontLow", p_a_bot, p_a_mid, width=0.042, height=0.044,
                  bevel=0.005, mat_name="cab_frame_dark", col=col, parent=dpiv)
        make_beam(f"Door_{tag}_Frame_FrontUp",  p_a_mid, p_a_top, width=0.040, height=0.042,
                  bevel=0.005, mat_name="cab_frame_dark", col=col, parent=dpiv)
        make_beam(f"Door_{tag}_Frame_Bottom", p_b_bot, p_a_bot, width=0.044, height=0.044,
                  bevel=0.005, mat_name="cab_frame_dark", col=col, parent=dpiv)
        make_beam(f"Door_{tag}_Frame_Belt",   p_b_mid, p_a_mid, width=0.042, height=0.056,
                  bevel=0.006, mat_name="paint_tractor_red", col=col, parent=dpiv)
        make_beam(f"Door_{tag}_Frame_Top",    p_b_top, p_a_top, width=0.040, height=0.042,
                  bevel=0.005, mat_name="cab_frame_dark", col=col, parent=dpiv)

        # Нижняя красная защитная панель двери (высота 0.16 м у порога — остальное открытый обзорный проём!)
        p_low_c = 0.5 * (p_b_bot + p_a_bot) + Vector((0.0, 0.0, 0.085))
        make_box(f"Door_{tag}_LowerKickPanel", size=(0.038, 0.74, 0.17),
                 location=p_low_c, bevel=0.006, mat_name="paint_tractor_red", col=col, parent=dpiv)

        # 2 наружные стальные петли (физически входят в стойку B!)
        for hi, hz in enumerate((1.62, 2.38)):
            make_box(f"Door_{tag}_Hinge_{hi+1}", size=(0.075, 0.052, 0.068),
                     location=(Vector((sgn * 0.750, S.Y_CAB_MID_B + 0.015, hz)) - piv_pos),
                     bevel=0.005, mat_name="chassis_cast_iron", col=col, parent=dpiv)

        # Наружная ручка двери + кнопка замка + внутренний поручень входа!
        p_hdl = Vector((sgn * 0.790, S.Y_CAB_FRONT - 0.10, S.Z_CAB_BELT + 0.01)) - piv_pos
        make_box(f"Door_{tag}_OuterHandle_Base", size=(0.036, 0.145, 0.046),
                 location=p_hdl, bevel=0.006, mat_name="trim_black_matte", col=col, parent=dpiv)
        make_cylinder(f"Door_{tag}_LockButton", radius=0.012, depth=0.024, segments=14, axis="X",
                      location=p_hdl + Vector((sgn * 0.014, 0.045, 0.0)),
                      mat_name="chrome", col=col, parent=dpiv)
        # Внутренний длинный поручень двери (удобно забираться в кабину!)
        p_grab1 = Vector((sgn * 0.730, S.Y_CAB_FRONT - 0.15, S.Z_CAB_BELT - 0.04)) - piv_pos
        p_grab2 = Vector((sgn * 0.720, S.Y_CAB_MID_B + 0.18, S.Z_CAB_BELT - 0.04)) - piv_pos
        make_rod(f"Door_{tag}_InnerGrabRail", p_grab1, p_grab2, radius=0.014, segments=14,
                 mat_name="trim_black_matte", col=col, parent=dpiv)
        make_rod(f"Door_{tag}_InnerGrabPostF", p_grab1, p_grab1 + Vector((sgn * 0.042, 0.0, 0.0)),
                 radius=0.012, segments=12, mat_name="trim_black_matte", col=col, parent=dpiv)
        make_rod(f"Door_{tag}_InnerGrabPostR", p_grab2, p_grab2 + Vector((sgn * 0.042, 0.0, 0.0)),
                 radius=0.012, segments=12, mat_name="trim_black_matte", col=col, parent=dpiv)

    return door_pivots


def _build_fenders_steps_tanks(root, col):
    """Строит массивные задние крылья, 3-ступенчатые лестницы входа, бак 160 л и ящик АКБ."""
    r_fend = S.TR_R_TIRE_R + 0.088    # 0.898 м — ровный чистый зазор 88 мм над 3D-протектором Ø1.62 м!
    y_ax = S.Y_TR_AXLE_R              # +1.540
    z_ax = S.TR_R_TIRE_R              # 0.810

    for sgn, tag in ((-1, "L"), (1, "R")):
        # 1. Красное металлическое основное заднее крыло (дуга от -54° спереди до +62° сзади)
        n_seg = 22
        ang_start = math.radians(-54.0)
        ang_end   = math.radians(+62.0)
        grid_red = []
        grid_ext = []
        for i in range(n_seg):
            f = i / (n_seg - 1)
            ang = ang_start + f * (ang_end - ang_start)
            # ang = 0 -> верх колеса (Y=y_ax, Z=z_ax + r_fend); ang < 0 -> спереди (+Y); ang > 0 -> сзади (-Y)
            yy = y_ax - r_fend * math.sin(ang)
            zz = z_ax + r_fend * math.cos(ang)
            # Красная часть: от внутренней стенки кабины (0.68) до внешнего плеча (1.06)
            row_r = [
                Vector((sgn * 0.68, yy, zz - 0.035)),
                Vector((sgn * 0.72, yy, zz)),
                Vector((sgn * 1.04, yy, zz)),
                Vector((sgn * 1.07, yy, zz - 0.025)),
            ]
            grid_red.append(row_r)
            # Чёрный пластиковый расширитель крыла: от 1.04 до 1.195 (полностью перекрывает шину 480 мм!)
            row_e = [
                Vector((sgn * 1.03, yy, zz - 0.015)),
                Vector((sgn * 1.18, yy, zz - 0.012)),
                Vector((sgn * 1.20, yy, zz - 0.060)),
            ]
            grid_ext.append(row_e)

        bm_r = build_grid_bmesh(grid_red)
        fend_r = create_mesh_object(f"RearFender_Red_{tag}", bm_r, mat_name="paint_tractor_red",
                                    col=col, parent=root, smooth=True, edge_split_deg=35.0)
        add_solidify(fend_r, thickness=0.016, offset=-1.0)

        bm_e = build_grid_bmesh(grid_ext)
        fend_e = create_mesh_object(f"RearFender_BlackExt_{tag}", bm_e, mat_name="trim_black_matte",
                                    col=col, parent=root, smooth=True, edge_split_deg=35.0)
        add_solidify(fend_e, thickness=0.014, offset=-1.0)

        # Внутренняя боковая юбка-щиток заднего крыла (закрывает просвет между крылом и кабиной!)
        make_box(f"RearFender_InnerWall_{tag}", size=(0.045, 0.96, 0.56),
                 location=(sgn * 0.69, y_ax, S.Z_CAB_FLOOR + 0.12), bevel=0.008,
                 mat_name="paint_tractor_red_matte", col=col, parent=root)
        # Силовой кронштейн от заднего крыла к чугунному рукаву заднего моста
        make_beam(f"RearFender_Support_{tag}",
                  (sgn * 0.58, y_ax, z_ax + 0.05), (sgn * 0.88, y_ax, z_ax + r_fend - 0.02),
                  width=0.055, height=0.055, mat_name="chassis_cast_iron", col=col, parent=root)

        # Задний вертикальный резиновый брызговик на кромке крыла
        y_end = y_ax - r_fend * math.sin(ang_end)
        z_end = z_ax + r_fend * math.cos(ang_end)
        make_box(f"RearFender_Mudflap_{tag}", size=(0.50, 0.018, 0.34),
                 location=(sgn * 0.94, y_end - 0.01, z_end - 0.16), bevel=0.003,
                 mat_name="rubber_black", col=col, parent=root)

        # 2. 3-СТУПЕНЧАТАЯ ЛЕСТНИЦА ВХОДА В КАБИНУ (перед задним крылом, с рифлёными ступенями!)
        y_st_f = 2.78
        y_st_r = 2.38
        x_in = sgn * 0.68
        x_out = sgn * 0.92
        # Две вертикально-наклонные стальные тетивы лестницы от пола кабины (Z=1.32) вниз до нижней ступени (Z=0.52)
        make_beam(f"CabSteps_RailF_{tag}",
                  (sgn * 0.70, y_st_f, S.Z_CAB_FLOOR), (sgn * 0.88, y_st_f, 0.50),
                  width=0.036, height=0.045, mat_name="chassis_dark_steel", col=col, parent=root)
        make_beam(f"CabSteps_RailR_{tag}",
                  (sgn * 0.70, y_st_r, S.Z_CAB_FLOOR), (sgn * 0.88, y_st_r, 0.50),
                  width=0.036, height=0.045, mat_name="chassis_dark_steel", col=col, parent=root)
        # Связь задней тетивы лестницы с передней кромкой красного заднего крыла
        y_fend_f = y_ax - r_fend * math.sin(ang_start)
        z_fend_f = z_ax + r_fend * math.cos(ang_start)
        make_beam(f"CabSteps_FenderTie_{tag}",
                  (sgn * 0.82, y_st_r, 1.10), (sgn * 0.84, y_fend_f, z_fend_f),
                  width=0.040, height=0.040, mat_name="chassis_dark_steel", col=col, parent=root)

        # 3 широкие антискользящие ступеньки
        for st_i, (sz, sx) in enumerate([(0.54, 0.87), (0.80, 0.82), (1.06, 0.77)]):
            make_box(f"CabSteps_Tread_{tag}_{st_i+1}", size=(0.18, y_st_f - y_st_r + 0.04, 0.030),
                     location=(sgn * sx, 0.5 * (y_st_f + y_st_r), sz), bevel=0.004,
                     mat_name="step_checker_steel", col=col, parent=root)
        # Наружный поручень для подъёма на стойке A
        make_rod(f"CabSteps_Handrail_{tag}",
                 (sgn * 0.78, S.Y_CAB_FRONT - 0.04, 1.38), (sgn * 0.81, S.Y_CAB_FRONT - 0.07, 2.02),
                 radius=0.015, segments=14, mat_name="cab_frame_dark", col=col, parent=root)
        make_rod(f"CabSteps_HandrailPinB_{tag}",
                 (sgn * 0.71, S.Y_CAB_FRONT - 0.02, 1.38), (sgn * 0.78, S.Y_CAB_FRONT - 0.04, 1.38),
                 radius=0.013, segments=12, mat_name="cab_frame_dark", col=col, parent=root)
        make_rod(f"CabSteps_HandrailPinT_{tag}",
                 (sgn * 0.73, S.Y_CAB_FRONT - 0.06, 2.02), (sgn * 0.81, S.Y_CAB_FRONT - 0.07, 2.02),
                 radius=0.013, segments=12, mat_name="cab_frame_dark", col=col, parent=root)

    # 3. ЛЕВЫЙ ТОПЛИВНЫЙ БАК 160 Л (под левой ступенькой, жёстко притянут хомутами к остову КПП!)
    make_box("Tractor_FuelTank_160L", size=(0.36, 0.68, 0.44),
             location=(-0.54, 2.66, 0.82), bevel=0.036,
             mat_name="trim_black_matte", col=col, parent=root)
    # Стальные кронштейны крепления бака к чугунному корпусу трансмиссии
    for sy in (2.46, 2.86):
        make_box(f"FuelTank_Bracket_{int(sy*100)}", size=(0.46, 0.055, 0.065),
                 location=(-0.38, sy, 0.64), bevel=0.005,
                 mat_name="chassis_cast_iron", col=col, parent=root)
        make_box(f"FuelTank_Strap_{int(sy*100)}", size=(0.38, 0.042, 0.46),
                 location=(-0.54, sy, 0.82), bevel=0.004,
                 mat_name="chassis_dark_steel", col=col, parent=root)
    # Заливная горловина бака с красной крышкой
    make_cylinder("FuelTank_FillerNeck", radius=0.034, depth=0.10, segments=18, axis="Z",
                  location=(-0.64, 2.94, 1.07), mat_name="chassis_dark_steel", col=col, parent=root)
    make_cylinder("FuelTank_Cap", radius=0.042, depth=0.036, segments=18, axis="Z",
                  location=(-0.64, 2.94, 1.13), bevel=0.005, mat_name="scv_red", col=col, parent=root)

    # 4. ПРАВЫЙ ЯЩИК АКБ 12V + ПНЕВМОРЕСИВЕР ТОРМОЗОВ ПРИЦЕПА (справа под кабиной!)
    make_box("Tractor_BatteryBox", size=(0.32, 0.46, 0.34),
             location=(0.50, 2.82, 0.84), bevel=0.014,
             mat_name="chassis_dark_steel", col=col, parent=root)
    make_box("BatteryBox_Support", size=(0.42, 0.42, 0.06),
             location=(0.36, 2.82, 0.66), bevel=0.005,
             mat_name="chassis_cast_iron", col=col, parent=root)
    # Цилиндрический ресивер воздушных тормозов прицепа (8 бар!)
    make_cylinder("Tractor_AirBrakeTank", radius=0.115, depth=0.52, segments=24, axis="Y",
                  location=(0.50, 2.40, 0.72), bevel=0.025,
                  mat_name="chassis_dark_steel", col=col, parent=root)
    for ay in (2.26, 2.54):
        make_box(f"AirBrakeTank_Mount_{int(ay*100)}", size=(0.36, 0.048, 0.08),
                 location=(0.36, ay, 0.72), mat_name="chassis_cast_iron", col=col, parent=root)


def build_body_and_closures(root):
    """Собирает все кузовные модули трактора и возвращает словарь пивотов подвижных узлов."""
    col = get_or_create_collection("01_Tractor_Body_Cab")
    hood_piv = _build_hood(root, col)
    door_pivots = _build_cab_rops_and_doors(root, col)
    _build_fenders_steps_tanks(root, col)

    pivots = {"Hood": hood_piv}
    pivots.update(door_pivots)
    return pivots
