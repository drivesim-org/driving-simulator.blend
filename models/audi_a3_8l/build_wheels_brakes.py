# -*- coding: utf-8 -*-
"""
Колёса Audi A3 (8L, 1999) OEM 16" 5-спицевые литые диски «звезда» (5x100, 6.5J x 16 ET42, 1-в-1 с фото 01!),
шины 205/55 R16 с протектором, тормозные диски PQ34 (передние вентилируемые Ø280 мм / задние Ø232 мм),
суппорты FS-III и Lucas C38, 4 хромированных кольца Audi на центральных колпачках,
плюс 5-е полноразмерное запасное колесо в штампованной нише багажника хэтчбека (Y=-1.565 — 0 клиппинга с бампером!).
"""

import math
import bpy
from mathutils import Vector

import specs as S
from build_body import make_audi_4rings
from geom_utils import (
    get_or_create_collection, make_empty, create_mesh_object,
    build_grid_bmesh, make_box, make_cylinder, make_hollow_cylinder,
    make_tube_along_points, assign_planar_uv,
)


def _build_tire_mesh(name, col, parent):
    """Реалистичная шина 205/55 R16 с плавным профилем боковины и 4 кольцевыми водоотводными канавками."""
    r_rim = S.RIM_RADIUS - 0.002
    r_out = S.TIRE_RADIUS
    hw = S.TIRE_WIDTH * 0.5
    n_ang = 56
    prof = [
        (-hw * 0.86, r_rim),
        (-hw * 0.94, r_rim + 0.024),
        (-hw * 1.00, r_rim + 0.056),
        (-hw * 0.96, r_out - 0.022),
        (-hw * 0.84, r_out - 0.004),
        (-hw * 0.62, r_out),
        (-hw * 0.54, r_out - 0.005),
        (-hw * 0.48, r_out),
        (-hw * 0.20, r_out),
        (-hw * 0.14, r_out - 0.0055),
        (-hw * 0.08, r_out),
        ( hw * 0.08, r_out),
        ( hw * 0.14, r_out - 0.0055),
        ( hw * 0.20, r_out),
        ( hw * 0.48, r_out),
        ( hw * 0.54, r_out - 0.005),
        ( hw * 0.62, r_out),
        ( hw * 0.84, r_out - 0.004),
        ( hw * 0.96, r_out - 0.022),
        ( hw * 1.00, r_rim + 0.056),
        ( hw * 0.94, r_rim + 0.024),
        ( hw * 0.86, r_rim),
    ]
    grid = []
    for k in range(n_ang):
        a = 2.0 * math.pi * k / n_ang
        ca, sa = math.cos(a), math.sin(a)
        grid.append([Vector((px, pr * ca, pr * sa)) for (px, pr) in prof])
    return create_mesh_object(name, build_grid_bmesh(grid, closed_u=True, closed_v=True),
                              mat_name="tire_rubber", col=col, parent=parent,
                              smooth=True, edge_split_deg=45.0)


def _build_audi_5spoke_16_rim(prefix, side, col, parent):
    """
    Культовый 16" литой 5-спицевый диск Audi A3 (8L, 1999) «Ambition / 5-Arm Star» (1-в-1 с фото 01!):
    - гладкий серебристый литой обод с полированной внешней полкой;
    - 5 ШИРОКИХ ПЛОСКИХ ПРЯМЫХ СПИЦ ЗВЕЗДЫ с лёгким мягким расширением к ступице и чётким стыком с ободом;
    - утопленная центральная ступица с 5 колодцами болтов 5x100 (R = 50 мм);
    - серебристо-хромированный центральный колпачок с 3D 4 КОЛЬЦАМИ AUDI!
    """
    s = side  # +1: лицо в +X; -1: лицо в -X
    objs = []
    r_rim = S.RIM_RADIUS
    hw = S.TIRE_WIDTH * 0.44

    # 1. Внешний и внутренний обод диска
    n_ang = 48
    barrel_prof = [
        (-s * hw,        r_rim),
        (-s * hw,        r_rim - 0.012),
        (-s * hw * 0.55, r_rim - 0.020),
        ( s * hw * 0.55, r_rim - 0.020),
        ( s * hw * 0.88, r_rim - 0.011),
        ( s * hw,        r_rim - 0.009),
        ( s * hw,        r_rim + 0.002),
        ( s * hw * 0.90, r_rim + 0.004),
        (-s * hw * 0.90, r_rim + 0.004),
    ]
    g_bar = []
    for k in range(n_ang):
        a = 2.0 * math.pi * k / n_ang
        ca, sa = math.cos(a), math.sin(a)
        g_bar.append([Vector((px, pr * ca, pr * sa)) for (px, pr) in barrel_prof])
    objs.append(create_mesh_object(f"{prefix}_RimBarrel", build_grid_bmesh(g_bar, closed_u=True, closed_v=True),
                                   mat_name="alloy_silver", col=col, parent=parent,
                                   smooth=True, edge_split_deg=42.0))

    # 2. Пять широких плоских прямых спиц звезды Audi A3 8L (1-в-1 с фото 01!)
    for i_sp in range(5):
        ang = 2.0 * math.pi * i_sp / 5.0 + math.pi * 0.10
        ca, sa = math.cos(ang), math.sin(ang)
        ty_t, tz_t = -sa, ca
        g_sp = []
        # Профиль спицы: широкая у ступицы (полуширина 29 мм), плоская ровная лицевая грань, чуть сужается (24 мм), плавно вливается в обод!
        for r_p, w_p, x_face, thick in [
            (0.062, 0.0295, s * (hw - 0.018), 0.020),
            (0.105, 0.0275, s * (hw - 0.011), 0.019),
            (0.155, 0.0250, s * (hw - 0.009), 0.017),
            (0.194, 0.0285, s * (hw - 0.011), 0.015),
        ]:
            # 6-точечное сечение спицы со скошенными боковыми гранями для благородных бликов
            row = [
                Vector((x_face,                 r_p * ca - ty_t * (w_p * 0.88), r_p * sa - tz_t * (w_p * 0.88))),
                Vector((x_face,                 r_p * ca + ty_t * (w_p * 0.88), r_p * sa + tz_t * (w_p * 0.88))),
                Vector((x_face - s * 0.004,     r_p * ca + ty_t * w_p,          r_p * sa + tz_t * w_p)),
                Vector((x_face - s * thick,     r_p * ca + ty_t * (w_p * 0.78), r_p * sa + tz_t * (w_p * 0.78))),
                Vector((x_face - s * thick,     r_p * ca - ty_t * (w_p * 0.78), r_p * sa - tz_t * (w_p * 0.78))),
                Vector((x_face - s * 0.004,     r_p * ca - ty_t * w_p,          r_p * sa - tz_t * w_p)),
            ]
            g_sp.append(row)
        objs.append(create_mesh_object(f"{prefix}_StarSpoke_{i_sp+1}",
                                       build_grid_bmesh(g_sp, closed_v=True),
                                       mat_name="alloy_silver", col=col, parent=parent,
                                       smooth=True, edge_split_deg=38.0))

    # 3. Утопленная центральная ступица + 5 болтов 5x100 + колпачок с 3D 4 КОЛЬЦАМИ AUDI!
    objs.append(make_cylinder(f"{prefix}_HubCenter", radius=0.074, depth=0.036, segments=32,
                              axis="X", location=(s * (hw - 0.030), 0.0, 0.0), bevel=0.004,
                              mat_name="alloy_silver", col=col, parent=parent))
    for ib in range(5):
        ba = 2.0 * math.pi * ib / 5.0 + math.pi * 0.30
        by, bz = 0.050 * math.cos(ba), 0.050 * math.sin(ba)
        objs.append(make_cylinder(f"{prefix}_LugWell_{ib+1}", radius=0.0115, depth=0.016, segments=12,
                                  axis="X", location=(s * (hw - 0.018), by, bz),
                                  mat_name="chassis_black", col=col, parent=parent))
        objs.append(make_cylinder(f"{prefix}_LugBolt_{ib+1}", radius=0.0085, depth=0.014, segments=6,
                                  axis="X", location=(s * (hw - 0.014), by, bz),
                                  mat_name="machined_steel", col=col, parent=parent))

    objs.append(make_cylinder(f"{prefix}_CenterCap", radius=0.032, depth=0.011, segments=28,
                              axis="X", location=(s * (hw - 0.011), 0.0, 0.0), bevel=0.0025,
                              mat_name="alloy_silver", col=col, parent=parent))
    objs.append(make_hollow_cylinder(f"{prefix}_CapChromeBorder", r_outer=0.030, r_inner=0.0275, depth=0.004,
                                     segments=28, axis="X", location=(s * (hw - 0.005), 0.0, 0.0),
                                     mat_name="chrome", col=col, parent=parent))
    _, cap_rings = make_audi_4rings(
        f"{prefix}_CapAudiRings", r_outer=0.0072, r_inner=0.0054, depth=0.0032, pitch=0.0108,
        axis="X", location=(s * (hw - 0.0045), 0.0, 0.0), rotation=(0.0, 0.0, 0.0),
        col=col, parent=parent, segments=18, back_bar=True, back_dir=-s, back_depth=0.005,
    )
    objs.extend(cap_rings)

    objs.append(make_cylinder(f"{prefix}_ValveStem", radius=0.004, depth=0.024, segments=10,
                              axis="Z", location=(s * (hw - 0.020), 0.0, r_rim - 0.024),
                              mat_name="rubber_black", col=col, parent=parent))
    return objs


def _build_brake_assembly(prefix, side, is_front, col, spin_parent, steer_parent):
    """Тормозная система Audi A3 (8L, 1.9 TDI PQ34): Ø280 мм вент. передние FS-III / Ø232 мм задние Lucas C38."""
    s = side
    r_disc = 0.140 if is_front else 0.116
    x_disc = -s * 0.056

    rot = make_cylinder(f"{prefix}_BrakeRotor", radius=r_disc, depth=0.022 if is_front else 0.010,
                        segments=40, axis="X", location=(x_disc, 0.0, 0.0), bevel=0.0015,
                        mat_name="brake_rotor", col=col, parent=spin_parent)
    assign_planar_uv(rot.data, axis="X")
    make_cylinder(f"{prefix}_RotorHat", radius=0.068, depth=0.042, segments=28,
                  axis="X", location=(x_disc + s * 0.016, 0.0, 0.0), bevel=0.003,
                  mat_name="cast_iron_block", col=col, parent=spin_parent)

    make_cylinder(f"{prefix}_DustShield", radius=r_disc + 0.008, depth=0.003, segments=32,
                  axis="X", location=(x_disc - s * 0.016, 0.0, 0.0),
                  mat_name="chassis_black", col=col, parent=steer_parent)

    y_cal = (r_disc - 0.026) if is_front else -(r_disc - 0.024)
    z_cal = 0.026 if is_front else 0.030
    make_box(f"{prefix}_CaliperBody", size=(0.072, 0.068, 0.122 if is_front else 0.098),
             location=(x_disc, y_cal, z_cal), bevel=0.010,
             mat_name="brake_caliper", col=col, parent=steer_parent)
    make_box(f"{prefix}_CaliperBracket", size=(0.054, 0.046, 0.145 if is_front else 0.115),
             location=(x_disc - s * 0.014, y_cal * 0.96, z_cal), bevel=0.006,
             mat_name="cast_iron_block", col=col, parent=steer_parent)
    for px_off, ptag in [(-0.018, "In"), (0.018, "Out")]:
        make_box(f"{prefix}_BrakePad_{ptag}", size=(0.011, 0.040, 0.088 if is_front else 0.068),
                 location=(x_disc + s * px_off, y_cal, z_cal), bevel=0.002,
                 mat_name="friction_pad", col=col, parent=steer_parent)
    make_tube_along_points(
        f"{prefix}_CaliperSpring",
        [(x_disc + s * 0.036, y_cal, z_cal + 0.045),
         (x_disc + s * 0.042, y_cal, z_cal),
         (x_disc + s * 0.036, y_cal, z_cal - 0.045)],
        radius=0.0028, segments=6, samples=8, mat_name="machined_steel", col=col, parent=steer_parent
    )


def build_wheels_and_brakes(root_parent):
    """Собирает 4 колеса Audi A3 8L 16" 5-spoke + тормоза + 5-ю запаску строго в нише багажника (Y=-1.565)!"""
    col = get_or_create_collection("04_Wheels_Brakes")
    pivots = {}

    wheel_specs = [
        ("Wheel_FL", -1, True,  -S.HALF_TRACK_F, S.Y_FRONT_AXLE),
        ("Wheel_FR",  1, True,   S.HALF_TRACK_F, S.Y_FRONT_AXLE),
        ("Wheel_RL", -1, False, -S.HALF_TRACK_R, S.Y_REAR_AXLE),
        ("Wheel_RR",  1, False,  S.HALF_TRACK_R, S.Y_REAR_AXLE),
    ]
    for wname, side, is_front, wx, wy in wheel_specs:
        steer_emp = make_empty(f"{wname}_Steer_Pivot", location=(wx, wy, S.TIRE_RADIUS),
                               col=col, parent=root_parent, size=0.03)
        spin_emp = make_empty(f"{wname}_Spin_Pivot", location=(0.0, 0.0, 0.0),
                              col=col, parent=steer_emp, size=0.025)
        _build_tire_mesh(f"{wname}_Tire", col, spin_emp)
        _build_audi_5spoke_16_rim(wname, side, col, spin_emp)
        _build_brake_assembly(wname, side, is_front, col, spin_emp, steer_emp)
        pivots[f"{wname}_Steer"] = steer_emp
        pivots[f"{wname}_Spin"] = spin_emp

    # 5-я полноразмерная 16" запаска Audi 5-spoke строго в нише багажника (Y=-1.565 -> 65 мм запаса до задней панели!)
    spare_emp = make_empty("Spare_Wheel_Audi16", location=(0.0, S.Y_SPARE_WELL, 0.278),
                           rotation=(0.0, -math.pi * 0.5, 0.0), col=col, parent=root_parent, size=0.03)
    _build_tire_mesh("Spare_Tire_205_55R16", col, spare_emp)
    _build_audi_5spoke_16_rim("Spare_Audi16", 1, col, spare_emp)
    make_cylinder("Spare_Wheel_TieDownBolt", radius=0.028, depth=0.14, segments=16,
                  axis="X", location=(-0.03, 0.0, 0.0), mat_name="trim_black_matte",
                  col=col, parent=spare_emp)
    return pivots
