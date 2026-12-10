# -*- coding: utf-8 -*-
"""
Фигурные рельефные дверные карты Opel Vectra B (1999 Facelift) для всех 4 дверей:
- мягкий тёмно-антрацитовый верхний валик + штырёк блокировки замка + красный диод сигнализации;
- велюрово-жаккардовая тканевая центральная вставка Vectra B (seat_center_fabric);
- фирменный наклонный скульптурный поручень-подлокотник с титановой накладкой (vectra_trim_titan),
  джойстиком электрозеркал и блоком комфорта на водительской двери;
- хромированная внутренняя ручка открывания двери, 165 мм динамик с сеткой, передний твитер,
  нижний карман и красный габаритный плафон выхода!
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
    """Строит фигурную дверную карту Opel Vectra B и привязывает её к пивоту двери."""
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

    ny, nz = 14, 10
    grid_base = []
    for iz in range(nz):
        tz = iz / (nz - 1)
        row = []
        for iy in range(ny):
            ty = iy / (ny - 1)
            z_est = 0.285 + tz * (0.880 - 0.285)
            y_r_eff = y_r
            if not is_front:
                dz_a = z_est - S.TIRE_RADIUS
                r_c = S.ARCH_RADIUS_R + 0.048
                if abs(dz_a) < r_c:
                    y_r_eff = max(y_r, S.Y_REAR_AXLE + math.sqrt(max(0.0, r_c ** 2 - dz_a ** 2)))
            y = y_f * (1.0 - ty) + y_r_eff * ty
            z_top = BS.eval_z_belt(y) - 0.008
            z = 0.285 * (1.0 - tz) + z_top * tz
            x_out = BS.eval_body_side_x(y, z, include_wheel_flare=False)
            # Фигурный рельеф Vectra B: выраженный волнообразный валик сверху и мягкий выступ подлокотника
            sculpt = 0.014 * math.sin(tz * math.pi)
            if tz > 0.82:
                sculpt += 0.015 * ((tz - 0.82) / 0.18)
            x_in = x_out - 0.080 - sculpt
            row.append(Vector((side * x_in, y, z)) - pv)
        grid_base.append(row)

    card_o = create_mesh_object(f"{d_name}_MainPanel",
                                build_grid_bmesh(grid_base, flange_depth=0.014, flange_dir=(side, 0, 0)),
                                mat_name="interior_dash_top", col=col, parent=piv_emp,
                                smooth=True, edge_split_deg=48.0)
    add_subsurf(card_o, 1, 1)

    # Фигурная тканевая центральная вставка Vectra B
    g_fab = [[grid_base[iz][iy] + Vector((-side * 0.005, 0.0, 0.0)) for iy in range(2, ny - 2)] for iz in range(3, 8)]
    fab_o = create_mesh_object(f"{d_name}_FabricInsert",
                               build_grid_bmesh(g_fab, flange_depth=0.006, flange_dir=(side, 0, 0)),
                               mat_name="seat_center_fabric", col=col, parent=piv_emp, smooth=True)
    assign_planar_uv(fab_o.data, axis="X")

    # Плавный подлокотник + наклонный поручень с титаново-графитовой вставкой Vectra B Facelift
    y_arm_f = y_f - 0.165 if is_front else y_f - 0.125
    y_arm_r = y_r + 0.135 if is_front else y_r + 0.205
    y_arm_c = 0.5 * (y_arm_f + y_arm_r)
    len_arm = max(0.28, abs(y_arm_f - y_arm_r))
    x_arm = BS.eval_body_side_x(y_arm_c, 0.568, include_wheel_flare=False) - 0.110
    make_box(f"{d_name}_Armrest_Pad", size=(0.056, len_arm, 0.044),
             location=Vector((side * x_arm, y_arm_c, 0.568)) - pv,
             rotation=(0.04, 0.0, 0.0), bevel=0.016,
             mat_name="black_leather", col=col, parent=piv_emp)
    make_box(f"{d_name}_GrabHandle_VectraTrim", size=(0.044, 0.220, 0.032),
             location=Vector((side * (x_arm - 0.006), y_arm_f - 0.095, 0.598)) - pv,
             rotation=(-0.12, 0.0, 0.0), bevel=0.011,
             mat_name="vectra_trim_titan", col=col, parent=piv_emp)

    # Джойстик регулировки электрозеркал Vectra B (на водительской двери!) + кнопка ЦЗ
    if is_front and side < 0:
        make_box(f"{d_name}_MirrorControl_Panel", size=(0.034, 0.112, 0.014),
                 location=Vector((side * (x_arm - 0.006), y_arm_f - 0.065, 0.618)) - pv,
                 rotation=(-0.12, 0.0, 0.0), bevel=0.004,
                 mat_name="trim_black_matte", col=col, parent=piv_emp)
        make_cylinder(f"{d_name}_MirrorJoystick", radius=0.012, depth=0.022, segments=14,
                      axis="Z", location=Vector((side * (x_arm - 0.006), y_arm_f - 0.032, 0.632)) - pv,
                      bevel=0.003, mat_name="trim_black_matte", col=col, parent=piv_emp)
        for ib in range(2):
            make_box(f"{d_name}_MirrorSideBtn_{ib+1}", size=(0.014, 0.018, 0.010),
                     location=Vector((side * (x_arm - 0.006), y_arm_f - 0.072 - ib * 0.024, 0.625 - ib * 0.003)) - pv,
                     bevel=0.002, mat_name="interior_grey_plastic", col=col, parent=piv_emp)
    else:
        make_box(f"{d_name}_WinSwitch_Single", size=(0.018, 0.030, 0.012),
                 location=Vector((side * (x_arm - 0.006), y_arm_f - 0.095, 0.616)) - pv,
                 bevel=0.002, mat_name="trim_black_matte", col=col, parent=piv_emp)

    # Хромированная внутренняя ручка открывания двери Vectra B 1999 Facelift
    y_ih = y_f - 0.160 if is_front else y_f - 0.130
    x_ih = BS.eval_body_side_x(y_ih, 0.736, include_wheel_flare=False) - 0.094
    make_box(f"{d_name}_InnerHandle_Cup", size=(0.022, 0.118, 0.054),
             location=Vector((side * x_ih, y_ih, 0.736)) - pv, bevel=0.008,
             mat_name="trim_black_matte", col=col, parent=piv_emp)
    make_box(f"{d_name}_InnerHandle_ChromeLever", size=(0.014, 0.088, 0.018),
             location=Vector((side * (x_ih - 0.010), y_ih, 0.736)) - pv, bevel=0.004,
             mat_name="chrome", col=col, parent=piv_emp)

    # Штырёк блокировки замка + диод сигнализации
    y_pin = y_r + 0.055 if is_front else y_r + 0.085
    z_pin = BS.eval_z_belt(y_pin) - 0.002
    x_pin = BS.eval_x_belt(y_pin) - 0.070
    make_cylinder(f"{d_name}_LockPin", radius=0.005, depth=0.024, segments=10,
                  axis="Z", location=Vector((side * x_pin, y_pin, z_pin + 0.008)) - pv,
                  mat_name="trim_black_matte", col=col, parent=piv_emp)
    if is_front and side < 0:
        make_cylinder(f"{d_name}_AlarmLED", radius=0.0035, depth=0.006, segments=10,
                      axis="Z", location=Vector((side * x_pin, y_pin + 0.022, z_pin + 0.002)) - pv,
                      mat_name="door_warning_red", col=col, parent=piv_emp)

    # Нижний карман + 165 мм динамик с сеткой + твитер + красный плафон выхода
    y_pk = 0.5 * (y_f + y_r) - (0.04 if is_front else -0.02)
    x_pk = BS.eval_body_side_x(y_pk, 0.350, include_wheel_flare=False) - 0.112
    make_box(f"{d_name}_MapPocket", size=(0.054, len_arm * 0.92, 0.112),
             location=Vector((side * x_pk, y_pk, 0.350)) - pv, bevel=0.010,
             mat_name="interior_grey_plastic", col=col, parent=piv_emp)
    y_spk = y_f - 0.150 if is_front else y_f - 0.130
    x_spk = BS.eval_body_side_x(y_spk, 0.374, include_wheel_flare=False) - 0.100
    make_cylinder(f"{d_name}_SpeakerGrille_165mm", radius=0.076, depth=0.016, segments=26,
                  axis="X", location=Vector((side * x_spk, y_spk, 0.374)) - pv, bevel=0.004,
                  mat_name="trim_black_matte", col=col, parent=piv_emp)
    if is_front:
        x_tw = BS.eval_body_side_x(y_f - 0.055, 0.838, include_wheel_flare=False) - 0.080
        make_box(f"{d_name}_TweeterTriangle", size=(0.024, 0.074, 0.072),
                 location=Vector((side * x_tw, y_f - 0.055, 0.838)) - pv, bevel=0.006,
                 mat_name="trim_black_matte", col=col, parent=piv_emp)
    y_wl = (y_r + 0.085) if is_front else -0.695
    x_wl = BS.eval_body_side_x(y_wl, 0.335, include_wheel_flare=False) - 0.086
    make_box(f"{d_name}_WarningLight_Red", size=(0.016, 0.064, 0.022),
             location=Vector((side * x_wl, y_wl, 0.335)) - pv, bevel=0.003,
             mat_name="door_warning_red", col=col, parent=piv_emp)


def build_all_door_cards(pivots):
    """Создаёт 4 фигурные дверные карты Opel Vectra B на всех 4 открываемых дверях."""
    col = get_or_create_collection("09_Interior_DoorCards")
    _build_single_door_card(-1, True,  col, pivots["Door_FL"])
    _build_single_door_card( 1, True,  col, pivots["Door_FR"])
    _build_single_door_card(-1, False, col, pivots["Door_RL"])
    _build_single_door_card( 1, False, col, pivots["Door_RR"])
