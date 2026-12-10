# -*- coding: utf-8 -*-
"""
Геометрическое ядро и утилиты построения чистой quad-топологии в Blender 5.3.1
для пожарного автомобиля HLF 20/16 (FEUERWEHR 112).
Унаследовано от mb_actros_mp1 с дополнениями для профильных рольставен и лестниц.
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


def make_empty(name, location=(0, 0, 0), rotation=(0, 0, 0), col=None, parent=None, size=0.12):
    """Создаёт пустышку-пивот для рига/открывания дверей, колёс, руля и маяков."""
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


def assign_planar_uv(mesh, axis="Z", flip_x=False, flip_y=False, tile_u=1.0, tile_v=1.0):
    """Назначает чистые планарные UV-координаты [0..tile] для деколей, приборов, номеров и текстур."""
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
            uv_layer.data[li].uv = (u * tile_u, v * tile_v)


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


def add_box_to_bm(bm, size=(1, 1, 1), location=(0, 0, 0), rotation=(0, 0, 0)):
    """Добавляет параллелепипед прямо в существующий BMesh (удобно для лестниц и ламелей)."""
    mat = Matrix.Translation(Vector(location))
    if rotation != (0, 0, 0):
        rot_m = Matrix.Euler(rotation, "XYZ").to_4x4() if hasattr(Matrix, "Euler") else (
            Matrix.Rotation(rotation[2], 4, "Z")
            @ Matrix.Rotation(rotation[1], 4, "Y")
            @ Matrix.Rotation(rotation[0], 4, "X")
        )
        mat = mat @ rot_m
    scale_m = Matrix.Diagonal((size[0], size[1], size[2], 1.0))
    bmesh.ops.create_cube(bm, size=1.0, matrix=mat @ scale_m)


def add_cylinder_to_bm(bm, radius=0.05, depth=0.1, segments=16, axis="Z",
                       location=(0, 0, 0), r_top=None):
    """Добавляет цилиндр прямо в существующий BMesh."""
    rt = radius if r_top is None else r_top
    rot = Matrix.Identity(4)
    if axis == "X":
        rot = Matrix.Rotation(math.pi / 2.0, 4, "Y")
    elif axis == "Y":
        rot = Matrix.Rotation(math.pi / 2.0, 4, "X")
    mat = Matrix.Translation(Vector(location)) @ rot
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=segments,
        radius1=radius, radius2=rt, depth=depth, matrix=mat
    )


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
    """Создаёт полый цилиндр (обод, кольцо, втулку, защитное кольцо гаек)."""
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
    """Протягивает трубу/шланг/поручень вдоль сглаженной 3D-кривой Катмулла-Рома."""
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


def make_3d_text(name, text, size, extrude, location, rotation, mat_name, col, parent, align_x="CENTER"):
    """Создаёт объёмный 3D-шильдик (FONT, затем конвертируется в Mesh в assemble.py)."""
    cd = bpy.data.curves.new(name=f"{name}_Curve", type="FONT")
    cd.body = text
    cd.size = size
    cd.extrude = extrude
    cd.bevel_depth = extrude * 0.16
    cd.align_x = align_x
    cd.align_y = "CENTER"
    for fp in (
        "/usr/share/fonts/truetype/noto/NotoSansDisplay-Black.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ):
        if __import__("os").path.exists(fp):
            cd.font = bpy.data.fonts.load(fp, check_existing=True)
            break
    obj = bpy.data.objects.new(name, cd)
    obj.location = location
    obj.rotation_euler = rotation
    obj.data.materials.append(get_material(mat_name))
    col.objects.link(obj)
    obj.parent = parent
    return obj
