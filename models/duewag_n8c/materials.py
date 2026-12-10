# -*- coding: utf-8 -*-
"""
Библиотека PBR-материалов для классического 3-секционного 8-осного сочленённого трамвая
DUEWAG N8C (1986) в нейтральной собственной ливрее DriveSim Transit.
"""

import os
import bpy
from specs import TEX_DIR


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
              coat=0.0, coat_rough=0.05, alpha=1.0,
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
    bsdf.inputs["Alpha"].default_value = alpha
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = specular
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    if "Coat Roughness" in bsdf.inputs:
        bsdf.inputs["Coat Roughness"].default_value = coat_rough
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

    if use_tex_alpha or alpha < 0.99:
        if hasattr(mat, "surface_render_method"):
            mat.surface_render_method = "BLENDED"
        if use_tex_alpha:
            mat.use_backface_culling = True

    return mat


def get_material(name):
    """Возвращает готовый PBR-материал по имени."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]

    defs = {
        # --- ЭКСТЕРЬЕР DUEWAG N8C (НЕЙТРАЛЬНАЯ ЛИВРЕЯ DRIVESIM TRANSIT) ---
        # Фирменный светло-голубой (Himmelblau / DriveSim Sky Blue) + белый Polarweiß + жёлтые двери!
        "paint_sky_blue": dict(
            base_color=(0.055, 0.440, 0.800, 1.0), metallic=0.06, roughness=0.15,
            coat=1.0, coat_rough=0.035, specular=0.6
        ),
        "paint_polar_white": dict(
            base_color=(0.91, 0.92, 0.935, 1.0), metallic=0.03, roughness=0.14,
            coat=1.0, coat_rough=0.03, specular=0.6
        ),
        "paint_door_yellow": dict(
            base_color=(0.95, 0.68, 0.012, 1.0), metallic=0.04, roughness=0.16,
            coat=1.0, coat_rough=0.035, specular=0.6
        ),
        "livery_drivesim_blue": dict(
            base_color=(0.022, 0.135, 0.375, 1.0), metallic=0.14, roughness=0.16,
            coat=1.0, coat_rough=0.035, specular=0.6
        ),
        "paint_roof_grey": dict(
            base_color=(0.46, 0.49, 0.53, 1.0), metallic=0.05, roughness=0.42,
            coat=0.25, coat_rough=0.14
        ),
        "paint_skirt_grey": dict(
            base_color=(0.24, 0.26, 0.29, 1.0), metallic=0.08, roughness=0.38,
            coat=0.35, coat_rough=0.12
        ),
        "bumper_anthracite": dict(
            base_color=(0.13, 0.145, 0.165, 1.0), metallic=0.06, roughness=0.52,
            proc_noise_scale=220.0, proc_bump=0.05
        ),
        "bellows_rubber": dict(
            base_color=(0.065, 0.070, 0.078, 1.0), metallic=0.0, roughness=0.72,
            proc_noise_scale=160.0, proc_bump=0.06
        ),
        "rubber_black": dict(
            base_color=(0.024, 0.026, 0.029, 1.0), metallic=0.0, roughness=0.78,
            proc_noise_scale=180.0, proc_bump=0.04
        ),
        "trim_black_matte": dict(
            base_color=(0.042, 0.045, 0.050, 1.0), metallic=0.0, roughness=0.64,
            proc_noise_scale=260.0, proc_bump=0.05
        ),
        "gloss_black": dict(
            base_color=(0.018, 0.020, 0.024, 1.0), metallic=0.05, roughness=0.09, coat=0.9, coat_rough=0.03
        ),
        "chrome": dict(
            base_color=(0.94, 0.95, 0.97, 1.0), metallic=1.0, roughness=0.06, coat=0.2
        ),
        "brushed_aluminum": dict(
            base_color=(0.74, 0.77, 0.80, 1.0), metallic=0.92, roughness=0.26
        ),

        # --- ОПТИКА ФАР И СИГНАЛЬНЫХ ФОНАРЕЙ ---
        "glass_headlight": dict(
            base_color=(0.86, 0.90, 0.94, 1.0), metallic=0.0, roughness=0.03,
            alpha=0.22, coat=1.0, coat_rough=0.01, specular=1.0,
            bump_file="headlight_flute_bump.png", bump_strength=0.14
        ),
        "headlight_bulb_warm": dict(
            base_color=(1.0, 0.94, 0.80, 1.0), metallic=0.0, roughness=0.08,
            emission=(1.0, 0.93, 0.76, 1.0), emission_strength=2.2
        ),
        "taillight_red": dict(
            base_color=(0.64, 0.012, 0.014, 1.0), metallic=0.0, roughness=0.04,
            alpha=0.78, coat=1.0, coat_rough=0.015, specular=1.0,
            bump_file="taillight_prism_bump.png", bump_strength=0.18,
            emission=(0.76, 0.016, 0.014, 1.0), emission_strength=0.65
        ),
        "taillight_amber": dict(
            base_color=(0.94, 0.36, 0.010, 1.0), metallic=0.0, roughness=0.04,
            alpha=0.78, coat=1.0, coat_rough=0.015, specular=1.0,
            bump_file="taillight_prism_bump.png", bump_strength=0.18,
            emission=(0.95, 0.42, 0.015, 1.0), emission_strength=0.50
        ),
        "marker_white": dict(
            base_color=(0.96, 0.97, 0.99, 1.0), metallic=0.0, roughness=0.08, coat=0.9,
            emission=(1.0, 0.98, 0.92, 1.0), emission_strength=0.90
        ),
        "marker_red": dict(
            base_color=(0.84, 0.018, 0.018, 1.0), metallic=0.0, roughness=0.08, coat=0.9,
            emission=(0.95, 0.04, 0.03, 1.0), emission_strength=0.80
        ),

        # --- ТАБЛО И ДЕКОЛИ DRIVESIM TRANSIT ---
        "matrix_front": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.18,
            tex_file="matrix_front.png", emission_strength=1.45
        ),
        "matrix_side": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.18,
            tex_file="matrix_side.png", emission_strength=1.35
        ),
        "decal_drivesim_transit": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.30,
            coat=0.25, coat_rough=0.10, tex_file="drivesim_transit_decal.png", use_tex_alpha=True
        ),

        # --- КРЫШНОЕ ВЫСОКОВОЛЬТНОЕ ОБОРУДОВАНИЕ И ПОЛУПАНТОГРАФ ---
        "porcelain_insulator": dict(
            base_color=(0.28, 0.08, 0.045, 1.0), metallic=0.02, roughness=0.09,
            coat=1.0, coat_rough=0.02, specular=0.8
        ),
        "panto_red": dict(
            base_color=(0.68, 0.055, 0.038, 1.0), metallic=0.22, roughness=0.26,
            coat=0.6, coat_rough=0.08
        ),
        "panto_frame_dark": dict(
            base_color=(0.14, 0.15, 0.17, 1.0), metallic=0.72, roughness=0.34
        ),
        "carbon_strip": dict(
            base_color=(0.06, 0.062, 0.066, 1.0), metallic=0.25, roughness=0.45
        ),
        "copper_busbar": dict(
            base_color=(0.86, 0.42, 0.20, 1.0), metallic=0.96, roughness=0.22
        ),
        "resistor_grid": dict(
            base_color=(0.36, 0.33, 0.30, 1.0), metallic=0.85, roughness=0.44
        ),
        "chopper_heatsink": dict(
            base_color=(0.68, 0.71, 0.75, 1.0), metallic=0.90, roughness=0.28
        ),

        # --- ТЕЛЕЖКИ, КОЛЁСА 1435 ММ, ТОРМОЗА, ТЯГОВЫЙ МОТОР И РЕДУКТОР ---
        "chassis_black": dict(
            base_color=(0.055, 0.058, 0.064, 1.0), metallic=0.42, roughness=0.52,
            proc_noise_scale=120.0, proc_bump=0.05
        ),
        "bogie_grey": dict(
            base_color=(0.14, 0.155, 0.175, 1.0), metallic=0.55, roughness=0.46,
            proc_noise_scale=110.0, proc_bump=0.06
        ),
        "steel_wheel_tread": dict(
            base_color=(0.76, 0.78, 0.81, 1.0), metallic=0.96, roughness=0.18
        ),
        "steel_wheel_web": dict(
            base_color=(0.22, 0.24, 0.27, 1.0), metallic=0.72, roughness=0.42
        ),
        "machined_steel": dict(
            base_color=(0.72, 0.75, 0.79, 1.0), metallic=0.94, roughness=0.20
        ),
        "cast_iron": dict(
            base_color=(0.24, 0.25, 0.27, 1.0), metallic=0.78, roughness=0.48,
            proc_noise_scale=180.0, proc_bump=0.08
        ),
        "cast_aluminum": dict(
            base_color=(0.62, 0.65, 0.69, 1.0), metallic=0.86, roughness=0.34,
            proc_noise_scale=160.0, proc_bump=0.05
        ),
        "brake_rotor": dict(
            base_color=(0.74, 0.76, 0.78, 1.0), metallic=0.92, roughness=0.26,
            tex_file="brake_rotor_tex.png"
        ),
        "brake_caliper_red": dict(
            base_color=(0.56, 0.06, 0.04, 1.0), metallic=0.35, roughness=0.36
        ),
        "rail_brake_yellow": dict(
            base_color=(0.82, 0.56, 0.04, 1.0), metallic=0.38, roughness=0.38
        ),
        "motor_housing_blue": dict(
            base_color=(0.12, 0.24, 0.38, 1.0), metallic=0.52, roughness=0.38
        ),
        "copper_winding": dict(
            base_color=(0.84, 0.36, 0.14, 1.0), metallic=0.94, roughness=0.24,
            coat=0.55, coat_rough=0.10
        ),
        "commutator_copper": dict(
            base_color=(0.92, 0.50, 0.24, 1.0), metallic=0.98, roughness=0.14
        ),
        "stator_laminations": dict(
            base_color=(0.30, 0.33, 0.38, 1.0), metallic=0.86, roughness=0.36,
            proc_noise_scale=300.0, proc_bump=0.08
        ),
        "insulation_amber": dict(
            base_color=(0.72, 0.42, 0.06, 1.0), metallic=0.05, roughness=0.32, coat=0.4
        ),
        "gear_brass": dict(
            base_color=(0.82, 0.62, 0.18, 1.0), metallic=0.92, roughness=0.22
        ),
        "motor_nameplate": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.25, roughness=0.28,
            tex_file="duewag_motor_plate.png"
        ),

        # --- САЛОН И КАБИНЫ ВАГОНОВОЖАТОГО N8C ---
        "interior_wall_cream": dict(
            base_color=(0.82, 0.80, 0.74, 1.0), metallic=0.0, roughness=0.44
        ),
        "interior_ceiling_white": dict(
            base_color=(0.88, 0.89, 0.90, 1.0), metallic=0.0, roughness=0.40
        ),
        "interior_wood_trim": dict(
            base_color=(0.56, 0.30, 0.12, 1.0), metallic=0.0, roughness=0.36,
            coat=0.35, coat_rough=0.14
        ),
        "floor_altro": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.62,
            tex_file="tram_floor_altro.png", proc_noise_scale=240.0, proc_bump=0.05
        ),
        "turntable_steel": dict(
            base_color=(0.34, 0.36, 0.39, 1.0), metallic=0.78, roughness=0.38,
            proc_noise_scale=180.0, proc_bump=0.06
        ),
        "seat_fabric": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.84, sheen=0.45,
            tex_file="tram_seat_fabric.png"
        ),
        "seat_shell_dark": dict(
            base_color=(0.14, 0.15, 0.17, 1.0), metallic=0.05, roughness=0.48
        ),
        "handrail_silver": dict(
            base_color=(0.82, 0.85, 0.88, 1.0), metallic=0.94, roughness=0.18
        ),
        "handrail_yellow": dict(
            base_color=(0.95, 0.70, 0.015, 1.0), metallic=0.10, roughness=0.22,
            coat=0.82, coat_rough=0.05
        ),
        "validator_orange": dict(
            base_color=(0.94, 0.32, 0.02, 1.0), metallic=0.04, roughness=0.28, coat=0.4
        ),
        "step_ribbed_steel": dict(
            base_color=(0.48, 0.50, 0.54, 1.0), metallic=0.84, roughness=0.36,
            proc_noise_scale=200.0, proc_bump=0.09
        ),
        "step_edge_yellow": dict(
            base_color=(0.96, 0.76, 0.02, 1.0), metallic=0.0, roughness=0.42
        ),
        "interior_lamp_emissive": dict(
            base_color=(0.98, 0.97, 0.92, 1.0), metallic=0.0, roughness=0.20,
            emission=(1.0, 0.97, 0.88, 1.0), emission_strength=1.15
        ),
        "cockpit_dash_grey": dict(
            base_color=(0.16, 0.175, 0.195, 1.0), metallic=0.08, roughness=0.52,
            proc_noise_scale=240.0, proc_bump=0.04
        ),
        "cockpit_gauges": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.22,
            tex_file="tram_cockpit_gauges.png", emission_strength=0.42
        ),
        "cockpit_ibis": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.24,
            tex_file="tram_ibis_panel.png", emission_strength=0.35
        ),
        "controller_knob_red": dict(
            base_color=(0.78, 0.06, 0.04, 1.0), metallic=0.08, roughness=0.22, coat=0.7
        ),
    }

    spec = defs.get(name, dict(base_color=(0.5, 0.5, 0.5, 1.0), roughness=0.5))
    return _make_mat(name, **spec)
