# -*- coding: utf-8 -*-
"""
Геометрическое ядро и утилиты построения чистой quad-топологии в Blender 5.3.1
для 3-секционного сочленённого трамвая DUEWAG N8C (1986).
"""

import math
import bpy
import bmesh
from mathutils import Vector, Matrix
from materials import get_material


def get_or_create_collection(name, parent=None):
    """Возвращает существующую коллекцию или создаёт новую в иерархии сцены."""
    if name in bpy.data.collections:
        col = bpy.data.collections[name]
    else:
        col = bpy.data.collections.new(name)
        if parent is None:
            bpy.context.scene.collection.children.link(col)
        else:
            parent.children.link(col)
    return col


def make_empty(name, location=(0, 0, 0), rotation=(0, 0, 0), col=None, parent=None, size=0.14):
    """Создаёт пустышку-пивот для рига дверей, тележек, осей, пантографа и роторов."""
    emp = bpy.data.objects.new(name, None)
    emp.empty_display_type = "ARROWS"
    emp.empty_display_size = size
    emp.location = location
    emp.rotation_euler = rotation
    if col is not None:
        col.objects.link(emp)
    else:
        bpy.context.scene.collection.objects.link(emp)
    if parent is not None:
        emp.parent = parent
    return emp


def set_smooth(mesh):
    """Включает гладкое затенение полигонов (Blender 5.3.1)."""
    n_polys = len(mesh.polygons)
    if n_polys > 0:
        mesh.polygons.foreach_set("use_smooth", [True] * n_polys)
    mesh.update()


def add_edge_split(obj, angle_deg=35.0):
    """Добавляет Edge Split модификатор для чётких граней на гладких поверхностях."""
    mod = obj.modifiers.new("EdgeSplit", "EDGE_SPLIT")
    mod.use_edge_angle = True
    mod.split_angle = math.radians(angle_deg)
    mod.use_edge_sharp = True
    return mod


def create_mesh_object(name, bm, mat_name=None, col=None, parent=None,
                       smooth=True, edge_split_deg=None, location=(0, 0, 0), rotation=(0, 0, 0)):
    """Превращает BMesh в объект Blender, пересчитывает нормали, назначает материал."""
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    if smooth:
        set_smooth(mesh)

    obj = bpy.data.objects.new(name, mesh)
    obj.location = location
    obj.rotation_euler = rotation
    if mat_name:
        mat = get_material(mat_name) if isinstance(mat_name, str) else mat_name
        obj.data.materials.append(mat)
    if col is not None:
        col.objects.link(obj)
    else:
        bpy.context.scene.collection.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    if edge_split_deg is not None:
        add_edge_split(obj, edge_split_deg)
    return obj


def assign_planar_uv(mesh, axis="Y", flip_x=False, flip_y=False):
    """Назначает чистые планарные UV-координаты [0..1] для табло, деколей, приборных панелей."""
    uv_layer = mesh.uv_layers.new(name="UVMap") if not mesh.uv_layers else mesh.uv_layers.active
    verts = mesh.vertices
    if not verts:
        return
    coords = []
    for v in verts:
        if axis == "Y":
            coords.append((v.co.x, v.co.z))
        elif axis == "X":
            coords.append((v.co.y, v.co.z))
        else:
            coords.append((v.co.x, v.co.y))
    us = [c[0] for c in coords]
    vs = [c[1] for c in coords]
    umin, umax = min(us), max(us)
    vmin, vmax = min(vs), max(vs)
    du = max(umax - umin, 1e-6)
    dv = max(vmax - vmin, 1e-6)
    for poly in mesh.polygons:
        for li in poly.loop_indices:
            vi = mesh.loops[li].vertex_index
            u = (coords[vi][0] - umin) / du
            v = (coords[vi][1] - vmin) / dv
            if flip_x:
                u = 1.0 - u
            if flip_y:
                v = 1.0 - v
            uv_layer.data[li].uv = (u, v)


def assign_box_uv(mesh, scale=1.0):
    """Назначает кубическую проекцию UV (для ткани кресел, пола Altro и металла)."""
    uv_layer = mesh.uv_layers.new(name="UVMap") if not mesh.uv_layers else mesh.uv_layers.active
    verts = mesh.vertices
    for poly in mesh.polygons:
        n = poly.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for li in poly.loop_indices:
            co = verts[mesh.loops[li].vertex_index].co
            if az >= ax and az >= ay:
                uv = (co.x * scale, co.y * scale)
            elif ax >= ay:
                uv = (co.y * scale, co.z * scale)
            else:
                uv = (co.x * scale, co.z * scale)
            uv_layer.data[li].uv = uv


def catmull_rom(pts, t):
    """Вычисляет точку на сплайне Катмулла-Рома при t in [0, 1]."""
    n = len(pts)
    if n == 1:
        return Vector(pts[0])
    t = max(0.0, min(1.0, t))
    seg = t * (n - 1)
    i = min(int(seg), n - 2)
    u = seg - i
    p0 = Vector(pts[max(i - 1, 0)])
    p1 = Vector(pts[i])
    p2 = Vector(pts[i + 1])
    p3 = Vector(pts[min(i + 2, n - 1)])
    u2 = u * u
    u3 = u2 * u
    return 0.5 * (
        (2.0 * p1)
        + (-p0 + p2) * u
        + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * u2
        + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * u3
    )


def sample_curve(pts, n_samples):
    """Дискретизирует 3D-сплайн Катмулла-Рома в n_samples точек."""
    return [catmull_rom(pts, i / max(1, n_samples - 1)) for i in range(n_samples)]


def make_box(name, size=(1, 1, 1), location=(0, 0, 0), rotation=(0, 0, 0),
             bevel=0.0, bevel_segs=2, mat_name="chassis_black", col=None, parent=None,
             edge_split_deg=35.0):
    """Создаёт аккуратный параллелепипед с фаской."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    if bevel > 0.0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=bevel_segs,
                        affect="EDGES", clamp_overlap=True)
    return create_mesh_object(name, bm, mat_name=mat_name, col=col, parent=parent,
                              smooth=True, edge_split_deg=edge_split_deg,
                              location=location, rotation=rotation)


def make_cylinder(name, radius=0.05, depth=0.1, segments=28, axis="Z",
                  location=(0, 0, 0), rotation=(0, 0, 0), cap_ends=True,
                  bevel=0.0, mat_name="machined_steel", col=None, parent=None, r_top=None):
    """Создаёт цилиндр или усечённый конус, ориентированный по оси X/Y/Z."""
    bm = bmesh.new()
    rt = radius if r_top is None else r_top
    bmesh.ops.create_cone(
        bm, cap_ends=cap_ends, cap_tris=False, segments=segments,
        radius1=radius, radius2=rt, depth=depth
    )
    if axis == "X":
        bmesh.ops.rotate(bm, matrix=Matrix.Rotation(math.pi / 2.0, 3, "Y"), verts=bm.verts)
    elif axis == "Y":
        bmesh.ops.rotate(bm, matrix=Matrix.Rotation(math.pi / 2.0, 3, "X"), verts=bm.verts)
    if bevel > 0.0 and cap_ends:
        cap_edges = [e for e in bm.edges if len(e.link_faces) == 2 and
                     abs(e.link_faces[0].normal.dot(e.link_faces[1].normal)) < 0.5]
        if cap_edges:
            bmesh.ops.bevel(bm, geom=cap_edges, offset=bevel, segments=2,
                            affect="EDGES", clamp_overlap=True)
    return create_mesh_object(name, bm, mat_name=mat_name, col=col, parent=parent,
                              smooth=True, edge_split_deg=35.0, location=location, rotation=rotation)


def make_hollow_cylinder(name, r_outer=0.05, r_inner=0.035, depth=0.1, segments=32,
                         axis="Z", location=(0, 0, 0), rotation=(0, 0, 0),
                         mat_name="machined_steel", col=None, parent=None):
    """Создаёт полый цилиндр (трубу, втулку, кольцо, полый вал Hohlwelle)."""
    bm = bmesh.new()
    h = depth * 0.5
    ro_b, ro_t, ri_b, ri_t = [], [], [], []
    for k in range(segments):
        a = 2.0 * math.pi * k / segments
        ca, sa = math.cos(a), math.sin(a)
        ro_b.append(bm.verts.new((r_outer * ca, r_outer * sa, -h)))
        ro_t.append(bm.verts.new((r_outer * ca, r_outer * sa,  h)))
        ri_b.append(bm.verts.new((r_inner * ca, r_inner * sa, -h)))
        ri_t.append(bm.verts.new((r_inner * ca, r_inner * sa,  h)))
    for k in range(segments):
        k2 = (k + 1) % segments
        bm.faces.new((ro_b[k], ro_b[k2], ro_t[k2], ro_t[k]))
        bm.faces.new((ri_t[k], ri_t[k2], ri_b[k2], ri_b[k]))
        bm.faces.new((ro_t[k], ro_t[k2], ri_t[k2], ri_t[k]))
        bm.faces.new((ri_b[k], ri_b[k2], ro_b[k2], ro_b[k]))
    if axis == "X":
        bmesh.ops.rotate(bm, matrix=Matrix.Rotation(math.pi / 2.0, 3, "Y"), verts=bm.verts)
    elif axis == "Y":
        bmesh.ops.rotate(bm, matrix=Matrix.Rotation(math.pi / 2.0, 3, "X"), verts=bm.verts)
    return create_mesh_object(name, bm, mat_name=mat_name, col=col, parent=parent,
                              smooth=True, edge_split_deg=35.0, location=location, rotation=rotation)


def make_lathe(name, profile_rz, segments=48, axis="X", location=(0, 0, 0), rotation=(0, 0, 0),
               mat_name="machined_steel", col=None, parent=None, closed_profile=True):
    """Создаёт тело вращения по профилю [(axial_pos, radius), ...] — идеально для трамвайных колёс с ребордой!"""
    bm = bmesh.new()
    rings = []
    for pos, rad in profile_rz:
        ring = []
        for k in range(segments):
            a = 2.0 * math.pi * k / segments
            ca, sa = math.cos(a), math.sin(a)
            if axis == "X":
                pt = (pos, rad * ca, rad * sa)
            elif axis == "Y":
                pt = (rad * ca, pos, rad * sa)
            else:
                pt = (rad * ca, rad * sa, pos)
            ring.append(bm.verts.new(pt))
        rings.append(ring)

    n_rings = len(rings)
    limit = n_rings if closed_profile else n_rings - 1
    for i in range(limit):
        r1 = rings[i]
        r2 = rings[(i + 1) % n_rings]
        for k in range(segments):
            k2 = (k + 1) % segments
            bm.faces.new((r1[k], r1[k2], r2[k2], r2[k]))
    return create_mesh_object(name, bm, mat_name=mat_name, col=col, parent=parent,
                              smooth=True, edge_split_deg=32.0, location=location, rotation=rotation)


def make_extruded_profile(name, pts_xz, y0, y1, mat_name="paint_sky_blue",
                          col=None, parent=None, cap_ends=True, edge_split_deg=35.0):
    """Выдавливает замкнутый 2D-контур [(x, z), ...] вдоль оси Y от y0 до y1."""
    bm = bmesh.new()
    r0 = [bm.verts.new((x, y0, z)) for (x, z) in pts_xz]
    r1 = [bm.verts.new((x, y1, z)) for (x, z) in pts_xz]
    n = len(pts_xz)
    for k in range(n):
        k2 = (k + 1) % n
        bm.faces.new((r0[k], r0[k2], r1[k2], r1[k]))
    if cap_ends and n >= 3:
        bm.faces.new(list(reversed(r0)))
        bm.faces.new(r1)
    return create_mesh_object(name, bm, mat_name=mat_name, col=col, parent=parent,
                              smooth=True, edge_split_deg=edge_split_deg)


def make_tube_along_points(name, points, radius=0.016, segments=12, samples=20,
                           closed=False, cap_ends=True, mat_name="rubber_black",
                           col=None, parent=None, smooth_curve=True):
    """Протягивает трубу/поручень/кабель вдоль 3D-точек."""
    pts = sample_curve(points, samples) if (smooth_curve and len(points) > 2) else [Vector(p) for p in points]
    bm = bmesh.new()
    rings = []
    n_pts = len(pts)
    prev_n = Vector((0, 0, 1))
    for i, p in enumerate(pts):
        if i == 0:
            tang = (pts[1] - pts[0]).normalized()
        elif i == n_pts - 1:
            tang = (pts[-1] - pts[-2]).normalized()
        else:
            tang = (pts[i + 1] - pts[i - 1]).normalized()
        if tang.length < 1e-6:
            tang = Vector((0, 1, 0))
        if abs(tang.dot(prev_n)) > 0.94:
            prev_n = Vector((1, 0, 0))
        bn = tang.cross(prev_n).normalized()
        nm = bn.cross(tang).normalized()
        prev_n = nm
        ring = []
        for k in range(segments):
            a = 2.0 * math.pi * k / segments
            ring.append(bm.verts.new(p + (nm * math.cos(a) + bn * math.sin(a)) * radius))
        rings.append(ring)

    for i in range(n_pts - 1):
        r1, r2 = rings[i], rings[i + 1]
        for k in range(segments):
            k2 = (k + 1) % segments
            bm.faces.new((r1[k], r1[k2], r2[k2], r2[k]))
    if closed and n_pts > 2:
        r1, r2 = rings[-1], rings[0]
        for k in range(segments):
            k2 = (k + 1) % segments
            bm.faces.new((r1[k], r1[k2], r2[k2], r2[k]))
    elif cap_ends:
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])
    return create_mesh_object(name, bm, mat_name=mat_name, col=col, parent=parent,
                              smooth=True, edge_split_deg=42.0)


def make_strut(name, p0, p1, radius=0.018, segments=12, mat_name="chassis_black",
               col=None, parent=None, extend=0.0):
    """Создаёт цилиндрическую тягу/поручень/стойку точно между точками p0 и p1."""
    v0, v1 = Vector(p0), Vector(p1)
    d = v1 - v0
    L = d.length
    if L < 1e-5:
        return None
    u = d / L
    v0 = v0 - u * extend
    v1 = v1 + u * extend
    L_tot = (v1 - v0).length
    mid = 0.5 * (v0 + v1)
    rot = u.to_track_quat("Z", "Y").to_euler()
    return make_cylinder(name, radius=radius, depth=L_tot, segments=segments, axis="Z",
                         location=mid, rotation=rot, mat_name=mat_name, col=col, parent=parent)


def make_coil_spring(name, radius=0.065, wire_radius=0.011, height=0.22, turns=5.5,
                     segs_per_turn=20, wire_segs=10, location=(0, 0, 0), rotation=(0, 0, 0),
                     mat_name="chassis_black", col=None, parent=None):
    """Генерирует винтовую пружину подвешивания тележки."""
    total_pts = int(turns * segs_per_turn) + 1
    pts = []
    for i in range(total_pts):
        f = i / (total_pts - 1)
        ang = f * turns * 2.0 * math.pi
        z = (f - 0.5) * height
        pts.append(Vector((radius * math.cos(ang), radius * math.sin(ang), z)))

    bm = bmesh.new()
    rings = []
    for i, p in enumerate(pts):
        tang = (pts[min(i + 1, total_pts - 1)] - pts[max(i - 1, 0)]).normalized()
        rad = Vector((p.x, p.y, 0.0)).normalized()
        bn = tang.cross(rad).normalized()
        nm = bn.cross(tang).normalized()
        ring = []
        for k in range(wire_segs):
            a = 2.0 * math.pi * k / wire_segs
            ring.append(bm.verts.new(p + (nm * math.cos(a) + bn * math.sin(a)) * wire_radius))
        rings.append(ring)
    for i in range(total_pts - 1):
        r1, r2 = rings[i], rings[i + 1]
        for k in range(wire_segs):
            k2 = (k + 1) % wire_segs
            bm.faces.new((r1[k], r1[k2], r2[k2], r2[k]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    return create_mesh_object(name, bm, mat_name=mat_name, col=col, parent=parent,
                              smooth=True, location=location, rotation=rotation)


def make_bevel_gear(name, teeth=22, r_outer=0.145, r_inner=0.088, height=0.052, bore=0.048,
                    axis="X", location=(0, 0, 0), rotation=(0, 0, 0),
                    mat_name="machined_steel", col=None, parent=None):
    """Генерирует коническую шестерню редуктора DUEWAG Hohlwellenantrieb."""
    bm = bmesh.new()
    n_prof = teeth * 4
    ring_bot_o, ring_top_o, ring_bot_i, ring_top_i = [], [], [], []
    step = 2.0 * math.pi / teeth
    for t in range(teeth):
        a0 = 2.0 * math.pi * t / teeth
        tooth_h = height * 0.42
        for (rad_fac, h_add, ang_off) in [
            (0.90, 0.0,     0.08),
            (1.00, tooth_h, 0.28),
            (1.00, tooth_h, 0.56),
            (0.90, 0.0,     0.78),
        ]:
            ang = a0 + step * ang_off
            ca, sa = math.cos(ang), math.sin(ang)
            ring_bot_o.append(bm.verts.new((r_outer * ca, r_outer * sa, 0.0)))
            ring_top_o.append(bm.verts.new((r_inner * rad_fac * ca, r_inner * rad_fac * sa, height * 0.58 + h_add)))
            ring_bot_i.append(bm.verts.new((bore * ca, bore * sa, 0.0)))
            ring_top_i.append(bm.verts.new((bore * ca, bore * sa, height * 0.58)))
    for k in range(n_prof):
        k2 = (k + 1) % n_prof
        bm.faces.new((ring_bot_o[k], ring_bot_o[k2], ring_top_o[k2], ring_top_o[k]))
        bm.faces.new((ring_top_o[k], ring_top_o[k2], ring_top_i[k2], ring_top_i[k]))
        bm.faces.new((ring_top_i[k], ring_top_i[k2], ring_bot_i[k2], ring_bot_i[k]))
        bm.faces.new((ring_bot_i[k], ring_bot_i[k2], ring_bot_o[k2], ring_bot_o[k]))

    if axis == "X":
        bmesh.ops.rotate(bm, matrix=Matrix.Rotation(math.pi / 2.0, 3, "Y"), verts=bm.verts)
    elif axis == "Y":
        bmesh.ops.rotate(bm, matrix=Matrix.Rotation(math.pi / 2.0, 3, "X"), verts=bm.verts)
    return create_mesh_object(name, bm, mat_name=mat_name, col=col, parent=parent,
                              smooth=True, edge_split_deg=30.0, location=location, rotation=rotation)


def make_porcelain_insulator(name, r_core=0.032, r_shed=0.068, height=0.16, n_sheds=4,
                             segments=24, location=(0, 0, 0), rotation=(0, 0, 0),
                             mat_name="porcelain_insulator", col=None, parent=None):
    """Генерирует ребристый высоковольтный фарфоровый изолятор (для пантографа и шины 600V DC)."""
    prof = [(-height * 0.5, 0.002), (-height * 0.5, r_core * 1.15)]
    step = (height * 0.84) / n_sheds
    z0 = -height * 0.42
    for i in range(n_sheds):
        za = z0 + i * step
        prof.append((za + step * 0.15, r_core))
        prof.append((za + step * 0.42, r_shed))
        prof.append((za + step * 0.58, r_shed * 0.96))
        prof.append((za + step * 0.85, r_core))
    prof.append((height * 0.5, r_core * 1.15))
    prof.append((height * 0.5, 0.002))
    return make_lathe(name, prof, segments=segments, axis="Z",
                      location=location, rotation=rotation,
                      mat_name=mat_name, col=col, parent=parent, closed_profile=False)


def make_textured_plate(name, width, height, thickness=0.006, axis="Y",
                        location=(0, 0, 0), rotation=(0, 0, 0),
                        mat_name="matrix_front", col=None, parent=None,
                        flip_x=False, flip_y=False):
    """Создаёт тонкую пластину с точным планарным UV для табло, деколей, приборных шкал."""
    if axis == "Y":
        sz = (width, thickness, height)
    elif axis == "X":
        sz = (thickness, width, height)
    else:
        sz = (width, height, thickness)
    obj = make_box(name, size=sz, location=location, rotation=rotation,
                   bevel=0.0, mat_name=mat_name, col=col, parent=parent, edge_split_deg=45.0)
    assign_planar_uv(obj.data, axis=axis, flip_x=flip_x, flip_y=flip_y)
    return obj


def add_3d_text(name, text_str, size=0.14, extrude=0.004, location=(0, 0, 0),
                rotation=(0, 0, 0), mat_name="paint_polar_white", col=None, parent=None):
    """Создаёт объёмный 3D-шильдик/номер (конвертируется в Mesh в assemble.py)."""
    curve = bpy.data.curves.new(name=f"{name}_Curve", type="FONT")
    curve.body = text_str
    curve.size = size
    curve.extrude = extrude
    curve.bevel_depth = min(extrude * 0.25, 0.0012)
    curve.align_x = "CENTER"
    curve.align_y = "CENTER"
    obj = bpy.data.objects.new(name, curve)
    obj.location = location
    obj.rotation_euler = rotation
    obj.data.materials.append(get_material(mat_name))
    if col is not None:
        col.objects.link(obj)
    else:
        bpy.context.scene.collection.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj
