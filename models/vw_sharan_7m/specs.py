# -*- coding: utf-8 -*-
"""
Точные заводские геометрические параметры VW Sharan I (7M, 1995–1999 Original Shape),
1.9 TDI (AFN, 110 л.с., ТНВД Bosch VP37) + поперечная 5-МКПП, 7-местный однообъёмный минивэн (MPV),
колёса 15" 9-спицевые VW OEM (195/65 R15, 5x112), Candy White (LB9A) + брендинг DriveSim.org.

Система координат (Blender, метры):
  +Y = вперёд (к переднему бамперу)
  -Y = назад (к высокой 5-й двери багажника MPV)
  +X = правый борт (пассажир LHD, сторона ремня ГРМ)
  -X = левый борт (водитель LHD, сторона 5-МКПП)
  +Z = вверх от плоскости дороги (Z = 0.0)
"""

import os

# --- Пути проекта ---
PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
TEX_DIR     = os.path.join(PROJECT_DIR, "textures")
RENDER_DIR  = os.path.join(PROJECT_DIR, "renders")
AUDIT_DIR   = os.path.join(PROJECT_DIR, "audit_renders")
EXPORT_DIR  = os.path.join(PROJECT_DIR, "export")
BLEND_PATH  = os.path.join(PROJECT_DIR, "VW_Sharan_I_7M_1997_19TDI.blend")

# --- Основные заводские габариты VW Sharan I (7M, 1995–1999) ---
LENGTH         = 4.620
WIDTH          = 1.810
HALF_W         = WIDTH * 0.5        # 0.905
HEIGHT_ROOF    = 1.760              # по центру крыши без рейлингов
WHEELBASE      = 2.835
FRONT_OVERHANG = 0.905
REAR_OVERHANG  = LENGTH - WHEELBASE - FRONT_OVERHANG  # 0.880

TRACK_FRONT    = 1.522
TRACK_REAR     = 1.516
HALF_TRACK_F   = TRACK_FRONT * 0.5  # 0.761
HALF_TRACK_R   = TRACK_REAR * 0.5   # 0.758

# Продольные координаты ключевых сечений (+Y вперёд, центр машины в Y=0)
Y_FRONT_BUMPER =  LENGTH * 0.5                      # +2.310
Y_REAR_BUMPER  = -LENGTH * 0.5                      # -2.310
Y_FRONT_AXLE   =  Y_FRONT_BUMPER - FRONT_OVERHANG   # +1.405
Y_REAR_AXLE    =  Y_FRONT_AXLE - WHEELBASE          # -1.430

# Продольные границы кузовных панелей однообъёмного MPV VW Sharan I (7M)
Y_GRILLE_TOP   =  2.222    # передняя кромка покатого капота над 3-ламельной решёткой VW
Y_COWL         =  1.360    # основание огромного лобового стекла (над передней осью!)
Y_DOOR_F_FRONT =  0.960    # передний шов передней двери (позади треугольной форточки A-стойки!)
Y_B_PILLAR     = -0.020    # центр средней стойки B (передняя дверь 0.98 м)
Y_DOOR_R_REAR  = -1.030    # задний шов задней двери (задняя дверь 1.01 м)
Y_C_PILLAR_TOP = -1.110    # верх C-стойки за задней дверью
Y_D_PILLAR_TOP = -2.010    # верх D-стойки у 5-й двери минивэна
Y_TAILGATE_TOP = -2.060    # верхняя петля высокой 5-й двери минивэна

# Высотные отметки (Z, метры)
Z_SILL_BOT     = 0.185
Z_FLOOR_BOT    = 0.220
Z_RUB_STRIP    = 0.510     # защитный молдинг в цвет кузова вдоль бортов Sharan 7M
Z_BELT_FRONT   = 1.038     # поясная линия у основания передней двери / форточки
Z_BELT_REAR    = 1.062     # поясная линия у D-стойки минивэна
Z_ROOF_PEAK    = HEIGHT_ROOF

# Колёса и шины (VW Sharan 7M OEM 15" 9-спицевое литьё — 195/65 R15, 5x112)
TIRE_WIDTH     = 0.195
TIRE_DIAMETER  = 0.635
TIRE_RADIUS    = TIRE_DIAMETER * 0.5   # 0.3175
RIM_DIAMETER   = 0.3810                # 15"
RIM_RADIUS     = RIM_DIAMETER * 0.5    # 0.1905
ARCH_RADIUS_F  = 0.364
ARCH_RADIUS_R  = 0.364

# Реальные технологические зазоры кузова VW 7M
PANEL_GAP      = 0.0035

# Точные пивоты всех 6 открываемых элементов (4 двери, короткий покатый капот, высокая 5-я дверь!)
PIVOT_DOOR_FL  = (-0.828, Y_DOOR_F_FRONT - 0.014, 0.640)
PIVOT_DOOR_FR  = ( 0.828, Y_DOOR_F_FRONT - 0.014, 0.640)
PIVOT_DOOR_RL  = (-0.828, Y_B_PILLAR - 0.014,     0.640)
PIVOT_DOOR_RR  = ( 0.828, Y_B_PILLAR - 0.014,     0.640)
PIVOT_HOOD     = ( 0.000, Y_COWL + 0.035,         1.055)
PIVOT_TAILGATE = ( 0.000, Y_TAILGATE_TOP + 0.012, 1.712)  # высокая 5-я дверь Sharan открывается ВВЕРХ!

# Координаты поперечного ДВС 1.9 TDI (AFN, 110 л.с.) и 5-МКПП (платформа VW 7M MPV!)
# Ось коленвала параллельна оси X! Блок смещён вправо (+X), КПП — влево (-X).
Y_ENG_CENTER   = 1.560     # ось коленвала по Y (чуть впереди передней оси +1.405!)
Z_CRANK_AXIS   = 0.375     # высота оси коленвала
X_ENG_CENTER   = 0.130     # центр 4-цилиндрового блока (цилиндры 1..4 от +0.262 до -0.002)
CYL_PITCH      = 0.088     # фирменный межцилиндровый шаг VW EA827/AFN (88 мм)
CYL_BORE       = 0.0795    # диаметр цилиндра 1.9 TDI (79.5 мм)
CYL_STROKE     = 0.0955    # ход поршня 1.9 TDI (95.5 мм)
X_FLYWHEEL     = -0.085    # плоскость двухмассового маховика DMF (левый торец блока)
X_GEARBOX_END  = -0.445    # левая крышка 5-й передачи МКПП
Y_GBX_OUT_AXLE = Y_FRONT_AXLE  # ось дифференциала совпадает с передней осью (+1.405)!
Z_GBX_DIFF     = 0.345     # высота оси выходных фланцев ШРУС
