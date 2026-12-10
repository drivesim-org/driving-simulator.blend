# -*- coding: utf-8 -*-
"""
Библиотека PBR-материалов для Opel Zafira A (1999 Original Shape, до-2001) · 2.0 DTI 16V (X20DTL / Y20DTH)
(Blender 5.3+ EEVEE / glTF / FBX).
Цветовая схема: Casablancaweiß (Opel 474), чёрные рейлинги, чёрные защитные молдинги дверей,
бамперов и накладки арок, хрустальные прозрачные фары Astra G / Zafira A + вертикальные задние
фонари 1999 (янтарный поворотник сверху, прозрачный ЗХ, рубиновый стоп/габарит снизу),
7-местный салон Flex7 Anthracite с янтарно-жёлтой (#FFAA22) подсветкой Opel + брендинг DriveSim.org.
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
        # --- ЭКСТЕРЬЕР OPEL CASABLANCAWEISS (474) ---
        "paint_casablanca_white": dict(
            base_color=(0.92, 0.925, 0.918, 1.0), metallic=0.04, roughness=0.13,
            coat=1.0, coat_rough=0.028, specular=0.62
        ),
        "paint_white_inner": dict(
            base_color=(0.86, 0.865, 0.858, 1.0), metallic=0.02, roughness=0.28,
            coat=0.35, coat_rough=0.10
        ),
        "chrome": dict(
            base_color=(0.96, 0.968, 0.985, 1.0), metallic=1.0, roughness=0.045, coat=0.2
        ),
        "gloss_black": dict(
            base_color=(0.018, 0.019, 0.022, 1.0), metallic=0.05, roughness=0.09, coat=0.9, coat_rough=0.03
        ),
        "trim_black_matte": dict(
            base_color=(0.042, 0.044, 0.048, 1.0), metallic=0.0, roughness=0.66,
            proc_noise_scale=280.0, proc_bump=0.06
        ),
        "trim_arch_charcoal": dict(
            base_color=(0.052, 0.054, 0.058, 1.0), metallic=0.0, roughness=0.70,
            proc_noise_scale=300.0, proc_bump=0.07
        ),
        "rubber_black": dict(
            base_color=(0.026, 0.028, 0.030, 1.0), metallic=0.0, roughness=0.78,
            proc_noise_scale=180.0, proc_bump=0.04
        ),
        "tire_rubber": dict(
            base_color=(0.020, 0.021, 0.023, 1.0), metallic=0.0, roughness=0.72,
            specular=0.45, proc_noise_scale=240.0, proc_bump=0.09
        ),
        "alloy_silver": dict(
            base_color=(0.80, 0.82, 0.85, 1.0), metallic=0.93, roughness=0.15, coat=0.6, coat_rough=0.05
        ),
        # Хрустальные прозрачные фары Opel Zafira A / Astra G (1999 — прозрачное стекло!)
        "glass_headlight_crystal": dict(
            base_color=(0.88, 0.91, 0.95, 1.0), metallic=0.0, roughness=0.022,
            ior=1.52, alpha=0.13, coat=1.0, coat_rough=0.008, specular=1.0,
            bump_file="headlight_crystal_bump.png", bump_strength=0.05
        ),
        "glass_foglight_clear": dict(
            base_color=(0.86, 0.89, 0.93, 1.0), metallic=0.0, roughness=0.028,
            ior=1.51, alpha=0.18, coat=1.0, coat_rough=0.012, specular=1.0
        ),
        "mirror_chrome": dict(
            base_color=(0.98, 0.985, 0.99, 1.0), metallic=1.0, roughness=0.025
        ),
        "headlight_dark_chrome": dict(
            base_color=(0.09, 0.095, 0.105, 1.0), metallic=0.85, roughness=0.18, coat=0.4
        ),
        "amber_bulb": dict(
            base_color=(0.96, 0.44, 0.02, 1.0), metallic=0.15, roughness=0.10, coat=0.8,
            emission=(1.0, 0.46, 0.02, 1.0), emission_strength=0.48
        ),
        "amber_repeater": dict(
            base_color=(0.92, 0.36, 0.01, 1.0), metallic=0.05, roughness=0.08, coat=1.0,
            coat_rough=0.02, emission=(0.95, 0.38, 0.01, 1.0), emission_strength=0.22
        ),
        # Вертикальные задние фонари Opel Zafira A (1999 Original Shape: янтарный верх, прозрачный ЗХ, рубиновый низ!)
        "taillight_amber": dict(
            base_color=(0.88, 0.28, 0.006, 1.0), metallic=0.0, roughness=0.08,
            ior=1.52, alpha=0.84, coat=0.82, coat_rough=0.06, specular=0.70,
            bump_file="taillight_prism_bump.png", bump_strength=0.22,
            emission=(0.86, 0.28, 0.008, 1.0), emission_strength=0.26
        ),
        "taillight_reflector_amber": dict(
            base_color=(0.95, 0.34, 0.01, 1.0), metallic=0.28, roughness=0.22,
            coat=0.55, coat_rough=0.08, bump_file="taillight_prism_bump.png", bump_strength=0.26,
            emission=(0.88, 0.32, 0.01, 1.0), emission_strength=0.22
        ),
        "taillight_clear": dict(
            base_color=(0.86, 0.89, 0.92, 1.0), metallic=0.04, roughness=0.05,
            ior=1.50, alpha=0.46, coat=0.95, coat_rough=0.02, specular=0.95,
            bump_file="taillight_prism_bump.png", bump_strength=0.22,
            emission=(0.80, 0.84, 0.88, 1.0), emission_strength=0.14
        ),
        "taillight_reflector_clear": dict(
            base_color=(0.88, 0.90, 0.93, 1.0), metallic=0.72, roughness=0.16,
            coat=0.45, bump_file="taillight_prism_bump.png", bump_strength=0.24
        ),
        "taillight_red": dict(
            base_color=(0.48, 0.005, 0.007, 1.0), metallic=0.0, roughness=0.08,
            ior=1.52, alpha=0.86, coat=0.82, coat_rough=0.06, specular=0.70,
            bump_file="taillight_prism_bump.png", bump_strength=0.20,
            emission=(0.52, 0.006, 0.008, 1.0), emission_strength=0.26
        ),
        "taillight_reflector_red": dict(
            base_color=(0.64, 0.008, 0.010, 1.0), metallic=0.24, roughness=0.24,
            coat=0.55, coat_rough=0.08, bump_file="taillight_prism_bump.png", bump_strength=0.26,
            emission=(0.56, 0.008, 0.010, 1.0), emission_strength=0.22
        ),
        "badge_red": dict(
            base_color=(0.78, 0.03, 0.03, 1.0), metallic=0.35, roughness=0.12, coat=1.0
        ),
        "license_plate": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.20, roughness=0.26, coat=0.35, coat_rough=0.12,
            tex_file="zafira_license_plate_de.png", bump_file="zafira_license_plate_de_bump.png", bump_strength=0.28
        ),
        "plate_holder_drivesim": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.45,
            tex_file="plate_holder_drivesim.png"
        ),
        "decal_drivesim": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.38,
            coat=0.0, specular=0.25, tex_file="drivesim_decal.png", use_tex_alpha=True
        ),
        "roof_sign_driving_school": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.44,
            coat=0.10, coat_rough=0.20, tex_file="driving_school_sign.png", emission_strength=0.14
        ),
        "roof_sign_frame_blue": dict(
            base_color=(0.03, 0.09, 0.24, 1.0), metallic=0.12, roughness=0.22, coat=0.8, coat_rough=0.04
        ),

        # --- ИНТЕРЬЕР OPEL ZAFIRA A (1999) — 7-МЕСТНЫЙ FLEX7 С ЯНТАРНОЙ (#FFAA22) ПОДСВЕТКОЙ ---
        "interior_dash_top": dict(
            base_color=(0.056, 0.058, 0.064, 1.0), metallic=0.0, roughness=0.58,
            proc_noise_scale=320.0, proc_bump=0.05
        ),
        "interior_grey_plastic": dict(
            base_color=(0.175, 0.185, 0.202, 1.0), metallic=0.0, roughness=0.56,
            proc_noise_scale=260.0, proc_bump=0.04
        ),
        "interior_light_grey": dict(
            base_color=(0.56, 0.58, 0.60, 1.0), metallic=0.0, roughness=0.62,
            proc_noise_scale=240.0, proc_bump=0.04
        ),
        "seat_bolster_dark": dict(
            base_color=(0.085, 0.090, 0.100, 1.0), metallic=0.0, roughness=0.82, sheen=0.45,
            bump_file="zafira_leather_bump.png", bump_strength=0.06
        ),
        "seat_center_fabric": dict(
            base_color=(0.28, 0.30, 0.34, 1.0), metallic=0.0, roughness=0.92, sheen=0.65,
            tex_file="zafira_fabric_tex.png", proc_noise_scale=360.0, proc_bump=0.08
        ),
        "headliner_grey": dict(
            base_color=(0.72, 0.73, 0.74, 1.0), metallic=0.0, roughness=0.92, sheen=0.30
        ),
        "carpet_anthracite": dict(
            base_color=(0.085, 0.090, 0.098, 1.0), metallic=0.0, roughness=0.95,
            proc_noise_scale=420.0, proc_bump=0.14
        ),
        "trunk_carpet": dict(
            base_color=(0.105, 0.110, 0.120, 1.0), metallic=0.0, roughness=0.94,
            proc_noise_scale=380.0, proc_bump=0.12
        ),
        "black_leather": dict(
            base_color=(0.040, 0.042, 0.046, 1.0), metallic=0.0, roughness=0.40,
            coat=0.16, coat_rough=0.28, bump_file="zafira_leather_bump.png", bump_strength=0.05
        ),
        "seatbelt_black": dict(
            base_color=(0.05, 0.052, 0.056, 1.0), metallic=0.0, roughness=0.76, sheen=0.25
        ),
        "gauge_cluster": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.20,
            tex_file="zafira_gauge_cluster.png", emission_strength=0.72
        ),
        "mid_tid_display": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.20,
            tex_file="zafira_mid_tid_display.png", emission_strength=0.76
        ),
        "cdr500_radio": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.24,
            tex_file="zafira_cdr500_radio.png", emission_strength=0.52
        ),
        "manual_ac_panel": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.26,
            tex_file="zafira_manual_ac.png", emission_strength=0.48
        ),
        "door_warning_red": dict(
            base_color=(0.85, 0.04, 0.04, 1.0), metallic=0.0, roughness=0.15,
            emission=(1.0, 0.06, 0.04, 1.0), emission_strength=0.8
        ),

        # --- МЕХАНИКА GM T-PLATFORM, OPEL ECOTEC 2.0 DTI 16V (X20DTL / Y20DTH), 5-МКПП F23 ---
        "cast_iron_block": dict(
            base_color=(0.13, 0.135, 0.145, 1.0), metallic=0.78, roughness=0.56,
            proc_noise_scale=180.0, proc_bump=0.12
        ),
        "cast_aluminum": dict(
            base_color=(0.56, 0.58, 0.61, 1.0), metallic=0.88, roughness=0.38,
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
            base_color=(0.50, 0.48, 0.45, 1.0), metallic=0.86, roughness=0.40
        ),
        "brake_rotor": dict(
            base_color=(0.70, 0.71, 0.73, 1.0), metallic=0.92, roughness=0.26, tex_file="brake_rotor_tex.png"
        ),
        "brake_caliper": dict(
            base_color=(0.38, 0.39, 0.40, 1.0), metallic=0.80, roughness=0.44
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
        "engine_cover_ecotec": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.06, roughness=0.42, tex_file="zafira_ecotec_dti_cover.png"
        ),
        "tank_translucent": dict(
            base_color=(0.86, 0.84, 0.78, 1.0), metallic=0.0, roughness=0.35, alpha=0.68
        ),
        "coolant_dexcool": dict(
            base_color=(0.88, 0.18, 0.10, 1.0), metallic=0.0, roughness=0.10, alpha=0.82
        ),
        "cap_blue": dict(
            base_color=(0.04, 0.32, 0.78, 1.0), metallic=0.0, roughness=0.38
        ),
        "cap_yellow": dict(
            base_color=(0.92, 0.74, 0.04, 1.0), metallic=0.0, roughness=0.36
        ),
        "dipstick_yellow": dict(
            base_color=(0.94, 0.70, 0.04, 1.0), metallic=0.0, roughness=0.34
        ),
        "wire_red": dict(
            base_color=(0.78, 0.06, 0.05, 1.0), metallic=0.0, roughness=0.48
        ),
        "timing_chain_steel": dict(
            base_color=(0.36, 0.37, 0.39, 1.0), metallic=0.92, roughness=0.32
        ),
        "serpentine_belt": dict(
            base_color=(0.032, 0.034, 0.036, 1.0), metallic=0.0, roughness=0.82
        ),
        "fuel_tank_hdpe": dict(
            base_color=(0.075, 0.078, 0.082, 1.0), metallic=0.0, roughness=0.60
        ),
    }

    params = defs.get(name, dict(base_color=(0.6, 0.6, 0.6, 1.0), roughness=0.5))
    return _make_mat(name, **params)
