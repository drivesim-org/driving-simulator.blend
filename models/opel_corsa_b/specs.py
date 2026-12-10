# -*- coding: utf-8 -*-
"""
Точные заводские геометрические параметры Opel Corsa B (S93, 1997 Facelift) —
5-дверный компактный биодизайновый хэтчбек на платформе GM4200,
поперечный 4-цилиндровый 8V турбодизель 1.5 TD (Isuzu X15DT / 4EC1-T, 67 л.с., FWD) +
5-МКПП Opel F15, 14" 5-лучевые «турбинные/лепестковые» диски Opel (165/65 R14, 4x100),
цвет Casablancaweiß (474) + брендинг DriveSim.org / Driving School.
"""

import os

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
TEX_DIR     = os.path.join(PROJECT_DIR, "textures")
RENDER_DIR  = os.path.join(PROJECT_DIR, "renders")
AUDIT_DIR   = os.path.join(PROJECT_DIR, "audit_renders")
EXPORT_DIR  = os.path.join(PROJECT_DIR, "export")
BLEND_PATH  = os.path.join(PROJECT_DIR, "Opel_Corsa_B_1997_15TD.blend")
WEB_ASSETS_DIR = "/home/user/Documents/driving-simulator.blend/docs/assets/opel_corsa_b"

# --- Основные заводские габариты Opel Corsa B (S93, 1997 Facelift, 5-дв. хэтчбек) ---
LENGTH         = 3.741
WIDTH          = 1.608
HALF_W         = WIDTH * 0.5        # 0.8040 м
HEIGHT_ROOF    = 1.420              # по центру крыши
WHEELBASE      = 2.443
FRONT_OVERHANG = 0.733
REAR_OVERHANG  = 0.565              # 2.443 + 0.733 + 0.565 = 3.741 м!

TRACK_FRONT    = 1.387
TRACK_REAR     = 1.388
HALF_TRACK_F   = TRACK_FRONT * 0.5  # 0.6935 м
HALF_TRACK_R   = TRACK_REAR * 0.5   # 0.6940 м

# Продольные координаты осей и бамперов (симметричная система: [-1.8705 .. +1.8705] = 3.741 м)
Y_FRONT_BUMPER =  1.8705
Y_FRONT_AXLE   =  Y_FRONT_BUMPER - FRONT_OVERHANG   # +1.1375
Y_REAR_AXLE    =  Y_FRONT_AXLE - WHEELBASE          # -1.3055
Y_REAR_BUMPER  =  Y_REAR_AXLE - REAR_OVERHANG       # -1.8705

# Продольные границы кузовных панелей 5-дверного хэтчбека Opel Corsa B (1997 Facelift)
Y_GRILLE_TOP     =  1.792   # передняя кромка капота над узкой чёрной щелью-решёткой Corsa B
Y_COWL           =  0.700   # основание лобового стекла / жабо
Y_DOOR_F_FRONT   =  0.680   # передний шов передней двери
Y_B_PILLAR       = -0.185   # центр средней стойки B
Y_DOOR_R_REAR    = -1.045   # задний верхний шов задней двери 5-дв. Corsa B (за ней — отдельная форточка C/D!)
Y_TAILGATE_TOP   = -1.520   # задняя округлая кромка крыши / верхние петли 5-й двери
Y_ROOF_REAR      =  Y_TAILGATE_TOP

# Высотные отметки (Z, метры)
Z_SILL_BOT     = 0.158
Z_FLOOR_BOT    = 0.190
Z_RUB_STRIP    = 0.448      # чёрный матовый защитный молдинг по дверям Corsa B
Z_BELT_FRONT   = 0.850
Z_BELT_REAR    = 0.892
Z_ROOF_PEAK    = HEIGHT_ROOF

# Колёса и шины (14" 5-лучевые «турбинные/лепестковые» диски Opel Corsa B, 4x100, 165/65 R14)
TIRE_WIDTH     = 0.165
TIRE_DIAMETER  = 0.570
TIRE_RADIUS    = TIRE_DIAMETER * 0.5   # 0.285
RIM_DIAMETER   = 0.3556                # 14"
RIM_RADIUS     = RIM_DIAMETER * 0.5    # 0.1778
ARCH_RADIUS_F  = 0.324
ARCH_RADIUS_R  = 0.324

PANEL_GAP      = 0.0035

# Точные пивоты всех 6 открываемых элементов 5-дверного хэтчбека Opel Corsa B
PIVOT_DOOR_FL  = (-0.732, Y_DOOR_F_FRONT - 0.014, 0.530)
PIVOT_DOOR_FR  = ( 0.732, Y_DOOR_F_FRONT - 0.014, 0.530)
PIVOT_DOOR_RL  = (-0.732, Y_B_PILLAR - 0.014,     0.530)
PIVOT_DOOR_RR  = ( 0.732, Y_B_PILLAR - 0.014,     0.530)
PIVOT_HOOD     = ( 0.000, Y_COWL + 0.042,         0.858)
PIVOT_TAILGATE = ( 0.000, Y_TAILGATE_TOP + 0.008, 1.368)
PIVOT_TRUNK    = PIVOT_TAILGATE

# Координаты поперечного 4-цилиндрового 8V турбодизеля 1.5 TD (Isuzu X15DT, 67 л.с.) и 5-МКПП Opel F15
Y_ENG_CENTER   =  1.230
Z_CRANK_AXIS   =  0.316
X_ENG_CENTER   =  0.135
CYL_PITCH      =  0.084     # 4 цилиндра Isuzu 4EC1-T / X15DT (76.0 x 82.0 мм = 1488 см³)
CYL_BORE       =  0.0760
CYL_STROKE     =  0.0820
X_FLYWHEEL     = -0.080
X_GEARBOX_END  = -0.445
Y_GBX_OUT_AXLE =  Y_FRONT_AXLE
Z_GBX_DIFF     =  0.296
