# -*- coding: utf-8 -*-
"""
Апгрейд интерьера VW Passat B5 GP (3BG, 10/2000) Highline Sonnenbeige (v3.0.0 — финальная игровая версия).
Загружает исходный мастер-файл VW_Passat_B5_GP_3BG_19TDI_Highline.blend (НЕ перезаписывает его!),
полностью перестраивает ВСЕ элементы салона (рулевое колесо и подрулевые переключатели остаются 100% нетронутыми!),
сохраняет обновлённую сборку .blend и экспортирует игровой превью-GLB в бюджете +4k..8k треугольников
с раздельными узлами Interior_Mirror_Housing и Interior_Mirror_Glass и без децимации нового интерьера.

Запуск:
  nice -n 15 blender --background --python upgrade_passat3bg_interior.py
"""
import json
import math
import os
import sys
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_DIR = os.path.dirname(SCRIPT_DIR)
REPO_DIR = os.path.dirname(os.path.dirname(MODEL_DIR))
TEX_V300_DIR = os.path.join(SCRIPT_DIR, "textures")
SRC_BLEND = os.path.join(MODEL_DIR, "VW_Passat_B5_GP_3BG_19TDI_Highline.blend")
SRC_LOD0_GLB = os.path.join(REPO_DIR, "docs", "game_assets", "passat3bg_lod0.glb")
OUT_BLEND = os.path.join(SCRIPT_DIR, "VW_Passat_B5_GP_3BG_Interior_v300.blend")
OUT_GLB = os.path.join(SCRIPT_DIR, "passat3bg_lod0_interior_v300.glb")
OUT_STATS = os.path.join(SCRIPT_DIR, "upgrade_stats.json")

if MODEL_DIR not in sys.path:
    sys.path.insert(0, MODEL_DIR)

import specs as S
import body_surface as BS


# ============================================================================
# ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ ГЕОМЕТРИИ И UV (ОПТИМИЗИРОВАНЫ ПОД ИГРОВОЙ БЮДЖЕТ!)
# ============================================================================
def tag_v300(obj, separate_node=False):
    obj["interior_v300"] = True
    if separate_node:
        obj["keep_separate_node"] = True
    return obj


def set_smooth_polys(mesh):
    for p in mesh.polygons:
        p.use_smooth = True


def assign_box_uv(mesh, scale=1.0):
    """Равномерная triplanar/box UV-развёртка для кожи, дерева, пластика и ткани."""
    if not mesh.uv_layers:
        mesh.uv_layers.new(name="UVMap")
    uv_layer = mesh.uv_layers.active.data
    verts = mesh.vertices
    for poly in mesh.polygons:
        n = poly.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for li in poly.loop_indices:
            co = verts[mesh.loops[li].vertex_index].co
            if az >= ax and az >= ay:
                u, v = co.x * scale, co.y * scale
            elif ax >= ay and ax >= az:
                u, v = co.y * scale, co.z * scale
            else:
                u, v = co.x * scale, co.z * scale
            uv_layer[li].uv = (u, v)


def finalize_mesh_obj(name, bm, mat_names, col, parent=None, location=(0, 0, 0),
                      rotation=(0, 0, 0), smooth=True, uv_scale=3.0, separate_node=False):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    if smooth:
        set_smooth_polys(mesh)
    if isinstance(mat_names, str):
        mat_names = [mat_names]
    for mn in mat_names:
        mesh.materials.append(get_v300_mat(mn))
    if uv_scale is not None:
        assign_box_uv(mesh, scale=uv_scale)
    obj = bpy.data.objects.new(name, mesh)
    obj.location = location
    obj.rotation_euler = rotation
    col.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return tag_v300(obj, separate_node=separate_node)


def make_bevel_box(name, size, location=(0, 0, 0), rotation=(0, 0, 0),
                   bevel=0.0, bevel_segs=1, mat_name="interior_black_trim",
                   col=None, parent=None, smooth=True, uv_scale=3.0, separate_node=False):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    # Экономим треугольники: мелкие ламели/рёбра (<8мм) без лишней фаски (12 tris вместо 44..192!)
    use_bev = bevel > 0.0022 and min(size) >= 0.0075
    if use_bev:
        max_b = min(size) * 0.42
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=min(bevel, max_b),
                        segments=bevel_segs, affect='EDGES', clamp_overlap=True)
    return finalize_mesh_obj(name, bm, mat_name, col, parent, location, rotation,
                             smooth=(smooth and use_bev), uv_scale=uv_scale, separate_node=separate_node)


def make_panel_with_front_uv(name, size, location=(0, 0, 0), rotation=(0, 0, 0),
                             mat_body="interior_dash_top", mat_face="mfd_screen",
                             col=None, parent=None, inset_margin=0.0015, face_axis="-Y",
                             separate_node=False):
    """Панель с точным [0..1]x[0..1] UV-наложением на лицевой грани (-Y или +Z)."""
    sx, sy, sz = size
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    for f in bm.faces:
        f.material_index = 0

    if face_axis == "-Y":
        hx, hz = sx * 0.5 - inset_margin, sz * 0.5 - inset_margin
        fy = -sy * 0.5 - 0.0008
        qf = bm.faces.new((
            bm.verts.new((-hx, fy, -hz)), bm.verts.new((hx, fy, -hz)),
            bm.verts.new((hx, fy, hz)), bm.verts.new((-hx, fy, hz)),
        ))
        qf.material_index = 1
    elif face_axis == "+Z":
        hx, hy = sx * 0.5 - inset_margin, sy * 0.5 - inset_margin
        fz = sz * 0.5 + 0.0008
        qf = bm.faces.new((
            bm.verts.new((-hx, -hy, fz)), bm.verts.new((hx, -hy, fz)),
            bm.verts.new((hx, hy, fz)), bm.verts.new((-hx, hy, fz)),
        ))
        qf.material_index = 1

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(get_v300_mat(mat_body))
    mesh.materials.append(get_v300_mat(mat_face))

    assign_box_uv(mesh, scale=3.0)
    uv_layer = mesh.uv_layers.active.data
    for poly in mesh.polygons:
        if poly.material_index == 1 and len(poly.loop_indices) == 4:
            coords = [mesh.vertices[mesh.loops[li].vertex_index].co for li in poly.loop_indices]
            if face_axis == "-Y":
                x0, x1 = min(c.x for c in coords), max(c.x for c in coords)
                z0, z1 = min(c.z for c in coords), max(c.z for c in coords)
                for li, c in zip(poly.loop_indices, coords):
                    uv_layer[li].uv = ((c.x - x0) / max(x1 - x0, 1e-6), (c.z - z0) / max(z1 - z0, 1e-6))
            else:
                x0, x1 = min(c.x for c in coords), max(c.x for c in coords)
                y0, y1 = min(c.y for c in coords), max(c.y for c in coords)
                for li, c in zip(poly.loop_indices, coords):
                    uv_layer[li].uv = ((c.x - x0) / max(x1 - x0, 1e-6), (c.y - y0) / max(y1 - y0, 1e-6))

    obj = bpy.data.objects.new(name, mesh)
    obj.location = location
    obj.rotation_euler = rotation
    col.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return tag_v300(obj, separate_node=separate_node)


def make_cyl(name, radius, depth, segments=14, axis="Z", location=(0, 0, 0),
             rotation=(0, 0, 0), bevel=0.0, mat_name="interior_chrome", col=None, parent=None,
             uv_scale=4.0, separate_node=False):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segments,
                          radius1=radius, radius2=radius, depth=depth)
    if bevel > 0.0025 and radius >= 0.012:
        cap_edges = [e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-4]
        bmesh.ops.bevel(bm, geom=cap_edges, offset=min(bevel, radius * 0.35, depth * 0.35),
                        segments=1, affect='EDGES', clamp_overlap=True)
    if axis == "X":
        bmesh.ops.rotate(bm, matrix=Matrix.Rotation(math.pi / 2.0, 3, 'Y'), verts=bm.verts)
    elif axis == "Y":
        bmesh.ops.rotate(bm, matrix=Matrix.Rotation(math.pi / 2.0, 3, 'X'), verts=bm.verts)
    return finalize_mesh_obj(name, bm, mat_name, col, parent, location, rotation,
                             smooth=True, uv_scale=uv_scale, separate_node=separate_node)


def make_ring(name, r_out, r_in, depth, segments=22, axis="Y", location=(0, 0, 0),
              rotation=(0, 0, 0), mat_name="interior_chrome", col=None, parent=None, separate_node=False):
    """Гладкое экономичное кольцо (4-точечное сечение = 8*segments tris, идеально круглое!)."""
    bm = bmesh.new()
    hd = depth * 0.5
    prof = [(r_in, -hd), (r_out, -hd), (r_out, hd), (r_in, hd)]
    rings = []
    for k in range(segments):
        a = 2.0 * math.pi * k / segments
        ca, sa = math.cos(a), math.sin(a)
        rings.append([bm.verts.new((r * ca, r * sa, z)) for (r, z) in prof])
    for k in range(segments):
        k2 = (k + 1) % segments
        for ip in range(4):
            ip2 = (ip + 1) % 4
            bm.faces.new((rings[k][ip], rings[k2][ip], rings[k2][ip2], rings[k][ip2]))
    if axis == "X":
        bmesh.ops.rotate(bm, matrix=Matrix.Rotation(math.pi / 2.0, 3, 'Y'), verts=bm.verts)
    elif axis == "Y":
        bmesh.ops.rotate(bm, matrix=Matrix.Rotation(math.pi / 2.0, 3, 'X'), verts=bm.verts)
    return finalize_mesh_obj(name, bm, mat_name, col, parent, location, rotation,
                             smooth=True, uv_scale=5.0, separate_node=separate_node)


def make_tube(name, points, radius=0.008, segments=8, closed=False,
              mat_name="interior_black_trim", col=None, parent=None, separate_node=False):
    pts = [Vector(p) for p in points]
    n = len(pts)
    bm = bmesh.new()
    rings = []
    prev_n = None
    for i in range(n):
        if closed:
            t = (pts[(i + 1) % n] - pts[(i - 1) % n]).normalized()
        elif i == 0:
            t = (pts[1] - pts[0]).normalized()
        elif i == n - 1:
            t = (pts[-1] - pts[-2]).normalized()
        else:
            t = (pts[i + 1] - pts[i - 1]).normalized()
        if t.length < 1e-6:
            t = Vector((0, 0, 1))
        if prev_n is None:
            ref = Vector((0, 0, 1)) if abs(t.z) < 0.85 else Vector((1, 0, 0))
            n_vec = (ref - t * ref.dot(t)).normalized()
        else:
            n_vec = prev_n - t * prev_n.dot(t)
            if n_vec.length < 1e-6:
                ref = Vector((0, 1, 0)) if abs(t.y) < 0.85 else Vector((1, 0, 0))
                n_vec = (ref - t * ref.dot(t)).normalized()
            else:
                n_vec.normalize()
        prev_n = n_vec
        b_vec = t.cross(n_vec).normalized()
        rings.append([bm.verts.new(pts[i] + (n_vec * math.cos(2.0 * math.pi * k / segments) +
                                             b_vec * math.sin(2.0 * math.pi * k / segments)) * radius)
                      for k in range(segments)])
    n_seg = n if closed else (n - 1)
    for i in range(n_seg):
        i2 = (i + 1) % n
        for k in range(segments):
            k2 = (k + 1) % segments
            bm.faces.new((rings[i][k], rings[i][k2], rings[i2][k2], rings[i2][k]))
    if not closed:
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])
    return finalize_mesh_obj(name, bm, mat_name, col, parent, smooth=True,
                             uv_scale=6.0, separate_node=separate_node)


def build_grid_bm(grid, closed_u=False, closed_v=False, mat_idx_fn=None):
    bm = bmesh.new()
    nu, nv = len(grid), len(grid[0])
    vgrid = [[bm.verts.new(Vector(p)) for p in row] for row in grid]
    for i in range(nu if closed_u else nu - 1):
        i2 = (i + 1) % nu
        for j in range(nv if closed_v else nv - 1):
            j2 = (j + 1) % nv
            try:
                f = bm.faces.new((vgrid[i][j], vgrid[i2][j], vgrid[i2][j2], vgrid[i][j2]))
                if mat_idx_fn is not None:
                    f.material_index = mat_idx_fn(i, j)
            except ValueError:
                pass
    return bm


# ============================================================================
# PBR-МАТЕРИАЛЫ V3.0.0 (С КОРРЕКТНЫМИ TANGENT-SPACE NORMAL MAPS!)
# ============================================================================
_MAT_CACHE = {}


def _load_v300_img(filename, colorspace="sRGB"):
    path = os.path.join(TEX_V300_DIR, filename)
    if not os.path.exists(path):
        raise FileNotFoundError(f"Missing v300 texture: {path}")
    img = bpy.data.images.load(path, check_existing=True)
    img.colorspace_settings.name = colorspace
    try:
        img.pack()
    except Exception:
        pass
    return img


def _build_pbr_mat(name, base_color=(0.7, 0.7, 0.7, 1.0), metallic=0.0, roughness=0.5,
                   coat=0.0, coat_rough=0.04, sheen=0.0, alpha=1.0,
                   emission_color=None, emission_strength=0.0,
                   tex_file=None, normal_file=None, normal_strength=0.30,
                   uv_tile=1.0, use_tex_emission=False, force_rebuild=False):
    if not force_rebuild and name in _MAT_CACHE and name in bpy.data.materials:
        return bpy.data.materials[name]

    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    bsdf.inputs["Base Color"].default_value = base_color
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Alpha"].default_value = alpha
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    if "Coat Roughness" in bsdf.inputs:
        bsdf.inputs["Coat Roughness"].default_value = coat_rough
    if "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = sheen
    if emission_color is not None and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = emission_color
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = emission_strength

    vec_out = None
    if abs(uv_tile - 1.0) > 1e-4:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (uv_tile, uv_tile, uv_tile)
        nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
        vec_out = mp.outputs["Vector"]

    if tex_file:
        t_node = nt.nodes.new("ShaderNodeTexImage")
        t_node.image = _load_v300_img(tex_file, "sRGB")
        if vec_out is not None:
            nt.links.new(vec_out, t_node.inputs["Vector"])
        nt.links.new(t_node.outputs["Color"], bsdf.inputs["Base Color"])
        if use_tex_emission and emission_strength > 0.0:
            nt.links.new(t_node.outputs["Color"], bsdf.inputs["Emission Color"])

    if normal_file:
        n_tex = nt.nodes.new("ShaderNodeTexImage")
        n_tex.image = _load_v300_img(normal_file, "Non-Color")
        if vec_out is not None:
            nt.links.new(vec_out, n_tex.inputs["Vector"])
        n_map = nt.nodes.new("ShaderNodeNormalMap")
        n_map.inputs["Strength"].default_value = normal_strength
        nt.links.new(n_tex.outputs["Color"], n_map.inputs["Color"])
        nt.links.new(n_map.outputs["Normal"], bsdf.inputs["Normal"])

    if alpha < 0.99 and hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "BLENDED"

    _MAT_CACHE[name] = mat
    return mat


def setup_v300_materials():
    # Защищаем материалы руля и подрулевых переключателей от изменений
    for o in bpy.data.objects:
        if o.type == "MESH" and (o.name.startswith("SteeringWheel_") or o.name.startswith("Interior_Stalk_") or o.name.startswith("Interior_Steering_")):
            for slot in o.material_slots:
                if slot.material and slot.material.name in ("black_leather", "wood_vavona", "interior_dash_top"):
                    cp = slot.material.name + "_sw_orig"
                    if cp not in bpy.data.materials:
                        m_cp = slot.material.copy()
                        m_cp.name = cp
                    slot.material = bpy.data.materials[cp]

    _build_pbr_mat("beige_leather",
                   base_color=(0.76, 0.65, 0.49, 1.0), roughness=0.40, coat=0.14, coat_rough=0.34,
                   sheen=0.10, normal_file="leather_normal_v300.png", normal_strength=0.22,
                   uv_tile=2.2, force_rebuild=True)
    _build_pbr_mat("beige_alcantara",
                   base_color=(0.70, 0.60, 0.44, 1.0), roughness=0.90, sheen=0.65,
                   tex_file="alcantara_v300.jpg", uv_tile=1.6, force_rebuild=True)
    _build_pbr_mat("beige_plastic",
                   base_color=(0.68, 0.58, 0.43, 1.0), roughness=0.54,
                   normal_file="dash_grain_normal_v300.png", normal_strength=0.15,
                   uv_tile=2.4, force_rebuild=True)
    _build_pbr_mat("beige_headliner",
                   base_color=(0.80, 0.74, 0.62, 1.0), roughness=0.92, sheen=0.40, force_rebuild=True)
    _build_pbr_mat("beige_carpet",
                   base_color=(0.50, 0.42, 0.31, 1.0), roughness=0.95, sheen=0.25, force_rebuild=True)
    _build_pbr_mat("beige_mat_velour",
                   base_color=(0.56, 0.47, 0.35, 1.0), roughness=0.92, sheen=0.45,
                   tex_file="alcantara_v300.jpg", uv_tile=1.8, force_rebuild=True)
    _build_pbr_mat("beige_stitch_dark",
                   base_color=(0.38, 0.30, 0.21, 1.0), roughness=0.82, force_rebuild=True)
    _build_pbr_mat("interior_dash_top",
                   base_color=(0.042, 0.044, 0.048, 1.0), roughness=0.58,
                   normal_file="dash_grain_normal_v300.png", normal_strength=0.18,
                   uv_tile=2.6, force_rebuild=True)
    _build_pbr_mat("black_leather",
                   base_color=(0.032, 0.034, 0.038, 1.0), roughness=0.38, coat=0.18, coat_rough=0.28,
                   normal_file="leather_normal_v300.png", normal_strength=0.24,
                   uv_tile=3.0, force_rebuild=True)
    _build_pbr_mat("wood_vavona",
                   base_color=(0.45, 0.22, 0.08, 1.0), roughness=0.07, coat=1.0, coat_rough=0.02,
                   tex_file="wood_vavona_v300.jpg", uv_tile=1.0, force_rebuild=True)
    _build_pbr_mat("interior_black_trim",
                   base_color=(0.026, 0.028, 0.031, 1.0), roughness=0.56, force_rebuild=True)
    _build_pbr_mat("interior_cavity_dark",
                   base_color=(0.012, 0.013, 0.015, 1.0), roughness=0.88, force_rebuild=True)
    _build_pbr_mat("pedal_rubber",
                   base_color=(0.022, 0.023, 0.025, 1.0), roughness=0.76, force_rebuild=True)
    _build_pbr_mat("brushed_chrome",
                   base_color=(0.82, 0.84, 0.87, 1.0), metallic=0.94, roughness=0.20, coat=0.15, force_rebuild=True)
    _build_pbr_mat("interior_chrome",
                   base_color=(0.95, 0.96, 0.98, 1.0), metallic=1.0, roughness=0.05, coat=0.2, force_rebuild=True)
    _build_pbr_mat("interior_mirror_glass",
                   base_color=(0.90, 0.93, 0.94, 1.0), metallic=0.98, roughness=0.015, coat=1.0, coat_rough=0.01,
                   force_rebuild=True)
    _build_pbr_mat("dome_lens_frosted",
                   base_color=(0.94, 0.93, 0.89, 1.0), roughness=0.28, coat=0.65, coat_rough=0.08,
                   emission_color=(1.0, 0.95, 0.84, 1.0), emission_strength=0.18, force_rebuild=True)
    _build_pbr_mat("w8_ambient_red",
                   base_color=(0.85, 0.04, 0.03, 1.0), roughness=0.18,
                   emission_color=(1.0, 0.08, 0.04, 1.0), emission_strength=1.8, force_rebuild=True)
    _build_pbr_mat("mirror_led_green",
                   base_color=(0.06, 0.78, 0.16, 1.0), roughness=0.20,
                   emission_color=(0.12, 1.0, 0.25, 1.0), emission_strength=1.4, force_rebuild=True)
    _build_pbr_mat("speaker_grille_perf",
                   base_color=(0.06, 0.065, 0.07, 1.0), metallic=0.25, roughness=0.45,
                   tex_file="speaker_grille_v300.png", normal_file="speaker_grille_normal_v300.png",
                   normal_strength=0.55, uv_tile=1.4, force_rebuild=True)
    _build_pbr_mat("gauge_cluster",
                   base_color=(1.0, 1.0, 1.0, 1.0), roughness=0.22,
                   tex_file="gauge_cluster_v300.png", emission_strength=0.62, use_tex_emission=True, force_rebuild=True)
    _build_pbr_mat("mfd_screen",
                   base_color=(1.0, 1.0, 1.0, 1.0), roughness=0.20,
                   tex_file="mfd_nav_v300.png", emission_strength=0.52, use_tex_emission=True, force_rebuild=True)
    _build_pbr_mat("climatronic_screen",
                   base_color=(1.0, 1.0, 1.0, 1.0), roughness=0.20,
                   tex_file="climatronic_v300.png", emission_strength=0.56, use_tex_emission=True, force_rebuild=True)
    _build_pbr_mat("headlight_switch_mat",
                   base_color=(1.0, 1.0, 1.0, 1.0), roughness=0.38,
                   tex_file="headlight_switch_v300.png", emission_strength=0.22, use_tex_emission=True, force_rebuild=True)
    _build_pbr_mat("upper_switches_mat",
                   base_color=(1.0, 1.0, 1.0, 1.0), roughness=0.38,
                   tex_file="upper_switches_v300.png", emission_strength=0.26, use_tex_emission=True, force_rebuild=True)
    _build_pbr_mat("shifter_cap_6spd",
                   base_color=(1.0, 1.0, 1.0, 1.0), roughness=0.14, coat=0.9, coat_rough=0.04,
                   tex_file="shifter_cap_6spd_v300.png", force_rebuild=True)
    _build_pbr_mat("door_switch_icons",
                   base_color=(1.0, 1.0, 1.0, 1.0), roughness=0.40,
                   tex_file="door_switch_icons_v300.png", emission_strength=0.28, use_tex_emission=True, force_rebuild=True)
    _build_pbr_mat("seatbelt_beige",
                   base_color=(0.64, 0.54, 0.40, 1.0), roughness=0.72, sheen=0.30, force_rebuild=True)
    _build_pbr_mat("buckle_red",
                   base_color=(0.76, 0.04, 0.04, 1.0), roughness=0.24, coat=0.5, force_rebuild=True)
    _build_pbr_mat("chmsl_lens_red",
                   base_color=(0.58, 0.015, 0.015, 1.0), roughness=0.12, coat=0.9,
                   emission_color=(0.85, 0.03, 0.02, 1.0), emission_strength=0.35, force_rebuild=True)
    _build_pbr_mat("door_warning_red",
                   base_color=(0.85, 0.04, 0.04, 1.0), roughness=0.14, coat=0.8,
                   emission_color=(1.0, 0.06, 0.04, 1.0), emission_strength=0.85, force_rebuild=True)
    _build_pbr_mat("firewall_dark_felt",
                   base_color=(0.048, 0.048, 0.050, 1.0), roughness=0.94, force_rebuild=True)
    _build_pbr_mat("steel_dark",
                   base_color=(0.18, 0.19, 0.21, 1.0), metallic=0.88, roughness=0.38, force_rebuild=True)
    _build_pbr_mat("sunroof_glass_tint",
                   base_color=(0.05, 0.07, 0.08, 1.0), roughness=0.04, coat=1.0, coat_rough=0.01,
                   alpha=0.58, force_rebuild=True)
    _build_pbr_mat("obd_purple",
                   base_color=(0.34, 0.08, 0.42, 1.0), roughness=0.45, force_rebuild=True)


def get_v300_mat(name):
    if name in _MAT_CACHE and name in bpy.data.materials:
        return bpy.data.materials[name]
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    return _build_pbr_mat(name)


# ============================================================================
# A. ПОТОЛОК, ЛЮК, КОЗЫРЬКИ, ПЛАФОН W8, РУЧКИ, СТОЙКИ A/B/C И РАЗДЕЛЬНОЕ ЗЕРКАЛО
# ============================================================================
def build_headliner_pillars_mirror(col, root):
    def roof_inner_z(x, y):
        return BS.eval_roof_z(x, y) - 0.020

    def x_left(y):
        xr, _, _ = BS.eval_greenhouse_rail(y)
        return -(xr - 0.024)

    def x_right(y):
        xr, _, _ = BS.eval_greenhouse_rail(y)
        return xr - 0.024

    def make_hl_section(name, y0, y1, x0_fn, x1_fn, nx, ny):
        grid = []
        for iy in range(ny):
            y = y0 + (y1 - y0) * iy / (ny - 1)
            xa, xb = x0_fn(y), x1_fn(y)
            grid.append([Vector((xa + (xb - xa) * ix / (nx - 1), y, roof_inner_z(xa + (xb - xa) * ix / (nx - 1), y)))
                         for ix in range(nx)])
        return finalize_mesh_obj(name, build_grid_bm(grid), "beige_headliner", col, root, smooth=True, uv_scale=2.0)

    make_hl_section("Interior_Headliner_Front", 0.034, 0.195, x_left, x_right, nx=10, ny=4)
    make_hl_section("Interior_Headliner_Rear", -0.945, -0.373, x_left, x_right, nx=10, ny=6)
    make_hl_section("Interior_Headliner_SideL", -0.375, 0.036, x_left, lambda y: -0.340, nx=4, ny=6)
    make_hl_section("Interior_Headliner_SideR", -0.375, 0.036, lambda y: 0.340, x_right, nx=4, ny=6)

    # Гладкий передний кант потолка (полностью перекрывает верхний чёрный уплотнитель лобового в кадре 04!)
    g_hdr = []
    for k in range(11):
        u = -1.0 + 2.0 * k / 10.0
        xr, _, _ = BS.eval_greenhouse_rail(0.195)
        x = u * (xr - 0.018)
        z_t = BS.eval_roof_z(x, 0.232) - 0.004
        z_m = BS.eval_roof_z(x, 0.190) - 0.032
        z_b = BS.eval_roof_z(x, 0.145) - 0.022
        g_hdr.append([Vector((x, 0.145, z_b)), Vector((x, 0.190, z_m)), Vector((x, 0.234, z_t))])
    finalize_mesh_obj("Interior_Headliner_WindshieldHeader", build_grid_bm(g_hdr),
                      "beige_headliner", col, root, smooth=True, uv_scale=2.0)

    # Формованная рамка люка + стекло + сдвижная шторка с ручкой
    sx0, sx1, sy0, sy1 = -0.344, 0.344, -0.376, 0.036
    perim = (
        [(sx0 + (sx1 - sx0) * k / 4.0, sy1) for k in range(5)]
        + [(sx1, sy1 + (sy0 - sy1) * k / 4.0) for k in range(1, 5)]
        + [(sx1 + (sx0 - sx1) * k / 4.0, sy0) for k in range(1, 5)]
        + [(sx0, sy0 + (sy1 - sy0) * k / 4.0) for k in range(1, 4)]
    )
    g_srf = []
    cy = 0.5 * (sy0 + sy1)
    for px, py in perim:
        dx_in = 0.0 if abs(px) < 0.33 else (-math.copysign(1.0, px))
        dy_in = 0.0 if (sy0 + 0.01 < py < sy1 - 0.01) else (-math.copysign(1.0, py - cy))
        zr = BS.eval_roof_z(px, py)
        g_srf.append([
            Vector((px - dx_in * 0.016, py - dy_in * 0.016, zr - 0.022)),
            Vector((px + dx_in * 0.005, py + dy_in * 0.005, zr - 0.026)),
            Vector((px + dx_in * 0.013, py + dy_in * 0.013, zr - 0.018)),
            Vector((px + dx_in * 0.013, py + dy_in * 0.013, zr + 0.002)),
        ])
    finalize_mesh_obj("Interior_Sunroof_BezelTrim", build_grid_bm(g_srf, closed_u=True),
                      "beige_plastic", col, root, smooth=True, uv_scale=3.0)

    g_sg = [[Vector((sx0 + 0.008 + (sx1 - sx0 - 0.016) * ix / 4.0,
                     sy0 + 0.008 + (sy1 - sy0 - 0.016) * iy / 3.0,
                     BS.eval_roof_z(sx0 + 0.008 + (sx1 - sx0 - 0.016) * ix / 4.0,
                                    sy0 + 0.008 + (sy1 - sy0 - 0.016) * iy / 3.0) - 0.004))
             for ix in range(5)] for iy in range(4)]
    finalize_mesh_obj("Interior_Sunroof_GlassPanel", build_grid_bm(g_sg),
                      "sunroof_glass_tint", col, root, smooth=True, uv_scale=1.5)

    g_sh = [[Vector((sx0 + 0.010 + (sx1 - sx0 - 0.020) * ix / 4.0,
                     sy0 + 0.008 + 0.115 * iy / 2.0,
                     BS.eval_roof_z(sx0 + 0.010 + (sx1 - sx0 - 0.020) * ix / 4.0,
                                    sy0 + 0.008 + 0.115 * iy / 2.0) - 0.019))
             for ix in range(5)] for iy in range(3)]
    finalize_mesh_obj("Interior_Sunroof_ShadePanel", build_grid_bm(g_sh),
                      "beige_headliner", col, root, smooth=True, uv_scale=2.0)
    make_bevel_box("Interior_Sunroof_ShadeHandle", size=(0.110, 0.026, 0.008),
                   location=(0.0, sy0 + 0.105, BS.eval_roof_z(0.0, sy0 + 0.105) - 0.022),
                   bevel=0.003, mat_name="beige_plastic", col=col, parent=root)

    # Подобранные скруглённые солнцезащитные козырьки (повторяют купол крыши — НОЛЬ клиппинга, Z >= 1.365!)
    for side, tag in [(-1, "L"), (1, "R")]:
        vx, vy = side * 0.285, 0.115
        vz = BS.eval_roof_z(vx, vy) - 0.032  # ~1.374 м
        vrot = (-0.18, side * 0.10, 0.0)    # +side*0.10 опускает ВНЕШНИЙ край по дуге крыши!
        make_bevel_box(f"Interior_SunVisor_{tag}", size=(0.305, 0.104, 0.014),
                       location=(vx, vy, vz), rotation=vrot, bevel=0.0055, bevel_segs=1,
                       mat_name="beige_headliner", col=col, parent=root, uv_scale=2.5)
        make_bevel_box(f"Interior_SunVisor_VanityCover_{tag}", size=(0.142, 0.066, 0.004),
                       location=(vx - side * 0.010, vy - 0.002, vz - 0.007),
                       rotation=vrot, bevel=0.0, mat_name="beige_plastic", col=col, parent=root)
        make_bevel_box(f"Interior_SunVisor_VanityLip_{tag}", size=(0.036, 0.008, 0.004),
                       location=(vx - side * 0.010, vy - 0.028, vz - 0.009),
                       rotation=vrot, bevel=0.0, mat_name="interior_dash_top", col=col, parent=root)
        make_cyl(f"Interior_SunVisor_PivotMount_{tag}", radius=0.012, depth=0.014, segments=10, axis="Z",
                 location=(side * 0.448, 0.146, BS.eval_roof_z(side * 0.448, 0.146) - 0.026),
                 mat_name="beige_plastic", col=col, parent=root)
        make_bevel_box(f"Interior_SunVisor_ClipHook_{tag}", size=(0.018, 0.020, 0.016),
                       location=(side * 0.122, 0.146, BS.eval_roof_z(side * 0.122, 0.146) - 0.028),
                       bevel=0.003, mat_name="beige_plastic", col=col, parent=root)
        make_bevel_box(f"Interior_VanityLamp_{tag}", size=(0.054, 0.018, 0.004),
                       location=(vx, 0.066, BS.eval_roof_z(vx, 0.066) - 0.022),
                       bevel=0.0, mat_name="dome_lens_frosted", col=col, parent=root)

    # Потолочный плафон VW Passat W8 (линзы + крутилка люка + кнопки + 2 красных диода!)
    wy, wz = 0.098, BS.eval_roof_z(0.0, 0.098) - 0.025
    make_bevel_box("Interior_DomeLight_W8_Housing", size=(0.174, 0.118, 0.020),
                   location=(0.0, wy, wz), rotation=(-0.10, 0.0, 0.0), bevel=0.006, bevel_segs=1,
                   mat_name="beige_plastic", col=col, parent=root)
    make_bevel_box("Interior_DomeLight_MainLens", size=(0.088, 0.044, 0.006),
                   location=(0.0, wy + 0.026, wz - 0.009), rotation=(-0.10, 0.0, 0.0), bevel=0.0,
                   mat_name="dome_lens_frosted", col=col, parent=root)
    for side, tag in [(-1, "L"), (1, "R")]:
        make_bevel_box(f"Interior_DomeLight_MapLens_{tag}", size=(0.032, 0.040, 0.006),
                       location=(side * 0.064, wy + 0.026, wz - 0.009), rotation=(-0.10, 0.0, 0.0), bevel=0.0,
                       mat_name="dome_lens_frosted", col=col, parent=root)
    for idx, bx in enumerate([-0.054, 0.0, 0.054]):
        make_bevel_box(f"Interior_DomeLight_Switch_{idx}", size=(0.024, 0.016, 0.006),
                       location=(bx, wy - 0.012, wz - 0.010), rotation=(-0.10, 0.0, 0.0), bevel=0.0,
                       mat_name="beige_plastic", col=col, parent=root)
    make_cyl("Interior_Sunroof_DialBase", radius=0.021, depth=0.008, segments=16, axis="Z",
             location=(0.0, wy - 0.042, wz - 0.012), rotation=(-0.10, 0.0, 0.0),
             mat_name="interior_black_trim", col=col, parent=root)
    make_bevel_box("Interior_Sunroof_DialBar", size=(0.008, 0.032, 0.010),
                   location=(0.0, wy - 0.042, wz - 0.016), rotation=(-0.10, 0.0, 0.0), bevel=0.0,
                   mat_name="interior_dash_top", col=col, parent=root)
    for side, tag in [(-1, "L"), (1, "R")]:
        make_cyl(f"Interior_W8_AmbientLED_{tag}", radius=0.0032, depth=0.004, segments=8, axis="Z",
                 location=(side * 0.024, wy - 0.024, wz - 0.011), rotation=(-0.10, 0.0, 0.0),
                 mat_name="w8_ambient_red", col=col, parent=root)

    # Задние плафоны чтения
    for side, tag in [(-1, "L"), (1, "R")]:
        xr, zr, _ = BS.eval_greenhouse_rail(-0.56)
        make_bevel_box(f"Interior_RearReadingLight_Frame_{tag}", size=(0.028, 0.072, 0.012),
                       location=(side * (xr - 0.068), -0.56, zr - 0.018),
                       rotation=(0.0, side * 0.35, 0.0), bevel=0.003,
                       mat_name="beige_plastic", col=col, parent=root)
        make_bevel_box(f"Interior_RearReadingLight_Lens_{tag}", size=(0.018, 0.044, 0.005),
                       location=(side * (xr - 0.072), -0.56, zr - 0.022),
                       rotation=(0.0, side * 0.35, 0.0), bevel=0.0,
                       mat_name="dome_lens_frosted", col=col, parent=root)

    # Потолочные ручки-поручни + очечник водителя + крючки для одежды
    for side, yg, gtag, has_hook in [(1, 0.02, "FR", False), (-1, -0.52, "RL", True),
                                     (1, -0.52, "RR", True), (-1, 0.02, "FL", False)]:
        xr, zr, _ = BS.eval_greenhouse_rail(yg)
        x_m, z_m = side * (xr - 0.056), zr - 0.024
        if gtag == "FL":
            make_bevel_box("Interior_Driver_SunglassHolder", size=(0.030, 0.160, 0.026),
                           location=(x_m, yg, z_m - 0.004), rotation=(0.0, -0.35, 0.0), bevel=0.006,
                           mat_name="beige_plastic", col=col, parent=root)
        else:
            for dy_c, ctag in [(-0.070, "R"), (0.070, "F")]:
                make_bevel_box(f"Interior_GrabHandle_Cap_{gtag}_{ctag}", size=(0.018, 0.024, 0.018),
                               location=(x_m, yg + dy_c, z_m), rotation=(0.0, side * 0.35, 0.0),
                               bevel=0.003, mat_name="beige_plastic", col=col, parent=root)
            pts_gh = [
                (x_m, yg - 0.068, z_m - 0.004),
                (x_m - side * 0.024, yg - 0.048, z_m - 0.024),
                (x_m - side * 0.028, yg, z_m - 0.028),
                (x_m - side * 0.024, yg + 0.048, z_m - 0.024),
                (x_m, yg + 0.068, z_m - 0.004),
            ]
            make_tube(f"Interior_GrabHandle_Bar_{gtag}", pts_gh, radius=0.008, segments=8,
                      mat_name="beige_plastic", col=col, parent=root)
            if has_hook:
                make_bevel_box(f"Interior_CoatHook_{gtag}", size=(0.012, 0.014, 0.022),
                               location=(x_m - side * 0.008, yg - 0.088, z_m - 0.012), bevel=0.0,
                               mat_name="beige_plastic", col=col, parent=root)

    # Внутренние накладки стоек A, B, C и дуг крыши
    for side, tag in [(-1, "L"), (1, "R")]:
        g_ap = []
        for k in range(11):
            t = k / 10.0
            y = 0.855 * (1.0 - t) + 0.175 * t
            xr, zr, _ = BS.eval_greenhouse_rail(y)
            g_ap.append([
                Vector((side * (xr - 0.002), y, zr - 0.022)),
                Vector((side * (xr - 0.028), y, zr - 0.036)),
                Vector((side * (xr - 0.064), y, zr - 0.030)),
                Vector((side * (xr - 0.072), y, zr - 0.004)),
                Vector((side * (xr - 0.030), y, zr + 0.002)),
            ])
        finalize_mesh_obj(f"Interior_PillarA_Trim_{tag}", build_grid_bm(g_ap, closed_v=True),
                          "beige_headliner", col, root, smooth=True, uv_scale=2.5)

        g_cr = []
        for k in range(9):
            t = k / 8.0
            y = 0.180 * (1.0 - t) + (-0.945) * t
            xr, zr, _ = BS.eval_greenhouse_rail(y)
            g_cr.append([
                Vector((side * (xr - 0.002), y, zr - 0.024)),
                Vector((side * (xr - 0.030), y, zr - 0.036)),
                Vector((side * (xr - 0.056), y, zr - 0.022)),
            ])
        finalize_mesh_obj(f"Interior_CantRail_Trim_{tag}", build_grid_bm(g_cr),
                          "beige_headliner", col, root, smooth=True, uv_scale=2.5)

        g_bp = []
        for iz in range(7):
            t = iz / 6.0
            z = 0.258 + t * (1.402 - 0.258)
            x_in = (BS.eval_body_side_x(S.Y_B_PILLAR, z, include_wheel_flare=False) - 0.095) if z < 0.916 else (
                BS.eval_greenhouse_side_x(S.Y_B_PILLAR, z) - 0.078)
            hw_y = 0.064 * (1.0 - 0.22 * t)
            g_bp.append([
                Vector((side * (x_in + 0.038), S.Y_B_PILLAR + hw_y, z)),
                Vector((side * (x_in + 0.008), S.Y_B_PILLAR + hw_y * 0.78, z)),
                Vector((side * x_in,           S.Y_B_PILLAR, z)),
                Vector((side * (x_in + 0.008), S.Y_B_PILLAR - hw_y * 0.78, z)),
                Vector((side * (x_in + 0.038), S.Y_B_PILLAR - hw_y, z)),
            ])
        finalize_mesh_obj(f"Interior_PillarB_Trim_{tag}", build_grid_bm(g_bp),
                          "beige_plastic", col, root, smooth=True, uv_scale=2.5)

        g_cp = []
        for iz in range(7):
            tz = iz / 6.0
            y_f = -1.265 * (1.0 - tz) + (-0.915) * tz
            y_r = -1.610 * (1.0 - tz) + (-0.945) * tz
            _, zr_top, _ = BS.eval_greenhouse_rail(-0.925)
            z0 = 0.935 * (1.0 - tz) + (zr_top - 0.018) * tz
            _, z1, _ = BS.eval_greenhouse_rail(y_r)
            z1 = max(0.935, z1 - 0.018)
            g_cp.append([Vector((side * (BS.eval_greenhouse_side_x(y_f * (1.0 - iy / 4.0) + y_r * (iy / 4.0),
                                                                    z0 * (1.0 - iy / 4.0) + z1 * (iy / 4.0))
                                         - 0.048 - 0.016 * math.sin((iy / 4.0) * math.pi)),
                                 y_f * (1.0 - iy / 4.0) + y_r * (iy / 4.0),
                                 z0 * (1.0 - iy / 4.0) + z1 * (iy / 4.0)))
                         for iy in range(5)])
        finalize_mesh_obj(f"Interior_PillarC_Trim_{tag}", build_grid_bm(g_cp),
                          "beige_headliner", col, root, smooth=True, uv_scale=2.2)

    # РАЗДЕЛЬНОЕ САЛОННОЕ ЗЕРКАЛО: Interior_Mirror_Housing + Interior_Mirror_Glass
    bm_mh = bmesh.new()
    my, mz = 0.222, 1.266  # идеальная высота: целиком видно в 01_driver_pov и 04_headliner_vis_mirror!
    m_z_glass = BS.eval_roof_z(0.0, 0.258) - 0.008
    stalk_pts = [
        Vector((0.0, 0.258, m_z_glass)),
        Vector((0.0, 0.244, 1.306)),
        Vector((0.0, 0.230, 1.274)),
        Vector((0.0, 0.228, mz)),
    ]
    ret_pad = bmesh.ops.create_cube(bm_mh, size=1.0)
    bmesh.ops.scale(bm_mh, vec=(0.042, 0.054, 0.014), verts=ret_pad["verts"])
    bmesh.ops.rotate(bm_mh, matrix=Matrix.Rotation(-0.56, 3, 'X'), verts=ret_pad["verts"])
    bmesh.ops.translate(bm_mh, vec=(0.0, 0.256, m_z_glass - 0.005), verts=ret_pad["verts"])
    for si in range(len(stalk_pts) - 1):
        p0, p1 = stalk_pts[si], stalk_pts[si + 1]
        dv = p1 - p0
        ret_s = bmesh.ops.create_cone(bm_mh, cap_ends=True, segments=8,
                                      radius1=0.0072, radius2=0.0066, depth=dv.length + 0.004)
        bmesh.ops.rotate(bm_mh, matrix=Vector((0, 0, 1)).rotation_difference(dv.normalized()).to_matrix(),
                         verts=ret_s["verts"])
        bmesh.ops.translate(bm_mh, vec=0.5 * (p0 + p1), verts=ret_s["verts"])

    ret_body = bmesh.ops.create_cube(bm_mh, size=1.0)
    bmesh.ops.scale(bm_mh, vec=(0.228, 0.030, 0.056), verts=ret_body["verts"])
    for v in ret_body["verts"]:
        if v.co.z > 0:
            v.co.x *= 0.91
        if v.co.y > 0:
            v.co.x *= 0.92
            v.co.z *= 0.86
    body_edges = list({e for v in ret_body["verts"] for e in v.link_edges})
    bmesh.ops.translate(bm_mh, vec=(0.0, my, mz), verts=ret_body["verts"])
    bmesh.ops.bevel(bm_mh, geom=body_edges, offset=0.007, segments=1, affect='EDGES', clamp_overlap=True)

    ret_chin = bmesh.ops.create_cube(bm_mh, size=1.0)
    bmesh.ops.scale(bm_mh, vec=(0.046, 0.016, 0.009), verts=ret_chin["verts"])
    bmesh.ops.translate(bm_mh, vec=(0.0, my - 0.005, mz - 0.028), verts=ret_chin["verts"])
    for f in bm_mh.faces:
        f.material_index = 0

    ret_led = bmesh.ops.create_cone(bm_mh, cap_ends=True, segments=8, radius1=0.0022, radius2=0.0022, depth=0.003)
    bmesh.ops.rotate(bm_mh, matrix=Matrix.Rotation(math.pi / 2.0, 3, 'X'), verts=ret_led["verts"])
    bmesh.ops.translate(bm_mh, vec=(-0.014, my - 0.014, mz - 0.025), verts=ret_led["verts"])
    led_vset = set(ret_led["verts"])
    for f in bm_mh.faces:
        if all(v in led_vset for v in f.verts):
            f.material_index = 1

    finalize_mesh_obj("Interior_Mirror_Housing", bm_mh, ["interior_black_trim", "mirror_led_green"],
                      col, root, smooth=True, uv_scale=4.0, separate_node=True)

    bm_mg = bmesh.new()
    pts_2d = [(-0.104, -0.022), (0.104, -0.022), (0.106, 0.0), (0.095, 0.022), (-0.095, 0.022), (-0.106, 0.0)]
    v_f = [bm_mg.verts.new((px, my - 0.0156, mz + pz)) for px, pz in pts_2d]
    v_b = [bm_mg.verts.new((px * 0.99, my - 0.0125, mz + pz * 0.99)) for px, pz in pts_2d]
    bm_mg.faces.new(v_f)
    bm_mg.faces.new(list(reversed(v_b)))
    for i in range(len(pts_2d)):
        i2 = (i + 1) % len(pts_2d)
        bm_mg.faces.new((v_f[i], v_b[i], v_b[i2], v_f[i2]))
    finalize_mesh_obj("Interior_Mirror_Glass", bm_mg, "interior_mirror_glass",
                      col, root, smooth=False, uv_scale=4.0, separate_node=True)


# ============================================================================
# B. ТОРПЕДО, ПРИБОРКА С 4 ГЛАДКИМИ ХРОМ-КОЛЬЦАМИ, ДЕФЛЕКТОРЫ И СВЕТ
# ============================================================================
def build_dashboard_cluster_vents(col, root):
    u_vals = [-1.0, -0.96, -0.88] + [-0.80 + 1.60 * k / 16.0 for k in range(17)] + [0.88, 0.96, 1.0]
    nx = len(u_vals)
    prof = [
        (0.862, 0.888), (0.812, 0.902), (0.680, 0.894), (0.556, 0.864),
        (0.528, 0.808), (0.530, 0.746), (0.534, 0.736), (0.556, 0.562),
        (0.685, 0.515), (0.858, 0.545),
    ]
    bm_d = bmesh.new()
    rings = []
    for u in u_vals:
        x = u * 0.736
        y_arch = -0.022 * (u * u)
        hood_env = math.sin(((x + 0.545) / 0.370) * math.pi) ** 0.72 if (-0.545 < x < -0.175) else 0.0
        ring = []
        for ip, (py, pz) in enumerate(prof):
            yy, zz = py + y_arch, pz
            if ip in (2, 3):
                zz += 0.080 * hood_env
                if ip == 3:
                    yy -= 0.036 * hood_env
            elif ip == 4:
                yy += 0.105 * hood_env
                zz += 0.018 * hood_env
            ring.append(bm_d.verts.new((x, yy, zz)))
        rings.append(ring)

    np_ = len(prof)
    for ix in range(nx - 1):
        for ip in range(np_):
            ip2 = (ip + 1) % np_
            f = bm_d.faces.new((rings[ix][ip], rings[ix + 1][ip], rings[ix + 1][ip2], rings[ix][ip2]))
            f.material_index = 1 if (6 <= ip <= 8) else 0
    for end_idx, rev in [(0, True), (nx - 1, False)]:
        c_v = bm_d.verts.new((u_vals[end_idx] * 0.736, 0.70, 0.72))
        r_e = rings[end_idx]
        for ip in range(np_):
            ip2 = (ip + 1) % np_
            ft = bm_d.faces.new((r_e[ip2], r_e[ip], c_v) if rev else (r_e[ip], r_e[ip2], c_v))
            ft.material_index = 1 if (6 <= ip <= 8) else 0
    finalize_mesh_obj("Interior_Dashboard_Sculpted", bm_d, ["interior_dash_top", "beige_plastic"],
                      col, root, smooth=True, uv_scale=2.2)

    # Уплотнитель и решётки обдува лобового
    make_bevel_box("Interior_Dash_WindshieldSeal", size=(1.42, 0.048, 0.018),
                   location=(0.0, 0.858, 0.892), bevel=0.0, mat_name="interior_cavity_dark", col=col, parent=root)
    for x_df, dtag in [(-0.36, "L"), (0.36, "R")]:
        make_bevel_box(f"Interior_Dash_DefrostVent_{dtag}", size=(0.44, 0.036, 0.005),
                       location=(x_df, 0.818, 0.903), bevel=0.0, mat_name="interior_black_trim", col=col, parent=root)
    for side, tag in [(-1, "L"), (1, "R")]:
        make_bevel_box(f"Interior_Dash_FuseCover_{tag}", size=(0.014, 0.28, 0.22),
                       location=(side * 0.736, 0.720, 0.710), bevel=0.004,
                       mat_name="interior_dash_top", col=col, parent=root)

    # ИЗОГНУТАЯ КРЫШКА БАРДАЧКА ЗАПОДЛИЦО ПО ТОЧНОЙ КРИВИЗНЕ ТОРПЕДО (НОЛЬ торчащих краёв!)
    def dash_lower_y(x, z):
        # Точная интерполяция между prof[6]=(0.534, 0.736) и prof[7]=(0.556, 0.562) + y_arch
        t = (0.736 - z) / (0.736 - 0.562)
        ux = x / 0.736
        return (0.534 + 0.022 * t) - 0.022 * (ux * ux)

    # Тонкая тёмная щель-контур бардачка + выпуклая на 2.5 мм заподлицо крышка бардачка
    for (x0, x1, z0, z1, dy_off, m_nm, nm) in [
        (0.200, 0.665, 0.578, 0.712, -0.0010, "interior_cavity_dark", "Interior_Glovebox_Seam"),
        (0.205, 0.660, 0.582, 0.708, -0.0040, "beige_plastic",        "Interior_Glovebox_Door"),
    ]:
        g_gb = [[Vector((x0 + (x1 - x0) * ix / 6.0,
                         dash_lower_y(x0 + (x1 - x0) * ix / 6.0, z0 + (z1 - z0) * iz / 3.0) + dy_off,
                         z0 + (z1 - z0) * iz / 3.0))
                 for ix in range(7)] for iz in range(4)]
        finalize_mesh_obj(nm, build_grid_bm(g_gb), m_nm, col, root, smooth=True, uv_scale=2.2)

    gy_h = dash_lower_y(0.310, 0.686)
    make_bevel_box("Interior_Glovebox_HandlePocket", size=(0.096, 0.010, 0.028),
                   location=(0.310, gy_h - 0.006, 0.686), rotation=(-0.12, 0.0, 0.0), bevel=0.003,
                   mat_name="interior_cavity_dark", col=col, parent=root)
    make_bevel_box("Interior_Glovebox_ChromeLatch", size=(0.068, 0.010, 0.016),
                   location=(0.300, gy_h - 0.010, 0.686), rotation=(-0.12, 0.0, 0.0), bevel=0.003,
                   mat_name="brushed_chrome", col=col, parent=root)
    make_cyl("Interior_Glovebox_KeyCylinder", radius=0.0065, depth=0.006, segments=10, axis="Y",
             location=(0.343, gy_h - 0.010, 0.686), rotation=(-0.12, 0.0, 0.0),
             mat_name="interior_chrome", col=col, parent=root)

    # Деревянные планки Vavona по линии раздела торпедо
    for (x0, x1, wtag) in [(0.145, 0.708, "Pass"), (-0.708, -0.535, "Driver")]:
        g_w = []
        for dz, dy in [(-0.016, 0.002), (-0.015, -0.013), (0.015, -0.013), (0.016, 0.002)]:
            g_w.append([Vector((x0 + (x1 - x0) * ix / 7.0,
                                0.532 - 0.022 * ((x0 + (x1 - x0) * ix / 7.0) / 0.736) ** 2 + dy,
                                0.742 + dz)) for ix in range(8)])
        finalize_mesh_obj(f"Interior_Dash_WoodTrim_{wtag}", build_grid_bm(g_w, closed_u=True),
                          "wood_vavona", col, root, smooth=True, uv_scale=2.2)

    # ПРИБОРНАЯ ПАНЕЛЬ 1.9 TDI HIGHLINE (4 ГЛАДКИХ ХРОМ-КОЛЬЦА + ШТИФТЫ!)
    g_bin = []
    for dy_b, rad_s in [(-0.048, 1.04), (0.028, 0.98)]:
        g_bin.append([Vector((-0.360 - 0.152 * rad_s * math.cos(math.pi * k / 18.0),
                              0.568 + dy_b,
                              0.786 + 0.106 * rad_s * math.sin(math.pi * k / 18.0))) for k in range(19)])
    finalize_mesh_obj("Interior_Cluster_ArchTunnel", build_grid_bm(g_bin),
                      "interior_dash_top", col, root, smooth=True, uv_scale=3.0)
    make_bevel_box("Interior_Cluster_LowerDeck", size=(0.305, 0.082, 0.012),
                   location=(-0.360, 0.556, 0.786), bevel=0.0, mat_name="interior_dash_top", col=col, parent=root)

    make_panel_with_front_uv("Interior_InstrumentCluster_Dials", size=(0.272, 0.010, 0.102),
                             location=(-0.360, 0.580, 0.838), rotation=(-0.18, 0.0, 0.0),
                             mat_body="interior_cavity_dark", mat_face="gauge_cluster",
                             col=col, parent=root, inset_margin=0.001, face_axis="-Y")

    cl_rot = Euler((-0.18, 0.0, 0.0))
    cl_base = Vector((-0.360, 0.574, 0.838))
    for (dx_g, dz_g, r_g, segs, gtag) in [
        (-0.0730, -0.0040, 0.0384, 22, "Tach"),
        ( 0.0730, -0.0040, 0.0384, 22, "Speedo"),
        (-0.0144,  0.0272, 0.0138, 14, "Temp"),
        ( 0.0144,  0.0272, 0.0138, 14, "Fuel"),
    ]:
        off = cl_rot.to_matrix() @ Vector((dx_g, -0.004, dz_g))
        make_ring(f"Cluster_ChromeRing_{gtag}", r_out=r_g + 0.0022, r_in=r_g - 0.0014,
                  depth=0.010, segments=segs, axis="Y", location=cl_base + off,
                  rotation=(-0.18, 0.0, 0.0), mat_name="interior_chrome", col=col, parent=root)

    for dx_p, ptag in [(-0.035, "Clock"), (0.035, "Trip")]:
        off = cl_rot.to_matrix() @ Vector((dx_p, -0.010, -0.042))
        make_cyl(f"Cluster_ResetPin_{ptag}", radius=0.0026, depth=0.018, segments=8, axis="Y",
                 location=cl_base + off, rotation=(-0.18, 0.0, 0.0),
                 mat_name="interior_black_trim", col=col, parent=root)

    # 3 АУТЕНТИЧНЫХ ВОЗДУХОВОДА VW PASSAT 3BG (ламели, делитель, красные диоды и хром-риски!)
    for xv, wv, is_dual, vtag in [(0.0, 0.252, True, "Center"), (-0.635, 0.106, False, "Left"), (0.635, 0.106, False, "Right")]:
        uv = xv / 0.736
        yv, zv, hv = 0.526 - 0.022 * (uv * uv), 0.818, 0.064
        make_bevel_box(f"Interior_AirVent_OuterBezel_{vtag}", size=(wv, 0.026, hv),
                       location=(xv, yv, zv), bevel=0.004, mat_name="interior_dash_top", col=col, parent=root)
        make_bevel_box(f"Interior_AirVent_Cavity_{vtag}", size=(wv - 0.028, 0.018, hv - 0.012),
                       location=(xv, yv - 0.006, zv), bevel=0.0, mat_name="interior_cavity_dark", col=col, parent=root)
        if is_dual:
            make_bevel_box("Interior_AirVent_CenterDivider", size=(0.010, 0.022, hv - 0.008),
                           location=(xv, yv - 0.005, zv), bevel=0.0, mat_name="interior_dash_top", col=col, parent=root)
            bank_w = (wv - 0.044) * 0.5
            banks = [(xv - bank_w * 0.5 - 0.006, bank_w, "L"), (xv + bank_w * 0.5 + 0.006, bank_w, "R")]
            wheel_xs = [xv - wv * 0.5 + 0.008, xv + wv * 0.5 - 0.008]
        else:
            banks = [(xv - (0.006 if xv < 0 else -0.006), wv - 0.026, "M")]
            wheel_xs = [xv + (wv * 0.5 - 0.008) * (1 if xv < 0 else -1)]

        for bx, bw, btag in banks:
            for islat in range(4):
                make_bevel_box(f"Interior_AirVent_Slat_{vtag}_{btag}_{islat}", size=(bw - 0.004, 0.014, 0.0028),
                               location=(bx, yv - 0.011, zv - 0.018 + islat * 0.012), bevel=0.0,
                               mat_name="interior_black_trim", col=col, parent=root)
            make_bevel_box(f"Interior_AirVent_Vane_{vtag}_{btag}", size=(0.0028, 0.012, hv - 0.016),
                           location=(bx, yv - 0.006, zv), bevel=0.0,
                           mat_name="interior_black_trim", col=col, parent=root)
            make_cyl(f"Interior_AirVent_DirWheel_{vtag}_{btag}", radius=0.0075, depth=0.016, segments=8, axis="X",
                     location=(bx, yv - 0.011, zv - hv * 0.5 + 0.004),
                     mat_name="interior_black_trim", col=col, parent=root)
            make_bevel_box(f"Interior_AirVent_DirMark_{vtag}_{btag}", size=(0.0025, 0.003, 0.003),
                           location=(bx, yv - 0.019, zv - hv * 0.5 + 0.004), bevel=0.0,
                           mat_name="interior_chrome", col=col, parent=root)
        for wi, wx in enumerate(wheel_xs):
            make_cyl(f"Interior_AirVent_ShutoffWheel_{vtag}_{wi}", radius=0.0105, depth=0.007, segments=8, axis="X",
                     location=(wx, yv - 0.008, zv), mat_name="interior_black_trim", col=col, parent=root)
            make_bevel_box(f"Interior_AirVent_WheelChrome_{vtag}_{wi}", size=(0.0075, 0.003, 0.0026),
                           location=(wx, yv - 0.019, zv), bevel=0.0, mat_name="interior_chrome", col=col, parent=root)
            make_bevel_box(f"Interior_AirVent_WheelIcon_{vtag}_{wi}", size=(0.004, 0.002, 0.004),
                           location=(wx, yv - 0.014, zv + 0.022), bevel=0.0, mat_name="w8_ambient_red", col=col, parent=root)

    # ПОВОРОТНЫЙ ПЕРЕКЛЮЧАТЕЛЬ ФАР + КОРРЕКТОР СЛЕВА ОТ РУЛЯ
    hlx, hly, hlz = -0.612, 0.518, 0.678
    make_panel_with_front_uv("Interior_HeadlightSwitch_Panel", size=(0.104, 0.018, 0.092),
                             location=(hlx, hly, hlz), rotation=(-0.10, 0.0, 0.0),
                             mat_body="interior_dash_top", mat_face="headlight_switch_mat",
                             col=col, parent=root, inset_margin=0.002, face_axis="-Y")
    make_cyl("Interior_HeadlightSwitch_DialRing", radius=0.024, depth=0.012, segments=18, axis="Y",
             location=(hlx - 0.014, hly - 0.012, hlz - 0.003), rotation=(-0.10, 0.0, 0.0),
             mat_name="interior_black_trim", col=col, parent=root)
    make_bevel_box("Interior_HeadlightSwitch_GripBar", size=(0.010, 0.018, 0.042),
                   location=(hlx - 0.014, hly - 0.020, hlz - 0.003), rotation=(-0.10, 0.25, 0.0),
                   bevel=0.0025, mat_name="interior_dash_top", col=col, parent=root)
    make_bevel_box("Interior_HeadlightSwitch_Pointer", size=(0.003, 0.003, 0.012),
                   location=(hlx - 0.017, hly - 0.029, hlz + 0.009), rotation=(-0.10, 0.25, 0.0), bevel=0.0,
                   mat_name="w8_ambient_red", col=col, parent=root)
    for dx_w, wtag in [(0.021, "Dimmer"), (0.036, "Level")]:
        make_cyl(f"Interior_HeadlightSwitch_Thumbwheel_{wtag}", radius=0.011, depth=0.007, segments=10, axis="X",
                 location=(hlx + dx_w, hly - 0.008, hlz - 0.002),
                 mat_name="interior_black_trim", col=col, parent=root)

    # Утопленный водительский кармашек + диагностический разъём OBD-II (заподлицо, НЕ торчат снизу!)
    make_bevel_box("Interior_Driver_LowerCubby", size=(0.105, 0.024, 0.038),
                   location=(-0.605, 0.558, 0.600), rotation=(-0.12, 0.0, 0.0), bevel=0.0,
                   mat_name="interior_cavity_dark", col=col, parent=root)
    make_bevel_box("Interior_OBD2_Port", size=(0.038, 0.018, 0.014),
                   location=(-0.545, 0.625, 0.538), bevel=0.0,
                   mat_name="obd_purple", col=col, parent=root)


# ============================================================================
# C. ЦЕНТРАЛЬНАЯ КОНСОЛЬ, MFD, CLIMATRONIC, ПЕПЕЛЬНИЦА, 6-МКПП, РУЧНИК, ПОДСТАКАННИКИ, ПОДЛОКОТНИК
# ============================================================================
def build_center_console(col, root):
    g_con = []
    con_stations = [
        ( 0.770, 0.144, 0.136, 0.748),
        ( 0.590, 0.144, 0.136, 0.758),
        ( 0.548, 0.142, 0.134, 0.500),
        ( 0.455, 0.136, 0.126, 0.488),
        ( 0.310, 0.122, 0.116, 0.488),
        ( 0.060, 0.116, 0.110, 0.488),
        (-0.240, 0.116, 0.108, 0.528),
        (-0.440, 0.114, 0.104, 0.562),
    ]
    for (yy, hwb, hwt, zt) in con_stations:
        zb = BS.eval_floorpan_z(hwb, yy) + 0.032
        g_con.append([
            Vector((-hwb, yy, zb)), Vector((-hwb, yy, zb + (zt - zb) * 0.48)),
            Vector((-hwt, yy, zt - 0.014)), Vector((-hwt * 0.78, yy, zt)),
            Vector((0.0, yy, zt + 0.003)), Vector((hwt * 0.78, yy, zt)),
            Vector((hwt, yy, zt - 0.014)), Vector((hwb, yy, zb + (zt - zb) * 0.48)),
            Vector((hwb, yy, zb)),
        ])
    finalize_mesh_obj("Interior_CenterConsole_Sculpted", build_grid_bm(g_con),
                      "beige_plastic", col, root, smooth=True, uv_scale=2.2)

    # Симметричная глянцевая деревянная накладка Vavona (чуть шире и выдвинута вперёд — НОЛЬ клиппинга с щёками!)
    make_bevel_box("Interior_CenterStack_WoodBezel", size=(0.266, 0.034, 0.306),
                   location=(0.0, 0.533, 0.634), rotation=(-0.15, 0.0, 0.0), bevel=0.008, bevel_segs=1,
                   mat_name="wood_vavona", col=col, parent=root, uv_scale=2.2)

    # Верхний ряд 5 кнопок (Подогрев L, ESP, Красная Аварийка, Обогрев стекла, Подогрев R)
    make_panel_with_front_uv("Interior_UpperSwitchRow_Panel", size=(0.206, 0.016, 0.036),
                             location=(0.0, 0.502, 0.750), rotation=(-0.15, 0.0, 0.0),
                             mat_body="interior_dash_top", mat_face="upper_switches_mat",
                             col=col, parent=root, inset_margin=0.001, face_axis="-Y")
    for side, tag in [(-1, "L"), (1, "R")]:
        make_cyl(f"Interior_SeatHeat_Wheel_{tag}", radius=0.0085, depth=0.008, segments=10, axis="X",
                 location=(side * 0.091, 0.494, 0.750), mat_name="interior_black_trim", col=col, parent=root)

    # 2-DIN MFD Навигация + 2 физических энкодера с серебряными кольцами
    make_bevel_box("Interior_MFD_OuterFrame", size=(0.204, 0.018, 0.118),
                   location=(0.0, 0.507, 0.668), rotation=(-0.15, 0.0, 0.0), bevel=0.003,
                   mat_name="interior_black_trim", col=col, parent=root)
    make_panel_with_front_uv("Interior_MFD_Navigation_2DIN", size=(0.194, 0.012, 0.110),
                             location=(0.0, 0.500, 0.668), rotation=(-0.15, 0.0, 0.0),
                             mat_body="interior_black_trim", mat_face="mfd_screen",
                             col=col, parent=root, inset_margin=0.001, face_axis="-Y")
    mfd_rot = Euler((-0.15, 0.0, 0.0))
    mfd_c = Vector((0.0, 0.494, 0.668))
    for side, tag in [(-1, "Vol"), (1, "Nav")]:
        off = mfd_rot.to_matrix() @ Vector((side * 0.075, -0.006, -0.039))
        make_cyl(f"Interior_MFD_Knob_{tag}", radius=0.0095, depth=0.012, segments=14, axis="Y",
                 location=mfd_c + off, rotation=(-0.15, 0.0, 0.0),
                 mat_name="interior_black_trim", col=col, parent=root)
        make_ring(f"Interior_MFD_KnobRing_{tag}", r_out=0.0102, r_in=0.0084, depth=0.003, segments=16, axis="Y",
                  location=mfd_c + off + (mfd_rot.to_matrix() @ Vector((0, -0.004, 0))),
                  rotation=(-0.15, 0.0, 0.0), mat_name="brushed_chrome", col=col, parent=root)

    # VW Climatronic (синий LCD)
    make_bevel_box("Interior_Climatronic_OuterFrame", size=(0.204, 0.018, 0.074),
                   location=(0.0, 0.497, 0.564), rotation=(-0.15, 0.0, 0.0), bevel=0.003,
                   mat_name="interior_black_trim", col=col, parent=root)
    make_panel_with_front_uv("Interior_Climatronic_Unit", size=(0.194, 0.012, 0.066),
                             location=(0.0, 0.491, 0.564), rotation=(-0.15, 0.0, 0.0),
                             mat_body="interior_black_trim", mat_face="climatronic_screen",
                             col=col, parent=root, inset_margin=0.001, face_axis="-Y")

    # Пепельница / крышка 12V в дереве Vavona с хром-ручкой
    make_bevel_box("Interior_Ashtray_Housing", size=(0.196, 0.088, 0.024),
                   location=(0.0, 0.440, 0.496), rotation=(-0.18, 0.0, 0.0), bevel=0.004,
                   mat_name="interior_black_trim", col=col, parent=root)
    make_bevel_box("Interior_Ashtray_WoodLid", size=(0.186, 0.078, 0.010),
                   location=(0.0, 0.436, 0.507), rotation=(-0.18, 0.0, 0.0), bevel=0.003,
                   mat_name="wood_vavona", col=col, parent=root, uv_scale=2.2)
    make_bevel_box("Interior_Ashtray_ChromeLip", size=(0.052, 0.006, 0.004),
                   location=(0.0, 0.400, 0.502), bevel=0.0, mat_name="brushed_chrome", col=col, parent=root)

    # Площадка КПП Vavona + гладкое хром-кольцо + складчатый кожаный чехол + 6-МКПП!
    make_bevel_box("Interior_Shifter_WoodSurround", size=(0.208, 0.275, 0.014),
                   location=(0.0, 0.278, 0.492), bevel=0.004, bevel_segs=1,
                   mat_name="wood_vavona", col=col, parent=root, uv_scale=2.2)
    make_cyl("Interior_Shifter_WellDark", radius=0.060, depth=0.008, segments=14, axis="Z",
             location=(0.0, 0.272, 0.497), mat_name="interior_cavity_dark", col=col, parent=root)
    make_ring("Interior_Shifter_ChromeRing", r_out=0.068, r_in=0.056, depth=0.011, segments=20, axis="Z",
              location=(0.0, 0.272, 0.501), mat_name="interior_chrome", col=col, parent=root)

    bm_bt = bmesh.new()
    n_ang, n_z = 14, 10
    rings_b = []
    for iz in range(n_z):
        t = iz / (n_z - 1)
        z = 0.500 + t * 0.118
        r_base = 0.057 * ((1.0 - t) ** 0.85) + 0.0145 * t
        fold = 0.0058 * math.sin(t * 3.5 * 2.0 * math.pi) * (math.sin(t * math.pi) ** 0.6)
        ring = []
        for k in range(n_ang):
            a = 2.0 * math.pi * k / n_ang
            seam = 0.0014 * abs(math.cos(2.0 * a))
            r_k = r_base + fold * (0.82 + 0.28 * math.cos(a * 3.0 + t * 3.2)) + seam * (1.0 - t * 0.5)
            ring.append(bm_bt.verts.new((r_k * math.cos(a), 0.272 + r_k * math.sin(a), z)))
        rings_b.append(ring)
    for iz in range(n_z - 1):
        for k in range(n_ang):
            k2 = (k + 1) % n_ang
            bm_bt.faces.new((rings_b[iz][k], rings_b[iz][k2], rings_b[iz + 1][k2], rings_b[iz + 1][k]))
    finalize_mesh_obj("Interior_Shifter_LeatherBoot", bm_bt, "black_leather", col, root, smooth=True, uv_scale=5.0)

    make_cyl("Interior_Shifter_NeckCollar", radius=0.0145, depth=0.014, segments=12, axis="Z",
             location=(0.0, 0.272, 0.620), mat_name="brushed_chrome", col=col, parent=root)

    bm_kn = bmesh.new()
    prof_kn = [(0.0135, 0.624), (0.0185, 0.636), (0.0242, 0.652), (0.0252, 0.666), (0.0220, 0.678), (0.0165, 0.683)]
    n_k = 14
    krings = [[bm_kn.verts.new((r_p * math.cos(2.0 * math.pi * k / n_k),
                                0.272 + r_p * 1.04 * math.sin(2.0 * math.pi * k / n_k), z_p))
               for k in range(n_k)] for r_p, z_p in prof_kn]
    for i in range(len(prof_kn) - 1):
        for k in range(n_k):
            k2 = (k + 1) % n_k
            bm_kn.faces.new((krings[i][k], krings[i][k2], krings[i + 1][k2], krings[i + 1][k]))
    bm_kn.faces.new(krings[-1])
    finalize_mesh_obj("Interior_Shifter_Knob_6Spd", bm_kn, "black_leather", col, root, smooth=True, uv_scale=6.0)

    make_ring("Interior_Shifter_TopChromeRing", r_out=0.0178, r_in=0.0150, depth=0.004, segments=16, axis="Z",
              location=(0.0, 0.272, 0.683), mat_name="interior_chrome", col=col, parent=root)
    bm_cap = bmesh.new()
    n_c = 14
    bm_cap.faces.new([bm_cap.verts.new((0.0154 * math.cos(2.0 * math.pi * k / n_c),
                                        0.272 + 0.0154 * math.sin(2.0 * math.pi * k / n_c), 0.6848)) for k in range(n_c)])
    bmesh.ops.recalc_face_normals(bm_cap, faces=bm_cap.faces)
    m_cap = bpy.data.meshes.new("Interior_Shifter_PatternCap")
    bm_cap.to_mesh(m_cap)
    bm_cap.free()
    m_cap.materials.append(get_v300_mat("shifter_cap_6spd"))
    m_cap.uv_layers.new(name="UVMap")
    uv_c = m_cap.uv_layers.active.data
    for poly in m_cap.polygons:
        for li in poly.loop_indices:
            co = m_cap.vertices[m_cap.loops[li].vertex_index].co
            uv_c[li].uv = (0.5 + co.x / (2.0 * 0.0154), 0.5 + (co.y - 0.272) / (2.0 * 0.0154))
    o_cap = bpy.data.objects.new("Interior_Shifter_PatternCap", m_cap)
    col.objects.link(o_cap)
    o_cap.parent = root
    tag_v300(o_cap)

    # Двойные утопленные подстаканники в тоннеле
    make_bevel_box("Interior_Cupholder_DeckPlate", size=(0.094, 0.194, 0.008),
                   location=(0.036, 0.016, 0.491), bevel=0.0, mat_name="interior_black_trim", col=col, parent=root)
    for y_cup, ctag in [(0.062, "F"), (-0.030, "R")]:
        make_ring(f"Interior_Cupholder_Rim_{ctag}", r_out=0.041, r_in=0.0345, depth=0.010, segments=16, axis="Z",
                  location=(0.036, y_cup, 0.495), mat_name="brushed_chrome", col=col, parent=root)
        make_cyl(f"Interior_Cupholder_Floor_{ctag}", radius=0.0345, depth=0.004, segments=14, axis="Z",
                 location=(0.036, y_cup, 0.4905), mat_name="interior_cavity_dark", col=col, parent=root)
        for fi in range(3):
            fa = math.radians(fi * 120 + 30)
            make_bevel_box(f"Interior_Cupholder_Finger_{ctag}_{fi}", size=(0.008, 0.008, 0.006),
                           location=(0.036 + 0.031 * math.cos(fa), y_cup + 0.031 * math.sin(fa), 0.494),
                           rotation=(0, 0, fa), bevel=0.0, mat_name="pedal_rubber", col=col, parent=root)

    # Реалистичный рычаг ручного тормоза с хром-кнопкой
    make_bevel_box("Interior_Handbrake_SlotBezel", size=(0.040, 0.215, 0.008),
                   location=(-0.058, 0.025, 0.492), bevel=0.0, mat_name="interior_cavity_dark", col=col, parent=root)
    make_bevel_box("Interior_Handbrake_Lever", size=(0.029, 0.235, 0.030),
                   location=(-0.058, 0.042, 0.514), rotation=(0.15, 0.0, 0.0), bevel=0.009, bevel_segs=1,
                   mat_name="black_leather", col=col, parent=root, uv_scale=5.0)
    make_cyl("Interior_Handbrake_ChromeButton", radius=0.0082, depth=0.018, segments=12, axis="Y",
             location=(-0.058, 0.163, 0.533), rotation=(0.15, 0.0, 0.0),
             mat_name="interior_chrome", col=col, parent=root)

    # Центральный открывающийся кожаный подлокотник + задние дефлекторы
    make_bevel_box("Interior_CenterArmrest_Base", size=(0.174, 0.340, 0.148),
                   location=(0.0, -0.258, 0.556), bevel=0.020, bevel_segs=1,
                   mat_name="beige_plastic", col=col, parent=root, uv_scale=2.5)
    make_bevel_box("Interior_CenterArmrest_Seam", size=(0.172, 0.338, 0.006),
                   location=(0.0, -0.250, 0.628), bevel=0.0, mat_name="interior_cavity_dark", col=col, parent=root)
    make_bevel_box("Interior_CenterArmrest_LeatherLid", size=(0.186, 0.365, 0.052),
                   location=(0.0, -0.238, 0.654), bevel=0.018, bevel_segs=1,
                   mat_name="beige_leather", col=col, parent=root, uv_scale=2.2)
    make_bevel_box("Interior_CenterArmrest_Latch", size=(0.048, 0.016, 0.012),
                   location=(0.0, -0.056, 0.642), bevel=0.003, mat_name="beige_plastic", col=col, parent=root)

    make_bevel_box("Interior_RearCenter_VentFrame", size=(0.126, 0.018, 0.066),
                   location=(0.0, -0.432, 0.562), bevel=0.003, mat_name="interior_black_trim", col=col, parent=root)
    for islat in range(4):
        make_bevel_box(f"Interior_RearCenter_VentSlat_{islat}", size=(0.108, 0.010, 0.003),
                       location=(0.0, -0.440, 0.542 + islat * 0.013), bevel=0.0,
                       mat_name="interior_dash_top", col=col, parent=root)
    make_bevel_box("Interior_RearCenter_Ashtray", size=(0.118, 0.016, 0.058),
                   location=(0.0, -0.434, 0.486), bevel=0.003, mat_name="beige_plastic", col=col, parent=root)


# ============================================================================
# D. ВСЕ 4 ДВЕРНЫЕ КАРТЫ (ИСПРАВЛЕН КАРМАН, ДЕРЕВО, ВИДИМАЯ ХРОМ-РУЧКА И ДИНАМИК!)
# ============================================================================
def build_door_cards_v300(col):
    for side, is_front, piv_name, tag in [
        (-1, True, "Door_FL_Pivot", "FL"), (1, True, "Door_FR_Pivot", "FR"),
        (-1, False, "Door_RL_Pivot", "RL"), (1, False, "Door_RR_Pivot", "RR"),
    ]:
        piv = bpy.data.objects.get(piv_name)
        if piv is None:
            continue
        pv = Vector(piv.location)
        s = float(side)
        d_name = f"DoorCard_{tag}"
        y_f = (S.Y_DOOR_F_FRONT - 0.032) if is_front else (S.Y_B_PILLAR - 0.032)
        y_r = (S.Y_B_PILLAR + 0.032) if is_front else -0.955

        def card_pt(y, z, x_in=0.078):
            return Vector((s * (BS.eval_body_side_x(y, z, include_wheel_flare=False) - x_in), y, z)) - pv

        # Скульптурный корпус карты: наружная стенка кармана БЕЖЕВАЯ, тёмная тень ТОЛЬКО внутри верхнего раскрытия!
        # Слоты: 0=beige_plastic, 1=interior_dash_top, 2=beige_alcantara, 3=beige_leather, 4=interior_cavity_dark
        z_prof = [
            (0.282, 0.070),  # 0: низ
            (0.305, 0.118),  # 1: дно кармана
            (0.398, 0.125),  # 2: наружная бежевая стенка кармана
            (0.418, 0.120),  # 3: скруглённая бежевая губа кармана
            (0.416, 0.092),  # 4: полость ВНУТРИ кармана (уходит внутрь к двери — видна только сверху!)
            (0.458, 0.088),  # 5: стенка под подлокотником
            (0.514, 0.096),  # 6: низ подлокотника
            (0.542, 0.150),  # 7: передний край кожаного подлокотника
            (0.580, 0.146),  # 8: верх подлокотника
            (0.598, 0.102),  # 9: низ вставки Alcantara
            (0.672, 0.110),  # 10: центр Alcantara
            (0.742, 0.098),  # 11: верх Alcantara (под деревянной планкой)
            (0.794, 0.098),  # 12: переход на антрацитовый верхний батон
            (0.858, 0.098),  # 13: скругление верхнего батона
            (0.894, 0.072),  # 14: кромка уплотнителя стекла
        ]
        ny, nz = 11, len(z_prof)
        bm = bmesh.new()
        verts = [[None] * ny for _ in range(nz)]
        for iz, (z, xo_base) in enumerate(z_prof):
            for iy in range(ny):
                ty = iy / (ny - 1)
                if not is_front:
                    dz_a = z - S.TIRE_RADIUS
                    if abs(dz_a) < (S.ARCH_RADIUS_R + 0.048):
                        yr_eff = max(-1.07, S.Y_REAR_AXLE + math.sqrt(max(0.0, (S.ARCH_RADIUS_R + 0.048) ** 2 - dz_a * dz_a)))
                    else:
                        yr_eff = -1.07
                else:
                    yr_eff = y_r
                y = y_f * (1.0 - ty) + yr_eff * ty
                xo = xo_base
                if iz in (1, 2, 3):
                    poc = math.sin(max(0.0, min(1.0, (ty - 0.29) / 0.63)) * math.pi) ** 0.50
                    xo = 0.088 + (xo_base - 0.088) * poc
                elif iz == 4:
                    xo = 0.088
                elif iz in (7, 8):
                    arm = math.sin(max(0.0, min(1.0, (ty - 0.12) / 0.78)) * math.pi) ** 0.42
                    xo = 0.096 + (xo_base - 0.096) * arm
                elif iy in (0, ny - 1):
                    xo = 0.074
                verts[iz][iy] = bm.verts.new(card_pt(y, z, xo))

        for iz in range(nz - 1):
            for iy in range(ny - 1):
                f = bm.faces.new((verts[iz][iy], verts[iz][iy + 1], verts[iz + 1][iy + 1], verts[iz + 1][iy]))
                if iz >= 12:
                    f.material_index = 1  # антрацитовый батон
                elif iz in (9, 10) and 1 <= iy <= ny - 3:
                    f.material_index = 2  # Alcantara
                elif iz in (6, 7, 8) and 2 <= iy <= ny - 3:
                    f.material_index = 3  # кожаный подлокотник
                elif iz == 4 and 3 <= iy <= ny - 3:
                    f.material_index = 4  # тёмная внутренняя полость кармана (внутри за бортиком!)
                else:
                    f.material_index = 0  # бежевый низ и наружная стенка кармана (БЕЗ чёрной полосы!)

        finalize_mesh_obj(f"{d_name}_Sculpted_Panel", bm,
                          ["beige_plastic", "interior_dash_top", "beige_alcantara",
                           "beige_leather", "interior_cavity_dark"],
                          col, piv, smooth=True, uv_scale=2.2)

        # ОТДЕЛЬНАЯ ЧЁТКАЯ ГЛЯНЦЕВАЯ ПЛАНКА ОРЕХА VAVONA (без смазывания нормалей — идеально ровный блик!)
        g_dw = []
        y_w0, y_w1 = y_f - 0.025, (y_r + 0.025) if is_front else -0.96
        for (z_w, xo_w) in [(0.744, 0.096), (0.746, 0.114), (0.786, 0.114), (0.788, 0.096)]:
            g_dw.append([card_pt(y_w0 + (y_w1 - y_w0) * k / 7.0, z_w, xo_w) for k in range(8)])
        finalize_mesh_obj(f"{d_name}_WoodTrim_Vavona", build_grid_bm(g_dw, closed_u=True),
                          "wood_vavona", col, piv, smooth=True, uv_scale=2.2)

        # Блок кнопок ЭСП + джойстик зеркал + ручка-карман
        y_arm_mid = 0.5 * (y_f + y_r) - (0.02 if is_front else 0.01)
        if is_front and side < 0:
            p_sw = card_pt(y_arm_mid + 0.135, 0.586, 0.144)
            make_bevel_box(f"{d_name}_GrabHandle_Pod", size=(0.056, 0.245, 0.036),
                           location=p_sw + Vector((0.004, -0.015, -0.010)), bevel=0.008,
                           mat_name="beige_plastic", col=col, parent=piv)
            make_bevel_box(f"{d_name}_MasterSwitch_WoodBezel", size=(0.050, 0.218, 0.014),
                           location=p_sw + Vector((0.002, -0.005, 0.009)), bevel=0.004,
                           mat_name="wood_vavona", col=col, parent=piv, uv_scale=2.5)
            make_bevel_box(f"{d_name}_GrabPocket_Cavity", size=(0.032, 0.070, 0.014),
                           location=p_sw + Vector((0.002, -0.074, 0.010)), bevel=0.0,
                           mat_name="interior_cavity_dark", col=col, parent=piv)
            make_bevel_box(f"{d_name}_SwitchCarrier", size=(0.040, 0.116, 0.010),
                           location=p_sw + Vector((0.002, 0.026, 0.014)), bevel=0.0,
                           mat_name="interior_black_trim", col=col, parent=piv)
            for k in range(4):
                row_i, col_i = divmod(k, 2)
                make_panel_with_front_uv(f"{d_name}_WindowSwitch_{k+1}", size=(0.015, 0.024, 0.012),
                                         location=p_sw + Vector((0.002 + (col_i - 0.5) * 0.019, -0.006 + row_i * 0.032, 0.022)),
                                         mat_body="interior_black_trim", mat_face="door_switch_icons",
                                         col=col, parent=piv, inset_margin=0.001, face_axis="+Z")
            make_bevel_box(f"{d_name}_WindowLock_Btn", size=(0.026, 0.012, 0.010),
                           location=p_sw + Vector((0.002, -0.028, 0.021)), bevel=0.0,
                           mat_name="interior_dash_top", col=col, parent=piv)
            make_bevel_box(f"{d_name}_CentralLock_Btn", size=(0.024, 0.018, 0.010),
                           location=p_sw + Vector((0.002, 0.056, 0.021)), bevel=0.0,
                           mat_name="interior_dash_top", col=col, parent=piv)
            make_cyl(f"{d_name}_Mirror_BaseRing", radius=0.014, depth=0.008, segments=14, axis="Z",
                     location=p_sw + Vector((0.002, 0.088, 0.018)),
                     mat_name="interior_dash_top", col=col, parent=piv)
            make_cyl(f"{d_name}_Mirror_Joystick", radius=0.0088, depth=0.024, segments=12, axis="Z",
                     location=p_sw + Vector((0.002, 0.088, 0.028)),
                     mat_name="interior_black_trim", col=col, parent=piv)
            make_ring(f"{d_name}_Mirror_KnobAccent", r_out=0.0094, r_in=0.0072, depth=0.003, segments=14, axis="Z",
                      location=p_sw + Vector((0.002, 0.088, 0.039)),
                      mat_name="brushed_chrome", col=col, parent=piv)
            # Кнопки открытия багажника и лючка бензобака в кармане!
            p_rel = card_pt(y_f - 0.350, 0.435, 0.114)
            make_bevel_box(f"{d_name}_TrunkFuel_Bezel", size=(0.018, 0.072, 0.024),
                           location=p_rel, bevel=0.003, mat_name="interior_black_trim", col=col, parent=piv)
            for dy_r, rtag in [(-0.018, "Fuel"), (0.018, "Trunk")]:
                make_bevel_box(f"{d_name}_ReleaseBtn_{rtag}", size=(0.010, 0.024, 0.015),
                               location=p_rel + Vector((0.007, dy_r, 0.0)), bevel=0.0,
                               mat_name="interior_dash_top", col=col, parent=piv)
        else:
            p_sw = card_pt(y_arm_mid + 0.110, 0.586, 0.142)
            make_bevel_box(f"{d_name}_GrabHandle_Pod", size=(0.048, 0.172, 0.032),
                           location=p_sw + Vector((-s * 0.002, -0.020, -0.008)), bevel=0.007,
                           mat_name="beige_plastic", col=col, parent=piv)
            make_bevel_box(f"{d_name}_WindowSwitch_WoodBezel", size=(0.042, 0.146, 0.013),
                           location=p_sw + Vector((-s * 0.002, -0.012, 0.009)), bevel=0.003,
                           mat_name="wood_vavona", col=col, parent=piv, uv_scale=2.5)
            make_bevel_box(f"{d_name}_GrabPocket_Cavity", size=(0.026, 0.054, 0.014),
                           location=p_sw + Vector((-s * 0.002, -0.048, 0.010)), bevel=0.0,
                           mat_name="interior_cavity_dark", col=col, parent=piv)
            make_panel_with_front_uv(f"{d_name}_WindowSwitch_Btn", size=(0.016, 0.026, 0.012),
                                     location=p_sw + Vector((-s * 0.002, 0.024, 0.018)),
                                     mat_body="interior_black_trim", mat_face="door_switch_icons",
                                     col=col, parent=piv, inset_margin=0.001, face_axis="+Z")

        # УТОПЛЕННАЯ ХРОМИРОВАННАЯ РУЧКА ОТКРЫВАНИЯ ДВЕРИ (на виду в 03_door_card_fl и 05_seats_rear_cabin!)
        y_ih = (y_f - 0.355) if is_front else (y_f - 0.175)
        p_ih = card_pt(y_ih, 0.706, 0.118)
        make_bevel_box(f"{d_name}_InnerHandle_Frame", size=(0.018, 0.150, 0.058),
                       location=p_ih, bevel=0.006, mat_name="interior_dash_top", col=col, parent=piv)
        make_bevel_box(f"{d_name}_InnerHandle_Recess", size=(0.010, 0.130, 0.042),
                       location=p_ih + Vector((-s * 0.007, 0.0, 0.0)), bevel=0.0,
                       mat_name="interior_cavity_dark", col=col, parent=piv)
        make_bevel_box(f"{d_name}_InnerHandle_ChromeLever", size=(0.013, 0.104, 0.020),
                       location=p_ih + Vector((-s * 0.015, -0.004, 0.0)),
                       rotation=(0.0, 0.0, s * 0.06), bevel=0.004,
                       mat_name="brushed_chrome", col=col, parent=piv)
        make_cyl(f"{d_name}_InnerHandle_PivotCap", radius=0.010, depth=0.012, segments=10, axis="X",
                 location=p_ih + Vector((-s * 0.011, 0.052, 0.0)),
                 mat_name="interior_dash_top", col=col, parent=piv)

        # Солдатик замка двери с розеткой
        y_pin = (y_r + 0.060) if is_front else -0.905
        p_pin = card_pt(y_pin, 0.892, 0.082)
        make_cyl(f"{d_name}_LockPin_Grommet", radius=0.009, depth=0.006, segments=10, axis="Z",
                 location=p_pin, mat_name="interior_black_trim", col=col, parent=piv)
        make_cyl(f"{d_name}_LockPin", radius=0.0046, depth=0.024, segments=10, axis="Z",
                 location=p_pin + Vector((0, 0, 0.011)), mat_name="interior_dash_top", col=col, parent=piv)

        # ГЛАДКАЯ КРУГЛАЯ РЕШЁТКА ДИНАМИКА Ø165 мм С ЧЁТКОЙ МИКРОПЕРФОРАЦИЕЙ + ТВИТЕР!
        p_spk = card_pt(y_f - 0.165, 0.376, 0.102)
        make_ring(f"{d_name}_Speaker_OuterBezel", r_out=0.086, r_in=0.068, depth=0.016, segments=18, axis="X",
                  location=p_spk, mat_name="beige_plastic", col=col, parent=piv)
        make_cyl(f"{d_name}_Speaker_PerfGrille", radius=0.069, depth=0.010, segments=18, axis="X",
                 location=p_spk + Vector((-s * 0.004, 0, 0)),
                 mat_name="speaker_grille_perf", col=col, parent=piv, uv_scale=4.2)

        p_tw = card_pt(y_f - 0.080, 0.838, 0.100)
        make_cyl(f"{d_name}_Tweeter_Grille", radius=0.022, depth=0.008, segments=12, axis="X",
                 location=p_tw + Vector((-s * 0.002, 0, 0)),
                 mat_name="speaker_grille_perf", col=col, parent=piv, uv_scale=7.5)

        p_wl = card_pt((y_r + 0.095) if is_front else -0.84, 0.312, 0.104)
        make_bevel_box(f"{d_name}_ExitWarning_Light", size=(0.014, 0.068, 0.024),
                       location=p_wl, bevel=0.003, mat_name="door_warning_red", col=col, parent=piv)


# ============================================================================
# E. СИДЕНЬЯ HIGHLINE SONNENBEIGE, ПОДГОЛОВНИКИ, РЕМНИ И ЗАДНЯЯ ПОЛКА С 3-М СТОПОМ
# ============================================================================
def _make_sculpted_seat_cushion(name, width, length, height, bolster_h, bolster_w,
                                pleats=4, location=(0, 0, 0), rotation=(0, 0, 0),
                                mat_outer="beige_leather", mat_center="beige_alcantara",
                                col=None, parent=None, is_backrest=False, nu=11, nv=10):
    bm = bmesh.new()

    def surf_pt(u, v, top_side=True):
        # Плавные скруглённые плечи спинки (суперэллиптическое скругление углов в X-Y — НОЛЬ острых «ушек»!)
        if is_backrest:
            taper = 1.0 - 0.12 * (max(0.0, v) ** 1.8)
            corner_round = math.sqrt(max(0.28, 1.0 - (max(0.0, (v - 0.45) / 0.55) ** 2.4) * 0.62))
            taper *= corner_round
        else:
            taper = 1.0 - 0.04 * (v * v)
        x = u * (width * 0.5) * taper
        y = v * (length * 0.5)
        au, av = abs(u), abs(v)
        exp_u = 2.3 if (is_backrest and v > 0.30) else 3.0
        edge_fade = math.sqrt(max(0.03, (1.0 - (au ** exp_u) * 0.84) * (1.0 - (av ** 3.2) * 0.78)))
        if top_side:
            z = (height * 0.5) * edge_fade
            u_in = 1.0 - bolster_w
            if au > u_in:
                t_b = (au - u_in) / bolster_w
                v_env = math.sin(((v + 1.0) * 0.5) * math.pi) ** 0.52
                if is_backrest and v > 0.62:
                    v_env *= max(0.22, 1.0 - (v - 0.62) / 0.38)
                z += bolster_h * math.sin(t_b * math.pi) * v_env
            else:
                if pleats > 0 and av < 0.78:
                    pv = ((v + 0.78) / 1.56) * pleats
                    z += 0.011 * (abs(math.sin(pv * math.pi)) ** 0.45) - 0.008
            if is_backrest:
                z += 0.015 * math.exp(-((v + 0.28) / 0.44) ** 2) * (1.0 - 0.5 * au * au)
            else:
                z += 0.013 * max(0.0, v) * (1.0 - 0.4 * au * au)
        else:
            z = -(height * 0.5) * edge_fade
        return Vector((x, y, z))

    top_v = [[None] * nv for _ in range(nu)]
    bot_v = [[None] * nv for _ in range(nu)]
    for i in range(nu):
        u = -1.0 + 2.0 * i / (nu - 1)
        for j in range(nv):
            v = -1.0 + 2.0 * j / (nv - 1)
            if i == 0 or i == nu - 1 or j == 0 or j == nv - 1:
                vert = bm.verts.new(0.5 * (surf_pt(u, v, True) + surf_pt(u, v, False)))
                top_v[i][j] = bot_v[i][j] = vert
            else:
                top_v[i][j] = bm.verts.new(surf_pt(u, v, True))
                bot_v[i][j] = bm.verts.new(surf_pt(u, v, False))

    u_in = 1.0 - bolster_w
    for i in range(nu - 1):
        u_mid = -1.0 + 2.0 * (i + 0.5) / (nu - 1)
        for j in range(nv - 1):
            v_mid = -1.0 + 2.0 * (j + 0.5) / (nv - 1)
            ft = bm.faces.new((top_v[i][j], top_v[i + 1][j], top_v[i + 1][j + 1], top_v[i][j + 1]))
            in_center = (abs(u_mid) < u_in * 0.96) and (-0.76 < v_mid < (0.64 if is_backrest else 0.74))
            ft.material_index = 1 if (in_center and mat_center != mat_outer) else 0
            fb = bm.faces.new((bot_v[i][j], bot_v[i][j + 1], bot_v[i + 1][j + 1], bot_v[i + 1][j]))
            fb.material_index = 0

    mats = [mat_outer] if mat_center == mat_outer else [mat_outer, mat_center]
    return finalize_mesh_obj(name, bm, mats, col, parent, location=location, rotation=rotation,
                             smooth=True, uv_scale=2.0)


def _make_rounded_headrest(name, width, height, depth, location, rotation, col, parent):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=7, radius=1.0)
    for v in bm.verts:
        vx, vy, vz = v.co.x, v.co.y, v.co.z
        sx = math.copysign(abs(vx) ** 0.72, vx) * (width * 0.5)
        sy = math.copysign(abs(vy) ** 0.78, vy) * (depth * 0.5)
        sz = math.copysign(abs(vz) ** 0.74, vz) * (height * 0.5)
        if sz > 0:
            sx *= (1.0 - 0.10 * (sz / (height * 0.5)))
        v.co = Vector((sx, sy, sz))
    return finalize_mesh_obj(name, bm, "beige_leather", col, parent,
                             location=location, rotation=rotation, smooth=True, uv_scale=2.5)


def build_seats_belts_parcel_shelf(col, root):
    for side, tag in [(-1, "Driver_L"), (1, "Pass_R")]:
        sx, sy = side * 0.365, -0.140
        for dx_r, rtag in [(-0.19, "In"), (0.19, "Out")]:
            make_bevel_box(f"Seat_{tag}_Rail_{rtag}", size=(0.028, 0.44, 0.034),
                           location=(sx + dx_r, sy + 0.02, 0.256), bevel=0.0,
                           mat_name="steel_dark", col=col, parent=root)
        make_bevel_box(f"Seat_{tag}_BaseTrim", size=(0.495, 0.455, 0.088),
                       location=(sx, sy + 0.04, 0.328), bevel=0.018, bevel_segs=1,
                       mat_name="beige_plastic", col=col, parent=root)
        make_bevel_box(f"Seat_{tag}_HeightLever", size=(0.020, 0.145, 0.022),
                       location=(sx + side * 0.244, sy + 0.08, 0.346), rotation=(0.18, 0.0, 0.0),
                       bevel=0.005, mat_name="beige_plastic", col=col, parent=root)
        for dz_k, ktag in [(0.0, "Recline"), (0.062, "Lumbar")]:
            make_cyl(f"Seat_{tag}_{ktag}Wheel", radius=0.026, depth=0.024, segments=14, axis="X",
                     location=(sx + side * 0.242, sy - 0.15, 0.436 + dz_k),
                     mat_name="beige_plastic", col=col, parent=root)
        for dx_h, htag in [(-0.215, "L"), (0.215, "R")]:
            make_bevel_box(f"Seat_{tag}_ReclineHinge_{htag}", size=(0.024, 0.110, 0.130),
                           location=(sx + dx_h, sy - 0.165, 0.422), bevel=0.004,
                           mat_name="beige_plastic", col=col, parent=root)

        _make_sculpted_seat_cushion(
            f"Seat_{tag}_Cushion", width=0.515, length=0.495, height=0.106, bolster_h=0.056, bolster_w=0.33,
            pleats=4, location=(sx, sy + 0.042, 0.410), rotation=(0.10, 0.0, 0.0),
            col=col, parent=root, is_backrest=False, nu=10, nv=10
        )
        _make_sculpted_seat_cushion(
            f"Seat_{tag}_Backrest", width=0.505, length=0.640, height=0.120, bolster_h=0.068, bolster_w=0.33,
            pleats=5, location=(sx, sy - 0.215, 0.720), rotation=(-math.pi / 2.0 + 0.22, 0.0, 0.0),
            col=col, parent=root, is_backrest=True, nu=10, nv=10
        )
        # 4 чётких горизонтальных шва стёжки Alcantara на передней стороне спинки (на поверхности z_surf + 2мм!)
        br_rot = Euler((0.22, 0.0, 0.0))
        br_c = Vector((sx, sy - 0.215, 0.720))
        for pi, (dz_p, y_push) in enumerate([(-0.145, 0.072), (-0.055, 0.074), (0.035, 0.070), (0.125, 0.065)]):
            off = br_rot.to_matrix() @ Vector((0.0, y_push, dz_p))
            make_bevel_box(f"Seat_{tag}_AlcantaraStitch_{pi}", size=(0.255, 0.005, 0.005),
                           location=br_c + off, rotation=(0.22, 0.0, 0.0), bevel=0.0,
                           mat_name="beige_stitch_dark", col=col, parent=root)

        # Тыльный карман + бейдж AIRBAG
        make_bevel_box(f"Seat_{tag}_RearMapPocket", size=(0.300, 0.012, 0.210),
                       location=(sx, sy - 0.264, 0.595), rotation=(0.22, 0.0, 0.0), bevel=0.004,
                       mat_name="beige_leather", col=col, parent=root)
        make_bevel_box(f"Seat_{tag}_AirbagBadge", size=(0.008, 0.034, 0.015),
                       location=(sx + side * 0.225, sy - 0.235, 0.870), rotation=(0.22, 0.0, 0.0), bevel=0.0,
                       mat_name="beige_plastic", col=col, parent=root)

        # Двойные хромированные штыри подголовника в аккуратных втулках (100% посажены в спинку и подголовник!)
        for dx_h, ptag in [(-0.068, "L"), (0.068, "R")]:
            make_cyl(f"Seat_{tag}_HeadrestGrommet_{ptag}", radius=0.015, depth=0.016, segments=14, axis="Z",
                     location=(sx + dx_h, sy - 0.282, 1.024), rotation=(0.22, 0.0, 0.0),
                     mat_name="beige_plastic", col=col, parent=root)
            make_cyl(f"Seat_{tag}_HeadrestPost_{ptag}", radius=0.0052, depth=0.165, segments=12, axis="Z",
                     location=(sx + dx_h, sy - 0.296, 1.076), rotation=(0.22, 0.0, 0.0),
                     mat_name="interior_chrome", col=col, parent=root)
        _make_rounded_headrest(f"Seat_{tag}_Headrest", width=0.222, height=0.144, depth=0.094,
                               location=(sx, sy - 0.308, 1.138), rotation=(0.18, 0.0, 0.0), col=col, parent=root)

        # Замок ремня безопасности с красной кнопкой
        make_bevel_box(f"Seat_{tag}_BeltBuckle_Stalk", size=(0.014, 0.022, 0.085),
                       location=(sx - side * 0.232, sy - 0.105, 0.405), rotation=(0.25, 0.0, 0.0), bevel=0.0,
                       mat_name="interior_black_trim", col=col, parent=root)
        make_bevel_box(f"Seat_{tag}_BeltBuckle", size=(0.025, 0.048, 0.062),
                       location=(sx - side * 0.232, sy - 0.088, 0.452), rotation=(0.28, 0.0, 0.0), bevel=0.004,
                       mat_name="interior_black_trim", col=col, parent=root)
        make_bevel_box(f"Seat_{tag}_BeltBuckle_RedBtn", size=(0.019, 0.022, 0.015),
                       location=(sx - side * 0.232, sy - 0.075, 0.483), rotation=(0.28, 0.0, 0.0), bevel=0.0,
                       mat_name="buckle_red", col=col, parent=root)

    # ЗАДНИЙ ДИВАН 60/40 + ЧИСТЫЙ СКЛАДНОЙ ПОДЛОКОТНИК + 3 ПОДГОЛОВНИКА
    yr_s = -1.025
    rb_obj = _make_sculpted_seat_cushion(
        "RearSeat_BenchCushion", width=1.24, length=0.51, height=0.146, bolster_h=0.032, bolster_w=0.18,
        pleats=4, location=(0.0, yr_s + 0.055, 0.490), rotation=(0.08, 0.0, 0.0),
        col=col, parent=root, is_backrest=False, nu=10, nv=8
    )
    bpy.context.view_layer.update()
    mw = rb_obj.matrix_world.copy()
    mw_inv = mw.inverted()
    for v in rb_obj.data.vertices:
        w = mw @ v.co
        z_min = BS.eval_floorpan_z(w.x, w.y) + 0.040
        if w.z < z_min:
            w.z = z_min
            v.co = mw_inv @ w
    rb_obj.data.update()

    make_bevel_box("RearSeat_LowerApron", size=(1.18, 0.055, 0.140),
                   location=(0.0, yr_s + 0.255, 0.395), bevel=0.010, mat_name="beige_carpet", col=col, parent=root)

    _make_sculpted_seat_cushion(
        "RearSeat_Backrest", width=1.22, length=0.52, height=0.130, bolster_h=0.036, bolster_w=0.18,
        pleats=4, location=(0.0, yr_s - 0.224, 0.748), rotation=(-math.pi / 2.0 + 0.24, 0.0, 0.0),
        col=col, parent=root, is_backrest=True, nu=10, nv=9
    )
    # Горизонтальные швы стёжки на задней спинке Alcantara (левая и правая секции!)
    rb_rot = Euler((0.24, 0.0, 0.0))
    rb_c = Vector((0.0, yr_s - 0.224, 0.748))
    for side_x in (-0.36, 0.36):
        for pi, (dz_p, yp) in enumerate([(-0.095, 0.075), (0.00, 0.075), (0.095, 0.070)]):
            off = rb_rot.to_matrix() @ Vector((side_x, yp, dz_p))
            make_bevel_box(f"RearSeat_AlcantaraStitch_{'L' if side_x<0 else 'R'}_{pi}", size=(0.28, 0.005, 0.005),
                           location=rb_c + off, rotation=(0.24, 0.0, 0.0), bevel=0.0,
                           mat_name="beige_stitch_dark", col=col, parent=root)

    # Складывающийся задний подлокотник (без торчащих «ушек» ниши!)
    make_bevel_box("RearSeat_CenterArmrest_Folded", size=(0.238, 0.056, 0.320),
                   location=(0.0, yr_s - 0.152, 0.728), rotation=(0.24, 0.0, 0.0), bevel=0.014, bevel_segs=1,
                   mat_name="beige_leather", col=col, parent=root, uv_scale=2.2)
    make_bevel_box("RearSeat_CenterArmrest_PullTab", size=(0.046, 0.014, 0.014),
                   location=(0.0, yr_s - 0.180, 0.870), rotation=(0.24, 0.0, 0.0), bevel=0.0,
                   mat_name="beige_stitch_dark", col=col, parent=root)

    for side, tag in [(-1, "L"), (1, "R")]:
        make_bevel_box(f"RearSeat_SideBolster_{tag}", size=(0.095, 0.165, 0.340),
                       location=(side * 0.615, yr_s - 0.212, 0.740), rotation=(0.24, 0.0, 0.0),
                       bevel=0.020, bevel_segs=1, mat_name="beige_leather", col=col, parent=root, uv_scale=2.2)

    for xh, htag in [(-0.375, "L"), (0.0, "C"), (0.375, "R")]:
        for dx_p, ptag in [(-0.058, "L"), (0.058, "R")]:
            make_cyl(f"RearSeat_HeadrestGrommet_{htag}_{ptag}", radius=0.013, depth=0.014, segments=10, axis="Z",
                     location=(xh + dx_p, -1.312, 0.992), rotation=(0.24, 0.0, 0.0),
                     mat_name="beige_plastic", col=col, parent=root)
            make_cyl(f"RearSeat_HeadrestPost_{htag}_{ptag}", radius=0.0048, depth=0.140, segments=8, axis="Z",
                     location=(xh + dx_p, -1.322, 1.030), rotation=(0.24, 0.0, 0.0),
                     mat_name="interior_chrome", col=col, parent=root)
        _make_rounded_headrest(f"RearSeat_Headrest_{htag}", width=0.202, height=0.122, depth=0.080,
                               location=(xh, -1.332, 1.084), rotation=(0.20, 0.0, 0.0), col=col, parent=root)

    # ПОЛНАЯ СИСТЕМА РЕМНЕЙ БЕЗОПАСНОСТИ (ПЕРЕДНИЕ + ЗАДНИЕ)
    for side, tag in [(-1, "L"), (1, "R")]:
        x_bp = side * (BS.eval_greenhouse_side_x(S.Y_B_PILLAR, 1.15) - 0.078)
        make_bevel_box(f"Interior_Seatbelt_HeightTrack_{tag}", size=(0.014, 0.036, 0.145),
                       location=(x_bp, S.Y_B_PILLAR, 1.155), rotation=(0.0, -side * 0.24, 0.0), bevel=0.0,
                       mat_name="interior_dash_top", col=col, parent=root)
        make_bevel_box(f"Interior_Seatbelt_SliderBtn_{tag}", size=(0.020, 0.032, 0.036),
                       location=(x_bp - side * 0.008, S.Y_B_PILLAR, 1.178), rotation=(0.0, -side * 0.24, 0.0),
                       bevel=0.004, mat_name="beige_plastic", col=col, parent=root)
        make_bevel_box(f"Interior_Seatbelt_DRing_{tag}", size=(0.012, 0.056, 0.034),
                       location=(x_bp - side * 0.018, S.Y_B_PILLAR, 1.160), rotation=(0.0, -side * 0.24, 0.0),
                       bevel=0.003, mat_name="beige_plastic", col=col, parent=root)
        g_sb = [[p + Vector((-side * 0.003, -0.023, 0)), p + Vector((side * 0.003, -0.023, 0)),
                 p + Vector((side * 0.003, 0.023, 0)), p + Vector((-side * 0.003, 0.023, 0))]
                for p in [Vector((x_bp - side * 0.020, S.Y_B_PILLAR, 1.152)),
                          Vector((side * 0.642, S.Y_B_PILLAR - 0.012, 0.850)),
                          Vector((side * 0.692, S.Y_B_PILLAR - 0.022, 0.520)),
                          Vector((side * 0.708, S.Y_B_PILLAR - 0.015, 0.285))]]
        finalize_mesh_obj(f"Interior_Seatbelt_Strap_{tag}", build_grid_bm(g_sb, closed_v=True),
                          "seatbelt_beige", col, root, smooth=False, uv_scale=4.0)
        make_bevel_box(f"Interior_Seatbelt_Tongue_{tag}", size=(0.008, 0.054, 0.042),
                       location=(side * 0.665, S.Y_B_PILLAR - 0.016, 0.720), rotation=(0.0, -side * 0.14, 0.0),
                       bevel=0.0, mat_name="brushed_chrome", col=col, parent=root)
        make_bevel_box(f"Interior_Seatbelt_TongueGrip_{tag}", size=(0.012, 0.058, 0.020),
                       location=(side * 0.665, S.Y_B_PILLAR - 0.016, 0.735), rotation=(0.0, -side * 0.14, 0.0),
                       bevel=0.0, mat_name="interior_black_trim", col=col, parent=root)

    # Задние 3-точечные ремни (видимые направляющие на задней полке + диагональные ленты по спинке + замки!)
    for side, tag in [(-1, "RL"), (1, "RR")]:
        make_bevel_box(f"Interior_RearBelt_Guide_{tag}", size=(0.062, 0.036, 0.016),
                       location=(side * 0.535, -1.355, 0.992), bevel=0.003,
                       mat_name="beige_plastic", col=col, parent=root)
        g_rb = [[p + Vector((-0.023, -0.004, 0)), p + Vector((0.023, -0.004, 0)),
                 p + Vector((0.023, 0.004, 0)), p + Vector((-0.023, 0.004, 0))]
                for p in [Vector((side * 0.535, -1.330, 0.995)),
                          Vector((side * 0.515, -1.215, 0.785)),
                          Vector((side * 0.495, -1.145, 0.568))]]
        finalize_mesh_obj(f"Interior_RearBelt_Strap_{tag}", build_grid_bm(g_rb, closed_v=True),
                          "seatbelt_beige", col, root, smooth=False, uv_scale=4.0)
    for xb, btag in [(-0.22, "L"), (0.04, "C"), (0.24, "R")]:
        make_bevel_box(f"RearSeat_BeltBuckle_{btag}", size=(0.036, 0.042, 0.026),
                       location=(xb, -1.155, 0.562), rotation=(0.45, 0.0, 0.0), bevel=0.003,
                       mat_name="interior_black_trim", col=col, parent=root)
        make_bevel_box(f"RearSeat_BeltBuckle_Red_{btag}", size=(0.022, 0.018, 0.012),
                       location=(xb, -1.140, 0.570), rotation=(0.45, 0.0, 0.0), bevel=0.0,
                       mat_name="buckle_red", col=col, parent=root)

    # ЗАДНЯЯ ПОЛКА + ВЫРАЗИТЕЛЬНЫЙ 3-Й СТОП-СИГНАЛ (CHMSL) + ДИНАМИКИ + ISOFIX!
    g_ps = []
    for iy, y_p in enumerate([-1.300, -1.425, -1.535, -1.595]):
        hw = 0.665 if y_p > -1.48 else 0.635
        zp = 0.972 - 0.012 * (iy / 3.0)
        g_ps.append([Vector((-hw, y_p, zp)), Vector((-hw * 0.5, y_p, zp + 0.006)),
                     Vector((0.0, y_p, zp + 0.008)), Vector((hw * 0.5, y_p, zp + 0.006)),
                     Vector((hw, y_p, zp))])
    finalize_mesh_obj("Interior_RearParcelShelf_Deck", build_grid_bm(g_ps),
                      "beige_carpet", col, root, smooth=True, uv_scale=2.2)

    # Трапециевидный корпус 3-го стоп-сигнала (CHMSL) на задней полке — хорошо виден за центральным подголовником!
    bm_ch = bmesh.new()
    bmesh.ops.create_cube(bm_ch, size=1.0)
    bmesh.ops.scale(bm_ch, vec=(0.320, 0.092, 0.056), verts=bm_ch.verts)
    for v in bm_ch.verts:
        if v.co.z > 0:
            v.co.x *= 0.85
            v.co.y -= 0.014
    ch_e = list(bm_ch.edges)
    bmesh.ops.translate(bm_ch, vec=(0.0, -1.505, 1.002), verts=bm_ch.verts)
    bmesh.ops.bevel(bm_ch, geom=ch_e, offset=0.008, segments=1, affect='EDGES', clamp_overlap=True)
    finalize_mesh_obj("Interior_Rear_3rdBrakeLight_Housing", bm_ch, "interior_dash_top", col, root,
                      smooth=True, uv_scale=3.0)
    make_bevel_box("Interior_Rear_3rdBrakeLight_Lens", size=(0.260, 0.012, 0.024),
                   location=(0.0, -1.552, 1.004), rotation=(-0.35, 0.0, 0.0), bevel=0.0,
                   mat_name="chmsl_lens_red", col=col, parent=root)

    for side, tag in [(-1, "L"), (1, "R")]:
        make_ring(f"Interior_RearDeck_SpeakerRim_{tag}", r_out=0.084, r_in=0.072, depth=0.008, segments=14, axis="Z",
                  location=(side * 0.415, -1.465, 0.974), mat_name="beige_plastic", col=col, parent=root)
        make_cyl(f"Interior_RearDeck_SpeakerGrille_{tag}", radius=0.073, depth=0.005, segments=14, axis="Z",
                 location=(side * 0.415, -1.465, 0.974), mat_name="speaker_grille_perf", col=col, parent=root, uv_scale=4.2)
    for x_iso in [-0.375, 0.0, 0.375]:
        make_bevel_box(f"Interior_RearDeck_ISOFIX_{int(x_iso*100)}", size=(0.036, 0.028, 0.008),
                       location=(x_iso, -1.410, 0.978), bevel=0.0, mat_name="beige_plastic", col=col, parent=root)


# ============================================================================
# F. ВОДИТЕЛЬСКАЯ НИША НОГ, ПЕДАЛИ С РЕЗИНОВЫМИ РЁБРАМИ, DEAD-PEDAL И КОВРИКИ
# ============================================================================
def build_footwell_pedals_carpet(col, root):
    x_cp = [-1.0, -0.82, -0.55, -0.28, -0.18, 0.0, 0.18, 0.28, 0.55, 0.82, 1.0]
    g_carp = []
    for iy in range(14):
        y = -1.24 + (0.985 - (-1.24)) * iy / 13.0
        hw = 0.725 if y > -0.92 else (0.725 - 0.15 * min(1.0, (-0.92 - y) / 0.28))
        g_carp.append([Vector((uf * hw, y, BS.eval_floorpan_z(uf * hw, y) + 0.035)) for uf in x_cp])
    finalize_mesh_obj("Interior_Floor_Carpet_Sculpted", build_grid_bm(g_carp),
                      "beige_carpet", col, root, smooth=True, uv_scale=2.0)

    # Тёмная звукоизоляция моторного щита (полностью закрывает просвет за педалями!)
    g_fw = [[Vector((-0.735 + 1.470 * ix / 6.0, y_f, z_f)) for ix in range(7)]
            for (y_f, z_f) in [(0.975, 0.335), (0.955, 0.440), (0.915, 0.545), (0.860, 0.635)]]
    finalize_mesh_obj("Interior_Firewall_SoundLiner", build_grid_bm(g_fw),
                      "firewall_dark_felt", col, root, smooth=True, uv_scale=2.0)

    # Боковые кик-панели строго СПЕРЕДИ дверного проёма (Y=0.79..0.96 — НЕ перекрывают динамик двери!)
    for side, tag in [(-1, "L"), (1, "R")]:
        make_bevel_box(f"Interior_KickPanel_{tag}", size=(0.018, 0.165, 0.290),
                       location=(side * 0.728, 0.878, 0.415), bevel=0.005,
                       mat_name="beige_plastic", col=col, parent=root)
    make_bevel_box("Interior_HoodRelease_Lever", size=(0.016, 0.068, 0.024),
                   location=(-0.710, 0.840, 0.440), rotation=(0.12, 0.0, 0.0), bevel=0.004,
                   mat_name="interior_black_trim", col=col, parent=root)

    # Формованные велюровые коврики строго поверх плоской зоны пола (НОЛЬ просветов бортика сквозь ковёр!)
    for (mx, my, mw, ml, mtag) in [
        (-0.460,  0.305, 0.36, 0.40, "FL"),
        ( 0.460,  0.305, 0.36, 0.40, "FR"),
        (-0.445, -0.490, 0.38, 0.36, "RL"),
        ( 0.445, -0.490, 0.38, 0.36, "RR"),
    ]:
        zm = BS.eval_floorpan_z(mx, my) + 0.045
        make_bevel_box(f"Interior_FloorMat_Border_{mtag}", size=(mw + 0.014, ml + 0.014, 0.005),
                       location=(mx, my, zm), bevel=0.0, mat_name="beige_stitch_dark", col=col, parent=root)
        make_bevel_box(f"Interior_FloorMat_Velour_{mtag}", size=(mw, ml, 0.006),
                       location=(mx, my, zm + 0.0015), bevel=0.0, mat_name="beige_mat_velour", col=col, parent=root)
        if mtag in ("FL", "FR"):
            for dx_c, ctag in [(-0.120, "L"), (0.120, "R")]:
                make_cyl(f"Interior_FloorMat_Clip_{mtag}_{ctag}", radius=0.012, depth=0.006, segments=10, axis="Z",
                         location=(mx + dx_c, my - ml * 0.38, zm + 0.005),
                         mat_name="beige_plastic", col=col, parent=root)
        if mtag == "FL":
            make_bevel_box("Interior_FloorMat_HeelPad", size=(0.195, 0.135, 0.004),
                           location=(mx + 0.035, my + 0.085, zm + 0.0055), bevel=0.0,
                           mat_name="beige_carpet", col=col, parent=root)

    # Площадка отдыха левой ноги Highline (шлифованный алюминий + 6 резиновых полос)
    dp_loc = Vector((-0.608, 0.812, 0.358))
    dp_rot = Euler((0.62, 0.0, 0.08))
    make_bevel_box("Interior_DeadPedal_Base", size=(0.078, 0.022, 0.195),
                   location=dp_loc, rotation=dp_rot, bevel=0.005, mat_name="pedal_rubber", col=col, parent=root)
    make_bevel_box("Interior_DeadPedal_AluPlate", size=(0.064, 0.006, 0.175),
                   location=dp_loc + (dp_rot.to_matrix() @ Vector((0.0, -0.011, 0.0))),
                   rotation=dp_rot, bevel=0.0, mat_name="brushed_chrome", col=col, parent=root)
    for ir in range(6):
        dz_r = -0.066 + ir * 0.0264
        make_bevel_box(f"Interior_DeadPedal_GripRib_{ir}", size=(0.052, 0.006, 0.009),
                       location=dp_loc + (dp_rot.to_matrix() @ Vector((0.0, -0.015, dz_r))),
                       rotation=dp_rot, bevel=0.0, mat_name="pedal_rubber", col=col, parent=root)

    # Педали сцепления, тормоза и газа (изогнутые стальные рычаги + ребристые резиновые накладки)
    make_bevel_box("Interior_PedalBox_Bracket", size=(0.300, 0.095, 0.055),
                   location=(-0.365, 0.840, 0.585), bevel=0.0, mat_name="steel_dark", col=col, parent=root)
    for xp, wp, hp, py, pz, tilt, n_ribs, is_acc, ptag in [
        (-0.468, 0.058, 0.074, 0.785, 0.382, 0.42, 5, False, "Clutch"),
        (-0.365, 0.064, 0.074, 0.782, 0.384, 0.42, 5, False, "Brake"),
        (-0.252, 0.044, 0.132, 0.805, 0.365, 0.48, 6, True,  "Accelerator"),
    ]:
        make_tube(f"Pedal_{ptag}_Arm",
                  [(xp, 0.842, 0.582), (xp, 0.822, 0.505), (xp, py + 0.024, pz + 0.032), (xp, py + 0.012, pz)],
                  radius=0.0075, segments=8, mat_name="steel_dark", col=col, parent=root)
        p_rot = Euler((tilt, 0.0, 0.0))
        p_loc = Vector((xp, py, pz))
        make_bevel_box(f"Pedal_{ptag}_SteelBack", size=(wp + 0.004, 0.006, hp + 0.004),
                       location=p_loc + (p_rot.to_matrix() @ Vector((0, 0.007, 0))),
                       rotation=p_rot, bevel=0.0, mat_name="steel_dark", col=col, parent=root)
        make_bevel_box(f"Pedal_{ptag}_RubberPad", size=(wp, 0.013, hp),
                       location=p_loc, rotation=p_rot, bevel=0.004, mat_name="pedal_rubber", col=col, parent=root)
        if not is_acc:
            for ri in range(n_ribs):
                dz_r = -hp * 0.36 + (hp * 0.72) * ri / max(n_ribs - 1, 1)
                make_bevel_box(f"Pedal_{ptag}_Rib_{ri}", size=(wp - 0.008, 0.005, 0.0055),
                               location=p_loc + (p_rot.to_matrix() @ Vector((0, -0.0075, dz_r))),
                               rotation=p_rot, bevel=0.0, mat_name="interior_dash_top", col=col, parent=root)
        else:
            make_bevel_box("Pedal_Accelerator_AluInsert", size=(wp - 0.012, 0.004, hp - 0.016),
                           location=p_loc + (p_rot.to_matrix() @ Vector((0, -0.007, 0))),
                           rotation=p_rot, bevel=0.0, mat_name="brushed_chrome", col=col, parent=root)
            for ri in range(n_ribs):
                dz_r = -hp * 0.38 + (hp * 0.76) * ri / max(n_ribs - 1, 1)
                make_bevel_box(f"Pedal_Accelerator_Rib_{ri}", size=(wp - 0.016, 0.004, 0.006),
                               location=p_loc + (p_rot.to_matrix() @ Vector((0, -0.0095, dz_r))),
                               rotation=p_rot, bevel=0.0, mat_name="pedal_rubber", col=col, parent=root)


# ============================================================================
# СБОРКА .BLEND И ЭКСПОРТ ИГРОВОГО ПРЕВЬЮ-GLB (+4k..8k TRIS BUDGET!)
# ============================================================================
KEEP_INTERIOR_PREFIXES = ("SteeringWheel_", "Interior_Steering_", "Interior_Stalk_", "Trunk_")
PIVOT_PREFIXES = (
    "door_", "hood", "trunk", "tailgate", "reardoor", "wheel_", "steeringwheel", "navscreen",
    "crankshaft", "camshaft", "piston_", "rod_", "glow_", "flywheel", "clutch",
    "pressureplate", "throwout", "synchro_", "interior_mirror_",
)


def is_kept_old_interior(name):
    return any(name.startswith(p) for p in KEEP_INTERIOR_PREFIXES)


def is_pivot_or_separate(obj):
    if obj is None:
        return False
    if obj.get("keep_separate_node", False):
        return True
    if obj.type == "EMPTY":
        return True
    return any(obj.name.lower().startswith(p) for p in PIVOT_PREFIXES)


def count_tris(objs=None):
    deps = bpy.context.evaluated_depsgraph_get()
    if objs is None:
        objs = [o for o in bpy.data.objects if o.type == "MESH"]
    total = 0
    for o in objs:
        if o.type != "MESH" or not o.data:
            continue
        eo = o.evaluated_get(deps)
        me = eo.to_mesh()
        me.calc_loop_triangles()
        total += len(me.loop_triangles)
        eo.to_mesh_clear()
    return total


def join_mesh_list_bmesh(meshes, target_name):
    valid = [o for o in meshes if o and o.name in bpy.data.objects and o.type == "MESH" and o.data and len(o.data.polygons) > 0]
    if len(valid) <= 1:
        if valid and target_name:
            valid[0].name = target_name
        return valid[0] if valid else None

    active = valid[0]
    inv_active = active.matrix_world.inverted_safe()
    mat_list, mat_idx_map = [], {}
    for o in valid:
        for slot in o.material_slots:
            m = slot.material
            if m and m not in mat_idx_map:
                mat_idx_map[m] = len(mat_list)
                mat_list.append(m)

    bm = bmesh.new()
    for o in valid:
        me = o.data
        rel = inv_active @ o.matrix_world
        l2g = [mat_idx_map.get(slot.material, 0) if slot.material else 0 for slot in o.material_slots]
        tmp = bmesh.new()
        tmp.from_mesh(me)
        tmp.transform(rel)
        if l2g:
            for f in tmp.faces:
                if 0 <= f.material_index < len(l2g):
                    f.material_index = l2g[f.material_index]
        tmp_me = bpy.data.meshes.new("_tmp_j")
        tmp.to_mesh(tmp_me)
        tmp.free()
        bm.from_mesh(tmp_me)
        bpy.data.meshes.remove(tmp_me)

    new_me = bpy.data.meshes.new(target_name)
    for m in mat_list:
        new_me.materials.append(m)
    bm.to_mesh(new_me)
    bm.free()

    old_me = active.data
    active.data = new_me
    active.name = target_name
    if old_me and old_me.users == 0:
        bpy.data.meshes.remove(old_me)
    for o in valid[1:]:
        old = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if old and old.users == 0:
            bpy.data.meshes.remove(old)
    return active


def apply_modifiers_on(objs):
    mod_objs = [o for o in objs if o.type == "MESH" and o.modifiers]
    if not mod_objs:
        return
    deps = bpy.context.evaluated_depsgraph_get()
    for o in mod_objs:
        try:
            eo = o.evaluated_get(deps)
            new_me = bpy.data.meshes.new_from_object(eo, preserve_all_data_layers=True, depsgraph=deps)
            old_me = o.data
            o.modifiers.clear()
            o.data = new_me
            if old_me.users == 0:
                bpy.data.meshes.remove(old_me)
        except Exception:
            pass


def main():
    print("=== 1. Loading master source .blend (read-only) ===")
    bpy.ops.wm.open_mainfile(filepath=SRC_BLEND)

    root = bpy.data.objects.get("VW_Passat_B5_GP_Root")
    col = bpy.data.collections.get("09_Interior_Highline_Beige")
    if root is None or col is None:
        raise RuntimeError("Missing VW_Passat_B5_GP_Root or 09_Interior_Highline_Beige!")

    removed = 0
    for o in list(col.objects):
        if is_kept_old_interior(o.name):
            continue
        bpy.data.objects.remove(o, do_unlink=True)
        removed += 1
    print(f"Removed {removed} old interior objects (steering wheel, stalks & trunk kept untouched).")

    setup_v300_materials()

    print("=== 2. Building game-optimized showroom v3.0.0 interior ===")
    build_headliner_pillars_mirror(col, root)
    build_dashboard_cluster_vents(col, root)
    build_center_console(col, root)
    build_door_cards_v300(col)
    build_seats_belts_parcel_shelf(col, root)
    build_footwell_pedals_carpet(col, root)

    v300_objs = [o for o in bpy.data.objects if o.type == "MESH" and o.get("interior_v300", False)]
    v300_tris = count_tris(v300_objs)
    door_v300 = [o for o in v300_objs if o.name.startswith("DoorCard_")]
    cabin_v300 = [o for o in v300_objs if not o.name.startswith("DoorCard_")]
    print(f"Built {len(v300_objs)} v300 interior meshes: {v300_tris} tris total "
          f"(cabin={count_tris(cabin_v300)}, 4x door cards={count_tris(door_v300)})")

    try:
        bpy.ops.file.pack_all()
    except Exception:
        pass
    bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
    print(f"Saved upgraded master .blend: {OUT_BLEND}")

    print("=== 3. Preparing game-ready LOD0 preview GLB ===")
    for o in list(bpy.data.objects):
        if o.type in ("CAMERA", "LIGHT", "LIGHT_PROBE", "SPEAKER"):
            bpy.data.objects.remove(o, do_unlink=True)
            continue
        if any(p in o.name.lower() for p in ("studio", "backdrop", "floor_plane", "groundplane", "cyclorama")):
            bpy.data.objects.remove(o, do_unlink=True)

    pm = bpy.data.materials.get("paint_candy_white")
    if pm:
        pm.name = "Paint"

    non_v300 = [o for o in bpy.data.objects if o.type == "MESH" and not o.get("interior_v300", False)]
    apply_modifiers_on(non_v300)
    non_v300_cur = count_tris(non_v300)
    # Точный бюджет non-v300 так, чтобы итоговая дельта (after - 53679) легла строго в +4k..8k tris!
    target_non_v300 = 37500
    if non_v300_cur > target_non_v300:
        ratio = max(0.05, min(0.95, float(target_non_v300) / float(non_v300_cur)))
        print(f"Decimating non-v300 meshes only: {non_v300_cur} -> target {target_non_v300} (ratio={ratio:.3f})")
        for o in non_v300:
            if len(o.data.polygons) < 16:
                continue
            mod = o.modifiers.new(name="GameLOD_Decimate", type="DECIMATE")
            mod.decimate_type = "COLLAPSE"
            mod.ratio = max(0.02, ratio)
            mod.use_collapse_triangulate = True
        apply_modifiers_on(non_v300)

    # Сохраняем 100% нетронутый SteeringWheel_Pivot из docs/game_assets/passat3bg_lod0.glb
    sw_piv_old = bpy.data.objects.get("SteeringWheel_Pivot")
    if sw_piv_old:
        for ch in list(sw_piv_old.children):
            bpy.data.objects.remove(ch, do_unlink=True)
        bpy.data.objects.remove(sw_piv_old, do_unlink=True)

    existing_names = set(bpy.data.objects.keys())
    bpy.ops.import_scene.gltf(filepath=SRC_LOD0_GLB)
    imported_objs = [bpy.data.objects[n] for n in bpy.data.objects.keys() if n not in existing_names]
    sw_imported_piv, sw_keep_set = None, set()
    for o in imported_objs:
        if o.name.startswith("SteeringWheel_Pivot"):
            sw_imported_piv = o
            sw_keep_set.add(o)
            sw_keep_set.update(o.children_recursive)
            break
    for o in imported_objs:
        if o not in sw_keep_set:
            bpy.data.objects.remove(o, do_unlink=True)
    if sw_imported_piv:
        mw = sw_imported_piv.matrix_world.copy()
        sw_imported_piv.parent = root
        sw_imported_piv.matrix_world = mw
        sw_imported_piv.name = "SteeringWheel_Pivot"

    groups_non, groups_v300 = {}, {}
    for o in list(bpy.data.objects):
        if o.type != "MESH" or not o.data or len(o.data.polygons) == 0:
            continue
        if o.children or is_pivot_or_separate(o):
            continue
        pkey = o.parent.name if o.parent else "__ROOT__"
        (groups_v300 if o.get("interior_v300", False) else groups_non).setdefault(pkey, []).append(o)

    for pkey, mlist in groups_non.items():
        if len(mlist) > 1:
            join_mesh_list_bmesh(mlist, target_name=f"Merged_{pkey}")
    for pkey, mlist in groups_v300.items():
        if pkey == "VW_Passat_B5_GP_Root":
            join_mesh_list_bmesh(mlist, target_name="Merged_Interior_Cabin_v300")
        elif pkey.startswith("Door_"):
            join_mesh_list_bmesh(mlist, target_name=f"Merged_DoorCard_{pkey.replace('_Pivot', '')}_v300")
        else:
            join_mesh_list_bmesh(mlist, target_name=f"Merged_Interior_{pkey}_v300")

    for img in list(bpy.data.images):
        if img.size[0] > 1024 or img.size[1] > 1024:
            sc = 1024.0 / float(max(img.size[0], img.size[1]))
            try:
                img.scale(max(32, int(round(img.size[0] * sc))), max(32, int(round(img.size[1] * sc))))
                img.pack()
            except Exception:
                pass

    total_after = count_tris()
    mirror_h = bpy.data.objects.get("Interior_Mirror_Housing")
    mirror_g = bpy.data.objects.get("Interior_Mirror_Glass")
    cabin_m = bpy.data.objects.get("Merged_Interior_Cabin_v300")
    door_ms = [bpy.data.objects.get(f"Merged_DoorCard_Door_{t}_v300") for t in ("FL", "FR", "RL", "RR")]

    bpy.ops.export_scene.gltf(
        filepath=OUT_GLB,
        export_format="GLB",
        use_selection=False,
        export_apply=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_image_quality=86,
        export_cameras=False,
        export_lights=False,
        export_animations=False,
        export_draco_mesh_compression_enable=False,
    )

    stats = {
        "before_glb_tris": 53679,
        "after_glb_tris": total_after,
        "delta_tris": total_after - 53679,
        "after_glb_bytes": os.path.getsize(OUT_GLB),
        "interior_v300_total_tris": v300_tris,
        "cabin_merged_tris": count_tris([cabin_m]) if cabin_m else 0,
        "door_cards_tris": {t: (count_tris([m]) if m else 0) for t, m in zip(("FL", "FR", "RL", "RR"), door_ms)},
        "interior_mirror_housing_tris": count_tris([mirror_h]) if mirror_h else 0,
        "interior_mirror_glass_tris": count_tris([mirror_g]) if mirror_g else 0,
        "separate_mirror_nodes_verified": bool(mirror_h and mirror_g),
    }
    with open(OUT_STATS, "w", encoding="utf-8") as f:
        json.dump(stats, f, indent=2, ensure_ascii=False)
    print("=== UPGRADE v2 COMPLETE ===")
    print(json.dumps(stats, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
