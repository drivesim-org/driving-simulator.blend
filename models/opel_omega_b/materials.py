# -*- coding: utf-8 -*-
"""
Библиотека PBR-материалов для Blender 5.3.1 (EEVEE / Cycles / glTF)
флагманского седана Opel Omega B (1999 Facelift / B2) · 2.5 V6 ECOTEC (X25XE, RWD):
- Кузов Casablancaweiß (474) с глубоким глянцем clearcoat;
- Хрустальные прозрачные ксеноновые фары Facelift 1999, 2-секционные рубиново-хрустальные задние фонари;
- Обновлённый бизнес-салон Omega B2: мягкий тёмно-антрацитовый верх торпедо, глянцевое тёмное дерево
  (орех Omega Executive), сатинированный алюминий, тёмно-антрацитовая кожа + велюр, янтарно-жёлтая (#FFAA22)
  приборка 0..260 km/h, бортовой дисплей Opel CID/GID, система NCDC 2013 / CCR 2006 и 2-зонный климат ECC;
- Аутентичные металлы продольного чугунного 54° V6 X25XE (Dual-Ram алюминиевый впуск!),
  5-МКПП Getrag R25/R28, карданного вала, заднего дифференциала и независимой подвески на косых рычагах!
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
        # --- ЭКСТЕРЬЕР OPEL OMEGA B2 CASABLANCAWEISS (474) ---
        "paint_casablanca_white": dict(
            base_color=(0.942, 0.945, 0.948, 1.0), metallic=0.03, roughness=0.13,
            coat=1.0, coat_rough=0.024, specular=0.62
        ),
        "paint_white_inner": dict(
            base_color=(0.875, 0.880, 0.885, 1.0), metallic=0.02, roughness=0.28,
            coat=0.35, coat_rough=0.10
        ),
        "chrome": dict(
            base_color=(0.96, 0.97, 0.99, 1.0), metallic=1.0, roughness=0.042, coat=0.25
        ),
        "brushed_aluminum": dict(
            base_color=(0.76, 0.78, 0.81, 1.0), metallic=0.92, roughness=0.22, coat=0.35
        ),
        "gloss_black": dict(
            base_color=(0.016, 0.017, 0.020, 1.0), metallic=0.05, roughness=0.08, coat=0.92, coat_rough=0.03
        ),
        "trim_black_matte": dict(
            base_color=(0.040, 0.042, 0.046, 1.0), metallic=0.0, roughness=0.66,
            proc_noise_scale=280.0, proc_bump=0.06
        ),
        "rubber_black": dict(
            base_color=(0.026, 0.027, 0.030, 1.0), metallic=0.0, roughness=0.78,
            proc_noise_scale=180.0, proc_bump=0.04
        ),
        "tire_rubber": dict(
            base_color=(0.020, 0.021, 0.023, 1.0), metallic=0.0, roughness=0.72,
            specular=0.45, proc_noise_scale=240.0, proc_bump=0.09
        ),
        "alloy_silver": dict(
            base_color=(0.81, 0.83, 0.86, 1.0), metallic=0.94, roughness=0.14, coat=0.65, coat_rough=0.04
        ),
        # Оптика Opel Omega B2 Facelift 1999 (хрустальные ксеноновые фары + 2-секционные рубиново-хрустальные фонари)
        "glass_headlight": dict(
            base_color=(0.12, 0.14, 0.17, 1.0), metallic=0.0, roughness=0.014,
            ior=1.52, alpha=0.075, coat=1.0, coat_rough=0.008, specular=1.0
        ),
        "glass_turn_clear": dict(
            base_color=(0.85, 0.87, 0.90, 1.0), metallic=0.04, roughness=0.032,
            ior=1.52, alpha=0.18, coat=1.0, coat_rough=0.01, specular=1.0,
            bump_file="taillight_prism_bump.png", bump_strength=0.14
        ),
        "mirror_chrome": dict(
            base_color=(0.98, 0.985, 0.99, 1.0), metallic=1.0, roughness=0.022
        ),
        "headlight_dark_chrome": dict(
            base_color=(0.14, 0.15, 0.17, 1.0), metallic=0.84, roughness=0.18, coat=0.45
        ),
        "projector_lens": dict(
            base_color=(0.56, 0.75, 0.98, 1.0), metallic=0.15, roughness=0.025,
            ior=1.62, alpha=0.86, coat=1.0, coat_rough=0.01,
            emission=(0.74, 0.88, 1.0, 1.0), emission_strength=0.28
        ),
        "amber_bulb": dict(
            base_color=(0.98, 0.44, 0.03, 1.0), metallic=0.15, roughness=0.10, coat=0.8,
            emission=(1.0, 0.48, 0.03, 1.0), emission_strength=0.55
        ),
        "taillight_red": dict(
            base_color=(0.52, 0.009, 0.012, 1.0), metallic=0.0, roughness=0.024,
            ior=1.52, alpha=0.58, coat=1.0, coat_rough=0.01, specular=1.0,
            emission=(0.46, 0.007, 0.007, 1.0), emission_strength=0.16
        ),
        "taillight_reflector_red": dict(
            base_color=(0.68, 0.011, 0.014, 1.0), metallic=0.22, roughness=0.22,
            coat=0.78, coat_rough=0.05, bump_file="taillight_prism_bump.png", bump_strength=0.30,
            emission=(0.54, 0.008, 0.008, 1.0), emission_strength=0.16
        ),
        "taillight_clear_smoked": dict(
            base_color=(0.82, 0.84, 0.87, 1.0), metallic=0.06, roughness=0.035,
            ior=1.50, alpha=0.26, coat=1.0, coat_rough=0.015, specular=1.0,
            bump_file="taillight_prism_bump.png", bump_strength=0.16
        ),
        "badge_red": dict(
            base_color=(0.78, 0.03, 0.03, 1.0), metallic=0.32, roughness=0.12, coat=1.0
        ),
        # Госномер Грос-Герау / Рюссельсхайм GG OB 199 (TÜV 01) и брендинг DriveSim.org / Driving School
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

        # --- ОБНОВЛЁННЫЙ БИЗНЕС-САЛОН OPEL OMEGA B2 (1999 FACELIFT, ФОТО 01!) ---
        "interior_dash_top": dict(
            base_color=(0.022, 0.024, 0.028, 1.0), metallic=0.0, roughness=0.58,
            proc_noise_scale=320.0, proc_bump=0.055
        ),
        "interior_plastic_anthracite": dict(
            base_color=(0.036, 0.038, 0.044, 1.0), metallic=0.0, roughness=0.54,
            proc_noise_scale=260.0, proc_bump=0.045
        ),
        "omega_leather_anthracite": dict(
            base_color=(0.026, 0.028, 0.033, 1.0), metallic=0.0, roughness=0.40,
            coat=0.10, coat_rough=0.28, sheen=0.04,
            bump_file="omega_leather_bump.png", bump_strength=0.075
        ),
        "omega_velour_center": dict(
            base_color=(0.055, 0.058, 0.065, 1.0), metallic=0.0, roughness=0.88,
            sheen=0.12, tex_file="omega_velour_tex.png",
            proc_noise_scale=360.0, proc_bump=0.07
        ),
        "omega_headliner_light": dict(
            base_color=(0.74, 0.74, 0.73, 1.0), metallic=0.0, roughness=0.90, sheen=0.22
        ),
        "omega_carpet_grey": dict(
            base_color=(0.052, 0.055, 0.062, 1.0), metallic=0.0, roughness=0.95,
            proc_noise_scale=420.0, proc_bump=0.14
        ),
        "trunk_carpet": dict(
            base_color=(0.048, 0.050, 0.056, 1.0), metallic=0.0, roughness=0.95,
            proc_noise_scale=380.0, proc_bump=0.12
        ),
        # Полированное тёмное дерево Omega B2 Executive (1-в-1 с фото 01!)
        "wood_omega_walnut": dict(
            base_color=(0.40, 0.16, 0.04, 1.0), metallic=0.0, roughness=0.075,
            coat=1.0, coat_rough=0.016, tex_file="wood_omega_walnut.png"
        ),
        "black_leather": dict(
            base_color=(0.018, 0.019, 0.022, 1.0), metallic=0.0, roughness=0.38,
            coat=0.12, coat_rough=0.26, bump_file="omega_leather_bump.png", bump_strength=0.05
        ),
        "seatbelt_anthracite": dict(
            base_color=(0.09, 0.094, 0.102, 1.0), metallic=0.0, roughness=0.78, sheen=0.25
        ),
        # Электроника салона Omega B2 (янтарь #FFAA22: приборка 0..260, Opel CID/GID, NCDC 2013, 2-зонный ECC)
        "omega_gauge_cluster": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.20,
            tex_file="omega_gauge_cluster.png", emission_strength=0.68
        ),
        "omega_cid_display": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.18,
            tex_file="omega_cid_display.png", emission_strength=0.72
        ),
        "omega_ecc_climate": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.22,
            tex_file="omega_ecc_climate.png", emission_strength=0.62
        ),
        "omega_ncdc_2013": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.24,
            tex_file="omega_ncdc_2013.png", emission_strength=0.52
        ),
        "amber_led": dict(
            base_color=(1.0, 0.67, 0.13, 1.0), metallic=0.0, roughness=0.20,
            emission=(1.0, 0.667, 0.133, 1.0), emission_strength=1.5
        ),
        "door_warning_red": dict(
            base_color=(0.85, 0.04, 0.04, 1.0), metallic=0.0, roughness=0.15,
            emission=(1.0, 0.06, 0.04, 1.0), emission_strength=0.8
        ),

        # --- ДВИГАТЕЛЬ 54° V6 X25XE (ЧУГУННЫЙ БЛОК + DUAL-RAM), GETRAG R25/R28 И ХОДОВАЯ RWD ---
        "cast_iron_block": dict(
            base_color=(0.125, 0.130, 0.140, 1.0), metallic=0.76, roughness=0.56,
            proc_noise_scale=180.0, proc_bump=0.13
        ),
        "cast_aluminum": dict(
            base_color=(0.58, 0.60, 0.63, 1.0), metallic=0.88, roughness=0.35,
            proc_noise_scale=220.0, proc_bump=0.09
        ),
        "dual_ram_aluminum": dict(
            base_color=(0.68, 0.70, 0.73, 1.0), metallic=0.90, roughness=0.28,
            proc_noise_scale=200.0, proc_bump=0.07
        ),
        "valve_cover_black": dict(
            base_color=(0.048, 0.050, 0.056, 1.0), metallic=0.10, roughness=0.44,
            proc_noise_scale=260.0, proc_bump=0.07
        ),
        "machined_aluminum": dict(
            base_color=(0.84, 0.86, 0.89, 1.0), metallic=0.95, roughness=0.15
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
            base_color=(0.44, 0.46, 0.49, 1.0), metallic=0.78, roughness=0.34, coat=0.35
        ),
        "friction_pad": dict(
            base_color=(0.18, 0.15, 0.12, 1.0), metallic=0.15, roughness=0.86,
            proc_noise_scale=300.0, proc_bump=0.15
        ),
        "chassis_black": dict(
            base_color=(0.06, 0.062, 0.068, 1.0), metallic=0.25, roughness=0.46
        ),
        "underbody_coating": dict(
            base_color=(0.09, 0.092, 0.095, 1.0), metallic=0.05, roughness=0.84,
            proc_noise_scale=140.0, proc_bump=0.22
        ),
        "heat_shield": dict(
            base_color=(0.74, 0.75, 0.76, 1.0), metallic=0.90, roughness=0.32,
            proc_noise_scale=90.0, proc_bump=0.14
        ),
        # Табличка верхнего впуска OPEL ECOTEC · V6 2.5 24V
        "ecotec_v6_badge": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.18, roughness=0.34, tex_file="ecotec_v6_badge.png"
        ),
        "tank_translucent": dict(
            base_color=(0.86, 0.85, 0.80, 1.0), metallic=0.0, roughness=0.35, alpha=0.68
        ),
        "coolant_gm_pink": dict(
            base_color=(0.86, 0.18, 0.24, 1.0), metallic=0.0, roughness=0.10, alpha=0.84
        ),
        "cap_blue": dict(base_color=(0.06, 0.28, 0.74, 1.0), roughness=0.38),
        "cap_green": dict(base_color=(0.08, 0.42, 0.16, 1.0), roughness=0.42),
        "cap_yellow": dict(base_color=(0.85, 0.68, 0.06, 1.0), roughness=0.38),
        "dipstick_yellow": dict(base_color=(0.90, 0.72, 0.05, 1.0), roughness=0.34),
        "wire_red": dict(base_color=(0.72, 0.06, 0.06, 1.0), roughness=0.45),
        "wire_blue": dict(base_color=(0.08, 0.24, 0.72, 1.0), roughness=0.45),
        "hdpe_tank": dict(base_color=(0.05, 0.052, 0.055, 1.0), roughness=0.58),
    }

    if name not in defs:
        raise KeyError(f"Unknown material: {name}")
    return _make_mat(name, **defs[name])
