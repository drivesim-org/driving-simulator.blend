# -*- coding: utf-8 -*-
"""
Библиотека PBR-материалов для немецкого пожарного автомобиля
HLF 20/16 (FEUERWEHR 112) на базе Mercedes-Benz Actros MP1:
- Пожарный красный RAL 3000 (Feuerrot, #B81D18 -> linear sRGB под AgX);
- Чистый белый RAL 9010 (бампер, колёсные арки, полосы);
- Гофрированный анодированный серебристый алюминий рольставен;
- Рифлёный алюминий трапа крыши и откидных ступенек;
- Полированная латунь разъёмов Storz (A/B/C);
- Полупрозрачный светящийся синий поликарбонат проблесковых маяков и стробоскопов;
- Сигнальный жёлтый для баллонов дыхательных аппаратов SCBA;
- Красно-белые предупреждающие шевроны DIN 30710 и панель насоса FPN 10-2000.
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
        # --- ФИРМЕННЫЕ ПОЖАРНЫЕ КРАСКИ RAL 3000 + БЕЛЫЙ RAL 9010 ---
        # #B81D18 (Feuerrot RAL 3000) в линейном пространстве sRGB -> (0.480, 0.013, 0.010)
        "paint_fire_red": dict(
            base_color=(0.480, 0.013, 0.010, 1.0), metallic=0.05, roughness=0.14,
            coat=1.0, coat_rough=0.03, specular=0.65
        ),
        "paint_fire_red_inner": dict(
            base_color=(0.360, 0.014, 0.011, 1.0), metallic=0.02, roughness=0.34,
            coat=0.30, coat_rough=0.10
        ),
        "paint_pure_white": dict(
            base_color=(0.915, 0.920, 0.922, 1.0), metallic=0.03, roughness=0.14,
            coat=1.0, coat_rough=0.03, specular=0.62
        ),
        "reflective_white_stripe": dict(
            base_color=(0.96, 0.97, 0.98, 1.0), metallic=0.12, roughness=0.16,
            coat=0.90, coat_rough=0.04, emission=(0.95, 0.97, 1.0, 1.0), emission_strength=0.06
        ),

        # --- АЛЮМИНИЙ РОЛЬСТАВЕН, ЛЕСТНИЦЫ, ТРАПА КРЫШИ И ЛАТУНЬ STORZ ---
        "roller_shutter_alu": dict(
            base_color=(0.76, 0.78, 0.81, 1.0), metallic=0.90, roughness=0.26,
            coat=0.22, coat_rough=0.10,
            tex_file="roller_shutter_albedo.png", bump_file="roller_shutter_bump.png", bump_strength=0.22
        ),
        "shutter_frame_alu": dict(
            base_color=(0.30, 0.32, 0.35, 1.0), metallic=0.84, roughness=0.34
        ),
        "ladder_aluminum": dict(
            base_color=(0.82, 0.84, 0.87, 1.0), metallic=0.94, roughness=0.22, coat=0.25, coat_rough=0.08
        ),
        "aluminum_treadplate": dict(
            base_color=(0.78, 0.80, 0.83, 1.0), metallic=0.92, roughness=0.28,
            bump_file="checker_plate_bump.png", bump_strength=0.38
        ),
        "storz_brass": dict(
            base_color=(0.86, 0.62, 0.16, 1.0), metallic=0.96, roughness=0.18,
            coat=0.30, coat_rough=0.06
        ),
        "hose_red": dict(
            base_color=(0.68, 0.025, 0.020, 1.0), metallic=0.0, roughness=0.52,
            proc_noise_scale=220.0, proc_bump=0.08
        ),
        "scba_yellow": dict(
            base_color=(0.94, 0.68, 0.015, 1.0), metallic=0.10, roughness=0.20,
            coat=0.85, coat_rough=0.05
        ),
        "suction_tube_silver": dict(
            base_color=(0.72, 0.74, 0.78, 1.0), metallic=0.88, roughness=0.28, coat=0.20
        ),

        # --- СПЕЦСИГНАЛЫ И ОСВЕЩЕНИЕ ---
        "beacon_blue_dome": dict(
            base_color=(0.015, 0.16, 0.96, 1.0), metallic=0.02, roughness=0.04,
            ior=1.54, alpha=0.68, coat=1.0, coat_rough=0.015, specular=1.0,
            bump_file="taillight_prism_bump.png", bump_strength=0.10,
            emission=(0.04, 0.34, 1.0, 1.0), emission_strength=1.15
        ),
        "beacon_blue_core": dict(
            base_color=(0.15, 0.55, 1.0, 1.0), metallic=0.10, roughness=0.08,
            emission=(0.16, 0.58, 1.0, 1.0), emission_strength=3.6
        ),
        "flasher_blue_led": dict(
            base_color=(0.02, 0.24, 1.0, 1.0), metallic=0.05, roughness=0.05,
            coat=1.0, coat_rough=0.02,
            emission=(0.06, 0.42, 1.0, 1.0), emission_strength=2.4
        ),
        "scene_floodlight_led": dict(
            base_color=(0.95, 0.97, 1.0, 1.0), metallic=0.05, roughness=0.06,
            coat=1.0, coat_rough=0.02,
            emission=(0.94, 0.97, 1.0, 1.0), emission_strength=1.4
        ),

        # --- ДЕКОЛИ, ШЕВРОНЫ, ПАНЕЛЬ НАСОСА, НОМЕРА ---
        "decal_front_fw": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.26,
            coat=0.35, coat_rough=0.08, tex_file="hlf_decal_front.png", use_tex_alpha=True
        ),
        "decal_door_front": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.26,
            coat=0.35, coat_rough=0.08, tex_file="hlf_decal_door_front.png", use_tex_alpha=True
        ),
        "decal_door_crew": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.26,
            coat=0.35, coat_rough=0.08, tex_file="hlf_decal_door_crew.png", use_tex_alpha=True
        ),
        "decal_rear_header": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.26,
            coat=0.35, coat_rough=0.08, tex_file="hlf_decal_rear_header.png", use_tex_alpha=True
        ),
        "lightbar_sign_fw": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.38,
            coat=0.12, tex_file="hlf_lightbar_sign.png", emission_strength=0.14
        ),
        "chevrons_rear_l": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.08, roughness=0.18,
            coat=0.80, coat_rough=0.04, tex_file="hlf_warning_chevrons_l.png", emission_strength=0.06
        ),
        "chevrons_rear_r": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.08, roughness=0.18,
            coat=0.80, coat_rough=0.04, tex_file="hlf_warning_chevrons_r.png", emission_strength=0.06
        ),
        "chevrons_rear_bar": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.08, roughness=0.18,
            coat=0.80, coat_rough=0.04, tex_file="hlf_warning_chevrons_bar.png", emission_strength=0.06
        ),
        "pump_panel_hlf": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.25, roughness=0.24,
            tex_file="hlf_pump_panel.png", emission_strength=0.42
        ),
        "license_plate": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.20, roughness=0.26, coat=0.35, coat_rough=0.12,
            tex_file="hlf_license_plate_de.png", bump_file="hlf_license_plate_de_bump.png", bump_strength=0.28
        ),
        "plate_holder_fw": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.45,
            tex_file="plate_holder_feuerwehr.png"
        ),

        # --- ЭКСТЕРЬЕР, ОПТИКА И МЕТАЛЛЫ (ОТ ACTROS MP1) ---
        "grille_graphite": dict(
            base_color=(0.042, 0.044, 0.048, 1.0), metallic=0.06, roughness=0.56,
            specular=0.45, proc_noise_scale=280.0, proc_bump=0.06
        ),
        "chrome": dict(
            base_color=(0.96, 0.97, 0.99, 1.0), metallic=1.0, roughness=0.04, coat=0.25
        ),
        "gloss_black": dict(
            base_color=(0.018, 0.019, 0.022, 1.0), metallic=0.05, roughness=0.09, coat=0.9, coat_rough=0.03
        ),
        "sunvisor_tinted": dict(
            base_color=(0.025, 0.032, 0.042, 1.0), metallic=0.08, roughness=0.08,
            coat=1.0, coat_rough=0.02, alpha=0.84
        ),
        "trim_black_matte": dict(
            base_color=(0.042, 0.044, 0.048, 1.0), metallic=0.0, roughness=0.68,
            proc_noise_scale=280.0, proc_bump=0.07
        ),
        "mudguard_plastic": dict(
            base_color=(0.038, 0.040, 0.043, 1.0), metallic=0.0, roughness=0.62,
            specular=0.40, proc_noise_scale=300.0, proc_bump=0.08
        ),
        "rubber_black": dict(
            base_color=(0.026, 0.027, 0.029, 1.0), metallic=0.0, roughness=0.78,
            proc_noise_scale=180.0, proc_bump=0.04
        ),
        "tire_rubber": dict(
            base_color=(0.022, 0.023, 0.025, 1.0), metallic=0.0, roughness=0.72,
            specular=0.44, proc_noise_scale=240.0, proc_bump=0.10
        ),
        "steel_wheel_silver": dict(
            base_color=(0.78, 0.80, 0.83, 1.0), metallic=0.86, roughness=0.22, coat=0.45, coat_rough=0.08
        ),
        "hub_dark_steel": dict(
            base_color=(0.08, 0.084, 0.09, 1.0), metallic=0.72, roughness=0.40
        ),
        "glass_headlight": dict(
            base_color=(0.90, 0.94, 0.98, 1.0), metallic=0.0, roughness=0.02,
            ior=1.52, alpha=0.24, coat=1.0, coat_rough=0.01, specular=1.0,
            bump_file="headlight_flute_bump.png", bump_strength=0.16,
            emission=(0.92, 0.94, 0.98, 1.0), emission_strength=0.10
        ),
        "glass_turn_amber": dict(
            base_color=(0.94, 0.38, 0.01, 1.0), metallic=0.0, roughness=0.03,
            ior=1.52, alpha=0.72, coat=1.0, coat_rough=0.012, specular=1.0,
            bump_file="taillight_prism_bump.png", bump_strength=0.18,
            emission=(0.86, 0.34, 0.01, 1.0), emission_strength=0.25
        ),
        "glass_marker_white": dict(
            base_color=(0.92, 0.94, 0.96, 1.0), metallic=0.02, roughness=0.04,
            ior=1.50, alpha=0.35, coat=1.0, coat_rough=0.015, specular=1.0,
            emission=(0.95, 0.96, 1.0, 1.0), emission_strength=0.30
        ),
        "mirror_chrome": dict(
            base_color=(0.98, 0.985, 0.99, 1.0), metallic=1.0, roughness=0.02
        ),
        "headlight_dark_chrome": dict(
            base_color=(0.10, 0.105, 0.115, 1.0), metallic=0.85, roughness=0.18, coat=0.4
        ),
        "taillight_red": dict(
            base_color=(0.56, 0.008, 0.010, 1.0), metallic=0.0, roughness=0.028,
            ior=1.52, alpha=0.72, coat=1.0, coat_rough=0.01, specular=1.0,
            bump_file="taillight_prism_bump.png", bump_strength=0.18,
            emission=(0.52, 0.008, 0.008, 1.0), emission_strength=0.24
        ),
        "taillight_reflector_red": dict(
            base_color=(0.72, 0.012, 0.014, 1.0), metallic=0.25, roughness=0.20,
            coat=0.82, coat_rough=0.04, bump_file="taillight_prism_bump.png", bump_strength=0.28,
            emission=(0.62, 0.010, 0.010, 1.0), emission_strength=0.24
        ),
        "taillight_amber": dict(
            base_color=(0.92, 0.34, 0.008, 1.0), metallic=0.0, roughness=0.03,
            ior=1.52, alpha=0.72, coat=1.0, coat_rough=0.012, specular=1.0,
            bump_file="taillight_prism_bump.png", bump_strength=0.18,
            emission=(0.82, 0.30, 0.01, 1.0), emission_strength=0.24
        ),
        "taillight_clear": dict(
            base_color=(0.88, 0.90, 0.92, 1.0), metallic=0.04, roughness=0.04,
            ior=1.50, alpha=0.38, coat=1.0, coat_rough=0.015, specular=1.0,
            bump_file="taillight_prism_bump.png", bump_strength=0.16
        ),

        # --- ИНТЕРЬЕР КОКПИТА И КАБИНЫ РАСЧЁТА ---
        "interior_dash_dark": dict(
            base_color=(0.075, 0.080, 0.088, 1.0), metallic=0.0, roughness=0.58,
            proc_noise_scale=320.0, proc_bump=0.06
        ),
        "interior_grey_plastic": dict(
            base_color=(0.24, 0.26, 0.29, 1.0), metallic=0.0, roughness=0.56,
            proc_noise_scale=260.0, proc_bump=0.05
        ),
        "interior_light_trim": dict(
            base_color=(0.64, 0.65, 0.67, 1.0), metallic=0.0, roughness=0.62,
            proc_noise_scale=240.0, proc_bump=0.04
        ),
        "seat_bolster_dark": dict(
            base_color=(0.09, 0.10, 0.115, 1.0), metallic=0.0, roughness=0.82, sheen=0.45,
            bump_file="hlf_leather_bump.png", bump_strength=0.06
        ),
        "seat_center_fabric": dict(
            base_color=(0.24, 0.26, 0.34, 1.0), metallic=0.0, roughness=0.92, sheen=0.65,
            tex_file="hlf_seat_fabric.png", proc_noise_scale=340.0, proc_bump=0.08
        ),
        "headliner_grey": dict(
            base_color=(0.76, 0.77, 0.78, 1.0), metallic=0.0, roughness=0.92, sheen=0.30
        ),
        "carpet_rubber_floor": dict(
            base_color=(0.085, 0.088, 0.095, 1.0), metallic=0.0, roughness=0.88,
            proc_noise_scale=380.0, proc_bump=0.14
        ),
        "black_leather": dict(
            base_color=(0.048, 0.050, 0.055, 1.0), metallic=0.0, roughness=0.44,
            coat=0.14, coat_rough=0.28, bump_file="hlf_leather_bump.png", bump_strength=0.06
        ),
        "seatbelt_black": dict(
            base_color=(0.05, 0.052, 0.056, 1.0), metallic=0.0, roughness=0.76, sheen=0.25
        ),
        "gauge_cluster": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.22,
            tex_file="hlf_gauge_cluster.png", emission_strength=0.68
        ),
        "radio_siren_panel": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.24,
            tex_file="hlf_radio_siren.png", emission_strength=0.55
        ),
        "climate_panel": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.24,
            tex_file="hlf_climate_panel.png", emission_strength=0.45
        ),
        "door_warning_red": dict(
            base_color=(0.85, 0.04, 0.04, 1.0), metallic=0.0, roughness=0.15,
            emission=(1.0, 0.06, 0.04, 1.0), emission_strength=0.8
        ),

        # --- МЕХАНИКА: РАМА, ДИЗЕЛЬ OM 501 LA, КПП, ВЫХЛОП, ТОРМОЗА ---
        "chassis_black": dict(
            base_color=(0.052, 0.055, 0.060, 1.0), metallic=0.30, roughness=0.44
        ),
        "mb_engine_grey": dict(
            base_color=(0.19, 0.21, 0.23, 1.0), metallic=0.62, roughness=0.46,
            proc_noise_scale=200.0, proc_bump=0.10
        ),
        "cast_iron_block": dict(
            base_color=(0.13, 0.138, 0.148, 1.0), metallic=0.78, roughness=0.54,
            proc_noise_scale=180.0, proc_bump=0.12
        ),
        "cast_aluminum": dict(
            base_color=(0.56, 0.58, 0.61, 1.0), metallic=0.88, roughness=0.36,
            proc_noise_scale=220.0, proc_bump=0.09
        ),
        "machined_aluminum": dict(
            base_color=(0.83, 0.85, 0.88, 1.0), metallic=0.95, roughness=0.16
        ),
        "valve_cover_v6": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.45, roughness=0.36,
            tex_file="om501_valve_cover.png"
        ),
        "intercooler_fins": dict(
            base_color=(0.76, 0.78, 0.81, 1.0), metallic=0.92, roughness=0.25,
            bump_file="intercooler_fins_bump.png", bump_strength=0.36
        ),
        "machined_steel": dict(
            base_color=(0.74, 0.76, 0.79, 1.0), metallic=0.97, roughness=0.14
        ),
        "forged_steel": dict(
            base_color=(0.24, 0.25, 0.27, 1.0), metallic=0.90, roughness=0.36
        ),
        "exhaust_cast_iron": dict(
            base_color=(0.28, 0.17, 0.12, 1.0), metallic=0.72, roughness=0.60,
            proc_noise_scale=150.0, proc_bump=0.14
        ),
        "exhaust_steel": dict(
            base_color=(0.52, 0.50, 0.47, 1.0), metallic=0.86, roughness=0.38
        ),
        "heat_shield": dict(
            base_color=(0.76, 0.77, 0.79, 1.0), metallic=0.90, roughness=0.30,
            proc_noise_scale=90.0, proc_bump=0.14
        ),
        "brake_rotor": dict(
            base_color=(0.70, 0.71, 0.73, 1.0), metallic=0.92, roughness=0.26, tex_file="brake_rotor_tex.png"
        ),
        "brake_caliper": dict(
            base_color=(0.36, 0.38, 0.40, 1.0), metallic=0.80, roughness=0.42
        ),
        "friction_pad": dict(
            base_color=(0.18, 0.15, 0.12, 1.0), metallic=0.15, roughness=0.86,
            proc_noise_scale=300.0, proc_bump=0.15
        ),
        "air_tank_blue": dict(
            base_color=(0.05, 0.16, 0.36, 1.0), metallic=0.35, roughness=0.36, coat=0.4
        ),
        "wire_red": dict(
            base_color=(0.78, 0.06, 0.05, 1.0), metallic=0.0, roughness=0.46
        ),
        "cap_blue": dict(
            base_color=(0.04, 0.32, 0.78, 1.0), metallic=0.0, roughness=0.38
        ),
        "cap_yellow": dict(
            base_color=(0.92, 0.74, 0.04, 1.0), metallic=0.0, roughness=0.36
        ),
        "dipstick_orange": dict(
            base_color=(0.94, 0.38, 0.02, 1.0), metallic=0.0, roughness=0.34
        ),
        "fan_blade_black": dict(
            base_color=(0.06, 0.062, 0.066, 1.0), metallic=0.04, roughness=0.45
        ),
        "shock_yellow": dict(
            base_color=(0.86, 0.64, 0.04, 1.0), metallic=0.25, roughness=0.30, coat=0.5
        ),
        "pump_body_red": dict(
            base_color=(0.42, 0.015, 0.012, 1.0), metallic=0.42, roughness=0.32, coat=0.40
        ),
    }

    params = defs.get(name, dict(base_color=(0.6, 0.6, 0.6, 1.0), roughness=0.5))
    return _make_mat(name, **params)
