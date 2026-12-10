# -*- coding: utf-8 -*-
"""
Геометрические параметры немецкого пожарного автомобиля HLF 20/16
(Hilfeleistungslöschgruppenfahrzeug, FEUERWEHR 112) на базе шасси
Mercedes-Benz Actros MP1 4x2 (16 т).

Система координат (Blender, метры):
  +Y = вперёд (к белому бамперу и трапециевидной решётке)
  -Y = назад (к насосному отсеку, латунным разъёмам Storz и откидной ступеньке)
  +X = правый борт (командир расчёта, лестница на крыше, задняя лестница доступа)
  -X = левый борт (водитель LHD, руль, пеналы всасывающих рукавов на крыше)
  +Z = вверх от уровня земли (Z = 0.0)

Целевые габариты: длина ~7.80 м, ширина 2.50 м, высота 3.25 м.
"""

import os

# --- Пути проекта ---
PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
TEX_DIR     = os.path.join(PROJECT_DIR, "textures")
RENDER_DIR  = os.path.join(PROJECT_DIR, "renders")
EXPORT_DIR  = os.path.join(PROJECT_DIR, "export")
BLEND_PATH  = os.path.join(PROJECT_DIR, "EM_Fire_HLF.blend")
GLB_PATH    = os.path.join(EXPORT_DIR, "em_fire_hlf.glb")

# --- Основные габариты HLF 20/16 ---
LENGTH         = 7.800
WIDTH          = 2.500
HALF_W         = WIDTH * 0.5          # 1.250
HALF_CAB_W     = 1.225                # ширина кабины и надстройки 2.450 м
HEIGHT_CAB     = 2.980                # крыша кабины (средневысокая Gruppenkabine)
HEIGHT_BODY    = 3.020                # крыша пожарной надстройки (Geräteaufbau)
HEIGHT_TOTAL   = 3.250                # общая высота по маякам / трёхколенной лестнице

WHEELBASE      = 4.200                # классическая база HLF 20/16 (4200 мм)
FRONT_OVERHANG = 1.440                # унаследован от Actros MP1 (1440 мм)
REAR_OVERHANG  = LENGTH - WHEELBASE - FRONT_OVERHANG  # 2.160 м

# --- Продольные координаты ключевых осей (+Y вперёд, центр в Y = 0) ---
Y_FRONT_BUMPER =  LENGTH * 0.5                        # +3.900
Y_REAR_END     = -LENGTH * 0.5                        # -3.900
Y_FRONT_AXLE   =  Y_FRONT_BUMPER - FRONT_OVERHANG     # +2.460
Y_REAR_AXLE    =  Y_FRONT_AXLE - WHEELBASE            # -1.740

# Сдвиг передней части относительно оригинального mb_actros_mp1 (+0.910 м!)
DY_FRONT       =  Y_FRONT_BUMPER - 2.990              # +0.910

# --- Лестничная рама шасси (2 стальных лонжерона С-профиля, унаследовано от Actros MP1) ---
FRAME_HALF_W_OUT = 0.430              # наружная грань лонжеронов (860 мм)
FRAME_FLANGE_W   = 0.090
FRAME_HALF_W_IN  = FRAME_HALF_W_OUT - FRAME_FLANGE_W  # 0.340
Z_FRAME_TOP      = 1.020
Z_FRAME_BOT      = 0.740
Y_FRAME_FRONT    =  3.770             # 2.860 + 0.910
Y_FRAME_REAR     = -3.820             # до самого заднего торца надстройки

# --- Колёса и шины 315/80 R22.5 (Ø 1.070 м, R = 0.535 м — от Actros MP1!) ---
TIRE_WIDTH       = 0.315
TIRE_DIAMETER    = 1.070
TIRE_RADIUS      = TIRE_DIAMETER * 0.5  # 0.535
RIM_DIAMETER     = 0.5715               # 22.5"
RIM_RADIUS       = RIM_DIAMETER * 0.5   # 0.28575

HALF_TRACK_F     = 1.070                # передняя односкатная ось
HALF_TRACK_R_OUT = 1.075                # задняя двускатная — наружное колесо
HALF_TRACK_R_IN  = 0.715                # задняя двускатная — внутреннее колесо
BRAKE_ROTOR_R    = 0.215                # дисковый тормоз Ø430 мм

# --- Геометрия удлинённой кабины расчёта (Gruppenkabine 1+8) ---
Y_CAB_FRONT      = 3.830                # 2.920 + 0.910
Y_DOOR_F_FRONT   = 3.450                # передний край передней двери (2.540 + 0.910)
Y_DOOR_F_REAR    = 2.330                # задний край передней двери (1.420 + 0.910, ширина 1.12 м)
Y_DOOR_R_FRONT   = 1.820                # передний край задней двери расчёта (за передней аркой!)
Y_DOOR_R_REAR    = 0.840                # задний край задней двери расчёта (ширина 0.98 м)
Y_CAB_REAR       = 0.620                # задняя стенка кабины расчёта (длина кабины 3.21 м!)

# Высотные отметки кабины HLF 20/16
Z_BUMPER_BOT     = 0.400
Z_BUMPER_TOP     = 1.160
Z_CAB_BOT        = 1.180
Z_CAB_FLOOR      = 1.420
Z_GRILLE_BOT     = 1.210
Z_GRILLE_TOP     = 1.740
Z_WS_BOT         = 2.040
Z_WS_TOP         = 2.800
Z_CAB_ROOF_EDGE  = 2.910
Z_CAB_ROOF_TOP   = HEIGHT_CAB           # 2.980

# --- Геометрия модульной пожарной надстройки (Geräteaufbau) ---
Y_BODY_FRONT     =  0.580               # стык с кабиной через резиновый компенсатор 40 мм
Y_BODY_REAR      = -3.820               # задняя плоскость надстройки (ступенька выступает до -3.900)
Z_BODY_SKIRT_BOT =  0.500               # нижний край глубоких отсеков G1/G2 и G5/G6
Z_BODY_TOP       =  HEIGHT_BODY         # 3.020

# Продольные границы 3 боковых отсеков с алюминиевыми рольставнями (на каждый борт!)
BAY_FRONT_Y      = (-1.040,  0.460)     # G1/G2: глубокий передний отсек (1.50 м)
BAY_MID_Y        = (-2.400, -1.080)     # G3/G4: средний отсек над задней колёсной аркой (1.32 м)
BAY_REAR_Y       = (-3.720, -2.440)     # G5/G6: глубокий задний отсек (1.28 м)

# --- Координаты продольного дизеля V6 OM 501 LA и КПП (сдвиг +0.910 м от Actros MP1) ---
X_CRANK_AXIS     = 0.000
Z_CRANK_AXIS     = 0.880
Y_ENG_CENTER     = 1.820 + DY_FRONT     # +2.730
Y_CYL_PAIRS      = [2.060 + DY_FRONT, 1.820 + DY_FRONT, 1.580 + DY_FRONT]
V6_BANK_STAGGER  = 0.032
V6_HALF_ANGLE    = 45.0
Y_RADIATOR       = 2.540 + DY_FRONT     # +3.450
Y_GBX_FRONT      = 1.340 + DY_FRONT     # +2.250
Y_GBX_REAR       = 0.180 + DY_FRONT     # +1.090

# --- Точные пивоты подвижных/открываемых узлов ---
PIVOT_DOOR_FL    = (-1.205, Y_DOOR_F_FRONT - 0.015, 1.780)
PIVOT_DOOR_FR    = ( 1.205, Y_DOOR_F_FRONT - 0.015, 1.780)
PIVOT_DOOR_RL    = (-1.205, Y_DOOR_R_FRONT - 0.015, 1.780)
PIVOT_DOOR_RR    = ( 1.205, Y_DOOR_R_FRONT - 0.015, 1.780)

PIVOT_LIGHTBAR   = ( 0.000, 3.300, Z_CAB_ROOF_TOP)
PIVOT_BEACON_L   = (-0.780, 0.000, 0.125)   # локально к Lightbar
PIVOT_BEACON_R   = ( 0.780, 0.000, 0.125)   # локально к Lightbar

PANEL_GAP        = 0.004
