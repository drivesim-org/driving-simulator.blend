# -*- coding: utf-8 -*-
"""
Библиотека PBR-материалов для лёгкого 2-местного учебного самолёта-высокоплана
(`generic_aircraft`) в нейтральной фирменной ливрее DriveSim Air (D-EDSM):
- чистый глянцевый Polarweiß с микрорельефом авиационных панелей и заклёпок;
- классическая кобальтово-синяя (#0E3B8C) и авиационная красная (#CC1C24) ливрея;
- полированный зеркальный дюраль (кок винта, олео-шток, трубка Пито);
- аутентичные металлы 4-цилиндрового оппозитного авиадвигателя Flat-4 Boxer 160 hp;
- авиационные навигационные огни (АНО), стробы, маяк на киле и посадочные фары;
- приборка Six-Pack + NAV/COM, кожа/ткань кресел, 4-точечные ремни и деколи D-EDSM.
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
        # --- ФИРМЕННАЯ ЛИВРЕЯ DRIVESIM AIR (POLARWEISS + КОБАЛЬТОВЫЙ СИНИЙ + АВИАЦИОННЫЙ КРАСНЫЙ) ---
        "paint_polar_white": dict(
            base_color=(0.89, 0.905, 0.925, 1.0), metallic=0.06, roughness=0.18,
            coat=1.0, coat_rough=0.035, specular=0.60,
            bump_file="rivet_panel_bump.png", bump_strength=0.07
        ),
        "paint_polar_white_smooth": dict(
            base_color=(0.90, 0.915, 0.935, 1.0), metallic=0.06, roughness=0.16,
            coat=1.0, coat_rough=0.03, specular=0.62
        ),
        "paint_cobalt_blue": dict(
            base_color=(0.018, 0.095, 0.38, 1.0), metallic=0.18, roughness=0.17,
            coat=1.0, coat_rough=0.03, specular=0.64
        ),
        "paint_aviation_red": dict(
            base_color=(0.68, 0.022, 0.032, 1.0), metallic=0.12, roughness=0.18,
            coat=1.0, coat_rough=0.035, specular=0.62
        ),
        "paint_strut_white": dict(
            base_color=(0.86, 0.88, 0.90, 1.0), metallic=0.10, roughness=0.22,
            coat=0.85, coat_rough=0.05
        ),
        "paint_gear_leg": dict(
            base_color=(0.82, 0.84, 0.87, 1.0), metallic=0.16, roughness=0.26,
            coat=0.70, coat_rough=0.06
        ),
        "paint_wingtip_blue": dict(
            base_color=(0.018, 0.095, 0.38, 1.0), metallic=0.15, roughness=0.20,
            coat=0.95, coat_rough=0.04
        ),
        "paint_interior_grey": dict(
            base_color=(0.30, 0.32, 0.35, 1.0), metallic=0.14, roughness=0.46,
            proc_noise_scale=220.0, proc_bump=0.04
        ),
        "primer_zinc_green": dict(
            base_color=(0.24, 0.36, 0.22, 1.0), metallic=0.35, roughness=0.44,
            proc_noise_scale=200.0, proc_bump=0.05
        ),

        # --- ПОЛИРОВАННЫЙ АЛЮМИНИЙ, ХРОМ, ВИНТ И ШАССИ ---
        "spinner_chrome": dict(
            base_color=(0.96, 0.97, 0.99, 1.0), metallic=1.0, roughness=0.035, coat=0.30
        ),
        "chrome": dict(
            base_color=(0.95, 0.96, 0.98, 1.0), metallic=1.0, roughness=0.04, coat=0.25
        ),
        "aluminum_anodized": dict(
            base_color=(0.76, 0.78, 0.82, 1.0), metallic=0.92, roughness=0.22
        ),
        "aluminum_firewall": dict(
            base_color=(0.68, 0.70, 0.74, 1.0), metallic=0.90, roughness=0.28,
            proc_noise_scale=180.0, proc_bump=0.06
        ),
        "prop_blade_dark": dict(
            base_color=(0.065, 0.070, 0.078, 1.0), metallic=0.68, roughness=0.26,
            coat=0.45, coat_rough=0.08
        ),
        "prop_blade_silver": dict(
            base_color=(0.72, 0.74, 0.78, 1.0), metallic=0.92, roughness=0.20
        ),
        "prop_tip_yellow": dict(
            base_color=(0.96, 0.74, 0.015, 1.0), metallic=0.05, roughness=0.22, coat=0.65
        ),
        "prop_tip_red": dict(
            base_color=(0.78, 0.03, 0.03, 1.0), metallic=0.05, roughness=0.22, coat=0.65
        ),
        "wheel_rim_silver": dict(
            base_color=(0.76, 0.78, 0.81, 1.0), metallic=0.86, roughness=0.24, coat=0.35
        ),
        "brake_disc_steel": dict(
            base_color=(0.54, 0.56, 0.59, 1.0), metallic=0.94, roughness=0.26,
            proc_noise_scale=280.0, proc_bump=0.05
        ),
        "brake_caliper_red": dict(
            base_color=(0.56, 0.04, 0.04, 1.0), metallic=0.35, roughness=0.34, coat=0.35
        ),
        "tire_rubber": dict(
            base_color=(0.020, 0.021, 0.024, 1.0), metallic=0.0, roughness=0.74,
            specular=0.42, proc_noise_scale=220.0, proc_bump=0.08
        ),
        "rubber_seal_black": dict(
            base_color=(0.018, 0.019, 0.022, 1.0), metallic=0.0, roughness=0.72,
            proc_noise_scale=240.0, proc_bump=0.05
        ),
        "step_antislip": dict(
            base_color=(0.032, 0.034, 0.038, 1.0), metallic=0.20, roughness=0.82,
            bump_file="checker_plate_bump.png", bump_strength=0.36
        ),

        # --- ОПТИКА, НАВИГАЦИОННЫЕ ОГНИ (АНО), МАЯК И ФАРЫ ---
        "nav_red": dict(
            base_color=(0.95, 0.02, 0.02, 1.0), metallic=0.0, roughness=0.05,
            ior=1.50, alpha=0.84, coat=1.0,
            emission=(1.0, 0.04, 0.03, 1.0), emission_strength=2.2
        ),
        "nav_green": dict(
            base_color=(0.02, 0.88, 0.14, 1.0), metallic=0.0, roughness=0.05,
            ior=1.50, alpha=0.84, coat=1.0,
            emission=(0.04, 1.0, 0.18, 1.0), emission_strength=2.2
        ),
        "nav_white": dict(
            base_color=(0.96, 0.98, 1.0, 1.0), metallic=0.0, roughness=0.04,
            ior=1.50, alpha=0.82, coat=1.0,
            emission=(1.0, 0.99, 0.95, 1.0), emission_strength=2.0
        ),
        "beacon_red": dict(
            base_color=(0.92, 0.015, 0.015, 1.0), metallic=0.0, roughness=0.05,
            ior=1.52, alpha=0.86, coat=1.0,
            bump_file="headlight_flute_bump.png", bump_strength=0.22,
            emission=(1.0, 0.04, 0.02, 1.0), emission_strength=2.6
        ),
        "landing_light_lens": dict(
            base_color=(0.95, 0.97, 1.0, 1.0), metallic=0.0, roughness=0.03,
            ior=1.50, alpha=0.30, coat=1.0,
            bump_file="headlight_flute_bump.png", bump_strength=0.14,
            emission=(1.0, 0.98, 0.90, 1.0), emission_strength=0.65
        ),
        "landing_bulb": dict(
            base_color=(1.0, 0.98, 0.90, 1.0), metallic=0.1, roughness=0.06,
            emission=(1.0, 0.97, 0.88, 1.0), emission_strength=2.4
        ),

        # --- ДЕКОЛИ И ЛИВРЕЯ (ПРОЗРАЧНЫЙ ФОН) ---
        "decal_reg_dedsm": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.04, roughness=0.22,
            coat=0.70, tex_file="decal_reg_dedsm.png", use_tex_alpha=True
        ),
        "decal_drivesim_air": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.04, roughness=0.22,
            coat=0.70, tex_file="decal_drivesim_air.png", use_tex_alpha=True
        ),
        "decal_tail_emblem": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.04, roughness=0.22,
            coat=0.70, tex_file="decal_tail_emblem.png", use_tex_alpha=True
        ),
        "decal_wing_reg": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.04, roughness=0.24,
            coat=0.60, tex_file="decal_wing_reg.png", use_tex_alpha=True
        ),
        "decal_boxer_plaque": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.35, roughness=0.28,
            coat=0.35, tex_file="boxer_engine_plaque.png"
        ),
        "decal_checklist": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.06, roughness=0.34,
            tex_file="cockpit_checklist.png"
        ),

        # --- КОКПИТ ПИЛОТОВ (2-МЕСТНЫЙ С ДВОЙНЫМ УПРАВЛЕНИЕМ) ---
        "cockpit_panel_sixpack": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.02, roughness=0.22,
            tex_file="six_pack_panel.png", emission_strength=0.42
        ),
        "cockpit_dash_dark": dict(
            base_color=(0.042, 0.045, 0.052, 1.0), metallic=0.06, roughness=0.58,
            proc_noise_scale=280.0, proc_bump=0.06
        ),
        "cockpit_glareshield": dict(
            base_color=(0.028, 0.030, 0.035, 1.0), metallic=0.0, roughness=0.74,
            proc_noise_scale=240.0, proc_bump=0.08
        ),
        "cockpit_carpet_navy": dict(
            base_color=(0.055, 0.075, 0.115, 1.0), metallic=0.0, roughness=0.92,
            sheen=0.50, proc_noise_scale=320.0, proc_bump=0.14
        ),
        "cockpit_door_trim": dict(
            base_color=(0.24, 0.26, 0.30, 1.0), metallic=0.02, roughness=0.62,
            proc_noise_scale=240.0, proc_bump=0.06
        ),
        "seat_aviation_fabric": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.86, sheen=0.45,
            tex_file="seat_aviation_fabric.png", proc_noise_scale=280.0, proc_bump=0.07
        ),
        "seat_bolster_navy": dict(
            base_color=(0.055, 0.085, 0.145, 1.0), metallic=0.0, roughness=0.56, sheen=0.25,
            proc_noise_scale=260.0, proc_bump=0.06
        ),
        "harness_red": dict(
            base_color=(0.76, 0.035, 0.040, 1.0), metallic=0.0, roughness=0.72, sheen=0.45
        ),
        "yoke_grip_black": dict(
            base_color=(0.030, 0.032, 0.036, 1.0), metallic=0.04, roughness=0.52,
            proc_noise_scale=300.0, proc_bump=0.06
        ),
        "knob_red": dict(
            base_color=(0.82, 0.035, 0.035, 1.0), metallic=0.08, roughness=0.28, coat=0.4
        ),
        "knob_black": dict(
            base_color=(0.035, 0.037, 0.042, 1.0), metallic=0.06, roughness=0.34, coat=0.3
        ),
        "knob_blue": dict(
            base_color=(0.04, 0.22, 0.72, 1.0), metallic=0.08, roughness=0.28, coat=0.4
        ),
        "knob_grey": dict(
            base_color=(0.45, 0.48, 0.52, 1.0), metallic=0.12, roughness=0.34
        ),
        "aviation_map_paper": dict(
            base_color=(0.90, 0.88, 0.80, 1.0), metallic=0.0, roughness=0.80
        ),
        "extinguisher_red": dict(
            base_color=(0.78, 0.03, 0.03, 1.0), metallic=0.14, roughness=0.24, coat=0.65
        ),

        # --- МЕХАНИКА 4-ЦИЛИНДРОВОГО ОППОЗИТНОГО ДВИГАТЕЛЯ FLAT-4 BOXER 160 HP ---
        "boxer_crankcase_al": dict(
            base_color=(0.56, 0.58, 0.62, 1.0), metallic=0.84, roughness=0.36,
            proc_noise_scale=210.0, proc_bump=0.09
        ),
        "boxer_cylinder_finned": dict(
            base_color=(0.14, 0.15, 0.165, 1.0), metallic=0.84, roughness=0.42,
            proc_noise_scale=200.0, proc_bump=0.08
        ),
        "boxer_head_al": dict(
            base_color=(0.68, 0.70, 0.74, 1.0), metallic=0.88, roughness=0.30,
            proc_noise_scale=220.0, proc_bump=0.06
        ),
        "boxer_rocker_blue": dict(
            base_color=(0.04, 0.16, 0.48, 1.0), metallic=0.48, roughness=0.26, coat=0.55
        ),
        "boxer_baffle_black": dict(
            base_color=(0.045, 0.048, 0.055, 1.0), metallic=0.42, roughness=0.40
        ),
        "engine_mount_steel": dict(
            base_color=(0.12, 0.15, 0.19, 1.0), metallic=0.52, roughness=0.34, coat=0.25
        ),
        "exhaust_heat_steel": dict(
            base_color=(0.46, 0.36, 0.27, 1.0), metallic=0.86, roughness=0.38,
            proc_noise_scale=180.0, proc_bump=0.08
        ),
        "machined_steel": dict(
            base_color=(0.76, 0.78, 0.82, 1.0), metallic=0.97, roughness=0.13
        ),
        "machined_aluminum": dict(
            base_color=(0.84, 0.86, 0.89, 1.0), metallic=0.95, roughness=0.15
        ),
        "forged_steel": dict(
            base_color=(0.24, 0.25, 0.28, 1.0), metallic=0.90, roughness=0.32
        ),
        "bronze_gear": dict(
            base_color=(0.82, 0.56, 0.18, 1.0), metallic=0.95, roughness=0.20
        ),
        "copper": dict(
            base_color=(0.86, 0.38, 0.16, 1.0), metallic=0.96, roughness=0.20
        ),
        "magneto_case": dict(
            base_color=(0.16, 0.17, 0.19, 1.0), metallic=0.55, roughness=0.38
        ),
        "magneto_cap_red": dict(
            base_color=(0.64, 0.06, 0.05, 1.0), metallic=0.08, roughness=0.36
        ),
        "ignition_lead_blue": dict(
            base_color=(0.06, 0.26, 0.72, 1.0), metallic=0.05, roughness=0.42
        ),
        "oil_cooler_fins": dict(
            base_color=(0.66, 0.68, 0.72, 1.0), metallic=0.88, roughness=0.28,
            bump_file="radiator_fins_bump.png", bump_strength=0.36
        ),
        "oil_filter_orange": dict(
            base_color=(0.86, 0.30, 0.02, 1.0), metallic=0.18, roughness=0.30, coat=0.45
        ),
        "fuel_hose_braided": dict(
            base_color=(0.36, 0.38, 0.42, 1.0), metallic=0.72, roughness=0.44,
            proc_noise_scale=320.0, proc_bump=0.14
        ),
        "control_cable_steel": dict(
            base_color=(0.52, 0.54, 0.58, 1.0), metallic=0.92, roughness=0.28
        ),
        "pulley_phenolic": dict(
            base_color=(0.32, 0.15, 0.06, 1.0), metallic=0.05, roughness=0.42
        ),
        "battery_case": dict(
            base_color=(0.035, 0.038, 0.044, 1.0), metallic=0.04, roughness=0.48
        ),
    }

    params = defs.get(name, dict(base_color=(0.6, 0.6, 0.6, 1.0), roughness=0.5))
    return _make_mat(name, **params)
