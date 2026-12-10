# -*- coding: utf-8 -*-
"""
Точные заводские геометрические параметры VW Lupo (6X, 1998) — 3-дверный городской хэтчбек,
платформа VW A00, поперечный 3-цилиндровый турбодизель 1.4 TDI PD (AMF 75 л.с., насос-форсунки) +
5-МКПП, колёса VW Lupo 14" с 8 круглыми отверстиями (185/55 R14, 4x100), Candy White (LB9A) + DriveSim.org.
"""

import os

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
TEX_DIR     = os.path.join(PROJECT_DIR, "textures")
RENDER_DIR  = os.path.join(PROJECT_DIR, "renders")
AUDIT_DIR   = os.path.join(PROJECT_DIR, "audit_renders")
EXPORT_DIR  = os.path.join(PROJECT_DIR, "export")
BLEND_PATH  = os.path.join(PROJECT_DIR, "VW_Lupo_6X_1998_14TDI.blend")

# --- Основные заводские габариты VW Lupo (6X, 1998, 3-дв. хэтчбек, платформа A00) ---
LENGTH         = 3.527
WIDTH          = 1.639
HALF_W         = WIDTH * 0.5        # 0.8195
HEIGHT_ROOF    = 1.459              # высокий компактный городской хэтчбек!
WHEELBASE      = 2.323
FRONT_OVERHANG = 0.692
REAR_OVERHANG  = 0.512              # 2.323 + 0.692 + 0.512 = 3.527 м точно!

TRACK_FRONT    = 1.372
TRACK_REAR     = 1.376
HALF_TRACK_F   = TRACK_FRONT * 0.5  # 0.686
HALF_TRACK_R   = TRACK_REAR * 0.5   # 0.688

# Продольные координаты осей и бамперов (симметрично относительно Y = 0)
Y_FRONT_BUMPER =  LENGTH * 0.5                      # +1.7635
Y_FRONT_AXLE   =  Y_FRONT_BUMPER - FRONT_OVERHANG   # +1.0715
Y_REAR_AXLE    =  Y_FRONT_AXLE - WHEELBASE          # -1.2515
Y_REAR_BUMPER  =  Y_REAR_AXLE - REAR_OVERHANG       # -1.7635

# Продольные границы кузовных панелей 3-дверного хэтчбека VW Lupo (6X)
Y_GRILLE_TOP     =  1.690   # передняя кромка капота Lupo с полукруглым вырезом VW и арками над круглыми фарами!
Y_COWL           =  0.640   # основание лобового стекла / жабо
Y_DOOR_F_FRONT   =  0.620   # передний шов длинной передней двери 3-дверного кузова
Y_B_PILLAR       = -0.480   # центр стойки B (длинные передние двери 1.10 м, ЗАДНИХ ДВЕРЕЙ НЕТ!)
Y_REAR_WIN_FRONT = -0.500   # передний край глухого заднего бокового окна (без стекла)
Y_REAR_WIN_REAR  = -1.160   # задний край глухого заднего бокового окна
Y_TAILGATE_TOP   = -1.420   # задняя кромка крыши / верхние петли вертикальной 3-й двери хэтчбека
Y_ROOF_REAR      =  Y_TAILGATE_TOP

# Высотные отметки (Z, метры)
Z_SILL_BOT     = 0.160
Z_FLOOR_BOT    = 0.190
Z_RUB_STRIP    = 0.440      # тонкий боковой молдинг в цвет кузова на дверях и задних крыльях
Z_BELT_FRONT   = 0.875
Z_BELT_REAR    = 0.915
Z_ROOF_PEAK    = HEIGHT_ROOF

# Координаты культовой круглой передней оптики VW Lupo (6X)
HL_CENTER_X    = 0.545      # центр крупной круглой хрустальной фары
HL_CENTER_Z    = 0.625
HL_RADIUS      = 0.088      # R ≈ 88 мм
TURN_CENTER_X  = 0.375      # центр отдельного малого круглого поворотника (внутрь и чуть ниже!)
TURN_CENTER_Z  = 0.585
TURN_RADIUS    = 0.036      # R ≈ 36 мм
GRILLE_HALF_W  = 0.315      # короткая узкая матово-чёрная 2-ламельная решётка строго между поворотниками!

# Колёса и шины (VW OEM 14" Lupo 8-круглоотверстные — 185/55 R14, разболтовка 4x100!)
TIRE_WIDTH     = 0.185
TIRE_DIAMETER  = 0.560
TIRE_RADIUS    = TIRE_DIAMETER * 0.5   # 0.280
RIM_DIAMETER   = 0.3556                # 14"
RIM_RADIUS     = RIM_DIAMETER * 0.5    # 0.1778
ARCH_RADIUS_F  = 0.318
ARCH_RADIUS_R  = 0.318

PANEL_GAP      = 0.0035

# Точные пивоты всех 4 открываемых элементов 3-дверного хэтчбека VW Lupo (6X)
PIVOT_DOOR_FL  = (-0.744, Y_DOOR_F_FRONT - 0.014, 0.540)
PIVOT_DOOR_FR  = ( 0.744, Y_DOOR_F_FRONT - 0.014, 0.540)
PIVOT_HOOD     = ( 0.000, Y_COWL + 0.038,         0.885)
PIVOT_TAILGATE = ( 0.000, Y_TAILGATE_TOP + 0.008, 1.412)
PIVOT_TRUNK    = PIVOT_TAILGATE

# Координаты поперечного 3-цилиндрового турбодизеля 1.4 TDI PD (AMF, 75 л.с.) и 5-МКПП (платформа A00)
Y_ENG_CENTER   =  1.168
Z_CRANK_AXIS   =  0.312
X_ENG_CENTER   =  0.115
CYL_PITCH      =  0.088     # 3 цилиндра (79.5 x 95.5 мм = 1422 см³, фазы кривошипов 0°/120°/240°!)
CYL_BORE       =  0.0795
CYL_STROKE     =  0.0955
X_FLYWHEEL     = -0.086
X_GEARBOX_END  = -0.420
Y_GBX_OUT_AXLE =  Y_FRONT_AXLE
Z_GBX_DIFF     =  0.292
