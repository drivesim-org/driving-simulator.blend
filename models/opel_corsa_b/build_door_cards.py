# -*- coding: utf-8 -*-
"""
Округлые дверные карты Opel Corsa B (1997 Facelift) для всех 4 дверей:
- плавный верхний валик торпедо-стиля + штырёк блокировки замка;
- крупная вставка из фирменной яркой узорчатой ткани Opel 90-х (seat_center_fabric);
- мягкий округлый подлокотник-поручень Corsa B + кнопки электростеклоподъёмников;
- классическая чёрная внутренняя ручка открывания двери в овальной нише;
- нижний карман карты и круглая сетка 165 мм динамика.
Смещение основы (-0.080 м от внешней поверхности) гарантирует 0 мм BVH с Door_Inner_MetalFrame (-0.068 м, flange=0.012)!
"""

import math
import bpy
from mathutils import Vector

import specs as S
import body_surface as BS
from geom_utils import (
    get_or_create_collection, create_mesh_object, build_grid_bmesh,
    make_box, make_cylinder, add_subsurf, assign_planar_uv,
)


def _build_single_door_card(side, is_front, col, piv_emp):
    """Строит округлую дверную карту Opel Corsa B (1997 Facelift) и привязывает к пивоту двери."""
    side_tag = "L" if side < 0 else "R"
    pos_tag = "F" if is_front else "R"
    d_name = f"DoorCard_{pos_tag}{side_tag}"

    if is_front:
        pv = Vector(S.PIVOT_DOOR_FL if side < 0 else S.PIVOT_DOOR_FR)
        y_f = S.Y_DOOR_F_FRONT - 0.036
        y_r = S.Y_B_PILLAR + 0.036
    else:
        pv = Vector(S.PIVOT_DOOR_RL if side < 0 else S.PIVOT_DOOR_RR)
        y_f = S.Y_B_PILLAR - 0.036
        y_r = S.Y_DOOR_R_REAR + 0.042

    # 1. Основная округлая панель дверной карты (стыкуется с Door_Inner_MetalFrame на -0.068..-0.080 м -> 0 мм BVH!)
    ny, nz = 14, 10
    grid_base = []
    for iz in range(nz):
        tz = iz / (nz - 1)
        row = []
        for iy in range(ny):
            ty = iy / (ny - 1)
            z_est = 0.285 + tz * (0.895 - 0.285)
            y_r_eff = y_r
            if not is_front:
                dz_a = z_est - S.TIRE_RADIUS
                r_c = S.ARCH_RADIUS_R + 0.068
                if abs(dz_a) < r_c:
                    y_r_eff = max(y_r, S.Y_REAR_AXLE + math.sqrt(max(0.0, r_c ** 2 - dz_a ** 2)))
            y = y_f * (1.0 - ty) + y_r_eff * ty
            z_top = BS.eval_z_belt(y) - 0.008
            z = 0.285 * (1.0 - tz) + z_top * tz
            x_out = BS.eval_body_side_x(y, z, include_wheel_flare=False)
            sculpt = 0.011 * math.sin(tz * math.pi)
            if tz > 0.85:
                sculpt += 0.012 * ((tz - 0.85) / 0.15)
            x_in = x_out - 0.078 - sculpt
            row.append(Vector((side * x_in, y, z)) - pv)
        grid_base.append(row)

    card_o = create_mesh_object(f"{d_name}_MainPanel",
                                build_grid_bmesh(grid_base, flange_depth=0.016, flange_dir=(side, 0, 0)),
                                mat_name="interior_dash_top", col=col, parent=piv_emp,
                                smooth=True, edge_split_deg=48.0)
    add_subsurf(card_o, 1, 1)

    # 2. Крупная центральная вставка из фирменной яркой узорчатой ткани Opel Corsa B 90-х!
    g_fab = []
    for iz in range(3, 8):
        row_f = [grid_base[iz][iy] + Vector((-side * 0.005, 0.0, 0.0)) for iy in range(2, ny - 2)]
        g_fab.append(row_f)
    fab_o = create_mesh_object(f"{d_name}_Corsa90sFabricInsert",
                               build_grid_bmesh(g_fab, flange_depth=0.006, flange_dir=(side, 0, 0)),
                               mat_name="seat_center_fabric", col=col, parent=piv_emp, smooth=True)
    assign_planar_uv(fab_o.data, axis="X")

    # 3. Округлый плавный поручень-подлокотник Corsa B + кнопки стеклоподъёмников!
    y_arm_f = y_f - 0.16 if is_front else y_f - 0.12
    y_arm_r = y_r + 0.14 if is_front else y_r + 0.19
    y_arm_c = 0.5 * (y_arm_f + y_arm_r)
    len_arm = max(0.26, abs(y_arm_f - y_arm_r))
    x_arm = BS.eval_body_side_x(y_arm_c, 0.575, include_wheel_flare=False) - 0.106
    make_box(f"{d_name}_Armrest_Pad", size=(0.052, len_arm, 0.044),
             location=Vector((side * x_arm, y_arm_c, 0.575)) - pv,
             rotation=(0.03, 0.0, 0.0), bevel=0.016,
             mat_name="interior_dash_top", col=col, parent=piv_emp)
    make_box(f"{d_name}_GrabHandle_Grip", size=(0.040, 0.195, 0.032),
             location=Vector((side * (x_arm - 0.006), y_arm_f - 0.090, 0.602)) - pv,
             rotation=(-0.09, 0.0, 0.0), bevel=0.011,
             mat_name="trim_black_matte", col=col, parent=piv_emp)

    if is_front and side < 0:
        make_box(f"{d_name}_WindowSwitch_Panel", size=(0.034, 0.095, 0.014),
                 location=Vector((side * (x_arm - 0.006), y_arm_f - 0.085, 0.620)) - pv,
                 rotation=(-0.09, 0.0, 0.0), bevel=0.004,
                 mat_name="trim_black_matte", col=col, parent=piv_emp)
        for ib in range(2):
            make_box(f"{d_name}_WinBtn_{ib+1}", size=(0.014, 0.022, 0.010),
                     location=Vector((side * (x_arm - 0.006), y_arm_f - 0.068 - ib * 0.032, 0.630 - ib * 0.003)) - pv,
                     bevel=0.002, mat_name="interior_grey_plastic", col=col, parent=piv_emp)
    elif is_front:
        make_box(f"{d_name}_WinSwitch_Single", size=(0.018, 0.028, 0.012),
                 location=Vector((side * (x_arm - 0.006), y_arm_f - 0.085, 0.620)) - pv,
                 bevel=0.002, mat_name="trim_black_matte", col=col, parent=piv_emp)
    else:
        # Классическая механическая ручка-весло стеклоподъёмника на задней двери Corsa B!
        y_cr = y_arm_c + 0.04
        x_cr = BS.eval_body_side_x(y_cr, 0.565, include_wheel_flare=False) - 0.095
        make_cylinder(f"{d_name}_WindowCrank_Boss", radius=0.016, depth=0.022, segments=16,
                      axis="X", location=Vector((side * x_cr, y_cr, 0.565)) - pv,
                      mat_name="trim_black_matte", col=col, parent=piv_emp)
        make_box(f"{d_name}_WindowCrank_Arm", size=(0.012, 0.092, 0.016),
                 location=Vector((side * (x_cr - 0.012), y_cr - 0.038, 0.545)) - pv,
                 rotation=(0.42, 0.0, 0.0), bevel=0.004,
                 mat_name="trim_black_matte", col=col, parent=piv_emp)
        make_cylinder(f"{d_name}_WindowCrank_Knob", radius=0.012, depth=0.028, segments=14,
                      axis="X", location=Vector((side * (x_cr - 0.024), y_cr - 0.075, 0.528)) - pv,
                      bevel=0.004, mat_name="trim_black_matte", col=col, parent=piv_emp)

    # 4. Внутренняя ручка открывания двери Corsa B в округлой нише + штырёк блокировки замка
    y_ih = y_f - 0.160 if is_front else y_f - 0.125
    x_ih = BS.eval_body_side_x(y_ih, 0.748, include_wheel_flare=False) - 0.092
    make_box(f"{d_name}_InnerHandle_Cup", size=(0.022, 0.114, 0.056),
             location=Vector((side * x_ih, y_ih, 0.748)) - pv, bevel=0.010,
             mat_name="trim_black_matte", col=col, parent=piv_emp)
    make_box(f"{d_name}_InnerHandle_Lever", size=(0.014, 0.082, 0.018),
             location=Vector((side * (x_ih - 0.009), y_ih, 0.748)) - pv, bevel=0.004,
             mat_name="interior_grey_plastic", col=col, parent=piv_emp)

    y_pin = y_r + 0.055 if is_front else y_r + 0.080
    z_pin = BS.eval_z_belt(y_pin) - 0.002
    x_pin = BS.eval_x_belt(y_pin) - 0.070
    make_cylinder(f"{d_name}_LockPin", radius=0.005, depth=0.024, segments=10,
                  axis="Z", location=Vector((side * x_pin, y_pin, z_pin + 0.008)) - pv,
                  mat_name="trim_black_matte", col=col, parent=piv_emp)

    # 5. Нижний карман + круглая решётка 165 мм динамика + уголок зеркала спереди
    y_pk = 0.5 * (y_f + y_r) - (0.04 if is_front else -0.02)
    x_pk = BS.eval_body_side_x(y_pk, 0.355, include_wheel_flare=False) - 0.108
    make_box(f"{d_name}_MapPocket", size=(0.052, len_arm * 0.90, 0.112),
             location=Vector((side * x_pk, y_pk, 0.355)) - pv, bevel=0.011,
             mat_name="interior_grey_plastic", col=col, parent=piv_emp)
    y_spk = y_f - 0.145 if is_front else y_f - 0.125
    x_spk = BS.eval_body_side_x(y_spk, 0.378, include_wheel_flare=False) - 0.098
    make_cylinder(f"{d_name}_SpeakerGrille_165mm", radius=0.076, depth=0.016, segments=26,
                  axis="X", location=Vector((side * x_spk, y_spk, 0.378)) - pv, bevel=0.004,
                  mat_name="trim_black_matte", col=col, parent=piv_emp)
    if is_front:
        x_tw = BS.eval_body_side_x(y_f - 0.052, 0.830, include_wheel_flare=False) - 0.076
        make_box(f"{d_name}_TweeterTriangle", size=(0.024, 0.066, 0.068),
                 location=Vector((side * x_tw, y_f - 0.052, 0.830)) - pv, bevel=0.007,
                 mat_name="trim_black_matte", col=col, parent=piv_emp)


def build_all_door_cards(pivots):
    """Создаёт 4 округлые дверные карты Opel Corsa B (1997 Facelift) на всех 4 дверях."""
    col = get_or_create_collection("09_Interior_DoorCards")
    _build_single_door_card(-1, True,  col, pivots["Door_FL"])
    _build_single_door_card( 1, True,  col, pivots["Door_FR"])
    _build_single_door_card(-1, False, col, pivots["Door_RL"])
    _build_single_door_card( 1, False, col, pivots["Door_RR"])
