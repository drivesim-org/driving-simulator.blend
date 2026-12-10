# -*- coding: utf-8 -*-
"""
Библиотека PBR-материалов для Blender 5.3.1 (EEVEE / Cycles / glTF)
Mercedes-Benz E-Class W210 (1999 Facelift / Mopf) · E 270 CDI:
- Кузов Polarweiß (149) — глубокий чистый белый лак Mercedes с глянцевым clearcoat;
- Хром Elegance/Avantgarde, 4-глазая хрустальная оптика, двухцветные задние фонари Mopf 1999;
- Бизнес-салон Quarz Beige / Anthrazit + глянцевый орех Wurzelnuss + COMAND 2.0 + THERMOTRONIC;
- Аутентичные металлы, литьё, пластики и жидкости продольного 5-цил. OM 612 и RWD-трансмиссии!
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
        # --- ЭКСТЕРЬЕР MERCEDES-BENZ POLARWEISS (149) ---
        "paint_polar_white": dict(
            base_color=(0.92, 0.925, 0.92, 1.0), metallic=0.04, roughness=0.13,
            coat=1.0, coat_rough=0.025, specular=0.62
        ),
        "paint_white_inner": dict(
            base_color=(0.86, 0.865, 0.86, 1.0), metallic=0.02, roughness=0.28,
            coat=0.35, coat_rough=0.10
        ),
        "chrome": dict(
            base_color=(0.95, 0.96, 0.98, 1.0), metallic=1.0, roughness=0.045, coat=0.25
        ),
        "gloss_black": dict(
            base_color=(0.018, 0.019, 0.022, 1.0), metallic=0.05, roughness=0.08, coat=0.92, coat_rough=0.03
        ),
        "trim_black_matte": dict(
            base_color=(0.045, 0.047, 0.050, 1.0), metallic=0.0, roughness=0.68,
            proc_noise_scale=280.0, proc_bump=0.06
        ),
        "rubber_black": dict(
            base_color=(0.028, 0.029, 0.031, 1.0), metallic=0.0, roughness=0.78,
            proc_noise_scale=180.0, proc_bump=0.04
        ),
        "tire_rubber": dict(
            base_color=(0.020, 0.021, 0.023, 1.0), metallic=0.0, roughness=0.72,
            specular=0.45, proc_noise_scale=240.0, proc_bump=0.09
        ),
        "alloy_silver": dict(
            base_color=(0.80, 0.82, 0.86, 1.0), metallic=0.94, roughness=0.14, coat=0.65, coat_rough=0.04
        ),
        # Поликарбонат / стекло овальных фар W210 (чистый хрустальный блеск без мутности!)
        "glass_headlight": dict(
            base_color=(0.14, 0.16, 0.19, 1.0), metallic=0.0, roughness=0.015,
            ior=1.52, alpha=0.11, coat=1.0, coat_rough=0.008, specular=1.0
        ),
        # Прозрачный хрусталь поворотника в зеркалах Mopf 1999
        "mirror_turn_clear": dict(
            base_color=(0.86, 0.89, 0.92, 1.0), metallic=0.05, roughness=0.03,
            ior=1.50, alpha=0.32, coat=1.0, coat_rough=0.01, specular=1.0
        ),
        # Блестящий хрустальный параболический отражатель 4 овальных фар W210
        "headlight_crystal_chrome": dict(
            base_color=(0.94, 0.96, 0.99, 1.0), metallic=0.96, roughness=0.06,
            coat=0.6, coat_rough=0.02, emission=(0.76, 0.82, 0.90, 1.0), emission_strength=0.07
        ),
        "mirror_chrome": dict(
            base_color=(0.98, 0.985, 0.99, 1.0), metallic=1.0, roughness=0.025
        ),
        "headlight_dark_chrome": dict(
            base_color=(0.09, 0.095, 0.105, 1.0), metallic=0.85, roughness=0.18, coat=0.4
        ),
        "projector_lens": dict(
            base_color=(0.55, 0.75, 0.98, 1.0), metallic=0.15, roughness=0.03,
            ior=1.62, alpha=0.84, coat=1.0, coat_rough=0.01,
            emission=(0.74, 0.88, 1.0, 1.0), emission_strength=0.25
        ),
        "amber_bulb": dict(
            base_color=(0.96, 0.44, 0.02, 1.0), metallic=0.15, roughness=0.10, coat=0.8,
            emission=(1.0, 0.45, 0.02, 1.0), emission_strength=0.48
        ),
        # Двухцветные задние фонари W210 Mopf 1999:
        # 1) Рубиновый верх/низ
        "taillight_red": dict(
            base_color=(0.52, 0.008, 0.010, 1.0), metallic=0.0, roughness=0.025,
            ior=1.52, alpha=0.64, coat=1.0, coat_rough=0.01, specular=1.0,
            emission=(0.45, 0.006, 0.006, 1.0), emission_strength=0.14
        ),
        "taillight_reflector_red": dict(
            base_color=(0.66, 0.010, 0.012, 1.0), metallic=0.22, roughness=0.22,
            coat=0.75, coat_rough=0.05, bump_file="taillight_prism_bump.png", bump_strength=0.28,
            emission=(0.52, 0.008, 0.008, 1.0), emission_strength=0.15
        ),
        # 2) Средняя белая/дымчато-хрустальная полоса заднего хода и поворотников Mopf 1999!
        "taillight_smoked_clear": dict(
            base_color=(0.76, 0.78, 0.80, 1.0), metallic=0.08, roughness=0.04,
            ior=1.50, alpha=0.30, coat=1.0, coat_rough=0.015, specular=1.0,
            bump_file="taillight_prism_bump.png", bump_strength=0.14
        ),
        "badge_red": dict(
            base_color=(0.78, 0.03, 0.03, 1.0), metallic=0.35, roughness=0.12, coat=1.0
        ),
        "mb_blue_laurel": dict(
            base_color=(0.02, 0.12, 0.36, 1.0), metallic=0.35, roughness=0.16, coat=0.95
        ),
        # Номер S E2 199 (Штутгарт, TÜV 01) + деколи DriveSim.org + короб Driving School
        "license_plate": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.20, roughness=0.26, coat=0.35, coat_rough=0.12,
            tex_file="license_plate_de.png", bump_file="license_plate_de_bump.png", bump_strength=0.28
        ),
        "plate_holder_drivesim": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.45,
            tex_file="plate_holder_drivesim.png"
        ),
        "decal_drivesim": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.34,
            coat=0.18, coat_rough=0.14, tex_file="drivesim_decal.png", use_tex_alpha=True
        ),
        "roof_sign_driving_school": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.44,
            coat=0.10, coat_rough=0.20, tex_file="driving_school_sign.png", emission_strength=0.14
        ),
        "roof_sign_frame_blue": dict(
            base_color=(0.03, 0.09, 0.24, 1.0), metallic=0.12, roughness=0.22, coat=0.8, coat_rough=0.04
        ),

        # --- БИЗНЕС-САЛОН MERCEDES-BENZ W210 (QUARZ / JAVA + WURZELNUSS + ANTHRAZIT) ---
        "interior_dash_top": dict(
            base_color=(0.052, 0.054, 0.058, 1.0), metallic=0.0, roughness=0.60,
            proc_noise_scale=320.0, proc_bump=0.05
        ),
        "quarz_leather": dict(
            base_color=(0.76, 0.71, 0.62, 1.0), metallic=0.0, roughness=0.38,
            coat=0.20, coat_rough=0.28, sheen=0.10,
            bump_file="leather_grain_bump.png", bump_strength=0.07
        ),
        "quarz_leather_perf": dict(
            base_color=(0.68, 0.63, 0.54, 1.0), metallic=0.0, roughness=0.52,
            sheen=0.25, tex_file="leather_perf_tex.png",
            proc_noise_scale=380.0, proc_bump=0.08
        ),
        "quarz_plastic": dict(
            base_color=(0.71, 0.66, 0.57, 1.0), metallic=0.0, roughness=0.55,
            proc_noise_scale=260.0, proc_bump=0.04
        ),
        "quarz_headliner": dict(
            base_color=(0.82, 0.79, 0.73, 1.0), metallic=0.0, roughness=0.92, sheen=0.35
        ),
        "quarz_carpet": dict(
            base_color=(0.52, 0.48, 0.41, 1.0), metallic=0.0, roughness=0.95,
            proc_noise_scale=420.0, proc_bump=0.14
        ),
        "trunk_carpet": dict(
            base_color=(0.12, 0.125, 0.132, 1.0), metallic=0.0, roughness=0.94,
            proc_noise_scale=380.0, proc_bump=0.12
        ),
        # Глянцевый каповый орех Mercedes Wurzelnuss (богатый глубокий тёплый блеск!)
        "wood_wurzelnuss": dict(
            base_color=(0.42, 0.20, 0.08, 1.0), metallic=0.0, roughness=0.08,
            coat=1.0, coat_rough=0.018, tex_file="wood_wurzelnuss.png"
        ),
        "black_leather": dict(
            base_color=(0.042, 0.044, 0.048, 1.0), metallic=0.0, roughness=0.40,
            coat=0.16, coat_rough=0.28, bump_file="leather_grain_bump.png", bump_strength=0.05
        ),
        "seatbelt_quarz": dict(
            base_color=(0.62, 0.57, 0.49, 1.0), metallic=0.0, roughness=0.78, sheen=0.25
        ),
        # Приборная панель W210 Mopf 1999, COMAND 2.0, THERMOTRONIC
        "gauge_cluster": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.24,
            tex_file="gauge_cluster_w210_mopf.png", emission_strength=0.58
        ),
        "thermotronic_screen": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.22,
            tex_file="thermotronic_panel.png", emission_strength=0.48
        ),
        "comand_screen": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.22,
            tex_file="comand20_panel.png", emission_strength=0.52
        ),
        "door_warning_red": dict(
            base_color=(0.85, 0.04, 0.04, 1.0), metallic=0.0, roughness=0.15,
            emission=(1.0, 0.06, 0.04, 1.0), emission_strength=0.8
        ),

        # --- ДВИГАТЕЛЬ OM 612 (270 CDI), 6-МКПП 716.6, RWD-ХОДОВАЯ И ДНИЩЕ ---
        "cast_iron_block": dict(
            base_color=(0.13, 0.135, 0.145, 1.0), metallic=0.78, roughness=0.56,
            proc_noise_scale=180.0, proc_bump=0.12
        ),
        "cast_aluminum": dict(
            base_color=(0.56, 0.58, 0.61, 1.0), metallic=0.88, roughness=0.36,
            proc_noise_scale=220.0, proc_bump=0.09
        ),
        "machined_aluminum": dict(
            base_color=(0.82, 0.84, 0.87, 1.0), metallic=0.95, roughness=0.16
        ),
        "machined_steel": dict(
            base_color=(0.74, 0.76, 0.79, 1.0), metallic=0.97, roughness=0.14
        ),
        "forged_steel": dict(
            base_color=(0.24, 0.25, 0.27, 1.0), metallic=0.90, roughness=0.36
        ),
        "synchro_bronze": dict(
            base_color=(0.78, 0.56, 0.22, 1.0), metallic=0.94, roughness=0.22
        ),
        "copper": dict(
            base_color=(0.82, 0.38, 0.18, 1.0), metallic=0.96, roughness=0.24
        ),
        "exhaust_cast_iron": dict(
            base_color=(0.28, 0.18, 0.13, 1.0), metallic=0.72, roughness=0.62,
            proc_noise_scale=150.0, proc_bump=0.14
        ),
        "exhaust_steel": dict(
            base_color=(0.52, 0.50, 0.47, 1.0), metallic=0.86, roughness=0.38
        ),
        "brake_rotor": dict(
            base_color=(0.70, 0.71, 0.73, 1.0), metallic=0.92, roughness=0.26, tex_file="brake_rotor_tex.png"
        ),
        "brake_caliper": dict(
            base_color=(0.40, 0.42, 0.45, 1.0), metallic=0.75, roughness=0.38
        ),
        "friction_pad": dict(
            base_color=(0.14, 0.12, 0.11, 1.0), metallic=0.12, roughness=0.82,
            proc_noise_scale=300.0, proc_bump=0.12
        ),
        "chassis_black": dict(
            base_color=(0.042, 0.044, 0.048, 1.0), metallic=0.25, roughness=0.52
        ),
        "underbody_coating": dict(
            base_color=(0.078, 0.080, 0.085, 1.0), metallic=0.06, roughness=0.74,
            proc_noise_scale=180.0, proc_bump=0.14
        ),
        "heatshield_alu": dict(
            base_color=(0.76, 0.77, 0.79, 1.0), metallic=0.92, roughness=0.30,
            proc_noise_scale=120.0, proc_bump=0.18
        ),
        "spring_steel_black": dict(
            base_color=(0.035, 0.038, 0.044, 1.0), metallic=0.30, roughness=0.24, coat=0.6
        ),
        "coolant_tank_plastic": dict(
            base_color=(0.86, 0.85, 0.80, 1.0), metallic=0.0, roughness=0.34,
            alpha=0.94, ior=1.46
        ),
        "coolant_mb_blue": dict(
            base_color=(0.06, 0.42, 0.62, 1.0), metallic=0.0, roughness=0.08,
            alpha=0.88, emission=(0.04, 0.26, 0.42, 1.0), emission_strength=0.15
        ),
        "cap_blue": dict(
            base_color=(0.05, 0.24, 0.72, 1.0), metallic=0.0, roughness=0.35
        ),
        "cap_yellow": dict(
            base_color=(0.88, 0.68, 0.04, 1.0), metallic=0.0, roughness=0.35
        ),
        "cap_red": dict(
            base_color=(0.82, 0.06, 0.05, 1.0), metallic=0.0, roughness=0.35
        ),
        "cap_orange": dict(
            base_color=(0.92, 0.34, 0.02, 1.0), metallic=0.0, roughness=0.35
        ),
        "fuel_tank_hdpe": dict(
            base_color=(0.065, 0.068, 0.072, 1.0), metallic=0.0, roughness=0.58
        ),
        "engine_cover_cdi": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.35, roughness=0.28, coat=0.35,
            tex_file="cdi_engine_badge.png"
        ),
        "engine_cover_silver": dict(
            base_color=(0.68, 0.70, 0.73, 1.0), metallic=0.82, roughness=0.26, coat=0.3
        ),
    }

    # Алиасы для совместимости при необходимости
    if name == "paint_candy_white":
        name = "paint_polar_white"
    if name == "wood_vavona":
        name = "wood_wurzelnuss"

    if name not in defs:
        return _make_mat(name)
    return _make_mat(name, **defs[name])
