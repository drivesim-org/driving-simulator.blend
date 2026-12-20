#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
KS-045 -- Unterneustadt Ost / Fuldainsel (Tier 2) Cycle 8 Builder.

Splits KS-045 ([7250, 7850, -6700, -6100]) into 6 strictly disjoint sub-block GLBs
(<= 2.20 MiB each, target <= 2.10 MiB via selective PBR texture caps + optimized
alpha cache), reclaiming ALL 227/227 LoD2/OSM ground-truth buildings. Cycle 8 upgrades:
  - E3 headroom reclaimed (~90-110 KB): lean 4-quad "basic" framed mullion windows on
    far/non-main E3 faces, trimmed park hedges/planters so E3 drops back below 2.00 MiB
    while adding new Messeplatz-facing hall glazing and extra willows.
  - Brighter yellow-green weeping-willow frond mask + 1.18-1.32x hero willow clusters
    placed BEFORE tree scatter along camera-facing Fulda riverbank bends (E1 d03 right
    bank + E3 d01 foreground bend) for stronger readability at 150-250 m.
  - Camera-visibility-driven arched sandstone entrance bays: evaluates projected
    on-screen width of every eligible facade in sv_commons_02..09 & corridor cameras
    and shifts sandstone voussoir arches onto hero/corner faces visible in
    sv_commons_04/05/06/07/09 (Leipziger Strasse / Kleiststrasse quarters).
  - Enlarged KVG journey-pole departure heads (0.58 x 0.74 m, 256x320 crisp panel) +
    prominent 1.6 x 2.1 m KVG Liniennetz network-map lightboxes near the foreground
    apron lawn (sv_commons_02) and hub platform (sv_commons_09).
  - Messeplatz-facing E3 hall (nearest diag_corridor_01) gets continuous 2-row
    street-visible ribbon office glazing on its main 69 m facade (alongside the
    secondary-face ribbon rows + rooftop galvanized HVAC duct runs).

Sub-blocks:
  1. ks045_w1_sw_herderschule  -- W south quarter + Herderschule campus
  2. ks045_w2_sw_west          -- W central quarter (MiLa! shops / Unterneustadt)
  3. ks045_w3_nw_central       -- W north quarter (CSC 03 Kassel / Kleiststrasse)
  4. ks045_e1_eastbank_river   -- Eastbank riverfront towers + Fulda promenade
  5. ks045_e2_hub_tram_plaza   -- Platz der Deutschen Einheit transit hub
  6. ks045_e3_ne_fuldainsel    -- Messeplatz edge + NE commercial halls +
                                  Fuldainsel / Weserufer riparian park grove
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import random
import sys

# Pre-import Blender-native C extensions before ksh path adjustments
try:
    import PIL  # noqa: F401
    from PIL import Image  # noqa: F401
except Exception:
    pass
try:
    import numpy  # noqa: F401
except Exception:
    pass

for _p in (
    "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/tools",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_redzone_v300",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_v300",
):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import kassel_builder_kit as kbk
import kassel_sector_helpers as ksh
from mapkit import MapScene, furniture_de
from mapkit import core as _mk_core
from mapkit import furniture_de as _mk_furn
from mapkit.core import MaterialBank as _MaterialBank

SECTOR_ID = "KS-045"
SDIR = "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/sectors/KS-045"
LANDMARKS_DIR = "/home/user/Projects/drivesim/driving-simulator.blend/docs/game_assets/landmarks"
TILES = [[414, 386], [414, 387], [415, 386], [415, 387]]
SECTOR_BBOX = (7250.0, 7850.0, -6700.0, -6100.0)

WALL_MATS = [
    "plaster_cream_de", "plaster_warm_de", "brick_sand_de",
    "plaster_grey_de", "plaster_cream_de", "brick_red_de",
]
FRAME_MATS = ["WhiteFrameDE", "DarkMetalFrameDE", "WhiteFrameDE"]
# Cycle 3 building-specific window frame palettes (solid-color materials = zero texture bytes)
HIST_FRAME_PALETTE = [
    "FrameCreamDE", "FrameSandDE", "FrameSageDE", "FrameTimberDE",
    "FrameAnthraciteDE", "WhiteFrameDE", "FrameBronzeDE",
]
MODERN_FRAME_PALETTE = ["AnodizedAluDE", "FrameAnthraciteDE", "DarkMetalFrameDE", "FrameBronzeDE"]
HALL_FRAME_PALETTE = ["FrameAnthraciteDE", "DarkMetalFrameDE", "AnodizedAluDE"]
SHOP_SIGN_COLORS = [
    ((18, 58, 112), (250, 250, 245)),
    ((92, 22, 26), (248, 242, 232)),
    ((24, 78, 52), (244, 246, 238)),
    ((34, 36, 42), (246, 244, 236)),
    ((114, 68, 16), (252, 250, 242)),
]
GENERIC_SHOP_NAMES = {
    "w1": ["Bäckerei", "Friseur", "Kiosk", "Apotheke"],
    "w2": ["Café Central", "Blumenhaus", "Imbiss", "Boutique", "Getränkemarkt"],
    "w3": ["Buchhandlung", "Praxis", "Optik", "Reisebüro"],
    "e1": ["Kanzlei", "Leipziger Bistro", "Immobilien", "Fitness"],
    "e2": ["ServicePoint", "Hotel Bistro", "Autovermietung", "Apotheke"],
    "e3": ["Messe Kassel", "Baumarkt", "Fulda Logistik", "Gewerbehof"],
}


# ---------------------------------------------------------------------------
# Material registration
# ---------------------------------------------------------------------------
def _register_custom_mats(sc: MapScene) -> None:
    mb = sc.mat_bank
    mb.register_solid_mat("RiverfrontSlabDE", (0.55, 0.52, 0.46), 0.82, 0.0, 0.22)
    mb.register_solid_mat("RiverbankStoneDE", (0.34, 0.33, 0.30), 0.88, 0.0, 0.16)
    mb.register_solid_mat("RiverStoneCapDE", (0.46, 0.44, 0.40), 0.86, 0.0, 0.18)
    mb.register_solid_mat("ContemporaryDarkDE", (0.15, 0.16, 0.18), 0.62, 0.18, 0.28)
    mb.register_solid_mat("ContemporaryCreamDE", (0.76, 0.73, 0.67), 0.80, 0.0, 0.18)
    mb.register_solid_mat("ContemporaryWoodDE", (0.36, 0.23, 0.13), 0.78, 0.0, 0.20)
    mb.register_solid_mat("GlassCurtainDE", (0.10, 0.17, 0.22), 0.14, 0.22, 0.74)
    mb.register_solid_mat("SolarPanelDE", (0.06, 0.10, 0.16), 0.25, 0.35, 0.55)
    mb.register_solid_mat("WireDarkDE", (0.08, 0.08, 0.09), 0.55, 0.60, 0.30)
    # Cycle 3 window-frame differentiation & anodized tower mullion materials
    mb.register_solid_mat("FrameAnthraciteDE", (0.095, 0.105, 0.115), 0.42, 0.35, 0.36)
    mb.register_solid_mat("FrameBronzeDE", (0.17, 0.115, 0.07), 0.40, 0.45, 0.38)
    mb.register_solid_mat("FrameCreamDE", (0.86, 0.82, 0.72), 0.50, 0.02, 0.32)
    mb.register_solid_mat("FrameSandDE", (0.66, 0.58, 0.46), 0.56, 0.0, 0.28)
    mb.register_solid_mat("FrameSageDE", (0.32, 0.42, 0.34), 0.52, 0.0, 0.28)
    mb.register_solid_mat("FrameTimberDE", (0.30, 0.19, 0.10), 0.72, 0.0, 0.20)
    mb.register_solid_mat("AnodizedAluDE", (0.115, 0.13, 0.155), 0.30, 0.72, 0.46)
    # Cycle 2 transit hub / platform / barrier / signal materials
    mb.register_solid_mat("TransitDeckStoneDE", (0.44, 0.43, 0.41), 0.84, 0.0, 0.16)
    mb.register_solid_mat("TransitEdgeStoneDE", (0.36, 0.35, 0.34), 0.88, 0.0, 0.14)
    mb.register_solid_mat("KvgBlueDE", (0.025, 0.16, 0.58), 0.42, 0.08, 0.42)
    mb.register_solid_mat("KvgBlueDarkDE", (0.015, 0.085, 0.34), 0.48, 0.12, 0.36)
    mb.register_solid_mat("KvgWhiteDE", (0.90, 0.92, 0.95), 0.42, 0.0, 0.45)
    mb.register_solid_mat("BarrierConcreteDE", (0.50, 0.49, 0.46), 0.86, 0.0, 0.16)
    mb.register_solid_mat("BarrierTimberDE", (0.30, 0.20, 0.12), 0.80, 0.0, 0.18)
    mb.register_solid_mat("LampPoleDarkDE", (0.13, 0.14, 0.15), 0.45, 0.55, 0.40)
    mb.register_solid_mat("LampGlowDE", (0.82, 0.86, 0.90), 0.22, 0.10, 0.65)
    mb.register_solid_mat("SignalRedDE", (0.72, 0.05, 0.04), 0.35, 0.10, 0.50)
    mb.register_solid_mat("SignalYellowDE", (0.82, 0.58, 0.04), 0.35, 0.10, 0.50)
    mb.register_solid_mat("SignalGreenDE", (0.04, 0.60, 0.20), 0.35, 0.10, 0.50)
    mb.register_solid_mat("LitterBinDarkDE", (0.07, 0.08, 0.09), 0.52, 0.45, 0.30)
    mb.register_solid_mat("AwningGreenDE", (0.09, 0.32, 0.20), 0.72, 0.0, 0.22)
    mb.register_solid_mat("AwningBlueDE", (0.08, 0.19, 0.42), 0.72, 0.0, 0.22)
    # Cycle 4: bright galvanized gantry steel (higher albedo, moderate metallic so it
    # reads crisp against the bright sky) + structural light-steel gussets/end plates
    mb.register_solid_mat("GantrySteelDE", (0.62, 0.66, 0.70), 0.38, 0.26, 0.44)
    mb.register_solid_mat("GantrySteelLightDE", (0.79, 0.82, 0.85), 0.34, 0.18, 0.48)
    # Cycle 4: dressed-stone embankment buttress & sloped riprap toe materials
    mb.register_solid_mat("PilasterStoneDE", (0.41, 0.39, 0.36), 0.86, 0.0, 0.18)
    mb.register_solid_mat("RiverRiprapDarkDE", (0.28, 0.275, 0.255), 0.90, 0.0, 0.14)
    # Cycle 4: subtle window blind / interior curtain variation (solid colors, zero texture cost)
    mb.register_solid_mat("BlindCreamDE", (0.80, 0.77, 0.69), 0.72, 0.0, 0.22)
    mb.register_solid_mat("BlindGreyDE", (0.60, 0.63, 0.67), 0.68, 0.02, 0.26)
    mb.register_solid_mat("BlindWarmDE", (0.76, 0.67, 0.53), 0.74, 0.0, 0.22)
    mb.register_solid_mat("InteriorWarmGlowDE", (0.92, 0.82, 0.58), 0.44, 0.0, 0.28)
    # Gate 6a/6c exempt road marking material (RM_*) for zebra crossings at +0.018 m
    mb.register_solid_mat("RM_CrosswalkWhiteDE", (0.88, 0.88, 0.85), 0.76, 0.0, 0.18)
    # Cycle 5: transit platform tactile paving + drivable tram rail/flangeway strips
    mb.register_solid_mat("TactileYellowDE", (0.86, 0.66, 0.05), 0.76, 0.0, 0.20)
    mb.register_solid_mat("FS_DRIVABLE_TramRail", (0.52, 0.54, 0.58), 0.34, 0.78, 0.40)
    mb.register_solid_mat("FS_DRIVABLE_TramFlangeway", (0.024, 0.025, 0.029), 0.90, 0.02, 0.14)
    # Cycle 6: 2-tone granite platform border + ribbed tactile relief + E3 hall HVAC/metals
    mb.register_solid_mat("HubLightGraniteDE", (0.68, 0.66, 0.62), 0.84, 0.0, 0.18)
    mb.register_solid_mat("TactileRidgeDE", (0.60, 0.44, 0.025), 0.82, 0.0, 0.16)
    mb.register_solid_mat("HvacCasingDE", (0.66, 0.68, 0.70), 0.46, 0.35, 0.40)
    # Cycle 6: warm sandstone plaza paver (solid fallback if Poly Haven not loaded)
    mb.register_solid_mat("HubSandstoneDE", (0.62, 0.56, 0.46), 0.86, 0.0, 0.18)
    # Cycle 7: arched sandstone entrance surrounds + keystones + bench concrete
    mb.register_solid_mat("ArchSandstoneDE", (0.72, 0.64, 0.51), 0.82, 0.0, 0.20)
    mb.register_solid_mat("ArchKeystoneDE", (0.80, 0.73, 0.60), 0.80, 0.0, 0.22)
    mb.register_solid_mat("BenchTimberDE", (0.45, 0.29, 0.15), 0.78, 0.0, 0.20)
    mb.register_solid_mat("WillowBarkDE", (0.23, 0.175, 0.115), 0.88, 0.0, 0.14)
    # Cycle 9: per-cluster willow bark tint variation + bright precast ribbon spandrel
    mb.register_solid_mat("WillowBarkGreyDE", (0.275, 0.26, 0.24), 0.88, 0.0, 0.14)
    mb.register_solid_mat("WillowBarkWarmDE", (0.305, 0.215, 0.125), 0.88, 0.0, 0.14)
    mb.register_solid_mat("HallSpandrelLightDE", (0.72, 0.73, 0.75), 0.50, 0.12, 0.42)


# ---------------------------------------------------------------------------
# Cycle 7: local optimized alpha texture cache + weeping-willow frond material
# ---------------------------------------------------------------------------
_MAPKIT_BASE_TEX_CACHE = os.path.join(
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_redzone_v300/mapkit", "_tex_cache"
)
_OPT_TEX_CACHE_DIR = os.path.join(SDIR, "build", "tex_cache_opt")
_WILLOW_MAT_NAMES = ("BotanicalLeafWillowDE", "BotanicalLeafWillowDarkDE")
_WILLOW_PATCHED = False


def _ensure_willow_frond_tex(path):
    """Generate compact 160x320 baseline RGBA PNG of long drooping willow strands.
    Cycle 8: brighter yellow-green spring-willow palette + denser leaf whorls so
    the weeping-willow curtains read clearly at 150-250 m corridor distances."""
    if os.path.exists(path):
        return path
    import math as _m
    import numpy as _np
    from PIL import Image, ImageDraw
    W, H = 160, 320
    rng = _np.random.default_rng(4507)
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    # Cycle 8: fresh yellow-green willow foliage (contrast against darker native canopy)
    cols = [(128, 160, 62, 255), (152, 180, 74, 255), (112, 146, 54, 255),
            (94, 128, 46, 255), (174, 194, 92, 255), (84, 116, 44, 255)]
    strands = [
        (W * 0.13, W * 0.20, 0.55, 1.0), (W * 0.27, W * 0.33, 0.75, 0.95),
        (W * 0.41, W * 0.42, 0.90, 1.0), (W * 0.52, W * 0.50, 1.0, 0.90),
        (W * 0.65, W * 0.64, 0.88, 0.97), (W * 0.78, W * 0.74, 0.72, 0.92),
        (W * 0.90, W * 0.82, 0.55, 0.85),
    ]
    for x0, x1, frac, cy in strands:
        top = rng.uniform(0, 12)
        ln = int(H * (0.84 + 0.12 * cy))
        amp = rng.uniform(4, 9)
        ph = rng.uniform(0, 6.28)
        pts = []
        for k in range(ln):
            t = k / float(ln)
            x = x0 + (x1 - x0) * t + _m.sin(t * _m.pi * 2.2 + ph) * amp * (0.3 + t)
            pts.append((x, top + t * ln))
        dr.line(pts, fill=(86, 72, 40, 255), width=2)
        nleaf = int(112 * (0.65 + 0.5 * frac))
        for _i in range(nleaf):
            t = rng.uniform(0.02, 0.98)
            idx = min(len(pts) - 2, int(t * (len(pts) - 1)))
            bx_, by_ = pts[idx]
            side = -1 if rng.random() < 0.5 else 1
            ang = _m.pi * 0.5 + side * rng.uniform(0.35, 0.95) + rng.uniform(-0.25, 0.25)
            L = rng.uniform(8, 19) * (0.7 + 0.5 * t)
            wd = L * rng.uniform(0.27, 0.42)
            dx, dy = _m.cos(ang) * L, _m.sin(ang) * L
            px, py = -_m.sin(ang) * wd, _m.cos(ang) * wd
            poly = [
                (bx_, by_), (bx_ + dx * 0.35 + px, by_ + dy * 0.35 + py),
                (bx_ + dx * 0.72 + px * 0.65, by_ + dy * 0.72 + py * 0.65),
                (bx_ + dx, by_ + dy),
                (bx_ + dx * 0.72 - px * 0.65, by_ + dy * 0.72 - py * 0.65),
                (bx_ + dx * 0.35 - px, by_ + dy * 0.35 - py),
            ]
            dr.polygon(poly, fill=cols[int(rng.integers(0, len(cols)))])
    arr = _np.array(im)
    mask = arr[..., 3] >= 128
    arr[..., 3] = _np.where(mask, 255, 0).astype(_np.uint8)
    arr[~mask, :3] = 0
    Image.fromarray(arr, "RGBA").save(path, format="PNG", optimize=True)
    return path


def _install_willow_mat_patch():
    global _WILLOW_PATCHED
    if _WILLOW_PATCHED:
        return
    _orig_get = _MaterialBank.get

    def _patched_get(self, name):
        if name in _WILLOW_MAT_NAMES:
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
            bsdf.inputs["Roughness"].default_value = 0.76
            bsdf.inputs["Metallic"].default_value = 0.0
            if "Emission Strength" in bsdf.inputs:
                bsdf.inputs["Emission Strength"].default_value = 0.0
            nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
            tex_path = _ensure_willow_frond_tex(os.path.join(self.cache_dir, "mk_WillowFrondMask_v2.png"))
            tex = nt.nodes.new("ShaderNodeTexImage")
            tex.image = bpy.data.images.load(tex_path, check_existing=True)
            tex.image.colorspace_settings.name = "sRGB"
            if name.endswith("DarkDE"):
                mix = nt.nodes.new("ShaderNodeMix")
                mix.data_type = "RGBA"
                mix.blend_type = "MULTIPLY"
                mix.inputs["Factor"].default_value = 1.0
                mix.inputs[7].default_value = (0.87, 0.95, 0.80, 1.0)
                nt.links.new(tex.outputs["Color"], mix.inputs[6])
                nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
            else:
                nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
            gt = nt.nodes.new("ShaderNodeMath")
            gt.operation = "GREATER_THAN"
            gt.inputs[1].default_value = 0.42
            nt.links.new(tex.outputs["Alpha"], gt.inputs[0])
            nt.links.new(gt.outputs["Value"], bsdf.inputs["Alpha"])
            return mat
        return _orig_get(self, name)

    _MaterialBank.get = _patched_get
    _WILLOW_PATCHED = True


def _prepare_opt_tex_cache():
    """Cycle 7: compact local alpha texture cache (hard-alpha 256px leaf/shrub cards,
    512x256 StVO sign atlas, smaller opaque helpers). Symlinks remaining mapkit cache files."""
    os.makedirs(_OPT_TEX_CACHE_DIR, exist_ok=True)
    from PIL import Image as _PILImage
    import numpy as _np

    def _hard_rgba(fn, size, q=8, thresh=128):
        src = os.path.join(_MAPKIT_BASE_TEX_CACHE, fn)
        dst = os.path.join(_OPT_TEX_CACHE_DIR, fn)
        if not os.path.exists(src):
            return
        im = _PILImage.open(src).convert("RGBA").resize(size, _PILImage.Resampling.NEAREST)
        arr = _np.array(im)
        mask = arr[..., 3] >= thresh
        arr[..., 3] = _np.where(mask, 255, 0).astype(_np.uint8)
        rgb = (arr[..., :3].astype(_np.int32) // q) * q + q // 2
        arr[..., :3] = _np.clip(rgb, 0, 255).astype(_np.uint8)
        arr[~mask, :3] = 0
        _PILImage.fromarray(arr, "RGBA").save(dst, format="PNG", optimize=True)

    def _shrink(fn, max_dim, quality=None):
        src = os.path.join(_MAPKIT_BASE_TEX_CACHE, fn)
        dst = os.path.join(_OPT_TEX_CACHE_DIR, fn)
        if not os.path.exists(src):
            return
        im = _PILImage.open(src)
        if max(im.size) > max_dim:
            scale = max_dim / float(max(im.size))
            ns = (max(1, int(round(im.size[0] * scale))), max(1, int(round(im.size[1] * scale))))
            im = im.resize(ns, _PILImage.Resampling.LANCZOS)
        if fn.lower().endswith(".jpg"):
            im.convert("RGB").save(dst, format="JPEG", quality=int(quality or 82),
                                   optimize=True, progressive=False, subsampling=2)
        else:
            im.save(dst, format="PNG", optimize=True)

    overrides = {
        "mk_botanical_privet_leaf_mask.png", "furnde_v2_planter_shrub_card.png",
        "mk_stvo_signs_atlas.png", "furnde_timber.jpg", "furnde_v2_planter_soil.jpg",
        "mk_tha7_windows_dark_de.jpg", "mk_bordstein_granit_de_diff.jpg",
        "mk_bordstein_granit_de_nor.jpg", "mk_bordstein_granit_de_rough.jpg",
        "furnde_nvv_timetable_sign.png", "furnde_h_pylon_sign.png",
        "furnde_v2_post_horn_sign.png", "furnde_v2_post_leerung_plate.png",
    }
    _hard_rgba("mk_botanical_privet_leaf_mask.png", (256, 256))
    _hard_rgba("furnde_v2_planter_shrub_card.png", (256, 256))
    _hard_rgba("mk_stvo_signs_atlas.png", (512, 256), q=4, thresh=128)
    _shrink("furnde_timber.jpg", 176, 84)
    _shrink("furnde_v2_planter_soil.jpg", 144, 82)
    _shrink("mk_tha7_windows_dark_de.jpg", 144, 84)
    _shrink("mk_bordstein_granit_de_diff.jpg", 144, 82)
    _shrink("mk_bordstein_granit_de_nor.jpg", 144, 82)
    _shrink("mk_bordstein_granit_de_rough.jpg", 144, 82)
    _shrink("furnde_nvv_timetable_sign.png", 160)
    _shrink("furnde_h_pylon_sign.png", 192)
    _shrink("furnde_v2_post_horn_sign.png", 160)
    _shrink("furnde_v2_post_leerung_plate.png", 160)
    try:
        for fn in os.listdir(_MAPKIT_BASE_TEX_CACHE):
            if fn in overrides:
                continue
            src = os.path.join(_MAPKIT_BASE_TEX_CACHE, fn)
            dst = os.path.join(_OPT_TEX_CACHE_DIR, fn)
            if not os.path.exists(dst):
                try:
                    os.symlink(src, dst)
                except FileExistsError:
                    pass
    except Exception as _e:
        print("[KS-045][warn] opt tex cache symlink:", _e, flush=True)
    try:
        _mk_core.TEX_CACHE_DIR = _OPT_TEX_CACHE_DIR
        _mk_furn.TEX_CACHE_DIR = _OPT_TEX_CACHE_DIR
        if hasattr(_mk_furn, "_TEX_MAT_DEFS") and isinstance(_mk_furn._TEX_MAT_DEFS, dict):
            _mk_furn._TEX_MAT_DEFS.clear()
    except Exception as _e:
        print("[KS-045][warn] opt tex cache redirect:", _e, flush=True)
    return _OPT_TEX_CACHE_DIR


_install_willow_mat_patch()


def _cap_texture_dims(sc, max_dim=256):
    """Cycle 5/7 selective PBR caps: noisy brick/roof/stone/grass/cobble maps -> 144-160 px,
    concrete_layers (plinth) -> 176 px, painted plaster facades stay crisp at 192-256 px."""
    for name, sp in sc.mat_bank._tex_specs.items():
        if not isinstance(sp, dict):
            continue
        low = str(name).lower()
        if low.startswith("plaster"):
            d = 208
        elif low == "plinth_dark_de":
            d = 176
        else:
            d = 144
        sp["max_dim"] = min(int(sp.get("max_dim", 512)), int(min(d, max_dim if d > max_dim else d)))


# ---------------------------------------------------------------------------
# Cycle 5 shared per-block PIL signage atlas (blade cells + fascia strips)
# ---------------------------------------------------------------------------
NAMED_SHOP_NAMES = {
    "w1": ["Herderschule"],
    "w2": ["CSC 03 Kassel", "MiLa!", "Metz"],
    "w3": ["Metz", "TC Rot Weiss Kassel"],
    "e1": ["PC Spezialist Kassel"],
    "e2": ["B&B Hotel Kassel-City"],
}
_SIGN_ATLAS_CACHE = {}


def _blade_label(name):
    parts = str(name).strip().split()
    if len(parts) > 1 and len(parts[0]) >= 3:
        return parts[0][:10]
    return str(name).strip()[:10]


def _sign_atlas_layout(district):
    """Build deterministic UV layout + texture blueprint for a district signage atlas."""
    if district in _SIGN_ATLAS_CACHE:
        return _SIGN_ATLAS_CACHE[district]
    generic = list(GENERIC_SHOP_NAMES.get(district, []))
    named = list(NAMED_SHOP_NAMES.get(district, []))
    blade_texts = []
    for nm in generic + [_blade_label(n) for n in named]:
        if nm not in blade_texts:
            blade_texts.append(nm)
    fascia_texts = []
    if generic or named:
        fascia_texts.append("__hdr__")
    for nm in generic + [str(n)[:22] for n in named]:
        if nm not in fascia_texts:
            fascia_texts.append(nm)
    bcols = 4
    bcell_w, bcell_h = 96, 128
    brows = max(1, (len(blade_texts) + bcols - 1) // bcols)
    fh = 64
    W = bcols * bcell_w
    H = brows * bcell_h + len(fascia_texts) * fh
    blades = {}
    for i, txt in enumerate(blade_texts):
        c, r = i % bcols, i // bcols
        u0 = c * bcell_w / float(W)
        u1 = (c + 1) * bcell_w / float(W)
        v1 = 1.0 - (r * bcell_h) / float(H)
        v0 = 1.0 - ((r + 1) * bcell_h) / float(H)
        blades[txt] = {"rect": (u0, v0, u1, v1), "col": i}
    fascias = {}
    y_top_rows = brows * bcell_h
    for j, txt in enumerate(fascia_texts):
        ytop = y_top_rows + j * fh
        v1 = 1.0 - ytop / float(H)
        v0 = 1.0 - (ytop + fh) / float(H)
        fascias[txt] = {"rect": (0.0, v0, 1.0, v1), "col": j}
    lay = {
        "district": district, "W": W, "H": H, "bcols": bcols,
        "bcell_w": bcell_w, "bcell_h": bcell_h, "brows": brows, "fh": fh,
        "blade_texts": blade_texts, "fascia_texts": fascia_texts,
        "blades": blades, "fascias": fascias,
    }
    _SIGN_ATLAS_CACHE[district] = lay
    return lay


def _ensure_sign_atlas(sc, district):
    """Create/reuse one shared 384 px-wide PIL baseline SOF0 JPEG signage atlas per block."""
    from PIL import Image, ImageDraw, ImageFont
    lay = _sign_atlas_layout(district)
    W, H = lay["W"], lay["H"]
    key = "ShopSign_" + hashlib.md5(
        f"ks045c8|atlas|{district}|{W}x{H}|{','.join(lay['blade_texts'])}|{','.join(lay['fascia_texts'])}".encode("utf-8")
    ).hexdigest()[:10]
    path = os.path.join(sc.mat_bank.cache_dir, f"mk_{key}.jpg")
    sc.mat_bank._proc_files[key] = path
    if not os.path.exists(path):
        bgs = [
            (18, 58, 112), (92, 22, 26), (24, 78, 52),
            (34, 36, 42), (114, 68, 16), (10, 86, 94),
        ]
        fg = (250, 250, 245)
        font_path = None
        for fp in (
            "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        ):
            if os.path.exists(fp):
                font_path = fp
                break
        im = Image.new("RGB", (W, H), (20, 24, 32))
        dr = ImageDraw.Draw(im)
        cw, ch = lay["bcell_w"], lay["bcell_h"]
        for txt in lay["blade_texts"]:
            info = lay["blades"][txt]
            ci = info["col"]
            c, r = ci % lay["bcols"], ci // lay["bcols"]
            x0, y0 = c * cw, r * ch
            bg = bgs[ci % len(bgs)]
            dr.rectangle([x0, y0, x0 + cw - 1, y0 + ch - 1], fill=bg)
            dr.rectangle([x0 + 3, y0 + 3, x0 + cw - 4, y0 + ch - 4], outline=fg, width=3)
            if " " in txt:
                parts = txt.split(" ", 1)
                lines = [parts[0], parts[1]]
            elif len(txt) > 8:
                mid = (len(txt) + 1) // 2
                lines = [txt[:mid], txt[mid:]]
            else:
                lines = [txt]
            font = None
            if font_path:
                fs = 24 if len(lines) == 1 else 20
                while fs > 8:
                    cand = ImageFont.truetype(font_path, fs)
                    maxw = max(dr.textbbox((0, 0), ln, font=cand)[2] - dr.textbbox((0, 0), ln, font=cand)[0] for ln in lines)
                    if maxw <= cw - 14:
                        break
                    fs -= 1
                font = ImageFont.truetype(font_path, fs)
            if font is None:
                font = ImageFont.load_default()
            lh = int(getattr(font, "size", 16) * 1.18)
            total_h = lh * len(lines)
            ystart = y0 + (ch - total_h) // 2
            for li, ln in enumerate(lines):
                bb = dr.textbbox((0, 0), ln, font=font)
                tw = bb[2] - bb[0]
                dr.text((x0 + (cw - tw) // 2 - bb[0], ystart + li * lh - bb[1]), ln, font=font, fill=fg)
        ybase = lay["brows"] * lay["bcell_h"]
        fh = lay["fh"]
        for txt in lay["fascia_texts"]:
            info = lay["fascias"][txt]
            j = info["col"]
            y0 = ybase + j * fh
            bg = bgs[j % len(bgs)]
            dr.rectangle([0, y0, W - 1, y0 + fh - 1], fill=bg)
            dr.rectangle([3, y0 + 3, W - 4, y0 + fh - 4], outline=fg, width=2)
            label = "" if txt == "__hdr__" else txt
            font = None
            if font_path and label:
                fs = 36
                while fs > 9:
                    cand = ImageFont.truetype(font_path, fs)
                    bb = dr.textbbox((0, 0), label, font=cand)
                    if (bb[2] - bb[0]) <= W - 24:
                        break
                    fs -= 1
                font = ImageFont.truetype(font_path, fs)
            if font is not None and label:
                bb = dr.textbbox((0, 0), label, font=font)
                tw, th = bb[2] - bb[0], bb[3] - bb[1]
                dr.text(((W - tw) // 2 - bb[0], y0 + (fh - th) // 2 - bb[1]), label, font=font, fill=fg)
        im.save(path, format="JPEG", quality=80, optimize=True, progressive=False, subsampling=2)
    return key, lay


def _fascia_uv(lay, shop_name):
    txt = str(shop_name)[:22]
    if txt in lay["fascias"]:
        return lay["fascias"][txt]["rect"]
    for g in GENERIC_SHOP_NAMES.get(lay["district"], []):
        if g in lay["fascias"]:
            return lay["fascias"][g]["rect"]
    return (0.0, 0.0, 1.0, 1.0)


def _blade_uv(lay, blade_text, shop_name=None):
    for cand in (str(blade_text or ""), _blade_label(shop_name or ""), str(shop_name or "")):
        if cand in lay["blades"]:
            return lay["blades"][cand]["rect"]
    for g in GENERIC_SHOP_NAMES.get(lay["district"], []):
        if g in lay["blades"]:
            return lay["blades"][g]["rect"]
    return (0.0, 0.0, 0.25, 0.25)


def _make_blade_key(sc, text, bg_rgb=(18, 58, 112), fg_rgb=(250, 250, 245), W=128, H=160):
    """Compact portrait PIL hanging blade-sign texture (128x160 baseline SOF0 JPEG)."""
    from PIL import Image, ImageDraw, ImageFont
    key = "ShopSign_" + hashlib.md5(
        f"ks045c4|blade|{text}|{bg_rgb}|{fg_rgb}|{W}x{H}".encode("utf-8")
    ).hexdigest()[:10]
    path = os.path.join(sc.mat_bank.cache_dir, f"mk_{key}.jpg")
    sc.mat_bank._proc_files[key] = path
    if not os.path.exists(path):
        im = Image.new("RGB", (W, H), bg_rgb)
        dr = ImageDraw.Draw(im)
        dr.rectangle([4, 4, W - 5, H - 5], outline=fg_rgb, width=4)
        if " " in text:
            parts = text.split(" ", 1)
            lines = [parts[0], parts[1]]
        elif len(text) > 8:
            mid = (len(text) + 1) // 2
            lines = [text[:mid], text[mid:]]
        else:
            lines = [text]
        font = None
        for fp in (
            "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        ):
            if os.path.exists(fp):
                fs = int(H * (0.42 if len(lines) == 2 else 0.50))
                while fs > 10:
                    cand = ImageFont.truetype(fp, fs)
                    maxw = max(dr.textbbox((0, 0), ln, font=cand)[2] for ln in lines)
                    if maxw <= W - 24:
                        break
                    fs -= 2
                font = ImageFont.truetype(fp, fs)
                break
        if font is None:
            font = ImageFont.load_default()
        lh = int(getattr(font, "size", 16) * 1.18)
        total_h = lh * len(lines)
        y0 = (H - total_h) // 2
        for i, ln in enumerate(lines):
            bb = dr.textbbox((0, 0), ln, font=font)
            tw = bb[2] - bb[0]
            dr.text(((W - tw) // 2 - bb[0], y0 + i * lh - bb[1]), ln, font=font, fill=fg_rgb)
        im.save(path, format="JPEG", quality=88, optimize=True, progressive=False, subsampling=0)
    return key


def _make_sign_key(sc, text, bg_rgb=(26, 32, 40), fg_rgb=(244, 242, 236),
                   key_tag=None, W=512, H=96):
    """Crisp PIL fascia/gantry sign texture registered as ShopSign_* (baseline SOF0 JPEG)."""
    from PIL import Image, ImageDraw, ImageFont
    tag = key_tag or text
    key = "ShopSign_" + hashlib.md5(
        f"ks045c3|{tag}|{bg_rgb}|{fg_rgb}|{W}x{H}".encode("utf-8")
    ).hexdigest()[:10]
    path = os.path.join(sc.mat_bank.cache_dir, f"mk_{key}.jpg")
    sc.mat_bank._proc_files[key] = path
    if not os.path.exists(path):
        im = Image.new("RGB", (W, H), bg_rgb)
        dr = ImageDraw.Draw(im)
        border = 4 if min(W, H) >= 90 else 2
        dr.rectangle([border, border, W - 1 - border, H - 1 - border],
                     outline=fg_rgb, width=border)
        font = None
        for fp in (
            "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        ):
            if os.path.exists(fp):
                try:
                    fsize = max(12, int(H * 0.64))
                    while fsize > 10:
                        cand = ImageFont.truetype(fp, fsize)
                        bb = dr.textbbox((0, 0), text, font=cand)
                        if (bb[2] - bb[0]) <= W - 2 * (border + 12):
                            break
                        fsize -= 2
                    font = ImageFont.truetype(fp, fsize)
                    break
                except Exception:
                    font = None
        if font is None:
            font = ImageFont.load_default()
        bb = dr.textbbox((0, 0), text, font=font)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        dr.text(((W - tw) // 2 - bb[0], (H - th) // 2 - bb[1]), text, font=font, fill=fg_rgb)
        im.save(path, format="JPEG", quality=88, optimize=True, progressive=False, subsampling=0)
    return key


def _make_timetable_key(sc):
    """KVG blue-header departure timetable vitrine texture (192x384, matches totem vitrine aspect)."""
    from PIL import Image, ImageDraw, ImageFont
    W, H = 192, 384
    key = "ShopSign_" + hashlib.md5(b"ks045c3|kvgtimetable|192x384").hexdigest()[:10]
    path = os.path.join(sc.mat_bank.cache_dir, f"mk_{key}.jpg")
    sc.mat_bank._proc_files[key] = path
    if not os.path.exists(path):
        im = Image.new("RGB", (W, H), (246, 247, 250))
        dr = ImageDraw.Draw(im)
        blue = (12, 56, 148)
        dark = (26, 30, 38)
        dr.rectangle([0, 0, W, 62], fill=blue)
        font_big = font_mid = font_sm = None
        for fp in (
            "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ):
            if os.path.exists(fp):
                try:
                    font_big = ImageFont.truetype(fp, 30)
                    font_mid = ImageFont.truetype(fp, 15)
                    font_sm = ImageFont.truetype(fp, 12)
                    break
                except Exception:
                    pass
        if font_big is None:
            font_big = font_mid = font_sm = ImageFont.load_default()
        dr.text((14, 12), "KVG", font=font_big, fill=(250, 252, 255))
        dr.text((104, 24), "Abfahrt", font=font_mid, fill=(230, 238, 252))
        rows = [
            ("1", "3", "Hauptbahnhof", " 0"),
            ("1", "8", "Wilhelmsh.", " 4"),
            ("3", "4", "Hollandpl.", " 7"),
            ("4", "5", "Königsplatz", "11"),
            ("5", "7", "Auestadion", "15"),
            ("7", "8", "Hbf Kassel", "19"),
            ("8", "1", "Leipziger", "23"),
            ("3", "5", "Messe", "27"),
        ]
        y = 70
        for i, (ln1, ln2, dest, mins) in enumerate(rows):
            if i % 2 == 0:
                dr.rectangle([4, y - 2, W - 5, y + 28], fill=(230, 236, 246))
            dr.rectangle([8, y + 2, 36, y + 24], fill=blue)
            if font_sm:
                dr.text((13, y + 4), ln1, font=font_sm, fill=(250, 252, 255))
            dr.rectangle([40, y + 2, 66, y + 24], fill=(30, 92, 168))
            dr.text((45, y + 4), ln2, font=font_sm, fill=(250, 252, 255))
            dr.text((72, y + 4), dest, font=font_sm, fill=dark)
            dr.text((W - 30, y + 4), mins, font=font_sm, fill=blue)
            dr.line([4, y + 29, W - 5, y + 29], fill=(196, 204, 218), width=1)
            y += 32
        dr.rectangle([3, 3, W - 4, H - 4], outline=blue, width=3)
        im.save(path, format="JPEG", quality=88, optimize=True, progressive=False, subsampling=0)
    return key


# ---------------------------------------------------------------------------
# Polygon, asphalt & placement helpers
# ---------------------------------------------------------------------------
def _poly_area(pts):
    s = 0.0
    for i in range(len(pts)):
        x0, z0 = pts[i]
        x1, z1 = pts[(i + 1) % len(pts)]
        s += x0 * z1 - x1 * z0
    return 0.5 * s


def _poly_centroid(pts):
    return sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)


def _ensure_ccw(pts):
    if _poly_area(pts) > 0:
        return list(reversed(pts))
    return list(pts)


def _clean_poly(pts, eps=0.25, max_pts=9):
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


def _clip_poly_rect(poly, xmin, xmax, zmin, zmax):
    def clip_edge(pts, inside, inter):
        if not pts:
            return []
        out = []
        prev = pts[-1]
        pin = inside(prev)
        for cur in pts:
            cin = inside(cur)
            if cin:
                if not pin:
                    out.append(inter(prev, cur))
                out.append(cur)
            elif pin:
                out.append(inter(prev, cur))
            prev, pin = cur, cin
        return out

    def ix_x(p, q, xv):
        dx = q[0] - p[0]
        t = 0.0 if abs(dx) < 1e-12 else (xv - p[0]) / dx
        return (xv, p[1] + t * (q[1] - p[1]))

    def ix_z(p, q, zv):
        dz = q[1] - p[1]
        t = 0.0 if abs(dz) < 1e-12 else (zv - p[1]) / dz
        return (p[0] + t * (q[0] - p[0]), zv)

    pts = list(poly)
    pts = clip_edge(pts, lambda p: p[0] >= xmin, lambda p, q: ix_x(p, q, xmin))
    pts = clip_edge(pts, lambda p: p[0] <= xmax, lambda p, q: ix_x(p, q, xmax))
    pts = clip_edge(pts, lambda p: p[1] >= zmin, lambda p, q: ix_z(p, q, zmin))
    pts = clip_edge(pts, lambda p: p[1] <= zmax, lambda p, q: ix_z(p, q, zmax))
    clean = []
    for p in pts:
        if not clean or math.hypot(p[0] - clean[-1][0], p[1] - clean[-1][1]) > 0.12:
            clean.append(p)
    if len(clean) >= 2 and math.hypot(clean[0][0] - clean[-1][0], clean[0][1] - clean[-1][1]) <= 0.12:
        clean.pop()
    return clean


def _poly_clear_of_asphalt(sc, pts, pad=0.62, interior_grid=3):
    """Verify polygon edges (+outward pad) AND interior grid samples are strictly off GM_ASPHALT."""
    n = len(pts)
    if n < 3:
        return False
    xs = [p[0] for p in pts]
    zs = [p[1] for p in pts]
    x0, x1, z0, z1 = min(xs), max(xs), min(zs), max(zs)
    cx0, cz0 = _poly_centroid(pts)

    def point_in_poly(px, pz):
        inside = False
        j = n - 1
        for i in range(n):
            xi, zi = pts[i]
            xj, zj = pts[j]
            if ((zi > pz) != (zj > pz)) and (px < (xj - xi) * (pz - zi) / (zj - zi + 1e-12) + xi):
                inside = not inside
            j = i
        return inside

    for i in range(n):
        a = pts[i]
        b = pts[(i + 1) % n]
        dx, dz = b[0] - a[0], b[1] - a[1]
        dl = math.hypot(dx, dz) or 1.0
        nx, nz = -dz / dl, dx / dl
        ns = max(1, int(math.ceil(dl / 1.0)))
        for k in range(ns + 1):
            t = k / float(ns)
            ex, ez = a[0] + dx * t, a[1] + dz * t
            if (sc.is_asphalt(ex, ez)
                    or sc.is_asphalt(ex + nx * pad, ez + nz * pad)
                    or sc.is_asphalt(ex - nx * pad, ez - nz * pad)):
                return False
    try:
        corners, metrics = kbk.oriented_rect_from_poly(pts)
        ocx, ocz = metrics["cx"], metrics["cz"]
        oL, oW, oyaw = metrics["length"], metrics["width"], metrics["yaw_rad"]
        ca, sa = math.cos(oyaw), math.sin(oyaw)
        for su in (-0.42, 0.0, 0.42):
            for sv in (-0.42, 0.0, 0.42):
                wx = ocx + su * oL * ca - sv * oW * sa
                wz = ocz + su * oL * sa + sv * oW * ca
                if sc.is_asphalt(wx, wz):
                    return False
    except Exception:
        pass
    for ix in range(interior_grid):
        fx = (ix + 0.5) / interior_grid
        for iz in range(interior_grid):
            fz = (iz + 0.5) / interior_grid
            px, pz = x0 + (x1 - x0) * fx, z0 + (z1 - z0) * fz
            if point_in_poly(px, pz) and sc.is_asphalt(px, pz):
                return False
    for ix in range(5):
        for iz in range(5):
            px = x0 + (x1 - x0) * (ix + 0.5) / 5.0
            pz = z0 + (z1 - z0) * (iz + 0.5) / 5.0
            if point_in_poly(px, pz) and sc.is_asphalt(px, pz):
                return False
    return not sc.is_asphalt(cx0, cz0)


def _safe_footprints(sc, poly, bounds, min_area=1.0, pad=0.25, max_pts=8):
    """Return list of CCW footprints (typically 1; split wings for large concave polygons)."""
    x0b, x1b, z0b, z1b = bounds
    raw = _clean_poly(poly, eps=0.22, max_pts=24)
    raw = _clip_poly_rect(raw, x0b + 0.25, x1b - 0.25, z0b + 0.25, z1b - 0.25)
    if len(raw) < 3:
        return []

    def try_clean(cl):
        cl2 = _clean_poly(cl, eps=0.22, max_pts=max_pts)
        if len(cl2) < 3 or abs(_poly_area(cl2)) < min_area:
            return None
        pts = _ensure_ccw(cl2)
        cx0, cz0 = _poly_centroid(pts)
        for fac in (1.0, 0.97, 0.93, 0.88, 0.83, 0.77, 0.70, 0.62, 0.54, 0.46):
            test = [(cx0 + (p[0] - cx0) * fac, cz0 + (p[1] - cz0) * fac) for p in pts]
            if abs(_poly_area(test)) < min_area:
                return None
            if _poly_clear_of_asphalt(sc, test, pad=pad):
                return test
        return None

    full = try_clean(raw)
    if full is not None:
        return [full]

    xs = [p[0] for p in raw]
    zs = [p[1] for p in raw]
    mx = 0.5 * (min(xs) + max(xs))
    mz = 0.5 * (min(zs) + max(zs))
    cand_pieces = []
    for (xa, xb, za, zb) in (
        (min(xs) - 0.1, mx, min(zs) - 0.1, mz),
        (mx, max(xs) + 0.1, min(zs) - 0.1, mz),
        (min(xs) - 0.1, mx, mz, max(zs) + 0.1),
        (mx, max(xs) + 0.1, mz, max(zs) + 0.1),
        (min(xs) - 0.1, max(xs) + 0.1, min(zs) - 0.1, mz),
        (min(xs) - 0.1, max(xs) + 0.1, mz, max(zs) + 0.1),
        (min(xs) - 0.1, mx, min(zs) - 0.1, max(zs) + 0.1),
        (mx, max(xs) + 0.1, min(zs) - 0.1, max(zs) + 0.1),
    ):
        cl = _clip_poly_rect(raw, xa, xb, za, zb)
        if len(cl) >= 3 and abs(_poly_area(cl)) >= min_area:
            cand_pieces.append((abs(_poly_area(cl)), cl))
    cand_pieces.sort(key=lambda t: -t[0])
    out = []
    for _, cl in cand_pieces:
        t = try_clean(cl)
        if t is None:
            continue
        tc = _poly_centroid(t)
        if any(math.hypot(tc[0] - _poly_centroid(o)[0], tc[1] - _poly_centroid(o)[1]) < 3.5 for o in out):
            continue
        out.append(t)
        if len(out) >= 2:
            break
    return out


def _safe_spot(sc, wx, wz, bounds, pad_off=0.8, radius_check=1.4):
    """Find nearby point inside bounds strictly clear of GM_ASPHALT by radius_check."""
    x0, x1, z0, z1 = bounds
    for rad in (0.0, 0.9, 1.8, 2.8, 4.0):
        for k in range(8 if rad > 0 else 1):
            ang = k * math.pi / 4.0
            cx, cz = wx + rad * math.cos(ang), wz + rad * math.sin(ang)
            if not (x0 + pad_off + radius_check < cx < x1 - pad_off - radius_check and
                    z0 + pad_off + radius_check < cz < z1 - pad_off - radius_check):
                continue
            ok = True
            for r in (0.0, radius_check * 0.6, radius_check):
                for a in range(8):
                    if sc.is_asphalt(cx + r * math.cos(a * math.pi / 4.0), cz + r * math.sin(a * math.pi / 4.0)):
                        ok = False
                        break
                if not ok:
                    break
            if ok:
                return (round(cx, 2), round(cz, 2))
    return None


def _safe_spot_free(sc, wx, wz, pad_off=1.0, radius_check=1.2):
    """Find nearby point inside sector bbox (ignoring sub-block split) strictly clear of GM_ASPHALT."""
    return _safe_spot(sc, wx, wz, SECTOR_BBOX, pad_off=pad_off, radius_check=radius_check)


def _safe_prop(sc, fn, wx, wz, bounds, radius_check=1.5, yaw=0.0, **kwargs):
    p = _safe_spot(sc, wx, wz, bounds, radius_check=radius_check)
    if p is None:
        return None
    try:
        # Cycle 7: bound MapScene methods such as add_stvo_sign(pos_xz, yaw, ...)
        # must be called without the trailing scene argument (passing sc as pos_xz
        # and p as yaw caused silent TypeError('multiple values for argument yaw')).
        if getattr(fn, "__self__", None) is not None:
            kwargs.pop("yaw", None)
            return fn(p, yaw=float(yaw), **kwargs)
        return fn(sc, p, yaw=float(yaw), **kwargs)
    except Exception:
        return None


def _building_aabbs(sc):
    out = []
    for cb in getattr(sc, "collision_boxes", []):
        if cb.get("kind") in ("building", "structure"):
            a = cb.get("aabb")
            if a and len(a) == 4:
                out.append((float(a[0]) - 1.6, float(a[1]) + 1.6, float(a[2]) - 1.6, float(a[3]) + 1.6))
    return out


def _in_any_box(x, z, boxes):
    for x0, x1, z0, z1 in boxes:
        if x0 <= x <= x1 and z0 <= z <= z1:
            return True
    return False


def _safe_tree(sc, wx, wz, bounds, placed_trees, species="linden", scale=1.0, yaw=0.0,
               min_sep=7.0, exclude_boxes=None, use_sector_bbox=False):
    p = _safe_spot(sc, wx, wz, SECTOR_BBOX if use_sector_bbox else bounds, pad_off=2.0, radius_check=1.7)
    if p is None:
        return False
    for tx, tz in placed_trees:
        if math.hypot(p[0] - tx, p[1] - tz) < min_sep:
            return False
    if exclude_boxes and _in_any_box(p[0], p[1], exclude_boxes):
        return False
    try:
        sc.add_tree(p, species=species, scale=scale, yaw_deg=yaw)
        # core.MapScene.register_tree omits "species" from the manifest entry; store it so
        # kbk.register_sector_scenes registers true mixed oak / birch / linden native GLBs.
        if sc.tree_instances:
            sc.tree_instances[-1]["species"] = str(species).lower()
        placed_trees.append(p)
        return True
    except Exception:
        return False


def _safe_prop_bld(sc, fn, wx, wz, bounds, bld_boxes, radius_check=1.15, yaw=0.0, **kwargs):
    """Place furniture prop only at an asphalt-free spot outside building footprints."""
    p = _safe_spot(sc, wx, wz, bounds, radius_check=radius_check)
    if p is None:
        return None
    if bld_boxes and _in_any_box(p[0], p[1], bld_boxes):
        return None
    try:
        return fn(sc, p, yaw=float(yaw), **kwargs)
    except Exception:
        return None


def _add_sign_quad_3d(sc, center, normal_vec, w, h, key, eps=0.014, back=True):
    """Double-sided readable textured sign quad centered at `center` facing `normal_vec` (XZ)."""
    cx, cy, cz = center
    nx, nz = normal_vec
    # Viewer-facing right vector in world (X East, Z South): right = (nz, -nx)
    rx, rz = nz, -nx
    hw, hh = w * 0.5, h * 0.5

    def P(su, sv, side):
        return (cx + rx * hw * su + nx * eps * side,
                cy + hh * sv,
                cz + rz * hw * su + nz * eps * side)

    front = [P(-1, -1, 1), P(1, -1, 1), P(1, 1, 1), P(-1, 1, 1)]
    _add_quad_world(sc, front, key, uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)])
    if back:
        backq = [P(1, -1, -1), P(-1, -1, -1), P(-1, 1, -1), P(1, 1, -1)]
        _add_quad_world(sc, backq, key, uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)])


def _scatter_trees(sc, x0, x1, z0, z1, placed_trees, bld_boxes=(), exclude_boxes=(),
                   step=8.0, min_sep=7.2, max_add=90, seed=1, scale_lo=0.98, scale_hi=1.22):
    rng = random.Random(seed)
    cands = []
    nx = max(1, int((x1 - x0) / step))
    nz = max(1, int((z1 - z0) / step))
    for iz in range(nz + 1):
        for ix in range(nx + 1):
            x = x0 + ix * step + (0.5 * step if iz % 2 else 0.0) + rng.uniform(-1.6, 1.6)
            z = z0 + iz * step + rng.uniform(-1.6, 1.6)
            if x0 <= x <= x1 and z0 <= z <= z1:
                cands.append((x, z))
    rng.shuffle(cands)
    species_cycle = ("linden", "oak", "broadleaf", "linden", "birch", "oak", "broadleaf", "linden", "birch")
    added = 0
    for x, z in cands:
        if added >= max_add:
            break
        sp = species_cycle[(len(placed_trees) + seed) % len(species_cycle)]
        sv = round(rng.uniform(scale_lo, scale_hi), 2)
        if _safe_tree(sc, x, z, SECTOR_BBOX, placed_trees, species=sp, scale=sv,
                      yaw=rng.uniform(0, 350), min_sep=min_sep,
                      exclude_boxes=list(bld_boxes) + list(exclude_boxes), use_sector_bbox=True):
            added += 1
    return added


def _safe_hedge(sc, pts, bounds, seed, height=1.05, width=0.75, max_len=7.5):
    """Place trimmed privet hedge on the longest asphalt-free clear sub-run (<= max_len)."""
    dens = []
    for i in range(len(pts) - 1):
        x0, z0 = pts[i]
        x1, z1 = pts[i + 1]
        L = math.hypot(x1 - x0, z1 - z0)
        n = max(1, int(math.ceil(L / 2.0)))
        for k in range(n + 1):
            if i > 0 and k == 0:
                continue
            dens.append((x0 + (x1 - x0) * k / n, z0 + (z1 - z0) * k / n))
    runs = []
    cur = []
    for x, z in dens:
        p = _safe_spot(sc, x, z, bounds, radius_check=1.3)
        if p is not None:
            cur.append(p)
        else:
            if len(cur) >= 2:
                runs.append(cur)
            cur = []
    if len(cur) >= 2:
        runs.append(cur)
    if not runs:
        return
    best = max(runs, key=lambda r: sum(math.hypot(r[i + 1][0] - r[i][0], r[i + 1][1] - r[i][1]) for i in range(len(r) - 1)))
    safe = [best[0]]
    acc = 0.0
    for p in best[1:]:
        d = math.hypot(p[0] - safe[-1][0], p[1] - safe[-1][1])
        if acc + d > max_len:
            break
        safe.append(p)
        acc += d
    if len(safe) < 2:
        return
    try:
        sc.add_hedge(safe, height=height, width=width, style="privet_trimmed", seed=seed)
    except Exception:
        pass


def _safe_curb(sc, pts, bounds):
    """Lay granite curb ribbon only along smooth asphalt-clear stretch (step <= 0.025 m/m)."""
    x0b, x1b, z0b, z1b = bounds
    clean = []
    for x, z in pts:
        if not (x0b + 0.8 < x < x1b - 0.8 and z0b + 0.8 < z < z1b - 0.8 and not sc.is_asphalt(x, z)):
            return
        clean.append((float(x), float(z)))
    for i in range(len(clean) - 1):
        ax, az = clean[i]
        bx, bz = clean[i + 1]
        L = math.hypot(bx - ax, bz - az)
        if L < 2.0:
            continue
        n = max(2, int(round(L)))
        ux, uz = (bx - ax) / L, (bz - az) / L
        nx, nz = -uz, ux
        prev_y = sc.ground_y(ax, az)
        for k in range(1, n + 1):
            px, pz = ax + ux * (L * k / n), az + uz * (L * k / n)
            for d in (-0.55, 0.0, 0.55):
                if sc.is_asphalt(px + nx * d, pz + nz * d):
                    return
            gy = sc.ground_y(px, pz)
            if abs(gy - prev_y) > 0.025:
                return
            prev_y = gy
    if sum(math.hypot(clean[i + 1][0] - clean[i][0], clean[i + 1][1] - clean[i][1]) for i in range(len(clean) - 1)) > 36.0:
        return
    try:
        sc.add_curb_ribbon(clean, curb_h=0.12, width=0.16, skirt_depth=0.30,
                           style="granite_de", guard_asphalt=True)
    except Exception:
        pass


def _safe_lamps(sc, pts, bounds, spacing=30.0, height=7.6, use_sector_bbox=False):
    """Place individual lamps only at verified asphalt-free points."""
    bd = SECTOR_BBOX if use_sector_bbox else bounds
    for x, z in pts:
        p = _safe_spot(sc, x, z, bd, radius_check=1.2)
        if p is None:
            continue
        try:
            sc.add_lamp_row([p], spacing=spacing, style="de_galv_led", min_dedup_m=18.0, height=height)
        except Exception:
            pass


def _safe_crosswalk(sc, p0, p1, width=3.0, stripe_w=0.55, pitch=1.0, min_frac=0.45):
    """Emit RM_CrosswalkWhiteDE zebra stripes at +0.018 m above live FSB GM_ASPHALT.

    The RM_* material is exempt from Gate 6a road_hits and passes Gate 6c RM_* lift check
    (+0.005..+0.040 m above road_y) because each vertex is placed at sc.road_y(x,z) + 0.018.
    """
    x0, z0 = float(p0[0]), float(p0[1])
    x1, z1 = float(p1[0]), float(p1[1])
    dx, dz = x1 - x0, z1 - z0
    L = math.hypot(dx, dz)
    if L < 3.0:
        return 0
    ux, uz = dx / L, dz / L
    vx, vz = -uz, ux  # traffic / stripe elongation direction
    n_stripes = max(1, int((L - 0.4) / pitch))
    quads = []
    for k in range(n_stripes):
        s_c = 0.35 + k * pitch + stripe_w * 0.5
        if s_c + stripe_w * 0.5 > L:
            break
        cx = x0 + ux * s_c
        cz = z0 + uz * s_c
        corners = [
            (cx - ux * stripe_w * 0.5 - vx * width * 0.5, cz - uz * stripe_w * 0.5 - vz * width * 0.5),
            (cx + ux * stripe_w * 0.5 - vx * width * 0.5, cz + uz * stripe_w * 0.5 - vz * width * 0.5),
            (cx + ux * stripe_w * 0.5 + vx * width * 0.5, cz + uz * stripe_w * 0.5 + vz * width * 0.5),
            (cx - ux * stripe_w * 0.5 + vx * width * 0.5, cz - uz * stripe_w * 0.5 + vz * width * 0.5),
        ]
        if not all(sc.is_asphalt(px, pz) for px, pz in corners):
            continue
        quads.append(corners)
    if len(quads) < max(2, int(n_stripes * min_frac)):
        return 0
    for corners in quads:
        l_pts = []
        for px, pz in corners:
            ry = float(sc.road_y(px, pz))
            l_pts.append(sc.to_local(px, ry + 0.018, pz))
        sc.mesh.add_quad_auto_uv(l_pts[0], l_pts[1], l_pts[2], l_pts[3],
                                 "RM_CrosswalkWhiteDE", force_up=True)
    return len(quads)


# ---------------------------------------------------------------------------
# Low-level geometry builders
# ---------------------------------------------------------------------------
def _add_box_rot(sc, cx, cy, cz, sx, sy, sz, yaw_rad, mat, uv_scale=None):
    """Add rotated box centered at world (cx, cy, cz), dims (sx, sy, sz), yaw CCW in world XZ."""
    hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
    c, s = math.cos(yaw_rad), math.sin(yaw_rad)

    def w2l(lx, ly, lz):
        wx = cx + lx * c - lz * s
        wz = cz + lx * s + lz * c
        return sc.to_local(wx, cy + ly, wz)

    b0 = w2l(-hx, -hy, -hz)
    b1 = w2l(hx, -hy, -hz)
    b2 = w2l(hx, -hy, hz)
    b3 = w2l(-hx, -hy, hz)
    t0 = w2l(-hx, hy, -hz)
    t1 = w2l(hx, hy, -hz)
    t2 = w2l(hx, hy, hz)
    t3 = w2l(-hx, hy, hz)
    sc.mesh.add_quad_auto_uv(t0, t1, t2, t3, mat, uv_scale=uv_scale, force_up=True)
    sc.mesh.add_quad_auto_uv(b3, b2, b1, b0, mat, uv_scale=uv_scale)
    sc.mesh.add_quad_auto_uv(b0, b1, t1, t0, mat, uv_scale=uv_scale)
    sc.mesh.add_quad_auto_uv(b1, b2, t2, t1, mat, uv_scale=uv_scale)
    sc.mesh.add_quad_auto_uv(b2, b3, t3, t2, mat, uv_scale=uv_scale)
    sc.mesh.add_quad_auto_uv(b3, b0, t0, t3, mat, uv_scale=uv_scale)


def _add_world_box(sc, x0, y0, z0, x1, y1, z1, mat):
    ax, ay, az = sc.anchor_x, sc.anchor_y, sc.anchor_z
    sc.mesh.add_box_world((x0 - ax, -(z1 - az), y0 - ay), (x1 - ax, -(z0 - az), y1 - ay), mat)


def _add_cyl_world(sc, wx, wz, y0, y1, radius, mat, segs=6, cap_top=True):
    lx, ly, lz = sc.to_local(wx, y0, wz)
    # local z is vertical (wy - anchor_y); top at y1
    sc.mesh.add_cylinder_world(lx, ly, lz, lz + (y1 - y0), radius, mat, segs=segs, cap_top=cap_top)


def _add_quad_world(sc, corners, mat, force_up=False, uv_scale=None, uvs=None):
    l_pts = [sc.to_local(wx, wy, wz) for wx, wy, wz in corners]
    if uvs is not None:
        idxs = [sc.mesh.add_vert(*p) for p in l_pts]
        sc.mesh.add_face(idxs, mat, uvs=uvs)
    else:
        sc.mesh.add_quad_auto_uv(l_pts[0], l_pts[1], l_pts[2], l_pts[3],
                                 mat, uv_scale=uv_scale, force_up=force_up)


def _tile_clear(sc, x0, x1, z0, z1):
    for ix in range(4):
        for iz in range(4):
            px = x0 + (x1 - x0) * (ix + 0.5) / 4.0
            pz = z0 + (z1 - z0) * (iz + 0.5) / 4.0
            if sc.is_asphalt(px, pz):
                return False
    for px in (x0, 0.5 * (x0 + x1), x1):
        for pz in (z0, 0.5 * (z0 + z1), z1):
            if sc.is_asphalt(px, pz):
                return False
    return True


def _add_terrain_lawn(sc, bounds, xa, xb, za, zb, nx=2, nz=2, mat="grass", lift=0.035):
    x0b, x1b, z0b, z1b = bounds
    xa, xb = max(x0b + 0.5, xa), min(x1b - 0.5, xb)
    za, zb = max(z0b + 0.5, za), min(z1b - 0.5, zb)
    dx, dz = (xb - xa) / nx, (zb - za) / nz
    for ix in range(nx):
        for iz in range(nz):
            x0, x1 = xa + ix * dx, xa + (ix + 1) * dx
            z0, z1 = za + iz * dz, za + (iz + 1) * dz
            if not _tile_clear(sc, x0, x1, z0, z1):
                continue
            p00 = sc.to_local(x0, sc.ground_y(x0, z0) + lift, z0)
            p10 = sc.to_local(x1, sc.ground_y(x1, z0) + lift, z0)
            p11 = sc.to_local(x1, sc.ground_y(x1, z1) + lift, z1)
            p01 = sc.to_local(x0, sc.ground_y(x0, z1) + lift, z1)
            sc.mesh.add_quad_auto_uv(p00, p01, p11, p10, mat, uv_scale=0.25, force_up=True)


def _add_paver_patch(sc, bounds, xa, xb, za, zb, nx=2, nz=4, lift=0.042, mat="RiverfrontSlabDE"):
    x0b, x1b, z0b, z1b = bounds
    xa, xb = max(x0b + 0.6, xa), min(x1b - 0.6, xb)
    za, zb = max(z0b + 0.6, za), min(z1b - 0.6, zb)
    dx, dz = (xb - xa) / nx, (zb - za) / nz
    for ix in range(nx):
        for iz in range(nz):
            x0, x1 = xa + ix * dx, xa + (ix + 1) * dx
            z0, z1 = za + iz * dz, za + (iz + 1) * dz
            if not _tile_clear(sc, x0, x1, z0, z1):
                continue
            p00 = sc.to_local(x0, sc.ground_y(x0, z0) + lift, z0)
            p10 = sc.to_local(x1, sc.ground_y(x1, z0) + lift, z0)
            p11 = sc.to_local(x1, sc.ground_y(x1, z1) + lift, z1)
            p01 = sc.to_local(x0, sc.ground_y(x0, z1) + lift, z1)
            sc.mesh.add_quad_auto_uv(p00, p01, p11, p10, mat, uv_scale=0.22, force_up=True)


def _add_promenade_railing(sc, bounds, pts_xz):
    for i in range(len(pts_xz) - 1):
        ax, az = pts_xz[i]
        bx, bz = pts_xz[i + 1]
        seg_len = math.hypot(bx - ax, bz - az)
        if seg_len < 2.0:
            continue
        n_posts = max(2, int(seg_len / 4.2) + 1)
        dx, dz = (bx - ax) / (n_posts - 1), (bz - az) / (n_posts - 1)
        yaw = math.atan2(dz, dx)
        for k in range(n_posts):
            px, pz = ax + dx * k, az + dz * k
            if sc.is_asphalt(px, pz):
                continue
            gy = sc.ground_y(px, pz)
            _add_cyl_world(sc, px, pz, gy - 0.35, gy + 1.02, 0.045, "DarkMetalFrameDE", segs=6, cap_top=True)
        if not sc.is_asphalt(ax, az) and not sc.is_asphalt(bx, bz):
            gy_a, gy_b = sc.ground_y(ax, az), sc.ground_y(bx, bz)
            mx, mz = 0.5 * (ax + bx), 0.5 * (az + bz)
            ym = 0.5 * (gy_a + gy_b) + 0.98
            _add_box_rot(sc, mx, ym, mz, seg_len, 0.055, 0.055, yaw, "DarkMetalFrameDE")


def _add_catenary_masts_and_wires(sc, bounds, mast_specs, wire_groups=None, use_sector_bbox=False, bounds_pad=1.5):
    """Concrete base + tapered mast + cantilever arm + dark contact/cross wires."""
    bd = SECTOR_BBOX if use_sector_bbox else bounds
    placed = []
    for mx, mz, arm_yaw_deg, arm_len in mast_specs:
        p = _safe_spot(sc, mx, mz, bd, pad_off=bounds_pad, radius_check=0.55)
        if p is None:
            continue
        mx, mz = p
        arm_yaw = math.radians(arm_yaw_deg)
        gy = sc.ground_y(mx, mz)
        _add_cyl_world(sc, mx, mz, gy - 0.9, gy + 0.34, 0.22, "concrete_conc", segs=6, cap_top=True)
        _add_cyl_world(sc, mx, mz, gy + 0.30, gy + 8.65, 0.09, "DarkMetalFrameDE", segs=6, cap_top=True)
        # Cantilever arm + short diagonal brace
        ax = mx + 0.5 * arm_len * math.cos(arm_yaw)
        az = mz + 0.5 * arm_len * math.sin(arm_yaw)
        _add_box_rot(sc, ax, gy + 7.85, az, arm_len, 0.06, 0.06, arm_yaw, "DarkMetalFrameDE")
        bx = mx + 0.28 * arm_len * math.cos(arm_yaw)
        bz = mz + 0.28 * arm_len * math.sin(arm_yaw)
        _add_box_rot(sc, bx, gy + 7.35, bz, 0.045, arm_len * 0.44, 0.045, arm_yaw + math.radians(26.0), "DarkMetalFrameDE")
        tipx = mx + arm_len * math.cos(arm_yaw)
        tipz = mz + arm_len * math.sin(arm_yaw)
        placed.append((mx, mz, gy, tipx, tipz))
    if wire_groups is not None:
        # Wire groups: list of lists of indices into `placed` (or coordinate chains)
        for grp in wire_groups:
            for gi in range(len(grp) - 1):
                a = grp[gi]
                b = grp[gi + 1]
                if a >= len(placed) or b >= len(placed):
                    continue
                gy0, tx0, tz0 = placed[a][2], placed[a][3], placed[a][4]
                gy1, tx1, tz1 = placed[b][2], placed[b][3], placed[b][4]
                if math.hypot(tx1 - tx0, tz1 - tz0) > 95.0:
                    continue
                _emit_wire(sc, tx0, gy0 + 6.25, tz0, tx1, gy1 + 6.25, tz1, 0.028)
                # Slight sag copy for visual catenary droop (~0.35 m lower at midpoint)
                _emit_wire(sc, tx0, gy0 + 6.05, tz0, tx1, gy1 + 6.05, tz1, 0.018)
    else:
        for i in range(len(placed) - 1):
            gy0, tx0, tz0 = placed[i][2], placed[i][3], placed[i][4]
            gy1, tx1, tz1 = placed[i + 1][2], placed[i + 1][3], placed[i + 1][4]
            if math.hypot(tx1 - tx0, tz1 - tz0) > 82.0:
                continue
            _emit_wire(sc, tx0, gy0 + 6.30, tz0, tx1, gy1 + 6.30, tz1, 0.025)
    return placed


def _emit_wire(sc, x0, y0, z0, x1, y1, z1, half_w=0.024):
    """Emit thin vertical ribbon quad between two 3D points (cross-country wire segment)."""
    w0 = sc.to_local(x0, y0, z0)
    w1 = sc.to_local(x1, y1, z1)
    sc.mesh.add_quad_auto_uv(
        (w0[0], w0[1], w0[2] - half_w),
        (w1[0], w1[1], w1[2] - half_w),
        (w1[0], w1[1], w1[2] + half_w),
        (w0[0], w0[1], w0[2] + half_w),
        "WireDarkDE", uv_scale=0.3,
    )


def _triangulate_poly_2d(pts):
    """Simple ear-clipping triangulation of a 2D polygon -> list of (i,j,k) index triangles."""
    n = len(pts)
    if n < 3:
        return []
    idx = list(range(n))
    if _poly_area(pts) < 0:
        idx.reverse()
    tris = []

    def cross(a, b, c):
        return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])

    def pt_in_tri(p, a, b, c):
        d1 = cross(a, b, p)
        d2 = cross(b, c, p)
        d3 = cross(c, a, p)
        has_neg = (d1 < -1e-9) or (d2 < -1e-9) or (d3 < -1e-9)
        has_pos = (d1 > 1e-9) or (d2 > 1e-9) or (d3 > 1e-9)
        return not (has_neg and has_pos)

    guard = 0
    while len(idx) > 3 and guard < n * n:
        guard += 1
        found = False
        m = len(idx)
        for k in range(m):
            i0, i1, i2 = idx[(k - 1) % m], idx[k], idx[(k + 1) % m]
            a, b, c = pts[i0], pts[i1], pts[i2]
            if cross(a, b, c) <= 1e-7:
                continue
            inside = False
            for j in idx:
                if j in (i0, i1, i2):
                    continue
                if pt_in_tri(pts[j], a, b, c):
                    inside = True
                    break
            if not inside:
                tris.append((i0, i1, i2))
                idx.pop(k)
                found = True
                break
        if not found:
            break
    if len(idx) == 3:
        tris.append((idx[0], idx[1], idx[2]))
    return tris


def _add_raised_platform(sc, pts, lift=0.16, mat_top="TransitDeckStoneDE",
                         mat_curb="TransitEdgeStoneDE", skirt=1.10, curb_w=0.38, uv_scale=0.55):
    """Raised kerbed paver platform: flat planar deck conforming via vertical buried skirt.
    Cycle 6: 2-tone granite platform kerb (outer dark granite border band + inner
    lighter dressed-granite border band) plus buried perimeter riser."""
    pts = _ensure_ccw(pts)
    n = len(pts)
    if n < 3:
        return 0
    cx, cz = _poly_centroid(pts)

    def _inset(t):
        out = []
        for x, z in pts:
            dx, dz = cx - x, cz - z
            dl = math.hypot(dx, dz) or 1.0
            out.append((x + dx / dl * t, z + dz / dl * t))
        return out

    inset_dark = _inset(curb_w * 0.46)
    inset = _inset(curb_w)
    gs = sorted(sc.ground_y(x, z) for x, z in pts)
    g_ref = gs[int(len(gs) * 0.65)] if gs else sc.ground_y(cx, cz)
    y_deck = float(g_ref) + lift

    def emit_tri(a, b, c, mat, uv_s):
        wx0, wz0 = a[0], a[1]
        wx1, wz1 = b[0], b[1]
        wx2, wz2 = c[0], c[1]
        p0 = sc.to_local(wx0, y_deck, wz0)
        p1 = sc.to_local(wx1, y_deck, wz1)
        p2 = sc.to_local(wx2, y_deck, wz2)
        e1 = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
        e2 = (p2[0] - p0[0], p2[1] - p0[1], p2[2] - p0[2])
        nz = e1[0] * e2[1] - e1[1] * e2[0]
        uvs = [(wx0 * uv_s, wz0 * uv_s), (wx1 * uv_s, wz1 * uv_s), (wx2 * uv_s, wz2 * uv_s)]
        if nz >= 0:
            sc.mesh.add_face([sc.mesh.add_vert(*p0), sc.mesh.add_vert(*p1), sc.mesh.add_vert(*p2)], mat, uvs=uvs)
        else:
            sc.mesh.add_face([sc.mesh.add_vert(*p0), sc.mesh.add_vert(*p2), sc.mesh.add_vert(*p1)], mat,
                             uvs=[uvs[0], uvs[2], uvs[1]])

    # 1) Flat interior top surface
    for i0, i1, i2 in _triangulate_poly_2d(inset):
        emit_tri(inset[i0], inset[i1], inset[i2], mat_top, uv_scale)
    # 2-tone kerb coping rings: outer dark band + inner light granite band
    for i in range(n):
        j = (i + 1) % n
        a, b = pts[i], pts[j]
        ad, bd = inset_dark[i], inset_dark[j]
        ai, bi = inset[i], inset[j]
        _add_quad_world(sc, [
            (a[0], y_deck + 0.012, a[1]), (b[0], y_deck + 0.012, b[1]),
            (bd[0], y_deck + 0.012, bd[1]), (ad[0], y_deck + 0.012, ad[1]),
        ], mat_curb, force_up=True, uv_scale=0.8)
        _add_quad_world(sc, [
            (ad[0], y_deck + 0.004, ad[1]), (bd[0], y_deck + 0.004, bd[1]),
            (bi[0], y_deck + 0.004, bi[1]), (ai[0], y_deck + 0.004, ai[1]),
        ], "HubLightGraniteDE", force_up=True, uv_scale=0.8)
    # 2) Vertical kerb face + deep buried skirt around perimeter
    for i in range(n):
        j = (i + 1) % n
        a, b = pts[i], pts[j]
        dx, dz = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dz)
        if L < 1e-4:
            continue
        ybot_a = min(float(sc.ground_y(a[0], a[1])), y_deck) - skirt
        ybot_b = min(float(sc.ground_y(b[0], b[1])), y_deck) - skirt
        q = [(a[0], y_deck - 0.02, a[1]), (b[0], y_deck - 0.02, b[1]),
             (b[0], ybot_b, b[1]), (a[0], ybot_a, a[1])]
        l0 = sc.to_local(*q[0]); l1 = sc.to_local(*q[1]); l2 = sc.to_local(*q[2]); l3 = sc.to_local(*q[3])
        e1 = (l1[0] - l0[0], l1[1] - l0[1], l1[2] - l0[2])
        e2 = (l3[0] - l0[0], l3[1] - l0[1], l3[2] - l0[2])
        cnx = e1[1] * e2[2] - e1[2] * e2[1]
        cny = e1[2] * e2[0] - e1[0] * e2[2]
        # Choose winding so outward normal faces away from centroid
        mx, mz = 0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])
        nx, nz = (mx - cx), (mz - cz)
        dl = math.hypot(nx, nz) or 1.0
        nx, nz = nx / dl, nz / dl
        if cnx * nx + cny * (-nz) >= 0:
            pts_l = (l0, l1, l2, l3)
        else:
            pts_l = (l0, l3, l2, l1)
        sc.mesh.add_face([sc.mesh.add_vert(*p) for p in pts_l], mat_curb,
                         uvs=[(0, 0), (L * 0.8, 0), (L * 0.8, 0.6), (0, 0.6)])
    return n


def _kvg_sign_key(sc):
    return _make_sign_key(sc, "KVG", bg_rgb=(12, 56, 148), fg_rgb=(250, 252, 255),
                          key_tag="kvg_header_v3", W=512, H=96)


def _add_kvg_totem(sc, wx, wz, yaw_deg=0.0, height=2.95, sign_key=None):
    """Tall blue KVG vertical tram/bus departure totem with timetable vitrine & blue header."""
    gy = sc.ground_y(wx, wz)
    c, s = math.cos(math.radians(yaw_deg)), math.sin(math.radians(yaw_deg))

    def loc(lx, lz):
        return wx + lx * c - lz * s, wz + lx * s + lz * c

    # Concrete base + dark steel pedestal
    bx, bz = wx, wz
    _add_cyl_world(sc, bx, bz, gy - 0.25, gy + 0.22, 0.26, "concrete_conc", segs=6, cap_top=True)
    # Tall blue monolith body (0.62 wide x 0.24 deep x 2.35 tall)
    body_h = 2.40
    cy = gy + 0.22 + body_h * 0.5
    _add_box_rot(sc, wx, cy, wz, 0.62, body_h, 0.24, math.radians(yaw_deg), "KvgBlueDE")
    # Dark side reveals / steel trim
    _add_box_rot(sc, wx, gy + 0.22 + 0.06, wz, 0.68, 0.12, 0.28, math.radians(yaw_deg), "LampPoleDarkDE")
    _add_box_rot(sc, wx, gy + 0.22 + body_h + 0.06, wz, 0.68, 0.12, 0.28, math.radians(yaw_deg), "LampPoleDarkDE")
    # Cycle 9: double-sided header, timetable vitrine & base panels using viewer-correct
    # orientation helper so text reads left-to-right on both faces (no mirroring).
    depth_axis = (-s, c)
    if sign_key:
        _add_poster_pair(sc, wx, wz, gy, depth_axis, 0.132, 2.32, 0.27, 0.20, sign_key)
    tt_key = "ShopSign_" + hashlib.md5(b"ks045c3|kvgtimetable|192x384").hexdigest()[:10]
    _add_poster_pair(sc, wx, wz, gy, depth_axis, 0.132, 1.485, 0.27, 0.535, tt_key)
    _add_poster_pair(sc, wx, wz, gy, depth_axis, 0.132, 0.61, 0.27, 0.27, "KvgBlueDarkDE")


def _add_traffic_signal(sc, wx, wz, yaw_deg=0.0, ped_only=False):
    """German traffic signal pole (3-lens vehicle head) or pedestrian crossing signal (ped_only)."""
    gy = sc.ground_y(wx, wz)
    _add_cyl_world(sc, wx, wz, gy - 0.5, gy + 0.20, 0.14, "concrete_conc", segs=6, cap_top=True)
    pole_top = (gy + 2.75) if ped_only else (gy + 3.65)
    _add_cyl_world(sc, wx, wz, gy + 0.18, pole_top, 0.062, "DarkMetalFrameDE", segs=6, cap_top=True)
    # Signal head housing (facing yaw_deg)
    c, s = math.cos(math.radians(yaw_deg)), math.sin(math.radians(yaw_deg))
    if ped_only:
        # Pedestrian crossing signal: two-lens housing (red top / green bottom) + yellow push-button box
        hx, hz = wx + s * 0.10, wz - c * 0.10
        _add_box_rot(sc, hx, gy + 2.42, hz, 0.32, 0.68, 0.22, math.radians(yaw_deg), "LampPoleDarkDE")
        _add_box_rot(sc, wx + s * 0.05, gy + 1.15, wz - c * 0.05, 0.20, 0.30, 0.15, math.radians(yaw_deg), "SignalYellowDE")
        lx, lz = wx + s * 0.218, wz - c * 0.218
        for mat, yy in (("SignalRedDE", 2.56), ("SignalGreenDE", 2.28)):
            _add_quad_world(sc, [
                (lx - c * 0.095, gy + yy - 0.10, lz - s * 0.095),
                (lx + c * 0.095, gy + yy - 0.10, lz + s * 0.095),
                (lx + c * 0.095, gy + yy + 0.10, lz + s * 0.095),
                (lx - c * 0.095, gy + yy + 0.10, lz - s * 0.095),
            ], mat)
        return
    hx, hz = wx + s * 0.10, wz - c * 0.10
    _add_box_rot(sc, hx, gy + 3.15, hz, 0.30, 0.86, 0.22, math.radians(yaw_deg), "LampPoleDarkDE")
    _add_box_rot(sc, wx, gy + 2.30, wz, 0.22, 0.38, 0.18, math.radians(yaw_deg), "LampPoleDarkDE")
    # 3 lenses on facing face
    for li, (mat, yy) in enumerate((("SignalRedDE", 3.42), ("SignalYellowDE", 3.15), ("SignalGreenDE", 2.88))):
        lx, lz = wx + s * 0.218, wz - c * 0.218
        corners = [
            (lx - c * 0.09, gy + yy - 0.095, lz - s * 0.09),
            (lx + c * 0.09, gy + yy - 0.095, lz + s * 0.09),
            (lx + c * 0.09, gy + yy + 0.095, lz + s * 0.09),
            (lx - c * 0.09, gy + yy + 0.095, lz - s * 0.09),
        ]
        _add_quad_world(sc, corners, mat)
    # Pedestrian signal lens
    lx, lz = wx + s * 0.195, wz - c * 0.195
    corners = [
        (lx - c * 0.07, gy + 2.18, lz - s * 0.07),
        (lx + c * 0.07, gy + 2.18, lz + s * 0.07),
        (lx + c * 0.07, gy + 2.42, lz + s * 0.07),
        (lx - c * 0.07, gy + 2.42, lz - s * 0.07),
    ]
    _add_quad_world(sc, corners, "SignalGreenDE")


def _add_ticket_machine(sc, wx, wz, yaw_deg=0.0, kind="kvg"):
    """German tram/bus ticket vending machine (KVG blue or DB red/grey) with screen + keypad + canopy."""
    gy = sc.ground_y(wx, wz)
    yaw = math.radians(yaw_deg)
    body_mat = "KvgBlueDE" if kind == "kvg" else "SignalRedDE"
    header_mat = "KvgWhiteDE" if kind == "kvg" else "LampGlowDE"
    # Concrete plinth base + tall steel cabinet (0.72 w x 0.36 d x 1.72 h)
    _add_box_rot(sc, wx, gy + 0.05, wz, 0.82, 0.24, 0.46, yaw, "concrete_conc")
    _add_box_rot(sc, wx, gy + 0.92, wz, 0.72, 1.56, 0.34, yaw, body_mat)
    # Dark face bezel + bright screen + keypad + header band
    n_x, n_z = math.sin(yaw), -math.cos(yaw)  # facing/outward normal
    c, s = math.cos(yaw), math.sin(yaw)

    def face_pt(u_off, y, d_off):
        return (wx - s * u_off + n_x * d_off, gy + y, wz + c * u_off + n_z * d_off)

    # Header band (white KVG / glow DB)
    _add_box_rot(sc, wx + n_x * 0.175, gy + 1.56, wz + n_z * 0.175,
                 0.64, 0.22, 0.03, yaw, header_mat)
    # Dark screen bezel
    _add_box_rot(sc, wx + n_x * 0.175, gy + 1.15, wz + n_z * 0.175,
                 0.50, 0.44, 0.035, yaw, "LampPoleDarkDE")
    # Bright blue-white display quad + keypad strip
    for (yo, h, mat) in ((1.16, 0.28, "KvgWhiteDE" if kind == "kvg" else "LampGlowDE"),
                         (0.80, 0.20, "DarkMetalFrameDE")):
        q = [face_pt(-0.20, yo - h * 0.5, 0.20), face_pt(0.20, yo - h * 0.5, 0.20),
             face_pt(0.20, yo + h * 0.5, 0.20), face_pt(-0.20, yo + h * 0.5, 0.20)]
        _add_quad_world(sc, q, mat)
    # Slim rain canopy hood above machine
    _add_box_rot(sc, wx + n_x * 0.05, gy + 1.84, wz + n_z * 0.05, 0.84, 0.07, 0.56, yaw, "GantrySteelDE")


def _add_bike_rack(sc, wx, wz, yaw_deg=0.0):
    """Compact galvanized steel cycle hoop stand (inverted U) next to hub shelters."""
    gy = sc.ground_y(wx, wz)
    yaw = math.radians(yaw_deg)
    c, s = math.cos(yaw), math.sin(yaw)
    half = 0.42
    for side in (-1.0, 1.0):
        px, pz = wx + c * half * side, wz + s * half * side
        _add_cyl_world(sc, px, pz, gy - 0.25, gy + 0.78, 0.028, "GalvSteelDE", segs=6, cap_top=True)
    # Top horizontal rail
    _add_box_rot(sc, wx, gy + 0.78, wz, half * 2.0 + 0.06, 0.05, 0.05, yaw, "GalvSteelDE")


def _add_drop_bollard(sc, wx, wz):
    """Lightweight granite/steel drop-post bollard (6-seg tapered cylinder, 18 tris)."""
    gy = sc.ground_y(wx, wz)
    _add_cyl_world(sc, wx, wz, gy - 0.25, gy + 0.86, 0.072, "LampPoleDarkDE", segs=6, cap_top=True)
    _add_cyl_world(sc, wx, wz, gy + 0.84, gy + 0.94, 0.082, "RiverStoneCapDE", segs=6, cap_top=True)


def _add_kerb_bollard(sc, wx, wz, lift=0.0):
    """Cycle 7: slim kerb-side bus-lane separator bollard (dark steel post with
    reflective white band & rounded cap, buried 0.25 m skirt)."""
    gy = sc.ground_y(wx, wz) + float(lift)
    _add_cyl_world(sc, wx, wz, gy - 0.25, gy + 0.90, 0.062, "LampPoleDarkDE", segs=6, cap_top=True)
    _add_cyl_world(sc, wx, wz, gy + 0.66, gy + 0.80, 0.066, "KvgWhiteDE", segs=6, cap_top=False)
    _add_cyl_world(sc, wx, wz, gy + 0.88, gy + 0.95, 0.070, "GantrySteelDE", segs=6, cap_top=True)


def _add_lean_bench(sc, pos_xz, yaw=0.0, length=1.85, armrests=True):
    """Cycle 7: lean but authentic German park bench (~250 verts vs 1,344 for the legacy
    furniture_de bench) with bolted concrete footings, galvanized steel side frames,
    timber seat & backrest slats and optional tubular armrests."""
    wx, wz = float(pos_xz[0]), float(pos_xz[1])
    gy = sc.ground_y(wx, wz)
    rad = math.radians(float(yaw))
    c, s = math.cos(rad), math.sin(rad)
    L = max(1.25, float(length))
    hl = L * 0.5

    def P(lx, ly, lz):
        return (wx + lx * c - ly * s, gy + lz, wz - lx * s - ly * c)

    def lbox(lx, ly, lz, sx, sy, sz, mat):
        # furniture local y = -world-z, so pass _add_box_rot depth=sy with center mapped by P
        cx_, cy_, cz_ = P(lx, ly, lz)
        _add_box_rot(sc, cx_, cy_, cz_, sx, sz, sy, -rad, mat)

    fx = hl - 0.20
    for sx in (-fx, fx):
        # buried bolted concrete footing pad
        lbox(sx, 0.0, -0.07, 0.24, 0.46, 0.30, "concrete_conc")
        # galvanized steel side frame slab + slanted rear upright
        lbox(sx, 0.0, 0.25, 0.055, 0.42, 0.40, "GalvSteelDE")
        lbox(sx, -0.235, 0.66, 0.055, 0.055, 0.48, "GalvSteelDE")
    # longitudinal steel seat rails
    for ly in (-0.155, 0.155):
        _add_bar_3d(sc, P(-fx, ly, 0.43), P(fx, ly, 0.43), 0.05, 0.045, "GalvSteelDE")
    # 4 timber seat slats (top + front edge quads for visible thickness, doubleSided mats)
    for ly in (-0.195, -0.065, 0.065, 0.195):
        _add_quad_world(sc, [P(-hl + 0.06, ly - 0.052, 0.462), P(hl - 0.06, ly - 0.052, 0.462),
                             P(hl - 0.06, ly + 0.052, 0.462), P(-hl + 0.06, ly + 0.052, 0.462)],
                        "BenchTimberDE", force_up=True, uv_scale=0.6)
        _add_quad_world(sc, [P(-hl + 0.06, ly + 0.052, 0.432), P(hl - 0.06, ly + 0.052, 0.432),
                             P(hl - 0.06, ly + 0.052, 0.462), P(-hl + 0.06, ly + 0.052, 0.462)],
                        "BenchTimberDE", uv_scale=0.6)
    # 3 backrest slats on slanted rear upright
    for bz, by in ((0.60, -0.236), (0.72, -0.252), (0.84, -0.268)):
        _add_quad_world(sc, [P(-hl + 0.06, by + 0.045, bz), P(hl - 0.06, by + 0.045, bz),
                             P(hl - 0.06, by + 0.045, bz + 0.095), P(-hl + 0.06, by + 0.045, bz + 0.095)],
                        "BenchTimberDE", uv_scale=0.6)
    if armrests:
        for sx in (-hl + 0.035, hl - 0.035):
            _add_bar_3d(sc, P(sx, -0.255, 0.68), P(sx, 0.215, 0.655), 0.045, 0.045, "GalvSteelDE")
            _add_bar_3d(sc, P(sx, 0.215, 0.655), P(sx, 0.215, 0.455), 0.042, 0.042, "GalvSteelDE")
    return True


def _add_quad_out(sc, corners_w, mat, out_vec, uv=None, uv_scale=0.5):
    """Add quad with outward normal aligned to world vector out_vec (X, Y-up, Z south)."""
    lpts = [sc.to_local(*p) for p in corners_w]
    e1 = (lpts[1][0] - lpts[0][0], lpts[1][1] - lpts[0][1], lpts[1][2] - lpts[0][2])
    e2 = (lpts[2][0] - lpts[0][0], lpts[2][1] - lpts[0][1], lpts[2][2] - lpts[0][2])
    nx_ = e1[1] * e2[2] - e1[2] * e2[1]
    ny_ = e1[2] * e2[0] - e1[0] * e2[2]
    nz_ = e1[0] * e2[1] - e1[1] * e2[0]
    # world (x, y_up, z_south) -> local blender (x, y_north, z_up) = (x, -z, y)
    ex = (out_vec[0], -out_vec[2], out_vec[1])
    if nx_ * ex[0] + ny_ * ex[1] + nz_ * ex[2] < 0.0:
        lpts = [lpts[0], lpts[3], lpts[2], lpts[1]]
        if uv is not None:
            uv = [uv[0], uv[3], uv[2], uv[1]]
    if uv is not None:
        idxs = [sc.mesh.add_vert(*p) for p in lpts]
        sc.mesh.add_face(idxs, mat, uvs=uv)
    else:
        sc.mesh.add_quad_auto_uv(lpts[0], lpts[1], lpts[2], lpts[3], mat, uv_scale=uv_scale)


def _add_poster_pair(sc, wx, wz, gy, depth_axis, face_dist, y_c, hw, hh, key, lift=0.0):
    """Cycle 9: correctly oriented double-sided poster faces on a cabinet whose depth axis is
    `depth_axis` (unit XZ vector). Text reads left-to-right on BOTH faces: viewer-facing
    right vector is (nz, -nx) for outward normal (nx, nz) = ±depth_axis."""
    ax, az = float(depth_axis[0]), float(depth_axis[1])
    y_base = gy + float(lift) + y_c
    for side in (1.0, -1.0):
        nx, nz = ax * side, az * side
        rx, rz = nz, -nx
        cx = wx + nx * face_dist
        cz = wz + nz * face_dist
        bl = (cx - rx * hw, y_base - hh, cz - rz * hw)
        br = (cx + rx * hw, y_base - hh, cz + rz * hw)
        tr = (cx + rx * hw, y_base + hh, cz + rz * hw)
        tl = (cx - rx * hw, y_base + hh, cz - rz * hw)
        _add_quad_out(sc, [bl, br, tr, tl], key, (nx, 0.0, nz),
                      uv=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)])


def _add_arched_bay(sc, fr, uc, y0, width=1.58, height=2.62, reveal=0.16,
                    frame_mat="DarkMetalFrameDE", wall_mat=None, door=True, bw=0.17):
    """Cycle 7/9: arched sandstone/composite ground-floor entrance bay with projecting
    voussoir arch ring, keystone, deep 16 cm jambs/intrados reveal, recessed wooden
    double door and radial-mullion fanlight glazing. `bw` lets mid-distance hero bays
    carry a bolder sandstone surround for street-corridor legibility."""
    r = width * 0.5
    spring_y = y0 + height - r
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    u0, u1 = uc - r, uc + r
    d = float(reveal)
    d_back = 0.045
    stone = "ArchSandstoneDE"
    um = 2.0

    def pt(u, y, dd):
        return (p0x + ux * u + nx * dd, y, p0z + uz * u + nz * dd)

    def qf(ua, ub, ya, yb, dd, mat, uv_scale=0.5):
        _add_quad_out(sc, [pt(ua, ya, dd), pt(ub, ya, dd), pt(ub, yb, dd), pt(ua, yb, dd)],
                      mat, (nx, 0.0, nz), uv_scale=uv_scale)

    # Projecting stone jambs (front faces flanking the portal)
    qf(u0 - bw, u0, y0 - 0.14, spring_y + 0.02, d, stone, 0.5)
    qf(u1, u1 + bw, y0 - 0.14, spring_y + 0.02, d, stone, 0.5)
    # Sill / threshold stone slab
    qf(u0 - bw - 0.07, u1 + bw + 0.07, y0 - 0.20, y0 - 0.02, d + 0.025, "RiverStoneCapDE", 0.5)
    # Arch voussoirs (6 wedge segments) forming semicircular sandstone ring
    nseg = 6
    for k in range(nseg):
        a0 = math.pi - k * math.pi / float(nseg)
        a1 = math.pi - (k + 1) * math.pi / float(nseg)
        def arc_pt(rad_, ang, dd=d):
            uu = uc + rad_ * math.cos(ang)
            yy = spring_y + rad_ * math.sin(ang)
            return pt(uu, yy, dd)
        inner0, outer0 = arc_pt(r, a0), arc_pt(r + bw, a0)
        inner1, outer1 = arc_pt(r, a1), arc_pt(r + bw, a1)
        _add_quad_out(sc, [inner0, outer0, outer1, inner1], stone, (nx, 0.0, nz), uv_scale=0.5)
        # Intrados reveal soffit between outer front plane and recessed back plane
        in0b, in1b = arc_pt(r, a0, d_back), arc_pt(r, a1, d_back)
        mid_u = 0.5 * (uc + r * math.cos(0.5 * (a0 + a1)))
        mid_y = spring_y + r * math.sin(0.5 * (a0 + a1))
        cx_w, _, cz_w = pt(uc, spring_y, 0.5 * (d + d_back))
        my_w, _, mz_w = pt(mid_u, mid_y, 0.5 * (d + d_back))
        _add_quad_out(sc, [inner0, inner1, in1b, in0b], stone,
                      (cx_w - my_w, spring_y - mid_y, cz_w - mz_w), uv_scale=0.5)
    # Keystone block at crown
    ks = pt(uc, spring_y + r + bw * 0.5 + 0.02, d + 0.03)
    _add_box_rot(sc, ks[0], ks[1], ks[2], max(0.23, bw * 1.35), max(0.34, bw * 2.0), 0.12,
                 math.atan2(uz, ux), "ArchKeystoneDE")
    # Inner jamb reveal cheeks (facing into portal opening)
    _add_quad_out(sc, [pt(u0, y0, d), pt(u0, spring_y + 0.02, d),
                       pt(u0, spring_y + 0.02, d_back), pt(u0, y0, d_back)],
                  stone, (ux, 0.0, uz), uv_scale=0.5)
    _add_quad_out(sc, [pt(u1, y0, d), pt(u1, spring_y + 0.02, d),
                       pt(u1, spring_y + 0.02, d_back), pt(u1, y0, d_back)],
                  stone, (-ux, 0.0, -uz), uv_scale=0.5)
    # Reveal soffit at spring line (lintel underside of the jambs)
    _add_quad_out(sc, [pt(u0, spring_y + 0.02, d), pt(u1, spring_y + 0.02, d),
                       pt(u1, spring_y + 0.02, d_back), pt(u0, spring_y + 0.02, d_back)],
                  stone, (0.0, -1.0, 0.0), uv_scale=0.5)
    # Recessed wooden double door leaf + frame + fanlight glazing behind the stone arch
    door_top = spring_y + 0.04
    if door:
        qf(u0 + 0.035, u1 - 0.035, y0 + 0.02, door_top, d_back + 0.012, "ContemporaryWoodDE", 0.5)
        # central meeting stile + outer dark frame
        qf(uc - 0.035, uc + 0.035, y0 + 0.02, door_top, d_back + 0.030, frame_mat, 0.5)
        qf(u0 + 0.02, u0 + 0.065, y0 + 0.02, door_top, d_back + 0.028, frame_mat, 0.5)
        qf(u1 - 0.065, u1 - 0.02, y0 + 0.02, door_top, d_back + 0.028, frame_mat, 0.5)
        # recessed panel grooves (upper & lower rectangular outlines via thin horizontal bars)
        for ry in (y0 + 0.72, y0 + 1.10, door_top - 0.38):
            qf(u0 + 0.09, uc - 0.06, ry, ry + 0.045, d_back + 0.024, frame_mat, 0.5)
            qf(uc + 0.06, u1 - 0.09, ry, ry + 0.045, d_back + 0.024, frame_mat, 0.5)
    # Semicircular fanlight glazing + radial mullions above spring line
    nfan = 5
    for k in range(nfan):
        a0 = math.pi - k * math.pi / float(nfan)
        a1 = math.pi - (k + 1) * math.pi / float(nfan)
        def gpt(rad_, ang):
            return pt(uc + rad_ * math.cos(ang), spring_y + rad_ * math.sin(ang), d_back + 0.020)
        tri = [pt(uc, spring_y + 0.035, d_back + 0.020), gpt(r - 0.05, a0), gpt(r - 0.05, a1)]
        _add_quad_out(sc, [tri[0], tri[1], tri[2], tri[0]], "THA7WindowAtlasDE",
                      (nx, 0.0, nz), uv=[(0.05, 0.05), (0.45, 0.05), (0.45, 0.95), (0.05, 0.95)])
    # Radial mullions in fanlight + keystone base ring bar
    for am in (math.pi * 0.25, math.pi * 0.75):
        a_end = pt(uc + (r - 0.06) * math.cos(am), spring_y + (r - 0.06) * math.sin(am), d_back + 0.034)
        a_st = pt(uc, spring_y + 0.03, d_back + 0.034)
        _add_bar_3d(sc, a_st, a_end, 0.045, 0.045, frame_mat)
    qf(u0 + 0.02, u1 - 0.02, spring_y + 0.01, spring_y + 0.065, d_back + 0.034, frame_mat, 0.5)
    return True


def _add_weeping_willow(sc, wx, wz, seed=0, height=8.8, crown_r=2.75, scale=1.0):
    """Cycle 7/9: true weeping willow silhouette — tapered bark trunk (buried skirt with
    per-cluster bark tint), arching radial limbs and overlapping drooping alphaMode=MASK
    willow-frond curtains attached inside the supported trunk+limb bounding volume."""
    gy = float(sc.ground_y(wx, wz))
    rng = random.Random(int(seed) * 97 + 13)
    H = height * float(scale)
    R = crown_r * float(scale)
    bark_mat = ("WillowBarkDE", "WillowBarkGreyDE", "WillowBarkWarmDE")[int(seed) % 3]
    # Trunk: stacked 6-seg cylinders with base flare + buried skirt
    _add_cyl_world(sc, wx, wz, gy - 0.55, gy + 0.26, 0.40 * scale, bark_mat, segs=6, cap_top=False)
    _add_cyl_world(sc, wx, wz, gy + 0.24, gy + H * 0.60, 0.25 * scale, bark_mat, segs=6, cap_top=True)
    fork_y = gy + H * 0.56
    # 4 arching limbs: up-out to mid crown then arching slightly down toward tips
    limb_ends = []
    for i in range(4):
        ang = (i / 4.0) * math.tau + rng.uniform(-0.22, 0.22)
        mid_r = R * rng.uniform(0.52, 0.62)
        end_r = R * rng.uniform(0.86, 0.98)
        a_st = (wx + math.cos(ang) * 0.10, fork_y, wz + math.sin(ang) * 0.10)
        a_mid = (wx + math.cos(ang) * mid_r, gy + H * rng.uniform(0.82, 0.90),
                 wz + math.sin(ang) * mid_r)
        a_end = (wx + math.cos(ang) * end_r, gy + H * rng.uniform(0.70, 0.78),
                 wz + math.sin(ang) * end_r)
        _add_bar_3d(sc, a_st, a_mid, 0.11 * scale, 0.10 * scale, bark_mat)
        _add_bar_3d(sc, a_mid, a_end, 0.085 * scale, 0.08 * scale, bark_mat)
        limb_ends.append((a_mid, a_end, ang))
    # Drooping frond cards attached around & inside the crown. Cycle 9: wider overlapping
    # cards (cw 0.68) with 2 extra staggered inner/outer overlapping tiers for smooth
    # close-up silhouette (no isolated card edge gaps); vertical half-height stays inside
    # the supported/leaf-card envelope.
    cw_s = 0.68 * float(scale)
    ch_s = min(1.20, 1.09 * float(scale))
    card_specs = []
    for a_mid, a_end, ang in limb_ends:
        for frac, rr_off in ((0.56, 0.10), (0.86, 0.0)):
            cx_w = a_mid[0] + (a_end[0] - a_mid[0]) * frac
            cz_w = a_mid[2] + (a_end[2] - a_mid[2]) * frac
            tang = ang + math.pi * 0.5 + rng.uniform(-0.35, 0.35)
            top_y = gy + H * rng.uniform(0.875, 0.945)
            card_specs.append((cx_w, cz_w, top_y, tang, cw_s * 1.0, ch_s * rng.uniform(0.94, 1.04)))
        # Cycle 9: inner overlapping tier tucked between limb and crown core
        cx_m = a_mid[0] * 0.82 + wx * 0.18
        cz_m = a_mid[2] * 0.82 + wz * 0.18
        tang_i = ang + math.pi * 0.5 + rng.uniform(-0.45, 0.45)
        card_specs.append((cx_m, cz_m, gy + H * rng.uniform(0.905, 0.965), tang_i,
                           cw_s * 1.04, ch_s * 0.98))
    # inner crown fill cards (2 overlapping across core)
    for k in range(2):
        ang = k * math.pi + rng.uniform(-0.5, 0.5)
        rr = R * rng.uniform(0.14, 0.30)
        cx_w = wx + math.cos(ang) * rr
        cz_w = wz + math.sin(ang) * rr
        tang = ang + math.pi * 0.5 + rng.uniform(-0.4, 0.4)
        top_y = gy + H * rng.uniform(0.90, 0.965)
        card_specs.append((cx_w, cz_w, top_y, tang, cw_s * 1.08, ch_s))
    # 3 outer curtain cards between limbs for a fuller, edge-overlapping willow crown
    for k in range(3):
        ang = (k + 0.5) * math.pi * 0.5 * (4.0 / 3.0) + rng.uniform(-0.30, 0.30)
        rr = R * rng.uniform(0.68, 0.88)
        cx_w = wx + math.cos(ang) * rr
        cz_w = wz + math.sin(ang) * rr
        tang = ang + math.pi * 0.5 + rng.uniform(-0.35, 0.35)
        top_y = gy + H * rng.uniform(0.855, 0.935)
        card_specs.append((cx_w, cz_w, top_y, tang, cw_s * 1.03, ch_s * rng.uniform(0.92, 1.0)))
    for ci, (cx_w, cz_w, top_y, tang, half_w, half_h) in enumerate(card_specs):
        c_loc = sc.to_local(cx_w, top_y - half_h, cz_w)
        # horizontal unit vector along card width (local blender: x, y=-z_world)
        u_vec = (math.cos(tang), -math.sin(tang), 0.0)
        # slight outward radial droop tilt on vertical vector
        rr_x, rr_z = cx_w - wx, cz_w - wz
        rl = math.hypot(rr_x, rr_z) or 1.0
        lean = 0.10
        v_raw = (rr_x / rl * lean, -(rr_z / rl) * lean, 1.0)
        vl = math.sqrt(v_raw[0] ** 2 + v_raw[1] ** 2 + v_raw[2] ** 2)
        v_vec = (v_raw[0] / vl, v_raw[1] / vl, v_raw[2] / vl)
        mat_c = "BotanicalLeafWillowDE" if ((ci + int(seed)) % 3 != 1) else "BotanicalLeafWillowDarkDE"
        sc.add_foliage_card(c_loc, u_vec, v_vec, half_w, half_h, mat_name=mat_c)
    return True


def _add_ad_lightbox(sc, wx, wz, yaw_deg=0.0, key=None):
    """Cycle 7/9: non-overbright German tram-stop glass advertising lightbox (double-sided
    poster in slim dark steel frame with slim plinth & rain cap). Poster faces at ±local-Y
    use the viewer-correct right vector so text reads left-to-right on both sides."""
    gy = sc.ground_y(wx, wz)
    rad = math.radians(float(yaw_deg))
    c, s = math.cos(rad), math.sin(rad)

    def P(lx, ly, lz):
        return (wx + lx * c - ly * s, gy + lz, wz - lx * s - ly * c)

    # slim concrete plinth + dark steel cabinet + bright steel rain cap
    _add_box_rot(sc, *P(0.0, 0.0, 0.06), 0.74, 0.12, 0.24, -rad, "concrete_conc")
    _add_box_rot(sc, *P(0.0, 0.0, 1.04), 0.86, 1.84, 0.16, -rad, "LampPoleDarkDE")
    _add_box_rot(sc, *P(0.0, 0.0, 1.99), 0.94, 0.07, 0.24, -rad, "GantrySteelDE")
    if key:
        # local ±y face outward normal in world is (-s, -c) for +y side, (s, c) for -y side
        _add_poster_pair(sc, wx, wz, gy, (-s, -c), 0.086, 1.04, 0.33, 0.78, key)
    return True


def _add_journey_pole(sc, wx, wz, yaw_deg=0.0, key=None):
    """Cycle 8/9: KVG journey-pole departure display — slim galvanized pole with
    enlarged double-sided blue-edged digital departure panel (0.60 x 0.76 m) at ~2.5 m.
    Both faces read left-to-right (no mirroring)."""
    gy = sc.ground_y(wx, wz)
    rad = math.radians(float(yaw_deg))
    c, s = math.cos(rad), math.sin(rad)
    _add_cyl_world(sc, wx, wz, gy - 0.35, gy + 0.16, 0.17, "concrete_conc", segs=6, cap_top=True)
    _add_cyl_world(sc, wx, wz, gy + 0.12, gy + 2.48, 0.060, "DarkMetalFrameDE", segs=6, cap_top=True)

    def P(lx, ly, lz):
        return (wx + lx * c - ly * s, gy + lz, wz - lx * s - ly * c)

    _add_box_rot(sc, *P(0.0, 0.0, 2.54), 0.60, 0.76, 0.098, -rad, "KvgBlueDarkDE")
    _add_box_rot(sc, *P(0.0, 0.0, 2.96), 0.65, 0.09, 0.14, -rad, "KvgBlueDE")
    if key:
        _add_poster_pair(sc, wx, wz, gy, (-s, -c), 0.055, 2.53, 0.265, 0.335, key)
    return True


def _make_departure_panel_key(sc):
    """PIL 256x320 KVG departure-monitor panel texture (~8-10 KB baseline JPEG, Cycle 8 crisp)."""
    from PIL import Image, ImageDraw, ImageFont
    W, H = 256, 320
    key = "ShopSign_" + hashlib.md5(b"ks045c8|departure_panel|256x320").hexdigest()[:10]
    path = os.path.join(sc.mat_bank.cache_dir, f"mk_{key}.jpg")
    sc.mat_bank._proc_files[key] = path
    if not os.path.exists(path):
        im = Image.new("RGB", (W, H), (18, 24, 36))
        dr = ImageDraw.Draw(im)
        blue = (12, 56, 148)
        amber = (238, 196, 48)
        white = (242, 245, 250)
        dr.rectangle([0, 0, W, 52], fill=blue)
        dr.rectangle([0, 0, 74, 52], fill=(228, 234, 242))
        font_b = font_m = font_s = None
        for fp in ("/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
                   "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
            if os.path.exists(fp):
                try:
                    font_b = ImageFont.truetype(fp, 27)
                    font_m = ImageFont.truetype(fp, 17)
                    font_s = ImageFont.truetype(fp, 14)
                    break
                except Exception:
                    pass
        if font_b is None:
            font_b = font_m = font_s = ImageFont.load_default()
        dr.text((10, 11), "KVG", font=font_b, fill=blue)
        dr.text((84, 16), "Abfahrt", font=font_m, fill=white)
        rows = [("1", "3", "Hbf", " 0"), ("3", "4", "Hollandpl.", " 3"),
                ("4", "5", "Koenigspl.", " 6"), ("5", "7", "Auestadion", " 9"),
                ("7", "8", "Messe", "12"), ("8", "10", "Fuldainsel", "15")]
        y = 58
        for i, (l1, l2, dst, mn) in enumerate(rows):
            if i % 2 == 0:
                dr.rectangle([6, y, W - 7, y + 38], fill=(26, 34, 50))
            dr.rectangle([8, y + 2, 54, y + 36], fill=blue)
            dr.rectangle([56, y + 2, 98, y + 36], fill=(28, 88, 162))
            dr.text((19, y + 8), l1, font=font_m, fill=white)
            dr.text((70, y + 8), l2, font=font_m, fill=white)
            dr.text((105, y + 10), dst, font=font_s, fill=white)
            dr.text((W - 36, y + 8), mn, font=font_m, fill=amber)
            y += 41
        dr.rectangle([2, 2, W - 3, H - 3], outline=(182, 192, 208), width=3)
        im.save(path, format="JPEG", quality=86, optimize=True, progressive=False, subsampling=0)
    return key


def _make_kvg_map_panel_key(sc):
    """Cycle 8/9: PIL 384x456 crisp KVG Liniennetz schematic network-map lightbox poster
    (supersampling=0, ~15-18 KB baseline SOF0 JPEG) so the enlarged hub board stays sharp."""
    from PIL import Image, ImageDraw, ImageFont
    W, H = 384, 456
    key = "ShopSign_" + hashlib.md5(b"ks045c9|kvg_liniennetz|384x456").hexdigest()[:10]
    path = os.path.join(sc.mat_bank.cache_dir, f"mk_{key}.jpg")
    sc.mat_bank._proc_files[key] = path
    if not os.path.exists(path):
        bg = (236, 234, 226)
        im = Image.new("RGB", (W, H), bg)
        dr = ImageDraw.Draw(im)
        # KVG blue header with yellow network-line badge
        dr.rectangle([0, 0, W, 72], fill=(12, 56, 148))
        dr.rectangle([0, 66, W, 72], fill=(238, 196, 48))
        # muted city blocks
        for bx, by, bw, bh in ((34, 90, 78, 52), (128, 84, 66, 60), (242, 96, 84, 46),
                               (40, 194, 72, 68), (138, 202, 92, 56), (260, 214, 76, 64),
                               (44, 318, 84, 56), (162, 330, 82, 54), (260, 324, 82, 54)):
            dr.rectangle([bx, by, bx + bw, by + bh], fill=(214, 212, 202))
        # Fulda river ribbon + Fuldainsel green island (live-water-inspired blue)
        dr.polygon([(198, 78), (232, 78), (250, 178), (228, 282), (252, 386), (222, 386),
                    (200, 286), (218, 178)], fill=(98, 156, 186))
        dr.ellipse([174, 288, 256, 374], fill=(134, 170, 110))
        # schematic tram lines (1 blue, 3 red, 4 orange, 5 green, 7 teal, 8 purple)
        lines = [
            ((26, 156), (126, 144), (192, 120), (288, 100), (364, 122), (16, 56, 148), 6),
            ((34, 228), (130, 198), (216, 180), (306, 168), (368, 198), (178, 44, 34), 5),
            ((36, 298), (144, 272), (222, 254), (322, 258), (370, 286), (204, 110, 26), 5),
            ((46, 368), (156, 348), (240, 320), (332, 342), (374, 366), (34, 126, 62), 4),
            ((90, 82), (118, 192), (186, 248), (286, 306), (348, 414), (20, 136, 148), 4),
            ((354, 94), (308, 194), (234, 264), (144, 358), (66, 418), (112, 52, 150), 4),
        ]
        for *pts, col, wd in lines:
            dr.line(pts, fill=col, width=wd, joint="curve")
        # stop dots & highlighted hub
        for (sx, sy) in ((192, 120), (216, 180), (222, 254), (234, 264), (240, 320), (186, 248)):
            dr.ellipse([sx - 6, sy - 6, sx + 6, sy + 6], fill=(248, 248, 244), outline=(26, 30, 38))
        dr.rectangle([160, 230, 254, 270], fill=(12, 56, 148), outline=(248, 248, 244), width=3)
        dr.ellipse([174, 240, 190, 256], fill=(238, 196, 48))
        font_t = font_l = font_s = None
        for fp in ("/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
                   "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
            if os.path.exists(fp):
                try:
                    font_t = ImageFont.truetype(fp, 30)
                    font_l = ImageFont.truetype(fp, 16)
                    font_s = ImageFont.truetype(fp, 13)
                    break
                except Exception:
                    pass
        if font_t is None:
            font_t = font_l = font_s = ImageFont.load_default()
        dr.text((15, 6), "KVG Liniennetz", font=font_t, fill=(248, 250, 255))
        dr.text((16, 42), "Tram 1 3 4 5 7 8  |  Bus 10 12 16", font=font_s, fill=(242, 232, 190))
        # station labels
        dr.text((226, 80), "Hbf", font=font_l, fill=(24, 28, 36))
        dr.text((296, 144), "Koenigsplatz", font=font_s, fill=(24, 28, 36))
        dr.text((38, 160), "Hollandpl.", font=font_s, fill=(24, 28, 36))
        dr.text((284, 238), "Auestadion", font=font_s, fill=(24, 28, 36))
        dr.text((256, 314), "Messe", font=font_s, fill=(24, 28, 36))
        dr.text((176, 348), "Fuldainsel", font=font_s, fill=(22, 48, 28))
        dr.text((166, 234), "Pl. Dt. Einheit", font=font_s, fill=(248, 250, 255))
        # bottom legend badges
        dr.rectangle([0, 402, W, 456], fill=(22, 44, 88))
        lx = 12
        for lab, col in (("1", (178, 44, 34)), ("3", (204, 110, 26)), ("4", (216, 158, 24)),
                         ("5", (34, 126, 62)), ("7", (20, 136, 148)), ("8", (112, 52, 150)),
                         ("10", (64, 96, 136)), ("12", (64, 96, 136)), ("16", (64, 96, 136))):
            dr.rectangle([lx, 414, lx + 30, 444], fill=col)
            dr.text((lx + (10 if len(lab) == 1 else 5), 420), lab, font=font_s, fill=(250, 250, 246))
            lx += 39
        dr.rectangle([3, 3, W - 4, H - 4], outline=(12, 42, 104), width=5)
        im.save(path, format="JPEG", quality=84, optimize=True, progressive=False, subsampling=0)
    return key


def _add_kvg_map_lightbox(sc, wx, wz, yaw_deg=0.0, key=None, width=1.85, height=2.35, lift=0.0):
    """Cycle 8/9: prominent double-sided KVG network-map glass lightbox on slim concrete
    plinth with dark steel cabinet and bright galvanized rain cap. Both poster faces read
    left-to-right (no mirroring); capped frame keeps a 12 cm dark steel bezel around the poster."""
    gy = sc.ground_y(wx, wz)
    rad = math.radians(float(yaw_deg))
    c, s = math.cos(rad), math.sin(rad)

    def P(lx, ly, lz):
        return (wx + lx * c - ly * s, gy + lz, wz - lx * s - ly * c)

    # slim buried concrete plinth base + lift spacer for raised hub platforms
    _add_box_rot(sc, *P(0.0, 0.0, -0.02 + (lift * 0.5 if lift > 0 else 0.0)),
                 width - 0.04, 0.44 + lift, 0.36, -rad, "concrete_conc")
    # dark steel display cabinet (from +0.18 m + lift to +height + lift)
    y0_cab = 0.18 + lift
    cab_h = height - 0.18
    yc = y0_cab + cab_h * 0.5
    _add_box_rot(sc, *P(0.0, 0.0, yc), width, cab_h, 0.20, -rad, "LampPoleDarkDE")
    # bright galvanized rain cap with slight overhang
    _add_box_rot(sc, *P(0.0, 0.0, height + lift + 0.045), width + 0.10, 0.09, 0.29, -rad, "GantrySteelLightDE")
    if key:
        # keep 12 cm dark bezel all around the poster
        hw = width * 0.5 - 0.13
        hh = min(cab_h * 0.5 - 0.09, hw * (456.0 / 384.0))
        _add_poster_pair(sc, wx, wz, gy, (-s, -c), 0.104, yc, hw, hh, key)
    return True


def _make_ad_poster_key(sc, variant=0):
    """PIL 160x320 muted non-emissive Kassel transit/city glass lightbox poster (~3-4 KB)."""
    from PIL import Image, ImageDraw, ImageFont
    W, H = 160, 320
    palettes = [((22, 52, 86), (236, 228, 204), (14, 92, 98), "KASSEL", "Fulda & Auen"),
                ((28, 44, 60), (242, 236, 216), (154, 86, 22), "KVG", "Netz & Karte")]
    bg, fg, accent, title, sub = palettes[variant % len(palettes)]
    key = "ShopSign_" + hashlib.md5(f"ks045c7|adposter|{variant}|{bg}".encode()).hexdigest()[:10]
    path = os.path.join(sc.mat_bank.cache_dir, f"mk_{key}.jpg")
    sc.mat_bank._proc_files[key] = path
    if not os.path.exists(path):
        im = Image.new("RGB", (W, H), bg)
        dr = ImageDraw.Draw(im)
        dr.rectangle([8, 8, W - 9, H - 9], outline=fg, width=3)
        dr.rectangle([8, 188, W - 9, H - 9], fill=accent)
        # simple river wave graphic
        dr.polygon([(20, 86), (W - 20, 64), (W - 20, 84), (20, 112)], fill=(42, 98, 112))
        dr.polygon([(26, 132), (W - 28, 148), (W - 28, 170), (26, 152)], fill=(198, 182, 128))
        font_t = font_s = None
        for fp in ("/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
                   "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
            if os.path.exists(fp):
                try:
                    font_t = ImageFont.truetype(fp, 30)
                    font_s = ImageFont.truetype(fp, 15)
                    break
                except Exception:
                    pass
        if font_t is None:
            font_t = font_s = ImageFont.load_default()
        dr.text((16, 22), title, font=font_t, fill=fg)
        dr.text((16, 204), sub, font=font_s, fill=(248, 244, 232))
        dr.text((16, 236), "Platz der Deutschen Einheit", font=ImageFont.load_default(), fill=(236, 232, 220))
        dr.text((16, 256), "Unterneustadt  |  Fuldainsel", font=ImageFont.load_default(), fill=(236, 232, 220))
        im.save(path, format="JPEG", quality=86, optimize=True, progressive=False, subsampling=0)
    return key


def _make_park_board_key(sc, title, sub, tag):
    """PIL 256x192 trailhead / island park info board texture (~4 KB baseline JPEG)."""
    from PIL import Image, ImageDraw, ImageFont
    W, H = 256, 192
    key = "ShopSign_" + hashlib.md5(f"ks045c7|parkboard|{tag}".encode()).hexdigest()[:10]
    path = os.path.join(sc.mat_bank.cache_dir, f"mk_{key}.jpg")
    sc.mat_bank._proc_files[key] = path
    if not os.path.exists(path):
        im = Image.new("RGB", (W, H), (232, 226, 208))
        dr = ImageDraw.Draw(im)
        dr.rectangle([0, 0, W, 34], fill=(22, 78, 66))
        dr.rectangle([2, 2, W - 3, H - 3], outline=(30, 56, 48), width=3)
        # schematic map: two blue river arms + green island + paths
        dr.rectangle([10, 40, 246, 184], fill=(212, 224, 192))
        dr.polygon([(18, 46), (48, 46), (38, 178), (12, 178)], fill=(96, 148, 164))
        dr.polygon([(206, 46), (240, 46), (246, 176), (220, 176)], fill=(96, 148, 164))
        dr.line([(48, 160), (110, 130), (170, 142), (224, 90)], fill=(216, 192, 144), width=5)
        dr.line([(70, 72), (150, 84), (196, 66)], fill=(226, 214, 180), width=3)
        dr.ellipse([88, 88, 148, 136], fill=(60, 104, 62))
        dr.ellipse([150, 100, 192, 132], fill=(76, 118, 68))
        font_t = font_s = None
        for fp in ("/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
                   "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
            if os.path.exists(fp):
                try:
                    font_t = ImageFont.truetype(fp, 16)
                    font_s = ImageFont.truetype(fp, 11)
                    break
                except Exception:
                    pass
        if font_t is None:
            font_t = font_s = ImageFont.load_default()
        dr.text((10, 8), title, font=font_t, fill=(246, 244, 232))
        dr.text((14, 172), sub, font=font_s, fill=(28, 46, 38))
        im.save(path, format="JPEG", quality=84, optimize=True, progressive=False, subsampling=0)
    return key


def _add_park_info_board(sc, wx, wz, yaw_deg=0.0, key=None):
    """Cycle 7: trailhead / island park information board on twin steel posts."""
    gy = sc.ground_y(wx, wz)
    rad = math.radians(float(yaw_deg))
    c, s = math.cos(rad), math.sin(rad)

    def P(lx, ly, lz):
        return (wx + lx * c - ly * s, gy + lz, wz - lx * s - ly * c)

    for lx in (-0.44, 0.44):
        px_, _, pz_ = P(lx, 0.0, 0.0)
        _add_cyl_world(sc, px_, pz_, gy - 0.35, gy + 1.46, 0.045, "LampPoleDarkDE", segs=6, cap_top=True)
    _add_box_rot(sc, *P(0.0, 0.0, 1.16), 1.10, 0.78, 0.07, -rad, "DarkMetalFrameDE")
    _add_box_rot(sc, *P(0.0, 0.0, 1.54), 1.18, 0.06, 0.12, -rad, "BarrierTimberDE")
    if key:
        _add_poster_pair(sc, wx, wz, gy, (-s, -c), 0.040, 1.16, 0.50, 0.34, key)
    return True


def _add_twin_arm_lamp(sc, wx, wz, yaw_deg=0.0, height=8.6):
    """Curved twin-arm German plaza streetlamp with two modern LED heads."""
    gy = sc.ground_y(wx, wz)
    _add_cyl_world(sc, wx, wz, gy - 0.8, gy + 0.40, 0.20, "concrete_conc", segs=6, cap_top=True)
    _add_cyl_world(sc, wx, wz, gy + 0.36, gy + height - 0.4, 0.105, "LampPoleDarkDE", segs=6, cap_top=True)
    _add_cyl_world(sc, wx, wz, gy + height - 0.5, gy + height + 0.28, 0.062, "LampPoleDarkDE", segs=6, cap_top=True)
    base_a = math.radians(yaw_deg)
    for side in (-1.0, 1.0):
        ang = base_a + (0.0 if side > 0 else math.pi)
        # 3-segment curved sweep: steep up -> mid -> horizontal
        prev_x, prev_y, prev_z = wx, gy + height - 0.15, wz
        segs = ((0.55, 0.42, 32.0, 0.075, 0.075),
                (0.85, 0.58, 60.0, 0.070, 0.070),
                (1.15, 0.50, 86.0, 0.065, 0.065))
        for slen, dy, deg, sy, sz in segs:
            a = ang + math.radians(side * deg)
            nx = prev_x + math.cos(a) * slen
            nz = prev_z + math.sin(a) * slen
            ny = prev_y + dy
            yaw = math.atan2(nz - prev_z, nx - prev_x)
            _add_box_rot(sc, 0.5 * (prev_x + nx), 0.5 * (prev_y + ny), 0.5 * (prev_z + nz),
                         slen + 0.06, sy, sz, yaw, "LampPoleDarkDE")
            prev_x, prev_y, prev_z = nx, ny, nz
        # LED luminaire head hanging slightly down at arm tip
        _add_box_rot(sc, prev_x, prev_y - 0.04, prev_z, 0.72, 0.11, 0.26, ang, "LampPoleDarkDE")
        _add_box_rot(sc, prev_x, prev_y - 0.11, prev_z, 0.56, 0.04, 0.20, ang, "LampGlowDE")


def _add_litter_bin(sc, wx, wz):
    """Slim dark German transit platform litter bin on post."""
    gy = sc.ground_y(wx, wz)
    _add_cyl_world(sc, wx, wz, gy - 0.35, gy + 0.95, 0.045, "LampPoleDarkDE", segs=6, cap_top=True)
    _add_box_rot(sc, wx, gy + 0.72, wz, 0.38, 0.56, 0.32, 0.0, "LitterBinDarkDE")
    _add_box_rot(sc, wx, gy + 1.03, wz, 0.42, 0.06, 0.36, 0.0, "LampPoleDarkDE")


def _add_messeplatz_barrier(sc, x0, z0, x1, z1, seg_len=7.0):
    """Precast concrete plinth + tall timber acoustic screen + steel posts barrier wall on asphalt-free line."""
    dx, dz = x1 - x0, z1 - z0
    L = math.hypot(dx, dz)
    if L < 2.0:
        return 0
    ux, uz = dx / L, dz / L
    yaw = math.atan2(uz, ux)
    n_seg = max(1, int(round(L / seg_len)))
    real_seg = L / n_seg
    placed = 0
    for i in range(n_seg):
        ax, az = x0 + ux * real_seg * i, z0 + uz * real_seg * i
        bx, bz = x0 + ux * real_seg * (i + 1), z0 + uz * real_seg * (i + 1)
        # Verify segment stays clear of asphalt by 0.9m
        ok = True
        for k in range(7):
            px, pz = ax + (bx - ax) * k / 6.0, az + (bz - az) * k / 6.0
            if sc.is_asphalt(px, pz):
                ok = False
                break
        if not ok:
            continue
        gy_a, gy_b = sc.ground_y(ax, az), sc.ground_y(bx, bz)
        gy = 0.5 * (gy_a + gy_b)
        mx, mz = 0.5 * (ax + bx), 0.5 * (az + bz)
        # Concrete base plinth (buried skirt 0.45 -> top +0.62)
        _add_box_rot(sc, mx, gy + 0.085, mz, real_seg - 0.08, 1.07, 0.50, yaw, "BarrierConcreteDE")
        # Concrete coping cap on plinth
        _add_box_rot(sc, mx, gy + 0.64, mz, real_seg - 0.04, 0.07, 0.56, yaw, "RiverStoneCapDE")
        # Dark steel lower rail & top rail (taller acoustic wall, top ~1.98 m)
        _add_box_rot(sc, mx, gy + 0.80, mz, real_seg - 0.10, 0.09, 0.11, yaw, "LampPoleDarkDE")
        _add_box_rot(sc, mx, gy + 1.94, mz, real_seg - 0.10, 0.10, 0.14, yaw, "LampPoleDarkDE")
        # Three horizontal timber acoustic slat bands (vertical acoustic screen)
        for sy, sh in ((0.99, 0.20), (1.27, 0.24), (1.55, 0.24), (1.78, 0.16)):
            _add_box_rot(sc, mx, gy + sy, mz, real_seg - 0.26, sh, 0.065, yaw, "BarrierTimberDE")
        # Vertical dark steel posts at both ends + mid post
        post_pts = [(ax, az), (mx, mz), (bx, bz)] if real_seg > 4.5 else [(ax, az), (bx, bz)]
        for px, pz in post_pts:
            _add_box_rot(sc, px, gy + 1.20, pz, 0.17, 1.66, 0.17, yaw, "LampPoleDarkDE")
        placed += 1
    return placed


def _add_bar_3d(sc, a, b, w_lat, w_up, mat, uv_scale=0.5):
    """Rectangular steel bar between two world 3D points (4 quad sides = 8 tris)."""
    vx, vy, vz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
    L = math.sqrt(vx * vx + vy * vy + vz * vz)
    if L < 1e-4:
        return
    ux, uy, uz = vx / L, vy / L, vz / L
    lx, lz = -uz, ux
    ll = math.hypot(lx, lz) or 1.0
    lx, lz = lx / ll, lz / ll
    ly = 0.0
    wx = uy * lz - uz * ly
    wy = uz * lx - ux * lz
    wz = ux * ly - uy * lx
    wl = math.sqrt(wx * wx + wy * wy + wz * wz) or 1.0
    wx, wy, wz = wx / wl, wy / wl, wz / wl
    hl, hu = w_lat * 0.5, w_up * 0.5

    def P(base, sl, su):
        return (base[0] + lx * hl * sl + wx * hu * su,
                base[1] + ly * hl * sl + wy * hu * su,
                base[2] + lz * hl * sl + wz * hu * su)

    a00, a10, a11, a01 = P(a, -1, -1), P(a, 1, -1), P(a, 1, 1), P(a, -1, 1)
    b00, b10, b11, b01 = P(b, -1, -1), P(b, 1, -1), P(b, 1, 1), P(b, -1, 1)
    for corners in (
        (a00, a10, b10, b00),
        (a01, b01, b11, a11),
        (a00, b00, b01, a01),
        (a10, a11, b11, b10),
    ):
        _add_quad_world(sc, corners, mat, uv_scale=uv_scale)


def _add_tram_gantry(sc, p0, p1, beam_h=6.35, banner_key=None, bounds=SECTOR_BBOX):
    """Steel lattice overline tram-passenger-info gantry spanning tracks between two columns.

    Built strictly at verified asphalt-free column sites; truss bottom chord at +6.35 m,
    top chord +6.95 m, double-sided PIL passenger information banner between chords.
    """
    ax, az = float(p0[0]), float(p0[1])
    bx, bz = float(p1[0]), float(p1[1])
    x0b, x1b, z0b, z1b = bounds
    for px, pz in ((ax, az), (bx, bz)):
        if sc.is_asphalt(px, pz):
            return 0
        for rad in (0.55, 0.95):
            for a_i in range(8):
                if sc.is_asphalt(px + rad * math.cos(a_i * math.pi / 4.0),
                                 pz + rad * math.sin(a_i * math.pi / 4.0)):
                    return 0
    dx, dz = bx - ax, bz - az
    L = math.hypot(dx, dz)
    if L < 8.0:
        return 0
    ux, uz = dx / L, dz / L
    nx, nz = -uz, ux
    yaw = math.atan2(uz, ux)
    gya, gyb = sc.ground_y(ax, az), sc.ground_y(bx, bz)
    gy_ref = 0.5 * (gya + gyb)
    steel = "GantrySteelDE"
    steel_l = "GantrySteelLightDE"
    y_bot = gy_ref + beam_h
    y_top = y_bot + 0.62
    # Columns, footings, bright galvanized base grout pads & end plates, knee braces
    for (px, pz, gy) in ((ax, az, gya), (bx, bz, gyb)):
        _add_cyl_world(sc, px, pz, gy - 0.85, gy + 0.38, 0.30, "concrete_conc", segs=8, cap_top=True)
        _add_box_rot(sc, px, gy + 0.40, pz, 0.68, 0.14, 0.68, yaw, steel_l)
        col_h = (y_top + 0.20) - (gy + 0.44)
        _add_box_rot(sc, px, gy + 0.44 + col_h * 0.5, pz, 0.32, col_h, 0.26, yaw, steel)
        # Bright structural corner flanges / flange plates at base & top
        _add_box_rot(sc, px, gy + 0.84, pz, 0.42, 0.78, 0.36, yaw, steel_l)
        _add_box_rot(sc, px, y_top + 0.16, pz, 0.44, 0.14, 0.40, yaw, steel_l)
        # Diagonal knee braces into the beam (both sides along beam)
        for sgn in (-1.0, 1.0):
            b_end = (px + ux * sgn * 2.4, y_bot - 0.03, pz + uz * sgn * 2.4)
            c_end = (px, gy + 4.95, pz)
            _add_bar_3d(sc, c_end, b_end, 0.13, 0.17, steel)
        # Bright gusset plates at brace/column & brace/beam joints
        _add_box_rot(sc, px, gy + 4.95, pz, 0.46, 0.46, 0.32, yaw, steel_l)
        for sgn in (-1.0, 1.0):
            gx, gz = px + ux * sgn * 2.1, pz + uz * sgn * 2.1
            _add_box_rot(sc, gx, y_bot - 0.10, gz, 0.56, 0.42, 0.28, yaw, steel_l)
    # Bottom & top chord boxes slightly cantilevering past columns with bright end-plates
    mx, mz = 0.5 * (ax + bx), 0.5 * (az + bz)
    beam_len = L + 0.56
    _add_box_rot(sc, mx, y_bot, mz, beam_len, 0.17, 0.19, yaw, steel)
    _add_box_rot(sc, mx, y_top, mz, beam_len, 0.15, 0.17, yaw, steel)
    # Crisp bright galvanized flange strips along bottom & top chords + end caps
    for sgn in (-1.0, 1.0):
        ex, ez = mx + ux * sgn * (beam_len * 0.5 + 0.03), mz + uz * sgn * (beam_len * 0.5 + 0.03)
        _add_box_rot(sc, ex, 0.5 * (y_bot + y_top), ez, 0.16, (y_top - y_bot) + 0.28, 0.30, yaw, steel_l)
    # Truss vertical struts + alternating diagonal lacing with bright connection gussets
    n_bays = max(4, int(round(L / 2.3)))
    bay = L / n_bays
    for k in range(n_bays + 1):
        t = k * bay
        px = ax + ux * t
        pz = az + uz * t
        _add_box_rot(sc, px, 0.5 * (y_bot + y_top), pz, 0.08, y_top - y_bot, 0.08, yaw, steel_l)
        if k < n_bays:
            ta, tb = k * bay, (k + 1) * bay
            ya, yb = (y_bot, y_top) if k % 2 == 0 else (y_top, y_bot)
            _add_bar_3d(sc,
                        (ax + ux * ta, ya, az + uz * ta),
                        (ax + ux * tb, yb, az + uz * tb),
                        0.075, 0.095, steel_l)
    # Catenary dropper hangers below bottom chord with white insulators
    for frac in (0.20, 0.36, 0.64, 0.80):
        px = ax + ux * L * frac
        pz = az + uz * L * frac
        _add_box_rot(sc, px, y_bot - 0.34, pz, 0.065, 0.68, 0.065, yaw, steel_l)
        _add_box_rot(sc, px, y_bot - 0.70, pz, 0.15, 0.13, 0.15, yaw, "KvgWhiteDE")
    # Double-sided passenger-information banner mounted between chords across midspan
    if banner_key:
        bw, bh = min(L * 0.35, 7.6), 0.84
        y_c = 0.5 * (y_bot + y_top) + 0.15
        _add_box_rot(sc, mx, y_c, mz, bw + 0.18, bh + 0.16, 0.13, yaw, steel_l)
        d = 0.076
        hl, hh = bw * 0.5, bh * 0.5
        for side in (1.0, -1.0):
            def C(su, sv):
                return (mx + ux * hl * su + nx * d * side, y_c + hh * sv,
                        mz + uz * hl * su + nz * d * side)
            if side > 0:
                pts = [C(-1, -1), C(1, -1), C(1, 1), C(-1, 1)]
            else:
                pts = [C(1, -1), C(-1, -1), C(-1, 1), C(1, 1)]
            _add_quad_world(sc, pts, banner_key, uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)])
        # Blue KVG badges with bright end-plates on both beam quarters
        for frac in (0.145, 0.855):
            px, pz = ax + ux * L * frac, az + uz * L * frac
            _add_box_rot(sc, px, y_top + 0.34, pz, 1.62, 0.48, 0.08, yaw, "KvgBlueDE")
            _add_box_rot(sc, px, y_top + 0.34, pz, 1.74, 0.08, 0.14, yaw, steel_l)
            _add_box_rot(sc, px, y_top + 0.60, pz, 1.74, 0.06, 0.14, yaw, steel_l)
    return 1


def _add_embankment_wall(sc, pts_xz, height_top=0.48, thickness=0.62, skirt=1.8,
                         mat="RiverbankStoneDE", cap_mat="RiverStoneCapDE", seg_max=5.5,
                         pilaster_step=13.5):
    """Stone riverbank revetment following live terrain with buried skirt, sloped riprap
    stone toe aprons meeting the live Sierra Water cleanly, and periodic dressed-stone
    buttress pilasters. ZERO opaque water quads. Each side / pilaster is independently
    validated asphalt-free so GM_ASPHALT is never touched.
    """
    hw = thickness * 0.5
    n_seg_total = 0
    n_pil_total = 0
    dist_acc = 0.0
    next_pil = 4.0

    def side_clear(ax_, az_, bx_, bz_, nx, nz, dist):
        steps = max(2, int(math.ceil(math.hypot(bx_ - ax_, bz_ - az_) / 0.4)))
        for s_i in range(steps + 1):
            tt = s_i / float(steps)
            qx, qz = ax_ + (bx_ - ax_) * tt, az_ + (bz_ - az_) * tt
            for lat in (-0.08, 0.0, dist):
                if sc.is_asphalt(qx + nx * lat, qz + nz * lat):
                    return False
        return True

    for i in range(len(pts_xz) - 1):
        ax, az = float(pts_xz[i][0]), float(pts_xz[i][1])
        bx, bz = float(pts_xz[i + 1][0]), float(pts_xz[i + 1][1])
        dx, dz = bx - ax, bz - az
        L = math.hypot(dx, dz)
        if L < 0.6:
            continue
        ux, uz = dx / L, dz / L
        nx, nz = -uz, ux
        yaw_seg = math.atan2(uz, ux)
        ns = max(1, int(math.ceil(L / seg_max)))
        for k in range(ns):
            t0, t1 = k / float(ns), (k + 1) / float(ns)
            x0, z0 = ax + dx * t0, az + dz * t0
            x1, z1 = ax + dx * t1, az + dz * t1
            sl = math.hypot(x1 - x0, z1 - z0)
            if sl < 0.5:
                continue
            # Main revetment body clearance (core half-width + margin)
            if not side_clear(x0, z0, x1, z1, nx, nz, hw + 0.08):
                continue
            gy0, gy1 = sc.ground_y(x0, z0), sc.ground_y(x1, z1)
            top0, top1 = gy0 + height_top, gy1 + height_top
            bot0, bot1 = gy0 - skirt, gy1 - skirt
            # top cap (lighter stone coping)
            _add_quad_world(sc, [
                (x0 - nx * hw, top0, z0 - nz * hw),
                (x1 - nx * hw, top1, z1 - nz * hw),
                (x1 + nx * hw, top1, z1 + nz * hw),
                (x0 + nx * hw, top0, z0 + nz * hw),
            ], cap_mat, force_up=True, uv_scale=0.5)
            # outer & inner vertical stone faces down into buried skirt
            _add_quad_world(sc, [
                (x0 + nx * hw, bot0, z0 + nz * hw),
                (x1 + nx * hw, bot1, z1 + nz * hw),
                (x1 + nx * hw, top1, z1 + nz * hw),
                (x0 + nx * hw, top0, z0 + nz * hw),
            ], mat, uv_scale=0.55)
            _add_quad_world(sc, [
                (x1 - nx * hw, bot1, z1 - nz * hw),
                (x0 - nx * hw, bot0, z0 - nz * hw),
                (x0 - nx * hw, top0, z0 - nz * hw),
                (x1 - nx * hw, top1, z1 - nz * hw),
            ], mat, uv_scale=0.55)
            # End caps at polyline/piece endpoints so no open box ends
            if k == 0:
                _add_quad_world(sc, [
                    (x0 - nx * hw, bot0, z0 - nz * hw),
                    (x0 + nx * hw, bot0, z0 + nz * hw),
                    (x0 + nx * hw, top0, z0 + nz * hw),
                    (x0 - nx * hw, top0, z0 - nz * hw),
                ], mat, uv_scale=0.55)
            if k == ns - 1:
                _add_quad_world(sc, [
                    (x1 + nx * hw, bot1, z1 + nz * hw),
                    (x1 - nx * hw, bot1, z1 - nz * hw),
                    (x1 - nx * hw, top1, z1 - nz * hw),
                    (x1 + nx * hw, top1, z1 + nz * hw),
                ], mat, uv_scale=0.55)
            # Sloped riprap stone toe aprons (both sides independently checked off asphalt):
            # extends outward from hw -> hw+0.58 and slopes into/meets the live water plane.
            toe_w = 0.58
            for sgn in (1.0, -1.0):
                if not side_clear(x0, z0, x1, z1, nx * sgn, nz * sgn, hw + toe_w + 0.05):
                    continue
                ix0, iz0 = x0 + nx * sgn * hw, z0 + nz * sgn * hw
                ix1, iz1 = x1 + nx * sgn * hw, z1 + nz * sgn * hw
                ox0, oz0 = x0 + nx * sgn * (hw + toe_w), z0 + nz * sgn * (hw + toe_w)
                ox1, oz1 = x1 + nx * sgn * (hw + toe_w), z1 + nz * sgn * (hw + toe_w)
                y_in0, y_in1 = top0 - 0.02, top1 - 0.02
                y_out0, y_out1 = gy0 - 0.26, gy1 - 0.26
                if sgn > 0:
                    q = [(ix0, y_in0, iz0), (ix1, y_in1, iz1), (ox1, y_out1, oz1), (ox0, y_out0, oz0)]
                else:
                    q = [(ix1, y_in1, iz1), (ix0, y_in0, iz0), (ox0, y_out0, oz0), (ox1, y_out1, oz1)]
                _add_quad_world(sc, q, "RiverRiprapDarkDE", force_up=True, uv_scale=0.55)
                # Outer vertical toe face buried down to skirt level (waterside lip)
                for (px_, pz_, yt, gy_) in ((ox0, oz0, y_out0, gy0), (ox1, oz1, y_out1, gy1)):
                    pass
                _add_quad_world(sc, [
                    (ox0, bot0, oz0), (ox1, bot1, oz1),
                    (ox1, y_out1, oz1), (ox0, y_out0, oz0),
                ], "RiverRiprapDarkDE", uv_scale=0.55)
            n_seg_total += 1
        # Periodic dressed-stone buttress pilasters along the revetment polyline
        seg_len = L
        while next_pil <= dist_acc + seg_len:
            frac = (next_pil - dist_acc) / seg_len
            px = ax + dx * frac
            pz = az + dz * frac
            next_pil += pilaster_step
            # Check pilaster footprint (0.52 half-diagonal) strictly clear of asphalt
            pil_ok = True
            for rad in (0.0, 0.34, 0.58):
                for a_i in range(8):
                    if sc.is_asphalt(px + rad * math.cos(a_i * math.pi / 4.0),
                                     pz + rad * math.sin(a_i * math.pi / 4.0)):
                        pil_ok = False
                        break
                if not pil_ok:
                    break
            if not pil_ok:
                continue
            gy = sc.ground_y(px, pz)
            pil_h = height_top + 0.20
            # Dressed-stone pilaster block (0.86 along x 0.96 across x 2.0 tall buried)
            _add_box_rot(sc, px, gy + (pil_h - skirt) * 0.5, pz, 0.86, pil_h + skirt, 0.94, yaw_seg, "PilasterStoneDE")
            # Lighter dressed stone cap
            _add_box_rot(sc, px, gy + pil_h + 0.045, pz, 0.96, 0.10, 1.04, yaw_seg, cap_mat)
            n_pil_total += 1
        dist_acc += seg_len
    return n_seg_total, n_pil_total


def _add_arched_tram_shelter(sc, wx, wz, fx, fz, rx, rz, length=7.6, depth=2.15, height=2.82):
    """Cycle 6: wide, airy German tram-stop glass shelter with sleek arched steel ribs,
    transparent BusShelterGlassDE back/end/roof glazing, slim steel mullions, and interior
    timber seating bench on steel legs. Axis-aligned to local frame:
      s along (fx, fz) (platform length), d along (rx, rz) (depth, +d = back wall).
    """
    from mapkit.terrain_math import footprint_min_ground_y
    r_foot = 0.55 * math.hypot(length, depth)
    gmin = footprint_min_ground_y(sc.fsb, wx, wz, footprint_r=r_foot)
    gy = sc.ground_y(wx, wz)
    y_bot = gmin - 0.42
    hl, hd = length * 0.5, depth * 0.5

    def P(s, d, y):
        return (wx + fx * s + rx * d, y, wz + fz * s + rz * d)

    def quad_sd(s0, s1, d0, d1, y0, y1, mat, n_side=0):
        """Vertical/horizontal panel quad in (s, d, y) coords; n_side selects outward normal."""
        q = [P(s0, d0, y0), P(s1, d0, y0), P(s1, d1, y1), P(s0, d1, y1)]
        _add_quad_world(sc, q, mat, uv_scale=0.6)

    steel = "GantrySteelDE"
    steel_l = "GantrySteelLightDE"
    dark = "LampPoleDarkDE"

    # Concrete footing pads + slim arched-frame posts (3 pairs along length)
    post_ss = (-hl + 0.16, 0.0, hl - 0.16)
    for si, s in enumerate(post_ss):
        for dj in (-1.0, 1.0):
            d = dj * (hd - 0.13)
            px, _, pz = P(s, d, 0.0)
            _add_cyl_world(sc, px, pz, gmin - 0.40, gy + 0.16, 0.15, "concrete_conc", segs=6, cap_top=True)
            _add_cyl_world(sc, px, pz, gy + 0.14, gy + height - 0.02, 0.048, dark, segs=6, cap_top=True)
        # Transverse top beam connecting the post pair at each station
        a_top = P(s, -(hd - 0.13), gy + height - 0.02)
        b_top = P(s, +(hd - 0.13), gy + height - 0.02)
        _add_bar_3d(sc, a_top, b_top, 0.075, 0.09, steel)

    # Longitudinal eave rails (front & back) + crown purlin
    for d in (-(hd - 0.13), (hd - 0.13)):
        _add_bar_3d(sc, P(-hl + 0.16, d, gy + height - 0.02),
                    P(hl - 0.16, d, gy + height - 0.02), 0.08, 0.085, steel)

    # Sleek arched steel roof ribs (5 stations spanning full depth + overhang, subtle crown)
    rib_ss = (-hl - 0.18, -hl * 0.5, 0.0, hl * 0.5, hl + 0.18)
    rib_ds = [-(hd + 0.24), -hd * 0.50, 0.0, hd * 0.50, (hd + 0.20)]
    rib_ys = [height - 0.12, height + 0.16, height + 0.31, height + 0.16, height - 0.08]
    for s in rib_ss:
        for k in range(len(rib_ds) - 1):
            _add_bar_3d(sc, P(s, rib_ds[k], gy + rib_ys[k]),
                        P(s, rib_ds[k + 1], gy + rib_ys[k + 1]),
                        0.072, 0.095, steel if k in (0, 3) else steel_l)
    # Longitudinal roof purlins at outer edges & crown
    for d_p, y_p in ((rib_ds[0], rib_ys[0]), (0.0, rib_ys[2]), (rib_ds[4], rib_ys[4])):
        _add_bar_3d(sc, P(rib_ss[0], d_p, gy + y_p), P(rib_ss[-1], d_p, gy + y_p),
                    0.080, 0.085, steel)
    # Bright frontal rain gutter strip along front eave
    _add_bar_3d(sc, P(-hl - 0.20, rib_ds[0] - 0.05, gy + rib_ys[0] - 0.13),
                P(hl + 0.20, rib_ds[0] - 0.05, gy + rib_ys[0] - 0.13), 0.075, 0.075, steel_l)

    # Transparent glass roof canopy panels (between ribs, 4 bays x 4 segments)
    for bi in range(len(rib_ss) - 1):
        s0, s1 = rib_ss[bi] + 0.09, rib_ss[bi + 1] - 0.09
        for k in range(len(rib_ds) - 1):
            q = [P(s0, rib_ds[k], gy + rib_ys[k] + 0.035),
                 P(s1, rib_ds[k], gy + rib_ys[k] + 0.035),
                 P(s1, rib_ds[k + 1], gy + rib_ys[k + 1] + 0.035),
                 P(s0, rib_ds[k + 1], gy + rib_ys[k + 1] + 0.035)]
            _add_quad_world(sc, q, "BusShelterGlassDE", force_up=True, uv_scale=0.5)

    # Back glass wall (3 wide panels with slim top & bottom rails + mullions)
    d_back = hd - 0.13
    quad_sd(-hl + 0.16, hl - 0.16, d_back, d_back, gy + 0.34, gy + height - 0.10, "BusShelterGlassDE")
    _add_bar_3d(sc, P(-hl + 0.16, d_back, gy + 0.34), P(hl - 0.16, d_back, gy + 0.34), 0.055, 0.055, dark)
    _add_bar_3d(sc, P(-hl + 0.16, d_back, gy + height - 0.10), P(hl - 0.16, d_back, gy + height - 0.10), 0.055, 0.055, dark)
    # End glass windbreak at far end s=+hl-0.16 (full depth, open doorway bay kept at near end)
    s_end = hl - 0.16
    quad_sd(s_end, s_end, -(hd - 0.16), +(hd - 0.13), gy + 0.34, gy + height - 0.12, "BusShelterGlassDE")
    _add_bar_3d(sc, P(s_end, -(hd - 0.16), gy + 0.34), P(s_end, +(hd - 0.13), gy + 0.34), 0.055, 0.055, dark)
    _add_bar_3d(sc, P(s_end, -(hd - 0.16), gy + 1.98), P(s_end, +(hd - 0.13), gy + 1.98), 0.045, 0.05, dark)

    # Interior timber seating bench along back wall on steel legs
    d_b = hd - 0.50
    _add_quad_world(sc, [P(-hl + 0.65, d_b - 0.23, gy + 0.48), P(hl - 0.65, d_b - 0.23, gy + 0.48),
                         P(hl - 0.65, d_b + 0.23, gy + 0.48), P(-hl + 0.65, d_b + 0.23, gy + 0.48)],
                    "block_warm_de", force_up=True, uv_scale=0.6)
    # Front vertical fascia of seat
    quad_sd(-hl + 0.65, hl - 0.65, d_b - 0.23, d_b - 0.23, gy + 0.395, gy + 0.48, "block_warm_de")
    for s_leg in (-hl + 1.15, 0.0, hl - 1.15):
        _add_bar_3d(sc, P(s_leg, d_b, gy - 0.25), P(s_leg, d_b, gy + 0.42), 0.08, 0.08, dark)
    return 1


def _add_roof_gutter_and_downspouts(sc, bld_h, fr_main, fr_second, idx, block_id):
    """Cycle 6: projecting zinc eave gutter strips along main/second eave + vertical
    rainwater downspouts at both corners of the street-facing gable/hip facade."""
    steel = "GantrySteelDE"
    for fr_g in (fr_main, fr_second):
        Lg = fr_g["L"]
        if Lg < 2.8:
            continue
        ux, uz, nx, nz = fr_g["ux"], fr_g["uz"], fr_g["nx"], fr_g["nz"]
        p0x, p0z = fr_g["p0"]
        ye = float(bld_h.eave_y)
        d_g = 0.335

        def gp(u, y):
            return (p0x + ux * u + nx * d_g, y, p0z + uz * u + nz * d_g)

        # Gutter front trough strip + slight underside lip
        _add_quad_world(sc, [gp(0.30, ye - 0.20), gp(Lg - 0.30, ye - 0.20),
                             gp(Lg - 0.30, ye - 0.08), gp(0.30, ye - 0.08)], steel, uv_scale=0.5)
        _add_quad_world(sc, [gp(0.30, ye - 0.20), gp(Lg - 0.30, ye - 0.20),
                             gp(Lg - 0.30, ye - 0.22), gp(0.30, ye - 0.22)], steel, force_up=True, uv_scale=0.5)
    # Downspouts at both ends of main edge (strictly on wall face, embedded into gutter top)
    Lm = fr_main["L"]
    ux, uz, nx, nz = fr_main["ux"], fr_main["uz"], fr_main["nx"], fr_main["nz"]
    p0x, p0z = fr_main["p0"]
    ye = float(bld_h.eave_y)
    gy0 = float(sc.ground_y(p0x, p0z))
    for u_d in (0.42, max(0.42, Lm - 0.42)):
        bx = p0x + ux * u_d + nx * 0.075
        bz = p0z + uz * u_d + nz * 0.075
        if sc.is_asphalt(bx, bz):
            continue
        gy = float(sc.ground_y(bx, bz))
        _add_bar_3d(sc, (bx, gy - 0.25, bz), (bx, ye - 0.14, bz), 0.075, 0.075, steel)
        # Small gutter outlet elbow at top
        ex = p0x + ux * u_d + nx * 0.33
        ez = p0z + uz * u_d + nz * 0.33
        _add_bar_3d(sc, (ex, ye - 0.16, ez), (bx, ye - 0.34, bz), 0.065, 0.065, steel)


def _add_e3_hall_details(sc, bld_h, fr_main, fr_second, fp, cx, cz, idx, area, floor_h,
                         roof, wall_mat, frame_mat, atlas_key, atlas_lay, ribbon_extra=None):
    """Cycle 6: E3 commercial/industrial hall enrichment — rooftop HVAC units, skylight
    monitors, solar arrays, steel cladding accent bands, fascia signage with PIL atlas,
    and ground-floor loading bay roll-up door + entry canopy. All rooftop equipment is
    validated strictly inside the footprint polygon (zero levitation)."""
    Lm = fr_main["L"]
    Ls = fr_second["L"]
    ye = float(bld_h.eave_y)
    pt_y = float(bld_h.plinth_top_y)
    deck_y = ye + 0.16
    dark = "LampPoleDarkDE"

    def _footprint_contains_box(ux_, uz_, nx_, nz_, ox, oz, h_l, h_d):
        for sl_ in (-h_l, 0.0, h_l):
            for sd_ in (-h_d, 0.0, h_d):
                qx = ox + ux_ * sl_ + nx_ * sd_
                qz = oz + uz_ * sl_ + nz_ * sd_
                if not _point_in_poly_2d(qx, qz, fp):
                    return False
        return True

    # ---- 1. Rooftop HVAC units + skylight monitors (all grounded inside roof footprint) ----
    if roof == "flat" and area >= 300.0:
        ux, uz, nx, nz = fr_main["ux"], fr_main["uz"], fr_main["nx"], fr_main["nz"]
        yaw = math.atan2(uz, ux)
        # Place HVAC units along interior offset from center
        n_hvac = 2 if area >= 700.0 else 1
        for hi in range(n_hvac):
            off = (-1.0 if hi == 0 else 1.0) * min(5.5, Lm * 0.18)
            sd = -min(4.5, 0.2 * Ls + 1.0)
            hx = cx + ux * off + nx * sd
            hz = cz + uz * off + nz * sd
            w_b, d_b, h_b = (3.0, 1.65, 1.25) if hi == 0 else (2.2, 1.4, 1.10)
            if not _footprint_contains_box(ux, uz, nx, nz, hx, hz, w_b * 0.5 + 0.1, d_b * 0.5 + 0.1):
                continue
            # Steel skid base + casing + dark fan shroud + bright fan ring
            _add_box_rot(sc, hx, deck_y + 0.10, hz, w_b + 0.16, 0.20, d_b + 0.16, yaw, dark)
            _add_box_rot(sc, hx, deck_y + 0.20 + h_b * 0.5, hz, w_b, h_b, d_b, yaw, "HvacCasingDE")
            _add_box_rot(sc, hx - 0.28 * w_b, deck_y + 0.20 + h_b + 0.05, hz, w_b * 0.42, 0.14, d_b * 0.82, yaw, dark)
            _add_box_rot(sc, hx + 0.28 * w_b, deck_y + 0.20 + h_b + 0.05, hz, w_b * 0.42, 0.14, d_b * 0.82, yaw, dark)
            _add_box_rot(sc, hx, deck_y + 0.20 + h_b + 0.03, hz, w_b * 0.86, 0.08, d_b * 0.55, yaw, "GantrySteelLightDE")
        # Raised glazed skylight monitor ridge(s) aligned with hall main axis
        n_mon = 2 if area >= 900.0 else 1
        ml = min(10.5, max(4.0, Lm * 0.32))
        for mi in range(n_mon):
            moff = (-1.0 if n_mon == 2 and mi == 0 else (1.0 if n_mon == 2 else 0.0)) * min(6.0, Lm * 0.20)
            sd_m = min(4.0, 0.12 * Ls)
            mx_ = cx + ux * moff - nx * sd_m
            mz_ = cz + uz * moff - nz * sd_m
            mw, mh = 1.75, 0.64
            cur_ml = ml
            while cur_ml > 2.8 and not _footprint_contains_box(ux, uz, nx, nz, mx_, mz_,
                                                                cur_ml * 0.5 + 0.1, mw * 0.5 + 0.1):
                cur_ml -= 1.5
            if cur_ml <= 2.8 or not _footprint_contains_box(ux, uz, nx, nz, mx_, mz_,
                                                            cur_ml * 0.5 + 0.1, mw * 0.5 + 0.1):
                continue
            _add_box_rot(sc, mx_, deck_y + mh * 0.5, mz_, cur_ml, mh, mw, yaw, dark)
            # Glazed top pane (slightly proud) + bright metal ridge cap
            _add_box_rot(sc, mx_, deck_y + mh + 0.015, mz_, cur_ml - 0.34, 0.032, mw - 0.34, yaw, "GlassCurtainDE")
            _add_box_rot(sc, mx_, deck_y + mh + 0.06, mz_, cur_ml + 0.12, 0.06, 0.16, yaw, "GantrySteelDE")
        # Additional solar panel bank on roof for large halls
        if area >= 600.0:
            spx = cx - ux * min(4.5, Lm * 0.15) - nx * min(4.5, 0.15 * Ls + 1.5)
            spz = cz - uz * min(4.5, Lm * 0.15) - nz * min(4.5, 0.15 * Ls + 1.5)
            sl_s, sw_s = min(9.0, Lm * 0.28), 2.4
            if _footprint_contains_box(ux, uz, nx, nz, spx, spz, sl_s * 0.5 + 0.1, sw_s * 0.5 + 0.1):
                _add_box_rot(sc, spx, deck_y + 0.24, spz, sl_s, 0.12, sw_s, yaw, "SolarPanelDE")

    # ---- 2. Main-facing fascia sign + steel cladding band + entry canopy ----
    if atlas_key and Lm >= 8.0:
        ux, uz, nx, nz = fr_main["ux"], fr_main["uz"], fr_main["nx"], fr_main["nz"]
        p0x, p0z = fr_main["p0"]

        def mp(u, y, d):
            return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

        # Continuous steel fascia band above ground-floor bay line
        fy0 = pt_y + floor_h - 0.18
        fy1 = fy0 + 0.78
        _add_quad_world(sc, [mp(0.22, fy0, 0.12), mp(Lm - 0.22, fy0, 0.12),
                             mp(Lm - 0.22, fy1, 0.12), mp(0.22, fy1, 0.12)], "plinth_dark_de", uv_scale=0.5)
        _add_quad_world(sc, [mp(0.18, fy1, 0.15), mp(Lm - 0.18, fy1, 0.15),
                             mp(Lm - 0.18, fy1 + 0.07, 0.17), mp(0.18, fy1 + 0.07, 0.17)],
                        "GantrySteelLightDE", uv_scale=0.5)
        # Centered proportion-correct PIL fascia sign panel
        names = GENERIC_SHOP_NAMES.get("e3", ["Messe Kassel"])
        gname = names[idx % len(names)]
        suv = _fascia_uv(atlas_lay, gname)
        fh_s = fy1 - fy0
        sw = min(Lm * 0.42, max(2.2, fh_s * 6.0))
        uc_ = Lm * 0.5
        _add_quad_world(sc, [mp(uc_ - sw * 0.5, fy0 + 0.02, 0.145), mp(uc_ + sw * 0.5, fy0 + 0.02, 0.145),
                             mp(uc_ + sw * 0.5, fy1 - 0.02, 0.145), mp(uc_ - sw * 0.5, fy1 - 0.02, 0.145)],
                        atlas_key, uvs=[(suv[0], suv[1]), (suv[2], suv[1]), (suv[2], suv[3]), (suv[0], suv[3])])
        # Projecting steel entrance canopy over central ground-floor bay
        cu0, cu1 = max(0.6, uc_ - 2.2), min(Lm - 0.6, uc_ + 2.2)
        ok_can = True
        for cu_ in (cu0, uc_, cu1):
            qx, _, qz = mp(cu_, 0.0, 1.35)
            if sc.is_asphalt(qx, qz):
                ok_can = False
                break
        if ok_can:
            cy_ = pt_y + min(2.95, floor_h - 0.35)
            _add_quad_world(sc, [mp(cu0, cy_, 0.06), mp(cu1, cy_, 0.06),
                                 mp(cu1, cy_ - 0.09, 1.35), mp(cu0, cy_ - 0.09, 1.35)],
                            "GantrySteelDE", force_up=True, uv_scale=0.5)
            _add_quad_world(sc, [mp(cu0, cy_ - 0.22, 1.35), mp(cu1, cy_ - 0.22, 1.35),
                                 mp(cu1, cy_ - 0.09, 1.35), mp(cu0, cy_ - 0.09, 1.35)],
                            "GantrySteelLightDE", uv_scale=0.5)
            # Canopy support posts at outer corners
            for cu_ in (cu0 + 0.15, cu1 - 0.15):
                qx, _, qz = mp(cu_, 0.0, 1.28)
                gy_c = float(sc.ground_y(qx, qz))
                if not sc.is_asphalt(qx, qz):
                    _add_bar_3d(sc, (qx, gy_c - 0.25, qz), (qx, cy_ - 0.10, qz), 0.09, 0.09, "GantrySteelDE")

        # Vertical architectural cladding pilasters along main face (lean 3-face fins)
        for k in range(4):
            up = 0.55 + (Lm - 1.1) * k / 3.0
            _add_facade_fin(sc, fr_main, up, pt_y + 0.45, ye - 0.08, 0.02, 0.17, 0.24, frame_mat)

    # ---- 2b. Cycle 7/8: horizontal ribbon office glazing rows on secondary AND
    # street-visible main facades (Messeplatz-facing hall), anodized spandrel bands
    # + rooftop galvanized HVAC duct runs with riser & cowl ----
    if roof == "flat" and area >= 380.0 and Ls >= 8.5:
        n_fl = max(1, int(bld_h.floors))
        rows_ok = []
        for fl in range(1, min(n_fl, 5)):
            y_base_fl = pt_y + fl * floor_h
            yg0 = y_base_fl + 0.46
            yg1 = yg0 + 1.24
            if yg1 <= ye - 0.36:
                rows_ok.append((yg0, yg1))

        def _draw_ribbon(fr_rb, L_rb, use_rows_rb, u_a_rb, u_b_rb, bay_sp=3.2, row_tag=0, boost=False,
                         ground_store=False):
            ux_s, uz_s, nx_s, nz_s = fr_rb["ux"], fr_rb["uz"], fr_rb["nx"], fr_rb["nz"]
            p0s, p0zs = fr_rb["p0"]

            def sp_r(u, y, d):
                return (p0s + ux_s * u + nx_s * d, y, p0zs + uz_s * u + nz_s * d)

            band_w = u_b_rb - u_a_rb
            sp_mat_rb = "HallSpandrelLightDE" if boost else "AnodizedAluDE"
            fin_mat_rb = "GantrySteelLightDE" if boost else "AnodizedAluDE"
            fin_w = 0.130 if boost else 0.095
            for yg0, yg1 in use_rows_rb:
                # spandrel band spanning the strip (precast light concrete on boosted halls)
                sp_h = 0.46 if boost else 0.34
                _add_quad_world(sc, [sp_r(u_a_rb, yg0 - sp_h, 0.090), sp_r(u_b_rb, yg0 - sp_h, 0.090),
                                     sp_r(u_b_rb, yg0, 0.090), sp_r(u_a_rb, yg0, 0.090)],
                                sp_mat_rb, uv_scale=0.5)
                # Glazing ribbon assembled in ~3.1-3.2 m mullion bays (each bay = 1 glass quad)
                nb_m = max(2, int(round(band_w / bay_sp)))
                for mb_i in range(nb_m):
                    u0m = u_a_rb + band_w * mb_i / float(nb_m)
                    u1m = u_a_rb + band_w * (mb_i + 1) / float(nb_m)
                    # alternate glass atlas quadrants subtly for mild interior variation
                    qidx = (mb_i + idx + row_tag * 2) % 4
                    uvl, uvr = (0.05, 0.46) if qidx in (0, 2) else (0.52, 0.94)
                    uvb, uvt = (0.05, 0.46) if qidx in (0, 1) else (0.52, 0.94)
                    _add_quad_world(sc, [sp_r(u0m + 0.06, yg0, 0.06), sp_r(u1m - 0.06, yg0, 0.06),
                                         sp_r(u1m - 0.06, yg1, 0.06), sp_r(u0m + 0.06, yg1, 0.06)],
                                    "THA7WindowAtlasDE",
                                    uvs=[(uvl, uvb), (uvr, uvb), (uvr, uvt), (uvl, uvt)])
                    # projecting mullion fin at each bay joint
                    _add_facade_fin(sc, fr_rb, u0m, yg0 - 0.04, yg1 + 0.04, 0.05, 0.22 if boost else 0.18,
                                    fin_w, fin_mat_rb)
                # last closing mullion + top/bottom glazing rails (bright anodized strips)
                _add_facade_fin(sc, fr_rb, u_b_rb, yg0 - 0.04, yg1 + 0.04, 0.05, 0.22 if boost else 0.18,
                                fin_w, fin_mat_rb)
                rail_h = 0.15 if boost else 0.11
                _add_quad_world(sc, [sp_r(u_a_rb - 0.08, yg1, 0.11), sp_r(u_b_rb + 0.08, yg1, 0.11),
                                     sp_r(u_b_rb + 0.08, yg1 + rail_h, 0.14), sp_r(u_a_rb - 0.08, yg1 + rail_h, 0.14)],
                                "GantrySteelLightDE", uv_scale=0.5)
                _add_quad_world(sc, [sp_r(u_a_rb - 0.08, yg0 - 0.14, 0.13), sp_r(u_b_rb + 0.08, yg0 - 0.14, 0.13),
                                     sp_r(u_b_rb + 0.08, yg0 + 0.01, 0.13), sp_r(u_a_rb - 0.08, yg0 + 0.01, 0.13)],
                                "GantrySteelLightDE", force_up=True, uv_scale=0.5)

            # Cycle 9: boosted street-level ground-floor storefront ribbon (glazed bays with
            # bright galvanized mullion piers, lintel fascia & sill band) for stronger
            # street-level legibility of the large camera-facing halls in diag_corridor_01.
            if ground_store and boost and band_w >= 14.0 and floor_h >= 2.75:
                yg0_g = pt_y + 0.56
                yg1_g = pt_y + floor_h - 0.56
                nb_g = max(3, int(round(band_w / bay_sp)))
                for mb_i in range(nb_g):
                    u0m = u_a_rb + band_w * mb_i / float(nb_g)
                    u1m = u_a_rb + band_w * (mb_i + 1) / float(nb_g)
                    qidx = (mb_i + idx + 1) % 4
                    uvl, uvr = (0.05, 0.46) if qidx in (0, 2) else (0.52, 0.94)
                    uvb, uvt = (0.05, 0.46) if qidx in (0, 1) else (0.52, 0.94)
                    _add_quad_world(sc, [sp_r(u0m + 0.07, yg0_g, 0.06), sp_r(u1m - 0.07, yg0_g, 0.06),
                                         sp_r(u1m - 0.07, yg1_g, 0.06), sp_r(u0m + 0.07, yg1_g, 0.06)],
                                    "THA7WindowAtlasDE",
                                    uvs=[(uvl, uvb), (uvr, uvb), (uvr, uvt), (uvl, uvt)])
                    _add_facade_fin(sc, fr_rb, u0m, yg0_g - 0.04, yg1_g + 0.16, 0.05, 0.20, 0.15,
                                    "GantrySteelLightDE")
                _add_facade_fin(sc, fr_rb, u_b_rb, yg0_g - 0.04, yg1_g + 0.16, 0.05, 0.20, 0.15,
                                "GantrySteelLightDE")
                # bright lintel fascia above the storefront + granite/steel sill plinth band
                _add_quad_world(sc, [sp_r(u_a_rb - 0.10, yg1_g, 0.12), sp_r(u_b_rb + 0.10, yg1_g, 0.12),
                                     sp_r(u_b_rb + 0.10, yg1_g + 0.18, 0.15), sp_r(u_a_rb - 0.10, yg1_g + 0.18, 0.15)],
                                "GantrySteelLightDE", uv_scale=0.5)
                _add_quad_world(sc, [sp_r(u_a_rb - 0.10, yg0_g - 0.22, 0.09), sp_r(u_b_rb + 0.10, yg0_g - 0.22, 0.09),
                                     sp_r(u_b_rb + 0.10, yg0_g + 0.01, 0.11), sp_r(u_a_rb - 0.10, yg0_g + 0.01, 0.11)],
                                "HallSpandrelLightDE", uv_scale=0.5)

        # secondary/rear facade: 1 crisp upper ribbon band (plus 2nd row on largest halls)
        boost_hall = (area >= 900.0)
        if rows_ok:
            use_rows = rows_ok[-1:] if area < 900.0 else rows_ok[-2:]
            boost_2 = (boost_hall and Ls >= 14.0)
            _draw_ribbon(fr_second, Ls, use_rows, 0.55, Ls - 0.55, bay_sp=3.2, row_tag=0,
                         boost=boost_2, ground_store=boost_2)
        # Cycle 8/9: Messeplatz-facing main facade of large E3 halls (nearest diag_corridor_01,
        # L_main >= 20 m): continuous 2-row street-visible ribbon office glazing across the wall.
        if Lm >= 20.0 and rows_ok:
            _draw_ribbon(fr_main, Lm, rows_ok[-2:] if len(rows_ok) >= 2 else rows_ok[-1:],
                         0.75, Lm - 0.75, bay_sp=3.1, row_tag=1,
                         boost=(boost_hall and Ls >= 14.0), ground_store=(boost_hall and Ls >= 14.0))
        # Cycle 8/9: extra street-level visible side/end face (Messeplatz-facing hall toward
        # diag_corridor_01) also gets continuous ribbon office glazing so the hall reads
        # articulated at ground level from the Messeplatz corridor, not just from above.
        if ribbon_extra is not None and rows_ok:
            Le = float(ribbon_extra["L"])
            if Le >= 10.0:
                _draw_ribbon(ribbon_extra, Le, rows_ok[-2:] if len(rows_ok) >= 2 else rows_ok[-1:],
                             0.70, Le - 0.70, bay_sp=3.1, row_tag=2,
                             boost=boost_hall, ground_store=False)

        # Rooftop galvanized HVAC supply/return duct runs with elbows, stanchions,
        # vertical riser stack & exhaust cowl (all grounded on roof deck inside footprint)
        ux_r, uz_r, nx_r, nz_r = fr_main["ux"], fr_main["uz"], fr_main["nx"], fr_main["nz"]
        yaw_r = math.atan2(uz_r, ux_r)
        duct_y = deck_y + 0.46
        # Main longitudinal trunk duct offset toward second face side
        d_len = min(11.5, max(4.8, Lm * 0.36))
        d_cx = cx - nx_r * min(3.4, 0.18 * Ls + 0.8)
        d_cz = cz - nz_r * min(3.4, 0.18 * Ls + 0.8)
        if _footprint_contains_box(ux_r, uz_r, nx_r, nz_r, d_cx, d_cz, d_len * 0.5 + 0.15, 0.34):
            # trunk duct casing + brighter top flange cap + shadowed underside lip
            _add_box_rot(sc, d_cx, duct_y, d_cz, d_len, 0.34, 0.42, yaw_r, "HvacCasingDE")
            _add_box_rot(sc, d_cx, duct_y + 0.20, d_cz, d_len + 0.04, 0.055, 0.48, yaw_r, "GantrySteelLightDE")
            # circumferential duct flange straps every ~3.2 m
            n_straps = max(1, int(round(d_len / 3.2)))
            for st_i in range(n_straps + 1):
                fr_off = -d_len * 0.5 + d_len * st_i / float(n_straps)
                sx_ = d_cx + ux_r * fr_off
                sz_ = d_cz + uz_r * fr_off
                _add_box_rot(sc, sx_, duct_y, sz_, 0.085, 0.39, 0.47, yaw_r, "GantrySteelDE")
                # support stanchion legs down to roof deck at every other strap
                if st_i % 2 == 0 and n_straps >= 1:
                    for sd_ in (-0.18, 0.18):
                        lx_ = sx_ - nx_r * sd_
                        lz_ = sz_ - nz_r * sd_
                        _add_bar_3d(sc, (lx_, deck_y - 0.02, lz_), (lx_, duct_y - 0.16, lz_),
                                    0.06, 0.06, "GantrySteelDE")
            # Vertical riser stack + louvered exhaust cowl at the front end of trunk
            r_end_s = d_len * 0.5 - 0.55
            rx_ = d_cx + ux_r * r_end_s
            rz_ = d_cz + uz_r * r_end_s
            if _footprint_contains_box(ux_r, uz_r, nx_r, nz_r, rx_, rz_, 0.45, 0.45):
                _add_box_rot(sc, rx_, deck_y + 0.66, rz_, 0.46, 1.32, 0.46, yaw_r, "HvacCasingDE")
                _add_box_rot(sc, rx_, deck_y + 1.34, rz_, 0.58, 0.12, 0.58, yaw_r, "GantrySteelLightDE")
                # louvered exhaust cowl head
                _add_box_rot(sc, rx_, deck_y + 1.50, rz_, 0.70, 0.24, 0.70, yaw_r, "GantrySteelDE")
                _add_box_rot(sc, rx_, deck_y + 1.64, rz_, 0.82, 0.055, 0.82, yaw_r, "HvacCasingDE")
                # vertical riser mid flange band
                _add_box_rot(sc, rx_, deck_y + 0.68, rz_, 0.52, 0.06, 0.52, yaw_r, "GantrySteelDE")

    # ---- 3. Second face loading bay roll-up steel door + pallet plinth ----
    if roof in ("flat",) and area >= 450.0 and Ls >= 9.0:
        ux2, uz2, nx2, nz2 = fr_second["ux"], fr_second["uz"], fr_second["nx"], fr_second["nz"]
        p0x2, p0z2 = fr_second["p0"]
        uc2 = Ls * (0.36 if idx % 2 == 0 else 0.64)
        dw = min(4.0, Ls * 0.34)
        dh = min(3.35, floor_h - 0.30)
        if dh >= 2.2 and dw >= 2.4:
            def mp2(u, y, d):
                return (p0x2 + ux2 * u + nx2 * d, y, p0z2 + uz2 * u + nz2 * d)

            # Concrete apron/dock curb (flush around ground, off asphalt)
            corners_chk = [mp2(uc2 - dw * 0.5 - 0.3, 0, 0.35), mp2(uc2 + dw * 0.5 + 0.3, 0, 0.35),
                           mp2(uc2 - dw * 0.5 - 0.3, 0, 0.05), mp2(uc2 + dw * 0.5 + 0.3, 0, 0.05)]
            if all(not sc.is_asphalt(qx, qz) for qx, _, qz in corners_chk):
                # Recessed steel sectional loading door (GarageDoorSteelDE)
                _add_quad_world(sc, [mp2(uc2 - dw * 0.5, pt_y + 0.05, 0.045),
                                     mp2(uc2 + dw * 0.5, pt_y + 0.05, 0.045),
                                     mp2(uc2 + dw * 0.5, pt_y + dh, 0.045),
                                     mp2(uc2 - dw * 0.5, pt_y + dh, 0.045)],
                                "GarageDoorSteelDE", uv_scale=0.4)
                # Steel jambs + lintel + projecting dock lintel canopy
                for uu in (uc2 - dw * 0.5 - 0.14, uc2 + dw * 0.5 + 0.14):
                    _add_quad_world(sc, [mp2(uu - 0.14, pt_y + 0.02, 0.22),
                                         mp2(uu + 0.14, pt_y + 0.02, 0.22),
                                         mp2(uu + 0.14, pt_y + dh + 0.20, 0.22),
                                         mp2(uu - 0.14, pt_y + dh + 0.20, 0.22)],
                                    frame_mat, uv_scale=0.5)
                _add_quad_world(sc, [mp2(uc2 - dw * 0.5 - 0.28, pt_y + dh, 0.24),
                                     mp2(uc2 + dw * 0.5 + 0.28, pt_y + dh, 0.24),
                                     mp2(uc2 + dw * 0.5 + 0.28, pt_y + dh + 0.36, 0.24),
                                     mp2(uc2 - dw * 0.5 - 0.28, pt_y + dh + 0.36, 0.24)],
                                frame_mat, uv_scale=0.5)
                # Concrete dock ramp lip flush with ground
                _add_quad_world(sc, [mp2(uc2 - dw * 0.5 - 0.18, pt_y + 0.02, 0.03),
                                     mp2(uc2 + dw * 0.5 + 0.18, pt_y + 0.02, 0.03),
                                     mp2(uc2 + dw * 0.5 + 0.18, pt_y + 0.02, 0.85),
                                     mp2(uc2 - dw * 0.5 - 0.18, pt_y + 0.02, 0.85)],
                                "concrete_conc", force_up=True, uv_scale=0.5)


def _add_bank_shrubs(sc, pts_xz, seed, height=0.95, width=0.92, max_len=9.5, step_m=3.4):
    """Cycle 6: lightweight low overhanging riverbank shrubs/reeds along revetment edge using
    sparse organic alphaMode=MASK botanical leaf cards (zero opaque water quads; live Sierra
    Water completely uncovered; 2 crossed/tilted leaf cards per ~2.4 m station for tight budget)."""
    rng = random.Random(int(seed))
    pts = []
    for i in range(len(pts_xz) - 1):
        a, b = pts_xz[i], pts_xz[i + 1]
        d = math.hypot(b[0] - a[0], b[1] - a[1])
        if d < 1e-4:
            continue
        steps = max(1, int(math.ceil(d / float(step_m))))
        for k in range(steps + (1 if i == len(pts_xz) - 2 else 0)):
            t = k / float(steps)
            pts.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    n_cards = 0
    for i, (px, pz) in enumerate(pts):
        if sc.is_asphalt(px, pz):
            continue
        ok = True
        for rad in (0.45, 0.85):
            for ai in range(6):
                ang = ai * math.pi / 3.0
                if sc.is_asphalt(px + rad * math.cos(ang), pz + rad * math.sin(ang)):
                    ok = False
                    break
            if not ok:
                break
        if not ok:
            continue
        gy = float(sc.ground_y(px, pz))
        if i < len(pts) - 1:
            tx, tz = pts[i + 1][0] - px, pts[i + 1][1] - pz
        else:
            tx, tz = px - pts[i - 1][0], pz - pts[i - 1][1]
        tl = math.hypot(tx, tz) or 1.0
        tx, tz = tx / tl, tz / tl
        nx, nz = -tz, tx
        # Cycle 7: 3 layered shoreline cards per station — (0) lateral bushy shrub,
        # (1) drooping overhang card, (2) slender vertical reed/sedge clump
        for k in range(3):
            if k == 0:
                side = 1.0 if (rng.random() < 0.5) else -1.0
                lat = side * width * (0.22 + 0.16 * rng.random())
                h_frac = 0.36 + 0.22 * rng.random()
                sz = 0.80 + 0.24 * rng.random()
                tilt = rng.uniform(-0.24, 0.24)
                yaw_c = math.atan2(-nz * side, nx * side) + rng.uniform(-0.55, 0.55)
                half_u, half_v = sz * 0.58, sz * 0.50
            elif k == 1:
                lat = rng.uniform(-0.32, 0.32) * width
                h_frac = 0.86 + 0.24 * rng.random()
                sz = 0.96 + 0.30 * rng.random()
                tilt = math.pi * 0.5 + rng.uniform(-0.50, 0.50)
                yaw_c = rng.uniform(0.0, math.tau)
                half_u, half_v = sz * 0.58, sz * 0.50
            else:
                # tall slender reed/sedge card at shoreline lip
                side = 1.0 if (rng.random() < 0.5) else -1.0
                lat = side * width * (0.30 + 0.14 * rng.random())
                h_frac = 0.62 + 0.26 * rng.random()
                tilt = rng.uniform(-0.10, 0.10)
                yaw_c = rng.uniform(0.0, math.tau)
                half_u, half_v = 0.38, 0.62
            wx = px + nx * lat + tx * rng.uniform(-0.35, 0.35)
            wz = pz + nz * lat + tz * rng.uniform(-0.35, 0.35)
            wy = gy + height * h_frac + rng.uniform(-0.05, 0.06)
            cy, sy = math.cos(yaw_c), math.sin(yaw_c)
            ct, st = math.cos(tilt), math.sin(tilt)
            u_vec = (cy * ct, sy * ct, st)
            v_vec = (-sy, cy, 0.92)
            c_loc = sc.to_local(wx, wy, wz)
            mat_c = "BotanicalLeafMaskDE" if ((i + k) % 3 != 0) else "BotanicalLeafDarkDE"
            sc.add_foliage_card(c_loc, u_vec, v_vec, half_u, half_v, mat_name=mat_c)
            n_cards += 1
    return n_cards


def _add_paved_island(sc, pts, mat_top="block_warm_de", mat_curb="TransitEdgeStoneDE",
                      mat_curb_in="HubLightGraniteDE", skirt=1.10, raise_m=0.055, curb_w=0.36, uv_scale=0.45):
    """Cycle 6: warm sandstone-paved foreground sidewalk island with rounded 2-tone granite
    curb apron, following a flat deck strictly above all local FSB ground/road heights."""
    pts = _ensure_ccw(list(pts))
    n = len(pts)
    if n < 3:
        return 0
    cx, cz = _poly_centroid(pts)
    # Sample max ground across boundary + interior grid so nothing pokes through
    ys = [float(sc.ground_y(x, z)) for x, z in pts]
    ys += [float(sc.ground_y(x, z)) for x, z in _sample_poly_centroid_pts(pts)]
    # Also check surrounding road height near boundary
    for x, z in pts:
        dx, dz = cx - x, cz - z
        dl = math.hypot(dx, dz) or 1.0
        ys.append(float(sc.ground_y(x + dx / dl * 1.2, z + dz / dl * 1.2)))
    y_deck = max(ys) + raise_m

    def _inset_poly(t):
        out = []
        for x, z in pts:
            dx, dz = cx - x, cz - z
            dl = math.hypot(dx, dz) or 1.0
            out.append((x + dx / dl * t, z + dz / dl * t))
        return out

    inset_d = _inset_poly(curb_w * 0.46)
    inset = _inset_poly(curb_w)

    # Top surface (warm sandstone paving)
    for i0, i1, i2 in _triangulate_poly_2d(inset):
        tri = [inset[i0], inset[i1], inset[i2]]
        lpts = [sc.to_local(x, y_deck, z) for x, z in tri]
        e1 = (lpts[1][0] - lpts[0][0], lpts[1][1] - lpts[0][1])
        e2 = (lpts[2][0] - lpts[0][0], lpts[2][1] - lpts[0][1])
        if e1[0] * e2[1] - e1[1] * e2[0] >= 0:
            pts2 = (lpts[0], lpts[1], lpts[2])
        else:
            pts2 = (lpts[0], lpts[2], lpts[1])
        uvs = [(p[0] * uv_scale, -p[1] * uv_scale) for p in pts2]
        sc.mesh.add_face([sc.mesh.add_vert(*p) for p in pts2], mat_top, uvs=uvs)

    # 2-tone granite curb ring (outer dark granite + inner light granite coping)
    for i in range(n):
        j = (i + 1) % n
        a, b = pts[i], pts[j]
        ad, bd = inset_d[i], inset_d[j]
        ai, bi = inset[i], inset[j]
        _add_quad_world(sc, [(a[0], y_deck + 0.014, a[1]), (b[0], y_deck + 0.014, b[1]),
                             (bd[0], y_deck + 0.014, bd[1]), (ad[0], y_deck + 0.014, ad[1])],
                        mat_curb, force_up=True, uv_scale=0.6)
        _add_quad_world(sc, [(ad[0], y_deck + 0.004, ad[1]), (bd[0], y_deck + 0.004, bd[1]),
                             (bi[0], y_deck + 0.004, bi[1]), (ai[0], y_deck + 0.004, ai[1])],
                        mat_curb_in, force_up=True, uv_scale=0.6)
    # Vertical outer face + buried skirt (robust outward-normal orientation)
    for i in range(n):
        j = (i + 1) % n
        a, b = pts[i], pts[j]
        dx, dz = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dz)
        if L < 1e-4:
            continue
        yb_a = min(float(sc.ground_y(a[0], a[1])), y_deck) - skirt
        yb_b = min(float(sc.ground_y(b[0], b[1])), y_deck) - skirt
        yt = y_deck - 0.012
        q = [(a[0], yt, a[1]), (b[0], yt, b[1]), (b[0], yb_b, b[1]), (a[0], yb_a, a[1])]
        l0 = sc.to_local(*q[0]); l1 = sc.to_local(*q[1]); l2 = sc.to_local(*q[2]); l3 = sc.to_local(*q[3])
        e1 = (l1[0] - l0[0], l1[1] - l0[1], l1[2] - l0[2])
        e2 = (l3[0] - l0[0], l3[1] - l0[1], l3[2] - l0[2])
        cnx = e1[1] * e2[2] - e1[2] * e2[1]
        cny = e1[2] * e2[0] - e1[0] * e2[2]
        mx, mz = 0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])
        nx, nz = (mx - cx), (mz - cz)
        dl = math.hypot(nx, nz) or 1.0
        nx, nz = nx / dl, nz / dl
        if cnx * nx + cny * (-nz) >= 0:
            pts_l = (l0, l1, l2, l3)
        else:
            pts_l = (l0, l3, l2, l1)
        sc.mesh.add_face([sc.mesh.add_vert(*p) for p in pts_l], mat_curb,
                         uvs=[(0, 0), (L * 0.6, 0), (L * 0.6, 0.6), (0, 0.6)])
    return n


def _sample_poly_centroid_pts(pts):
    xs = [p[0] for p in pts]
    zs = [p[1] for p in pts]
    x0, x1, z0, z1 = min(xs), max(xs), min(zs), max(zs)
    out = []
    for ix in range(4):
        for iz in range(4):
            px = x0 + (x1 - x0) * (ix + 0.5) / 4.0
            pz = z0 + (z1 - z0) * (iz + 0.5) / 4.0
            if _point_in_poly_2d(px, pz, pts):
                out.append((px, pz))
    return out if out else [_poly_centroid(pts)]


def _add_facade_fin(sc, fr, u, y0, y1, d0=0.015, d1=0.21, width=0.11, mat="AnodizedAluDE"):
    """Vertical anodized aluminium curtain-wall fin projecting from a facade (4 quads = 8 tris)."""
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def pt(uu, yy, dd):
        return (p0x + ux * uu + nx * dd, yy, p0z + uz * uu + nz * dd)

    hw = width * 0.5
    # front face facing outward (+n)
    _add_quad_world(sc, [pt(u - hw, y0, d1), pt(u + hw, y0, d1),
                         pt(u + hw, y1, d1), pt(u - hw, y1, d1)], mat, uv_scale=0.5)
    # left side (-u outward)
    _add_quad_world(sc, [pt(u - hw, y0, d0), pt(u - hw, y0, d1),
                         pt(u - hw, y1, d1), pt(u - hw, y1, d0)], mat, uv_scale=0.5)
    # right side (+u outward)
    _add_quad_world(sc, [pt(u + hw, y0, d1), pt(u + hw, y0, d0),
                         pt(u + hw, y1, d0), pt(u + hw, y1, d1)], mat, uv_scale=0.5)
    # top cap
    _add_quad_world(sc, [pt(u - hw, y1, d0), pt(u + hw, y1, d0),
                         pt(u + hw, y1, d1), pt(u - hw, y1, d1)], mat, force_up=True, uv_scale=0.5)


def _add_spandrel_band(sc, fr, u0, u1, y0, y1, d=0.045, mat="AnodizedAluDE"):
    """Horizontal anodized spandrel band across a tower facade (2 tris)."""
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    _add_quad_world(sc, [
        (p0x + ux * u0 + nx * d, y0, p0z + uz * u0 + nz * d),
        (p0x + ux * u1 + nx * d, y0, p0z + uz * u1 + nz * d),
        (p0x + ux * u1 + nx * d, y1, p0z + uz * u1 + nz * d),
        (p0x + ux * u0 + nx * d, y1, p0z + uz * u0 + nz * d),
    ], mat, uv_scale=0.5)


# ---------------------------------------------------------------------------
# Facade & building helpers
# ---------------------------------------------------------------------------
def _pick_style(bld, idx, district):
    nm = (bld.get("name") or "").lower()
    bt = (bld.get("building_type") or "").lower()
    rs = (bld.get("roof_shape") or "").lower()
    area = float(bld.get("area_m2") or 0.0)
    h = float(bld.get("height_m") or 10.0)

    if "herderschule" in nm or bt == "school":
        return "brick_sand_de", "flat", "roof_slate_de"
    if district == "e1" and h >= 16.0 and area >= 240.0:
        walls = ["ContemporaryDarkDE", "plaster_cream_de", "plaster_warm_de", "brick_sand_de"]
        return walls[idx % len(walls)], "flat", "roof_slate_de"
    if district == "e3" and h >= 8.5 and (area >= 450.0 or bt in ("industrial", "commercial", "office")):
        return ("plaster_grey_de" if idx % 2 == 0 else "plaster_cream_de"), "flat", "roof_metal_de"
    if bt in ("garages", "garage", "greenhouse", "roof", "hut"):
        return "concrete_conc", "flat", ("roof_metal_de" if bt == "roof" else "concrete_conc")
    if "flat" in rs or bt in ("commercial", "office", "hotel"):
        wall = "plaster_cream_de" if idx % 2 == 0 else "plaster_warm_de"
        return wall, "flat", ("roof_slate_de" if h > 11.0 else "concrete_conc")
    wall = WALL_MATS[idx % len(WALL_MATS)]
    roof = "gable" if idx % 3 != 2 else "hip"
    roof_mat = "roof_clay_de" if idx % 2 == 0 else "roof_slate_de"
    return wall, roof, roof_mat


def _emit_window(sc, fr, uc, wy0, ww, wh, frame_mat, style="simple", variant=0,
                 reveal=0.0, wall_mat=None, reveal_bottom=True):
    """Crisp 3D German window: THA7 glass quad + projecting sill + 3D frame bars.

    `variant` deterministically cycles subtle interior blind/curtain/glow variations
    behind the glazing (zero extra textures, non-emissive solid-color blinds).
    Cycle 5/6: `reveal > 0` adds a true 18 cm deep 3D masonry jamb/head/sill reveal
    surround in `wall_mat` around the window aperture with inward-facing reveal
    soffits toward the recessed glazing. Upper-floor reveals (`fl >= 2`) skip the
    never-visible upward-facing bottom soffit (`reveal_bottom=False`) for budget.
    """
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    y0, y1 = wy0, wy0 + wh
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def pt(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    def quad(ua, ub, ya, yb, d, mat, uv=(0.0, 0.0, 1.0, 1.0)):
        l_pts = [sc.to_local(*pt(ua, ya, d)), sc.to_local(*pt(ub, ya, d)),
                 sc.to_local(*pt(ub, yb, d)), sc.to_local(*pt(ua, yb, d))]
        e1 = (l_pts[1][0] - l_pts[0][0], l_pts[1][1] - l_pts[0][1], l_pts[1][2] - l_pts[0][2])
        e2 = (l_pts[3][0] - l_pts[0][0], l_pts[3][1] - l_pts[0][1], l_pts[3][2] - l_pts[0][2])
        cnx = e1[1] * e2[2] - e1[2] * e2[1]
        cny = e1[2] * e2[0] - e1[0] * e2[2]
        if cnx * nx + cny * (-nz) >= 0.0:
            pts2 = tuple(l_pts)
        else:
            pts2 = (l_pts[1], l_pts[0], l_pts[3], l_pts[2])
        idxs = [sc.mesh.add_vert(*p) for p in pts2]
        u0_, v0_, u1_, v1_ = uv
        sc.mesh.add_face(idxs, mat, uvs=[(u0_, v0_), (u1_, v0_), (u1_, v1_), (u0_, v1_)])

    def quad_n(corners_w, mat, expect_w, uv_w=0.6, uv_h=0.4):
        """Oriented quad for reveal faces: local normal aligned with expect_w (world XZ/Y)."""
        q = [sc.to_local(*p) for p in corners_w]
        ex = (expect_w[0], expect_w[2], expect_w[1])
        e1 = (q[1][0] - q[0][0], q[1][1] - q[0][1], q[1][2] - q[0][2])
        e2 = (q[2][0] - q[0][0], q[2][1] - q[0][1], q[2][2] - q[0][2])
        nx_ = e1[1] * e2[2] - e1[2] * e2[1]
        ny_ = e1[2] * e2[0] - e1[0] * e2[2]
        nz_ = e1[0] * e2[1] - e1[1] * e2[0]
        if nx_ * ex[0] + ny_ * ex[1] + nz_ * ex[2] >= 0.0:
            pts = (q[0], q[1], q[2], q[3])
            uvq = [(0.0, 0.0), (uv_w, 0.0), (uv_w, uv_h), (0.0, uv_h)]
        else:
            pts = (q[0], q[3], q[2], q[1])
            uvq = [(0.0, 0.0), (0.0, uv_h), (uv_w, uv_h), (uv_w, 0.0)]
        idxs = [sc.mesh.add_vert(*p) for p in pts]
        sc.mesh.add_face(idxs, mat, uvs=uvq)

    # Cycle 5: true deep 3D masonry window reveal surround (jamb/head/sill boxes
    # projecting 18-20 cm proud of the wall with inward-facing reveal soffits).
    if reveal and reveal >= 0.08:
        rd = float(reveal)
        rmat = wall_mat or frame_mat
        jw = 0.075
        d_back = 0.030  # recessed glazing plane depth
        um = 2.0  # mat_bank uv_meters
        # Projecting front faces of the masonry surround (outward, +n) with metric UVs
        quad(u0 - jw, u0, y0, y1 + jw, rd, rmat, uv=(0.0, 0.0, jw / um, (wh + jw) / um))
        quad(u1, u1 + jw, y0, y1 + jw, rd, rmat, uv=(0.0, 0.0, jw / um, (wh + jw) / um))
        quad(u0, u1, y1, y1 + jw, rd, rmat, uv=(0.0, 0.0, ww / um, jw / um))
        quad(u0 - jw - 0.04, u1 + jw + 0.04, y0 - 0.13, y0, rd + 0.015, rmat,
             uv=(0.0, 0.0, (ww + 2.0 * jw + 0.08) / um, 0.13 / um))
        # Inner reveal soffits gazing into the 18 cm deep cavity toward the glass
        quad_n([pt(u0, y0, rd), pt(u0, y1, rd), pt(u0, y1, d_back), pt(u0, y0, d_back)],
               rmat, (ux, 0.0, uz), rd / um, max(0.25, wh / um))
        quad_n([pt(u1, y0, rd), pt(u1, y1, rd), pt(u1, y1, d_back), pt(u1, y0, d_back)],
               rmat, (-ux, 0.0, -uz), rd / um, max(0.25, wh / um))
        quad_n([pt(u0, y1, rd), pt(u1, y1, rd), pt(u1, y1, d_back), pt(u0, y1, d_back)],
               rmat, (0.0, -1.0, 0.0), max(0.25, ww / um), rd / um)
        if reveal_bottom:
            quad_n([pt(u0, y0, rd), pt(u1, y0, rd), pt(u1, y0, d_back), pt(u0, y0, d_back)],
                   rmat, (0.0, 1.0, 0.0), max(0.25, ww / um), rd / um)

    # Cycle 4: subtle interior blind / curtain / warm-light variation via THA7 quadrants
    # (zero extra tris for the 4-way atlas variation; only ~15% of windows get a solid blind/glow quad).
    atlases = (
        (0.05, 0.05, 0.45, 0.95),  # top-left: brighter sky-sheen pane
        (0.52, 0.05, 0.95, 0.95),  # top-right: inset darker blind silhouette
        (0.05, 0.52, 0.45, 0.95),  # bottom-left: deeper interior shade
        (0.52, 0.52, 0.95, 0.95),  # bottom-right: dark interior pane
    )
    uv_q = atlases[variant % 4]
    do_blind = (variant % 10 == 0)
    do_glow = (variant % 17 == 2)
    blind_mat = ("BlindCreamDE", "BlindGreyDE", "BlindWarmDE")[(variant // 10) % 3]
    blind_frac = (0.36, 0.44, 0.30)[(variant // 10) % 3]

    if do_blind:
        # Partially lowered blind upper band behind recessed glass (2 quads: blind + glass)
        quad(u0, u1, y0 + wh * (1.0 - blind_frac), y1, 0.020, blind_mat)
        quad(u0, u1, y0, y1 - wh * blind_frac, 0.027, "THA7WindowAtlasDE", uv=uv_q)
    else:
        # Recessed glass pane (THA7WindowAtlasDE) with alternating atlas quadrant
        quad(u0, u1, y0, y1, 0.028, "THA7WindowAtlasDE", uv=uv_q)
        if do_glow:
            quad(u0 + 0.08, u1 - 0.08, y0 + 0.05, y0 + wh * 0.34, 0.040, "InteriorWarmGlowDE")
    if style == "lean":
        # Rear/far facade window: glass + projecting sill + head (6 tris)
        quad(u0 - 0.06, u1 + 0.06, y0 - 0.10, y0, 0.10, frame_mat)
        quad(u0, u1, y1, y1 + 0.07, 0.06, frame_mat)
        return
    if style == "basic":
        # Cycle 8: E3 non-main face lean framed window: glass + projecting sill + head (6 tris)
        quad(u0 - 0.06, u1 + 0.06, y0 - 0.10, y0, 0.11, frame_mat)
        quad(u0, u1, y1, y1 + 0.07, 0.06, frame_mat)
        return
    if style == "simple":
        # 7 quads = 14 tris: projecting sill + head + jambs + center mullion for readable framed windows
        quad(u0 - 0.07, u1 + 0.07, y0 - 0.11, y0, 0.12, frame_mat)
        quad(u0, u1, y1, y1 + 0.08, 0.07, frame_mat)
        quad(u0 - 0.07, u0, y0, y1, 0.075, frame_mat)
        quad(u1, u1 + 0.07, y0, y1, 0.075, frame_mat)
        if ww >= 0.95:
            um = uc
            quad(um - 0.032, um + 0.032, y0, y1, 0.058, frame_mat)
        return
    if style == "ribbon":
        # 6 quads = 12 tris: glass + sill + head + 2 mullions + 1 transom (lean modern ribbon)
        quad(u0, u0 + 0.085, y0, y1, 0.065, frame_mat)
        quad(u1 - 0.085, u1, y0, y1, 0.065, frame_mat)
        quad(u0, u1, y1 - 0.085, y1, 0.065, frame_mat)
        um1 = uc - ww * 0.17
        um2 = uc + ww * 0.17
        quad(um1 - 0.032, um1 + 0.032, y0, y1, 0.060, frame_mat)
        quad(um2 - 0.032, um2 + 0.032, y0, y1, 0.060, frame_mat)
        quad(u0 - 0.07, u1 + 0.07, y0 - 0.12, y0 - 0.085, 0.14, frame_mat)
        # horizontal transom bar for framed curtain-wall rhythm
        yt = y0 + wh * 0.62
        quad(u0, u1, yt - 0.028, yt + 0.028, 0.058, frame_mat)
        return
    # casement / raffstore: 7-9 quads = 14-18 tris
    fw, fd = 0.085, 0.07
    quad(u0, u0 + fw, y0, y1, fd, frame_mat)
    quad(u1 - fw, u1, y0, y1, fd, frame_mat)
    quad(u0, u1, y1 - fw, y1, fd, frame_mat)
    quad(u0, u1, y0, y0 + fw, fd, frame_mat)
    if style == "raffstore":
        quad(u0 + fw, u1 - fw, y1 - wh * 0.24, y1 - fw, 0.042, "RedSteelDE")
        quad(u0 - 0.04, u1 + 0.04, y1 + 0.02, y1 + 0.16, fd + 0.02, "RedSteelDE")
    else:
        um = uc
        quad(um - 0.03, um + 0.03, y0 + fw, y1 - fw, 0.058, frame_mat)
        # transom bar at 62% height for classic German casement appearance
        yt = y0 + wh * 0.62
        # keep within frame jambs
        quad(u0 + fw, u1 - fw, yt - 0.028, yt + 0.028, 0.056, frame_mat)
    quad(u0 - 0.07, u1 + 0.07, y0 - 0.12, y0 - 0.085, 0.14, frame_mat)


def _emit_door(sc, fr, uc, floor_h, frame_mat="DarkMetalFrameDE"):
    ww, wh = 1.12, min(2.18, floor_h - 0.62)
    if wh < 1.4:
        return
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    y0 = 0.66
    y1 = y0 + wh
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def pt(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    def quad(ua, ub, ya, yb, d, mat, uv=(0.0, 0.0, 1.0, 1.0)):
        l_pts = [sc.to_local(*pt(ua, ya, d)), sc.to_local(*pt(ub, ya, d)),
                 sc.to_local(*pt(ub, yb, d)), sc.to_local(*pt(ua, yb, d))]
        e1 = (l_pts[1][0] - l_pts[0][0], l_pts[1][1] - l_pts[0][1], l_pts[1][2] - l_pts[0][2])
        e2 = (l_pts[3][0] - l_pts[0][0], l_pts[3][1] - l_pts[0][1], l_pts[3][2] - l_pts[0][2])
        cnx = e1[1] * e2[2] - e1[2] * e2[1]
        cny = e1[2] * e2[0] - e1[0] * e2[2]
        if cnx * nx + cny * (-nz) >= 0.0:
            pts2 = tuple(l_pts)
        else:
            pts2 = (l_pts[1], l_pts[0], l_pts[3], l_pts[2])
        idxs = [sc.mesh.add_vert(*p) for p in pts2]
        u0_, v0_, u1_, v1_ = uv
        sc.mesh.add_face(idxs, mat, uvs=[(u0_, v0_), (u1_, v0_), (u1_, v1_), (u0_, v1_)])

    quad(u0, u1, y0, y1, 0.06, "plinth_dark_de")
    quad(u0 - 0.10, u0, y0, y1 + 0.10, 0.10, frame_mat)
    quad(u1, u1 + 0.10, y0, y1 + 0.10, 0.10, frame_mat)
    quad(u0, u1, y1, y1 + 0.11, 0.10, frame_mat)
    quad(u0 - 0.28, u1 + 0.28, y1 + 0.14, y1 + 0.26, 0.62, frame_mat)


def _emit_shopfront_band(sc, fr, y_base, sh, sign_key=None, awning_color=None,
                         frame_mat="DarkMetalFrameDE", margin=0.06, blade_key=None,
                         blade_text=None, blade_bg=None, blade_fg=None,
                         sign_uv=(0.0, 0.0, 1.0, 1.0), blade_uv=None,
                         hero_reveal=False, wall_mat=None):
    """Continuous ground-floor commercial glazing + mullions + fascia sign + awning
    with deeper fabric projection & triangular side cheeks + optional projecting double-sided
    hanging corner blade sign."""
    L = fr["L"]
    if L < 5.0:
        return {"blade": False, "piers": False}
    u0 = max(0.30, L * margin)
    u1 = min(L - 0.30, L * (1.0 - margin))
    if u1 - u0 < 3.0:
        return {"blade": False, "piers": False}
    y0 = y_base + 0.06
    y1 = y_base + sh - 0.06
    if y1 - y0 < 1.4:
        return {"blade": False, "piers": False}
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def pt(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    def quad(ua, ub, ya, yb, d, mat, uv=(0.0, 0.0, 1.0, 1.0)):
        l_pts = [sc.to_local(*pt(ua, ya, d)), sc.to_local(*pt(ub, ya, d)),
                 sc.to_local(*pt(ub, yb, d)), sc.to_local(*pt(ua, yb, d))]
        e1 = (l_pts[1][0] - l_pts[0][0], l_pts[1][1] - l_pts[0][1], l_pts[1][2] - l_pts[0][2])
        e2 = (l_pts[3][0] - l_pts[0][0], l_pts[3][1] - l_pts[0][1], l_pts[3][2] - l_pts[0][2])
        cnx = e1[1] * e2[2] - e1[2] * e2[1]
        cny = e1[2] * e2[0] - e1[0] * e2[2]
        if cnx * nx + cny * (-nz) >= 0.0:
            pts2 = tuple(l_pts)
        else:
            pts2 = (l_pts[1], l_pts[0], l_pts[3], l_pts[2])
        idxs = [sc.mesh.add_vert(*p) for p in pts2]
        u0_, v0_, u1_, v1_ = uv
        sc.mesh.add_face(idxs, mat, uvs=[(u0_, v0_), (u1_, v0_), (u1_, v1_), (u0_, v1_)])

    def quad_n(corners_w, mat, expect_w, uv_w=0.6, uv_h=0.4):
        """Oriented reveal quad: local normal aligned with expect_w (world X, Y, Z)."""
        q = [sc.to_local(*p) for p in corners_w]
        ex = (expect_w[0], expect_w[2], expect_w[1])
        e1 = (q[1][0] - q[0][0], q[1][1] - q[0][1], q[1][2] - q[0][2])
        e2 = (q[2][0] - q[0][0], q[2][1] - q[0][1], q[2][2] - q[0][2])
        nx_ = e1[1] * e2[2] - e1[2] * e2[1]
        ny_ = e1[2] * e2[0] - e1[0] * e2[2]
        nz_ = e1[0] * e2[1] - e1[1] * e2[0]
        if nx_ * ex[0] + ny_ * ex[1] + nz_ * ex[2] >= 0.0:
            pts = (q[0], q[1], q[2], q[3])
            uvq = [(0.0, 0.0), (uv_w, 0.0), (uv_w, uv_h), (0.0, uv_h)]
        else:
            pts = (q[0], q[3], q[2], q[1])
            uvq = [(0.0, 0.0), (0.0, uv_h), (uv_w, uv_h), (uv_w, 0.0)]
        idxs = [sc.mesh.add_vert(*p) for p in pts]
        sc.mesh.add_face(idxs, mat, uvs=uvq)

    # Recessed glass storefront
    quad(u0, u1, y0 + 0.18, y1, 0.035, "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.95))
    # Dark kickplate plinth band at bottom
    quad(u0, u1, y0, y0 + 0.18, 0.06, "plinth_dark_de")
    # Top & bottom frame transoms
    quad(u0 - 0.05, u1 + 0.05, y1, y1 + 0.12, 0.075, frame_mat)
    # Vertical mullions every ~2.5m
    n_v = max(2, int(round((u1 - u0) / 2.5)))
    for k in range(n_v + 1):
        um = u0 + (u1 - u0) * k / n_v
        quad(um - 0.045, um + 0.045, y0, y1, 0.08, frame_mat)
    # Cycle 5: 18 cm deep projecting masonry piers flanking hero street shopfronts
    placed_piers = False
    if hero_reveal:
        rmat = wall_mat or frame_mat
        rd = 0.20
        p_um = u0 - 0.06
        p_up = u1 + 0.06
        ok_pier = True
        for pu_ in (p_um - 0.10, p_up + 0.10):
            for dd_ in (0.10, rd + 0.05):
                qx_, qy_, qz_ = pt(pu_, 0.0, dd_)
                if sc.is_asphalt(qx_, qz_):
                    ok_pier = False
                    break
            if not ok_pier:
                break
        if ok_pier:
            py1 = y1 + 0.14
            um = 2.0
            for pA, pB, sgn_u in ((p_um - 0.18, p_um, 1.0), (p_up, p_up + 0.18, -1.0)):
                # Front masonry pier face (outward +n) with metric UVs
                quad(pA, pB, y0, py1, rd, rmat, uv=(0.0, 0.0, 0.18 / um, (py1 - y0) / um))
                # Inner reveal cheek facing into the glazed shopfront cavity
                u_in = pB if sgn_u > 0 else pA
                quad_n([pt(u_in, y0, rd), pt(u_in, py1, rd),
                        pt(u_in, py1, 0.03), pt(u_in, y0, 0.03)],
                       rmat, (ux * sgn_u, 0.0, uz * sgn_u), rd / um, (py1 - y0) / um)
                # Top cap return
                quad_n([pt(pA, py1, rd), pt(pB, py1, rd),
                        pt(pB, py1, 0.02), pt(pA, py1, 0.02)],
                       rmat, (0.0, 1.0, 0.0), 0.18 / um, rd / um)
            placed_piers = True
    # Optional sign fascia band (textured PIL shop sign) with projecting box return.
    # Cycle 6: proportion-correct centered sign panel over a clean full-width fascia backing
    # so long shop names never stretch across wide storefronts.
    if sign_key:
        fy0, fy1 = y1 + 0.14, y1 + 0.78
        fh = fy1 - fy0  # 0.64 m
        W_f = (u1 - u0) + 0.08
        # Full-width projecting clean dark-steel fascia backing + trim rails
        quad(u0 - 0.06, u1 + 0.06, fy0, fy1, 0.095, frame_mat)
        quad(u0 - 0.09, u1 + 0.09, fy1, fy1 + 0.055, 0.135, frame_mat)
        quad(u0 - 0.09, u1 + 0.09, fy0 - 0.040, fy0, 0.135, frame_mat)
        # Atlas fascia cells are 384 x 64 px = 6.0:1 aspect -> 3.84 m x 0.64 m physical panel
        target_w = fh * 6.0
        uc_ = 0.5 * (u0 + u1)
        if W_f <= target_w + 0.12:
            sw = max(1.6, W_f - 0.12)
            ua_s, ub_s = uc_ - sw * 0.5, uc_ + sw * 0.5
            quad(ua_s, ub_s, fy0 + 0.015, fy1 - 0.015, 0.112, sign_key, uv=sign_uv)
        else:
            ua_s, ub_s = uc_ - target_w * 0.5, uc_ + target_w * 0.5
            quad(ua_s, ub_s, fy0, fy1, 0.112, sign_key, uv=sign_uv)
            # Flanking subtle recessed accent strips on wide fascia backing
            for (fa, fb) in ((u0 - 0.03, ua_s - 0.08), (ub_s + 0.08, u1 + 0.03)):
                if fb - fa > 0.30:
                    quad(fa, fb, fy0 + 0.20, fy1 - 0.20, 0.100, "plinth_dark_de")
    # Optional sloped fabric awning with deeper projection (1.22 m) & triangular side cheeks.
    # Cycle 4/5: verify projected outer corners stay off GM_ASPHALT (road_hits == 0) and shrink
    # to 0.78 m instead of skipping when a narrow sidewalk leaves < 1.31 m clearance.
    if awning_color is not None:
        aw_mat = awning_color
        aw_d = 1.22
        au0, au1 = u0 + 0.08, u1 - 0.08
        # Check outer overhang clearance against live GM_ASPHALT
        def _awning_clear(d_proj):
            for kk in range(5):
                uu = au0 + (au1 - au0) * kk / 4.0
                qx, _qy, qz = pt(uu, 0.0, 0.09 + d_proj + 0.08)
                if sc.is_asphalt(qx, qz):
                    return False
            return True
        if not _awning_clear(aw_d):
            aw_d = 0.78
        if _awning_clear(aw_d):
            aw_h = 0.42 if aw_d > 1.0 else 0.30
            ay = y1 + (0.22 if sign_key else 0.04)
            p0t = sc.to_local(*pt(au0, ay, 0.09))
            p1t = sc.to_local(*pt(au1, ay, 0.09))
            p2b = sc.to_local(*pt(au1, ay - aw_h, 0.09 + aw_d))
            p3b = sc.to_local(*pt(au0, ay - aw_h, 0.09 + aw_d))
            sc.mesh.add_quad_auto_uv(p0t, p1t, p2b, p3b, aw_mat, uv_scale=0.8, force_up=True)
            # Front valance (0.24 m drop)
            _add_quad_world(sc, [
                pt(au0, ay - aw_h, 0.09 + aw_d),
                pt(au1, ay - aw_h, 0.09 + aw_d),
                pt(au1, ay - aw_h - 0.24, 0.09 + aw_d),
                pt(au0, ay - aw_h - 0.24, 0.09 + aw_d),
            ], aw_mat, uv_scale=0.8)
            # Left/right triangular fabric side cheeks closing the awning volume
            for ue, sgn in ((au0, -1.0), (au1, 1.0)):
                c_top_b = pt(ue, ay, 0.09)
                c_top_f = pt(ue, ay - aw_h, 0.09 + aw_d)
                c_bot_f = pt(ue, ay - aw_h - 0.24, 0.09 + aw_d)
                c_bot_b = pt(ue, ay - aw_h - 0.24, 0.09)
                q = [c_top_b, c_top_f, c_bot_f, c_bot_b] if sgn > 0 else [c_top_f, c_top_b, c_bot_b, c_bot_f]
                _add_quad_world(sc, q, aw_mat, uv_scale=0.8)
    # Cycle 4/5: projecting double-sided hanging corner blade sign on bracket at street level.
    # Check candidate corner positions strictly off GM_ASPHALT (projected overhang clearance) so
    # road_hits stays strictly 0 on narrow sidewalks.
    placed_blade = False
    if blade_key and blade_text:
        by_c = y1 + 0.72
        cand_us = [u0 + 0.26, u1 - 0.26, u0 + 0.52, u1 - 0.52]
        chosen_bu = None
        for bu_c in cand_us:
            if bu_c < u0 + 0.12 or bu_c > u1 - 0.12:
                continue
            ok_b = True
            for u_off in (-0.10, 0.0, 0.10):
                for d_off in (0.14, 0.42, 0.68, 0.96, 1.12):
                    qx, _qy, qz = pt(bu_c + u_off, 0.0, d_off)
                    if sc.is_asphalt(qx, qz):
                        ok_b = False
                        break
                if not ok_b:
                    break
            if ok_b:
                chosen_bu = bu_c
                break
        if chosen_bu is not None:
            placed_blade = True
            bu = chosen_bu
            by_c = y1 + 0.88
            # Cycle 5 lean bracket: single 3D steel arm bar (4 quads) + diagonal tie (skip brace)
            arm_a = pt(bu, by_c + 0.50, 0.02)
            arm_b = pt(bu, by_c + 0.50, 0.94)
            _add_bar_3d(sc, arm_a, arm_b, 0.045, 0.050, "DarkMetalFrameDE")
            arm_c = pt(bu, by_c + 0.08, 0.02)
            arm_d = pt(bu, by_c + 0.50, 0.72)
            _add_bar_3d(sc, arm_c, arm_d, 0.035, 0.040, "DarkMetalFrameDE")
            cc = pt(bu, by_c, 0.64)
            sign_w, sign_h = 0.62, 1.02
            # Two readable textured faces perpendicular to wall (normal = ±wall tangent)
            for sgn in (1.0, -1.0):
                nrm = (ux * sgn, uz * sgn)
                rx, rz = nrm[1], -nrm[0]
                hw_s, hh_s = sign_w * 0.5, sign_h * 0.5
                P = lambda su, sv: (cc[0] + rx * hw_s * su + nrm[0] * 0.038 * sgn,
                                    cc[1] + hh_s * sv,
                                    cc[2] + rz * hw_s * su + nrm[1] * 0.038 * sgn)
                if sgn > 0:
                    pts_q = [P(-1, -1), P(1, -1), P(1, 1), P(-1, 1)]
                else:
                    pts_q = [P(1, -1), P(-1, -1), P(-1, 1), P(1, 1)]
                bu0, bv0, bu1, bv1 = blade_uv if blade_uv else (0.0, 0.0, 1.0, 1.0)
                if sgn > 0:
                    buvs = [(bu0, bv0), (bu1, bv0), (bu1, bv1), (bu0, bv1)]
                else:
                    buvs = [(bu1, bv0), (bu0, bv0), (bu0, bv1), (bu1, bv1)]
                _add_quad_world(sc, pts_q, blade_key, uvs=buvs)
    return {"blade": placed_blade, "piers": placed_piers}


def _add_roof_dormer(sc, bld_h, fr, uc, half_span, idx):
    """Small gabled dormer with glazed front sitting on a pitched roof slope."""
    roof_h = float(bld_h.roof_h)
    eave_y = float(bld_h.eave_y)
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    yaw = math.atan2(uz, ux)
    # inward distance from wall face to dormer center
    in_c = min(1.75, max(0.95, half_span * 0.36))
    wx = p0x + ux * uc - nx * in_c
    wz = p0z + uz * uc - nz * in_c
    # Roof height at dormer center along slope
    t_slope = min(0.9, max(0.15, in_c / max(1.0, half_span)))
    y_roof = eave_y + roof_h * t_slope
    y_c = y_roof + 0.16
    dw, dh, dd = 1.55, 1.22, 1.55
    wall_mat = bld_h.wall_mat if not bld_h.wall_mat.startswith("Contemporary") else "plaster_cream_de"
    _add_box_rot(sc, wx, y_c, wz, dw, dh, dd, yaw, wall_mat)
    # Roof cap over dormer
    _add_box_rot(sc, wx, y_c + dh * 0.5 + 0.09, wz, dw + 0.26, 0.16, dd + 0.30, yaw, bld_h.roof_mat)
    # Front glazed window on outer face (toward street/eave: +normal at inward = in_c - dd/2 - 0.025)
    off_in = in_c - dd * 0.5 - 0.03
    fx = p0x + ux * uc - nx * off_in
    fz = p0z + uz * uc - nz * off_in
    y0g = y_c - 0.42
    y1g = y_c + 0.42
    hw = dw * 0.30
    q = [
        (fx - ux * hw, y0g, fz - uz * hw),
        (fx + ux * hw, y0g, fz + uz * hw),
        (fx + ux * hw, y1g, fz + uz * hw),
        (fx - ux * hw, y1g, fz - uz * hw),
    ]
    # frame border quad (slightly larger, white) + glass
    qf = [
        (fx - ux * (hw + 0.07) + nx * 0.015, y0g - 0.06, fz - uz * (hw + 0.07) + nz * 0.015),
        (fx + ux * (hw + 0.07) + nx * 0.015, y0g - 0.06, fz + uz * (hw + 0.07) + nz * 0.015),
        (fx + ux * (hw + 0.07) + nx * 0.015, y1g + 0.06, fz + uz * (hw + 0.07) + nz * 0.015),
        (fx - ux * (hw + 0.07) + nx * 0.015, y1g + 0.06, fz - uz * (hw + 0.07) + nz * 0.015),
    ]
    _add_quad_world(sc, qf, "WhiteFrameDE", uv_scale=0.5)
    _add_quad_world(sc, q, "THA7WindowAtlasDE", uvs=[(0.05, 0.05), (0.45, 0.05), (0.45, 0.95), (0.05, 0.95)])


def _add_balcony_column(sc, bld_h, fr, uc, floors, floor_h, start_fl=1, max_fl=4, width=2.4, depth=1.15):
    """Projecting concrete slab + metal/glass railing stack on a facade bay column (skipped if over asphalt).
    Cycle 5: lean front-fascia quads (2 quads/floor vs 12) to reclaim E1 geometry budget."""
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    sc = bld_h.scene
    # Check whether balcony footprint outer corners overhang GM_ASPHALT; skip if any hit
    for uu in (uc - width * 0.45, uc + width * 0.45):
        for dd in (depth * 0.55, depth * 1.05):
            px = p0x + ux * uu + nx * dd
            pz = p0z + uz * uu + nz * dd
            if sc.is_asphalt(px, pz):
                return
    ua, ub = uc - width * 0.5, uc + width * 0.5
    for fl in range(start_fl, min(floors, start_fl + max_fl)):
        yb = bld_h.plinth_top_y + fl * floor_h
        _add_spandrel_band(sc, fr, ua, ub, yb - 0.16, yb, depth, "concrete_conc")
        _add_spandrel_band(sc, fr, ua, ub, yb, yb + 0.92, depth - 0.04, "DarkMetalFrameDE")
        _add_spandrel_band(sc, fr, ua, ub, yb + 0.92, yb + 0.99, depth - 0.02, "DarkMetalFrameDE")


def _add_balcony_ribbon(sc, bld_h, fr, floors, floor_h, frac0=0.18, frac1=0.82, depth=1.25):
    """Continuous ribbon balcony across a tower/block facade every upper floor (skipped if over asphalt).
    Cycle 5: lean slab fascia + glass balustrade + handrail quads (3 quads/floor vs 18)."""
    L = fr["L"]
    if L < 8.0:
        return
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    sc = bld_h.scene
    # Check outer edge overhang clearance from asphalt
    for k in range(5):
        uu = L * (frac0 + (frac1 - frac0) * k / 4.0)
        if sc.is_asphalt(p0x + ux * uu + nx * (depth * 1.05), p0z + uz * uu + nz * (depth * 1.05)):
            return
    ua, ub = L * frac0, L * frac1
    for fl in range(1, min(floors, 8)):
        yb = bld_h.plinth_top_y + fl * floor_h
        _add_spandrel_band(sc, fr, ua, ub, yb - 0.17, yb, depth, "concrete_conc")
        _add_spandrel_band(sc, fr, ua, ub, yb, yb + 0.93, depth - 0.05, "GlassCurtainDE")
        _add_spandrel_band(sc, fr, ua, ub, yb + 0.93, yb + 1.00, depth - 0.02, "DarkMetalFrameDE")


# ---------------------------------------------------------------------------
# Building builder
# ---------------------------------------------------------------------------
HERO_STREET_NAMES = {
    "Platz der Deutschen Einheit", "Leipziger Straße", "Kleiststraße",
    "Schwanenweg", "Kaufunger Straße", "Dresdener Straße",
    "Jahnstraße", "Arndtstraße", "Blücherstraße", "Maulbeerplantage",
    "Körnerstraße", "Yorckstraße",
}
_HERO_SEGS = None


def _hero_segments():
    global _HERO_SEGS
    if _HERO_SEGS is None:
        _HERO_SEGS = []
        try:
            osm = json.load(open(os.path.join(SDIR, "refs", "osm_ground_truth.json"), "r", encoding="utf-8"))
            for s in osm.get("streets", []):
                if s.get("name") in HERO_STREET_NAMES and s.get("geometry_world"):
                    pts = [(float(p[0]), float(p[1])) for p in s["geometry_world"]]
                    for i in range(len(pts) - 1):
                        if math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]) > 0.5:
                            _HERO_SEGS.append((pts[i], pts[i + 1]))
        except Exception:
            _HERO_SEGS = []
    return _HERO_SEGS


def _dist_to_hero_street(px, pz):
    segs = _hero_segments()
    if not segs:
        return 999.0
    best = 999.0
    for a, b in segs:
        ax, az = a
        bx, bz = b
        dx, dz = bx - ax, bz - az
        l2 = dx * dx + dz * dz
        t = 0.0 if l2 < 1e-9 else max(0.0, min(1.0, ((px - ax) * dx + (pz - az) * dz) / l2))
        d = math.hypot(px - (ax + dx * t), pz - (az + dz * t))
        if d < best:
            best = d
            if best < 2.0:
                break
    return best


# ---------------------------------------------------------------------------
# Cycle 8: street-camera visibility scoring for camera-facing arched entrance bays
# (sv_commons_02..09 eye-level camera poses, exact narrow-FOV projection)
# ---------------------------------------------------------------------------
_ARCH_CAMS = (
    ("c04", 7689.61, -6540.23, 224.87, 55.0, 139.34, 1.00),
    ("c06", 7689.18, -6552.13, 222.45, 55.0, 139.12, 1.00),
    ("c02", 7672.71, -6544.56, 220.33, 55.0, 139.21, 0.92),
    ("c03", 7717.79, -6497.50, 239.84, 55.0, 139.17, 0.90),
    ("c07", 7745.54, -6505.92, 241.56, 55.0, 139.35, 0.86),
    ("c09", 7746.17, -6505.04, 241.83, 55.0, 139.35, 0.82),
)


def _arch_cam_score(fr, y_mid, fracs):
    """Return (best_visibility_score, best_uc_fraction) for an arched entrance bay
    placed along facade `fr`. Rewards faces that are large on screen in front of an
    eye-level street camera (sv_commons_04/05/06 Leipziger/Kleiststrasse quarter)."""
    L = float(fr["L"])
    p0x, p0z = fr["p0"]
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    best = (0.0, fracs[0])
    for _cn, cx, cz, hd, fov, cy_cam, wt in _ARCH_CAMS:
        h = math.radians(hd)
        fx, fz = math.sin(h), -math.cos(h)
        rx, rz = math.cos(h), math.sin(h)
        thf = math.tan(math.radians(fov * 0.5)) * 1.6
        thv = math.tan(math.radians(fov * 0.5))
        for frac in fracs:
            uc = L * frac
            mx = p0x + ux * uc
            mz = p0z + uz * uc
            vx, vz = cx - mx, cz - mz
            dl = math.hypot(vx, vz) or 1.0
            if dl > 175.0 or dl < 6.0:
                continue
            nd = (nx * vx + nz * vz) / dl
            if nd < 0.28:
                continue
            dx, dz = mx - cx, mz - cz
            f = dx * fx + dz * fz
            r = dx * rx + dz * rz
            if f <= 3.0:
                continue
            ndc_x = (r / f) / thf
            ndc_y = ((y_mid - cy_cam) / f) / thv
            if abs(ndc_x) > 1.12 or ndc_y < -0.75 or ndc_y > 1.0:
                continue
            # projected screen width of the facade (pixels at 1280 px wide)
            def _px(uu):
                qx = p0x + ux * uu
                qz = p0z + uz * uu
                ddx, ddz = qx - cx, qz - cz
                ff = ddx * fx + ddz * fz
                rr = ddx * rx + ddz * rz
                return ff, (rr / max(0.5, ff)) / thf
            fA, xA = _px(0.0)
            fB, xB = _px(L)
            if fA <= 0.5 or fB <= 0.5:
                continue
            wpx = abs(xB - xA) * 0.5 * 1280.0
            if wpx < 14.0:
                continue
            center_bonus = 1.0 - 0.55 * min(1.0, abs(ndc_x) / 1.12)
            near_bonus = 1.0 + 0.85 * max(0.0, 1.0 - dl / 160.0)
            sc = wt * center_bonus * near_bonus * min(1.0, wpx / 95.0) * (nd ** 2)
            if sc > best[0]:
                best = (sc, frac)
    return best


def _build_fast_building(sc, bld, bounds, idx, district, block_id, sign_cache):
    poly = bld.get("polygon_world") or []
    fps = _safe_footprints(sc, poly, bounds, min_area=1.0, pad=0.25,
                           max_pts=14 if district == "e3" else 8)
    if not fps:
        return None
    last_bh = None
    for w_i, fp in enumerate(fps[:2]):
        idx_w = idx * 2 + w_i
        last_bh = _build_one_wing(sc, bld, fp, idx_w, district, block_id, sign_cache)
    return last_bh


def _build_one_wing(sc, bld, fp, idx, district, block_id, sign_cache):
    n_edges = len(fp)
    cx, cz = _poly_centroid(fp)
    h_total = max(3.2, float(bld.get("height_m") or 10.0))
    area = abs(_poly_area(fp))
    btype = (bld.get("building_type") or "").lower()
    shop_name = (bld.get("shop_name") or "").strip()
    rshape = (bld.get("roof_shape") or "").lower()

    wall_mat, roof, roof_mat = _pick_style(bld, idx, district)
    if area < 4.5:
        roof, roof_mat = "flat", "concrete_conc"
    elif n_edges != 4 and roof != "flat":
        roof, roof_mat = "flat", "roof_slate_de"

    if roof == "flat":
        roof_add = 0.45
        floor_h = 3.15 if h_total > 14.0 else 2.95
        floors = max(1, min(11, int(round((h_total - 0.65 - roof_add) / floor_h))))
        floor_h = max(2.65, (h_total - 0.65 - roof_add) / floors)
    else:
        roof_add = min(2.8, max(1.4, min(15.0, area / max(1.0, n_edges * 4.0)) * 0.26))
        floor_h = 2.95 if h_total > 8.0 else 2.80
        floors = max(1, min(6, int(round((h_total - 0.65 - roof_add) / floor_h))))
        floor_h = max(2.55, (h_total - 0.65 - roof_add) / floors)

    bld_h = sc.add_building(
        footprint_xz=fp,
        floors=floors,
        floor_h=round(floor_h, 3),
        roof=roof,
        roof_mat=roof_mat,
        wall_mat=wall_mat,
        plinth_h=0.65,
        mask=False,
        collider=True,
        name=f"{block_id}_{idx:03d}",
    )

    edge_lens = [(i, bld_h.faces[str(i)]["L"]) for i in range(n_edges)]
    edge_lens.sort(key=lambda t: -t[1])
    main_edge = edge_lens[0][0]
    second_edge = edge_lens[1][0] if len(edge_lens) > 1 else main_edge

    is_contemp_tower = (district == "e1" and h_total >= 16.0 and area >= 240.0) or (district == "e2" and h_total >= 16.0)
    is_hall = (district == "e3" and area >= 500.0)
    is_prominent = district in ("e1", "e2", "w2", "w3") or bool(shop_name)

    # ---- Cycle 5 shared per-block signage atlas (one JPEG: blade cells + fascia strips) ----
    atlas_key, atlas_lay = _ensure_sign_atlas(sc, district)

    # ---- Ground-floor shopfront / commercial glazing ----
    has_shop = False
    fr_main = bld_h.faces[str(main_edge)]
    L_main = fr_main["L"]
    # Hero street-facing facade selection for 18 cm deep 3D masonry reveals
    hero_edge = None
    hero_edge2 = None
    if district != "e3" and area >= 30.0 and h_total >= 5.5 and floors >= 1:
        best_d = 13.0
        for ei_h in range(n_edges):
            fr_h = bld_h.faces[str(ei_h)]
            if fr_h["L"] < 6.0:
                continue
            mid_x = fr_h["p0"][0] + fr_h["ux"] * fr_h["L"] * 0.5
            mid_z = fr_h["p0"][1] + fr_h["uz"] * fr_h["L"] * 0.5
            dd = _dist_to_hero_street(mid_x, mid_z)
            if dd < best_d:
                best_d = dd
                hero_edge = ei_h
        # Cycle 7: secondary street-facing corner face (distinct from hero_edge)
        if hero_edge is not None and n_edges >= 4 and idx % 3 == 0:
            best_d2 = 8.5
            for ei_h in range(n_edges):
                if ei_h == hero_edge:
                    continue
                fr_h = bld_h.faces[str(ei_h)]
                if fr_h["L"] < 5.0:
                    continue
                mid_x = fr_h["p0"][0] + fr_h["ux"] * fr_h["L"] * 0.5
                mid_z = fr_h["p0"][1] + fr_h["uz"] * fr_h["L"] * 0.5
                dd = _dist_to_hero_street(mid_x, mid_z)
                if dd < best_d2:
                    best_d2 = dd
                    hero_edge2 = ei_h
    if hero_edge is not None:
        hero_edge = int(hero_edge)
    if hero_edge2 is not None:
        hero_edge2 = int(hero_edge2)

    # Cycle 7/8: arched sandstone/composite ground-floor entrance bay on non-commercial /
    # residential & mixed-use historic fronts. Cycle 8 selects the facade that is most
    # prominently visible in the street-level sv_commons_02..09 cameras (and keeps the
    # second-edge fallback for blocks outside those cones).
    # Cycle 7/8/9: arched sandstone/composite ground-floor entrance bays on non-commercial /
    # residential & mixed-use historic fronts. Automatic selection picks the facade most
    # prominently visible in street-level sv_commons_02..09 cones; Cycle 9 adds a curated
    # table of mid-distance Leipziger Str. / Kleiststrasse c05/c06 frontages with bolder
    # sandstone surrounds (including single-storey flat-roof parcels like the grandstand block).
    arch_bays = []  # list of (edge_idx, uc, width, height, band_w)
    bx_c9 = round(float(bld.get("cx") or 0.0), 1)
    bz_c9 = round(float(bld.get("cz") or 0.0), 1)
    bkey_c9 = (bx_c9, bz_c9)
    _FORCED_ARCH_BAYS = {
        (7454.6, -6483.0): [((7458.5, -6484.1), 0.25, 2.20, 3.05, 0.24),
                            ((7458.5, -6484.1), 0.73, 2.20, 3.05, 0.24)],
        (7484.9, -6522.3): [((7488.4, -6524.6), 0.55, 1.75, 2.75, 0.20)],
        (7398.0, -6466.3): [((7402.6, -6469.2), 0.50, 1.95, 2.85, 0.21)],
        (7433.0, -6390.6): [((7444.5, -6403.0), 0.32, 2.30, 3.05, 0.25),
                            ((7444.5, -6403.0), 0.68, 2.30, 3.05, 0.25)],
        (7548.1, -6525.1): [((7556.5, -6525.5), 0.50, 2.10, 2.95, 0.23)],
    }
    if bkey_c9 in _FORCED_ARCH_BAYS and not is_contemp_tower and not is_hall and district != "e3":
        for (tmx, tmz), fr_uc, fw, fh, fbw in _FORCED_ARCH_BAYS[bkey_c9]:
            best_e = None
            best_d = 6.0
            for ei_f in range(n_edges):
                fr_f = bld_h.faces[str(ei_f)]
                if fr_f["L"] < 6.0:
                    continue
                mx_f = fr_f["p0"][0] + fr_f["ux"] * fr_f["L"] * 0.5
                mz_f = fr_f["p0"][1] + fr_f["uz"] * fr_f["L"] * 0.5
                dd_f = math.hypot(mx_f - tmx, mz_f - tmz)
                if dd_f < best_d:
                    best_d = dd_f
                    best_e = int(ei_f)
            if best_e is not None:
                fr_f = bld_h.faces[str(best_e)]
                a_uc = fr_f["L"] * fr_uc
                # verify asphalt-free in front of the portal (width + reveal)
                ok_a = True
                for du_ in (-fw * 0.5 - fbw, 0.0, fw * 0.5 + fbw):
                    for dd_ in (0.30, 0.48, 0.70):
                        qx_ = fr_f["p0"][0] + fr_f["ux"] * (a_uc + du_) + fr_f["nx"] * dd_
                        qz_ = fr_f["p0"][1] + fr_f["uz"] * (a_uc + du_) + fr_f["nz"] * dd_
                        if sc.is_asphalt(qx_, qz_):
                            ok_a = False
                            break
                    if not ok_a:
                        break
                if ok_a:
                    arch_bays.append((best_e, a_uc, fw, fh, fbw))
    if (not arch_bays and not is_contemp_tower and not is_hall and district != "e3" and floors >= 2
            and area >= 42.0 and L_main >= 6.5 and (idx % 3 == 0 or idx % 10 == 0)):
        arch_fracs = (0.38, 0.64, 0.30, 0.72)
        best_score = 0.0
        y_mid_a = 0.5 * (float(bld_h.plinth_top_y) + float(bld_h.eave_y))
        for ei_a in range(n_edges):
            fr_a = bld_h.faces[str(ei_a)]
            La = fr_a["L"]
            if La < 6.2 or (ei_a == main_edge and has_shop):
                continue
            sc_a, frac_best = _arch_cam_score(fr_a, y_mid_a, arch_fracs)
            if sc_a <= 0.0:
                continue
            a_uc = La * frac_best
            ax_ = fr_a["p0"][0] + fr_a["ux"] * a_uc + fr_a["nx"] * 0.30
            az_ = fr_a["p0"][1] + fr_a["uz"] * a_uc + fr_a["nz"] * 0.30
            ax2_ = fr_a["p0"][0] + fr_a["ux"] * a_uc + fr_a["nx"] * 0.46
            az2_ = fr_a["p0"][1] + fr_a["uz"] * a_uc + fr_a["nz"] * 0.46
            if sc.is_asphalt(ax_, az_) or sc.is_asphalt(ax2_, az2_):
                continue
            if ei_a == second_edge:
                sc_a *= 1.12
            if sc_a > best_score:
                best_score = sc_a
                arch_bays = [(int(ei_a), a_uc, 1.56, 2.58, 0.17)]
        if not arch_bays:
            # Fallback: second-longest face (legacy Cycle 7 behaviour, visible in diag_corridor_02)
            cand_e = second_edge
            cand_fr = bld_h.faces[str(cand_e)]
            cand_L = cand_fr["L"]
            if cand_e != main_edge and cand_L >= 6.2:
                frac_a = (0.34, 0.66, 0.46)[(idx // 2) % 3]
                a_uc = cand_L * frac_a
                ax_, _, az_ = (cand_fr["p0"][0] + cand_fr["ux"] * a_uc + cand_fr["nx"] * 0.30,
                               0.0,
                               cand_fr["p0"][1] + cand_fr["uz"] * a_uc + cand_fr["nz"] * 0.30)
                if not sc.is_asphalt(ax_, az_):
                    arch_bays = [(int(cand_e), a_uc, 1.56, 2.58, 0.17)]
    arch_face_edge = arch_bays[0][0] if arch_bays else None
    arch_uc = arch_bays[0][1] if arch_bays else 0.0

    if shop_name and floors >= 2 and L_main >= 6.5:
        try:
            skey = atlas_key
            sign_uv = _fascia_uv(atlas_lay, shop_name)
            aw_mat = ("RedSteelDE" if idx % 3 == 0 else ("AwningGreenDE" if idx % 3 == 1 else "AwningBlueDE"))
            # Cycle 5: named corner shops get projecting double-sided hanging blade sign on shared atlas
            bkey, btxt = None, None
            if L_main >= 7.5:
                btxt = _blade_label(shop_name)
                bkey = atlas_key
            res_sh = _emit_shopfront_band(sc, fr_main, bld_h.plinth_top_y, min(3.25, floor_h * 1.02),
                                          sign_key=skey, awning_color=aw_mat, margin=0.065,
                                          blade_key=bkey, blade_text=btxt, sign_uv=sign_uv,
                                          blade_uv=_blade_uv(atlas_lay, btxt, shop_name) if bkey else None,
                                          hero_reveal=(hero_edge == main_edge), wall_mat=wall_mat)
            has_shop = True
        except Exception as exc:
            print(f"[KS-045][warn] shop {shop_name}: {exc}", flush=True)
            has_shop = False
    elif (not is_contemp_tower and floors >= 2 and L_main >= 10.5
          and district in ("w1", "w2", "w3", "e1", "e2")):
        # Cycle 5: denser commercial shopfronts w/ shared signage atlas; 60%+ fronts get blade signs
        want_shop = (idx % 2 == 0) or (district in ("w2", "e2") and idx % 3 == 0)
        if want_shop:
            try:
                names = GENERIC_SHOP_NAMES.get(district, GENERIC_SHOP_NAMES["w2"])
                gname = names[(idx // 2 + idx) % len(names)]
                skey = atlas_key
                sign_uv = _fascia_uv(atlas_lay, gname)
                aw_mat = ("AwningGreenDE" if idx % 4 == 0 else
                          ("AwningBlueDE" if idx % 4 == 2 else ("RedSteelDE" if idx % 4 == 1 else None)))
                # Cycle 5: every eligible commercial front gets a projecting double-sided hanging blade sign
                bkey = atlas_key
                res_sh = _emit_shopfront_band(sc, fr_main, bld_h.plinth_top_y, min(3.05, floor_h * 0.98),
                                              sign_key=skey, awning_color=aw_mat, margin=0.08,
                                              blade_key=bkey, blade_text=gname, sign_uv=sign_uv,
                                              blade_uv=_blade_uv(atlas_lay, gname, gname),
                                              hero_reveal=(hero_edge == main_edge), wall_mat=wall_mat)
                has_shop = True
            except Exception as exc:
                print(f"[KS-045][warn] shop gen {district}: {exc}", flush=True)
                has_shop = False
    elif (not is_contemp_tower and not is_hall and floors >= 2 and L_main >= 11.5
          and district == "e3" and area >= 150.0 and idx % 2 == 0):
        # Cycle 6: medium E3 commercial/warehouse blocks get shared-atlas shopfront + signage
        try:
            names = GENERIC_SHOP_NAMES.get("e3", ["Messe Kassel"])
            gname = names[idx % len(names)]
            sign_uv = _fascia_uv(atlas_lay, gname)
            aw_mat = "AwningBlueDE" if idx % 4 == 0 else None
            res_sh = _emit_shopfront_band(sc, fr_main, bld_h.plinth_top_y, min(3.15, floor_h * 0.98),
                                          sign_key=atlas_key, awning_color=aw_mat, margin=0.08,
                                          blade_key=atlas_key, blade_text=gname, sign_uv=sign_uv,
                                          blade_uv=_blade_uv(atlas_lay, gname, gname),
                                          hero_reveal=False, wall_mat=wall_mat)
            has_shop = True
        except Exception as exc:
            print(f"[KS-045][warn] shop gen e3: {exc}", flush=True)
            has_shop = False

    # ---- 3D framed windows on ALL facades (rich 4-6 bay rhythm, Cycle 3 frame palette) ----
    # Cycle 8/9: large Messeplatz-facing E3 halls that receive continuous street-visible
    # ribbon/ground-storefront glazing skip their overlapping standard windows on those rows.
    hall_ribbon_skip = {}
    hall_boost_store_sec = False
    if is_hall and roof == "flat" and area >= 380.0 and n_edges >= 4:
        Ls_c = bld_h.faces[str(second_edge)]["L"]
        if Ls_c >= 8.5:
            out_fl = []
            for fl_c in range(1, min(floors, 5)):
                yg0_c = bld_h.plinth_top_y + fl_c * floor_h + 0.46
                if yg0_c + 1.24 + 0.36 <= bld_h.eave_y:
                    out_fl.append(fl_c)
            if L_main >= 20.0 and out_fl:
                sk_m = set(out_fl[-2:])
                if area >= 900.0 and Ls_c >= 14.0:
                    sk_m.add(0)
                hall_ribbon_skip[main_edge] = sk_m
            if out_fl:
                sk_s = set(out_fl[-1:] if area < 900.0 else out_fl[-2:])
                if area >= 900.0 and Ls_c >= 14.0:
                    sk_s.add(0)
                    hall_boost_store_sec = True
                hall_ribbon_skip[second_edge] = sk_s
    if is_contemp_tower:
        frame_mat = MODERN_FRAME_PALETTE[idx % len(MODERN_FRAME_PALETTE)]
    elif is_hall:
        frame_mat = HALL_FRAME_PALETTE[idx % len(HALL_FRAME_PALETTE)]
    else:
        bh = int(hashlib.md5(f"{block_id}|{idx}|{bld.get('cx')}|{bld.get('cz')}".encode()).hexdigest()[:8], 16)
        frame_mat = HIST_FRAME_PALETTE[bh % len(HIST_FRAME_PALETTE)]
        if district in ("e1", "e2") and h_total >= 12.0:
            frame_mat = ("FrameAnthraciteDE", "FrameBronzeDE", "AnodizedAluDE", "FrameSandDE")[bh % 4]
    for ei in range(n_edges):
        fr = bld_h.faces[str(ei)]
        L = fr["L"]
        if L < 3.2:
            continue
        is_main = (ei == main_edge)
        is_second = (ei == second_edge)
        u_off = 0.65 if L < 8.0 else 0.85
        usable = max(0.8, L - 2.0 * u_off)
        if is_hall:
            bay_w = 14.0 if is_main else 17.0
            max_bays = 3 if is_main else 2
        elif is_contemp_tower:
            bay_w = 5.0 if is_main else 6.2
            max_bays = 4 if is_main else 3
        elif district == "e3":
            bay_w = 6.2 if is_main else 7.2
            max_bays = 3 if (is_main and area >= 240.0) else 2
        elif district in ("w2",):
            bay_w = 5.8 if is_main else (6.8 if is_second else 8.6)
            max_bays = (4 if area >= 320.0 else 3) if is_main else (3 if (is_second and area >= 260.0) else 2)
        elif district in ("e1", "e2", "w3"):
            bay_w = 4.8 if is_main else (5.4 if is_second else 6.4)
            max_bays = (4 if area >= 160.0 else 3) if is_main else ((3 if area >= 160.0 else 2) if is_second else 2)
        else:
            bay_w = 5.2 if is_main else (5.8 if is_second else 6.8)
            max_bays = (4 if area >= 190.0 else 3) if is_main else (3 if is_second else 2)
        nb = max(1, min(max_bays, int(round(usable / bay_w))))
        if is_main and nb < 3 and usable >= 8.0:
            nb = 3
        start_fl = 1 if (has_shop and is_main) else 0
        if floors <= start_fl:
            continue
        if is_contemp_tower:
            ww = min(2.25 if is_main else 1.95, (usable / max(1, nb)) * 0.68)
            wh = min(1.72, floor_h - 0.90)
        elif is_hall:
            ww = min(2.60, (usable / max(1, nb)) * 0.62)
            wh = min(1.62, floor_h - 0.95)
        else:
            ww = min(1.48 if is_main else 1.32, (usable / max(1, nb)) * 0.58)
            wh = min(1.46 if is_main else 1.34, floor_h - 0.96)
        if wh < 0.62:
            continue
        if is_contemp_tower:
            # Modern riverside towers: horizontal ribbon glazing on main & long side faces, framed simple on narrow ends
            wstyle = "ribbon" if (is_main or L >= 18.0) else "simple"
        elif is_hall:
            wstyle = "ribbon" if is_main else "simple"
        elif district == "e3":
            # Cycle 8: lean 6-tri framed windows on E3 non-main faces to reclaim ~90 KB headroom
            wstyle = "casement" if is_main else "basic"
        else:
            if is_main:
                wstyle = "raffstore" if (idx % 9 == 0 and area >= 110) else "casement"
            elif district == "w2" and not is_second:
                # Cycle 9 W2 trim: far 3rd/4th faces (>16 m off hero corridor) use lean 6-tri
                # framed windows (glass + projecting sill + head), saving ~50 KB headroom.
                mid_x_w2 = fr["p0"][0] + fr["ux"] * L * 0.5
                mid_z_w2 = fr["p0"][1] + fr["uz"] * L * 0.5
                wstyle = "basic" if _dist_to_hero_street(mid_x_w2, mid_z_w2) > 16.0 else "simple"
            else:
                # Cycle 4: all secondary/rear windows now get crisp framed windows (zero lean windows)
                wstyle = "simple"
        # Cycle 5: true 18 cm deep 3D masonry reveal windows on hero street-facing
        # ground & second-floor bays (floors 0-1) along the main corridor network
        is_hero_face = (hero_edge is not None and ei == hero_edge)
        is_hero_face2 = (hero_edge2 is not None and ei == hero_edge2)
        # Cycle 4/5 stable per-building variant seed for deterministic blind/glow variety
        v_seed = int(hashlib.md5(f"ks045v5|{block_id}|{idx}|{ei}".encode()).hexdigest()[:8], 16)
        # If shopfront occupies ground floor on main face, keep upper floors full grid
        skip_fls = hall_ribbon_skip.get(ei)
        for fl in range(start_fl, floors):
            if skip_fls and fl in skip_fls:
                continue
            fl_y0 = bld_h.plinth_top_y + fl * floor_h
            wy0 = fl_y0 + 0.78
            if wy0 + wh > bld_h.eave_y - 0.16:
                wy0 = max(fl_y0 + 0.26, bld_h.eave_y - 0.16 - wh)
            if wy0 < bld_h.plinth_top_y - 0.05:
                continue
            use_reveal = 0.0
            if is_hero_face and (not is_contemp_tower) and (not is_hall) and ww <= 1.60:
                # Cycle 6: extend 18 cm deep masonry reveals to ALL upper floors (fl >= 2)
                # on hero street facades (+ hero shopfronts on fl 0-1)
                if fl == 0 and has_shop:
                    use_reveal = 0.0
                else:
                    use_reveal = 0.18
            elif (is_hero_face2 and fl >= 1 and (not is_contemp_tower) and (not is_hall)
                  and ww <= 1.60):
                # Cycle 7: 16 cm deep masonry reveals on secondary street faces of corner blocks
                use_reveal = 0.16
            elif district == "e3" and ei == main_edge and area >= 450.0 and ww <= 2.70:
                # Cycle 6: major E3 commercial halls & warehouses get crisp 16 cm masonry reveals
                use_reveal = 0.16
            for b in range(nb):
                uc = u_off + usable * (b + 0.5) / nb
                if fl == 0 and arch_bays and any(
                        ei == ab_ei and abs(uc - ab_uc) < (ab_w * 0.5 + ab_bw + 0.16)
                        for ab_ei, ab_uc, ab_w, _ab_h, ab_bw in arch_bays):
                    continue
                variant = (v_seed + fl * 7 + b * 3 + ei) % 17
                _emit_window(sc, fr, uc, wy0, ww, wh, frame_mat, style=wstyle, variant=variant,
                             reveal=use_reveal, wall_mat=wall_mat,
                             reveal_bottom=(fl <= 1 or district == "e3"))

    # ---- Cycle 7/9: arched sandstone ground-floor entrance bays ----
    for ab_ei, ab_uc, ab_w, ab_h, ab_bw in arch_bays:
        try:
            _add_arched_bay(sc, bld_h.faces[str(ab_ei)], ab_uc,
                            bld_h.plinth_top_y - 0.02, width=ab_w, height=ab_h,
                            reveal=0.16, frame_mat="DarkMetalFrameDE", wall_mat=wall_mat,
                            door=True, bw=ab_bw)
        except Exception as exc:
            print(f"[KS-045][warn] arch bay: {exc}", flush=True)

    # ---- Lean entry portal with canopy on non-shop buildings ----
    if ((not has_shop) and floors >= 2 and edge_lens[1][1] >= 6.5 and idx % 3 == 0
            and arch_face_edge != second_edge):
        try:
            fr2 = bld_h.faces[str(second_edge)]
            _emit_door(sc, fr2, fr2["L"] * 0.5, floor_h, frame_mat="DarkMetalFrameDE")
        except Exception:
            pass

    # ---- Ribbon balconies & Cycle 3 anodized curtain-wall fins on riverside towers ----
    if is_contemp_tower and floors >= 3:
        try:
            # River-facing second edge gets full ribbon balcony stack
            _add_balcony_ribbon(sc, bld_h, bld_h.faces[str(second_edge)], floors, floor_h, 0.16, 0.84, 1.22)
            # Main face gets partial balconies on alternating bays
            fm = bld_h.faces[str(main_edge)]
            if fm["L"] >= 12.0:
                _add_balcony_column(sc, bld_h, fm, fm["L"] * 0.30, floors, floor_h, 1, 5, width=3.4, depth=1.15)
                _add_balcony_column(sc, bld_h, fm, fm["L"] * 0.70, floors, floor_h, 1, 5, width=3.4, depth=1.15)
        except Exception:
            pass
        # Anodized aluminium vertical mullion fins + corner mullion piers + horizontal spandrel
        # bands + rooftop glass terrace balustrade on all tall riverside towers (Cycle 4).
        try:
            fin_mat = "AnodizedAluDE"
            y_start = bld_h.plinth_top_y + floor_h * 0.88
            y_stop = bld_h.eave_y - 0.10
            for ei in range(n_edges):
                fr_f = bld_h.faces[str(ei)]
                Lf = fr_f["L"]
                if Lf < 6.0 or y_stop - y_start < 2.0:
                    continue
                # Cycle 5: wider 3.15 m fin module (trimmed E1 budget) — 0.11 m anodized fins
                n_fins = max(3, int(round(Lf / 3.15)))
                for k in range(n_fins + 1):
                    uf = 0.42 + (Lf - 0.84) * k / n_fins
                    if k == 0 or k == n_fins:
                        continue  # corner mullion piers cover the ends
                    _add_facade_fin(sc, fr_f, uf, y_start, y_stop, 0.015, 0.21, 0.11, fin_mat)
                # Bold architectural corner mullion piers at both ends of every facade
                _add_facade_fin(sc, fr_f, 0.24, bld_h.plinth_top_y + 0.4, y_stop + 0.22, 0.01, 0.24, 0.34, fin_mat)
                _add_facade_fin(sc, fr_f, Lf - 0.24, bld_h.plinth_top_y + 0.4, y_stop + 0.22, 0.01, 0.24, 0.34, fin_mat)
                # Horizontal spandrel band at each floor line (2 tris per floor per facade)
                for fl in range(1, min(floors, 9)):
                    ys = bld_h.plinth_top_y + fl * floor_h - 0.16
                    if ys < y_start - 0.05 or ys > y_stop - 0.05:
                        continue
                    _add_spandrel_band(sc, fr_f, 0.22, Lf - 0.22, ys, ys + 0.24, 0.04, fin_mat)
            # Rooftop terrace glass balustrade around tower roof perimeter (inset glass + top rail + slim posts)
            roof_y = bld_h.eave_y + 0.42
            rail_h = 0.92
            for ei in range(n_edges):
                fr_r = bld_h.faces[str(ei)]
                Lr = fr_r["L"]
                if Lr < 5.0:
                    continue
                ux_, uz_, nx_, nz_ = fr_r["ux"], fr_r["uz"], fr_r["nx"], fr_r["nz"]
                p0x, p0z = fr_r["p0"]
                inset = 0.50
                r0x = p0x - nx_ * inset + ux_ * 0.18
                r0z = p0z - nz_ * inset + uz_ * 0.18
                r1x = p0x - nx_ * inset + ux_ * (Lr - 0.18)
                r1z = p0z - nz_ * inset + uz_ * (Lr - 0.18)
                # Glass balustrade panel (single quad)
                _add_quad_world(sc, [
                    (r0x, roof_y + 0.12, r0z),
                    (r1x, roof_y + 0.12, r1z),
                    (r1x, roof_y + rail_h, r1z),
                    (r0x, roof_y + rail_h, r0z),
                ], "GlassCurtainDE", uv_scale=0.5)
                # Slim top rail band (1 quad) + posts every 4.8 m (4-quad fins, zero full boxes)
                _add_spandrel_band(sc, fr_r, 0.16, Lr - 0.16, roof_y + rail_h, roof_y + rail_h + 0.06,
                                   -inset + 0.015, "GantrySteelLightDE")
                n_posts = max(2, int(round(Lr / 6.8)))
                for pk in range(n_posts + 1):
                    upost = 0.18 + (Lr - 0.36) * pk / float(n_posts)
                    # Single outward-facing quad post (2 tris vs 8-tri fin) to keep E1 under 2.10 MiB
                    _add_spandrel_band(sc, fr_r, upost - 0.045, upost + 0.045, roof_y + 0.10, roof_y + rail_h,
                                       -inset + 0.04, "GantrySteelLightDE")
        except Exception:
            pass
    elif (not is_contemp_tower and not is_hall and floors >= 3 and district in ("w1", "w2", "w3", "e1", "e2")
          and idx % 2 == 0 and area >= 70.0):
        try:
            fr_b = bld_h.faces[str(second_edge)]
            if fr_b["L"] >= 7.0:
                uc_b = fr_b["L"] * (0.50 if idx % 4 == 0 else 0.35)
                _add_balcony_column(sc, bld_h, fr_b, uc_b, floors, floor_h, 1, 3, width=2.5, depth=1.12)
        except Exception:
            pass

    # ---- Roof dormers, chimneys, HVAC & solar ----
    if is_hall:
        try:
            fr_sec = bld_h.faces[str(second_edge)]
            # Cycle 8: pick the extra long facade most visible from the Messeplatz / diag_corridor_01
            # camera (7745.13, -6227.49, heading 345.75 deg) for street-level ribbon glazing.
            fr_cam = None
            if area >= 600.0:
                _dcx, _dcz, _dhd = 7745.13, -6227.49, math.radians(345.75)
                _dfx, _dfz = math.sin(_dhd), -math.cos(_dhd)
                _best_c = 0.0
                for ei_c in range(n_edges):
                    if ei_c in (main_edge, second_edge):
                        continue
                    fr_c = bld_h.faces[str(ei_c)]
                    if fr_c["L"] < 10.0:
                        continue
                    mx_c = fr_c["p0"][0] + fr_c["ux"] * fr_c["L"] * 0.5
                    mz_c = fr_c["p0"][1] + fr_c["uz"] * fr_c["L"] * 0.5
                    vx_c, vz_c = _dcx - mx_c, _dcz - mz_c
                    dl_c = math.hypot(vx_c, vz_c) or 1.0
                    nd_c = (fr_c["nx"] * vx_c + fr_c["nz"] * vz_c) / dl_c
                    ff_c = (mx_c - _dcx) * _dfx + (mz_c - _dcz) * _dfz
                    if nd_c > 0.35 and ff_c > 15.0 and dl_c < 280.0:
                        sc_c = nd_c * float(fr_c["L"]) / max(20.0, dl_c)
                        if sc_c > _best_c:
                            _best_c = sc_c
                            fr_cam = fr_c
            _add_e3_hall_details(sc, bld_h, fr_main, fr_sec, fp, cx, cz, idx, area, floor_h,
                                 roof, wall_mat, frame_mat, atlas_key, atlas_lay,
                                 ribbon_extra=fr_cam)
        except Exception as exc:
            print(f"[KS-045][warn] e3 hall detail: {exc}", flush=True)
    if roof == "flat" and area >= 95.0 and idx % 2 == 0:
        try:
            w_b = min(3.2, max(1.5, area * 0.045))
            h_b = 1.15 if is_hall else 0.85
            rt = bld_h.eave_y + 0.50
            _add_world_box(sc, cx - w_b * 0.5, rt, cz - w_b * 0.4,
                           cx + w_b * 0.5, rt + h_b, cz + w_b * 0.4, "plaster_grey_de")
            if district == "e3" and area >= 800.0:
                _add_world_box(sc, cx - w_b * 1.5, rt + 0.06, cz + 1.2,
                               cx + w_b * 1.5, rt + 0.22, cz + 4.4, "SolarPanelDE")
            elif is_contemp_tower:
                _add_world_box(sc, cx - 1.4, rt, cz - 0.9,
                               cx + 1.4, rt + 1.15, cz + 0.9, "ContemporaryCreamDE")
        except Exception:
            pass
    elif roof in ("gable", "hip") and floors >= 2:
        # Cycle 6: zinc eave gutters + vertical corner rainwater downspouts on gabled/hip Altbau blocks
        if n_edges == 4 and area >= 36.0 and district != "e3":
            try:
                fr_sec = bld_h.faces[str(second_edge)]
                _add_roof_gutter_and_downspouts(sc, bld_h, fr_main, fr_sec, idx, block_id)
            except Exception:
                pass
        if idx % 2 == 0:
            try:
                rt = bld_h.eave_y + bld_h.roof_h
                _add_world_box(sc, cx - 0.32, bld_h.eave_y + bld_h.roof_h * 0.25,
                               cz - 0.32, cx + 0.32, rt + 0.62, cz + 0.32,
                               "brick_red_de" if idx % 4 == 0 else "plaster_grey_de")
            except Exception:
                pass
        if n_edges == 4 and area >= 42.0 and L_main >= 9.5 and idx % 3 == 0:
            try:
                half_span = max(2.2, area / max(1.0, L_main) * 0.5)
                fr_roof = bld_h.faces[str(main_edge)]
                fracs = (0.28, 0.72) if (L_main >= 15.0 and idx % 2 == 0) else (0.50,)
                for frac in fracs:
                    _add_roof_dormer(sc, bld_h, fr_roof, fr_roof["L"] * frac, half_span, idx)
            except Exception:
                pass

    return bld_h


# ---------------------------------------------------------------------------
# Sub-block details (6 blocks)
# ---------------------------------------------------------------------------
def _details_w1(sc, bounds, placed_trees, bld_boxes):
    """W1 south: Herderschule campus + residential quarter greenery."""
    _add_terrain_lawn(sc, bounds, 7398.0, 7438.0, -6695.0, -6668.0, nx=2, nz=2, mat="grass")
    _add_terrain_lawn(sc, bounds, 7372.0, 7412.0, -6696.0, -6674.0, nx=2, nz=2, mat="grass")
    w1_trees = [
        (7412.0, -6684.0, "linden", 1.08), (7422.0, -6672.0, "oak", 1.12),
        (7402.0, -6678.0, "linden", 0.98), (7380.0, -6692.0, "birch", 1.02),
        (7318.0, -6658.0, "linden", 1.02), (7292.0, -6642.0, "oak", 1.10),
        (7335.0, -6610.0, "linden", 1.00), (7365.0, -6604.0, "linden", 1.04),
        (7405.0, -6622.0, "birch", 0.98), (7440.0, -6605.0, "linden", 1.04),
        (7472.0, -6638.0, "linden", 1.02), (7296.0, -6572.0, "oak", 1.06),
        (7332.0, -6560.0, "linden", 0.98), (7376.0, -6570.0, "linden", 1.02),
        (7418.0, -6562.0, "linden", 0.98), (7458.0, -6578.0, "oak", 1.04),
        (7488.0, -6612.0, "linden", 1.00), (7274.0, -6620.0, "linden", 0.96),
    ]
    for idx, (tx, tz, sp, scv) in enumerate(w1_trees):
        _safe_tree(sc, tx, tz, bounds, placed_trees, species=sp, scale=scv,
                   yaw=(idx * 53.0) % 360.0, min_sep=7.0, exclude_boxes=bld_boxes)
    _scatter_trees(sc, 7262.0, 7500.0, -6695.0, -6584.0, placed_trees,
                   bld_boxes=bld_boxes, step=12.5, min_sep=7.5, max_add=9, seed=101)

    for bx, bz, byaw in [(7408.0, -6676.0, 20.0), (7436.0, -6672.0, 10.0),
                         (7352.0, -6634.0, 10.0), (7374.0, -6596.0, 170.0)]:
        _safe_prop(sc, _add_lean_bench, bx, bz, bounds, radius_check=1.4,
                   yaw=byaw, length=1.85)
    for px, pz in [(7424.0, -6678.0), (7448.0, -6622.0)]:
        _safe_prop(sc, furniture_de.add_hex_concrete_planter, px, pz, bounds, radius_check=1.1,
                   yaw=0.0, with_shrub=True, seed=int(px))
    _safe_hedge(sc, [(7402.0, -6692.0), (7414.0, -6680.0)], bounds, seed=401, height=1.05)
    _safe_hedge(sc, [(7372.0, -6614.0), (7388.0, -6612.0)], bounds, seed=403, height=1.05)
    _safe_curb(sc, [(7410.0, -6689.0), (7440.0, -6689.0)], bounds)
    _safe_curb(sc, [(7270.0, -6590.0), (7270.0, -6620.0)], bounds)
    _safe_lamps(sc, [(7300.0, -6566.0), (7356.0, -6566.0), (7412.0, -6566.0), (7474.0, -6604.0)],
                bounds, spacing=30.0, height=7.8)
    for sx, sz, syaw, code in [(7350.0, -6660.0, 90.0, "Z274-30"), (7416.0, -6610.0, -90.0, "Z205"),
                               (7410.0, -6675.0, 20.0, "H")]:
        _safe_prop(sc, sc.add_stvo_sign, sx, sz, bounds, radius_check=0.8,
                   yaw=syaw, code=code, height=2.2)
    _safe_crosswalk(sc, (7362.0, -6607.0), (7362.0, -6577.0), width=3.0)


def _details_w2(sc, bounds, placed_trees, bld_boxes):
    """W2 central: Unterneustadt mixed residential/commercial perimeter + MiLa street."""
    _add_terrain_lawn(sc, bounds, 7458.0, 7494.0, -6558.0, -6534.0, nx=2, nz=2, mat="grass")
    _add_terrain_lawn(sc, bounds, 7262.0, 7296.0, -6482.0, -6454.0, nx=2, nz=2, mat="grass")
    w2_trees = [
        (7462.0, -6546.0, "linden", 1.00), (7482.0, -6550.0, "oak", 1.04),
        (7472.0, -6528.0, "birch", 0.96), (7436.0, -6516.0, "linden", 1.02),
        (7365.0, -6500.0, "linden", 1.06), (7405.0, -6516.0, "oak", 1.08),
        (7448.0, -6494.0, "linden", 1.02), (7308.0, -6484.0, "linden", 0.98),
        (7352.0, -6462.0, "oak", 1.06), (7402.0, -6476.0, "birch", 0.96),
        (7276.0, -6468.0, "linden", 0.96), (7338.0, -6558.0, "linden", 1.00),
        (7388.0, -6566.0, "oak", 1.02), (7432.0, -6570.0, "linden", 0.98),
        (7490.0, -6570.0, "linden", 0.96), (7285.0, -6506.0, "oak", 0.98),
    ]
    for idx, (tx, tz, sp, scv) in enumerate(w2_trees):
        _safe_tree(sc, tx, tz, bounds, placed_trees, species=sp, scale=scv,
                   yaw=(idx * 61.0 + 20.0) % 360.0, min_sep=7.0, exclude_boxes=bld_boxes)
    _scatter_trees(sc, 7262.0, 7500.0, -6576.0, -6448.0, placed_trees,
                   bld_boxes=bld_boxes, step=13.0, min_sep=7.5, max_add=8, seed=202)

    for bx, bz, byaw in [(7472.0, -6540.0, 0.0), (7278.0, -6474.0, 85.0),
                         (7410.0, -6528.0, 15.0), (7358.0, -6536.0, 175.0)]:
        _safe_prop(sc, _add_lean_bench, bx, bz, bounds, radius_check=1.4,
                   yaw=byaw, length=1.85)
    for px, pz in [(7460.0, -6538.0), (7426.0, -6548.0)]:
        _safe_prop(sc, furniture_de.add_hex_concrete_planter, px, pz, bounds, radius_check=1.1,
                   yaw=0.0, with_shrub=True, seed=int(px))
    _safe_hedge(sc, [(7458.0, -6552.0), (7480.0, -6552.0)], bounds, seed=411, height=1.08)
    _safe_hedge(sc, [(7368.0, -6508.0), (7392.0, -6516.0)], bounds, seed=412, height=1.05)
    _safe_curb(sc, [(7262.0, -6528.0), (7292.0, -6528.0)], bounds)
    _safe_curb(sc, [(7258.0, -6498.0), (7258.0, -6528.0)], bounds)
    _safe_lamps(sc, [(7268.0, -6480.0), (7334.0, -6476.0), (7380.0, -6520.0), (7444.0, -6528.0)],
                bounds, spacing=30.0, height=7.8)
    for sx, sz, syaw, code in [(7272.0, -6482.0, 90.0, "Z205"), (7380.0, -6520.0, -90.0, "Z274-30"),
                               (7420.0, -6530.0, 20.0, "H")]:
        _safe_prop(sc, sc.add_stvo_sign, sx, sz, bounds, radius_check=0.8,
                   yaw=syaw, code=code, height=2.2)
    _safe_prop(sc, furniture_de.add_deutsche_post_box, 7452.0, -6544.0, bounds, radius_check=1.0, yaw=40.0)
    _safe_crosswalk(sc, (7368.0, -6566.0), (7368.0, -6538.0), width=3.0)
    # Cycle 4: street-front planters along Unterneustadt / Arndtstrasse sidewalk corridor
    for px, pz, pyaw in [(7385.0, -6500.0, 20.0), (7425.0, -6496.0, 20.0)]:
        _safe_prop_bld(sc, furniture_de.add_hex_concrete_planter, px, pz, bounds, bld_boxes,
                       radius_check=1.05, yaw=pyaw, with_shrub=True, seed=int(px))


def _details_w3(sc, bounds, placed_trees, bld_boxes):
    """W3 north: CSC 03 Kassel / Kleiststrasse & Arndtstrasse quarter."""
    _add_terrain_lawn(sc, bounds, 7262.0, 7296.0, -6352.0, -6324.0, nx=2, nz=2, mat="grass")
    _add_terrain_lawn(sc, bounds, 7415.0, 7448.0, -6318.0, -6290.0, nx=2, nz=2, mat="grass")
    w3_trees = [
        (7308.0, -6352.0, "linden", 1.00), (7352.0, -6320.0, "oak", 1.06),
        (7402.0, -6338.0, "birch", 0.96), (7276.0, -6305.0, "linden", 0.96),
        (7338.0, -6245.0, "linden", 1.02), (7388.0, -6268.0, "oak", 1.04),
        (7432.0, -6298.0, "linden", 0.98), (7468.0, -6360.0, "linden", 0.96),
        (7285.0, -6225.0, "oak", 1.00), (7308.0, -6192.0, "linden", 0.96),
        (7365.0, -6170.0, "linden", 0.98), (7430.0, -6210.0, "oak", 1.02),
        (7318.0, -6405.0, "linden", 0.98), (7468.0, -6425.0, "linden", 0.98),
        (7385.0, -6436.0, "birch", 1.00), (7285.0, -6268.0, "linden", 1.00),
    ]
    for idx, (tx, tz, sp, scv) in enumerate(w3_trees):
        _safe_tree(sc, tx, tz, bounds, placed_trees, species=sp, scale=scv,
                   yaw=(idx * 71.0 + 15.0) % 360.0, min_sep=7.0, exclude_boxes=bld_boxes)
    _scatter_trees(sc, 7262.0, 7500.0, -6440.0, -6110.0, placed_trees,
                   bld_boxes=bld_boxes, step=13.0, min_sep=7.5, max_add=9, seed=303)

    for bx, bz, byaw in [(7468.0, -6362.0, 0.0), (7278.0, -6362.0, 85.0),
                         (7372.0, -6406.0, 175.0), (7426.0, -6330.0, 10.0),
                         (7414.0, -6412.0, 160.0)]:
        _safe_prop(sc, _add_lean_bench, bx, bz, bounds, radius_check=1.4,
                   yaw=byaw, length=1.85)
    for px, pz in [(7460.0, -6362.0), (7362.0, -6388.0), (7272.0, -6362.0)]:
        _safe_prop(sc, furniture_de.add_hex_concrete_planter, px, pz, bounds, radius_check=1.1,
                   yaw=0.0, with_shrub=True, seed=int(px))
    _safe_hedge(sc, [(7264.0, -6348.0), (7290.0, -6348.0)], bounds, seed=421, height=1.08)
    _safe_hedge(sc, [(7368.0, -6400.0), (7392.0, -6408.0)], bounds, seed=422, height=1.05)
    _safe_curb(sc, [(7262.0, -6316.0), (7292.0, -6316.0)], bounds)
    _safe_curb(sc, [(7258.0, -6282.0), (7258.0, -6312.0)], bounds)
    _safe_lamps(sc, [(7268.0, -6366.0), (7334.0, -6364.0), (7380.0, -6304.0), (7444.0, -6312.0)],
                bounds, spacing=30.0, height=7.8)
    for sx, sz, syaw, code in [(7276.0, -6305.0, 90.0, "Z205"), (7380.0, -6304.0, -90.0, "Z274-30"),
                               (7432.0, -6298.0, 10.0, "H")]:
        _safe_prop(sc, sc.add_stvo_sign, sx, sz, bounds, radius_check=0.8,
                   yaw=syaw, code=code, height=2.2)
    _safe_crosswalk(sc, (7368.0, -6362.0), (7368.0, -6330.0), width=3.0)
    # Cycle 4: street-front planters along Kleiststrasse / CSC 03 corridor
    for px, pz, pyaw in [(7396.0, -6380.0, 10.0), (7434.0, -6374.0, 10.0),
                          (7326.0, -6342.0, 15.0), (7460.0, -6296.0, 15.0)]:
        _safe_prop_bld(sc, furniture_de.add_hex_concrete_planter, px, pz, bounds, bld_boxes,
                       radius_check=1.05, yaw=pyaw, with_shrub=True, seed=int(px))


def _point_in_poly_2d(px, pz, poly):
    n = len(poly)
    inside = False
    j = n - 1
    for i in range(n):
        xi, zi = poly[i]
        xj, zj = poly[j]
        if ((zi > pz) != (zj > pz)) and (px < (xj - xi) * (pz - zi) / (zj - zi + 1e-12) + xi):
            inside = not inside
        j = i
    return inside


def _add_tactile_platform_strips(sc, poly_pts, lift=0.17, curb_w=0.30):
    """Cycle 5: yellow TactileYellowDE warning strips along platform kerb edges + central
    guidance spine strip, trimmed cleanly inside the raised platform deck (zero asphalt touch)."""
    from PIL import Image  # noqa: F401 (ensure PIL loaded before Blender ext)
    poly = _ensure_ccw(list(poly_pts))
    n = len(poly)
    if n < 3:
        return 0
    cx, cz = _poly_centroid(poly)
    gs = sorted(sc.ground_y(x, z) for x, z in poly)
    g_ref = gs[int(len(gs) * 0.65)] if gs else sc.ground_y(cx, cz)
    y_deck = float(g_ref) + lift + 0.014

    # Inner safe polygon: shrink each vertex 0.40 m toward centroid to validate containment
    inset = []
    for x, z in poly:
        dx, dz = cx - x, cz - z
        dl = math.hypot(dx, dz) or 1.0
        inset.append((x + dx / dl * 0.40, z + dz / dl * 0.40))

    n_quads = 0

    def emit_strip(ax, az, ux, uz, nx, nz, s0, s1, off0, off1):
        nonlocal n_quads
        corners = [
            (ax + ux * s0 + nx * off0, az + uz * s0 + nz * off0),
            (ax + ux * s1 + nx * off0, az + uz * s1 + nz * off0),
            (ax + ux * s1 + nx * off1, az + uz * s1 + nz * off1),
            (ax + ux * s0 + nx * off1, az + uz * s0 + nz * off1),
        ]
        for qx, qz in corners:
            if sc.is_asphalt(qx, qz) or not _point_in_poly_2d(qx, qz, inset):
                return
        w_corners = [(x, y_deck, z) for x, z in corners]
        _add_quad_world(sc, w_corners, "TactileYellowDE", force_up=True, uv_scale=0.8)
        n_quads += 1

    # Quadrant direction: for each edge segment add periodic raised tactile relief ribs
    # (Cycle 6) along warning strips so the tactile paving reads as ribbed relief at street eye height.
    n_ribs = 0

    def emit_ribs(ax, az, ux, uz, nx, nz, s0, s1, off0, off1):
        nonlocal n_ribs
        span = s1 - s0
        if span < 1.8:
            return
        step = 3.0
        k0 = 0.85
        n_r = int((span - 0.5) / step)
        if n_r <= 0:
            return
        rw = 0.095
        y_r = y_deck + 0.011
        for k in range(n_r):
            sc_ = s0 + k0 + k * step
            if sc_ + rw > s1:
                break
            corners = [
                (ax + ux * sc_ + nx * (off0 + 0.05), az + uz * sc_ + nz * (off0 + 0.05)),
                (ax + ux * (sc_ + rw) + nx * (off0 + 0.05), az + uz * (sc_ + rw) + nz * (off0 + 0.05)),
                (ax + ux * (sc_ + rw) + nx * (off1 - 0.05), az + uz * (sc_ + rw) + nz * (off1 - 0.05)),
                (ax + ux * sc_ + nx * (off1 - 0.05), az + uz * sc_ + nz * (off1 - 0.05)),
            ]
            # Quick containment check (keep ribs strictly inside the platform polygon)
            if any(not _point_in_poly_2d(qx_, qz_, inset) for qx_, qz_ in corners):
                continue
            _add_quad_world(sc, [(x, y_r, z) for x, z in corners], "TactileRidgeDE", force_up=True, uv_scale=1.0)
            n_ribs += 1

    # 1) Edge warning strips (0.46 m wide, set 0.46 m back from curb edge — clear of 0.38 m kerb ring)
    for i in range(n):
        a = poly[i]
        b = poly[(i + 1) % n]
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        if L < 4.0:
            continue
        ux, uz = (b[0] - a[0]) / L, (b[1] - a[1]) / L
        nx, nz = -uz, ux
        mx, mz = 0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])
        if (cx - mx) * nx + (cz - mz) * nz < 0.0:
            nx, nz = -nx, -nz
        cl0 = 0.45 if L > 8.0 else 0.0
        cl1 = L - cl0
        if cl1 - cl0 < 2.0:
            continue
        # Warning strip along platform edge (0.46 m wide tactile field)
        emit_strip(a[0], a[1], ux, uz, nx, nz, cl0, cl1, 0.46, 0.92)
        emit_ribs(a[0], a[1], ux, uz, nx, nz, cl0, cl1, 0.46, 0.92)
        # Narrow guidance bar parallel to long straight edges (inset 1.78 m from edge)
        if L >= 16.0:
            emit_strip(a[0], a[1], ux, uz, nx, nz, 1.6, L - 1.6, 1.78, 2.14)

    # 2) Transverse guidance strip at the platform ends linking the two long-edge warning fields
    for i in range(n):
        a = poly[i]
        b = poly[(i + 1) % n]
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        if not (4.5 <= L <= 16.0):
            continue
        ux, uz = (b[0] - a[0]) / L, (b[1] - a[1]) / L
        nx, nz = -uz, ux
        mx, mz = 0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])
        if (cx - mx) * nx + (cz - mz) * nz < 0.0:
            nx, nz = -nx, -nz
        emit_strip(a[0], a[1], ux, uz, nx, nz, 0.9, L - 0.9, 0.50, 0.86)
    return n_quads + n_ribs


def _clip_seg_rect(ax, az, bx, bz, x0, x1, z0, z1):
    """Liang-Barsky clip segment to axis-aligned XZ rect."""
    dx, dz = bx - ax, bz - az
    t0, t1 = 0.0, 1.0
    for p, q in ((-dx, ax - x0), (dx, x1 - ax), (-dz, az - z0), (dz, z1 - az)):
        if abs(p) < 1e-12:
            if q < 0:
                return None
            continue
        r = q / p
        if p < 0:
            if r > t1:
                return None
            if r > t0:
                t0 = r
        else:
            if r < t0:
                return None
            if r < t1:
                t1 = r
    if t1 - t0 < 1e-4:
        return None
    return (ax + dx * t0, az + dz * t0, ax + dx * t1, az + dz * t1)


def _add_e2_tram_rails(sc, bounds):
    """Cycle 5/6: inlaid FS_DRIVABLE_TramRail steel tracks + dark recessed FS_DRIVABLE_TramFlangeway
    flange grooves along all through-running FSB tram rails. Clips to exact sub-block bounds
    (no inner inset) so tracks run seamlessly across E1/E2/E3 seams (z=-6605/-6480, x=7510/7850).
    Over GM_ASPHALT lifts are +0.032 (rail) / +0.028 (flangeway), strictly <= +0.040."""
    x0c, x1c, z0c, z1c = [float(v) for v in bounds]
    try:
        fsb_data = json.load(open(os.path.join(SDIR, "build", "fsb_sector.json"), "r", encoding="utf-8"))
        rails = fsb_data.get("tram_rails", [])
    except Exception:
        rails = []
    n_seg = 0
    half_w = 0.065

    def rpt(px, pz, off, nx_, nz_, lift):
        xx = px + nx_ * off
        zz = pz + nz_ * off
        if sc.is_asphalt(xx, zz):
            yy = float(sc.road_y(xx, zz)) + min(0.033, lift)
        else:
            yy = float(sc.ground_y(xx, zz)) + 0.046
        return (xx, yy, zz)

    for rail in rails:
        if int(rail.get("kind", 0)) != 0:
            continue
        pts = [(float(p[0]), float(p[2])) for p in (rail.get("pts") or [])]
        for i in range(len(pts) - 1):
            clipped = _clip_seg_rect(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1],
                                     x0c, x1c, z0c, z1c)
            if clipped is None:
                continue
            ax, az, bx, bz = clipped
            dx, dz = bx - ax, bz - az
            L = math.hypot(dx, dz)
            if L < 0.35:
                continue
            ux, uz = dx / L, dz / L
            nx_, nz_ = -uz, ux
            # Avoid null segments
            q_rail = [rpt(ax, az, -half_w, nx_, nz_, 0.032), rpt(bx, bz, -half_w, nx_, nz_, 0.032),
                      rpt(bx, bz, half_w, nx_, nz_, 0.032), rpt(ax, az, half_w, nx_, nz_, 0.032)]
            _add_quad_world(sc, q_rail, "FS_DRIVABLE_TramRail", force_up=True, uv_scale=1.0)
            for sgn in (-1.0, 1.0):
                fg_in = sgn * (half_w + 0.050)
                fg_out = sgn * (half_w + 0.135)
                q_fg = [rpt(ax, az, fg_in, nx_, nz_, 0.028), rpt(bx, bz, fg_in, nx_, nz_, 0.028),
                        rpt(bx, bz, fg_out, nx_, nz_, 0.028), rpt(ax, az, fg_out, nx_, nz_, 0.028)]
                _add_quad_world(sc, q_fg, "FS_DRIVABLE_TramFlangeway", force_up=True, uv_scale=1.0)
            n_seg += 1
    return n_seg


def _details_e1(sc, bounds, placed_trees, bld_boxes):
    """E1: Eastbank riverfront towers + Fulda promenade greenery + stone riverbank revetment."""
    _add_paver_patch(sc, bounds, 7542.0, 7588.0, -6688.0, -6612.0, nx=1, nz=5, lift=0.042)
    # Cycle 3/4: stone riverbank revetment strips along the Fulda eastbank water edge (live Sierra Water)
    # Returns (segments, dressed-stone buttress pilasters).
    rev_e1 = 0
    pil_e1 = 0
    n_s, n_p = _add_embankment_wall(sc, [
        (7736.0, -6694.0), (7736.0, -6672.0), (7738.0, -6652.0),
        (7744.0, -6636.0), (7754.0, -6622.0), (7758.0, -6618.0),
    ], height_top=0.44, thickness=0.62, skirt=1.9, pilaster_step=12.0)
    rev_e1 += n_s; pil_e1 += n_p
    n_s, n_p = _add_embankment_wall(sc, [
        (7536.0, -6694.0), (7534.0, -6680.0), (7534.0, -6664.0),
    ], height_top=0.42, thickness=0.58, skirt=1.8, pilaster_step=12.0)
    rev_e1 += n_s; pil_e1 += n_p
    # Cycle 6: low riverbank shrubs/reeds along E1 revetments (alphaMask=MASK, live water uncovered)
    n_sh_e1 = 0
    n_sh_e1 += _add_bank_shrubs(sc, [(7741.0, -6688.0), (7741.0, -6670.0), (7743.0, -6652.0),
                                     (7747.0, -6638.0), (7753.4, -6626.0), (7756.6, -6620.0)],
                                seed=6101, height=0.98, width=0.94, max_len=10.5)
    n_sh_e1 += _add_bank_shrubs(sc, [(7538.0, -6692.0), (7537.7, -6680.0), (7537.4, -6668.0)],
                                seed=6102, height=0.92, width=0.88, max_len=8.0)
    # Cycle 6: continue FS_DRIVABLE tram rail/flangeway strips across E1 (seamless at z=-6605)
    n_r_e1 = _add_e2_tram_rails(sc, bounds)
    print(f"[KS-045] E1 riverbank revetment segments={rev_e1} pilasters={pil_e1} bank_shrubs={n_sh_e1} rails={n_r_e1}", flush=True)
    _add_promenade_railing(sc, bounds, [
        (7540.0, -6688.0), (7540.0, -6658.0), (7544.0, -6632.0), (7550.0, -6610.0),
    ])
    # Cycle 7/8: hero weeping willows framing both Fulda riverbanks at E1, placed BEFORE
    # native tree scatter (1.20-1.32x scaled clusters for readability at 150-250 m in d03)
    n_will_e1 = 0
    e1_willows = [
        ((7742.0, -6684.0), 1.22), ((7748.0, -6688.0), 1.30), ((7756.0, -6616.0), 1.24),
        ((7760.0, -6624.0), 1.18), ((7762.0, -6634.0), 1.14), ((7536.0, -6658.0), 1.18),
        ((7538.0, -6650.0), 1.12), ((7542.0, -6662.0), 1.14),
    ]
    for wi, ((wx_, wz_), sw_) in enumerate(e1_willows):
        p_w = _safe_spot(sc, wx_, wz_, bounds, pad_off=0.8, radius_check=1.1)
        if p_w is None or _in_any_box(p_w[0], p_w[1], bld_boxes):
            continue
        if any(math.hypot(p_w[0] - tx, p_w[1] - tz) < 5.2 for tx, tz in placed_trees):
            continue
        _add_weeping_willow(sc, p_w[0], p_w[1], seed=710 + wi,
                            height=9.3, crown_r=2.95, scale=sw_)
        placed_trees.append(p_w)
        n_will_e1 += 1
    print(f"[KS-045] E1 weeping willows placed={n_will_e1}", flush=True)
    e1_trees = [
        (7548.0, -6680.0, "broadleaf", 1.28), (7546.0, -6658.0, "oak", 1.22),
        (7552.0, -6636.0, "birch", 1.14), (7558.0, -6616.0, "broadleaf", 1.26),
        (7574.0, -6644.0, "linden", 1.14), (7586.0, -6622.0, "oak", 1.18),
        (7604.0, -6646.0, "broadleaf", 1.24), (7618.0, -6620.0, "birch", 1.08),
        (7692.0, -6662.0, "linden", 1.20), (7706.0, -6682.0, "broadleaf", 1.30),
        (7758.0, -6672.0, "linden", 1.18), (7782.0, -6650.0, "broadleaf", 1.26),
        (7712.0, -6616.0, "oak", 1.16), (7662.0, -6674.0, "birch", 1.08),
        (7630.0, -6688.0, "linden", 1.14), (7566.0, -6608.0, "broadleaf", 1.22),
        (7628.0, -6608.0, "oak", 1.20), (7680.0, -6612.0, "broadleaf", 1.26),
        (7720.0, -6690.0, "birch", 1.12), (7748.0, -6614.0, "broadleaf", 1.24),
    ]
    for idx, (tx, tz, sp, scv) in enumerate(e1_trees):
        _safe_tree(sc, tx, tz, bounds, placed_trees, species=sp, scale=scv,
                   yaw=(idx * 57.0 + 15.0) % 360.0, min_sep=6.8, exclude_boxes=bld_boxes)
    _scatter_trees(sc, 7526.0, 7820.0, -6692.0, -6612.0, placed_trees,
                   bld_boxes=bld_boxes, step=9.5, min_sep=7.5, max_add=18, seed=404,
                   scale_lo=1.02, scale_hi=1.24)

    for bx, bz, byaw in [(7556.0, -6670.0, 90.0), (7556.0, -6642.0, 90.0),
                         (7574.0, -6638.0, 100.0), (7614.0, -6656.0, 40.0)]:
        _safe_prop(sc, _add_lean_bench, bx, bz, bounds, radius_check=1.4,
                   yaw=byaw, length=1.85)
    for px, pz in [(7566.0, -6682.0)]:
        _safe_prop_bld(sc, furniture_de.add_hex_concrete_planter, px, pz, bounds, bld_boxes,
                       radius_check=1.1, yaw=0.0, with_shrub=True, seed=int(px))
    _safe_hedge(sc, [(7564.0, -6654.0), (7580.0, -6652.0)], bounds, seed=431, height=1.08)
    _safe_hedge(sc, [(7570.0, -6630.0), (7586.0, -6628.0)], bounds, seed=432, height=1.05)
    _safe_lamps(sc, [(7546.0, -6676.0), (7548.0, -6648.0), (7554.0, -6620.0), (7600.0, -6636.0)],
                bounds, spacing=24.0, height=7.0)
    for sx, sz, syaw, code in [(7542.0, -6684.0, 90.0, "Z205"), (7560.0, -6612.0, 45.0, "Z274-30")]:
        _safe_prop(sc, sc.add_stvo_sign, sx, sz, bounds, radius_check=0.8,
                   yaw=syaw, code=code, height=2.2)
    _safe_curb(sc, [(7578.0, -6688.0), (7608.0, -6688.0)], bounds)
    _safe_crosswalk(sc, (7596.0, -6658.0), (7620.0, -6642.0), width=3.0)
    # Cycle 4: street-front planters along Leipziger Strasse / Eastbank tower frontage
    for px, pz, pyaw in [(7632.0, -6664.0, 30.0), (7668.0, -6650.0, 30.0)]:
        _safe_prop_bld(sc, furniture_de.add_hex_concrete_planter, px, pz, bounds, bld_boxes,
                       radius_check=1.05, yaw=pyaw, with_shrub=True, seed=int(px))


def _details_e2(sc, bounds, placed_trees, bld_boxes):
    """E2: Place der Deutschen Einheit iconic transit hub + western tram/bus island platform."""
    fsb = sc.fsb
    # ---- 1. Raised paver tram/bus island platform on the western non-asphalt island (commons_02 view) ----
    # Aligned along fwd 20..60, right -6..+6 of camera commons_02 -> 40m x 12m clear platform
    west_island = [(7664.3, -6525.4), (7638.5, -6494.9), (7629.3, -6502.7), (7655.2, -6533.2)]
    _add_raised_platform(sc, west_island, lift=0.17, mat_top="TransitDeckStoneDE",
                         mat_curb="TransitEdgeStoneDE", skirt=1.10, curb_w=0.38, uv_scale=0.55)
    # Platform axis angle in world XZ (corner0 -> corner1): ~130.3 deg
    plat_yaw = math.degrees(math.atan2(-6494.9 - (-6525.4), 7638.5 - 7664.3))  # 130.3
    # Camera frame for commons_02 (used for foreground apron + western island layout)
    camx, camz, hdg = 7672.71, -6544.56, 220.33
    fx, fz = math.sin(math.radians(hdg)), -math.cos(math.radians(hdg))
    rx, rz = math.cos(math.radians(hdg)), math.sin(math.radians(hdg))

    def c02(f, r):
        return camx + fx * f + rx * r, camz + fz * f + rz * r

    # ---- 1b. Cycle 6: continuous warm sandstone paved foreground sidewalk apron + rounded
    # 2-tone granite curb ring replacing bare bright-green grass at the camera island (0 asphalt hits) ----
    apron_fr = [
        (-4.0, -0.85), (-2.5, -1.15), (-2.0, -3.2), (-1.0, -3.9), (0.0, -4.5),
        (1.0, -4.9), (2.0, -5.4), (3.0, -5.9), (4.0, -6.4), (5.0, -7.2), (5.4, -7.3),
        (5.6, -5.4), (5.0, -3.5), (4.2, -1.1), (3.4, 1.0), (2.6, 3.0),
        (1.8, 4.6), (1.0, 7.4), (0.0, 10.6), (-1.0, 14.0), (-1.6, 15.2),
        (-4.0, 15.2),
    ]
    apron_pts = [c02(f, r) for f, r in apron_fr]
    n_apron = _add_paved_island(sc, apron_pts, mat_top="block_warm_de", mat_curb="TransitEdgeStoneDE",
                                mat_curb_in="HubLightGraniteDE", skirt=1.10, raise_m=0.055, curb_w=0.38)
    print(f"[KS-045] E2 foreground sandstone apron verts={n_apron}", flush=True)

    # ---- 2. Raised paver tram/bus island platforms over BOTH authentic FSB hub platform polygons ----
    try:
        places = fsb.stops_places if hasattr(fsb, "stops_places") else None
    except Exception:
        places = None
    # Hard-code verified FSB Platform 0 (24-pt) and Platform 1 (10-pt) polygons from build/fsb_sector.json
    plat0 = [
        (7783.8, -6519.2), (7783.3, -6517.2), (7782.7, -6514.3), (7778.2, -6516.2),
        (7757.3, -6525.1), (7755.2, -6525.4), (7750.8, -6523.5), (7748.4, -6523.2),
        (7745.8, -6523.5), (7708.1, -6539.9), (7693.4, -6547.1), (7688.6, -6550.2),
        (7690.0, -6552.7), (7691.0, -6554.4), (7701.7, -6548.5), (7746.5, -6528.7),
        (7748.2, -6528.5), (7750.0, -6528.6), (7751.6, -6529.3), (7752.8, -6530.0),
        (7755.0, -6530.5), (7757.0, -6530.3), (7758.8, -6530.0),
    ]
    plat1 = [
        (7743.9, -6514.7), (7770.9, -6502.8), (7772.1, -6502.3), (7773.4, -6501.7),
        (7773.7, -6502.0), (7775.2, -6504.1), (7773.3, -6504.9), (7716.4, -6529.9),
        (7715.2, -6527.3),
    ]
    _add_raised_platform(sc, plat0, lift=0.17, mat_top="TransitDeckStoneDE",
                         mat_curb="TransitEdgeStoneDE", skirt=1.10, curb_w=0.34, uv_scale=0.55)
    _add_raised_platform(sc, plat1, lift=0.17, mat_top="TransitDeckStoneDE",
                         mat_curb="TransitEdgeStoneDE", skirt=1.10, curb_w=0.34, uv_scale=0.55)
    # Cycle 5/6: yellow TactileYellowDE warning/guidance strips + ribbed relief bars on all 3 raised platforms
    n_tac = 0
    n_tac += _add_tactile_platform_strips(sc, west_island, lift=0.17, curb_w=0.38)
    n_tac += _add_tactile_platform_strips(sc, plat0, lift=0.17, curb_w=0.34)
    n_tac += _add_tactile_platform_strips(sc, plat1, lift=0.17, curb_w=0.34)
    # Cycle 5/6: inlaid FS_DRIVABLE_TramRail steel rails + dark FS_DRIVABLE_TramFlangeway grooves
    n_trk = _add_e2_tram_rails(sc, bounds)
    print(f"[KS-045] E2 tactile strips+ribs={n_tac} tram rail/flangeway segs={n_trk}", flush=True)

    # ---- 3. Tall blue KVG vertical departure totems (Cycle 3: textured timetable vitrines) ----
    kvg_key = _kvg_sign_key(sc)
    _make_timetable_key(sc)
    kvg_totems = [
        (7661.0, -6524.6, 130.3), (7654.4, -6516.8, 130.3),
        (7647.0, -6508.0, 130.3), (7639.2, -6498.9, 130.3),
        (7729.0, -6523.0, 20.0), (7766.0, -6507.0, 24.0),
        (7752.0, -6524.0, 20.0), (7740.0, -6514.0, 24.0),
    ]
    for tx, tz, tyaw in kvg_totems:
        p = _safe_spot(sc, tx, tz, bounds, pad_off=1.0, radius_check=0.8)
        if p is not None:
            _add_kvg_totem(sc, p[0], p[1], yaw_deg=tyaw, height=2.95, sign_key=kvg_key)

    # ---- 4. NVV stop pylons & StVO transit signs ----
    for px, pz, pyaw in [
        (7658.8, -6522.3, 130.0), (7648.4, -6510.1, 310.0),
        (7729.7, -6519.1, 215.0), (7761.0, -6520.2, 215.0),
    ]:
        _safe_prop(sc, furniture_de.add_nvv_stop_pylon, px, pz, bounds, radius_check=0.9,
                   yaw=pyaw)
    stvo_sites = [
        (7660.5, -6527.0, 220.0, "H"), (7642.0, -6500.0, 220.0, "H"),
        (7720.0, -6506.0, 200.0, "Z205"), (7764.0, -6514.0, 200.0, "Z205"),
        (7770.0, -6528.0, 220.0, "Z274-30"), (7702.0, -6548.0, 220.0, "Z274-30"),
    ]
    for sx, sz, syaw, code in stvo_sites:
        p = _safe_spot(sc, sx, sz, bounds, radius_check=0.7)
        if p is not None:
            try:
                sc.add_stvo_sign(p, yaw=syaw, code=code, height=2.2)
            except Exception:
                pass

    # ---- 5. Wide airy arched glass tram/bus shelters (Cycle 6) ----
    # Western island: 2 wide 4-bay-style arched shelters along right (east) side of platform
    n_shel_e2 = 0
    for f_s, r_s, flip in [(30.5, 3.45, 1.0), (47.5, 3.45, 1.0)]:
        sx, sz = c02(f_s, r_s)
        # Verify footprint asphalt-free before placing
        ok_s = True
        for df_ in (-3.9, 0.0, 3.9):
            for dr_ in (-1.1, 0.0, 1.1):
                qx_, qz_ = c02(f_s + df_, r_s + dr_)
                if sc.is_asphalt(qx_, qz_):
                    ok_s = False
                    break
            if not ok_s:
                break
        if ok_s:
            n_shel_e2 += _add_arched_tram_shelter(sc, sx, sz, fx, fz, rx, rz,
                                                  length=7.6, depth=2.15, height=2.82)
    # Hub FSB platforms: 3 arched shelters aligned with platform axes (20.1 deg / 23.8 deg)
    hub_shelters = [
        (7726.0, -6538.0, 20.1), (7752.0, -6526.5, 20.1), (7758.5, -6509.5, 23.8),
    ]
    for sx, sz, syaw in hub_shelters:
        p = _safe_spot(sc, sx, sz, bounds, pad_off=0.8, radius_check=2.6)
        if p is not None:
            hr = math.radians(syaw + 90.0)
            # shelter axis along local +X at yaw=syaw -> world dir (cos(yaw), sin(yaw))
            # Check all 4 corners + mid-edges clear of asphalt
            ok_h = True
            for sl_ in (-3.7, 0.0, 3.7):
                for sd_ in (-1.0, 1.0):
                    if sc.is_asphalt(p[0] + math.cos(hr + math.pi * 0.5) * sl_ + math.cos(hr) * sd_ * 1.1,
                                     p[1] + math.sin(hr + math.pi * 0.5) * sl_ + math.sin(hr) * sd_ * 1.1):
                        ok_h = False
                        break
                if not ok_h:
                    break
            if ok_h:
                n_shel_e2 += _add_arched_tram_shelter(sc, p[0], p[1],
                                                      math.cos(hr + math.pi * 0.5), math.sin(hr + math.pi * 0.5),
                                                      math.cos(hr), math.sin(hr),
                                                      length=7.6, depth=2.15, height=2.82)
    print(f"[KS-045] E2 arched glass shelters placed={n_shel_e2}", flush=True)

    # ---- 6. Catenary masts + overhead tram catenary wires + Cycle 3 steel overline gantries ----
    # Western island line (Cycle 6: 4 masts along FAR west kerb r=-6.4 & 2 east flank r=+6.4,
    # completely clear of the overhead gantry banner lettering in sv_commons_02)
    west_masts = [
        (*c02(21.5, -6.4), 220.3, 3.6),
        (*c02(31.0, -6.4), 220.3, 3.6),
        (*c02(41.0, -6.4), 220.3, 3.6),
        (*c02(51.0, -6.4), 220.3, 3.6),
        (*c02(26.0, 6.4), 40.3, 3.4),
        (*c02(46.0, 6.4), 40.3, 3.4),
    ]
    _add_catenary_masts_and_wires(sc, bounds, west_masts,
                                  wire_groups=[[0, 1, 2, 3], [4, 5]], use_sector_bbox=True,
                                  bounds_pad=0.8)
    # Central hub platform lines
    hub_masts = [
        (7698.0, -6542.0, 20.1, 4.2), (7730.0, -6540.0, 20.1, 4.2),
        (7754.0, -6528.0, 20.1, 4.2),
        (7716.0, -6526.0, 200.1, 4.0), (7744.0, -6516.0, 200.1, 4.0),
        (7768.0, -6506.0, 200.1, 4.0),
    ]
    placed_hub = _add_catenary_masts_and_wires(sc, bounds, hub_masts,
                                               wire_groups=[[0, 1, 2], [3, 4, 5]],
                                               use_sector_bbox=True, bounds_pad=0.8)
    # Cross-wires spanning opposite sides of the tram track corridor
    if len(placed_hub) >= 6:
        for a_idx, b_idx in ((0, 3), (1, 4), (2, 5)):
            pa = placed_hub[a_idx]
            pb = placed_hub[b_idx]
            _emit_wire(sc, pa[3], pa[2] + 6.35, pa[4], pb[3], pb[2] + 6.35, pb[4], 0.024)
    # Western island <-> central hub span wire
    p_west_a = (7657.8, -6529.5)
    p_hub_a = (7698.0, -6542.0)
    if not sc.is_asphalt(*p_west_a) and not sc.is_asphalt(*p_hub_a):
        gy0 = sc.ground_y(*p_west_a)
        gy1 = sc.ground_y(*p_hub_a)
        _emit_wire(sc, p_west_a[0] - 2.4, gy0 + 6.2, p_west_a[1] - 2.8,
                   p_hub_a[0] + 3.2, gy1 + 6.2, p_hub_a[1] + 1.0, 0.022)

    # Cycle 3: steel overline passenger-info gantries bridging the tram tracks
    gantry_banner = _make_sign_key(
        sc, "Platz der Deutschen Einheit", bg_rgb=(14, 42, 104), fg_rgb=(248, 250, 255),
        key_tag="gantry_banner_v2", W=768, H=88,
    )
    gantry_banner2 = _make_sign_key(
        sc, "KVG  Tram 1 3 4 5 7 8  Bus 10 12 16", bg_rgb=(18, 20, 26), fg_rgb=(250, 238, 74),
        key_tag="gantry_lines_v2", W=768, H=84,
    )
    # Gantry A: crosses the western island/tram corridor in sv_commons_02 at f=35.4 m (cols at r=±12.0)
    n_ga = _add_tram_gantry(sc, (7658.95, -6509.81), (7640.65, -6525.34),
                            beam_h=6.55, banner_key=gantry_banner)
    # Gantry B: crosses the central hub platforms in sv_commons_07/09 at f=16.0 m (cols at r=-11.5..+11.5)
    n_gb = _add_tram_gantry(sc, (7737.49, -6487.35), (7726.64, -6507.62),
                            beam_h=7.05, banner_key=gantry_banner2)
    print(f"[KS-045] E2 tram overline gantries placed A={n_ga} B={n_gb}", flush=True)

    # ---- 7. Traffic signal poles, pedestrian crossing signals, ticket vending machines, benches, planters, bins ----
    for sx, sz, syaw in [
        (7662.5, -6531.0, 40.0), (7676.0, -6531.0, 220.0), (7690.0, -6544.0, 20.0),
        (7712.0, -6532.0, 20.0), (7734.0, -6506.0, 200.0), (7772.0, -6516.0, 200.0),
    ]:
        p = _safe_spot(sc, sx, sz, bounds, pad_off=0.6, radius_check=0.55)
        if p is not None:
            _add_traffic_signal(sc, p[0], p[1], yaw_deg=syaw)
    # Cycle 4: dedicated pedestrian crossing signals (two-lens red/green + yellow call box) at hub islands
    for sx, sz, syaw in [
        (7661.6, -6528.4, 220.0), (7645.5, -6504.2, 40.0),
        (7717.2, -6507.4, 200.0), (7738.5, -6532.4, 20.0),
        (7771.0, -6521.0, 24.0), (7752.5, -6512.5, 180.0),
    ]:
        p = _safe_spot(sc, sx, sz, bounds, pad_off=0.5, radius_check=0.48)
        if p is not None:
            _add_traffic_signal(sc, p[0], p[1], yaw_deg=syaw, ped_only=True)
    # Cycle 4/6: KVG & DB ticket vending machines offset cleanly to kerb-side, clear of shelter entrances
    for tx, tz, tyaw, tkind in [
        (7660.1, -6523.2, 130.3, "db"), (7652.8, -6514.3, 130.3, "kvg"),
        (7646.3, -6506.7, 130.3, "kvg"), (7633.5, -6505.0, 40.3, "kvg"),
        (7725.5, -6531.5, 20.1, "kvg"), (7759.5, -6508.5, 24.0, "db"),
    ]:
        p = _safe_spot(sc, tx, tz, bounds, pad_off=0.7, radius_check=0.65)
        if p is not None:
            _add_ticket_machine(sc, p[0], p[1], yaw_deg=tyaw, kind=tkind)

    # Benches & planters on western island + hub (Cycle 7: lean steel/timber benches free ~75 KB)
    for bx, bz, byaw in [
        (7656.9, -6523.2, 220.3), (7648.1, -6513.7, 220.3), (7638.0, -6504.5, 220.3),
        (7720.0, -6502.0, 35.0), (7755.0, -6510.0, 40.0),
        (7650.0, -6522.0, 40.0), (7724.5, -6536.0, 20.0),
        (7674.0, -6540.0, 220.0), (7635.0, -6532.0, 40.0), (7618.0, -6540.0, 40.0),
    ]:
        _safe_prop(sc, _add_lean_bench, bx, bz, bounds, radius_check=1.3,
                   yaw=byaw, length=1.85)

    # ---- Cycle 7: KVG journey-pole departure displays, kerb-side bus-lane bollards,
    # glass shelter advertising lightboxes & island welcome board ----
    jp_key = _make_departure_panel_key(sc)
    n_jp = 0
    for jx, jz, jy in [(7663.3, -6526.3, 220.3), (7652.6, -6514.8, 220.3),
                       (7645.2, -6505.0, 220.3), (7640.6, -6499.7, 220.3),
                       (7700.0, -6543.0, 20.0), (7740.0, -6528.0, 20.0),
                       (7766.0, -6508.0, 24.0)]:
        p = _safe_spot(sc, jx, jz, bounds, pad_off=0.6, radius_check=0.42)
        if p is not None:
            _add_journey_pole(sc, p[0], p[1], yaw_deg=jy, key=jp_key)
            n_jp += 1
    ad_keys = [_make_ad_poster_key(sc, 0), _make_ad_poster_key(sc, 1)]
    n_ad = 0
    for ai, (ax_i, az_i, ayw) in enumerate([
        (*c02(26.1, 3.45), 40.0), (*c02(51.9, 3.45), 40.0), (7722.0, -6542.5, 200.0),
    ]):
        p = _safe_spot(sc, ax_i, az_i, bounds, pad_off=0.6, radius_check=0.50)
        if p is not None:
            _add_ad_lightbox(sc, p[0], p[1], yaw_deg=ayw, key=ad_keys[ai % 2])
            n_ad += 1
    n_kb = 0
    for bx_, bz_ in [(7665.2, -6524.0), (7668.4, -6517.6), (7670.0, -6524.0), (7671.6, -6511.2),
                     (7710.0, -6536.0), (7713.2, -6531.2), (7724.4, -6526.4), (7735.6, -6521.6),
                     (7746.8, -6516.8), (7758.0, -6518.4), (7763.2, -6509.6), (7771.2, -6512.8)]:
        p = _safe_spot(sc, bx_, bz_, bounds, pad_off=0.35, radius_check=0.28)
        if p is not None and not _in_any_box(p[0], p[1], bld_boxes):
            _add_kerb_bollard(sc, p[0], p[1], lift=0.0)
            n_kb += 1
    park_key_e2 = _make_park_board_key(sc, "Platz der Deutschen Einheit", "KVG 1 3 4 5 7 8  |  Bus 10 12 16", "pde")
    _safe_prop(sc, _add_park_info_board, 7608.0, -6534.0, bounds, radius_check=0.75,
               yaw=40.0, key=park_key_e2)
    # Cycle 8/9: enlarged 1.85 x 2.35 m double-sided KVG Liniennetz network-map lightboxes —
    # one on the foreground western sandstone apron edge in sv_commons_02, one shifted clear
    # of the traffic signal on the central hub vista in sv_commons_09 (at 7731.4,-6504.5),
    # plus a second mid-platform map board on FSB Platform 0.
    kvg_map_key = _make_kvg_map_panel_key(sc)
    n_kmap = 0
    for mx_, mz_, myaw_, mlift_ in [
        (7654.13, -6528.85, 130.22, 0.0),
        (7731.40, -6504.50, 86.15, 0.0),
    ]:
        p = _safe_spot(sc, mx_, mz_, bounds, pad_off=0.6, radius_check=0.95)
        if p is not None and not _in_any_box(p[0], p[1], bld_boxes):
            _add_kvg_map_lightbox(sc, p[0], p[1], yaw_deg=myaw_, key=kvg_map_key,
                                  width=1.85, height=2.35, lift=mlift_)
            n_kmap += 1
    # Second mid-platform map board on hub Platform 0 (raised deck lift 0.17)
    p_mid = _safe_spot(sc, 7718.0, -6538.1, bounds, pad_off=0.6, radius_check=0.95)
    if p_mid is not None and not _in_any_box(p_mid[0], p_mid[1], bld_boxes):
        _add_kvg_map_lightbox(sc, p_mid[0], p_mid[1], yaw_deg=40.6, key=kvg_map_key,
                              width=1.85, height=2.35, lift=0.17)
        n_kmap += 1
    print(f"[KS-045] E2 journey_poles={n_jp} ad_lightboxes={n_ad} kerb_bollards={n_kb} kvg_map_lightboxes={n_kmap}", flush=True)
    for px, pz, pyaw in [
        (7656.3, -6531.1, 40.0), (7644.4, -6518.8, 40.0), (7632.8, -6503.1, 40.0),
        (7718.0, -6502.0, 20.0), (7748.0, -6512.0, 45.0),
        (7636.5, -6496.5, 40.0), (7729.0, -6540.0, 20.0),
    ]:
        _safe_prop(sc, furniture_de.add_hex_concrete_planter, px, pz, bounds, radius_check=1.1,
                   yaw=pyaw, with_shrub=True, seed=int(px))
    # Litter bins along platforms
    for bx, bz in [(7653.2, -6524.1), (7643.1, -6512.0), (7634.9, -6503.2),
                   (7728.0, -6535.5), (7750.0, -6524.0), (7762.5, -6508.0),
                   (7638.0, -6500.9), (7732.5, -6532.5), (7756.0, -6505.5)]:
        p = _safe_spot(sc, bx, bz, bounds, pad_off=0.5, radius_check=0.45)
        if p is not None:
            _add_litter_bin(sc, p[0], p[1])
    # Cycle 4: galvanized cycle hoops near island shelters
    for bx, bz, byaw in [(7602.0, -6512.0, 40.0), (7606.0, -6528.0, 40.0), (7788.0, -6534.0, 20.0)]:
        p = _safe_spot(sc, bx, bz, bounds, pad_off=0.6, radius_check=0.55)
        if p is not None and not _in_any_box(p[0], p[1], bld_boxes):
            _add_bike_rack(sc, p[0], p[1], yaw_deg=byaw)
    _safe_prop(sc, furniture_de.add_deutsche_post_box, 7756.0, -6532.0, bounds, radius_check=1.0, yaw=40.0)

    # ---- 8. Lush tall native trees framing the white residential blocks (commons_02) ----
    # Cycle 6: opening sightline slightly against foreground sandstone apron so the tram
    # island, arched shelters & gantry banner read clearly without tree trunks crowding the island.
    frame_pts = [
        c02(27.0, -9.2), c02(36.0, -9.4), c02(45.0, -9.5), c02(54.0, -9.5), c02(62.0, -9.0),
        c02(30.0, 9.4), c02(40.0, 9.4), c02(50.0, 9.3), c02(58.5, 9.0),
        c02(66.0, -5.5), c02(66.5, 2.0), c02(65.5, 8.5),
    ]
    for i, (tx, tz) in enumerate(frame_pts):
        sp = ("linden", "oak", "linden", "birch")[i % 4]
        _safe_tree(sc, tx, tz, bounds, placed_trees, species=sp, scale=1.22 + 0.04 * (i % 3),
                   yaw=(i * 67.0) % 360.0, min_sep=7.0, exclude_boxes=bld_boxes, use_sector_bbox=True)

    # Eastern hub background trees & northern plaza edge (off camera sightlines)
    hub_trees = [
        (7782.0, -6552.0), (7788.0, -6538.0), (7782.0, -6524.0), (7792.0, -6510.0),
        (7784.0, -6496.0), (7694.0, -6558.0), (7712.0, -6558.0), (7742.0, -6554.0),
        (7770.0, -6548.0), (7604.0, -6538.0), (7602.0, -6520.0), (7608.0, -6502.0),
    ]
    for i, (tx, tz) in enumerate(hub_trees):
        sp = ("linden", "oak", "linden", "birch")[i % 4]
        _safe_tree(sc, tx, tz, bounds, placed_trees, species=sp, scale=1.10 + 0.04 * (i % 3),
                   yaw=(i * 59.0 + 20.0) % 360.0, min_sep=7.0, exclude_boxes=bld_boxes, use_sector_bbox=True)

    # Lamps & hedges along western island flanks
    _safe_hedge(sc, [(7628.0, -6536.0), (7634.0, -6528.0)], bounds, seed=441, height=1.08)
    _safe_hedge(sc, [(7634.0, -6496.0), (7642.0, -6488.0)], bounds, seed=442, height=1.05)
    _safe_lamps(sc, [(7624.0, -6524.0), (7628.0, -6508.0), (7690.0, -6546.0), (7718.0, -6540.0)],
                bounds, spacing=24.0, height=7.2, use_sector_bbox=True)
    # Crosswalks (Gate 6a/6c RM_* material)
    _safe_crosswalk(sc, (7712.0, -6516.0), (7728.0, -6528.0), width=3.0)
    _safe_crosswalk(sc, (7664.0, -6544.0), (7678.0, -6528.0), width=3.0)
    _safe_crosswalk(sc, (7738.0, -6500.0), (7752.0, -6508.0), width=3.0)


def _details_e3(sc, bounds, placed_trees, bld_boxes):
    """E3: Messeplatz barrier & twin-arm lamps + Fuldainsel / Weserufer riparian park grove."""
    # ---- 1. Messeplatz perimeter barrier wall + curved twin-arm streetlamps (commons_03 view) ----
    # commons_03 camera at (7717.794, -6497.5), heading 239.84 -> fwd=(-0.865,0.502), right=(-0.502,-0.865)
    camx, camz, hdg = 7717.794, -6497.5, 239.84
    fx, fz = math.sin(math.radians(hdg)), -math.cos(math.radians(hdg))
    rx, rz = math.cos(math.radians(hdg)), math.sin(math.radians(hdg))

    def c03(f, r):
        return camx + fx * f + rx * r, camz + fz * f + rz * r

    # Cycle 3: stronger Messeplatz barrier wall moved closer to f=40 m, r=-20..+20 with two wing returns
    bx0, bz0 = c03(40.0, -20.0)
    bx1, bz1 = c03(40.0, 20.0)
    n_bar = _add_messeplatz_barrier(sc, bx0, bz0, bx1, bz1, seg_len=6.6)
    wlx, wlz = c03(46.0, -26.0)
    wrx, wrz = c03(46.0, 26.0)
    n_bar += _add_messeplatz_barrier(sc, bx0, bz0, wlx, wlz, seg_len=6.6)
    n_bar += _add_messeplatz_barrier(sc, bx1, bz1, wrx, wrz, seg_len=6.6)
    # Curved twin-arm streetlamps flanking the barrier wings & along the vista
    for f_l, r_l, yaw_l in [
        (41.0, -26.5, hdg - 90.0), (41.0, 26.5, hdg - 90.0),
        (46.0, 0.0, hdg - 90.0),
        (39.0, -8.0, 220.0), (43.0, 8.0, 40.0),
    ]:
        lx, lz = c03(f_l, r_l)
        p = _safe_spot(sc, lx, lz, bounds, pad_off=0.8, radius_check=0.75, )
        if p is not None and abs(p[0] - lx) < 0.25 and abs(p[1] - lz) < 0.25:
            _add_twin_arm_lamp(sc, p[0], p[1], yaw_deg=yaw_l, height=8.4)
    # Foreground granite drop-post bollards along f=35..36 m (asphalt-free r>=0 sector)
    for r_b in range(2, 23, 4):
        lx, lz = c03(35.0, float(r_b))
        p = _safe_spot(sc, lx, lz, bounds, pad_off=0.4, radius_check=0.42)
        if p is not None and math.hypot(p[0] - lx, p[1] - lz) < 0.2:
            _add_drop_bollard(sc, p[0], p[1])
    print(f"[KS-045] E3 Messeplatz barrier segments={n_bar}", flush=True)

    # ---- 2. Fuldainsel / Weserufer park corridor ----
    _add_terrain_lawn(sc, bounds, 7528.0, 7622.0, -6472.0, -6368.0, nx=3, nz=3, mat="grass")
    _add_terrain_lawn(sc, bounds, 7542.0, 7648.0, -6364.0, -6254.0, nx=3, nz=3, mat="grass")
    _add_terrain_lawn(sc, bounds, 7568.0, 7682.0, -6248.0, -6168.0, nx=3, nz=3, mat="grass")
    _add_terrain_lawn(sc, bounds, 7606.0, 7640.0, -6476.0, -6452.0, nx=2, nz=1, mat="grass")

    # Riverside promenade paving ribbon
    _add_paver_patch(sc, bounds, 7526.0, 7568.0, -6472.0, -6272.0, nx=1, nz=8, lift=0.042)
    _add_paver_patch(sc, bounds, 7544.0, 7602.0, -6262.0, -6168.0, nx=2, nz=3, lift=0.042)

    _add_promenade_railing(sc, bounds, [
        (7528.0, -6468.0), (7528.0, -6424.0), (7528.0, -6380.0), (7528.0, -6336.0),
        (7530.0, -6294.0), (7542.0, -6250.0), (7550.0, -6188.0),
    ])
    # Cycle 3/4: Fuldainsel / Weserufer stone riverbank revetment walls (live Sierra Water, NO water quads)
    # with periodic dressed-stone buttress pilasters & sloped riprap stone toes meeting Sierra Water.
    rev_e3 = 0
    pil_e3 = 0
    for poly_e3, ht_e3, th_e3, sk_e3 in (
        ([(7524.0, -6468.0), (7524.0, -6440.0), (7524.0, -6410.0),
          (7524.0, -6380.0), (7524.0, -6350.0), (7524.0, -6324.0)], 0.48, 0.62, 2.0),
        ([(7524.0, -6294.0), (7527.0, -6276.0), (7534.0, -6250.0),
          (7544.0, -6210.0), (7548.0, -6188.0)], 0.48, 0.62, 2.0),
        ([(7686.0, -6410.0), (7686.0, -6380.0), (7684.0, -6350.0),
          (7680.0, -6320.0), (7672.0, -6296.0)], 0.46, 0.62, 2.0),
        ([(7664.0, -6270.0), (7658.0, -6250.0), (7652.0, -6230.0),
          (7648.0, -6210.0), (7644.0, -6192.0)], 0.46, 0.62, 2.0),
    ):
        ns_, np_ = _add_embankment_wall(sc, poly_e3, height_top=ht_e3, thickness=th_e3,
                                        skirt=sk_e3, pilaster_step=20.0)
        rev_e3 += ns_; pil_e3 += np_
    # Cycle 6: low overhanging riverbank shrubs/reeds along Fuldainsel & Weserufer revetments
    # (alphaMode=MASK wild_shrub_slope leaf cards; ZERO opaque water quads — live Sierra Water uncovered)
    n_sh_e3 = 0
    n_sh_e3 += _add_bank_shrubs(sc, [(7525.7, -6466.0), (7525.7, -6430.0), (7525.7, -6394.0),
                                     (7525.7, -6358.0), (7525.7, -6336.0)],
                                seed=6201, height=1.02, width=0.98, max_len=11.0, step_m=4.6)
    n_sh_e3 += _add_bank_shrubs(sc, [(7528.6, -6298.0), (7529.5, -6276.0), (7536.5, -6248.0),
                                     (7543.5, -6218.0), (7546.8, -6190.0)],
                                seed=6202, height=0.95, width=0.92, max_len=10.0, step_m=4.6)
    n_sh_e3 += _add_bank_shrubs(sc, [(7684.2, -6406.0), (7684.2, -6376.0), (7682.2, -6346.0),
                                     (7678.2, -6316.0), (7672.2, -6294.0)],
                                seed=6203, height=0.98, width=0.94, max_len=11.0, step_m=4.4)
    n_sh_e3 += _add_bank_shrubs(sc, [(7663.4, -6266.0), (7657.8, -6246.0), (7652.2, -6226.0),
                                     (7648.2, -6208.0), (7645.2, -6194.0)],
                                seed=6204, height=0.92, width=0.90, max_len=10.0, step_m=4.6)
    # Cycle 6: continue FS_DRIVABLE tram rail/flangeway strips across E3 seam (z=-6480)
    n_r_e3 = _add_e2_tram_rails(sc, bounds)
    print(f"[KS-045] E3 riverbank revetment segments={rev_e3} pilasters={pil_e3} bank_shrubs={n_sh_e3} rails={n_r_e3}", flush=True)
    # Heritage iron promenade railing along east-bank park edge
    _add_promenade_railing(sc, bounds, [
        (7688.0, -6408.0), (7688.0, -6378.0), (7686.0, -6348.0),
        (7682.0, -6318.0), (7674.0, -6296.0),
    ])
    # Cycle 7/8: hero weeping willows placed BEFORE tree scatter so the camera-facing
    # riverbank bends get 1.2-1.28x willow clusters (d01 left bend & west promenade),
    # with brighter yellow-green frond contrast (readable at 150-250 m).
    n_will_e3 = 0
    e3_willows = [
        ((7681.0, -6402.0), 1.20), ((7681.0, -6378.0), 1.26), ((7681.0, -6356.0), 1.28),
        ((7680.0, -6340.0), 1.24), ((7679.0, -6310.0), 1.22), ((7666.0, -6290.0), 1.18),
        ((7672.0, -6268.0), 1.20), ((7663.0, -6228.0), 1.16), ((7655.0, -6196.0), 1.14),
        ((7529.0, -6456.0), 1.14), ((7529.0, -6412.0), 1.14), ((7529.0, -6366.0), 1.14),
        ((7531.0, -6320.0), 1.12), ((7535.0, -6272.0), 1.12), ((7542.0, -6222.0), 1.10),
    ]
    for wi, ((wx_, wz_), sw_) in enumerate(e3_willows):
        p_w = _safe_spot(sc, wx_, wz_, bounds, pad_off=0.8, radius_check=1.1)
        if p_w is None or _in_any_box(p_w[0], p_w[1], bld_boxes):
            continue
        if any(math.hypot(p_w[0] - tx, p_w[1] - tz) < 5.2 for tx, tz in placed_trees):
            continue
        _add_weeping_willow(sc, p_w[0], p_w[1], seed=800 + wi,
                            height=9.3, crown_r=2.95, scale=sw_)
        placed_trees.append(p_w)
        n_will_e3 += 1
    print(f"[KS-045] E3 weeping willows placed={n_will_e3}", flush=True)

    # ---- 3. Dense native riparian tree groves (0 GLB tris; 7.2m min separation) ----
    # Focused riverside park belt x 7524..7618, z -6474..-6112 + belt x 7618..7695
    added_e3 = 0
    added_e3 += _scatter_trees(sc, 7524.0, 7608.0, -6474.0, -6120.0, placed_trees,
                               bld_boxes=bld_boxes, step=8.2, min_sep=7.2, max_add=54, seed=501,
                               scale_lo=1.05, scale_hi=1.28)
    added_e3 += _scatter_trees(sc, 7608.0, 7725.0, -6472.0, -6116.0, placed_trees,
                               bld_boxes=bld_boxes, step=9.5, min_sep=7.4, max_add=32, seed=502,
                               scale_lo=1.02, scale_hi=1.24)
    # A few curated large specimen trees (broadleaf + birch + linden) framing the riverside promenade
    for i, (tx, tz) in enumerate([
        (7538.0, -6464.0), (7540.0, -6416.0), (7540.0, -6368.0),
        (7544.0, -6318.0), (7554.0, -6268.0), (7562.0, -6206.0),
        (7556.0, -6444.0), (7556.0, -6396.0), (7560.0, -6340.0),
        (7572.0, -6282.0), (7584.0, -6226.0), (7666.0, -6360.0),
        (7674.0, -6322.0), (7662.0, -6254.0),
    ]):
        sp_spec = ("broadleaf", "birch", "linden", "broadleaf", "oak", "birch")[i % 6]
        _safe_tree(sc, tx, tz, bounds, placed_trees, species=sp_spec,
                   scale=1.32 if sp_spec != "broadleaf" else 1.38,
                   yaw=(i * 73.0) % 360.0, min_sep=6.8,
                   exclude_boxes=bld_boxes, use_sector_bbox=True)
    print(f"[KS-045] E3 riparian trees added={added_e3}", flush=True)

    # ---- 4. Riverfront benches, planters, bollards, hedges, lamps, signs ----
    for bx, bz, byaw in [
        (7534.0, -6448.0, 90.0), (7536.0, -6346.0, 90.0), (7552.0, -6284.0, 70.0),
        (7540.0, -6420.0, 90.0), (7536.0, -6322.0, 90.0), (7548.0, -6260.0, 105.0),
    ]:
        _safe_prop_bld(sc, _add_lean_bench, bx, bz, bounds, bld_boxes,
                       radius_check=1.4, yaw=byaw, length=1.85)
    for px, pz in [(7538.0, -6466.0), (7548.0, -6302.0)]:
        _safe_prop_bld(sc, furniture_de.add_hex_concrete_planter, px, pz, bounds, bld_boxes,
                       radius_check=1.1, yaw=0.0, with_shrub=True, seed=int(px))
    # Fuldainsel park information board
    park_key_e3 = _make_park_board_key(sc, "Fuldainsel", "Rundweg  |  Weserufer  |  Aue", "fuldainsel")
    _safe_prop_bld(sc, _add_park_info_board, 7544.0, -6422.0, bounds, bld_boxes,
                   radius_check=0.75, yaw=0.0, key=park_key_e3)
    for bx, bz in [(7532.0, -6458.0), (7536.0, -6274.0), (7562.0, -6182.0),
                   (7536.0, -6360.0), (7556.0, -6256.0)]:
        p = _safe_spot(sc, bx, bz, bounds, radius_check=0.7)
        if p is not None:
            _add_drop_bollard(sc, p[0], p[1])

    _safe_hedge(sc, [(7572.0, -6464.0), (7598.0, -6462.0)], bounds, seed=451, height=1.12, max_len=4.8)
    _safe_hedge(sc, [(7560.0, -6392.0), (7588.0, -6386.0)], bounds, seed=452, height=1.10, max_len=4.8)
    _safe_hedge(sc, [(7562.0, -6306.0), (7588.0, -6296.0)], bounds, seed=453, height=1.08, max_len=4.8)

    _safe_lamps(sc, [(7532.0, -6452.0), (7532.0, -6400.0), (7534.0, -6348.0),
                     (7542.0, -6296.0), (7554.0, -6236.0)],
                bounds, spacing=30.0, height=6.8)
    # Twin-arm lamp along upper promenade edge
    for lx, lz in [(7600.0, -6440.0)]:
        p = _safe_spot(sc, lx, lz, bounds, radius_check=0.75)
        if p is not None:
            _add_twin_arm_lamp(sc, p[0], p[1], yaw_deg=90.0, height=7.8)
    for sx, sz, syaw, code in [(7534.0, -6454.0, 90.0, "Z205"), (7548.0, -6270.0, 85.0, "Z274-30")]:
        _safe_prop(sc, sc.add_stvo_sign, sx, sz, bounds, radius_check=0.8,
                   yaw=syaw, code=code, height=2.2)
    _safe_curb(sc, [(7566.0, -6472.0), (7596.0, -6472.0)], bounds)
    _safe_curb(sc, [(7520.0, -6436.0), (7520.0, -6468.0)], bounds)
    # Crosswalks on Schwanenweg / Leipziger Strasse edge
    _safe_crosswalk(sc, (7716.0, -6474.0), (7742.0, -6474.0), width=3.0)
    _safe_crosswalk(sc, (7758.0, -6464.0), (7758.0, -6440.0), width=3.0)


# ---------------------------------------------------------------------------
# Main build & registration
# ---------------------------------------------------------------------------
def build_all(dry_run: bool = False) -> None:
    gt = kbk.load_sector_gt(SECTOR_ID)
    buildings = gt["buildings"]
    supersedes = list(gt["sector"].get("existing_landmark_ids") or ["kassel_eastbank_unternustadt_fulda", "kassel_eastbank_unterneustadt_fulda"])
    # dedupe typo guard: only real superseded id
    supersedes = ["kassel_eastbank_unterneustadt_fulda"]

    subblocks = [
        {
            "key": "w1",
            "id": "ks045_w1_sw_herderschule",
            "name": "KS-045 Unterneustadt SW South & Herderschule Campus",
            "bounds": (7250.0, 7510.0, -6700.0, -6580.0),
            "anchor": (7378.0, -6640.0),
            "radius": 230.0,
            "detail_fn": _details_w1,
        },
        {
            "key": "w2",
            "id": "ks045_w2_sw_west",
            "name": "KS-045 Unterneustadt SW Central Quarter",
            "bounds": (7250.0, 7510.0, -6580.0, -6445.0),
            "anchor": (7378.0, -6512.0),
            "radius": 220.0,
            "detail_fn": _details_w2,
        },
        {
            "key": "w3",
            "id": "ks045_w3_nw_central",
            "name": "KS-045 Unterneustadt NW Quarter (CSC 03 / Kleiststrasse)",
            "bounds": (7250.0, 7510.0, -6445.0, -6100.0),
            "anchor": (7378.0, -6272.0),
            "radius": 250.0,
            "detail_fn": _details_w3,
        },
        {
            "key": "e1",
            "id": "ks045_e1_eastbank_river",
            "name": "KS-045 Eastbank Riverfront Towers & Fulda Promenade",
            "bounds": (7510.0, 7850.0, -6700.0, -6605.0),
            "anchor": (7660.0, -6648.0),
            "radius": 230.0,
            "detail_fn": _details_e1,
        },
        {
            "key": "e2",
            "id": "ks045_e2_hub_tram_plaza",
            "name": "KS-045 Platz der Deutschen Einheit Transit Hub & Island Platforms",
            "bounds": (7510.0, 7850.0, -6605.0, -6480.0),
            "anchor": (7668.0, -6542.0),
            "radius": 240.0,
            "detail_fn": _details_e2,
        },
        {
            "key": "e3",
            "id": "ks045_e3_ne_fuldainsel",
            "name": "KS-045 Messeplatz Edge, Fuldainsel / Weserufer Park & NE Halls",
            "bounds": (7510.0, 7850.0, -6500.0, -6100.0),
            "anchor": (7685.0, -6288.0),
            "radius": 260.0,
            "detail_fn": _details_e3,
        },
    ]

    def _region(b):
        cx, cz = float(b["cx"]), float(b["cz"])
        if cx < 7510.0:
            if cz <= -6580.0:
                return "w1"
            if cz <= -6445.0:
                return "w2"
            return "w3"
        else:
            if cz <= -6605.0:
                return "e1"
            if cz <= -6480.0:
                return "e2"
            return "e3"

    by_key = {s["key"]: [] for s in subblocks}
    for b in buildings:
        by_key[_region(b)].append(b)

    scene_specs = []
    all_tree_counts = {}
    sign_cache = {}
    # Cycle 7: redirect all procedural/furniture textures to the compact local alpha cache
    _prepare_opt_tex_cache()
    for cfg in subblocks:
        key = cfg["key"]
        bounds = cfg["bounds"]
        sc = MapScene(name=cfg["id"], tiles=TILES, anchor_xz=cfg["anchor"], radius=cfg["radius"])
        _register_custom_mats(sc)
        # Cycle 7: selective PBR caps (plaster 208px, plinth 176px, others 144px) for headroom
        _cap_texture_dims(sc, max_dim=208)

        blds = by_key[key]
        # Sort: named/tall/large first for deterministic numbering
        blds.sort(key=lambda b: (
            0 if (b.get("name") or b.get("shop_name")) else 1,
            0 if float(b.get("height_m") or 0.0) >= 12.0 else 1,
            -float(b.get("area_m2") or 0.0),
            -float(b.get("height_m") or 0.0),
        ))
        added = 0
        for idx, bld in enumerate(blds):
            try:
                bh = _build_fast_building(sc, bld, SECTOR_BBOX, idx, key, key, sign_cache)
                if bh is not None:
                    added += 1
            except Exception as exc:
                print(f"[KS-045][warn] {cfg['id']} bld {idx}: {exc}", flush=True)
        tris_b = sc.mesh.triangle_count()
        bld_boxes = _building_aabbs(sc)
        placed_trees = []
        cfg["detail_fn"](sc, bounds, placed_trees, bld_boxes)
        tris_all = sc.mesh.triangle_count()
        nmats = len(set(sc.mesh.face_mats))
        print(
            f"[KS-045] {cfg['id']}: blds={added}/{len(blds)} tris_blds={tris_b} tris_all={tris_all} "
            f"trees={len(sc.tree_instances)} coll_boxes={len(sc.collision_boxes)} mats={nmats}",
            flush=True,
        )
        all_tree_counts[cfg["id"]] = len(sc.tree_instances)

        glb_path = os.path.join(LANDMARKS_DIR, f"{cfg['id']}.glb")
        if dry_run:
            scene_specs.append({
                "id": cfg["id"], "name": cfg["name"], "glb": glb_path,
                "scene": sc, "report": {"tree_instances": sc.tree_instances},
            })
            continue
        ok, rep = sc.build_and_verify(glb_path, max_mib=2.20, raise_on_fail=False)
        print(
            f"[KS-045] {cfg['id']}: ok={ok} size={rep.get('size_mib')} MiB tris={rep.get('tris')} "
            f"road_hits={rep.get('road_hits')} lev={rep.get('max_levitation_m')} "
            f"wheel_sink={rep.get('wheel_sink_m')} masks={len(rep.get('masks', []))} "
            f"trees={len(rep.get('tree_instances', []))}",
            flush=True,
        )
        if not ok:
            print(f"[KS-045][FAIL] {cfg['id']} errors: {rep.get('errors')}", flush=True)
        scene_specs.append({
            "scene": sc,
            "id": cfg["id"],
            "name": cfg["name"],
            "glb": glb_path,
            "report": rep,
        })

    if dry_run:
        print(f"[KS-045][dry-run] tree counts: {all_tree_counts} total={sum(all_tree_counts.values())}", flush=True)
        return

    # Cycle 5: register native broadleaf tree GLB (already shipped at docs/game_assets/tree_broadleaf_lod1.glb)
    # so riverside broadleaf/birch canopies register cleanly alongside linden/oak/birch (0 GLB tris).
    kbk.NATIVE_TREE_GLBS["broadleaf"] = "landmarks/tree_broadleaf_lod1.glb"
    res = kbk.register_sector_scenes(SECTOR_ID, scene_specs, supersedes=supersedes)
    print("[KS-045] Registered all 6 sub-block scenes:", res.get("sector_id"), "total_entries=", res.get("total_buildings"), flush=True)

    # Attach engine clearTrees / clearStops boxes to the hub block entry so stock FSB tile trees
    # obstructing sv_commons_03 (e.g. stock tree at 7714.0,-6497.9) and procedural stop furniture
    # inside our custom tram hub are suppressed cleanly.
    lm_path = ksh.LANDMARKS_JSON
    with open(lm_path, "r", encoding="utf-8") as f:
        lm_data = json.load(f)
    ks_entries = [e for e in lm_data.get("buildings", []) if e.get("sectorId") == SECTOR_ID]
    hub_entry = next((e for e in ks_entries if e.get("id") == "ks045_e2_hub_tram_plaza"), None)
    if hub_entry is not None:
        clear_boxes = [
            {"minX": 7682.0, "maxX": 7790.0, "minZ": -6580.0, "maxZ": -6480.0},
            {"minX": 7622.0, "maxX": 7674.0, "minZ": -6548.0, "maxZ": -6486.0},
        ]
        hub_entry["clearTrees"] = clear_boxes
        hub_entry["clearStops"] = clear_boxes
        res2 = ksh.register_sector_entries(SECTOR_ID, ks_entries, supersedes=supersedes)
        print("[KS-045] Attached clearTrees/clearStops to hub entry; re-registered",
              len(ks_entries), "entries, sacred_tha=", res2.get("sacred_tha_intact"), flush=True)


if __name__ == "__main__":
    dry = "--dry-run" in sys.argv
    build_all(dry_run=dry)
