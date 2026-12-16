# -*- coding: utf-8 -*-
"""
Высокодетализированный игровой шоурум-интерьер v3.0.0 (~5.5k–6.3k tris, БЕЗ децимации!) для:
  1) VW Golf IV Variant (1J5, 1999) — Net Optik, Gamma+CD+Climatronic, сине-красная приборка 1J;
  2) VW Bora (1J2, 2000) — фирменные подсвеченные дефлекторы Bora, Brushed Alu, Sport-приборка;
  3) VW Polo III Facelift (6N2, 2000) — округлый двойной козырёк-колодцы 6N2, VW Beta V,
     треугольная аварийка, 3 реальные 3D-крутилки климата, чистый 6N2 салон!

Рулевое колесо (SteeringWheel_Pivot) и его геометрия остаются 100% нетронутыми!
Салонное зеркало всегда создаётся двумя раздельными узлами:
  Interior_Mirror_Housing + Interior_Mirror_Glass (separate_node=True).
"""
import math
import bpy
import bmesh
from mathutils import Vector, Euler

from vw_v300_common import (
    finalize_mesh_obj, make_bevel_box, make_panel_with_front_uv,
    make_cyl, make_ring, make_tube, build_grid_bm, make_slatted_vent,
)


def _make_sculpted_cushion(name, width, length, thickness, bolster_h,
                           mat_bolster, mat_center, col, parent,
                           location=(0, 0, 0), rotation=(0, 0, 0),
                           nx=8, ny=6, BS=None, tunnel_cut_world_y=None):
    """
    Компактная (~280 tris) гладкая анатомическая подушка/спинка кресла VW
    с выраженными боковыми валиками и встроенной тканевой центральной вставкой
    (2 материала в одном чистом замкнутом меше — 0 пересечений и 0 камуфляжа!).
    """
    bm = bmesh.new()
    top_g, bot_g = [], []
    for iy in range(ny):
        v = -1.0 + 2.0 * iy / (ny - 1)
        y = v * length * 0.5
        rt, rb = [], []
        for ix in range(nx):
            u = -1.0 + 2.0 * ix / (nx - 1)
            x = u * width * 0.5
            edge_k = max(0.0, 1.0 - (u ** 4) * 0.52) * max(0.0, 1.0 - (v ** 4) * 0.52)
            bolst = bolster_h * (max(0.0, (abs(u) - 0.36) / 0.64) ** 1.55) * (1.0 - 0.40 * (v ** 2))
            # Лёгкая поперечная прострочка на центральной части кресла
            stitch = -0.0025 * (math.sin(v * math.pi * 2.0) ** 2) if abs(u) < 0.45 else 0.0
            z_top = thickness * 0.5 * (0.48 + 0.52 * edge_k) + bolst + stitch
            z_bot = -thickness * 0.5 * (0.48 + 0.52 * edge_k)
            if tunnel_cut_world_y is not None and BS is not None:
                wy = tunnel_cut_world_y + y
                z_fl = BS.eval_floorpan_z(location[0] + x, wy) + 0.046 - location[2]
                z_bot = max(z_bot, min(z_top - 0.032, z_fl))
            rt.append(bm.verts.new(Vector((x, y, z_top))))
            rb.append(bm.verts.new(Vector((x, y, z_bot))))
        top_g.append(rt)
        bot_g.append(rb)

    for iy in range(ny - 1):
        v_mid = -1.0 + 2.0 * (iy + 0.5) / (ny - 1)
        for ix in range(nx - 1):
            u_mid = -1.0 + 2.0 * (ix + 0.5) / (nx - 1)
            ft = bm.faces.new((top_g[iy][ix], top_g[iy][ix + 1], top_g[iy + 1][ix + 1], top_g[iy + 1][ix]))
            if mat_center and abs(u_mid) < 0.48 and abs(v_mid) < 0.84:
                ft.material_index = 1
            else:
                ft.material_index = 0
            fb = bm.faces.new((bot_g[iy][ix], bot_g[iy + 1][ix], bot_g[iy + 1][ix + 1], bot_g[iy][ix + 1]))
            fb.material_index = 0
    for ix in range(nx - 1):
        bm.faces.new((top_g[0][ix], bot_g[0][ix], bot_g[0][ix + 1], top_g[0][ix + 1])).material_index = 0
        bm.faces.new((top_g[-1][ix], top_g[-1][ix + 1], bot_g[-1][ix + 1], bot_g[-1][ix])).material_index = 0
    for iy in range(ny - 1):
        bm.faces.new((top_g[iy][0], top_g[iy + 1][0], bot_g[iy + 1][0], bot_g[iy][0])).material_index = 0
        bm.faces.new((top_g[iy][-1], bot_g[iy][-1], bot_g[iy + 1][-1], top_g[iy + 1][-1])).material_index = 0

    mats = [mat_bolster, mat_center] if mat_center else [mat_bolster]
    return finalize_mesh_obj(name, bm, mats, col, parent, location=location,
                             rotation=rotation, smooth=True, uv_scale=3.2, group="v300_int")


def _build_shifter_and_handbrake(col, parent, y_sh, z_top, y_hb, z_hb, is_1j=True, trim_mat="net_optik_trim"):
    """Скульптурный рычаг 5-МКПП с кожаным гофрированным чехлом, хромовой рамкой, схемой R135/24 и ручником."""
    # Декоративная рамка вокруг чехла КПП + хромированный ободок
    make_bevel_box("V300_Shifter_TrimPlate", size=(0.138, 0.168, 0.010),
                   location=(0.0, y_sh, z_top + 0.004), bevel=0.004,
                   mat_name=trim_mat, col=col, parent=parent, group="v300_int")
    make_bevel_box("V300_Shifter_ChromeFrame", size=(0.106, 0.128, 0.011),
                   location=(0.0, y_sh, z_top + 0.008), bevel=0.003,
                   mat_name="chrome", col=col, parent=parent, group="v300_int")

    # Органический многоскладчатый кожаный чехол КПП (гладкая кожа без камуфляжа!)
    g_boot = []
    segs = 18
    rings_spec = [
        (z_top + 0.008, 0.048, 0.058, 0.000),
        (z_top + 0.032, 0.042, 0.050, 0.004),
        (z_top + 0.056, 0.031, 0.036, -0.003),
        (z_top + 0.080, 0.025, 0.028, 0.003),
        (z_top + 0.102, 0.016, 0.018, -0.002),
        (z_top + 0.120, 0.011, 0.012, 0.000),
    ]
    for zb, rx, ry, fold in rings_spec:
        row = []
        for k in range(segs):
            a = 2.0 * math.pi * k / segs
            wob = 1.0 + fold * 14.0 * math.sin(4.0 * a)
            row.append(Vector((rx * wob * math.cos(a), y_sh + ry * wob * math.sin(a), zb)))
        g_boot.append(row)
    bm_b = build_grid_bm(g_boot, closed_u=False, closed_v=True)
    finalize_mesh_obj("V300_Shifter_LeatherBoot", bm_b, "black_leather", col, parent,
                      smooth=True, uv_scale=6.0, group="v300_int")

    # Хромированная втулка + эргономичный кожаный набалдашник + колпачок со схемой 5-МКПП (R 1 3 5 / 2 4)!
    make_cyl("V300_Shifter_CollarChrome", radius=0.0125, depth=0.018, segments=16, axis="Z",
             location=(0.0, y_sh, z_top + 0.128), mat_name="chrome", col=col, parent=parent, group="v300_int")
    make_cyl("V300_Shifter_KnobLower", radius=0.018, depth=0.026, segments=18, axis="Z",
             location=(0.0, y_sh, z_top + 0.148), bevel=0.006, mat_name="black_leather",
             col=col, parent=parent, group="v300_int")
    make_cyl("V300_Shifter_KnobUpper", radius=0.0235, depth=0.034, segments=20, axis="Z",
             location=(0.0, y_sh, z_top + 0.168), bevel=0.012, mat_name="black_leather",
             col=col, parent=parent, group="v300_int")
    make_panel_with_front_uv("V300_Shifter_Cap5Spd", size=(0.030, 0.030, 0.004),
                             location=(0.0, y_sh, z_top + 0.185), mat_body="chrome",
                             mat_face="shifter_cap_5spd", col=col, parent=parent,
                             inset_margin=0.001, face_axis="+Z", group="v300_int")

    # Рычаг ручного тормоза (кожаная рукоять с хромированной кнопкой + прорезь-кожух)
    hx = -0.044 if is_1j else -0.040
    make_bevel_box("V300_Handbrake_Slot", size=(0.036, 0.175, 0.012),
                   location=(hx, y_hb, z_hb + 0.004), bevel=0.003,
                   mat_name="trim_black_matte", col=col, parent=parent, group="v300_int")
    make_tube("V300_Handbrake_Grip",
              [(hx, y_hb - 0.085, z_hb + 0.014), (hx, y_hb + 0.085, z_hb + 0.068)],
              radius=0.0155, segments=12, mat_name="black_leather", col=col, parent=parent, group="v300_int")
    make_cyl("V300_Handbrake_ChromeButton", radius=0.0085, depth=0.018, segments=14, axis="Y",
             location=(hx, y_hb + 0.095, z_hb + 0.071), mat_name="chrome", col=col, parent=parent, group="v300_int")


def _build_pedals_and_mats(col, parent, BS, x_clutch, x_brake, x_gas, y_ped, z_ped, x_dead, is_1j=True):
    """Ребристые резиновые педали + площадка отдыха левой ноги + формованный ковёр и 4 коврика."""
    # Ковёр пола (широкий до порогов — 0 белых полосок металла по бокам!) + накладки порогов!
    y0 = -0.92 if is_1j else -1.04
    y1 = 0.85 if is_1j else 0.68
    nx, ny = 10, 10
    grid = []
    for iy in range(ny):
        y = y0 + (y1 - y0) * iy / (ny - 1)
        xlim = BS.eval_x_sill(y) - 0.036
        grid.append([Vector((-xlim + 2.0 * xlim * ix / (nx - 1), y,
                             BS.eval_floorpan_z(-xlim + 2.0 * xlim * ix / (nx - 1), y) + 0.034))
                     for ix in range(nx)])
    finalize_mesh_obj("V300_Floor_Carpet", build_grid_bm(grid), "carpet_anthracite",
                      col, parent, smooth=True, uv_scale=2.5, group="v300_int")
    for side, stag in [(-1, "L"), (1, "R")]:
        xs = BS.eval_x_sill(0.10) - 0.042
        make_bevel_box(f"V300_SillScuff_{stag}", size=(0.105, (y1 - y0) * 0.96, 0.088),
                       location=(side * xs, 0.5 * (y0 + y1), BS.eval_floorpan_z(xs, 0.10) + 0.056),
                       bevel=0.0, mat_name="trim_black_matte", col=col, parent=parent,
                       smooth=False, group="v300_int")

    # 4 коврика с аккуратной окантовкой
    mats_spec = (
        [("FL", -0.37, 0.44, 0.40, 0.50), ("FR", 0.37, 0.44, 0.40, 0.50),
         ("RL", -0.37, -0.36, 0.38, 0.38), ("RR", 0.37, -0.36, 0.38, 0.38)]
        if is_1j else
        [("FL", -0.34, 0.28, 0.36, 0.44), ("FR", 0.34, 0.28, 0.36, 0.44),
         ("RL", -0.34, -0.46, 0.34, 0.34), ("RR", 0.34, -0.46, 0.34, 0.34)]
    )
    for mtag, mx, my, mw, ml in mats_spec:
        zm = BS.eval_floorpan_z(mx, my) + 0.040
        make_bevel_box(f"V300_FloorMat_{mtag}", size=(mw, ml, 0.008),
                       location=(mx, my, zm), bevel=0.003,
                       mat_name="trim_black_matte", col=col, parent=parent, group="v300_int")

    # 3 педали с рельефными резиновыми рёбрами!
    for ptag, px, py, pz, pw, ph, n_ribs in [
        ("Clutch", x_clutch, y_ped, z_ped, 0.052, 0.068, 5),
        ("Brake",  x_brake,  y_ped, z_ped, 0.058, 0.068, 5),
        ("Gas",    x_gas,    y_ped + 0.025, z_ped - 0.015, 0.044, 0.112, 6),
    ]:
        tilt = 0.36
        rot = Euler((tilt, 0.0, 0.0))
        rm = rot.to_matrix()
        ploc = Vector((px, py, pz))
        make_tube(f"V300_PedalArm_{ptag}",
                  [(px, py + 0.008, pz + 0.010), (px, y_ped + 0.085, z_ped + 0.210)],
                  radius=0.006, segments=6, mat_name="steel_dark", col=col, parent=parent, group="v300_int")
        make_bevel_box(f"V300_PedalPad_{ptag}", size=(pw, 0.013, ph),
                       location=ploc, rotation=rot, bevel=0.003,
                       mat_name="pedal_rubber", col=col, parent=parent, group="v300_int")
        for ri in range(n_ribs):
            dz = -ph * 0.36 + (ph * 0.72) * ri / max(n_ribs - 1, 1)
            make_bevel_box(f"V300_PedalRib_{ptag}_{ri}", size=(pw - 0.008, 0.004, 0.005),
                           location=ploc + (rm @ Vector((0, -0.007, dz))), rotation=rot,
                           mat_name="interior_grey_plastic", col=col, parent=parent,
                           smooth=False, group="v300_int")

    # Площадка отдыха левой ноги с рёбрами
    make_bevel_box("V300_DeadPedal_Base", size=(0.078, 0.020, 0.195),
                   location=(x_dead, y_ped + 0.055, z_ped + 0.015), rotation=(0.54, 0.0, 0.0),
                   bevel=0.004, mat_name="trim_black_matte", col=col, parent=parent, group="v300_int")


def _build_headliner_visors_mirror(col, parent, BS, y_front, y_rear, y_sun_f, y_sun_r,
                                   y_mir, z_mir, is_1j=True):
    """
    Чистый потолок вокруг люка, плафон, ПЛОТНО ПРИЖАТЫЕ солнцезащитные козырьки (0 висящих!),
    обшивка A/B-стоек и РАЗДЕЛЬНЫЕ узлы Interior_Mirror_Housing + Interior_Mirror_Glass!
    """
    # 1. Потолок (4 гладких патча вокруг люка)
    def hl_patch(name, x0, x1, y0, y1, nx=10, ny=6):
        g = []
        for iy in range(ny):
            y = y0 + (y1 - y0) * iy / (ny - 1)
            xr, _, _ = BS.eval_greenhouse_rail(y)
            xrin = xr - 0.064
            row = []
            for ix in range(nx):
                u = ix / (nx - 1)
                xa = math.copysign(xrin, x0) if abs(x0) > 0.42 else x0
                xb = math.copysign(xrin, x1) if abs(x1) > 0.42 else x1
                x = xa + (xb - xa) * u
                row.append(Vector((x, y, BS.eval_roof_z(x, y) - 0.030)))
            g.append(row)
        finalize_mesh_obj(name, build_grid_bm(g), "headliner_grey", col, parent,
                          smooth=True, uv_scale=2.0, group="v300_int")

    hl_patch("V300_Headliner_Front",  -0.55,  0.55, y_sun_f, y_front, nx=12, ny=4)
    hl_patch("V300_Headliner_Rear",   -0.55,  0.55, y_rear,  y_sun_r, nx=12, ny=10)
    hl_patch("V300_Headliner_Side_L", -0.55, -0.34, y_sun_r, y_sun_f, nx=4, ny=6)
    hl_patch("V300_Headliner_Side_R",  0.34,  0.55, y_sun_r, y_sun_f, nx=4, ny=6)

    # 2. Передний плафон освещения W8/1J с прозрачным рассеивателем и кнопками
    z_roof_f = BS.eval_roof_z(0.0, y_front - 0.07) - 0.036
    make_bevel_box("V300_DomeLight_Bezel", size=(0.155, 0.090, 0.016),
                   location=(0.0, y_front - 0.075, z_roof_f), bevel=0.005,
                   mat_name="interior_light_grey", col=col, parent=parent, group="v300_int")
    make_bevel_box("V300_DomeLight_Lens", size=(0.128, 0.044, 0.008),
                   location=(0.0, y_front - 0.088, z_roof_f - 0.007), bevel=0.002,
                   mat_name="dome_lens_white", col=col, parent=parent, group="v300_int")

    # 3. Плотно убранные к потолку солнцезащитные козырьки с креплениями и зеркальцами (0 висящих!)
    vx = 0.285 if is_1j else 0.265
    vw = 0.340 if is_1j else 0.310
    vy = y_front - 0.055
    for side, tag in [(-1, "L"), (1, "R")]:
        z_v = BS.eval_roof_z(side * vx, vy) - 0.046
        make_bevel_box(f"V300_SunVisor_{tag}", size=(vw, 0.132, 0.016),
                       location=(side * vx, vy, z_v), rotation=(0.12, 0.0, 0.0), bevel=0.006,
                       mat_name="headliner_grey", col=col, parent=parent, group="v300_int")
        # Внутренний держатель-клипса + наружный шарнир
        make_bevel_box(f"V300_SunVisorClip_{tag}", size=(0.018, 0.024, 0.022),
                       location=(side * (vx - vw * 0.42), vy + 0.035, z_v + 0.012), bevel=0.003,
                       mat_name="interior_light_grey", col=col, parent=parent, group="v300_int")
        make_bevel_box(f"V300_SunVisorPivot_{tag}", size=(0.024, 0.030, 0.024),
                       location=(side * (vx + vw * 0.42), vy + 0.040, z_v + 0.014), bevel=0.003,
                       mat_name="interior_light_grey", col=col, parent=parent, group="v300_int")

    # 4. Скульптурное салонное зеркало заднего вида (РАЗДЕЛЬНЫЕ узлы Housing и Glass, БЕЗ висячей палки!)
    z_hdr = BS.eval_roof_z(0.0, y_front - 0.01) - 0.030
    # Башмак крепления на верхней кромке лобового + изогнутый кронштейн + шаровой шарнир + корпус
    make_bevel_box("V300_MirrorMount_Foot", size=(0.042, 0.038, 0.016),
                   location=(0.0, y_front + 0.015, z_hdr - 0.004), rotation=(0.35, 0.0, 0.0),
                   bevel=0.004, mat_name="trim_black_matte", col=col, parent=parent, group="v300_int")
    make_tube("V300_MirrorMount_Arm",
              [(0.0, y_front + 0.012, z_hdr - 0.006),
               (0.0, y_mir + 0.034, z_mir + 0.036),
               (0.0, y_mir + 0.018, z_mir + 0.002)],
              radius=0.0085, segments=10, mat_name="trim_black_matte", col=col, parent=parent, group="v300_int")
    # РАЗДЕЛЬНЫЙ узел корпуса зеркала (Interior_Mirror_Housing)
    make_bevel_box("Interior_Mirror_Housing", size=(0.222 if is_1j else 0.205, 0.032, 0.058),
                   location=(0.0, y_mir + 0.012, z_mir), bevel=0.010,
                   mat_name="trim_black_matte", col=col, parent=parent,
                   separate_node=True, group="v300_int")
    # Рычажок ночного антиблика снизу корпуса
    make_bevel_box("V300_Mirror_DayNightTab", size=(0.022, 0.016, 0.012),
                   location=(0.0, y_mir + 0.004, z_mir - 0.031), bevel=0.003,
                   mat_name="trim_black_matte", col=col, parent=parent, group="v300_int")
    # РАЗДЕЛЬНЫЙ узел отражающего стекла зеркала (Interior_Mirror_Glass — для живых отражений в DriveSim!)
    make_bevel_box("Interior_Mirror_Glass", size=(0.206 if is_1j else 0.190, 0.004, 0.046),
                   location=(0.0, y_mir - 0.005, z_mir), bevel=0.0,
                   mat_name="mirror_chrome", col=col, parent=parent, smooth=False,
                   separate_node=True, group="v300_int")


def _build_seats_v300(col, parent, BS, S, is_1j=True):
    """Эргономичные передние кресла и задний диван 60/40 с 5 подголовниками на 10 хромированных штырях."""
    tilt_f = 0.22
    tilt_r = 0.24
    sx_val = 0.365 if is_1j else 0.340
    sy_val = -0.020 if is_1j else -0.145
    cw, cl = (0.515, 0.495) if is_1j else (0.480, 0.468)
    bw, bl = (0.495, 0.605) if is_1j else (0.462, 0.580)
    zc = 0.382 if is_1j else 0.366
    zb = 0.722 if is_1j else 0.700

    for side, tag in [(-1, "L"), (1, "R")]:
        sx = side * sx_val
        for dx_r, rtag in [(-0.175, "In"), (0.175, "Out")]:
            zfl = BS.eval_floorpan_z(sx + dx_r, sy_val) + 0.036
            make_bevel_box(f"V300_SeatF_{tag}_Rail_{rtag}", size=(0.032, 0.42, 0.026),
                           location=(sx + dx_r, sy_val, zfl + 0.012), bevel=0.003,
                           mat_name="steel_dark", col=col, parent=parent, group="v300_int")
            make_bevel_box(f"V300_SeatF_{tag}_Riser_{rtag}", size=(0.028, 0.30, 0.095),
                           location=(sx + dx_r, sy_val, zfl + 0.072), bevel=0.003,
                           mat_name="steel_dark", col=col, parent=parent, group="v300_int")

        _make_sculpted_cushion(
            f"V300_SeatF_{tag}_Cushion", width=cw, length=cl, thickness=0.116, bolster_h=0.036,
            mat_bolster="seat_bolster_dark", mat_center="seat_center_fabric",
            col=col, parent=parent, location=(sx, sy_val + 0.032, zc), rotation=(-0.06, 0.0, 0.0),
        )
        y_bk = sy_val - 0.232
        _make_sculpted_cushion(
            f"V300_SeatF_{tag}_Backrest", width=bw, length=bl, thickness=0.112, bolster_h=0.042,
            mat_bolster="seat_bolster_dark", mat_center="seat_center_fabric",
            col=col, parent=parent, location=(sx, y_bk, zb), rotation=(-math.pi * 0.5 + tilt_f, 0.0, 0.0),
        )
        # Маховик регулировки наклона + боковая накладка
        make_cyl(f"V300_SeatF_{tag}_ReclineWheel", radius=0.032, depth=0.020, segments=14, axis="X",
                 location=(sx - side * (bw * 0.52), sy_val - 0.185, zc + 0.045),
                 mat_name="trim_black_matte", col=col, parent=parent, group="v300_int")

        # 2 хромированных штыря + втулки + анатомический подголовник (ЖЁСТКО ПОСАЖЕН!)
        dy_u, dz_u = -math.sin(tilt_f), math.cos(tilt_f)
        p_top = Vector((sx, y_bk + (bl * 0.485) * dy_u, zb + (bl * 0.485) * dz_u))
        for dx_p, ptag in [(-0.070, "L"), (0.070, "R")]:
            make_cyl(f"V300_SeatF_{tag}_Grommet_{ptag}", radius=0.013, depth=0.016, segments=12, axis="Z",
                     location=p_top + Vector((dx_p, 0.0, 0.0)), rotation=(tilt_f, 0.0, 0.0),
                     mat_name="trim_black_matte", col=col, parent=parent, group="v300_int")
            make_cyl(f"V300_SeatF_{tag}_Post_{ptag}", radius=0.0062, depth=0.175, segments=10, axis="Z",
                     location=p_top + Vector((dx_p, 0.032 * dy_u, 0.032 * dz_u)), rotation=(tilt_f, 0.0, 0.0),
                     mat_name="chrome", col=col, parent=parent, group="v300_int")
        p_hr = p_top + Vector((0.0, 0.105 * dy_u, 0.105 * dz_u))
        _make_sculpted_cushion(
            f"V300_SeatF_{tag}_Headrest", width=0.250 if is_1j else 0.236, length=0.178,
            thickness=0.094, bolster_h=0.008, mat_bolster="seat_bolster_dark", mat_center=None,
            col=col, parent=parent, location=p_hr, rotation=(-math.pi * 0.5 + tilt_f - 0.12, 0.0, 0.0),
            nx=8, ny=6,
        )

    # Задний диван 60/40 + 3 подголовника на 6 хромированных штырях
    yr_c = -0.695 if is_1j else -0.785
    zr_c = 0.422 if is_1j else 0.402
    rw = 1.280 if is_1j else 1.190
    _make_sculpted_cushion(
        "V300_SeatR_Bench", width=rw, length=0.465, thickness=0.128, bolster_h=0.020,
        mat_bolster="seat_bolster_dark", mat_center="seat_center_fabric",
        col=col, parent=parent, location=(0.0, yr_c, zr_c), rotation=(-0.05, 0.0, 0.0),
        nx=12, ny=8, BS=BS, tunnel_cut_world_y=yr_c,
    )
    yr_b = -0.945 if is_1j else -1.030
    zr_b = 0.722 if is_1j else 0.695
    for btag, bx, bwid in ([("L60", -0.145, 0.730), ("R40", 0.420, 0.470)] if is_1j else [("L60", -0.135, 0.680), ("R40", 0.390, 0.440)]):
        _make_sculpted_cushion(
            f"V300_SeatR_Back_{btag}", width=bwid, length=0.545, thickness=0.106, bolster_h=0.016,
            mat_bolster="seat_bolster_dark", mat_center="seat_center_fabric",
            col=col, parent=parent, location=(bx, yr_b, zr_b),
            rotation=(-math.pi * 0.5 + tilt_r, 0.0, 0.0), nx=8, ny=6,
        )
    dy_r, dz_r = -math.sin(tilt_r), math.cos(tilt_r)
    for htag, hx, hw in [("L", -0.39 if is_1j else -0.36, 0.235), ("C", 0.0, 0.205), ("R", 0.39 if is_1j else 0.36, 0.235)]:
        p_rt = Vector((hx, yr_b + 0.265 * dy_r, zr_b + 0.265 * dz_r))
        for dx_p, ptag in [(-0.060, "L"), (0.060, "R")]:
            make_cyl(f"V300_SeatR_Grom_{htag}_{ptag}", radius=0.012, depth=0.014, segments=10, axis="Z",
                     location=p_rt + Vector((dx_p, 0.0, 0.0)), rotation=(tilt_r, 0.0, 0.0),
                     mat_name="trim_black_matte", col=col, parent=parent, group="v300_int")
            make_cyl(f"V300_SeatR_Post_{htag}_{ptag}", radius=0.0058, depth=0.160, segments=8, axis="Z",
                     location=p_rt + Vector((dx_p, 0.025 * dy_r, 0.025 * dz_r)), rotation=(tilt_r, 0.0, 0.0),
                     mat_name="chrome", col=col, parent=parent, group="v300_int")
        _make_sculpted_cushion(
            f"V300_SeatR_HR_{htag}", width=hw, length=0.158, thickness=0.084, bolster_h=0.006,
            mat_bolster="seat_bolster_dark", mat_center=None, col=col, parent=parent,
            location=p_rt + Vector((0.0, 0.092 * dy_r, 0.092 * dz_r)),
            rotation=(-math.pi * 0.5 + tilt_r - 0.14, 0.0, 0.0), nx=6, ny=5,
        )

    # Ремни безопасности + красные кнопки замков
    for side, tag in [(-1, "L"), (1, "R")]:
        make_tube(f"V300_Seatbelt_{tag}",
                  [(side * (0.650 if is_1j else 0.610), S.Y_B_PILLAR - 0.01, 1.16 if is_1j else 1.12),
                   (side * (0.670 if is_1j else 0.630), S.Y_B_PILLAR - 0.01, 0.42)],
                  radius=0.0075, segments=6, mat_name="seatbelt_black", col=col, parent=parent, group="v300_int")
        make_bevel_box(f"V300_BeltBuckle_{tag}", size=(0.022, 0.042, 0.068),
                       location=(side * 0.128, sy_val - 0.125, zc + 0.072), bevel=0.004,
                       mat_name="trim_black_matte", col=col, parent=parent, group="v300_int")
        make_bevel_box(f"V300_BeltPress_{tag}", size=(0.018, 0.016, 0.014),
                       location=(side * 0.128, sy_val - 0.125, zc + 0.106),
                       mat_name="door_warning_red", col=col, parent=parent, smooth=False, group="v300_int")


def _build_door_cards_v300(col_doors, door_pivots, S, BS, trim_mat="net_optik_trim", is_1j=True):
    """4 скульптурные дверные карты v3.0.0 с перфорированными динамиками, блоком ЭСП и хром-ручками."""
    for tag, side, is_front in [("Door_FL", -1, True), ("Door_FR", 1, True),
                                ("Door_RL", -1, False), ("Door_RR", 1, False)]:
        piv_emp = door_pivots.get(tag)
        if piv_emp is None:
            continue
        pv = piv_emp.matrix_world.translation.copy()
        dname = f"V300_DoorCard_{tag[-2:]}"

        if is_front:
            y_f = S.Y_DOOR_F_FRONT - 0.038
            y_r = S.Y_B_PILLAR + 0.036
        else:
            y_f = S.Y_B_PILLAR - 0.036
            y_r = S.Y_DOOR_R_REAR + 0.042

        # 1. Гладкая конформная основа карты (7x5, строго внутри двери — 0 пересечений!)
        ny, nz = 7, 5
        g_base = []
        for iz in range(nz):
            tz = iz / (nz - 1)
            row = []
            for iy in range(ny):
                ty = iy / (ny - 1)
                z_est = 0.285 + tz * (0.895 - 0.285)
                yr_eff = y_r
                if not is_front:
                    dz_a = z_est - S.TIRE_RADIUS
                    r_c = S.ARCH_RADIUS_R + 0.048
                    if abs(dz_a) < r_c:
                        yr_eff = max(y_r, S.Y_REAR_AXLE + math.sqrt(max(0.0, r_c * r_c - dz_a * dz_a)))
                y = y_f * (1.0 - ty) + yr_eff * ty
                z_top = BS.eval_z_belt(y) - 0.010
                z = 0.285 * (1.0 - tz) + z_top * tz
                x_out = BS.eval_body_side_x(y, z, include_wheel_flare=False)
                sculpt = 0.012 * math.sin(tz * math.pi) + (0.014 * ((tz - 0.84) / 0.16) if tz > 0.84 else 0.0)
                x_in = x_out - 0.082 - sculpt
                row.append(Vector((side * x_in, y, z)) - pv)
            g_base.append(row)
        finalize_mesh_obj(f"{dname}_Panel", build_grid_bm(g_base), "interior_dash_top",
                          col_doors, piv_emp, smooth=True, uv_scale=3.0, group="v300_door")

        # Тканевая центральная вставка
        g_fab = [[g_base[iz][iy] + Vector((-side * 0.005, 0.0, 0.0)) for iy in range(1, ny - 1)]
                 for iz in range(2, nz - 1)]
        finalize_mesh_obj(f"{dname}_Fabric", build_grid_bm(g_fab), "seat_center_fabric",
                          col_doors, piv_emp, smooth=True, uv_scale=3.5, group="v300_door")

        # 2. Скульптурный подлокотник-поручень + накладка Net Optik / Brushed Alu / Matte + блок кнопок ЭСП
        y_af = y_f - (0.16 if is_front else 0.12)
        y_ar = y_r + (0.13 if is_front else 0.19)
        y_ac = 0.5 * (y_af + y_ar)
        l_arm = max(0.26, abs(y_af - y_ar))
        z_arm = 0.578 if is_1j else 0.556
        x_arm = BS.eval_body_side_x(y_ac, z_arm, include_wheel_flare=False) - 0.112
        make_bevel_box(f"{dname}_Armrest", size=(0.052, l_arm, 0.042),
                       location=Vector((side * x_arm, y_ac, z_arm)) - pv, rotation=(0.03, 0.0, 0.0),
                       bevel=0.013, mat_name="black_leather", col=col_doors, parent=piv_emp, group="v300_door")
        make_bevel_box(f"{dname}_GrabTrim", size=(0.040, 0.205, 0.028),
                       location=Vector((side * (x_arm - 0.006), y_af - 0.095, z_arm + 0.026)) - pv,
                       rotation=(-0.10, 0.0, 0.0), bevel=0.008, mat_name=trim_mat,
                       col=col_doors, parent=piv_emp, group="v300_door")

        if is_front and side < 0:
            # Блок 4 стеклоподъёмников с красными иконками + джойстик электрозеркал!
            make_panel_with_front_uv(
                f"{dname}_WindowSwitches", size=(0.036, 0.138, 0.012),
                location=Vector((side * (x_arm - 0.006), y_af - 0.095, z_arm + 0.044)) - pv,
                rotation=(-0.10, 0.0, 0.0), mat_body="trim_black_matte", mat_face="door_switches_vw",
                col=col_doors, parent=piv_emp, inset_margin=0.001, face_axis="+Z", group="v300_door"
            )
            make_cyl(f"{dname}_MirrorJoystick", radius=0.010, depth=0.022, segments=12, axis="Z",
                     location=Vector((side * (x_arm - 0.006), y_af - 0.010, z_arm + 0.054)) - pv,
                     mat_name="trim_black_matte", col=col_doors, parent=piv_emp, group="v300_door")
        else:
            make_bevel_box(f"{dname}_WinBtn", size=(0.018, 0.030, 0.012),
                           location=Vector((side * (x_arm - 0.006), y_af - 0.095, z_arm + 0.042)) - pv,
                           bevel=0.002, mat_name="trim_black_matte", col=col_doors, parent=piv_emp, group="v300_door")

        # 3. Хромированная ручка открывания двери в утопленной чаше
        y_ih = y_f - (0.160 if is_front else 0.130)
        z_ih = 0.752 if is_1j else 0.728
        x_ih = BS.eval_body_side_x(y_ih, z_ih, include_wheel_flare=False) - 0.096
        make_bevel_box(f"{dname}_HandleCup", size=(0.020, 0.116, 0.052),
                       location=Vector((side * x_ih, y_ih, z_ih)) - pv, bevel=0.005,
                       mat_name="trim_black_matte", col=col_doors, parent=piv_emp, group="v300_door")
        make_bevel_box(f"{dname}_HandleChrome", size=(0.013, 0.088, 0.017),
                       location=Vector((side * (x_ih - 0.010), y_ih, z_ih)) - pv, bevel=0.004,
                       mat_name="chrome", col=col_doors, parent=piv_emp, group="v300_door")

        # 4. Карман карты + ПЕРФОРИРОВАННАЯ СЕТКА ДИНАМИКА 165 мм (текстура + RGB нормаль!) + красный катафот!
        y_pk = 0.5 * (y_f + y_r) - (0.04 if is_front else -0.02)
        x_pk = BS.eval_body_side_x(y_pk, 0.355, include_wheel_flare=False) - 0.112
        make_bevel_box(f"{dname}_MapPocket", size=(0.050, l_arm * 0.90, 0.108),
                       location=Vector((side * x_pk, y_pk, 0.355)) - pv, bevel=0.009,
                       mat_name="interior_grey_plastic", col=col_doors, parent=piv_emp, group="v300_door")

        y_spk = y_f - (0.148 if is_front else 0.128)
        x_spk = BS.eval_body_side_x(y_spk, 0.382, include_wheel_flare=False) - 0.100
        make_ring(f"{dname}_SpkRing", r_out=0.078, r_in=0.069, depth=0.014, segments=20, axis="X",
                  location=Vector((side * (x_spk - 0.004), y_spk, 0.382)) - pv,
                  mat_name="trim_black_matte", col=col_doors, parent=piv_emp, group="v300_door")
        make_cyl(f"{dname}_SpkMesh", radius=0.070, depth=0.010, segments=20, axis="X",
                 location=Vector((side * (x_spk - 0.002), y_spk, 0.382)) - pv,
                 mat_name="speaker_grille_v300", col=col_doors, parent=piv_emp, uv_scale=8.0, group="v300_door")

        # Красный фонарь подсветки выхода — по заводу VW ставится только на ПЕРЕДНИЕ двери!
        if is_front:
            y_wl = y_r + 0.085
            x_wl = BS.eval_body_side_x(y_wl, 0.335, include_wheel_flare=False) - 0.102
            make_bevel_box(f"{dname}_ExitRedLight", size=(0.010, 0.062, 0.020),
                           location=Vector((side * x_wl, y_wl, 0.335)) - pv, bevel=0.002,
                           mat_name="door_warning_red", col=col_doors, parent=piv_emp, group="v300_door")


# ============================================================================
# ИНТЕРЬЕР VW 1J (GOLF IV VARIANT 1999 & BORA 1J2 2000)
# ============================================================================
def build_interior_1j(car_tag, col_cabin, col_doors, root, door_pivots, S, BS):
    """Строит полный аутентичный салон VW Golf IV Variant (1J5) или VW Bora (1J2) v3.0.0."""
    is_bora = (car_tag == "bora")
    trim_mat = "bora_brushed_trim" if is_bora else "net_optik_trim"
    x_cl = -0.340

    # 1. Скульптурная мягкая верхняя накладка торпедо 1J с плавным двойным козырьком приборки
    nx, ny = 20, 8
    g_dash = []
    for iy in range(ny):
        ty = iy / (ny - 1)
        y = 0.872 - ty * (0.872 - 0.502)
        row = []
        for ix in range(nx):
            u = -1.0 + 2.0 * ix / (nx - 1)
            x = u * 0.695
            z = 0.866 - 0.032 * (ty ** 1.35) + 0.012 * (1.0 - u * u)
            if -0.56 < x < -0.12 and ty > 0.18:
                kh = math.sin(max(0.0, min(1.0, (x + 0.56) / 0.44)) * math.pi)
                z += 0.072 * (kh ** 0.78) * math.sin(min(1.0, (ty - 0.18) / 0.82) * math.pi * 0.68)
            row.append(Vector((x, y, z)))
        g_dash.append(row)
    finalize_mesh_obj("V300_Dash_UpperPad", build_grid_bm(g_dash), "interior_dash_top",
                      col_cabin, root, smooth=True, uv_scale=3.2, group="v300_int")

    # Передняя губа торпедо + нижние секции слева и справа + чёткий бардачок с рамкой и замком!
    make_bevel_box("V300_Dash_LowerL", size=(0.56, 0.30, 0.175), location=(-0.41, 0.678, 0.668),
                   bevel=0.014, mat_name="interior_dash_top", col=col_cabin, parent=root, group="v300_int")
    make_bevel_box("V300_Dash_LowerR", size=(0.56, 0.30, 0.195), location=(0.41, 0.678, 0.718),
                   bevel=0.014, mat_name="interior_dash_top", col=col_cabin, parent=root, group="v300_int")
    # Чёткая декоративная полоса над бардачком + бардачок с утопленным швом и хром-ручкой!
    make_bevel_box("V300_Dash_PassTrimStrip", size=(0.48, 0.022, 0.026),
                   location=(0.41, 0.514, 0.768), rotation=(-0.12, 0.0, 0.0), bevel=0.004,
                   mat_name=trim_mat, col=col_cabin, parent=root, group="v300_int")
    make_bevel_box("V300_Glovebox_Recess", size=(0.468, 0.020, 0.166),
                   location=(0.41, 0.534, 0.654), rotation=(-0.15, 0.0, 0.0),
                   mat_name="exhaust_inner", col=col_cabin, parent=root, smooth=False, group="v300_int")
    make_bevel_box("V300_Glovebox_Door", size=(0.454, 0.032, 0.154),
                   location=(0.41, 0.520, 0.654), rotation=(-0.15, 0.0, 0.0), bevel=0.008,
                   mat_name="interior_grey_plastic", col=col_cabin, parent=root, group="v300_int")
    make_bevel_box("V300_Glovebox_Latch", size=(0.076, 0.018, 0.022),
                   location=(0.26, 0.500, 0.706), rotation=(-0.15, 0.0, 0.0), bevel=0.004,
                   mat_name="chrome" if is_bora else "trim_black_matte",
                   col=col_cabin, parent=root, group="v300_int")

    # Боковые торцы торпедо + НАСТОЯЩИЕ 3D-дефлекторы слева и справа (у Bora — с подсветкой!)
    for side, tag in [(-1, "L"), (1, "R")]:
        make_bevel_box(f"V300_Dash_EndCap_{tag}", size=(0.020, 0.34, 0.215),
                       location=(side * 0.692, 0.68, 0.735), bevel=0.008,
                       mat_name="interior_dash_top", col=col_cabin, parent=root, group="v300_int")
        make_slatted_vent(f"V300_SideVent_{tag}", width=0.112, height=0.064, depth=0.032,
                          location=(side * 0.592, 0.512, 0.790), rotation=(-0.12, 0.0, 0.0),
                          n_slats=5, illuminated_bora=is_bora, col=col_cabin, parent=root, group="v300_int")

    # Поворотный Евро-переключатель света VW слева от руля с чёткими пиктограммами + крутилка!
    make_panel_with_front_uv("V300_HeadlightSwitch_Panel", size=(0.098, 0.022, 0.074),
                             location=(-0.585, 0.514, 0.695), rotation=(-0.12, 0.0, 0.0),
                             mat_body="trim_black_matte", mat_face="headlight_switch_vw",
                             col=col_cabin, parent=root, inset_margin=0.001, face_axis="-Y", group="v300_int")
    make_cyl("V300_HeadlightSwitch_Knob", radius=0.019, depth=0.024, segments=18, axis="Y",
             location=(-0.602, 0.496, 0.692), rotation=(-0.12, 0.0, 0.0), bevel=0.003,
             mat_name="trim_black_matte", col=col_cabin, parent=root, group="v300_int")
    make_bevel_box("V300_HeadlightSwitch_Bar", size=(0.006, 0.012, 0.034),
                   location=(-0.602, 0.484, 0.692), rotation=(-0.12, 0.0, 0.0),
                   mat_name="interior_grey_plastic", col=col_cabin, parent=root, smooth=False, group="v300_int")

    # 2. КУЛЬТОВАЯ СИНЕ-КРАСНАЯ ПРИБОРНАЯ ПАНЕЛЬ 1J (4 ГЛАДКИХ ХРОМИРОВАННЫХ КОЛОДЦА + ЧЁТКИЙ ЦИФЕРБЛАТ!)
    make_bevel_box("V300_Cluster_HoodBox", size=(0.338, 0.068, 0.138),
                   location=(x_cl, 0.538, 0.808), bevel=0.010,
                   mat_name="trim_black_matte", col=col_cabin, parent=root, group="v300_int")
    make_bevel_box("V300_Cluster_TopVisor", size=(0.352, 0.114, 0.022),
                   location=(x_cl, 0.478, 0.880), rotation=(0.10, 0.0, 0.0), bevel=0.008,
                   mat_name="interior_dash_top", col=col_cabin, parent=root, group="v300_int")
    for dx_s, stag in [(-0.164, "L"), (0.164, "R")]:
        make_bevel_box(f"V300_Cluster_Side_{stag}", size=(0.018, 0.098, 0.132),
                       location=(x_cl + dx_s, 0.486, 0.808), bevel=0.006,
                       mat_name="interior_dash_top", col=col_cabin, parent=root, group="v300_int")
    make_panel_with_front_uv("V300_Cluster_Face", size=(0.305, 0.008, 0.114),
                             location=(x_cl, 0.498, 0.806), rotation=(-0.18, 0.0, 0.0),
                             mat_body="trim_black_matte", mat_face="gauge_cluster",
                             col=col_cabin, parent=root, inset_margin=0.0005, face_axis="-Y", group="v300_int")
    # 4 идеально круглых хромированных кольца приборки (24 сегмента, БЕЗ децимации!)
    for dx_r, rr, dz_r, rtag in [
        (-0.088, 0.0445, -0.001, "Tach"),
        ( 0.088, 0.0445, -0.001, "Speedo"),
        (-0.023, 0.0185,  0.026, "Temp"),
        ( 0.023, 0.0185,  0.026, "Fuel"),
    ]:
        make_ring(f"V300_Cluster_Ring_{rtag}", r_out=rr, r_in=rr - 0.0038, depth=0.014,
                  segments=24 if rr > 0.03 else 18, axis="Y",
                  location=(x_cl + dx_r, 0.487, 0.806 + dz_r), rotation=(-0.18, 0.0, 0.0),
                  mat_name="chrome", col=col_cabin, parent=root, group="v300_int")

    # 3. ЦЕНТРАЛЬНАЯ КОНСОЛЬ 1J (Bora illuminated vents vs Golf IV flush vents, Net Optik / Brushed Alu,
    #    выдвижной подстаканник, ряд кнопок с красной аварийкой, VW Gamma + CD, Climatronic!)
    make_bevel_box("V300_CenterStack_Frame", size=(0.252, 0.068, 0.388),
                   location=(0.0, 0.506, 0.672), rotation=(-0.18, 0.0, 0.0), bevel=0.009,
                   mat_name=trim_mat, col=col_cabin, parent=root, group="v300_int")

    # Двойные центральные 3D-дефлекторы с ламелями (на Bora — фирменные подсвеченные Bora flush vents!)
    for dx_v, vtag in [(-0.056, "L"), (0.056, "R")]:
        make_slatted_vent(f"V300_CenterVent_{vtag}", width=0.104, height=0.064, depth=0.030,
                          location=(dx_v, 0.492, 0.822), rotation=(-0.18, 0.0, 0.0),
                          n_slats=5, illuminated_bora=is_bora, col=col_cabin, parent=root, group="v300_int")

    # Слот выдвижного подстаканника 1J + ряд кнопок (ESP, Подогрев, Аварийка, Обогрев стекла)
    make_bevel_box("V300_Cupholder_SlotFace", size=(0.198, 0.018, 0.020),
                   location=(0.0, 0.480, 0.774), rotation=(-0.18, 0.0, 0.0), bevel=0.002,
                   mat_name="trim_black_matte", col=col_cabin, parent=root, group="v300_int")
    make_panel_with_front_uv("V300_UpperSwitches_1J", size=(0.200, 0.020, 0.032),
                             location=(0.0, 0.474, 0.742), rotation=(-0.18, 0.0, 0.0),
                             mat_body="trim_black_matte", mat_face="upper_switches_1j",
                             col=col_cabin, parent=root, inset_margin=0.001, face_axis="-Y", group="v300_int")

    # VW Gamma V + 1-DIN VW CD Player (чёткий синий LCD + красные кнопки + 2 3D-крутилки!)
    make_panel_with_front_uv("V300_Radio_GammaCD", size=(0.198, 0.022, 0.104),
                             location=(0.0, 0.464, 0.668), rotation=(-0.18, 0.0, 0.0),
                             mat_body="trim_black_matte", mat_face="gamma_radio",
                             col=col_cabin, parent=root, inset_margin=0.001, face_axis="-Y", group="v300_int")
    for rx_k, ktag in [(-0.080, "Vol"), (0.080, "Tune")]:
        make_cyl(f"V300_GammaKnob_{ktag}", radius=0.0085, depth=0.012, segments=14, axis="Y",
                 location=(rx_k, 0.448, 0.646), rotation=(-0.18, 0.0, 0.0),
                 mat_name="trim_black_matte", col=col_cabin, parent=root, group="v300_int")

    # VW Climatronic (синий LCD 21.5°C AUTO + красные кнопки)
    make_panel_with_front_uv("V300_Climatronic_1J", size=(0.196, 0.024, 0.064),
                             location=(0.0, 0.448, 0.578), rotation=(-0.18, 0.0, 0.0),
                             mat_body="trim_black_matte", mat_face="climatronic_screen",
                             col=col_cabin, parent=root, inset_margin=0.001, face_axis="-Y", group="v300_int")

    # Нижняя пепельница с крышкой Net Optik / Brushed Alu
    make_bevel_box("V300_Ashtray_Lid", size=(0.175, 0.055, 0.028),
                   location=(0.0, 0.422, 0.512), rotation=(-0.55, 0.0, 0.0), bevel=0.005,
                   mat_name=trim_mat, col=col_cabin, parent=root, group="v300_int")

    # 4. П-образный нижний тоннель + 5-МКПП + ручник + подлокотник с крышкой
    g_tun = []
    for iy in range(8):
        y = 0.52 - iy * (0.52 - (-0.42)) / 7.0
        zfl = BS.eval_floorpan_z(0.115, y) + 0.036
        ztop = 0.446 if y > 0.10 else 0.426
        g_tun.append([Vector((-0.120, y, zfl)), Vector((-0.106, y, ztop)),
                      Vector((0.106, y, ztop)), Vector((0.120, y, zfl))])
    finalize_mesh_obj("V300_CenterTunnel", build_grid_bm(g_tun), "interior_grey_plastic",
                      col_cabin, root, smooth=True, uv_scale=3.0, group="v300_int")

    _build_shifter_and_handbrake(col_cabin, root, y_sh=0.255, z_top=0.448,
                                 y_hb=0.035, z_hb=0.432, is_1j=True, trim_mat=trim_mat)

    # Центральный подлокотник 1J с мягкой кожаной крышкой и стойкой
    make_bevel_box("V300_Armrest_Pedestal", size=(0.132, 0.165, 0.108),
                   location=(0.0, -0.295, 0.472), bevel=0.008,
                   mat_name="interior_grey_plastic", col=col_cabin, parent=root, group="v300_int")
    make_bevel_box("V300_Armrest_Box", size=(0.156, 0.305, 0.088),
                   location=(0.0, -0.245, 0.548), bevel=0.016,
                   mat_name="interior_dash_top", col=col_cabin, parent=root, group="v300_int")
    make_bevel_box("V300_Armrest_LeatherLid", size=(0.152, 0.298, 0.030),
                   location=(0.0, -0.245, 0.594), bevel=0.010,
                   mat_name="black_leather", col=col_cabin, parent=root, group="v300_int")

    # 5. Кожух рулевой колонки + подрулевые переключатели (руль остаётся нетронутым!)
    col_tilt = math.radians(-22.0)
    make_bevel_box("V300_SteeringColumn_Shroud", size=(0.106, 0.215, 0.095),
                   location=(x_cl, 0.440, 0.745), rotation=(col_tilt, 0.0, 0.0), bevel=0.014,
                   mat_name="trim_black_matte", col=col_cabin, parent=root, group="v300_int")
    for side_s, stag in [(-1, "Turn"), (1, "Wiper")]:
        make_tube(f"V300_Stalk_{stag}",
                  [(x_cl + side_s * 0.048, 0.395, 0.768), (x_cl + side_s * 0.145, 0.388, 0.790)],
                  radius=0.007, segments=8, mat_name="trim_black_matte", col=col_cabin, parent=root, group="v300_int")

    # 6. Педали, ковёр, кресла, потолок, зеркало, дверные карты и багажник!
    _build_pedals_and_mats(col_cabin, root, BS, -0.465, -0.365, -0.260, 0.720, 0.365, -0.585, is_1j=True)
    _build_seats_v300(col_cabin, root, BS, S, is_1j=True)

    y_hl_rear = -1.98 if car_tag == "golf4v" else -0.84
    _build_headliner_visors_mirror(col_cabin, root, BS, y_front=0.215, y_rear=y_hl_rear,
                                   y_sun_f=0.062, y_sun_r=-0.362, y_mir=0.258, z_mir=1.298, is_1j=True)
    _build_door_cards_v300(col_doors, door_pivots, S, BS, trim_mat=trim_mat, is_1j=True)

    # Задняя полка (Bora седан) или шторка/фальшпол багажника (Golf IV Variant)
    if car_tag == "golf4v":
        make_bevel_box("V300_Trunk_LoadFloor", size=(1.04, 1.02, 0.020),
                       location=(0.0, -1.53, 0.542), bevel=0.004,
                       mat_name="trunk_carpet", col=col_cabin, parent=root, group="v300_int")
        make_bevel_box("V300_Trunk_CargoCover", size=(1.14, 0.44, 0.016),
                       location=(0.0, -1.26, 0.916), bevel=0.004,
                       mat_name="seat_bolster_dark", col=col_cabin, parent=root, group="v300_int")
        for side, tag in [(-1, "L"), (1, "R")]:
            make_bevel_box(f"V300_Trunk_SideWall_{tag}", size=(0.095, 0.92, 0.365),
                           location=(side * 0.575, -1.50, 0.730), bevel=0.012,
                           mat_name="trunk_carpet", col=col_cabin, parent=root, group="v300_int")
    else:
        # Седан Bora: задняя полка с 3-м стоп-сигналом и решётками динамиков
        make_bevel_box("V300_Bora_ParcelShelf", size=(1.22, 0.48, 0.022),
                       location=(0.0, -1.26, 0.912), bevel=0.005,
                       mat_name="trunk_carpet", col=col_cabin, parent=root, group="v300_int")
        make_bevel_box("V300_Bora_ThirdBrake", size=(0.24, 0.042, 0.026),
                       location=(0.0, -1.44, 0.935), bevel=0.004,
                       mat_name="door_warning_red", col=col_cabin, parent=root, group="v300_int")


# ============================================================================
# ИНТЕРЬЕР VW POLO III FACELIFT (6N2, 2000) — АУТЕНТИЧНЫЙ РЕСТАЙЛИНГ 6N2!
# ============================================================================
def build_interior_polo6n2(col_cabin, col_doors, root, door_pivots, S, BS):
    """
    Аутентичный интерьер рестайлинга VW Polo III (6N2, 2000):
    - Округлая рестайлинговая панель с двумя глубокими круглыми колодцами-козырьками (стиль Lupo/6N2)
      и хромированными кольцами вокруг сине-красных шкал;
    - Двойные 3D-дефлекторы с ламелями + яркая ТРЕУГОЛЬНАЯ КРАСНАЯ кнопка аварийки 6N2;
    - Штатная 1-DIN магнитола VW Beta V (синий LCD + красные кнопки) + ниша-полочка 1-DIN;
    - 3 РЕАЛЬНЫЕ 3D-КРУТИЛКИ климата/печки 6N2 (температура, вентилятор 0-1-2-3-4, обдув + A/C);
    - Поворотный переключатель фар, 5-МКПП с кожаным чехлом и схемой R135/24, ребристые педали,
      дверные карты с перфорированными динамиками, кресла + 5 подголовников на штырях,
      потолок + плафон + убранные козырьки + раздельные Interior_Mirror_Housing / Glass!
    """
    dy = -0.175
    x_cl = -0.315

    # 1. Округлая мягкая верхняя накладка торпедо Polo 6N2
    nx, ny = 20, 8
    g_dash = []
    for iy in range(ny):
        ty = iy / (ny - 1)
        y = (0.872 + dy) - ty * (0.872 - 0.502)
        row = []
        for ix in range(nx):
            u = -1.0 + 2.0 * ix / (nx - 1)
            x = u * 0.655
            z = 0.840 - 0.028 * (ty ** 1.35) + 0.012 * (1.0 - u * u)
            if -0.51 < x < -0.12 and ty > 0.16:
                kh = math.sin(max(0.0, min(1.0, (x + 0.51) / 0.39)) * math.pi)
                z += 0.068 * (kh ** 0.75) * math.sin(min(1.0, (ty - 0.16) / 0.84) * math.pi * 0.68)
            row.append(Vector((x, y, z)))
        g_dash.append(row)
    finalize_mesh_obj("V300_Dash6N2_UpperPad", build_grid_bm(g_dash), "interior_dash_top",
                      col_cabin, root, smooth=True, uv_scale=3.2, group="v300_int")

    make_bevel_box("V300_Dash6N2_LowerL", size=(0.52, 0.28, 0.165),
                   location=(-0.385, 0.678 + dy, 0.646), bevel=0.014,
                   mat_name="interior_dash_top", col=col_cabin, parent=root, group="v300_int")
    make_bevel_box("V300_Dash6N2_LowerR", size=(0.52, 0.28, 0.185),
                   location=(0.385, 0.678 + dy, 0.692), bevel=0.014,
                   mat_name="interior_dash_top", col=col_cabin, parent=root, group="v300_int")
    # Пассажирский бардачок с чётким контуром и ручкой
    make_bevel_box("V300_Glovebox6N2_Recess", size=(0.432, 0.018, 0.150),
                   location=(0.38, 0.548 + dy, 0.652), rotation=(-0.15, 0.0, 0.0),
                   mat_name="exhaust_inner", col=col_cabin, parent=root, smooth=False, group="v300_int")
    make_bevel_box("V300_Glovebox6N2_Door", size=(0.418, 0.030, 0.138),
                   location=(0.38, 0.535 + dy, 0.652), rotation=(-0.15, 0.0, 0.0), bevel=0.008,
                   mat_name="interior_grey_plastic", col=col_cabin, parent=root, group="v300_int")
    make_bevel_box("V300_Glovebox6N2_Handle", size=(0.072, 0.016, 0.020),
                   location=(0.24, 0.516 + dy, 0.698), rotation=(-0.15, 0.0, 0.0), bevel=0.004,
                   mat_name="trim_black_matte", col=col_cabin, parent=root, group="v300_int")

    for side, tag in [(-1, "L"), (1, "R")]:
        make_bevel_box(f"V300_Dash6N2_EndCap_{tag}", size=(0.020, 0.32, 0.205),
                       location=(side * 0.652, 0.68 + dy, 0.712), bevel=0.008,
                       mat_name="interior_dash_top", col=col_cabin, parent=root, group="v300_int")
        make_slatted_vent(f"V300_SideVent6N2_{tag}", width=0.100, height=0.058, depth=0.028,
                          location=(side * 0.558, 0.510 + dy, 0.765), rotation=(-0.12, 0.0, 0.0),
                          n_slats=5, illuminated_bora=False, col=col_cabin, parent=root, group="v300_int")

    # Евро-переключатель фар 6N2 слева от руля с пиктограммами + крутилка
    make_panel_with_front_uv("V300_HeadlightSwitch6N2_Panel", size=(0.092, 0.020, 0.068),
                             location=(-0.548, 0.514 + dy, 0.672), rotation=(-0.12, 0.0, 0.0),
                             mat_body="trim_black_matte", mat_face="headlight_switch_vw",
                             col=col_cabin, parent=root, inset_margin=0.001, face_axis="-Y", group="v300_int")
    make_cyl("V300_HeadlightSwitch6N2_Knob", radius=0.017, depth=0.022, segments=16, axis="Y",
             location=(-0.562, 0.498 + dy, 0.670), rotation=(-0.12, 0.0, 0.0), bevel=0.003,
             mat_name="trim_black_matte", col=col_cabin, parent=root, group="v300_int")

    # 2. КУЛЬТОВАЯ ДВУХКОЛОДЕЦНАЯ ПРИБОРКА POLO 6N2 (СТИЛЬ LUPO/GOLF4 + ХРОМИРОВАННЫЕ ОБОДКИ!)
    make_bevel_box("V300_Cluster6N2_Back", size=(0.318, 0.058, 0.130),
                   location=(x_cl, 0.538 + dy, 0.782), bevel=0.008,
                   mat_name="trim_black_matte", col=col_cabin, parent=root, group="v300_int")
    for dx_pod, ptag in [(-0.088, "Tach"), (0.088, "Speedo")]:
        make_ring(f"V300_Cluster6N2_Pod_{ptag}", r_out=0.059, r_in=0.0475, depth=0.058,
                  segments=26, axis="Y", location=(x_cl + dx_pod, 0.480 + dy, 0.780),
                  rotation=(-0.16, 0.0, 0.0), mat_name="interior_dash_top",
                  col=col_cabin, parent=root, group="v300_int")
        make_ring(f"V300_Cluster6N2_ChromeRing_{ptag}", r_out=0.0515, r_in=0.0462, depth=0.010,
                  segments=26, axis="Y", location=(x_cl + dx_pod, 0.451 + dy, 0.784),
                  rotation=(-0.16, 0.0, 0.0), mat_name="chrome",
                  col=col_cabin, parent=root, group="v300_int")
    make_bevel_box("V300_Cluster6N2_Bridge", size=(0.140, 0.084, 0.022),
                   location=(x_cl, 0.486 + dy, 0.834), rotation=(0.08, 0.0, 0.0), bevel=0.008,
                   mat_name="interior_dash_top", col=col_cabin, parent=root, group="v300_int")
    make_panel_with_front_uv("V300_Cluster6N2_Face", size=(0.288, 0.008, 0.108),
                             location=(x_cl, 0.498 + dy, 0.780), rotation=(-0.18, 0.0, 0.0),
                             mat_body="trim_black_matte", mat_face="gauge_cluster",
                             col=col_cabin, parent=root, inset_margin=0.0005, face_axis="-Y", group="v300_int")

    # 3. ЦЕНТРАЛЬНАЯ КОНСОЛЬ POLO 6N2: дефлекторы, ТРЕУГОЛЬНАЯ АВАРИЙКА, VW Beta V, ниша + 3 КРУТИЛКИ КЛИМАТА!
    make_bevel_box("V300_CenterStack6N2_Frame", size=(0.236, 0.064, 0.365),
                   location=(0.0, 0.506 + dy, 0.652), rotation=(-0.18, 0.0, 0.0), bevel=0.009,
                   mat_name="interior_grey_plastic", col=col_cabin, parent=root, group="v300_int")

    # Верхние двойные дефлекторы 6N2 с реальными ламелями
    for dx_v, vtag in [(-0.052, "L"), (0.052, "R")]:
        make_slatted_vent(f"V300_CenterVent6N2_{vtag}", width=0.096, height=0.058, depth=0.028,
                          location=(dx_v, 0.492 + dy, 0.794), rotation=(-0.18, 0.0, 0.0),
                          n_slats=5, illuminated_bora=False, col=col_cabin, parent=root, group="v300_int")

    # Фирменная ТРЕУГОЛЬНАЯ красная кнопка аварийной сигнализации Polo 6N2 между кнопками обогрева!
    make_bevel_box("V300_SwitchBar6N2", size=(0.192, 0.020, 0.030),
                   location=(0.0, 0.478 + dy, 0.742), rotation=(-0.18, 0.0, 0.0), bevel=0.003,
                   mat_name="trim_black_matte", col=col_cabin, parent=root, group="v300_int")
    # 3D-треугольник аварийки 6N2!
    bm_tri = bmesh.new()
    v1 = bm_tri.verts.new((-0.020, 0.0, -0.011))
    v2 = bm_tri.verts.new(( 0.020, 0.0, -0.011))
    v3 = bm_tri.verts.new(( 0.000, 0.0,  0.014))
    v4 = bm_tri.verts.new((-0.018, -0.010, -0.009))
    v5 = bm_tri.verts.new(( 0.018, -0.010, -0.009))
    v6 = bm_tri.verts.new(( 0.000, -0.010,  0.012))
    bm_tri.faces.new((v1, v2, v3))
    bm_tri.faces.new((v4, v6, v5))
    bm_tri.faces.new((v1, v4, v5, v2))
    bm_tri.faces.new((v2, v5, v6, v3))
    bm_tri.faces.new((v3, v6, v4, v1))
    finalize_mesh_obj("V300_HazardTriangle6N2", bm_tri, "hazard_red_cap", col_cabin, root,
                      location=(0.0, 0.468 + dy, 0.742), rotation=(-0.18, 0.0, 0.0),
                      smooth=False, uv_scale=4.0, group="v300_int")
    # Белый треугольный символ поверх красной кнопки
    make_bevel_box("V300_DefrostBtn6N2", size=(0.032, 0.012, 0.020),
                   location=(0.056, 0.468 + dy, 0.742), rotation=(-0.18, 0.0, 0.0), bevel=0.002,
                   mat_name="interior_dash_top", col=col_cabin, parent=root, group="v300_int")

    # 1-DIN VW Beta V (синий дисплей + красные кнопки) + 1-DIN вещевая ниша под ней!
    make_panel_with_front_uv("V300_Radio_Beta6N2", size=(0.190, 0.022, 0.062),
                             location=(0.0, 0.468 + dy, 0.688), rotation=(-0.18, 0.0, 0.0),
                             mat_body="trim_black_matte", mat_face="polo6n2_beta",
                             col=col_cabin, parent=root, inset_margin=0.001, face_axis="-Y", group="v300_int")
    # 1-DIN вещевая полочка 6N2 (глубокий карман между радио и крутилками!)
    make_bevel_box("V300_Cubby6N2_Back", size=(0.184, 0.008, 0.034),
                   location=(0.0, 0.486 + dy, 0.634), rotation=(-0.18, 0.0, 0.0),
                   mat_name="exhaust_inner", col=col_cabin, parent=root, smooth=False, group="v300_int")
    make_bevel_box("V300_Cubby6N2_Shelf", size=(0.188, 0.038, 0.006),
                   location=(0.0, 0.468 + dy, 0.616), rotation=(-0.18, 0.0, 0.0),
                   mat_name="trim_black_matte", col=col_cabin, parent=root, smooth=False, group="v300_int")

    # АУТЕНТИЧНЫЙ БЛОК КЛИМАТА POLO 6N2: панель со шкалами + 3 РЕАЛЬНЫЕ 3D-КРУТИЛКИ!
    make_panel_with_front_uv("V300_HVAC6N2_Panel", size=(0.190, 0.022, 0.072),
                             location=(0.0, 0.450 + dy, 0.556), rotation=(-0.18, 0.0, 0.0),
                             mat_body="trim_black_matte", mat_face="polo6n2_hvac_rotary",
                             col=col_cabin, parent=root, inset_margin=0.001, face_axis="-Y", group="v300_int")
    rot_cs = Euler((-0.18, 0.0, 0.0)).to_matrix()
    p_hvac = Vector((0.0, 0.450 + dy, 0.556))
    for kx, ktag, krot_y in [(-0.060, "Temp", 0.45), (0.0, "Fan", -0.35), (0.060, "Air", 0.20)]:
        k_loc = p_hvac + (rot_cs @ Vector((kx, -0.017, 0.003)))
        make_cyl(f"V300_HVAC6N2_Dial_{ktag}", radius=0.0145, depth=0.018, segments=16, axis="Y",
                 location=k_loc, rotation=(-0.18, 0.0, 0.0), bevel=0.003,
                 mat_name="trim_black_matte", col=col_cabin, parent=root, group="v300_int")
        # Характерная продольная гребёнка-указатель на каждой крутилке VW 6N2!
        make_bevel_box(f"V300_HVAC6N2_Bar_{ktag}", size=(0.0055, 0.014, 0.026),
                       location=p_hvac + (rot_cs @ Vector((kx, -0.025, 0.003))),
                       rotation=(-0.18, krot_y, 0.0), bevel=0.0015,
                       mat_name="interior_grey_plastic", col=col_cabin, parent=root, group="v300_int")
        # Красный светящийся кончик указателя
        make_bevel_box(f"V300_HVAC6N2_RedTip_{ktag}", size=(0.0035, 0.004, 0.007),
                       location=p_hvac + (rot_cs @ Vector((kx, -0.032, 0.010))),
                       rotation=(-0.18, krot_y, 0.0),
                       mat_name="red_backlight_led", col=col_cabin, parent=root, smooth=False, group="v300_int")

    # 4. Центральный тоннель 6N2 + 5-МКПП + ручник
    g_tun = []
    for iy in range(8):
        y = 0.36 - iy * (0.36 - (-0.54)) / 7.0
        zfl = BS.eval_floorpan_z(0.105, y) + 0.036
        ztop = 0.416 if y > -0.05 else 0.398
        g_tun.append([Vector((-0.108, y, zfl)), Vector((-0.096, y, ztop)),
                      Vector((0.096, y, ztop)), Vector((0.108, y, zfl))])
    finalize_mesh_obj("V300_CenterTunnel6N2", build_grid_bm(g_tun), "interior_grey_plastic",
                      col_cabin, root, smooth=True, uv_scale=3.0, group="v300_int")

    _build_shifter_and_handbrake(col_cabin, root, y_sh=0.115, z_top=0.418,
                                 y_hb=-0.100, z_hb=0.402, is_1j=False, trim_mat="trim_black_matte")

    # 5. Кожух рулевой колонки + подрулевые (руль нетронут!)
    col_tilt = math.radians(-22.0)
    make_bevel_box("V300_SteeringColumn6N2_Shroud", size=(0.098, 0.200, 0.090),
                   location=(x_cl, 0.440 + dy, 0.720), rotation=(col_tilt, 0.0, 0.0), bevel=0.012,
                   mat_name="trim_black_matte", col=col_cabin, parent=root, group="v300_int")
    for side_s, stag in [(-1, "Turn"), (1, "Wiper")]:
        make_tube(f"V300_Stalk6N2_{stag}",
                  [(x_cl + side_s * 0.044, 0.395 + dy, 0.742), (x_cl + side_s * 0.135, 0.388 + dy, 0.764)],
                  radius=0.0065, segments=8, mat_name="trim_black_matte", col=col_cabin, parent=root, group="v300_int")

    # 6. Педали, ковёр, кресла, потолок + зеркало, дверные карты и полка хэтчбека!
    _build_pedals_and_mats(col_cabin, root, BS, -0.435, -0.340, -0.242, 0.550, 0.352, -0.545, is_1j=False)
    _build_seats_v300(col_cabin, root, BS, S, is_1j=False)
    _build_headliner_visors_mirror(col_cabin, root, BS, y_front=0.145, y_rear=-1.48,
                                   y_sun_f=0.005, y_sun_r=-0.385, y_mir=0.188, z_mir=1.268, is_1j=False)
    _build_door_cards_v300(col_doors, door_pivots, S, BS, trim_mat="interior_grey_plastic", is_1j=False)

    # Съёмная задняя полка хэтчбека Polo 6N2 + пол багажника
    make_bevel_box("V300_Polo6N2_ParcelShelf", size=(1.08, 0.48, 0.018),
                   location=(0.0, -1.36, 0.855), bevel=0.004,
                   mat_name="trunk_carpet", col=col_cabin, parent=root, group="v300_int")
    make_bevel_box("V300_Polo6N2_TrunkFloor", size=(1.02, 0.56, 0.018),
                   location=(0.0, -1.42, 0.432), bevel=0.004,
                   mat_name="trunk_carpet", col=col_cabin, parent=root, group="v300_int")
