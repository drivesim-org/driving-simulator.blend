# -*- coding: utf-8 -*-
"""
Точные заводские геометрические параметры Opel Zafira A (T98, 1999 Original Shape, до-2001),
2.0 DTI 16V (X20DTL / Y20DTH, ECOTEC, ТНВД Bosch VP44) + поперечная 5-МКПП Opel F23,
7-местный компактвэн MPV (система трансформации Flex7: 2 + 3 + 2, FWD),
колёса 15" 5-лучевые литые Opel (195/65 R15, 5x110), цвет Casablancaweiß (474) + брендинг DriveSim.org.

Система координат (Blender, метры):
  +Y = вперёд (к переднему бамперу)
  -Y = назад (к высокой 5-й двери багажника компактвэна)
  +X = правый борт (пассажир LHD, сторона цепи ГРМ)
  -X = левый борт (водитель LHD, сторона 5-МКПП F23)
  +Z = вверх от плоскости дороги (Z = 0.0)
"""

import os

# --- Пути проекта ---
PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
TEX_DIR     = os.path.join(PROJECT_DIR, "textures")
RENDER_DIR  = os.path.join(PROJECT_DIR, "renders")
AUDIT_DIR   = os.path.join(PROJECT_DIR, "audit_renders")
EXPORT_DIR  = os.path.join(PROJECT_DIR, "export")
BLEND_PATH  = os.path.join(PROJECT_DIR, "Opel_Zafira_A_1999_20DTI.blend")

# --- Основные заводские габариты Opel Zafira A (T98, 1999 Original Shape) ---
LENGTH            = 4.317
WIDTH             = 1.742
HALF_W            = WIDTH * 0.5         # 0.871
HEIGHT_ROOF       = 1.634               # крыша по центру без рейлингов
HEIGHT_WITH_RAILS = 1.684               # габаритная высота с продольными рейлингами
WHEELBASE         = 2.694
FRONT_OVERHANG    = 0.818
REAR_OVERHANG     = LENGTH - WHEELBASE - FRONT_OVERHANG  # 0.805

TRACK_FRONT       = 1.470
TRACK_REAR        = 1.487
HALF_TRACK_F      = TRACK_FRONT * 0.5   # 0.7350
HALF_TRACK_R      = TRACK_REAR * 0.5    # 0.7435

# Продольные координаты ключевых сечений (+Y вперёд, центр автомобиля в Y = 0)
Y_FRONT_BUMPER =  LENGTH * 0.5                       # +2.1585
Y_REAR_BUMPER  = -LENGTH * 0.5                       # -2.1585
Y_FRONT_AXLE   =  Y_FRONT_BUMPER - FRONT_OVERHANG    # +1.3405
Y_REAR_AXLE    =  Y_FRONT_AXLE - WHEELBASE           # -1.3535

# Продольные границы кузовных панелей компактвэна Opel Zafira A (1999)
Y_GRILLE_TOP   =  2.065    # передняя кромка короткого капота над трапециевидной решёткой Opel
Y_COWL         =  1.250    # основание покатого панорамного лобового стекла
Y_DOOR_F_FRONT =  0.865    # передний шов передней двери (позади треугольной форточки A-стойки!)
Y_B_PILLAR     = -0.055    # центр средней стойки B (длина передней двери 0.920 м)
Y_DOOR_R_REAR  = -0.985    # задний шов задней двери (длина задней двери 0.930 м, обходит арку!)
Y_C_PILLAR_TOP = -1.060    # верх стойки C за задней дверью
Y_D_PILLAR_TOP = -1.890    # верх стойки D перед 5-й дверью
Y_TAILGATE_TOP = -1.945    # верхняя петля 5-й двери компактвэна

# Высотные отметки (Z, метры)
Z_SILL_BOT     = 0.180
Z_FLOOR_BOT    = 0.215
Z_RUB_STRIP    = 0.485     # чёрный боковой защитный молдинг по дверям и крыльям Zafira A
Z_BELT_FRONT   = 0.992     # поясная линия у основания передней двери / форточки
Z_BELT_REAR    = 1.035     # слегка восходящая поясная линия у D-стойки Zafira A
Z_ROOF_PEAK    = HEIGHT_ROOF

# Колёса и шины (Opel OEM 15" 5-лучевые литые диски 6J x 15, 5x110, шины 195/65 R15)
TIRE_WIDTH     = 0.195
TIRE_DIAMETER  = 0.635
TIRE_RADIUS    = TIRE_DIAMETER * 0.5    # 0.3175
RIM_DIAMETER   = 0.3810                 # 15"
RIM_RADIUS     = RIM_DIAMETER * 0.5     # 0.1905
ARCH_RADIUS_F  = 0.362
ARCH_RADIUS_R  = 0.362

# Реальные технологические зазоры кузова Opel T98
PANEL_GAP      = 0.0035

# Точные пивоты всех 6 открываемых элементов (4 двери, короткий капот, высокая 5-я дверь!)
PIVOT_DOOR_FL  = (-0.796, Y_DOOR_F_FRONT - 0.014, 0.620)
PIVOT_DOOR_FR  = ( 0.796, Y_DOOR_F_FRONT - 0.014, 0.620)
PIVOT_DOOR_RL  = (-0.796, Y_B_PILLAR - 0.014,     0.620)
PIVOT_DOOR_RR  = ( 0.796, Y_B_PILLAR - 0.014,     0.620)
PIVOT_HOOD     = ( 0.000, Y_COWL + 0.032,         1.002)
PIVOT_TAILGATE = ( 0.000, Y_TAILGATE_TOP + 0.012, 1.592)  # высокая 5-я дверь Zafira A открывается ВВЕРХ!

# Координаты поперечного ДВС Opel 2.0 DTI 16V (X20DTL / Y20DTH, ECOTEC) и 5-МКПП Opel F23
# Ось коленвала параллельна оси X! Блок смещён вправо (+X), 5-МКПП F23 — влево (-X).
Y_ENG_CENTER   = 1.485     # ось коленвала по Y (чуть впереди передней оси +1.3405!)
Z_CRANK_AXIS   = 0.368     # высота оси коленвала
X_ENG_CENTER   = 0.135     # центр 4-цилиндрового блока (цилиндры 1..4 от +0.2745 до -0.0045)
CYL_PITCH      = 0.093     # межцилиндровый шаг Opel 2.0 DTI (93 мм)
CYL_BORE       = 0.084     # диаметр цилиндра X20DTL / Y20DTH (84.0 мм)
CYL_STROKE     = 0.090     # ход поршня X20DTL / Y20DTH (90.0 мм -> 1995 см³)
X_FLYWHEEL     = -0.088    # плоскость маховика (левый торец блока)
X_GEARBOX_END  = -0.445    # левая торцевая крышка 5-й передачи Opel F23
Y_GBX_OUT_AXLE = Y_FRONT_AXLE  # ось дифференциала совпадает с передней осью (+1.3405)!
Z_GBX_DIFF     = 0.340     # высота оси выходных фланцев ШРУС
