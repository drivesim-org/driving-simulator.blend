# -*- coding: utf-8 -*-
"""
Геометрическое ядро и утилиты построения чистой quad-топологии в Blender 5.3.1
для Opel Corsa B (1997 Facelift) · 1.5 TD (Isuzu X15DT).
Включает сплайны, создание мешей, фланцы, шестерни, пружины, протягивание труб
и процедурный генератор аутентичной 3D-эмблемы Opel Blitz (кольцо + Z-молния).
"""

import math
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler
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


def link_to_collection(obj, col):
    """Привязывает объект исключительно к указанной коллекции."""
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)


def make_empty(name, location=(0, 0, 0), rotation=(0, 0, 0), col=None, parent=None, size=0.12):
    """Создаёт пустышку-пивот для рига/открывания дверей, колёс и узлов."""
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


def set_smooth(mesh, sharp_angle_deg=None):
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


def add_subsurf(obj, levels=1, render_levels=2):
    """Добавляет Subdivision Surface для гладких Class-A и мягких форм (удаляет конфликтующий EdgeSplit!)."""
    for m in list(obj.modifiers):
        if m.type == "EDGE_SPLIT":
            obj.modifiers.remove(m)
    mod = obj.modifiers.new("Subsurf", "SUBSURF")
    mod.levels = levels
    mod.render_levels = render_levels
    mod.uv_smooth = "PRESERVE_CORNERS"
    return mod


def add_solidify(obj, thickness=0.004, offset=-1.0):
    """Придаёт листовой детали реальную толщину металла/пластика."""
    mod = obj.modifiers.new("Solidify", "SOLIDIFY")
    mod.thickness = thickness
    mod.offset = offset
    mod.use_even_offset = True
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


def assign_planar_uv(mesh, axis="Z", flip_x=False, flip_y=False):
    """Назначает чистые планарные UV-координаты [0..1] для экранов, номеров и бейджей."""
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


def interp1d_linear(xs, ys, x):
    """Кусочно-линейная интерполяция по отсортированным узлам."""
    if x <= xs[0]:
        return ys[0]
    if x >= xs[-1]:
        return ys[-1]
    for i in range(len(xs) - 1):
        if xs[i] <= x <= xs[i + 1]:
            t = (x - xs[i]) / max(xs[i + 1] - xs[i], 1e-9)
            return ys[i] * (1.0 - t) + ys[i + 1] * t
    return ys[-1]


def interp1d_smooth(xs, ys, x):
    """Гладкая монотонная интерполяция Эрмита (Fritsch-Carlson) без осцилляций."""
    n = len(xs)
    if x <= xs[0]:
        return ys[0]
    if x >= xs[-1]:
        return ys[-1]
    i = 0
    for k in range(n - 1):
        if xs[k] <= x <= xs[k + 1]:
            i = k
            break
    h = xs[i + 1] - xs[i]
    t = (x - xs[i]) / max(h, 1e-9)

    def slope(idx):
        if idx == 0:
            return (ys[1] - ys[0]) / max(xs[1] - xs[0], 1e-9)
        if idx == n - 1:
            return (ys[n - 1] - ys[n - 2]) / max(xs[n - 1] - xs[n - 2], 1e-9)
        d0 = (ys[idx] - ys[idx - 1]) / max(xs[idx] - xs[idx - 1], 1e-9)
        d1 = (ys[idx + 1] - ys[idx]) / max(xs[idx + 1] - xs[idx], 1e-9)
        if d0 * d1 <= 0.0:
            return 0.0
        return 2.0 * d0 * d1 / (d0 + d1)

    m0 = slope(i) * h
    m1 = slope(i + 1) * h
    t2 = t * t
    t3 = t2 * t
    h00 = 2 * t3 - 3 * t2 + 1
    h10 = t3 - 2 * t2 + t
    h01 = -2 * t3 + 3 * t2
    h11 = t3 - t2
    return h00 * ys[i] + h10 * m0 + h01 * ys[i + 1] + h11 * m1


def build_grid_bmesh(grid, closed_u=False, closed_v=False, flange_depth=0.0, flange_dir=None):
    """
    Строит BMesh из 2D-сетки вершин grid[iu][iv] -> Vector(x,y,z).
    Опционально добавляет загнутый внутрь фланец (hem return) по периметру.
    """
    bm = bmesh.new()
    nu = len(grid)
    nv = len(grid[0])
    verts = [[bm.verts.new(Vector(grid[i][j])) for j in range(nv)] for i in range(nu)]

    u_max = nu if closed_u else nu - 1
    v_max = nv if closed_v else nv - 1
    for i in range(u_max):
        i2 = (i + 1) % nu
        for j in range(v_max):
            j2 = (j + 1) % nv
            v00, v10, v11, v01 = verts[i][j], verts[i2][j], verts[i2][j2], verts[i][j2]
            if len({v00, v10, v11, v01}) == 4:
                try:
                    bm.faces.new((v00, v10, v11, v01))
                except ValueError:
                    pass

    if flange_depth > 0.0 and not closed_u and not closed_v:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        boundary_edges = [e for e in bm.edges if e.is_boundary]
        ret = bmesh.ops.extrude_edge_only(bm, edges=boundary_edges)
        ext_verts = [g for g in ret["geom"] if isinstance(g, bmesh.types.BMVert)]
        for v in ext_verts:
            if flange_dir is not None:
                v.co += Vector(flange_dir).normalized() * flange_depth
            else:
                v.co -= v.normal * flange_depth

    return bm


def make_box(name, size=(1, 1, 1), location=(0, 0, 0), rotation=(0, 0, 0),
             bevel=0.0, bevel_segs=2, mat_name="chassis_black", col=None, parent=None):
    """Создаёт аккуратный параллелепипед с фаской."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    if bevel > 0.0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=bevel_segs,
                        affect="EDGES", clamp_overlap=True)
    return create_mesh_object(name, bm, mat_name=mat_name, col=col, parent=parent,
                              smooth=True, edge_split_deg=35.0, location=location, rotation=rotation)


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
    """Создаёт полый цилиндр (гильзу, втулку, трубу, кольцо)."""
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
    """Протягивает трубу/шланг/выхлоп вдоль сглаженной 3D-кривой Катмулла-Рома."""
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


def build_opel_blitz_3d(prefix, radius, depth, axis, face_sign, col, parent,
                        backing=True, loc=(0.0, 0.0, 0.0), mat_ring="chrome", mat_blitz="chrome"):
    """
    Строит точную объёмную 3D-эмблему Opel Blitz (хромированное кольцо + характерная Z-молния,
    выходящая острыми концами за пределы кольца — 1-в-1 с фото 03!).
    axis: 'Y' (решётка, 5-я дверь, руль), 'X' (колёсные колпачки), 'Z' (клапанная крышка).
    face_sign: +1 или -1 — направление лицевой стороны вдоль axis.
    """
    objs = []
    r_in = radius * 0.84
    if axis == "Y":
        back_shift = Vector((0.0, -face_sign * depth * 0.22, 0.0))
    elif axis == "X":
        back_shift = Vector((-face_sign * depth * 0.22, 0.0, 0.0))
    else:
        back_shift = Vector((0.0, 0.0, -face_sign * depth * 0.22))

    if backing:
        objs.append(make_cylinder(f"{prefix}_Backing", radius=r_in * 1.03, depth=depth * 0.72,
                                  segments=32, axis=axis,
                                  location=Vector(loc) + back_shift,
                                  mat_name="gloss_black", col=col, parent=parent))
    objs.append(make_hollow_cylinder(f"{prefix}_Ring", r_outer=radius, r_inner=r_in, depth=depth,
                                     segments=32, axis=axis, location=loc,
                                     mat_name=mat_ring, col=col, parent=parent))

    s = radius
    bm = bmesh.new()
    half_th = depth * 0.44
    off_face = face_sign * depth * 0.26

    def pt_3d(u, v, n_off):
        if axis == "Y":
            ux = -u if face_sign > 0 else u
            return Vector((loc[0] + ux, loc[1] + n_off, loc[2] + v))
        elif axis == "X":
            uy = u if face_sign > 0 else -u
            return Vector((loc[0] + n_off, loc[1] + uy, loc[2] + v))
        else:
            return Vector((loc[0] + u, loc[1] + v, loc[2] + n_off))

    # Аутентичная молния Opel Blitz (фото 03):
    # левый острый луч сверху-слева направо, диагональный уступ в центре, правый острый луч внизу-справа!
    segs = [
        [(-1.18 * s,  0.07 * s), ( 0.16 * s,  0.22 * s), ( 0.06 * s,  0.04 * s), (-0.82 * s,  0.02 * s)],
        [( 1.18 * s, -0.07 * s), (-0.16 * s, -0.22 * s), (-0.06 * s, -0.04 * s), ( 0.82 * s, -0.02 * s)],
        [( 0.16 * s,  0.22 * s), ( 0.01 * s,  0.20 * s), (-0.16 * s, -0.22 * s), (-0.01 * s, -0.20 * s)],
    ]
    for quad2 in segs:
        vf = [bm.verts.new(pt_3d(u, v, off_face + face_sign * half_th)) for (u, v) in quad2]
        vb = [bm.verts.new(pt_3d(u, v, off_face - face_sign * half_th)) for (u, v) in quad2]
        bm.faces.new(vf)
        bm.faces.new(list(reversed(vb)))
        for k in range(4):
            k2 = (k + 1) % 4
            bm.faces.new((vf[k], vf[k2], vb[k2], vb[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    objs.append(create_mesh_object(f"{prefix}_Blitz", bm, mat_name=mat_blitz,
                                   col=col, parent=parent, smooth=False, edge_split_deg=None))
    return objs
