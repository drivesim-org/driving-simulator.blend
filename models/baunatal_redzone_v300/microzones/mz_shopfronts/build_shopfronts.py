#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_shopfronts.py -- Blender 5.3 builder for Baunatal Commercial Plazas,
Supermarket Cart Shelters & Civic Forecourts (bz_redzone_shopfronts_plazas).

Builds authentic German commercial/civic forecourt landmarks strictly on
verified FREE plaza/parking aprons (road_hits == 0, >= 0.50 m clearance from
asphalt, zero overlap with existing GLBs/buildings, THA 5-7 == 0, ZOB inner
platform wx in [545..705], wz in [-75..75] excluded):
  1. German Supermarket Shopping Cart Shelters (Einkaufswagenboxen): curved
     clear polycarbonate canopy (alphaMode="BLEND", doubleSided=True),
     galvanized steel arched ribs & bumper rails, crisp blue/red "EINKAUFSWAGEN"
     header strips.
  2. Illuminated-look Retail & Civic Entry Pylons / Totems: anthracite/brushed
     aluminum architectural steles (H = 3.65..4.25 m, emissiveFactor=[0,0,0])
     with crisp baseline PNG SOF0 graphics (E-Center, Marktplatz, Stadtmitte,
     Europaplatz, Cineplex, Rathaus, AquaPark, KSV, Kirchbaunaer, ZOB).
  3. Civic Flagpoles (Fahnenmasten) with draped cloth banners (Baunatal /
     Hessen / Europa / E-Center) at Europaplatz/Rathaus & Marktplatz.
  4. Architectural Plaza Light Columns (4.6 m octagonal stele with frosted
     diffuser lens, emissiveFactor=[0,0,0]).
  5. Terrace Cafe Parasol Umbrellas (2.6 m sloped octagonal canopy) & Low
     Timber Planters (oiled larch slats + clipped boxwood bed, 0 baked trees).
  6. EV Charging Stations (Ladesaeulen) with green-marked EV parking bays &
     protective galvanized steel hoop bollards.

Output GLB: exports/bz_redzone_shopfronts_plazas.glb (<= 2.20 MiB)
Manifest  : shopfronts_manifest.json
Strictly ASCII / English identifiers and JSON output (zero Cyrillic).

Run via:
  /home/user/.local/bin/drivesim-run blender -- blender --background -t 2 \
    --python-exit-code 1 --python .../mz_shopfronts/build_shopfronts.py
"""

import json
import math
import os
import struct
import sys
import time

import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MICROZONES_DIR = os.path.dirname(BASE_DIR)
REDZONE_DIR = os.path.dirname(MICROZONES_DIR)
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
MZ_WF = os.path.join(MICROZONES_DIR, "mz_wayfinding")
for _p in (os.path.join(MICROZONES_DIR, "mz_street_furniture"), MZ_WF, REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import redzone_common as rc
import fsb_exact as fx

LID = "bz_redzone_shopfronts_plazas"
ANCHOR_X, ANCHOR_Z = 389.25, -222.55
RADIUS = 2500.0

TEX_DIR = os.path.join(BASE_DIR, "textures")
UV_JSON = os.path.join(TEX_DIR, "sf_uv_map.json")
OUT_DIR = os.path.join(BASE_DIR, "exports")
OUT_GLB = os.path.join(OUT_DIR, f"{LID}.glb")
OUT_MANIFEST = os.path.join(BASE_DIR, "shopfronts_manifest.json")

# Exact 45 verified item placements (zero errors against RedZoneMask, GM_ASPHALT,
# FSB buildings, existing GLB footprints, furniture, THA 5-7, ZOB inner).
ITEMS = [
    # --- Herkules E-Center / Marktplatz Civic ---
    {"id": "sw_ecenter_lane_1",  "kind": "cart_shelter", "x": 876.0,  "z": -207.0,  "yaw": 90, "L": 2.5,  "W": 1.35, "style": "blue",      "zone": "ECenter/Marktplatz"},
    {"id": "sw_ecenter_lane_2",  "kind": "cart_shelter", "x": 876.0,  "z": -190.0,  "yaw": 90, "L": 2.5,  "W": 1.35, "style": "blue",      "zone": "ECenter/Marktplatz"},
    {"id": "sw_ecenter_south_1", "kind": "cart_shelter", "x": 952.0,  "z": -36.5,   "yaw": 0,  "L": 2.5,  "W": 1.35, "style": "red",       "zone": "ECenter/South"},
    {"id": "sw_ecenter_south_2", "kind": "cart_shelter", "x": 955.5,  "z": -37.0,   "yaw": 0,  "L": 2.5,  "W": 1.35, "style": "blue",      "zone": "ECenter/South"},
    {"id": "py_ecenter_lane",    "kind": "pylon",        "x": 875.5,  "z": -220.0,  "yaw": 90, "L": 1.0,  "W": 0.45, "panel": "ECENTER",    "H": 4.15, "zone": "ECenter/Marktplatz"},
    {"id": "py_ecenter_south",   "kind": "pylon",        "x": 963.0,  "z": -48.5,   "yaw": 0,  "L": 1.0,  "W": 0.45, "panel": "PARKEN",     "H": 3.85, "zone": "ECenter/South"},
    {"id": "py_marktplatz_west", "kind": "pylon",        "x": 614.0,  "z": -174.0,  "yaw": 0,  "L": 1.0,  "W": 0.45, "panel": "MARKTPLATZ", "H": 4.05, "zone": "Marktplatz/West"},
    {"id": "py_marktplatz_zob_n","kind": "pylon",        "x": 722.0,  "z": 38.5,    "yaw": 0,  "L": 1.0,  "W": 0.45, "panel": "STADTMITTE", "H": 4.10, "zone": "Marktplatz/ZOB-Outer"},
    {"id": "py_marktplatz_zob_e","kind": "pylon",        "x": 667.0,  "z": 77.0,    "yaw": 0,  "L": 1.0,  "W": 0.45, "panel": "ZOB",        "H": 3.95, "zone": "Marktplatz/ZOB-Outer"},
    {"id": "fl_markt_lane_1",    "kind": "flagpole",     "x": 865.5,  "z": -168.0,  "yaw": 0,  "L": 0.6,  "W": 0.6,  "banner": "ECENTER",   "banner_dir": [1.0, 0.0], "H": 7.6, "zone": "ECenter/Marktplatz"},
    {"id": "ev_ecenter_south",   "kind": "ev_station",   "x": 961.0,  "z": -48.0,   "yaw": 0,  "L": 1.5,  "W": 1.5,  "zone": "ECenter/South"},
    {"id": "lc_ecenter_lane_1",  "kind": "light_column", "x": 875.5,  "z": -198.0,  "yaw": 0,  "L": 0.45, "W": 0.45, "H": 4.7,  "zone": "ECenter/Marktplatz"},
    {"id": "lc_ecenter_lane_2",  "kind": "light_column", "x": 875.5,  "z": -183.0,  "yaw": 0,  "L": 0.45, "W": 0.45, "H": 4.7,  "zone": "ECenter/Marktplatz"},
    {"id": "lc_markt_west_1",    "kind": "light_column", "x": 639.0,  "z": -174.0,  "yaw": 0,  "L": 0.45, "W": 0.45, "H": 4.7,  "zone": "Marktplatz/West"},
    {"id": "ps_ecenter_lane_1",  "kind": "parasol",      "x": 865.5,  "z": -160.0,  "yaw": 0,  "L": 0.85, "W": 0.85, "zone": "ECenter/Marktplatz"},
    {"id": "ps_ecenter_lane_2",  "kind": "parasol",      "x": 865.5,  "z": -157.2,  "yaw": 15, "L": 0.85, "W": 0.85, "zone": "ECenter/Marktplatz"},
    {"id": "pl_markt_lane",      "kind": "planter",      "x": 875.5,  "z": -177.0,  "yaw": 90, "L": 1.4,  "W": 0.6,  "zone": "ECenter/Marktplatz"},
    {"id": "ps_markt_west_1",    "kind": "parasol",      "x": 627.5,  "z": -173.25, "yaw": 0,  "L": 0.85, "W": 0.85, "zone": "Marktplatz/West"},
    {"id": "ps_markt_west_2",    "kind": "parasol",      "x": 629.0,  "z": -173.25, "yaw": 22, "L": 0.85, "W": 0.85, "zone": "Marktplatz/West"},
    {"id": "pl_markt_west_1",    "kind": "planter",      "x": 621.0,  "z": -174.0,  "yaw": 0,  "L": 1.4,  "W": 0.6,  "zone": "Marktplatz/West"},
    {"id": "pl_markt_west_2",    "kind": "planter",      "x": 634.0,  "z": -174.0,  "yaw": 0,  "L": 1.4,  "W": 0.6,  "zone": "Marktplatz/West"},

    # --- Europaplatz / Cineplex / Rathaus ---
    {"id": "fl_europa_w1",       "kind": "flagpole",     "x": 922.5,  "z": -354.0,  "yaw": 0,  "L": 0.6,  "W": 0.6,  "banner": "EUROPA",    "banner_dir": [0.0, -1.0], "H": 7.6, "zone": "Europaplatz/Rathaus"},
    {"id": "fl_europa_w2",       "kind": "flagpole",     "x": 924.75, "z": -354.25, "yaw": 0,  "L": 0.6,  "W": 0.6,  "banner": "BAUNATAL",  "banner_dir": [0.0, -1.0], "H": 7.6, "zone": "Europaplatz/Rathaus"},
    {"id": "fl_europa_w3",       "kind": "flagpole",     "x": 927.0,  "z": -354.5,  "yaw": 0,  "L": 0.6,  "W": 0.6,  "banner": "HESSEN",    "banner_dir": [0.0, -1.0], "H": 7.6, "zone": "Europaplatz/Rathaus"},
    {"id": "fl_europa_w4",       "kind": "flagpole",     "x": 929.25, "z": -354.5,  "yaw": 0,  "L": 0.6,  "W": 0.6,  "banner": "EUROPA",    "banner_dir": [0.0, -1.0], "H": 7.6, "zone": "Europaplatz/Rathaus"},
    {"id": "fl_europa_e1",       "kind": "flagpole",     "x": 995.0,  "z": -348.2,  "yaw": 0,  "L": 0.6,  "W": 0.6,  "banner": "EUROPA",    "banner_dir": [0.0, 1.0], "H": 7.6, "zone": "Europaplatz/Rathaus"},
    {"id": "fl_europa_e2",       "kind": "flagpole",     "x": 997.5,  "z": -348.2,  "yaw": 0,  "L": 0.6,  "W": 0.6,  "banner": "BAUNATAL",  "banner_dir": [0.0, 1.0], "H": 7.6, "zone": "Europaplatz/Rathaus"},
    {"id": "fl_europa_e3",       "kind": "flagpole",     "x": 1000.0, "z": -348.2,  "yaw": 0,  "L": 0.6,  "W": 0.6,  "banner": "HESSEN",    "banner_dir": [0.0, 1.0], "H": 7.6, "zone": "Europaplatz/Rathaus"},
    {"id": "py_europaplatz_w",   "kind": "pylon",        "x": 932.5,  "z": -355.0,  "yaw": 0,  "L": 1.0,  "W": 0.45, "panel": "EUROPA",     "H": 4.25, "zone": "Europaplatz/Rathaus"},
    {"id": "py_cineplex_e",      "kind": "pylon",        "x": 1002.5, "z": -348.2,  "yaw": 0,  "L": 1.0,  "W": 0.45, "panel": "CINEPLEX",   "H": 4.25, "zone": "Europaplatz/Rathaus"},
    {"id": "py_rathaus_e",       "kind": "pylon",        "x": 991.0,  "z": -349.0,  "yaw": 0,  "L": 1.0,  "W": 0.45, "panel": "RATHAUS",    "H": 4.15, "zone": "Europaplatz/Rathaus"},
    {"id": "lc_europa_w",        "kind": "light_column", "x": 919.5,  "z": -354.0,  "yaw": 0,  "L": 0.45, "W": 0.45, "H": 4.8,  "zone": "Europaplatz/Rathaus"},
    {"id": "lc_europa_e",        "kind": "light_column", "x": 982.5,  "z": -348.5,  "yaw": 0,  "L": 0.45, "W": 0.45, "H": 4.8,  "zone": "Europaplatz/Rathaus"},
    {"id": "ev_europa_east",     "kind": "ev_station",   "x": 983.0,  "z": -340.0,  "yaw": 90, "L": 1.6,  "W": 1.3,  "zone": "Europaplatz/Rathaus"},

    # --- AquaPark Entrance Forecourt ---
    {"id": "py_aquapark_1",      "kind": "pylon",        "x": 629.0,  "z": -701.8,  "yaw": 0,  "L": 1.0,  "W": 0.45, "panel": "AQUAPARK",   "H": 4.10, "zone": "AquaPark"},
    {"id": "py_aquapark_2",      "kind": "pylon",        "x": 635.5,  "z": -700.6,  "yaw": 0,  "L": 1.0,  "W": 0.45, "panel": "KSV",        "H": 3.85, "zone": "AquaPark"},
    {"id": "ev_aquapark",        "kind": "ev_station",   "x": 621.5,  "z": -687.0,  "yaw": 90, "L": 1.1,  "W": 1.2,  "zone": "AquaPark"},
    {"id": "lc_aquapark_1",      "kind": "light_column", "x": 612.0,  "z": -691.0,  "yaw": 0,  "L": 0.45, "W": 0.45, "H": 4.6,  "zone": "AquaPark"},
    {"id": "lc_aquapark_2",      "kind": "light_column", "x": 614.0,  "z": -685.0,  "yaw": 0,  "L": 0.45, "W": 0.45, "H": 4.6,  "zone": "AquaPark"},

    # --- Kirchbaunaer Str Commercial Strip ---
    {"id": "sw_kirch_1",         "kind": "cart_shelter", "x": 972.0,  "z": -276.0,  "yaw": 0,  "L": 2.5,  "W": 1.35, "style": "blue",       "zone": "Kirchbaunaer"},
    {"id": "sw_kirch_2",         "kind": "cart_shelter", "x": 981.0,  "z": -276.0,  "yaw": 0,  "L": 2.5,  "W": 1.35, "style": "blue",       "zone": "Kirchbaunaer"},
    {"id": "py_kirch_1",         "kind": "pylon",        "x": 997.0,  "z": -278.0,  "yaw": 90, "L": 1.0,  "W": 0.45, "panel": "KIRCHBAUNAER","H": 3.95, "zone": "Kirchbaunaer"},
    {"id": "py_kirch_2",         "kind": "pylon",        "x": 1002.5, "z": -273.5,  "yaw": 0,  "L": 1.0,  "W": 0.45, "panel": "STADTMITTE", "H": 3.95, "zone": "Kirchbaunaer"},
    {"id": "ev_kirch",           "kind": "ev_station",   "x": 1004.0, "z": -274.5,  "yaw": 0,  "L": 1.2,  "W": 1.3,  "zone": "Kirchbaunaer"},
    {"id": "lc_kirch_1",         "kind": "light_column", "x": 966.0,  "z": -276.0,  "yaw": 0,  "L": 0.45, "W": 0.45, "H": 4.6,  "zone": "Kirchbaunaer"},
]

EMIT_STATS = {"verts": 0, "tris": 0}
CUR_ITEM_MIN_Y = [1e9, 1e9, None]  # gmin_cur, ky_cur, item ref


# ==============================================================================
# Materials
# ==============================================================================

def make_atlas_mat(name, png_filename, roughness=0.30, metallic=0.06, double_sided=False):
    import bpy
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = float(metallic)
    bsdf.inputs["Roughness"].default_value = float(roughness)
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 0.0
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    tex = nt.nodes.new("ShaderNodeTexImage")
    p = os.path.join(TEX_DIR, png_filename)
    img = bpy.data.images.load(p, check_existing=True)
    img.name = png_filename
    img.colorspace_settings.name = "sRGB"
    img.pack()
    tex.image = img
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    mat.use_backface_culling = not bool(double_sided)
    return mat


def make_planter_mask_mat(name="SF_PlanterGreensMaskDE"):
    """Alpha-MASK clipped boxwood foliage card material (0 opaque box cores)."""
    import bpy
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.use_backface_culling = False
    if hasattr(mat, "blend_method"):
        mat.blend_method = "CLIP"
    if hasattr(mat, "alpha_threshold"):
        mat.alpha_threshold = 0.42
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.86
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 0.0
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    p = os.path.join(TEX_DIR, "sf_planter_greens_mask.png")
    img = bpy.data.images.load(p, check_existing=True)
    img.name = "sf_planter_greens_mask.png"
    img.colorspace_settings.name = "sRGB"
    img.pack()
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    gt = nt.nodes.new("ShaderNodeMath")
    gt.operation = "GREATER_THAN"
    gt.inputs[1].default_value = 0.42
    nt.links.new(tex.outputs["Alpha"], gt.inputs[0])
    nt.links.new(gt.outputs["Value"], bsdf.inputs["Alpha"])
    return mat


def make_polycarb_mat(name="SF_PolycarbDE"):
    import bpy
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = 0.05
    bsdf.inputs["Roughness"].default_value = 0.16
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 0.0
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    tex = nt.nodes.new("ShaderNodeTexImage")
    p = os.path.join(TEX_DIR, "sf_polycarb.png")
    img = bpy.data.images.load(p, check_existing=True)
    img.name = "sf_polycarb.png"
    img.colorspace_settings.name = "sRGB"
    img.pack()
    tex.image = img
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
    # glTF BLEND + doubleSided=True
    if hasattr(mat, "blend_method"):
        mat.blend_method = "BLEND"
    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "BLENDED"
    mat.use_backface_culling = False
    return mat


def make_pbr_mat(name, stem, roughness=0.40, metallic=0.85, normal_strength=0.80):
    import bpy
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = float(metallic)
    bsdf.inputs["Roughness"].default_value = float(roughness)
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 0.0
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])

    tex_d = nt.nodes.new("ShaderNodeTexImage")
    tex_d.image = bpy.data.images.load(os.path.join(TEX_DIR, stem + "_diff.jpg"), check_existing=True)
    tex_d.image.name = stem + "_diff.jpg"
    tex_d.image.colorspace_settings.name = "sRGB"
    tex_d.image.pack()
    nt.links.new(mp.outputs["Vector"], tex_d.inputs["Vector"])
    nt.links.new(tex_d.outputs["Color"], bsdf.inputs["Base Color"])

    tex_n = nt.nodes.new("ShaderNodeTexImage")
    tex_n.image = bpy.data.images.load(os.path.join(TEX_DIR, stem + "_nor.jpg"), check_existing=True)
    tex_n.image.name = stem + "_nor.jpg"
    tex_n.image.colorspace_settings.name = "Non-Color"
    tex_n.image.pack()
    nt.links.new(mp.outputs["Vector"], tex_n.inputs["Vector"])
    nmap = nt.nodes.new("ShaderNodeNormalMap")
    nmap.inputs["Strength"].default_value = float(normal_strength)
    nt.links.new(tex_n.outputs["Color"], nmap.inputs["Color"])
    nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    tex_r = nt.nodes.new("ShaderNodeTexImage")
    tex_r.image = bpy.data.images.load(os.path.join(TEX_DIR, stem + "_rough.jpg"), check_existing=True)
    tex_r.image.name = stem + "_rough.jpg"
    tex_r.image.colorspace_settings.name = "Non-Color"
    tex_r.image.pack()
    nt.links.new(mp.outputs["Vector"], tex_r.inputs["Vector"])
    nt.links.new(tex_r.outputs["Color"], bsdf.inputs["Roughness"])
    return mat


def make_solid_mat(name, rgb, roughness=0.55, metallic=0.0):
    import bpy
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (float(rgb[0]), float(rgb[1]), float(rgb[2]), 1.0)
    bsdf.inputs["Roughness"].default_value = float(roughness)
    bsdf.inputs["Metallic"].default_value = float(metallic)
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 0.0
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (0.0, 0.0, 0.0, 1.0)
    return mat


# ==============================================================================
# Geometry accumulator (world wx East, wy Up, wz South -> Blender local Z-up)
# ==============================================================================

class MeshAcc:
    def __init__(self, ax, ay, az):
        self.ax = float(ax)
        self.ay = float(ay)
        self.az = float(az)
        self.verts = []
        self.faces = []
        self.face_mats = []
        self.face_uvs = []
        self.face_smooth = []

    def w2l(self, wx, wy, wz):
        return (float(wx) - self.ax, -(float(wz) - self.az), float(wy) - self.ay)

    def add_face_w(self, pts_w, mat_name, uvs=None, smooth=False):
        idxs = []
        for p in pts_w:
            idxs.append(len(self.verts))
            self.verts.append(self.w2l(*p))
        self.faces.append(tuple(idxs))
        self.face_mats.append(str(mat_name))
        if uvs is None:
            uvs = [(0.0, 0.0)] * len(pts_w)
        self.face_uvs.append(tuple((float(u), float(v)) for u, v in uvs))
        self.face_smooth.append(bool(smooth))
        EMIT_STATS["verts"] += len(pts_w)
        EMIT_STATS["tris"] += max(1, len(pts_w) - 2)

    def add_quad_dir(self, p0, p1, p2, p3, normal_hint_w, mat_name, uvs, smooth=False):
        lp = [self.w2l(*pp) for pp in (p0, p1, p2, p3)]
        lh = (normal_hint_w[0], -normal_hint_w[2], normal_hint_w[1])
        le1 = (lp[1][0] - lp[0][0], lp[1][1] - lp[0][1], lp[1][2] - lp[0][2])
        le2 = (lp[2][0] - lp[0][0], lp[2][1] - lp[0][1], lp[2][2] - lp[0][2])
        cx = le1[1] * le2[2] - le1[2] * le2[1]
        cy = le1[2] * le2[0] - le1[0] * le2[2]
        cz = le1[0] * le2[1] - le1[1] * le2[0]
        dot = cx * lh[0] + cy * lh[1] + cz * lh[2]
        if dot >= 0.0:
            self.add_face_w([p0, p1, p2, p3], mat_name, uvs, smooth=smooth)
        else:
            self.add_face_w([p0, p3, p2, p1], mat_name, list(reversed(uvs)), smooth=smooth)


def emit_box(mb, center_w, bx, by, bz, hx, hy, hz, mat_name, uv_scale=1.0, uv_rect=None):
    """Oriented box: center_w, orthonormal world vectors bx/by/bz (wx, wy_up, wz_south),
    half-extents hx/hy/hz. If uv_rect=(u0,v0,u1,v1), maps that atlas rect across +/-bx & +/-by faces."""
    c = center_w
    ex = (bx[0] * hx, bx[1] * hx, bx[2] * hx)
    ey = (by[0] * hy, by[1] * hy, by[2] * hy)
    ez = (bz[0] * hz, bz[1] * hz, bz[2] * hz)

    def P(sx, sy, sz):
        return (
            c[0] + sx * ex[0] + sy * ey[0] + sz * ez[0],
            c[1] + sx * ex[1] + sy * ey[1] + sz * ez[1],
            c[2] + sx * ex[2] + sy * ey[2] + sz * ez[2],
        )

    faces = [
        (P(1, -1, -1), P(1, 1, -1), P(1, 1, 1), P(1, -1, 1), bx),
        (P(-1, -1, -1), P(-1, 1, -1), P(-1, 1, 1), P(-1, -1, 1), (-bx[0], -bx[1], -bx[2])),
        (P(-1, 1, -1), P(1, 1, -1), P(1, 1, 1), P(-1, 1, 1), by),
        (P(-1, -1, -1), P(1, -1, -1), P(1, -1, 1), P(-1, -1, 1), (-by[0], -by[1], -by[2])),
        (P(-1, -1, 1), P(1, -1, 1), P(1, 1, 1), P(-1, 1, 1), bz),
        (P(-1, -1, -1), P(1, -1, -1), P(1, 1, -1), P(-1, 1, -1), (-bz[0], -bz[1], -bz[2])),
    ]
    if uv_rect is None:
        u = uv_scale
        for p0, p1, p2, p3, nh in faces:
            mb.add_quad_dir(p0, p1, p2, p3, nh, mat_name,
                            [(0.0, 0.0), (u, 0.0), (u, u), (0.0, u)])
    else:
        u0, v0, u1, v1 = uv_rect
        for fi, (p0, p1, p2, p3, nh) in enumerate(faces):
            if fi in (2, 3):
                mb.add_quad_dir(p0, p1, p2, p3, nh, mat_name,
                                [(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
            else:
                mb.add_quad_dir(p0, p1, p2, p3, nh, mat_name,
                                [(0.0, 0.0), (uv_scale, 0.0), (uv_scale, uv_scale), (0.0, uv_scale)])


def emit_cylinder(mb, wx, wz, y_bot, y_top, r_bot, r_top, mat_name, segs=10, uv_scale=1.5):
    h = y_top - y_bot
    if h <= 0.005:
        return
    for i in range(segs):
        a0 = 2.0 * math.pi * i / segs
        a1 = 2.0 * math.pi * (i + 1) / segs
        c0, s0 = math.cos(a0), math.sin(a0)
        c1, s1 = math.cos(a1), math.sin(a1)
        p0 = (wx + r_bot * c0, y_bot, wz + r_bot * s0)
        p1 = (wx + r_bot * c1, y_bot, wz + r_bot * s1)
        p2 = (wx + r_top * c1, y_top, wz + r_top * s1)
        p3 = (wx + r_top * c0, y_top, wz + r_top * s0)
        am = 0.5 * (a0 + a1)
        nh = (math.cos(am), 0.0, math.sin(am))
        u0 = i / float(segs)
        u1 = (i + 1) / float(segs)
        mb.add_quad_dir(p0, p1, p2, p3, nh, mat_name,
                        [(u0, y_bot / uv_scale), (u1, y_bot / uv_scale),
                         (u1, y_top / uv_scale), (u0, y_top / uv_scale)], smooth=True)
    # top cap (clean triangles)
    for i in range(segs):
        a0 = 2.0 * math.pi * i / segs
        a1 = 2.0 * math.pi * (i + 1) / segs
        p0 = (wx, y_top, wz)
        p1 = (wx + r_top * math.cos(a0), y_top, wz + r_top * math.sin(a0))
        p2 = (wx + r_top * math.cos(a1), y_top, wz + r_top * math.sin(a1))
        l0 = mb.w2l(*p0); l1 = mb.w2l(*p1); l2 = mb.w2l(*p2)
        e1 = (l1[0]-l0[0], l1[1]-l0[1], l1[2]-l0[2])
        e2 = (l2[0]-l0[0], l2[1]-l0[1], l2[2]-l0[2])
        cz = e1[0]*e2[1] - e1[1]*e2[0]
        if cz >= 0:
            mb.add_face_w([p0, p1, p2], mat_name, [(0.5, 0.5), (0.0, 0.0), (1.0, 0.0)], smooth=False)
        else:
            mb.add_face_w([p0, p2, p1], mat_name, [(0.5, 0.5), (1.0, 0.0), (0.0, 0.0)], smooth=False)


def emit_tube(mb, p0, p1, radius, mat_name, segs=6, uv_scale=1.5):
    """3D tube between world points p0 and p1 (wx, wy_up, wz_south)."""
    d = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
    L = math.sqrt(d[0] ** 2 + d[1] ** 2 + d[2] ** 2)
    if L < 1e-4:
        return
    ux, uy, uz = d[0] / L, d[1] / L, d[2] / L
    # perpendicular basis in world coords
    if abs(uy) < 0.9:
        # cross (ux,uy,uz) with (0,1,0)
        vx, vy, vz = -uz, 0.0, ux
    else:
        vx, vy, vz = 1.0, 0.0, 0.0
    vl = math.sqrt(vx ** 2 + vy ** 2 + vz ** 2) or 1.0
    vx /= vl; vy /= vl; vz /= vl
    wx_, wy_, wz_ = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
    ring0, ring1 = [], []
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
        ca, sa = math.cos(a), math.sin(a)
        ox = radius * (ca * vx + sa * wx_)
        oy = radius * (ca * vy + sa * wy_)
        oz = radius * (ca * vz + sa * wz_)
        ring0.append((p0[0] + ox, p0[1] + oy, p0[2] + oz))
        ring1.append((p1[0] + ox, p1[1] + oy, p1[2] + oz))
    for i in range(segs):
        j = (i + 1) % segs
        am = 2.0 * math.pi * (i + 0.5) / segs
        ca, sa = math.cos(am), math.sin(am)
        nh = (ca * vx + sa * wx_, ca * vy + sa * wy_, ca * vz + sa * wz_)
        mb.add_quad_dir(ring0[i], ring0[j], ring1[j], ring1[i], nh, mat_name,
                        [(i / segs, 0.0), ((i + 1) / segs, 0.0),
                         ((i + 1) / segs, L / uv_scale), (i / segs, L / uv_scale)], smooth=True)


def item_basis(it):
    cx, cz = float(it["x"]), float(it["z"])
    rad = math.radians(float(it.get("yaw", 0.0)))
    # u_w along L, v_w along W (depth / facing)
    u_w = (math.cos(rad), 0.0, math.sin(rad))
    v_w = (-math.sin(rad), 0.0, math.cos(rad))
    up = (0.0, 1.0, 0.0)
    return cx, cz, u_w, v_w, up


def P_w(cx, cz, u_w, v_w, u, v, y):
    return (cx + u_w[0] * u + v_w[0] * v, y, cz + u_w[2] * u + v_w[2] * v)


def emit_sign_quad(mb, cx, cz, normal_w, yc, w_plate, h_plate, uv_rect, mat_name, v_offset=0.0):
    """Panel facing outward normal_w (nx, 0, nz) at horizontal center offset (cx, cz), elevation yc."""
    nx, nz = normal_w[0], normal_w[2]
    rx, rz = nz, -nx  # viewer right
    hw, hh = 0.5 * w_plate, 0.5 * h_plate
    u0, v0, u1, v1 = uv_rect

    def P(u_r, v_u, s_off=0.0):
        return (cx + rx * u_r + nx * s_off, yc + v_u, cz + rz * u_r + nz * s_off)

    bl = P(-hw, -hh)
    br = P(+hw, -hh)
    tr = P(+hw, +hh)
    tl = P(-hw, +hh)
    mb.add_quad_dir(bl, br, tr, tl, (nx, 0.0, nz), mat_name,
                    [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], smooth=False)


# ==============================================================================
# 1. German Supermarket Shopping Cart Shelter (Einkaufswagenbox)
# ==============================================================================

def build_cart_shelter(mb, it, uv_data, y_ref, y_bot, idx=None):
    cx, cz, u_w, v_w, up = item_basis(it)
    L = float(it["L"])      # 2.5 m along u
    W = float(it["W"])      # 1.35 m along v
    hL, hW = 0.5 * L, 0.5 * W
    steel = "SF_GalvSteelDE"

    # 4 corner vertical galvanized steel posts + buried concrete footings
    post_u = [-hL + 0.10, +hL - 0.10]
    post_v = [-hW + 0.08, +hW - 0.08]
    for pu in post_u:
        for pv in post_v:
            wx = cx + u_w[0] * pu + v_w[0] * pv
            wz = cz + u_w[2] * pu + v_w[2] * pv
            emit_cylinder(mb, wx, wz, y_bot, y_ref + 2.02, 0.030, 0.030, steel, segs=8)
            # Local-ground conformal concrete footing collar (4 top corners each at local ground +2.2 cm, buried below)
            hc = 0.075
            c_pts = []
            for su_ in (-1.0, 1.0):
                for sv_ in (-1.0, 1.0):
                    qx_ = wx + u_w[0] * su_ * hc + v_w[0] * sv_ * hc
                    qz_ = wz + u_w[2] * su_ * hc + v_w[2] * sv_ * hc
                    gy_ = (idx.max_ground_y(qx_, qz_) if idx is not None else y_ref)
                    c_pts.append((qx_, gy_ + 0.022, qz_, gy_))
            yb_c = min(y_bot, min(p[3] for p in c_pts) - 0.25)
            # top quad (flush conformal) + 4 side quads down to yb_c
            t0, t1, t2, t3 = c_pts[0], c_pts[2], c_pts[3], c_pts[1]
            mb.add_quad_dir((t0[0], t0[1], t0[2]), (t1[0], t1[1], t1[2]),
                            (t2[0], t2[1], t2[2]), (t3[0], t3[1], t3[2]),
                            (0.0, 1.0, 0.0), "SF_ConcreteDE",
                            [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)
            for ci_ in range(4):
                a_ = c_pts[ci_]; b_ = c_pts[(ci_ + 1) % 4]
                ab = (a_[0], yb_c, a_[2]); bb = (b_[0], yb_c, b_[2])
                mx_ = 0.5 * (a_[0] + b_[0]) - wx; mz_ = 0.5 * (a_[2] + b_[2]) - wz
                mb.add_quad_dir((a_[0], a_[1], a_[2]), (b_[0], b_[1], b_[2]), bb, ab,
                                (mx_, 0.0, mz_), "SF_ConcreteDE",
                                [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)

    # Side bumper rails (both long sides, 2 heights) + back rail + front lower bumper
    rail_ys = [0.52, 1.06]
    for pv in post_v:
        for ry in rail_ys:
            p0 = P_w(cx, cz, u_w, v_w, -hL + 0.05, pv, y_ref + ry)
            p1 = P_w(cx, cz, u_w, v_w, +hL - 0.05, pv, y_ref + ry)
            emit_tube(mb, p0, p1, 0.022, steel, segs=6)
    # Back wall rails (u = -hL + 0.04)
    for ry in [0.35, 0.72, 1.12]:
        p0 = P_w(cx, cz, u_w, v_w, -hL + 0.04, -hW + 0.06, y_ref + ry)
        p1 = P_w(cx, cz, u_w, v_w, -hL + 0.04, +hW - 0.06, y_ref + ry)
        emit_tube(mb, p0, p1, 0.020, steel, segs=6)
    # Front semicircular cart entry canopy header support posts already at corners; add mid crossbar at front top
    p_fl = P_w(cx, cz, u_w, v_w, +hL - 0.02, -hW + 0.04, y_ref + 1.92)
    p_fr = P_w(cx, cz, u_w, v_w, +hL - 0.02, +hW - 0.04, y_ref + 1.92)
    emit_tube(mb, p_fl, p_fr, 0.024, steel, segs=6)

    # Curved arched roof ribs (3 ribs along u at -0.96, 0.0, +0.96) + 2 longitudinal purlins
    def arch_y(v_norm):
        # v_norm in [-1, 1]; rises from 1.94 m at sides to 2.36 m at ridge
        return y_ref + 2.36 - 0.42 * (v_norm ** 2)

    n_arc = 8
    arc_vs = [(-1.0 + 2.0 * k / n_arc) * (hW - 0.035) for k in range(n_arc + 1)]
    rib_us = [-hL + 0.10, 0.0, +hL - 0.10]
    for ru in rib_us:
        for k in range(n_arc):
            va, vb = arc_vs[k], arc_vs[k + 1]
            pa = P_w(cx, cz, u_w, v_w, ru, va, arch_y(va / (hW - 0.035)))
            pb = P_w(cx, cz, u_w, v_w, ru, vb, arch_y(vb / (hW - 0.035)))
            emit_tube(mb, pa, pb, 0.024, steel, segs=6)
        # horizontal tie beam at eaves
        pe0 = P_w(cx, cz, u_w, v_w, ru, -hW + 0.08, y_ref + 1.92)
        pe1 = P_w(cx, cz, u_w, v_w, ru, +hW - 0.08, y_ref + 1.92)
        emit_tube(mb, pe0, pe1, 0.022, steel, segs=6)

    # Longitudinal purlins (at eaves, mid-slope, ridge) along u
    for pv_norm, pv_abs in [(-1.0, -(hW - 0.035)), (-0.55, -0.55 * (hW - 0.035)), (0.0, 0.0),
                            (0.55, 0.55 * (hW - 0.035)), (1.0, hW - 0.035)]:
        py = arch_y(pv_norm)
        p0 = P_w(cx, cz, u_w, v_w, -hL + 0.04, pv_abs, py)
        p1 = P_w(cx, cz, u_w, v_w, +hL - 0.04, pv_abs, py)
        emit_tube(mb, p0, p1, 0.018, steel, segs=6)

    # Clear curved polycarbonate roof canopy (alphaMode BLEND, doubleSided=True)
    canopy_us = [-hL + 0.02, -hL * 0.33, +hL * 0.33, +hL - 0.02]
    for iu in range(len(canopy_us) - 1):
        ua, ub = canopy_us[iu], canopy_us[iu + 1]
        for k in range(n_arc):
            va, vb = arc_vs[k], arc_vs[k + 1]
            ya = arch_y(va / (hW - 0.035)) + 0.035
            yb = arch_y(vb / (hW - 0.035)) + 0.035
            p0 = P_w(cx, cz, u_w, v_w, ua, va, ya)
            p1 = P_w(cx, cz, u_w, v_w, ub, va, ya)
            p2 = P_w(cx, cz, u_w, v_w, ub, vb, yb)
            p3 = P_w(cx, cz, u_w, v_w, ua, vb, yb)
            # normal points mostly up (+Y)
            nh = (0.0, 1.0, 0.0)
            uu0 = iu / 3.0
            uu1 = (iu + 1) / 3.0
            vv0 = k / float(n_arc)
            vv1 = (k + 1) / float(n_arc)
            mb.add_quad_dir(p0, p1, p2, p3, nh, "SF_PolycarbDE",
                            [(uu0, vv0), (uu1, vv0), (uu1, vv1), (uu0, vv1)], smooth=True)

    # Crisp blue/red EINKAUFSWAGEN header strip on front (+u_w at +hL+0.03) and back (-u_w at -hL-0.03)
    uv_rect = uv_data["cart_uv"][it.get("style", "blue")]
    sign_w, sign_h = 2.04, 0.25
    sign_yc = y_ref + 1.94
    # Slight backing tray plate (aluminum) behind both fronts
    # Front face (+v_w, open long side)
    emit_sign_quad(mb, cx + v_w[0] * (hW - 0.025), cz + v_w[2] * (hW - 0.025),
                   (v_w[0], 0.0, v_w[2]), sign_yc, sign_w, sign_h, uv_rect, "SF_CartAtlasDE")
    # Back face (-v_w)
    emit_sign_quad(mb, cx - v_w[0] * (hW - 0.025), cz - v_w[2] * (hW - 0.025),
                   (-v_w[0], 0.0, -v_w[2]), sign_yc, sign_w, sign_h, uv_rect, "SF_CartAtlasDE")


# ==============================================================================
# 2. Retail & Civic Entry Pylon / Totem Steles
# ==============================================================================

def build_pylon(mb, it, uv_data, y_ref, y_bot):
    cx, cz, u_w, v_w, up = item_basis(it)
    H = float(it.get("H", 4.0))
    panel_key = it.get("panel", "MARKTPLATZ")
    uv_rect = uv_data["pylon_uv"][panel_key]

    # Concrete buried foundation + dark anthracite stepped plinth base (0.84 x 0.34 -> floor 1.0 x 0.45)
    emit_box(mb, (cx, y_ref + 0.04, cz), u_w, v_w, up, 0.43, 0.175, 0.08, "SF_AnthraciteDE", uv_scale=0.9)
    # Brushed aluminum kickplate trim ring
    emit_box(mb, (cx, y_ref + 0.105, cz), u_w, v_w, up, 0.415, 0.168, 0.022, "SF_AluBrushedDE", uv_scale=1.2)
    # Deep buried concrete anchor block (extends to y_bot)
    fh = max(0.10, (y_ref - y_bot) * 0.5)
    emit_box(mb, (cx, y_bot + fh, cz), u_w, v_w, up, 0.36, 0.16, fh, "SF_ConcreteDE", uv_scale=0.8)

    # Main sleek anthracite monolith body (width 0.82, depth 0.24, H - 0.14)
    body_y0 = y_ref + 0.125
    body_y1 = y_ref + H
    body_h = body_y1 - body_y0
    body_yc = 0.5 * (body_y0 + body_y1)
    emit_box(mb, (cx, body_yc, cz), u_w, v_w, up, 0.41, 0.12, 0.5 * body_h, "SF_AnthraciteDE", uv_scale=1.4)

    # Top brushed aluminum cap slab
    emit_box(mb, (cx, body_y1 + 0.025, cz), u_w, v_w, up, 0.42, 0.13, 0.025, "SF_AluBrushedDE", uv_scale=1.2)

    # Side vertical brushed aluminum reveal fins (both left/right edges)
    for su in (-1.0, 1.0):
        px = cx + u_w[0] * (su * 0.415)
        pz = cz + u_w[2] * (su * 0.415)
        emit_box(mb, (px, body_yc, pz), u_w, v_w, up, 0.015, 0.128, 0.5 * body_h, "SF_AluBrushedDE", uv_scale=1.8)

    # Graphic panel on BOTH front (+v_w) and back (-v_w) faces
    # Cell aspect 256:384 = 1:1.5 -> width 0.74 m -> height 1.11 m
    pw, ph = 0.74, 1.11
    py_c = y_ref + H - 0.14 - ph * 0.5
    # Front (+v_w)
    emit_sign_quad(mb, cx + v_w[0] * 0.125, cz + v_w[2] * 0.125,
                   (v_w[0], 0.0, v_w[2]), py_c, pw, ph, uv_rect, "SF_PylonAtlasDE")
    # Back (-v_w)
    emit_sign_quad(mb, cx - v_w[0] * 0.125, cz - v_w[2] * 0.125,
                   (-v_w[0], 0.0, -v_w[2]), py_c, pw, ph, uv_rect, "SF_PylonAtlasDE")

    # Brushed aluminum horizontal spacer louvers below the graphic panel
    louver_y0 = body_y0 + 0.25
    louver_y1 = py_c - ph * 0.5 - 0.14
    n_lv = 4
    for k in range(n_lv):
        ly = louver_y0 + (louver_y1 - louver_y0) * (k + 0.5) / n_lv
        emit_box(mb, (cx, ly, cz), u_w, v_w, up, 0.345, 0.128, 0.014, "SF_AluBrushedDE", uv_scale=1.0)

    # Subtle top architectural header strip (brushed alu bar above graphic)
    emit_box(mb, (cx, y_ref + H - 0.08, cz), u_w, v_w, up, 0.36, 0.126, 0.022, "SF_AluBrushedDE", uv_scale=1.0)


# ==============================================================================
# 3. Civic Flagpoles (Fahnenmasten) with draped vertical cloth banners
# ==============================================================================

def build_flagpole(mb, it, uv_data, y_ref, y_bot, idx=None):
    cx, cz, u_w, v_w, up = item_basis(it)
    H = float(it.get("H", 7.6))
    banner_key = it.get("banner", "BAUNATAL")
    uv_rect = uv_data["flag_uv"][banner_key]
    bd = it.get("banner_dir", [0.0, 1.0])
    bl = math.hypot(bd[0], bd[1]) or 1.0
    dx, dz = bd[0] / bl, bd[1] / bl          # banner projection direction
    tx, tz = -dz, dx                         # banner width direction (perpendicular)

    # Grounded concrete plinth base (0.40x0.40) conformal 3x3 to local ground + buried footing
    g_c = (idx.max_ground_y(cx, cz) if idx is not None else y_ref)
    if idx is not None:
        ppad = {}
        for su in (-1.0, 0.0, 1.0):
            for sv in (-1.0, 0.0, 1.0):
                qx = cx + u_w[0] * su * 0.20 + v_w[0] * sv * 0.20
                qz = cz + u_w[2] * su * 0.20 + v_w[2] * sv * 0.20
                ppad[(su, sv)] = (qx, idx.max_ground_y(qx, qz) + 0.022, qz)
        yc_bot = min(y_bot, min(p[1] for p in ppad.values()) - 0.95)
        for su0, su1 in ((-1.0, 0.0), (0.0, 1.0)):
            for sv0, sv1 in ((-1.0, 0.0), (0.0, 1.0)):
                mb.add_quad_dir(ppad[(su0, sv0)], ppad[(su1, sv0)], ppad[(su1, sv1)], ppad[(su0, sv1)],
                                (0.0, 1.0, 0.0), "SF_ConcreteDE",
                                [(0.0, 0.0), (0.5, 0.0), (0.5, 0.5), (0.0, 0.5)], smooth=False)
        ring = [(-1.0, -1.0), (1.0, -1.0), (1.0, 1.0), (-1.0, 1.0)]
        for ci in range(4):
            a_ = ppad[ring[ci]]; b_ = ppad[ring[(ci + 1) % 4]]
            ab = (a_[0], yc_bot, a_[2]); bb = (b_[0], yc_bot, b_[2])
            mx_ = 0.5 * (a_[0] + b_[0]) - cx; mz_ = 0.5 * (a_[2] + b_[2]) - cz
            mb.add_quad_dir(a_, b_, bb, ab, (mx_, 0.0, mz_), "SF_ConcreteDE",
                            [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)
    else:
        yc_top = g_c + 0.022
        yc_bot = min(y_bot, g_c - 0.95)
        emit_box(mb, (cx, 0.5 * (yc_top + yc_bot), cz), u_w, v_w, up, 0.20, 0.20, 0.5 * (yc_top - yc_bot), "SF_ConcreteDE", uv_scale=0.7)
    yp_ref = y_ref
    # Brushed aluminum collar + tapered flagpole mast up to H
    emit_cylinder(mb, cx, cz, yp_ref + 0.15, yp_ref + 0.30, 0.095, 0.072, "SF_AluBrushedDE", segs=12)
    emit_cylinder(mb, cx, cz, yp_ref + 0.28, yp_ref + H, 0.056, 0.036, "SF_AluBrushedDE", segs=10, uv_scale=2.0)
    # Gold/brass finial ball on top (use SF_BrassDE)
    emit_cylinder(mb, cx, cz, yp_ref + H - 0.01, yp_ref + H + 0.10, 0.068, 0.055, "SF_BrassDE", segs=10)
    emit_cylinder(mb, cx, cz, yp_ref + H + 0.09, yp_ref + H + 0.16, 0.052, 0.012, "SF_BrassDE", segs=8)
    # Two outrigger arms holding the upper edge of the vertical banner (proj 1.06m, width 1.25m)
    proj = 1.06
    ban_w = 1.24
    y_top_arm = yp_ref + H - 0.36
    y_bot_arm = yp_ref + H - 1.92
    for ay in (y_top_arm, y_bot_arm):
        # horizontal arm along (dx, dz)
        p0 = (cx + dx * 0.04, ay, cz + dz * 0.04)
        p1 = (cx + dx * proj, ay, cz + dz * proj)
        emit_tube(mb, p0, p1, 0.018, "SF_AluBrushedDE", segs=6)
        # small perpendicular spreader bar at tip
        q0 = (cx + dx * (proj - 0.02) - tx * 0.3, ay, cz + dz * (proj - 0.02) - tz * 0.3)
        q1 = (cx + dx * (proj - 0.02) + tx * 0.3, ay, cz + dz * (proj - 0.02) + tz * 0.3)
        emit_tube(mb, q0, q1, 0.014, "SF_AluBrushedDE", segs=6)

    # Draped cloth banner grid (4 cols across width x 6 rows down height) with gentle wave
    nu, nv = 4, 6
    u0, v0, u1, v1 = uv_rect
    y_b_top = y_top_arm - 0.02
    y_b_bot = y_bot_arm + 0.04
    grid = []
    for j in range(nv + 1):
        fv = j / float(nv)  # 0 top -> 1 bottom
        yy = y_b_top + (y_b_bot - y_b_top) * fv
        row = []
        for i in range(nu + 1):
            fu = i / float(nu)  # 0 inner -> 1 outer
            # banner spans proj from 0.08 to 0.08 + 0.96, centered along (tx,tz)
            s_dir = 0.08 + 0.94 * fu
            sa = (fu - 0.5) * ban_w
            # subtle cloth drape wave (larger away from top attachment)
            drape = 0.045 * math.sin(fv * math.pi * 1.15) * math.sin(fu * math.pi) + 0.025 * math.sin(fu * math.pi * 2.2) * fv
            px = cx + dx * s_dir + tx * sa
            pz = cz + dz * s_dir + tz * sa
            row.append((px, yy, pz, fu, 1.0 - fv))
        grid.append(row)

    # Note: normal roughly along (tx, 0, tz) or (-tx, 0, -tz); doubleSided=True so orientation safe
    for j in range(nv):
        for i in range(nu):
            p00 = grid[j][i]
            p10 = grid[j][i + 1]
            p11 = grid[j + 1][i + 1]
            p01 = grid[j + 1][i]
            q0 = (p00[0], p00[1], p00[2])
            q1 = (p10[0], p10[1], p10[2])
            q2 = (p11[0], p11[1], p11[2])
            q3 = (p01[0], p01[1], p01[2])
            # UV: along column fu maps u0->u1; row fv=0(top) maps v1, fv=1(bot) maps v0
            uu0 = u0 + (u1 - u0) * (i / float(nu))
            uu1 = u0 + (u1 - u0) * ((i + 1) / float(nu))
            vv_top = v1 - (v1 - v0) * (j / float(nv))
            vv_bot = v1 - (v1 - v0) * ((j + 1) / float(nv))
            # p00 is top-left, p10 top-right, p11 bot-right, p01 bot-left
            # add_quad_dir expects p0(bot-left), p1(bot-right), p2(top-right), p3(top-left) or consistent UV
            mb.add_quad_dir(q3, q2, q1, q0, (tx, 0.0, tz), "SF_FlagAtlasDE",
                            [(uu0, vv_bot), (uu1, vv_bot), (uu1, vv_top), (uu0, vv_top)], smooth=True)


# ==============================================================================
# 4. Architectural Plaza Light Column
# ==============================================================================

def build_light_column(mb, it, uv_data, y_ref, y_bot):
    cx, cz, u_w, v_w, up = item_basis(it)
    H = float(it.get("H", 4.7))

    # Deep buried footing + flush brushed aluminum base collar
    fh = max(0.12, (y_ref - y_bot) * 0.5)
    emit_box(mb, (cx, y_bot + fh, cz), u_w, v_w, up, 0.16, 0.16, fh, "SF_ConcreteDE", uv_scale=0.8)
    emit_cylinder(mb, cx, cz, y_ref, y_ref + 0.08, 0.17, 0.15, "SF_AluBrushedDE", segs=8)
    emit_cylinder(mb, cx, cz, y_ref + 0.08, y_ref + 0.16, 0.14, 0.11, "SF_AluBrushedDE", segs=8)

    # Octagonal dark anthracite column shaft up to lantern base
    lan_y0 = y_ref + H - 0.95
    lan_y1 = y_ref + H - 0.14
    emit_cylinder(mb, cx, cz, y_ref + 0.14, lan_y0 + 0.12, 0.095, 0.088, "SF_AnthraciteDE", segs=8, uv_scale=1.6)
    # Decorative collar ring below lantern
    emit_cylinder(mb, cx, cz, lan_y0 + 0.08, lan_y0 + 0.16, 0.135, 0.135, "SF_AluBrushedDE", segs=8)

    # Frosted vertical architectural lantern core (0.24x0.24, H 0.66)
    lan_yc = 0.5 * (lan_y0 + 0.14 + lan_y1)
    lan_h = (lan_y1 - lan_y0 - 0.14)
    emit_box(mb, (cx, lan_yc, cz), u_w, v_w, up, 0.095, 0.095, 0.5 * lan_h, "SF_AnthraciteDE", uv_scale=1.0)
    # 4 frosted light lens panels (SF_LightLensDE, emissiveFactor=[0,0,0]) slightly proud on 4 sides
    lens_uv = [0.0, 0.0, 1.0, 1.0]
    for nx, nz in ((u_w[0], u_w[2]), (-u_w[0], -u_w[2]), (v_w[0], v_w[2]), (-v_w[0], -v_w[2])):
        # perpendicular tangent for lens panel
        if abs(nx) > 0.5:
            off = 0.102 * (1.0 if nx > 0 else -1.0)
            cx_l, cz_l = cx + u_w[0] * off, cz + u_w[2] * off
            w_l = 0.145
        else:
            off = 0.102 * (1.0 if nz > 0 else -1.0)
            cx_l, cz_l = cx + v_w[0] * off, cz + v_w[2] * off
            w_l = 0.145
        emit_sign_quad(mb, cx_l, cz_l, (nx, 0.0, nz), lan_yc, w_l, lan_h - 0.06, lens_uv, "SF_LightLensDE")
    # 4 slim vertical corner mullions around lantern
    for su in (-1.0, 1.0):
        for sv in (-1.0, 1.0):
            mx = cx + u_w[0] * (su * 0.105) + v_w[0] * (sv * 0.105)
            mz = cz + u_w[2] * (su * 0.105) + v_w[2] * (sv * 0.105)
            emit_box(mb, (mx, lan_yc, mz), u_w, v_w, up, 0.022, 0.022, 0.5 * lan_h + 0.02, "SF_AluBrushedDE", uv_scale=1.0)

    # Top brushed aluminum lantern cap + vent finial
    emit_box(mb, (cx, lan_y1 + 0.04, cz), u_w, v_w, up, 0.14, 0.14, 0.045, "SF_AluBrushedDE", uv_scale=1.2)
    emit_box(mb, (cx, lan_y1 + 0.14, cz), u_w, v_w, up, 0.095, 0.095, 0.065, "SF_AnthraciteDE", uv_scale=1.0)
    emit_cylinder(mb, cx, cz, lan_y1 + 0.20, y_ref + H, 0.045, 0.015, "SF_AluBrushedDE", segs=8)


# ==============================================================================
# 5. Terrace Cafe Parasol Umbrella
# ==============================================================================

def build_parasol(mb, it, uv_data, y_ref, y_bot):
    cx, cz, u_w, v_w, up = item_basis(it)

    # Deep buried concrete footing + heavy anthracite pedestal base (0.56x0.56)
    emit_box(mb, (cx, y_ref + 0.06, cz), u_w, v_w, up, 0.28, 0.28, 0.075, "SF_AnthraciteDE", uv_scale=1.0)
    emit_box(mb, (cx, y_ref + 0.145, cz), u_w, v_w, up, 0.24, 0.24, 0.018, "SF_AluBrushedDE", uv_scale=1.0)
    fh = max(0.15, (y_ref - y_bot) * 0.5 + 0.05)
    emit_box(mb, (cx, y_bot + fh, cz), u_w, v_w, up, 0.20, 0.20, fh, "SF_AnthraciteDE", uv_scale=1.0)

    # Center aluminum pole to 2.56 m + hub collar
    pole_top = y_ref + 2.56
    emit_cylinder(mb, cx, cz, y_ref + 0.14, pole_top, 0.028, 0.025, "SF_AluBrushedDE", segs=8)
    emit_cylinder(mb, cx, cz, y_ref + 2.48, y_ref + 2.64, 0.042, 0.032, "SF_AnthraciteDE", segs=8)

    # 8-rib sloped octagonal canopy: ridge at y_ref+2.60 (r=0.06), rim at y_ref+2.14 (r=1.02), valance skirt down to y_ref+1.98
    n_ribs = 8
    r_rim = 1.02
    y_rim = y_ref + 2.14
    y_skirt = y_ref + 1.97
    y_apex = y_ref + 2.60
    par_uv = [0.0, 0.0, 1.0, 1.0]

    # Ribs + canopy triangles + valance
    for i in range(n_ribs):
        a0 = 2.0 * math.pi * i / n_ribs + math.radians(22.5)
        a1 = 2.0 * math.pi * (i + 1) / n_ribs + math.radians(22.5)
        c0, s0 = math.cos(a0), math.sin(a0)
        c1, s1 = math.cos(a1), math.sin(a1)
        apex = (cx, y_apex, cz)
        rim0 = (cx + r_rim * c0, y_rim, cz + r_rim * s0)
        rim1 = (cx + r_rim * c1, y_rim, cz + r_rim * s1)
        sk0 = (cx + r_rim * c0, y_skirt, cz + r_rim * s0)
        sk1 = (cx + r_rim * c1, y_skirt, cz + r_rim * s1)
        am = 0.5 * (a0 + a1)
        # canopy triangle (as quad with degenerate apex? better add_face_w tri with outward-up normal)
        # Use add_quad_dir with apex twice? That yields a degenerate quad. Build clean triangle via normal check:
        nh = (math.cos(am) * 0.55, 0.83, math.sin(am) * 0.55)
        # emit triangle apex-rim1-rim0
        # compute winding in Blender local via helper
        p_a, p_b, p_c = apex, rim1, rim0
        lp = [mb.w2l(*p_a), mb.w2l(*p_b), mb.w2l(*p_c)]
        lh = (nh[0], -nh[2], nh[1])
        e1 = (lp[1][0] - lp[0][0], lp[1][1] - lp[0][1], lp[1][2] - lp[0][2])
        e2 = (lp[2][0] - lp[0][0], lp[2][1] - lp[0][1], lp[2][2] - lp[0][2])
        crx = e1[1] * e2[2] - e1[2] * e2[1]
        cry = e1[2] * e2[0] - e1[0] * e2[2]
        crz = e1[0] * e2[1] - e1[1] * e2[0]
        if crx * lh[0] + cry * lh[1] + crz * lh[2] >= 0:
            tri_pts = [p_a, p_b, p_c]
            tri_uvs = [(0.5, 1.0), (i / float(n_ribs), 0.0), ((i + 1) / float(n_ribs), 0.0)]
        else:
            tri_pts = [p_a, p_c, p_b]
            tri_uvs = [(0.5, 1.0), ((i + 1) / float(n_ribs), 0.0), (i / float(n_ribs), 0.0)]
        mb.add_face_w(tri_pts, "SF_ParasolFabricDE", tri_uvs, smooth=True)
        # Valance skirt quad from rim0/rim1 down to sk0/sk1
        nh_v = (math.cos(am), 0.0, math.sin(am))
        mb.add_quad_dir(sk0, sk1, rim1, rim0, nh_v, "SF_ParasolFabricDE",
                        [(i / float(n_ribs), 0.0), ((i + 1) / float(n_ribs), 0.0),
                         ((i + 1) / float(n_ribs), 0.18), (i / float(n_ribs), 0.18)], smooth=False)
        # Structural rib tube from apex hub to rim
        r_mid = 0.52
        mid = (cx + r_mid * math.cos(am), y_ref + 2.34, cz + r_mid * math.sin(am))
        emit_tube(mb, (cx, y_ref + 2.46, cz), (cx + r_mid * c0, y_ref + 2.36, cz + r_mid * s0), 0.010, "SF_AluBrushedDE", segs=5)
        emit_tube(mb, (cx + r_mid * c0, y_ref + 2.36, cz + r_mid * s0), rim0, 0.010, "SF_AluBrushedDE", segs=5)


# ==============================================================================
# 6. Low Timber Planter (oiled larch slats + clipped greenery bed)
# ==============================================================================

def build_planter(mb, it, uv_data, y_ref, y_bot, idx=None):
    cx, cz, u_w, v_w, up = item_basis(it)
    L = float(it["L"])   # 1.4 m
    W = float(it["W"])   # 0.6 m
    hL, hW = 0.5 * L, 0.5 * W

    # Conformal buried concrete base pad (flush +2.2 cm to local ground, skirt to y_bot)
    def planter_pt(su, sv):
        return cx + u_w[0] * su * (hL - 0.06) + v_w[0] * sv * (hW - 0.06), \
               cz + u_w[2] * su * (hL - 0.06) + v_w[2] * sv * (hW - 0.06)

    if idx is not None:
        pad = {}
        for su in (-1.0, 0.0, 1.0):
            for sv in (-1.0, 0.0, 1.0):
                qx, qz = planter_pt(su, sv)
                pad[(su, sv)] = (qx, idx.max_ground_y(qx, qz) + 0.022, qz)
        pb = min(y_bot, min(p[1] for p in pad.values()) - 0.60)
        for su0, su1 in ((-1.0, 0.0), (0.0, 1.0)):
            for sv0, sv1 in ((-1.0, 0.0), (0.0, 1.0)):
                ua, ub = 0.5 * (su0 + 1.0) * (hL - 0.06), 0.5 * (su1 + 1.0) * (hL - 0.06)
                va, vb = 0.5 * (sv0 + 1.0) * (hW - 0.06), 0.5 * (sv1 + 1.0) * (hW - 0.06)
                mb.add_quad_dir(pad[(su0, sv0)], pad[(su1, sv0)], pad[(su1, sv1)], pad[(su0, sv1)],
                                (0.0, 1.0, 0.0), "SF_ConcreteDE",
                                [(ua, va), (ub, va), (ub, vb), (ua, vb)], smooth=False)
        ring = [(-1.0, -1.0), (1.0, -1.0), (1.0, 1.0), (-1.0, 1.0)]
        for ci in range(4):
            a = pad[ring[ci]]; b = pad[ring[(ci + 1) % 4]]
            a_b = (a[0], pb, a[2]); b_b = (b[0], pb, b[2])
            mx_, mz_ = 0.5 * (a[0] + b[0]) - cx, 0.5 * (a[2] + b[2]) - cz
            mb.add_quad_dir(a, b, b_b, a_b, (mx_, 0.0, mz_), "SF_ConcreteDE",
                            [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)
        y_base = max(p[1] for p in pad.values())
    else:
        fh = max(0.15, (y_ref - y_bot) * 0.5 + 0.05)
        emit_box(mb, (cx, y_bot + fh, cz), u_w, v_w, up, hL - 0.08, hW - 0.08, fh, "SF_ConcreteDE", uv_scale=0.8)
        y_base = y_ref + 0.022
    y_ref = y_base

    # 3 horizontal oiled larch timber planter courses (strictly inside L x W)
    slat_h = 0.155
    st = 0.028
    for k in range(3):
        yc = y_ref + 0.09 + k * 0.18
        emit_box(mb, (cx + v_w[0] * (hW - st), yc, cz + v_w[2] * (hW - st)), u_w, v_w, up, hL - st, st, 0.5 * slat_h, "SF_TimberDE", uv_scale=1.2)
        emit_box(mb, (cx - v_w[0] * (hW - st), yc, cz - v_w[2] * (hW - st)), u_w, v_w, up, hL - st, st, 0.5 * slat_h, "SF_TimberDE", uv_scale=1.2)
        emit_box(mb, (cx + u_w[0] * (hL - st), yc, cz + u_w[2] * (hL - st)), u_w, v_w, up, st, hW - 2 * st, 0.5 * slat_h, "SF_TimberDE", uv_scale=1.2)
        emit_box(mb, (cx - u_w[0] * (hL - st), yc, cz - u_w[2] * (hL - st)), u_w, v_w, up, st, hW - 2 * st, 0.5 * slat_h, "SF_TimberDE", uv_scale=1.2)

    # Dark anthracite corner metal posts + brushed aluminum top coping rail (flush inside L x W)
    cp = 0.036
    for su in (-1.0, 1.0):
        for sv in (-1.0, 1.0):
            px = cx + u_w[0] * (su * (hL - cp)) + v_w[0] * (sv * (hW - cp))
            pz = cz + u_w[2] * (su * (hL - cp)) + v_w[2] * (sv * (hW - cp))
            emit_box(mb, (px, y_ref + 0.27, pz), u_w, v_w, up, cp, cp, 0.27, "SF_AnthraciteDE", uv_scale=1.0)
    # Slim top aluminum trim frame (4 rails flush inside L x W)
    yt = y_ref + 0.555
    rt = 0.030
    emit_box(mb, (cx + v_w[0] * (hW - rt), yt, cz + v_w[2] * (hW - rt)), u_w, v_w, up, hL, rt, 0.018, "SF_AluBrushedDE", uv_scale=1.0)
    emit_box(mb, (cx - v_w[0] * (hW - rt), yt, cz - v_w[2] * (hW - rt)), u_w, v_w, up, hL, rt, 0.018, "SF_AluBrushedDE", uv_scale=1.0)
    emit_box(mb, (cx + u_w[0] * (hL - rt), yt, cz + u_w[2] * (hL - rt)), u_w, v_w, up, rt, hW - 2 * rt, 0.018, "SF_AluBrushedDE", uv_scale=1.0)
    emit_box(mb, (cx - u_w[0] * (hL - rt), yt, cz - u_w[2] * (hL - rt)), u_w, v_w, up, rt, hW - 2 * rt, 0.018, "SF_AluBrushedDE", uv_scale=1.0)

    # Dark soil/lava substrate bed at y_ref + 0.47
    emit_box(mb, (cx, y_ref + 0.47, cz), u_w, v_w, up, hL - 0.04, hW - 0.04, 0.025, "SF_SoilDE", uv_scale=1.0)

    # Clipped evergreen boxwood cushions as alpha-MASK foliage cards (# <= 3 layers, 0 opaque box cores!)
    # Crossed upright + one tilted cap card per cushion; rooted down to soil/buried base.
    soil_y = y_ref + 0.495
    for su in (-0.38, 0.0, 0.38):
        bx = cx + u_w[0] * su
        bz = cz + u_w[2] * su
        cush_h = 0.20
        cw_half = 0.185
        # upright card along L
        mb.add_quad_dir(
            (bx - u_w[0] * cw_half, soil_y - 0.04, bz - u_w[2] * cw_half),
            (bx + u_w[0] * cw_half, soil_y - 0.04, bz + u_w[2] * cw_half),
            (bx + u_w[0] * cw_half, soil_y + cush_h, bz + u_w[2] * cw_half),
            (bx - u_w[0] * cw_half, soil_y + cush_h, bz - u_w[2] * cw_half),
            (v_w[0], 0.0, v_w[2]), "SF_PlanterGreensMaskDE",
            [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)
        # upright card along W
        mb.add_quad_dir(
            (bx - v_w[0] * cw_half, soil_y - 0.04, bz - v_w[2] * cw_half),
            (bx + v_w[0] * cw_half, soil_y - 0.04, bz + v_w[2] * cw_half),
            (bx + v_w[0] * cw_half, soil_y + cush_h, bz + v_w[2] * cw_half),
            (bx - v_w[0] * cw_half, soil_y + cush_h, bz - v_w[2] * cw_half),
            (u_w[0], 0.0, u_w[2]), "SF_PlanterGreensMaskDE",
            [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)
        # tilted cap card
        mb.add_quad_dir(
            (bx - cw_half, soil_y + cush_h - 0.05, bz - cw_half),
            (bx + cw_half, soil_y + cush_h - 0.05, bz - cw_half),
            (bx + cw_half, soil_y + cush_h + 0.03, bz + cw_half),
            (bx - cw_half, soil_y + cush_h + 0.03, bz + cw_half),
            (0.0, 1.0, 0.0), "SF_PlanterGreensMaskDE",
            [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)


# ==============================================================================
# 7. EV Charging Station (Ladesaeule) + green EV bay + steel hoop bollards
# ==============================================================================

def build_ev_station(mb, it, uv_data, y_ref, y_bot, idx=None):
    cx, cz, u_w, v_w, up = item_basis(it)
    L = float(it["L"])
    W = float(it["W"])

    # 1. Green-marked EV parking bay ground decal conformal to local ground (+2.2 cm, 3x3 grid)
    bay_w = min(L, W) - 0.08
    bay_d = min(L, W) - 0.08
    def bay_pt(su, sv):
        return (cx + u_w[0] * su * 0.5 * bay_w + v_w[0] * sv * 0.5 * bay_d,
                cz + u_w[2] * su * 0.5 * bay_w + v_w[2] * sv * 0.5 * bay_d)

    if idx is not None:
        bpad = {}
        for su in (-1.0, 0.0, 1.0):
            for sv in (-1.0, 0.0, 1.0):
                qx, qz = bay_pt(su, sv)
                bpad[(su, sv)] = (qx, idx.max_ground_y(qx, qz) + 0.022, qz)
        uv_bay = uv_data["misc_uv"]["ev_bay"]
        u0, v0, u1, v1 = uv_bay
        for su0, su1 in ((-1.0, 0.0), (0.0, 1.0)):
            for sv0, sv1 in ((-1.0, 0.0), (0.0, 1.0)):
                uua = u0 + (u1 - u0) * 0.5 * (su0 + 1.0); uub = u0 + (u1 - u0) * 0.5 * (su1 + 1.0)
                vva = v0 + (v1 - v0) * 0.5 * (sv0 + 1.0); vvb = v0 + (v1 - v0) * 0.5 * (sv1 + 1.0)
                mb.add_quad_dir(bpad[(su0, sv0)], bpad[(su1, sv0)], bpad[(su1, sv1)], bpad[(su0, sv1)],
                                (0.0, 1.0, 0.0), "SF_EvBayDE",
                                [(uua, vva), (uub, vva), (uub, vvb), (uua, vvb)])
        y_top = min(p[1] for p in bpad.values())
    else:
        y_top = y_ref + 0.022
        x0 = cx - u_w[0] * (0.5 * bay_w) - v_w[0] * (0.5 * bay_d)
        z0 = cz - u_w[2] * (0.5 * bay_w) - v_w[2] * (0.5 * bay_d)
        ex_u = (u_w[0] * bay_w, 0.0, u_w[2] * bay_w)
        ex_v = (v_w[0] * bay_d, 0.0, v_w[2] * bay_d)
        c00 = (x0, y_top, z0)
        c10 = (x0 + ex_u[0], y_top, z0 + ex_u[2])
        c11 = (x0 + ex_u[0] + ex_v[0], y_top, z0 + ex_u[2] + ex_v[2])
        c01 = (x0 + ex_v[0], y_top, z0 + ex_v[2])
        uv_bay = uv_data["misc_uv"]["ev_bay"]
        mb.add_quad_dir(c00, c10, c11, c01, (0.0, 1.0, 0.0), "SF_EvBayDE",
                        [(uv_bay[0], uv_bay[1]), (uv_bay[2], uv_bay[1]),
                         (uv_bay[2], uv_bay[3]), (uv_bay[0], uv_bay[3])])
    # Thin dark concrete curb edge/skirt buried down for grounding robustness
    emit_box(mb, (cx, 0.5 * (y_bot + y_top - 0.01), cz), u_w, v_w, up,
             0.5 * bay_w - 0.03, 0.5 * bay_d - 0.03, 0.5 * (y_top - 0.01 - y_bot), "SF_ConcreteDE", uv_scale=1.0)

    # 2. Central charging stele (Ladesaeule): 0.42 m wide (along v? face along u?) faces +v_w and -v_w
    # Stele footprint inside bay: width 0.42 along u_w, depth 0.24 along v_w, shifted back slightly (-0.18 v)
    st_cx = cx - v_w[0] * 0.12
    st_cz = cz - v_w[2] * 0.12
    ys = (idx.max_ground_y(st_cx, st_cz) if idx is not None else y_ref)
    stele_h = 1.72
    if idx is not None:
        # conformal 3x3 concrete pedestal pad (top at local ground +2.2 cm) with buried skirt
        epad = {}
        for su in (-1.0, 0.0, 1.0):
            for sv in (-1.0, 0.0, 1.0):
                qx = st_cx + u_w[0] * su * 0.20 + v_w[0] * sv * 0.14
                qz = st_cz + u_w[2] * su * 0.20 + v_w[2] * sv * 0.14
                epad[(su, sv)] = (qx, idx.max_ground_y(qx, qz) + 0.022, qz)
        eb = min(y_bot, min(p[1] for p in epad.values()) - 0.30)
        for su0, su1 in ((-1.0, 0.0), (0.0, 1.0)):
            for sv0, sv1 in ((-1.0, 0.0), (0.0, 1.0)):
                mb.add_quad_dir(epad[(su0, sv0)], epad[(su1, sv0)], epad[(su1, sv1)], epad[(su0, sv1)],
                                (0.0, 1.0, 0.0), "SF_ConcreteDE",
                                [(0.0, 0.0), (0.5, 0.0), (0.5, 0.5), (0.0, 0.5)], smooth=False)
        ring = [(-1.0, -1.0), (1.0, -1.0), (1.0, 1.0), (-1.0, 1.0)]
        for ci in range(4):
            a_ = epad[ring[ci]]; b_ = epad[ring[(ci + 1) % 4]]
            ab = (a_[0], eb, a_[2]); bb = (b_[0], eb, b_[2])
            mx_ = 0.5 * (a_[0] + b_[0]) - st_cx; mz_ = 0.5 * (a_[2] + b_[2]) - st_cz
            mb.add_quad_dir(a_, b_, bb, ab, (mx_, 0.0, mz_), "SF_ConcreteDE",
                            [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)
        ys_ped = max(p[1] for p in epad.values())
    else:
        ys_ped = ys + 0.04
        emit_box(mb, (st_cx, 0.5 * (y_bot + ys_ped), st_cz), u_w, v_w, up, 0.20, 0.14, 0.5 * (ys_ped - y_bot), "SF_ConcreteDE", uv_scale=0.8)
    # main dark anthracite cabinet
    y_b0 = max(ys + 0.10, ys_ped + 0.005) if idx is not None else ys + 0.10
    y_b1 = ys + stele_h
    if idx is not None:
        # dark anthracite recessed plinth filler closing any slope gap between conformal pad and flat cabinet base
        ring = [(-1.0, -1.0), (1.0, -1.0), (1.0, 1.0), (-1.0, 1.0)]
        for ci in range(4):
            a_ = epad[ring[ci]]; b_ = epad[ring[(ci + 1) % 4]]
            at = (a_[0], y_b0, a_[2]); bt = (b_[0], y_b0, b_[2])
            mx_ = 0.5 * (a_[0] + b_[0]) - st_cx; mz_ = 0.5 * (a_[2] + b_[2]) - st_cz
            mb.add_quad_dir(a_, b_, bt, at, (mx_, 0.0, mz_), "SF_AnthraciteDE",
                            [(0.0, 0.0), (1.0, 0.0), (1.0, 0.25), (0.0, 0.25)], smooth=False)
    emit_box(mb, (st_cx, 0.5 * (y_b0 + y_b1), st_cz), u_w, v_w, up, 0.20, 0.115, 0.5 * (y_b1 - y_b0), "SF_AnthraciteDE", uv_scale=1.2)
    # green top weather hood + brushed alu cap
    emit_box(mb, (st_cx, y_b1 + 0.03, st_cz), u_w, v_w, up, 0.215, 0.13, 0.032, "SF_EVGreenPaintDE", uv_scale=1.0)
    emit_box(mb, (st_cx, y_b1 + 0.074, st_cz), u_w, v_w, up, 0.21, 0.125, 0.014, "SF_AluBrushedDE", uv_scale=1.0)
    # brushed aluminum side trims
    for su in (-1.0, 1.0):
        px = st_cx + u_w[0] * (su * 0.205)
        pz = st_cz + u_w[2] * (su * 0.205)
        emit_box(mb, (px, 0.5 * (y_b0 + y_b1), pz), u_w, v_w, up, 0.012, 0.12, 0.5 * (y_b1 - y_b0), "SF_AluBrushedDE", uv_scale=1.4)

    # Crisp EV panel faces on both front (+v_w) and back (-v_w)
    # sf_ev_panel.png is 256x512 = 1:2 aspect -> w=0.34, h=0.68
    pw, ph = 0.34, 0.68
    py_c = ys + 0.94
    uv_p = uv_data["misc_uv"]["ev_panel"]
    emit_sign_quad(mb, st_cx + v_w[0] * 0.118, st_cz + v_w[2] * 0.118, (v_w[0], 0.0, v_w[2]), py_c, pw, ph, uv_p, "SF_EvPanelDE")
    emit_sign_quad(mb, st_cx - v_w[0] * 0.118, st_cz - v_w[2] * 0.118, (-v_w[0], 0.0, -v_w[2]), py_c, pw, ph, uv_p, "SF_EvPanelDE")

    # Charging cable holster arm + coiled hose loop on right side (+u_w)
    emit_box(mb, (st_cx + u_w[0] * 0.24, ys + 1.02, st_cz + u_w[2] * 0.24), u_w, v_w, up, 0.045, 0.032, 0.045, "SF_AnthraciteDE", uv_scale=1.0)
    hx = st_cx + u_w[0] * 0.24
    hz = st_cz + u_w[2] * 0.24
    # 4-point cable loop drooping down to ys+0.56
    cpts = [
        (hx, ys + 1.00, hz),
        (hx + u_w[0] * 0.07, ys + 0.72, hz + u_w[2] * 0.07),
        (hx + u_w[0] * 0.02, ys + 0.46, hz + u_w[2] * 0.02),
        (hx - u_w[0] * 0.04, ys + 0.74, hz - u_w[2] * 0.04),
        (hx - u_w[0] * 0.02, ys + 1.00, hz - u_w[2] * 0.02),
    ]
    for k in range(len(cpts) - 1):
        emit_tube(mb, cpts[k], cpts[k + 1], 0.016, "SF_AnthraciteDE", segs=6)

    # 3. Protective galvanized steel hoop bollards (2 hoops, front & rear of bay)
    hoop_r = 0.030
    hoop_w = 0.54   # span along u_w
    hoop_h = 0.68
    for sv in (-0.48, +0.48):
        # shift hoops along v_w to stay inside item footprint
        slab_v = sv * (min(L, W) - 0.2)
        hcx = cx + v_w[0] * slab_v
        hcz = cz + v_w[2] * slab_v
        yh = (idx.max_ground_y(hcx, hcz) if idx is not None else y_ref)
        p_l_bot = (hcx - u_w[0] * (0.5 * hoop_w - hoop_r), y_bot, hcz - u_w[2] * (0.5 * hoop_w - hoop_r))
        p_l_top = (hcx - u_w[0] * (0.5 * hoop_w - hoop_r), yh + hoop_h, hcz - u_w[2] * (0.5 * hoop_w - hoop_r))
        p_r_top = (hcx + u_w[0] * (0.5 * hoop_w - hoop_r), yh + hoop_h, hcz + u_w[2] * (0.5 * hoop_w - hoop_r))
        p_r_bot = (hcx + u_w[0] * (0.5 * hoop_w - hoop_r), y_bot, hcz + u_w[2] * (0.5 * hoop_w - hoop_r))
        # left leg, top bar, right leg (buried -0.95m)
        emit_tube(mb, p_l_bot, p_l_top, hoop_r, "SF_GalvSteelDE", segs=6)
        emit_tube(mb, p_l_top, p_r_top, hoop_r, "SF_GalvSteelDE", segs=6)
        emit_tube(mb, p_r_bot, p_r_top, hoop_r, "SF_GalvSteelDE", segs=6)
        # small green reflective band sleeves near top bar
        for su in (-1.0, 1.0):
            bx = hcx + u_w[0] * (su * (0.5 * hoop_w - hoop_r))
            bz = hcz + u_w[2] * (su * (0.5 * hoop_w - hoop_r))
            emit_cylinder(mb, bx, bz, yh + 0.84, yh + 0.93, 0.039, 0.039, "SF_EVGreenPaintDE", segs=8)


# ==============================================================================
# Pre-export Hard-Gate Audit
# ==============================================================================

def run_pre_audit(mb, idx, mask, rc_bldg):
    wx = np.array([mb.ax + v[0] for v in mb.verts], dtype=np.float64)
    wy = np.array([mb.ay + v[2] for v in mb.verts], dtype=np.float64)
    wz = np.array([mb.az - v[1] for v in mb.verts], dtype=np.float64)
    n = len(wx)
    out_mask = sum(1 for k in range(n) if not mask.contains(wx[k], wz[k]))
    tha57 = int(np.sum((wx >= 720.0) & (wx <= 880.0) & (wz >= 130.0) & (wz <= 240.0)))
    zob_hits = int(np.sum((wx >= 545.0) & (wx <= 705.0) & (wz >= -75.0) & (wz <= 75.0)))
    xz = np.round(np.column_stack([wx, wz]), 3)
    uniq, inv = np.unique(xz, axis=0, return_inverse=True)
    ROAD_MATS = (0, 1, 10, 13)  # GM_ASPHALT, GM_CONCRETE, GM_ASPHALT_OLD, GM_CYCLE

    def _hits(qx, qz):
        return [m for m, _y, _t in idx.hits_at(qx, qz, eps=1e-4)]

    u_asph = np.zeros(len(uniq), dtype=bool)
    u_pad50 = np.zeros(len(uniq), dtype=bool)
    u_empty = np.zeros(len(uniq), dtype=bool)
    for i, (qx, qz) in enumerate(uniq):
        qx, qz = float(qx), float(qz)
        ms = _hits(qx, qz)
        if not ms:
            u_empty[i] = True
        if any(m in ROAD_MATS for m in ms):
            u_asph[i] = True
        pad = 0.50
        d = pad * 0.70710678
        for ox, oz in (
            (0.0, 0.0), (pad, 0.0), (-pad, 0.0), (0.0, pad), (0.0, -pad),
            (d, d), (-d, d), (d, -d), (-d, -d),
        ):
            if any(m in ROAD_MATS for m in _hits(qx + ox, qz + oz)):
                u_pad50[i] = True
                break
    road_hits = int(np.sum(u_asph[inv]))
    pad50_hits = int(np.sum(u_pad50[inv]))
    # Only ground-contact vertices (<= 0.45 m above local terrain) cannot sit over an FSB void;
    # elevated canopies/flags may legitimately overhang a void.
    v_empty = u_empty[inv]
    empty_hits = 0
    for k in range(n):
        if v_empty[k]:
            g_floor = max(float(idx.hgt_at(float(wx[k]), float(wz[k]))),
                          float(idx.max_ground_y(float(wx[k]), float(wz[k]))))
            if float(wy[k]) <= g_floor + 0.45:
                empty_hits += 1
    # FSB bldg check
    bldg_hits = 0
    for k in range(len(uniq)):
        if rc_bldg(float(uniq[k, 0]), float(uniq[k, 1])):
            bldg_hits += 1
    print(f"[pre-audit] verts={n} out_mask={out_mask} zob={zob_hits} tha57={tha57} road_hits={road_hits} pad50={pad50_hits} empty={empty_hits} bldg_cells={bldg_hits}", flush=True)
    if out_mask or zob_hits or tha57 or road_hits or pad50_hits or empty_hits or bldg_hits:
        for k in range(n):
            if road_hits and any(m in ROAD_MATS for m in _hits(float(wx[k]), float(wz[k]))):
                print(f"  road hit v: ({wx[k]:.2f},{wz[k]:.2f}) y={wy[k]:.2f} mat={_hits(float(wx[k]), float(wz[k]))} {mb.face_mats[k % len(mb.face_mats)]}", flush=True)
                break
        for k in range(n):
            if empty_hits and not _hits(float(wx[k]), float(wz[k])):
                print(f"  empty FSB void v: ({wx[k]:.2f},{wz[k]:.2f}) y={wy[k]:.2f}", flush=True)
                break
        for k in range(n):
            if pad50_hits:
                qx, qz = float(wx[k]), float(wz[k])
                pad = 0.50
                d = pad * 0.70710678
                if any(any(m in ROAD_MATS for m in _hits(qx + ox, qz + oz)) for ox, oz in ((pad, 0), (-pad, 0), (0, pad), (0, -pad), (d, d), (-d, d), (d, -d), (-d, -d))):
                    print(f"  pad50 hit v: ({wx[k]:.2f},{wz[k]:.2f}) y={wy[k]:.2f}", flush=True)
                    break
        return False
    return True


def finalize_and_pack_glb(src_path, dst_path, max_mib=2.20):
    with open(src_path, "rb") as f:
        data = f.read()
    magic, version, _ = struct.unpack_from("<III", data, 0)
    assert magic == 0x46546C67 and version == 2
    json_len, json_type = struct.unpack_from("<II", data, 12)
    assert json_type == 0x4E4F534A
    gltf = json.loads(data[20 : 20 + json_len].decode("utf-8"))
    bin_hdr = 20 + json_len
    bin_len, bin_type = struct.unpack_from("<II", data, bin_hdr)
    assert bin_type == 0x004E4942
    bin_data = data[bin_hdr + 8 : bin_hdr + 8 + bin_len]

    for key in ("extensionsUsed", "extensionsRequired"):
        if key in gltf:
            gltf[key] = [e for e in gltf[key] if e not in ("KHR_draco_mesh_compression", "EXT_texture_webp")]
            if not gltf[key]:
                del gltf[key]

    # Enforce alphaMode=BLEND + doubleSided for SF_PolycarbDE and doubleSided for SF_FlagAtlasDE / SF_ParasolFabricDE
    for mat in gltf.get("materials", []):
        nm = mat.get("name", "")
        if nm == "SF_PolycarbDE":
            mat["alphaMode"] = "BLEND"
            mat["doubleSided"] = True
        elif nm == "SF_PlanterGreensMaskDE":
            mat["alphaMode"] = "MASK"
            mat["doubleSided"] = True
        elif nm in ("SF_FlagAtlasDE", "SF_ParasolFabricDE"):
            mat["doubleSided"] = True
        # Guarantee zero emissive on ALL materials
        mat["emissiveFactor"] = [0.0, 0.0, 0.0]

    images = gltf.get("images", [])
    bvs = gltf.get("bufferViews", [])
    img_bv_to_idx = {im["bufferView"]: idx for idx, im in enumerate(images) if "bufferView" in im}

    tex_lookup = {
        "sf_pylon_atlas": ("sf_pylon_atlas.png", "image/png"),
        "sf_cart_atlas": ("sf_cart_atlas.png", "image/png"),
        "sf_flag_atlas": ("sf_flag_atlas.png", "image/png"),
        "sf_ev_panel": ("sf_ev_panel.png", "image/png"),
        "sf_ev_bay": ("sf_ev_bay.png", "image/png"),
        "sf_light_lens": ("sf_light_lens.png", "image/png"),
        "sf_polycarb": ("sf_polycarb.png", "image/png"),
        "sf_parasol_fabric": ("sf_parasol_fabric.png", "image/png"),
        "sf_planter_greens_mask": ("sf_planter_greens_mask.png", "image/png"),
        "sf_anthracite_diff": ("sf_anthracite_diff.jpg", "image/jpeg"),
        "sf_anthracite_nor": ("sf_anthracite_nor.jpg", "image/jpeg"),
        "sf_anthracite_rough": ("sf_anthracite_rough.jpg", "image/jpeg"),
        "sf_alubrushed_diff": ("sf_alubrushed_diff.jpg", "image/jpeg"),
        "sf_alubrushed_nor": ("sf_alubrushed_nor.jpg", "image/jpeg"),
        "sf_alubrushed_rough": ("sf_alubrushed_rough.jpg", "image/jpeg"),
        "sf_timber_diff": ("sf_timber_diff.jpg", "image/jpeg"),
        "sf_timber_nor": ("sf_timber_nor.jpg", "image/jpeg"),
        "sf_timber_rough": ("sf_timber_rough.jpg", "image/jpeg"),
    }

    new_bin = bytearray()
    new_bvs = []
    for bv_idx, bv in enumerate(bvs):
        orig_off = bv.get("byteOffset", 0)
        orig_len = bv["byteLength"]
        raw = bin_data[orig_off : orig_off + orig_len]
        new_bv = dict(bv)
        if bv_idx in img_bv_to_idx:
            im = images[img_bv_to_idx[bv_idx]]
            iname = str(im.get("name", "")).lower()
            for stem, (fname, mime) in tex_lookup.items():
                if stem in iname:
                    raw = open(os.path.join(TEX_DIR, fname), "rb").read()
                    im["mimeType"] = mime
                    im["name"] = fname
                    break
        while len(new_bin) % 4 != 0:
            new_bin.append(0)
        new_bv["byteOffset"] = len(new_bin)
        new_bv["byteLength"] = len(raw)
        new_bin.extend(raw)
        new_bvs.append(new_bv)
    while len(new_bin) % 4 != 0:
        new_bin.append(0)

    gltf["bufferViews"] = new_bvs
    gltf["buffers"][0]["byteLength"] = len(new_bin)
    json_bytes = json.dumps(gltf, separators=(",", ":"), ensure_ascii=True).encode("utf-8")
    while len(json_bytes) % 4 != 0:
        json_bytes += b" "

    total_out = 12 + 8 + len(json_bytes) + 8 + len(new_bin)
    assert total_out <= int(max_mib * 1048576), f"GLB exceeds {max_mib} MiB: {total_out/1048576.0:.3f} MiB"
    os.makedirs(os.path.dirname(dst_path), exist_ok=True)
    tmp_path = dst_path + ".tmp"
    with open(tmp_path, "wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, total_out))
        f.write(struct.pack("<II", len(json_bytes), 0x4E4F534A))
        f.write(json_bytes)
        f.write(struct.pack("<II", len(new_bin), 0x004E4942))
        f.write(new_bin)
    os.replace(tmp_path, dst_path)
    return len(data), total_out


def main():
    t0 = time.time()
    with open(UV_JSON, "r", encoding="utf-8") as f:
        uv_data = json.load(f)

    idx = fx.ExactFSBIndex()
    mask = rc.RedZoneMask()
    ay = float(idx.hgt_at(ANCHOR_X, ANCHOR_Z))
    print(f"[build] FSB idx ready ({time.time()-t0:.1f}s) anchor=({ANCHOR_X},{ANCHOR_Z}) ay={ay:.4f}", flush=True)

    # FSB building occupancy grid for pre-audit
    occ = np.load(os.path.join(MZ_WF, "fsb_bldg_occ.npz"))["occ"]
    ometa = json.load(open(os.path.join(MZ_WF, "fsb_bldg_occ.json")))
    OX0, OZ0, ORES = float(ometa["x0"]), float(ometa["z0"]), float(ometa["res"])
    onz, onx = occ.shape

    def bldg_hit(wx, wz):
        ix = int(math.floor((wx - OX0) / ORES))
        iz = int(math.floor((wz - OZ0) / ORES))
        return bool(occ[iz, ix]) if (0 <= ix < onx and 0 <= iz < onz) else False

    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)

    mats = {
        "SF_PylonAtlasDE":   make_atlas_mat("SF_PylonAtlasDE", "sf_pylon_atlas.png", roughness=0.28, metallic=0.05),
        "SF_CartAtlasDE":    make_atlas_mat("SF_CartAtlasDE", "sf_cart_atlas.png", roughness=0.30, metallic=0.05),
        "SF_FlagAtlasDE":    make_atlas_mat("SF_FlagAtlasDE", "sf_flag_atlas.png", roughness=0.78, metallic=0.0, double_sided=True),
        "SF_EvPanelDE":      make_atlas_mat("SF_EvPanelDE", "sf_ev_panel.png", roughness=0.26, metallic=0.08),
        "SF_EvBayDE":        make_atlas_mat("SF_EvBayDE", "sf_ev_bay.png", roughness=0.82, metallic=0.0),
        "SF_LightLensDE":    make_atlas_mat("SF_LightLensDE", "sf_light_lens.png", roughness=0.18, metallic=0.0),
        "SF_PolycarbDE":     make_polycarb_mat("SF_PolycarbDE"),
        "SF_ParasolFabricDE":make_atlas_mat("SF_ParasolFabricDE", "sf_parasol_fabric.png", roughness=0.80, metallic=0.0, double_sided=True),
        "SF_AnthraciteDE":   make_pbr_mat("SF_AnthraciteDE", "sf_anthracite", roughness=0.38, metallic=0.72, normal_strength=0.65),
        "SF_AluBrushedDE":   make_pbr_mat("SF_AluBrushedDE", "sf_alubrushed", roughness=0.34, metallic=0.85, normal_strength=0.60),
        "SF_TimberDE":       make_pbr_mat("SF_TimberDE", "sf_timber", roughness=0.70, metallic=0.0, normal_strength=0.90),
        "SF_GalvSteelDE":    make_pbr_mat("SF_GalvSteelDE", "sf_alubrushed", roughness=0.40, metallic=0.88, normal_strength=0.75),
        "SF_ConcreteDE":     make_solid_mat("SF_ConcreteDE", (0.50, 0.49, 0.47), roughness=0.90, metallic=0.0),
        "SF_EVGreenPaintDE": make_solid_mat("SF_EVGreenPaintDE", (0.05, 0.42, 0.16), roughness=0.36, metallic=0.35),
        "SF_BrassDE":        make_solid_mat("SF_BrassDE", (0.78, 0.62, 0.18), roughness=0.30, metallic=0.88),
        "SF_SoilDE":         make_solid_mat("SF_SoilDE", (0.14, 0.10, 0.07), roughness=0.95, metallic=0.0),
        "SF_PlanterGreensDE":make_solid_mat("SF_PlanterGreensDE", (0.10, 0.28, 0.09), roughness=0.88, metallic=0.0),
        "SF_PlanterGreensMaskDE": make_planter_mask_mat("SF_PlanterGreensMaskDE"),
    }

    mb = MeshAcc(ANCHOR_X, ay, ANCHOR_Z)
    placed_items = []

    for it in ITEMS:
        cx, cz = float(it["x"]), float(it["z"])
        ky, gy, _ = idx.kerb_verge_y(cx, cz)
        # Grounding must follow the actual rendered FSB ground mesh (max_ground_y), NOT the
        # coarse 5 m terrain grid hgt_at (which sits 0.30..0.43 m below raised sidewalk/verge
        # triangles and previously buried bases, plinths, light columns and flagpole collars).
        rad = math.radians(float(it.get("yaw", 0.0)))
        ux, uz = math.cos(rad), math.sin(rad)
        vx, vz = -uz, ux
        hl, hw = float(it["L"]) * 0.5, float(it["W"]) * 0.5
        surf_vals = [idx.max_ground_y(cx, cz)]
        for su in (-1.0, -0.5, 0.0, 0.5, 1.0):
            for sv in (-0.5, 0.0, 0.5):
                if su == 0.0 and sv == 0.0:
                    continue
                qx = cx + ux * su * hl + vx * sv * hw
                qz = cz + uz * su * hl + vz * sv * hw
                surf_vals.append(idx.max_ground_y(qx, qz))
        gmax_surf = max(surf_vals)
        gmin_surf = min(surf_vals)
        y_ref = float(gmin_surf)
        y_bot = float(gmin_surf) - 0.95

        kind = it["kind"]
        if kind == "cart_shelter":
            build_cart_shelter(mb, it, uv_data, y_ref, y_bot, idx=idx)
        elif kind == "pylon":
            build_pylon(mb, it, uv_data, y_ref, y_bot)
        elif kind == "flagpole":
            build_flagpole(mb, it, uv_data, y_ref, y_bot, idx=idx)
        elif kind == "light_column":
            build_light_column(mb, it, uv_data, y_ref, y_bot)
        elif kind == "parasol":
            build_parasol(mb, it, uv_data, y_ref, y_bot)
        elif kind == "planter":
            build_planter(mb, it, uv_data, y_ref, y_bot, idx=idx)
        elif kind == "ev_station":
            build_ev_station(mb, it, uv_data, y_ref, y_bot, idx=idx)
        else:
            raise ValueError(f"Unknown kind: {kind}")

        placed_items.append({
            "id": it["id"], "kind": kind, "zone": it.get("zone", ""),
            "x": round(cx, 3), "z": round(cz, 3), "yaw": it.get("yaw", 0.0),
            "y_ref": round(y_ref, 3), "y_bot": round(y_bot, 3),
            "L": it["L"], "W": it["W"],
        })

    print(f"[build] built mesh: verts={len(mb.verts)} faces={len(mb.faces)} stats={EMIT_STATS}", flush=True)
    ok_pre = run_pre_audit(mb, idx, mask, bldg_hit)
    if not ok_pre:
        raise RuntimeError("Pre-export hard-gate audit failed!")

    # Create Blender mesh object
    mesh = bpy.data.meshes.new(LID + "_Mesh")
    mesh.from_pydata(mb.verts, [], mb.faces)
    uniq_mats = []
    mat_to_idx = {}
    for mn in mb.face_mats:
        if mn not in mat_to_idx:
            mat_to_idx[mn] = len(uniq_mats)
            uniq_mats.append(mn)
    for mn in uniq_mats:
        mesh.materials.append(mats[mn])

    uv_layer = mesh.uv_layers.new(name="UVMap")
    mesh.polygons.foreach_set("material_index", [mat_to_idx[mn] for mn in mb.face_mats])
    mesh.polygons.foreach_set("use_smooth", mb.face_smooth)
    loop_uvs = []
    for face_uvs in mb.face_uvs:
        for (u, v) in face_uvs:
            loop_uvs.extend((u, v))
    uv_layer.data.foreach_set("uv", loop_uvs)
    mesh.update()
    mesh.validate(clean_customdata=False)

    obj = bpy.data.objects.new(LID, mesh)
    bpy.context.collection.objects.link(obj)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

    os.makedirs(OUT_DIR, exist_ok=True)
    raw_glb = OUT_GLB + ".raw.glb"
    bpy.ops.export_scene.gltf(
        filepath=raw_glb,
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_apply=True,
    )
    _, final_sz = finalize_and_pack_glb(raw_glb, OUT_GLB, max_mib=2.20)
    try:
        os.remove(raw_glb)
    except OSError:
        pass
    print(f"[build] exported {OUT_GLB}: final={final_sz/1048576.0:.4f} MiB (<= 2.20 MiB) ({time.time()-t0:.1f}s)", flush=True)

    manifest = {
        "id": LID,
        "module": "mz_shopfronts",
        "title": "Baunatal Commercial Plazas, Supermarket Cart Shelters (Einkaufswagenboxen), Retail/Civic Pylonen, Europaplatz Flagpoles, Light Columns, Parasols, Planters & EV Charging Stations",
        "anchor_xz": [ANCHOR_X, ANCHOR_Z],
        "anchor_y": round(ay, 5),
        "radius": RADIUS,
        "glb": f"landmarks/{LID}.glb",
        "glb_size_mib": round(final_sz / 1048576.0, 4),
        "counts": {
            "total_items": len(placed_items),
            "cart_shelters": sum(1 for i in placed_items if i["kind"] == "cart_shelter"),
            "pylons": sum(1 for i in placed_items if i["kind"] == "pylon"),
            "flagpoles": sum(1 for i in placed_items if i["kind"] == "flagpole"),
            "light_columns": sum(1 for i in placed_items if i["kind"] == "light_column"),
            "parasols": sum(1 for i in placed_items if i["kind"] == "parasol"),
            "planters": sum(1 for i in placed_items if i["kind"] == "planter"),
            "ev_stations": sum(1 for i in placed_items if i["kind"] == "ev_station"),
        },
        "vertices": len(mb.verts),
        "triangles": int(sum(max(1, len(f) - 2) for f in mb.faces)),
        "materials": uniq_mats,
        "items": placed_items,
    }
    with open(OUT_MANIFEST, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=1, ensure_ascii=True)
    print(f"[build] manifest: {OUT_MANIFEST}", flush=True)


if __name__ == "__main__":
    main()
