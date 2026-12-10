# -*- coding: utf-8 -*-
"""
Точные заводские геометрические параметры VW Bora (1J2) Limousine / Седан (1999),
платформа PQ34 (A4), поперечный ДВС 1.9 TDI (AHF 110 л.с., ТНВД VP37) + 5-МКПП 02J,
колёса VW Avus II 16" (205/55 R16, 5x100), Candy White (LB9A) + брендинг DriveSim.org.
"""

import os

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
TEX_DIR     = os.path.join(PROJECT_DIR, "textures")
RENDER_DIR  = os.path.join(PROJECT_DIR, "renders")
AUDIT_DIR   = os.path.join(PROJECT_DIR, "audit_renders")
EXPORT_DIR  = os.path.join(PROJECT_DIR, "export")
BLEND_PATH  = os.path.join(PROJECT_DIR, "VW_Bora_1J2_1999_19TDI.blend")

# --- Основные заводские габариты VW Bora (1J2, 1999) ---
LENGTH         = 4.376
WIDTH          = 1.735
HALF_W         = WIDTH * 0.5        # 0.8675
HEIGHT_ROOF    = 1.460              # по центру крыши седана
WHEELBASE      = 2.515
FRONT_OVERHANG = 0.858
REAR_OVERHANG  = LENGTH - WHEELBASE - FRONT_OVERHANG  # 1.003 м (высокий багажник седана Bora!)

TRACK_FRONT    = 1.513
TRACK_REAR     = 1.494
HALF_TRACK_F   = TRACK_FRONT * 0.5  # 0.7565
HALF_TRACK_R   = TRACK_REAR * 0.5   # 0.7470

# Продольные координаты ключевых сечений (база и передняя ось 1-в-1 с платформой PQ34!)
Y_FRONT_BUMPER =  2.1985
Y_FRONT_AXLE   =  Y_FRONT_BUMPER - FRONT_OVERHANG   # +1.3405
Y_REAR_AXLE    =  Y_FRONT_AXLE - WHEELBASE          # -1.1745
Y_REAR_BUMPER  =  Y_REAR_AXLE - REAR_OVERHANG       # -2.1775

# Продольные границы кузовных панелей седана VW Bora (1J2)
Y_GRILLE_TOP     =  2.142   # передняя кромка капота Bora с полукруглой выемкой под эмблему VW
Y_COWL           =  0.905   # основание лобового стекла / жабо
Y_DOOR_F_FRONT   =  0.885   # передний шов передней двери
Y_B_PILLAR       = -0.075   # центр средней стойки B
Y_DOOR_R_REAR    = -1.115   # верхний задний шов задней двери седана (над задним колесом!)
Y_REAR_GLASS_TOP = -0.840   # задняя кромка крыши седана Bora
Y_TRUNK_FRONT    = -1.545   # основание заднего стекла / передний край крышки багажника
Y_TRUNK_LIP      = -2.115   # задняя кромка верхней деки крышки багажника

# Высотные отметки (Z, метры)
Z_SILL_BOT     = 0.165
Z_FLOOR_BOT    = 0.195
Z_RUB_STRIP    = 0.435
Z_BELT_FRONT   = 0.885
Z_BELT_REAR    = 0.942      # изящная подтянутая корма седана VW Bora (плавный скат к 0.906 на кромке багажника!)
Z_ROOF_PEAK    = HEIGHT_ROOF

# Колёса и шины (VW OEM Avus II 16" — 205/55 R16, 5x100)
TIRE_WIDTH     = 0.205
TIRE_DIAMETER  = 0.632
TIRE_RADIUS    = TIRE_DIAMETER * 0.5   # 0.316
RIM_DIAMETER   = 0.4064                # 16"
RIM_RADIUS     = RIM_DIAMETER * 0.5    # 0.2032
ARCH_RADIUS_F  = 0.358
ARCH_RADIUS_R  = 0.358

PANEL_GAP      = 0.0035

# Точные пивоты всех 6 открываемых элементов седана VW Bora (1J2)
PIVOT_DOOR_FL  = (-0.790, Y_DOOR_F_FRONT - 0.014, 0.560)
PIVOT_DOOR_FR  = ( 0.790, Y_DOOR_F_FRONT - 0.014, 0.560)
PIVOT_DOOR_RL  = (-0.790, Y_B_PILLAR - 0.014,     0.560)
PIVOT_DOOR_RR  = ( 0.790, Y_B_PILLAR - 0.014,     0.560)
PIVOT_HOOD     = ( 0.000, Y_COWL + 0.045,         0.895)
PIVOT_TRUNK    = ( 0.000, Y_TRUNK_FRONT - 0.025,  0.920)
PIVOT_TAILGATE = PIVOT_TRUNK  # алиас для совместимости утилит

# Координаты поперечного ДВС 1.9 TDI (AHF, 110 л.с.) и 5-МКПП 02J (PQ34)
Y_ENG_CENTER   = 1.445
Z_CRANK_AXIS   = 0.335
X_ENG_CENTER   = 0.130
CYL_PITCH      = 0.088
CYL_BORE       = 0.0795
CYL_STROKE     = 0.0955
X_FLYWHEEL     = -0.085
X_GEARBOX_END  = -0.445
Y_GBX_OUT_AXLE = 1.3405
Z_GBX_DIFF     = 0.318
