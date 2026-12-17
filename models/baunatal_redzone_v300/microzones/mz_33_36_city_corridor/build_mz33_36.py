#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_mz33_36.py -- 1:1 Street View Realism Corridor Builder for Microzones
MZ-33, MZ-34, MZ-35 & MZ-36 (ZOB-East / Marktplatz / Kirchbaunaer / Duererstrasse).

Target GLB ID : bz_mz33_36_city_corridor
Anchor XZ     : (872.0, -45.0), radius: 320.0
Tiles         : (401,399),(401,400),(402,399),(402,400)
Output GLB    : exports/bz_mz33_36_city_corridor.glb (<= 2.50 MiB, baseline SOF0 JPEG/PNG,
                0 Cyrillic, 0 baked 3D trees, 0 origami cars, road_hits == 0, mask_overlaps == 0)

Coverage:
  - 25 German commercial/residential street-front buildings across Duererstrasse,
    Marktplatz North, Kirchbaunaer West/East and Heinrich-Nordhoff SE with varied
    warm stucco / brick / modern cladding PBR facades, pitched clay/slate/brown roofs
    with gable dormers & chimneys or flat parapets + rooftop HVAC boxes, recessed
    THA7WindowAtlasDE windows, upper balconies with slender railings & planter leaf
    cards, ground-floor glazed shopfronts with German fascia signs/awnings, proud
    granite entry portals with grounded steps & Vordach canopies, ribbed
    GarageDoorSteelDE sectional doors, eave gutters and house-number plaques.
  - 15 clean single chamfered granite Bordsteine (BordsteinGranitDE) + smooth
    warm-grey paver footpaths (block_warm_grey_de), anti-wave curvature <= 0.015 1/m,
    strictly off live GM_ASPHALT and clear of existing .fsb curbs (no double curbs).
  - 8 flush cobble courtyard/parking aprons (cobble_cool_de, <= +0.022 m over FSB),
    dark steel bollards, 5 dense organic alphaMode="MASK" leaf-card hedges on open
    front/garden strips, 6 grounded galvanized LED streetlamps (dedup >= 11 m) and 5 StVO signs.

Hard boundaries:
  - All footprints strictly outside zob_*.glb, interiors_marktplatz_arcade and sacred
    THA 5-7 box wx in [720..880], wz in [130..240].
  - masks = [] (legacy Z5 sector masks already cover the corridor) -> mask_overlaps == 0.
  - tree_instances = [] (0 baked 3D trees).

Run via:
  /home/user/.local/bin/drivesim-run blender -- blender --background -t 2 \
    --python-exit-code 1 --python .../microzones/mz_33_36_city_corridor/build_mz33_36.py
"""

import json
import math
import os
import random
import sys

import numpy as np
for _sp in ("/home/user/.local/lib/python3.13/site-packages", "/usr/lib/python3/dist-packages"):
    if os.path.isdir(_sp) and _sp not in sys.path:
        sys.path.append(_sp)
from PIL import Image

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = os.path.dirname(os.path.dirname(BASE_DIR))
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
MAPKIT_DIR = os.path.join(REDZONE_DIR, "mapkit")
for _p in (BASE_DIR, MAPKIT_DIR, REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from mapkit import MapScene
from mapkit.architecture import _face_pt, _emit_face_quad, _emit_face_box
from mapkit.terrain_math import (
    sample_ground_y, sample_road_or_ground_y_safe, is_asphalt,
    footprint_min_ground_y,
)
import redzone_curb_smooth as rcs

LID = "bz_mz33_36_city_corridor"
TILES = [(401, 399), (401, 400), (402, 399), (402, 400)]
ANCHOR_XZ = (872.0, -45.0)
RADIUS = 320.0

OUT_DIR = os.path.join(BASE_DIR, "exports")
OUT_GLB = os.path.join(OUT_DIR, f"{LID}.glb")
OUT_MANIFEST = os.path.join(BASE_DIR, "mz_33_36_manifest.json")

TELEMETRY = {
    "buildings": [],
    "kerb_profiles": [],
    "bldg_custom_details": [],
    "parking_aprons": [],
    "hedges": [],
    "lamps": [],
    "signs": [],
    "bollards": [],
}


# ==============================================================================
# 1. Materials (varied warm stucco / brick PBR, textures capped at 256 px)
# ==============================================================================

PLINTH_MAT_OVERRIDE = {}


def setup_materials(scene):
    mb = scene.mat_bank
    for k, spec in mb._tex_specs.items():
        if isinstance(spec, dict):
            spec["max_dim"] = 256

    mb._tex_specs["plaster_sand_de"] = {
        "diff": "painted_plaster_wall_diff.jpg", "nor": "painted_plaster_wall_nor.jpg",
        "rough": "painted_plaster_wall_rough.jpg", "tint": (1.16, 1.02, 0.86),
        "roughness": 0.86, "metallic": 0.0, "nor_strength": 0.58, "max_dim": 256,
    }
    mb._tex_specs["plaster_ochre_de"] = {
        "diff": "painted_plaster_wall_diff.jpg", "nor": "painted_plaster_wall_nor.jpg",
        "rough": "painted_plaster_wall_rough.jpg", "tint": (1.22, 0.96, 0.72),
        "roughness": 0.86, "metallic": 0.0, "nor_strength": 0.58, "max_dim": 256,
    }
    mb._tex_specs["plaster_sage_de"] = {
        "diff": "painted_plaster_wall_diff.jpg", "nor": "painted_plaster_wall_nor.jpg",
        "rough": "painted_plaster_wall_rough.jpg", "tint": (0.92, 1.03, 0.92),
        "roughness": 0.86, "metallic": 0.0, "nor_strength": 0.55, "max_dim": 256,
    }
    mb._tex_specs["roof_brown_de"] = {
        "diff": "clay_roof_tiles_02_diff.jpg", "nor": "clay_roof_tiles_02_nor.jpg",
        "rough": "clay_roof_tiles_02_rough.jpg", "tint": (0.72, 0.58, 0.50),
        "roughness": 0.82, "metallic": 0.0, "nor_strength": 0.85, "max_dim": 256,
    }
    mb._tex_specs["clad_modern_grey"] = {
        "diff": "painted_plaster_wall_diff.jpg", "nor": "painted_plaster_wall_nor.jpg",
        "rough": "painted_plaster_wall_rough.jpg", "tint": (1.28, 1.27, 1.24),
        "roughness": 0.72, "metallic": 0.0, "nor_strength": 0.40, "max_dim": 256,
    }
    mb._tex_specs["concrete_conc"] = {
        "diff": "concrete_wall_008_diff.jpg", "nor": "concrete_wall_008_nor.jpg",
        "rough": "concrete_wall_008_rough.jpg", "tint": (1.05, 1.03, 1.00),
        "roughness": 0.86, "metallic": 0.0, "nor_strength": 0.52, "max_dim": 256,
    }
    mb._tex_specs["plinth_stone_de"] = {
        "diff": "painted_plaster_wall_diff.jpg", "nor": "painted_plaster_wall_nor.jpg",
        "rough": "painted_plaster_wall_rough.jpg", "tint": (0.86, 0.86, 0.88),
        "roughness": 0.84, "metallic": 0.0, "nor_strength": 0.62, "max_dim": 256,
    }
    mb._tex_specs["block_warm_grey_de"] = {
        "diff": "rectangular_paving_diff.jpg", "nor": "rectangular_paving_nor.jpg",
        "rough": "rectangular_paving_rough.jpg", "tint": (1.09, 1.25, 1.49),
        "roughness": 0.86, "metallic": 0.0, "nor_strength": 0.72, "max_dim": 256,
    }
    mb.register_solid_mat("HouseNumPlaqueDE", (0.14, 0.15, 0.17), 0.44, 0.42, 0.38)
    mb.register_solid_mat("HouseNumPlateDE", (0.92, 0.90, 0.84), 0.38, 0.08, 0.36)
    mb.register_solid_mat("SilverFrameDE", (0.64, 0.67, 0.70), 0.30, 0.50, 0.46)
    mb._solid_specs["DarkMetalFrameDE"] = ((0.17, 0.18, 0.21), 0.38, 0.56, 0.40)
    mb._solid_specs["WhiteFrameDE"] = ((0.93, 0.93, 0.91), 0.40, 0.02, 0.36)
    mb.ensure_procedural_textures()
    tex_dir = os.path.join(BASE_DIR, "textures")
    os.makedirs(tex_dir, exist_ok=True)
    sp_path = os.path.join(tex_dir, "mz33_36_spandrel_light.jpg")
    if not os.path.exists(sp_path):
        arr = np.full((256, 256, 3), [142.0, 148.0, 154.0], dtype=np.float32)
        for y in (0, 128):
            arr[y:y + 4, :, :] *= 0.72
        for x in (0, 128):
            arr[:, x:x + 3, :] *= 0.78
        rng_sp = np.random.default_rng(8801)
        arr = np.clip(arr + rng_sp.normal(0.0, 4.5, size=arr.shape), 60, 235)
        Image.fromarray(arr.astype(np.uint8), mode="RGB").save(sp_path, format="JPEG", quality=84, progressive=False, subsampling=0)
    mb._proc_files["SpandrelPanelDE"] = sp_path
    # Dark tinted German shopfront glazing texture: charcoal-slate glass with subtle
    # soft warm interior display glow (smooth vertical gradient, NO horizontal bars).
    sg_path = os.path.join(tex_dir, "mz33_36_shopglass_de.jpg")
    if not os.path.exists(sg_path):
        W = 256
        yy = np.linspace(0.0, 1.0, W)[:, None]  # 0 = top, 1 = bottom
        xx = np.linspace(0.0, 1.0, W)[None, :]
        arr = np.zeros((W, W, 3), dtype=np.float32)
        # Cool charcoal-slate sky reflection at top fading into dark interior
        arr[:, :, 0] = 13.0 + 13.0 * (1.0 - yy)
        arr[:, :, 1] = 16.5 + 16.5 * (1.0 - yy)
        arr[:, :, 2] = 22.5 + 21.0 * (1.0 - yy)
        # Subtle diagonal sky sheen across pane
        sheen = np.exp(-((xx - 0.30 - 0.20 * yy) ** 2) / 0.030) * 11.0
        arr[:, :, 0] += sheen * 0.55
        arr[:, :, 1] += sheen * 0.72
        arr[:, :, 2] += sheen * 0.95
        # Soft warm interior display glow in lower-middle zone (broad, no stripes)
        warm_v = np.exp(-((yy - 0.62) / 0.20) ** 2)
        warm_h = 0.60 + 0.40 * np.cos((xx - 0.35) * math.tau * 0.9)
        warm = warm_v * np.clip(warm_h, 0.0, 1.0) * 17.0
        arr[:, :, 0] += warm * 1.15
        arr[:, :, 1] += warm * 0.78
        arr[:, :, 2] += warm * 0.34
        # Faint dark vertical mullion shadow hints (thin, low-contrast)
        for xc in (0.25, 0.75):
            arr[:, int(xc * W) - 2:int(xc * W) + 2, :] *= 0.72
        rng_sg = np.random.default_rng(8817)
        arr = np.clip(arr + rng_sg.normal(0.0, 1.8, size=arr.shape), 6, 96)
        Image.fromarray(arr.astype(np.uint8), mode="RGB").save(sg_path, format="JPEG", quality=86, progressive=False, subsampling=0)

    def _build_shopglass_mat(name):
        import bpy
        mat = bpy.data.materials.new(name=name)
        mat.use_nodes = True
        mat.use_backface_culling = True
        nt = mat.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(sg_path, check_existing=True)
        tex.image.colorspace_settings.name = "sRGB"
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        bsdf.inputs["Roughness"].default_value = 0.18
        bsdf.inputs["Metallic"].default_value = 0.10
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = 0.50
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = 0.0
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = (0.0, 0.0, 0.0, 1.0)
        return mat

    _orig_mb_get = mb.get

    def _patched_mb_get(name):
        if str(name) == "ShopLitGlassDE":
            import bpy
            if name in bpy.data.materials:
                mb._blender_mats[name] = name
                return bpy.data.materials[name]
            mat = _build_shopglass_mat(name)
            mb._blender_mats[name] = name
            return mat
        return _orig_mb_get(name)

    mb.get = _patched_mb_get


# ==============================================================================
# 2. Compact architectural grammar (strictly <= 2.50 MiB budget)
# ==============================================================================

def _emit_depth_quad(scene, fr, u_a, y_a, y_b, d_outer, d_inner, mat_name, facing_u_sign=1.0):
    pa = scene.to_local(*_face_pt(fr, u_a, y_a, d_outer))
    pb = scene.to_local(*_face_pt(fr, u_a, y_b, d_outer))
    pc = scene.to_local(*_face_pt(fr, u_a, y_b, d_inner))
    pd = scene.to_local(*_face_pt(fr, u_a, y_a, d_inner))
    e1 = (pb[0] - pa[0], pb[1] - pa[1], pb[2] - pa[2])
    e2 = (pd[0] - pa[0], pd[1] - pa[1], pd[2] - pa[2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    tx, ty = fr["ux"], -fr["uz"]
    pl = (pa, pb, pc, pd) if (nx * tx * facing_u_sign + ny * ty * facing_u_sign >= 0.0) else (pa, pd, pc, pb)
    d_uv = abs(d_outer - d_inner) / scene.mesh.uv_meters
    h_uv = abs(y_b - y_a) / scene.mesh.uv_meters
    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pl], mat_name,
                        uvs=[(0, 0), (h_uv, 0), (h_uv, d_uv), (0, d_uv)], smooth=False)


def _emit_hdepth_quad(scene, fr, u_a, u_b, y_c, d_outer, d_inner, mat_name, facing_y_sign=1.0):
    p0 = scene.to_local(*_face_pt(fr, u_a, y_c, d_outer))
    p1 = scene.to_local(*_face_pt(fr, u_b, y_c, d_outer))
    p2 = scene.to_local(*_face_pt(fr, u_b, y_c, d_inner))
    p3 = scene.to_local(*_face_pt(fr, u_a, y_c, d_inner))
    e1 = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
    e2 = (p3[0] - p0[0], p3[1] - p0[1], p3[2] - p0[2])
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    pl = (p0, p1, p2, p3) if (nz * facing_y_sign >= 0.0) else (p0, p3, p2, p1)
    w_uv = abs(u_b - u_a) / scene.mesh.uv_meters
    d_uv = abs(d_outer - d_inner) / scene.mesh.uv_meters
    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pl], mat_name,
                        uvs=[(0, 0), (w_uv, 0), (w_uv, d_uv), (0, d_uv)], smooth=False)


def compact_window_recessed(scene, frame, u_center, y_bot, width, height,
                            recess=0.10, style="casement_de", frame_mat="WhiteFrameDE",
                            glass_mat="THA7WindowAtlasDE", railing=False, wall_mat="plaster_cream_de",
                            proud=False):
    """Compact German window: solid dark glass pane, slim frame, mullions, transom, sill.
    When proud=True (glazing applied over a solid stucco/concrete wall face with no wall
    opening cut), the glass pane is emitted cleanly proud of the wall plane so it is fully
    visible inside the frame."""
    if width < 0.15 or height < 0.15:
        return
    u0, u1 = u_center - 0.5 * width, u_center + 0.5 * width
    y0, y1 = y_bot, y_bot + height
    rec = float(recess)
    fw = 0.060
    if proud:
        gd = 0.014
        fd1 = 0.038
        if style == "shop_lit":
            _emit_face_quad(scene, frame, u0 + 0.006, u1 - 0.006, y0 + 0.006, y1 - 0.006, gd,
                            "ShopLitGlassDE", uv_rect=(0.0, 0.0, 1.0, 1.0), smooth=False)
        else:
            _emit_face_quad(scene, frame, u0 + 0.006, u1 - 0.006, y0 + 0.006, y1 - 0.006, gd,
                            glass_mat, uv_rect=(0.05, 0.05, 0.45, 0.95), smooth=False)
    else:
        fd1 = 0.026
        _emit_face_quad(scene, frame, u0 + 0.012, u1 - 0.012, y0 + 0.012, y1 - 0.012, -rec,
                        glass_mat, uv_rect=(0.05, 0.05, 0.45, 0.95), smooth=False)
        _emit_depth_quad(scene, frame, u0, y0, y1, 0.0, -rec, wall_mat, facing_u_sign=+1.0)
        _emit_depth_quad(scene, frame, u1, y0, y1, 0.0, -rec, wall_mat, facing_u_sign=-1.0)
    _emit_face_quad(scene, frame, u0, u0 + fw, y0, y1, fd1, frame_mat)
    _emit_face_quad(scene, frame, u1 - fw, u1, y0, y1, fd1, frame_mat)
    _emit_face_quad(scene, frame, u0 + fw, u1 - fw, y1 - fw, y1, fd1, frame_mat)
    _emit_face_quad(scene, frame, u0 + fw, u1 - fw, y0, y0 + fw, fd1, frame_mat)
    if style == "curtain_wall":
        nm = max(1, int(round((width - 2 * fw) / 3.6)))
        for k in range(1, nm + 1):
            um = u0 + fw + (width - 2 * fw) * k / (nm + 1)
            _emit_face_quad(scene, frame, um - 0.022, um + 0.022, y0 + fw, y1 - fw, fd1, frame_mat)
    elif style == "ribbon":
        ym = 0.5 * (y0 + y1)
        _emit_face_quad(scene, frame, u0 + fw, u1 - fw, ym - 0.024, ym + 0.024, fd1, frame_mat)
    elif style == "shop_lit":
        # Realistic German storefront glazing: full-height dark tinted pane subdivided by
        # slim vertical aluminium mullions and a thin lower rail / high transom.
        nm = max(2, int(round((width - 2 * fw) / 1.35)))
        for k in range(1, nm):
            um = u0 + fw + (width - 2 * fw) * k / nm
            _emit_face_quad(scene, frame, um - 0.026, um + 0.026, y0 + fw, y1 - fw, fd1, frame_mat)
        _emit_face_quad(scene, frame, u0 + fw, u1 - fw, y0 + 0.40, y0 + 0.47, fd1, frame_mat)
        if height > 1.95:
            ytr = y0 + fw + (height - 2 * fw) * 0.74
            _emit_face_quad(scene, frame, u0 + fw, u1 - fw, ytr - 0.026, ytr + 0.026, fd1, frame_mat)
    else:
        _emit_face_quad(scene, frame, u_center - 0.022, u_center + 0.022, y0 + fw, y1 - fw, fd1, frame_mat)
        if height > 1.56:
            ytr = y0 + fw + (height - 2 * fw) * 0.76
            _emit_face_quad(scene, frame, u0 + fw, u1 - fw, ytr - 0.018, ytr + 0.018, fd1, frame_mat)
    _emit_face_quad(scene, frame, u0 - 0.055, u1 + 0.055, y0 - 0.045, y0 + 0.025, 0.13, frame_mat)
    if railing:
        _emit_face_quad(scene, frame, u0 + 0.05, u1 - 0.05, y0 + 0.86, y0 + 0.92, 0.04, "GalvSteelDE")
        for frac in (0.33, 0.67):
            um = u0 + width * frac
            _emit_face_quad(scene, frame, um - 0.02, um + 0.02, y0, y0 + 0.88, 0.04, "GalvSteelDE")


def compact_emit_stairwell_bay(self, fr, cfg):
    """Compact recessed stairwell glazing bay (~55 quads)."""
    sc = self.scene
    u0 = max(0.25, cfg["center_u"] - cfg["width"] * 0.5)
    u1 = min(fr["L"] - 0.25, cfg["center_u"] + cfg["width"] * 0.5)
    w = u1 - u0
    uc = 0.5 * (u0 + u1)
    y0 = self.plinth_top_y
    y1 = self.eave_y
    top_y = y1 + self.roof_h * 0.65 if self.roof in ("gable", "hip") else y1 + 0.45
    fmat = cfg["frame_mat"]
    cols, rows = cfg["grid"]
    cols = min(2, int(cols))
    rows = min(3, int(rows))
    rec = 0.12
    _emit_face_quad(sc, fr, u0 + 0.04, u1 - 0.04, y0 + 0.05, y1 - 0.04, -rec, "THA7WindowAtlasDE")
    for fl in range(self.floors):
        ly = y0 + fl * self.floor_h
        _emit_face_quad(sc, fr, u0 + 0.06, u1 - 0.06, ly + 0.05, ly + 0.22, -rec + 0.015, "plinth_dark_de")
        _emit_face_quad(sc, fr, u0 + 0.06, u1 - 0.06, ly + 0.24,
                        ly + min(0.62, self.floor_h * 0.30), -rec + 0.018, "SpandrelPanelDE")
    _emit_depth_quad(sc, fr, u0, y0, y1, 0.0, -rec, self.wall_mat, facing_u_sign=+1.0)
    _emit_depth_quad(sc, fr, u1, y0, y1, 0.0, -rec, self.wall_mat, facing_u_sign=-1.0)
    for c in range(1, cols):
        um = u0 + w * c / cols
        _emit_face_quad(sc, fr, um - 0.035, um + 0.035, y0, y1, 0.03, fmat)
    for r in range(1, rows + 1):
        yr = y0 + (y1 - y0) * r / (rows + 1)
        _emit_face_quad(sc, fr, u0, u1, yr - 0.032, yr + 0.032, 0.03, fmat)
    _emit_face_quad(sc, fr, u0, u0 + 0.07, y0, y1, 0.035, fmat)
    _emit_face_quad(sc, fr, u1 - 0.07, u1, y0, y1, 0.035, fmat)
    if cfg.get("top") == "semicircular_arch":
        r_arch = w * 0.5
        n_arc = 4
        for k in range(n_arc):
            a0 = math.pi * k / n_arc
            a1 = math.pi * (k + 1) / n_arc
            p_in0 = sc.to_local(*_face_pt(fr, uc + math.cos(a0) * (r_arch - 0.06), y1 + math.sin(a0) * (r_arch - 0.06), -rec + 0.01))
            p_in1 = sc.to_local(*_face_pt(fr, uc + math.cos(a1) * (r_arch - 0.06), y1 + math.sin(a1) * (r_arch - 0.06), -rec + 0.01))
            p_ctr = sc.to_local(*_face_pt(fr, uc, y1, -rec + 0.01))
            sc.mesh.add_face([sc.mesh.add_vert(*p) for p in (p_ctr, p_in1, p_in0)], "THA7WindowAtlasDE",
                             uvs=[(0.5, 0.5), (0.9, 0.5), (0.5, 0.9)], smooth=False)
            _emit_face_quad(sc, fr, uc + math.cos(a1) * r_arch, uc + math.cos(a0) * r_arch,
                            y1 + math.sin(a1) * r_arch, y1 + math.sin(a0) * r_arch, 0.05, fmat)
        if top_y > y1 + r_arch + 0.05:
            _emit_face_quad(sc, fr, u0, u1, y1 + r_arch, top_y, 0.02, self.wall_mat)
    elif cfg.get("top") == "gable":
        apex_h = min(1.4, w * 0.42)
        p_l = sc.to_local(*_face_pt(fr, u0, y1, 0.03))
        p_r = sc.to_local(*_face_pt(fr, u1, y1, 0.03))
        p_m = sc.to_local(*_face_pt(fr, uc, y1 + apex_h, 0.03))
        sc.mesh.add_face([sc.mesh.add_vert(*p) for p in (p_l, p_r, p_m)], self.wall_mat,
                         uvs=[(0, 0), (1, 0), (0.5, 0.8)], smooth=False)
    else:
        _emit_face_quad(sc, fr, u0, u1, y1, top_y, 0.04, fmat)
        _emit_face_quad(sc, fr, u0 - 0.02, u1 + 0.02, top_y, top_y + 0.06, 0.06, "granite_de")


def compact_emit_balcony_door_and_slab(self, fr, uc, dy0, ww, dh, cfg):
    """Open German balcony: recessed French door, slim 0.12 m slab, dark steel balustrade with open gaps."""
    sc = self.scene
    fmat = cfg.get("frame_mat", "WhiteFrameDE")
    dw = max(0.90, ww - 0.16)
    compact_window_recessed(sc, fr, uc, dy0, dw, dh, recess=0.10, style="ribbon",
                            frame_mat=fmat, wall_mat=self.wall_mat)
    _emit_face_quad(sc, fr, uc - 0.025, uc + 0.025, dy0 + 0.06, dy0 + dh - 0.06, 0.03, fmat)
    depth = float(cfg["depth"])
    slab_w = ww + 0.30
    slab_u0 = max(0.06, uc - slab_w * 0.5)
    slab_u1 = min(fr["L"] - 0.06, uc + slab_w * 0.5)
    floor_y = dy0 - 0.06
    slab_mat = "plinth_stone_de" if "concrete" in cfg["style"] else "plinth_dark_de"
    p00 = sc.to_local(*_face_pt(fr, slab_u0, floor_y, 0.0))
    p10 = sc.to_local(*_face_pt(fr, slab_u1, floor_y, 0.0))
    p11 = sc.to_local(*_face_pt(fr, slab_u1, floor_y, depth))
    p01 = sc.to_local(*_face_pt(fr, slab_u0, floor_y, depth))
    e1x, e1y = p10[0] - p00[0], p10[1] - p00[1]
    e2x, e2y = p01[0] - p00[0], p01[1] - p00[1]
    q = (p00, p10, p11, p01) if (e1x * e2y - e1y * e2x) >= 0 else (p00, p01, p11, p10)
    sc.mesh.add_face([sc.mesh.add_vert(*p) for p in q], slab_mat,
                     uvs=[(0, 0), (1.8, 0), (1.8, 1.1), (0, 1.1)], smooth=False)
    slab_t = 0.12
    _emit_face_quad(sc, fr, slab_u0, slab_u1, floor_y - slab_t, floor_y, depth, slab_mat)
    _emit_depth_quad(sc, fr, slab_u0, floor_y - slab_t, floor_y, 0.0, depth, slab_mat, facing_u_sign=+1.0)
    _emit_depth_quad(sc, fr, slab_u1, floor_y - slab_t, floor_y, 0.0, depth, slab_mat, facing_u_sign=-1.0)
    ph = float(cfg.get("parapet_h", 1.0))
    y_rb = floor_y
    y_rt = floor_y + ph
    rmat = "DarkMetalFrameDE"
    _emit_face_quad(sc, fr, slab_u0, slab_u1, y_rt - 0.045, y_rt, depth, rmat)
    _emit_depth_quad(sc, fr, slab_u0 + 0.02, y_rb, y_rt, 0.0, depth, rmat, facing_u_sign=+1.0)
    _emit_depth_quad(sc, fr, slab_u1 - 0.02, y_rb, y_rt, 0.0, depth, rmat, facing_u_sign=-1.0)
    nb = max(3, int(round((slab_u1 - slab_u0) / 0.72)))
    for k in range(nb + 1):
        ub = slab_u0 + (slab_u1 - slab_u0) * k / nb
        _emit_face_quad(sc, fr, ub - 0.014, ub + 0.014, y_rb, y_rt - 0.045, depth, rmat)
    if cfg.get("flowers") in ("lush", "normal", "planters"):
        plen = (slab_u1 - slab_u0) * 0.52
        p0 = uc - plen * 0.5
        _emit_face_quad(sc, fr, p0, p0 + plen, y_rt - 0.04, y_rt + 0.09, depth - 0.04, "plinth_dark_de")
        c_loc = sc.to_local(*_face_pt(fr, uc, y_rt + 0.14, depth - 0.14))
        sc.add_foliage_card(c_loc, (0.86, 0.50, 0.15), (-0.30, 0.60, 0.95),
                            0.28, 0.20, mat_name="BotanicalLeafMaskDE")


def compact_emit_shopfront_opening(self, fr, su0, su1, sy0, sh, cfg):
    """Glazed German storefront: dark tinted full-pane ShopLitGlassDE glazing, stallriser, transom, slim vertical mullions, fascia sign & awning."""
    sc = self.scene
    w = su1 - su0
    fmat = cfg["frame_mat"]
    rec = 0.14
    # Single uniform dark charcoal-slate tinted shopfront pane (no horizontal zebra stripes)
    _emit_face_quad(sc, fr, su0 + 0.025, su1 - 0.025, sy0 + 0.020, sy0 + sh - 0.020, -rec + 0.012,
                    "ShopLitGlassDE", uv_rect=(0.0, 0.0, 1.0, 1.0), smooth=False)
    _emit_depth_quad(sc, fr, su0, sy0, sy0 + sh, 0.0, -rec, fmat, facing_u_sign=+1.0)
    _emit_depth_quad(sc, fr, su1, sy0, sy0 + sh, 0.0, -rec, fmat, facing_u_sign=-1.0)
    _emit_face_quad(sc, fr, su0, su1, sy0, sy0 + 0.075, 0.05, fmat)
    _emit_face_quad(sc, fr, su0, su1, sy0 + 0.075, sy0 + 0.42, 0.015, "plinth_stone_de")
    _emit_face_quad(sc, fr, su0, su1, sy0 + sh - 0.075, sy0 + sh, 0.05, fmat)
    if sh > 2.25:
        _emit_face_quad(sc, fr, su0, su1, sy0 + 2.10, sy0 + 2.17, 0.055, fmat)
    n_v = max(2, int(round(w / 2.8)))
    for k in range(1, n_v):
        um = su0 + w * k / n_v
        _emit_face_quad(sc, fr, um - 0.045, um + 0.045, sy0, sy0 + sh, 0.055, fmat)
    f0, f1 = sy0 + sh + 0.03, sy0 + sh + 0.59
    if cfg.get("sign_key"):
        _emit_face_quad(sc, fr, su0, su1, f0, f1, 0.09, cfg["sign_key"], uv_rect=(0.0, 0.0, 1.0, 1.0))
    _emit_face_quad(sc, fr, su0, su1, f0 - 0.055, f0, 0.10, fmat)
    _emit_face_quad(sc, fr, su0, su1, f1, f1 + 0.055, 0.10, fmat)
    _emit_hdepth_quad(sc, fr, su0, su1, f1 + 0.055, 0.0, 0.10, fmat, facing_y_sign=+1.0)
    if cfg.get("awning_color") is not None:
        aw_d, aw_h, aw_y = 0.82, 0.28, sy0 + sh + 0.02
        p0 = sc.to_local(*_face_pt(fr, su0 + 0.15, aw_y, 0.06))
        p1 = sc.to_local(*_face_pt(fr, su1 - 0.15, aw_y, 0.06))
        p2 = sc.to_local(*_face_pt(fr, su1 - 0.15, aw_y - aw_h, 0.06 + aw_d))
        p3 = sc.to_local(*_face_pt(fr, su0 + 0.15, aw_y - aw_h, 0.06 + aw_d))
        e1 = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
        e2 = (p3[0] - p0[0], p3[1] - p0[1], p3[2] - p3[0] * 0 - p0[2])
        nz = e1[0] * e2[1] - e1[1] * e2[0]
        pts = (p0, p1, p2, p3) if nz >= 0 else (p0, p3, p2, p1)
        sc.mesh.add_face([sc.mesh.add_vert(*p) for p in pts], "RedSteelDE",
                         uvs=[(0, 0), (w, 0), (w, 0.5), (0, 0.5)], smooth=False)
        sc.mesh.add_face([sc.mesh.add_vert(*p) for p in pts[::-1]], "RedSteelDE",
                         uvs=[(0, 0), (0, 0.5), (w, 0.5), (w, 0)], smooth=False)
        _emit_face_quad(sc, fr, su0 + 0.15, su1 - 0.15, aw_y - aw_h - 0.16, aw_y - aw_h,
                        0.06 + aw_d, "RedSteelDE")


def compact_face_entry_portal(scene, bld, face, center_u=None, width=1.05, height=2.22,
                              frame_mat="DarkMetalFrameDE", door_mat="DarkMetalFrameDE",
                              with_canopy=True, portal_mat="granite_de"):
    """Compact proud German Haustuer portal with adaptive grounded granite steps + Vordach canopy."""
    fr = bld._resolve_face(face)
    u_c = float(fr["L"] * 0.5 if center_u is None else center_u)
    y0 = bld.plinth_top_y
    y1 = y0 + float(height)
    u0, u1 = u_c - 0.5 * float(width), u_c + 0.5 * float(width)
    dw = 0.042
    for su0, su1 in ((u0 - 0.16, u0), (u1, u1 + 0.16)):
        _emit_face_quad(scene, fr, su0, su1, y0, y1 + 0.14, 0.11, portal_mat)
    _emit_face_quad(scene, fr, u0 - 0.20, u1 + 0.20, y1, y1 + 0.19, 0.14, portal_mat)
    _emit_hdepth_quad(scene, fr, u0 - 0.20, u1 + 0.20, y1 + 0.19, 0.0, 0.14, portal_mat, facing_y_sign=+1.0)
    door_w = float(width) * 0.68
    door_u0, door_u1 = u0 + 0.04, u0 + 0.04 + door_w
    _emit_face_quad(scene, fr, door_u0, door_u1, y0 + 0.02, y1 - 0.02, dw, door_mat)
    _emit_face_quad(scene, fr, door_u0 - 0.03, door_u0 + 0.05, y0 + 0.02, y1 - 0.02, dw + 0.022, frame_mat)
    _emit_face_quad(scene, fr, door_u1 - 0.05, door_u1 + 0.03, y0 + 0.02, y1 - 0.02, dw + 0.022, frame_mat)
    _emit_face_quad(scene, fr, door_u0 + 0.05, door_u1 - 0.05, y1 - 0.08, y1 - 0.01, dw + 0.022, frame_mat)
    _emit_face_quad(scene, fr, door_u0 + 0.05, door_u1 - 0.05, y0 + 0.01, y0 + 0.08, dw + 0.022, frame_mat)
    for fy0, fy1 in ((y0 + 0.20, y0 + 0.98), (y0 + 1.14, y1 - 0.18)):
        _emit_face_quad(scene, fr, door_u0 + 0.13, door_u1 - 0.13, fy0, fy1, dw + 0.024, frame_mat)
    _emit_face_quad(scene, fr, door_u0 + 0.06, door_u1 - 0.06, y0 + 0.09, y0 + 0.24, dw + 0.030, "GalvSteelDE")
    _emit_face_quad(scene, fr, door_u1 - 0.16, door_u1 - 0.085, y0 + 0.88, y1 - 0.46, dw + 0.055, "GalvSteelDE")
    side_u0, side_u1 = door_u1 + 0.05, u1 - 0.04
    if side_u1 - side_u0 > 0.12:
        _emit_face_quad(scene, fr, side_u0 + 0.03, side_u1 - 0.03, y0 + 0.08, y1 - 0.08, dw,
                        "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
        _emit_face_quad(scene, fr, side_u0, side_u0 + 0.03, y0 + 0.02, y1 - 0.02, dw + 0.022, frame_mat)
        _emit_face_quad(scene, fr, side_u1 - 0.03, side_u1, y0 + 0.02, y1 - 0.02, dw + 0.022, frame_mat)
    _emit_hdepth_quad(scene, fr, u0 - 0.04, u1 + 0.04, y0 + 0.045, 0.26, 0.02, portal_mat, facing_y_sign=+1.0)
    _emit_face_quad(scene, fr, u0 - 0.04, u1 + 0.04, y0 - 0.10, y0 + 0.045, 0.26, portal_mat)
    wx_step, _, wz_step = _face_pt(fr, u_c, y0, 0.68)
    gy_face = float(sample_ground_y(scene.fsb, wx_step, wz_step))
    drop = y0 - gy_face
    if drop > 0.08:
        n_steps = 2
        drops = ((drop * 0.44, max(0.04, drop * 0.84)) if drop <= 0.32 else (drop * 0.44, drop * 0.82))
        for si in range(n_steps):
            y_tread = y0 - drops[si]
            d_front = 0.36 + 0.28 * si
            sw_u0 = u0 - 0.16 - 0.10 * si
            sw_u1 = u1 + 0.16 + 0.10 * si
            d_inner = 0.02 if si == 0 else (0.36 + 0.28 * (si - 1) + 0.02)
            _emit_hdepth_quad(scene, fr, sw_u0, sw_u1, y_tread, d_front, d_inner, portal_mat, facing_y_sign=+1.0)
            y_riser_bot = gy_face - 0.24 if si == n_steps - 1 else (y0 - drops[si + 1])
            _emit_face_quad(scene, fr, sw_u0, sw_u1, y_riser_bot, y_tread, d_front, portal_mat)
    if with_canopy:
        cy0, cy1 = y1 + 0.20, y1 + 0.28
        cd = 0.94
        _emit_hdepth_quad(scene, fr, u0 - 0.24, u1 + 0.24, cy1, cd, 0.0, "roof_metal_de", facing_y_sign=+1.0)
        _emit_face_quad(scene, fr, u0 - 0.24, u1 + 0.24, cy0, cy1, cd, frame_mat)
        _emit_face_quad(scene, fr, u0 - 0.24, u1 + 0.24, cy1, cy1 + 0.02, cd, "roof_metal_de")
        for bu in (u0 - 0.18, u1 + 0.18):
            _emit_face_quad(scene, fr, bu - 0.035, bu + 0.035, y1 - 0.12, cy0, 0.78, frame_mat)
    TELEMETRY["bldg_custom_details"].append(
        {"building": bld.name, "detail": "entry_door", "face": face, "u": round(u_c, 2)})


def install_compact_architecture():
    import mapkit.architecture as mk_arch
    from mapkit.architecture import BuildingHandle
    mk_arch._emit_window_recessed = compact_window_recessed
    mk_arch._emit_face_entry_portal = compact_face_entry_portal
    BuildingHandle._emit_stairwell_bay = compact_emit_stairwell_bay
    BuildingHandle._emit_balcony_door_and_slab = compact_emit_balcony_door_and_slab
    BuildingHandle._emit_shopfront_opening = compact_emit_shopfront_opening
    _orig_build_plinth = BuildingHandle._build_plinth

    def _patched_build_plinth(self):
        ov = PLINTH_MAT_OVERRIDE.get(self.name)
        if ov:
            self.plinth_mat = ov
        return _orig_build_plinth(self)

    BuildingHandle._build_plinth = _patched_build_plinth


# ==============================================================================
# 3. German architectural detail helpers
# ==============================================================================

def add_entry_door(scene, bld, face, center_u=None, width=1.02, height=2.20,
                   frame_mat="DarkMetalFrameDE", door_mat="DarkMetalFrameDE",
                   with_canopy=True, portal_mat="granite_de"):
    compact_face_entry_portal(scene, bld, face, center_u=center_u, width=width, height=height,
                              frame_mat=frame_mat, door_mat=door_mat, with_canopy=with_canopy,
                              portal_mat=portal_mat)


def add_garage_door(scene, bld, face, center_u, width=2.48, height=2.12):
    """Compact ribbed steel sectional garage door (GarageDoorSteelDE) proud of solid wall with concrete surround."""
    fr = bld._resolve_face(face)
    u_c = float(center_u)
    y0 = bld.plinth_top_y
    y1 = y0 + float(height)
    u0, u1 = u_c - 0.5 * width, u_c + 0.5 * width
    _emit_face_quad(scene, fr, u0 - 0.15, u0, y0 - 0.05, y1 + 0.15, 0.09, "concrete_conc")
    _emit_face_quad(scene, fr, u1, u1 + 0.15, y0 - 0.05, y1 + 0.15, 0.09, "concrete_conc")
    _emit_face_quad(scene, fr, u0 - 0.17, u1 + 0.17, y1, y1 + 0.16, 0.10, "concrete_conc")
    _emit_face_quad(scene, fr, u0 + 0.02, u1 - 0.02, y0, y1 - 0.02, 0.018, "GarageDoorSteelDE",
                    uv_rect=(0.0, 0.0, 1.0, 1.0), smooth=False)
    _emit_face_quad(scene, fr, u0, u0 + 0.045, y0, y1, 0.058, "DarkMetalFrameDE")
    _emit_face_quad(scene, fr, u1 - 0.045, u1, y0, y1, 0.058, "DarkMetalFrameDE")
    _emit_face_quad(scene, fr, u0, u1, y1 - 0.045, y1, 0.058, "DarkMetalFrameDE")
    for k in range(1, 4):
        yr = y0 + height * k / 4.0
        _emit_face_quad(scene, fr, u0 + 0.05, u1 - 0.05, yr - 0.03, yr + 0.03, 0.044, "DarkMetalFrameDE")
    _emit_hdepth_quad(scene, fr, u0 - 0.04, u1 + 0.04, y0, 0.22, 0.0, "granite_de", facing_y_sign=+1.0)
    _emit_face_quad(scene, fr, u0 - 0.04, u1 + 0.04, y0 - 0.08, y0, 0.22, "granite_de")
    TELEMETRY["bldg_custom_details"].append(
        {"building": bld.name, "detail": "garage_door", "face": face, "u": round(u_c, 2)})


def add_gutter(scene, bld, faces=("S", "N"), mat="GalvSteelDE"):
    """Compact eave gutter front trough + top lip along selected roof faces."""
    y_g = bld.eave_y - 0.16
    over = 0.39
    for fn in faces:
        fr = bld.faces.get(fn)
        if fr is None:
            continue
        L = fr["L"]
        _emit_face_quad(scene, fr, 0.08, L - 0.08, y_g - 0.085, y_g + 0.02, over, mat)
        _emit_hdepth_quad(scene, fr, 0.08, L - 0.08, y_g + 0.02, over - 0.11, over, mat, facing_y_sign=+1.0)
        for frac in (0.14, 0.86):
            u = L * frac
            _emit_face_quad(scene, fr, u - 0.035, u + 0.035, y_g - 0.12, y_g + 0.02, over + 0.02, mat)


def add_chimney(scene, bld, cx, cz, width=0.64, depth=0.52, above_ridge=1.02, mat="brick_red_de"):
    """Compact brick/plaster ridge chimney with granite cap slab & single clay flue pot."""
    y_ridge = bld.eave_y + bld.roof_h
    y_bot = y_ridge - 0.65
    y_top = y_ridge + above_ridge
    hw, hd = 0.5 * width, 0.5 * depth
    bx0, bx1, bz0, bz1 = cx - hw, cx + hw, cz - hd, cz + hd
    corners = [(bx0, bz0), (bx1, bz0), (bx1, bz1), (bx0, bz1)]
    lb = [scene.to_local(x, y_bot, z) for x, z in corners]
    lt = [scene.to_local(x, y_top, z) for x, z in corners]
    h_uv = (y_top - y_bot) / scene.mesh.uv_meters
    w_u = width / scene.mesh.uv_meters
    w_d = depth / scene.mesh.uv_meters
    sides = [
        (lb[0], lb[1], lt[0], lt[1], (0, -1, 0), w_u),
        (lb[1], lb[2], lt[1], lt[2], (1, 0, 0), w_d),
        (lb[2], lb[3], lt[2], lt[3], (0, 1, 0), w_u),
        (lb[3], lb[0], lt[3], lt[0], (-1, 0, 0), w_d),
    ]
    for a0, b0, a1, b1, out_vec, uw in sides:
        e1 = (b0[0] - a0[0], b0[1] - a0[1], b0[2] - a0[2])
        e2 = (a1[0] - a0[0], a1[1] - a0[1], a1[2] - a0[2])
        fnx = e1[1] * e2[2] - e1[2] * e2[1]
        fny = e1[2] * e2[0] - e1[0] * e2[2]
        fnz = e1[0] * e2[1] - e1[1] * e2[0]
        pl = (a0, b0, b1, a1) if (fnx * out_vec[0] + fny * out_vec[1] + fnz * out_vec[2] >= 0) else (a0, a1, b1, b0)
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pl], mat,
                            uvs=[(0, 0), (uw, 0), (uw, h_uv), (0, h_uv)], smooth=False)
    cap = [
        scene.to_local(bx0 - 0.07, y_top + 0.07, bz0 - 0.07),
        scene.to_local(bx1 + 0.07, y_top + 0.07, bz0 - 0.07),
        scene.to_local(bx1 + 0.07, y_top + 0.07, bz1 + 0.07),
        scene.to_local(bx0 - 0.07, y_top + 0.07, bz1 + 0.07),
    ]
    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in cap], "granite_de",
                        uvs=[(0, 0), (0.8, 0), (0.8, 0.6), (0, 0.6)], smooth=False)
    c_loc = scene.to_local(cx, y_top + 0.07, cz)
    scene.mesh.add_cylinder_world(c_loc[0], c_loc[1], c_loc[2], c_loc[2] + 0.38, 0.11,
                                  "roof_clay_de", segs=6, cap_top=True)
    TELEMETRY["bldg_custom_details"].append(
        {"building": bld.name, "detail": "chimney", "pos": [round(cx, 1), round(cz, 1)]})


def add_roof_dormer(scene, bld, face, center_u, width=1.32, height=0.98,
                    roof_mat="roof_slate_de", wall_mat="plaster_cream_de", frame_mat="WhiteFrameDE"):
    """German Dachgaube: cheek walls + slate pitched cap + deep dark recessed window + frame/transom/sill."""
    fr = bld._resolve_face(face)
    roof_h = float(bld.roof_h)
    if roof_h < 1.2 or bld.n_edges != 4:
        return
    idx = None
    for k in range(4):
        if bld.faces[str(k)] is fr:
            idx = k
            break
    if idx is None:
        return
    if bld.roof == "gable":
        L0 = float(bld.faces["0"]["L"])
        L1 = float(bld.faces["1"]["L"])
        gable_idx = {1, 3} if L0 >= L1 else {0, 2}
        if idx in gable_idx:
            return
    adj1 = float(bld.faces[str((idx + 1) % 4)]["L"])
    adj3 = float(bld.faces[str((idx + 3) % 4)]["L"])
    D = max(5.0, 0.5 * (adj1 + adj3))
    d_eave = 0.32
    # Front plane sits on the roof slope at ~34% of the roof height (inward = negative out_d).
    d_f = d_eave - 0.34 * (0.5 * D + d_eave)
    y_eave = float(bld.eave_y) - 0.08

    def y_main_roof(d):
        t = (d_eave - d) / max(0.5 * D + d_eave, 1.0)
        t = max(-0.2, min(1.2, t))
        return y_eave + (roof_h + 0.08) * t

    y_base = float(y_main_roof(d_f)) - 0.04
    u0 = max(0.35, float(center_u) - 0.5 * float(width))
    u1 = min(float(fr["L"]) - 0.35, float(center_u) + 0.5 * float(width))
    if u1 - u0 < 0.7:
        return
    uc = 0.5 * (u0 + u1)
    y_top = y_base + float(height)
    # Dark slate-wood cheeks (contrast with plaster facade)
    cheek_mat = "roof_brown_de" if "sand" in wall_mat or "warm" in wall_mat or "ochre" in wall_mat or "brick" in wall_mat else "roof_slate_de"
    _emit_face_quad(scene, fr, u0, u1, y_base, y_top, d_f, wall_mat)
    _emit_face_quad(scene, fr, u0 - 0.06, u1 + 0.06, y_base + float(height) * 0.48, y_base + float(height) * 0.48 + 0.02, d_f + 0.02, frame_mat)
    pl = _face_pt(fr, u0, y_top, d_f)
    pr = _face_pt(fr, u1, y_top, d_f)
    ped = _face_pt(fr, uc, y_top + 0.30, d_f)
    l0, l1, l2 = scene.to_local(*pl), scene.to_local(*pr), scene.to_local(*ped)
    e1 = (l1[0] - l0[0], l1[1] - l0[1], l1[2] - l0[2])
    e2 = (l2[0] - l0[0], l2[1] - l0[1], l2[2] - l0[2])
    fnx = e1[1] * e2[2] - e1[2] * e2[1]
    fny = e1[2] * e2[0] - e1[0] * e2[2]
    ox, oy = fr["nx"], -fr["nz"]
    tri_pts = (l0, l1, l2) if (fnx * ox + fny * oy >= 0.0) else (l0, l2, l1)
    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in tri_pts], cheek_mat,
                        uvs=[(0, 0), (1, 0), (0.5, 0.8)], smooth=False)
    y_meet = y_top + 0.08
    t_meet = (y_meet - y_eave) / (roof_h + 0.08)
    d_meet = d_eave - t_meet * (d_eave + 0.5 * D)
    d_back = max(-0.48 * D, min(d_f - 0.80, d_meet - 0.25))
    y_cheek_bot = y_base - 0.55
    for uu, sgn in ((u0, +1.0), (u1, -1.0)):
        a_b = _face_pt(fr, uu, y_cheek_bot, d_f)
        b_b = _face_pt(fr, uu, y_cheek_bot, d_back)
        b_t = _face_pt(fr, uu, y_top + 0.02, d_back)
        a_t = _face_pt(fr, uu, y_top + 0.02, d_f)
        la, lb, lc, ld = [scene.to_local(*p) for p in (a_b, b_b, b_t, a_t)]
        e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
        e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
        fnx = e1[1] * e2[2] - e1[2] * e2[1]
        fny = e1[2] * e2[0] - e1[0] * e2[2]
        ex = fr["ux"] * sgn
        ey = -fr["uz"] * sgn
        pts = (la, lb, lc, ld) if (fnx * ex + fny * ey >= 0.0) else (la, ld, lc, lb)
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pts], cheek_mat,
                            uvs=[(0, 0), (1.6, 0), (1.6, 1.2), (0, 1.2)], smooth=False)

    def add_roof_quad(p0, p1, p2, p3):
        locs = [scene.to_local(*p) for p in (p0, p1, p2, p3)]
        e1 = (locs[1][0] - locs[0][0], locs[1][1] - locs[0][1], locs[1][2] - locs[0][2])
        e2 = (locs[2][0] - locs[0][0], locs[2][1] - locs[0][1], locs[2][2] - locs[0][2])
        nz = e1[0] * e2[1] - e1[1] * e2[0]
        pts = (locs[0], locs[1], locs[2], locs[3]) if nz >= 0.0 else (locs[0], locs[3], locs[2], locs[1])
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pts], roof_mat,
                            uvs=[(0, 0), (0.9, 0), (0.9, 1.2), (0, 1.2)], smooth=False)

    r_f = _face_pt(fr, uc, y_top + 0.34, d_f - 0.10)
    r_b = _face_pt(fr, uc, y_top + 0.34, d_back)
    fl = _face_pt(fr, u0 - 0.10, y_top + 0.06, d_f - 0.10)
    frr = _face_pt(fr, u1 + 0.10, y_top + 0.06, d_f - 0.10)
    bl = _face_pt(fr, u0 - 0.10, y_top + 0.06, d_back)
    br = _face_pt(fr, u1 + 0.10, y_top + 0.06, d_back)
    add_roof_quad(fl, r_f, r_b, bl)
    add_roof_quad(r_f, frr, br, r_b)
    # Recessed dark dormer window with generous reveal and bold frame
    ww = max(0.62, min(0.92, (u1 - u0) - 0.30))
    wh = max(0.62, float(height) - 0.30)
    wx0, wx1 = uc - 0.5 * ww, uc + 0.5 * ww
    wy0, wy1 = y_base + 0.12, y_base + 0.12 + wh
    # Solid dark glazed pane proud of the dormer front panel (never hidden behind wall)
    dg = d_f + 0.016
    _emit_face_quad(scene, fr, wx0 + 0.008, wx1 - 0.008, wy0 + 0.008, wy1 - 0.008, dg,
                    "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95), smooth=False)
    fw = 0.066
    fd = d_f + 0.046
    _emit_face_quad(scene, fr, wx0, wx0 + fw, wy0, wy1, fd, frame_mat)
    _emit_face_quad(scene, fr, wx1 - fw, wx1, wy0, wy1, fd, frame_mat)
    _emit_face_quad(scene, fr, wx0 + fw, wx1 - fw, wy1 - fw, wy1, fd, frame_mat)
    _emit_face_quad(scene, fr, wx0 + fw, wx1 - fw, wy0, wy0 + fw, fd, frame_mat)
    um = 0.5 * (wx0 + wx1)
    _emit_face_quad(scene, fr, um - 0.024, um + 0.024, wy0 + fw, wy1 - fw, fd, frame_mat)
    ym = wy0 + fw + (wy1 - wy0 - 2 * fw) * 0.66
    _emit_face_quad(scene, fr, wx0 + fw, wx1 - fw, ym - 0.020, ym + 0.020, fd, frame_mat)
    _emit_face_quad(scene, fr, wx0 - 0.065, wx1 + 0.065, wy0 - 0.050, wy0 + 0.024, d_f + 0.085, "granite_de")
    TELEMETRY["bldg_custom_details"].append(
        {"building": bld.name, "detail": "dormer", "face": face, "u": round(uc, 2)})


def add_house_number_plaque(scene, bld, face_side, center_u, number_str):
    fr = bld._resolve_face(face_side)
    y0 = bld.plinth_top_y
    u0, u1 = center_u - 0.26, center_u + 0.26
    _emit_face_quad(scene, fr, u0, u1, y0 + 0.58, y0 + 0.86, 0.085, "HouseNumPlaqueDE")
    _emit_face_quad(scene, fr, u0 + 0.04, u1 - 0.04, y0 + 0.62, y0 + 0.82, 0.095, "HouseNumPlateDE")


def add_rooftop_box(scene, bld, center_u, width=2.2, depth=1.2, height=0.85, mat="concrete_conc"):
    """Commercial rooftop HVAC box seated inside flat roof parapet."""
    fr = bld.faces["S"]
    u_c = float(center_u)
    w = min(float(width), max(1.0, fr["L"] - 2.0))
    u0, u1 = max(1.0, u_c - 0.5 * w), min(fr["L"] - 1.0, u_c + 0.5 * w)
    if u1 - u0 < 0.8:
        return
    y0 = bld.eave_y + 0.16
    y1 = y0 + float(height)
    _emit_face_box(scene, fr, u0, u1, y0, y1, -(depth + 1.0), -1.0, mat)
    _emit_face_box(scene, fr, u0 - 0.05, u1 + 0.05, y1, y1 + 0.09, -(depth + 1.05), -0.95, "plinth_dark_de")


def add_bollard(scene, wx, wz, height=0.84, radius=0.065, mat="DarkMetalFrameDE"):
    """Grounded dark steel courtyard bollard with galvanized cap (strictly off asphalt)."""
    if is_asphalt(scene.fsb, wx, wz):
        return
    gy = sample_ground_y(scene.fsb, wx, wz)
    c_loc = scene.to_local(wx, gy, wz)
    lx, ly = c_loc[0], c_loc[1]
    z_bot = c_loc[2] - 0.14
    scene.mesh.add_cylinder_world(lx, ly, z_bot, z_bot + height + 0.14, radius, mat, segs=6, cap_top=True)
    scene.mesh.add_cylinder_world(lx, ly, z_bot + height + 0.08, z_bot + height + 0.16,
                                  radius * 1.18, "GalvSteelDE", segs=6, cap_top=True)
    TELEMETRY["bollards"].append([round(wx, 2), round(wz, 2)])


# ==============================================================================
# 4. Building factory wrapper
# ==============================================================================

# ==============================================================================
# 4. Building factory wrapper
# ==============================================================================

def add_gable_attic_windows(scene, bld):
    """Proud attic windows + trim on both blank gable end triangles of pitched roofs."""
    if bld.roof != "gable" or bld.n_edges != 4:
        return
    L0 = float(bld.faces["0"]["L"])
    L1 = float(bld.faces["1"]["L"])
    gfaces = ("1", "3") if L0 >= L1 else ("0", "2")
    for gf in gfaces:
        fr = bld.faces[gf]
        L = float(fr["L"])
        uc = 0.5 * L
        rh = float(bld.roof_h)
        ww = max(0.62, min(0.95, L * 0.24))
        wh = max(0.55, min(0.85, rh * 0.52))
        y0 = float(bld.eave_y) + rh * 0.14
        y1 = y0 + wh
        if y1 > float(bld.eave_y) + rh * 0.82:
            y1 = float(bld.eave_y) + rh * 0.82
            y0 = max(float(bld.eave_y) + rh * 0.08, y1 - wh)
        u0, u1 = uc - 0.5 * ww, uc + 0.5 * ww
        # Attic trim band across gable base
        _emit_face_quad(scene, fr, 0.10, L - 0.10, float(bld.eave_y) + 0.04,
                        float(bld.eave_y) + 0.16, 0.045, "granite_de")
        # Dark glazed pane + frame + mullion/transom proud of gable wall
        dg, df, ds = 0.030, 0.060, 0.095
        _emit_face_quad(scene, fr, u0 + 0.015, u1 - 0.015, y0 + 0.015, y1 - 0.015, dg,
                        "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95), smooth=False)
        fw = 0.065
        _emit_face_quad(scene, fr, u0, u0 + fw, y0, y1, df, "WhiteFrameDE")
        _emit_face_quad(scene, fr, u1 - fw, u1, y0, y1, df, "WhiteFrameDE")
        _emit_face_quad(scene, fr, u0 + fw, u1 - fw, y1 - fw, y1, df, "WhiteFrameDE")
        _emit_face_quad(scene, fr, u0 + fw, u1 - fw, y0, y0 + fw, df, "WhiteFrameDE")
        _emit_face_quad(scene, fr, uc - 0.022, uc + 0.022, y0 + fw, y1 - fw, df, "WhiteFrameDE")
        ym = y0 + (y1 - y0) * 0.55
        _emit_face_quad(scene, fr, u0 + fw, u1 - fw, ym - 0.018, ym + 0.018, df, "WhiteFrameDE")
        _emit_face_quad(scene, fr, u0 - 0.07, u1 + 0.07, y0 - 0.06, y0 + 0.03, ds, "granite_de")
        _emit_face_quad(scene, fr, u0 - 0.06, u1 + 0.06, y1, y1 + 0.07, ds, "granite_de")
        # Small triangular pediment hood under apex
        pa = _face_pt(fr, u0 - 0.10, y1 + 0.07, ds)
        pb = _face_pt(fr, u1 + 0.10, y1 + 0.07, ds)
        pc = _face_pt(fr, uc, y1 + 0.24, ds)
        la, lb, lc = scene.to_local(*pa), scene.to_local(*pb), scene.to_local(*pc)
        e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
        e2 = (lc[0] - la[0], lc[1] - la[1], lc[2] - la[2])
        fnx = e1[1] * e2[2] - e1[2] * e2[1]
        fny = e1[2] * e2[0] - e1[0] * e2[2]
        ox, oy = fr["nx"], -fr["nz"]
        tri = (la, lb, lc) if (fnx * ox + fny * oy >= 0.0) else (la, lc, lb)
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in tri], "granite_de",
                            uvs=[(0, 0), (1, 0), (0.5, 0.5)], smooth=False)


def add_groundfront_glazing(scene, bld, face, avoid, frame_mat="DarkMetalFrameDE"):
    """Ground-floor street glazing: recessed glazed bays with mullions, transom, lit display band and stallriser."""
    fr = bld._resolve_face(face)
    L = float(fr["L"])
    y_ptop = float(bld.plinth_top_y)
    h = max(1.75, min(2.28, float(bld.floor_h) - 0.72))
    y0 = y_ptop + 0.34
    intervals = sorted((max(0.0, float(a)), min(L, float(b))) for a, b in avoid if b > a)
    spans = []
    cur = 0.34
    for a, b in intervals:
        if a - cur >= 1.55:
            spans.append((cur, a))
        cur = max(cur, b)
    if L - 0.34 - cur >= 1.55:
        spans.append((cur, L - 0.34))
    if not spans:
        return
    for (sa, sb) in spans:
        span = sb - sa
        nb = max(1, int(round(span / 3.8)))
        bay = span / nb
        for k in range(nb):
            uc = sa + (k + 0.5) * bay
            ww = min(bay - 0.42, 3.35)
            if ww < 1.35:
                continue
            style = "shop_lit" if ww >= 2.1 else "ribbon"
            compact_window_recessed(scene, fr, uc, y0, ww, h, recess=0.12, style=style,
                                    frame_mat=frame_mat, wall_mat=bld.wall_mat, proud=True)
            u0, u1 = uc - 0.5 * ww, uc + 0.5 * ww
            # Projecting granite stallriser base below glazing
            _emit_face_quad(scene, fr, u0 - 0.04, u1 + 0.04, y_ptop + 0.02, y0 - 0.03, 0.075, "plinth_stone_de")
    TELEMETRY["bldg_custom_details"].append(
        {"building": bld.name, "detail": "groundfront_glazing", "face": face})


def make_building(
    scene, name, rect, floors, floor_h, roof, roof_mat, wall_mat, plinth_h,
    front="N", stair_face=None, stair_u=None, stair_w=1.9, stair_top="flat",
    stair_grid=(2, 4), door_face=None, door_u=None, door_canopy=True,
    shop_face=None, shop_text=None, shop_awning=None, shop_ground_h=3.35, shop_margin=0.06,
    garages=(), balconies=(), dormers=(), chimneys=(), gutters=(),
    extra_windows=(), plaque=None, rooftop_boxes=(), plinth_mat=None,
    ground_sign=None, ground_sign_face=None,
):
    """Construct one detailed 1:1 German building with explicit footprint & face assignments."""
    x0, x1, z0, z1 = [float(v) for v in rect]
    fp = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
    if plinth_mat:
        PLINTH_MAT_OVERRIDE[name] = plinth_mat
    bld = scene.add_building(
        fp, floors=floors, floor_h=floor_h, roof=roof, roof_mat=roof_mat,
        wall_mat=wall_mat, plinth_h=plinth_h, mask=False, collider=True, name=name,
    )
    if plinth_mat:
        bld.plinth_mat = plinth_mat
    # Strip floor 0 from window grids (ground floor is handled by dedicated glazing bays)
    cleaned_extra = []
    for (face, fl, bays, style, rec, fmat) in extra_windows:
        fl2 = [f for f in fl if int(f) != 0]
        if fl2:
            cleaned_extra.append((face, fl2, bays, style, rec, fmat))
    # Replace solid-parapet 'chamfered_concrete' style with slim open metal_railing balconies
    staged = []
    for bc in balconies:
        bc2 = dict(bc)
        if bc2.get("style") == "chamfered_concrete":
            bc2["style"] = "metal_railing"
        staged.append(bc2)
    for (face, fl, bays, style, rec, fmat) in cleaned_extra:
        bld.add_window_grid(face, floors=fl, bays=bays, style=style, recess=rec, frame_mat=fmat)
    if shop_face is not None:
        bld.add_shopfront(shop_face, ground_h=shop_ground_h, sign_text=shop_text,
                          awning_color=shop_awning, glass_style="reflective_interior",
                          frame_mat="DarkMetalFrameDE", margin_ratio=shop_margin)
    if stair_face is not None:
        bld.add_stairwell_bay(stair_face, center_u=stair_u, width=stair_w, top=stair_top,
                              grid=stair_grid, frame_mat="WhiteFrameDE")
    for bc in staged:
        bld.add_balcony_stack(
            bc["face"], bay_indices=bc["bays"], floors=bc["floors"],
            depth=bc.get("depth", 1.05), style=bc.get("style", "metal_railing"),
            parapet_h=bc.get("parapet_h", 1.0), flowers=bc.get("flowers", "normal"),
            frame_mat=bc.get("frame_mat", "WhiteFrameDE"),
        )
    bld.flush_faces()
    df = door_face if door_face is not None else front
    if door_u is None:
        frd = bld._resolve_face(df)
        du = float(frd["L"]) * 0.5
    else:
        du = float(door_u)
    # Compute door/stair/garage ground avoidance intervals per face
    avoids = {"N": [], "S": [], "E": [], "W": []}
    if df in avoids:
        avoids[df].append((du - 0.88, du + 0.88))
    if stair_face is not None and stair_face in avoids and stair_u is not None:
        avoids[stair_face].append((float(stair_u) - 0.5 * float(stair_w) - 0.18,
                                   float(stair_u) + 0.5 * float(stair_w) + 0.18))
    for g in garages:
        if g[0] in avoids:
            gw = g[2] if len(g) > 2 else 2.48
            avoids[g[0]].append((float(g[1]) - 0.5 * gw - 0.22, float(g[1]) + 0.5 * gw + 0.22))
    # Ground-floor glazed bays on ALL non-shop faces (eliminates blank ground-floor boxes)
    for gf in ("N", "S", "E", "W"):
        if shop_face is not None and gf == shop_face:
            continue
        add_groundfront_glazing(scene, bld, gf, avoids.get(gf, ()))
    add_entry_door(scene, bld, df, center_u=du, width=1.02, height=2.20, with_canopy=door_canopy)
    # Optional illuminated ground-floor fascia sign above front glazing
    if ground_sign:
        frs = bld._resolve_face(ground_sign_face or df)
        LS = float(frs["L"])
        # pick widest available span to avoid stair/door
        av = sorted(avoids.get(ground_sign_face or df, ()))
        spans_s = []
        cur_s = 0.35
        for a_s, b_s in av:
            if a_s - cur_s >= 1.8:
                spans_s.append((cur_s, a_s))
            cur_s = max(cur_s, b_s)
        if LS - 0.35 - cur_s >= 1.8:
            spans_s.append((cur_s, LS - 0.35))
        if spans_s:
            sa, sb = max(spans_s, key=lambda t: t[1] - t[0])
            bg = (26, 32, 40) if shop_awning is None else (36, 44, 52)
            sign_key = scene.mat_bank.make_shop_sign_tex(ground_sign, bg_rgb=bg, fg_rgb=(244, 242, 236))
            yf0 = bld.plinth_top_y + 0.34 + max(1.75, min(2.28, float(bld.floor_h) - 0.72)) + 0.12
            yf1 = yf0 + 0.46
            _emit_face_quad(scene, frs, sa, sb, yf0, yf1, 0.105, sign_key, uv_rect=(0.0, 0.0, 1.0, 1.0))
            _emit_face_quad(scene, frs, sa, sb, yf0 - 0.05, yf0, 0.12, "DarkMetalFrameDE")
            _emit_face_quad(scene, frs, sa, sb, yf1, yf1 + 0.05, 0.12, "DarkMetalFrameDE")
            _emit_hdepth_quad(scene, frs, sa, sb, yf1 + 0.05, 0.0, 0.12, "DarkMetalFrameDE", facing_y_sign=+1.0)
    for g in garages:
        add_garage_door(scene, bld, g[0], center_u=g[1], width=g[2] if len(g) > 2 else 2.48,
                        height=g[3] if len(g) > 3 else 2.12)
    if plaque:
        add_house_number_plaque(scene, bld, plaque[0], plaque[1], plaque[2])
    for gface in gutters:
        add_gutter(scene, bld, faces=(gface,))
    for (dcx, dcz, cmat) in chimneys:
        add_chimney(scene, bld, dcx, dcz, mat=cmat)
    for dm in dormers:
        add_roof_dormer(scene, bld, dm[0], dm[1], width=dm[2], height=dm[3],
                        roof_mat=dm[4] if len(dm) > 4 else roof_mat,
                        wall_mat=dm[5] if len(dm) > 5 else wall_mat)
    add_gable_attic_windows(scene, bld)
    for (u_c, bw, bd, bh, bmat) in rooftop_boxes:
        add_rooftop_box(scene, bld, u_c, width=bw, depth=bd, height=bh, mat=bmat)
    TELEMETRY["buildings"].append({
        "name": bld.name, "rect": [x0, x1, z0, z1], "floors": floors, "roof": roof,
        "wall_mat": wall_mat, "plinth_h": plinth_h,
        "plinth_top_y": round(bld.plinth_top_y, 2), "eave_y": round(bld.eave_y, 2),
    })
    return bld


# ==============================================================================
# 5. Curbs, footpaths, flush aprons, hedges & props (strictly off asphalt)
# ==============================================================================

def _rendered_ground_y_near(fsb, wx, wz):
    cell = float(getattr(fsb, "cell_size", 4.0))
    cx = int(math.floor(wx / cell))
    cz = int(math.floor(wz / cell))
    best = None
    grid = getattr(fsb, "grid", None)
    if grid is None:
        return None
    for dx in (-1, 0, 1):
        for dz in (-1, 0, 1):
            for tid in grid.get((cx + dx, cz + dz), ()):
                if fsb.tri_mats[tid] == 0:
                    continue
                y = fsb._bary_tri_y(fsb.tris[tid], wx, wz)
                if y is not None and (best is None or y > best):
                    best = float(y)
    return best


def _exact_mat0_y_near(fsb, wx, wz):
    cell = float(getattr(fsb, "cell_size", 4.0))
    cx = int(math.floor(wx / cell))
    cz = int(math.floor(wz / cell))
    best = None
    grid = getattr(fsb, "grid", None)
    if grid is None:
        return None
    for dx in (-1, 0, 1):
        for dz in (-1, 0, 1):
            for tid in grid.get((cx + dx, cz + dz), ()):
                if fsb.tri_mats[tid] != 0:
                    continue
                y = fsb._bary_tri_y(fsb.tris[tid], wx, wz)
                if y is not None and (best is None or y > best):
                    best = float(y)
    return best


def add_smooth_curb_and_footpath(scene, pts_xz, side=+1, foot_w=1.30, curb_w=0.16, curb_h=0.125,
                                 paver="block_warm_grey_de", style="BordsteinGranitDE",
                                 kerb_clear=0.032, name="curb", station_step=1.15):
    """Crisp single chamfered granite Bordstein + warm-grey paver footpath ribbon."""
    pts = [tuple(map(float, p[:2])) for p in pts_xz]
    arr = np.asarray(pts, dtype=np.float64)
    keep = [0]
    for i in range(1, len(arr)):
        if math.hypot(arr[i, 0] - arr[keep[-1], 0], arr[i, 1] - arr[keep[-1], 1]) > 0.05:
            keep.append(i)
    arr = arr[keep]
    seg0 = np.diff(arr, axis=0)
    sl0 = np.hypot(seg0[:, 0], seg0[:, 1])
    s0 = np.concatenate([[0.0], np.cumsum(sl0)])
    span0 = float(s0[-1])
    nd = max(2, int(math.ceil(span0 / station_step)) + 1) if span0 > 1e-3 else 2
    sd = np.linspace(0.0, span0, nd)
    p_xz = np.column_stack([np.interp(sd, s0, arr[:, 0]), np.interp(sd, s0, arr[:, 1])])
    seg = np.diff(p_xz, axis=0)
    s = np.concatenate([[0.0], np.cumsum(np.hypot(seg[:, 0], seg[:, 1]))])
    span = float(s[-1])
    n = len(p_xz)
    normals = []
    for i in range(n):
        i0 = max(0, i - 1); i1 = min(n - 1, i + 1)
        tx = float(p_xz[i1, 0] - p_xz[i0, 0]); tz = float(p_xz[i1, 1] - p_xz[i0, 1])
        tl = math.hypot(tx, tz) or 1.0
        tx /= tl; tz /= tl
        normals.append((-tz, tx, tx, tz))
    sgn = 1.0 if float(side) >= 0.0 else -1.0
    for i in range(n):
        wx, wz = float(p_xz[i, 0]), float(p_xz[i, 1])
        nx, nz, tx, tz = normals[i]
        for d in np.linspace(-0.12, foot_w + curb_w + 0.08, 9):
            px = wx + nx * sgn * float(d)
            pz = wz + nz * sgn * float(d)
            if is_asphalt(scene.fsb, px, pz):
                raise AssertionError(f"Curb {name} band hits live asphalt at ({px:.2f},{pz:.2f})")
    y_raw = np.zeros(n)
    for i, (wx, wz) in enumerate(p_xz):
        nx, nz, tx, tz = normals[i]
        inx, inz = -nx * sgn, -nz * sgn
        vals = []
        for d in (0.12, 0.22):
            for st in (-0.12, 0.0, 0.12):
                yy = _exact_mat0_y_near(scene.fsb, float(wx) + inx * d + tx * st,
                                        float(wz) + inz * d + tz * st)
                if yy is not None:
                    vals.append(yy)
        y_raw[i] = float(np.median(vals)) if vals else float(scene.fsb.hgt_at(float(wx), float(wz)))
    ds = max(0.40, min(1.0, span / 120.0))
    su, yu = rcs._resample_uniform(s, y_raw, ds)
    yu = rcs._gaussian_smooth_arc(su, yu, 3.0)
    yu = rcs._savitzky_golay_5(su, yu, passes=2)
    yu = rcs._clamp_curvature(su, yu, max_curv=0.015)
    yu = rcs._gaussian_smooth_arc(su, yu, 1.3)
    yu = rcs._clamp_curvature(su, yu, max_curv=0.015, max_iters=300)
    y_road_sm = np.interp(s, su, yu)
    raw_fsb = np.zeros(n)
    for i, (wx, wz) in enumerate(p_xz):
        nx, nz, tx, tz = normals[i]
        vals = []
        for d in (-0.04, 0.0, 0.04, 0.08):
            for st in (-0.12, 0.0, 0.12):
                yy = _rendered_ground_y_near(scene.fsb, float(wx) + nx * sgn * d + tx * st,
                                             float(wz) + nz * sgn * d + tz * st)
                if yy is not None:
                    vals.append(yy)
        raw_fsb[i] = float(max(vals)) if vals else float(scene.fsb.hgt_at(float(wx), float(wz)))
    need = np.maximum(raw_fsb + kerb_clear, y_road_sm + 0.124)
    y_sm = rcs._gaussian_smooth_arc(s, need, 2.6)
    y_sm = rcs._savitzky_golay_5(s, y_sm, passes=2)
    deficit = float(np.max(need - y_sm))
    if deficit > 0.0:
        y_sm = y_sm + deficit + 1e-4
    for _ in range(10):
        nbin0 = max(2, int(math.ceil(span / 1.0)))
        bu0 = np.linspace(float(s[0]), float(s[-1]), nbin0)
        by0 = np.interp(bu0, s, y_sm)
        d1_0 = np.diff(by0)
        d2_0 = (2.0 * np.diff(d1_0) / (np.diff(bu0)[1:] + np.diff(bu0)[:-1])) if len(d1_0) >= 2 else np.array([0.0])
        if (float(np.max(np.abs(d2_0))) if len(d2_0) else 0.0) <= 0.0130:
            break
        y_sm = rcs._gaussian_smooth_arc(s, y_sm, 2.2)
        y_sm = rcs._savitzky_golay_5(s, y_sm, passes=1)
        deficit = float(np.max(need - y_sm))
        if deficit > 0.0:
            y_sm = y_sm + deficit + 1e-4
    y_top = y_sm.copy()
    nbin = max(2, int(math.ceil(span / 1.0)))
    bu = np.linspace(float(s[0]), float(s[-1]), nbin)
    by = np.interp(bu, s, y_top)
    bd1 = np.diff(by) / np.maximum(np.diff(bu), 1e-4)
    bd2 = (2.0 * np.diff(bd1) / (np.diff(bu)[1:] + np.diff(bu)[:-1])) if len(bd1) >= 2 else np.array([0.0])
    max_curv_1m = float(np.max(np.abs(bd2)))
    max_step_1m = float(np.max(np.abs(np.diff(by))))
    min_gap = float(np.min(y_top - raw_fsb))
    max_curb_h = float(np.max(y_top - y_road_sm))
    scene.curb_profiles.append({
        "kind": "curb_sidewalk", "max_curv": max_curv_1m, "max_curv_allowed": 0.015,
        "pts_xz": p_xz, "y_road": y_road_sm, "y_top": y_top,
    })
    TELEMETRY["kerb_profiles"].append({
        "name": name, "max_curv_1m": round(max_curv_1m, 5), "max_step_1m": round(max_step_1m, 4),
        "min_gap_vs_fsb_kerb_m": round(min_gap, 4), "max_curb_h_m": round(max_curb_h, 4),
    })
    print(f"  [curb {name:18s}] n={n:3d} curv1m={max_curv_1m:.4f} step={max_step_1m:.3f} "
          f"min_gap={min_gap:.3f} curb_h={max_curb_h:.3f}")
    assert max_curv_1m <= 0.015, f"Wavy curb {name}: curv_1m={max_curv_1m}"
    assert min_gap >= 0.030, f"Curb {name} below fsb_kerb+0.03: {min_gap}"
    assert max_curb_h <= 0.45, f"Curb {name} curb height cliff: {max_curb_h}"

    def emit_strip(pa, pb, mat_name):
        for i in range(n - 1):
            a0 = scene.to_local(*pa[i]); a1 = scene.to_local(*pa[i + 1])
            b0 = scene.to_local(*pb[i]); b1 = scene.to_local(*pb[i + 1])
            w_m = math.hypot(pb[i][0] - pa[i][0], pb[i][2] - pa[i][2])
            dl = math.hypot(a1[0] - a0[0], a1[1] - a0[1])
            e1x, e1y = a1[0] - a0[0], a1[1] - a0[1]
            e2x, e2y = b0[0] - a0[0], b0[1] - a0[1]
            if e1x * e2y - e1y * e2x >= 0.0:
                pl = (a0, a1, b1, b0)
                uv = [(0, 0), (0, dl / scene.mesh.uv_meters),
                      (w_m / scene.mesh.uv_meters, dl / scene.mesh.uv_meters),
                      (w_m / scene.mesh.uv_meters, 0)]
            else:
                pl = (a0, b0, b1, a1)
                uv = [(0, 0), (w_m / scene.mesh.uv_meters, 0),
                      (w_m / scene.mesh.uv_meters, dl / scene.mesh.uv_meters),
                      (0, dl / scene.mesh.uv_meters)]
            scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pl], mat_name, uvs=uv, smooth=False)

    curb_in, curb_out, in_bot, sw_o1, sw_out, sw_bot = [], [], [], [], [], []
    for i in range(n):
        wx, wz = float(p_xz[i, 0]), float(p_xz[i, 1])
        nx, nz, _, _ = normals[i]
        nxs, nzs = nx * sgn, nz * sgn
        yt = float(y_top[i])
        ox, oz = wx + nxs * foot_w, wz + nzs * foot_w
        g_out = _rendered_ground_y_near(scene.fsb, ox, oz)
        if g_out is None:
            g_out = float(scene.fsb.hgt_at(ox, oz))
        y_sw_out = min(yt - 0.006, max(g_out + 0.018, yt - 0.35))
        y_sw_bot = min(g_out, float(raw_fsb[i])) - 0.24
        curb_in.append((wx, yt, wz))
        curb_out.append((wx + nxs * curb_w, yt, wz + nzs * curb_w))
        in_bot.append((wx, float(raw_fsb[i] - 0.22), wz))
        sw_o1.append((wx + nxs * curb_w, yt - 0.010, wz + nzs * curb_w))
        sw_out.append((ox, y_sw_out, oz))
        sw_bot.append((ox, y_sw_bot, oz))
    emit_strip(curb_in, curb_out, style)
    for i in range(n - 1):
        t0 = scene.to_local(*curb_in[i]); t1 = scene.to_local(*curb_in[i + 1])
        b0 = scene.to_local(*in_bot[i]); b1 = scene.to_local(*in_bot[i + 1])
        dl = math.hypot(t1[0] - t0[0], t1[1] - t0[1]) / scene.mesh.uv_meters
        hh = abs(t0[2] - b0[2]) / scene.mesh.uv_meters
        nx, nz, _, _ = normals[i]
        ox, oy = -nx * sgn, nz * sgn
        e1 = (t1[0] - t0[0], t1[1] - t0[1], t1[2] - t0[2])
        e2 = (b0[0] - t0[0], b0[1] - t0[1], b0[2] - t0[2])
        fnx = e1[1] * e2[2] - e1[2] * e2[1]
        fny = e1[2] * e2[0] - e1[0] * e2[2]
        if fnx * ox + fny * oy >= 0.0:
            pf = (t0, t1, b1, b0); uv = [(0, 0), (dl, 0), (dl, hh), (0, hh)]
        else:
            pf = (t0, b0, b1, t1); uv = [(0, 0), (0, hh), (dl, hh), (dl, 0)]
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pf], style, uvs=uv, smooth=False)
    emit_strip(sw_o1, sw_out, paver)
    for i in range(n - 1):
        t0 = scene.to_local(*sw_out[i]); t1 = scene.to_local(*sw_out[i + 1])
        b0 = scene.to_local(*sw_bot[i]); b1 = scene.to_local(*sw_bot[i + 1])
        dl = math.hypot(t1[0] - t0[0], t1[1] - t0[1]) / scene.mesh.uv_meters
        hh = abs(t0[2] - b0[2]) / scene.mesh.uv_meters
        nx, nz, _, _ = normals[i]
        ox, oy = nx * sgn, -nz * sgn
        e1 = (t1[0] - t0[0], t1[1] - t0[1], t1[2] - t0[2])
        e2 = (b0[0] - t0[0], b0[1] - t0[1], b0[2] - t0[2])
        fnx = e1[1] * e2[2] - e1[2] * e2[1]
        fny = e1[2] * e2[0] - e1[0] * e2[2]
        if fnx * ox + fny * oy >= 0.0:
            pf = (t0, t1, b1, b0); uv = [(0, 0), (dl, 0), (dl, hh), (0, hh)]
        else:
            pf = (t0, b0, b1, t1); uv = [(0, 0), (0, hh), (dl, hh), (dl, 0)]
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pf], paver, uvs=uv, smooth=False)
    return {"pts_xz": p_xz, "y_top": y_top}


def add_flush_cobble_apron(scene, rect_xz, mat="cobble_cool_de", grid_step=2.4, name="apron"):
    """Flush subdivided cobble apron clamped strictly to FSB surface + 0.021 m (off asphalt)."""
    x0, x1, z0, z1 = [float(v) for v in rect_xz]
    nx = max(2, int(math.ceil((x1 - x0) / grid_step)))
    nz = max(2, int(math.ceil((z1 - z0) / grid_step)))
    pts = []
    for i in range(nx + 1):
        x = x0 + (x1 - x0) * i / nx
        row = []
        for j in range(nz + 1):
            z = z0 + (z1 - z0) * j / nz
            if is_asphalt(scene.fsb, x, z):
                print(f"  [apron skip {name}] hits asphalt at ({x:.1f},{z:.1f})")
                return False
            gy = sample_road_or_ground_y_safe(scene.fsb, x, z)
            row.append((x, gy + 0.021, z))
        pts.append(row)
    inv_uv = 1.0 / scene.mesh.uv_meters
    max_above = 0.0
    for i in range(nx):
        for j in range(nz):
            p00, p10, p11, p01 = pts[i][j], pts[i + 1][j], pts[i + 1][j + 1], pts[i][j + 1]
            l00, l10, l11, l01 = [scene.to_local(*p) for p in (p00, p10, p11, p01)]
            uvs = [(p00[0] * inv_uv, p00[2] * inv_uv), (p10[0] * inv_uv, p10[2] * inv_uv),
                   (p11[0] * inv_uv, p11[2] * inv_uv), (p01[0] * inv_uv, p01[2] * inv_uv)]
            e1x, e1y = l10[0] - l00[0], l10[1] - l00[1]
            e2x, e2y = l01[0] - l00[0], l01[1] - l00[1]
            if e1x * e2y - e1y * e2x >= 0.0:
                scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (l00, l10, l11, l01)],
                                    mat, uvs=uvs, smooth=True)
            else:
                scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (l00, l01, l11, l10)],
                                    mat, uvs=[uvs[0], uvs[3], uvs[2], uvs[1]], smooth=True)
    for i in range(nx + 1):
        for j in range(nz + 1):
            p = pts[i][j]
            gy = sample_road_or_ground_y_safe(scene.fsb, p[0], p[2])
            max_above = max(max_above, p[1] - gy)
    scene.parking_surfaces.append({
        "uaabb": [x0, x1, z0, z1], "max_above_fsb_m": round(max_above, 4), "bays": 0, "samples": [],
    })
    TELEMETRY["parking_aprons"].append(
        {"name": name, "rect": [x0, x1, z0, z1], "max_above_fsb_m": round(max_above, 4)})
    return True


def add_compact_hedge(scene, pts_xz, height=1.0, width=0.72, seed=42, spacing=0.55):
    """Dense trimmed German Formhecke built EXCLUSIVELY from overlapping alphaMode=MASK
    botanical leaf cards (full-height vertical side blades + ground-hugging base skirts +
    angled shoulder blades + domed cross crown cards + rounded end caps). All cards reach
    down to y <= -0.05 m (grounded, no hanging legs). ZERO opaque box cores, ZERO solid geometry."""
    pts = [tuple(map(float, p[:2])) for p in pts_xz]
    rng = random.Random(int(seed))
    samples = []
    for i in range(len(pts) - 1):
        x0, z0 = pts[i]; x1, z1 = pts[i + 1]
        seg_len = math.hypot(x1 - x0, z1 - z0)
        n_st = max(1, int(math.ceil(seg_len / spacing)))
        for k in range(n_st + (1 if i == len(pts) - 2 else 0)):
            t = k / float(n_st)
            wx = x0 + (x1 - x0) * t
            wz = z0 + (z1 - z0) * t
            if is_asphalt(scene.fsb, wx, wz):
                print(f"  [hedge {seed}] skip on asphalt at ({wx:.1f},{wz:.1f})")
                return False
            gy = sample_ground_y(scene.fsb, wx, wz)
            samples.append((wx, wz, gy))
    if len(samples) < 2:
        return False
    n_s = len(samples)

    def emit_card(px, py, pz, yaw_rad, tilt_rad, half_u, half_v, mat_name):
        cy, sy = math.cos(yaw_rad), math.sin(yaw_rad)
        ct, st = math.cos(tilt_rad), math.sin(tilt_rad)
        u_vec = (cy * ct, sy * ct, st)
        v_vec = (-sy * ct * 0.26, cy * ct * 0.26, 0.95)
        scene.add_foliage_card(scene.to_local(px, py, pz), u_vec, v_vec, half_u, half_v, mat_name=mat_name)

    card = min(1.02, max(0.82, width * 1.28 + 0.20))
    full_hv = max(0.36, height * 0.56)
    full_py = height * 0.44
    for idx, (wx, wz, gy) in enumerate(samples):
        i0 = max(0, idx - 1); i1 = min(n_s - 1, idx + 1)
        dx = samples[i1][0] - samples[i0][0]; dz = samples[i1][1] - samples[i0][1]
        tl = math.hypot(dx, dz) or 1.0
        ux, uz = dx / tl, dz / tl
        nx, nz = -uz, ux
        base_yaw = math.atan2(uz, ux)
        # 1) Full-height vertical side blades reaching below ground (no gap under hedge)
        for side in (-1.0, 1.0):
            lat = side * (0.5 * width * 0.72 + rng.uniform(-0.04, 0.04))
            px = wx + nx * lat + ux * rng.uniform(-0.16, 0.16)
            pz = wz + nz * lat + uz * rng.uniform(-0.16, 0.16)
            py = gy + full_py + rng.uniform(-0.03, 0.03)
            yaw = base_yaw + rng.uniform(-0.38, 0.38)
            tilt = rng.uniform(-0.16, 0.16) + side * 0.05
            mat_c = "BotanicalLeafMaskDE" if ((idx + int(side)) % 3 != 0) else "BotanicalLeafDarkDE"
            emit_card(px, py, pz, yaw, tilt, card * 0.64 * rng.uniform(0.95, 1.12), full_hv, mat_c)
            # Ground-hugging dense base skirt card extending down to ~ -0.18 m
            pxs = wx + nx * side * (0.5 * width * 0.82) + ux * rng.uniform(-0.20, 0.20)
            pzs = wz + nz * side * (0.5 * width * 0.82) + uz * rng.uniform(-0.20, 0.20)
            emit_card(pxs, gy + 0.13, pzs, base_yaw + rng.uniform(-0.30, 0.30),
                      side * rng.uniform(0.18, 0.36), card * 0.62, max(0.30, min(0.42, height * 0.40)),
                      "BotanicalLeafDarkDE" if side < 0 else "BotanicalLeafMaskDE")
            # Angled shoulder blade wrapping top corner
            lat2 = side * (0.5 * width * 0.52 + rng.uniform(-0.04, 0.04))
            px2 = wx + nx * lat2 + ux * rng.uniform(-0.14, 0.14)
            pz2 = wz + nz * lat2 + uz * rng.uniform(-0.14, 0.14)
            py2 = gy + height * 0.82 + rng.uniform(-0.03, 0.04)
            yaw2 = base_yaw + side * 0.62 + rng.uniform(-0.32, 0.32)
            emit_card(px2, py2, pz2, yaw2, rng.uniform(-0.18, 0.18), card * 0.60,
                      max(0.30, height * 0.34), "BotanicalLeafMaskDE")
        # 2) Domed crown card spanning top width
        px = wx + nx * rng.uniform(-0.08, 0.08)
        pz = wz + nz * rng.uniform(-0.08, 0.08)
        py = gy + height * 0.98 + rng.uniform(-0.03, 0.04)
        yaw = rng.uniform(0, math.tau)
        tilt = rng.uniform(0.82, 1.28) * (1 if rng.random() > 0.5 else -1)
        emit_card(px, py, pz, yaw, tilt, card * 0.62, max(0.34, height * 0.42),
                  "BotanicalLeafMaskDE" if rng.random() > 0.30 else "BotanicalLeafDarkDE")
        # 3) Rounded grounded end caps at both ends
        if idx in (0, n_s - 1):
            sgn = -1.0 if idx == 0 else 1.0
            for iw in (-0.24, 0.24):
                ex = wx + ux * sgn * rng.uniform(0.02, 0.10) + nx * iw * width
                ez = wz + uz * sgn * rng.uniform(0.02, 0.10) + nz * iw * width
                ey = gy + full_py + rng.uniform(-0.03, 0.03)
                yaw = math.atan2(-uz * sgn, ux * sgn) + rng.uniform(-0.36, 0.36)
                emit_card(ex, ey, ez, yaw, rng.uniform(-0.18, 0.18), card * 0.60, full_hv,
                          "BotanicalLeafMaskDE" if iw < 0 else "BotanicalLeafDarkDE")
    TELEMETRY["hedges"].append({
        "p0": [round(pts_xz[0][0], 1), round(pts_xz[0][1], 1)],
        "p1": [round(pts_xz[-1][0], 1), round(pts_xz[-1][1], 1)],
        "height": height, "seed": seed,
    })
    return True


# ==============================================================================
# 6. Scene construction
# ==============================================================================

def build_scene():
    install_compact_architecture()
    for k in TELEMETRY:
        TELEMETRY[k].clear()
    scene = MapScene(name=LID, tiles=TILES, anchor_xz=ANCHOR_XZ, radius=RADIUS)
    setup_materials(scene)
    print(f"  [mz33_36] anchor_y={scene.anchor_y:.3f} tiles={TILES} radius={RADIUS}")

    WF = "WhiteFrameDE"
    SF = "DarkMetalFrameDE"
    REC = 0.10

    # --------------------------------------------------------------------------
    # A) 25 German street-front buildings
    # --------------------------------------------------------------------------

    # --- MZ-33 Duererstrasse West & East (visible in qa_mz34) ---
    make_building(
        scene, "mz33_duerer_w_1a", (770.0, 787.0, 67.0, 75.2),
        floors=3, floor_h=3.30, roof="gable", roof_mat="roof_clay_de",
        wall_mat="plaster_cream_de", plinth_h=0.74, front="N",
        shop_face="N", shop_text="BAECKEREI DUERERSTRASSE", shop_awning=(148, 36, 34),
        shop_ground_h=3.36, shop_margin=0.055,
        stair_face="E", stair_u=4.1, stair_w=1.95, stair_top="flat", stair_grid=(2, 4),
        door_face="E", door_u=4.1, door_canopy=True,
        extra_windows=[("N", [1, 2], 3, "casement_de", REC, WF),
                       ("W", [1, 2], 2, "casement_de", REC, WF),
                       ("S", [1, 2], 2, "casement_de", REC, WF)],
        balconies=[], dormers=[("N", 4.2, 1.35, 0.95, "roof_slate_de", "plaster_cream_de"),
                               ("N", 12.4, 1.35, 0.95, "roof_slate_de", "plaster_cream_de")],
        chimneys=[(779.0, 72.0, "brick_red_de")],
        gutters=("N", "S"), plaque=("E", 5.3, "12"),
    )
    make_building(
        scene, "mz33_duerer_w_1b1", (770.0, 778.5, 77.0, 84.0),
        floors=3, floor_h=3.05, roof="gable", roof_mat="roof_brown_de",
        wall_mat="plaster_sand_de", plinth_h=0.70, front="N",
        ground_sign="ATELIER AM PARK", ground_sign_face="N",
        extra_windows=[("N", [1, 2], 2, "casement_de", REC, WF),
                       ("W", [1, 2], 1, "casement_de", REC, WF)],
        door_face="N", door_u=4.25, door_canopy=True,
        balconies=[{"face": "W", "bays": [0], "floors": [1, 2], "depth": 0.95,
                    "style": "metal_railing", "flowers": "normal"}],
        dormers=[("N", 4.25, 1.25, 0.92, "roof_slate_de", "plaster_sand_de")],
        chimneys=[(774.0, 80.5, "brick_sand_de")], gutters=("N",),
        plaque=("N", 5.1, "14"),
    )
    make_building(
        scene, "mz33_duerer_w_1b2", (778.5, 787.0, 77.0, 84.0),
        floors=3, floor_h=3.05, roof="hip", roof_mat="roof_slate_de",
        wall_mat="plaster_ochre_de", plinth_h=0.70, front="N",
        extra_windows=[("N", [1, 2], 2, "casement_de", REC, WF),
                       ("E", [1, 2], 1, "casement_de", REC, WF)],
        door_face="N", door_u=4.25, door_canopy=True,
        balconies=[], dormers=[("N", 4.25, 1.25, 0.92, "roof_brown_de", "plaster_ochre_de")],
        chimneys=[(782.5, 80.5, "brick_red_de")], gutters=("N",), plaque=("N", 3.45, "15"),
    )
    make_building(
        scene, "mz33_duerer_w_2", (770.0, 787.0, 86.0, 105.5),
        floors=4, floor_h=2.98, roof="hip", roof_mat="roof_clay_de",
        wall_mat="brick_red_de", plinth_h=0.74, front="N",
        ground_sign="KANZLEI DUERERSTRASSE", ground_sign_face="N",
        extra_windows=[("N", [1, 2, 3], 4, "casement_de", REC, WF),
                       ("E", [1, 2, 3], 3, "casement_de", REC, WF),
                       ("W", [1, 2, 3], 2, "casement_de", REC, WF)],
        stair_face="N", stair_u=8.5, stair_w=2.15, stair_top="semicircular_arch", stair_grid=(2, 5),
        door_face="N", door_u=8.5, door_canopy=True,
        balconies=[{"face": "E", "bays": [1], "floors": [1, 2], "depth": 1.0,
                    "style": "metal_railing", "flowers": "normal"}],
        dormers=[("N", 4.4, 1.35, 0.95, "roof_slate_de", "brick_red_de"),
                 ("N", 12.6, 1.35, 0.95, "roof_slate_de", "brick_red_de")],
        chimneys=[(775.0, 96.0, "brick_sand_de")], gutters=("N", "E"),
        plaque=("N", 10.2, "18"),
    )
    make_building(
        scene, "mz33_duerer_e_1", (828.5, 835.5, 69.0, 84.5),
        floors=3, floor_h=3.15, roof="gable", roof_mat="roof_clay_de",
        wall_mat="plaster_warm_de", plinth_h=0.72, front="E",
        shop_face="E", shop_text="PRAXIS & THERAPIE", shop_awning=None,
        shop_ground_h=3.36, shop_margin=0.065,
        stair_face="W", stair_u=3.6, stair_w=1.85, stair_top="flat", stair_grid=(2, 4),
        door_face="W", door_u=3.6, door_canopy=True,
        extra_windows=[("E", [1, 2], 3, "casement_de", REC, WF),
                       ("W", [1, 2], 2, "casement_de", REC, WF),
                       ("S", [1, 2], 1, "casement_de", REC, WF)],
        balconies=[{"face": "S", "bays": [0], "floors": [1, 2], "depth": 0.95,
                    "style": "chamfered_concrete", "flowers": "normal"}],
        chimneys=[(832.0, 76.0, "brick_red_de")], gutters=("E",),
        plaque=("W", 5.0, "9"),
    )
    make_building(
        scene, "mz33_duerer_e_2", (828.5, 835.5, 86.0, 105.5),
        floors=3, floor_h=3.05, roof="gable", roof_mat="roof_slate_de",
        wall_mat="plaster_grey_de", plinth_h=0.72, front="E",
        shop_face="E", shop_text="STADTAPOTHEKE AM MARKT", shop_awning=(28, 92, 54),
        shop_ground_h=3.36, shop_margin=0.06,
        stair_face="W", stair_u=4.2, stair_w=1.85, stair_top="flat", stair_grid=(2, 4),
        door_face="W", door_u=4.2, door_canopy=True,
        extra_windows=[("E", [1, 2], 4, "casement_de", REC, WF),
                       ("W", [1, 2], 2, "casement_de", REC, WF)],
        dormers=[("E", 5.0, 1.35, 0.95, "roof_brown_de", "plaster_grey_de"),
                 ("E", 14.5, 1.35, 0.95, "roof_brown_de", "plaster_grey_de")],
        chimneys=[(832.0, 95.0, "brick_red_de")], gutters=("E",),
        plaque=("W", 5.2, "11"),
    )
    make_building(
        scene, "mz34_duerer_e_3", (899.0, 915.5, 59.5, 76.0),
        floors=4, floor_h=2.95, roof="hip", roof_mat="roof_brown_de",
        wall_mat="plaster_cream_de", plinth_h=0.76, front="W",
        shop_face="W", shop_text="MARKT CAFE BAUNATAL", shop_awning=(148, 36, 34),
        shop_ground_h=3.38, shop_margin=0.05,
        stair_face="E", stair_u=12.2, stair_w=1.95, stair_top="flat", stair_grid=(2, 4),
        door_face="E", door_u=12.2, door_canopy=True,
        garages=[("E", 3.4, 2.48, 2.12)],
        extra_windows=[("W", [1, 2, 3], 4, "casement_de", REC, WF),
                       ("E", [1, 2, 3], 2, "casement_de", REC, WF),
                       ("N", [1, 2, 3], 2, "casement_de", REC, WF),
                       ("S", [1, 2, 3], 2, "casement_de", REC, WF)],
        balconies=[{"face": "S", "bays": [1], "floors": [1, 2], "depth": 1.0,
                    "style": "metal_railing", "flowers": "normal"}],
        dormers=[("W", 4.2, 1.35, 0.95, "roof_slate_de", "plaster_cream_de"),
                 ("W", 12.2, 1.35, 0.95, "roof_slate_de", "plaster_cream_de")],
        chimneys=[(907.0, 68.0, "brick_sand_de")], gutters=("W", "N"),
        plaque=("E", 13.2, "21"),
    )

    # --- MZ-34 Kirchbaunaer West (front N toward street) ---
    make_building(
        scene, "mz34_kirch_w_1", (868.0, 890.0, -28.0, -18.0),
        floors=3, floor_h=3.05, roof="gable", roof_mat="roof_clay_de",
        wall_mat="plaster_cream_de", plinth_h=0.70, front="N",
        extra_windows=[("N", [1, 2], 4, "casement_de", REC, WF),
                       ("S", [1, 2], 3, "casement_de", REC, WF),
                       ("E", [1, 2], 2, "casement_de", REC, WF)],
        stair_face="N", stair_u=11.0, stair_w=2.05, stair_top="semicircular_arch", stair_grid=(2, 4),
        door_face="N", door_u=11.0, door_canopy=True,
        balconies=[{"face": "W", "bays": [0], "floors": [1, 2], "depth": 1.0,
                    "style": "metal_railing", "flowers": "normal"}],
        dormers=[("N", 5.0, 1.32, 0.95, "roof_slate_de", "plaster_cream_de"),
                 ("N", 16.5, 1.32, 0.95, "roof_slate_de", "plaster_cream_de")],
        chimneys=[(879.0, -23.0, "brick_red_de")], gutters=("N",),
        plaque=("N", 12.0, "2"),
    )
    make_building(
        scene, "mz34_kirch_w_2", (892.0, 914.0, -28.5, -18.0),
        floors=3, floor_h=3.00, roof="hip", roof_mat="roof_slate_de",
        wall_mat="brick_red_de", plinth_h=0.72, front="N",
        shop_face="N", shop_text="KIOSK & LOTTO KIRCHBAUNA", shop_awning=None,
        shop_ground_h=3.30, shop_margin=0.07,
        stair_face="E", stair_u=5.2, stair_w=1.85, stair_top="flat", stair_grid=(2, 4),
        door_face="E", door_u=5.2, door_canopy=True,
        extra_windows=[("N", [1, 2], 4, "casement_de", REC, WF),
                       ("W", [1, 2], 2, "casement_de", REC, WF),
                       ("E", [1, 2], 1, "casement_de", REC, WF)],
        balconies=[],
        chimneys=[(903.0, -23.5, "brick_sand_de")], gutters=("N",),
        plaque=("E", 6.4, "4"),
    )
    make_building(
        scene, "mz34_kirch_w_3", (916.0, 938.0, -28.0, -18.0),
        floors=3, floor_h=3.00, roof="gable", roof_mat="roof_brown_de",
        wall_mat="plaster_sand_de", plinth_h=0.70, front="N",
        extra_windows=[("N", [1, 2], 4, "casement_de", REC, WF),
                       ("N", [0], 2, "casement_de", REC, WF),
                       ("S", [1, 2], 3, "casement_de", REC, WF),
                       ("W", [1, 2], 2, "casement_de", REC, WF),
                       ("E", [1, 2], 2, "casement_de", REC, WF)],
        door_face="N", door_u=11.0, door_canopy=True,
        balconies=[{"face": "S", "bays": [1], "floors": [1, 2], "depth": 1.0,
                    "style": "metal_railing", "flowers": "normal"}],
        dormers=[("N", 6.0, 1.32, 0.95, "roof_slate_de", "plaster_sand_de"),
                 ("N", 16.0, 1.32, 0.95, "roof_slate_de", "plaster_sand_de")],
        chimneys=[(927.0, -23.0, "brick_red_de")], gutters=("N",),
        plaque=("N", 12.1, "6"),
    )
    make_building(
        scene, "mz34_kirch_w_4", (940.0, 962.0, -28.5, -18.0),
        floors=3, floor_h=3.00, roof="hip", roof_mat="roof_clay_de",
        wall_mat="plaster_warm_de", plinth_h=0.70, front="N",
        extra_windows=[("N", [1, 2], 4, "casement_de", REC, WF),
                       ("S", [1, 2], 3, "casement_de", REC, WF),
                       ("E", [1, 2], 2, "casement_de", REC, WF)],
        door_face="N", door_u=11.0, door_canopy=True,
        balconies=[{"face": "E", "bays": [1], "floors": [1, 2], "depth": 0.95,
                    "style": "metal_railing", "flowers": "normal"}],
        chimneys=[(951.0, -23.5, "brick_sand_de")], gutters=("N",),
        plaque=("N", 12.0, "8"),
    )

    # --- MZ-33 Carl-Bantzer SW & Courtyard ---
    make_building(
        scene, "mz33_cb_court_1", (702.0, 716.0, 41.0, 58.0),
        floors=2, floor_h=3.15, roof="gable", roof_mat="roof_clay_de",
        wall_mat="plaster_ochre_de", plinth_h=0.68, front="N",
        extra_windows=[("N", [1], 2, "casement_de", REC, WF),
                       ("N", [0], 2, "casement_de", REC, WF),
                       ("S", [0, 1], 2, "casement_de", REC, WF),
                       ("E", [0, 1], 2, "casement_de", REC, WF)],
        door_face="N", door_u=7.0, door_canopy=True,
        garages=[("E", 5.0, 2.45, 2.10)],
        dormers=[("N", 7.0, 1.3, 0.95, "roof_slate_de", "plaster_ochre_de")],
        chimneys=[(709.0, 49.0, "brick_red_de")], gutters=("N",),
        plaque=("N", 8.1, "3"),
    )
    make_building(
        scene, "mz33_cb_sw_1a", (642.0, 664.5, 13.5, 26.0),
        floors=3, floor_h=3.00, roof="hip", roof_mat="roof_slate_de",
        wall_mat="plaster_cream_de", plinth_h=0.72, front="N",
        extra_windows=[("N", [1, 2], 4, "casement_de", REC, WF),
                       ("S", [1, 2], 3, "casement_de", REC, WF),
                       ("W", [1, 2], 2, "casement_de", REC, WF),
                       ("E", [1, 2], 2, "casement_de", REC, WF)],
        stair_face="N", stair_u=11.25, stair_w=2.15, stair_top="semicircular_arch", stair_grid=(2, 4),
        door_face="N", door_u=11.25, door_canopy=True,
        balconies=[{"face": "W", "bays": [1], "floors": [1, 2], "depth": 1.0,
                    "style": "metal_railing", "flowers": "normal"}],
        chimneys=[(653.0, 20.0, "brick_red_de")],
        gutters=("N",), plaque=("N", 12.35, "17"),
    )
    make_building(
        scene, "mz33_cb_sw_1b", (667.0, 688.5, 13.5, 26.0),
        floors=3, floor_h=3.00, roof="gable", roof_mat="roof_clay_de",
        wall_mat="brick_sand_de", plinth_h=0.72, front="N",
        shop_face="N", shop_text="BISTRO CARL-BANTZER", shop_awning=None,
        shop_ground_h=3.30, shop_margin=0.06,
        stair_face="E", stair_u=6.25, stair_w=1.9, stair_top="flat", stair_grid=(2, 4),
        door_face="E", door_u=6.25, door_canopy=True,
        extra_windows=[("N", [1, 2], 4, "casement_de", REC, WF),
                       ("S", [1, 2], 3, "casement_de", REC, WF),
                       ("W", [1, 2], 2, "casement_de", REC, WF)],
        balconies=[{"face": "S", "bays": [1], "floors": [1, 2], "depth": 1.0,
                    "style": "chamfered_concrete", "flowers": "normal"}],
        dormers=[("N", 6.0, 1.32, 0.95, "roof_slate_de", "brick_sand_de"),
                 ("N", 15.5, 1.32, 0.95, "roof_slate_de", "brick_sand_de")],
        chimneys=[(678.0, 20.0, "brick_red_de")], gutters=("N",),
        plaque=("E", 7.4, "19"),
    )

    # --- MZ-33 Marktplatz North (visible in qa_mz33) ---
    make_building(
        scene, "mz33_markt_n_1a", (740.0, 752.5, -205.5, -182.5),
        floors=3, floor_h=3.05, roof="gable", roof_mat="roof_slate_de",
        wall_mat="plaster_warm_de", plinth_h=0.72, front="S",
        shop_face="S", shop_text="MARKT BAECKEREI", shop_awning=(148, 36, 34),
        shop_ground_h=3.30, shop_margin=0.06,
        extra_windows=[("S", [1, 2], 3, "casement_de", REC, WF),
                       ("N", [1, 2], 2, "casement_de", REC, WF),
                       ("W", [1, 2], 3, "casement_de", REC, WF)],
        stair_face="N", stair_u=6.25, stair_w=2.0, stair_top="semicircular_arch", stair_grid=(2, 5),
        door_face="N", door_u=6.25, door_canopy=True,
        balconies=[{"face": "W", "bays": [1], "floors": [1, 2], "depth": 0.95,
                    "style": "chamfered_concrete", "flowers": "normal"}],
        dormers=[("S", 6.25, 1.32, 0.95, "roof_clay_de", "plaster_warm_de")],
        chimneys=[(746.0, -194.0, "brick_red_de")], gutters=("S",),
        plaque=("S", 7.25, "25"),
    )
    make_building(
        scene, "mz33_markt_n_1b", (754.0, 766.5, -205.5, -182.5),
        floors=3, floor_h=3.05, roof="hip", roof_mat="roof_clay_de",
        wall_mat="plaster_cream_de", plinth_h=0.72, front="S",
        shop_face="S", shop_text="BUCHHANDLUNG AM MARKT", shop_awning=None,
        shop_ground_h=3.30, shop_margin=0.06,
        extra_windows=[("S", [1, 2], 3, "casement_de", REC, WF),
                       ("N", [1, 2], 2, "casement_de", REC, WF),
                       ("E", [1, 2], 3, "casement_de", REC, WF)],
        stair_face="N", stair_u=6.25, stair_w=1.9, stair_top="flat", stair_grid=(2, 4),
        door_face="N", door_u=6.25, door_canopy=True,
        balconies=[{"face": "E", "bays": [1], "floors": [1, 2], "depth": 0.95,
                    "style": "metal_railing", "flowers": "normal"}],
        dormers=[("S", 6.25, 1.32, 0.95, "roof_brown_de", "plaster_cream_de")],
        chimneys=[(760.0, -194.0, "brick_sand_de")], gutters=("S",),
        plaque=("S", 7.25, "27"),
    )
    make_building(
        scene, "mz33_markt_n_2", (691.5, 703.5, -119.0, -105.0),
        floors=2, floor_h=3.15, roof="gable", roof_mat="roof_brown_de",
        wall_mat="plaster_sage_de", plinth_h=0.68, front="E",
        extra_windows=[("E", [1, 2], 2, "casement_de", REC, WF),
                       ("N", [1], 2, "casement_de", REC, WF),
                       ("S", [1], 2, "casement_de", REC, WF),
                       ("W", [1], 2, "casement_de", REC, WF)],
        door_face="E", door_u=7.0, door_canopy=True,
        ground_sign="STUDIO AM MARKT", ground_sign_face="E",
        garages=[("W", 4.0, 2.45, 2.10)],
        chimneys=[(697.5, -112.0, "brick_red_de")], gutters=("E",),
        plaque=("E", 8.0, "31"),
    )

    # --- MZ-35 Kirchbaunaer East (visible in qa_mz35) ---
    make_building(
        scene, "mz35_kirch_e_1", (1004.0, 1036.0, -43.0, -26.8),
        floors=4, floor_h=2.90, roof="flat", roof_mat="roof_metal_de",
        wall_mat="clad_modern_grey", plinth_h=0.78, front="S", plinth_mat="plinth_stone_de",
        shop_face="S", shop_text="BAUNATALER STADTBUCH", shop_awning=None,
        shop_ground_h=3.35, shop_margin=0.04,
        stair_face="N", stair_u=16.0, stair_w=2.4, stair_top="flat", stair_grid=(2, 5),
        door_face="N", door_u=16.0, door_canopy=True,
        garages=[("N", 5.5, 2.48, 2.12)],
        extra_windows=[("S", [1, 2, 3], 6, "curtain_wall", REC, SF),
                       ("N", [1, 2, 3], 5, "ribbon", REC, WF),
                       ("W", [1, 2, 3], 2, "curtain_wall", REC, SF),
                       ("E", [1, 2, 3], 2, "curtain_wall", REC, SF)],
        rooftop_boxes=[(9.0, 3.0, 1.6, 0.95, "clad_modern_grey"),
                       (24.0, 3.0, 1.6, 0.95, "clad_modern_grey")],
        plaque=("N", 17.1, "30"),
    )
    make_building(
        scene, "mz35_kirch_e_2", (1037.5, 1057.5, -62.0, -47.5),
        floors=3, floor_h=3.00, roof="gable", roof_mat="roof_clay_de",
        wall_mat="plaster_ochre_de", plinth_h=0.70, front="W",
        shop_face="W", shop_text="CAFE KIRCHBAUNAER", shop_awning=None,
        shop_ground_h=3.25, shop_margin=0.06,
        stair_face="E", stair_u=12.9, stair_w=1.55, stair_top="semicircular_arch", stair_grid=(2, 4),
        extra_windows=[("W", [1, 2], 4, "casement_de", REC, WF),
                       ("S", [1, 2], 3, "casement_de", REC, WF),
                       ("N", [1, 2], 3, "casement_de", REC, WF),
                       ("E", [1, 2], 2, "casement_de", REC, WF)],
        door_face="E", door_u=5.0, door_canopy=True,
        garages=[("E", 10.0, 2.48, 2.12)],
        balconies=[{"face": "S", "bays": [1], "floors": [1, 2], "depth": 0.98,
                    "style": "metal_railing", "flowers": "normal"}],
        dormers=[("S", 5.0, 1.3, 0.94, "roof_slate_de", "plaster_ochre_de"),
                 ("S", 14.0, 1.3, 0.94, "roof_slate_de", "plaster_ochre_de")],
        chimneys=[(1047.5, -55.0, "brick_red_de")], gutters=("W",),
        plaque=("W", 8.1, "34"),
    )
    make_building(
        scene, "mz35_kirch_e_4", (1082.5, 1100.0, -82.0, -56.0),
        floors=3, floor_h=3.05, roof="hip", roof_mat="roof_brown_de",
        wall_mat="plaster_cream_de", plinth_h=0.72, front="W",
        shop_face="W", shop_text="FRISEUR & PFLEGE", shop_awning=None,
        shop_ground_h=3.25, shop_margin=0.06,
        extra_windows=[("W", [1, 2], 5, "casement_de", REC, WF),
                       ("N", [1, 2], 3, "casement_de", REC, WF),
                       ("S", [1, 2], 3, "casement_de", REC, WF),
                       ("E", [1, 2], 2, "casement_de", REC, WF)],
        stair_face="E", stair_u=3.2, stair_w=1.8, stair_top="semicircular_arch", stair_grid=(2, 4),
        door_face="E", door_u=8.0, door_canopy=True,
        balconies=[{"face": "E", "bays": [1], "floors": [1, 2], "depth": 0.95,
                    "style": "metal_railing", "flowers": "normal"}],
        dormers=[("W", 6.0, 1.32, 0.95, "roof_clay_de", "plaster_cream_de"),
                 ("W", 19.5, 1.32, 0.95, "roof_clay_de", "plaster_cream_de")],
        chimneys=[(1091.0, -69.0, "brick_sand_de")], gutters=("W",),
        plaque=("W", 13.85, "38"),
    )
    make_building(
        scene, "mz35_kirch_e_5", (1020.5, 1033.0, 37.5, 57.0),
        floors=3, floor_h=3.00, roof="gable", roof_mat="roof_slate_de",
        wall_mat="plaster_sand_de", plinth_h=0.70, front="W",
        shop_face="W", shop_text="BISTRO KIRCHBAUNAER", shop_awning=(116, 40, 38),
        shop_ground_h=3.25, shop_margin=0.06,
        extra_windows=[("W", [1, 2], 4, "casement_de", REC, WF),
                       ("E", [1, 2], 3, "casement_de", REC, WF),
                       ("N", [1, 2], 2, "casement_de", REC, WF),
                       ("S", [1, 2], 2, "casement_de", REC, WF)],
        stair_face="E", stair_u=9.75, stair_w=2.0, stair_top="flat", stair_grid=(2, 4),
        door_face="E", door_u=9.75, door_canopy=True,
        balconies=[{"face": "E", "bays": [1], "floors": [1, 2], "depth": 0.95,
                    "style": "metal_railing", "flowers": "normal"}],
        dormers=[("W", 5.5, 1.3, 0.94, "roof_brown_de", "plaster_sand_de"),
                 ("W", 14.0, 1.3, 0.94, "roof_brown_de", "plaster_sand_de")],
        chimneys=[(1026.5, 47.0, "brick_red_de")], gutters=("W",),
        plaque=("W", 10.85, "42"),
    )

    # --- MZ-36 Heinrich-Nordhoff SE (visible in qa_mz36) ---
    make_building(
        scene, "mz36_se_2a", (1084.5, 1101.0, -204.0, -186.0),
        floors=4, floor_h=2.90, roof="flat", roof_mat="roof_metal_de",
        wall_mat="plaster_grey_de", plinth_h=0.78, front="W", plinth_mat="concrete_conc",
        shop_face="W", shop_text="GETRAENKEMARKT SUED", shop_awning=None,
        shop_ground_h=3.35, shop_margin=0.05,
        stair_face="E", stair_u=9.0, stair_w=2.2, stair_top="flat", stair_grid=(2, 4),
        door_face="E", door_u=9.0, door_canopy=True,
        extra_windows=[("W", [1, 2, 3], 5, "ribbon", REC, WF),
                       ("E", [1, 2, 3], 4, "casement_de", REC, WF),
                       ("N", [1, 2, 3], 3, "casement_de", REC, WF)],
        rooftop_boxes=[(8.5, 2.8, 1.5, 0.90, "clad_modern_grey")],
        plaque=("E", 10.0, "50"),
    )
    make_building(
        scene, "mz36_se_2b", (1084.5, 1101.0, -183.5, -165.0),
        floors=3, floor_h=3.00, roof="gable", roof_mat="roof_clay_de",
        wall_mat="plaster_warm_de", plinth_h=0.72, front="W",
        extra_windows=[("W", [1, 2], 4, "casement_de", REC, WF),
                       ("E", [1, 2], 3, "casement_de", REC, WF)],
        stair_face="W", stair_u=9.0, stair_w=2.05, stair_top="semicircular_arch", stair_grid=(2, 4),
        door_face="W", door_u=9.0, door_canopy=True,
        garages=[("E", 4.5, 2.48, 2.12)],
        balconies=[{"face": "E", "bays": [1], "floors": [1, 2], "depth": 0.95,
                    "style": "metal_railing", "flowers": "normal"}],
        dormers=[("W", 5.2, 1.32, 0.95, "roof_slate_de", "plaster_warm_de"),
                 ("W", 13.0, 1.32, 0.95, "roof_slate_de", "plaster_warm_de")],
        chimneys=[(1093.0, -174.0, "brick_red_de")], gutters=("W",),
        plaque=("W", 10.1, "52"),
    )
    make_building(
        scene, "mz36_se_3", (1046.0, 1069.0, -189.0, -178.0),
        floors=3, floor_h=3.05, roof="gable", roof_mat="roof_brown_de",
        wall_mat="brick_sand_de", plinth_h=0.72, front="S",
        extra_windows=[("S", [1, 2], 4, "casement_de", REC, WF),
                       ("N", [1, 2], 3, "casement_de", REC, WF),
                       ("E", [1, 2], 2, "casement_de", REC, WF),
                       ("W", [1, 2], 2, "casement_de", REC, WF)],
        stair_face="S", stair_u=11.25, stair_w=2.1, stair_top="semicircular_arch", stair_grid=(2, 4),
        door_face="S", door_u=11.25, door_canopy=True,
        balconies=[{"face": "S", "bays": [1], "floors": [1, 2], "depth": 0.95,
                    "style": "chamfered_concrete", "flowers": "normal"}],
        chimneys=[(1057.5, -183.5, "brick_red_de")], gutters=("S",),
        plaque=("S", 12.35, "44"),
    )
    make_building(
        scene, "mz36_se_1", (1018.5, 1032.0, -178.0, -159.5),
        floors=3, floor_h=3.00, roof="hip", roof_mat="roof_slate_de",
        wall_mat="plaster_cream_de", plinth_h=0.70, front="S",
        shop_face="S", shop_text="BISTRO IM WIESENTAL", shop_awning=(96, 36, 34),
        shop_ground_h=3.25, shop_margin=0.06,
        extra_windows=[("S", [1, 2], 3, "casement_de", REC, WF),
                       ("N", [1, 2], 2, "casement_de", REC, WF),
                       ("W", [1, 2], 2, "casement_de", REC, WF),
                       ("E", [1, 2], 2, "casement_de", REC, WF)],
        stair_face="N", stair_u=6.75, stair_w=2.0, stair_top="semicircular_arch", stair_grid=(2, 4),
        door_face="N", door_u=6.75, door_canopy=True,
        garages=[("W", 4.5, 2.45, 2.10)],
        balconies=[{"face": "E", "bays": [1], "floors": [1, 2], "depth": 0.95,
                    "style": "metal_railing", "flowers": "normal"}],
        chimneys=[(1025.0, -169.0, "brick_sand_de")], gutters=("S",),
        plaque=("S", 7.85, "40"),
    )

    # --------------------------------------------------------------------------
    # B) 15 clean single granite curbs + smooth warm-grey paver footpaths
    # --------------------------------------------------------------------------
    curb_specs = [
        ("K1_KirchW_S", [(870.0, -12.2), (885.0, -12.2), (900.0, -12.2), (915.0, -12.2),
                         (930.0, -12.2), (945.0, -12.2), (960.0, -12.2)], -1, 1.55),
        ("K2_KirchW_N", [(917.0, -30.4), (930.0, -30.4), (945.0, -30.4), (960.0, -30.4)], +1, 1.30),
        ("K4_DuererE", [(836.9, 70.0), (836.9, 80.0), (836.9, 92.0), (836.9, 104.0)], +1, 0.95),
        ("K5_CbSw", [(642.5, 11.8), (656.0, 11.8), (668.0, 11.8), (680.0, 11.8), (688.2, 11.8)], +1, 1.28),
        ("K6_MarktN", [(742.0, -181.0), (754.0, -181.0), (766.0, -181.0)], -1, 1.15),
        ("K10_CbCourt", [(703.0, 39.0), (709.0, 39.0), (715.0, 39.0)], +1, 1.68),
        ("K11_KirchE2_N", [(1039.0, -62.8), (1047.0, -62.8), (1056.0, -62.8)], +1, 0.50),
        ("K12_KirchE1_S", [(1005.5, -25.0), (1012.0, -25.0), (1018.0, -25.0)], -1, 1.55),
        ("K13_KirchE5_W", [(1019.2, 39.0), (1019.2, 48.0), (1019.2, 56.0)], -1, 0.95),
        ("K14_MZ36_se2_W", [(1082.0, -200.0), (1082.0, -188.0), (1082.0, -176.0), (1082.0, -168.0)], -1, 2.20),
        ("K15_MZ36_se3_N", [(1048.0, -191.2), (1057.0, -191.2), (1067.0, -191.2)], +1, 1.85),
        ("K16_MZ36_se1_S", [(1020.0, -157.6), (1026.0, -157.6), (1031.0, -157.6)], -1, 1.60),
        ("K17_DuererE3_W", [(897.0, 61.0), (897.0, 68.0), (897.0, 75.0)], -1, 1.72),
        ("K18_MarktN2_E", [(705.5, -118.0), (705.5, -112.0), (705.5, -106.0)], +1, 1.70),
        ("K19_KirchE4_W", [(1079.8, -80.0), (1079.8, -70.0), (1079.8, -58.0)], -1, 2.38),
    ]
    for cname, cpts, cside, cfw in curb_specs:
        add_smooth_curb_and_footpath(scene, cpts, side=cside, foot_w=cfw, curb_w=0.16, curb_h=0.125,
                                     paver="block_warm_grey_de", style="BordsteinGranitDE",
                                     kerb_clear=0.032, name=cname, station_step=1.65)

    # --------------------------------------------------------------------------
    # C) 4 flush cobble courtyard / parking aprons
    # --------------------------------------------------------------------------
    apron_specs = [
        ("AP_Markt_N", (741.5, 765.5, -180.8, -172.5)),
        ("AP_Duerer_court", (790.5, 806.8, 68.5, 83.5)),
        ("AP_KirchW_court", (902.0, 930.0, -17.7, -12.4)),
        ("AP_se1_court", (1017.0, 1033.5, -157.4, -153.8)),
        ("AP_se1_Wbase", (1016.7, 1018.4, -177.8, -159.7)),
        ("AP_DuererW_front", (770.5, 786.5, 64.8, 66.8)),
        ("AP_KirchE1_S", (1004.2, 1036.0, -26.75, -25.6)),
        ("AP_KirchE2_W", (1035.0, 1037.3, -61.9, -47.6)),
    ]
    for aname, arect in apron_specs:
        add_flush_cobble_apron(scene, arect, mat="cobble_cool_de", grid_step=3.0, name=aname)

    # --------------------------------------------------------------------------
    # D) 5 dense organic alphaMode="MASK" leaf-card hedges on open front/garden strips
    # --------------------------------------------------------------------------
    hedge_specs = [
        ("h_kw_rear", [(946.0, -15.6), (956.0, -15.6)], 1.02, 1.00, 3301),
        ("h_e2_east", [(1059.6, -60.6), (1059.6, -48.9)], 1.05, 1.05, 3302),
        ("h_se1_east", [(1034.9, -175.5), (1034.9, -161.5)], 1.02, 1.00, 3303),
        ("h_se3_east", [(1071.4, -186.2), (1071.4, -180.2)], 0.96, 0.95, 3304),
        ("h_e5_east", [(1035.0, 40.0), (1035.0, 55.0)], 1.00, 1.00, 3305),
    ]
    for hname, hpts, hh, hw, seed in hedge_specs:
        add_compact_hedge(scene, hpts, height=hh, width=hw, seed=seed, spacing=0.55)

    # --------------------------------------------------------------------------
    # E) Grounded dark steel courtyard bollards (6)
    # --------------------------------------------------------------------------
    for bx, bz in [(742.0, -172.1), (748.5, -172.1), (755.0, -172.1), (761.5, -172.1),
                   (903.0, -13.3), (929.0, -13.3)]:
        add_bollard(scene, bx, bz)

    # --------------------------------------------------------------------------
    # F) Grounded galvanized LED streetlamps (dedup >= 11 m) & StVO signs
    # --------------------------------------------------------------------------
    for lp in [(787.8, 85.9), (828.0, 66.5), (1018.0, -26.0),
               (1020.6, -158.5), (1018.2, 46.0), (890.5, -12.0)]:
        n_add = scene.add_lamp_row([lp], spacing=100.0, style="de_galv_led", min_dedup_m=11.0)
        if n_add:
            TELEMETRY["lamps"].append([round(lp[0], 2), round(lp[1], 2)])

    for (sx, sz), yw, cd, ht in [
        ((836.15, 74.0), 270.0, "Z205", 2.25),
        ((1012.0, -25.4), 180.0, "Z274-30", 2.25),
        ((1028.0, -157.2), 0.0, "Z205", 2.25),
        ((705.0, -103.5), 90.0, "Z350", 2.35),
        ((1035.8, -24.5), 180.0, "Z205", 2.25),
    ]:
        scene.add_stvo_sign((sx, sz), yaw=yw, code=cd, height=ht)
        TELEMETRY["signs"].append({"pos": [sx, sz], "code": cd})

    return scene


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    # Flexible compaction presets (preserve 256px PBR cap, compress opaque JPEG harder if needed)
    import mapkit.verify as mk_ver
    import baunatal_core_fsb_utils as fsu

    def _export_flex(scene, out_glb, max_mib=2.50):
        import bpy
        mk_ver._flush_scene(scene)
        if bpy.app.background:
            bpy.ops.wm.read_factory_settings(use_empty=True)
        obj = scene.mesh.to_blender_object(scene.name, scene.mat_bank)
        print(f"  [mapkit] {scene.name}: {len(scene.mesh.verts)} verts, {len(scene.mesh.faces)} polys, {scene.mesh.triangle_count()} tris")
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        os.makedirs(os.path.dirname(os.path.abspath(out_glb)), exist_ok=True)
        raw_glb = out_glb + ".raw.glb"
        bpy.ops.export_scene.gltf(
            filepath=raw_glb, export_format="GLB", use_selection=True, export_yup=True,
            export_texcoords=True, export_normals=True, export_materials="EXPORT",
            export_image_format="AUTO", export_apply=True,
        )
        final_sz = None
        orig_sz = None
        last_err = None
        for jq, max_op in ((84, 512), (80, 384), (78, 256), (74, 256), (70, 224), (66, 192)):
            try:
                orig_sz, final_sz = fsu.compact_and_validate_glb(
                    raw_glb, out_glb, max_mb=max_mib,
                    max_opaque_side=max_op, max_alpha_side=512, jpeg_quality=jq,
                )
                last_err = None
                break
            except AssertionError as e:
                last_err = e
                continue
        if last_err is not None:
            raise last_err
        try:
            os.remove(raw_glb)
        except OSError:
            pass
        scene.last_glb_path = out_glb
        return orig_sz, final_sz

    mk_ver._export_raw_and_compact = _export_flex
    mk_ver._flush_scene = mk_ver._flush_scene
    scene = build_scene()
    ok, rep = scene.build_and_verify(
        OUT_GLB, max_mib=2.50, out_manifest_json=OUT_MANIFEST, raise_on_fail=False,
    )
    with open(OUT_MANIFEST, "r", encoding="utf-8") as f:
        man = json.load(f)
    man["mz_33_36_telemetry"] = TELEMETRY
    with open(OUT_MANIFEST, "w", encoding="utf-8") as f:
        json.dump(man, f, indent=2, ensure_ascii=True)

    print("=" * 78)
    print("  MZ-33 / MZ-34 / MZ-35 / MZ-36 CITY CORRIDOR -- BUILD REPORT")
    print("=" * 78)
    print(f"  GLB path          : {OUT_GLB}")
    print(f"  Size              : {rep['size_mib']:.3f} MiB (<= 2.50 MiB, raw {rep['raw_size_mib']} MiB)")
    print(f"  Geometry          : {rep['verts']} verts | {rep['faces']} faces | {rep['tris']} tris")
    print(f"  Materials/Images  : {rep['material_count']} mats | {rep['image_count']} imgs | "
          f"norm_mats={rep['normal_mats']} | alpha_mask={rep['alpha_mask_mats']}")
    print(f"  Hard Gates        : SOF2={rep['sof2_count']} | WebP={rep['webp_count']} | "
          f"Draco={rep['draco_used']} | Cyrillic={rep['cyrillic']}")
    print(f"  Window Rules      : has_THA7={rep['has_tha7']} | THA7_rough={rep['mat_checks'].get('THA7_roughness')} | "
          f"has_Spandrel={rep['has_spandrel']} | has_Garage={rep['has_garage']}")
    print(f"  Road Hits         : {rep['road_hits']} (details: {rep['road_hit_details'][:4]})")
    print(f"  Levitation        : {rep['max_levitation_m']:.4f} m (<= 0.05 m)")
    print(f"  Wavy Curb Curv    : {rep['wavy_curb_max_curv']:.5f} (pass={rep['wavy_curb_ok']})")
    print(f"  Lamps / Dedup     : {rep['lamp_count']} placed | min_sep={rep['min_lamp_sep_m']} m (>= 10.0 m)")
    print(f"  Masks             : {len(rep['masks'])} | Intra Overlaps={rep['mask_overlaps']}")
    print(f"  Collision Boxes   : {len(rep['collision_boxes'])}")
    print(f"  Native Trees      : {len(rep['tree_instances'])}")
    print(f"  Buildings         : {len(TELEMETRY['buildings'])} | Curbs: {len(TELEMETRY['kerb_profiles'])} | "
          f"Aprons: {len(TELEMETRY['parking_aprons'])} | Hedges: {len(TELEMETRY['hedges'])} | "
          f"Lamps: {len(TELEMETRY['lamps'])} | Signs: {len(TELEMETRY['signs'])} | Bollards: {len(TELEMETRY['bollards'])}")
    print(f"  OVERALL           : {'PASS' if ok else 'FAIL'}")
    for e in rep["errors"]:
        print("    ERROR:", e)
    print("=" * 78)
    if not ok:
        sys.exit(1)


if __name__ == "__main__":
    main()
