# -*- coding: utf-8 -*-
"""
Библиотека PBR-материалов для немецкого модульного автомобиля скорой помощи
Koffer-RTW («RETTUNGSDIENST 112», до 2001 г.):
- Альпийский белый #F2F3EF (RAL 9010 Reinweiß) с прозрачным лаком;
- Флуоресцентный сигнально-красный #E8321E (RAL 3024 Tagesleuchtrot);
- Поликарбонат синих проблесковых маяков (с внутренним свечением) и прозрачной оптики;
- PIL-текстуры ливреи RETTUNGSDIENST 112, Star of Life, NOTRUF 112, задней маркировки,
  немецкого госномера, приборной панели VDO, радиостанции BOS, монитора ЭКГ/дефибриллятора;
- Медицинские интерьерные материалы (антибактериальный пластик, нержавеющая сталь каталки,
  ярко-оранжевый матрас Ferno, медицинский линолеум, баллоны кислорода, светодиодные панели).
"""

import os
import bpy
from specs import TEX_DIR

_CACHE = {}


def _srgb_to_linear(c):
    if c <= 0.04045:
        return c / 12.92
    return ((c + 0.055) / 1.055) ** 2.4


def hex_rgba(hex_str, alpha=1.0):
    h = hex_str.lstrip("#")
    r = _srgb_to_linear(int(h[0:2], 16) / 255.0)
    g = _srgb_to_linear(int(h[2:4], 16) / 255.0)
    b = _srgb_to_linear(int(h[4:6], 16) / 255.0)
    return (r, g, b, alpha)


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
              proc_noise_scale=0.0, proc_bump=0.0, use_tex_alpha=False,
              emissive_from_tex=False):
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
            tex_node.extension = "CLIP" if use_tex_alpha else "EXTEND"
            nt.links.new(tex_node.outputs["Color"], bsdf.inputs["Base Color"])
            if use_tex_alpha:
                nt.links.new(tex_node.outputs["Alpha"], bsdf.inputs["Alpha"])
            if emissive_from_tex and emission_strength > 0.0:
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

    col_alpine = hex_rgba("#F2F3EF")
    col_red    = hex_rgba("#E8321E")

    defs = {
        # --- ЭКСТЕРЬЕР KOFFER-RTW (ALPINE WHITE #F2F3EF + SIGNAL RED #E8321E) ---
        "paint_alpine_white": dict(
            base_color=col_alpine, metallic=0.03, roughness=0.14,
            coat=1.0, coat_rough=0.03, specular=0.60
        ),
        "paint_white_inner": dict(
            base_color=hex_rgba("#E6E8E2"), metallic=0.02, roughness=0.30,
            coat=0.30, coat_rough=0.10
        ),
        "paint_signal_red": dict(
            base_color=col_red, metallic=0.02, roughness=0.16,
            coat=0.95, coat_rough=0.03, specular=0.60,
            emission=col_red, emission_strength=0.04
        ),
        "paint_koffer_edge_white": dict(
            base_color=hex_rgba("#ECEEE9"), metallic=0.10, roughness=0.22,
            coat=0.65, coat_rough=0.06
        ),
        "chrome": dict(
            base_color=(0.95, 0.96, 0.98, 1.0), metallic=1.0, roughness=0.05, coat=0.2
        ),
        "mirror_chrome": dict(
            base_color=(0.98, 0.985, 0.99, 1.0), metallic=1.0, roughness=0.025
        ),
        "brushed_stainless": dict(
            base_color=(0.74, 0.77, 0.80, 1.0), metallic=0.95, roughness=0.22,
            proc_noise_scale=420.0, proc_bump=0.02
        ),
        "aluminum_step": dict(
            base_color=(0.76, 0.79, 0.82, 1.0), metallic=0.92, roughness=0.28,
            bump_file="diamond_plate_bump.png", bump_strength=0.34
        ),
        "aluminum_trim": dict(
            base_color=(0.78, 0.80, 0.83, 1.0), metallic=0.88, roughness=0.24
        ),
        "gloss_black": dict(
            base_color=(0.018, 0.019, 0.022, 1.0), metallic=0.05, roughness=0.09, coat=0.9, coat_rough=0.03
        ),
        "trim_black_matte": dict(
            base_color=(0.042, 0.044, 0.048, 1.0), metallic=0.0, roughness=0.68,
            proc_noise_scale=280.0, proc_bump=0.07
        ),
        "bumper_black_textured": dict(
            base_color=(0.050, 0.052, 0.056, 1.0), metallic=0.0, roughness=0.72,
            specular=0.40, proc_noise_scale=340.0, proc_bump=0.10
        ),
        "rubber_black": dict(
            base_color=(0.026, 0.027, 0.030, 1.0), metallic=0.0, roughness=0.80,
            proc_noise_scale=180.0, proc_bump=0.04
        ),
        "tire_rubber": dict(
            base_color=(0.020, 0.021, 0.023, 1.0), metallic=0.0, roughness=0.74,
            specular=0.42, proc_noise_scale=240.0, proc_bump=0.09
        ),
        "steel_wheel_silver": dict(
            base_color=(0.74, 0.76, 0.79, 1.0), metallic=0.84, roughness=0.24, coat=0.45, coat_rough=0.08
        ),
        "alloy_silver": dict(
            base_color=(0.78, 0.80, 0.84, 1.0), metallic=0.92, roughness=0.18, coat=0.50, coat_rough=0.06
        ),

        # --- СТЕКЛА И СВЕТОТЕХНИКА / СПЕЦСИГНАЛЫ ---
        "glass_windshield": dict(
            base_color=(0.09, 0.14, 0.15, 1.0), metallic=0.0, roughness=0.02,
            ior=1.52, alpha=0.24, coat=1.0, coat_rough=0.01, specular=1.0
        ),
        "glass_side_clear": dict(
            base_color=(0.11, 0.16, 0.17, 1.0), metallic=0.0, roughness=0.02,
            ior=1.52, alpha=0.26, coat=1.0, coat_rough=0.01, specular=1.0
        ),
        "glass_frosted_medical": dict(
            base_color=(0.62, 0.70, 0.74, 1.0), metallic=0.0, roughness=0.22,
            ior=1.50, alpha=0.62, coat=0.85, coat_rough=0.04, specular=0.9
        ),
        "glass_headlight": dict(
            base_color=(0.94, 0.96, 0.99, 1.0), metallic=0.0, roughness=0.018,
            ior=1.52, alpha=0.12, coat=1.0, coat_rough=0.01, specular=1.0,
            bump_file="headlight_flute_bump.png", bump_strength=0.10
        ),
        "glass_turn_clear": dict(
            base_color=(0.88, 0.90, 0.92, 1.0), metallic=0.02, roughness=0.04,
            ior=1.50, alpha=0.28, coat=1.0, coat_rough=0.015, specular=1.0,
            bump_file="taillight_prism_bump.png", bump_strength=0.18
        ),
        "headlight_dark_chrome": dict(
            base_color=(0.11, 0.115, 0.125, 1.0), metallic=0.85, roughness=0.18, coat=0.4
        ),
        "halogen_bulb": dict(
            base_color=(1.0, 0.96, 0.86, 1.0), metallic=0.1, roughness=0.08,
            emission=(1.0, 0.95, 0.82, 1.0), emission_strength=1.8
        ),
        "amber_bulb": dict(
            base_color=(0.98, 0.44, 0.02, 1.0), metallic=0.12, roughness=0.10, coat=0.8,
            emission=(1.0, 0.45, 0.02, 1.0), emission_strength=0.55
        ),
        "blue_beacon_lens": dict(
            base_color=(0.012, 0.14, 0.96, 1.0), metallic=0.0, roughness=0.04,
            ior=1.54, alpha=0.68, coat=1.0, coat_rough=0.015, specular=1.0,
            bump_file="taillight_prism_bump.png", bump_strength=0.12,
            emission=(0.02, 0.24, 1.0, 1.0), emission_strength=1.35
        ),
        "blue_beacon_core": dict(
            base_color=(0.28, 0.65, 1.0, 1.0), metallic=0.2, roughness=0.08,
            emission=(0.18, 0.58, 1.0, 1.0), emission_strength=6.5
        ),
        "worklight_lens": dict(
            base_color=(0.92, 0.95, 0.98, 1.0), metallic=0.0, roughness=0.08,
            ior=1.50, alpha=0.45, coat=1.0,
            emission=(0.95, 0.97, 1.0, 1.0), emission_strength=0.45
        ),
        "taillight_red": dict(
            base_color=(0.56, 0.008, 0.010, 1.0), metallic=0.0, roughness=0.028,
            ior=1.52, alpha=0.70, coat=1.0, coat_rough=0.01, specular=1.0,
            bump_file="taillight_prism_bump.png", bump_strength=0.16,
            emission=(0.48, 0.008, 0.008, 1.0), emission_strength=0.22
        ),
        "taillight_amber": dict(
            base_color=(0.90, 0.32, 0.008, 1.0), metallic=0.0, roughness=0.03,
            ior=1.52, alpha=0.70, coat=1.0, coat_rough=0.012, specular=1.0,
            bump_file="taillight_prism_bump.png", bump_strength=0.16,
            emission=(0.78, 0.28, 0.01, 1.0), emission_strength=0.20
        ),
        "taillight_clear": dict(
            base_color=(0.86, 0.89, 0.92, 1.0), metallic=0.04, roughness=0.04,
            ior=1.50, alpha=0.40, coat=1.0, coat_rough=0.015, specular=1.0,
            bump_file="taillight_prism_bump.png", bump_strength=0.16
        ),
        "marker_amber": dict(
            base_color=(0.95, 0.42, 0.01, 1.0), metallic=0.0, roughness=0.08, coat=0.9,
            emission=(0.95, 0.42, 0.01, 1.0), emission_strength=0.65
        ),
        "marker_red": dict(
            base_color=(0.82, 0.02, 0.02, 1.0), metallic=0.0, roughness=0.08, coat=0.9,
            emission=(0.82, 0.02, 0.02, 1.0), emission_strength=0.65
        ),
        "rettbox_yellow": dict(
            base_color=hex_rgba("#F2C21A"), metallic=0.0, roughness=0.30, coat=0.4
        ),

        # --- ГРАФИКА И ТЕКСТУРЫ ЛИВРЕИ (PIL) ---
        "livery_side_left": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.02, roughness=0.26,
            coat=0.42, coat_rough=0.06, tex_file="livery_side_left.png"
        ),
        "livery_side_right": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.02, roughness=0.26,
            coat=0.42, coat_rough=0.06, tex_file="livery_side_right.png"
        ),
        "livery_side_door_right": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.02, roughness=0.26,
            coat=0.42, coat_rough=0.06, tex_file="livery_side_door_right.png"
        ),
        "alcove_notruf_112": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.02, roughness=0.24,
            coat=0.40, coat_rough=0.06, tex_file="alcove_notruf_112.png"
        ),
        "hood_decal_rtw": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.02, roughness=0.24,
            coat=0.40, coat_rough=0.08, tex_file="hood_star_rettung.png", use_tex_alpha=True
        ),
        "rear_door_livery_L": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.02, roughness=0.26,
            coat=0.42, coat_rough=0.06, tex_file="rear_door_left.png"
        ),
        "rear_door_livery_R": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.02, roughness=0.26,
            coat=0.42, coat_rough=0.06, tex_file="rear_door_right.png"
        ),
        "rear_header_livery": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.02, roughness=0.26,
            coat=0.42, coat_rough=0.06, tex_file="rear_header_text.png"
        ),
        "rear_chevron_L": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.02, roughness=0.26,
            coat=0.42, coat_rough=0.06, tex_file="rear_corner_chevron_L.png"
        ),
        "rear_chevron_R": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.02, roughness=0.26,
            coat=0.42, coat_rough=0.06, tex_file="rear_corner_chevron_R.png"
        ),
        "license_plate": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.18, roughness=0.26, coat=0.35, coat_rough=0.10,
            tex_file="license_plate_rtw.png", bump_file="license_plate_rtw_bump.png", bump_strength=0.26
        ),

        # --- ИНТЕРЬЕР КАБИНЫ ---
        "dash_dark_grey": dict(
            base_color=(0.072, 0.075, 0.082, 1.0), metallic=0.0, roughness=0.62,
            proc_noise_scale=320.0, proc_bump=0.06
        ),
        "cab_grey_plastic": dict(
            base_color=(0.22, 0.23, 0.25, 1.0), metallic=0.0, roughness=0.58,
            proc_noise_scale=260.0, proc_bump=0.05
        ),
        "cab_seat_fabric": dict(
            base_color=(0.14, 0.16, 0.21, 1.0), metallic=0.0, roughness=0.88, sheen=0.55,
            proc_noise_scale=380.0, proc_bump=0.08
        ),
        "cab_headliner": dict(
            base_color=(0.72, 0.73, 0.74, 1.0), metallic=0.0, roughness=0.90, sheen=0.25
        ),
        "cab_cluster_tex": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.18,
            tex_file="cab_cluster_vdo.png", emission_strength=0.85, emissive_from_tex=True
        ),
        "cab_siren_radio_tex": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.32,
            tex_file="cab_siren_radio.png", emission_strength=0.45, emissive_from_tex=True
        ),

        # --- ИНТЕРЬЕР ПАЦИЕНТСКОГО ОТСЕКА (МЕДИЦИНСКИЙ САЛОН) ---
        "med_wall_white": dict(
            base_color=hex_rgba("#EEF0EC"), metallic=0.0, roughness=0.34,
            coat=0.25, coat_rough=0.14
        ),
        "med_cabinet_panel": dict(
            base_color=hex_rgba("#DCE2E6"), metallic=0.04, roughness=0.30,
            coat=0.35, coat_rough=0.10
        ),
        "med_cabinet_door_acrylic": dict(
            base_color=(0.72, 0.80, 0.86, 1.0), metallic=0.0, roughness=0.08,
            ior=1.49, alpha=0.32, coat=0.90, coat_rough=0.03
        ),
        "med_floor_pvc": dict(
            base_color=hex_rgba("#6E8899"), metallic=0.0, roughness=0.54,
            proc_noise_scale=460.0, proc_bump=0.06
        ),
        "med_counter_top": dict(
            base_color=hex_rgba("#CFD6DB"), metallic=0.05, roughness=0.26, coat=0.4
        ),
        "stretcher_orange": dict(
            base_color=hex_rgba("#F25514"), metallic=0.0, roughness=0.46,
            coat=0.18, coat_rough=0.25, sheen=0.18,
            proc_noise_scale=280.0, proc_bump=0.04
        ),
        "stretcher_strap_black": dict(
            base_color=(0.035, 0.037, 0.040, 1.0), metallic=0.0, roughness=0.78, sheen=0.25
        ),
        "seat_belt_red": dict(
            base_color=hex_rgba("#D81E1E"), metallic=0.0, roughness=0.72, sheen=0.25
        ),
        "medic_seat_grey": dict(
            base_color=hex_rgba("#3B424A"), metallic=0.0, roughness=0.58, sheen=0.20,
            proc_noise_scale=260.0, proc_bump=0.05
        ),
        "med_drawer_blue": dict(
            base_color=hex_rgba("#1A5CA8"), metallic=0.0, roughness=0.32, coat=0.3
        ),
        "med_drawer_red": dict(
            base_color=hex_rgba("#D92620"), metallic=0.0, roughness=0.32, coat=0.3
        ),
        "med_drawer_yellow": dict(
            base_color=hex_rgba("#EAB816"), metallic=0.0, roughness=0.32, coat=0.3
        ),
        "med_drawer_green": dict(
            base_color=hex_rgba("#1D8A4E"), metallic=0.0, roughness=0.32, coat=0.3
        ),
        "oxygen_white": dict(
            base_color=hex_rgba("#F4F6F8"), metallic=0.12, roughness=0.22, coat=0.80, coat_rough=0.05
        ),
        "brass_valve": dict(
            base_color=(0.82, 0.62, 0.22, 1.0), metallic=0.96, roughness=0.22
        ),
        "ecg_housing_grey": dict(
            base_color=hex_rgba("#30363E"), metallic=0.05, roughness=0.42
        ),
        "ecg_screen_tex": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.14,
            tex_file="ecg_defib_screen.png", emission_strength=1.55, emissive_from_tex=True
        ),
        "led_panel_white": dict(
            base_color=(0.98, 0.99, 1.0, 1.0), metallic=0.0, roughness=0.18,
            emission=(0.96, 0.98, 1.0, 1.0), emission_strength=4.2
        ),
        "led_strip_blue": dict(
            base_color=(0.20, 0.55, 1.0, 1.0), metallic=0.0, roughness=0.20,
            emission=(0.14, 0.50, 1.0, 1.0), emission_strength=2.2
        ),
        "grab_rail_yellow": dict(
            base_color=hex_rgba("#F2C40F"), metallic=0.08, roughness=0.28, coat=0.5
        ),
        "iv_bag_clear": dict(
            base_color=(0.86, 0.93, 0.96, 1.0), metallic=0.0, roughness=0.14,
            ior=1.42, alpha=0.55, coat=0.8
        ),
        "jumpkit_red": dict(
            base_color=hex_rgba("#CC1B1B"), metallic=0.0, roughness=0.72, sheen=0.35
        ),
        "reflective_silver": dict(
            base_color=(0.86, 0.89, 0.92, 1.0), metallic=0.72, roughness=0.18,
            emission=(0.75, 0.80, 0.85, 1.0), emission_strength=0.18
        ),

        # --- ШАССИ, ДВИГАТЕЛЬ И ТОРМОЗА ---
        "chassis_black": dict(
            base_color=(0.045, 0.047, 0.052, 1.0), metallic=0.35, roughness=0.56,
            proc_noise_scale=220.0, proc_bump=0.06
        ),
        "cast_iron_block": dict(
            base_color=(0.14, 0.145, 0.155, 1.0), metallic=0.72, roughness=0.58,
            proc_noise_scale=300.0, proc_bump=0.08
        ),
        "cast_aluminum": dict(
            base_color=(0.64, 0.66, 0.69, 1.0), metallic=0.88, roughness=0.36,
            proc_noise_scale=260.0, proc_bump=0.05
        ),
        "machined_steel": dict(
            base_color=(0.72, 0.74, 0.77, 1.0), metallic=0.95, roughness=0.22
        ),
        "forged_steel": dict(
            base_color=(0.30, 0.32, 0.35, 1.0), metallic=0.85, roughness=0.38
        ),
        "exhaust_steel": dict(
            base_color=(0.48, 0.44, 0.39, 1.0), metallic=0.82, roughness=0.44,
            proc_noise_scale=200.0, proc_bump=0.06
        ),
        "brake_rotor": dict(
            base_color=(0.68, 0.70, 0.73, 1.0), metallic=0.94, roughness=0.26,
            tex_file="brake_rotor_tex.png"
        ),
        "brake_caliper": dict(
            base_color=(0.36, 0.37, 0.39, 1.0), metallic=0.65, roughness=0.42
        ),
        "friction_pad": dict(
            base_color=(0.09, 0.085, 0.08, 1.0), metallic=0.1, roughness=0.85
        ),
        "coolant_tank_white": dict(
            base_color=(0.82, 0.85, 0.86, 1.0), metallic=0.0, roughness=0.36, alpha=0.88
        ),
        "copper_wire": dict(
            base_color=(0.85, 0.42, 0.18, 1.0), metallic=0.92, roughness=0.26
        ),
    }

    if name not in defs:
        return _make_mat(name)
    return _make_mat(name, **defs[name])
