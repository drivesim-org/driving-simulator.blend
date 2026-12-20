#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
KS-041 -- Falderbaum / Waitzstrasse / Waldau Bildung / A7 Footbridge (Waldau, Tier 2)
Cycle 6 Builder: 6 strictly disjoint sub-block GLBs (EVERY GLB <= 2.14 MiB target):
  1. ks041_nw_falderbaum_west.glb  -- NW commercial/industrial: Moebel Speck, Hansmann, Lehrbaustelle
  2. ks041_nc_falderbaum_mid.glb   -- N-Center commercial/industrial: GLS Logistik, Autohaus Intex
  3. ks041_ne_waldau_bildung.glb   -- NE civic/commercial/rescue hub: Haus der Bildung, 21m tower,
                                      Vinylit, DRK ELAN & Fahrzeugehalle, Fitness-Center, IHK, Inventarkreisel
  4. ks041_s_allotment_west.glb    -- SW allotment gardens south of A7 corridor + A7 truss footbridge
  5. ks041_s_allotment_mid.glb     -- S-Center allotment gardens & Bergshaeuser Strasse west
  6. ks041_se_waitzstrasse.glb     -- SE Waitzstrasse / Bergshaeuser Strasse residential & NVV stop

Cycle 6 upgrades (fixing all 6 Cycle 5 defects):
  - Eye-level Waitzstrasse frontage: pale neighbors way/251378225 & way/251378215 converted to rich PBR
    painted-plaster houses with street-facing balconies/geraniums, shutters, projecting 3-sided bay
    windows (Erker), zinc eave gutters/downspouts; Waitzstr mid-block house show faces auto-aligned to
    the street; low plastered front-garden walls with stone caps/pillars + low privet leaf-card hedges
  - Medium-hall docks: larger/deeper corrugated steel rain hoods (1.92 m projection, side cheeks,
    struts + tension rods), horizontal sectional-door slat ribs, yellow-anthracite hazard-striped
    apron edges, 2 more docks (B1 tRkk + B2 tRDS) -> 8 medium docks
  - Allotment micro-life (B4/B5): extra tilled raised beds, glazed cold frames, slatted timber
    compost bins, arched mini polytunnels with soil rows/crops + 12 more native trees (B4/B5)
  - Expanded rooftop PV arrays (drop idx%2 gating on large B1/B2/B3 flats, 3rd row on deep roofs)
    with sharper 4x2 silver-framed module grid texture & bright seams
  - NVV stop sidewalk micro-furniture: 2 litter bins (red band/dark mouth), double-sided NVV
    timetable vitrine, extra galvanized bike rack

All geometry is strictly guarded off live FSB GM_ASPHALT using the exact 9-tile audit FSB sampler
(cell_size=8.0), grounded on max_ground elevation. Strictly ASCII / English (zero Cyrillic).
Run via sector_pipeline.py --run.
"""
from __future__ import annotations

import json
import math
import os
import random
import sys

try:
    import numpy as _np_preload  # noqa: F401
    from PIL import Image as _PIL_Image  # noqa: F401
    from PIL import ImageDraw as _PIL_ImageDraw  # noqa: F401
    from PIL import ImageFont as _PIL_ImageFont  # noqa: F401
except Exception as _e:
    print("Preload warn:", _e)

SECTOR_ID = "KS-041"
SECTOR_DIR = "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/sectors/KS-041"
BUILD_DIR = os.path.join(SECTOR_DIR, "build")
EXPORTS_DIR = os.path.join(SECTOR_DIR, "exports")
LANDMARKS_DIR = "/home/user/Projects/drivesim/driving-simulator.blend/docs/game_assets/landmarks"
MODELS_ROOT = "/home/user/Projects/drivesim/driving-simulator.blend/models"

for _p in (
    os.path.join(MODELS_ROOT, "kassel_v400", "tools"),
    os.path.join(MODELS_ROOT, "baunatal_redzone_v300"),
    os.path.join(MODELS_ROOT, "baunatal_v300"),
):
    if os.path.isdir(_p) and _p not in sys.path:
        sys.path.insert(0, _p)

from PIL import Image, ImageDraw
from mapkit import MapScene, furniture_de, props as mk_props
from mapkit.architecture import _emit_face_entry_portal, _emit_face_box, _emit_face_quad, _face_pt
from mapkit.core import _load_font, _draw_centered, _save_baseline_jpeg
from mapkit.props import STVO_ATLAS_UV
import kassel_builder_kit as kbk
import kassel_sector_helpers as ksh

BBOX = (6800.0, 7600.0, -4250.0, -3500.0)
ANCHOR_XZ = (6920.0, -3840.0)
SUPERSEDES = ["kassel_damaschkestr_messe_surroundings"]
LEGACY_GLBS = [
    "ks041_nw_falderbaum_tech.glb",
    "ks041_ne_waldau_bildung.glb",
    "ks041_se_allotment_west.glb",
    "ks041_far_south_east.glb",
]

GLB_B1 = "ks041_nw_falderbaum_west"
GLB_B2 = "ks041_nc_falderbaum_mid"
GLB_B3 = "ks041_ne_waldau_bildung"
GLB_B4 = "ks041_s_allotment_west"
GLB_B5 = "ks041_s_allotment_mid"
GLB_B6 = "ks041_se_waitzstrasse"

SPLIT_Z_NORTH = -3885.0
SPLIT_X_N1 = 7085.0
SPLIT_X_N2 = 7360.0
SPLIT_X_S1 = 7320.0
SPLIT_X_S2 = 7460.0

WALL_MATS_NORTH = [
    "plaster_cream_de", "plaster_grey_de", "ConcreteLightDE",
    "IndustrialPanelGreyDE", "CommercialPanelWhiteDE",
    "IndustrialPanelAnthraciteDE", "stone_wall_de", "brick_sand_de",
    "plaster_warm_de",
]
WALL_MATS_SOUTH = [
    "plaster_cream_de", "plaster_warm_de", "plaster_grey_de",
    "brick_sand_de", "brick_red_de", "stone_wall_de",
    "PlasterOchreDE", "PlasterSageDE", "PlasterRoseDE", "PlasterSlateBlueDE",
    "SandstoneBuffDE", "ConcreteLightDE",
]
FRAME_MATS = ["WhiteFrameDE", "DarkMetalFrameDE", "WhiteFrameDE"]

SIGN_MAP = {
    "SignBildungDE": "ShopSign_ks041_bildung",
    "SignVinylitDE": "ShopSign_ks041_vinylit",
    "SignDRKDE": "ShopSign_ks041_drk",
    "SignFitnessDE": "ShopSign_ks041_fitness",
    "SignIHKDE": "ShopSign_ks041_ihk",
    "SignSpeckDE": "ShopSign_ks041_speck",
    "SignHansmannDE": "ShopSign_ks041_hansmann",
    "SignLehrbauDE": "ShopSign_ks041_lehrbau",
    "SignWaldauParkDE": "ShopSign_ks041_waldaupark",
    "SignInventarkreiselDE": "ShopSign_ks041_inventarkreisel",
    "SignAutohausDE": "ShopSign_ks041_autohaus",
    "SignGLSDE": "ShopSign_ks041_gls",
    "SignAccademiaDE": "ShopSign_ks041_accademia",
    "SignPedBridgeDE": "ShopSign_ks041_fussrad",
}


def rmat(name: str) -> str:
    return SIGN_MAP.get(name, name)


def make_sign_tex(scene, name: str, text: str, bg_rgb, fg_rgb, sub_text=None, sub_rgb=None, w=512, h=128):
    full = rmat(name)
    path = os.path.join(scene.mat_bank.cache_dir, f"{full}.jpg")
    scene.mat_bank._proc_files[full] = path
    im = Image.new("RGB", (w, h), bg_rgb)
    dr = ImageDraw.Draw(im)
    dr.rectangle([3, 3, w - 4, h - 4], outline=fg_rgb, width=3)
    fsize = 54 if len(text) <= 10 else (42 if len(text) <= 15 else (32 if len(text) <= 22 else 24))
    if sub_text:
        _draw_centered(dr, (12, 4, w - 12, int(h * 0.70)), text, _load_font(fsize), fg_rgb)
        _draw_centered(dr, (12, int(h * 0.66), w - 12, h - 6), sub_text, _load_font(22), sub_rgb or fg_rgb)
    else:
        _draw_centered(dr, (12, 6, w - 12, h - 8), text, _load_font(fsize), fg_rgb)
    _save_baseline_jpeg(im, path, quality=85)
    return full


def make_ped_bridge_sign_tex(scene):
    """Custom blue German pedestrian/cycle path sign (Zeichen 239/240 style) as baseline JPEG."""
    full = rmat("SignPedBridgeDE")
    path = os.path.join(scene.mat_bank.cache_dir, f"{full}.jpg")
    scene.mat_bank._proc_files[full] = path
    W = 256
    im = Image.new("RGB", (W, W), (18, 82, 168))
    dr = ImageDraw.Draw(im)
    # White rounded-square inner border
    dr.rectangle([8, 8, W - 9, W - 9], outline=(246, 248, 250), width=8)
    # White background inner disc? Keep classic blue square: draw white pedestrian + bicycle pictograms
    white = (248, 250, 252)
    # Pedestrian (left side): head + torso + legs + arm
    dr.ellipse([52, 36, 74, 58], fill=white)
    dr.line([(63, 60), (63, 118)], fill=white, width=9)
    dr.line([(63, 78), (40, 98)], fill=white, width=7)
    dr.line([(63, 78), (86, 92)], fill=white, width=7)
    dr.line([(63, 118), (42, 162)], fill=white, width=9)
    dr.line([(63, 118), (86, 160)], fill=white, width=9)
    # Bicycle (right side): two wheels + frame + handlebar + seat
    dr.ellipse([126, 110, 174, 158], outline=white, width=7)
    dr.ellipse([180, 110, 228, 158], outline=white, width=7)
    dr.line([(150, 134), (176, 92), (206, 134), (150, 134)], fill=white, width=6)
    dr.line([(176, 92), (204, 92), (206, 134)], fill=white, width=6)
    dr.line([(176, 92), (166, 78), (188, 78)], fill=white, width=6)
    dr.line([(198, 72), (216, 86)], fill=white, width=6)
    # Bottom label bar
    dr.rectangle([16, 184, W - 17, 236], fill=(246, 248, 250))
    _draw_centered(dr, (18, 190, W - 18, 232), "FUSS & RAD", _load_font(30), (18, 82, 168))
    _save_baseline_jpeg(im, path, quality=88)
    return full


_KS041_SHARED_STATE = {}

# Compact 3-cell StVO atlas UVs (cells: Z205 yield, Z274-30 speed 30, H bus stop)
KS041_STVO_UV = {
    "Z205": (0.0, 0.0, 1.0 / 3.0, 1.0),
    "Z274-30": (1.0 / 3.0, 0.0, 2.0 / 3.0, 1.0),
    "H": (2.0 / 3.0, 0.0, 1.0, 1.0),
}


def _ensure_ks041_compact_textures(mb):
    """Generate compact baseline textures once in the mat_bank cache:
      - 480x160 3-cell StVO sign atlas PNG (~2.8 KiB vs 53 KiB 4x2 atlas)
      - 192x192 red-geranium planter/flower box card PNG (~12 KiB vs 35 KiB)
      - 384x96 silver-framed solar PV module grid JPEG (~9 KiB compacted)
    Returns dict of paths."""
    cache = getattr(mb, "cache_dir", None) or "/tmp"
    os.makedirs(cache, exist_ok=True)
    # 1) Compact StVO atlas (drawn directly at target size so PNG stays tiny)
    stvo_path = os.path.join(cache, "ks041_stvo_compact.png")
    if not os.path.exists(stvo_path):
        im = Image.new("RGBA", (480, 160), (0, 0, 0, 0))
        dr = ImageDraw.Draw(im)
        # Cell 0: Z205 Vorfahrt gewaehren (inverted red-bordered triangle)
        dr.polygon([(11, 15), (149, 15), (80, 148)], fill=(210, 26, 26, 255))
        dr.polygon([(40, 34), (120, 34), (80, 116)], fill=(246, 246, 244, 255))
        # Cell 1: Z274-30 speed limit 30
        cx, cy = 240, 80
        dr.ellipse([cx - 72, cy - 72, cx + 72, cy + 72], fill=(210, 26, 26, 255))
        dr.ellipse([cx - 54, cy - 54, cx + 54, cy + 54], fill=(246, 246, 244, 255))
        _draw_centered(dr, (cx - 50, cy - 34, cx + 50, cy + 38), "30", _load_font(54), (18, 18, 20, 255))
        # Cell 2: H Haltestelle (green ring, yellow centre, green H)
        cx, cy = 400, 80
        dr.ellipse([cx - 72, cy - 72, cx + 72, cy + 72], fill=(22, 132, 52, 255))
        dr.ellipse([cx - 54, cy - 54, cx + 54, cy + 54], fill=(246, 196, 22, 255))
        _draw_centered(dr, (cx - 48, cy - 42, cx + 48, cy + 44), "H", _load_font(86), (22, 122, 48, 255))
        im.save(stvo_path, format="PNG", optimize=True)
    # 2) Red geranium + foliage card for planters & balconies (192x192 RGBA PNG)
    ger_path = os.path.join(cache, "ks041_geranium_card_192.png")
    if not os.path.exists(ger_path):
        rng = random.Random(4119)
        W = 192
        sc = W / 224.0
        gim = Image.new("RGBA", (W, W), (0, 0, 0, 0))
        gd = ImageDraw.Draw(gim)
        for _ in range(14):
            x0 = rng.randint(int(65 * sc), int(160 * sc))
            y0 = rng.randint(int(65 * sc), int(160 * sc))
            ang = rng.uniform(0, math.tau)
            ln = rng.uniform(35, 78) * sc
            gd.line([(x0, y0), (x0 + math.cos(ang) * ln, y0 + math.sin(ang) * ln)],
                    fill=(42, 50, 24, 255), width=max(1, int(round(rng.uniform(1.5, 2.5) * sc))))
        for i in range(220):
            r = rng.triangular(0, 102 * sc, 56 * sc)
            ang = rng.uniform(0, math.tau)
            cx = W * 0.5 + math.cos(ang) * r
            cy = W * 0.5 + math.sin(ang) * r
            la = ang + rng.uniform(-1.0, 1.0)
            L = rng.uniform(10, 20) * sc
            wid = L * rng.uniform(0.45, 0.65)
            ca, sa = math.cos(la), math.sin(la)
            px, py = -sa, ca
            pts = [
                (cx - ca * L * 0.5, cy - sa * L * 0.5),
                (cx - ca * L * 0.1 + px * wid, cy - sa * L * 0.1 + py * wid),
                (cx + ca * L * 0.55, cy + sa * L * 0.55),
                (cx - ca * L * 0.1 - px * wid, cy - sa * L * 0.1 - py * wid),
            ]
            depth = i / 220.0
            gb = int(62 + depth * 66 + rng.randint(-12, 12))
            rb = int(gb * rng.uniform(0.42, 0.58))
            bb = int(gb * rng.uniform(0.24, 0.34))
            gd.polygon(pts, fill=(max(12, min(200, rb)), max(28, min(215, gb)), max(10, min(120, bb)), 255))
        for i in range(60):
            r = rng.triangular(0, 96 * sc, 60 * sc)
            ang = rng.uniform(0, math.tau)
            cx = W * 0.5 + math.cos(ang) * r * 0.92
            cy = W * 0.48 + math.sin(ang) * r * 0.92 - 6 * sc
            if not (12 * sc <= cx <= W - 12 * sc and 12 * sc <= cy <= W - 12 * sc):
                continue
            rad = rng.uniform(6.5, 12.5) * sc
            gd.ellipse([cx - rad, cy - rad * 0.85, cx + rad, cy + rad * 0.85], fill=(150, 18, 22, 255))
            for k in range(4):
                aa = k * math.tau / 4 + rng.uniform(0, 0.8)
                px = cx + math.cos(aa) * rad * 0.38
                py = cy + math.sin(aa) * rad * 0.34
                rr = rad * rng.uniform(0.34, 0.46)
                col = (int(rng.uniform(206, 242)), int(rng.uniform(22, 54)), int(rng.uniform(22, 46)), 255)
                gd.ellipse([px - rr, py - rr * 0.85, px + rr, py + rr * 0.85], fill=col)
            gd.ellipse([cx - 1.4 * sc, cy - 1.4 * sc, cx + 1.4 * sc, cy + 1.4 * sc], fill=(250, 220, 90, 255))
        gim.save(ger_path, format="PNG", optimize=True)
    # 3) Cycle 6: crisp silver-framed 4x2 solar PV module grid (384x96 JPEG v2: thick bright silver
    #    frame, dark inner bezel, bright cell seams & diagonal sheen so module grid reads at altitude)
    pv_path = os.path.join(cache, "ks041_solar_pv_grid_v2.jpg")
    if not os.path.exists(pv_path):
        import numpy as _np
        pw, ph = 384, 96
        arr = _np.zeros((ph, pw, 3), dtype=_np.float32)
        arr[:, :] = (232, 237, 244)
        cols, rows = 4, 2
        cell_colors = [(14, 28, 68), (18, 36, 82), (22, 44, 94), (16, 32, 74)]
        for r in range(rows):
            for c in range(cols):
                x0 = int(round(c * pw / cols)) + 4
                x1 = int(round((c + 1) * pw / cols)) - 4
                y0 = int(round(r * ph / rows)) + 4
                y1 = int(round((r + 1) * ph / rows)) - 4
                base = cell_colors[(c * 3 + r * 5) % len(cell_colors)]
                for yy in range(y0, y1):
                    f = (yy - y0) / max(1, (y1 - y0 - 1))
                    arr[yy, x0:x1] = (base[0] * (0.82 + 0.34 * (1 - f)),
                                      base[1] * (0.82 + 0.34 * (1 - f)),
                                      base[2] * (0.82 + 0.30 * (1 - f)))
                # bright horizontal cell seams + center bus seam
                for k in range(1, 4):
                    yy = int(round(y0 + (y1 - y0) * k / 4.0))
                    arr[yy:yy + 1, x0:x1] = (74, 104, 158)
                ymid = int(round(0.5 * (y0 + y1)))
                arr[ymid:ymid + 1, x0:x1] = (96, 128, 184)
                # vertical cell seams + central silver busbar
                for k in range(1, 3):
                    xx = int(round(x0 + (x1 - x0) * k / 3.0))
                    arr[y0:y1, xx:xx + 1] = (66, 94, 148)
                xm = int(round(0.5 * (x0 + x1)))
                arr[y0:y1, xm:xm + 1] = (78, 108, 162)
                # diagonal gloss sheen band
                for yy in range(y0, y1):
                    xx = int(round(x0 + (x1 - x0) * (0.18 + 0.42 * (yy - y0) / max(1, y1 - y0))))
                    if x0 <= xx < x1 - 2:
                        arr[yy, xx:xx + 2] = _np.clip(arr[yy, xx:xx + 2] + (54, 70, 86), 0, 255)
                # crisp bright module silver bezel with dark inner shadow line
                arr[y0 - 2:y0, x0 - 2:x1 + 2] = (238, 242, 248)
                arr[y1:y1 + 2, x0 - 2:x1 + 2] = (248, 250, 254)
                arr[y0 - 2:y1 + 2, x0 - 2:x0] = (194, 202, 214)
                arr[y0 - 2:y1 + 2, x1:x1 + 2] = (170, 180, 196)
                arr[y0 - 1, x0:x1] = (54, 70, 104)
                arr[y0:y1, x0 - 1] = (54, 70, 104)
        # bright silver outer perimeter frame
        arr[0:2, :] = (238, 242, 248)
        arr[ph - 2:ph, :] = (246, 248, 252)
        arr[:, 0:2] = (198, 206, 218)
        arr[:, pw - 2:pw] = (170, 180, 196)
        # central horizontal module-rail seam
        ym = ph // 2
        arr[ym - 2:ym + 2, :] = (236, 241, 248)
        pim = Image.fromarray(arr.astype(_np.uint8), "RGB")
        pim.save(pv_path, format="JPEG", quality=86, optimize=True, progressive=False, subsampling=0)
    return {"stvo": stvo_path, "geranium": ger_path, "pv": pv_path}


def _build_shared_plaster_mat(mb, name, spec, diff_path, factor_rgb):
    """Build PBR painted-plaster material reusing one shared diff map via baseColorFactor."""
    import bpy
    from mapkit.core import PBR_LIB_DIR

    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = float(spec.get("metallic", 0.0))
    bsdf.inputs["Roughness"].default_value = float(spec.get("roughness", 0.86))
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 0.0
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tex_d = nt.nodes.new("ShaderNodeTexImage")
    tex_d.image = bpy.data.images.load(diff_path, check_existing=True)
    tex_d.image.colorspace_settings.name = "sRGB"
    if abs(factor_rgb[0] - 1.0) < 1e-4 and abs(factor_rgb[1] - 1.0) < 1e-4 and abs(factor_rgb[2] - 1.0) < 1e-4:
        nt.links.new(tex_d.outputs["Color"], bsdf.inputs["Base Color"])
    else:
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.blend_type = "MULTIPLY"
        mix.inputs["Factor"].default_value = 1.0
        nt.links.new(tex_d.outputs["Color"], mix.inputs[6])
        mix.inputs[7].default_value = (float(factor_rgb[0]), float(factor_rgb[1]), float(factor_rgb[2]), 1.0)
        nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])

    if spec.get("nor") and os.path.exists(os.path.join(PBR_LIB_DIR, spec["nor"])):
        n_path = mb._cached_polyhaven(spec["nor"], max_dim=int(spec.get("max_dim", 384)), quality=86)
        tex_n = nt.nodes.new("ShaderNodeTexImage")
        tex_n.image = bpy.data.images.load(n_path, check_existing=True)
        tex_n.image.colorspace_settings.name = "Non-Color"
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = float(spec.get("nor_strength", 0.75))
        nt.links.new(tex_n.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    if spec.get("rough") and os.path.exists(os.path.join(PBR_LIB_DIR, spec["rough"])):
        r_path = mb._cached_polyhaven(spec["rough"], max_dim=int(spec.get("max_dim", 384)), quality=82)
        tex_r = nt.nodes.new("ShaderNodeTexImage")
        tex_r.image = bpy.data.images.load(r_path, check_existing=True)
        tex_r.image.colorspace_settings.name = "Non-Color"
        nt.links.new(tex_r.outputs["Color"], bsdf.inputs["Roughness"])
    return mat


def register_custom_materials(scene):
    mb = scene.mat_bank
    tex_ks = _ensure_ks041_compact_textures(mb)
    # Override compact 3-cell StVO atlas + override FurnitureDE geranium planter card texture
    mb._proc_files["StvoSignsAtlasDE"] = tex_ks["stvo"]
    mb._proc_files["KS041_SolarPVGridDE"] = tex_ks["pv"]
    try:
        furniture_de._ensure_all_furnde_textures()
        furniture_de._TEX_MAT_DEFS["FurnDE_PlanterShrub"] = (tex_ks["geranium"], 0.74, 0.0, 0.22, True, "mask")
        furniture_de._TEX_MAT_DEFS["KS041_GeraniumDE"] = (tex_ks["geranium"], 0.74, 0.0, 0.22, True, "mask")
        mb._proc_files["FurnDE_PlanterShrub"] = tex_ks["geranium"]
    except Exception:
        pass
    # Shared PBR painted-plaster diffuse map (baseColorFactor per tint) -> zero extra diff images per tint
    plaster_spec = dict(mb._tex_specs.get("plaster_cream_de", {}), tint=None, max_dim=384)
    if "diff" in plaster_spec:
        sh_plaster = mb._cached_polyhaven(plaster_spec["diff"], max_dim=384, quality=84, tint=(1.22, 1.15, 0.99))
        shared_plaster = {
            "plaster_cream_de": (plaster_spec, sh_plaster, (1.000, 1.000, 1.000)),
            "plaster_warm_de": (plaster_spec, sh_plaster, (0.918, 0.852, 0.869)),
            "plaster_grey_de": (plaster_spec, sh_plaster, (0.689, 0.748, 0.889)),
            "KS041_PlasterOchrePBR": (plaster_spec, sh_plaster, (1.040, 0.970, 0.750)),
            "KS041_PlasterSagePBR": (plaster_spec, sh_plaster, (0.880, 1.020, 1.100)),
            "KS041_PlasterRosePBR": (plaster_spec, sh_plaster, (0.980, 0.950, 1.080)),
            "KS041_PlasterSlatePBR": (plaster_spec, sh_plaster, (0.840, 1.000, 1.240)),
            "KS041_SandstonePBR": (plaster_spec, sh_plaster, (0.970, 0.940, 0.880)),
        }
        for k in list(shared_plaster.keys()):
            mb._tex_specs.pop(k, None)
        # Cycle 6 B3 budget reclaim: trim heavy PBR maps from B3 (red_brick/granite/concrete_wall) so expanded
        # PV + docks stay on the crisp 512/q84 tier; maps remain full-res on B1/B2/B4/B5/B6.
        try:
            _b3_names = scene.name.lower()
        except Exception:
            _b3_names = ""
        if "waldau_bildung" in _b3_names:
            for _mn in ("brick_red_de", "granite_de", "concrete_conc"):
                _sp = mb._tex_specs.get(_mn)
                if isinstance(_sp, dict):
                    _sp2 = dict(_sp)
                    _sp2["rough"] = None
                    _sp2["max_dim"] = 384
                    mb._tex_specs[_mn] = _sp2
        if "waitzstrasse" in _b3_names:
            # Cycle 6 B6 budget reclaim: trim roof/granite/concrete map dims to 256 so B6 returns to the 384/q68 tier
            for _mn in ("roof_clay_de", "granite_de", "concrete_conc"):
                _sp = mb._tex_specs.get(_mn)
                if isinstance(_sp, dict):
                    _sp2 = dict(_sp)
                    _sp2["max_dim"] = 256
                    mb._tex_specs[_mn] = _sp2
        orig_get = mb.get

        def ks_get(name):
            import bpy
            if name in bpy.data.materials:
                mb._blender_mats[name] = name
                return bpy.data.materials[name]
            if name in shared_plaster:
                spec, diff_path, frac = shared_plaster[name]
                mat = _build_shared_plaster_mat(mb, name, spec, diff_path, frac)
                mb._blender_mats[name] = name
                return mat
            if name == "StvoSignsAtlasDE":
                mb._proc_files["StvoSignsAtlasDE"] = tex_ks["stvo"]
                mat = mb._build_proc_mat(name)
                mb._blender_mats[name] = name
                return mat
            if name in ("BotanicalLeafMaskDE", "BotanicalLeafDarkDE"):
                mb._proc_files["BotanicalLeafMaskDE"] = os.path.join(mb.cache_dir, "ks041_privet_leaf_mask_256.png")
                mat = mb._build_leaf_mask_mat(name)
                mb._blender_mats[name] = name
                return mat
            if name == "KS041_SolarPVGridDE":
                mb._proc_files["KS041_SolarPVGridDE"] = tex_ks["pv"]
                mat = mb._build_proc_mat(name)
                try:
                    for nd in mat.node_tree.nodes:
                        if nd.type == "BSDF_PRINCIPLED":
                            nd.inputs["Roughness"].default_value = 0.20
                            nd.inputs["Metallic"].default_value = 0.38
                            if "Specular IOR Level" in nd.inputs:
                                nd.inputs["Specular IOR Level"].default_value = 0.58
                except Exception:
                    pass
                mb._blender_mats[name] = name
                return mat
            return orig_get(name)

        mb.get = ks_get
    # Cycle 5 compact alpha textures: save ~25 KiB/block via 256px BotanicalLeafMask (keeps photo-tex budgets under 2.14 MiB)
    try:
        leaf_path = os.path.join(mb.cache_dir, "ks041_privet_leaf_mask_256.png")
        if not os.path.exists(leaf_path):
            _lp = getattr(mb, "_proc_files", {}).get("BotanicalLeafMaskDE") or os.path.join(mb.cache_dir, "mk_botanical_privet_leaf_mask.png")
            if os.path.exists(_lp):
                _li = Image.open(_lp).convert("RGBA")
                if max(_li.size) > 256:
                    _li = _li.resize((256, 256), Image.Resampling.LANCZOS)
                _li.save(leaf_path, format="PNG", optimize=True)
        if os.path.exists(leaf_path):
            mb._proc_files["BotanicalLeafMaskDE"] = leaf_path
            mb._proc_files["BotanicalLeafDarkDE"] = leaf_path
        mb._proc_files["StvoSignsAtlasDE"] = tex_ks["stvo"]
        mb._proc_files["KS041_SolarPVGridDE"] = tex_ks["pv"]
    except Exception:
        pass
    mats = [
        ("IndustrialPanelGreyDE", (0.52, 0.54, 0.56), 0.72, 0.10, 0.24),
        ("IndustrialPanelAnthraciteDE", (0.16, 0.17, 0.19), 0.64, 0.15, 0.28),
        ("CommercialPanelWhiteDE", (0.78, 0.79, 0.77), 0.70, 0.05, 0.24),
        ("CommercialGlassBlueDE", (0.11, 0.20, 0.28), 0.16, 0.22, 0.65),
        ("CommercialCanopyDE", (0.72, 0.73, 0.72), 0.55, 0.15, 0.30),
        ("DRKRedDE", (0.58, 0.06, 0.06), 0.58, 0.05, 0.26),
        ("GalvSteelDE", (0.58, 0.60, 0.62), 0.40, 0.80, 0.45),
        ("DarkMetalFrameDE", (0.15, 0.16, 0.18), 0.42, 0.60, 0.36),
        ("RedSteelDE", (0.62, 0.10, 0.10), 0.45, 0.45, 0.35),
        ("ConcreteLightDE", (0.68, 0.68, 0.66), 0.86, 0.0, 0.22),
        ("SandstoneBuffDE", (0.72, 0.63, 0.49), 0.82, 0.0, 0.25),
        ("PlasterOchreDE", (0.80, 0.67, 0.42), 0.82, 0.0, 0.22),
        ("PlasterSageDE", (0.66, 0.70, 0.63), 0.82, 0.0, 0.22),
        ("PlasterRoseDE", (0.76, 0.63, 0.58), 0.82, 0.0, 0.22),
        ("PlasterSlateBlueDE", (0.55, 0.62, 0.68), 0.82, 0.0, 0.22),
        ("RM_ZebraWhite", (0.86, 0.86, 0.84), 0.74, 0.0, 0.22),
        ("BridgeGreenSteelDE", (0.09, 0.25, 0.17), 0.48, 0.45, 0.38),
        ("TimberFenceWoodDE", (0.36, 0.24, 0.14), 0.84, 0.0, 0.16),
        ("TimberFenceDarkDE", (0.22, 0.14, 0.09), 0.86, 0.0, 0.14),
        ("TimberRoofShedDE", (0.24, 0.16, 0.11), 0.82, 0.0, 0.18),
        ("GreenhouseFrameDE", (0.66, 0.68, 0.70), 0.36, 0.72, 0.42),
        ("FlowerBoxRedDE", (0.64, 0.11, 0.09), 0.76, 0.0, 0.18),
        ("CarTireDE", (0.045, 0.046, 0.050), 0.84, 0.0, 0.05),
        ("CarRimDE", (0.70, 0.72, 0.75), 0.28, 0.82, 0.42),
        ("SolarPVBlueDE", (0.035, 0.065, 0.14), 0.22, 0.35, 0.55),
        ("YellowSafetyDE", (0.82, 0.62, 0.06), 0.48, 0.10, 0.30),
        ("DockConcreteDE", (0.50, 0.50, 0.49), 0.88, 0.0, 0.20),
        ("NVVGreenDE", (0.05, 0.36, 0.16), 0.42, 0.15, 0.30),
        ("PolytunnelFilmDE", (0.76, 0.82, 0.85), 0.32, 0.05, 0.48),
    ]
    for name, rgb, rough, metal, spec in mats:
        try:
            mb.register_solid_mat(name, rgb, roughness=rough, metallic=metal, spec=spec)
        except Exception:
            pass
    make_ped_bridge_sign_tex(scene)

    make_sign_tex(scene, "SignBildungDE", "HAUS DER BILDUNG", (30, 48, 74), (248, 250, 252), "KASSEL-WALDAU", (238, 198, 82))
    make_sign_tex(scene, "SignVinylitDE", "VINYLIT FASSADEN", (24, 26, 30), (242, 244, 248), "FASSADEN & KLINKER", (220, 74, 58))
    make_sign_tex(scene, "SignDRKDE", "DRK KASSEL-WOLFHAGEN", (186, 24, 26), (252, 252, 252), "ELAN  RETTUNGSDIENST", (255, 236, 220))
    make_sign_tex(scene, "SignFitnessDE", "FITNESS-CENTER", (24, 38, 68), (250, 250, 252), "INDUSTRIEPARK WALDAU", (90, 190, 245))
    make_sign_tex(scene, "SignIHKDE", "IHK-PRUEFUNGSZENTRUM", (32, 40, 52), (248, 248, 250), "KASSEL", (218, 186, 86))
    make_sign_tex(scene, "SignSpeckDE", "MOEBEL SPECK", (182, 26, 28), (252, 250, 246), "KASSEL-WALDAU", (250, 224, 150))
    make_sign_tex(scene, "SignHansmannDE", "HANSMANN", (34, 54, 96), (248, 250, 252), "POLSTERMOEBEL", (238, 204, 92))
    make_sign_tex(scene, "SignLehrbauDE", "LEHRBAUSTELLE", (172, 112, 22), (250, 248, 242), "BILDUNGSZENTRUM BAU", (58, 44, 32))
    make_sign_tex(scene, "SignWaldauParkDE", "INDUSTRIEPARK WALDAU", (44, 56, 72), (248, 248, 250), "GEWERBEGEBIET", (220, 196, 110))
    make_sign_tex(scene, "SignInventarkreiselDE", "INVENTARKREISEL", (36, 92, 62), (250, 250, 246), "MOEBEL & AUSSTATTUNG", (236, 210, 118))
    make_sign_tex(scene, "SignAutohausDE", "AUTOHAUS INTEX", (26, 66, 128), (250, 250, 252), "SERVICE & HANDEL", (236, 200, 90))
    make_sign_tex(scene, "SignGLSDE", "GLS LOGISTIK", (16, 40, 86), (250, 208, 34), "DEPOT KASSEL-WALDAU", (240, 240, 244))
    make_sign_tex(scene, "SignAccademiaDE", "L'ACCADEMIA", (96, 32, 28), (250, 246, 232), "RISTORANTE", (230, 196, 110))


# ==============================================================================
# Geometry helpers
# ==============================================================================

def _flip_for_normal(scene, p0, p1, p2, p3, expected_n):
    a = scene.to_local(*p0)
    b = scene.to_local(*p1)
    c = scene.to_local(*p2)
    if expected_n is None:
        return (p0, p1, p2, p3), False
    en = (expected_n[0], -expected_n[2], expected_n[1])
    e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
    e2 = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    if nx * en[0] + ny * en[1] + nz * en[2] < 0.0:
        return (p0, p3, p2, p1), True
    return (p0, p1, p2, p3), False


def add_quad_world(scene, p0, p1, p2, p3, mat, uv_scale=2.5, smooth=False, expected_n=None, uv_rect=None):
    mat = rmat(mat)
    pts, flipped = _flip_for_normal(scene, p0, p1, p2, p3, expected_n)
    loc = [scene.to_local(*p) for p in pts]
    if uv_rect is not None:
        u0, v0, u1, v1 = uv_rect
        uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
        if flipped:
            uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
    else:
        inv = 1.0 / max(0.1, float(uv_scale))
        w = math.sqrt(sum((pts[1][k] - pts[0][k]) ** 2 for k in range(3))) * inv
        h = math.sqrt(sum((pts[3][k] - pts[0][k]) ** 2 for k in range(3))) * inv
        uvs = [(0.0, 0.0), (w, 0.0), (w, h), (0.0, h)]
        if flipped:
            uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
    idxs = [scene.mesh.add_vert(*p) for p in loc]
    scene.mesh.add_face(idxs, mat, uvs=uvs, smooth=smooth)


def add_tri_world(scene, p0, p1, p2, mat, uv_scale=2.0, expected_n=None, uv_rect=None):
    mat = rmat(mat)
    a = scene.to_local(*p0); b = scene.to_local(*p1); c = scene.to_local(*p2)
    pts = (p0, p1, p2)
    if expected_n is not None:
        en = (expected_n[0], -expected_n[2], expected_n[1])
        e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
        e2 = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
        nx = e1[1] * e2[2] - e1[2] * e2[1]
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        nz = e1[0] * e2[1] - e1[1] * e2[0]
        if nx * en[0] + ny * en[1] + nz * en[2] < 0.0:
            pts = (p0, p2, p1)
    loc = [scene.to_local(*p) for p in pts]
    if uv_rect is not None:
        u0, v0, u1, v1 = uv_rect
        uvs = [(u0, v0), (u1, v0), (0.5 * (u0 + u1), v1)]
    else:
        inv = 1.0 / max(0.1, float(uv_scale))
        e1 = math.sqrt(sum((pts[1][k] - pts[0][k]) ** 2 for k in range(3))) * inv
        e2 = math.sqrt(sum((pts[2][k] - pts[0][k]) ** 2 for k in range(3))) * inv
        uvs = [(0.0, 0.0), (e1, 0.0), (0.5 * e2, e2)]
    idxs = [scene.mesh.add_vert(*p) for p in loc]
    scene.mesh.add_face(idxs, mat, uvs=uvs, smooth=False)


def add_box_world(scene, wx0, wx1, wy0, wy1, wz0, wz1, mat, uv_scale=2.5, skip_bottom=True):
    mat = rmat(mat)
    if wx1 < wx0:
        wx0, wx1 = wx1, wx0
    if wy1 < wy0:
        wy0, wy1 = wy1, wy0
    if wz1 < wz0:
        wz0, wz1 = wz1, wz0
    lx0, lx1 = wx0 - scene.anchor_x, wx1 - scene.anchor_x
    ly0, ly1 = -(wz1 - scene.anchor_z), -(wz0 - scene.anchor_z)
    lz0, lz1 = wy0 - scene.anchor_y, wy1 - scene.anchor_y
    scene.mesh.add_box_world((lx0, ly0, lz0), (lx1, ly1, lz1), mat, uv_scale=1.0 / max(0.1, float(uv_scale)), skip_bottom=skip_bottom)


def add_cyl_world(scene, wx, wz, y0, y1, r, mat, segs=10, uv_scale=2.0, cap_top=True, cap_bottom=False):
    mat = rmat(mat)
    lx, ly, lz0 = scene.to_local(wx, y0, wz)
    _, _, lz1 = scene.to_local(wx, y1, wz)
    scene.mesh.add_cylinder_world(lx, ly, lz0, lz1, r, mat, segs=segs, cap_top=cap_top, cap_bottom=cap_bottom, uv_scale=1.0 / max(0.1, float(uv_scale)))


def add_fascia_sign(scene, wx, wy, wz, nx, nz, width, height, sign_mat, depth=0.20):
    sign_mat = rmat(sign_mat)
    nl = math.hypot(nx, nz) or 1.0
    nx, nz = nx / nl, nz / nl
    tx, tz = -nz, nx
    hw = width * 0.5
    hh = height * 0.5
    hd = depth * 0.5

    def P(su, sy, sn):
        return (wx + tx * su * hw + nx * sn * hd, wy + sy * hh, wz + tz * su * hw + nz * sn * hd)

    add_quad_world(scene, P(-1, -1, 1), P(1, -1, 1), P(1, 1, 1), P(-1, 1, 1), sign_mat,
                   expected_n=(nx, 0, nz), uv_rect=(0.0, 0.0, 1.0, 1.0))
    add_quad_world(scene, P(1, -1, -1), P(-1, -1, -1), P(-1, 1, -1), P(1, 1, -1), "DarkMetalFrameDE", expected_n=(-nx, 0, -nz))


# ==============================================================================
# Footprint & asphalt guards
# ==============================================================================

def poly_signed_area(pts):
    s = 0.0
    n = len(pts)
    for i in range(n):
        x0, z0 = pts[i]
        x1, z1 = pts[(i + 1) % n]
        s += x0 * z1 - x1 * z0
    return 0.5 * s


def poly_centroid(pts):
    return sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)


def ensure_ccw(pts):
    return list(reversed(pts)) if poly_signed_area(pts) > 0 else list(pts)


def clean_poly(pts, eps=0.30, max_pts=14):
    cl = []
    for p in pts:
        pt = (float(p[0]), float(p[1]))
        if not cl or math.hypot(pt[0] - cl[-1][0], pt[1] - cl[-1][1]) > eps:
            cl.append(pt)
    if len(cl) >= 2 and math.hypot(cl[0][0] - cl[-1][0], cl[0][1] - cl[-1][1]) <= eps:
        cl.pop()
    if len(cl) > max_pts:
        step = len(cl) / float(max_pts)
        cl = [cl[int(i * step)] for i in range(max_pts)]
    return cl


def clear_of_asphalt(scene, wx, wz, pad=0.85):
    return not scene.fsb.has_asphalt_pad(wx, wz, pad=pad)


def safe_footprint(scene, pts, min_area=16.0, pad=0.85, max_pts=14):
    pts = clean_poly(ensure_ccw(pts), max_pts=max_pts)
    if len(pts) < 3 or abs(poly_signed_area(pts)) < min_area:
        return None
    cx0, cz0 = poly_centroid(pts)
    n = len(pts)
    for fac in (1.0, 0.985, 0.96, 0.93, 0.90, 0.86, 0.82, 0.77, 0.72, 0.66, 0.60, 0.54, 0.48, 0.42, 0.36, 0.30, 0.25):
        test = [(cx0 + (p[0] - cx0) * fac, cz0 + (p[1] - cz0) * fac) for p in pts]
        if abs(poly_signed_area(test)) < min_area:
            return None
        ok = True
        for i in range(n):
            a, b = test[i], test[(i + 1) % n]
            seg = math.hypot(b[0] - a[0], b[1] - a[1])
            ns = max(1, int(math.ceil(seg / 0.8)))
            for k in range(ns + 1):
                t = k / float(ns)
                x = a[0] + (b[0] - a[0]) * t
                z = a[1] + (b[1] - a[1]) * t
                if not clear_of_asphalt(scene, x, z, pad=pad):
                    ok = False
                    break
            if not ok:
                break
        if ok and not clear_of_asphalt(scene, cx0, cz0, pad=pad):
            ok = False
        if ok:
            return test
    return None


def safe_footprint_tiered(scene, pts, min_area=16.0, max_pts=14):
    fp = safe_footprint(scene, pts, min_area=min_area, pad=0.85, max_pts=max_pts)
    if fp is not None:
        return fp
    fp = safe_footprint(scene, pts, min_area=min_area, pad=0.55, max_pts=max_pts)
    if fp is not None:
        return fp
    fp = safe_footprint(scene, pts, min_area=max(10.0, min_area * 0.6), pad=0.40, max_pts=max_pts)
    if fp is not None:
        return fp
    return safe_footprint(scene, pts, min_area=max(8.0, min_area * 0.45), pad=0.33, max_pts=max_pts)


def surface_max_ground(scene, wx, wz):
    try:
        return float(scene.fsb.surface_y(wx, wz, mode="max_ground"))
    except Exception:
        return float(scene.ground_y(wx, wz))


def safe_spot(scene, wx, wz, pad=1.4, max_r=10.0, box=None):
    bx0, bx1, bz0, bz1 = box if box is not None else BBOX

    def ok(x, z):
        if not (bx0 + 1.0 <= x <= bx1 - 1.0 and bz0 + 1.0 <= z <= bz1 - 1.0):
            return False
        return clear_of_asphalt(scene, x, z, pad=pad)

    if ok(wx, wz):
        return wx, wz
    for r in (0.8, 1.5, 2.3, 3.2, 4.3, 5.6, 7.2, max_r):
        for k in range(12):
            a = math.tau * k / 12.0
            tx, tz = wx + r * math.cos(a), wz + r * math.sin(a)
            if ok(tx, tz):
                return tx, tz
    return None


def point_in_poly(x, z, poly):
    inside = False
    n = len(poly)
    j = n - 1
    for i in range(n):
        xi, zi = poly[i]
        xj, zj = poly[j]
        if ((zi > z) != (zj > z)) and (x < (xj - xi) * (z - zi) / (zj - zi + 1e-12) + xi):
            inside = not inside
        j = i
    return inside


def dist_point_seg(px, pz, ax, az, bx, bz):
    dx, dz = bx - ax, bz - az
    l2 = dx * dx + dz * dz
    if l2 < 1e-9:
        return math.hypot(px - ax, pz - az)
    t = max(0.0, min(1.0, ((px - ax) * dx + (pz - az) * dz) / l2))
    return math.hypot(px - (ax + dx * t), pz - (az + dz * t))


def point_near_polys(x, z, polys, margin=1.5):
    for poly in polys:
        if len(poly) < 3:
            continue
        xs = [p[0] for p in poly]
        zs = [p[1] for p in poly]
        if x < min(xs) - margin or x > max(xs) + margin or z < min(zs) - margin or z > max(zs) + margin:
            continue
        if point_in_poly(x, z, poly):
            return True
        n = len(poly)
        for i in range(n):
            a, b = poly[i], poly[(i + 1) % n]
            if dist_point_seg(x, z, a[0], a[1], b[0], b[1]) < margin:
                return True
    return False


# ==============================================================================
# Bespoke Waldau Commercial / Civic Hall Hero
# ==============================================================================

def add_service_dock_edge(scene, poly, gmax, band_h, edge_idx, n_doors=2, with_dock=True, seed=1):
    """Commercial rear/service elevation: sectional steel service doors (GarageDoorSteelDE, non-emissive),
    concrete loading dock apron, yellow dock bumpers and safety guard bollards."""
    n = len(poly)
    a, b = poly[edge_idx % n], poly[(edge_idx + 1) % n]
    dx, dz = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dz)
    if L < 5.0:
        return
    nx, nz = dz / L, -dx / L
    cx = sum(p[0] for p in poly) / n; cz = sum(p[1] for p in poly) / n
    mx, mz = 0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])
    if (mx - cx) * nx + (mz - cz) * nz < 0:
        nx, nz = -nx, -nz
    tx, tz = dx / L, dz / L
    door_w = min(2.75, max(2.2, L * 0.16))
    door_h = min(3.35, max(2.85, band_h - 0.55))
    y_bot = gmax + 0.92 if with_dock else gmax + 0.66
    y_top = y_bot + door_h
    # Check if outward dock slab is clear of asphalt
    dock_clear = all(clear_of_asphalt(scene, a[0] + dx * t + nx * d, a[1] + dz * t + nz * d, pad=0.42)
                     for t in (0.12, 0.5, 0.88) for d in (0.35, 0.95, 1.55))
    if dock_clear and with_dock:
        # Emit dock apron as oriented quads (edge-aligned rectangle)
        p_a0 = (a[0] + tx * (L * 0.08), a[1] + tz * (L * 0.08))
        p_a1 = (b[0] - tx * (L * 0.08), b[1] - tz * (L * 0.08))
        p0 = (p_a0[0] + nx * 0.04, y_bot - 0.04, p_a0[1] + nz * 0.04)
        p1 = (p_a1[0] + nx * 0.04, y_bot - 0.04, p_a1[1] + nz * 0.04)
        p2 = (p_a1[0] + nx * 1.42, y_bot - 0.04, p_a1[1] + nz * 1.42)
        p3 = (p_a0[0] + nx * 1.42, y_bot - 0.04, p_a0[1] + nz * 1.42)
        add_quad_world(scene, p3, p2, p1, p0, "DockConcreteDE", uv_scale=2.5, expected_n=(0, 1, 0))
        # Front vertical face down into ground (buried skirt)
        gy_low = min(surface_max_ground(scene, p2[0], p2[2]), surface_max_ground(scene, p3[0], p3[2])) - 0.90
        add_quad_world(scene, (p3[0], gy_low, p3[2]), (p2[0], gy_low, p2[2]), p2, p3, "DockConcreteDE", uv_scale=2.5, expected_n=(nx, 0, nz))
        # Yellow warning edge stripe on dock top
        add_quad_world(scene, (p3[0] - tx * 0.0 - nx * 0.16, y_bot - 0.03, p3[2] - nz * 0.16),
                       (p2[0] - nx * 0.16, y_bot - 0.03, p2[2] - nz * 0.16),
                       (p2[0], y_bot - 0.03, p2[2]), (p3[0], y_bot - 0.03, p3[2]),
                       "YellowSafetyDE", uv_scale=2.0, expected_n=(0, 1, 0))
    # Sectional steel service doors + dark frame + yellow dock bumpers / guard bollards
    for k in range(max(1, n_doors)):
        t_c = (k + 0.5) / float(max(1, n_doors))
        # Clamp away from corners
        uc = max(door_w * 0.5 + 1.2, min(L - door_w * 0.5 - 1.2, L * t_c))
        dmx = a[0] + tx * uc + nx * 0.10
        dmz = a[1] + tz * uc + nz * 0.10
        # Door panel (GarageDoorSteelDE, non-emissive)
        d0 = (dmx - tx * door_w * 0.5, y_bot, dmz - tz * door_w * 0.5)
        d1 = (dmx + tx * door_w * 0.5, y_bot, dmz + tz * door_w * 0.5)
        d2 = (dmx + tx * door_w * 0.5, y_top, dmz + tz * door_w * 0.5)
        d3 = (dmx - tx * door_w * 0.5, y_top, dmz - tz * door_w * 0.5)
        add_quad_world(scene, d0, d1, d2, d3, "GarageDoorSteelDE", uv_scale=2.2, expected_n=(nx, 0, nz))
        # Dark steel surround frame (jambs + lintel)
        fw = 0.14
        for (ou, oy0, oy1, sw) in ((-door_w * 0.5 - fw * 0.5, y_bot, y_top + fw, fw),
                                   (door_w * 0.5 + fw * 0.5, y_bot, y_top + fw, fw),
                                   (0.0, y_top + fw * 0.5, y_top + fw * 1.5, door_w + fw * 2.2)):
            qx = dmx + tx * ou + nx * 0.04
            qz = dmz + tz * ou + nz * 0.04
            add_quad_world(scene,
                           (qx - tx * sw * 0.5, oy0, qz - tz * sw * 0.5), (qx + tx * sw * 0.5, oy0, qz + tz * sw * 0.5),
                           (qx + tx * sw * 0.5, oy1, qz + tz * sw * 0.5), (qx - tx * sw * 0.5, oy1, qz - tz * sw * 0.5),
                           "DarkMetalFrameDE", uv_scale=1.6, expected_n=(nx, 0, nz))
        # Yellow dock bumpers on both sides of door + top red/white hazard bar (DRKRedDE)
        for sb in (-1.0, 1.0):
            bu = uc + sb * (door_w * 0.5 + 0.34)
            bmx = a[0] + tx * bu + nx * 0.24
            bmz = a[1] + tz * bu + nz * 0.24
            if clear_of_asphalt(scene, bmx, bmz, pad=0.10):
                add_box_world(scene, bmx - 0.12, bmx + 0.12, y_bot - 0.26, y_bot + 0.16, bmz - 0.12, bmz + 0.12,
                              "YellowSafetyDE", 1.5, skip_bottom=True)
        add_quad_world(scene, (d3[0], y_top + 0.04, d3[2]), (d2[0], y_top + 0.04, d2[2]),
                       (d2[0], y_top + 0.16, d2[2]), (d3[0], y_top + 0.16, d3[2]),
                       "DRKRedDE", uv_scale=1.6, expected_n=(nx, 0, nz))
        # Standalone yellow safety bollards beside dock bay if clear of asphalt
        for sb in (-1.0, 1.0):
            gu = uc + sb * (door_w * 0.5 + 1.15)
            gx = a[0] + tx * gu + nx * 1.05
            gz = a[1] + tz * gu + nz * 1.05
            if clear_of_asphalt(scene, gx, gz, pad=0.45):
                gy = surface_max_ground(scene, gx, gz)
                add_cyl_world(scene, gx, gz, gy - 0.35, gy + 0.95, 0.11, "YellowSafetyDE", segs=8, uv_scale=1.5, cap_top=True)


# Cycle 6 medium commercial halls receiving enlarged concrete dock aprons, hazard edge stripes,
# yellow bumpers/bollards, sectional slat-ribbed doors & deep corrugated steel rain hoods (B1-B3)
KS041_MEDIUM_DOCKS = {
    "Building_DEHE06180000tRkx": 0,   # B1 large hall (91 m edge)
    "Building_DEHE06180000tRkp": 0,   # B1 warehouse hall (64 m edge)
    "Building_DEHE06180000tRkk": 2,   # Cycle 6 extra B1 hall (50.5 m yard edge)
    "Building_DEHE06180000tRE7": 0,   # B2 large hall (68 m edge)
    "way/198875114": 5,               # B2 hall (60 m edge)
    "Building_DEHE06180000tREc": 0,   # B2 medium hall (53 m edge)
    "Building_DEHE06180000tRDS": 2,   # Cycle 6 extra B2 hall (50.7 m edge)
    "way/124905388": 0,               # B3 large warehouse hall (61 m edge)
}


def add_medium_hall_dock_edge(scene, fr, gmax, uc, door_w=2.75, door_h=3.05, with_hood=True,
                              apron_extra=1.05, hood_depth=1.92):
    """Cycle 6: larger concrete loading-dock apron with yellow/anthracite hazard-striped front
    edge, yellow rubber bumpers/guard bollards, sectional GarageDoorSteelDE door with horizontal
    steel slat ribs (non-emissive) and a deep, wide corrugated steel weather rain hood (Regendach)
    with galvanized fascia, side bands, wall flashing, diagonal brackets and tension rods."""
    p0x, p0z = fr["p0"]
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    face_n = (nx, 0.0, nz)

    def pt(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    y_bot = gmax + 0.88
    y_top = y_bot + door_h
    apron_hw = door_w * 0.5 + apron_extra
    apron_d = 1.75
    ua, ub = uc - apron_hw, uc + apron_hw
    # concrete dock apron slab (full box buried down to terrain at front skirt)
    gs_pts = [surface_max_ground(scene, *pt(ua, y_bot, apron_d)[0::2]), surface_max_ground(scene, *pt(ub, y_bot, apron_d)[0::2]),
              surface_max_ground(scene, *pt(ua, y_bot, 0.05)[0::2]), surface_max_ground(scene, *pt(ub, y_bot, 0.05)[0::2])]
    gy_low = min(gs_pts) - 0.90
    _emit_face_box(scene, fr, ua, ub, gy_low, y_bot - 0.04, 0.05, apron_d, "DockConcreteDE", uv_scale=2.2)
    # yellow / anthracite hazard-striped warning edge along apron front
    y_stripe = y_bot - 0.032
    d_s0, d_s1 = apron_d - 0.34, apron_d - 0.03
    n_hz = max(8, int(round((ub - ua) / 0.50)))
    for k in range(n_hz):
        hu0 = ua + (ub - ua) * k / float(n_hz)
        hu1 = ua + (ub - ua) * (k + 1) / float(n_hz)
        hmat = "YellowSafetyDE" if k % 2 == 0 else "IndustrialPanelAnthraciteDE"
        add_quad_world(scene, pt(hu0, y_stripe, d_s0), pt(hu1, y_stripe, d_s0),
                       pt(hu1, y_stripe, d_s1), pt(hu0, y_stripe, d_s1),
                       hmat, uv_scale=1.8, expected_n=(0, 1, 0))
    # sectional steel service door (GarageDoorSteelDE non-emissive) + dark frame + red hazard header
    add_quad_world(scene, pt(uc - door_w * 0.5, y_bot, 0.10), pt(uc + door_w * 0.5, y_bot, 0.10),
                   pt(uc + door_w * 0.5, y_top, 0.10), pt(uc - door_w * 0.5, y_top, 0.10),
                   "GarageDoorSteelDE", uv_scale=2.2, expected_n=face_n)
    # horizontal sectional-door slat ribs (bright steel strips) + dark rubber bottom seal
    for k in range(5):
        yr = y_bot + door_h * (0.17 + 0.17 * k)
        add_quad_world(scene, pt(uc - door_w * 0.5 + 0.05, yr, 0.132), pt(uc + door_w * 0.5 - 0.05, yr, 0.132),
                       pt(uc + door_w * 0.5 - 0.05, yr + 0.058, 0.132), pt(uc - door_w * 0.5 + 0.05, yr + 0.058, 0.132),
                       "GalvSteelDE", uv_scale=1.6, expected_n=face_n)
    add_quad_world(scene, pt(uc - door_w * 0.5 + 0.04, y_bot, 0.125), pt(uc + door_w * 0.5 - 0.04, y_bot, 0.125),
                   pt(uc + door_w * 0.5 - 0.04, y_bot + 0.13, 0.125), pt(uc - door_w * 0.5 + 0.04, y_bot + 0.13, 0.125),
                   "DarkMetalFrameDE", uv_scale=1.6, expected_n=face_n)
    fw = 0.13
    _emit_face_box(scene, fr, uc - door_w * 0.5 - fw, uc - door_w * 0.5, y_bot, y_top + fw, 0.06, 0.22, "DarkMetalFrameDE", uv_scale=1.6)
    _emit_face_box(scene, fr, uc + door_w * 0.5, uc + door_w * 0.5 + fw, y_bot, y_top + fw, 0.06, 0.22, "DarkMetalFrameDE", uv_scale=1.6)
    _emit_face_box(scene, fr, uc - door_w * 0.5 - fw, uc + door_w * 0.5 + fw, y_top, y_top + fw * 1.5, 0.06, 0.22, "DarkMetalFrameDE", uv_scale=1.6)
    add_quad_world(scene, pt(uc - door_w * 0.5, y_top + 0.24, 0.14), pt(uc + door_w * 0.5, y_top + 0.24, 0.14),
                   pt(uc + door_w * 0.5, y_top + 0.36, 0.14), pt(uc - door_w * 0.5, y_top + 0.36, 0.14),
                   "DRKRedDE", uv_scale=1.6, expected_n=face_n)
    # yellow rubber dock bumpers at both door jambs
    for sb in (-1.0, 1.0):
        bu = uc + sb * (door_w * 0.5 + 0.34)
        _emit_face_box(scene, fr, bu - 0.13, bu + 0.13, y_bot - 0.27, y_bot + 0.17, 0.22, 0.50, "YellowSafetyDE", uv_scale=1.5)
    # guard bollards just outside apron corners if clear of asphalt
    for sb in (-1.0, 1.0):
        gu = uc + sb * (apron_hw + 0.17)
        bx, _, bz = pt(gu, y_bot, 1.52)
        if clear_of_asphalt(scene, bx, bz, pad=0.40):
            gy = surface_max_ground(scene, bx, bz)
            add_cyl_world(scene, bx, bz, gy - 0.35, gy + 1.02, 0.115, "YellowSafetyDE", segs=8, uv_scale=1.5, cap_top=True)
    # projecting corrugated steel weather rain hood: wider, deeper canopy + fascia + side bands + brackets + rods
    if with_hood:
        hw = door_w * 0.5 + 0.62
        hd = float(hood_depth)
        y_h0 = y_top + 0.40
        y_h1 = y_h0 + 0.20
        _emit_face_box(scene, fr, uc - hw, uc + hw, y_h0, y_h1, 0.02, hd, "roof_metal_de", uv_scale=1.8)
        # bright galvanized front fascia gutter beam
        _emit_face_box(scene, fr, uc - hw - 0.04, uc + hw + 0.04, y_h0 - 0.15, y_h1 + 0.01, hd - 0.06, hd + 0.05, "GalvSteelDE", uv_scale=1.4)
        # galvanized side trim bands + wall flashing strip
        _emit_face_box(scene, fr, uc - hw - 0.03, uc - hw + 0.05, y_h0 - 0.05, y_h0 + 0.03, 0.02, hd + 0.03, "GalvSteelDE", uv_scale=1.5)
        _emit_face_box(scene, fr, uc + hw - 0.05, uc + hw + 0.03, y_h0 - 0.05, y_h0 + 0.03, 0.02, hd + 0.03, "GalvSteelDE", uv_scale=1.5)
        _emit_face_box(scene, fr, uc - hw, uc + hw, y_h0 - 0.13, y_h0 + 0.04, 0.02, 0.16, "GalvSteelDE", uv_scale=1.5)
        # diagonal galvanized support brackets from wall to hood outer corners
        for sb in (-1.0, 1.0):
            bu = uc + sb * (hw - 0.30)
            add_beam_world(scene, pt(bu, y_top + 0.02, 0.05), pt(bu, y_h0 - 0.04, hd - 0.20), 0.065, 0.065, "GalvSteelDE", uv_scale=1.5)
            # slim diagonal tension rod from high wall down to hood front edge
            br = uc + sb * (hw - 0.16)
            add_beam_world(scene, pt(br, y_h1 + 0.42, 0.05), pt(br, y_h1 + 0.01, hd - 0.10), 0.035, 0.035, "GalvSteelDE", uv_scale=1.5)


def add_hero_commercial(scene, name, footprint_xz, height_m,
                        wall_mat="CommercialPanelWhiteDE", glass_mat="CommercialGlassBlueDE",
                        trim_mat="IndustrialPanelAnthraciteDE", roof_mat="concrete_conc",
                        sign_mat=None, canopy_side=0, bands=2, wide_doors=False, with_collider=True,
                        with_service_dock=True, roof_seed=1):
    poly_raw = [(float(p[0]), float(p[1])) for p in footprint_xz]
    poly = safe_footprint_tiered(scene, poly_raw, min_area=20.0)
    if poly is None:
        return None
    if poly_signed_area(poly) < 0:
        poly.reverse()
    n = len(poly)
    xs = [p[0] for p in poly]; zs = [p[1] for p in poly]
    cx, cz = sum(xs) / len(xs), sum(zs) / len(zs)
    ys = [surface_max_ground(scene, p[0], p[1]) for p in poly] + [surface_max_ground(scene, cx, cz)]
    gmin, gmax = min(ys), max(ys)
    base_y = gmin - 1.2
    top_y = gmax + height_m
    plinth_top = gmax + 0.60
    parapet_h = 0.82

    # Plinth skirt (buried foundation)
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        dx, dz = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dz)
        if L < 0.3:
            continue
        nx, nz = dz / L, -dx / L
        add_quad_world(scene, (a[0], base_y, a[1]), (b[0], base_y, b[1]),
                       (b[0], plinth_top, b[1]), (a[0], plinth_top, a[1]),
                       "plinth_dark_de", uv_scale=3.0, expected_n=(nx, 0, nz))

    band_h = max(2.4, (top_y - parapet_h - plinth_top) / float(max(1, bands)))
    for bi in range(bands):
        y0 = plinth_top + bi * band_h
        y1 = y0 + band_h
        sp_top = y0 + band_h * 0.30
        gl_bot = sp_top
        gl_top = y1 - 0.14
        for i in range(n):
            a, b = poly[i], poly[(i + 1) % n]
            dx, dz = b[0] - a[0], b[1] - a[1]
            L = math.hypot(dx, dz)
            if L < 0.3:
                continue
            nx, nz = dz / L, -dx / L
            add_quad_world(scene, (a[0], y0, a[1]), (b[0], y0, b[1]),
                           (b[0], sp_top, b[1]), (a[0], sp_top, a[1]),
                           wall_mat, uv_scale=3.0, expected_n=(nx, 0, nz))
            ia = (a[0] - nx * 0.10, a[1] - nz * 0.10)
            ib = (b[0] - nx * 0.10, b[1] - nz * 0.10)
            add_quad_world(scene, (ia[0], gl_bot, ia[1]), (ib[0], gl_bot, ib[1]),
                           (ib[0], gl_top, ib[1]), (ia[0], gl_top, ia[1]),
                           glass_mat, uv_scale=2.2, expected_n=(nx, 0, nz))
            add_quad_world(scene, (a[0], gl_top, a[1]), (b[0], gl_top, b[1]),
                           (b[0], y1, b[1]), (a[0], y1, a[1]),
                           trim_mat, uv_scale=2.4, expected_n=(nx, 0, nz))
            if L >= 3.0:
                n_mul = max(1, min(5, int(round(L / 5.5))))
                tx, tz = dx / L, dz / L
                for k in range(1, n_mul):
                    t = k / float(n_mul)
                    mpx = a[0] + dx * t + nx * 0.03
                    mpz = a[1] + dz * t + nz * 0.03
                    mw = 0.09
                    add_quad_world(scene,
                                   (mpx - tx * mw, gl_bot, mpz - tz * mw),
                                   (mpx + tx * mw, gl_bot, mpz + tz * mw),
                                   (mpx + tx * mw, gl_top, mpz + tz * mw),
                                   (mpx - tx * mw, gl_top, mpz - tz * mw),
                                   trim_mat, uv_scale=2.0, expected_n=(nx, 0, nz))

    if wide_doors and n >= 3:
        best_i, best_L = 0, -1.0
        for i in range(n):
            L = math.hypot(poly[(i + 1) % n][0] - poly[i][0], poly[(i + 1) % n][1] - poly[i][1])
            if L > best_L:
                best_L, best_i = L, i
        a, b = poly[best_i], poly[(best_i + 1) % n]
        dx, dz = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dz) or 1.0
        nx, nz = dz / L, -dx / L
        n_doors = max(1, min(3, int(L / 9.0)))
        for k in range(n_doors):
            t0 = (k + 0.25) / n_doors
            t1 = (k + 0.75) / n_doors
            q0x, q0z = a[0] + dx * t0 + nx * 0.16, a[1] + dz * t0 + nz * 0.16
            q1x, q1z = a[0] + dx * t1 + nx * 0.16, a[1] + dz * t1 + nz * 0.16
            add_quad_world(scene, (q0x, gmax + 0.72, q0z), (q1x, gmax + 0.72, q1z),
                           (q1x, gmax + min(3.25, band_h - 0.45), q1z),
                           (q0x, gmax + min(3.25, band_h - 0.45), q0z),
                           "IndustrialPanelGreyDE", uv_scale=2.5, expected_n=(nx, 0, nz))
            add_quad_world(scene, (q0x, gmax + min(3.06, band_h - 0.60), q0z),
                           (q1x, gmax + min(3.06, band_h - 0.60), q1z),
                           (q1x, gmax + min(3.20, band_h - 0.46), q1z),
                           (q0x, gmax + min(3.20, band_h - 0.46), q0z),
                           "DRKRedDE", uv_scale=2.0, expected_n=(nx, 0, nz))

    # Roof parapet + flat deck
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        dx, dz = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dz)
        if L < 0.3:
            continue
        nx, nz = dz / L, -dx / L
        add_quad_world(scene, (a[0], top_y - parapet_h, a[1]), (b[0], top_y - parapet_h, b[1]),
                       (b[0], top_y, b[1]), (a[0], top_y, a[1]),
                       wall_mat, uv_scale=3.0, expected_n=(nx, 0, nz))
    pts_l = [scene.to_local(p[0], top_y - 0.10, p[1]) for p in poly]
    uvs_l = [(p[0] * 0.12, p[1] * 0.12) for p in poly]
    scene.mesh.add_poly_world(pts_l, roof_mat, uvs=uvs_l, smooth=False)

    span_x = max(xs) - min(xs)
    span_z = max(zs) - min(zs)
    if span_x > 14 and span_z > 12:
        # Central skylight bank + HVAC clusters + south-facing rooftop solar PV array
        add_box_world(scene, cx - min(4.2, span_x * 0.16), cx + min(4.2, span_x * 0.16),
                      top_y - 0.08, top_y + 1.05, cz - min(2.0, span_z * 0.12), cz + min(2.0, span_z * 0.12),
                      "CommercialGlassBlueDE", 2.2, skip_bottom=True)
        for sgn in (-1, 1):
            hx = cx + sgn * min(7.5, span_x * 0.25)
            hz = cz - sgn * min(3.2, span_z * 0.16)
            if hx - 1.5 > min(xs) + 1.2 and hx + 1.5 < max(xs) - 1.2 and hz - 1.0 > min(zs) + 1.2 and hz + 1.0 < max(zs) - 1.2:
                add_box_world(scene, hx - 1.55, hx + 1.55, top_y, top_y + 1.35, hz - 1.05, hz + 1.05,
                              "GalvSteelDE", 2.0, skip_bottom=True)
        if span_x > 26 and span_z > 18:
            # Tilted solar PV bank strictly inside roof parapet (south-facing rows)
            x_m0, x_m1 = min(xs) + 3.2, max(xs) - 3.2
            z_base = min(zs) + 3.4
            row_w = min(span_x * 0.48, 14.5)
            xc_pv = cx
            if x_m1 - x_m0 >= 7.0:
                xc_pv = 0.5 * (x_m0 + x_m1)
                row_w = min(row_w, (x_m1 - x_m0) * 0.92)
                n_rows = 3 if span_z > 24 else 2
                for r_i in range(n_rows):
                    zr = z_base + r_i * 3.15
                    if zr + 2.1 > max(zs) - 2.2:
                        break
                    y_lo = top_y + 0.22
                    y_hi = top_y + 0.92
                    # High edge on North (-z), low edge on South (+z): South-facing tilted PV array
                    add_quad_world(scene, (xc_pv - row_w * 0.5, y_hi, zr), (xc_pv + row_w * 0.5, y_hi, zr),
                                   (xc_pv + row_w * 0.5, y_lo, zr + 1.85), (xc_pv - row_w * 0.5, y_lo, zr + 1.85),
                                   "KS041_SolarPVGridDE", uv_scale=2.0, expected_n=(0.0, 0.92, 0.38))
                    # Front lower silver edge rail at South edge of row + rear upper silver rail
                    add_box_world(scene, xc_pv - row_w * 0.5, xc_pv + row_w * 0.5, top_y + 0.14, top_y + 0.24,
                                  zr + 1.80, zr + 1.90, "GalvSteelDE", 2.0, skip_bottom=True)
                    add_box_world(scene, xc_pv - row_w * 0.5, xc_pv + row_w * 0.5, top_y + 0.84, top_y + 0.93,
                                  zr - 0.045, zr + 0.045, "GalvSteelDE", 2.0, skip_bottom=True)
                    # Rear support legs at North (high) edge
                    for lx_pv in (xc_pv - row_w * 0.44, xc_pv, xc_pv + row_w * 0.44):
                        add_box_world(scene, lx_pv - 0.05, lx_pv + 0.05, top_y, top_y + 0.90,
                                      zr + 0.04, zr + 0.14, "GalvSteelDE", 2.0, skip_bottom=True)
            if span_z > 30:
                add_box_world(scene, cx - 5.5, cx - 1.5, top_y - 0.05, top_y + 0.42, cz + min(4.0, span_z * 0.22),
                              cz + min(5.6, span_z * 0.30), "CommercialGlassBlueDE", 2.2, skip_bottom=True)

    # Service / loading dock on a rear/side face of hero commercial hall
    if with_service_dock and n >= 3:
        # Pick longest edge that is not the entrance canopy face and has clear outward yard for dock projection
        cands = []
        for ii in range(n):
            if ii == canopy_side:
                continue
            a, b = poly[ii], poly[(ii + 1) % n]
            dx, dz = b[0] - a[0], b[1] - a[1]
            L = math.hypot(dx, dz)
            if L < 12.0:
                continue
            nx, nz = dz / L, -dx / L
            mx, mz = 0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])
            if (mx - cx) * nx + (mz - cz) * nz < 0:
                nx, nz = -nx, -nz
            ok_out = all(clear_of_asphalt(scene, a[0] + dx * t + nx * d, a[1] + dz * t + nz * d, pad=0.45)
                         for t in (0.2, 0.5, 0.8) for d in (0.6, 1.4))
            cands.append((0 if ok_out else 1, -L, ii))
        cands.sort()
        if cands:
            ii = cands[0][2]
            add_service_dock_edge(scene, poly, gmax, band_h, ii, n_doors=max(1, min(2, int(math.hypot(poly[(ii+1)%n][0]-poly[ii][0], poly[(ii+1)%n][1]-poly[ii][1]) / 14.0))), with_dock=True, seed=roof_seed)

    # Entrance canopy + fascia sign (guarded off asphalt)
    if 0 <= canopy_side < n:
        a, b = poly[canopy_side], poly[(canopy_side + 1) % n]
        dx, dz = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dz)
        if L > 4.0:
            nx, nz = dz / L, -dx / L
            mx, mz = 0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])
            cw = min(L * 0.52, 14.0)
            tx, tz = dx / L, dz / L
            cy = gmax + 3.70
            p1 = (mx - tx * cw * 0.5 + nx * 0.1, cy, mz - tz * cw * 0.5 + nz * 0.1)
            p2 = (mx + tx * cw * 0.5 + nx * 0.1, cy, mz + tz * cw * 0.5 + nz * 0.1)
            p3 = (mx + tx * cw * 0.5 + nx * 2.5, cy - 0.10, mz + tz * cw * 0.5 + nz * 2.5)
            p4 = (mx - tx * cw * 0.5 + nx * 2.5, cy - 0.10, mz - tz * cw * 0.5 + nz * 2.5)
            if all(clear_of_asphalt(scene, p[0], p[2], pad=0.5) for p in (p3, p4)):
                add_quad_world(scene, p4, p3, p2, p1, "CommercialCanopyDE", uv_scale=2.5, expected_n=(0, 1, 0))
                add_quad_world(scene, (p1[0], cy - 0.22, p1[2]), (p2[0], cy - 0.22, p2[2]),
                               (p3[0], cy - 0.32, p3[2]), (p4[0], cy - 0.32, p4[2]),
                               "CommercialCanopyDE", uv_scale=2.5, expected_n=(0, -1, 0))
                add_quad_world(scene, p4, p3, (p3[0], cy, p3[2]), (p4[0], cy, p4[2]),
                               "CommercialCanopyDE", uv_scale=2.5, expected_n=(nx, 0, nz))
                if sign_mat:
                    add_fascia_sign(scene, mx + nx * 2.56, cy - 0.02, mz + nz * 2.56, nx, nz, min(cw * 0.86, 10.5), 0.96, sign_mat)
    elif sign_mat:
        fi = max(0, canopy_side) % n
        a, b = poly[fi], poly[(fi + 1) % n]
        dx, dz = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dz) or 1.0
        nx, nz = dz / L, -dx / L
        mx, mz = 0.5 * (a[0] + b[0]) + nx * 0.26, 0.5 * (a[1] + b[1]) + nz * 0.26
        add_fascia_sign(scene, mx, gmax + min(height_m - 1.8, 4.4), mz, nx, nz, min(L * 0.58, 10.5), 0.98, sign_mat)

    if with_collider:
        try:
            rect_c, metrics = kbk.oriented_rect_from_poly(poly)
            if not kbk.rect_hits_asphalt(scene, rect_c):
                scene.register_collision_box(
                    box_id=name, kind="building",
                    cx=metrics["cx"], cz=metrics["cz"],
                    length=max(2.0, metrics["length"] * 0.86),
                    width=max(2.0, metrics["width"] * 0.86),
                    yaw_deg=metrics["yaw_deg"],
                    base_y=gmin - 0.8, height=height_m + 1.0,
                )
        except Exception:
            pass
    return top_y


# ==============================================================================
# Lightweight detailed 4-sided LoD2/OSM building builder
# ==============================================================================

def emit_simple_window(scene, fr, uc, wy0, ww, wh):
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    y0, y1 = wy0, wy0 + wh
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def pt(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    la = scene.to_local(*pt(u0, y0, 0.035))
    lb = scene.to_local(*pt(u1, y0, 0.035))
    lc = scene.to_local(*pt(u1, y1, 0.035))
    ld = scene.to_local(*pt(u0, y1, 0.035))
    e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
    e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
    cnx = e1[1] * e2[2] - e1[2] * e2[1]
    cny = e1[2] * e2[0] - e1[0] * e2[2]
    if cnx * nx + cny * (-nz) >= 0.0:
        pts = (la, lb, lc, ld)
    else:
        pts = (lb, la, ld, lc)
    idxs = [scene.mesh.add_vert(*p) for p in pts]
    scene.mesh.add_face(idxs, "THA7WindowAtlasDE", uvs=[(0.05, 0.05), (0.45, 0.05), (0.45, 0.95), (0.05, 0.95)])


def emit_lite_window(scene, fr, uc, wy0, ww, wh, frame_mat, shutter_mat=None, sill=True):
    """Compact framed window (glass quad + 2 frame stiles + top/bottom bars = 20 verts vs 28)."""
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    y0, y1 = wy0, wy0 + wh
    _front_quad_ok(scene, fr, uc, wy0, ww, wh, "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.95), off=0.03)
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def quad(u_a, u_b, y_a, y_b, d, mat):
        la = scene.to_local(p0x + ux * u_a + nx * d, y_a, p0z + uz * u_a + nz * d)
        lb = scene.to_local(p0x + ux * u_b + nx * d, y_a, p0z + uz * u_b + nz * d)
        lc = scene.to_local(p0x + ux * u_b + nx * d, y_b, p0z + uz * u_b + nz * d)
        ld = scene.to_local(p0x + ux * u_a + nx * d, y_b, p0z + uz * u_a + nz * d)
        e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
        e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
        cnx = e1[1] * e2[2] - e1[2] * e2[1]
        cny = e1[2] * e2[0] - e1[0] * e2[2]
        if cnx * nx + cny * (-nz) >= 0.0:
            pts = (la, lb, lc, ld)
        else:
            pts = (lb, la, ld, lc)
        idxs = [scene.mesh.add_vert(*p) for p in pts]
        scene.mesh.add_face(idxs, mat, uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)])

    fw = 0.09
    fd = 0.070
    quad(u0, u0 + fw, y0, y1, fd, frame_mat)
    quad(u1 - fw, u1, y0, y1, fd, frame_mat)
    quad(u0, u1, y1 - fw, y1, fd, frame_mat)
    quad(u0, u1, y0, y0 + fw, fd, frame_mat)
    if shutter_mat is not None:
        sw = min(0.48, ww * 0.34)
        quad(u0 - sw - 0.04, u0 - 0.02, y0 + 0.04, y1 - 0.04, 0.055, shutter_mat)
        quad(u1 + 0.02, u1 + sw + 0.04, y0 + 0.04, y1 - 0.04, 0.055, shutter_mat)
    if sill:
        quad(u0 - 0.07, u1 + 0.07, y0 - 0.10, y0 - 0.055, 0.14, frame_mat)


def emit_compact_balcony(scene, fr, uc, y_floor, width=2.35, depth=1.05, rail_h=1.02, flowers=True, mat_rail="DarkMetalFrameDE", mat_slab="concrete_conc"):
    """Compact German apartment balcony: slab, 3-bar metal railing, French door, optional flower box."""
    u0, u1 = uc - width * 0.5, uc + width * 0.5
    y0 = y_floor
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def pt(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    face_dir = (nx, 0, nz)
    up_dir = (0, 1, 0)
    # French balcony door (recessed look: dark frame + glass)
    dw = min(0.92, width * 0.42)
    dh = 2.05
    _front_quad_ok(scene, fr, uc, y0 + 0.04, dw, dh, "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.95), off=0.035)
    # Door frame (4 lintels/stiles)
    fw = 0.075
    for (ua, ub, ya, yb, d) in (
        (uc - dw * 0.5, uc - dw * 0.5 + fw, y0 + 0.04, y0 + 0.04 + dh, 0.072),
        (uc + dw * 0.5 - fw, uc + dw * 0.5, y0 + 0.04, y0 + 0.04 + dh, 0.072),
        (uc - dw * 0.5, uc + dw * 0.5, y0 + 0.04 + dh - fw, y0 + 0.04 + dh, 0.072),
        (uc - dw * 0.5, uc + dw * 0.5, y0 + 0.04, y0 + 0.04 + fw, 0.072),
    ):
        add_quad_world(scene, pt(ua, ya, d), pt(ub, ya, d), pt(ub, yb, d), pt(ua, yb, d), "WhiteFrameDE", uv_scale=1.2, expected_n=face_dir)
    # Slab (top + front + bottom)
    sy = y0 - 0.05
    add_quad_world(scene, pt(u0, sy, 0.02), pt(u1, sy, 0.02), pt(u1, sy, depth), pt(u0, sy, depth), mat_slab, uv_scale=2.0, expected_n=up_dir)
    add_quad_world(scene, pt(u0, sy - 0.14, depth), pt(u1, sy - 0.14, depth), pt(u1, sy, depth), pt(u0, sy, depth), mat_slab, uv_scale=2.0, expected_n=face_dir)
    add_quad_world(scene, pt(u0, sy - 0.14, 0.02), pt(u1, sy - 0.14, 0.02), pt(u1, sy - 0.14, depth), pt(u0, sy - 0.14, depth), mat_slab, uv_scale=2.0, expected_n=(0, -1, 0))
    # Railing: 3 horizontal bars on front + 1 each side + 4 vertical posts
    y_rb = sy + 0.06
    y_rt = sy + rail_h
    for ry in (y_rb + rail_h * 0.18, y_rb + rail_h * 0.58, y_rt - 0.035):
        add_quad_world(scene, pt(u0, ry, depth + 0.02), pt(u1, ry, depth + 0.02), pt(u1, ry + 0.055, depth + 0.02), pt(u0, ry + 0.055, depth + 0.02), mat_rail, uv_scale=1.5, expected_n=face_dir)
    for uu_s in (u0 + 0.02, u1 - 0.02):
        add_quad_world(scene, pt(uu_s, y_rb + 0.05, 0.04), pt(uu_s, y_rb + 0.05, depth), pt(uu_s, y_rt, depth), pt(uu_s, y_rt, 0.04), mat_rail, uv_scale=1.5, expected_n=(-uz if uu_s <= u0 + 0.03 else uz, 0, ux if uu_s <= u0 + 0.03 else -ux))
    add_quad_world(scene, pt(u0 + 0.02, y_rb + 0.05, depth), pt(u1 - 0.02, y_rb + 0.05, depth), pt(u1 - 0.02, y_rt, depth), pt(u0 + 0.02, y_rt, depth), mat_rail, uv_scale=1.5, expected_n=face_dir)
    for uu_p in (u0 + 0.04, uc, u1 - 0.04):
        add_quad_world(scene, pt(uu_p - 0.035, y_rb, depth), pt(uu_p + 0.035, y_rb, depth), pt(uu_p + 0.035, y_rt, depth), pt(uu_p - 0.035, y_rt, depth), mat_rail, uv_scale=1.5, expected_n=face_dir)
    # Second glazing pane beside door if room
    fw_side = (width - dw) * 0.5 - 0.32
    if fw_side > 0.25:
        for sgn_s in (-1.0, 1.0):
            uc_s = uc + sgn_s * (dw * 0.5 + 0.16 + fw_side * 0.5)
            _front_quad_ok(scene, fr, uc_s, y0 + 0.50, fw_side, 1.45, "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.95), off=0.035)
    if flowers:
        # Red flower box on outer railing
        fb_y = y_rb + rail_h * 0.52
        add_quad_world(scene, pt(uc - width * 0.28, fb_y, depth + 0.14), pt(uc + width * 0.28, fb_y, depth + 0.14),
                       pt(uc + width * 0.28, fb_y + 0.20, depth + 0.14), pt(uc - width * 0.28, fb_y + 0.20, depth + 0.14),
                       "FlowerBoxRedDE", uv_scale=1.2, expected_n=face_dir)
        add_quad_world(scene, pt(uc - width * 0.28, fb_y + 0.20, depth + 0.02), pt(uc + width * 0.28, fb_y + 0.20, depth + 0.02),
                       pt(uc + width * 0.28, fb_y + 0.34, depth + 0.02), pt(uc - width * 0.28, fb_y + 0.34, depth + 0.02),
                       "KS041_GeraniumDE", uv_scale=1.2, expected_n=face_dir)


def emit_bay_window(scene, fr, uc, wy0, width=1.55, height=1.75, depth=0.50,
                    frame_mat="WhiteFrameDE", roof_mat="GalvSteelDE"):
    """Cycle 6: compact projecting 3-sided German bay window / Erker on a street facade.
    Front + 2 angled/side glazing bays, white frame mullions, corbel base bracket and zinc cap."""
    u0, u1 = uc - width * 0.5, uc + width * 0.5
    y0, y1 = wy0, wy0 + height
    p0x, p0z = fr["p0"]
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    face_n = (nx, 0.0, nz)

    def pt(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    # front glass band (inset slightly within front face) + white frame quads
    _front_quad_ok(scene, fr, uc, y0 + 0.08, width - 0.20, height - 0.16,
                   "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.95), off=depth + 0.055)
    # mullion verticals + top/bottom rails on front
    for (ua, ub, ya, yb) in (
        (u0 + 0.04, u0 + 0.14, y0, y1), (u1 - 0.14, u1 - 0.04, y0, y1),
        (uc - 0.035, uc + 0.035, y0, y1),
        (u0 + 0.04, u1 - 0.04, y1 - 0.12, y1), (u0 + 0.04, u1 - 0.04, y0, y0 + 0.13),
    ):
        add_quad_world(scene, pt(ua, ya, depth + 0.07), pt(ub, ya, depth + 0.07),
                       pt(ub, yb, depth + 0.07), pt(ua, yb, depth + 0.07),
                       frame_mat, uv_scale=1.2, expected_n=face_n)
    # side glazing faces (both cheeks)
    for sb, su in ((-1.0, u0), (1.0, u1)):
        side_n = (-uz * sb, 0.0, ux * sb)
        add_quad_world(scene, pt(su, y0 + 0.08, 0.04), pt(su, y0 + 0.08, depth + 0.02),
                       pt(su, y1 - 0.08, depth + 0.02), pt(su, y1 - 0.08, 0.04),
                       "THA7WindowAtlasDE", uv_scale=1.5, expected_n=side_n)
        # side frame stiles top/bottom
        add_quad_world(scene, pt(su, y1 - 0.12, 0.04), pt(su, y1 - 0.12, depth + 0.04),
                       pt(su, y1, depth + 0.04), pt(su, y1, 0.04),
                       frame_mat, uv_scale=1.2, expected_n=side_n)
        add_quad_world(scene, pt(su, y0, 0.04), pt(su, y0, depth + 0.04),
                       pt(su, y0 + 0.13, depth + 0.04), pt(su, y0 + 0.13, 0.04),
                       frame_mat, uv_scale=1.2, expected_n=side_n)
    # zinc cap roof slab (top + front lip + underside)
    add_quad_world(scene, pt(u0 - 0.10, y1 + 0.02, 0.02), pt(u1 + 0.10, y1 + 0.02, 0.02),
                   pt(u1 + 0.10, y1 + 0.02, depth + 0.12), pt(u0 - 0.10, y1 + 0.02, depth + 0.12),
                   roof_mat, uv_scale=1.5, expected_n=(0, 1, 0))
    add_quad_world(scene, pt(u0 - 0.10, y1 - 0.04, depth + 0.12), pt(u1 + 0.10, y1 - 0.04, depth + 0.12),
                   pt(u1 + 0.10, y1 + 0.02, depth + 0.12), pt(u0 - 0.10, y1 + 0.02, depth + 0.12),
                   roof_mat, uv_scale=1.5, expected_n=face_n)
    add_quad_world(scene, pt(u0, y1, 0.02), pt(u1, y1, 0.02),
                   pt(u1, y1, depth + 0.02), pt(u0, y1, depth + 0.02),
                   "plaster_cream_de", uv_scale=2.0, expected_n=(0, -1, 0))
    # projecting sill / corbel base bracket (painted cream) with 2 angled cheeks
    _emit_face_box(scene, fr, u0 - 0.04, u1 + 0.04, y0 - 0.14, y0, 0.02, depth + 0.04, "plaster_cream_de", uv_scale=2.0)
    for sb, su in ((-1.0, u0 + 0.12), (1.0, u1 - 0.12)):
        add_quad_world(scene, pt(su - 0.08, y0 - 0.42, 0.04), pt(su + 0.08, y0 - 0.42, 0.04),
                       pt(su + 0.08, y0 - 0.14, min(0.36, depth * 0.72)), pt(su - 0.08, y0 - 0.14, min(0.36, depth * 0.72)),
                       "plaster_cream_de", uv_scale=1.8, expected_n=face_n)


def emit_fast_window(scene, fr, uc, wy0, ww, wh, frame_mat, style="simple"):
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    y0, y1 = wy0, wy0 + wh
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def pt(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    def quad(u_a, u_b, y_a, y_b, d, mat, uv=(0.0, 0.0, 1.0, 1.0)):
        la = scene.to_local(*pt(u_a, y_a, d))
        lb = scene.to_local(*pt(u_b, y_a, d))
        lc = scene.to_local(*pt(u_b, y_b, d))
        ld = scene.to_local(*pt(u_a, y_b, d))
        e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
        e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
        cnx = e1[1] * e2[2] - e1[2] * e2[1]
        cny = e1[2] * e2[0] - e1[0] * e2[2]
        if cnx * nx + cny * (-nz) >= 0.0:
            pts = (la, lb, lc, ld)
        else:
            pts = (lb, la, ld, lc)
        idxs = [scene.mesh.add_vert(*p) for p in pts]
        u0_, v0_, u1_, v1_ = uv
        scene.mesh.add_face(idxs, mat, uvs=[(u0_, v0_), (u1_, v0_), (u1_, v1_), (u0_, v1_)])

    quad(u0, u1, y0, y1, 0.03, "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.95))
    fw = 0.09
    fd = 0.075
    quad(u0, u0 + fw, y0, y1, fd, frame_mat)
    quad(u1 - fw, u1, y0, y1, fd, frame_mat)
    quad(u0, u1, y1 - fw, y1, fd, frame_mat)
    quad(u0, u1, y0, y0 + fw, fd, frame_mat)
    if style != "simple":
        um = uc
        quad(um - 0.035, um + 0.035, y0 + fw, y1 - fw, 0.065, frame_mat)
        if style == "raffstore":
            quad(u0 + fw, u1 - fw, y1 - wh * 0.24, y1 - fw, 0.045, "RedSteelDE")
        quad(u0 - 0.07, u1 + 0.07, y0 - 0.10, y0 - 0.055, 0.14, frame_mat)


def _emit_glass_quad(scene, fr, uc, wy0, ww, wh):
    emit_simple_window(scene, fr, uc, wy0, ww, wh)


def _front_quad_ok(scene, fr, uc, wy0, ww, wh, mat, uv=(0.05, 0.05, 0.45, 0.95), off=0.03):
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    y0, y1 = wy0, wy0 + wh
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def pt(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    la = scene.to_local(*pt(u0, y0, off))
    lb = scene.to_local(*pt(u1, y0, off))
    lc = scene.to_local(*pt(u1, y1, off))
    ld = scene.to_local(*pt(u0, y1, off))
    e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
    e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
    cnx = e1[1] * e2[2] - e1[2] * e2[1]
    cny = e1[2] * e2[0] - e1[0] * e2[2]
    if cnx * nx + cny * (-nz) >= 0.0:
        pts = (la, lb, lc, ld)
    else:
        pts = (lb, la, ld, lc)
    idxs = [scene.mesh.add_vert(*p) for p in pts]
    u0_, v0_, u1_, v1_ = uv
    scene.mesh.add_face(idxs, mat, uvs=[(u0_, v0_), (u1_, v0_), (u1_, v1_), (u0_, v1_)])


def emit_framed_window(scene, fr, uc, wy0, ww, wh, frame_mat, style="casement"):
    """Lightweight framed window: 1 glass quad + 4 thin frame quads (10 tris)."""
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    y0, y1 = wy0, wy0 + wh
    _front_quad_ok(scene, fr, uc, wy0, ww, wh, "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.95), off=0.03)
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def quad(u_a, u_b, y_a, y_b, d, mat):
        la = scene.to_local(p0x + ux * u_a + nx * d, y_a, p0z + uz * u_a + nz * d)
        lb = scene.to_local(p0x + ux * u_b + nx * d, y_a, p0z + uz * u_b + nz * d)
        lc = scene.to_local(p0x + ux * u_b + nx * d, y_b, p0z + uz * u_b + nz * d)
        ld = scene.to_local(p0x + ux * u_a + nx * d, y_b, p0z + uz * u_a + nz * d)
        e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
        e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
        cnx = e1[1] * e2[2] - e1[2] * e2[1]
        cny = e1[2] * e2[0] - e1[0] * e2[2]
        if cnx * nx + cny * (-nz) >= 0.0:
            pts = (la, lb, lc, ld)
        else:
            pts = (lb, la, ld, lc)
        idxs = [scene.mesh.add_vert(*p) for p in pts]
        scene.mesh.add_face(idxs, mat, uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)])

    fw = 0.09
    fd = 0.075
    quad(u0, u0 + fw, y0, y1, fd, frame_mat)
    quad(u1 - fw, u1, y0, y1, fd, frame_mat)
    quad(u0, u1, y1 - fw, y1, fd, frame_mat)
    quad(u0, u1, y0, y0 + fw, fd, frame_mat)
    um = 0.5 * (u0 + u1)
    quad(um - 0.035, um + 0.035, y0 + fw, y1 - fw, 0.065, frame_mat)
    if style == "raffstore":
        quad(u0 + fw, u1 - fw, y1 - wh * 0.24, y1 - fw, 0.045, "RedSteelDE")
    quad(u0 - 0.07, u1 + 0.07, y0 - 0.10, y0 - 0.055, 0.14, frame_mat)


def emit_simple_door(scene, fr, uc, wy0, ww, wh, door_mat="DarkMetalFrameDE", canopy=True):
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    y0, y1 = wy0, wy0 + wh
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def pt(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    def quad(u_a, u_b, y_a, y_b, d, mat, uv=(0.0, 0.0, 1.0, 1.0)):
        la = scene.to_local(*pt(u_a, y_a, d))
        lb = scene.to_local(*pt(u_b, y_a, d))
        lc = scene.to_local(*pt(u_b, y_b, d))
        ld = scene.to_local(*pt(u_a, y_b, d))
        e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
        e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
        cnx = e1[1] * e2[2] - e1[2] * e2[1]
        cny = e1[2] * e2[0] - e1[0] * e2[2]
        if cnx * nx + cny * (-nz) >= 0.0:
            pts = (la, lb, lc, ld)
        else:
            pts = (lb, la, ld, lc)
        idxs = [scene.mesh.add_vert(*p) for p in pts]
        u0_, v0_, u1_, v1_ = uv
        scene.mesh.add_face(idxs, mat, uvs=[(u0_, v0_), (u1_, v0_), (u1_, v1_), (u0_, v1_)])

    quad(u0, u1, y0, y1, 0.045, door_mat)
    fw = 0.085
    quad(u0 - fw, u0, y0, y1 + fw, 0.06, "WhiteFrameDE")
    quad(u1, u1 + fw, y0, y1 + fw, 0.06, "WhiteFrameDE")
    quad(u0 - fw, u1 + fw, y1, y1 + fw, 0.06, "WhiteFrameDE")
    if canopy:
        quad(u0 - 0.35, u1 + 0.35, y1 + fw, y1 + fw + 0.08, 0.65, "GalvSteelDE")


def add_roof_clutter_box(scene, cx, cz, top_y, sx, sz, seed=1, flat=True):
    """Simple rooftop skylight/HVAC cluster, safely inside footprint."""
    rng = random.Random(seed * 97 + 13)
    sx = min(18.0, max(1.0, float(sx)))
    sz = min(18.0, max(1.0, float(sz)))
    if flat:
        if sx > 9 and sz > 7:
            hx = rng.uniform(-1, 1) * max(0.0, sx * 0.5 - 2.6)
            hz = rng.uniform(-1, 1) * max(0.0, sz * 0.5 - 2.2)
            add_box_world(scene, cx + hx - 1.5, cx + hx + 1.5, top_y - 0.04, top_y + 1.10,
                          cz + hz - 1.0, cz + hz + 1.0, "GalvSteelDE", 2.0, skip_bottom=True)
        if sx > 14 and sz > 10:
            add_box_world(scene, cx - min(3.2, sx * 0.18), cx + min(3.2, sx * 0.18),
                          top_y - 0.04, top_y + 0.40, cz + min(3.0, sz * 0.22),
                          cz + min(4.0, sz * 0.29), "CommercialGlassBlueDE", 2.2, skip_bottom=True)
    else:
        top_r = top_y + 0.35
        add_box_world(scene, cx - 0.32, cx + 0.32, top_r, top_r + 1.05,
                      cz - 0.32, cz + 0.32, "brick_red_de", 1.6, skip_bottom=True)


def build_fast_lod2_building(scene, bld, idx, block_id, block_palette=None):
    poly = bld.get("polygon_world") or bld.get("hull_world") or []
    fp = safe_footprint_tiered(scene, poly, min_area=13.0, max_pts=12)
    if fp is None:
        return None
    if len(fp) > 10:
        fp = fp[:10]
    n_edges = len(fp)
    cx, cz = poly_centroid(fp)
    h_total = max(3.8, float(bld.get("height_m") or 9.0))
    area = abs(poly_signed_area(fp))
    rng = random.Random(idx * 137 + 41)
    btype = (bld.get("building_type") or "").lower()
    name = (bld.get("name") or "").strip()
    rshape = (bld.get("roof_shape") or "").lower()
    rcol = (bld.get("roof_colour") or "").lower()
    shop_name = bld.get("shop_name") or ""
    wall_palette = block_palette or (WALL_MATS_NORTH if cz >= SPLIT_Z_NORTH else WALL_MATS_SOUTH)

    if area < 95.0 and h_total <= 7.5 and cz < SPLIT_Z_NORTH:
        wall_mat = wall_palette[(idx * 5 + 2) % len(wall_palette)]
        roof = "gable" if idx % 5 != 0 else "hip"
        roof_mat = "roof_clay_de" if idx % 3 != 0 else "roof_slate_de"
    elif cz >= SPLIT_Z_NORTH:
        wall_mat = ["IndustrialPanelGreyDE", "ConcreteLightDE", "CommercialPanelWhiteDE", "plaster_grey_de", "plaster_cream_de"][idx % 5]
        if btype in ("warehouse", "industrial") and ("gabled" in rshape) and area < 1800.0:
            roof = "gable"
            roof_mat = "roof_metal_de"
        else:
            roof = "flat"
            roof_mat = "concrete_conc" if idx % 3 != 0 else "roof_metal_de"
    elif btype in ("office", "industrial", "warehouse", "commercial", "retail") or "flat" in rshape or (h_total >= 14.0 and area > 150.0):
        wall_mat = ["plaster_grey_de", "ConcreteLightDE", "IndustrialPanelGreyDE", "plaster_cream_de"][idx % 4]
        roof = "flat"
        roof_mat = "roof_metal_de" if rng.random() < 0.4 else "concrete_conc"
    elif "hip" in rshape and h_total < 18.0:
        wall_mat = wall_palette[(idx * 7 + 3) % len(wall_palette)]
        roof = "hip"
        roof_mat = "roof_slate_de" if ("slate" in rcol or "grey" in rcol) else "roof_clay_de"
    else:
        wall_mat = wall_palette[(idx * 7 + 3) % len(wall_palette)]
        roof = "gable" if idx % 5 != 0 else "hip"
        roof_mat = "roof_clay_de" if idx % 4 != 0 else "roof_slate_de"

    if roof == "flat":
        roof_add = 0.55
        floor_h = 3.25 if h_total > 15 else 3.0
        floors = max(1, min(11, int(round((h_total - 0.65 - roof_add) / floor_h))))
        floor_h = max(2.7, (h_total - 0.65 - roof_add) / floors)
    else:
        roof_add = min(3.2, max(1.6, min(18.0, area / max(1.0, n_edges * 4.0)) * 0.30))
        floor_h = 3.0 if h_total > 8 else 2.85
        floors = max(1, min(8, int(round((h_total - 0.65 - roof_add) / floor_h))))
        floor_h = max(2.6, (h_total - 0.65 - roof_add) / floors)

    # Wall material variation for streetside residential houses
    if cz < SPLIT_Z_NORTH and 35.0 <= area <= 320.0 and h_total <= 13.5 and roof in ("gable", "hip"):
        rich_walls = ["PlasterOchreDE", "PlasterSageDE", "PlasterRoseDE", "PlasterSlateBlueDE",
                      "SandstoneBuffDE", "plaster_cream_de", "plaster_warm_de", "plaster_grey_de",
                      "brick_sand_de", "brick_red_de"]
        wall_mat = rich_walls[(idx * 5 + 3) % len(rich_walls)]
    # Cycle 5: budget rebalancing via material sharing/remap (block 4 relinquishes heavy brick_sand map,
    # block 6 relinquishes brick_sand + roof_slate maps to make room for hero houses & garden detail)
    if block_id == 4 and wall_mat == "brick_sand_de":
        wall_mat = ["plaster_warm_de", "brick_red_de", "plaster_grey_de", "plaster_cream_de",
                    "PlasterSlateBlueDE", "PlasterRoseDE", "PlasterSageDE"][idx % 7]
    if block_id == 6:
        if wall_mat == "brick_sand_de":
            wall_mat = ["KS041_SandstonePBR", "plaster_warm_de", "plaster_grey_de", "plaster_cream_de", "brick_red_de"][idx % 5]
        if roof_mat == "roof_slate_de":
            roof_mat = "roof_clay_de"

    try:
        bld_h = scene.add_building(
            footprint_xz=fp, floors=floors, floor_h=round(floor_h, 3),
            roof=roof, roof_mat=roof_mat, wall_mat=wall_mat,
            plinth_h=0.65, mask=False, collider=False, name=f"{block_id}_b{idx:03d}",
        )
    except Exception as exc:
        print(f"  [warn] add_building {bld['id']} skipped: {exc}")
        return None

    # Shrunken collision box inside footprint
    if area >= 35.0 and n_edges >= 3:
        try:
            _, metrics = kbk.oriented_rect_from_poly(fp)
            c_len, c_wid, c_yaw = metrics["length"] * 0.78, metrics["width"] * 0.78, metrics["yaw_deg"]
            rad_y = math.radians(c_yaw)
            ca, sa = math.cos(rad_y), math.sin(rad_y)
            ok_c = True
            for su in (-0.45, 0.0, 0.45):
                for sv in (-0.45, 0.0, 0.45):
                    wx_t = cx + su * c_len * ca - sv * c_wid * sa
                    wz_t = cz + su * c_len * sa + sv * c_wid * ca
                    if not clear_of_asphalt(scene, wx_t, wz_t, pad=0.5):
                        ok_c = False
                        break
                if not ok_c:
                    break
            if ok_c:
                scene.register_collision_box(
                    f"{block_id}_b{idx:03d}", "building", cx, cz,
                    c_len, c_wid, c_yaw,
                    max(0.0, bld_h.ground_y_min), floors * floor_h + roof_add + 0.65,
                )
        except Exception:
            pass

    edge_ids = list(range(n_edges))
    edge_lens = sorted([(ei, bld_h.faces[str(ei)]["L"]) for ei in edge_ids], key=lambda t: -t[1])
    if not edge_lens:
        return bld_h
    main_edge = edge_lens[0][0]
    second_edge = edge_lens[1][0] if len(edge_lens) > 1 else main_edge

    has_shop = bool(shop_name) and edge_lens[0][1] >= 8.0 and h_total >= 5.0
    if has_shop:
        sn = kbk._ascii_clean(shop_name, 20)
        try:
            bld_h.add_shopfront(
                str(main_edge), ground_h=min(3.5, floor_h * 1.05),
                sign_text=sn,
                awning_color=(152, 34, 34) if idx % 3 == 0 else None,
                frame_mat="DarkMetalFrameDE", margin_ratio=0.08,
            )
        except Exception:
            has_shop = False

    is_residential = (cz < SPLIT_Z_NORTH and area >= 35.0 and h_total <= 13.0 and roof in ("gable", "hip"))
    frame_mat = FRAME_MATS[idx % len(FRAME_MATS)]
    shutter_color = ["PlasterSlateBlueDE", "DarkMetalFrameDE", "TimberFenceDarkDE", None][idx % 4]
    for ei, L_e in edge_lens:
        fr = bld_h.faces[str(ei)]
        L = fr["L"]
        if L < 3.8:
            continue
        is_main = (ei == main_edge)
        u_off = 0.95
        usable = max(1.0, L - 2.0 * u_off)
        bay_w = 5.6 if is_main else 6.5
        nb = max(1, min(3 if is_main else 2, int(round(usable / bay_w))))
        start_fl = 1 if (has_shop and is_main) else 0
        if floors <= start_fl:
            continue
        ww = min(1.40 if is_main else 1.25, bay_w * 0.45)
        wh = min(1.46, floor_h - 1.08)
        if wh < 0.7:
            continue
        wy_base = 0.86
        wstyle = "raffstore" if (is_main and idx % 4 == 0) else "casement"
        for fl in range(start_fl, floors):
            fl_y0 = bld_h.plinth_top_y + fl * floor_h
            wy0 = fl_y0 + wy_base
            if wy0 + wh > bld_h.eave_y - 0.22:
                wy0 = max(fl_y0 + 0.35, bld_h.eave_y - 0.22 - wh)
            for b in range(nb):
                uc = u_off + usable * (b + 0.5) / nb
                if is_main:
                    emit_lite_window(scene, fr, uc, wy0, ww, wh, frame_mat,
                                     shutter_mat=(shutter_color if (is_residential and (b + idx) % 2 == 0) else None), sill=True)
                else:
                    emit_simple_window(scene, fr, uc, wy0, ww, wh)

    # Entry door on main/secondary face
    if (not has_shop) and edge_lens[0][1] >= 6.5 and idx % 2 == 0:
        fr_m = bld_h.faces[str(main_edge)]
        if is_residential:
            emit_simple_door(scene, fr_m, fr_m["L"] * 0.22, bld_h.plinth_top_y + 0.08, 1.05, 2.15,
                             door_mat="plinth_dark_de", canopy=True)
        elif idx % 4 == 0:
            emit_simple_door(scene, fr_m, fr_m["L"] * 0.30, bld_h.plinth_top_y + 0.10, 1.25, 2.25,
                             door_mat="DarkMetalFrameDE", canopy=True)
    elif has_shop and floors >= 2 and edge_lens[1][1] >= 7.0 and idx % 3 == 0:
        fr_e = bld_h.faces[str(second_edge)]
        emit_simple_door(scene, fr_e, fr_e["L"] * 0.5, bld_h.plinth_top_y + 0.10, 1.15, 2.25,
                         door_mat="DarkMetalFrameDE", canopy=False)

    # Roof detail (with rooftop solar PV arrays + HVAC on large north commercial flat roofs)
    if roof == "flat" and area > 160:
        top_r = bld_h.eave_y + 0.12
        xs_fp = [p[0] for p in fp]; zs_fp = [p[1] for p in fp]
        span_x = max(xs_fp) - min(xs_fp)
        span_z = max(zs_fp) - min(zs_fp)
        add_roof_clutter_box(scene, cx, cz, top_r, span_x, span_z,
                             seed=idx + block_id * 100, flat=True)
        # Cycle 6: expanded rooftop solar PV coverage (drop idx%2 gating on large flat roofs, 3rd row on deep roofs)
        if block_id <= 3 and span_x > 16 and span_z > 13 and (idx % 2 == 0 or block_id in (1, 2) or area > 600):
            row_w = min(span_x * 0.46, 12.5)
            n_pv_rows = 3 if span_z > 34 else 2
            for r_i in range(n_pv_rows):
                zr = min(zs_fp) + 3.2 + r_i * 3.1
                if zr + 2.0 > max(zs_fp) - 2.4:
                    break
                y_lo, y_hi = top_r + 0.10, top_r + 0.78
                add_quad_world(scene, (cx - row_w * 0.5, y_hi, zr), (cx + row_w * 0.5, y_hi, zr),
                               (cx + row_w * 0.5, y_lo, zr + 1.8), (cx - row_w * 0.5, y_lo, zr + 1.8),
                               "KS041_SolarPVGridDE", uv_scale=2.0, expected_n=(0.0, 0.92, 0.38))
                # silver front lower edge rail on each solar row
                add_box_world(scene, cx - row_w * 0.5, cx + row_w * 0.5, top_r + 0.05, top_r + 0.13,
                              zr + 1.74, zr + 1.84, "GalvSteelDE", 2.0, skip_bottom=True)
                # rear silver end rail
                add_box_world(scene, cx - row_w * 0.5, cx + row_w * 0.5, top_r + 0.68, top_r + 0.76,
                              zr - 0.02, zr + 0.06, "GalvSteelDE", 2.0, skip_bottom=True)
            add_box_world(scene, cx - row_w * 0.5, cx + row_w * 0.5, top_r + 0.04, top_r + 0.13,
                          min(zs_fp) + 4.86, min(zs_fp) + 4.96, "GalvSteelDE", 2.0, skip_bottom=True)
        if block_id <= 3 and area > 280 and idx % 2 == 1:
            # Sectional steel service door on main face
            fr_m = bld_h.faces[str(second_edge)]
            if fr_m["L"] > 6.8:
                uc_d = fr_m["L"] * 0.72
                dw_s, dh_s = 2.4, min(3.0, max(2.3, floor_h - 0.5))
                p0x, p0z = fr_m["p0"]
                ux_, uz_, nx_, nz_ = fr_m["ux"], fr_m["uz"], fr_m["nx"], fr_m["nz"]
                y0_s = bld_h.plinth_top_y + 0.02
                def _sp(u, y, d): return (p0x + ux_ * u + nx_ * d, y, p0z + uz_ * u + nz_ * d)
                add_quad_world(scene, _sp(uc_d - dw_s * 0.5, y0_s, 0.09), _sp(uc_d + dw_s * 0.5, y0_s, 0.09),
                               _sp(uc_d + dw_s * 0.5, y0_s + dh_s, 0.09), _sp(uc_d - dw_s * 0.5, y0_s + dh_s, 0.09),
                               "GarageDoorSteelDE", uv_scale=2.2, expected_n=(nx_, 0, nz_))
        # Cycle 5: concrete loading-dock aprons, yellow bumpers & steel weather rain hoods on medium B1-B3 halls
        _dock_ei = KS041_MEDIUM_DOCKS.get(str(bld.get("id") or ""))
        if _dock_ei is not None and roof == "flat" and _dock_ei < n_edges:
            _fr_d = bld_h.faces.get(str(_dock_ei))
            if _fr_d is not None and _fr_d["L"] >= 10.5:
                _is_main_d = (_dock_ei == main_edge)
                _Ld = _fr_d["L"]
                _uoff_d = 0.95
                _usable_d = max(1.0, _Ld - 2.0 * _uoff_d)
                _bay_w_d = 5.6 if _is_main_d else 6.5
                _nb_d = max(1, min(3 if _is_main_d else 2, int(round(_usable_d / _bay_w_d))))
                _wcs_d = [_uoff_d + _usable_d * (j + 0.5) / _nb_d for j in range(_nb_d)]
                _gaps_d = [0.5 * (_wcs_d[j] + _wcs_d[j + 1]) for j in range(_nb_d - 1)] if _nb_d >= 2 else [_Ld * 0.5]
                # avoid room-entry door positions placed earlier on main edge (0.22 L / 0.30 L or secondary 0.5 L)
                _entries_d = []
                if _is_main_d and _Ld >= 6.5:
                    _entries_d = [_Ld * 0.22, _Ld * 0.30, _Ld * 0.5]
                elif (not _is_main_d) and _dock_ei == second_edge and area > 280:
                    _entries_d = [_Ld * 0.5, _Ld * 0.72]
                _uc_d = max(_gaps_d, key=lambda g: min([abs(g - e) for e in _entries_d] or [99.0]))
                _gmax_d = max(surface_max_ground(scene, p[0], p[1]) for p in fp)
                if _uc_d > 4.0:
                    add_medium_hall_dock_edge(scene, _fr_d, _gmax_d, _uc_d, with_hood=True,
                                              apron_extra=(0.92 if block_id == 3 else 1.05),
                                              hood_depth=(1.78 if block_id == 3 else 1.92))
                    print(f"  [dock] medium hall {bld.get('id')} blk={block_id} edge={_dock_ei} uc={_uc_d:.1f}")
    elif roof in ("gable", "hip") and cz < SPLIT_Z_NORTH and (area > 55 or idx % 4 == 0):
        roof_top = bld_h.eave_y + roof_add * 0.40
        # chimney
        add_box_world(scene, cx - 0.28, cx + 0.28, roof_top, bld_h.eave_y + roof_add + 0.55,
                      cz - 0.28, cz + 0.28, "brick_red_de", 2.0)
    elif roof in ("gable", "hip") and cz >= SPLIT_Z_NORTH:
        # Industrial ridge ventilator / skylight strip (no brick chimney on commercial warehouses)
        roof_top = bld_h.eave_y + roof_add * 0.65
        add_box_world(scene, cx - 0.30, cx + 0.30, roof_top, bld_h.eave_y + roof_add + 0.30,
                      cz - 0.30, cz + 0.30, "GalvSteelDE", 2.0, skip_bottom=True)
    else:
        roof_top = bld_h.eave_y + roof_add * 0.40
        add_box_world(scene, cx - 0.28, cx + 0.28, roof_top, bld_h.eave_y + roof_add + 0.55,
                      cz - 0.28, cz + 0.28, "brick_red_de", 2.0)

    try:
        bld_h.flush_faces()
    except Exception:
        pass
    return bld_h


def build_tiny_hut(scene, bld, idx, block_id):
    """Very lightweight shell for small garden sheds/carports (area 2..14 m2)."""
    poly = bld.get("polygon_world") or bld.get("hull_world") or []
    fp = safe_footprint(scene, poly, min_area=2.0, pad=0.75, max_pts=8)
    if fp is None:
        return None
    if len(fp) > 6:
        fp = fp[:6]
    h_total = max(2.6, float(bld.get("height_m") or 3.2))
    wall_mat = ["plaster_warm_de", "plaster_grey_de", "brick_sand_de", "plaster_cream_de"][idx % 4]
    roof = "gable" if idx % 2 == 0 else "flat"
    roof_mat = "roof_clay_de" if roof == "gable" else "roof_slate_de"
    if block_id == 4 and wall_mat == "brick_sand_de":
        wall_mat = ["plaster_warm_de", "brick_red_de", "plaster_grey_de", "plaster_cream_de"][idx % 4]
    if block_id == 3 and wall_mat == "brick_sand_de":
        # Cycle 5: trim heavy brick_sand PBR set from B3 tiny huts so B3 stays on the crisper 384/q74 tier
        wall_mat = ["plaster_warm_de", "plaster_grey_de", "plaster_cream_de"][idx % 3]
    if block_id == 6:
        if wall_mat == "brick_sand_de":
            wall_mat = ["plaster_warm_de", "plaster_grey_de", "plaster_cream_de", "brick_red_de"][idx % 4]
        if roof_mat == "roof_slate_de":
            roof_mat = "roof_clay_de"
    floor_h = max(2.2, min(3.4, h_total - (1.2 if roof == "gable" else 0.4)))
    try:
        bh = scene.add_building(
            footprint_xz=fp, floors=1, floor_h=round(floor_h, 2),
            roof=roof, roof_mat=roof_mat, wall_mat=wall_mat,
            plinth_h=0.35, mask=False, collider=False, name=f"{block_id}_h{idx:03d}",
        )
        bh.flush_faces()
        return bh
    except Exception as exc:
        print(f"  [warn] tiny hut {bld.get('id')} skipped: {exc}")
        return None


def emit_lean_portal(scene, fr, uc, y_base, frame_mat="WhiteFrameDE", portal_mat="granite_de",
                     door_mat="DarkMetalFrameDE", width=1.06, height=2.16):
    """Cycle 6 budget portal: stone door surround jambs + lintel, recessed dark/glass double door,
    granite threshold step and slim zinc canopy (~100 verts vs ~536 for full mapkit portal)."""
    p0x, p0z = fr["p0"]
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    face_n = (nx, 0.0, nz)

    def pt(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    jw = 0.17
    _emit_face_box(scene, fr, uc - width * 0.5 - jw, uc - width * 0.5, y_base, y_base + height + 0.22, 0.0, 0.18, portal_mat, uv_scale=1.6)
    _emit_face_box(scene, fr, uc + width * 0.5, uc + width * 0.5 + jw, y_base, y_base + height + 0.22, 0.0, 0.18, portal_mat, uv_scale=1.6)
    _emit_face_box(scene, fr, uc - width * 0.5 - jw - 0.04, uc + width * 0.5 + jw + 0.04, y_base + height, y_base + height + 0.24, 0.0, 0.22, portal_mat, uv_scale=1.6)
    # recessed door leaf (dark frame + glass pane)
    add_quad_world(scene, pt(uc - width * 0.5, y_base, 0.07), pt(uc + width * 0.5, y_base, 0.07),
                   pt(uc + width * 0.5, y_base + height, 0.07), pt(uc - width * 0.5, y_base + height, 0.07),
                   door_mat, uv_scale=1.6, expected_n=face_n)
    add_quad_world(scene, pt(uc - width * 0.5 + 0.12, y_base + 0.78, 0.085), pt(uc + width * 0.5 - 0.12, y_base + 0.78, 0.085),
                   pt(uc + width * 0.5 - 0.12, y_base + height - 0.16, 0.085), pt(uc - width * 0.5 + 0.12, y_base + height - 0.16, 0.085),
                   "THA7WindowAtlasDE", uv_scale=1.2, expected_n=face_n, uv_rect=(0.05, 0.05, 0.45, 0.95))
    # granite threshold step + slim galvanized canopy
    _emit_face_box(scene, fr, uc - width * 0.5 - 0.24, uc + width * 0.5 + 0.24, y_base - 0.12, y_base + 0.06, 0.0, 0.56, portal_mat, uv_scale=1.8)
    _emit_face_box(scene, fr, uc - width * 0.5 - 0.20, uc + width * 0.5 + 0.20, y_base + height + 0.27, y_base + height + 0.34, 0.02, 0.66, "GalvSteelDE", uv_scale=1.5)


def build_compact_residential(scene, bld, idx, block_id, cfg=None):
    """Rich 3-4 storey German apartment house: varied plaster/brick walls, framed windows with shutters,
    compact metal balconies with flower boxes, entry portal, chimney & roof. Fits many streetside houses.
    Cycle 6 cfg supports forced PBR wall/roof, street-aligned main edge, bay windows (Erker),
    dense shutters, red geranium balconies, granite entry portals and zinc eave gutters/downspouts."""
    cfg = cfg or {}
    poly = bld.get("polygon_world") or bld.get("hull_world") or []
    fp = safe_footprint(scene, poly, min_area=42.0, pad=0.75, max_pts=10)
    if fp is None:
        fp = safe_footprint_tiered(scene, poly, min_area=42.0, max_pts=10)
    if fp is None:
        return None
    if len(fp) > 8:
        fp = fp[:8]
    h_total = max(7.4, float(bld.get("height_m") or 10.5))
    rng = random.Random(idx * 173 + 29)
    roof = cfg.get("roof") or ("gable" if idx % 3 != 0 else "hip")
    roof_mat = cfg.get("roof_mat") or ("roof_clay_de" if idx % 4 != 0 else "roof_slate_de")
    walls_rich = ["PlasterOchreDE", "PlasterSageDE", "PlasterRoseDE", "PlasterSlateBlueDE",
                  "SandstoneBuffDE", "plaster_cream_de", "plaster_warm_de", "brick_sand_de",
                  "brick_red_de", "plaster_grey_de"]
    wall_mat = cfg.get("wall_mat") or walls_rich[(idx * 3 + 1) % len(walls_rich)]
    if block_id == 4 and wall_mat == "brick_sand_de":
        wall_mat = ["plaster_warm_de", "brick_red_de", "plaster_grey_de", "plaster_cream_de",
                    "PlasterSlateBlueDE", "PlasterRoseDE", "PlasterSageDE"][idx % 7]
    if block_id == 6:
        if wall_mat == "brick_sand_de":
            wall_mat = ["KS041_SandstonePBR", "plaster_warm_de", "plaster_grey_de", "plaster_cream_de", "brick_red_de"][idx % 5]
        if roof_mat == "roof_slate_de":
            roof_mat = "roof_clay_de"
    roof_allow = 2.35
    floors = max(2, min(4, int(round((h_total - 0.65 - roof_allow) / 2.95))))
    floor_h = max(2.65, (h_total - 0.65 - roof_allow) / floors)
    try:
        bh = scene.add_building(
            footprint_xz=fp, floors=floors, floor_h=round(floor_h, 3),
            roof=roof, roof_mat=roof_mat, wall_mat=wall_mat,
            plinth_h=0.65, mask=False, collider=False, name=f"{block_id}_cr{idx:03d}",
        )
    except Exception as exc:
        print(f"  [warn] compact residential {bld['id']} skipped: {exc}")
        return None

    cx, cz = poly_centroid(fp)
    try:
        _, metrics = kbk.oriented_rect_from_poly(fp)
        if clear_of_asphalt(scene, cx, cz, pad=0.5):
            scene.register_collision_box(
                f"{block_id}_cr{idx:03d}", "building", cx, cz,
                metrics["length"] * 0.80, metrics["width"] * 0.80, metrics["yaw_deg"],
                max(0.0, bh.ground_y_min), floors * floor_h + roof_allow + 0.65,
            )
    except Exception:
        pass

    edge_ids = list(range(len(fp)))
    edge_lens = sorted([(ei, bh.faces[str(ei)]["L"]) for ei in edge_ids], key=lambda t: -t[1])
    if not edge_lens:
        return bh
    main_edge = edge_lens[0][0]
    sdirs = cfg.get("street_dirs")
    if sdirs:
        cand_e = []
        for ei, L_e in edge_lens:
            fr_e = bh.faces[str(ei)]
            if L_e >= 4.0 and any(fr_e["nx"] * sdx + fr_e["nz"] * sdz >= 0.65 for sdx, sdz in sdirs):
                cand_e.append((ei, L_e))
        if cand_e:
            main_edge = cand_e[0][0]
    fr_main = bh.faces[str(main_edge)]
    L_main = fr_main["L"]
    frame_mats = ["WhiteFrameDE", "DarkMetalFrameDE", "WhiteFrameDE", "WhiteFrameDE"]
    frame_mat = cfg.get("frame_mat") or frame_mats[idx % len(frame_mats)]
    shutter_mat = cfg.get("shutter_mat") or ("PlasterSlateBlueDE" if idx % 3 == 0 else ("DarkMetalFrameDE" if idx % 3 == 1 else None))
    if shutter_mat is None:
        shutter_mat = "DarkMetalFrameDE" if idx % 2 == 0 else "TimberFenceDarkDE"
    shutter_mode = cfg.get("shutters", None)

    # Ground-floor entrance door (+ optional granite portal / canopy) on main SV face
    door_mat = ["DarkMetalFrameDE", "TimberFenceDarkDE", "DRKRedDE", "PlasterSageDE"][idx % 4]
    _uoff_m, _um = 0.88, max(1.0, L_main - 1.76)
    _nbm = max(1, min(4, int(round(_um / 3.35))))
    door_uc = (_uoff_m + _um * (1.0 / _nbm)) if (_nbm >= 2 and cfg.get("portal_mat")) else (L_main * cfg.get("portal_frac", 0.18 if idx % 2 == 0 else 0.82))
    try:
        if cfg.get("portal_mat") and cfg.get("portal_lean"):
            emit_lean_portal(scene, fr_main, door_uc, bh.plinth_top_y + 0.06, frame_mat=frame_mat,
                             portal_mat=cfg["portal_mat"], door_mat=door_mat)
        elif cfg.get("portal_mat"):
            _emit_face_entry_portal(scene, bh, str(main_edge), center_u=door_uc,
                                    width=1.02, height=2.16, frame_mat=frame_mat, door_mat=door_mat,
                                    with_canopy=True, portal_mat=cfg["portal_mat"])
        else:
            emit_simple_door(scene, fr_main, door_uc, bh.plinth_top_y + 0.08,
                             1.05, 2.15, door_mat=door_mat, canopy=True)
    except Exception:
        pass

    # Framed windows on all faces (main face gets shutters/raffstore + compact balconies + optional bay windows)
    for ei, L_e in edge_lens:
        fr = bh.faces[str(ei)]
        L = fr["L"]
        if L < 3.8:
            continue
        is_main = (ei == main_edge)
        u_off = 0.88
        usable = max(1.0, L - 2.0 * u_off)
        nb = max(1, min(4 if is_main else 2, int(round(usable / (3.35 if is_main else 5.2)))))
        ww = min(1.22 if is_main else 1.10, 3.0 * 0.42)
        wh = min(1.42, floor_h - 1.10)
        if wh < 0.7:
            continue
        balc_bays = []
        if is_main and nb >= 2 and floors >= 2:
            if cfg.get("balc_bays") is not None:
                balc_bays = [b for b in cfg["balc_bays"] if 0 <= b < nb]
            else:
                balc_bays = [(nb // 2) if idx % 2 == 0 else 0]
        bay_bays = []
        if is_main and cfg.get("bay_bays"):
            bay_bays = [b for b in cfg["bay_bays"] if 0 <= b < nb and b not in balc_bays]
        for fl in range(floors):
            fl_y0 = bh.plinth_top_y + fl * floor_h
            wy0 = fl_y0 + 0.88
            if wy0 + wh > bh.eave_y - 0.22:
                wy0 = max(fl_y0 + 0.35, bh.eave_y - 0.22 - wh)
            for b in range(nb):
                uc = u_off + usable * (b + 0.5) / nb
                bay_m = int(b // max(1, nb // max(1, 3)))
                if is_main and fl >= 1 and b in bay_bays:
                    continue  # glazing supplied by projecting bay window
                if is_main and (fl == 0 or bay_m not in balc_bays):
                    sh_on = True if shutter_mode == "all" else ((shutter_mode == "half" and (b + fl) % 2 == 0) or (shutter_mode is None and (b + fl) % 2 == 0))
                    emit_lite_window(scene, fr, uc, wy0, ww, wh, frame_mat,
                                     shutter_mat=shutter_mat if sh_on else None,
                                     sill=True)
                elif is_main and bay_m in balc_bays:
                    # Slim balcony side window only (door sits at balcony center)
                    emit_simple_window(scene, fr, uc, wy0, ww * 0.82, wh)
                else:
                    emit_lite_window(scene, fr, uc, wy0, ww * 0.92, wh, frame_mat,
                                     shutter_mat=(shutter_mat if (shutter_mode == "all" and (b + fl) % 2 == 0) else None), sill=True)
        if is_main and balc_bays:
            bay_pitch = usable / float(nb)
            _fl_flowers = cfg.get("flowers", (idx % 2 == 0))
            for bay_m in balc_bays:
                uc_b = u_off + (bay_m + 0.5) * bay_pitch
                for fl in range(1, floors):
                    fl_y0 = bh.plinth_top_y + fl * floor_h
                    emit_compact_balcony(scene, fr, uc_b, fl_y0 + 0.10, width=min(2.45, bay_pitch * 0.86),
                                         depth=1.05, flowers=_fl_flowers)
        if is_main and bay_bays and floors >= 2:
            bay_pitch = usable / float(nb)
            b_w = float(cfg.get("bay_width", min(1.58, max(1.28, bay_pitch * 0.56))))
            b_d = float(cfg.get("bay_depth", 0.50))
            b_h = min(1.78, floor_h - 1.02)
            for bay_m in bay_bays:
                uc_b = u_off + (bay_m + 0.5) * bay_pitch
                # guard projection clear of asphalt
                p0x, p0z = fr["p0"]
                ok_asp = all(clear_of_asphalt(scene, p0x + fr["ux"] * (uc_b + du) + fr["nx"] * d,
                                              p0z + fr["uz"] * (uc_b + du) + fr["nz"] * d, pad=0.22)
                             for du in (-b_w * 0.5, 0.0, b_w * 0.5) for d in (0.15, b_d + 0.15))
                if not ok_asp:
                    continue
                for fl in range(1, floors):
                    fl_y0 = bh.plinth_top_y + fl * floor_h
                    emit_bay_window(scene, fr, uc_b, fl_y0 + 0.62, width=b_w, height=b_h, depth=b_d,
                                    frame_mat=frame_mat, roof_mat="GalvSteelDE")

    # Roof chimney + skylight box
    roof_top = bh.eave_y + roof_allow * 0.45
    add_box_world(scene, cx - 0.30, cx + 0.30, roof_top, bh.eave_y + roof_allow + 0.55,
                  cz - 0.30, cz + 0.30, "brick_red_de", 2.0)
    if idx % 2 == 0 and abs(poly_signed_area(fp)) > 70:
        # Dormer / roof box
        add_box_world(scene, cx - 0.70, cx + 0.70, bh.eave_y + roof_allow * 0.30, bh.eave_y + roof_allow * 0.78,
                      cz - 1.60, cz - 0.95, "plaster_cream_de", 2.0)
    if cfg.get("eave_trim"):
        try:
            # "lean" = eave gutters + painted soffit boards + 2 corner downspouts (no end overhangs)
            _lem = (cfg.get("eave_trim") == "lean")
            add_house_eave_trim(scene, bh, overhang=0.28, gutter_mat="GalvSteelDE", lean=_lem)
        except Exception:
            pass
    try:
        bh.flush_faces()
    except Exception:
        pass
    return bh


def add_house_eave_trim(scene, bh, overhang=0.32, gutter_mat="GalvSteelDE", lean=False):
    """Cycle 5/6: zinc horizontal eave gutters along all eaves, vertical rainwater downspouts at
    corners and painted fascia soffit boards under the roof overhang. lean=True uses single-quad
    gutters + soffit boards (1/2 vertex cost) for compact street-front houses."""
    sc = scene
    eave_y = float(bh.eave_y)
    n = int(bh.n_edges)
    if lean:
        for i in range(n):
            fr = bh.faces[str(i)]
            L = float(fr["L"])
            if L < 2.0:
                continue
            _emit_face_quad(sc, fr, 0.0, L, eave_y - 0.23, eave_y - 0.13, overhang + 0.02, "plaster_cream_de")
            _emit_face_quad(sc, fr, 0.0, L, eave_y - 0.11, eave_y + 0.02, overhang + 0.145, gutter_mat)
        for (fi, ui) in ((0, 0.14), (2, float(bh.faces["2"]["L"]) - 0.14)):
            if fi >= n:
                continue
            fr = bh.faces[str(fi)]
            w_pt = _face_pt(fr, ui, 0.0, overhang + 0.08)
            gy = surface_max_ground(sc, w_pt[0], w_pt[2]) - 0.25
            add_box_world(sc, w_pt[0] - 0.05, w_pt[0] + 0.05, gy, eave_y - 0.06, w_pt[2] - 0.05, w_pt[2] + 0.05,
                          gutter_mat, 1.6, skip_bottom=True)
        return
    sc = scene
    eave_y = float(bh.eave_y)
    n = int(bh.n_edges)
    for i in range(n):
        fr = bh.faces[str(i)]
        L = float(fr["L"])
        if L < 2.0:
            continue
        # Painted soffit board flush under roof overhang
        _emit_face_box(sc, fr, -0.02, L + 0.02, eave_y - 0.24, eave_y - 0.13, 0.0, overhang + 0.02, "plaster_cream_de", uv_scale=2.0)
        # Zinc box gutter just below eave edge (overhang + 0.02..0.16)
        _emit_face_box(sc, fr, 0.0, L, eave_y - 0.11, eave_y + 0.015, overhang + 0.015, overhang + 0.155, gutter_mat, uv_scale=1.6)
    # Vertical zinc rainwater downspouts at alternating corners (2 per house, grounded into plinth)
    for (fi, ui) in ((0, 0.16), (2, float(bh.faces["2"]["L"]) - 0.16)):
        fr = bh.faces[str(fi)]
        w_pt = _face_pt(fr, ui, 0.0, overhang + 0.08)
        gy = surface_max_ground(sc, w_pt[0], w_pt[2]) - 0.25
        _emit_face_box(sc, fr, ui - 0.055, ui + 0.055, gy, eave_y - 0.06, overhang - 0.02, overhang + 0.12, gutter_mat, uv_scale=1.6)


def emit_lean_wrought_iron_balcony(scene, fr, uc, y_floor, width=2.35, depth=1.14, rail_h=1.04,
                                   slab_mat="plinth_dark_de", rail_mat="DarkMetalFrameDE", with_geranium=True):
    """Cycle 5 budget-lean projecting wrought-iron balcony in front of an existing recessed window:
    concrete slab, 2 bracket plates, double-sided thin wrought-iron rail quads (top/bottom rails,
    7 pickets, side rails), red flower-box trough with alpha-MASK geranium cards (~125 verts/floor)."""
    u0, u1 = uc - width * 0.5, uc + width * 0.5
    p0x, p0z = fr["p0"]
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    face_n = (nx, 0.0, nz)

    def pt(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    # slab box + 2 slim corbel brackets (quads)
    _emit_face_box(scene, fr, u0, u1, y_floor - 0.14, y_floor, 0.0, depth, slab_mat, uv_scale=2.0)
    for cu in (u0 + 0.24, u1 - 0.24):
        add_quad_world(scene, pt(cu - 0.10, y_floor - 0.40, 0.04), pt(cu + 0.10, y_floor - 0.40, 0.04),
                       pt(cu + 0.10, y_floor - 0.14, min(0.72, depth * 0.64)), pt(cu - 0.10, y_floor - 0.14, min(0.72, depth * 0.64)),
                       slab_mat, uv_scale=1.8, expected_n=face_n)
    # Wrought-iron railing: double-sided dark iron quads (thin rails + pickets)
    y_top = y_floor + rail_h
    y_bot = y_floor + 0.06
    # top & bottom horizontal rails along outer edge
    add_quad_world(scene, pt(u0, y_top - 0.05, depth - 0.025), pt(u1, y_top - 0.05, depth - 0.025),
                   pt(u1, y_top, depth - 0.025), pt(u0, y_top, depth - 0.025),
                   rail_mat, uv_scale=1.5, expected_n=face_n)
    add_quad_world(scene, pt(u0, y_bot, depth - 0.025), pt(u1, y_bot, depth - 0.025),
                   pt(u1, y_bot + 0.05, depth - 0.025), pt(u0, y_bot + 0.05, depth - 0.025),
                   rail_mat, uv_scale=1.5, expected_n=face_n)
    # vertical pickets along outer edge (7 slim bars)
    n_bars = 7
    for k in range(n_bars):
        ub = u0 + (u1 - u0) * (k + 0.5) / n_bars
        add_quad_world(scene, pt(ub - 0.018, y_bot, depth - 0.022), pt(ub + 0.018, y_bot, depth - 0.022),
                       pt(ub + 0.018, y_top, depth - 0.022), pt(ub - 0.018, y_top, depth - 0.022),
                       rail_mat, uv_scale=1.5, expected_n=face_n)
    # side railings (top rail + 2 mid pickets each side)
    for sb, su in ((-1.0, u0), (1.0, u1)):
        side_n = (-uz * sb, 0.0, ux * sb)
        add_quad_world(scene, pt(su, y_top - 0.05, 0.03), pt(su, y_top - 0.05, depth),
                       pt(su, y_top, depth), pt(su, y_top, 0.03),
                       rail_mat, uv_scale=1.5, expected_n=side_n)
        for dd_s in (0.38, 0.78):
            add_quad_world(scene, pt(su, y_bot, dd_s - 0.018), pt(su, y_bot, dd_s + 0.018),
                           pt(su, y_top, dd_s + 0.018), pt(su, y_top, dd_s - 0.018),
                           rail_mat, uv_scale=1.5, expected_n=side_n)
    if with_geranium:
        # Red flower-box trough: front + top + side quads (red) + alpha-MASK geranium cards
        fl_len = width * 0.72
        f0, f1 = uc - fl_len * 0.5, uc + fl_len * 0.5
        fd0, fd1 = depth + 0.02, depth + 0.24
        fy0, fy1 = y_top - 0.06, y_top + 0.14
        add_quad_world(scene, pt(f0, fy0, fd1), pt(f1, fy0, fd1), pt(f1, fy1, fd1), pt(f0, fy1, fd1),
                       "FlowerBoxRedDE", uv_scale=1.4, expected_n=face_n)
        add_quad_world(scene, pt(f0, fy1, fd0), pt(f1, fy1, fd0), pt(f1, fy1, fd1), pt(f0, fy1, fd1),
                       "FlowerBoxRedDE", uv_scale=1.4, expected_n=(0, 1, 0))
        add_quad_world(scene, pt(f0, fy0, fd0), pt(f0, fy0, fd1), pt(f0, fy1, fd1), pt(f0, fy1, fd0),
                       "FlowerBoxRedDE", uv_scale=1.4, expected_n=(-uz, 0.0, ux))
        add_quad_world(scene, pt(f1, fy0, fd1), pt(f1, fy0, fd0), pt(f1, fy1, fd0), pt(f1, fy1, fd1),
                       "FlowerBoxRedDE", uv_scale=1.4, expected_n=(uz, 0.0, -ux))
        for k in range(4):
            uf = f0 + 0.18 + (fl_len - 0.36) * k / 3.0
            w_loc = scene.to_local(*pt(uf, y_top + 0.25 + (0.03 if k % 2 == 0 else -0.02), depth + 0.15))
            scene.add_foliage_card(w_loc, (ux * 0.52, 0.0, uz * 0.52), (0.0, 0.34, 0.0), 0.30, 0.26, mat_name="KS041_GeraniumDE")


def add_geranium_box_to_stack(scene, fr, uc, y_floor, width, depth=1.28, rail_h=1.05):
    """Add red geranium flower trough + red-flower cards to an existing mapkit recessed balcony stack floor."""
    fl_len = width * 0.76
    f0, f1 = uc - fl_len * 0.5, uc + fl_len * 0.5
    p0x, p0z = fr["p0"]
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    _emit_face_box(scene, fr, f0, f1, y_floor + rail_h - 0.16, y_floor + rail_h + 0.06,
                   depth + 0.04, depth + 0.26, "FlowerBoxRedDE", uv_scale=1.4)
    for k in range(3):
        uf = f0 + 0.20 + (fl_len - 0.40) * k / 2.0
        w_loc = scene.to_local(p0x + ux * uf + nx * (depth + 0.16), y_floor + rail_h + 0.19,
                               p0z + uz * uf + nz * (depth + 0.16))
        scene.add_foliage_card(w_loc, (ux * 0.5, 0.0, uz * 0.5), (0.0, 0.34, 0.0), 0.32, 0.27, mat_name="KS041_GeraniumDE")


def build_recessed_residential(scene, bld, idx, block_id, street_dirs=None, bays=2, recess=0.17,
                               wall_mat=None, roof=None, roof_mat=None, balcony_bay=1,
                               n_recess_faces=1, with_balcony=True, with_portal=True,
                               lean_balcony=False, balcony_faces=None, balcony_width=2.35,
                               with_gutter=True, portal_mat="granite_de", primary_prefer=None,
                               stack_style=None, portal_center_u=None):
    """Hero SV-visible residential house with TRUE 3D recessed mapkit window reveals (15-18 cm),
    stone sills, mullions, projecting balconies with flower boxes & proud entry portal.
    Primary street-facing faces use full recessed cavities; secondary faces get crisp lite windows.
    Cycle 5: PBR textured plaster walls, zinc eave gutters/downspouts/soffits, lean wrought-iron
    balconies with red geranium boxes on selected faces, granite stone entry portal."""
    poly = bld.get("polygon_world") or bld.get("hull_world") or []
    fp = safe_footprint(scene, poly, min_area=42.0, pad=0.75, max_pts=10)
    if fp is None:
        fp = safe_footprint_tiered(scene, poly, min_area=42.0, max_pts=10)
    if fp is None:
        return None
    if len(fp) > 8:
        fp = fp[:8]
    if poly_signed_area(fp) < 0:
        fp = list(reversed(fp))
    cx, cz = poly_centroid(fp)
    h_total = max(7.6, float(bld.get("height_m") or 10.7))
    roofs = ["gable", "hip", "gable"]
    roof = roof or roofs[idx % 3]
    roof_mat = roof_mat or ("roof_clay_de" if idx % 4 != 0 else "roof_slate_de")
    walls_rich = ["KS041_PlasterOchrePBR", "KS041_PlasterSagePBR", "KS041_PlasterRosePBR", "KS041_SandstonePBR",
                  "plaster_cream_de", "plaster_warm_de", "KS041_PlasterSlatePBR", "brick_sand_de", "brick_red_de"]
    wall_mat = wall_mat or walls_rich[idx % len(walls_rich)]
    roof_allow = 2.35
    floors = max(2, min(3, int(round((h_total - 0.65 - roof_allow) / 2.95))))
    floor_h = max(2.75, (h_total - 0.65 - roof_allow) / floors)
    try:
        bh = scene.add_building(
            footprint_xz=fp, floors=floors, floor_h=round(floor_h, 3),
            roof=roof, roof_mat=roof_mat, wall_mat=wall_mat,
            plinth_h=0.65, mask=False, collider=False, name=f"{block_id}_rr{idx:03d}",
        )
    except Exception as exc:
        print(f"  [warn] recessed residential {bld['id']} skipped: {exc}")
        return None
    try:
        _, metrics = kbk.oriented_rect_from_poly(fp)
        if clear_of_asphalt(scene, cx, cz, pad=0.5):
            scene.register_collision_box(
                f"{block_id}_rr{idx:03d}", "building", cx, cz,
                metrics["length"] * 0.80, metrics["width"] * 0.80, metrics["yaw_deg"],
                max(0.0, bh.ground_y_min), floors * floor_h + roof_allow + 0.65,
            )
    except Exception:
        pass
    street_dirs = street_dirs or [(1.0, 0.0), (0.0, 1.0)]
    n_edges = len(fp)
    primary = []
    secondary = []
    for ei in range(n_edges):
        fr = bh.faces[str(ei)]
        nx, nz = fr["nx"], fr["nz"]
        is_primary = any(nx * sdx + nz * sdz >= 0.65 for sdx, sdz in street_dirs)
        if is_primary and fr["L"] >= 4.2:
            primary.append(ei)
        elif fr["L"] >= 3.8:
            secondary.append(ei)
    if not primary:
        longest = max(range(n_edges), key=lambda e: bh.faces[str(e)]["L"])
        primary.append(longest)
        if longest in secondary:
            secondary.remove(longest)
    # Cycle 5: optional preference order so the true street-facing showcase edge is recessed/baclonied first
    if primary_prefer:
        pref = list(primary_prefer)
        primary.sort(key=lambda e: (0 if e in pref else 1, pref.index(e) if e in pref else primary.index(e)))
    frame_mat = "WhiteFrameDE" if idx % 3 != 0 else "DarkMetalFrameDE"
    # 1) True 3D recessed window reveals on primary street face(s)
    for k, ei in enumerate(primary[:max(1, int(n_recess_faces))]):
        fr = bh.faces[str(ei)]
        nb = max(2, min(bays, int(round(fr["L"] / 3.6))))
        bh.add_window_grid(str(ei), floors=floors, bays=nb, style="casement_de",
                           recess=float(recess), frame_mat=frame_mat)
        if k == 0 and with_balcony and floors >= 2 and not lean_balcony:
            # Deeper 3D projecting balcony stack with flower boxes on main SV face
            b_idx = min(nb - 1, max(0, balcony_bay))
            b_style = stack_style or ("metal_railing" if idx % 2 == 0 else "chamfered_concrete")
            bh.add_balcony_stack(str(ei), bay_indices=[b_idx], floors=list(range(1, floors)),
                                 depth=1.28, style=b_style, parapet_h=1.05,
                                 flowers="normal" if idx % 2 == 0 else "lush", frame_mat=frame_mat)
        # Proud Haustuer entry portal (stone/granite surround, centered between window bays by default)
        if k == 0 and with_portal and fr["L"] >= 5.5:
            try:
                _pc = portal_center_u if portal_center_u is not None else fr["L"] * 0.5
                _emit_face_entry_portal(scene, bh, str(ei), center_u=_pc,
                                        width=1.05, height=2.16, frame_mat=frame_mat,
                                        door_mat=["DarkMetalFrameDE", "TimberFenceDarkDE", "DRKRedDE"][idx % 3],
                                        with_canopy=True, portal_mat=portal_mat)
            except Exception:
                pass
    bh.flush_faces()
    # 1b) Cycle 5: red geranium flower boxes on existing mapkit balcony stacks + zinc eave gutters/soffits/downspouts
    for k, ei in enumerate(primary[:max(1, int(n_recess_faces))]):
        fr = bh.faces[str(ei)]
        nb = max(2, min(bays, int(round(fr["L"] / 3.6))))
        if k == 0 and with_balcony and floors >= 2 and not lean_balcony:
            b_idx = min(nb - 1, max(0, balcony_bay))
            uc_b = fr["L"] * (b_idx + 0.5) / nb
            for fl in range(1, floors):
                fl_y0 = bh.plinth_top_y + fl * floor_h + 0.08
                add_geranium_box_to_stack(scene, fr, uc_b, fl_y0 - 0.06, width=min(2.4, fr["L"] / nb * 0.66))
    if with_gutter:
        add_house_eave_trim(scene, bh, overhang=0.32, gutter_mat="GalvSteelDE")
    # 1c) Cycle 5: projecting wrought-iron balconies with red geranium boxes in front of existing recessed windows
    if balcony_faces:
        recess_ei_set = set(primary[:max(1, int(n_recess_faces))])
        for (bei, bbay) in balcony_faces:
            if bei not in recess_ei_set:
                continue
            fr = bh.faces[str(bei)]
            nb = max(2, min(bays, int(round(fr["L"] / 3.6))))
            bi = min(nb - 1, max(0, bbay))
            uc_b = fr["L"] * (bi + 0.5) / nb
            bw = min(balcony_width, fr["L"] / nb * 0.84)
            # clear of asphalt guard across balcony slab projection
            p0x, p0z = fr["p0"]
            ok_asp = all(clear_of_asphalt(scene, p0x + fr["ux"] * (uc_b + du) + fr["nx"] * d,
                                          p0z + fr["uz"] * (uc_b + du) + fr["nz"] * d, pad=0.25)
                         for du in (-bw * 0.5, 0.0, bw * 0.5) for d in (0.4, 1.10))
            if ok_asp:
                for fl in range(1, floors):
                    y_fl = bh.plinth_top_y + fl * floor_h + 0.14
                    emit_lean_wrought_iron_balcony(scene, fr, uc_b, y_fl, width=bw, depth=1.14)
    # 2) Secondary faces: clean lite windows 3cm/7cm proud + shutters
    shutter_mat = "PlasterSlateBlueDE" if idx % 3 == 0 else ("DarkMetalFrameDE" if idx % 3 == 1 else None)
    for ei in secondary[:2]:
        fr = bh.faces[str(ei)]
        L = fr["L"]
        u_off = 0.9
        usable = max(1.0, L - 2.0 * u_off)
        nb = max(1, min(2, int(round(usable / 4.8))))
        ww = min(1.15, 3.0 * 0.42)
        wh = min(1.40, floor_h - 1.12)
        if wh < 0.7:
            continue
        for fl in range(floors):
            wy0 = bh.plinth_top_y + fl * floor_h + 0.88
            if wy0 + wh > bh.eave_y - 0.22:
                wy0 = max(bh.plinth_top_y + fl * floor_h + 0.35, bh.eave_y - 0.22 - wh)
            for b in range(nb):
                uc = u_off + usable * (b + 0.5) / nb
                emit_lite_window(scene, fr, uc, wy0, ww, wh, frame_mat,
                                 shutter_mat=(shutter_mat if (b + fl) % 2 == 0 else None), sill=True)
    # Roof chimney + dormer box
    roof_top = bh.eave_y + roof_allow * 0.42
    add_box_world(scene, cx - 0.30, cx + 0.30, roof_top, bh.eave_y + roof_allow + 0.55,
                  cz - 0.30, cz + 0.30, "brick_red_de", 2.0)
    return bh


def build_rich_residential(scene, bld, idx, block_id):
    """Rich residential building with mapkit 3D recessed windows, balcony stack & entry portal (legacy; uses compact builder)."""
    return build_compact_residential(scene, bld, idx, block_id)


# ==============================================================================
# Grounded street furniture, shelters, lamps, zebra, curbs, sidewalks, cars
# ==============================================================================

def add_tree_safe(scene, wx, wz, species="linden", scale=0.90, yaw_deg=35.0, box=None, polys=None, with_pit=True):
    if species not in ("linden", "oak", "birch", "conifer", "pine"):
        species = "linden"
    sp = safe_spot(scene, wx, wz, pad=1.6, max_r=8.0, box=box)
    if sp is None:
        return None
    wx, wz = sp
    # Enforce >= 7.0 m spacing against all trees already registered in this scene
    for existing in getattr(scene, "tree_instances", []):
        if math.hypot(wx - float(existing.get("x", 0.0)), wz - float(existing.get("z", 0.0))) < 7.0:
            return None
    if polys and point_near_polys(wx, wz, polys, margin=2.2):
        return None
    if with_pit:
        ok_pit = True
        pys = [surface_max_ground(scene, wx, wz)]
        for dx, dz in ((-0.85, 0), (0.85, 0), (0, -0.85), (0, 0.85)):
            if not clear_of_asphalt(scene, wx + dx, wz + dz, pad=0.55):
                ok_pit = False
                break
            pys.append(surface_max_ground(scene, wx + dx, wz + dz))
        if ok_pit and (max(pys) - min(pys)) <= 0.035:
            try:
                scene.add_tree_pit_baumscheibe(wx, wz, size=1.35, depth=0.04, frame_mat="BordsteinGranitDE")
            except Exception:
                pass
    try:
        scene.add_tree((wx, wz), species=species, scale=scale, yaw_deg=yaw_deg)
        return (wx, wz)
    except Exception as exc:
        print(f"  [warn] tree skipped: {exc}")
        return None


def add_custom_stvo_sign(scene, wx, wz, yaw_deg=0.0, code="Z205", height=2.25):
    sp = safe_spot(scene, wx, wz, pad=0.8)
    if sp is None:
        return False
    wx, wz = sp
    uv_rect = KS041_STVO_UV.get(code)
    if uv_rect is None:
        return False
    gy = surface_max_ground(scene, wx, wz)
    lx, ly, lz = scene.to_local(wx, gy, wz)
    scene.mesh.add_cylinder_world(lx, ly, lz - 0.65, lz + height, 0.032, "GalvSteelDE", segs=8, cap_top=True)

    pw, ph = (0.76, 0.68) if code in ("Z205", "Z101") else ((0.62, 0.62) if code == "Z350" else (0.66, 0.66))
    rad = math.radians(float(yaw_deg))
    fx, fy = math.cos(rad), math.sin(rad)
    rx, ry = fy, -fx
    plate_top = lz + height - 0.06
    plate_bot = plate_top - ph
    hw_f, hh_f = pw * 0.5, ph * 0.5
    yc = 0.5 * (plate_top + plate_bot)
    u0, v0, u1, v1 = uv_rect

    p_f = [
        (lx + fx * 0.030 - rx * hw_f, ly + fy * 0.030 - ry * hw_f, yc - hh_f),
        (lx + fx * 0.030 + rx * hw_f, ly + fy * 0.030 + ry * hw_f, yc - hh_f),
        (lx + fx * 0.030 + rx * hw_f, ly + fy * 0.030 + ry * hw_f, yc + hh_f),
        (lx + fx * 0.030 - rx * hw_f, ly + fy * 0.030 - ry * hw_f, yc + hh_f),
    ]
    f_idxs = [scene.mesh.add_vert(*p) for p in (p_f[0], p_f[3], p_f[2], p_f[1])]
    scene.mesh.add_face(f_idxs, "StvoSignsAtlasDE", uvs=[(u0, v0), (u0, v1), (u1, v1), (u1, v0)], smooth=False)
    p_b = [
        (lx + fx * 0.004 - rx * hw_f, ly + fy * 0.004 - ry * hw_f, yc - hh_f),
        (lx + fx * 0.004 + rx * hw_f, ly + fy * 0.004 + ry * hw_f, yc - hh_f),
        (lx + fx * 0.004 + rx * hw_f, ly + fy * 0.004 + ry * hw_f, yc + hh_f),
        (lx + fx * 0.004 - rx * hw_f, ly + fy * 0.004 - ry * hw_f, yc + hh_f),
    ]
    b_idxs = [scene.mesh.add_vert(*p) for p in p_b]
    scene.mesh.add_face(b_idxs, "SignBackDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
    return True


def add_custom_glass_shelter(scene, wx, wz, yaw_deg=0.0, bays=2, box=None):
    sp = safe_spot(scene, wx, wz, pad=2.5, max_r=14.0, box=box)
    if sp is None:
        return False
    wx, wz = sp
    rad = math.radians(float(yaw_deg))
    c, s = math.cos(rad), math.sin(rad)
    hl, hd = bays * 2.65 * 0.5 + 0.35, 1.55
    for su in (-hl, -hl * 0.5, 0.0, hl * 0.5, hl):
        for sv in (-hd, 0.0, hd):
            px = wx + su * c - sv * s
            pz = wz - (su * s + sv * c)
            if not clear_of_asphalt(scene, px, pz, pad=0.30):
                return False
    try:
        f0 = len(scene.mesh.faces)
        scene.add_bus_shelter((wx, wz), yaw=yaw_deg, bays=bays, style="de_glass_dark")
        # Cycle 5 budget fix: replace heavy block_warm_de bench plank texture (74 KiB in B2!) with existing FurnDE_Timber
        for fi in range(f0, len(scene.mesh.faces)):
            if scene.mesh.face_mats[fi] == "block_warm_de":
                scene.mesh.face_mats[fi] = "FurnDE_Timber"
        return True
    except Exception as exc:
        print(f"  [warn] shelter skipped: {exc}")
        return False


def add_custom_streetlamp(scene, wx, wz, height=7.6, box=None):
    sp = safe_spot(scene, wx, wz, pad=0.9, max_r=10.0, box=box)
    if sp is None:
        return False
    wx, wz = sp
    try:
        if not scene.register_lamp(wx, wz, min_dedup_m=12.0):
            return False
    except Exception:
        return False
    gy = surface_max_ground(scene, wx, wz)
    lx, ly, lz = scene.to_local(wx, gy, wz)
    z_bot = lz - 0.65
    z_top = lz + height
    scene.mesh.add_cylinder_world(lx, ly, z_bot, z_bot + 0.55, 0.125, "plinth_dark_de", segs=8, cap_top=True)
    scene.mesh.add_cylinder_world(lx, ly, z_bot + 0.45, z_top, 0.068, "GalvSteelDE", segs=8, cap_top=False)
    scene.mesh.add_box_world((lx - 0.34, ly - 0.15, z_top - 0.04), (lx + 0.34, ly + 0.15, z_top + 0.12), "plinth_dark_de")
    return True


def add_furn_safe(scene, fn_name, wx, wz, pad=1.2, yaw_deg=0.0, max_relief=0.05, **kw):
    sp = safe_spot(scene, wx, wz, pad=pad, max_r=10.0)
    if sp is None:
        return False
    wx, wz = sp
    rad = 0.75
    if fn_name == "add_german_park_bench":
        rad = 0.95
    elif fn_name == "add_hex_concrete_planter":
        rad = 0.68
    pys = [surface_max_ground(scene, wx, wz)]
    for dx, dz in ((-rad, 0.0), (rad, 0.0), (0.0, -rad), (0.0, rad),
                   (-rad * 0.7, -rad * 0.7), (rad * 0.7, rad * 0.7),
                   (-rad * 0.7, rad * 0.7), (rad * 0.7, -rad * 0.7)):
        pys.append(surface_max_ground(scene, wx + dx, wz + dz))
    if max(pys) - min(pys) > max_relief:
        return False
    base_y = surface_max_ground(scene, wx, wz) - 0.02
    fn = getattr(furniture_de, fn_name)
    try:
        fn(scene, pos_xz=(wx, wz), yaw=yaw_deg, base_y=base_y, add_collider=False, **kw)
        return True
    except Exception as exc:
        print(f"  [warn] {fn_name} skipped: {exc}")
        return False


def add_ped_bridge_sign(scene, wx, wy, wz, yaw_deg=0.0, size=0.78):
    """Blue German pedestrian/cycle crossing sign plate mounted on a pole or bridge post."""
    sign_mat = rmat("SignPedBridgeDE")
    rad = math.radians(float(yaw_deg))
    fx, fz = math.cos(rad), math.sin(rad)
    rx, rz = fz, -fx
    hw = 0.5 * size
    pts = [
        (wx + fx * 0.022 - rx * hw, wy - hw, wz + fz * 0.022 - rz * hw),
        (wx + fx * 0.022 + rx * hw, wy - hw, wz + fz * 0.022 + rz * hw),
        (wx + fx * 0.022 + rx * hw, wy + hw, wz + fz * 0.022 + rz * hw),
        (wx + fx * 0.022 - rx * hw, wy + hw, wz + fz * 0.022 - rz * hw),
    ]
    add_quad_world(scene, pts[0], pts[1], pts[2], pts[3], sign_mat, expected_n=(fx, 0, fz), uv_rect=(0.0, 0.0, 1.0, 1.0))
    bp = [
        (wx - fx * 0.012 - rx * hw, wy - hw, wz - fz * 0.012 - rz * hw),
        (wx - fx * 0.012 + rx * hw, wy - hw, wz - fz * 0.012 + rz * hw),
        (wx - fx * 0.012 + rx * hw, wy + hw, wz - fz * 0.012 + rz * hw),
        (wx - fx * 0.012 - rx * hw, wy + hw, wz - fz * 0.012 - rz * hw),
    ]
    add_quad_world(scene, bp[0], bp[1], bp[2], bp[3], "DarkMetalFrameDE", expected_n=(-fx, 0, -fz))


def add_ped_bridge_pole_sign(scene, wx, wz, yaw_deg=0.0, height=2.45, size=0.68):
    """Standalone galvanized pole with blue pedestrian/cycle sign (grounded off-asphalt)."""
    sp = safe_spot(scene, wx, wz, pad=0.8)
    if sp is None:
        return False
    wx, wz = sp
    gy = surface_max_ground(scene, wx, wz)
    add_cyl_world(scene, wx, wz, gy - 0.65, gy + height, 0.034, "GalvSteelDE", segs=8, uv_scale=2.0, cap_top=True)
    add_ped_bridge_sign(scene, wx, gy + height - 0.08 - size * 0.5, wz, yaw_deg=yaw_deg, size=size)
    return True


def add_lean_car(scene, wx, wz, yaw_deg=0.0, style="sedan", color=(190, 194, 198), base_y_override=None):
    """Compact sculpted German passenger car (~170 verts, 4 flush 8-seg tires + rims, glass cabin, paint)."""
    style = str(style).lower()
    if style == "van":
        L, W, H, r_w = 4.86, 1.92, 1.88, 0.34
        belt = 0.94
        stations = [
            (-2.42, 0.78, 0.30, 0.80), (-2.15, 0.90, 0.24, 0.96),
            (-0.75, 0.94, 0.23, 1.00), (0.65, 0.94, 0.23, 1.00),
            (1.30, 0.92, 0.24, 0.96), (2.02, 0.86, 0.26, 0.84), (2.41, 0.78, 0.30, 0.72),
        ]
        roof_z = 1.86
        glass_x0, glass_x1 = -2.02, 1.22
        wheel_x = (-1.50, 1.52)
    elif style == "wagon":
        L, W, H, r_w = 4.62, 1.82, 1.50, 0.32
        belt = 0.86
        stations = [
            (-2.30, 0.72, 0.28, 0.72), (-2.06, 0.85, 0.23, 0.87),
            (-0.68, 0.89, 0.22, 0.92), (0.55, 0.89, 0.22, 0.92),
            (1.32, 0.87, 0.23, 0.87), (2.00, 0.81, 0.25, 0.78), (2.28, 0.72, 0.29, 0.66),
        ]
        roof_z = 1.48
        glass_x0, glass_x1 = -1.92, 1.22
        wheel_x = (-1.40, 1.42)
    else:
        L, W, H, r_w = 4.44, 1.78, 1.44, 0.31
        belt = 0.84
        stations = [
            (-2.20, 0.70, 0.28, 0.70), (-2.00, 0.83, 0.23, 0.85),
            (-0.92, 0.87, 0.22, 0.90), (0.44, 0.87, 0.22, 0.90),
            (1.14, 0.85, 0.23, 0.85), (1.80, 0.80, 0.25, 0.75), (2.18, 0.70, 0.29, 0.64),
        ]
        roof_z = 1.42
        glass_x0, glass_x1 = -1.42, 1.07
        wheel_x = (-1.32, 1.34)

    paint_rgb = tuple(float(c) / 255.0 for c in color[:3])
    paint_mat = scene.mat_bank.register_car_paint(paint_rgb)
    a = math.radians(float(yaw_deg))
    ca, sa = math.cos(a), math.sin(a)
    if base_y_override is not None:
        yg = float(base_y_override) + 0.002
    else:
        ys = []
        for lx in (-1.7, 0.0, 1.7):
            for lz in (-0.80, 0.0, 0.80):
                ys.append(surface_max_ground(scene, wx + lx * ca - lz * sa, wz - (lx * sa + lz * ca)))
        yg = min(ys) + 0.008

    def WL(lx, y, lz):
        return scene.to_local(wx + lx * ca - lz * sa, y + yg, wz - (lx * sa + lz * ca))

    def quad(pts, mat, uv=(0.0, 0.0, 0.5, 0.4), exp_c=None, up=False):
        lp = [WL(*pt) for pt in pts]
        if up:
            e1 = (lp[1][0] - lp[0][0], lp[1][1] - lp[0][1], lp[1][2] - lp[0][2])
            e2 = (lp[3][0] - lp[0][0], lp[3][1] - lp[0][1], lp[3][2] - lp[0][2])
            if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
                lp = [lp[0], lp[3], lp[2], lp[1]]
        elif exp_c is not None:
            ec = WL(*exp_c)
            e1 = (lp[1][0] - lp[0][0], lp[1][1] - lp[0][1], lp[1][2] - lp[0][2])
            e2 = (lp[2][0] - lp[0][0], lp[2][1] - lp[0][1], lp[2][2] - lp[0][2])
            nx = e1[1] * e2[2] - e1[2] * e2[1]
            ny = e1[2] * e2[0] - e1[0] * e2[2]
            nz = e1[0] * e2[1] - e1[1] * e2[0]
            qx = sum(p[0] for p in lp) * 0.25 - ec[0]
            qy = sum(p[1] for p in lp) * 0.25 - ec[1]
            qz = sum(p[2] for p in lp) * 0.25 - ec[2]
            if nx * qx + ny * qy + nz * qz < 0.0:
                lp = [lp[3], lp[2], lp[1], lp[0]]
        idxs = [scene.mesh.add_vert(*p) for p in lp]
        scene.mesh.add_face(idxs, mat, uvs=[(uv[0], uv[1]), (uv[2], uv[1]), (uv[2], uv[3]), (uv[0], uv[3])])

    rings = []
    for (sx, hw_b, yb, hw_s) in stations:
        rings.append({
            "b_r": (sx, yb + 0.03, -hw_b), "b_l": (sx, yb + 0.03, hw_b),
            "s_r": (sx, belt, -hw_s), "s_l": (sx, belt, hw_s),
            "t_r": (sx, belt + 0.055, -hw_s * 0.96), "t_l": (sx, belt + 0.055, hw_s * 0.96),
        })
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        mid_x = 0.5 * (stations[i][0] + stations[i + 1][0])
        for key_a, key_b in (("b_r", "s_r"), ("s_r", "t_r"), ("b_l", "t_l"), ("t_l", "s_l"), ("t_l", "t_r")):
            quad((r0[key_a], r1[key_a], r1[key_b], r0[key_b]), paint_mat, exp_c=(mid_x, 0.50, 0.0))
    for r_end, sx_end in ((rings[0], stations[0][0] - 0.42), (rings[-1], stations[-1][0] + 0.42)):
        for ka, kb in (("b_r", "s_r"), ("s_r", "t_r"), ("t_r", "t_l"), ("t_l", "s_l"), ("s_l", "b_r")):
            quad((r_end[ka], r_end[kb], (sx_end, r_end[kb][1] * 0.86 + 0.24, 0.0),
                  (sx_end, r_end[ka][1] * 0.80 + 0.10, 0.0)), paint_mat, exp_c=(sx_end * 2.0, 0.55, 0.0))
    gl = []
    hw_b = W * 0.5 - 0.09
    for gx, hw_c, zt in ((glass_x0, 0.65, roof_z), (glass_x0 + 0.40, 0.74, roof_z),
                         (glass_x1 - 0.52, 0.74, roof_z), (glass_x1, 0.64, roof_z - 0.06)):
        gl.append(((gx, belt + 0.02, -hw_b), (gx, belt + 0.02, hw_b),
                   (gx, zt, -hw_c), (gx, zt, hw_c)))
    for i in range(len(gl) - 1):
        a0, a1 = gl[i], gl[i + 1]
        mx_ = 0.5 * (a0[0][0] + a1[0][0])
        quad((a0[0], a1[0], a1[2], a0[2]), "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.55), exp_c=(mx_, belt + 0.4, -1.2))
        quad((a0[1], a1[1], a1[3], a0[3]), "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.55), exp_c=(mx_, belt + 0.4, 1.2))
        quad((a0[2], a1[2], a1[3], a0[3]), paint_mat, up=True)
    quad((gl[0][2], gl[0][3], gl[1][3], gl[1][2]), "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.55), exp_c=(glass_x0 - 1.0, 1.1, 0.0))
    quad((gl[-1][2], gl[-1][3], gl[-2][3], gl[-2][2]), "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.55), exp_c=(glass_x1 + 1.0, 1.1, 0.0))
    for wx_l in wheel_x:
        for wz_l in (-W * 0.5 + 0.09, W * 0.5 - 0.09):
            segs = 8
            outer, inner = [], []
            sgn_w = 1.0 if wz_l > 0 else -1.0
            for k in range(segs):
                ang = math.tau * k / segs
                cx_w = wx_l + math.cos(ang) * r_w
                cy_w = math.sin(ang) * r_w + r_w
                outer.append((cx_w, cy_w, wz_l + 0.10 * sgn_w))
                inner.append((cx_w, cy_w, wz_l - 0.10 * sgn_w))
            for k in range(segs):
                kn = (k + 1) % segs
                quad((outer[k], outer[kn], inner[kn], inner[k]), "CarTireDE", exp_c=(wx_l, r_w, wz_l))
            for cap_pts in (outer, inner):
                lpts = [WL(*pp) for pp in cap_pts]
                idxs = [scene.mesh.add_vert(*pp) for pp in (lpts[0], lpts[2], lpts[4], lpts[6])]
                scene.mesh.add_face(idxs, "CarTireDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
            rl = []
            for k in range(4):
                ang = math.tau * k / 4 + math.pi * 0.25
                rl.append((wx_l + math.cos(ang) * r_w * 0.56, math.sin(ang) * r_w * 0.56 + r_w, wz_l + 0.105 * sgn_w))
            quad((rl[0], rl[1], rl[2], rl[3]), "CarRimDE", exp_c=(wx_l, r_w, wz_l))
    for x_br, mat_b in ((L * 0.5 - 0.02, "GalvSteelDE"), (-L * 0.5 + 0.02, "RedSteelDE")):
        for side in (-0.58, 0.58):
            quad(((x_br, 0.66, side - 0.20), (x_br, 0.66, side + 0.20),
                  (x_br, 0.82, side + 0.20), (x_br, 0.82, side - 0.20)),
                 mat_b, exp_c=(x_br * 2.0, 0.74, side))
    scene.prop_anchors.append({
        "kind": f"car_{style}", "pos_xz": (round(wx, 2), round(wz, 2)),
        "min_ground_y": round(yg, 3), "anchor_y": round(yg, 3), "bottom_y": round(yg, 3),
        "embed_m": 0.0, "overridden_base": True,
    })
    return {"y_ground": yg, "length": L, "width": W, "height": H}


def add_hedge_safe(scene, pts_xz, height=1.12, width=0.78, seed=42, pad_extra=2.5, style="privet_trimmed"):
    pad = max(width * 0.5 + pad_extra, 2.5)
    clean = []
    for x, z in pts_xz:
        sp = safe_spot(scene, x, z, pad=pad, max_r=10.0)
        if sp is None:
            return False
        clean.append(sp)
    for i in range(len(clean) - 1):
        a, b = clean[i], clean[i + 1]
        seg = math.hypot(b[0] - a[0], b[1] - a[1])
        ns = max(2, int(math.ceil(seg / 0.6)))
        for k in range(ns + 1):
            t = k / float(ns)
            mx, mz = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            if not clear_of_asphalt(scene, mx, mz, pad=pad - 0.4):
                return False
    if len(clean) >= 2:
        try:
            scene.add_hedge(clean, height=height, width=width, style=style, seed=seed)
            return True
        except Exception as exc:
            print(f"  [warn] hedge skipped: {exc}")
    return False


def add_hedge_leaf_only(scene, pts_xz, height=1.12, width=0.78, seed=42, pad_min=2.5, pad_extra=2.5, sample_pad=None):
    """Low-cost hedge made solely of alpha-MASK botanical leaf cards (no solid dark core, ~32 verts/segment).
    Cycle 6: optional pad_min/pad_extra/sample_pad allow compact front-garden hedges along narrow strips."""
    pad = max(width * 0.5 + pad_extra, pad_min)
    spad = (pad - 0.4) if sample_pad is None else float(sample_pad)
    clean = []
    for x, z in pts_xz:
        sp = safe_spot(scene, x, z, pad=pad, max_r=10.0)
        if sp is None:
            return False
        clean.append(sp)
    for i in range(len(clean) - 1):
        a, b = clean[i], clean[i + 1]
        seg = math.hypot(b[0] - a[0], b[1] - a[1])
        ns = max(2, int(math.ceil(seg / 0.6)))
        for k in range(ns + 1):
            t = k / float(ns)
            mx, mz = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            if not clear_of_asphalt(scene, mx, mz, pad=spad):
                return False
    if len(clean) < 2:
        return False
    rng = random.Random(int(seed))
    samples = []
    for i in range(len(clean) - 1):
        x0, z0 = clean[i]
        x1, z1 = clean[i + 1]
        seg = math.hypot(x1 - x0, z1 - z0)
        ns = max(1, int(math.ceil(seg / 1.35)))
        for k in range(ns + (1 if i == len(clean) - 2 else 0)):
            t = k / float(ns)
            samples.append((x0 + (x1 - x0) * t, z0 + (z1 - z0) * t))
    for idx, (wx, wz) in enumerate(samples):
        gy = surface_max_ground(scene, wx, wz)
        i0 = max(0, idx - 1); i1 = min(len(samples) - 1, idx + 1)
        dx = samples[i1][0] - samples[i0][0]; dz = samples[i1][1] - samples[i0][1]
        tl = math.hypot(dx, dz) or 1.0
        ux, uz = dx / tl, dz / tl
        nx, nz = -uz, ux
        h = height * (0.94 + rng.uniform(-0.06, 0.08))
        w = width * (0.96 + rng.uniform(-0.04, 0.06))
        # 2 crossed vertical cards along tangent u (double visible) + 1 flat crown card per station
        for tier_y, half_v in ((h * 0.48, h * 0.48), (h * 0.78, h * 0.28)):
            c = scene.to_local(wx, gy + tier_y, wz)
            half_u = w * 0.62
            for (ax_, ay_, az_) in ((ux, 0.0, uz), (nx, 0.0, nz)):
                p0 = (c[0] - ax_ * half_u, c[1] - half_v, c[2] - az_ * half_u)
                p1 = (c[0] + ax_ * half_u, c[1] - half_v, c[2] + az_ * half_u)
                p2 = (c[0] + ax_ * half_u, c[1] + half_v, c[2] + az_ * half_u)
                p3 = (c[0] - ax_ * half_u, c[1] + half_v, c[2] - az_ * half_u)
                idxs = [scene.mesh.add_vert(*p) for p in (p0, p1, p2, p3)]
                mat_c = "BotanicalLeafMaskDE" if (idx + int(tier_y * 7)) % 2 == 0 else "BotanicalLeafDarkDE"
                scene.mesh.add_face(idxs, mat_c, uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)])
        # Top crown card
        c = scene.to_local(wx, gy + h + 0.01, wz)
        hw_t = w * 0.66; hl_t = 0.50
        p0 = (c[0] - ux * hl_t - nx * hw_t, c[1] - 0.03, c[2] - uz * hl_t - nz * hw_t)
        p1 = (c[0] + ux * hl_t - nx * hw_t, c[1] - 0.03, c[2] + uz * hl_t - nz * hw_t)
        p2 = (c[0] + ux * hl_t + nx * hw_t, c[1] + 0.03, c[2] + uz * hl_t + nz * hw_t)
        p3 = (c[0] - ux * hl_t + nx * hw_t, c[1] + 0.03, c[2] - uz * hl_t + nz * hw_t)
        idxs = [scene.mesh.add_vert(*p) for p in (p0, p1, p2, p3)]
        scene.mesh.add_face(idxs, "BotanicalLeafMaskDE", uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)])
    return True


def add_front_garden_wall(scene, p0, p1, height=0.62, wall_mat="plaster_warm_de", cap_mat="plaster_cream_de",
                          thickness=0.24, pad_asp=0.42, with_piers=True):
    """Cycle 6: German front-garden Einfriedung low plastered stone garden wall with buried skirt,
    projecting cap stones, Waldau-style square piers with pyramid caps and solid pillar ends."""
    x0, z0 = float(p0[0]), float(p0[1])
    x1, z1 = float(p1[0]), float(p1[1])
    dx, dz = x1 - x0, z1 - z0
    L = math.hypot(dx, dz)
    if L < 1.0:
        return False
    for k in range(7):
        t = k / 6.0
        if not clear_of_asphalt(scene, x0 + dx * t, z0 + dz * t, pad=pad_asp):
            return False
    tx, tz = dx / L, dz / L
    nx, nz = -tz, tx
    ht = thickness * 0.5
    y_base = min(surface_max_ground(scene, x0, z0), surface_max_ground(scene, x1, z1)) - 0.22
    y_core = 0.5 * (surface_max_ground(scene, x0, z0) + surface_max_ground(scene, x1, z1)) + height
    y_cap = y_core + 0.08
    # main wall body (2 faces, elevated from buried skirt)
    for sgn in (-1.0, 1.0):
        ex, ez = nx * ht * sgn, nz * ht * sgn
        add_quad_world(scene, (x0 + ex, y_base, z0 + ez), (x1 + ex, y_base, z1 + ez),
                       (x1 + ex, y_core, z1 + ez), (x0 + ex, y_core, z0 + ez),
                       wall_mat, uv_scale=1.8, expected_n=(nx * sgn, 0.0, nz * sgn))
    # cap stones top (projecting light stone coping; single clean top quad)
    hc = ht + 0.04
    add_quad_world(scene, (x0 - nx * hc, y_cap, z0 - nz * hc), (x1 - nx * hc, y_cap, z1 - nz * hc),
                   (x1 + nx * hc, y_cap, z1 + nz * hc), (x0 + nx * hc, y_cap, z0 + nz * hc),
                   cap_mat, uv_scale=1.8, expected_n=(0.0, 1.0, 0.0))
    # end pier(s): 4 solid vertical faces + pyramidal stone cap
    def pier(px, pz, w=0.30, h=0.86):
        gy = surface_max_ground(scene, px, pz)
        top = gy + h
        hw = w * 0.5
        cs = ((px - hw, pz - hw), (px + hw, pz - hw), (px + hw, pz + hw), (px - hw, pz + hw))
        for k in range(4):
            a, b = cs[k], cs[(k + 1) % 4]
            en = (-(b[1] - a[1]), 0.0, (b[0] - a[0]))
            add_quad_world(scene, (a[0], gy - 0.25, a[1]), (b[0], gy - 0.25, b[1]),
                           (b[0], top, b[1]), (a[0], top, a[1]), wall_mat, uv_scale=1.8, expected_n=en)
        hw2 = hw + 0.055
        es = ((px - hw2, top + 0.05, pz - hw2), (px + hw2, top + 0.05, pz - hw2),
              (px + hw2, top + 0.05, pz + hw2), (px - hw2, top + 0.05, pz + hw2))
        apex = (px, top + 0.24, pz)
        for k in range(4):
            a, b = es[k], es[(k + 1) % 4]
            en = (-(b[2] - a[2]), 0.5, (b[0] - a[0]))
            add_tri_world(scene, a, b, apex, cap_mat, uv_scale=1.8, expected_n=en)
    pier(x1, z1)
    if with_piers and L > 1.6:
        pier(x0, z0, w=0.26, h=0.78)
    return True


def add_litter_bin(scene, wx, wz, yaw_deg=0.0):
    """Cycle 6 NVV stop sidewalk litter bin: anthracite steel body, red band, dark mouth opening & hood."""
    sp = safe_spot(scene, wx, wz, pad=0.50, max_r=1.5)
    if sp is None:
        return False
    wx, wz = sp
    if not clear_of_asphalt(scene, wx, wz, pad=0.42):
        return False
    gy = surface_max_ground(scene, wx, wz)
    add_cyl_world(scene, wx, wz, gy - 0.20, gy + 0.80, 0.20, "FurnDE_AnthraciteSteel", segs=8, uv_scale=1.4, cap_top=True)
    add_cyl_world(scene, wx, wz, gy + 0.80, gy + 0.88, 0.215, "DRKRedDE", segs=8, uv_scale=1.4, cap_top=True)
    add_cyl_world(scene, wx, wz, gy + 0.92, gy + 0.99, 0.24, "FurnDE_AnthraciteSteel", segs=8, uv_scale=1.4, cap_top=True)
    # slim support post under hood
    add_cyl_world(scene, wx, wz, gy + 0.88, gy + 0.93, 0.055, "DarkMetalFrameDE", segs=6, uv_scale=1.2, cap_top=False)
    return True


def add_timetable_vitrine(scene, wx, wz, yaw_deg=0.0):
    """Cycle 6 NVV stop double-sided timetable vitrine (Fahrplanvitrine): 2 galv posts, dark casing,
    red NVV header bar and double-sided printed timetable panels (FurnDE_NVV_Timetable)."""
    sp = safe_spot(scene, wx, wz, pad=0.42, max_r=1.5)
    if sp is None:
        return False
    wx, wz = sp
    rad = math.radians(float(yaw_deg))
    ca, sa = math.cos(rad), math.sin(rad)

    def W2(lx, lz):
        return (wx + lx * ca - lz * sa, wz - (lx * sa + lz * ca))

    for lx in (-0.40, 0.0, 0.40):
        for lz in (-0.12, 0.0, 0.12):
            if not clear_of_asphalt(scene, *W2(lx, lz), pad=0.30):
                return False
    gy = surface_max_ground(scene, wx, wz)
    # 2 galvanized posts
    for lx in (-0.56, 0.56):
        px, pz = W2(lx, 0.0)
        g_p = surface_max_ground(scene, px, pz)
        add_box_world(scene, px - 0.032, px + 0.032, g_p - 0.25, gy + 2.22, pz - 0.032, pz + 0.032,
                      "GalvSteelDE", 1.4, skip_bottom=True)
    # dark casing box (local-space oriented quads, 4 sides + top + bottom)
    y0, y1 = gy + 0.98, gy + 2.12
    hl, hd = 0.56, 0.075
    corners = [W2(-hl, -hd), W2(hl, -hd), W2(hl, hd), W2(-hl, hd)]
    for k in range(4):
        a, b = corners[k], corners[(k + 1) % 4]
        en = (0.5 * ((a[0] + b[0]) - 2 * wx), 0.0, 0.5 * ((a[1] + b[1]) - 2 * wz))
        add_quad_world(scene, (a[0], y0, a[1]), (b[0], y0, b[1]), (b[0], y1, b[1]), (a[0], y1, a[1]),
                       "DarkMetalFrameDE", uv_scale=1.6, expected_n=en)
    add_quad_world(scene, (corners[0][0], y1, corners[0][1]), (corners[1][0], y1, corners[1][1]),
                   (corners[2][0], y1, corners[2][1]), (corners[3][0], y1, corners[3][1]),
                   "DarkMetalFrameDE", uv_scale=1.6, expected_n=(0, 1, 0))
    # red NVV header bar on both sides + printed timetable panel both sides
    for side, en in ((1.0, (ca, 0.0, -sa)), (-1.0, (-ca, 0.0, sa))):
        h0 = W2(-hl + 0.05, side * (hd + 0.012))
        h1 = W2(hl - 0.05, side * (hd + 0.012))
        add_quad_world(scene, (h0[0], y1 - 0.20, h0[1]), (h1[0], y1 - 0.20, h1[1]),
                       (h1[0], y1 - 0.015, h1[1]), (h0[0], y1 - 0.015, h0[1]),
                       "DRKRedDE", uv_scale=1.4, expected_n=en)
        t0 = W2(-hl + 0.08, side * (hd + 0.014))
        t1 = W2(hl - 0.08, side * (hd + 0.014))
        add_quad_world(scene, (t0[0], y0 + 0.08, t0[1]), (t1[0], y0 + 0.08, t1[1]),
                       (t1[0], y1 - 0.24, t1[1]), (t0[0], y1 - 0.24, t0[1]),
                       "FurnDE_NVV_Timetable", uv_scale=1.0, expected_n=en, uv_rect=(0.0, 0.0, 1.0, 1.0))
    # slim glass roof rain lip
    add_box_world(scene, min(c[0] for c in corners) - 0.05, max(c[0] for c in corners) + 0.05,
                  y1 + 0.0, y1 + 0.045, min(c[1] for c in corners) - 0.12, max(c[1] for c in corners) + 0.12,
                  "GalvSteelDE", 1.4, skip_bottom=True)
    return True


def add_wood_fence_run(scene, p0, p1, height=1.05, pad_asp=0.38, mat_post="TimberFenceDarkDE", mat_rail="TimberFenceWoodDE"):
    """Timber allotment garden fence along a clear segment: posts + 2 rails + vertical palings (compact quads)."""
    x0, z0 = float(p0[0]), float(p0[1])
    x1, z1 = float(p1[0]), float(p1[1])
    dx, dz = x1 - x0, z1 - z0
    L = math.hypot(dx, dz)
    if L < 2.5:
        return False
    ns = max(2, int(math.ceil(L / 1.1)))
    for k in range(ns + 1):
        t = k / float(ns)
        if not clear_of_asphalt(scene, x0 + dx * t, z0 + dz * t, pad=pad_asp):
            return False
    tx, tz = dx / L, dz / L
    nx, nz = -tz, tx
    rng = random.Random(int(abs(x0 * 13 + z0 * 7) + L * 11))
    n_pan = max(2, int(round(L / 2.6)))
    pitch = L / float(n_pan)
    for k in range(n_pan + 1):
        u = min(L - 0.05, max(0.05, k * pitch))
        px, pz = x0 + tx * u, z0 + tz * u
        gy = surface_max_ground(scene, px, pz)
        hw = 0.055
        for ori in (0, 1):
            ox, oz = (tx, tz) if ori == 0 else (nx, nz)
            add_quad_world(scene, (px - ox * hw, gy - 0.30, pz - oz * hw), (px + ox * hw, gy - 0.30, pz + oz * hw),
                           (px + ox * hw, gy + height + 0.12, pz + oz * hw), (px - ox * hw, gy + height + 0.12, pz - oz * hw),
                           mat_post, uv_scale=1.2, expected_n=(nx, 0, nz))
    for k in range(n_pan):
        ua = k * pitch + 0.04
        ub = min(L - 0.04, (k + 1) * pitch - 0.04)
        xa, za = x0 + tx * ua, z0 + tz * ua
        xb, zb = x0 + tx * ub, z0 + tz * ub
        qya = surface_max_ground(scene, xa, za); qyb = surface_max_ground(scene, xb, zb)
        for q in range(4):
            f0 = (q + 0.16) / 4.0; f1 = (q + 0.54) / 4.0
            u0 = ua + (ub - ua) * f0; u1 = ua + (ub - ua) * f1
            qxa, qza = x0 + tx * u0, z0 + tz * u0
            qxb, qzb = x0 + tx * u1, z0 + tz * u1
            qya2 = surface_max_ground(scene, qxa, qza); qyb2 = surface_max_ground(scene, qxb, qzb)
            sb = rng.uniform(-0.02, 0.02)
            # Palings extend to ground (gy - 0.06) so every quad is grounded (zero levitation risk)
            add_quad_world(scene, (qxa, qya2 - 0.06, qza), (qxb, qyb2 - 0.06, qzb),
                           (qxb, qyb2 + height - 0.02 + sb, qzb), (qxa, qya2 + height - 0.02 + sb, qza),
                           mat_rail, uv_scale=1.4, expected_n=(nx, 0, nz))
    # Horizontal rails as long level quads (>4.2 m per segment -> thin horizontal exempt, no floating small components)
    n_seg = max(1, int(L / 4.4))
    seg_u = L / float(n_seg)
    for si in range(n_seg):
        ua = si * seg_u + 0.02
        ub = (si + 1) * seg_u - 0.02
        if ub - ua < 4.05:
            # merge short tail into previous by extending
            ub = min(L - 0.02, ua + 4.12)
        xa, za = x0 + tx * ua, z0 + tz * ua
        xb, zb = x0 + tx * ub, z0 + tz * ub
        ym = 0.5 * (surface_max_ground(scene, xa, za) + surface_max_ground(scene, xb, zb))
        for yy in (0.34, height - 0.20):
            add_quad_world(scene, (xa, ym + yy, za), (xb, ym + yy, zb),
                           (xb, ym + yy + 0.08, zb), (xa, ym + yy + 0.08, za),
                           mat_rail, uv_scale=1.5, expected_n=(nx, 0, nz))
            add_quad_world(scene, (xb, ym + yy, zb), (xa, ym + yy, za),
                           (xa, ym + yy + 0.08, za), (xb, ym + yy + 0.08, zb),
                           mat_rail, uv_scale=1.5, expected_n=(-nx, 0, -nz))
    return True


def add_fence_gate(scene, wx, wz, yaw_deg=0.0, width=1.15, height=1.35):
    """Small timber garden gate with two posts and lighter picket leaf (grounded)."""
    rad = math.radians(float(yaw_deg))
    ca, sa = math.cos(rad), math.sin(rad)
    def W2(lx, lz):
        return (wx + lx * ca - lz * sa, wz - (lx * sa + lz * ca))
    for lx in (-width * 0.5 - 0.08, width * 0.5 + 0.08):
        px, pz = W2(lx, 0.0)
        if not clear_of_asphalt(scene, px, pz, pad=0.55):
            return False
        gy = surface_max_ground(scene, px, pz)
        add_box_world(scene, px - 0.06, px + 0.06, gy - 0.30, gy + height + 0.22, pz - 0.06, pz + 0.06,
                      "TimberFenceDarkDE", 1.3, skip_bottom=True)
    # Arch header rail
    p0 = W2(-width * 0.5 - 0.08, 0.0); p1 = W2(width * 0.5 + 0.08, 0.0)
    g0 = surface_max_ground(scene, *p0); g1 = surface_max_ground(scene, *p1)
    ym = 0.5 * (g0 + g1) + height + 0.14
    add_quad_world(scene, (p0[0], ym, p0[1]), (p1[0], ym, p1[1]), (p1[0], ym + 0.10, p1[1]), (p0[0], ym + 0.10, p0[1]),
                   "TimberFenceWoodDE", uv_scale=1.4, expected_n=(-sa, 0, -ca))
    add_quad_world(scene, (p1[0], ym, p1[1]), (p0[0], ym, p0[1]), (p0[0], ym + 0.10, p0[1]), (p1[0], ym + 0.10, p1[1]),
                   "TimberFenceWoodDE", uv_scale=1.4, expected_n=(sa, 0, ca))
    # Gate leaf slats
    gx0, gz0 = W2(-width * 0.5, 0.0); gx1, gz1 = W2(width * 0.5, 0.0)
    ygm = 0.5 * (g0 + g1)
    for q in range(5):
        f0 = (q + 0.10) / 5.0; f1 = (q + 0.65) / 5.0
        ax_ = gx0 + (gx1 - gx0) * f0; az_ = gz0 + (gz1 - gz0) * f0
        bx_ = gx0 + (gx1 - gx0) * f1; bz_ = gz0 + (gz1 - gz0) * f1
        add_quad_world(scene, (ax_, ygm + 0.12, az_), (bx_, ygm + 0.12, bz_), (bx_, ygm + height, bz_), (ax_, ygm + height, az_),
                       "TimberFenceWoodDE", uv_scale=1.2, expected_n=(-sa, 0, -ca))
        add_quad_world(scene, (bx_, ygm + 0.12, bz_), (ax_, ygm + 0.12, az_), (ax_, ygm + height, az_), (bx_, ygm + height, bz_),
                       "TimberFenceWoodDE", uv_scale=1.2, expected_n=(sa, 0, ca))
    return True


def add_reduced_shed_at(scene, rect_xz, height_m=3.1, name="ks041_infill_shed", wall_mat="plaster_warm_de", roof="gable", floors=1):
    """Small compact 1-storey shed on an explicit asphalt-free rectangle (fallback for fragmented footprints)."""
    x0, x1, z0, z1 = rect_xz
    corners = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
    for i in range(7):
        for j in range(7):
            px = x0 + (x1 - x0) * i / 6.0
            pz = z0 + (z1 - z0) * j / 6.0
            if not clear_of_asphalt(scene, px, pz, pad=0.20):
                return None
    fh = max(2.4, (height_m - (1.1 if roof == "flat" else 1.7)) / float(max(1, floors)))
    try:
        bh = scene.add_building(
            footprint_xz=corners, floors=floors, floor_h=round(fh, 2),
            roof=roof, roof_mat="roof_clay_de" if roof != "flat" else "roof_metal_de", wall_mat=wall_mat,
            plinth_h=0.45, mask=False, collider=False, name=name,
        )
        bh.flush_faces()
        return bh
    except Exception as exc:
        print(f"  [warn] infill shed {name} skipped: {exc}")
        return None


def add_greenhouse(scene, wx, wz, yaw_deg=0.0, L=3.3, W=2.4, H=2.05, pad_asp=0.55):
    """Allotment garden greenhouse: concrete plinth, aluminium frame, glass walls/roof, ridge frame."""
    rad = math.radians(float(yaw_deg))
    ca, sa = math.cos(rad), math.sin(rad)
    def W2(lx, lz):
        return (wx + lx * ca - lz * sa, wz - (lx * sa + lz * ca))
    for iu in (-0.5, 0.0, 0.5):
        for iv in (-0.5, 0.0, 0.5):
            px, pz = W2(iu * L, iv * W)
            if not clear_of_asphalt(scene, px, pz, pad=pad_asp):
                return False
    ys = [surface_max_ground(scene, *W2(iu * L * 0.5, iv * W * 0.5)) for iu in (-1, 0, 1) for iv in (-1, 0, 1)]
    gy0, gy1 = min(ys), max(ys)
    if gy1 - gy0 > 0.95:
        return False
    base_y = gy0 - 0.22
    sill_y = gy1 + 0.18
    eave_y = sill_y + H - 0.34
    ridge_y = eave_y + 0.62
    hl, hw = L * 0.5, W * 0.5
    for (a, b, nx, nz) in (
        (W2(-hl, -hw), W2(hl, -hw), 0, -1), (W2(hl, hw), W2(-hl, hw), 0, 1),
        (W2(-hl, hw), W2(-hl, -hw), -1, 0), (W2(hl, -hw), W2(hl, hw), 1, 0),
    ):
        nwx = nx * ca - nz * sa; nwz = -(nx * sa + nz * ca)
        add_quad_world(scene, (a[0], base_y, a[1]), (b[0], base_y, b[1]),
                       (b[0], sill_y, b[1]), (a[0], sill_y, a[1]), "ConcreteLightDE", uv_scale=2.0, expected_n=(nwx, 0, nwz))

    def glass_wall(a, b, nwx, nwz, y0, y1):
        add_quad_world(scene, (a[0], y0, a[1]), (b[0], y0, b[1]),
                       (b[0], y1, b[1]), (a[0], y1, a[1]), "CommercialGlassBlueDE", uv_scale=2.0, expected_n=(nwx, 0, nwz))

    for sz, nz in ((-hw, -1), (hw, 1)):
        a, b = W2(-hl, sz), W2(hl, sz)
        nwx = -nz * sa; nwz = -nz * ca
        glass_wall(a, b, nwx, nwz, sill_y, eave_y)
        for q in range(5):
            u = -hl + L * q / 4.0
            qx, qz = W2(u, sz)
            add_quad_world(scene, (qx - sa * 0.03, sill_y, qz - ca * 0.03),
                           (qx + sa * 0.03, sill_y, qz + ca * 0.03),
                           (qx + sa * 0.03, eave_y, qz + ca * 0.03),
                           (qx - sa * 0.03, eave_y, qz - ca * 0.03),
                           "GreenhouseFrameDE", uv_scale=1.5, expected_n=(nwx, 0, nwz))
    for sx, nx in ((-hl, -1), (hl, 1)):
        a, b = W2(sx, -hw), W2(sx, hw)
        nwx = nx * ca; nwz = -nx * sa
        glass_wall(a, b, nwx, nwz, sill_y, eave_y)
        ra, rb, rc = W2(sx, -hw), W2(sx, 0.0), W2(sx, hw)
        add_tri_world(scene, (ra[0], eave_y, ra[1]), (rb[0], ridge_y, rb[1]), (rc[0], eave_y, rc[1]),
                      "CommercialGlassBlueDE", uv_scale=2.0, expected_n=(nwx, 0, nwz))
        # Gable frame bars along the two slopes
        add_quad_world(scene, (ra[0], eave_y, ra[1]), (rb[0], ridge_y, rb[1]),
                       (rb[0], ridge_y + 0.07, rb[1]), (ra[0], eave_y + 0.07, ra[1]),
                       "GreenhouseFrameDE", uv_scale=1.5, expected_n=(nwx, 0, nwz))
        add_quad_world(scene, (rb[0], ridge_y, rb[1]), (rc[0], eave_y, rc[1]),
                       (rc[0], eave_y + 0.07, rc[1]), (rb[0], ridge_y + 0.07, rb[1]),
                       "GreenhouseFrameDE", uv_scale=1.5, expected_n=(nwx, 0, nwz))
    # Roof glass slopes
    ridge0, ridge1 = W2(-hl, 0.0), W2(hl, 0.0)
    for sz, nz_s in ((-hw, -1), (hw, 1)):
        a, b = W2(-hl, sz), W2(hl, sz)
        lnx, lny, lnz = (0.0, 1.0, -nz_s * 0.55)
        nwx = lnx * ca - lnz * sa; nwy = lny; nwz = -(lnx * sa + lnz * ca)
        add_quad_world(scene, (a[0], eave_y, a[1]), (b[0], eave_y, b[1]),
                       (ridge1[0], ridge_y, ridge1[1]), (ridge0[0], ridge_y, ridge0[1]),
                       "CommercialGlassBlueDE", uv_scale=2.0, expected_n=(nwx, nwy, nwz))
    # Ridge frame bar
    add_quad_world(scene, (ridge0[0], ridge_y, ridge0[1]), (ridge1[0], ridge_y, ridge1[1]),
                   (ridge1[0], ridge_y + 0.10, ridge1[1]), (ridge0[0], ridge_y + 0.10, ridge0[1]),
                   "GreenhouseFrameDE", uv_scale=1.5, expected_n=(0, 1, 0))
    return True


def add_tool_shed(scene, wx, wz, yaw_deg=0.0, L=3.0, W=2.25, H=2.2, pad_asp=0.55):
    """Allotment timber tool shed with gabled timber roof, boarded walls & small window."""
    rad = math.radians(float(yaw_deg))
    ca, sa = math.cos(rad), math.sin(rad)
    def W2(lx, lz):
        return (wx + lx * ca - lz * sa, wz - (lx * sa + lz * ca))
    for iu in (-0.5, 0.0, 0.5):
        for iv in (-0.5, 0.0, 0.5):
            px, pz = W2(iu * L, iv * W)
            if not clear_of_asphalt(scene, px, pz, pad=pad_asp):
                return False
    ys = [surface_max_ground(scene, *W2(iu * L * 0.5, iv * W * 0.5)) for iu in (-1, 0, 1) for iv in (-1, 0, 1)]
    gy0, gy1 = min(ys), max(ys)
    if gy1 - gy0 > 0.85:
        return False
    base_y = gy0 - 0.30
    sill_y = gy1 + 0.10
    eave_y = sill_y + H
    ridge_y = eave_y + 0.72
    hl, hw = L * 0.5, W * 0.5
    for (a, b, nx, nz) in (
        (W2(-hl, -hw), W2(hl, -hw), 0, -1), (W2(hl, hw), W2(-hl, hw), 0, 1),
        (W2(-hl, hw), W2(-hl, -hw), -1, 0), (W2(hl, -hw), W2(hl, hw), 1, 0),
    ):
        nwx = nx * ca - nz * sa; nwz = -(nx * sa + nz * ca)
        add_quad_world(scene, (a[0], base_y, a[1]), (b[0], base_y, b[1]),
                       (b[0], sill_y, b[1]), (a[0], sill_y, a[1]), "plinth_dark_de", uv_scale=2.0, expected_n=(nwx, 0, nwz))
    for sz, nz in ((-hw, -1), (hw, 1)):
        a, b = W2(-hl, sz), W2(hl, sz)
        nwx = -nz * sa; nwz = -nz * ca
        add_quad_world(scene, (a[0], sill_y, a[1]), (b[0], sill_y, b[1]),
                       (b[0], eave_y, b[1]), (a[0], eave_y, a[1]), "TimberFenceWoodDE", uv_scale=1.5, expected_n=(nwx, 0, nwz))
        for bh_y in (sill_y + 0.55, sill_y + 1.25):
            add_quad_world(scene, (a[0], bh_y, a[1]), (b[0], bh_y, b[1]),
                           (b[0], bh_y + 0.09, b[1]), (a[0], bh_y + 0.09, a[1]),
                           "TimberFenceDarkDE", uv_scale=1.5, expected_n=(nwx, 0, nwz))
    for sx, nx in ((-hl, -1), (hl, 1)):
        a, b = W2(sx, -hw), W2(sx, hw)
        nwx = nx * ca; nwz = -nx * sa
        add_quad_world(scene, (a[0], sill_y, a[1]), (b[0], sill_y, b[1]),
                       (b[0], eave_y, b[1]), (a[0], eave_y, a[1]), "TimberFenceWoodDE", uv_scale=1.5, expected_n=(nwx, 0, nwz))
        ra, rb, rc = W2(sx, -hw), W2(sx, 0.0), W2(sx, hw)
        add_tri_world(scene, (ra[0], eave_y, ra[1]), (rb[0], ridge_y, rb[1]), (rc[0], eave_y, rc[1]),
                      "TimberFenceDarkDE", uv_scale=1.5, expected_n=(nwx, 0, nwz))
        if nx > 0:
            da, db = W2(sx + 0.03, -0.48), W2(sx + 0.03, 0.42)
            add_quad_world(scene, (da[0], sill_y + 0.02, da[1]), (db[0], sill_y + 0.02, db[1]),
                           (db[0], sill_y + 1.88, db[1]), (da[0], sill_y + 1.88, da[1]),
                           "TimberFenceDarkDE", uv_scale=1.2, expected_n=(nwx, 0, nwz))
        else:
            wa, wb = W2(sx - 0.03, -0.35), W2(sx - 0.03, 0.35)
            add_quad_world(scene, (wa[0], sill_y + 1.0, wa[1]), (wb[0], sill_y + 1.0, wb[1]),
                           (wb[0], sill_y + 1.65, wb[1]), (wa[0], sill_y + 1.65, wa[1]),
                           "THA7WindowAtlasDE", uv_scale=1.2, expected_n=(-ca, 0, sa), uv_rect=(0.05, 0.05, 0.45, 0.95))
    ov = 0.08
    ridge0, ridge1 = W2(-hl - ov, 0.0), W2(hl + ov, 0.0)
    for sz, nz_s in ((-hw - ov, -1), (hw + ov, 1)):
        a, b = W2(-hl - ov, sz), W2(hl + ov, sz)
        lnx, lny, lnz = (0.0, 1.0, -nz_s * 0.62)
        nwx = lnx * ca - lnz * sa; nwy = lny; nwz = -(lnx * sa + lnz * ca)
        add_quad_world(scene, (a[0], eave_y - 0.05, a[1]), (b[0], eave_y - 0.05, b[1]),
                       (ridge1[0], ridge_y, ridge1[1]), (ridge0[0], ridge_y, ridge0[1]),
                       "TimberRoofShedDE", uv_scale=1.4, expected_n=(nwx, nwy, nwz))
    return True


def add_glass_recycling_bank_safe(scene, wx, wz, yaw_deg=0.0):
    """Grounded German Altglas recycling bank (weiss/braun/gruen igloos) verified clear of asphalt."""
    sp = safe_spot(scene, wx, wz, pad=2.1, max_r=10.0)
    if sp is None:
        return False
    wx, wz = sp
    pys = [surface_max_ground(scene, wx, wz)]
    for dx, dz in ((-1.6, 0.0), (1.6, 0.0), (0.0, -0.8), (0.0, 0.8), (-1.6, -0.8), (1.6, 0.8)):
        pys.append(surface_max_ground(scene, wx + dx, wz + dz))
    if max(pys) - min(pys) > 0.16:
        return False
    base_y = min(pys) + 0.01
    try:
        furniture_de.add_glass_recycling_bank(scene, pos_xz=(wx, wz), yaw=yaw_deg, base_y=base_y,
                                              bins=("weiss", "braun", "gruen"), add_collider=False)
        return True
    except Exception as exc:
        print(f"  [warn] recycling bank skipped: {exc}")
        return False


def add_raised_garden_bed(scene, wx, wz, yaw_deg=0.0, L=2.9, W=1.15, h=0.27, crops=True, pad_asp=0.50):
    """Cycle 5 allotment micro-life: dark-soil tilled raised bed with timber plank edging,
    ridged tilled soil surface (FurnDE_SoilTex) and optional leafy crop rows."""
    rad = math.radians(float(yaw_deg))
    ca, sa = math.cos(rad), math.sin(rad)

    def W2(lx, lz):
        return (wx + lx * ca - lz * sa, wz - (lx * sa + lz * ca))

    for iu in (-0.5, 0.0, 0.5):
        for iv in (-0.5, 0.0, 0.5):
            if not clear_of_asphalt(scene, *W2(iu * L, iv * W), pad=pad_asp):
                return False
    ys = [surface_max_ground(scene, *W2(iu * L * 0.5, iv * W * 0.5)) for iu in (-1, 0, 1) for iv in (-1, 0, 1)]
    gy0, gy1 = min(ys), max(ys)
    if gy1 - gy0 > 0.35:
        return False
    base_y = gy0 - 0.22
    top_y = gy1 + h
    hl, hw = L * 0.5, W * 0.5
    # Timber plank edging (4 sides, closed box walls)
    for (a, b, nx, nz) in (
        (W2(-hl, -hw), W2(hl, -hw), 0, -1), (W2(hl, hw), W2(-hl, hw), 0, 1),
        (W2(-hl, hw), W2(-hl, -hw), -1, 0), (W2(hl, -hw), W2(hl, hw), 1, 0),
    ):
        nwx = nx * ca - nz * sa
        nwz = -(nx * sa + nz * ca)
        add_quad_world(scene, (a[0], base_y, a[1]), (b[0], base_y, b[1]),
                       (b[0], top_y, b[1]), (a[0], top_y, a[1]),
                       "TimberFenceDarkDE", uv_scale=1.2, expected_n=(nwx, 0, nwz))
        # thin top rim cap
        add_quad_world(scene, (a[0], top_y, a[1]), (b[0], top_y, b[1]),
                       (b[0] + nwx * 0.07, top_y, b[1] + nwz * 0.07),
                       (a[0] + nwx * 0.07, top_y, a[1] + nwz * 0.07),
                       "TimberFenceWoodDE", uv_scale=1.2, expected_n=(0, 1, 0))
    # tilled dark-soil bed top + 2 raised soil ridges in FurnDE_SoilTex
    soil_y = top_y - 0.02
    pA, pB = W2(-hl + 0.07, -hw + 0.07), W2(hl - 0.07, -hw + 0.07)
    pC, pD = W2(hl - 0.07, hw - 0.07), W2(-hl + 0.07, hw - 0.07)
    add_quad_world(scene, (pA[0], soil_y, pA[1]), (pB[0], soil_y, pB[1]),
                   (pC[0], soil_y, pC[1]), (pD[0], soil_y, pD[1]),
                   "FurnDE_SoilTex", uv_scale=1.0, expected_n=(0, 1, 0))
    for rid in (-0.24, 0.24):
        ra, rb = W2(-hl + 0.16, rid * W), W2(hl - 0.16, rid * W)
        add_quad_world(scene, (ra[0], soil_y + 0.055, ra[1]), (rb[0], soil_y + 0.055, rb[1]),
                       (rb[0], soil_y + 0.07, rb[1]), (ra[0], soil_y + 0.07, ra[1]),
                       "FurnDE_SoilTex", uv_scale=1.0, expected_n=(0, 1, 0))
    if crops:
        # 3 leafy crop cards rising from ridges (reusing existing BotanicalLeafMaskDE alpha cards)
        for k in range(3):
            lx = -hl * 0.55 + hl * 1.10 * k / 2.0
            px, pz = W2(lx, 0.0)
            c_loc = scene.to_local(px, soil_y + 0.20, pz)
            scene.add_foliage_card(c_loc, (ca * 0.28, 0.0, -sa * 0.28), (0.0, 0.22, 0.0), 0.24, 0.20, mat_name="BotanicalLeafMaskDE")
    return True


def add_glazed_cold_frame(scene, wx, wz, yaw_deg=0.0, L=1.85, W=1.05, H=0.44, pad_asp=0.50):
    """Cycle 5 allotment micro-life: timber-framed glazed cold frame / Frühbeet with sloped glass lid."""
    rad = math.radians(float(yaw_deg))
    ca, sa = math.cos(rad), math.sin(rad)

    def W2(lx, lz):
        return (wx + lx * ca - lz * sa, wz - (lx * sa + lz * ca))

    for iu in (-0.5, 0.0, 0.5):
        for iv in (-0.5, 0.0, 0.5):
            if not clear_of_asphalt(scene, *W2(iu * L, iv * W), pad=pad_asp):
                return False
    ys = [surface_max_ground(scene, *W2(iu * L * 0.5, iv * W * 0.5)) for iu in (-1, 0, 1) for iv in (-1, 0, 1)]
    gy0, gy1 = min(ys), max(ys)
    if gy1 - gy0 > 0.32:
        return False
    base_y = gy0 - 0.20
    y_front = gy1 + H * 0.72
    y_back = gy1 + H
    hl, hw = L * 0.5, W * 0.5
    # timber box base walls (back taller than front for sloped lid)
    for (a, b, nx, nz, yt) in (
        (W2(-hl, -hw), W2(hl, -hw), 0, -1, y_front), (W2(hl, hw), W2(-hl, hw), 0, 1, y_back),
        (W2(-hl, hw), W2(-hl, -hw), -1, 0, (y_front + y_back) * 0.5),
        (W2(hl, -hw), W2(hl, hw), 1, 0, (y_front + y_back) * 0.5),
    ):
        nwx = nx * ca - nz * sa
        nwz = -(nx * sa + nz * ca)
        add_quad_world(scene, (a[0], base_y, a[1]), (b[0], base_y, b[1]),
                       (b[0], yt, b[1]), (a[0], yt, a[1]),
                       "TimberFenceWoodDE", uv_scale=1.2, expected_n=(nwx, 0, nwz))
    # sloped glazing lid (CommercialGlassBlueDE doubleSided) + single glazing bar
    af, bf = W2(-hl, -hw), W2(hl, -hw)
    ab, bb = W2(hl, hw), W2(-hl, hw)
    lnx, lny, lnz = 0.0, 0.95, 0.30
    nwx = lnx * ca - lnz * sa
    nwy = lny
    nwz = -(lnx * sa + lnz * ca)
    add_quad_world(scene, (af[0], y_front, af[1]), (bf[0], y_front, bf[1]),
                   (ab[0], y_back, ab[1]), (bb[0], y_back, bb[1]),
                   "CommercialGlassBlueDE", uv_scale=1.6, expected_n=(nwx, nwy, nwz))
    # front rim bar (GreenhouseFrameDE)
    add_quad_world(scene, (af[0], y_front, af[1]), (bf[0], y_front, bf[1]),
                   (bf[0], y_front + 0.055, bf[1]), (af[0], y_front + 0.055, af[1]),
                   "GreenhouseFrameDE", uv_scale=1.4, expected_n=(nwx, nwy, nwz))
    return True


def add_timber_pergola(scene, wx, wz, yaw_deg=0.0, L=2.55, W=1.80, H=2.08, pad_asp=0.55):
    """Cycle 5 allotment micro-life: timber garden pergola / bean-frame with 4 posts, 2 top beams,
    4 roof rafters and 4 leaf-vine alpha cards climbing the frame."""
    rad = math.radians(float(yaw_deg))
    ca, sa = math.cos(rad), math.sin(rad)

    def W2(lx, lz):
        return (wx + lx * ca - lz * sa, wz - (lx * sa + lz * ca))

    for iu in (-0.5, 0.0, 0.5):
        for iv in (-0.5, 0.0, 0.5):
            if not clear_of_asphalt(scene, *W2(iu * L, iv * W), pad=pad_asp):
                return False
    ys = [surface_max_ground(scene, *W2(iu * L * 0.5, iv * W * 0.5)) for iu in (-1, 0, 1) for iv in (-1, 0, 1)]
    gy0, gy1 = min(ys), max(ys)
    if gy1 - gy0 > 0.35:
        return False
    hl, hw = L * 0.5, W * 0.5
    y_top = gy1 + H
    # 4 corner posts (grounded -0.35)
    for sx in (-hl, hl):
        for sz in (-hw, hw):
            px, pz = W2(sx, sz)
            gy = surface_max_ground(scene, px, pz)
            add_box_world(scene, px - 0.055, px + 0.055, gy - 0.35, y_top, pz - 0.055, pz + 0.055, "TimberFenceDarkDE", 1.3, skip_bottom=True)
    # 2 longitudinal top beams
    for sz in (-hw, hw):
        a, b = W2(-hl - 0.18, sz), W2(hl + 0.18, sz)
        y_g = max(surface_max_ground(scene, *a), surface_max_ground(scene, *b))
        add_quad_world(scene, (a[0], y_top, a[1]), (b[0], y_top, b[1]), (b[0], y_top + 0.09, b[1]), (a[0], y_top + 0.09, a[1]),
                       "TimberFenceWoodDE", uv_scale=1.4, expected_n=(-sa, 0, -ca))
        add_quad_world(scene, (b[0], y_top, b[1]), (a[0], y_top, a[1]), (a[0], y_top + 0.09, a[1]), (b[0], y_top + 0.09, b[1]),
                       "TimberFenceWoodDE", uv_scale=1.4, expected_n=(sa, 0, ca))
    # 4 cross rafters on top
    for k in range(4):
        lx = -hl + 0.16 + (L - 0.32) * k / 3.0
        a, b = W2(lx, -hw - 0.18), W2(lx, hw + 0.18)
        add_quad_world(scene, (a[0], y_top + 0.09, a[1]), (b[0], y_top + 0.09, b[1]), (b[0], y_top + 0.16, b[1]), (a[0], y_top + 0.16, a[1]),
                       "TimberFenceWoodDE", uv_scale=1.4, expected_n=(ca, 0, sa))
        add_quad_world(scene, (b[0], y_top + 0.09, b[1]), (a[0], y_top + 0.09, a[1]), (a[0], y_top + 0.16, a[1]), (b[0], y_top + 0.16, b[1]),
                       "TimberFenceWoodDE", uv_scale=1.4, expected_n=(-ca, 0, -sa))
    # Climbing bean/vine leaf cards on 2 sides (alpha-MASK, grounded silhouette)
    for k in range(3):
        lx = -hl + 0.35 + (L - 0.70) * k / 2.0
        for sz in (-hw, hw):
            px, pz = W2(lx, sz)
            c_loc = scene.to_local(px, gy1 + H * 0.62, pz)
            scene.add_foliage_card(c_loc, (ca * 0.42, 0.0, -sa * 0.42), (0.0, 0.62, 0.0), 0.42, 0.60, mat_name="BotanicalLeafMaskDE")
    return True


def add_timber_compost_bin(scene, wx, wz, yaw_deg=0.0, S=1.25, H=0.88, pad_asp=0.62):
    """Cycle 6 allotment micro-life: slatted timber garden compost bin (3 solid slatted walls, open
    front, 4 corner posts, dark soil/compost fill and hinged slatted front boards)."""
    rad = math.radians(float(yaw_deg))
    ca, sa = math.cos(rad), math.sin(rad)

    def W2(lx, lz):
        return (wx + lx * ca - lz * sa, wz - (lx * sa + lz * ca))

    for iu in (-0.5, 0.0, 0.5):
        for iv in (-0.5, 0.0, 0.5):
            if not clear_of_asphalt(scene, *W2(iu * S, iv * S), pad=pad_asp):
                return False
    ys = [surface_max_ground(scene, *W2(iu * S * 0.5, iv * S * 0.5)) for iu in (-1, 0, 1) for iv in (-1, 0, 1)]
    gy0, gy1 = min(ys), max(ys)
    if gy1 - gy0 > 0.30:
        return False
    base_y = gy0 - 0.22
    top_y = gy1 + H
    hl = S * 0.5
    # 4 corner posts
    for sx in (-hl, hl):
        for sz in (-hl, hl):
            px, pz = W2(sx, sz)
            g_p = surface_max_ground(scene, px, pz)
            add_box_world(scene, px - 0.045, px + 0.045, g_p - 0.28, top_y + 0.10, pz - 0.045, pz + 0.045,
                          "TimberFenceDarkDE", 1.3, skip_bottom=True)
    # 4 slatted walls (4 horizontal plank quads each, thin gaps between slats)
    sides = [
        (W2(-hl, -hl), W2(hl, -hl), (0, -1)), (W2(hl, hl), W2(-hl, hl), (0, 1)),
        (W2(-hl, hl), W2(-hl, -hl), (-1, 0)), (W2(hl, -hl), W2(hl, hl), (1, 0)),
    ]
    for (a, b, (lnx, lnz)) in sides:
        nwx = lnx * ca - lnz * sa
        nwz = -(lnx * sa + lnz * ca)
        for q in range(4):
            y_a = base_y + 0.20 + (H + 0.12) * q / 4.0
            y_b = y_a + 0.135
            add_quad_world(scene, (a[0], y_a, a[1]), (b[0], y_a, b[1]), (b[0], y_b, b[1]), (a[0], y_b, a[1]),
                           "TimberFenceWoodDE" if q % 2 == 0 else "TimberFenceDarkDE",
                           uv_scale=1.3, expected_n=(nwx, 0, nwz))
    # dark compost / soil fill mound on top
    m = hl - 0.05
    pA, pB, pC, pD = W2(-m, -m), W2(m, -m), W2(m, m), W2(-m, m)
    add_quad_world(scene, (pA[0], top_y - 0.14, pA[1]), (pD[0], top_y - 0.14, pD[1]),
                   (pC[0], top_y - 0.14, pC[1]), (pB[0], top_y - 0.14, pB[1]),
                   "FurnDE_SoilTex", uv_scale=1.0, expected_n=(0, 1, 0))
    # low waste-pile cone above top rim
    c_w = W2(0.05, -0.04)
    add_quad_world(scene, (pA[0], top_y - 0.10, pA[1]), (pB[0], top_y - 0.10, pB[1]),
                   (pC[0] * 0.55 + c_w[0] * 0.45, top_y + 0.13, pC[1] * 0.55 + c_w[1] * 0.45),
                   (pD[0] * 0.55 + c_w[0] * 0.45, top_y + 0.13, pD[1] * 0.55 + c_w[1] * 0.45),
                   "FurnDE_SoilTex", uv_scale=1.0, expected_n=(0, 1, 0))
    return True


def add_mini_polytunnel(scene, wx, wz, yaw_deg=0.0, L=3.4, W=1.7, H=0.95, pad_asp=0.66):
    """Cycle 6 allotment micro-life: low arched mini polytunnel / Folientunnel with translucent glass
    arch skin, 4 galvanized hoop ribs, ridge bar, glazed end panels and tilled soil rows inside."""
    rad = math.radians(float(yaw_deg))
    ca, sa = math.cos(rad), math.sin(rad)

    def W2(lx, lz):
        return (wx + lx * ca - lz * sa, wz - (lx * sa + lz * ca))

    for iu in (-0.5, 0.0, 0.5):
        for iv in (-0.5, 0.0, 0.5):
            if not clear_of_asphalt(scene, *W2(iu * L, iv * W), pad=pad_asp):
                return False
    ys = [surface_max_ground(scene, *W2(iu * L * 0.5, iv * W * 0.5)) for iu in (-1, 0, 1) for iv in (-1, 0, 1)]
    gy0, gy1 = min(ys), max(ys)
    if gy1 - gy0 > 0.26:
        return False
    hl, hw = L * 0.5, W * 0.5
    y_base = gy1 + 0.02
    n_arc = 5
    arc = [(hw * math.cos(math.pi * k / n_arc), H * math.sin(math.pi * k / n_arc)) for k in range(n_arc + 1)]
    # arch skin: 4 stations along length, n_arc facets each
    sts = (-hl, -hl / 3.0, hl / 3.0, hl)
    for si in range(len(sts) - 1):
        xa_, xb_ = sts[si], sts[si + 1]
        for k in range(n_arc):
            la, ya = arc[k]
            lb, yb = arc[k + 1]
            pa, pb = W2(xa_, la), W2(xa_, lb)
            pc, pd = W2(xb_, lb), W2(xb_, la)
            # outward normal from facet midpoint
            mx_, my_ = 0.5 * (la + lb) / hw, 0.5 * (ya + yb) / H
            ml = math.hypot(mx_, my_) or 1.0
            lnx, lny, lnz = mx_ / ml, my_ / ml, 0.0
            nwx = lnx * ca - lnz * sa, lny, -(lnx * sa + lnz * ca)
            add_quad_world(scene, (pa[0], y_base + ya, pa[1]), (pb[0], y_base + yb, pb[1]),
                           (pc[0], y_base + yb, pc[1]), (pd[0], y_base + ya, pd[1]),
                           "CommercialGlassBlueDE", uv_scale=1.8, expected_n=(nwx[0], nwx[1], nwx[2]))
    # galvanized hoop ribs at 4 stations + ridge bar
    for xs in sts:
        for k in range(n_arc):
            la, ya = arc[k]
            lb, yb = arc[k + 1]
            oa = 0.05 * la / hw
            ob = 0.05 * lb / hw
            ya_o = ya + 0.05 * ya / H + 0.03
            yb_o = yb + 0.05 * yb / H + 0.03
            pa, pb = W2(xs, la + oa), W2(xs, lb + ob)
            add_quad_world(scene, (pa[0], y_base + ya_o, pa[1]), (pb[0], y_base + yb_o, pb[1]),
                           (pb[0], y_base + yb_o + 0.05, pb[1]), (pa[0], y_base + ya_o + 0.05, pa[1]),
                           "GreenhouseFrameDE", uv_scale=1.4, expected_n=(ca, 0.2, -sa))
    r0, r1 = W2(-hl, 0.0), W2(hl, 0.0)
    add_quad_world(scene, (r0[0], y_base + H + 0.03, r0[1]), (r1[0], y_base + H + 0.03, r1[1]),
                   (r1[0], y_base + H + 0.085, r1[1]), (r0[0], y_base + H + 0.085, r0[1]),
                   "GreenhouseFrameDE", uv_scale=1.4, expected_n=(0, 1, 0))
    # glazed end panels (fan tris from base centre to arch)
    for xs, sgn in ((-hl, -1.0), (hl, 1.0)):
        en_x, en_z = sgn * ca, -sgn * sa
        cw_ = W2(xs, 0.0)
        for k in range(n_arc):
            la, ya = arc[k]
            lb, yb = arc[k + 1]
            pa, pb = W2(xs, la), W2(xs, lb)
            add_tri_world(scene, (cw_[0], y_base, cw_[1]), (pa[0], y_base + ya, pa[1]),
                          (pb[0], y_base + yb, pb[1]), "CommercialGlassBlueDE", uv_scale=1.8,
                          expected_n=(en_x, 0.15, en_z))
    # dark tilled soil rows inside + leafy crop cards
    for rid in (-hw * 0.48, hw * 0.48):
        a0, a1 = W2(-hl + 0.25, rid), W2(hl - 0.25, rid)
        w = 0.28
        na, nb = -sa * w, -ca * w
        add_quad_world(scene, (a0[0] - na, y_base + 0.05, a0[1] - nb), (a1[0] - na, y_base + 0.05, a1[1] - nb),
                       (a1[0] + na, y_base + 0.05, a1[1] + nb), (a0[0] + na, y_base + 0.05, a0[1] + nb),
                       "FurnDE_SoilTex", uv_scale=1.0, expected_n=(0, 1, 0))
        for k in range(3):
            px, pz = W2(-hl * 0.55 + hl * 1.10 * k / 2.0, rid)
            c_loc = scene.to_local(px, y_base + 0.22, pz)
            scene.add_foliage_card(c_loc, (ca * 0.26, 0.0, -sa * 0.26), (0.0, 0.20, 0.0), 0.24, 0.20, mat_name="BotanicalLeafMaskDE")
    return True


def add_garden_bench(scene, wx, wz, yaw_deg=0.0):
    """Compact wooden allotment bench (2 leg frames + seat/back timber slats, ~56 tris)."""
    sp = safe_spot(scene, wx, wz, pad=0.9, max_r=6.0)
    if sp is None:
        return False
    wx, wz = sp
    gy = surface_max_ground(scene, wx, wz)
    rad = math.radians(float(yaw_deg))
    ca, sa = math.cos(rad), math.sin(rad)
    def W2(lx, lz):
        return (wx + lx * ca - lz * sa, wz - (lx * sa + lz * ca))
    for lx in (-0.72, 0.72):
        for lz in (-0.20, 0.20):
            px, pz = W2(lx, lz)
            add_box_world(scene, px - 0.03, px + 0.03, gy - 0.25, gy + 0.44, pz - 0.03, pz + 0.03, "DarkMetalFrameDE", 1.5, skip_bottom=True)
        bx, bz = W2(lx, -0.20)
        add_quad_world(scene, (bx - 0.03, gy + 0.42, bz), (bx + 0.03, gy + 0.42, bz),
                       (bx + 0.03, gy + 0.86, bz), (bx - 0.03, gy + 0.86, bz), "DarkMetalFrameDE", uv_scale=1.5, expected_n=(-ca, 0, sa))
    for ly, lz in ((0.44, -0.12), (0.44, 0.09), (0.68, -0.19), (0.82, -0.19)):
        a = W2(-0.82, lz); b = W2(0.82, lz)
        add_box_world(scene, min(a[0], b[0]), max(a[0], b[0]), gy + ly, gy + ly + 0.055,
                      min(a[1], b[1]) - 0.02, max(a[1], b[1]) + 0.02, "TimberFenceWoodDE", 1.4, skip_bottom=True)
    return True


def add_bike_rack(scene, wx, wz, yaw_deg=0.0, n_hoops=3):
    """Compact German galvanized bicycle rack (ground bar + 3 inverted-U hoops, ~64 verts)."""
    sp = safe_spot(scene, wx, wz, pad=1.1, max_r=6.0)
    if sp is None:
        return False
    wx, wz = sp
    gy = surface_max_ground(scene, wx, wz)
    rad = math.radians(float(yaw_deg))
    ca, sa = math.cos(rad), math.sin(rad)
    def W2(lx, lz):
        return (wx + lx * ca - lz * sa, wz - (lx * sa + lz * ca))
    a, b = W2(-n_hoops * 0.36, 0.0), W2(n_hoops * 0.36, 0.0)
    add_quad_world(scene, (a[0], gy + 0.04, a[1]), (b[0], gy + 0.04, b[1]),
                   (b[0], gy + 0.10, b[1]), (a[0], gy + 0.10, a[1]), "GalvSteelDE", uv_scale=1.5, expected_n=(0, 1, 0))
    for k in range(n_hoops):
        off = (k - (n_hoops - 1) * 0.5) * 0.72
        for side in (-0.24, 0.24):
            px, pz = W2(off, side)
            add_quad_world(scene, (px - 0.03, gy, pz), (px + 0.03, gy, pz),
                           (px + 0.03, gy + 0.86, pz), (px - 0.03, gy + 0.86, pz), "GalvSteelDE", uv_scale=1.5, expected_n=(ca, 0, sa))
        t0, t1 = W2(off, -0.24), W2(off, 0.24)
        add_quad_world(scene, (t0[0], gy + 0.84, t0[1]), (t1[0], gy + 0.84, t1[1]),
                       (t1[0], gy + 0.90, t1[1]), (t0[0], gy + 0.90, t0[1]), "GalvSteelDE", uv_scale=1.5, expected_n=(0, 1, 0))
    return True


def add_rm_zebra(scene, p0, p1, width=3.0):
    x0, z0 = float(p0[0]), float(p0[1])
    x1, z1 = float(p1[0]), float(p1[1])
    dx, dz = x1 - x0, z1 - z0
    L = math.hypot(dx, dz)
    if L < 2.0:
        return False
    ux, uz = dx / L, dz / L
    vx, vz = -uz, ux
    W = float(width)
    bar_w = 0.50
    gap = 0.50
    n_bars = max(3, int(L / (bar_w + gap)))
    pitch = L / n_bars
    for b in range(n_bars):
        uc = (b + 0.5) * pitch
        ua, ub = max(0.05, uc - bar_w * 0.5), min(L - 0.05, uc + bar_w * 0.5)
        va, vb = -W * 0.5, W * 0.5
        q = [
            (x0 + ux * ua + vx * va, z0 + uz * ua + vz * va),
            (x0 + ux * ua + vx * vb, z0 + uz * ua + vz * vb),
            (x0 + ux * ub + vx * vb, z0 + uz * ub + vz * vb),
            (x0 + ux * ub + vx * va, z0 + uz * ub + vz * va),
        ]
        if not all(scene.fsb.has_asphalt(p[0], p[1]) for p in q):
            continue
        wpts = []
        ok_bar = True
        xs_q = [p[0] for p in q]; zs_q = [p[1] for p in q]
        for (wx, wz) in q:
            ry = float(scene.fsb.surface_y(wx, wz, mode="road"))
            wpts.append((wx, ry + 0.018, wz))
        y_bot = min(w[1] for w in wpts)
        samples = q + [
            (0.25 * (q[0][0] + q[1][0] + q[2][0] + q[3][0]), 0.25 * (q[0][1] + q[1][1] + q[2][1] + q[3][1])),
            (min(xs_q), min(zs_q)), (max(xs_q), min(zs_q)), (max(xs_q), max(zs_q)), (min(xs_q), max(zs_q)),
        ]
        for (wx, wz) in samples:
            mg = surface_max_ground(scene, wx, wz)
            if mg < y_bot - 0.04 or mg > y_bot + 0.04:
                ok_bar = False
                break
        if not ok_bar:
            continue
        add_quad_world(scene, wpts[0], wpts[1], wpts[2], wpts[3], "RM_ZebraWhite",
                       expected_n=(0, 1, 0), uv_rect=(0, 0, 1, 1))
    return True


def add_safe_curb(scene, pts, width=2.2, gutter_w=0.22, curb_h=0.12):
    clean = []
    for x, z in pts:
        sp = safe_spot(scene, x, z, pad=1.9, max_r=6.0)
        if sp is None:
            return False
        clean.append(sp)
    if len(clean) < 2:
        return False
    try:
        scene.add_curb_ribbon(clean, width=width, gutter_w=gutter_w, curb_h=curb_h, guard_asphalt=True)
        return True
    except Exception as exc:
        print(f"  [warn] curb skipped: {exc}")
        return False


def _shift_polyline(pts, off):
    n = len(pts)
    out = []
    for i, (x, z) in enumerate(pts):
        i0 = max(0, i - 1)
        i1 = min(n - 1, i + 1)
        tx = pts[i1][0] - pts[i0][0]
        tz = pts[i1][1] - pts[i0][1]
        tl = math.hypot(tx, tz) or 1.0
        out.append((x + (-tz / tl) * off, z + (tx / tl) * off))
    return out


def _densify_polyline(pts, step=1.0):
    out = []
    for i in range(len(pts) - 1):
        ax, az = pts[i]
        bx, bz = pts[i + 1]
        L = math.hypot(bx - ax, bz - az)
        n = max(1, int(math.ceil(L / float(step))))
        for k in range(n):
            t = k / float(n)
            out.append((ax + (bx - ax) * t, az + (bz - az) * t))
    out.append(pts[-1])
    return out


def add_sidewalk_verified(scene, pts, side=1, width=1.9, curb_h=0.11, paver="concrete_block_de", sett_gutter=0.20, step=1.0):
    pts = _densify_polyline([(float(p[0]), float(p[1])) for p in pts], step=step)
    try:
        scene.add_sidewalk(pts, side=side, width=width, curb_h=curb_h, paver=paver,
                           sett_gutter=sett_gutter, curb_style="granite_de", guard_asphalt=True)
        return True
    except Exception as exc:
        print(f"  [warn] sidewalk skipped: {exc}")
        return False


def add_parking_bay_with_cars(scene, p0, p1, bays, depth, occupied, box, seed=1, sculpted_pick=None):
    """Add a verified off-asphalt parking bay apron + sculpted cars seated on the bay surface."""
    dx, dz = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dz)
    if L < 2.0:
        return False
    ux, uz = dx / L, dz / L
    rx, rz = -uz, ux
    corners = [p0, p1, (p1[0] + rx * depth, p1[1] + rz * depth), (p0[0] + rx * depth, p0[1] + rz * depth)]
    for iu in range(13):
        for iv in range(9):
            uu = iu / 12.0
            vv = iv / 8.0
            wx = (corners[0][0] * (1 - uu) * (1 - vv) + corners[1][0] * uu * (1 - vv)
                  + corners[2][0] * uu * vv + corners[3][0] * (1 - uu) * vv)
            wz = (corners[0][1] * (1 - uu) * (1 - vv) + corners[1][1] * uu * (1 - vv)
                  + corners[2][1] * uu * vv + corners[3][1] * (1 - uu) * vv)
            if box is not None and not (box[0] + 0.6 <= wx <= box[1] - 0.6 and box[2] + 0.6 <= wz <= box[3] - 0.6):
                return False
            if scene.fsb.has_asphalt_pad(wx, wz, pad=0.08):
                return False
    try:
        scene.add_parking_bay([p0, p1], bays=bays, angle_deg=0, surface="cobble_cool_de",
                              with_cars=False, depth=depth)
    except Exception as exc:
        print(f"  [warn] parking bay skipped: {exc}")
        return False
    # Compact lean cars seated on the bay surface (ZERO wheel sink)
    ps = scene.parking_surfaces[-1]
    y_fn = ps["y_fn"]
    bay_len = L / float(bays)
    rng = random.Random(seed)
    styles = ["sedan", "wagon", "van", "sedan"]
    colors = [(192, 195, 198), (132, 36, 36), (34, 68, 124), (214, 210, 200),
              (58, 82, 66), (42, 46, 52), (166, 170, 174)]
    yaw = -math.degrees(math.atan2(uz, ux))
    for idx in occupied:
        if not (0 <= idx < bays):
            continue
        u_mid = (idx + 0.5) * bay_len
        v_mid = depth * 0.50
        wx = p0[0] + ux * u_mid + rx * v_mid
        wz = p0[1] + uz * u_mid + rz * v_mid
        if scene.fsb.has_asphalt_pad(wx, wz, pad=0.2):
            continue
        wy = float(y_fn(wx, wz))
        style = styles[(idx + seed) % len(styles)]
        col = colors[(idx * 3 + seed) % len(colors)]
        try:
            if sculpted_pick is not None and idx == sculpted_pick:
                mk_props.add_parked_car(scene, (wx, wz), yaw=yaw + (180.0 if (idx % 2 == 1) else 0.0),
                                        style=style, color=col, base_y_override=wy)
            else:
                add_lean_car(scene, wx, wz, yaw_deg=yaw + (180.0 if (idx % 2 == 1) else 0.0),
                             style=style, color=col, base_y_override=wy)
        except Exception as exc:
            print(f"  [warn] bay car skipped: {exc}")
    return True


def _strip_clear(scene, pts, side, width, box):
    sgn = 1.0 if side >= 0 else -1.0
    bx0, bx1, bz0, bz1 = box
    for i in range(len(pts) - 1):
        ax, az = pts[i]
        bx, bz = pts[i + 1]
        dx, dz = bx - ax, bz - az
        L = math.hypot(dx, dz)
        if L < 0.2:
            continue
        nx, nz = (-dz / L) * sgn, (dx / L) * sgn
        m = max(2, int(math.ceil(L / 2.0)))
        for k in range(m + 1):
            t = k / float(m)
            px, pz = ax + dx * t, az + dz * t
            for d in (0.0, 0.22, width * 0.5, width + 0.24):
                qx, qz = px + nx * d, pz + nz * d
                if not (bx0 + 1.0 <= qx <= bx1 - 1.0 and bz0 + 1.0 <= qz <= bz1 - 1.0):
                    return False
                if not clear_of_asphalt(scene, qx, qz, pad=0.32):
                    return False
    return True


def add_sidewalk_auto(scene, pts, box, width=1.9, curb_h=0.11, paver="concrete_block_de", sett_gutter=0.20):
    """Add a long smooth sidewalk+granite curb on whichever side of `pts` is strictly off-asphalt."""
    pts = [(float(p[0]), float(p[1])) for p in pts]
    chosen = None
    for side in (1, -1):
        if _strip_clear(scene, pts, side, width, box):
            chosen = side
            break
    if chosen is None:
        return False
    try:
        scene.add_sidewalk(pts, side=chosen, width=width, curb_h=curb_h, paver=paver,
                           sett_gutter=sett_gutter, curb_style="granite_de", guard_asphalt=True)
        return True
    except Exception as exc:
        print(f"  [warn] sidewalk skipped: {exc}")
        return False


def add_parked_car_safe(scene, wx, wz, yaw_deg, style="sedan", color=(190, 193, 196), box=None, polys=None, full_sculpted=False):
    rad = math.radians(float(yaw_deg))
    c, s = math.cos(rad), math.sin(rad)
    hl = 2.55
    hw = 1.10
    corners = []
    for u in (-hl, hl):
        for v in (-hw, hw):
            px = wx + u * c - v * s
            pz = wz - (u * s + v * c)
            if box is not None and not (box[0] + 1.0 <= px <= box[1] - 1.0 and box[2] + 1.0 <= pz <= box[3] - 1.0):
                return False
            corners.append((px, pz))
    x0 = min(p[0] for p in corners); x1 = max(p[0] for p in corners)
    z0 = min(p[1] for p in corners); z1 = max(p[1] for p in corners)
    for u in (-2.35, -1.15, 0.0, 1.15, 2.35):
        for v in (-0.95, 0.0, 0.95):
            px = wx + u * c - v * s
            pz = wz - (u * s + v * c)
            if not clear_of_asphalt(scene, px, pz, pad=0.18):
                return False
            if polys and point_near_polys(px, pz, polys, margin=0.9):
                return False
    ys = []
    for ix in range(5):
        for iz in range(5):
            sx = x0 + (x1 - x0) * ix / 4.0
            sz = z0 + (z1 - z0) * iz / 4.0
            ys.append(float(scene.fsb.surface_y(sx, sz, mode="max_ground")))
    if (max(ys) - min(ys)) > 0.035:
        return False
    gy_center = float(scene.ground_y(wx, wz))
    try:
        if full_sculpted:
            mk_props.add_parked_car(scene, (wx, wz), yaw=float(yaw_deg), style=style, color=color, base_y_override=gy_center)
        else:
            add_lean_car(scene, wx, wz, yaw_deg=yaw_deg, style=style, color=color, base_y_override=gy_center)
        return True
    except Exception as exc:
        print(f"  [warn] parked car skipped: {exc}")
        return False


def add_sculpted_car_safe(scene, wx, wz, yaw_deg, style="sedan", color=(190, 193, 196), box=None, polys=None, base_y_override=None):
    """Full-detail mapkit sculpted parked car (~1100 verts, recessed arches, mirrors, pillars) at verified flat SV foreground spot."""
    rad = math.radians(float(yaw_deg))
    c, s = math.cos(rad), math.sin(rad)
    hl, hw = 2.45, 1.08
    corners = []
    for u in (-hl, hl):
        for v in (-hw, hw):
            px = wx + u * c - v * s
            pz = wz - (u * s + v * c)
            if box is not None and not (box[0] + 1.2 <= px <= box[1] - 1.2 and box[2] + 1.2 <= pz <= box[3] - 1.2):
                return False
            corners.append((px, pz))
    for u in (-2.2, -1.1, 0.0, 1.1, 2.2):
        for v in (-0.9, 0.0, 0.9):
            px = wx + u * c - v * s
            pz = wz - (u * s + v * c)
            if not clear_of_asphalt(scene, px, pz, pad=0.20):
                return False
            if polys and point_near_polys(px, pz, polys, margin=1.1):
                return False
    x0 = min(p[0] for p in corners); x1 = max(p[0] for p in corners)
    z0 = min(p[1] for p in corners); z1 = max(p[1] for p in corners)
    ys = [float(scene.fsb.surface_y(x0 + (x1 - x0) * ix / 4.0, z0 + (z1 - z0) * iz / 4.0, mode="max_ground"))
          for ix in range(5) for iz in range(5)]
    if base_y_override is None and (max(ys) - min(ys)) > 0.035:
        return False
    gy = float(base_y_override) if base_y_override is not None else float(scene.ground_y(wx, wz))
    try:
        mk_props.add_parked_car(scene, (wx, wz), yaw=float(yaw_deg), style=style, color=color, base_y_override=gy)
        return True
    except Exception as exc:
        print(f"  [warn] sculpted car skipped: {exc}")
        return False


def add_beam_world(scene, p0, p1, w, h, mat, uv_scale=1.5):
    """Add an oriented 3D rectangular beam between world points p0 and p1 (w x h cross-section)."""
    ax, ay, az = p0; bx, by, bz = p1
    dx, dy, dz = bx - ax, by - ay, bz - az
    L = math.sqrt(dx * dx + dy * dy + dz * dz)
    if L < 1e-4:
        return
    tx, ty, tz = dx / L, dy / L, dz / L
    # side vector = cross(t, up(0,1,0)) -> horizontal perpendicular
    sx, sy, sz = -tz, 0.0, tx
    sl = math.hypot(sx, sz) or 1.0
    sx, sz = sx / sl, sz / sl
    # up2 = cross(side, t)
    ux = sy * tz - sz * ty
    uy = sz * tx - sx * tz
    uz = sx * ty - sy * tx
    hw, hh = w * 0.5, h * 0.5
    def corners(x, y, z):
        return [
            (x - sx * hw - ux * hh, y - sy * hw - uy * hh, z - sz * hw - uz * hh),
            (x + sx * hw - ux * hh, y + sy * hw - uy * hh, z + sz * hw - uz * hh),
            (x + sx * hw + ux * hh, y + sy * hw + uy * hh, z + sz * hw + uz * hh),
            (x - sx * hw + ux * hh, y - sy * hw + uy * hh, z - sz * hw + uz * hh),
        ]
    c0 = corners(ax, ay, az)
    c1 = corners(bx, by, bz)
    ctr = (0.5 * (ax + bx), 0.5 * (ay + by), 0.5 * (az + bz))
    # 4 side faces + 2 end caps (oriented outward via expected_n)
    for k in range(4):
        kn = (k + 1) % 4
        q = (c0[k], c1[k], c1[kn], c0[kn])
        qc = (0.25 * sum(p[0] for p in q), 0.25 * sum(p[1] for p in q), 0.25 * sum(p[2] for p in q))
        en = (qc[0] - ctr[0], qc[1] - ctr[1], qc[2] - ctr[2])
        add_quad_world(scene, q[0], q[1], q[2], q[3], mat, uv_scale=uv_scale, expected_n=en)
    add_quad_world(scene, c0[0], c0[1], c0[2], c0[3], mat, uv_scale=uv_scale, expected_n=(-tx, -ty, -tz))
    add_quad_world(scene, c1[0], c1[1], c1[2], c1[3], mat, uv_scale=uv_scale, expected_n=(tx, ty, tz))


def add_a7_footbridge(scene):
    """German steel truss / tied-arch pedestrian footbridge spanning the A7 corridor at z=-3920.
    Deck bottom sits >= road_y + 5.45 m (no road hits); piers and stairs strictly off-asphalt.
    Upgraded Cycle 3: green steel tied-arch truss superstructure, anti-climb parapet fencing,
    stair stringers with galvanized handrails, and blue StVO pedestrian/cycle crossing signs."""
    z0, z1 = -3921.45, -3918.55  # 2.9 m wide deck
    x_w0, x_w1 = 7088.0, 7128.0
    y_deck_bot = 147.12
    y_deck_top = 147.46
    # Deck slab (top + bottom + side beams)
    add_quad_world(scene, (x_w0, y_deck_top, z0), (x_w1, y_deck_top, z0),
                   (x_w1, y_deck_top, z1), (x_w0, y_deck_top, z1),
                   "ConcreteLightDE", uv_scale=2.5, expected_n=(0, 1, 0))
    add_quad_world(scene, (x_w0, y_deck_bot, z0), (x_w0, y_deck_bot, z1),
                   (x_w1, y_deck_bot, z1), (x_w1, y_deck_bot, z0),
                   "ConcreteLightDE", uv_scale=2.5, expected_n=(0, -1, 0))
    for zz, nz in ((z0, -1), (z1, 1)):
        add_quad_world(scene, (x_w0, y_deck_bot, zz), (x_w1, y_deck_bot, zz),
                       (x_w1, y_deck_top, zz), (x_w0, y_deck_top, zz),
                       "BridgeGreenSteelDE", uv_scale=2.5, expected_n=(0, 0, nz))
        # Green steel edge girder flange (proud I-beam look)
        add_box_world(scene, x_w0, x_w1, y_deck_bot - 0.12, y_deck_bot + 0.08, zz - 0.08, zz + 0.08,
                      "BridgeGreenSteelDE", 2.0, skip_bottom=True)
    add_quad_world(scene, (x_w0, y_deck_bot, z0), (x_w0, y_deck_bot, z1),
                   (x_w0, y_deck_top, z1), (x_w0, y_deck_top, z0),
                   "BridgeGreenSteelDE", uv_scale=2.5, expected_n=(-1, 0, 0))
    add_quad_world(scene, (x_w1, y_deck_bot, z1), (x_w1, y_deck_bot, z0),
                   (x_w1, y_deck_top, z0), (x_w1, y_deck_top, z1),
                   "BridgeGreenSteelDE", uv_scale=2.5, expected_n=(1, 0, 0))

    # ---- Tied-arch green steel truss superstructure (x 7091..7125) ----
    xa0, xa1 = 7091.0, 7125.5
    arch_base_off = 1.25      # above deck top at springing points
    arch_rise = 2.45
    n_arch = 10
    arch_pts = []
    for k in range(n_arch + 1):
        t = k / float(n_arch)
        xx = xa0 + (xa1 - xa0) * t
        yy = y_deck_top + arch_base_off + arch_rise * math.sin(math.pi * t)
        arch_pts.append((xx, yy))
    # Two truss planes at z0+0.16 and z1-0.16
    for zz in (z0 + 0.16, z1 - 0.16):
        # Bottom chord along deck edge
        add_beam_world(scene, (xa0 - 0.8, y_deck_top + 0.24, zz), (xa1 + 0.8, y_deck_top + 0.24, zz),
                       0.22, 0.26, "BridgeGreenSteelDE")
        # Curved top chord arch
        for k in range(n_arch):
            ax, ay = arch_pts[k]
            bx, by = arch_pts[k + 1]
            add_beam_world(scene, (ax, ay, zz), (bx, by, zz), 0.20, 0.24, "BridgeGreenSteelDE")
        # Vertical hangers + diagonal web members
        for k in range(1, n_arch):
            ax, ay = arch_pts[k]
            add_beam_world(scene, (ax, y_deck_top + 0.24, zz), (ax, ay, zz), 0.12, 0.12, "BridgeGreenSteelDE")
            if k % 2 == 1 and k < n_arch - 1:
                bx, by = arch_pts[k + 1]
                add_beam_world(scene, (ax, y_deck_top + 0.24, zz), (bx, by, zz), 0.10, 0.10, "BridgeGreenSteelDE")
            elif k % 2 == 0 and k > 1:
                px, py = arch_pts[k - 1]
                add_beam_world(scene, (ax, y_deck_top + 0.24, zz), (px, py, zz), 0.10, 0.10, "BridgeGreenSteelDE")
        # Springing portal posts at ends
        for ex, ey in ((arch_pts[0][0], arch_pts[0][1]), (arch_pts[-1][0], arch_pts[-1][1])):
            add_beam_world(scene, (ex, y_deck_top, zz), (ex, ey, zz), 0.24, 0.24, "BridgeGreenSteelDE")
    # Cross beams / top lateral bracing between truss planes
    for k in range(0, n_arch + 1, 2):
        ax, ay = arch_pts[k]
        add_beam_world(scene, (ax, ay, z0 + 0.16), (ax, ay, z1 - 0.16), 0.16, 0.18, "BridgeGreenSteelDE")
    for k in range(0, n_arch, 2):
        ax, ay = arch_pts[k]
        bx, by = arch_pts[min(n_arch, k + 2)]
        add_beam_world(scene, (ax, ay, z0 + 0.16), (bx, by, z1 - 0.16), 0.08, 0.08, "BridgeGreenSteelDE")
        add_beam_world(scene, (ax, ay, z1 - 0.16), (bx, by, z0 + 0.16), 0.08, 0.08, "BridgeGreenSteelDE")
    # Bridge portal name/crossing plate at east entrance (facing road)
    add_fascia_sign(scene, x_w1 + 0.10, y_deck_top + 2.95, 0.5 * (z0 + z1), 1.0, 0.0, 2.15, 0.52, "SignPedBridgeDE", depth=0.10)

    # ---- Deck parapet guardrails + tall anti-climb mesh over A7 ----
    n_rail = 16
    for zz, nz_r in ((z0 + 0.10, -1), (z1 - 0.10, 1)):
        # Main guardrail posts & horizontal rails (0..1.15 m above deck)
        for xx in (x_w0 + 0.4, 7094.0, 7100.0, 7106.0, 7112.0, 7118.0, 7124.0, x_w1 - 0.4):
            add_box_world(scene, xx - 0.055, xx + 0.055, y_deck_top, y_deck_top + 2.25,
                          zz - 0.055, zz + 0.055, "GalvSteelDE", 1.5, skip_bottom=True)
        for ry in (0.52, 1.05):
            add_box_world(scene, x_w0, x_w1, y_deck_top + ry, y_deck_top + ry + 0.07,
                          zz - 0.045, zz + 0.045, "GalvSteelDE", 1.5, skip_bottom=True)
        # Upper anti-climb rails (over full bridge, taller over the motorway deck span)
        for ry in (1.55, 2.15, 2.26):
            add_box_world(scene, x_w0 + 2.0, x_w1 - 2.0, y_deck_top + ry, y_deck_top + ry + 0.06,
                          zz - 0.04, zz + 0.04, "GalvSteelDE", 1.5, skip_bottom=True)
        # Fine vertical pickets between deck rail and top anti-climb rail
        n_pick = 62
        for k in range(n_pick):
            xx = x_w0 + 0.55 + (x_w1 - x_w0 - 1.10) * k / float(n_pick - 1)
            add_box_world(scene, xx - 0.016, xx + 0.016, y_deck_top + 0.10, y_deck_top + 2.22,
                          zz - 0.022, zz + 0.022, "GalvSteelDE", 1.5, skip_bottom=True)
        # Angled anti-climb outrigger over A7 span
        for xx in (7096.0, 7103.0, 7110.0, 7117.0, 7124.0):
            add_beam_world(scene, (xx, y_deck_top + 2.26, zz), (xx, y_deck_top + 2.55, zz + nz_r * 0.38),
                           0.07, 0.07, "GalvSteelDE")
        add_box_world(scene, 7095.0, 7125.0, y_deck_top + 2.52, y_deck_top + 2.60,
                      zz + nz_r * 0.30 - 0.035, zz + nz_r * 0.30 + 0.035, "GalvSteelDE", 1.5, skip_bottom=True)

    # ---- Support piers off asphalt at x=7090 and x=7124 ----
    for px in (7090.0, 7124.5):
        gy = max(surface_max_ground(scene, px, zz) for zz in (z0, (z0 + z1) * 0.5, z1))
        add_box_world(scene, px - 0.75, px + 0.75, gy - 0.8, y_deck_bot + 0.05, z0 + 0.15, z1 - 0.15,
                      "ConcreteLightDE", 2.5, skip_bottom=False)
        add_box_world(scene, px - 1.05, px + 1.05, gy - 0.8, gy + 0.42, z0 - 0.25, z1 + 0.25,
                      "plinth_dark_de", 2.5, skip_bottom=False)
        # Green steel bearing shoe on pier head
        add_box_world(scene, px - 0.90, px + 0.90, y_deck_bot - 0.10, y_deck_bot + 0.14, z0 + 0.02, z1 - 0.02,
                      "BridgeGreenSteelDE", 2.0, skip_bottom=True)

    # ---- West & East stair flights with stringers + galvanized handrails ----
    def add_stair_flight(x_low, x_high, side):
        gx_low = max(surface_max_ground(scene, x_low, zz) for zz in (z0 + 0.3, z1 - 0.3))
        gx_high = max(surface_max_ground(scene, x_high, zz) for zz in (z0 + 0.3, z1 - 0.3))
        for k in range(9):
            t0, t1 = k / 9.0, (k + 1) / 9.0
            xa = x_low + (x_high - x_low) * t0
            xb = x_low + (x_high - x_low) * t1
            ya = gx_low + (y_deck_top - gx_low) * t0
            yb = gx_low + (y_deck_top - gx_low) * t1
            if not clear_of_asphalt(scene, (xa + xb) * 0.5, (z0 + z1) * 0.5, pad=0.2):
                continue
            add_box_world(scene, min(xa, xb), max(xa, xb), gx_low - 0.9, max(ya, yb), z0 + 0.25, z1 - 0.25,
                          "ConcreteLightDE", 2.5, skip_bottom=False)
            # Green steel tread nosing strip
            add_box_world(scene, min(xa, xb), max(xa, xb), max(ya, yb) - 0.04, max(ya, yb) + 0.015,
                          z0 + 0.25, z1 - 0.25, "BridgeGreenSteelDE", 2.0, skip_bottom=True)
        # Sloped side stringers + handrails
        for zz in (z0 + 0.10, z1 - 0.10):
            add_beam_world(scene, (x_low, gx_low - 0.35, zz), (x_high, gx_high + 0.10, zz), 0.16, 0.30, "BridgeGreenSteelDE")
            # Handrail top + mid rail + posts
            add_beam_world(scene, (x_low, gx_low + 1.02, zz), (x_high, gx_high + 1.16, zz), 0.07, 0.07, "GalvSteelDE")
            add_beam_world(scene, (x_low, gx_low + 0.56, zz), (x_high, gx_high + 0.68, zz), 0.05, 0.05, "GalvSteelDE")
            for q in range(5):
                t = q / 4.0
                sx_ = x_low + (x_high - x_low) * t
                sy_ = gx_low + (gx_high - gx_low) * t
                add_box_world(scene, sx_ - 0.035, sx_ + 0.035, sy_ - 0.25, sy_ + (1.02 if t == 0.0 else 1.18),
                              zz - 0.035, zz + 0.035, "GalvSteelDE", 1.5, skip_bottom=True)
    add_stair_flight(7076.0, 7088.0, -1)
    add_stair_flight(7142.0, 7128.0, 1)

    # ---- Blue StVO pedestrian/cycle crossing signs at both approaches ----
    add_ped_bridge_pole_sign(scene, 7074.6, -3922.8, yaw_deg=0.0, height=2.55, size=0.66)
    add_ped_bridge_pole_sign(scene, 7144.2, -3922.6, yaw_deg=180.0, height=2.55, size=0.66)
    add_ped_bridge_pole_sign(scene, 7144.2, -3917.4, yaw_deg=180.0, height=2.40, size=0.58)


# ==============================================================================
# Sub-block assignment & building list helpers
# ==============================================================================

def _subblock_of(cx, cz):
    if cz >= SPLIT_Z_NORTH:
        if cx < SPLIT_X_N1:
            return 1
        if cx < SPLIT_X_N2:
            return 2
        return 3
    if cx < SPLIT_X_S1:
        return 4
    if cx < SPLIT_X_S2:
        return 5
    return 6


def _block_box(block_id):
    if block_id == 1:
        return (6800.0, SPLIT_X_N1, SPLIT_Z_NORTH, -3500.0)
    if block_id == 2:
        return (SPLIT_X_N1, SPLIT_X_N2, SPLIT_Z_NORTH, -3500.0)
    if block_id == 3:
        return (SPLIT_X_N2, 7600.0, SPLIT_Z_NORTH, -3500.0)
    if block_id == 4:
        return (6800.0, SPLIT_X_S1, -4250.0, SPLIT_Z_NORTH)
    if block_id == 5:
        return (SPLIT_X_S1, SPLIT_X_S2, -4250.0, SPLIT_Z_NORTH)
    return (SPLIT_X_S2, 7600.0, -4250.0, SPLIT_Z_NORTH)


def _block_masks(block_id):
    if block_id == 1:
        return [{"minX": 6800.5, "maxX": SPLIT_X_N1 - 1.0, "minZ": SPLIT_Z_NORTH + 1.0, "maxZ": -3500.5}]
    if block_id == 2:
        return [{"minX": SPLIT_X_N1 + 1.0, "maxX": SPLIT_X_N2 - 1.0, "minZ": SPLIT_Z_NORTH + 1.0, "maxZ": -3500.5}]
    if block_id == 3:
        return [{"minX": SPLIT_X_N2 + 1.0, "maxX": 7599.5, "minZ": SPLIT_Z_NORTH + 1.0, "maxZ": -3500.5}]
    if block_id == 4:
        return [{"minX": 6800.5, "maxX": SPLIT_X_S1 - 1.0, "minZ": -4249.5, "maxZ": SPLIT_Z_NORTH - 1.0}]
    if block_id == 5:
        return [{"minX": SPLIT_X_S1 + 1.0, "maxX": SPLIT_X_S2 - 1.0, "minZ": -4249.5, "maxZ": SPLIT_Z_NORTH - 1.0}]
    return [{"minX": SPLIT_X_S2 + 1.0, "maxX": 7599.5, "minZ": -4249.5, "maxZ": SPLIT_Z_NORTH - 1.0}]


def _find_bld(gt, substr):
    for b in gt["buildings"]:
        if substr in (b.get("name") or ""):
            return b
    return None


def _find_id(gt, bid):
    for b in gt["buildings"]:
        if b["id"] == bid:
            return b
    return None


def _block_polys(gt, block_id):
    return [b["polygon_world"] for b in gt["buildings"] if _subblock_of(b["cx"], b["cz"]) == block_id]


def _add_lod2_rest(scene, gt, block_id, hero_ids, rich_ids=None, recessed_map=None, rich_cfg_map=None, tri_budget=26000, min_area=13.0):
    rich_ids = rich_ids or set()
    recessed_map = recessed_map or {}
    rich_cfg_map = rich_cfg_map or {}
    blds = [b for b in gt["buildings"] if _subblock_of(b["cx"], b["cz"]) == block_id and b["id"] not in hero_ids]
    blds.sort(key=lambda b: (
        0 if b["id"] in recessed_map else (1 if b["id"] in rich_ids else 2),
        0 if b.get("name") else 1,
        -float(b.get("area_m2") or 0.0),
        -float(b.get("height_m") or 0.0),
    ))
    added = 0
    skipped = 0
    palette = WALL_MATS_NORTH if block_id <= 3 else WALL_MATS_SOUTH
    for idx, b in enumerate(blds):
        if scene.mesh.triangle_count() >= tri_budget and b["id"] not in rich_ids and b["id"] not in recessed_map:
            skipped += 1
            continue
        area = float(b.get("area_m2") or 0.0)
        if b["id"] in recessed_map:
            kw = dict(recessed_map[b["id"]])
            rr_idx = kw.pop("idx", idx)
            bh = build_recessed_residential(scene, b, rr_idx, block_id, **kw)
        elif b["id"] in rich_ids:
            bh = build_compact_residential(scene, b, idx, block_id, cfg=rich_cfg_map.get(b["id"]))
        elif area < min_area:
            bh = build_tiny_hut(scene, b, idx, block_id)
        else:
            bh = build_fast_lod2_building(scene, b, idx, block_id, block_palette=palette)
        if bh is not None:
            added += 1
        else:
            # Fallback for fragmented/overlapped LoD2 footprints: compact reduced wing inside clear core
            bh2 = None
            if b["id"] == "Building_DEHE06180000tREi":
                bh2 = add_reduced_shed_at(scene, (7332.6, 7340.6, -3579.2, -3576.0), height_m=8.8,
                                          name="ks041_haus_der_bildung_wing", wall_mat="CommercialPanelWhiteDE",
                                          roof="flat", floors=2)
            elif b["id"] == "Building_DEHE06180001j7Hs":
                bh2 = add_reduced_shed_at(scene, (7014.8, 7019.2, -4116.2, -4112.8), height_m=6.4,
                                          name="ks041_b4_infill_shed", wall_mat="plaster_warm_de",
                                          roof="gable", floors=1)
            if bh2 is not None:
                added += 1
            else:
                skipped += 1
    print(f"  [block {block_id}] building coverage added={added} skipped={skipped} tris={scene.mesh.triangle_count()}")
    return added


def scatter_trees(scene, count, box, seed, species=("linden", "oak", "birch"), min_sep=9.0, bld_centers=None, polys=None):
    rng = random.Random(seed)
    placed = []
    x0, x1, z0, z1 = box
    attempts = 0
    bld_centers = bld_centers or []
    existing_trees = [(float(t.get("x", 0.0)), float(t.get("z", 0.0))) for t in getattr(scene, "tree_instances", [])]
    while len(placed) < count and attempts < count * 160:
        attempts += 1
        tx = rng.uniform(x0 + 4.0, x1 - 4.0)
        tz = rng.uniform(z0 + 4.0, z1 - 4.0)
        if not clear_of_asphalt(scene, tx, tz, pad=2.0):
            continue
        if any(math.hypot(tx - cx, tz - cz) < r + 2.5 for cx, cz, r in bld_centers):
            continue
        if polys and point_near_polys(tx, tz, polys, margin=2.4):
            continue
        if any(math.hypot(tx - px, tz - pz) < max(min_sep, 7.5) for px, pz in placed):
            continue
        if any(math.hypot(tx - ex, tz - ez) < 7.5 for ex, ez in existing_trees):
            continue
        sp = species[len(placed) % len(species)]
        sc = round(rng.uniform(0.84, 1.08), 2)
        yaw = round(rng.uniform(0.0, 360.0), 1)
        res = add_tree_safe(scene, tx, tz, species=sp, scale=sc, yaw_deg=yaw, box=box, polys=polys, with_pit=(len(placed) % 3 == 0))
        if res is not None:
            placed.append(res)
    return placed


def _block_building_centers(gt, block_id):
    out = []
    for b in gt["buildings"]:
        if _subblock_of(b["cx"], b["cz"]) != block_id:
            continue
        xs = [p[0] for p in b["polygon_world"]]; zs = [p[1] for p in b["polygon_world"]]
        r = 0.5 * max(max(xs) - min(xs), max(zs) - min(zs))
        out.append((b["cx"], b["cz"], r))
    return out


# ==============================================================================
# Block 1: NW Falderbaum West (x 6800..7085, z -3885..-3500)
# ==============================================================================

def build_block_1(gt, tiles):
    scene = MapScene(GLB_B1, tiles=tiles, anchor_xz=(6942.5, -3692.5), radius=520.0, cell_size=8.0)
    register_custom_materials(scene)
    box = _block_box(1)
    polys = _block_polys(gt, 1)
    hero_ids = set()

    b_speck = _find_bld(gt, "Moebel Speck")
    if b_speck:
        hero_ids.add(b_speck["id"])
        add_hero_commercial(scene, "ks041_moebel_speck", b_speck["polygon_world"], height_m=max(8.0, b_speck["height_m"] - 1.4),
                            wall_mat="CommercialPanelWhiteDE", glass_mat="CommercialGlassBlueDE",
                            trim_mat="IndustrialPanelAnthraciteDE", roof_mat="concrete_conc",
                            sign_mat="SignSpeckDE", canopy_side=0, bands=2, roof_seed=11)

    b_hans = _find_bld(gt, "Hansmann")
    if b_hans:
        hero_ids.add(b_hans["id"])
        add_hero_commercial(scene, "ks041_hansmann", b_hans["polygon_world"], height_m=b_hans["height_m"],
                            wall_mat="IndustrialPanelGreyDE", glass_mat="CommercialGlassBlueDE",
                            trim_mat="CommercialPanelWhiteDE", roof_mat="concrete_conc",
                            sign_mat="SignHansmannDE", canopy_side=0, bands=2, roof_seed=12)

    b_lehr = _find_bld(gt, "Lehrbaustelle")
    if b_lehr:
        hero_ids.add(b_lehr["id"])
        add_hero_commercial(scene, "ks041_lehrbaustelle", b_lehr["polygon_world"], height_m=b_lehr["height_m"],
                            wall_mat="IndustrialPanelGreyDE", glass_mat="CommercialGlassBlueDE",
                            trim_mat="IndustrialPanelAnthraciteDE", roof_mat="roof_metal_de",
                            sign_mat="SignLehrbauDE", canopy_side=0, bands=2, roof_seed=13)

    # Long smooth sidewalks along Falderbaumstrasse (verified smooth spans, 1m densified)
    add_sidewalk_verified(scene, [(7052.0, -3749.0), (7000.0, -3760.5), (6969.0, -3767.0), (6905.0, -3781.0), (6850.0, -3792.0)], side=-1, width=1.9, curb_h=0.11)
    add_sidewalk_verified(scene, [(7051.0, -3634.0), (7056.0, -3653.0), (7064.0, -3671.0), (7074.0, -3682.0)], side=1, width=1.9, curb_h=0.11)

    # Street lamps
    for lx, lz in [(7060.0, -3544.0), (7058.0, -3636.0), (7090.0, -3736.0), (7016.0, -3780.0),
                   (6864.0, -3806.0), (7160.0, -3596.0), (6960.0, -3755.0), (6900.0, -3770.0)]:
        add_custom_streetlamp(scene, lx, lz, height=7.8, box=box)

    # Zebra + StVO signs
    add_rm_zebra(scene, (7074.0, -3752.0), (7098.0, -3744.0), width=3.0)
    for sx, sz, yaw, code in [(7070.0, -3748.0, 20.0, "Z205"), (7096.0, -3756.0, 200.0, "Z205"),
                              (7018.0, -3552.0, 180.0, "Z274-30"), (7084.0, -3712.0, 270.0, "Z274-30")]:
        add_custom_stvo_sign(scene, sx, sz, yaw_deg=yaw, code=code)

    # Block 1 tiny garden/side sheds (<13 m2): compact shells (fallback to 2x2.2m infill hut at footprint centroid)
    b_tiny = _find_id(gt, "Building_DEHE06180001fEL4")
    if b_tiny:
        # tiny 2.2 m2 garden shed south of Moebel Speck in narrow yard
        cx_t, cz_t = b_tiny["cx"], b_tiny["cz"]
        if build_tiny_hut(scene, b_tiny, 901, 1) is None:
            add_reduced_shed_at(scene, (cx_t - 0.75, cx_t + 0.75, cz_t - 0.85, cz_t + 0.85), height_m=2.9,
                                name="ks041_b1_tiny_infill")

    # Street furniture: compact recycling bank, post box, drop-posts, planters & compact benches
    for bx, bz, yaw in [(6802.0, -3690.0, 25.0), (6998.0, -3654.0, 15.0), (6968.0, -3762.0, 8.0)]:
        add_furn_safe(scene, "add_german_park_bench", bx, bz, pad=1.2, yaw_deg=yaw, length=1.80)
    for px, pz in [(6812.0, -3696.0), (7002.0, -3650.0), (7028.0, -3582.0)]:
        add_furn_safe(scene, "add_hex_concrete_planter", px, pz, pad=1.4, yaw_deg=0.0, with_shrub=True, seed=int(px + abs(pz)))
    for bx, bz in [(6808.0, -3712.0), (6808.0, -3724.0), (6808.0, -3736.0), (7004.0, -3666.0)]:
        add_furn_safe(scene, "add_stvo_bollard", bx, bz, pad=0.8, yaw_deg=0.0, style="drop_post")
    add_glass_recycling_bank_safe(scene, 6804.0, -3662.0, yaw_deg=0.0)
    add_furn_safe(scene, "add_deutsche_post_box", 7006.0, -3660.0, pad=1.2, yaw_deg=180.0)
    add_bike_rack(scene, 6992.0, -3658.0, yaw_deg=0.0, n_hoops=3)
    add_bike_rack(scene, 6830.0, -3684.0, yaw_deg=90.0, n_hoops=3)

    # Hedges (compact alpha-MASK leaf cards)
    add_hedge_leaf_only(scene, [(6848.0, -3680.0), (6872.0, -3672.0), (6898.0, -3668.0)], height=1.15, width=0.80, seed=411)
    add_hedge_leaf_only(scene, [(6998.0, -3600.0), (7022.0, -3606.0)], height=1.05, width=0.76, seed=412)
    add_hedge_leaf_only(scene, [(6912.0, -3828.0), (6938.0, -3824.0)], height=1.08, width=0.76, seed=413)
    # Loading-dock / yard delivery bay accent (parking bay with 2 compact lean vans off Falderbaumstrasse)
    add_parking_bay_with_cars(scene, (6860.0, -3772.0), (6894.0, -3765.5), bays=3, depth=2.5,
                              occupied=[0, 2], box=box, seed=71)

    # Cycle 4: sculpted commercial service vans at verified flat clear yard spots
    for vx, vz, vyaw, vst, vcol, vsc in [
        (6838.0, -3807.0, -75.0, "van", (230, 232, 234), True),
        (6878.0, -3597.0, -75.0, "van", (62, 108, 178), True),
        (6906.0, -3851.0, -75.0, "wagon", (196, 199, 202), False),
    ]:
        add_parked_car_safe(scene, vx, vz, vyaw, style=vst, color=vcol, box=box, polys=polys, full_sculpted=vsc)

    # Falderbaum street-tree row with Baumscheiben
    for i, (tx, tz) in enumerate([(6969.9, -3762.1), (6991.5, -3757.9), (7013.1, -3753.7), (7034.7, -3749.5), (7045.5, -3747.4)]):
        add_tree_safe(scene, tx, tz, species="linden" if i % 2 == 0 else "oak", scale=0.92, yaw_deg=35.0 + i * 47,
                      box=box, polys=polys, with_pit=True)

    _add_lod2_rest(scene, gt, 1, hero_ids, tri_budget=60000, min_area=13.0)
    scatter_trees(scene, 13, box, seed=4101, bld_centers=_block_building_centers(gt, 1), polys=polys, min_sep=9.5)

    glb_path = os.path.join(LANDMARKS_DIR, f"{GLB_B1}.glb")
    ok, rep = scene.build_and_verify(glb_path, max_mib=2.14, raise_on_fail=False)
    print(f"[{GLB_B1}] ok={ok} size={rep.get('size_mib')} tris={rep.get('triangles') or rep.get('tris')} road_hits={rep.get('road_hits')} lev={rep.get('max_levitation')} trees={len(rep.get('tree_instances') or [])}")
    return {"scene": scene, "id": GLB_B1, "name": "KS-041 NW Falderbaum West - Moebel Speck, Hansmann, Lehrbaustelle", "glb": glb_path, "report": rep, "extra_masks": _block_masks(1)}


# ==============================================================================
# Block 2: N-Center Falderbaum Mid (x 7085..7360, z -3885..-3500)
# ==============================================================================

def build_block_2(gt, tiles):
    scene = MapScene(GLB_B2, tiles=tiles, anchor_xz=(7222.5, -3692.5), radius=520.0, cell_size=8.0)
    register_custom_materials(scene)
    box = _block_box(2)
    polys = _block_polys(gt, 2)
    hero_ids = set()

    b_gls = _find_id(gt, "Building_DEHE06180000tRDF")
    if b_gls and _subblock_of(b_gls["cx"], b_gls["cz"]) == 2:
        hero_ids.add(b_gls["id"])
        add_hero_commercial(scene, "ks041_gls_logistik", b_gls["polygon_world"], height_m=b_gls["height_m"],
                            wall_mat="IndustrialPanelGreyDE", glass_mat="CommercialGlassBlueDE",
                            trim_mat="IndustrialPanelAnthraciteDE", roof_mat="roof_metal_de",
                            sign_mat="SignGLSDE", canopy_side=0, bands=3, wide_doors=True, roof_seed=21)

    b_auto = _find_id(gt, "Building_DEHE06180000tRF0")
    if b_auto:
        hero_ids.add(b_auto["id"])
        add_hero_commercial(scene, "ks041_autohaus_intex", b_auto["polygon_world"], height_m=b_auto["height_m"],
                            wall_mat="CommercialPanelWhiteDE", glass_mat="CommercialGlassBlueDE",
                            trim_mat="IndustrialPanelAnthraciteDE", roof_mat="concrete_conc",
                            sign_mat="SignAutohausDE", canopy_side=0, bands=2, wide_doors=True, roof_seed=22)

    # Gobietstrasse & Falderbaumstrasse smooth sidewalks (verified smooth spans)
    # Cycle 5 budget reclaim: sett_gutter=0 removes 164 KiB cobble_cool_de PBR maps from B2
    add_sidewalk_verified(scene, [(7182.1, -3682.6), (7221.3, -3674.5)], side=1, width=1.9, curb_h=0.11, sett_gutter=0.0)
    add_sidewalk_verified(scene, [(7089.9, -3824.3), (7086.2, -3784.5)], side=1, width=1.8, curb_h=0.11, sett_gutter=0.0)

    # Shelter + pylon at Falderbaumstrasse stop (already at corner x=7175..7150; keep inside B2)
    add_custom_glass_shelter(scene, 7175.0, -3677.5, yaw_deg=65.0, bays=2)
    add_custom_glass_shelter(scene, 7150.0, -3702.5, yaw_deg=245.0, bays=2)
    add_furn_safe(scene, "add_nvv_stop_pylon", 7179.5, -3678.5, pad=1.2, yaw_deg=0.0)
    add_furn_safe(scene, "add_nvv_stop_pylon", 7146.5, -3702.0, pad=1.2, yaw_deg=180.0)
    for sx, sz, yaw, code in [(7171.0, -3676.0, 65.0, "H"), (7154.0, -3703.0, 245.0, "H"),
                              (7156.0, -3685.0, 200.0, "Z205")]:
        add_custom_stvo_sign(scene, sx, sz, yaw_deg=yaw, code=code)
    add_rm_zebra(scene, (7156.0, -3685.0), (7170.0, -3696.0), width=3.0)

    for lx, lz in [(7180.0, -3670.0), (7144.0, -3708.0), (7278.0, -3668.0), (7316.0, -3660.0),
                   (7120.0, -3798.0), (7230.0, -3560.0)]:
        add_custom_streetlamp(scene, lx, lz, height=8.0, box=box)

    for bx, bz, yaw in [(7182.0, -3672.0, 65.0), (7146.0, -3708.0, 245.0)]:
        add_furn_safe(scene, "add_german_park_bench", bx, bz, pad=1.2, yaw_deg=yaw, length=1.80)
    for px, pz in [(7186.0, -3668.0), (7140.0, -3712.0)]:
        add_furn_safe(scene, "add_hex_concrete_planter", px, pz, pad=1.4, yaw_deg=0.0, with_shrub=True, seed=int(px + abs(pz)))
    for bx, bz in [(7164.0, -3674.0), (7142.0, -3692.0)]:
        add_furn_safe(scene, "add_stvo_bollard", bx, bz, pad=0.8, yaw_deg=0.0, style="drop_post")

    # Hedges + street trees (compact alpha-MASK leaf cards)
    add_hedge_leaf_only(scene, [(7285.0, -3590.0), (7315.0, -3594.0), (7345.0, -3588.0)], height=1.10, width=0.78, seed=421)
    add_hedge_leaf_only(scene, [(7115.0, -3812.0), (7145.0, -3808.0)], height=1.08, width=0.76, seed=422)
    add_bike_rack(scene, 7184.0, -3670.0, yaw_deg=65.0, n_hoops=3)
    add_glass_recycling_bank_safe(scene, 7266.0, -3672.5, yaw_deg=0.0)
    for i, (tx, tz) in enumerate([(7236.8, -3673.0), (7269.1, -3666.1), (7312.1, -3656.9), (7344.4, -3649.9),
                                  (7205.0, -3656.0), (7255.0, -3610.0)]):
        add_tree_safe(scene, tx, tz, species="linden" if i % 2 == 0 else "oak", scale=0.92, yaw_deg=20.0 + i * 53,
                      box=box, polys=polys, with_pit=True)

    # Cycle 4: B2 clear-yard sculpted commercial service vans + staff cars (verified flat spots)
    for vx, vz, vyaw, vst, vcol, vsc in [
        (7093.0, -3627.0, -75.0, "van", (226, 228, 230), True),
        (7113.0, -3647.0, -75.0, "wagon", (44, 86, 142), True),
        (7103.0, -3707.0, -75.0, "van", (86, 88, 92), False),
        (7131.0, -3707.0, -75.0, "sedan", (192, 195, 198), True),
        (7113.0, -3827.0, -75.0, "van", (210, 212, 214), False),
    ]:
        add_parked_car_safe(scene, vx, vz, vyaw, style=vst, color=vcol, box=box, polys=polys, full_sculpted=vsc)

    _add_lod2_rest(scene, gt, 2, hero_ids, tri_budget=24000, min_area=13.0)
    scatter_trees(scene, 11, box, seed=4102, bld_centers=_block_building_centers(gt, 2), polys=polys, min_sep=9.5)

    glb_path = os.path.join(LANDMARKS_DIR, f"{GLB_B2}.glb")
    ok, rep = scene.build_and_verify(glb_path, max_mib=2.14, raise_on_fail=False)
    print(f"[{GLB_B2}] ok={ok} size={rep.get('size_mib')} tris={rep.get('triangles') or rep.get('tris')} road_hits={rep.get('road_hits')} lev={rep.get('max_levitation')} trees={len(rep.get('tree_instances') or [])}")
    return {"scene": scene, "id": GLB_B2, "name": "KS-041 N-Center Falderbaum Mid - GLS Logistik, Autohaus Intex", "glb": glb_path, "report": rep, "extra_masks": _block_masks(2)}


# ==============================================================================
# Block 3: NE Waldau Bildung, 21.2m Tower, Vinylit, DRK, Fitness-Center, IHK
# ==============================================================================

def build_block_3(gt, tiles):
    scene = MapScene(GLB_B3, tiles=tiles, anchor_xz=(7480.0, -3692.5), radius=520.0, cell_size=8.0)
    register_custom_materials(scene)
    box = _block_box(3)
    polys = _block_polys(gt, 3)
    hero_ids = set()

    b_bild = _find_id(gt, "Building_DEHE06180000tREe")
    if b_bild:
        hero_ids.add(b_bild["id"])
        add_hero_commercial(scene, "ks041_haus_der_bildung", b_bild["polygon_world"], height_m=b_bild["height_m"],
                            wall_mat="CommercialPanelWhiteDE", glass_mat="CommercialGlassBlueDE",
                            trim_mat="IndustrialPanelAnthraciteDE", roof_mat="concrete_conc",
                            sign_mat="SignBildungDE", canopy_side=0, bands=3, roof_seed=31)
    # Banner annex of Haus der Bildung
    b_annex = _find_id(gt, "Building_DEHE06180000tREj")
    if b_annex:
        hero_ids.add(b_annex["id"])
        add_hero_commercial(scene, "ks041_haus_der_bildung_annex", b_annex["polygon_world"], height_m=b_annex["height_m"],
                            wall_mat="CommercialPanelWhiteDE", glass_mat="CommercialGlassBlueDE",
                            trim_mat="IndustrialPanelAnthraciteDE", roof_mat="concrete_conc",
                            sign_mat=None, canopy_side=-1, bands=2)

    b_ro5 = _find_id(gt, "Building_DEHE06180000tRo5")
    if b_ro5:
        hero_ids.add(b_ro5["id"])
        add_hero_commercial(scene, "ks041_tower_21m", b_ro5["polygon_world"], height_m=b_ro5["height_m"],
                            wall_mat="CommercialPanelWhiteDE", glass_mat="CommercialGlassBlueDE",
                            trim_mat="IndustrialPanelAnthraciteDE", roof_mat="roof_metal_de",
                            sign_mat="SignWaldauParkDE", canopy_side=0, bands=4, roof_seed=32)

    b_vin = _find_bld(gt, "Vinylit")
    if b_vin and _subblock_of(b_vin["cx"], b_vin["cz"]) == 3:
        hero_ids.add(b_vin["id"])
        add_hero_commercial(scene, "ks041_vinylit_fassaden", b_vin["polygon_world"], height_m=b_vin["height_m"],
                            wall_mat="IndustrialPanelAnthraciteDE", glass_mat="CommercialGlassBlueDE",
                            trim_mat="CommercialPanelWhiteDE", roof_mat="concrete_conc",
                            sign_mat="SignVinylitDE", canopy_side=0, bands=2, roof_seed=33)

    b_drk1 = _find_bld(gt, "ELAN")
    if b_drk1 and _subblock_of(b_drk1["cx"], b_drk1["cz"]) == 3:
        hero_ids.add(b_drk1["id"])
        add_hero_commercial(scene, "ks041_drk_elan", b_drk1["polygon_world"], height_m=b_drk1["height_m"],
                            wall_mat="CommercialPanelWhiteDE", glass_mat="CommercialGlassBlueDE",
                            trim_mat="DRKRedDE", roof_mat="concrete_conc",
                            sign_mat="SignDRKDE", canopy_side=0, bands=2, wide_doors=True, roof_seed=34)

    b_drk2 = _find_bld(gt, "Fahrzeughalle")
    if b_drk2 and _subblock_of(b_drk2["cx"], b_drk2["cz"]) == 3:
        hero_ids.add(b_drk2["id"])
        add_hero_commercial(scene, "ks041_drk_fahrzeughalle", b_drk2["polygon_world"], height_m=b_drk2["height_m"],
                            wall_mat="CommercialPanelWhiteDE", glass_mat="CommercialGlassBlueDE",
                            trim_mat="DRKRedDE", roof_mat="roof_metal_de",
                            sign_mat=None, canopy_side=-1, bands=1, wide_doors=True, roof_seed=35)

    b_fit = _find_bld(gt, "Fitness-Center")
    if b_fit and _subblock_of(b_fit["cx"], b_fit["cz"]) == 3:
        hero_ids.add(b_fit["id"])
        add_hero_commercial(scene, "ks041_fitness_center", b_fit["polygon_world"], height_m=b_fit["height_m"],
                            wall_mat="IndustrialPanelGreyDE", glass_mat="CommercialGlassBlueDE",
                            trim_mat="CommercialPanelWhiteDE", roof_mat="concrete_conc",
                            sign_mat="SignFitnessDE", canopy_side=0, bands=2, roof_seed=36)

    b_ihk = _find_id(gt, "way/198874967")
    if b_ihk:
        hero_ids.add(b_ihk["id"])
        add_hero_commercial(scene, "ks041_ihk_hall", b_ihk["polygon_world"], height_m=max(5.4, b_ihk["height_m"] + 1.4),
                            wall_mat="CommercialPanelWhiteDE", glass_mat="CommercialGlassBlueDE",
                            trim_mat="IndustrialPanelAnthraciteDE", roof_mat="concrete_conc",
                            sign_mat="SignIHKDE", canopy_side=0, bands=1, roof_seed=37, with_service_dock=False)

    b_inv = _find_id(gt, "Building_DEHE06180000tRoJ")
    if b_inv:
        hero_ids.add(b_inv["id"])
        inv_top = add_hero_commercial(scene, "ks041_inventarkreisel", b_inv["polygon_world"], height_m=max(5.2, b_inv["height_m"] + 1.0),
                            wall_mat="IndustrialPanelGreyDE", glass_mat="CommercialGlassBlueDE",
                            trim_mat="CommercialPanelWhiteDE", roof_mat="concrete_conc",
                            sign_mat="SignInventarkreiselDE", canopy_side=0, bands=1, wide_doors=True)
        if inv_top is None:
            # Cycle 4 fix: fragmented 19-pt tRoJ footprint failed safe_footprint; build clear rectangular hall inside verified core
            inv_poly = [(7529.0, -3782.5), (7551.5, -3782.5), (7551.5, -3748.5), (7529.0, -3748.5)]
            add_hero_commercial(scene, "ks041_inventarkreisel", inv_poly, height_m=5.6,
                                wall_mat="IndustrialPanelGreyDE", glass_mat="CommercialGlassBlueDE",
                                trim_mat="CommercialPanelWhiteDE", roof_mat="concrete_conc",
                                sign_mat="SignInventarkreiselDE", canopy_side=0, bands=1,
                                wide_doors=True, roof_seed=39)

    # Secondary tower highlight (18.2 m at x=7592,-3730)
    b_twr2 = _find_id(gt, "Building_DEHE06180000tRp9")
    if b_twr2:
        hero_ids.add(b_twr2["id"])
        add_hero_commercial(scene, "ks041_tower_18m", b_twr2["polygon_world"], height_m=b_twr2["height_m"],
                            wall_mat="CommercialPanelWhiteDE", glass_mat="CommercialGlassBlueDE",
                            trim_mat="IndustrialPanelAnthraciteDE", roof_mat="roof_metal_de",
                            sign_mat=None, canopy_side=0, bands=4, roof_seed=38)

    # NVV glass shelters at Richard-Roosen-Strasse stops
    add_custom_glass_shelter(scene, 7387.0, -3641.0, yaw_deg=245.0, bays=2, box=box)
    add_custom_glass_shelter(scene, 7366.5, -3663.5, yaw_deg=65.0, bays=2, box=box)
    add_furn_safe(scene, "add_nvv_stop_pylon", 7391.5, -3642.5, pad=1.2, yaw_deg=0.0)
    add_furn_safe(scene, "add_nvv_stop_pylon", 7363.0, -3663.0, pad=1.2, yaw_deg=180.0)
    for sx, sz, yaw, code in [(7382.0, -3640.0, 240.0, "H"), (7370.0, -3664.0, 60.0, "H"),
                              (7368.0, -3646.0, 245.0, "Z205"), (7385.0, -3658.0, 65.0, "Z205")]:
        add_custom_stvo_sign(scene, sx, sz, yaw_deg=yaw, code=code)
    add_rm_zebra(scene, (7367.0, -3647.0), (7385.0, -3656.0), width=3.0)

    # Gobietstrasse sidewalks (B3 verified smooth spans)
    # Cycle 5 budget reclaim: sett_gutter=0 removes 54.9 KiB cobble_cool_de PBR maps from B3
    add_sidewalk_verified(scene, [(7389.9, -3642.8), (7428.9, -3633.8)], side=1, width=1.9, curb_h=0.11, sett_gutter=0.0)
    add_sidewalk_verified(scene, [(7506.5, -3614.3), (7545.4, -3605.3)], side=-1, width=1.9, curb_h=0.11, sett_gutter=0.0)

    # Lamps
    for lx, lz in [(7400.0, -3636.0), (7358.0, -3668.0), (7450.0, -3752.0), (7490.0, -3700.0),
                   (7505.0, -3600.0), (7570.0, -3700.0), (7420.0, -3585.0)]:
        add_custom_streetlamp(scene, lx, lz, height=8.0, box=box)

    # Furniture
    for bx, bz, yaw in [(7392.0, -3634.0, 245.0), (7362.0, -3668.0, 65.0), (7445.0, -3650.0, 0.0)]:
        add_furn_safe(scene, "add_german_park_bench", bx, bz, pad=1.2, yaw_deg=yaw, length=1.80)
    for px, pz in [(7396.0, -3630.0), (7356.0, -3672.0), (7520.0, -3630.0)]:
        add_furn_safe(scene, "add_hex_concrete_planter", px, pz, pad=1.4, yaw_deg=0.0, with_shrub=True, seed=int(px + abs(pz)))
    for bx, bz in [(7398.0, -3646.0), (7358.0, -3660.0)]:
        add_furn_safe(scene, "add_stvo_bollard", bx, bz, pad=0.8, yaw_deg=0.0, style="drop_post")
    add_furn_safe(scene, "add_deutsche_post_box", 7374.0, -3632.0, pad=1.2, yaw_deg=180.0)

    # Hedges + street trees (compact alpha-MASK leaf cards)
    add_hedge_leaf_only(scene, [(7455.0, -3648.0), (7480.0, -3644.0), (7505.0, -3638.0)], height=1.10, width=0.78, seed=431)
    add_hedge_leaf_only(scene, [(7470.0, -3750.0), (7492.0, -3762.0)], height=1.05, width=0.76, seed=432)
    add_bike_rack(scene, 7394.0, -3628.0, yaw_deg=245.0, n_hoops=3)
    add_glass_recycling_bank_safe(scene, 7412.0, -3642.0, yaw_deg=0.0)
    # Additional commercial heroes' rear service yard delivery bay (GLS depot side)
    add_parking_bay_with_cars(scene, (7238.0, -3828.0), (7278.0, -3820.0), bays=4, depth=2.5,
                              occupied=[0, 2], box=box, seed=73)
    # Cycle 4: sculpted DRK/service vans + commercial staff cars at verified clear spots (B3)
    for vx, vz, vyaw, vst, vcol, vsc in [
        (7498.0, -3797.0, -75.0, "van", (218, 36, 36), True),
        (7398.0, -3657.0, -75.0, "wagon", (228, 230, 232), True),
        (7448.0, -3697.0, -75.0, "van", (188, 191, 194), True),
        (7508.0, -3517.0, 5.0, "sedan", (38, 72, 128), False),
        (7518.0, -3517.0, 5.0, "van", (230, 232, 234), True),
    ]:
        add_parked_car_safe(scene, vx, vz, vyaw, style=vst, color=vcol, box=box, polys=polys, full_sculpted=vsc)
    for i, (tx, tz) in enumerate([(7365.9, -3645.3), (7387.4, -3640.7), (7458.0, -3631.0), (7464.0, -3612.0),
                                  (7510.0, -3604.0), (7530.0, -3598.0)]):
        add_tree_safe(scene, tx, tz, species="linden" if i % 2 == 0 else "oak", scale=0.92, yaw_deg=60.0 + i * 41,
                      box=box, polys=polys, with_pit=True)

    _add_lod2_rest(scene, gt, 3, hero_ids, tri_budget=24000, min_area=13.0)
    scatter_trees(scene, 12, box, seed=4103, bld_centers=_block_building_centers(gt, 3), polys=polys, min_sep=9.5)

    glb_path = os.path.join(LANDMARKS_DIR, f"{GLB_B3}.glb")
    ok, rep = scene.build_and_verify(glb_path, max_mib=2.14, raise_on_fail=False)
    print(f"[{GLB_B3}] ok={ok} size={rep.get('size_mib')} tris={rep.get('triangles') or rep.get('tris')} road_hits={rep.get('road_hits')} lev={rep.get('max_levitation')} trees={len(rep.get('tree_instances') or [])}")
    return {"scene": scene, "id": GLB_B3, "name": "KS-041 NE Waldau Bildung, 21m Tower, Vinylit, DRK, Fitness & IHK", "glb": glb_path, "report": rep, "extra_masks": _block_masks(3)}


# ==============================================================================
# Block 4: SW Allotment Gardens + A7 Corridor & Pedestrian Footbridge
# ==============================================================================

def build_block_4(gt, tiles):
    scene = MapScene(GLB_B4, tiles=tiles, anchor_xz=(7060.0, -4067.5), radius=520.0, cell_size=8.0)
    register_custom_materials(scene)
    box = _block_box(4)
    polys = _block_polys(gt, 4)
    hero_ids = set()

    # A7 pedestrian footbridge across motorway corridor at z=-3920
    add_a7_footbridge(scene)

    # Pielhofstrasse sidewalks (B4 verified smooth span)
    # Cycle 5 budget reclaim: sett_gutter=0 removes 54.9 KiB cobble_cool_de PBR maps from B4
    add_sidewalk_verified(scene, [(7241.8, -4154.9), (7201.9, -4158.5)], side=1, width=1.8, curb_h=0.11, sett_gutter=0.0)

    add_safe_curb(scene, [(6807.0, -3973.1), (6818.3, -3985.9)], width=2.0, gutter_w=0.0, curb_h=0.11)

    for lx, lz in [(7112.0, -4086.0), (7262.0, -4154.0), (7060.0, -4040.0), (6940.0, -4080.0), (7190.0, -3920.0)]:
        add_custom_streetlamp(scene, lx, lz, height=7.6, box=box)

    # Allotment hedges (compact leaf-card style)
    add_hedge_leaf_only(scene, [(7210.0, -4010.0), (7245.0, -4008.0), (7280.0, -4014.0)], height=1.10, width=0.78, seed=441)
    add_hedge_leaf_only(scene, [(7302.0, -4188.0), (7240.0, -4196.0)], height=1.08, width=0.76, seed=442)
    add_hedge_leaf_only(scene, [(7190.0, -4060.0), (7225.0, -4064.0)], height=1.08, width=0.76, seed=443)
    add_hedge_leaf_only(scene, [(7085.0, -4000.0), (7115.0, -4004.0)], height=1.05, width=0.76, seed=444)
    # Cycle 4: additional verified clear allotment-walkway hedges
    add_hedge_leaf_only(scene, [(7100.0, -4010.0), (7140.0, -4012.0)], height=1.02, width=0.74, seed=445)
    add_hedge_leaf_only(scene, [(7160.0, -4020.0), (7195.0, -4022.0)], height=1.02, width=0.74, seed=446)
    add_hedge_leaf_only(scene, [(7200.0, -4188.0), (7225.0, -4188.0)], height=1.04, width=0.74, seed=447)

    for bx, bz, yaw in [(7228.0, -4095.0, 90.0), (7284.0, -4178.0, 0.0), (7150.0, -4140.0, 90.0)]:
        add_furn_safe(scene, "add_german_park_bench", bx, bz, pad=1.2, yaw_deg=yaw, length=1.80)
        add_garden_bench(scene, bx + 2.0, bz + 1.5, yaw_deg=yaw)
    for px, pz in [(7222.0, -4108.0), (7296.0, -4168.0), (7130.0, -4110.0)]:
        add_furn_safe(scene, "add_hex_concrete_planter", px, pz, pad=1.4, yaw_deg=0.0, with_shrub=True, seed=int(px + abs(pz)))
    for sx, sz, yaw, code in [(7176.0, -4138.0, 0.0, "Z205"), (7260.0, -4132.0, 180.0, "Z205")]:
        add_custom_stvo_sign(scene, sx, sz, yaw_deg=yaw, code=code)
    add_glass_recycling_bank_safe(scene, 7076.0, -4128.0, yaw_deg=0.0)
    add_bike_rack(scene, 7182.0, -4142.0, yaw_deg=90.0, n_hoops=3)

    # Cycle 4: Allotment garden timber fences (B4) -- all 8 Cycle-3 asphalt-rejected runs rerouted along verified clear inner lines + extras
    b4_fences = [
        ((6844.0, -4241.0), (6844.0, -4213.0), 79),
        ((6844.0, -4192.0), (6844.0, -4175.0), 179),
        ((6868.0, -4238.0), (6868.0, -4218.0), 178),
        ((6894.0, -4192.0), (6894.0, -4183.0), 80),
        ((6944.0, -4192.5), (6944.0, -4174.0), 81),
        ((6994.0, -4241.0), (6994.0, -4182.0), 82),
        ((7044.0, -4241.0), (7044.0, -4193.0), 83),
        ((7094.0, -4241.0), (7094.0, -4217.5), 84),
        ((7144.0, -4218.0), (7144.0, -4188.0), 85),
        ((7194.0, -4192.0), (7194.0, -4174.0), 86),
        ((7244.0, -4217.0), (7244.0, -4174.0), 87),
        ((7294.0, -4228.0), (7294.0, -4152.0), 88),
        ((6915.0, -4231.0), (6985.0, -4231.0), 89),
        ((6918.0, -4240.0), (6918.0, -4222.0), 180),
        ((6970.0, -4240.0), (6970.0, -4222.0), 181),
        ((7020.0, -4240.0), (7020.0, -4220.0), 182),
        ((6955.0, -4216.5), (7015.0, -4216.5), 92),
        ((7045.0, -4216.5), (7092.5, -4216.5), 93),
        ((6930.0, -4186.5), (6995.0, -4186.5), 94),
        ((7012.0, -4171.5), (7088.0, -4171.5), 96),
        ((6835.0, -4141.5), (6905.0, -4141.5), 97),
        ((6935.0, -4141.5), (7005.0, -4141.5), 98),
        ((6900.0, -4156.0), (6950.0, -4156.0), 197),
        ((6960.0, -4156.0), (7010.0, -4156.0), 198),
        ((6960.0, -4156.0), (6960.0, -4130.0), 199),
        ((7120.0, -4126.5), (7155.0, -4126.5), 99),
        ((7142.0, -4111.5), (7168.0, -4111.5), 100),
        ((7142.0, -4096.5), (7215.0, -4096.5), 102),
    ]
    fence_ok = 0
    for (fx0, fz0), (fx1, fz1), sd in b4_fences:
        if add_wood_fence_run(scene, (fx0, fz0), (fx1, fz1), height=1.06, pad_asp=0.55):
            fence_ok += 1
    print(f"  [block 4] timber allotment fences added={fence_ok}/{len(b4_fences)}")
    # Cycle 6: additional verified clear allotment walkway hedges in deep B4 interiors
    b4_hedges2 = [
        ([(6826.0, -4216.0), (6834.0, -4216.0)], 1.02, 0.74, 481),
        ([(6826.0, -4139.0), (6834.0, -4139.0)], 1.00, 0.74, 482),
        ([(6826.0, -3978.0), (6834.0, -3978.0)], 1.02, 0.74, 483),
        ([(6833.0, -4006.0), (6841.0, -4006.0)], 1.00, 0.74, 484),
    ]
    for gx, gz, gyaw in [(7044.0, -4210.0, 90.0), (7094.0, -4228.0, 90.0), (7144.0, -4203.0, 90.0),
                         (7194.0, -4183.0, 90.0), (7294.0, -4200.0, 90.0), (6894.0, -4188.0, 90.0), (6944.0, -4183.0, 90.0)]:
        add_fence_gate(scene, gx, gz, yaw_deg=gyaw, width=1.15, height=1.35)

    # Cycle 3: Allotment greenhouses & timber tool sheds at verified clear garden plots (B4)
    b4_greenhouses = [
        (7052.4, -4213.1, 0.0, 3.3, 2.4), (7121.2, -4196.6, 12.0, 3.3, 2.4),
        (7189.3, -4219.9, -8.0, 3.3, 2.4), (6962.0, -4221.8, 5.0, 3.1, 2.3),
    ]
    b4_sheds = [
        (6966.4, -4139.3, 22.0, 3.0, 2.25), (7212.5, -4166.5, -18.0, 3.0, 2.25),
    ]
    gh_ok = 0
    for gx, gz, gyaw, gl, gw in b4_greenhouses:
        if add_greenhouse(scene, gx, gz, yaw_deg=gyaw, L=gl, W=gw, H=2.05):
            gh_ok += 1
    sh_ok = 0
    for sx_, sz_, syaw, sl, sw in b4_sheds:
        if add_tool_shed(scene, sx_, sz_, yaw_deg=syaw, L=sl, W=sw, H=2.2):
            sh_ok += 1
    print(f"  [block 4] greenhouses={gh_ok}/{len(b4_greenhouses)} tool_sheds={sh_ok}/{len(b4_sheds)}")

    # Cycle 5: Allotment garden micro-life (B4) -- raised tilled beds, glazed cold frames, timber pergolas,
    # extra boarded timber tool sheds & garden benches (all verified off-asphalt/flat spots)
    b4_extra_sheds = [(6967.5, -4183.5, 0.0, 3.0, 2.2), (6890.5, -4183.5, 0.0, 3.0, 2.2)]
    b4_extra_benches = [(6991.0, -4190.0, 90.0), (7292.0, -4211.5, 90.0), (6841.5, -4190.5, 90.0)]
    b4_pergolas = [(7016.5, -4232.5, 0.0), (7289.5, -4169.5, 90.0), (7205.5, -4099.5, 0.0), (6953.5, -4190.5, 0.0)]
    b4_beds = [(6841.5, -4218.5, 90.0), (6841.5, -4176.5, 90.0), (7009.5, -4169.5, 90.0), (7191.5, -4190.5, 90.0),
               (7296.5, -4183.5, 90.0), (6967.5, -4225.5, 90.0), (7240.5, -4190.5, 0.0), (7240.5, -4176.5, 0.0)]
    b4_coldframes = [(6918.5, -4218.5, 0.0), (7240.5, -4218.5, 0.0), (7163.5, -4092.5, 0.0)]
    es_ok = sum(1 for sx_, sz_, syaw, sl, sw in b4_extra_sheds if add_tool_shed(scene, sx_, sz_, yaw_deg=syaw, L=sl, W=sw, H=2.2))
    eb_ok = sum(1 for bx_, bz_, byaw in b4_extra_benches if add_garden_bench(scene, bx_, bz_, yaw_deg=byaw))
    pg_ok = sum(1 for px_, pz_, pyaw in b4_pergolas if add_timber_pergola(scene, px_, pz_, yaw_deg=pyaw))
    rb_ok = sum(1 for bx_, bz_, byaw in b4_beds if add_raised_garden_bed(scene, bx_, bz_, yaw_deg=byaw))
    cf_ok = sum(1 for cx_, cz_, cyaw in b4_coldframes if add_glazed_cold_frame(scene, cx_, cz_, yaw_deg=cyaw))
    print(f"  [block 4] micro-life: sheds+={es_ok}/{len(b4_extra_sheds)} benches+={eb_ok}/{len(b4_extra_benches)} pergolas={pg_ok}/{len(b4_pergolas)} beds={rb_ok}/{len(b4_beds)} coldframes={cf_ok}/{len(b4_coldframes)}")

    # Cycle 6: Allotment plot micro-life expansion (B4) -- extra tilled raised beds, glazed cold frames,
    # slatted timber compost bins and arched mini polytunnels filling remaining bare plots
    b4_beds2 = [(6880.0, -4220.0, 90.0), (6908.0, -4238.0, 0.0), (7030.0, -4232.0, 90.0), (7040.0, -4224.0, 0.0),
                (7105.0, -4232.0, 0.0), (7128.0, -4226.0, 90.0), (7178.0, -4232.0, 90.0), (7304.0, -4222.0, 90.0)]
    b4_cold2 = [(6828.0, -4214.0, 0.0), (7115.0, -4238.0, 0.0), (7282.0, -4224.0, 0.0)]
    b4_compost = [(6834.0, -4240.0, 0.0), (6864.0, -4228.0, 0.0), (6920.0, -4208.0, 0.0),
                  (7090.0, -4242.0, 0.0), (7196.0, -4242.0, 0.0), (7288.0, -4226.0, 0.0)]
    b4_poly = [(6952.0, -4238.0, 0.0), (7132.0, -4238.0, 0.0), (7226.0, -4240.0, 0.0), (7300.0, -4210.0, 90.0)]
    rb2_ok = sum(1 for bx_, bz_, byaw in b4_beds2 if add_raised_garden_bed(scene, bx_, bz_, yaw_deg=byaw))
    cf2_ok = sum(1 for cx_, cz_, cyaw in b4_cold2 if add_glazed_cold_frame(scene, cx_, cz_, yaw_deg=cyaw))
    cp_ok = sum(1 for cx_, cz_, cyaw in b4_compost if add_timber_compost_bin(scene, cx_, cz_, yaw_deg=cyaw))
    pt_ok = sum(1 for px_, pz_, pyaw in b4_poly if add_mini_polytunnel(scene, px_, pz_, yaw_deg=pyaw))
    b4h_ok = sum(1 for pts_, h_, w_, sd_ in b4_hedges2
                 if add_hedge_leaf_only(scene, pts_, height=h_, width=w_, seed=sd_))
    print(f"  [block 4] micro-life C6: beds+={rb2_ok}/{len(b4_beds2)} coldframes+={cf2_ok}/{len(b4_cold2)} compost={cp_ok}/{len(b4_compost)} polytunnels={pt_ok}/{len(b4_poly)} hedges+={b4h_ok}/{len(b4_hedges2)}")

    _add_lod2_rest(scene, gt, 4, hero_ids, tri_budget=40000, min_area=13.0)
    add_tree_safe(scene, 7085.0, -3922.0, species="linden", scale=0.9, yaw_deg=15.0, box=box, polys=polys, with_pit=True)
    # Cycle 5: 10 extra validated native trees in deep B4 interiors & side lanes (zero GLB tris)
    # Cycle 6: +6 more validated native trees in deep B4 garden interiors
    b4_extra_trees = [(6813.9, -3925.0), (6990.3, -4194.9), (7076.0, -4080.5), (6878.2, -4242.6), (6986.3, -4005.8),
                      (7157.7, -4064.2), (7253.1, -3913.3), (6869.1, -4199.0), (7232.3, -4176.8), (7120.6, -4130.0),
                      (7197.0, -4114.4), (7155.0, -4041.8), (6994.1, -3927.4), (7300.6, -3954.8), (7161.0, -3949.1), (6824.5, -4221.8)]
    et_ok = 0
    for i, (tx, tz) in enumerate(b4_extra_trees):
        if add_tree_safe(scene, tx, tz, species=("linden", "oak", "birch", "conifer")[i % 4], scale=0.86 + (i % 3) * 0.06,
                         yaw_deg=18.0 + i * 37, box=box, polys=polys, with_pit=(i % 3 == 0)) is not None:
            et_ok += 1
    print(f"  [block 4] extra native trees +{et_ok}/{len(b4_extra_trees)}")
    scatter_trees(scene, 23, box, seed=4104, species=("linden", "oak", "birch", "conifer"), min_sep=9.5,
                  bld_centers=_block_building_centers(gt, 4), polys=polys)

    glb_path = os.path.join(LANDMARKS_DIR, f"{GLB_B4}.glb")
    ok, rep = scene.build_and_verify(glb_path, max_mib=2.14, raise_on_fail=False)
    print(f"[{GLB_B4}] ok={ok} size={rep.get('size_mib')} tris={rep.get('triangles') or rep.get('tris')} road_hits={rep.get('road_hits')} lev={rep.get('max_levitation')} trees={len(rep.get('tree_instances') or [])}")
    return {"scene": scene, "id": GLB_B4, "name": "KS-041 S-Allotment West & A7 Pedestrian Bridge", "glb": glb_path, "report": rep, "extra_masks": _block_masks(4)}


# ==============================================================================
# Block 5: S-Center Allotment Gardens & Bergshaeuser Strasse West
# ==============================================================================

def build_block_5(gt, tiles):
    scene = MapScene(GLB_B5, tiles=tiles, anchor_xz=(7390.0, -4067.5), radius=520.0, cell_size=8.0)
    register_custom_materials(scene)
    box = _block_box(5)
    polys = _block_polys(gt, 5)
    hero_ids = set()
    rich_ids = set()

    # Verified smooth sidewalks along Bergshaeuser & Pielhofstrasse (B5, 1m densified)
    add_sidewalk_verified(scene, [(7419.4, -4223.2), (7379.8, -4228.8)], side=1, width=1.8, curb_h=0.11)
    add_sidewalk_verified(scene, [(7411.0, -4214.8), (7403.0, -4155.3)], side=1, width=1.8, curb_h=0.11)
    add_sidewalk_verified(scene, [(7401.3, -4139.8), (7352.3, -4144.1), (7330.4, -4146.5)], side=1, width=1.8, curb_h=0.11)

    # Street lamps
    for lx, lz in [(7410.0, -4146.0), (7352.0, -4200.0), (7375.0, -4150.0), (7290.0, -4150.0), (7310.0, -4110.0), (7335.0, -4228.0)]:
        add_custom_streetlamp(scene, lx, lz, height=7.6, box=box)

    # Allotment hedges (compact leaf-card style)
    add_hedge_leaf_only(scene, [(7352.0, -4078.0), (7380.0, -4086.0)], height=1.05, width=0.76, seed=451)
    add_hedge_leaf_only(scene, [(7330.0, -4112.0), (7360.0, -4116.0)], height=1.08, width=0.76, seed=452)
    add_hedge_leaf_only(scene, [(7380.0, -4190.0), (7410.0, -4194.0)], height=1.10, width=0.78, seed=453)
    add_hedge_leaf_only(scene, [(7290.0, -4205.0), (7320.0, -4202.0)], height=1.08, width=0.76, seed=454)
    add_hedge_leaf_only(scene, [(7345.0, -4040.0), (7385.0, -4044.0)], height=1.05, width=0.76, seed=455)
    # Cycle 4: additional verified clear allotment hedges
    add_hedge_leaf_only(scene, [(7410.0, -4050.0), (7445.0, -4052.0)], height=1.02, width=0.74, seed=456)
    add_hedge_leaf_only(scene, [(7335.0, -4080.0), (7365.0, -4082.0)], height=1.02, width=0.74, seed=457)

    for bx, bz, yaw in [(7358.0, -4154.0, 90.0), (7388.0, -4172.0, 0.0), (7325.0, -4210.0, 0.0)]:
        add_furn_safe(scene, "add_german_park_bench", bx, bz, pad=1.2, yaw_deg=yaw, length=1.80)
        add_garden_bench(scene, bx + 1.8, bz - 1.6, yaw_deg=yaw)
    for px, pz in [(7362.0, -4084.0), (7392.0, -4164.0)]:
        add_furn_safe(scene, "add_hex_concrete_planter", px, pz, pad=1.4, yaw_deg=0.0, with_shrub=True, seed=int(px + abs(pz)))
    for sx, sz, yaw, code in [(7390.0, -4138.0, 90.0, "Z274-30"), (7352.0, -4218.0, 270.0, "Z205")]:
        add_custom_stvo_sign(scene, sx, sz, yaw_deg=yaw, code=code)
    add_glass_recycling_bank_safe(scene, 7394.0, -4204.0, yaw_deg=0.0)
    add_bike_rack(scene, 7320.0, -4188.0, yaw_deg=0.0, n_hoops=3)

    # Cycle 3: Allotment garden timber fences (B5)
    b5_fences = [
        ((7334.0, -4223.0), (7334.0, -4211.0), 121),
        ((7334.0, -4198.0), (7334.0, -4162.0), 122),
        ((7374.0, -4218.0), (7374.0, -4201.0), 123),
        ((7374.0, -4179.0), (7374.0, -4144.0), 124),
        ((7424.0, -4195.0), (7424.0, -4120.0), 125),
        ((7454.0, -4237.0), (7454.0, -4222.0), 126),
        ((7454.0, -4187.0), (7454.0, -4093.0), 127),
        ((7350.0, -4215.0), (7394.0, -4215.0), 130),
        ((7327.0, -4195.0), (7342.0, -4195.0), 131),
        ((7370.0, -4171.0), (7405.0, -4171.0), 132),
        ((7418.0, -4171.0), (7455.0, -4171.0), 133),
        ((7418.0, -4159.0), (7455.0, -4159.0), 135),
        ((7429.0, -4111.0), (7452.0, -4111.0), 137),
        ((7355.0, -4099.0), (7378.0, -4099.0), 138),
        ((7352.0, -4176.0), (7384.0, -4176.0), 139),
        ((7400.0, -4100.0), (7445.0, -4100.0), 140),
    ]
    fence_ok = 0
    for (fx0, fz0), (fx1, fz1), sd in b5_fences:
        if add_wood_fence_run(scene, (fx0, fz0), (fx1, fz1), height=1.06, pad_asp=0.55):
            fence_ok += 1
    print(f"  [block 5] timber allotment fences added={fence_ok}/{len(b5_fences)}")
    # Cycle 6: additional verified clear allotment walkway hedges in deep B5 interiors
    b5_hedges2 = [
        ([(7346.0, -4181.0), (7354.0, -4181.0)], 1.02, 0.74, 485),
        ([(7346.0, -4062.0), (7354.0, -4062.0)], 1.00, 0.74, 486),
        ([(7346.0, -4020.0), (7354.0, -4020.0)], 1.02, 0.74, 487),
        ([(7353.0, -4055.0), (7361.0, -4055.0)], 1.00, 0.74, 488),
    ]
    for gx, gz, gyaw in [(7334.0, -4206.0, 90.0), (7374.0, -4192.0, 90.0), (7424.0, -4155.0, 90.0),
                         (7454.0, -4204.0, 90.0), (7350.0, -4215.0, 0.0), (7327.0, -4195.0, 0.0)]:
        add_fence_gate(scene, gx, gz, yaw_deg=gyaw, width=1.15, height=1.35)

    # Cycle 3: Allotment greenhouses & tool sheds at verified clear garden plots (B5)
    b5_greenhouses = [
        (7374.5, -4209.6, 0.0, 3.3, 2.4), (7434.1, -4184.0, 15.0, 3.2, 2.35),
        (7332.0, -4198.9, -10.0, 3.2, 2.35), (7389.1, -4189.4, 6.0, 3.1, 2.3),
    ]
    b5_sheds = [
        (7420.1, -4167.1, 20.0, 3.0, 2.25), (7377.9, -4156.4, -22.0, 3.0, 2.25),
    ]
    gh_ok = 0
    for gx, gz, gyaw, gl, gw in b5_greenhouses:
        if add_greenhouse(scene, gx, gz, yaw_deg=gyaw, L=gl, W=gw, H=2.05):
            gh_ok += 1
    sh_ok = 0
    for sx_, sz_, syaw, sl, sw in b5_sheds:
        if add_tool_shed(scene, sx_, sz_, yaw_deg=syaw, L=sl, W=sw, H=2.2):
            sh_ok += 1
    print(f"  [block 5] greenhouses={gh_ok}/{len(b5_greenhouses)} tool_sheds={sh_ok}/{len(b5_sheds)}")

    # Parking bay with sculpted cars along Bergshaeuser Strasse (verified clear aprons)
    add_parking_bay_with_cars(scene, (7422.0, -4214.0), (7456.0, -4209.5), bays=3, depth=2.3,
                              occupied=[0, 2], box=box, seed=51, sculpted_pick=0)
    add_parking_bay_with_cars(scene, (7422.0, -4227.6), (7462.0, -4222.0), bays=3, depth=2.4,
                              occupied=[0, 2], box=box, seed=52, sculpted_pick=0)

    # Street trees along Bergshaeuser (B5) + Pielhof/Risch
    for i, (tx, tz) in enumerate([(7350.0, -4210.0), (7375.0, -4208.0), (7400.0, -4206.0), (7430.0, -4202.0),
                                  (7445.0, -4192.0), (7385.0, -4120.0), (7340.0, -4125.0)]):
        add_tree_safe(scene, tx, tz, species="linden" if i % 2 == 0 else "oak", scale=0.90, yaw_deg=10.0 + i * 49,
                      box=box, polys=polys, with_pit=True)

    # Cycle 5: Allotment garden micro-life (B5) -- raised tilled beds, glazed cold frames, timber pergolas,
    # extra boarded timber tool sheds & garden benches (all verified off-asphalt/flat spots)
    b5_extra_sheds = [(7340.5, -4162.5, 0.0, 3.0, 2.2), (7382.5, -4099.5, 0.0, 3.0, 2.2), (7431.5, -4162.5, 90.0, 3.0, 2.2)]
    b5_extra_benches = [(7340.5, -4197.5, 90.0), (7368.5, -4148.5, 90.0), (7417.5, -4162.5, 0.0)]
    b5_pergolas = [(7396.5, -4211.5, 0.0), (7347.5, -4176.5, 0.0), (7424.5, -4197.5, 0.0), (7431.5, -4176.5, 90.0)]
    b5_beds = [(7354.5, -4211.5, 0.0), (7431.5, -4113.5, 90.0), (7396.5, -4106.5, 0.0), (7354.5, -4106.5, 0.0),
               (7368.5, -4183.5, 0.0), (7368.5, -4162.5, 0.0), (7410.5, -4092.5, 90.0), (7424.5, -4092.5, 90.0),
               (7431.5, -4141.5, 90.0)]
    b5_coldframes = [(7382.5, -4211.5, 90.0), (7368.5, -4204.5, 0.0), (7417.5, -4120.5, 0.0)]
    es_ok = sum(1 for sx_, sz_, syaw, sl, sw in b5_extra_sheds if add_tool_shed(scene, sx_, sz_, yaw_deg=syaw, L=sl, W=sw, H=2.2))
    eb_ok = sum(1 for bx_, bz_, byaw in b5_extra_benches if add_garden_bench(scene, bx_, bz_, yaw_deg=byaw))
    pg_ok = sum(1 for px_, pz_, pyaw in b5_pergolas if add_timber_pergola(scene, px_, pz_, yaw_deg=pyaw))
    rb_ok = sum(1 for bx_, bz_, byaw in b5_beds if add_raised_garden_bed(scene, bx_, bz_, yaw_deg=byaw))
    cf_ok = sum(1 for cx_, cz_, cyaw in b5_coldframes if add_glazed_cold_frame(scene, cx_, cz_, yaw_deg=cyaw))
    print(f"  [block 5] micro-life: sheds+={es_ok}/{len(b5_extra_sheds)} benches+={eb_ok}/{len(b5_extra_benches)} pergolas={pg_ok}/{len(b5_pergolas)} beds={rb_ok}/{len(b5_beds)} coldframes={cf_ok}/{len(b5_coldframes)}")

    # Cycle 6: Allotment plot micro-life expansion (B5) -- extra tilled beds, cold frames, compost bins, min polytunnels
    b5_beds2 = [(7344.0, -4238.0, 0.0), (7358.0, -4236.0, 0.0), (7362.0, -4185.0, 0.0),
                (7442.0, -4183.0, 90.0), (7368.0, -4092.0, 0.0), (7440.0, -4088.0, 0.0)]
    b5_cold2 = [(7368.0, -4240.0, 0.0), (7388.0, -4180.0, 0.0), (7444.0, -4150.0, 0.0), (7420.0, -4138.0, 0.0)]
    b5_compost = [(7340.0, -4180.0, 0.0), (7438.0, -4165.0, 0.0), (7448.0, -4138.0, 0.0)]
    b5_poly = [(7348.0, -4242.0, 90.0), (7378.0, -4234.0, 0.0), (7402.0, -4216.0, 0.0), (7398.0, -4178.0, 0.0), (7440.0, -4104.0, 0.0)]
    rb2_ok = sum(1 for bx_, bz_, byaw in b5_beds2 if add_raised_garden_bed(scene, bx_, bz_, yaw_deg=byaw))
    cf2_ok = sum(1 for cx_, cz_, cyaw in b5_cold2 if add_glazed_cold_frame(scene, cx_, cz_, yaw_deg=cyaw))
    cp_ok = sum(1 for cx_, cz_, cyaw in b5_compost if add_timber_compost_bin(scene, cx_, cz_, yaw_deg=cyaw))
    pt_ok = sum(1 for px_, pz_, pyaw in b5_poly if add_mini_polytunnel(scene, px_, pz_, yaw_deg=pyaw))
    b5h_ok = sum(1 for pts_, h_, w_, sd_ in b5_hedges2
                 if add_hedge_leaf_only(scene, pts_, height=h_, width=w_, seed=sd_))
    print(f"  [block 5] micro-life C6: beds+={rb2_ok}/{len(b5_beds2)} coldframes+={cf2_ok}/{len(b5_cold2)} compost={cp_ok}/{len(b5_compost)} polytunnels={pt_ok}/{len(b5_poly)} hedges+={b5h_ok}/{len(b5_hedges2)}")

    _add_lod2_rest(scene, gt, 5, hero_ids, rich_ids=rich_ids, tri_budget=30000, min_area=13.0)
    # Cycle 5: 10 extra validated native trees in deep B5 interiors & side lanes (zero GLB tris)
    # Cycle 6: +6 more validated native trees in deep B5 garden interiors
    b5_extra_trees = [(7423.4, -4228.4), (7445.4, -3935.6), (7413.9, -4068.7), (7427.9, -4181.4), (7436.9, -3896.9),
                      (7382.5, -3954.5), (7412.0, -4043.2), (7415.2, -4023.3), (7365.5, -4041.0), (7354.5, -3986.0),
                      (7381.6, -4069.3), (7333.7, -4159.2), (7404.3, -4031.2), (7335.7, -4224.0), (7440.8, -4225.2), (7443.2, -4004.7)]
    et_ok = 0
    for i, (tx, tz) in enumerate(b5_extra_trees):
        if add_tree_safe(scene, tx, tz, species=("linden", "oak", "birch", "conifer")[i % 4], scale=0.86 + (i % 3) * 0.06,
                         yaw_deg=24.0 + i * 39, box=box, polys=polys, with_pit=(i % 3 == 0)) is not None:
            et_ok += 1
    print(f"  [block 5] extra native trees +{et_ok}/{len(b5_extra_trees)}")
    scatter_trees(scene, 21, box, seed=4105, species=("linden", "oak", "birch", "conifer"), min_sep=9.5,
                  bld_centers=_block_building_centers(gt, 5), polys=polys)

    glb_path = os.path.join(LANDMARKS_DIR, f"{GLB_B5}.glb")
    ok, rep = scene.build_and_verify(glb_path, max_mib=2.14, raise_on_fail=False)
    print(f"[{GLB_B5}] ok={ok} size={rep.get('size_mib')} tris={rep.get('triangles') or rep.get('tris')} road_hits={rep.get('road_hits')} lev={rep.get('max_levitation')} trees={len(rep.get('tree_instances') or [])}")
    return {"scene": scene, "id": GLB_B5, "name": "KS-041 S-Center Allotment Gardens & Bergshaeuser Strasse West", "glb": glb_path, "report": rep, "extra_masks": _block_masks(5)}


# ==============================================================================
# Block 6: SE Waitzstrasse / Bergshaeuser Strasse Residential & NVV Stop
# ==============================================================================

def build_block_6(gt, tiles):
    scene = MapScene(GLB_B6, tiles=tiles, anchor_xz=(7530.0, -4067.5), radius=520.0, cell_size=8.0)
    register_custom_materials(scene)
    box = _block_box(6)
    polys = _block_polys(gt, 6)
    hero_ids = set()
    rich_ids = {
        "way/251673059",  # Waitzstr 6
        "way/251673052",  # Waitzstr 10
        "way/251673046",  # Waitzstr 14
        "way/251673055",  # Waitzstr 16
        "way/251673047",  # Waitzstr 19a (east side large)
        "way/479023973",  # Bergsh 25
        "way/251673050",  # Bergsh/Waitz mid street frontage
        "way/251378225",  # Cycle 6: Bergsh 26 east neighbor (SV foreground pale wall -> rich PBR house)
        "way/251378215",  # Cycle 6: Waitzstr stop SW neighbor (SV pale wall -> rich PBR house)
    }
    # Cycle 6 rich-house customisation: street-aligned showcase faces, PBR painted plaster walls,
    # shutters, geranium balconies, projecting bay windows (Erker), portals & lean zinc eave gutters
    rich_cfg_map = {
        # Waitzstrasse west frontage (east faces e1/e3 toward Waitzstrasse)
        "way/251673059": dict(street_dirs=[(1.0, 0.0)], wall_mat="brick_red_de", roof="hip", balc_bays=[1],
                              bay_bays=[0], shutters="half", shutter_mat="DarkMetalFrameDE", flowers=True,
                              eave_trim="lean", frame_mat="WhiteFrameDE"),
        "way/251673052": dict(street_dirs=[(1.0, 0.0)], wall_mat="KS041_PlasterSlatePBR", roof="gable", bay_bays=[0],
                              shutters="half", shutter_mat="plaster_cream_de", eave_trim="lean",
                              frame_mat="WhiteFrameDE"),
        "way/251673046": dict(street_dirs=[(1.0, 0.0)], wall_mat="KS041_PlasterRosePBR", roof="gable",
                              shutters="half", shutter_mat="DarkMetalFrameDE", eave_trim="lean"),
        "way/251673055": dict(street_dirs=[(1.0, 0.0)], wall_mat="KS041_PlasterOchrePBR", roof="gable",
                              shutters="half", shutter_mat="DarkMetalFrameDE", eave_trim="lean"),
        # Bergsh 25 large apartment block (SV commons_02/05/06 right-center): east e2 + south e3 show faces
        "way/479023973": dict(street_dirs=[(1.0, 0.0), (0.0, -1.0)], wall_mat="KS041_PlasterSlatePBR", roof="gable",
                              balc_bays=[1], bay_bays=[0], shutters="half", shutter_mat="plaster_cream_de", flowers=True,
                              eave_trim="lean", frame_mat="WhiteFrameDE"),
        # Bergsh 26 east neighbor (pale SV foreground wall across Waitzstrasse) -- show face south e3
        "way/251378225": dict(street_dirs=[(0.0, 1.0)], wall_mat="KS041_PlasterSagePBR", roof="gable",
                              balc_bays=[1], bay_bays=[0], shutters="all", shutter_mat="plaster_cream_de", flowers=True,
                              portal_mat="granite_de", portal_lean=True, portal_frac=0.22, eave_trim="lean", frame_mat="WhiteFrameDE"),
        # Waitzstrasse stop SW neighbor (pale wall in sv_commons_05/06 foreground) -- show face east e2
        "way/251378215": dict(street_dirs=[(1.0, 0.0), (0.0, 1.0)], wall_mat="KS041_PlasterRosePBR", roof="gable",
                              balc_bays=[1], bay_bays=[0], shutters="all", shutter_mat="DarkMetalFrameDE", flowers=True,
                              portal_mat="granite_de", portal_lean=True, portal_frac=0.22, eave_trim="lean", frame_mat="WhiteFrameDE"),
        "way/251673047": dict(street_dirs=[(-1.0, 0.0), (0.0, 1.0)], wall_mat="KS041_PlasterSagePBR", roof="gable",
                              balc_bays=[1], bay_bays=[0], shutters="half", shutter_mat="plaster_cream_de", flowers=True,
                              eave_trim="lean"),
        "way/251673050": dict(street_dirs=[(-1.0, 0.0), (0.0, 1.0)], wall_mat="plaster_warm_de", roof="gable",
                              shutters="half", shutter_mat="DarkMetalFrameDE", eave_trim="lean"),
    }
    # Cycle 7: real residential street fronts along Waitzstrasse & Bergshaeuser (east faces of west row)
    # NOTE: keys are way IDs; compact houses are constructed via _add_lod2_rest(rich_cfg_map=...)
    # Cycle 5: TRUE 3D recessed window reveals + PBR painted-plaster walls (shared diff map + baseColorFactor),
    # zinc eave gutters/downspouts/soffits, wrought-iron balconies with red geranium boxes, granite stone portals.
    # NOTE on primary face order: faces listed by edge index ascending; primary_prefer puts the showcase SV face FIRST.
    recessed_map = {
        "way/251378256": dict(  # Bergsh 24 + NVV stop frontage (SV commons_02 / 06) -- south-facing showcase face e2 -> f00
            idx=0, street_dirs=[(0.0, 1.0), (-1.0, 0.0)], bays=2, recess=0.17,
            wall_mat="KS041_SandstonePBR", roof="gable", roof_mat="roof_clay_de", balcony_bay=1,
            n_recess_faces=1, with_balcony=True, with_portal=True,
            primary_prefer=[2, 1], stack_style="metal_railing", portal_center_u=4.46,
        ),
        "way/251673054": dict(  # Waitzstr 2 (SV commons_03 / 04) -- east face e1 recessed + metal balcony stack + granite portal
            idx=1, street_dirs=[(1.0, 0.0), (0.0, -1.0)], bays=2, recess=0.17,
            wall_mat="KS041_PlasterRosePBR", roof="gable", roof_mat="roof_clay_de", balcony_bay=1,
            n_recess_faces=1, with_balcony=True, with_portal=True,
            primary_prefer=[1, 2], stack_style="metal_railing", portal_center_u=4.41,
        ),
        "way/254912436": dict(  # Waitzstr 4 (directly beside Waitz 2 in SV) -- east face e3 recessed + 2 lean wrought-iron balconies
            idx=3, street_dirs=[(1.0, 0.0), (0.0, 1.0)], bays=2, recess=0.17,
            wall_mat="KS041_PlasterSagePBR", roof="gable", roof_mat="roof_clay_de", balcony_bay=0,
            n_recess_faces=1, with_balcony=False, with_portal=True,
            primary_prefer=[3, 2], portal_center_u=4.41,
            balcony_faces=[(3, 0)], lean_balcony=False,
        ),
        "way/1220332084": dict(  # Bergsh 26 (SV foreground east of NVV stop) -- BOTH south e3 & west e2 recessed + lean iron balconies
            idx=4, street_dirs=[(-1.0, 0.0), (0.0, 1.0)], bays=2, recess=0.17,
            wall_mat="KS041_PlasterOchrePBR", roof="hip", roof_mat="roof_clay_de", balcony_bay=0,
            n_recess_faces=2, with_balcony=False, with_portal=True,
            primary_prefer=[3, 2], portal_center_u=5.21,
            balcony_faces=[(3, 0), (2, 0)], lean_balcony=False,
        ),
    }

    # Verified smooth Waitzstrasse & Bergshaeuser sidewalks (B6, 1.8m densified -> zero curb_wavy, saves ~4k verts)
    add_sidewalk_verified(scene, [(7527.6, -4246.0), (7524.0, -4225.0), (7520.9, -4213.7)], side=-1, width=1.9, curb_h=0.11, step=1.8)
    add_sidewalk_verified(scene, [(7519.9, -4202.6), (7514.5, -4152.0), (7509.6, -4104.8)], side=-1, width=1.9, curb_h=0.11, step=1.8)
    add_sidewalk_verified(scene, [(7508.7, -4096.6), (7506.5, -4080.0), (7504.0, -4063.2)], side=-1, width=1.9, curb_h=0.11, step=1.8)
    add_sidewalk_verified(scene, [(7504.5, -4150.0), (7499.7, -4101.7)], side=1, width=1.9, curb_h=0.11, step=1.8)
    add_sidewalk_verified(scene, [(7598.0, -4202.0), (7560.0, -4207.8), (7520.6, -4214.0)], side=1, width=1.9, curb_h=0.11, step=1.8)
    add_sidewalk_verified(scene, [(7598.0, -4190.0), (7560.0, -4196.6), (7520.1, -4202.8)], side=-1, width=1.9, curb_h=0.11, step=1.8)

    # Waitzstrasse NVV bus stop (right at SV commons_06 corner: (7530, -4214), parallel to road)
    add_custom_glass_shelter(scene, 7530.0, -4214.0, yaw_deg=171.0, bays=2, box=box)
    add_furn_safe(scene, "add_nvv_stop_pylon", 7533.5, -4212.5, pad=1.2, yaw_deg=170.0)
    add_custom_stvo_sign(scene, 7534.5, -4213.5, yaw_deg=170.0, code="H")
    add_custom_stvo_sign(scene, 7522.0, -4216.0, yaw_deg=190.0, code="Z205")
    add_rm_zebra(scene, (7502.0, -4214.0), (7518.0, -4206.0), width=3.0)
    add_rm_zebra(scene, (7504.0, -4110.0), (7520.0, -4106.0), width=3.0)
    add_furn_safe(scene, "add_deutsche_post_box", 7516.0, -4220.0, pad=1.2, yaw_deg=180.0)

    # Street lamps
    for lx, lz in [(7515.0, -4200.0), (7512.0, -4160.0), (7510.0, -4120.0), (7506.0, -4074.0),
                   (7540.0, -4208.0), (7570.0, -4200.0), (7552.0, -4140.0), (7540.0, -4090.0)]:
        add_custom_streetlamp(scene, lx, lz, height=7.8, box=box)

    # Benches & planters & bollards (shelter already includes interior bench; compact planter count for budget)
    for px, pz in [(7536.5, -4216.5), (7510.0, -4094.0)]:
        add_furn_safe(scene, "add_hex_concrete_planter", px, pz, pad=1.4, yaw_deg=0.0, with_shrub=True, seed=int(px + abs(pz)))
    for bx, bz in [(7528.5, -4217.0), (7526.0, -4215.5), (7508.0, -4102.0)]:
        add_furn_safe(scene, "add_stvo_bollard", bx, bz, pad=0.8, yaw_deg=0.0, style="drop_post")

    # Front-garden hedges along Waitzstrasse / Bergshaeuser (compact leaf cards)
    add_hedge_leaf_only(scene, [(7526.0, -4078.0), (7542.0, -4084.0), (7562.0, -4080.0)], height=1.15, width=0.80, seed=461)
    add_hedge_leaf_only(scene, [(7512.0, -4182.0), (7514.0, -4172.0)], height=1.05, width=0.76, seed=462)
    add_hedge_leaf_only(scene, [(7516.0, -4132.0), (7519.0, -4120.0)], height=1.05, width=0.76, seed=464)
    add_hedge_leaf_only(scene, [(7564.0, -4172.0), (7588.0, -4168.0)], height=1.08, width=0.76, seed=466)
    # Cycle 4: verified clear Waitzstrasse side-lane hedge (short clear run)
    add_hedge_leaf_only(scene, [(7555.0, -4160.0), (7558.0, -4180.0)], height=1.04, width=0.74, seed=467)

    # Kerbside parking bay along Bergshaeuser Strasse north section (kept from Cycle 2)
    add_parking_bay_with_cars(scene, (7530.0, -4194.0), (7578.0, -4187.6), bays=4, depth=2.4,
                              occupied=[0, 2, 3], box=box, seed=61)

    # NEW Cycle 3: terrain-levelled east-side parking-bay aprons along Waitzstrasse (6 aprons, 17 stalls)
    # Cycle 4: first two SV-front aprons seat a full-detail sculpted car (sculpted_pick=0); rest stay lean
    east_bays = [
        ((7529.67, -4245.65), (7526.89, -4229.42), 3, [0, 2], 81, 0),
        ((7521.99, -4202.38), (7520.19, -4185.51), 3, [0, 1, 2], 82, 0),
        ((7518.18, -4166.66), (7516.38, -4149.82), 3, [0, 2], 83, None),
        ((7514.45, -4131.13), (7512.71, -4114.42), 3, [1, 2], 84, None),
        ((7510.78, -4096.32), (7508.58, -4079.71), 3, [0, 2], 85, None),
        ((7508.43, -4078.70), (7506.81, -4067.83), 2, [1], 86, None),
    ]
    east_cars_ok = 0
    for p0, p1, nb, occ, seed, spick in east_bays:
        if add_parking_bay_with_cars(scene, p0, p1, bays=nb, depth=2.05, occupied=occ, box=box, seed=seed, sculpted_pick=spick):
            east_cars_ok += len(occ)
    print(f"  [block 6] east Waitzstrasse parking aprons cars added={east_cars_ok}")

    # Standalone clear parked cars along Waitzstrasse west side (SV foreground beside Waitz 2/4)
    # Cycle 5: removed two overlapping standalone sculpted cars that collided with bay82 slots; bay82 now seats
    # a full 3rd sculpted foreground car cleanly in bay72 slot idx2 + one relocated sculpted wagon east side.
    car_specs = [
        (7503.1, -4154.6, -95.5, "van", (232, 234, 236), False),
        (7500.5, -4127.7, -95.5, "sedan", (86, 90, 94), False),
        (7502.5, -4145.0, -90.0, "wagon", (204, 198, 186), False),
        (7520.0, -4150.0, -95.5, "sedan", (60, 98, 64), False),
    ]
    cars_added = 0
    for cx, cz, yaw, st, col, sculpt in car_specs:
        if add_parked_car_safe(scene, cx, cz, yaw, style=st, color=col, box=box, polys=polys, full_sculpted=sculpt):
            cars_added += 1
    print(f"  [block 6] standalone parked cars added={cars_added}/{len(car_specs)}")

    # Timber garden-fence accents along Waitzstrasse front gardens (short clear runs)
    for p0, p1 in [((7536.0, -4196.5), (7548.0, -4194.8)), ((7548.0, -4194.8), (7560.0, -4193.0)),
                   ((7518.0, -4152.0), (7517.5, -4145.0))]:
        add_wood_fence_run(scene, p0, p1, height=1.0, pad_asp=0.65)
    add_bike_rack(scene, 7522.5, -4210.0, yaw_deg=171.0, n_hoops=3)

    # Street-tree rows with Baumscheiben along Waitzstrasse & Bergshaeuser
    tree_row = [
        (7508.3, -4194.8), (7506.2, -4172.9), (7504.1, -4151.0), (7502.0, -4129.1), (7499.8, -4107.2),
        (7498.9, -4097.9), (7497.6, -4087.0), (7496.3, -4076.1),
        (7529.1, -4202.4), (7551.0, -4199.6), (7572.8, -4196.8),
        (7565.0, -4150.0), (7550.0, -4120.0), (7535.0, -4090.0),
    ]
    for i, (tx, tz) in enumerate(tree_row):
        add_tree_safe(scene, tx, tz, species="linden" if i % 2 == 0 else "oak", scale=0.86 + (i % 3) * 0.05,
                      yaw_deg=25.0 + i * 43, box=box, polys=polys, with_pit=True)
    # Cycle 5: 3 extra validated native trees in B6 side lanes (zero GLB tris)
    for i, (tx, tz) in enumerate([(7592.1, -4016.3), (7584.0, -4004.6), (7563.1, -4033.4)]):
        add_tree_safe(scene, tx, tz, species=("linden", "oak", "conifer")[i % 3], scale=0.88, yaw_deg=40.0 + i * 37,
                      box=box, polys=polys, with_pit=(i == 0))

    # Cycle 6: NVV stop sidewalk micro-furniture + front-garden walls/hedges along Waitzstrasse & Bergshaeuser
    nvv_bin_ok = sum(1 for bx_, bz_, byaw in [(7537.5, -4214.0, 171.0), (7520.6, -4213.2, 171.0)]
                     if add_litter_bin(scene, bx_, bz_, yaw_deg=byaw))
    vit_ok = 1 if add_timetable_vitrine(scene, 7529.5, -4210.6, yaw_deg=171.0) else 0
    rack2_ok = 1 if add_bike_rack(scene, 7539.5, -4212.0, yaw_deg=171.0, n_hoops=3) else 0
    print(f"  [block 6] NVV micro-furniture: bins={nvv_bin_ok}/2 vitrine={vit_ok}/1 rack2={rack2_ok}/1")
    garden_walls = [
        # Waitzstr 2 & Waitzstr 4 front-garden walls (gaps at entry paths, hedges alongside)
        ((7504.6, -4179.0), (7504.6, -4175.4), "plaster_warm_de", "plaster_cream_de"),
        ((7504.6, -4172.7), (7504.6, -4170.5), "plaster_warm_de", "plaster_cream_de"),
        ((7504.6, -4169.3), (7504.6, -4166.4), "KS041_PlasterSagePBR", "granite_de"),
        ((7504.6, -4164.3), (7504.6, -4161.4), "KS041_PlasterSagePBR", "granite_de"),
        # Bergsh 26 south + west front-garden walls (gap at portal steps)
        ((7543.1, -4211.9), (7546.1, -4211.8), "KS041_PlasterOchrePBR", "granite_de"),
        ((7548.6, -4211.7), (7552.1, -4211.5), "KS041_PlasterOchrePBR", "granite_de"),
        ((7540.9, -4222.2), (7540.9, -4218.2), "KS041_PlasterOchrePBR", "granite_de"),
        ((7540.9, -4217.4), (7540.9, -4214.9), "KS041_PlasterOchrePBR", "granite_de"),
        # Waitzstr mid-block & Bergsh 25/225 garden walls
        ((7540.0, -4190.8), (7540.0, -4183.2), "plaster_cream_de", "granite_de"),
        ((7500.6, -4126.0), (7501.0, -4120.0), "plaster_warm_de", "plaster_cream_de"),
        ((7500.2, -4105.0), (7500.8, -4098.5), "KS041_PlasterRosePBR", "granite_de"),
        ((7554.2, -4211.6), (7557.2, -4211.3), "KS041_PlasterSagePBR", "granite_de"),
        ((7559.0, -4211.1), (7564.5, -4210.5), "KS041_PlasterSagePBR", "granite_de"),
    ]
    gw_ok = 0
    for i_gw, (a_, b_, wm_, cm_) in enumerate(garden_walls):
        if add_front_garden_wall(scene, a_, b_, height=0.62, wall_mat=wm_, cap_mat=cm_, pad_asp=0.40, with_piers=(i_gw % 2 == 0)):
            gw_ok += 1
    print(f"  [block 6] front-garden walls added={gw_ok}/{len(garden_walls)}")
    _front_hedges = [
        ([(7506.2, -4184.0), (7506.4, -4180.4)], 0.88, 0.46, 471),
        ([(7506.6, -4169.6), (7506.6, -4167.6)], 0.86, 0.44, 472),
        ([(7505.4, -4160.8), (7505.6, -4158.8)], 0.86, 0.44, 473),
        ([(7543.4, -4212.4), (7546.0, -4212.3)], 0.90, 0.46, 474),
        ([(7548.8, -4212.2), (7551.8, -4212.0)], 0.90, 0.46, 475),
        ([(7541.2, -4221.6), (7541.2, -4218.4)], 0.90, 0.46, 476),
        ([(7507.8, -4226.0), (7508.1, -4222.4)], 0.88, 0.46, 477),
        ([(7554.5, -4211.1), (7558.0, -4210.8)], 0.88, 0.46, 478),
        ([(7505.2, -4169.6), (7505.2, -4166.2)], 0.86, 0.44, 479),
    ]
    fh_ok = sum(1 for pts_, h_, w_, sd_ in _front_hedges
                if add_hedge_leaf_only(scene, pts_, height=h_, width=w_, seed=sd_, pad_min=0.48, pad_extra=0.25, sample_pad=0.44))
    print(f"  [block 6] front-garden hedges added={fh_ok}/{len(_front_hedges)}")

    _add_lod2_rest(scene, gt, 6, hero_ids, rich_ids=rich_ids, recessed_map=recessed_map,
                   rich_cfg_map=rich_cfg_map, tri_budget=60000, min_area=5.0)
    scatter_trees(scene, 9, box, seed=4106, bld_centers=_block_building_centers(gt, 6), polys=polys, min_sep=9.5)

    glb_path = os.path.join(LANDMARKS_DIR, f"{GLB_B6}.glb")
    ok, rep = scene.build_and_verify(glb_path, max_mib=2.14, raise_on_fail=False)
    print(f"[{GLB_B6}] ok={ok} size={rep.get('size_mib')} tris={rep.get('triangles') or rep.get('tris')} road_hits={rep.get('road_hits')} lev={rep.get('max_levitation')} trees={len(rep.get('tree_instances') or [])}")
    return {"scene": scene, "id": GLB_B6, "name": "KS-041 SE Waitzstrasse & Bergshaeuser Residential", "glb": glb_path, "report": rep, "extra_masks": _block_masks(6)}


def main():
    os.makedirs(LANDMARKS_DIR, exist_ok=True)
    os.makedirs(BUILD_DIR, exist_ok=True)
    os.makedirs(EXPORTS_DIR, exist_ok=True)
    gt = kbk.load_sector_gt(SECTOR_ID)
    tiles = ksh._tiles_for_bbox(*gt["bbox"], pad_m=120.0)
    specs = []
    for builder in (build_block_1, build_block_2, build_block_3, build_block_4, build_block_5, build_block_6):
        spec = builder(gt, tiles)
        if not spec["report"].get("ok", False):
            print(f"[WARN] {spec['id']} build_and_verify issues: {spec['report'].get('issues') or spec['report'].get('errors')}")
        specs.append(spec)

    res = kbk.register_sector_scenes(SECTOR_ID, specs, supersedes=SUPERSEDES)
    print("Registered sector scenes:", json.dumps({
        k: (len(v) if isinstance(v, list) else v) for k, v in res.items() if k in ("entries", "glbs", "total_masks", "landmarks_json")
    }))
    # Clean up legacy Cycle-1 GLBs no longer registered
    new_names = {f"{s['id']}.glb" for s in specs}
    for legacy in LEGACY_GLBS:
        if legacy in new_names:
            continue
        lp = os.path.join(LANDMARKS_DIR, legacy)
        if os.path.exists(lp):
            try:
                os.remove(lp)
                print("Removed legacy GLB:", legacy)
            except Exception as e:
                print("Legacy remove warn:", e)

    summary_path = os.path.join(BUILD_DIR, "cycle6_build_summary.json")
    with open(summary_path, "w", encoding="utf-8") as f:
        json.dump({
            "sector_id": SECTOR_ID,
            "cycle": 6,
            "specs": [{
                "id": s["id"], "glb": s["glb"],
                "ok": s["report"].get("ok"),
                "size_mib": s["report"].get("size_mib"),
                "tris": s["report"].get("tris") or s["report"].get("triangles"),
                "road_hits": s["report"].get("road_hits"),
                "max_levitation": s["report"].get("max_levitation"),
                "wheel_sink": s["report"].get("wheel_sink"),
                "tree_instances": len(s["report"].get("tree_instances") or s["scene"].tree_instances or []),
            } for s in specs],
        }, f, indent=2)
    print("Saved summary:", summary_path)


if __name__ == "__main__":
    main()
