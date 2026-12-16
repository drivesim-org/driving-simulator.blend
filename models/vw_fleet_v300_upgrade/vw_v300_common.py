# -*- coding: utf-8 -*-
"""
Общая библиотека геометрии, PBR-материалов (с истинными RGB tangent-space нормалями)
и интеллектуальной оптимизации LOD0 (~28k–31.5k tris) для апгрейда линейки VW v3.0.0.
"""
import math
import os
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

UPGRADE_DIR = os.path.dirname(os.path.abspath(__file__))
TEX_V300_DIR = os.path.join(UPGRADE_DIR, "textures")

_MAT_CACHE = {}


def clear_mat_cache():
    _MAT_CACHE.clear()


def tag_v300(obj, separate_node=False, group="v300"):
    obj["v300_hero"] = True
    obj["v300_group"] = group
    if separate_node:
        obj["keep_separate_node"] = True
    return obj


def set_smooth_polys(mesh, smooth=True):
    for p in mesh.polygons:
        p.use_smooth = smooth


def assign_box_uv(mesh, scale=2.5):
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


def build_pbr_mat(name, base_color=(0.7, 0.7, 0.7, 1.0), metallic=0.0, roughness=0.5,
                  coat=0.0, coat_rough=0.04, sheen=0.0, alpha=1.0, specular=0.5,
                  emission_color=None, emission_strength=0.0,
                  tex_file=None, normal_file=None, normal_strength=0.28,
                  uv_tile=1.0, use_tex_emission=False, force_rebuild=True):
    """Создаёт или полностью пересобирает чистый glTF-совместимый PBR-материал (БЕЗ ShaderNodeBump!)."""
    mat = bpy.data.materials.get(name)
    if mat is not None and not force_rebuild:
        _MAT_CACHE[name] = mat
        return mat
    if mat is None:
        mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (420, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (120, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    bsdf.inputs["Base Color"].default_value = base_color
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Alpha"].default_value = alpha
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = specular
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

    mapping = None
    if (tex_file or normal_file) and abs(uv_tile - 1.0) > 1e-4:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        tc.location = (-680, 0)
        mapping = nt.nodes.new("ShaderNodeMapping")
        mapping.location = (-500, 0)
        mapping.inputs["Scale"].default_value = (uv_tile, uv_tile, uv_tile)
        nt.links.new(tc.outputs["UV"], mapping.inputs["Vector"])

    if tex_file:
        img = _load_v300_img(tex_file, colorspace="sRGB")
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = img
        tex.location = (-260, 180)
        if mapping:
            nt.links.new(mapping.outputs["Vector"], tex.inputs["Vector"])
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        if use_tex_emission and "Emission Color" in bsdf.inputs:
            nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])

    if normal_file:
        img_n = _load_v300_img(normal_file, colorspace="Non-Color")
        ntex = nt.nodes.new("ShaderNodeTexImage")
        ntex.image = img_n
        ntex.location = (-260, -160)
        if mapping:
            nt.links.new(mapping.outputs["Vector"], ntex.inputs["Vector"])
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.space = "TANGENT"
        nmap.inputs["Strength"].default_value = normal_strength
        nmap.location = (-40, -160)
        nt.links.new(ntex.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    if alpha < 0.99:
        if hasattr(mat, "surface_render_method"):
            mat.surface_render_method = "BLENDED"
        mat.use_backface_culling = False
    else:
        if hasattr(mat, "surface_render_method"):
            mat.surface_render_method = "DITHERED"

    _MAT_CACHE[name] = mat
    return mat


def get_mat(name):
    if name in _MAT_CACHE and _MAT_CACHE[name].name in bpy.data.materials:
        return _MAT_CACHE[name]
    m = bpy.data.materials.get(name)
    if m is not None:
        _MAT_CACHE[name] = m
        return m
    return build_pbr_mat(name)


def purge_broken_bump_nodes():
    """Удаляет любые унаследованные ShaderNodeBump и серые NORMAL_MAP на ВСЕХ материалах сцены!"""
    for mat in list(bpy.data.materials):
        if not (mat.use_nodes and mat.node_tree):
            continue
        nt = mat.node_tree
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if not bsdf:
            continue
        # Отключаем любые ShaderNodeBump (при экспорте в glTF они дают мусор/камуфляж!)
        n_inp = bsdf.inputs.get("Normal")
        if n_inp and n_inp.is_linked:
            src = n_inp.links[0].from_node
            if src.type == "BUMP":
                nt.links.remove(n_inp.links[0])
            elif src.type == "NORMAL_MAP":
                c_inp = src.inputs.get("Color")
                if c_inp and c_inp.is_linked:
                    tex = c_inp.links[0].from_node
                    if tex.type == "TEX_IMAGE" and tex.image and "bump" in tex.image.name.lower():
                        nt.links.remove(n_inp.links[0])


def setup_v300_materials(car_tag):
    """
    Настраивает и пересобирает все ключевые материалы экстерьера и интерьера v3.0.0.
    Гарантирует: 0 серых bump-карт в NORMAL_MAP, все нормали истинные RGB tangent-space!
    """
    clear_mat_cache()
    purge_broken_bump_nodes()

    # Переименовываем кузовную краску в стандартное имя Paint (как в docs/game_assets/)
    pm_old = bpy.data.materials.get("paint_candy_white")
    if pm_old and "Paint" not in bpy.data.materials:
        pm_old.name = "Paint"

    # --- ЭКСТЕРЬЕР ---
    build_pbr_mat("Paint", base_color=(0.92, 0.925, 0.915, 1.0), metallic=0.03, roughness=0.11,
                  coat=1.0, coat_rough=0.025, specular=0.62)
    build_pbr_mat("paint_white_inner", base_color=(0.86, 0.865, 0.855, 1.0), metallic=0.02, roughness=0.28,
                  coat=0.35, coat_rough=0.09)
    build_pbr_mat("chrome", base_color=(0.95, 0.96, 0.98, 1.0), metallic=1.0, roughness=0.045, coat=0.25)
    build_pbr_mat("brushed_chrome", base_color=(0.80, 0.82, 0.85, 1.0), metallic=0.92, roughness=0.22)
    build_pbr_mat("mirror_chrome", base_color=(0.98, 0.985, 0.99, 1.0), metallic=1.0, roughness=0.015)
    build_pbr_mat("headlight_crystal_chrome", base_color=(0.95, 0.965, 0.99, 1.0), metallic=1.0, roughness=0.035)
    build_pbr_mat("headlight_dark_chrome", base_color=(0.14, 0.15, 0.17, 1.0), metallic=0.88, roughness=0.14, coat=0.45)
    build_pbr_mat("glass_headlight", base_color=(0.92, 0.95, 1.0, 1.0), metallic=0.0, roughness=0.015,
                  alpha=0.11, coat=1.0, coat_rough=0.008, specular=1.0)
    build_pbr_mat("amber_bulb", base_color=(0.98, 0.46, 0.02, 1.0), metallic=0.12, roughness=0.10, coat=0.85,
                  emission_color=(1.0, 0.48, 0.03, 1.0), emission_strength=0.65)
    build_pbr_mat("gloss_black", base_color=(0.016, 0.017, 0.020, 1.0), metallic=0.04, roughness=0.07,
                  coat=0.95, coat_rough=0.02)
    build_pbr_mat("trim_black_matte", base_color=(0.030, 0.032, 0.036, 1.0), metallic=0.0, roughness=0.58)
    build_pbr_mat("rubber_black", base_color=(0.022, 0.023, 0.026, 1.0), metallic=0.0, roughness=0.76)
    build_pbr_mat("tire_rubber", base_color=(0.024, 0.025, 0.028, 1.0), metallic=0.0, roughness=0.74, specular=0.40)
    build_pbr_mat("alloy_silver", base_color=(0.79, 0.81, 0.84, 1.0), metallic=0.93, roughness=0.16,
                  coat=0.55, coat_rough=0.05)
    build_pbr_mat("alloy_pocket_dark", base_color=(0.18, 0.19, 0.21, 1.0), metallic=0.72, roughness=0.35)
    build_pbr_mat("brake_caliper", base_color=(0.46, 0.47, 0.49, 1.0), metallic=0.78, roughness=0.38)
    build_pbr_mat("caliper_zinc", base_color=(0.50, 0.51, 0.53, 1.0), metallic=0.80, roughness=0.35)
    build_pbr_mat("exhaust_steel", base_color=(0.76, 0.77, 0.80, 1.0), metallic=0.96, roughness=0.18)
    build_pbr_mat("exhaust_inner", base_color=(0.02, 0.02, 0.022, 1.0), metallic=0.1, roughness=0.88)

    # Задние фонари — ИСТИННАЯ RGB карта нормалей призмы (0 серого шума!)
    build_pbr_mat("taillight_red", base_color=(0.64, 0.010, 0.014, 1.0), metallic=0.0, roughness=0.035,
                  alpha=0.72, coat=1.0, coat_rough=0.012, specular=1.0,
                  emission_color=(0.62, 0.008, 0.008, 1.0), emission_strength=0.22,
                  normal_file="taillight_prism_normal_v300.png", normal_strength=0.18, uv_tile=3.0)
    build_pbr_mat("taillight_reflector_red", base_color=(0.78, 0.014, 0.018, 1.0), metallic=0.28, roughness=0.18,
                  coat=0.80, coat_rough=0.04,
                  emission_color=(0.68, 0.010, 0.010, 1.0), emission_strength=0.25,
                  normal_file="taillight_prism_normal_v300.png", normal_strength=0.35, uv_tile=3.5)
    build_pbr_mat("taillight_smoked", base_color=(0.15, 0.145, 0.145, 1.0), metallic=0.06, roughness=0.045,
                  alpha=0.52, coat=1.0, coat_rough=0.015, specular=1.0,
                  normal_file="taillight_prism_normal_v300.png", normal_strength=0.20, uv_tile=3.0)
    build_pbr_mat("taillight_clear", base_color=(0.86, 0.89, 0.93, 1.0), metallic=0.04, roughness=0.035,
                  alpha=0.34, coat=1.0, coat_rough=0.012, specular=1.0,
                  normal_file="taillight_prism_normal_v300.png", normal_strength=0.18, uv_tile=3.0)

    # Номерные знаки — чёткие немецкие номера D | WOB + истинная RGB карта нормалей штамповки!
    plate_map = {
        "golf4v": ("plate_golf4v_v300.png", "plate_golf4v_normal_v300.png"),
        "bora":   ("plate_bora_v300.png",   "plate_bora_normal_v300.png"),
        "polo3":  ("plate_polo3_v300.png",  "plate_polo3_normal_v300.png"),
    }
    p_col, p_norm = plate_map[car_tag]
    build_pbr_mat("license_plate", base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.14, roughness=0.26,
                  coat=0.35, coat_rough=0.10, tex_file=p_col, normal_file=p_norm, normal_strength=0.32)

    # --- ИНТЕРЬЕР V3.0.0 (ГЛУБОКИЙ VW ANTHRACITE + ИСТИННЫЕ RGB НОРМАЛИ!) ---
    build_pbr_mat("interior_dash_top", base_color=(0.042, 0.045, 0.050, 1.0), metallic=0.0, roughness=0.54,
                  normal_file="dash_grain_normal_v300.png", normal_strength=0.20, uv_tile=5.0)
    build_pbr_mat("interior_grey_plastic", base_color=(0.088, 0.092, 0.100, 1.0), metallic=0.0, roughness=0.52,
                  normal_file="dash_grain_normal_v300.png", normal_strength=0.16, uv_tile=5.0)
    build_pbr_mat("interior_light_grey", base_color=(0.56, 0.57, 0.59, 1.0), metallic=0.0, roughness=0.62)
    build_pbr_mat("headliner_grey", base_color=(0.66, 0.67, 0.68, 1.0), metallic=0.0, roughness=0.90, sheen=0.25)
    build_pbr_mat("dome_lens_white", base_color=(0.94, 0.93, 0.89, 1.0), metallic=0.0, roughness=0.24,
                  emission_color=(1.0, 0.95, 0.86, 1.0), emission_strength=0.35)
    build_pbr_mat("carpet_anthracite", base_color=(0.055, 0.058, 0.064, 1.0), metallic=0.0, roughness=0.94)
    build_pbr_mat("trunk_carpet", base_color=(0.075, 0.078, 0.084, 1.0), metallic=0.0, roughness=0.94)
    build_pbr_mat("seatbelt_black", base_color=(0.040, 0.042, 0.046, 1.0), metallic=0.0, roughness=0.72, sheen=0.20)
    build_pbr_mat("pedal_rubber", base_color=(0.026, 0.028, 0.031, 1.0), metallic=0.0, roughness=0.80)
    build_pbr_mat("steel_dark", base_color=(0.18, 0.19, 0.21, 1.0), metallic=0.85, roughness=0.34)
    build_pbr_mat("door_warning_red", base_color=(0.82, 0.03, 0.025, 1.0), metallic=0.0, roughness=0.14,
                  coat=0.85, emission_color=(0.92, 0.05, 0.03, 1.0), emission_strength=0.55)
    build_pbr_mat("red_backlight_led", base_color=(0.92, 0.08, 0.05, 1.0), metallic=0.0, roughness=0.25,
                  emission_color=(1.0, 0.10, 0.06, 1.0), emission_strength=1.15)
    build_pbr_mat("hazard_red_cap", base_color=(0.76, 0.04, 0.04, 1.0), metallic=0.0, roughness=0.24,
                  coat=0.40, emission_color=(0.85, 0.05, 0.04, 1.0), emission_strength=0.35)

    # Кожа и ткань кресел — ЧИСТЕЙШИЕ RGB tangent-space нормали (0 пятен/камуфляжа!)
    for m_leath in ("black_leather", "black_leather.001", "black_leather.002"):
        if m_leath == "black_leather" or m_leath in bpy.data.materials:
            build_pbr_mat(m_leath, base_color=(0.034, 0.036, 0.040, 1.0), metallic=0.0, roughness=0.38,
                          coat=0.14, coat_rough=0.26,
                          normal_file="leather_normal_v300.png", normal_strength=0.24, uv_tile=5.5)

    for m_sb in ("seat_bolster_dark", "seat_bolster_dark.001"):
        if m_sb == "seat_bolster_dark" or m_sb in bpy.data.materials:
            build_pbr_mat(m_sb, base_color=(0.058, 0.062, 0.068, 1.0), metallic=0.0, roughness=0.82, sheen=0.35,
                          normal_file="fabric_weave_normal_v300.png", normal_strength=0.22, uv_tile=6.5)

    build_pbr_mat("seat_center_fabric", base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.88, sheen=0.45,
                  tex_file="fabric_weave_v300.png", normal_file="fabric_weave_normal_v300.png",
                  normal_strength=0.26, uv_tile=7.0)

    # Декоративные накладки 1J: Golf IV Net Optik vs Bora Brushed Titanium
    build_pbr_mat("net_optik_trim", base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.48, roughness=0.26,
                  coat=0.60, coat_rough=0.08, tex_file="net_optik_v300.png", uv_tile=3.5)
    build_pbr_mat("bora_brushed_trim", base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.72, roughness=0.24,
                  coat=0.45, coat_rough=0.08, tex_file="bora_brushed_alu_v300.png", uv_tile=2.5)

    # Сетка динамиков (цвет + tangent-space нормаль перфорации!)
    build_pbr_mat("speaker_grille_v300", base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.15, roughness=0.52,
                  tex_file="speaker_grille_v300.png", normal_file="speaker_grille_normal_v300.png",
                  normal_strength=0.45, uv_tile=2.2)

    # Приборная панель, аудио, климат, переключатели и ручка КПП
    cluster_tex = {
        "golf4v": "cluster_golf4_v300.png",
        "bora":   "cluster_bora_v300.png",
        "polo3":  "cluster_polo6n2_v300.png",
    }[car_tag]
    build_pbr_mat("gauge_cluster", base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.18,
                  tex_file=cluster_tex, emission_strength=0.85, use_tex_emission=True)
    build_pbr_mat("gamma_radio", base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.26,
                  tex_file="gamma_cd_1j_v300.png", emission_strength=0.62, use_tex_emission=True)
    build_pbr_mat("climatronic_screen", base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.26,
                  tex_file="climatronic_1j_v300.png", emission_strength=0.68, use_tex_emission=True)
    build_pbr_mat("polo6n2_beta", base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.26,
                  tex_file="polo6n2_beta_v300.png", emission_strength=0.65, use_tex_emission=True)
    build_pbr_mat("polo6n2_hvac_rotary", base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.28,
                  tex_file="polo6n2_hvac_rotary_v300.png", emission_strength=0.58, use_tex_emission=True)
    build_pbr_mat("upper_switches_1j", base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.32,
                  tex_file="upper_switches_1j_v300.png", emission_strength=0.55, use_tex_emission=True)
    build_pbr_mat("headlight_switch_vw", base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.32,
                  tex_file="headlight_switch_vw_v300.png", emission_strength=0.52, use_tex_emission=True)
    build_pbr_mat("shifter_cap_5spd", base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.20, roughness=0.22,
                  coat=0.65, tex_file="shifter_cap_5spd_v300.png")
    build_pbr_mat("door_switches_vw", base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.32,
                  tex_file="door_switches_vw_v300.png", emission_strength=0.55, use_tex_emission=True)


# ============================================================================
# ГЕОМЕТРИЧЕСКИЕ ПРИМИТИВЫ V3.0.0 (ИГРОВОЙ БЮДЖЕТ, БЕЗ ЛИШНИХ ТРЕУГОЛЬНИКОВ!)
# ============================================================================
def finalize_mesh_obj(name, bm, mat_names, col, parent=None, location=(0, 0, 0),
                      rotation=(0, 0, 0), smooth=True, uv_scale=3.0,
                      separate_node=False, group="v300"):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    set_smooth_polys(mesh, smooth)
    if isinstance(mat_names, str):
        mat_names = [mat_names]
    for mn in mat_names:
        mesh.materials.append(get_mat(mn))
    if uv_scale is not None:
        assign_box_uv(mesh, scale=uv_scale)
    obj = bpy.data.objects.new(name, mesh)
    obj.location = location
    obj.rotation_euler = rotation
    col.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return tag_v300(obj, separate_node=separate_node, group=group)


def make_bevel_box(name, size, location=(0, 0, 0), rotation=(0, 0, 0),
                   bevel=0.0, bevel_segs=1, mat_name="trim_black_matte",
                   col=None, parent=None, smooth=True, uv_scale=3.0,
                   separate_node=False, group="v300"):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    use_bev = bevel > 0.0022 and min(size) >= 0.0075
    if use_bev:
        max_b = min(size) * 0.42
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=min(bevel, max_b),
                        segments=bevel_segs, affect="EDGES", clamp_overlap=True)
    return finalize_mesh_obj(name, bm, mat_name, col, parent, location, rotation,
                             smooth=(smooth and use_bev), uv_scale=uv_scale,
                             separate_node=separate_node, group=group)


def make_panel_with_front_uv(name, size, location=(0, 0, 0), rotation=(0, 0, 0),
                             mat_body="interior_dash_top", mat_face="gamma_radio",
                             col=None, parent=None, inset_margin=0.0012,
                             face_axis="-Y", separate_node=False, group="v300"):
    """Панель с точным [0..1]x[0..1] UV-наложением на лицевой грани (-Y, +Z или +-X)."""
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
    elif face_axis in ("+X", "-X"):
        hy, hz = sy * 0.5 - inset_margin, sz * 0.5 - inset_margin
        fx = (sx * 0.5 + 0.0008) * (1.0 if face_axis == "+X" else -1.0)
        if face_axis == "+X":
            verts = (bm.verts.new((fx, -hy, -hz)), bm.verts.new((fx, hy, -hz)),
                     bm.verts.new((fx, hy, hz)), bm.verts.new((fx, -hy, hz)))
        else:
            verts = (bm.verts.new((fx, hy, -hz)), bm.verts.new((fx, -hy, -hz)),
                     bm.verts.new((fx, -hy, hz)), bm.verts.new((fx, hy, hz)))
        qf = bm.faces.new(verts)
        qf.material_index = 1

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(get_mat(mat_body))
    mesh.materials.append(get_mat(mat_face))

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
            elif face_axis == "+Z":
                x0, x1 = min(c.x for c in coords), max(c.x for c in coords)
                y0, y1 = min(c.y for c in coords), max(c.y for c in coords)
                for li, c in zip(poly.loop_indices, coords):
                    uv_layer[li].uv = ((c.x - x0) / max(x1 - x0, 1e-6), (c.y - y0) / max(y1 - y0, 1e-6))
            else:
                y0, y1 = min(c.y for c in coords), max(c.y for c in coords)
                z0, z1 = min(c.z for c in coords), max(c.z for c in coords)
                for li, c in zip(poly.loop_indices, coords):
                    uv_layer[li].uv = ((c.y - y0) / max(y1 - y0, 1e-6), (c.z - z0) / max(z1 - z0, 1e-6))

    obj = bpy.data.objects.new(name, mesh)
    obj.location = location
    obj.rotation_euler = rotation
    col.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return tag_v300(obj, separate_node=separate_node, group=group)


def make_cyl(name, radius, depth, segments=16, axis="Z", location=(0, 0, 0),
             rotation=(0, 0, 0), bevel=0.0, mat_name="chrome", col=None, parent=None,
             uv_scale=4.0, separate_node=False, group="v300"):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segments,
                          radius1=radius, radius2=radius, depth=depth)
    if bevel > 0.0022 and radius >= 0.011:
        cap_edges = [e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-4]
        bmesh.ops.bevel(bm, geom=cap_edges, offset=min(bevel, radius * 0.35, depth * 0.35),
                        segments=1, affect="EDGES", clamp_overlap=True)
    if axis == "X":
        bmesh.ops.rotate(bm, matrix=Matrix.Rotation(math.pi * 0.5, 3, "Y"), verts=bm.verts)
    elif axis == "Y":
        bmesh.ops.rotate(bm, matrix=Matrix.Rotation(math.pi * 0.5, 3, "X"), verts=bm.verts)
    return finalize_mesh_obj(name, bm, mat_name, col, parent, location, rotation,
                             smooth=True, uv_scale=uv_scale, separate_node=separate_node, group=group)


def make_ring(name, r_out, r_in, depth, segments=24, axis="Y", location=(0, 0, 0),
              rotation=(0, 0, 0), mat_name="chrome", col=None, parent=None,
              separate_node=False, group="v300"):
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
        bmesh.ops.rotate(bm, matrix=Matrix.Rotation(math.pi * 0.5, 3, "Y"), verts=bm.verts)
    elif axis == "Y":
        bmesh.ops.rotate(bm, matrix=Matrix.Rotation(math.pi * 0.5, 3, "X"), verts=bm.verts)
    return finalize_mesh_obj(name, bm, mat_name, col, parent, location, rotation,
                             smooth=True, uv_scale=5.0, separate_node=separate_node, group=group)


def make_tube(name, points, radius=0.007, segments=8, closed=False,
              mat_name="trim_black_matte", col=None, parent=None,
              separate_node=False, group="v300"):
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
                             uv_scale=6.0, separate_node=separate_node, group=group)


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


def make_slatted_vent(name, width, height, depth, location, rotation=(0, 0, 0),
                      n_slats=5, n_vert=3, illuminated_bora=False,
                      mat_frame="trim_black_matte", col=None, parent=None, group="v300"):
    """
    Настоящий 3D-дефлектор вентиляции с глубоким коробом, тонкими горизонтальными ламелями,
    вертикальными створками, ползунком и колёсиком (у Bora — с красной подсветкой иконок!).
    """
    rot_m = Euler(rotation).to_matrix()
    loc_v = Vector(location)

    def _add_part(tag, sz, local_off, mat_n, bev=0.0):
        return make_bevel_box(
            f"{name}_{tag}", size=sz,
            location=loc_v + (rot_m @ Vector(local_off)),
            rotation=rotation, bevel=bev, mat_name=mat_n,
            col=col, parent=parent, smooth=False, group=group
        )

    # Тёмная глубокая задняя стенка дефлектора + 4 тонкие рамки
    t = 0.005
    _add_part("Back", (width - t, 0.004, height - t), (0.0, depth * 0.42, 0.0), "exhaust_inner")
    _add_part("Top",  (width, depth, t), (0.0, 0.0, height * 0.5 - t * 0.5), mat_frame)
    _add_part("Bot",  (width, depth, t), (0.0, 0.0, -height * 0.5 + t * 0.5), mat_frame)
    _add_part("L",    (t, depth, height), (-width * 0.5 + t * 0.5, 0.0, 0.0), mat_frame)
    _add_part("R",    (t, depth, height), ( width * 0.5 - t * 0.5, 0.0, 0.0), mat_frame)

    # Горизонтальные ламели (чётко ловят блики и тени!)
    iw = width - 2.4 * t
    ih = height - 2.4 * t
    for i in range(n_slats):
        fz = -ih * 0.40 + (ih * 0.80) * i / max(n_slats - 1, 1)
        _add_part(f"Slat_{i}", (iw, depth * 0.60, 0.0024), (0.0, -depth * 0.14, fz),
                  "interior_grey_plastic" if illuminated_bora else "trim_black_matte")

    # Центральный бегунок направления потока + боковое колёсико заслонки
    _add_part("Tab", (0.011, 0.008, 0.013), (0.0, -depth * 0.44, 0.0), "interior_grey_plastic")
    if illuminated_bora:
        # Фирменный подсвеченный красный маркер на дефлекторах VW Bora!
        _add_part("BoraWheel", (0.008, 0.007, 0.024), (width * 0.42, -depth * 0.46, 0.0), "trim_black_matte")
        _add_part("BoraLED",   (0.004, 0.003, 0.008), (width * 0.42, -depth * 0.52, 0.015), "red_backlight_led")
        _add_part("BoraTrim",  (width + 0.004, 0.003, 0.003), (0.0, -depth * 0.50, height * 0.5), "bora_brushed_trim")


def make_vw_emblem_3d(prefix, radius, col, parent, face_sign=1.0, group="v300_ext"):
    """
    Чистейшая НЕДЕЦИМИРОВАННАЯ 3D-эмблема VW (хромированное кольцо + объёмные V и W на
    утопленной чёрной глянцевой подложке). Локальная ось +Y (face_sign=+1) или -Y (-1).
    """
    s = face_sign
    # Чёрная утопленная подложка
    make_cyl(f"{prefix}_Backing", radius=radius * 0.90, depth=0.010, segments=26, axis="Y",
             location=(0.0, -s * 0.003, 0.0), mat_name="gloss_black", col=col, parent=parent, group=group)
    # Блестящее внешнее хромированное кольцо
    make_ring(f"{prefix}_Ring", r_out=radius, r_in=radius * 0.87, depth=0.012, segments=28, axis="Y",
              location=(0.0, s * 0.002, 0.0), mat_name="chrome", col=col, parent=parent, group=group)
    # Чёткие 3D-штрихи "V" и "W" с реальным зазором между V и W (идеально читаются с любого угла!)
    r = radius * 0.86
    y_st = s * 0.0065
    rad_st = radius * 0.078
    strokes = [
        # Нижняя W (левая, центр-лево, центр-право, правая)
        ((-0.62 * r,  0.68 * r), (-0.23 * r, -0.78 * r)),
        ((-0.23 * r, -0.78 * r), ( 0.00 * r, -0.06 * r)),
        (( 0.00 * r, -0.06 * r), ( 0.23 * r, -0.78 * r)),
        (( 0.23 * r, -0.78 * r), ( 0.62 * r,  0.68 * r)),
        # Верхняя V (чётко отделена от W зазором в центре!)
        ((-0.36 * r,  0.78 * r), ( 0.00 * r,  0.14 * r)),
        (( 0.00 * r,  0.14 * r), ( 0.36 * r,  0.78 * r)),
    ]
    for idx, (p1, p2) in enumerate(strokes):
        make_tube(f"{prefix}_Stroke_{idx}",
                  [Vector((p1[0], y_st, p1[1])), Vector((p2[0], y_st, p2[1]))],
                  radius=rad_st, segments=8, mat_name="chrome", col=col, parent=parent, group=group)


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


def apply_modifiers_on(objs):
    deps = bpy.context.evaluated_depsgraph_get()
    for o in objs:
        if o.type != "MESH" or not o.modifiers:
            continue
        try:
            eo = o.evaluated_get(deps)
            new_me = bpy.data.meshes.new_from_object(eo, preserve_all_data_layers=True, depsgraph=deps)
            old_me = o.data
            o.modifiers.clear()
            o.data = new_me
            if old_me and old_me.users == 0:
                bpy.data.meshes.remove(old_me)
        except Exception:
            pass


def join_mesh_list_bmesh(meshes, target_name):
    valid = [o for o in meshes if o and o.name in bpy.data.objects and o.type == "MESH"
             and o.data and len(o.data.polygons) > 0]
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
