# -*- coding: utf-8 -*-
"""
Детальное моделирование внутренностей дизельного ДВС 1.9 TDI PD (AVF / AWX, 130 л.с., EA188)
для обучения механиков — точные заводские размеры (Ø79.5 мм x ход 95.5 мм, шаг цилиндров 88.0 мм,
порядок работы 1-3-4-2):
- Чугунный блок цилиндров с 4 расточенными гильзами, перегородками рубашки охлаждения,
  постелями коренных подшипников (5 бугелей с болтами!) и фланцем крепления к КПП 01E;
- Стальной кованый коленвал (5 коренных шеек, 4 шатунные шейки 0°-180°-180°-0°, 8 противовесов,
  хвостовик под шестерню ГРМ, задний фланец под двухмассовый маховик);
- 4 кованых шатуна (двутавровый стержень, разъемная нижняя головка с крышкой и 2 болтами, вкладыши);
- 4 литых алюминиевых поршня Ø79.5 мм с асимметричной дизельной камерой сгорания (omega bowl) в днище,
  3 поршневых кольца (2 компрессионных + 1 маслосъёмное) и поршневые пальцы со стопорными кольцами;
- Алюминиевый поддон картера с оребрением охлаждения, масляный насос с цепным приводом,
  маслоприёмник с сеткой и датчик уровня/температуры масла G266 в дне поддона;
- Многослойная металлическая прокладка ГБЦ (MLS), алюминиевая ГБЦ 8V с впускными/выпускными каналами;
- 8 клапанов (4 впускных Ø36 мм, 4 выпускных Ø31.5 мм) с тарелками, клапанными пружинами и гидрокомпенсаторами;
- Верхний распредвал (8 клапанных кулачков + 4 кулачка привода насос-форсунок!) с 5 крышками опор;
- Коромысла привода насос-форсунок на оси с регулировочными винтами;
- 4 насос-форсунки Bosch Pumpe-Düse (корпус, плунжер с возвратной пружиной, электромагнитный клапан,
  распылитель с медной уплотнительной шайбой, прижимной сухарь с болтом) + 4 свечи накаливания с шиной!
"""

import math
import bpy
import bmesh
from mathutils import Vector, Matrix

import specs as S
from geom_utils import (
    get_or_create_collection, make_empty, create_mesh_object,
    make_box, make_cylinder, make_hollow_cylinder, make_tube_along_points,
    make_coil_spring,
)


def _build_engine_block_with_bores(col, eng_root):
    """
    Строит настоящий чугунный блок цилиндров 1.9 TDI EA188 с 4 сквозными расточенными
    цилиндрами Ø79.5 мм, боковыми рёбрами жёсткости, задним фланцем колокола КПП и
    5 коренными бугелями с 10 болтами!
    """
    objs = []
    zc = S.Z_CRANK            # 0.370 м
    y_rear = S.Y_BLOCK_REAR   # 1.545 м
    y_front = S.Y_BLOCK_FRONT # 1.964 м
    blk_len = y_front - y_rear
    y_mid = 0.5 * (y_rear + y_front)
    z_deck = zc + S.ENG_BLOCK_HEIGHT  # 0.590 м — привалочная плоскость ГБЦ!

    # 1. Четыре толстостенные расточенные гильзы цилиндров (внутри видны поршни!)
    r_bore = S.ENG_BORE / 2.0  # 0.03975 м
    r_wall = r_bore + 0.0045
    cyl_h = S.ENG_BLOCK_HEIGHT - 0.068  # от zc+0.068 до z_deck
    z_cyl_mid = zc + 0.068 + cyl_h / 2.0
    for idx, yc in enumerate(S.Y_CYLS):
        objs.append(make_hollow_cylinder(
            f"Engine_CylinderBore_{idx+1}", r_outer=r_wall, r_inner=r_bore,
            depth=cyl_h, segments=36, axis="Z", location=(0.0, yc, z_cyl_mid),
            mat_name="machined_steel", col=col, parent=eng_root
        ))

    # 2. Внешние чугунные стенки блока цилиндров (разделены на левую, правую, переднюю, заднюю
    #    и верхнюю плиту с отверстиями — чтобы при скрытии одной стенки были видны цилиндры и КВ!)
    w_blk = 0.195  # полная ширина блока ~195 мм
    for side, tag in [(-1, "L"), (1, "R")]:
        # Верхняя рубашка охлаждения (стенка вдоль цилиндров)
        objs.append(make_box(f"Engine_Block_Wall_{tag}", size=(0.018, blk_len, S.ENG_BLOCK_HEIGHT - 0.012),
                             location=(side * (w_blk / 2.0 - 0.009), y_mid, zc + S.ENG_BLOCK_HEIGHT / 2.0),
                             bevel=0.003, mat_name="cast_iron_block", col=col, parent=eng_root))
        # Литейные продольные рёбра жёсткости и технологические заглушки водяной рубашки (freeze plugs!)
        for idx, yc in enumerate(S.Y_CYLS):
            objs.append(make_cylinder(f"Engine_Block_FreezePlug_{tag}_{idx+1}", radius=0.017, depth=0.006,
                                      segments=20, axis="X", location=(side * (w_blk / 2.0 + 0.002), yc, zc + 0.145),
                                      mat_name="machined_steel", col=col, parent=eng_root))
        # Нижняя юбка картера блока (фланец к поддону!)
        objs.append(make_box(f"Engine_Block_Skirt_{tag}", size=(0.022, blk_len, 0.068),
                             location=(side * 0.102, y_mid, zc - 0.022), bevel=0.004,
                             mat_name="cast_iron_block", col=col, parent=eng_root))

    # Передняя и задняя торцевые стенки блока + задний фланец стыковки с колоколом КПП
    objs.append(make_box("Engine_Block_FrontWall", size=(w_blk, 0.016, S.ENG_BLOCK_HEIGHT + 0.04),
                         location=(0.0, y_front - 0.008, zc + S.ENG_BLOCK_HEIGHT / 2.0 - 0.018),
                         bevel=0.003, mat_name="cast_iron_block", col=col, parent=eng_root))
    objs.append(make_hollow_cylinder("Engine_Block_BellhousingFlange", r_outer=0.172, r_inner=0.055,
                                     depth=0.020, segments=28, axis="Y",
                                     location=(0.0, y_rear + 0.010, zc + 0.02),
                                     mat_name="cast_iron_block", col=col, parent=eng_root))

    # 3. Пять коренных постелей (бугелей) коленвала с 10 болтами M10!
    y_mains = [
        S.Y_CYLS[0] + S.ENG_CYL_PITCH * 0.5,
        0.5 * (S.Y_CYLS[0] + S.Y_CYLS[1]),
        0.5 * (S.Y_CYLS[1] + S.Y_CYLS[2]),
        0.5 * (S.Y_CYLS[2] + S.Y_CYLS[3]),
        S.Y_CYLS[3] - S.ENG_CYL_PITCH * 0.5,
    ]
    for i, ym in enumerate(y_mains):
        # Верхняя перегородка блока + нижний съёмный бугель
        objs.append(make_box(f"Engine_MainBearing_Web_{i+1}", size=(0.175, 0.022, 0.065),
                             location=(0.0, ym, zc + 0.032), bevel=0.003,
                             mat_name="cast_iron_block", col=col, parent=eng_root))
        objs.append(make_box(f"Engine_MainBearing_Cap_{i+1}", size=(0.115, 0.022, 0.036),
                             location=(0.0, ym, zc - 0.034), bevel=0.004,
                             mat_name="forged_steel", col=col, parent=eng_root))
        for bx in [-0.042, 0.042]:
            objs.append(make_cylinder(f"Engine_MainCap_Bolt_{i+1}_{'L' if bx<0 else 'R'}",
                                      radius=0.006, depth=0.048, segments=6, axis="Z",
                                      location=(bx, ym, zc - 0.042),
                                      mat_name="machined_steel", col=col, parent=eng_root))

    # 4. Литой алюминиевый поддон картера с продольными рёбрами охлаждения, сливной пробкой и датчиком G266!
    objs.append(make_box("Engine_OilPan_UpperSkirt", size=(0.225, blk_len + 0.012, 0.065),
                         location=(0.0, y_mid, zc - 0.088), bevel=0.012,
                         mat_name="cast_aluminum", col=col, parent=eng_root))
    objs.append(make_box("Engine_OilPan_DeepSump", size=(0.215, 0.245, 0.075),
                         location=(0.0, y_rear + 0.145, zc - 0.142), bevel=0.018,
                         mat_name="cast_aluminum", col=col, parent=eng_root))
    # 5 литых продольных рёбер охлаждения снизу поддона (отлично видны на виде днища!)
    for kr in range(5):
        objs.append(make_box(f"Engine_OilPan_Fin_{kr+1}", size=(0.008, 0.205, 0.010),
                             location=(-0.072 + kr * 0.036, y_rear + 0.145, zc - 0.181),
                             bevel=0.002, mat_name="cast_aluminum", col=col, parent=eng_root))
    # Сливная пробка поддона M14 и датчик уровня масла G266
    objs.append(make_cylinder("Engine_OilPan_DrainPlug", radius=0.011, depth=0.014, segments=6,
                              axis="Y", location=(0.045, y_rear + 0.020, zc - 0.162),
                              mat_name="forged_steel", col=col, parent=eng_root))
    objs.append(make_cylinder("Engine_OilLevel_Sensor_G266", radius=0.028, depth=0.018, segments=18,
                              axis="Z", location=(0.0, y_rear + 0.155, zc - 0.184),
                              mat_name="trim_black_matte", col=col, parent=eng_root))

    # 5. Масляный насос с цепным приводом от коленвала и сетчатый маслоприёмник в поддоне!
    objs.append(make_box("Engine_OilPump_Housing", size=(0.088, 0.062, 0.056),
                         location=(0.02, S.Y_CYLS[0] - 0.01, zc - 0.095), bevel=0.008,
                         mat_name="cast_aluminum", col=col, parent=eng_root))
    objs.append(make_tube_along_points(
        "Engine_OilPickup_Tube",
        [(0.02, S.Y_CYLS[0] - 0.02, zc - 0.115), (0.01, y_mid - 0.04, zc - 0.148), (0.0, y_rear + 0.15, zc - 0.162)],
        radius=0.010, segments=10, samples=12, mat_name="trim_black_matte", col=col, parent=eng_root
    ))
    objs.append(make_cylinder("Engine_OilPickup_Strainer", radius=0.036, depth=0.018, segments=20,
                              axis="Z", location=(0.0, y_rear + 0.15, zc - 0.168),
                              mat_name="machined_steel", col=col, parent=eng_root))

    return objs, y_mains


def _build_crank_rods_pistons(col, eng_root, y_mains):
    """
    Коленвал, 4 шатуна и 4 поршня 1.9 TDI (порядок работы 1-3-4-2 -> кривошипы 0°, 180°, 180°, 0°!).
    Позиция угла КВ theta = 35° (чтобы все 4 поршня находились наглядно на разных высотах
    в цилиндрах — идеально для учебного разреза!).
    """
    objs = []
    zc = S.Z_CRANK
    crank_r = S.ENG_CRANK_R   # 47.75 мм
    rod_l = S.ENG_ROD_LEN     # 144.0 мм
    bore_r = S.ENG_BORE / 2.0 - 0.0004  # 39.35 мм

    # Пивот коленвала (можно вращать вокруг оси Y!)
    crank_piv = make_empty("Crankshaft_Pivot", location=(0.0, 0.5 * (S.Y_BLOCK_FRONT + S.Y_BLOCK_REAR), zc),
                           col=col, parent=eng_root, size=0.08)
    cpv = Vector(crank_piv.location)

    # 1. Пять коренных шеек (Ø54 мм) + передний носок под шестерню ГРМ + задний фланец маховика
    for i, ym in enumerate(y_mains):
        objs.append(make_cylinder(f"Crank_MainJournal_{i+1}", radius=0.027, depth=0.024, segments=24,
                                  axis="Y", location=Vector((0.0, ym, zc)) - cpv,
                                  mat_name="machined_steel", col=col, parent=crank_piv))
    # Передний хвостовик КВ (под шестерню ремня ГРМ и демпферный шкив)
    objs.append(make_cylinder("Crank_FrontSnout", radius=0.019, depth=0.068, segments=24,
                              axis="Y", location=Vector((0.0, S.Y_BLOCK_FRONT + 0.022, zc)) - cpv,
                              mat_name="machined_steel", col=col, parent=crank_piv))
    # Задний фланец КВ (на 6 болтов под двухмассовый маховик) + зубчатый венец датчика G28 (60-2)!
    objs.append(make_cylinder("Crank_RearFlange", radius=0.044, depth=0.016, segments=28,
                              axis="Y", location=Vector((0.0, S.Y_BLOCK_REAR - 0.006, zc)) - cpv,
                              mat_name="forged_steel", col=col, parent=crank_piv))
    objs.append(make_hollow_cylinder("Crank_TriggerWheel_60_2", r_outer=0.056, r_inner=0.038,
                                     depth=0.005, segments=48, axis="Y",
                                     location=Vector((0.0, S.Y_BLOCK_REAR + 0.014, zc)) - cpv,
                                     mat_name="forged_steel", col=col, parent=crank_piv))

    # Углы шатунных шеек (1-3-4-2 -> фазы: Цил1=0°, Цил2=180°, Цил3=180°, Цил4=0° + базовый угол 35°!)
    base_deg = 35.0
    phases_deg = [base_deg, base_deg + 180.0, base_deg + 180.0, base_deg]

    for idx, (yc, ph_deg) in enumerate(zip(S.Y_CYLS, phases_deg)):
        ang = math.radians(ph_deg)
        # Позиция шатунной шейки (в плоскости XZ, вращение вокруг Y)
        px = crank_r * math.sin(ang)
        pz = zc + crank_r * math.cos(ang)

        # Шатунная шейка Ø47.8 мм
        objs.append(make_cylinder(f"Crank_Pin_{idx+1}", radius=0.0239, depth=0.026, segments=24,
                                  axis="Y", location=Vector((px, yc, pz)) - cpv,
                                  mat_name="machined_steel", col=col, parent=crank_piv))

        # Две кованые каплевидно-секторные щеки-противовесы коленвала (вместо квадратных кирпичей!)
        for dy_w, wtag in [(-0.022, "R"), (0.022, "F")]:
            # Веерный полукруглый противовес с противоположной стороны от шатунной шейки + овальная щека к шейке!
            bm_cw = bmesh.new()
            n_cw = 20
            pts_2d = []
            # Полукруглый массивный веер противовеса (в сторону -ang, радиус 0.066 м)
            for k in range(11):
                a_s = -math.pi * 0.52 + math.pi * 1.04 * k / 10.0
                # Локальные координаты в плоскости щеки (u — поперёк, v — вдоль оси кривошипа; +v к шатунной шейке)
                pts_2d.append((0.066 * math.sin(a_s), -0.014 - 0.064 * math.cos(a_s)))
            # Плавное сужение к шейке кривошипа (+v = +0.062)
            for k in range(9):
                a_s = math.pi * 0.5 - math.pi * k / 8.0
                pts_2d.append((0.029 * math.sin(a_s), 0.044 + 0.026 * math.cos(a_s)))
            # Поворачиваем на угол кривошипа ang и выдавливаем по Y на 14 мм
            ca, sa = math.cos(ang), math.sin(ang)
            v_front, v_back = [], []
            for (u_l, v_l) in pts_2d:
                wx = u_l * ca + v_l * sa
                wz = zc - u_l * sa + v_l * ca
                v_front.append(bm_cw.verts.new(Vector((wx, yc + dy_w + 0.007, wz)) - cpv))
                v_back.append(bm_cw.verts.new(Vector((wx, yc + dy_w - 0.007, wz)) - cpv))
            bm_cw.faces.new(v_front)
            bm_cw.faces.new(list(reversed(v_back)))
            n_pts_cw = len(pts_2d)
            for k in range(n_pts_cw):
                k2 = (k + 1) % n_pts_cw
                bm_cw.faces.new((v_front[k], v_back[k], v_back[k2], v_front[k2]))
            bmesh.ops.bevel(bm_cw, geom=list(bm_cw.edges), offset=0.0025, segments=2, affect="EDGES", clamp_overlap=True)
            objs.append(create_mesh_object(f"Crank_Counterweight_{idx+1}_{wtag}", bm_cw,
                                           mat_name="forged_steel", col=col, parent=crank_piv,
                                           smooth=True, edge_split_deg=38.0))

        # Точная кинематика шатунно-поршневой группы!
        # Палец поршня на X = 0, Z_pin = pz + sqrt(L^2 - px^2)
        z_pin = pz + math.sqrt(max(1e-6, rod_l * rod_l - px * px))
        rod_ang = math.atan2(px, z_pin - pz)  # угол наклона шатуна вокруг оси Y

        # 2. Кованый шатун (большая головка с крышкой и 2 болтами + двутавровый стержень + малая головка!)
        rod_mid_x = 0.5 * px
        rod_mid_z = 0.5 * (pz + z_pin)
        # Нижняя головка шатуна (вокруг шатунной шейки) + 2 шатунных болта
        objs.append(make_hollow_cylinder(f"ConRod_BigEnd_{idx+1}", r_outer=0.032, r_inner=0.0242,
                                         depth=0.023, segments=24, axis="Y",
                                         location=(px, yc, pz), mat_name="forged_steel",
                                         col=col, parent=eng_root))
        for side_b, btag in [(-1, "L"), (1, "R")]:
            # Болты крышки шатуна перпендикулярны оси шатуна
            bx = px + side_b * 0.031 * math.cos(rod_ang)
            bz = pz - side_b * 0.031 * math.sin(rod_ang)
            objs.append(make_cylinder(f"ConRod_Bolt_{idx+1}_{btag}", radius=0.0042, depth=0.034,
                                      segments=8, axis="Z", location=(bx, yc, bz),
                                      rotation=(0.0, -rod_ang, 0.0), mat_name="machined_steel",
                                      col=col, parent=eng_root))
        # Стержень шатуна (I-beam)
        objs.append(make_box(f"ConRod_Beam_{idx+1}", size=(0.018, 0.015, rod_l - 0.044),
                             location=(rod_mid_x, yc, rod_mid_z), rotation=(0.0, -rod_ang, 0.0),
                             bevel=0.003, mat_name="forged_steel", col=col, parent=eng_root))
        # Верхняя головка шатуна (вокруг поршневого пальца Ø26 мм)
        objs.append(make_hollow_cylinder(f"ConRod_SmallEnd_{idx+1}", r_outer=0.019, r_inner=0.0132,
                                         depth=0.022, segments=20, axis="Y",
                                         location=(0.0, yc, z_pin), mat_name="forged_steel",
                                         col=col, parent=eng_root))

        # 3. Алюминиевый поршень 1.9 TDI Ø79.5 мм с ОМЕГА-КАМЕРОЙ СГОРАНИЯ В ДНИЩЕ, 3 КОЛЬЦАМИ И ПАЛЬЦЕМ!
        piston_h = 0.068
        z_crown = z_pin + 0.044  # компрессионная высота дизельного поршня 1.9 TDI ~44 мм!
        # Тело поршня со встроенной дизельной вихревой камерой сгорания (omega re-entrant bowl!)
        bm_p = bmesh.new()
        n_seg = 32
        # Профиль вращения поршня: снаружи вниз -> внутр. юбка -> свод снизу -> камера сгорания сверху!
        p_prof = [
            (0.000,   z_crown - 0.010),  # центральный конус омега-камеры сгорания!
            (0.010,   z_crown - 0.015),  # дно тороидальной камеры сгорания
            (0.022,   z_crown - 0.014),  # наружная стенка камеры сгорания
            (0.020,   z_crown),          # кромка камеры сгорания (re-entrant lip!)
            (bore_r,  z_crown),          # плоское днище поршня
            (bore_r,  z_crown - 0.008),  # жаровой пояс
            (bore_r - 0.003, z_crown - 0.010),  # канавка 1-го компрессионного кольца
            (bore_r,  z_crown - 0.012),
            (bore_r,  z_crown - 0.017),
            (bore_r - 0.003, z_crown - 0.019),  # канавка 2-го компрессионного кольца
            (bore_r,  z_crown - 0.021),
            (bore_r,  z_crown - 0.026),
            (bore_r - 0.003, z_crown - 0.029),  # канавка маслосъёмного кольца
            (bore_r,  z_crown - 0.032),
            (bore_r,  z_crown - piston_h),      # низ юбки поршня
            (bore_r - 0.006, z_crown - piston_h),
            (bore_r - 0.008, z_crown - 0.025),
            (0.000,   z_crown - 0.022),
        ]
        rings_p = []
        for k in range(n_seg):
            a = 2.0 * math.pi * k / n_seg
            ca, sa = math.cos(a), math.sin(a)
            rings_p.append([bm_p.verts.new((pr * ca, yc + pr * sa, pz_p)) for (pr, pz_p) in p_prof])
        for k in range(n_seg):
            k2 = (k + 1) % n_seg
            for j in range(len(p_prof) - 1):
                v0, v1, v2, v3 = rings_p[k][j], rings_p[k2][j], rings_p[k2][j + 1], rings_p[k][j + 1]
                if (v0.co - v1.co).length > 1e-6 or (v2.co - v3.co).length > 1e-6:
                    try:
                        bm_p.faces.new((v0, v1, v2, v3))
                    except ValueError:
                        pass
        objs.append(create_mesh_object(f"Piston_{idx+1}", bm_p, mat_name="machined_aluminum",
                                       col=col, parent=eng_root, smooth=True, edge_split_deg=35.0))

        # Три поршневых кольца (2 тёмно-стальных компрессионных + 1 маслосъёмное!)
        for r_i, (dz_r, r_th, r_mat) in enumerate([
            (0.010, 0.0018, "forged_steel"),
            (0.019, 0.0020, "forged_steel"),
            (0.0285, 0.0030, "chrome"),
        ]):
            objs.append(make_hollow_cylinder(f"Piston_{idx+1}_Ring_{r_i+1}", r_outer=bore_r + 0.0005,
                                             r_inner=bore_r - 0.0026, depth=r_th, segments=32,
                                             axis="Z", location=(0.0, yc, z_crown - dz_r),
                                             mat_name=r_mat, col=col, parent=eng_root))
        # Поршневой палец Ø26 мм (полый, полированная сталь!)
        objs.append(make_hollow_cylinder(f"Piston_{idx+1}_WristPin", r_outer=0.013, r_inner=0.0075,
                                         depth=0.066, segments=20, axis="Y",
                                         location=(0.0, yc, z_pin), mat_name="machined_steel",
                                         col=col, parent=eng_root))

    return objs, crank_piv


def _build_cylinder_head_valves_cam_pd(col, eng_root, y_mains):
    """
    Алюминиевая 8-клапанная ГБЦ 1.9 TDI PD (EA188) с полным ГРМ и системой Pumpe-Düse:
    - Прокладка ГБЦ (MLS 3-hole);
    - Алюминиевая ГБЦ с 10 болтами ГБЦ (M12 spline) и каналами;
    - 8 клапанов с пружинами, сухарями и гидрокомпенсаторами;
    - Распредвал (8 кулачков клапанов + 4 мощных кулачка привода насос-форсунок!) + 5 крышек опор;
    - Ось коромысел и 4 коромысла насос-форсунок с роликами;
    - 4 насос-форсунки Bosch Pumpe-Düse + 4 свечи накаливания с токопроводящей шиной!
    """
    objs = []
    z_deck = S.Z_CRANK + S.ENG_BLOCK_HEIGHT  # 0.590 м
    blk_len = S.Y_BLOCK_FRONT - S.Y_BLOCK_REAR
    y_mid = 0.5 * (S.Y_BLOCK_FRONT + S.Y_BLOCK_REAR)

    # 1. Металлическая прокладка ГБЦ (MLS)
    objs.append(make_box("Engine_HeadGasket_MLS", size=(0.198, blk_len + 0.004, 0.003),
                         location=(0.0, y_mid, z_deck + 0.0015),
                         mat_name="forged_steel", col=col, parent=eng_root))

    # 2. Алюминиевая ГБЦ (нижняя плита + боковые стенки, верх открыт под клапанной крышкой!)
    z_head_bot = z_deck + 0.003
    head_h = 0.132  # высота ГБЦ 1.9 TDI ~132 мм (верх ГБЦ на Z = 0.725 м)
    objs.append(make_box("Engine_CylinderHead_BasePlate", size=(0.205, blk_len, 0.042),
                         location=(0.0, y_mid, z_head_bot + 0.021), bevel=0.004,
                         mat_name="cast_aluminum", col=col, parent=eng_root))
    for side, tag in [(-1, "L"), (1, "R")]:
        objs.append(make_box(f"Engine_CylinderHead_SideWall_{tag}", size=(0.024, blk_len, head_h - 0.040),
                             location=(side * 0.092, y_mid, z_head_bot + 0.040 + (head_h - 0.040) / 2.0),
                             bevel=0.004, mat_name="cast_aluminum", col=col, parent=eng_root))
    for y_end, etag in [(S.Y_BLOCK_FRONT - 0.012, "Front"), (S.Y_BLOCK_REAR + 0.012, "Rear")]:
        objs.append(make_box(f"Engine_CylinderHead_EndWall_{etag}", size=(0.205, 0.024, head_h - 0.040),
                             location=(0.0, y_end, z_head_bot + 0.040 + (head_h - 0.040) / 2.0),
                             bevel=0.004, mat_name="cast_aluminum", col=col, parent=eng_root))

    # 10 болтов крепления ГБЦ (по 2 на каждую перегородку)
    for i, ym in enumerate(y_mains):
        for bx in [-0.068, 0.068]:
            objs.append(make_cylinder(f"Engine_HeadBolt_{i+1}_{'L' if bx<0 else 'R'}",
                                      radius=0.0075, depth=0.024, segments=12, axis="Z",
                                      location=(bx, ym, z_head_bot + 0.056),
                                      mat_name="forged_steel", col=col, parent=eng_root))

    # 3. Восемь клапанов (4 впускных + 4 выпускных), пружины и гидрокомпенсаторы!
    z_cam = z_head_bot + 0.118  # 0.711 м — ось распредвала
    for idx, yc in enumerate(S.Y_CYLS):
        for v_off, r_head, vtag in [(-0.020, 0.0180, "Intake"), (0.020, 0.0158, "Exhaust")]:
            yv = yc + v_off
            xv = 0.018  # клапаны смещены немного вправо (+X, к коллекторам), слева стоят PD-форсунки!
            # Тарелка клапана + стержень клапана
            objs.append(make_cylinder(f"Valve_{idx+1}_{vtag}_Head", radius=r_head, r_top=0.004,
                                      depth=0.006, segments=20, axis="Z",
                                      location=(xv, yv, z_head_bot + 0.002),
                                      mat_name="machined_steel", col=col, parent=eng_root))
            objs.append(make_cylinder(f"Valve_{idx+1}_{vtag}_Stem", radius=0.0035, depth=0.088,
                                      segments=12, axis="Z", location=(xv, yv, z_head_bot + 0.048),
                                      mat_name="machined_steel", col=col, parent=eng_root))
            # Клапанная пружина!
            objs.append(make_coil_spring(f"Valve_{idx+1}_{vtag}_Spring", radius=0.012, wire_radius=0.0020,
                                         height=0.040, turns=5.5, segs_per_turn=14, wire_segs=6,
                                         location=(xv, yv, z_head_bot + 0.062),
                                         mat_name="forged_steel", col=col, parent=eng_root))
            # Верхняя тарелка + гидрокомпенсатор (чернёная закалённая чашка Ø35 мм!)
            objs.append(make_cylinder(f"Hydraulic_Lifter_{idx+1}_{vtag}", radius=0.0165, depth=0.022,
                                      segments=20, axis="Z", location=(xv, yv, z_head_bot + 0.092),
                                      bevel=0.002, mat_name="forged_steel", col=col, parent=eng_root))

    # 4. Распредвал 1.9 TDI PD (12 кулачков: 8 клапанных + 4 мощных кулачка насос-форсунок!)
    cam_piv = make_empty("Camshaft_Pivot", location=(0.018, y_mid, z_cam), col=col, parent=eng_root, size=0.06)
    campv = Vector(cam_piv.location)
    objs.append(make_cylinder("Camshaft_MainShaft", radius=0.013, depth=blk_len + 0.065, segments=24,
                              axis="Y", location=Vector((0.018, y_mid + 0.012, z_cam)) - campv,
                              mat_name="machined_steel", col=col, parent=cam_piv))
    # 5 крышек опор распредвала
    for i, ym in enumerate(y_mains):
        objs.append(make_box(f"Camshaft_BearingCap_{i+1}", size=(0.068, 0.018, 0.026),
                             location=(0.018, ym, z_cam + 0.010), bevel=0.003,
                             mat_name="cast_aluminum", col=col, parent=eng_root))
    # 8 клапанных кулачков + 4 кулачка насос-форсунок (с эксцентриситетом по фазам 1-3-4-2!)
    cam_phases = [0.0, 270.0, 90.0, 180.0]
    for idx, (yc, cph) in enumerate(zip(S.Y_CYLS, cam_phases)):
        for dy_c, da_c, w_c, ctag in [
            (-0.020, 0.0,   0.012, "In"),
            ( 0.000, 120.0, 0.014, "PD"),  # Кулачок привода насос-форсунки!
            ( 0.020, 230.0, 0.012, "Ex"),
        ]:
            ang = math.radians(cph + da_c)
            # Яйцевидный профиль кулачка (базовый цилиндр + эксцентричный носик)
            objs.append(make_cylinder(f"CamLobe_{idx+1}_{ctag}_Base", radius=0.018, depth=w_c,
                                      segments=20, axis="Y",
                                      location=Vector((0.018, yc + dy_c, z_cam)) - campv,
                                      mat_name="machined_steel", col=col, parent=cam_piv))
            objs.append(make_cylinder(f"CamLobe_{idx+1}_{ctag}_Nose", radius=0.012, depth=w_c - 0.001,
                                      segments=16, axis="Y",
                                      location=Vector((0.018 + 0.011 * math.sin(ang), yc + dy_c, z_cam + 0.011 * math.cos(ang))) - campv,
                                      mat_name="machined_steel", col=col, parent=cam_piv))

    # 5. Ось коромысел и 4 коромысла насос-форсунок + 4 НАСОС-ФОРСУНКИ BOSCH PUMPE-DÜSE + 4 СВЕЧИ НАКАЛИВАНИЯ!
    objs.append(make_cylinder("PD_RockerShaft", radius=0.010, depth=blk_len - 0.05, segments=18,
                              axis="Y", location=(-0.018, y_mid, z_cam + 0.030),
                              mat_name="machined_steel", col=col, parent=eng_root))
    for idx, yc in enumerate(S.Y_CYLS):
        # Коромысло привода насос-форсунки (передаёт усилие с кулачка распредвала на плунжер PD!)
        objs.append(make_box(f"PD_RockerArm_{idx+1}", size=(0.068, 0.018, 0.018),
                             location=(-0.012, yc, z_cam + 0.032), bevel=0.003,
                             mat_name="forged_steel", col=col, parent=eng_root))
        # Регулировочный винт с контргайкой на коромысле
        objs.append(make_cylinder(f"PD_RockerAdjustScrew_{idx+1}", radius=0.005, depth=0.024,
                                  segments=8, axis="Z", location=(-0.038, yc, z_cam + 0.034),
                                  mat_name="machined_steel", col=col, parent=eng_root))
        # НАСОС-ФОРСУНКА BOSCH PUMPE-DÜSE (стоит под углом ~15° прямо в камеру сгорания!)
        x_pd = -0.036
        # Распылитель + медная шайба (выходит в камеру сгорания над омега-выемкой поршня!)
        objs.append(make_cylinder(f"PD_Injector_{idx+1}_Nozzle", radius=0.006, depth=0.035,
                                  segments=16, axis="Z", location=(x_pd + 0.014, yc, z_head_bot + 0.016),
                                  rotation=(0.0, 0.22, 0.0), mat_name="machined_steel", col=col, parent=eng_root))
        objs.append(make_cylinder(f"PD_Injector_{idx+1}_CopperWasher", radius=0.009, depth=0.003,
                                  segments=16, axis="Z", location=(x_pd + 0.016, yc, z_head_bot + 0.005),
                                  rotation=(0.0, 0.22, 0.0), mat_name="copper", col=col, parent=eng_root))
        # Основной корпус насос-форсунки + электромагнитный клапан (чёрная катушка сверху!)
        objs.append(make_cylinder(f"PD_Injector_{idx+1}_Body", radius=0.0145, depth=0.075,
                                  segments=20, axis="Z", location=(x_pd, yc, z_head_bot + 0.068),
                                  rotation=(0.0, 0.22, 0.0), mat_name="forged_steel", col=col, parent=eng_root))
        objs.append(make_box(f"PD_Injector_{idx+1}_Solenoid", size=(0.026, 0.024, 0.032),
                             location=(x_pd - 0.024, yc, z_head_bot + 0.095), bevel=0.004,
                             mat_name="trim_black_matte", col=col, parent=eng_root))
        # Пружина плунжера насос-форсунки (сверху под коромыслом!)
        objs.append(make_coil_spring(f"PD_Injector_{idx+1}_PlungerSpring", radius=0.009, wire_radius=0.0018,
                                     height=0.028, turns=4.5, segs_per_turn=12, wire_segs=6,
                                     location=(x_pd - 0.006, yc, z_head_bot + 0.118),
                                     mat_name="forged_steel", col=col, parent=eng_root))

        # СВЕЧА НАКАЛИВАНИЯ (аккуратная длина, шестигранник под ключ 10 мм + резиновый колпачок к шине питания!)
        objs.append(make_cylinder(f"GlowPlug_{idx+1}_Body", radius=0.0042, depth=0.068, segments=12,
                                  axis="X", location=(-0.078, yc + 0.018, z_head_bot + 0.038),
                                  rotation=(0.0, -0.52, 0.0), mat_name="machined_steel",
                                  col=col, parent=eng_root))
        objs.append(make_cylinder(f"GlowPlug_{idx+1}_Hex", radius=0.0068, depth=0.010, segments=6,
                                  axis="X", location=(-0.104, yc + 0.018, z_head_bot + 0.052),
                                  rotation=(0.0, -0.52, 0.0), mat_name="forged_steel",
                                  col=col, parent=eng_root))
        objs.append(make_cylinder(f"GlowPlug_{idx+1}_Boot", radius=0.0072, depth=0.018, segments=12,
                                  axis="X", location=(-0.114, yc + 0.018, z_head_bot + 0.058),
                                  rotation=(0.0, -0.52, 0.0), mat_name="rubber_black",
                                  col=col, parent=eng_root))

    # Общая пластиковая шина питания свечей накаливания (плотно надета на колпачки свечей!)
    objs.append(make_tube_along_points(
        "GlowPlug_BusBar_Harness",
        [(-0.120, S.Y_CYLS[0] + 0.018, z_head_bot + 0.062),
         (-0.120, S.Y_CYLS[3] + 0.018, z_head_bot + 0.062)],
        radius=0.0065, segments=8, samples=8, mat_name="trim_black_matte", col=col, parent=eng_root
    ))

    return objs, cam_piv


def build_engine_internals(root_parent):
    """Собирает полный внутренний узел двигателя 1.9 TDI PD AVF в коллекции 07_Engine_19TDI_Internals."""
    col_int = get_or_create_collection("07_Engine_19TDI_Internals")
    eng_root = make_empty("Engine_19TDI_AVF_Root", location=(0.0, 0.0, 0.0),
                          col=col_int, parent=root_parent, size=0.10)
    _, y_mains = _build_engine_block_with_bores(col_int, eng_root)
    _, crank_piv = _build_crank_rods_pistons(col_int, eng_root, y_mains)
    _, cam_piv = _build_cylinder_head_valves_cam_pd(col_int, eng_root, y_mains)
    return eng_root, crank_piv, cam_piv
