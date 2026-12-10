# -*- coding: utf-8 -*-
"""
Построение кузова и всех 6 открываемых узлов 12-метрового пригородного автобуса
Setra S 315 NF (1996, MultiClass 300, 2-дверный Überlandbus) · ливрея DriveSim Regional!

Строго без стёкол в панорамных окнах и дверях — только чёрные резиновые уплотнители,
тонкие вертикальные оконные стойки и верхние откидные форточные планки, чтобы весь
пригородный салон с высокими креслами Setra и багажными полками просматривался насквозь!

Все 6 анимированных узлов рига Setra_S315NF_Root:
- open_door_FL: передняя пригородная выносно-сдвижная дверь (Aussenschwenktür, +X передний свес);
- open_door_FR: широкая средняя двустворчатая выносно-сдвижная дверь (+X) + откидной пандус;
- open_door_RL: правый задний багажно-сервисный люк с жабрами охлаждения (+X задний свес);
- open_door_RR: левый боковой багажно-сервисный люк (-X в базе) + калитка кабины водителя;
- open_hood: передний сервисный люк маски Setra с логотипом (K) и 3D-надписью S E T R A;
- open_trunk: большая подъёмная задняя крышка моторного отсека OM 457 hLA (R6 12.0L)!
"""

import math
import bpy
import bmesh
from mathutils import Vector

import specs as S
import body_surface as BS
from geom_utils import (
    get_or_create_collection, make_empty, create_mesh_object,
    build_grid_bmesh, make_box, make_cylinder, make_tube_along_points,
    add_solidify,
)


def _orient_grid_normals(bm, out_dir):
    """Гарантированно ориентирует нормали всех граней открытой сетки строго вдоль вектора out_dir (наружу кузова!)."""
    out_v = Vector(out_dir).normalized()
    bm.faces.ensure_lookup_table()
    if not bm.faces:
        return
    avg_n = Vector((0.0, 0.0, 0.0))
    for f in bm.faces:
        f.normal_update()
        avg_n += f.normal
    if avg_n.dot(out_v) < 0.0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)


def _create_panel_mesh(name, bm, out_dir, mat_name, col, parent, thickness=0.032):
    """Создаёт кузовную панель с гарантированной ориентацией наружу и Solidify строго ВНУТРЬ (offset=-1.0)."""
    _orient_grid_normals(bm, out_dir)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    n_polys = len(mesh.polygons)
    if n_polys > 0:
        mesh.polygons.foreach_set("use_smooth", [True] * n_polys)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    from materials import get_material
    obj.data.materials.append(get_material(mat_name))
    col.objects.link(obj)
    obj.parent = parent
    from geom_utils import add_edge_split_if_needed
    add_edge_split_if_needed(obj, 35.0)
    if thickness > 0.0:
        add_solidify(obj, thickness=thickness, offset=-1.0)
    return obj


def _side_panel_strip(name, side, y0, y1, z_bot_fn, z_top_fn, ny, nz,
                      mat_name, col, parent, thickness=0.032, x_off=0.0):
    """Строит бортовую панель с точным обходом колёсных арок и ступенькой поясной линии Setra."""
    ys = [y0 + (y1 - y0) * i / (ny - 1) for i in range(ny)]
    grid = []
    for y in ys:
        zb = z_bot_fn(y)
        zt = z_top_fn(y)
        if zt <= zb + 0.008:
            zt = zb + 0.008
        row = []
        for j in range(nz):
            tz = j / (nz - 1)
            z = zb + (zt - zb) * tz
            x = side * (BS.eval_side_x(z) + x_off)
            row.append(Vector((x, y, z)))
        grid.append(row)
    bm = build_grid_bmesh(grid, closed_u=False, closed_v=False, flange_depth=0.0)
    return _create_panel_mesh(name, bm, (side, 0.0, 0.0), mat_name, col, parent, thickness=thickness)


def _build_livery_stripe(name, side, y0, y1, z_bot_fn, z_top_fn, ny, mat_name, col, parent, x_proud=0.003):
    """Строит формованную декоративную полосу ливреи DriveSim Regional, утопленную в борт на 6 мм (0 z-fighting, 0 floating!)."""
    ys = [y0 + (y1 - y0) * i / (ny - 1) for i in range(ny)]
    grid = []
    for y in ys:
        zb = z_bot_fn(y)
        zt = z_top_fn(y)
        if zt <= zb + 0.005:
            zt = zb + 0.005
        row = []
        for tz in (0.0, 0.5, 1.0):
            z = zb + (zt - zb) * tz
            x = side * (BS.eval_side_x(z) + x_proud)
            row.append(Vector((x, y, z)))
        grid.append(row)
    bm = build_grid_bmesh(grid)
    return _create_panel_mesh(name, bm, (side, 0.0, 0.0), mat_name, col, parent, thickness=0.010)


def _z_bot_with_arches(y):
    """Нижний край бортовой панели Setra S 315 NF с точным полукруглым вырезом передней и задней арок 22.5"."""
    zb = S.Z_SKIRT_BOT
    for y_ax, r_a in ((S.Y_FRONT_AXLE, S.ARCH_RADIUS_F), (S.Y_REAR_AXLE, S.ARCH_RADIUS_R)):
        az = BS.wheel_arch_top_z(y, y_ax, r_a)
        if az is not None and az > zb:
            zb = az
    return zb


def _build_wheel_arches_and_housings(col, parent):
    """Строит аккуратные чёрные/серые кромки колёсных арок Ø 1.18 м и внутренние стальные колёсные кожухи."""
    for y_ax, r_a, atag in [(S.Y_FRONT_AXLE, S.ARCH_RADIUS_F, "Front"), (S.Y_REAR_AXLE, S.ARCH_RADIUS_R, "Rear")]:
        for side, stag in [(-1, "L"), (1, "R")]:
            # Наружная формованная дуга кромки арки (0 floating — врезана в борт!)
            pts_lip = []
            n_pts = 26
            for k in range(n_pts):
                a = math.radians(-16.0 + 212.0 * k / (n_pts - 1))
                py = y_ax + (r_a + 0.012) * math.cos(a)
                pz = max(S.Z_SKIRT_BOT, S.TIRE_RADIUS + (r_a + 0.012) * math.sin(a))
                pts_lip.append((side * (S.HALF_W - 0.002), py, pz))
            make_tube_along_points(f"WheelArch_Lip_{atag}_{stag}", pts_lip, radius=0.022,
                                   segments=10, samples=26, mat_name="bumper_setra_grey",
                                   col=col, parent=parent)

            # Внутренний стальной колёсный кожух (арка в салон: узкий спереди, глубокий под спарку сзади!)
            depth_in = 0.48 if atag == "Front" else 0.72
            bm = bmesh.new()
            n_ang = 24
            r_in = r_a + 0.006
            ring_o, ring_i = [], []
            x_out = side * (S.HALF_W - 0.018)
            x_in = side * (S.HALF_W - depth_in)
            for k in range(n_ang):
                a = math.radians(-14.0 + 208.0 * k / (n_ang - 1))
                py = y_ax + r_in * math.cos(a)
                pz = max(S.Z_SKIRT_BOT - 0.01, S.TIRE_RADIUS + r_in * math.sin(a))
                ring_o.append(bm.verts.new((x_out, py, pz)))
                ring_i.append(bm.verts.new((x_in, py, pz)))
            for k in range(n_ang - 1):
                if side > 0:
                    bm.faces.new((ring_o[k], ring_o[k + 1], ring_i[k + 1], ring_i[k]))
                else:
                    bm.faces.new((ring_i[k], ring_i[k + 1], ring_o[k + 1], ring_o[k]))
            # Внутренняя боковая стенка кожуха (закрывает колесо со стороны салона!)
            v_hub = bm.verts.new((x_in, y_ax, S.Z_FLOOR - 0.04))
            for k in range(n_ang - 1):
                if side > 0:
                    bm.faces.new((v_hub, ring_i[k], ring_i[k + 1]))
                else:
                    bm.faces.new((v_hub, ring_i[k + 1], ring_i[k]))
            wh = create_mesh_object(f"Wheelhouse_Inner_{atag}_{stag}", bm, mat_name="chassis_black",
                                    col=col, parent=parent, smooth=True, edge_split_deg=35.0)
            add_solidify(wh, thickness=0.016, offset=0.0)


def _build_roof_and_floor_structure(col, parent):
    """Строит цельную крышу Setra MultiClass 300 (с фирменным скосом карниза!), верхний потолок и низкопольное днище."""
    # 1. Наружная крыша Setra (гладкая с аккуратным боковым карнизом, от переднего козырька до кормы!)
    ny, nx = 28, 19
    y_f_roof = BS.eval_front_y(0.0, S.Z_ROOF_PEAK) + 0.08
    y_r_roof = BS.eval_rear_y(0.0, S.Z_ROOF_PEAK) - 0.06
    grid = []
    for i in range(ny):
        ty = i / (ny - 1)
        y = y_r_roof + (y_f_roof - y_r_roof) * ty
        row = []
        for j in range(nx):
            tx = -1.0 + 2.0 * j / (nx - 1)
            x = tx * S.HALF_W
            z = BS.eval_roof_z(x)
            row.append(Vector((x, y, z)))
        grid.append(row)
    bm_r = build_grid_bmesh(grid)
    roof = create_mesh_object("Body_Roof_Shell", bm_r, mat_name="paint_setra_white",
                              col=col, parent=parent, smooth=True, edge_split_deg=35.0)
    add_solidify(roof, thickness=0.055, offset=-1.0)

    # 2. Внутренняя обивка потолка салона + 2 люка аварийной вентиляции в крыше
    make_box("Body_Ceiling_Liner", size=(2.18, 11.20, 0.045),
             location=(0.0, -0.05, 2.755), bevel=0.015,
             mat_name="interior_ceiling_white", col=col, parent=parent)
    for idx, yh in enumerate([2.20, -1.85]):
        make_box(f"Roof_EscapeHatch_Frame_{idx}", size=(0.86, 0.72, 0.068),
                 location=(0.0, yh, S.Z_ROOF_PEAK + 0.018), bevel=0.016,
                 mat_name="paint_setra_white", col=col, parent=parent)
        make_box(f"Roof_EscapeHatch_Seal_{idx}", size=(0.90, 0.76, 0.018),
                 location=(0.0, yh, S.Z_ROOF_PEAK - 0.005), bevel=0.005,
                 mat_name="rubber_black", col=col, parent=parent)

    # 3. Силовое днище-ванна Setra S 315 NF (с ЧИСТЫМИ вырезами под передние и задние колёсные арки!):
    #    - Передний свес (перед передней аркой: Y = +5.94..+3.98)
    make_box("Body_LowFloor_FrontOverhang", size=(2.44, 1.98, 0.058),
             location=(0.0, 4.96, S.Z_FLOOR - 0.029), bevel=0.006,
             mat_name="chassis_black", col=col, parent=parent)
    #    - Проход между передними колёсными арками (узкий! |X| <= 0.76 -> арки на 100% чистые!)
    make_box("Body_LowFloor_FrontAxlePassage", size=(1.50, 1.38, 0.058),
             location=(0.0, S.Y_FRONT_AXLE, S.Z_FLOOR - 0.029), bevel=0.006,
             mat_name="chassis_black", col=col, parent=parent)
    #    - Средняя низкопольная секция (от передней арки до передней кромки задней арки: Y = +2.72..-2.12!)
    make_box("Body_LowFloor_Main", size=(2.44, 4.86, 0.058),
             location=(0.0, 0.30, S.Z_FLOOR - 0.029), bevel=0.006,
             mat_name="chassis_black", col=col, parent=parent)
    # Плавный подъём пола в заднюю пригородную часть (узкий проход в зоне входа на заднюю арку!)
    ramp_len = 0.92
    ramp_dz = S.Z_PODIUM_REAR - S.Z_FLOOR
    ramp_ang = math.atan2(ramp_dz, 0.85)
    make_box("Body_Floor_RearRamp", size=(1.42, ramp_len, 0.065),
             location=(0.0, -1.92, 0.5 * (S.Z_FLOOR + S.Z_PODIUM_REAR) - 0.032),
             rotation=(-ramp_ang, 0.0, 0.0), bevel=0.008,
             mat_name="chassis_black", col=col, parent=parent)
    make_box("Body_Floor_PodiumBulkhead_Front", size=(1.42, 0.06, 0.42),
             location=(0.0, -2.32, 0.48), mat_name="chassis_black", col=col, parent=parent)
    # Задний подиум: узкий между задними арками (Y = -2.10..-3.38) + полный позади задней арки (Y = -3.38..-4.32)
    make_box("Body_RearPodium_AxlePassage", size=(1.12, 1.32, 0.065),
             location=(0.0, S.Y_REAR_AXLE, S.Z_PODIUM_REAR - 0.032), bevel=0.006,
             mat_name="chassis_black", col=col, parent=parent)
    make_box("Body_RearPodium_Mid", size=(2.44, 1.00, 0.065),
             location=(0.0, -3.84, S.Z_PODIUM_REAR - 0.032), bevel=0.006,
             mat_name="chassis_black", col=col, parent=parent)
    # Вертикальный щит-переборка перед моторным отсеком OM 457 hLA
    make_box("Body_EngineBay_FrontBulkhead", size=(2.44, 0.065, 0.68),
             location=(0.0, -4.32, 0.66), mat_name="chassis_black", col=col, parent=parent)
    # Верхняя термоизоляционная палуба над горизонтальным OM 457 hLA + глухая шумоизоляционная стенка
    # под задним диваном (герметично отделяет моторный отсек от салона при открытии задней крышки!)
    make_box("Body_EngineBay_TopDeck", size=(2.44, 1.66, 0.055),
             location=(0.0, -5.12, S.Z_REAR_DECK - 0.028), bevel=0.008,
             mat_name="chassis_black", col=col, parent=parent)
    make_box("Body_EngineBay_UpperFirewall", size=(2.24, 0.045, 0.56),
             location=(0.0, -5.78, 1.24), bevel=0.006,
             mat_name="trim_black_matte", col=col, parent=parent)
    for sx, tag in [(-1, "L"), (1, "R")]:
        make_box(f"Body_RearSubwall_{tag}", size=(0.055, 1.50, 0.72),
                 location=(sx * 1.21, -5.18, 0.66), mat_name="chassis_black", col=col, parent=parent)


def _build_front_mask_and_pillars(col, parent):
    """
    Культовый передок Setra S 315 NF (1996, MultiClass 300 — строго по фото 01, s_01, s_05, s_06!):
    - Угловато-элегантные передние стойки и верхняя лобовая шапка с тёмной рамой панорамного проёма;
    - Нижняя передняя панель (Z = 0.555..1.015) с откидным сервисным люком (open_hood!);
    - Внутри переднего сервисного отсека (за люком open_hood): отопитель, бачок омывателя, трапеция дворников, ресивер!
    - Строгий антрацитово-серый передний бампер Setra с нишами под прямоугольные ПТФ и номер UL S 315!
    """
    # 1. Передние угловые стойки (A-pillars) от крыши до низа бампера (левая и правая!)
    for side, tag in [(-1, "L"), (1, "R")]:
        # Верхняя часть стойки (вокруг панорамного лобового проёма: |x| = 1.155..1.250)
        grid = []
        nx_p, nz_p = 6, 18
        for j in range(nz_p):
            z = S.Z_SKIRT_BOT + (S.Z_ROOF_PEAK - S.Z_SKIRT_BOT) * j / (nz_p - 1)
            x_outer = BS.eval_side_x(z)
            x_inner = max(1.135, x_outer - 0.115) if z >= S.Z_WS_BOT else max(1.145, x_outer - 0.105)
            row = []
            for i in range(nx_p):
                t = i / (nx_p - 1)
                x = side * (x_inner + (x_outer - x_inner) * t)
                y = BS.eval_front_y(x, z)
                row.append(Vector((x, y, z)))
            grid.append(row)
        bm = build_grid_bmesh(grid)
        _create_panel_mesh(f"Body_FrontPillar_A_{tag}", bm, (0.0, 1.0, 0.0),
                           "paint_setra_white", col, parent, thickness=0.055)

        # Чёрный резиновый уплотнитель лобового проёма по краю стойки A
        pts_seal = []
        for k in range(14):
            z = S.Z_WS_BOT + (S.Z_FRIEZE_TOP - S.Z_WS_BOT) * k / 13.0
            x_in = side * 1.142
            y_in = BS.eval_front_y(x_in, z) - 0.005
            pts_seal.append((x_in, y_in, z))
        make_tube_along_points(f"Windshield_Seal_{tag}", pts_seal, radius=0.020, segments=10,
                               samples=14, mat_name="rubber_black", col=col, parent=parent)

    # 2. Верхняя лобовая шапка (козырёк крыши над панорамным лобовым окном, Z = 2.64..2.88!)
    grid_top = []
    nx_t, nz_t = 21, 9
    for j in range(nz_t):
        z = (S.Z_FRIEZE_TOP - 0.02) + (S.Z_ROOF_PEAK - (S.Z_FRIEZE_TOP - 0.02)) * j / (nz_t - 1)
        x_lim = BS.eval_side_x(z)
        row = []
        for i in range(nx_t):
            tx = -1.0 + 2.0 * i / (nx_t - 1)
            x = tx * x_lim
            y = BS.eval_front_y(x, z)
            row.append(Vector((x, y, z)))
        grid_top.append(row)
    bm_top = build_grid_bmesh(grid_top)
    _create_panel_mesh("Body_FrontRoofCap", bm_top, (0.0, 1.0, 0.3),
                       "paint_setra_white", col, parent, thickness=0.052)

    # Верхний и нижний чёрные уплотнители панорамного лобового проёма
    for utag, z_u in [("Top", S.Z_FRIEZE_TOP - 0.01), ("Bot", S.Z_WS_BOT + 0.005)]:
        pts = []
        for k in range(17):
            x = -1.148 + 2.296 * k / 16.0
            pts.append((x, BS.eval_front_y(x, z_u) - 0.006, z_u))
        make_tube_along_points(f"Windshield_Seal_{utag}", pts, radius=0.022, segments=10,
                               samples=17, mat_name="rubber_black", col=col, parent=parent)

    # Внутренний чёрный козырёк-короб маршрутного табло над лобовым (строго как на фото 01!)
    make_box("Front_MatrixBox_Housing", size=(2.26, 0.24, 0.34),
             location=(0.0, S.Y_WS_TOP - 0.06, 2.50), bevel=0.015,
             mat_name="trim_black_matte", col=col, parent=parent)

    # 3. Неподвижная передняя силовая перегородка (за передним сервисным люком open_hood!)
    make_box("Front_ServiceBay_Bulkhead", size=(2.26, 0.06, 0.68),
             location=(0.0, 5.66, 0.68), mat_name="chassis_black", col=col, parent=parent)
    make_box("Front_ServiceBay_Floor", size=(2.26, 0.32, 0.045),
             location=(0.0, 5.80, 0.34), mat_name="chassis_black", col=col, parent=parent)
    # Наполнение переднего сервисного отсека (виден при открытом open_hood!):
    # радиатор отопителя кабины, трапеция встречных дворников, бачок омывателя и синий ресивер!
    make_box("FrontBay_HeaterCore", size=(0.76, 0.14, 0.26),
             location=(-0.38, 5.75, 0.72), bevel=0.010, mat_name="radiator_fins", col=col, parent=parent)
    make_box("FrontBay_WasherTank", size=(0.24, 0.16, 0.26),
             location=(0.56, 5.76, 0.66), bevel=0.018, mat_name="coolant_tank_white", col=col, parent=parent)
    make_cylinder("FrontBay_WasherCap", radius=0.028, depth=0.032, axis="Z",
                  location=(0.56, 5.76, 0.80), mat_name="cap_blue", col=col, parent=parent)
    make_cylinder("FrontBay_AuxAirTank", radius=0.085, depth=0.62, axis="X",
                  location=(0.0, 5.75, 0.44), bevel=0.012, mat_name="air_tank_blue", col=col, parent=parent)
    make_cylinder("FrontBay_WiperMotor", radius=0.048, depth=0.14, axis="X",
                  location=(0.12, 5.76, 0.90), mat_name="cast_aluminum", col=col, parent=parent)
    make_cylinder("FrontBay_WiperLinkage", radius=0.012, depth=1.18, axis="X",
                  location=(0.0, 5.76, 0.90), mat_name="machined_steel", col=col, parent=parent)
    # Ниша фар слева и справа (неподвижная часть маски под блок-фарами Setra: |x| = 0.74..1.16)
    for sx, tag in [(-1, "L"), (1, "R")]:
        make_box(f"Front_HeadlightPocket_{tag}", size=(0.48, 0.22, 0.44),
                 location=(sx * 0.94, 5.83, 0.78), bevel=0.012,
                 mat_name="paint_setra_white", col=col, parent=parent)

    # 4. Откидной передний сервисный люк маски Setra (open_hood!) — центр между фарами + верхняя планка над фарами!
    hood_piv = make_empty("Front_Hood_Pivot", location=S.PIVOT_HOOD, col=col, parent=parent, size=0.08)
    grid_h = []
    nx_h, nz_h = 19, 10
    px_h, py_h, pz_h = S.PIVOT_HOOD
    for j in range(nz_h):
        z = (S.Z_BUMPER_TOP + 0.012) + (S.Z_WS_BOT - (S.Z_BUMPER_TOP + 0.012)) * j / (nz_h - 1)
        row = []
        for i in range(nx_h):
            # Верхняя часть (над фарами, z > 0.81) шире на всю ширину маски, нижняя часть — между фарами!
            x_lim = 1.155 if z >= S.Z_HEADLIGHT_Z1 + 0.005 else (0.725 + 0.045 * ((z - S.Z_BUMPER_TOP) / 0.26))
            x = -x_lim + 2.0 * x_lim * i / (nx_h - 1)
            y = BS.eval_front_y(x, z)
            row.append(Vector((x - px_h, y - py_h, z - pz_h)))
        grid_h.append(row)
    bm_h = build_grid_bmesh(grid_h)
    _create_panel_mesh("Front_ServiceHatch_Panel", bm_h, (0.0, 1.0, 0.0),
                       "paint_setra_white", col, hood_piv, thickness=0.026)

    # Изумрудно-синяя пригородная полоса DriveSim Regional на передней маске (прямо над фарами и чёрной решёткой!)
    grid_st = []
    for j in range(4):
        z = 0.822 + 0.125 * j / 3.0
        row = []
        for i in range(17):
            x = -1.148 + 2.296 * i / 16.0
            y = BS.eval_front_y(x, z) + 0.004
            row.append(Vector((x - px_h, y - py_h, z - pz_h)))
        grid_st.append(row)
    bm_st = build_grid_bmesh(grid_st)
    _create_panel_mesh("Front_LiveryStripe_Emerald", bm_st, (0.0, 1.0, 0.0),
                       "livery_regional_emerald", col, hood_piv, thickness=0.010)

    # Тонкая нижняя лазурно-синяя полоска под изумрудной полосой
    grid_st2 = []
    for j in range(3):
        z = 0.785 + 0.036 * j / 2.0
        row = []
        for i in range(15):
            x = -0.750 + 1.500 * i / 14.0
            y = BS.eval_front_y(x, z) + 0.004
            row.append(Vector((x - px_h, y - py_h, z - pz_h)))
        grid_st2.append(row)
    bm_st2 = build_grid_bmesh(grid_st2)
    _create_panel_mesh("Front_LiveryStripe_Blue", bm_st2, (0.0, 1.0, 0.0),
                       "livery_regional_blue", col, hood_piv, thickness=0.010)

    # Внутренние петли переднего люка (жёстко примыкают к корпусу -> 0 floating!)
    for sx, tag in [(-1, "L"), (1, "R")]:
        make_box(f"Front_HoodHinge_{tag}", size=(0.045, 0.14, 0.045),
                 location=(sx * 0.62, -0.07, -0.01), mat_name="forged_steel", col=col, parent=hood_piv)

    # 5. Строгий серый передний бампер Setra S 315 NF (Z = 0.275..0.555, огибает углы!)
    grid_b = []
    nx_b, nz_b = 25, 8
    for j in range(nz_b):
        z = S.Z_SKIRT_BOT + (S.Z_BUMPER_TOP - S.Z_SKIRT_BOT) * j / (nz_b - 1)
        row = []
        for i in range(nx_b):
            x = -S.HALF_W + 2.0 * S.HALF_W * i / (nx_b - 1)
            y = BS.eval_front_y(x, z) + 0.020
            row.append(Vector((x, y, z)))
        grid_b.append(row)
    bm_b = build_grid_bmesh(grid_b)
    _create_panel_mesh("Front_Bumper_SetraGrey", bm_b, (0.0, 1.0, 0.0),
                       "bumper_setra_grey", col, parent, thickness=0.095)
    # Боковые заглушки переднего бампера, уходящие назад в передний свес (0 floating!)
    for sx, tag in [(-1, "L"), (1, "R")]:
        make_box(f"Front_BumperSideReturn_{tag}", size=(0.085, 0.42, S.Z_BUMPER_TOP - S.Z_SKIRT_BOT),
                 location=(sx * (S.HALF_W - 0.042), S.Y_FRONT - 0.28, 0.5 * (S.Z_SKIRT_BOT + S.Z_BUMPER_TOP)),
                 bevel=0.012, mat_name="bumper_setra_grey", col=col, parent=parent)

    return hood_piv


def _build_rear_wall_and_engine_lid(col, parent):
    """
    Прямая корма Setra S 315 NF (1996):
    - Задние угловые стойки, верхний скошенный козырёк, широкое заднее окно без стекла;
    - Большая подъёмная задняя крышка моторного отсека (open_trunk!) с газовыми упорами;
    - Нижняя секция кормы с нишами горизонтальных 3-цветных задних фонарей Setra и серым бампером!
    """
    # 1. Задние угловые стойки (левая и правая)
    for side, tag in [(-1, "L"), (1, "R")]:
        grid = []
        nx_p, nz_p = 6, 18
        for j in range(nz_p):
            z = S.Z_SKIRT_BOT + (S.Z_ROOF_PEAK - S.Z_SKIRT_BOT) * j / (nz_p - 1)
            x_outer = BS.eval_side_x(z)
            x_inner = max(1.06, x_outer - 0.165) if z >= S.Z_REAR_WIN_BOT else max(1.09, x_outer - 0.145)
            row = []
            for i in range(nx_p):
                t = i / (nx_p - 1)
                x = side * (x_inner + (x_outer - x_inner) * t)
                y = BS.eval_rear_y(x, z)
                row.append(Vector((x, y, z)))
            grid.append(row)
        bm = build_grid_bmesh(grid)
        _create_panel_mesh(f"Body_RearPillar_{tag}", bm, (0.0, -1.0, 0.0),
                           "paint_setra_white", col, parent, thickness=0.055)

    # 2. Верхний козырёк кормы над задним окном (Z = 2.46..2.88)
    grid_rt = []
    for j in range(8):
        z = S.Z_DOOR_TOP + (S.Z_ROOF_PEAK - S.Z_DOOR_TOP) * j / 7.0
        x_lim = BS.eval_side_x(z)
        row = []
        for i in range(19):
            x = -x_lim + 2.0 * x_lim * i / 18.0
            row.append(Vector((x, BS.eval_rear_y(x, z), z)))
        grid_rt.append(row)
    bm_rt = build_grid_bmesh(grid_rt)
    _create_panel_mesh("Body_RearRoofCap", bm_rt, (0.0, -1.0, 0.3),
                       "paint_setra_white", col, parent, thickness=0.052)

    # Перемычка между задним окном и крышкой моторного отсека + чёрная рамка-уплотнитель заднего окна
    make_box("Body_RearWindowSill", size=(2.28, 0.085, 0.085),
             location=(0.0, S.Y_REAR_WALL + 0.035, S.Z_REAR_WIN_BOT - 0.025),
             bevel=0.010, mat_name="paint_setra_white", col=col, parent=parent)
    for utag, pts in [
        ("Top", [(-1.08, S.Y_REAR_WALL + 0.012, S.Z_DOOR_TOP), (1.08, S.Y_REAR_WALL + 0.012, S.Z_DOOR_TOP)]),
        ("Bot", [(-1.08, S.Y_REAR_WALL + 0.012, S.Z_REAR_WIN_BOT), (1.08, S.Y_REAR_WALL + 0.012, S.Z_REAR_WIN_BOT)]),
        ("L",   [(-1.08, S.Y_REAR_WALL + 0.012, S.Z_REAR_WIN_BOT), (-1.08, S.Y_REAR_WALL + 0.012, S.Z_DOOR_TOP)]),
        ("R",   [( 1.08, S.Y_REAR_WALL + 0.012, S.Z_REAR_WIN_BOT), ( 1.08, S.Y_REAR_WALL + 0.012, S.Z_DOOR_TOP)]),
    ]:
        make_tube_along_points(f"RearWindow_Seal_{utag}", pts, radius=0.020, segments=10,
                               samples=6, mat_name="rubber_black", col=col, parent=parent)

    # 3. Большая подъёмная крышка моторного отсека OM 457 hLA (open_trunk!, Z = 0.565..1.540!)
    #    Состоит из 2 стыкующихся прямоугольных зон (верхняя широкая над фонарями Z=0.815..1.54 + нижняя центральная между фонарями Z=0.568..0.822!)
    #    -> чистый прямоугольный вырез под задние фонари без треугольных зазоров!
    trunk_piv = make_empty("Rear_EngineLid_Pivot", location=S.PIVOT_TRUNK, col=col, parent=parent, size=0.08)
    px_t, py_t, pz_t = S.PIVOT_TRUNK
    for ltag, z_a, z_b, x_lim in [("Upper", 0.812, S.Z_REAR_LID_TOP, 1.095), ("LowerCenter", 0.568, 0.822, 0.728)]:
        grid_lid = []
        for j in range(6):
            z = z_a + (z_b - z_a) * j / 5.0
            row = []
            for i in range(17):
                x = -x_lim + 2.0 * x_lim * i / 16.0
                y = BS.eval_rear_y(x, z)
                row.append(Vector((x - px_t, y - py_t, z - pz_t)))
            grid_lid.append(row)
        bm_lid = build_grid_bmesh(grid_lid)
        _create_panel_mesh(f"Rear_EngineLid_Panel_{ltag}", bm_lid, (0.0, -1.0, 0.0),
                           "paint_setra_white", col, trunk_piv, thickness=0.032)

    # Фирменная изумрудно-синяя полоса DriveSim Regional на задней крышке двигателя (гарантированно НАРУЖУ!)
    grid_rs = []
    for j in range(4):
        z = 1.04 + 0.195 * j / 3.0
        row = []
        for i in range(17):
            x = -1.088 + 2.176 * i / 16.0
            y = BS.eval_rear_y(x, z) - 0.004
            row.append(Vector((x - px_t, y - py_t, z - pz_t)))
        grid_rs.append(row)
    bm_rs = build_grid_bmesh(grid_rs)
    _create_panel_mesh("Rear_LiveryStripe_Emerald", bm_rs, (0.0, -1.0, 0.0),
                       "livery_regional_emerald", col, trunk_piv, thickness=0.010)

    grid_rs2 = []
    for j in range(3):
        z = 0.965 + 0.072 * j / 2.0
        row = []
        for i in range(17):
            x = -1.088 + 2.176 * i / 16.0
            y = BS.eval_rear_y(x, z) - 0.004
            row.append(Vector((x - px_t, y - py_t, z - pz_t)))
        grid_rs2.append(row)
    bm_rs2 = build_grid_bmesh(grid_rs2)
    _create_panel_mesh("Rear_LiveryStripe_Blue", bm_rs2, (0.0, -1.0, 0.0),
                       "livery_regional_blue", col, trunk_piv, thickness=0.010)

    # Петли крышки двигателя и уголки под задними фонарями
    for sx, tag in [(-1, "L"), (1, "R")]:
        make_box(f"Rear_EngineLid_Hinge_{tag}", size=(0.055, 0.14, 0.055),
                 location=(sx * 0.72, 0.06, -0.01), mat_name="forged_steel", col=col, parent=trunk_piv)
        make_box(f"Rear_TaillightPocket_{tag}", size=(0.39, 0.16, 0.27),
                 location=(sx * 0.92, S.Y_REAR_WALL + 0.08, 0.695), bevel=0.012,
                 mat_name="paint_setra_white", col=col, parent=parent)

    # 4. Серый задний бампер Setra S 315 NF (Z = 0.275..0.555, гарантированно вывернут внутрь!)
    grid_rb = []
    for j in range(8):
        z = S.Z_SKIRT_BOT + (S.Z_BUMPER_TOP - S.Z_SKIRT_BOT) * j / 7.0
        row = []
        for i in range(25):
            x = -S.HALF_W + 2.0 * S.HALF_W * i / 24.0
            y = BS.eval_rear_y(x, z) - 0.018
            row.append(Vector((x, y, z)))
        grid_rb.append(row)
    bm_rb = build_grid_bmesh(grid_rb)
    _create_panel_mesh("Rear_Bumper_SetraGrey", bm_rb, (0.0, -1.0, 0.0),
                       "bumper_setra_grey", col, parent, thickness=0.095)
    for sx, tag in [(-1, "L"), (1, "R")]:
        make_box(f"Rear_BumperSideReturn_{tag}", size=(0.085, 0.36, S.Z_BUMPER_TOP - S.Z_SKIRT_BOT),
                 location=(sx * (S.HALF_W - 0.042), S.Y_REAR + 0.24, 0.5 * (S.Z_SKIRT_BOT + S.Z_BUMPER_TOP)),
                 bevel=0.012, mat_name="bumper_setra_grey", col=col, parent=parent)

    return trunk_piv


def _build_side_walls_and_windows(col, parent):
    """
    Строит левый (-X) и правый (+X, 2-дверный!) борта Setra S 315 NF со ступенчатой поясной линией,
    фирменной ливреей DriveSim Regional, панорамными оконными проёмами (БЕЗ СТЁКОЛ!),
    верхними откидными форточными планками, жабрами охлаждения и 2 боковыми сервисными люками!
    """
    y_f_side = S.Y_FRONT - 0.145
    y_r_side = S.Y_REAR + 0.115

    # === 1. ЛЕВЫЙ БОРТ (-X, водительский, сплошной от переда до кормы + сервисный люк RR в базе!) ===
    # Сегменты нижней части левого борта (вырезаем проём сервисного люка RR: Y = +1.80..+0.30, Z = 0.28..0.95)
    left_segs = [
        ("Front",  y_f_side,     S.HATCH_RR_Y_F, 26),
        ("MidRear", S.HATCH_RR_Y_R, y_r_side,    38),
    ]
    for stag, y0, y1, ny in left_segs:
        _side_panel_strip(f"Body_LeftSide_Lower_{stag}", -1, y0, y1,
                          _z_bot_with_arches, BS.eval_belt_z, ny, 8,
                          "paint_setra_white", col, parent, thickness=0.036)
    # Узкая верхняя кромка над люком RR (связывает борт!) + внутренняя ниша сервисного/АКБ отсека RR
    _side_panel_strip("Body_LeftSide_AboveHatchRR", -1, S.HATCH_RR_Y_F + 0.02, S.HATCH_RR_Y_R - 0.02,
                      lambda y: 0.935, BS.eval_belt_z, 8, 3,
                      "paint_setra_white", col, parent, thickness=0.036)
    make_box("LeftBay_BatteryLuggage_Box", size=(0.46, 1.54, 0.64),
             location=(-S.HALF_W + 0.25, 0.5 * (S.HATCH_RR_Y_F + S.HATCH_RR_Y_R), 0.62),
             mat_name="chassis_black", col=col, parent=parent)
    # 2 мощных автобусных аккумулятора 24V и инструмент внутри левого сервисного отсека (видны при open_door_RR!)
    for idx, yb in enumerate([1.35, 0.92]):
        make_box(f"LeftBay_Battery24V_{idx}", size=(0.24, 0.34, 0.24),
                 location=(-S.HALF_W + 0.22, yb, 0.48), bevel=0.012,
                 mat_name="trim_black_matte", col=col, parent=parent)
        make_cylinder(f"LeftBay_BattPos_{idx}", radius=0.012, depth=0.032, axis="Z",
                      location=(-S.HALF_W + 0.16, yb - 0.10, 0.61), mat_name="cap_red", col=col, parent=parent)
        make_cylinder(f"LeftBay_BattNeg_{idx}", radius=0.012, depth=0.032, axis="Z",
                      location=(-S.HALF_W + 0.16, yb + 0.10, 0.61), mat_name="cap_blue", col=col, parent=parent)
    # Сервисный люк левого борта (open_door_RR!)
    hatch_rr_piv = make_empty("SideHatch_RR_Pivot", location=S.PIVOT_HATCH_RR, col=col, parent=parent, size=0.08)
    make_box("SideHatch_RR_Panel", size=(0.036, S.HATCH_RR_Y_F - S.HATCH_RR_Y_R - 0.014, 0.650),
             location=(0.008, 0.0, -0.335), bevel=0.006,
             mat_name="paint_setra_white", col=col, parent=hatch_rr_piv)
    make_box("SideHatch_RR_StripeEmerald", size=(0.010, S.HATCH_RR_Y_F - S.HATCH_RR_Y_R - 0.018, 0.185),
             location=(-0.012, 0.0, -0.140), mat_name="livery_regional_emerald", col=col, parent=hatch_rr_piv)
    make_box("SideHatch_RR_StripeBlue", size=(0.010, S.HATCH_RR_Y_F - S.HATCH_RR_Y_R - 0.018, 0.068),
             location=(-0.012, 0.0, -0.270), mat_name="livery_regional_blue", col=col, parent=hatch_rr_piv)
    make_box("SideHatch_RR_SkirtGrey", size=(0.012, S.HATCH_RR_Y_F - S.HATCH_RR_Y_R - 0.018, 0.120),
             location=(-0.012, 0.0, -0.595), mat_name="bumper_setra_grey", col=col, parent=hatch_rr_piv)
    for dy_l in (-0.42, 0.42):
        make_box(f"SideHatch_RR_Latch_{dy_l:+.1f}", size=(0.016, 0.085, 0.045),
                 location=(-0.016, dy_l, -0.545), bevel=0.004,
                 mat_name="trim_black_matte", col=col, parent=hatch_rr_piv)

    # Верхний оконный фриз и скошенный белый карниз левого борта (-X)
    _side_panel_strip("Body_LeftSide_UpperFrieze", -1, y_f_side, y_r_side,
                      lambda y: S.Z_DOOR_TOP, lambda y: S.Z_FRIEZE_TOP, 28, 3,
                      "gloss_black", col, parent, thickness=0.038)
    _side_panel_strip("Body_LeftSide_RoofCantrail", -1, y_f_side, y_r_side,
                      lambda y: S.Z_FRIEZE_TOP, lambda y: S.Z_ROOF_PEAK, 28, 6,
                      "paint_setra_white", col, parent, thickness=0.042)

    # Изумрудно-синяя ливрея DriveSim Regional по всему левому борту (-X, повторяет ступеньку Setra!)
    for stag, y0, y1, ny in left_segs:
        _build_livery_stripe(f"Livery_Left_Emerald_{stag}", -1, y0, y1,
                             lambda y: max(_z_bot_with_arches(y) + 0.015, BS.eval_belt_z(y) - 0.255),
                             lambda y: BS.eval_belt_z(y) - 0.065, ny, "livery_regional_emerald", col, parent)
        _build_livery_stripe(f"Livery_Left_Blue_{stag}", -1, y0, y1,
                             lambda y: max(_z_bot_with_arches(y) + 0.010, BS.eval_belt_z(y) - 0.328),
                             lambda y: max(_z_bot_with_arches(y) + 0.016, BS.eval_belt_z(y) - 0.258), ny,
                             "livery_regional_blue", col, parent)
    # Верхняя тонкая акцентная полоса вдоль карниза крыши (как у пригородных Setra!)
    _build_livery_stripe("Livery_Left_RoofAccent", -1, y_f_side - 0.05, y_r_side + 0.05,
                         lambda y: S.Z_FRIEZE_TOP + 0.025, lambda y: S.Z_FRIEZE_TOP + 0.095, 24,
                         "livery_regional_azure", col, parent)

    # === 2. ПРАВЫЙ БОРТ (+X, тротуарный: Дверь 1 в переднем свесе + Дверь 2 перед задней осью + люк RL сзади!) ===
    right_segs = [
        ("FrontCorner", y_f_side,       S.DOOR1_Y_FRONT, 8),
        ("FrontToMid",  S.DOOR1_Y_REAR, S.DOOR2_Y_FRONT, 28),
        ("MidToHatch",  S.DOOR2_Y_REAR, S.HATCH_RL_Y_F,  24),
        ("RearCorner",  S.HATCH_RL_Y_R, y_r_side,        12),
    ]
    for stag, y0, y1, ny in right_segs:
        _side_panel_strip(f"Body_RightSide_Lower_{stag}", 1, y0, y1,
                          _z_bot_with_arches, BS.eval_belt_z, ny, 8,
                          "paint_setra_white", col, parent, thickness=0.036)
        _build_livery_stripe(f"Livery_Right_Emerald_{stag}", 1, y0, y1,
                             lambda y: max(_z_bot_with_arches(y) + 0.015, BS.eval_belt_z(y) - 0.255),
                             lambda y: BS.eval_belt_z(y) - 0.065, ny, "livery_regional_emerald", col, parent)
        _build_livery_stripe(f"Livery_Right_Blue_{stag}", 1, y0, y1,
                             lambda y: max(_z_bot_with_arches(y) + 0.010, BS.eval_belt_z(y) - 0.328),
                             lambda y: max(_z_bot_with_arches(y) + 0.016, BS.eval_belt_z(y) - 0.258), ny,
                             "livery_regional_blue", col, parent)

    # Над правым задним сервисным люком RL (Z = 1.18..1.25) + сам подъёмный люк RL (open_door_RL!)
    _side_panel_strip("Body_RightSide_AboveHatchRL", 1, S.HATCH_RL_Y_F + 0.02, S.HATCH_RL_Y_R - 0.02,
                      lambda y: 1.170, BS.eval_belt_z, 8, 3,
                      "paint_setra_white", col, parent, thickness=0.036)
    make_box("RightRear_ServiceBay_Wall", size=(0.06, 1.38, 0.88),
             location=(S.HALF_W - 0.36, 0.5 * (S.HATCH_RL_Y_F + S.HATCH_RL_Y_R), 0.72),
             mat_name="chassis_black", col=col, parent=parent)
    hatch_rl_piv = make_empty("SideHatch_RL_Pivot", location=S.PIVOT_HATCH_RL, col=col, parent=parent, size=0.08)
    hl_len = S.HATCH_RL_Y_F - S.HATCH_RL_Y_R - 0.014
    make_box("SideHatch_RL_Panel", size=(0.036, hl_len, 0.885),
             location=(-0.008, 0.0, -0.455), bevel=0.006,
             mat_name="paint_setra_white", col=col, parent=hatch_rl_piv)
    make_box("SideHatch_RL_StripeEmerald", size=(0.010, hl_len - 0.004, 0.185),
             location=(0.012, 0.0, -0.110), mat_name="livery_regional_emerald", col=col, parent=hatch_rl_piv)
    make_box("SideHatch_RL_StripeBlue", size=(0.010, hl_len - 0.004, 0.068),
             location=(0.012, 0.0, -0.240), mat_name="livery_regional_blue", col=col, parent=hatch_rl_piv)
    # Вентиляционные жабры охлаждения на правом заднем сервисном люке (как на фото s_01!)
    for idx in range(7):
        z_l = -0.44 - idx * 0.056
        make_box(f"SideHatch_RL_Louver_{idx}", size=(0.018, 0.96, 0.022),
                 location=(0.012, 0.0, z_l), rotation=(0.0, 0.25, 0.0),
                 mat_name="trim_black_matte", col=col, parent=hatch_rl_piv)

    # Верхний оконный фриз и карниз правого борта (+X)
    _side_panel_strip("Body_RightSide_UpperFrieze", 1, y_f_side, y_r_side,
                      lambda y: S.Z_DOOR_TOP, lambda y: S.Z_FRIEZE_TOP, 28, 3,
                      "gloss_black", col, parent, thickness=0.038)
    _side_panel_strip("Body_RightSide_RoofCantrail", 1, y_f_side, y_r_side,
                      lambda y: S.Z_FRIEZE_TOP, lambda y: S.Z_ROOF_PEAK, 28, 6,
                      "paint_setra_white", col, parent, thickness=0.042)
    _build_livery_stripe("Livery_Right_RoofAccent", 1, y_f_side - 0.05, y_r_side + 0.05,
                         lambda y: S.Z_FRIEZE_TOP + 0.025, lambda y: S.Z_FRIEZE_TOP + 0.095, 24,
                         "livery_regional_azure", col, parent)

    # Нижние серые защитные молдинги-юбки в цвет бамперов (между арками и дверями, связывают стиль Setra!)
    for stag, y0, y1 in [("LF", 5.82, 4.02), ("LM1", 2.70, 1.82), ("LM2", 0.28, -2.06), ("LR", -3.40, -5.82)]:
        make_box(f"SideSkirt_Trim_{stag}", size=(0.020, abs(y0 - y1), 0.115),
                 location=(-S.HALF_W + 0.002, 0.5 * (y0 + y1), S.Z_SKIRT_BOT + 0.058),
                 bevel=0.005, mat_name="bumper_setra_grey", col=col, parent=parent)
    for stag, y0, y1 in [("RM1", 2.70, 0.56), ("RM2", -0.84, -2.06), ("RR", -4.94, -5.82)]:
        make_box(f"SideSkirt_Trim_{stag}", size=(0.020, abs(y0 - y1), 0.115),
                 location=(S.HALF_W - 0.002, 0.5 * (y0 + y1), S.Z_SKIRT_BOT + 0.058),
                 bevel=0.005, mat_name="bumper_setra_grey", col=col, parent=parent)

    # === 3. ЧЁРНЫЕ ОКОННЫЕ СТОЙКИ, ПОДОКОННЫЕ УПЛОТНИТЕЛИ И ВЕРХНИЕ ОТКИДНЫЕ ФОРТОЧНЫЕ ПЛАНКИ (БЕЗ СТЁКОЛ!) ===
    # Левый борт (-X): окно водителя (с вертикальной перемычкой сдвижной форточки!) + 6 больших панорамных окон
    left_pillar_ys = [4.55, 3.05, 1.55, 0.05, -1.52, -3.05, -4.52]
    for idx, yp in enumerate(left_pillar_ys):
        zb = BS.eval_belt_z(yp) - 0.03
        zt = S.Z_FRIEZE_TOP + 0.02
        make_box(f"WindowPillar_L_{idx}", size=(0.052, 0.088, zt - zb),
                 location=(-S.HALF_W + 0.024, yp, 0.5 * (zb + zt)), bevel=0.008,
                 mat_name="gloss_black", col=col, parent=parent)
    # Рамка сдвижного окна водителя (-X, Y = 5.82..4.55)
    make_box("DriverWindow_SliderRail", size=(0.032, 1.28, 0.032),
             location=(-S.HALF_W + 0.022, 5.18, 1.88), mat_name="trim_black_matte", col=col, parent=parent)
    make_box("DriverWindow_SliderBar", size=(0.030, 0.034, 0.90),
             location=(-S.HALF_W + 0.022, 5.26, 1.43), mat_name="trim_black_matte", col=col, parent=parent)

    # Правый борт (+X): порталы Двери 1 и Двери 2 + панорамные оконные стойки между дверями и в заднем подиуме!
    for y_dp, dtag in [(S.DOOR1_Y_FRONT, "D1F"), (S.DOOR1_Y_REAR, "D1R"),
                       (S.DOOR2_Y_FRONT, "D2F"), (S.DOOR2_Y_REAR, "D2R")]:
        make_box(f"DoorPortal_Post_{dtag}", size=(0.068, 0.062, S.Z_FRIEZE_TOP - S.Z_FLOOR + 0.08),
                 location=(S.HALF_W - 0.032, y_dp, 0.5 * (S.Z_FLOOR + S.Z_FRIEZE_TOP) - 0.01),
                 bevel=0.008, mat_name="gloss_black", col=col, parent=parent)
    right_pillar_ys = [3.15, 1.85, -1.55, -3.05, -4.52]
    for idx, yp in enumerate(right_pillar_ys):
        zb = BS.eval_belt_z(yp) - 0.03
        zt = S.Z_FRIEZE_TOP + 0.02
        make_box(f"WindowPillar_R_{idx}", size=(0.052, 0.088, zt - zb),
                 location=(S.HALF_W - 0.024, yp, 0.5 * (zb + zt)), bevel=0.008,
                 mat_name="gloss_black", col=col, parent=parent)

    # Резиновые подоконные и верхние уплотнители + тонкие перекладины верхних откидных форточек Setra (как на фото 01/s_07!)
    pts_lb = [(-S.HALF_W + 0.015, y_f_side - (y_f_side - y_r_side) * k / 28.0,
               BS.eval_belt_z(y_f_side - (y_f_side - y_r_side) * k / 28.0)) for k in range(29)]
    make_tube_along_points("WindowBeltSeal_L", pts_lb, radius=0.018, segments=8, samples=29,
                           mat_name="rubber_black", col=col, parent=parent)
    make_tube_along_points("WindowTopTransom_L",
                           [(-S.HALF_W + 0.020, 4.55, 2.08), (-S.HALF_W + 0.020, y_r_side, 2.08)],
                           radius=0.014, segments=8, samples=12, mat_name="trim_black_matte", col=col, parent=parent)

    for stag, y0, y1 in [("FrontMid", S.DOOR1_Y_REAR, S.DOOR2_Y_FRONT), ("Rear", S.DOOR2_Y_REAR, y_r_side)]:
        pts_rb = [(S.HALF_W - 0.015, y0 + (y1 - y0) * k / 18.0,
                   BS.eval_belt_z(y0 + (y1 - y0) * k / 18.0)) for k in range(19)]
        make_tube_along_points(f"WindowBeltSeal_R_{stag}", pts_rb, radius=0.018, segments=8, samples=19,
                               mat_name="rubber_black", col=col, parent=parent)
        make_tube_along_points(f"WindowTopTransom_R_{stag}",
                               [(S.HALF_W - 0.020, y0, 2.08), (S.HALF_W - 0.020, y1, 2.08)],
                               radius=0.014, segments=8, samples=8, mat_name="trim_black_matte", col=col, parent=parent)

    # Вентиляционные жабры охлаждения сзади по обоим бортам (задний свес, Y = -5.0..-5.82!)
    for sx, tag in [(-1, "L"), (1, "R")]:
        for idx in range(6):
            zl = 0.56 + idx * 0.068
            make_box(f"RearSide_CoolingLouver_{tag}_{idx}", size=(0.022, 0.72, 0.024),
                     location=(sx * (S.HALF_W - 0.002), -5.42, zl), rotation=(0.0, sx * 0.24, 0.0),
                     mat_name="trim_black_matte", col=col, parent=parent)

    # Внутренние боковые панели отделки салона под окнами (с ЧИСТЫМИ вырезами над передней и задней арками!)
    make_box("Interior_SideTrim_L_FrontCab", size=(0.045, 1.85, 0.62),
             location=(-S.HALF_W + 0.045, 4.92, 0.66), mat_name="interior_wall_trim_blue", col=col, parent=parent)
    make_box("Interior_SideTrim_L_Mid", size=(0.045, 4.25, 0.62),
             location=(-S.HALF_W + 0.045, 0.60, 0.66), mat_name="interior_wall_trim_blue", col=col, parent=parent)
    make_box("Interior_SideTrim_L_Rear", size=(0.045, 2.50, 0.56),
             location=(-S.HALF_W + 0.045, -4.64, 0.98), mat_name="interior_wall_trim_blue", col=col, parent=parent)
    make_box("Interior_SideTrim_R_Mid", size=(0.045, 2.18, 0.62),
             location=(S.HALF_W - 0.045, 1.62, 0.66), mat_name="interior_wall_trim_blue", col=col, parent=parent)
    make_box("Interior_SideTrim_R_Mid2", size=(0.045, 1.25, 0.62),
             location=(S.HALF_W - 0.045, -1.46, 0.66), mat_name="interior_wall_trim_blue", col=col, parent=parent)
    make_box("Interior_SideTrim_R_Rear", size=(0.045, 2.50, 0.56),
             location=(S.HALF_W - 0.045, -4.64, 0.98), mat_name="interior_wall_trim_blue", col=col, parent=parent)

    return hatch_rl_piv, hatch_rr_piv


def _make_setra_swing_door_leaf(name, width_y, leaf_dir, piv_parent, col):
    """
    Строит фирменную пригородную выносно-сдвижную створку двери Setra (Aussenschwenktür) — БЕЗ СТЕКЛА!
    Цельная панорамная рама с чёрным уплотнителем, нижней белой панелью с изумрудной полосой,
    хромированным внутренним поручнем и 2 выносными изогнутыми рычагами-штангами механизма открывания!
    """
    h_tot = S.Z_DOOR_TOP - S.Z_SKIRT_BOT - 0.055  # 2.13 м (от порога до верха!)
    yc = leaf_dir * (width_y * 0.5 - 0.035)
    z_bot_loc = S.Z_SKIRT_BOT + 0.035 - 1.380     # локально от пивота Z = 1.380
    z_top_loc = S.Z_DOOR_TOP - 0.015 - 1.380
    z_mid_loc = 0.0  # центр высоты

    # Наружная рама двери (4 планки по периметру — окно полностью чистое без стекла!)
    frame_t = 0.042
    frame_w = 0.068
    make_box(f"{name}_FrameTop", size=(frame_t, width_y - 0.012, frame_w),
             location=(0.0, yc, z_top_loc - frame_w * 0.5), bevel=0.006,
             mat_name="gloss_black", col=col, parent=piv_parent)
    make_box(f"{name}_FrameBot", size=(frame_t, width_y - 0.012, 0.24),
             location=(0.0, yc, z_bot_loc + 0.12), bevel=0.006,
             mat_name="paint_setra_white", col=col, parent=piv_parent)
    make_box(f"{name}_FrameBotStripe", size=(0.010, width_y - 0.016, 0.085),
             location=(0.020, yc, z_bot_loc + 0.16),
             mat_name="livery_regional_emerald", col=col, parent=piv_parent)
    make_box(f"{name}_FrameOuterPost", size=(frame_t, frame_w, h_tot),
             location=(0.0, yc - leaf_dir * (width_y * 0.5 - frame_w * 0.5), z_mid_loc), bevel=0.006,
             mat_name="gloss_black", col=col, parent=piv_parent)
    make_box(f"{name}_FrameInnerPost", size=(frame_t, frame_w, h_tot),
             location=(0.0, yc + leaf_dir * (width_y * 0.5 - frame_w * 0.5), z_mid_loc), bevel=0.006,
             mat_name="gloss_black", col=col, parent=piv_parent)
    # Резиновая защитная кромка притвора двери (противозащемление!)
    make_box(f"{name}_SafetyRubberEdge", size=(0.036, 0.028, h_tot - 0.04),
             location=(0.004, yc + leaf_dir * (width_y * 0.5 - 0.008), z_mid_loc), bevel=0.008,
             mat_name="rubber_black", col=col, parent=piv_parent)
    # Поясная перемычка двери Setra + внутренний поручень (жёстко между боковыми стойками створки!)
    make_box(f"{name}_BeltBar", size=(0.040, width_y - 0.06, 0.046),
             location=(0.0, yc, S.Z_BELT_LOW - 1.380), bevel=0.006,
             mat_name="trim_black_matte", col=col, parent=piv_parent)
    make_cylinder(f"{name}_GrabRail", radius=0.015, depth=width_y - 0.10, axis="Y",
                  location=(-0.055, yc, S.Z_BELT_LOW - 1.380 + 0.09),
                  mat_name="handrail_setra_blue", col=col, parent=piv_parent)
    for dy_g in (-width_y * 0.36, width_y * 0.36):
        make_cylinder(f"{name}_GrabBracket_{dy_g:+.2f}", radius=0.011, depth=0.065, axis="X",
                      location=(-0.028, yc + dy_g, S.Z_BELT_LOW - 1.380 + 0.09),
                      mat_name="handrail_setra_grey", col=col, parent=piv_parent)

    # Массивная вертикальная приводная штанга выносно-сдвижной двери (Aussenschwenktür!) + 2 рычага
    make_cylinder(f"{name}_PivotShaft", radius=0.019, depth=h_tot - 0.08, axis="Z",
                  location=(-0.048, 0.0, z_mid_loc), mat_name="handrail_setra_grey", col=col, parent=piv_parent)
    for za, atag in [(z_top_loc - 0.16, "Top"), (z_bot_loc + 0.16, "Bot")]:
        make_tube_along_points(
            f"{name}_SwingArm_{atag}",
            [(-0.048, 0.0, za), (-0.010, leaf_dir * 0.08, za), (0.005, yc * 0.55, za)],
            radius=0.015, segments=10, samples=8, mat_name="forged_steel", col=col, parent=piv_parent
        )


def _build_passenger_doors_and_ramp(col, parent):
    """
    Строит 2 пригородные выносно-сдвижные двери Setra S 315 NF по правому борту (+X):
    - Дверь 1 (open_door_FL): широкая одностворчатая пригородная дверь в переднем свесе (Aussenschwenktür!);
    - Дверь 2 (open_door_FR): широкая двустворчатая средняя дверь (1.36 м) + откидной пандус для колясок!
    """
    # Дверь 1 (передняя пригородная одностворчатая, ширина 0.94 м!)
    d1_piv = make_empty("Door1_Pivot", location=S.PIVOT_D1, col=col, parent=parent, size=0.08)
    _make_setra_swing_door_leaf("Door1_Leaf", S.DOOR1_Y_FRONT - S.DOOR1_Y_REAR, -1.0, d1_piv, col)

    # Дверь 2 (средняя широкая двустворчатая: 2 створки по 0.68 м!)
    w2 = 0.5 * (S.DOOR2_Y_FRONT - S.DOOR2_Y_REAR)
    d2_f_piv = make_empty("Door2_Front_Pivot", location=S.PIVOT_D2_F, col=col, parent=parent, size=0.08)
    d2_r_piv = make_empty("Door2_Rear_Pivot",  location=S.PIVOT_D2_R, col=col, parent=parent, size=0.08)
    _make_setra_swing_door_leaf("Door2_LeafF", w2, -1.0, d2_f_piv, col)
    _make_setra_swing_door_leaf("Door2_LeafR", w2,  1.0, d2_r_piv, col)

    # Откидной жёлто-серый пандус для инвалидных/детских колясок в проёме Двери 2 (анимирован с open_door_FR!)
    ramp_piv = make_empty("Door2_Ramp_Pivot", location=S.PIVOT_RAMP, col=col, parent=parent, size=0.08)
    make_box("Door2_WheelchairRamp_Deck", size=(0.76, 1.02, 0.022),
             location=(-0.38, 0.0, 0.008), bevel=0.005,
             mat_name="bus_floor_altro", col=col, parent=ramp_piv)
    for dy_e in (-0.50, 0.50):
        make_box(f"Door2_WheelchairRamp_Edge_{dy_e:+.1f}", size=(0.76, 0.036, 0.026),
                 location=(-0.38, dy_e, 0.010), bevel=0.004,
                 mat_name="ramp_yellow_edge", col=col, parent=ramp_piv)
    # Наружные и внутренние порожки с жёлтыми полосами безопасности у Двери 1 и Двери 2
    for dtag, y0, y1 in [("D1", S.DOOR1_Y_FRONT, S.DOOR1_Y_REAR), ("D2", S.DOOR2_Y_FRONT, S.DOOR2_Y_REAR)]:
        make_box(f"DoorStep_Sill_{dtag}", size=(0.14, abs(y0 - y1), 0.045),
                 location=(S.HALF_W - 0.07, 0.5 * (y0 + y1), S.Z_FLOOR - 0.020),
                 bevel=0.005, mat_name="ramp_yellow_edge", col=col, parent=parent)
        # Верхний кожух пневмопривода дверей (внутри над дверным порталом!)
        make_box(f"DoorDrive_OverheadBox_{dtag}", size=(0.24, abs(y0 - y1) + 0.14, 0.22),
                 location=(S.HALF_W - 0.13, 0.5 * (y0 + y1), S.Z_DOOR_TOP + 0.12),
                 bevel=0.014, mat_name="interior_wall_light", col=col, parent=parent)

    return d1_piv, d2_f_piv, d2_r_piv, ramp_piv


def build_body_and_closures(root):
    """Собирает весь кузов Setra S 315 NF и возвращает словарь пивотов для драйверов."""
    col = get_or_create_collection("01_Body_Setra_S315NF")
    _build_roof_and_floor_structure(col, root)
    _build_wheel_arches_and_housings(col, root)
    hood_piv = _build_front_mask_and_pillars(col, root)
    trunk_piv = _build_rear_wall_and_engine_lid(col, root)
    hatch_rl_piv, hatch_rr_piv = _build_side_walls_and_windows(col, root)
    d1_piv, d2_f_piv, d2_r_piv, ramp_piv = _build_passenger_doors_and_ramp(col, root)

    return {
        "Door1":   d1_piv,
        "Door2_F": d2_f_piv,
        "Door2_R": d2_r_piv,
        "Ramp":    ramp_piv,
        "HatchRL": hatch_rl_piv,
        "HatchRR": hatch_rr_piv,
        "Hood":    hood_piv,
        "Trunk":   trunk_piv,
    }
