# -*- coding: utf-8 -*-
"""
Библиотека PBR-материалов для классического европейского дизельного вилочного погрузчика 2.5 т
(`generic_forklift`, DS-FL25) в нейтральном промышленном окрасе DriveSim Logistics:
- насыщенный янтарно-оранжевый промышленный окрас корпуса и крыльев;
- графитово-чёрная мачта, защитный каркас ROPS и массивный литой чугунный противовес;
- контрастные жёлто-чёрные полосы безопасности (hazard chevrons);
- кованая сталь вил, хром штоков гидроцилиндров, оранжевый проблесковый маячок,
  хвойная древесина европаллеты EPAL и аутентичные металлы 2.2D дизеля и гидростатики.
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
        # --- ФИРМЕННАЯ ПАЛИТРА DRIVESIM LOGISTICS (ЯНТАРНО-ОРАНЖЕВЫЙ + ГРАФИТ + ЧУГУН) ---
        "paint_logistics_amber": dict(
            base_color=(0.76, 0.24, 0.012, 1.0), metallic=0.10, roughness=0.20,
            coat=0.95, coat_rough=0.045, specular=0.62
        ),
        "paint_logistics_amber_satin": dict(
            base_color=(0.64, 0.20, 0.010, 1.0), metallic=0.08, roughness=0.34,
            coat=0.35, coat_rough=0.10
        ),
        "counterweight_graphite": dict(
            base_color=(0.048, 0.052, 0.058, 1.0), metallic=0.52, roughness=0.48,
            coat=0.12, proc_noise_scale=160.0, proc_bump=0.12
        ),
        "mast_graphite_steel": dict(
            base_color=(0.036, 0.039, 0.044, 1.0), metallic=0.58, roughness=0.38,
            coat=0.20, proc_noise_scale=220.0, proc_bump=0.06
        ),
        "rops_graphite": dict(
            base_color=(0.042, 0.046, 0.052, 1.0), metallic=0.38, roughness=0.36,
            coat=0.30, coat_rough=0.10
        ),
        "chassis_cast_iron": dict(
            base_color=(0.068, 0.072, 0.078, 1.0), metallic=0.68, roughness=0.46,
            proc_noise_scale=180.0, proc_bump=0.10
        ),
        "chassis_dark_steel": dict(
            base_color=(0.045, 0.048, 0.054, 1.0), metallic=0.52, roughness=0.40,
            proc_noise_scale=200.0, proc_bump=0.06
        ),
        "fork_forged_steel": dict(
            base_color=(0.14, 0.148, 0.158, 1.0), metallic=0.86, roughness=0.34,
            proc_noise_scale=150.0, proc_bump=0.08
        ),
        "fork_worn_tip": dict(
            base_color=(0.48, 0.50, 0.53, 1.0), metallic=0.94, roughness=0.24
        ),
        "chain_steel": dict(
            base_color=(0.24, 0.25, 0.27, 1.0), metallic=0.88, roughness=0.30
        ),
        "grille_black_mesh": dict(
            base_color=(0.022, 0.024, 0.028, 1.0), metallic=0.26, roughness=0.52,
            proc_noise_scale=320.0, proc_bump=0.14
        ),
        "rim_industrial_silver": dict(
            base_color=(0.74, 0.76, 0.79, 1.0), metallic=0.82, roughness=0.26,
            coat=0.40, coat_rough=0.09
        ),
        "step_checker_steel": dict(
            base_color=(0.11, 0.115, 0.122, 1.0), metallic=0.78, roughness=0.38,
            bump_file="checker_plate_bump.png", bump_strength=0.38
        ),
        "chrome": dict(
            base_color=(0.95, 0.96, 0.98, 1.0), metallic=1.0, roughness=0.04, coat=0.25
        ),
        "hydraulic_chrome": dict(
            base_color=(0.96, 0.97, 0.99, 1.0), metallic=1.0, roughness=0.025
        ),
        "mirror_chrome": dict(
            base_color=(0.98, 0.985, 0.99, 1.0), metallic=1.0, roughness=0.015
        ),
        "trim_black_matte": dict(
            base_color=(0.034, 0.036, 0.040, 1.0), metallic=0.02, roughness=0.66,
            proc_noise_scale=280.0, proc_bump=0.07
        ),
        "rubber_black": dict(
            base_color=(0.020, 0.021, 0.024, 1.0), metallic=0.0, roughness=0.78,
            proc_noise_scale=180.0, proc_bump=0.05
        ),
        "hydraulic_hose": dict(
            base_color=(0.026, 0.027, 0.030, 1.0), metallic=0.04, roughness=0.62,
            proc_noise_scale=260.0, proc_bump=0.09
        ),
        "tire_rubber": dict(
            base_color=(0.020, 0.021, 0.023, 1.0), metallic=0.0, roughness=0.74,
            specular=0.44, proc_noise_scale=220.0, proc_bump=0.10
        ),
        "exhaust_matte_black": dict(
            base_color=(0.050, 0.048, 0.046, 1.0), metallic=0.68, roughness=0.52,
            proc_noise_scale=200.0, proc_bump=0.10
        ),
        "exhaust_cast_iron": dict(
            base_color=(0.26, 0.16, 0.11, 1.0), metallic=0.72, roughness=0.56,
            proc_noise_scale=160.0, proc_bump=0.14
        ),
        "safety_yellow": dict(
            base_color=(0.94, 0.70, 0.015, 1.0), metallic=0.04, roughness=0.30, coat=0.30
        ),
        "seatbelt_orange": dict(
            base_color=(0.92, 0.28, 0.015, 1.0), metallic=0.0, roughness=0.72, sheen=0.45
        ),
        "hazard_stripes": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.04, roughness=0.32, coat=0.25,
            tex_file="hazard_stripes.png"
        ),
        "lever_red": dict(
            base_color=(0.82, 0.05, 0.04, 1.0), metallic=0.08, roughness=0.32
        ),
        "lever_yellow": dict(
            base_color=(0.92, 0.72, 0.02, 1.0), metallic=0.08, roughness=0.32
        ),
        "lever_blue": dict(
            base_color=(0.06, 0.28, 0.80, 1.0), metallic=0.08, roughness=0.32
        ),

        # --- ОПТИКА И МАЯЧОК ---
        "beacon_amber": dict(
            base_color=(0.98, 0.40, 0.008, 1.0), metallic=0.0, roughness=0.06,
            ior=1.52, alpha=0.82, coat=1.0, coat_rough=0.02,
            bump_file="headlight_flute_bump.png", bump_strength=0.24,
            emission=(1.0, 0.44, 0.02, 1.0), emission_strength=0.95
        ),
        "worklight_lens": dict(
            base_color=(0.92, 0.95, 0.98, 1.0), metallic=0.0, roughness=0.03,
            ior=1.50, alpha=0.28, coat=1.0,
            bump_file="headlight_flute_bump.png", bump_strength=0.14,
            emission=(1.0, 0.98, 0.92, 1.0), emission_strength=0.55
        ),
        "headlight_bulb": dict(
            base_color=(1.0, 0.97, 0.88, 1.0), metallic=0.1, roughness=0.08,
            emission=(1.0, 0.96, 0.84, 1.0), emission_strength=1.50
        ),
        "taillight_red": dict(
            base_color=(0.64, 0.008, 0.010, 1.0), metallic=0.0, roughness=0.03,
            ior=1.52, alpha=0.78, coat=1.0, coat_rough=0.01,
            bump_file="taillight_prism_bump.png", bump_strength=0.20,
            emission=(0.66, 0.010, 0.010, 1.0), emission_strength=0.32
        ),
        "taillight_amber": dict(
            base_color=(0.95, 0.36, 0.008, 1.0), metallic=0.0, roughness=0.03,
            ior=1.52, alpha=0.78, coat=1.0, coat_rough=0.01,
            bump_file="taillight_prism_bump.png", bump_strength=0.20,
            emission=(0.90, 0.36, 0.01, 1.0), emission_strength=0.32
        ),
        "taillight_clear": dict(
            base_color=(0.90, 0.92, 0.95, 1.0), metallic=0.02, roughness=0.04,
            ior=1.50, alpha=0.45, coat=1.0,
            bump_file="taillight_prism_bump.png", bump_strength=0.16
        ),

        # --- ДЕКОЛИ И ТАБЛИЧКИ ---
        "decal_logistics_banner": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.02, roughness=0.30,
            coat=0.20, tex_file="drivesim_logistics_banner.png", use_tex_alpha=True
        ),
        "decal_capacity_2500kg": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.02, roughness=0.30,
            coat=0.20, tex_file="capacity_badge_2500kg.png", use_tex_alpha=True
        ),
        "decal_counterweight": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.02, roughness=0.32,
            coat=0.18, tex_file="counterweight_badge.png", use_tex_alpha=True
        ),
        "roof_sign_driving_school": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.42,
            coat=0.10, tex_file="driving_school_sign.png", emission_strength=0.14
        ),
        "roof_sign_frame_blue": dict(
            base_color=(0.03, 0.09, 0.24, 1.0), metallic=0.12, roughness=0.22, coat=0.8, coat_rough=0.04
        ),
        "load_chart_plate": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.12, roughness=0.28,
            tex_file="load_chart_plate.png"
        ),

        # --- ЕВРОПАЛЛЕТА EPAL ---
        "pallet_wood": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.84,
            tex_file="pallet_wood.png", proc_noise_scale=95.0, proc_bump=0.16
        ),
        "pallet_epal_stamp": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.84,
            tex_file="pallet_epal_stamp.png", proc_noise_scale=95.0, proc_bump=0.14
        ),

        # --- КОКПИТ ОПЕРАТОРА ---
        "interior_dash_dark": dict(
            base_color=(0.055, 0.058, 0.064, 1.0), metallic=0.02, roughness=0.58,
            proc_noise_scale=300.0, proc_bump=0.06
        ),
        "interior_grey_plastic": dict(
            base_color=(0.20, 0.215, 0.235, 1.0), metallic=0.0, roughness=0.54,
            proc_noise_scale=260.0, proc_bump=0.05
        ),
        "floor_rubber_mat": dict(
            base_color=(0.045, 0.048, 0.052, 1.0), metallic=0.0, roughness=0.84,
            bump_file="checker_plate_bump.png", bump_strength=0.26
        ),
        "seat_fabric": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.90, sheen=0.55,
            tex_file="seat_fabric_forklift.png", proc_noise_scale=320.0, proc_bump=0.08
        ),
        "seat_bolster_dark": dict(
            base_color=(0.065, 0.068, 0.074, 1.0), metallic=0.0, roughness=0.76, sheen=0.35
        ),
        "gauge_cluster_forklift": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.20,
            tex_file="forklift_gauge_cluster.png", emission_strength=0.78
        ),

        # --- МЕХАНИКА 2.2D ДИЗЕЛЯ И ГИДРОСТАТИЧЕСКОЙ ТРАНСМИССИИ ---
        "cast_iron_block": dict(
            base_color=(0.13, 0.138, 0.148, 1.0), metallic=0.78, roughness=0.50,
            proc_noise_scale=180.0, proc_bump=0.12
        ),
        "hydro_housing_bluegrey": dict(
            base_color=(0.14, 0.18, 0.22, 1.0), metallic=0.72, roughness=0.42,
            proc_noise_scale=200.0, proc_bump=0.09
        ),
        "cast_aluminum": dict(
            base_color=(0.56, 0.58, 0.61, 1.0), metallic=0.88, roughness=0.34,
            proc_noise_scale=220.0, proc_bump=0.08
        ),
        "machined_aluminum": dict(
            base_color=(0.83, 0.85, 0.88, 1.0), metallic=0.95, roughness=0.15
        ),
        "machined_steel": dict(
            base_color=(0.74, 0.76, 0.79, 1.0), metallic=0.97, roughness=0.13
        ),
        "forged_steel": dict(
            base_color=(0.24, 0.25, 0.27, 1.0), metallic=0.90, roughness=0.34
        ),
        "hydraulic_bronze": dict(
            base_color=(0.82, 0.58, 0.20, 1.0), metallic=0.95, roughness=0.20
        ),
        "copper": dict(
            base_color=(0.84, 0.38, 0.17, 1.0), metallic=0.96, roughness=0.22
        ),
        "diesel_valve_cover": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.45, roughness=0.34,
            tex_file="diesel_valve_cover_22d.png"
        ),
        "radiator_fins": dict(
            base_color=(0.68, 0.70, 0.73, 1.0), metallic=0.88, roughness=0.28,
            bump_file="radiator_fins_bump.png", bump_strength=0.38
        ),
        "oil_filter_blue": dict(
            base_color=(0.06, 0.22, 0.54, 1.0), metallic=0.20, roughness=0.32, coat=0.4
        ),
        "fuel_filter_white": dict(
            base_color=(0.88, 0.89, 0.90, 1.0), metallic=0.10, roughness=0.34, coat=0.3
        ),
        "coolant_tank": dict(
            base_color=(0.86, 0.84, 0.78, 1.0), metallic=0.0, roughness=0.35, alpha=0.72
        ),
        "battery_case": dict(
            base_color=(0.035, 0.037, 0.042, 1.0), metallic=0.02, roughness=0.48
        ),
        "friction_pad": dict(
            base_color=(0.18, 0.15, 0.12, 1.0), metallic=0.15, roughness=0.86,
            proc_noise_scale=300.0, proc_bump=0.15
        ),
    }

    params = defs.get(name, dict(base_color=(0.6, 0.6, 0.6, 1.0), roughness=0.5))
    return _make_mat(name, **params)
