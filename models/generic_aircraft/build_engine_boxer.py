# -*- coding: utf-8 -*-
"""
Построение 4-цилиндрового оппозитного авиадвигателя воздушного охлаждения
(`Flat-4 Boxer 160 hp`, O-320), трубчатой хромомолибденовой моторамы,
тянущего 2-лопастного металлического воздушного винта Ø1.88 м с полированным коком,
а также системы привода винта, упорного подшипника, редуктора двойных магнето
и узла управления элеронами/закрылками (для рендеров 07, 14, 15, 16, 17).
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
    make_tube_along_points,
    make_coil_spring,
    make_helical_gear,
    make_uv_plate,
    create_mesh_object,
)


def _make_half_finned_shell(name, r_in, r_out, length, side_x, upper_half=True,
                            n_fins=9, n_arc=14, location=(0, 0, 0),
                            mat_name="boxer_cylinder_finned", col=None, parent=None):
    """
    Строит оребрённую полугильзу горизонтального цилиндра вдоль оси X.
    Разделение на нижнюю и верхнюю половины позволяет в `15_engine_cutaway.jpg`
    скрыть верхние половины и показать все 4 оппозитных поршня и шатуны в идеальном разрезе!
    """
    bm = bmesh.new()
    # Направление роста цилиндра от картера наружу: side_x = +1 (+X) или -1 (-X)
    ang0 = 0.0 if upper_half else math.pi
    ang1 = math.pi if upper_half else 2.0 * math.pi

    def add_arc_ring(x_pos, r_a, r_b, dx):
        """Добавляет дуговой сегмент кольца (полутруба или ребро) в интервале [x_pos, x_pos + dx]."""
        vo1, vo2, vi1, vi2 = [], [], [], []
        for k in range(n_arc + 1):
            a = ang0 + (ang1 - ang0) * (k / n_arc)
            # В плоскости Y-Z: cos(a)=Y, sin(a)=Z (upper_half: sin >= 0 -> Z >= 0!)
            cy, sz = math.cos(a), math.sin(a)
            x1 = x_pos
            x2 = x_pos + dx
            if side_x < 0:
                x1, x2 = -x2, -x1
            vo1.append(bm.verts.new((x1, r_b * cy, r_b * sz)))
            vo2.append(bm.verts.new((x2, r_b * cy, r_b * sz)))
            vi1.append(bm.verts.new((x1, r_a * cy, r_a * sz)))
            vi2.append(bm.verts.new((x2, r_a * cy, r_a * sz)))
        for k in range(n_arc):
            bm.faces.new((vo1[k], vo2[k], vo2[k + 1], vo1[k + 1]))
            bm.faces.new((vi1[k + 1], vi2[k + 1], vi2[k], vi1[k]))
            bm.faces.new((vo1[k], vi1[k], vi1[k + 1], vo1[k + 1]))
            bm.faces.new((vo2[k + 1], vi2[k + 1], vi2[k], vo2[k]))
        # Торцевые плоскости разреза (k=0 и k=n_arc)
        bm.faces.new((vo1[0], vo2[0], vi2[0], vi1[0]))
        bm.faces.new((vi1[-1], vi2[-1], vo2[-1], vo1[-1]))

    # Основная стенка гильзы цилиндра
    add_arc_ring(0.0, r_in, r_in + 0.011, length)
    # 9 глубоких охлаждающих рёбер воздушного охлаждения!
    step = (length - 0.022) / max(1, n_fins - 1)
    for f in range(n_fins):
        xf = 0.008 + f * step
        r_fin = r_out * (0.94 + 0.06 * math.sin(math.pi * f / max(1, n_fins - 1)))
        add_arc_ring(xf, r_in + 0.009, r_fin, 0.0045)

    return create_mesh_object(name, bm, mat_name=mat_name, col=col, parent=parent,
                              smooth=True, edge_split_deg=35.0, location=location)


def _build_engine_mount(root, col_eng):
    """Строит трубчатую хромомолибденовую мотораму 4130 от противопожарной перегородки к двигателю и носовой стойке."""
    y_fw = S.Y_FIREWALL
    y_m  = S.Y_ENG_REAR + 0.025
    # 4 узла крепления на противопожарной перегородке (верх/низ, лево/право)
    fw_pts = {
        "TL": (-0.36, y_fw - 0.01, 1.41),
        "TR": (+0.36, y_fw - 0.01, 1.41),
        "BL": (-0.34, y_fw - 0.01, 0.80),
        "BR": (+0.34, y_fw - 0.01, 0.80),
    }
    # 4 демпферные опоры Dynafocal на заднем картере Boxer
    eng_pts = {
        "TL": (-0.16, y_m, 1.36),
        "TR": (+0.16, y_m, 1.36),
        "BL": (-0.16, y_m, 1.12),
        "BR": (+0.16, y_m, 1.12),
    }
    # Кольцо Dynafocal и стальные стержни фермы моторамы
    for k, pf in fw_pts.items():
        pe = eng_pts[k]
        make_rod(f"EngineMount_MainTube_{k}", pf, pe, radius=0.014, segments=12,
                 mat_name="engine_mount_steel", col=col_eng, parent=root)
        # Фланец на противопожарной перегородке + резиновый виброизолятор Dynafocal у картера
        make_cylinder(f"EngineMount_FWFlange_{k}", radius=0.028, depth=0.024, axis="Y",
                      location=pf, mat_name="forged_steel", col=col_eng, parent=root)
        make_cylinder(f"EngineMount_Dynafocal_{k}", radius=0.026, depth=0.042, axis="Y",
                      location=pe, mat_name="rubber_seal_black", col=col_eng, parent=root)

    # Диагональные раскосы моторамы + подкосы к опоре носовой стойки шасси (Y = +3.14, Z = 1.03)!
    ng_pt = (0.0, S.Y_NOSE_WHEEL, 1.030)
    braces = [
        (fw_pts["TL"], eng_pts["BL"]),
        (fw_pts["TR"], eng_pts["BR"]),
        (fw_pts["BL"], eng_pts["TL"]),
        (fw_pts["BR"], eng_pts["TR"]),
        (eng_pts["TL"], eng_pts["TR"]),
        (eng_pts["BL"], eng_pts["BR"]),
        (eng_pts["TL"], eng_pts["BL"]),
        (eng_pts["TR"], eng_pts["BR"]),
        (fw_pts["BL"], ng_pt),
        (fw_pts["BR"], ng_pt),
        (eng_pts["BL"], ng_pt),
        (eng_pts["BR"], ng_pt),
    ]
    for i, (p1, p2) in enumerate(braces):
        make_rod(f"EngineMount_Brace_{i}", p1, p2, radius=0.011, segments=10,
                 mat_name="engine_mount_steel", col=col_eng, parent=root)


def _build_boxer_flat4_engine(root, col_eng):
    """
    Строит 4-цилиндровый оппозитный авиадвигатель воздушного охлаждения Flat-4 Boxer 160 hp (O-320):
    - разъёмный картер (нижняя часть + съёмная верхняя для разреза 15_engine_cutaway);
    - 4-коленный оппозитный коленвал (вращается по engine_crank_deg);
    - 4 горизонтальных оппозитных поршня с кольцами и 4 кованых шатуна;
    - нижний распредвал, 8 толкателей, 8 коромысел и 8 клапанов с пружинами;
    - 4 глубоко оребрённых цилиндра (разделённых на нижние/верхние половины для разреза!),
      8 свечей с синими проводами, карбюратор, 4 выхлопных коллектора, маслорадиатор,
      генератор, стартер, маслофильтр и шильду `DRIVESIM AERO · O-320`!
    """
    zc = S.Z_CRANK_AXIS  # 1.240
    yc = S.Y_ENG_CENTER  # +3.060

    # 1. РАЗЪЁМНЫЙ АЛЮМИНИЕВЫЙ КАРТЕР + МАСЛЯНЫЙ ПОДДОН
    # Нижняя половина картера (всегда видна, несёт коренные опоры коленвала и распредвала!)
    make_box("Boxer_Crankcase_Lower", size=(0.245, 0.62, 0.125),
             location=(0.0, yc, zc - 0.068), bevel=0.018,
             mat_name="boxer_crankcase_al", col=col_eng, parent=root)
    # 3 внутренние перегородки коренных подшипников коленвала (видны в разрезе!)
    for idx, ym in enumerate((3.32, 3.04, 2.79)):
        make_box(f"Boxer_MainBearingWeb_{idx}", size=(0.22, 0.028, 0.14),
                 location=(0.0, ym, zc - 0.045), bevel=0.004,
                 mat_name="boxer_crankcase_al", col=col_eng, parent=root)
    # Масляный поддон снизу картера (со встроенными впускными каналами как у Lycoming O-320!)
    make_box("Boxer_OilSump", size=(0.23, 0.50, 0.115),
             location=(0.0, yc - 0.02, zc - 0.165), bevel=0.022,
             mat_name="boxer_crankcase_al", col=col_eng, parent=root)
    # Оребрение дна масляного поддона
    for k in range(5):
        make_box(f"Boxer_SumpFin_{k}", size=(0.010, 0.44, 0.022),
                 location=(-0.08 + k * 0.04, yc - 0.02, zc - 0.225),
                 mat_name="boxer_crankcase_al", col=col_eng, parent=root)

    # ВЕРХНЯЯ КРЫШКА КАРТЕРА (скрывается на 15_engine_cutaway.jpg -> видно весь коленвал и шатуны!)
    make_box("Boxer_Crankcase_TopCut", size=(0.248, 0.62, 0.125),
             location=(0.0, yc, zc + 0.068), bevel=0.020,
             mat_name="boxer_crankcase_al", col=col_eng, parent=root)
    # Центральный фланец стяжки половин картера с болтами
    make_box("Boxer_Crankcase_SpineCut", size=(0.036, 0.60, 0.042),
             location=(0.0, yc, zc + 0.132), bevel=0.006,
             mat_name="boxer_crankcase_al", col=col_eng, parent=root)
    for k in range(6):
        make_cylinder(f"Boxer_CaseBoltCut_{k}", radius=0.007, depth=0.048, axis="X",
                      location=(0.0, yc - 0.24 + k * 0.096, zc + 0.135),
                      mat_name="chrome", col=col_eng, parent=root)
    # Фирменная табличка DRIVESIM AERO · O-320 FLAT-4 BOXER 160 HP сверху на картере!
    make_uv_plate("Boxer_Engine_PlaqueCut", width=0.22, height=0.075, thickness=0.008,
                  facing="+Z", location=(0.0, yc + 0.04, zc + 0.155),
                  mat_name="decal_boxer_plaque", col=col_eng, parent=root)

    # 2. КОЛЕНЧАТЫЙ ВАЛ ОППОЗИТНОГО BOXER (Pivot_Engine_Crank -> вращается по engine_crank_deg!)
    piv_crank = make_empty("Pivot_Engine_Crank", location=(0.0, S.Y_ENG_CENTER, zc),
                           col=col_eng, parent=root, size=0.14)

    # Коренные шейки коленвала вдоль оси Y (локально Y = y - yc)
    for ym, ln in ((3.36, 0.16), (3.04, 0.08), (2.78, 0.14)):
        make_cylinder(f"Boxer_CrankMainJournal_{ym:.2f}", radius=0.030, depth=ln, segments=24, axis="Y",
                      location=(0.0, ym - yc, 0.0), mat_name="machined_steel", col=col_eng, parent=piv_crank)

    # 4 ШАТУННЫЕ ШЕЙКИ BOXER (напротив друг друга по 180° — классический 4-цил. оппозитник!)
    # Радиус кривошипа R_crank = 0.049 м (ход 98 мм!)
    r_crank = S.BOXER_STROKE * 0.5  # 0.049
    # Фазировка (угол кривошипа в плоскости X-Z):
    # Cyl #1 (+X, Y=3.180): +X (0° -> x = +r_crank)
    # Cyl #2 (-X, Y=3.105): -X (180° -> x = -r_crank)
    # Cyl #3 (+X, Y=2.960): -X (180° -> x = -r_crank)
    # Cyl #4 (-X, Y=2.885): +X (0° -> x = +r_crank)
    cyl_specs = [
        (1, +1, S.Y_CYL_R1, +r_crank, 0.0),
        (2, -1, S.Y_CYL_L2, -r_crank, 0.0),
        (3, +1, S.Y_CYL_R3, -r_crank, 0.0),
        (4, -1, S.Y_CYL_L4, +r_crank, 0.0),
    ]
    for cid, sx, cy_w, pin_x, pin_z in cyl_specs:
        yl = cy_w - yc
        # Шатунная шейка
        make_cylinder(f"Boxer_CrankPin_{cid}", radius=0.024, depth=0.056, segments=20, axis="Y",
                      location=(pin_x, yl, pin_z), mat_name="machined_steel", col=col_eng, parent=piv_crank)
        # 2 кованые щеки-противовесы по обе стороны от шатунной шейки
        for dy_w in (-0.034, +0.034):
            make_box(f"Boxer_CrankWeb_{cid}_{dy_w:+.3f}", size=(0.118, 0.018, 0.072),
                     location=(pin_x * 0.25, yl + dy_w, 0.0), bevel=0.008,
                     mat_name="forged_steel", col=col_eng, parent=piv_crank)

    # Шестерня ГРМ на заднем конце коленвала + шестерня привода агрегатов/магнето
    make_helical_gear("Boxer_Crank_CamGear", teeth=24, pitch_radius=0.044, width=0.022,
                      bore_radius=0.020, helix_deg=12.0, axis="Y",
                      location=(0.0, 2.755 - yc, 0.0), mat_name="bronze_gear", col=col_eng, parent=piv_crank)

    # 3. НИЖНИЙ РАСПРЕДВАЛ (Camshaft) с 8 кулачками и большой шестернёй ГРМ (2:1)
    z_cam = zc - 0.098
    make_cylinder("Boxer_Camshaft_Shaft", radius=0.015, depth=0.58, segments=18, axis="Y",
                  location=(0.0, yc - 0.02, z_cam), mat_name="machined_steel", col=col_eng, parent=root)
    make_helical_gear("Boxer_Camshaft_Gear", teeth=48, pitch_radius=0.056, width=0.022,
                      bore_radius=0.014, helix_deg=-12.0, axis="Y",
                      location=(0.0, 2.755, z_cam), mat_name="machined_steel", col=col_eng, parent=root)
    for cid, sx, cy_w, _, _ in cyl_specs:
        for dy_c in (-0.022, +0.022):
            make_cylinder(f"Boxer_CamLobe_{cid}_{dy_c:+.3f}", radius=0.024, depth=0.014, segments=16, axis="Y",
                          location=(sx * 0.008, cy_w + dy_c, z_cam + 0.006),
                          mat_name="forged_steel", col=col_eng, parent=root)

    # 4. ЧЕТЫРЕ ГОРИЗОНТАЛЬНЫХ ОППОЗИТНЫХ ЦИЛИНДРА, ПОРШНИ, ШАТУНЫ, ТОЛКАТЕЛИ, КЛАПАНЫ И СВЕЧИ!
    r_bore = S.BOXER_BORE * 0.5  # 0.065 м
    rod_len = 0.168
    for cid, sx, cy_w, pin_x, pin_z in cyl_specs:
        # Точная позиция поршня вдоль оси X:
        # Шатунная шейка в (pin_x, cy_w, zc), поршень сдвинут наружу по sx на rod_len!
        pist_x = pin_x + sx * rod_len  # если pin_x = +0.049 и sx = +1 -> +0.217 (ВМТ); если -0.049 -> +0.119 (НМТ)!
        # Чтобы поршни красиво сидели в гильзах (от |X|=0.115 до |X|=0.315):
        pist_x = sx * (0.228 if (pin_x * sx > 0) else 0.158)

        # Кованый Н-образный шатун от шатунной шейки до поршневого пальца!
        p_pin_crank = (pin_x, cy_w, zc)
        p_pin_pist  = (pist_x, cy_w, zc)
        make_beam(f"Boxer_ConRod_Beam_{cid}", p_pin_crank, p_pin_pist,
                  width=0.024, height=0.018, bevel=0.004,
                  mat_name="forged_steel", col=col_eng, parent=root)
        # Нижняя головка шатуна на шейке коленвала + болты крышки шатуна
        make_hollow_cylinder(f"Boxer_ConRod_BigEnd_{cid}", r_outer=0.036, r_inner=0.022,
                             depth=0.042, segments=20, axis="Y",
                             location=p_pin_crank, mat_name="forged_steel", col=col_eng, parent=root)
        # Поршневой палец (Wrist Pin)
        make_cylinder(f"Boxer_WristPin_{cid}", radius=0.014, depth=0.095, segments=16, axis="Y",
                      location=p_pin_pist, mat_name="chrome", col=col_eng, parent=root)

        # ГОРИЗОНТАЛЬНЫЙ АЛЮМИНИЕВЫЙ ПОРШЕНЬ С 3 КОЛЬЦАМИ!
        make_cylinder(f"Boxer_Piston_{cid}", radius=r_bore - 0.002, depth=0.072, segments=28, axis="X",
                      location=(pist_x + sx * 0.012, cy_w, zc), bevel=0.004,
                      mat_name="machined_aluminum", col=col_eng, parent=root)
        for rk in range(3):
            make_hollow_cylinder(f"Boxer_PistonRing_{cid}_{rk}", r_outer=r_bore + 0.001, r_inner=r_bore - 0.005,
                                 depth=0.004, segments=28, axis="X",
                                 location=(pist_x + sx * (0.024 + rk * 0.010), cy_w, zc),
                                 mat_name="chrome" if rk == 0 else "forged_steel", col=col_eng, parent=root)

        # ОРЕБРЁННЫЙ ЦИЛИНДР ВОЗДУШНОГО ОХЛАЖДЕНИЯ (компактная длина -> 100% внутри капота!)
        # Начинается на |X| = 0.112 (фланец на картере), длина гильзы 0.160 м до |X| = 0.272!
        cyl_x0 = sx * 0.112
        _make_half_finned_shell(
            f"Boxer_Cyl{cid}_LowerFin", r_in=r_bore + 0.002, r_out=r_bore + 0.042,
            length=0.160, side_x=sx, upper_half=False, n_fins=8,
            location=(cyl_x0, cy_w, zc), mat_name="boxer_cylinder_finned", col=col_eng, parent=root
        )
        _make_half_finned_shell(
            f"Boxer_Cyl{cid}_UpperFinCut", r_in=r_bore + 0.002, r_out=r_bore + 0.042,
            length=0.160, side_x=sx, upper_half=True, n_fins=8,
            location=(cyl_x0, cy_w, zc), mat_name="boxer_cylinder_finned", col=col_eng, parent=root
        )
        # Монтажный фланец цилиндра у картера
        make_box(f"Boxer_CylBaseFlange_{cid}", size=(0.018, 0.165, 0.165),
                 location=(sx * 0.118, cy_w, zc), bevel=0.004,
                 mat_name="boxer_crankcase_al", col=col_eng, parent=root)

        # ОРЕБРЁННАЯ АЛЮМИНИЕВАЯ ГОЛОВКА ЦИЛИНДРА (|X| = 0.268 .. 0.346)
        _make_half_finned_shell(
            f"Boxer_Head{cid}_Lower", r_in=r_bore - 0.012, r_out=r_bore + 0.048,
            length=0.078, side_x=sx, upper_half=False, n_fins=5,
            location=(sx * 0.268, cy_w, zc), mat_name="boxer_head_al", col=col_eng, parent=root
        )
        _make_half_finned_shell(
            f"Boxer_Head{cid}_UpperCut", r_in=r_bore - 0.012, r_out=r_bore + 0.048,
            length=0.078, side_x=sx, upper_half=True, n_fins=5,
            location=(sx * 0.268, cy_w, zc), mat_name="boxer_head_al", col=col_eng, parent=root
        )

        # 2 КЛАПАНА С ПРУЖИНАМИ, 2 КОРОМЫСЛА И 2 ХРОМИРОВАННЫХ ТОЛКАТЕЛЯ НА КАЖДЫЙ ЦИЛИНДР!
        for v_idx, dy_v in enumerate((-0.032, +0.032)):
            make_cylinder(f"Boxer_ValveHead_{cid}_{v_idx}", radius=0.021, depth=0.008, segments=16, axis="X",
                          location=(sx * 0.278, cy_w + dy_v, zc), mat_name="machined_steel", col=col_eng, parent=root)
            make_cylinder(f"Boxer_ValveStem_{cid}_{v_idx}", radius=0.005, depth=0.068, segments=10, axis="X",
                          location=(sx * 0.312, cy_w + dy_v, zc), mat_name="chrome", col=col_eng, parent=root)
            make_coil_spring(f"Boxer_ValveSpring_{cid}_{v_idx}", radius=0.016, wire_radius=0.0028,
                             height=0.042, turns=4.5, segs_per_turn=14, wire_segs=6,
                             location=(sx * 0.318, cy_w + dy_v, zc),
                             rotation=(0.0, math.pi * 0.5, 0.0),
                             mat_name="copper" if v_idx == 0 else "forged_steel", col=col_eng, parent=root)
            make_box(f"Boxer_RockerArm_{cid}_{v_idx}", size=(0.020, 0.016, 0.074),
                     location=(sx * 0.354, cy_w + dy_v, zc - 0.020), bevel=0.003,
                     mat_name="bronze_gear", col=col_eng, parent=root)
            make_rod(f"Boxer_Pushrod_{cid}_{v_idx}",
                     (sx * 0.085, cy_w + dy_v, z_cam + 0.012),
                     (sx * 0.350, cy_w + dy_v, zc - 0.052),
                     radius=0.0065, segments=10, mat_name="chrome", col=col_eng, parent=root)

        # СИНЕ-АНОДИРОВАННАЯ КРЫШКА КОРОМЫСЕЛ (|X|=0.365 -> чисто и глубоко под капотом!)
        make_box(f"Boxer_RockerCoverCut_{cid}", size=(0.036, 0.140, 0.136),
                 location=(sx * 0.365, cy_w, zc - 0.005), bevel=0.012,
                 mat_name="boxer_rocker_blue", col=col_eng, parent=root)

        # 2 АВИАЦИОННЫЕ СВЕЧИ ЗАЖИГАНИЯ + СИНИЕ ВЫСОКОВОЛЬТНЫЕ ПРОВОДА!
        p_spark_top = (sx * 0.305, cy_w, zc + 0.084)
        make_cylinder(f"Boxer_SparkPlugTopCut_{cid}", radius=0.010, depth=0.046, segments=12, axis="Z",
                      location=p_spark_top, mat_name="chrome", col=col_eng, parent=root)
        pts_lead = [
            (sx * 0.305, cy_w, zc + 0.106),
            (sx * 0.235, cy_w - 0.06, zc + 0.145),
            (sx * 0.155, 2.78, zc + 0.120),
            (sx * 0.105, 2.66, zc + 0.040),
        ]
        make_tube_along_points(f"Boxer_IgnitionLeadCut_{cid}", pts_lead, radius=0.0055,
                               segments=8, samples=16, mat_name="ignition_lead_blue",
                               col=col_eng, parent=root)

        # Впускной патрубок от масляного поддона к нижней части головки цилиндра
        pts_int = [
            (sx * 0.105, cy_w, zc - 0.175),
            (sx * 0.255, cy_w, zc - 0.165),
            (sx * 0.305, cy_w, zc - 0.088),
        ]
        make_tube_along_points(f"Boxer_IntakePipe_{cid}", pts_int, radius=0.020,
                               segments=12, samples=14, mat_name="aluminum_anodized",
                               col=col_eng, parent=root)

    # 5. ВЫХЛОПНАЯ СИСТЕМА ОППОЗИТНИКА (4 патрубка -> 2 глушителя -> 2 выхлопные трубы под брюхом!)
    for side, tag, ys_c in ((-1, "L", (S.Y_CYL_L2, S.Y_CYL_L4)), (+1, "R", (S.Y_CYL_R1, S.Y_CYL_R3))):
        # Выхлопной глушитель снизу сбоку под цилиндрами
        make_cylinder(f"Boxer_Muffler_{tag}", radius=0.048, depth=0.34, segments=20, axis="Y",
                      location=(side * 0.225, 2.86, 0.945), bevel=0.010,
                      mat_name="exhaust_heat_steel", col=col_eng, parent=root)
        for idx, cy_w in enumerate(ys_c):
            pts_ex = [
                (side * 0.305, cy_w + 0.022, zc - 0.084),
                (side * 0.305, cy_w + 0.022, 1.035),
                (side * 0.245, 2.94 if idx == 0 else 2.82, 0.955),
            ]
            make_tube_along_points(f"Boxer_ExhaustHeader_{tag}_{idx}", pts_ex, radius=0.022,
                                   segments=12, samples=16, mat_name="exhaust_heat_steel",
                                   col=col_eng, parent=root)
        # Выходная выхлопная труба вниз-назад под передней частью фюзеляжа (видна на 17_underbody.jpg!)
        pts_tail = [
            (side * 0.225, 2.71, 0.935),
            (side * 0.185, 2.52, 0.720),
            (side * 0.165, 2.30, 0.575),
        ]
        make_tube_along_points(f"Boxer_ExhaustTailpipe_{tag}", pts_tail, radius=0.021,
                               segments=12, samples=14, mat_name="exhaust_heat_steel",
                               col=col_eng, parent=root)

    # 6. НИЖНИЙ КАРБЮРАТОР + ВОЗДУШНЫЙ КОРОБ + МАСЛОРАДИАТОР + ГЕНЕРАТОР + СТАРТЕР + АКБ!
    # Карбюратор с обогревом снизу под масляным поддоном
    make_box("Boxer_Carburetor_Body", size=(0.115, 0.125, 0.105),
             location=(0.0, 2.98, 0.965), bevel=0.012,
             mat_name="machined_aluminum", col=col_eng, parent=root)
    make_box("Boxer_CarbAirbox", size=(0.165, 0.38, 0.072),
             location=(0.0, 3.24, 0.960), bevel=0.014,
             mat_name="boxer_baffle_black", col=col_eng, parent=root)

    # Масляный радиатор воздушного охлаждения сзади слева на перегородке цилиндров + маслошланги!
    make_box("Boxer_OilCooler_Core", size=(0.145, 0.068, 0.155),
             location=(-0.275, 2.72, 1.325), bevel=0.008,
             mat_name="oil_cooler_fins", col=col_eng, parent=root, box_uv_scale=6.0)
    make_box("Boxer_OilCooler_Bracket", size=(0.165, 0.024, 0.172),
             location=(-0.275, 2.755, 1.325), bevel=0.005,
             mat_name="boxer_baffle_black", col=col_eng, parent=root)
    for k, dz_h in enumerate((-0.045, +0.045)):
        make_tube_along_points(f"Boxer_OilCoolerHose_{k}", [
            (-0.220, 2.72, 1.325 + dz_h),
            (-0.145, 2.66, 1.24 + dz_h),
            (-0.095, 2.75, 1.18 + dz_h * 0.5),
        ], radius=0.010, segments=10, samples=12, mat_name="fuel_hose_braided", col=col_eng, parent=root)

    # Воздушные дефлекторы охлаждения (Baffling) вдоль задних цилиндров
    for side, tag in ((-1, "L"), (1, "R")):
        make_box(f"Boxer_CoolingBaffleCut_{tag}", size=(0.24, 0.016, 0.135),
                 location=(side * 0.255, 2.76, zc + 0.055), bevel=0.003,
                 mat_name="boxer_baffle_black", col=col_eng, parent=root)

    # Генератор переменного тока (Alternator) спереди снизу справа + шкив + приводной ремень!
    make_cylinder("Boxer_Alternator_Body", radius=0.056, depth=0.115, segments=20, axis="Y",
                  location=(+0.205, 3.31, 1.075), bevel=0.008,
                  mat_name="cast_aluminum" if False else "boxer_crankcase_al", col=col_eng, parent=root)
    make_cylinder("Boxer_Alternator_Pulley", radius=0.028, depth=0.022, segments=20, axis="Y",
                  location=(+0.205, 3.39, 1.075), mat_name="forged_steel", col=col_eng, parent=root)
    make_box("Boxer_Alternator_Bracket", size=(0.14, 0.045, 0.045),
             location=(+0.135, 3.31, 1.115), bevel=0.005,
             mat_name="engine_mount_steel", col=col_eng, parent=root)
    # Зубчатый венец стартера и шкив ремня на передней части коленвала (за коком!)
    make_cylinder("Boxer_StarterRingGear", radius=0.118, depth=0.018, segments=36, axis="Y",
                  location=(0.0, 3.39 - yc, 0.0), mat_name="forged_steel", col=col_eng, parent=piv_crank)
    # Ремень привода генератора (петля от венечного шкива к шкиву генератора!)
    pts_belt = [
        (0.0, 3.39, zc + 0.115),
        (-0.115, 3.39, zc),
        (-0.040, 3.39, zc - 0.105),
        (+0.205, 3.39, 1.048),
        (+0.232, 3.39, 1.080),
        (+0.110, 3.39, zc + 0.040),
    ]
    make_tube_along_points("Boxer_AlternatorBelt", pts_belt, radius=0.008, segments=8,
                           samples=28, closed=True, mat_name="rubber_seal_black", col=col_eng, parent=root)

    # Электростартер спереди слева
    make_cylinder("Boxer_StarterMotor", radius=0.044, depth=0.165, segments=20, axis="Y",
                  location=(-0.185, 3.29, 1.115), bevel=0.008,
                  mat_name="cockpit_dash_dark", col=col_eng, parent=root)
    make_box("Boxer_StarterMount", size=(0.11, 0.055, 0.055),
             location=(-0.125, 3.35, 1.145), bevel=0.005,
             mat_name="boxer_crankcase_al", col=col_eng, parent=root)

    # Оранжевый маслофильтр сзади + маслощуп с жёлтой крышкой + аккумулятор на противопожарной перегородке!
    make_cylinder("Boxer_OilFilter", radius=0.044, depth=0.105, segments=22, axis="Y",
                  location=(+0.155, 2.66, 1.165), bevel=0.008,
                  mat_name="oil_filter_orange", col=col_eng, parent=root)
    make_cylinder("Boxer_OilDipstick_Tube", radius=0.016, depth=0.16, segments=14, axis="Z",
                  location=(+0.125, 2.86, zc + 0.11), rotation=(0.0, 0.25, 0.0),
                  mat_name="boxer_crankcase_al", col=col_eng, parent=root)
    make_cylinder("Boxer_OilDipstick_Cap", radius=0.022, depth=0.024, segments=16, axis="Z",
                  location=(+0.145, 2.86, zc + 0.195), mat_name="prop_tip_yellow", col=col_eng, parent=root)
    make_box("EngineBay_BatteryBox", size=(0.20, 0.15, 0.18),
             location=(+0.26, S.Y_FIREWALL + 0.085, 1.24), bevel=0.012,
             mat_name="battery_case", col=col_eng, parent=root)
    make_box("EngineBay_BatteryHoldDown", size=(0.22, 0.032, 0.022),
             location=(+0.26, S.Y_FIREWALL + 0.085, 1.335),
             mat_name="paint_aviation_red", col=col_eng, parent=root)

    return piv_crank


def _build_propeller_and_accessory_controls(root, piv_crank, col_prop):
    """
    Строит коллекцию `07_PropDrive_Magnetos_Controls` (и для самолёта, и для учебного разреза `16_gearbox_cutaway.jpg`!):
    1) Передний узел привода винта: вал, упорный шарикоподшипник с видимыми шариками, фланец винта
       с 6 шпильками, механизм ступицы и регулировки шага лопастей, 2 профилированные скрученные
       лопасти Ø1.88 м с жёлто-красными законцовками и полированный кок (с разрезаемой половинкой!);
    2) Задний редуктор привода 2 независимых магнето (Accessory Gearbox: ведущая + 2 паразитные +
       2 шестерни магнето, сами 2 магнето с катушками и импульсными муфтами, разрезаемый корпус!);
    3) Механический узел управления элеронами и закрылками (цепь + ролики + качалка элеронов +
       винтовой актуатор закрылков с электромотором и бронзовой ходовой гайкой)!
    """
    zc = S.Z_CRANK_AXIS
    yc = S.Y_ENG_CENTER

    # === A. ПЕРЕДНИЙ ВАЛ, УПОРНЫЙ ПОДШИПНИК И ФЛАНЕЦ ВИНТА ===
    # Непрерывный приводной вал от ведущей шестерни магнето (Y=2.68) до ступицы винта (Y=3.68)!
    make_cylinder("PropDrive_MainShaft", radius=0.032, depth=1.02, segments=28, axis="Y",
                  location=(0.0, 3.18 - yc, 0.0), mat_name="machined_steel", col=col_prop, parent=piv_crank)

    # УПОРНЫЙ ПОДШИПНИК ВИНТА (Propeller Thrust Bearing на Y = +3.445, открытый разрез в 16_gearbox_cutaway!)
    y_brg = 3.445
    make_hollow_cylinder("PropDrive_ThrustBearing_OuterCut", r_outer=0.078, r_inner=0.062,
                         depth=0.044, segments=32, axis="Y",
                         location=(0.0, y_brg, zc), mat_name="forged_steel", col=col_prop, parent=root)
    make_hollow_cylinder("PropDrive_ThrustBearing_InnerRace", r_outer=0.048, r_inner=0.032,
                         depth=0.046, segments=32, axis="Y",
                         location=(0.0, y_brg - yc, 0.0), mat_name="machined_steel", col=col_prop, parent=piv_crank)
    # 12 полированных стальных шариков подшипника + бронзовый сепаратор (сияют на 16_gearbox_cutaway!)
    for k in range(12):
        ang = 2.0 * math.pi * k / 12.0
        r_b = 0.055
        make_sphere(f"PropDrive_BearingBall_{k}", radius=0.0095, u_segs=14, v_segs=10,
                    location=(r_b * math.cos(ang), y_brg - yc, r_b * math.sin(ang)),
                    mat_name="chrome", col=col_prop, parent=piv_crank)
    make_hollow_cylinder("PropDrive_BearingCage", r_outer=0.059, r_inner=0.051,
                         depth=0.022, segments=28, axis="Y",
                         location=(0.0, y_brg - yc, 0.0), mat_name="bronze_gear", col=col_prop, parent=piv_crank)

    # Корпус носка редуктора подшипника (разрезаемая верхняя половина!)
    make_hollow_cylinder("PropDrive_NoseHousingCut", r_outer=0.095, r_inner=0.076,
                         depth=0.115, segments=28, axis="Y",
                         location=(0.0, y_brg - 0.01, zc), mat_name="boxer_crankcase_al", col=col_prop, parent=root)

    # ФЛАНЕЦ ВИНТА С 6 БОЛТАМИ И МЕХАНИЗМ СТУПИЦЫ / ШАГА (Y = +3.57 .. +3.72, привязан к piv_crank!)
    y_flange = 3.580
    make_cylinder("PropDrive_PropFlange", radius=0.092, depth=0.026, segments=32, axis="Y",
                  location=(0.0, y_flange - yc, 0.0), bevel=0.004,
                  mat_name="machined_steel", col=col_prop, parent=piv_crank)
    for k in range(6):
        ang = 2.0 * math.pi * k / 6.0
        make_cylinder(f"PropDrive_FlangeBolt_{k}", radius=0.0085, depth=0.072, segments=10, axis="Y",
                      location=(0.068 * math.cos(ang), (y_flange + 0.024) - yc, 0.068 * math.sin(ang)),
                      mat_name="chrome", col=col_prop, parent=piv_crank)

    # Ступица винта + цилиндр механизма шага (Pitch Change Mechanism, виден при снятии половинки кока!)
    y_prop_loc = S.Y_PROP_PLANE - yc  # +0.600
    make_cylinder("PropHub_CentralBody", radius=0.074, depth=0.115, segments=28, axis="Y",
                  location=(0.0, y_prop_loc, 0.0), bevel=0.008,
                  mat_name="machined_aluminum", col=col_prop, parent=piv_crank)
    # 2 зажимных стакана комлей лопастей + зубчатые венцы поворота шага + бронзовый поршень-привод спереди!
    make_cylinder("PropHub_PitchActuatorCyl", radius=0.048, depth=0.125, segments=24, axis="Y",
                  location=(0.0, y_prop_loc + 0.095, 0.0), bevel=0.006,
                  mat_name="bronze_gear", col=col_prop, parent=piv_crank)
    for s_b, btag in ((-1, "Bot"), (+1, "Top")):
        make_cylinder(f"PropHub_BladeClamp_{btag}", radius=0.048, depth=0.095, segments=22, axis="Z",
                      location=(0.0, y_prop_loc, s_b * 0.095), bevel=0.006,
                      mat_name="forged_steel", col=col_prop, parent=piv_crank)
        make_helical_gear(f"PropHub_PitchBevelGear_{btag}", teeth=18, pitch_radius=0.036,
                          width=0.014, bore_radius=0.016, helix_deg=0.0, axis="Z",
                          location=(0.0, y_prop_loc, s_b * 0.060),
                          mat_name="bronze_gear", col=col_prop, parent=piv_crank)

    # === B. ТЯНУЩИЙ 2-ЛОПАСТНЫЙ МЕТАЛЛИЧЕСКИЙ ВОЗДУШНЫЙ ВИНТ Ø1.88 М + ПОЛИРОВАННЫЙ КОК ===
    # Профилированные скрученные лопасти (по оси +Z и -Z при нулевом engine_crank_deg!)
    # Повернём начальное положение винта на 22°, чтобы на всех ракурсах (особенно front34 и side!)
    # винт смотрелся динамично и не перекрывал строго вертикальную ось кокпита!
    prop_init_roll = math.radians(24.0)
    piv_prop = make_empty("Pivot_Propeller_Blades", location=(0.0, y_prop_loc, 0.0),
                          rotation=(0.0, prop_init_roll, 0.0), col=col_prop, parent=piv_crank, size=0.12)

    prof_blade = naca_4digit_coords(m=0.03, p=0.40, t=0.14, n_half=10)
    for s_b, btag in ((+1, "Blade1"), (-1, "Blade2")):
        # Сечения по радиусу от R=0.09 (комель в зажиме) до R=0.940 (Ø1.88 м!)
        # Распределяем на основную тёмную часть (R=0.09..0.82) и жёлто-красную законцовку (R=0.81..0.94)!
        stations_main = [
            # (r, chord, thick_scale, pitch_deg)
            (0.090, 0.068, 3.60, 42.0),  # круглый комель
            (0.165, 0.088, 2.20, 36.0),
            (0.280, 0.122, 1.35, 31.0),
            (0.440, 0.146, 1.00, 26.0),
            (0.600, 0.142, 0.85, 22.0),
            (0.740, 0.128, 0.72, 19.0),
            (0.825, 0.114, 0.65, 17.5),
        ]
        stations_tip = [
            (0.818, 0.116, 0.66, 17.6),
            (0.880, 0.098, 0.58, 16.5),
            (0.922, 0.072, 0.50, 15.8),
            (S.PROP_RADIUS, 0.036, 0.40, 15.0),
        ]

        def build_blade_part(bname, st_list, mat_b):
            rings = []
            for (r_val, ch, th_sc, pitch_d) in st_list:
                ang_p = math.radians(pitch_d)
                cp, sp = math.cos(ang_p), math.sin(ang_p)
                ring = []
                for (xc, zc) in prof_blade:
                    # В локальной плоскости лопасти: хорда вдоль X (с кручением в Y!)
                    u = (0.38 - xc) * ch * s_b
                    v = zc * ch * th_sc
                    px = u * cp - v * sp
                    py = u * sp + v * cp
                    pz = s_b * r_val
                    ring.append((px, py, pz))
                rings.append(ring)
            if s_b < 0:
                rings.reverse()
            make_loft_rings(bname, rings, closed_u=True, cap_start=True, cap_end=True,
                            mat_name=mat_b, col=col_prop, parent=piv_prop, edge_split_deg=44.0, box_uv_scale=0.0)

        build_blade_part(f"Propeller_{btag}_Main", stations_main, "prop_blade_dark")
        build_blade_part(f"Propeller_{btag}_YellowTip", stations_tip, "prop_tip_yellow")

    # ПОЛИРОВАННЫЙ КОНИЧЕСКИЙ КОК (SPINNER, Y = +3.575 .. +3.950 -> точная передняя точка самолёта!)
    # Делим на заднюю опорную планшайбу + сам параболический купол (помечен Cut, чтобы на 16_gearbox_cutaway
    # его можно было скрыть и увидеть фланец винта, 6 шпилек и механизм шага лопастей!)
    make_cylinder("PropSpinner_Backplate", radius=S.SPINNER_R, depth=0.014, segments=36, axis="Y",
                  location=(0.0, 3.588 - yc, 0.0), mat_name="spinner_chrome", col=col_prop, parent=piv_crank)

    # Параболический кок (лофт из 11 колец от основания R=0.172 до острой скруглённой вершины Y=+3.950!)
    rings_sp = []
    n_sp_seg = 36
    y_sp_0 = 3.590
    y_sp_1 = S.Y_SPINNER_TIP  # +3.950
    for i in range(11):
        t = i / 10.0
        yy = y_sp_0 + (y_sp_1 - y_sp_0) * t
        # Классическая параболическая кривая авиационного кока (R = R0 * (1 - t)^0.62)
        rr = max(0.005, S.SPINNER_R * ((1.0 - t) ** 0.58))
        ring = []
        for k in range(n_sp_seg):
            a = 2.0 * math.pi * k / n_sp_seg
            ring.append((rr * math.cos(a), yy - yc, rr * math.sin(a)))
        rings_sp.append(ring)
    make_loft_rings("PropSpinner_DomeCut", rings_sp, closed_u=True, cap_start=True, cap_end=True,
                    mat_name="spinner_chrome", col=col_prop, parent=piv_crank, edge_split_deg=55.0, box_uv_scale=0.0)

    # === C. ЗАДНИЙ РЕДУКТОР ПРИВОДА АГРЕГАТОВ И ДВОЙНОГО МАГНЕТО (ACCESSORY GEARBOX, Y = +2.58 .. +2.76) ===
    y_ag = 2.685
    # Разрезаемый корпус коробки агрегатов (скрывается на 16_gearbox_cutaway.jpg!)
    make_box("AccGearbox_CaseCut", size=(0.30, 0.135, 0.25),
             location=(0.0, y_ag, zc - 0.01), bevel=0.022,
             mat_name="boxer_crankcase_al", col=col_prop, parent=root)
    # Неподвижная задняя монтажная плита ЗА шестернями (все 6 шестерён полностью открыты спереди-слева!)
    make_box("AccGearbox_BasePlate", size=(0.28, 0.020, 0.24),
             location=(0.0, y_ag - 0.012, zc - 0.01), bevel=0.008,
             mat_name="boxer_crankcase_al", col=col_prop, parent=root)

    # Ведущая шестерня привода агрегатов на коленвале + 2 паразитные шестерни + 2 шестерни магнето!
    make_helical_gear("AccGear_CrankDrive", teeth=26, pitch_radius=0.044, width=0.022,
                      bore_radius=0.018, helix_deg=15.0, axis="Y",
                      location=(0.0, y_ag + 0.015 - yc, 0.0),
                      mat_name="machined_steel", col=col_prop, parent=piv_crank)
    for side, tag in ((-1, "L"), (+1, "R")):
        ix, iz = side * 0.072, zc + 0.026
        make_helical_gear(f"AccGear_Idler_{tag}", teeth=22, pitch_radius=0.036, width=0.022,
                          bore_radius=0.012, helix_deg=-15.0, axis="Y",
                          location=(ix, y_ag + 0.015, iz),
                          mat_name="bronze_gear", col=col_prop, parent=root)
        make_cylinder(f"AccGear_IdlerPin_{tag}", radius=0.011, depth=0.056, segments=14, axis="Y",
                      location=(ix, y_ag + 0.004, iz), mat_name="chrome", col=col_prop, parent=root)

        # Шестерня импульсной муфты магнето
        mx, mz = side * 0.118, zc + 0.078
        make_helical_gear(f"AccGear_MagnetoDrive_{tag}", teeth=20, pitch_radius=0.034, width=0.020,
                          bore_radius=0.012, helix_deg=15.0, axis="Y",
                          location=(mx, y_ag + 0.015, mz),
                          mat_name="machined_steel", col=col_prop, parent=root)

        # САМ КОРПУС ДВОЙНОГО МАГНЕТО (Dual Magnetos L/R — Slick / Bendix style!)
        make_cylinder(f"Magneto_Shaft_{tag}", radius=0.012, depth=0.14, segments=14, axis="Y",
                      location=(mx, y_ag - 0.035, mz), mat_name="machined_steel", col=col_prop, parent=root)
        # Медная высоковольтная катушка внутри магнето (видна в разрезе!)
        make_cylinder(f"Magneto_CopperCoil_{tag}", radius=0.030, depth=0.056, segments=20, axis="Y",
                      location=(mx, y_ag - 0.062, mz), mat_name="copper", col=col_prop, parent=root)
        # Распределительная шестерня бегунка внутри магнето
        make_helical_gear(f"Magneto_DistGear_{tag}", teeth=18, pitch_radius=0.026, width=0.012,
                          bore_radius=0.010, helix_deg=0.0, axis="Y",
                          location=(mx, y_ag - 0.095, mz), mat_name="bronze_gear", col=col_prop, parent=root)
        # Наружный корпус и красная крышка магнето (у левого помечены Cut для 16_gearbox_cutaway!)
        suffix = "Cut" if side < 0 else ""
        make_cylinder(f"Magneto_Housing_{tag}{suffix}", radius=0.044, depth=0.095, segments=22, axis="Y",
                      location=(mx, y_ag - 0.060, mz), bevel=0.006,
                      mat_name="magneto_case", col=col_prop, parent=root)
        make_cylinder(f"Magneto_Cap_{tag}{suffix}", radius=0.042, depth=0.038, segments=22, axis="Y",
                      location=(mx, y_ag - 0.118, mz), bevel=0.006,
                      mat_name="magneto_cap_red", col=col_prop, parent=root)

    # Нижняя шестерня маслонасоса и вакуумного насоса гироскопов
    make_helical_gear("AccGear_OilPump", teeth=20, pitch_radius=0.034, width=0.022,
                      bore_radius=0.012, helix_deg=-15.0, axis="Y",
                      location=(0.0, y_ag + 0.015, zc - 0.078),
                      mat_name="bronze_gear", col=col_prop, parent=root)
    make_cylinder("AccGear_VacuumPump", radius=0.038, depth=0.095, segments=20, axis="Y",
                  location=(0.0, y_ag - 0.055, zc - 0.078), bevel=0.006,
                  mat_name="cockpit_dash_dark", col=col_prop, parent=root)

    # === D. УЗЕЛ УПРАВЛЕНИЯ ЭЛЕРОНАМИ И ЗАКРЫЛКАМИ (в единой кинематике сразу за противопожарной перегородкой!) ===
    # Соединительная силовая рама-кронштейн (физически связывает узел управления с коробкой магнето и противопожарной перегородкой!)
    make_beam("ControlUnit_FirewallFrame_L", (-0.13, y_ag - 0.01, zc - 0.04), (-0.30, 2.28, 1.24),
              width=0.022, height=0.024, mat_name="engine_mount_steel", col=col_prop, parent=root)
    make_beam("ControlUnit_FirewallFrame_R", (+0.13, y_ag - 0.01, zc - 0.04), (+0.30, 2.28, 1.24),
              width=0.022, height=0.024, mat_name="engine_mount_steel", col=col_prop, parent=root)
    make_box("ControlUnit_CrossBeam", size=(0.66, 0.038, 0.042),
             location=(0.0, 2.28, 1.24), bevel=0.005,
             mat_name="aluminum_anodized", col=col_prop, parent=root)

    # 1. Цепно-роликовый узел управления элеронами (2 звездочки колонок штурвалов + цепь + ролики тросов!)
    for side, tag in ((-1, "L"), (+1, "R")):
        make_helical_gear(f"AileronCtrl_YokeSprocket_{tag}", teeth=20, pitch_radius=0.038,
                          width=0.014, bore_radius=0.014, helix_deg=0.0, axis="Y",
                          location=(side * S.PILOT_X, 2.24, S.Z_YOKE_AXIS),
                          mat_name="forged_steel", col=col_prop, parent=root)
        # Фенольный тросовый ролик элеронов (Pulley)
        make_cylinder(f"AileronCtrl_Pulley_{tag}", radius=0.032, depth=0.016, segments=22, axis="Y",
                      location=(side * 0.36, 2.25, 1.38),
                      mat_name="pulley_phenolic", col=col_prop, parent=root)
        make_box(f"AileronCtrl_PulleyBracket_{tag}", size=(0.024, 0.045, 0.16),
                 location=(side * 0.36, 2.27, 1.31), bevel=0.004,
                 mat_name="aluminum_anodized", col=col_prop, parent=root)
        # Тросы управления элеронами (идут вверх к крылу!)
        make_rod(f"AileronCtrl_CableUp_{tag}",
                 (side * 0.36, 2.25, 1.38), (side * 0.48, 1.76, 1.88),
                 radius=0.004, segments=8, mat_name="control_cable_steel", col=col_prop, parent=root)

    # Соединительная цепь между левым и правым штурвалами (двойное управление!)
    make_beam("AileronCtrl_CrossChainTop", (-S.PILOT_X, 2.24, S.Z_YOKE_AXIS + 0.036),
              (+S.PILOT_X, 2.24, S.Z_YOKE_AXIS + 0.036), width=0.012, height=0.012,
              mat_name="forged_steel", col=col_prop, parent=root)
    make_beam("AileronCtrl_CrossChainBot", (-S.PILOT_X, 2.24, S.Z_YOKE_AXIS - 0.036),
              (+S.PILOT_X, 2.24, S.Z_YOKE_AXIS - 0.036), width=0.012, height=0.012,
              mat_name="forged_steel", col=col_prop, parent=root)

    # 2. Электромеханический винтовой актуатор закрылков (Flap Jackscrew Actuator — виден на 16_gearbox_cutaway!)
    make_cylinder("FlapActuator_ElectricMotor", radius=0.034, depth=0.115, segments=20, axis="X",
                  location=(-0.09, 2.28, 1.39), bevel=0.006,
                  mat_name="boxer_rocker_blue", col=col_prop, parent=root)
    make_box("FlapActuator_GearHead", size=(0.068, 0.064, 0.072),
             location=(0.0, 2.28, 1.39), bevel=0.008,
             mat_name="machined_aluminum", col=col_prop, parent=root)
    make_helical_gear("FlapActuator_WormGear", teeth=24, pitch_radius=0.028, width=0.016,
                      bore_radius=0.010, helix_deg=18.0, axis="Y",
                      location=(0.0, 2.24, 1.39), mat_name="bronze_gear", col=col_prop, parent=root)
    # Ходовой винт (Jackscrew) и бронзовая гайка-каретка с тягой к качалке закрылков
    make_cylinder("FlapActuator_Jackscrew", radius=0.012, depth=0.22, segments=16, axis="X",
                  location=(+0.13, 2.28, 1.39), mat_name="chrome", col=col_prop, parent=root)
    make_box("FlapActuator_BronzeNut", size=(0.044, 0.038, 0.038),
             location=(+0.15, 2.28, 1.39), bevel=0.005,
             mat_name="bronze_gear", col=col_prop, parent=root)
    make_box("FlapActuator_MountBracket", size=(0.032, 0.052, 0.16),
             location=(0.0, 2.28, 1.31), bevel=0.005,
             mat_name="aluminum_anodized", col=col_prop, parent=root)


def build_engine_and_prop_system(root):
    """Строит 4-цил. оппозитный Boxer 160 hp, мотораму, винт Ø1.88 м и систему привода/магнето/управления."""
    col_eng  = get_or_create_collection("06_Engine_Boxer_Flat4")
    col_prop = get_or_create_collection("07_PropDrive_Magnetos_Controls")

    _build_engine_mount(root, col_eng)
    piv_crank = _build_boxer_flat4_engine(root, col_eng)
    _build_propeller_and_accessory_controls(root, piv_crank, col_prop)
    return piv_crank
