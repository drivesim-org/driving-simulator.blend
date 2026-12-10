# -*- coding: utf-8 -*-
"""
Точные заводские геометрические параметры VW Golf IV (1J5) Variant (1999),
платформа PQ34 (A4), поперечный ДВС 1.9 TDI (AHF 110 л.с., ТНВД VP37) + 5-МКПП 02J,
колёса VW Montreal 16" (205/55 R16, 5x100), Candy White (LB9A) + брендинг DriveSim.org.

Система координат (Blender, метры):
  +Y = вперёд (к переднему бамперу)
  -Y = назад (к 5-й двери багажника универсала)
  +X = правый борт (пассажир LHD, сторона ремня ГРМ!)
  -X = левый борт (водитель LHD, сторона 5-МКПП 02J!)
  +Z = вверх от плоскости дороги (Z = 0.0)
"""

import os

# --- Пути проекта ---
PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
TEX_DIR     = os.path.join(PROJECT_DIR, "textures")
RENDER_DIR  = os.path.join(PROJECT_DIR, "renders")
AUDIT_DIR   = os.path.join(PROJECT_DIR, "audit_renders")
EXPORT_DIR  = os.path.join(PROJECT_DIR, "export")
BLEND_PATH  = os.path.join(PROJECT_DIR, "VW_Golf_IV_Variant_1999_19TDI.blend")

# --- Основные заводские габариты VW Golf IV Variant (1J5, 1999) ---
LENGTH         = 4.397
WIDTH          = 1.735
HALF_W         = WIDTH * 0.5        # 0.8675
HEIGHT_ROOF    = 1.473              # по центру крыши без рейлингов
WHEELBASE      = 2.515
FRONT_OVERHANG = 0.858
REAR_OVERHANG  = LENGTH - WHEELBASE - FRONT_OVERHANG  # 1.024 (удлинённый свес Variant!)

TRACK_FRONT    = 1.513
TRACK_REAR     = 1.494
HALF_TRACK_F   = TRACK_FRONT * 0.5  # 0.7565
HALF_TRACK_R   = TRACK_REAR * 0.5   # 0.7470

# Продольные координаты ключевых сечений (+Y вперёд, центр базы смещён так, чтобы центр машины был в Y=0)
Y_FRONT_BUMPER =  LENGTH * 0.5                      # +2.1985
Y_REAR_BUMPER  = -LENGTH * 0.5                      # -2.1985
Y_FRONT_AXLE   =  Y_FRONT_BUMPER - FRONT_OVERHANG   # +1.3405
Y_REAR_AXLE    =  Y_FRONT_AXLE - WHEELBASE          # -1.1745

# Продольные границы кузовных панелей Golf IV Variant (1J5)
Y_GRILLE_TOP   =  2.140    # передняя кромка капота (с полукруглой выемкой под эмблему VW!)
Y_COWL         =  0.905    # основание лобового стекла / жабо
Y_DOOR_F_FRONT =  0.885    # передний шов передней двери
Y_B_PILLAR     = -0.075    # центр средней стойки B (передняя дверь 0.96 м!)
Y_DOOR_R_REAR  = -0.965    # верхний задний шов задней двери (задняя дверь 0.89 м — как у 4-дв. хэтча!)
Y_C_PILLAR_TOP = -0.780    # верх C-стойки на крыше
Y_D_PILLAR_TOP = -1.960    # верх D-стойки у 5-й двери универсала
Y_TAILGATE_TOP = -2.010    # верхняя петля 5-й двери багажника универсала

# Высотные отметки (Z, метры)
Z_SILL_BOT     = 0.165
Z_FLOOR_BOT    = 0.195
Z_RUB_STRIP    = 0.435     # горизонтальный защитный молдинг Golf IV (ровный по всему борту!)
Z_BELT_FRONT   = 0.885     # поясная линия у основания стойки A
Z_BELT_REAR    = 0.945     # поясная линия у D-стойки универсала
Z_ROOF_PEAK    = HEIGHT_ROOF

# Колёса и шины (VW OEM Montreal 16" — 205/55 R16, 5x100)
TIRE_WIDTH     = 0.205
TIRE_DIAMETER  = 0.632
TIRE_RADIUS    = TIRE_DIAMETER * 0.5   # 0.316
RIM_DIAMETER   = 0.4064                # 16"
RIM_RADIUS     = RIM_DIAMETER * 0.5    # 0.2032
ARCH_RADIUS_F  = 0.358
ARCH_RADIUS_R  = 0.358

# Реальные технологические зазоры кузова VW PQ34
PANEL_GAP      = 0.0035

# Точные пивоты всех 6 открываемых элементов (4 двери, капот, верхнепетлевая 5-я дверь!)
PIVOT_DOOR_FL  = (-0.790, Y_DOOR_F_FRONT - 0.014, 0.560)
PIVOT_DOOR_FR  = ( 0.790, Y_DOOR_F_FRONT - 0.014, 0.560)
PIVOT_DOOR_RL  = (-0.790, Y_B_PILLAR - 0.014,     0.560)
PIVOT_DOOR_RR  = ( 0.790, Y_B_PILLAR - 0.014,     0.560)
PIVOT_HOOD     = ( 0.000, Y_COWL + 0.045,         0.895)
PIVOT_TAILGATE = ( 0.000, Y_TAILGATE_TOP + 0.010, 1.438)  # 5-я дверь универсала открывается ВВЕРХ!

# Координаты поперечного ДВС 1.9 TDI (AHF, 110 л.с.) и 5-МКПП 02J (платформа PQ34!)
# Ось коленвала параллельна оси X! Блок смещён вправо (+X), КПП 02J — влево (-X)!
Y_ENG_CENTER   = 1.445     # ось коленвала по продольной координате Y (чуть впереди передней оси +1.34!)
Z_CRANK_AXIS   = 0.335     # высота оси коленвала
X_ENG_CENTER   = 0.130     # центр 4-цилиндрового блока (цилиндры 1..4 от +0.262 до -0.002!)
CYL_PITCH      = 0.088     # фирменный межцилиндровый шаг VW EA827/EA113 (88 мм)
CYL_BORE       = 0.0795    # диаметр цилиндра 1.9 TDI (79.5 мм)
CYL_STROKE     = 0.0955    # ход поршня 1.9 TDI (95.5 мм)
X_FLYWHEEL     = -0.085    # плоскость двухмассового маховика DMF (левый торец блока!)
X_GEARBOX_END  = -0.445    # левая крышка 5-й передачи КПП 02J
Y_GBX_OUT_AXLE = 1.3405    # ось дифференциала совпадает с передней осью!
Z_GBX_DIFF     = 0.318     # высота оси выходных фланцев ШРУС
