# -*- coding: utf-8 -*-
"""
Библиотека PBR-материалов для классического европейского дорожного мотоцикла 650cc
(`generic_motorcycle`, DriveSim Moto DS-650):
- глянцевый белый Polarweiß (бак, переднее крыло, хвост);
- фирменный кобальтово-синий DriveSim Blue (полосы, акценты);
- тёмно-графитовая порошковая сталь дуплексной рамы и подрамника;
- зеркальный хром перьев вилки, 2-в-1 выхлопа, дуг автошколы Sturzbügel, фары, стаканов и зеркал;
- сатинированный алюминий маятника, траверс, стаканов вилки, литых 5-спицевых дисков и карбюраторов;
- золотисто-бронзовый анодированный алюминий суппортов и пауков тормозных дисков;
- красная эмаль пружины заднего моноамортизатора;
- реалистичные металлы 2-цилиндрового ДВС DOHC, мокрого сцепления и 6-ступенчатой КПП.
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
        bump.inputs["Distance"].default_value = 0.0012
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
        # --- ФИРМЕННАЯ ПАЛИТРА DRIVESIM MOTO (POLARWEISS + DRIVESIM BLUE + GRAPHITE FRAME) ---
        "paint_polarweiss": dict(
            base_color=(0.88, 0.90, 0.92, 1.0), metallic=0.05, roughness=0.14,
            coat=1.0, coat_rough=0.03, specular=0.65
        ),
        "paint_drivesim_blue": dict(
            base_color=(0.015, 0.14, 0.44, 1.0), metallic=0.22, roughness=0.16,
            coat=1.0, coat_rough=0.035, specular=0.65
        ),
        "paint_drivesim_blue_light": dict(
            base_color=(0.04, 0.28, 0.72, 1.0), metallic=0.18, roughness=0.20,
            coat=0.85, coat_rough=0.05
        ),
        "frame_graphite": dict(
            base_color=(0.045, 0.048, 0.054, 1.0), metallic=0.45, roughness=0.34,
            coat=0.35, coat_rough=0.08, proc_noise_scale=240.0, proc_bump=0.04
        ),
        "frame_black_gloss": dict(
            base_color=(0.018, 0.020, 0.024, 1.0), metallic=0.20, roughness=0.22,
            coat=0.75, coat_rough=0.05
        ),
        "shock_spring_red": dict(
            base_color=(0.76, 0.022, 0.020, 1.0), metallic=0.12, roughness=0.20,
            coat=0.90, coat_rough=0.04
        ),
        "caliper_gold_anodized": dict(
            base_color=(0.68, 0.48, 0.14, 1.0), metallic=0.90, roughness=0.26,
            coat=0.35, coat_rough=0.08
        ),
        "disc_carrier_dark": dict(
            base_color=(0.14, 0.148, 0.160, 1.0), metallic=0.82, roughness=0.32
        ),
        "brake_disc_steel": dict(
            base_color=(0.72, 0.74, 0.77, 1.0), metallic=0.96, roughness=0.18,
            proc_noise_scale=380.0, proc_bump=0.03
        ),

        # --- ХРОМ, АЛЮМИНИЙ, СТАЛЬ ---
        "chrome": dict(
            base_color=(0.95, 0.96, 0.98, 1.0), metallic=1.0, roughness=0.035, coat=0.25
        ),
        "fork_chrome": dict(
            base_color=(0.97, 0.98, 0.995, 1.0), metallic=1.0, roughness=0.02
        ),
        "exhaust_chrome": dict(
            base_color=(0.94, 0.93, 0.90, 1.0), metallic=1.0, roughness=0.055, coat=0.20
        ),
        "exhaust_heat_tint": dict(
            base_color=(0.82, 0.72, 0.56, 1.0), metallic=0.98, roughness=0.14
        ),
        "mirror_glass": dict(
            base_color=(0.98, 0.985, 0.99, 1.0), metallic=1.0, roughness=0.01
        ),
        "aluminum_satin": dict(
            base_color=(0.72, 0.74, 0.78, 1.0), metallic=0.92, roughness=0.24,
            coat=0.20, proc_noise_scale=260.0, proc_bump=0.03
        ),
        "aluminum_cast": dict(
            base_color=(0.56, 0.58, 0.62, 1.0), metallic=0.88, roughness=0.34,
            proc_noise_scale=240.0, proc_bump=0.07
        ),
        "aluminum_machined": dict(
            base_color=(0.84, 0.86, 0.89, 1.0), metallic=0.96, roughness=0.14
        ),
        "rim_silver_metallic": dict(
            base_color=(0.76, 0.78, 0.82, 1.0), metallic=0.86, roughness=0.20,
            coat=0.55, coat_rough=0.06
        ),
        "rim_graphite": dict(
            base_color=(0.14, 0.15, 0.17, 1.0), metallic=0.80, roughness=0.26,
            coat=0.45, coat_rough=0.07
        ),
        "machined_steel": dict(
            base_color=(0.74, 0.76, 0.79, 1.0), metallic=0.97, roughness=0.13
        ),
        "forged_steel": dict(
            base_color=(0.24, 0.25, 0.27, 1.0), metallic=0.90, roughness=0.32
        ),
        "sprocket_steel": dict(
            base_color=(0.30, 0.32, 0.35, 1.0), metallic=0.92, roughness=0.26
        ),
        "chain_gold_plate": dict(
            base_color=(0.76, 0.56, 0.18, 1.0), metallic=0.94, roughness=0.24
        ),
        "chain_steel_roller": dict(
            base_color=(0.22, 0.23, 0.25, 1.0), metallic=0.90, roughness=0.28
        ),
        "bronze_brass": dict(
            base_color=(0.82, 0.58, 0.20, 1.0), metallic=0.95, roughness=0.20
        ),
        "copper": dict(
            base_color=(0.85, 0.38, 0.16, 1.0), metallic=0.96, roughness=0.22
        ),

        # --- ПЛАСТИК, РЕЗИНА, ШИНЫ, КОЖА СИДЕНЬЯ ---
        "trim_black_matte": dict(
            base_color=(0.032, 0.034, 0.038, 1.0), metallic=0.02, roughness=0.60,
            proc_noise_scale=280.0, proc_bump=0.05
        ),
        "rubber_black": dict(
            base_color=(0.018, 0.019, 0.022, 1.0), metallic=0.0, roughness=0.76,
            proc_noise_scale=220.0, proc_bump=0.06
        ),
        "hose_braided": dict(
            base_color=(0.16, 0.17, 0.19, 1.0), metallic=0.65, roughness=0.40,
            proc_noise_scale=420.0, proc_bump=0.12
        ),
        "tire_rubber": dict(
            base_color=(0.018, 0.019, 0.021, 1.0), metallic=0.0, roughness=0.72,
            specular=0.45, bump_file="moto_tire_tread_bump.png", bump_strength=0.42
        ),
        "tire_sidewall": dict(
            base_color=(0.020, 0.021, 0.024, 1.0), metallic=0.0, roughness=0.68,
            specular=0.44, proc_noise_scale=240.0, proc_bump=0.06
        ),
        "seat_leather": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.62, sheen=0.30,
            tex_file="moto_seat_leather.png", bump_file="moto_seat_bump.png", bump_strength=0.16
        ),
        "seat_base_black": dict(
            base_color=(0.030, 0.032, 0.036, 1.0), metallic=0.0, roughness=0.68
        ),
        "switch_red": dict(
            base_color=(0.82, 0.04, 0.03, 1.0), metallic=0.04, roughness=0.30, coat=0.25
        ),
        "tool_pouch_yellow": dict(
            base_color=(0.82, 0.60, 0.04, 1.0), metallic=0.0, roughness=0.78, sheen=0.35
        ),
        "wire_red": dict(
            base_color=(0.76, 0.04, 0.03, 1.0), metallic=0.02, roughness=0.46
        ),
        "wire_blue": dict(
            base_color=(0.04, 0.24, 0.72, 1.0), metallic=0.02, roughness=0.46
        ),
        "fuse_yellow": dict(
            base_color=(0.90, 0.72, 0.05, 1.0), metallic=0.0, roughness=0.34
        ),
        "fuse_green": dict(
            base_color=(0.08, 0.62, 0.18, 1.0), metallic=0.0, roughness=0.34
        ),
        "brake_fluid_amber": dict(
            base_color=(0.88, 0.74, 0.28, 1.0), metallic=0.0, roughness=0.18, alpha=0.65
        ),

        # --- ОПТИКА (ФАРА, ПОВОРОТНИКИ, ЗАДНИЙ ФОНАРЬ) ---
        "headlight_reflector": dict(
            base_color=(0.98, 0.99, 1.0, 1.0), metallic=1.0, roughness=0.02
        ),
        "headlight_lens": dict(
            base_color=(0.95, 0.97, 1.0, 1.0), metallic=0.0, roughness=0.015,
            ior=1.50, alpha=0.14, coat=1.0,
            bump_file="headlight_flute_bump.png", bump_strength=0.10
        ),
        "headlight_bulb": dict(
            base_color=(1.0, 0.98, 0.90, 1.0), metallic=0.05, roughness=0.05,
            emission=(1.0, 0.96, 0.84, 1.0), emission_strength=3.6
        ),
        "turn_amber": dict(
            base_color=(0.96, 0.36, 0.008, 1.0), metallic=0.0, roughness=0.04,
            ior=1.52, alpha=0.80, coat=1.0, coat_rough=0.02,
            bump_file="taillight_prism_bump.png", bump_strength=0.22,
            emission=(0.96, 0.38, 0.01, 1.0), emission_strength=0.42
        ),
        "taillight_ruby": dict(
            base_color=(0.68, 0.008, 0.012, 1.0), metallic=0.0, roughness=0.03,
            ior=1.52, alpha=0.82, coat=1.0, coat_rough=0.01,
            bump_file="taillight_prism_bump.png", bump_strength=0.22,
            emission=(0.76, 0.012, 0.014, 1.0), emission_strength=0.55
        ),
        "reflector_red": dict(
            base_color=(0.78, 0.015, 0.015, 1.0), metallic=0.1, roughness=0.08,
            coat=1.0, bump_file="taillight_prism_bump.png", bump_strength=0.30
        ),
        "gauge_glass": dict(
            base_color=(0.96, 0.98, 1.0, 1.0), metallic=0.0, roughness=0.01,
            ior=1.48, alpha=0.05, coat=0.6
        ),

        # --- ПРИБОРЫ, ДЕКОЛИ И НОМЕР ---
        "gauge_speedo": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.22,
            tex_file="moto_speedometer.png", emission_strength=1.15
        ),
        "gauge_tacho": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.22,
            tex_file="moto_tachometer.png", emission_strength=1.15
        ),
        "gauge_indicators": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.18,
            tex_file="moto_indicator_bar.png", emission_strength=1.35
        ),
        "decal_tank_drivesim": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.04, roughness=0.16,
            coat=0.90, coat_rough=0.04, tex_file="moto_tank_decal.png", use_tex_alpha=True
        ),
        "decal_tail_ds650": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.04, roughness=0.18,
            coat=0.85, coat_rough=0.04, tex_file="moto_tail_decal.png", use_tex_alpha=True
        ),
        "sign_driving_school": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.32,
            coat=0.25, tex_file="moto_driving_school_sign.png", emission_strength=0.08
        ),
        "plate_moto_de": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.12, roughness=0.26,
            coat=0.35, tex_file="moto_plate_de.png",
            bump_file="moto_plate_de_bump.png", bump_strength=0.24
        ),

        # --- ДВИГАТЕЛЬ 650cc DOHC, СЦЕПЛЕНИЕ И КПП ---
        "engine_block_dark": dict(
            base_color=(0.075, 0.080, 0.088, 1.0), metallic=0.72, roughness=0.42,
            proc_noise_scale=220.0, proc_bump=0.09
        ),
        "engine_crankcase_silver": dict(
            base_color=(0.48, 0.50, 0.54, 1.0), metallic=0.86, roughness=0.34,
            proc_noise_scale=240.0, proc_bump=0.07
        ),
        "engine_valve_cover": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.58, roughness=0.30,
            tex_file="moto_valve_cover.png"
        ),
        "engine_side_badge": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.55, roughness=0.28,
            tex_file="moto_engine_badge.png"
        ),
        "radiator_fins": dict(
            base_color=(0.68, 0.70, 0.74, 1.0), metallic=0.88, roughness=0.28,
            bump_file="radiator_fins_bump.png", bump_strength=0.38
        ),
        "oil_filter_blue": dict(
            base_color=(0.04, 0.18, 0.50, 1.0), metallic=0.22, roughness=0.28, coat=0.45
        ),
        "clutch_friction_plate": dict(
            base_color=(0.24, 0.17, 0.11, 1.0), metallic=0.14, roughness=0.82,
            proc_noise_scale=340.0, proc_bump=0.14
        ),
        "spark_ceramic": dict(
            base_color=(0.94, 0.94, 0.92, 1.0), metallic=0.0, roughness=0.14, coat=0.6
        ),
        "battery_case": dict(
            base_color=(0.032, 0.034, 0.038, 1.0), metallic=0.02, roughness=0.46
        ),
        "battery_label": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.32,
            tex_file="moto_battery_label.png"
        ),
    }

    params = defs.get(name, dict(base_color=(0.6, 0.6, 0.6, 1.0), roughness=0.5))
    return _make_mat(name, **params)
