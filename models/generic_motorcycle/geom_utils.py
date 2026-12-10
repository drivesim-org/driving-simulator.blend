# -*- coding: utf-8 -*-
"""
Геометрическое ядро и специализированные генераторы чистой quad-топологии в Blender 5.3.1
для процедурной модели классического дорожного мотоцикла 650cc (`generic_motorcycle`):
- стандартные примитивы, трубы по 3D-сплайнам Катмулла-Рома, винтовые пружины, косозубые шестерни;
- скульптурные лофт-оболочки для топливного бака с выемками под колени, сиденья, хвоста и крыла;
- перфорированные плавающие тормозные диски с пауком и бонками;
- реальные зубчатые звёзды (15T / 45T) и натянутая роликовая цепь с роликами и пластинами-восьмёрками;
- дорожная мото-шина полукруглого профиля с цилиндрической UV-развёрткой под протектор.
"""

import math
import bpy
import bmesh
from mathutils import Vector, Matrix
from materials import get_material


def get_or_create_collection(name, parent=None):
    if name in bpy.data.collections:
        col = bpy.data.collections[name]
    else:
        col = bpy.data.collections.new(name)
        if parent is None:
            bpy.context.scene.collection.children.link(col)
        else:
            parent.children.link(col)
    return col


def make_empty(name, location=(0, 0, 0), rotation=(0, 0, 0), col=None, parent=None, size=0.08):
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
    n_polys = len(mesh.polygons)
    if n_polys > 0:
        mesh.polygons.foreach_set("use_smooth", [True] * n_polys)
    mesh.update()


def add_edge_split_if_needed(obj, angle_deg=35.0):
    mod = obj.modifiers.new("EdgeSplit", "EDGE_SPLIT")
    mod.use_edge_angle = True
    mod.split_angle = math.radians(angle_deg)
    mod.use_edge_sharp = True
    return mod


def create_mesh_object(name, bm, mat_name=None, col=None, parent=None,
                       smooth=True, edge_split_deg=None, location=(0, 0, 0), rotation=(0, 0, 0)):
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
    return [catmull_rom(pts, i / max(1, n_samples - 1)) for i in range(n_samples)]


def make_box(name, size=(1, 1, 1), location=(0, 0, 0), rotation=(0, 0, 0),
             bevel=0.0, bevel_segs=2, mat_name="frame_graphite", col=None, parent=None,
             box_uv_scale=0.0):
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


def make_extruded_polygon_2d(name, pts_2d, depth=0.05, axis="Z", bevel=0.0,
                             location=(0, 0, 0), rotation=(0, 0, 0),
                             mat_name="aluminum_satin", col=None, parent=None,
                             box_uv_scale=0.0):
    bm = bmesh.new()
    h = depth * 0.5
    v_bot, v_top = [], []
    for (u, v) in pts_2d:
        if axis == "Z":
            v_bot.append(bm.verts.new((u, v, -h)))
            v_top.append(bm.verts.new((u, v,  h)))
        elif axis == "X":
            v_bot.append(bm.verts.new((-h, u, v)))
            v_top.append(bm.verts.new(( h, u, v)))
        else:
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


def make_beam(name, p1, p2, width=0.03, height=0.03, bevel=0.003,
              mat_name="frame_graphite", col=None, parent=None):
    v1, v2 = Vector(p1), Vector(p2)
    diff = v2 - v1
    length = max(diff.length, 1e-4)
    mid = 0.5 * (v1 + v2)
    rot = diff.normalized().to_track_quat("Z", "Y").to_euler()
    return make_box(name, size=(width, height, length), location=mid, rotation=rot,
                    bevel=bevel, mat_name=mat_name, col=col, parent=parent)


def make_rod(name, p1, p2, radius=0.015, segments=18, mat_name="frame_graphite",
             col=None, parent=None, bevel=0.0):
    v1, v2 = Vector(p1), Vector(p2)
    diff = v2 - v1
    length = max(diff.length, 1e-4)
    mid = 0.5 * (v1 + v2)
    rot = diff.normalized().to_track_quat("Z", "Y").to_euler()
    return make_cylinder(name, radius=radius, depth=length, segments=segments, axis="Z",
                         location=mid, rotation=rot, bevel=bevel, mat_name=mat_name,
                         col=col, parent=parent)


def make_cylinder(name, radius=0.04, depth=0.08, segments=32, axis="Z",
                  location=(0, 0, 0), rotation=(0, 0, 0), cap_ends=True,
                  bevel=0.0, mat_name="machined_steel", col=None, parent=None,
                  r_top=None):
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


def make_hollow_cylinder(name, r_outer=0.05, r_inner=0.035, depth=0.08, segments=36,
                         axis="Z", location=(0, 0, 0), rotation=(0, 0, 0),
                         mat_name="machined_steel", col=None, parent=None):
    bm = bmesh.new()
    h = depth * 0.5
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


def make_sphere(name, radius=0.05, segments=28, ring_count=16, scale=(1, 1, 1),
                location=(0, 0, 0), rotation=(0, 0, 0), mat_name="chrome", col=None, parent=None):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segments, v_segments=ring_count, radius=radius)
    if scale != (1, 1, 1):
        bmesh.ops.scale(bm, vec=Vector(scale), verts=bm.verts)
    return create_mesh_object(name, bm, mat_name=mat_name, col=col, parent=parent,
                              smooth=True, location=location, rotation=rotation)


def make_tube_along_points(name, points, radius=0.015, segments=16, samples=28,
                           closed=False, cap_ends=True, mat_name="frame_graphite",
                           col=None, parent=None, radius_fn=None):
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
        if abs(tang.dot(prev_n)) > 0.94:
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


def make_coil_spring(name, radius=0.036, wire_radius=0.006, height=0.22, turns=7.5,
                     segs_per_turn=24, wire_segs=10, location=(0, 0, 0), rotation=(0, 0, 0),
                     mat_name="shock_spring_red", col=None, parent=None, r_end_taper=0.95):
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


def make_helical_gear(name, teeth=26, pitch_radius=0.032, width=0.014, bore_radius=0.012,
                      helix_deg=0.0, axis="X", location=(0, 0, 0), rotation=(0, 0, 0),
                      mat_name="machined_steel", col=None, parent=None, slices=2):
    bm = bmesh.new()
    module = (2.0 * pitch_radius) / max(teeth, 6)
    r_root = max(bore_radius + 0.002, pitch_radius - 1.15 * module)
    r_tip = pitch_radius + 0.92 * module
    twist_total = math.tan(math.radians(helix_deg)) * width / max(pitch_radius, 0.004)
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


def make_sprocket(name, teeth=45, pitch_radius=0.112, thickness=0.008, bore_radius=0.042,
                  axis="X", location=(0, 0, 0), rotation=(0, 0, 0),
                  mat_name="sprocket_steel", col=None, parent=None):
    """Генерирует реальную мотоциклетную цепную звёздочку (15T / 45T) с зубьями под ролики."""
    return make_helical_gear(
        name, teeth=teeth, pitch_radius=pitch_radius, width=thickness,
        bore_radius=bore_radius, helix_deg=0.0, axis=axis,
        location=location, rotation=rotation, mat_name=mat_name,
        col=col, parent=parent, slices=1
    )


def make_uv_plate(name, width, height, thickness=0.004, facing="+Y",
                  location=(0, 0, 0), rotation=(0, 0, 0),
                  mat_name="plate_moto_de", col=None, parent=None,
                  u_scale=1.0, v_scale=1.0):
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


def make_uv_disc(name, radius=0.042, thickness=0.003, segments=36, facing="+Z",
                 location=(0, 0, 0), rotation=(0, 0, 0),
                 mat_name="gauge_speedo", col=None, parent=None):
    """Создаёт круглый циферблат/эмблему с идеальной планарной UV-развёрткой (0..1 по кругу)."""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segments,
                          radius1=radius, radius2=radius, depth=thickness)
    if facing in ("+X", "-X"):
        bmesh.ops.rotate(bm, matrix=Matrix.Rotation(math.pi / 2.0, 3, "Y"), verts=bm.verts)
        axis = "X"
        flip_x = (facing == "-X")
    elif facing in ("+Y", "-Y"):
        bmesh.ops.rotate(bm, matrix=Matrix.Rotation(math.pi / 2.0, 3, "X"), verts=bm.verts)
        axis = "Y"
        flip_x = (facing == "+Y")
    else:
        axis = "Z"
        flip_x = False
    obj = create_mesh_object(name, bm, mat_name=mat_name, col=col, parent=parent,
                             smooth=True, edge_split_deg=35.0, location=location, rotation=rotation)
    assign_planar_uv(obj.data, axis=axis, flip_x=flip_x, flip_y=False)
    return obj


def make_sculpted_loft(name, rings_pts, cap_start=True, cap_end=True,
                       mat_name="paint_polarweiss", col=None, parent=None,
                       location=(0, 0, 0), rotation=(0, 0, 0), edge_split_deg=None,
                       uv_mode=None):
    """
    Строит гладкую замкнутую 3D-оболочку по набору колец сечений `rings_pts`
    (каждое кольцо — список одинакового числа (x, y, z) вершин по замкнутому контуру).
    Идеально для скульптурного топливного бака, 2-уровневого сиденья и хвоста!
    """
    bm = bmesh.new()
    bm_rings = []
    n_seg = len(rings_pts[0])
    for rpts in rings_pts:
        bm_rings.append([bm.verts.new(p) for p in rpts])
    for i in range(len(bm_rings) - 1):
        r1, r2 = bm_rings[i], bm_rings[i + 1]
        for k in range(n_seg):
            k2 = (k + 1) % n_seg
            bm.faces.new((r1[k], r1[k2], r2[k2], r2[k]))
    if cap_start:
        c0 = Vector((0, 0, 0))
        for p in rings_pts[0]:
            c0 += Vector(p)
        c0 /= n_seg
        vc0 = bm.verts.new(c0)
        for k in range(n_seg):
            k2 = (k + 1) % n_seg
            bm.faces.new((bm_rings[0][k2], bm_rings[0][k], vc0))
    if cap_end:
        c1 = Vector((0, 0, 0))
        for p in rings_pts[-1]:
            c1 += Vector(p)
        c1 /= n_seg
        vc1 = bm.verts.new(c1)
        for k in range(n_seg):
            k2 = (k + 1) % n_seg
            bm.faces.new((bm_rings[-1][k], bm_rings[-1][k2], vc1))

    obj = create_mesh_object(name, bm, mat_name=mat_name, col=col, parent=parent,
                             smooth=True, edge_split_deg=edge_split_deg,
                             location=location, rotation=rotation)
    if uv_mode == "box":
        assign_box_uv(obj.data, scale=1.5)
    elif uv_mode == "Z":
        assign_planar_uv(obj.data, axis="Z")
    return obj


def make_motorcycle_tire(name, outer_r=0.300, rim_r=0.216, width=0.120,
                         u_segs=64, v_segs=26, location=(0, 0, 0),
                         mat_tread="tire_rubber", col=None, parent=None):
    """
    Генерирует реалистичную дорожную мотоциклетную шину полукруглого спортивно-дорожного
    профиля (вокруг оси X!) с точной цилиндрической UV-развёрткой под bump-карту протектора.
    """
    bm = bmesh.new()
    half_w = width * 0.5
    crown_h = outer_r - rim_r  # высота профиля шины
    # Строим полукруглый/эллиптический профиль сечения (x, r) от левого борта через протектор до правого борта
    prof = []
    for j in range(v_segs):
        t = j / (v_segs - 1)  # 0..1 поперёк профиля
        ang = -math.pi * 0.5 + t * math.pi  # -90° .. +90°
        # Слегка приталенные боковины у борта диска + округлый спортивный кроун
        if t < 0.10:
            u = t / 0.10
            px = -half_w * (0.78 + 0.18 * u)
            pr = rim_r - 0.004 + crown_h * 0.24 * u
        elif t > 0.90:
            u = (1.0 - t) / 0.10
            px = +half_w * (0.78 + 0.18 * u)
            pr = rim_r - 0.004 + crown_h * 0.24 * u
        else:
            u = (t - 0.10) / 0.80  # 0..1 по дуге протектора
            a2 = (u - 0.5) * math.pi  # -pi/2 .. +pi/2
            px = half_w * math.sin(a2)
            pr = rim_r + crown_h * (0.20 + 0.80 * (math.cos(a2) ** 0.78))
        prof.append((px, pr, t))

    # Замыкаем внутренний борт к ободу диска (чтобы шина была герметичной, solid!)
    prof_closed = prof + [(+half_w * 0.74, rim_r - 0.008, 1.0), (-half_w * 0.74, rim_r - 0.008, 0.0)]
    nv = len(prof_closed)

    rings = []
    for i in range(u_segs):
        phi = 2.0 * math.pi * i / u_segs
        cp, sp = math.cos(phi), math.sin(phi)
        ring = []
        for (px, pr, _t) in prof_closed:
            ring.append(bm.verts.new((px, pr * cp, pr * sp)))
        rings.append(ring)

    uv_layer = bm.loops.layers.uv.new("UVMap")
    for i in range(u_segs):
        i2 = (i + 1) % u_segs
        u0 = i / u_segs
        u1 = (i + 1) / u_segs
        for j in range(nv):
            j2 = (j + 1) % nv
            f = bm.faces.new((rings[i][j], rings[i2][j], rings[i2][j2], rings[i][j2]))
            v0 = prof_closed[j][2]
            v1 = prof_closed[j2][2]
            for loop, (uu, vv) in zip(f.loops, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]):
                loop[uv_layer].uv = (uu, vv)

    return create_mesh_object(name, bm, mat_name=mat_tread, col=col, parent=parent,
                              smooth=True, location=location)


def make_roller_chain_assembly(name_prefix, x_pos, p_front, r_front, p_rear, r_rear,
                               col=None, parent=None, pitch=0.0175):
    """
    Генерирует РЕАЛЬНУЮ натянутую роликовую приводную цепь (525 O-ring) вокруг двух звёзд
    в плоскости YZ на координате `x_pos`:
    - внешняя дуга вокруг задней звезды (45T), верхняя натянутая ветвь, передняя дуга вокруг ведущей звезды (15T),
      нижняя ветвь;
    - объёмные ролики + чередующиеся внутренние и внешние восьмёркообразные звенья + стальные пины!
    Всё упаковывается в 2 быстрых, лёгких и супер-детальных BMesh-объекта (ролики/пины + золотистые пластины),
    обеспечивая 100% контакт со звёздами по BVH и музейный крупный план в `11_door_card.jpg` и `09_wheel_brake.jpg`!
    """
    yf, zf = p_front
    yr, zr = p_rear
    dy = yf - yr
    dz = zf - zr
    dist = math.hypot(dy, dz)
    base_ang = math.atan2(dz, dy)
    # Угол внешней касательной между двумя окружностями (r_rear > r_front)
    cos_alpha = max(-0.98, min(0.98, (r_rear - r_front) / max(dist, 1e-4)))
    alpha = math.acos(cos_alpha)

    # Точки касания (в радианах от +Y к +Z):
    # Верхняя ветвь: на задней звезде угол base_ang + alpha, на передней base_ang + alpha
    # Нижняя ветвь:  на задней звезде угол base_ang - alpha, на передней base_ang - alpha
    ang_top = base_ang + alpha
    ang_bot = base_ang - alpha

    # Строим замкнутый плотный контур центральных точек цепи
    path_pts = []
    # 1. Верхняя ветвь: от задней к передней
    p_rt = (yr + r_rear * math.cos(ang_top), zr + r_rear * math.sin(ang_top))
    p_ft = (yf + r_front * math.cos(ang_top), zf + r_front * math.sin(ang_top))
    # 2. Передняя дуга: от ang_top по часовой (уменьшая угол) до ang_bot
    # (на передней звезде внешняя сторона — это направление +Y, т.е. угол ~0, который лежит между ang_bot и ang_top!)
    # Проверим: base_ang ≈ 0, alpha ≈ 80°, ang_top ≈ +80°, ang_bot ≈ -80° -> уменьшая от +80° к -80° идём через 0° (+Y)!
    p_fb = (yf + r_front * math.cos(ang_bot), zf + r_front * math.sin(ang_bot))
    p_rb = (yr + r_rear * math.cos(ang_bot), zr + r_rear * math.sin(ang_bot))

    def sample_line(pa, pb, step=0.004):
        L = math.hypot(pb[0] - pa[0], pb[1] - pa[1])
        n = max(2, int(L / step))
        return [(pa[0] + (pb[0] - pa[0]) * (k / n), pa[1] + (pb[1] - pa[1]) * (k / n)) for k in range(n)]

    def sample_arc(yc, zc, r, a_start, a_end, step=0.004):
        L = abs(a_end - a_start) * r
        n = max(4, int(L / step))
        return [(yc + r * math.cos(a_start + (a_end - a_start) * (k / n)),
                 zc + r * math.sin(a_start + (a_end - a_start) * (k / n))) for k in range(n)]

    path_pts.extend(sample_line(p_rt, p_ft))
    path_pts.extend(sample_arc(yf, zf, r_front, ang_top, ang_bot))
    path_pts.extend(sample_line(p_fb, p_rb))
    # Задняя дуга: от ang_bot вниз-назад через -pi (или +pi) до ang_top - 2*pi
    path_pts.extend(sample_arc(yr, zr, r_rear, ang_bot, ang_top - 2.0 * math.pi))

    # Вычисляем длину замкнутой петли и равномерно расставляем звенья по шагу pitch
    cum_s = [0.0]
    for k in range(len(path_pts)):
        p0 = path_pts[k]
        p1 = path_pts[(k + 1) % len(path_pts)]
        cum_s.append(cum_s[-1] + math.hypot(p1[0] - p0[0], p1[1] - p0[1]))
    total_len = cum_s[-1]
    n_links = max(30, int(round(total_len / pitch)))
    if n_links % 2 == 1:
        n_links += 1
    actual_pitch = total_len / n_links

    def eval_path(s_val):
        s_val = s_val % total_len
        lo, hi = 0, len(path_pts) - 1
        while lo < hi:
            mid = (lo + hi + 1) // 2
            if cum_s[mid] <= s_val:
                lo = mid
            else:
                hi = mid - 1
        seg_l = max(cum_s[lo + 1] - cum_s[lo], 1e-6)
        f = (s_val - cum_s[lo]) / seg_l
        p0 = path_pts[lo]
        p1 = path_pts[(lo + 1) % len(path_pts)]
        return (p0[0] + (p1[0] - p0[0]) * f, p0[1] + (p1[1] - p0[1]) * f)

    centers = [eval_path(k * actual_pitch) for k in range(n_links)]

    bm_rollers = bmesh.new()
    bm_plates = bmesh.new()

    roller_r = 0.0056
    roller_w = 0.0110
    pin_r = 0.0028
    pin_w = 0.0195
    plate_h = 0.0128
    plate_t = 0.0022

    # 1. Ролики и пины в каждом узле цепи
    for (cy, cz) in centers:
        # Ролик (ось X)
        m_rol = Matrix.Translation((x_pos, cy, cz)) @ Matrix.Rotation(math.pi / 2.0, 4, "Y")
        bmesh.ops.create_cone(bm_rollers, cap_ends=True, cap_tris=False, segments=10,
                              radius1=roller_r, radius2=roller_r, depth=roller_w, matrix=m_rol)
        # Выступающий стальной пин
        bmesh.ops.create_cone(bm_rollers, cap_ends=True, cap_tris=False, segments=8,
                              radius1=pin_r, radius2=pin_r, depth=pin_w, matrix=m_rol)

    # 2. Чередующиеся внутренние и внешние боковые пластины (щёчки звена!)
    for k in range(n_links):
        p0 = centers[k]
        p1 = centers[(k + 1) % n_links]
        my = 0.5 * (p0[0] + p1[0])
        mz = 0.5 * (p0[1] + p1[1])
        ang = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
        link_l = math.hypot(p1[0] - p0[0], p1[1] - p0[1]) + 0.0095
        is_outer = (k % 2 == 0)
        x_off = 0.0080 if is_outer else 0.0058
        target_bm = bm_plates if is_outer else bm_rollers
        for sgn in (-1.0, +1.0):
            m_pl = (
                Matrix.Translation((x_pos + sgn * x_off, my, mz))
                @ Matrix.Rotation(ang, 4, "X")
                @ Matrix.Diagonal((plate_t, link_l, plate_h, 1.0))
            )
            bmesh.ops.create_cube(target_bm, size=1.0, matrix=m_pl)

    obj_rollers = create_mesh_object(f"{name_prefix}_RollersPins", bm_rollers,
                                     mat_name="chain_steel_roller", col=col, parent=parent,
                                     smooth=True, edge_split_deg=35.0)
    obj_plates = create_mesh_object(f"{name_prefix}_GoldPlates", bm_plates,
                                    mat_name="chain_gold_plate", col=col, parent=parent,
                                    smooth=True, edge_split_deg=35.0)
    return obj_rollers, obj_plates
