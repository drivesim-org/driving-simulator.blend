# -*- coding: utf-8 -*-
"""
Библиотека PBR-материалов для Blender 5.3.1 (EEVEE / Cycles / glTF)
флагманского седана BMW 7 Series E38 (1998 Facelift) · 740i (V8 M62B44, RWD):
- Кузов Alpinweiß III (300) с глубоким глянцем clearcoat + Chrom-Line;
- Рестайлинговая оптика (ксеноновые прожекторы, хрустальные L-образные задние фонари, круглые эмблемы BMW);
- Представительский салон BMW E38 (антрацитовый верх торпедо, бежевая кожа Montana Sandbeige,
  глянцевый корень ореха Vavona/Nussbaum, янтарно-оранжевая #FF6A00 приборка, 4:3 Bordmonitor, IHKA);
- Аутентичные металлы и агрегаты 90° V8 M62B44, Getrag 420G, заднего редуктора и многорычажной подвески.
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
        # --- ЭКСТЕРЬЕР BMW E38 ALPINWEISS III (300) ---
        "paint_alpine_white": dict(
            base_color=(0.935, 0.940, 0.948, 1.0), metallic=0.04, roughness=0.13,
            coat=1.0, coat_rough=0.025, specular=0.62
        ),
        "paint_white_inner": dict(
            base_color=(0.87, 0.875, 0.880, 1.0), metallic=0.02, roughness=0.28,
            coat=0.35, coat_rough=0.10
        ),
        "chrome": dict(
            base_color=(0.96, 0.97, 0.99, 1.0), metallic=1.0, roughness=0.045, coat=0.25
        ),
        "gloss_black": dict(
            base_color=(0.016, 0.017, 0.020, 1.0), metallic=0.05, roughness=0.08, coat=0.92, coat_rough=0.03
        ),
        "trim_black_matte": dict(
            base_color=(0.042, 0.044, 0.048, 1.0), metallic=0.0, roughness=0.66,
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
            base_color=(0.80, 0.82, 0.85, 1.0), metallic=0.94, roughness=0.15, coat=0.65, coat_rough=0.04
        ),
        # Круглая эмблема BMW (баварский сине-белый пропеллер в глянцевой эмали!)
        "bmw_roundel": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.18, roughness=0.10,
            coat=1.0, coat_rough=0.02, tex_file="bmw_roundel.png"
        ),
        "bmw_blue": dict(
            base_color=(0.015, 0.22, 0.62, 1.0), metallic=0.12, roughness=0.12, coat=1.0, coat_rough=0.02
        ),
        # Оптика E38 Facelift (кристальные фары, ксенон, хрустальные L-фонари)
        "glass_headlight": dict(
            base_color=(0.12, 0.14, 0.17, 1.0), metallic=0.0, roughness=0.015,
            ior=1.52, alpha=0.08, coat=1.0, coat_rough=0.008, specular=1.0
        ),
        "glass_turn_clear": dict(
            base_color=(0.84, 0.86, 0.90, 1.0), metallic=0.04, roughness=0.035,
            ior=1.52, alpha=0.18, coat=1.0, coat_rough=0.01, specular=1.0,
            bump_file="taillight_prism_bump.png", bump_strength=0.12
        ),
        "mirror_chrome": dict(
            base_color=(0.98, 0.985, 0.99, 1.0), metallic=1.0, roughness=0.022
        ),
        "headlight_dark_chrome": dict(
            base_color=(0.075, 0.080, 0.090, 1.0), metallic=0.82, roughness=0.18, coat=0.45
        ),
        "projector_lens": dict(
            base_color=(0.56, 0.74, 0.98, 1.0), metallic=0.15, roughness=0.025,
            ior=1.62, alpha=0.86, coat=1.0, coat_rough=0.01,
            emission=(0.74, 0.88, 1.0, 1.0), emission_strength=0.28
        ),
        "amber_bulb": dict(
            base_color=(0.98, 0.42, 0.02, 1.0), metallic=0.15, roughness=0.10, coat=0.8,
            emission=(1.0, 0.45, 0.02, 1.0), emission_strength=0.55
        ),
        "taillight_red": dict(
            base_color=(0.50, 0.008, 0.010, 1.0), metallic=0.0, roughness=0.025,
            ior=1.52, alpha=0.60, coat=1.0, coat_rough=0.01, specular=1.0,
            emission=(0.45, 0.006, 0.006, 1.0), emission_strength=0.16
        ),
        "taillight_reflector_red": dict(
            base_color=(0.66, 0.010, 0.012, 1.0), metallic=0.22, roughness=0.22,
            coat=0.78, coat_rough=0.05, bump_file="taillight_prism_bump.png", bump_strength=0.30,
            emission=(0.52, 0.008, 0.008, 1.0), emission_strength=0.16
        ),
        "taillight_clear": dict(
            base_color=(0.86, 0.88, 0.92, 1.0), metallic=0.05, roughness=0.035,
            ior=1.50, alpha=0.22, coat=1.0, coat_rough=0.015, specular=1.0,
            bump_file="taillight_prism_bump.png", bump_strength=0.12
        ),
        "badge_red": dict(
            base_color=(0.78, 0.03, 0.03, 1.0), metallic=0.32, roughness=0.12, coat=1.0
        ),
        # Госномер Мюнхена M E3 898 (TÜV 00) и брендинг DriveSim.org / Driving School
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

        # --- ПРЕДСТАВИТЕЛЬСКИЙ САЛОН BMW E38 (SAND-BEIGE + VAVONA WALNUT + ЯНТАРЬ #FF6A00) ---
        "interior_dash_top": dict(
            base_color=(0.048, 0.050, 0.054, 1.0), metallic=0.0, roughness=0.58,
            proc_noise_scale=320.0, proc_bump=0.055
        ),
        "beige_leather": dict(
            base_color=(0.79, 0.72, 0.59, 1.0), metallic=0.0, roughness=0.38,
            coat=0.20, coat_rough=0.28, sheen=0.12,
            bump_file="beige_leather_bump.png", bump_strength=0.075
        ),
        "beige_velour": dict(
            base_color=(0.72, 0.64, 0.51, 1.0), metallic=0.0, roughness=0.82,
            sheen=0.55, tex_file="beige_velour_tex.png",
            proc_noise_scale=360.0, proc_bump=0.07
        ),
        "beige_plastic": dict(
            base_color=(0.74, 0.66, 0.53, 1.0), metallic=0.0, roughness=0.54,
            proc_noise_scale=260.0, proc_bump=0.04
        ),
        "beige_headliner": dict(
            base_color=(0.84, 0.80, 0.72, 1.0), metallic=0.0, roughness=0.90, sheen=0.32
        ),
        "beige_carpet": dict(
            base_color=(0.58, 0.51, 0.41, 1.0), metallic=0.0, roughness=0.95,
            proc_noise_scale=420.0, proc_bump=0.14
        ),
        "trunk_carpet": dict(
            base_color=(0.13, 0.135, 0.145, 1.0), metallic=0.0, roughness=0.94,
            proc_noise_scale=380.0, proc_bump=0.12
        ),
        # Полированный корень ореха Vavona / Nussbaum (глубокий благородный BMW-орех с рояльным лаком!)
        "wood_vavona": dict(
            base_color=(0.42, 0.19, 0.06, 1.0), metallic=0.0, roughness=0.08,
            coat=1.0, coat_rough=0.018, tex_file="wood_vavona.png"
        ),
        "black_leather": dict(
            base_color=(0.042, 0.044, 0.048, 1.0), metallic=0.0, roughness=0.40,
            coat=0.16, coat_rough=0.28, bump_file="beige_leather_bump.png", bump_strength=0.05
        ),
        "seatbelt_beige": dict(
            base_color=(0.66, 0.58, 0.46, 1.0), metallic=0.0, roughness=0.78, sheen=0.25
        ),
        # Приборная панель E38 (#FF6A00), 4:3 Bordmonitor, 2-зонный климат IHKA
        "gauge_cluster": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.22,
            tex_file="gauge_cluster_e38.png", emission_strength=0.65
        ),
        "bordmonitor_screen": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.20,
            tex_file="bordmonitor_4x3.png", emission_strength=0.55
        ),
        "ihka_climate": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.22,
            tex_file="ihka_climate_e38.png", emission_strength=0.58
        ),
        "amber_led": dict(
            base_color=(1.0, 0.42, 0.0, 1.0), metallic=0.0, roughness=0.20,
            emission=(1.0, 0.415, 0.0, 1.0), emission_strength=1.4
        ),
        "door_warning_red": dict(
            base_color=(0.85, 0.04, 0.04, 1.0), metallic=0.0, roughness=0.15,
            emission=(1.0, 0.06, 0.04, 1.0), emission_strength=0.8
        ),

        # --- ДВИГАТЕЛЬ V8 M62B44, КПП GETRAG 420G, РЕДУКТОР И ХОДОВАЯ RWD ---
        "cast_iron_block": dict(
            base_color=(0.14, 0.145, 0.155, 1.0), metallic=0.78, roughness=0.54,
            proc_noise_scale=180.0, proc_bump=0.12
        ),
        "cast_aluminum": dict(
            base_color=(0.56, 0.58, 0.61, 1.0), metallic=0.88, roughness=0.36,
            proc_noise_scale=220.0, proc_bump=0.09
        ),
        "magnesium_cover": dict(
            base_color=(0.24, 0.25, 0.28, 1.0), metallic=0.65, roughness=0.42,
            proc_noise_scale=240.0, proc_bump=0.08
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
            base_color=(0.14, 0.15, 0.17, 1.0), metallic=0.65, roughness=0.34, coat=0.45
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
        # Композитная крышка V8 M62B44 ('BMW V8 · 4.4')
        "engine_cover_v8": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.10, roughness=0.40, tex_file="v8_engine_badge.png"
        ),
        "tank_translucent": dict(
            base_color=(0.86, 0.85, 0.80, 1.0), metallic=0.0, roughness=0.35, alpha=0.68
        ),
        "coolant_bmw_blue": dict(
            base_color=(0.06, 0.42, 0.78, 1.0), metallic=0.0, roughness=0.10, alpha=0.84
        ),
        "cap_blue": dict(base_color=(0.06, 0.28, 0.74, 1.0), roughness=0.38),
        "cap_green": dict(base_color=(0.08, 0.42, 0.16, 1.0), roughness=0.42),
        "cap_yellow": dict(base_color=(0.85, 0.68, 0.06, 1.0), roughness=0.38),
        "dipstick_red": dict(base_color=(0.84, 0.10, 0.08, 1.0), roughness=0.35),
        "wire_red": dict(base_color=(0.72, 0.06, 0.06, 1.0), roughness=0.45),
        "wire_blue": dict(base_color=(0.08, 0.24, 0.72, 1.0), roughness=0.45),
        "hdpe_tank": dict(base_color=(0.05, 0.052, 0.055, 1.0), roughness=0.58),
    }

    if name not in defs:
        raise KeyError(f"Unknown material: {name}")
    return _make_mat(name, **defs[name])
