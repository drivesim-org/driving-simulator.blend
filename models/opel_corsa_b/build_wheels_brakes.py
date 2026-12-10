# -*- coding: utf-8 -*-
"""
Колёса и тормоза Opel Corsa B (1997 Facelift) · 1.5 TD:
- Классические 14" 5-лучевые «турбинные/лепестковые» диски Opel Corsa B (4x100, фото 01!)
  с 5 закрученными лепестками, 4 открытыми колодцами болтов 4x100 и центральным колпачком
  с рельефной 3D-эмблемой Opel Blitz;
- Шины 165/65 R14 с профилированной боковиной и 3 канавками протектора;
- Аутентичные тормоза Corsa B: ПЕРЕДНИЕ дисковые (Ø236 мм + суппорт ATE/Delco + колодки + шланг)
  и ЗАДНИЕ БАРАБАННЫЕ (чугунный оребрённый барабан Ø200 мм + опорный щит + трос ручника!);
- 14" запаска строго внутри штампованной ниши пола багажника (Y=-1.430, 0 клиппинга с бампером!).
"""

import math
import bpy
import bmesh
from mathutils import Vector

import specs as S
from geom_utils import (
    get_or_create_collection, make_empty, create_mesh_object,
    build_grid_bmesh, make_box, make_cylinder, make_hollow_cylinder,
    make_tube_along_points, assign_planar_uv, build_opel_blitz_3d,
)


def _build_tire_mesh(name, col, parent):
    """Шина 165/65 R14 с плавным округлым профилем боковины и 3 кольцевыми канавками."""
    r_rim = S.RIM_RADIUS - 0.002
    r_out = S.TIRE_RADIUS
    hw = S.TIRE_WIDTH * 0.5
    n_ang = 52
    prof = [
        (-hw * 0.86, r_rim),
        (-hw * 0.94, r_rim + 0.024),
        (-hw * 1.00, r_rim + 0.056),
        (-hw * 0.95, r_out - 0.020),
        (-hw * 0.84, r_out - 0.004),
        (-hw * 0.58, r_out),
        (-hw * 0.50, r_out - 0.005),
        (-hw * 0.42, r_out),
        (-hw * 0.07, r_out),
        ( 0.00,      r_out - 0.005),
        ( hw * 0.07, r_out),
        ( hw * 0.42, r_out),
        ( hw * 0.50, r_out - 0.005),
        ( hw * 0.58, r_out),
        ( hw * 0.84, r_out - 0.004),
        ( hw * 0.95, r_out - 0.020),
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


def _build_corsa_14_turbine_rim(prefix, side, col, parent, is_spare=False):
    """
    Классический 14" 5-лучевой «турбинный/лепестковый» литой диск Opel Corsa B (4x100, фото 01!):
    - 5 динамично закрученных серповидных лепестков-лопастей с объёмной формовкой;
    - центральная ступица с 4 открытыми хромированными болтами 4x100 (PCD 100 мм -> R=0.050 м);
    - центральный колпачок с рельефной 3D-эмблемой Opel Blitz!
    """
    s = side
    objs = []
    r_rim = S.RIM_RADIUS
    hw = S.TIRE_WIDTH * 0.44

    # 1. Обод-бочка диска 14"
    n_ang = 48
    barrel_prof = [
        (-s * hw,        r_rim),
        (-s * hw,        r_rim - 0.011),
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

    # Внешняя фланцевая окантовка обода
    objs.append(make_hollow_cylinder(f"{prefix}_OuterLipRing", r_outer=r_rim - 0.004, r_inner=r_rim - 0.022,
                                     depth=0.014, segments=44, axis="X", location=(s * (hw - 0.012), 0.0, 0.0),
                                     mat_name="alloy_silver", col=col, parent=parent))

    # 2. ПЯТЬ широких сочных «турбинных/лепестковых» спиц-лопастей Opel Corsa B (1-в-1 с фото 01!)
    twist_sign = -s
    for i_sp in range(5):
        ang0 = 2.0 * math.pi * i_sp / 5.0
        g_sp = []
        stations = [
            (0.062, 0.00,  0.046, s * (hw - 0.011), 0.019),
            (0.094, 0.14,  0.062, s * (hw - 0.006), 0.018),
            (0.126, 0.30,  0.068, s * (hw - 0.005), 0.017),
            (0.152, 0.44,  0.056, s * (hw - 0.008), 0.015),
            (0.168, 0.54,  0.038, s * (hw - 0.012), 0.014),
        ]
        for r_p, d_ang, w_p, x_face, thick in stations:
            ang = ang0 + twist_sign * d_ang
            ca, sa = math.cos(ang), math.sin(ang)
            tx, ty = -sa, ca
            # Асимметричная «турбинная» ширина лепестка (передняя кромка плавная, задняя крутая)
            w_lead = w_p * 0.62
            w_trail = w_p * 0.42
            g_sp.append([
                Vector((x_face,             r_p * ca - tx * w_trail, r_p * sa - ty * w_trail)),
                Vector((x_face + s * 0.003, r_p * ca,                r_p * sa)),
                Vector((x_face,             r_p * ca + tx * w_lead,  r_p * sa + ty * w_lead)),
                Vector((x_face - s * thick, r_p * ca + tx * (w_lead * 0.85),  r_p * sa + ty * (w_lead * 0.85))),
                Vector((x_face - s * thick, r_p * ca - tx * (w_trail * 0.85), r_p * sa - ty * (w_trail * 0.85))),
            ])
        objs.append(create_mesh_object(f"{prefix}_TurbinePetal_{i_sp+1}",
                                       build_grid_bmesh(g_sp, closed_v=True),
                                       mat_name="alloy_silver", col=col, parent=parent,
                                       smooth=True, edge_split_deg=38.0))

    # 3. Центральный диск ступицы + 4 открытых колодца и болта 4x100 (фото 01!)
    objs.append(make_cylinder(f"{prefix}_CenterHubDisk", radius=0.078, depth=0.026, segments=36,
                              axis="X", location=(s * (hw - 0.020), 0.0, 0.0), bevel=0.006,
                              mat_name="alloy_silver", col=col, parent=parent))
    for ib in range(4):
        ab = math.radians(45.0 + ib * 90.0)
        by, bz = 0.050 * math.cos(ab), 0.050 * math.sin(ab)
        objs.append(make_hollow_cylinder(f"{prefix}_LugPocket_{ib+1}", r_outer=0.0125, r_inner=0.0085,
                                         depth=0.010, segments=14, axis="X",
                                         location=(s * (hw - 0.008), by, bz),
                                         mat_name="trim_black_matte", col=col, parent=parent))
        objs.append(make_cylinder(f"{prefix}_LugBolt_4x100_{ib+1}", radius=0.0078, depth=0.014,
                                  segments=6, axis="X", location=(s * (hw - 0.009), by, bz),
                                  mat_name="chrome", col=col, parent=parent))

    # 4. Центральный колпачок с рельефной 3D-эмблемой OPEL BLITZ!
    x_cap = s * (hw - 0.006)
    objs.append(make_cylinder(f"{prefix}_CenterCap_Base", radius=0.028, depth=0.008, segments=28,
                              axis="X", location=(x_cap, 0.0, 0.0), bevel=0.002,
                              mat_name="alloy_silver", col=col, parent=parent))
    objs.extend(build_opel_blitz_3d(f"{prefix}_CenterCap_OpelBlitz", radius=0.021, depth=0.005,
                                    axis="X", face_sign=s, col=col, parent=parent,
                                    backing=True, loc=(x_cap + s * 0.0035, 0.0, 0.0)))

    if not is_spare:
        objs.append(make_cylinder(f"{prefix}_ValveStem", radius=0.0036, depth=0.020, segments=10,
                                  axis="Z", location=(s * (hw - 0.014), 0.0, r_rim - 0.024),
                                  mat_name="rubber_black", col=col, parent=parent))
    return objs


def _build_front_disc_brake(prefix, side, col, steer_parent, spin_parent):
    """Передний дисковый вентилируемый тормоз Opel Corsa B 1.5 TD (Ø236 мм + суппорт ATE/Delco)."""
    s = side
    r_disc = 0.118
    thick = 0.020
    x_disc = -s * 0.018

    disc = make_cylinder(f"{prefix}_BrakeRotor_236mm", radius=r_disc, depth=thick, segments=36,
                         axis="X", location=(x_disc, 0.0, 0.0), bevel=0.0015,
                         mat_name="brake_rotor", col=col, parent=spin_parent)
    assign_planar_uv(disc.data, axis="X")
    make_cylinder(f"{prefix}_RotorHat", radius=0.060, depth=0.036, segments=26,
                  axis="X", location=(x_disc + s * 0.014, 0.0, 0.0), bevel=0.004,
                  mat_name="cast_iron_block", col=col, parent=spin_parent)
    make_cylinder(f"{prefix}_DustShield", radius=r_disc + 0.008, depth=0.003, segments=30,
                  axis="X", location=(x_disc - s * 0.016, 0.0, 0.0),
                  mat_name="chassis_black", col=col, parent=steer_parent)

    cal_y = -0.090
    cal_z = 0.026
    make_box(f"{prefix}_BrakeCaliper_Body", size=(0.054, 0.056, 0.090),
             location=(x_disc + s * 0.004, cal_y, cal_z), bevel=0.009,
             mat_name="caliper_zinc", col=col, parent=steer_parent)
    make_box(f"{prefix}_BrakeCaliper_Bracket", size=(0.032, 0.030, 0.104),
             location=(x_disc - s * 0.015, cal_y * 0.90, cal_z), bevel=0.005,
             mat_name="cast_iron_block", col=col, parent=steer_parent)
    make_box(f"{prefix}_BrakePad_Outer", size=(0.011, 0.042, 0.064),
             location=(x_disc + s * 0.013, cal_y, cal_z), bevel=0.002,
             mat_name="friction_pad", col=col, parent=steer_parent)
    make_box(f"{prefix}_BrakePad_Inner", size=(0.011, 0.042, 0.064),
             location=(x_disc - s * 0.013, cal_y, cal_z), bevel=0.002,
             mat_name="friction_pad", col=col, parent=steer_parent)
    make_tube_along_points(
        f"{prefix}_BrakeFlexHose",
        [(x_disc - s * 0.026, cal_y, cal_z + 0.036),
         (x_disc - s * 0.078, cal_y * 0.72, cal_z + 0.108),
         (x_disc - s * 0.115, cal_y * 0.45, cal_z + 0.160)],
        radius=0.0055, segments=8, samples=10, mat_name="rubber_black", col=col, parent=steer_parent
    )


def _build_rear_drum_brake(prefix, side, col, steer_parent, spin_parent):
    """
    Аутентичный ЗАДНИЙ БАРАБАННЫЙ ТОРМОЗ Opel Corsa B (Ø200 мм, как в реальной Corsa B!):
    - чугунный тормозной барабан с охлаждающим кольцевым ребром (вращается на spin_parent);
    - центральный ступичный колпачок;
    - стальной опорный щит барабана + подвод тормозной трубки и троса стояночного тормоза!
    """
    s = side
    r_drum = 0.104
    x_drum = -s * 0.016

    make_cylinder(f"{prefix}_BrakeDrum_200mm", radius=r_drum, depth=0.056, segments=36,
                  axis="X", location=(x_drum, 0.0, 0.0), bevel=0.005,
                  mat_name="brake_drum_iron", col=col, parent=spin_parent)
    make_hollow_cylinder(f"{prefix}_BrakeDrum_CoolingRib", r_outer=r_drum + 0.007, r_inner=r_drum - 0.004,
                         depth=0.010, segments=36, axis="X", location=(x_drum - s * 0.016, 0.0, 0.0),
                         mat_name="brake_drum_iron", col=col, parent=spin_parent)
    make_cylinder(f"{prefix}_DrumHub_Boss", radius=0.046, depth=0.026, segments=24,
                  axis="X", location=(x_drum + s * 0.024, 0.0, 0.0), bevel=0.004,
                  mat_name="cast_iron_block", col=col, parent=spin_parent)
    make_cylinder(f"{prefix}_DrumBackplate", radius=r_drum + 0.006, depth=0.008, segments=32,
                  axis="X", location=(x_drum - s * 0.032, 0.0, 0.0), bevel=0.002,
                  mat_name="chassis_black", col=col, parent=steer_parent)
    # Рабочий цилиндр и трос ручника сзади опорного щита
    make_cylinder(f"{prefix}_WheelCylinder_Rear", radius=0.015, depth=0.044, segments=14,
                  axis="Y", location=(x_drum - s * 0.038, 0.0, 0.052),
                  mat_name="cast_aluminum", col=col, parent=steer_parent)
    make_tube_along_points(
        f"{prefix}_HandbrakeCable_Rear",
        [(x_drum - s * 0.036, 0.020, -0.042),
         (x_drum - s * 0.095, 0.140, -0.025),
         (x_drum - s * 0.125, 0.250, -0.005)],
        radius=0.005, segments=8, samples=10, mat_name="rubber_black", col=col, parent=steer_parent
    )


def build_wheels_and_brakes(root_parent):
    """Собирает 4 рабочих колеса 14" Corsa B (5-лучевые турбинные, 165/65 R14) + передние диски / задние барабаны + 14" запаску."""
    col = get_or_create_collection("09_Wheels_Brakes_CorsaB")
    wheel_pivots = {}

    configs = [
        ("FL", -1, True,  (-S.HALF_TRACK_F, S.Y_FRONT_AXLE, S.TIRE_RADIUS)),
        ("FR",  1, True,  ( S.HALF_TRACK_F, S.Y_FRONT_AXLE, S.TIRE_RADIUS)),
        ("RL", -1, False, (-S.HALF_TRACK_R, S.Y_REAR_AXLE,  S.TIRE_RADIUS)),
        ("RR",  1, False, ( S.HALF_TRACK_R, S.Y_REAR_AXLE,  S.TIRE_RADIUS)),
    ]
    for tag, side, is_front, loc in configs:
        steer_emp = make_empty(f"Wheel_{tag}_SteerPivot", location=loc, col=col, parent=root_parent, size=0.03)
        spin_emp = make_empty(f"Wheel_{tag}_SpinPivot", location=(0.0, 0.0, 0.0), col=col, parent=steer_emp, size=0.025)
        wheel_pivots[f"Wheel_{tag}_Steer"] = steer_emp
        wheel_pivots[f"Wheel_{tag}_Spin"] = spin_emp

        _build_tire_mesh(f"Wheel_{tag}_Tire_165_65_R14", col, spin_emp)
        _build_corsa_14_turbine_rim(f"Wheel_{tag}_Corsa14Turbine", side, col, spin_emp, is_spare=False)
        if is_front:
            _build_front_disc_brake(f"Brake_{tag}", side, col, steer_emp, spin_emp)
        else:
            _build_rear_drum_brake(f"Brake_{tag}", side, col, steer_emp, spin_emp)

    # 14" запаска Opel Corsa B строго внутри ниши багажника (Y=-1.430, Z=0.352 — отлично видна сверху и 0 клиппинга с бампером!)
    spare_emp = make_empty("Spare_Wheel_Corsa14_Pivot", location=(0.0, -1.430, 0.352),
                           rotation=(0.0, math.pi * 0.5, 0.0), col=col, parent=root_parent, size=0.025)
    spare_emp.scale = (0.84, 0.84, 0.84)
    _build_tire_mesh("Spare_Tire_165_65_R14", col, spare_emp)
    _build_corsa_14_turbine_rim("Spare_Rim_Corsa14Turbine", -1, col, spare_emp, is_spare=True)
    make_cylinder("Spare_Wheel_HoldDown_Bolt", radius=0.024, depth=0.220, segments=16,
                  axis="Z", location=(0.0, -1.430, 0.275), mat_name="trim_black_matte",
                  col=col, parent=root_parent)

    return wheel_pivots
