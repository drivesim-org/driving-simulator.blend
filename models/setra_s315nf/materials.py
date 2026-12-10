# -*- coding: utf-8 -*-
"""
Библиотека PBR-материалов для Setra S 315 NF (1996, MultiClass 300, 2-дверный пригородный Überlandbus) · OM 457 hLA.
Нейтральная собственная ливрея DriveSim Regional:
- Чистый белый автобусный лак (Reinweiß);
- Изумрудно-бирюзовая + пригородная синяя полоса DriveSim Regional (строго без сторонних ливрей!);
- Строгий антрацитово-серый бампер Setra 300-й серии, чёрная трапециевидная панель-решётка (K) S E T R A;
- Культовая оптика Setra с широкой яркой оранжевой полосой поворотников СВЕРХУ и ступенчатыми задними фонарями;
- Пригородный салон (серо-синие высокие кресла с хромированными дугами, багажные полки, серо-синие поручни);
- Металлы горизонтального 12-литрового дизеля OM 457 hLA, КПП ZF Ecomat / S 6-1600 и ферменного шасси Kässbohrer.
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
        # --- ЭКСТЕРЬЕР SETRA S 315 NF (ЧИСТЫЙ БЕЛЫЙ + ИЗУМРУДНО-СИНЯЯ ЛИВРЕЯ DRIVESIM REGIONAL!) ---
        "paint_setra_white": dict(
            base_color=(0.925, 0.932, 0.938, 1.0), metallic=0.04, roughness=0.14,
            coat=1.0, coat_rough=0.028, specular=0.6
        ),
        "paint_white_inner": dict(
            base_color=(0.84, 0.855, 0.865, 1.0), metallic=0.02, roughness=0.30,
            coat=0.30, coat_rough=0.12
        ),
        "livery_regional_emerald": dict(
            base_color=(0.018, 0.34, 0.38, 1.0), metallic=0.16, roughness=0.15,
            coat=1.0, coat_rough=0.032, specular=0.62
        ),
        "livery_regional_blue": dict(
            base_color=(0.025, 0.16, 0.44, 1.0), metallic=0.18, roughness=0.15,
            coat=1.0, coat_rough=0.032, specular=0.62
        ),
        "livery_regional_azure": dict(
            base_color=(0.08, 0.52, 0.78, 1.0), metallic=0.12, roughness=0.16,
            coat=1.0, coat_rough=0.035, specular=0.60
        ),
        "bumper_setra_grey": dict(
            base_color=(0.14, 0.155, 0.172, 1.0), metallic=0.06, roughness=0.44,
            coat=0.25, coat_rough=0.18, proc_noise_scale=240.0, proc_bump=0.04
        ),
        "grille_setra_charcoal": dict(
            base_color=(0.032, 0.036, 0.042, 1.0), metallic=0.10, roughness=0.36,
            coat=0.35, coat_rough=0.12, proc_noise_scale=260.0, proc_bump=0.03
        ),
        "chrome": dict(
            base_color=(0.95, 0.96, 0.98, 1.0), metallic=1.0, roughness=0.05, coat=0.2
        ),
        "mirror_chrome": dict(
            base_color=(0.98, 0.985, 0.99, 1.0), metallic=1.0, roughness=0.02
        ),
        "gloss_black": dict(
            base_color=(0.018, 0.020, 0.024, 1.0), metallic=0.05, roughness=0.09, coat=0.9, coat_rough=0.03
        ),
        "trim_black_matte": dict(
            base_color=(0.044, 0.048, 0.054, 1.0), metallic=0.0, roughness=0.68,
            proc_noise_scale=280.0, proc_bump=0.06
        ),
        "rubber_black": dict(
            base_color=(0.024, 0.026, 0.029, 1.0), metallic=0.0, roughness=0.78,
            proc_noise_scale=180.0, proc_bump=0.04
        ),
        "tire_rubber": dict(
            base_color=(0.020, 0.021, 0.023, 1.0), metallic=0.0, roughness=0.74,
            specular=0.45, proc_noise_scale=240.0, proc_bump=0.09
        ),
        "steel_wheel_silver": dict(
            base_color=(0.76, 0.78, 0.82, 1.0), metallic=0.88, roughness=0.22, coat=0.45, coat_rough=0.07
        ),
        "wheel_hub_dark": dict(
            base_color=(0.11, 0.12, 0.135, 1.0), metallic=0.68, roughness=0.40
        ),

        # Оптика фар и фонарей Setra S 315 NF (главная визитка — яркий оранжевый поворотник СВЕРХУ!)
        "glass_headlight": dict(
            base_color=(0.86, 0.90, 0.94, 1.0), metallic=0.0, roughness=0.025,
            ior=1.52, alpha=0.18, coat=1.0, coat_rough=0.01, specular=1.0,
            bump_file="headlight_flute_bump.png", bump_strength=0.14
        ),
        "headlight_amber_bar": dict(
            base_color=(0.96, 0.34, 0.008, 1.0), metallic=0.05, roughness=0.04,
            ior=1.52, alpha=0.86, coat=1.0, coat_rough=0.012, specular=1.0,
            bump_file="headlight_flute_bump.png", bump_strength=0.20,
            emission=(0.98, 0.38, 0.012, 1.0), emission_strength=0.45
        ),
        "headlight_dark_chrome": dict(
            base_color=(0.13, 0.14, 0.15, 1.0), metallic=0.86, roughness=0.18, coat=0.4
        ),
        "amber_bulb": dict(
            base_color=(0.98, 0.44, 0.02, 1.0), metallic=0.15, roughness=0.10, coat=0.8,
            emission=(1.0, 0.48, 0.02, 1.0), emission_strength=0.65
        ),
        "taillight_red": dict(
            base_color=(0.58, 0.008, 0.010, 1.0), metallic=0.0, roughness=0.028,
            ior=1.52, alpha=0.76, coat=1.0, coat_rough=0.01, specular=1.0,
            bump_file="taillight_prism_bump.png", bump_strength=0.18,
            emission=(0.54, 0.008, 0.008, 1.0), emission_strength=0.28
        ),
        "taillight_reflector_red": dict(
            base_color=(0.72, 0.012, 0.014, 1.0), metallic=0.22, roughness=0.22,
            coat=0.78, coat_rough=0.05, bump_file="taillight_prism_bump.png", bump_strength=0.26,
            emission=(0.60, 0.010, 0.010, 1.0), emission_strength=0.25
        ),
        "taillight_amber": dict(
            base_color=(0.94, 0.34, 0.008, 1.0), metallic=0.0, roughness=0.03,
            ior=1.52, alpha=0.78, coat=1.0, coat_rough=0.012, specular=1.0,
            bump_file="taillight_prism_bump.png", bump_strength=0.18,
            emission=(0.88, 0.34, 0.01, 1.0), emission_strength=0.30
        ),
        "taillight_reflector_amber": dict(
            base_color=(0.96, 0.40, 0.012, 1.0), metallic=0.22, roughness=0.22,
            coat=0.75, coat_rough=0.05, bump_file="taillight_prism_bump.png", bump_strength=0.22,
            emission=(0.86, 0.36, 0.01, 1.0), emission_strength=0.26
        ),
        "taillight_clear": dict(
            base_color=(0.88, 0.91, 0.94, 1.0), metallic=0.04, roughness=0.04,
            ior=1.50, alpha=0.42, coat=1.0, coat_rough=0.015, specular=1.0,
            bump_file="taillight_prism_bump.png", bump_strength=0.16
        ),
        "marker_amber": dict(
            base_color=(0.96, 0.42, 0.01, 1.0), metallic=0.0, roughness=0.08, coat=0.9,
            emission=(1.0, 0.44, 0.02, 1.0), emission_strength=0.85
        ),
        "marker_red": dict(
            base_color=(0.84, 0.02, 0.02, 1.0), metallic=0.0, roughness=0.08, coat=0.9,
            emission=(0.96, 0.04, 0.03, 1.0), emission_strength=0.85
        ),
        "marker_white": dict(
            base_color=(0.95, 0.96, 0.98, 1.0), metallic=0.0, roughness=0.08, coat=0.9,
            emission=(1.0, 0.98, 0.92, 1.0), emission_strength=0.80
        ),

        # Номера, деколи DriveSim Regional и матричные табло маршрута 315
        "license_plate": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.20, roughness=0.26, coat=0.35, coat_rough=0.12,
            tex_file="setra_license_plate_de.png", bump_file="setra_license_plate_de_bump.png", bump_strength=0.28
        ),
        "plate_holder_drivesim": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.45,
            tex_file="plate_holder_drivesim.png"
        ),
        "decal_drivesim_regional": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.30,
            coat=0.25, coat_rough=0.10, tex_file="drivesim_regional_decal.png", use_tex_alpha=True
        ),
        "roof_sign_driving_school": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.42,
            coat=0.12, coat_rough=0.18, tex_file="driving_school_sign.png", emission_strength=0.16
        ),
        "roof_sign_frame_teal": dict(
            base_color=(0.02, 0.24, 0.34, 1.0), metallic=0.14, roughness=0.22, coat=0.8, coat_rough=0.04
        ),
        "matrix_front": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.20,
            tex_file="matrix_front.png", emission_strength=1.55
        ),
        "matrix_side": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.20,
            tex_file="matrix_side.png", emission_strength=1.45
        ),
        "matrix_rear": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.20,
            tex_file="matrix_rear.png", emission_strength=1.45
        ),

        # --- ПРИГОРОДНЫЙ САЛОН И КАБИНА SETRA MULTICLASS 300 ---
        "handrail_setra_blue": dict(
            base_color=(0.06, 0.28, 0.56, 1.0), metallic=0.28, roughness=0.22,
            coat=0.80, coat_rough=0.05, specular=0.6
        ),
        "handrail_setra_grey": dict(
            base_color=(0.48, 0.52, 0.57, 1.0), metallic=0.58, roughness=0.24,
            coat=0.65, coat_rough=0.06
        ),
        "stop_button_red": dict(
            base_color=(0.90, 0.12, 0.04, 1.0), metallic=0.0, roughness=0.26,
            coat=0.5, emission=(0.92, 0.14, 0.04, 1.0), emission_strength=0.28
        ),
        "seat_shell_setra_grey": dict(
            base_color=(0.34, 0.37, 0.41, 1.0), metallic=0.0, roughness=0.48,
            proc_noise_scale=220.0, proc_bump=0.04
        ),
        "seat_fabric_setra": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.88, sheen=0.70,
            tex_file="setra_seat_fabric.png", proc_noise_scale=340.0, proc_bump=0.08
        ),
        "luggage_rack_grey": dict(
            base_color=(0.64, 0.67, 0.71, 1.0), metallic=0.05, roughness=0.52,
            proc_noise_scale=200.0, proc_bump=0.04
        ),
        "bus_floor_altro": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.82,
            tex_file="bus_floor_altro.png", proc_noise_scale=380.0, proc_bump=0.12
        ),
        "ramp_yellow_edge": dict(
            base_color=(0.92, 0.68, 0.02, 1.0), metallic=0.05, roughness=0.55,
            proc_noise_scale=240.0, proc_bump=0.12
        ),
        "interior_dash_setra": dict(
            base_color=(0.042, 0.048, 0.056, 1.0), metallic=0.0, roughness=0.58,
            proc_noise_scale=300.0, proc_bump=0.06
        ),
        "interior_wall_light": dict(
            base_color=(0.76, 0.78, 0.80, 1.0), metallic=0.0, roughness=0.58,
            proc_noise_scale=200.0, proc_bump=0.03
        ),
        "interior_wall_trim_blue": dict(
            base_color=(0.14, 0.24, 0.36, 1.0), metallic=0.0, roughness=0.68,
            proc_noise_scale=240.0, proc_bump=0.05
        ),
        "interior_ceiling_white": dict(
            base_color=(0.86, 0.87, 0.88, 1.0), metallic=0.0, roughness=0.66
        ),
        "ceiling_lamp_glow": dict(
            base_color=(0.98, 0.96, 0.92, 1.0), metallic=0.0, roughness=0.20,
            emission=(1.0, 0.97, 0.90, 1.0), emission_strength=0.65
        ),
        "black_leather": dict(
            base_color=(0.048, 0.050, 0.055, 1.0), metallic=0.0, roughness=0.44,
            coat=0.14, coat_rough=0.28, proc_noise_scale=280.0, proc_bump=0.06
        ),
        "setra_cluster": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.22,
            tex_file="setra_cluster.png", emission_strength=0.68
        ),
        "setra_ticket_terminal": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.24,
            tex_file="setra_ticket_terminal.png", emission_strength=0.55
        ),
        "door_switch_red": dict(
            base_color=(0.84, 0.05, 0.04, 1.0), metallic=0.0, roughness=0.22,
            emission=(0.92, 0.06, 0.04, 1.0), emission_strength=0.42
        ),
        "door_switch_blue": dict(
            base_color=(0.06, 0.38, 0.82, 1.0), metallic=0.0, roughness=0.24,
            emission=(0.08, 0.44, 0.92, 1.0), emission_strength=0.30
        ),

        # --- МЕХАНИКА ГОРИЗОНТАЛЬНОГО OM 457 hLA (R6 12.0L, 299 PS), КПП ZF И ШАССИ KÄSSBOHRER ---
        "cast_iron_block": dict(
            base_color=(0.14, 0.15, 0.165, 1.0), metallic=0.78, roughness=0.54,
            proc_noise_scale=180.0, proc_bump=0.12
        ),
        "mb_engine_silver": dict(
            base_color=(0.56, 0.60, 0.64, 1.0), metallic=0.84, roughness=0.34,
            proc_noise_scale=200.0, proc_bump=0.08
        ),
        "cast_aluminum": dict(
            base_color=(0.54, 0.56, 0.59, 1.0), metallic=0.88, roughness=0.38,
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
        "radiator_fins": dict(
            base_color=(0.68, 0.71, 0.74, 1.0), metallic=0.90, roughness=0.28,
            bump_file="radiator_fins_bump.png", bump_strength=0.38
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
            base_color=(0.28, 0.30, 0.33, 1.0), metallic=0.74, roughness=0.44
        ),
        "friction_pad": dict(
            base_color=(0.14, 0.13, 0.12, 1.0), metallic=0.12, roughness=0.86
        ),
        "chassis_black": dict(
            base_color=(0.062, 0.066, 0.072, 1.0), metallic=0.36, roughness=0.58,
            proc_noise_scale=200.0, proc_bump=0.08
        ),
        "chassis_frame_grey": dict(
            base_color=(0.18, 0.20, 0.23, 1.0), metallic=0.58, roughness=0.48,
            proc_noise_scale=160.0, proc_bump=0.06
        ),
        "air_tank_blue": dict(
            base_color=(0.04, 0.22, 0.56, 1.0), metallic=0.35, roughness=0.34, coat=0.4
        ),
        "air_bellows_rubber": dict(
            base_color=(0.032, 0.034, 0.038, 1.0), metallic=0.0, roughness=0.76,
            proc_noise_scale=200.0, proc_bump=0.07
        ),
        "silicone_hose_blue": dict(
            base_color=(0.05, 0.26, 0.72, 1.0), metallic=0.0, roughness=0.36, coat=0.3
        ),
        "zf_blue_housing": dict(
            base_color=(0.06, 0.24, 0.48, 1.0), metallic=0.52, roughness=0.36, coat=0.3
        ),
        "coolant_tank_white": dict(
            base_color=(0.86, 0.88, 0.85, 1.0), metallic=0.0, roughness=0.36
        ),
        "cap_yellow": dict(
            base_color=(0.94, 0.74, 0.04, 1.0), metallic=0.0, roughness=0.35
        ),
        "cap_blue": dict(
            base_color=(0.06, 0.36, 0.86, 1.0), metallic=0.0, roughness=0.35
        ),
        "cap_red": dict(
            base_color=(0.82, 0.06, 0.05, 1.0), metallic=0.0, roughness=0.35
        ),
        "om457_valve_cover": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.25, roughness=0.36,
            tex_file="om457_valve_cover.png"
        ),
    }

    spec = defs.get(name)
    if spec is None:
        return _make_mat(name)
    return _make_mat(name, **spec)
