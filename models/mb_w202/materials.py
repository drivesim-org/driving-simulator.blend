# -*- coding: utf-8 -*-
"""
Библиотека PBR-материалов для Blender 5.3.1 (EEVEE / Cycles / glTF)
модели Mercedes-Benz C-Class W202 (1997 Facelift / Mopf) · C 220 CDI (OM 611, RWD):
- Кузов: Polarweiß (149), зеркальный хром Mercedes, рифлёное стекло фар W202, белые поворотники Mopf 1997,
  затемнённые ребристые треугольные фонари Mopf 1997 (рубиновый низ + дымчато-тёмный верх);
- Салон: классическая двухцветная отделка W202 (антрацит + Quarz/светло-серый + полированное дерево Zebrano / Wurzelnuss),
  3-шкальная приборка W202, магнитола Mercedes-Benz Audio 10 RDS, 2-зонный климат с колёсиками 21°C;
- Двигатель OM 611 Common Rail 16V, трансмиссия 5-МКПП 717.4, кардан, редуктор, подвеска и выхлоп.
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
            bump.inputs["Distance"].default_value = 0.0025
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
        # --- ЭКСТЕРЬЕР MERCEDES-BENZ W202 (Polarweiß 149) ---
        "paint_polar_white": dict(
            base_color=(0.935, 0.940, 0.942, 1.0), metallic=0.04, roughness=0.13,
            coat=1.0, coat_rough=0.025, specular=0.62
        ),
        "paint_white_inner": dict(
            base_color=(0.87, 0.875, 0.878, 1.0), metallic=0.02, roughness=0.28,
            coat=0.35, coat_rough=0.10
        ),
        "chrome": dict(
            base_color=(0.96, 0.97, 0.985, 1.0), metallic=1.0, roughness=0.045, coat=0.25
        ),
        "grille_grey_mopf": dict(
            base_color=(0.024, 0.026, 0.030, 1.0), metallic=0.14, roughness=0.46, coat=0.18
        ),
        "mb_rosette_blue": dict(
            base_color=(0.02, 0.12, 0.36, 1.0), metallic=0.25, roughness=0.14, coat=1.0,
            tex_file="mb_rosette.png"
        ),
        "gloss_black": dict(
            base_color=(0.016, 0.017, 0.020, 1.0), metallic=0.05, roughness=0.08, coat=0.92, coat_rough=0.03
        ),
        "trim_black_matte": dict(
            base_color=(0.042, 0.044, 0.048, 1.0), metallic=0.0, roughness=0.68,
            proc_noise_scale=280.0, proc_bump=0.06
        ),
        "rubber_black": dict(
            base_color=(0.026, 0.027, 0.029, 1.0), metallic=0.0, roughness=0.78,
            proc_noise_scale=180.0, proc_bump=0.04
        ),
        "tire_rubber": dict(
            base_color=(0.020, 0.021, 0.023, 1.0), metallic=0.0, roughness=0.72,
            specular=0.45, proc_noise_scale=240.0, proc_bump=0.09
        ),
        "alloy_silver": dict(
            base_color=(0.80, 0.82, 0.85, 1.0), metallic=0.92, roughness=0.17, coat=0.65, coat_rough=0.05
        ),

        # --- ОПТИКА W202 (1997 Mopf) ---
        # Рифлёное прозрачное стекло основных фар W202 (классическая оптика Bosch/Valeo!)
        "glass_headlight": dict(
            base_color=(0.14, 0.16, 0.19, 1.0), metallic=0.0, roughness=0.025,
            ior=1.52, alpha=0.16, coat=1.0, coat_rough=0.012, specular=1.0,
            bump_file="headlight_fluted_bump.png", bump_strength=0.16
        ),
        # Прозрачный белый угловой поворотник W202 Mopf 1997 (как на фото 02!)
        "glass_turn_clear": dict(
            base_color=(0.74, 0.77, 0.80, 1.0), metallic=0.0, roughness=0.035,
            ior=1.52, alpha=0.34, coat=1.0, coat_rough=0.015, specular=1.0,
            bump_file="headlight_fluted_bump.png", bump_strength=0.14
        ),
        "mirror_chrome": dict(
            base_color=(0.98, 0.985, 0.99, 1.0), metallic=1.0, roughness=0.025
        ),
        "headlight_dark_chrome": dict(
            base_color=(0.10, 0.105, 0.115, 1.0), metallic=0.82, roughness=0.20, coat=0.40
        ),
        "bulb_halogen": dict(
            base_color=(0.96, 0.94, 0.88, 1.0), metallic=0.10, roughness=0.08, coat=0.8,
            emission=(1.0, 0.96, 0.85, 1.0), emission_strength=0.45
        ),
        "amber_bulb": dict(
            base_color=(0.96, 0.44, 0.02, 1.0), metallic=0.15, roughness=0.10, coat=0.8,
            emission=(1.0, 0.45, 0.03, 1.0), emission_strength=0.38
        ),
        # Задние треугольно-клиновидные фонари W202 Mopf (фото 03!):
        # 1) Рубиново-красный низ (габарит / стоп / катафот) — сочный глубокий рубин без белых полос и бликов!
        "taillight_red": dict(
            base_color=(0.48, 0.004, 0.006, 1.0), metallic=0.0, roughness=0.18,
            ior=1.46, alpha=0.90, coat=0.18, coat_rough=0.15, specular=0.18,
            bump_file="taillight_mopf_rib_bump.png", bump_strength=0.06,
            emission=(0.52, 0.004, 0.006, 1.0), emission_strength=0.24
        ),
        "taillight_reflector_red": dict(
            base_color=(0.58, 0.006, 0.008, 1.0), metallic=0.12, roughness=0.38,
            coat=0.15, coat_rough=0.14, bump_file="taillight_mopf_rib_bump.png", bump_strength=0.08,
            emission=(0.46, 0.005, 0.006, 1.0), emission_strength=0.18
        ),
        # 2) Затемнённая дымчато-тёмная ребристая верхняя секция Mopf 1997 (глубокий smoked Mopf — 1-в-1 с фото 03!)
        "taillight_smoked_mopf": dict(
            base_color=(0.010, 0.009, 0.011, 1.0), metallic=0.0, roughness=0.22,
            ior=1.45, alpha=0.92, coat=0.14, coat_rough=0.18, specular=0.14,
            bump_file="taillight_mopf_rib_bump.png", bump_strength=0.07
        ),
        "taillight_smoked_reflector": dict(
            base_color=(0.020, 0.018, 0.020, 1.0), metallic=0.08, roughness=0.52,
            coat=0.10, bump_file="taillight_mopf_rib_bump.png", bump_strength=0.08
        ),
        "badge_red": dict(
            base_color=(0.74, 0.025, 0.025, 1.0), metallic=0.10, roughness=0.18, coat=0.85,
            emission=(0.55, 0.02, 0.02, 1.0), emission_strength=0.10
        ),
        "door_warning_red": dict(
            base_color=(0.82, 0.02, 0.02, 1.0), metallic=0.0, roughness=0.12, coat=0.9,
            emission=(0.85, 0.04, 0.02, 1.0), emission_strength=0.55
        ),

        # --- БРЕНДИНГ DRIVESIM.ORG + DRIVING SCHOOL + НОМЕР S C2 097 ---
        "license_plate": dict(
            base_color=(0.95, 0.95, 0.95, 1.0), metallic=0.15, roughness=0.22, coat=0.45,
            tex_file="license_plate_de.png", bump_file="license_plate_bump.png", bump_strength=0.16
        ),
        "plate_holder_drivesim": dict(
            base_color=(0.04, 0.04, 0.045, 1.0), metallic=0.0, roughness=0.45, coat=0.25,
            tex_file="plate_holder_drivesim.png"
        ),
        "decal_drivesim": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.04, roughness=0.16, coat=0.85,
            tex_file="drivesim_decal.png", use_tex_alpha=True
        ),
        "roof_sign_driving_school": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.24, coat=0.55,
            tex_file="driving_school_sign.png", emission_strength=0.04
        ),
        "roof_sign_frame_blue": dict(
            base_color=(0.03, 0.14, 0.38, 1.0), metallic=0.06, roughness=0.22, coat=0.80
        ),

        # --- КЛАССИЧЕСКИЙ САЛОН MERCEDES-BENZ W202 (Глубокий Антрацит + тёплый Champignon/Quarz + дерево Zebrano) ---
        "interior_dash_top": dict(
            base_color=(0.038, 0.040, 0.044, 1.0), metallic=0.0, roughness=0.58,
            proc_noise_scale=300.0, proc_bump=0.07
        ),
        "black_leather": dict(
            base_color=(0.028, 0.030, 0.033, 1.0), metallic=0.0, roughness=0.40, coat=0.20,
            bump_file="leather_grain_bump.png", bump_strength=0.07
        ),
        # Тёплый песочно-кварцевый салон Mercedes Champignon/Quarz (благородно контрастирует с Polarweiß 149!)
        "quartz_leather": dict(
            base_color=(0.52, 0.465, 0.405, 1.0), metallic=0.0, roughness=0.46, coat=0.14,
            sheen=0.18, bump_file="leather_grain_bump.png", bump_strength=0.06
        ),
        "quartz_velour": dict(
            base_color=(0.46, 0.415, 0.365, 1.0), metallic=0.0, roughness=0.84, sheen=0.42,
            tex_file="w202_fabric_tex.png", proc_noise_scale=220.0, proc_bump=0.05
        ),
        "quartz_plastic": dict(
            base_color=(0.44, 0.395, 0.345, 1.0), metallic=0.0, roughness=0.56,
            proc_noise_scale=260.0, proc_bump=0.05
        ),
        "quartz_carpet": dict(
            base_color=(0.24, 0.220, 0.200, 1.0), metallic=0.0, roughness=0.92, sheen=0.35,
            proc_noise_scale=420.0, proc_bump=0.10
        ),
        "quartz_headliner": dict(
            base_color=(0.66, 0.635, 0.595, 1.0), metallic=0.0, roughness=0.88, sheen=0.25,
            proc_noise_scale=320.0, proc_bump=0.04
        ),
        "seatbelt_dark": dict(
            base_color=(0.06, 0.062, 0.066, 1.0), metallic=0.0, roughness=0.78, sheen=0.20
        ),
        "trunk_carpet": dict(
            base_color=(0.11, 0.115, 0.125, 1.0), metallic=0.0, roughness=0.94, sheen=0.22,
            proc_noise_scale=420.0, proc_bump=0.11
        ),
        # Полированное полосатое дерево Mercedes Zebrano / Wurzelnuss!
        "wood_zebrano": dict(
            base_color=(0.30, 0.14, 0.05, 1.0), metallic=0.0, roughness=0.08,
            coat=1.0, coat_rough=0.02, specular=0.72, tex_file="wood_zebrano.png"
        ),
        # 3-шкальная приборка Mercedes W202 (0..240 km/h, C 220 CDI, 0..6000)
        "gauge_cluster": dict(
            base_color=(0.08, 0.08, 0.08, 1.0), metallic=0.0, roughness=0.22, coat=0.6,
            tex_file="gauge_cluster_w202.png", emission_strength=0.92
        ),
        # Штатная магнитола Mercedes-Benz Audio 10 RDS
        "audio10_rds": dict(
            base_color=(0.08, 0.08, 0.08, 1.0), metallic=0.0, roughness=0.34, coat=0.22,
            tex_file="audio10_rds.png", emission_strength=0.45
        ),
        # 2-зонная панель климата W202 (21°C)
        "climate_w202": dict(
            base_color=(0.08, 0.08, 0.08, 1.0), metallic=0.0, roughness=0.34, coat=0.20,
            tex_file="climate_w202.png", emission_strength=0.38
        ),
        # Верхний блок кнопок W202 (аварийка, подголовники, ASR/ESP, подогрев)
        "w202_switches": dict(
            base_color=(0.08, 0.08, 0.08, 1.0), metallic=0.0, roughness=0.36, coat=0.20,
            tex_file="w202_switches.png", emission_strength=0.32
        ),
        "temp_wheel_scale": dict(
            base_color=(0.9, 0.9, 0.9, 1.0), metallic=0.0, roughness=0.32, coat=0.30,
            tex_file="temp_wheel_scale.png", emission_strength=0.20
        ),
        "amber_led": dict(
            base_color=(1.0, 0.56, 0.08, 1.0), metallic=0.0, roughness=0.18,
            emission=(1.0, 0.52, 0.06, 1.0), emission_strength=2.2
        ),

        # --- ДВИГАТЕЛЬ OM 611 (C 220 CDI), ТРАНСМИССИЯ RWD И ШАССИ ---
        "engine_cover_cdi": dict(
            base_color=(0.10, 0.105, 0.115, 1.0), metallic=0.12, roughness=0.36, coat=0.25,
            tex_file="om611_cover_cdi.png"
        ),
        "cast_iron_block": dict(
            base_color=(0.14, 0.145, 0.155, 1.0), metallic=0.82, roughness=0.62,
            proc_noise_scale=220.0, proc_bump=0.10
        ),
        "cast_aluminum": dict(
            base_color=(0.72, 0.74, 0.77, 1.0), metallic=0.88, roughness=0.38,
            proc_noise_scale=180.0, proc_bump=0.06
        ),
        "machined_aluminum": dict(
            base_color=(0.82, 0.84, 0.87, 1.0), metallic=0.95, roughness=0.18
        ),
        "machined_steel": dict(
            base_color=(0.68, 0.70, 0.73, 1.0), metallic=0.96, roughness=0.16
        ),
        "forged_steel": dict(
            base_color=(0.34, 0.36, 0.39, 1.0), metallic=0.90, roughness=0.36,
            proc_noise_scale=140.0, proc_bump=0.05
        ),
        "brake_rotor": dict(
            base_color=(0.64, 0.66, 0.70, 1.0), metallic=0.95, roughness=0.24,
            tex_file="brake_rotor_tex.png"
        ),
        "caliper_zinc": dict(
            base_color=(0.58, 0.56, 0.50, 1.0), metallic=0.82, roughness=0.34,
            proc_noise_scale=160.0, proc_bump=0.05
        ),
        "exhaust_cast_iron": dict(
            base_color=(0.24, 0.17, 0.13, 1.0), metallic=0.72, roughness=0.68,
            proc_noise_scale=200.0, proc_bump=0.12
        ),
        "exhaust_steel": dict(
            base_color=(0.48, 0.44, 0.39, 1.0), metallic=0.86, roughness=0.40,
            proc_noise_scale=120.0, proc_bump=0.04
        ),
        "heat_shield": dict(
            base_color=(0.76, 0.78, 0.80, 1.0), metallic=0.92, roughness=0.30,
            proc_noise_scale=340.0, proc_bump=0.12
        ),
        "copper": dict(
            base_color=(0.86, 0.44, 0.22, 1.0), metallic=0.96, roughness=0.24
        ),
        "synchro_bronze": dict(
            base_color=(0.82, 0.60, 0.22, 1.0), metallic=0.94, roughness=0.22
        ),
        "friction_pad": dict(
            base_color=(0.14, 0.13, 0.12, 1.0), metallic=0.12, roughness=0.84,
            proc_noise_scale=300.0, proc_bump=0.12
        ),
        "chassis_black": dict(
            base_color=(0.055, 0.058, 0.064, 1.0), metallic=0.35, roughness=0.48,
            proc_noise_scale=160.0, proc_bump=0.04
        ),
        "underbody_coating": dict(
            base_color=(0.085, 0.090, 0.098, 1.0), metallic=0.05, roughness=0.82,
            proc_noise_scale=260.0, proc_bump=0.14
        ),
        "hdpe_tank": dict(
            base_color=(0.06, 0.062, 0.068, 1.0), metallic=0.0, roughness=0.58
        ),
        "coolant_tank_white": dict(
            base_color=(0.86, 0.87, 0.86, 1.0), metallic=0.0, roughness=0.32,
            alpha=0.72, ior=1.48
        ),
        "coolant_blue_mb": dict(
            base_color=(0.04, 0.36, 0.62, 1.0), metallic=0.0, roughness=0.12, alpha=0.88
        ),
        "cap_blue": dict(
            base_color=(0.04, 0.26, 0.72, 1.0), metallic=0.0, roughness=0.38
        ),
        "cap_yellow": dict(
            base_color=(0.88, 0.68, 0.04, 1.0), metallic=0.0, roughness=0.38
        ),
        "cap_orange": dict(
            base_color=(0.90, 0.32, 0.03, 1.0), metallic=0.0, roughness=0.40
        ),
        "battery_blue_cap": dict(
            base_color=(0.06, 0.16, 0.36, 1.0), metallic=0.0, roughness=0.45
        ),
        "radiator_fins": dict(
            base_color=(0.24, 0.26, 0.29, 1.0), metallic=0.75, roughness=0.44,
            proc_noise_scale=520.0, proc_bump=0.18
        ),
    }

    if name not in defs:
        return _make_mat(name)
    return _make_mat(name, **defs[name])
