#!/usr/bin/env python3
"""Модульный генератор заводских рулей, рулевых колонок, замков зажигания и подрулевых переключателей VW и Audi.

Создаёт автономные игровые сборки (~1,800–3,200 треугольников) с чистой иерархией пивотов:
  - SteeringWheel_Pivot       (вращающееся рулевое колесо: обод, спицы, подушка Airbag, эмблема, MFL/S-бейдж)
  - SteeringColumn_Shroud_Root (неподвижный кожух колонки, контактное кольцо, замок зажигания с ключом)
      - Stalk_Turn_Pivot      (левый рычаг поворотников / дальнего света / GRA)
      - Stalk_Wiper_Pivot     (правый рычаг стеклоочистителей / MFA / FIS)
      - Stalk_Light_Pivot     (верхний левый рычаг света фар — только Audi A4 B5!)
"""

import math
import os
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
TEX_DIR = os.path.join(SCRIPT_DIR, "textures")


# ---------------------------------------------------------------------------
# Спецификации 10 заводских рулей и рулевых колонок VW + Audi
# ---------------------------------------------------------------------------
VEHICLE_SPECS = {
    "passat3bg": {
        "title": "VW Passat B5 GP (3BG) 2001 Highline — 4-Spoke Wood/Leather MFL",
        "brand": "vw",
        "rim_radius": 0.186,
        "rim_rx": 0.0165,       # радиальная толщина обода
        "rim_ry": 0.0185,       # глубина сечения обода
        "dish": 0.026,
        "thumb_rests": 0.65,
        "rim_style": "wood_leather",   # верх и низ Vavona дерево, бока кожа
        "wood_arcs_deg": [(40.0, 140.0), (242.0, 298.0)],
        "spokes": [
            # (угол_град, ширина_у_ступицы, ширина_у_обода, толщина, тип)
            (184.0, 0.044, 0.036, 0.023, "horiz_mfl"),
            (-4.0,  0.044, 0.036, 0.023, "horiz_mfl"),
            (242.0, 0.035, 0.027, 0.021, "lower"),
            (298.0, 0.035, 0.027, 0.021, "lower"),
        ],
        "airbag_shape": "vw_3bg_shield",
        "airbag_w": 0.072,
        "airbag_h": 0.068,
        "airbag_depth": 0.027,
        "airbag_horns": False,
        "emblem_style": "vw_blue_chrome",
        "emblem_radius": 0.0255,
        "mfl_pods": True,
        "s_badge": False,
        "audi_chrome_frame": False,
        "shroud_end_y": 0.205,
        "shroud_w": 0.100,
        "shroud_h": 0.094,
        "stalk_turn_gra": True,
        "stalk_wiper_trip": "MFA",
        "stalk_light_audi_b5": False,
        "stalk_len": 0.132,
        "key_style": "vw_flip",
    },
    "passat3b": {
        "title": "VW Passat B5 (3B) 1998 — Pre-Facelift 4-Spoke Comfort",
        "brand": "vw",
        "rim_radius": 0.188,
        "rim_rx": 0.0165,
        "rim_ry": 0.0180,
        "dish": 0.028,
        "thumb_rests": 0.30,
        "rim_style": "smooth_leather",
        "spokes": [
            (182.0, 0.042, 0.031, 0.022, "horiz"),
            (-2.0,  0.042, 0.031, 0.022, "horiz"),
            (236.0, 0.035, 0.028, 0.021, "lower"),
            (304.0, 0.035, 0.028, 0.021, "lower"),
        ],
        "airbag_shape": "vw_3b_wide_trap",
        "airbag_w": 0.082,
        "airbag_h": 0.066,
        "airbag_depth": 0.028,
        "airbag_horns": True,
        "emblem_style": "vw_embossed_dark",
        "emblem_radius": 0.0250,
        "mfl_pods": False,
        "s_badge": False,
        "audi_chrome_frame": False,
        "shroud_end_y": 0.205,
        "shroud_w": 0.100,
        "shroud_h": 0.094,
        "stalk_turn_gra": False,
        "stalk_wiper_trip": "MFA",
        "stalk_light_audi_b5": False,
        "stalk_len": 0.132,
        "key_style": "vw_classic",
    },
    "golf4": {
        "title": "VW Golf IV (1J) 1999 — 3-Spoke Sport Perforated Leather",
        "brand": "vw",
        "rim_radius": 0.183,
        "rim_rx": 0.0175,
        "rim_ry": 0.0195,
        "dish": 0.026,
        "thumb_rests": 1.00,
        "rim_style": "perf_leather",
        "spokes": [
            (185.0, 0.048, 0.036, 0.024, "horiz_sport"),
            (-5.0,  0.048, 0.036, 0.024, "horiz_sport"),
            (270.0, 0.052, 0.038, 0.023, "bot_sport"),
        ],
        "airbag_shape": "vw_golf4_tri",
        "airbag_w": 0.075,
        "airbag_h": 0.070,
        "airbag_depth": 0.027,
        "airbag_horns": True,
        "emblem_style": "vw_black_chrome",
        "emblem_radius": 0.0255,
        "mfl_pods": False,
        "s_badge": False,
        "audi_chrome_frame": False,
        "shroud_end_y": 0.265,
        "shroud_w": 0.102,
        "shroud_h": 0.095,
        "stalk_turn_gra": True,
        "stalk_wiper_trip": "MFA",
        "stalk_light_audi_b5": False,
        "stalk_len": 0.130,
        "key_style": "vw_flip",
    },
    "bora": {
        "title": "VW Bora (1J2) 2000 — 4-Spoke Comfort Leather",
        "brand": "vw",
        "rim_radius": 0.186,
        "rim_rx": 0.0165,
        "rim_ry": 0.0182,
        "dish": 0.027,
        "thumb_rests": 0.45,
        "rim_style": "smooth_leather",
        "spokes": [
            (183.0, 0.041, 0.031, 0.022, "horiz"),
            (-3.0,  0.041, 0.031, 0.022, "horiz"),
            (243.0, 0.034, 0.027, 0.021, "lower"),
            (297.0, 0.034, 0.027, 0.021, "lower"),
        ],
        "airbag_shape": "vw_bora_squircle",
        "airbag_w": 0.076,
        "airbag_h": 0.070,
        "airbag_depth": 0.030,
        "airbag_horns": True,
        "emblem_style": "vw_black_chrome",
        "emblem_radius": 0.0250,
        "mfl_pods": False,
        "s_badge": False,
        "audi_chrome_frame": False,
        "shroud_end_y": 0.265,
        "shroud_w": 0.102,
        "shroud_h": 0.095,
        "stalk_turn_gra": True,
        "stalk_wiper_trip": "MFA",
        "stalk_light_audi_b5": False,
        "stalk_len": 0.130,
        "key_style": "vw_flip",
    },
    "polo3": {
        "title": "VW Polo III (6N2) 2000 — Compact 4-Spoke Steering Wheel",
        "brand": "vw",
        "rim_radius": 0.178,
        "rim_rx": 0.0158,
        "rim_ry": 0.0174,
        "dish": 0.025,
        "thumb_rests": 0.35,
        "rim_style": "smooth_leather",
        "spokes": [
            (184.0, 0.037, 0.028, 0.021, "horiz"),
            (-4.0,  0.037, 0.028, 0.021, "horiz"),
            (244.0, 0.032, 0.025, 0.020, "lower"),
            (296.0, 0.032, 0.025, 0.020, "lower"),
        ],
        "airbag_shape": "vw_polo_compact",
        "airbag_w": 0.070,
        "airbag_h": 0.064,
        "airbag_depth": 0.025,
        "airbag_horns": True,
        "emblem_style": "vw_black_chrome",
        "emblem_radius": 0.0235,
        "mfl_pods": False,
        "s_badge": False,
        "audi_chrome_frame": False,
        "shroud_end_y": 0.265,
        "shroud_w": 0.096,
        "shroud_h": 0.090,
        "stalk_turn_gra": False,
        "stalk_wiper_trip": "MFA",
        "stalk_light_audi_b5": False,
        "stalk_len": 0.122,
        "key_style": "vw_classic",
    },
    "lupo": {
        "title": "VW Lupo (6X) 1999 — Iconic Rounded 3-Spoke Steering Wheel",
        "brand": "vw",
        "rim_radius": 0.175,
        "rim_rx": 0.0160,
        "rim_ry": 0.0176,
        "dish": 0.024,
        "thumb_rests": 0.55,
        "rim_style": "smooth_leather",
        "spokes": [
            (188.0, 0.040, 0.030, 0.021, "horiz"),
            (-8.0,  0.040, 0.030, 0.021, "horiz"),
            (270.0, 0.042, 0.031, 0.021, "bot_lupo"),
        ],
        "airbag_shape": "vw_lupo_round",
        "airbag_w": 0.066,
        "airbag_h": 0.066,
        "airbag_depth": 0.028,
        "airbag_horns": False,
        "emblem_style": "vw_black_chrome",
        "emblem_radius": 0.0230,
        "mfl_pods": False,
        "s_badge": False,
        "audi_chrome_frame": False,
        "shroud_end_y": 0.265,
        "shroud_w": 0.094,
        "shroud_h": 0.088,
        "stalk_turn_gra": False,
        "stalk_wiper_trip": "MFA",
        "stalk_light_audi_b5": False,
        "stalk_len": 0.118,
        "key_style": "vw_classic",
    },
    "t4": {
        "title": "VW Transporter T4 GP 1998 — Commercial 4-Spoke Heavy-Duty",
        "brand": "vw",
        "rim_radius": 0.194,
        "rim_rx": 0.0175,
        "rim_ry": 0.0185,
        "dish": 0.038,
        "thumb_rests": 0.20,
        "rim_style": "pu_commercial",
        "spokes": [
            (180.0, 0.045, 0.034, 0.024, "horiz"),
            (0.0,   0.045, 0.034, 0.024, "horiz"),
            (230.0, 0.038, 0.030, 0.023, "lower"),
            (310.0, 0.038, 0.030, 0.023, "lower"),
        ],
        "airbag_shape": "vw_t4_heavy",
        "airbag_w": 0.086,
        "airbag_h": 0.072,
        "airbag_depth": 0.032,
        "airbag_horns": True,
        "emblem_style": "vw_embossed_dark",
        "emblem_radius": 0.0270,
        "mfl_pods": False,
        "s_badge": False,
        "audi_chrome_frame": False,
        "shroud_end_y": 0.305,
        "shroud_w": 0.108,
        "shroud_h": 0.100,
        "stalk_turn_gra": True,
        "stalk_wiper_trip": "MFA",
        "stalk_light_audi_b5": False,
        "stalk_len": 0.144,
        "key_style": "vw_classic",
    },
    "sharan": {
        "title": "VW Sharan (7M) 2000 — 4-Spoke MPV Raised-Hub Steering Wheel",
        "brand": "vw",
        "rim_radius": 0.189,
        "rim_rx": 0.0168,
        "rim_ry": 0.0184,
        "dish": 0.030,
        "thumb_rests": 0.40,
        "rim_style": "smooth_leather",
        "spokes": [
            (182.0, 0.042, 0.032, 0.022, "horiz"),
            (-2.0,  0.042, 0.032, 0.022, "horiz"),
            (240.0, 0.036, 0.028, 0.021, "lower"),
            (300.0, 0.036, 0.028, 0.021, "lower"),
        ],
        "airbag_shape": "vw_sharan_pillow",
        "airbag_w": 0.079,
        "airbag_h": 0.072,
        "airbag_depth": 0.032,
        "airbag_horns": True,
        "emblem_style": "vw_blue_chrome",
        "emblem_radius": 0.0255,
        "mfl_pods": False,
        "s_badge": False,
        "audi_chrome_frame": False,
        "shroud_end_y": 0.265,
        "shroud_w": 0.104,
        "shroud_h": 0.098,
        "stalk_turn_gra": True,
        "stalk_wiper_trip": "MFA",
        "stalk_light_audi_b5": False,
        "stalk_len": 0.136,
        "key_style": "vw_flip",
    },
    "a3": {
        "title": "Audi A3 (8L) 1999 — 3-Spoke Audi Sport Leather + S-Badge",
        "brand": "audi",
        "rim_radius": 0.182,
        "rim_rx": 0.0175,
        "rim_ry": 0.0195,
        "dish": 0.026,
        "thumb_rests": 0.95,
        "rim_style": "perf_leather",
        "spokes": [
            (183.0, 0.048, 0.035, 0.023, "horiz_sport"),
            (-3.0,  0.048, 0.035, 0.023, "horiz_sport"),
            (270.0, 0.052, 0.038, 0.023, "bot_audi_sport"),
        ],
        "airbag_shape": "audi_a3_trapezoid",
        "airbag_w": 0.076,
        "airbag_h": 0.068,
        "airbag_depth": 0.027,
        "airbag_horns": False,
        "emblem_style": "audi_4rings_3d",
        "emblem_radius": 0.024,
        "mfl_pods": False,
        "s_badge": True,
        "audi_chrome_frame": False,
        "shroud_end_y": 0.265,
        "shroud_w": 0.102,
        "shroud_h": 0.095,
        "stalk_turn_gra": True,
        "stalk_wiper_trip": "FIS",
        "stalk_light_audi_b5": False,
        "stalk_len": 0.130,
        "key_style": "audi_flip",
    },
    "a4": {
        "title": "Audi A4 (B5) 1999 Facelift — 4-Spoke Chrome-Frame + 3-Stalk Column",
        "brand": "audi",
        "rim_radius": 0.184,
        "rim_rx": 0.0168,
        "rim_ry": 0.0186,
        "dish": 0.027,
        "thumb_rests": 0.50,
        "rim_style": "smooth_leather",
        "spokes": [
            (183.0, 0.042, 0.031, 0.022, "horiz"),
            (-3.0,  0.042, 0.031, 0.022, "horiz"),
            (242.0, 0.035, 0.027, 0.021, "lower"),
            (298.0, 0.035, 0.027, 0.021, "lower"),
        ],
        "airbag_shape": "audi_a4_b5_trap",
        "airbag_w": 0.079,
        "airbag_h": 0.067,
        "airbag_depth": 0.027,
        "airbag_horns": False,
        "emblem_style": "audi_4rings_3d",
        "emblem_radius": 0.024,
        "mfl_pods": False,
        "s_badge": False,
        "audi_chrome_frame": True,
        "shroud_end_y": 0.205,
        "shroud_w": 0.102,
        "shroud_h": 0.098,
        "stalk_turn_gra": True,
        "stalk_wiper_trip": "FIS",
        "stalk_light_audi_b5": True,
        "stalk_len": 0.132,
        "key_style": "audi_flip",
    },
}


# ---------------------------------------------------------------------------
# Управление материалами и текстурами (Blender 5.3 compatible Principled BSDF)
# ---------------------------------------------------------------------------
def _load_image(filename: str, non_color: bool = False):
    path = os.path.join(TEX_DIR, filename)
    if not os.path.exists(path):
        raise FileNotFoundError(f"Missing texture: {path}")
    img = bpy.data.images.load(path, check_existing=True)
    if non_color:
        img.colorspace_settings.name = "Non-Color"
    return img


def _set_bsdf(bsdf, name, value):
    if name in bsdf.inputs:
        bsdf.inputs[name].default_value = value


def build_materials(prefix: str = "SW") -> dict:
    """Создаёт набор PBR-материалов для рулей, кожи, дерева Vavona, хрома, пластика колонки и иконок."""
    mats = {}

    def new_mat(key):
        mname = f"{prefix}_{key}"
        if mname in bpy.data.materials:
            bpy.data.materials.remove(bpy.data.materials[mname])
        mat = bpy.data.materials.new(mname)
        if not mat.use_nodes:
            mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        mats[key] = mat
        return mat, nt, bsdf

    # 1. Гладкая кожа с внутренней строчкой
    _, nt, bsdf = new_mat("leather_smooth")
    t_col = nt.nodes.new("ShaderNodeTexImage")
    t_col.image = _load_image("leather_smooth_albedo.png")
    t_bmp = nt.nodes.new("ShaderNodeTexImage")
    t_bmp.image = _load_image("leather_smooth_bump.png", non_color=True)
    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = 0.25
    bmp.inputs["Distance"].default_value = 0.0012
    nt.links.new(t_col.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(t_bmp.outputs["Color"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    _set_bsdf(bsdf, "Roughness", 0.44)
    _set_bsdf(bsdf, "Specular IOR Level", 0.48)
    _set_bsdf(bsdf, "Coat Weight", 0.12)
    _set_bsdf(bsdf, "Coat Roughness", 0.35)

    # 2. Перфорированная спортивная кожа со строчкой
    _, nt, bsdf = new_mat("leather_perf")
    t_col = nt.nodes.new("ShaderNodeTexImage")
    t_col.image = _load_image("leather_perf_albedo.png")
    t_bmp = nt.nodes.new("ShaderNodeTexImage")
    t_bmp.image = _load_image("leather_perf_bump.png", non_color=True)
    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = 0.38
    bmp.inputs["Distance"].default_value = 0.0015
    nt.links.new(t_col.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(t_bmp.outputs["Color"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    _set_bsdf(bsdf, "Roughness", 0.42)
    _set_bsdf(bsdf, "Specular IOR Level", 0.50)
    _set_bsdf(bsdf, "Coat Weight", 0.12)
    _set_bsdf(bsdf, "Coat Roughness", 0.35)

    # 3. Коммерческий полиуретан (VW T4) — глубокий заводской графит
    _, nt, bsdf = new_mat("pu_commercial")
    _set_bsdf(bsdf, "Base Color", (0.014, 0.015, 0.017, 1.0))
    _set_bsdf(bsdf, "Roughness", 0.50)
    _set_bsdf(bsdf, "Specular IOR Level", 0.44)
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 420.0
    noise.inputs["Detail"].default_value = 6.0
    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = 0.22
    bmp.inputs["Distance"].default_value = 0.0008
    nt.links.new(noise.outputs["Fac"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])

    # 4. Дерево Vavona (лакированный шпон корня ореха)
    _, nt, bsdf = new_mat("wood_vavona")
    t_col = nt.nodes.new("ShaderNodeTexImage")
    t_col.image = _load_image("wood_vavona_albedo.png")
    nt.links.new(t_col.outputs["Color"], bsdf.inputs["Base Color"])
    _set_bsdf(bsdf, "Roughness", 0.11)
    _set_bsdf(bsdf, "Specular IOR Level", 0.60)
    _set_bsdf(bsdf, "Coat Weight", 1.0)
    _set_bsdf(bsdf, "Coat Roughness", 0.04)

    # 5. Подушка Airbag (насыщенный немецкий тёмный антрацит, гармонирует с кожей обода!)
    for key, fname in [("airbag_horns", "airbag_bump_horns.png"), ("airbag_clean", "airbag_bump_clean.png")]:
        _, nt, bsdf = new_mat(key)
        _set_bsdf(bsdf, "Base Color", (0.016, 0.017, 0.019, 1.0))
        _set_bsdf(bsdf, "Roughness", 0.46)
        _set_bsdf(bsdf, "Specular IOR Level", 0.46)
        t_bmp = nt.nodes.new("ShaderNodeTexImage")
        t_bmp.image = _load_image(fname, non_color=True)
        bmp = nt.nodes.new("ShaderNodeBump")
        bmp.inputs["Strength"].default_value = 0.48
        bmp.inputs["Distance"].default_value = 0.0016
        nt.links.new(t_bmp.outputs["Color"], bmp.inputs["Height"])
        nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])

    # 6. Матовый чёрный пластик спиц / кожуха колонки / пыльников (насыщенный антрацит)
    _, nt, bsdf = new_mat("spoke_vinyl")
    _set_bsdf(bsdf, "Base Color", (0.014, 0.015, 0.017, 1.0))
    _set_bsdf(bsdf, "Roughness", 0.44)
    _set_bsdf(bsdf, "Specular IOR Level", 0.46)
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 380.0
    noise.inputs["Detail"].default_value = 5.0
    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = 0.14
    bmp.inputs["Distance"].default_value = 0.0006
    nt.links.new(noise.outputs["Fac"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])

    _, nt, bsdf = new_mat("column_abs")
    _set_bsdf(bsdf, "Base Color", (0.013, 0.014, 0.016, 1.0))
    _set_bsdf(bsdf, "Roughness", 0.50)
    _set_bsdf(bsdf, "Specular IOR Level", 0.42)

    _, nt, bsdf = new_mat("seam_shadow")
    _set_bsdf(bsdf, "Base Color", (0.004, 0.004, 0.005, 1.0))
    _set_bsdf(bsdf, "Roughness", 0.85)

    _, nt, bsdf = new_mat("rubber_boot")
    _set_bsdf(bsdf, "Base Color", (0.009, 0.010, 0.012, 1.0))
    _set_bsdf(bsdf, "Roughness", 0.66)

    # 7. Хром и матовый металл (кольца Audi, кант VW, рамка Audi B5, личинка замка)
    _, nt, bsdf = new_mat("chrome")
    _set_bsdf(bsdf, "Base Color", (0.90, 0.92, 0.95, 1.0))
    _set_bsdf(bsdf, "Metallic", 0.98)
    _set_bsdf(bsdf, "Roughness", 0.10)

    _, nt, bsdf = new_mat("brushed_metal")
    _set_bsdf(bsdf, "Base Color", (0.66, 0.69, 0.73, 1.0))
    _set_bsdf(bsdf, "Metallic", 0.92)
    _set_bsdf(bsdf, "Roughness", 0.28)

    _, nt, bsdf = new_mat("dark_chrome")
    _set_bsdf(bsdf, "Base Color", (0.20, 0.22, 0.25, 1.0))
    _set_bsdf(bsdf, "Metallic", 0.85)
    _set_bsdf(bsdf, "Roughness", 0.22)

    # 8. Эмблемы VW (3 варианта: синий/хром, чёрный/хром, тёмное тиснение 1998)
    for key, albedo_fn, is_metal in [
        ("vw_blue_chrome", "vw_emblem_blue_chrome.png", True),
        ("vw_black_chrome", "vw_emblem_black_chrome.png", True),
        ("vw_embossed_dark", "vw_emblem_embossed_dark.png", False),
    ]:
        _, nt, bsdf = new_mat(key)
        t_col = nt.nodes.new("ShaderNodeTexImage")
        t_col.image = _load_image(albedo_fn)
        t_hgt = nt.nodes.new("ShaderNodeTexImage")
        t_hgt.image = _load_image("vw_emblem_height.png", non_color=True)
        bmp = nt.nodes.new("ShaderNodeBump")
        bmp.inputs["Strength"].default_value = 0.55 if is_metal else 0.75
        bmp.inputs["Distance"].default_value = 0.0020
        nt.links.new(t_col.outputs["Color"], bsdf.inputs["Base Color"])
        nt.links.new(t_hgt.outputs["Color"], bmp.inputs["Height"])
        nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
        if is_metal:
            t_met = nt.nodes.new("ShaderNodeTexImage")
            t_met.image = _load_image("vw_emblem_metal.png", non_color=True)
            nt.links.new(t_met.outputs["Color"], bsdf.inputs["Metallic"])
            _set_bsdf(bsdf, "Roughness", 0.14)
            _set_bsdf(bsdf, "Coat Weight", 0.45)
            _set_bsdf(bsdf, "Coat Roughness", 0.08)
        else:
            _set_bsdf(bsdf, "Metallic", 0.06)
            _set_bsdf(bsdf, "Roughness", 0.42)

    # 9. Бейдж Audi Sport S
    _, nt, bsdf = new_mat("audi_s_badge")
    t_col = nt.nodes.new("ShaderNodeTexImage")
    t_col.image = _load_image("audi_s_badge.png")
    nt.links.new(t_col.outputs["Color"], bsdf.inputs["Base Color"])
    _set_bsdf(bsdf, "Metallic", 0.35)
    _set_bsdf(bsdf, "Roughness", 0.22)
    _set_bsdf(bsdf, "Coat Weight", 0.65)
    _set_bsdf(bsdf, "Coat Roughness", 0.08)

    # 10. Кнопки мультируля MFL (Passat 3BG)
    for key, fn in [("mfl_left", "mfl_left_gra.png"), ("mfl_right", "mfl_right_audio.png")]:
        _, nt, bsdf = new_mat(key)
        t_col = nt.nodes.new("ShaderNodeTexImage")
        t_col.image = _load_image(fn)
        nt.links.new(t_col.outputs["Color"], bsdf.inputs["Base Color"])
        _set_bsdf(bsdf, "Roughness", 0.38)
        _set_bsdf(bsdf, "Specular IOR Level", 0.45)

    # 11. Шелкография на подрулевых переключателях
    for key, fn in [
        ("stalk_turn_gra", "stalk_turn_gra.png"),
        ("stalk_turn_basic", "stalk_turn_basic.png"),
        ("stalk_wiper_mfa", "stalk_wiper_mfa.png"),
        ("stalk_wiper_fis", "stalk_wiper_fis.png"),
        ("stalk_light_audi_b5", "stalk_light_audi_b5.png"),
    ]:
        _, nt, bsdf = new_mat(key)
        t_col = nt.nodes.new("ShaderNodeTexImage")
        t_col.image = _load_image(fn)
        nt.links.new(t_col.outputs["Color"], bsdf.inputs["Base Color"])
        _set_bsdf(bsdf, "Roughness", 0.46)
        _set_bsdf(bsdf, "Specular IOR Level", 0.42)

    return mats


# ---------------------------------------------------------------------------
# Вспомогательные функции создания мешей
# ---------------------------------------------------------------------------
def _finish_mesh(name, bm, mat_list, parent, col, smooth=True, location=(0, 0, 0), rotation=(0, 0, 0)):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for m in mat_list:
        mesh.materials.append(m)
    if smooth:
        for p in mesh.polygons:
            p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    obj.location = location
    obj.rotation_euler = rotation
    col.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def _make_empty(name, parent, col, location=(0, 0, 0), rotation=(0, 0, 0), size=0.04):
    obj = bpy.data.objects.new(name, None)
    obj.empty_display_type = "ARROWS"
    obj.empty_display_size = size
    obj.location = location
    obj.rotation_euler = rotation
    col.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def _angle_in_arcs(deg: float, arcs):
    d = deg % 360.0
    for a0, a1 in arcs:
        if a0 <= d <= a1:
            return True
    return False


# ---------------------------------------------------------------------------
# 1. Обод руля с анатомическими приливами для больших пальцев и UV-развёрткой
# ---------------------------------------------------------------------------
def build_rim(spec, mats, parent, col):
    R = spec["rim_radius"]
    rx_base = spec["rim_rx"]
    ry_base = spec["rim_ry"]
    thumb_k = spec["thumb_rests"]
    rim_style = spec["rim_style"]
    wood_arcs = spec.get("wood_arcs_deg", [])

    n_major = 36
    n_minor = 10

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    rings = []
    for i in range(n_major):
        theta = 2.0 * math.pi * i / n_major  # 0 = 3 часа (+X), pi/2 = 12 часов (+Z)
        deg = math.degrees(theta) % 360.0
        ct, st = math.cos(theta), math.sin(theta)
        # Анатомические приливы для больших пальцев на 10:00 (148°) и 2:00 (32°)
        d_right = min(abs(deg - 28.0), 360.0 - abs(deg - 28.0))
        d_left = min(abs(deg - 152.0), 360.0 - abs(deg - 152.0))
        bolster = thumb_k * (math.exp(-((d_right / 13.0) ** 2)) + math.exp(-((d_left / 13.0) ** 2)))

        # Слегка утолщаем боковые зоны хвата на спортивных рулях
        grip_side = 0.08 * thumb_k * (math.cos(theta) ** 4)
        rx = rx_base * (1.0 + grip_side)
        ry = ry_base * (1.0 + grip_side)

        # Центр сечения: в зоне прилива чуть смещается внутрь (к ступице) и к водителю (-Y)
        r_loc = R - 0.0028 * bolster
        y_off = -0.0018 * bolster
        cx = r_loc * ct
        cz = r_loc * st

        ring_verts = []
        for j in range(n_minor):
            phi = 2.0 * math.pi * j / n_minor  # 0 = внешний край обода, pi = внутренний (шов!)
            cp, sp = math.cos(phi), math.sin(phi)
            # Прилив дополнительно выступает внутрь и на водителя (phi около pi и 3pi/2)
            inner_bump = bolster * 0.0048 * max(0.0, -cp) * (0.65 + 0.35 * max(0.0, -sp))
            # Лёгкая эргономичная тыльная выемка под пальцы (sp > 0 -> +Y)
            dr = (rx + inner_bump) * cp
            dy = (ry + inner_bump * 0.45) * sp
            px = (r_loc + dr) * ct
            pz = (r_loc + dr) * st
            py = y_off + dy
            ring_verts.append(bm.verts.new((px, py, pz)))
        rings.append((deg, ring_verts))

    # Материалы обода
    if rim_style == "wood_leather":
        mat_list = [mats["leather_smooth"], mats["wood_vavona"]]
    elif rim_style == "perf_leather":
        mat_list = [mats["leather_perf"]]
    elif rim_style == "pu_commercial":
        mat_list = [mats["pu_commercial"]]
    else:
        mat_list = [mats["leather_smooth"]]

    for i in range(n_major):
        i_next = (i + 1) % n_major
        deg_mid = (rings[i][0] + 0.5 * (360.0 / n_major)) % 360.0
        is_wood = (rim_style == "wood_leather") and _angle_in_arcs(deg_mid, wood_arcs)
        mat_idx = 1 if is_wood else 0
        u0 = i / n_major
        u1 = (i + 1) / n_major

        for j in range(n_minor):
            j_next = (j + 1) % n_minor
            v0 = j / n_minor
            v1 = (j + 1) / n_minor
            f = bm.faces.new((
                rings[i][1][j],
                rings[i_next][1][j],
                rings[i_next][1][j_next],
                rings[i][1][j_next],
            ))
            f.material_index = mat_idx
            f.smooth = True
            uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
            for loop, uv in zip(f.loops, uvs):
                loop[uv_layer].uv = uv

    rim_obj = _finish_mesh("SteeringWheel_Rim", bm, mat_list, parent, col, smooth=True)
    objs = [rim_obj]

    # Декоративные тонкие кольца-разделители на стыках дерева Vavona и кожи (Passat 3BG Highline)
    if rim_style == "wood_leather":
        bm_r = bmesh.new()
        for a0, a1 in wood_arcs:
            for ang in (a0, a1):
                th = math.radians(ang)
                ct, st = math.cos(th), math.sin(th)
                center = Vector((R * ct, 0.0, R * st))
                radial = Vector((ct, 0.0, st))
                tang = Vector((-st, 0.0, ct))
                normal_y = Vector((0.0, 1.0, 0.0))
                ring_a, ring_b = [], []
                seg = 12
                hw = 0.0022
                for k in range(seg):
                    ph = 2.0 * math.pi * k / seg
                    off = radial * (rx_base * 1.045 * math.cos(ph)) + normal_y * (ry_base * 1.045 * math.sin(ph))
                    ring_a.append(bm_r.verts.new(center - tang * hw + off))
                    ring_b.append(bm_r.verts.new(center + tang * hw + off))
                for k in range(seg):
                    kn = (k + 1) % seg
                    f = bm_r.faces.new((ring_a[k], ring_b[k], ring_b[kn], ring_a[kn]))
                    f.smooth = True
        objs.append(_finish_mesh("SteeringWheel_WoodTrimRings", bm_r, [mats["dark_chrome"]], parent, col, smooth=True))

    return objs


# ---------------------------------------------------------------------------
# 2. Скульптурные лофт-спицы + задний кожух ступицы руля
# ---------------------------------------------------------------------------
def build_spokes_and_rear_hub(spec, mats, parent, col):
    R = spec["rim_radius"]
    dish = spec["dish"]
    bm = bmesh.new()

    # 8-точечный скруглённо-трапециевидный профиль спицы (лицевая сторона чуть шире и с мягкой фаской)
    # (u = ширина [-1..1], v = толщина [-1..1], где -1 = к водителю, +1 = к колонке)
    profile = [
        (-0.85, -0.95),
        ( 0.85, -0.95),
        ( 1.00, -0.45),
        ( 0.92,  0.55),
        ( 0.65,  1.00),
        (-0.65,  1.00),
        (-0.92,  0.55),
        (-1.00, -0.45),
    ]

    for ang_deg, w_hub, w_rim, thick, stype in spec["spokes"]:
        th = math.radians(ang_deg)
        dir_r = Vector((math.cos(th), 0.0, math.sin(th)))
        dir_t = Vector((-math.sin(th), 0.0, math.cos(th)))
        dir_y = Vector((0.0, 1.0, 0.0))

        # 5 сечений от ступицы (r=0.042) к ободу (r=R - 0.002)
        t_steps = [0.0, 0.28, 0.62, 0.88, 1.0]
        r_start = 0.040
        r_end = R - 0.003

        sec_rings = []
        for t in t_steps:
            rr = r_start + (r_end - r_start) * t
            # Вылет (dish): от углублённой ступицы плавно к плоскости обода (y=0)
            yc = dish * (1.0 - t) ** 1.35 + 0.002
            # Ширина спицы: чуть сужается в талии (t=0.6) и мягко расширяется (седло) у самого обода!
            waist = 1.0 - 0.14 * math.sin(math.pi * t)
            flare = 1.0 + (0.28 if t > 0.9 else 0.0)
            w = (w_hub * (1.0 - t) + w_rim * t) * waist * flare
            h = thick * (1.05 - 0.25 * t)

            # На спицах Passat 3BG MFL чуть шире плоская площадка под кнопочные блоки
            if stype == "horiz_mfl" and 0.2 < t < 0.78:
                w *= 1.15
                yc -= 0.003

            ring = []
            for pu, pv in profile:
                pos = dir_r * rr + dir_t * (pu * w * 0.5) + dir_y * (yc + pv * h * 0.5)
                ring.append(bm.verts.new(pos))
            sec_rings.append(ring)

        n_p = len(profile)
        for s in range(len(sec_rings) - 1):
            for k in range(n_p):
                kn = (k + 1) % n_p
                f = bm.faces.new((sec_rings[s][k], sec_rings[s + 1][k], sec_rings[s + 1][kn], sec_rings[s][kn]))
                f.smooth = True
        bm.faces.new(list(reversed(sec_rings[0])))
        bm.faces.new(sec_rings[-1])

    spokes_obj = _finish_mesh("SteeringWheel_Spokes", bm, [mats["spoke_vinyl"]], parent, col, smooth=True)

    # Задний кожух ступицы (SteeringWheel_RearHub) — закрывает тыл руля до контактного кольца (y = +0.044)
    bm_h = bmesh.new()
    segs = 20
    hub_sections = [
        (0.068, dish * 0.72),
        (0.060, dish + 0.005),
        (0.048, 0.043),
        (0.044, 0.044),
    ]
    h_rings = []
    for rad, yy in hub_sections:
        ring = []
        for k in range(segs):
            a = 2.0 * math.pi * k / segs
            # Слегка приплюснутый снизу, чтобы аккуратно прятаться за подушкой
            ring.append(bm_h.verts.new((rad * math.cos(a), yy, rad * 0.94 * math.sin(a))))
        h_rings.append(ring)
    for s in range(len(h_rings) - 1):
        for k in range(segs):
            kn = (k + 1) % segs
            f = bm_h.faces.new((h_rings[s][k], h_rings[s + 1][k], h_rings[s + 1][kn], h_rings[s][kn]))
            f.smooth = True
    bm_h.faces.new(list(reversed(h_rings[0])))
    bm_h.faces.new(h_rings[-1])
    hub_obj = _finish_mesh("SteeringWheel_RearHub", bm_h, [mats["column_abs"]], parent, col, smooth=True)

    return [spokes_obj, hub_obj]


# ---------------------------------------------------------------------------
# 3. Заводские контуры подушки Airbag (уникальный силуэт для каждой модели!)
# ---------------------------------------------------------------------------
def _airbag_contour_pt(shape: str, theta: float, aw: float, ah: float):
    """Возвращает 2D точку (x, z) на контуре подушки безопасности для угла theta (0=+X, pi/2=+Z)."""
    ct, st = math.cos(theta), math.sin(theta)

    if shape == "vw_lupo_round":
        # Культовая круглая выпуклая подушка VW Lupo 6X
        return aw * ct, ah * st - 0.004

    if shape == "vw_golf4_tri":
        # Спортивный скруглённый треугольник/щит Golf IV 3-спицевого руля
        # Шире в районе 9–3 часов, мягко сужается вниз к 6 часам
        p = 2.5
        sx = math.copysign(abs(ct) ** (2.0 / p), ct)
        sz = math.copysign(abs(st) ** (2.0 / p), st)
        taper = 1.0 + 0.16 * sz - 0.22 * max(0.0, -sz) ** 1.4
        return aw * sx * taper, ah * sz - 0.006

    if shape == "audi_a3_trapezoid":
        # Чёткий трапециевидный щит Audi A3 8L Sport: широкие плечи, узкий сужающийся низ к S-бейджу
        p = 3.2
        sx = math.copysign(abs(ct) ** (2.0 / p), ct)
        sz = math.copysign(abs(st) ** (2.0 / p), st)
        taper = 1.05 + 0.12 * sz - 0.34 * max(0.0, -sz) ** 1.25
        return aw * sx * taper, ah * sz - 0.002

    if shape == "audi_a4_b5_trap":
        # Характерная трапеция Audi A4 B5 Facelift (1999): чуть шире внизу по 4-спицевому контуру, чёткие плечи
        p = 3.8
        sx = math.copysign(abs(ct) ** (2.0 / p), ct)
        sz = math.copysign(abs(st) ** (2.0 / p), st)
        taper = 1.0 - 0.14 * max(0.0, sz) + 0.08 * max(0.0, -sz)
        return aw * sx * taper, ah * sz - 0.005

    if shape == "vw_3bg_shield":
        # Элегантный трапециевидный щит VW Passat 3BG MFL (аккуратный вырез под левый/правый блоки MFL)
        p = 3.0
        sx = math.copysign(abs(ct) ** (2.0 / p), ct)
        sz = math.copysign(abs(st) ** (2.0 / p), st)
        taper = 1.0 + 0.06 * sz - 0.14 * max(0.0, -sz)
        return aw * sx * taper, ah * sz - 0.006

    if shape == "vw_3b_wide_trap":
        # Широкая дорестайлинговая трапеция VW Passat 3B 1998 с выраженными боковыми крыльями клаксона
        p = 3.6
        sx = math.copysign(abs(ct) ** (2.0 / p), ct)
        sz = math.copysign(abs(st) ** (2.0 / p), st)
        taper = 1.0 + 0.10 * max(0.0, -sz) - 0.10 * max(0.0, sz)
        return aw * sx * taper, ah * sz - 0.006

    if shape == "vw_t4_heavy":
        # Массивная коммерческая подушка VW T4 GP 1998 (широкий скруглённый пятиугольник с крыльями)
        p = 4.0
        sx = math.copysign(abs(ct) ** (2.0 / p), ct)
        sz = math.copysign(abs(st) ** (2.0 / p), st)
        taper = 1.02 - 0.12 * max(0.0, sz) + 0.06 * (1.0 - abs(sz))
        return aw * sx * taper, ah * sz - 0.008

    if shape == "vw_sharan_pillow":
        # Мягко-выпуклая «подушка» MPV VW Sharan 7M 2000
        p = 3.0
        sx = math.copysign(abs(ct) ** (2.0 / p), ct)
        sz = math.copysign(abs(st) ** (2.0 / p), st)
        taper = 1.0 - 0.08 * max(0.0, sz)
        return aw * sx * taper, ah * sz - 0.005

    # Bora / Polo 6N2: мягкий сквиркл (округлый квадрат/трапеция)
    p = 3.2
    sx = math.copysign(abs(ct) ** (2.0 / p), ct)
    sz = math.copysign(abs(st) ** (2.0 / p), st)
    taper = 1.0 - 0.07 * max(0.0, sz) - 0.06 * max(0.0, -sz)
    return aw * sx * taper, ah * sz - 0.006


def build_airbag_pad(spec, mats, parent, col):
    """Строит скульптурную подушку Airbag с тёмным теневым зазором разъёма и выпуклым куполом."""
    shape = spec["airbag_shape"]
    aw = spec["airbag_w"]
    ah = spec["airbag_h"]
    depth = spec["airbag_depth"]
    dish = spec["dish"]

    n_seg = 28
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    # Кольца от задней чаши (внутри ступицы) -> внешний кант -> теневой шов -> плечо -> купол -> центр
    # (масштаб_контура, y_смещение, индекс_материала: 0=airbag, 1=seam_shadow)
    y_back = dish + 0.004
    y_front = -depth
    rings_def = [
        (1.06, y_back,           0),   # 0: тыльная окантовка кожуха
        (1.04, y_front + 0.022,  0),   # 1: внешний край корпуса вокруг подушки
        (1.00, y_front + 0.017,  1),   # 2: вход в теневой зазор (щель клаксона)
        (0.95, y_front + 0.021,  1),   # 3: дно теневого зазора
        (0.95, y_front + 0.011,  0),   # 4: край плавающей крышки Airbag
        (0.88, y_front + 0.0035, 0),   # 5: выраженное плечо подушки (ловит блик!)
        (0.55, y_front - 0.0018, 0),   # 6: плавный купол
    ]

    ring_verts = []
    for scale, yy, _ in rings_def:
        rv = []
        for i in range(n_seg):
            th = 2.0 * math.pi * i / n_seg
            px, pz = _airbag_contour_pt(shape, th, aw * scale, ah * scale)
            rv.append(bm.verts.new((px, yy, pz)))
        ring_verts.append(rv)

    # Центральная вершина купола
    cx0, cz0 = _airbag_contour_pt(shape, 0.0, 0.0, 0.0)
    center_v = bm.verts.new((0.0, y_front - 0.0035, cz0))

    mat_airbag = mats["airbag_horns"] if spec["airbag_horns"] else mats["airbag_clean"]
    mat_list = [mat_airbag, mats["seam_shadow"]]

    def uv_proj(co):
        u = 0.5 + co.x / (aw * 2.15)
        v = 0.5 + (co.z - cz0) / (ah * 2.15)
        return (max(0.01, min(0.99, u)), max(0.01, min(0.99, v)))

    for r_idx in range(len(ring_verts) - 1):
        mat_idx = 1 if r_idx in (1, 2, 3) else 0
        for i in range(n_seg):
            inext = (i + 1) % n_seg
            f = bm.faces.new((
                ring_verts[r_idx][i],
                ring_verts[r_idx][inext],
                ring_verts[r_idx + 1][inext],
                ring_verts[r_idx + 1][i],
            ))
            f.material_index = mat_idx
            f.smooth = (mat_idx == 0)
            for loop in f.loops:
                loop[uv_layer].uv = uv_proj(loop.vert.co)

    # Веер треугольников до центра купола
    top_ring = ring_verts[-1]
    for i in range(n_seg):
        inext = (i + 1) % n_seg
        f = bm.faces.new((top_ring[i], top_ring[inext], center_v))
        f.material_index = 0
        f.smooth = True
        for loop in f.loops:
            loop[uv_layer].uv = uv_proj(loop.vert.co)

    obj = _finish_mesh("SteeringWheel_AirbagPad", bm, mat_list, parent, col, smooth=False)
    # Возвращаем координаты центра лицевой поверхности для точной посадки эмблемы!
    return obj, Vector((0.0, y_front - 0.0035, cz0))


# ---------------------------------------------------------------------------
# 4. Фирменные эмблемы: VW (хром-кольцо + PBR-медальон) и Audi (3D 4 кольца + хром-рамка + S-бейдж)
# ---------------------------------------------------------------------------
def build_vw_emblem(spec, center_face: Vector, mats, parent, col):
    r_emb = spec["emblem_radius"]
    style = spec["emblem_style"]
    is_embossed = (style == "vw_embossed_dark")

    objs = []
    # 1. Объёмное 3D хромированное (или рельефное матовое) внешнее кольцо-оправа
    bm_ring = bmesh.new()
    segs = 24
    r_out = r_emb * 1.07
    r_in = r_emb * 0.93
    y0 = center_face.y + 0.0018
    y1 = center_face.y - (0.0018 if is_embossed else 0.0028)

    ring_pts = [
        (r_out, y0),
        (r_out, y1 + 0.0008),
        ((r_out + r_in) * 0.5, y1),
        (r_in, y1 + 0.0008),
        (r_in, y0),
    ]
    rings = []
    for rad, yy in ring_pts:
        rv = []
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            rv.append(bm_ring.verts.new((rad * math.cos(a), yy, center_face.z + rad * math.sin(a))))
        rings.append(rv)
    for s in range(len(rings) - 1):
        for i in range(segs):
            inext = (i + 1) % segs
            f = bm_ring.faces.new((rings[s][i], rings[s][inext], rings[s + 1][inext], rings[s + 1][i]))
            f.smooth = True
    ring_mat = mats["spoke_vinyl"] if is_embossed else mats["chrome"]
    objs.append(_finish_mesh("SteeringWheel_VW_BezelRing", bm_ring, [ring_mat], parent, col, smooth=True))

    # 2. Слегка выпуклый центральный медальон с чёткой UV-проекцией PBR-эмблемы VW
    bm_disc = bmesh.new()
    uv_layer = bm_disc.loops.layers.uv.new("UVMap")
    r_disc = r_emb * 0.96
    y_edge = y1 + 0.0009
    y_apex = y1 - 0.0008

    outer_v = [bm_disc.verts.new((r_disc * math.cos(2.0 * math.pi * i / segs), y_edge,
                                  center_face.z + r_disc * math.sin(2.0 * math.pi * i / segs))) for i in range(segs)]
    mid_v = [bm_disc.verts.new((r_disc * 0.52 * math.cos(2.0 * math.pi * i / segs), (y_edge + y_apex) * 0.5,
                                center_face.z + r_disc * 0.52 * math.sin(2.0 * math.pi * i / segs))) for i in range(segs)]
    c_v = bm_disc.verts.new((0.0, y_apex, center_face.z))

    def disc_uv(co):
        # В текстуре vw_emblem_* R = 0.46 * S -> сопоставляем r_disc ровно с 0.465
        u = 0.5 + (co.x / r_disc) * 0.468
        v = 0.5 + ((co.z - center_face.z) / r_disc) * 0.468
        return (u, v)

    for i in range(segs):
        inext = (i + 1) % segs
        f1 = bm_disc.faces.new((outer_v[i], outer_v[inext], mid_v[inext], mid_v[i]))
        f1.smooth = True
        for l in f1.loops:
            l[uv_layer].uv = disc_uv(l.vert.co)
        f2 = bm_disc.faces.new((mid_v[i], mid_v[inext], c_v))
        f2.smooth = True
        for l in f2.loops:
            l[uv_layer].uv = disc_uv(l.vert.co)

    objs.append(_finish_mesh("SteeringWheel_VW_Emblem", bm_disc, [mats[style]], parent, col, smooth=True))
    return objs


def build_audi_emblem_and_trim(spec, center_face: Vector, mats, parent, col):
    """Строит настоящие 3D переплетающиеся 4 хромированных кольца Audi + хром-рамку B5 / S-бейдж A3."""
    objs = []
    cz = center_face.z + (0.002 if spec["audi_chrome_frame"] else 0.004)
    y_base = center_face.y - 0.0012

    # Подложка под кольца (тёмная утопленная полоса)
    bm_pad = bmesh.new()
    bw, bh, bd = 0.036, 0.0115, 0.0018
    bmesh.ops.create_cube(bm_pad, size=1.0)
    bmesh.ops.scale(bm_pad, vec=(bw * 2.0, bd, bh * 2.0), verts=bm_pad.verts)
    bmesh.ops.translate(bm_pad, vec=(0.0, y_base + 0.0014, cz), verts=bm_pad.verts)
    objs.append(_finish_mesh("SteeringWheel_Audi_BadgeBacking", bm_pad, [mats["seam_shadow"]], parent, col, smooth=False))

    # Настоящие 4 переплетённых 3D хромовых кольца Audi (14×5 сегментов = 560 tris суммарно, идеально гладкие!)
    bm_rings = bmesh.new()
    r_maj = 0.0094
    r_min = 0.00155
    spacing = r_maj * 1.38  # каноническое перекрытие колец Audi
    n_maj = 14
    n_min = 5

    for idx in range(4):
        x_c = (idx - 1.5) * spacing
        # Микросмещение по Y (0.2 мм) для исключения z-fighting в точках переплетения
        y_ring = y_base - 0.0012 - (idx % 2) * 0.00025
        ring_v = []
        for i in range(n_maj):
            th = 2.0 * math.pi * i / n_maj
            ct, st = math.cos(th), math.sin(th)
            sec = []
            for j in range(n_min):
                ph = 2.0 * math.pi * j / n_min
                cp, sp = math.cos(ph), math.sin(ph)
                rr = r_maj + r_min * cp
                px = x_c + rr * ct
                pz = cz + rr * st
                py = y_ring + r_min * 0.85 * sp
                sec.append(bm_rings.verts.new((px, py, pz)))
            ring_v.append(sec)
        for i in range(n_maj):
            inext = (i + 1) % n_maj
            for j in range(n_min):
                jnext = (j + 1) % n_min
                f = bm_rings.faces.new((ring_v[i][j], ring_v[inext][j], ring_v[inext][jnext], ring_v[i][jnext]))
                f.smooth = True

    objs.append(_finish_mesh("SteeringWheel_Audi_FourRings", bm_rings, [mats["chrome"]], parent, col, smooth=True))

    # Фирменная тонкая 3D хромированная трапециевидная рамка Audi A4 B5 Facelift (4B0 419 091)
    if spec["audi_chrome_frame"]:
        bm_fr = bmesh.new()
        aw = spec["airbag_w"] * 0.72
        ah = spec["airbag_h"] * 0.66
        n_f = 24
        r_wire = 0.0017
        n_w = 4
        fr_rings = []
        for i in range(n_f):
            th = 2.0 * math.pi * i / n_f
            px, pz = _airbag_contour_pt("audi_a4_b5_trap", th, aw, ah)
            # Небольшой подъём по центру трапеции, чтобы повторять купол подушки
            dist_n = min(1.0, math.hypot(px / (spec["airbag_w"] + 1e-6), (pz - center_face.z) / (spec["airbag_h"] + 1e-6)))
            py = center_face.y + 0.0032 * (dist_n ** 1.7) - 0.0005
            # Касательная и внешняя нормаль
            th_n = 2.0 * math.pi * ((i + 1) % n_f) / n_f
            nx, nz = _airbag_contour_pt("audi_a4_b5_trap", th_n, aw, ah)
            tang = Vector((nx - px, 0.0, nz - pz)).normalized()
            out_n = Vector((tang.z, 0.0, -tang.x)).normalized()
            y_ax = Vector((0.0, 1.0, 0.0))
            sec = []
            for j in range(n_w):
                ph = 2.0 * math.pi * j / n_w
                pos = Vector((px, py, pz)) + out_n * (r_wire * math.cos(ph)) + y_ax * (r_wire * 0.9 * math.sin(ph))
                sec.append(bm_fr.verts.new(pos))
            fr_rings.append(sec)
        for i in range(n_f):
            inext = (i + 1) % n_f
            for j in range(n_w):
                jnext = (j + 1) % n_w
                f = bm_fr.faces.new((fr_rings[i][j], fr_rings[inext][j], fr_rings[inext][jnext], fr_rings[i][jnext]))
                f.smooth = True
        objs.append(_finish_mesh("SteeringWheel_Audi_ChromeTrapezoidFrame", bm_fr, [mats["chrome"]], parent, col, smooth=True))

    # Фирменный прямоугольный красный/алюминиевый шильдик Audi Sport на нижней 6-часовой спице Audi A3 8L
    if spec["s_badge"]:
        bm_s = bmesh.new()
        uv_l = bm_s.loops.layers.uv.new("UVMap")
        sw, sh, sd = 0.0145, 0.0072, 0.0040
        z_pos = -0.104
        # Вычисляем точный Y передней грани нижней спицы в точке z=-0.104
        t_sp = (abs(z_pos) - 0.040) / (spec["rim_radius"] - 0.043)
        yc_sp = spec["dish"] * (1.0 - t_sp) ** 1.35 + 0.002
        y_face = yc_sp - 0.0115

        # Простой прямоугольный шильдик с отдельной текстурированной лицевой гранью
        v_fl = bm_s.verts.new((-sw, y_face - sd * 0.5, z_pos - sh))
        v_fr = bm_s.verts.new(( sw, y_face - sd * 0.5, z_pos - sh))
        v_tr = bm_s.verts.new(( sw, y_face - sd * 0.5, z_pos + sh))
        v_tl = bm_s.verts.new((-sw, y_face - sd * 0.5, z_pos + sh))

        v_bl = bm_s.verts.new((-sw, y_face + sd * 0.5, z_pos - sh))
        v_br = bm_s.verts.new(( sw, y_face + sd * 0.5, z_pos - sh))
        v_btr = bm_s.verts.new(( sw, y_face + sd * 0.5, z_pos + sh))
        v_btl = bm_s.verts.new((-sw, y_face + sd * 0.5, z_pos + sh))

        f_front = bm_s.faces.new((v_fl, v_fr, v_tr, v_tl))
        f_front.material_index = 0
        for loop, uv in zip(f_front.loops, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]):
            loop[uv_l].uv = uv

        side_faces = [
            (v_bl, v_fl, v_tl, v_btl),
            (v_fr, v_br, v_btr, v_tr),
            (v_tl, v_tr, v_btr, v_btl),
            (v_bl, v_br, v_fr, v_fl),
            (v_br, v_bl, v_btl, v_btr),
        ]
        for sf in side_faces:
            f = bm_s.faces.new(sf)
            f.material_index = 1
        objs.append(_finish_mesh("SteeringWheel_Audi_SportBadge", bm_s, [mats["audi_s_badge"], mats["brushed_metal"]],
                                 parent, col, smooth=False))

    return objs


# ---------------------------------------------------------------------------
# 5. Блоки кнопок мультируля MFL (VW Passat B5.5 3BG Highline)
# ---------------------------------------------------------------------------
def build_mfl_pods(spec, mats, parent, col):
    """Левый (GRA) и правый (Audio) кнопочные блоки MFL, врезанные в горизонтальные спицы."""
    objs = []
    for side, name_tag, mat_key in [(-1, "Left_GRA", "mfl_left"), (1, "Right_Audio", "mfl_right")]:
        bm = bmesh.new()
        uv_l = bm.loops.layers.uv.new("UVMap")

        # Позиция центра блока на горизонтальной спице (между подушкой и ободом)
        cx = side * 0.110
        cz = -0.008
        # Точный расчёт передней грани спицы в этой точке
        t_sp = (abs(cx) - 0.040) / (spec["rim_radius"] - 0.043)
        yc = spec["dish"] * (1.0 - t_sp) ** 1.35 - 0.001
        y_face = yc - 0.0118

        pw, ph, pd = 0.0265, 0.0155, 0.0062
        # Лёгкий разворот вслед за спицей
        tilt_z = side * math.radians(-4.0)
        rot_m = Matrix.Rotation(tilt_z, 3, "Y")

        def mk_pt(lx, ly, lz):
            return Vector((cx, y_face, cz)) + rot_m @ Vector((lx, ly, lz))

        # Корпус-рамка блока
        v0 = bm.verts.new(mk_pt(-pw, -pd * 0.5, -ph))
        v1 = bm.verts.new(mk_pt( pw, -pd * 0.5, -ph))
        v2 = bm.verts.new(mk_pt( pw, -pd * 0.5,  ph))
        v3 = bm.verts.new(mk_pt(-pw, -pd * 0.5,  ph))

        b0 = bm.verts.new(mk_pt(-pw * 1.06, pd * 0.6, -ph * 1.08))
        b1 = bm.verts.new(mk_pt( pw * 1.06, pd * 0.6, -ph * 1.08))
        b2 = bm.verts.new(mk_pt( pw * 1.06, pd * 0.6,  ph * 1.08))
        b3 = bm.verts.new(mk_pt(-pw * 1.06, pd * 0.6,  ph * 1.08))

        f_front = bm.faces.new((v0, v1, v2, v3))
        f_front.material_index = 0
        for loop, uv in zip(f_front.loops, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]):
            loop[uv_l].uv = uv

        for verts in [(b0, v0, v3, b3), (v1, b1, b2, v2), (v3, v2, b2, b3), (b0, b1, v1, v0), (b1, b0, b3, b2)]:
            f = bm.faces.new(verts)
            f.material_index = 1

        # 4 слегка выступающих 3D-клавиши поверх лицевой рамки (придают живой рельеф в косом свете!)
        # UV каждой клавиши точно вырезан из соответствующего квадранта текстуры MFL!
        quads = [
            ((-0.94, -0.05), (0.05, 0.94), (0.03, 0.48), (0.52, 0.97)),  # верх-лево
            (( 0.05,  0.94), (0.05, 0.94), (0.52, 0.97), (0.52, 0.97)),  # верх-право
            ((-0.94, -0.05), (-0.94, -0.05), (0.03, 0.48), (0.03, 0.48)), # низ-лево
            (( 0.05,  0.94), (-0.94, -0.05), (0.52, 0.97), (0.03, 0.48)), # низ-право
        ]
        kd = 0.0022
        for (x0, x1), (z0, z1), (u0, u1), (v_0, v_1) in quads:
            qf0 = bm.verts.new(mk_pt(x0 * pw, -pd * 0.5 - kd, z0 * ph))
            qf1 = bm.verts.new(mk_pt(x1 * pw, -pd * 0.5 - kd, z0 * ph))
            qf2 = bm.verts.new(mk_pt(x1 * pw, -pd * 0.5 - kd, z1 * ph))
            qf3 = bm.verts.new(mk_pt(x0 * pw, -pd * 0.5 - kd, z1 * ph))

            qb0 = bm.verts.new(mk_pt(x0 * pw * 1.02, -pd * 0.5 + 0.0005, z0 * ph * 1.02))
            qb1 = bm.verts.new(mk_pt(x1 * pw * 1.02, -pd * 0.5 + 0.0005, z0 * ph * 1.02))
            qb2 = bm.verts.new(mk_pt(x1 * pw * 1.02, -pd * 0.5 + 0.0005, z1 * ph * 1.02))
            qb3 = bm.verts.new(mk_pt(x0 * pw * 1.02, -pd * 0.5 + 0.0005, z1 * ph * 1.02))

            fk = bm.faces.new((qf0, qf1, qf2, qf3))
            fk.material_index = 0
            for loop, uv in zip(fk.loops, [(u0, v_0), (u1, v_0), (u1, v_1), (u0, v_1)]):
                loop[uv_l].uv = uv
            for sv in [(qb0, qf0, qf3, qb3), (qf1, qb1, qb2, qf2), (qf3, qf2, qb2, qb3), (qb0, qb1, qf1, qf0)]:
                fs = bm.faces.new(sv)
                fs.material_index = 1

        objs.append(_finish_mesh(f"SteeringWheel_MFL_{name_tag}", bm, [mats[mat_key], mats["seam_shadow"]],
                                 parent, col, smooth=False))
    return objs


# ---------------------------------------------------------------------------
# 6. Двухсекционный кожух рулевой колонки + контактное кольцо + рычаг регулировки
# ---------------------------------------------------------------------------
def build_column_shroud(spec, mats, parent, col):
    objs = []
    sw = spec["shroud_w"] * 0.5
    sh = spec["shroud_h"] * 0.5
    y_start = 0.047
    y_end = spec["shroud_end_y"]

    # Скульптурный контур кожуха колонки (верхняя дуга + скруглённые бока + скошенное дно)
    # 12-точечный профиль в плоскости XZ
    base_prof = [
        (-0.88,  0.42), (-0.52,  0.94), ( 0.00,  1.04), ( 0.52,  0.94), ( 0.88,  0.42),
        ( 1.00, -0.08), ( 0.96, -0.58), ( 0.60, -0.96), ( 0.00, -1.00), (-0.60, -0.96),
        (-0.96, -0.58), (-1.00, -0.08),
    ]
    n_p = len(base_prof)

    # 4 продольных сечения от руля в глубину торпедо (с лёгким расширением к щитку приборов)
    y_sections = [
        (y_start,         0.88, 0.88, 0.000),  # передний кант у руля
        (y_start + 0.010, 0.98, 0.98, 0.000),  # плечо у подрулевых
        (y_start + 0.065, 1.02, 1.00, -0.002), # зона замка зажигания
        (y_end,           1.08, 1.05, -0.006), # стык с торпедо
    ]

    bm = bmesh.new()
    rings = []
    for yy, sx, sz, z_off in y_sections:
        rv = []
        for px, pz in base_prof:
            rv.append(bm.verts.new((px * sw * sx, yy, pz * sh * sz + z_off)))
        rings.append(rv)

    for s in range(len(rings) - 1):
        for k in range(n_p):
            kn = (k + 1) % n_p
            f = bm.faces.new((rings[s][k], rings[s + 1][k], rings[s + 1][kn], rings[s][kn]))
            f.material_index = 0
            f.smooth = True
    bm.faces.new(list(reversed(rings[0]))).material_index = 0
    bm.faces.new(rings[-1]).material_index = 0

    # Декоративная горизонтальная теневая линия разъёма верхнего и нижнего кожухов (по левой и правой боковине)
    for side in (-1, 1):
        z_seam = -0.005
        v0 = bm.verts.new((side * sw * 1.015, y_start + 0.012, z_seam - 0.0014))
        v1 = bm.verts.new((side * sw * 1.015, y_start + 0.012, z_seam + 0.0014))
        v2 = bm.verts.new((side * sw * 1.085, y_end - 0.005,   z_seam + 0.0014 - 0.005))
        v3 = bm.verts.new((side * sw * 1.085, y_end - 0.005,   z_seam - 0.0014 - 0.005))
        f_s = bm.faces.new((v0, v1, v2, v3) if side > 0 else (v3, v2, v1, v0))
        f_s.material_index = 1

    objs.append(_finish_mesh("SteeringColumn_Shroud", bm, [mats["column_abs"], mats["seam_shadow"]],
                             parent, col, smooth=True))

    # Переднее контактное кольцо (Slip-Ring Collar) между рулём и кожухом
    bm_c = bmesh.new()
    segs = 18
    r_c = min(sw, sh) * 0.86
    ring_a, ring_b = [], []
    for k in range(segs):
        a = 2.0 * math.pi * k / segs
        ring_a.append(bm_c.verts.new((r_c * math.cos(a), y_start - 0.003, r_c * math.sin(a))))
        ring_b.append(bm_c.verts.new((r_c * 1.04 * math.cos(a), y_start + 0.008, r_c * 1.04 * math.sin(a))))
    for k in range(segs):
        kn = (k + 1) % segs
        f = bm_c.faces.new((ring_a[k], ring_b[k], ring_b[kn], ring_a[kn]))
        f.smooth = True
    bm_c.faces.new(list(reversed(ring_a)))
    objs.append(_finish_mesh("SteeringColumn_SlipRing", bm_c, [mats["seam_shadow"]], parent, col, smooth=True))

    # Рычажок регулировки колонки по вылету/наклону снизу кожуха
    bm_t = bmesh.new()
    bmesh.ops.create_cube(bm_t, size=1.0)
    bmesh.ops.scale(bm_t, vec=(0.036, 0.042, 0.009), verts=bm_t.verts)
    bmesh.ops.translate(bm_t, vec=(-0.018, y_start + 0.048, -sh - 0.004), verts=bm_t.verts)
    objs.append(_finish_mesh("SteeringColumn_TiltLever", bm_t, [mats["rubber_boot"]], parent, col, smooth=False))

    return objs


# ---------------------------------------------------------------------------
# 7. Замок зажигания с хромированной личинкой и выкидным ключом VW/Audi
# ---------------------------------------------------------------------------
def build_ignition_lock_and_key(spec, mats, parent, col):
    sw = spec["shroud_w"] * 0.5
    # Правая сторона колонки, чуть ниже правого подрулевого — чётко видна хромированная личинка и ключ в окне на 4 часа!
    loc = Vector((sw * 0.96, 0.078, -0.032))
    # Ось цилиндра замка направлена вправо (+X), чуть назад (-Y) и чуть вниз (-Z)
    rot = Euler((0.0, math.radians(16.0), math.radians(-28.0)), "XYZ")

    piv = _make_empty("SteeringColumn_Ignition_Pivot", parent, col, location=loc, rotation=rot, size=0.02)
    objs = [piv]

    # 1. Корпус-выступ замка на кожухе + хромированное кольцо + личинка (локальная ось +X = наружу)
    bm = bmesh.new()
    segs = 14
    barrel_secs = [
        (-0.012, 0.0180, 0),  # основание внутри кожуха
        ( 0.010, 0.0170, 0),  # пластиковый воротник замка
        ( 0.012, 0.0160, 1),  # хромированная окантовка
        ( 0.019, 0.0152, 1),  # выступающий хромированный рант
        ( 0.019, 0.0112, 2),  # внутренняя стальная личинка
    ]
    rings = []
    for xx, rad, _ in barrel_secs:
        rv = []
        for k in range(segs):
            a = 2.0 * math.pi * k / segs
            rv.append(bm.verts.new((xx, rad * math.cos(a), rad * math.sin(a))))
        rings.append(rv)
    for s in range(len(rings) - 1):
        mi = barrel_secs[s + 1][2]
        for k in range(segs):
            kn = (k + 1) % segs
            f = bm.faces.new((rings[s][k], rings[s + 1][k], rings[s + 1][kn], rings[s][kn]))
            f.material_index = mi
            f.smooth = True
    f_end = bm.faces.new(rings[-1])
    f_end.material_index = 2
    objs.append(_finish_mesh("SteeringColumn_Ignition_Lock", bm,
                             [mats["column_abs"], mats["chrome"], mats["brushed_metal"]],
                             piv, col, smooth=True))

    # 2. Вставленный в замок ключ зажигания (положение ON, поворот ~28° по часовой)
    bm_k = bmesh.new()
    # Металлическое жало (видимый корешок у личинки)
    bmesh.ops.create_cube(bm_k, size=1.0)
    bmesh.ops.scale(bm_k, vec=(0.018, 0.0030, 0.0078), verts=bm_k.verts)
    bmesh.ops.translate(bm_k, vec=(0.025, 0.0, 0.0), verts=bm_k.verts)
    for f in bm_k.faces:
        f.material_index = 1

    # Корпус брелока / выкидного ключа VAG (поздние 90-е — прямоугольник со скруглённым торцом)
    is_flip = "flip" in spec["key_style"]
    k_len = 0.054 if is_flip else 0.038
    k_w = 0.026 if is_flip else 0.024
    k_th = 0.0115 if is_flip else 0.0080

    bm_fob = bmesh.new()
    fob_prof = [
        (0.031, -k_th * 0.45, -k_w * 0.42), (0.031,  k_th * 0.45, -k_w * 0.42),
        (0.031,  k_th * 0.50,  0.0),        (0.031,  k_th * 0.45,  k_w * 0.42),
        (0.031, -k_th * 0.45,  k_w * 0.42), (0.031, -k_th * 0.50,  0.0),
    ]
    x_fob_secs = [
        (0.031, 0.82),
        (0.037, 1.00),
        (0.031 + k_len * 0.85, 1.00),
        (0.031 + k_len, 0.72),
    ]
    frings = []
    for xf, sc in x_fob_secs:
        rv = []
        for _, py, pz in fob_prof:
            rv.append(bm_fob.verts.new((xf, py * sc, pz * sc)))
        frings.append(rv)
    nf = len(fob_prof)
    for s in range(len(frings) - 1):
        for k in range(nf):
            kn = (k + 1) % nf
            f = bm_fob.faces.new((frings[s][k], frings[s + 1][k], frings[s + 1][kn], frings[s][kn]))
            f.material_index = 0
            f.smooth = True
    bm_fob.faces.new(list(reversed(frings[0]))).material_index = 0
    bm_fob.faces.new(frings[-1]).material_index = 0

    # Маленькая хромированная кнопка выброса жала на выкидном ключе VAG
    if is_flip:
        ret = bmesh.ops.create_cube(bm_fob, size=1.0)
        bmesh.ops.scale(bm_fob, vec=(0.0065, 0.004, 0.0065), verts=ret["verts"])
        bmesh.ops.translate(bm_fob, vec=(0.038, -k_th * 0.48, k_w * 0.25), verts=ret["verts"])
        for v in ret["verts"]:
            for f in v.link_faces:
                f.material_index = 1

    # Объединяем жало и корпус в один аккуратный меш ключа
    tmp_m = bpy.data.meshes.new("_tmp_fob")
    bm_fob.to_mesh(tmp_m)
    bm_fob.free()
    bm_k.from_mesh(tmp_m)
    bpy.data.meshes.remove(tmp_m)

    # Поворот ключа в замке вокруг оси X (положение зажигания ON)
    bmesh.ops.rotate(bm_k, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(26.0), 3, "X"), verts=bm_k.verts)

    objs.append(_finish_mesh("SteeringColumn_Ignition_Key", bm_k,
                             [mats["rubber_boot"], mats["brushed_metal"]],
                             piv, col, smooth=True))
    return objs


# ---------------------------------------------------------------------------
# 8. Артикулированные подрулевые переключатели (Turn/GRA, Wiper/MFA/FIS, Audi B5 Light)
# ---------------------------------------------------------------------------
def build_articulated_stalk(
    pivot_name: str,
    side: int,               # -1 = левый, +1 = правый
    root_pos: Vector,
    tilt_up_deg: float,      # угол подъёма рычага вверх
    sweep_back_deg: float,   # угол наклона рычага назад к водителю (-Y)
    length: float,
    icon_mat,
    mats: dict,
    parent,
    col,
    has_gra_slider: bool = False,
    has_wiper_int_slider: bool = False,
    has_end_rocker: bool = False,
    is_audi_light_stalk: bool = False,
):
    """Создаёт шарнирный пивот подрулевого рычага + пыльник + профилированную лопатку с пиктограммами."""
    # Пивот в точке выхода рычага из колонки — поворот вокруг Y/Z в игре анимирует поворотники/дворники!
    piv_rot = Euler((0.0, -side * math.radians(tilt_up_deg), -side * math.radians(sweep_back_deg)), "XYZ")
    piv = _make_empty(pivot_name, parent, col, location=root_pos, rotation=piv_rot, size=0.025)
    objs = [piv]

    # 1. Резиновый/пластиковый пыльник-манжета у основания рычага (сидит в прорези кожуха!)
    bm_boot = bmesh.new()
    segs = 10
    boot_secs = [
        (-0.008 * side, 0.014, 0.015),
        ( 0.005 * side, 0.012, 0.013),
        ( 0.016 * side, 0.0075, 0.0085),
    ]
    brings = []
    for xx, ry, rz in boot_secs:
        rv = []
        for k in range(segs):
            a = 2.0 * math.pi * k / segs
            rv.append(bm_boot.verts.new((xx, ry * math.cos(a), rz * math.sin(a))))
        brings.append(rv)
    for s in range(len(brings) - 1):
        for k in range(segs):
            kn = (k + 1) % segs
            f = bm_boot.faces.new((brings[s][k], brings[s + 1][k], brings[s + 1][kn], brings[s][kn]))
            f.smooth = True
    bm_boot.faces.new(list(reversed(brings[0])))
    bm_boot.faces.new(brings[-1])
    objs.append(_finish_mesh(f"{pivot_name}_Boot", bm_boot, [mats["rubber_boot"]], piv, col, smooth=True))

    # 2. Эргономичный рычаг-лопатка (узкий стержень у колонки, плавно расширяющийся к наконечнику!)
    bm = bmesh.new()
    uv_l = bm.loops.layers.uv.new("UVMap")

    # 8-точечный скруглённо-прямоугольный профиль сечения (в плоскости YZ: -Y лицевая сторона с иконками!)
    # Индексы 0..1 — широкая плоская лицевая грань (-Y) для чётких белых пиктограмм!
    prof = [
        (-1.00, -0.78),  # 0: перед-низ
        (-1.00,  0.78),  # 1: перед-верх
        (-0.60,  1.00),  # 2: верх-перед
        ( 0.60,  1.00),  # 3: верх-зад
        ( 1.00,  0.72),  # 4: зад-верх
        ( 1.00, -0.72),  # 5: зад-низ
        ( 0.60, -1.00),  # 6: низ-зад
        (-0.60, -1.00),  # 7: низ-перед
    ]
    n_p = len(prof)

    if is_audi_light_stalk:
        # Верхний левый рычаг света Audi A4 B5: чуть короче, компактная прямоугольная ручка
        sec_defs = [
            (0.010, 0.0052, 0.0055,  0.000),
            (0.042, 0.0062, 0.0070,  0.000),
            (0.072, 0.0078, 0.0110,  0.000),
            (length - 0.004, 0.0085, 0.0120, -0.001),
            (length,         0.0058, 0.0092, -0.001),
        ]
    else:
        # Классический рычаг VW/Audi: тонкая шейка -> эргономичное расширение лопатки к кончику
        sec_defs = [
            (0.012, 0.0052, 0.0058,  0.000),
            (0.052, 0.0060, 0.0072, -0.001),
            (0.088, 0.0076, 0.0108, -0.002),
            (length - 0.006, 0.0086, 0.0124, -0.003),
            (length,         0.0062, 0.0095, -0.003),
        ]

    s_rings = []
    for dist, hy, hz, y_shift in sec_defs:
        xx = side * dist
        rv = []
        for py, pz in prof:
            rv.append(bm.verts.new((xx, y_shift + py * hy, pz * hz)))
        s_rings.append((dist, rv))

    # Текстурированная зона лицевой грани (от 45% длины до конца лопатки)
    u_start_d = sec_defs[1][0]
    u_end_d = sec_defs[-2][0]

    for s in range(len(s_rings) - 1):
        d0, r0 = s_rings[s]
        d1, r1 = s_rings[s + 1]
        for k in range(n_p):
            kn = (k + 1) % n_p
            if side > 0:
                verts = (r0[k], r1[k], r1[kn], r0[kn])
            else:
                verts = (r1[k], r0[k], r0[kn], r1[kn])
            f = bm.faces.new(verts)
            # Лицевая плоская грань (k == 0 -> между prof[0] и prof[1], т.е. -Y) в зоне лопатки
            is_icon_face = (k == 0) and (s in (1, 2))
            f.material_index = 1 if is_icon_face else 0
            f.smooth = not is_icon_face
            if is_icon_face:
                # Левый рычаг: внешний край слева (u=0 -> конец, u=1 -> ближе к колонке)
                # Правый рычаг: внешний край справа (u=0 -> ближе к колонке, u=1 -> конец)
                t0 = max(0.0, min(1.0, (d0 - u_start_d) / max(1e-5, u_end_d - u_start_d)))
                t1 = max(0.0, min(1.0, (d1 - u_start_d) / max(1e-5, u_end_d - u_start_d)))
                if side > 0:
                    uvs = [(t0, 0.08), (t1, 0.08), (t1, 0.92), (t0, 0.92)]
                else:
                    uvs = [(1.0 - t1, 0.08), (1.0 - t0, 0.08), (1.0 - t0, 0.92), (1.0 - t1, 0.92)]
                for loop, uv in zip(f.loops, uvs):
                    loop[uv_l].uv = uv

    bm.faces.new(list(reversed(s_rings[0][1])) if side > 0 else s_rings[0][1]).material_index = 0
    bm.faces.new(s_rings[-1][1] if side > 0 else list(reversed(s_rings[-1][1]))).material_index = 0

    # Дополнительные тактильные микропереключатели на рычаге!
    def add_micro_box(center, size, mat_idx=0):
        ret = bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=size, verts=ret["verts"])
        bmesh.ops.translate(bm, vec=center, verts=ret["verts"])
        for v in ret["verts"]:
            for f in v.link_faces:
                f.material_index = mat_idx

    # Ползунок круиз-контроля GRA на передней стороне левого рычага + торцевая кнопка SET
    if has_gra_slider:
        add_micro_box((side * (length - 0.036), -0.0112, 0.002), (0.014, 0.0045, 0.0075), mat_idx=2)
        add_micro_box((side * (length + 0.0018), -0.003, 0.000), (0.0045, 0.0075, 0.0115), mat_idx=2)

    # Ползунок регулировки паузы дворников сверху правого рычага
    if has_wiper_int_slider:
        add_micro_box((side * (length - 0.034), -0.002, 0.0122), (0.015, 0.0070, 0.0045), mat_idx=2)

    # Качелька бортового компьютера MFA / FIS на торце правого рычага + кнопка RESET снизу
    if has_end_rocker:
        add_micro_box((side * (length + 0.0018), -0.003,  0.0038), (0.0042, 0.0072, 0.0068), mat_idx=2)
        add_micro_box((side * (length + 0.0018), -0.003, -0.0038), (0.0042, 0.0072, 0.0068), mat_idx=2)
        add_micro_box((side * (length - 0.022),  -0.002, -0.0124), (0.0110, 0.0060, 0.0035), mat_idx=2)

    objs.append(_finish_mesh(f"{pivot_name}_Lever", bm,
                             [mats["column_abs"], icon_mat, mats["rubber_boot"]],
                             piv, col, smooth=False))
    return objs


# ---------------------------------------------------------------------------
# Главная сборочная функция для одного автомобиля
# ---------------------------------------------------------------------------
def build_steering_assembly(
    vid: str,
    col=None,
    wheel_parent=None,
    column_parent=None,
    transform_matrix: Matrix = None,
):
    """Создаёт полную заводскую сборку руля + колонки + замка + подрулевых для автомобиля `vid`.

    Если `wheel_parent` и `column_parent` переданы (режим интеграции в автомобиль):
      - детали руля привязываются напрямую к `wheel_parent` (`SteeringWheel_Pivot`)
      - кожух, замок и подрулевые привязываются к `SteeringColumn_Shroud_Root` под `column_parent` с матрицей `transform_matrix`.
    Если не переданы (режим автономного `.blend`):
      - создаётся корневой `SteeringColumn_Assembly_Root`, под ним `SteeringWheel_Pivot` и `SteeringColumn_Shroud_Root`.
    """
    if vid not in VEHICLE_SPECS:
        raise ValueError(f"Unknown vehicle id: {vid}")
    spec = VEHICLE_SPECS[vid]

    if col is None:
        col = bpy.context.scene.collection

    mats = build_materials(prefix=f"SW_{vid}")

    created = []
    if wheel_parent is None:
        asm_root = _make_empty(f"SteeringAssembly_{vid}_Root", None, col, size=0.06)
        sw_piv = _make_empty("SteeringWheel_Pivot", asm_root, col, size=0.05)
        col_root = _make_empty("SteeringColumn_Shroud_Root", asm_root, col, size=0.05)
        created.extend([asm_root, sw_piv, col_root])
    else:
        sw_piv = wheel_parent
        col_root = _make_empty("SteeringColumn_Shroud_Root", column_parent, col, size=0.05)
        if transform_matrix is not None:
            col_root.matrix_world = transform_matrix
        created.append(col_root)

    # --- Вращающийся руль (под SteeringWheel_Pivot) ---
    created.extend(build_rim(spec, mats, sw_piv, col))
    created.extend(build_spokes_and_rear_hub(spec, mats, sw_piv, col))
    ab_obj, center_face = build_airbag_pad(spec, mats, sw_piv, col)
    created.append(ab_obj)

    if spec["brand"] == "vw":
        created.extend(build_vw_emblem(spec, center_face, mats, sw_piv, col))
    else:
        created.extend(build_audi_emblem_and_trim(spec, center_face, mats, sw_piv, col))

    if spec["mfl_pods"]:
        created.extend(build_mfl_pods(spec, mats, sw_piv, col))

    # --- Неподвижная колонка, замок зажигания с ключом и подрулевые (под SteeringColumn_Shroud_Root) ---
    created.extend(build_column_shroud(spec, mats, col_root, col))
    created.extend(build_ignition_lock_and_key(spec, mats, col_root, col))

    sw_half = spec["shroud_w"] * 0.5
    slen = spec["stalk_len"]
    turn_mat = mats["stalk_turn_gra"] if spec["stalk_turn_gra"] else mats["stalk_turn_basic"]
    wiper_mat = mats["stalk_wiper_fis"] if spec["stalk_wiper_trip"] == "FIS" else mats["stalk_wiper_mfa"]

    if spec["stalk_light_audi_b5"]:
        # Фирменная 3-рычажная колонка Audi A4 B5 (оба левых рычага чётко разделены и видны выше и ниже левой спицы!):
        # 1. Верхний левый рычаг света фар (Stalk_Light_Pivot — в верхнем левом окне на ~10:15)
        created.extend(build_articulated_stalk(
            pivot_name="Stalk_Light_Pivot",
            side=-1,
            root_pos=Vector((-sw_half * 0.88, 0.066, 0.026)),
            tilt_up_deg=21.0,
            sweep_back_deg=10.0,
            length=slen * 0.90,
            icon_mat=mats["stalk_light_audi_b5"],
            mats=mats,
            parent=col_root,
            col=col,
            is_audi_light_stalk=True,
        ))
        # 2. Нижний левый рычаг поворотников / дальнего света / GRA (Stalk_Turn_Pivot — чисто ниже 9-часовой спицы на ~8:15!)
        created.extend(build_articulated_stalk(
            pivot_name="Stalk_Turn_Pivot",
            side=-1,
            root_pos=Vector((-sw_half * 0.90, 0.076, -0.022)),
            tilt_up_deg=-11.0,
            sweep_back_deg=11.0,
            length=slen * 1.04,
            icon_mat=turn_mat,
            mats=mats,
            parent=col_root,
            col=col,
            has_gra_slider=spec["stalk_turn_gra"],
        ))
    else:
        # Стандартный левый рычаг поворотников / дальнего света / GRA
        created.extend(build_articulated_stalk(
            pivot_name="Stalk_Turn_Pivot",
            side=-1,
            root_pos=Vector((-sw_half * 0.90, 0.074, 0.011)),
            tilt_up_deg=13.0,
            sweep_back_deg=11.0,
            length=slen,
            icon_mat=turn_mat,
            mats=mats,
            parent=col_root,
            col=col,
            has_gra_slider=spec["stalk_turn_gra"],
        ))

    # Правый рычаг стеклоочистителей / MFA или FIS
    created.extend(build_articulated_stalk(
        pivot_name="Stalk_Wiper_Pivot",
        side=1,
        root_pos=Vector((sw_half * 0.90, 0.074, 0.011)),
        tilt_up_deg=13.0,
        sweep_back_deg=11.0,
        length=slen,
        icon_mat=wiper_mat,
        mats=mats,
        parent=col_root,
        col=col,
        has_wiper_int_slider=True,
        has_end_rocker=True,
    ))

    # Подсчёт точного числа треугольников в сборке
    total_tris = 0
    pivots = []
    for obj in created:
        if obj.type == "MESH":
            total_tris += sum(max(1, len(p.vertices) - 2) for p in obj.data.polygons)
        elif obj.type == "EMPTY":
            pivots.append(obj.name)

    return {
        "objects": created,
        "tris": total_tris,
        "pivots": pivots,
        "title": spec["title"],
    }


def save_standalone_blend(vid: str, out_dir: str = SCRIPT_DIR) -> dict:
    """Генерирует и сохраняет автономный переиспользуемый файл `<vid>_wheel_assembly.blend` с упакованными текстурами."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    res = build_steering_assembly(vid)
    bpy.ops.file.pack_all()
    out_path = os.path.join(out_dir, f"{vid}_wheel_assembly.blend")
    bpy.ops.wm.save_as_mainfile(filepath=out_path)
    res["blend_path"] = out_path
    return res


if __name__ == "__main__":
    import sys
    targets = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else list(VEHICLE_SPECS.keys())
    for vid in targets:
        info = save_standalone_blend(vid)
        print(f"[ASSEMBLY] {vid:10s} | tris={info['tris']:4d} | pivots={info['pivots']} | saved={info['blend_path']}")
