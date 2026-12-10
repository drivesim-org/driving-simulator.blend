# -*- coding: utf-8 -*-
"""
Рельефные скульптурные дверные карты Opel Zafira A (1999 Original Shape) для всех 4 дверей:
- верхний антрацитовый валик + штырёк блокировки замка;
- тканевая центральная вставка Opel (seat_center_fabric);
- эргономичный поручень-подлокотник с блоком 4 ЭСП и джойстиком зеркал на водительской (FL);
- хромированная внутренняя ручка открывания двери в нише;
- объёмный нижний карман, сетка 165 мм динамика, твитер на передней двери и красный катафот.
Плотное прилегание (-0.082 м + flange_depth=0.018 к Door_Inner_MetalFrame на -0.068 м) -> 0 mm BVH!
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
    """Строит детализированную дверную карту Opel Zafira A и привязывает к пивоту двери."""
    side_tag = "L" if side < 0 else "R"
    pos_tag = "F" if is_front else "R"
    d_name = f"DoorCard_{pos_tag}{side_tag}"

    if is_front:
        pv = Vector(S.PIVOT_DOOR_FL if side < 0 else S.PIVOT_DOOR_FR)
        y_f = S.Y_DOOR_F_FRONT - 0.034
        y_r = S.Y_B_PILLAR + 0.034
    else:
        pv = Vector(S.PIVOT_DOOR_RL if side < 0 else S.PIVOT_DOOR_RR)
        y_f = S.Y_B_PILLAR - 0.034
        y_r = S.Y_DOOR_R_REAR + 0.042

    # 1. Основная скульптурная основа дверной карты Zafira A (Z = 0.305..z_belt - 0.008)
    ny, nz = 14, 10
    grid_base = []
    for iz in range(nz):
        tz = iz / (nz - 1)
        row = []
        for iy in range(ny):
            ty = iy / (ny - 1)
            z_est = 0.305 + tz * (1.015 - 0.305)
            y_r_eff = y_r
            if not is_front:
                dz_a = z_est - S.TIRE_RADIUS
                r_c = S.ARCH_RADIUS_R + 0.046
                if abs(dz_a) < r_c:
                    y_r_eff = max(y_r, S.Y_REAR_AXLE + math.sqrt(max(0.0, r_c ** 2 - dz_a ** 2)))
            y = y_f * (1.0 - ty) + y_r_eff * ty
            z_top = BS.eval_z_belt(y) - 0.008
            z = 0.305 * (1.0 - tz) + z_top * tz
            x_out = BS.eval_body_side_x(y, z, include_wheel_flare=False)
            sculpt = 0.011 * math.sin(tz * math.pi)
            if tz > 0.85:
                sculpt += 0.013 * ((tz - 0.85) / 0.15)
            x_in = x_out - 0.082 - sculpt
            row.append(Vector((side * x_in, y, z)) - pv)
        grid_base.append(row)

    card_o = create_mesh_object(f"{d_name}_MainPanel",
                                build_grid_bmesh(grid_base, flange_depth=0.018, flange_dir=(side, 0, 0)),
                                mat_name="interior_dash_top", col=col, parent=piv_emp,
                                smooth=True, edge_split_deg=48.0)
    add_subsurf(card_o, 1, 1)

    # 2. Тканевая центральная вставка Opel
    g_fab = []
    for iz in range(3, 8):
        row_f = [grid_base[iz][iy] + Vector((-side * 0.005, 0.0, 0.0)) for iy in range(2, ny - 2)]
        g_fab.append(row_f)
    fab_o = create_mesh_object(f"{d_name}_FabricInsert",
                               build_grid_bmesh(g_fab, flange_depth=0.006, flange_dir=(side, 0, 0)),
                               mat_name="seat_center_fabric", col=col, parent=piv_emp, smooth=True)
    assign_planar_uv(fab_o.data, axis="X")

    # 3. Поручень-подлокотник двери Opel Zafira A
    y_arm_f = y_f - 0.16 if is_front else y_f - 0.13
    y_arm_r = y_r + 0.13 if is_front else y_r + 0.17
    y_arm_c = 0.5 * (y_arm_f + y_arm_r)
    len_arm = max(0.30, abs(y_arm_f - y_arm_r))
    x_arm = BS.eval_body_side_x(y_arm_c, 0.66, include_wheel_flare=False) - 0.110
    make_box(f"{d_name}_Armrest_Pad", size=(0.054, len_arm, 0.046),
             location=Vector((side * x_arm, y_arm_c, 0.660)) - pv,
             rotation=(0.04, 0.0, 0.0), bevel=0.015,
             mat_name="black_leather", col=col, parent=piv_emp)
    make_box(f"{d_name}_GrabHandle_Trim", size=(0.042, 0.210, 0.032),
             location=Vector((side * (x_arm - 0.006), y_arm_f - 0.090, 0.690)) - pv,
             rotation=(-0.10, 0.0, 0.0), bevel=0.010,
             mat_name="interior_grey_plastic", col=col, parent=piv_emp)

    # Блок 4 стеклоподъёмников + регулятор зеркал на водительской (FL) / 1 кнопка на остальных
    if is_front and side < 0:
        make_box(f"{d_name}_WindowSwitch_Panel", size=(0.036, 0.145, 0.014),
                 location=Vector((side * (x_arm - 0.006), y_arm_f - 0.090, 0.708)) - pv,
                 rotation=(-0.10, 0.0, 0.0), bevel=0.004,
                 mat_name="trim_black_matte", col=col, parent=piv_emp)
        for ib in range(4):
            make_box(f"{d_name}_WinBtn_{ib+1}", size=(0.014, 0.018, 0.010),
                     location=Vector((side * (x_arm - 0.006), y_arm_f - 0.052 - ib * 0.023, 0.718 - ib * 0.0024)) - pv,
                     bevel=0.002, mat_name="interior_grey_plastic", col=col, parent=piv_emp)
        make_cylinder(f"{d_name}_MirrorJoystick", radius=0.010, depth=0.020, segments=14,
                      axis="Z", location=Vector((side * (x_arm - 0.006), y_arm_f - 0.012, 0.722)) - pv,
                      bevel=0.003, mat_name="trim_black_matte", col=col, parent=piv_emp)
    else:
        make_box(f"{d_name}_WinSwitch_Single", size=(0.018, 0.028, 0.012),
                 location=Vector((side * (x_arm - 0.006), y_arm_f - 0.090, 0.708)) - pv,
                 bevel=0.002, mat_name="trim_black_matte", col=col, parent=piv_emp)

    # 4. Хромированная внутренняя ручка открывания двери + штырёк блокировки замка
    y_ih = y_f - 0.165 if is_front else y_f - 0.140
    x_ih = BS.eval_body_side_x(y_ih, 0.840, include_wheel_flare=False) - 0.096
    make_box(f"{d_name}_InnerHandle_Cup", size=(0.022, 0.115, 0.055),
             location=Vector((side * x_ih, y_ih, 0.840)) - pv, bevel=0.006,
             mat_name="trim_black_matte", col=col, parent=piv_emp)
    make_box(f"{d_name}_InnerHandle_ChromeLever", size=(0.014, 0.086, 0.018),
             location=Vector((side * (x_ih - 0.010), y_ih, 0.840)) - pv, bevel=0.004,
             mat_name="chrome", col=col, parent=piv_emp)

    y_pin = y_r + 0.055 if is_front else y_r + 0.085
    z_pin = BS.eval_z_belt(y_pin) - 0.002
    x_pin = BS.eval_x_belt(y_pin) - 0.074
    make_cylinder(f"{d_name}_LockPin", radius=0.005, depth=0.024, segments=10,
                  axis="Z", location=Vector((side * x_pin, y_pin, z_pin + 0.008)) - pv,
                  mat_name="trim_black_matte", col=col, parent=piv_emp)

    # 5. Нижний карман двери + динамик 165 мм + твитер на передней двери + красный плафон выхода
    y_pk = 0.5 * (y_f + y_r) - (0.04 if is_front else -0.02)
    x_pk = BS.eval_body_side_x(y_pk, 0.388, include_wheel_flare=False) - 0.112
    make_box(f"{d_name}_MapPocket", size=(0.054, len_arm * 0.94, 0.120),
             location=Vector((side * x_pk, y_pk, 0.388)) - pv, bevel=0.010,
             mat_name="interior_grey_plastic", col=col, parent=piv_emp)
    y_spk = y_f - 0.148 if is_front else y_f - 0.130
    x_spk = BS.eval_body_side_x(y_spk, 0.422, include_wheel_flare=False) - 0.100
    make_cylinder(f"{d_name}_SpeakerGrille_165mm", radius=0.078, depth=0.016, segments=26,
                  axis="X", location=Vector((side * x_spk, y_spk, 0.422)) - pv, bevel=0.004,
                  mat_name="trim_black_matte", col=col, parent=piv_emp)
    if is_front:
        x_tw = BS.eval_body_side_x(y_f - 0.052, 0.948, include_wheel_flare=False) - 0.082
        make_box(f"{d_name}_TweeterTriangle", size=(0.024, 0.068, 0.074),
                 location=Vector((side * x_tw, y_f - 0.052, 0.948)) - pv, bevel=0.006,
                 mat_name="trim_black_matte", col=col, parent=piv_emp)
    y_wl = (y_r + 0.085) if is_front else (y_r + 0.135)
    x_wl = BS.eval_body_side_x(y_wl, 0.358, include_wheel_flare=False) - 0.088
    make_box(f"{d_name}_WarningLight_Red", size=(0.016, 0.060, 0.020),
             location=Vector((side * x_wl, y_wl, 0.358)) - pv, bevel=0.003,
             mat_name="door_warning_red", col=col, parent=piv_emp)


def build_all_door_cards(pivots):
    """Создаёт 4 рельефные дверные карты Opel Zafira A (1999) на всех 4 открываемых дверях."""
    col = get_or_create_collection("09_Interior_DoorCards")
    _build_single_door_card(-1, True,  col, pivots["Door_FL"])
    _build_single_door_card( 1, True,  col, pivots["Door_FR"])
    _build_single_door_card(-1, False, col, pivots["Door_RL"])
    _build_single_door_card( 1, False, col, pivots["Door_RR"])
