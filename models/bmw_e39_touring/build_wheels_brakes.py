# -*- coding: utf-8 -*-
"""
Колёса BMW Style 33 16" (7J x 16 ET20, 5x120), шины 225/55 R16 с протектором,
сине-белые объёмные 3D-эмблемы BMW в ступицах,
увеличенные тормоза BMW 530d Facelift 2000 (вентилируемые диски Ø324 мм спереди и Ø298 мм сзади + суппорты ATE),
плюс полноразмерная 16" запаска BMW Style 33 в нише багажника Touring!
"""

import math
import bpy
from mathutils import Vector

import specs as S
from geom_utils import (
    get_or_create_collection, make_empty, create_mesh_object,
    build_grid_bmesh, make_box, make_cylinder, make_hollow_cylinder,
    make_tube_along_points, make_bmw_roundel, assign_planar_uv,
)


def _build_tire_mesh(name, col, parent):
    """Реалистичная шина 225/55 R16 с плавным профилем боковины и 4 кольцевыми водоотводными канавками."""
    r_rim = S.RIM_RADIUS - 0.002
    r_out = S.TIRE_RADIUS
    hw = S.TIRE_WIDTH * 0.5
    n_ang = 56
    prof = [
        (-hw * 0.86, r_rim),
        (-hw * 0.94, r_rim + 0.026),
        (-hw * 1.00, r_rim + 0.062),
        (-hw * 0.96, r_out - 0.024),
        (-hw * 0.84, r_out - 0.004),
        (-hw * 0.62, r_out),
        (-hw * 0.54, r_out - 0.0055),
        (-hw * 0.48, r_out),
        (-hw * 0.20, r_out),
        (-hw * 0.14, r_out - 0.006),
        (-hw * 0.08, r_out),
        ( hw * 0.08, r_out),
        ( hw * 0.14, r_out - 0.006),
        ( hw * 0.20, r_out),
        ( hw * 0.48, r_out),
        ( hw * 0.54, r_out - 0.0055),
        ( hw * 0.62, r_out),
        ( hw * 0.84, r_out - 0.004),
        ( hw * 0.96, r_out - 0.024),
        ( hw * 1.00, r_rim + 0.062),
        ( hw * 0.94, r_rim + 0.026),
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


def _build_bmw_style33_16_rim(prefix, side, col, parent):
    """
    Фирменный 16" многоспицевый литой диск BMW Style 33 / Style 48 (E39 530d Facelift, 5x120):
    - Гладкий литой обод с классической полочкой ET20;
    - 15 рельефных турбинно-радиальных спиц (Style 33) с мягким переходом к центральной тарелке;
    - 5 болтов 5x120 (R = 60 мм) в утопленных колодцах;
    - Настоящая 3D-эмблема BMW (сине-белый круглый пропеллер с хром-кольцом!) в центре ступицы!
    """
    s = side  # +1: наружу +X; -1: наружу -X
    objs = []
    r_rim = S.RIM_RADIUS
    hw = S.TIRE_WIDTH * 0.44

    # 1. Внешний и внутренний обод-бочка диска
    n_ang = 52
    barrel_prof = [
        (-s * hw,        r_rim),
        (-s * hw,        r_rim - 0.012),
        (-s * hw * 0.55, r_rim - 0.018),
        ( s * hw * 0.55, r_rim - 0.018),
        ( s * hw * 0.88, r_rim - 0.010),
        ( s * hw,        r_rim - 0.008),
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

    # 2. 15 выразительных радиальных литых спиц BMW Style 33 (классика E39, см. фото 01!)
    n_spokes = 15
    for i_sp in range(n_spokes):
        ang = 2.0 * math.pi * i_sp / n_spokes
        ca, sa = math.cos(ang), math.sin(ang)
        tx, ty = -sa, ca
        g_sp = []
        for (r_p, w_p, x_face, thick) in [
            (0.068, 0.0105, s * (hw - 0.018), 0.018),
            (0.108, 0.0115, s * (hw - 0.012), 0.017),
            (0.152, 0.0125, s * (hw - 0.009), 0.015),
            (0.196, 0.0145, s * (hw - 0.012), 0.014),
        ]:
            g_sp.append([
                Vector((x_face,             r_p * ca - tx * w_p, r_p * sa - ty * w_p)),
                Vector((x_face,             r_p * ca + tx * w_p, r_p * sa + ty * w_p)),
                Vector((x_face - s * thick, r_p * ca + tx * (w_p * 0.78), r_p * sa + ty * (w_p * 0.78))),
                Vector((x_face - s * thick, r_p * ca - tx * (w_p * 0.78), r_p * sa - ty * (w_p * 0.78))),
            ])
        objs.append(create_mesh_object(f"{prefix}_Spoke_{i_sp+1}",
                                       build_grid_bmesh(g_sp, closed_v=True),
                                       mat_name="alloy_silver", col=col, parent=parent,
                                       smooth=True, edge_split_deg=42.0))

    # 3. Ступичная тарелка + 5 болтов BMW 5x120 (R = 60 мм!) + объёмная 3D-эмблема BMW!
    objs.append(make_cylinder(f"{prefix}_HubCenter", radius=0.078, depth=0.036, segments=32,
                              axis="X", location=(s * (hw - 0.028), 0.0, 0.0), bevel=0.004,
                              mat_name="alloy_silver", col=col, parent=parent))
    for ib in range(5):
        ba = 2.0 * math.pi * ib / 5.0
        by, bz = 0.060 * math.cos(ba), 0.060 * math.sin(ba)
        objs.append(make_cylinder(f"{prefix}_LugWell_{ib+1}", radius=0.012, depth=0.016, segments=12,
                                  axis="X", location=(s * (hw - 0.016), by, bz),
                                  mat_name="chassis_black", col=col, parent=parent))
        objs.append(make_cylinder(f"{prefix}_LugBolt_{ib+1}", radius=0.0085, depth=0.014, segments=6,
                                  axis="X", location=(s * (hw - 0.012), by, bz),
                                  mat_name="machined_steel", col=col, parent=parent))

    # Сине-белая объёмная 3D-эмблема BMW в центре колеса (Ø68 мм -> radius=0.034)!
    # Локальный +Z эмблемы должен смотреть вдоль s * X -> rotation_y = s * pi/2!
    objs.append(make_bmw_roundel(f"{prefix}_BMW_CenterCap", radius=0.034, thickness=0.008,
                                 location=(s * (hw - 0.008), 0.0, 0.0),
                                 rotation=(0.0, s * math.pi * 0.5, 0.0),
                                 col=col, parent=parent))

    # Вентиль подкачки шины
    objs.append(make_cylinder(f"{prefix}_ValveStem", radius=0.004, depth=0.024, segments=10,
                              axis="Z", location=(s * (hw - 0.020), 0.0, r_rim - 0.024),
                              mat_name="rubber_black", col=col, parent=parent))
    return objs


def _build_brake_assembly_e39(prefix, side, is_front, col, spin_parent, steer_parent):
    """
    Увеличенная тормозная система BMW E39 530d Facelift (09/2000):
    - Передние: вентилируемые диски Ø324 мм (R=0.162 м, толщина 30 мм) + алюминиевый суппорт ATE;
    - Задние: вентилируемые диски Ø298 мм (R=0.149 м, толщина 20 мм) + суппорт ATE + барабан ручника внутри шляпы!
    """
    s = side
    r_disc = 0.162 if is_front else 0.149
    disc_th = 0.028 if is_front else 0.020
    x_disc = -s * 0.058

    # Двухслойный вентилируемый тормозной диск (наружная и внутренняя фрикционные пластины + вентиляционная щель!)
    rot_out = make_cylinder(f"{prefix}_BrakeRotor_Out", radius=r_disc, depth=disc_th * 0.36,
                            segments=44, axis="X", location=(x_disc + s * disc_th * 0.30, 0.0, 0.0),
                            bevel=0.0012, mat_name="brake_rotor", col=col, parent=spin_parent)
    assign_planar_uv(rot_out.data, axis="X")
    rot_in = make_cylinder(f"{prefix}_BrakeRotor_In", radius=r_disc, depth=disc_th * 0.36,
                           segments=44, axis="X", location=(x_disc - s * disc_th * 0.30, 0.0, 0.0),
                           bevel=0.0012, mat_name="brake_rotor", col=col, parent=spin_parent)
    assign_planar_uv(rot_in.data, axis="X")
    # Сердцевина с вентиляционными каналами
    make_cylinder(f"{prefix}_BrakeRotor_VentsCore", radius=r_disc - 0.006, depth=disc_th * 0.32,
                  segments=36, axis="X", location=(x_disc, 0.0, 0.0),
                  mat_name="cast_iron_block", col=col, parent=spin_parent)
    # Центральная «шляпа» диска (сзади — увеличенная, вмещает колодки ручного тормоза BMW!)
    make_cylinder(f"{prefix}_RotorHat", radius=0.078 if is_front else 0.088, depth=0.048, segments=30,
                  axis="X", location=(x_disc + s * 0.018, 0.0, 0.0), bevel=0.003,
                  mat_name="cast_iron_block", col=col, parent=spin_parent)

    # Неподвижный защитный алюминиевый кожух-пыльник + мощный суппорт ATE (привязан к steer_parent!)
    make_cylinder(f"{prefix}_DustShield", radius=r_disc + 0.008, depth=0.003, segments=36,
                  axis="X", location=(x_disc - s * 0.022, 0.0, 0.0),
                  mat_name="chassis_black", col=col, parent=steer_parent)

    # На BMW E39 передний суппорт стоит сзади оси (-Y), задний — спереди оси (+Y) для оптимальной развесовки!
    y_cal = -(r_disc - 0.032) if is_front else (r_disc - 0.032)
    z_cal = 0.028
    make_box(f"{prefix}_CaliperBody", size=(0.078, 0.074, 0.138 if is_front else 0.114),
             location=(x_disc, y_cal, z_cal), bevel=0.012,
             mat_name="brake_caliper", col=col, parent=steer_parent)
    make_box(f"{prefix}_CaliperBracket", size=(0.058, 0.050, 0.162 if is_front else 0.132),
             location=(x_disc - s * 0.016, y_cal * 0.96, z_cal), bevel=0.006,
             mat_name="cast_iron_block", col=col, parent=steer_parent)
    for px_off, ptag in [(-0.022, "In"), (0.022, "Out")]:
        make_box(f"{prefix}_BrakePad_{ptag}", size=(0.012, 0.044, 0.098 if is_front else 0.076),
                 location=(x_disc + s * px_off, y_cal, z_cal), bevel=0.002,
                 mat_name="friction_pad", col=col, parent=steer_parent)
    make_tube_along_points(
        f"{prefix}_CaliperSpring",
        [(x_disc + s * 0.038, y_cal, z_cal + 0.050),
         (x_disc + s * 0.045, y_cal, z_cal),
         (x_disc + s * 0.038, y_cal, z_cal - 0.050)],
        radius=0.0028, segments=6, samples=8, mat_name="machined_steel", col=col, parent=steer_parent
    )


def build_wheels_and_brakes(root_parent):
    """
    Собирает все 4 колеса BMW Style 33 16" (с пивотами поворота и вращения) + вентилируемые тормоза,
    плюс 5-е полноразмерное запасное колесо BMW Style 33 в нише багажника Touring (Y=-1.86)!
    """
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
        _build_bmw_style33_16_rim(wname, side, col, spin_emp)
        _build_brake_assembly_e39(wname, side, is_front, col, spin_emp, steer_emp)
        pivots[f"{wname}_Steer"] = steer_emp
        pivots[f"{wname}_Spin"] = spin_emp

    # Полноразмерная 16" запаска BMW Style 33 в нише багажника Touring (Y=-1.86 — строго внутри кузова!)
    spare_emp = make_empty("Spare_Wheel_BMW_Style33", location=(0.0, -1.86, 0.295),
                           rotation=(0.0, -math.pi * 0.5, 0.0), col=col, parent=root_parent, size=0.03)
    _build_tire_mesh("Spare_Tire_225_55R16", col, spare_emp)
    _build_bmw_style33_16_rim("Spare_Style33_16", 1, col, spare_emp)
    make_cylinder("Spare_Wheel_TieDownBolt", radius=0.028, depth=0.14, segments=16,
                  axis="X", location=(-0.04, 0.0, 0.0), mat_name="trim_black_matte",
                  col=col, parent=spare_emp)

    return pivots
