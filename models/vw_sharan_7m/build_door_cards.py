# -*- coding: utf-8 -*-
"""
Рельефные скульптурные дверные карты VW Sharan I (7M, 1995–1999) для всех 4 высоких дверей MPV:
- мягкий верхний валик Anthracite + штырёк блокировки замка (+ красный светодиод на водительской!);
- тканевая центральная вставка MPV (seat_center_fabric);
- удобный поручень-подлокотник с блоком 4 ЭСП и джойстиком зеркал на водительской двери;
- хромированная внутренняя ручка открывания двери в нише;
- объёмный нижний карман MPV, сетка 165 мм динамика, твитер и красный плафон выхода.
Точное смещение внутрь (-0.084 м от внешней поверхности) гарантирует 0 оверлапов с каркасом двери!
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
    """Строит высокодетализированную дверную карту VW Sharan I (7M) и привязывает к пивоту двери."""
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

    # 1. Основная скульптурная основа высокой дверной карты MPV (Z = 0.310..z_belt - 0.008)
    ny, nz = 14, 10
    grid_base = []
    for iz in range(nz):
        tz = iz / (nz - 1)
        row = []
        for iy in range(ny):
            ty = iy / (ny - 1)
            z_est = 0.310 + tz * (1.045 - 0.310)
            y_r_eff = y_r
            if not is_front:
                dz_a = z_est - S.TIRE_RADIUS
                r_c = S.ARCH_RADIUS_R + 0.050
                if abs(dz_a) < r_c:
                    y_r_eff = max(y_r, S.Y_REAR_AXLE + math.sqrt(max(0.0, r_c ** 2 - dz_a ** 2)))
            y = y_f * (1.0 - ty) + y_r_eff * ty
            z_top = BS.eval_z_belt(y) - 0.008
            z = 0.310 * (1.0 - tz) + z_top * tz
            x_out = BS.eval_body_side_x(y, z, include_wheel_flare=False)
            sculpt = 0.012 * math.sin(tz * math.pi)
            if tz > 0.85:
                sculpt += 0.014 * ((tz - 0.85) / 0.15)
            x_in = x_out - 0.084 - sculpt
            row.append(Vector((side * x_in, y, z)) - pv)
        grid_base.append(row)

    card_o = create_mesh_object(f"{d_name}_MainPanel",
                                build_grid_bmesh(grid_base, flange_depth=0.014, flange_dir=(side, 0, 0)),
                                mat_name="interior_dash_top", col=col, parent=piv_emp,
                                smooth=True, edge_split_deg=48.0)
    add_subsurf(card_o, 1, 1)

    # 2. Тканевая центральная вставка Sharan 7M
    g_fab = []
    for iz in range(3, 8):
        row_f = [grid_base[iz][iy] + Vector((-side * 0.005, 0.0, 0.0)) for iy in range(2, ny - 2)]
        g_fab.append(row_f)
    fab_o = create_mesh_object(f"{d_name}_FabricInsert",
                               build_grid_bmesh(g_fab, flange_depth=0.006, flange_dir=(side, 0, 0)),
                               mat_name="seat_center_fabric", col=col, parent=piv_emp, smooth=True)
    assign_planar_uv(fab_o.data, axis="X")

    # 3. Высокий эргономичный поручень-подлокотник двери MPV
    y_arm_f = y_f - 0.17 if is_front else y_f - 0.14
    y_arm_r = y_r + 0.14 if is_front else y_r + 0.18
    y_arm_c = 0.5 * (y_arm_f + y_arm_r)
    len_arm = max(0.32, abs(y_arm_f - y_arm_r))
    x_arm = BS.eval_body_side_x(y_arm_c, 0.68, include_wheel_flare=False) - 0.114
    make_box(f"{d_name}_Armrest_Pad", size=(0.056, len_arm, 0.048),
             location=Vector((side * x_arm, y_arm_c, 0.678)) - pv,
             rotation=(0.04, 0.0, 0.0), bevel=0.016,
             mat_name="black_leather", col=col, parent=piv_emp)
    make_box(f"{d_name}_GrabHandle_Trim", size=(0.044, 0.220, 0.034),
             location=Vector((side * (x_arm - 0.006), y_arm_f - 0.095, 0.708)) - pv,
             rotation=(-0.10, 0.0, 0.0), bevel=0.010,
             mat_name="interior_grey_plastic", col=col, parent=piv_emp)

    # Блок 4 стеклоподъёмников + джойстик зеркал на водительской (FL) / 1 кнопка ЭСП на остальных!
    if is_front and side < 0:
        make_box(f"{d_name}_WindowSwitch_Panel", size=(0.036, 0.150, 0.014),
                 location=Vector((side * (x_arm - 0.006), y_arm_f - 0.095, 0.726)) - pv,
                 rotation=(-0.10, 0.0, 0.0), bevel=0.004,
                 mat_name="trim_black_matte", col=col, parent=piv_emp)
        for ib in range(4):
            make_box(f"{d_name}_WinBtn_{ib+1}", size=(0.014, 0.018, 0.010),
                     location=Vector((side * (x_arm - 0.006), y_arm_f - 0.055 - ib * 0.024, 0.736 - ib * 0.0025)) - pv,
                     bevel=0.002, mat_name="interior_grey_plastic", col=col, parent=piv_emp)
        make_cylinder(f"{d_name}_MirrorJoystick", radius=0.011, depth=0.022, segments=14,
                      axis="Z", location=Vector((side * (x_arm - 0.006), y_arm_f - 0.012, 0.740)) - pv,
                      bevel=0.003, mat_name="trim_black_matte", col=col, parent=piv_emp)
    else:
        make_box(f"{d_name}_WinSwitch_Single", size=(0.018, 0.030, 0.012),
                 location=Vector((side * (x_arm - 0.006), y_arm_f - 0.095, 0.726)) - pv,
                 bevel=0.002, mat_name="trim_black_matte", col=col, parent=piv_emp)

    # 4. Хромированная внутренняя ручка открывания двери + штырёк блокировки замка
    y_ih = y_f - 0.175 if is_front else y_f - 0.145
    x_ih = BS.eval_body_side_x(y_ih, 0.875, include_wheel_flare=False) - 0.098
    make_box(f"{d_name}_InnerHandle_Cup", size=(0.022, 0.120, 0.058),
             location=Vector((side * x_ih, y_ih, 0.875)) - pv, bevel=0.006,
             mat_name="trim_black_matte", col=col, parent=piv_emp)
    make_box(f"{d_name}_InnerHandle_ChromeLever", size=(0.014, 0.090, 0.018),
             location=Vector((side * (x_ih - 0.010), y_ih, 0.875)) - pv, bevel=0.004,
             mat_name="chrome", col=col, parent=piv_emp)

    y_pin = y_r + 0.055 if is_front else y_r + 0.085
    z_pin = BS.eval_z_belt(y_pin) - 0.002
    x_pin = BS.eval_x_belt(y_pin) - 0.074
    make_cylinder(f"{d_name}_LockPin", radius=0.005, depth=0.024, segments=10,
                  axis="Z", location=Vector((side * x_pin, y_pin, z_pin + 0.008)) - pv,
                  mat_name="trim_black_matte", col=col, parent=piv_emp)
    if is_front and side < 0:
        make_cylinder(f"{d_name}_AlarmLED", radius=0.0035, depth=0.006, segments=10,
                      axis="Z", location=Vector((side * x_pin, y_pin + 0.022, z_pin + 0.002)) - pv,
                      mat_name="door_warning_red", col=col, parent=piv_emp)

    # 5. Большой нижний карман MPV + динамик 165 мм + твитер + красный плафон выхода
    y_pk = 0.5 * (y_f + y_r) - (0.04 if is_front else -0.02)
    x_pk = BS.eval_body_side_x(y_pk, 0.395, include_wheel_flare=False) - 0.116
    make_box(f"{d_name}_MapPocket", size=(0.056, len_arm * 0.94, 0.125),
             location=Vector((side * x_pk, y_pk, 0.395)) - pv, bevel=0.010,
             mat_name="interior_grey_plastic", col=col, parent=piv_emp)
    y_spk = y_f - 0.155 if is_front else y_f - 0.135
    x_spk = BS.eval_body_side_x(y_spk, 0.430, include_wheel_flare=False) - 0.104
    make_cylinder(f"{d_name}_SpeakerGrille_165mm", radius=0.080, depth=0.016, segments=26,
                  axis="X", location=Vector((side * x_spk, y_spk, 0.430)) - pv, bevel=0.004,
                  mat_name="trim_black_matte", col=col, parent=piv_emp)
    if is_front:
        x_tw = BS.eval_body_side_x(y_f - 0.055, 0.990, include_wheel_flare=False) - 0.084
        make_box(f"{d_name}_TweeterTriangle", size=(0.024, 0.072, 0.078),
                 location=Vector((side * x_tw, y_f - 0.055, 0.990)) - pv, bevel=0.006,
                 mat_name="trim_black_matte", col=col, parent=piv_emp)
    y_wl = (y_r + 0.085) if is_front else (y_r + 0.140)
    x_wl = BS.eval_body_side_x(y_wl, 0.365, include_wheel_flare=False) - 0.090
    make_box(f"{d_name}_WarningLight_Red", size=(0.016, 0.064, 0.022),
             location=Vector((side * x_wl, y_wl, 0.365)) - pv, bevel=0.003,
             mat_name="door_warning_red", col=col, parent=piv_emp)


def build_all_door_cards(pivots):
    """Создаёт 4 рельефные дверные карты VW Sharan I (7M) на всех 4 открываемых дверях."""
    col = get_or_create_collection("09_Interior_DoorCards")
    _build_single_door_card(-1, True,  col, pivots["Door_FL"])
    _build_single_door_card( 1, True,  col, pivots["Door_FR"])
    _build_single_door_card(-1, False, col, pivots["Door_RL"])
    _build_single_door_card( 1, False, col, pivots["Door_RR"])
