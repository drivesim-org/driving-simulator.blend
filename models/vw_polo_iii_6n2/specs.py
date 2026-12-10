# -*- coding: utf-8 -*-
"""
Точные заводские геометрические параметры VW Polo III GP (6N2, 2000) — 5-дверный хэтчбек (рестайлинг),
платформа VW A03 (PQ23), поперечный 3-цилиндровый турбодизель 1.4 TDI PD (AMF 75 л.с., насос-форсунки) +
5-МКПП, колёса VW Polo 6N2 14" 8-оконные (185/55 R14, 4x100), Candy White (LB9A) + DriveSim.org.
"""

import os

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
TEX_DIR     = os.path.join(PROJECT_DIR, "textures")
RENDER_DIR  = os.path.join(PROJECT_DIR, "renders")
AUDIT_DIR   = os.path.join(PROJECT_DIR, "audit_renders")
EXPORT_DIR  = os.path.join(PROJECT_DIR, "export")
BLEND_PATH  = os.path.join(PROJECT_DIR, "VW_Polo_III_6N2_2000_14TDI.blend")

# --- Основные заводские габариты VW Polo III GP (6N2, 2000, 5-дв. хэтчбек) ---
LENGTH         = 3.743
WIDTH          = 1.655
HALF_W         = WIDTH * 0.5        # 0.8275
HEIGHT_ROOF    = 1.420              # по центру крыши
WHEELBASE      = 2.407
FRONT_OVERHANG = 0.745
REAR_OVERHANG  = LENGTH - WHEELBASE - FRONT_OVERHANG  # 0.591 м (более пухлые бамперы 6N2 с нишей номера!)

TRACK_FRONT    = 1.380
TRACK_REAR     = 1.388
HALF_TRACK_F   = TRACK_FRONT * 0.5  # 0.690
HALF_TRACK_R   = TRACK_REAR * 0.5   # 0.694

# Продольные координаты осей и бамперов (оси идентичны 6N для идеального слайдера сравнения!)
Y_FRONT_BUMPER =  1.8825
Y_FRONT_AXLE   =  Y_FRONT_BUMPER - FRONT_OVERHANG   # +1.1375
Y_REAR_AXLE    =  Y_FRONT_AXLE - WHEELBASE          # -1.2695
Y_REAR_BUMPER  =  Y_REAR_AXLE - REAR_OVERHANG       # -1.8605

# Продольные границы кузовных панелей 5-дверного хэтчбека VW Polo III GP (6N2)
Y_GRILLE_TOP     =  1.832   # передняя кромка капота 6N2 с ПОЛУКРУГЛЫМ ВЫРЕЗОМ под эмблему VW!
Y_COWL           =  0.725   # основание лобового стекла / жабо
Y_DOOR_F_FRONT   =  0.705   # передний шов передней двери
Y_B_PILLAR       = -0.185   # центр средней стойки B
Y_DOOR_R_REAR    = -1.145   # задний верхний шов задней двери 5-дв. хэтчбека
Y_TAILGATE_TOP   = -1.500   # задняя кромка крыши / верхние петли 5-й двери хэтчбека
Y_ROOF_REAR      =  Y_TAILGATE_TOP

# Высотные отметки (Z, метры)
Z_SILL_BOT     = 0.155
Z_FLOOR_BOT    = 0.185
Z_RUB_STRIP    = 0.435      # окрашенный в белый цвет боковой молдинг дверей 6N2!
Z_BELT_FRONT   = 0.855
Z_BELT_REAR    = 0.892
Z_ROOF_PEAK    = HEIGHT_ROOF

# Колёса и шины (VW OEM 14" Polo 6N2 8-оконные — 185/55 R14, разболтовка 4x100!)
TIRE_WIDTH     = 0.185
TIRE_DIAMETER  = 0.560
TIRE_RADIUS    = TIRE_DIAMETER * 0.5   # 0.280
RIM_DIAMETER   = 0.3556                # 14"
RIM_RADIUS     = RIM_DIAMETER * 0.5    # 0.1778
ARCH_RADIUS_F  = 0.322
ARCH_RADIUS_R  = 0.322

PANEL_GAP      = 0.0035

# Точные пивоты всех 6 открываемых элементов 5-дверного хэтчбека VW Polo III GP (6N2)
PIVOT_DOOR_FL  = (-0.752, Y_DOOR_F_FRONT - 0.014, 0.530)
PIVOT_DOOR_FR  = ( 0.752, Y_DOOR_F_FRONT - 0.014, 0.530)
PIVOT_DOOR_RL  = (-0.752, Y_B_PILLAR - 0.014,     0.530)
PIVOT_DOOR_RR  = ( 0.752, Y_B_PILLAR - 0.014,     0.530)
PIVOT_HOOD     = ( 0.000, Y_COWL + 0.040,         0.865)
PIVOT_TAILGATE = ( 0.000, Y_TAILGATE_TOP + 0.008, 1.372)
PIVOT_TRUNK    = PIVOT_TAILGATE

# Координаты поперечного 3-цилиндрового турбодизеля 1.4 TDI PD (AMF, 75 л.с.) и 5-МКПП (платформа A03)
Y_ENG_CENTER   =  1.235
Z_CRANK_AXIS   =  0.312
X_ENG_CENTER   =  0.115
CYL_PITCH      =  0.088     # 3 цилиндра (79.5 x 95.5 мм = 1422 см³, фазы кривошипов 0°/120°/240°!)
CYL_BORE       =  0.0795
CYL_STROKE     =  0.0955
X_FLYWHEEL     = -0.086
X_GEARBOX_END  = -0.420
Y_GBX_OUT_AXLE =  Y_FRONT_AXLE
Z_GBX_DIFF     =  0.292
