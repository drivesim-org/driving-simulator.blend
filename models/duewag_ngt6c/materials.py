# -*- coding: utf-8 -*-
"""
Библиотека PBR-материалов для 3-секционного низкопольного трамвая DUEWAG NGT 6C (1996)
в нейтральной собственной ливрее DriveSim Transit (номер 451).

Материалы включают:
- Кузовную эмаль: Polarweiß + DriveSim Deep Blue + DriveSim Sky Cyan;
- Гофрированную резину сочленений, уплотнители оконных проёмов (БЕЗ стёкол!), крышный антискользящий слой;
- Полупантограф: антрацитовая сталь, коричневые глазурованные фарфоровые изоляторы, графитовые вставки лыжи;
- Тележки: сталь бандажей колёс Bochum 54, матовая сталь рам тележек, вентилируемые тормозные диски,
  красные/жёлтые рессоры и пружины, медные катушки магниторельсовых тормозов;
- Крышный IGBT-инвертор 600V DC -> 3~ AC, тормозные резисторы, 3-фазную медную обмотку электродвигателя
  и шихтованную электротехническую сталь ротора/статора;
- Светлый низкопольный салон, сине-жёлтые поручни, ткань сидений DriveSim Transit, приборы и IBIS.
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
        # --- ЭКСТЕРЬЕР DUEWAG NGT 6C (DRIVESIM TRANSIT: БЕЛЫЙ + ГОЛУБАЯ + ТЁМНО-СИНЯЯ ПОЛОСА) ---
        "paint_polar_white": dict(
            base_color=(0.91, 0.92, 0.935, 1.0), metallic=0.04, roughness=0.14,
            coat=1.0, coat_rough=0.03, specular=0.6
        ),
        "paint_inner_white": dict(
            base_color=(0.82, 0.84, 0.86, 1.0), metallic=0.02, roughness=0.32, coat=0.25
        ),
        "livery_drivesim_blue": dict(
            base_color=(0.022, 0.130, 0.360, 1.0), metallic=0.16, roughness=0.15,
            coat=1.0, coat_rough=0.032, specular=0.62
        ),
        "livery_drivesim_cyan": dict(
            base_color=(0.068, 0.455, 0.800, 1.0), metallic=0.12, roughness=0.16,
            coat=1.0, coat_rough=0.035, specular=0.60
        ),
        "roof_deck_grey": dict(
            base_color=(0.46, 0.49, 0.53, 1.0), metallic=0.05, roughness=0.58,
            proc_noise_scale=140.0, proc_bump=0.05
        ),
        "bellows_grey_rubber": dict(
            base_color=(0.14, 0.155, 0.175, 1.0), metallic=0.0, roughness=0.72,
            proc_noise_scale=160.0, proc_bump=0.06
        ),
        "gloss_black": dict(
            base_color=(0.018, 0.020, 0.024, 1.0), metallic=0.05, roughness=0.09, coat=0.9, coat_rough=0.03
        ),
        "trim_black_matte": dict(
            base_color=(0.042, 0.046, 0.052, 1.0), metallic=0.0, roughness=0.66,
            proc_noise_scale=240.0, proc_bump=0.05
        ),
        "rubber_black": dict(
            base_color=(0.026, 0.028, 0.032, 1.0), metallic=0.0, roughness=0.78,
            proc_noise_scale=180.0, proc_bump=0.05
        ),
        "chrome": dict(
            base_color=(0.95, 0.96, 0.98, 1.0), metallic=1.0, roughness=0.05, coat=0.2
        ),
        "mirror_chrome": dict(
            base_color=(0.98, 0.985, 0.99, 1.0), metallic=1.0, roughness=0.02
        ),

        # --- ОПТИКА (ОВАЛЬНЫЕ БЛОКИ ФАР И ФОНАРЕЙ NGT 6C) ---
        "glass_headlight": dict(
            base_color=(0.86, 0.90, 0.94, 1.0), metallic=0.0, roughness=0.025,
            ior=1.52, alpha=0.18, coat=1.0, coat_rough=0.01, specular=1.0,
            bump_file="headlight_flute_bump.png", bump_strength=0.12
        ),
        "headlight_bulb_glow": dict(
            base_color=(1.0, 0.96, 0.86, 1.0), metallic=0.1, roughness=0.08,
            emission=(1.0, 0.94, 0.80, 1.0), emission_strength=2.2
        ),
        "amber_bulb": dict(
            base_color=(0.96, 0.44, 0.02, 1.0), metallic=0.12, roughness=0.08, coat=0.85,
            bump_file="taillight_prism_bump.png", bump_strength=0.14,
            emission=(1.0, 0.46, 0.02, 1.0), emission_strength=0.85
        ),
        "taillight_red": dict(
            base_color=(0.64, 0.010, 0.012, 1.0), metallic=0.0, roughness=0.03,
            ior=1.52, alpha=0.78, coat=1.0, coat_rough=0.01, specular=1.0,
            bump_file="taillight_prism_bump.png", bump_strength=0.16,
            emission=(0.72, 0.015, 0.012, 1.0), emission_strength=0.65
        ),
        "reverse_white_lens": dict(
            base_color=(0.90, 0.92, 0.94, 1.0), metallic=0.0, roughness=0.04,
            alpha=0.68, coat=1.0, bump_file="taillight_prism_bump.png", bump_strength=0.12
        ),

        # --- СВЕТОДИОДНЫЕ ТАБЛО И ДЕКОЛИ DRIVESIM TRANSIT ---
        "led_front_8": dict(
            tex_file="led_front_8.png", roughness=0.18, coat=0.6,
            emission=(1.0, 0.65, 0.08, 1.0), emission_strength=2.4
        ),
        "led_side_8": dict(
            tex_file="led_side_8.png", roughness=0.18, coat=0.5,
            emission=(1.0, 0.65, 0.08, 1.0), emission_strength=2.0
        ),
        "decal_drivesim": dict(
            tex_file="livery_drivesim_decal.png", roughness=0.18, coat=0.9, use_tex_alpha=True
        ),
        "decal_num_451": dict(
            tex_file="fleet_num_451.png", roughness=0.22, coat=0.7, use_tex_alpha=True
        ),
        "decal_num_451A": dict(
            tex_file="fleet_num_451A.png", roughness=0.22, coat=0.7, use_tex_alpha=True
        ),
        "decal_num_451B": dict(
            tex_file="fleet_num_451B.png", roughness=0.22, coat=0.7, use_tex_alpha=True
        ),
        "igbt_label_plate": dict(
            tex_file="igbt_inverter_label.png", metallic=0.25, roughness=0.28, coat=0.35
        ),

        # --- ПОЛУПАНТОГРАФ, КРЫШНОЕ ОБОРУДОВАНИЕ И ЭЛЕКТРОТЕХНИКА ---
        "pantograph_steel": dict(
            base_color=(0.18, 0.20, 0.23, 1.0), metallic=0.82, roughness=0.28, coat=0.3
        ),
        "pantograph_red": dict(
            base_color=(0.76, 0.08, 0.06, 1.0), metallic=0.25, roughness=0.24, coat=0.75
        ),
        "pantograph_carbon": dict(
            base_color=(0.06, 0.065, 0.07, 1.0), metallic=0.35, roughness=0.45
        ),
        "ceramic_insulator": dict(
            base_color=(0.30, 0.11, 0.05, 1.0), metallic=0.02, roughness=0.12, coat=1.0, coat_rough=0.04
        ),
        "hv_cable_orange": dict(
            base_color=(0.90, 0.30, 0.03, 1.0), metallic=0.0, roughness=0.42, coat=0.2
        ),
        "igbt_box_grey": dict(
            base_color=(0.56, 0.60, 0.65, 1.0), metallic=0.45, roughness=0.36, coat=0.2
        ),
        "heatsink_alu": dict(
            base_color=(0.78, 0.81, 0.85, 1.0), metallic=0.92, roughness=0.22
        ),
        "capacitor_blue": dict(
            base_color=(0.06, 0.24, 0.62, 1.0), metallic=0.20, roughness=0.28, coat=0.6
        ),
        "resistor_grid_steel": dict(
            base_color=(0.44, 0.42, 0.40, 1.0), metallic=0.86, roughness=0.38
        ),

        # --- ТЕЛЕЖКИ, КОЛЁСА, ТЯГОВЫЙ ЭЛЕКТРОДВИГАТЕЛЬ И ПЛАНЕТАРНО-КОНИЧЕСКИЙ РЕДУКТОР ---
        "chassis_black": dict(
            base_color=(0.065, 0.072, 0.082, 1.0), metallic=0.45, roughness=0.52,
            proc_noise_scale=120.0, proc_bump=0.05
        ),
        "bogie_frame_grey": dict(
            base_color=(0.13, 0.15, 0.18, 1.0), metallic=0.62, roughness=0.42,
            proc_noise_scale=95.0, proc_bump=0.04
        ),
        "rail_wheel_tread": dict(
            base_color=(0.76, 0.79, 0.83, 1.0), metallic=0.96, roughness=0.14
        ),
        "rail_wheel_web": dict(
            base_color=(0.24, 0.26, 0.29, 1.0), metallic=0.78, roughness=0.38
        ),
        "brake_disc_steel": dict(
            tex_file="brake_disc_tram.png", metallic=0.92, roughness=0.24
        ),
        "brake_caliper_yellow": dict(
            base_color=(0.86, 0.56, 0.04, 1.0), metallic=0.35, roughness=0.32, coat=0.4
        ),
        "mag_brake_coil": dict(
            base_color=(0.16, 0.24, 0.34, 1.0), metallic=0.55, roughness=0.40
        ),
        "spring_blue": dict(
            base_color=(0.06, 0.30, 0.68, 1.0), metallic=0.35, roughness=0.28, coat=0.55
        ),
        "spring_red": dict(
            base_color=(0.72, 0.10, 0.08, 1.0), metallic=0.30, roughness=0.28, coat=0.55
        ),
        "machined_steel": dict(
            base_color=(0.74, 0.77, 0.81, 1.0), metallic=0.95, roughness=0.18
        ),
        "cast_iron": dict(
            base_color=(0.20, 0.22, 0.25, 1.0), metallic=0.75, roughness=0.48,
            proc_noise_scale=180.0, proc_bump=0.06
        ),
        "cast_aluminum": dict(
            base_color=(0.68, 0.71, 0.75, 1.0), metallic=0.88, roughness=0.30,
            proc_noise_scale=160.0, proc_bump=0.04
        ),
        "motor_housing_blue": dict(
            base_color=(0.08, 0.22, 0.42, 1.0), metallic=0.55, roughness=0.36, coat=0.3
        ),
        "copper_winding": dict(
            base_color=(0.88, 0.40, 0.14, 1.0), metallic=0.96, roughness=0.20, coat=0.35
        ),
        "silicon_steel_lam": dict(
            base_color=(0.30, 0.33, 0.38, 1.0), metallic=0.88, roughness=0.32,
            proc_noise_scale=320.0, proc_bump=0.05
        ),
        "rotor_aluminum": dict(
            base_color=(0.82, 0.84, 0.88, 1.0), metallic=0.94, roughness=0.22
        ),
        "brass_gold": dict(
            base_color=(0.86, 0.68, 0.24, 1.0), metallic=0.94, roughness=0.20
        ),
        "gear_hardened_steel": dict(
            base_color=(0.62, 0.66, 0.72, 1.0), metallic=0.96, roughness=0.16
        ),
        "gear_bronze": dict(
            base_color=(0.76, 0.52, 0.22, 1.0), metallic=0.92, roughness=0.24
        ),

        # --- САЛОН И КАБИНЫ ВАГОНОВОЖАТОГО NGT 6C ---
        "cab_console_grey": dict(
            base_color=(0.18, 0.20, 0.23, 1.0), metallic=0.05, roughness=0.52,
            proc_noise_scale=220.0, proc_bump=0.04
        ),
        "cab_console_dark": dict(
            base_color=(0.08, 0.09, 0.11, 1.0), metallic=0.04, roughness=0.46
        ),
        "cab_cluster_screen": dict(
            tex_file="cab_cluster_ngt6c.png", roughness=0.14, coat=0.7,
            emission=(0.95, 0.98, 1.0, 1.0), emission_strength=0.65
        ),
        "ibis_screen": dict(
            tex_file="ibis_ngt6c.png", roughness=0.16, coat=0.6,
            emission=(0.85, 1.0, 0.85, 1.0), emission_strength=0.70
        ),
        "floor_tram_altros": dict(
            tex_file="floor_altros_tram.png", roughness=0.62, proc_noise_scale=90.0, proc_bump=0.04
        ),
        "turntable_alu": dict(
            base_color=(0.66, 0.70, 0.74, 1.0), metallic=0.85, roughness=0.34,
            proc_noise_scale=220.0, proc_bump=0.07
        ),
        "interior_wall_light": dict(
            base_color=(0.82, 0.85, 0.88, 1.0), metallic=0.0, roughness=0.45
        ),
        "interior_ceiling_light": dict(
            base_color=(0.88, 0.90, 0.92, 1.0), metallic=0.0, roughness=0.42
        ),
        "salon_light_strip": dict(
            base_color=(0.98, 0.97, 0.92, 1.0), roughness=0.20,
            emission=(1.0, 0.97, 0.90, 1.0), emission_strength=1.6
        ),
        "seat_shell_grey": dict(
            base_color=(0.48, 0.52, 0.56, 1.0), metallic=0.05, roughness=0.40, coat=0.25
        ),
        "seat_fabric": dict(
            tex_file="seat_fabric_ngt6c.png", roughness=0.84, sheen=0.45
        ),
        "pole_yellow": dict(
            base_color=(0.96, 0.74, 0.02, 1.0), metallic=0.22, roughness=0.20, coat=0.75
        ),
        "pole_blue": dict(
            base_color=(0.05, 0.34, 0.74, 1.0), metallic=0.25, roughness=0.20, coat=0.75
        ),
        "btn_green": dict(
            base_color=(0.06, 0.72, 0.22, 1.0), roughness=0.22, coat=0.6,
            emission=(0.08, 0.85, 0.25, 1.0), emission_strength=0.45
        ),
        "btn_orange": dict(
            base_color=(0.96, 0.36, 0.02, 1.0), roughness=0.24, coat=0.5,
            emission=(1.0, 0.38, 0.02, 1.0), emission_strength=0.35
        ),
        "btn_red": dict(
            base_color=(0.86, 0.06, 0.05, 1.0), roughness=0.24, coat=0.6,
            emission=(0.92, 0.08, 0.06, 1.0), emission_strength=0.45
        ),
        "btn_blue": dict(
            base_color=(0.08, 0.42, 0.90, 1.0), roughness=0.24, coat=0.6,
            emission=(0.10, 0.48, 0.96, 1.0), emission_strength=0.35
        ),
    }

    if name not in defs:
        raise KeyError(f"Unknown material: {name}")
    return _make_mat(name, **defs[name])
