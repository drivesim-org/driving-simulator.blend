# -*- coding: utf-8 -*-
"""
Библиотека PBR-материалов для Blender 5.3.1 (EEVEE / Cycles / glTF).
Цветовая схема: Candy White (LB9A), хром Highline, оптика 3BG,
светлый салон Sonnenbeige / Pure Beige (кожа + Alcantara + дерево Vavona),
аутентичные металлы, литьё, пластики и жидкости моторного отсека 1.9 TDI.
"""

import os
import bpy
from specs import TEX_DIR

_CACHE = {}


def _load_image(filename):
    path = os.path.join(TEX_DIR, filename)
    if not os.path.exists(path):
        return None
    for img in bpy.data.images:
        if img.filepath == path or img.name == filename:
            return img
    img = bpy.data.images.load(path, check_existing=True)
    img.pack()
    return img


def _make_mat(name, base_color=(0.8, 0.8, 0.8, 1.0), metallic=0.0, roughness=0.5,
              coat=0.0, coat_rough=0.05, transmission=0.0, ior=1.45, alpha=1.0,
              emission=(0.0, 0.0, 0.0, 1.0), emission_strength=0.0,
              sheen=0.0, specular=0.5, tex_file=None, bump_file=None, bump_strength=0.08,
              proc_noise_scale=0.0, proc_bump=0.0, use_tex_alpha=False):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    # В Blender 5.x узлы активны по умолчанию, без устаревшего use_nodes=True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    if bsdf is None:
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")

    bsdf.inputs["Base Color"].default_value = base_color
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["IOR"].default_value = ior
    bsdf.inputs["Alpha"].default_value = alpha
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = specular
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    if "Coat Roughness" in bsdf.inputs:
        bsdf.inputs["Coat Roughness"].default_value = coat_rough
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = transmission
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = emission
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    if "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = sheen

    # Текстура цвета (и альфа-канал для прозрачных виниловых деколей!)
    if tex_file:
        img = _load_image(tex_file)
        if img is not None:
            tex_node = nt.nodes.new("ShaderNodeTexImage")
            tex_node.image = img
            tex_node.extension = "CLIP" if use_tex_alpha else "REPEAT"
            nt.links.new(tex_node.outputs["Color"], bsdf.inputs["Base Color"])
            if use_tex_alpha:
                nt.links.new(tex_node.outputs["Alpha"], bsdf.inputs["Alpha"])
            if emission_strength > 0.0:
                nt.links.new(tex_node.outputs["Color"], bsdf.inputs["Emission Color"])

    # Карта рельефа (Bump)
    if bump_file:
        img_b = _load_image(bump_file)
        if img_b is not None:
            img_b.colorspace_settings.name = "Non-Color"
            btex = nt.nodes.new("ShaderNodeTexImage")
            btex.image = img_b
            bump = nt.nodes.new("ShaderNodeBump")
            bump.inputs["Strength"].default_value = bump_strength
            bump.inputs["Distance"].default_value = 0.002
            nt.links.new(btex.outputs["Color"], bump.inputs["Height"])
            nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    elif proc_noise_scale > 0.0 and proc_bump > 0.0:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = proc_noise_scale
        noise.inputs["Detail"].default_value = 6.0
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = proc_bump
        bump.inputs["Distance"].default_value = 0.0015
        nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    # Настройка прозрачности для EEVEE
    if use_tex_alpha or alpha < 0.99 or transmission > 0.05:
        if hasattr(mat, "surface_render_method"):
            mat.surface_render_method = "BLENDED"
        if use_tex_alpha:
            mat.use_backface_culling = True
        elif hasattr(mat, "use_raytrace_refraction"):
            mat.use_raytrace_refraction = True

    _CACHE[name] = mat
    return mat


def get_material(name):
    """Возвращает готовый PBR-материал по имени."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]

    defs = {
        # --- ЭКСТЕРЬЕР ---
        # Candy White (LB9A) — чистый плотный белый лак VW с прозрачным clearcoat
        "paint_candy_white": dict(
            base_color=(0.91, 0.915, 0.905, 1.0), metallic=0.04, roughness=0.14,
            coat=1.0, coat_rough=0.03, specular=0.6
        ),
        # Внутренняя окраска проёмов и моторного отсека (менее глянцевый белый)
        "paint_white_inner": dict(
            base_color=(0.86, 0.865, 0.855, 1.0), metallic=0.02, roughness=0.28,
            coat=0.35, coat_rough=0.10
        ),
        # Хром Highline (решётка, молдинги, окантовка стёкол, эмблемы)
        "chrome": dict(
            base_color=(0.95, 0.96, 0.98, 1.0), metallic=1.0, roughness=0.05, coat=0.2
        ),
        # Глянцевый чёрный (средние стойки B-pillar, рамки)
        "gloss_black": dict(
            base_color=(0.018, 0.019, 0.022, 1.0), metallic=0.05, roughness=0.09, coat=0.9, coat_rough=0.03
        ),
        # Матовый текстурированный чёрный пластик (нижние юбки, жабо, усы, решётки)
        "trim_black_matte": dict(
            base_color=(0.045, 0.047, 0.050, 1.0), metallic=0.0, roughness=0.68,
            proc_noise_scale=280.0, proc_bump=0.06
        ),
        # Уплотнители резина EPDM
        "rubber_black": dict(
            base_color=(0.028, 0.029, 0.031, 1.0), metallic=0.0, roughness=0.78,
            proc_noise_scale=180.0, proc_bump=0.04
        ),
        # Шины (глубокий насыщенный чёрно-графитовый цвет реальной резины)
        "tire_rubber": dict(
            base_color=(0.020, 0.021, 0.023, 1.0), metallic=0.0, roughness=0.72,
            specular=0.45, proc_noise_scale=240.0, proc_bump=0.09
        ),
        # Литые диски Road America (серебристый металлик Brilliant Silver Z31)
        "alloy_silver": dict(
            base_color=(0.78, 0.80, 0.84, 1.0), metallic=0.93, roughness=0.16, coat=0.6, coat_rough=0.05
        ),
        # Стёкла кузова (слегка зеленоватое атермальное остекление VW, хорошо просматривается салон)
        "glass_clear": dict(
            base_color=(0.76, 0.85, 0.82, 1.0), metallic=0.0, roughness=0.03,
            ior=1.52, alpha=0.24, coat=1.0, coat_rough=0.01, specular=0.85
        ),
        # Стекло люка (тонированное)
        "glass_sunroof": dict(
            base_color=(0.12, 0.16, 0.15, 1.0), metallic=0.0, roughness=0.03,
            ior=1.52, alpha=0.62, coat=1.0, coat_rough=0.01
        ),
        # Поликарбонат фар (кристально-прозрачный без молочной дымки в EEVEE!)
        "glass_headlight": dict(
            base_color=(0.12, 0.14, 0.17, 1.0), metallic=0.0, roughness=0.015,
            ior=1.52, alpha=0.09, coat=1.0, coat_rough=0.008, specular=1.0
        ),
        # Зеркальный отражатель фары и зеркал
        "mirror_chrome": dict(
            base_color=(0.98, 0.985, 0.99, 1.0), metallic=1.0, roughness=0.025
        ),
        # Тёмный глянцевый корпус внутри оптики (контраст вокруг отражателей)
        "headlight_dark_chrome": dict(
            base_color=(0.09, 0.095, 0.105, 1.0), metallic=0.85, roughness=0.18, coat=0.4
        ),
        # Линза биксенона / прожектора фары (стеклянная с холодным синеватым отливом)
        "projector_lens": dict(
            base_color=(0.55, 0.72, 0.95, 1.0), metallic=0.15, roughness=0.03,
            ior=1.62, alpha=0.84, coat=1.0, coat_rough=0.01,
            emission=(0.72, 0.85, 1.0, 1.0), emission_strength=0.22
        ),
        # Лампа поворотника (янтарь)
        "amber_bulb": dict(
            base_color=(0.96, 0.42, 0.02, 1.0), metallic=0.15, roughness=0.10, coat=0.8,
            emission=(1.0, 0.44, 0.02, 1.0), emission_strength=0.45
        ),
        # Рифлёное стекло фар и углового поворотника дорестайла 3B (вертикальные оптические призмы!)
        "glass_headlight_3b": dict(
            base_color=(0.82, 0.85, 0.88, 1.0), metallic=0.0, roughness=0.03,
            ior=1.52, alpha=0.14, coat=1.0, coat_rough=0.01, specular=1.0,
            bump_file="taillight_prism_bump.png", bump_strength=0.16
        ),
        # Насыщенно-рубиновое призматическое стекло заднего фонаря Passat B5 (3B)
        "taillight_red_3b": dict(
            base_color=(0.56, 0.009, 0.011, 1.0), metallic=0.04, roughness=0.04,
            ior=1.52, alpha=0.78, coat=1.0, coat_rough=0.015, specular=1.0,
            bump_file="taillight_prism_bump.png", bump_strength=0.22,
            emission=(0.45, 0.007, 0.007, 1.0), emission_strength=0.12
        ),
        # Дымчатая тёмно-янтарная полоса поворотника заднего фонаря 3B (над белым ЗХ!)
        "taillight_smoked_3b": dict(
            base_color=(0.15, 0.07, 0.04, 1.0), metallic=0.05, roughness=0.05,
            ior=1.50, alpha=0.68, coat=1.0, coat_rough=0.02, specular=0.95,
            bump_file="taillight_prism_bump.png", bump_strength=0.18
        ),
        # Ярко-белый призматический прямоугольник заднего хода 3B (нижний внутренний угол!)
        "taillight_reverse_white_3b": dict(
            base_color=(0.88, 0.90, 0.92, 1.0), metallic=0.08, roughness=0.06,
            ior=1.50, alpha=0.52, coat=1.0, coat_rough=0.015, specular=1.0,
            bump_file="taillight_prism_bump.png", bump_strength=0.22
        ),
        # Красное глубокое рубиновое стекло заднего фонаря 3BG (гладкое кристальное, видны оба 3D-круга внутри!)
        "taillight_red": dict(
            base_color=(0.48, 0.008, 0.010, 1.0), metallic=0.0, roughness=0.025,
            ior=1.52, alpha=0.62, coat=1.0, coat_rough=0.01, specular=1.0,
            emission=(0.42, 0.006, 0.006, 1.0), emission_strength=0.14
        ),
        # Призматический рубиновый внутренний отражатель и нижний катафот 3BG (глубокий рубин без белого блика!)
        "taillight_reflector_red": dict(
            base_color=(0.64, 0.010, 0.012, 1.0), metallic=0.22, roughness=0.24,
            coat=0.75, coat_rough=0.05, bump_file="taillight_prism_bump.png", bump_strength=0.28,
            emission=(0.50, 0.008, 0.008, 1.0), emission_strength=0.14
        ),
        # Прозрачно-хрустальная средняя полоса заднего фонаря с оптическими рёбрами (поворот/задний ход)
        "taillight_clear": dict(
            base_color=(0.82, 0.85, 0.88, 1.0), metallic=0.05, roughness=0.04,
            ior=1.50, alpha=0.22, coat=1.0, coat_rough=0.015, specular=1.0,
            bump_file="taillight_prism_bump.png", bump_strength=0.10
        ),
        # Красный бейдж DI и красные катафоты/плафоны дверей
        "badge_red": dict(
            base_color=(0.78, 0.03, 0.03, 1.0), metallic=0.35, roughness=0.12, coat=1.0
        ),
        # Фотореалистичный тиснёный немецкий госномер DIN/FE-Schrift
        "license_plate": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.20, roughness=0.26, coat=0.35, coat_rough=0.12,
            tex_file="license_plate_de.png", bump_file="license_plate_de_bump.png", bump_strength=0.28
        ),
        # Нижняя рекламная планка рамки номера Kennzeichenhalter ('DriveSim.org')
        "plate_holder_drivesim": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.45,
            tex_file="plate_holder_drivesim.png"
        ),
        # Виниловая наклейка DriveSim.org с прозрачным фоном (полуматовый автовинил — контрастна даже под прямым софтбоксом!)
        "decal_drivesim": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.34,
            coat=0.18, coat_rough=0.14, tex_file="drivesim_decal.png", use_tex_alpha=True
        ),
        # Световой короб автошколы на крышу ('Driving School' — антибликовый светорассеивающий акрил!)
        "roof_sign_driving_school": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.44,
            coat=0.10, coat_rough=0.20, tex_file="driving_school_sign.png", emission_strength=0.14
        ),
        # Тёмно-синий акцентный корпус/торцы короба автошколы
        "roof_sign_frame_blue": dict(
            base_color=(0.03, 0.09, 0.24, 1.0), metallic=0.12, roughness=0.22, coat=0.8, coat_rough=0.04
        ),

        # --- ИНТЕРЬЕР PASSAT B5 (3B, 1998) COMFORTLINE ANTHRACITE CLOTH ---
        # Верх торпедо и верх дверных карт (глубокий антрацит VW 1998)
        "interior_dash_top": dict(
            base_color=(0.048, 0.050, 0.055, 1.0), metallic=0.0, roughness=0.64,
            proc_noise_scale=320.0, proc_bump=0.05
        ),
        # Боковины сидений и подголовники (тёмно-графитовый велюр / плотная ткань VW 3B!)
        "beige_leather": dict(
            base_color=(0.135, 0.140, 0.150, 1.0), metallic=0.0, roughness=0.84,
            coat=0.0, sheen=0.40,
            bump_file="beige_leather_bump.png", bump_strength=0.06
        ),
        # Центральные вставки сидений и дверных карт (классический тёмно-серый текстиль в диагональную клетку 3B!)
        "beige_alcantara": dict(
            base_color=(0.20, 0.21, 0.23, 1.0), metallic=0.0, roughness=0.92,
            sheen=0.65, tex_file="beige_alcantara_tex.png",
            proc_noise_scale=380.0, proc_bump=0.08
        ),
        # Низ торпедо, бардачок, нижняя часть дверных карт (тёмно-антрацитовый мягкий пластик VW 3B)
        "beige_plastic": dict(
            base_color=(0.085, 0.088, 0.095, 1.0), metallic=0.0, roughness=0.58,
            proc_noise_scale=260.0, proc_bump=0.04
        ),
        # Светло-серый классический потолок VW Passat B5 1998 (Light Grey Pearl)
        "beige_headliner": dict(
            base_color=(0.74, 0.75, 0.77, 1.0), metallic=0.0, roughness=0.92, sheen=0.35
        ),
        # Тёмно-графитовый ковролин пола салона
        "beige_carpet": dict(
            base_color=(0.075, 0.078, 0.084, 1.0), metallic=0.0, roughness=0.95,
            proc_noise_scale=420.0, proc_bump=0.14
        ),
        # Тёмно-серый карпет багажника
        "trunk_carpet": dict(
            base_color=(0.11, 0.115, 0.12, 1.0), metallic=0.0, roughness=0.94,
            proc_noise_scale=380.0, proc_bump=0.12
        ),
        # Сатиновый тёмно-графитовый декор консоли и дверей Comfortline 3B (БЕЗ дерева Vavona Highline!)
        "wood_vavona": dict(
            base_color=(0.17, 0.18, 0.195, 1.0), metallic=0.45, roughness=0.32,
            coat=0.35, coat_rough=0.14, tex_file="wood_vavona.png"
        ),
        # Чёрная кожа (обод руля, чехол КПП, ручник)
        "black_leather": dict(
            base_color=(0.042, 0.044, 0.048, 1.0), metallic=0.0, roughness=0.44,
            coat=0.15, coat_rough=0.30, bump_file="beige_leather_bump.png", bump_strength=0.05
        ),
        # Чёрные ремни безопасности VW 3B
        "seatbelt_beige": dict(
            base_color=(0.040, 0.042, 0.046, 1.0), metallic=0.0, roughness=0.78, sheen=0.25
        ),
        # Приборная панель, Climatronic, MFD
        "gauge_cluster": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.25,
            tex_file="gauge_cluster_tdi.png", emission_strength=0.55
        ),
        "climatronic_screen": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.22,
            tex_file="climatronic_panel.png", emission_strength=0.45
        ),
        "mfd_screen": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.22,
            tex_file="mfd_nav_panel.png", emission_strength=0.50
        ),
        "door_warning_red": dict(
            base_color=(0.85, 0.04, 0.04, 1.0), metallic=0.0, roughness=0.15,
            emission=(1.0, 0.06, 0.04, 1.0), emission_strength=0.8
        ),

        # --- ДВИГАТЕЛЬ 1.9 TDI, КПП 01E, ХОДОВАЯ И ДНИЩЕ ---
        # Чугунный блок цилиндров (тёмно-серый литой чугун)
        "cast_iron_block": dict(
            base_color=(0.13, 0.135, 0.145, 1.0), metallic=0.78, roughness=0.56,
            proc_noise_scale=180.0, proc_bump=0.12
        ),
        # Литой алюминий (ГБЦ, корпус КПП 01E, поддон, рычаги 4-link — реалистичный металлический оттенок, не белый!)
        "cast_aluminum": dict(
            base_color=(0.54, 0.56, 0.59, 1.0), metallic=0.88, roughness=0.38,
            proc_noise_scale=220.0, proc_bump=0.09
        ),
        # Фрезерованный/шлифованный алюминий (поршни, привалочные плоскости, радиатор)
        "machined_aluminum": dict(
            base_color=(0.82, 0.84, 0.87, 1.0), metallic=0.95, roughness=0.16
        ),
        # Полированная закалённая сталь (шейки КВ, валы и шестерни КПП, штоки амортизаторов, клапаны)
        "machined_steel": dict(
            base_color=(0.74, 0.76, 0.79, 1.0), metallic=0.97, roughness=0.14
        ),
        # Тёмная кованая сталь (шатуны, противовесы коленвала, маховик, болты, ШРУСы)
        "forged_steel": dict(
            base_color=(0.24, 0.25, 0.27, 1.0), metallic=0.90, roughness=0.36
        ),
        # Бронза / латунь (кольца синхронизаторов КПП, втулки)
        "synchro_bronze": dict(
            base_color=(0.78, 0.56, 0.22, 1.0), metallic=0.94, roughness=0.22
        ),
        # Медь (обмотка генератора и стартера, медные шайбы форсунок)
        "copper": dict(
            base_color=(0.82, 0.38, 0.18, 1.0), metallic=0.96, roughness=0.24
        ),
        # Выпускной коллектор и горячая улитка турбины (термоокисленный чугун)
        "exhaust_cast_iron": dict(
            base_color=(0.28, 0.18, 0.13, 1.0), metallic=0.72, roughness=0.62,
            proc_noise_scale=150.0, proc_bump=0.14
        ),
        # Выхлопная труба / глушитель (нержавейка / алюминизированная сталь с побежалостью)
        "exhaust_steel": dict(
            base_color=(0.50, 0.48, 0.45, 1.0), metallic=0.86, roughness=0.40
        ),
        # Тормозной диск с радиальной выработкой
        "brake_rotor": dict(
            base_color=(0.70, 0.71, 0.73, 1.0), metallic=0.92, roughness=0.26, tex_file="brake_rotor_tex.png"
        ),
        # Тормозной суппорт (оцинкованный серый чугун ATE/Lucas)
        "brake_caliper": dict(
            base_color=(0.38, 0.39, 0.40, 1.0), metallic=0.80, roughness=0.44
        ),
        # Фрикционная накладка диска сцепления и тормозных колодок
        "friction_pad": dict(
            base_color=(0.18, 0.15, 0.12, 1.0), metallic=0.15, roughness=0.86,
            proc_noise_scale=300.0, proc_bump=0.15
        ),
        # Чёрная эмаль шасси (подрамник, задняя балка, стабилизатор, пружины, ВУТ)
        "chassis_black": dict(
            base_color=(0.06, 0.062, 0.068, 1.0), metallic=0.25, roughness=0.46
        ),
        # Антигравийное покрытие днища кузова (тёмно-серый текстурированный)
        "underbody_coating": dict(
            base_color=(0.09, 0.092, 0.095, 1.0), metallic=0.05, roughness=0.84,
            proc_noise_scale=140.0, proc_bump=0.22
        ),
        # Алюминиевые теплоэкраны тоннеля и глушителя
        "heat_shield": dict(
            base_color=(0.74, 0.75, 0.76, 1.0), metallic=0.90, roughness=0.32,
            proc_noise_scale=90.0, proc_bump=0.14
        ),
        # Крышка двигателя 1.9 TDI с логотипом
        "engine_cover_tdi": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.05, roughness=0.44, tex_file="tdi_engine_badge.png"
        ),
        # Расширительный бачок ОЖ (полупрозрачный белый полиэтилен) и розовый антифриз G12
        "tank_translucent": dict(
            base_color=(0.86, 0.84, 0.78, 1.0), metallic=0.0, roughness=0.35, alpha=0.68
        ),
        "coolant_g12": dict(
            base_color=(0.86, 0.14, 0.34, 1.0), metallic=0.0, roughness=0.10, alpha=0.82
        ),
        # Крышки бачков и щуп (синяя — ОЖ/омыватель, зелёная — ГУР, жёлтая — тормозная, оранжевый — щуп)
        "cap_blue": dict(base_color=(0.06, 0.28, 0.74, 1.0), roughness=0.38),
        "cap_green": dict(base_color=(0.08, 0.42, 0.16, 1.0), roughness=0.42),
        "cap_yellow": dict(base_color=(0.85, 0.68, 0.06, 1.0), roughness=0.38),
        "dipstick_orange": dict(base_color=(0.92, 0.36, 0.04, 1.0), roughness=0.35),
        # Пружины подвески (чёрная порошковая с жёлто-синей маркировкой) и провода
        "wire_red": dict(base_color=(0.72, 0.06, 0.06, 1.0), roughness=0.45),
        "wire_blue": dict(base_color=(0.08, 0.24, 0.72, 1.0), roughness=0.45),
        # Пластик топливного бака (чёрный HDPE)
        "hdpe_tank": dict(base_color=(0.05, 0.052, 0.055, 1.0), roughness=0.58),
    }

    if name not in defs:
        raise KeyError(f"Unknown material: {name}")
    return _make_mat(name, **defs[name])
