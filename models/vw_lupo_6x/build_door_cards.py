# -*- coding: utf-8 -*-
"""
Рельефные скульптурные дверные карты 3-дверного VW Lupo (6X, 1998) для 2 длинных передних дверей:
- мягкий верхний валик Anthracite + штырёк блокировки замка (+ красный светодиод на водительской);
- тканевая центральная вставка (seat_center_fabric);
- наклонный поручень-подлокотник с отделкой Net Optik, блоком 2 ЭСП (3-дверный кузов!) и джойстиком зеркал;
- хромированная внутренняя ручка открывания двери в нише;
- нижний карман для карты/бутылки, сетка 165 мм динамика, твитер у зеркала и красный плафон выхода.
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


def _build_single_front_door_card(side, col, piv_emp):
    """Строит высокодетализированную дверную карту длинной передней двери 3-дверного VW Lupo (6X)."""
    side_tag = "L" if side < 0 else "R"
    d_name = f"DoorCard_F{side_tag}"

    pv = Vector(S.PIVOT_DOOR_FL if side < 0 else S.PIVOT_DOOR_FR)
    y_f = S.Y_DOOR_F_FRONT - 0.036
    y_r = S.Y_B_PILLAR + 0.036

    # 1. Основная скульптурная основа дверной карты (повторяет изгиб длинной двери, строго внутри на 82 мм!)
    ny, nz = 16, 10
    grid_base = []
    for iz in range(nz):
        tz = iz / (nz - 1)
        row = []
        for iy in range(ny):
            ty = iy / (ny - 1)
            y = y_f * (1.0 - ty) + y_r * ty
            z_top = BS.eval_z_belt(y) - 0.008
            z = 0.288 * (1.0 - tz) + z_top * tz
            x_out = BS.eval_body_side_x(y, z, include_wheel_flare=False)
            sculpt = 0.012 * math.sin(tz * math.pi)
            if tz > 0.85:
                sculpt += 0.014 * ((tz - 0.85) / 0.15)
            x_in = x_out - 0.082 - sculpt
            row.append(Vector((side * x_in, y, z)) - pv)
        grid_base.append(row)

    card_o = create_mesh_object(f"{d_name}_MainPanel",
                                build_grid_bmesh(grid_base, flange_depth=0.014, flange_dir=(side, 0, 0)),
                                mat_name="interior_dash_top", col=col, parent=piv_emp,
                                smooth=True, edge_split_deg=48.0)
    add_subsurf(card_o, 1, 1)

    # 2. Мягкая тканевая центральная вставка Lupo (seat_center_fabric)
    g_fab = []
    for iz in range(3, 8):
        row_f = [grid_base[iz][iy] + Vector((-side * 0.005, 0.0, 0.0)) for iy in range(2, ny - 2)]
        g_fab.append(row_f)
    fab_o = create_mesh_object(f"{d_name}_FabricInsert",
                               build_grid_bmesh(g_fab, flange_depth=0.006, flange_dir=(side, 0, 0)),
                               mat_name="seat_center_fabric", col=col, parent=piv_emp, smooth=True)
    assign_planar_uv(fab_o.data, axis="X")

    # 3. Поручень-подлокотник с отделкой Net Optik + блок 2 ЭСП (3-дверный Lupo!)
    y_arm_f = y_f - 0.18
    y_arm_r = y_r + 0.18
    y_arm_c = 0.5 * (y_arm_f + y_arm_r)
    len_arm = max(0.32, abs(y_arm_f - y_arm_r))
    x_arm = BS.eval_body_side_x(y_arm_c, 0.59, include_wheel_flare=False) - 0.112
    make_box(f"{d_name}_Armrest_Pad", size=(0.054, len_arm, 0.044),
             location=Vector((side * x_arm, y_arm_c, 0.588)) - pv,
             rotation=(0.04, 0.0, 0.0), bevel=0.015,
             mat_name="black_leather", col=col, parent=piv_emp)
    make_box(f"{d_name}_GrabHandle_NetOptik", size=(0.042, 0.215, 0.032),
             location=Vector((side * (x_arm - 0.006), y_arm_f - 0.095, 0.616)) - pv,
             rotation=(-0.10, 0.0, 0.0), bevel=0.010,
             mat_name="net_optik_trim", col=col, parent=piv_emp)

    if side < 0:
        make_box(f"{d_name}_WindowSwitch_Panel", size=(0.036, 0.108, 0.014),
                 location=Vector((side * (x_arm - 0.006), y_arm_f - 0.095, 0.634)) - pv,
                 rotation=(-0.10, 0.0, 0.0), bevel=0.004,
                 mat_name="trim_black_matte", col=col, parent=piv_emp)
        for ib in range(2):
            make_box(f"{d_name}_WinBtn_{ib+1}", size=(0.014, 0.020, 0.010),
                     location=Vector((side * (x_arm - 0.006), y_arm_f - 0.072 - ib * 0.028, 0.644 - ib * 0.0028)) - pv,
                     bevel=0.002, mat_name="interior_grey_plastic", col=col, parent=piv_emp)
        make_cylinder(f"{d_name}_MirrorJoystick", radius=0.011, depth=0.022, segments=14,
                      axis="Z", location=Vector((side * (x_arm - 0.006), y_arm_f - 0.022, 0.648)) - pv,
                      bevel=0.003, mat_name="trim_black_matte", col=col, parent=piv_emp)
    else:
        make_box(f"{d_name}_WinSwitch_Single", size=(0.018, 0.030, 0.012),
                 location=Vector((side * (x_arm - 0.006), y_arm_f - 0.095, 0.634)) - pv,
                 bevel=0.002, mat_name="trim_black_matte", col=col, parent=piv_emp)

    # 4. Хромированная внутренняя ручка открывания двери + штырёк блокировки замка
    y_ih = y_f - 0.175
    x_ih = BS.eval_body_side_x(y_ih, 0.768, include_wheel_flare=False) - 0.096
    make_box(f"{d_name}_InnerHandle_Cup", size=(0.022, 0.118, 0.056),
             location=Vector((side * x_ih, y_ih, 0.768)) - pv, bevel=0.006,
             mat_name="trim_black_matte", col=col, parent=piv_emp)
    make_box(f"{d_name}_InnerHandle_ChromeLever", size=(0.014, 0.088, 0.018),
             location=Vector((side * (x_ih - 0.010), y_ih, 0.768)) - pv, bevel=0.004,
             mat_name="chrome", col=col, parent=piv_emp)

    y_pin = y_r + 0.055
    z_pin = BS.eval_z_belt(y_pin) - 0.002
    x_pin = BS.eval_x_belt(y_pin) - 0.072
    make_cylinder(f"{d_name}_LockPin", radius=0.005, depth=0.024, segments=10,
                  axis="Z", location=Vector((side * x_pin, y_pin, z_pin + 0.008)) - pv,
                  mat_name="trim_black_matte", col=col, parent=piv_emp)
    if side < 0:
        make_cylinder(f"{d_name}_AlarmLED", radius=0.0035, depth=0.006, segments=10,
                      axis="Z", location=Vector((side * x_pin, y_pin + 0.022, z_pin + 0.002)) - pv,
                      mat_name="door_warning_red", col=col, parent=piv_emp)

    # 5. Нижний карман + динамик 165 мм + твитер у стойки A + красный плафон выхода
    y_pk = 0.5 * (y_f + y_r) - 0.04
    x_pk = BS.eval_body_side_x(y_pk, 0.362, include_wheel_flare=False) - 0.114
    make_box(f"{d_name}_MapPocket", size=(0.054, len_arm * 0.90, 0.115),
             location=Vector((side * x_pk, y_pk, 0.362)) - pv, bevel=0.010,
             mat_name="interior_grey_plastic", col=col, parent=piv_emp)
    y_spk = y_f - 0.155
    x_spk = BS.eval_body_side_x(y_spk, 0.388, include_wheel_flare=False) - 0.102
    make_cylinder(f"{d_name}_SpeakerGrille_165mm", radius=0.078, depth=0.016, segments=26,
                  axis="X", location=Vector((side * x_spk, y_spk, 0.388)) - pv, bevel=0.004,
                  mat_name="trim_black_matte", col=col, parent=piv_emp)
    x_tw = BS.eval_body_side_x(y_f - 0.055, 0.855, include_wheel_flare=False) - 0.080
    make_box(f"{d_name}_TweeterTriangle", size=(0.024, 0.068, 0.070),
             location=Vector((side * x_tw, y_f - 0.055, 0.855)) - pv, bevel=0.006,
             mat_name="trim_black_matte", col=col, parent=piv_emp)
    y_wl = y_r + 0.085
    x_wl = BS.eval_body_side_x(y_wl, 0.340, include_wheel_flare=False) - 0.086
    make_box(f"{d_name}_WarningLight_Red", size=(0.022, 0.064, 0.022),
             location=Vector((side * x_wl, y_wl, 0.340)) - pv, bevel=0.003,
             mat_name="door_warning_red", col=col, parent=piv_emp)


def build_all_door_cards(pivots):
    """Создаёт 2 рельефные дверные карты на 2 длинных передних дверях 3-дверного VW Lupo (6X)."""
    col = get_or_create_collection("09_Interior_DoorCards")
    _build_single_front_door_card(-1, col, pivots["Door_FL"])
    _build_single_front_door_card( 1, col, pivots["Door_FR"])
