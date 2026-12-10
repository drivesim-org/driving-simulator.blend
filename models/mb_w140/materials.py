# -*- coding: utf-8 -*-
"""
Библиотека PBR-материалов для Blender 5.3+ (EEVEE / Cycles / glTF)
для Mercedes-Benz S-Class W140 (1996–1998 Facelift) · S 500 (V8 M119, 5.0L, 320 л.с., RWD):
- Polarweiß (149) + контрастная светло-серебристо-серая нижняя «листва» Sacco-Bretter (Atlasgrau/Alabaster);
- Полированный хром Mercedes (решётка, 3D-звезда на капоте и крышке, окантовка окон, полоса листвы и бамперов);
- Большие рифлёные прямоугольные фары W140 + белые угловые поворотники (1996–1998) +
  ребристые двухцветные задние фонари W140 (рубиновый низ + белая/дымчатая верхняя секция);
- Роскошный салон S-Class W140: кожа Champignon / Creme-Beige + тёмно-антрацитовый верх торпедо +
  глубоко полированный тёмный корень ореха Wurzelnuss + 3-шкальная приборка W140 + KLA + Exquisit RDS;
- Металлы продольного 90° V8 M119, 5-АКПП Mercedes 722.6 и ходовой RWD Raumlenkerachse.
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
        # --- ЭКСТЕРЬЕР MERCEDES-BENZ S-CLASS W140 (Polarweiß 149 + Sacco-Bretter) ---
        "paint_polar_white": dict(
            base_color=(0.915, 0.920, 0.912, 1.0), metallic=0.03, roughness=0.13,
            coat=1.0, coat_rough=0.025, specular=0.62
        ),
        "paint_white_inner": dict(
            base_color=(0.86, 0.865, 0.858, 1.0), metallic=0.02, roughness=0.28,
            coat=0.35, coat_rough=0.10
        ),
        # Знаменитая светло-серебристо-серая нижняя «листва» Sacco-Bretter и бамперы (Atlasgrau / Alabaster Kontrastlack!)
        "paint_sacco_grey": dict(
            base_color=(0.46, 0.48, 0.51, 1.0), metallic=0.45, roughness=0.22,
            coat=0.72, coat_rough=0.07, specular=0.58
        ),
        "chrome": dict(
            base_color=(0.96, 0.97, 0.99, 1.0), metallic=1.0, roughness=0.04, coat=0.25
        ),
        "grille_dark_mesh": dict(
            base_color=(0.045, 0.048, 0.054, 1.0), metallic=0.22, roughness=0.42
        ),
        "mb_wreath_blue": dict(
            base_color=(0.03, 0.11, 0.34, 1.0), metallic=0.25, roughness=0.18, coat=0.9,
            tex_file="mb_wreath_emblem.png"
        ),
        "gloss_black": dict(
            base_color=(0.016, 0.017, 0.020, 1.0), metallic=0.06, roughness=0.08, coat=0.92, coat_rough=0.025
        ),
        "trim_black_matte": dict(
            base_color=(0.044, 0.046, 0.050, 1.0), metallic=0.0, roughness=0.68,
            proc_noise_scale=280.0, proc_bump=0.06
        ),
        "rubber_black": dict(
            base_color=(0.028, 0.029, 0.032, 1.0), metallic=0.0, roughness=0.78,
            proc_noise_scale=180.0, proc_bump=0.04
        ),
        "tire_rubber": dict(
            base_color=(0.020, 0.021, 0.024, 1.0), metallic=0.0, roughness=0.72,
            specular=0.45, proc_noise_scale=240.0, proc_bump=0.09
        ),
        "alloy_silver": dict(
            base_color=(0.84, 0.86, 0.90, 1.0), metallic=0.95, roughness=0.11, coat=0.70, coat_rough=0.03
        ),
        # Большие рифлёные стеклянные фары W140 + белые прозрачные угловые поворотники (1996–1998 Facelift!)
        "glass_headlight_fluted": dict(
            base_color=(0.24, 0.27, 0.30, 1.0), metallic=0.05, roughness=0.045,
            ior=1.52, alpha=0.15, coat=1.0, coat_rough=0.012, specular=1.0,
            bump_file="headlight_fluted_bump.png", bump_strength=0.32
        ),
        "glass_turn_clear": dict(
            base_color=(0.62, 0.65, 0.68, 1.0), metallic=0.08, roughness=0.09,
            ior=1.50, alpha=0.34, coat=0.95, coat_rough=0.02, specular=0.85,
            bump_file="headlight_fluted_bump.png", bump_strength=0.22
        ),
        "glass_headlight": dict(
            base_color=(0.14, 0.16, 0.19, 1.0), metallic=0.0, roughness=0.02,
            ior=1.52, alpha=0.11, coat=1.0, coat_rough=0.008, specular=1.0
        ),
        "mirror_chrome": dict(
            base_color=(0.98, 0.985, 0.99, 1.0), metallic=1.0, roughness=0.025
        ),
        "headlight_dark_chrome": dict(
            base_color=(0.12, 0.13, 0.14, 1.0), metallic=0.82, roughness=0.20, coat=0.35
        ),
        "amber_bulb": dict(
            base_color=(0.96, 0.44, 0.02, 1.0), metallic=0.15, roughness=0.10, coat=0.8,
            emission=(1.0, 0.46, 0.02, 1.0), emission_strength=0.52
        ),
        "xenon_bulb": dict(
            base_color=(0.82, 0.90, 1.0, 1.0), metallic=0.20, roughness=0.04, coat=1.0,
            emission=(0.86, 0.92, 1.0, 1.0), emission_strength=0.38
        ),
        # Ребристые двухцветные задние фонари W140 (насыщенный рубиновый низ + дымчато-белый верх + центральная планка!)
        "taillight_red": dict(
            base_color=(0.44, 0.002, 0.004, 1.0), metallic=0.04, roughness=0.22,
            ior=1.50, alpha=1.0, coat=0.28, coat_rough=0.12, specular=0.28,
            bump_file="taillight_w140_ribs_bump.png", bump_strength=0.32,
            emission=(0.42, 0.005, 0.005, 1.0), emission_strength=0.28
        ),
        "taillight_reflector_red": dict(
            base_color=(0.58, 0.006, 0.008, 1.0), metallic=0.26, roughness=0.20,
            coat=0.40, coat_rough=0.10, bump_file="taillight_w140_ribs_bump.png", bump_strength=0.30,
            emission=(0.46, 0.006, 0.006, 1.0), emission_strength=0.20
        ),
        "taillight_smoked_white": dict(
            base_color=(0.64, 0.66, 0.69, 1.0), metallic=0.14, roughness=0.20,
            ior=1.50, alpha=1.0, coat=0.38, coat_rough=0.09, specular=0.38,
            bump_file="taillight_w140_ribs_bump.png", bump_strength=0.32,
            emission=(0.48, 0.50, 0.54, 1.0), emission_strength=0.10
        ),
        "taillight_center_strip": dict(
            base_color=(0.46, 0.42, 0.40, 1.0), metallic=0.22, roughness=0.20,
            ior=1.50, alpha=1.0, coat=0.48, coat_rough=0.08, specular=0.44,
            bump_file="taillight_w140_ribs_bump.png", bump_strength=0.26
        ),
        "badge_red": dict(
            base_color=(0.82, 0.03, 0.03, 1.0), metallic=0.35, roughness=0.12, coat=1.0
        ),
        # Штутгартский еврономер S W1 498 (TÜV 00) + рамка DriveSim.org + винил + короб Driving School
        "license_plate": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.20, roughness=0.26, coat=0.35, coat_rough=0.12,
            tex_file="license_plate_de.png", bump_file="license_plate_de_bump.png", bump_strength=0.28
        ),
        "plate_holder_drivesim": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.45,
            tex_file="plate_holder_drivesim.png"
        ),
        "decal_drivesim": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.32,
            coat=0.18, coat_rough=0.14, tex_file="drivesim_decal.png", use_tex_alpha=True
        ),
        "roof_sign_driving_school": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.44,
            coat=0.10, coat_rough=0.20, tex_file="driving_school_sign.png", emission_strength=0.14
        ),
        "roof_sign_frame_blue": dict(
            base_color=(0.03, 0.09, 0.24, 1.0), metallic=0.12, roughness=0.22, coat=0.8, coat_rough=0.04
        ),

        # --- РОСКОШНЫЙ САЛОН MERCEDES-BENZ S-CLASS W140 (Champignon / Anthracite / Wurzelnuss) ---
        "interior_dash_top": dict(
            base_color=(0.068, 0.066, 0.064, 1.0), metallic=0.0, roughness=0.54,
            proc_noise_scale=320.0, proc_bump=0.05
        ),
        "champignon_plastic": dict(
            base_color=(0.64, 0.59, 0.51, 1.0), metallic=0.0, roughness=0.50,
            proc_noise_scale=260.0, proc_bump=0.04
        ),
        "champignon_leather": dict(
            base_color=(0.70, 0.64, 0.55, 1.0), metallic=0.0, roughness=0.36,
            coat=0.18, coat_rough=0.26, sheen=0.10,
            bump_file="champignon_leather_bump.png", bump_strength=0.07
        ),
        "champignon_perforated": dict(
            base_color=(0.67, 0.61, 0.52, 1.0), metallic=0.0, roughness=0.44,
            sheen=0.18, tex_file="champignon_perforated.png",
            bump_file="champignon_leather_bump.png", bump_strength=0.08
        ),
        # Полированный тёмный корень ореха Mercedes Wurzelnuss (глубокий янтарно-ореховый глянец!)
        "wood_wurzelnuss": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.02, roughness=0.07,
            coat=1.0, coat_rough=0.022, specular=0.68, tex_file="wood_wurzelnuss.png"
        ),
        "champignon_headliner": dict(
            base_color=(0.82, 0.79, 0.73, 1.0), metallic=0.0, roughness=0.92, sheen=0.35
        ),
        "champignon_carpet": dict(
            base_color=(0.44, 0.40, 0.34, 1.0), metallic=0.0, roughness=0.95,
            proc_noise_scale=420.0, proc_bump=0.14
        ),
        "trunk_carpet": dict(
            base_color=(0.14, 0.145, 0.155, 1.0), metallic=0.0, roughness=0.94,
            proc_noise_scale=380.0, proc_bump=0.12
        ),
        "black_leather": dict(
            base_color=(0.042, 0.044, 0.048, 1.0), metallic=0.0, roughness=0.38,
            coat=0.16, coat_rough=0.28, bump_file="champignon_leather_bump.png", bump_strength=0.05
        ),
        "seatbelt_champignon": dict(
            base_color=(0.54, 0.49, 0.42, 1.0), metallic=0.0, roughness=0.76, sheen=0.22
        ),
        # Приборка W140, климат KLA (21.5°C), магнитола Mercedes-Benz Exquisit RDS
        "gauge_cluster": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.22,
            tex_file="gauge_cluster_w140.png", emission_strength=0.64
        ),
        "kla_climate_screen": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.22,
            tex_file="kla_climate_w140.png", emission_strength=0.52
        ),
        "exquisit_radio_screen": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.22,
            tex_file="mb_exquisit_rds.png", emission_strength=0.52
        ),
        "amber_led": dict(
            base_color=(1.0, 0.56, 0.10, 1.0), metallic=0.0, roughness=0.16,
            emission=(1.0, 0.58, 0.12, 1.0), emission_strength=1.20
        ),
        "door_warning_red": dict(
            base_color=(0.88, 0.04, 0.04, 1.0), metallic=0.0, roughness=0.15,
            emission=(1.0, 0.06, 0.04, 1.0), emission_strength=0.80
        ),

        # --- ДВИГАТЕЛЬ V8 M119 (5.0L 32V), 5-АКПП 722.6 И ХОДОВАЯ RWD ---
        "cast_iron_block": dict(
            base_color=(0.14, 0.145, 0.155, 1.0), metallic=0.78, roughness=0.56,
            proc_noise_scale=180.0, proc_bump=0.12
        ),
        "cast_aluminum": dict(
            base_color=(0.56, 0.58, 0.61, 1.0), metallic=0.88, roughness=0.36,
            proc_noise_scale=220.0, proc_bump=0.09
        ),
        "magnesium_cover": dict(
            base_color=(0.30, 0.32, 0.35, 1.0), metallic=0.72, roughness=0.36,
            coat=0.25, proc_noise_scale=240.0, proc_bump=0.07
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
            base_color=(0.86, 0.42, 0.20, 1.0), metallic=0.98, roughness=0.20
        ),
        "exhaust_cast_iron": dict(
            base_color=(0.26, 0.19, 0.15, 1.0), metallic=0.75, roughness=0.64,
            proc_noise_scale=220.0, proc_bump=0.14
        ),
        "exhaust_steel": dict(
            base_color=(0.48, 0.44, 0.40, 1.0), metallic=0.86, roughness=0.38,
            proc_noise_scale=160.0, proc_bump=0.06
        ),
        "heat_shield": dict(
            base_color=(0.72, 0.74, 0.76, 1.0), metallic=0.92, roughness=0.34,
            proc_noise_scale=260.0, proc_bump=0.18
        ),
        "brake_rotor": dict(
            base_color=(0.72, 0.74, 0.76, 1.0), metallic=0.96, roughness=0.24,
            tex_file="brake_rotor_tex.png"
        ),
        "brake_caliper": dict(
            base_color=(0.24, 0.26, 0.29, 1.0), metallic=0.84, roughness=0.32, coat=0.25
        ),
        "friction_pad": dict(
            base_color=(0.14, 0.13, 0.12, 1.0), metallic=0.15, roughness=0.82,
            proc_noise_scale=300.0, proc_bump=0.15
        ),
        "chassis_black": dict(
            base_color=(0.062, 0.065, 0.070, 1.0), metallic=0.25, roughness=0.46
        ),
        "underbody_coating": dict(
            base_color=(0.085, 0.088, 0.092, 1.0), metallic=0.05, roughness=0.84,
            proc_noise_scale=240.0, proc_bump=0.22
        ),
        "hdpe_tank": dict(
            base_color=(0.05, 0.052, 0.056, 1.0), metallic=0.0, roughness=0.58
        ),
        "tank_translucent": dict(
            base_color=(0.86, 0.85, 0.80, 1.0), metallic=0.0, roughness=0.32,
            transmission=0.22, alpha=0.86
        ),
        "coolant_blue": dict(
            base_color=(0.06, 0.44, 0.78, 1.0), metallic=0.0, roughness=0.12,
            emission=(0.04, 0.30, 0.56, 1.0), emission_strength=0.16
        ),
        "washer_blue": dict(
            base_color=(0.06, 0.38, 0.82, 1.0), metallic=0.0, roughness=0.14
        ),
        "wire_red": dict(
            base_color=(0.76, 0.05, 0.05, 1.0), metallic=0.0, roughness=0.45
        ),
        "wire_blue": dict(
            base_color=(0.06, 0.22, 0.72, 1.0), metallic=0.0, roughness=0.45
        ),
        "dipstick_red": dict(
            base_color=(0.85, 0.10, 0.08, 1.0), metallic=0.0, roughness=0.32, coat=0.3
        ),
        "engine_cover_v8": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.12, roughness=0.38,
            tex_file="m119_engine_badge.png"
        ),
        "atf_fluid_red": dict(
            base_color=(0.68, 0.04, 0.08, 1.0), metallic=0.0, roughness=0.12
        ),
    }

    if name not in defs:
        return _make_mat(name)
    return _make_mat(name, **defs[name])
