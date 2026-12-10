# -*- coding: utf-8 -*-
"""
Построение высокорасположенного крыла размахом 10.60 м (аэродинамический профиль NACA 2412
с V-углом 1.8° и сужением к законцовкам), 2 диагональных каплевидных подкосов крыла,
шарнирных закрылков (Flaps 30° по open_door_RL) и элеронов (open_door_RR),
навигационных огней АНО + стробов, посадочно-рулёжной фары в левом крыле, трубки Пито,
регистрации D-EDSM под левым крылом, а также стреловидного хвостового оперения
(вертикальный киль NACA 0012 + форкиль + красный маяк Z=2.65 м + руль направления
с белым хвостовым огнём по steer_angle_deg + горизонтальный стабилизатор + руль высоты
с триммером по open_door_RR).
"""

import math
import bmesh
from mathutils import Vector

import specs as S
from geom_utils import (
    get_or_create_collection,
    make_empty,
    naca_4digit_coords,
    make_loft_rings,
    make_box,
    make_beam,
    make_rod,
    make_cylinder,
    make_hollow_cylinder,
    make_sphere,
    make_uv_plate,
)


def _naca_section_points(x, le_y, chord, z_mid, m=0.02, p=0.40, t=0.12,
                         xc_start=0.0, xc_end=1.0, n_half=14, incidence_deg=1.5):
    """
    Генерирует 3D-кольцо профиля NACA в плоскости постоянного X.
    В системе координат самолёта передняя кромка = +Y (le_y), задняя = le_y - chord.
    Поддерживает усечение [xc_start, xc_end] для кессона, закрылков и элеронов!
    """
    inc = math.radians(incidence_deg)
    ci, si = math.cos(inc), math.sin(inc)

    def eval_naca(xc):
        yt = 5.0 * t * (
            0.2969 * math.sqrt(max(xc, 0.0))
            - 0.1260 * xc
            - 0.3516 * xc * xc
            + 0.2843 * xc * xc * xc
            - 0.1036 * xc * xc * xc * xc
        )
        # Минимальная толщина кромки 0.004 чтобы не было вырожденного полигона на TE
        yt = max(yt, 0.0035)
        if m > 0.0 and p > 0.0:
            if xc < p:
                yc = (m / (p * p)) * (2.0 * p * xc - xc * xc)
            else:
                yc = (m / ((1.0 - p) ** 2)) * ((1.0 - 2.0 * p) + 2.0 * p * xc - xc * xc)
        else:
            yc = 0.0
        return yc + yt, yc - yt

    top_pts = []
    bot_pts = []
    for i in range(n_half + 1):
        beta = math.pi * i / n_half
        u = 0.5 * (1.0 - math.cos(beta))  # 0..1
        xc = xc_start + (xc_end - xc_start) * u
        zu, zl = eval_naca(xc)
        # Если это носок руля/закрылка (xc_start > 0), слегка скругляем переднюю кромку!
        if xc_start > 0.05 and u < 0.12:
            s_round = math.sqrt(max(u / 0.12, 0.02))
            z_avg = 0.5 * (zu + zl)
            zu = z_avg + (zu - z_avg) * s_round
            zl = z_avg + (zl - z_avg) * s_round
        for arr, zc in ((top_pts, zu), (bot_pts, zl)):
            # Поворот на угол установки крыла вокруг 25% хорды
            dx_c = (xc - 0.25) * chord
            dz_c = zc * chord
            dy_rot = -(dx_c * ci + dz_c * si)  # вперёд = +Y (xc=0 -> dx_c=-0.25c -> dy=+0.25c)
            dz_rot = (-dx_c * si + dz_c * ci)
            py = (le_y - 0.25 * chord) + dy_rot
            pz = z_mid + dz_rot
            arr.append((x, py, pz))

    ring = list(reversed(top_pts)) + bot_pts[1:-1]
    return ring


def _build_main_wing_and_controls(root, col_wing, col_livery):
    """Строит центроплан, обе консоли крыла NACA 2412, законцовки, АНО, фару, Пито, подкосы, закрылки и элероны."""
    pivots = {}

    # 1. Центроплан над кабиной (полная хорда NACA 2412 от X = -0.64 до +0.64)
    xs_center = [-0.64, -0.45, -0.22, 0.0, 0.22, 0.45, 0.64]
    rings_center = [
        _naca_section_points(x, S.wing_le_y_at_x(abs(x)), S.wing_chord_at_x(abs(x)),
                             S.wing_z_at_x(abs(x)), xc_start=0.0, xc_end=1.0, n_half=14)
        for x in xs_center
    ]
    make_loft_rings("Wing_CenterSection", rings_center, closed_u=True, cap_start=True, cap_end=True,
                    mat_name="paint_polar_white", col=col_wing, parent=root, edge_split_deg=42.0)

    # 2. Левая и правая консоли крыла (кессон до 74% хорды на участке закрылков/элеронов + законцовка)
    for side, tag in ((-1, "L"), (1, "R")):
        # Основной кессон консоли от |X|=0.60 до |X|=5.02 (перекрывает центроплан на 4 см!)
        xs_main = [side * x for x in (0.60, 1.15, 1.80, S.WING_MID_X, 3.25, 4.10, 4.70, 5.02)]
        rings_main = []
        for x in xs_main:
            ax = abs(x)
            rings_main.append(_naca_section_points(
                x, S.wing_le_y_at_x(ax), S.wing_chord_at_x(ax), S.wing_z_at_x(ax),
                xc_start=0.0, xc_end=0.745, n_half=14
            ))
        if side < 0:
            rings_main.reverse()
        make_loft_rings(f"Wing_MainBox_{tag}", rings_main, closed_u=True, cap_start=True, cap_end=True,
                        mat_name="paint_polar_white", col=col_wing, parent=root, edge_split_deg=42.0)

        # Законцовочный блок (полная хорда от |X|=4.98 до |X|=5.30 с элегантным обтекаемым сужением!)
        xs_tip = [side * x for x in (4.98, 5.10, 5.20, 5.27, S.WING_HALF_SPAN)]
        rings_tip = []
        for idx, x in enumerate(xs_tip):
            ax = abs(x)
            ch = S.wing_chord_at_x(ax)
            le = S.wing_le_y_at_x(ax)
            zm = S.wing_z_at_x(ax)
            # Плавное закругление самой законцовки (дроп-тип высокоплана!)
            f_t = idx / (len(xs_tip) - 1)
            th_scale = math.sqrt(max(1.0 - 0.88 * (f_t ** 2.2), 0.14))
            ch_t = ch * (1.0 - 0.16 * (f_t ** 1.8))
            le_t = le - 0.08 * (f_t ** 1.8)
            rings_tip.append(_naca_section_points(
                x, le_t, ch_t, zm - 0.018 * (f_t ** 2),
                m=0.02 * th_scale, t=0.12 * th_scale,
                xc_start=0.0, xc_end=1.0, n_half=14
            ))
        if side < 0:
            rings_tip.reverse()
        make_loft_rings(f"Wing_TipFairing_{tag}", rings_tip, closed_u=True, cap_start=True, cap_end=True,
                        mat_name="paint_wingtip_blue", col=col_wing, parent=root, edge_split_deg=42.0)

        # Навигационные огни (АНО) и стробы на законцовке крыла!
        # Левое крыло (-X) = КРАСНЫЙ, Правое крыло (+X) = ЗЕЛЁНЫЙ!
        z_tip = S.wing_z_at_x(5.22)
        le_tip = S.wing_le_y_at_x(5.22)
        nav_mat = "nav_red" if side < 0 else "nav_green"
        make_box(f"Wing_NavLight_Housing_{tag}", size=(0.062, 0.145, 0.052),
                 location=(side * 5.238, le_tip - 0.14, z_tip + 0.005), bevel=0.012,
                 mat_name="aluminum_anodized", col=col_wing, parent=root)
        make_sphere(f"Wing_NavLight_Lens_{tag}", radius=0.026, scale=(1.05, 1.7, 0.85),
                    location=(side * 5.265, le_tip - 0.08, z_tip + 0.005),
                    mat_name=nav_mat, col=col_wing, parent=root)
        make_sphere(f"Wing_StrobeLight_{tag}", radius=0.022, scale=(1.0, 1.3, 0.85),
                    location=(side * 5.266, le_tip - 0.18, z_tip + 0.005),
                    mat_name="nav_white", col=col_wing, parent=root)

        # Крышка топливного бака сверху крыла (красная авиационная пробка на |X| = 1.45!)
        z_cap = S.wing_z_at_x(1.45) + 0.128
        make_cylinder(f"Wing_FuelCap_Ring_{tag}", radius=0.044, depth=0.018, axis="Z",
                      location=(side * 1.45, S.WING_LE_Y - 0.42, z_cap),
                      mat_name="chrome", col=col_wing, parent=root)
        make_cylinder(f"Wing_FuelCap_Lid_{tag}", radius=0.036, depth=0.016, axis="Z",
                      location=(side * 1.45, S.WING_LE_Y - 0.42, z_cap + 0.010),
                      mat_name="paint_aviation_red", col=col_wing, parent=root)

        # Конформные акцентные полосы ливреи DriveSim Air сверху крыла (синяя + красная)
        for s_tag, mat_s, x0, x1 in (
            ("Blue", "paint_cobalt_blue", 4.35, 4.82),
            ("Red",  "paint_aviation_red", 4.18, 4.32),
        ):
            r_list = []
            for ax in (x0, x1):
                ch = S.wing_chord_at_x(ax)
                le = S.wing_le_y_at_x(ax)
                zm = S.wing_z_at_x(ax)
                ring_full = _naca_section_points(side * ax, le, ch, zm, xc_start=0.02, xc_end=0.73, n_half=10)
                # Расширяем на +3 мм по Z для идеального прилегания поверх обшивки крыла
                r_exp = [(px, py, pz + (0.004 if pz > zm else -0.004)) for (px, py, pz) in ring_full]
                r_list.append(r_exp)
            if side < 0:
                r_list.reverse()
            make_loft_rings(f"Livery_WingStripe_{s_tag}_{tag}", r_list, closed_u=True,
                            cap_start=True, cap_end=True, mat_name=mat_s, col=col_livery,
                            parent=root, edge_split_deg=42.0, box_uv_scale=0.0)

        # 3. ДИАГОНАЛЬНЫЙ КАПЛЕВИДНЫЙ ПОДКОС КРЫЛА (Wing Strut NACA 0024!)
        z_wing_under = S.wing_z_at_x(S.STRUT_TOP_X) - 0.055
        p_bot = Vector((side * S.STRUT_BOT_X, S.STRUT_BOT_Y, S.STRUT_BOT_Z))
        p_top = Vector((side * S.STRUT_TOP_X, S.STRUT_TOP_Y, z_wing_under + 0.040))
        strut_vec = p_top - p_bot
        strut_len = strut_vec.length
        strut_dir = strut_vec.normalized()
        # Локальный базис: ось вдоль подкоса, хорда вдоль Y (вперёд-назад), толщина перпендикулярно!
        axis_y = Vector((0.0, 1.0, 0.0))
        axis_n = strut_dir.cross(axis_y).normalized()
        # Профиль NACA 0024 для каплевидного сечения подкоса (хорда 115 мм, толщина 30 мм)
        prof_strut = naca_4digit_coords(m=0.0, p=0.0, t=0.26, n_half=8)
        rings_strut = []
        for s_frac in (0.0, 0.08, 0.50, 0.92, 1.0):
            center = p_bot + strut_vec * s_frac
            ring = []
            for (xc, zc) in prof_strut:
                pt = center + axis_y * ((0.40 - xc) * 0.115) + axis_n * (zc * 0.115)
                ring.append(pt)
            rings_strut.append(ring)
        make_loft_rings(f"Wing_Strut_{tag}", rings_strut, closed_u=True, cap_start=True, cap_end=True,
                        mat_name="paint_strut_white", col=col_wing, parent=root, edge_split_deg=45.0)
        # Обтекатели (fairings) верхнего и нижнего узлов крепления подкоса + швартовочное кольцо!
        make_box(f"Wing_StrutFairing_Bot_{tag}", size=(0.125, 0.210, 0.095),
                 location=(side * (S.STRUT_BOT_X + 0.025), S.STRUT_BOT_Y, S.STRUT_BOT_Z + 0.015),
                 bevel=0.026, mat_name="paint_polar_white_smooth", col=col_wing, parent=root)
        make_box(f"Wing_StrutFairing_Top_{tag}", size=(0.180, 0.230, 0.085),
                 location=(side * S.STRUT_TOP_X, S.STRUT_TOP_Y, z_wing_under + 0.015),
                 bevel=0.024, mat_name="paint_polar_white_smooth", col=col_wing, parent=root)
        # Швартовочное кольцо под крылом на узле подкоса (tie-down ring)
        make_hollow_cylinder(f"Wing_TieDownRing_{tag}", r_outer=0.028, r_inner=0.016, depth=0.012,
                             segments=18, axis="X",
                             location=(side * (S.STRUT_TOP_X + 0.06), S.STRUT_TOP_Y, z_wing_under - 0.042),
                             mat_name="forged_steel", col=col_wing, parent=root)

        # 4. ШАРНИРНЫЙ ЗАКРЫЛОК (Flap, |X| = 0.62 .. 2.66, выпуск вниз на 30° по open_door_RL!)
        # Ось шарнира вдоль заднего лонжерона крыла с учётом V-угла (1.8°)!
        x_fl_mid = 0.5 * (S.FLAP_X_IN + S.FLAP_X_OUT)
        y_fl_hinge = S.WING_LE_Y - 0.750 * S.WING_ROOT_CHORD  # ~ +0.650
        z_fl_hinge = S.wing_z_at_x(x_fl_mid) - 0.025
        # Поворот пивота вокруг Y на +side * dihedral чтобы локальная ось X шла строго вдоль шарнира!
        dih_rad = math.radians(S.WING_DIHEDRAL_D)
        piv_flap = make_empty(
            f"Pivot_Flap_{tag}",
            location=(side * x_fl_mid, y_fl_hinge, z_fl_hinge),
            rotation=(0.0, -side * dih_rad, 0.0),
            col=col_wing, parent=root, size=0.14
        )
        pivots[f"Flap_{tag}"] = piv_flap

        # Локальные координаты секции закрылка относительно piv_flap
        xs_fl = [side * x for x in (S.FLAP_X_IN, 1.30, 1.98, S.FLAP_X_OUT)]
        rings_fl = []
        for x in xs_fl:
            ax = abs(x)
            ch = S.wing_chord_at_x(ax)
            le = S.wing_le_y_at_x(ax)
            zm = S.wing_z_at_x(ax)
            ring_w = _naca_section_points(x, le, ch, zm, xc_start=0.735, xc_end=1.0, n_half=10)
            # Переводим в локальную систему piv_flap
            inv_m = piv_flap.matrix_world.inverted() if False else None
            # Ручное преобразование (location + rotation_y = -side * dih_rad)
            cy_r, sy_r = math.cos(side * dih_rad), math.sin(side * dih_rad)
            ring_loc = []
            for (px, py, pz) in ring_w:
                dx = px - side * x_fl_mid
                dy = py - y_fl_hinge
                dz = pz - z_fl_hinge
                # Обратный поворот around Y на +side * dih_rad:
                lx = dx * cy_r + dz * sy_r
                lz = -dx * sy_r + dz * cy_r
                ring_loc.append((lx, dy, lz))
            rings_fl.append(ring_loc)
        if side < 0:
            rings_fl.reverse()
        make_loft_rings(f"Wing_Flap_{tag}", rings_fl, closed_u=True, cap_start=True, cap_end=True,
                        mat_name="paint_polar_white", col=col_wing, parent=piv_flap, edge_split_deg=38.0)

        # 3 алюминиевых рельса/кронштейна выпуска закрылка (соединяют кессон крыла и закрылок!)
        for fx_abs in (0.78, 1.64, 2.52):
            zf = S.wing_z_at_x(fx_abs) - 0.036
            make_box(f"Wing_FlapTrack_{tag}_{fx_abs:.2f}", size=(0.024, 0.24, 0.055),
                     location=(side * fx_abs, y_fl_hinge - 0.02, zf), bevel=0.005,
                     mat_name="aluminum_anodized", col=col_wing, parent=root)
            # Ответный рычаг на самом закрылке (обеспечивает жёсткий контакт BVH в любой позе!)
            dx_loc = side * (fx_abs - x_fl_mid)
            make_box(f"Wing_FlapArm_{tag}_{fx_abs:.2f}", size=(0.020, 0.14, 0.044),
                     location=(dx_loc, 0.015, -0.014), bevel=0.004,
                     mat_name="aluminum_anodized", col=col_wing, parent=piv_flap)

        # 5. ШАРНИРНЫЙ ЭЛЕРОН (Aileron, |X| = 2.74 .. 4.98, отклонение по open_door_RR!)
        x_ai_in, x_ai_out = S.AILERON_X_IN, S.AILERON_X_OUT
        y_ai_in  = S.wing_le_y_at_x(x_ai_in)  - 0.750 * S.wing_chord_at_x(x_ai_in)
        y_ai_out = S.wing_le_y_at_x(x_ai_out) - 0.750 * S.wing_chord_at_x(x_ai_out)
        z_ai_in  = S.wing_z_at_x(x_ai_in)  - 0.015
        z_ai_out = S.wing_z_at_x(x_ai_out) - 0.015
        p_ai_mid = Vector((side * 0.5 * (x_ai_in + x_ai_out),
                           0.5 * (y_ai_in + y_ai_out),
                           0.5 * (z_ai_in + z_ai_out)))
        # Вычисляем точный вектор оси шарнира элерона (учитывает и сужение хорды, и V-угол!)
        sweep_ail = math.atan2(y_ai_out - y_ai_in, side * (x_ai_out - x_ai_in))
        piv_ail = make_empty(
            f"Pivot_Aileron_{tag}",
            location=p_ai_mid,
            rotation=(0.0, -side * dih_rad, sweep_ail),
            col=col_wing, parent=root, size=0.14
        )
        pivots[f"Aileron_{tag}"] = piv_ail

        # Матрица обратного преобразования из мира в локальные координаты piv_ail
        from mathutils import Euler
        rot_ail_mat = Euler((0.0, -side * dih_rad, sweep_ail), "XYZ").to_matrix()
        rot_ail_inv = rot_ail_mat.inverted()

        xs_ai = [side * x for x in (x_ai_in, 3.45, 4.22, x_ai_out)]
        rings_ai = []
        for x in xs_ai:
            ax = abs(x)
            ring_w = _naca_section_points(x, S.wing_le_y_at_x(ax), S.wing_chord_at_x(ax),
                                          S.wing_z_at_x(ax), xc_start=0.742, xc_end=1.0, n_half=10)
            rings_ai.append([rot_ail_inv @ (Vector(p) - p_ai_mid) for p in ring_w])
        if side < 0:
            rings_ai.reverse()
        make_loft_rings(f"Wing_Aileron_{tag}", rings_ai, closed_u=True, cap_start=True, cap_end=True,
                        mat_name="paint_polar_white", col=col_wing, parent=piv_ail, edge_split_deg=38.0)

        # 3 шарнирных кронштейна элерона (на крыле и на элероне -> жёсткий контакт BVH!)
        for ax_h in (2.92, 3.86, 4.78):
            yh = S.wing_le_y_at_x(ax_h) - 0.745 * S.wing_chord_at_x(ax_h)
            zh = S.wing_z_at_x(ax_h) - 0.018
            make_box(f"Wing_AileronHinge_Wing_{tag}_{ax_h:.2f}", size=(0.022, 0.14, 0.036),
                     location=(side * ax_h, yh + 0.02, zh), bevel=0.004,
                     mat_name="aluminum_anodized", col=col_wing, parent=root)
            loc_h = rot_ail_inv @ (Vector((side * ax_h, yh - 0.015, zh)) - p_ai_mid)
            make_box(f"Wing_AileronHinge_Leaf_{tag}_{ax_h:.2f}", size=(0.020, 0.09, 0.032),
                     location=loc_h, bevel=0.004,
                     mat_name="aluminum_anodized", col=col_wing, parent=piv_ail)

    # 6. ЭЛЕМЕНТЫ ЛЕВОГО КРЫЛА (-X): ПОСАДОЧНАЯ/РУЛЁЖНАЯ ФАРА, ТРУБКА ПИТО И РЕГИСТРАЦИЯ D-EDSM!
    # Посадочная и рулёжная 2-ламповая фара в передней кромке левого крыла (X = -1.92)
    z_ll = S.wing_z_at_x(1.92) + 0.012
    make_box("Wing_LandingLight_Bezel", size=(0.32, 0.085, 0.115),
             location=(-1.92, S.WING_LE_Y - 0.015, z_ll), bevel=0.014,
             mat_name="cockpit_dash_dark", col=col_wing, parent=root)
    for lx_off, ltag in ((-0.072, "Landing"), (+0.072, "Taxi")):
        make_cylinder(f"Wing_{ltag}Light_Refl", radius=0.044, depth=0.035, axis="Y",
                      location=(-1.92 + lx_off, S.WING_LE_Y + 0.005, z_ll),
                      mat_name="spinner_chrome", col=col_wing, parent=root)
        make_cylinder(f"Wing_{ltag}Light_Bulb", radius=0.022, depth=0.024, axis="Y",
                      location=(-1.92 + lx_off, S.WING_LE_Y + 0.018, z_ll),
                      mat_name="landing_bulb", col=col_wing, parent=root)
    make_box("Wing_LandingLight_Lens", size=(0.29, 0.016, 0.092),
             location=(-1.92, S.WING_LE_Y + 0.030, z_ll), bevel=0.006,
             mat_name="landing_light_lens", col=col_wing, parent=root)

    # Г-образная хромированная трубка Пито (Pitot Tube) под левым крылом (X = -2.28)!
    z_pitot_base = S.wing_z_at_x(2.28) - 0.045
    make_box("Pitot_MountPlate", size=(0.055, 0.085, 0.024),
             location=(-2.28, S.WING_LE_Y - 0.36, z_pitot_base), bevel=0.005,
             mat_name="aluminum_anodized", col=col_wing, parent=root)
    make_beam("Pitot_VerticalMast",
              (-2.28, S.WING_LE_Y - 0.36, z_pitot_base + 0.010),
              (-2.28, S.WING_LE_Y - 0.32, z_pitot_base - 0.165),
              width=0.014, height=0.034, bevel=0.004,
              mat_name="chrome", col=col_wing, parent=root)
    make_cylinder("Pitot_HorizontalProbe", radius=0.0085, r_top=0.0065, depth=0.26, axis="Y",
                  location=(-2.28, S.WING_LE_Y - 0.21, z_pitot_base - 0.165),
                  mat_name="chrome", col=col_wing, parent=root)

    # Крупный бортовой номер D-EDSM под левым крылом (точный знак V-угла +dihedral для -X -> все 6 букв чистые!)
    z_under_reg = S.wing_z_at_x(3.05) - 0.068
    make_uv_plate("Decal_UnderWing_DEDSM", width=2.25, height=0.58, thickness=0.012,
                  facing="-Z",
                  location=(-3.05, S.wing_le_y_at_x(3.05) - 0.56, z_under_reg),
                  rotation=(0.0, math.radians(+S.WING_DIHEDRAL_D), 0.0),
                  mat_name="decal_wing_reg", col=col_livery, parent=root, flip_x_override=True)

    return pivots


def _build_empennage(root, col_tail, col_livery):
    """
    Строит стреловидное хвостовое оперение (для 08_taillight.jpg, 02_rear34.jpg, 03_side_ortho.jpg!):
    - Вертикальный киль (NACA 0012) с форкилем (Dorsal Fin), ливреей и эмблемой DriveSim Air / D-EDSM;
    - Красный проблесковый маяк-антиколлизионный огонь на вершине киля (точно до Z = 2.650 м!);
    - Шарнирный руль направления (Rudder) с роговой компенсацией и белым хвостовым огнём (по steer_angle_deg!);
    - Горизонтальный стабилизатор (размах 3.18 м, NACA 0012);
    - Шарнирный руль высоты (Elevator) с отдельным триммером (по open_door_RR!).
    """
    pivots = {}

    def _vfin_ring(z, y_le, y_te, thick_ratio=0.115):
        """Горизонтальное сечение NACA 0012 для вертикального киля / руля направления."""
        ch = max(0.08, y_le - y_te)
        prof = naca_4digit_coords(m=0.0, p=0.0, t=thick_ratio, n_half=12)
        ring = []
        for (xc, zc) in prof:
            py = y_le - xc * ch
            px = zc * ch
            ring.append((px, py, z))
        return ring

    # 1. Стреловидный вертикальный киль + плавный форкиль (Dorsal Fin)
    # От Z = 1.18 (глубоко входит в хвостовую балку!) до Z = S.Z_FIN_TOP = 2.585
    fin_specs = [
        (1.180, -1.780, -3.410, 0.085),  # длинный форкиль
        (1.340, -2.180, -3.410, 0.105),
        (1.520, -2.520, -3.410, 0.115),
        (1.880, -2.840, -3.410, 0.115),
        (2.240, -3.100, -3.410, 0.115),
        (2.480, -3.260, -3.410, 0.112),
        (S.Z_FIN_TOP, -3.330, -3.410, 0.095),
    ]
    # Важно: для киля, усечённого до шарнира руля направления (Y = -3.410),
    # в верхней зоне Z = 2.48..2.585 киль чуть короче, чтобы освободить место для рога руля направления!
    rings_fin = []
    for (z, yle, yte, tr) in fin_specs:
        rings_fin.append(_vfin_ring(z, yle, yte, thick_ratio=tr))
    make_loft_rings("Empennage_VerticalFin", rings_fin, closed_u=True, cap_start=True, cap_end=True,
                    mat_name="paint_polar_white", col=col_tail, parent=root, edge_split_deg=42.0)

    # Полосы ливреи DriveSim Air вдоль передней кромки киля + чистая эмблема DriveSim Air / D-EDSM позади них!
    for side, tag in ((-1, "L"), (1, "R")):
        rings_fb = []
        for (z, yle) in [(1.36, -2.24), (1.70, -2.68), (2.02, -2.94), (2.34, -3.16)]:
            y0 = yle - 0.04
            y1 = yle - 0.24
            x_surf = 0.046
            rings_fb.append([
                (side * 0.010, y0, z),
                (side * (x_surf + 0.008), y0, z),
                (side * (x_surf + 0.008), y1, z),
                (side * 0.010, y1, z),
            ])
        make_loft_rings(f"Livery_FinStripe_Blue_{tag}", rings_fb, closed_u=True, cap_start=True, cap_end=True,
                        mat_name="paint_cobalt_blue", col=col_livery, parent=root, edge_split_deg=35.0, box_uv_scale=0.0)

        rings_fr = []
        for (z, yle) in [(1.36, -2.24), (1.70, -2.68), (2.02, -2.94), (2.34, -3.16)]:
            y0 = yle - 0.27
            y1 = yle - 0.34
            x_surf = 0.046
            rings_fr.append([
                (side * 0.010, y0, z),
                (side * (x_surf + 0.007), y0, z),
                (side * (x_surf + 0.007), y1, z),
                (side * 0.010, y1, z),
            ])
        make_loft_rings(f"Livery_FinStripe_Red_{tag}", rings_fr, closed_u=True, cap_start=True, cap_end=True,
                        mat_name="paint_aviation_red", col=col_livery, parent=root, edge_split_deg=35.0, box_uv_scale=0.0)

        # Чёткая эмблема DriveSim Air / DS / D-EDSM на свободной белой зоне киля/руля!
        make_uv_plate(
            f"Decal_TailFin_Emblem_{tag}", width=0.42, height=0.42, thickness=0.012,
            facing="-X" if side < 0 else "+X",
            location=(side * 0.056, -3.22, 1.80),
            mat_name="decal_tail_emblem", col=col_livery, parent=root,
        )

    # Законцовка киля (синяя крышка) + КРАСНЫЙ ПРОБЛЕСКОВЫЙ МАЯК наверху киля (Z_top = 2.650 м!)
    make_box("Empennage_FinTopCap", size=(0.088, 0.24, 0.042),
             location=(0.0, -3.37, S.Z_FIN_TOP + 0.002), bevel=0.016,
             mat_name="paint_wingtip_blue", col=col_tail, parent=root)
    make_cylinder("TailBeacon_Base", radius=0.032, depth=0.022, axis="Z",
                  location=(0.0, -3.36, S.Z_FIN_TOP + 0.024),
                  mat_name="aluminum_anodized", col=col_tail, parent=root)
    # Маяк: центр Z = 2.625, полувысота 0.025 -> точный верх ровно Z = 2.650 м!
    make_sphere("TailBeacon_RedDome", radius=0.025, scale=(1.05, 1.05, 1.05),
                location=(0.0, -3.36, 2.624),
                mat_name="beacon_red", col=col_tail, parent=root)

    # 2. ШАРНИРНЫЙ РУЛЬ НАПРАВЛЕНИЯ (Rudder, ось шарнира Y = -3.420, задняя кромка Y = -3.950!)
    piv_rud = make_empty("Pivot_Rudder", location=(0.0, S.Y_RUDDER_HINGE, 1.720),
                         col=col_tail, parent=root, size=0.14)
    pivots["Rudder"] = piv_rud

    rud_specs = [
        (1.120 - 1.720, +0.015, S.Y_RUDDER_TE - S.Y_RUDDER_HINGE + 0.08, 0.12),
        (1.420 - 1.720, +0.015, S.Y_RUDDER_TE - S.Y_RUDDER_HINGE,        0.13),
        (1.920 - 1.720, +0.015, S.Y_RUDDER_TE - S.Y_RUDDER_HINGE + 0.02, 0.13),
        (2.380 - 1.720, +0.015, S.Y_RUDDER_TE - S.Y_RUDDER_HINGE + 0.08, 0.12),
        (2.585 - 1.720, +0.075, S.Y_RUDDER_TE - S.Y_RUDDER_HINGE + 0.14, 0.11),  # роговая компенсация!
    ]
    rings_rud = [_vfin_ring(z, yle, yte, tr) for (z, yle, yte, tr) in rud_specs]
    make_loft_rings("Empennage_Rudder", rings_rud, closed_u=True, cap_start=True, cap_end=True,
                    mat_name="paint_polar_white", col=col_tail, parent=piv_rud, edge_split_deg=38.0)

    # Синяя верхушка руля направления + красный акцент (гармония с килем!)
    make_box("Empennage_Rudder_TopStripe", size=(0.056, 0.42, 0.095),
             location=(0.0, -0.18, 2.52 - 1.720), bevel=0.010,
             mat_name="paint_cobalt_blue", col=col_livery, parent=piv_rud)
    make_box("Empennage_Rudder_RedTrim", size=(0.058, 0.43, 0.032),
             location=(0.0, -0.19, 2.45 - 1.720), bevel=0.005,
             mat_name="paint_aviation_red", col=col_livery, parent=piv_rud)

    # 3 петли руля направления (на киле + на руле -> гарантированный BVH-контакт!)
    for hz in (1.36, 1.86, 2.34):
        make_cylinder(f"RudderHinge_{hz:.2f}", radius=0.012, depth=0.048, axis="Z",
                      location=(0.0, S.Y_RUDDER_HINGE, hz), mat_name="chrome", col=col_tail, parent=root)
        make_box(f"RudderHingeTab_{hz:.2f}", size=(0.022, 0.065, 0.028),
                 location=(0.0, 0.0, hz - 1.720), mat_name="aluminum_anodized", col=col_tail, parent=piv_rud)

    # БЕЛЫЙ ХВОСТОВОЙ НАВИГАЦИОННЫЙ ОГОНЬ сзади руля направления (для 08_taillight.jpg, точный край на Y = -3.950!)
    make_cylinder("TailNavLight_Housing", radius=0.021, depth=0.048, axis="Y",
                  location=(0.0, S.Y_RUDDER_TE - S.Y_RUDDER_HINGE + 0.048, 1.280 - 1.720),
                  mat_name="aluminum_anodized", col=col_tail, parent=piv_rud)
    make_sphere("TailNavLight_WhiteLens", radius=0.020, scale=(0.95, 1.30, 0.95),
                location=(0.0, S.Y_RUDDER_TE - S.Y_RUDDER_HINGE + 0.026, 1.280 - 1.720),
                mat_name="nav_white", col=col_tail, parent=piv_rud)

    # 3. ГОРИЗОНТАЛЬНЫЙ СТАБИЛИЗАТОР (размах 3.18 м, X = -1.59 .. +1.59, профиль NACA 0012!)
    xs_hs = [-S.HSTAB_HALF_SPAN, -1.42, -0.85, -0.20, 0.0, 0.20, 0.85, 1.42, S.HSTAB_HALF_SPAN]
    rings_hs = []
    for x in xs_hs:
        ax = abs(x)
        f = ax / S.HSTAB_HALF_SPAN
        y_le = S.Y_HSTAB_LE - 0.24 * (f ** 1.15)  # лёгкая стреловидность передней кромки
        ch_full = (y_le - S.Y_ELEV_TE)
        # Усекаем по шарниру руля высоты Y = -3.280 (кроме законцовок!)
        xc_cut = min(0.98, max(0.55, (y_le - S.Y_ELEV_HINGE) / max(ch_full, 0.1)))
        if ax > 1.48:
            xc_cut = 0.95
        rings_hs.append(_naca_section_points(
            x, y_le, ch_full, S.Z_HSTAB, m=0.0, p=0.0, t=0.11,
            xc_start=0.0, xc_end=xc_cut, n_half=10, incidence_deg=-1.0
        ))
    make_loft_rings("Empennage_HorizontalStab", rings_hs, closed_u=True, cap_start=True, cap_end=True,
                    mat_name="paint_polar_white", col=col_tail, parent=root, edge_split_deg=42.0)

    # Синие законцовки горизонтального стабилизатора
    for side, tag in ((-1, "L"), (1, "R")):
        make_box(f"Empennage_HStab_Tip_{tag}", size=(0.065, 0.56, 0.052),
                 location=(side * (S.HSTAB_HALF_SPAN - 0.02), -3.14, S.Z_HSTAB), bevel=0.022,
                 mat_name="paint_wingtip_blue", col=col_tail, parent=root)

    # 4. ШАРНИРНЫЙ РУЛЬ ВЫСОТЫ (Elevator) + ОТДЕЛЬНЫЙ ТРИММЕР (Trim Tab) — на open_door_RR!
    piv_elev = make_empty("Pivot_Elevator", location=(0.0, S.Y_ELEV_HINGE, S.Z_HSTAB),
                          col=col_tail, parent=root, size=0.14)
    pivots["Elevator"] = piv_elev

    # Левая и правая половины руля высоты (с вырезом по центру для отклонения руля направления!)
    for side, tag in ((-1, "L"), (1, "R")):
        xs_el = [side * x for x in (0.11, 0.55, 1.10, 1.48)]
        rings_el = []
        for x in xs_el:
            ax = abs(x)
            f = ax / S.HSTAB_HALF_SPAN
            y_le = S.Y_HSTAB_LE - 0.24 * (f ** 1.15)
            ch_full = y_le - S.Y_ELEV_TE
            xc_start = max(0.50, (y_le - (S.Y_ELEV_HINGE + 0.015)) / ch_full)
            ring_w = _naca_section_points(x, y_le, ch_full, S.Z_HSTAB, m=0.0, p=0.0, t=0.11,
                                          xc_start=xc_start, xc_end=1.0, n_half=8, incidence_deg=0.0)
            rings_el.append([(px, py - S.Y_ELEV_HINGE, pz - S.Z_HSTAB) for (px, py, pz) in ring_w])
        if side < 0:
            rings_el.reverse()
        make_loft_rings(f"Empennage_Elevator_{tag}", rings_el, closed_u=True, cap_start=True, cap_end=True,
                        mat_name="paint_polar_white", col=col_tail, parent=piv_elev, edge_split_deg=38.0)

        # Кронштейны шарнира руля высоты (3 на сторону)
        for ex_h in (0.28, 0.85, 1.38):
            make_box(f"ElevatorHinge_Stab_{tag}_{ex_h:.2f}", size=(0.022, 0.085, 0.026),
                     location=(side * ex_h, S.Y_ELEV_HINGE + 0.015, S.Z_HSTAB),
                     mat_name="aluminum_anodized", col=col_tail, parent=root)
            make_box(f"ElevatorHinge_Leaf_{tag}_{ex_h:.2f}", size=(0.018, 0.075, 0.024),
                     location=(side * ex_h, -0.012, 0.0),
                     mat_name="aluminum_anodized", col=col_tail, parent=piv_elev)

    # Центральная торсионная труба, соединяющая левую и правую половины руля высоты (проходит в хвосте!)
    make_cylinder("Empennage_Elevator_TorqueTube", radius=0.018, depth=0.32, axis="X",
                  location=(0.0, 0.0, 0.0), mat_name="forged_steel", col=col_tail, parent=piv_elev)

    # Отдельный триммер руля высоты (Trim Tab на правой половине руля высоты с актуатором!)
    make_box("Empennage_Elevator_TrimTab", size=(0.56, 0.095, 0.018),
             location=(+0.68, -0.425, -0.008), rotation=(0.14, 0.0, 0.0), bevel=0.004,
             mat_name="paint_aviation_red", col=col_tail, parent=piv_elev)
    make_rod("Empennage_TrimTab_ActuatorRod",
             (+0.68, -0.24, -0.032), (+0.68, -0.41, -0.018),
             radius=0.005, segments=8, mat_name="chrome", col=col_tail, parent=piv_elev)

    return pivots


def build_wings_and_empennage(root):
    """Строит крыло 10.60 м NACA 2412, подкосы, закрылки, элероны и всё хвостовое оперение."""
    col_wing   = get_or_create_collection("03_Wings_Struts_Controls")
    col_tail   = get_or_create_collection("04_Tail_Empennage")
    col_livery = get_or_create_collection("08_Livery_Decals_Details")

    wing_pivots = _build_main_wing_and_controls(root, col_wing, col_livery)
    tail_pivots = _build_empennage(root, col_tail, col_livery)
    wing_pivots.update(tail_pivots)
    return wing_pivots
