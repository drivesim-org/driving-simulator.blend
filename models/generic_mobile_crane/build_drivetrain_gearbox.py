# -*- coding: utf-8 -*-
"""
Трансмиссия 6×6 автокрана (`generic_mobile_crane`) для учебного разреза `16_gearbox_cutaway.jpg`
и вида снизу `17_underbody.jpg`:
- автоматизированная 12-ступенчатая КПП (первичный/промежуточный/выходной валы,
  6 пар косозубых шестерён, бронзовые синхронизаторы);
- боковая КОРОБКА ОТБОРА МОЩНОСТИ (PTO) с отдельной косозубой шестернёй, муфтой включения
  и фланцем привода блока 3 аксиально-поршневых гидронасосов автокрана!;
- мощная 2-ступенчатая РАЗДАТОЧНАЯ КОРОБКА 6×6 с 3-шестерённым понижающим каскадом
  и блокируемым коническим межосевым дифференциалом (4 сателлита!);
- 3 массивных карданных вала 6×6 с крестовинами (передний к 1-му мосту с подвесным подшипником,
  средний ко 2-му проходному мосту и задний к 3-му управляемому мосту!).
"""

import math
import bpy
import bmesh
from mathutils import Vector

import specs as S
from geom_utils import (
    get_or_create_collection, make_empty, make_box, make_cylinder,
    make_hollow_cylinder, make_beam, make_rod, make_helical_gear, make_bevel_gear,
)


def _build_u_joint(name, pos, col, parent):
    """Создаёт детализированный карданный шарнир (крестовина + 2 вилки)."""
    x, y, z = pos
    make_cylinder(f"{name}_YokeF", radius=0.056, depth=0.075, segments=16, axis="Y",
                  location=(x, y + 0.04, z), bevel=0.006, mat_name="forged_steel", col=col, parent=parent)
    make_cylinder(f"{name}_YokeR", radius=0.056, depth=0.075, segments=16, axis="Y",
                  location=(x, y - 0.04, z), bevel=0.006, mat_name="forged_steel", col=col, parent=parent)
    make_cylinder(f"{name}_CrossX", radius=0.018, depth=0.115, segments=12, axis="X",
                  location=(x, y, z), mat_name="machined_steel", col=col, parent=parent)
    make_cylinder(f"{name}_CrossZ", radius=0.018, depth=0.115, segments=12, axis="Z",
                  location=(x, y, z), mat_name="machined_steel", col=col, parent=parent)


def build_drivetrain_and_gearbox(root, eng_root, crank_piv):
    """Строит КПП, раздатку 6×6, коробку отбора мощности (PTO) и все 3 карданных вала."""
    col_gbx = get_or_create_collection("08_TransferCase_6x6_PTO")

    zc = S.Z_CRANK_AXIS         # 1.240 (входной вал от маховика!)
    zt = S.Z_TRANSFER_OUT       # 0.780 (нижний выходной вал раздатки 6×6 на карданы!)
    yf = S.Y_GBX_FRONT          # -0.980
    ym = -1.620                 # стык КПП и раздаточной коробки 6×6 (за редуктором 2-го моста!)
    yr = S.Y_GBX_REAR           # -2.220

    # =========================================================================
    # 1. МОДУЛЬНЫЙ КОРПУС КПП, PTO И РАЗДАТКИ (левая/верхняя половины скрываются на разрезе 16!)
    # =========================================================================
    # Колокол сцепления (стыкуется вплотную к маховику дизеля Y = -0.96!)
    make_cylinder("Gbx_ClutchBellhousing", radius=0.225, r_top=0.185, depth=0.20, segments=28, axis="Y",
                  location=(0.0, yf - 0.08, zc), bevel=0.012, mat_name="cast_aluminum", col=col_gbx, parent=root)
    # Основной картер КПП (от Y = -1.16 до -1.62, строго выше 2-го моста Z = 0.98..1.44!)
    make_box("Gbx_MainCase_Right", (0.20, 0.50, 0.42),
             location=(+0.11, -1.39, zc - 0.03), bevel=0.016, mat_name="cast_aluminum", col=col_gbx, parent=root)
    make_box("Gbx_MainCase_LeftCover", (0.20, 0.50, 0.42),
             location=(-0.11, -1.39, zc - 0.03), bevel=0.016, mat_name="cast_aluminum", col=col_gbx, parent=root)

    # Картер раздаточной коробки 6×6 (от Y = -1.62 до -2.22, спускается за 2-м мостом от Z=1.42 до Z=0.64!)
    make_box("Transfer_Case_Right", (0.22, 0.58, 0.76),
             location=(+0.12, -1.92, 1.03), bevel=0.018, mat_name="cast_iron_block", col=col_gbx, parent=root)
    make_box("Transfer_Case_LeftCover", (0.22, 0.58, 0.76),
             location=(-0.12, -1.92, 1.03), bevel=0.018, mat_name="cast_iron_block", col=col_gbx, parent=root)
    # Картер боковой коробки отбора мощности (PTO) справа на КПП -> соединяет с блоком гидронасосов (+0.34, -0.98, 1.38)!
    make_box("PTO_Case_OuterCover", (0.24, 0.34, 0.28),
             location=(+0.26, -1.20, zc + 0.12), bevel=0.014, mat_name="cast_aluminum", col=col_gbx, parent=root)
    # Опорные траверсы крепления КПП и раздатки к лонжеронам рамы (X = ±0.56!)
    for ty in (-1.38, -1.92):
        make_beam(f"Transfer_FrameCrossMount_{ty:.2f}", (-S.FRAME_HALF_W, ty, 1.16),
                  (+S.FRAME_HALF_W, ty, 1.16), width=0.11, height=0.12, bevel=0.008,
                  mat_name="chassis_graphite", col=col_gbx, parent=root)

    # =========================================================================
    # 2. ВНУТРЕННИЕ ВАЛЫ, КОСОЗУБЫЕ ШЕСТЕРНИ И БРОНЗОВЫЕ СИНХРОНИЗАТОРЫ КПП (для 16_gearbox_cutaway.jpg!)
    # =========================================================================
    # Главный входной и вторичный валы КПП (на оси zc = 1.24)
    make_cylinder("Gbx_InputMainShaft", radius=0.032, depth=0.78, segments=20, axis="Y",
                  location=(0.0, -1.34, zc), mat_name="machined_steel", col=col_gbx, parent=root)
    # Нижний промежуточный вал КПП (на z = zc - 0.145 = 1.095)
    z_lay = zc - 0.145
    make_cylinder("Gbx_Layshaft", radius=0.028, depth=0.56, segments=18, axis="Y",
                  location=(0.0, -1.38, z_lay), mat_name="machined_steel", col=col_gbx, parent=root)

    # 5 пар косозубых шестерён + 3 бронзовых синхронизатора на главном и промежуточном валах!
    gear_ratios = [
        (-1.14, 0.056, 0.088, 22, 34),
        (-1.24, 0.064, 0.080, 26, 30),
        (-1.34, 0.072, 0.072, 28, 28),
        (-1.44, 0.082, 0.062, 32, 24),
        (-1.54, 0.090, 0.054, 36, 20),
    ]
    for gi, (gy, r_top, r_bot, t_top, t_bot) in enumerate(gear_ratios, start=1):
        make_helical_gear(f"Gbx_MainGear_{gi}", teeth=t_top, pitch_radius=r_top, width=0.036,
                          bore_radius=0.028, helix_deg=20.0, axis="Y", location=(0.0, gy, zc),
                          mat_name="machined_steel", col=col_gbx, parent=root)
        make_helical_gear(f"Gbx_LayGear_{gi}", teeth=t_bot, pitch_radius=r_bot, width=0.036,
                          bore_radius=0.024, helix_deg=-20.0, axis="Y", location=(0.0, gy, z_lay),
                          mat_name="machined_steel", col=col_gbx, parent=root)
        if gi in (1, 3, 5):
            make_hollow_cylinder(f"Gbx_SynchroRing_{gi}", r_outer=r_top * 0.85, r_inner=0.032,
                                 depth=0.026, segments=24, axis="Y", location=(0.0, gy + 0.044, zc),
                                 mat_name="synchro_bronze", col=col_gbx, parent=root)

    # =========================================================================
    # 3. КОРОБКА ОТБОРА МОЩНОСТИ (PTO) НА ПРИВОД ГИДРОНАСОСОВ АВТОКРАНА!
    # =========================================================================
    # Промежуточная и выходная косозубые шестерни PTO, уводящие мощность вправо-вверх к блоку гидронасосов!
    make_helical_gear("PTO_IdlerGear", teeth=26, pitch_radius=0.078, width=0.038, bore_radius=0.024,
                      helix_deg=-22.0, axis="Y", location=(+0.135, -1.24, zc + 0.07),
                      mat_name="machined_steel", col=col_gbx, parent=root)
    make_helical_gear("PTO_OutputGear", teeth=30, pitch_radius=0.088, width=0.040, bore_radius=0.026,
                      helix_deg=22.0, axis="Y", location=(+0.285, -1.24, zc + 0.14),
                      mat_name="machined_steel", col=col_gbx, parent=root)
    # Бронзовая скользящая муфта включения PTO и выходной вал к блоку гидронасосов (+0.34, -0.98, 1.38)!
    make_hollow_cylinder("PTO_EngageDogClutch", r_outer=0.062, r_inner=0.028, depth=0.044, segments=22, axis="Y",
                         location=(+0.285, -1.16, zc + 0.14), mat_name="synchro_bronze", col=col_gbx, parent=root)
    make_cylinder("PTO_DriveShaft", radius=0.028, depth=0.38, segments=18, axis="Y",
                  location=(+0.285, -1.14, zc + 0.14), mat_name="machined_steel", col=col_gbx, parent=root)
    make_cylinder("PTO_PumpCouplingFlange", radius=0.072, depth=0.05, segments=20, axis="Y",
                  location=(+0.305, -1.00, zc + 0.14), bevel=0.006, mat_name="pump_blue_housing", col=col_gbx, parent=root)

    # =========================================================================
    # 4. 2-СТУПЕНЧАТАЯ РАЗДАТОЧНАЯ КОРОБКА 6×6 С МЕЖОСЕВЫМ ДИФФЕРЕНЦИАЛОМ!
    # =========================================================================
    # Входной верхний вал раздатки (zc = 1.24), промежуточный (z = 1.01), нижний выходной (zt = 0.78)!
    z_tr_mid = 0.5 * (zc + zt)   # 1.010
    make_cylinder("Transfer_InputShaft", radius=0.036, depth=0.52, segments=20, axis="Y",
                  location=(0.0, -1.86, zc), mat_name="machined_steel", col=col_gbx, parent=root)
    make_cylinder("Transfer_IdlerShaft", radius=0.036, depth=0.46, segments=20, axis="Y",
                  location=(0.0, -1.90, z_tr_mid), mat_name="machined_steel", col=col_gbx, parent=root)
    make_cylinder("Transfer_OutputShaft", radius=0.038, depth=0.66, segments=20, axis="Y",
                  location=(0.0, -1.92, zt), mat_name="machined_steel", col=col_gbx, parent=root)

    # 2 диапазона раздатки (Высокий шоссейный 80 км/ч + Пониженный вездеходный Off-Road 6×6!)
    # Понижающий 3-шестерённый вертикальный каскад:
    make_helical_gear("Transfer_HighGear_Top", teeth=30, pitch_radius=0.105, width=0.052, bore_radius=0.036,
                      helix_deg=18.0, axis="Y", location=(0.0, -1.80, zc),
                      mat_name="machined_steel", col=col_gbx, parent=root)
    make_helical_gear("Transfer_LowGear_Top", teeth=20, pitch_radius=0.072, width=0.052, bore_radius=0.036,
                      helix_deg=18.0, axis="Y", location=(0.0, -1.98, zc),
                      mat_name="machined_steel", col=col_gbx, parent=root)
    make_hollow_cylinder("Transfer_RangeSynchro", r_outer=0.088, r_inner=0.038, depth=0.048, segments=24, axis="Y",
                         location=(0.0, -1.89, zc), mat_name="synchro_bronze", col=col_gbx, parent=root)

    make_helical_gear("Transfer_IdlerGear_Big", teeth=36, pitch_radius=0.125, width=0.056, bore_radius=0.036,
                      helix_deg=-18.0, axis="Y", location=(0.0, -1.80, z_tr_mid),
                      mat_name="machined_steel", col=col_gbx, parent=root)
    make_helical_gear("Transfer_IdlerGear_Low", teeth=44, pitch_radius=0.152, width=0.052, bore_radius=0.036,
                      helix_deg=-18.0, axis="Y", location=(0.0, -1.98, z_tr_mid),
                      mat_name="forged_steel", col=col_gbx, parent=root)

    make_helical_gear("Transfer_OutputGear_Main", teeth=34, pitch_radius=0.118, width=0.058, bore_radius=0.038,
                      helix_deg=18.0, axis="Y", location=(0.0, -1.80, zt),
                      mat_name="machined_steel", col=col_gbx, parent=root)

    # Блокируемый конический МЕЖОСЕВОЙ ДИФФЕРЕНЦИАЛ (4 конические шестерни-сателлита + пневмомуфта блокировки!)
    ydiff = -2.02
    make_hollow_cylinder("Transfer_CenterDiff_Cage", r_outer=0.115, r_inner=0.088, depth=0.14, segments=24, axis="Y",
                         location=(0.0, ydiff, zt), mat_name="forged_steel", col=col_gbx, parent=root)
    # 2 полуосевые конические шестерни (вперёд на оси 1-2 и назад на ось 3)
    make_bevel_gear("Transfer_DiffSideGear_F", teeth=16, r_outer=0.068, r_inner=0.042, height=0.032, bore=0.026,
                    axis="Y", location=(0.0, ydiff + 0.042, zt), rotation=(math.pi, 0.0, 0.0),
                    mat_name="machined_steel", col=col_gbx, parent=root)
    make_bevel_gear("Transfer_DiffSideGear_R", teeth=16, r_outer=0.068, r_inner=0.042, height=0.032, bore=0.026,
                    axis="Y", location=(0.0, ydiff - 0.042, zt),
                    mat_name="machined_steel", col=col_gbx, parent=root)
    # 2 сателлита на оси дифференциала
    make_bevel_gear("Transfer_DiffSpider_Top", teeth=12, r_outer=0.048, r_inner=0.028, height=0.028, bore=0.016,
                    axis="Z", location=(0.0, ydiff, zt + 0.048), rotation=(math.pi, 0.0, 0.0),
                    mat_name="synchro_bronze", col=col_gbx, parent=root)
    make_bevel_gear("Transfer_DiffSpider_Bot", teeth=12, r_outer=0.048, r_inner=0.028, height=0.028, bore=0.016,
                    axis="Z", location=(0.0, ydiff, zt - 0.048),
                    mat_name="synchro_bronze", col=col_gbx, parent=root)
    # Механизм пневмоблокировки межосевого дифференциала 6×6
    make_hollow_cylinder("Transfer_DiffLockCollar", r_outer=0.072, r_inner=0.038, depth=0.044, segments=22, axis="Y",
                         location=(0.0, ydiff - 0.105, zt), mat_name="synchro_bronze", col=col_gbx, parent=root)
    make_cylinder("Transfer_DiffLockActuator", radius=0.042, depth=0.11, segments=16, axis="X",
                  location=(+0.16, ydiff - 0.105, zt), mat_name="paint_cobalt_blue", col=col_gbx, parent=root)

    # =========================================================================
    # 5. ТРИ МАССИВНЫХ КАРДАННЫХ ВАЛА 6×6 (отлично видны в 17_underbody.jpg!)
    # =========================================================================
    # 1) Средний карданный вал: раздатка (Y=-1.60, Z=0.78) -> задний фланец 2-го проходного моста (Y=-1.52, Z=0.73)
    _build_u_joint("Propshaft_Mid_UJoint", (0.0, -1.58, 0.755), col_gbx, root)
    make_rod("Propshaft_Mid_Tube", (0.0, -1.64, zt), (0.0, -1.50, S.Z_AXLE + 0.05),
             radius=0.044, segments=18, mat_name="forged_steel", col=col_gbx, parent=root)

    # 2) Задний карданный вал: раздатка (Y=-2.22, Z=0.78) -> передний фланец 3-го моста (Y=-2.71, Z=0.72)
    _build_u_joint("Propshaft_Rear_UJointF", (0.0, -2.23, zt), col_gbx, root)
    _build_u_joint("Propshaft_Rear_UJointR", (0.0, -2.70, S.Z_AXLE + 0.04), col_gbx, root)
    make_rod("Propshaft_Rear_Tube", (0.0, -2.23, zt), (0.0, -2.70, S.Z_AXLE + 0.04),
             radius=0.045, segments=18, mat_name="forged_steel", col=col_gbx, parent=root)

    # 3) Длинный передний карданный вал 6×6: от переднего фланца проходного 2-го моста (Y=-1.05, Z=0.73)
    #    вперёд под поддоном двигателя и передним аутригером до 1-го управляемого моста (Y=+1.11, Z=0.72)!
    _build_u_joint("Propshaft_Front_UJointR", (0.0, -1.04, S.Z_AXLE + 0.05), col_gbx, root)
    _build_u_joint("Propshaft_Front_UJointM", (0.0, +0.02, 0.73), col_gbx, root)
    _build_u_joint("Propshaft_Front_UJointF", (0.0, +1.10, S.Z_AXLE + 0.04), col_gbx, root)
    make_rod("Propshaft_Front_TubeR", (0.0, -1.04, S.Z_AXLE + 0.05), (0.0, +0.02, 0.73),
             radius=0.045, segments=18, mat_name="forged_steel", col=col_gbx, parent=root)
    make_rod("Propshaft_Front_TubeF", (0.0, +0.02, 0.73), (0.0, +1.10, S.Z_AXLE + 0.04),
             radius=0.045, segments=18, mat_name="forged_steel", col=col_gbx, parent=root)
    # Промежуточный подвесной подшипник переднего кардана (прочно закреплён к нижней балке рамы!)
    make_cylinder("Propshaft_CenterBearing", radius=0.072, depth=0.08, segments=20, axis="Y",
                  location=(0.0, +0.02, 0.73), mat_name="chassis_graphite", col=col_gbx, parent=root)
    for sx in (-1, 1):
        make_beam(f"Propshaft_BearingStrut_{sx:+d}", (sx * 0.06, +0.02, 0.76),
                  (sx * 0.44, +0.02, S.Z_FRAME_BOT - 0.04), width=0.05, height=0.05,
                  mat_name="chassis_graphite", col=col_gbx, parent=root)
