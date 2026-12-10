# -*- coding: utf-8 -*-
"""
Геометрическое ядро и утилиты построения чистой quad-топологии в Blender 5.3.1
для процедурной модели европейского вилочного погрузчика 2.5 т (`generic_forklift`).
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


def make_empty(name, location=(0, 0, 0), rotation=(0, 0, 0), col=None, parent=None, size=0.10):
    """Создаёт пустышку-пивот для рига/анимации узлов."""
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
    """Включает гладкое затенение полигонов (совместимо с Blender 5.3.1)."""
    n_polys = len(mesh.polygons)
    if n_polys > 0:
        mesh.polygons.foreach_set("use_smooth", [True] * n_polys)
    mesh.update()


def add_edge_split_if_needed(obj, angle_deg=35.0):
    """Добавляет Edge Split модификатор для чётких кромок на гладких деталях."""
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
        add_edge_split_if_needed(obj, edge_split_deg)
    return obj


def assign_planar_uv(mesh, axis="Z", flip_x=False, flip_y=False, u_scale=1.0, v_scale=1.0):
    """Назначает чистые планарные UV-координаты для табличек, деколей, приборки и полос."""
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
            uv_layer.data[li].uv = (u * u_scale, v * v_scale)


def assign_box_uv(mesh, scale=1.0):
    """Назначает быстрый tri-planar box UV для деревянных досок и текстурированных объёмов."""
    uv_layer = mesh.uv_layers.new(name="UVMap") if not mesh.uv_layers else mesh.uv_layers.active
    for poly in mesh.polygons:
        n = poly.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for li in poly.loop_indices:
            v = mesh.vertices[mesh.loops[li].vertex_index].co
            if az >= ax and az >= ay:
                uv = (v.x * scale, v.y * scale)
            elif ax >= ay:
                uv = (v.y * scale, v.z * scale)
            else:
                uv = (v.x * scale, v.z * scale)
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
             bevel=0.0, bevel_segs=2, mat_name="chassis_cast_iron", col=None, parent=None,
             box_uv_scale=0.0):
    """Создаёт аккуратный параллелепипед с фаской."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    if bevel > 0.0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=bevel_segs,
                        affect="EDGES", clamp_overlap=True)
    obj = create_mesh_object(name, bm, mat_name=mat_name, col=col, parent=parent,
                             smooth=True, edge_split_deg=35.0, location=location, rotation=rotation)
    if box_uv_scale > 0.0:
        assign_box_uv(obj.data, scale=box_uv_scale)
    return obj


def make_extruded_polygon_2d(name, pts_2d, depth=0.1, axis="Z", bevel=0.0,
                             location=(0, 0, 0), rotation=(0, 0, 0),
                             mat_name="chassis_cast_iron", col=None, parent=None,
                             box_uv_scale=0.0):
    """
    Экструдирует 2D-полигон (список (u, v)) на толщину `depth` (центрировано [-depth/2, +depth/2]):
      axis="Z": (u, v) = (x, y), экструзия вдоль Z;
      axis="X": (u, v) = (y, z), экструзия вдоль X;
      axis="Y": (u, v) = (x, z), экструзия вдоль Y.
    Идеально для кованых L-вил, скруглённого противовеса, боковин корпуса и швеллеров!
    """
    bm = bmesh.new()
    h = depth * 0.5
    v_bot = []
    v_top = []
    for (u, v) in pts_2d:
        if axis == "Z":
            v_bot.append(bm.verts.new((u, v, -h)))
            v_top.append(bm.verts.new((u, v,  h)))
        elif axis == "X":
            v_bot.append(bm.verts.new((-h, u, v)))
            v_top.append(bm.verts.new(( h, u, v)))
        else:  # "Y"
            v_bot.append(bm.verts.new((u, -h, v)))
            v_top.append(bm.verts.new((u,  h, v)))
    n = len(pts_2d)
    bm.faces.new(list(reversed(v_bot)))
    bm.faces.new(v_top)
    for k in range(n):
        k2 = (k + 1) % n
        bm.faces.new((v_bot[k], v_bot[k2], v_top[k2], v_top[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bevel > 0.0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2,
                        affect="EDGES", clamp_overlap=True)
    obj = create_mesh_object(name, bm, mat_name=mat_name, col=col, parent=parent,
                             smooth=True, edge_split_deg=35.0, location=location, rotation=rotation)
    if box_uv_scale > 0.0:
        assign_box_uv(obj.data, scale=box_uv_scale)
    return obj


def make_beam(name, p1, p2, width=0.05, height=0.05, bevel=0.004,
              mat_name="chassis_cast_iron", col=None, parent=None):
    """Создаёт прямую балку/стойку прямоугольного сечения от точки p1 до точки p2."""
    v1 = Vector(p1)
    v2 = Vector(p2)
    diff = v2 - v1
    length = max(diff.length, 1e-4)
    mid = 0.5 * (v1 + v2)
    rot = diff.normalized().to_track_quat("Z", "Y").to_euler()
    return make_box(name, size=(width, height, length), location=mid, rotation=rot,
                    bevel=bevel, mat_name=mat_name, col=col, parent=parent)


def make_rod(name, p1, p2, radius=0.02, segments=16, mat_name="machined_steel", col=None, parent=None):
    """Создаёт цилиндрическую тягу/штангу/гидроцилиндр строго между точками p1 и p2."""
    v1 = Vector(p1)
    v2 = Vector(p2)
    diff = v2 - v1
    length = max(diff.length, 1e-4)
    mid = 0.5 * (v1 + v2)
    rot = diff.normalized().to_track_quat("Z", "Y").to_euler()
    return make_cylinder(name, radius=radius, depth=length, segments=segments, axis="Z",
                         location=mid, rotation=rot, mat_name=mat_name, col=col, parent=parent)


def make_cylinder(name, radius=0.05, depth=0.1, segments=32, axis="Z",
                  location=(0, 0, 0), rotation=(0, 0, 0), cap_ends=True,
                  bevel=0.0, mat_name="machined_steel", col=None, parent=None,
                  r_top=None):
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
            bmesh.ops.bevel(bm, geom=cap_edges, offset=bevel, segments=2, affect="EDGES", clamp_overlap=True)
    return create_mesh_object(name, bm, mat_name=mat_name, col=col, parent=parent,
                              smooth=True, edge_split_deg=35.0, location=location, rotation=rotation)


def make_hollow_cylinder(name, r_outer=0.05, r_inner=0.035, depth=0.1, segments=36,
                         axis="Z", location=(0, 0, 0), rotation=(0, 0, 0),
                         mat_name="machined_steel", col=None, parent=None):
    """Создаёт полый цилиндр (гильзу, втулку, трубу, коронную шестерню)."""
    bm = bmesh.new()
    h = depth / 2.0
    ring_o_b, ring_o_t, ring_i_b, ring_i_t = [], [], [], []
    for k in range(segments):
        a = 2.0 * math.pi * k / segments
        ca, sa = math.cos(a), math.sin(a)
        ring_o_b.append(bm.verts.new((r_outer * ca, r_outer * sa, -h)))
        ring_o_t.append(bm.verts.new((r_outer * ca, r_outer * sa,  h)))
        ring_i_b.append(bm.verts.new((r_inner * ca, r_inner * sa, -h)))
        ring_i_t.append(bm.verts.new((r_inner * ca, r_inner * sa,  h)))
    for k in range(segments):
        k2 = (k + 1) % segments
        bm.faces.new((ring_o_b[k], ring_o_b[k2], ring_o_t[k2], ring_o_t[k]))
        bm.faces.new((ring_i_t[k], ring_i_t[k2], ring_i_b[k2], ring_i_b[k]))
        bm.faces.new((ring_o_t[k], ring_o_t[k2], ring_i_t[k2], ring_i_t[k]))
        bm.faces.new((ring_i_b[k], ring_i_b[k2], ring_o_b[k2], ring_o_b[k]))
    if axis == "X":
        bmesh.ops.rotate(bm, matrix=Matrix.Rotation(math.pi / 2.0, 3, "Y"), verts=bm.verts)
    elif axis == "Y":
        bmesh.ops.rotate(bm, matrix=Matrix.Rotation(math.pi / 2.0, 3, "X"), verts=bm.verts)
    return create_mesh_object(name, bm, mat_name=mat_name, col=col, parent=parent,
                              smooth=True, edge_split_deg=35.0, location=location, rotation=rotation)


def make_tube_along_points(name, points, radius=0.015, segments=14, samples=28,
                           closed=False, cap_ends=True, mat_name="rubber_black",
                           col=None, parent=None, radius_fn=None):
    """Протягивает трубу/шланг/выхлоп/поручень вдоль 3D-кривой Катмулла-Рома."""
    pts = sample_curve(points, samples) if len(points) > 2 else [Vector(p) for p in points]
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
        if abs(tang.dot(prev_n)) > 0.95:
            prev_n = Vector((1, 0, 0))
        bn = tang.cross(prev_n).normalized()
        nm = bn.cross(tang).normalized()
        prev_n = nm
        r = radius_fn(i / max(1, n_pts - 1)) if radius_fn else radius
        ring = []
        for k in range(segments):
            a = 2.0 * math.pi * k / segments
            pt = p + (nm * math.cos(a) + bn * math.sin(a)) * r
            ring.append(bm.verts.new(pt))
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


def make_coil_spring(name, radius=0.055, wire_radius=0.007, height=0.26, turns=6.5,
                     segs_per_turn=24, wire_segs=10, location=(0, 0, 0), rotation=(0, 0, 0),
                     mat_name="chassis_cast_iron", col=None, parent=None, r_end_taper=0.92):
    """Генерирует винтовую пружину (клапаны, подвеска кресла)."""
    total_pts = int(turns * segs_per_turn) + 1
    pts = []
    for i in range(total_pts):
        f = i / (total_pts - 1)
        ang = f * turns * 2.0 * math.pi
        if f < 0.08:
            z = height * 0.04 * (f / 0.08)
            r = radius * (r_end_taper + (1.0 - r_end_taper) * (f / 0.08))
        elif f > 0.92:
            u = (f - 0.92) / 0.08
            z = height * (0.96 + 0.04 * u)
            r = radius * (1.0 - (1.0 - r_end_taper) * u)
        else:
            u = (f - 0.08) / 0.84
            z = height * (0.04 + 0.92 * u)
            r = radius
        pts.append(Vector((r * math.cos(ang), r * math.sin(ang), z - height / 2.0)))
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


def make_helical_gear(name, teeth=28, pitch_radius=0.045, width=0.018, bore_radius=0.016,
                      helix_deg=20.0, axis="Y", location=(0, 0, 0), rotation=(0, 0, 0),
                      mat_name="machined_steel", col=None, parent=None, slices=3):
    """Генерирует косозубую или прямозубую шестерню (ГРМ, планетарный редуктор, насос)."""
    bm = bmesh.new()
    module = (2.0 * pitch_radius) / max(teeth, 6)
    r_root = max(bore_radius + 0.002, pitch_radius - 1.15 * module)
    r_tip = pitch_radius + 0.95 * module
    twist_total = math.tan(math.radians(helix_deg)) * width / max(pitch_radius, 0.005)
    n_prof = teeth * 4
    outer_rings, inner_rings = [], []
    for s in range(slices + 1):
        sf = s / slices
        z = (sf - 0.5) * width
        tw = (sf - 0.5) * twist_total
        o_ring, i_ring = [], []
        for t in range(teeth):
            a0 = 2.0 * math.pi * t / teeth + tw
            step = 2.0 * math.pi / teeth
            pts_tooth = [
                (r_root, a0 + step * 0.08),
                (r_tip,  a0 + step * 0.30),
                (r_tip,  a0 + step * 0.56),
                (r_root, a0 + step * 0.78),
            ]
            for rad, ang in pts_tooth:
                o_ring.append(bm.verts.new((rad * math.cos(ang), rad * math.sin(ang), z)))
                i_ring.append(bm.verts.new((bore_radius * math.cos(ang), bore_radius * math.sin(ang), z)))
        outer_rings.append(o_ring)
        inner_rings.append(i_ring)
    for s in range(slices):
        for k in range(n_prof):
            k2 = (k + 1) % n_prof
            bm.faces.new((outer_rings[s][k], outer_rings[s][k2], outer_rings[s + 1][k2], outer_rings[s + 1][k]))
            bm.faces.new((inner_rings[s + 1][k], inner_rings[s + 1][k2], inner_rings[s][k2], inner_rings[s][k]))
    for k in range(n_prof):
        k2 = (k + 1) % n_prof
        bm.faces.new((outer_rings[-1][k], outer_rings[-1][k2], inner_rings[-1][k2], inner_rings[-1][k]))
        bm.faces.new((inner_rings[0][k], inner_rings[0][k2], outer_rings[0][k2], outer_rings[0][k]))
    if axis == "X":
        bmesh.ops.rotate(bm, matrix=Matrix.Rotation(math.pi / 2.0, 3, "Y"), verts=bm.verts)
    elif axis == "Y":
        bmesh.ops.rotate(bm, matrix=Matrix.Rotation(math.pi / 2.0, 3, "X"), verts=bm.verts)
    return create_mesh_object(name, bm, mat_name=mat_name, col=col, parent=parent,
                              smooth=True, edge_split_deg=32.0, location=location, rotation=rotation)


def make_ring_gear(name, teeth=42, pitch_radius=0.088, outer_radius=0.105, width=0.026,
                   axis="X", location=(0, 0, 0), rotation=(0, 0, 0),
                   mat_name="forged_steel", col=None, parent=None):
    """Генерирует эпициклическую коронную шестерню с ВНУТРЕННИМИ зубьями (планетарный редуктор!)."""
    bm = bmesh.new()
    module = (2.0 * pitch_radius) / max(teeth, 12)
    r_tip_in = pitch_radius - 0.85 * module
    r_root_in = min(outer_radius - 0.005, pitch_radius + 1.05 * module)
    h = width * 0.5
    n_prof = teeth * 4
    o_bot, o_top, i_bot, i_top = [], [], [], []
    step = 2.0 * math.pi / teeth
    for t in range(teeth):
        a0 = 2.0 * math.pi * t / teeth
        for (rad_in, ang) in [
            (r_root_in, a0 + step * 0.08),
            (r_tip_in,  a0 + step * 0.30),
            (r_tip_in,  a0 + step * 0.56),
            (r_root_in, a0 + step * 0.78),
        ]:
            ca, sa = math.cos(ang), math.sin(ang)
            o_bot.append(bm.verts.new((outer_radius * ca, outer_radius * sa, -h)))
            o_top.append(bm.verts.new((outer_radius * ca, outer_radius * sa,  h)))
            i_bot.append(bm.verts.new((rad_in * ca, rad_in * sa, -h)))
            i_top.append(bm.verts.new((rad_in * ca, rad_in * sa,  h)))
    for k in range(n_prof):
        k2 = (k + 1) % n_prof
        bm.faces.new((o_bot[k], o_bot[k2], o_top[k2], o_top[k]))
        bm.faces.new((i_top[k], i_top[k2], i_bot[k2], i_bot[k]))
        bm.faces.new((o_top[k], o_top[k2], i_top[k2], i_top[k]))
        bm.faces.new((i_bot[k], i_bot[k2], o_bot[k2], o_bot[k]))
    if axis == "X":
        bmesh.ops.rotate(bm, matrix=Matrix.Rotation(math.pi / 2.0, 3, "Y"), verts=bm.verts)
    elif axis == "Y":
        bmesh.ops.rotate(bm, matrix=Matrix.Rotation(math.pi / 2.0, 3, "X"), verts=bm.verts)
    return create_mesh_object(name, bm, mat_name=mat_name, col=col, parent=parent,
                              smooth=True, edge_split_deg=32.0, location=location, rotation=rotation)


def make_uv_plate(name, width, height, thickness=0.005, facing="+Y",
                  location=(0, 0, 0), rotation=(0, 0, 0),
                  mat_name="decal_logistics_banner", col=None, parent=None,
                  u_scale=1.0, v_scale=1.0):
    """Создаёт плоскую табличку/деколь с точно сориентированной UV-развёрткой."""
    bm = bmesh.new()
    if facing in ("+Y", "-Y"):
        size = (width, thickness, height)
        axis = "Y"
        flip_x = (facing == "+Y")
    elif facing in ("+X", "-X"):
        size = (thickness, width, height)
        axis = "X"
        flip_x = (facing == "-X")
    else:
        size = (width, height, thickness)
        axis = "Z"
        flip_x = False

    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    obj = create_mesh_object(name, bm, mat_name=mat_name, col=col, parent=parent,
                             smooth=False, location=location, rotation=rotation)
    assign_planar_uv(obj.data, axis=axis, flip_x=flip_x, flip_y=False, u_scale=u_scale, v_scale=v_scale)
    return obj


def make_3d_text(name, body, size=0.06, extrude=0.003, location=(0, 0, 0),
                 rotation=(0, 0, 0), mat_name="chrome", col=None, parent=None,
                 align_x="CENTER", align_y="CENTER"):
    """Создаёт 3D-надпись (FONT), которая затем в assemble.py конвертируется в Mesh."""
    curve = bpy.data.curves.new(name=name, type="FONT")
    curve.body = body
    curve.size = size
    curve.extrude = extrude
    curve.bevel_depth = extrude * 0.25
    curve.bevel_resolution = 2
    curve.align_x = align_x
    curve.align_y = align_y
    curve.resolution_u = 4
    obj = bpy.data.objects.new(name, curve)
    obj.location = location
    obj.rotation_euler = rotation
    mat = get_material(mat_name) if isinstance(mat_name, str) else mat_name
    obj.data.materials.append(mat)
    if col is not None:
        col.objects.link(obj)
    else:
        bpy.context.scene.collection.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj
