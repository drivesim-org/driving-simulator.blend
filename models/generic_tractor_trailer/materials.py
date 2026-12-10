# -*- coding: utf-8 -*-
"""
Библиотека PBR-материалов для классического европейского трактора 4WD с двухосным прицепом
(`generic_tractor_trailer`) в нейтральном фирменном окрасе DriveSim Agri:
- насыщенный классический тракторный красный (капот, крыша ROPS, крылья, борта прицепа);
- тёмно-серый чугун шасси, мостов, балластных грузов, 3-точечной навески и рамы прицепа;
- серебристые диски колёс, матовый каркас ROPS, оранжевый проблесковый маячок,
- зелёный немецкий сельхозномер DS AG 400, знак SMV и аутентичные металлы 4.5L дизеля и КПП.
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
        # --- ФИРМЕННАЯ ПАЛИТРА DRIVESIM AGRI (КЛАССИЧЕСКИЙ ТРАКТОРНЫЙ КРАСНЫЙ + ЧУГУН + СЕРЕБРО) ---
        "paint_tractor_red": dict(
            base_color=(0.48, 0.015, 0.012, 1.0), metallic=0.10, roughness=0.17,
            coat=1.0, coat_rough=0.035, specular=0.62
        ),
        "paint_tractor_red_matte": dict(
            base_color=(0.36, 0.014, 0.012, 1.0), metallic=0.08, roughness=0.34,
            coat=0.30, coat_rough=0.10
        ),
        "paint_trailer_red": dict(
            base_color=(0.44, 0.018, 0.013, 1.0), metallic=0.12, roughness=0.22,
            coat=0.75, coat_rough=0.06, specular=0.58
        ),
        "chassis_cast_iron": dict(
            base_color=(0.072, 0.076, 0.082, 1.0), metallic=0.68, roughness=0.46,
            proc_noise_scale=180.0, proc_bump=0.11
        ),
        "chassis_dark_steel": dict(
            base_color=(0.052, 0.056, 0.062, 1.0), metallic=0.48, roughness=0.42,
            proc_noise_scale=210.0, proc_bump=0.06
        ),
        "cab_frame_dark": dict(
            base_color=(0.038, 0.041, 0.046, 1.0), metallic=0.32, roughness=0.40,
            coat=0.25, coat_rough=0.12
        ),
        "grille_black_mesh": dict(
            base_color=(0.025, 0.027, 0.030, 1.0), metallic=0.24, roughness=0.52,
            proc_noise_scale=320.0, proc_bump=0.12
        ),
        "rim_silver": dict(
            base_color=(0.78, 0.80, 0.83, 1.0), metallic=0.84, roughness=0.24,
            coat=0.45, coat_rough=0.08
        ),
        "trailer_floor_steel": dict(
            base_color=(0.14, 0.145, 0.152, 1.0), metallic=0.76, roughness=0.44,
            bump_file="checker_plate_bump.png", bump_strength=0.28
        ),
        "step_checker_steel": dict(
            base_color=(0.11, 0.115, 0.122, 1.0), metallic=0.78, roughness=0.38,
            bump_file="checker_plate_bump.png", bump_strength=0.36
        ),
        "chrome": dict(
            base_color=(0.95, 0.96, 0.98, 1.0), metallic=1.0, roughness=0.04, coat=0.25
        ),
        "hydraulic_chrome": dict(
            base_color=(0.96, 0.97, 0.99, 1.0), metallic=1.0, roughness=0.03
        ),
        "mirror_chrome": dict(
            base_color=(0.98, 0.985, 0.99, 1.0), metallic=1.0, roughness=0.015
        ),
        "trim_black_matte": dict(
            base_color=(0.036, 0.038, 0.042, 1.0), metallic=0.02, roughness=0.66,
            proc_noise_scale=280.0, proc_bump=0.07
        ),
        "rubber_black": dict(
            base_color=(0.022, 0.023, 0.025, 1.0), metallic=0.0, roughness=0.78,
            proc_noise_scale=180.0, proc_bump=0.05
        ),
        "tire_rubber": dict(
            base_color=(0.020, 0.021, 0.023, 1.0), metallic=0.0, roughness=0.74,
            specular=0.44, proc_noise_scale=220.0, proc_bump=0.10
        ),
        "exhaust_matte_black": dict(
            base_color=(0.048, 0.046, 0.045, 1.0), metallic=0.65, roughness=0.54,
            proc_noise_scale=200.0, proc_bump=0.10
        ),
        "exhaust_cast_iron": dict(
            base_color=(0.26, 0.16, 0.11, 1.0), metallic=0.72, roughness=0.58,
            proc_noise_scale=160.0, proc_bump=0.14
        ),
        "pto_shield_yellow": dict(
            base_color=(0.92, 0.68, 0.02, 1.0), metallic=0.04, roughness=0.34, coat=0.25
        ),
        "scv_red": dict(
            base_color=(0.82, 0.05, 0.04, 1.0), metallic=0.15, roughness=0.34
        ),
        "scv_blue": dict(
            base_color=(0.05, 0.24, 0.78, 1.0), metallic=0.15, roughness=0.34
        ),
        "scv_green": dict(
            base_color=(0.05, 0.56, 0.16, 1.0), metallic=0.15, roughness=0.34
        ),
        "scv_yellow": dict(
            base_color=(0.92, 0.72, 0.03, 1.0), metallic=0.15, roughness=0.34
        ),
        "smv_orange": dict(
            base_color=(0.96, 0.24, 0.01, 1.0), metallic=0.0, roughness=0.24,
            coat=0.6, emission=(0.96, 0.24, 0.01, 1.0), emission_strength=0.18
        ),
        "smv_red_border": dict(
            base_color=(0.74, 0.015, 0.012, 1.0), metallic=0.05, roughness=0.16,
            coat=0.9, bump_file="taillight_prism_bump.png", bump_strength=0.22,
            emission=(0.68, 0.012, 0.012, 1.0), emission_strength=0.16
        ),

        # --- ОПТИКА И МАЯЧОК ---
        "beacon_amber": dict(
            base_color=(0.98, 0.38, 0.008, 1.0), metallic=0.0, roughness=0.06,
            ior=1.52, alpha=0.80, coat=1.0, coat_rough=0.02,
            bump_file="headlight_flute_bump.png", bump_strength=0.24,
            emission=(1.0, 0.42, 0.02, 1.0), emission_strength=0.85
        ),
        "glass_headlight": dict(
            base_color=(0.86, 0.90, 0.94, 1.0), metallic=0.0, roughness=0.025,
            ior=1.52, alpha=0.18, coat=1.0, coat_rough=0.01, specular=1.0,
            bump_file="headlight_flute_bump.png", bump_strength=0.16
        ),
        "worklight_lens": dict(
            base_color=(0.92, 0.95, 0.98, 1.0), metallic=0.0, roughness=0.04,
            ior=1.50, alpha=0.32, coat=1.0, emission=(1.0, 0.98, 0.90, 1.0), emission_strength=0.45
        ),
        "headlight_bulb": dict(
            base_color=(1.0, 0.96, 0.86, 1.0), metallic=0.1, roughness=0.08,
            emission=(1.0, 0.95, 0.82, 1.0), emission_strength=1.40
        ),
        "taillight_red": dict(
            base_color=(0.62, 0.008, 0.010, 1.0), metallic=0.0, roughness=0.03,
            ior=1.52, alpha=0.76, coat=1.0, coat_rough=0.01,
            bump_file="taillight_prism_bump.png", bump_strength=0.20,
            emission=(0.64, 0.010, 0.010, 1.0), emission_strength=0.28
        ),
        "taillight_amber": dict(
            base_color=(0.94, 0.36, 0.008, 1.0), metallic=0.0, roughness=0.03,
            ior=1.52, alpha=0.76, coat=1.0, coat_rough=0.01,
            bump_file="taillight_prism_bump.png", bump_strength=0.20,
            emission=(0.88, 0.34, 0.01, 1.0), emission_strength=0.28
        ),
        "taillight_clear": dict(
            base_color=(0.90, 0.92, 0.95, 1.0), metallic=0.02, roughness=0.04,
            ior=1.50, alpha=0.42, coat=1.0,
            bump_file="taillight_prism_bump.png", bump_strength=0.16
        ),

        # --- НОМЕРА, ДЕКОЛИ И ТАБЛИЧКИ ---
        "license_plate_agri": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.18, roughness=0.26, coat=0.35, coat_rough=0.12,
            tex_file="agri_license_plate_de.png", bump_file="agri_license_plate_de_bump.png", bump_strength=0.28
        ),
        "plate_holder_drivesim": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.45,
            tex_file="plate_holder_drivesim.png"
        ),
        "decal_agri_banner": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.02, roughness=0.32,
            coat=0.20, tex_file="drivesim_agri_banner.png", use_tex_alpha=True
        ),
        "decal_hood_stripe": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.02, roughness=0.32,
            coat=0.20, tex_file="hood_stripe_decal.png", use_tex_alpha=True
        ),
        "roof_sign_driving_school": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.42,
            coat=0.10, tex_file="driving_school_sign.png", emission_strength=0.14
        ),
        "roof_sign_frame_blue": dict(
            base_color=(0.03, 0.09, 0.24, 1.0), metallic=0.12, roughness=0.22, coat=0.8, coat_rough=0.04
        ),
        "speed_sign_40": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.34,
            tex_file="speed_sign_40.png", use_tex_alpha=True
        ),
        "speed_sign_25": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.34,
            tex_file="speed_sign_25.png", use_tex_alpha=True
        ),

        # --- ИНТЕРЬЕР КАБИНЫ ROPS ---
        "interior_dash_dark": dict(
            base_color=(0.068, 0.072, 0.078, 1.0), metallic=0.02, roughness=0.58,
            proc_noise_scale=300.0, proc_bump=0.06
        ),
        "interior_grey_plastic": dict(
            base_color=(0.24, 0.255, 0.28, 1.0), metallic=0.0, roughness=0.54,
            proc_noise_scale=260.0, proc_bump=0.05
        ),
        "cab_headliner": dict(
            base_color=(0.66, 0.67, 0.69, 1.0), metallic=0.0, roughness=0.90, sheen=0.30
        ),
        "floor_rubber_mat": dict(
            base_color=(0.055, 0.058, 0.062, 1.0), metallic=0.0, roughness=0.84,
            bump_file="checker_plate_bump.png", bump_strength=0.22
        ),
        "seat_fabric": dict(
            base_color=(0.30, 0.31, 0.34, 1.0), metallic=0.0, roughness=0.92, sheen=0.60,
            tex_file="tractor_seat_fabric.png", proc_noise_scale=340.0, proc_bump=0.08
        ),
        "seat_bolster_dark": dict(
            base_color=(0.075, 0.080, 0.088, 1.0), metallic=0.0, roughness=0.76, sheen=0.35
        ),
        "gauge_cluster_tractor": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.20,
            tex_file="tractor_gauge_cluster.png", emission_strength=0.72
        ),

        # --- МЕХАНИКА ДИЗЕЛЯ 4.5L И 16-КПП ---
        "cast_iron_block": dict(
            base_color=(0.13, 0.138, 0.148, 1.0), metallic=0.78, roughness=0.52,
            proc_noise_scale=180.0, proc_bump=0.12
        ),
        "cast_aluminum": dict(
            base_color=(0.56, 0.58, 0.61, 1.0), metallic=0.88, roughness=0.36,
            proc_noise_scale=220.0, proc_bump=0.09
        ),
        "machined_aluminum": dict(
            base_color=(0.83, 0.85, 0.88, 1.0), metallic=0.95, roughness=0.16
        ),
        "machined_steel": dict(
            base_color=(0.74, 0.76, 0.79, 1.0), metallic=0.97, roughness=0.14
        ),
        "forged_steel": dict(
            base_color=(0.24, 0.25, 0.27, 1.0), metallic=0.90, roughness=0.36
        ),
        "synchro_bronze": dict(
            base_color=(0.80, 0.57, 0.21, 1.0), metallic=0.94, roughness=0.22
        ),
        "copper": dict(
            base_color=(0.82, 0.38, 0.18, 1.0), metallic=0.96, roughness=0.24
        ),
        "diesel_valve_cover": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.45, roughness=0.34,
            tex_file="diesel_valve_cover.png"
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
        "friction_pad": dict(
            base_color=(0.18, 0.15, 0.12, 1.0), metallic=0.15, roughness=0.86,
            proc_noise_scale=300.0, proc_bump=0.15
        ),
    }

    params = defs.get(name, dict(base_color=(0.6, 0.6, 0.6, 1.0), roughness=0.5))
    return _make_mat(name, **params)
